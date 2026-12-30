using System.Net.Http.Json;
using System.Text.Json.Nodes;
using Football.Core.Json;
using Football.Core.Model;
using Microsoft.JSInterop;

namespace Football.Web.Services;

/// <summary>
/// Matches added in this browser that are not saved to the project yet (local mode only).
/// They are kept in browser storage, and every page shows them together with the saved matches.
/// </summary>
public sealed class LocalState(SiteData data, IJSRuntime js, HttpClient http)
{
    const string Key = "tuesdayFootballAddedMatches";

    bool _loaded;

    public List<JsonObject> Added { get; private set; } = new();

    /// <summary>False when the browser did not keep the added matches.</summary>
    public bool CanStore { get; private set; } = true;

    public async Task Init()
    {
        if (_loaded || !data.LocalMode) return;
        _loaded = true;
        try
        {
            var text = await js.InvokeAsync<string?>("footballStore.get", Key);
            Added = text is null ? new() : JsonNode.Parse(text)!.AsArray().Select(m => (JsonObject)m!).ToList();
        }
        catch (Exception e) when (e is System.Text.Json.JsonException or InvalidCastException) { Added = new(); }
        // A locked season takes no new matches, so added matches kept for it are dropped.
        var locked = data.Years.Where(y => data.Season(y).Locked).Select(y => y.ToString()).ToHashSet();
        var before = Added.Count;
        Added.RemoveAll(m => locked.Contains(((string)m["match_date"]!)[..4]));
        Apply();
        if (Added.Count != before) await Store();
    }

    /// <summary>Show the added matches again, after the data files were read again.</summary>
    public void Reapply() => Apply();

    void Apply() => data.ApplyAdded(Added.Select(Match.Parse));

    async Task Store() => CanStore = await js.InvokeAsync<bool>("footballStore.set", Key, Added.ToJsonArray().ToJsonString());

    public async Task Add(JsonObject match)
    {
        Added.Add(match);
        Apply();
        await Store();
    }

    public async Task RemoveAt(int index)
    {
        Added.RemoveAt(index);
        Apply();
        await Store();
    }

    public async Task Clear()
    {
        Added.Clear();
        Apply();
        await Store();
    }

    /// <summary>Remove the added matches of one year after they were saved to the project.</summary>
    public async Task RemoveYear(string year)
    {
        Added.RemoveAll(m => ((string)m["match_date"]!).StartsWith(year));
        Apply();
        await Store();
    }

    /// <summary>The server's answer to a save request.</summary>
    public async Task<JsonObject> Save(int season, IEnumerable<JsonObject> matches, bool publish)
    {
        var body = new JsonObject
        {
            ["season"] = season,
            ["new_matches"] = new JsonArray(matches.Select(m => (JsonNode)m.DeepClone()).ToArray()),
            ["publish"] = publish,
        };
        var response = await http.PostAsJsonAsync("api/save", body);
        return await response.Content.ReadFromJsonAsync<JsonObject>() ?? new JsonObject { ["ok"] = false, ["message"] = "The server gave no answer." };
    }
}

static class JsonListExtensions
{
    public static JsonArray ToJsonArray(this IEnumerable<JsonObject> items) => new(items.Select(i => (JsonNode)i.DeepClone()).ToArray());
}
