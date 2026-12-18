"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Brand } from "../brand";
import {
  configured,
  isLocal,
  request,
  supa,
  Data,
  readOnly,
  Task,
} from "./api";
import { Shell } from "./shell";
export default function Workspace() {
  const router = useRouter();
  const [mode, setMode] = useState("loading"),
    [data, setData] = useState<Data>(),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState(""),
    [email, setEmail] = useState(""),
    [password, setPassword] = useState("");
  const refresh = async () => {
    const d = await request("/state");
    setData(d);
    setMode("open");
  };
  const task: Task = async (job) => {
    setBusy(true);
    setMessage("");
    try {
      await job();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not complete request");
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    let on = true;
    async function start() {
      const q = new URLSearchParams(location.search);
      if (q.has("signin")) {
        sessionStorage.removeItem("tt");
        sessionStorage.removeItem("sample");
        history.replaceState(null, "", "/workspace");
      }
      if (q.has("demo")) {
        const t =
          supa || !isLocal()
            ? "snapshot"
            : (await request("/sample", "POST")).token;
        sessionStorage.setItem("tt", t);
        sessionStorage.setItem("sample", "1");
        history.replaceState(null, "", "/workspace");
      } else if (!configured() && !readOnly()) {
        setMode("unavailable");
        return;
      } else if (q.has("recover") && supa) {
        if (!(await supa.auth.getSession()).data.session) {
          setMode("reset");
          setMessage("Recovery link expired. Request a new one.");
          return;
        }
        setMode("recover");
        return;
      } else if (q.has("signup")) {
        sessionStorage.removeItem("tt");
        sessionStorage.removeItem("sample");
        setMode("signup");
        return;
      }
      if (!on) return;
      if (
        sessionStorage.getItem("tt") ||
        (await supa?.auth.getSession())?.data.session
      )
        await refresh();
      else setMode("login");
    }
    function expired() {
      if (readOnly()) return;
      sessionStorage.removeItem("tt");
      sessionStorage.removeItem("sample");
      setData(undefined);
      setPassword("");
      setMode("login");
    }
    window.addEventListener("sessionexpired", expired);
    const listener = supa?.auth.onAuthStateChange((event) => {
      if (event === "SIGNED_OUT") expired();
    });
    const timer = setTimeout(
      () =>
        start().catch(() => {
          setMessage(
            "Could not open workspace. Check the API connection or sign in again.",
          );
          setMode("login");
        }),
      0,
    );
    return () => {
      on = false;
      window.removeEventListener("sessionexpired", expired);
      listener?.data.subscription.unsubscribe();
      clearTimeout(timer);
    };
  }, []);
  async function logout() {
    if (supa && !readOnly()) {
      const { error } = await supa.auth.signOut({ scope: "local" });
      if (error) throw error;
    } else if (!supa && !readOnly()) await request("/local", "DELETE");
    sessionStorage.removeItem("tt");
    sessionStorage.removeItem("sample");
    router.replace("/");
  }
  async function submit() {
    if (!configured()) throw Error("Service unavailable");
    if (supa) {
      const creds = { email, password };
      const r =
        mode === "reset"
          ? await supa.auth.resetPasswordForEmail(email, {
              redirectTo: location.origin + "/workspace?recover",
            })
          : mode === "recover"
            ? await supa.auth.updateUser({ password })
            : mode === "signup"
              ? await supa.auth.signUp({
                  ...creds,
                  options: { emailRedirectTo: location.origin + "/workspace" },
                })
              : await supa.auth.signInWithPassword(creds);
      if (r.error) throw r.error;
      if (mode === "reset" || !(await supa.auth.getSession()).data.session) {
        setMessage("Check your inbox for a confirmation link.");
        return;
      }
      sessionStorage.removeItem("tt");
    } else
      sessionStorage.setItem(
        "tt",
        (
          await request("/local", "POST", {
            email,
            password,
            signup: mode === "signup",
          })
        ).token,
      );
    sessionStorage.removeItem("sample");
    history.replaceState(null, "", "/workspace");
    await refresh();
  }
  const notice = message && (
    <div className="notice" role="alert">
      <span>{message}</span>
      <button
        type="button"
        aria-label="Dismiss message"
        onClick={() => setMessage("")}
      >
        ×
      </button>
    </div>
  );
  if (data)
    return (
      <>
        {notice}
        <Shell {...{ data, task, refresh, busy, logout }} />
      </>
    );
  const title =
    mode === "signup"
      ? "Create account"
      : mode === "reset"
        ? "Reset password"
        : mode === "recover"
          ? "Set new password"
          : "Sign in";
  return (
    <main className="gate">
      {notice}
      <Brand />
      {mode === "unavailable" ? (
        <div className="panel stack">
          <h1>Sign-in unavailable</h1>
          <p>This deployment needs a configured API and Supabase project.</p>
          <a href="/workspace?demo">Explore the read-only demo →</a>
        </div>
      ) : mode === "loading" ? (
        <div className="skeleton" role="status">
          Opening workspace…
        </div>
      ) : (
        <form
          className="panel stack"
          onSubmit={(e) => {
            e.preventDefault();
            void task(submit);
          }}
        >
          <h1>{title}</h1>
          {!supa && <p>Local development · Use sample data only.</p>}
          {mode !== "recover" && (
            <label>
              Email
              <input
                required
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
          )}
          {mode !== "reset" && (
            <label>
              Password
              <input
                required
                minLength={8}
                maxLength={128}
                type="password"
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
                placeholder="At least 8 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
          )}
          <button className="primary" disabled={busy}>
            {busy ? "Please wait…" : title}
          </button>
          <button
            type="button"
            onClick={() => {
              setMessage("");
              setMode(mode === "login" ? "signup" : "login");
            }}
          >
            {mode === "login" ? "Create an account" : "Back to sign in"}
          </button>
          {supa && mode === "login" && (
            <button
              type="button"
              className="link"
              onClick={() => setMode("reset")}
            >
              Forgot password?
            </button>
          )}
          <a href="/workspace?demo">Explore synthetic demo →</a>
        </form>
      )}
    </main>
  );
}
