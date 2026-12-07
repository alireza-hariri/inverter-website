from rest_framework import serializers

from apps.common.i18n import DEFAULT_LANGUAGE, LANGUAGES, pick
from apps.content import richtext
from apps.content.models import CATEGORY_CHOICES, Article, Brand, Service
from apps.seo.serializers import site_block


def faq_list(qs, lang):
    """Published FAQs in `lang`; an English page skips questions never translated."""
    out = []
    for f in qs.filter(published=True):
        q, a = pick(f, "question", lang), pick(f, "answer", lang)
        if q and a:
            out.append({"question": q, "answer": a})
    return out


def rich(obj, base, lang):
    """`(html, toc)` for a body field -- see apps/content/richtext.py.

    Memoised on the instance: the `*_html` and `toc` fields both need it.
    """
    cache = obj.__dict__.setdefault("_rich_cache", {})
    if (base, lang) not in cache:
        cache[(base, lang)] = richtext.render(
            pick(obj, base, lang), contact_phone=site_block(lang)["phone"], contact_url=f"/{lang}/contact")
    return cache[(base, lang)]


def seo_block(obj, lang):
    return {
        "title": pick(obj, "seo_title", lang),
        "description": pick(obj, "seo_description", lang),
        "canonical_url": getattr(obj, "canonical_url", ""),
        "og_image": getattr(obj, "og_image", ""),
        "no_index": getattr(obj, "no_index", False),
        "schema_type": getattr(obj, "schema_type", ""),
        "image_alt": pick(obj, "image_alt", lang),
    }


# The short link shapes a detail page shows for its related records.

SERVICE_BRAND_ORDER = {
    "elevator-inverter-repair": (
        "siemens", "delta", "yaskawa", "ls", "fuji", "danfoss", "abb", "inovance", "sbt",
        "monarch", "kyuma", "hpmont", "zilabeg",
    ),
    "industrial-inverter-repair": (
        "siemens", "delta", "yaskawa", "fuji", "danfoss", "abb", "ls", "schneider", "inovance",
    ),
    "solar-inverter-repair": (
        "growatt", "solarx", "voltronic", "sma", "fronius", "huawei", "sungrow", "abb", "goodwe",
        "solis", "sofar", "must",
    ),
}


def service_links(qs, lang):
    return [{"slug": s.slug, "category": s.category, "title": pick(s, "title", lang)}
            for s in qs.filter(published=True)]


def brand_links(qs, lang, preferred_order=()):
    brands = list(qs.filter(published=True))
    if preferred_order:
        order = {slug: index for index, slug in enumerate(preferred_order)}
        brands.sort(key=lambda brand: order.get(brand.slug, len(order) + brand.ordering))
    return [{"slug": b.slug, "category": b.category, "name": pick(b, "name", lang), "logo": b.logo}
            for b in brands]


def article_links(qs, lang):
    return [{"slug": a.slug, "title": pick(a, "title", lang), "image": a.image,
             "article_type": a.article_type} for a in qs]


class LocalizedSerializer(serializers.ModelSerializer):
    """Reads one language's side of the `_fa`/`_en` columns, from context["language"]."""

    def _lang(self):
        lang = self.context.get("language", DEFAULT_LANGUAGE)
        return lang if lang in LANGUAGES else DEFAULT_LANGUAGE

    def get_seo(self, obj):
        return seo_block(obj, self._lang())


class RichBodyMixin:
    """The rendered body, its table of contents and FAQs, for a detail serializer.

    `rich_field` names the body column; the subclass declares the fields.
    """
    rich_field = "body"

    def get_raw_body(self, obj):
        return pick(obj, self.rich_field, self._lang())

    def get_body_html(self, obj):
        return rich(obj, self.rich_field, self._lang())[0]

    def get_toc(self, obj):
        return rich(obj, self.rich_field, self._lang())[1]

    def get_faqs(self, obj):
        return faq_list(obj.faqs.all(), self._lang())


class ServiceListSerializer(LocalizedSerializer):
    title = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()
    seo = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = ["slug", "category", "title", "summary", "image", "seo",
                  "published", "ordering", "updated_at"]

    def get_title(self, obj):
        return pick(obj, "title", self._lang())

    def get_summary(self, obj):
        return pick(obj, "summary", self._lang())


class ServiceDetailSerializer(RichBodyMixin, ServiceListSerializer):
    body = serializers.SerializerMethodField(method_name="get_raw_body")
    body_html = serializers.SerializerMethodField()
    toc = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    related_brands = serializers.SerializerMethodField()
    related_articles = serializers.SerializerMethodField()

    class Meta(ServiceListSerializer.Meta):
        fields = ServiceListSerializer.Meta.fields + ["body", "body_html", "toc", "faqs",
                                                      "related_brands", "related_articles"]

    def get_related_brands(self, obj):
        return brand_links(obj.brands.all(), self._lang(), SERVICE_BRAND_ORDER.get(obj.slug, ()))

    def get_related_articles(self, obj):
        return article_links(obj.articles.live()[:6], self._lang())


class BrandListSerializer(LocalizedSerializer):
    name = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()
    seo = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = ["slug", "category", "categories", "name", "description", "logo", "seo",
                  "published", "ordering", "updated_at"]

    def get_name(self, obj):
        return pick(obj, "name", self._lang())

    def get_description(self, obj):
        return pick(obj, "description", self._lang())

    def get_categories(self, obj):
        # A brand can serve multiple types of equipment. Its published service
        # relationships are the source of truth; retain the legacy category as
        # a fallback for brands without a published service relationship.
        related_categories = {
            service.category for service in obj.services.all() if service.published
        }
        if not related_categories:
            related_categories.add(obj.category)
        return [category for category, _ in CATEGORY_CHOICES if category in related_categories]


class BrandDetailSerializer(RichBodyMixin, BrandListSerializer):
    rich_field = "content"

    content = serializers.SerializerMethodField(method_name="get_raw_body")
    content_html = serializers.SerializerMethodField(method_name="get_body_html")
    toc = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    related_services = serializers.SerializerMethodField()
    related_articles = serializers.SerializerMethodField()

    class Meta(BrandListSerializer.Meta):
        fields = BrandListSerializer.Meta.fields + ["content", "content_html", "toc", "faqs",
                                                    "related_services", "related_articles"]

    def get_related_services(self, obj):
        return service_links(obj.services.all(), self._lang())

    def get_related_articles(self, obj):
        return article_links(obj.articles.live().order_by("-published_at", "-updated_at"), self._lang())


class ArticleListSerializer(LocalizedSerializer):
    title = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()
    seo = serializers.SerializerMethodField()
    reading_minutes = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = ["slug", "article_type", "title", "excerpt", "image", "author", "seo",
                  "published", "published_at", "updated_at", "reading_minutes"]

    def get_title(self, obj):
        return pick(obj, "title", self._lang())

    def get_excerpt(self, obj):
        return pick(obj, "excerpt", self._lang())

    def get_reading_minutes(self, obj):
        return richtext.reading_minutes(pick(obj, "body", self._lang()))


class ArticleDetailSerializer(RichBodyMixin, ArticleListSerializer):
    body = serializers.SerializerMethodField(method_name="get_raw_body")
    body_html = serializers.SerializerMethodField()
    toc = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    related_services = serializers.SerializerMethodField()
    related_brands = serializers.SerializerMethodField()
    related_articles = serializers.SerializerMethodField()

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + ["body", "body_html", "toc", "faqs", "related_services",
                                                      "related_brands", "related_articles"]

    def get_related_services(self, obj):
        return service_links(obj.services.all(), self._lang())

    def get_related_brands(self, obj):
        return brand_links(obj.brands.all(), self._lang())

    def get_related_articles(self, obj):
        candidates = Article.objects.live().exclude(pk=obj.pk)
        brand_qs = candidates.filter(brands__in=obj.brands.filter(published=True)).distinct()
        if brand_qs.exists():
            qs = brand_qs
        else:
            service_qs = candidates.filter(services__in=obj.services.filter(published=True)).distinct()
            if service_qs.exists():
                qs = service_qs
            else:
                type_qs = candidates.filter(article_type=obj.article_type)
                qs = type_qs if type_qs.exists() else candidates
        return article_links(qs.order_by("-published_at", "-updated_at")[:4], self._lang())
