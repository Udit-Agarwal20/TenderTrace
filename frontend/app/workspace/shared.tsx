import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  AlertCircle,
  UploadCloud,
  FileText,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
} from "lucide-react";
import { upload, blob, Task, readOnly } from "./api";
export function Status({ value }: { value: string }) {
  const Icon = value === "Supported" ? CheckCircle2 : AlertCircle;
  return (
    <span className={"status " + value.split(" ")[0]}>
      <Icon size={14} />
      {value}
    </span>
  );
}
export function Upload({
  project,
  task,
  refresh,
  busy,
}: {
  project?: string;
  task: Task;
  refresh: () => Promise<void>;
  busy: boolean;
}) {
  const [progress, setProgress] = useState("");
  const input = useRef<HTMLInputElement>(null);
  function send(files: FileList | null) {
    const file = files?.[0];
    if (!file || busy) return;
    if (files && files.length > 1) {
      void task(async () => {
        throw Error("Upload one PDF at a time.");
      });
      return;
    }
    void task(async () => {
      try {
        setProgress("Uploading…");
        await upload(file, project, setProgress);
        await refresh();
      } finally {
        setProgress("");
      }
    });
  }
  if (readOnly()) return null;
  return (
    <>
      <input
        type="file"
        hidden
        accept="application/pdf"
        ref={input}
        onChange={(e) => {
          send(e.target.files);
          e.target.value = "";
        }}
      />
      <button
        disabled={busy}
        className="drop"
        onClick={() => input.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          send(e.dataTransfer.files);
        }}
      >
        <UploadCloud size={19} />
        <span aria-live="polite">
          {progress ||
            "Upload " + (project ? "tender or revision" : "company document")}
        </span>
        <small>Drop text PDF · 25 MB · 100 pages</small>
      </button>
    </>
  );
}
export function Preview({
  id,
  name,
  page = 1,
  count,
}: {
  id: string;
  name: string;
  page?: number;
  count: number;
}) {
  const [url, setUrl] = useState(""),
    [num, setNum] = useState(page);
  useEffect(() => {
    let live = true,
      src = "";
    blob(id)
      .then((u) => {
        src = u;
        if (live) setUrl(u);
        else URL.revokeObjectURL(u);
      })
      .catch(() => setUrl("error"));
    return () => {
      live = false;
      if (src) URL.revokeObjectURL(src);
    };
  }, [id]);
  return (
    <div className="preview">
      <strong>
        <FileText size={16} /> {name}
      </strong>
      {url === "error" ? (
        <p>Source unavailable</p>
      ) : (
        url && (
          <>
            <div className="row">
              <button
                aria-label="Previous page"
                disabled={num === 1}
                onClick={() => setNum(num - 1)}
              >
                <ChevronLeft size={16} />
              </button>
              {num} / {count}
              <button
                aria-label="Next page"
                disabled={num === count}
                onClick={() => setNum(num + 1)}
              >
                <ChevronRight size={16} />
              </button>
              <a href={url + "#page=" + num} target="_blank" rel="noreferrer">
                Open PDF <ExternalLink size={14} />
              </a>
            </div>
            <iframe
              key={num}
              title={name}
              src={url + "#page=" + num + "&toolbar=0&view=FitH"}
            />
          </>
        )
      )}
    </div>
  );
}
export function Pager({
  page,
  total,
  go,
}: {
  page: number;
  total: number;
  go: (i: number) => void;
}) {
  return total > 10 ? (
    <div className="row">
      <button disabled={!page} onClick={() => go(page - 1)}>
        Previous
      </button>
      {page + 1} / {Math.ceil(total / 10)}
      <button disabled={(page + 1) * 10 >= total} onClick={() => go(page + 1)}>
        Next
      </button>
    </div>
  ) : null;
}
