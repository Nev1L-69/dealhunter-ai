import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Inbox,
  ExternalLink,
  ArrowRight,
  MailCheck,
  Radio,
  RefreshCw,
  ShieldCheck,
  Check,
  Pause,
  Play,
  Search,
  LoaderCircle,
  PanelsTopLeft,
} from "lucide-react";
import { useStore } from "@/lib/context";
import { api, date, type Filters, type T, type Results } from "@/lib/data";
import {
  KeywordLinks,
  canShow,
  desktopBridge,
  marketUrl,
  priceLimit,
  seatLabel,
  SeatingLinks,
  showInPanel,
  useViewer,
} from "./market-link";
import { Button } from "./ui/button";
import { Grid } from "./browse";
import "./willhaben.css";

const names: Record<string, string> = {
  gmail: "Gmail",
  icloud: "iCloud",
  gmx: "GMX",
  "web.de": "WEB.DE",
  yahoo: "Yahoo",
  fastmail: "Fastmail",
  posteo: "Posteo",
};
function problem(code: string, t: T) {
  switch (code) {
    case "authentication":
      return t(
        "Почта отклонила вход. Проверьте адрес и пароль приложения.",
        "Check your email address and app password.",
        "E-Mail-Adresse oder App-Passwort überprüfen.",
      );
    case "folder":
      return t(
        "Не удалось открыть папку. Проверьте её название.",
        "Check the mailbox folder name.",
        "Ordnernamen prüfen.",
      );
    case "busy":
      return t(
        "Синхронизация уже идёт.",
        "Sync is already running.",
        "Abgleich läuft bereits.",
      );
    case "connection":
      return t(
        "Сервер почты недоступен. Повторите позже.",
        "Mail server unavailable. Try again later.",
        "Mailserver nicht erreichbar. Später versuchen.",
      );
    case "configuration":
      return t(
        "Проверьте настройки почты и доступ к файлу окружения.",
        "Check the mailbox settings and environment file.",
        "Postfach und Umgebungsdatei prüfen.",
      );
    default:
      return t(
        "Не удалось завершить проверку. Проверьте параметры IMAP и повторите.",
        "Check IMAP settings and try again.",
        "IMAP-Einstellungen prüfen und erneut versuchen.",
      );
  }
}

function Mailbox() {
  const { t, data } = useStore();
  const box = data.mailbox;
  const cache = useQueryClient();
  const [provider, select] = useState("gmail"),
    [pending, setPending] = useState(false),
    [error, setError] = useState("");
  const busy = pending || box.busy;
  const reason =
    error || box.state.error || (box.mode === "invalid" ? "configuration" : "");
  async function send(command: string, body?: unknown) {
    if (
      command === "disconnect" &&
      !confirm(
        t(
          "Отключить почту и удалить сохранённые данные входа? Объявления останутся.",
          "Disconnect and forget the stored sign-in? Listings will stay.",
          "Postfach trennen und Zugangsdaten entfernen? Anzeigen bleiben.",
        ),
      )
    )
      return;
    setPending(true);
    setError("");
    try {
      const res = await api<{ error?: string }>(
        "willhaben/" + command,
        "POST",
        body,
      );
      if (res.error) setError(res.error);
      await cache.invalidateQueries({ queryKey: ["workspace"] });
      await cache.invalidateQueries({ queryKey: ["willhaben-matches"] });
    } catch {
      setError("configuration");
    } finally {
      setPending(false);
    }
  }
  return (
    <section className="panel wh-column">
      <div className="wh-title">
        <i>
          <MailCheck size={21} />
        </i>
        <h2>
          {t("Почта Suchagent", "Suchagent mailbox", "Suchagent-Postfach")}
        </h2>
      </div>
      {box.configured ? (
        <>
          <p>
            {names[box.provider || ""]} ·{" "}
            {box.paused
              ? t("Проверка приостановлена", "Sync paused", "Abruf pausiert")
              : t(
                  "Проверка каждые " + box.interval + " минут",
                  "Checking every " + box.interval + " minutes",
                  "Abgleich alle " + box.interval + " Minuten",
                )}
          </p>
          <dl>
            {[
              [
                t("Последняя проверка", "Last check", "Letzter Abruf"),
                box.state.checked
                  ? date(box.state.checked, data.prefs.language, true)
                  : "—",
              ],
              [
                t(
                  "Писем за проверку",
                  "Messages this check",
                  "E-Mails seit Abruf",
                ),
                box.state.messages ?? 0,
              ],
              [
                t(
                  "Новых и обновлённых",
                  "New and updated",
                  "Neu und aktualisiert",
                ),
                box.state.offers ?? 0,
              ],
              [
                t(
                  "Писем пропущено",
                  "Skipped messages",
                  "Übersprungene E-Mails",
                ),
                box.state.skipped ?? 0,
              ],
              [
                t("Последняя находка", "Last offer", "Letztes Angebot"),
                box.state.last_offer
                  ? date(box.state.last_offer, data.prefs.language, true)
                  : "—",
              ],
            ].map(([key, v]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          {box.mode === "session" && (
            <p>
              {t(
                "Вход действует до остановки сервера.",
                "Signed in until server shutdown.",
                "Bis zum Serverstopp angemeldet.",
              )}
            </p>
          )}
          {!!box.state.skipped && (
            <p>
              {t(
                "В части писем нет распознаваемой цены или прямой ссылки на объявление.",
                "Some alerts lack a readable price or direct offer link.",
                "Preis oder direkter Anzeigenlink fehlt in einigen E-Mails.",
              )}
            </p>
          )}
          <div className="tools">
            <Button
              disabled={busy}
              onClick={() => send(box.paused ? "resume" : "sync")}
            >
              {box.paused ? (
                <Play />
              ) : (
                <RefreshCw className={busy ? "animate-spin" : ""} />
              )}
              {box.paused
                ? t("Возобновить", "Resume", "Fortsetzen")
                : t("Проверить сейчас", "Check now", "Jetzt prüfen")}
            </Button>
            {!box.paused && (
              <Button
                disabled={busy}
                variant="outline"
                onClick={() => send("pause")}
              >
                <Pause />
                {t("Пауза", "Pause", "Pause")}
              </Button>
            )}
            {box.mode !== "environment" && (
              <Button
                disabled={busy}
                variant="ghost"
                onClick={() => send("disconnect")}
              >
                {t("Отключить", "Disconnect", "Trennen")}
              </Button>
            )}
          </div>
        </>
      ) : (
        <>
          <p>
            {t(
              "Подключите ящик, куда Willhaben отправляет уведомления. Письма останутся непрочитанными.",
              "Connect the inbox that receives your alerts. Messages stay unread.",
              "Postfach für willhaben-Hinweise verbinden. Die Nachrichten bleiben ungelesen.",
            )}
          </p>
          <form
            className="settings"
            method="post"
            autoComplete="off"
            onSubmit={async (e) => {
              e.preventDefault();
              const form = e.currentTarget,
                fd = new FormData(form);
              const password = fd.get("password");
              const input = form.elements.namedItem(
                "password",
              ) as HTMLInputElement;
              input.value = "";
              await send(
                "connect?persist=" + (fd.has("remember") ? "true" : "false"),
                {
                  provider,
                  user: fd.get("user"),
                  password,
                  folder: fd.get("folder") || "INBOX",
                },
              );
            }}
          >
            <div className="wh-inputs">
              <label>
                {t("Почта", "Provider", "Anbieter")}
                <select
                  value={provider}
                  onChange={(e) => select(e.target.value)}
                >
                  {box.providers.map((key) => (
                    <option key={key} value={key}>
                      {names[key]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {t("Адрес почты", "Email address", "E-Mail-Adresse")}
                <input
                  type="email"
                  name="user"
                  required
                  placeholder="name@example.com"
                  autoComplete="off"
                />
              </label>
            </div>
            <label>
              {t("Пароль приложения", "App password", "App-Passwort")}
              <input
                name="password"
                autoComplete="new-password"
                type="password"
                maxLength={256}
                placeholder="•••• •••• •••• ••••"
                required
              />
            </label>
            {provider === "gmail" && (
              <a
                href="https://myaccount.google.com/apppasswords"
                className="link"
                target="_blank"
                rel="noopener noreferrer"
              >
                {t(
                  "Создать пароль приложения Google",
                  "Create Google app password",
                  "Google-App-Passwort erstellen",
                )}
                <ExternalLink size={14} />
              </a>
            )}
            <details>
              <summary>{t("Папка IMAP", "IMAP folder", "IMAP-Ordner")}</summary>
              <input
                name="folder"
                aria-label="IMAP folder"
                defaultValue="INBOX"
                maxLength={80}
              />
            </details>
            {box.can_remember && (
              <label className="check">
                <input name="remember" type="checkbox" />
                {t(
                  "Запомнить на этом ПК в локальном файле .env без шифрования",
                  "Remember on this PC in an unencrypted local .env file",
                  "Auf diesem PC unverschlüsselt in lokaler .env-Datei speichern",
                )}
              </label>
            )}
            <p className="wh-note">
              <ShieldCheck size={16} />
              {t(
                "Только чтение через IMAP. Первая проверка охватывает последние 30 дней. Без сохранения вход действует до остановки сервера.",
                "Read-only IMAP. The first check covers 30 days. Unsaved sign-ins expire at shutdown.",
                "Nur Lesezugriff per IMAP. Erstabruf für 30 Tage. Ungespeicherte Anmeldung bis zum Serverstopp.",
              )}
            </p>
            <Button disabled={busy || box.mode === "invalid"}>
              {busy ? <LoaderCircle className="animate-spin" /> : <Inbox />}
              {t(
                "Подключить и проверить",
                "Connect and check",
                "Verbinden und prüfen",
              )}
            </Button>
          </form>
        </>
      )}
      {reason && (
        <div role="alert" className="wh-error">
          {problem(reason, t)}
        </div>
      )}
    </section>
  );
}

function Setup({
  filters,
  setFilters,
  pending,
  checking,
}: {
  filters?: Filters;
  setFilters: (value?: Filters) => void;
  pending: boolean;
  checking: (value: boolean) => void;
}) {
  const { data, t, results, query, task } = useStore();
  const { available, native, show } = useViewer();
  const cache = useQueryClient();
  const [value, setValue] = useState(
    query || results?.filters.model || results?.filters.keywords?.[0] || "",
  );
  const [error, invalid] = useState(false);
  const [viewing, setViewing] = useState(false);
  useEffect(() => {
    const bridge = desktopBridge();
    if (!bridge) return;
    function receive({
      data,
    }: MessageEvent<{ query?: string; filters?: Filters }>) {
      if (!data?.filters || !canShow(data.filters)) return;
      setValue(
        data.query || data.filters.keywords?.[0] || data.filters.model || "",
      );
      setFilters(data.filters);
      setViewing(true);
      invalid(false);
      showInPanel(data.filters);
      window.scrollTo(0, 0);
    }
    bridge.addEventListener("message", receive);
    bridge.postMessage("ready");
    return () => bridge.removeEventListener("message", receive);
  }, [setFilters]);

  async function prepare(text: string, live = available) {
    if (pending || !text.trim()) return;
    setViewing(live);
    if (native && !live) desktopBridge()?.postMessage("hide");
    if (filters && value === text && live) {
      await show(filters, text);
      return;
    }
    checking(true);
    setValue(text);
    setFilters(undefined);
    invalid(false);
    try {
      const response = await api<Results>("search", "POST", {
        query: text,
        filters: { source: "willhaben" },
        limit: 200,
      });
      cache.setQueryData(["willhaben-matches", response.filters], response);
      setFilters(response.filters);
      if (live && !canShow(response.filters))
        desktopBridge()?.postMessage("hide");
      if (live) await show(response.filters, text);
    } catch {
      invalid(true);
    } finally {
      checking(false);
    }
  }
  const saved = data.saved.some(
    (s) => s.filters.source === "willhaben" && s.name === value.trim(),
  );
  return (
    <section className="panel wh-column">
      <div className="wh-title">
        <i>
          <Radio size={21} />
        </i>
        <h2>
          {available
            ? t("Объявления сейчас", "Live listings", "Aktuelle Anzeigen")
            : t(
                "Поиск на Willhaben",
                "Search Willhaben",
                "Suche auf willhaben",
              )}
        </h2>
      </div>
      <p>
        {available
          ? native
            ? t(
                "Оригинальные объявления Willhaben появятся справа. Почта для просмотра не нужна.",
                "Browse Willhaben results on the right. No mailbox required.",
                "Originalanzeigen von willhaben erscheinen rechts. Kein Postfach nötig.",
              )
            : t(
                "DealHunter для Windows покажет выдачу Willhaben рядом с поиском. Подключать почту не нужно.",
                "DealHunter for Windows shows Willhaben next to your search. No mailbox required.",
                "DealHunter für Windows zeigt willhaben neben der Suche. Kein Postfach nötig.",
              )
          : t(
              "Ссылки откроют текущие объявления на сайте. Внизу страницы появятся совпадения из писем и импорта.",
              "Links open current offers on the site. Matches from emails and imports appear below.",
              "Die Links öffnen aktuelle Anzeigen auf willhaben. Treffer aus E-Mails und Importen erscheinen unten.",
            )}
      </p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          await prepare(value);
        }}
        className="settings"
      >
        <label>
          {t("Что ищем?", "What are you looking for?", "Was suchst du?")}
          <input
            maxLength={100}
            readOnly={pending}
            required
            value={value}
            onChange={(e) => {
              setValue(e.target.value);
              setFilters(undefined);
              invalid(false);
            }}
            placeholder={t(
              "Кресло в Вене бесплатно",
              "Free armchair in Vienna",
              "Sessel in Wien zu verschenken",
            )}
          />
        </label>
        <div className="wh-examples">
          {[
            t(
              "Стойка для одежды в Вене",
              "Clothes rack in Vienna",
              "Kleiderständer in Wien",
            ),
            t(
              "Кресло в Вене бесплатно",
              "Free armchair in Vienna",
              "Sessel in Wien zu verschenken",
            ),
            t(
              "Маленький диван в Вене даром",
              "Free small sofa in Vienna",
              "Zweisitzer in Wien gratis",
            ),
          ].map((text) => (
            <button
              type="button"
              className="link"
              key={text}
              disabled={pending}
              onClick={() => prepare(text)}
            >
              {text}
            </button>
          ))}
        </div>
        {available && (!filters || canShow(filters)) ? (
          <div className="live-actions">
            <Button disabled={pending || !value.trim()} type="submit">
              {pending ? (
                <LoaderCircle className="animate-spin" />
              ) : (
                <PanelsTopLeft />
              )}
              {t("Показать объявления", "Show listings", "Anzeigen ansehen")}
            </Button>
            {!filters && (
              <button
                className="link"
                type="button"
                disabled={pending || !value.trim()}
                onClick={() => prepare(value, false)}
              >
                {t("Только локально", "Search locally", "Nur lokal")}
              </button>
            )}
          </div>
        ) : (
          !filters && (
            <Button disabled={pending || !value.trim()} variant="outline">
              <Search />
              {t("Подготовить поиск", "Prepare search", "Suche vorbereiten")}
            </Button>
          )
        )}
      </form>
      {error && (
        <p role="alert">
          {t("Уточните запрос", "Refine your query", "Suche präzisieren")}
        </p>
      )}
      {available && (
        <small className="live-note">
          {t(
            "При просмотре Willhaben получит поисковые слова и фильтры. В базу DealHunter попадают только письма и импорт.",
            "Willhaben receives search terms and filters when viewing. Only alerts and imports enter your catalog.",
            "Beim Anzeigen erhält willhaben Suchbegriffe und Filter. Nur E-Mails und Importe landen im Katalog.",
          )}
        </small>
      )}
      {filters && (
        <>
          <div className="tags">
            {[
              filters.brand,
              filters.model,
              seatLabel(filters.category, t) || filters.category,
              filters.city,
              filters.min_price != null ? "≥ " + filters.min_price + " €" : "",
              filters.max_price != null ? priceLimit(filters.max_price, t) : "",
            ]
              .filter(Boolean)
              .map((text, i) => (
                <span key={i}>{text}</span>
              ))}
          </div>
          {available &&
          (filters.radius_km ||
            (filters.city && filters.city !== "Wien") ||
            filters.condition ||
            filters.delivery_available != null ||
            filters.required_features?.length) ? (
            <p className="wh-error">
              {t(
                "Дополнительные фильтры и города кроме Вены уточните в выдаче Willhaben.",
                "Set additional filters and locations outside Vienna in Willhaben.",
                "Zusatzfilter und Orte außerhalb Wiens auf willhaben einstellen.",
              )}
            </p>
          ) : null}
          {filters.keywords?.length ? (
            <KeywordLinks
              key={filters.keywords.join("|")}
              filters={filters}
              selectTerm={(term) => {
                const next = {
                  ...filters,
                  keywords: [
                    term,
                    ...(filters.keywords || []).filter((k) => k !== term),
                  ],
                };
                setFilters(next);
                setViewing(true);
                showInPanel(next);
              }}
              change={(f) => {
                setFilters(f);
                if (native && viewing) showInPanel(f);
              }}
            />
          ) : seatLabel(filters.category, t) ? (
            <SeatingLinks filters={filters} />
          ) : (
            !native && (
              <Button asChild>
                <a
                  href={marketUrl(filters)}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t(
                    "Открыть поиск на Willhaben",
                    "Open search on Willhaben",
                    "Suche auf willhaben öffnen",
                  )}{" "}
                  <ExternalLink />
                </a>
              </Button>
            )
          )}
        </>
      )}
      <details open={!available}>
        <summary>
          {t(
            "Как получать уведомления",
            "How to get alerts",
            "Benachrichtigungen einrichten",
          )}
        </summary>
        <ol>
          <li>
            {t(
              "Проверьте цену, город и характеристики на Willhaben.",
              "Check price, location and features on Willhaben.",
              "Preis, Ort und Merkmale auf willhaben prüfen.",
            )}
          </li>
          <li>
            {t(
              "Нажмите «Suchagent aktivieren» и выберите E-Mail.",
              "Click “Suchagent aktivieren” and select E-Mail.",
              "„Suchagent aktivieren“ wählen und E-Mail einschalten.",
            )}
          </li>
          <li>
            {t(
              "Оставьте DealHunter запущенным. Новые предложения из писем появятся ниже.",
              "Keep DealHunter running. New offers from email will appear below.",
              "DealHunter laufen lassen. Neue Angebote aus E-Mails erscheinen unten.",
            )}
          </li>
        </ol>
        <a
          className="link"
          target="_blank"
          rel="noopener noreferrer"
          href="https://hilfe.willhaben.at/hc/de/articles/360021519039-Was-ist-der-Suchagent-und-wie-kann-ich-einen-erstellen"
        >
          {t("Инструкция Willhaben", "Willhaben guide", "Willhaben-Hilfe")}
          <ExternalLink size={14} />
        </a>
      </details>
      {filters && value.trim() && (
        <Button
          disabled={saved}
          variant="outline"
          onClick={() =>
            task(
              "saved",
              "POST",
              {
                name: value.trim(),
                filters: { ...filters, source: "willhaben" },
              },
              t("Поиск сохранён", "Search saved", "Gespeichert"),
            )
          }
        >
          {saved && <Check />}
          {saved
            ? t(
                "Сохранено в DealHunter",
                "Saved in DealHunter",
                "In DealHunter gespeichert",
              )
            : t(
                "Также сохранить в DealHunter",
                "Also save in DealHunter",
                "Auch in DealHunter speichern",
              )}
        </Button>
      )}
    </section>
  );
}

export function Willhaben() {
  const { t, data, search, query, results } = useStore();
  const { available } = useViewer();
  const [pending, checking] = useState(false);
  const [filters, setFilters] = useState<Filters | undefined>(
    query.trim() ||
      results?.filters.model ||
      results?.filters.category ||
      results?.filters.keywords?.length
      ? results?.filters
      : undefined,
  );
  const selected: Filters = { ...filters, source: "willhaben" };
  const matches = useQuery({
    queryKey: ["willhaben-matches", selected],
    queryFn: () =>
      api<Results>("search", "POST", { filters: selected, limit: 200 }),
    enabled: !!filters,
    staleTime: 10000,
    refetchInterval: 60000,
  });
  const items = (
    filters
      ? [...(matches.data?.items || [])]
      : data.items.filter((x) => x.source === "willhaben")
  ).sort((a, b) => Date.parse(b.updated) - Date.parse(a.updated));
  const box = data.mailbox;
  return (
    <>
      <div className="bar">
        <h1>Willhaben</h1>
        {available ? (
          <span className="state">
            {t(
              "Просмотр без почты",
              "Browse without email",
              "Ohne E-Mail ansehen",
            )}
          </span>
        ) : (
          <span
            className={
              "state " +
              (!box.configured || box.paused || box.state.error ? "paused" : "")
            }
          >
            {!box.configured
              ? t("Нет подключения", "Disconnected", "Nicht verbunden")
              : box.paused
                ? t("Пауза", "Paused", "Pausiert")
                : box.state.error
                  ? t("Ошибка почты", "Mail error", "Mailfehler")
                  : t("Автопоиск включён", "Auto sync on", "Abruf aktiv")}
          </span>
        )}
      </div>
      <div className={available ? "wh-grid wh-live" : "wh-grid"}>
        <Setup
          filters={filters}
          setFilters={setFilters}
          pending={pending}
          checking={checking}
        />
        {available ? (
          <details className="wh-mail" open={!!box.state.error}>
            <summary>
              <MailCheck size={18} />
              {t(
                "Уведомления по почте",
                "Email alerts",
                "E-Mail-Benachrichtigungen",
              )}
              <span className="state">
                {box.state.error
                  ? t("Ошибка", "Error", "Fehler")
                  : box.configured && !box.paused
                    ? t("Включены", "On", "Aktiv")
                    : t("Необязательно", "Optional", "Optional")}
              </span>
            </summary>
            <Mailbox />
          </details>
        ) : (
          <Mailbox />
        )}
      </div>
      <div className="section">
        <h2>
          {available
            ? t("Письма и импорт", "Email and imports", "E-Mails und Importe")
            : filters
              ? t(
                  "Совпадения в DealHunter",
                  "Matches in DealHunter",
                  "Treffer in DealHunter",
                )
              : t(
                  "Объявления Willhaben",
                  "Willhaben listings",
                  "Willhaben-Anzeigen",
                )}{" "}
          <span>{pending ? "…" : items.length}</span>
        </h2>
        {filters ? (
          <button className="link" onClick={() => setFilters(undefined)}>
            {t("Показать все", "Show all", "Alle anzeigen")}
          </button>
        ) : (
          !!items.length && (
            <button
              className="link"
              onClick={() => search("", { source: "willhaben" })}
            >
              {t("Фильтры", "Filters", "Filter")} <ArrowRight size={14} />
            </button>
          )
        )}
      </div>
      {pending || (filters && matches.isPending) ? (
        <div className="skeleton h-32" />
      ) : filters && matches.isError ? (
        <p role="alert">
          {t(
            "Не удалось проверить совпадения",
            "Could not check matches",
            "Treffer konnten nicht geprüft werden",
          )}
        </p>
      ) : items.length ? (
        <Grid items={items} />
      ) : (
        <div className="panel empty">
          <Inbox />
          <h3>
            {available
              ? t(
                  "Пока нет сохранённых объявлений",
                  "No stored listings yet",
                  "Noch keine gespeicherten Anzeigen",
                )
              : filters
                ? t(
                    "В полученных объявлениях совпадений пока нет",
                    "No matches in received listings yet",
                    "Noch keine Treffer in empfangenen Anzeigen",
                  )
                : t(
                    "Предложений пока нет",
                    "No offers yet",
                    "Noch keine Angebote",
                  )}
          </h3>
          <p>
            {available
              ? t(
                  "Для просмотра свежих предложений нажмите «Показать объявления» выше.",
                  "Use Show listings above to browse current offers.",
                  "Für aktuelle Angebote oben auf „Anzeigen ansehen“ klicken.",
                )
              : filters
                ? t(
                    "Откройте поиск на Willhaben выше, чтобы посмотреть, что доступно сейчас.",
                    "Use the Willhaben links above to see current offers.",
                    "Aktuelle Angebote über die willhaben-Links oben öffnen.",
                  )
                : t(
                    "Здесь появятся объявления из уведомлений и сохранённых ссылок Willhaben. Демо-товары скрыты.",
                    "Offers from alerts and saved Willhaben links will appear here. Demo offers are hidden.",
                    "Angebote aus Benachrichtigungen und gespeicherten Links erscheinen hier. Demoartikel sind ausgeblendet.",
                  )}
          </p>
        </div>
      )}
    </>
  );
}
