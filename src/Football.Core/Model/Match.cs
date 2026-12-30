using System.Text.Json.Nodes;

namespace Football.Core.Model;

/// <summary>One match. Winner is 'W' (Whites), 'C' (Colours) or 'D' (draw). The scores are null when they are not known.</summary>
public sealed record Match(string Date, char Winner, int? WhitesScore, int? ColoursScore, IReadOnlyList<string> Whites, IReadOnlyList<string> Colours)
{
    public IEnumerable<string> Players => Whites.Concat(Colours);

    /// <summary>The result for a player on the given side: 'W', 'D' or 'L'.</summary>
    public char ResultFor(char side) => Winner == 'D' ? 'D' : Winner == side ? 'W' : 'L';

    /// <summary>Read the matches of a season file. The data must pass the validator first.</summary>
    public static List<Match> ParseAll(JsonArray matches) => matches.Select(m => Parse(m!.AsObject())).ToList();

    public static Match Parse(JsonObject m)
    {
        var r = m["result"]!.AsObject();
        var winner = (string)r["winner"]!;
        return new Match(
            (string)m["match_date"]!,
            winner[0],
            r["whites_score"] is null ? null : (int)r["whites_score"]!,
            r["colours_score"] is null ? null : (int)r["colours_score"]!,
            m["whites"]!.AsArray().Select(x => (string)x!).ToList(),
            m["colours"]!.AsArray().Select(x => (string)x!).ToList());
    }
}

/// <summary>The corrections to a season's league table (adjustments.json).</summary>
public sealed record Adjustments(string FromDate, IReadOnlyDictionary<string, (int Wins, int Draws)> Players, string? LeagueNote, string? RaceNote)
{
    public static Adjustments? Parse(JsonNode? node)
    {
        if (node is not JsonObject o) return null;
        var players = new Dictionary<string, (int, int)>();
        if (o["players"] is JsonObject po)
            foreach (var (name, v) in po) players[name] = ((int)v!["wins"]!, (int)v["draws"]!);
        return new Adjustments((string)o["from_date"]!, players,
            o["league_note"] is JsonValue l ? (string)l! : null, o["race_note"] is JsonValue r ? (string)r! : null);
    }

    /// <summary>The index of the first match on or after FromDate. int.MaxValue when there is none, so no match is corrected.</summary>
    public int IndexIn(IReadOnlyList<Match> matches)
    {
        for (var i = 0; i < matches.Count; i++)
            if (string.CompareOrdinal(matches[i].Date, FromDate) >= 0) return i;
        return int.MaxValue;
    }
}

/// <summary>The adjustment index of a season, or int.MaxValue when it has no adjustments.</summary>
public static class AdjustmentExtensions
{
    public static int IndexOrNever(this Adjustments? adj, IReadOnlyList<Match> matches) => adj?.IndexIn(matches) ?? int.MaxValue;
}
