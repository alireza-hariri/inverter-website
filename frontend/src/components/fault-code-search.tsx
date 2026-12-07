"use client";

import Link from "next/link";
import { useEffect, useId, useState } from "react";
import { API_BASE } from "@/lib/api";
import type { Lang } from "@/lib/i18n";
import { path } from "@/lib/i18n";
import type { BrandItem } from "@/types/content";

type Suggestion = { slug: string; title: string; excerpt: string };

function parseSuggestions(value: unknown, query: string): Suggestion[] {
  if (!value || typeof value !== "object" || !Array.isArray((value as { results?: unknown }).results)) return [];
  const needle = query.toLocaleLowerCase();
  return ((value as { results: unknown[] }).results).flatMap((item) => {
    if (!item || typeof item !== "object") return [];
    const record = item as Record<string, unknown>;
    if (typeof record.slug !== "string" || typeof record.title !== "string") return [];
    return [{ slug: record.slug, title: record.title, excerpt: typeof record.excerpt === "string" ? record.excerpt : "" }];
  }).sort((a, b) => Number(!a.title.toLocaleLowerCase().includes(needle)) - Number(!b.title.toLocaleLowerCase().includes(needle))).slice(0, 5);
}

export default function FaultCodeSearch({
  lang,
  brands,
  query = "",
  selectedBrand = "",
  variant = "light",
}: {
  lang: Lang;
  brands: Pick<BrandItem, "slug" | "name">[];
  query?: string;
  selectedBrand?: string;
  variant?: "light" | "navy";
}) {
  const fa = lang === "fa";
  const navy = variant === "navy";
  const suggestionId = useId();
  const [searchText, setSearchText] = useState(query);
  const [brandValue, setBrandValue] = useState(selectedBrand);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [focused, setFocused] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const term = searchText.trim();
    if (term.length < 2) return;

    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setLoading(true);
      try {
        const url = new URL(`${API_BASE}/api/articles/`);
        url.searchParams.set("language", lang);
        url.searchParams.set("article_type", "brand_specific");
        url.searchParams.set("search", term);
        url.searchParams.set("page_size", "5");
        if (brandValue) url.searchParams.set("brand", brandValue);
        const response = await fetch(url.toString(), { signal: controller.signal, cache: "no-store" });
        if (!response.ok) {
          setSuggestions([]);
          return;
        }
        setSuggestions(parseSuggestions(await response.json(), term));
      } catch (error) {
        if (!(error instanceof DOMException && error.name === "AbortError")) setSuggestions([]);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, 220);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [lang, searchText, brandValue]);

  const showSuggestions = focused && searchText.trim().length >= 2;
  return (
    <form method="get" action={path(lang, "error-codes")} role="search"
      className={`grid gap-3 md:grid-cols-[minmax(0,1fr)_16rem_auto] md:items-end ${navy ? "text-right" : "card mt-7 p-4"}`}>
      <label className="block">
        <span className={`mb-1 block text-sm font-bold ${navy ? "text-white" : ""}`}>
          {fa ? "کد خطا، نام برند یا مدل" : "Fault code, brand, or model"}
        </span>
        <div className="relative">
          <input name="q" type="search" value={searchText} onChange={(event) => {
            const value = event.target.value;
            setSearchText(value);
            if (value.trim().length < 2) {
              setSuggestions([]);
              setLoading(false);
            }
          }}
            onFocus={() => setFocused(true)} onBlur={() => window.setTimeout(() => setFocused(false), 120)}
            role="combobox" aria-autocomplete="list" aria-expanded={showSuggestions}
            aria-controls={suggestionId}
            placeholder={fa ? "مثلاً F0001، OV، GF یا Delta" : "e.g. F0001, OV, GF, or Delta"}
            aria-label={fa ? "جست‌وجوی کد خطا، برند یا مدل" : "Search fault code, brand, or model"}
            className={`field ${navy ? "!border-white/30 !bg-[#1c3767] !text-white placeholder:!text-white/60 focus:!border-[#f5cf5e]" : ""}`} />
          {showSuggestions ? (
            <div id={suggestionId} role="listbox" className="absolute inset-x-0 top-full z-30 mt-1 overflow-hidden rounded-xl border border-slate-200 bg-white text-right text-slate-900 shadow-xl">
              {loading ? <p role="status" className="px-4 py-3 text-sm text-slate-500">{fa ? "در حال جست‌وجو…" : "Searching…"}</p> : null}
              {!loading && suggestions.length ? suggestions.map((item) => (
                <Link key={item.slug} role="option" href={path(lang, "articles", item.slug)} onClick={() => setFocused(false)}
                  className="block border-b border-slate-100 px-4 py-3 last:border-0 hover:bg-slate-50">
                  <span className="block text-sm font-bold">{item.title}</span>
                  {item.excerpt ? <span className="mt-1 block text-xs leading-5 text-slate-500 line-clamp-1">{item.excerpt}</span> : null}
                </Link>
              )) : null}
              {!loading && !suggestions.length ? <p className="px-4 py-3 text-sm text-slate-500">{fa ? "راهنمایی پیدا نشد؛ برای دیدن نتیجهٔ کامل جست‌وجو را بزنید." : "No guide found; submit to view all results."}</p> : null}
            </div>
          ) : null}
        </div>
      </label>
      <label className="block">
        <span className={`mb-1 block text-sm font-bold ${navy ? "text-white" : ""}`}>
          {fa ? "برند دستگاه" : "Device brand"}
        </span>
        <select name="brand" value={brandValue} onChange={(event) => setBrandValue(event.target.value)}
          aria-label={fa ? "فیلتر بر اساس برند" : "Filter by brand"}
          className={`field ${navy ? "!border-white/30 !bg-[#1c3767] !text-white focus:!border-[#f5cf5e]" : ""}`}>
          <option className="bg-white text-slate-900" value="">{fa ? "همهٔ برندها" : "All brands"}</option>
          {brands.map((brand) => <option className="bg-white text-slate-900" key={brand.slug} value={brand.slug}>{brand.name}</option>)}
        </select>
      </label>
      <button className="btn-gold whitespace-nowrap" type="submit">{fa ? "جست‌وجوی کد" : "Find code"}</button>
    </form>
  );
}
