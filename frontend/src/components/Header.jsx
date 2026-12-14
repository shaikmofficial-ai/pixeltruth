import { NavLink } from "react-router-dom";

const navLinkClass = ({ isActive }) =>
  `px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
    isActive
      ? "bg-forensic-cyan/10 text-forensic-cyan"
      : "text-forensic-muted hover:text-forensic-text hover:bg-white/5"
  }`;

export default function Header() {
  return (
    <header className="sticky top-0 z-20 border-b border-forensic-border/80 bg-forensic-bg/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-2.5">
          <div className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-forensic-cyan/40 bg-forensic-panel shadow-glow">
            <span className="h-3 w-3 rounded-full bg-forensic-cyan animate-pulseGlow" />
          </div>
          <div>
            <p className="text-base font-bold tracking-tight text-forensic-text">
              Pixel<span className="text-forensic-cyan">Truth</span>
            </p>
            <p className="hidden text-[11px] uppercase tracking-wider text-forensic-muted sm:block">
              Forensic Image Analysis
            </p>
          </div>
        </div>

        <nav className="flex items-center gap-1">
          <NavLink to="/" className={navLinkClass} end>
            Analyzer
          </NavLink>
          <NavLink to="/about" className={navLinkClass}>
            About
          </NavLink>
          <NavLink to="/video" className={navLinkClass}>Video</NavLink>
          <NavLink to="/model-info" className={navLinkClass}>Model Info</NavLink>
        </nav>
      </div>
    </header>
  );
}
