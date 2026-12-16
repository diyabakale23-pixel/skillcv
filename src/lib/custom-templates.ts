import { useMemo } from "react";
import { api } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { customToDef, setCustomTemplates } from "@/lib/templates";

/** The signed-in user's custom templates (saved on the server). Built-in templates are never part of this list. */
export function useCustomTemplates() {
  const list = useLoad(() => api.templates.list());
  const records = list.data ?? [];
  const defs = useMemo(() => {
    const d = (list.data ?? []).map(customToDef);
    setCustomTemplates(d); // so the resume preview can resolve custom ids during this render
    return d;
  }, [list.data]);
  return { records, defs, loading: list.loading, error: list.error, reload: list.reload };
}
