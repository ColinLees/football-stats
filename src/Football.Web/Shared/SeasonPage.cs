using Football.Web.Services;
using Microsoft.AspNetCore.Components;

namespace Football.Web.Shared;

/// <summary>The base of a page that shows one season. The season is in the address, or it is the newest season.</summary>
public abstract class SeasonPage : ComponentBase
{
    [Inject] protected SiteData Data { get; set; } = default!;
    [Inject] protected SitePaths Paths { get; set; } = default!;
    [Inject] protected NavigationManager Nav { get; set; } = default!;

    /// <summary>The year in the address, such as /2027/league-table. Null for the newest season.</summary>
    [Parameter] public int? Year { get; set; }

    protected int ResolvedYear => Year ?? Data.Latest;
    protected bool Known => Data.Known(ResolvedYear);
    protected SeasonData Season => Data.Season(ResolvedYear);

    /// <summary>The page shows the data only when the season exists and has matches.</summary>
    protected bool HasMatches => Known && !Data.IsUpcoming(ResolvedYear);

    protected static string Day(string date) => DateTime.ParseExact(date, "yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture)
        .ToString("d MMM", System.Globalization.CultureInfo.InvariantCulture);
}
