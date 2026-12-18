import { useState } from "react";
import { ArrowLeft, Sparkles } from "lucide-react";
import { request, readOnly, configured } from "./api";

type Result = {
  mode: "live" | "cached";
  generated: string;
  modified: boolean;
  versions: {
    name: string;
    quote: string;
    value: string | null;
    source: string;
    reason: string;
    score: number;
    status: string;
  }[];
};

export function LiveDemo({ back }: { back: () => void }) {
  const [result, setResult] = useState<Result>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  async function run() {
    setLoading(true);
    setError("");
    setResult(undefined);
    try {
      if (readOnly()) {
        const response = await fetch("/sample/gemini.json");
        if (!response.ok) throw Error("Recorded example unavailable.");
        setResult(await response.json());
      } else setResult(await request("/demo/turnover", "POST"));
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Demo unavailable. Try again later.",
      );
    } finally {
      setLoading(false);
    }
  }
  return (
    <>
      <section className="panel stack">
        <div className="between">
          <h2>Electrical maintenance contract</h2>
          <span className="status Review">Synthetic documents only</span>
        </div>
        <p>
          Compare two tender revisions with a sample turnover statement and GST
          certificate. Gemini only receives these fixed excerpts. Your files and
          profile stay out of the demo.
        </p>
        <div className="summary demo-label">
          Deterministic rules · FY 2025-26
        </div>
        <div className="metrics demo-metrics">
          <div>
            Original minimum<strong>₹25 lakh</strong>
          </div>
          <div>
            Revised minimum<strong>₹40 lakh</strong>
          </div>
          <div>
            Statement<strong>₹32 lakh</strong>
          </div>
        </div>
        <p>
          The original threshold is met. The amendment leaves an ₹8 lakh
          shortfall.
        </p>
        <div className="between">
          {readOnly() ? (
            <div className="row">
              <button className="primary" disabled={loading} onClick={run}>
                View recorded Gemini result
              </button>
              {configured() && (
                <a className="button" href="/workspace?signin">
                  Sign in to run Gemini
                </a>
              )}
            </div>
          ) : (
            <button className="primary" disabled={loading} onClick={run}>
              <Sparkles size={16} />
              {loading
                ? "Checking sample clauses…"
                : result
                  ? "Check cached result"
                  : "Run Gemini demo"}
            </button>
          )}
          <small>
            Gemini 3.1 Flash-Lite ·{" "}
            {readOnly()
              ? "Recorded synthetic example"
              : "Results shared for 24 hours"}
          </small>
        </div>
      </section>
      {loading && (
        <p role="status">
          Waiting for the demo service. This may take a minute.
        </p>
      )}
      {error && (
        <p className="panel" role="alert">
          {error}
        </p>
      )}
      {result && (
        <section className="panel stack">
          <div className="between">
            <h2 aria-live="polite">
              {result.mode === "live"
                ? "Live Gemini result"
                : "Cached Gemini result"}
            </h2>
            <small>
              Generated {new Date(result.generated).toLocaleString()}
            </small>
          </div>
          <p>
            {result.mode === "cached"
              ? "Showing a saved result. This request made no model calls."
              : "Gemini extracted both clauses and embedded the sample evidence."}{" "}
            {result.modified
              ? "One threshold change detected."
              : "Review the two clauses manually."}
          </p>
          <div className="demo-pair">
            {result.versions.map((v) => (
              <article className="stack" key={v.name}>
                <small>{v.name} · Page 1</small>
                <blockquote>{v.quote}</blockquote>
                <div className="between">
                  <strong>{v.value || "Verify amount"}</strong>
                  <span className={"status " + v.status}>{v.status}</span>
                </div>
                <p>
                  {v.status === "Review" && v.value && !v.value.includes("INR")
                    ? "Confirm the currency. The extracted value omits INR from the quoted clause."
                    : v.reason}
                </p>
                <small>
                  Closest evidence · {v.source} · Page 1<br />
                  Cosine similarity {v.score.toFixed(3)}
                </small>
              </article>
            ))}
          </div>
          <small>
            gemini-embedding-001 ranks the two evidence excerpts. Python checks
            the amounts. Similarity does not establish eligibility.
          </small>
        </section>
      )}
      <div>
        <button className="link" onClick={back}>
          <ArrowLeft size={16} />
          Back to dashboard
        </button>
      </div>
    </>
  );
}
