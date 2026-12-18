import type { Metadata } from "next";
import {
  ArrowRight,
  Play,
  Check,
  Clock3,
  FileMinus2,
  ScanText,
  Files,
  GitCompareArrows,
  Plus,
  ArrowUpRight,
} from "lucide-react";
import { Brand } from "./brand";
export const metadata: Metadata = {
  alternates: { canonical: "/" },
};
const steps = [
  [
    ScanText,
    "Upload a tender",
    "Drop in a text PDF. Review the extracted eligibility clauses, amounts and deadlines alongside the original pages.",
  ],
  [
    Files,
    "Match your evidence",
    "Add certificates and financial statements to your company vault. Check each finding against the source.",
  ],
  [
    GitCompareArrows,
    "Prepare your bid",
    "See what changed in a revision. Resolve gaps and export a checklist for your team.",
  ],
] as const;
function Tower() {
  return (
    <svg
      className="tower"
      viewBox="0 0 180 120"
      stroke="currentColor"
      fill="none"
      strokeWidth=".85"
      aria-hidden
    >
      {[0, 1, 2].map((i) => (
        <g
          key={i}
          transform={
            [
              "translate(79 2)",
              "translate(33 53) scale(.56)",
              "translate(8 78) scale(.32)",
            ][i]
          }
        >
          <path d="M-19 112L-6 48 -3 9 0 1 3 9 6 48 19 112 M-18 108L12 82 -9 62 6 45 -5 27 3 10 M18 108L-12 82 9 62 -6 45 5 27 -3 10 M-13 85H13 M-9 64H9 M-6 46H6" />
          {[15, 31, 47].map((y) => (
            <path
              key={y}
              d={`M-4 ${y - 6}l-21 6 h50 l-21 -6 M-23 ${y}v5 M23 ${y}v5`}
            />
          ))}
        </g>
      ))}
      {[20, 36, 52].map((y) => (
        <path
          key={y}
          d={`M0 ${y + 64} Q30 93 56 ${y} Q113 ${y + 44} 180 ${y - 10} M102 ${y} Q140 ${y + 22} 180 ${y - 6}`}
        />
      ))}
      <path d="M0 115h179 M15 118h92 M125 118h40" />
    </svg>
  );
}
function Illustration() {
  return (
    <div
      className="visual"
      role="img"
      aria-label="Example electrical maintenance tender. Turnover supported, ISO expired, authorization missing."
    >
      <div className="art">
        <div className="sheet rear" />
        <div className="sheet rear second" />
        <div className="sheet paper">
          <div className="dochead">
            <div>
              <small>NOTICE INVITING TENDER</small>
              <h3>
                Electrical
                <br />
                Maintenance
                <br />
                Contract
              </h3>
            </div>
            <Tower />
          </div>
          <div className="ref">REF. &nbsp; EMD / 2026 / 047</div>
          <h4>03 &nbsp; Eligibility criteria</h4>
          {[
            "Annual turnover ≥ ₹25 lakh",
            "Valid ISO 9001 certificate",
            "Manufacturer authorization",
          ].map((label, i) => (
            <div className={"clause c" + i} key={label}>
              <div>
                <span>3.{i + 1}</span> <mark>{label}</mark>
              </div>
              <i />
              <i />
            </div>
          ))}
          <div className="footline">
            TENDER DOCUMENT <span>03 / 18</span>
          </div>
        </div>
        {[
          [Check, "Supported"],
          [Clock3, "Expired"],
          [FileMinus2, "Missing"],
        ].map(([Icon, label], i) => (
          <div key={i} className={"tag c" + i}>
            <svg viewBox="0 0 103 50">
              <path d="M2 46H42Q50 46 50 37V14Q50 5 60 5H103" />
              <circle cx="4" cy="46" r="4" />
            </svg>
            <b>
              <Icon size={16} strokeWidth={2.5} />
            </b>
            {String(label)}
          </div>
        ))}
      </div>
    </div>
  );
}
function Actions() {
  return (
    <div className="actions">
      <a className="button primary" href="/workspace?signup">
        Get started free <ArrowRight size={18} />
      </a>
      <a className="button" href="/workspace?demo">
        <Play size={16} fill="currentColor" />
        Try live demo
      </a>
    </div>
  );
}
export default function Home() {
  return (
    <main className="home">
      <header>
        <div className="bound top">
          <Brand />
          <nav>
            <a href="#how">How it works</a>
            <a href="#features">Features</a>
            <a href="#faq">FAQ</a>
          </nav>
          <div className="row">
            <a href="/workspace" className="login">
              Sign in
            </a>
            <a className="button primary" href="/workspace?signup">
              Get started <ArrowUpRight size={17} />
            </a>
          </div>
        </div>
      </header>
      <section className="bound hero">
        <div className="intro">
          <div className="eyebrow">Tender intelligence for MSMEs</div>
          <h1>
            Know what you
            <br />
            qualify for.{" "}
            <em>
              Know
              <br />
              what’s missing.
            </em>
          </h1>
          <p>
            Turn complex tender PDFs into a clear checklist. Match requirements
            to your company documents and trace every finding back to its
            source.
          </p>
          <Actions />
        </div>
        <Illustration />
      </section>
      <section className="how" id="how">
        <div className="bound">
          <div className="eyebrow">How it works</div>
          <h2>From tender to checklist in three steps.</h2>
          <div className="steps">
            {steps.map(([Icon, title, copy], i) => (
              <article key={title}>
                <div>
                  <Icon size={27} />
                  <span>0{i + 1}</span>
                </div>
                <h3>{title}</h3>
                <p>{copy}</p>
              </article>
            ))}
          </div>
        </div>
      </section>
      <section className="bound lower" id="features">
        <div>
          <div className="eyebrow">Evidence explorer</div>
          <h2>
            Check the numbers
            <br />
            behind each finding.
          </h2>
          <p>
            Instead of searching across folders and spreadsheets, compare both
            tender versions against the same company record. Review the evidence
            and source pages behind every change.
          </p>
          <a className="inline" href="/workspace?demo">
            Explore the sample workspace <ArrowRight size={17} />
          </a>
        </div>
        <div className="example">
          <small>SYNTHETIC EXAMPLE &nbsp; / &nbsp; ANNUAL TURNOVER</small>
          <h3>Company statement · ₹32 lakh</h3>
          <p>Financial year 2025–26 · Page 1</p>
          <div>
            Original · ₹25 lakh minimum <strong>Supported</strong>
          </div>
          <div>
            Revision · ₹40 lakh minimum <strong>Insufficient</strong>
          </div>
        </div>
      </section>
      <section className="bound lower" id="faq">
        <h2>Common questions</h2>
        <div>
          {[
            [
              "Who is TenderTrace for?",
              "Indian MSMEs, contractors, suppliers and consultants preparing government bids.",
            ],
            [
              "Can I review scanned PDFs?",
              "Run OCR first. TenderTrace reads text PDFs and flags pages with insufficient text. Check tables and scanned originals manually.",
            ],
            [
              "Where do my documents go?",
              "Workspace uploads stay out of Gemini. The server uses rule-based checks for your documents. Use synthetic data in the demo.",
            ],
            [
              "Does this confirm eligibility?",
              "No. Review the source pages, exemptions and latest corrigenda with the issuing authority. TenderTrace does not authenticate certificates, submit bids or process payments.",
            ],
          ].map(([q, a]) => (
            <details key={q}>
              <summary>
                {q}
                <Plus size={18} />
              </summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>
      <footer>
        <div className="bound top">
          <Brand />
          <Actions />
        </div>
      </footer>
    </main>
  );
}
