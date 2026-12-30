using System.Text;
using System.Text.Json.Nodes;

namespace Football.Core.Json;

/// <summary>
/// Text for a JSON value the way Python prints it. The validator messages use this,
/// so they stay the same as the messages of the old Python tool.
/// </summary>
public static class PyText
{
    /// <summary>Python str(): text is shown as it is.</summary>
    public static string Str(JsonNode? node) => node is JsonValue v && v.TryGetValue<string>(out var s) ? s : Repr(node);

    /// <summary>Python repr(): None, True, 5, 'text', [..], {..}.</summary>
    public static string Repr(JsonNode? node)
    {
        switch (node)
        {
            case null: return "None";
            case JsonArray a: return "[" + string.Join(", ", a.Select(Repr)) + "]";
            case JsonObject o: return "{" + string.Join(", ", o.Select(p => Quote(p.Key) + ": " + Repr(p.Value))) + "}";
            case JsonValue v:
                if (v.TryGetValue<string>(out var s)) return Quote(s);
                if (v.TryGetValue<bool>(out var b)) return b ? "True" : "False";
                return CanonicalJson.NumberText(v);
        }
        return "None";
    }

    public static string Quote(string s)
    {
        var q = s.Contains('\'') && !s.Contains('"') ? '"' : '\'';
        var sb = new StringBuilder().Append(q);
        foreach (var c in s)
        {
            if (c == q || c == '\\') sb.Append('\\').Append(c);
            else if (c == '\n') sb.Append("\\n");
            else if (c == '\r') sb.Append("\\r");
            else if (c == '\t') sb.Append("\\t");
            else if (c < ' ' || c == 0x7f) sb.Append("\\x").Append(((int)c).ToString("x2"));
            else sb.Append(c);
        }
        return sb.Append(q).ToString();
    }
}
