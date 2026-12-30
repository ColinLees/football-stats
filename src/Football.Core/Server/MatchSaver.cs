using System.Globalization;
using System.Text;
using System.Text.Json.Nodes;
using Football.Core.Data;
using Football.Core.Json;
using Football.Core.Validation;

namespace Football.Core.Server;

/// <summary>A stop with a message, an HTTP status and extra lines for the page.</summary>
public sealed class SaveException(string message, int status = 400, IReadOnlyList<string>? details = null) : Exception(message)
{
    public int Status { get; } = status;
    public IReadOnlyList<string> Details { get; } = details ?? new List<string>();
}

public sealed record SaveResult(int Saved, string Dates, bool CreatedSeason, bool Pushed, IReadOnlyList<string> Warnings, string Message, IReadOnlyList<string> Details);

public sealed record SaveStatus(int Season, int Matches, bool Locked, IReadOnlyList<string> Seasons, string Branch, bool CanPublish);

/// <summary>
/// Adds new matches to a season file, then makes a git commit (and a push when asked).
/// 
/// The server only adds new matches. It never changes old matches.
/// </summary>
public sealed class MatchSaver(string projectRoot, IGit git)
{
    string DataRoot => Path.Combine(projectRoot, "data");

    public SaveStatus Status(string? season = null)
    {
        var seasons = DataFiles.ListSeasons(DataRoot);
        season ??= seasons.LastOrDefault() ?? DateTime.UtcNow.Year.ToString(CultureInfo.InvariantCulture);
        var branch = git.Run("rev-parse", "--abbrev-ref", "HEAD").Output.Trim();
        var remote = git.Run("remote", "get-url", "origin").Output.Trim();
        var count = 0;
        var locked = false;
        if (seasons.Contains(season))
        {
            var file = DataFiles.LoadSeason(DataRoot, season);
            count = file.Matches.Count;
            locked = file.Meta["locked"] is not null;
        }
        return new SaveStatus(int.Parse(season, CultureInfo.InvariantCulture), count, locked, seasons, branch, remote.Length > 0);
    }

    static JsonObject CleanResult(JsonNode? match)
    {
        if (match is not JsonObject m || m["result"] is not JsonObject) throw new SaveException("A match has no result.");
        var clone = (JsonObject)m.DeepClone();
        ((JsonObject)clone["result"]!).Remove("inferred"); // a flag that only the old page used
        return clone;
    }

    public SaveResult Save(int season, JsonArray? newMatches, bool publish)
    {
        if (newMatches is null || newMatches.Count == 0) throw new SaveException("There are no new matches to save.");
        var year = season.ToString(CultureInfo.InvariantCulture);
        var path = Path.Combine(DataFiles.SeasonDir(DataRoot, year), "matches.json");
        var existing = DataFiles.ListSeasons(DataRoot);
        JsonObject meta;
        JsonArray current;
        bool creating;
        if (File.Exists(path))
        {
            var file = DataFiles.LoadSeason(DataRoot, year, path);
            if (file.Meta["locked"] is not null)
                throw new SaveException($"Season {season} is locked, so nothing was saved. Matches in a new year start a new season.", 409);
            meta = file.Meta;
            current = file.Matches;
            creating = false;
        }
        else
        {
            if (existing.Count > 0 && season < int.Parse(existing[^1], CultureInfo.InvariantCulture))
                throw new SaveException($"Season {season} does not exist, and it is older than the newest season. Nothing was saved.", 409);
            meta = new JsonObject { ["schema_version"] = DataFiles.SchemaVersion, ["season"] = season };
            current = new JsonArray();
            creating = true;
        }
        var fresh = newMatches.Select(CleanResult).OrderBy(m => (m["match_date"] as JsonValue)?.ToString() ?? "null", StringComparer.Ordinal).ToList();

        var branch = git.Run("rev-parse", "--abbrev-ref", "HEAD").Output.Trim();
        if (branch != "main")
            throw new SaveException($"The project is on branch \"{branch}\", not \"main\". Nothing was saved.", 409);
        var rel = Path.GetRelativePath(projectRoot, path).Replace('\\', '/');
        if (git.Run("status", "--porcelain", "--", rel).Output.Trim().Length > 0)
            throw new SaveException($"{Path.GetFileName(path)} has changes that are not committed. Commit or undo them first.", 409);

        var candidate = new JsonArray();
        foreach (var m in current) candidate.Add(CleanResult(m));
        foreach (var m in fresh) candidate.Add(m);
        var players = DataFiles.LoadPlayers(DataRoot);
        var check = Validator.Validate(meta, candidate, players);
        var errors = check.Errors.ToList();
        // The adjustments of the season must still fit the matches (the old save ran the site build, which checked this).
        errors.AddRange(Validator.CheckAdjustments(DataFiles.LoadAdjustments(DataRoot, year) as JsonObject, year, candidate, players));
        if (errors.Count > 0)
            throw new SaveException("The new matches did not pass the data checks. Nothing was saved.", 422, errors);

        var before = creating ? null : File.ReadAllText(path, new UTF8Encoding(false));
        var doc = new JsonObject { ["schema_version"] = meta["schema_version"]!.DeepClone(), ["season"] = meta["season"]!.DeepClone(), ["matches"] = candidate };
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var tmp = path + ".tmp";
        File.WriteAllText(tmp, PyJson.Dump(doc, 4), new UTF8Encoding(false));
        File.Move(tmp, path, true);

        void PutBack()
        {
            if (creating)
            {
                File.Delete(path);
                try { Directory.Delete(Path.GetDirectoryName(path)!); } catch (IOException) { }
            }
            else File.WriteAllText(path, before!, new UTF8Encoding(false));
        }

        var dates = string.Join(", ", fresh.Select(m => (string)m["match_date"]!));
        git.Run("add", "--", rel);
        var subject = (creating ? $"Start season {season} with match: " : "Add match: ") + dates;
        var commit = git.Run("commit", "-m", subject);
        if (!commit.Ok)
        {
            PutBack();
            git.Run("reset", "-q", "--", rel);
            throw new SaveException("The git commit failed, so the file was put back.", 500, Tail(commit.Error));
        }
        var message = (creating ? $"Created season {season}. " : "") + $"Saved {fresh.Count} match(es) and made a commit.";
        var pushed = false;
        IReadOnlyList<string> details = new List<string>();
        if (publish)
        {
            var push = git.Run("push", "origin", "main");
            if (push.Ok)
            {
                pushed = true;
                message += " Pushed to GitHub. The public site updates in about a minute.";
            }
            else
            {
                message += " The push failed. The commit is saved on this computer. Run git push later.";
                details = Tail(push.Error);
            }
        }
        return new SaveResult(fresh.Count, dates, creating, pushed, check.Warnings, message, details);
    }

    static List<string> Tail(string text) =>
        text.Split('\n', StringSplitOptions.RemoveEmptyEntries).Select(l => l.TrimEnd('\r')).TakeLast(5).ToList();
}
