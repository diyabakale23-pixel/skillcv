import { createFileRoute, Link } from "@tanstack/react-router";
import { Briefcase, FilePen, FileText, Gauge, Radar, Sparkles, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Page, PageHeader, Panel, Bar } from "@/components/skillcv/motion";
import { EmptyState, ErrorNotice, formatDate, formatDateTime } from "@/components/skillcv/common";
import { api, type Dashboard } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { seo } from "@/lib/seo";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/_app/dashboard")({
  head: () => seo("Dashboard", "Your resumes, ATS reports and skill analyses."),
  component: DashboardPage,
});

const ICON = {
  resume: FilePen,
  upload: Upload,
  document: FileText,
  ats: Gauge,
  skills: Radar,
} as const;
const LINK = {
  resume: "/builder",
  upload: "/upload",
  document: "/documents",
  ats: "/ats",
  skills: "/skills",
} as const;
const tone = (n: number) =>
  n >= 75 ? "text-success" : n >= 50 ? "text-warning" : "text-destructive";

function Stat({
  label,
  value,
  hint,
  valueClass,
}: {
  label: string;
  value: string;
  hint: string;
  valueClass?: string;
}) {
  return (
    <Panel className="p-5">
      <div className="text-sm text-muted-foreground">{label}</div>
      <div className={cn("mt-1 font-display text-3xl font-bold", valueClass)}>{value}</div>
      <div className="mt-1 text-xs text-muted-foreground">{hint}</div>
    </Panel>
  );
}

function DashboardPage() {
  const { data: d, loading, error, reload } = useLoad(() => api.dashboard());
  if (loading && !d)
    return (
      <>
        <PageHeader title="Dashboard" sub="Loading your account…" />
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-28 rounded-2xl" />
          ))}
        </div>
        <Skeleton className="mt-6 h-64 rounded-2xl" />
      </>
    );
  if (error || !d)
    return (
      <>
        <PageHeader title="Dashboard" />
        <ErrorNotice message={error || "Could not load the dashboard."} onRetry={reload} />
      </>
    );
  return <Loaded d={d} />;
}

function Loaded({ d }: { d: Dashboard }) {
  const first = d.user.name.split(" ")[0] ?? d.user.name;
  const empty =
    d.resumes.created === 0 &&
    d.resumes.uploaded === 0 &&
    d.ats.count === 0 &&
    d.skills.count === 0;
  return (
    <Page>
      <PageHeader
        title={empty ? `Welcome to SkillCV, ${first}` : `Welcome back, ${first}`}
        sub={empty ? "Let's build something you can be proud of." : "Here's where things stand."}
      />

      {empty && (
        <EmptyState
          className="mb-8"
          icon={<Sparkles />}
          title="You haven't created a resume yet"
          action={
            <>
              <Button asChild variant="teal">
                <Link to="/builder">
                  <FilePen /> Create your first resume
                </Link>
              </Button>
              <Button asChild variant="outline">
                <Link to="/upload">
                  <Upload /> Upload your existing resume
                </Link>
              </Button>
              <Button asChild variant="outline">
                <Link to="/skills">
                  <Radar /> Start your first skill analysis
                </Link>
              </Button>
            </>
          }
        >
          Your dashboard fills with real numbers as you work: resume completion, ATS scores and
          skill gaps. Nothing here is sample data.
        </EmptyState>
      )}

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Resumes created"
          value={String(d.resumes.created)}
          hint={
            d.resumes.recent ? `Last edited ${formatDate(d.resumes.recent.updatedAt)}` : "None yet"
          }
        />
        <Stat
          label="Resumes uploaded"
          value={String(d.resumes.uploaded)}
          hint={
            d.resumes.documents
              ? `${d.resumes.documents} other document${d.resumes.documents === 1 ? "" : "s"}`
              : "PDF or DOCX"
          }
        />
        <Stat
          label="Latest ATS score"
          value={d.ats.latest ? String(d.ats.latest.score) : "—"}
          valueClass={d.ats.latest ? tone(d.ats.latest.score) : "text-muted-foreground"}
          hint={d.ats.latest ? `for “${d.ats.latest.jobTitle}”` : "Run your first check"}
        />
        <Stat
          label="Latest skill match"
          value={d.skills.latest ? `${d.skills.latest.matchPercent}%` : "—"}
          valueClass={
            d.skills.latest ? tone(d.skills.latest.matchPercent) : "text-muted-foreground"
          }
          hint={d.skills.latest ? `for “${d.skills.latest.role}”` : "No analysis yet"}
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Panel lift={false} className="lg:col-span-1">
          <h2 className="mb-3 font-display text-lg font-semibold">Resume</h2>
          {d.resumes.recent ? (
            <>
              <div className="text-sm text-muted-foreground">Recently updated</div>
              <div className="font-medium">{d.resumes.recent.label}</div>
              <div className="mb-3 text-xs text-muted-foreground">
                {formatDateTime(d.resumes.recent.updatedAt)}
              </div>
              <Bar value={d.resumes.recent.completion} label="Completion" />
              <Button asChild variant="outline" size="sm" className="mt-4">
                <Link to="/builder">Continue editing</Link>
              </Button>
            </>
          ) : (
            <p className="text-sm text-muted-foreground">
              No resume yet.{" "}
              <Link to="/builder" className="text-teal-bright underline">
                Create one
              </Link>{" "}
              to see its completion here.
            </p>
          )}
        </Panel>

        <Panel lift={false}>
          <h2 className="mb-3 font-display text-lg font-semibold">ATS reports</h2>
          {d.ats.count === 0 ? (
            <p className="text-sm text-muted-foreground">
              No reports yet.{" "}
              <Link to="/ats" className="text-teal-bright underline">
                Check a resume
              </Link>{" "}
              against a job description.
            </p>
          ) : (
            <>
              <div className="flex items-end gap-6">
                <div>
                  <div className="text-xs text-muted-foreground">Latest</div>
                  <div className={cn("font-display text-4xl font-bold", tone(d.ats.latest!.score))}>
                    {d.ats.latest!.score}
                  </div>
                </div>
                {d.ats.average !== null && (
                  <div>
                    <div className="text-xs text-muted-foreground">Average of {d.ats.count}</div>
                    <div className="font-display text-2xl font-semibold">{d.ats.average}</div>
                  </div>
                )}
              </div>
              {d.ats.history.length > 1 && (
                <div
                  className="mt-4 flex h-16 items-end gap-1"
                  role="img"
                  aria-label={`Score history: ${d.ats.history.map((h) => h.score).join(", ")}`}
                >
                  {d.ats.history.map((h, i) => (
                    <div
                      key={i}
                      className="flex-1 rounded-t bg-teal-gradient"
                      style={{ height: `${Math.max(h.score, 4)}%` }}
                      title={`${h.score} on ${formatDate(h.createdAt)}`}
                    />
                  ))}
                </div>
              )}
              <p className="mt-3 text-xs text-muted-foreground">
                {d.ats.count} report{d.ats.count === 1 ? "" : "s"} saved.{" "}
                {d.ats.average === null && "An average appears after your second report."}
              </p>
              <Button asChild variant="outline" size="sm" className="mt-3">
                <Link to="/ats">View reports</Link>
              </Button>
            </>
          )}
        </Panel>

        <Panel lift={false}>
          <h2 className="mb-3 font-display text-lg font-semibold">Skill gap</h2>
          {!d.skills.latest ? (
            <p className="text-sm text-muted-foreground">
              No analysis yet.{" "}
              <Link to="/skills" className="text-teal-bright underline">
                Pick a role
              </Link>{" "}
              and see what to learn next.
            </p>
          ) : (
            <>
              <div className="font-medium">{d.skills.latest.role}</div>
              <div className="mb-3 text-xs text-muted-foreground">
                {formatDate(d.skills.latest.createdAt)} ·{" "}
                {d.skills.latest.mode === "ai" ? "AI" : "rule-based"}
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-success/10 p-2">
                  <div className="text-xl font-bold text-success">{d.skills.latest.matched}</div>
                  <div className="text-[10px] uppercase text-muted-foreground">Matched</div>
                </div>
                <div className="rounded-lg bg-warning/10 p-2">
                  <div className="text-xl font-bold text-warning">{d.skills.latest.improve}</div>
                  <div className="text-[10px] uppercase text-muted-foreground">To improve</div>
                </div>
                <div className="rounded-lg bg-destructive/10 p-2">
                  <div className="text-xl font-bold text-destructive">
                    {d.skills.latest.missing}
                  </div>
                  <div className="text-[10px] uppercase text-muted-foreground">Missing</div>
                </div>
              </div>
              {d.skills.learning.inProgress + d.skills.learning.completed > 0 && (
                <p className="mt-3 text-xs text-muted-foreground">
                  Learning: {d.skills.learning.inProgress} in progress ·{" "}
                  {d.skills.learning.completed} completed
                </p>
              )}
            </>
          )}
        </Panel>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Panel lift={false} className="lg:col-span-2">
          <h2 className="mb-3 font-display text-lg font-semibold">Recent activity</h2>
          {d.activity.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Nothing yet. Your resumes, uploads and analyses will appear here.
            </p>
          ) : (
            <ul className="divide-y divide-border/50">
              {d.activity.map((a) => {
                const Icon = ICON[a.type as keyof typeof ICON] ?? FileText;
                const to = LINK[a.type as keyof typeof LINK] ?? "/dashboard";
                return (
                  <li key={`${a.type}-${a.id}-${a.at}`}>
                    <Link
                      to={to}
                      className="flex items-center gap-3 py-3 text-sm hover:text-teal-light"
                    >
                      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-navy text-teal-bright">
                        <Icon className="h-4 w-4" />
                      </span>
                      <span className="min-w-0 flex-1 truncate">{a.title}</span>
                      <span className="shrink-0 text-xs text-muted-foreground">
                        {formatDateTime(a.at)}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>
        <Panel lift={false}>
          <h2 className="mb-3 font-display text-lg font-semibold">Quick actions</h2>
          <div className="grid gap-2">
            <Button asChild variant="teal">
              <Link to="/builder">
                <FilePen /> Create resume
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/upload">
                <Upload /> Upload resume
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/ats">
                <Gauge /> Check ATS score
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/skills">
                <Radar /> Analyze skill gaps
              </Link>
            </Button>
            <Button asChild variant="ghost">
              <Link to="/jobs">
                <Briefcase /> Job tracker{d.resumes.jobs ? ` (${d.resumes.jobs})` : ""}
              </Link>
            </Button>
          </div>
        </Panel>
      </div>
    </Page>
  );
}
