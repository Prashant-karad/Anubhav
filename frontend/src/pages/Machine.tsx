import { useMutation, useQuery } from "@tanstack/react-query";
import { motion } from "motion/react";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { api, post } from "../api/client";
import type { Card, CardType, Machine } from "../api/types";
import { ArrowLeft, Check, Clock, Mic, Qr, Search, Shield, Wrench } from "../components/icons";
import { Page, Reveal } from "../components/motion";
import { Empty, ErrorNote, Loading, StatusBadge, TypeIcon, initials } from "../components/ui";
import { useI18n } from "../i18n";

export function CardItem({ card, index = 0, showMachine = false }: { card: Card; index?: number; showMachine?: boolean }) {
  const { t } = useI18n();
  const b = card.body;
  const minutes = b.time_minutes ?? (b.steps.reduce((n, x) => n + (x.minutes ?? 0), 0) || null);
  return (
    <Reveal index={index}>
      <Link className={`jcard t-${card.type}`} to={`/c/${card.id}`}>
        <span className="jcard-rail" aria-hidden="true">
          <TypeIcon type={card.type} />
        </span>
        <span className="jcard-body">
          <span className="jcard-top">
            {showMachine && <span className="plate">{card.machine_id}</span>}
            <span className="jtype">{t(`type_${card.type}` as "type_fix")}</span>
            <span className="grow" />
            <StatusBadge status={card.status} />
          </span>
          <span className="item-title">{b.title}</span>
          <span className="item-sub">{b.title_en}</span>
          {b.symptoms[0] && <span className="jcard-symptom">{b.symptoms[0]}</span>}
          <span className="jcard-chips">
            <span className="mchip">{b.steps.length} {t("steps")}</span>
            {minutes ? <span className="mchip"><Clock /> {minutes} {t("minShort")}</span> : null}
            {b.safety.length > 0 && <span className="mchip mchip-safe"><Shield /> {b.safety.length}</span>}
            {b.tools.length > 0 && <span className="mchip"><Wrench /> {b.tools.length}</span>}
          </span>
          <span className="jcard-foot">
            <span className="avatar avatar-sm">{initials(card.expert_name)}</span>
            <span className="xs">{card.expert_name}</span>
            <span className="grow" />
            {card.uses > 0 && (
              <span className="jworked">
                <Check /> {card.worked}/{card.uses}
              </span>
            )}
          </span>
        </span>
      </Link>
    </Reveal>
  );
}

export function MachinePage() {
  const { id = "" } = useParams();
  const { t } = useI18n();
  const [tab, setTab] = useState<CardType>("fix");
  const [query, setQuery] = useState("");

  const machine = useQuery({
    queryKey: ["machines"],
    queryFn: () => api<Machine[]>("/machines"),
    select: (all) => all.find((m) => m.id === id),
  });
  const cards = useQuery({
    queryKey: ["cards", id],
    queryFn: () => api<Card[]>(`/machines/${id}/cards`),
  });
  const search = useMutation({
    mutationFn: (q: string) => post<string[]>(`/machines/${id}/search`, { query: q }),
  });

  const tabs: { type: CardType; label: string }[] = [
    { type: "fix", label: t("faults") },
    { type: "setup", label: t("setups") },
    { type: "tuning", label: t("tuning") },
  ];
  const inTab = cards.data?.filter((c) => c.type === tab) ?? [];
  const results =
    search.data && cards.data
      ? search.data.map((cid) => cards.data.find((c) => c.id === cid)).filter((c): c is Card => !!c)
      : null;

  const onSearch = (e: FormEvent) => {
    e.preventDefault();
    if (query.trim()) search.mutate(query.trim());
  };

  return (
    <Page>
      <div className="pagehead">
        <Link to="/machines" className="row-flex muted small" style={{ gap: 6, fontWeight: 700 }}>
          <ArrowLeft width={18} height={18} /> {t("machines")}
        </Link>
        <div className="row-flex" style={{ marginTop: 8 }}>
          <div className="grow">
            <span className="plate">{id}</span>
            <h1 style={{ marginTop: 8 }}>{machine.data?.name ?? id}</h1>
            <p className="muted small">
              {[machine.data?.model, machine.data?.location].filter(Boolean).join(" · ")}
            </p>
          </div>
          <Link to={`/m/${id}/qr`} className="icon-btn" aria-label={t("printQr")}>
            <Qr />
          </Link>
        </div>
      </div>

      <Link to={`/record?machine=${id}`} className="btn btn-primary btn-block">
        <Mic /> {t("recordHere")}
      </Link>

      <form onSubmit={onSearch} role="search">
        <label className="field">
          <Search />
          <input
            type="search"
            value={query}
            placeholder={t("searchPlaceholder")}
            onChange={(e) => {
              setQuery(e.target.value);
              if (!e.target.value) search.reset();
            }}
          />
        </label>
      </form>

      {search.isPending && <Loading />}
      {search.error && <ErrorNote error={search.error} />}
      {results &&
        (results.length === 0 ? (
          <div className="notice notice-draft">{t("noMatch")}</div>
        ) : (
          <ul className="list">
            {results.map((c, i) => (
              <CardItem key={c.id} card={c} index={i} />
            ))}
          </ul>
        ))}

      {!results && (
        <>
          <div className="segs" role="tablist">
            {tabs.map((x) => (
              <button
                key={x.type}
                role="tab"
                className="seg"
                aria-selected={tab === x.type}
                onClick={() => setTab(x.type)}
                type="button"
              >
                {tab === x.type && (
                  <motion.span layoutId="segpill" className="seg-pill" transition={{ type: "spring", stiffness: 500, damping: 38 }} />
                )}
                {x.label}
                <span className="count">{cards.data?.filter((c) => c.type === x.type).length ?? 0}</span>
              </button>
            ))}
          </div>
          {cards.isPending && <Loading />}
          {cards.error && <ErrorNote error={cards.error} retry={() => cards.refetch()} />}
          {cards.data && inTab.length === 0 && <Empty>{t("noCards")}</Empty>}
          <ul className="list" key={tab}>
            {inTab.map((c, i) => (
              <CardItem key={c.id} card={c} index={i} />
            ))}
          </ul>
        </>
      )}
    </Page>
  );
}
