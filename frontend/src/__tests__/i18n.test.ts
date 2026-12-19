import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

// Every English text must have a Hindi text, or a Hindi user sees a blank or English gap.
describe("translations", () => {
  const src = readFileSync(new URL("../i18n.tsx", import.meta.url), "utf8");
  const block = (start: string, end: string) =>
    src.slice(src.indexOf(start), src.indexOf(end, src.indexOf(start)));
  const keys = (text: string) => new Set([...text.matchAll(/^\s{2}(\w+):/gm)].map((m) => m[1]));

  it("hindi has every english key", () => {
    const en = keys(block("const en = {", "} as const"));
    const hi = keys(block("const hi: Dict = {", "const dictionaries"));
    const missing = [...en].filter((k) => !hi.has(k));
    expect(missing).toEqual([]);
  });
});
