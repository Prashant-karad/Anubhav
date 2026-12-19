import { useMutation } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { post } from "../api/client";
import type { Card } from "../api/types";
import { transcribe } from "../api/voice";
import { Mic, Search as SearchIcon, Stop, Volume } from "../components/icons";
import { Page } from "../components/motion";
import { Empty, ErrorNote, Loading } from "../components/ui";
import { useRecorder } from "../hooks/useRecorder";
import { useI18n } from "../i18n";
import { CardItem } from "./Machine";

/** Search every machine at once. Only verified cards can be found. */
export function SearchPage() {
  const { t } = useI18n();
  const [query, setQuery] = useState("");
  const search = useMutation({ mutationFn: (q: string) => post<Card[]>("/search", { query: q }) });

  const results = search.data;

  // Ask by voice: record, turn it into text, show the text, search.
  const rec = useRecorder(20);
  const hear = useMutation({
    mutationFn: (r: { blob: Blob; mime: string }) => transcribe(r.blob, r.mime),
    onSuccess: (text) => {
      setQuery(text);
      if (text.trim()) search.mutate(text.trim());
    },
  });
  const talk = async () => {
    if (!rec.recording) return void rec.start();
    const result = await rec.stop();
    if (result) hear.mutate(result);
  };
  const { limitReached } = rec;
  useEffect(() => {
    if (limitReached) void talk();
  }, [limitReached]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (query.trim()) search.mutate(query.trim());
  };

  return (
    <Page>
      <div className="pagehead">
        <h1>{t("searchTitle")}</h1>
        <p className="muted small">{t("searchHint")}</p>
      </div>
      <button type="button" className={`ask ${rec.recording ? "live" : ""}`} disabled={hear.isPending} onClick={talk}>
        <span className="ask-dot">{rec.recording ? <Stop /> : <Mic />}</span>
        <span>
          <b>{rec.recording ? t("listening") : hear.isPending ? t("transcribing") : t("askByVoice")}</b>
          <small>{rec.recording ? t("tapToStop") : t("askExample")}</small>
        </span>
      </button>
      {rec.error && <div className="notice notice-danger">{t("micDenied")}</div>}
      {hear.error && <ErrorNote error={hear.error} />}
      <form onSubmit={submit} role="search" className="stack" style={{ gap: 10 }}>
        <label className="field">
          <SearchIcon />
          <input
            type="search"
            value={query}
            placeholder={t("searchAllPlaceholder")}
            onChange={(e) => {
              setQuery(e.target.value);
              if (!e.target.value) search.reset();
            }}
          />
        </label>
        <button className="btn btn-navy btn-block" type="submit" disabled={search.isPending || !query.trim()}>
          <SearchIcon /> {t("searchTitle")}
        </button>
      </form>
      {search.isPending && <Loading />}
      {search.error && <ErrorNote error={search.error} />}
      {results && results.length === 0 && <Empty>{t("noMatch")}</Empty>}
      {results && results.length > 0 && (
        <>
          <p className="xs muted">
            {results.length} {t("results")}
          </p>
          <Link className="btn btn-primary btn-block" to={`/c/${results[0].id}?guide=1`}>
            <Volume /> {t("hearSteps")}
          </Link>
          <ul className="list">
            {results.map((c, i) => (
              <CardItem key={c.id} card={c} index={i} showMachine />
            ))}
          </ul>
        </>
      )}
    </Page>
  );
}
