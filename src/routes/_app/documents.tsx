import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Download, FileText, FolderOpen, Plus, Search } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { PageHeader } from "@/components/skillcv/motion";
import { DocumentUpload } from "@/components/skillcv/DocumentUpload";
import { DocumentCard, downloadDocument } from "@/components/skillcv/DocumentCard";
import { DocumentFields } from "@/components/skillcv/DocumentFields";
import { useDocuments } from "@/components/skillcv/DocumentsProvider";
import { detailsError, documentCategories, filterDocuments, type CareerDocument, type DocumentCategory } from "@/lib/documents";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/_app/documents")({ head: () => seo("My Documents", "Organize certificates and academic marks cards."), component: Documents });

function Documents() {
  const { documents, selectedIds, status, error: loadError, reload, deleteDocument, updateDocument } = useDocuments();
  const [category, setCategory] = useState<"all" | DocumentCategory>("all");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("newest");
  const [uploading, setUploading] = useState(false);
  const [viewing, setViewing] = useState<CareerDocument | null>(null);
  const [editing, setEditing] = useState<CareerDocument | null>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const shown = filterDocuments(documents, query, category, sort);
  return <>
    <PageHeader title="My Documents" sub={status === "loading" || status === "idle" ? "Loading your documents…" : `${documents.length} document${documents.length === 1 ? "" : "s"}`} action={<Button variant="teal" onClick={() => setUploading(true)}><Plus /> Add documents</Button>} />
    <div className="mb-6 flex flex-wrap gap-2">{(["all", ...documentCategories] as const).map(c => <Button key={c} size="sm" variant={category === c ? "secondary" : "outline"} onClick={() => setCategory(c)}>{c === "all" ? "All" : c}</Button>)}</div>
    <div className="mb-6 flex flex-wrap gap-3"><div className="relative min-w-60 flex-1"><Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" /><Input className="pl-9" placeholder="Search documents" value={query} onChange={e => setQuery(e.target.value)} /></div><Button variant="outline" onClick={() => setSort(sort === "newest" ? "oldest" : "newest")}>{sort === "newest" ? "Newest first" : "Oldest first"}</Button></div>
    {status === "error" ? <div role="alert" className="rounded-lg border border-dashed p-12 text-center"><p className="font-semibold text-destructive">{loadError}</p><Button className="mt-4" variant="outline" onClick={reload}>Try again</Button></div> :
    status === "loading" || status === "idle" ? <div role="status" className="rounded-lg border border-dashed p-12 text-center text-sm text-muted-foreground">Loading…</div> :
    shown.length === 0 ? <div className="rounded-lg border border-dashed p-12 text-center"><FolderOpen className="mx-auto h-10 w-10 text-teal-bright" /><p className="mt-3 font-semibold">{documents.length ? "No documents match your search" : "No documents yet"}</p></div> :
      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">{shown.map(d => <DocumentCard key={d.id} document={d} selected={selectedIds.includes(d.id)} onView={() => setViewing(d)} onEdit={() => { setError(""); setEditing(d); }} onDelete={async () => { if (!confirm(`Delete ${d.name}?`)) return; try { await deleteDocument(d.id); toast.success(`“${d.name}” was deleted.`); } catch (e) { toast.error(e instanceof Error ? e.message : "Could not delete the document."); } }} />)}</div>}
    <DocumentUpload open={uploading} onOpenChange={setUploading} category={category === "all" ? "Skill Certificates" : category} />
    <Dialog open={!!viewing} onOpenChange={o => !o && setViewing(null)}><DialogContent className="max-w-4xl"><DialogHeader><DialogTitle>{viewing?.name}</DialogTitle></DialogHeader>{viewing && (viewing.fileType === "application/pdf" ? <div className="space-y-2"><iframe title={viewing.name} src={viewing.url} className="h-[70vh] w-full rounded border" /><p className="text-xs text-muted-foreground">PDF not showing? <a className="underline" href={viewing.url} target="_blank" rel="noreferrer">Open it in a new tab</a> or use the download button.</p></div> : viewing.fileType.startsWith("image/") ? <img src={viewing.url} alt={viewing.name} className="max-h-[70vh] w-full object-contain" /> : <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed p-10 text-center"><FileText className="h-10 w-10 text-teal-bright" /><p className="font-medium">{viewing.fileName}</p><p className="max-w-sm text-sm text-muted-foreground">Word documents can't be previewed in the browser. Download it to open it in Word.</p><Button variant="teal" onClick={() => downloadDocument(viewing)}><Download /> Download</Button></div>)}</DialogContent></Dialog>
    <Dialog open={!!editing} onOpenChange={o => !o && setEditing(null)}><DialogContent className="max-h-[90dvh] max-w-2xl overflow-y-auto"><DialogHeader><DialogTitle>Edit details</DialogTitle></DialogHeader>{editing && <><DocumentFields value={editing} onChange={v => setEditing({ ...editing, ...v })} />{error && <p role="alert" className="text-sm text-destructive">{error}</p>}<Button variant="teal" disabled={saving} onClick={async () => { const e = detailsError(editing); if (e) { setError(e); return; } setSaving(true); try { await updateDocument(editing); setEditing(null); } catch (err) { setError(err instanceof Error ? err.message : "Could not save your changes."); } finally { setSaving(false); } }}>{saving ? "Saving…" : "Save changes"}</Button></>}</DialogContent></Dialog>
  </>;
}