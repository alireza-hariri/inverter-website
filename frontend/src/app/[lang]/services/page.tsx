import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Link from "next/link";
import { getSeoSettings, getServices } from "@/lib/content-api";
import { buildMeta } from "@/lib/seo";
import { isLang, path, t, type Lang } from "@/lib/i18n";
import Breadcrumbs from "@/components/breadcrumbs";
import { ServiceCard } from "@/components/cards";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang } = await params;
  if (!isLang(lang)) return {};
  const settings = await getSeoSettings(lang).catch(() => null);
  return buildMeta(lang, settings, { title: lang === "fa" ? "خدمات تعمیر اینورتر و درایو" : "Inverter & drive repair services", pathParts: ["services"], page: settings?.pages.services });
}

export default async function ServicesPage({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const l: Lang = lang;
  const [page, settings] = await Promise.all([getServices(l), getSeoSettings(l).catch(() => null)]);
  const services = page.results.filter((service) => service.category !== "welding");
  const intro = settings?.pages.services?.intro;
  return (
    <main className="container-x py-10">
      <Breadcrumbs items={[{ label: t("home", l), href: path(l) }, { label: t("services", l) }]} />
      <h1 className="mt-4 text-3xl font-black">{t("services", l)}</h1>
      <p className="mt-2 max-w-3xl leading-8 text-slate-500">{intro || (l === "fa" ? "خدمات اینورتر آسانسور، درایوهای صنعتی و نیروگاه‌های خورشیدی و سانورتر." : "Elevator inverters, industrial drives, solar plants and inverters.")}</p>
      {services.length === 0 ? (
        <div className="card mt-6 p-10 text-center"><p className="font-bold">{t("noResults", l)}</p><Link className="btn-gold mt-4 inline-block" href={path(l, "contact")}>{t("contact", l)}</Link></div>
      ) : (
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{services.map((s) => (<ServiceCard key={s.slug} lang={l} s={s} />))}</div>
      )}
      <section className="card mt-10 p-6 sm:p-8" aria-labelledby="services-overview">
        <h2 id="services-overview" className="text-2xl font-black">
          {l === "fa" ? "خدمات الکتروگلد شامل چه مواردی است؟" : "What do ElectroGold services include?"}
        </h2>
        <div className="mt-5 grid gap-5 leading-8 text-slate-600 md:grid-cols-3">
          <div>
            <h3 className="font-extrabold text-slate-900">{l === "fa" ? "اینورتر آسانسور" : "Elevator inverters"}</h3>
            <p className="mt-1">{l === "fa" ? "بررسی خطاهای درایو، برد قدرت و کنترل و نشانه‌های مرتبط با انکودر و ترمز، متناسب با مدل دستگاه." : "Checking drive faults, power and control boards, and symptoms related to the encoder and brake, according to the device model."}</p>
          </div>
          <div>
            <h3 className="font-extrabold text-slate-900">{l === "fa" ? "درایو صنعتی" : "Industrial drives"}</h3>
            <p className="mt-1">{l === "fa" ? "عیب‌یابی درایوهای صنعتی با بررسی بخش قدرت، کنترل و خطاهای حفاظتی و ارتباطی، با توجه به شرایط کار دستگاه." : "Diagnosing industrial drives by checking power and control sections, protection faults and communication issues in their operating context."}</p>
          </div>
          <div>
            <h3 className="font-extrabold text-slate-900">{l === "fa" ? "اینورتر خورشیدی و سانورتر" : "Solar inverters"}</h3>
            <p className="mt-1">{l === "fa" ? "بررسی خطاهای اینورتر خورشیدی و بخش‌هایی مانند ورودی پنل، خروجی و ارتباطات، متناسب با نوع سامانه." : "Checking solar inverter faults and components such as panel inputs, outputs and communications, according to the system type."}</p>
          </div>
        </div>
        <div className="mt-6 border-t border-slate-200 pt-5 leading-8 text-slate-600">
          <p>{l === "fa" ? "برای شروع، مدل دستگاه و کد خطا یا نشانه‌های خرابی را برای ما بفرستید. پس از بررسی، هزینه و زمان تقریبی پیش از شروع تعمیر اعلام می‌شود و کار با تأیید شما ادامه پیدا می‌کند." : "To get started, send us the device model and its fault code or symptoms. After inspection, we provide an estimated cost and timeframe before proceeding with your approval."}</p>
          <Link className="btn-gold mt-4 inline-block" href={path(l, "contact")}>{t("requestService", l)}</Link>
        </div>
      </section>
    </main>
  );
}
