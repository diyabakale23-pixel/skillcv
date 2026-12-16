import { Link } from "@tanstack/react-router";
import type { ResumeRecord, ResumeUpload } from "@/lib/api";
import { formatDate } from "./common";

export type Source = { kind: "resume" | "upload"; id: string } | null;
export const sourceKey = (s: Source) => (s ? `${s.kind === "resume" ? "r" : "u"}:${s.id}` : "");
export const parseSource = (v: string): Source =>
  v.startsWith("r:")
    ? { kind: "resume", id: v.slice(2) }
    : v.startsWith("u:")
      ? { kind: "upload", id: v.slice(2) }
      : null;

/** Choose one of the user's saved resumes or uploaded files. Nothing is pre-selected. */
export function SourceSelect({
  id,
  resumes,
  uploads,
  value,
  onChange,
}: {
  id: string;
  resumes: ResumeRecord[];
  uploads: ResumeUpload[];
  value: Source;
  onChange: (s: Source) => void;
}) {
  if (!resumes.length && !uploads.length) {
    return (
      <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
        You have no resumes yet.{" "}
        <Link to="/builder" className="text-teal-bright underline">
          Create one
        </Link>{" "}
        or{" "}
        <Link to="/upload" className="text-teal-bright underline">
          upload one
        </Link>{" "}
        first.
      </p>
    );
  }
  return (
    <select
      id={id}
      className="h-10 w-full rounded-md border bg-input px-3 text-sm"
      value={sourceKey(value)}
      onChange={(e) => onChange(parseSource(e.target.value))}
    >
      <option value="">Select a resume…</option>
      {resumes.length > 0 && (
        <optgroup label="Saved resumes">
          {resumes.map((r) => (
            <option key={r.id} value={`r:${r.id}`}>
              {r.label}
              {r.targetRole ? ` — ${r.targetRole}` : ""}
            </option>
          ))}
        </optgroup>
      )}
      {uploads.length > 0 && (
        <optgroup label="Uploaded files">
          {uploads.map((u) => (
            <option key={u.id} value={`u:${u.id}`}>
              {u.fileName} ({formatDate(u.createdAt)}){u.hasText ? "" : " – no text"}
            </option>
          ))}
        </optgroup>
      )}
    </select>
  );
}
