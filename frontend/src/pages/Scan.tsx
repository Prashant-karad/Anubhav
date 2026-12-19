import { useQuery } from "@tanstack/react-query";
import { useCallback, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { Machine } from "../api/types";
import { ArrowLeft, Chevron } from "../components/icons";
import { Page, Reveal } from "../components/motion";
import { QrScanner } from "../components/QrScanner";
import { useI18n } from "../i18n";

/** A sticker holds our machine link (".../m/CNC-03") or just the id. */
export function machineIdFromQr(text: string, known: Machine[]): string | null {
  const fromUrl = text.match(/\/m\/([^/?#\s]+)/)?.[1];
  const candidate = decodeURIComponent(fromUrl ?? text).trim().toUpperCase();
  return known.find((m) => m.id.toUpperCase() === candidate)?.id ?? null;
}

export function Scan() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const goRecord = params.get("then") === "record";
  const [denied, setDenied] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const machines = useQuery({ queryKey: ["machines"], queryFn: () => api<Machine[]>("/machines") });

  const go = useCallback(
    (id: string) => navigate(goRecord ? `/record?machine=${id}` : `/m/${id}`, { replace: true }),
    [goRecord, navigate],
  );
  const onResult = useCallback(
    (text: string) => {
      const id = machines.data ? machineIdFromQr(text, machines.data) : null;
      if (id) go(id);
      else setMessage(t("notAMachine"));
    },
    [machines.data, go, t],
  );

  return (
    <Page>
      <Link to="/" className="row-flex muted small" style={{ gap: 6, fontWeight: 700 }}>
        <ArrowLeft width={18} height={18} /> {t("back")}
      </Link>
      <h1>{t("scanTitle")}</h1>
      {!denied && machines.data && <QrScanner onResult={onResult} onDenied={() => setDenied(true)} />}
      {denied && <div className="notice notice-danger">{t("cameraDenied")}</div>}
      {message && <div className="notice notice-danger" role="alert">{message}</div>}

      <section className="stack" style={{ gap: 12 }}>
        <h2>{t("orPick")}</h2>
        <ul className="list">
          {machines.data?.map((m, i) => (
            <Reveal key={m.id} index={i}>
              <button className="item" type="button" onClick={() => go(m.id)}>
                <span className="plate">{m.id}</span>
                <span className="item-main">
                  <span className="item-title">{m.name}</span>
                </span>
                <Chevron className="chevron" />
              </button>
            </Reveal>
          ))}
        </ul>
      </section>
    </Page>
  );
}
