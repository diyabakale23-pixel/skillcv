import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { academicTypes, documentCategories, type DocumentDetails } from "@/lib/documents";

export function DocumentFields({ value, onChange }: { value: DocumentDetails; onChange: (value: DocumentDetails) => void }) {
  const field = (key: keyof DocumentDetails) => ({ value: value[key], onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => onChange({ ...value, [key]: e.target.value }) });
  return <div className="grid gap-4 sm:grid-cols-2">
    <div className="space-y-2 sm:col-span-2"><Label htmlFor="document-name">Certificate / document name *</Label><Input id="document-name" required maxLength={200} {...field("name")} /></div>
    <div className="space-y-2 sm:col-span-2"><Label htmlFor="document-organization">Issuing organization *</Label><Input id="document-organization" required maxLength={200} placeholder="University, company or training provider" {...field("organization")} /></div>
    <div className="space-y-2 sm:col-span-2"><Label htmlFor="document-category">Category *</Label><Select value={value.category} onValueChange={category => { const match = documentCategories.find(c => c === category); if (match) onChange({ ...value, category: match }); }}><SelectTrigger id="document-category"><SelectValue /></SelectTrigger><SelectContent>{documentCategories.map(category => <SelectItem key={category} value={category}>{category}</SelectItem>)}</SelectContent></Select></div>
    <div className="space-y-2"><Label htmlFor="document-issue">Issue date *</Label><Input id="document-issue" type="date" required {...field("issueDate")} /></div>
    <div className="space-y-2"><Label htmlFor="document-expiry">Expiry date <span className="text-muted-foreground">(optional)</span></Label><Input id="document-expiry" type="date" min={value.issueDate} {...field("expiryDate")} /></div>
    {value.category === "Academic Marks Cards" && <>
      <div className="space-y-2 sm:col-span-2"><Label htmlFor="academic-type">Academic document</Label><Select value={value.academicType} onValueChange={academicType => onChange({ ...value, academicType })}><SelectTrigger id="academic-type"><SelectValue /></SelectTrigger><SelectContent>{academicTypes.map(type => <SelectItem key={type} value={type}>{type}</SelectItem>)}</SelectContent></Select></div>
      <div className="space-y-2"><Label htmlFor="academic-year">Academic year{value.academicType === "Engineering semester marks card" ? " *" : ""}</Label><Input id="academic-year" placeholder="2025–2026" maxLength={30} {...field("academicYear")} /></div>
      {value.academicType === "Engineering semester marks card" && <div className="space-y-2"><Label htmlFor="academic-semester">Semester *</Label><Select value={value.semester} onValueChange={semester => onChange({ ...value, semester })}><SelectTrigger id="academic-semester"><SelectValue placeholder="Select semester" /></SelectTrigger><SelectContent>{Array.from({ length: 8 }, (_, i) => <SelectItem key={i} value={String(i + 1)}>Semester {i + 1}</SelectItem>)}</SelectContent></Select></div>}
    </>}
    <div className="space-y-2 sm:col-span-2"><Label htmlFor="document-credential">Credential ID <span className="text-muted-foreground">(optional)</span></Label><Input id="document-credential" maxLength={200} {...field("credentialId")} /></div>
    <div className="space-y-2 sm:col-span-2"><Label htmlFor="document-url">Verification URL <span className="text-muted-foreground">(optional)</span></Label><Input id="document-url" type="url" placeholder="https://" {...field("verificationUrl")} /></div>
    <div className="space-y-2 sm:col-span-2"><Label htmlFor="document-description">Description <span className="text-muted-foreground">(optional)</span></Label><Textarea id="document-description" rows={3} maxLength={3000} {...field("description")} /></div>
  </div>;
}