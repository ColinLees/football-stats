using Football.Core.Model;

namespace Football.Core.Stats;

/// <summary>Games together, or against, with the wins, draws and losses of the player being looked at.</summary>
public sealed class Record
{
    public int Games { get; set; }
    public int W { get; set; }
    public int D { get; set; }
    public int L { get; set; }

    public void Add(char result)
    {
        Games++;
        if (result == 'W') W++; else if (result == 'D') D++; else L++;
    }
}

public sealed class ProfileResult
{
    public int P { get; set; }
    public int W { get; set; }
    public int D { get; set; }
    public int L { get; set; }
    public Dictionary<string, Record> WithTeamMates { get; } = new();
    public Dictionary<string, Record> Against { get; } = new();
}

/// <summary>One player's record. </summary>
public static class PlayerProfile
{
    public static ProfileResult For(IReadOnlyList<Match> matches, string player)
    {
        var o = new ProfileResult();
        static void Add(Dictionary<string, Record> t, string n, char r)
        {
            if (!t.TryGetValue(n, out var x)) t[n] = x = new Record();
            x.Add(r);
        }
        foreach (var m in matches)
        {
            char side = m.Whites.Contains(player) ? 'W' : m.Colours.Contains(player) ? 'C' : ' ';
            if (side == ' ') continue;
            var r = m.ResultFor(side);
            o.P++;
            if (r == 'W') o.W++; else if (r == 'D') o.D++; else o.L++;
            foreach (var n in side == 'W' ? m.Whites : m.Colours) if (n != player) Add(o.WithTeamMates, n, r);
            foreach (var n in side == 'W' ? m.Colours : m.Whites) Add(o.Against, n, r);
        }
        return o;
    }
}
