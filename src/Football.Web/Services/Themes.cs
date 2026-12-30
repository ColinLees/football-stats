using Microsoft.JSInterop;

namespace Football.Web.Services;

public sealed record ThemeColours(string H, string Bg, string Card, string Bd, string Fg, string Mut);

public sealed record Theme(string Name, ThemeColours Light, ThemeColours Dark);

public sealed record ChartColours(string Up, string Dn, string[] S);

/// <summary>
/// The colour themes and the chart colours of the Settings tab, and the saved choice.
/// The values are the same as in the earlier JavaScript.
/// </summary>
public sealed class Themes(IJSRuntime js, SiteData data)
{
    public static readonly Dictionary<string, Theme> All = new()
    {
        ["pitch"] = new("Pitch green", new("15,110,86", "#fafaf8", "#ffffff", "#dcdcd6", "#1d1d1b", "#6b6b66"), new("80,200,160", "#161615", "#1f1f1d", "#35352f", "#ecece8", "#9a9a93")),
        ["ocean"] = new("Ocean blue", new("28,98,168", "#f6f9fc", "#ffffff", "#d5dfea", "#17202b", "#5f6e7e"), new("70,140,215", "#0f1620", "#17212d", "#2a3a4c", "#e6edf5", "#93a3b5")),
        ["sunset"] = new("Sunset orange", new("190,90,22", "#fcf8f4", "#ffffff", "#e8dccf", "#251a12", "#7a6a5c"), new("215,120,50", "#1a1410", "#241c16", "#43352a", "#f4ebe3", "#b0a092")),
        ["berry"] = new("Berry purple", new("140,55,130", "#fbf7fb", "#ffffff", "#e6d8e6", "#26172a", "#76637a"), new("170,95,165", "#181019", "#221829", "#3d2c40", "#f3e8f4", "#b09bb3")),
        ["rose"] = new("Rose red", new("190,50,85", "#fdf7f8", "#ffffff", "#ecd9dd", "#2a1519", "#7d6268"), new("215,85,120", "#1a1114", "#251a1e", "#432d34", "#f6e9ec", "#b39ba1")),
        ["slate"] = new("Slate grey", new("62,80,100", "#f6f7f8", "#ffffff", "#d9dde2", "#1b1f24", "#646c75"), new("105,130,160", "#14171a", "#1c2024", "#31373d", "#e8ebee", "#9aa3ac")),
        ["contrast"] = new("High contrast", new("0,0,0", "#ffffff", "#ffffff", "#555555", "#000000", "#333333"), new("70,130,240", "#000000", "#000000", "#aaaaaa", "#ffffff", "#dddddd")),
    };

    public static readonly Dictionary<string, (string Name, ChartColours Light, ChartColours Dark)> Charts = new()
    {
        ["std"] = ("Standard (green and red)",
            new("#1b7f5c", "#c0504d", new[] { "#1b7f5c", "#c0504d", "#3b6fb6", "#c98a1b", "#8a5fb4", "#1f9bb0", "#b5547a", "#5c6b73" }),
            new("#3fb88f", "#e07a77", new[] { "#3fb88f", "#e07a77", "#6f9fe0", "#e0b04a", "#b393dc", "#52c5d8", "#e08bb0", "#a3b0b8" })),
        ["cb"] = ("Colour-blind friendly (blue and orange)",
            new("#0072B2", "#D55E00", new[] { "#0072B2", "#D55E00", "#009E73", "#E69F00", "#CC79A7", "#56B4E9", "#882255", "#555555" }),
            new("#56B4E9", "#E69F00", new[] { "#56B4E9", "#E69F00", "#4CC3A0", "#F0A8C8", "#B8A2F0", "#7FD3F7", "#E8837C", "#BBBBBB" })),
    };

    const string Key = "tuesdayFootballSettings";

    public string Mode { get; private set; } = "system"; // system, light or dark
    public string Theme { get; private set; } = "pitch";
    public string Chart { get; private set; } = "std";
    public bool SystemIsDark { get; private set; }

    public event Action? Changed;

    bool _loaded;

    public async Task Init()
    {
        if (_loaded || !data.LocalMode) return;
        _loaded = true;
        var text = await js.InvokeAsync<string?>("footballStore.get", Key);
        if (text is not null)
        {
            try
            {
                var o = System.Text.Json.Nodes.JsonNode.Parse(text)!.AsObject();
                if ((string?)o["mode"] is "system" or "light" or "dark") Mode = (string)o["mode"]!;
                if ((string?)o["theme"] is { } t && All.ContainsKey(t)) Theme = t;
                if ((string?)o["chart"] is { } c && Charts.ContainsKey(c)) Chart = c;
            }
            catch (Exception e) when (e is System.Text.Json.JsonException or InvalidOperationException) { }
        }
        SystemIsDark = await js.InvokeAsync<bool>("footballIsDark");
        await js.InvokeVoidAsync("footballWatchDark", DotNetObjectReference.Create(this));
        await Apply();
    }

    [JSInvokable]
    public async Task SystemModeChanged()
    {
        SystemIsDark = await js.InvokeAsync<bool>("footballIsDark");
        if (Mode == "system") await Apply();
    }

    public bool Dark => Mode == "system" ? SystemIsDark : Mode == "dark";

    static string Rgb(string hex) => string.Join(",", new[] { 1, 3, 5 }.Select(i => Convert.ToInt32(hex.Substring(i, 2), 16)));

    public Dictionary<string, string> Variables()
    {
        var dark = Dark;
        var v = dark ? All[Theme].Dark : All[Theme].Light;
        var c = dark ? Charts[Chart].Dark : Charts[Chart].Light;
        var o = new Dictionary<string, string>
        {
            ["--bg"] = v.Bg, ["--card"] = v.Card, ["--bd"] = v.Bd, ["--fg"] = v.Fg, ["--mut"] = v.Mut, ["--h"] = v.H,
            ["--up"] = c.Up, ["--dn"] = c.Dn, ["--upc"] = Rgb(c.Up), ["--dnc"] = Rgb(c.Dn),
            ["--onacc"] = dark ? "#111111" : "#ffffff", ["--pw"] = c.S[2], ["--pc"] = c.S[3],
        };
        for (var i = 0; i < c.S.Length; i++) o["--s" + i] = c.S[i];
        return o;
    }

    public async Task Apply()
    {
        await js.InvokeVoidAsync("footballTheme", Variables(), Dark ? "dark" : "light");
        Changed?.Invoke();
    }

    async Task Save() => await js.InvokeAsync<bool>("footballStore.set", Key, System.Text.Json.JsonSerializer.Serialize(new { mode = Mode, theme = Theme, chart = Chart }));

    public async Task SetMode(string m) { Mode = m; await Save(); await Apply(); }
    public async Task SetTheme(string t) { Theme = t; await Save(); await Apply(); }
    public async Task SetChart(string c) { Chart = c; await Save(); await Apply(); }
    public async Task Reset() { Mode = "system"; Theme = "pitch"; Chart = "std"; await Save(); await Apply(); }
}
