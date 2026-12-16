import { describe, expect, it } from "vitest";
import {
  additionalGroups,
  bulletLines,
  completion,
  emptyContent,
  emptyExperience,
  isBlank,
  normalizeContent,
  skillGroups,
  validateContent,
  withDocumentCertifications,
} from "@/lib/resume";
import type { CareerDocument } from "@/lib/documents";

const filled = () => {
  const c = emptyContent();
  c.personal.full_name = "Test User";
  c.personal.email = "t@example.com";
  c.professional.job_title = "Python Developer";
  c.professional.summary = "Backend developer.";
  c.education = [
    {
      degree: "B.E.",
      specialization: "",
      institution: "ABC",
      start_year: "2021",
      end_year: "2025",
      grade: "",
    },
  ];
  c.skills.languages = ["Python"];
  return c;
};

describe("resume content", () => {
  it("starts completely empty with no sample data", () => {
    const c = emptyContent();
    expect(isBlank(c)).toBe(true);
    expect(JSON.stringify(c)).not.toMatch(
      /[A-Za-z]{3,}/.source.replace(/.*/, "Alex|Morgan|Stripe"),
    );
    expect(c.experience).toEqual([]);
    expect(c.personal.full_name).toBe("");
    expect(completion(c).percent).toBe(0);
  });
  it("is not blank once anything is typed", () => {
    const c = emptyContent();
    c.personal.phone = "123";
    expect(isBlank(c)).toBe(false);
  });
  it("normalizes partial / older data without throwing", () => {
    const c = normalizeContent({ personal: { full_name: "A" } as never });
    expect(c.personal.email).toBe("");
    expect(c.additional.awards).toEqual([]);
    expect(c.education).toEqual([]);
  });
});

describe("validation (mirrors the server)", () => {
  it("accepts empty and minimal resumes: optional sections are never forced", () => {
    expect(validateContent(emptyContent())).toEqual([]);
    expect(validateContent(filled())).toEqual([]);
  });
  it("flags bad email, phone, urls and years", () => {
    const c = filled();
    c.personal.email = "nope";
    c.personal.phone = "abc";
    c.personal.linkedin = "linkedin.com/x";
    c.education[0]!.start_year = "2026";
    c.education[0]!.end_year = "2022";
    const e = validateContent(c).join(" ");
    expect(e).toMatch(/email/i);
    expect(e).toMatch(/phone/i);
    expect(e).toMatch(/LinkedIn/);
    expect(e).toMatch(/before the start year/);
  });
  it("requires both company and title for an experience entry that has content", () => {
    const c = filled();
    c.experience = [{ ...emptyExperience(), company: "Acme", responsibilities: "Did things" }];
    expect(validateContent(c).join(" ")).toMatch(/both a company and a job title/);
    c.experience[0]!.title = "Intern";
    expect(validateContent(c)).toEqual([]);
  });
  it("requires project titles and valid project / certification links", () => {
    const c = filled();
    c.projects = [{ title: "", description: "x", technologies: [], url: "ftp://x", github: "" }];
    expect(validateContent(c).join(" ")).toMatch(/project title/);
    c.projects[0]!.title = "P";
    expect(validateContent(c).join(" ")).toMatch(/URL must start/);
  });
});

describe("completion indicator", () => {
  it("counts only the core sections and lists optional ones separately", () => {
    const c = filled();
    const comp = completion(c);
    expect(comp.percent).toBe(100);
    expect(comp.sections.filter((s) => s.optional).map((s) => s.key)).toEqual([
      "experience",
      "projects",
      "certifications",
    ]);
    expect(comp.sections.find((s) => s.key === "experience")!.done).toBe(false);
  });
  it("gives a tip for every missing core section", () => {
    const comp = completion(emptyContent());
    for (const s of comp.sections) expect(s.tip.length).toBeGreaterThan(5);
  });
});

describe("helpers", () => {
  it("splits bullet text into clean lines", () => {
    expect(bulletLines("- one\n• two\n\n3) three")).toEqual(["one", "two", "three"]);
  });
  it("groups only the non-empty skill and additional lists", () => {
    const c = filled();
    c.soft_skills = ["Teamwork"];
    c.additional.awards = ["Prize"];
    expect(skillGroups(c).map((g) => g[0])).toEqual(["Programming languages", "Soft skills"]);
    expect(additionalGroups(c)).toEqual([["Awards", ["Prize"]]]);
  });
  it("adds ticked certificate documents without duplicating existing ones", () => {
    const c = filled();
    c.certifications = [{ name: "Python Basics", issuer: "", issue_date: "", url: "" }];
    const docs = [
      { name: "python basics", organization: "X", issueDate: "2024-01-01", verificationUrl: "" },
      {
        name: "SQL Cert",
        organization: "Org",
        issueDate: "2023-05-05",
        verificationUrl: "https://v.example/1",
      },
    ] as unknown as CareerDocument[];
    const merged = withDocumentCertifications(c, docs);
    expect(merged.certifications.map((x) => x.name)).toEqual(["Python Basics", "SQL Cert"]);
    expect(merged.certifications[1]).toMatchObject({
      issuer: "Org",
      issue_date: "2023",
      url: "https://v.example/1",
    });
    expect(c.certifications).toHaveLength(1);
  });
});
