import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { Machine } from "../api/types";
import { Chevron, Search } from "../components/icons";
import { Page, Reveal } from "../components/motion";
import { Empty, ErrorNote, Loading } from "../components/ui";
import { useI18n } from "../i18n";

export function Machines() {
  const { t } = useI18n();
  const [params] = useSearchParams();
  const [filter, setFilter] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const q = useQuery({ queryKey: ["machines"], queryFn: () => api<Machine[]>("/machines") });

  useEffect(() => {
    if (params.get("focus") === "search") input.current?.focus();
  }, [params]);

  const shown = q.data?.filter((m) =>
    `${m.id} ${m.name} ${m.model} ${m.location}`.toLowerCase().includes(filter.trim().toLowerCase()),
  );

  return (
    <Page>
      <div className="pagehead">
        <h1>{t("machines")}</h1>
      </div>
      <label className="field">
        <Search />
        <input
          ref={input}
          type="search"
          value={filter}
          placeholder={t("searchMachines")}
          onChange={(e) => setFilter(e.target.value)}
        />
      </label>
      {q.isPending && <Loading />}
      {q.error && <ErrorNote error={q.error} retry={() => q.refetch()} />}
      {shown && shown.length === 0 && <Empty>{t("noneYet")}</Empty>}
      <ul className="list">
        {shown?.map((m, i) => (
          <Reveal key={m.id} index={i}>
            <Link className="item" to={`/m/${m.id}`}>
              <span className="plate">{m.id}</span>
              <span className="item-main">
                <span className="item-title">{m.name}</span>
                <span className="item-sub">{[m.model, m.location].filter(Boolean).join(" · ")}</span>
              </span>
              <span className="item-sub">
                {m.card_count} {t("cards")}
              </span>
              <Chevron className="chevron" />
            </Link>
          </Reveal>
        ))}
      </ul>
    </Page>
  );
}
