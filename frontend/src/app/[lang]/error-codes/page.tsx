import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { nullIfNotFound } from "@/lib/api";
import { getArticles, getBrands, getSeoSettings } from "@/lib/content-api";
import { buildMeta } from "@/lib/seo";
import { isLang, num, path, t, type Lang } from "@/lib/i18n";
import Breadcrumbs from "@/components/breadcrumbs";
import { ArticleCard } from "@/components/cards";
import FaultCodeSearch from "@/components/fault-code-search";
import PopularFaultCodes from "@/components/popular-fault-codes";
import { quickFaultSolution } from "@/lib/fault-code-guidance";

export const dynamic = "force-dynamic";

type SearchParams = Promise<{ q?: string | string[]; brand?: string | string[]; page?: string | string[] }>;

export async function generateMetadata({ params, searchParams }: {
  params: Promise<{ lang: string }>;
  searchParams: SearchParams;
}): Promise<Metadata> {
  const { lang } = await params;
  if (!isLang(lang)) return {};
  const sp = await searchParams;
  const pageNum = Math.max(1, Number(typeof sp.page === "string" ? sp.page : 1) || 1);
  const settings = await getSeoSettings(lang).catch(() => null);
  const pageSeo = settings?.pages["error-codes"];
  return buildMeta(lang, settings, {
    title: pageSeo?.title || (lang === "fa" ? "راهنمای کد خطای اینورتر و درایو" : "Inverter & drive fault-code guides"),
    description: pageSeo?.description || (lang === "fa"
      ? "جست‌وجو و عیب‌یابی کدهای خطای اینورتر و درایو بر اساس کد و برند؛ همراه با نکات ایمنی و راهنمای تعمیر."
      : "Search inverter and drive fault codes by code or brand, with troubleshooting, safety guidance, and repair information."),
    pathParts: ["error-codes"],
    page: pageSeo,
    noIndex: Boolean(sp.q || sp.brand || pageNum > 1),
    canonicalQuery: pageNum > 1 ? `?page=${pageNum}` : "",
  });
}

export default async function ErrorCodesPage({ params, searchParams }: {
  params: Promise<{ lang: string }>;
  searchParams: SearchParams;
}) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const l: Lang = lang;
  const fa = l === "fa";
  const sp = await searchParams;
  const q = typeof sp.q === "string" ? sp.q.trim() : "";
  const brand = typeof sp.brand === "string" ? sp.brand : "";
  const pageNum = Math.max(1, Number(typeof sp.page === "string" ? sp.page : 1) || 1);
  const [data, brands, settings] = await Promise.all([
    getArticles(l, q || undefined, pageNum, "brand_specific", brand || undefined).catch(nullIfNotFound),
    getBrands(l).catch(() => null),
    getSeoSettings(l).catch(() => null),
  ]);
  if (!data) notFound();

  const pageSeo = settings?.pages["error-codes"];
  const intro = pageSeo?.intro || (fa
    ? "کد خطا را جست‌وجو کنید یا برند دستگاه را انتخاب کنید تا راهنمای عیب‌یابی و نکات ایمنی مرتبط را پیدا کنید. معنای کدها ممکن است با مدل دستگاه تفاوت داشته باشد؛ پیش از هر اقدام، دفترچهٔ همان مدل را بررسی کنید."
    : "Search a fault code or select the device brand to find troubleshooting guidance and safety notes. Code meanings can vary by model, so always check the manual for your exact device.");
  const totalPages = Math.max(1, Math.ceil(data.count / 9));
  const selectedBrand = brands?.results.find((item) => item.slug === brand);

  return (
    <main className="container-x py-10">
      <Breadcrumbs items={[{ label: t("home", l), href: path(l) }, { label: t("errorCodes", l) }]} />
      <header className="mt-4 max-w-4xl">
        <span className="eyebrow">{fa ? "عیب‌یابی بر اساس کد" : "Troubleshooting by code"}</span>
        <h1 className="mt-2 text-3xl font-black md:text-4xl">
          {fa ? "راهنمای کد خطای اینورتر و درایو" : "Inverter & drive fault-code guides"}
        </h1>
        <p className="mt-3 leading-8 text-slate-500">{intro}</p>
      </header>

      <FaultCodeSearch key={`${q}:${brand}`} lang={l} brands={brands?.results ?? []} query={q} selectedBrand={brand} showQueryField={false} />

      <div className="mt-4">
        <PopularFaultCodes lang={l} brand={brand} />
      </div>

      <section className="mt-8" aria-label={fa ? "راهنماهای کد خطا" : "Fault-code guides"}>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-extrabold">
            {selectedBrand
              ? (fa ? `راهنماهای ${selectedBrand.name}` : `${selectedBrand.name} guides`)
              : (fa ? "راهنماهای کد خطا" : "Fault-code guides")}
          </h2>
          <span className="text-sm text-slate-500">
            {fa ? `${num(data.count, l)} راهنما` : `${data.count} guides`}
          </span>
        </div>

        {data.results.length === 0 ? (
          <div className="card p-8 text-center">
            <div className="text-4xl" aria-hidden="true">🔎</div>
            <p className="mt-3 font-bold">{t("noResults", l)}</p>
            {q || selectedBrand ? <p className="mt-1 text-sm text-slate-500">«{q || selectedBrand?.name}»</p> : null}
            <p className="mt-3 text-sm leading-7 text-slate-500">
              {fa ? "اگر کد خطا را پیدا نکردید، برند، مدل و عکس نمایشگر دستگاه را برای کارشناسان بفرستید." : "If you cannot find the code, send our technicians the brand, model, and a photo of the display."}
            </p>
            <Link href={path(l, "contact")} className="btn-gold mt-4 inline-block">{t("contact", l)}</Link>
          </div>
        ) : (
          <>
            <div className="grid gap-5 md:grid-cols-3">
              {data.results.map((article) => (
                <ArticleCard key={article.slug} lang={l} a={article} badgeLabel={fa ? "راهنمای کد خطا" : "Fault-code guide"}
                  faultSummary={{
                    cause: article.excerpt || (fa ? "علت احتمالی در راهنمای کامل بررسی شده است." : "See the full guide for likely causes."),
                    solution: quickFaultSolution(article.slug, article.title, l),
                  }} />
              ))}
            </div>
            {totalPages > 1 ? (
              <nav className="mt-8 flex items-center justify-center gap-2" aria-label={fa ? "صفحه‌بندی" : "Pagination"}>
                {Array.from({ length: totalPages }).map((_, i) => {
                  const page = i + 1;
                  const query = new URLSearchParams();
                  if (q) query.set("q", q);
                  if (brand) query.set("brand", brand);
                  query.set("page", String(page));
                  return <Link key={page} href={`${path(l, "error-codes")}?${query.toString()}`}
                    aria-current={page === pageNum ? "page" : undefined}
                    className={page === pageNum ? "btn-gold !py-2 !px-4 text-sm" : "btn-ghost !py-2 !px-4 text-sm"}>{num(page, l)}</Link>;
                })}
              </nav>
            ) : null}
          </>
        )}
      </section>
    </main>
  );
}
