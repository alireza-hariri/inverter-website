import Image from "next/image";
import { brandPhotos } from "@/lib/brand-product-gallery";
import { BRAND_PRODUCTS } from "@/lib/brand-products";
import type { Lang } from "@/lib/i18n";

export default function BrandProductShowcase({
  slug,
  brandName,
  lang,
}: {
  slug: string;
  brandName: string;
  lang: Lang;
}) {
  const photos = brandPhotos(slug);
  const officialPage = BRAND_PRODUCTS[slug]?.officialPage;
  const fa = lang === "fa";
  if (!photos.length) return null;

  return (
    <section className="card p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-extrabold text-slate-800">
          {fa ? `دستگاههای ${brandName}` : `${brandName} equipment`}
        </p>
        <span className="shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-500">
          {photos.length}
        </span>
      </div>
      <div className="mt-4 space-y-5">
        {photos.map((photo) => (
          <figure key={photo.image}>
            <div className="relative aspect-[4/3] w-full overflow-hidden rounded-xl bg-white">
              <Image
                src={photo.image}
                alt={fa ? photo.altFa : photo.altEn}
                fill
                className="object-contain"
                sizes="(max-width: 767px) min(calc(100vw - 5rem), 344px), (max-width: 1023px) 240px, 280px"
              />
            </div>
            <figcaption className="mt-2 break-words text-xs font-bold text-slate-600" dir="ltr">
              {photo.model}
            </figcaption>
          </figure>
        ))}
      </div>
      {officialPage ? (
        <a className="mt-5 inline-flex items-center gap-2 text-xs font-bold text-slate-500 transition hover:text-amber-700" href={officialPage} target="_blank" rel="noopener noreferrer">
          <span>{fa ? "صفحهٔ رسمی محصول" : "Official product page"}</span>
          <span aria-hidden="true">↗</span>
        </a>
      ) : null}
    </section>
  );
}
