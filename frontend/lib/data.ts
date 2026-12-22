export type Language = "ru" | "en" | "de";
export type T = (ru: string, en: string, de: string) => string;
export interface Filters {
  category?: string;
  brand?: string;
  model?: string;
  keywords?: string[];
  min_price?: number;
  max_price?: number;
  city?: string;
  radius_km?: number;
  condition?: string;
  required_features?: string[];
  excluded_features?: string[];
  delivery_available?: boolean;
  source?: string;
}
export interface Listing {
  id: number;
  title: string;
  category: string;
  model: string;
  brand: string;
  price: number;
  previous: number | null;
  source: string;
  photo: number | null;
  score: number;
  created: string;
  updated: string;
  city: string;
  condition: string;
  delivery: boolean;
  attributes: Record<string, string>;
  market: {
    median: number | null;
    saving: number | null;
    confidence: string;
    count: number;
    as_of: string;
    peers: number[];
  };
  parts: Record<
    string,
    [
      number,
      number,
      { discount?: number; km?: number; origin?: string; fields?: number },
    ]
  >;
  history?: { time: string; price: number }[];
  description?: string;
  url?: string;
  insights?: { features: string[]; defects: string[] };
}
export interface Saved {
  id: number;
  name: string;
  filters: Filters;
  active: boolean;
  target: number | null;
}
export interface Results {
  items: Listing[];
  total: number;
  filters: Filters;
  mode?: string;
}
export interface Preferences {
  language: Language;
  city: string;
  alerts: boolean;
  telegram: boolean;
  ai: boolean;
}
export interface Workspace extends Results {
  desktop_ready?: boolean;
  mailbox: {
    configured: boolean;
    mode: string;
    provider?: string;
    providers: string[];
    can_remember: boolean;
    busy: boolean;
    paused: boolean;
    interval: number;
    state: {
      checked?: string;
      last_offer?: string;
      error?: string;
      offers?: number;
      messages?: number;
      skipped?: number;
    };
  };
  prefs: Preferences;
  favorites: number[];
  saved: Saved[];
  notifications: {
    id: number;
    listing_id: number;
    kind: string;
    price: number;
    seen: boolean;
    created: string;
    status: string;
  }[];
  telegram_ready: boolean;
  ai_ready: boolean;
}
export interface Activity {
  calls: {
    tool: string;
    run: number;
    ms: number;
    summary: Record<string, string | number>;
    status: string;
    time: string;
  }[];
  runs: {
    id: number;
    mode: string;
    ms: number;
    tokens: number;
    status: string;
  }[];
}
export async function api<R>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<R> {
  const response = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: method === "GET" ? undefined : JSON.stringify(body ?? {}),
  });
  if (!response.ok) throw Error(String(response.status));
  return response.json();
}
export const money = (price: number) =>
  Intl.NumberFormat("de-AT", { maximumFractionDigits: 2 }).format(price) + " €";
export const cities = [
  "Wien",
  "Graz",
  "Linz",
  "Salzburg",
  "Innsbruck",
  "Klagenfurt",
  "St. Pölten",
  "Baden",
  "Mödling",
];
export function condition(key: string, t: T) {
  return (
    {
      new: t("Новый", "New", "Neu"),
      excellent: t("Отличное", "Excellent", "Sehr gut"),
      good: t("Хорошее", "Good", "Gut"),
      fair: t("Есть дефекты", "Fair", "Gebrauchsspuren"),
      unknown: t("Не указано", "Unknown", "Unbekannt"),
    }[key] || "—"
  );
}
export function date(s: string, lang: Language, full = false) {
  return new Date(s).toLocaleString(lang, {
    day: "numeric",
    month: "short",
    ...(full ? { hour: "2-digit", minute: "2-digit" } : {}),
  });
}
export function translate(lang: Language): T {
  return (r, e, d) => ({ ru: r, en: e, de: d })[lang];
}
export function discount(x: Listing) {
  return x.market.median && x.market.saving
    ? Math.round((x.market.saving * 100) / x.market.median)
    : 0;
}
