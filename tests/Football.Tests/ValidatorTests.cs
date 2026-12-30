using System.Text.Json.Nodes;
using Football.Core.Data;
using Football.Core.Validation;

namespace Football.Tests;

public class ValidatorTests
{
    public static IEnumerable<object[]> Cases(string kind) =>
        Support.Reference("validator-cases.json").AsArray()
            .Where(c => (string)c!["kind"]! == kind)
            .Select(c => new object[] { (string)c!["name"]! });

    public static IEnumerable<object[]> ValidateCases() => Cases("validate");
    public static IEnumerable<object[]> AdjustmentCases() => Cases("adjustments");
    public static IEnumerable<object[]> LockCases() => Cases("lock");

    static JsonObject Find(string kind, string name) =>
        Support.Reference("validator-cases.json").AsArray().Select(c => c!.AsObject())
            .Single(c => (string)c["kind"]! == kind && (string)c["name"]! == name);

    static List<string> Lines(JsonNode? n) => n!.AsArray().Select(x => (string)x!).ToList();

    [Theory, MemberData(nameof(ValidateCases))]
    public void Validate_gives_the_same_lines_as_python(string name)
    {
        var c = Find("validate", name);
        var res = Validator.Validate(c["meta"]!.AsObject(), c["matches"]!.AsArray(), c["players"] as JsonArray);
        Assert.Equal(Lines(c["errors"]), res.Errors);
        Assert.Equal(Lines(c["warnings"]), res.Warnings);
    }

    [Theory, MemberData(nameof(AdjustmentCases))]
    public void CheckAdjustments_gives_the_same_lines_as_python(string name)
    {
        var c = Find("adjustments", name);
        var errors = Validator.CheckAdjustments(c["adjustments"] as JsonObject, (string)c["season"]!, c["matches"]!.AsArray(), c["players"] as JsonArray);
        Assert.Equal(Lines(c["errors"]), errors);
    }

    [Theory, MemberData(nameof(LockCases))]
    public void CheckLock_gives_the_same_lines_as_python(string name)
    {
        var c = Find("lock", name);
        var errors = Validator.CheckLock((string)c["season"]!, c["meta"]!.AsObject(), c["matches"], c["adjustments"]);
        Assert.Equal(Lines(c["errors"]), errors);
    }

    [Fact]
    public void The_real_data_has_no_errors_and_no_warnings()
    {
        var output = new StringWriter();
        var code = Validator.ValidateAll(Support.DataRoot, output);
        var lines = output.ToString().Split('\n', StringSplitOptions.RemoveEmptyEntries).Select(l => l.TrimEnd('\r')).ToList();
        Assert.Equal(0, code);
        Assert.Equal(new[]
        {
            "2026: 45 matches checked: 0 errors, 0 warnings.",
            "2027: 0 matches checked: 0 errors, 0 warnings.",
        }, lines);
    }

    [Fact]
    public void A_season_folder_is_found_only_when_it_has_matches_json()
    {
        Assert.Equal(new[] { "2026", "2027" }, DataFiles.ListSeasons(Support.DataRoot));
    }
}
