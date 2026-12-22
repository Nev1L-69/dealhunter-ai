using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace DealHunter;

// This is the entire command surface exposed by the local search form.
// No URL, script, headers, cookies or listing content crosses the bridge.
internal record MarketSearch(string? Keyword, string? Category, decimal? Min, decimal? Max, bool Vienna)
{
    internal static bool IsMarketplace(string address) =>
        Uri.TryCreate(address, UriKind.Absolute, out var u) &&
        u.Scheme == "https" && u.IsDefaultPort && u.UserInfo == "" &&
        u.IdnHost is "www.willhaben.at" or "willhaben.at";

    internal static string? Address(string message)
    {
        if (message.Length > 4096) return null;
        MarketSearch? q;
        try
        {
            q = JsonSerializer.Deserialize<MarketSearch>(message, new JsonSerializerOptions
            {
                UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow
            });
        }
        catch (JsonException) { return null; }
        if (q is null || q.Min is < 0 or > 99999999 || q.Max is < 0 or > 99999999 ||
            q.Min > q.Max) return null;
        var category = q.Category switch
        {
            null or "" => "",
            "sofas-sessel/fauteuils-ohrensessel-5741" or "sofagarnituren-couches-5747" or
                "sofas-sessel-5738" => "/" + q.Category,
            _ => null
        };
        if (category is null) return null;
        var keyword = q.Keyword?.Trim() ?? "";
        if (keyword.Length > 302 || Regex.IsMatch(keyword, @"[а-яА-ЯёЁ@:\\\p{C}]|www\.|//",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)) return null;
        if (keyword.Length == 0 && category == "" && q.Max is null && q.Min is null && !q.Vienna)
            return null;
        var parts = new List<string>();
        if (keyword != "") parts.Add("keyword=" + Uri.EscapeDataString(keyword));
        if (q.Max != 0)
        {
            if (q.Min.HasValue) parts.Add("PRICE_FROM=" + q.Min.Value.ToString(CultureInfo.InvariantCulture));
            if (q.Max.HasValue) parts.Add("PRICE_TO=" + q.Max.Value.ToString(CultureInfo.InvariantCulture));
        }
        if (q.Vienna) parts.Add("areaId=900");
        return "https://www.willhaben.at/iad/kaufen-und-verkaufen/" +
            (q.Max == 0 ? "zu-verschenken/" : "") + "marktplatz" + category +
            (parts.Count > 0 ? "?" + string.Join("&", parts) : "");
    }
}
