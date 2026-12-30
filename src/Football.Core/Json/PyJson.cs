using System.Text;
using System.Text.Json.Nodes;

namespace Football.Core.Json;

/// <summary>
/// Indented JSON in the layout of Python <c>json.dumps(x, indent=N, ensure_ascii=False)</c>, with a final new line.
/// The tools write data files with this, so a file written by C# and a file written by Python are the same.
/// Keys keep their order. The line end is always LF.
/// </summary>
public static class PyJson
{
    public static string Dump(JsonNode? node, int indent)
    {
        var sb = new StringBuilder();
        Append(sb, node, indent, 0);
        return sb.Append('\n').ToString();
    }

    static void Append(StringBuilder sb, JsonNode? node, int indent, int level)
    {
        var pad = new string(' ', indent * (level + 1));
        var end = new string(' ', indent * level);
        switch (node)
        {
            case null:
                sb.Append("null");
                break;
            case JsonObject o:
                if (o.Count == 0) { sb.Append("{}"); break; }
                sb.Append("{\n");
                var first = true;
                foreach (var p in o)
                {
                    if (!first) sb.Append(",\n");
                    first = false;
                    sb.Append(pad);
                    CanonicalJson.AppendString(sb, p.Key);
                    sb.Append(": ");
                    Append(sb, p.Value, indent, level + 1);
                }
                sb.Append('\n').Append(end).Append('}');
                break;
            case JsonArray a:
                if (a.Count == 0) { sb.Append("[]"); break; }
                sb.Append("[\n");
                for (var i = 0; i < a.Count; i++)
                {
                    if (i > 0) sb.Append(",\n");
                    sb.Append(pad);
                    Append(sb, a[i], indent, level + 1);
                }
                sb.Append('\n').Append(end).Append(']');
                break;
            case JsonValue v:
                if (v.TryGetValue<string>(out var s)) CanonicalJson.AppendString(sb, s);
                else if (v.TryGetValue<bool>(out var b)) sb.Append(b ? "true" : "false");
                else sb.Append(CanonicalJson.NumberText(v));
                break;
        }
    }
}
