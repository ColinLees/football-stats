using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Football.Core.Data;

/// <summary>A season file: the meta values, and the list of matches.</summary>
public sealed record SeasonFile(JsonObject Meta, JsonArray Matches);

/// <summary>Reads the files in the data folder. </summary>
public static class DataFiles
{
    public const int SchemaVersion = 2;

    public static string SeasonDir(string dataRoot, string season) => Path.Combine(dataRoot, "seasons", season);

    /// <summary>Every season folder that has a matches.json, as sorted year text.</summary>
    public static List<string> ListSeasons(string dataRoot)
    {
        var root = Path.Combine(dataRoot, "seasons");
        if (!Directory.Exists(root)) return new();
        return Directory.GetDirectories(root)
            .Select(Path.GetFileName)
            .Where(n => n is { Length: > 0 } && n.All(char.IsAsciiDigit) && File.Exists(Path.Combine(root, n, "matches.json")))
            .Select(n => n!)
            .OrderBy(n => n, StringComparer.Ordinal)
            .ToList();
    }

    public static JsonNode? LoadJson(string path) =>
        JsonNode.Parse(File.ReadAllText(path, new UTF8Encoding(false)), documentOptions: new JsonDocumentOptions { AllowTrailingCommas = false });

    /// <summary>The meta (schema_version, season, and locked values when set) and the matches of a season.</summary>
    public static SeasonFile LoadSeason(string dataRoot, string season, string? path = null)
    {
        var data = LoadJson(path ?? Path.Combine(SeasonDir(dataRoot, season), "matches.json")) as JsonObject;
        if (data is null || data["matches"] is not JsonArray matches)
            throw new InvalidDataException("The match file must be an object with a \"matches\" list (format version 2).");
        var meta = new JsonObject
        {
            ["schema_version"] = data["schema_version"]?.DeepClone(),
            ["season"] = data["season"]?.DeepClone(),
        };
        if (data["locked"] is JsonValue lv && lv.TryGetValue<bool>(out var locked) && locked)
        {
            meta["locked"] = true;
            meta["lock_checksum"] = data["lock_checksum"]?.DeepClone();
        }
        return new SeasonFile(meta, matches);
    }

    /// <summary>The optional corrections to a season's league table (adjustments.json), or null.</summary>
    public static JsonNode? LoadAdjustments(string dataRoot, string season, string? path = null)
    {
        path ??= Path.Combine(SeasonDir(dataRoot, season), "adjustments.json");
        return File.Exists(path) ? LoadJson(path) : null;
    }

    public static JsonArray LoadPlayers(string dataRoot, string? path = null) =>
        (LoadJson(path ?? Path.Combine(dataRoot, "players.json")) as JsonObject)?["players"] as JsonArray
        ?? throw new InvalidDataException("players.json must have a \"players\" list.");
}
