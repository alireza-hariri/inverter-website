import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { nullIfNotFound } from "@/lib/api";
import { getBrand, getSeoSettings } from "@/lib/content-api";
import { buildMeta, siteUrl } from "@/lib/seo";
import { categoryLabel, isLang, path, t, type Lang } from "@/lib/i18n";
import Breadcrumbs from "@/components/breadcrumbs";
import { RelatedArticles } from "@/components/cards";
import DetailSidebar from "@/components/detail-sidebar";
import FaqList from "@/components/faq-list";
import { RichBody } from "@/components/rich-body";
import { JsonLd } from "@/components/states";
import BrandProductShowcase from "@/components/brand-product-showcase";
import { brandPhotos } from "@/lib/brand-product-gallery";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ lang: string; slug: string }> }): Promise<Metadata> {
  const { lang, slug } = await params;
  if (!isLang(lang)) return {};
  const [b, settings] = await Promise.all([getBrand(lang, slug).catch(nullIfNotFound), getSeoSettings(lang).catch(() => null)]);
  if (!b) return {};
  return buildMeta(lang, settings, {
    title: lang === "fa" ? `تعمیر اینورتر ${b.name}` : `${b.name} inverter repair`,
    description: b.description, pathParts: ["brands", slug], seo: b.seo,
  });
}

export default async function BrandDetailPage({ params }: { params: Promise<{ lang: string; slug: string }> }) {
  const { lang, slug } = await params;
  if (!isLang(lang)) notFound();
  const l: Lang = lang;
  const fa = l === "fa";
  const [b, settings] = await Promise.all([getBrand(l, slug).catch(nullIfNotFound), getSeoSettings(l).catch(() => null)]);
  if (!b) notFound();
  const brandSpecificArticles = b.related_articles.filter((article) => article.article_type !== "general");
  const generalArticles = b.related_articles.filter((article) => article.article_type === "general");
  const crumbs = [{ label: t("home", l), href: path(l) }, { label: t("brands", l), href: path(l, "brands") }, { label: b.name }];
  const photos = brandPhotos(b.slug);
  return (
    <main>
      <JsonLd data={{ "@context": "https://schema.org", "@type": "Brand", name: b.name, description: b.description, url: siteUrl(l, "brands", b.slug) }} />
      <header className="page-hero relative overflow-hidden">
        {photos.length ? (
          <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-0">
            <Image
              src={(photos[1] ?? photos[0]).image}
              alt=""
              fill
              priority
              sizes="100vw"
              className="object-cover object-center opacity-[0.16]"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-white via-white/85 to-white/45" />
          </div>
        ) : null}
        <div className="container-x relative z-10 py-10 md:py-14">
          <div>
            <Breadcrumbs items={crumbs} />
            <span className="chip mt-5 inline-block">{(b.categories.length ? b.categories : [b.category]).map((category) => categoryLabel(category, l)).join(" · ")}</span>
            <h1 className="mt-3 text-3xl font-black md:text-4xl">{fa ? `تعمیر اینورتر ${b.name}` : `${b.name} inverter repair`}</h1>
            <p className="mt-4 max-w-3xl text-lg leading-9 text-slate-600">{b.description}</p>
          </div>
        </div>
      </header>
      <div className="container-x grid gap-10 py-10 md:grid-cols-[minmax(0,1fr)_280px] lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="relative isolate min-w-0">
          {photos.length ? (
            <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
              <div className="sticky top-28 mx-auto h-[22rem] w-full max-w-[28rem] md:h-[30rem] md:max-w-[36rem]">
                <Image
                  src={photos[0].image}
                  alt=""
                  fill
                  sizes="(max-width: 767px) 90vw, 576px"
                  className="object-contain opacity-[0.08]"
                />
              </div>
            </div>
          ) : null}
          <article><RichBody html={b.content_html} fallback={b.description} /></article>
          <FaqList faqs={b.faqs} title={fa ? "سوالات متداول" : "FAQ"} />
          <RelatedArticles
            lang={l}
            articles={brandSpecificArticles}
            title={fa ? "مقالات اختصاصی خطا و تعمیر این برند" : "Brand-specific fault and repair guides"}
          />
          <RelatedArticles
            lang={l}
            articles={generalArticles}
            title={fa ? "مقالات عمومی و مقایسه‌ای مرتبط" : "Related general and comparison articles"}
          />
        </div>
        <div className="min-w-0 space-y-5">
          <BrandProductShowcase slug={b.slug} brandName={b.name} lang={l} />
          <DetailSidebar lang={l} toc={b.toc} phone={settings?.site.phone} mobile={settings?.site.mobile}>
            {b.related_services.length > 0 ? (
              <div className="card p-5">
                <div className="font-extrabold">{t("relatedServices", l)}</div>
                <ul className="mt-3 space-y-2">
                  {b.related_services.map((s) => (
                    <li key={s.slug}><Link href={path(l, "services", s.slug)} className="link-arrow text-sm">{s.title || s.slug}</Link></li>
                  ))}
                </ul>
              </div>
            ) : null}
          </DetailSidebar>
        </div>
      </div>
    </main>
  );
}
