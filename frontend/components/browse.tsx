import { useState, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  KeywordLinks,
  MarketLink,
  priceLimit,
  seatLabel,
  SeatingLinks,
  ViewerButton,
} from "./market-link";
import {
  Sparkles,
  ArrowRight,
  ArrowDownRight,
  TrendingDown,
  Heart,
  MapPin,
  Bookmark,
  ScanSearch,
  Layers3,
  ChevronDown,
  CalendarDays,
  SlidersHorizontal,
  Columns3,
  Search as SearchIcon,
  Package,
  Plus,
  ChevronRight,
  RotateCcw,
} from "lucide-react";
import { Button } from "./ui/button";
import { useStore } from "@/lib/context";
import {
  condition,
  discount,
  Filters,
  Listing,
  money,
  cities,
  Saved,
  date,
  api,
  type Results,
} from "@/lib/data";

export function Photo({ item: x }: { item: Listing }) {
  return (
    <div
      role="img"
      aria-label={x.title}
      className={"photo " + (x.photo == null ? "blank" : "")}
      style={
        x.photo == null
          ? {}
          : {
              backgroundPosition:
                (x.photo % 3) * 50 + "% " + Math.floor(x.photo / 3) * 50 + "%",
            }
      }
    >
      {x.photo == null && <Package size={36} />}
    </div>
  );
}
export function Favorite({ x }: { x: Listing }) {
  const { t, data, task } = useStore(),
    marked = data.favorites.includes(x.id);
  return (
    <button
      aria-pressed={marked}
      className={"heart " + (marked ? "marked" : "")}
      title={t("Избранное", "Favorites", "Favoriten")}
      onClick={() =>
        task(
          "favorites/" + x.id + "?enabled=" + !marked,
          "PUT",
          {},
          marked
            ? t("Удалено из избранного", "Removed", "Entfernt")
            : t("Добавлено в избранное", "Added to favorites", "Gespeichert"),
        )
      }
    >
      <Heart size={17} fill={marked ? "currentColor" : "none"} />
    </button>
  );
}
export function Badge({ x }: { x: Listing }) {
  return (
    <span className="rating">
      <Sparkles size={13} fill="currentColor" />
      {x.score} <span>/ 100</span>
    </span>
  );
}
export function Grid({ items }: { items: Listing[] }) {
  const { t, toggleCompare, compare } = useStore();
  const [max, show] = useState(12);
  return (
    <>
      <div className="cards">
        {items.slice(0, max).map((x) => (
          <article className="item" key={x.id}>
            <a href={"#listing/" + x.id}>
              <div className="image">
                <Photo item={x} />
                <Badge x={x} />
              </div>
              <div className="cardtext">
                <h3>{x.title}</h3>
                <div className="spec">
                  {x.attributes.spec || condition(x.condition, t)}
                </div>
                <div className="price">
                  {x.price === 0
                    ? t("Бесплатно", "Free", "Zu verschenken")
                    : money(x.price)}
                  {discount(x) > 0 && (
                    <span
                      title={t("Ниже медианы", "Below median", "Unter Median")}
                    >
                      <ArrowDownRight size={14} />
                      {discount(x)}%
                    </span>
                  )}
                </div>
                <div className="location">
                  <MapPin size={14} />
                  {x.city || "—"}
                  <i />{" "}
                  {x.source === "demo"
                    ? t("Демо", "Demo", "Demo")
                    : x.source === "willhaben"
                      ? "Willhaben"
                      : t("Импорт", "Imported", "Import")}
                </div>
              </div>
            </a>
            <Favorite x={x} />
            <button
              title={t("Сравнить", "Compare", "Vergleichen")}
              aria-pressed={compare.includes(x.id)}
              className="compare"
              onClick={() => toggleCompare(x.id)}
            >
              <Columns3 size={16} />
            </button>
          </article>
        ))}
      </div>
      {items.length > max && (
        <Button
          variant="outline"
          className="mx-auto mt-5 flex"
          onClick={() => show(max + 12)}
        >
          {t("Показать ещё", "Show more", "Mehr anzeigen")}
        </Button>
      )}
    </>
  );
}
export function Empty({ label }: { label?: string }) {
  const { t, go } = useStore();
  return (
    <div className="empty panel">
      <ScanSearch />
      <h3>
        {label ||
          t("Пока ничего нет", "Nothing here yet", "Noch keine Einträge")}
      </h3>
      <Button variant="outline" onClick={() => go("search")}>
        {t("Перейти к поиску", "Search listings", "Zur Suche")}
      </Button>
    </div>
  );
}
function Prompt({
  value,
  set,
  submit,
}: {
  value: string;
  set: (s: string) => void;
  submit: () => void;
}) {
  const { t, pending } = useStore();
  return (
    <form
      className="prompt"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <Sparkles className="shine" size={23} />
      <input
        aria-label="Search"
        id="prompt"
        value={value}
        onChange={(e) => set(e.target.value)}
        maxLength={500}
        placeholder={t(
          "Что ищем? Например, MacBook Air M2 до 600 € в Вене",
          "Try MacBook Air M2 under €600 in Vienna",
          "Zum Beispiel MacBook Air M2 bis 600 € in Wien",
        )}
      />
      <kbd>Ctrl K</kbd>
      <Button disabled={pending} aria-label="Go">
        <span>{t("Найти", "Search", "Suchen")}</span>
        <ArrowRight size={17} />
      </Button>
    </form>
  );
}
function Section({ title, click }: { title: string; click: () => void }) {
  const { t } = useStore();
  return (
    <div className="section">
      <h2>{title}</h2>
      <button className="link" onClick={click}>
        {t("Все", "View all", "Alle")} <ArrowRight size={15} />
      </button>
    </div>
  );
}
export function SavedRow({
  row: x,
  manage = false,
}: {
  row: Saved;
  manage?: boolean;
}) {
  const { t, search, task, data } = useStore();
  return (
    <div className="row">
      <i className="tile">
        <SearchIcon size={18} />
      </i>
      <button
        className="grow text-left min-w-0"
        onClick={() => search("", x.filters)}
      >
        <strong>{x.name}</strong>
        <p>
          {[
            x.filters.city ||
              t("Вся Австрия", "All Austria", "Ganz Österreich"),
            x.filters.max_price != null
              ? priceLimit(x.filters.max_price, t)
              : "",
            x.target != null
              ? t("Цель ", "Target ", "Ziel ") + money(x.target)
              : "",
            x.filters.source === "demo" ? t("Демо", "Demo", "Demo") : "",
            x.filters.source === "willhaben" ? "Willhaben" : "",
          ]
            .filter(Boolean)
            .join(" · ")}
        </p>
      </button>
      {manage ? (
        <>
          <MarketLink filters={x.filters} compact />
          <button
            className={"state " + (!x.active ? "paused" : "")}
            onClick={() => task("saved/" + x.id + "?active=" + !x.active)}
          >
            {x.active
              ? t("Активен", "Active", "Aktiv")
              : t("Пауза", "Paused", "Pausiert")}
          </button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              if (
                confirm(t("Удалить поиск?", "Delete search?", "Suche löschen?"))
              )
                task("saved/" + x.id, "DELETE");
            }}
          >
            {t("Удалить", "Delete", "Löschen")}
          </Button>
        </>
      ) : (
        <>
          <span className="state">{t("Активен", "Active", "Aktiv")}</span>
          <a
            href="#saved"
            aria-label={data.prefs.language === "ru" ? "Открыть" : "Open"}
          >
            <ChevronRight size={16} />
          </a>
        </>
      )}
    </div>
  );
}
function Sparkline({ values, color }: { values: number[]; color: string }) {
  const min = Math.min(...values),
    range = Math.max(1, Math.max(...values) - min);
  const pts = values.map((v, i) => [
    (i * 90) / (values.length - 1),
    30 - ((v - min) * 25) / range,
  ]);
  const path = pts
    .map(([x, y], i) => {
      if (!i) return "M0 " + y;
      const [px, py] = pts[i - 1];
      const m = (x + px) / 2;
      return "C" + m + " " + py + " " + m + " " + y + " " + x + " " + y;
    })
    .join(" ");
  return (
    <svg className="spark" viewBox="0 0 90 38" style={{ color }} aria-hidden>
      <defs>
        <linearGradient id={"g" + color.slice(1)} x2="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".23" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={path + " V38 H0 Z"} fill={"url(#g" + color.slice(1) + ")"} />
      <path
        d={path}
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  );
}
export function Home() {
  const { t, data, search, go, items: allItems } = useStore(),
    [value, set] = useState(""),
    [days, period] = useState(7);
  const items = data.mailbox.configured
    ? allItems.filter((x) => x.source === "willhaben")
    : allItems;
  const [stamp] = useState(() => Date.now());
  const recent = (s: string) => stamp - Date.parse(s) < days * 86400000;
  const distinct = items
    .filter((x, i) => items.findIndex((y) => y.model === x.model) === i)
    .slice(0, 4);
  const active = data.saved.filter(
    (s) =>
      s.active && (!data.mailbox.configured || s.filters.source !== "demo"),
  );
  const fresh = items.filter((x) => recent(x.created));
  const drops = items
    .filter(
      (x) => x.previous != null && x.previous > x.price && recent(x.updated),
    )
    .sort((a, b) => Date.parse(b.updated) - Date.parse(a.updated));
  const deals = items.filter((x) => x.score >= 90);
  const stats = [
    [
      t("Активные поиски", "Active searches", "Aktive Suchen"),
      Bookmark,
      active.length,
      "#009e78",
      () => go("saved"),
      [],
    ],
    [
      t("Новые объявления", "New listings", "Neue Anzeigen"),
      Layers3,
      fresh.length,
      "#497def",
      () => go("search/new" + days),
      fresh.map((x) => x.created),
    ],
    [
      t("Снижения цен", "Price drops", "Preissenkungen"),
      TrendingDown,
      drops.length,
      "#e98a23",
      () => go("search/drops" + days),
      drops.map((x) => x.updated),
    ],
    [
      t("Рейтинг 90+", "Score 90+", "Bewertung 90+"),
      Sparkles,
      deals.length,
      "#9061ea",
      () => go("search/top"),
      deals.map((x) => x.updated),
    ],
  ] as const;
  return (
    <>
      <div className="bar">
        <h1>{t("Обзор", "Overview", "Übersicht")}</h1>
        <label className="period">
          <CalendarDays size={16} />
          <select
            aria-label="Period"
            value={days}
            onChange={(e) => period(+e.target.value)}
          >
            {[1, 7, 30].map((n) => (
              <option key={n} value={n}>
                {n === 1
                  ? t("За сутки", "Last day", "Letzter Tag")
                  : t(
                      "За " + n + " дней",
                      "Last " + n + " days",
                      "Letzte " + n + " Tage",
                    )}
              </option>
            ))}
          </select>
          <ChevronDown size={14} />
        </label>
      </div>
      <Prompt {...{ value, set }} submit={() => search(value)} />
      <div className="stats">
        {stats.map(([name, Icon, count, color, click, times], i) => {
          const values = Array.from(
            { length: 12 },
            (_, k) =>
              times.filter(
                (s) =>
                  Math.floor(
                    (stamp - Date.parse(s)) / ((days * 86400000) / 12),
                  ) ===
                  11 - k,
              ).length,
          );
          return (
            <button className="panel stat" onClick={click} key={name}>
              <span>
                <i
                  style={{
                    color,
                    background:
                      "color-mix(in srgb, " + color + " 11%, transparent)",
                  }}
                >
                  <Icon size={17} />
                </i>
                {name}
              </span>
              <div>
                <b>{count}</b>
                {i === 0 ? (
                  <span className="live">
                    <i />
                    {t("В работе", "Running", "Aktiv")}
                  </span>
                ) : (
                  <Sparkline values={values} color={color} />
                )}
              </div>
            </button>
          );
        })}
      </div>
      <Section
        title={t("Лучшие находки", "Top deals", "Beste Angebote")}
        click={() => search("")}
      />
      {distinct.length ? (
        <Grid items={distinct} />
      ) : (
        <section className="panel">
          <h3>
            {t(
              "Объявлений Willhaben пока нет",
              "No Willhaben listings yet",
              "Noch keine willhaben-Anzeigen",
            )}
          </h3>
          <button className="link mt-3" onClick={() => go("willhaben")}>
            {t("Настроить автопоиск", "Set up alerts", "Suchagent einrichten")}{" "}
            <ArrowRight size={16} />
          </button>
        </section>
      )}
      <div className="twocol">
        <section className="panel">
          <Section
            title={t("Активные поиски", "Active searches", "Aktive Suchen")}
            click={() => go("saved")}
          />
          {active.slice(0, 4).map((x) => (
            <SavedRow key={x.id} row={x} />
          ))}
          {!active.length && <Empty />}
        </section>
        <section className="panel">
          <Section
            title={t("Снижения цен", "Price drops", "Preissenkungen")}
            click={() => go("search/drops" + days)}
          />
          {drops.slice(0, 4).map((x) => (
            <a href={"#listing/" + x.id} className="row" key={x.id}>
              <Photo item={x} />
              <div className="grow min-w-0">
                <strong>{x.title}</strong>
                <p>
                  {x.city} · {date(x.updated, data.prefs.language, true)}
                </p>
              </div>
              <del>{money(x.previous!)}</del>
              <b className="emerald">{money(x.price)}</b>
            </a>
          ))}
          {!drops.length && <Empty />}
        </section>
      </div>
    </>
  );
}
export function Search() {
  const {
    t,
    results,
    search,
    filters,
    query,
    pending,
    error,
    task,
    items: allItems,
    data,
    go,
  } = useStore();
  const items = data.mailbox.configured
    ? allItems.filter((x) => x.source === "willhaben")
    : allItems;
  const [value, set] = useState(query),
    [f, update] = useState<Filters>(results?.filters || filters),
    [expand, toggle] = useState(false),
    [saving, save] = useState(false),
    [sort, order] = useState("score");
  const [stamp] = useState(() => Date.now());
  const [view, setView] = useState(() => location.hash.split("/")[1] || "");
  const editor = useRef<HTMLFormElement>(null);
  const defaults: Filters = data.mailbox.configured
    ? { source: "willhaben" }
    : {};
  const selected: Filters = {
    ...(results?.filters || filters),
    ...(!filters.source ? defaults : {}),
  };
  const updated = useQuery({
    queryKey: ["willhaben-matches", selected],
    queryFn: () =>
      api<Results>("search", "POST", { filters: selected, limit: 200 }),
    enabled: !!results && !view && selected.source === "willhaben",
    refetchInterval: 60000,
  });
  const [editing, edit] = useState(false);
  const current = editing ? f : value === query ? selected : defaults;
  function submit() {
    setView("");
    if (editing && query === value && results) {
      set("");
      search("", f);
    } else search(value, editing ? f : value === query ? filters : {});
    edit(false);
    save(false);
  }
  const days = Number(view.replace(/\D/g, "")) || 7;
  const recent = (s: string) => stamp - Date.parse(s) < days * 86400000;
  const shown =
    view === "top"
      ? items.filter((x) => x.score >= 90)
      : view.startsWith("drops")
        ? items.filter(
            (x) => x.previous && x.price < x.previous && recent(x.updated),
          )
        : view.startsWith("new")
          ? items.filter((x) => recent(x.created))
          : selected.source === "willhaben" && results
            ? (updated.data?.items ??
              results.items.filter((x) => x.source === "willhaben"))
            : results?.items || items;
  const sorted = [...shown].sort((a, b) =>
    sort === "price"
      ? a.price - b.price
      : sort === "date"
        ? Date.parse(b.created) - Date.parse(a.created)
        : b.score - a.score,
  );
  const total =
    selected.source === "willhaben"
      ? (updated.data?.total ?? sorted.length)
      : (results?.total ?? sorted.length);
  const fields = {
    category: t("Категория", "Category", "Kategorie"),
    brand: t("Бренд", "Brand", "Marke"),
    model: t("Модель", "Model", "Modell"),
    city: t("Город", "City", "Ort"),
    min_price: t("Цена от, €", "Min, €", "Min, €"),
    max_price: t("Цена до, €", "Max, €", "Max, €"),
    radius_km: t("Радиус, км", "Radius, km", "Radius, km"),
    required_features: t("Обязательно", "Required", "Erforderlich"),
    excluded_features: t("Исключить", "Exclude", "Ausschließen"),
  };
  function change(key: string, val: unknown) {
    update({ ...current, [key]: val });
    edit(true);
  }
  return (
    <>
      <h1>{t("AI-поиск", "AI Search", "KI-Suche")}</h1>
      <Prompt
        value={value}
        set={(s) => {
          set(s);
          edit(false);
        }}
        submit={submit}
      />
      <div className="tools">
        <Button variant="outline" onClick={() => toggle(!expand)}>
          <SlidersHorizontal />
          {t("Фильтры", "Filters", "Filter")}
        </Button>
        <Button
          variant="ghost"
          onClick={() => {
            set("");
            setView("");
            edit(false);
            search("");
            toggle(false);
            save(false);
          }}
        >
          <RotateCcw />
          {t("Сбросить", "Reset", "Löschen")}
        </Button>
        <div className="flex-1" />
        {!view && results && value === query && !pending && (
          <ViewerButton filters={current} query={value} />
        )}
        {!view &&
          results &&
          value === query &&
          !current.keywords?.length &&
          !seatLabel(current.category, t) && <MarketLink filters={current} />}
        {!view && (
          <Button
            variant="outline"
            disabled={pending}
            onClick={() => {
              if (!saving && value && (value !== query || !results)) submit();
              save(!saving);
            }}
          >
            <Bookmark />
            {t("Сохранить поиск", "Save search", "Suche speichern")}
          </Button>
        )}
      </div>
      {expand && (
        <section className="panel formgrid">
          {Object.entries(fields).map(([key, label]) => {
            const val = current[key as keyof Filters],
              numeric = key.includes("price") || key === "radius_km",
              multi = key.endsWith("features");
            return (
              <label key={key}>
                {label}
                <input
                  type={numeric ? "number" : "text"}
                  min="0"
                  list={
                    key === "city"
                      ? "cities"
                      : key === "category"
                        ? "categories"
                        : undefined
                  }
                  value={Array.isArray(val) ? val.join(",") : String(val ?? "")}
                  onChange={(e) =>
                    change(
                      key,
                      e.target.value
                        ? numeric
                          ? +e.target.value
                          : multi
                            ? e.target.value.split(",")
                            : e.target.value
                        : undefined,
                    )
                  }
                />
              </label>
            );
          })}
          <datalist id="cities">
            {cities.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </datalist>
          <datalist id="categories">
            {[...new Set(items.map((x) => x.category))].map((c) => (
              <option key={c}>{c}</option>
            ))}
          </datalist>
          <label>
            {t("Состояние", "Condition", "Zustand")}
            <select
              value={current.condition || ""}
              onChange={(e) => change("condition", e.target.value || undefined)}
            >
              <option value="">—</option>
              {["new", "excellent", "good", "fair", "unknown"].map((c) => (
                <option value={c} key={c}>
                  {condition(c, t)}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t("Доставка", "Delivery", "Versand")}
            <select
              value={String(current.delivery_available ?? "")}
              onChange={(e) =>
                change(
                  "delivery_available",
                  e.target.value ? e.target.value === "true" : undefined,
                )
              }
            >
              <option value="">—</option>
              <option value="true">{t("Есть", "Yes", "Ja")}</option>
              <option value="false">{t("Нет", "No", "Nein")}</option>
            </select>
          </label>
          <label>
            {t("Источник", "Source", "Quelle")}
            <select
              value={current.source || "all"}
              onChange={(e) => change("source", e.target.value)}
            >
              <option value="all">{t("Все", "All", "Alle")}</option>
              <option value="willhaben">Willhaben</option>
              <option value="demo">Demo</option>
              <option value="import">{t("Импорт", "Imports", "Import")}</option>
            </select>
          </label>
          <Button onClick={submit}>
            {t("Применить", "Apply", "Anwenden")}
          </Button>
        </section>
      )}
      {saving && !pending && !error && (
        <form
          ref={editor}
          className="panel formgrid"
          onSubmit={async (e) => {
            e.preventDefault();
            const fd = new FormData(e.currentTarget);
            if (
              await task(
                "saved",
                "POST",
                {
                  name: fd.get("name"),
                  target: fd.get("target") || null,
                  filters: current,
                },
                t("Поиск сохранён", "Search saved", "Gespeichert"),
              )
            )
              save(false);
          }}
        >
          <label>
            {t("Название", "Name", "Name")}
            <input
              name="name"
              required
              maxLength={100}
              defaultValue={(
                current.model ||
                value ||
                current.keywords?.[0] ||
                ""
              ).slice(0, 100)}
            />
          </label>
          <label>
            {t("Целевая цена, €", "Target price, €", "Zielpreis, €")}
            <input type="number" min="0" step=".01" name="target" />
          </label>
          <Button disabled={pending || (!!value && !results)}>
            <Plus />
            {t("Сохранить", "Save", "Speichern")}
          </Button>
        </form>
      )}
      {!view &&
        (results || (pending && !!filters.keywords?.length)) &&
        value === query &&
        (current.keywords?.length ? (
          <KeywordLinks
            filters={current}
            change={(f) => {
              edit(false);
              const phrase = f.keywords?.[0] || "";
              search(phrase, f);
              set(phrase);
            }}
          />
        ) : (
          <SeatingLinks filters={current} />
        ))}
      <div className="section">
        <h2>
          {view === "top"
            ? t("Рейтинг 90+", "Score 90+", "Bewertung 90+")
            : view.startsWith("drops")
              ? t("Снижения цен", "Price drops", "Preissenkungen")
              : view
                ? t("Новые объявления", "New listings", "Neue Anzeigen")
                : selected.source === "willhaben"
                  ? t("В DealHunter", "In DealHunter", "In DealHunter")
                  : t("Результаты", "Results", "Ergebnisse")}{" "}
          <span>
            {pending ? "…" : sorted.length}
            {!view && results && total > sorted.length ? " / " + total : ""}
          </span>
        </h2>
        <select
          className="sort"
          value={sort}
          onChange={(e) => order(e.target.value)}
        >
          <option value="score">Deal Score</option>
          <option value="price">
            {t("Сначала дешевле", "Lowest price", "Preis aufsteigend")}
          </option>
          <option value="date">
            {t("Сначала новые", "Newest", "Neueste")}
          </option>
        </select>
      </div>
      {results && !view && (
        <div className="tags">
          <button
            type="button"
            className="link"
            onClick={() => go("willhaben")}
          >
            {t(
              "Автопоиск Willhaben",
              "Willhaben alerts",
              "Willhaben-Suchagent",
            )}
          </button>
          {[
            seatLabel(selected.category, t),
            selected.model,
            selected.city,
            selected.max_price != null ? priceLimit(selected.max_price, t) : "",
            ...(selected.required_features || []),
            results.mode,
          ]
            .filter(Boolean)
            .map((tag, i) => (
              <span key={i}>
                {tag === "battery>=85"
                  ? t("Аккумулятор ≥ 85%", "Battery ≥ 85%", "Akku ≥ 85%")
                  : tag === "undamaged"
                    ? t("Без повреждений", "Undamaged", "Unbeschädigt")
                    : tag === "local"
                      ? t("Локальный поиск", "Local search", "Lokale Suche")
                      : tag}
              </span>
            ))}
        </div>
      )}
      {pending ? (
        <div className="skeleton h-64" />
      ) : error ? (
        <div className="panel">
          {t(
            "Ошибка поиска. Проверьте фильтры.",
            "Search failed. Check filters.",
            "Filter prüfen.",
          )}
        </div>
      ) : !sorted.length && !view && selected.source === "willhaben" ? (
        <div className="panel empty">
          <h3>
            {t(
              "Совпадений в письмах и импорте пока нет",
              "No matches in email or imports yet",
              "Noch keine Treffer in E-Mails und Importen",
            )}
          </h3>
          <p>
            {t(
              "Здесь показаны только объявления из писем и импорта. Откройте поиск на Willhaben и включите Suchagent → E-Mail для новых объявлений.",
              "Only email alerts and imports appear here. Open a search on Willhaben and enable Suchagent → E-Mail for new listings.",
              "Hier erscheinen nur E-Mails und Importe. Auf willhaben suchen und Suchagent → E-Mail für neue Anzeigen aktivieren.",
            )}
          </p>
          <Button variant="outline" onClick={() => go("willhaben")}>
            {t("Настроить автопоиск", "Set up alerts", "Suchagent einrichten")}
            <ArrowRight />
          </Button>
        </div>
      ) : !sorted.length ? (
        <Empty
          label={t(
            "Нет совпадений. Измените условия.",
            "No matches. Try different filters.",
            "Keine Treffer. Filter ändern.",
          )}
        />
      ) : (
        <Grid items={sorted} />
      )}
    </>
  );
}
