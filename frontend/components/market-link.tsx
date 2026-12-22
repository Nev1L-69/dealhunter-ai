import { useState } from "react";
import { ExternalLink } from "lucide-react";
import { money, type Filters, type T } from "@/lib/data";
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

export function marketUrl(
  f: Filters,
  path = categoryPath(f.category),
  keyword?: string,
) {
  const params = new URLSearchParams();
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
  if (words) params.set("keyword", words);
  const free = f.max_price === 0;
  if (!free && f.min_price != null)
    params.set("PRICE_FROM", String(f.min_price));
  if (!free && f.max_price != null) params.set("PRICE_TO", String(f.max_price));
  if (f.city?.toLowerCase() === "wien" && !f.radius_km)
    params.set("areaId", "900");
  const root = "https://www.willhaben.at/iad/kaufen-und-verkaufen/";
  return (
    root +
    (free ? "zu-verschenken/" : "") +
    "marktplatz" +
    (path ? "/" + path : "") +
    (params.size ? "?" + params : "")
  );
}

export function KeywordLinks({
  filters: f,
  change,
}: {
  filters: Filters;
  change: (filters: Filters) => void;
}) {
  const { t } = useStore();
  const terms = f.keywords || [];
  const [custom, setCustom] = useState("");
  const [editing, edit] = useState(false);
  if (!terms.length) return null;
  const uncertain = /[а-яё]/i.test(terms[0]);
  const valid = !!custom.trim() && !/[а-яё@]|:\/\//i.test(custom);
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
            {terms.map((term, i) => (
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
            ))}
          </div>
          <p>
            {terms[0].startsWith("Kleiderständer")
              ? t(
                  "Kleiderständer — напольная вешалка, Kleiderstange — перекладина, Rollgarderobe — стойка на колёсах.",
                  "Kleiderständer is a clothes rack, Kleiderstange a rail and Rollgarderobe a rolling rack.",
                  "Kleiderständer, Kleiderstange oder eine fahrbare Rollgarderobe auswählen.",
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
  const kind = categoryPath(f.category);
  if (!kind) return null;
  const small = f.category?.startsWith("2-Sitzer");
  const choices: [string, string][] = [];
  if (kind !== sofas) {
    choices.push([
      t("Мягкие кресла", "Armchairs", "Fauteuils"),
      marketUrl(f, armchairs, ""),
    ]);
    choices.push(["Sessel", marketUrl(f, seating, "Sessel")]);
  }
  if (kind !== armchairs) {
    if (small) {
      choices.push(["2-Sitzer", marketUrl(f, sofas, "2-Sitzer")]);
      choices.push(["Zweisitzer", marketUrl(f, sofas, "Zweisitzer")]);
    }
    choices.push([
      t("Все диваны", "All sofas", "Alle Sofas"),
      marketUrl(f, sofas, ""),
    ]);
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
        {choices.map(([label, url]) => (
          <Button key={label} variant="outline" asChild>
            <a href={url} target="_blank" rel="noopener noreferrer">
              {label} <ExternalLink size={14} />
            </a>
          </Button>
        ))}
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
