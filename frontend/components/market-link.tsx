import { useState } from "react";
import { ExternalLink, PanelsTopLeft } from "lucide-react";
import { api, money, type Filters, type T } from "@/lib/data";
import { useStore } from "@/lib/context";
import { Button } from "./ui/button";

const armchairs = "sofas-sessel/fauteuils-ohrensessel-5741";
const sofas = "sofagarnituren-couches-5747";
const seating = "sofas-sessel-5738";

export function priceLimit(max: number, t: T) {
  return max === 0
    ? t("Бесплатно · 0 €", "Free · €0", "Zu verschenken · 0 €")
    : "≤ " + money(max);
}

export function seatLabel(category: string | undefined, t: T) {
  switch (category) {
    case "Sessel":
      return t("Кресло", "Armchair", category);
    case "2-Sitzer":
      return t("Маленький диван", "Small sofa", category);
    case "Sofa":
      return t("Диван", "Sofa", category);
    case "2-Sitzer oder Sessel":
      return t(
        "Маленький диван или кресло",
        "Small sofa or armchair",
        category,
      );
    case "Sofa oder Sessel":
      return t("Диван или кресло", "Sofa or armchair", category);
  }
}

function categoryPath(category?: string) {
  switch (category) {
    case "Sessel":
      return armchairs;
    case "Sofa":
    case "2-Sitzer":
      return sofas;
    case "2-Sitzer oder Sessel":
    case "Sofa oder Sessel":
      return seating;
    default:
      return "";
  }
}

function marketFields(
  f: Filters,
  path = categoryPath(f.category),
  keyword?: string,
) {
  const words =
    [
      f.brand,
      f.model,
      keyword ??
        f.keywords?.[0] ??
        (f.category === "2-Sitzer" ? "2-Sitzer" : ""),
    ]
      .filter(Boolean)
      .join(" ") || (path ? "" : f.category);
  return {
    Keyword: words || "",
    Category: path,
    Min: f.min_price,
    Max: f.max_price,
    Vienna: f.city?.toLowerCase() === "wien" && !f.radius_km,
  };
}

export function marketUrl(f: Filters, path?: string, keyword?: string) {
  const { Keyword, Category, Min, Max, Vienna } = marketFields(
    f,
    path,
    keyword,
  );
  const params = new URLSearchParams();
  if (Keyword) params.set("keyword", Keyword);
  const free = Max === 0;
  if (!free && Min != null) params.set("PRICE_FROM", String(Min));
  if (!free && Max != null) params.set("PRICE_TO", String(Max));
  if (Vienna) params.set("areaId", "900");
  const root = "https://www.willhaben.at/iad/kaufen-und-verkaufen/";
  return (
    root +
    (free ? "zu-verschenken/" : "") +
    "marktplatz" +
    (Category ? "/" + Category : "") +
    (params.size ? "?" + params : "")
  );
}

type Bridge = {
  postMessage: (
    command: ReturnType<typeof marketFields> | "ready" | "hide",
  ) => void;
  addEventListener: (
    type: "message",
    receive: (event: MessageEvent) => void,
  ) => void;
  removeEventListener: (
    type: "message",
    receive: (event: MessageEvent) => void,
  ) => void;
};

export function desktopBridge() {
  if (typeof window === "undefined" || location.search !== "?desktop=1") return;
  return (window as Window & { chrome?: { webview?: Bridge } }).chrome?.webview;
}

function firstSearch(f: Filters) {
  if (f.category?.includes("oder Sessel"))
    return marketFields(f, armchairs, "");
  return marketFields(f);
}

export function canShow(f: Filters) {
  const s = firstSearch(f);
  return (
    !/[а-яё@:\\\p{C}]|www\.|\/\//iu.test(s.Keyword) &&
    !!(s.Keyword || s.Category || s.Min != null || s.Max != null || s.Vienna)
  );
}

export function showInPanel(f: Filters) {
  if (canShow(f)) desktopBridge()?.postMessage(firstSearch(f));
}

export function useViewer() {
  const { data, t, toast } = useStore();
  const native = !!desktopBridge();
  const available = !!data.desktop_ready || native;
  async function show(f: Filters, query: string) {
    if (!available || !canShow(f)) return;
    if (native) return showInPanel(f);
    try {
      await api("desktop", "POST", { query, filters: f });
      toast(
        t(
          "Поиск открыт в DealHunter для Windows",
          "Opened in DealHunter for Windows",
          "In DealHunter für Windows geöffnet",
        ),
      );
    } catch {
      toast(
        t(
          "Не удалось открыть окно. Перезапустите DealHunter.cmd.",
          "Cannot open the viewer. Restart DealHunter.cmd.",
          "Fenster nicht verfügbar. DealHunter.cmd neu starten.",
        ),
      );
    }
  }
  return { native, available, show };
}

export function ViewerButton({
  filters,
  query,
}: {
  filters: Filters;
  query: string;
}) {
  const { t } = useStore();
  const { available, show } = useViewer();
  if (!available || !canShow(filters)) return null;
  return (
    <Button onClick={() => show(filters, query)}>
      <PanelsTopLeft />
      {t("Показать в приложении", "View in app", "In der App anzeigen")}
    </Button>
  );
}

export function KeywordLinks({
  filters: f,
  change,
  selectTerm,
}: {
  filters: Filters;
  change: (filters: Filters) => void;
  selectTerm?: (term: string) => void;
}) {
  const { t } = useStore();
  const terms = f.keywords || [];
  const [custom, setCustom] = useState("");
  const [editing, edit] = useState(false);
  const [picked, pick] = useState("");
  const native = desktopBridge();
  if (!terms.length) return null;
  const uncertain = /[а-яё]/i.test(terms[0]);
  const valid = !!custom.trim() && canShow({ keywords: [custom.trim()] });
  return (
    <section className="seat-links keyword-links">
      <div className="keyword-title">
        <strong>
          {t(
            "На Willhaben по-немецки",
            "Search in German on Willhaben",
            "Suchbegriffe auf willhaben",
          )}
        </strong>
        {!uncertain && (
          <button
            type="button"
            className="link"
            onClick={() => {
              setCustom(uncertain ? "" : terms[0]);
              edit(!editing);
            }}
          >
            {editing
              ? t("Отмена", "Cancel", "Abbrechen")
              : t("Уточнить", "Refine", "Anpassen")}
          </button>
        )}
      </div>
      {uncertain ? (
        <p>
          {t(
            "Не удалось подобрать немецкое название. Уточните товар или введите свой вариант по-немецки.",
            "No German term found. Refine the product or enter a German keyword.",
            "Kein deutscher Begriff gefunden. Suche präzisieren oder deutschen Begriff eingeben.",
          )}
        </p>
      ) : (
        <>
          <div>
            {terms.map((term, i) =>
              native ? (
                <Button
                  key={term}
                  type="button"
                  variant={
                    (picked ? picked === term : i === 0) ? "default" : "outline"
                  }
                  onClick={() => {
                    if (selectTerm) return selectTerm(term);
                    pick(term);
                    native.postMessage(marketFields(f, undefined, term));
                  }}
                >
                  {term}
                </Button>
              ) : (
                <Button
                  asChild
                  key={term}
                  variant={i === 0 ? "default" : "outline"}
                >
                  <a
                    href={marketUrl(f, undefined, term)}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {term}
                    <ExternalLink size={14} />
                  </a>
                </Button>
              ),
            )}
          </div>
          <p>
            {terms[0].startsWith("Kleiderständer")
              ? t(
                  "Kleiderständer — напольная вешалка, Kleiderstange — перекладина, Rollgarderobe — стойка на колёсах.",
                  "Kleiderständer is a clothes rack, Kleiderstange a rail and Rollgarderobe a rolling rack.",
                  "Kleiderständer, Kleiderstange oder eine fahrbare Rollgarderobe auswählen.",
                )
              : native
                ? t(
                    "Выберите другое название, чтобы обновить выдачу справа.",
                    "Choose another term to refresh the results on the right.",
                    "Begriff wählen, um die Ergebnisse rechts zu ändern.",
                  )
                : t(
                    "Нажмите на подходящее название, чтобы открыть объявления на сайте.",
                    "Choose a term to see listings on the site.",
                    "Suchbegriff wählen, um Anzeigen auf der Website zu öffnen.",
                  )}
          </p>
        </>
      )}
      {(editing || uncertain) && (
        <form
          className="settings"
          onSubmit={(e) => {
            e.preventDefault();
            if (valid) {
              change({ ...f, keywords: [custom.trim()] });
              edit(false);
            }
          }}
        >
          <label>
            {t(
              "Свой запрос на немецком",
              "Custom German query",
              "Eigener Suchbegriff",
            )}
            <input
              value={custom}
              required
              maxLength={100}
              onChange={(e) => setCustom(e.target.value)}
              placeholder="Kleiderständer"
            />
          </label>
          <Button disabled={!valid} type="submit" variant="outline">
            {t("Применить", "Apply", "Übernehmen")}
          </Button>
        </form>
      )}
      {!f.radius_km && (!f.city || f.city === "Wien") && (
        <label className="keyword-city">
          <input
            type="checkbox"
            checked={f.city === "Wien"}
            onChange={(e) =>
              change({ ...f, city: e.target.checked ? "Wien" : undefined })
            }
          />
          {t("Только Вена", "Vienna only", "Nur Wien")}
        </label>
      )}
    </section>
  );
}

export function SeatingLinks({ filters: f }: { filters: Filters }) {
  const { t } = useStore();
  const native = desktopBridge();
  const kind = categoryPath(f.category);
  if (!kind) return null;
  const small = f.category?.startsWith("2-Sitzer");
  const choices: [string, string, string][] = [];
  if (kind !== sofas) {
    choices.push([t("Мягкие кресла", "Armchairs", "Fauteuils"), armchairs, ""]);
    choices.push(["Sessel", seating, "Sessel"]);
  }
  if (kind !== armchairs) {
    if (small) {
      choices.push(["2-Sitzer", sofas, "2-Sitzer"]);
      choices.push(["Zweisitzer", sofas, "Zweisitzer"]);
    }
    choices.push([t("Все диваны", "All sofas", "Alle Sofas"), sofas, ""]);
  }
  return (
    <div className="seat-links">
      <strong>
        {f.max_price === 0
          ? t(
              "Отдают даром на Willhaben",
              "Free on Willhaben",
              "Zu verschenken auf willhaben",
            )
          : t(
              "Поиск на Willhaben",
              "Search on Willhaben",
              "Suche auf willhaben",
            )}
      </strong>
      <div>
        {choices.map(([label, path, term]) =>
          native ? (
            <Button
              key={label}
              variant="outline"
              type="button"
              onClick={() => native.postMessage(marketFields(f, path, term))}
            >
              {label}
            </Button>
          ) : (
            <Button key={label} variant="outline" asChild>
              <a
                href={marketUrl(f, path, term)}
                target="_blank"
                rel="noopener noreferrer"
              >
                {label} <ExternalLink size={14} />
              </a>
            </Button>
          ),
        )}
      </div>
      {small && (
        <p>
          {t(
            "Для небольшого дивана начните с 2-Sitzer или Zweisitzer. Уточните ширину в объявлении.",
            "Try 2-Sitzer or Zweisitzer for a small sofa. Check the width in the listing.",
            "Für ein kleines Sofa nach 2-Sitzer oder Zweisitzer suchen. Breite in der Anzeige prüfen.",
          )}
        </p>
      )}
    </div>
  );
}
export function MarketLink({
  filters,
  compact = false,
}: {
  filters: Filters;
  compact?: boolean;
}) {
  const { t } = useStore();
  if (/[а-яё]/i.test(filters.keywords?.[0] || "")) return null;
  const label = t(
    "Открыть на Willhaben",
    "Open on Willhaben",
    "Auf willhaben öffnen",
  );
  return (
    <Button
      variant={compact ? "ghost" : "outline"}
      size={compact ? "icon" : "default"}
      asChild
    >
      <a
        href={marketUrl(filters)}
        target="_blank"
        rel="noopener noreferrer"
        title={label}
        aria-label={label}
      >
        <ExternalLink />
        {!compact && "Willhaben"}
      </a>
    </Button>
  );
}
