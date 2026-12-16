import { Link } from "@tanstack/react-router";
import { FileText } from "lucide-react";
export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2 font-display text-xl font-bold">
      <span className="grid h-9 w-9 place-items-center rounded-lg bg-teal-gradient shadow-glow"><FileText className="h-5 w-5" /></span>
      Skill<span className="text-teal-bright">CV</span>
    </Link>
  );
}
