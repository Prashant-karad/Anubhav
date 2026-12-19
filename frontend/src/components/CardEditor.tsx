import { useState } from "react";
import type { CardBody } from "../api/types";
import { useI18n } from "../i18n";
import { Check, Plus, Trash } from "./icons";

/** Lets the expert or a supervisor fix a draft before it is checked. */
export function CardEditor({
  initial,
  saving,
  onSave,
  onCancel,
}: {
  initial: CardBody;
  saving: boolean;
  onSave: (body: CardBody) => void;
  onCancel: () => void;
}) {
  const { t } = useI18n();
  const [b, setB] = useState<CardBody>(structuredClone(initial));
  const set = <K extends keyof CardBody>(k: K, v: CardBody[K]) => setB((p) => ({ ...p, [k]: v }));

  const setStep = (i: number, patch: Partial<CardBody["steps"][number]>) =>
    set("steps", b.steps.map((x, j) => (j === i ? { ...x, ...patch } : x)));
  const list = (key: "symptoms" | "ppe" | "tools" | "checks", label: string) => (
    <div className="flabel">
      {label}
      {b[key].map((line, i) => (
        <div className="row-flex" key={i}>
          <input className="input" aria-label={label} value={line} onChange={(e) => set(key, b[key].map((x, j) => (j === i ? e.target.value : x)))} />
          <button type="button" className="icon-btn" aria-label={t("removeLine")} onClick={() => set(key, b[key].filter((_, j) => j !== i))}>
            <Trash />
          </button>
        </div>
      ))}
      <button type="button" className="chip-btn" onClick={() => set(key, [...b[key], ""])}>
        <Plus /> {t("addLine")}
      </button>
    </div>
  );
  const clean = (lines: string[]) => lines.map((s) => s.trim()).filter(Boolean);

  return (
    <section className="editor surface">
      <h2>{t("editing")}</h2>
      <label className="flabel">
        {t("titleLabel")}
        <input className="input" value={b.title} onChange={(e) => set("title", e.target.value)} />
      </label>
      <label className="flabel">
        English
        <input className="input" value={b.title_en} onChange={(e) => set("title_en", e.target.value)} />
      </label>

      {list("symptoms", t("symptomsLabel"))}
      {list("ppe", t("ppeLabel"))}
      {list("tools", t("toolsLabel"))}
      <label className="flabel">
        {t("totalTime")} ({t("minShort")})
        <input className="input" type="number" min={0} value={b.time_minutes ?? ""} onChange={(e) => set("time_minutes", e.target.value ? Math.max(0, Math.round(Number(e.target.value))) : null)} />
      </label>

      <label className="flabel">
        {t("skillLabel")}
        <select className="input" value={b.skill.toLowerCase()} onChange={(e) => set("skill", e.target.value)}>
          <option value="">–</option>
          {(["beginner", "experienced", "expert"] as const).map((k) => (
            <option key={k} value={k}>
              {t(`skill_${k}`)}
            </option>
          ))}
        </select>
      </label>

      <div className="flabel">
        {t("partsLabel")}
        {b.parts.map((p, i) => {
          const setPart = (patch: Partial<typeof p>) => set("parts", b.parts.map((x, j) => (j === i ? { ...x, ...patch } : x)));
          return (
            <div className="row-flex part-row" key={i}>
              <input className="input" aria-label={t("partsLabel")} value={p.name} onChange={(e) => setPart({ name: e.target.value })} />
              <input className="input" aria-label={t("partNo")} placeholder={t("partNo")} value={p.part_number} onChange={(e) => setPart({ part_number: e.target.value })} />
              <input className="input part-qty" aria-label={t("qtyLabel")} value={p.qty} onChange={(e) => setPart({ qty: e.target.value })} />
              <button type="button" className="icon-btn" aria-label={t("removeLine")} onClick={() => set("parts", b.parts.filter((_, j) => j !== i))}>
                <Trash />
              </button>
            </div>
          );
        })}
        <button type="button" className="chip-btn" onClick={() => set("parts", [...b.parts, { name: "", part_number: "", qty: "1" }])}>
          <Plus /> {t("addLine")}
        </button>
      </div>

      <div className="flabel">
        {t("safetyLabel")}
        {b.safety.map((line, i) => (
          <div className="row-flex" key={i}>
            <input className="input" value={line} onChange={(e) => set("safety", b.safety.map((x, j) => (j === i ? e.target.value : x)))} />
            <button type="button" className="icon-btn" aria-label={t("deleteStep")} onClick={() => set("safety", b.safety.filter((_, j) => j !== i))}>
              <Trash />
            </button>
          </div>
        ))}
        <button type="button" className="chip-btn" onClick={() => set("safety", [...b.safety, ""])}>
          <Plus /> {t("addLine")}
        </button>
      </div>

      <div className="flabel">
        {t("stepsLabel")}
        {b.steps.map((s, i) => (
          <div className="editor-step" key={i}>
            <span className="step-num">{i + 1}</span>
            <div className="stack" style={{ gap: 6, flex: 1 }}>
              <textarea className="input" rows={2} value={s.text} onChange={(e) => set("steps", b.steps.map((x, j) => (j === i ? { ...x, text: e.target.value } : x)))} />
              <input className="input" value={s.text_en} placeholder="English" onChange={(e) => setStep(i, { text_en: e.target.value })} />
              <input className="input" value={s.warning} placeholder={t("warningLabel")} onChange={(e) => setStep(i, { warning: e.target.value })} />
              <div className="row-flex">
                <input className="input" value={s.tool} placeholder={t("toolFor")} onChange={(e) => setStep(i, { tool: e.target.value })} />
                <input className="input part-qty" type="number" min={0} value={s.minutes ?? ""} placeholder={t("minShort")} aria-label={t("timeLabel")} onChange={(e) => setStep(i, { minutes: e.target.value ? Math.max(0, Math.round(Number(e.target.value))) : null })} />
              </div>
            </div>
            <button type="button" className="icon-btn" aria-label={t("deleteStep")} disabled={b.steps.length === 1} onClick={() => set("steps", b.steps.filter((_, j) => j !== i))}>
              <Trash />
            </button>
          </div>
        ))}
      </div>

      {list("checks", t("howToCheck"))}
      <label className="flabel">
        {t("ifNotFixed")}
        <textarea className="input" rows={3} value={b.if_not_fixed} onChange={(e) => set("if_not_fixed", e.target.value)} />
      </label>

      <div className="btn-row">
        <button className="btn" type="button" onClick={onCancel}>
          {t("cancel")}
        </button>
        <button
          className="btn btn-navy"
          type="button"
          disabled={saving || !b.title.trim() || b.steps.some((s) => !s.text.trim())}
          onClick={() => onSave({ ...b, safety: clean(b.safety), symptoms: clean(b.symptoms), ppe: clean(b.ppe), tools: clean(b.tools), checks: clean(b.checks), parts: b.parts.filter((p) => p.name.trim()) })}
        >
          <Check /> {t("save")}
        </button>
      </div>
    </section>
  );
}
