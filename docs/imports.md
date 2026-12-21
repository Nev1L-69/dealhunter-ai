# Using personal listings

The [willhaben terms of use](https://www.willhaben.at/iad/nutzungsbedingungen) restrict copying and automated collection without the required permissions. Also review the [general conditions](https://www.willhaben.at/iad/agb). The official [Suchagent instructions](https://hilfe.willhaben.at/hc/de/articles/360021519039-Was-ist-der-Suchagent-und-wie-kann-ich-einen-erstellen) describe saved searches and email or app alerts. We did not identify a documented public buyer-search API for this use case.

Use only data you have permission to process. Enter your own notes and authorized snippets. Remove personal contact details, account identifiers and email headers before importing. The provider has no browser session, mailbox connection or HTTP fetch operation. It does not automate sign-in or bypass technical access restrictions.

## Input options

Open **Import data**. Pick a format, paste text or choose a UTF-8 file and click Import. The batch is atomic. The limit is 100 offers and 300,000 text characters per import, with a 1 MB request limit.

**Text** accepts one title, an explicit euro price and optional description. For example, try these fictional personal notes.

```text
Projektor Z5
€ 550
Graz. Sehr guter Zustand. Versand möglich.
```

**Willhaben Suchagent** accepts one authorized snippet per block, separated by a blank line. Include the title, euro price and a direct HTTPS listing URL in each block. For a single block the URL may be supplied in the separate field. Omit HTML, tracking redirects, signatures and headers. Accepted hosts are `www.willhaben.at` and `willhaben.at` with a path under `/iad/`. Tracking queries and fragments are stripped. The application displays a link for manual opening.

**JSON** accepts a single object or an array.

```json
[
  {
    "external_id": "projector-01",
    "title": "Projektor Z5",
    "price": 550,
    "city": "Graz",
    "description": "Sehr guter Zustand. Versand möglich.",
    "brand": "Example",
    "model": "Z5",
    "category": "Projektor",
    "condition": "excellent",
    "delivery": true,
    "spec": "Full HD"
  }
]
```

**CSV** accepts the same field names with a comma or semicolon delimiter.

```csv
external_id,title,price,city,condition,delivery
projector-01,Projektor Z5,550,Graz,excellent,true
```

Only `title` and `price` are mandatory for structured imports. `url` is optional. Conditions are `new`, `excellent`, `good`, `fair` or `unknown`. Use a consistent spelling of the model and technical specifications. Complete imports replace prior fields. Omitted metadata can become unknown on a later update.

## Verify price monitoring

1. Import the text example. The results are restricted to imported offers.
2. Save an import-only search for the projector and choose a €500 target. Ensure notifications are enabled.
3. Repeat the same text import at €480. The listing retains its history. Open the bell to see the price drop and target event.
4. Repeat the €480 import. No additional event should appear. Open the listing to inspect the chart. The delete action removes that imported record and its related price history after confirmation.

Identity uses the Willhaben listing number or canonical URL first. For manual imports, supply a stable `external_id` whenever possible. With no ID or URL, the normalized title, city and specifications identify an offer. Two different sellers with identical fallback fields can be merged, and changed descriptions that change specifications may create a new record. Demo data always uses its own source.
