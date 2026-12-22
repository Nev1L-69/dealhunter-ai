import { ExternalLink } from "lucide-react";
import type { Filters } from "@/lib/data";
import { useStore } from "@/lib/context";
import { Button } from "./ui/button";

export function marketUrl(f: Filters) {
  const params = new URLSearchParams();
  const words = [f.brand, f.model].filter(Boolean).join(" ") || f.category;
  if (words) params.set("keyword", words);
  if (f.min_price != null) params.set("PRICE_FROM", String(f.min_price));
  if (f.max_price != null) params.set("PRICE_TO", String(f.max_price));
  if (f.city?.toLowerCase() === "wien" && !f.radius_km)
    params.set("areaId", "900");
  return (
    "https://www.willhaben.at/iad/kaufen-und-verkaufen/marktplatz?" +
    params.toString()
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
