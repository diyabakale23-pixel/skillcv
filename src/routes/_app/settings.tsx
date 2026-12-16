import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Panel, PageHeader } from "@/components/skillcv/motion";
import { useAuth } from "@/components/skillcv/AuthProvider";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/_app/settings")({ head: () => seo("Settings", "Account settings."), component: Settings });

function Settings() {
  const nav = useNavigate();
  const { deleteAccount } = useAuth();
  const [deleting, setDeleting] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function confirmDelete(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try { await deleteAccount(password); nav({ to: "/" }); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not delete your account."); setBusy(false); }
  }
  return (
    <>
      <PageHeader title="Settings" />
      <Panel lift={false} className="max-w-2xl divide-y p-0">
        <div className="p-6"><Button variant="destructive" onClick={() => { setPassword(""); setError(""); setDeleting(true); }}>Delete account</Button></div>
      </Panel>
      <Dialog open={deleting} onOpenChange={open => { if (!busy) setDeleting(open); }}>
        <DialogContent>
          <DialogHeader><DialogTitle>Delete your account?</DialogTitle><DialogDescription>This permanently deletes your profile, resumes and every uploaded document. It can't be undone.</DialogDescription></DialogHeader>
          <form className="space-y-4" onSubmit={confirmDelete}>
            <div className="space-y-2"><Label htmlFor="delete-password">Confirm your password</Label><Input id="delete-password" type="password" autoComplete="current-password" required maxLength={72} value={password} onChange={e => setPassword(e.target.value)} /></div>
            {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
            <div className="flex justify-end gap-2"><Button type="button" variant="outline" disabled={busy} onClick={() => setDeleting(false)}>Cancel</Button><Button type="submit" variant="destructive" disabled={busy}>{busy ? "Deleting…" : "Delete my account"}</Button></div>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}
