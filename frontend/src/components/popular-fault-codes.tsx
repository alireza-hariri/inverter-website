import Link from "next/link";
import type { Lang } from "@/lib/i18n";
import { path } from "@/lib/i18n";

const POPULAR_CODES = ["F0001", "F0002", "OV", "OC", "GF", "oH"] as const;

export default function PopularFaultCodes({ lang, brand = "", variant = "light" }: {
  lang: Lang;
  brand?: string;
  variant?: "light" | "navy";
}) {
  const fa = lang === "fa";
  const navy = variant === "navy";
  return (
    <div className="flex flex-wrap items-center justify-center gap-2">
      <span className={`me-1 text-sm ${navy ? "text-white/75" : "text-slate-500"}`}>
        {fa ? "کدهای پرکاربرد:" : "Popular codes:"}
      </span>
      {POPULAR_CODES.map((code) => {
        const query = new URLSearchParams({ q: code, ...(brand ? { brand } : {}) });
        return (
          <Link key={code} href={`${path(lang, "error-codes")}?${query.toString()}`}
            aria-label={`${fa ? "جست‌وجوی کد خطا" : "Search fault code"} ${code}`}
            className={navy
              ? "rounded-lg border border-white/25 bg-white/10 px-4 py-2 text-sm font-extrabold text-white transition hover:border-[#f5cf5e] hover:bg-[#f5cf5e] hover:text-[#1a1405] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f5cf5e]"
              : "chip transition hover:border-[#caa222] hover:text-[#725600]"}>
            {code}
          </Link>
        );
      })}
    </div>
  );
}
