import { Suspense, lazy, useEffect, useState } from "react";
import { BrowserRouter, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";

import { useAuth } from "./auth";
import { useI18n } from "./i18n";
import type { MessageKey } from "./i18n";
import { Icon } from "./ui/icons";
import type { IconName } from "./ui/icons";
import { Button, ButtonLink, EmptyState, Skeleton } from "./ui/parts";
import { Ask } from "./views/Ask";
import { Dashboard } from "./views/Dashboard";
import { DocumentView } from "./views/DocumentView";
import { Graph } from "./views/Graph";
import { Home } from "./views/Home";
import { Login } from "./views/Login";
import { Search } from "./views/Search";

// The Results page carries every stored answer of the evaluation (about
// 140 kB of data): it is loaded only when it is opened.
const Results = lazy(() => import("./views/Results").then((module) => ({ default: module.Results })));

function LanguageButton({ dark }: { dark?: boolean }) {
  const { language, setLanguage, t } = useI18n();
  return (
    <Button
      variant={dark ? "ghost" : "quiet"}
      icon="globe"
      lang={language === "en" ? "ar" : "en"}
      onClick={() => setLanguage(language === "en" ? "ar" : "en")}
    >
      {t("app.switchLanguage")}
    </Button>
  );
}

const PAGES: { to: string; icon: IconName; key: MessageKey; end?: boolean }[] = [
  { to: "/", icon: "home", key: "nav.home", end: true },
  { to: "/ask", icon: "ask", key: "nav.ask" },
  { to: "/search", icon: "search", key: "nav.search" },
  { to: "/graph", icon: "graph", key: "nav.graph" },
  { to: "/dashboard", icon: "dashboard", key: "nav.dashboard" },
  { to: "/results", icon: "chart", key: "nav.results" },
];

/**
 * The frame of every signed-in view: a fixed side bar (on the right in
 * Arabic), a top bar with a menu button on a narrow screen. Without a
 * session it sends to the login.
 */
function Frame() {
  const { session, signOut } = useAuth();
  const { t } = useI18n();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => setMenuOpen(false), [location.pathname, location.search]);

  if (session === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return (
    <div className={menuOpen ? "frame frame--menu-open" : "frame"}>
      <a className="skip-link" href="#content">
        {t("app.skip")}
      </a>
      <header className="mobilebar">
        <span className="brand brand--small">
          <span className="brand__mark">
            <Icon name="building" />
          </span>
          {t("app.title")}
        </span>
        <button
          className="mobilebar__menu"
          type="button"
          aria-expanded={menuOpen}
          aria-controls="sidebar"
          onClick={() => setMenuOpen((open) => !open)}
        >
          <Icon name={menuOpen ? "close" : "menu"} label={menuOpen ? t("app.closeMenu") : t("app.menu")} />
        </button>
      </header>
      <aside className="sidebar" id="sidebar">
        <div className="brand">
          <span className="brand__mark">
            <Icon name="building" />
          </span>
          <span className="brand__text">
            <span className="brand__name">{t("app.title")}</span>
            <span className="brand__tagline">{t("app.tagline")}</span>
          </span>
        </div>
        <nav className="sidebar__nav" aria-label={t("nav.main")}>
          {PAGES.map((page) => (
            <NavLink key={page.to} className="sidebar__link" to={page.to} end={page.end}>
              <Icon name={page.icon} />
              {t(page.key)}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar__foot">
          <LanguageButton dark />
          <div className="sidebar__user">
            <Icon name="user" />
            <span className="sidebar__username">{t("nav.signedInAs", { name: session.username })}</span>
            <span className="badge badge--dark">{t(`roles.${session.role}`)}</span>
          </div>
          <Button variant="ghost" icon="signOut" onClick={signOut}>
            {t("nav.signOut")}
          </Button>
        </div>
      </aside>
      <main className="frame__main" id="content" tabIndex={-1}>
        <div className="frame__content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

function NotFound() {
  const { t } = useI18n();
  return (
    <EmptyState
      icon="flag"
      heading
      title={t("app.notFound")}
      text={t("app.notFoundNext")}
      action={
        <ButtonLink to="/" icon="home">
          {t("nav.home")}
        </ButtonLink>
      }
    />
  );
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login languageButton={<LanguageButton />} />} />
        <Route element={<Frame />}>
          <Route path="/" element={<Home />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/search" element={<Search />} />
          <Route path="/ask" element={<Ask />} />
          <Route path="/graph" element={<Graph />} />
          <Route path="/documents/:id" element={<DocumentView />} />
          <Route
            path="/results"
            element={
              <Suspense fallback={<Skeleton lines={6} />}>
                <Results />
              </Suspense>
            }
          />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
