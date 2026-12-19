import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { User } from "../api/types";
import { useAuth } from "../auth";
import { Logo } from "../brand/Logo";
import { Chevron, Gauge, Inbox, Mic, Search } from "../components/icons";
import { LangSwitch } from "../components/LangSwitch";
import { Reveal } from "../components/motion";
import { ErrorNote, Loading } from "../components/ui";
import { useI18n, type Key } from "../i18n";

/** One card per job. Each signs in as the demo person who does that job. */
const ROLES: { id: string; title: Key; help: Key; icon: ReactNode }[] = [
  { id: "ramesh", title: "asExpert", help: "asExpertHelp", icon: <Mic /> },
  { id: "sagar", title: "asJunior", help: "asJuniorHelp", icon: <Search /> },
  { id: "anil", title: "asSupervisor", help: "asSupervisorHelp", icon: <Inbox /> },
  { id: "owner", title: "asManager", help: "asManagerHelp", icon: <Gauge /> },
];

export function Login() {
  const { signIn } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const users = useQuery({ queryKey: ["users"], queryFn: () => api<User[]>("/users") });

  return (
    <main className="signin">
      <header className="signin-top">
        <Logo />
        <LangSwitch />
      </header>
      <div className="signin-head">
        <h1>{t("signInTitle")}</h1>
        <p>{t("appTagline")}</p>
      </div>
      {users.isPending && <Loading />}
      {users.error && <ErrorNote error={users.error} retry={() => users.refetch()} />}
      <ul className="rolegrid">
        {ROLES.map((role, i) => {
          const user = users.data?.find((u) => u.id === role.id);
          return (
            user && (
              <Reveal key={role.id} index={i}>
                <button
                  type="button"
                  className="rolecard"
                  onClick={() => {
                    signIn(user);
                    navigate("/");
                  }}
                >
                  <span className="roleicon">{role.icon}</span>
                  <span className="roletext">
                    <b>{t(role.title)}</b>
                    <span>{t(role.help)}</span>
                  </span>
                  <Chevron className="chevron" />
                </button>
              </Reveal>
            )
          );
        })}
      </ul>
      <p className="signin-note">{t("demoNote")}</p>
    </main>
  );
}
