import type { CareerDocument, DocumentDetails } from "@/lib/documents";
import { fromApi, toDetails } from "@/lib/documents";
import type { ResumeContent } from "@/lib/resume";
import type { CustomTemplateRecord, TemplateId, TemplateInput } from "@/lib/templates";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export interface User { id: string; name: string; email: string; location: string; target_role: string; created_at: string }
export interface CompletionItem { key: string; label: string; done: boolean; optional: boolean; tip: string }
export interface Completion { percent: number; sections: CompletionItem[] }
export interface ResumeRecord { id: string; label: string; targetRole: string; template: TemplateId; content: ResumeContent; completion: Completion; versionCount: number; createdAt: number; updatedAt: number }
export interface ResumeInput { label: string; target_role: string; template: TemplateId; content: ResumeContent; source_upload_id?: string }
export interface ResumeUpload { id: string; fileName: string; fileSize: number; createdAt: number; fileType: string; textLength: number; hasText: boolean }
export interface ResumeUploadDetail extends ResumeUpload { parsed: Partial<ResumeContent>; notes: string[]; extractedText: string }
export interface VersionInfo { id: string; versionNo: number; label: string; createdAt: number }
export interface FieldChange { field: string; before: string; after: string }

export interface AtsComponent { key: string; label: string; max: number; earned: number; applicable: boolean; detail: string }
export interface AtsKeyword { term: string; type: "skill" | "term"; count: number; found: boolean }
export interface AtsResult {
  method: string; score: number; label: string; job_title: string; components: AtsComponent[];
  keywords: { matched: AtsKeyword[]; missing: AtsKeyword[]; match_percent: number; total: number };
  skills: { required: string[]; matched: string[]; missing: string[]; in_resume: string[] };
  quality: { section: string; status: "good" | "warning" | "missing" | "optional"; message: string }[];
  suggestions: { category: string; priority: "high" | "medium" | "low"; text: string }[];
  stats: { resume_words: number; job_description_words: number; bullets: number; action_verb_bullets: number; quantified_bullets: number };
  limitations: string[];
}
export interface AtsSummary { id: string; score: number; jobTitle: string; resumeLabel: string; resumeId: string | null; uploadId: string | null; jobDescriptionId: string | null; createdAt: number; label: string }
export interface AtsReport extends AtsSummary { jobDescription: string; result: AtsResult }
export interface AtsRequest { resume_id?: string; upload_id?: string; job_description: string; job_description_id?: string; job_title: string }

export type Importance = "critical" | "important" | "nice";
export interface GuideResource { title: string; url: string; type?: string }
export interface RoadmapItem { priority: number; skill: string; status: "missing" | "improve"; importance: Importance; alternatives: string[]; why: string; topics: string[]; exercises: string[]; project: string; resources: GuideResource[]; source: "catalogue" | "ai" | "none" }
export interface SkillGapResult {
  mode: "ai" | "rule-based"; role: string; experience_level: string; method: string; match_percent: number; scoring: string;
  existing_skills: string[]; levels: Record<string, string>;
  required: { skill: string; importance: Importance; any_of: string[]; status: "matched" | "improve" | "missing"; matched_with: string | null; level: string; source?: string }[];
  matched: string[]; improve: string[]; missing: string[]; recommended: { skill: string; importance: Importance }[];
  roadmap: RoadmapItem[]; suggested_projects: { skill: string; idea: string }[];
  plan: { summary: string; steps: { focus: string; skills: string[]; activities: string[]; outcome: string }[] } | null; notes: string[];
}
export interface SkillGapSummary { id: string; role: string; mode: string; matchPercent: number; experienceLevel: string; matched: number; improve: number; missing: number; createdAt: number }
export interface SkillGapRequest { role: string; mode: "ai" | "rules"; resume_id?: string; upload_id?: string; skills: { name: string; level: string }[]; experience_level: string; job_description: string }
export interface LearningItem { id: string; skill: string; role: string; status: "in_progress" | "completed"; doneItems: string[]; notes: string; updatedAt: number }
export interface JobItem { id: string; title: string; company: string; url: string; status: string; resumeId: string | null; createdAt: number; updatedAt: number; description?: string }
export interface JobInput { title: string; company: string; url: string; description: string; status: string; resume_id: string | null }
export interface AiStatus { configured: boolean; model: string | null; message: string }
export interface Dashboard {
  user: { name: string; targetRole: string };
  resumes: { created: number; uploaded: number; documents: number; jobs: number; recent: { id: string; label: string; updatedAt: number; completion: number } | null };
  ats: { count: number; latest: { id: string; score: number; jobTitle: string; createdAt: number } | null; average: number | null; history: { score: number; createdAt: number }[] };
  skills: { count: number; latest: { id: string; role: string; matchPercent: number; mode: string; matched: number; improve: number; missing: number; createdAt: number } | null; learning: { inProgress: number; completed: number } };
  activity: { type: string; title: string; at: number; id: string }[];
}

let onUnauthorized: (() => void) | null = null;
/** AuthProvider registers this so an expired session sends the user back to /login. */
export function setUnauthorizedHandler(handler: (() => void) | null) { onUnauthorized = handler; }

/** FastAPI sends {detail: "text"} for our errors and {detail: [{loc, msg}]} for schema errors. */
/** Message to show for a caught error: the server's own explanation (ApiError) or a fallback. */
export function errText(error: unknown, fallback: string): string {
  return error instanceof Error && error.message.trim() ? error.message : fallback;
}

export function errorMessage(body: unknown, fallback: string): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0] as { loc?: unknown[]; msg?: string };
    const field = first.loc?.filter((part): part is string => typeof part === "string" && part !== "body").at(-1);
    if (first.msg) return field ? `${field.replace(/_/g, " ")}: ${first.msg}` : first.msg;
  }
  return fallback;
}

async function request<T>(path: string, init: RequestInit = {}, opts: { auth?: boolean } = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { credentials: "same-origin", ...init });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    if (response.status === 401 && opts.auth !== false) onUnauthorized?.();
    throw new ApiError(response.status, errorMessage(body, `Something went wrong (${response.status}).`));
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const json = (method: string, body: unknown): RequestInit => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

export const api = {
  // auth: a 401 here means "wrong credentials / not signed in", not "session expired"
  register: (name: string, email: string, password: string) => request<User>("/auth/register", json("POST", { name, email, password }), { auth: false }),
  login: (email: string, password: string) => request<User>("/auth/login", json("POST", { email, password }), { auth: false }),
  logout: () => request<void>("/auth/logout", { method: "POST" }, { auth: false }),
  me: () => request<User>("/auth/me", {}, { auth: false }),

  updateProfile: (profile: { name: string; location: string; target_role: string }) => request<User>("/users/me", json("PUT", profile)),
  deleteAccount: (password: string) => request<void>("/users/me/delete", json("POST", { password })),

  documents: {
    list: async () => (await request<CareerDocument[]>("/documents")).map(fromApi),
    upload: async (details: DocumentDetails, file: File) => {
      const form = new FormData();
      for (const [key, value] of Object.entries(toDetails(details))) form.append(key, value);
      form.append("file", file);
      return fromApi(await request<CareerDocument>("/documents", { method: "POST", body: form }));
    },
    update: async (id: string, details: DocumentDetails) => fromApi(await request<CareerDocument>(`/documents/${id}`, json("PUT", toDetails(details)))),
    remove: (id: string) => request<void>(`/documents/${id}`, { method: "DELETE" }),
    setCertification: async (id: string, selected: boolean) => fromApi(await request<CareerDocument>(`/documents/${id}/certification`, json("PUT", { selected }))),
  },

  resumes: {
    list: () => request<ResumeRecord[]>("/resumes"),
    get: (id: string) => request<ResumeRecord>(`/resumes/${id}`),
    create: (data: ResumeInput) => request<ResumeRecord>("/resumes", json("POST", data)),
    update: (id: string, data: ResumeInput) => request<ResumeRecord>(`/resumes/${id}`, json("PUT", data)),
    remove: (id: string) => request<void>(`/resumes/${id}`, { method: "DELETE" }),
    duplicate: (id: string) => request<ResumeRecord>(`/resumes/${id}/duplicate`, { method: "POST" }),
    versions: (id: string) => request<VersionInfo[]>(`/resumes/${id}/versions`),
    saveVersion: (id: string, label: string) => request<VersionInfo>(`/resumes/${id}/versions`, json("POST", { label })),
    compare: (id: string, a: string, b = "current") => request<{ changes: FieldChange[] }>(`/resumes/${id}/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`),
    restore: (id: string, versionId: string) => request<ResumeRecord>(`/resumes/${id}/versions/${versionId}/restore`, { method: "POST" }),
    /** Server-rendered PDF/DOCX of exactly the content you pass (saved or not). */
    export: async (content: ResumeContent, template: TemplateId, format: "pdf" | "docx"): Promise<{ blob: Blob; filename: string }> => {
      let response: Response;
      try { response = await fetch("/api/resume-export", { credentials: "same-origin", ...json("POST", { content, template, format }) }); }
      catch { throw new ApiError(0, "Can't reach the server. Check your connection and try again."); }
      if (!response.ok) {
        if (response.status === 401) onUnauthorized?.();
        throw new ApiError(response.status, errorMessage(await response.json().catch(() => null), `Export failed (${response.status}).`));
      }
      const name = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") ?? "")?.[1] ?? `resume.${format}`;
      return { blob: await response.blob(), filename: name };
    },
  },
  templates: {
    list: () => request<CustomTemplateRecord[]>("/templates"),
    create: (data: TemplateInput) => request<CustomTemplateRecord>("/templates", json("POST", data)),
    update: (id: string, data: TemplateInput) => request<CustomTemplateRecord>(`/templates/${id}`, json("PUT", data)),
    remove: (id: string) => request<void>(`/templates/${id}`, { method: "DELETE" }),
  },
  resumeUploads: {
    list: () => request<ResumeUpload[]>("/resume-uploads"),
    get: (id: string) => request<ResumeUploadDetail>(`/resume-uploads/${id}`),
    upload: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return request<ResumeUploadDetail>("/resume-uploads", { method: "POST", body: form });
    },
    remove: (id: string) => request<void>(`/resume-uploads/${id}`, { method: "DELETE" }),
    fileUrl: (id: string, download = true) => `/api/resume-uploads/${id}/file?download=${download}`,
  },
  ats: {
    analyze: (body: AtsRequest) => request<AtsReport>("/ats/analyze", json("POST", body)),
    reports: () => request<AtsSummary[]>("/ats/reports"),
    report: (id: string) => request<AtsReport>(`/ats/reports/${id}`),
    remove: (id: string) => request<void>(`/ats/reports/${id}`, { method: "DELETE" }),
  },
  skillGap: {
    roles: () => request<{ suggestions: string[] }>("/skill-gap/roles"),
    analyze: (body: SkillGapRequest) => request<SkillGapSummary & { result: SkillGapResult }>("/skill-gap/analyze", json("POST", body)),
    reports: () => request<SkillGapSummary[]>("/skill-gap/reports"),
    report: (id: string) => request<SkillGapSummary & { result: SkillGapResult }>(`/skill-gap/reports/${id}`),
    remove: (id: string) => request<void>(`/skill-gap/reports/${id}`, { method: "DELETE" }),
  },
  learning: {
    list: () => request<LearningItem[]>("/learning"),
    save: (item: { skill: string; role: string; status: string; done_items: string[]; notes: string }) => request<LearningItem>("/learning", json("PUT", item)),
    remove: (id: string) => request<void>(`/learning/${id}`, { method: "DELETE" }),
  },
  jobs: {
    list: () => request<JobItem[]>("/jobs"),
    get: (id: string) => request<JobItem & { reports: AtsSummary[] }>(`/jobs/${id}`),
    create: (b: JobInput) => request<JobItem>("/jobs", json("POST", b)),
    update: (id: string, b: JobInput) => request<JobItem>(`/jobs/${id}`, json("PUT", b)),
    remove: (id: string) => request<void>(`/jobs/${id}`, { method: "DELETE" }),
  },
  ai: {
    status: () => request<AiStatus>("/ai/status"),
  },
  dashboard: () => request<Dashboard>("/dashboard"),
  changePassword: (current_password: string, new_password: string) => request<void>("/users/me/password", json("PUT", { current_password, new_password })),
  changeEmail: (email: string, password: string) => request<User>("/users/me/email", json("PUT", { email, password })),
  deleteMyData: (password: string) => request<void>("/users/me/delete-data", json("POST", { password })),
};

/** Save a Blob the API returned (e.g. an exported PDF). */
export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
