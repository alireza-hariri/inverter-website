import Image from "next/image";
import Link from "next/link";
import type { Lang } from "@/lib/i18n";
import { categoryLabel, fmtDate, path, readingTime, t } from "@/lib/i18n";
import type { ArticleItem, ArticleType, BrandItem, RelatedLink, ServiceItem } from "@/types/content";
import type { FaultCodeSummary } from "@/lib/fault-code-guidance";
import SafeImg from "./safe-img";

const CATEGORY_ICON: Record<string, string> = { elevator: "⇅", solar: "☀", industrial: "⚙" };

/** Latin wordmarks for the brand wall; unknown slugs fall back to the slug itself. */
const BRAND_LATIN: Record<string, string> = { hpmont: "HPMont" };
const brandLatin = (slug: string) => BRAND_LATIN[slug] ?? slug.charAt(0).toUpperCase() + slug.slice(1);

export function SectionHeading({ title, sub, eyebrow, link, as = "h2" }: {
  title: string; sub?: string; eyebrow?: string; link?: { href: string; label: string }; as?: "h2" | "h1";
}) {
  const H = as;
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        {eyebrow ? <div className="eyebrow">{eyebrow}</div> : null}
        <H className="text-2xl md:text-3xl font-black leading-tight">{title}</H>
        {sub ? <p className="mt-2 text-slate-500 leading-8">{sub}</p> : null}
      </div>
      {link ? <Link href={link.href} className="link-arrow shrink-0">{link.label}</Link> : null}
    </div>
  );
}

function Thumb({ src, alt, icon, ratio = "aspect-[16/10]" }: { src: string; alt: string; icon?: string; ratio?: string }) {
  return (
    <div className={`thumb ${ratio}`}>
      <span className="thumb__icon" aria-hidden="true">{icon ?? "⚡"}</span>
      <SafeImg src={src} alt={alt} loading="lazy" decoding="async" width={640} height={400} />
    </div>
  );
}

export function ServiceCard({ lang, s, className = "" }: { lang: Lang; s: ServiceItem; className?: string }) {
  return (
    <Link href={path(lang, "services", s.slug)} className={`card card-hover group flex flex-col ${className}`}>
      <Thumb src={s.image} alt={s.seo.image_alt || s.title} icon={CATEGORY_ICON[s.category]} />
      <div className="flex flex-1 flex-col p-5">
        <span className="chip self-start">{categoryLabel(s.category, lang)}</span>
        <h3 className="mt-3 text-lg font-extrabold group-hover:text-[#8a6a00]">{s.title}</h3>
        <p className="mt-2 flex-1 text-sm leading-7 text-slate-500 line-clamp-3">{s.summary}</p>
        <span className="link-arrow mt-4 text-sm">{t("readMore", lang)}</span>
      </div>
    </Link>
  );
}

export function BrandCard({ lang, b }: { lang: Lang; b: BrandItem }) {
  const categories = b.categories.length ? b.categories : [b.category];
  return (
    <Link href={path(lang, "brands", b.slug)} className="card card-hover group block p-5 text-center">
      <div className="brand-card__logo" data-category={categories.length === 1 ? categories[0] : b.category}>
        {b.logo ? <Image src={b.logo} alt="" aria-hidden width={240} height={72} /> : (
          <span className="brand-card__fallback" aria-hidden="true">{b.name}</span>
        )}
      </div>
      <h3 className="mt-3 font-extrabold group-hover:text-[#8a6a00]">{b.name}</h3>
      <div className="mt-1 text-xs text-slate-400">{categories.map((category) => categoryLabel(category, lang)).join(" · ")}</div>
      <p className="mt-2 text-xs leading-6 text-slate-500 line-clamp-2">{b.description}</p>
    </Link>
  );
}

/** Compact wordmark tile for the homepage brand wall. */
export function BrandTile({ lang, b }: { lang: Lang; b: BrandItem }) {
  const categories = b.categories.length ? b.categories : [b.category];
  return (
    <Link href={path(lang, "brands", b.slug)} className="brand-tile group">
      <div className="brand-card__logo brand-tile__visual" data-category={categories.length === 1 ? categories[0] : b.category}>
        {b.logo ? <Image src={b.logo} alt="" aria-hidden width={240} height={72} /> : (
          <span className="brand-card__fallback" aria-hidden="true">{brandLatin(b.slug)}</span>
        )}
      </div>
      <span className="brand-tile__meta">{lang === "fa" ? b.name + " · " : ""}{categories.map((category) => categoryLabel(category, lang)).join(" · ")}</span>
    </Link>
  );
}

export function ArticleCard({ lang, a, badgeLabel, faultSummary }: { lang: Lang; a: ArticleItem; badgeLabel?: string; faultSummary?: FaultCodeSummary }) {
  const meta = [fmtDate(a.published_at, lang), a.reading_minutes ? readingTime(a.reading_minutes, lang) : ""].filter(Boolean).join(" · ");
  return (
    <Link href={path(lang, "articles", a.slug)} className="card card-hover group flex flex-col">
      <Thumb src={a.image} alt={a.seo.image_alt || a.title} icon="✎" ratio="aspect-[16/9]" />
      <div className="flex flex-1 flex-col p-5">
        <ArticleTypeBadge lang={lang} articleType={a.article_type} label={badgeLabel} />
        {meta ? <div className="text-xs text-slate-400">{meta}</div> : null}
        <h3 className="mt-2 font-extrabold leading-7 line-clamp-2 group-hover:text-[#8a6a00]">{a.title}</h3>
        {faultSummary ? (
          <div className="mt-3 grid gap-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs leading-6">
            <div>
              <div className="font-extrabold text-slate-800">{lang === "fa" ? "علت احتمالی" : "Likely cause"}</div>
              <p className="text-slate-600 line-clamp-2">{faultSummary.cause}</p>
            </div>
            <div>
              <div className="font-extrabold text-slate-800">{lang === "fa" ? "راه‌حل اولیه" : "Initial action"}</div>
              <p className="text-slate-600 line-clamp-2">{faultSummary.solution}</p>
            </div>
          </div>
        ) : <p className="mt-2 flex-1 text-sm leading-7 text-slate-500 line-clamp-2">{a.excerpt}</p>}
        <span className="link-arrow mt-3 text-sm">{t("readMore", lang)}</span>
      </div>
    </Link>
  );
}

export function ArticleTypeBadge({ lang, articleType, label }: { lang: Lang; articleType: ArticleType; label?: string }) {
  const defaultLabel = lang === "fa"
    ? articleType === "general" ? "مقالهٔ عمومی" : "مقالهٔ اختصاصی برند"
    : articleType === "general" ? "General article" : "Brand-specific guide";
  return <span className="chip mb-2 self-start">{label || defaultLabel}</span>;
}

/** The "Related articles" list under a detail page's body. Renders nothing when empty. */
export function RelatedArticles({ lang, articles, title }: { lang: Lang; articles: RelatedLink[]; title?: string }) {
  if (!articles.length) return null;
  return (
    <section className="mt-12">
      <h2 className="text-xl font-extrabold">{title || t("relatedArticles", lang)}</h2>
      <ul className="mt-4 grid gap-3 sm:grid-cols-2">
        {articles.map((a) => (
          <li key={a.slug}><Link className="card card-hover block p-4 font-bold" href={path(lang, "articles", a.slug)}>{a.title || a.slug}</Link></li>
        ))}
      </ul>
    </section>
  );
}
