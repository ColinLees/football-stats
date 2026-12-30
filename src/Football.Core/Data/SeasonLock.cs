using System.Globalization;
using System.Text;
using System.Text.Json.Nodes;
using Football.Core.Json;
using Football.Core.Validation;

namespace Football.Core.Data;

/// <summary>Lock or unlock a season. </summary>
public static class SeasonLock
{
    static string PathOf(string dataRoot, string season) => Path.Combine(DataFiles.SeasonDir(dataRoot, season), "matches.json");

    static void Write(string path, JsonNode doc) => File.WriteAllText(path, PyJson.Dump(doc, 4), new UTF8Encoding(false));

    /// <summary>Lock the season after the data checks pass. Returns the message to show.</summary>
    public static string Lock(string dataRoot, string season)
    {
        var path = PathOf(dataRoot, season);
        if (!File.Exists(path)) throw new ToolException($"No data found for season {season}.");
        var doc = (JsonObject)DataFiles.LoadJson(path)!;
        var file = DataFiles.LoadSeason(dataRoot, season, path);
        var adj = DataFiles.LoadAdjustments(dataRoot, season);
        var players = DataFiles.LoadPlayers(dataRoot);
        var errors = Validator.Validate(file.Meta, file.Matches, players).Errors;
        errors.AddRange(Validator.CheckAdjustments(adj as JsonObject, season, file.Matches, players));
        if (errors.Count > 0)
            throw new ToolException("The data has errors, so it was not locked:\n" + string.Join("\n", errors));
        var locked = new JsonObject
        {
            ["schema_version"] = doc["schema_version"]!.DeepClone(),
            ["season"] = doc["season"]!.DeepClone(),
            ["locked"] = true,
            ["lock_checksum"] = Validator.LockChecksum(file.Matches, adj),
            ["matches"] = file.Matches.DeepClone(),
        };
        Write(path, locked);
        return $"Season {season} is locked ({file.Matches.Count} matches).";
    }

    /// <summary>Unlock the season. The matches and the other keys stay as they are.</summary>
    public static string Unlock(string dataRoot, string season)
    {
        var path = PathOf(dataRoot, season);
        if (!File.Exists(path)) throw new ToolException($"No data found for season {season}.");
        var doc = (JsonObject)DataFiles.LoadJson(path)!;
        var wasLocked = doc["locked"] is JsonValue v && v.TryGetValue<bool>(out var b) && b;
        if (!wasLocked) throw new ToolException($"Season {season} is not locked.");
        doc.Remove("locked");
        doc.Remove("lock_checksum");
        Write(path, doc);
        return $"Season {season} is unlocked. Lock it again when you finish.";
    }
}
