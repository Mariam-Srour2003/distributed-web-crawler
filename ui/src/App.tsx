import { BrowserRouter, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";

import { useAuth } from "./auth";
import { useI18n } from "./i18n";
import { Ask } from "./views/Ask";
import { Dashboard } from "./views/Dashboard";
import { DocumentView } from "./views/DocumentView";
import { Graph } from "./views/Graph";
import { Login } from "./views/Login";
import { Search } from "./views/Search";

function LanguageButton() {
  const { language, setLanguage, t } = useI18n();
  return (
    <button
      className="button button--quiet"
      type="button"
      onClick={() => setLanguage(language === "en" ? "ar" : "en")}
    >
      {t("app.switchLanguage")}
    </button>
  );
}

/** The frame of every signed-in view. Without a session it sends to the login. */
function Frame() {
  const { session, signOut } = useAuth();
  const { t } = useI18n();
  const location = useLocation();

  if (session === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return (
    <div className="page">
      <header className="topbar">
        <span className="topbar__title">{t("app.title")}</span>
        <nav className="topbar__nav" aria-label={t("nav.main")}>
          <NavLink className="topbar__link" to="/" end>
            {t("nav.dashboard")}
          </NavLink>
          <NavLink className="topbar__link" to="/search">
            {t("nav.search")}
          </NavLink>
          <NavLink className="topbar__link" to="/ask">
            {t("nav.ask")}
          </NavLink>
          <NavLink className="topbar__link" to="/graph">
            {t("nav.graph")}
          </NavLink>
        </nav>
        <span className="topbar__user">
          {t("nav.signedInAs", { name: session.username })}{" "}
          <span className="badge">{t(`roles.${session.role}`)}</span>
        </span>
        <LanguageButton />
        <button className="button button--quiet" type="button" onClick={signOut}>
          {t("nav.signOut")}
        </button>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  );
}

function NotFound() {
  const { t } = useI18n();
  return <p className="notice">{t("app.notFound")}</p>;
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login languageButton={<LanguageButton />} />} />
        <Route element={<Frame />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/search" element={<Search />} />
          <Route path="/ask" element={<Ask />} />
          <Route path="/graph" element={<Graph />} />
          <Route path="/documents/:id" element={<DocumentView />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
