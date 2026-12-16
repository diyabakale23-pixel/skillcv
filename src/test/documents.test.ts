import { describe, expect, it } from "vitest";
import { detailsError, isPreviewable, emptyDetails, fileError, fileKey, filterDocuments, fromApi, maxDocumentBytes, nameFromFile, safeVerificationUrl, selectedCertifications, toDetails, validSignature, type CareerDocument } from "@/lib/documents";

const certificate = (id: string, createdAt = 1): CareerDocument => ({ ...emptyDetails(`Certificate ${id}`), organization: "Skill Academy", issueDate: "2026-11-23", id, createdAt, fileName: `${id}.pdf`, fileType: "application/pdf", fileSize: 8, url: `/api/documents/${id}/file`, inResume: false });
describe("document rules", () => {
  it("accepts PDF, DOC, DOCX, JPG, JPEG and PNG", () => {
    const docx = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
    for (const [extension, type] of [["pdf", "application/pdf"], ["doc", "application/msword"], ["docx", docx], ["jpg", "image/jpeg"], ["jpeg", "image/jpeg"], ["png", "image/png"]]) expect(fileError({ name: `certificate.${extension}`, type: type ?? "", size: 100 })).toBeNull();
    // browsers often leave the type empty for Word files
    expect(fileError({ name: "certificate.docx", type: "", size: 100 })).toBeNull();
    expect(fileError({ name: "certificate.docx", type: "image/png", size: 100 })).toMatch(/does not match/);
  });
  it("rejects unsupported file types", () => {
    for (const name of ["virus.exe", "notes.txt", "sheet.xlsx", "page.html", "archive.zip", "noextension"]) expect(fileError({ name, type: "", size: 100 })).toMatch(/Only PDF, DOC, DOCX/);
  });
  it("checks the file signature of Word documents", () => {
    expect(validSignature(Uint8Array.from([0x50, 0x4b, 0x03, 0x04, 0]), "cv.docx")).toBe(true);
    expect(validSignature(Uint8Array.from([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]), "cv.doc")).toBe(true);
    expect(validSignature(Uint8Array.from([0x25, 0x50, 0x44, 0x46, 0x2d]), "cv.docx")).toBe(false);
    expect(validSignature(Uint8Array.from([0x50, 0x4b, 0x03, 0x04]), "cv.doc")).toBe(false);
  });
  it("previews only PDFs and images", () => {
    expect(isPreviewable("application/pdf")).toBe(true);
    expect(isPreviewable("image/png")).toBe(true);
    expect(isPreviewable("application/msword")).toBe(false);
  });
  it("validates the 10 MB per-file limit independently of document count", () => {
    expect(maxDocumentBytes).toBe(10 * 1024 * 1024);
    expect(fileError({ name: "certificate.pdf", type: "application/pdf", size: maxDocumentBytes })).toBeNull();
    expect(fileError({ name: "certificate.pdf", type: "application/pdf", size: maxDocumentBytes + 1 })).toMatch(/10 MB/);
  });
  it("does not restrict the number of documents", () => {
    const documents = Array.from({ length: 1001 }, (_, i) => certificate(String(i), i));
    expect(filterDocuments(documents, "", "all", "newest")).toHaveLength(1001);
  });
  it("rejects empty files, MIME mismatches and disguised contents", () => {
    expect(fileError({ name: "fake.pdf", type: "image/png", size: 100 })).not.toBeNull();
    expect(fileError({ name: "empty.png", type: "image/png", size: 0 })).not.toBeNull();
    expect(validSignature(new TextEncoder().encode("not a pdf"), "fake.pdf")).toBe(false);
    expect(validSignature(new TextEncoder().encode("%PDF-1.4"), "resume.pdf")).toBe(true);
    expect(validSignature(new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]), "a.png")).toBe(true);
    expect(validSignature(new Uint8Array([255, 216, 255]), "a.jpeg")).toBe(true);
  });
  it("only includes explicitly selected certificates, not academic documents", () => {
    const documents = [certificate("a"), certificate("b"), { ...certificate("academic"), category: "Academic Marks Cards" as const }];
    expect(selectedCertifications(documents, [])).toEqual([]);
    expect(selectedCertifications(documents, ["b", "academic"]).map(d => d.id)).toEqual(["b"]);
  });
  it("supports multiple engineering semesters organized by year and semester", () => {
    const first = { ...certificate("semester1"), category: "Academic Marks Cards" as const, academicType: "Engineering semester marks card", academicYear: "2025–2026", semester: "1" };
    expect(detailsError({ ...first, academicYear: "" })).toMatch(/academic year/);
    expect(detailsError(first)).toBeNull();
    expect(filterDocuments([first, { ...first, id: "semester2", semester: "2" }], "2025–2026", "Academic Marks Cards", "newest")).toHaveLength(2);
  });
  it("makes expiry date, credential ID, verification URL and description optional", () => {
    expect(detailsError(certificate("a"))).toBeNull();
    expect(detailsError({ ...certificate("a"), expiryDate: "2026-01-01" })).toMatch(/before/);
  });
  it("only allows web verification links", () => {
    expect(safeVerificationUrl("javascript:alert(1)")).toBeNull();
    expect(safeVerificationUrl("https://example.com/credential")).toBe("https://example.com/credential");
  });
  it("filters by category and name or organization and sorts newest/oldest", () => {
    const documents = [certificate("old", 1), certificate("new", 2)];
    expect(filterDocuments(documents, "academy", "Skill Certificates", "newest").map(d => d.id)).toEqual(["new", "old"]);
    expect(filterDocuments(documents, "", "all", "oldest").map(d => d.id)).toEqual(["old", "new"]);
    expect(filterDocuments(documents, "new", "Academic Marks Cards", "newest")).toEqual([]);
  });
  it("sends only document details to the API, never server-managed fields", () => {
    const sent = toDetails(certificate("a"));
    expect(Object.keys(sent).sort()).toEqual(["academicType", "academicYear", "category", "credentialId", "description", "expiryDate", "issueDate", "name", "organization", "semester", "verificationUrl"]);
  });
  it("gives non-academic documents a default academic type for the edit form", () => {
    expect(fromApi({ ...certificate("a"), academicType: "" }).academicType).toBe("10th marks card");
    expect(fromApi({ ...certificate("a"), academicType: "Diploma marks card" }).academicType).toBe("Diploma marks card");
  });
  it("accepts the MIME aliases some browsers report for PDFs and JPEGs", () => {
    expect(fileError({ name: "a.pdf", type: "application/x-pdf", size: 10 })).toBeNull();
    expect(fileError({ name: "a.jpg", type: "image/pjpeg", size: 10 })).toBeNull();
    expect(fileError({ name: "a.pdf", type: "text/html", size: 10 })).not.toBeNull();
  });
  it("derives a readable default name and detects duplicate picks", () => {
    expect(nameFromFile("AICTE_internship-certificate.pdf")).toBe("AICTE internship certificate");
    expect(fileKey({ name: "A.pdf", size: 5 })).toBe(fileKey({ name: "a.PDF", size: 5 }));
  });
});
