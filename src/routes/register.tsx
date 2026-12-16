import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { AuthCard } from "@/components/skillcv/AuthCard";
import { useAuth } from "@/components/skillcv/AuthProvider";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/register")({ head: () => seo("Create account", "Create a free SkillCV account."), component: Register });

function Register() {
  const nav = useNavigate();
  const { register, status } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (status === "authenticated") nav({ to: "/dashboard" }); }, [status, nav]);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try { await register(name.trim(), email.trim(), password); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not create your account."); setBusy(false); }
  }
  return (
    <AuthCard title="Create your account" sub="Start building an ATS-ready resume in minutes." footer={<>Already have an account? <Link to="/login" className="text-teal-bright hover:underline">Sign in</Link></>}>
      <form className="space-y-4" onSubmit={submit}>
        <div className="space-y-2"><Label htmlFor="name">Full name</Label><Input id="name" autoComplete="name" placeholder="Your full name" required maxLength={120} value={name} onChange={e => setName(e.target.value)} /></div>
        <div className="space-y-2"><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" placeholder="you@example.com" required value={email} onChange={e => setEmail(e.target.value)} /></div>
        <div className="space-y-2"><Label htmlFor="pw">Password</Label><Input id="pw" type="password" autoComplete="new-password" required minLength={8} maxLength={72} value={password} onChange={e => setPassword(e.target.value)} /><p className="text-xs text-muted-foreground">At least 8 characters.</p></div>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <Button type="submit" variant="teal" className="w-full" size="lg" disabled={busy}>{busy ? "Creating account…" : "Create account"}</Button>
      </form>
    </AuthCard>
  );
}
