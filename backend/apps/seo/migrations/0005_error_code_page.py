from django.db import migrations, models


PAGES = (
    ("home", "Homepage"),
    ("services", "Services list"),
    ("brands", "Brands list"),
    ("articles", "Articles / blog list"),
    ("error-codes", "Inverter fault-code guides"),
    ("about", "About us"),
    ("contact", "Contact"),
)


def create_error_codes_page(apps, schema_editor):
    PageSeo = apps.get_model("seo", "PageSeo")
    PageSeo.objects.using(schema_editor.connection.alias).get_or_create(
        page="error-codes",
        defaults={
            "focus_keyword_fa": "کد خطای اینورتر",
            "focus_keyword_en": "inverter fault codes",
            "seo_title_fa": "راهنمای کد خطای اینورتر و درایو | الکتروگلد",
            "seo_title_en": "Inverter & Drive Fault-Code Guides | ElectroGold",
            "seo_description_fa": "کد خطا را بر اساس برند جست‌وجو کنید و راهنمای عیب‌یابی، نکات ایمنی و تعمیر تخصصی را بخوانید.",
            "seo_description_en": "Search inverter and drive fault codes by brand for troubleshooting, safety guidance, and repair information.",
            "intro_fa": "کد خطا یا برند دستگاه را جست‌وجو کنید تا راهنمای عیب‌یابی مرتبط را پیدا کنید. معنای کدها ممکن است با مدل دستگاه تفاوت داشته باشد.",
            "intro_en": "Search by fault code or device brand to find relevant troubleshooting guides. Code meanings can vary by model.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("seo", "0004_sitesetting_mobile"),
    ]

    operations = [
        migrations.AlterField(
            model_name="pageseo",
            name="page",
            field=models.CharField(choices=PAGES, max_length=20, unique=True),
        ),
        migrations.RunPython(create_error_codes_page, migrations.RunPython.noop),
    ]
