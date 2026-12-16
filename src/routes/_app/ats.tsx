import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { Gauge, Loader2, Trash2 } from "lucide-react";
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
  PanelSkeleton,
  formatDateTime,
} from "@/components/skillcv/common";
import { AtsReportView } from "@/components/skillcv/AtsReportView";
import {
  SourceSelect,
  parseSource,
  sourceKey,
  type Source,
} from "@/components/skillcv/SourceSelect";
import { api, errText, type AtsReport, type AtsSummary } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { seo } from "@/lib/seo";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/_app/ats")({
  validateSearch: (s: Record<string, unknown>): { job?: string; report?: string } => {
    const job = s["job"],
      report = s["report"];
    return {
      ...(typeof job === "string" ? { job } : {}),
      ...(typeof report === "string" ? { report } : {}),
    };
  },
  head: () => seo("ATS Checker", "Check your resume against a real job description."),
  component: Ats,
});

const words = (t: string) => (t.trim() ? t.trim().split(/\s+/).length : 0);

function Ats() {
  const search = Route.useSearch();
  const resumes = useLoad(() => api.resumes.list());
  const uploads = useLoad(() => api.resumeUploads.list());
  const jobs = useLoad(() => api.jobs.list());
  const history = useLoad(() => api.ats.reports());
  const [source, setSource] = useState<Source>(null);
  const [jd, setJd] = useState("");
  const [jobId, setJobId] = useState("");
  const [title, setTitle] = useState("");
  const [saveJob, setSaveJob] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<AtsReport | null>(null);
  const [toDelete, setToDelete] = useState<AtsSummary | null>(null);
  const [deleting, setDeleting] = useState(false);
  const resultRef = useRef<HTMLDivElement>(null);

  const pickJob = (id: string) => {
    setJobId(id);
    if (!id) return;
    api.jobs
      .get(id)
      .then((j) => {
        setJd(j.description ?? "");
        setTitle(j.title);
        if (j.resumeId && !source) setSource({ kind: "resume", id: j.resumeId });
      })
      .catch((e) => toast.error(errText(e, "Could not load that job.")));
  };
  useEffect(() => {
    if (search.job) pickJob(search.job); /* eslint-disable-next-line react-hooks/exhaustive-deps */
  }, [search.job]);
  useEffect(() => {
    if (search.report) openReport(search.report);
  }, [search.report]);

  const suggestedTitle =
    source?.kind === "resume"
      ? (resumes.data?.find((r) => r.id === source.id)?.targetRole ?? "")
      : "";
  const ready = !!source && words(jd) > 0 && title.trim().length > 0 && !running;

  async function analyze() {
    if (!source) return;
    setRunning(true);
    setError("");
    try {
      let job_description_id = jobId || undefined;
      if (saveJob && !jobId) {
        const j = await api.jobs.create({
          title: title.trim(),
          company: "",
          url: "",
          description: jd.trim(),
          status: "saved",
          resume_id: source.kind === "resume" ? source.id : null,
        });
        job_description_id = j.id;
        setJobId(j.id);
        jobs.reload();
      }
      const rep = await api.ats.analyze({
        ...(source.kind === "resume" ? { resume_id: source.id } : { upload_id: source.id }),
        job_description: jd.trim(),
        job_title: title.trim(),
        ...(job_description_id ? { job_description_id } : {}),
      });
      setReport(rep);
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
  async function openReport(id: string) {
    try {
      setReport(await api.ats.report(id));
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
      await api.ats.remove(toDelete.id);
      if (report?.id === toDelete.id) setReport(null);
      toast.success("Report deleted.");
      setToDelete(null);
      history.reload();
    } catch (e) {
      toast.error(errText(e, "Could not delete the report."));
    } finally {
      setDeleting(false);
    }
  }

  const loadingLists = (resumes.loading && !resumes.data) || (uploads.loading && !uploads.data);
  return (
    <Page>
      <PageHeader
        title="ATS Resume Checker"
        sub="Compare a real resume with a real job description. The score is calculated from transparent rules, not AI."
      />
      {loadingLists ? (
        <PanelSkeleton rows={5} />
      ) : (
        <Panel lift={false} className="space-y-6">
          <section className="space-y-2">
            <h2 className="font-display text-lg font-semibold">
              <span className="mr-2 text-teal-bright">1</span>Choose a resume
            </h2>
            <Label htmlFor="ats-source" className="sr-only">
              Resume
            </Label>
            <SourceSelect
              id="ats-source"
              resumes={resumes.data ?? []}
              uploads={uploads.data ?? []}
              value={source}
              onChange={(s) => {
                setSource(s);
                setError("");
              }}
            />
          </section>

          <section className="space-y-3">
            <h2 className="font-display text-lg font-semibold">
              <span className="mr-2 text-teal-bright">2</span>Paste the job description
            </h2>
            {(jobs.data?.length ?? 0) > 0 && (
              <div className="space-y-1.5">
                <Label htmlFor="ats-job">Or use one from your Job Tracker</Label>
                <select
                  id="ats-job"
                  className="h-10 w-full rounded-md border bg-input px-3 text-sm"
                  value={jobId}
                  onChange={(e) => pickJob(e.target.value)}
                >
                  <option value="">Select a saved job…</option>
                  {jobs.data!.map((j) => (
                    <option key={j.id} value={j.id}>
                      {j.title}
                      {j.company ? ` — ${j.company}` : ""}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <Textarea
              aria-label="Job description"
              rows={9}
              maxLength={20000}
              placeholder="Paste the complete job description here, including responsibilities and requirements."
              value={jd}
              onChange={(e) => {
                setJd(e.target.value);
                if (jobId) setJobId("");
              }}
            />
            <div className="text-xs text-muted-foreground">
              {words(jd)} words{" "}
              {words(jd) > 0 &&
                words(jd) < 25 &&
                "· at least 25 words are needed for a meaningful analysis"}
            </div>
          </section>

          <section className="space-y-2">
            <h2 className="font-display text-lg font-semibold">
              <span className="mr-2 text-teal-bright">3</span>Confirm the target job title
            </h2>
            <Label htmlFor="ats-title" className="sr-only">
              Target job title
            </Label>
            <Input
              id="ats-title"
              maxLength={160}
              placeholder="e.g. Python Developer"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            {suggestedTitle && !title && (
              <button
                type="button"
                className="text-xs text-teal-bright underline"
                onClick={() => setTitle(suggestedTitle)}
              >
                Use “{suggestedTitle}” from this resume
              </button>
            )}
            {!jobId && (
              <label className="flex items-center gap-2 pt-1 text-sm text-muted-foreground">
                <input
                  type="checkbox"
                  className="h-4 w-4 accent-teal-bright"
                  checked={saveJob}
                  onChange={(e) => setSaveJob(e.target.checked)}
                />{" "}
                Also save this job description to my Job Tracker
              </label>
            )}
          </section>

          <ErrorNotice message={error} />
          <div className="flex items-center gap-4">
            <Button variant="teal" size="lg" disabled={!ready} onClick={analyze}>
              {running ? <Loader2 className="animate-spin" /> : <Gauge />} Analyze resume
            </Button>
            {running && <Loader label="Analyzing your resume…" />}
            {!ready && !running && (
              <span className="text-xs text-muted-foreground">
                Choose a resume, paste a job description and enter a title to continue.
              </span>
            )}
          </div>
        </Panel>
      )}

      <div ref={resultRef} className="mt-8 scroll-mt-6">
        {report && <AtsReportView report={report} />}
      </div>

      <h2 className="mb-3 mt-12 font-display text-xl font-semibold">Saved reports</h2>
      {history.loading && !history.data ? (
        <PanelSkeleton />
      ) : history.error ? (
        <ErrorNotice message={history.error} onRetry={history.reload} />
      ) : !history.data?.length ? (
        <EmptyState icon={<Gauge />} title="No reports yet">
          Your analyses are saved here automatically so you can compare how edits change your score.
        </EmptyState>
      ) : (
        <ul className="space-y-3">
          {history.data.map((h) => (
            <li
              key={h.id}
              className={cn(
                "flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-panel p-4",
                report?.id === h.id && "border-teal-bright/60",
              )}
            >
              <div className="flex items-center gap-4">
                <div className="grid h-12 w-12 place-items-center rounded-full bg-navy font-display text-lg font-bold text-teal-bright">
                  {h.score}
                </div>
                <div>
                  <div className="font-medium">{h.jobTitle}</div>
                  <div className="text-xs text-muted-foreground">
                    {h.resumeLabel || "Deleted resume"} · {formatDateTime(h.createdAt)}
                  </div>
                </div>
              </div>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => openReport(h.id)}>
                  View
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setToDelete(h)}
                  aria-label={`Delete report for ${h.jobTitle}`}
                >
                  <Trash2 /> Delete
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
      <ConfirmDialog
        open={!!toDelete}
        onOpenChange={(o) => !o && setToDelete(null)}
        busy={deleting}
        title="Delete this report?"
        description="The saved analysis will be permanently removed. Your resume is not affected."
        onConfirm={remove}
      />
    </Page>
  );
}
