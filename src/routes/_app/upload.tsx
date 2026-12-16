import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useRef, useState, type DragEvent } from "react";
import {
  AlertTriangle,
  Download,
  FileCheck2,
  Loader2,
  Save,
  Trash2,
  UploadCloud,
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
  formatDate,
} from "@/components/skillcv/common";
import { ResumeForm } from "@/components/skillcv/ResumeForm";
import { api, errText, type ResumeUpload, type ResumeUploadDetail } from "@/lib/api";
import { formatFileSize } from "@/lib/documents";
import { useLoad } from "@/lib/hooks";
import { normalizeContent, validateContent, type ResumeContent } from "@/lib/resume";
import { seo } from "@/lib/seo";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/_app/upload")({
  head: () =>
    seo("Upload Resume", "Upload a PDF or DOCX resume, review what was extracted and save it."),
  component: UploadPage,
});

const MAX_BYTES = 5 * 1024 * 1024;

function UploadPage() {
  const navigate = useNavigate();
  const list = useLoad(() => api.resumeUploads.list());
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [review, setReview] = useState<ResumeUploadDetail | null>(null);
  const [content, setContent] = useState<ResumeContent | null>(null);
  const [label, setLabel] = useState("");
  const [saving, setSaving] = useState(false);
  const [toDelete, setToDelete] = useState<ResumeUpload | null>(null);
  const [deleting, setDeleting] = useState(false);

  const open = (d: ResumeUploadDetail) => {
    setReview(d);
    setContent(normalizeContent(d.parsed));
    setLabel(d.fileName.replace(/\.(pdf|docx)$/i, ""));
  };

  async function pick(file: File) {
    setError("");
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (ext !== "pdf" && ext !== "docx") {
      setError("Only PDF and DOCX files are supported.");
      return;
    }
    if (file.size === 0) {
      setError("That file is empty.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setError(`The file is ${formatFileSize(file.size)}. The limit is 5 MB.`);
      return;
    }
    setUploading(true);
    try {
      const d = await api.resumeUploads.upload(file);
      toast.success("Resume uploaded successfully!");
      open(d);
      list.reload();
    } catch (e) {
      setError(errText(e, "Upload failed."));
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }
  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f) void pick(f);
  };
  const openExisting = async (u: ResumeUpload) => {
    try {
      open(await api.resumeUploads.get(u.id));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      toast.error(errText(e, "Could not open the file."));
    }
  };

  const errors = content ? validateContent(content) : [];
  const saveAsResume = async () => {
    if (!review || !content) return;
    if (errors.length) {
      toast.error(errors[0]!);
      return;
    }
    setSaving(true);
    try {
      await api.resumes.create({
        label: label.trim() || review.fileName,
        target_role: content.professional.job_title,
        template: "classic",
        content,
        source_upload_id: review.id,
      });
      toast.success("Saved as a new resume. Your original file is kept.");
      navigate({ to: "/builder" });
    } catch (e) {
      toast.error(errText(e, "Could not save the resume."));
    } finally {
      setSaving(false);
    }
  };
  const remove = async () => {
    if (!toDelete) return;
    setDeleting(true);
    try {
      await api.resumeUploads.remove(toDelete.id);
      if (review?.id === toDelete.id) {
        setReview(null);
        setContent(null);
      }
      toast.success("File deleted.");
      setToDelete(null);
      list.reload();
    } catch (e) {
      toast.error(errText(e, "Could not delete."));
    } finally {
      setDeleting(false);
    }
  };
  const uploads = list.data ?? [];

  return (
    <Page>
      <PageHeader
        title="Upload Resume"
        sub="PDF or DOCX, up to 5 MB. We extract the text, you verify it."
      />
      <Panel lift={false}>
        <div
          role="button"
          tabIndex={0}
          aria-label="Choose a resume file to upload"
          onClick={() => !uploading && inputRef.current?.click()}
          onKeyDown={(e) => {
            if ((e.key === "Enter" || e.key === " ") && !uploading) {
              e.preventDefault();
              inputRef.current?.click();
            }
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          className={cn(
            "flex cursor-pointer flex-col items-center rounded-2xl border-2 border-dashed p-10 text-center transition-colors",
            dragOver ? "border-teal-bright bg-navy/40" : "hover:border-teal-bright/60",
          )}
        >
          {uploading ? (
            <>
              <Loader2 className="h-10 w-10 animate-spin text-teal-bright" />
              <p className="mt-3 font-medium">Uploading and reading your resume…</p>
            </>
          ) : (
            <>
              <UploadCloud className="h-10 w-10 text-teal-bright" />
              <p className="mt-3 font-medium">Drag a file here or click to choose</p>
              <p className="text-sm text-muted-foreground">
                PDF or DOCX · text-based files work best
              </p>
            </>
          )}
          <input
            ref={inputRef}
            type="file"
            hidden
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void pick(f);
            }}
          />
        </div>
        <ErrorNotice className="mt-4" message={error} />
      </Panel>

      {review && content && (
        <Panel lift={false} className="mt-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="flex items-center gap-2 font-display text-xl font-semibold">
              <FileCheck2 className="h-5 w-5 text-teal-bright" /> Review “{review.fileName}”
            </h2>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setReview(null);
                setContent(null);
              }}
            >
              Close
            </Button>
          </div>
          <Notice tone="warn">
            <div className="flex gap-2">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div>
                <b>Automatic extraction is never 100% accurate.</b> Please check every field below
                and correct mistakes. Fields we couldn't find are left empty. Nothing was made up.
              </div>
            </div>
          </Notice>
          {review.notes.length > 0 && (
            <div className="rounded-xl border p-4 text-sm">
              <div className="mb-1 font-semibold">Not found / unclear</div>
              <ul className="ml-5 list-disc space-y-0.5 text-muted-foreground">
                {review.notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </div>
          )}
          {review.hasText ? (
            <>
              <div className="max-w-md space-y-1.5">
                <Label htmlFor="up-label">Name for the new resume</Label>
                <Input
                  id="up-label"
                  maxLength={160}
                  value={label}
                  onChange={(e) => setLabel(e.target.value)}
                />
              </div>
              <ResumeForm
                content={content}
                onChange={setContent}
                defaultOpen={["personal", "professional", "education", "experience", "skills"]}
              />
              {errors.length > 0 && (
                <div
                  role="alert"
                  className="rounded-xl border border-destructive/40 bg-destructive/10 p-4 text-sm"
                >
                  <ul className="ml-5 list-disc">
                    {errors.map((e, i) => (
                      <li key={i}>{e}</li>
                    ))}
                  </ul>
                </div>
              )}
              <details className="rounded-xl border p-4 text-sm">
                <summary className="cursor-pointer font-medium">
                  Show the raw extracted text
                </summary>
                <pre className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap text-xs text-muted-foreground">
                  {review.extractedText}
                </pre>
              </details>
              <div className="flex flex-wrap gap-3">
                <Button variant="teal" onClick={saveAsResume} disabled={saving}>
                  {saving ? <Loader2 className="animate-spin" /> : <Save />} Save as new resume
                </Button>
                <Button asChild variant="outline">
                  <a href={api.resumeUploads.fileUrl(review.id)}>
                    <Download /> Download original
                  </a>
                </Button>
              </div>
            </>
          ) : (
            <p className="text-sm text-muted-foreground">
              No text could be extracted, so there is nothing to review. You can download or delete
              the file below.
            </p>
          )}
        </Panel>
      )}

      <h2 className="mb-3 mt-10 font-display text-xl font-semibold">Your uploaded resumes</h2>
      {list.loading && !list.data ? (
        <PanelSkeleton />
      ) : list.error ? (
        <ErrorNotice message={list.error} onRetry={list.reload} />
      ) : uploads.length === 0 ? (
        <EmptyState
          icon={<UploadCloud />}
          title="No uploaded resumes yet"
          action={
            <Button asChild variant="outline">
              <Link to="/builder">Build one from scratch</Link>
            </Button>
          }
        >
          Uploaded files stay private to your account. You can download or delete them any time.
        </EmptyState>
      ) : (
        <ul className="space-y-3">
          {uploads.map((u) => (
            <li
              key={u.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-panel p-4"
            >
              <div className="min-w-0">
                <div className="truncate font-medium">{u.fileName}</div>
                <div className="text-xs text-muted-foreground">
                  {formatFileSize(u.fileSize)} · uploaded {formatDate(u.createdAt)}
                  {!u.hasText && " · no readable text"}
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => openExisting(u)}>
                  Review & save
                </Button>
                <Button asChild size="sm" variant="outline">
                  <a href={api.resumeUploads.fileUrl(u.id)}>
                    <Download /> Download
                  </a>
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setToDelete(u)}
                  aria-label={`Delete ${u.fileName}`}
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
        title="Delete this uploaded file?"
        description={
          <>
            “{toDelete?.fileName}” will be permanently removed. Resumes you already saved from it
            are kept.
          </>
        }
        onConfirm={remove}
      />
    </Page>
  );
}
