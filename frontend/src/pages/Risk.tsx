import { useQuery } from "@tanstack/react-query";
import { motion } from "motion/react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { Risk, RiskLevel } from "../api/types";
import { CountUp } from "../components/CountUp";
import { Page } from "../components/motion";
import { ErrorNote, Loading, RiskBadge, initials } from "../components/ui";
import { useI18n } from "../i18n";

const ORDER: Record<RiskLevel, number> = { red: 0, amber: 1, gap: 2, green: 3 };
const daysUntil = (iso: string | null) => (iso ? Math.max(0, Math.ceil((new Date(iso).getTime() - Date.now()) / 86_400_000)) : null);

export function RiskPage() {
  const { t } = useI18n();
  const q = useQuery({ queryKey: ["risk"], queryFn: () => api<Risk[]>("/risk") });
  const count = (...levels: string[]) => q.data?.filter((r) => levels.includes(r.level)).length ?? 0;
  const rows = q.data ? [...q.data].sort((a, b) => ORDER[a.level] - ORDER[b.level]) : [];

  return (
    <Page>
      <h1>{t("risk")}</h1>
      {q.isPending && <Loading />}
      {q.error && <ErrorNote error={q.error} retry={() => q.refetch()} />}
      {q.data && (
        <>
          <div className="statstrip">
            <div className={count("red") ? "hot" : ""}>
              <CountUp to={count("red")} />
              <span>{t("atRisk")}</span>
            </div>
            <div className="good">
              <CountUp to={count("green")} />
              <span>{t("covered")}</span>
            </div>
            <div>
              <CountUp to={count("gap")} />
              <span>{t("notRecorded")}</span>
            </div>
          </div>
          <div className="heat">
            {rows.map((r, i) => {
              const days = daysUntil(r.earliest_leaving);
              return (
                <motion.div key={r.machine_id} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05, duration: 0.3 }}>
                  <Link to={`/m/${r.machine_id}`} className={`heatcard h-${r.level}`}>
                    <div className="heat-top">
                      <span className="plate">{r.machine_id}</span>
                      <RiskBadge level={r.level} />
                    </div>
                    <b>{r.machine_name}</b>
                    <div className="heat-people">
                      {r.experts.length === 0 ? (
                        <span className="muted small">{t("noneYet")}</span>
                      ) : (
                        r.experts.map((e) => (
                          <span key={e} className="person">
                            <span className="avatar avatar-sm person-av">{initials(e)}</span>
                            {e}
                          </span>
                        ))
                      )}
                    </div>
                    <div className="heat-foot">
                      <span className="dots" aria-label={`${r.card_count} ${t("cards")}`}>
                        {Array.from({ length: Math.max(4, r.card_count) }, (_, k) => (
                          <i key={k} className={k < r.card_count ? "on" : ""} />
                        ))}
                      </span>
                      {days !== null ? (
                        <span className="countdown">
                          <b>{days}</b> {t("daysLeft")}
                        </span>
                      ) : (
                        <span className="xs muted">{t("noExpertRisk")}</span>
                      )}
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        </>
      )}
    </Page>
  );
}
