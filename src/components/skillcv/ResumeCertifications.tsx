import { Link } from "@tanstack/react-router";
import { toast } from "sonner";
import { Award, FolderOpen } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useDocuments } from "./DocumentsProvider";

export function ResumeCertifications() {
  const { documents, selectedIds, toggleCertification } = useDocuments();
  const certificates = documents.filter(d => d.category !== "Academic Marks Cards");
  return <section className="border-t pt-4"><div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h2 className="flex items-center gap-2 text-sm font-semibold"><Award className="h-4 w-4 text-teal-bright" />Certifications</h2><Button asChild variant="link" size="sm"><Link to="/documents"><FolderOpen />My Documents</Link></Button></div>
    {certificates.length === 0 ? <p className="text-sm text-muted-foreground">No certificates added yet.</p> : <div className="max-h-60 space-y-2 overflow-y-auto">{certificates.map(d => <label key={d.id} className="flex cursor-pointer items-start gap-3 rounded-md border p-3 transition-colors hover:border-teal-bright/50"><input type="checkbox" className="mt-1 h-4 w-4 accent-primary" checked={selectedIds.includes(d.id)} onChange={() => toggleCertification(d.id).catch(e => toast.error(e instanceof Error ? e.message : "Could not update the resume."))} /><span className="min-w-0 text-sm"><span className="block break-words font-medium">{d.name}</span><span className="block break-words text-xs text-muted-foreground">{d.organization}</span></span></label>)}</div>}
  </section>;
}