import { motion, useReducedMotion } from "motion/react";

const PIECES = Array.from({ length: 36 }, (_, i) => ({
  x: Math.cos((i / 36) * Math.PI * 2) * (90 + (i % 5) * 28),
  y: Math.sin((i / 36) * Math.PI * 2) * (90 + (i % 4) * 30) - 60,
  color: ["#ffc82c", "#e8590c", "#0f8a4a", "#1d6fd1"][i % 4],
}));

/** A short celebration when a fix is reported as working. */
export function Burst() {
  if (useReducedMotion()) return null;
  return (
    <div className="burst" aria-hidden="true">
      {PIECES.map((p, i) => (
        <motion.i
          key={i}
          style={{ background: p.color }}
          initial={{ x: 0, y: 0, opacity: 1, rotate: 0 }}
          animate={{ x: p.x, y: [0, p.y, p.y + 160], opacity: [1, 1, 0], rotate: 200 + i * 20 }}
          transition={{ duration: 1.4, ease: "easeOut" }}
        />
      ))}
    </div>
  );
}
