import { useEffect } from "react";
import { Link, Outlet, useLocation, useNavigate } from "@tanstack/react-router";
import { AnimatePresence, motion } from "framer-motion";
import { LayoutDashboard, FilePen, Upload, Gauge, Radar, LayoutTemplate, User, Settings, LogOut, FolderOpen, Briefcase } from "lucide-react";
import { Logo } from "./Logo";
import { cn } from "@/lib/utils";
import { useAuth } from "./AuthProvider";

const nav = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/builder", label: "Resume Builder", icon: FilePen },
  { to: "/upload", label: "Upload Resume", icon: Upload },
  { to: "/documents", label: "My Documents", icon: FolderOpen },
  { to: "/ats", label: "ATS Checker", icon: Gauge },
  { to: "/skills", label: "Skill Gap", icon: Radar },
  { to: "/jobs", label: "Job Tracker", icon: Briefcase },
  { to: "/templates", label: "Templates", icon: LayoutTemplate },
  { to: "/profile", label: "Profile", icon: User },
  { to: "/settings", label: "Settings", icon: Settings },
] as const;

export function AppShell() {
  const { pathname } = useLocation();
  const { status, logout } = useAuth();
  const navigate = useNavigate();
  useEffect(() => { if (status === "anonymous") navigate({ to: "/login" }); }, [status, navigate]);
  if (status !== "authenticated") return <div role="status" className="grid min-h-screen place-items-center bg-background text-sm text-muted-foreground">Loading your account…</div>;
  return (
    <div className="flex min-h-screen bg-background">
      <motion.aside initial={{ x: -260 }} animate={{ x: 0 }} transition={{ type: "spring", stiffness: 120, damping: 20 }} className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r bg-sidebar p-5 md:flex">
        <Logo />
        <nav className="mt-10 flex flex-1 flex-col gap-1">
          {nav.map((n) => {
            const active = pathname.startsWith(n.to);
            return (
              <Link key={n.to} to={n.to} className={cn("relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors", active ? "text-teal-light" : "text-muted-foreground hover:bg-navy/50 hover:text-foreground")}>
                {active && <motion.span layoutId="nav-active" className="absolute inset-0 rounded-lg border border-teal-bright/30 bg-navy/70" transition={{ type: "spring", stiffness: 300, damping: 30 }} />}
                {active && <motion.span layoutId="nav-bar" className="absolute -left-5 top-1/2 h-6 w-1 -translate-y-1/2 rounded-r bg-teal-bright" />}
                <n.icon className="relative h-4 w-4" />
                <span className="relative">{n.label}</span>
              </Link>
            );
          })}
        </nav>
        <button type="button" onClick={async () => { await logout(); navigate({ to: "/login" }); }} className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm text-muted-foreground hover:text-foreground"><LogOut className="h-4 w-4" /> Sign out</button>
      </motion.aside>
      <div className="min-w-0 flex-1">
        <nav className="flex gap-2 overflow-x-auto border-b bg-sidebar p-3 md:hidden">
          {nav.map((n) => (
            <Link key={n.to} to={n.to} className={cn("whitespace-nowrap rounded-md px-3 py-1.5 text-sm", pathname.startsWith(n.to) ? "bg-navy text-teal-light" : "text-muted-foreground")}>{n.label}</Link>
          ))}
        </nav>
        <AnimatePresence mode="wait">
          <motion.main key={pathname} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.3 }} className="mx-auto max-w-7xl p-6 md:p-10">
            <Outlet />
          </motion.main>
        </AnimatePresence>
      </div>
    </div>
  );
}
