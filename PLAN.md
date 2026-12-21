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
  No live OpenAI charges or Telegram messages were initiated. The data source
  for real offers is explicit personal import. Direct marketplace crawling is excluded.
