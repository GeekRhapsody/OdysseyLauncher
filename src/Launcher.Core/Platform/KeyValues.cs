using System.Globalization;
using System.Text;

namespace Launcher.Core.Platform;

/// <summary>
/// Valve's text KeyValues, which Steam writes its registry (Linux), library folders and app manifests in: a key,
/// then a value or a block in braces. Keys are matched ignoring case, as Steam's KeyValues match them.
/// </summary>
internal static class KeyValues
{
    /// <summary>Deeper than Steam's files nest (six levels to an app's keys in its registry); deeper text isn't read.</summary>
    private const int MaxDepth = 32;

    public static Dictionary<string, object>? Find(Dictionary<string, object>? block, params string[] keys)
    {
        foreach (var key in keys)
        {
            block = block is not null && block.TryGetValue(key, out var value) ? value as Dictionary<string, object> : null;
        }

        return block;
    }

    /// <summary>A key's value as a number, or 0 if it's missing, a block, or not a number.</summary>
    /// <summary>A key's text value, or null if it's missing or a block.</summary>
    public static string? Text(Dictionary<string, object>? block, string key) =>
        block is not null && block.TryGetValue(key, out var value) ? value as string : null;

    public static uint Number(Dictionary<string, object>? block, string key) =>
        block is not null && block.TryGetValue(key, out var value) && value is string text
            && uint.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out var number)
            ? number
            : 0;

    /// <summary>
    /// Valve's text KeyValues: a key, then a value or a block in braces; keys and values quoted (a backslash escaping the
    /// next character) or bare; <c>//</c> comments. Null for text that isn't that, or nests deeper than <see cref="MaxDepth"/>.
    /// </summary>
    public static Dictionary<string, object>? Parse(string text)
    {
        var tokens = Tokens(text);
        var index = 0;
        return tokens is null ? null : Block(tokens, ref index, depth: 0);
    }

    private static Dictionary<string, object>? Block(List<(string Text, bool Quoted)> tokens, ref int index, int depth)
    {
        var block = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
        while (index < tokens.Count)
        {
            var (key, keyQuoted) = tokens[index++];
            if (!keyQuoted && key == "}")
            {
                return depth > 0 ? block : null;
            }

            if ((!keyQuoted && key == "{") || index == tokens.Count)
            {
                return null;
            }

            var (value, valueQuoted) = tokens[index++];
            if (valueQuoted || value is not ("{" or "}"))
            {
                block[key] = value;
                continue;
            }

            var child = value == "{" && depth < MaxDepth ? Block(tokens, ref index, depth + 1) : null;
            if (child is null)
            {
                return null;
            }

            block[key] = child;
        }

        return depth == 0 ? block : null;
    }

    /// <summary>The text's tokens, a brace being one of its own unless quoted; null for an unclosed quote.</summary>
    private static List<(string Text, bool Quoted)>? Tokens(string text)
    {
        var tokens = new List<(string, bool)>();
        var i = 0;
        while (i < text.Length)
        {
            var c = text[i];
            if (char.IsWhiteSpace(c))
            {
                i++;
            }
            else if (c == '/' && i + 1 < text.Length && text[i + 1] == '/')
            {
                var end = text.IndexOf('\n', i);
                i = end < 0 ? text.Length : end;
            }
            else if (c is '{' or '}')
            {
                tokens.Add((c.ToString(), false));
                i++;
            }
            else if (c == '"')
            {
                if (Quoted(text, ref i) is not { } quoted)
                {
                    return null;
                }

                tokens.Add((quoted, true));
            }
            else
            {
                var start = i;
                while (i < text.Length && !char.IsWhiteSpace(text[i]) && text[i] is not ('{' or '}' or '"'))
                {
                    i++;
                }

                tokens.Add((text[start..i], false));
            }
        }

        return tokens;
    }

    /// <summary>The quoted string starting at <paramref name="i"/>, which is left after its closing quote.</summary>
    private static string? Quoted(string text, ref int i)
    {
        var value = new StringBuilder();
        for (i++; i < text.Length; i++)
        {
            var c = text[i];
            if (c == '"')
            {
                i++;
                return value.ToString();
            }

            if (c == '\\' && i + 1 < text.Length)
            {
                c = text[++i] switch
                {
                    'n' => '\n',
                    't' => '\t',
                    var escaped => escaped,
                };
            }

            value.Append(c);
        }

        return null;
    }
}
