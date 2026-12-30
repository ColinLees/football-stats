using System.Text.Json.Nodes;
using Football.Core;
using Football.Core.Data;
using Football.Core.Validation;

namespace Football.Tests;

/// <summary>The tools work on a copy of the data folder in a temporary folder.</summary>
public sealed class ToolTests : IDisposable
{
    readonly string _tmp = Path.Combine(Path.GetTempPath(), "football-tests-" + Guid.NewGuid().ToString("N"));
    string Data => Path.Combine(_tmp, "data");

    public ToolTests()
    {
        Copy(Support.DataRoot, Data);
    }

    public void Dispose() => Directory.Delete(_tmp, true);

    static void Copy(string from, string to)
    {
        Directory.CreateDirectory(to);
        foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)));
        foreach (var d in Directory.GetDirectories(from)) Copy(d, Path.Combine(to, Path.GetFileName(d)));
    }

    static string Text(string path) => File.ReadAllText(path).Replace("\r\n", "\n");

    string Matches(string season) => Path.Combine(Data, "seasons", season, "matches.json");

    [Fact]
    public void Unlock_then_lock_writes_the_same_file_as_the_project_file()
    {
        var before = Text(Matches("2026"));
        Assert.Equal("Season 2026 is unlocked. Lock it again when you finish.", SeasonLock.Unlock(Data, "2026"));
        var unlocked = Text(Matches("2026"));
        Assert.DoesNotContain("lock_checksum", unlocked);
        Assert.Equal("Season 2026 is locked (45 matches).", SeasonLock.Lock(Data, "2026"));
        Assert.Equal(before, Text(Matches("2026")));
    }

    [Fact]
    public void Unlock_of_a_season_that_is_not_locked_stops()
    {
        var e = Assert.Throws<ToolException>(() => SeasonLock.Unlock(Data, "2027"));
        Assert.Equal("Season 2027 is not locked.", e.Message);
    }

    [Fact]
    public void Lock_of_a_missing_season_stops()
    {
        var e = Assert.Throws<ToolException>(() => SeasonLock.Lock(Data, "1999"));
        Assert.Equal("No data found for season 1999.", e.Message);
    }

    [Fact]
    public void Lock_refuses_data_with_errors_and_leaves_the_file_alone()
    {
        SeasonLock.Unlock(Data, "2026");
        var doc = (JsonObject)JsonNode.Parse(File.ReadAllText(Matches("2026")))!;
        doc["matches"]![0]!["whites"]![0] = "Nobody";
        File.WriteAllText(Matches("2026"), doc.ToJsonString());
        var before = File.ReadAllText(Matches("2026"));
        var e = Assert.Throws<ToolException>(() => SeasonLock.Lock(Data, "2026"));
        Assert.StartsWith("The data has errors, so it was not locked:\n", e.Message);
        Assert.Contains("\"Nobody\" is not in data/players.json", e.Message);
        Assert.Equal(before, File.ReadAllText(Matches("2026")));
    }

    [Fact]
    public void A_change_to_a_locked_season_is_an_error_in_the_data_check()
    {
        var doc = (JsonObject)JsonNode.Parse(File.ReadAllText(Matches("2026")))!;
        doc["matches"]![0]!["result"]!["whites_score"] = 99;
        File.WriteAllText(Matches("2026"), doc.ToJsonString());
        var output = new StringWriter();
        Assert.Equal(1, Validator.ValidateAll(Data, output));
        Assert.Contains("is locked, but its matches or adjustments.json changed", output.ToString());
    }

    [Fact]
    public void AddPlayer_adds_a_clean_name_and_keeps_the_file_layout()
    {
        var msg = PlayerList.Add(Data, "  Zed   Zee ");
        Assert.Equal("Added \"Zed Zee\". The list now has 26 players.", msg);
        var text = Text(Path.Combine(Data, "players.json"));
        Assert.EndsWith("    {\n      \"name\": \"Zed Zee\"\n    }\n  ]\n}\n", text);
    }

    [Fact]
    public void AddPlayer_refuses_a_name_that_exists_in_any_letter_case()
    {
        var e = Assert.Throws<ToolException>(() => PlayerList.Add(Data, "colin"));
        Assert.Equal("Stopped: \"colin\" is already used by the player \"Colin\".", e.Message);
    }

    [Fact]
    public void BuildData_copies_the_data_and_writes_the_index()
    {
        var site = Path.Combine(_tmp, "site");
        PlayerList.Add(Data, "Zed");
        SiteData.Build(Data, site);
        Assert.True(File.Exists(Path.Combine(site, "players.json")));
        Assert.True(File.Exists(Path.Combine(site, "seasons", "2026", "matches.json")));
        Assert.True(File.Exists(Path.Combine(site, "seasons", "2026", "adjustments.json")));
        Assert.False(File.Exists(Path.Combine(site, "seasons", "2027", "adjustments.json")));
        var index = JsonNode.Parse(File.ReadAllText(Path.Combine(site, "index.json")))!;
        Assert.Equal(2026, (int)index["latest"]!);
        var seasons = index["seasons"]!.AsArray();
        Assert.Equal(2, seasons.Count);
        Assert.Equal(45, (int)seasons[0]!["matches"]!);
        Assert.True((bool)seasons[0]!["locked"]!);
        Assert.True((bool)seasons[0]!["adjustments"]!);
        Assert.False((bool)seasons[1]!["adjustments"]!);
        Assert.False((bool)seasons[0]!["upcoming"]!);
        Assert.True((bool)seasons[1]!["upcoming"]!);
    }

    [Fact]
    public void BuildData_removes_a_season_that_no_longer_exists()
    {
        var site = Path.Combine(_tmp, "site");
        SiteData.Build(Data, site);
        Directory.Delete(Path.Combine(Data, "seasons", "2027"), true);
        SiteData.Build(Data, site);
        Assert.False(Directory.Exists(Path.Combine(site, "seasons", "2027")));
    }
}
