import { useQuery } from "@tanstack/react-query";
import { LayoutGroup, motion } from "motion/react";
import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { api } from "../api/client";
import type { Card } from "../api/types";
import { useAuth } from "../auth";
import { Logo } from "../brand/Logo";
import { useI18n, type Key } from "../i18n";
import { Cog, Gauge, Home, Inbox, Mic, User } from "./icons";
import { LangSwitch } from "./LangSwitch";
import { initials } from "./ui";

interface Tab {
  to: string;
  label: Key;
  icon: ReactNode;
  end?: boolean;
  badge?: number;
}

/** The fourth tab depends on the job: supervisors review, the plant head watches risk. */
function tabsFor(role: string, pending: number): Tab[] {
  const fourth: Tab =
    role === "supervisor"
      ? { to: "/review", label: "review", icon: <Inbox />, badge: pending }
      : role === "head"
        ? { to: "/risk", label: "risk", icon: <Gauge /> }
        : { to: "/mine", label: "myCards", icon: <Inbox /> };
  return [
    { to: "/", label: "home", icon: <Home />, end: true },
    { to: "/machines", label: "machines", icon: <Cog /> },
    fourth,
    { to: "/me", label: "me", icon: <User /> },
  ];
}

export function Shell() {
  const { user } = useAuth();
  const { t } = useI18n();
  const location = useLocation();
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => {
    const up = () => setOnline(true);
    const down = () => setOnline(false);
    window.addEventListener("online", up);
    window.addEventListener("offline", down);
    return () => {
      window.removeEventListener("online", up);
      window.removeEventListener("offline", down);
    };
  }, []);
  const pending = useQuery({
    queryKey: ["cards", "draft"],
    queryFn: () => api<Card[]>("/cards?status=draft"),
    enabled: user?.role === "supervisor",
  });
  if (!user) return null;

  const tabs = tabsFor(user.role, pending.data?.length ?? 0);
  const recording = location.pathname.startsWith("/record");

  return (
    <div className="shell">
      <aside className="sidebar">
        <Logo onDark />
        <nav className="side-nav" aria-label="Main">
          {tabs.map((tab) => (
            <NavLink key={tab.to} to={tab.to} end={tab.end} className="side-link">
              {tab.icon}
              {t(tab.label)}
              {!!tab.badge && <span className="tab-badge">{tab.badge}</span>}
            </NavLink>
          ))}
          {user.role === "supervisor" && (
            <NavLink to="/risk" className="side-link">
              <Gauge />
              {t("risk")}
            </NavLink>
          )}
        </nav>
        <Link to="/record" className="btn btn-primary side-record">
          <Mic /> {t("record")}
        </Link>
      </aside>

      <div className="content">
        {!online && <div className="offline-bar" role="status">{t("offlineNote")}</div>}
        <header className="topbar">
          <Link to="/" className="logo-link">
            <Logo />
          </Link>
          <span className="grow" />
          <LangSwitch />
          <Link to="/me" aria-label={user.name} className="avatar">
            {initials(user.name)}
          </Link>
        </header>

        <Outlet />
      </div>

      {!recording && (
        <nav className="tabbar" aria-label="Main">
          <LayoutGroup>
            {tabs.slice(0, 2).map((tab) => (
              <TabLink key={tab.to} tab={tab} label={t(tab.label)} />
            ))}
            <Link to="/record" className="fab" aria-label={t("record")}>
              <Mic />
            </Link>
            {tabs.slice(2).map((tab) => (
              <TabLink key={tab.to} tab={tab} label={t(tab.label)} />
            ))}
          </LayoutGroup>
        </nav>
      )}
    </div>
  );
}

function TabLink({ tab, label }: { tab: Tab; label: string }) {
  const location = useLocation();
  const active = tab.end ? location.pathname === tab.to : location.pathname.startsWith(tab.to);
  return (
    <NavLink to={tab.to} end={tab.end} className="tab-item">
      {tab.icon}
      {label}
      {!!tab.badge && <span className="tab-badge">{tab.badge}</span>}
      {active && <motion.span layoutId="tabdot" className="tab-dot" />}
    </NavLink>
  );
}
