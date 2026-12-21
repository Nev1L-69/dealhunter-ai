import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowLeft,
  Plus,
  X,
  Columns3,
  MapPin,
  ExternalLink,
  MessageSquare,
  Upload,
  ChevronRight,
  Copy,
} from "lucide-react";
import { useStore } from "@/lib/context";
import { Button } from "./ui/button";
import { Empty, Photo, Favorite, Badge, SavedRow } from "./browse";
import {
  api,
  Listing,
  date,
  money,
  condition,
  Activity,
  cities,
  Preferences,
} from "@/lib/data";

export function SavedPage() {
  const { t, data, go } = useStore();
  return (
    <>
      <div className="bar">
        <h1>{t("Мои поиски", "Saved searches", "Suchaufträge")}</h1>
        <Button onClick={() => go("search")}>
          <Plus />
          {t("Новый поиск", "New search", "Neue Suche")}
        </Button>
      </div>
      <div className="panel list">
        {data.saved.map((s) => (
          <SavedRow key={s.id} row={s} manage />
        ))}
        {!data.saved.length && <Empty />}
      </div>
    </>
  );
}
export function Compare() {
  const { items, compare, toggleCompare, t, go } = useStore();
  const list = items.filter((x) => compare.includes(x.id));
  return (
    <>
      <div className="bar">
        <h1>{t("Сравнение", "Compare", "Vergleich")}</h1>
        <Button disabled={list.length >= 4} onClick={() => go("search")}>
          <Plus />
          {t("Добавить", "Add", "Hinzufügen")} {list.length}/4
        </Button>
      </div>
      {!list.length ? (
        <Empty
          label={t(
            "Добавьте товары значком сравнения",
            "Select the compare icon on a listing",
            "Artikel zum Vergleich hinzufügen",
          )}
        />
      ) : (
        <div className="panel tablewrap">
          <table>
            <thead>
              <tr>
                <th></th>
                {list.map((x) => (
                  <th key={x.id}>
                    <button
                      className="float-right"
                      onClick={() => toggleCompare(x.id)}
                    >
                      <X size={16} />
                    </button>
                    <a href={"#listing/" + x.id}>
                      <Photo item={x} />
                      {x.title}
                    </a>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                t("Цена", "Price", "Preis"),
                "Deal Score",
                t("Состояние", "Condition", "Zustand"),
                t("Город", "City", "Ort"),
                t("Характеристики", "Specifications", "Daten"),
                t("Медиана", "Median", "Median"),
                t("Доставка", "Delivery", "Versand"),
                t("Источник", "Source", "Quelle"),
              ].map((s, i) => (
                <tr key={s}>
                  <th>{s}</th>
                  {list.map((x) => (
                    <td key={x.id}>
                      {
                        [
                          money(x.price),
                          x.score,
                          condition(x.condition, t),
                          x.city,
                          x.attributes.spec || "—",
                          x.market.median ? money(x.market.median) : "—",
                          x.delivery
                            ? t("Да", "Yes", "Ja")
                            : t("Нет", "No", "Nein"),
                          x.source,
                        ][i]
                      }
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
export function Details({ id }: { id: number }) {
  const { t, data, results, compare, toggleCompare, items, toast, task, go } =
    useStore();
  const detail = useQuery({
    queryKey: ["item", id],
    queryFn: () => api<Listing>("listings/" + id),
  });
  const [draft, setDraft] = useState("");
  if (detail.isError) return <Empty />;
  if (!detail.data) return <div className="skeleton h-96" />;
  const fresh = detail.data,
    match = results?.items.find((i) => i.id === id);
  const x = match?.price === fresh.price ? { ...fresh, ...match } : fresh;
  const language = data.prefs.language;
  const labels = [
    t("Цена", "Price", "Preis"),
    t("Требования", "Requirements", "Anforderungen"),
    t("Состояние", "Condition", "Zustand"),
    t("Расстояние", "Distance", "Entfernung"),
    t("Полнота данных", "Evidence", "Datenqualität"),
  ];
  const n = x.market.count,
    med = x.market.median,
    km = x.parts.distance[2].km;
  const reasons = [
    med
      ? t("Медиана", "Median", "Median") + " " + money(med)
      : t("Мало аналогов", "Insufficient peers", "Zu wenig Angebote"),
    t("Все фильтры пройдены", "All filters passed", "Alle Filter erfüllt"),
    condition(x.condition, t),
    km == null ? "—" : x.parts.distance[2].origin + " · " + km + " km",
    x.parts.confidence[2].fields +
      "/5 · " +
      (x.market.confidence === "high"
        ? t("высокая уверенность", "high confidence", "hohe Sicherheit")
        : x.market.confidence === "medium"
          ? t("средняя уверенность", "medium confidence", "mittlere Sicherheit")
          : t("низкая уверенность", "low confidence", "geringe Sicherheit")),
  ];
  return (
    <>
      <button
        className="link mb-5"
        onClick={() =>
          history.length > 1 ? history.back() : (location.hash = "overview")
        }
      >
        <ArrowLeft size={16} />
        {t("Назад", "Back", "Zurück")}
      </button>
      <div className="detail">
        <div>
          <div className="image">
            <Photo item={x} />
            <Badge x={x} />
            <Favorite x={x} />
          </div>
          <section className="panel chart">
            <h2>{t("История цены", "Price history", "Preisverlauf")}</h2>
            {(x.history?.length || 0) > 1 ? (
              <ResponsiveContainer width="100%" height={210} minWidth={0}>
                <AreaChart
                  data={x.history?.map((h) => ({
                    day: date(h.time, language, true),
                    price: h.price,
                  }))}
                  margin={{ top: 15, left: 0, right: 16 }}
                >
                  <defs>
                    <linearGradient id="area" x1="0" x2="0" y1="0" y2="1">
                      <stop stopColor="#0ca77c" stopOpacity=".26" />
                      <stop offset="100%" stopColor="#0ca77c" stopOpacity="0" />
                    </linearGradient>
                  </defs>
                  <CartesianGrid
                    vertical={false}
                    stroke="var(--line)"
                    strokeDasharray="4 4"
                  />
                  <XAxis
                    stroke="var(--muted)"
                    dataKey="day"
                    tickFormatter={(v) => String(v).split(",")[0]}
                    fontSize={11}
                    tickMargin={8}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    stroke="var(--muted)"
                    width={55}
                    fontSize={11}
                    domain={["auto", "auto"]}
                    unit=" €"
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "var(--paper)",
                      borderRadius: 10,
                    }}
                  />
                  <Area
                    type="stepAfter"
                    dataKey="price"
                    name={labels[0]}
                    unit=" €"
                    stroke="#00996b"
                    strokeWidth={2}
                    fill="url(#area)"
                    dot
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <p>
                {date(x.created, language, true)} · {money(x.price)}
              </p>
            )}
          </section>
        </div>
        <div>
          <p className="eyebrow">
            {x.source === "demo"
              ? t("Демо-объявление", "Demo listing", "Demoanzeige")
              : x.source}{" "}
            · #{x.id}
          </p>
          <h1>{x.title}</h1>
          <p className="location">
            <MapPin size={15} />
            {x.city} · {condition(x.condition, t)} ·{" "}
            {x.delivery
              ? t("Есть доставка", "Delivery", "Versand")
              : t("Самовывоз", "Pickup", "Abholung")}
          </p>
          <div className="price">
            {money(x.price)}
            {x.previous != null && <del>{money(x.previous)}</del>}
          </div>
          <div className="tools">
            <Button variant="outline" onClick={() => toggleCompare(id)}>
              <Columns3 />
              {compare.includes(id)
                ? t("Убрать", "Remove", "Entfernen")
                : t("Сравнить", "Compare", "Vergleichen")}
            </Button>
            <Button
              variant="outline"
              onClick={async () => {
                try {
                  setDraft(
                    (await api<{ draft: string }>("listings/" + id + "/draft"))
                      .draft,
                  );
                } catch {
                  toast("Error");
                }
              }}
            >
              <MessageSquare />
              {t("Черновик", "Draft", "Entwurf")}
            </Button>
            {x.url && (
              <a
                href={x.url}
                target="_blank"
                rel="noopener noreferrer"
                className="link"
              >
                Willhaben <ExternalLink size={16} />
              </a>
            )}
          </div>
          {x.source !== "demo" && (
            <Button
              className="mb-4 text-red-500"
              variant="ghost"
              size="sm"
              onClick={async () => {
                if (
                  !confirm(
                    t(
                      "Удалить импорт и историю цен?",
                      "Delete this import and its price history?",
                      "Import und Preisverlauf entfernen?",
                    ),
                  )
                )
                  return;
                if (await task("import/" + id, "DELETE")) {
                  if (compare.includes(id)) toggleCompare(id);
                  go("overview");
                }
              }}
            >
              {t("Удалить объявление", "Delete import", "Import löschen")}
            </Button>
          )}
          {draft && (
            <div className="panel mb-4">
              <p>{draft}</p>
              <Button
                variant="ghost"
                onClick={async () => {
                  await navigator.clipboard.writeText(draft);
                  toast(t("Скопировано", "Copied", "Kopiert"));
                }}
              >
                <Copy />
                {t("Скопировать", "Copy", "Kopieren")}
              </Button>
            </div>
          )}
          <h2>{t("Описание", "Description", "Beschreibung")}</h2>
          <p className="details">{x.description}</p>
          <div className="tags">
            <span>{x.attributes.spec || x.category}</span>
            {x.attributes.battery && (
              <span>
                {t("Аккумулятор", "Battery", "Akku")} {x.attributes.battery}%
              </span>
            )}
            {x.insights &&
              [...x.insights.features, ...x.insights.defects].map((s, i) => (
                <span key={i}>{s}</span>
              ))}
          </div>
          <section className="panel breakdown">
            <h2>
              Deal Score <b>{x.score} / 100</b>
            </h2>
            {Object.values(x.parts).map(([v, max], i) => (
              <div key={i}>
                <strong>{labels[i]}</strong>
                <b>
                  {v} / {max}
                </b>
                <p>{reasons[i]}</p>
                <progress value={v} max={max} />
              </div>
            ))}
            <p>
              {t("Аналогов", "Comparable listings", "Vergleichsangebote")} · {n}{" "}
              · {date(x.market.as_of, language, true)}
            </p>
            <p>
              {t(
                "Сравниваем цены объявлений. Итоговые цены сделок неизвестны.",
                "Based on asking prices. Actual sales may differ.",
                "Angebotspreise können vom Verkaufspreis abweichen.",
              )}
            </p>
          </section>
        </div>
      </div>
      {!!x.market.peers.length && (
        <div className="panel list mt-6">
          <h2>
            {t("Похожие предложения", "Similar offers", "Ähnliche Angebote")}
          </h2>
          {items
            .filter((p) => x.market.peers.includes(p.id))
            .slice(0, 4)
            .map((p) => (
              <a className="row" href={"#listing/" + p.id} key={p.id}>
                <Photo item={p} />
                <strong className="flex-1">
                  {p.title} · {p.city}
                </strong>
                {money(p.price)}
                <ChevronRight size={16} />
              </a>
            ))}
        </div>
      )}
    </>
  );
}
export function ActivityPage() {
  const { t, data } = useStore();
  const q = useQuery({
    queryKey: ["activity"],
    queryFn: () => api<Activity>("activity"),
    refetchInterval: 5000,
  });
  return (
    <>
      <h1>{t("Активность агента", "Agent activity", "KI-Aktivität")}</h1>
      {!q.data ? (
        q.isError ? (
          <Button onClick={() => q.refetch()}>Retry</Button>
        ) : (
          <div className="skeleton h-48" />
        )
      ) : !q.data.calls.length ? (
        <Empty />
      ) : (
        <>
          <div className="tags">
            {q.data.runs.slice(0, 3).map((r) => (
              <span key={r.id}>
                #{r.id} · {r.mode} · {r.ms} ms · {r.tokens} tokens · {r.status}
              </span>
            ))}
          </div>
          <div className="panel tablewrap">
            <table>
              <thead>
                <tr>
                  <th>MCP</th>
                  <th>{t("Время", "Time", "Zeit")}</th>
                  <th>ms</th>
                  <th>{t("Статус", "Status", "Status")}</th>
                  <th>{t("Результат", "Result", "Ergebnis")}</th>
                </tr>
              </thead>
              <tbody>
                {q.data.calls.map((c, i) => (
                  <tr key={i}>
                    <td>
                      <code>{c.tool}</code>
                    </td>
                    <td>{date(c.time, data.prefs.language, true)}</td>
                    <td>{c.ms}</td>
                    <td>{c.status}</td>
                    <td>
                      {Object.entries(c.summary)
                        .map(([k, v]) => k + " = " + v)
                        .join(" · ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
export function SettingsPage() {
  const { t, data, task, openImport } = useStore();
  const [prefs, set] = useState<Preferences>(data.prefs);
  return (
    <>
      <h1>{t("Настройки", "Settings", "Einstellungen")}</h1>
      <div className="panel settings">
        <label>
          {t("Язык", "Language", "Sprache")}
          <select
            value={prefs.language}
            onChange={(e) =>
              set({
                ...prefs,
                language: e.target.value as Preferences["language"],
              })
            }
          >
            <option value="ru">Русский</option>
            <option value="en">English</option>
            <option value="de">Deutsch</option>
          </select>
        </label>
        <label>
          {t("Ваш город", "Home city", "Wohnort")}
          <select
            value={prefs.city}
            onChange={(e) => set({ ...prefs, city: e.target.value })}
          >
            {cities.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        {(["alerts", "telegram", "ai"] as const).map((k, i) => {
          const ready = [true, data.telegram_ready, data.ai_ready][i];
          return (
            <label className="check" key={k}>
              <input
                type="checkbox"
                checked={prefs[k]}
                disabled={!ready}
                onChange={() => set({ ...prefs, [k]: !prefs[k] })}
              />
              {
                [
                  t(
                    "Уведомления о находках и ценах",
                    "New listings and price alerts",
                    "Neue Angebote und Preisalarme",
                  ),
                  "Telegram",
                  "OpenAI",
                ][i]
              }
              {!ready && (
                <p>
                  {t("Не настроено", "Not configured", "Nicht eingerichtet")}
                </p>
              )}
            </label>
          );
        })}
        <p>
          {t(
            "При включении OpenAI текст запроса и описания двух лучших предложений передаются в API. Telegram отправляет уведомления в настроенный чат.",
            "Enabling OpenAI sends your query and top two descriptions to the API. Telegram sends alerts to your configured chat.",
            "OpenAI erhält Anfrage und zwei Beschreibungen. Telegram sendet Hinweise an den konfigurierten Chat.",
          )}
        </p>
        <div className="tools">
          <Button
            onClick={() => {
              if (
                ((prefs.telegram && !data.prefs.telegram) ||
                  (prefs.ai && !data.prefs.ai)) &&
                !confirm(
                  t(
                    "Разрешить отправку данных в выбранные внешние сервисы?",
                    "Allow data sharing with the selected services?",
                    "Datenübertragung an gewählte Dienste erlauben?",
                  ),
                )
              )
                return;
              return task(
                "preferences",
                "PUT",
                prefs,
                t("Сохранено", "Saved", "Gespeichert"),
              );
            }}
          >
            {t("Сохранить", "Save", "Speichern")}
          </Button>
          <Button variant="outline" onClick={openImport}>
            <Upload />
            {t("Импорт", "Import", "Import")}
          </Button>
        </div>
      </div>
    </>
  );
}
export function Alerts() {
  const { data, t, items, task } = useStore();
  return (
    <>
      <div className="bar">
        <h1>{t("Уведомления", "Notifications", "Mitteilungen")}</h1>
        <Button variant="outline" onClick={() => task("read")}>
          {t("Прочитать все", "Mark all read", "Alle gelesen")}
        </Button>
      </div>
      {!data.notifications.length ? (
        <Empty />
      ) : (
        <div className="panel">
          {data.notifications.map((n) => (
            <a key={n.id} className="row" href={"#listing/" + n.listing_id}>
              <div className="flex-1">
                <strong>
                  {!n.seen ? "● " : ""}
                  {items.find((i) => i.id === n.listing_id)?.title} ·{" "}
                  {n.kind === "new"
                    ? t("Новое", "New", "Neu")
                    : n.kind === "target"
                      ? t("Цель достигнута", "Target hit", "Ziel erreicht")
                      : t("Снижение цены", "Price drop", "Preis gesunken")}
                </strong>
                <p>
                  {date(n.created, data.prefs.language, true)} · {n.status}
                </p>
              </div>
              {money(n.price)}
            </a>
          ))}
        </div>
      )}
    </>
  );
}
export function Importer({ close }: { close: () => void }) {
  const { t, task, search } = useStore();
  const [content, set] = useState(""),
    [url, link] = useState(""),
    [format, choose] = useState("text");
  return (
    <div className="overlay" onClick={close}>
      <form
        className="panel dialog settings"
        onClick={(e) => e.stopPropagation()}
        onSubmit={async (e) => {
          e.preventDefault();
          if (
            await task(
              "import",
              "POST",
              { format, content, url: url || null },
              t("Импорт завершён", "Imported", "Import abgeschlossen"),
            )
          ) {
            close();
            search("", { source: "import" });
          }
        }}
      >
        <div className="bar">
          <h2>
            {t("Импорт объявлений", "Import listings", "Anzeigen importieren")}
          </h2>
          <button type="button" onClick={close}>
            <X size={18} />
          </button>
        </div>
        <p>
          {t(
            "Вставьте объявление или текст уведомления Suchagent. Ссылки не загружаются.",
            "Paste an offer or Suchagent alert. Links are never fetched.",
            "Anzeige oder Suchagent-Text einfügen. Links werden nicht abgerufen.",
          )}
        </p>
        <select value={format} onChange={(e) => choose(e.target.value)}>
          <option value="text">{t("Текст", "Text", "Text")}</option>
          <option value="willhaben">Willhaben Suchagent</option>
          <option>JSON</option>
          <option>CSV</option>
        </select>
        <input
          type="file"
          accept=".txt,.json,.csv"
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (f) {
              choose(
                f.name.endsWith(".json")
                  ? "JSON"
                  : f.name.endsWith(".csv")
                    ? "CSV"
                    : "text",
              );
              set(await f.text());
            }
          }}
        />
        <textarea
          required
          rows={7}
          value={content}
          maxLength={300000}
          onChange={(e) => set(e.target.value)}
          placeholder={
            format === "JSON"
              ? '[{"title":"Laptop","price":500}]'
              : format === "CSV"
                ? "title,price,city\nLaptop,500,Wien"
                : "MacBook Air M2\n€ 520 · Wien\n16 GB RAM, 256 GB SSD"
          }
        />
        <input
          type="url"
          value={url}
          onChange={(e) => link(e.target.value)}
          placeholder="https://www.willhaben.at/iad/…"
        />
        <Button>
          <Upload />
          {t("Импортировать", "Import", "Importieren")}
        </Button>
      </form>
    </div>
  );
}
