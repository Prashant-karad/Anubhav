import { motion, useReducedMotion } from "motion/react";
import type { ReactNode } from "react";

/** Fades and slides a screen in. Respects the "reduce motion" system setting. */
export function Page({ children }: { children: ReactNode }) {
  const reduce = useReducedMotion();
  return (
    <motion.div
      className="page"
      initial={reduce ? false : { opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}

/** One item of a list that appears slightly after the one before it. */
export function Reveal({
  index = 0,
  children,
  as = "li",
}: {
  index?: number;
  children: ReactNode;
  as?: "li" | "div";
}) {
  const reduce = useReducedMotion();
  const Tag = as === "li" ? motion.li : motion.div;
  return (
    <Tag
      initial={reduce ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: Math.min(index, 8) * 0.045, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </Tag>
  );
}
