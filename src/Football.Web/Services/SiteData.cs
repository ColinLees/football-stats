using System.Net.Http.Json;
using System.Text.Json.Nodes;
using Football.Core.Model;
using Football.Core.Stats;

namespace Football.Web.Services;

/// <summary>One season of data.</summary>
public sealed class SeasonData
{
    public required int Year { get; init; }
    public required bool Upcoming { get; init; }
    public required bool Locked { get; init; }
    /// <summary>The matches in the data files.</summary>
    public required IReadOnlyList<Match> BaseMatches { get; init; }
    /// <summary>The saved matches, and in local mode the matches added in this browser that are not saved yet.</summary>
    public IReadOnlyList<Match> Matches { get; set; } = default!;
    public Adjustments? Adjustments { get; init; }
    public int AdjustmentIndex => Adjustments.IndexOrNever(Matches);
}

/// <summary>Reads the data files that "football build-data" copied to the site (data/index.json and the season files).</summary>
public sealed class SiteData(HttpClient http)
{
    readonly Dictionary<int, SeasonData> _seasons = new();
    List<(int Year, bool Upcoming)>? _index;
    Task? _loading;

    /// <summary>Every season, newest first.</summary>
    public IReadOnlyList<int> Years => _index!.Select(s => s.Year).OrderByDescending(y => y).ToList();

    /// <summary>The newest season that has matches.</summary>
    public int Latest { get; private set; }

    /// <summary>A season has not started when it has no match, saved or added.</summary>
    public bool IsUpcoming(int year) => _seasons[year].Matches.Count == 0;

    /// <summary>True when the site runs with the local server (football serve). The local tabs and the Save buttons need it.</summary>
    public bool LocalMode { get; private set; }

    /// <summary>True when the project has a GitHub remote, so Save and publish can work.</summary>
    public bool CanPublish { get; private set; }

    /// <summary>The names in data/players.json.</summary>
    public IReadOnlyList<string> PlayerNames { get; private set; } = new List<string>();

    public bool Known(int year) => _index!.Any(s => s.Year == year);

    public Task EnsureIndex() => _loading ??= LoadIndex();

    /// <summary>Read the data files again, for example after a save.</summary>
    public async Task Reload()
    {
        _seasons.Clear();
        _elo = null;
        _loading = LoadIndex();
        await _loading;
    }

    async Task LoadIndex()
    {
        var index = await http.GetFromJsonAsync<JsonObject>("data/index.json") ?? throw new InvalidDataException("data/index.json is empty.");
        _index = index["seasons"]!.AsArray().Select(s => ((int)s!["year"]!, (bool)s["upcoming"]!)).ToList();
        Latest = (int)index["latest"]!;
        try
        {
            var status = await http.GetAsync("api/status");
            if (status.IsSuccessStatusCode && (status.Content.Headers.ContentType?.MediaType ?? "") == "application/json")
            {
                var st = await status.Content.ReadFromJsonAsync<JsonObject>();
                LocalMode = (bool?)st?["ok"] == true;
                CanPublish = (bool?)st?["can_publish"] == true;
            }
        }
        catch (HttpRequestException) { LocalMode = false; }
        PlayerNames = (await http.GetFromJsonAsync<JsonObject>("data/players.json"))!["players"]!.AsArray().Select(p => (string)p!["name"]!).ToList();
        foreach (var s in index["seasons"]!.AsArray())
            _seasons[(int)s!["year"]!] = await LoadSeason((int)s["year"]!, (bool)s["upcoming"]!, (bool)s["locked"]!, (bool)s["adjustments"]!);
    }

    async Task<SeasonData> LoadSeason(int year, bool upcoming, bool locked, bool hasAdjustments)
    {
        var file = await http.GetFromJsonAsync<JsonObject>($"data/seasons/{year}/matches.json")!;
        var matches = Match.ParseAll(file!["matches"]!.AsArray());
        Adjustments? adj = null;
        if (hasAdjustments)
            adj = Adjustments.Parse(await http.GetFromJsonAsync<JsonObject>($"data/seasons/{year}/adjustments.json"));
        return new SeasonData { Year = year, Upcoming = upcoming, Locked = locked, BaseMatches = matches, Matches = matches, Adjustments = adj };
    }

    public SeasonData Season(int year) => _seasons[year];

    List<EloSnapshot>? _elo;

    /// <summary>Show the matches added in this browser together with the saved matches. Call it again when the added matches change.</summary>
    public void ApplyAdded(IEnumerable<Match> added)
    {
        foreach (var season in _seasons.Values)
        {
            var mine = added.Where(m => m.Date.StartsWith(season.Year.ToString())).ToList();
            season.Matches = mine.Count == 0
                ? season.BaseMatches
                : season.BaseMatches.Concat(mine).Select((m, i) => (m, i)).OrderBy(t => t.m.Date, StringComparer.Ordinal).ThenBy(t => t.i).Select(t => t.m).ToList();
        }
        _elo = null;
    }

    /// <summary>Elo at the end of each season. Ratings carry over from season to season.</summary>
    public IReadOnlyList<EloSnapshot> Elo =>
        _elo ??= Football.Core.Stats.Elo.Carried(_seasons.Values.OrderBy(s => s.Year).Select(s => (s.Year, s.Matches)));
}
