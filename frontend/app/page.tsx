"use client";
import { useEffect, useState, useSyncExternalStore } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useQueryClient,
  useMutation,
} from "@tanstack/react-query";
import {
  LayoutDashboard,
  Sparkles,
  Bookmark,
  Heart,
  Columns3,
  Activity,
  Settings,
  Sun,
  Moon,
  Bell,
  PanelLeft,
  ChevronRight,
  Menu,
  X,
  Database,
  CloudUpload,
  Check,
  TriangleAlert,
  ScanSearch,
  Radio,
} from "lucide-react";
import { Willhaben } from "@/components/willhaben";
import { Button } from "@/components/ui/button";
import { api, translate, Filters, Workspace, Results } from "@/lib/data";
import { Context, Task } from "@/lib/context";
import { Home, Search, Grid, Empty } from "@/components/browse";
import {
  SavedPage,
  SettingsPage,
  Compare,
  Details,
  ActivityPage,
  Alerts,
  Importer,
} from "@/components/pages";

const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});
const subscribe = (cb: () => void) => {
  window.addEventListener("hashchange", cb);
  return () => window.removeEventListener("hashchange", cb);
};
function go(path: string) {
  window.location.hash = path;
  window.scrollTo(0, 0);
}
function App() {
  const cache = useQueryClient();
  const workspace = useQuery({
    queryKey: ["workspace"],
    queryFn: () => api<Workspace>("workspace"),
    refetchInterval: 60000,
  });
  const [menu, setMenu] = useState(false),
    [collapsed, collapse] = useState(false),
    [dark, theme] = useState(false),
    [upload, setUpload] = useState(false);
  const [compare, setCompare] = useState<number[]>([]);
  const [notice, setNotice] = useState<{ message: string; bad: boolean }>();
  const path = useSyncExternalStore(
    subscribe,
    () => location.hash.slice(1) || "overview",
    () => "overview",
  );
  const [page, id] = path.split("/");
  const data = workspace.data;
  const t = translate(data?.prefs.language || "ru");
  const toast = (message: string, bad = false) => setNotice({ message, bad });
  const lookup = useMutation({
    mutationFn: ({ query, filters }: { query: string; filters: Filters }) =>
      api<Results>("agent", "POST", { query, filters, limit: 200 }),
  });
  function search(query: string, filters: Filters = {}) {
    lookup.mutate({
      query,
      filters: data?.mailbox.configured
        ? { source: "willhaben", ...filters }
        : filters,
    });
    go("search");
  }
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [path]);
  useEffect(() => {
    const saved = localStorage.getItem("dh-theme");
    const items = JSON.parse(localStorage.getItem("dh-compare") || "[]");
    const init = requestAnimationFrame(() => {
      theme(saved === "dark");
      setCompare(items);
    });
    const key = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        go("search");
        setTimeout(() => document.getElementById("prompt")?.focus(), 70);
      }
      if (e.key === "Escape") {
        setMenu(false);
        setUpload(false);
      }
    };
    window.addEventListener("keydown", key);
    return () => {
      window.removeEventListener("keydown", key);
      cancelAnimationFrame(init);
    };
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document.documentElement.lang = data?.prefs.language || "ru";
  }, [dark, data?.prefs.language]);
  useEffect(() => {
    if (notice) {
      const timer = setTimeout(() => setNotice(undefined), 3500);
      return () => clearTimeout(timer);
    }
  }, [notice]);
  function toggleCompare(key: number) {
    if (!compare.includes(key) && compare.length >= 4)
      return toast(
        t(
          "Можно сравнить до 4 товаров",
          "Compare up to 4 items",
          "Maximal 4 Artikel",
        ),
        true,
      );
    const next = compare.includes(key)
      ? compare.filter((x) => x !== key)
      : [...compare, key];
    setCompare(next);
    localStorage.setItem("dh-compare", JSON.stringify(next));
    toast(t("В сравнении", "Compared", "Im Vergleich") + " · " + next.length);
  }
  const task: Task = async (url, method = "PUT", body, message) => {
    try {
      await api(url, method, body);
      await cache.invalidateQueries({ queryKey: ["workspace"] });
      if (url.startsWith("import") || url === "preferences") {
        lookup.reset();
        await cache.invalidateQueries({
          queryKey: ["item"],
          refetchType: "none",
        });
      }
      if (message) toast(message);
      return true;
    } catch {
      toast(
        t(
          "Не удалось выполнить действие. Проверьте данные.",
          "Action failed. Check your input.",
          "Aktion fehlgeschlagen. Eingabe prüfen.",
        ),
        true,
      );
      return false;
    }
  };
  if (!data)
    return (
      <main className="boot">
        {workspace.isError ? (
          <div className="panel">
            <TriangleAlert />
            Нет связи с сервером{" "}
            <Button onClick={() => workspace.refetch()}>Повторить</Button>
          </div>
        ) : (
          <>
            <div className="skeleton h-16" />
            <div className="skeleton h-44" />
            <div className="skeleton h-80" />
          </>
        )}
      </main>
    );
  const nav = [
    ["overview", t("Обзор", "Overview", "Übersicht"), LayoutDashboard, 0],
    ["search", t("AI-поиск", "AI Search", "KI-Suche"), Sparkles, 0],
    [
      "willhaben",
      "Willhaben",
      Radio,
      data.items.filter((x) => x.source === "willhaben").length,
    ],
    [
      "saved",
      t("Мои поиски", "Saved searches", "Suchaufträge"),
      Bookmark,
      data.saved.length,
    ],
    [
      "favorites",
      t("Избранное", "Favorites", "Favoriten"),
      Heart,
      data.favorites.length,
    ],
    [
      "compare",
      t("Сравнение", "Compare", "Vergleich"),
      Columns3,
      compare.length,
    ],
    [
      "activity",
      t("Активность агента", "Agent activity", "KI-Aktivität"),
      Activity,
      0,
    ],
    ["settings", t("Настройки", "Settings", "Einstellungen"), Settings, 0],
  ] as const;
  const title =
    nav.find((x) => x[0] === page)?.[1] ||
    (page === "listing"
      ? t("Объявление", "Listing", "Anzeige")
      : t("Уведомления", "Notifications", "Mitteilungen"));
  const links = nav.map(([route, label, Icon, count]) => (
    <a
      key={route}
      href={"#" + route}
      title={label}
      onClick={() => {
        setMenu(false);
        window.scrollTo(0, 0);
      }}
      className={"nav " + (route === page ? "selected" : "")}
    >
      <Icon size={19} />
      <span>{label}</span>
      {count > 0 && <b>{count}</b>}
    </a>
  ));
  const items = [
    ...data.items,
    ...(lookup.data?.items || []).filter(
      (i) => !data.items.some((a) => a.id === i.id),
    ),
  ];
  const fav = data.favorites
    .map((i) => items.find((x) => x.id === i))
    .filter((x) => !!x);
  const imported = data.items.some((x) => x.source !== "demo");
  return (
    <Context.Provider
      value={{
        data,
        t,
        task,
        go,
        compare,
        toggleCompare,
        toast,
        search,
        pending: lookup.isPending,
        error: lookup.isError,
        filters: lookup.variables?.filters || {},
        query: lookup.variables?.query || "",
        results: lookup.data,
        items,
        openImport: () => setUpload(true),
      }}
    >
      <div
        className={
          "shell " + (menu ? "drawer " : "") + (collapsed ? "compact" : "")
        }
      >
        {menu && (
          <button
            aria-label="Close"
            className="scrim"
            onClick={() => setMenu(false)}
          />
        )}
        <aside>
          <a href="#overview" onClick={() => setMenu(false)} className="brand">
            <i>
              <ScanSearch size={22} strokeWidth={2.25} />
            </i>
            <strong>DealHunter</strong>
            <em>AI</em>
          </a>
          <nav>
            <small>{t("Меню", "Menu", "Menü")}</small>
            {links.slice(0, 6)}
            <small>{t("Система", "System", "System")}</small>
            {links.slice(6)}
          </nav>
          <div className="aside-bottom">
            <button
              className="importLink"
              onClick={() => {
                setUpload(true);
                setMenu(false);
              }}
            >
              <CloudUpload size={19} />
              <span>{t("Импорт данных", "Import data", "Datenimport")}</span>
            </button>
            <div className="account">
              <b>DH</b>
              <div>
                <strong>{t("Мой профиль", "My profile", "Mein Profil")}</strong>
                <p>
                  {data.prefs.city}, {t("Австрия", "Austria", "Österreich")}
                </p>
              </div>
              <a
                href="#settings"
                onClick={() => setMenu(false)}
                aria-label="Settings"
              >
                <ChevronRight size={16} />
              </a>
            </div>
          </div>
        </aside>
        <div className="content">
          <header>
            <Button
              variant="ghost"
              size="icon"
              className="desktop"
              aria-label="Sidebar"
              onClick={() => collapse(!collapsed)}
            >
              <PanelLeft />
            </Button>
            <Button
              aria-label="Menu"
              className="mobile"
              variant="ghost"
              size="icon"
              onClick={() => setMenu(!menu)}
            >
              {menu ? <X /> : <Menu />}
            </Button>
            <span className="divider" />
            <span className="crumb">
              {t("Рабочее пространство", "Workspace", "Arbeitsbereich")}
            </span>
            <ChevronRight size={14} className="crumb" />
            <strong>{title}</strong>
            <div className="flex-1" />
            <button className="demo" onClick={() => go("willhaben")}>
              {data.mailbox.configured ? (
                <Radio size={14} />
              ) : (
                <Database size={14} />
              )}
              {data.mailbox.configured
                ? "Willhaben"
                : imported
                  ? t("Демо + импорт", "Demo + imports", "Demo + Import")
                  : t("Демо-режим", "Demo mode", "Demomodus")}
            </button>
            <span className="divider" />
            <Button
              aria-label="Theme"
              variant="ghost"
              size="icon"
              onClick={() => {
                theme(!dark);
                localStorage.setItem("dh-theme", dark ? "light" : "dark");
              }}
            >
              {dark ? <Sun /> : <Moon />}
            </Button>
            <Button
              aria-label="Notifications"
              variant="ghost"
              size="icon"
              className="relative"
              onClick={() => go("alerts")}
            >
              <Bell />
              {data.notifications.some((n) => !n.seen) && <i className="dot" />}
            </Button>
          </header>
          <main key={path}>
            {page === "search" ? (
              <Search />
            ) : page === "willhaben" ? (
              <Willhaben />
            ) : page === "saved" ? (
              <SavedPage />
            ) : page === "favorites" ? (
              <>
                <h1>{title}</h1>
                {fav.length ? <Grid items={fav} /> : <Empty />}
              </>
            ) : page === "compare" ? (
              <Compare />
            ) : page === "settings" ? (
              <SettingsPage />
            ) : page === "activity" ? (
              <ActivityPage />
            ) : page === "alerts" ? (
              <Alerts />
            ) : page === "listing" ? (
              <Details id={Number(id)} />
            ) : (
              <Home />
            )}
          </main>
        </div>
        {notice && (
          <div role="status" className="toast">
            {notice.bad ? <TriangleAlert /> : <Check />}
            {notice.message}
          </div>
        )}
        {upload && <Importer close={() => setUpload(false)} />}
      </div>
    </Context.Provider>
  );
}
export default function Page() {
  return (
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>
  );
}
