import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const walk = (dir: string): string[] =>
  readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    return statSync(p).isDirectory()
      ? f === "test" || f === "ui"
        ? []
        : walk(p)
      : /\.(tsx?|css)$/.test(f)
        ? [p]
        : [];
  });
const files = walk(join(__dirname, ".."));
const read = (p: string) => readFileSync(p, "utf8");

describe("regression guard: no demo data or simulated analysis in the app source", () => {
  it("contains none of the original sample strings", () => {
    const banned = [
      /Alex Morgan/,
      /Senior Full-?stack Engineer/i,
      /Stripe/,
      /alex@/i,
      /\+38%/,
      /Add "Docker"/,
    ];
    for (const f of files)
      for (const re of banned) expect(read(f), `${f} matches ${re}`).not.toMatch(re);
  });
  it("never fakes work with setTimeout in pages or components", () => {
    for (const f of files.filter((f) => /routes|components/.test(f))) {
      const src = read(f);
      // the only allowed timers are UI scroll-into-view / URL revoke helpers
      for (const m of src.matchAll(/setTimeout\(/g))
        expect(src.slice(m.index, m.index! + 140), `${f}: timer near ${m.index}`).toMatch(
          /scrollIntoView|revokeObjectURL/,
        );
    }
  });
  it("has no hardcoded ATS score or skill percentages in pages", () => {
    for (const f of files.filter((f) => /routes\/(_app|index)/.test(f)))
      expect(read(f), f).not.toMatch(/score=\{\d+\}|value=\{\d+\}|AtsRing score=\{?\d/);
  });
});
