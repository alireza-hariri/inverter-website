import { NextResponse } from "next/server";

const API_URL =
  process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8010";

export const dynamic = "force-dynamic";

export async function GET() {
  let backend: string | null = null;
  try {
    const res = await fetch(`${API_URL}/api/version/`, {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (res.ok) backend = (await res.json()).backend ?? null;
  } catch {
    // backend unreachable; report null so the page can show it
  }

  return NextResponse.json({
    frontend: process.env.GIT_SHA ?? null,
    backend,
  });
}
