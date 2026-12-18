import Link from "next/link";
import type { Lang } from "@/lib/i18n";
import { path } from "@/lib/i18n";

const POPULAR_FAULTS = [
  { query: "Overcurrent", fa: "اضافه جریان لحظه‌ای", en: "Overcurrent" },
  { query: "Overvoltage", fa: "اضافه ولتاژ DC", en: "Overvoltage" },
  { query: "Undervoltage", fa: "افت ولتاژ ورودی DC", en: "Undervoltage" },
  { query: "Drive Overheat", fa: "داغ شدن هیت‌سینک", en: "Drive Overheat" },
  { query: "Motor Overload", fa: "اضافه بار موتور", en: "Motor Overload" },
  { query: "Inverter Overload", fa: "اضافه بار اینورتر", en: "Inverter Overload" },
  { query: "Ground Fault", fa: "اتصال به زمین / نشتی", en: "Ground Fault" },
  { query: "Input Phase Loss", fa: "قطع فاز ورودی برق", en: "Input Phase Loss" },
  { query: "Output Phase Loss", fa: "قطع فاز خروجی موتور", en: "Output Phase Loss" },
  { query: "External Fault", fa: "خطای خارجی", en: "External Fault" },
] as const;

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
      {POPULAR_FAULTS.map((fault) => {
        const query = new URLSearchParams({ q: fault.query, ...(brand ? { brand } : {}) });
        const label = fa ? fault.fa : fault.en;
        return (
          <Link key={fault.query} href={`${path(lang, "error-codes")}?${query.toString()}`}
            aria-label={`${fa ? "جست‌وجوی" : "Search"} ${label}`}
            className={navy
              ? "rounded-lg border border-white/25 bg-white/10 px-4 py-2 text-sm font-extrabold text-white transition hover:border-[#f5cf5e] hover:bg-[#f5cf5e] hover:text-[#1a1405] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f5cf5e]"
              : "chip transition hover:border-[#caa222] hover:text-[#725600]"}>
            {label}
          </Link>
        );
      })}
    </div>
  );
}
