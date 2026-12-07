import Link from "next/link";
import type { Lang } from "@/lib/i18n";
import { path, t } from "@/lib/i18n";
import type { TocEntry } from "@/types/content";
import { TableOfContents } from "./rich-body";

/** The sticky column beside a long page: contents, then the call to action. */
export default function DetailSidebar({ lang, toc, phone, mobile, faultCodeGuide = false, children }: {
  lang: Lang; toc: TocEntry[]; phone?: string; mobile?: string; faultCodeGuide?: boolean; children?: React.ReactNode;
}) {
  const fa = lang === "fa";
  return (
    <aside className="space-y-5 lg:sticky lg:top-24 lg:self-start">
      <TableOfContents toc={toc} title={fa ? "فهرست مطالب" : "On this page"} />
      <div className="card overflow-hidden">
        <div className="bg-[#0b1530] p-5 text-white">
          <div className="text-lg font-extrabold">{faultCodeGuide ? (fa ? "دستگاه شما همین کد را نشان می‌دهد؟" : "Seeing this fault code?") : t("contactCta", lang)}</div>
          <p className="mt-1 text-sm text-white/70">{faultCodeGuide
            ? (fa ? "مدل دستگاه و کد خطا را بفرستید؛ پیش از شروع تعمیر، نتیجهٔ بررسی و هزینه را اعلام می‌کنیم." : "Send the exact model and code. We will share the diagnosis and estimate before repair starts.")
            : (fa ? "عیب‌یابی و اعلام هزینه پیش از شروع تعمیر." : "Diagnostics and a quote before any repair starts.")}</p>
        </div>
        <div className="space-y-2 p-5">
          {phone ? <a href={`tel:${phone.replace(/\s/g, "")}`} className="btn-dark block text-center" dir="ltr">☎ {phone}</a> : null}
          {mobile ? <a href={`tel:${mobile.replace(/\s/g, "")}`} className="btn-dark block text-center" dir="ltr">📱 {mobile}</a> : null}
          <Link href={path(lang, "contact")} className="btn-gold block text-center">{t("requestService", lang)}</Link>
          {faultCodeGuide ? <Link href={path(lang, "error-codes")} className="link-arrow block text-center text-sm">{fa ? "همهٔ راهنماهای کد خطا" : "Browse all fault-code guides"}</Link> : null}
        </div>
      </div>
      {children}
    </aside>
  );
}
