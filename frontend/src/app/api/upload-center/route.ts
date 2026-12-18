/**
 * Server-side proxy for the hidden upload center.
 *
 * The secret never reaches the browser bundle: the page sends whatever the URL
 * fragment contains in `X-Upload-Token`, this handler compares it against
 * UPLOAD_CENTER_SECRET (server-side env, like the 404-report token), and only
 * then forwards to the Django backend, which re-checks the same value. A
 * request without the right fragment is answered with a plain 404.
 *
 * Upload bodies are streamed straight through (`duplex: "half"`), so files of
 * any size pass through without being buffered in the Node process.
 */
const SECRET = process.env.UPLOAD_CENTER_SECRET ?? "";
const BACKEND = (process.env.BACKEND_INTERNAL_URL ?? "http://127.0.0.1:8010").replace(/\/+$/, "");

function authorised(request: Request): boolean {
  if (!SECRET) return false;
  const sent = request.headers.get("x-upload-token") ?? "";
  return sent.length === SECRET.length && sent === SECRET;
}

async function forward(request: Request, method: string, body?: BodyInit): Promise<Response> {
  const headers = new Headers();
  headers.set("x-upload-token", SECRET);
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  // Django's multipart parser needs the exact body length; a streamed body
  // would otherwise arrive as chunked encoding and parse as empty.
  const contentLength = request.headers.get("content-length");
  if (contentLength) headers.set("content-length", contentLength);
  const payload = request.body ? (request.body as unknown as BodyInit) : undefined;
  return fetch(`${BACKEND}/api/upload-center/`, {
    method,
    headers,
    body: payload,
    // @ts-expect-error -- Node/undici streaming option, not in the lib types
    duplex: payload ? "half" : undefined,
    cache: "no-store",
  });
}

export async function GET(request: Request) {
  if (!authorised(request)) return new Response("Not found", { status: 404 });
  const response = await forward(request, "GET");
  return new Response(await response.text(), { status: response.status, headers: { "Content-Type": "application/json" } });
}

export async function POST(request: Request) {
  if (!authorised(request)) return new Response("Not found", { status: 404 });
  const response = await forward(request, "POST", (request.body ?? undefined) as BodyInit | undefined);
  return new Response(await response.text(), { status: response.status, headers: { "Content-Type": "application/json" } });
}
