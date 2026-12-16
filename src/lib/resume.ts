/** Structured resume content. Mirrors backend/app/resume_schema.py. Nothing here is sample data. */
import type { CareerDocument } from "@/lib/documents";

export interface Personal {
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  portfolio: string;
}
export interface Professional {
  job_title: string;
  summary: string;
  objective: string;
}
export interface Education {
  degree: string;
  specialization: string;
  institution: string;
  start_year: string;
  end_year: string;
  grade: string;
}
export interface Experience {
  company: string;
  title: string;
  employment_type: string;
  start_date: string;
  end_date: string;
  current: boolean;
  responsibilities: string;
  achievements: string;
}
export interface Skills {
  languages: string[];
  frameworks: string[];
  databases: string[];
  tools: string[];
  other: string[];
}
export interface Project {
  title: string;
  description: string;
  technologies: string[];
  url: string;
  github: string;
}
export interface Certification {
  name: string;
  issuer: string;
  issue_date: string;
  url: string;
}
export interface Additional {
  achievements: string[];
  awards: string[];
  workshops: string[];
  internships: string[];
  languages_known: string[];
  extracurricular: string[];
}
export interface ResumeContent {
  personal: Personal;
  professional: Professional;
  education: Education[];
  experience: Experience[];
  skills: Skills;
  soft_skills: string[];
  projects: Project[];
  certifications: Certification[];
  additional: Additional;
}

export const emptyEducation = (): Education => ({
  degree: "",
  specialization: "",
  institution: "",
  start_year: "",
  end_year: "",
  grade: "",
});
export const emptyExperience = (): Experience => ({
  company: "",
  title: "",
  employment_type: "",
  start_date: "",
  end_date: "",
  current: false,
  responsibilities: "",
  achievements: "",
});
export const emptyProject = (): Project => ({
  title: "",
  description: "",
  technologies: [],
  url: "",
  github: "",
});
export const emptyCertification = (): Certification => ({
  name: "",
  issuer: "",
  issue_date: "",
  url: "",
});

export function emptyContent(): ResumeContent {
  return {
    personal: {
      full_name: "",
      email: "",
      phone: "",
      location: "",
      linkedin: "",
      github: "",
      portfolio: "",
    },
    professional: { job_title: "", summary: "", objective: "" },
    education: [],
    experience: [],
    skills: { languages: [], frameworks: [], databases: [], tools: [], other: [] },
    soft_skills: [],
    projects: [],
    certifications: [],
    additional: {
      achievements: [],
      awards: [],
      workshops: [],
      internships: [],
      languages_known: [],
      extracurricular: [],
    },
  };
}

/** Fill any missing keys (e.g. from older saved data) so the UI never sees undefined. */
export function normalizeContent(raw: Partial<ResumeContent> | null | undefined): ResumeContent {
  const e = emptyContent();
  const r = (raw ?? {}) as Partial<ResumeContent>;
  return {
    personal: { ...e.personal, ...r.personal },
    professional: { ...e.professional, ...r.professional },
    education: (r.education ?? []).map((x) => ({ ...emptyEducation(), ...x })),
    experience: (r.experience ?? []).map((x) => ({ ...emptyExperience(), ...x })),
    skills: { ...e.skills, ...r.skills },
    soft_skills: r.soft_skills ?? [],
    projects: (r.projects ?? []).map((x) => ({ ...emptyProject(), ...x })),
    certifications: (r.certifications ?? []).map((x) => ({ ...emptyCertification(), ...x })),
    additional: { ...e.additional, ...r.additional },
  };
}

export const hasText = (s: string) => s.trim().length > 0;
const anySkills = (c: ResumeContent) =>
  Object.values(c.skills).some((a) => a.length) || c.soft_skills.length > 0;

export function sectionsPresent(c: ResumeContent) {
  const a = c.additional;
  return {
    summary: hasText(c.professional.summary) || hasText(c.professional.objective),
    experience: c.experience.some((x) => hasText(x.company) || hasText(x.title)),
    education: c.education.some((e) => hasText(e.degree) || hasText(e.institution)),
    skills: anySkills(c),
    projects: c.projects.some((p) => hasText(p.title)),
    certifications: c.certifications.some((x) => hasText(x.name)),
    additional: Object.values(a).some((v) => v.length > 0),
  };
}

export function isBlank(c: ResumeContent): boolean {
  const p = c.personal,
    pr = c.professional;
  return !(
    Object.values(p).some(hasText) ||
    hasText(pr.job_title) ||
    Object.values(sectionsPresent(c)).some(Boolean)
  );
}

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
const PHONE = /^[+()\d][\d\s().-]{5,}$/;
const URL_RE = /^https?:\/\/[^\s/$.?#][^\s]*$/i;
export const isUrl = (v: string) => URL_RE.test(v);

/** Same rules as the server (validate_content). The server stays the authority. */
export function validateContent(c: ResumeContent): string[] {
  const errs: string[] = [];
  const p = c.personal;
  if (p.email && !EMAIL.test(p.email)) errs.push("Enter a valid email address.");
  if (p.phone && !PHONE.test(p.phone))
    errs.push("Enter a valid phone number (digits, spaces, +, -, brackets).");
  for (const [label, v] of [
    ["LinkedIn", p.linkedin],
    ["GitHub", p.github],
    ["Portfolio", p.portfolio],
  ] as const)
    if (v && !isUrl(v)) errs.push(`${label} URL must start with http:// or https://.`);
  c.education.forEach((e, i) => {
    for (const [label, y] of [
      ["start year", e.start_year],
      ["graduation year", e.end_year],
    ] as const)
      if (y && !(/^\d{4}$/.test(y) && +y >= 1950 && +y <= 2100))
        errs.push(`Education ${i + 1}: enter a valid ${label} (e.g. 2024).`);
    if (/^\d{4}$/.test(e.start_year) && /^\d{4}$/.test(e.end_year) && +e.end_year < +e.start_year)
      errs.push(`Education ${i + 1}: graduation year can't be before the start year.`);
  });
  c.experience.forEach((x, i) => {
    const any =
      hasText(x.company) ||
      hasText(x.title) ||
      hasText(x.responsibilities) ||
      hasText(x.achievements);
    if (any && !(hasText(x.company) && hasText(x.title)))
      errs.push(`Experience ${i + 1}: enter both a company and a job title (or remove the entry).`);
  });
  c.projects.forEach((pr, i) => {
    if (
      (hasText(pr.description) || pr.technologies.length || pr.url || pr.github) &&
      !hasText(pr.title)
    )
      errs.push(`Project ${i + 1}: enter a project title (or remove the entry).`);
    if (pr.url && !isUrl(pr.url))
      errs.push(`Project ${i + 1}: project URL must start with http:// or https://.`);
    if (pr.github && !isUrl(pr.github))
      errs.push(`Project ${i + 1}: GitHub URL must start with http:// or https://.`);
  });
  c.certifications.forEach((x, i) => {
    if ((x.issuer || x.url || x.issue_date) && !hasText(x.name))
      errs.push(`Certification ${i + 1}: enter the certification name (or remove the entry).`);
    if (x.url && !isUrl(x.url))
      errs.push(`Certification ${i + 1}: credential URL must start with http:// or https://.`);
  });
  return errs;
}

export interface CompletionItem {
  key: string;
  label: string;
  done: boolean;
  optional: boolean;
  tip: string;
}
export function completion(c: ResumeContent): { percent: number; sections: CompletionItem[] } {
  const s = sectionsPresent(c);
  const items: [string, string, boolean, boolean, string][] = [
    [
      "contact",
      "Contact details",
      hasText(c.personal.full_name) && hasText(c.personal.email),
      false,
      "Add your full name and email so recruiters can reach you.",
    ],
    [
      "title",
      "Target job title",
      hasText(c.professional.job_title),
      false,
      "State the role you are applying for.",
    ],
    [
      "summary",
      "Professional summary",
      hasText(c.professional.summary),
      false,
      "Write 2-4 sentences about your strengths and goals.",
    ],
    ["education", "Education", s.education, false, "Add your degree and institution."],
    [
      "skills",
      "Technical skills",
      Object.values(c.skills).some((a) => a.length > 0),
      false,
      "List the technical skills you actually have.",
    ],
    [
      "experience",
      "Work experience",
      c.experience.some((x) => hasText(x.company) && hasText(x.title)),
      true,
      "No experience yet? Projects and internships can fill this gap.",
    ],
    [
      "projects",
      "Projects",
      s.projects,
      true,
      "Projects show practical skills, especially if you are a fresher.",
    ],
    [
      "certifications",
      "Certifications",
      s.certifications,
      true,
      "Optional: add certifications you hold.",
    ],
  ];
  const core = items.filter((i) => !i[3]);
  return {
    percent: Math.round((100 * core.filter((i) => i[2]).length) / core.length),
    sections: items.map(([key, label, done, optional, tip]) => ({
      key,
      label,
      done,
      optional,
      tip: done ? "" : tip,
    })),
  };
}

/** Certificates the user explicitly ticked in My Documents are shown/exported too (existing behaviour). */
export function withDocumentCertifications(
  c: ResumeContent,
  docs: CareerDocument[],
): ResumeContent {
  const have = new Set(c.certifications.map((x) => x.name.trim().toLowerCase()));
  const extra: Certification[] = docs
    .filter((d) => !have.has(d.name.trim().toLowerCase()))
    .map((d) => ({
      name: d.name,
      issuer: d.organization,
      issue_date: d.issueDate.slice(0, 4),
      url: /^https?:\/\//i.test(d.verificationUrl) ? d.verificationUrl : "",
    }));
  return extra.length ? { ...c, certifications: [...c.certifications, ...extra] } : c;
}

export const bulletLines = (text: string) =>
  text
    .split(/\r?\n/)
    .map((l) => l.replace(/^\s*(?:[-*•●▪◦–>]+|\d+[.)])\s*/, "").trim())
    .filter(Boolean);
export const dateRange = (a: string, b: string, current = false) =>
  [a, current ? "Present" : b].filter(hasText).join(" – ");
export const skillGroups = (c: ResumeContent): [string, string[]][] =>
  (
    [
      ["Programming languages", c.skills.languages],
      ["Frameworks", c.skills.frameworks],
      ["Databases", c.skills.databases],
      ["Developer tools", c.skills.tools],
      ["Other technical skills", c.skills.other],
      ["Soft skills", c.soft_skills],
    ] as [string, string[]][]
  ).filter(([, v]) => v.length);
export const additionalGroups = (c: ResumeContent): [string, string[]][] =>
  (
    [
      ["Achievements", c.additional.achievements],
      ["Awards", c.additional.awards],
      ["Workshops", c.additional.workshops],
      ["Internships", c.additional.internships],
      ["Languages known", c.additional.languages_known],
      ["Extracurricular activities", c.additional.extracurricular],
    ] as [string, string[]][]
  ).filter(([, v]) => v.length);

export function contentEquals(a: ResumeContent, b: ResumeContent) {
  return JSON.stringify(a) === JSON.stringify(b);
}
