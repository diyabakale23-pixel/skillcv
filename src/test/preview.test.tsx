import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ResumePreview } from "@/components/skillcv/ResumePreview";
import { emptyContent } from "@/lib/resume";
import { TEMPLATES } from "@/lib/templates";

const content = () => {
  const c = emptyContent();
  c.personal = {
    full_name: "Zed Tester",
    email: "zed@example.com",
    phone: "",
    location: "Mysuru",
    linkedin: "",
    github: "",
    portfolio: "",
  };
  c.professional = { job_title: "Data Analyst", summary: "Loves spreadsheets.", objective: "" };
  c.experience = [
    {
      company: "Initech",
      title: "Analyst",
      employment_type: "",
      start_date: "2023",
      end_date: "",
      current: true,
      responsibilities: "Built dashboards\nCleaned data",
      achievements: "",
    },
  ];
  c.skills.tools = ["Excel"];
  return c;
};

describe("ResumePreview", () => {
  it.each(TEMPLATES.map((t) => t.id))("renders the user's own content in the %s template", (id) => {
    render(<ResumePreview content={content()} template={id} />);
    for (const text of [
      "Zed Tester",
      "Data Analyst",
      "Loves spreadsheets.",
      "Initech",
      "Built dashboards",
      "Excel",
    ])
      expect(screen.getAllByText(new RegExp(text)).length).toBeGreaterThan(0);
    expect(screen.queryByText(/nothing entered yet/i)).toBeNull();
    expect(screen.getByText(/Mysuru/)).toBeTruthy();
    expect(screen.getByText(/Present/)).toBeTruthy();
  });
  it("shows only clearly-labelled guidance (no personal data) for a blank resume", () => {
    const { container } = render(<ResumePreview content={emptyContent()} template="classic" />);
    expect(screen.getByText(/nothing entered yet/i)).toBeTruthy();
    expect(screen.getByText(/Your Full Name/)).toBeTruthy();
    expect(container.textContent).not.toMatch(/Alex|Morgan|@example|Stripe/);
  });
  it("hides sections the user left empty instead of printing empty headings", () => {
    const { container } = render(<ResumePreview content={content()} template="technical" />);
    expect(container.textContent).not.toMatch(/Certifications|Projects|Education/);
  });
});
