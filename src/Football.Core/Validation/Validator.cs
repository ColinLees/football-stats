using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Football.Core.Data;
using Football.Core.Json;

namespace Football.Core.Validation;

/// <summary>
/// The data checks. It is a port of the first Python tool.
/// Known difference: a date must be written as YYYY-MM-DD. Python also accepts other ISO forms such as 20260106.
/// </summary>
public static partial class Validator
{
    static readonly string[] Winners = { "Whites", "Colours", "Draw" };

    [GeneratedRegex(@"^\d{4}-\d{2}-\d{2}$")]
    private static partial Regex DateShape();

    public sealed record Result(List<string> Errors, List<string> Warnings);

    /// <summary>The date of an ISO text such as 2026-03-31, or null.</summary>
    public static DateTime? ParseDate(JsonNode? node)
    {
        if (node is not JsonValue v || !v.TryGetValue<string>(out var s) || !DateShape().IsMatch(s)) return null;
        return DateTime.TryParseExact(s, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var d) ? d : null;
    }

    static string? AsString(JsonNode? n) => n is JsonValue v && v.TryGetValue<string>(out var s) ? s : null;

    /// <summary>True for a whole number token that is not a boolean (Python int, but not bool).</summary>
    static bool IsInt(JsonNode? n) => CanonicalJson.IsWholeNumber(n);

    static long? AsLong(JsonNode? n) => IsInt(n) && long.TryParse(n!.ToJsonString(), NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out var l) ? l : null;

    /// <summary>Casefold for this data. Python casefold and ToLowerInvariant differ only for rare letters.</summary>
    static string Fold(string s) => s.ToLowerInvariant();

    public static string LockChecksum(JsonNode? matches, JsonNode? adjustments)
    {
        var doc = new JsonObject { ["matches"] = matches?.DeepClone(), ["adjustments"] = adjustments?.DeepClone() };
        return Convert.ToHexStringLower(SHA256.HashData(new UTF8Encoding(false).GetBytes(CanonicalJson.Write(doc))));
    }

    /// <summary>Error lines for a locked season whose data changed. An unlocked season has none.</summary>
    public static List<string> CheckLock(string season, JsonObject meta, JsonNode? matches, JsonNode? adjustments)
    {
        var errors = new List<string>();
        if (meta["locked"] is not JsonValue lv || !lv.TryGetValue<bool>(out var locked) || !locked) return errors;
        if (AsString(meta["lock_checksum"]) != LockChecksum(matches, adjustments))
            errors.Add($"Season {season} is locked, but its matches or adjustments.json changed. Undo the change. " +
                       $"To change a locked season on purpose, run football lock {season} --unlock first.");
        return errors;
    }

    /// <summary>Error lines for an adjustments file. A null file has none.</summary>
    public static List<string> CheckAdjustments(JsonObject? adj, string season, JsonArray matches, JsonArray? players)
    {
        var errors = new List<string>();
        if (adj is null) return errors;
        var year = int.Parse(season, CultureInfo.InvariantCulture);
        if (AsLong(adj["season"]) != year) errors.Add($"adjustments.json: season must be {season}.");
        var d = ParseDate(adj["from_date"]);
        if (d is null || d.Value.Year != year)
            errors.Add($"adjustments.json: from_date must be a date in {season}.");
        else if (!matches.Any(m => string.CompareOrdinal(AsString(m?["match_date"]), AsString(adj["from_date"])) >= 0))
            errors.Add("adjustments.json: no match on or after from_date.");
        HashSet<string>? names = players is { Count: > 0 } ? players.Select(p => AsString(p?["name"])!).ToHashSet() : null;
        if ((adj["players"] is JsonObject po && po.Count > 0 ? po : null) is { } pl)
        {
            foreach (var (name, v) in pl)
            {
                if (names is not null && !names.Contains(name))
                    errors.Add($"adjustments.json: \"{name}\" is not in data/players.json.");
                if (!(v is JsonObject vo && IsInt(vo["wins"]) && IsInt(vo["draws"])))
                    errors.Add($"adjustments.json: \"{name}\" needs whole numbers for wins and draws.");
            }
        }
        foreach (var key in new[] { "league_note", "race_note" })
            if (adj.ContainsKey(key) && AsString(adj[key]) is null)
                errors.Add($"adjustments.json: {key} must be text.");
        return errors;
    }

    /// <summary>Check one season. Players may be null, then names are not checked.</summary>
    public static Result Validate(JsonObject meta, JsonArray matches, JsonArray? players = null)
    {
        var errors = new List<string>();
        var warnings = new List<string>();
        void E(string s) => errors.Add(s);
        void W(string s) => warnings.Add(s);

        if (AsLong(meta["schema_version"]) != DataFiles.SchemaVersion)
            E($"schema_version must be {DataFiles.SchemaVersion}, found {PyText.Repr(meta["schema_version"])}.");
        var seasonNode = meta["season"];
        var season = AsLong(seasonNode);
        if (season is null) E("season must be a whole number such as 2026.");

        Dictionary<string, string>? known = null;
        HashSet<string>? names = null;
        if (players is not null)
        {
            known = new();
            foreach (var p in players)
            {
                var name = AsString(p?["name"])!;
                var key = Fold(name);
                if (known.TryGetValue(key, out var other))
                    E($"Player list: the name \"{name}\" is used twice (also \"{other}\").");
                known[key] = name;
            }
            names = players.Select(p => AsString(p?["name"])!).ToHashSet();
        }

        string? prev = null;
        var seen = new HashSet<string>();
        for (var i = 0; i < matches.Count; i++)
        {
            var node = matches[i];
            var m = node as JsonObject;
            string tag = $"Match {i + 1} ({(m is null ? "?" : m.ContainsKey("match_date") ? PyText.Str(m["match_date"]) : "no date")})";
            if (m is null)
            {
                E($"{tag}: must be an object.");
                continue;
            }
            foreach (var k in new[] { "match_date", "whites", "colours", "result" })
                if (!m.ContainsKey(k)) E($"{tag}: missing \"{k}\".");

            var d = ParseDate(m["match_date"]);
            if (d is null)
                E($"{tag}: match_date must be a date like 2026-03-31.");
            else
            {
                var dateText = AsString(m["match_date"])!;
                if (season is not null && d.Value.Year != season) E($"{tag}: the date is not in season {season}.");
                if (d.Value.DayOfWeek != DayOfWeek.Tuesday)
                    W($"{tag}: {d.Value.ToString("dddd", CultureInfo.InvariantCulture)} is not a Tuesday.");
                if (seen.Contains(dateText)) E($"{tag}: another match has the same date.");
                seen.Add(dateText);
                if (prev is not null && string.CompareOrdinal(dateText, prev) <= 0)
                    E($"{tag}: matches must be in date order, oldest first.");
                prev = dateText;
            }

            var teams = new Dictionary<string, List<string>>();
            foreach (var side in new[] { "whites", "colours" })
            {
                var tn = m[side] as JsonArray;
                if (tn is null || tn.Count == 0 || !tn.All(x => AsString(x) is { Length: > 0 }))
                {
                    E($"{tag}: {side} must be a list of at least one player name.");
                    continue;
                }
                var t = tn.Select(x => AsString(x)!).ToList();
                if (t.Distinct().Count() != t.Count) E($"{tag}: a player is listed twice in {side}.");
                teams[side] = t;
                if (known is not null)
                {
                    foreach (var x in t)
                    {
                        if (names!.Contains(x)) continue;
                        if (known.TryGetValue(Fold(x), out var right))
                            E($"{tag}: \"{x}\" is spelled differently from the player \"{right}\". Use that spelling.");
                        else
                            E($"{tag}: \"{x}\" is not in data/players.json. Add the player with football add-player.");
                    }
                }
            }
            if (teams.Count == 2)
            {
                var both = teams["whites"].Intersect(teams["colours"]).OrderBy(x => x, StringComparer.Ordinal).ToList();
                if (both.Count > 0) E($"{tag}: on both teams: {string.Join(", ", both)}.");
                foreach (var (side, t) in teams)
                    if (t.Count < 3 || t.Count > 8) W($"{tag}: {side} has {t.Count} players, which is unusual.");
                if (Math.Abs(teams["whites"].Count - teams["colours"].Count) > 2)
                    W($"{tag}: the teams have very different sizes ({teams["whites"].Count} v {teams["colours"].Count}).");
            }

            if (m["result"] is not JsonObject r)
            {
                E($"{tag}: result must be an object.");
                continue;
            }
            var w = r["winner"];
            var winner = AsString(w);
            if (winner is null || !Winners.Contains(winner)) E($"{tag}: winner must be Whites, Colours or Draw.");
            var wsNode = r["whites_score"];
            var csNode = r["colours_score"];
            if ((wsNode is null) != (csNode is null))
                E($"{tag}: give both scores or neither.");
            else if (wsNode is not null)
            {
                var ws = AsLong(wsNode);
                var cs = AsLong(csNode);
                if (ws is null || cs is null || ws < 0 || cs < 0)
                    E($"{tag}: scores must be whole numbers, 0 or more.");
                else if ((winner == "Draw") != (ws == cs) || (winner == "Whites" && ws <= cs) || (winner == "Colours" && cs <= ws))
                    E($"{tag}: the score {ws}-{cs} does not agree with the winner \"{PyText.Str(w)}\".");
            }
        }
        return new Result(errors, warnings);
    }

    /// <summary>Check every season (or one). Prints one line for each problem. Returns 1 when there are errors.</summary>
    public static int ValidateAll(string dataRoot, TextWriter output, string? onlySeason = null)
    {
        var seasons = onlySeason is null ? DataFiles.ListSeasons(dataRoot) : new List<string> { onlySeason };
        if (seasons.Count == 0)
        {
            output.WriteLine($"ERROR: no season data found in {Path.Combine(dataRoot, "seasons")}.");
            return 1;
        }
        var players = DataFiles.LoadPlayers(dataRoot);
        var bad = 0;
        foreach (var season in seasons)
        {
            var file = DataFiles.LoadSeason(dataRoot, season);
            var res = Validate(file.Meta, file.Matches, players);
            var errors = res.Errors;
            if (AsLong(file.Meta["season"]) != long.Parse(season, CultureInfo.InvariantCulture))
                errors.Add($"The file says season {PyText.Repr(file.Meta["season"])} but the folder is {season}.");
            var adj = DataFiles.LoadAdjustments(dataRoot, season);
            errors.AddRange(CheckAdjustments(adj as JsonObject, season, file.Matches, players));
            errors.AddRange(CheckLock(season, file.Meta, file.Matches, adj));
            foreach (var wl in res.Warnings) output.WriteLine($"{season} warning: {wl}");
            foreach (var e in errors) output.WriteLine($"{season} ERROR: {e}");
            output.WriteLine($"{season}: {file.Matches.Count} matches checked: {errors.Count} errors, {res.Warnings.Count} warnings.");
            bad += errors.Count;
        }
        return bad > 0 ? 1 : 0;
    }
}
