import { createClient } from "@supabase/supabase-js";
const url = process.env.NEXT_PUBLIC_SUPABASE_URL,
  key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
export const supa = url && key ? createClient(url, key) : null;
const localOrigin = (hostname: string) =>
  ["localhost", "127.0.0.1", "[::1]"].includes(hostname);
export function isLocal() {
  return localOrigin(location.hostname);
}
export function configured() {
  if (!supa) return isLocal() && !url && !key;
  const api = process.env.NEXT_PUBLIC_API;
  return (
    !!api &&
    (isLocal() ||
      (api.startsWith("https://") && !localOrigin(new URL(api).hostname)))
  );
}
function base() {
  if (!configured()) throw Error("Workspace service is not configured.");
  return (process.env.NEXT_PUBLIC_API || "http://localhost:8000").replace(
    /\/$/,
    "",
  );
}
export type Project = { id: string; name: string; archived: boolean };
export type Fact = {
  id: string;
  title: string;
  doc: string;
  page: number;
  name: string;
  category: string;
  quote: string;
  value: string | null;
  expires: string | null;
  warning: string | null;
  period: string | null;
  reviewed: boolean;
};
export type Finding = Fact & {
  mandatory: boolean | null;
  condition: string | null;
  evidence: string;
  status: string;
  reason: string;
  action: string;
  advice: string | null;
  sources: Fact[];
  review?: string;
};
export type Run = {
  id: string;
  project: string;
  document: string;
  created: string;
  phase: string;
  engine: string;
  results: Finding[] | null;
  changes:
    { kind: string; before: Finding | null; after: Finding | null }[] | null;
};
export type Paper = {
  id: string;
  name: string;
  project: string | null;
  count: number;
  engine: string;
  created: string;
  fields: Fact[];
};
export type Data = {
  account?: string;
  provider_available?: boolean;
  profile: { company: string; category: string; ai: boolean };
  documents: Paper[];
  projects: Project[];
  runs: Run[];
};
export type Task = (job: () => Promise<void>) => Promise<void>;
export const readOnly = () => sessionStorage.getItem("tt") === "snapshot";
async function token() {
  const local = sessionStorage.getItem("tt");
  if (local) return local;
  return (await supa?.auth.getSession())?.data.session?.access_token || "";
}
export async function request(path: string, method = "GET", body?: unknown) {
  const t = await token();
  if (readOnly() && method !== "GET" && path !== "/local")
    throw Error("Read-only sample");
  const r = await fetch(
    readOnly() && path === "/state" ? "/sample/state.json" : base() + path,
    {
      method,
      headers: {
        ...(t ? { Authorization: "Bearer " + t } : {}),
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(90000),
    },
  );
  if (r.status === 401 && path !== "/local")
    window.dispatchEvent(new Event("sessionexpired"));
  if (!r.ok) {
    const v = await r.json().catch(() => ({}));
    throw Error(
      typeof v.detail === "string"
        ? v.detail
        : "Check the submitted values and retry.",
    );
  }
  return r.json();
}
export async function blob(id: string, csv = false) {
  const ext = csv ? "csv" : "pdf";
  if (readOnly()) return "/sample/" + id + "." + ext;
  const res = await fetch(
    base() + (csv ? "/runs/" + id + "/report" : "/documents/" + id),
    {
      headers: { Authorization: "Bearer " + (await token()) },
      signal: AbortSignal.timeout(30000),
    },
  );
  if (!res.ok) throw Error("Source unavailable");
  return URL.createObjectURL(await res.blob());
}
export async function upload(
  file: File,
  project: string | undefined,
  show: (s: string) => void,
) {
  if (file.type !== "application/pdf" || file.size > 25 * 1024 * 1024)
    throw Error("Select a PDF up to 25 MB.");
  const t = await token();
  return new Promise<void>((resolve, reject) => {
    const x = new XMLHttpRequest();
    x.open(
      "POST",
      base() + "/documents" + (project ? "?project=" + project : ""),
    );
    x.setRequestHeader("Authorization", "Bearer " + t);
    x.timeout = 180000;
    x.upload.onprogress = (e) =>
      show(
        e.loaded === e.total
          ? "Reading PDF…"
          : Math.round((e.loaded / e.total) * 100) + "%",
      );
    x.onload = () =>
      x.status === 201
        ? resolve()
        : reject(Error(x.response?.detail || "Upload failed. Please retry."));
    x.ontimeout = x.onerror = () =>
      reject(
        Error(
          "Connection interrupted. Refresh and check the vault before retrying.",
        ),
      );
    x.responseType = "json";
    const data = new FormData();
    data.append("pdf", file);
    x.send(data);
  });
}

export function due(value?: string | null) {
  if (!value) return "Check submission date";
  const date = new Date(value + "T00:00:00Z");
  return Number.isFinite(+date)
    ? "Due " +
        date.toLocaleDateString("en-GB", {
          day: "numeric",
          month: "short",
          year: "numeric",
          timeZone: "UTC",
        })
    : "Confirm " + value;
}
