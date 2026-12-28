using System.Net;

namespace Launcher.Core.Scraping;

/// <param name="Name">Lower case; <c>/a</c> is a link's end.</param>
/// <param name="Text">What a <c>title</c> or <c>script</c> holds; null for the rest.</param>
internal sealed record HtmlTag(string Name, IReadOnlyDictionary<string, string> Attributes, string? Text)
{
    public string? this[string attribute] => Attributes.TryGetValue(attribute, out var value) && value.Length > 0 ? value : null;
}

/// <summary>
/// The few tags of a web page that <see cref="WebPage"/> reads, in order: <c>meta</c>, <c>title</c>, <c>img</c>, links and
/// the scripts that hold structured data. One pass, no tree: a page can be megabytes, broken or hostile, and a tag that
/// can't be read is skipped.
/// </summary>
internal static class HtmlTags
{
    private static readonly HashSet<string> Wanted = new(StringComparer.Ordinal) { "meta", "title", "img", "a", "script" };
    private static readonly Dictionary<string, string> None = [];

    public static List<HtmlTag> Parse(string html)
    {
        var tags = new List<HtmlTag>();
        var at = 0;
        while ((at = html.IndexOf('<', at)) >= 0)
        {
            if (string.CompareOrdinal(html, at, "<!--", 0, 4) == 0)
            {
                at = End(html, "-->", at + 4);
                continue;
            }

            var isEnd = at + 1 < html.Length && html[at + 1] == '/';
            var name = ReadName(html, at + (isEnd ? 2 : 1));
            at += 1 + name.Length + (isEnd ? 1 : 0);
            if (isEnd)
            {
                if (name == "a")
                {
                    tags.Add(new HtmlTag("/a", None, null));
                }

                continue;
            }

            var attributes = Wanted.Contains(name) ? new Dictionary<string, string>(StringComparer.Ordinal) : null;
            at = ReadAttributes(html, at, attributes);
            string? text = null;
            if (name is "script" or "style" or "title")
            {
                var end = html.IndexOf("</" + name, at, StringComparison.OrdinalIgnoreCase);
                end = end < 0 ? html.Length : end;
                text = name == "style" ? null : html[at..end];
                at = end;
            }

            if (attributes is not null)
            {
                tags.Add(new HtmlTag(name, attributes, text));
            }
        }

        return tags;
    }

    private static string ReadName(string html, int from)
    {
        var to = from;
        while (to < html.Length && char.IsAsciiLetterOrDigit(html[to]))
        {
            to++;
        }

        return html[from..to].ToLowerInvariant();
    }

    /// <summary>Reads a tag's attributes into <paramref name="into"/> (null only skips them). Returns where the tag ends.</summary>
    private static int ReadAttributes(string html, int at, Dictionary<string, string>? into)
    {
        while (at < html.Length && html[at] != '>')
        {
            var from = at;
            while (at < html.Length && !char.IsWhiteSpace(html[at]) && html[at] is not ('=' or '>' or '/'))
            {
                at++;
            }

            if (at == from)
            {
                at++;
                continue;
            }

            var name = html[from..at];
            var value = string.Empty;
            var next = SkipSpace(html, at);
            if (next < html.Length && html[next] == '=')
            {
                (value, at) = ReadValue(html, SkipSpace(html, next + 1));
            }

            into?.TryAdd(name.ToLowerInvariant(), WebUtility.HtmlDecode(value).Trim());
        }

        return Math.Min(at + 1, html.Length);
    }

    private static (string Value, int End) ReadValue(string html, int at)
    {
        if (at < html.Length && html[at] is '"' or '\'')
        {
            var close = html.IndexOf(html[at], at + 1);
            return close < 0 ? (string.Empty, html.Length) : (html[(at + 1)..close], close + 1);
        }

        var from = at;
        while (at < html.Length && !char.IsWhiteSpace(html[at]) && html[at] != '>')
        {
            at++;
        }

        return (html[from..at], at);
    }

    private static int SkipSpace(string html, int at)
    {
        while (at < html.Length && char.IsWhiteSpace(html[at]))
        {
            at++;
        }

        return at;
    }

    private static int End(string html, string mark, int from)
    {
        var found = from < html.Length ? html.IndexOf(mark, from, StringComparison.Ordinal) : -1;
        return found < 0 ? html.Length : found + mark.Length;
    }
}
