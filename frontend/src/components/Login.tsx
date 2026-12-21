import { useState } from "react";
import type { FormEvent } from "react";
import { Leaf } from "./Icon";

export function Login({ onLogin }: { onLogin: (password: string) => Promise<string | null> }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(await onLogin(password));
    setBusy(false);
    setPassword("");
  };

  return (
    <main className="login">
      <form onSubmit={submit} aria-labelledby="login-title">
        <Leaf className="leaf big" />
        <h1 id="login-title">TWCM</h1>
        <p className="tag-small">Enter your password to open your library.</p>
        <label className="sr" htmlFor="pw">Password</label>
        <input
          id="pw"
          type="password"
          autoComplete="current-password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoFocus
        />
        {error && <p className="login-error" role="alert">{error}</p>}
        <button className="btn solid" type="submit" disabled={busy || password.length === 0}>
          {busy ? "Checking…" : "Sign in"}
        </button>
      </form>
    </main>
  );
}
