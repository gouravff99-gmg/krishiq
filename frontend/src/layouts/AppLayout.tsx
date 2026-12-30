import { NavLink, Outlet } from "react-router-dom";
import { ChatWidget } from "../components/ChatWidget";
import { Logo } from "../components/Logo";
import { ServerStatus } from "../components/ServerStatus";

const link = ({ isActive }: { isActive: boolean }) =>
  `whitespace-nowrap rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
    isActive ? "bg-field-100 text-field-900" : "text-ink-soft hover:text-field-900"
  }`;

export function AppLayout() {
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-10 border-b border-line bg-paper/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-5">
          <NavLink to="/" aria-label="KRISHIK home">
            <Logo />
          </NavLink>
          <nav className="flex items-center gap-1" aria-label="Main">
            <NavLink to="/" end className={link}>
              Diagnose
            </NavLink>
            <NavLink to="/model" className={link}>
              <span className="sm:hidden">Model</span>
              <span className="hidden sm:inline">Model &amp; limits</span>
            </NavLink>
            <NavLink to="/performance" className={link}>
              Performance
            </NavLink>
            <ServerStatus />
          </nav>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-5 py-6 text-xs text-ink-mute sm:flex-row sm:justify-between">
          <p>KRISHIK · sugarcane disease detection · decision support, not a substitute for an agronomist.</p>
          <p>Trained on openly licensed public datasets — see Model &amp; limits.</p>
        </div>
      </footer>
      <ChatWidget />
    </div>
  );
}
