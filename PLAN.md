# DealHunter AI implementation

The acceptance path is a fresh Compose start, multilingual demo search, explained
results, a saved alert, price history and a real MCP client session. Run tests
at each checkpoint and record verification separately from implementation.

- [x] 1. Schema, migrations, containers and labelled German demo inventory.
- [x] 2. Shared domain services, filters, comparable prices, scoring and REST.
- [x] 3. Typed FastMCP tools, both transports, client and Codex example.
- [x] 4. Responsive application, dashboard, search, details and personal workspace.
- [x] 5. Bounded Responses agent, cached analysis and deterministic fallback.
- [x] 6. Permitted imports, saved-search monitor and opt-in Telegram.
- [x] 7. Integration and browser checks, security review, English portfolio and CI.

## Verification notes

Local environment has Python 3.12 and Node. Docker was not found on PATH.
- 1. Migrate PostgreSQL and seed 144 labelled listings. Idempotence check passed.
- 2. Implement REST, filters and ranking. Seven checks passed.
- 3. Verify all 12 tools over STDIO and search over Streamable HTTP.
- 4. Build responsive workspace. TypeScript, ESLint and Playwright search at 390px passed.
- 5. Exercise HTTP agent on PostgreSQL and mock Responses isolation and cache. Nine tests passed.
- 6. Add personal imports, monitoring and Telegram. 18 tests passed with simulated sends.
- 7. 22 tests passed, including OpenAI SDK requests through a mock transport.
  Ruff, TypeScript, ESLint, a production build and the Windows launcher passed.
  Playwright covered desktop and mobile, both themes, all three UI languages,
  search, filtering, price changes, target alerts, saved searches and comparison.
  Codex CLI discovered 12 tools and completed a search through an isolated HTTP registration.
  GitHub Actions built the Compose stack and verified PostgreSQL, the UI proxy and MCP.
  No live OpenAI charges or Telegram messages were initiated. That release used
  personal imports for real offers. Direct marketplace crawling remains excluded.

## Automatic Willhaben offers

- [x] Review the official Suchagent flow and the project's no-scraping constraint.
- [x] Implement IMAPS in read-only mode. Validate sender, links,
  prices and message size. Reuse catalog upserts and the saved-search monitor.
- [x] Add setup, source selection, an action to open a matching search on
  Willhaben, background synchronization and a visible status.
- [x] Verify on synthetic multipart mail, migration, backend and browser checks.

Verification for the mailbox feature

- 27 tests passed. A synthetic IMAP peer over a local socket pair exercised
  EXAMINE, BODY.PEEK, message filtering, duplicate UIDs and repeated offers,
  UID validity changes, pause, resume, authentication failures, price history and alerts.
  TLS certificate and host verification settings were asserted. No live mailbox,
  real Suchagent email, external search results or TLS handshake were tested.
- Ruff lint and format, SQLite migration and Alembic check, native Windows
  PostgreSQL upgrade and HTTP/MCP smoke tests passed. The smoke check includes
  mailbox status and the Willhaben-only source filter.
- TypeScript, ESLint and the production build passed. Playwright checked the
  setup page at desktop and 390px widths and the local link for MacBook Air M2,
  Vienna and €600. Simulated responses exercised connect, pause, resume,
  check now and hiding demo offers after connecting.

## Free seating in Vienna

- [x] Reproduced the missing price cap and untranslated Russian model name.
  Added free-price parsing, seat categories, combined sofa or armchair queries,
  German title matching and giveaway labels in multi-offer alerts.
- [x] Added direct links to the Willhaben giveaway categories, quick examples
  and a filtered local list. The links only open on user action.
- [x] Verified 39 tests, Ruff lint and format, TypeScript, ESLint and the
  production build. Playwright used an isolated synthetic catalog to verify
  both shortcuts and the combined query through the local agent on desktop
  and mobile. Paid offers, other cities and unrelated furniture were excluded.
  Checked generated paths, keywords and Vienna area ID without following links.
  No live marketplace inventory or email content was used for these tests.

## Multilingual product searches

- [x] Reproduced the Cyrillic keyword being forwarded literally. Separated
  product names from filters, added inflection and typo handling, a dictionary
  of German alternatives and an offline OPUS-MT fallback for unfamiliar phrases.
- [x] Kept listing ingestion separate from translation. Reused the alternative
  names for local ranking, the API, MCP, Telegram and saved-search monitoring.
- [x] Installed the pinned model outside the repository and checked its digests.
  Verified actual CPU translation for two unfamiliar Russian products and an
  isolated missing-model fallback. 72 backend tests passed locally, plus Ruff
  lint and format, TypeScript, ESLint and the production frontend build.
- [x] In Playwright, used an isolated synthetic catalog for a rack, a rail,
  a rolling rack, a wardrobe, hangers and a label printer. Verified German
  links, the Vienna filter, free and capped prices, alternate terms, manual
  refinement and both mobile and desktop layouts. No external listings fetched.

## Windows marketplace viewer

- [x] Added a Windows app with two independent WebView2 profiles. Only the local
  app can submit search fields. Willhaben renders its own results in the right
  panel. No scraping, automatic imports from pages, or background page loads.
- [x] Built the .NET 8 app with locked dependencies and ran its offline
  `--smoke` check with two real WebView2 controls and synthetic content. Verified
  the search field allowlist, free and capped prices and navigation boundaries.
- [x] Ran 74 backend tests, Ruff lint and format, TypeScript, ESLint and the
  production frontend build locally. Playwright used an isolated synthetic
  catalog and a simulated bridge. Verified the web handoff, AI search, seat
  categories, synonym selection across city changes, local-only search and the
  ordinary link fallback, including the narrow panel at 430 px.
- [x] Opened the updated Windows application from the launcher and handed off
  the current search from the user's web tab. The window reported successful
  navigation. No listing content was inspected, captured or added to the catalog.
