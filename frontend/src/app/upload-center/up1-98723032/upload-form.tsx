"use client";

import { useEffect, useRef, useState } from "react";

/**
 * The secret lives only in the URL fragment (`#…`), which the browser keeps
 * locally: the page renders a plain 404-looking note unless it matches, and
 * sends it as a header with each upload so the backend can verify it too.
 */
const SECRET = "5fa163c9899bc4032802e8c7";

const API = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

export default function UploadCenterForm() {
  const [unlocked, setUnlocked] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const check = () => setUnlocked(decodeURIComponent(window.location.hash.replace(/^#/, "")) === SECRET);
    check();
    window.addEventListener("hashchange", check);
    return () => window.removeEventListener("hashchange", check);
  }, []);

  if (unlocked === null) return null;
  if (!unlocked) {
    return <main className="container-x py-20 text-center text-sm text-neutral-500">404 — Not found</main>;
  }

  async function submit(files: FileList | null) {
    if (!files || !files.length) return;
    setBusy(true);
    setMessage(null);
    const body = new FormData();
    for (const file of Array.from(files)) body.append("files", file);
    try {
      const res = await fetch(`${API}/api/upload-center/`, {
        method: "POST",
        headers: { "X-Upload-Token": SECRET },
        body,
      });
      const data = (await res.json().catch(() => null)) as { saved?: string[]; error?: string } | null;
      if (!res.ok || !data?.saved) throw new Error(data?.error ?? `Upload failed (${res.status})`);
      setMessage(`Uploaded: ${data.saved.join(", ")}`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Upload failed");
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  return (
    <main className="container-x py-20">
      <div className="mx-auto max-w-md space-y-4 text-sm">
        <h1 className="text-xl font-bold">File transfer</h1>
        <input
          ref={inputRef}
          type="file"
          multiple
          disabled={busy}
          onChange={(event) => submit(event.target.files)}
          className="block w-full text-sm"
        />
        {busy && <p>Sending…</p>}
        {message && <p className="break-all text-neutral-600">{message}</p>}
      </div>
    </main>
  );
}
