import { BRAND_PRODUCTS } from "./brand-products";

export type BrandGalleryPhoto = {
  model: string;
  image: string;
  altFa: string;
  altEn: string;
};

/** Additional official product photos, keyed by brand slug.
 *  The first photo always comes from BRAND_PRODUCTS, so a corrected primary
 *  path there is reflected here automatically. */
const EXTRA_PHOTOS: Record<string, BrandGalleryPhoto[]> = {
  monarch: [{
    model: "NICE3000",
    image: "/brands/products/clean/monarch-nice3000.webp",
    altFa: "کنترلر آسانسور مونارک NICE3000",
    altEn: "Monarch NICE3000 elevator controller",
  }],
  hpmont: [{
    model: "MONT72",
    image: "/brands/products/clean/hpmont-mont72.webp",
    altFa: "درایو آسانسوری اچ پی مونت MONT72",
    altEn: "HPMont MONT72 elevator drive",
  }],
  delta: [{
    model: "VFD-EL",
    image: "/brands/products/clean/delta-vfd-el.webp",
    altFa: "درایو صنعتی دلتا سری VFD-EL",
    altEn: "Delta VFD-EL industrial drive",
  }],
  inovance: [{
    model: "MD310",
    image: "/brands/products/clean/inovance-md310.webp",
    altFa: "درایو اینوونس سری MD310",
    altEn: "Inovance MD310 AC drive",
  }],
  growatt: [{
    model: "SPF 5000 ES",
    image: "/brands/products/clean/growatt-spf-5000-es.webp",
    altFa: "سانورتر خورشیدی گرووات SPF 5000 ES",
    altEn: "Growatt SPF 5000 ES off-grid solar inverter",
  }],
  sma: [{
    model: "Sunny Boy 5.0",
    image: "/brands/products/clean/sma-sunny-boy-5.webp",
    altFa: "اینورتر خورشیدی SMA Sunny Boy 5.0",
    altEn: "SMA Sunny Boy 5.0 solar inverter",
  }],
  goodwe: [{
    model: "SDT G3",
    image: "/brands/products/clean/goodwe-sdt-g3.webp",
    altFa: "اینورتر خورشیدی گودوی SDT G3",
    altEn: "GoodWe SDT G3 solar inverter",
  }],
  sofar: [{
    model: "HYD-5K-LT1",
    image: "/brands/products/clean/sofar-hyd-lt1.webp",
    altFa: "اینورتر هیبریدی سوفار HYD-5K-LT1",
    altEn: "Sofar HYD-5K-LT1 hybrid inverter",
  }],
  must: [{
    model: "PV1800 Pro II",
    image: "/brands/products/clean/must-pv1800-pro-ii.webp",
    altFa: "اینورتر خورشیدی ماست PV1800 Pro II",
    altEn: "MUST PV1800 Pro II solar inverter",
  }],
};

export function brandPhotos(slug: string): BrandGalleryPhoto[] {
  const product = BRAND_PRODUCTS[slug];
  if (!product) return [];
  const primary: BrandGalleryPhoto = {
    model: product.model,
    image: product.image,
    altFa: product.altFa,
    altEn: product.altEn,
  };
  return [primary, ...(EXTRA_PHOTOS[slug] ?? [])];
}
