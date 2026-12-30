using Football.Core.Model;

namespace Football.Core.Stats;

/// <summary>Pair is the number of games two players played on the same team.</summary>
public sealed record Pair(int Games, string A, string B);

public sealed record HeatMapResult(
    IReadOnlyList<string> Players, IReadOnlyList<int> Games, int[][] Matrix,
    IReadOnlyList<Pair> Top, IReadOnlyList<Pair> Low, int Threshold, int RegularCount);

/// <summary>The team mate heat map. </summary>
public static class HeatMap
{
    /// <summary>A regular is a player in about a third of the season's matches: 15 of 44 games, scaled to the season so far (at least 2).</summary>
    public static int RegularThreshold(int n) => Math.Max(2, (int)Math.Floor(n * 15 / 44.0 + 0.5));

    public static HeatMapResult Compute(IReadOnlyList<Match> matches)
    {
        var g = new Dictionary<string, int>();
        foreach (var m in matches) foreach (var p in m.Players) g[p] = g.GetValueOrDefault(p) + 1;
        // Most games first, then name. OrderBy is stable, so equal players keep their first-seen order, as in JavaScript.
        var players = g.Keys.OrderByDescending(p => g[p]).ThenBy(p => p, StringComparer.Ordinal).ToList();
        var thr = RegularThreshold(matches.Count);
        var reg = players.Where(p => g[p] >= thr).ToList();
        var together = new Dictionary<(string, string), int>();
        static (string, string) Key(string a, string b) => string.CompareOrdinal(a, b) < 0 ? (a, b) : (b, a);
        foreach (var m in matches)
            foreach (var team in new[] { m.Whites, m.Colours })
            {
                var s = team.OrderBy(x => x, StringComparer.Ordinal).ToList();
                for (var i = 0; i < s.Count; i++)
                    for (var j = i + 1; j < s.Count; j++)
                    {
                        var k = Key(s[i], s[j]);
                        together[k] = together.GetValueOrDefault(k) + 1;
                    }
            }
        var idx = players.Select((p, i) => (p, i)).ToDictionary(t => t.p, t => t.i);
        var mat = players.Select(_ => new int[players.Count]).ToArray();
        foreach (var p in players) mat[idx[p]][idx[p]] = g[p];
        foreach (var (k, c) in together) { mat[idx[k.Item1]][idx[k.Item2]] = c; mat[idx[k.Item2]][idx[k.Item1]] = c; }
        var pairs = new List<Pair>();
        for (var i = 0; i < reg.Count; i++)
            for (var j = i + 1; j < reg.Count; j++)
                pairs.Add(new Pair(together.GetValueOrDefault(Key(reg[i], reg[j])), reg[i], reg[j]));
        var top = pairs.OrderByDescending(x => x.Games).ThenBy(x => x.A, StringComparer.Ordinal).Take(10).ToList();
        var low = pairs.OrderBy(x => x.Games).ThenBy(x => x.A, StringComparer.Ordinal).Take(10).ToList();
        return new HeatMapResult(players, players.Select(p => g[p]).ToList(), mat, top, low, thr, reg.Count);
    }
}
