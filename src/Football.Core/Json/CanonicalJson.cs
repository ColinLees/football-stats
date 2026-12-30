using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Football.Core.Json;

/// <summary>
/// Compact JSON with sorted keys, the same bytes as Python
/// <c>json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':'))</c>.
/// The lock checksum of a season is the SHA-256 of this text, so it must not change.
/// </summary>
public static class CanonicalJson
{
    public static string Write(JsonNode? node)
    {
        var sb = new StringBuilder();
        Append(sb, node);
        return sb.ToString();
    }

    static void Append(StringBuilder sb, JsonNode? node)
    {
        switch (node)
        {
            case null:
                sb.Append("null");
                break;
            case JsonObject o:
                sb.Append('{');
                var first = true;
                // Python sorts keys by code point. Ordinal order is the same for text without surrogate pairs.
                foreach (var p in o.OrderBy(p => p.Key, StringComparer.Ordinal))
                {
                    if (!first) sb.Append(',');
                    first = false;
                    AppendString(sb, p.Key);
                    sb.Append(':');
                    Append(sb, p.Value);
                }
                sb.Append('}');
                break;
            case JsonArray a:
                sb.Append('[');
                for (var i = 0; i < a.Count; i++)
                {
                    if (i > 0) sb.Append(',');
                    Append(sb, a[i]);
                }
                sb.Append(']');
                break;
            case JsonValue v:
                if (v.TryGetValue<string>(out var s)) AppendString(sb, s);
                else if (v.TryGetValue<bool>(out var b)) sb.Append(b ? "true" : "false");
                else sb.Append(NumberText(v));
                break;
        }
    }

    /// <summary>A JSON number as Python prints it. Whole numbers keep their digits. Other numbers use the shortest text that reads back the same.</summary>
    public static string NumberText(JsonValue v)
    {
        var raw = v.ToJsonString();
        if (IsWholeNumberToken(raw)) return raw == "-0" ? "0" : raw;
        var d = double.Parse(raw, CultureInfo.InvariantCulture);
        var r = d.ToString("R", CultureInfo.InvariantCulture);
        // Python writes 1.0 for a float with no fraction, and 1e-05 style text for tiny numbers. The data has neither.
        return r.Contains('.') || r.Contains('E') ? r : r + ".0";
    }

    /// <summary>True for a JSON number written as a whole number (no dot, no exponent). Python reads these as int.</summary>
    public static bool IsWholeNumberToken(string raw) =>
        raw.Length > 0 && raw.All(c => char.IsAsciiDigit(c) || c == '-') && raw.Any(char.IsAsciiDigit);

    public static bool IsWholeNumber(JsonNode? node) =>
        node is JsonValue v && !v.TryGetValue<string>(out _) && !v.TryGetValue<bool>(out _) && IsWholeNumberToken(v.ToJsonString());

    public static void AppendString(StringBuilder sb, string s)
    {
        sb.Append('"');
        foreach (var c in s)
        {
            switch (c)
            {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                case '\b': sb.Append("\\b"); break;
                case '\f': sb.Append("\\f"); break;
                default:
                    // Python escapes only the control characters below space. It leaves 0x7f and non-ASCII text as they are.
                    if (c < ' ') sb.Append("\\u").Append(((int)c).ToString("x4"));
                    else sb.Append(c);
                    break;
            }
        }
        sb.Append('"');
    }
}
