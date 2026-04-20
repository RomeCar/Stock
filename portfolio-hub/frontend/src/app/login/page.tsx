"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { Me } from "@/lib/types";

export default function LoginPage() {
  const [email, setEmail] = useState("admin@portfolio.local");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const router = useRouter();

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      await api.post<Me>("/api/v1/auth/login", { email, password });
      router.push("/");
    } catch (e: any) {
      setErr(e?.message ?? "Login failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <form onSubmit={onSubmit} className="card p-6 w-full max-w-sm space-y-4">
        <div>
          <div className="text-[11px] uppercase tracking-widest text-text-faint">Portfolio</div>
          <h1 className="text-2xl font-semibold">Hub</h1>
          <p className="text-xs text-text-muted mt-1">Sign in to view your portfolio.</p>
        </div>
        <label className="block">
          <div className="text-xs text-text-muted mb-1">Email</div>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full bg-bg-base border border-border-subtle rounded-md px-3 py-2 text-sm"
          />
        </label>
        <label className="block">
          <div className="text-xs text-text-muted mb-1">Password</div>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full bg-bg-base border border-border-subtle rounded-md px-3 py-2 text-sm"
            required
          />
        </label>
        {err ? <div className="text-xs text-neg">{err}</div> : null}
        <button type="submit" className="btn btn-primary w-full justify-center" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <div className="text-[11px] text-text-faint">
          First boot: default email is <code className="text-text-muted">admin@portfolio.local</code> with the
          password from <code className="text-text-muted">APP_ADMIN_PASSWORD</code>.
        </div>
      </form>
    </div>
  );
}
