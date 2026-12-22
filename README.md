# DealHunter AI

A personal search assistant for second-hand shopping in Austria. Describe what you need in Russian, German or English, check asking prices against comparable listings and follow new offers from Willhaben email alerts.

**The bundled inventory is fictional.** All 144 German-language demo offers, price histories and generated product illustrations are labelled in the interface. Offline search works without credentials. On Windows, browse the live Willhaben results alongside the search form in DealHunter. To add listings to the local catalog, connect [Suchagent email alerts](docs/imports.md#automatic-willhaben-alerts) or import them manually. DealHunter never crawls Willhaben.

![DealHunter overview with four ranked demo products](docs/screens/overview.png)

## Run the application

With Docker Compose, from the repository root, run

```sh
docker compose up --build
```

Open [DealHunter](http://127.0.0.1:3000). The API publishes [interactive docs](http://127.0.0.1:8000/docs) and [health status](http://127.0.0.1:8000/api/health). The first boot migrates PostgreSQL 16, creates the demo profile and seeds the catalog. Subsequent boots preserve saved searches, favorites and price history. Use `docker compose down` to stop the stack and keep its volume.

Both published ports bind to loopback. This is a **single-user local application** with no login. Other processes on the same host can reach the API and MCP tools. Do not expose it directly on a network. Before storing private information, choose a random URL-safe `POSTGRES_PASSWORD` in a local `.env` before the first database initialization. The Compose fallback is intended for the local demo.

### Windows and native development

With Python 3.12 and Node.js 24 installed, double-click **DealHunter.cmd** or run `py -3.12 start.py`. On other platforms use `python3.12 start.py`. The first run installs dependencies in the checkout, builds Next.js and starts the two processes. Use `--build` after a dependency or frontend change. Stop with Ctrl+C. Run one stack at a time.

For the optional Windows viewer, install the .NET 8 SDK and Microsoft Edge WebView2 Runtime. The Windows launcher builds the desktop app from the locked NuGet dependency and opens it. Double-clicking **DealHunter.cmd** again brings the window back. Closing the window keeps the local server and email monitor running until you stop the launcher. Set `DH_DESKTOP=0` to skip this feature. Compose and other platforms keep ordinary search links and offline search.

The two panels run in separate WebView2 data folders under `%LOCALAPPDATA%\DealHunterAI\Browser`. Browser cookies and site storage can persist there. A local button hands search fields to a fixed Windows executable via a pipe. The viewer builds a marketplace search on a fixed HTTPS origin. It has no bridge from the marketplace page, reads no listing content, and performs no periodic page requests. The browser handles navigation and any consent choices. There is no scraping, frame proxy or automated seller contact.

The native launcher uses an exported `DATABASE_URL` first. Use a URL such as `postgresql+psycopg://user:password@127.0.0.1/dbname` for a dedicated PostgreSQL database. On Windows it can reuse an existing DealHunter development cluster under `%LOCALAPPDATA%\DealHunterAI` on port 55473. Otherwise a fresh native checkout uses SQLite in `dealhunter.db`. Compose and native storage are separate. The native launcher reads process environment variables. Compose also reads the project's `.env`.

For live development after installing dependencies, run these commands from separate terminals with the Python virtual environment active and the same database configuration.

```sh
cd backend
alembic upgrade head
python -m app.seed
python -m uvicorn app.api.main:app --reload --no-access-log
```

```sh
cd frontend
npm run dev -- --hostname 127.0.0.1
```

## Как смотреть объявления сразу в Windows

1. Запустите **DealHunter.cmd**. В разделе **Willhaben** введите, например, `стойка для одежды в Вене до 15 евро`.
2. Нажмите **Показать объявления** или Enter. В веб-версии на этом ПК кнопка открывает настольное окно с теми же условиями. В **AI-поиске** после поиска есть кнопка **Показать в приложении**.
3. Справа появится оригинальная выдача Willhaben. Для другого варианта нажмите немецкое название слева. Кнопки **Развернуть**, **К выдаче** и **Обновить** управляют просмотром. На первой загрузке сайт может показать выбор настроек cookie.

При просмотре браузер передаёт Willhaben поисковые слова, категорию, цену и фильтр Вены, если они указаны. Другие города, радиус и дополнительные условия уточните в самой выдаче. Для просмотра нужен интернет. **Только локально** ищет в полученных объявлениях без открытия сайта.

Для просмотра почта не нужна. Раздел **Письма и импорт** и локальные функции сравнения, оценки и мониторинга работают с объявлениями, уже поступившими в DealHunter. Просмотр страницы справа не заполняет эту базу.

## Как включить автопоиск Willhaben

1. Откройте [Willhaben в DealHunter](http://127.0.0.1:3000/#willhaben). Введите запрос, например `MacBook Air M2 до 600 евро в Вене`. Нажмите **Показать объявления**. Если настольная версия недоступна, нажмите **Подготовить поиск** и откройте ссылку.
2. На сайте проверьте фильтры, нажмите **Suchagent aktivieren** и включите **E-Mail**. Для каждого нового запроса это нужно сделать один раз. Если уже получаете письма, сразу переходите к следующему шагу.
3. Раскройте **Уведомления по почте**, если раздел свёрнут. В разделе **Почта Suchagent** выберите почтовый сервис, введите адрес и пароль приложения для IMAP. Нажмите **Подключить и проверить**. Для Gmail с двухэтапной проверкой можно [создать пароль приложения](https://myaccount.google.com/apppasswords). Хранение на этом ПК в открытом виде включается отдельно.
4. Оставьте сервер DealHunter запущенным. Он проверит письма за последние 30 дней и продолжит проверять почту каждые 5 минут. Объявления появятся внизу страницы. Для уведомлений внутри DealHunter дополнительно сохраните поиск в приложении.

Поиск на сайте выполняет [Suchagent](https://hilfe.willhaben.at/hc/de/articles/360021519039-Was-ist-der-Suchagent-und-wie-kann-ich-einen-erstellen). DealHunter видит только данные, которые попали в распознанные письма. Карточка с непрозрачной ссылкой или неоднозначной ценой может быть пропущена.

### Поиск на русском

В [Willhaben](http://127.0.0.1:3000/#willhaben) введите **стойка для одежды в Вене до 15 евро** и нажмите Enter. Можно начать с готового примера или воспользоваться **AI-поиском**. Выберите немецкое название, чтобы открыть соответствующий поиск. В DealHunter результаты из писем и импорта объединяют варианты названия и учитывают фильтры.

| Если вы ищете | Что попробовать |
|---|---|
| Стойку для одежды | **Kleiderständer** для напольной вешалки, **Kleiderstange** для перекладины |
| Вешалку на колёсиках | **Rollgarderobe** или **Kleiderständer Rollen** |
| Плечики, настенную вешалку или сушилку | **Kleiderbügel**, **Wandgarderobe** или **Wäscheständer** соответственно |
| Стойку за 0 € | Напишите **стойка для одежды в Вене бесплатно** |

Нажмите **Уточнить**, если немецкое название не подходит. Свой вариант заменит список синонимов. Город и цена сохранятся. Флажок **Только Вена** ограничивает поиск Веной. Без указанного города поиск охватывает всю Австрию. Уведомления Suchagent настраиваются отдельно для каждой ссылки.

![Пример поиска стойки для одежды на тестовых данных](docs/screens/keywords.png)

### Как найти бесплатную мебель в Вене

В [разделе Willhaben](http://127.0.0.1:3000/#willhaben) нажмите готовый пример под полем **Что ищем?** или введите свой запрос и нажмите Enter. Можно использовать и **AI-поиск**.

| Запрос | Что открыть в разделе «Отдают даром на Willhaben» |
|---|---|
| `Кресло в Вене бесплатно` | **Мягкие кресла** (Fauteuils / Ohrensessel) или **Sessel** для более широкого поиска |
| `Маленький диван в Вене даром` | **2-Sitzer** и **Zweisitzer**. Если результатов мало, попробуйте **Все диваны** |
| `Маленький диван или кресло бесплатно в Вене` | Любую из этих ссылок. Локальный поиск покажет совпадения по обоим видам мебели |

Проверьте **Wien** и **Zu verschenken** на сайте. Для обновлений включите **Suchagent → E-Mail** на каждом нужном поиске. Локальные результаты учитывают цену 0 €, город и слова в заголовке. Для небольшого дивана ищем признаки компактной или двухместной модели. Точную ширину проверьте по объявлению.

![Пример поиска бесплатной мебели в Вене](docs/screens/willhaben.png)

## Try a demo search

1. Open **Overview** and type `Найди MacBook Air M2 до 600 евро в Вене с 16 GB RAM, без повреждений и с хорошим аккумулятором`. The demo returns two Vienna listings at €549 and €583. Try `MacBook Air M2 bis 600 € in Wien` or `MacBook Air M2 under €600 in Vienna`.
2. Inspect **Filters**. The local parser maps a good battery to at least 85% reported capacity. A request for no damage requires affirmative evidence. Check interpreted fields before saving.
3. Open the first result to inspect the six recorded prices and all five score components. The German message action only produces a draft. You decide whether to copy it.
4. Save the search with a target price. Bookmark offers using the heart, or use the columns icon to compare up to four items. Comparison choices and the theme stay in the browser.
5. Inspect **Agent activity** for timings, tool names, summaries and status. Choose Russian, English or German in **Settings**. The default UI language is Russian.

![Listing detail with price timeline and explained score in dark mode](docs/screens/detail.png)

<details>
<summary>Mobile layout at 390 × 844</summary>

<img src="docs/screens/mobile.png" alt="Mobile dashboard with four demo deals" width="330">

</details>

The screenshots above were captured from the running application with Playwright. Product photos are generated illustrations reused across offers of the same model.

## Architecture

```mermaid
flowchart LR
    UI[Next.js App Router] -->|same-origin JSON| API[FastAPI]
    API --> Agent[Search agent]
    Agent -->|optional strict extraction| AI[OpenAI Responses]
    Agent --> Client[Python MCP client]
    Client -->|Streamable HTTP| MCP[FastMCP]
    Codex -->|STDIO or HTTP| MCP
    API --> Services[Catalog and ranking services]
    MCP --> Services
    Providers[Demo and personal imports] -->|validated upsert| DB[(PostgreSQL)]
    Jobs --> Inbox[Read-only Suchagent mailbox]
    Inbox --> Providers
    Services --> DB
    API --> Providers
    Jobs[APScheduler] --> Monitor[Saved-search monitor]
    Monitor --> DB
    Monitor -->|opt-in| Bot[aiogram]
    Bot --> Services
```

The backend separates providers, repositories, schemas, ranking, agent orchestration, MCP transport and notification delivery. SQLAlchemy 2 models and Alembic migrations cover twelve application tables. The Next.js client uses TypeScript, Tailwind CSS, an adapted shadcn/ui button, TanStack Query, Recharts and Lucide. Fonts and imagery ship with the frontend.

### Deal Score

Hard requirements run first. A failed requirement removes the listing. Every surviving offer gets an integer score between 0 and 100.

| Component | Points | Calculation |
| --- | ---: | --- |
| Asking price | 40 | Start at 20. Add 80 times the fractional discount to the median, round and clamp to 0–40. Without a usable median the score stays at 20. |
| Requirements | 25 | All selected constraints passed. There is no partial credit for failing a mandatory filter. |
| Condition | 15 | New 15, excellent 14, good 11, fair 6, unknown 3. |
| Distance | 10 | Round `10 / (1 + km / 220)`. Use the selected city or profile city. Unknown distance receives 5 points. |
| Information confidence | 10 | Two points per known field group, capped at 5, 8 or 10 according to peer count. |

The five evidence groups are city, brand and model, specifications, description longer than 70 characters and condition. Distances use city centers and the haversine formula. A city without a radius requires an exact city match.

Price comparison excludes the current listing. Peers must match normalized brand, model, specification, condition, damage and battery class. Demo and personal offers always use separate pools. A missing model, specification or condition prevents a market estimate. With at least four initial peers the outlier cutoff is the greater of 3.5 median absolute deviations and 10% of the median. Fewer than three remaining peers produce **no median or savings figure**. Three to seven imply medium confidence, eight or more high confidence. Each response records its calculation time and peer count. Asking prices can differ from completed sale prices.

## MCP integration

The same services power REST and the twelve typed tools. For a running stack, add the following section to your Codex `config.toml`, typically `%USERPROFILE%\.codex\config.toml` on Windows.

```toml
[mcp_servers.dealhunter]
url = "http://127.0.0.1:8000/mcp"
```

Alternatively use the [Windows STDIO configuration](docs/config.toml), updating the Compose path to the checkout. It runs the official Python SDK server inside the API container with access to the same database. For native STDIO use `python -m app.mcp_server.server` from `backend` with the virtual environment and matching `DATABASE_URL`. Choose one transport per registration. Restart the client and ask it to search the demo inventory.

| Tool | Example arguments |
| --- | --- |
| `search_listings` | `{"query":"MacBook Air M2 bis 600 in Wien","filters":{"source":"demo"},"limit":5}` |
| `get_listing` | `{"listing_id":1}` |
| `compare_prices` | `{"listing_id":1}` |
| `get_price_history` | `{"listing_id":1}` |
| `analyze_listing` | `{"listing_id":1}` |
| `calculate_deal_score` | `{"listing_id":1,"filters":{"max_price":600}}` |
| `save_search` | `{"search":{"name":"Vienna laptops","filters":{"city":"Wien","category":"Laptop"},"target":520}}` |
| `list_saved_searches` | `{}` |
| `delete_saved_search` | `{"search_id":4,"confirm":true}` |
| `add_to_favorites` | `{"listing_id":1}` |
| `get_favorites` | `{}` |
| `draft_seller_message` | `{"listing_id":1}` |

Use IDs returned by the tools. Validation failures produce MCP errors. Business failures use a structured `error` field. The built-in search agent has a read-only allowlist. It can search once and inspect, analyze, compare and score the top two results within nine MCP calls. The client limits a call to six seconds and the orchestration to 30 seconds. Local service fallback is labelled in the result and run log.

## Import and alerts

See [the import guide](docs/imports.md) for supported formats, an end-to-end price-drop exercise and source restrictions. The monitor runs after imports and every minute. It only sees records already in your workspace. A newly saved search starts with a baseline of current matches. Event keys prevent repeated notifications for the same listing and price event.

### Local Russian-to-German search

The shared query parser separates locations, price limits and other constraints from product names. A product dictionary covers 69 groups, uses Russian stemming and tolerates a single unambiguous typo. For an unfamiliar Russian phrase the local CPU translator can suggest a German phrase. The app translates short product queries only. It never gives seller descriptions to the translator. Saved filters store the German alternatives and reuse them when new mail arrives. Local title matching accepts any listed alternative. A seller can use a different name, so check the suggestions before setting up notifications.

The first native installation or rebuild and the Docker API build attempt a one-time download of approximately 246 MB of model files from Hugging Face. The installer checks pinned SHA-256 digests. Normal inference makes no network requests. The Windows cache is under `%LOCALAPPDATA%\DealHunterAI\models\zle-de`. Set `DH_TRANSLATOR_DIR` to choose another folder. To skip the model set `DH_INSTALL_TRANSLATOR=0` during native setup or use `docker compose build --build-arg DH_INSTALL_TRANSLATOR=0 api`. Without weights the local dictionary and manual German entry remain available. To install or repair the model, run `python -m app.providers.translation` in `backend` with the project environment active, then restart.

Model credit goes to the University of Helsinki Language Technology Research Group (Jörg Tiedemann et al.) for [OPUS-MT East Slavic to German](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-zle-de). [Zoowr's CTranslate2 conversion](https://huggingface.co/Zoowr/opus-mt-tc-big-zle-de-ct2-int8) uses int8 quantization and the [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). The original license is included in the download. Model weights stay outside Git.

### Optional integrations

Copy `.env.example` to `.env` for Compose. Keep credentials outside Git. Restart the services after environment changes.

- **OpenAI** requires `ENABLE_OPENAI=1`, `OPENAI_API_KEY` and confirmation in Settings. `OPENAI_MODEL` selects a Responses model with strict function calling and structured JSON support. Query interpretation exposes only the search function. The two candidate descriptions are analyzed in separate tool-free requests. The app clips and redacts common contact patterns, accepts short verbatim facts, and caches successful analysis by model and content digest. Remove sensitive data before importing. Model output never issues seller messages or changes scores directly.
- A single application worker permits up to 25 model-assisted runs per rolling day, at most three model requests per run, 500 output tokens per request and no SDK retries. These are usage limits. Actual charges depend on the selected model and input size. Runs record total returned token counts.
- **Telegram** requires `TELEGRAM_BOT_TOKEN` and the owner's numeric private `TELEGRAM_CHAT_ID`. Setting both starts polling. Only that private chat can use `/start`, `/search`, `/saved`, `/favorites`, `/alerts`, `/settings` and plain-text queries. Separately enable Telegram in Settings and confirm to send future alerts. Delivery checks run every 30 seconds. Failed deliveries remain visible locally without automatic resending.

## Verification

With the backend environment active, run the following from the repository root.

```sh
cd backend
ruff check
ruff format --check
pytest -q
cd ../frontend
npm ci
npm run lint
npm test
npm run build
```

For a running Compose stack use `docker compose exec -T api python -m tests.smoke`. This creates and removes its own saved search. The [CI workflow](.github/workflows/ci.yml) runs Python tests, lint, type checks, a complete Docker build, migrations, frontend proxy health and a real MCP search. Unit tests use an isolated SQLite file. The Compose check exercises PostgreSQL. OpenAI and Telegram tests use simulated responses and sends.

## Limits and roadmap

- The local parser recognizes common phrases, demo models and several Austrian cities. Arbitrary German descriptions, unsupported place names and short product aliases can need explicit filters. The current agent returns up to 200 ranked results per query.
- The demo inventory stays fixed after seeding. A newer email or manual import for the same listing can update the price. Availability and changes absent from alerts are unknown. Email images are never requested. Check the listing yourself before making a decision.
- The app targets a small private collection with one API worker. The workspace loads its inventory into memory. For larger deployments the next steps are paginated database queries, a separate scheduler and authenticated profiles.
- Planned improvements include richer specification normalization, an authorized partner feed if available, and additional coverage of Austrian localities and postal codes.
