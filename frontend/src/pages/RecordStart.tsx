import { useMutation, useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, post } from "../api/client";
import type { CardType, Machine, Session } from "../api/types";
import { ArrowLeft, Check, Chevron, Mic, Scan } from "../components/icons";
import { Page, Reveal } from "../components/motion";
import { ErrorNote, Loading, TypeIcon } from "../components/ui";
import { useI18n, type Key } from "../i18n";

const TYPES: { type: CardType; title: Key; help: Key; example: Key }[] = [
  { type: "fix", title: "type_fix", help: "typeFixHelp", example: "typeExampleFix" },
  { type: "setup", title: "type_setup", help: "typeSetupHelp", example: "typeExampleSetup" },
  { type: "tuning", title: "type_tuning", help: "typeTuningHelp", example: "typeExampleTuning" },
];
const STEPS: Key[] = ["stepOne", "stepTwo", "stepThree", "stepFour"];

/** Step 1 and 2 of recording: which machine, and what kind of knowledge. */
export function RecordStart() {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const machineId = params.get("machine");
  const [type, setType] = useState<CardType>("fix");

  const machines = useQuery({ queryKey: ["machines"], queryFn: () => api<Machine[]>("/machines") });
  const machine = machines.data?.find((m) => m.id === machineId);
  const create = useMutation({
    mutationFn: () => post<Session>("/sessions", { machine_id: machineId, card_type: type, language: lang === "en" ? "en-IN" : "hi-IN" }),
    onSuccess: (s) => navigate(`/record/${s.id}`, { replace: true }),
  });

  return (
    <Page>
      <div className="stack" style={{ gap: 14 }}>
        <Link to="/" className="row-flex muted small" style={{ gap: 6, fontWeight: 700 }}>
          <ArrowLeft width={18} height={18} /> {t("back")}
        </Link>
        <ol className="stepper2" aria-label="progress">
          {STEPS.map((k, i) => {
            const at = machine ? 1 : 0;
            return (
              <li key={k} className={i < at ? "done" : i === at ? "now" : ""}>
                <span>{i < at ? <Check /> : i + 1}</span>
                {t(k)}
              </li>
            );
          })}
        </ol>
      </div>

      <AnimatePresence mode="wait" initial={false}>
        {!machine ? (
          <motion.section
            key="machine"
            className="stack"
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.22 }}
          >
            <h1>{t("chooseMachine")}</h1>
            <Link to="/scan?then=record" className="btn btn-navy btn-block">
              <Scan /> {t("scanInstead")}
            </Link>
            {machines.isPending && <Loading />}
            {machines.error && <ErrorNote error={machines.error} retry={() => machines.refetch()} />}
            <ul className="list">
              {machines.data?.map((m, i) => (
                <Reveal key={m.id} index={i}>
                  <button className="item" type="button" onClick={() => setParams({ machine: m.id })}>
                    <span className="plate">{m.id}</span>
                    <span className="item-main">
                      <span className="item-title">{m.name}</span>
                      <span className="item-sub">{m.location}</span>
                    </span>
                    <Chevron className="chevron" />
                  </button>
                </Reveal>
              ))}
            </ul>
          </motion.section>
        ) : (
          <motion.section
            key="type"
            className="stack"
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.22 }}
          >
            <div className="row-flex">
              <span className="plate">{machine.id}</span>
              <span className="muted small grow">{machine.name}</span>
              <button className="btn btn-ghost" style={{ minHeight: 36, padding: "0 8px" }} type="button" onClick={() => setParams({})}>
                {t("chooseMachine")}
              </button>
            </div>
            <h1>{t("chooseType")}</h1>
            <div className="stack" style={{ gap: 12 }}>
              {TYPES.map((x) => {
                const on = type === x.type;
                return (
                  <motion.button
                    key={x.type}
                    type="button"
                    className={`typetile t-${x.type} ${on ? "on" : ""}`}
                    aria-pressed={on}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => {
                      navigator.vibrate?.(10);
                      setType(x.type);
                    }}
                  >
                    <span className="typetile-art">
                      <TypeIcon type={x.type} />
                    </span>
                    <span className="typetile-text">
                      <b>{t(x.title)}</b>
                      <span>{t(x.help)}</span>
                      <em>{t(x.example)}</em>
                    </span>
                    <span className="typetile-check">
                      <AnimatePresence>
                        {on && (
                          <motion.span initial={{ scale: 0 }} animate={{ scale: 1 }} exit={{ scale: 0 }} transition={{ type: "spring", stiffness: 500, damping: 25 }}>
                            <Check />
                          </motion.span>
                        )}
                      </AnimatePresence>
                    </span>
                  </motion.button>
                );
              })}
            </div>
            {create.error && <ErrorNote error={create.error} />}
            <button
              className="btn btn-primary btn-block"
              type="button"
              disabled={create.isPending}
              onClick={() => create.mutate()}
              style={{ minHeight: 60 }}
            >
              <Mic /> {t("continue")}
            </button>
          </motion.section>
        )}
      </AnimatePresence>
    </Page>
  );
}
