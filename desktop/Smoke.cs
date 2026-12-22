namespace DealHunter;

// Run in separate browser profiles with synthetic HTML only.
internal static class Smoke
{
    internal const string Payload = """{"Keyword":"Kleiderständer","Vienna":true,"Max":0}""";
    internal const string Expected =
        "https://www.willhaben.at/iad/kaufen-und-verkaufen/zu-verschenken/marktplatz?keyword=Kleiderst%C3%A4nder&areaId=900";
    internal const string Html = """
        <script>
          chrome.webview.addEventListener("message", e => chrome.webview.postMessage(e.data));
          chrome.webview.postMessage("ready");
        </script>
        """;

    internal static bool Validate() =>
        MarketSearch.Address(Payload) == Expected &&
        MarketSearch.Address("""{"Keyword":"A & B","Min":5.5,"Max":15}""") ==
            "https://www.willhaben.at/iad/kaufen-und-verkaufen/marktplatz?keyword=A%20%26%20B&PRICE_FROM=5.5&PRICE_TO=15" &&
        MarketSearch.Address("""{"Max":0,"Category":"sofas-sessel/fauteuils-ohrensessel-5741"}""") ==
            "https://www.willhaben.at/iad/kaufen-und-verkaufen/zu-verschenken/marktplatz/sofas-sessel/fauteuils-ohrensessel-5741" &&
        MarketSearch.Address("""{"Category":"../admin"}""") == null &&
        MarketSearch.Address("""{"Keyword":"https://example.test/"}""") == null &&
        MarketSearch.Address("""{"Keyword":"стойка"}""") == null &&
        MarketSearch.Address("""{"Keyword":"example","Url":"https://example.test"}""") == null &&
        MarketSearch.Address("""{"Min":20,"Max":10}""") == null &&
        !MarketSearch.IsMarketplace("https://www.willhaben.at.example.test/") &&
        !MarketSearch.IsMarketplace("https://example.test@willhaben.at/") &&
        !MarketSearch.IsMarketplace("http://www.willhaben.at/") &&
        !MarketSearch.IsMarketplace("http://127.0.0.1:3000/") &&
        MarketSearch.IsMarketplace(Expected);
}
