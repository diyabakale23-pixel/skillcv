import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import {
  Briefcase,
  FilePen,
  FolderOpen,
  Gauge,
  KeyRound,
  Loader2,
  Mail,
  Radar,
  ShieldAlert,
  Upload,
} from "lucide-react";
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
import { Panel, PageHeader, Page } from "@/components/skillcv/motion";
import { ErrorNotice, PanelSkeleton } from "@/components/skillcv/common";
import { useAuth } from "@/components/skillcv/AuthProvider";
import { api, errText } from "@/lib/api";
import { useLoad } from "@/lib/hooks";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/_app/profile")({
  head: () => seo("Profile", "Manage your SkillCV profile, password and data."),
  component: Profile,
});

function Profile() {
  const { user, setUser } = useAuth();
  const dash = useLoad(() => api.dashboard());
  const [name, setName] = useState(user?.name ?? "");
  const [location, setLocation] = useState(user?.location ?? "");
  const [targetRole, setTargetRole] = useState(user?.target_role ?? "");
  const [saving, setSaving] = useState(false);
  const [emailOpen, setEmailOpen] = useState(false);
  const [newEmail, setNewEmail] = useState("");
  const [emailPw, setEmailPw] = useState("");
  const [emailErr, setEmailErr] = useState("");
  const [emailBusy, setEmailBusy] = useState(false);
  const [cur, setCur] = useState("");
  const [next, setNext] = useState("");
  const [next2, setNext2] = useState("");
  const [pwErr, setPwErr] = useState("");
  const [pwBusy, setPwBusy] = useState(false);
  const [wipeOpen, setWipeOpen] = useState(false);
  const [wipePw, setWipePw] = useState("");
  const [wipeErr, setWipeErr] = useState("");
  const [wipeBusy, setWipeBusy] = useState(false);
  if (!user) return null;
  const initials = user.name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      setUser(await api.updateProfile({ name, location, target_role: targetRole }));
      toast.success("Profile updated");
    } catch (err) {
      toast.error(errText(err, "Could not save your profile."));
    } finally {
      setSaving(false);
    }
  }
  async function changeEmail(e: React.FormEvent) {
    e.preventDefault();
    setEmailBusy(true);
    setEmailErr("");
    try {
      setUser(await api.changeEmail(newEmail.trim(), emailPw));
      toast.success("Email updated. Use it the next time you sign in.");
      setEmailOpen(false);
      setNewEmail("");
      setEmailPw("");
    } catch (err) {
      setEmailErr(errText(err, "Could not change the email."));
    } finally {
      setEmailBusy(false);
    }
  }
  async function changePassword(e: React.FormEvent) {
    e.preventDefault();
    setPwErr("");
    if (next.length < 8) return setPwErr("The new password must be at least 8 characters.");
    if (next !== next2) return setPwErr("The new passwords don't match.");
    setPwBusy(true);
    try {
      await api.changePassword(cur, next);
      toast.success("Password updated.");
      setCur("");
      setNext("");
      setNext2("");
    } catch (err) {
      setPwErr(errText(err, "Could not change the password."));
    } finally {
      setPwBusy(false);
    }
  }
  async function wipe(e: React.FormEvent) {
    e.preventDefault();
    setWipeBusy(true);
    setWipeErr("");
    try {
      await api.deleteMyData(wipePw);
      toast.success(
        "All your resumes, files, reports and jobs were deleted. Your account remains.",
      );
      setWipeOpen(false);
      setWipePw("");
      dash.reload();
    } catch (err) {
      setWipeErr(errText(err, "Could not delete your data."));
    } finally {
      setWipeBusy(false);
    }
  }
  const d = dash.data;
  const rows = d
    ? ([
        { icon: FilePen, label: "Created resumes", n: d.resumes.created, to: "/builder" },
        { icon: Upload, label: "Uploaded resumes", n: d.resumes.uploaded, to: "/upload" },
        { icon: FolderOpen, label: "Documents", n: d.resumes.documents, to: "/documents" },
        { icon: Gauge, label: "ATS reports", n: d.ats.count, to: "/ats" },
        { icon: Radar, label: "Skill analyses", n: d.skills.count, to: "/skills" },
        { icon: Briefcase, label: "Saved jobs", n: d.resumes.jobs, to: "/jobs" },
      ] as const)
    : [];

  return (
    <Page>
      <PageHeader title="Profile" />
      <div className="grid gap-6 lg:grid-cols-3">
        <Panel className="flex flex-col items-center text-center">
          <div
            className="grid h-24 w-24 place-items-center rounded-full bg-teal-gradient font-display text-3xl font-bold shadow-glow"
            aria-hidden="true"
          >
            {initials}
          </div>
          <h2 className="mt-4 text-xl font-semibold">{user.name}</h2>
          <p className="text-sm text-muted-foreground">
            {[user.target_role, user.location].filter(Boolean).join(" · ") ||
              "Add your preferred role and location"}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">{user.email}</p>
        </Panel>
        <Panel lift={false} className="space-y-4 lg:col-span-2">
          <form className="space-y-4" onSubmit={save}>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="p-name">Full name</Label>
                <Input
                  id="p-name"
                  required
                  maxLength={120}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="p-email">Email</Label>
                <div className="flex gap-2">
                  <Input id="p-email" value={user.email} readOnly disabled />
                  <Button type="button" variant="outline" onClick={() => setEmailOpen(true)}>
                    <Mail /> Change
                  </Button>
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="p-location">Location</Label>
                <Input
                  id="p-location"
                  maxLength={120}
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="p-role">Preferred job role</Label>
                <Input
                  id="p-role"
                  maxLength={120}
                  placeholder="Optional"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                />
              </div>
            </div>
            <p className="text-xs text-muted-foreground">
              Your preferred role is only offered as a suggestion. Every analysis asks you to
              confirm or change the role.
            </p>
            <Button type="submit" variant="teal" disabled={saving}>
              {saving && <Loader2 className="animate-spin" />} Save profile
            </Button>
          </form>
        </Panel>

        <Panel lift={false} className="lg:col-span-1">
          <h2 className="mb-4 flex items-center gap-2 font-display text-lg font-semibold">
            <KeyRound className="h-5 w-5 text-teal-bright" /> Change password
          </h2>
          <form className="space-y-3" onSubmit={changePassword}>
            <div className="space-y-1.5">
              <Label htmlFor="pw-cur">Current password</Label>
              <Input
                id="pw-cur"
                type="password"
                autoComplete="current-password"
                required
                maxLength={72}
                value={cur}
                onChange={(e) => setCur(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pw-new">New password</Label>
              <Input
                id="pw-new"
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                maxLength={72}
                value={next}
                onChange={(e) => setNext(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pw-new2">Repeat new password</Label>
              <Input
                id="pw-new2"
                type="password"
                autoComplete="new-password"
                required
                maxLength={72}
                value={next2}
                onChange={(e) => setNext2(e.target.value)}
              />
            </div>
            <ErrorNotice message={pwErr} />
            <Button type="submit" variant="outline" disabled={pwBusy}>
              {pwBusy && <Loader2 className="animate-spin" />} Update password
            </Button>
          </form>
        </Panel>

        <Panel lift={false} className="lg:col-span-2">
          <h2 className="mb-4 font-display text-lg font-semibold">Manage my data</h2>
          {dash.loading && !d ? (
            <PanelSkeleton rows={3} />
          ) : dash.error ? (
            <ErrorNotice message={dash.error} onRetry={dash.reload} />
          ) : (
            <ul className="grid gap-3 sm:grid-cols-2">
              {rows.map((r) => (
                <li key={r.label}>
                  <Link
                    to={r.to}
                    className="flex items-center gap-3 rounded-xl border p-3 transition-colors hover:border-teal-bright/50"
                  >
                    <span className="grid h-9 w-9 place-items-center rounded-lg bg-navy text-teal-bright">
                      <r.icon className="h-4 w-4" />
                    </span>
                    <span className="flex-1 text-sm">{r.label}</span>
                    <span className="font-display text-lg font-semibold">{r.n}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
          <div className="mt-6 rounded-xl border border-destructive/40 p-4">
            <div className="mb-1 flex items-center gap-2 font-semibold text-destructive">
              <ShieldAlert className="h-4 w-4" /> Delete my data
            </div>
            <p className="mb-3 text-sm text-muted-foreground">
              Permanently removes every resume, uploaded file, document, ATS report, skill analysis,
              saved job and learning record. Your account stays. To delete the account itself, go to
              Settings.
            </p>
            <Button
              variant="outline"
              className="border-destructive/50 text-destructive hover:bg-destructive/10"
              onClick={() => setWipeOpen(true)}
            >
              Delete all my data…
            </Button>
          </div>
        </Panel>
      </div>

      <Dialog open={emailOpen} onOpenChange={setEmailOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Change email</DialogTitle>
            <DialogDescription>
              Confirm with your password. You'll sign in with the new address afterwards.
            </DialogDescription>
          </DialogHeader>
          <form className="space-y-3" onSubmit={changeEmail}>
            <div className="space-y-1.5">
              <Label htmlFor="ne">New email</Label>
              <Input
                id="ne"
                type="email"
                required
                maxLength={254}
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="ne-pw">Password</Label>
              <Input
                id="ne-pw"
                type="password"
                autoComplete="current-password"
                required
                maxLength={72}
                value={emailPw}
                onChange={(e) => setEmailPw(e.target.value)}
              />
            </div>
            <ErrorNotice message={emailErr} />
            <Button type="submit" variant="teal" disabled={emailBusy}>
              {emailBusy && <Loader2 className="animate-spin" />} Update email
            </Button>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog open={wipeOpen} onOpenChange={(o) => !wipeBusy && setWipeOpen(o)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete all your data?</DialogTitle>
            <DialogDescription>
              This cannot be undone. Enter your password to confirm.
            </DialogDescription>
          </DialogHeader>
          <form className="space-y-3" onSubmit={wipe}>
            <div className="space-y-1.5">
              <Label htmlFor="wipe-pw">Password</Label>
              <Input
                id="wipe-pw"
                type="password"
                autoComplete="current-password"
                required
                maxLength={72}
                value={wipePw}
                onChange={(e) => setWipePw(e.target.value)}
              />
            </div>
            <ErrorNotice message={wipeErr} />
            <div className="flex justify-end gap-3">
              <Button
                type="button"
                variant="outline"
                onClick={() => setWipeOpen(false)}
                disabled={wipeBusy}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={wipeBusy}
                className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              >
                {wipeBusy && <Loader2 className="animate-spin" />} Delete everything
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </Page>
  );
}
