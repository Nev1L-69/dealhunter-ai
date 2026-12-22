# Using personal listings

The [willhaben terms of use](https://www.willhaben.at/iad/nutzungsbedingungen) restrict copying and automated collection without the required permissions. Also review the [general conditions](https://www.willhaben.at/iad/agb). The official [Suchagent instructions](https://hilfe.willhaben.at/hc/de/articles/360021519039-Was-ist-der-Suchagent-und-wie-kann-ich-einen-erstellen) describe saved searches and email or app alerts. We did not identify a documented public buyer-search API for this use case.

Use only data you have permission to process. DealHunter has no marketplace login or page fetcher. A link opens in your browser when you click it. No listing URL or remote image is requested by the backend.

## Automatic Willhaben alerts

1. Open [Willhaben](http://127.0.0.1:3000/#willhaben) and prepare a search. You can also start from AI Search or the external link beside a saved search. The marketplace link carries recognized keywords and price bounds. A Vienna filter without a radius can also be prefilled. Check the actual results, location and remaining filters on Willhaben.
2. Sign in on Willhaben and enable **Suchagent aktivieren** with **E-Mail** for each search you want to follow. Skip this step if you already receive the mail. Push-only alerts do not reach the inbox. Saving a DealHunter search separately enables local match and price notifications. Pausing a local search leaves the Willhaben subscription in place.
3. Connect the destination inbox in the local app. Use a provider-issued IMAP app password. [Google's app password instructions](https://support.google.com/accounts/answer/185833) explain the two-step verification requirement and limitations. A dedicated mailbox limits what a credential can access. A folder restricts what the application checks, though the credential may allow wider access. Use INBOX or a folder with a simple ASCII name. Enable IMAP at the provider if required.
4. Leave the backend running. The first check looks back 30 days. The scheduler checks on startup and every five minutes. Mail retrieval uses increasing IMAP UIDs with a limit of 20 candidate messages per pass. Use **Check now** to process another batch. The browser refreshes the workspace every minute when active. Only Willhaben offers appear on this page. Connected users also see Willhaben by default in search and on the overview.

The provider uses certificate-verified IMAP over TLS, read-only folder selection and BODY.PEEK. It searches for sender addresses containing willhaben.at and inspects a limited header before reading matching alerts. An exact Willhaben domain or subdomain and a matching subject or Suchagent sender are required. Explicit DMARC failures are rejected. Header checks alone cannot establish authenticity. Keep spam filtering enabled and treat every offer as untrusted.

Messages over 1 MB are skipped. The parser reads HTML and plain text and extracts up to 50 offers per message. It looks for a title, an unambiguous euro price or a giveaway label, an optional place and an HTTPS product link with a numeric listing ID. Tracking parameters are removed. A direct URL encoded in an official link can be extracted locally. Opaque redirects, missing prices and unfamiliar templates may prevent extraction. The skipped count refers to candidate messages with no usable offers, not individual cards.

The catalog stores extracted offer fields, derived attributes and price history. Raw messages, headers and mailbox passwords stay out of the database. The mailbox record keeps a digest identifying the account and folder, a sync cursor, pause state, timestamps, counters and short error codes. A later email for the same ID can change the price without removing a manual description. Sold status and price changes absent from alerts cannot be inferred. The first check can trigger notifications for recent matches.

### Connection settings

For session-only access, leave **Remember** unchecked. On Windows, the native launcher also offers optional persistence in an **unencrypted** environment file at `%LOCALAPPDATA%\DealHunterAI\willhaben.env` outside the repository. Disconnect clears the session or the file this feature created. It keeps existing listings and sync progress. Revoke the app password at the mail provider when no longer needed.

For unattended use, export `WH_PROVIDER`, `WH_USER`, `WH_APP_PASSWORD` and optionally `WH_FOLDER` (default `INBOX`) in the native environment or the private Compose `.env`. Supported provider keys are `gmail`, `icloud`, `gmx`, `web.de`, `yahoo`, `fastmail` and `posteo`. The app uses a fixed provider list and does not support OAuth-only mailboxes. For environment-managed access change the variables and restart or recreate the API service to disconnect. Never commit credentials.

Use **Pause** to stop mail checks without deleting anything. **Resume** immediately checks for unprocessed messages. If no results appear, verify E-Mail delivery, the selected folder and the last check status. Check that the message contains a visible price and a direct listing URL. Delivery frequency depends on Willhaben. The integration was tested with synthetic mail. Individual providers and real email templates can vary.

## Manual input options

Enter your own notes and authorized snippets. Remove personal contact details, account identifiers and email headers before importing.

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
