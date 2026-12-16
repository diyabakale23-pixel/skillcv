import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { Loader2, Plus, Radar, Settings2, Sparkles, Trash2, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Loader, Page, PageHeader, Panel } from "@/components/skillcv/motion";
import {
  ConfirmDialog,
  EmptyState,
  ErrorNotice,
  Notice,
  PanelSkeleton,
  formatDateTime,
} from "@/components/skillcv/common";
import { SkillGapView } from "@/components/skillcv/SkillGapView";
import { SourceSelect, type Source } from "@/components/skillcv/SourceSelect";
import { useAuth } from "@/components/skillcv/AuthProvider";
import {
  api,
  errText,
  type LearningItem,
  type SkillGapResult,
  type SkillGapSummary,
} from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { seo } from "@/lib/seo";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/_app/skills")({
  head: () =>
    seo(
      "Skill Gap Analyzer",
      "Compare your skills with the skills a role needs and get a learning roadmap.",
    ),
  component: Skills,
});

const LEVELS = ["", "beginner", "intermediate", "advanced"];
const EXP = [
  ["", "Prefer not to say"],
  ["student", "Student / fresher"],
  ["entry", "Entry level (0–2 years)"],
  ["mid", "Mid level (2–5 years)"],
  ["senior", "Senior (5+ years)"],
] as const;
type Loaded = SkillGapSummary & { result: SkillGapResult };

function Skills() {
  const { user } = useAuth();
  const roles = useLoad(() => api.skillGap.roles());
  const resumes = useLoad(() => api.resumes.list());
  const uploads = useLoad(() => api.resumeUploads.list());
  const history = useLoad(() => api.skillGap.reports());
  const learning = useLoad(() => api.learning.list());
  const ai = useLoad(() => api.ai.status());

  const [role, setRole] = useState("");
  const [via, setVia] = useState<"resume" | "manual">("resume");
  const [source, setSource] = useState<Source>(null);
  const [manual, setManual] = useState<{ name: string; level: string }[]>([]);
  const [draft, setDraft] = useState("");
  const [level, setLevel] = useState("");
  const [jd, setJd] = useState("");
  const [mode, setMode] = useState<"ai" | "rules" | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [toDelete, setToDelete] = useState<SkillGapSummary | null>(null);
  const [deleting, setDeleting] = useState(false);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (ai.data && mode === null) setMode(ai.data.configured ? "ai" : "rules");
  }, [ai.data, mode]);
  const aiReady = !!ai.data?.configured;
  const effectiveMode = mode ?? "rules";

  const addSkill = (raw: string) => {
    const parts = raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    setManual((m) => {
      const n = [...m];
      for (const p of parts)
        if (n.length < 80 && !n.some((x) => x.name.toLowerCase() === p.toLowerCase()))
          n.push({ name: p.slice(0, 80), level: "" });
      return n;
    });
    setDraft("");
  };
  const hasSkills = via === "resume" ? !!source : manual.length > 0;
  const ready = role.trim().length > 0 && hasSkills && !running;

  async function analyze() {
    setRunning(true);
    setError("");
    try {
      const res = await api.skillGap.analyze({
        role: role.trim(),
        mode: effectiveMode,
        experience_level: level,
        job_description: jd.trim(),
        skills: via === "manual" ? manual : [],
        ...(via === "resume" && source
          ? source.kind === "resume"
            ? { resume_id: source.id }
            : { upload_id: source.id }
          : {}),
      });
      setLoaded(res);
      history.reload();
      setTimeout(
        () => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }),
        50,
      );
    } catch (e) {
      setError(errText(e, "The analysis failed."));
    } finally {
      setRunning(false);
    }
  }
  async function open(id: string) {
    try {
      setLoaded(await api.skillGap.report(id));
      setTimeout(
        () => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }),
        50,
      );
    } catch (e) {
      toast.error(errText(e, "Could not open that report."));
    }
  }
  async function remove() {
    if (!toDelete) return;
    setDeleting(true);
    try {
      await api.skillGap.remove(toDelete.id);
      if (loaded?.id === toDelete.id) setLoaded(null);
      toast.success("Report deleted.");
      setToDelete(null);
      history.reload();
    } catch (e) {
      toast.error(errText(e, "Could not delete."));
    } finally {
      setDeleting(false);
    }
  }
  const onLearning = (skill: string, r: string, p: LearningItem | null) =>
    learning.setData((list) => {
      const rest = (list ?? []).filter((l) => !(l.skill === skill && l.role === r));
      return p ? [p, ...rest] : rest;
    });

  const loadingLists = (resumes.loading && !resumes.data) || (uploads.loading && !uploads.data);
  return (
    <Page>
      <PageHeader
        title="Skill Gap Analyzer"
        sub="Tell us the role you want and the skills you have. We'll show what's missing and how to learn it."
      />
      {loadingLists ? (
        <PanelSkeleton rows={5} />
      ) : (
        <Panel lift={false} className="space-y-7">
          <section className="space-y-3">
            <h2 className="font-display text-lg font-semibold">
              <span className="mr-2 text-teal-bright">1</span>Your desired job role
            </h2>
            <Label htmlFor="sg-role" className="sr-only">
              Desired job role
            </Label>
            <Input
              id="sg-role"
              maxLength={160}
              placeholder="Type any role, e.g. Data Analyst"
              value={role}
              onChange={(e) => setRole(e.target.value)}
            />
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-muted-foreground">Suggestions (optional):</span>
              {user?.target_role && (
                <button
                  type="button"
                  onClick={() => setRole(user.target_role)}
                  className="rounded-full border border-teal-bright/50 px-2.5 py-1 text-teal-light hover:bg-navy"
                >
                  My preferred role: {user.target_role}
                </button>
              )}
              {(roles.data?.suggestions ?? []).map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setRole(s)}
                  className={cn(
                    "rounded-full border px-2.5 py-1 hover:border-teal-bright/60",
                    role === s && "border-teal-bright bg-navy text-teal-light",
                  )}
                >
                  {s}
                </button>
              ))}
            </div>
          </section>

          <section className="space-y-3">
            <h2 className="font-display text-lg font-semibold">
              <span className="mr-2 text-teal-bright">2</span>Your skills
            </h2>
            <div className="flex gap-2" role="tablist">
              {(
                [
                  ["resume", "From a resume"],
                  ["manual", "Enter manually"],
                ] as const
              ).map(([k, l]) => (
                <button
                  key={k}
                  role="tab"
                  aria-selected={via === k}
                  onClick={() => setVia(k)}
                  className={cn(
                    "rounded-md px-3 py-1.5 text-sm",
                    via === k
                      ? "bg-navy text-teal-light"
                      : "text-muted-foreground hover:bg-navy/50",
                  )}
                >
                  {l}
                </button>
              ))}
            </div>
            {via === "resume" ? (
              <>
                <Label htmlFor="sg-source" className="sr-only">
                  Resume
                </Label>
                <SourceSelect
                  id="sg-source"
                  resumes={resumes.data ?? []}
                  uploads={uploads.data ?? []}
                  value={source}
                  onChange={setSource}
                />
                <p className="text-xs text-muted-foreground">
                  Skills come from the resume's skills sections, project technologies, and skills
                  named in your experience text. Levels aren't assumed.
                </p>
              </>
            ) : (
              <div className="space-y-3">
                <div className="flex gap-2">
                  <Input
                    aria-label="Add a skill"
                    maxLength={80}
                    placeholder="Type a skill and press Enter (commas add several)"
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        addSkill(draft);
                      }
                    }}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => addSkill(draft)}
                    disabled={!draft.trim()}
                  >
                    <Plus /> Add
                  </Button>
                </div>
                {manual.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No skills added yet.</p>
                ) : (
                  <ul className="grid gap-2 sm:grid-cols-2">
                    {manual.map((m, i) => (
                      <li
                        key={m.name}
                        className="flex items-center gap-2 rounded-lg border bg-card/50 p-2 text-sm"
                      >
                        <span className="min-w-0 flex-1 truncate pl-1">{m.name}</span>
                        <select
                          aria-label={`Level for ${m.name}`}
                          className="h-8 rounded-md border bg-input px-1 text-xs"
                          value={m.level}
                          onChange={(e) =>
                            setManual((l) =>
                              l.map((x, j) => (j === i ? { ...x, level: e.target.value } : x)),
                            )
                          }
                        >
                          {LEVELS.map((l) => (
                            <option key={l} value={l}>
                              {l || "level (optional)"}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          aria-label={`Remove ${m.name}`}
                          onClick={() => setManual((l) => l.filter((_, j) => j !== i))}
                          className="text-muted-foreground hover:text-foreground"
                        >
                          <X className="h-4 w-4" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
                <p className="text-xs text-muted-foreground">
                  Only set a level if you're sure. Skills rated “beginner” are counted as needing
                  improvement.
                </p>
              </div>
            )}
          </section>

          <section className="grid gap-4 md:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="sg-exp">Experience level (optional)</Label>
              <select
                id="sg-exp"
                className="h-10 w-full rounded-md border bg-input px-3 text-sm"
                value={level}
                onChange={(e) => setLevel(e.target.value)}
              >
                {EXP.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sg-mode">Analysis method</Label>
              <select
                id="sg-mode"
                className="h-10 w-full rounded-md border bg-input px-3 text-sm"
                value={effectiveMode}
                onChange={(e) => setMode(e.target.value as "ai" | "rules")}
              >
                <option value="ai" disabled={!aiReady}>
                  AI analysis{aiReady ? "" : " (needs configuration)"}
                </option>
                <option value="rules">Rule-based (no AI)</option>
              </select>
            </div>
          </section>
          {ai.data && !aiReady && (
            <Notice tone="warn">
              <div className="flex gap-2">
                <Settings2 className="mt-0.5 h-4 w-4 shrink-0" />
                <div>
                  <b>AI analysis requires configuration.</b> {ai.data.message} Until then you can
                  use the rule-based analysis: it works for the common roles listed above, or for
                  any role if you paste a job description.
                </div>
              </div>
            </Notice>
          )}

          <details className="rounded-xl border p-4">
            <summary className="cursor-pointer text-sm font-medium">
              Add a job description (optional)
            </summary>
            <Textarea
              className="mt-3"
              aria-label="Job description"
              rows={6}
              maxLength={20000}
              placeholder="Paste a job description to base the required skills on it."
              value={jd}
              onChange={(e) => setJd(e.target.value)}
            />
          </details>

          <ErrorNotice message={error} />
          <div className="flex items-center gap-4">
            <Button variant="teal" size="lg" disabled={!ready} onClick={analyze}>
              {running ? (
                <Loader2 className="animate-spin" />
              ) : effectiveMode === "ai" ? (
                <Sparkles />
              ) : (
                <Radar />
              )}{" "}
              Analyze skill gap
            </Button>
            {running && (
              <Loader
                label={
                  effectiveMode === "ai"
                    ? "Asking the AI and comparing your skills…"
                    : "Comparing your skills…"
                }
              />
            )}
            {!ready && !running && (
              <span className="text-xs text-muted-foreground">
                Enter a role and your skills to continue.
              </span>
            )}
          </div>
        </Panel>
      )}

      <div ref={resultRef} className="mt-8 scroll-mt-6">
        {loaded && (
          <SkillGapView
            result={loaded.result}
            learning={learning.data ?? []}
            onLearningChange={onLearning}
          />
        )}
      </div>

      <h2 className="mb-3 mt-12 font-display text-xl font-semibold">Previous analyses</h2>
      {history.loading && !history.data ? (
        <PanelSkeleton />
      ) : history.error ? (
        <ErrorNotice message={history.error} onRetry={history.reload} />
      ) : !history.data?.length ? (
        <EmptyState icon={<Radar />} title="No analyses yet">
          Run your first analysis above. Results are saved so you can track progress over time.
        </EmptyState>
      ) : (
        <ul className="space-y-3">
          {history.data.map((h) => (
            <li
              key={h.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-panel p-4"
            >
              <div className="flex items-center gap-4">
                <div className="grid h-12 w-12 place-items-center rounded-full bg-navy font-display text-sm font-bold text-teal-bright">
                  {h.matchPercent}%
                </div>
                <div>
                  <div className="font-medium">{h.role}</div>
                  <div className="text-xs text-muted-foreground">
                    {h.matched} matched · {h.improve} to improve · {h.missing} missing ·{" "}
                    {h.mode === "ai" ? "AI" : "rule-based"} · {formatDateTime(h.createdAt)}
                  </div>
                </div>
              </div>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => open(h.id)}>
                  View
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setToDelete(h)}
                  aria-label={`Delete analysis for ${h.role}`}
                >
                  <Trash2 /> Delete
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {(learning.data?.length ?? 0) > 0 && (
        <>
          <h2 className="mb-3 mt-12 font-display text-xl font-semibold">My learning progress</h2>
          <Panel lift={false}>
            <ul className="divide-y divide-border/50">
              {learning.data!.map((l) => (
                <li
                  key={l.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm"
                >
                  <span>
                    <b>{l.skill}</b>{" "}
                    <span className="text-muted-foreground">for {l.role || "your goal"}</span>
                  </span>
                  <span className="flex items-center gap-3">
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                        l.status === "completed"
                          ? "bg-success/15 text-success"
                          : "bg-warning/15 text-warning",
                      )}
                    >
                      {l.status === "completed" ? "Completed" : "In progress"}
                    </span>
                    <button
                      type="button"
                      aria-label={`Stop tracking ${l.skill}`}
                      className="text-muted-foreground hover:text-foreground"
                      onClick={() =>
                        api.learning
                          .remove(l.id)
                          .then(() => onLearning(l.skill, l.role, null))
                          .catch((e) => toast.error(errText(e, "Could not remove.")))
                      }
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-muted-foreground">
              To count a finished skill in your match, add it to your resume and run a new analysis.{" "}
              <Link to="/builder" className="text-teal-bright underline">
                Open the builder
              </Link>
            </p>
          </Panel>
        </>
      )}
      <ConfirmDialog
        open={!!toDelete}
        onOpenChange={(o) => !o && setToDelete(null)}
        busy={deleting}
        title="Delete this analysis?"
        description="The saved report will be permanently removed. Your learning progress is kept."
        onConfirm={remove}
      />
    </Page>
  );
}
