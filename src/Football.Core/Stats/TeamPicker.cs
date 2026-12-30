namespace Football.Core.Stats;

public sealed record TeamOption(IReadOnlyList<string> Whites, IReadOnlyList<string> Colours, Probabilities P, double Gap);

public sealed record PickerResult(int Total, IReadOnlyList<TeamOption> Options, bool RuleApplies);

/// <summary>
/// The team picker: splits the players into two teams with the closest chances. 
/// Rule: when both RuleWhites and RuleColours play, RuleWhites is on Whites and RuleColours is on Colours.
/// </summary>
public static class TeamPicker
{
    public const string RuleWhites = "Tony", RuleColours = "Jon C";
    public const int MaxPlayers = 16;

    /// <param name="extra">Which team gets the extra player when the count is odd: "W", "C", or "" for either.</param>
    /// <param name="take">How many of the most balanced options to return.</param>
    public static PickerResult Suggest(IEnumerable<string> players, RatingModel model, string extra = "", int take = 5)
    {
        var names = players.Distinct().OrderBy(x => x, StringComparer.Ordinal).ToList();
        var n = names.Count;
        if (n > MaxPlayers) throw new ArgumentException($"The picker can take at most {MaxPlayers} players.");
        var rule = names.Contains(RuleWhites) && names.Contains(RuleColours);
        if (n < 2) return new PickerResult(0, new List<TeamOption>(), rule);
        var r = names.Select(p => model.Rating.GetValueOrDefault(p)).ToArray();
        var total = r.Sum();
        var sizes = n % 2 == 0 ? new[] { n / 2 } : extra == "W" ? new[] { (n + 1) / 2 } : extra == "C" ? new[] { (n - 1) / 2 } : new[] { (n - 1) / 2, (n + 1) / 2 };
        var fw = rule ? names.IndexOf(RuleWhites) : -1;
        var fc = rule ? names.IndexOf(RuleColours) : -1;
        var res = new List<(int Mask, double Gap)>();
        for (var m = 0; m < (1 << n); m++)
        {
            int k = 0;
            double s = 0;
            for (var i = 0; i < n; i++) if ((m & (1 << i)) != 0) { k++; s += r[i]; }
            if (!sizes.Contains(k)) continue;
            if (fw >= 0 && (m & (1 << fw)) == 0) continue;
            if (fc >= 0 && (m & (1 << fc)) != 0) continue;
            res.Add((m, Math.Abs(model.B + 2 * s - total)));
        }
        // OrderBy is stable, as the JavaScript sort is. Equal gaps keep their mask order.
        var options = res.OrderBy(x => x.Gap).Take(take).Select(o => Describe(names, r, total, model, o.Mask, o.Gap)).ToList();
        return new PickerResult(res.Count, options, rule);
    }

    /// <summary>
    /// Other near-equal options, for the Shuffle button. The pool is every option whose Whites and Colours chances are within 6 points.
    /// When fewer than 5 qualify, the pool is the 10 most balanced options. Five options are chosen at random from the pool,
    /// and shown from the most balanced to the least.
    /// </summary>
    public static IReadOnlyList<TeamOption> Shuffled(IReadOnlyList<TeamOption> all, Random random, int take = 5)
    {
        var pool = all.Where(o => Math.Abs(o.P.W - o.P.C) <= 0.06).ToList();
        var a = (pool.Count >= 5 ? pool : all.Take(Math.Min(all.Count, 10))).ToList();
        for (var i = a.Count - 1; i > 0; i--)
        {
            var j = random.Next(i + 1);
            (a[i], a[j]) = (a[j], a[i]);
        }
        return a.Take(take).OrderBy(o => o.Gap).ToList();
    }

    static TeamOption Describe(List<string> names, double[] r, double total, RatingModel model, int mask, double gap)
    {
        var w = new List<string>();
        var c = new List<string>();
        double s = 0;
        for (var i = 0; i < names.Count; i++)
            if ((mask & (1 << i)) != 0) { w.Add(names[i]); s += r[i]; } else c.Add(names[i]);
        var dd = model.B + 2 * s - total;
        var pw = 1 / (1 + Math.Exp(-(dd - model.Th)));
        var pc = 1 / (1 + Math.Exp(-(-dd - model.Th)));
        return new TeamOption(w, c, new Probabilities(pw, pc, Math.Max(0, 1 - pw - pc), dd), gap);
    }
}
