using System.Text.Json.Nodes;
using Football.Core.Data;
using Football.Core.Validation;

namespace Football.Tests;

public class LockChecksumTests
{
    public static IEnumerable<object[]> Cases() =>
        Support.Reference("checksums.json").AsArray().Select(c => new object[] { (string)c!["name"]! });

    [Theory, MemberData(nameof(Cases))]
    public void The_checksum_equals_the_python_checksum(string name)
    {
        var c = Support.Reference("checksums.json").AsArray().Single(x => (string)x!["name"]! == name)!;
        Assert.Equal((string)c["checksum"]!, Validator.LockChecksum(c["matches"], c["adjustments"]));
    }

    [Fact]
    public void The_2026_checksum_equals_the_stored_checksum_of_the_locked_season()
    {
        var file = DataFiles.LoadSeason(Support.DataRoot, "2026");
        var adj = DataFiles.LoadAdjustments(Support.DataRoot, "2026");
        Assert.True(file.Meta["locked"]!.GetValue<bool>());
        Assert.Equal((string)file.Meta["lock_checksum"]!, Validator.LockChecksum(file.Matches, adj));
    }
}
