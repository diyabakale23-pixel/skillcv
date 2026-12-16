/** Template definitions. Keep in step with TEMPLATE_STYLES in backend/app/exporter.py (the PDF/DOCX renderer). */
export type BuiltInTemplateId = "classic" | "modern" | "corporate" | "technical" | "creative";
/** A built-in id, or the id ("c-…") of one of the user's custom templates. */
export type TemplateId = string;
export type SectionKey =
  "summary" | "experience" | "education" | "skills" | "projects" | "certifications" | "additional";
export interface TemplateDef {
  id: TemplateId;
  label: string;
  blurb: string;
  serif: boolean;
  align: "left" | "center";
  accent: string;
  heading: "rule" | "plain" | "caps";
  nameSize: number;
  order: SectionKey[];
  /** true for templates the user created (the five built-ins are never custom) */
  custom?: boolean;
}

export const TEMPLATES: TemplateDef[] = [
  {
    id: "classic",
    label: "Classic Professional",
    blurb: "Serif type, centred header and ruled headings. Traditional and safe for any industry.",
    serif: true,
    align: "center",
    accent: "#111111",
    heading: "rule",
    nameSize: 26,
    order: [
      "summary",
      "experience",
      "education",
      "skills",
      "projects",
      "certifications",
      "additional",
    ],
  },
  {
    id: "modern",
    label: "Modern Minimal",
    blurb: "Clean sans-serif with a single teal accent and generous spacing.",
    serif: false,
    align: "left",
    accent: "#0F766E",
    heading: "plain",
    nameSize: 28,
    order: [
      "summary",
      "experience",
      "projects",
      "skills",
      "education",
      "certifications",
      "additional",
    ],
  },
  {
    id: "corporate",
    label: "Corporate",
    blurb: "Navy headings with rules; experience and education first. Suits business roles.",
    serif: false,
    align: "left",
    accent: "#142B4A",
    heading: "rule",
    nameSize: 26,
    order: [
      "summary",
      "experience",
      "education",
      "skills",
      "certifications",
      "projects",
      "additional",
    ],
  },
  {
    id: "technical",
    label: "Technical Developer",
    blurb: "Skills and projects lead the page. Built for developers and freshers.",
    serif: false,
    align: "left",
    accent: "#0F766E",
    heading: "caps",
    nameSize: 26,
    order: [
      "summary",
      "skills",
      "projects",
      "experience",
      "education",
      "certifications",
      "additional",
    ],
  },
  {
    id: "creative",
    label: "Creative Professional",
    blurb: "Bold coloured name and headings; projects up front. Still a single text column.",
    serif: false,
    align: "left",
    accent: "#0D9488",
    heading: "rule",
    nameSize: 34,
    order: [
      "summary",
      "projects",
      "experience",
      "skills",
      "education",
      "certifications",
      "additional",
    ],
  },
];

// ---- custom templates (saved per user on the server; see backend/app/routers/templates.py)
export interface TemplateStyle {
  serif: boolean;
  align: "left" | "center";
  accent: string;
  heading: "rule" | "plain" | "caps";
  nameSize: number;
  order: SectionKey[];
}
export interface CustomTemplateRecord {
  id: string;
  name: string;
  description: string;
  style: TemplateStyle;
  createdAt: number;
  updatedAt: number;
}
export interface TemplateInput {
  name: string;
  description: string;
  style: TemplateStyle;
}
export const SECTION_LABELS: Record<SectionKey, string> = {
  summary: "Summary",
  experience: "Experience",
  education: "Education",
  skills: "Skills",
  projects: "Projects",
  certifications: "Certifications",
  additional: "Additional information",
};
export const defaultStyle = (): TemplateStyle => ({
  serif: false,
  align: "left",
  accent: "#0F766E",
  heading: "rule",
  nameSize: 28,
  order: [
    "summary",
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "additional",
  ],
});
export const customToDef = (r: CustomTemplateRecord): TemplateDef => ({
  id: r.id,
  label: r.name,
  blurb: r.description || "Your custom template.",
  ...r.style,
  custom: true,
});
// Custom templates are loaded from the server by useCustomTemplates(); this lets templateById() (used by the preview) find them.
let customRegistry = new Map<string, TemplateDef>();
export const setCustomTemplates = (defs: TemplateDef[]) => {
  customRegistry = new Map(defs.map((d) => [d.id, d]));
};
export const templateById = (id: string): TemplateDef =>
  TEMPLATES.find((t) => t.id === id) ?? customRegistry.get(id) ?? TEMPLATES[0]!;
