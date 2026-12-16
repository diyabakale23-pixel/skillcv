import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "@/lib/api";
import { type CareerDocument, type DocumentDetails, selectedCertifications } from "@/lib/documents";
import { useAuth } from "./AuthProvider";

interface DocumentsState {
  documents: CareerDocument[];
  selectedIds: string[];
  status: "idle" | "loading" | "ready" | "error";
  error: string;
  reload: () => void;
  uploadDocument: (details: DocumentDetails, file: File) => Promise<CareerDocument>;
  updateDocument: (document: CareerDocument) => Promise<void>;
  deleteDocument: (id: string) => Promise<void>;
  toggleCertification: (id: string) => Promise<void>;
  certifications: CareerDocument[];
}
const DocumentsContext = createContext<DocumentsState | null>(null);

// Documents are stored by the Python API (MySQL + disk), scoped to the signed-in user.
export function DocumentsProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const userId = user?.id;
  const [documents, setDocuments] = useState<CareerDocument[]>([]);
  const [status, setStatus] = useState<DocumentsState["status"]>("idle");
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!userId) { setDocuments([]); setStatus("idle"); setError(""); return; }
    let cancelled = false;
    setStatus("loading");
    api.documents.list()
      .then(items => { if (!cancelled) { setDocuments(items); setStatus("ready"); setError(""); } })
      .catch((e: unknown) => { if (!cancelled) { setStatus("error"); setError(e instanceof Error ? e.message : "Could not load your documents."); } });
    return () => { cancelled = true; };
  }, [userId, attempt]);

  const replace = (item: CareerDocument) => setDocuments(current => current.map(d => d.id === item.id ? item : d));
  const selectedIds = documents.filter(d => d.inResume).map(d => d.id);

  const reload = useCallback(() => setAttempt(n => n + 1), []);
  async function uploadDocument(details: DocumentDetails, file: File) {
    const created = await api.documents.upload(details, file);
    setDocuments(current => [...current, created]);
    return created;
  }
  async function updateDocument(item: CareerDocument) { replace(await api.documents.update(item.id, item)); }
  async function deleteDocument(id: string) {
    await api.documents.remove(id);
    setDocuments(current => current.filter(d => d.id !== id));
  }
  async function toggleCertification(id: string) {
    const item = documents.find(d => d.id === id);
    if (item) replace(await api.documents.setCertification(id, !item.inResume));
  }

  return <DocumentsContext.Provider value={{ documents, selectedIds, status, error, reload, uploadDocument, updateDocument, deleteDocument, toggleCertification, certifications: selectedCertifications(documents, selectedIds) }}>{children}</DocumentsContext.Provider>;
}
export function useDocuments() {
  const context = useContext(DocumentsContext);
  if (!context) throw new Error("DocumentsProvider is required");
  return context;
}
