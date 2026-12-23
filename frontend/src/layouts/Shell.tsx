import { useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Menu,
  X,
  LayoutDashboard,
  CalendarDays,
  Search,
  FileHeart,
  Wallet,
  Bell,
  ShieldCheck,
  MessageSquare,
  CalendarPlus,
  UserRound,
  LogOut,
  Stethoscope,
  BarChart3,
  FileText,
  Users,
  Sun,
  Moon,
  Monitor,
  PanelLeftClose,
  PanelLeftOpen,
  Globe,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/api/auth";
import type { Role } from "@/api/client";
type NavItem = [string, string, LucideIcon];
const patient: NavItem[] = [
  ["Overview", "/patient/dashboard", LayoutDashboard],
  ["Find a dentist", "/patient/find-dentist", Search],
  ["Appointments", "/patient/appointments", CalendarDays],
  ["Recurring visits", "/patient/recurring", CalendarPlus],
  ["Waiting list", "/patient/waitlists", CalendarDays],
  ["Visit history", "/patient/history", FileText],
  ["Medical records", "/patient/medical-records", FileHeart],
  ["Treatment plans", "/treatment-plans", Stethoscope],
  ["Payments", "/payments", Wallet],
  ["AI appointment assistant", "/ai/appointments", CalendarPlus],
  ["Clinic support", "/ai/chat", MessageSquare],
  ["My profile", "/patient/profile", UserRound],
];
const doctor: NavItem[] = [
  ["Overview", "/doctor/dashboard", LayoutDashboard],
  ["Schedule", "/doctor/schedule", CalendarDays],
  ["Visit history", "/doctor/history", FileText],
  ["Patient records", "/doctor/medical-records", FileHeart],
  ["Treatment plans", "/treatment-plans", Stethoscope],
  ["Payments", "/payments", Wallet],
  ["Profile", "/doctor/profile", UserRound],
];
const admin: NavItem[] = [
  ["Overview", "/administrator/dashboard", LayoutDashboard],
  ["Patients", "/administrator/patients", Users],
  ["Doctors", "/administrator/doctors", Stethoscope],
  ["Payments", "/payments", Wallet],
  ["Reports", "/administrator/reports", FileText],
  ["Export data", "/administrator/exports", FileText],
  ["AI insights", "/ai/insights", BarChart3],
  ["Audit history", "/administrator/audit", ShieldCheck],
];
export function Logo() {
  return (
    <Link className="brand" to="/">
      <span className="brand-icon">
        <Stethoscope size={22} />
      </span>
      <span>
        DentalCare<span className="brand-dot">.</span>
      </span>
    </Link>
  );
}
export function ThemeToggle() {
  const [theme, setTheme] = useState(
    localStorage.getItem("clinic-theme") || "system",
  );
  function change() {
    const next =
      theme === "light" ? "dark" : theme === "dark" ? "system" : "light";
    setTheme(next);
    localStorage.setItem("clinic-theme", next);
    document.documentElement.dataset.theme =
      next === "system"
        ? matchMedia("(prefers-color-scheme: dark)").matches
          ? "dark"
          : "light"
        : next;
  }
  return (
    <Button
      variant="ghost"
      size="icon"
      onClick={change}
      aria-label={"Theme: " + theme}
      title={"Theme: " + theme}
    >
      {theme === "light" ? (
        <Sun size={18} />
      ) : theme === "dark" ? (
        <Moon size={18} />
      ) : (
        <Monitor size={18} />
      )}
    </Button>
  );
}
export function PublicShell({ children }: { children: ReactNode }) {
  return (
    <>
      <header className="public-nav">
        <Logo />
        <nav>
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
          <Link to="/for-doctors">For dentists</Link>
          <ThemeToggle />
          <Button asChild>
            <Link to="/login">Sign in</Link>
          </Button>
        </nav>
      </header>
      <main>{children}</main>
      <footer className="public-footer">
        <Logo />
        <span>Dental clinic management</span>
        <nav>
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
        </nav>
      </footer>
    </>
  );
}
export function AppShell({ children }: { children: ReactNode }) {
  const auth = useAuth(),
    user = auth.session?.user,
    role = user?.role as Role,
    loc = useLocation(),
    navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false),
    [mobile, setMobile] = useState(false);
  const nav = role === "doctor" ? doctor : role === "admin" ? admin : patient;
  const links = [
    ...nav,
    ["Notifications", "/notifications", Bell],
    ["Search", "/search", Search],
    ...(role === "admin" ? [] : [["Security", "/security", ShieldCheck]]),
  ] as typeof patient;
  return (
    <div className={"app-shell " + (collapsed ? "sidebar-collapsed" : "")}>
      {mobile && (
        <button
          aria-label="Close navigation"
          className="mobile-overlay"
          onClick={() => setMobile(false)}
        />
      )}
      <aside className={"sidebar " + (mobile ? "mobile-open" : "")}>
        <div className="sidebar-brand">
          <Logo />
          <Button
            variant="ghost"
            size="icon"
            className="desktop-collapse"
            onClick={() => setCollapsed(!collapsed)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? (
              <PanelLeftOpen size={17} />
            ) : (
              <PanelLeftClose size={17} />
            )}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="mobile-close"
            onClick={() => setMobile(false)}
            aria-label="Close menu"
          >
            <X size={18} />
          </Button>
        </div>
        <div className="sidebar-label">
          {role === "admin"
            ? "Administration"
            : role === "doctor"
              ? "Doctor portal"
              : "Patient portal"}
        </div>
        <nav className="sidebar-links">
          {links.map(([label, to, Icon]) => (
            <Link
              key={String(to)}
              to={String(to)}
              onClick={() => setMobile(false)}
              className={loc.pathname === to ? "active" : ""}
            >
              <Icon size={18} />
              <span>{String(label)}</span>
            </Link>
          ))}
        </nav>
        {role === "admin" && (
          <a
            className="admin-link"
            href="/admin/"
            target="_blank"
            rel="noreferrer"
          >
            <Globe size={17} /> Django administration
          </a>
        )}
        <div className="sidebar-user">
          <span className="avatar">{user?.name?.slice(0, 1) || "D"}</span>
          <div>
            <strong>{user?.name}</strong>
            <small>{role}</small>
          </div>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Sign out"
            onClick={async () => {
              await auth.logout();
              navigate("/login");
            }}
          >
            <LogOut size={18} />
          </Button>
        </div>
      </aside>
      <div className="app-content">
        <header className="app-header">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              className="mobile-menu"
              onClick={() => setMobile(true)}
              aria-label="Open navigation"
            >
              <Menu size={22} />
            </Button>
            <span className="header-breadcrumb">
              DentalCare /{" "}
              {role === "admin"
                ? "Administration"
                : role === "doctor"
                  ? "Doctor workspace"
                  : "Patient workspace"}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Button variant="ghost" size="icon" asChild>
              <Link to="/notifications" aria-label="Notifications">
                <Bell size={20} />
              </Link>
            </Button>
            <span className="avatar small">{user?.name?.slice(0, 1)}</span>
          </div>
        </header>
        <main className="page-wrap" key={loc.pathname}>
          {children}
        </main>
      </div>
    </div>
  );
}
