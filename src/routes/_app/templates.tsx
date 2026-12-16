import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { Check, Download, Eye, FilePen, Loader2, Pencil, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Page, PageHeader, Panel } from "@/components/skillcv/motion";
import {
  ConfirmDialog,
  EmptyState,
  ErrorNotice,
  Notice,
  PanelSkeleton,
} from "@/components/skillcv/common";
import { TemplateEditor } from "@/components/skillcv/TemplateEditor";
import { ResumePreview } from "@/components/skillcv/ResumePreview";
import { useDocuments } from "@/components/skillcv/DocumentsProvider";
import { api, errText, saveBlob, type ResumeRecord } from "@/lib/api";
import { useCustomTemplates } from "@/lib/custom-templates";
import { useLoad } from "@/lib/hooks";
import { emptyContent, isBlank, normalizeContent, withDocumentCertifications } from "@/lib/resume";
import { TEMPLATES, type CustomTemplateRecord, type TemplateDef } from "@/lib/templates";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/_app/templates")({
  head: () =>
    seo("Templates", "Five ATS-friendly resume templates previewed with your own content."),
  component: Templates,
});

const THUMB_W = 300;
const PAPER_W = 595;

function Templates() {
  const list = useLoad(() => api.resumes.list());
  const { certifications } = useDocuments();
  const [resumeId, setResumeId] = useState("");
  const [records, setRecords] = useState<ResumeRecord[]>([]);
  const [big, setBig] = useState<TemplateDef | null>(null);
  const [busy, setBusy] = useState("");
  const custom = useCustomTemplates();
  const customRecords = custom.records;
  // `undefined` = editor closed, `null` = adding a new template, a record = editing it
  const [editing, setEditing] = useState<CustomTemplateRecord | null | undefined>(undefined);
  const [toDelete, setToDelete] = useState<CustomTemplateRecord | null>(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (list.data) {
      setRecords(list.data);
      setResumeId((id) => id || list.data![0]?.id || "");
    }
  }, [list.data]);
  const resume = records.find((r) => r.id === resumeId) ?? null;
  const content = useMemo(
    () =>
      withDocumentCertifications(
        resume ? normalizeContent(resume.content) : emptyContent(),
        certifications,
      ),
    [resume, certifications],
  );

  const apply = async (t: TemplateDef) => {
    if (!resume) return;
    setBusy(`use-${t.id}`);
    try {
      const rec = await api.resumes.update(resume.id, {
        label: resume.label,
        target_role: resume.targetRole,
        template: t.id,
        content: normalizeContent(resume.content),
      });
      setRecords((rs) => rs.map((r) => (r.id === rec.id ? rec : r)));
      toast.success(`“${t.label}” is now the template for “${resume.label}”.`);
    } catch (e) {
      toast.error(errText(e, "Could not change the template."));
    } finally {
      setBusy("");
    }
  };
  const removeCustom = async () => {
    if (!toDelete) return;
    setDeleting(true);
    try {
      await api.templates.remove(toDelete.id);
      toast.success(`“${toDelete.name}” was deleted.`);
      if (big?.id === toDelete.id) setBig(null);
      setToDelete(null);
      custom.reload();
      list.reload(); // resumes that used it were moved back to Classic Professional
    } catch (e) {
      toast.error(errText(e, "Could not delete the template."));
    } finally {
      setDeleting(false);
    }
  };
  const download = async (t: TemplateDef) => {
    setBusy(`pdf-${t.id}`);
    try {
      const { blob, filename } = await api.resumes.export(content, t.id, "pdf");
      saveBlob(blob, filename);
    } catch (e) {
      toast.error(errText(e, "Could not create the PDF."));
    } finally {
      setBusy("");
    }
  };

  const renderCard = (t: TemplateDef) => {
    const current = resume?.template === t.id;
    return (
      <Panel key={t.id} lift={false} glow={current} className="flex flex-col p-4">
        <div
          className="relative mx-auto overflow-hidden rounded-md bg-white"
          style={{ width: THUMB_W, height: (THUMB_W * 842) / PAPER_W }}
        >
          <div
            style={{
              width: PAPER_W,
              transform: `scale(${THUMB_W / PAPER_W})`,
              transformOrigin: "top left",
            }}
            aria-hidden="true"
          >
            <ResumePreview content={content} template={t.id} />
          </div>
        </div>
        <div className="mt-4 flex items-center justify-between gap-2">
          <h3 className="font-display text-lg font-semibold">{t.label}</h3>
          <span className="flex items-center gap-1.5">
            {t.custom && (
              <span className="rounded-full border px-2 py-0.5 text-xs text-muted-foreground">
                Custom
              </span>
            )}
            {current && (
              <span className="inline-flex items-center gap-1 rounded-full bg-navy px-2 py-0.5 text-xs text-teal-light">
                <Check className="h-3 w-3" /> In use
              </span>
            )}
          </span>
        </div>
        <p className="mt-1 flex-1 text-sm text-muted-foreground">{t.blurb}</p>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button size="sm" variant="outline" onClick={() => setBig(t)}>
            <Eye /> Preview
          </Button>
          <Button
            size="sm"
            variant="teal"
            disabled={!resume || current || !!busy}
            onClick={() => apply(t)}
            title={resume ? "" : "Create a resume first"}
          >
            {busy === `use-${t.id}` ? <Loader2 className="animate-spin" /> : null} Use this template
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={blank || !!busy}
            onClick={() => download(t)}
            title={blank ? "Add content to your resume first" : ""}
          >
            {busy === `pdf-${t.id}` ? <Loader2 className="animate-spin" /> : <Download />} PDF
          </Button>
          {t.custom && (
            <>
              <Button
                size="sm"
                variant="outline"
                disabled={!!busy}
                onClick={() => setEditing(customRecords.find((r) => r.id === t.id) ?? null)}
              >
                <Pencil /> Edit
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={!!busy}
                onClick={() => setToDelete(customRecords.find((r) => r.id === t.id) ?? null)}
              >
                <Trash2 /> Delete
              </Button>
            </>
          )}
        </div>
      </Panel>
    );
  };

  if (list.loading && !list.data)
    return (
      <>
        <PageHeader title="Templates" />
        <PanelSkeleton rows={6} />
      </>
    );
  if (list.error && !list.data)
    return (
      <>
        <PageHeader title="Templates" />
        <ErrorNotice message={list.error} onRetry={list.reload} />
      </>
    );
  const blank = isBlank(content);

  return (
    <Page>
      <PageHeader
        title="Templates"
        sub="All five are single-column and text-based, so applicant tracking systems can read them."
      />
      <Panel lift={false} className="mb-6 flex flex-wrap items-end gap-4">
        <div className="min-w-[16rem] flex-1 space-y-1.5">
          <Label htmlFor="tpl-resume">Preview with my resume</Label>
          {records.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              You haven't created a resume yet. Previews below are blank layouts with guidance.
            </p>
          ) : (
            <select
              id="tpl-resume"
              className="h-10 w-full rounded-md border bg-input px-3 text-sm"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
            >
              {records.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.label}
                </option>
              ))}
            </select>
          )}
        </div>
        {records.length === 0 && (
          <Button asChild variant="teal">
            <Link to="/builder">
              <FilePen /> Create your first resume
            </Link>
          </Button>
        )}
        <Button variant="outline" onClick={() => setEditing(null)}>
          <Plus /> Add custom template
        </Button>
      </Panel>
      {resume && blank && (
        <Notice className="mb-6">
          This resume is still empty, so the previews show guidance.{" "}
          <Link to="/builder" className="text-teal-bright underline">
            Fill it in
          </Link>{" "}
          to see your own content here.
        </Notice>
      )}

      <div className="grid gap-6 [grid-template-columns:repeat(auto-fill,minmax(320px,1fr))]">
        {TEMPLATES.map((t) => renderCard(t))}
      </div>
      <h2 className="mb-1 mt-10 font-display text-xl font-semibold">My custom templates</h2>
      <p className="mb-4 text-sm text-muted-foreground">
        Layouts you designed. They are saved to your account and work in the builder, previews and
        PDF/DOCX downloads.
      </p>
      {custom.error && <ErrorNotice message={custom.error} onRetry={custom.reload} />}
      {custom.defs.length === 0 && !custom.error ? (
        <EmptyState icon={<Plus />} title="No custom templates yet">
          Use “Add custom template” to choose your own font, colours and section order.
        </EmptyState>
      ) : (
        <div className="grid gap-6 [grid-template-columns:repeat(auto-fill,minmax(320px,1fr))]">
          {custom.defs.map((t) => renderCard(t))}
        </div>
      )}
      {records.length === 0 && (
        <EmptyState className="mt-8" icon={<FilePen />} title="Templates apply to your resume">
          Create a resume and you can switch between all five templates instantly.
        </EmptyState>
      )}

      <Dialog open={!!big} onOpenChange={(o) => !o && setBig(null)}>
        <DialogContent className="max-h-[92vh] max-w-[680px] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{big?.label}</DialogTitle>
            <DialogDescription>{big?.blurb}</DialogDescription>
          </DialogHeader>
          {big && <ResumePreview content={content} template={big.id} />}
        </DialogContent>
      </Dialog>
      <TemplateEditor
        open={editing !== undefined}
        onOpenChange={(o) => !o && setEditing(undefined)}
        template={editing ?? null}
        content={content}
        onSaved={() => custom.reload()}
      />
      <ConfirmDialog
        open={!!toDelete}
        onOpenChange={(o) => !o && setToDelete(null)}
        title={`Delete “${toDelete?.name ?? ""}”?`}
        description="Resumes that use this template will switch back to Classic Professional. Your resume content is not changed."
        busy={deleting}
        onConfirm={removeCustom}
      />
    </Page>
  );
}
