/**
 * Per-file operations for the hidden upload center, proxied to the backend.
 * See ../route.ts for why the secret is checked here rather than in the bundle.
 */
const SECRET = process.env.UPLOAD_CENTER_SECRET ?? "";
const BACKEND = (process.env.BACKEND_INTERNAL_URL ?? "http://127.0.0.1:8010").replace(/\/+$/, "");

function authorised(request: Request): boolean {
  if (!SECRET) return false;
  const sent = request.headers.get("x-upload-token") ?? "";
  return sent.length === SECRET.length && sent === SECRET;
}

/** Only plain names survive; anything with a slash or traversal is a 404. */
function safeName(raw: string): string | null {
  if (!raw || raw.includes("/") || raw.includes("\\") || raw === "." || raw === "..") return null;
  return decodeURIComponent(raw);
}

export async function GET(request: Request, context: { params: Promise<{ name: string }> }) {
  if (!authorised(request)) return new Response("Not found", { status: 404 });
  const { name: raw } = await context.params;
  const name = safeName(raw);
  if (!name) return new Response("Not found", { status: 404 });
  const backend = await fetch(`${BACKEND}/api/upload-center/${encodeURIComponent(name)}`, {
    headers: { "x-upload-token": SECRET },
    cache: "no-store",
  });
  if (!backend.ok || !backend.body) {
    return new Response(await backend.text().catch(() => "Not found"), { status: backend.status || 404 });
  }
  return new Response(backend.body, {
    headers: {
      "Content-Type": backend.headers.get("content-type") ?? "application/octet-stream",
      "Content-Disposition": backend.headers.get("content-disposition") ?? `attachment; filename="${name}"`,
      "Content-Length": backend.headers.get("content-length") ?? "",
    },
  });
}

export async function DELETE(request: Request, context: { params: Promise<{ name: string }> }) {
  if (!authorised(request)) return new Response("Not found", { status: 404 });
  const { name: raw } = await context.params;
  const name = safeName(raw);
  if (!name) return new Response("Not found", { status: 404 });
  const backend = await fetch(`${BACKEND}/api/upload-center/${encodeURIComponent(name)}`, {
    method: "DELETE",
    headers: { "x-upload-token": SECRET },
    cache: "no-store",
  });
  return new Response(await backend.text(), { status: backend.status, headers: { "Content-Type": "application/json" } });
}
