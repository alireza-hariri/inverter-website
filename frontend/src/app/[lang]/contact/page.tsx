import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getHome, getSeoSettings, getServices } from "@/lib/content-api";
import { buildMeta } from "@/lib/seo";
import { isLang, path, t, type Lang } from "@/lib/i18n";
import Breadcrumbs from "@/components/breadcrumbs";
import ContactInquiryForm from "@/components/contact-inquiry-form";
import { BALE_BOT_URL } from "@/lib/contact-links";
export const dynamic = "force-dynamic";
export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang } = await params;
  if (!isLang(lang)) return {};
  const settings = await getSeoSettings(lang).catch(() => null);
  return buildMeta(lang, settings, { title: lang === "fa" ? "تماس و درخواست تعمیر" : "Contact & repair request", pathParts: ["contact"], page: settings?.pages.contact });
}
export default async function ContactPage({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const l: Lang = lang;
  const [home, services] = await Promise.all([getHome(l).catch(() => null), getServices(l).catch(() => null)]);
  return (
    <main className="container-x py-10">
      <Breadcrumbs items={[{ label: t("home", l), href: path(l) }, { label: t("contact", l) }]} />
      <h1 className="mt-4 text-3xl font-black">{t("contact", l)}</h1>
      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <ContactInquiryForm lang={l} services={(services?.results ?? []).map((s) => ({ slug: s.slug, title: s.title }))} />
        <div className="space-y-4">
          <div className="card p-6 leading-8 text-sm">
            {home?.site.phone ? <div><b>{t("phone", l)}:</b> <a dir="ltr" href={"tel:" + home.site.phone.replace(/\s/g, "")}>{home.site.phone}</a></div> : null}
            {home?.site.mobile ? <div className="mt-2"><b>{t("mobile", l)}:</b> <a dir="ltr" href={"tel:" + home.site.mobile.replace(/\s/g, "")}>{home.site.mobile}</a></div> : null}
            {home?.site.email ? <div className="mt-2"><b>{l === "fa" ? "ایمیل" : "Email"}:</b> <a dir="ltr" href={`mailto:${home.site.email}`}>{home.site.email}</a></div> : null}
            {home?.site.address ? <div className="mt-2"><b>{t("address", l)}:</b> {home.site.address}</div> : null}
            {!home?.site.phone && !home?.site.mobile && !home?.site.email && !home?.site.address ? <p className="text-slate-500">{l === "fa" ? "برای ثبت درخواست، فرم روبه‌رو را تکمیل کنید یا از بله پیام بدهید." : "Submit the form or message us on Bale."}</p> : null}
            <a className="btn-dark mt-4 inline-flex items-center gap-2" href={BALE_BOT_URL} target="_blank" rel="noopener noreferrer">
              <span aria-hidden="true">✉</span>{l === "fa" ? "پیام در بله" : "Message us on Bale"}
            </a>
          </div>
          <div className="card p-6 text-sm text-slate-500 leading-7">{l === "fa" ? "ساعت پاسخگویی: شنبه تا پنجشنبه 8 الی 18." : `Working hours: ${home?.site.opening_hours_text || "Sat–Thu, 8:00–18:00"}.`}</div>
        </div>
      </div>
    </main>
  );
}
