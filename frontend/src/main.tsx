import { lazy, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  PanelLeftOpen,
  X,
  History as HistoryIcon,
  Table2,
  LayoutDashboard,
  FilePlus2,
  FlaskConical,
  ChartNoAxesCombined,
  BookOpen,
  Database,
  ChevronRight,
} from "lucide-react";
import { Overview, History } from "./Overview";
import { modes, ModeCards, type Mode } from "./Modes";
import { NewAudit } from "./NewAudit";
const Results = lazy(() =>
  import("./Results").then((m) => ({ default: m.Results })),
);
import { Lab, Bench } from "./Laboratory";
import { Docs } from "./Docs";
import "./style.css";
const nav = [
  ["overview", "Overview", LayoutDashboard],
  ["new", "New audit", FilePlus2],
  ["explorer", "Data explorer", Table2],
  ["history", "Audit history", HistoryIcon],
  ["lab", "Sample audits", FlaskConical],
  ["benchmark", "Benchmarks & validation", ChartNoAxesCombined],
  ["docs", "Help & guides", BookOpen],
] as const;
const route = () => location.hash.slice(1) || "overview";
function App() {
  const [path, P] = useState(route());
  const [menu, setMenu] = useState(false);
  useEffect(() => {
    const f = () => {
      P(route());
      setMenu(false);
    };
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  const [area, item, view] = path.split("/");
  const label = nav.find((n) => n[0] === area)?.[1] || "Audit report";
  useEffect(() => {
    document.title = label + " · AXIOM";
  }, [label]);
  function closeMenu() {
    setMenu(false);
    document.getElementById("menu-toggle")?.focus();
  }
  return (
    <div
      className="shell"
      onKeyDown={(e) => {
        if (menu && e.key === "Escape") closeMenu();
      }}
    >
      <a
        href="#main-content"
        className="skip"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("main-content")?.focus();
        }}
      >
        Skip to content
      </a>
      <aside className={menu ? "menu-open" : ""}>
        <a className="brand" href="#overview" onClick={() => setMenu(false)}>
          <img
            src="/brand/axiom-logo.svg"
            alt="AXIOM"
            width="128"
            height="30"
          />
        </a>
        <button
          id="menu-toggle"
          className="menu-toggle"
          aria-controls="workspace-nav"
          aria-expanded={menu}
          onClick={() => setMenu(!menu)}
        >
          {menu ? <X size={18} /> : <PanelLeftOpen size={18} />} Menu
        </button>
        <nav id="workspace-nav" aria-label="Main navigation">
          {["Workspace", "Resources"].map((group, i) => (
            <div className="nav-group" key={group}>
              <small>{group}</small>
              {(i ? nav.slice(4) : nav.slice(0, 4)).map(
                ([key, title, Icon]) => (
                  <a
                    key={key}
                    href={"#" + key}
                    onClick={() => setMenu(false)}
                    aria-current={area === key ? "page" : undefined}
                  >
                    <Icon size={17} />
                    {title}
                  </a>
                ),
              )}
            </div>
          ))}
        </nav>
        <div className="local">
          <Database size={15} />
          Local workspace
        </div>
      </aside>
      <main id="main-content" tabIndex={-1}>
        <div className="crumb">
          Workspace <ChevronRight size={13} />
          <b>{label}</b>
        </div>
        <article key={path}>
          {path.startsWith("audit/") ? (
            <Suspense fallback={<p role="status">Loading report…</p>}>
              <Results id={item} explorer={view === "explorer"} />
            </Suspense>
          ) : area === "new" ? (
            Object.hasOwn(modes, item) ? (
              <NewAudit mode={item as Mode} />
            ) : (
              <>
                <h1>New audit</h1>
                <p>Choose what you want to check.</p>
                <ModeCards />
              </>
            )
          ) : area === "history" || area === "explorer" ? (
            <History explorer={area === "explorer"} />
          ) : path === "lab" ? (
            <Lab />
          ) : path === "benchmark" ? (
            <Bench />
          ) : path === "docs" ? (
            <Docs />
          ) : (
            <Overview />
          )}
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
