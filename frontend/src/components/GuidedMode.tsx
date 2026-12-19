import { AnimatePresence, motion } from "motion/react";
import { useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { fileUrl } from "../api/client";
import { speech } from "../api/voice";
import type { Card, CardPhoto, Media } from "../api/types";
import { useClips } from "../hooks/useClips";
import { useGuideVoice } from "../hooks/useGuideVoice";
import { useI18n } from "../i18n";
import { ArrowLeft, Check, Chevron, Clock, Cross, Mute, Pause, Play, Volume, Warning, Wrench } from "./icons";

/**
 * Full-screen, one-step-at-a-time mode for use at the machine: big text, big buttons.
 * Screen 0 is the safety gate (every item must be ticked), then one screen per step, then a
 * closing screen where the worker says whether it worked.
 */
export function GuidedMode({
  card,
  media,
  onClose,
  onFeedback,
  onOpenPhoto,
}: {
  card: Card;
  media: Media | undefined;
  onClose: () => void;
  onFeedback: (worked: boolean) => void;
  onOpenPhoto: (photos: CardPhoto[], index: number) => void;
}) {
  const { t } = useI18n();
  const b = card.body;
  const hasSafety = b.safety.length > 0;
  const total = b.steps.length;
  const [screen, setScreen] = useState(hasSafety ? 0 : 1); // 0 safety, 1..total steps, total+1 done
  const [dir, setDir] = useState(1);
  const [ticked, setTicked] = useState<number[]>([]);
  const clips = useClips(media);
  const allTicked = ticked.length === b.safety.length;
  const [answered, setAnswered] = useState(false);

  const go = (to: number) => {
    navigator.vibrate?.(8);
    clips.stop();
    setDir(to > screen ? 1 : -1);
    setScreen(to);
  };
  const stepPhotos = useMemo(
    () => (n: number) => media?.photos.filter((p) => p.step === n) ?? [],
    [media],
  );
  const progress = ((screen - (hasSafety ? 0 : 1)) / (total + (hasSafety ? 1 : 0))) * 100;
  const step = screen >= 1 && screen <= total ? b.steps[screen - 1] : null;
  const part = screen === 0 ? "safety" : step ? "step" : "done";
  const number = step ? screen : 0;
  const voice = useGuideVoice(`${card.id}-${part}-${number}`, () => speech(card.id, part, number), step ? step.text : b.safety.join("। "));

  return createPortal(
    <motion.div className="guided" initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 30 }} transition={{ duration: 0.25 }}>
      <header className="guided-top">
        <button type="button" className="icon-btn" aria-label={t("exitGuided")} onClick={() => { clips.stop(); onClose(); }}>
          <Cross />
        </button>
        <div className="guided-title">
          <b>{b.title}</b>
          <span>{screen === 0 ? t("safetyFirst") : screen <= total ? `${t("stepWord")} ${screen} ${t("ofWord")} ${total}` : t("allStepsDone")}</span>
        </div>
        <button type="button" className={`icon-btn voice-btn ${voice.speaking ? "talking" : ""}`} aria-pressed={voice.on} aria-label={voice.on ? t("voiceOff") : t("voiceOn")} onClick={voice.toggle}>
          {voice.on ? <Volume /> : <Mute />}
        </button>
      </header>
      <div className="guided-bar" aria-hidden="true">
        <motion.i animate={{ width: `${Math.min(100, progress)}%` }} transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }} />
      </div>
      {card.status === "draft" && <div className="guided-draft">{t("draftWarning")}</div>}

      <button type="button" className="guide-say" onClick={() => { clips.stop(); void voice.repeat(); }}>
        <Volume /> {voice.speaking ? t("playing") : t("hearAgain")}
      </button>

      <div className="guided-body">
        <AnimatePresence mode="wait" custom={dir} initial={false}>
          <motion.section
            key={screen}
            className="guided-card"
            custom={dir}
            variants={{
              enter: (d: number) => ({ opacity: 0, x: d * 60 }),
              center: { opacity: 1, x: 0 },
              exit: (d: number) => ({ opacity: 0, x: d * -60 }),
            }}
            initial="enter"
            animate="center"
            exit="exit"
            transition={{ duration: 0.22 }}
            drag="x"
            dragDirectionLock
            dragSnapToOrigin
            dragElastic={0.25}
            onDragEnd={(_, info) => {
              if (info.offset.x < -90 && screen <= total && !(screen === 0 && !allTicked)) go(screen + 1);
              else if (info.offset.x > 90 && screen > (hasSafety ? 0 : 1)) go(screen - 1);
            }}
          >
            {screen === 0 && (
              <>
                <h2 className="guided-h">
                  <Warning /> {t("safetyFirst")}
                </h2>
                <p className="muted">{t("safetyGate")}</p>
                <ul className="gcheck-list">
                  {b.safety.map((line, i) => {
                    const on = ticked.includes(i);
                    return (
                      <li key={line}>
                        <button type="button" className={`gcheck ${on ? "on" : ""}`} aria-pressed={on}
                          onClick={() => setTicked((p) => (on ? p.filter((x) => x !== i) : [...p, i]))}>
                          <span className="gbox">{on && <Check />}</span>
                          <span>{line}</span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </>
            )}

            {step && (
              <>
                <span className="guided-num">{screen}</span>
                <h2 className="guided-step">{step.text}</h2>
                <p className="en">{step.text_en}</p>
                {(step.tool || step.minutes) && (
                  <div className="gchips">
                    {step.tool && <span className="mchip mchip-tool"><Wrench /> {step.tool}</span>}
                    {step.minutes ? <span className="mchip"><Clock /> {step.minutes} {t("minShort")}</span> : null}
                  </div>
                )}
                {step.warning && (
                  <div className="gwarn">
                    <Warning /> <span><b>{t("warningLabel")}</b>{step.warning}</span>
                  </div>
                )}
                {step.key_point && (
                  <div className="gnote gnote-key">
                    <b>{t("keyPoint")}</b>
                    {step.key_point}
                  </div>
                )}
                {step.reason && (
                  <div className="gnote">
                    <b>{t("why")}</b>
                    {step.reason}
                  </div>
                )}
                {(() => {
                  const url = clips.clipFor(step.quote);
                  if (!url) return null;
                  const on = clips.playing === url;
                  return (
                    <button type="button" className="chip-btn" aria-pressed={on} onClick={() => { voice.stop(); clips.toggle(url); }}>
                      {on ? <Pause /> : <Play />} {on ? t("playing") : t("listen")}
                    </button>
                  );
                })()}
                {stepPhotos(screen - 1).length > 0 && (
                  <div className="photos">
                    {stepPhotos(screen - 1).map((p, i, arr) => (
                      <button key={p.key} type="button" className="photo-tile" onClick={() => onOpenPhoto(arr, i)}>
                        <img src={fileUrl(p.url)} alt="" />
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}

            {screen === total + 1 && (
              <div className="guided-done">
                <div className="success-mark">
                  <Check />
                </div>
                <h2>{t("allStepsDone")}</h2>
                {card.status === "verified" ? (
                  answered ? (
                    <p className="muted">{t("thanks")}</p>
                  ) : (
                    <>
                      <p className="muted">{t("howDidItGo")}</p>
                      <div className="btn-row" style={{ width: "100%" }}>
                        <button className="btn btn-ok" type="button" onClick={() => { setAnswered(true); onFeedback(true); }}>
                          <Check /> {t("worked")}
                        </button>
                        <button className="btn" type="button" onClick={() => { setAnswered(true); onFeedback(false); }}>
                          <Cross /> {t("didntWork")}
                        </button>
                      </div>
                    </>
                  )
                ) : null}
              </div>
            )}
          </motion.section>
        </AnimatePresence>
      </div>

      <footer className="guided-nav">
        <button className="btn" type="button" disabled={screen <= (hasSafety ? 0 : 1)} onClick={() => go(screen - 1)}>
          <ArrowLeft /> {t("prev")}
        </button>
        {screen <= total ? (
          <button className="btn btn-primary" type="button" disabled={screen === 0 && !allTicked} onClick={() => go(screen + 1)}>
            {screen === 0 ? t("safetyDone") : t("next")} <Chevron />
          </button>
        ) : (
          <button className="btn btn-navy" type="button" onClick={onClose}>
            {t("close")}
          </button>
        )}
      </footer>
    </motion.div>,
    document.body,
  );
}
