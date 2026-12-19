import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { fileUrl } from "../api/client";
import type { CardPhoto } from "../api/types";
import { useI18n } from "../i18n";
import { Chevron, Cross, Trash } from "./icons";

/** Full-screen photo viewer: swipe or use arrows, Esc to close. */
export function Lightbox({
  photos,
  start,
  onClose,
  onRemove,
}: {
  photos: CardPhoto[];
  start: number;
  onClose: () => void;
  onRemove?: (photo: CardPhoto) => void;
}) {
  const { t } = useI18n();
  const [i, setI] = useState(start);
  const last = photos.length - 1;
  const go = (d: number) => setI((n) => Math.min(last, Math.max(0, n + d)));

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowRight") go(1);
      if (e.key === "ArrowLeft") go(-1);
    };
    window.addEventListener("keydown", key);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", key);
      document.body.style.overflow = "";
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!photos[i]) return null;
  return createPortal(
    <motion.div className="lightbox" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} role="dialog" aria-modal="true">
      <div className="lightbox-top">
        <span>
          {i + 1} / {photos.length}
        </span>
        <span className="grow" />
        {onRemove && (
          <button type="button" className="lb-btn" aria-label={t("removePhoto")} onClick={() => {
            onRemove(photos[i]);
            if (photos.length === 1) onClose();
            else setI(Math.max(0, i - 1));
          }}>
            <Trash />
          </button>
        )}
        <button type="button" className="lb-btn" aria-label={t("close")} onClick={onClose}>
          <Cross />
        </button>
      </div>
      <AnimatePresence mode="wait" initial={false}>
        <motion.img
          key={photos[i].key}
          src={fileUrl(photos[i].url)}
          alt=""
          className="lightbox-img"
          drag="x"
          dragConstraints={{ left: 0, right: 0 }}
          dragElastic={0.4}
          onDragEnd={(_, info) => {
            if (info.offset.x < -80) go(1);
            else if (info.offset.x > 80) go(-1);
          }}
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
        />
      </AnimatePresence>
      {i > 0 && (
        <button type="button" className="lb-arrow lb-prev" aria-label={t("prev")} onClick={() => go(-1)}>
          <Chevron style={{ transform: "rotate(180deg)" }} />
        </button>
      )}
      {i < last && (
        <button type="button" className="lb-arrow lb-next" aria-label={t("next")} onClick={() => go(1)}>
          <Chevron />
        </button>
      )}
    </motion.div>,
    document.body,
  );
}
