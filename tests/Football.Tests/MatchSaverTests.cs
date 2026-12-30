using System.Diagnostics;
using System.Text.Json.Nodes;
using Football.Core.Server;

namespace Football.Tests;

/// <summary>The save function works on a copy of the data in a temporary git repository with a local bare remote.</summary>
public sealed class MatchSaverTests : IDisposable
{
    readonly string _tmp = Path.Combine(Path.GetTempPath(), "football-save-" + Guid.NewGuid().ToString("N"));
    string Project => Path.Combine(_tmp, "project");
    readonly MatchSaver _saver;
    readonly ProcessGit _git;

    public MatchSaverTests()
    {
        Directory.CreateDirectory(Project);
        Copy(Support.DataRoot, Path.Combine(Project, "data"));
        _git = new ProcessGit(Project);
        Run(Project, "init", "-q", "-b", "main");
        Run(Project, "config", "user.email", "test@example.com");
        Run(Project, "config", "user.name", "Test");
        Run(Project, "config", "commit.gpgsign", "false");
        Run(Project, "config", "core.autocrlf", "false");
        Run(Project, "add", "-A");
        Run(Project, "commit", "-q", "-m", "start");
        var bare = Path.Combine(_tmp, "remote.git");
        Run(_tmp, "init", "-q", "--bare", "-b", "main", bare);
        Run(Project, "remote", "add", "origin", bare);
        _saver = new MatchSaver(Project, _git);
    }

    public void Dispose()
    {
        foreach (var f in Directory.GetFiles(_tmp, "*", SearchOption.AllDirectories)) File.SetAttributes(f, FileAttributes.Normal);
        Directory.Delete(_tmp, true);
    }

    static void Copy(string from, string to)
    {
        Directory.CreateDirectory(to);
        foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)));
        foreach (var d in Directory.GetDirectories(from)) Copy(d, Path.Combine(to, Path.GetFileName(d)));
    }

    static void Run(string dir, params string[] args)
    {
        var info = new ProcessStartInfo("git") { WorkingDirectory = dir, RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
        foreach (var a in args) info.ArgumentList.Add(a);
        using var p = Process.Start(info)!;
        p.StandardOutput.ReadToEnd(); p.StandardError.ReadToEnd();
        p.WaitForExit();
        Assert.Equal(0, p.ExitCode);
    }

    static JsonArray One(string date, string winner = "Whites", int? ws = 5, int? cs = 3, string[]? whites = null, string[]? colours = null) =>
        new() { new JsonObject
        {
            ["match_date"] = date,
            ["whites"] = new JsonArray((whites ?? new[] { "Tony", "Carl", "Joe" }).Select(x => (JsonNode)x).ToArray()),
            ["colours"] = new JsonArray((colours ?? new[] { "Colin", "Matt", "Sam" }).Select(x => (JsonNode)x).ToArray()),
            ["result"] = new JsonObject { ["winner"] = winner, ["whites_score"] = ws, ["colours_score"] = cs },
        } };

    string File2027 => Path.Combine(Project, "data", "seasons", "2027", "matches.json");

    [Fact]
    public void Status_says_the_branch_the_seasons_and_that_publishing_is_possible()
    {
        var s = _saver.Status("2026");
        Assert.Equal((2026, 45, true, "main", true), (s.Season, s.Matches, s.Locked, s.Branch, s.CanPublish));
        Assert.Equal(new[] { "2026", "2027" }, s.Seasons);
    }

    [Fact]
    public void A_first_match_in_the_empty_season_is_saved_and_committed()
    {
        var r = _saver.Save(2027, One("2027-01-05"), publish: false);
        Assert.Equal("Saved 1 match(es) and made a commit.", r.Message);
        Assert.False(r.CreatedSeason);
        var doc = JsonNode.Parse(File.ReadAllText(File2027))!;
        Assert.Equal(1, doc["matches"]!.AsArray().Count);
        Assert.Equal("Whites", (string)doc["matches"]![0]!["result"]!["winner"]!);
        Assert.Equal("Add match: 2027-01-05", _git.Run("log", "-1", "--format=%s").Output.Trim());
        Assert.Equal("", _git.Run("status", "--porcelain").Output.Trim());
    }

    [Fact]
    public void The_file_layout_is_the_same_as_the_python_server_wrote()
    {
        _saver.Save(2027, One("2027-01-05", "Draw", 2, 2), false);
        var text = File.ReadAllText(File2027).Replace("\r\n", "\n");
        Assert.StartsWith("{\n    \"schema_version\": 2,\n    \"season\": 2027,\n    \"matches\": [\n        {\n            \"match_date\": \"2027-01-05\",\n            \"whites\": [\n                \"Tony\",", text);
        Assert.EndsWith("    ]\n}\n", text);
    }

    [Fact]
    public void Publish_pushes_to_the_remote()
    {
        var r = _saver.Save(2027, One("2027-01-05"), publish: true);
        Assert.True(r.Pushed);
        Assert.Contains("Pushed to GitHub", r.Message);
        Assert.Equal(_git.Run("rev-parse", "HEAD").Output.Trim(), _git.Run("rev-parse", "origin/main").Output.Trim());
    }

    [Fact]
    public void A_match_in_a_new_year_creates_the_season()
    {
        var r = _saver.Save(2028, One("2028-01-04"), false);
        Assert.True(r.CreatedSeason);
        Assert.StartsWith("Created season 2028. ", r.Message);
        Assert.True(File.Exists(Path.Combine(Project, "data", "seasons", "2028", "matches.json")));
        Assert.Equal("Start season 2028 with match: 2028-01-04", _git.Run("log", "-1", "--format=%s").Output.Trim());
    }

    [Fact]
    public void A_locked_season_takes_no_matches()
    {
        var e = Assert.Throws<SaveException>(() => _saver.Save(2026, One("2026-12-22"), false));
        Assert.Equal(409, e.Status);
        Assert.StartsWith("Season 2026 is locked, so nothing was saved.", e.Message);
    }

    [Fact]
    public void A_season_older_than_the_newest_cannot_be_created()
    {
        var e = Assert.Throws<SaveException>(() => _saver.Save(2024, One("2024-01-02"), false));
        Assert.Equal("Season 2024 does not exist, and it is older than the newest season. Nothing was saved.", e.Message);
    }

    [Fact]
    public void Bad_data_is_refused_with_the_check_lines_and_nothing_changes()
    {
        var before = File.ReadAllText(File2027);
        var e = Assert.Throws<SaveException>(() => _saver.Save(2027, One("2027-01-05", whites: new[] { "Nobody", "Carl", "Joe" }), false));
        Assert.Equal(422, e.Status);
        Assert.Equal("The new matches did not pass the data checks. Nothing was saved.", e.Message);
        Assert.Contains(e.Details, d => d.Contains("\"Nobody\" is not in data/players.json"));
        Assert.Equal(before, File.ReadAllText(File2027));
    }

    [Fact]
    public void A_score_that_disagrees_with_the_winner_is_refused()
    {
        var e = Assert.Throws<SaveException>(() => _saver.Save(2027, One("2027-01-05", "Colours", 5, 3), false));
        Assert.Contains(e.Details, d => d.Contains("does not agree with the winner"));
    }

    [Fact]
    public void A_changed_file_that_is_not_committed_stops_the_save()
    {
        File.AppendAllText(File2027, "\n");
        var e = Assert.Throws<SaveException>(() => _saver.Save(2027, One("2027-01-05"), false));
        Assert.Equal(409, e.Status);
        Assert.Contains("has changes that are not committed", e.Message);
    }

    [Fact]
    public void Another_branch_stops_the_save()
    {
        Run(Project, "checkout", "-q", "-b", "other");
        var e = Assert.Throws<SaveException>(() => _saver.Save(2027, One("2027-01-05"), false));
        Assert.Equal("The project is on branch \"other\", not \"main\". Nothing was saved.", e.Message);
    }

    [Fact]
    public void No_matches_is_refused()
    {
        Assert.Equal("There are no new matches to save.", Assert.Throws<SaveException>(() => _saver.Save(2027, new JsonArray(), false)).Message);
    }

    [Fact]
    public void A_failed_commit_puts_the_file_back()
    {
        var failing = new MatchSaver(Project, new FailCommit(_git));
        var before = File.ReadAllText(File2027);
        var e = Assert.Throws<SaveException>(() => failing.Save(2027, One("2027-01-05"), false));
        Assert.Equal("The git commit failed, so the file was put back.", e.Message);
        Assert.Equal(before, File.ReadAllText(File2027));
    }

    sealed class FailCommit(IGit inner) : IGit
    {
        public GitResult Run(params string[] args) => args[0] == "commit" ? new GitResult(1, "", "hook failed") : inner.Run(args);
    }
}
