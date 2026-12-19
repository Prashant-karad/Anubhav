import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, fileUrl, post } from "../api/client";
import type { Card, CardBody, CardPhoto, Media } from "../api/types";
import { uploadCardPhoto } from "../api/upload";
import { useAuth } from "../auth";
import { Burst } from "../components/Burst";
import { CardEditor } from "../components/CardEditor";
import { CountUp } from "../components/CountUp";
import { GuidedMode } from "../components/GuidedMode";
import { ArrowLeft, Box, Camera, Check, Chevron, Clock, Cross, Gauge, Image, Lifebuoy, Lock, Pause, Pencil, Play, Printer, Share, Shield, Sparkle, Trash, Warning, Wrench } from "../components/icons";
import { Lightbox } from "../components/Lightbox";
import { Page } from "../components/motion";
import { ErrorNote, Loading, StatusBadge, initials } from "../components/ui";
import { useClips } from "../hooks/useClips";
import { useI18n } from "../i18n";

const date = (iso: string | null) =>
  iso ? new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "";

/** Steps and safety ticks the worker has done on this phone, remembered per card. */
function useTicks(name: string) {
  const key = `anubhav.${name}`;
  const [done, setDone] = useState<number[]>(() => {
    try {
      return JSON.parse(localStorage.getItem(key) ?? "[]");
    } catch {
      return [];
    }
  });
  const toggle = (i: number) =>
    setDone((prev) => {
      const next = prev.includes(i) ? prev.filter((x) => x !== i) : [...prev, i];
      localStorage.setItem(key, JSON.stringify(next));
      return next;
    });
  const reset = () => {
    localStorage.removeItem(key);
    setDone([]);
  };
  return { done, toggle, reset };
}

export function CardView() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const { t } = useI18n();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [toast, setToast] = useState<string | null>(null);
  const [noHazard, setNoHazard] = useState(false);
  const [editing, setEditing] = useState(false);
  const [params] = useSearchParams();
  const [guided, setGuided] = useState(params.has("guide"));
  const [open, setOpen] = useState<number | null>(null);
  const [viewer, setViewer] = useState<{ photos: CardPhoto[]; index: number } | null>(null);
  const steps = useTicks(`steps.${id}`);
  const safety = useTicks(`safety.${id}`);
  const fileInput = useRef<HTMLInputElement>(null);
  const photoStep = useRef<number | null>(null);

  const q = useQuery({ queryKey: ["card", id], queryFn: () => api<Card>(`/cards/${id}`) });
  const media = useQuery({ queryKey: ["media", id], queryFn: () => api<Media>(`/cards/${id}/media`) });
  const clips = useClips(media.data);

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["card", id] });
    qc.invalidateQueries({ queryKey: ["cards"] });
    qc.invalidateQueries({ queryKey: ["risk"] });
  };
  const say = (msg: string) => setToast(msg);

  const feedback = useMutation({
    mutationFn: (worked: boolean) => post(`/cards/${id}/feedback`, { worked }),
    onSuccess: () => {
      say(t("thanks"));
      refresh();
    },
  });
  const approve = useMutation({
    mutationFn: () => post<Card>(`/cards/${id}/approve`, { no_hazard_confirmed: noHazard }),
    onSuccess: refresh,
  });
  const save = useMutation({
    mutationFn: (body: CardBody) => api<Card>(`/cards/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
    onSuccess: () => {
      setEditing(false);
      say(t("savedOk"));
      refresh();
    },
  });
  const discard = useMutation({
    mutationFn: () => api(`/cards/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      refresh();
      navigate(-1);
    },
  });
  const addPhoto = useMutation({
    mutationFn: (file: File) => uploadCardPhoto(id, file, photoStep.current),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["media", id] }),
    onError: () => say(t("photoFailed")),
  });
  const removePhoto = useMutation({
    mutationFn: (p: CardPhoto) => api(`/cards/${id}/photos?key=${encodeURIComponent(p.key)}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["media", id] }),
  });

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 2200);
    return () => clearTimeout(timer);
  }, [toast]);

  if (q.isPending)
    return (
      <Page>
        <Loading />
      </Page>
    );
  if (q.error)
    return (
      <Page>
        <ErrorNote error={q.error} retry={() => q.refetch()} />
      </Page>
    );

  const card = q.data;
  const b = card.body;
  const photos = media.data?.photos ?? [];
  const general = photos.filter((p) => p.step === null);
  const canManage = !!user && (user.role === "supervisor" || user.id === card.expert_id);
  const canVerify = user?.role === "supervisor" && card.status === "draft" && card.expert_id !== user.id;
  const canEdit = card.status === "draft" && canManage;
  const stepsDone = steps.done.filter((i) => i < b.steps.length).length;
  const safetyDone = safety.done.filter((i) => i < b.safety.length).length;
  const locked = b.safety.length > 0 && safetyDone < b.safety.length;
  const totalMin = b.time_minutes ?? (b.steps.reduce((n, x) => n + (x.minutes ?? 0), 0) || null);
  const skillKey = (["beginner", "experienced", "expert"].includes(b.skill.toLowerCase()) ? b.skill.toLowerCase() : "") as "" | "beginner" | "experienced" | "expert";
  const hasSheet = b.ppe.length + b.tools.length + b.parts.length > 0 || totalMin !== null || skillKey !== "";
  let elapsed = 0;

  const pickPhoto = (step: number | null) => {
    photoStep.current = step;
    fileInput.current?.click();
  };
  const share = async () => {
    const url = window.location.href;
    if (navigator.share) {
      try {
        await navigator.share({ title: b.title, url });
        return;
      } catch {
        /* cancelled: fall through to copy */
      }
    }
    await navigator.clipboard?.writeText(url);
    say(t("linkCopied"));
  };

  return (
    <Page>
      <input
        ref={fileInput}
        className="sr-only-input"
        type="file"
        accept="image/*"
        capture="environment"
        tabIndex={-1}
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) addPhoto.mutate(f);
          e.target.value = "";
        }}
      />

      {/* ---------- header ---------- */}
      <header className={`cv-hero t-${card.type}`}>
        <div className="cv-hero-top">
          <Link to={`/m/${card.machine_id}`} className="cv-back" aria-label={t("back")}>
            <ArrowLeft />
            <span className="plate plate-dark">{card.machine_id}</span>
          </Link>
          <span className="grow" />
          <button type="button" className="cv-icon" aria-label={t("share")} onClick={share}>
            <Share />
          </button>
          <button type="button" className="cv-icon" aria-label={t("print")} onClick={() => window.print()}>
            <Printer />
          </button>
        </div>
        {card.status === "verified" && (
          <motion.div className="stamp" initial={{ scale: 2.4, opacity: 0, rotate: -34 }} animate={{ scale: 1, opacity: 1, rotate: -12 }} transition={{ type: "spring", stiffness: 260, damping: 16, delay: 0.25 }} aria-hidden="true">
            <Check />
            <b>{t("verifiedStamp")}</b>
          </motion.div>
        )}
        <div className="cv-badges">
          <StatusBadge status={card.status} />
          <span className="badge badge-type">{t(`type_${card.type}` as "type_fix")}</span>
        </div>
        <h1>{b.title}</h1>
        <p className="cv-en">{b.title_en}</p>
        <p className="cv-no">{t("cardNo")} #{card.id.slice(0, 4).toUpperCase()}</p>
        <div className="cv-meta">
          <span className="avatar avatar-sm">{initials(card.expert_name)}</span>
          <span>
            <b>{card.expert_name}</b>
            <small>
              {t("recordedOn")} {date(card.created_at)}
            </small>
          </span>
          {card.verified_by_name && (
            <span className="cv-verified">
              <Check /> <span>{card.verified_by_name}<small>{t("verifiedOn")} {date(card.verified_at)}</small></span>
            </span>
          )}
        </div>
        <div className="cv-stats">
          <div>
            <b><CountUp to={b.steps.length} /></b>
            <span>{t("steps")}</span>
          </div>
          <div>
            <b>{totalMin ? <><CountUp to={totalMin} /> <small>{t("minShort")}</small></> : "–"}</b>
            <span>{t("timeLabel")}</span>
          </div>
          <div>
            <b>{card.uses > 0 ? `${card.worked}/${card.uses}` : "–"}</b>
            <span>{t("workedCount")}</span>
          </div>
        </div>
      </header>

      {card.status === "draft" && <div className="notice notice-draft">{t("draftWarning")}</div>}

      {editing ? (
        <CardEditor initial={b} saving={save.isPending} onSave={(body) => save.mutate(body)} onCancel={() => setEditing(false)} />
      ) : (
        <>
          {/* ---------- job sheet: everything to bring before touching the machine ---------- */}
          {hasSheet && (
            <section className="sheet">
              <h2 className="sheet-title">{t("beforeStart")}</h2>
              {(totalMin !== null || skillKey !== "") && (
                <div className="sheet-meta">
                  {totalMin !== null && (
                    <div>
                      <Clock />
                      <span><b>{totalMin} {t("minShort")}</b><small>{t("totalTime")}</small></span>
                    </div>
                  )}
                  {skillKey && (
                    <div>
                      <Gauge />
                      <span>
                        <b>{t(`skill_${skillKey}` as "skill_beginner")}</b>
                        <small>{t("skillLabel")}</small>
                      </span>
                      <i className={`skillbar s-${skillKey}`} aria-hidden="true"><u /><u /><u /></i>
                    </div>
                  )}
                </div>
              )}
              {b.ppe.length > 0 && (
                <div className="sheet-block">
                  <h3><Shield /> {t("ppeLabel")}</h3>
                  <div className="ppe">{b.ppe.map((x) => <span key={x} className="ppe-chip">{x}</span>)}</div>
                </div>
              )}
              {b.tools.length > 0 && (
                <div className="sheet-block">
                  <h3><Wrench /> {t("toolsLabel")}</h3>
                  <ul className="toolgrid">{b.tools.map((x) => <li key={x}>{x}</li>)}</ul>
                </div>
              )}
              {b.parts.length > 0 && (
                <div className="sheet-block">
                  <h3><Box /> {t("partsLabel")}</h3>
                  <ul className="parts">
                    {b.parts.map((x) => (
                      <li key={x.name}>
                        <span>{x.name}</span>
                        {x.part_number && <code>{x.part_number}</code>}
                        <em>× {x.qty}</em>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}

          {/* ---------- photos ---------- */}
          {(general.length > 0 || canManage) && (
            <section className="stack" style={{ gap: 10 }}>
              <div className="sectionhead">
                <h2>{t("cardPhotos")}</h2>
                {general.length > 0 && <span className="xs muted">{t("photoTapHint")}</span>}
              </div>
              <div className="cv-photos">
                {general.map((p, i) => (
                  <button key={p.key} type="button" className="photo-tile" onClick={() => setViewer({ photos: general, index: i })}>
                    <img src={fileUrl(p.url)} alt="" loading="lazy" />
                  </button>
                ))}
                {canManage && (
                  <button type="button" className="photo-add" disabled={addPhoto.isPending} onClick={() => pickPhoto(null)}>
                    <Camera />
                    <span>{addPhoto.isPending && photoStep.current === null ? "…" : t("addPhoto")}</span>
                  </button>
                )}
                {general.length === 0 && !canManage && <span className="muted small">{t("noPhotos")}</span>}
              </div>
            </section>
          )}

          {/* ---------- safety ---------- */}
          <section className={`cv-safety ${b.safety.length === 0 ? "cv-safety-none" : ""}`}>
            <h2>
              <Warning width={22} height={22} /> {t("safetyFirst")}
            </h2>
            {b.safety.length > 0 && (
              <p className="cv-safety-note">
                {locked ? <><Lock /> {t("safetyLocked")} ({safetyDone}/{b.safety.length})</> : <><Check /> {t("safetyUnlocked")}</>}
              </p>
            )}
            {b.safety.length > 0 ? (
              <ul>
                {b.safety.map((s, i) => {
                  const on = safety.done.includes(i);
                  return (
                    <li key={s}>
                      <button type="button" className={`gcheck ${on ? "on" : ""}`} aria-pressed={on} onClick={() => safety.toggle(i)}>
                        <span className="gbox">{on && <Check />}</span>
                        <span>{s}</span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p>{b.no_hazard_note || t("noSafety")}</p>
            )}
          </section>

          {b.symptoms.length > 0 && (
            <section className="symptoms">
              <h2>{t("symptomsLabel")}</h2>
              <ul>{b.symptoms.map((x) => <li key={x}>{x}</li>)}</ul>
            </section>
          )}
          {(b.problem || b.cause) && (
            <div className="cv-twin">
              {b.problem && (
                <div className="cv-info">
                  <span>{t("problem")}</span>
                  <p>{b.problem}</p>
                </div>
              )}
              {b.cause && (
                <div className="cv-info">
                  <span>{t("cause")}</span>
                  <p>{b.cause}</p>
                </div>
              )}
            </div>
          )}

          {/* ---------- steps timeline ---------- */}
          <section className="stack" style={{ gap: 12 }}>
            <div className="sectionhead">
              <div>
                <h2>{t("steps")}</h2>
                <p className="xs muted">
                  {stepsDone}/{b.steps.length} {t("stepsDone")}
                </p>
              </div>
              {stepsDone > 0 && (
                <button type="button" className="linkbtn" onClick={steps.reset}>
                  ↺
                </button>
              )}
            </div>
            <div className="cv-progress" aria-hidden="true">
              <motion.i animate={{ width: `${(stepsDone / Math.max(1, b.steps.length)) * 100}%` }} transition={{ duration: 0.4 }} />
            </div>
            {locked && (
              <p className="lockbar"><Lock /> {t("safetyLocked")}</p>
            )}
            <ol className={`cv-steps ${locked ? "is-locked" : ""}`}>
              {b.steps.map((s, i) => {
                const isDone = steps.done.includes(i);
                const isOpen = open === i;
                const mine = photos.filter((p) => p.step === i);
                const url = clips.clipFor(s.quote);
                const playing = url !== undefined && clips.playing === url;
                const startsAt = elapsed;
                elapsed += s.minutes ?? 0;
                return (
                  <motion.li key={s.quote + i} className={`cv-step ${isDone ? "done" : ""}`} initial={{ opacity: 0, x: 24 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true, amount: 0.2 }} transition={{ duration: 0.35 }}>
                    <button type="button" className="cv-node" aria-pressed={isDone} disabled={locked} aria-label={`${t("steps")} ${i + 1}`} onClick={() => steps.toggle(i)}>
                      <AnimatePresence mode="wait" initial={false}>
                        <motion.span key={isDone ? "c" : "n"} initial={{ scale: 0.4, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} exit={{ scale: 0.4, opacity: 0 }} transition={{ duration: 0.14 }} style={{ display: "grid" }}>
                          {isDone ? <Check /> : i + 1}
                        </motion.span>
                      </AnimatePresence>
                    </button>
                    <div className="cv-step-card">
                      <button type="button" className="cv-step-head" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : i)}>
                        <span>
                          <span className="step-text">{s.text}</span>
                          <span className="en">{s.text_en}</span>
                        </span>
                        <Chevron className={`cv-chev ${isOpen ? "open" : ""}`} />
                      </button>
                      {s.warning && (
                        <div className="swarn"><Warning /> <span>{s.warning}</span></div>
                      )}
                      {(s.tool || s.minutes || s.key_point || mine.length > 0) && !isOpen && (
                        <div className="cv-tags">
                          {s.tool && <span className="mchip mchip-tool"><Wrench /> {s.tool}</span>}
                          {s.minutes ? <span className="mchip"><Clock /> {s.minutes} {t("minShort")}{startsAt > 0 ? ` · +${startsAt}'` : ""}</span> : null}
                          {s.key_point && <span className="tag tag-key">{t("keyPoint")}</span>}
                          {mine.length > 0 && (
                            <span className="tag">
                              <Image /> {mine.length}
                            </span>
                          )}
                        </div>
                      )}
                      <AnimatePresence initial={false}>
                        {isOpen && (
                          <motion.div className="cv-step-more" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.22 }}>
                            <div className="cv-step-inner">
                              {s.key_point && (
                                <div className="gnote gnote-key">
                                  <b>{t("keyPoint")}</b>
                                  {s.key_point}
                                </div>
                              )}
                              {s.reason && (
                                <div className="gnote">
                                  <b>{t("why")}</b>
                                  {s.reason}
                                </div>
                              )}
                              <blockquote className="quote">
                                <small>{t("quoteLabel")}</small>“{s.quote}”
                              </blockquote>
                              <div className="row-flex" style={{ gap: 8, flexWrap: "wrap" }}>
                                {url && (
                                  <button type="button" className="chip-btn" aria-pressed={playing} onClick={() => clips.toggle(url)}>
                                    {playing ? <Pause /> : <Play />} {playing ? t("playing") : t("listen")}
                                  </button>
                                )}
                                {canManage && (
                                  <button type="button" className="chip-btn" disabled={addPhoto.isPending} onClick={() => pickPhoto(i)}>
                                    <Camera /> {t("addStepPhoto")}
                                  </button>
                                )}
                              </div>
                              {mine.length > 0 && (
                                <div className="photos">
                                  {mine.map((p, k) => (
                                    <button key={p.key} type="button" className="photo-tile" onClick={() => setViewer({ photos: mine, index: k })}>
                                      <img src={fileUrl(p.url)} alt="" loading="lazy" />
                                    </button>
                                  ))}
                                </div>
                              )}
                            </div>
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </div>
                  </motion.li>
                );
              })}
            </ol>
          </section>

          {b.if_not_fixed && (
            <section className="escalate">
              <h2><Lifebuoy /> {t("ifNotFixed")}</h2>
              <p>{b.if_not_fixed}</p>
            </section>
          )}

          {b.settings.length > 0 && (
            <section className="stack" style={{ gap: 8 }}>
              <h2>{t("settings")}</h2>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>{t("settings")}</th>
                      <th>{t("from")}</th>
                      <th>{t("to")}</th>
                      <th>{t("undoWhen")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {b.settings.map((s) => (
                      <tr key={s.name}>
                        <td>{s.name}</td>
                        <td className="num">{s.from_value}</td>
                        <td className="num">
                          <b>{s.to_value}</b>
                        </td>
                        <td>{s.undo_when}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {b.checks.length > 0 && (
            <section className="cv-checks">
              <h2>
                <Sparkle width={20} height={20} /> {t("howToCheck")}
              </h2>
              <ul>
                {b.checks.map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </section>
          )}

          {/* ---------- worked / didn't work ---------- */}
          {card.status === "verified" && (
            <section className="surface cv-feedback">
              <h2>{t("howDidItGo")}</h2>
              <div className="btn-row">
                <button className="btn btn-ok" type="button" disabled={feedback.isPending} onClick={() => feedback.mutate(true)}>
                  <Check /> {t("worked")}
                </button>
                <button className="btn" type="button" disabled={feedback.isPending} onClick={() => feedback.mutate(false)}>
                  <Cross /> {t("didntWork")}
                </button>
              </div>
              {feedback.error && <ErrorNote error={feedback.error} />}
            </section>
          )}
        </>
      )}

      {/* ---------- supervisor / owner tools ---------- */}
      {!editing && (canVerify || canEdit) && (
        <section className="surface cv-tools">
          {canVerify && (
            <>
              <p className="xs muted">{t("approveHelp")}</p>
              {b.safety.length === 0 && (
                <label className="check">
                  <input type="checkbox" checked={noHazard} onChange={(e) => setNoHazard(e.target.checked)} />
                  <span className="small">{t("noHazardConfirm")}</span>
                </label>
              )}
              <button className="btn btn-navy btn-block" type="button" disabled={approve.isPending} onClick={() => approve.mutate()}>
                <Check /> {t("approve")}
              </button>
              {approve.error && <ErrorNote error={approve.error} />}
            </>
          )}
          {canEdit && (
            <div className="btn-row">
              <button className="btn" type="button" onClick={() => setEditing(true)}>
                <Pencil /> {t("edit")}
              </button>
              <button
                className="btn btn-danger-outline"
                type="button"
                onClick={() => window.confirm(t("confirmDiscard")) && discard.mutate()}
              >
                <Trash /> {t("discard")}
              </button>
            </div>
          )}
        </section>
      )}
      {save.error && <ErrorNote error={save.error} />}

      {/* ---------- sticky start button ---------- */}
      {!editing && b.steps.length > 0 && (
        <div className="cv-cta">
          <button type="button" className="btn btn-primary btn-block" onClick={() => setGuided(true)}>
            <Sparkle /> {t("startGuided")}
          </button>
        </div>
      )}

      {feedback.isSuccess && feedback.variables && <Burst key={feedback.submittedAt} />}

      <AnimatePresence>
        {guided && (
          <GuidedMode
            card={card}
            media={media.data}
            onClose={() => setGuided(false)}
            onFeedback={(w) => feedback.mutate(w)}
            onOpenPhoto={(ph, index) => setViewer({ photos: ph, index })}
          />
        )}
        {viewer && (
          <Lightbox
            photos={viewer.photos}
            start={viewer.index}
            onClose={() => setViewer(null)}
            onRemove={canManage ? (p) => removePhoto.mutate(p) : undefined}
          />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {toast && (
          <motion.div className="toast" role="status" initial={{ opacity: 0, y: 20, x: "-50%" }} animate={{ opacity: 1, y: 0, x: "-50%" }} exit={{ opacity: 0, y: 20, x: "-50%" }}>
            {toast}
          </motion.div>
        )}
      </AnimatePresence>
    </Page>
  );
}
