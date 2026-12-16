import { useEffect, useMemo, useState } from "react";
import { ArrowDown, ArrowUp, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ResumePreview } from "@/components/skillcv/ResumePreview";
import { api, errText } from "@/lib/api";
import type { ResumeContent } from "@/lib/resume";
import {
  SECTION_LABELS,
  defaultStyle,
  type CustomTemplateRecord,
  type SectionKey,
  type TemplateDef,
  type TemplateStyle,
} from "@/lib/templates";

const THUMB_W = 300;
const PAPER_W = 595;
const HEX = /^#[0-9a-fA-F]{6}$/;
const selectClass = "h-10 w-full rounded-md border bg-input px-3 text-sm";

/** Create or edit one of the user's custom resume templates, with a live preview of their own resume content. */
export function TemplateEditor({
  open,
  onOpenChange,
  template,
  content,
  onSaved,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** the template being edited, or null to create a new one */
  template: CustomTemplateRecord | null;
  content: ResumeContent;
  onSaved: (t: CustomTemplateRecord) => void;
}) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [style, setStyle] = useState<TemplateStyle>(defaultStyle());
  const [hex, setHex] = useState(defaultStyle().accent);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    const s = template ? { ...template.style, order: [...template.style.order] } : defaultStyle();
    setName(template?.name ?? "");
    setDescription(template?.description ?? "");
    setStyle(s);
    setHex(s.accent);
    setError("");
  }, [open, template]);

  const set = (patch: Partial<TemplateStyle>) => setStyle((s) => ({ ...s, ...patch }));
  const move = (index: number, by: -1 | 1) =>
    setStyle((s) => {
      const order = [...s.order];
      const to = index + by;
      if (to < 0 || to >= order.length) return s;
      [order[index], order[to]] = [order[to]!, order[index]!];
      return { ...s, order };
    });
  const draft: TemplateDef = useMemo(
    () => ({
      id: template?.id ?? "draft",
      label: name || "New template",
      blurb: description,
      ...style,
      custom: true,
    }),
    [template, name, description, style],
  );

  async function save() {
    const trimmed = name.trim();
    if (!trimmed) {
      setError("Give the template a name.");
      return;
    }
    if (!HEX.test(style.accent)) {
      setError("Enter the accent colour as a hex code such as #0F766E.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const body = { name: trimmed, description: description.trim(), style };
      const saved = template
        ? await api.templates.update(template.id, body)
        : await api.templates.create(body);
      toast.success(
        template ? `“${saved.name}” was updated.` : `“${saved.name}” was added to your templates.`,
      );
      onSaved(saved);
      onOpenChange(false);
    } catch (e) {
      setError(errText(e, "Could not save the template."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => !saving && onOpenChange(o)}>
      <DialogContent className="max-h-[92vh] max-w-[900px] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{template ? "Edit custom template" : "Add a custom template"}</DialogTitle>
          <DialogDescription>
            Choose the look you prefer. It is saved to your account and can be used for any of your
            resumes.
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-6 md:grid-cols-[1fr_300px]">
          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="tpl-name">Template name *</Label>
              <Input
                id="tpl-name"
                maxLength={60}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. My academic CV"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="tpl-desc">Description (optional)</Label>
              <Input
                id="tpl-desc"
                maxLength={200}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="What is this layout good for?"
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="tpl-font">Font style</Label>
                <select
                  id="tpl-font"
                  className={selectClass}
                  value={style.serif ? "serif" : "sans"}
                  onChange={(e) => set({ serif: e.target.value === "serif" })}
                >
                  <option value="sans">Sans-serif (clean, modern)</option>
                  <option value="serif">Serif (traditional)</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="tpl-align">Header alignment</Label>
                <select
                  id="tpl-align"
                  className={selectClass}
                  value={style.align}
                  onChange={(e) => set({ align: e.target.value as TemplateStyle["align"] })}
                >
                  <option value="left">Left</option>
                  <option value="center">Centred</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="tpl-heading">Section headings</Label>
                <select
                  id="tpl-heading"
                  className={selectClass}
                  value={style.heading}
                  onChange={(e) => set({ heading: e.target.value as TemplateStyle["heading"] })}
                >
                  <option value="rule">Underlined with a rule</option>
                  <option value="plain">Plain</option>
                  <option value="caps">Spaced capitals</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="tpl-size">Name size: {style.nameSize}</Label>
                <input
                  id="tpl-size"
                  type="range"
                  min={22}
                  max={36}
                  step={1}
                  value={style.nameSize}
                  onChange={(e) => set({ nameSize: Number(e.target.value) })}
                  className="h-10 w-full accent-teal-500"
                />
              </div>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="tpl-hex">Accent colour</Label>
              <div className="flex items-center gap-3">
                <input
                  type="color"
                  aria-label="Pick accent colour"
                  value={HEX.test(style.accent) ? style.accent : "#0f766e"}
                  onChange={(e) => {
                    set({ accent: e.target.value.toUpperCase() });
                    setHex(e.target.value.toUpperCase());
                  }}
                  className="h-10 w-14 cursor-pointer rounded-md border bg-input p-1"
                />
                <Input
                  id="tpl-hex"
                  className="max-w-[9rem] font-mono"
                  maxLength={7}
                  value={hex}
                  onChange={(e) => {
                    setHex(e.target.value);
                    if (HEX.test(e.target.value)) set({ accent: e.target.value.toUpperCase() });
                  }}
                />
              </div>
            </div>
            <fieldset className="space-y-1.5">
              <legend className="mb-1 text-sm font-medium leading-none">Section order</legend>
              <ol className="space-y-1.5">
                {style.order.map((key: SectionKey, i) => (
                  <li
                    key={key}
                    className="flex items-center justify-between rounded-md border px-3 py-1.5 text-sm"
                  >
                    <span>
                      <span className="mr-2 text-muted-foreground">{i + 1}.</span>
                      {SECTION_LABELS[key]}
                    </span>
                    <span className="flex gap-1">
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        className="h-7 w-7"
                        disabled={i === 0}
                        aria-label={`Move ${SECTION_LABELS[key]} up`}
                        onClick={() => move(i, -1)}
                      >
                        <ArrowUp />
                      </Button>
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        className="h-7 w-7"
                        disabled={i === style.order.length - 1}
                        aria-label={`Move ${SECTION_LABELS[key]} down`}
                        onClick={() => move(i, 1)}
                      >
                        <ArrowDown />
                      </Button>
                    </span>
                  </li>
                ))}
              </ol>
              <p className="text-xs text-muted-foreground">
                Sections you leave empty are skipped automatically.
              </p>
            </fieldset>
          </div>
          <div className="md:sticky md:top-0 md:self-start">
            <p className="mb-2 text-xs font-semibold uppercase text-muted-foreground">
              Live preview
            </p>
            <div
              className="relative mx-auto overflow-hidden rounded-md bg-white"
              style={{ width: THUMB_W, height: (THUMB_W * 842) / PAPER_W }}
            >
              <div
                style={{
                  width: PAPER_W,
                  transform: `scale(${THUMB_W / PAPER_W})`,
                  transformOrigin: "top left",
                }}
                aria-hidden="true"
              >
                <ResumePreview content={content} template={draft.id} def={draft} />
              </div>
            </div>
          </div>
        </div>
        {error && (
          <div
            role="alert"
            className="rounded-xl border border-destructive/40 bg-destructive/10 p-3 text-sm"
          >
            {error}
          </div>
        )}
        <div className="flex justify-end gap-2">
          <Button
            type="button"
            variant="outline"
            disabled={saving}
            onClick={() => onOpenChange(false)}
          >
            Cancel
          </Button>
          <Button type="button" variant="teal" disabled={saving} onClick={save}>
            {saving && <Loader2 className="animate-spin" />}{" "}
            {template ? "Save changes" : "Add template"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
