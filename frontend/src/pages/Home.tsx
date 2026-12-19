import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { Card, Machine, Risk } from "../api/types";
import { useAuth } from "../auth";
import { Chevron, Mic, Scan, Search, Warning } from "../components/icons";
import { CountUp } from "../components/CountUp";
import { Page, Reveal } from "../components/motion";
import { shortName } from "../components/ui";
import { useI18n } from "../i18n";

export function Home() {
  const { user } = useAuth();
  const { t, lang } = useI18n();
  const machines = useQuery({ queryKey: ["machines"], queryFn: () => api<Machine[]>("/machines") });
  const isSupervisor = user?.role === "supervisor";
  const canSeeRisk = user?.role !== "technician";
  const drafts = useQuery({ queryKey: ["cards", "draft"], queryFn: () => api<Card[]>("/cards?status=draft"), enabled: isSupervisor });
  const risk = useQuery({ queryKey: ["risk"], queryFn: () => api<Risk[]>("/risk"), enabled: canSeeRisk });

  const redCount = risk.data?.filter((r) => r.level === "red").length ?? 0;
  const pending = drafts.data?.length ?? 0;
  const all = machines.data ?? [];
  const totalCards = all.reduce((n, m) => n + m.card_count, 0);
  const covered = all.filter((m) => m.card_count > 0).length;
  const today = new Date().toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN", { weekday: "long", day: "numeric", month: "long" });

  return (
    <Page>
      <section className="greet">
        <p>{today}</p>
        <h1>
          {t("hello")}, {user ? shortName(user.name) : ""}
        </h1>
      </section>

      <Link to="/record" className="capture">
        <span className="capture-text">
          <b>{t("recordFix")}</b>
          <span>{t("heroLine")}</span>
        </span>
        <span className="capture-orb" aria-hidden="true">
          <i />
          <i />
          <Mic />
        </span>
        <span className="capture-wave" aria-hidden="true">
          {Array.from({ length: 28 }, (_, i) => (
            <i key={i} style={{ animationDelay: `${(i % 7) * 0.15}s` }} />
          ))}
        </span>
      </Link>

      <div className="statstrip">
        <div>
          <CountUp to={totalCards} />
          <span>{t("knowledgeSaved")}</span>
        </div>
        <div>
          <CountUp to={covered} />
          <span>
            / {all.length} {t("machinesCovered")}
          </span>
        </div>
        {isSupervisor ? (
          <div className={pending ? "hot" : ""}>
            <CountUp to={pending} />
            <span>{t("waitingReview")}</span>
          </div>
        ) : (
          <div className={redCount ? "hot" : ""}>
            <CountUp to={canSeeRisk ? redCount : 0} />
            <span>{t("atRisk")}</span>
          </div>
        )}
      </div>

      <div className="actions">
        <Link to="/scan" className="action">
          <span className="tile-icon">
            <Scan />
          </span>
          <b>{t("scanQr")}</b>
          <span>{t("scanQrHelp")}</span>
        </Link>
        <Link to="/search" className="action">
          <span className="tile-icon">
            <Search />
          </span>
          <b>{t("findFix")}</b>
          <span>{t("findFixHelp")}</span>
        </Link>
      </div>

      {(pending > 0 || redCount > 0) && (
        <div className="stack" style={{ gap: 10 }}>
          {pending > 0 && (
            <Link to="/review" className="alert alert-warn">
              <Warning />
              <span className="grow">
                <b>{pending}</b> {t("waitingReview")}
              </span>
              <Chevron className="chevron" />
            </Link>
          )}
          {redCount > 0 && (
            <Link to="/risk" className="alert alert-danger">
              <Warning />
              <span className="grow">
                <b>{redCount}</b> {t("riskAlert")}
              </span>
              <Chevron className="chevron" />
            </Link>
          )}
        </div>
      )}

      <section className="stack" style={{ gap: 12 }}>
        <div className="sectionhead">
          <h2>{t("recentMachines")}</h2>
          <Link to="/machines">{t("seeAll")}</Link>
        </div>
        <ul className="mgrid">
          {all.slice(0, 4).map((m, i) => (
            <Reveal key={m.id} index={i}>
              <Link to={`/m/${m.id}`} className="mtile">
                <span className="plate">{m.id}</span>
                <b>{m.name}</b>
                <span className="mtile-bar">
                  <i style={{ width: `${Math.min(100, m.card_count * 25)}%` }} />
                </span>
                <small>
                  {m.card_count} {t("cards")}
                </small>
              </Link>
            </Reveal>
          ))}
        </ul>
      </section>
    </Page>
  );
}
