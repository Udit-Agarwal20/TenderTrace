import { due } from "./api";
import { useState } from "react";
import { RefreshCw, Printer, Download, ArrowUpRight } from "lucide-react";
import type { Props } from "./shell";
import { Project, Fact, Finding, request, readOnly, blob } from "./api";
import { Upload, Status, Preview, Pager } from "./shared";

export function Tender(
  props: Props & { project: Project; initial: string; vault: () => void },
) {
  const { project, data, task, refresh, busy, vault } = props;
  const docs = data.documents.filter((d) => d.project === project.id);
  const runs = data.runs.filter((r) => r.project === project.id);
  const [preview, setPreview] = useState("");
  const [tab, change] = useState(
      runs.some((r) => r.id === props.initial) ? "Amendments" : "Evidence",
    ),
    [id, setId] = useState(
      runs.find((r) => r.id === props.initial || r.document === props.initial)
        ?.id || "",
    ),
    [q, setQ] = useState(""),
    [cat, setCat] = useState(""),
    [status, setStatus] = useState(""),
    [selected, select] = useState(""),
    [source, show] = useState<Fact>(),
    [page, setPage] = useState(0);
  const run = runs.find((r) => r.id === id) || runs[0];
  const rows = run?.results || [];
  const gaps = rows.filter(
    (r) => !["Supported", "Not applicable"].includes(r.status),
  );
  const filtered = rows.filter(
    (r) =>
      (!cat || r.category === cat) &&
      (!status ||
        (status === "Gaps" ? gaps.includes(r) : r.status === status)) &&
      (r.title + " " + r.quote).toLowerCase().includes(q.toLowerCase()),
  );
  const finding =
    filtered.find((r) => r.id === selected) || filtered[page * 10];
  const proof = source || finding;
  const locked = readOnly();
  function reset() {
    select("");
    show(undefined);
    setPage(0);
  }
  function clear() {
    reset();
    setQ("");
    setCat("");
    setStatus("");
  }
  function open(f: Fact, parent: Finding) {
    clear();
    change("Evidence");
    select(parent.id);
    setPage(Math.floor(rows.indexOf(parent) / 10));
    show(f);
    requestAnimationFrame(() =>
      document.querySelector(".preview")?.scrollIntoView({ block: "center" }),
    );
  }
  async function csv() {
    const a = document.createElement("a");
    a.href = await blob(run.id, true);
    a.download = "requirements.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  function cite(x: Fact, parent: Finding) {
    return (
      <button className="link" onClick={() => open(x, parent)}>
        {x.name} · p. {x.page} <ArrowUpRight size={14} />
      </button>
    );
  }
  function detail(f: Finding) {
    return (
      <>
        <Status value={f.status} />
        <h2>{f.title}</h2>
        <small>
          {f.category} ·{" "}
          {f.mandatory === null
            ? "Check applicability"
            : f.mandatory
              ? "Mandatory"
              : "Optional"}{" "}
          {f.period}
        </small>
        <blockquote>{f.quote}</blockquote>
        {cite(f, f)}
        {f.condition && <p>{f.condition}</p>}
        <strong>{f.reason}</strong>
        <p>{f.action}</p>
        {f.warning && f.warning !== f.reason && <p>Review · {f.warning}</p>}
        {f.advice && <p>AI suggestion · {f.advice}</p>}
        {f.sources.map((x) => (
          <div className="stack proof" key={x.id}>
            <small>
              {x.reviewed ? "User reviewed" : "Extracted evidence"} · {x.value}{" "}
              {x.expires}
            </small>
            <blockquote>{x.quote}</blockquote>
            {cite(x, f)}
          </div>
        ))}
        {f.review && <strong>Reviewer · {f.review}</strong>}
      </>
    );
  }
  return (
    <>
      <div className="tools stack">
        <details
          key={run?.phase || "new"}
          open={!run?.results}
          className="manage"
        >
          <summary>Manage files and analysis</summary>
          <div className="stack">
            <div className="between">
              <button onClick={vault}>
                Company evidence ({data.documents.length - docs.length})
              </button>
              {!!docs.length && !locked && (
                <button
                  disabled={busy}
                  onClick={() =>
                    void task(async () => {
                      await request(
                        "/projects/" + project.id + "/analyze",
                        "POST",
                      );
                      setId("");
                      clear();
                      await refresh();
                    })
                  }
                >
                  <RefreshCw size={15} />
                  Reanalyze latest
                </button>
              )}
            </div>
            <Upload
              {...props}
              refresh={async () => {
                setId("");
                clear();
                await refresh();
              }}
              project={project.id}
            />
            {!!docs.length && (
              <details>
                <summary>Source files ({docs.length})</summary>
                {docs.map((d) => (
                  <div key={d.id} className="between">
                    <button
                      className="link"
                      aria-expanded={preview === d.id}
                      onClick={() => setPreview(preview === d.id ? "" : d.id)}
                    >
                      {d.name} · {d.count} pages
                    </button>
                    {!locked && (
                      <button
                        className="danger"
                        onClick={() => {
                          if (
                            confirm(
                              "Delete this PDF and its analysis history, including later comparisons for this tender?",
                            )
                          )
                            void task(async () => {
                              await request("/documents/" + d.id, "DELETE");
                              clear();
                              await refresh();
                            });
                        }}
                      >
                        Delete
                      </button>
                    )}
                    {preview === d.id && (
                      <Preview id={d.id} name={d.name} count={d.count} />
                    )}
                  </div>
                ))}
              </details>
            )}
          </div>
        </details>
        {!!run && (
          <div className="between">
            <select
              aria-label="Analysis version"
              value={run.id}
              onChange={(e) => {
                setId(e.target.value);
                clear();
              }}
            >
              {runs.map((r, i) => (
                <option key={r.id} value={r.id}>
                  Run {runs.length - i} ·{" "}
                  {docs.find((d) => d.id === r.document)?.name} ·{" "}
                  {r.phase === "Ready" ? "Analyzed" : r.phase}
                </option>
              ))}
            </select>
            <small title="Text-only extraction may miss scanned pages and tables. Check original clauses.">
              {run.engine} · {new Date(run.created).toLocaleString()}
            </small>
          </div>
        )}
      </div>
      {!run ? (
        <div className="panel">
          {!data.profile.ai &&
            "Rule-based extraction may miss clauses and table entries. Verify against the source. "}{" "}
          Upload the original tender PDF to start. Add revised PDFs here later
          to compare clauses.
        </div>
      ) : !run.results ? (
        <div role="status" className="panel">
          {run.phase === "Failed"
            ? "Extraction failed. Check the text, AI configuration and source format, then retry."
            : run.phase + "… If interrupted, retry after 15 minutes."}
        </div>
      ) : (
        <>
          <button
            className="summary"
            onClick={() => {
              clear();
              change("Evidence");
              setStatus("Gaps");
            }}
          >
            {rows.length} requirements · {gaps.length} need attention ·{" "}
            {rows.filter((x) => x.status === "Missing").length} missing ·{" "}
            {due(rows.find((x) => x.category === "Deadline")?.value)}
          </button>
          <div className="tabs">
            {["Evidence", "Amendments", "Report"].map((t) => (
              <button
                aria-pressed={tab === t}
                key={t}
                onClick={() => {
                  change(t);
                  clear();
                }}
              >
                {t}
              </button>
            ))}
          </div>
          {tab !== "Amendments" && (
            <div className="filters">
              <input
                aria-label="Search requirements"
                placeholder="Search requirements"
                value={q}
                onChange={(e) => {
                  setQ(e.target.value);
                  reset();
                }}
              />
              <select
                aria-label="Category"
                value={cat}
                onChange={(e) => {
                  setCat(e.target.value);
                  reset();
                }}
              >
                <option value="">All categories</option>
                {Array.from(new Set(rows.map((x) => x.category))).map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
              <select
                aria-label="Status"
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value);
                  reset();
                }}
              >
                <option value="">All findings</option>
                <option value="Gaps">Needs attention</option>
                {Array.from(new Set(rows.map((x) => x.status))).map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </div>
          )}
          {tab === "Evidence" && (
            <div className="split">
              <div className="stack">
                {!filtered.length && <p>No matching requirements.</p>}
                {filtered.slice(page * 10, page * 10 + 10).map((f) => (
                  <button
                    key={f.id}
                    aria-pressed={f === finding}
                    onClick={() => {
                      select(f.id);
                      if (matchMedia("(max-width:850px)").matches)
                        requestAnimationFrame(() =>
                          document.getElementById("finding")?.focus(),
                        );
                      show(undefined);
                    }}
                    className={"pick " + (f === finding ? "selected" : "")}
                  >
                    <span>
                      {f.title}
                      <small>
                        {f.category} · p. {f.page}
                      </small>
                    </span>
                    <Status value={f.status} />
                  </button>
                ))}
                <Pager
                  page={page}
                  total={filtered.length}
                  go={(i) => {
                    reset();
                    setPage(i);
                  }}
                />
              </div>
              {finding && (
                <div
                  id="finding"
                  tabIndex={-1}
                  key={finding.id}
                  className="panel stack"
                >
                  {detail(finding)}
                  {!locked && (
                    <details>
                      <summary>Manual review</summary>
                      <form
                        className="stack"
                        onSubmit={(e) => {
                          e.preventDefault();
                          const form = new FormData(e.currentTarget);
                          void task(async () => {
                            await request(
                              "/runs/" + run.id + "/" + rows.indexOf(finding),
                              "PATCH",
                              {
                                note: form.get("note"),
                                exempt: form.has("exempt"),
                              },
                            );
                            await refresh();
                          });
                        }}
                      >
                        <label>
                          Review note or justification
                          <input
                            name="note"
                            defaultValue={finding.review}
                            maxLength={125}
                            required
                          />
                        </label>
                        <label>
                          <input
                            type="checkbox"
                            name="exempt"
                            defaultChecked={finding.status === "Not applicable"}
                          />{" "}
                          Mark not applicable
                        </label>
                        <button>Save review</button>
                      </form>
                    </details>
                  )}
                  <Preview
                    key={proof.id}
                    id={proof.doc}
                    name={proof.name}
                    page={proof.page}
                    count={
                      data.documents.find((d) => d.id === proof.doc)?.count || 1
                    }
                  />
                </div>
              )}
            </div>
          )}
          {tab === "Amendments" && (
            <>
              <h2>{run.changes?.length || 0} changed clauses</h2>
              <p>
                Recheck each affected clause. This run reassessed the full
                tender against available evidence.
              </p>
              {run.changes?.map((c, i) => (
                <div className="panel stack" key={i}>
                  <strong>
                    {c.kind} · {(c.after || c.before)?.title}
                  </strong>
                  <div className="split">
                    {[c.before, c.after].map((x, j) => (
                      <div className={"stack version v" + j} key={j}>
                        <small>{j ? "Revised" : "Previous"}</small>
                        {x ? (
                          <>
                            <blockquote>{x.quote}</blockquote>
                            <Status value={x.status} />
                            <button
                              className="link"
                              onClick={() => {
                                show(x);
                                requestAnimationFrame(() =>
                                  document
                                    .querySelector(".preview")
                                    ?.scrollIntoView({ block: "center" }),
                                );
                              }}
                            >
                              {x.name} · p. {x.page} ↗
                            </button>
                          </>
                        ) : (
                          "—"
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
              {source && (
                <Preview
                  key={source.id}
                  id={source.doc}
                  page={source.page}
                  count={docs.find((d) => d.id === source.doc)?.count || 1}
                  name={source.name}
                />
              )}
            </>
          )}
          {tab === "Report" && (
            <>
              <h2>Preparation assessment</h2>
              <p>
                {run.engine} · {new Date(run.created).toLocaleString()} ·
                Showing {filtered.length} of {rows.length}. Preparation aid
                only. This is not official procurement advice.
              </p>
              <div className="row tools">
                <button onClick={() => window.print()}>
                  <Printer size={16} />
                  Print / PDF
                </button>
                <button onClick={() => void task(csv)}>
                  <Download size={16} />
                  All rows CSV
                </button>
              </div>
              {run.changes?.map((c, i) => (
                <p key={i}>
                  {c.kind} · {c.before?.quote} → {c.after?.quote}
                </p>
              ))}
              {filtered.map((f) => (
                <article className="panel stack" key={f.id}>
                  {detail(f)}
                </article>
              ))}
            </>
          )}
        </>
      )}
    </>
  );
}
