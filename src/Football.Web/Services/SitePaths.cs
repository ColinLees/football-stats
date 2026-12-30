using Microsoft.AspNetCore.Components;

namespace Football.Web.Services;

/// <summary>The pages of the site, and the links between them. The newest season is at the root. Other seasons are under /year.</summary>
public sealed class SitePaths(NavigationManager nav, SiteData data)
{
    public sealed record PageInfo(string Slug, string Title, string About);

    public static readonly PageInfo[] Pages =
    {
        new("league-table", "Player league table", "Points, wins and draws for each player, match by match."),
        new("title-race", "Title race", "How each player's points and rank changed over the season."),
        new("player-profile", "Player profile", "A player's most regular team mates and head to head record."),
        new("teammate-heatmap", "Teammate heat map", "How often each pair of players shared a team."),
    };

    /// <summary>The tabs that only show when the site runs with the local server.</summary>
    public static readonly PageInfo[] LocalPages =
    {
        new("match-predictor", "Match predictor", "The chances of a Whites win, a draw or a Colours win."),
        new("team-picker", "Team picker", "Balanced teams for the players who are playing."),
        new("add-game-day", "Add a game day", "Add the result of a match."),
        new("settings", "Settings", "Colours and appearance."),
    };

    /// <summary>The path (from the site root) of a page of a season. An empty slug is the home page.</summary>
    public string Href(int year, string slug)
    {
        var path = year == data.Latest ? slug : $"{year}/{slug}".TrimEnd('/');
        return path;
    }

    /// <summary>The season of the current address: a number in the first part of the path, or the newest season.</summary>
    public int YearOf(string absoluteUri)
    {
        var rel = nav.ToBaseRelativePath(absoluteUri);
        var first = rel.Split('?', '#')[0].Split('/')[0];
        return int.TryParse(first, out var y) && data.Known(y) ? y : data.Latest;
    }

    /// <summary>The last part of the path without .html, such as league-table. Empty for a home page.</summary>
    public string SlugOf(string absoluteUri)
    {
        var parts = nav.ToBaseRelativePath(absoluteUri).Split('?', '#')[0].Split('/', StringSplitOptions.RemoveEmptyEntries);
        var last = parts.Length == 0 ? "" : parts[^1];
        if (int.TryParse(last, out _)) return "";
        return last.EndsWith(".html") ? last[..^5] : last;
    }
}
