using System.Text;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Football.Core.Json;

namespace Football.Core.Data;

/// <summary>Add a player to data/players.json. </summary>
public static class PlayerList
{
    public static string Add(string dataRoot, string rawName)
    {
        var path = Path.Combine(dataRoot, "players.json");
        var data = (JsonObject)DataFiles.LoadJson(path)!;
        var players = (JsonArray)data["players"]!;
        // Python str.split() with no argument splits on any white space and drops empty parts.
        var name = string.Join(' ', Regex.Split(rawName.Trim(), @"\s+").Where(x => x.Length > 0));
        foreach (var p in players)
        {
            var existing = (string)p!["name"]!;
            if (existing.ToLowerInvariant() == name.ToLowerInvariant())
                throw new ToolException($"Stopped: \"{name}\" is already used by the player \"{existing}\".");
        }
        players.Add(new JsonObject { ["name"] = name });
        File.WriteAllText(path, PyJson.Dump(data, 2), new UTF8Encoding(false));
        return $"Added \"{name}\". The list now has {players.Count} players.";
    }
}
