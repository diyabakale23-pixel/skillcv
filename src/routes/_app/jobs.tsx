import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import { Briefcase, ExternalLink, Gauge, Loader2, Pencil, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Page, PageHeader, Panel } from "@/components/skillcv/motion";
import {
  ConfirmDialog,
  EmptyState,
  ErrorNotice,
  PanelSkeleton,
  formatDate,
  formatDateTime,
} from "@/components/skillcv/common";
import { api, errText, type AtsSummary, type JobItem } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { isUrl } from "@/lib/resume";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/_app/jobs")({
  head: () =>
    seo("Job Tracker", "Save job descriptions and link them to your resumes and ATS reports."),
  component: Jobs,
});

const STATUS = [
  ["saved", "Saved"],
  ["applied", "Applied"],
  ["interview", "Interview"],
  ["offer", "Offer"],
  ["rejected", "Rejected"],
] as const;
const blank = { title: "", company: "", url: "", description: "", status: "saved", resume_id: "" };
type Form = typeof blank;

function Jobs() {
  const jobs = useLoad(() => api.jobs.list());
  const resumes = useLoad(() => api.resumes.list());
  const [editing, setEditing] = useState<{ id: string | null; form: Form } | null>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [detail, setDetail] = useState<(JobItem & { reports: AtsSummary[] }) | null>(null);
  const [toDelete, setToDelete] = useState<JobItem | null>(null);
  const [deleting, setDeleting] = useState(false);

  const openEdit = async (j: JobItem) => {
    try {
      const full = await api.jobs.get(j.id);
      setEditing({
        id: j.id,
        form: {
          title: full.title,
          company: full.company,
          url: full.url,
          description: full.description ?? "",
          status: full.status,
          resume_id: full.resumeId ?? "",
        },
      });
      setError("");
    } catch (e) {
      toast.error(errText(e, "Could not open the job."));
    }
  };
  const save = async () => {
    if (!editing) return;
    const f = editing.form;
    if (!f.title.trim()) return setError("Enter the job title.");
    if (!f.description.trim()) return setError("Paste the job description.");
    if (f.url.trim() && !isUrl(f.url.trim()))
      return setError("The job link must start with http:// or https://.");
    setSaving(true);
    setError("");
    const body = {
      title: f.title,
      company: f.company,
      url: f.url,
      description: f.description,
      status: f.status,
      resume_id: f.resume_id || null,
    };
    try {
      if (editing.id) await api.jobs.update(editing.id, body);
      else await api.jobs.create(body);
      toast.success("Job saved.");
      setEditing(null);
      jobs.reload();
    } catch (e) {
      setError(errText(e, "Could not save the job."));
    } finally {
      setSaving(false);
    }
  };
  const remove = async () => {
    if (!toDelete) return;
    setDeleting(true);
    try {
      await api.jobs.remove(toDelete.id);
      toast.success("Job deleted. Its ATS reports are kept.");
      setToDelete(null);
      jobs.reload();
    } catch (e) {
      toast.error(errText(e, "Could not delete."));
    } finally {
      setDeleting(false);
    }
  };
  const set = (k: keyof Form, v: string) =>
    setEditing((s) => (s ? { ...s, form: { ...s.form, [k]: v } } : s));
  const resumeName = (id: string | null) => resumes.data?.find((r) => r.id === id)?.label;

  return (
    <Page>
      <PageHeader
        title="Job Tracker"
        sub="Save job descriptions, link a resume, and see the ATS reports for each."
        action={
          <Button
            variant="teal"
            onClick={() => {
              setEditing({ id: null, form: blank });
              setError("");
            }}
          >
            <Plus /> Add a job
          </Button>
        }
      />
      {jobs.loading && !jobs.data ? (
        <PanelSkeleton rows={4} />
      ) : jobs.error ? (
        <ErrorNotice message={jobs.error} onRetry={jobs.reload} />
      ) : !jobs.data?.length ? (
        <EmptyState
          icon={<Briefcase />}
          title="No jobs saved yet"
          action={
            <Button variant="teal" onClick={() => setEditing({ id: null, form: blank })}>
              <Plus /> Save your first job
            </Button>
          }
        >
          Paste a job description you're interested in. You can then check your resume against it
          and keep every report together.
        </EmptyState>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {jobs.data.map((j) => (
            <Panel key={j.id} lift={false} className="flex flex-col">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h3 className="truncate font-display text-lg font-semibold">{j.title}</h3>
                  <p className="truncate text-sm text-muted-foreground">
                    {j.company || "Company not set"}
                  </p>
                </div>
                <span className="shrink-0 rounded-full bg-navy px-2.5 py-1 text-xs text-teal-light">
                  {STATUS.find((s) => s[0] === j.status)?.[1] ?? j.status}
                </span>
              </div>
              <p className="mt-2 text-xs text-muted-foreground">
                Saved {formatDate(j.createdAt)}
                {j.resumeId && <> · Resume: {resumeName(j.resumeId) ?? "linked"}</>}
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button asChild size="sm" variant="teal">
                  <Link to="/ats" search={{ job: j.id }}>
                    <Gauge /> Check ATS
                  </Link>
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    api.jobs
                      .get(j.id)
                      .then(setDetail)
                      .catch((e) => toast.error(errText(e, "Could not load reports.")))
                  }
                >
                  Reports
                </Button>
                <Button size="sm" variant="outline" onClick={() => openEdit(j)}>
                  <Pencil /> Edit
                </Button>
                {j.url && (
                  <Button asChild size="sm" variant="ghost">
                    <a href={j.url} target="_blank" rel="noopener noreferrer">
                      <ExternalLink /> Posting
                    </a>
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setToDelete(j)}
                  aria-label={`Delete ${j.title}`}
                >
                  <Trash2 />
                </Button>
              </div>
            </Panel>
          ))}
        </div>
      )}

      <Dialog open={!!editing} onOpenChange={(o) => !o && !saving && setEditing(null)}>
        <DialogContent className="max-h-[92vh] max-w-2xl overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{editing?.id ? "Edit job" : "Add a job"}</DialogTitle>
            <DialogDescription>Only the title and description are required.</DialogDescription>
          </DialogHeader>
          {editing && (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="j-title">Job title</Label>
                  <Input
                    id="j-title"
                    maxLength={160}
                    value={editing.form.title}
                    onChange={(e) => set("title", e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="j-co">Company</Label>
                  <Input
                    id="j-co"
                    maxLength={160}
                    value={editing.form.company}
                    onChange={(e) => set("company", e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="j-url">Link to the posting</Label>
                  <Input
                    id="j-url"
                    inputMode="url"
                    placeholder="https://…"
                    maxLength={2048}
                    value={editing.form.url}
                    onChange={(e) => set("url", e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="j-st">Status</Label>
                  <select
                    id="j-st"
                    className="h-10 w-full rounded-md border bg-input px-3 text-sm"
                    value={editing.form.status}
                    onChange={(e) => set("status", e.target.value)}
                  >
                    {STATUS.map(([v, l]) => (
                      <option key={v} value={v}>
                        {l}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="j-res">Resume used for this job</Label>
                  <select
                    id="j-res"
                    className="h-10 w-full rounded-md border bg-input px-3 text-sm"
                    value={editing.form.resume_id}
                    onChange={(e) => set("resume_id", e.target.value)}
                  >
                    <option value="">None selected</option>
                    {(resumes.data ?? []).map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="j-desc">Job description</Label>
                <Textarea
                  id="j-desc"
                  rows={9}
                  maxLength={20000}
                  value={editing.form.description}
                  onChange={(e) => set("description", e.target.value)}
                />
              </div>
              <ErrorNotice message={error} />
              <div className="flex justify-end gap-3">
                <Button variant="outline" onClick={() => setEditing(null)} disabled={saving}>
                  Cancel
                </Button>
                <Button variant="teal" onClick={save} disabled={saving}>
                  {saving && <Loader2 className="animate-spin" />} Save job
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      <Dialog open={!!detail} onOpenChange={(o) => !o && setDetail(null)}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>ATS reports for “{detail?.title}”</DialogTitle>
            <DialogDescription>Every check you ran against this job.</DialogDescription>
          </DialogHeader>
          {detail &&
            (detail.reports.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                No reports yet. Use “Check ATS” on the job card.
              </p>
            ) : (
              <ul className="space-y-2">
                {detail.reports.map((r) => (
                  <li
                    key={r.id}
                    className="flex items-center justify-between rounded-lg border p-3 text-sm"
                  >
                    <div>
                      <div className="font-medium">Score {r.score}/100</div>
                      <div className="text-xs text-muted-foreground">
                        {r.resumeLabel || "Deleted resume"} · {formatDateTime(r.createdAt)}
                      </div>
                    </div>
                    <Button asChild size="sm" variant="outline">
                      <Link to="/ats" search={{ report: r.id }}>
                        Open
                      </Link>
                    </Button>
                  </li>
                ))}
              </ul>
            ))}
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={!!toDelete}
        onOpenChange={(o) => !o && setToDelete(null)}
        busy={deleting}
        title="Delete this job?"
        description={
          <>
            “{toDelete?.title}” will be removed from your tracker. Reports you generated for it are
            kept.
          </>
        }
        onConfirm={remove}
      />
    </Page>
  );
}
