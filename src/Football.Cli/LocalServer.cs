using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Football.Core;
using Football.Core.Data;
using Football.Core.Server;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.FileProviders;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace Football.Cli;

/// <summary>
/// Runs the site on this computer only (127.0.0.1). 
///   football serve            the site with the Add a game day tab and its Save buttons (port 8765)
///   football serve --public   the site as GitHub Pages shows it: read only, no local tabs (port 8766)
/// The data files are served live from the project's data folder, so a saved match shows after a page reload.
/// The site itself (the published Blazor files) is in the "site" folder. It is built when missing, or with --rebuild.
/// </summary>
public static class LocalServer
{
    public sealed record Options(string ProjectRoot, int Port, bool Public, bool OpenBrowser, bool Rebuild, string? SiteFolder);

    static readonly string[] DataFileNames = { "matches.json", "adjustments.json" };

    public static async Task<int> Run(Options o, CancellationToken stop = default)
    {
        var site = o.SiteFolder is not null ? Path.GetFullPath(o.SiteFolder) : Path.Combine(o.ProjectRoot, "site");
        var wwwroot = Path.Combine(site, "wwwroot");
        if (o.SiteFolder is null && (o.Rebuild || !File.Exists(Path.Combine(wwwroot, "index.html"))))
        {
            Console.WriteLine("Building the site (this takes a minute)...");
            Publish(o.ProjectRoot, site);
        }
        if (!File.Exists(Path.Combine(wwwroot, "index.html")))
            throw new ToolException($"The site files were not found in {wwwroot}.");

        var dataRoot = Path.Combine(o.ProjectRoot, "data");
        var saver = new MatchSaver(o.ProjectRoot, new ProcessGit(o.ProjectRoot));
        var gate = new object();

        var builder = WebApplication.CreateSlimBuilder();
        builder.Logging.SetMinimumLevel(LogLevel.Warning);
        builder.WebHost.UseUrls($"http://127.0.0.1:{o.Port}");
        var app = builder.Build();

        string[] hosts = { $"127.0.0.1:{o.Port}", $"localhost:{o.Port}" };
        // Only a request for this computer and this port is answered. This stops a web page on another address from using the server.
        app.Use(async (ctx, next) =>
        {
            if (!hosts.Contains(ctx.Request.Host.Value))
            {
                await Json(ctx, 403, new JsonObject { ["ok"] = false, ["message"] = "Wrong host." });
                return;
            }
            ctx.Response.Headers.CacheControl = "no-store";
            await next();
        });

        // Data files, live from the project folder. Only these files are served.
        app.MapGet("/data/index.json", async ctx => await Json(ctx, 200, SiteData.Index(dataRoot)));
        app.MapGet("/data/players.json", async ctx => await SendFile(ctx, Path.Combine(dataRoot, "players.json")));
        app.MapGet("/data/seasons/{year:int}/{file}", async (HttpContext ctx, int year, string file) =>
        {
            var path = Path.Combine(DataFiles.SeasonDir(dataRoot, year.ToString()), file);
            if (!DataFileNames.Contains(file) || !File.Exists(path)) { await Json(ctx, 404, NotFound()); return; }
            await SendFile(ctx, path);
        });

        if (!o.Public)
        {
            app.MapGet("/api/status", async ctx =>
            {
                try
                {
                    var s = saver.Status(ctx.Request.Query["season"].FirstOrDefault());
                    await Json(ctx, 200, new JsonObject
                    {
                        ["ok"] = true, ["season"] = s.Season, ["matches"] = s.Matches, ["locked"] = s.Locked,
                        ["seasons"] = new JsonArray(s.Seasons.Select(x => (JsonNode)x).ToArray()), ["branch"] = s.Branch, ["can_publish"] = s.CanPublish,
                    });
                }
                catch (Exception e) { await Json(ctx, 500, new JsonObject { ["ok"] = false, ["message"] = e.Message }); }
            });
            app.MapPost("/api/save", async ctx =>
            {
                var origin = ctx.Request.Headers.Origin.ToString();
                if (origin != $"http://127.0.0.1:{o.Port}" && origin != $"http://localhost:{o.Port}")
                {
                    await Json(ctx, 403, new JsonObject { ["ok"] = false, ["message"] = "This request did not come from the app page." });
                    return;
                }
                try
                {
                    if (ctx.Request.ContentLength is null or <= 0 or > 5_000_000) throw new SaveException("The request size is not valid.");
                    var req = await JsonNode.ParseAsync(ctx.Request.Body) as JsonObject ?? throw new SaveException("The request was not valid.");
                    SaveResult r;
                    lock (gate)
                        r = saver.Save((int)(req["season"] ?? throw new SaveException("The request has no season.")), req["new_matches"] as JsonArray, (bool?)req["publish"] ?? false);
                    var res = new JsonObject
                    {
                        ["ok"] = true, ["saved"] = r.Saved, ["dates"] = r.Dates, ["committed"] = true, ["pushed"] = r.Pushed,
                        ["created_season"] = r.CreatedSeason, ["message"] = r.Message,
                        ["warnings"] = new JsonArray(r.Warnings.Select(x => (JsonNode)x).ToArray()),
                    };
                    if (r.Details.Count > 0) res["details"] = new JsonArray(r.Details.Select(x => (JsonNode)x).ToArray());
                    await Json(ctx, 200, res);
                }
                catch (SaveException e)
                {
                    await Json(ctx, e.Status, new JsonObject { ["ok"] = false, ["message"] = e.Message, ["details"] = new JsonArray(e.Details.Select(x => (JsonNode)x).ToArray()) });
                }
                catch (Exception e) when (e is JsonException or InvalidCastException or FormatException or InvalidOperationException)
                {
                    await Json(ctx, 400, new JsonObject { ["ok"] = false, ["message"] = "The request was not valid: " + e.Message });
                }
                catch (Exception e)
                {
                    await Json(ctx, 500, new JsonObject { ["ok"] = false, ["message"] = "Unexpected error: " + e.Message });
                }
            });
        }
        // Any other /api address is not found. The site must not answer with its home page, or the site would think the server is there.
        app.Map("/api/{**rest}", async ctx => await Json(ctx, 404, NotFound()));

        var files = new PhysicalFileProvider(wwwroot);
        app.UseDefaultFiles(new DefaultFilesOptions { FileProvider = files });
        app.UseStaticFiles(new StaticFileOptions { FileProvider = files, ServeUnknownFileTypes = true });
        // A direct link such as /2026/title-race gets the home page of the site, which then shows the right page.
        app.MapFallback(async ctx =>
        {
            ctx.Response.ContentType = "text/html; charset=utf-8";
            await ctx.Response.SendFileAsync(files.GetFileInfo("index.html"));
        });

        var url = $"http://127.0.0.1:{o.Port}/";
        await app.StartAsync(stop);
        Console.WriteLine($"Running at {url} {(o.Public ? "(public site preview, read only) " : "")}(press Ctrl+C to stop)");
        if (o.OpenBrowser) Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
        try { await app.WaitForShutdownAsync(stop); }
        catch (OperationCanceledException) { }
        Console.WriteLine("Stopped.");
        return 0;
    }

    static JsonObject NotFound() => new() { ["ok"] = false, ["message"] = "Not found." };

    static async Task Json(HttpContext ctx, int code, JsonNode body)
    {
        ctx.Response.StatusCode = code;
        ctx.Response.ContentType = "application/json";
        await ctx.Response.WriteAsync(body.ToJsonString());
    }

    static async Task SendFile(HttpContext ctx, string path)
    {
        ctx.Response.ContentType = "application/json; charset=utf-8";
        await ctx.Response.SendFileAsync(path);
    }

    /// <summary>Publish the web site into the site folder. The data comes live from the data folder, so the copy step is skipped.</summary>
    static void Publish(string projectRoot, string site)
    {
        var info = new ProcessStartInfo("dotnet") { UseShellExecute = false, WorkingDirectory = projectRoot };
        foreach (var a in new[] { "publish", Path.Combine("src", "Football.Web"), "-c", "Release", "-o", site, "-p:SkipSiteData=true", "--nologo", "-v", "quiet" })
            info.ArgumentList.Add(a);
        using var p = Process.Start(info)!;
        p.WaitForExit();
        if (p.ExitCode != 0) throw new ToolException("The site build failed.");
    }
}
