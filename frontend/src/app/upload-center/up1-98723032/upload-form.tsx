"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/**
 * The secret lives only in the URL fragment (`#…`), which the browser keeps
 * locally and which is never baked into this bundle. Nothing is rendered until
 * a probe request with the fragment succeeds on the server, so a wrong or
 * missing secret gets the plain 404-looking note.
 */
const API = "/api/upload-center";

type Entry = { name: string; size: number; modified: number };

function humanSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes;
  let unit = "B";
  for (const next of units) {
    if (value < 1024) break;
    value /= 1024;
    unit = next;
  }
  return `${value.toFixed(value >= 100 || unit === "KB" ? 0 : 1)} ${unit}`;
}

export default function UploadCenterForm() {
  const [unlocked, setUnlocked] = useState<boolean | null>(null);
  const [files, setFiles] = useState<Entry[]>([]);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const token = useCallback(() => decodeURIComponent(window.location.hash.replace(/^#/, "")), []);
  const headers = useCallback((): HeadersInit => ({ "X-Upload-Token": token() }), [token]);

  const load = useCallback(async () => {
    try {
      const res = await fetch(API, { headers: headers(), cache: "no-store" });
      if (!res.ok) throw new Error(`Loading failed (${res.status})`);
      const data = (await res.json()) as { files?: Entry[] };
      setFiles(data.files ?? []);
      setMessage(null);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Loading failed");
    }
  }, [headers]);

  useEffect(() => {
    let cancelled = false;
    async function probe() {
      const fragment = decodeURIComponent(window.location.hash.replace(/^#/, ""));
      if (!fragment) {
        if (!cancelled) setUnlocked(false);
        return;
      }
      try {
        const res = await fetch(API, { headers: { "X-Upload-Token": fragment }, cache: "no-store" });
        if (!cancelled) setUnlocked(res.ok);
      } catch {
        if (!cancelled) setUnlocked(false);
      }
    }
    void probe();
    window.addEventListener("hashchange", probe);
    return () => {
      cancelled = true;
      window.removeEventListener("hashchange", probe);
    };
  }, []);

  useEffect(() => {
    if (!unlocked) return;
    let cancelled = false;
    const controller = new AbortController();
    async function refreshFiles() {
      try {
        const res = await fetch(API, { headers: headers(), cache: "no-store", signal: controller.signal });
        if (!res.ok) throw new Error(`Loading failed (${res.status})`);
        const data = (await res.json()) as { files?: Entry[] };
        if (cancelled) return;
        setFiles(data.files ?? []);
        setMessage(null);
      } catch (error) {
        if (cancelled) return;
        setMessage(error instanceof Error ? error.message : "Loading failed");
      }
    }
    void refreshFiles();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [unlocked, headers]);

  const upload = useCallback(
    (list: FileList | File[]) => {
      const picked = Array.from(list);
      if (!picked.length) return;
      setBusy(true);
      setProgress(0);
      setMessage(null);
      const body = new FormData();
      for (const file of picked) body.append("files", file);
      const xhr = new XMLHttpRequest();
      xhr.open("POST", API);
      xhr.setRequestHeader("X-Upload-Token", token());
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) setProgress(Math.round((event.loaded / event.total) * 100));
      };
      xhr.onload = () => {
        setBusy(false);
        setProgress(null);
        if (xhr.status === 200) {
          setMessage(`Uploaded ${picked.length} file${picked.length > 1 ? "s" : ""}.`);
          if (inputRef.current) inputRef.current.value = "";
          void load();
        } else {
          let detail = `Upload failed (${xhr.status})`;
          try {
            detail = (JSON.parse(xhr.responseText) as { error?: string }).error ?? detail;
          } catch {
            /* keep the status message */
          }
          setMessage(detail);
        }
      };
      xhr.onerror = () => {
        setBusy(false);
        setProgress(null);
        setMessage("Upload failed: network error");
      };
      xhr.send(body);
    },
    [token, load],
  );

  const download = useCallback(
    async (name: string) => {
      try {
        const res = await fetch(`${API}/${encodeURIComponent(name)}`, { headers: headers(), cache: "no-store" });
        if (!res.ok) throw new Error(`Download failed (${res.status})`);
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = name.replace(/^\d{8}-\d{6}-\d+-/, "");
        anchor.click();
        URL.revokeObjectURL(url);
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "Download failed");
      }
    },
    [headers],
  );

  const remove = useCallback(
    async (name: string) => {
      try {
        const res = await fetch(`${API}/${encodeURIComponent(name)}`, { method: "DELETE", headers: headers() });
        if (!res.ok) throw new Error(`Delete failed (${res.status})`);
        void load();
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "Delete failed");
      }
    },
    [headers, load],
  );

  if (unlocked === null) return null;
  if (!unlocked) {
    return <main className="container-x py-20 text-center text-sm text-neutral-500">404 — Not found</main>;
  }

  return (
    <main className="container-x py-20">
      <div className="mx-auto max-w-xl space-y-6 text-sm">
        <h1 className="text-xl font-bold">File transfer</h1>

        <div
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            if (!busy && event.dataTransfer.files.length) upload(event.dataTransfer.files);
          }}
          className={`rounded-lg border-2 border-dashed p-8 text-center ${dragging ? "border-blue-500 bg-blue-50" : "border-neutral-300"}`}
        >
          <p className="text-neutral-600">Drop files here, or</p>
          <input
            ref={inputRef}
            type="file"
            multiple
            disabled={busy}
            onChange={(event) => {
              if (event.target.files) upload(event.target.files);
            }}
            className="mx-auto mt-3 block text-sm"
          />
          {progress !== null && <p className="mt-3 text-neutral-600">Sending… {progress}%</p>}
        </div>

        {message && <p className="break-all text-neutral-600">{message}</p>}

        <section>
          <div className="mb-2 flex items-center justify-between">
            <h2 className="font-semibold">Stored files ({files.length})</h2>
            <button type="button" onClick={() => void load()} className="text-neutral-500 underline">
              Refresh
            </button>
          </div>
          {files.length === 0 ? (
            <p className="text-neutral-500">Nothing stored yet.</p>
          ) : (
            <ul className="divide-y divide-neutral-200 rounded-lg border border-neutral-200">
              {files.map((file) => (
                <li key={file.name} className="flex items-center gap-3 px-3 py-2">
                  <span className="min-w-0 flex-1 truncate" title={file.name}>
                    {file.name.replace(/^\d{8}-\d{6}-\d+-/, "")}
                  </span>
                  <span className="shrink-0 text-neutral-500">{humanSize(file.size)}</span>
                  <span className="hidden shrink-0 text-neutral-400 sm:inline">
                    {new Date(file.modified * 1000).toLocaleString()}
                  </span>
                  <button type="button" onClick={() => void download(file.name)} className="shrink-0 underline">
                    Download
                  </button>
                  <button
                    type="button"
                    onClick={() => void remove(file.name)}
                    className="shrink-0 text-red-600 underline"
                  >
                    Delete
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </main>
  );
}
