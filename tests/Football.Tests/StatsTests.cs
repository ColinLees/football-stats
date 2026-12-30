using System.Text.Json.Nodes;
using Football.Core.Data;
using Football.Core.Model;
using Football.Core.Stats;

namespace Football.Tests;

/// <summary>
/// Each test compares the C# result with the result of the current JavaScript (js-2026.json, made by
/// the earlier JavaScript) or of the Python Elo code (elo-carried.json).
/// </summary>
public class StatsTests
{
    const double Tol = 1e-9;

    static readonly Lazy<JsonObject> Js = new(() => Support.Reference("js-2026.json").AsObject());
    static readonly Lazy<List<Match>> Matches = new(() => Match.ParseAll(DataFiles.LoadSeason(Support.DataRoot, "2026").Matches));
    static readonly Lazy<Adjustments?> Adj = new(() => Adjustments.Parse(DataFiles.LoadAdjustments(Support.DataRoot, "2026")));

    static void Near(double expected, double actual, string what) =>
        Assert.True(Math.Abs(expected - actual) <= Tol, $"{what}: expected {expected:R}, got {actual:R}");

    static void Near(JsonNode? expected, double actual, string what) => Near((double)expected!, actual, what);

    static void SameProbabilities(JsonNode? e, Probabilities p, string what)
    {
        Near(e!["w"], p.W, what + " w");
        Near(e["c"], p.C, what + " c");
        Near(e["d"], p.D, what + " d");
        Near(e["dd"], p.Dd, what + " dd");
    }

    static void SameModel(JsonNode? e, RatingModel m, string what)
    {
        Near(e!["b"], m.B, what + " b");
        Near(e["th"], m.Th, what + " th");
        Assert.Equal((int)e["n"]!, m.N);
        var rating = e["rating"]!.AsObject();
        Assert.Equal(rating.Select(x => x.Key).OrderBy(x => x, StringComparer.Ordinal), m.Rating.Keys.OrderBy(x => x, StringComparer.Ordinal));
        foreach (var (name, v) in rating) Near(v, m.Rating[name], what + " rating " + name);
    }

    [Fact]
    public void The_data_has_45_matches_and_a_correction_from_match_44()
    {
        Assert.Equal(45, Matches.Value.Count);
        Assert.Equal((int)Js.Value["adjustmentIndex"]!, Adj.Value!.IndexIn(Matches.Value));
    }

    [Fact]
    public void Standings_after_every_match_equal_the_javascript_table()
    {
        var expected = Js.Value["standings"]!.AsArray();
        Assert.Equal(expected.Count, Matches.Value.Count);
        for (var k = 0; k < expected.Count; k++)
        {
            var e = expected[k]!.AsArray();
            var rows = Standings.After(Matches.Value, k, Adj.Value);
            Assert.Equal(e.Count, rows.Count);
            for (var i = 0; i < e.Count; i++)
            {
                var x = e[i]!;
                var r = rows[i];
                var where = $"after match {k + 1}, row {i + 1}";
                Assert.True((string)x["name"]! == r.Name, $"{where}: name {x["name"]} v {r.Name}");
                Assert.True((int)x["P"]! == r.P && (int)x["W"]! == r.W && (int)x["D"]! == r.D && (int)x["L"]! == r.L && (int)x["Pts"]! == r.Pts,
                    $"{where}: counts for {r.Name}");
                Assert.True((bool)x["adj"]! == r.Adj && (int)x["rank"]! == r.Rank, $"{where}: rank or correction mark for {r.Name}");
            }
        }
    }

    [Fact]
    public void The_final_table_without_corrections_differs_only_for_the_corrected_players()
    {
        var with = Standings.After(Matches.Value, 44, Adj.Value).ToDictionary(r => r.Name);
        var without = Standings.After(Matches.Value, 44, null).ToDictionary(r => r.Name);
        var changed = with.Keys.Where(n => with[n] with { Rank = 0 } != without[n] with { Rank = 0 }).OrderBy(n => n).ToList();
        Assert.Equal(new[] { "Alex W", "Colin" }, changed);
        Assert.Equal(with["Colin"].W, without["Colin"].W + 1);
        Assert.Equal(with["Colin"].D, without["Colin"].D - 1);
    }

    [Fact]
    public void Title_race_rows_equal_the_javascript_rows()
    {
        var expected = Js.Value["race"]!.AsArray();
        var rows = TitleRace.Rows(Matches.Value, Adj.Value);
        Assert.Equal(expected.Count, rows.Count);
        for (var i = 0; i < rows.Count; i++)
        {
            var pts = expected[i]!["pts"]!.AsObject();
            var rank = expected[i]!["rank"]!.AsObject();
            Assert.Equal(pts.Select(x => x.Key).OrderBy(x => x), rows[i].Pts.Keys.OrderBy(x => x));
            foreach (var (name, v) in pts) Assert.True((int)v! == rows[i].Pts[name], $"match {i + 1}: points of {name}");
            foreach (var (name, v) in rank) Assert.True((int)v! == rows[i].Rank[name], $"match {i + 1}: rank of {name}");
        }
    }

    [Fact]
    public void The_heat_map_equals_the_javascript_heat_map()
    {
        var e = Js.Value["heat"]!;
        var h = HeatMap.Compute(Matches.Value);
        var heat = e["heat"]!;
        Assert.Equal(heat["players"]!.AsArray().Select(x => (string)x!), h.Players);
        Assert.Equal(heat["games"]!.AsArray().Select(x => (int)x!), h.Games);
        var mat = heat["mat"]!.AsArray();
        for (var i = 0; i < mat.Count; i++) Assert.Equal(mat[i]!.AsArray().Select(x => (int)x!), h.Matrix[i]);
        foreach (var (key, list) in new[] { ("top", h.Top), ("low", h.Low) })
        {
            var pairs = heat[key]!.AsArray();
            Assert.Equal(pairs.Count, list.Count);
            for (var i = 0; i < pairs.Count; i++)
                Assert.Equal(((int)pairs[i]![0]!, (string)pairs[i]![1]!, (string)pairs[i]![2]!), (list[i].Games, list[i].A, list[i].B));
        }
        Assert.Equal((int)e["thr"]!, h.Threshold);
        Assert.Equal((int)e["nreg"]!, h.RegularCount);
    }

    [Fact]
    public void Every_player_profile_equals_the_javascript_profile()
    {
        var profiles = Js.Value["profiles"]!.AsObject();
        Assert.Equal(25, profiles.Count);
        foreach (var (player, e) in profiles)
        {
            var p = PlayerProfile.For(Matches.Value, player);
            Assert.Equal(((int)e!["P"]!, (int)e["W"]!, (int)e["D"]!, (int)e["L"]!), (p.P, p.W, p.D, p.L));
            foreach (var (key, dict) in new[] { ("tog", p.WithTeamMates), ("opp", p.Against) })
            {
                var x = e[key]!.AsObject();
                Assert.Equal(x.Select(k => k.Key).OrderBy(k => k, StringComparer.Ordinal), dict.Keys.OrderBy(k => k, StringComparer.Ordinal));
                foreach (var (n, v) in x)
                    Assert.Equal(((int)v!["g"]!, (int)v["W"]!, (int)v["D"]!, (int)v["L"]!), (dict[n].Games, dict[n].W, dict[n].D, dict[n].L));
            }
        }
    }

    [Fact]
    public void Elo_that_carries_over_equals_the_python_ratings()
    {
        var seasons = DataFiles.ListSeasons(Support.DataRoot)
            .Select(s => (int.Parse(s), (IReadOnlyList<Match>)Match.ParseAll(DataFiles.LoadSeason(Support.DataRoot, s).Matches))).ToList();
        var snaps = Elo.Carried(seasons);
        var expected = Support.Reference("elo-carried.json").AsArray();
        Assert.Equal(expected.Count, snaps.Count);
        for (var s = 0; s < snaps.Count; s++)
        {
            Assert.Equal((int)expected[s]!["season"]!, snaps[s].Season);
            var players = expected[s]!["players"]!.AsArray();
            Assert.Equal(players.Count, snaps[s].Players.Count);
            for (var i = 0; i < players.Count; i++)
            {
                var e = players[i]!;
                var a = snaps[s].Players[i];
                Assert.Equal((string)e["name"]!, a.Name);
                Near(e["rating"], a.Rating, a.Name + " rating");
                Near(e["peak"], a.Peak, a.Name + " peak");
                Assert.Equal(((int)e["games"]!, (int)e["rank"]!, (int)e["of"]!), (a.Games, a.Rank, a.Of));
            }
        }
    }

    [Fact]
    public void Elo_carries_the_rating_into_the_next_season()
    {
        var m = Matches.Value;
        var seasons = new List<(int, IReadOnlyList<Match>)> { (2026, m), (2027, m.Take(3).ToList()) };
        var carried = Elo.Carried(seasons);
        var alone = Elo.Carried(new List<(int, IReadOnlyList<Match>)> { (2027, m.Take(3).ToList()) });
        Assert.Equal(2, carried.Count);
        var player = m[0].Whites[0];
        Assert.NotEqual(alone[0].Players.Single(x => x.Name == player).Rating, carried[1].Players.Single(x => x.Name == player).Rating);
        // Colin played 44 of the 45 matches in 2026 and 3 of the first 3 in the second season.
        Assert.Equal(44 + 3, carried[1].Players.Single(x => x.Name == "Colin").Games);
    }

    [Fact]
    public void The_season_with_no_matches_gives_no_snapshot()
    {
        var snaps = Elo.Carried(new List<(int, IReadOnlyList<Match>)> { (2026, Matches.Value), (2027, new List<Match>()) });
        Assert.Single(snaps);
    }

    [Fact]
    public void The_predictor_model_equals_the_javascript_model()
    {
        SameModel(Js.Value["model"], Predictor.Fit(Matches.Value, FitOptions.App), "model");
    }

    [Fact]
    public void Predictions_equal_the_javascript_predictions()
    {
        var model = Predictor.Fit(Matches.Value, FitOptions.App);
        var boots = Predictor.BootModels(Matches.Value, FitOptions.App, 40);
        foreach (var c in Js.Value["predictions"]!.AsArray())
        {
            var w = c!["whites"]!.AsArray().Select(x => (string)x!).ToList();
            var k = c["colours"]!.AsArray().Select(x => (string)x!).ToList();
            SameProbabilities(c["p"], Predictor.Predict(model, w, k), "prediction");
            var eb = c["boots"]!.AsArray();
            for (var i = 0; i < boots.Count; i++) SameProbabilities(eb[i], Predictor.Predict(boots[i], w, k), "boot " + i);
        }
    }

    [Fact]
    public void Resampled_models_equal_the_javascript_models()
    {
        var boots = Predictor.BootModels(Matches.Value, FitOptions.App, 40);
        var expected = Js.Value["boots"]!.AsArray();
        Assert.Equal(expected.Count, boots.Count);
        for (var i = 0; i < boots.Count; i++) SameModel(expected[i], boots[i], "boot " + i);
    }

    [Fact]
    public void Walk_forward_predictions_equal_the_javascript_predictions()
    {
        var wf = Predictor.WalkForward(Matches.Value, FitOptions.App, 10);
        var expected = Js.Value["walkForward"]!.AsArray();
        Assert.Equal(expected.Count, wf.Count);
        for (var i = 0; i < wf.Count; i++)
        {
            if (expected[i] is null) { Assert.Null(wf[i]); continue; }
            Assert.NotNull(wf[i]);
            Near(expected[i]!["w"], wf[i]!.W, $"match {i + 1} w");
            Near(expected[i]!["c"], wf[i]!.C, $"match {i + 1} c");
            Near(expected[i]!["d"], wf[i]!.D, $"match {i + 1} d");
        }
    }

    [Fact]
    public void The_backtest_equals_the_javascript_backtest_and_the_known_golden_case()
    {
        var b = Predictor.Run(Matches.Value, FitOptions.App, 14);
        var e = Js.Value["backtest"]!;
        Assert.Equal(((int)e["start"]!, (int)e["n"]!, (int)e["dec"]!, (int)e["hit"]!, (int)e["hitC"]!), (b.Start, b.N, b.Dec, b.Hit, b.HitC));
        Near(e["ll"], b.Ll, "ll");
        Near(e["base"], b.Base, "base");
        // The golden case of the old tests: the model picked 15 of 25 decisive matches. Colours won 16 of them.
        Assert.Equal((15, 25, 16), (b.Hit, b.Dec, b.HitC));
    }

    [Fact]
    public void The_random_numbers_equal_the_javascript_generator()
    {
        // Values made with node from the earlier JavaScript mulberry function.
        var r = new Predictor.Mulberry(12345);
        foreach (var e in new[] { 0.97972826776094735, 0.30675226449966431, 0.48420542152598500, 0.81793441250920296 })
            Near(e, r.Next(), "mulberry(12345)");
        var big = new Predictor.Mulberry(unchecked((int)0xFFFFFFFF));
        Near(0.89642261411063373, big.Next(), "mulberry(-1) first");
        Near(0.18947825673967600, big.Next(), "mulberry(-1) second");
    }

    [Fact]
    public void Team_picker_options_equal_the_javascript_options()
    {
        var model = Predictor.Fit(Matches.Value, FitOptions.App);
        foreach (var c in Js.Value["picker"]!.AsArray())
        {
            var players = c!["players"]!.AsArray().Select(x => (string)x!).ToList();
            var label = string.Join(",", players) + " extra=" + (string)c["extra"]!;
            var result = TeamPicker.Suggest(players, model, (string)c["extra"]!);
            Assert.True((int)c["total"]! == result.Total, $"{label}: total");
            var options = c["options"]!.AsArray();
            Assert.True(options.Count == result.Options.Count, $"{label}: option count");
            for (var i = 0; i < options.Count; i++)
            {
                var e = options[i]!;
                var o = result.Options[i];
                Assert.True(e["w"]!.AsArray().Select(x => (string)x!).SequenceEqual(o.Whites), $"{label}: option {i + 1} whites");
                Assert.True(e["c"]!.AsArray().Select(x => (string)x!).SequenceEqual(o.Colours), $"{label}: option {i + 1} colours");
                Near(e["gap"], o.Gap, $"{label}: option {i + 1} gap");
                Near(e["p"]!["w"], o.P.W, $"{label}: option {i + 1} w");
                Near(e["p"]!["c"], o.P.C, $"{label}: option {i + 1} c");
                Near(e["p"]!["d"], o.P.D, $"{label}: option {i + 1} d");
            }
        }
    }

    [Fact]
    public void The_picker_rule_puts_Tony_on_Whites_and_Jon_C_on_Colours()
    {
        var model = Predictor.Fit(Matches.Value, FitOptions.App);
        var res = TeamPicker.Suggest(new[] { "Tony", "Jon C", "Colin", "Matt", "Carl", "Joe" }, model);
        Assert.True(res.RuleApplies);
        Assert.All(res.Options, o => { Assert.Contains("Tony", o.Whites); Assert.Contains("Jon C", o.Colours); });
        var free = TeamPicker.Suggest(new[] { "Tony", "Colin", "Matt", "Carl", "Joe", "Sam" }, model);
        Assert.False(free.RuleApplies);
    }

    [Fact]
    public void Shuffle_gives_five_close_options_ordered_by_balance()
    {
        var model = Predictor.Fit(Matches.Value, FitOptions.App);
        var all = TeamPicker.Suggest(new[] { "Colin", "Matt", "Carl", "Joe", "Alex W", "Tom W", "Sam", "Paul B" }, model, take: int.MaxValue).Options;
        Assert.Equal(70, all.Count);
        var pick = TeamPicker.Shuffled(all, new Random(1));
        Assert.Equal(5, pick.Count);
        Assert.Equal(pick.OrderBy(o => o.Gap).Select(o => o.Gap), pick.Select(o => o.Gap));
        Assert.All(pick, o => Assert.Contains(all, x => x.Whites.SequenceEqual(o.Whites)));
        var pool = all.Where(o => Math.Abs(o.P.W - o.P.C) <= 0.06).ToList();
        if (pool.Count >= 5) Assert.All(pick, o => Assert.True(Math.Abs(o.P.W - o.P.C) <= 0.06));
        Assert.Equal(pick.Select(o => string.Join(",", o.Whites)), TeamPicker.Shuffled(all, new Random(1)).Select(o => string.Join(",", o.Whites)));
    }

    [Fact]
    public void Shuffle_with_few_options_uses_the_ten_most_balanced()
    {
        var model = Predictor.Fit(Matches.Value, FitOptions.App);
        var all = TeamPicker.Suggest(new[] { "Colin", "Matt", "Carl", "Joe" }, model, take: int.MaxValue).Options;
        Assert.Equal(6, all.Count);
        Assert.Equal(5, TeamPicker.Shuffled(all, new Random(3)).Count);
    }

    [Fact]
    public void The_picker_stops_above_16_players()
    {
        var model = Predictor.Fit(Matches.Value, FitOptions.App);
        Assert.Throws<ArgumentException>(() => TeamPicker.Suggest(Enumerable.Range(0, 17).Select(i => "P" + i), model));
    }
}
