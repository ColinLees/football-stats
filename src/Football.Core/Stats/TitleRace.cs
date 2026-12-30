using Football.Core.Model;

namespace Football.Core.Stats;

/// <summary>Points and rank of every player who has played, after one match.</summary>
public sealed record RaceRow(IReadOnlyDictionary<string, int> Pts, IReadOnlyDictionary<string, int> Rank);

/// <summary>The title race. </summary>
public static class TitleRace
{
    public static List<RaceRow> Rows(IReadOnlyList<Match> matches, Adjustments? adj)
    {
        var adjIndex = adj.IndexOrNever(matches);
        var s = new Dictionary<string, int[]>(); // P, W, Pts
        var rows = new List<RaceRow>();
        for (var i = 0; i < matches.Count; i++)
        {
            var m = matches[i];
            foreach (var (side, team) in new[] { ('W', m.Whites), ('C', m.Colours) })
                foreach (var p in team)
                {
                    if (!s.TryGetValue(p, out var x)) s[p] = x = new int[3];
                    x[0]++;
                    if (m.Winner == 'D') x[2]++;
                    else if (m.Winner == side) { x[1]++; x[2] += 3; }
                }
            var a = s.Select(kv =>
            {
                var corrected = i >= adjIndex && adj is not null && adj.Players.ContainsKey(kv.Key);
                var (wins, draws) = corrected ? adj!.Players[kv.Key] : (0, 0);
                return (p: kv.Key, pts: kv.Value[2] + (corrected ? 3 * wins + draws : 0), w: kv.Value[1] + (corrected ? wins : 0), played: kv.Value[0]);
            }).OrderByDescending(t => t.pts).ThenByDescending(t => t.w).ThenBy(t => t.played).ThenBy(t => t.p, StringComparer.Ordinal).ToList();
            rows.Add(new RaceRow(a.ToDictionary(t => t.p, t => t.pts), a.Select((t, k) => (t.p, k)).ToDictionary(t => t.p, t => t.k + 1)));
        }
        return rows;
    }
}
