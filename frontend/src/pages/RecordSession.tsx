import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, fileUrl, post } from "../api/client";
import type { Session } from "../api/types";
import { uploadAudio, uploadPhoto } from "../api/upload";
import { questionSpeech } from "../api/voice";
import { Logo } from "../brand/Logo";
import { ArrowLeft, Camera, Check, Keyboard, Mic, Pause, Play, Sparkle } from "../components/icons";
import { Interviewer } from "../components/Interviewer";
import { MicOrb } from "../components/MicOrb";
import { Page } from "../components/motion";
import { ErrorNote, Ring } from "../components/ui";
import { Waveform } from "../components/Waveform";
import { useGuideVoice } from "../hooks/useGuideVoice";
import { useRecorder, type Recording } from "../hooks/useRecorder";
import { useI18n, type Key } from "../i18n";

const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const CUES = [1, 2, 3, 4] as const;

/** Plays the clip you just recorded, so you can check it before sending. */
function Preview({ rec, onRedo, onSend, busy }: { rec: Recording; onRedo: () => void; onSend: () => void; busy: boolean }) {
  const { t } = useI18n();
  const url = useMemo(() => URL.createObjectURL(rec.blob), [rec]);
  const audio = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  useEffect(() => () => URL.revokeObjectURL(url), [url]);
  return (
    <motion.div className="preview" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
      <p className="eyebrow">{t("previewTitle")}</p>
      <div className="preview-player">
        <button
          type="button"
          className="preview-play"
          aria-label={playing ? t("playing") : t("listen")}
          onClick={() => (playing ? audio.current?.pause() : void audio.current?.play())}
        >
          {playing ? <Pause /> : <Play />}
        </button>
        <div className="preview-track">
          <i style={{ width: `${progress * 100}%` }} />
        </div>
        <b>{clock(rec.seconds)}</b>
        <audio
          ref={audio}
          src={url}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => {
            setPlaying(false);
            setProgress(0);
          }}
          onTimeUpdate={(e) => setProgress(e.currentTarget.currentTime / (e.currentTarget.duration || rec.seconds || 1))}
        />
      </div>
      {rec.seconds < 3 && <p className="studio-warn">{t("tooShort")}</p>}
      <div className="btn-row">
        <button className="btn studio-btn" type="button" onClick={onRedo} disabled={busy}>
          <Mic /> {t("rerecord")}
        </button>
        <button className="btn btn-primary" type="button" onClick={onSend} disabled={busy}>
          <Check /> {t("sendIt")}
        </button>
      </div>
    </motion.div>
  );
}

/** The interview: tell the story, answer the AI's questions one at a time, then make the card. */
export function RecordSession() {
  const { sid = "" } = useParams();
  const { t } = useI18n();
  const qc = useQueryClient();
  const [typing, setTyping] = useState(false);
  const [text, setText] = useState("");
  const [pending, setPending] = useState<Recording | null>(null);

  const session = useQuery({
    queryKey: ["session", sid],
    queryFn: () => api<Session>(`/sessions/${sid}`),
    refetchInterval: (q) => (q.state.data?.status === "processing" ? 1500 : false),
  });
  const turnCount = session.data?.turns.length ?? 0;
  const maxSeconds = turnCount > 0 ? 60 : 120; // the first story may be longer than a follow-up answer
  const rec = useRecorder(maxSeconds);

  const answer = useMutation({
    mutationFn: async (input: { rec?: Recording; text?: string }) => {
      if (input.text) return post<Session>(`/sessions/${sid}/answer`, { text: input.text });
      const key = await uploadAudio(sid, input.rec!.blob, input.rec!.mime);
      return post<Session>(`/sessions/${sid}/answer`, { audio_key: key });
    },
    onSuccess: (s) => {
      qc.setQueryData(["session", sid], s);
      setText("");
      setPending(null);
    },
  });
  const finish = useMutation({
    mutationFn: () => post<{ card_id: string }>(`/sessions/${sid}/finish`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["session", sid] });
      qc.invalidateQueries({ queryKey: ["cards"] });
      qc.invalidateQueries({ queryKey: ["machines"] });
    },
  });
  const photoInput = useRef<HTMLInputElement>(null);
  const photo = useMutation({
    mutationFn: (file: File) => uploadPhoto(sid, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["session", sid] }),
  });
  const machineId = session.data?.machine_id;
  const cardType = session.data?.card_type;
  const question = session.data?.question ?? "";
  const voice = useGuideVoice(question ? `${sid}-${session.data?.turns.length}` : null, () => questionSpeech(sid), question);
  // never let the question play into the microphone
  const { stop: hush } = voice;
  useEffect(() => {
    if (rec.recording) hush();
  }, [rec.recording, hush]);
  const demo = useQuery({
    queryKey: ["demo", machineId, cardType],
    enabled: !!machineId,
    retry: false,
    queryFn: () =>
      api<{ clips: { name: string; text: string; url: string }[] }>(`/demo/samples/${machineId}?card_type=${cardType}`),
  });

  // stop automatically at the time limit and go to the preview
  useEffect(() => {
    if (rec.limitReached && rec.recording) void rec.stop().then((r) => r && setPending(r));
  }, [rec.limitReached, rec.recording, rec]);

  if (session.isPending)
    return (
      <div className="studio">
        <div className="working" role="status">
          <div className="spinner" />
        </div>
      </div>
    );
  if (session.error)
    return (
      <Page>
        <ErrorNote error={session.error} retry={() => session.refetch()} />
      </Page>
    );
  const s = session.data;

  // ----- finished -----
  if (s.status === "done" && s.card_id) {
    return (
      <Page>
        <motion.div className="working" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ type: "spring", stiffness: 260, damping: 20 }}>
          <div className="success-mark">
            <Check />
          </div>
          <h1>{t("cardReady")}</h1>
          <p className="muted">{t("cardReadyHelp")}</p>
        </motion.div>
        <div className="stack" style={{ gap: 10 }}>
          <Link to={`/c/${s.card_id}`} className="btn btn-primary btn-block">
            {t("viewCard")}
          </Link>
          <Link to={`/record?machine=${s.machine_id}`} className="btn btn-block">
            {t("recordAnother")}
          </Link>
        </div>
      </Page>
    );
  }

  const stopRecording = async () => {
    const done = await rec.stop();
    if (done) setPending(done);
  };
  const toggleRecord = () => (rec.recording ? void stopRecording() : void rec.start());

  const working = finish.isPending
    ? { title: t("makingCard"), help: t("makingCardHelp") }
    : answer.isPending
      ? { title: answer.variables?.text ? t("thinking") : t("uploading"), help: "" }
      : s.status === "processing"
        ? { title: t("transcribing"), help: "" }
        : null;

  const started = s.turns.length > 0;
  const lastIsQuestion = s.question !== null;
  const history = lastIsQuestion ? s.turns.slice(0, -1) : s.turns;
  const lastAnswer = [...history].reverse().find((x) => x.who === "expert");
  const questionNo = s.turns.filter((x) => x.who === "ai").length;
  const micBlocked = rec.error === "denied" || rec.error === "unsupported";
  const showTyping = typing || micBlocked;
  const sampleClip = demo.data?.clips[s.turns.filter((x) => x.who === "expert").length];
  const cueIndex = Math.min(3, Math.floor(rec.seconds / 12));
  const left = maxSeconds - rec.seconds;

  return (
    <div className="studio">
      <input
        ref={photoInput}
        className="sr-only-input"
        type="file"
        accept="image/*"
        capture="environment"
        tabIndex={-1}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) photo.mutate(file);
          e.target.value = "";
        }}
      />
      <header className="studio-top">
        <Link to={`/m/${s.machine_id}`} className="studio-icon" aria-label={t("back")}>
          <ArrowLeft />
        </Link>
        <div className="grow">
          <span className="plate plate-dark">{s.machine_id}</span>
          <p className="studio-type">{t(`type_${s.card_type}` as "type_fix")}</p>
        </div>
        {started ? <Ring done={s.progress_done} total={s.progress_total} dark /> : <Logo compact onDark />}
      </header>

      {working ? (
        <div className="working studio-working" role="status">
          <div className="spinner" />
          <h2>{working.title}</h2>
          {working.help && <p>{working.help}</p>}
        </div>
      ) : (
        <>
          <AnimatePresence mode="wait" initial={false}>
            <motion.section key={`${questionNo}-${s.complete}-${started}`} className="studio-prompt" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.28 }}>
              {!started ? (
                <>
                  <span className="eyebrow">{t("studioStoryTitle")}</span>
                  <h1>{t("studioStoryHelp")}</h1>
                  <div className="cues">
                    <span className="cues-label">{t("cueHint")}</span>
                    {CUES.map((n, i) => (
                      <span key={n} className={`cue ${rec.recording && i === cueIndex ? "now" : ""} ${rec.recording && i < cueIndex ? "past" : ""}`}>
                        {rec.recording && i < cueIndex && <Check />}
                        {t(`cue_${s.card_type}_${n}` as Key)}
                      </span>
                    ))}
                  </div>
                  <p className="example">
                    <small>{t("exampleLabel")}</small>
                    {t(`example_${s.card_type}` as Key)}
                  </p>
                </>
              ) : s.complete ? (
                <>
                  <span className="eyebrow">
                    {s.progress_done}/{s.progress_total} {t("coverageDone")}
                  </span>
                  <h1>{t("makeCard")}</h1>
                </>
              ) : (
                <Interviewer session={s} speaking={voice.speaking} onHear={() => void voice.repeat()} />
              )}
            </motion.section>
          </AnimatePresence>

          {lastAnswer && !s.complete && (
            <div className="said">
              <small>{t("youSaid")}</small>
              {lastAnswer.text.length > 400 ? `${lastAnswer.text.slice(0, 400)}…` : lastAnswer.text}
            </div>
          )}

          {s.status === "failed" && s.error && <ErrorNote error={new Error(s.error)} />}
          {answer.error && <ErrorNote error={answer.error} />}
          {finish.error && <ErrorNote error={finish.error} />}
          {micBlocked && <div className="notice notice-danger">{t("micDenied")}</div>}

          {s.complete ? (
            <button className="btn btn-primary btn-block" style={{ minHeight: 64 }} type="button" onClick={() => finish.mutate()}>
              <Sparkle /> {t("makeCard")}
            </button>
          ) : showTyping ? (
            <div className="stack" style={{ gap: 10 }}>
              <textarea className="input studio-input" value={text} placeholder={t("typePlaceholder")} onChange={(e) => setText(e.target.value)} aria-label={t("typePlaceholder")} />
              <button className="btn btn-primary btn-block" type="button" disabled={!text.trim()} onClick={() => answer.mutate({ text: text.trim() })}>
                {t("send")}
              </button>
              {!micBlocked && (
                <button className="btn studio-btn" type="button" onClick={() => setTyping(false)}>
                  <Mic /> {t("useVoice")}
                </button>
              )}
            </div>
          ) : pending ? (
            <Preview rec={pending} busy={answer.isPending} onRedo={() => setPending(null)} onSend={() => answer.mutate({ rec: pending })} />
          ) : (
            <div className="stage">
              <Waveform levels={rec.levels} live={rec.recording} />
              <div className="clock">
                <b>{clock(rec.seconds)}</b>
                <span>
                  {t("maxTime")} {clock(maxSeconds)}
                </span>
              </div>
              <MicOrb recording={rec.recording} seconds={rec.seconds} max={maxSeconds} label={rec.recording ? t("tapToStop") : t("tapToRecord")} onClick={toggleRecord} />
              <AnimatePresence mode="wait" initial={false}>
                <motion.p key={rec.recording ? (rec.tooQuiet ? "q" : left <= 15 ? "l" : "r") : "i"} className={`stage-msg ${rec.tooQuiet || (rec.recording && left <= 15) ? "warn" : ""}`} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                  {!rec.recording ? t("tapMicStart") : rec.tooQuiet ? t("tooQuiet") : left <= 15 ? `${left} ${t("secondsLeft")}` : t("listening")}
                </motion.p>
              </AnimatePresence>
            </div>
          )}

          {!s.complete && !showTyping && !rec.recording && !pending && (
            <div className="studio-tools">
              <button className="studio-chip" type="button" onClick={() => setTyping(true)}>
                <Keyboard /> {t("typeInstead")}
              </button>
              <button className="studio-chip" type="button" disabled={photo.isPending} onClick={() => photoInput.current?.click()}>
                <Camera /> {t("addPhoto")}
                {s.photo_count > 0 && ` · ${s.photo_count}`}
              </button>
              {sampleClip && (
                <button
                  className="studio-chip"
                  type="button"
                  onClick={async () => {
                    const blob = await (await fetch(fileUrl(sampleClip.url))).blob();
                    answer.mutate({ rec: { blob, mime: "audio/wav", seconds: 0 } });
                  }}
                >
                  <Play /> {t("demoVoice")}
                </button>
              )}
            </div>
          )}

          {started && !s.complete && !rec.recording && !pending && (
            <button className="btn studio-btn btn-block" type="button" onClick={() => finish.mutate()}>
              {t("enoughNow")}
            </button>
          )}
        </>
      )}
    </div>
  );
}
