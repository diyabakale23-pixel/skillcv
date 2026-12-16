import { createFileRoute, Link } from "@tanstack/react-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  Copy,
  Download,
  FileText,
  History,
  Loader2,
  Plus,
  Save,
  Trash2,
  Upload,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Page, PageHeader, Panel } from "@/components/skillcv/motion";
import {
  ConfirmDialog,
  EmptyState,
  ErrorNotice,
  Notice,
  PanelSkeleton,
} from "@/components/skillcv/common";
import { ResumeForm } from "@/components/skillcv/ResumeForm";
import { ResumePreview } from "@/components/skillcv/ResumePreview";
import { ResumeCertifications } from "@/components/skillcv/ResumeCertifications";
import { VersionsDialog } from "@/components/skillcv/VersionsDialog";
import { useDocuments } from "@/components/skillcv/DocumentsProvider";
import { api, errText, saveBlob, type ResumeRecord } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import {
  completion,
  emptyContent,
  isBlank,
  normalizeContent,
  validateContent,
  withDocumentCertifications,
  type ResumeContent,
} from "@/lib/resume";
import { useCustomTemplates } from "@/lib/custom-templates";
import { TEMPLATES, templateById, type TemplateId } from "@/lib/templates";
import { seo } from "@/lib/seo";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/_app/builder")({
  head: () => seo("Resume Builder", "Build and save resumes for different job roles."),
  component: Builder,
});

interface Draft {
  id: string | null;
  label: string;
  targetRole: string;
  template: TemplateId;
  content: ResumeContent;
}
const blankDraft = (): Draft => ({
  id: null,
  label: "",
  targetRole: "",
  template: "classic",
  content: emptyContent(),
});
const fromRecord = (r: ResumeRecord): Draft => ({
  id: r.id,
  label: r.label,
  targetRole: r.targetRole,
  template: r.template,
  content: normalizeContent(r.content),
});
const snapshot = (d: Draft) =>
  JSON.stringify({ l: d.label, t: d.targetRole, tp: d.template, c: d.content });

function Builder() {
  const { certifications } = useDocuments();
  const list = useLoad(() => api.resumes.list());
  const { defs: customTemplates } = useCustomTemplates();
  const [draft, setDraft] = useState<Draft>(blankDraft);
  const [saved, setSaved] = useState(() => snapshot(blankDraft()));
  const [initialised, setInitialised] = useState(false);
  const [tab, setTab] = useState<"edit" | "preview">("edit");
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState<"" | "pdf" | "docx">("");
  const [showErrors, setShowErrors] = useState(false);
  const [versionsOpen, setVersionsOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [pendingSwitch, setPendingSwitch] = useState<string | "new" | null>(null);
  const [busy, setBusy] = useState(false);

  const dirty = snapshot(draft) !== saved;
  const errors = useMemo(() => validateContent(draft.content), [draft.content]);
  const comp = useMemo(() => completion(draft.content), [draft.content]);
  const previewContent = useMemo(
    () => withDocumentCertifications(draft.content, certifications),
    [draft.content, certifications],
  );

  const load = useCallback((r: ResumeRecord) => {
    const d = fromRecord(r);
    setDraft(d);
    setSaved(snapshot(d));
    setShowErrors(false);
  }, []);

  // open the user's most recently updated saved resume once; a new account starts with a blank form
  useEffect(() => {
    if (initialised || !list.data) return;
    setInitialised(true);
    if (list.data[0]) load(list.data[0]);
  }, [list.data, initialised, load]);

  useEffect(() => {
    if (!dirty) return;
    const h = (e: BeforeUnloadEvent) => {
      e.preventDefault();
    };
    window.addEventListener("beforeunload", h);
    return () => window.removeEventListener("beforeunload", h);
  }, [dirty]);

  const switchTo = (id: string | "new") => {
    if (id === (draft.id ?? "new")) return;
    if (id === "new") {
      const d = blankDraft();
      setDraft(d);
      setSaved(snapshot(d));
      setShowErrors(false);
      return;
    }
    const r = list.data?.find((x) => x.id === id);
    if (r) load(r);
  };
  const requestSwitch = (id: string | "new") => {
    if (dirty) setPendingSwitch(id);
    else switchTo(id);
  };

  const set = (patch: Partial<Draft>) => setDraft((d) => ({ ...d, ...patch }));

  const save = async () => {
    setShowErrors(true);
    if (errors.length) {
      toast.error(errors[0]!, {
        description:
          errors.length > 1
            ? `${errors.length - 1} more problem(s) listed above the form.`
            : undefined,
      });
      return;
    }
    setSaving(true);
    const body = {
      label: draft.label,
      target_role: draft.targetRole || draft.content.professional.job_title,
      template: draft.template,
      content: draft.content,
    };
    try {
      const rec = draft.id
        ? await api.resumes.update(draft.id, body)
        : await api.resumes.create(body);
      load(rec);
      list.reload();
      toast.success(draft.id ? "Resume saved." : "Resume created.");
    } catch (e) {
      toast.error(errText(e, "Could not save the resume."));
    } finally {
      setSaving(false);
    }
  };

  const exportAs = async (format: "pdf" | "docx") => {
    if (errors.length) {
      setShowErrors(true);
      toast.error(errors[0]!);
      return;
    }
    setExporting(format);
    try {
      const { blob, filename } = await api.resumes.export(previewContent, draft.template, format);
      saveBlob(blob, filename);
      toast.success(`${format.toUpperCase()} downloaded.`);
    } catch (e) {
      toast.error(errText(e, "Could not export the resume."));
    } finally {
      setExporting("");
    }
  };

  const duplicate = async () => {
    if (!draft.id) return;
    setBusy(true);
    try {
      const r = await api.resumes.duplicate(draft.id);
      list.reload();
      load(r);
      toast.success("Copy created. Edit it for another role. The original is unchanged.");
    } catch (e) {
      toast.error(errText(e, "Could not duplicate."));
    } finally {
      setBusy(false);
    }
  };
  const remove = async () => {
    if (!draft.id) return;
    setBusy(true);
    try {
      await api.resumes.remove(draft.id);
      const rest = (list.data ?? []).filter((r) => r.id !== draft.id);
      list.setData(rest);
      if (rest[0]) load(rest[0]);
      else {
        const d = blankDraft();
        setDraft(d);
        setSaved(snapshot(d));
      }
      toast.success("Resume deleted.");
      setConfirmDelete(false);
    } catch (e) {
      toast.error(errText(e, "Could not delete."));
    } finally {
      setBusy(false);
    }
  };

  if (list.loading && !list.data)
    return (
      <>
        <PageHeader title="Resume Builder" sub="Loading your resumes…" />
        <div className="grid gap-6 lg:grid-cols-2">
          <PanelSkeleton rows={6} />
          <PanelSkeleton rows={8} />
        </div>
      </>
    );
  if (list.error && !list.data)
    return (
      <>
        <PageHeader title="Resume Builder" />
        <ErrorNotice message={list.error} onRetry={list.reload} />
      </>
    );
  const resumes = list.data ?? [];
  const missing = comp.sections.filter((s) => !s.done);

  return (
    <Page>
      <PageHeader
        title="Resume Builder"
        sub="Everything here comes from you. Nothing is pre-filled."
        action={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              onClick={() => exportAs("pdf")}
              disabled={!!exporting || isBlank(draft.content)}
            >
              {exporting === "pdf" ? <Loader2 className="animate-spin" /> : <Download />} PDF
            </Button>
            <Button
              variant="outline"
              onClick={() => exportAs("docx")}
              disabled={!!exporting || isBlank(draft.content)}
            >
              {exporting === "docx" ? <Loader2 className="animate-spin" /> : <FileText />} DOCX
            </Button>
            <Button variant="teal" onClick={save} disabled={saving}>
              {saving ? <Loader2 className="animate-spin" /> : <Save />}{" "}
              {draft.id ? "Save changes" : "Save resume"}
            </Button>
          </div>
        }
      />

      {resumes.length === 0 && !dirty && (
        <Notice className="mb-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span>
              <b>You haven't created a resume yet.</b> Fill in the sections below and watch the
              preview update. Optional sections can be skipped.
            </span>
            <Button asChild size="sm" variant="outline">
              <Link to="/upload">
                <Upload /> Upload an existing resume instead
              </Link>
            </Button>
          </div>
        </Notice>
      )}

      <Panel lift={false} className="mb-6 grid gap-4 md:grid-cols-4">
        <div className="min-w-0 space-y-1.5 md:col-span-2">
          <Label htmlFor="resume-pick">Resume</Label>
          <div className="flex gap-2">
            <select
              id="resume-pick"
              className="h-10 min-w-0 flex-1 rounded-md border bg-input px-3 text-sm"
              value={draft.id ?? "new"}
              onChange={(e) => requestSwitch(e.target.value)}
            >
              {draft.id === null && <option value="new">New resume (unsaved)</option>}
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.label}
                  {r.targetRole ? ` — ${r.targetRole}` : ""}
                </option>
              ))}
            </select>
            <Button variant="outline" onClick={() => requestSwitch("new")} aria-label="New resume">
              <Plus /> New
            </Button>
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resume-label">Resume name</Label>
          <Input
            id="resume-label"
            maxLength={160}
            placeholder="e.g. Python Developer resume"
            value={draft.label}
            onChange={(e) => set({ label: e.target.value })}
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resume-tpl">Template</Label>
          <select
            id="resume-tpl"
            className="h-10 w-full rounded-md border bg-input px-3 text-sm"
            value={draft.template}
            onChange={(e) => set({ template: e.target.value as TemplateId })}
          >
            {TEMPLATES.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
            {customTemplates.length > 0 && (
              <optgroup label="My custom templates">
                {customTemplates.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
              </optgroup>
            )}
            {!TEMPLATES.some((t) => t.id === draft.template) &&
              !customTemplates.some((t) => t.id === draft.template) && (
                <option value={draft.template}>Custom template…</option>
              )}
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-2 md:col-span-4">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setVersionsOpen(true)}
            disabled={!draft.id}
          >
            <History /> Versions
            {draft.id && resumes.find((r) => r.id === draft.id)?.versionCount
              ? ` (${resumes.find((r) => r.id === draft.id)!.versionCount})`
              : ""}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={duplicate}
            disabled={!draft.id || dirty || busy}
            title={dirty ? "Save your changes first" : "Make a copy for another job role"}
          >
            <Copy /> Duplicate for another role
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setConfirmDelete(true)}
            disabled={!draft.id}
          >
            <Trash2 /> Delete
          </Button>
          <span className={cn("ml-auto text-xs", dirty ? "text-warning" : "text-muted-foreground")}>
            {dirty ? "Unsaved changes" : draft.id ? "All changes saved" : ""}
          </span>
        </div>
      </Panel>

      <Panel lift={false} className="mb-6">
        <div className="mb-3 flex items-center justify-between text-sm">
          <span className="font-semibold">Resume completion</span>
          <span className="text-teal-light">{comp.percent}%</span>
        </div>
        <div
          className="h-2 overflow-hidden rounded-full bg-navy"
          role="progressbar"
          aria-valuenow={comp.percent}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Resume completion"
        >
          <div
            className="h-full rounded-full bg-teal-gradient transition-all"
            style={{ width: `${comp.percent}%` }}
          />
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {comp.sections.map((s) => (
            <span
              key={s.key}
              className={cn(
                "rounded-full border px-2.5 py-1 text-xs",
                s.done ? "border-teal-bright/50 text-teal-light" : "text-muted-foreground",
              )}
            >
              {s.done ? "✓ " : ""}
              {s.label}
              {s.optional ? " (optional)" : ""}
            </span>
          ))}
        </div>
        {missing.length > 0 && (
          <ul className="mt-3 space-y-1 text-xs text-muted-foreground">
            {missing.slice(0, 4).map((s) => (
              <li key={s.key}>
                • {s.label}: {s.tip}
              </li>
            ))}
          </ul>
        )}
      </Panel>

      {showErrors && errors.length > 0 && (
        <div
          role="alert"
          className="mb-6 rounded-xl border border-destructive/40 bg-destructive/10 p-4 text-sm"
        >
          <div className="mb-1 flex items-center gap-2 font-semibold">
            <AlertCircle className="h-4 w-4" /> Fix these before saving
          </div>
          <ul className="ml-5 list-disc space-y-0.5">
            {errors.map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="mb-4 flex gap-2 lg:hidden" role="tablist">
        {(["edit", "preview"] as const).map((t) => (
          <button
            key={t}
            role="tab"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={cn(
              "flex-1 rounded-md px-3 py-2 text-sm font-medium",
              tab === t ? "bg-navy text-teal-light" : "bg-card text-muted-foreground",
            )}
          >
            {t === "edit" ? "Edit" : "Preview"}
          </button>
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className={cn("space-y-4", tab === "preview" && "hidden lg:block")}>
          <ResumeForm content={draft.content} onChange={(c) => set({ content: c })} />
          <ResumeCertifications />
        </div>
        <div
          className={cn("lg:sticky lg:top-6 lg:self-start", tab === "edit" && "hidden lg:block")}
        >
          <ResumePreview content={previewContent} template={draft.template} />
          <p className="mt-2 text-center text-xs text-muted-foreground">
            The downloaded PDF is generated from exactly this content with the “
            {templateById(draft.template).label}” template.
          </p>
        </div>
      </div>
      {resumes.length === 0 && isBlank(draft.content) && (
        <EmptyState className="mt-8" icon={<FileText />} title="Start with your name">
          Add your details on the left. The preview shows how each template will present them.
        </EmptyState>
      )}

      <VersionsDialog
        resume={resumes.find((r) => r.id === draft.id) ?? null}
        open={versionsOpen}
        hasUnsaved={dirty}
        onClose={() => setVersionsOpen(false)}
        onRestored={(r) => {
          load(r);
          list.reload();
        }}
      />
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        busy={busy}
        title="Delete this resume?"
        description={
          <>
            “{draft.label || "Untitled resume"}” and its saved versions will be permanently deleted.
            ATS reports you already ran are kept.
          </>
        }
        onConfirm={remove}
      />
      <ConfirmDialog
        open={pendingSwitch !== null}
        onOpenChange={(o) => !o && setPendingSwitch(null)}
        destructive
        title="Discard unsaved changes?"
        confirmLabel="Discard"
        description="You have edits that haven't been saved. Switching resumes will lose them."
        onConfirm={() => {
          const t = pendingSwitch;
          setPendingSwitch(null);
          if (t) switchTo(t);
        }}
      />
    </Page>
  );
}
