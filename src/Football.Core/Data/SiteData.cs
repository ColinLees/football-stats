using System.Text;
using System.Text.Json.Nodes;
using Football.Core.Json;

namespace Football.Core.Data;

/// <summary>
/// Copies the data files into a folder that the web site reads, and writes index.json.
/// index.json lists the seasons: {"latest": 2026, "seasons": [{"year", "matches", "upcoming", "locked", "adjustments"}]}.
/// "latest" is the newest season that has matches. A season with no matches is "upcoming".
/// Only the files the site needs are copied. Nothing from the private folder is read.
/// </summary>
public static class SiteData
{
    public static string Build(string dataRoot, string outDir)
    {
        var seasons = DataFiles.ListSeasons(dataRoot);
        if (seasons.Count == 0) throw new ToolException($"No season data found in {Path.Combine(dataRoot, "seasons")}.");
        // Remove the old copy first, so a deleted season does not stay behind.
        if (Directory.Exists(outDir))
        {
            foreach (var f in new[] { "index.json", "players.json" }) File.Delete(Path.Combine(outDir, f));
            var old = Path.Combine(outDir, "seasons");
            if (Directory.Exists(old)) Directory.Delete(old, true);
        }
        Directory.CreateDirectory(outDir);
        File.Copy(Path.Combine(dataRoot, "players.json"), Path.Combine(outDir, "players.json"), true);
        foreach (var season in seasons)
        {
            var target = Path.Combine(outDir, "seasons", season);
            Directory.CreateDirectory(target);
            File.Copy(Path.Combine(DataFiles.SeasonDir(dataRoot, season), "matches.json"), Path.Combine(target, "matches.json"), true);
            var adj = Path.Combine(DataFiles.SeasonDir(dataRoot, season), "adjustments.json");
            if (File.Exists(adj)) File.Copy(adj, Path.Combine(target, "adjustments.json"), true);
        }
        var index = Index(dataRoot);
        var latest = (int?)index["latest"];
        File.WriteAllText(Path.Combine(outDir, "index.json"), PyJson.Dump(index, 2), new UTF8Encoding(false));
        return $"Wrote the data for {seasons.Count} seasons to {outDir}. The newest season with matches is {(latest?.ToString() ?? "none")}.";
    }

    /// <summary>The content of index.json for the data folder.</summary>
    public static JsonObject Index(string dataRoot)
    {
        var list = new JsonArray();
        int? latest = null;
        foreach (var season in DataFiles.ListSeasons(dataRoot))
        {
            var file = DataFiles.LoadSeason(dataRoot, season);
            var year = int.Parse(season);
            var upcoming = file.Matches.Count == 0;
            if (!upcoming) latest = year;
            list.Add(new JsonObject
            {
                ["year"] = year,
                ["matches"] = file.Matches.Count,
                ["upcoming"] = upcoming,
                ["locked"] = file.Meta["locked"] is not null,
                ["adjustments"] = File.Exists(Path.Combine(DataFiles.SeasonDir(dataRoot, season), "adjustments.json")),
            });
        }
        return new JsonObject { ["latest"] = latest, ["seasons"] = list };
    }
}
