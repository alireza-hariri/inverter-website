import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getHome, getSeoSettings } from "@/lib/content-api";
import { buildMeta } from "@/lib/seo";
import { categoryLabel, isLang, path, t, type Lang } from "@/lib/i18n";
import { BALE_BOT_URL } from "@/lib/contact-links";
import Hero from "@/components/hero";
import { ArticleCard, BrandTile, ServiceCard, SectionHeading } from "@/components/cards";
import FaultCodeSearch from "@/components/fault-code-search";
import FaultCodeExplanations from "@/components/fault-code-explanations";
import FaqList from "@/components/faq-list";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang } = await params;
  if (!isLang(lang)) return {};
  const settings = await getSeoSettings(lang).catch(() => null);
  return buildMeta(lang, settings, {
    title: settings?.site.tagline ?? "",
    description: settings?.site.meta_description,
    page: settings?.pages.home,
    image: settings?.site.og_image,
  });
}

const CATEGORIES = {
  elevator: { icon: "⇅", fa: "زیمنس، دلتا، یاسکاوا، ال‌اس، فوجی و برندهای دیگر", en: "Siemens, Delta, Yaskawa, LS, Fuji and more" },
  industrial: { icon: "⚙", fa: "دلتا، یاسکاوا، زیمنس، اشنایدر، اینوونس", en: "Delta, Yaskawa, Siemens, Schneider, Inovance" },
  solar: { icon: "☀", fa: "گراوات، سولارکس، ولترونیک، SMA و برندهای دیگر", en: "Growatt, SolarX, Voltronic, SMA and more" },
} as const;

const STEPS = {
  fa: [
    ["ثبت درخواست", "فرم را پر کنید یا تماس بگیرید؛ مدل دستگاه و علائم خرابی را بگویید."],
    ["عیب‌یابی تخصصی", "بررسی برد قدرت و کنترل و اعلام هزینه و زمان پیش از شروع کار."],
    ["تعمیر و تست زیر بار", "تعویض قطعات معیوب و تست کامل دستگاه در شرایط کاری واقعی."],
    ["تحویل با گارانتی", "تحویل دستگاه همراه با گزارش تعمیر و گارانتی خدمات."],
  ],
  en: [
    ["Send a request", "Fill in the form or call us with the model and the symptoms."],
    ["Expert diagnostics", "Power and control boards are checked; you get cost and time first."],
    ["Repair & load test", "Faulty parts are replaced and the unit is tested under real load."],
    ["Delivery with warranty", "The unit comes back with a repair report and service warranty."],
  ],
};

/**
 * Services sit on a 6-column grid so a short last row never leaves a gap:
 * the cards that would be left over widen to halves.
 */
function serviceSpan(i: number, n: number) {
  const halves = (n % 3 === 2 && i < 2) || (n % 3 === 1 && i >= n - 4);
  return halves ? "lg:col-span-3" : "lg:col-span-2";
}

export default async function HomePage({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const l: Lang = lang;
  const fa = l === "fa";
  const home = await getHome(l);
  const site = home.site;
  return (
    <main>
      <Hero
        lang={l}
        title={site.hero_title || site.site_title}
        subtitle={site.hero_subtitle || site.tagline}
        phone={site.phone}
        mobile={site.mobile}
      />

      <section className="container-x relative z-10 -mt-14 md:-mt-16" aria-label={fa ? "دسته‌بندی‌ها" : "Categories"}>
        <div className="cat-strip">
          {(Object.keys(CATEGORIES) as (keyof typeof CATEGORIES)[]).map((c) => (
            <Link key={c} href={path(l, "brands") + `?category=${c}`} className="cat-card group">
              <span className="cat-card__icon" aria-hidden="true">{CATEGORIES[c].icon}</span>
              <div className="min-w-0 flex-1">
                <div className="font-extrabold group-hover:text-[#8a6a00]">{fa ? (c === "industrial" ? "درایو " : "اینورتر ") : ""}{categoryLabel(c, l)}{fa ? "" : " inverters"}</div>
                <div className="mt-1 truncate text-sm text-slate-500">{CATEGORIES[c][l]}</div>
                <div className="mt-2 text-sm font-bold text-[#705600]">{fa ? "مشاهده برندهای این دسته" : "View brands in this category"}</div>
              </div>
              <span className="link-arrow text-sm" aria-hidden="true" />
            </Link>
          ))}
        </div>
      </section>

      <section className="container-x mt-10 md:mt-14" aria-labelledby="fault-code-search-title">
        <div className="relative overflow-hidden rounded-3xl bg-[#0b1530] px-5 py-8 text-white shadow-xl md:px-10 md:py-10">
          <div aria-hidden="true" className="pointer-events-none absolute -end-16 -top-24 h-64 w-64 rounded-full bg-blue-400/10 blur-3xl" />
          <div className="relative mx-auto max-w-4xl text-center">
            <span className="eyebrow">{fa ? "جست‌وجوی سریع" : "Quick search"}</span>
            <h2 id="fault-code-search-title" className="mt-2 text-2xl font-black md:text-3xl">
              {fa ? "کد خطای دستگاه را پیدا کنید" : "Find your device fault code"}
            </h2>
            <p className="mx-auto mt-2 max-w-2xl text-sm leading-7 text-white/70 md:text-base">
              {fa ? "کد خطا را وارد کنید یا برند دستگاه را انتخاب کنید تا راهنمای عیب‌یابی را ببینید." : "Enter a fault code or choose a brand to find the troubleshooting guide."}
            </p>
            <div className="mx-auto mt-5 w-full max-w-3xl">
              <FaultCodeSearch lang={l} brands={home.brands} variant="navy" showQueryField={false} />
            </div>
            <FaultCodeExplanations lang={l} />
          </div>
        </div>
      </section>

      <div className="container-x space-y-20 pt-20 md:space-y-28">
        <section>
          <SectionHeading
            eyebrow={fa ? "خدمات" : "Services"}
            title={fa ? "خدمات تعمیر اینورتر، درایو و سانورتر" : t("ourServices", l)}
            sub={fa ? "اینورتر آسانسور، درایو صنعتی و نیروگاه خورشیدی؛ با عیب‌یابی و تست تخصصی." : "Elevator inverters, industrial drives and solar plants—with specialist diagnostics and testing."}
            link={{ href: path(l, "services"), label: fa ? "همه خدمات" : "All services" }}
          />
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-6">
            {home.services.map((s, i) => (
              <ServiceCard key={s.slug} lang={l} s={s} className={serviceSpan(i, home.services.length)} />
            ))}
          </div>
        </section>

        <section className="process">
          <SectionHeading eyebrow={fa ? "چطور کار می‌کنیم" : "How it works"} title={t("process", l)} />
          <ol className="grid gap-5 md:grid-cols-4">
            {STEPS[l].map(([h, d], i) => (
              <li key={h} className="process__step">
                <span className="process__num">{fa ? "۱۲۳۴"[i] : i + 1}</span>
                <h3 className="mt-4 font-extrabold text-white">{h}</h3>
                <p className="mt-2 text-sm leading-7 text-white/70">{d}</p>
              </li>
            ))}
          </ol>
        </section>

        <section>
          <SectionHeading
            eyebrow={fa ? "برندها" : "Brands"}
            title={t("supportedBrands", l)}
            link={{ href: path(l, "brands"), label: fa ? "همه برندها" : "All brands" }}
          />
          <div className="brand-wall">
            {home.brands.map((b) => (<BrandTile key={b.slug} lang={l} b={b} />))}
          </div>
        </section>

        {home.faqs.length ? (
          <div className="space-y-6">
            <section className="grid items-start gap-10 md:grid-cols-[1fr_1.4fr]">
              <div className="md:sticky md:top-24">
                <div className="eyebrow">{fa ? "سوالات متداول" : "FAQ"}</div>
                <h2 className="text-2xl md:text-3xl font-black leading-tight">{fa ? "پاسخ سوالات رایج درباره تعمیر اینورتر" : "Common questions about inverter repair"}</h2>
                <p className="mt-3 leading-8 text-slate-500">{fa ? "پاسخ سوالتان را پیدا نکردید؟ با ما تماس بگیرید." : "Didn't find your answer? Get in touch."}</p>
                <Link href={path(l, "contact")} className="btn-gold mt-5 inline-block">{t("contact", l)}</Link>
              </div>
              <FaqList faqs={home.faqs} className="" />
            </section>
            <section className="card flex flex-col gap-4 p-5 shadow-sm sm:flex-row sm:items-center sm:justify-between sm:p-6" aria-label={fa ? "تماس با کارشناس فنی" : "Contact a technical specialist"}>
              <div className="flex min-w-0 items-center gap-4">
                <div aria-hidden="true" className="grid size-16 shrink-0 place-items-center rounded-xl border border-[#f3d97b] bg-[#fff7e0] text-2xl font-black text-[#8a6a00]">
                  {fa ? "و" : "V"}
                </div>
                <div className="min-w-0">
                  <p className="text-xs font-bold text-[#8a6a00]">{fa ? "کارشناس فنی" : "Technical specialist"}</p>
                  <h3 className="mt-1 text-lg font-black text-slate-900">{fa ? "خانم مهندس وفایی" : "Ms. Vafaei"}</h3>
                  <p className="mt-1 text-sm leading-7 text-slate-600">
                    {fa ? "برای هماهنگی و دریافت راهنمایی فنی با کارشناس ما تماس بگیرید." : "Call our specialist for technical guidance and service coordination."}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2 sm:shrink-0">
                <a href="tel:09998703705" className="btn-gold inline-flex items-center justify-center gap-2 text-sm">
                  <span aria-hidden="true">☎</span>
                  <span dir="ltr">09998703705</span>
                </a>
                <a
                  href={BALE_BOT_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-dark inline-flex items-center justify-center gap-2 text-sm"
                >
                  <span aria-hidden="true">✉</span>
                  {fa ? "پیام در بله" : "Message on Bale"}
                </a>
              </div>
            </section>
          </div>
        ) : null}

        {home.articles.length ? (
          <section>
            <SectionHeading
              eyebrow={fa ? "مجله" : "Blog"}
              title={t("featuredArticles", l)}
              link={{ href: path(l, "articles"), label: fa ? "همه مقالات" : "All articles" }}
            />
            <div className="grid gap-5 md:grid-cols-3">
              {home.articles.slice(0, 3).map((a) => (<ArticleCard key={a.slug} lang={l} a={a} />))}
            </div>
          </section>
        ) : null}

        <section className="cta-band">
          <div>
            <h2 className="text-2xl md:text-3xl font-black">{t("contactCta", l)}</h2>
            <p className="mt-2 text-[#3d2f00]/80">{site.opening_hours_text}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            {site.phone ? <a href={`tel:${site.phone.replace(/\s/g, "")}`} className="btn-dark btn-lg" dir="ltr">☎ {site.phone}</a> : null}
            {site.mobile ? <a href={`tel:${site.mobile.replace(/\s/g, "")}`} className="btn-dark btn-lg" dir="ltr">📱 {site.mobile}</a> : null}
            <Link href={path(l, "contact")} className="btn-white btn-lg">{t("requestService", l)}</Link>
          </div>
        </section>
      </div>
    </main>
  );
}
