export const documentCategories = ["Academic Marks Cards", "Skill Certificates", "Internship Certificates", "Workshop Certificates", "Hackathon Certificates", "Other Achievements"] as const;
export type DocumentCategory = typeof documentCategories[number];
export const academicTypes = ["10th marks card", "12th / PUC marks card", "Diploma marks card", "Engineering semester marks card", "Consolidated marks card", "Other academic document"] as const;
export const maxDocumentBytes = 10 * 1024 * 1024;
// Browsers/OSes report a few aliases for the same format; extension + file signature are checked too.
const pdfTypes = ["application/pdf", "application/x-pdf", "application/acrobat", "application/vnd.pdf", "text/pdf"];
const docTypes = ["application/msword", "application/vnd.ms-word", "application/x-msword", "application/doc", "application/vnd.msword"];
const docxTypes = ["application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/vnd.ms-word.document.12", "application/zip", "application/x-zip-compressed"];
const pngTypes = ["image/png", "image/x-png"];
const jpegTypes = ["image/jpeg", "image/jpg", "image/pjpeg"];
/** "AICTE_internship-certificate.pdf" → "AICTE internship certificate" (a starting point the user can edit). */
export function nameFromFile(fileName: string): string {
  return fileName.replace(/\.[^.]+$/, "").replace(/[_\-]+/g, " ").replace(/\s+/g, " ").trim();
}
export const documentExtensions = ["pdf", "doc", "docx", "jpg", "jpeg", "png"] as const;
export const documentAccept = documentExtensions.map(e => `.${e}`).join(",");
export const documentFormatsLabel = "PDF, DOC, DOCX, JPG, JPEG, PNG";
/** Only PDFs and images can be shown in the browser; Word files are download-only. */
export const isPreviewable = (fileType: string) => fileType === "application/pdf" || fileType.startsWith("image/");
export const fileKey = (file: Pick<File, "name" | "size">) => `${file.name.toLowerCase()}:${file.size}`;

export interface DocumentDetails {
  name: string;
  organization: string;
  category: DocumentCategory;
  issueDate: string;
  expiryDate: string;
  credentialId: string;
  verificationUrl: string;
  description: string;
  academicType: string;
  academicYear: string;
  semester: string;
}
/** A document as stored by the API. `url` serves the file (session cookie required). */
export interface CareerDocument extends DocumentDetails {
  id: string;
  fileName: string;
  fileType: string;
  fileSize: number;
  url: string;
  createdAt: number;
  inResume: boolean;
}

export function toDetails(d: DocumentDetails): DocumentDetails {
  const { name, organization, category, issueDate, expiryDate, credentialId, verificationUrl, description, academicType, academicYear, semester } = d;
  return { name, organization, category, issueDate, expiryDate, credentialId, verificationUrl, description, academicType, academicYear, semester };
}
/** The API stores no academic type for non-academic documents; the form wants a default. */
export function fromApi(d: CareerDocument): CareerDocument {
  return { ...d, academicType: d.academicType || "10th marks card" };
}

export function emptyDetails(name = "", category: DocumentCategory = "Skill Certificates"): DocumentDetails {
  return { name, category, organization: "", issueDate: "", expiryDate: "", credentialId: "", verificationUrl: "", description: "", academicType: "10th marks card", academicYear: "", semester: "" };
}
export function safeVerificationUrl(value: string): string | null {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : null;
  } catch { return null; }
}
export function detailsError(d: DocumentDetails): string | null {
  if (!d.name.trim()) return "Enter a document name.";
  if (!d.organization.trim()) return "Enter the issuing organization.";
  if (!d.issueDate) return "Choose an issue date.";
  if (d.expiryDate && d.expiryDate < d.issueDate) return "Expiry date cannot be before the issue date.";
  if (d.verificationUrl && !safeVerificationUrl(d.verificationUrl)) return "Enter a valid http:// or https:// verification URL.";
  if (d.category === "Academic Marks Cards" && d.academicType === "Engineering semester marks card" && (!d.academicYear.trim() || !d.semester)) return "Enter the academic year and semester.";
  return null;
}
export function fileError(file: Pick<File, "name" | "size" | "type">): string | null {
  const extension = file.name.split(".").pop()?.toLowerCase();
  if (!extension || !(documentExtensions as readonly string[]).includes(extension)) return "Only PDF, DOC, DOCX, JPG, JPEG and PNG files are supported.";
  const accepted = extension === "pdf" ? pdfTypes : extension === "doc" ? docTypes : extension === "docx" ? docxTypes : extension === "png" ? pngTypes : jpegTypes;
  if (file.type && !accepted.includes(file.type)) return "The file type does not match its extension.";
  if (!file.size) return "This file is empty.";
  if (file.size > maxDocumentBytes) return "Each file must be 10 MB or smaller.";
  return null;
}
export function validSignature(bytes: Uint8Array, filename: string): boolean {
  const ext = filename.split(".").pop()?.toLowerCase();
  if (ext === "pdf") return [37, 80, 68, 70, 45].every((byte, i) => bytes[i] === byte);
  if (ext === "doc") return [0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1].every((byte, i) => bytes[i] === byte);
  if (ext === "docx") return [0x50, 0x4b, 0x03, 0x04].every((byte, i) => bytes[i] === byte);
  if (ext === "png") return [137, 80, 78, 71, 13, 10, 26, 10].every((byte, i) => bytes[i] === byte);
  return (ext === "jpg" || ext === "jpeg") && bytes[0] === 255 && bytes[1] === 216 && bytes[2] === 255;
}
export function filterDocuments(documents: CareerDocument[], query: string, category: string, sort: string) {
  const term = query.trim().toLowerCase();
  return documents.filter(d => (category === "all" || d.category === category) && [d.name, d.organization, d.credentialId, d.academicYear, d.semester, d.academicType].some(value => value.toLowerCase().includes(term)))
    .sort((a, b) => sort === "oldest" ? a.createdAt - b.createdAt : b.createdAt - a.createdAt);
}
export function selectedCertifications(documents: CareerDocument[], ids: string[]) {
  return documents.filter(d => d.category !== "Academic Marks Cards" && ids.includes(d.id));
}
export function formatDocumentDate(value: string) {
  return value ? new Intl.DateTimeFormat("en", { year: "numeric", month: "short", day: "numeric" }).format(new Date(`${value}T12:00:00`)) : "Not provided";
}
export function formatFileSize(bytes: number) {
  return bytes < 1024 * 1024 ? `${Math.ceil(bytes / 1024)} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}