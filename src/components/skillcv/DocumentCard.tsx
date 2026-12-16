import { motion, useReducedMotion } from "framer-motion";
import { Award, CalendarDays, Download, Eye, GraduationCap, Pencil, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { formatDocumentDate, formatFileSize, type CareerDocument } from "@/lib/documents";

export function downloadDocument(document: CareerDocument) {
  const anchor = window.document.createElement("a");
  anchor.href = `${document.url}?download=true`; anchor.download = document.fileName; anchor.click();
}
export function DocumentCard({ document, selected, onView, onEdit, onDelete }: { document: CareerDocument; selected: boolean; onView: () => void; onEdit: () => void; onDelete: () => void }) {
  const reducedMotion = useReducedMotion();
  const Icon = document.category === "Academic Marks Cards" ? GraduationCap : Award;
  const image = document.fileType.startsWith("image/");
  return <motion.article initial={{ opacity: 0, y: reducedMotion ? 0 : 12 }} animate={{ opacity: 1, y: 0 }} whileHover={reducedMotion ? {} : { y: -3 }} className="flex min-w-0 flex-col overflow-hidden rounded-lg border bg-card shadow-card transition-shadow hover:border-teal-bright/40 hover:shadow-glow">
    <div className="relative flex h-32 items-center justify-center overflow-hidden border-b bg-surface">
      {image ? <img src={document.url} alt={document.name} className="h-full w-full object-contain p-3" /> : <Icon className="h-12 w-12 text-teal-bright/70" />}
      <span className="absolute left-3 top-3 rounded border bg-card px-2 py-1 text-[10px] font-semibold uppercase text-muted-foreground">{document.fileName.split(".").pop()}</span>
      {selected && <span className="absolute bottom-2 right-2 rounded bg-navy px-2 py-1 text-[10px] text-teal-light">In resume</span>}
    </div>
    <div className="flex flex-1 flex-col p-5"><span className="text-[11px] font-medium text-teal-light">{document.category}</span><h3 className="mt-2 break-words text-base font-semibold">{document.name}</h3><p className="mt-1 break-words text-sm text-muted-foreground">{document.organization}</p>
      <div className="mt-4 flex items-center gap-2 text-xs text-muted-foreground"><CalendarDays className="h-3.5 w-3.5" />{formatDocumentDate(document.issueDate)}</div>
      {document.category === "Academic Marks Cards" && <p className="mt-2 text-xs text-muted-foreground">{document.academicType}{document.academicYear && ` · ${document.academicYear}`}{document.semester && document.academicType === "Engineering semester marks card" && ` · Semester ${document.semester}`}</p>}
      <div className="mt-auto flex items-center justify-between gap-2 pt-5"><span className="text-[11px] text-muted-foreground">{formatFileSize(document.fileSize)}</span><div className="flex gap-1">
        <Button variant="ghost" size="icon" aria-label={`View ${document.name}`} title="View document" onClick={onView}><Eye /></Button>
        <Button variant="ghost" size="icon" aria-label={`Download ${document.name}`} title="Download document" onClick={() => downloadDocument(document)}><Download /></Button>
        <Button variant="ghost" size="icon" aria-label={`Edit ${document.name}`} title="Edit details" onClick={onEdit}><Pencil /></Button>
        <Button variant="ghost" size="icon" className="text-muted-foreground hover:text-destructive" aria-label={`Delete ${document.name}`} title="Delete document" onClick={onDelete}><Trash2 /></Button>
      </div></div>
    </div>
  </motion.article>;
}