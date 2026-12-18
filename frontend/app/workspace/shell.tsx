import { due } from "./api";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Sparkles,
  FolderOpen,
  Files,
  Settings,
  LogOut,
  Plus,
  ArrowRight,
  FileText,
  History,
  Archive,
  PenLine,
} from "lucide-react";
import { Brand } from "../brand";
import { Data, Task, request, readOnly } from "./api";
import { Upload, Preview, Pager } from "./shared";
import { LiveDemo } from "./live-demo";
import { Tender } from "./tender";
export type Props = {
  data: Data;
  task: Task;
  refresh: () => Promise<void>;
  busy: boolean;
};
const nav = [
  ["Dashboard", LayoutDashboard],
  ["Tenders", FolderOpen],
  ["Document vault", Files],
  ["Settings", Settings],
] as const;
const categories = [
  "Electrical services",
  "Construction",
  "Maintenance",
  "Government supplier",
  "Tender consultancy",
  "Other",
];
export function Shell(props: Props & { logout: () => Promise<void> }) {
  const { data, task, refresh, busy, logout } = props;
  const { projects, profile, documents, runs } = data;
  const [view, setView] = useState(profile.company ? "Dashboard" : "Settings"),
    [search, filter] = useState(""),
    [archived, archive] = useState(false),
    [page, setPage] = useState(0);
  const [target, setTarget] = useState("");
  const demo = !!sessionStorage.getItem("sample"),
    locked = readOnly();
  const active = projects.filter((p) => !p.archived);
  const project = projects.find((p) => p.id === view);
  const visible = projects.filter(
    (p) =>
      p.archived === archived &&
      p.name.toLowerCase().includes(search.toLowerCase()),
  );
  const latest = active
    .map((p) => runs.find((r) => r.project === p.id && r.results))
    .flatMap((r) => r?.results || []);
  useEffect(() => {
    if (busy || locked) return;
    const pending = runs.filter(
      (r) =>
        !["Failed", "Ready"].includes(r.phase) &&
        Date.now() - Date.parse(r.created) < 900000,
    );
    if (!pending.length) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const current: Record<string, string> = await request("/progress");
        if (stopped) return;
        if (pending.some((r) => current[r.id] !== r.phase)) {
          await task(refresh);
          return;
        }
      } catch {
        if (!stopped) await task(refresh);
        return;
      }
      timer = setTimeout(poll, 3000);
    }
    timer = setTimeout(poll, 3000);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [runs, task, refresh, busy, locked]);
  function go(v: string, record = "") {
    setTarget(record);
    setView(v);
    filter("");
    setPage(0);
    archive(false);
    window.scrollTo(0, 0);
  }
  function change(path: string, body: unknown) {
    setPage(0);
    void task(async () => {
      await request(path, "PATCH", body);
      await refresh();
    });
  }
  return (
    <div className="shell">
      <aside>
        <Brand />
        <div className="company">{profile.company || "New workspace"}</div>
        <nav>
          {nav.map(([v, Icon]) => (
            <button
              key={v}
              aria-current={
                (project ? "Tenders" : view) === v ? "page" : undefined
              }
              onClick={() => go(v)}
            >
              <Icon size={18} />
              {v}
            </button>
          ))}
        </nav>
        <button className="exit" onClick={() => void task(logout)}>
          <LogOut size={17} />
          {demo ? "Exit demo" : "Sign out"}
        </button>
      </aside>
      <main className="work">
        <div className="bar">
          <span>
            {demo
              ? "Synthetic demo · " +
                (locked ? "Read-only snapshot" : "Local sandbox")
              : profile.category || "Set up your profile"}
          </span>
          <span>
            {view === "Live AI Demo"
              ? "Fixed example · No uploads"
              : "Rules only · check coverage"}
          </span>
        </div>
        <div className="content stack">
          <div className="between">
            <h1>{project?.name || view}</h1>
            <div className="row">
              {view === "Dashboard" && (
                <button onClick={() => go("Live AI Demo")}>
                  <Sparkles size={16} />
                  Live AI Demo
                </button>
              )}
              {!locked && ["Dashboard", "Tenders"].includes(view) && (
                <button className="primary" onClick={() => go("New tender")}>
                  <Plus size={16} />
                  New tender
                </button>
              )}
            </div>
          </div>
          {view === "Live AI Demo" && <LiveDemo back={() => go("Dashboard")} />}
          {view === "Dashboard" && (
            <>
              <div className="metrics">
                {[
                  ["Active tenders", active.length],
                  [
                    "Needs attention",
                    latest.filter(
                      (x) =>
                        !["Supported", "Not applicable"].includes(x.status),
                    ).length,
                  ],
                  [
                    "Missing evidence",
                    latest.filter((x) => x.status === "Missing").length,
                  ],
                ].map(([k, v]) => (
                  <div className="panel" key={k}>
                    {k}
                    <strong>{v}</strong>
                  </div>
                ))}
              </div>
              <div className="between">
                <h2>Active tenders</h2>
                <button className="link" onClick={() => go("Tenders")}>
                  View all <ArrowRight size={15} />
                </button>
              </div>
            </>
          )}
          {view === "Tenders" && (
            <div className="row">
              <input
                placeholder="Search tenders"
                aria-label="Search tenders"
                value={search}
                onChange={(e) => {
                  filter(e.target.value);
                  setPage(0);
                }}
              />
              <select
                aria-label="Project status"
                onChange={(e) => {
                  archive(!!+e.target.value);
                  setPage(0);
                }}
                value={+archived}
              >
                <option value="0">Active</option>
                <option value="1">Archived</option>
              </select>
            </div>
          )}
          {["Tenders", "Dashboard"].includes(view) && (
            <div className="panel list">
              {!visible.length && (
                <p>
                  No tenders here yet. Create a project to review your first
                  PDF.
                </p>
              )}
              {visible
                .slice(page * 10, page * 10 + (view === "Dashboard" ? 4 : 10))
                .map((p) => {
                  const run = runs.find((r) => r.project === p.id),
                    deadline = run?.results?.find(
                      (x) => x.category === "Deadline",
                    )?.value;
                  return (
                    <div key={p.id} className="project">
                      <button className="link" onClick={() => go(p.id)}>
                        <FolderOpen size={20} />
                        {p.name}
                      </button>
                      <span>
                        {run?.phase === "Ready"
                          ? "Analysis complete"
                          : run?.phase || "Awaiting PDF"}
                      </span>
                      <span>{due(deadline)}</span>
                      {!locked && view === "Tenders" ? (
                        <div className="row">
                          <button
                            title="Rename"
                            aria-label="Rename"
                            onClick={() => {
                              const name = prompt("Tender name", p.name);
                              if (name?.trim())
                                change("/projects/" + p.id, { name, archived });
                            }}
                          >
                            <PenLine size={15} />
                          </button>
                          <button
                            title={archived ? "Restore" : "Archive"}
                            aria-label={archived ? "Restore" : "Archive"}
                            onClick={() =>
                              change("/projects/" + p.id, {
                                name: p.name,
                                archived: !archived,
                              })
                            }
                          >
                            <Archive size={15} />
                          </button>
                        </div>
                      ) : (
                        <button
                          aria-label="Open tender"
                          onClick={() => go(p.id)}
                        >
                          <ArrowRight size={16} />
                        </button>
                      )}
                    </div>
                  );
                })}
              {view === "Tenders" && (
                <Pager page={page} total={visible.length} go={setPage} />
              )}
            </div>
          )}
          {view === "Dashboard" && (
            <div className="split">
              <div className="panel stack">
                <h2>Recent documents</h2>
                {documents.slice(0, 5).map((d) => (
                  <button
                    className="link"
                    key={d.id}
                    onClick={() => go(d.project || "Document vault", d.id)}
                  >
                    <FileText size={17} />
                    {d.name}
                  </button>
                ))}
                {!documents.length && (
                  <p>Upload your company records to reuse evidence.</p>
                )}
              </div>
              <div className="panel stack">
                <h2>Recent amendments</h2>
                {runs
                  .filter((r) => r.changes?.length)
                  .slice(0, 4)
                  .map((r) => (
                    <button
                      className="link"
                      key={r.id}
                      onClick={() => go(r.project, r.id)}
                    >
                      <History size={18} />
                      {projects.find((p) => p.id === r.project)?.name} ·{" "}
                      {r.changes?.length} changes
                    </button>
                  ))}
                {!runs.some((r) => r.changes?.length) && (
                  <p>Changes appear after you analyze a revised tender.</p>
                )}
              </div>
            </div>
          )}
          {view === "New tender" && (
            <form
              className="panel stack"
              onSubmit={(e) => {
                e.preventDefault();
                const name = new FormData(e.currentTarget).get("name");
                void task(async () => {
                  const p = await request("/projects", "POST", { name });
                  await refresh();
                  go(p.id);
                });
              }}
            >
              <label>
                Tender name
                <input
                  name="name"
                  required
                  maxLength={125}
                  placeholder="e.g. Substation maintenance"
                />
              </label>
              <button className="primary" disabled={busy}>
                Create tender
              </button>
            </form>
          )}
          {view === "Settings" && (
            <form
              className="panel stack"
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                void task(async () => {
                  await request("/profile", "PATCH", {
                    company: f.get("company"),
                    category: f.get("category"),
                    ai: f.has("ai"),
                  });
                  await refresh();
                  go(profile.company ? "Dashboard" : "Document vault");
                });
              }}
            >
              <h2>Company profile</h2>
              <p>{data.account || "Synthetic demo workspace"}</p>
              <label>
                Company name
                <input
                  name="company"
                  required
                  maxLength={125}
                  defaultValue={profile.company}
                  disabled={locked}
                />
              </label>
              <label>
                Business category
                <select
                  name="category"
                  defaultValue={profile.category}
                  disabled={locked}
                >
                  {categories.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              <label>
                <input
                  type="checkbox"
                  name="ai"
                  defaultChecked={profile.ai}
                  disabled={locked || (!data.provider_available && !profile.ai)}
                />{" "}
                Enable AI extraction and matching
                {!data.provider_available && " (disabled for uploads)"}
              </label>
              <p>
                Workspace uploads use rule-based checks. The Live AI Demo uses a
                fixed synthetic example. Your tender and company documents are
                never sent to Gemini.
              </p>
              {!locked && (
                <button disabled={busy} className="primary">
                  Save profile
                </button>
              )}
              {!profile.company && (
                <button type="button" onClick={() => go("Dashboard")}>
                  Skip for now
                </button>
              )}
            </form>
          )}
          {view === "Document vault" && <Vault {...props} initial={target} />}
          {project && (
            <Tender
              {...props}
              key={project.id}
              project={project}
              initial={target}
              vault={() => go("Document vault")}
            />
          )}
          <small>
            Preparation support only. Verify source documents and tender
            conditions before submitting.
          </small>
        </div>
      </main>
    </div>
  );
}
function Vault(props: Props & { initial: string }) {
  const { data, task, refresh } = props;
  const [q, setQ] = useState(""),
    [cat, setCat] = useState(""),
    [id, select] = useState(props.initial),
    [page, setPage] = useState(0);
  const docs = data.documents.filter((d) => !d.project);
  const shown = docs.filter(
    (d) =>
      d.name.toLowerCase().includes(q.toLowerCase()) &&
      (!cat || d.fields.some((f) => f.category === cat)),
  );
  const d = shown.find((x) => x.id === id) || shown[page * 10];
  return (
    <>
      <Upload
        {...props}
        refresh={async () => {
          setQ("");
          setCat("");
          select("");
          setPage(0);
          await refresh();
        }}
      />
      <p>
        Reusable across your tenders. Reanalyze a tender after changing company
        evidence.
      </p>
      <div className="row">
        <input
          aria-label="Search documents"
          placeholder="Search documents"
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(0);
          }}
        />
        <select
          aria-label="Filter by type"
          value={cat}
          onChange={(e) => {
            setCat(e.target.value);
            setPage(0);
          }}
        >
          <option value="">All types</option>
          {Array.from(
            new Set(docs.flatMap((x) => x.fields.map((f) => f.category))),
          ).map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </div>
      <div className="split">
        <div className="stack">
          {!shown.length && (
            <div className="panel">No matching company documents.</div>
          )}
          {shown.slice(page * 10, page * 10 + 10).map((x) => (
            <button
              key={x.id}
              className={"pick " + (x === d ? "selected" : "")}
              aria-pressed={x === d}
              onClick={() => select(x.id)}
            >
              {x.name}
              <small>
                {x.fields.map((f) => f.category).join(", ") || "Unclassified"}
              </small>
            </button>
          ))}
          <Pager
            page={page}
            total={shown.length}
            go={(i) => {
              setPage(i);
              select("");
            }}
          />
        </div>
        {d && (
          <div key={d.id} className="panel stack">
            <h2>{d.name}</h2>
            <small>{d.engine} · Text extraction</small>
            {!d.fields.length && (
              <p>
                No facts recognized. Check the source PDF and confirm it has
                selectable text.
              </p>
            )}
            {d.fields.map((f, i) => (
              <form
                key={f.id}
                className="stack"
                onSubmit={(e) => {
                  e.preventDefault();
                  const body = Object.fromEntries(
                    new FormData(e.currentTarget),
                  );
                  void task(async () => {
                    await request(
                      "/documents/" + d.id + "/" + i,
                      "PATCH",
                      body,
                    );
                    await refresh();
                  });
                }}
              >
                <blockquote>
                  {f.quote} · p. {f.page}
                </blockquote>
                <small>
                  {f.reviewed ? "User reviewed" : "Extracted"} {f.warning}
                </small>
                <label>
                  Category
                  <input
                    name="category"
                    maxLength={60}
                    required
                    defaultValue={f.category}
                    disabled={readOnly()}
                  />
                </label>
                <label>
                  Value
                  <input
                    name="value"
                    maxLength={200}
                    defaultValue={f.value || ""}
                    disabled={readOnly()}
                  />
                </label>
                <label>
                  Expiry
                  <input
                    type="date"
                    name="expires"
                    defaultValue={f.expires || ""}
                    disabled={readOnly()}
                  />
                </label>
                {!readOnly() && <button>Save correction</button>}
              </form>
            ))}
            <Preview id={d.id} name={d.name} count={d.count} />
            {!readOnly() && (
              <button
                className="danger"
                onClick={() => {
                  if (
                    confirm(
                      "Delete this file and workspace analyses created or updated since its upload? Reanalysis will be required.",
                    )
                  )
                    void task(async () => {
                      await request("/documents/" + d.id, "DELETE");
                      setPage(0);
                      select("");
                      setCat("");
                      await refresh();
                    });
                }}
              >
                Delete document and analysis history
              </button>
            )}
          </div>
        )}
      </div>
    </>
  );
}
