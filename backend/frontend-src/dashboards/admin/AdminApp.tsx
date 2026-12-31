import type { ComponentType, JSX } from "preact";
import { Suspense, lazy } from "preact/compat";
import { useEffect, useState } from "preact/hooks";
import { api, boot, useBrand } from "./api";
import { FeedbackProvider, useFeedback } from "./components/feedback";
import { Icon, Loader } from "./components/ui";
import { useRoute, type Route } from "./router";

export interface TabProps {
  route: Route;
}
interface Tab {
  key: string;
  name: string;
  icon: string;
  group: string;
  view: ComponentType<TabProps>;
}

const TABS: Tab[] = [
  { key: "", name: "Overview", icon: "layout-dashboard", group: "", view: lazy(() => import("./tabs/Overview")) },
  { key: "requests", name: "Quote requests", icon: "inbox", group: "Customers", view: lazy(() => import("./tabs/Requests")) },
  { key: "messages", name: "Messages", icon: "message-square", group: "Customers", view: lazy(() => import("./tabs/Messages")) },
  { key: "quotations", name: "Quotations", icon: "file-text", group: "Customers", view: lazy(() => import("./tabs/Quotations")) },
  { key: "materials", name: "Materials and prices", icon: "tag", group: "Customers", view: lazy(() => import("./tabs/Materials")) },
  { key: "services", name: "Services", icon: "wrench", group: "Website", view: lazy(() => import("./tabs/Services")) },
  { key: "gallery", name: "Photos and videos", icon: "image", group: "Website", view: lazy(() => import("./tabs/Gallery")) },
  { key: "reviews", name: "Testimonials", icon: "star", group: "Website", view: lazy(() => import("./tabs/Reviews")) },
  { key: "questions", name: "Questions", icon: "help-circle", group: "Website", view: lazy(() => import("./tabs/Questions")) },
  { key: "pages", name: "Page text", icon: "pencil", group: "Website", view: lazy(() => import("./tabs/Pages")) },
  { key: "team", name: "Team", icon: "users", group: "Website", view: lazy(() => import("./tabs/Team")) },
  { key: "search", name: "Search engines", icon: "globe", group: "Set up", view: lazy(() => import("./tabs/SearchEngines")) },
  { key: "settings", name: "Company settings", icon: "settings", group: "Set up", view: lazy(() => import("./tabs/Settings")) },
  { key: "account", name: "Sign-in and access", icon: "lock", group: "Set up", view: lazy(() => import("./tabs/Account")) },
];

export function AdminApp(): JSX.Element {
  return (
    <FeedbackProvider>
      <Shell />
    </FeedbackProvider>
  );
}

function Shell(): JSX.Element {
  const route = useRoute();
  const [open, setOpen] = useState(false);
  const { fail } = useFeedback();
  const key = route.path[0] ?? "";
  const tab = TABS.find((t) => t.key === key) ?? TABS[0]!;
  const screen = route.path.join("/");

  useEffect(() => {
    setOpen(false);
    document.title = `${tab.name} | Meks Media Tech`;
    window.scrollTo(0, 0);
  }, [screen]);
  useEffect(() => {
    const close = (e: KeyboardEvent): void => void (e.key === "Escape" && setOpen(false));
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  const signOut = async (): Promise<void> => {
    try {
      await api("/logout", { method: "POST" });
      location.href = "/login";
    } catch (error) {
      fail(error);
    }
  };

  const brand = useBrand();
  const View = tab.view;
  let group = "";
  return (
    <div class="shell">
      <div class="topbar">
        <button type="button" class="icon-btn" aria-label="Open menu" aria-expanded={open} onClick={() => setOpen(true)}><Icon name="menu" /></button>
        <strong>{tab.name}</strong>
      </div>
      {open && <div class="scrim" onClick={() => setOpen(false)} />}
      <aside class={`sidebar${open ? " open" : ""}`}>
        <div class="side-brand">
          <img src={brand.logoOnDark} alt={brand.wide ? brand.name : ""} />
          <span>{!brand.wide && <strong>{brand.name}</strong>}<small>Dashboard</small></span>
          <button type="button" class="icon-btn close" aria-label="Close menu" onClick={() => setOpen(false)}><Icon name="x" /></button>
        </div>
        <nav aria-label="Dashboard">
          {TABS.map((t) => {
            const heading = t.group !== group && t.group;
            group = t.group;
            return (
              <>
                {heading && <h2 key={heading}>{heading}</h2>}
                <a key={t.key} href={`#/${t.key}`} aria-current={t === tab ? "page" : undefined}><Icon name={t.icon} />{t.name}</a>
              </>
            );
          })}
        </nav>
        <div class="side-end">
          <a href="/" target="_blank" rel="noopener"><Icon name="external-link" />View website</a>
          <button type="button" onClick={() => void signOut()}><Icon name="log-out" />Sign out</button>
          <small>{boot.admin.name}, {boot.admin.email}</small>
        </div>
      </aside>
      <main class="work" key={key}>
        <Suspense fallback={<Loader />}>
          <View route={route} />
        </Suspense>
      </main>
    </div>
  );
}
