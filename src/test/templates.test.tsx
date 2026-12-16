import { render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { ResumePreview } from "@/components/skillcv/ResumePreview";
import { emptyContent } from "@/lib/resume";
import {
  TEMPLATES,
  customToDef,
  defaultStyle,
  setCustomTemplates,
  templateById,
  type CustomTemplateRecord,
} from "@/lib/templates";

const record = (over: Partial<CustomTemplateRecord> = {}): CustomTemplateRecord => ({
  id: "c-abc123",
  name: "My Purple Layout",
  description: "Serif and purple",
  style: { ...defaultStyle(), serif: true, accent: "#7C3AED", heading: "caps", align: "center" },
  createdAt: 1,
  updatedAt: 1,
  ...over,
});

afterEach(() => setCustomTemplates([]));

describe("templates", () => {
  it("keeps exactly the five built-in templates", () => {
    expect(TEMPLATES.map((t) => t.id)).toEqual([
      "classic",
      "modern",
      "corporate",
      "technical",
      "creative",
    ]);
    expect(TEMPLATES.some((t) => t.custom)).toBe(false);
  });
  it("turns a saved custom template into a definition the preview understands", () => {
    const d = customToDef(record());
    expect(d).toMatchObject({
      id: "c-abc123",
      label: "My Purple Layout",
      serif: true,
      accent: "#7C3AED",
      heading: "caps",
      custom: true,
    });
    expect(customToDef(record({ description: "" })).blurb).toBeTruthy();
  });
  it("resolves custom ids once they are loaded and falls back to Classic otherwise", () => {
    expect(templateById("c-abc123").id).toBe("classic");
    setCustomTemplates([customToDef(record())]);
    expect(templateById("c-abc123").label).toBe("My Purple Layout");
    expect(templateById("modern").id).toBe("modern");
  });
  it("never lets a custom template replace a built-in one", () => {
    setCustomTemplates([customToDef(record({ id: "classic", name: "Evil Classic" }))]);
    expect(templateById("classic").label).toBe("Classic Professional");
  });
  it("renders a custom template with its own colour, and an unsaved draft via def", () => {
    const c = emptyContent();
    c.personal.full_name = "Zed Tester";
    setCustomTemplates([customToDef(record())]);
    const { container } = render(<ResumePreview content={c} template="c-abc123" />);
    expect(container.innerHTML.toLowerCase()).toContain("rgb(124, 58, 237)");
    const draft = { ...customToDef(record()), accent: "#EA580C" };
    const { container: c2 } = render(<ResumePreview content={c} template="draft" def={draft} />);
    expect(c2.innerHTML.toLowerCase()).toContain("rgb(234, 88, 12)");
  });
});
