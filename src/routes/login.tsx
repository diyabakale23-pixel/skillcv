import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { AuthCard } from "@/components/skillcv/AuthCard";
import { useAuth } from "@/components/skillcv/AuthProvider";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/login")({ head: () => seo("Sign in", "Sign in to your SkillCV account."), component: Login });

function Login() {
  const nav = useNavigate();
  const { login, status } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (status === "authenticated") nav({ to: "/dashboard" }); }, [status, nav]);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try { await login(email.trim(), password); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not sign in."); setBusy(false); }
  }
  return (
    <AuthCard title="Welcome back" sub="Sign in to continue building your resume." footer={<>New here? <Link to="/register" className="text-teal-bright hover:underline">Create an account</Link></>}>
      <form className="space-y-4" onSubmit={submit}>
        <div className="space-y-2"><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" placeholder="you@example.com" required value={email} onChange={e => setEmail(e.target.value)} /></div>
        <div className="space-y-2"><Label htmlFor="pw">Password</Label><Input id="pw" type="password" autoComplete="current-password" required maxLength={72} value={password} onChange={e => setPassword(e.target.value)} /></div>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <Button type="submit" variant="teal" className="w-full" size="lg" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
      </form>
    </AuthCard>
  );
}
