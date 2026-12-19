import type { ReactNode } from "react";
import type { Card, CardType, RiskLevel } from "../api/types";
import { useI18n } from "../i18n";
import { Layers, Sliders, Wrench } from "./icons";

export function StatusBadge({ status }: { status: Card["status"] }) {
  const { t } = useI18n();
  return status === "verified" ? (
    <span className="badge badge-ok">{t("verified")}</span>
  ) : (
    <span className="badge badge-draft">{t("notChecked")}</span>
  );
}

export function RiskBadge({ level }: { level: RiskLevel }) {
  const { t } = useI18n();
  const map = {
    red: ["badge-danger", t("riskRed")],
    amber: ["badge-warn", t("riskAmber")],
    green: ["badge-ok", t("riskGreen")],
    gap: ["badge-draft", t("riskGap")],
  } as const;
  const [cls, label] = map[level];
  return <span className={`badge ${cls}`}>{label}</span>;
}

export function TypeIcon({ type }: { type: CardType }) {
  const Icon = type === "fix" ? Wrench : type === "setup" ? Layers : Sliders;
  return <Icon />;
}

export function Loading() {
  return (
    <div role="status" aria-label="Loading" className="stack" style={{ gap: 12 }}>
      <div className="skeleton" />
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}

export function ErrorNote({ error, retry }: { error: Error; retry?: () => void }) {
  const { t } = useI18n();
  return (
    <div className="notice notice-danger" role="alert">
      <div className="grow">{error.message}</div>
      {retry && (
        <button className="btn" onClick={retry} type="button" style={{ minHeight: 40 }}>
          {t("tryAgain")}
        </button>
      )}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}

/** Progress ring, e.g. checklist items covered. */
export function Ring({ done, total, dark = false }: { done: number; total: number; dark?: boolean }) {
  const r = 22;
  const c = 2 * Math.PI * r;
  const pct = total ? done / total : 0;
  return (
    <div className={`ring ${dark ? "ring-dark" : ""}`} aria-label={`${done} of ${total}`}>
      <svg width="54" height="54" viewBox="0 0 54 54">
        <circle cx="27" cy="27" r={r} fill="none" stroke={dark ? "rgba(255,255,255,.18)" : "#e5e0d4"} strokeWidth="6" />
        <circle
          cx="27"
          cy="27"
          r={r}
          fill="none"
          stroke="#e8590c"
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - pct)}
          style={{ transition: "stroke-dashoffset .6s cubic-bezier(.22,1,.36,1)" }}
        />
      </svg>
      <b>
        {done}/{total}
      </b>
    </div>
  );
}

export const initials = (name: string) =>
  name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

/** "Ramesh Patil" -> "Ramesh"; keeps a title together: "Mr. Deshmukh" stays whole. */
export const shortName = (name: string) => {
  const parts = name.split(" ");
  return parts[0].endsWith(".") ? parts.slice(0, 2).join(" ") : parts[0];
};
