using Football.Core.Model;
using Football.Core.Stats;

namespace Football.Web.Services;

/// <summary>
/// The fitted predictor for a season. The fit is slow, so it is kept until the matches change.
/// The key is the season and the dates and winners of all matches.
/// </summary>
public sealed class ModelCache
{
    public sealed record Fitted(RatingModel Model, IReadOnlyList<RatingModel> Boots, Backtest Backtest);

    string? _key;
    Fitted? _fitted;
    string? _wfKey;
    List<Probabilities?>? _wf;
    string? _modelKey;
    RatingModel? _model;

    static string KeyOf(int year, IReadOnlyList<Match> d) => year + "|" + string.Join(",", d.Select(m => m.Date + m.Winner));

    /// <summary>Only the rating model, for the team picker.</summary>
    public RatingModel Model(int year, IReadOnlyList<Match> d)
    {
        var key = KeyOf(year, d);
        if (_modelKey != key) { _model = Predictor.Fit(d, FitOptions.App); _modelKey = key; }
        return _model!;
    }

    /// <summary>The model, the 40 resampled models and the backtest, for the match predictor.</summary>
    public Fitted Get(int year, IReadOnlyList<Match> d)
    {
        var key = KeyOf(year, d);
        if (_key != key)
        {
            _fitted = new Fitted(Model(year, d), Predictor.BootModels(d, FitOptions.App, 40), Predictor.Run(d, FitOptions.App, 14));
            _key = key;
        }
        return _fitted!;
    }

    /// <summary>The prediction for each match, made from the matches before it (from the 11th match on).</summary>
    public List<Probabilities?> WalkForward(int year, IReadOnlyList<Match> d)
    {
        var key = KeyOf(year, d);
        if (_wfKey != key) { _wf = Predictor.WalkForward(d, FitOptions.App, 10); _wfKey = key; }
        return _wf!;
    }
}

/// <summary>The teams chosen in the match predictor. The team picker fills them with "Open in predictor".</summary>
public sealed class TeamSelection
{
    public Dictionary<string, char> Teams { get; } = new();
    public List<string> Extra { get; } = new();

    /// <summary>The players chosen in the team picker, and the new names typed there.</summary>
    public HashSet<string> Playing { get; } = new();
    public List<string> PickerExtra { get; } = new();
}
