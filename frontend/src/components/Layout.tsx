import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "Invoice Queue", end: true },
  { to: "/approval-routing", label: "Approval Routing", end: false },
  { to: "/query-log", label: "Supplier Query Log", end: false },
  { to: "/payment-run", label: "Payment Run Builder", end: false },
  { to: "/reconciliation", label: "Creditor Reconciliation", end: false },
  { to: "/dashboard", label: "Dashboard", end: false },
  { to: "/invoices/new", label: "New Invoice", end: false },
];

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="sidebar-brand-mark">AP</div>
          <div>
            <div className="sidebar-brand-text">Invoice Triage</div>
            <div className="sidebar-brand-sub">AP Invoice Web App</div>
          </div>
        </div>
        <nav className="sidebar-nav">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => (isActive ? "active" : "")}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="main-content">{children}</main>
    </div>
  );
}
