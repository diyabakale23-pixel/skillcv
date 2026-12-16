import { Link } from "@tanstack/react-router";
import { AlertCircle, CheckCircle2, Info, MinusCircle, XCircle } from "lucide-react";
import { AtsRing, Bar, Panel } from "./motion";
import { Notice } from "./common";
import type { AtsReport } from "@/lib/api";
import { cn } from "@/lib/utils";

const STATUS = {
  good: { icon: CheckCircle2, cls: "text-success", label: "Good" },
  warning: { icon: AlertCircle, cls: "text-warning", label: "Needs attention" },
  missing: { icon: XCircle, cls: "text-destructive", label: "Missing" },
  optional: { icon: MinusCircle, cls: "text-muted-foreground", label: "Optional" },
} as const;
const PRIORITY = {
  high: "bg-destructive/15 text-destructive",
  medium: "bg-warning/15 text-warning",
  low: "bg-navy text-muted-foreground",
} as const;

export function AtsReportView({ report }: { report: AtsReport }) {
  const r = report.result;
  const kw = r.keywords;
  const total = r.components.filter((c) => c.applicable).reduce((a, c) => a + c.max, 0);
  return (
    <div className="space-y-6">
      <Panel lift={false} className="grid items-center gap-8 md:grid-cols-[auto_1fr]">
        <div className="flex flex-col items-center">
          <AtsRing score={r.score} size={190} caption={r.label} />
          <div className="mt-2 text-xs text-muted-foreground">out of 100</div>
        </div>
        <div className="space-y-2">
          <h2 className="font-display text-2xl font-semibold">
            ATS compatibility for “{report.jobTitle}”
          </h2>
          <p className="text-sm text-muted-foreground">
            Resume: {report.resumeLabel || "(deleted)"} · {r.stats.resume_words} words ·{" "}
            {r.stats.bullets} bullet points
          </p>
          <Notice>
            <Info className="mr-2 inline h-4 w-4 text-teal-bright" />
            {r.method} This is <b>not</b> the score an employer's ATS would produce.
          </Notice>
        </div>
      </Panel>

      <Panel lift={false}>
        <h3 className="mb-1 font-display text-lg font-semibold">How the score was calculated</h3>
        <p className="mb-4 text-sm text-muted-foreground">
          The score is the points earned across these criteria
          {r.components.some((c) => !c.applicable)
            ? " (criteria that couldn't apply were left out and the score rescaled)"
            : ""}
          : {r.components.filter((c) => c.applicable).reduce((a, c) => a + c.earned, 0)} of {total}{" "}
          points.
        </p>
        <div className="space-y-4">
          {r.components.map((c) => (
            <div key={c.key} className={cn(!c.applicable && "opacity-50")}>
              <div className="mb-1 flex justify-between text-sm">
                <span className="font-medium">{c.label}</span>
                <span className="text-muted-foreground">
                  {c.applicable ? `${c.earned} / ${c.max}` : "not applicable"}
                </span>
              </div>
              <Bar value={c.max ? Math.round((100 * c.earned) / c.max) : 0} />
              <p className="mt-1 text-xs text-muted-foreground">{c.detail}</p>
            </div>
          ))}
        </div>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">Keyword analysis</h3>
          <Bar value={kw.match_percent} label="Matched keywords" />
          <p className="mt-1 text-xs text-muted-foreground">
            {kw.matched.length} of {kw.total} important job-description terms found (skills count
            double).
          </p>
          <div className="mt-4">
            <div className="mb-2 text-sm font-semibold text-success">Matched</div>
            <div className="flex flex-wrap gap-1.5">
              {kw.matched.length ? (
                kw.matched.map((k) => (
                  <span
                    key={k.term}
                    className="rounded-full bg-success/15 px-2.5 py-1 text-xs text-success"
                  >
                    {k.term}
                  </span>
                ))
              ) : (
                <span className="text-sm text-muted-foreground">None matched.</span>
              )}
            </div>
          </div>
          <div className="mt-4">
            <div className="mb-2 text-sm font-semibold text-destructive">Missing</div>
            <div className="flex flex-wrap gap-1.5">
              {kw.missing.length ? (
                kw.missing.map((k) => (
                  <span
                    key={k.term}
                    className="rounded-full bg-destructive/15 px-2.5 py-1 text-xs text-destructive"
                    title={`Mentioned ${k.count}× in the job description`}
                  >
                    {k.term}
                  </span>
                ))
              ) : (
                <span className="text-sm text-muted-foreground">Nothing missing.</span>
              )}
            </div>
          </div>
          <p className="mt-3 text-xs text-muted-foreground">
            Add a missing keyword only if it honestly describes your experience.
          </p>
        </Panel>

        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">Skills comparison</h3>
          {r.skills.required.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No recognised skills were found in the job description, so there is nothing to
              compare.
            </p>
          ) : (
            <div className="space-y-4 text-sm">
              <div>
                <div className="mb-1 font-semibold">
                  Required by the job ({r.skills.required.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {r.skills.required.map((s) => (
                    <span key={s} className="rounded-full bg-navy px-2.5 py-1 text-xs">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <div className="mb-1 font-semibold text-success">
                  Found in your resume ({r.skills.matched.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {r.skills.matched.map((s) => (
                    <span
                      key={s}
                      className="rounded-full bg-success/15 px-2.5 py-1 text-xs text-success"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <div className="mb-1 font-semibold text-destructive">
                  Missing from your resume ({r.skills.missing.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {r.skills.missing.length ? (
                    r.skills.missing.map((s) => (
                      <span
                        key={s}
                        className="rounded-full bg-destructive/15 px-2.5 py-1 text-xs text-destructive"
                      >
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="text-muted-foreground">None.</span>
                  )}
                </div>
              </div>
              {r.skills.missing.length > 0 && (
                <Link to="/skills" className="inline-block text-teal-bright underline">
                  Plan how to learn the missing skills →
                </Link>
              )}
            </div>
          )}
        </Panel>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">Resume quality</h3>
          <ul className="space-y-3">
            {r.quality.map((q) => {
              const s = STATUS[q.status];
              return (
                <li key={q.section} className="flex gap-3">
                  <s.icon className={cn("mt-0.5 h-5 w-5 shrink-0", s.cls)} aria-label={s.label} />
                  <div>
                    <div className="text-sm font-medium">{q.section}</div>
                    <div className="text-xs text-muted-foreground">{q.message}</div>
                  </div>
                </li>
              );
            })}
          </ul>
        </Panel>
        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">Improvement suggestions</h3>
          {r.suggestions.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No major issues found. Re-check once you tailor the resume to each job.
            </p>
          ) : (
            <ul className="space-y-3">
              {r.suggestions.map((s, i) => (
                <li key={i} className="text-sm">
                  <span
                    className={cn(
                      "mr-2 rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                      PRIORITY[s.priority],
                    )}
                  >
                    {s.priority}
                  </span>
                  <span className="font-medium">{s.category}.</span>{" "}
                  <span className="text-muted-foreground">{s.text}</span>
                </li>
              ))}
            </ul>
          )}
          <Link to="/builder" className="mt-4 inline-block text-sm text-teal-bright underline">
            Edit in Resume Builder →
          </Link>
        </Panel>
      </div>

      <Panel lift={false}>
        <h3 className="mb-2 font-display text-lg font-semibold">Limitations</h3>
        <ul className="ml-5 list-disc space-y-1 text-sm text-muted-foreground">
          {r.limitations.map((l, i) => (
            <li key={i}>{l}</li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
