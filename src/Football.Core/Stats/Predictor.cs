using Football.Core.Model;

namespace Football.Core.Stats;

/// <summary>
/// Player ratings fitted to past results. B is the Whites v Colours effect. Th is the draw threshold.
/// A team score is the sum of its player ratings.
/// </summary>
public sealed record RatingModel(IReadOnlyDictionary<string, double> Rating, double B, double Th, int N);

public sealed record Probabilities(double W, double C, double D, double Dd);

public sealed record Backtest(int Start, int N, int Dec, int Hit, int HitC, double Ll, double Base);

public sealed record FitOptions(double Lambda = 4, bool UseB = true, int Iters = 500, double Sc = 0.5, double Lb = 4, double Lt = 20)
{
    /// <summary>The options the app uses.</summary>
    public static FitOptions App { get; } = new(Lambda: 8);
}

/// <summary>The match predictor. Ported line by line from the earlier JavaScript.</summary>
public static class Predictor
{
    static double Sig(double x) => 1 / (1 + Math.Exp(-x));

    public static RatingModel Fit(IReadOnlyList<Match> ms, FitOptions? opts = null)
    {
        opts ??= new FitOptions();
        double lam = opts.Lambda, lb = opts.Lb, lt = opts.Lt, sc = opts.Sc;
        var names = ms.SelectMany(m => m.Players).Distinct().OrderBy(x => x, StringComparer.Ordinal).ToList();
        var ix = names.Select((p, i) => (p, i)).ToDictionary(t => t.p, t => t.i);
        var X = ms.Select(m => (w: m.Whites.Select(p => ix[p]).ToArray(), c: m.Colours.Select(p => ix[p]).ToArray(), o: m.Winner == 'D' ? 'D' : m.Winner == 'W' ? 'W' : 'L')).ToArray();
        var r = new double[names.Count];
        double b = 0, th = 0.5;
        var cnt = new int[names.Count];
        foreach (var m in X) foreach (var i in m.w.Concat(m.c)) cnt[i]++;
        var step = cnt.Select(c => 1 / (sc * c + lam)).ToArray();
        const double t0 = 0.4;
        var sb = 1 / (sc * X.Length + Math.Max(lb, lt));
        for (var it = 0; it < opts.Iters; it++)
        {
            var g = new double[names.Count];
            double gb = 0, gt = 0;
            foreach (var m in X)
            {
                var dd = b;
                foreach (var i in m.w) dd += r[i];
                foreach (var i in m.c) dd -= r[i];
                double gd, gth;
                if (m.o == 'W') { var s = Sig(dd - th); gd = 1 - s; gth = -(1 - s); }
                else if (m.o == 'L') { var s = Sig(-dd - th); gd = -(1 - s); gth = -(1 - s); }
                else
                {
                    var a = Sig(dd + th); var c = Sig(dd - th); var den = Math.Max(a - c, 1e-9);
                    gd = (a * (1 - a) - c * (1 - c)) / den;
                    gth = (a * (1 - a) + c * (1 - c)) / den;
                }
                foreach (var i in m.w) g[i] += gd;
                foreach (var i in m.c) g[i] -= gd;
                gb += gd; gt += gth;
            }
            for (var i = 0; i < r.Length; i++) r[i] += step[i] * (g[i] - lam * r[i]);
            if (opts.UseB) b += sb * (gb - lb * b);
            th = Math.Max(0.05, th + sb * (gt - lt * (th - t0)));
        }
        return new RatingModel(names.Select((p, i) => (p, i)).ToDictionary(t => t.p, t => r[t.i]), b, th, ms.Count);
    }

    /// <summary>The chances of a Whites win, a Colours win and a draw. A player the model does not know has rating 0.</summary>
    public static Probabilities Predict(RatingModel model, IEnumerable<string> whites, IEnumerable<string> colours)
    {
        var dd = model.B;
        foreach (var p in whites) dd += model.Rating.GetValueOrDefault(p);
        foreach (var p in colours) dd -= model.Rating.GetValueOrDefault(p);
        var pw = Sig(dd - model.Th);
        var pc = Sig(-dd - model.Th);
        return new Probabilities(pw, pc, Math.Max(0, 1 - pw - pc), dd);
    }

    /// <summary>For each match from index minPrior on, the prediction made from the matches before it. Earlier entries are null.</summary>
    public static List<Probabilities?> WalkForward(IReadOnlyList<Match> d, FitOptions opts, int minPrior) =>
        d.Select((m, i) => i < minPrior ? null : Predict(Fit(d.Take(i).ToList(), opts), m.Whites, m.Colours)).ToList();

    /// <summary>The JavaScript generator mulberry32. It gives the same numbers as the page, for a seed.</summary>
    public sealed class Mulberry(int seed)
    {
        int _seed = seed;

        public double Next()
        {
            unchecked
            {
                _seed |= 0;
                _seed += 0x6D2B79F5;
                var t = _seed;
                t = Imul(t ^ (int)((uint)t >> 15), 1 | t);
                t = (t + Imul(t ^ (int)((uint)t >> 7), 61 | t)) ^ t;
                return (uint)(t ^ (int)((uint)t >> 14)) / 4294967296.0;
            }
        }

        static int Imul(int a, int b) { unchecked { return a * b; } }
    }

    /// <summary>B models, each fitted to a sample of the matches (with repeats), to show how much the ratings can move.</summary>
    public static List<RatingModel> BootModels(IReadOnlyList<Match> d, FitOptions opts, int count)
    {
        var rnd = new Mulberry(12345);
        var models = new List<RatingModel>();
        for (var k = 0; k < count; k++)
        {
            var sample = d.Select(_ => d[(int)Math.Floor(rnd.Next() * d.Count)]).ToList();
            models.Add(Fit(sample, opts));
        }
        return models;
    }

    /// <summary>Replay the matches from index start on, each predicted from the matches before it.</summary>
    public static Backtest Run(IReadOnlyList<Match> d, FitOptions opts, int start)
    {
        static char Outcome(Match m) => m.Winner == 'D' ? 'D' : m.Winner == 'W' ? 'W' : 'L';
        int hit = 0, dec = 0, hitC = 0, n = 0;
        double ll = 0, llb = 0;
        for (var i = start; i < d.Count; i++)
        {
            var tr = d.Take(i).ToList();
            var m = d[i];
            var p = Predict(Fit(tr, opts), m.Whites, m.Colours);
            var o = Outcome(m);
            var q = o == 'W' ? p.W : o == 'L' ? p.C : p.D;
            ll -= Math.Log(Math.Max(q, 1e-6));
            var c = new Dictionary<char, int> { ['W'] = 1, ['L'] = 1, ['D'] = 1 };
            foreach (var t in tr) c[Outcome(t)]++;
            llb -= Math.Log((double)c[o] / (tr.Count + 3));
            n++;
            if (o != 'D')
            {
                dec++;
                if ((p.W > p.C) == (o == 'W')) hit++;
                if (o == 'L') hitC++;
            }
        }
        return new Backtest(start, n, dec, hit, hitC, n > 0 ? ll / n : 0, n > 0 ? llb / n : 0);
    }
}
