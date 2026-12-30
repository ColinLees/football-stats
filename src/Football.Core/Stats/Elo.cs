using Football.Core.Model;

namespace Football.Core.Stats;

public sealed record EloEntry(string Name, double Rating, double Peak, int Games, int Rank, int Of);

/// <summary>The ratings at the end of a season. The list is ordered best first.</summary>
public sealed record EloSnapshot(int Season, IReadOnlyList<EloEntry> Players);

/// <summary>
/// Elo ratings with this method: start 1000, K 32, each team uses its average rating, a draw counts 0.5.
/// Ratings carry over from season to season.
/// </summary>
public static class Elo
{
    public const double Start = 1000, K = 32;

    /// <summary>One snapshot at the end of each season that has matches. Seasons must be given oldest first.</summary>
    public static List<EloSnapshot> Carried(IEnumerable<(int Season, IReadOnlyList<Match> Matches)> seasons)
    {
        var rating = new Dictionary<string, double>();
        var games = new Dictionary<string, int>();
        var peak = new Dictionary<string, double>();
        var snaps = new List<EloSnapshot>();
        foreach (var (season, matches) in seasons)
        {
            foreach (var m in matches.OrderBy(m => m.Date, StringComparer.Ordinal))
            {
                var score = m.Winner == 'W' ? 1.0 : m.Winner == 'C' ? 0.0 : 0.5;
                double Avg(IReadOnlyList<string> t) => t.Sum(p => rating.GetValueOrDefault(p, Start)) / t.Count;
                var expected = 1 / (1 + Math.Pow(10, (Avg(m.Colours) - Avg(m.Whites)) / 400));
                var change = K * (score - expected);
                foreach (var (team, delta) in new[] { (m.Whites, change), (m.Colours, -change) })
                    foreach (var p in team)
                    {
                        var r = rating.GetValueOrDefault(p, Start) + delta;
                        rating[p] = r;
                        games[p] = games.GetValueOrDefault(p) + 1;
                        peak[p] = Math.Max(peak.GetValueOrDefault(p, Start), r);
                    }
            }
            if (matches.Count == 0) continue;
            var order = rating.Keys.OrderByDescending(p => rating[p]).ThenBy(p => p, StringComparer.Ordinal).ToList();
            snaps.Add(new EloSnapshot(season, order.Select((p, i) => new EloEntry(p, rating[p], peak[p], games[p], i + 1, order.Count)).ToList()));
        }
        return snaps;
    }
}
