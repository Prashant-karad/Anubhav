import { motion } from "motion/react";
import { Logo } from "../brand/Logo";
import type { Session } from "../api/types";
import { useI18n, type Key } from "../i18n";
import { Check, Volume } from "./icons";

/** The follow-up question as a conversation: what is understood, what is still open, and the ask. */
export function Interviewer({ session, speaking, onHear }: { session: Session; speaking: boolean; onHear: () => void }) {
  const { t } = useI18n();
  const words = (session.question ?? "").split(" ");
  const asking = session.asking_about;

  return (
    <div className="talk">
      <ul className="trail" aria-label={t("coverageDone")}>
        {session.checklist.map((c) => (
          <li key={c.key} className={c.done ? "done" : c.key === asking ? "now" : ""}>
            {c.done && <Check />}
            {t(`ask_${c.key}` as Key)}
          </li>
        ))}
      </ul>

      {(session.problem || session.fix) && (
        <dl className="understood">
          {(["problem", "fix"] as const).map((k) => (
            <motion.div key={`${k}-${session[k]}`} className={session[k] ? "" : "empty"} initial={{ opacity: 0, x: -14 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: k === "fix" ? 0.12 : 0 }}>
              <dt>{t(k === "fix" ? "fixLabel" : "problem")}</dt>
              <dd>{session[k] || t("notYet")}</dd>
            </motion.div>
          ))}
        </dl>
      )}

      <div className="ask-row">
        <span className={`who ${speaking ? "talking" : ""}`}>
          <Logo compact />
        </span>
        <motion.div className="bubble" initial={{ opacity: 0, scale: 0.92 }} animate={{ opacity: 1, scale: 1 }} transition={{ type: "spring", stiffness: 260, damping: 20 }}>
          {asking && <small>{t(`ask_${asking}` as Key)}</small>}
          <h1 aria-label={session.question ?? ""}>
            {words.map((w, i) => (
              <motion.span key={i} aria-hidden="true" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 + i * 0.07 }}>
                {w}{" "}
              </motion.span>
            ))}
          </h1>
          <button type="button" className="hear" onClick={onHear}>
            {speaking ? (
              <span className="eq" aria-hidden="true">
                <i /><i /><i /><i />
              </span>
            ) : (
              <Volume />
            )}
            {speaking ? t("playing") : t("hearAgain")}
          </button>
        </motion.div>
      </div>
      <span className="studio-hint">{t("followUpHint")}</span>
    </div>
  );
}
