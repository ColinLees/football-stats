using Football.Core.Model;

namespace Football.Core.Stats;

public sealed record StandingRow(string Name, int P, int W, int D, int L, int Pts, bool Adj, int Rank);

/// <summary>The league table. 3 points for a win, 1 for a draw. </summary>
public static class Standings
{
    /// <summary>The table after match k (0 is the first match), with the corrections from the adjustment match onward.</summary>
    public static List<StandingRow> After(IReadOnlyList<Match> matches, int k, Adjustments? adj)
    {
        var adjIndex = adj.IndexOrNever(matches);
        var s = new Dictionary<string, int[]>(); // P, W, D, L, Pts
        var order = new List<string>();
        for (var i = 0; i <= k; i++)
        {
            var m = matches[i];
            foreach (var (side, team) in new[] { ('W', m.Whites), ('C', m.Colours) })
                foreach (var p in team)
                {
                    if (!s.TryGetValue(p, out var x)) { s[p] = x = new int[5]; order.Add(p); }
                    x[0]++;
                    if (m.Winner == 'D') { x[2]++; x[4]++; }
                    else if (m.Winner == side) { x[1]++; x[4] += 3; }
                    else x[3]++;
                }
        }
        var adjusted = new HashSet<string>();
        if (adj is not null && k >= adjIndex)
            foreach (var (name, (wins, draws)) in adj.Players)
                if (s.TryGetValue(name, out var x))
                {
                    x[1] += wins; x[2] += draws; x[4] = 3 * x[1] + x[2]; x[3] = x[0] - x[1] - x[2];
                    adjusted.Add(name);
                }
        var rows = order.Select(p => (p, x: s[p]))
            .OrderByDescending(t => t.x[4]).ThenByDescending(t => t.x[1]).ThenBy(t => t.x[0]).ThenBy(t => t.p, StringComparer.Ordinal)
            .Select((t, i) => new StandingRow(t.p, t.x[0], t.x[1], t.x[2], t.x[3], t.x[4], adjusted.Contains(t.p), i + 1))
            .ToList();
        return rows;
    }
}
