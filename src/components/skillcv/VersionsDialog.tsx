import { useState } from "react";
import { GitCompare, History, Loader2, RotateCcw } from "lucide-react";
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
import { api, errText, type FieldChange, type ResumeRecord } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { ConfirmDialog, EmptyState, ErrorNotice, formatDateTime } from "./common";

const pretty = (f: string) =>
  f
    .replace(/^content\./, "")
    .replace(/\[(\d+)\]/g, " #$1")
    .split(".")
    .map((s) => s.replace(/_/g, " "))
    .join(" › ");

export function VersionsDialog({
  resume,
  open,
  onClose,
  onRestored,
  hasUnsaved,
}: {
  resume: ResumeRecord | null;
  open: boolean;
  onClose: () => void;
  onRestored: (r: ResumeRecord) => void;
  hasUnsaved: boolean;
}) {
  const id = resume?.id;
  const {
    data: versions,
    loading,
    error,
    reload,
  } = useLoad(() => (id && open ? api.resumes.versions(id) : Promise.resolve([])), [id, open]);
  const [label, setLabel] = useState("");
  const [busy, setBusy] = useState(false);
  const [diff, setDiff] = useState<{ title: string; changes: FieldChange[] } | null>(null);
  const [restoreId, setRestoreId] = useState<string | null>(null);
  const [err, setErr] = useState("");
  if (!resume) return null;

  const save = async () => {
    setBusy(true);
    setErr("");
    try {
      await api.resumes.saveVersion(resume.id, label.trim() || "Saved version");
      setLabel("");
      toast.success("Version saved.");
      reload();
    } catch (e) {
      setErr(errText(e, "Could not save the version."));
    } finally {
      setBusy(false);
    }
  };
  const compare = async (vid: string, title: string) => {
    setErr("");
    try {
      setDiff({ title, changes: (await api.resumes.compare(resume.id, vid, "current")).changes });
    } catch (e) {
      setErr(errText(e, "Could not compare versions."));
    }
  };
  const restore = async () => {
    if (!restoreId) return;
    setBusy(true);
    try {
      const r = await api.resumes.restore(resume.id, restoreId);
      toast.success("Version restored. Your previous state was saved as a version too.");
      onRestored(r);
      setRestoreId(null);
      onClose();
    } catch (e) {
      setErr(errText(e, "Could not restore."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(o) => {
        if (!o) {
          setDiff(null);
          onClose();
        }
      }}
    >
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <History className="h-5 w-5 text-teal-bright" /> Version history
          </DialogTitle>
          <DialogDescription>
            A snapshot is saved automatically before every change you save. Versions compare against
            the last saved state of “{resume.label}”.
          </DialogDescription>
        </DialogHeader>
        {hasUnsaved && (
          <div className="rounded-lg border border-warning/40 bg-warning/10 p-3 text-sm">
            You have unsaved edits. Save first if you want them included in a comparison.
          </div>
        )}
        <div className="flex gap-2">
          <Input
            aria-label="Version label"
            placeholder="Label for a new version, e.g. Before applying to Acme"
            maxLength={160}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
          <Button variant="teal" onClick={save} disabled={busy}>
            {busy ? <Loader2 className="animate-spin" /> : null} Save version
          </Button>
        </div>
        <ErrorNotice message={err || error} onRetry={error ? reload : undefined} />
        {loading ? (
          <p className="text-sm text-muted-foreground">Loading versions…</p>
        ) : !versions?.length ? (
          <EmptyState icon={<History />} title="No versions yet">
            Versions appear here after you edit and save this resume, or when you save one manually.
          </EmptyState>
        ) : (
          <ul className="space-y-2">
            {versions.map((v) => (
              <li
                key={v.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-card/50 p-3"
              >
                <div>
                  <div className="text-sm font-medium">
                    Version {v.versionNo}
                    {v.label && <span className="ml-2 text-muted-foreground">{v.label}</span>}
                  </div>
                  <div className="text-xs text-muted-foreground">{formatDateTime(v.createdAt)}</div>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => compare(v.id, `Version ${v.versionNo} → current`)}
                  >
                    <GitCompare /> Compare with current
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => setRestoreId(v.id)}>
                    <RotateCcw /> Restore
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
        {diff && (
          <div className="space-y-2 rounded-xl border p-4">
            <div className="text-sm font-semibold">{diff.title}</div>
            {diff.changes.length === 0 ? (
              <p className="text-sm text-muted-foreground">No differences.</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {diff.changes.map((c) => (
                  <li key={c.field}>
                    <div className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      {pretty(c.field)}
                    </div>
                    <div className="rounded bg-destructive/10 px-2 py-1 line-through decoration-destructive/50">
                      {c.before || <em className="opacity-60">empty</em>}
                    </div>
                    <div className="mt-1 rounded bg-success/10 px-2 py-1">
                      {c.after || <em className="opacity-60">empty</em>}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
        <ConfirmDialog
          open={!!restoreId}
          onOpenChange={(o) => !o && setRestoreId(null)}
          title="Restore this version?"
          destructive={false}
          confirmLabel="Restore"
          busy={busy}
          description="The resume will be replaced by this version. Its current state is saved as a new version first, so nothing is lost."
          onConfirm={restore}
        />
      </DialogContent>
    </Dialog>
  );
}
