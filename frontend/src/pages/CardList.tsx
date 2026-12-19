import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Card } from "../api/types";
import { Page } from "../components/motion";
import { Empty, ErrorNote, Loading } from "../components/ui";
import { useI18n } from "../i18n";
import { CardItem } from "./Machine";

/** Supervisor's review queue (draft cards from everyone). */
export function ReviewPage() {
  const { t } = useI18n();
  const q = useQuery({ queryKey: ["cards", "draft"], queryFn: () => api<Card[]>("/cards?status=draft") });
  return (
    <Page>
      <h1>{t("queueTitle")}</h1>
      {q.isPending && <Loading />}
      {q.error && <ErrorNote error={q.error} retry={() => q.refetch()} />}
      {q.data?.length === 0 && <Empty>{t("queueEmpty")}</Empty>}
      <ul className="list">
        {q.data?.map((c, i) => (
          <CardItem key={c.id} card={c} index={i} />
        ))}
      </ul>
    </Page>
  );
}

/** Cards I recorded, with their check status. */
export function MinePage() {
  const { t } = useI18n();
  const q = useQuery({ queryKey: ["cards", "mine"], queryFn: () => api<Card[]>("/cards?mine=true") });
  return (
    <Page>
      <h1>{t("myCardsTitle")}</h1>
      {q.isPending && <Loading />}
      {q.error && <ErrorNote error={q.error} retry={() => q.refetch()} />}
      {q.data?.length === 0 && <Empty>{t("noneYet")}</Empty>}
      <ul className="list">
        {q.data?.map((c, i) => (
          <CardItem key={c.id} card={c} index={i} />
        ))}
      </ul>
    </Page>
  );
}
