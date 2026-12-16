import { useEffect, useState, type KeyboardEvent } from "react";
import { X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

/** Type a value and press Enter or comma to add it. Backspace on an empty box removes the last one. */
export function TagInput({
  id,
  value,
  onChange,
  placeholder,
  max = 40,
}: {
  id?: string;
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
  max?: number;
}) {
  const [draft, setDraft] = useState("");
  const add = (raw: string) => {
    const parts = raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!parts.length) return;
    const next = [...value];
    for (const p of parts)
      if (next.length < max && !next.some((v) => v.toLowerCase() === p.toLowerCase()))
        next.push(p.slice(0, 100));
    onChange(next);
    setDraft("");
  };
  const onKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      add(draft);
    } else if (e.key === "Backspace" && !draft && value.length) onChange(value.slice(0, -1));
  };
  return (
    <div className="rounded-md border bg-input p-2 focus-within:ring-2 focus-within:ring-teal-bright/50">
      <div className="flex flex-wrap gap-1.5">
        {value.map((v) => (
          <span
            key={v}
            className="inline-flex items-center gap-1 rounded-full bg-navy px-2.5 py-1 text-xs text-teal-light"
          >
            {v}
            <button
              type="button"
              aria-label={`Remove ${v}`}
              onClick={() => onChange(value.filter((x) => x !== v))}
              className="rounded-full hover:text-foreground"
            >
              <X className="h-3 w-3" />
            </button>
          </span>
        ))}
        <Input
          id={id}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKey}
          onBlur={() => add(draft)}
          placeholder={value.length ? "Add another…" : placeholder}
          className="h-7 min-w-[8rem] flex-1 border-0 bg-transparent p-0 px-1 shadow-none focus-visible:ring-0"
        />
      </div>
    </div>
  );
}

const parseLines = (t: string) =>
  t
    .split("\n")
    .map((s) => s.trim().slice(0, 200))
    .filter(Boolean)
    .slice(0, 40);

/** One item per line. Empty lines are dropped. Re-syncs if the value is changed from outside (e.g. an accepted AI suggestion). */
export function LinesInput({
  id,
  value,
  onChange,
  placeholder,
  rows = 3,
}: {
  id?: string;
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
  rows?: number;
}) {
  const [text, setText] = useState(value.join("\n"));
  useEffect(() => {
    setText((t) => (parseLines(t).join("\n") === value.join("\n") ? t : value.join("\n")));
  }, [value]);
  return (
    <Textarea
      id={id}
      rows={rows}
      placeholder={placeholder}
      value={text}
      onChange={(e) => {
        setText(e.target.value);
        onChange(parseLines(e.target.value));
      }}
    />
  );
}
