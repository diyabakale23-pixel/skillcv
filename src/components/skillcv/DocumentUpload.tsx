import { useRef, useState } from "react";
import { toast } from "sonner";
import { FileText, Plus, Trash2, UploadCloud, Check } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { DocumentFields } from "./DocumentFields";
import { useDocuments } from "./DocumentsProvider";
import { cn } from "@/lib/utils";
import { detailsError, documentAccept, documentFormatsLabel, emptyDetails, fileError, fileKey, formatFileSize, nameFromFile, validSignature, type DocumentCategory, type DocumentDetails } from "@/lib/documents";

interface Draft { id: string; file: File; details: DocumentDetails }
function readFile(file: File, onProgress: (progress: number) => void): Promise<ArrayBuffer> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onprogress = event => { if (event.lengthComputable) onProgress(Math.round(event.loaded / event.total * 100)); };
    reader.onload = () => { if (reader.result instanceof ArrayBuffer) resolve(reader.result); else reject(new Error("Could not read the file.")); };
    reader.onerror = () => reject(new Error("Could not read the file. Please try again."));
    reader.readAsArrayBuffer(file);
  });
}

export function DocumentUpload({ open, onOpenChange, category }: { open: boolean; onOpenChange: (open: boolean) => void; category: DocumentCategory }) {
  const { uploadDocument } = useDocuments();
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [active, setActive] = useState(0);
  const [errors, setErrors] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);
  const [reading, setReading] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const inFlight = useRef(false); // blocks a second submit in the same tick, before `busy` re-renders
  const reducedMotion = useReducedMotion();
  const draft = drafts[active];
  function pick(files: FileList | File[]) {
    const next: Draft[] = [];
    const rejected: string[] = [];
    const seen = new Set(drafts.map(item => fileKey(item.file)));
    Array.from(files).forEach(file => {
      const error = fileError(file);
      if (error) { rejected.push(`${file.name}: ${error}`); return; }
      if (seen.has(fileKey(file))) { rejected.push(`${file.name}: already in the list.`); return; }
      seen.add(fileKey(file));
      next.push({ id: crypto.randomUUID(), file, details: emptyDetails(nameFromFile(file.name), category) });
    });
    setErrors(rejected);
    if (next.length) setActive(drafts.length);
    setDrafts(current => [...current, ...next]);
    if (input.current) input.current.value = "";
  }
  function applyToAll() {
    if (!draft) return;
    const { organization, category: cat, issueDate, expiryDate, academicType, academicYear, semester } = draft.details;
    setDrafts(current => current.map(item => ({ ...item, details: { ...item.details, organization, category: cat, issueDate, expiryDate, academicType, academicYear, semester } })));
  }
  function close() { if (busy) return; setDrafts([]); setErrors([]); setActive(0); setProgress(0); onOpenChange(false); }
  async function save() {
    const invalid = drafts.findIndex(item => detailsError(item.details));
    if (invalid >= 0) { setActive(invalid); setErrors([`${drafts[invalid]?.file.name ?? "File"}: ${detailsError(drafts[invalid]?.details ?? emptyDetails()) ?? "Check the details."}`]); return; }
    if (!drafts.length || inFlight.current) return;
    inFlight.current = true;
    setBusy(true); setErrors([]); setProgress(0);
    const saved = new Set<string>();
    try {
      for (const [index, item] of drafts.entries()) {
        setReading(item.file.name);
        const bytes = await readFile(item.file, percent => setProgress(Math.round((index + percent / 200) / drafts.length * 100)));
        if (!validSignature(new Uint8Array(bytes), item.file.name)) throw new Error(`${item.file.name}: file contents do not match a supported format.`);
        try { await uploadDocument(item.details, item.file); }
        catch (error) { throw new Error(`${item.file.name}: ${error instanceof Error ? error.message : "Upload failed."}`); }
        saved.add(item.id);
        setProgress(Math.round((index + 1) / drafts.length * 100));
      }
      toast.success(drafts.length === 1 ? `“${drafts[0]!.details.name}” was added to My Documents.` : `${drafts.length} documents were added to My Documents.`);
      setDrafts([]); setActive(0); onOpenChange(false);
    } catch (error) {
      // Keep only the files that did not upload, so retrying never creates duplicates.
      setDrafts(current => current.filter(item => !saved.has(item.id))); setActive(0);
      if (saved.size) toast.success(`${saved.size} of ${drafts.length} documents were added.`);
      setErrors([error instanceof Error ? error.message : "Could not add these files."]);
      toast.error("Some documents could not be uploaded. See the message in the dialog.");
    } finally { inFlight.current = false; setBusy(false); }
  }
  return <Dialog open={open} onOpenChange={value => { if (!value) close(); else onOpenChange(true); }}><DialogContent className="max-h-[90dvh] w-[calc(100%-2rem)] max-w-3xl overflow-y-auto rounded-lg">
    <DialogHeader><DialogTitle>Add documents</DialogTitle><DialogDescription>Saved privately to your account.</DialogDescription></DialogHeader>
    <div onDragOver={event => { event.preventDefault(); if (!busy) setDragging(true); }} onDragLeave={event => { if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false); }} onDrop={event => { event.preventDefault(); setDragging(false); if (!busy) pick(event.dataTransfer.files); }} className={cn("flex flex-col items-center rounded-lg border-2 border-dashed px-5 py-6 text-center transition-colors", dragging ? "border-teal-bright bg-navy/40" : "border-border bg-surface")}>
      <UploadCloud className="mb-2 h-8 w-8 text-teal-bright" /><p className="font-medium">Drop your certificates or marks cards</p><p className="mt-1 text-xs text-muted-foreground">{documentFormatsLabel} · 10 MB per file · No document count limit</p><p className="mt-1 text-xs text-muted-foreground">Then add the name, organization and issue date for each file.</p>
      <Button className="mt-4" variant="outline" disabled={busy} onClick={() => input.current?.click()}><Plus /> Browse files</Button><input ref={input} type="file" multiple accept={documentAccept} aria-label="Choose documents" className="hidden" disabled={busy} onChange={event => { if (event.target.files) pick(event.target.files); }} />
    </div>
    {errors.length > 0 && <div role="alert" className="space-y-1 text-sm text-destructive">{errors.map((error, i) => <p key={i}>{error}</p>)}</div>}
    {draft && <div className="grid gap-5 md:grid-cols-[180px_minmax(0,1fr)]">
      <div className="space-y-2"><p className="text-xs font-semibold uppercase text-muted-foreground">{drafts.length} file{drafts.length === 1 ? "" : "s"} selected</p>{drafts.length > 1 && <Button type="button" variant="outline" size="sm" className="h-auto w-full whitespace-normal py-2 text-xs" disabled={busy} onClick={applyToAll}>Use this file's organization, category &amp; dates for all</Button>}{drafts.map((item, i) => <div key={item.id} className={cn("flex items-center rounded-md border", i === active && "border-teal-bright bg-navy/40")}><Button variant="ghost" className="h-auto min-w-0 flex-1 justify-start whitespace-normal px-2 py-3" disabled={busy} onClick={() => setActive(i)}><FileText className="shrink-0 text-teal-bright" /><span className="min-w-0 text-left"><span className="line-clamp-2 break-all text-xs" title={item.file.name}>{item.file.name}</span><span className="block text-xs text-muted-foreground">{formatFileSize(item.file.size)}</span></span>{!detailsError(item.details) && <Check className="text-success" />}</Button><Button variant="ghost" size="icon" disabled={busy} aria-label={`Remove ${item.file.name}`} onClick={() => { setDrafts(current => current.filter(d => d.id !== item.id)); setActive(0); }}><Trash2 className="h-3 w-3" /></Button></div>)}</div>
      <fieldset disabled={busy} className="min-w-0"><DocumentFields value={draft.details} onChange={details => setDrafts(current => current.map(item => item.id === draft.id ? { ...item, details } : item))} /></fieldset>
    </div>}
    {busy && <div className="space-y-2" role="status"><div className="flex justify-between gap-3 text-sm"><span className="truncate">Uploading {reading}</span><span>{progress}%</span></div><div role="progressbar" aria-label="Upload progress" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100} className="h-2 overflow-hidden rounded-full bg-navy"><motion.div className="h-full bg-teal-bright" animate={{ width: `${progress}%` }} transition={{ duration: reducedMotion ? 0 : 0.2 }} /></div></div>}
    <div className="flex justify-end gap-2 border-t pt-4"><Button variant="outline" disabled={busy} onClick={close}>Cancel</Button><Button variant="teal" disabled={busy || !drafts.length} onClick={save}><Plus />{busy ? "Adding…" : `Add ${drafts.length || ""} document${drafts.length === 1 ? "" : "s"}`}</Button></div>
  </DialogContent></Dialog>;
}