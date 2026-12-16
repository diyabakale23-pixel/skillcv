import { useState } from "react";
import { BookOpen, ExternalLink, Lightbulb, Sparkles, Target } from "lucide-react";
import { toast } from "sonner";
import { Textarea } from "@/components/ui/textarea";
import { AtsRing, Panel } from "./motion";
import { Notice } from "./common";
import {
  api,
  errText,
  type Importance,
  type LearningItem,
  type RoadmapItem,
  type SkillGapResult,
} from "@/lib/api";
import { cn } from "@/lib/utils";

const IMP: Record<Importance, { label: string; cls: string }> = {
  critical: { label: "Critical", cls: "bg-destructive/15 text-destructive" },
  important: { label: "Important", cls: "bg-warning/15 text-warning" },
  nice: { label: "Nice to have", cls: "bg-navy text-muted-foreground" },
};
const ST = {
  matched: "bg-success/15 text-success",
  improve: "bg-warning/15 text-warning",
  missing: "bg-destructive/15 text-destructive",
} as const;
const ST_LABEL = { matched: "You have this", improve: "To improve", missing: "Missing" } as const;

function Stacked({ a, b, c }: { a: number; b: number; c: number }) {
  const total = a + b + c || 1;
  return (
    <div>
      <div
        className="flex h-4 overflow-hidden rounded-full bg-navy"
        role="img"
        aria-label={`${a} matched, ${b} to improve, ${c} missing`}
      >
        <div className="bg-success transition-all" style={{ width: `${(100 * a) / total}%` }} />
        <div className="bg-warning transition-all" style={{ width: `${(100 * b) / total}%` }} />
        <div className="bg-destructive transition-all" style={{ width: `${(100 * c) / total}%` }} />
      </div>
      <div className="mt-2 flex flex-wrap gap-4 text-xs text-muted-foreground">
        <span>
          <i className="mr-1 inline-block h-2 w-2 rounded-full bg-success" />
          Matched {a}
        </span>
        <span>
          <i className="mr-1 inline-block h-2 w-2 rounded-full bg-warning" />
          To improve {b}
        </span>
        <span>
          <i className="mr-1 inline-block h-2 w-2 rounded-full bg-destructive" />
          Missing {c}
        </span>
      </div>
    </div>
  );
}

function RoadmapCard({
  item,
  role,
  progress,
  onSaved,
}: {
  item: RoadmapItem;
  role: string;
  progress: LearningItem | undefined;
  onSaved: (p: LearningItem | null, skill: string) => void;
}) {
  const [notes, setNotes] = useState(progress?.notes ?? "");
  const [busy, setBusy] = useState(false);
  const status = progress?.status ?? "none";
  const done = new Set(progress?.doneItems ?? []);
  const imp = IMP[item.importance];
  const save = async (next: {
    status?: "in_progress" | "completed";
    done?: string[];
    notes?: string;
  }) => {
    setBusy(true);
    try {
      const p = await api.learning.save({
        skill: item.skill,
        role,
        status: next.status ?? progress?.status ?? "in_progress",
        done_items: next.done ?? progress?.doneItems ?? [],
        notes: next.notes ?? notes,
      });
      onSaved(p, item.skill);
    } catch (e) {
      toast.error(errText(e, "Could not save your progress."));
    } finally {
      setBusy(false);
    }
  };
  const clear = async () => {
    if (!progress) return;
    setBusy(true);
    try {
      await api.learning.remove(progress.id);
      onSaved(null, item.skill);
      setNotes("");
    } catch (e) {
      toast.error(errText(e, "Could not update."));
    } finally {
      setBusy(false);
    }
  };
  const toggle = (it: string) => {
    const n = new Set(done);
    if (n.has(it)) n.delete(it);
    else n.add(it);
    void save({ done: [...n] });
  };
  const checklist = (title: string, items: string[]) =>
    items.length > 0 && (
      <div>
        <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          {title}
        </div>
        <ul className="space-y-1">
          {items.map((t) => (
            <li key={t}>
              <label className="flex cursor-pointer items-start gap-2 text-sm">
                <input
                  type="checkbox"
                  disabled={busy}
                  className="mt-1 h-4 w-4 accent-teal-bright"
                  checked={done.has(t)}
                  onChange={() => toggle(t)}
                />
                <span className={cn(done.has(t) && "text-muted-foreground line-through")}>{t}</span>
              </label>
            </li>
          ))}
        </ul>
      </div>
    );
  return (
    <div className="rounded-xl border bg-card/50 p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="grid h-7 w-7 place-items-center rounded-full bg-navy text-sm font-bold text-teal-bright">
          {item.priority}
        </span>
        <h4 className="font-display text-lg font-semibold">{item.skill}</h4>
        <span
          className={cn("rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase", imp.cls)}
        >
          {imp.label}
        </span>
        <span
          className={cn(
            "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
            ST[item.status],
          )}
        >
          {ST_LABEL[item.status]}
        </span>
        {item.source === "ai" && (
          <span className="inline-flex items-center gap-1 rounded-full bg-navy px-2 py-0.5 text-[10px] text-teal-light">
            <Sparkles className="h-3 w-3" />
            AI guide
          </span>
        )}
      </div>
      {item.alternatives.length > 0 && (
        <p className="mt-1 text-xs text-muted-foreground">
          Any of these counts: {item.skill}, {item.alternatives.join(", ")}
        </p>
      )}
      {item.source === "none" ? (
        <p className="mt-3 text-sm text-muted-foreground">
          There is no built-in learning guide for this skill. Run the analysis with AI enabled for a
          tailored roadmap, or start from the official documentation of {item.skill}.
        </p>
      ) : (
        <div className="mt-3 grid gap-4 md:grid-cols-2">
          {item.why && (
            <div className="md:col-span-2">
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                Why it matters
              </div>
              <p className="text-sm">{item.why}</p>
            </div>
          )}
          {checklist("Topics to learn", item.topics)}
          {checklist("Practice exercises", item.exercises)}
          {item.project && (
            <div className="md:col-span-2 rounded-lg bg-navy/50 p-3 text-sm">
              <Lightbulb className="mr-2 inline h-4 w-4 text-teal-bright" />
              <b>Small project:</b> {item.project}
            </div>
          )}
          {item.resources.length > 0 && (
            <div className="md:col-span-2">
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                Resources
              </div>
              <ul className="space-y-1 text-sm">
                {item.resources.map((r) => (
                  <li key={r.title}>
                    {r.url ? (
                      <a
                        href={r.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-teal-bright underline"
                      >
                        {r.title}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    ) : (
                      <span>
                        {r.title}
                        {r.type ? ` (${r.type})` : ""}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-3 border-t pt-4">
        <label className="text-sm" htmlFor={`prog-${item.skill}`}>
          My progress:
        </label>
        <select
          id={`prog-${item.skill}`}
          disabled={busy}
          className="h-9 rounded-md border bg-input px-2 text-sm"
          value={status}
          onChange={(e) =>
            e.target.value === "none"
              ? void clear()
              : void save({ status: e.target.value as "in_progress" | "completed" })
          }
        >
          <option value="none">Not started</option>
          <option value="in_progress">In progress</option>
          <option value="completed">Completed</option>
        </select>
        {progress && (
          <Textarea
            aria-label={`Notes for ${item.skill}`}
            rows={1}
            className="min-h-9 flex-1"
            placeholder="Notes (optional)"
            value={notes}
            maxLength={2000}
            onChange={(e) => setNotes(e.target.value)}
            onBlur={() => {
              if (notes !== progress.notes) void save({ notes });
            }}
          />
        )}
      </div>
    </div>
  );
}

export function SkillGapView({
  result: r,
  learning,
  onLearningChange,
}: {
  result: SkillGapResult;
  learning: LearningItem[];
  onLearningChange: (skill: string, role: string, p: LearningItem | null) => void;
}) {
  const impBreak = (["critical", "important", "nice"] as Importance[])
    .map((k) => {
      const all = r.required.filter((x) => x.importance === k);
      return { k, total: all.length, have: all.filter((x) => x.status === "matched").length };
    })
    .filter((x) => x.total);
  return (
    <div className="space-y-6">
      <Panel lift={false} className="grid items-center gap-8 md:grid-cols-[auto_1fr]">
        <AtsRing score={r.match_percent} size={190} caption="skill match" />
        <div className="space-y-3">
          <h2 className="font-display text-2xl font-semibold">Skill gap for “{r.role}”</h2>
          <div className="flex flex-wrap gap-2 text-xs">
            <span
              className={cn(
                "rounded-full px-2.5 py-1 font-semibold",
                r.mode === "ai" ? "bg-navy text-teal-light" : "bg-warning/15 text-warning",
              )}
            >
              {r.mode === "ai" ? "AI-generated requirements" : "Rule-based analysis (no AI)"}
            </span>
            {r.experience_level && (
              <span className="rounded-full bg-navy px-2.5 py-1">Level: {r.experience_level}</span>
            )}
          </div>
          <p className="text-sm text-muted-foreground">{r.method}</p>
          <p className="text-xs text-muted-foreground">{r.scoring}</p>
          <Stacked a={r.matched.length} b={r.improve.length} c={r.missing.length} />
        </div>
      </Panel>
      {r.notes.length > 0 && (
        <Notice>
          {r.notes.map((n, i) => (
            <p key={i}>{n}</p>
          ))}
        </Notice>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">Coverage by importance</h3>
          <div className="space-y-3">
            {impBreak.map((x) => (
              <div key={x.k}>
                <div className="mb-1 flex justify-between text-sm">
                  <span>{IMP[x.k].label} skills</span>
                  <span className="text-muted-foreground">
                    {x.have} of {x.total}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-navy">
                  <div
                    className="h-full rounded-full bg-teal-gradient transition-all"
                    style={{ width: `${(100 * x.have) / x.total}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Panel>
        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">
            Skills you listed ({r.existing_skills.length})
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {r.existing_skills.map((s) => {
              const lvl = r.levels[s.toLowerCase()];
              return (
                <span key={s} className="rounded-full bg-navy px-2.5 py-1 text-xs">
                  {s}
                  {lvl && <span className="ml-1 text-muted-foreground">· {lvl}</span>}
                </span>
              );
            })}
          </div>
          <p className="mt-3 text-xs text-muted-foreground">
            Levels appear only where you chose one. Nothing is assumed.
          </p>
        </Panel>
      </div>

      <Panel lift={false}>
        <h3 className="mb-3 font-display text-lg font-semibold">Required skills vs. yours</h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[32rem] text-sm">
            <thead>
              <tr className="border-b text-left text-xs uppercase tracking-wide text-muted-foreground">
                <th className="py-2 pr-3">Skill</th>
                <th className="pr-3">Importance</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {r.required.map((x) => (
                <tr key={x.skill} className="border-b border-border/50">
                  <td className="py-2 pr-3 font-medium">
                    {x.skill}
                    {x.matched_with && x.matched_with.toLowerCase() !== x.skill.toLowerCase() && (
                      <span className="ml-1 text-xs text-muted-foreground">
                        (you have {x.matched_with})
                      </span>
                    )}
                  </td>
                  <td className="pr-3">
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                        IMP[x.importance].cls,
                      )}
                    >
                      {IMP[x.importance].label}
                    </span>
                  </td>
                  <td>
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                        ST[x.status],
                      )}
                    >
                      {ST_LABEL[x.status]}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {r.recommended.length > 0 && (
        <Panel lift={false}>
          <h3 className="mb-2 font-display text-lg font-semibold">Recommended extras</h3>
          <p className="mb-3 text-sm text-muted-foreground">
            Nice-to-have skills for this role that you don't list yet.
          </p>
          <div className="flex flex-wrap gap-1.5">
            {r.recommended.map((x) => (
              <span key={x.skill} className="rounded-full bg-navy px-2.5 py-1 text-xs">
                {x.skill}
              </span>
            ))}
          </div>
        </Panel>
      )}

      {r.plan && (
        <Panel lift={false}>
          <h3 className="mb-2 flex items-center gap-2 font-display text-lg font-semibold">
            <Sparkles className="h-5 w-5 text-teal-bright" />
            Your AI learning plan
          </h3>
          <p className="mb-4 text-sm text-muted-foreground">{r.plan.summary}</p>
          <ol className="space-y-3">
            {r.plan.steps.map((s, i) => (
              <li key={i} className="rounded-lg border bg-card/50 p-4 text-sm">
                <div className="font-semibold">
                  <span className="mr-2 text-teal-bright">{i + 1}.</span>
                  {s.focus}
                </div>
                {s.skills.length > 0 && (
                  <div className="mt-1 text-xs text-muted-foreground">
                    Skills: {s.skills.join(", ")}
                  </div>
                )}
                <ul className="ml-5 mt-2 list-disc space-y-0.5">
                  {s.activities.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
                {s.outcome && (
                  <div className="mt-2 text-muted-foreground">Outcome: {s.outcome}</div>
                )}
              </li>
            ))}
          </ol>
        </Panel>
      )}

      <div>
        <h3 className="mb-1 flex items-center gap-2 font-display text-xl font-semibold">
          <Target className="h-5 w-5 text-teal-bright" />
          Learning priority & roadmap
        </h3>
        <p className="mb-4 text-sm text-muted-foreground">
          Ordered by importance for this role. Tick topics and set your progress yourself. It is
          saved to your account and never changes your match score on its own.{" "}
          <BookOpen className="mx-1 inline h-3.5 w-3.5" />
          Re-run the analysis after you've learned something.
        </p>
        {r.roadmap.length === 0 ? (
          <Notice>
            You already cover every required skill for this role. Nothing to learn here.
          </Notice>
        ) : (
          <div className="space-y-4">
            {r.roadmap.map((item) => (
              <RoadmapCard
                key={item.skill}
                item={item}
                role={r.role}
                progress={learning.find((l) => l.skill === item.skill && l.role === r.role)}
                onSaved={(p, skill) => onLearningChange(skill, r.role, p)}
              />
            ))}
          </div>
        )}
      </div>

      {r.suggested_projects.length > 0 && (
        <Panel lift={false}>
          <h3 className="mb-3 font-display text-lg font-semibold">
            Suggested projects to close the gaps
          </h3>
          <ul className="space-y-2 text-sm">
            {r.suggested_projects.map((p) => (
              <li key={p.skill}>
                <b className="text-teal-light">{p.skill}:</b> {p.idea}
              </li>
            ))}
          </ul>
        </Panel>
      )}
    </div>
  );
}
