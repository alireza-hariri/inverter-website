
"""Idempotent seed data: demo accounts, plus whatever this site's models need.

Rerunnable by design. Every write is an upsert keyed on something stable (a
user email, a slug), so a second run updates the rows the first run made
instead of adding a parallel set. What a running site owns -- passwords, and
anything an editor has since changed -- is left alone unless `--fresh` says
otherwise.

This backend ships without a product catalogue, so the command starts with the
demo accounts only. Add this site's own data here: define the records as module
level constants, write a `seed_<thing>` method that upserts them keyed on a
stable field, and call it from `handle` inside the existing transaction. Use
`self.find_images` for pictures -- it is already wired to the image finder and
degrades to leaving a record's current image alone when the service is down.

Make each constant the whole truth about its model, not an addition to it. The
command runs again on a database that already holds the last run's rows, so a
`seed_<thing>` that only upserts leaves anything it stopped defining behind,
serving forever. Retire those in the same method: delete the rows your keys no
longer name, and where a protected relation forbids deleting one, take it out
of circulation instead (an `is_active`-style flag) so history survives but the
site stops showing it.
"""

import html
import json
from pathlib import Path
import re
import requests
from django.conf import settings as app_settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.common.management.commands.delta_error_articles import DELTA_ERROR_ARTICLES, DELTA_OV_ARTICLE_SOURCE
from apps.common.management.commands.abb_error_articles import ABB_ERROR_ARTICLES
from apps.common.management.commands.danfoss_error_articles import DANFOSS_ERROR_ARTICLES, DANFOSS_FC301_302_MANUAL_URL
from apps.common.management.commands.brand_fault_tables import BRAND_MODEL_FAULT_TABLES
from apps.common.management.commands.brand_fault_tables import BRAND_MODEL_FAULT_TABLES
from apps.common.management.commands.siemens_error_articles import SIEMENS_ERROR_ARTICLES
from apps.common.management.commands.yaskawa_error_articles import YASKAWA_ERROR_ARTICLES
from apps.common.management.commands.schneider_error_articles import SCHNEIDER_ERROR_ARTICLES
from apps.common.management.commands.growatt_error_articles import GROWATT_ERROR_ARTICLES
from apps.common.management.commands.invt_error_articles import INVT_ERROR_ARTICLES
from apps.common.management.commands.qma_error_articles import QMA_ERROR_ARTICLES
from apps.common.management.commands.solarx_error_articles import SOLARX_ERROR_ARTICLES
from apps.common.management.commands.comparison_articles import GENERAL_COMPARISON_ARTICLES
from apps.common.management.commands.elevator_inverter_lifecycle_article import ELEVATOR_INVERTER_LIFECYCLE_ARTICLE
from apps.common.management.commands.solar_igbt_summer_article import SOLAR_IGBT_SUMMER_ARTICLE
from apps.common.management.commands.elevator_service_content import ELEVATOR_SERVICE_BODY_EN, ELEVATOR_SERVICE_BODY_FA
from apps.common.management.commands.industrial_service_content import INDUSTRIAL_SERVICE_BODY_EN, INDUSTRIAL_SERVICE_BODY_FA
from apps.common.management.commands.solar_service_content import SOLAR_SERVICE_BODY_EN, SOLAR_SERVICE_BODY_FA

# Used when a record's own query comes back empty, so that every seeded record
# still ends up with an image. Reword it for this site's subject matter.
# This is a finished ElectroGold catalogue, not the generic template data.
SEED_DATA_IS_PLACEHOLDER = False
FALLBACK_IMAGE_QUERY = "industrial inverter repair technician"

# Reliable, freely hotlinkable editorial images used when the local finder is
# unavailable. They are intentionally shared by related records, avoiding a
# network request for every card while ensuring no public card is blank.
SERVICE_IMAGE_URLS = {
    "elevator-inverter-repair": "https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=1200&q=80",
    "industrial-inverter-repair": "https://images.unsplash.com/photo-1565610222536-ef125c59da2e?w=1200&q=80",
    "solar-inverter-repair": "https://images.unsplash.com/photo-1509391366360-2e959784a276?w=1200&q=80",
}
BRAND_LOGO_PATHS = {
    "siemens": "/brands/siemens.svg",
    "schneider": "/brands/schneider.svg",
    "ls": "/brands/ls.svg",
    "fuji": "/brands/fuji.svg",
    "danfoss": "/brands/danfoss.svg",
    "abb": "/brands/abb.svg",
    "kyuma": "/brands/qma.svg",
    "solarx": "/brands/solarx.svg",
    "voltronic": "/brands/voltronic.svg",
    "sma": "/brands/sma.svg",
    "fronius": "/brands/fronius.svg",
    "huawei": "/brands/huawei.svg",
    "sungrow": "/brands/sungrow.svg",
    "goodwe": "/brands/goodwe.svg",
    "solis": "/brands/solis.svg",
    "sofar": "/brands/sofar.svg",
    "must": "/brands/must.svg",
    "yaskawa": "/brands/yaskawa.svg",
    "monarch": "/brands/monarch.svg",
    "hpmont": "/brands/hpmont.svg",
    "delta": "/brands/delta.svg",
    "inovance": "/brands/inovance.svg",
    "growatt": "/brands/growatt.svg",
}
# Image written by the former one-photo-for-every-article fallback. Replace it
# with the locally hosted, topic-matched repair photos below.
LEGACY_ARTICLE_IMAGE_URL = "https://images.unsplash.com/photo-1581091226825-a6a2a5aee158?w=1200&q=80"
PREVIOUS_ARTICLE_IMAGE_PATHS = {
    "/articles/drive-repair-workbench.webp",
    "/articles/elevator-drive-service.webp",
    "/articles/industrial-vfd-testing.webp",
    "/articles/solar-inverter-diagnostics.webp",
    "/articles/inverter-board-inspection.webp",
    "/articles/industrial-panel-multimeter.webp",
    "/articles/open-switchboard-repair.webp",
    "/articles/control-panel-technician.webp",
    "/articles/elevator-machine-room.webp",
    "/articles/drive-board-soldering.webp",
    "/articles/drive-board-testing.webp",
    "/articles/drive-board-repair.webp",
    "/articles/solar-inverter-service.webp",
    "/articles/solar-inverter-outdoor.webp",
    # QMA fault guides now use documentary workshop photography instead of
    # their previous schematic covers; migrate existing rows to the new photos.
    "/articles/qma-drive-cover.jpg",
    "/articles/qma-drive-brake-error-be-cover.webp",
    "/articles/qma-drive-communication-error-ce-cover.webp",
    "/articles/qma-drive-encoder-error-cover.webp",
    "/articles/qma-drive-ground-fault-ef-cover.webp",
    "/articles/qma-drive-overcurrent-oc-cover.webp",
    "/articles/qma-drive-overheating-oh-cover.webp",
    "/articles/qma-drive-speed-deviation-sd-cover.webp",
    "/articles/qma-drive-undervoltage-uv-cover.webp",
    "/articles/qma-drive-overvoltage-ov-cover.webp",
    "/articles/qma-drive-phase-loss-pl-cover.webp",
}
ARTICLE_IMAGE_MANIFEST = json.loads(
    Path(__file__).with_name("article_image_manifest.json").read_text(encoding="utf-8")
)


def article_image_path(record):
    """Return this article's individually assigned, locally hosted photo."""
    return ARTICLE_IMAGE_MANIFEST[record["slug"]]["path"]

SERVICES = [
    {"slug": "elevator-inverter-repair", "category": "elevator",
     "title_fa": "تعمیر اینورتر آسانسور", "title_en": "Elevator Inverter Repair",
     "summary_fa": "عیب‌یابی و تعمیر اینورتر آسانسور با بررسی برد قدرت و کنترل، انکودر، ترمز و خطاهای حرکتی؛ اعلام هزینه و زمان پیش از شروع تعمیر.",
     "summary_en": "Elevator-drive diagnostics and repair, including power and control boards, encoder, brake and motion faults—with an estimate before work begins.",
     "body_fa": ELEVATOR_SERVICE_BODY_FA,
     "body_en": ELEVATOR_SERVICE_BODY_EN,
     "seo_title_fa": "تعمیر اینورتر آسانسور و درایو | الکتروگلد", "seo_title_en": "Elevator Inverter Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر اینورتر آسانسور؛ بررسی برد قدرت و کنترل، انکودر و ترمز، اعلام هزینه پیش از تعمیر و تست عملکرد پس از کار.",
     "seo_description_en": "Elevator inverter repair with power, control, encoder and brake diagnostics, a clear estimate before work, and functional testing after repair.",
     "focus_keyword_fa": "تعمیر اینورتر آسانسور", "focus_keyword_en": "elevator inverter repair",
     "image_alt_fa": "درایو آسانسور برای عیب‌یابی و تعمیر", "image_alt_en": "Elevator drive prepared for diagnostics and repair",
     "image_query": "elevator control panel inverter repair"},
    {"slug": "industrial-inverter-repair", "category": "industrial",
     "title_fa": "تعمیر درایو صنعتی", "title_en": "Industrial Drive Repair",
     "summary_fa": "عیب‌یابی و تعمیر درایو صنعتی (VFD) با بررسی بخش قدرت، کنترل، خطاهای حفاظتی و ارتباطی؛ برآورد هزینه و زمان پیش از شروع تعمیر.",
     "summary_en": "Industrial VFD diagnostics and repair covering power, control, protection and communication faults—with a cost and time estimate before work begins.",
     "body_fa": INDUSTRIAL_SERVICE_BODY_FA,
     "body_en": INDUSTRIAL_SERVICE_BODY_EN,
     "seo_title_fa": "تعمیر درایو صنعتی و اینورتر VFD | الکتروگلد", "seo_title_en": "Industrial VFD Repair | ElectroGold",
     "seo_description_fa": "تعمیر درایو صنعتی و اینورتر VFD با بررسی برد قدرت، کنترل و خطاهای حفاظتی؛ برآورد هزینه پیش از شروع و تست عملکرد پس از تعمیر.",
     "seo_description_en": "Industrial VFD repair with power-stage, control and protection diagnostics, an estimate before work, and functional testing after repair.",
     "focus_keyword_fa": "تعمیر درایو صنعتی", "focus_keyword_en": "industrial drive repair",
     "image_alt_fa": "درایو صنعتی برای بررسی و تعمیر", "image_alt_en": "Industrial drive under inspection",
     "image_query": "industrial variable frequency drive factory"},
    {"slug": "solar-inverter-repair", "category": "solar",
     "title_fa": "تعمیر اینورتر خورشیدی و سانورتر", "title_en": "Solar Inverter & Sanverter Repair",
     "summary_fa": "عیب‌یابی و تعمیر اینورتر خورشیدی و سانورتر با بررسی MPPT، ورودی پنل، خروجی AC و ارتباطات؛ اعلام برآورد پس از بررسی دستگاه.",
     "summary_en": "Solar-inverter and sanverter diagnostics covering MPPT, PV input, AC output and communications—with an estimate after inspection.",
     "body_fa": SOLAR_SERVICE_BODY_FA,
     "body_en": SOLAR_SERVICE_BODY_EN,
     "seo_title_fa": "تعمیر سانورتر و اینورتر خورشیدی | الکتروگلد", "seo_title_en": "Solar Inverter Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر اینورتر خورشیدی و سانورتر؛ بررسی MPPT، ورودی پنل، خروجی AC و ارتباطات، با برآورد هزینه پیش از شروع تعمیر.",
     "seo_description_en": "Solar inverter and sanverter repair with MPPT, PV input, AC output and communication diagnostics, plus an estimate before work begins.",
     "focus_keyword_fa": "تعمیر اینورتر خورشیدی", "focus_keyword_en": "solar inverter repair",
     "image_alt_fa": "اینورتر خورشیدی در سامانهٔ برق خورشیدی", "image_alt_en": "Solar inverter in a photovoltaic system",
     "image_query": "solar inverter installation panels"},
]

BRANDS = [
    {"slug": "yaskawa", "category": "elevator", "name_fa": "یاسکاوا", "name_en": "Yaskawa",
     "description_fa": "عیب‌یابی و تعمیر تخصصی درایوهای آسانسوری و صنعتی یاسکاوا (YASKAWA)", "description_en": "Yaskawa elevator and industrial inverter repair.",
     "content_fa": "پشتیبانی کامل درایوهای یاسکاوا.", "content_en": "Full support for Yaskawa drives.",
     "seo_title_fa": "تعمیر اینورتر یاسکاوا | الکتروگلد", "seo_title_en": "Yaskawa Inverter Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر اینورتر یاسکاوا.", "seo_description_en": "Yaskawa inverter diagnostics and repair.",
     "image_query": "yaskawa inverter drive", "services": ["elevator-inverter-repair", "industrial-inverter-repair"]},
    {"slug": "monarch", "category": "elevator", "name_fa": "مونارک", "name_en": "Monarch",
     "description_fa": "تعمیر اینورتر مونارک آسانسور.", "description_en": "Monarch elevator inverter repair.",
     "content_fa": "تعمیر کنترلرهای مونارک.", "content_en": "Monarch controller repair.",
     "seo_title_fa": "تعمیر اینورتر مونارک | الکتروگلد", "seo_title_en": "Monarch Inverter Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر مونارک.", "seo_description_en": "Monarch diagnostics and repair.",
     "image_query": "elevator inverter controller cabinet", "services": ["elevator-inverter-repair"]},
    {"slug": "hpmont", "category": "elevator", "name_fa": "اچ‌پی‌مونت", "name_en": "HPMont",
     "description_fa": "تعمیر اینورتر اچ‌پی‌مونت.", "description_en": "HPMont inverter repair.",
     "content_fa": "پشتیبانی درایوهای HPMont.", "content_en": "HPMont drive support.",
     "seo_title_fa": "تعمیر اینورتر اچ‌پی‌مونت | الکتروگلد", "seo_title_en": "HPMont Inverter Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر اچ‌پی‌مونت.", "seo_description_en": "HPMont diagnostics and repair.",
     "image_query": "elevator machine room equipment", "services": ["elevator-inverter-repair"]},
     {"slug": "delta", "category": "industrial", "name_fa": "دلتا", "name_en": "Delta",
      "description_fa": "عیب‌یابی و تعمیر تخصصی انواع اینورتر و درایو دلتا (Delta VFD).", "description_en": "Specialist diagnostics and repair for Delta inverters and drives (Delta VFD).",
     "content_fa": "تعمیر درایوهای دلتا.", "content_en": "Delta drive repair.",
     "seo_title_fa": "تعمیر اینورتر دلتا | الکتروگلد", "seo_title_en": "Delta Inverter Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر دلتا.", "seo_description_en": "Delta diagnostics and repair.",
      "image_query": "delta industrial drive panel", "services": ["elevator-inverter-repair", "industrial-inverter-repair"]},
    {"slug": "inovance", "category": "industrial", "name_fa": "اینوونس", "name_en": "Inovance",
     "description_fa": "تعمیر درایوهای صنعتی و آسانسوری اینوونس.", "description_en": "Inovance industrial and elevator drive repair.",
     "content_fa": "پشتیبانی فنی درایوهای Inovance در کاربردهای صنعتی و آسانسوری.", "content_en": "Technical support for Inovance drives in industrial and elevator applications.",
     "seo_title_fa": "تعمیر اینورتر اینوونس | الکتروگلد", "seo_title_en": "Inovance Inverter Repair | ElectroGold",
      "seo_description_fa": "عیب‌یابی و تعمیر درایوهای صنعتی و آسانسوری اینوونس.", "seo_description_en": "Diagnostics and repair for Inovance industrial and elevator drives.",
      "image_query": "industrial automation control panel", "services": ["industrial-inverter-repair", "elevator-inverter-repair"]},
    {"slug": "growatt", "category": "solar", "name_fa": "گرووات", "name_en": "Growatt",
     "description_fa": "تعمیر سانورتر گرووات.", "description_en": "Growatt solar inverter repair.",
     "content_fa": "سرویس سانورترهای Growatt.", "content_en": "Growatt inverter service.",
     "seo_title_fa": "تعمیر سانورتر گرووات | الکتروگلد", "seo_title_en": "Growatt Inverter Repair | ElectroGold",
      "seo_description_fa": "عیب‌یابی و تعمیر گرووات.", "seo_description_en": "Growatt diagnostics and repair.",
      "image_query": "growatt solar inverter wall", "services": ["solar-inverter-repair"]},
     {"slug": "siemens", "category": "elevator", "name_fa": "زیمنس", "name_en": "Siemens",
      "description_fa": "عیب‌یابی و تعمیر تخصصی انواع اینورتر و درایو زیمنس (SINAMICS و MICROMASTER).", "description_en": "Specialist diagnostics and repair for Siemens SINAMICS and MICROMASTER drives.",
     "content_fa": "عیب‌یابی خطاهای درایو و تعمیر بردهای قدرت و کنترل زیمنس.", "content_en": "Diagnosis of Siemens drive faults and repair of power and control boards.",
     "seo_title_fa": "تعمیر درایو زیمنس | الکتروگلد", "seo_title_en": "Siemens Drive Repair | ElectroGold",
      "seo_description_fa": "خدمات عیب‌یابی و تعمیر درایوهای زیمنس برای آسانسور و صنعت.", "seo_description_en": "Diagnostics and repair for Siemens elevator and industrial drives.",
      "image_query": "Siemens elevator inverter drive", "services": ["elevator-inverter-repair", "industrial-inverter-repair"]},
    {"slug": "schneider", "category": "industrial", "name_fa": "اشنایدر", "name_en": "Schneider",
      "description_fa": "خدمات عیب‌یابی و تعمیر درایوهای اشنایدر در کاربردهای صنعتی.", "description_en": "Diagnostics and repair for Schneider drives in industrial applications.",
      "content_fa": "پشتیبانی فنی درایوهای اشنایدر و تعمیر بردهای قدرت و کنترل.", "content_en": "Technical support for Schneider drives and repair of power and control boards.",
      "seo_title_fa": "تعمیر درایو اشنایدر | الکتروگلد", "seo_title_en": "Schneider Drive Repair | ElectroGold",
      "seo_description_fa": "عیب‌یابی خطاها و تعمیر تخصصی درایوهای اشنایدر.", "seo_description_en": "Fault diagnosis and specialist repair for Schneider drives.",
      "image_query": "Schneider Altivar industrial drive", "services": ["industrial-inverter-repair"]},
    {"slug": "ls", "category": "elevator", "name_fa": "ال‌اس", "name_en": "LS",
     "description_fa": "خدمات عیب‌یابی و تعمیر درایوهای ال‌اس.", "description_en": "LS drive diagnostics and repair services.",
     "content_fa": "پشتیبانی فنی و تعمیر درایوهای ال‌اس در کاربردهای آسانسوری.", "content_en": "Technical support and repair for LS drives in elevator applications.",
     "seo_title_fa": "تعمیر درایو ال‌اس | الکتروگلد", "seo_title_en": "LS Drive Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر تخصصی درایوهای آسانسوری ال‌اس.", "seo_description_en": "Specialist diagnostics and repair for LS elevator drives.",
     "image_query": "LS elevator inverter drive", "services": ["elevator-inverter-repair"]},
    {"slug": "fuji", "category": "elevator", "name_fa": "فوجی", "name_en": "Fuji Electric",
     "description_fa": "خدمات تخصصی درایوهای فوجی برای کاربردهای آسانسوری.", "description_en": "Specialist Fuji drive services for elevator applications.",
     "content_fa": "عیب‌یابی و تعمیر درایوهای فوجی و بررسی مدارات قدرت و کنترل.", "content_en": "Fuji drive diagnostics and repair, including power and control circuit checks.",
     "seo_title_fa": "تعمیر درایو فوجی | الکتروگلد", "seo_title_en": "Fuji Drive Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی و تعمیر درایوهای فوجی در سیستم‌های آسانسوری.", "seo_description_en": "Diagnostics and repair for Fuji drives used in elevator systems.",
     "image_query": "Fuji Electric elevator inverter", "services": ["elevator-inverter-repair"]},
    {"slug": "danfoss", "category": "elevator", "name_fa": "دانفوس", "name_en": "Danfoss",
     "description_fa": "پشتیبانی و تعمیر درایوهای دانفوس برای آسانسور و صنعت.", "description_en": "Danfoss drive support and repair for elevator and industrial applications.",
     "content_fa": "عیب‌یابی تخصصی و تعمیر بردهای کنترل و قدرت درایو دانفوس.", "content_en": "Specialist diagnostics and repair for Danfoss drive control and power boards.",
     "seo_title_fa": "تعمیر درایو دانفوس | الکتروگلد", "seo_title_en": "Danfoss Drive Repair | ElectroGold",
     "seo_description_fa": "خدمات تعمیر و عیب‌یابی درایوهای دانفوس در کاربردهای آسانسوری.", "seo_description_en": "Danfoss drive diagnostics and repair for elevator applications.",
     "image_query": "Danfoss elevator drive inverter", "services": ["elevator-inverter-repair"]},
    {"slug": "abb", "category": "elevator", "name_fa": "ای‌بی‌بی", "name_en": "ABB",
     "description_fa": "خدمات عیب‌یابی و تعمیر درایوهای ای‌بی‌بی.", "description_en": "ABB drive diagnostics and repair services.",
     "content_fa": "بررسی و تعمیر تخصصی مدارات قدرت و کنترل درایوهای ABB.", "content_en": "Specialist inspection and repair of ABB drive power and control circuits.",
     "seo_title_fa": "تعمیر درایو ABB | الکتروگلد", "seo_title_en": "ABB Drive Repair | ElectroGold",
     "seo_description_fa": "عیب‌یابی درایوهای ای‌بی‌بی در سیستم‌های آسانسوری، صنعتی و خورشیدی.", "seo_description_en": "ABB drive diagnostics for elevator, industrial and solar systems.",
      "image_query": "ABB elevator inverter drive", "services": ["elevator-inverter-repair", "industrial-inverter-repair", "solar-inverter-repair"]},
    {"slug": "kyuma", "category": "elevator", "name_fa": "QMA", "name_en": "QMA",
     "description_fa": "خدمات تعمیر و پشتیبانی درایوهای QMA.", "description_en": "Repair and technical support for QMA drives.",
     "content_fa": "عیب‌یابی و تعمیر درایوهای QMA در کاربردهای آسانسوری.", "content_en": "Diagnostics and repair for QMA drives in elevator applications.",
     "seo_title_fa": "تعمیر درایو QMA | الکتروگلد", "seo_title_en": "QMA Drive Repair | ElectroGold",
      "seo_description_fa": "خدمات فنی و عیب‌یابی درایوهای QMA.", "seo_description_en": "Technical service and diagnostics for QMA drives.",
      "image_query": "QMA elevator drive inverter", "services": ["elevator-inverter-repair"]},
     {"slug": "solarx", "category": "solar", "name_fa": "سولاکس", "name_en": "SolaX Power",
       "description_fa": "عیب‌یابی و خدمات اینورترهای خورشیدی سولاکس (SolaX Power).", "description_en": "SolaX Power solar-inverter diagnostics and service.",
       "content_fa": "پشتیبانی فنی و عیب‌یابی اینورترهای خورشیدی سولاکس.", "content_en": "Technical support and diagnostics for SolaX Power solar inverters.",
       "seo_title_fa": "تعمیر اینورتر سولاکس | الکتروگلد", "seo_title_en": "SolaX Power Inverter Service | ElectroGold",
       "seo_description_fa": "خدمات فنی و عیب‌یابی اینورترهای خورشیدی SolaX Power.", "seo_description_en": "Technical service and troubleshooting for SolaX Power solar inverters.",
       "image_query": "SolaX Power solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "voltronic", "category": "solar", "name_fa": "ولت‌رونیک", "name_en": "Voltronic",
      "description_fa": "خدمات و عیب‌یابی سانورترهای ولت‌رونیک.", "description_en": "Voltronic inverter service and diagnostics.",
      "content_fa": "پشتیبانی فنی سانورترها و اینورترهای خورشیدی ولت‌رونیک.", "content_en": "Technical support for Voltronic solar inverters and inverter-chargers.",
      "seo_title_fa": "تعمیر سانورتر ولت‌رونیک | الکتروگلد", "seo_title_en": "Voltronic Inverter Service | ElectroGold",
      "seo_description_fa": "عیب‌یابی و خدمات تعمیر سانورترهای ولت‌رونیک.", "seo_description_en": "Diagnostics and repair service for Voltronic inverters.",
      "image_query": "Voltronic solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "sma", "category": "solar", "name_fa": "اس‌ام‌ای", "name_en": "SMA",
      "description_fa": "عیب‌یابی و خدمات اینورترهای خورشیدی SMA.", "description_en": "SMA solar-inverter diagnostics and service.",
      "content_fa": "پشتیبانی فنی و تعمیر اینورترهای خورشیدی اس‌ام‌ای.", "content_en": "Technical support and repair for SMA solar inverters.",
      "seo_title_fa": "تعمیر اینورتر خورشیدی SMA | الکتروگلد", "seo_title_en": "SMA Solar Inverter Service | ElectroGold",
      "seo_description_fa": "خدمات عیب‌یابی و تعمیر اینورترهای خورشیدی اس‌ام‌ای.", "seo_description_en": "Diagnostics and repair services for SMA solar inverters.",
      "image_query": "SMA solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "fronius", "category": "solar", "name_fa": "فرونیوس", "name_en": "Fronius",
      "description_fa": "خدمات عیب‌یابی و تعمیر اینورترهای خورشیدی فرونیوس.", "description_en": "Fronius solar-inverter diagnostics and repair.",
      "content_fa": "پشتیبانی فنی اینورترهای فرونیوس و بررسی عملکرد سیستم خورشیدی.", "content_en": "Technical support for Fronius inverters and solar-system performance checks.",
      "seo_title_fa": "تعمیر اینورتر فرونیوس | الکتروگلد", "seo_title_en": "Fronius Inverter Service | ElectroGold",
      "seo_description_fa": "عیب‌یابی و تعمیر تخصصی اینورترهای خورشیدی فرونیوس.", "seo_description_en": "Specialist troubleshooting and repair for Fronius solar inverters.",
       "image_query": "Fronius solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "huawei", "category": "solar", "name_fa": "هوآوی", "name_en": "Huawei",
      "description_fa": "خدمات فنی و عیب‌یابی اینورترهای خورشیدی هوآوی.", "description_en": "Huawei solar-inverter technical service and diagnostics.",
      "content_fa": "پشتیبانی و عیب‌یابی اینورترهای خورشیدی هوآوی.", "content_en": "Support and diagnostics for Huawei solar inverters.",
      "seo_title_fa": "تعمیر اینورتر خورشیدی هوآوی | الکتروگلد", "seo_title_en": "Huawei Solar Inverter Service | ElectroGold",
      "seo_description_fa": "خدمات عیب‌یابی و تعمیر اینورترهای خورشیدی هوآوی.", "seo_description_en": "Diagnostics and repair services for Huawei solar inverters.",
      "image_query": "Huawei solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "sungrow", "category": "solar", "name_fa": "سانگرو", "name_en": "Sungrow",
      "description_fa": "خدمات تعمیر و نگهداری اینورترهای خورشیدی سانگرو.", "description_en": "Sungrow solar-inverter repair and maintenance.",
      "content_fa": "عیب‌یابی و پشتیبانی اینورترهای سانگرو و تجهیزات نیروگاه خورشیدی.", "content_en": "Diagnostics and support for Sungrow inverters and solar-plant equipment.",
      "seo_title_fa": "تعمیر اینورتر سانگرو | الکتروگلد", "seo_title_en": "Sungrow Inverter Service | ElectroGold",
      "seo_description_fa": "خدمات عیب‌یابی و تعمیر اینورترهای خورشیدی سانگرو.", "seo_description_en": "Diagnostics and repair services for Sungrow solar inverters.",
      "image_query": "Sungrow solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "goodwe", "category": "solar", "name_fa": "گودوی", "name_en": "GoodWe",
      "description_fa": "عیب‌یابی و خدمات اینورترهای خورشیدی گودوی.", "description_en": "GoodWe solar-inverter diagnostics and service.",
      "content_fa": "پشتیبانی فنی و تعمیر اینورترهای گودوی.", "content_en": "Technical support and repair for GoodWe inverters.",
      "seo_title_fa": "تعمیر اینورتر گودوی | الکتروگلد", "seo_title_en": "GoodWe Inverter Service | ElectroGold",
      "seo_description_fa": "خدمات تخصصی عیب‌یابی و تعمیر اینورترهای خورشیدی گودوی.", "seo_description_en": "Specialist diagnostics and repair for GoodWe solar inverters.",
      "image_query": "GoodWe solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "solis", "category": "solar", "name_fa": "سولیس", "name_en": "Solis",
      "description_fa": "خدمات عیب‌یابی و تعمیر اینورترهای خورشیدی سولیس.", "description_en": "Solis solar-inverter diagnostics and repair.",
      "content_fa": "پشتیبانی فنی و تعمیر سانورترها و اینورترهای سولیس.", "content_en": "Technical support and repair for Solis solar inverters.",
      "seo_title_fa": "تعمیر اینورتر سولیس | الکتروگلد", "seo_title_en": "Solis Inverter Service | ElectroGold",
      "seo_description_fa": "عیب‌یابی و خدمات تخصصی اینورترهای سولیس.", "seo_description_en": "Specialist troubleshooting and service for Solis inverters.",
      "image_query": "Solis solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "sofar", "category": "solar", "name_fa": "سوفار", "name_en": "Sofar",
      "description_fa": "خدمات فنی اینورترها و سانورترهای خورشیدی سوفار.", "description_en": "Technical service for Sofar solar inverters.",
      "content_fa": "عیب‌یابی و پشتیبانی اینورترهای خورشیدی سوفار.", "content_en": "Diagnostics and support for Sofar solar inverters.",
      "seo_title_fa": "تعمیر اینورتر سوفار | الکتروگلد", "seo_title_en": "Sofar Inverter Service | ElectroGold",
      "seo_description_fa": "خدمات عیب‌یابی و تعمیر اینورترهای خورشیدی سوفار.", "seo_description_en": "Diagnostics and repair services for Sofar solar inverters.",
      "image_query": "Sofar solar inverter", "services": ["solar-inverter-repair"]},
    {"slug": "must", "category": "solar", "name_fa": "ماست", "name_en": "MUST",
      "description_fa": "خدمات عیب‌یابی و تعمیر سانورترها و اینورترهای ماست.", "description_en": "MUST solar-inverter and inverter-charger diagnostics and repair.",
      "content_fa": "پشتیبانی فنی و تعمیر تجهیزات خورشیدی برند ماست.", "content_en": "Technical support and repair for MUST solar equipment.",
      "seo_title_fa": "تعمیر سانورتر ماست | الکتروگلد", "seo_title_en": "MUST Inverter Service | ElectroGold",
      "seo_description_fa": "عیب‌یابی و خدمات تخصصی سانورترها و اینورترهای ماست.", "seo_description_en": "Specialist diagnostics and service for MUST inverters.",
      "image_query": "MUST solar inverter", "services": ["solar-inverter-repair"]},
]
for brand in BRANDS:
    brand_name_fa = brand["name_fa"]
    brand_name_en = brand["name_en"]
    if brand["category"] == "elevator":
        brand["description_fa"] = (
            f"عیب‌یابی و تعمیر درایو آسانسوری {brand_name_fa} با بررسی خطا و تست پس از تعمیر."
        )
        brand["description_en"] = (
            f"Elevator-drive repair for {brand_name_en}, with fault diagnosis and post-repair testing."
        )
        brand["content_fa"] = (
            f"در تعمیر درایو آسانسوری {brand_name_fa}، کد خطا، شرایط توقف یا حرکت نامنظم و اتصالات بررسی می‌شود. "
            "سپس بخش‌های قدرت و کنترل متناسب با مدل عیب‌یابی می‌شوند و عملکرد درایو پیش از تحویل تست می‌شود."
        )
        brand["content_en"] = (
            f"{brand_name_en} elevator-drive repair starts with the fault code, operating symptoms and wiring checks. "
            "The power and control sections are diagnosed for the specific model, then the drive is tested before return."
        )
    elif brand["category"] == "solar":
        brand["description_fa"] = (
            f"عیب‌یابی و تعمیر اینورتر خورشیدی {brand_name_fa} با بررسی ورودی و خروجی و تست نهایی."
        )
        brand["description_en"] = (
            f"Solar-inverter repair for {brand_name_en}, with input/output diagnosis and final testing."
        )
        brand["content_fa"] = (
            f"برای تعمیر اینورتر خورشیدی {brand_name_fa}، خطاها، ورودی DC، خروجی AC و علائم افت تولید بررسی می‌شود. "
            "سپس مدارهای قدرت، کنترل و حفاظت متناسب با مدل عیب‌یابی شده و عملکرد دستگاه دوباره آزمایش می‌شود."
        )
        brand["content_en"] = (
            f"{brand_name_en} solar-inverter repair includes checking fault codes, DC input, AC output and production issues. "
            "Power, control and protection circuits are diagnosed for the model, followed by a functional test."
        )
    else:
        brand["description_fa"] = (
            f"تعمیر درایو صنعتی {brand_name_fa} با بررسی برد قدرت و کنترل و تست عملکرد."
        )
        brand["description_en"] = (
            f"Industrial-drive repair for {brand_name_en}, including power/control checks and functional testing."
        )
        brand["content_fa"] = (
            f"در تعمیر درایو صنعتی {brand_name_fa}، کد خطا، شرایط کاری و اتصالات موتور بررسی می‌شود. "
            "بردهای قدرت و کنترل و در صورت نیاز پارامترها یا ارتباطات دستگاه عیب‌یابی می‌شوند؛ سپس عملکرد درایو تست می‌شود."
        )
        brand["content_en"] = (
            f"{brand_name_en} industrial-drive repair starts with fault codes, operating conditions and motor connections. "
            "Power and control boards, and when needed parameters or communications, are checked before functional testing."
        )

next(brand for brand in BRANDS if brand["slug"] == "siemens")["description_fa"] = (
    "عیب‌یابی و تعمیر تخصصی انواع اینورتر و درایو زیمنس (SINAMICS و MICROMASTER)."
)
next(brand for brand in BRANDS if brand["slug"] == "siemens")["description_en"] = (
    "Specialist diagnostics and repair for Siemens SINAMICS and MICROMASTER drives."
)
next(brand for brand in BRANDS if brand["slug"] == "delta")["description_fa"] = (
    "عیب‌یابی و تعمیر تخصصی انواع اینورتر و درایو دلتا (Delta VFD)."
)
next(brand for brand in BRANDS if brand["slug"] == "delta")["description_en"] = (
    "Specialist diagnostics and repair for Delta inverters and drives (Delta VFD)."
)
next(brand for brand in BRANDS if brand["slug"] == "yaskawa")["description_fa"] = (
    "عیب‌یابی و تعمیر تخصصی درایوهای آسانسوری و صنعتی یاسکاوا (YASKAWA)"
)

BRAND_PAGE_GUIDES = {
    "siemens": {
        "intro_fa": "مدل و سری درایو روی نوع کاربرد و شیوهٔ عیب‌یابی اثر دارد. این فهرست، مدل‌های رایج و نمونه‌ای از خطاهای گزارش‌شده برای هر سری را خلاصه می‌کند.",
        "intro_en": "The drive series affects its application and diagnosis. This guide summarizes common models and example faults reported for each family.",
        "models_fa": [
            ("SINAMICS V20", "کاربری عمومی؛ فن، پمپ و نوار نقاله", "اقتصادی و پرکاربرد"),
            ("SINAMICS G120", "اتوماسیون صنعتی و کنترل دقیق", "رایج، به‌ویژه در توان‌های بالاتر"),
            ("SINAMICS G120C", "مدل فشرده با کاربردهای نزدیک به G120", "محبوب در پروژه‌های اتوماسیون"),
            ("SINAMICS S120", "سروو و سامانه‌های چندمحوره", "تخصصی و مناسب پروژه‌های پیشرفته"),
            ("MICROMASTER 440", "کاربری عمومی، نسل قدیمی", "هنوز در برخی خطوط تولید فعال است"),
            ("MICROMASTER 420", "کاربری ساده و اقتصادی، نسل قدیمی", "قطعات آن محدودتر است"),
            ("MICROMASTER 430", "فن و پمپ در کاربردهای تأسیساتی", "خانوادهٔ قدیمی برای بارهای متغیر"),
        ],
        "models_en": [
            ("SINAMICS V20", "General use: fans, pumps and conveyors", "Economical and widely used"),
            ("SINAMICS G120", "Industrial automation and precise control", "Common, including higher-power applications"),
            ("SINAMICS G120C", "Compact drive for applications similar to G120", "Popular in automation projects"),
            ("SINAMICS S120", "Servo and multi-axis systems", "Specialist drive for advanced projects"),
            ("MICROMASTER 440", "General-purpose, older generation", "Still active in some production lines"),
            ("MICROMASTER 420", "Simple, economical, older generation", "Parts may be less available"),
            ("MICROMASTER 430", "Fans and pumps in building services", "Older family for variable-torque loads"),
        ],
        "faults_fa": [
            ("SINAMICS V20", "F0001 · اضافه‌جریان", "اتصال کوتاه خروجی یا شتاب‌گیری بسیار سریع", "بررسی موتور و کابل؛ ارزیابی IGBT در تعمیرگاه", "siemens-drive-f0001-instantaneous-overcurrent"),
            ("SINAMICS G120", "F0002 · اضافه‌ولتاژ", "انرژی برگشتی موتور یا بالا بودن ولتاژ ورودی", "بررسی مقاومت ترمز و زمان کاهش سرعت", "siemens-drive-f0002-dc-bus-overvoltage"),
            ("SINAMICS G120C", "F0003 · افت ولتاژ", "نوسان شبکه یا قطع یکی از فازهای ورودی", "بررسی ورودی و خازن‌های لینک DC", "siemens-drive-f0003-undervoltage"),
            ("SINAMICS S120", "F0004 · دمای بالای درایو", "خرابی فن، انسداد هوا یا دمای محیط بالا", "بررسی فن، هیت‌سینک و تهویه تابلو", "siemens-drive-f0004-heatsink-overtemperature"),
            ("MICROMASTER 440", "F0011 · دمای بالای موتور", "اضافه‌بار یا پارامتر نادرست موتور", "بررسی جریان و سنسور دمای PTC/KTY", "siemens-drive-f0011-motor-overtemperature"),
            ("MICROMASTER 420", "F0022 · خطای ماژول قدرت", "احتمال خرابی داخلی ماژول قدرت", "بررسی تخصصی IGBT و برد گیت‌درایو؛ مقالهٔ اختصاصی موجود نیست", None),
            ("V20 / MICROMASTER 440", "F0012 · خطای مدل‌وابسته", "در V20 اضافه‌بار درایو؛ در MM440 قطع سیگنال حسگر دمای هیت‌سینک", "ابتدا مدل دقیق را مشخص و حفاظت/حسگر مربوط را طبق راهنما بررسی کنید", "siemens-drive-f0012-model-specific-fault"),
            ("MICROMASTER 440 / SINAMICS V20", "F0015 / F90 · خطای مدل‌وابسته", "F0015 در MM440 می‌تواند قطع سیگنال حسگر دمای موتور و F90 در V20 ناپایداری مرجع جریان باشد", "مدل، حسگر، اتصالات و سیگنال مرجع را طبق منوال همان سری تطبیق دهید", "siemens-drive-f0015-f90-code-meaning"),
            ("مدل‌های وابسته", "F0020 · قطع فاز ورودی", "قطع یا عدم‌تعادل فازهای تغذیه", "بررسی ایمن ورودی، فیوزها و کنتاکتور؛ مقالهٔ موجود", "siemens-drive-f0020-input-phase-loss"),
            ("مدل‌های وابسته", "F0021 · قطع فاز خروجی", "اختلال در فاز خروجی بین درایو و موتور", "بررسی کابل و موتور؛ مقالهٔ موجود", "siemens-drive-f0021-output-phase-loss"),
            ("MM440 / G120 و مدل‌های وابسته", "F0085 · خطای خارجی", "فعال‌شدن ورودی خطای خارجی از کنترلر یا مدار ایمنی", "ردیابی ورودی و منطق فرمان طبق مدل؛ مقالهٔ موجود", "siemens-drive-f0085-external-fault"),
        ],
        "faults_en": [
            ("SINAMICS V20", "F0001 · Overcurrent", "Output short circuit or very fast acceleration", "Check motor and cable; assess IGBTs in the workshop", "siemens-drive-f0001-instantaneous-overcurrent"),
            ("SINAMICS G120", "F0002 · Overvoltage", "Regenerative motor energy or high input voltage", "Check braking resistor and deceleration time", "siemens-drive-f0002-dc-bus-overvoltage"),
            ("SINAMICS G120C", "F0003 · Undervoltage", "Supply fluctuation or a missing input phase", "Check input supply and DC-link capacitors", "siemens-drive-f0003-undervoltage"),
            ("SINAMICS S120", "F0004 · Drive overtemperature", "Fan failure, blocked airflow or high ambient temperature", "Inspect fan, heatsink and cabinet ventilation", "siemens-drive-f0004-heatsink-overtemperature"),
            ("MICROMASTER 440", "F0011 · Motor overtemperature", "Overload or incorrect motor parameters", "Check current and PTC/KTY temperature sensing", "siemens-drive-f0011-motor-overtemperature"),
            ("MICROMASTER 420", "F0022 · Power module fault", "Possible internal power-module fault", "Workshop assessment of IGBTs and gate-drive board; no dedicated article yet", None),
            ("V20 / MICROMASTER 440", "F0012 · Model-dependent fault", "Inverter overload on V20; heatsink temperature-sensor signal loss on MM440", "Identify the exact model and follow its protection/sensor guidance", "siemens-drive-f0012-model-specific-fault"),
            ("MICROMASTER 440 / SINAMICS V20", "F0015 / F90 · Model-dependent fault", "F0015 may be motor temperature-sensor signal loss on MM440; F90 may be current-reference instability on V20", "Match the model, sensor, connections and reference signal to its manual", "siemens-drive-f0015-f90-code-meaning"),
            ("Model-dependent", "F0020 · Input phase loss", "Missing or unbalanced supply phase", "Safely assess input, fuses and contactor; article available", "siemens-drive-f0020-input-phase-loss"),
            ("Model-dependent", "F0021 · Output phase loss", "Fault in a drive-to-motor output phase", "Check motor cable and motor; article available", "siemens-drive-f0021-output-phase-loss"),
            ("MM440 / G120 and related models", "F0085 · External fault", "External controller or safety input has activated a fault", "Trace the configured input and command logic for that model; article available", "siemens-drive-f0085-external-fault"),
        ],
    },
    "delta": {
        "intro_fa": "مدل‌های دلتا از درایوهای عمومی تا سری‌های سنگین و آسانسوری را شامل می‌شوند. کدهای زیر را با مدل دقیق دستگاه و منوال همان سری تطبیق دهید.",
        "intro_en": "Delta offers general-purpose, heavy-duty and elevator drive families. Match each code below to the exact drive model and its manual.",
        "models_fa": [
            ("VFD-EL", "عمومی و سبک؛ موتورهای کوچک", "اقتصادی و پرفروش برای کاربردهای ساده"),
            ("VFD-L", "کاربری عمومی سبک", "خانوادهٔ قدیمی و کامپکت"),
            ("VFD-MS300", "عمومی پیشرفته با کنترل برداری", "سری مدرن و پرکاربرد"),
            ("MH300", "ماشین‌آلات صنعتی", "کنترل برداری و امکانات کاربردی متنوع"),
            ("VFD-M", "عمومی، نسل قدیمی", "در دستگاه‌های قدیمی فراوان است"),
            ("C2000 Plus", "صنعت سنگین و گشتاور بالا", "درایو برداری با کاربری صنعتی پیشرفته"),
            ("VFD-C2000", "سنگین و گشتاور بالا", "مناسب محیط‌های صنعتی سخت"),
            ("VFD-B", "سنگین، نسل قدیمی", "در برخی تجهیزات قدیمی فعال است"),
            ("VFD-F", "کاربری صنعتی عمومی", "خانوادهٔ باسابقه برای خطوط تولید"),
            ("VFD-VL", "تخصصی آسانسور", "سری مرتبط با کاربردهای آسانسوری"),
            ("VFD-ED", "آسانسور و کنترل موقعیت", "سری تخصصی برای کنترل حرکت و فیدبک"),
        ],
        "models_en": [
            ("VFD-EL", "Light-duty general use; small motors", "Economical for basic applications"),
            ("VFD-L", "Light-duty general purpose", "Older compact family"),
            ("VFD-MS300", "Advanced general-purpose vector control", "Modern, widely used family"),
            ("MH300", "Industrial machinery", "Vector control with varied application functions"),
            ("VFD-M", "General purpose, older generation", "Common in legacy equipment"),
            ("C2000 Plus", "Heavy industry and high torque", "Advanced industrial vector drive"),
            ("VFD-C2000", "Heavy-duty, high torque", "For demanding industrial environments"),
            ("VFD-B", "Heavy-duty, older generation", "Still found in some older equipment"),
            ("VFD-F", "General industrial use", "Established family for production lines"),
            ("VFD-VL", "Elevator-specific applications", "Elevator drive family"),
            ("VFD-ED", "Elevators and position control", "Specialist motion and feedback control family"),
        ],
        "faults_fa": [
            ("VFD-EL", "OC · اضافه‌جریان", "اتصال کوتاه خروجی یا خرابی IGBT", "بررسی موتور و کابل و تست بخش قدرت", None),
            ("VFD-MS300", "OV · اضافه‌ولتاژ", "انرژی برگشتی موتور هنگام توقف سریع", "بررسی مقاومت ترمز و زمان توقف", "delta-inverter-ov-overvoltage-error-analysis"),
            ("VFD-M", "LV · افت ولتاژ", "نوسان شبکه یا افت ظرفیت خازن‌های لینک DC", "اندازه‌گیری ورودی و ارزیابی خازن‌ها؛ کد مقالهٔ موجود متفاوت است", None),
            ("VFD-C2000", "OH / OH1 · دمای بالا", "فن، هیت‌سینک یا سنسور دما", "بررسی تهویه و سرویس خنک‌کننده؛ راهنمای OH در دسترس است", "delta-inverter-oh-overheat"),
            ("VFD-B", "OL · اضافه‌بار درایو", "تنظیم نادرست موتور یا گشتاور بالا", "بررسی جریان نامی موتور و تنظیمات حفاظت", "delta-inverter-ol-overload"),
            ("VFD-B", "OL1 · اضافه‌بار موتور", "بار مکانیکی یا جریان موتور بالاتر از حد", "بررسی بار و اطلاعات پلاک موتور", "delta-inverter-ol1-motor-overload"),
            ("VFD-VL", "GF · اتصال زمین", "نشتی از سیم‌پیچ موتور یا کابل خروجی", "بررسی ایمن عایق موتور و کابل", "delta-inverter-gf-ground-fault"),
            ("مدل‌های وابسته", "EF · خطای خارجی", "فعال‌شدن ورودی دیجیتال خطای بیرونی یا مدار ایمنی", "بررسی فرمان، PLC و تجهیزات حفاظتی؛ مقالهٔ موجود", "delta-inverter-ef-external-fault"),
            ("مدل‌های وابسته", "OrP · قطع فاز خروجی", "اختلال در فاز خروجی یا مسیر موتور", "بررسی ایمن ترمینال، کابل و موتور؛ مقالهٔ موجود", "delta-inverter-orp-output-phase-loss"),
            ("مدل‌های وابسته", "PHL · فقدان فاز", "قطع یا عدم‌تعادل فاز در ورودی یا خروجی، بسته به مدل", "تطبیق با منوال و بررسی زنجیرهٔ تغذیه؛ مقالهٔ موجود", "delta-inverter-phl-phase-loss"),
            ("مدل‌های وابسته", "uV · افت ولتاژ لینک DC", "افت تغذیه یا کاهش ولتاژ باس DC", "بررسی برق ورودی و اجزای مربوط طبق مدل؛ مقالهٔ موجود", "delta-inverter-uv-undervoltage"),
        ],
        "faults_en": [
            ("VFD-EL", "OC · Overcurrent", "Output short circuit or IGBT fault", "Check motor, cable and power stage", None),
            ("VFD-MS300", "OV · Overvoltage", "Regenerative energy during rapid stopping", "Check braking resistor and deceleration time", "delta-inverter-ov-overvoltage-error-analysis"),
            ("VFD-M", "LV · Low voltage", "Supply fluctuation or aged DC-link capacitors", "Measure input and assess capacitors; the available article covers a different code", None),
            ("VFD-C2000", "OH / OH1 · Overheat", "Fan, heatsink or temperature sensor issue", "Check ventilation and cooling; OH guide available", "delta-inverter-oh-overheat"),
            ("VFD-B", "OL · Drive overload", "Incorrect motor settings or high torque demand", "Check motor rated current and protection settings", "delta-inverter-ol-overload"),
            ("VFD-B", "OL1 · Motor overload", "Mechanical load or motor current above limit", "Check load and motor nameplate data", "delta-inverter-ol1-motor-overload"),
            ("VFD-VL", "GF · Ground fault", "Leakage from motor winding or output cable", "Safely assess motor and cable insulation", "delta-inverter-gf-ground-fault"),
            ("Model-dependent", "EF · External fault", "External-fault digital input or safety circuit is active", "Check command, PLC and safety devices; article available", "delta-inverter-ef-external-fault"),
            ("Model-dependent", "OrP · Output phase loss", "Fault in an output phase or motor path", "Safely check terminals, cable and motor; article available", "delta-inverter-orp-output-phase-loss"),
            ("Model-dependent", "PHL · Phase loss", "Missing or unbalanced phase at input or output, depending on model", "Match to the manual and assess the supply path; article available", "delta-inverter-phl-phase-loss"),
            ("Model-dependent", "uV · DC-link undervoltage", "Supply drop or low DC-bus voltage", "Check input power and model-specific components; article available", "delta-inverter-uv-undervoltage"),
        ],
    },
    "schneider": {
        "intro_fa": "خانوادهٔ Altivar مدل‌های متنوعی برای کاربردهای عمومی، سنگین و آسانسوری دارد. این جدول، نمونهٔ مدل‌ها و خطاهای درج‌شده در فایل مرجع را کنار هم می‌آورد.",
        "intro_en": "Altivar includes general-purpose, heavy-duty and elevator applications. The tables pair example models with faults listed in the supplied reference.",
        "models_fa": [
            ("Altivar 12 (ATV12)", "ماشین‌آلات کوچک، فن و پمپ", "رایج در کاربردهای عمومی سبک"),
            ("Altivar 310 (ATV310)", "کاربری صنعتی عمومی", "اقتصادی و رایج در صنایع سبک و متوسط"),
            ("Altivar 312 (ATV312)", "کاربری صنعتی عمومی، نسل قدیمی‌تر", "هنوز در پروژه‌های قدیمی فعال است"),
            ("Altivar 71 (ATV71)", "کاربردهای سنگین", "در صنایع سنگین نیز استفاده شده"),
            ("Altivar 320 (ATV320)", "کنترل صنعتی پیشرفته", "کنترل گشتاور و سرعت"),
            ("Altivar 71 / 31", "آسانسور و بالابر در مدل‌های خاص", "محدودهٔ مدل دقیق باید بررسی شود"),
        ],
        "models_en": [
            ("Altivar 12 (ATV12)", "Small machines, fans and pumps", "Common in light-duty applications"),
            ("Altivar 310 (ATV310)", "General industrial use", "Economical for light and medium industry"),
            ("Altivar 312 (ATV312)", "General industrial, older generation", "Still active in legacy installations"),
            ("Altivar 71 (ATV71)", "Heavy-duty applications", "Also found in heavy industry"),
            ("Altivar 320 (ATV320)", "Advanced industrial control", "Torque and speed control"),
            ("Altivar 71 / 31", "Elevators and lifts in specific models", "Confirm the exact model range"),
        ],
        "faults_fa": [
            ("ATV12", "OCF · اضافه‌جریان", "اتصال کوتاه خروجی یا شتاب‌گیری سریع", "بررسی موتور و کابل و تست IGBT", "schneider-drive-ocf"),
            ("ATV310", "OSF · اضافه‌ولتاژ شبکه", "نوسان شبکه یا انرژی برگشتی موتور", "بررسی شبکه و تنظیمات ترمز", "schneider-drive-osf"),
            ("ATV312", "USF · افت ولتاژ", "قطع فاز ورودی یا افت شدید ولتاژ", "بررسی تغذیه، کنتاکتورها و خازن DC", "schneider-drive-usf"),
            ("ATV71", "OHF · دمای بالای درایو", "فن معیوب، محیط گرم یا اضافه‌بار", "بررسی فن، هیت‌سینک و شرایط نصب", "schneider-drive-ohf"),
            ("ATV320", "OLF · اضافه‌بار موتور", "تنظیم نامناسب جریان نامی موتور", "بررسی و تطبیق پارامتر ITH با پلاک موتور", "schneider-drive-olf"),
            ("ATV71 / 31 آسانسوری", "InF · خطای داخلی", "احتمال ایراد برد یا مدار منطقی", "ارزیابی تخصصی برد؛ مقالهٔ اختصاصی موجود نیست", None),
            ("Altivar، مدل وابسته", "LFF · افت فرکانس خروجی", "افت فرکانس خروجی زیر حد پیکربندی‌شده؛ احتمال بار یا فیدبک", "بررسی بار و تنظیمات کنترل؛ مقالهٔ موجود", "schneider-drive-lff"),
            ("Altivar، مدل وابسته", "SCF · اتصال کوتاه", "اتصال کوتاه در موتور، کابل یا طبقهٔ قدرت", "بررسی تخصصی مسیر خروجی و IGBT؛ مقالهٔ موجود", "schneider-drive-scf"),
            ("Altivar، مدل وابسته", "PHF · خطای فاز", "عدم‌تعادل یا قطع فاز در تغذیه/مدار قدرت", "تطبیق منوال و ارزیابی تغذیه و یکسوساز؛ مقالهٔ موجود", "schneider-drive-phf"),
            ("Altivar، مدل حلقه‌بسته", "SSF · خطای حسگر سرعت", "سیگنال فیدبک سرعت یا انکودر نامعتبر/قطع", "بررسی انکودر و مسیر سیگنال؛ مقالهٔ موجود", "schneider-drive-ssf"),
            ("Altivar، مدل وابسته", "THF · اختلال فرکانس بالا", "نویز یا ناپایداری کیفیت توان ورودی طبق محتوای فعلی", "بررسی کیفیت توان، ارت و فیلتر؛ مقالهٔ موجود", "schneider-drive-thf"),
        ],
        "faults_en": [
            ("ATV12", "OCF · Overcurrent", "Output short circuit or fast acceleration", "Check motor and cable; test IGBTs", "schneider-drive-ocf"),
            ("ATV310", "OSF · Mains overvoltage", "Grid fluctuation or regenerative motor energy", "Check supply and braking settings", "schneider-drive-osf"),
            ("ATV312", "USF · Undervoltage", "Input phase loss or severe voltage drop", "Check supply, contactors and DC capacitors", "schneider-drive-usf"),
            ("ATV71", "OHF · Drive overheat", "Fan fault, high ambient temperature or overload", "Check fan, heatsink and installation conditions", "schneider-drive-ohf"),
            ("ATV320", "OLF · Motor overload", "Incorrect motor rated-current setting", "Compare ITH with the motor nameplate", "schneider-drive-olf"),
            ("ATV71 / 31 elevator", "InF · Internal fault", "Possible board or logic-circuit fault", "Specialist board diagnosis; no dedicated article yet", None),
            ("Altivar, model-dependent", "LFF · Low-frequency fault", "Output frequency below its configured limit; load or feedback may be involved", "Check load and control settings; article available", "schneider-drive-lff"),
            ("Altivar, model-dependent", "SCF · Short-circuit fault", "Short circuit in motor, cable or power stage", "Specialist output-path and IGBT assessment; article available", "schneider-drive-scf"),
            ("Altivar, model-dependent", "PHF · Phase fault", "Phase imbalance or loss in supply/power circuit", "Match the manual and assess supply and rectifier; article available", "schneider-drive-phf"),
            ("Altivar, closed-loop model", "SSF · Speed-sensor fault", "Invalid or missing speed-feedback/encoder signal", "Check encoder and signal path; article available", "schneider-drive-ssf"),
            ("Altivar, model-dependent", "THF · High-frequency disturbance", "Input noise or power-quality instability, as described in current site content", "Check power quality, grounding and filter; article available", "schneider-drive-thf"),
        ],
    },
    "inovance": {
        "intro_fa": "در این صفحه، مدل‌های Goodrive ثبت‌شده برای Inovance در فایل مرجع، از GD10 و GD20 تا GD200A، GD350 و مدل‌های آسانسوری و پمپ خورشیدی، کنار هم آمده‌اند. کدهایی مانند OC1، OC2 و OC3 به وضعیت کاری متفاوت اشاره دارند؛ بنابراین ثبت مدل دقیق، کاربرد و زمان بروز خطا برای عیب‌یابی ضروری است.",
        "intro_en": "This Inovance page groups the Goodrive models listed for it in the supplied reference, from GD10 and GD20 to GD200A, GD350, elevator and solar-pump models. Codes such as OC1, OC2 and OC3 refer to different operating conditions, so the exact model, application and fault timing matter.",
        "models_fa": [
            ("Goodrive 10 (GD10)", "عمومی و سبک؛ فن، پمپ و بسته‌بندی", "۰٫۲ تا ۲٫۲ کیلووات؛ فشرده و اقتصادی"),
            ("Goodrive 20 (GD20)", "عمومی پیشرفته و کنترل برداری", "۰٫۴ تا ۱۱۰ کیلووات؛ پرکاربرد صنعتی"),
            ("Goodrive 200A (GD200A)", "عمومی سنگین", "۰٫۷۵ تا ۵۰۰ کیلووات؛ اضافه‌بارپذیری بالا"),
            ("Goodrive 350 (GD350)", "اتوماسیون و کنترل دقیق", "۱٫۵ تا ۶۳۰ کیلووات؛ قابلیت کارت‌های شبکه و انکودر"),
            ("GD300-01", "کمپرسور اسکرو", "کنترل حلقه‌بستهٔ فشار و دما"),
            ("CHV180 / GD300-19", "آسانسور و بالابر", "کنترل ترمز و پیش‌گشتاور"),
            ("GD100-PV / BPD", "پمپ خورشیدی", "MPPT و کار مستقیم با پنل"),
            ("CHE100 / CHF100A", "نسل قدیمی", "هنوز در برخی کارخانجات فعال است"),
        ],
        "models_en": [
            ("Goodrive 10 (GD10)", "Light-duty fans, pumps and packaging", "0.2–2.2 kW; compact and economical"),
            ("Goodrive 20 (GD20)", "Advanced general purpose, vector control", "0.4–110 kW; widely used in industry"),
            ("Goodrive 200A (GD200A)", "Heavy-duty general purpose", "0.75–500 kW; high overload capacity"),
            ("Goodrive 350 (GD350)", "Advanced automation and precise control", "1.5–630 kW; network and encoder options"),
            ("GD300-01", "Screw compressors", "Closed-loop pressure and temperature control"),
            ("CHV180 / GD300-19", "Elevators and lifts", "Brake control and pre-torque features"),
            ("GD100-PV / BPD", "Solar water pumps", "MPPT and direct PV operation"),
            ("CHE100 / CHF100A", "Legacy models", "Still operating in some factories"),
        ],
        "faults_fa": [
            ("Goodrive 10", "OUT1 / OUT2 / OUT3 · حفاظت IGBT", "اتصال کوتاه یا خطای زمین در خروجی", "بررسی ایمن کابل و موتور؛ تست IGBT و گیت‌درایو در تعمیرگاه", None),
            ("Goodrive 20", "OC1 · اضافه‌جریان شتاب‌گیری", "شتاب‌گیری سریع یا بار اولیهٔ سنگین", "تنظیم زمان شتاب و پارامتر موتور؛ بررسی بار", ("invt-drive-overcurrent-oc", "راهنمای کلی OC")),
            ("Goodrive 200A", "OC2 · اضافه‌جریان کاهش سرعت", "کاهش سرعت سریع بدون دفع انرژی ترمز", "تنظیم زمان توقف و بررسی مقاومت ترمز", ("invt-drive-overcurrent-oc", "راهنمای کلی OC")),
            ("Goodrive 350", "OC3 · اضافه‌جریان سرعت ثابت", "تغییر ناگهانی بار یا مشکل کابل/ورودی", "بررسی بار، موتور و کابل خروجی", ("invt-drive-overcurrent-oc", "راهنمای کلی OC")),
            ("GD300-01", "OV1 / OV2 / OV3 · اضافه‌ولتاژ", "انرژی برگشتی موتور یا ولتاژ بالای شبکه", "بررسی ولتاژ ورودی و مدار ترمز", ("invt-drive-overvoltage-ov", "راهنمای کلی OV")),
            ("CHV180 / GD300-19", "UV · افت ولتاژ", "افت فاز ورودی یا نقص شارژ باس DC", "بررسی فیوزها، پل دیود، رلهٔ بای‌پس و خازن‌ها", "invt-drive-undervoltage-uv"),
            ("GD100-PV / BPD", "OL1 · اضافه‌بار موتور", "بار زیاد یا تنظیم نادرست جریان نامی", "تطبیق پارامتر موتور و بررسی بار مکانیکی", ("invt-drive-overload-ol", "راهنمای کلی OL")),
            ("CHE100 / CHF100A", "OL2 · اضافه‌بار درایو", "توان درایو کمتر از بار یا کار مداوم در حد بالا", "بررسی تناسب ظرفیت و تنظیمات کنترل", ("invt-drive-overload-ol", "راهنمای کلی OL")),
            ("مدل‌های وابسته", "OH1 / OH2 · دمای بالا", "هیت‌سینک، فن یا مسیر هوای مسدود", "بررسی فن و تهویه؛ سرویس فقط در حالت ایمن", "invt-drive-overheating-oh"),
            ("مدل‌های وابسته", "ETH1 / ETH2 · حفاظت حرارتی", "حفاظت حرارتی موتور/درایو بر اساس بار و سرعت", "بررسی جریان، بار و شرایط خنک‌کاری؛ مقالهٔ اختصاصی موجود نیست", None),
            ("مدل‌های وابسته", "EF · خطای خارجی", "فعال شدن ورودی خطای خارجی", "بررسی زنجیرهٔ فرمان و ترمینال‌های ورودی؛ مقالهٔ اختصاصی موجود نیست", None),
            ("مدل‌های وابسته", "CE · قطع ارتباط", "اختلال ارتباط Modbus/RS485", "بررسی کابل، شیلد و مقاومت انتهای خط", "invt-drive-communication-error"),
            ("مدل‌های وابسته", "SPI / SPO · قطع فاز", "قطعی فاز ورودی یا خروجی", "بررسی کابل، کنتاکتور و بالانس سیم‌پیچ", "invt-drive-phase-loss-pl"),
        ],
        "faults_en": [
            ("Goodrive 10", "OUT1 / OUT2 / OUT3 · IGBT protection", "Output short circuit or ground fault", "Safely check cable and motor; workshop IGBT/gate-driver test", None),
            ("Goodrive 20", "OC1 · Acceleration overcurrent", "Fast acceleration or heavy starting load", "Adjust ramp and motor data; check load", ("invt-drive-overcurrent-oc", "General OC guide")),
            ("Goodrive 200A", "OC2 · Deceleration overcurrent", "Fast deceleration without braking-energy handling", "Adjust stop time and inspect braking resistor", ("invt-drive-overcurrent-oc", "General OC guide")),
            ("Goodrive 350", "OC3 · Constant-speed overcurrent", "Sudden load change or cable/input issue", "Check load, motor and output cable", ("invt-drive-overcurrent-oc", "General OC guide")),
            ("GD300-01", "OV1 / OV2 / OV3 · Overvoltage", "Regenerative motor energy or high supply voltage", "Check input voltage and braking circuit", ("invt-drive-overvoltage-ov", "General OV guide")),
            ("CHV180 / GD300-19", "UV · Undervoltage", "Input phase drop or DC-bus charging fault", "Check fuses, rectifier, bypass relay and capacitors", "invt-drive-undervoltage-uv"),
            ("GD100-PV / BPD", "OL1 · Motor overload", "High load or incorrect rated-current setting", "Match motor parameters and inspect mechanical load", ("invt-drive-overload-ol", "General OL guide")),
            ("CHE100 / CHF100A", "OL2 · Inverter overload", "Drive undersized for load or prolonged high-current operation", "Check drive capacity and control settings", ("invt-drive-overload-ol", "General OL guide")),
            ("Model-dependent", "OH1 / OH2 · Overheat", "Heatsink, fan or blocked airflow", "Check fan and ventilation; service only when safely isolated", "invt-drive-overheating-oh"),
            ("Model-dependent", "ETH1 / ETH2 · Thermal protection", "Motor/drive thermal protection based on load and speed", "Check current, load and cooling; no dedicated article yet", None),
            ("Model-dependent", "EF · External fault", "External fault input has been activated", "Check command chain and input terminals; no dedicated article yet", None),
            ("Model-dependent", "CE · Communication loss", "Modbus/RS485 communication problem", "Check cable, shielding and termination", "invt-drive-communication-error"),
            ("Model-dependent", "SPI / SPO · Phase loss", "Input- or output-phase interruption", "Check wiring, contactor and motor-winding balance", "invt-drive-phase-loss-pl"),
        ],
    },
}


BRAND_INTRO_COPY = {
    "yaskawa": (
        "درایوهای یاسکاوا در خدمات ما برای کاربردهای صنعتی و آسانسوری بررسی می‌شوند. برای عیب‌یابی، مدل کامل و کد خطا کنار شرایط توقف یا حرکت ثبت می‌شود؛ سپس موتور، کابل و تنظیمات بررسی و در صورت نیاز برد قدرت و کنترل در تعمیرگاه ارزیابی می‌شود.",
        "Yaskawa drives in our service scope are used in industrial and elevator applications. Diagnosis starts with the full model, fault code and operating symptoms, then checks the motor, cabling and settings before assessing the power and control boards when needed.",
    ),
    "monarch": (
        "مونارک در این فهرست به درایوها و کنترلرهای مورد استفاده در آسانسور مربوط است. هنگام تعمیر، خود کد خطا به‌تنهایی کافی نیست؛ مدل کنترلر، نوع موتور و شرایط بروز توقف یا حرکت نامنظم هم بررسی می‌شود تا بخش درایو و ارتباط آن با سامانهٔ آسانسور درست ارزیابی شود.",
        "Monarch here refers to drives and controllers used in elevator systems. A fault code alone is not enough for diagnosis: the controller model, motor type and conditions around a stop or irregular movement are checked so the drive and its elevator-system connections can be assessed together.",
    ),
    "hpmont": (
        "درایوهای اچ‌پی‌مونت (HPMont) در فهرست این سایت برای تجهیزات آسانسوری قرار دارند. عیب‌یابی با شناسایی مدل و ثبت کد و زمان بروز خطا شروع می‌شود؛ سپس تنظیمات موتور، اتصالات فرمان و قدرت و عملکرد درایو در شرایط ایمن بررسی می‌شود.",
        "HPMont drives are listed here under elevator equipment. Diagnosis begins by identifying the model and recording the code and fault timing, then checks motor settings, control and power connections, and drive operation under safe test conditions.",
    ),
    "delta": (
        "خانوادهٔ درایوهای دلتا از مدل‌های عمومی و فشرده تا سری‌های سنگین و آسانسوری را دربرمی‌گیرد؛ از جمله VFD-EL، MS300، C2000 و VFD-VL. چون کدهایی مانند LV، OV و OL ممکن است بین سری‌ها تفاوت داشته باشند، عیب‌یابی را با مدل دقیق آغاز می‌کنیم و سپس بار، موتور، کابل و مدار قدرت را بررسی می‌کنیم.",
        "Delta drive families range from compact general-purpose models to heavy-duty and elevator series, including VFD-EL, MS300, C2000 and VFD-VL. Since codes such as LV, OV and OL can vary by series, diagnosis starts with the exact model, then checks the load, motor, cabling and power stage.",
    ),
    "inovance": (
        "در این صفحه، مدل‌های Goodrive ثبت‌شده برای Inovance، از درایوهای عمومی و صنعتی تا مدل‌های آسانسوری و پمپ خورشیدی، معرفی می‌شوند. عیب‌یابی بر اساس مدل و کاربرد دستگاه انجام می‌شود؛ مشخصات موتور، تنظیمات، اتصالات و بخش‌های قدرت و کنترل متناسب با همان مدل بررسی می‌شوند.",
        "This page presents the Goodrive models listed for Inovance, from general-purpose and industrial drives to elevator and solar-pump models. Diagnosis depends on the exact model and application; technicians check motor data, settings, wiring and model-specific power and control sections.",
    ),
    "growatt": (
        "گرووات در این سایت در گروه اینورترهای خورشیدی قرار دارد. عیب‌یابی با ثبت مدل، کد خطا و شرایط تولید یا اتصال به شبکه شروع می‌شود؛ سپس ورودی پنل، خروجی AC، تنظیمات و بخش‌های حفاظتی متناسب با نوع دستگاه بررسی می‌شوند.",
        "Growatt is listed here for solar inverters. Diagnosis starts by recording the model, fault code and production or grid conditions, then checks the PV input, AC output, settings and protection circuits appropriate to the unit.",
    ),
    "siemens": (
        "زیمنس خانواده‌های SINAMICS و MICROMASTER را برای کاربردهای مختلف عرضه می‌کند. V20 برای کاربردهای عمومی، G120/G120C برای صنعت، S120 برای سروو و چندمحوره و MICROMASTER 420/440 در تجهیزات قدیمی‌تر دیده می‌شوند. چون کد خطا به سری وابسته است، عیب‌یابی با مدل کامل آغاز می‌شود و سپس موتور و مدارهای قدرت و کنترل متناسب با آن بررسی و تست می‌شوند.",
        "Siemens offers SINAMICS and MICROMASTER drive families for different applications. V20 is used for general applications, G120/G120C for industry, S120 for servo and multi-axis systems, and MICROMASTER 420/440 remain in older equipment. Since fault definitions depend on the series, diagnosis starts with the full model before checking the motor, power and control sections and testing the repair.",
    ),
    "schneider": (
        "خانوادهٔ Altivar اشنایدر مدل‌های عمومی ATV12 و ATV310/312، مدل‌های سنگین‌تر ATV71 و ATV320 و برخی پیکربندی‌های آسانسوری را شامل می‌شود. برای تفسیر درست کدهایی مانند OCF، OSF یا USF، ابتدا مدل دقیق و کاربرد آن مشخص می‌شود و سپس ورودی، موتور، تنظیمات و بخش قدرت بررسی می‌شوند.",
        "Schneider's Altivar family includes general-purpose ATV12 and ATV310/312, heavier ATV71 and ATV320 models, and some elevator configurations. To interpret codes such as OCF, OSF or USF correctly, diagnosis first confirms the exact model and application, then checks the supply, motor, settings and power stage.",
    ),
    "ls": (
        "درایوهای ال‌اس (LS) در فهرست خدمات برای کاربردهای آسانسوری آمده‌اند. در تعمیر، مدل و کد خطا با وضعیت حرکت، فرمان‌ها و داده‌های موتور تطبیق داده می‌شوند؛ سپس کابل‌کشی، تنظیمات و بخش‌های قدرت و کنترل بررسی می‌شوند تا ایراد بیرونی از خرابی خود درایو تفکیک شود.",
        "LS drives are included in our elevator-service list. Repair diagnosis compares the model and fault code with motion behavior, commands and motor data, then checks wiring, settings and the power and control sections to distinguish an external issue from an internal drive fault.",
    ),
    "fuji": (
        "درایوهای Fuji Electric در این فهرست برای کاربردهای آسانسوری پوشش داده شده‌اند. مدل دقیق، نوع موتور و شرایط بروز خطا مبنای بررسی است؛ بعد از کنترل اتصالات و پارامترها، مدارهای قدرت و کنترل و عملکرد درایو متناسب با همان کاربرد تست می‌شوند.",
        "Fuji Electric drives are covered here for elevator applications. The exact model, motor type and fault conditions guide diagnosis; after checking connections and parameters, the power and control circuits are assessed and the drive is tested for its intended application.",
    ),
    "danfoss": (
        "درایوهای دانفوس در این سایت برای کاربردهای آسانسوری معرفی شده‌اند. چون خانواده‌ها و پیکربندی‌های مختلف می‌توانند کدها و تنظیمات متفاوتی داشته باشند، بررسی با پلاک مدل و سابقهٔ خطا شروع می‌شود و سپس موتور، اتصالات، پارامترهای حرکتی و بردهای قدرت و کنترل ارزیابی می‌شوند.",
        "Danfoss drives are listed here for elevator applications. Different families and configurations may use different codes and settings, so diagnosis starts with the model plate and fault history, then evaluates the motor, wiring, motion parameters and power and control boards.",
    ),
    "abb": (
        "درایوهای ABB (ای‌بی‌بی) در فهرست خدمات برای کاربردهای آسانسوری، صنعتی و خورشیدی پوشش داده شده‌اند. مسیر تعمیر با تعیین سری و کاربرد دستگاه مشخص می‌شود؛ سپس کد خطا، شرایط ورودی و خروجی و اجزای مرتبط با همان کاربرد بررسی می‌شوند تا تست نهایی نیز با نوع درایو هماهنگ باشد.",
        "ABB is covered here across elevator, industrial and solar-drive applications. The repair path depends on the drive family and use case; technicians check the fault code, input/output conditions and relevant hardware, then test the unit for its intended application.",
    ),
    "kyuma": (
        "QMA در این سایت به‌عنوان برند درایو آسانسوری معرفی شده است. هنگام عیب‌یابی، مدل دقیق و کد نمایش‌داده‌شده همراه با علائم حرکت بررسی می‌شوند؛ سپس اتصالات، پارامترهای موتور و بخش‌های قدرت و کنترل متناسب با دستگاه ارزیابی و عملکرد آن تست می‌شود.",
        "QMA is listed here as an elevator-drive brand. Diagnosis uses the exact model and displayed code together with motion symptoms; connections, motor parameters and the unit's power and control sections are then assessed and function-tested.",
    ),
    "solarx": (
        "سولاکس (SolaX Power) در فهرست شما با خطاهای ورودی پنل، اتصال شبکه، خروجی AC و باتری پوشش داده شده است؛ پشتیبانی باتری فقط برای مدل‌هایی مطرح است که این قابلیت را دارند. برای عیب‌یابی، مدل، وضعیت شبکه و تابش، آرایش رشته‌های پنل و کد دقیق ثبت می‌شود؛ تست مدارهای DC/AC باید توسط تکنسین واجد صلاحیت انجام شود.",
        "Your SolaX Power material covers PV-input, grid, AC-output and battery faults; battery support applies only to models equipped for it. Diagnosis records the model, grid and irradiance conditions, PV string layout and exact code. DC/AC testing should be performed by a qualified technician.",
    ),
    "voltronic": (
        "ولت‌رونیک در فهرست خدمات برای سانورترها و اینورترهای خورشیدی قرار دارد. در مدل‌هایی که باتری و شارژر داخلی دارند، وضعیت باتری و تنظیمات شارژ هم در کنار ورودی پنل و خروجی AC بررسی می‌شود؛ نوع قابلیت‌ها به مدل دستگاه وابسته است.",
        "Voltronic is listed here for solar inverters and inverter-chargers. On models with a battery interface and built-in charger, battery condition and charging settings are checked alongside PV input and AC output; available functions depend on the exact model.",
    ),
    "sma": (
        "اینورترهای خورشیدی SMA (اس‌ام‌ای) در این سایت پوشش داده شده‌اند. برای تشخیص خطای تولید یا اتصال شبکه، کد دستگاه، شرایط تابش، داده‌های ورودی DC و وضعیت خروجی AC کنار هم بررسی می‌شوند؛ ساختار و قابلیت‌های حفاظتی با خانوادهٔ محصول فرق دارد.",
        "SMA is covered here for solar inverters. To diagnose production or grid-connection faults, technicians consider the code, irradiance, DC input data and AC output together; architecture and protection features vary by product family.",
    ),
    "fronius": (
        "در این صفحه، خدمات فرونیوس به اینورترهای خورشیدی محدود است. عیب‌یابی بر اساس مدل و کد ثبت‌شده انجام می‌شود و می‌تواند ورودی پنل، اتصال شبکه، شرایط دمایی و مدارهای قدرت را دربر بگیرد؛ آزمون تعمیر نیز با مشخصات همان دستگاه تطبیق داده می‌شود.",
        "This Fronius page focuses on solar inverters. Diagnosis uses the model and recorded code and may cover PV input, grid connection, temperature conditions and power circuits; repair testing is matched to the unit's specifications.",
    ),
    "huawei": (
        "هوآوی در این فهرست برای اینورترهای خورشیدی معرفی شده است. عیب‌یابی به مدل و آرایش سامانه وابسته است و می‌تواند بررسی ورودی DC، ارتباط با سامانهٔ پایش، اتصال شبکه و بخش‌های قدرت را دربر بگیرد؛ از روی نام برند به‌تنهایی نمی‌توان علت خطا را تعیین کرد.",
        "Huawei is listed here for solar inverters. Diagnosis depends on model and system configuration and may involve DC input, monitoring communications, grid connection and power circuits; the brand name alone does not determine a fault cause.",
    ),
    "sungrow": (
        "اینورترهای خورشیدی Sungrow (سانگرو) و تجهیزات مرتبط نیروگاه در فهرست خدمات ما قرار دارند. هنگام افت تولید یا قطع اتصال، داده‌های ورودی پنل، شرایط شبکه، دما و کد ثبت‌شده با مدل دستگاه تطبیق داده می‌شوند؛ سپس حفاظت‌ها و مدارهای قدرت ارزیابی می‌شوند.",
        "Sungrow is covered for solar inverters and solar-plant equipment. For low production or disconnection, PV input data, grid conditions, temperature and the recorded code are checked against the model before protection and power circuits are assessed.",
    ),
    "goodwe": (
        "اینورترهای خورشیدی GoodWe (گودوی) در این سایت پوشش داده شده‌اند. بسته به مدل، دستگاه ممکن است با شبکه یا باتری کار کند؛ بنابراین پیش از بررسی خطا باید نوع سیستم و تجهیزات متصل مشخص شود. عیب‌یابی بر ورودی PV، خروجی AC، ارتباطات و حفاظت‌های همان مدل متمرکز است.",
        "GoodWe is listed here for solar inverters. Depending on the model, a unit may operate with the grid or a battery, so the system configuration and connected equipment should be identified first. Diagnosis then focuses on that model's PV input, AC output, communications and protections.",
    ),
    "solis": (
        "اینورترهای خورشیدی Solis (سولیس) در فهرست خدمات ما قرار دارند. بررسی افت تولید، خطای شبکه یا عملکرد ناپایدار باید با توجه به مدل و آرایش پنل‌ها انجام شود؛ ورودی‌های PV، خروجی AC و بخش پایش و حفاظت با اطلاعات ثبت‌شده تطبیق داده می‌شوند.",
        "Solis is listed here for solar inverters. Low production, grid faults or unstable operation should be assessed against the model and PV-array configuration; PV inputs, AC output, monitoring and protection are compared with recorded data.",
    ),
    "sofar": (
        "اینورترهای خورشیدی Sofar (سوفار) در فهرست خدمات ما هستند. چون طراحی و قابلیت‌های محصول با سری و مدل فرق می‌کند، عیب‌یابی با مدل دقیق و کد خطا شروع می‌شود و سپس رشته‌های PV، برق شبکه، تنظیمات و مدارهای مرتبط بررسی می‌شوند.",
        "Sofar is listed here for solar inverters. Product design and functions vary by series, so diagnosis starts with the exact model and fault code before checking PV strings, grid supply, settings and related circuits.",
    ),
    "must": (
        "تجهیزات خورشیدی و سانورترهای MUST (ماست) در فهرست خدمات ما قرار دارند. در مدل‌های باتری‌دار، سلامت باتری و تنظیم شارژ نیز اهمیت دارد؛ در مدل‌های دیگر، بررسی بر ورودی پنل و خروجی دستگاه متمرکز می‌شود. ابتدا باید پیکربندی واقعی با مدل و منوال تطبیق داده شود.",
        "MUST is covered here for solar equipment and inverter-chargers. Battery condition and charge settings matter on battery-equipped models; other units may focus on PV input and inverter output. First confirm the actual configuration against the model and manual.",
    ),
}

BRAND_INTRO_DETAILS = {
    "yaskawa": (
        "در آسانسور، هماهنگی درایو با موتور، فیدبک و ترمز اهمیت دارد؛ در کاربرد صنعتی، بار و زمان‌های شتاب و توقف هم بررسی می‌شوند. نتیجهٔ تعمیر با آزمون متناسب با همان کاربرد ارزیابی می‌شود.",
        "For elevators, drive, motor, feedback and brake coordination matters; industrial cases also call for checking load and acceleration/deceleration settings. The repair is tested for the intended application.",
    ),
    "monarch": (
        "اگر خطا هم‌زمان با توقف، تراز نشدن یا حرکت نامنظم کابین ظاهر شود، اطلاعات کنترلر و درایو باید با هم بررسی شوند. تعمیر قطعه بدون توجه به ارتباط آن با سامانهٔ آسانسور ممکن است علت اصلی را برطرف نکند.",
        "If a fault coincides with stopping, leveling or irregular car movement, controller and drive information should be reviewed together. Repairing a component without considering its elevator-system connections may leave the root cause unresolved.",
    ),
    "hpmont": (
        "در کاربرد آسانسوری، زمان بروز خطا نسبت به شروع حرکت و عملکرد ترمز سرنخ مهمی است. تنظیمات و اتصالات باید با مدل نصب‌شده تطبیق داده شوند؛ مقادیر یک مدل را نباید بدون بررسی به مدل دیگر منتقل کرد.",
        "In elevator applications, fault timing around startup and brake operation can provide useful clues. Settings and connections must be matched to the installed model; values should not be copied between models without verification.",
    ),
    "delta": (
        "برای نمونه، اضافه‌جریان هنگام شتاب‌گیری با اضافه‌ولتاژ هنگام کاهش سرعت علت و مسیر بررسی یکسانی ندارد. کد، مدل و لحظهٔ بروز خطا را با هم ثبت کنید؛ لینک جدول فقط به مقاله‌ای می‌رود که با همان خانوادهٔ خطا مرتبط است.",
        "For example, acceleration overcurrent and deceleration overvoltage have different likely causes and diagnostic paths. Record the code, model and timing together; table links are provided only where a relevant fault guide exists.",
    ),
    "inovance": (
        "کدهایی مانند OC1، OC2 و OC3 به زمان رخداد—شتاب‌گیری، کاهش سرعت یا سرعت ثابت—وابسته‌اند. مشخصات مدل و منوال مرجع نهایی‌اند؛ پس از بررسی بار و تنظیمات، بخش قدرت و کنترل فقط در صورت نیاز و توسط تعمیرکار واجد صلاحیت ارزیابی می‌شود.",
        "Codes such as OC1, OC2 and OC3 depend on timing—acceleration, deceleration or steady speed. The exact model manual is authoritative; after checking load and settings, power and control hardware should be assessed only when indicated and by a qualified repairer.",
    ),
    "growatt": (
        "قابلیت باتری و نوع اتصال شبکه در همهٔ مدل‌ها یکسان نیست؛ پیش از بررسی، نوع دستگاه و پیکربندی واقعی سامانه مشخص می‌شود. داده‌های خطا و شرایط تولید به تشخیص تفاوت میان مسئلهٔ پنل، شبکه و خود اینورتر کمک می‌کنند.",
        "Battery functions and grid configurations are not the same across all models, so the actual unit and system setup should be identified first. Fault logs and production conditions help distinguish PV-side, grid-side and inverter issues.",
    ),
    "siemens": (
        "در یک سری، یک کد ممکن است به بخش متفاوتی نسبت به سری دیگر اشاره کند؛ بنابراین معنی کد باید با دفترچهٔ همان خانواده تطبیق داده شود. لینک‌های این صفحه فقط به راهنمای خطاهای موجود وصل شده‌اند و کدهای بدون مقاله به‌عنوان لینک حدس زده نشده‌اند.",
        "The same code can refer to different conditions across drive families, so its meaning must be checked against the manual for that series. Links on this page lead only to existing fault guides; no links are guessed for codes without an article.",
    ),
    "schneider": (
        "درایوهای Altivar را باید با کد کامل ATV و نسخهٔ دستگاه شناسایی کرد؛ تشابه ظاهری کدها به معنی یکسان بودن روند تعمیر نیست. خطای داخلی یا قدرت، اگر در جدول مقالهٔ اختصاصی ندارد، برای بررسی تخصصی به تعمیرگاه ارجاع می‌شود.",
        "Altivar units should be identified by their full ATV model and revision; similar-looking codes do not guarantee the same repair procedure. Internal or power faults without a dedicated guide require specialist workshop assessment.",
    ),
    "ls": (
        "در عیب‌یابی آسانسوری، زمان بروز خطا، وضعیت حرکت و فرمان ترمز در کنار کد ثبت می‌شوند. به این ترتیب می‌توان بررسی موتور و کابل را از تنظیمات یا مدارهای داخلی درایو جدا کرد.",
        "For elevator diagnosis, record fault timing, motion behavior and brake commands alongside the code. This helps separate motor and cable checks from drive settings or internal-circuit faults.",
    ),
    "fuji": (
        "کد خطای ثبت‌شده باید همراه با شمارهٔ مدل و شرایط بار بررسی شود، چون حفاظت‌ها بین نسل‌ها تفاوت دارند. در صورت سالم بودن موتور و کابل، بردهای کنترل و قدرت و عملکرد درایو در تعمیرگاه ارزیابی می‌شوند.",
        "Record the fault code with the model number and load conditions because protection behavior varies between generations. If the motor and cable are sound, the control and power boards and drive operation can be assessed in the workshop.",
    ),
    "danfoss": (
        "در کاربرد آسانسوری، رفتار خطا هنگام شتاب، حرکت یکنواخت و توقف می‌تواند مسیر عیب‌یابی را تغییر دهد. پارامترها و قطعات وابسته به ترمز فقط با توجه به مدل و نقشهٔ همان نصب بررسی می‌شوند.",
        "In elevator use, fault behavior during acceleration, steady travel and stopping can change the diagnostic path. Parameters and brake-related components should be checked against the exact model and installation drawings.",
    ),
    "abb": (
        "درایوهای این برند در چند نوع کاربرد این سایت دیده می‌شوند، اما روش بررسی هرکدام یکی نیست. مشخص کردن این‌که دستگاه آسانسوری، صنعتی یا خورشیدی است، کمک می‌کند عیب‌یابی از بخش درست—موتور و بار، ورودی/خروجی یا سمت PV—شروع شود.",
        "This brand appears in several application areas on our site, but their diagnostic paths differ. Identifying whether the unit is elevator, industrial or solar helps start with the right area: motor/load, AC input/output or the PV side.",
    ),
    "kyuma": (
        "نام مدل و سامانهٔ کنترلی متصل، مبنای انتخاب روش بررسی QMA است. کدها و تنظیمات باید از مستندات همان دستگاه گرفته شوند و پس از تعمیر، هماهنگی درایو با موتور و فرمان‌های آسانسور بررسی شود.",
        "The QMA model and connected control system determine the diagnostic approach. Codes and settings should come from the unit's documentation, and drive coordination with the motor and elevator commands should be checked after repair.",
    ),
    "solarx": (
        "خطاهای PV، شبکه و باتری مسیرهای جداگانه دارند؛ وجود قابلیت باتری را باید از مدل و نقشهٔ نصب تأیید کرد. مدارهای خورشیدی DC ممکن است در روشنایی روز برق‌دار بمانند، بنابراین بازرسی و اندازه‌گیری فقط باید توسط فرد واجد صلاحیت انجام شود.",
        "PV, grid and battery faults have different diagnostic paths; battery capability should be confirmed from the model and installation design. Solar DC circuits can remain energized in daylight, so inspection and measurement belong to qualified personnel.",
    ),
    "voltronic": (
        "در مدل‌های دارای شارژر و ورودی باتری، باید تنظیم ولتاژ شارژ با شیمی و مشخصات باتری سازگار باشد؛ این قابلیت را نمی‌توان به همهٔ محصولات تعمیم داد. ثبت مدل و نوع باتری پیش از عیب‌یابی از تغییر تنظیمات نامتناسب جلوگیری می‌کند.",
        "On models with a charger and battery input, charging voltage must match the battery chemistry and specifications; this should not be generalized to every product. Recording the model and battery type helps avoid unsuitable setting changes.",
    ),
    "sma": (
        "برای خطاهای تولید، ورودی DC و شرایط رشته‌های پنل در کنار اتصال و کیفیت شبکه بررسی می‌شوند. حدود حفاظتی و روش تشخیص به خانوادهٔ اینورتر بستگی دارد، پس مدل دقیق و گزارش خطا همراه دستگاه لازم است.",
        "For production faults, DC input and PV-string conditions are considered alongside grid connection and quality. Protection limits and diagnosis vary by inverter family, so provide the exact model and fault report.",
    ),
    "fronius": (
        "برای اینورتر خورشیدی فرونیوس، شرایط تابش، آرایش رشته‌های پنل، اتصال شبکه و دمای کار ثبت می‌شوند. این داده‌ها کمک می‌کنند ایرادهای نصب و شبکه از نقص احتمالی داخل اینورتر تفکیک شوند و تست تعمیر با مشخصات همان مدل هماهنگ باشد.",
        "For a Fronius solar inverter, record irradiance, PV-string layout, grid connection and operating temperature. These details help distinguish installation or grid issues from a possible internal inverter fault and ensure repair testing matches the model.",
    ),
    "huawei": (
        "پیش از عیب‌یابی، مدل اینورتر، آرایش رشته‌های پنل و وضعیت سامانهٔ پایش ثبت می‌شود. اگر نشانه‌ها از سمت شبکه یا نصب باشند، تعمیرکار ابتدا همان عوامل بیرونی را از نقص احتمالی مدار داخلی تفکیک می‌کند.",
        "Before diagnosis, record the inverter model, PV-string layout and monitoring status. If symptoms point to the grid or installation, the technician separates those external causes from a possible internal-circuit fault.",
    ),
    "sungrow": (
        "تغییرات تابش، دمای محیط و وضعیت شبکه می‌توانند بر تولید سامانه اثر بگذارند، پس کد خطا به‌تنهایی برای تشخیص کافی نیست. گزارش تولید و مدل اینورتر کنار هم بررسی می‌شوند و سپس ورودی PV، خروجی AC و حفاظت‌های مرتبط تست می‌شوند.",
        "Irradiance, ambient temperature and grid conditions can affect production, so a fault code alone is not enough. Production records and the inverter model are reviewed together before checking the PV input, AC output and relevant protections.",
    ),
    "goodwe": (
        "در مدل‌های هیبریدی، باتری و ارتباط BMS نیز در مسیر عیب‌یابی قرار می‌گیرند؛ در مدل‌های دیگر این موارد کاربرد ندارند. به همین دلیل نوع سیستم، تجهیزات متصل و کد ثبت‌شده باید پیش از بررسی مشخص شوند.",
        "On hybrid models, the battery and BMS communication are part of the diagnostic path; these checks do not apply to every unit. Identify the system type, connected equipment and recorded code before troubleshooting.",
    ),
    "solis": (
        "در خطاهای متناوب، زمان رخداد و شرایط تابش یا شبکه ثبت می‌شوند تا مشکل نصب از ایراد خود دستگاه تفکیک شود. بررسی آرایش پنل‌ها و ولتاژهای DC باید در محدودهٔ مجاز مدل انجام گیرد.",
        "For intermittent faults, record timing and irradiance or grid conditions to distinguish installation issues from inverter faults. PV layout and DC voltage checks must stay within the model's ratings.",
    ),
    "sofar": (
        "اگر خطا با افت تولید همراه است، داده‌های رشته‌های PV و شرایط شروع به کار دستگاه اهمیت دارند؛ اگر هنگام اتصال شبکه رخ می‌دهد، ولتاژ و فرکانس شبکه هم بررسی می‌شوند. این دو مسیر نباید بدون توجه به مدل با یکدیگر اشتباه گرفته شوند.",
        "When a fault accompanies low production, PV-string data and startup conditions matter; if it occurs during grid connection, grid voltage and frequency should also be checked. These paths should not be conflated without considering the model.",
    ),
    "must": (
        "در دستگاه‌های متصل به باتری، ولتاژ و تنظیم شارژ باید با مشخصات باتری هماهنگ باشد؛ در کاربری پمپ خورشیدی، شرایط آرایه و بار موتور نیز اهمیت پیدا می‌کند. قابلیت واقعی هر دستگاه باید از روی مدل و منوال تأیید شود.",
        "For battery-connected units, voltage and charging settings must match the battery specifications; solar-pump applications also depend on PV-array and motor-load conditions. Confirm each unit's actual functions from its model and manual.",
    ),
}

BRAND_DIAGNOSTIC_CONTEXT = {
    "siemens": (
        "برای بررسی دقیق‌تر، شمارهٔ کامل مدل، توان، نسخهٔ سخت‌افزاری و سابقهٔ خطا ثبت می‌شود؛ نام SINAMICS یا MICROMASTER به‌تنهایی برای انتخاب روش عیب‌یابی کافی نیست. گزارش زمان بروز خطا و وضعیت بار نیز کمک می‌کند ایراد ورودی، موتور یا خود درایو از هم تفکیک شوند.",
        "For a more precise assessment, record the full model number, rating, hardware revision and fault history; SINAMICS or MICROMASTER alone is not enough to choose a diagnostic path. Fault timing and load conditions also help distinguish supply, motor and drive issues.",
    ),
    "schneider": (
        "برای تشخیص درست، کد کامل مدل Altivar، نسخهٔ دستگاه و کاربرد آن را همراه با کد خطا ثبت کنید. خطاهای ورودی، اضافه‌بار یا داخلی مسیرهای متفاوتی دارند؛ بنابراین شرح زمان رخداد و شرایط بار کمک می‌کند بررسی با دفترچه و مشخصات همان مدل انجام شود.",
        "For accurate identification, record the full Altivar model, unit revision and application together with the fault code. Supply, overload and internal faults follow different diagnostic paths, so timing and load conditions help align the assessment with the exact model documentation.",
    ),
    "delta": (
        "در پذیرش دستگاه، مدل کامل VFD و کاربرد آن ثبت می‌شود؛ نتیجهٔ بررسی یک سری را نباید بدون تطبیق با دفترچه به سری دیگر تعمیم داد. توضیح این‌که خطا هنگام راه‌اندازی، کار مداوم یا توقف رخ می‌دهد، انتخاب آزمون‌های مناسب را دقیق‌تر می‌کند.",
        "At intake, record the full VFD model and its application; findings for one series should not be applied to another without checking its manual. Noting whether a fault occurs at startup, during steady operation or while stopping helps select relevant tests.",
    ),
    "yaskawa": (
        "برای شروع بررسی، تصویر پلاک و نمایشگر، کد خطا و شرایطی که خطا در آن رخ می‌دهد مفید است. در کاربرد آسانسوری، اطلاعات حرکت و فرمان ترمز هم ثبت می‌شود؛ در کاربرد صنعتی، نوع بار و تغییرات آن در کنار وضعیت موتور اهمیت دارد.",
        "A nameplate and display photo, the fault code and the conditions when it appears are useful starting information. For elevator use, motion and brake-command details also matter; for industrial use, the load and its changes are considered alongside motor behavior.",
    ),
    "ls": (
        "شرح علائم باید مشخص کند خطا در شروع حرکت، حین حرکت یا توقف رخ می‌دهد و آیا پس از خاموش‌روشن کردن موقتاً تغییر می‌کند. این اطلاعات همراه با مدل و کد ثبت‌شده به تفکیک ایراد نصب، موتور، فرمان یا درایو کمک می‌کند؛ تنظیمات نیز فقط با مستندات همان مدل تطبیق داده می‌شوند.",
        "Describe whether the fault occurs at startup, during travel or while stopping, and whether restarting temporarily changes the symptom. Together with the model and code, this helps distinguish installation, motor, command and drive issues; settings must be checked against the documentation for that model.",
    ),
    "fuji": (
        "هنگام ثبت درخواست، مدل کامل و عکس کد نمایش‌داده‌شده را بفرستید و توضیح دهید دستگاه در چه شرایطی از کار می‌افتد. تفاوت نسل‌ها و پیکربندی‌ها باعث می‌شود کدها و روش آزمون را بر اساس مشخصات همان واحد بررسی کنیم، نه صرفاً نام Fuji.",
        "When requesting service, provide the full model and a photo of the displayed code, and describe the conditions under which the unit stops. Differences between generations and configurations mean codes and tests must be matched to the specific unit, not just the Fuji name.",
    ),
    "danfoss": (
        "سابقهٔ خطا، مدل و نقشهٔ اتصال دستگاه برای بررسی اولیه مفید است. اگر توقف با تغییر بار یا فرمان ترمز هم‌زمان است، این موضوع را ذکر کنید تا شرایط کاری در ارزیابی درایو و اجزای بیرونی آن در نظر گرفته شود؛ کدها باید با منوال همان سری تفسیر شوند.",
        "The fault history, model and wiring diagram are useful for an initial assessment. If a stop coincides with a load change or brake command, mention it so operating conditions are considered alongside the drive and external equipment; codes should be interpreted using the manual for that series.",
    ),
    "abb": (
        "چون این برند در چند دستهٔ کاربردی پوشش داده می‌شود، ابتدا نوع دستگاه و محل استفاده مشخص می‌شود. اعلام مدل، کد، شرایط ورودی و خروجی و این‌که ایراد پیوسته است یا متناوب، کمک می‌کند بررسی متناسب با درایو آسانسوری، صنعتی یا خورشیدی انجام شود.",
        "Because this brand is covered across several application categories, first identify the equipment type and where it is used. The model, code, input/output conditions and whether the issue is continuous or intermittent help tailor the assessment to an elevator, industrial or solar drive.",
    ),
    "inovance": (
        "پیش از ارزیابی، مدل و توان درایو، کاربرد آن و اطلاعات پلاک موتور کنار هم ثبت می‌شوند؛ وجود خانواده‌های متفاوت به این معناست که کد یکسان می‌تواند زمینهٔ متفاوتی داشته باشد. گزارش زمان رخداد خطا و تغییرات اخیر در بار یا تنظیمات نیز در تشخیص اولیه اهمیت دارد.",
        "Before assessment, record the drive model and rating, its application and the motor nameplate data; the range of product families means the same code can have different context. Fault timing and any recent load or setting changes are also useful for initial diagnosis.",
    ),
    "monarch": (
        "در خطاهای آسانسوری، تنها نمایشگر درایو کافی نیست؛ زمان توقف، تراز کابین، جهت حرکت و پیام‌های کنترلر نیز سرنخ هستند. ثبت این علائم پیش از پاک شدن خطا، ارزیابی ارتباط درایو با موتور و کنترلر را هدفمندتر می‌کند و از نسبت دادن عجولانهٔ هر مشکل حرکتی به درایو جلوگیری می‌کند.",
        "For elevator faults, the drive display alone is not enough; stopping time, car leveling, travel direction and controller messages are also useful clues. Recording these symptoms before clearing the fault helps assess drive, motor and controller interactions and avoids attributing every motion issue to the drive.",
    ),
    "kyuma": (
        "QMA در این وب‌سایت به‌عنوان برند درایو آسانسوری معرفی شده است. برای بررسی، از برچسب مدل و کد نمایشگر عکس بگیرید و زمان بروز خطا و رفتار حرکت را یادداشت کنید؛ مستندات همان مدل مبنای تفسیر کد و انتخاب آزمون پس از تعمیر خواهد بود.",
        "QMA is presented on this site as an elevator-drive brand. Photograph the model label and display code, and note when the fault occurs and how the elevator moves; documentation for that model will guide code interpretation and post-repair testing.",
    ),
    "hpmont": (
        "اگر خطا فقط در شرایط خاصی مانند شروع حرکت یا پس از چند بار کارکرد ظاهر می‌شود، همان الگو را ثبت کنید. مدل کامل، کد و ارتباط زمانی آن با فرمان‌ها برای تفکیک مشکل درایو از سیم‌کشی، موتور یا سامانهٔ کنترل مفید است؛ نتیجه نیز باید با همان پیکربندی نصب‌شده سنجیده شود.",
        "If a fault appears only under certain conditions, such as startup or after repeated operation, record that pattern. The full model, code and its timing relative to commands help distinguish drive issues from wiring, motor or control-system issues; the result should be checked against the installed configuration.",
    ),
    "growatt": (
        "برای اینورتر خورشیدی، مدل، کد، زمان رخداد و وضعیت تولید سامانه را ثبت کنید و مشخص سازید دستگاه متصل به شبکه است یا امکانات دیگری دارد. بررسی داده‌های ورودی پنل و وضعیت شبکه به تفکیک افت تولید ناشی از شرایط بیرونی از ایراد احتمالی خود دستگاه کمک می‌کند؛ اندازه‌گیری بخش DC باید به فرد واجد صلاحیت سپرده شود.",
        "For a solar inverter, record the model, code, timing and system production, and identify whether it is grid-connected or has other functions. PV-input data and grid conditions help distinguish external causes of low production from a possible unit fault; DC measurements should be left to qualified personnel.",
    ),
    "solarx": (
        "مدل، آرایش پنل‌ها، وضعیت شبکه و وجود یا نبود باتری را در گزارش اولیه ذکر کنید؛ قابلیت باتری به همهٔ مدل‌ها قابل تعمیم نیست. اگر خطا در ساعات یا شرایط تابش مشخصی رخ می‌دهد، ثبت آن برای مقایسهٔ ورودی پنل و خروجی دستگاه مفید است. مدارهای خورشیدی ممکن است در روز برق‌دار باشند و نباید بدون صلاحیت بررسی شوند.",
        "Include the model, PV-array layout, grid status and whether a battery is present in the initial report; battery functions do not apply to every model. If the fault occurs at particular times or irradiance conditions, recording that pattern helps compare PV input and inverter output. Solar circuits can remain energized in daylight and should not be examined without proper qualifications.",
    ),
    "voltronic": (
        "در مدل‌های دارای باتری، نوع باتری و شرح نحوهٔ اتصال آن را هم اعلام کنید؛ سازگاری تنظیمات شارژ با مدل و باتری باید جداگانه تأیید شود. ثبت کد، زمان قطع خروجی و این‌که ایراد هنگام کار از پنل، باتری یا شبکه رخ می‌دهد، مسیر بررسی را دقیق‌تر می‌کند.",
        "For battery-equipped models, also provide the battery type and how it is connected; charging-setting compatibility must be confirmed for the specific unit and battery. The code, output-disconnection timing and whether the issue occurs on PV, battery or grid operation help focus the assessment.",
    ),
    "sma": (
        "برای گزارش افت تولید، علاوه بر کد خطا، زمان و شرایط تابش و وضعیت اتصال شبکه را ثبت کنید. مقایسهٔ داده‌های ورودی و خروجی با مدل دقیق دستگاه می‌تواند مشخص کند بررسی باید از آرایهٔ پنل و نصب آغاز شود یا از اینورتر؛ کار روی مدار DC باید توسط متخصص انجام شود.",
        "For a low-production report, record irradiance conditions and grid status as well as the fault code. Comparing input and output data with the exact unit model helps determine whether to start with the PV array and installation or the inverter; DC-circuit work belongs to qualified specialists.",
    ),
    "fronius": (
        "برای ارزیابی اولیه، مدل دقیق، گزارش خطا، شرایط تابش و وضعیت اتصال شبکه را ارائه کنید. اگر ایراد متناوب است، ساعت و شرایطی را که در آن تکرار می‌شود هم بنویسید؛ این اطلاعات به تفکیک عوامل نصب و شبکه از نقص احتمالی دستگاه کمک می‌کنند.",
        "For an initial assessment, provide the exact model, fault report, irradiance conditions and grid status. If the issue is intermittent, note when and under what conditions it recurs; this helps distinguish installation and grid factors from a possible unit fault.",
    ),
    "huawei": (
        "در کنار کد، وضعیت ارتباط دستگاه با سامانهٔ پایش و هرگونه تغییر اخیر در پنل‌ها یا شبکه را ثبت کنید. این موارد می‌توانند نشان دهند مشکل به ارتباطات یا شرایط بیرونی مربوط است یا نیاز به بررسی خود اینورتر دارد؛ برای نتیجه‌گیری، مدل و پیکربندی نصب باید مشخص باشند.",
        "Along with the code, record monitoring-system connectivity and any recent changes to the PV array or grid. This can indicate whether the issue relates to communications or external conditions, or whether the inverter itself needs assessment; the model and installed configuration are needed to draw conclusions.",
    ),
    "sungrow": (
        "برای مقایسهٔ افت تولید، گزارش زمانی تولید را با شرایط آب‌وهوا، دمای محیط و وضعیت شبکه همراه کنید. یک کد به‌تنهایی علت را مشخص نمی‌کند؛ بررسی باید با مدل، آرایش پنل و پیکربندی واقعی سامانه تطبیق داده شود تا مسیر PV، شبکه و دستگاه با هم اشتباه نشوند.",
        "For production drops, provide time-based production data alongside weather, ambient-temperature and grid conditions. A code alone does not establish the cause; assessment must match the model, PV layout and actual system configuration so PV, grid and unit issues are not confused.",
    ),
    "goodwe": (
        "ابتدا مشخص کنید دستگاه از چه نوعی است و چه تجهیزات جانبی، از جمله باتری یا سامانهٔ مدیریت آن، به آن متصل‌اند. سپس مدل و کد را با شرایط رخداد مقایسه می‌کنیم؛ بررسی ارتباطات و باتری فقط زمانی معنا دارد که در پیکربندی همان دستگاه وجود داشته باشد.",
        "First identify the unit type and connected equipment, including any battery or battery-management system. The model and code can then be considered with the fault conditions; communication and battery checks apply only when those functions are part of that unit's configuration.",
    ),
    "solis": (
        "در مشکل‌های متناوب، ثبت ساعت رخداد و وضعیت تابش و شبکه اهمیت ویژه دارد. اطلاعات آرایش رشته‌های پنل و پیام‌های دستگاه کنار مدل بررسی می‌شوند تا اثر نصب یا شبکه از ایراد احتمالی اینورتر تفکیک شود؛ سنجش مدارهای خورشیدی نیازمند رعایت الزامات ایمنی است.",
        "For intermittent problems, recording the time and irradiance and grid conditions is especially useful. PV-string layout and device messages are reviewed with the model to distinguish installation or grid effects from a possible inverter fault; solar-circuit testing requires appropriate safety precautions.",
    ),
    "sofar": (
        "در شرح مشکل مشخص کنید افت تولید، قطع اتصال شبکه یا خاموشی کامل رخ داده و کد در چه مرحله‌ای ظاهر شده است. مدل، داده‌های پنل و وضعیت شبکه به انتخاب مسیر بررسی کمک می‌کنند؛ توصیه یا تنظیمی که برای یک سری معتبر است نباید بدون بررسی به مدل دیگر تعمیم داده شود.",
        "Describe whether the issue is low production, grid disconnection or a complete shutdown, and at what stage the code appears. The model, PV data and grid status help select an assessment path; advice or settings for one series should not be applied to another without verification.",
    ),
    "must": (
        "برای دستگاه‌های باتری‌دار، مدل باتری و نحوهٔ استفاده از آن را همراه با کد اعلام کنید؛ در کاربرد پمپ خورشیدی نیز نوع موتور و شرایط بار مهم است. این اطلاعات کمک می‌کند بررسی به امکانات واقعی همان مدل محدود بماند و از فرض گرفتن قابلیت‌هایی که دستگاه ندارد جلوگیری شود.",
        "For battery-equipped units, provide the battery model and how it is used along with the code; for solar-pump applications, motor type and load conditions also matter. This keeps the assessment specific to the unit's actual functions and avoids assuming capabilities it may not have.",
    ),
}

BRAND_PROFILE_DATA = {
    "siemens": {
        "country_fa": "آلمان", "country_en": "Germany",
        "models_fa": "SINAMICS V20، G120/G120C، G120X، S120 و خانواده‌های قدیمی‌تر MICROMASTER 420، 430 و 440.",
        "models_en": "SINAMICS V20, G120/G120C, G120X, S120, and the older MICROMASTER 420, 430 and 440 families.",
        "uses_fa": "از کنترل فن و پمپ تا ماشین‌آلات، اتوماسیون، سروو و سامانه‌های چندمحوره؛ انتخاب خانواده به توان و دقت کنترل موردنیاز بستگی دارد.",
        "uses_en": "Applications range from fans and pumps to machinery, automation, servo and multi-axis systems; the family depends on power and control requirements.",
        "faults_fa": "سناریوهای رایج عیب‌یابی شامل اضافه‌جریان هنگام شتاب یا بار سنگین، اضافه‌ولتاژ هنگام توقف سریع، افت ولتاژ ورودی، دمای بالا و خطاهای موتور یا ارتباط است. شماره و معنی کد میان خانواده‌ها و نسخه‌ها فرق می‌کند.",
        "faults_en": "Common diagnostic scenarios include overcurrent during acceleration or heavy load, overvoltage during rapid stopping, low input voltage, overheating, and motor or communication faults. Codes vary by family and revision.",
        "official_url": "https://www.siemens.com/global/en/products/automation/topic-areas/drive-technology.html",
    },
    "delta": {
        "country_fa": "تایوان", "country_en": "Taiwan",
        "models_fa": "VFD-EL، MS300/ME300، C2000، CP2000 و سری‌های کاربردی دیگر؛ VFD-B و VFD-VL از مدل‌های قدیمی‌ترند.",
        "models_en": "VFD-EL, MS300/ME300, C2000, CP2000 and other application-specific families; VFD-B and VFD-VL are older series.",
        "uses_fa": "ماشین‌آلات عمومی، بسته‌بندی و نساجی، فن و پمپ، کمپرسور، بارهای سنگین و برخی سامانه‌های آسانسوری.",
        "uses_en": "General machinery, packaging and textile equipment, fans and pumps, compressors, heavy loads, and selected elevator systems.",
        "faults_fa": "اضافه‌جریان معمولاً با شتاب‌گیری سریع، اتصال یا بار زیاد مطرح می‌شود؛ اضافه‌ولتاژ بیشتر هنگام کاهش سرعت و افت ولتاژ هنگام ناپایداری شبکه دیده می‌شود. اضافه‌بار، دمای بالا و خطای ارتباط نیز بسته به سری بررسی می‌شوند.",
        "faults_en": "Overcurrent may be associated with rapid acceleration, a short circuit or heavy load; overvoltage is often assessed during deceleration and undervoltage during supply dips. Overload, overheating and communication faults depend on the series.",
        "official_url": "https://www.delta-emea.com/en-GB/products/Inverters-AC-Motor-Drives",
    },
    "schneider": {
        "country_fa": "فرانسه", "country_en": "France",
        "models_fa": "Altivar ATV12/ATV320/ATV340 برای ماشین‌آلات و ATV630/ATV650/ATV930/ATV950 برای فرایندهای صنعتی؛ ATV71/ATV312 از خانواده‌های قدیمی‌ترند.",
        "models_en": "Altivar ATV12/ATV320/ATV340 for machinery and ATV630/ATV650/ATV930/ATV950 for industrial processes; ATV71/ATV312 are older families.",
        "uses_fa": "ماشین‌آلات، پمپ و فن، HVAC، فرایندهای پیوسته و برخی کاربردهای سنگین؛ انتخاب بین Altivar Machine و Process به بار و محیط بستگی دارد.",
        "uses_en": "Machinery, pumps and fans, HVAC, continuous processes and selected heavy-duty applications; Machine vs Process selection depends on load and environment.",
        "faults_fa": "OCF اضافه‌جریان، اضافه‌ولتاژ شبکه/باس، افت ولتاژ، اضافه‌بار موتور، دمای بالا و خطای داخلی از محورهای بررسی هستند. کدهای Altivar را باید با مدل کامل ATV و نسخهٔ دستگاه تطبیق داد.",
        "faults_en": "Overcurrent (OCF), mains/DC-bus overvoltage, undervoltage, motor overload, overheating and internal faults are diagnostic areas. Altivar codes must be matched to the full ATV model and revision.",
        "official_url": "https://www.se.com/ww/en/work/products/industrial-automation-control/variable-speed-drives/",
    },
    "yaskawa": {
        "country_fa": "ژاپن", "country_en": "Japan",
        "models_fa": "GA500، GA700/GA800، V1000/A1000 در نصب‌های قدیمی‌تر، و L1000A برای کاربرد آسانسوری.",
        "models_en": "GA500, GA700/GA800, legacy V1000/A1000 installations, and L1000A for elevator applications.",
        "uses_fa": "کنترل عمومی و سنگین موتور در ماشین‌آلات و خطوط تولید؛ L1000A برای آسانسورهای جدید و نوسازی‌شده طراحی شده است.",
        "uses_en": "General and heavy-duty motor control in machinery and production lines; L1000A is designed for new and modernization elevator projects.",
        "faults_fa": "اضافه‌جریان یا اتصال زمین هنگام راه‌اندازی/بار زیاد، اضافه‌ولتاژ پس از توقف سریع، افت ولتاژ تغذیه، اضافه‌بار موتور و دمای بالای درایو از محورهای معمول بررسی‌اند. کدهایی مانند oC، ov، Uv و oH در نسل‌های مختلف یکسان تفسیر نمی‌شوند.",
        "faults_en": "Overcurrent or ground-fault trips at startup or heavy load, overvoltage after rapid stopping, supply undervoltage, motor overload and drive overheating are common diagnostic areas. Codes such as oC, ov, Uv and oH are not identical across generations.",
        "official_url": "https://www.yaskawa.com/products/drives",
    },
    "ls": {
        "country_fa": "کرهٔ جنوبی", "country_en": "South Korea",
        "models_fa": "iG5A، G100، S100، H100، iS7 و iV5؛ برخی خانواده‌ها قدیمی‌اند و وضعیت تولیدشان باید با فهرست رسمی بررسی شود.",
        "models_en": "iG5A, G100, S100, H100, iS7 and iV5; some are legacy families, so current production status should be checked with the manufacturer.",
        "uses_fa": "درایوهای عمومی، فن و پمپ، ماشین‌آلات صنعتی و برخی سامانه‌های آسانسوری؛ کاربرد دقیق به مدل و کنترلر متصل وابسته است.",
        "uses_en": "General drives, fans and pumps, industrial machinery and selected elevator systems; exact use depends on the model and connected controller.",
        "faults_fa": "اضافه‌جریان یا اضافه‌بار با شتاب و بار مکانیکی زیاد، اضافه‌ولتاژ هنگام توقف، افت ولتاژ یا قطع فاز ورودی، داغی موتور/درایو و خطای اتصال موتور از موارد معمول بررسی هستند.",
        "faults_en": "Overcurrent or overload during acceleration or high mechanical load, overvoltage during stopping, supply undervoltage or phase loss, motor/drive overheating and motor-connection faults are common diagnostic areas.",
        "official_url": "https://www.ls-electric.com/",
    },
    "fuji": {
        "country_fa": "ژاپن", "country_en": "Japan",
        "models_fa": "FRENIC-Ace، MEGA، Mini و FRENIC-Lift؛ خانواده‌های HVAC و AQUA نیز برای کاربردهای تخصصی عرضه شده‌اند.",
        "models_en": "FRENIC-Ace, MEGA, Mini and FRENIC-Lift; HVAC and AQUA families serve specialized applications.",
        "uses_fa": "FRENIC-Ace و MEGA برای ماشین‌آلات و صنعت، FRENIC-Lift برای آسانسور و سری‌های HVAC/AQUA برای فن، پمپ و تأسیسات.",
        "uses_en": "FRENIC-Ace and MEGA for machinery and industry, FRENIC-Lift for elevators, and HVAC/AQUA families for fans, pumps and building services.",
        "faults_fa": "اضافه‌جریان هنگام استارت یا بار ناگهانی، خطای فاز خروجی، اضافه‌بار، دمای بالای هیت‌سینک/موتور و خطای اتصال زمین از مواردی هستند که بر اساس کد و مدل بررسی می‌شوند.",
        "faults_en": "Overcurrent at startup or sudden load changes, output-phase faults, overload, heatsink/motor overtemperature and ground faults are assessed against the exact model and code.",
        "official_url": "https://www.fujielectric.com/products/drives_inverters/ac_drives_lv/",
    },
    "danfoss": {
        "country_fa": "دانمارک", "country_en": "Denmark",
        "models_fa": "VLT FC 51، FC 280، FC 102، FC 202 و FC 302؛ در نسل‌های جدیدتر خانواده‌های iC2 و iC7 نیز ارائه شده‌اند.",
        "models_en": "VLT FC 51, FC 280, FC 102, FC 202 and FC 302; newer portfolios also include iC2 and iC7 families.",
        "uses_fa": "FC 102 برای HVAC، FC 202 برای آب و فاضلاب، FC 302 برای اتوماسیون و FC 51/280 برای ماشین‌آلات فشرده و عمومی.",
        "uses_en": "FC 102 for HVAC, FC 202 for water and wastewater, FC 302 for automation, and FC 51/280 for compact and general machinery.",
        "faults_fa": "خطاهای اضافه‌جریان/اضافه‌بار هنگام شتاب یا بار زیاد، اضافه‌ولتاژ در کاهش سرعت، افت ولتاژ شبکه، گرمای بیش‌ازحد و قطع ارتباط با PLC از سناریوهای معمول‌اند؛ کدها به سری و پیکربندی وابسته‌اند.",
        "faults_en": "Overcurrent/overload during acceleration or heavy load, overvoltage during deceleration, mains undervoltage, overheating and PLC communication loss are common scenarios; codes depend on series and configuration.",
        "official_url": "https://www.danfoss.com/en/products/dds/low-voltage-drives/",
    },
    "abb": {
        "country_fa": "سوئیس (مرکز شرکت؛ تولید در کشورهای مختلف)", "country_en": "Switzerland (company headquarters; manufacturing is international)",
        "models_fa": "ACS180/380 برای ماشین‌آلات، ACS580 برای کاربرد عمومی، ACS880 برای کنترل پیشرفته و ACH/ACQ برای برخی کاربردهای HVAC و آب.",
        "models_en": "ACS180/380 for machinery, ACS580 for general purpose, ACS880 for advanced control, and ACH/ACQ families for selected HVAC and water applications.",
        "uses_fa": "ماشین‌آلات، پمپ و فن، HVAC، فرایندهای صنعتی و در برخی پروژه‌ها محرکه‌های آسانسوری یا خورشیدی؛ نام خانواده را با پلاک دستگاه تطبیق دهید.",
        "uses_en": "Machinery, pumps and fans, HVAC, industrial processes and selected elevator or solar projects; verify the family from the unit nameplate.",
        "faults_fa": "اضافه‌جریان/اضافه‌بار، اضافه‌ولتاژ باس DC هنگام توقف، افت ولتاژ شبکه، دمای بالا، خطای زمین و قطع فیلدباس از محورهای بررسی هستند. کدهای ACS قدیمی و جدید می‌توانند متفاوت باشند.",
        "faults_en": "Overcurrent/overload, DC-bus overvoltage during stopping, mains undervoltage, overheating, earth faults and fieldbus loss are diagnostic areas. ACS code formats vary between older and newer families.",
        "official_url": "https://new.abb.com/drives",
    },
    "inovance": {
        "country_fa": "چین", "country_en": "China",
        "models_fa": "Goodrive GD10، GD20، GD200A، GD350 و GD100-PV؛ برای آسانسور نیز خانواده‌های کنترل/درایو یکپارچه عرضه می‌شوند.",
        "models_en": "Goodrive GD10, GD20, GD200A, GD350 and GD100-PV; integrated elevator control/drive families are also offered.",
        "uses_fa": "اتوماسیون صنعتی، ماشین‌آلات، پمپ خورشیدی و آسانسور؛ خانوادهٔ دقیق باید با نوع موتور، بار و شیوهٔ کنترل انتخاب شود.",
        "uses_en": "Industrial automation, machinery, solar pumping and elevators; the exact family depends on motor type, load and control method.",
        "faults_fa": "کدهای OC هنگام شتاب‌گیری، کاهش سرعت یا کار با بار زیاد، خطاهای افت/اضافه‌ولتاژ، اضافه‌بار، دمای بالا، قطع فاز و خطای ارتباط از نمونه‌های رایج‌اند؛ برای مثال OC1/OC2/OC3 در برخی خانواده‌ها زمان رخداد متفاوتی را نشان می‌دهند.",
        "faults_en": "OC trips during acceleration, deceleration or heavy load, voltage faults, overload, overheating, phase loss and communication errors are common examples; in some families OC1/OC2/OC3 distinguish operating stages.",
        "official_url": "https://www.inovance.eu/",
    },
    "monarch": {
        "country_fa": "چین؛ خانوادهٔ محصولات آسانسوری وابسته به Inovance", "country_en": "China; the elevator product family is associated with Inovance",
        "models_fa": "NICE100+، NICE1000+، NICE3000+ و NICE900 برای کنترل/درایو آسانسور و اپراتور درب؛ کاربرد هر مدل متفاوت است.",
        "models_en": "NICE100+, NICE1000+, NICE3000+ and NICE900 for elevator control/drive and door-operator applications; each model has a distinct role.",
        "uses_fa": "کنترل یکپارچهٔ حرکت آسانسور، نوسازی سامانه‌های قدیمی، کنترل گروهی در مدل‌های پشتیبانی‌شده و اپراتور درب.",
        "uses_en": "Integrated elevator motion control, modernization of older systems, supported group-control configurations and door operation.",
        "faults_fa": "خطاهای فیدبک/انکودر، اضافه‌جریان هنگام حرکت یا شتاب‌گیری، اضافه‌ولتاژ در توقف، تراز نشدن و خطای ارتباط کنترلر از موارد قابل بررسی‌اند؛ علائم کابین و تاریخچهٔ کنترلر کنار کد درایو اهمیت دارند.",
        "faults_en": "Feedback/encoder faults, overcurrent during travel or acceleration, stopping overvoltage, leveling issues and controller communication faults may be assessed; car symptoms and controller history matter alongside the drive code.",
        "official_url": "https://www.inovance.eu/products/elevator-and-escalator-solutions",
    },
    "kyuma": {
        "country_fa": "چین؛ شرکت QMA Electric در شانگهای معرفی شده است", "country_en": "China; QMA Electric identifies its business in Shanghai",
        "models_fa": "Q7000 برای آسانسور و پله‌برقی؛ کاتالوگ QMA همچنین A700، A900، A1000 و Q9000 را معرفی می‌کند. کدهای جدول پایین مشخصاً برای A1000 هستند.",
        "models_en": "Q7000 for elevators and escalators; QMA also lists A700, A900, A1000 and Q9000. The fault table below is specifically for A1000.",
        "uses_fa": "درایوهای عمومی و ویژهٔ آسانسور/پله‌برقی؛ سازگاری مدل با موتور، انکودر و کنترلر نصب‌شده باید بررسی شود.",
        "uses_en": "General-purpose and elevator/escalator drives; compatibility with the installed motor, encoder and controller must be checked.",
        "faults_fa": "کد یکسان در مدل‌های QMA الزاماً معنای یکسان ندارد. اضافه‌جریان، خطای فیدبک یا ارتباط، اضافه‌ولتاژ در توقف و خطاهای ورودی/خروجی از محورهای عیب‌یابی‌اند و باید با منوال همان مدل تطبیق داده شوند.",
        "faults_en": "The same code need not mean the same thing across QMA models. Overcurrent, feedback or communication faults, stopping overvoltage and input/output issues are diagnostic areas to verify against the exact manual.",
        "official_url": "https://www.usqma.com/en/",
    },
    "hpmont": {
        "country_fa": "چین؛ Shenzhen HPMont Technology", "country_en": "China; Shenzhen HPMont Technology",
        "models_fa": "HD07-S، HD09، HD20، HD30 و HD50 برای درایوهای عمومی؛ HD5L و خانواده‌های MONT برای آسانسور و HD5E برای پله‌برقی.",
        "models_en": "HD07-S, HD09, HD20, HD30 and HD50 general drives; HD5L and MONT families for elevators, and HD5E for escalators.",
        "uses_fa": "از فن، پمپ، جرثقیل و ماشین‌آلات تا کنترل آسانسور و پله‌برقی؛ ظرفیت و نوع فیدبک باید با مدل دقیق تطبیق داده شود.",
        "uses_en": "From fans, pumps, cranes and machinery to elevator and escalator control; rating and feedback type must match the exact model.",
        "faults_fa": "اضافه‌جریان در شتاب یا بار زیاد، اضافه‌ولتاژ در توقف، خطای فیدبک/انکودر، دمای بالا و اختلال ورودی‌های کنترل از موارد بررسی‌اند. علائم آسانسور را با کد ثبت کنید و معنی کد را از منوال همان خانواده بخوانید.",
        "faults_en": "Overcurrent during acceleration or heavy load, stopping overvoltage, feedback/encoder faults, overheating and control-input issues are diagnostic areas. Record elevator symptoms with the code and use the manual for that family.",
        "official_url": "https://www.hpmont.com.hk/product.html",
    },
    "growatt": {
        "country_fa": "چین", "country_en": "China",
        "models_fa": "MIC و MIN برای برخی سامانه‌های کوچک، MOD و MID برای سه‌فاز، MAX برای توان‌های تجاری/نیروگاهی و SPF/SPH/WIT در خانواده‌های مستقل یا هیبرید.",
        "models_en": "MIC and MIN for selected smaller systems, MOD and MID three-phase families, MAX for commercial/utility applications, and SPF/SPH/WIT off-grid or hybrid families.",
        "uses_fa": "نیروگاه متصل به شبکه، سامانهٔ مسکونی، ذخیره‌سازی باتری و برق مستقل؛ پشتیبانی باتری و آرایش MPPT به پسوند و مدل بستگی دارد.",
        "uses_en": "Grid-connected plants, residential systems, battery storage and off-grid power; battery support and MPPT layout depend on the exact suffix and model.",
        "faults_fa": "خطاهای شبکه (ولتاژ/فرکانس)، افت یا عدم تطابق ورودی PV، خطای عایقی/زمین، دمای بالا و قطع ارتباط با پایش از سناریوهای رایج هستند؛ افت تولید گاهی از سایه یا نصب است نه خود اینورتر.",
        "faults_en": "Grid voltage/frequency faults, low or mismatched PV input, insulation/ground faults, overheating and monitoring communication loss are common scenarios; low production may originate from shading or installation, not the inverter.",
        "official_url": "https://www.growatt.com/",
    },
    "solarx": {
        "country_fa": "چین؛ SolaX Power در هانگژو بنیان‌گذاری شده است", "country_en": "China; SolaX Power was founded in Hangzhou",
        "models_fa": "X1-Mini/Boost و X1-Hybrid برای برخی کاربردهای تک‌فاز؛ X3-Pro/Mega/Forth و X3-Hybrid/Ultra برای سه‌فاز و کاربردهای بزرگ‌تر.",
        "models_en": "X1-Mini/Boost and X1-Hybrid for selected single-phase applications; X3-Pro/Mega/Forth and X3-Hybrid/Ultra for three-phase and larger systems.",
        "uses_fa": "اینورترهای متصل به شبکه، هیبرید و ذخیره‌ساز خانگی و تجاری؛ وجود باتری، پشتیبان اضطراری و تعداد MPPT با مدل و نسل دستگاه تغییر می‌کند.",
        "uses_en": "Grid-tied, hybrid and residential/commercial storage systems; battery, backup and MPPT functions vary by model and generation.",
        "faults_fa": "خطاهای شبکه، ولتاژ یا جریان ورودی PV، عایقی زمین، دمای بالا و ارتباط باتری/BMS در مدل‌های مربوط از محورهای بررسی‌اند. رویدادهای مربوط به باتری فقط در مدل‌های سازگار معنا دارند.",
        "faults_en": "Grid faults, PV input voltage/current, insulation/ground, overheating and battery/BMS communication are diagnostic areas on applicable models. Battery events apply only to compatible units.",
        "official_url": "https://www.solaxpower.com/",
    },
    "voltronic": {
        "country_fa": "تایوان؛ دفتر مرکزی در تایپه و تولید در چند کشور", "country_en": "Taiwan; headquartered in Taipei with manufacturing across multiple countries",
        "models_fa": "محصولات شناخته‌شده با نام Axpert شامل VM، MKS، King و MAX هستند؛ Voltronic در وب‌سایت رسمی خود مدل کسب‌وکار ODM را توضیح می‌دهد و نام/برند نهایی برخی محصولات ممکن است با سفارش‌دهنده فرق کند.",
        "models_en": "Known Axpert product families include VM, MKS, King and MAX; Voltronic describes its business as ODM, so final branding can vary by customer and order.",
        "uses_fa": "سانورتر و اینورتر/شارژر مستقل یا هیبرید برای سامانه‌های باتری‌دار؛ ولتاژ باتری، ورودی پنل، شارژر و امکانات موازی به مدل وابسته‌اند.",
        "uses_en": "Off-grid or hybrid inverter-chargers for battery systems; battery voltage, PV input, charger and parallel functions vary by model.",
        "faults_fa": "خطاهای باتری کم‌ولتاژ، اضافه‌بار خروجی، دمای بالا، ورودی PV خارج از محدوده و شبکه/ژنراتور نامناسب از سناریوهای معمول‌اند؛ مدل دقیق و وضعیت باتری برای تفسیر پیام لازم است.",
        "faults_en": "Low-battery voltage, output overload, overheating, out-of-range PV input and unsuitable grid/generator supply are common scenarios; the exact model and battery state are needed to interpret messages.",
        "official_url": "https://voltronicpower.com/en-US",
    },
    "sma": {
        "country_fa": "آلمان", "country_en": "Germany",
        "models_fa": "Sunny Boy، Sunny Tripower/Tripower X، Sunny Tripower CORE، Sunny Highpower و Sunny Island/Storage.",
        "models_en": "Sunny Boy, Sunny Tripower/Tripower X, Sunny Tripower CORE, Sunny Highpower and Sunny Island/Storage.",
        "uses_fa": "سامانه‌های خانگی تک‌فاز و سه‌فاز، پروژه‌های تجاری/نیروگاهی و ذخیره‌ساز یا برق مستقل؛ قابلیت‌ها با نسل دستگاه تغییر می‌کنند.",
        "uses_en": "Single- and three-phase residential systems, commercial/utility projects and storage or off-grid systems; features vary by generation.",
        "faults_fa": "خطای شبکه، ولتاژ DC یا عایقی PV، دمای بالا، فن/تهویه و ارتباطات از موارد بررسی‌اند. هشدار تولید پایین ممکن است از سایه، رشتهٔ پنل یا شبکه باشد؛ کد دقیق و گزارش دستگاه را بررسی کنید.",
        "faults_en": "Grid, PV DC voltage or insulation, overheating, fan/ventilation and communication faults are diagnostic areas. Low-production alerts can relate to shading, PV strings or the grid; use the exact code and device log.",
        "official_url": "https://www.sma.de/en/products",
    },
    "fronius": {
        "country_fa": "اتریش", "country_en": "Austria",
        "models_fa": "Primo و Symo، نسل‌های GEN24، Verto و Tauro؛ خانوادهٔ انتخابی به تک‌فاز/سه‌فاز بودن و اندازهٔ پروژه بستگی دارد.",
        "models_en": "Primo and Symo, GEN24 generations, Verto and Tauro; selection depends on phase configuration and project scale.",
        "uses_fa": "سامانه‌های خانگی، تجاری و نیروگاهی؛ برخی نسل‌های GEN24 قابلیت اتصال ذخیره‌ساز یا پشتیبان دارند که باید برای مدل مشخص بررسی شود.",
        "uses_en": "Residential, commercial and utility systems; selected GEN24 models support storage or backup functions that must be verified for the exact unit.",
        "faults_fa": "خطاهای اتصال شبکه، ورودی رشته‌های PV، عایقی/زمین، دمای بالا و ارتباط با پایش از موارد قابل بررسی هستند. افت تولید را باید با تابش، پیکربندی پنل و گزارش رویداد تطبیق داد.",
        "faults_en": "Grid connection, PV-string input, insulation/ground, overheating and monitoring communication faults are diagnostic areas. Low production should be compared with irradiance, PV configuration and the event log.",
        "official_url": "https://www.fronius.com/en/solar-energy/installers-partners/products-solutions",
    },
    "huawei": {
        "country_fa": "چین", "country_en": "China",
        "models_fa": "خانواده‌های SUN2000 برای خانه، کسب‌وکار و نیروگاه؛ سری‌ها و پسوندهای L/M/MB/MAP و توان نامی، نسل و امکانات را مشخص می‌کنند.",
        "models_en": "SUN2000 families for residential, commercial and utility systems; L/M/MB/MAP suffixes and ratings identify different generations and functions.",
        "uses_fa": "اینورترهای رشته‌ای و برخی سامانه‌های ذخیره‌ساز/هیبرید، پایش FusionSolar و تجهیزات بهینه‌ساز در پیکربندی‌های سازگار.",
        "uses_en": "String inverters and selected storage/hybrid systems, FusionSolar monitoring and optimizers in compatible configurations.",
        "faults_fa": "خطاهای شبکه، مقاومت عایقی پنل، قوس DC/AFCI، ورودی رشته‌ها، دمای بالا و ارتباط با پایش از سناریوهای بررسی‌اند؛ سازگاری باتری و بهینه‌ساز را باید با مدل دقیق کنترل کرد.",
        "faults_en": "Grid, PV insulation resistance, DC arc/AFCI, string input, overheating and monitoring communication faults are diagnostic scenarios; battery and optimizer compatibility must be checked by exact model.",
        "official_url": "https://solar.huawei.com/en",
    },
    "sungrow": {
        "country_fa": "چین", "country_en": "China",
        "models_fa": "SG و CX/HX برای متصل به شبکه، SH برای هیبرید و ذخیره‌ساز و خانواده‌های مرکزی برای پروژه‌های بزرگ؛ نام و توان سری‌ها به نسل وابسته است.",
        "models_en": "SG and CX/HX grid-tied families, SH hybrid/storage families and central inverters for large projects; series names and ratings vary by generation.",
        "uses_fa": "سامانه‌های خانگی و تجاری تا نیروگاه‌های بزرگ و ذخیره‌ساز؛ آرایش MPPT، باتری و پایش باید با مدل و نقشهٔ نیروگاه تطبیق داده شود.",
        "uses_en": "Residential and commercial systems through utility-scale plants and storage; MPPT layout, battery and monitoring must match the unit and plant design.",
        "faults_fa": "خطای شبکه، عایقی/زمین PV، ورودی رشته یا MPPT، دمای بالا و ارتباطات از محورهای معمول تشخیص هستند. تغییر تابش و کیفیت شبکه نیز می‌تواند علت هشدار یا افت تولید باشد.",
        "faults_en": "Grid, PV insulation/ground, string or MPPT input, overheating and communication faults are common diagnostic areas. Irradiance changes and grid quality can also trigger alerts or low production.",
        "official_url": "https://www.sungrowpower.com/en",
    },
    "goodwe": {
        "country_fa": "چین", "country_en": "China",
        "models_fa": "DNS و XS برای برخی مدل‌های خانگی، SDT و SMT برای سه‌فاز، HT برای توان تجاری و ES/EH/ET برای خانواده‌های ذخیره‌ساز و هیبرید.",
        "models_en": "DNS and XS for selected residential units, SDT and SMT three-phase families, HT commercial units, and ES/EH/ET storage and hybrid families.",
        "uses_fa": "سامانه‌های خانگی تا تجاری و نیروگاهی؛ پیکربندی شبکه، باتری و BMS در مدل‌های مختلف یکسان نیست.",
        "uses_en": "Residential through commercial and utility systems; grid, battery and BMS configurations differ across models.",
        "faults_fa": "خطاهای شبکه، ورودی PV، عایقی، اضافه‌بار یا دمای بالا و ارتباط باتری/BMS در مدل‌های مربوط از موارد بررسی‌اند. پیش از نتیجه‌گیری باید مشخص شود مدل آنگرید، هیبرید یا مستقل است.",
        "faults_en": "Grid, PV input, insulation, overload or overheating and battery/BMS communication faults on applicable models are diagnostic areas. First identify whether the unit is grid-tied, hybrid or off-grid.",
        "official_url": "https://en.goodwe.com/",
    },
    "solis": {
        "country_fa": "چین؛ شرکت Ginlong در نینگبو تأسیس شد", "country_en": "China; Ginlong was established in Ningbo",
        "models_fa": "خانواده‌های S5 و S6 برای اینورترهای رشته‌ای و هیبرید، همراه با سری‌های سه‌فاز تجاری و نیروگاهی.",
        "models_en": "S5 and S6 string and hybrid inverter families, alongside three-phase commercial and utility-scale series.",
        "uses_fa": "سامانه‌های متصل به شبکهٔ مسکونی و تجاری، ذخیره‌ساز و نیروگاه؛ ورودی‌ها و امکانات باتری به شماره‌مدل و منطقهٔ عرضه بستگی دارد.",
        "uses_en": "Residential and commercial grid-tied systems, storage and utility plants; inputs and battery functions depend on model and regional variant.",
        "faults_fa": "ولتاژ/فرکانس شبکه، عایقی PV، اضافه‌جریان، خطای رشته یا MPPT، دمای بالا و قطع ارتباط پایش از موارد معمول بررسی‌اند؛ زمان رخداد و شرایط تابش کمک‌کننده است.",
        "faults_en": "Grid voltage/frequency, PV insulation, overcurrent, string or MPPT faults, overheating and monitoring loss are common diagnostic areas; timing and irradiance conditions are useful context.",
        "official_url": "https://www.solisinverters.com/",
    },
    "sofar": {
        "country_fa": "چین؛ دفتر مرکزی در شنژن", "country_en": "China; headquartered in Shenzhen",
        "models_fa": "سری‌های تک‌فاز TL/KTLM-G3، سه‌فاز KTLX-G3/G4 و خانواده‌های هیبرید/ذخیره‌ساز HYD و BTS.",
        "models_en": "Single-phase TL/KTLM-G3, three-phase KTLX-G3/G4 and hybrid/storage HYD and BTS families.",
        "uses_fa": "اینورتر رشته‌ای خانگی و تجاری، سامانه‌های هیبرید و ذخیره‌ساز؛ سازگاری باتری و نسخهٔ کد شبکه باید بر اساس مدل و بازار هدف تأیید شود.",
        "uses_en": "Residential and commercial string inverters, hybrid systems and storage; battery compatibility and grid-code version must be confirmed by model and market.",
        "faults_fa": "خطاهای شبکه، ورودی PV، عایقی، اضافه‌جریان، دما و ارتباطات از سناریوهای بررسی‌اند. قطع هنگام اتصال شبکه یا افت تولید باید با کد، زمان رخداد و وضعیت رشته‌های پنل تطبیق داده شود.",
        "faults_en": "Grid, PV input, insulation, overcurrent, temperature and communication faults are diagnostic scenarios. Grid-connection trips or low production should be matched with the code, timing and PV-string conditions.",
        "official_url": "https://www.sofarsolar.com/",
    },
    "must": {
        "country_fa": "چین؛ شرکت MUST در شنژن فعالیت دارد", "country_en": "China; MUST operates from Shenzhen",
        "models_fa": "PV1800، PV1900، PV5000 و PH1800/PH1900 برای اینورتر/شارژر؛ سری SP برای پمپاژ خورشیدی و PH1100 برای برخی ذخیره‌سازها.",
        "models_en": "PV1800, PV1900, PV5000 and PH1800/PH1900 inverter-chargers; SP solar-pumping drives and PH1100 storage families.",
        "uses_fa": "برق مستقل و هیبرید باتری‌دار، برق اضطراری و پمپ خورشیدی؛ سازگاری ولتاژ باتری، شارژر و ورودی PV به نسخهٔ دستگاه وابسته است.",
        "uses_en": "Battery-based off-grid and hybrid power, backup supply and solar pumping; battery voltage, charger and PV input depend on the unit variant.",
        "faults_fa": "افت ولتاژ باتری، اضافه‌بار، دمای بالا، محدودیت ورودی پنل و خطای شارژ/ارتباط باتری از موارد بررسی‌اند. نشانه‌ها باید با ولتاژ نامی باتری و بار متصل به دستگاه سنجیده شوند.",
        "faults_en": "Low battery voltage, overload, overheating, PV-input limits and battery charge/communication faults are diagnostic areas. Symptoms should be assessed against battery rating and connected load.",
        "official_url": "https://www.mustpower.com/",
    },
}

BRAND_MODEL_TABLES = {
    slug: {"fa": profile["models_fa"], "en": profile["models_en"]}
    for slug, profile in BRAND_PAGE_GUIDES.items()
}
BRAND_MODEL_TABLES.update({
    "yaskawa": {
        "fa": [("L1000A", "آسانسور", "درایو اختصاصی آسانسور و نوسازی"), ("GA500", "ماشین‌آلات عمومی", "درایو فشرده برای موتورهای صنعتی"), ("GA700 / GA800", "اتوماسیون صنعتی", "کنترل عمومی و پیشرفته" )],
        "en": [("L1000A", "Elevators", "Dedicated elevator drive and modernization"), ("GA500", "General machinery", "Compact drive for industrial motors"), ("GA700 / GA800", "Industrial automation", "General and advanced motor control")],
    },
    "ls": {
        "fa": [("iG5A / G100", "ماشین‌آلات عمومی", "کاربری عمومی و فشرده"), ("S100 / iS7", "صنعت و ماشین‌سازی", "درایو استاندارد تا کنترل پیشرفته"), ("H100", "فن و پمپ", "کاربردهای تهویه و تأسیسات"), ("iV5", "محرکه و آسانسور", "درایو برداری؛ مدل دقیق را بررسی کنید")],
        "en": [("iG5A / G100", "General machinery", "General-purpose compact applications"), ("S100 / iS7", "Industry and machinery", "Standard through advanced control"), ("H100", "Fans and pumps", "HVAC and building services"), ("iV5", "Drive systems and elevators", "Vector drive; verify the exact variant")],
    },
    "fuji": {
        "fa": [("FRENIC-Lift", "آسانسور", "درایو اختصاصی کنترل حرکت آسانسور"), ("FRENIC-Ace", "ماشین‌آلات عمومی", "فن، پمپ و تجهیزات صنعتی"), ("FRENIC-MEGA", "صنعت سنگین", "کاربری‌های صنعتی با نیاز کنترلی بالاتر"), ("FRENIC-Mini", "ماشین‌آلات کوچک", "کاربردهای عمومی و کم‌حجم")],
        "en": [("FRENIC-Lift", "Elevators", "Dedicated elevator-motion drive"), ("FRENIC-Ace", "General machinery", "Fans, pumps and industrial equipment"), ("FRENIC-MEGA", "Heavy industry", "Industrial applications requiring higher control performance"), ("FRENIC-Mini", "Small machinery", "Compact general-purpose applications")],
    },
    "danfoss": {
        "fa": [("VLT FC 51 / FC 280", "ماشین‌آلات عمومی", "درایوهای فشرده برای تجهیزات و ماشین‌ها"), ("VLT FC 102", "HVAC", "فن، پمپ و کمپرسورهای تأسیساتی"), ("VLT FC 202", "آب و فاضلاب", "پمپ‌ها و فرایندهای آبی"), ("VLT FC 302", "اتوماسیون صنعتی", "کنترل حرکت و فرایندهای صنعتی")],
        "en": [("VLT FC 51 / FC 280", "General machinery", "Compact drives for equipment and machines"), ("VLT FC 102", "HVAC", "Building fans, pumps and compressors"), ("VLT FC 202", "Water and wastewater", "Pumping and water processes"), ("VLT FC 302", "Industrial automation", "Motion control and industrial processes")],
    },
    "abb": {
        "fa": [("ACS180 / ACS380", "ماشین‌آلات", "درایوهای فشرده برای سازندگان ماشین"), ("ACS580 / ACH580", "عمومی و HVAC", "کاربرد عمومی، فن و پمپ"), ("ACS880", "صنعت و فرایند", "کنترل پیشرفته و کاربردهای سنگین")],
        "en": [("ACS180 / ACS380", "Machinery", "Compact drives for machine builders"), ("ACS580 / ACH580", "General purpose and HVAC", "General applications, fans and pumps"), ("ACS880", "Industry and process", "Advanced control and demanding applications")],
    },
    "monarch": {
        "fa": [("NICE100+ / NICE1000+", "آسانسور", "کنترل/درایو یکپارچه برای برخی سامانه‌ها"), ("NICE300+ / NICE3000+", "آسانسور", "کنترل حرکت و درایو یکپارچه"), ("NICE900", "اپراتور درب", "کنترل درب آسانسور")],
        "en": [("NICE100+ / NICE1000+", "Elevators", "Integrated control/drive for selected systems"), ("NICE300+ / NICE3000+", "Elevators", "Integrated motion control and drive"), ("NICE900", "Door operator", "Elevator-door control")],
    },
    "kyuma": {
        "fa": [("Q7000", "آسانسور و پله‌برقی", "خانوادهٔ ویژهٔ محرکهٔ آسانسوری/پله‌برقی"), ("A700", "ماشین‌آلات کوچک", "درایو برداری فشرده"), ("A900 / Q9000", "کاربری عمومی", "درایوهای عمومی؛ مدل دقیق را با سازنده تطبیق دهید"), ("A1000", "کنترل برداری عمومی", "کدهای خطای جدول این صفحه مربوط به این سری است")],
        "en": [("Q7000", "Elevators and escalators", "Dedicated elevator/escalator drive family"), ("A700", "Small machinery", "Compact vector drive"), ("A900 / Q9000", "General purpose", "General drives; verify exact model with the manufacturer"), ("A1000", "General vector control", "Fault table on this page applies to this series")],
    },
    "hpmont": {
        "fa": [("HD07-S / HD09", "ماشین‌آلات سبک", "درایوهای کوچک و عمومی"), ("HD30 / HD50", "صنعت و ماشین‌آلات", "کنترل برداری برای بارها و توان‌های متنوع"), ("HD5L / MONT72", "آسانسور", "خانواده‌های کنترل و محرکهٔ آسانسور"), ("HD5E", "پله‌برقی", "کنترل یکپارچهٔ پله‌برقی")],
        "en": [("HD07-S / HD09", "Light machinery", "Small general-purpose drives"), ("HD30 / HD50", "Industry and machinery", "Vector control across varied loads and ratings"), ("HD5L / MONT72", "Elevators", "Elevator control and drive families"), ("HD5E", "Escalators", "Integrated escalator control")],
    },
    "growatt": {
        "fa": [("MIN / MIC", "مسکونی", "اینورترهای کوچک متصل به شبکه"), ("MOD / MID", "مسکونی و تجاری سبک", "خانواده‌های سه‌فاز متصل به شبکه"), ("MAX", "تجاری و نیروگاهی", "اینورترهای سه‌فاز توان بالاتر"), ("SPF / SPH / WIT", "مستقل و هیبرید", "مدل‌های دارای باتری یا ذخیره‌ساز؛ بسته به نسخه")],
        "en": [("MIN / MIC", "Residential", "Smaller grid-tied inverter families"), ("MOD / MID", "Residential and light commercial", "Three-phase grid-tied families"), ("MAX", "Commercial and utility", "Higher-power three-phase inverters"), ("SPF / SPH / WIT", "Off-grid and hybrid", "Battery/storage models, depending on variant")],
    },
    "solarx": {
        "fa": [("X1-Mini / X1-Boost", "مسکونی تک‌فاز", "اینورترهای رشته‌ای متصل به شبکه"), ("X1-Hybrid / X3-Hybrid", "ذخیره‌ساز و هیبرید", "مدل‌های سازگار با باتری؛ قابلیت‌ها وابسته به نسل"), ("X3-Pro / X3-Mega", "سه‌فاز و تجاری", "اینورترهای رشته‌ای برای سامانه‌های بزرگ‌تر"), ("X3-Forth / X3-Ultra", "تجاری و توان بالاتر", "خانواده‌های سه‌فاز با کاربردهای گسترده‌تر")],
        "en": [("X1-Mini / X1-Boost", "Single-phase residential", "Grid-tied string inverters"), ("X1-Hybrid / X3-Hybrid", "Hybrid and storage", "Battery-compatible variants; functions vary by generation"), ("X3-Pro / X3-Mega", "Three-phase and commercial", "String inverters for larger systems"), ("X3-Forth / X3-Ultra", "Commercial and higher power", "Three-phase families for broader applications")],
    },
    "voltronic": {
        "fa": [("Axpert VM", "مستقل/باتری‌دار", "اینورتر/شارژر با مدل‌های گوناگون"), ("Axpert MKS / King", "مستقل و پشتیبان", "خانواده‌های اینورتر/شارژر؛ امکانات وابسته به مدل"), ("Axpert MAX", "توان بالاتر", "مدل‌های مستقل/هیبرید با نسخه‌های مختلف"), ("InfiniSolar", "هیبرید و متصل به شبکه", "برخی خانواده‌های عرضه‌شده در کاتالوگ شرکت")],
        "en": [("Axpert VM", "Off-grid/battery systems", "Inverter-charger family with multiple variants"), ("Axpert MKS / King", "Off-grid and backup", "Inverter-charger families; features vary by model"), ("Axpert MAX", "Higher power", "Off-grid/hybrid models in multiple variants"), ("InfiniSolar", "Hybrid and grid-tied", "Selected families listed in the company catalog")],
    },
    "sma": {
        "fa": [("Sunny Boy", "مسکونی تک‌فاز", "اینورتر رشته‌ای خانگی"), ("Sunny Tripower / Tripower X", "مسکونی سه‌فاز", "اینورترهای سه‌فاز برای خانه و کسب‌وکار"), ("Tripower CORE / Highpower", "تجاری و نیروگاهی", "خانواده‌های توان بالاتر"), ("Sunny Island", "ذخیره‌ساز و مستقل", "مبدل/شارژر برای سامانه‌های باتری‌دار")],
        "en": [("Sunny Boy", "Single-phase residential", "Residential string inverter"), ("Sunny Tripower / Tripower X", "Three-phase residential", "Three-phase inverters for homes and businesses"), ("Tripower CORE / Highpower", "Commercial and utility", "Higher-power families"), ("Sunny Island", "Storage and off-grid", "Battery inverter/charger for storage systems")],
    },
    "fronius": {
        "fa": [("Primo", "مسکونی تک‌فاز", "اینورتر رشته‌ای برای سامانه‌های کوچک‌تر"), ("Symo", "مسکونی/تجاری سه‌فاز", "اینورتر سه‌فاز رشته‌ای"), ("GEN24", "هیبرید و ذخیره‌ساز", "قابلیت‌ها بر اساس نسخه و مدل"), ("Verto / Tauro", "تجاری و نیروگاهی", "خانواده‌های توان بالاتر")],
        "en": [("Primo", "Single-phase residential", "String inverter for smaller systems"), ("Symo", "Three-phase residential/commercial", "Three-phase string inverter"), ("GEN24", "Hybrid and storage", "Functions depend on the exact variant"), ("Verto / Tauro", "Commercial and utility", "Higher-power families")],
    },
    "huawei": {
        "fa": [("SUN2000-LB0", "مسکونی تک‌فاز", "خانوادهٔ تک‌فاز؛ قابلیت‌ها به مدل وابسته‌اند"), ("SUN2000-M1 / MB0", "مسکونی سه‌فاز", "مدل‌های سه‌فاز با نسل‌ها و توان‌های مختلف"), ("SUN2000-MG0 / KTL", "تجاری و نیروگاهی", "خانواده‌های توان بالاتر و رشته‌ای"), ("LUNA2000", "ذخیره‌ساز", "باتری سازگار با برخی پیکربندی‌های SUN2000")],
        "en": [("SUN2000-LB0", "Single-phase residential", "Single-phase family; functions vary by model"), ("SUN2000-M1 / MB0", "Three-phase residential", "Three-phase models across generations and ratings"), ("SUN2000-MG0 / KTL", "Commercial and utility", "Higher-power string inverter families"), ("LUNA2000", "Storage", "Battery family compatible with selected SUN2000 configurations")],
    },
    "sungrow": {
        "fa": [("SG-RS / SG-RT", "مسکونی", "اینورترهای رشته‌ای کوچک و سه‌فاز"), ("SG-CX / SG-HX", "تجاری و صنعتی", "خانواده‌های سه‌فاز توان بالاتر"), ("SH", "هیبرید و ذخیره‌ساز", "مدل‌های سازگار با باتری"), ("SG Central", "نیروگاهی", "اینورتر مرکزی برای پروژه‌های بزرگ")],
        "en": [("SG-RS / SG-RT", "Residential", "Smaller and three-phase string inverters"), ("SG-CX / SG-HX", "Commercial and industrial", "Higher-power three-phase families"), ("SH", "Hybrid and storage", "Battery-compatible models"), ("SG Central", "Utility scale", "Central inverter family for large projects")],
    },
    "goodwe": {
        "fa": [("XS / DNS", "مسکونی", "اینورترهای رشته‌ای کوچک"), ("SDT / SMT", "سه‌فاز و تجاری", "اینورترهای رشته‌ای سه‌فاز"), ("ES / EH / ET", "هیبرید و ذخیره‌ساز", "مدل‌های باتری‌دار با پیکربندی‌های متفاوت"), ("HT", "تجاری و نیروگاهی", "اینورترهای سه‌فاز توان بالاتر")],
        "en": [("XS / DNS", "Residential", "Smaller string inverters"), ("SDT / SMT", "Three-phase and commercial", "Three-phase string inverters"), ("ES / EH / ET", "Hybrid and storage", "Battery models with varying configurations"), ("HT", "Commercial and utility", "Higher-power three-phase inverters")],
    },
    "solis": {
        "fa": [("S6-GR1P", "مسکونی تک‌فاز", "اینورتر رشته‌ای"), ("S5/S6-GR3P", "سه‌فاز و تجاری", "خانواده‌های متصل به شبکه"), ("S6-EH", "هیبرید و ذخیره‌ساز", "مدل‌های سازگار با باتری"), ("S5/S6-GC / GU", "تجاری و نیروگاهی", "اینورترهای سه‌فاز توان بالاتر")],
        "en": [("S6-GR1P", "Single-phase residential", "String inverter"), ("S5/S6-GR3P", "Three-phase and commercial", "Grid-tied families"), ("S6-EH", "Hybrid and storage", "Battery-compatible models"), ("S5/S6-GC / GU", "Commercial and utility", "Higher-power three-phase inverters")],
    },
    "sofar": {
        "fa": [("TL-G3 / KTLM-G3", "مسکونی تک‌فاز", "اینورتر رشته‌ای"), ("KTLX-G3 / G4", "سه‌فاز و تجاری", "اینورتر رشته‌ای در توان‌های مختلف"), ("HYD", "هیبرید و ذخیره‌ساز", "خانواده‌های سازگار با باتری"), ("BTS", "ذخیره‌ساز", "سامانه‌های باتری در پیکربندی‌های سازگار")],
        "en": [("TL-G3 / KTLM-G3", "Single-phase residential", "String inverter"), ("KTLX-G3 / G4", "Three-phase and commercial", "String inverter across multiple ratings"), ("HYD", "Hybrid and storage", "Battery-compatible families"), ("BTS", "Storage", "Battery systems in compatible configurations")],
    },
    "must": {
        "fa": [("PV1800 / PV1900", "مستقل و هیبرید", "اینورتر/شارژر خورشیدی برای سامانه‌های باتری‌دار"), ("PV5000", "برق مستقل", "اینورتر خورشیدی با شارژر داخلی در نسخه‌های مربوط"), ("PH1800 / PH1900 / PH1100", "هیبرید و ذخیره‌ساز", "خانواده‌های توان و آرایش‌های متفاوت"), ("SP", "پمپاژ خورشیدی", "درایو/کنترلر پمپ خورشیدی")],
        "en": [("PV1800 / PV1900", "Off-grid and hybrid", "Solar inverter/charger for battery systems"), ("PV5000", "Off-grid power", "Solar inverter with built-in charger on applicable variants"), ("PH1800 / PH1900 / PH1100", "Hybrid and storage", "Families with varied ratings and configurations"), ("SP", "Solar pumping", "Solar pump drive/controller")],
    },
})

BRAND_FAULT_ARTICLE_SETS = {
    "siemens": SIEMENS_ERROR_ARTICLES,
    "delta": DELTA_ERROR_ARTICLES,
    "danfoss": DANFOSS_ERROR_ARTICLES,
    "abb": ABB_ERROR_ARTICLES,
    "yaskawa": YASKAWA_ERROR_ARTICLES,
    "schneider": SCHNEIDER_ERROR_ARTICLES,
    "growatt": GROWATT_ERROR_ARTICLES,
    "inovance": INVT_ERROR_ARTICLES,
    "solarx": SOLARX_ERROR_ARTICLES,
    "kyuma": QMA_ERROR_ARTICLES,
}


for _brand in BRANDS:
    _copy = BRAND_INTRO_COPY[_brand["slug"]]
    _details = BRAND_INTRO_DETAILS[_brand["slug"]]
    _context = BRAND_DIAGNOSTIC_CONTEXT[_brand["slug"]]
    _full_copy = (
        f"{_copy[0]}\n\n{_details[0]}\n\n{_context[0]}",
        f"{_copy[1]}\n\n{_details[1]}\n\n{_context[1]}",
    )
    _guide = BRAND_PAGE_GUIDES.get(_brand["slug"])
    if _guide:
        _guide["intro_fa"], _guide["intro_en"] = _full_copy
    else:
        _brand["content_fa"] = "".join(
            f"<p>{html.escape(paragraph)}</p>" for paragraph in _full_copy[0].split("\n\n")
        )
        _brand["content_en"] = "".join(
            f"<p>{html.escape(paragraph)}</p>" for paragraph in _full_copy[1].split("\n\n")
        )


def _brand_reference_table(headers, rows, *, errors=False, related_label="مقالهٔ مرتبط"):
    head = "".join(f"<th scope=\"col\">{html.escape(value)}</th>" for value in headers)
    body = []
    for row in rows:
        values = list(row)
        link = values[-1] if errors else None
        cells = values[:-1] if errors else values
        rendered = []
        for index, value in enumerate(cells):
            text = html.escape(value)
            if errors and index == 1 and link:
                if isinstance(link, tuple):
                    slug, label = link
                    text += f" <a href=\"../articles/{html.escape(slug, quote=True)}\">({html.escape(label)})</a>"
                else:
                    text += f" <a href=\"../articles/{html.escape(link, quote=True)}\">({html.escape(related_label)})</a>"
            rendered.append(f"<td>{text}</td>")
        body.append("<tr>" + "".join(rendered) + "</tr>")
    return "<table><thead><tr>" + head + "</tr></thead><tbody>" + "".join(body) + "</tbody></table>"


BRAND_PAGE_INTRO_HTML = {
    "siemens": {
        "fa": """
            <p><strong>عیب‌یابی و تعمیر تخصصی انواع اینورتر و درایو زیمنس (SINAMICS و MICROMASTER)</strong></p>
            <p>زیمنس درایوهای خود را در خانواده‌ها و پلتفرم‌های مهندسی متنوعی متناسب با کاربردهای سبک، سنگین و کنترل حرکت عرضه کرده است. شناخت دقیق هر خانواده، نخستین گام در عیب‌یابی اصولی است:</p>
            <ul>
              <li><strong>سری SINAMICS V20:</strong> ویژهٔ کاربردهای سبک، عمومی، پمپ و فن.</li>
              <li><strong>سری‌های SINAMICS G120 / G120C:</strong> درایوهای ماژولار و یکپارچهٔ صنعتی برای خطوط تولید و کنترل بارهای گشتاور ثابت.</li>
              <li><strong>سری SINAMICS S120:</strong> سیستم‌های پیشرفتهٔ کنترل موقعیت، چندمحوره و سروو صنعتی.</li>
              <li><strong>خانوادهٔ MICROMASTER (سری‌های 420، 430 و 440):</strong> درایوهای باسابقه و رایج در خطوط صنعتی قدیمی و تابلوهای آسانسوری.</li>
            </ul>
            <h3>چرا بررسی پلاک و کد فنی کامل (MLFB) دستگاه ضروری است؟</h3>
            <p>در پلتفرم‌های زیمنس، ساختار ماژولار (تفکیک ماژول کنترلر CU از ماژول قدرت PM) و تفاوت فریم‌ورها باعث می‌شود معنای یک کد خطا در سری‌های مختلف یکسان نباشد؛ برای نمونه، کدهایی مانند F0001 یا F0002 در MICROMASTER ساختار متفاوتی نسبت به خطاهای سری SINAMICS (مانند F07xxx یا F30xxx) دارند. ازاین‌رو، عیب‌یابی تخصصی در الکتروگلد با بررسی شماره‌سفارش کامل دستگاه (کد نامبر یا MLFB)، توان نامی، نسخهٔ فریم‌ور و تاریخچهٔ خطاهای ثبت‌شده (Fault Buffer) آغاز می‌شود تا علت ریشه‌ای خطا از میان خطاهای سخت‌افزاری برد، اضافه‌بار موتور و نوسانات تغذیهٔ شبکه به‌دقت مشخص شود.</p>
        """,
        "en": """
            <p><strong>Specialist diagnostics and repair for Siemens inverters and drives (SINAMICS and MICROMASTER)</strong></p>
            <p>Siemens offers drive families and engineering platforms for light- and heavy-duty applications and motion control. Identifying the exact family is the first step in a sound diagnosis:</p>
            <ul>
              <li><strong>SINAMICS V20:</strong> light-duty, general-purpose applications, pumps and fans.</li>
              <li><strong>SINAMICS G120 / G120C:</strong> modular and compact industrial drives for production lines and constant-torque loads.</li>
              <li><strong>SINAMICS S120:</strong> advanced positioning, multi-axis and industrial servo systems.</li>
              <li><strong>MICROMASTER 420, 430 and 440:</strong> established drive families still found in older industrial lines and elevator panels.</li>
            </ul>
            <h3>Why the complete model number (MLFB) matters</h3>
            <p>Siemens platforms are modular (for example, a control unit (CU) paired with a power module (PM)), and firmware varies by family. A fault code therefore does not necessarily have the same meaning across series. For example, F0001 or F0002 on a MICROMASTER may be interpreted differently from SINAMICS codes such as F07xxx or F30xxx. ElectroGold starts by recording the full order number (MLFB), rated power, firmware version and fault buffer. This helps distinguish a board-level fault from motor overload or an unstable supply and target the root cause.</p>
        """,
    },
    "delta": {
        "fa": """
            <p><strong>عیب‌یابی و تعمیر تخصصی انواع اینورتر و درایو دلتا (Delta VFD)</strong></p>
            <p>کمپانی دلتا طیف وسیعی از کنترل‌کننده‌های دور موتور را برای کاربردهای کامپکت، سنگین‌کار و سیستم‌های حرکتی ارائه داده است:</p>
            <h3>سری‌های کامپکت و عمومی</h3>
            <p>VFD-EL، VFD-L و مدل مدرن و پرکاربرد MS300 / MH300 برای کنترل پمپ، فن و ماشین‌آلات صنعتی.</p>
            <h3>سری‌های با گشتاور بالا و سنگین‌کار</h3>
            <p>C2000 Plus و سری‌های باسابقه مانند VFD-B و VFD-F برای خطوط تولید پیوسته و اکسترودرها.</p>
            <h3>سری‌های تخصصی آسانسور و کنترل موقعیت</h3>
            <p>VFD-VL و VFD-ED مجهز به کارت‌های فیدبک انکودر و مدارات حلقه‌بسته (Closed-loop).</p>
            <h3>چرا بررسی شرایط و لحظهٔ وقوع خطا در دلتا حیاتی است؟</h3>
            <p>هرچند درایوهای دلتا کدهای خطای مشترکی مانند oc (اضافه‌جریان)، ov (اضافه‌ولتاژ)، Lv (کاهش ولتاژ باس DC) یا oL (اضافه‌بار) دارند، اما رفتار درایو در لحظهٔ خطا کاملاً متفاوت است؛ برای مثال:</p>
            <ul>
              <li><strong>خطای ocA (اضافه‌جریان در شتاب‌گیری):</strong> غالباً به اتصال‌کوتاه خروجی، خرابی ماژول قدرت (IGBT) یا تنظیم نادرست شیب شتاب برمی‌گردد.</li>
              <li><strong>خطای ovd (اضافه‌ولتاژ در کاهش سرعت):</strong> نشان‌دهندهٔ برگشت انرژی ژنراتوری موتور به باس DC، خرابی یونیت ترمز داخلی یا سوختن مقاومت ترمز است.</li>
            </ul>
            <h3>فرایند پذیرش و عیب‌یابی</h3>
            <p>در الکتروگلد، پذیرش با ثبت پلاک کامل (مانند VFD075C43A)، نوع بار و شرایط رخداد خطا (هنگام استارت، کار دائم یا ترمزگیری) آغاز می‌شود. سپس برد کنترل، مدار درایور گیت‌ها، سلامت ماژول IGBT، خازن‌های باس DC و سنسورهای جریان به‌صورت مجزا تست شده و پس از رفع عیب در سطح قطعه، درایو زیر بار نامی شبیه‌سازی و تحویل داده می‌شود.</p>
        """,
        "en": """
            <p><strong>Specialist diagnostics and repair for Delta inverters and drives (Delta VFD)</strong></p>
            <p>Delta offers a broad range of motor-speed controllers for compact, heavy-duty and motion-control applications:</p>
            <h3>Compact and general-purpose families</h3>
            <p>VFD-EL, VFD-L and the modern MS300 / MH300 families serve pumps, fans and industrial machinery.</p>
            <h3>High-torque and heavy-duty families</h3>
            <p>C2000 Plus and established series such as VFD-B and VFD-F are used in continuous production lines and extruders.</p>
            <h3>Elevator and position-control families</h3>
            <p>VFD-VL and VFD-ED support elevator and motion applications with encoder-feedback and closed-loop options.</p>
            <h3>Why fault timing matters on Delta drives</h3>
            <p>Delta families share some fault labels, such as oc (overcurrent), ov (overvoltage), Lv (DC-bus undervoltage) and oL (overload), but the behavior and diagnostic path depend on the exact series. For example:</p>
            <ul>
              <li><strong>ocA (acceleration overcurrent):</strong> may relate to an output short, a power-module issue such as an IGBT fault, or an unsuitable acceleration ramp.</li>
              <li><strong>ovd (deceleration overvoltage):</strong> can indicate regenerative motor energy returning to the DC bus, or a braking-unit/resistor issue.</li>
            </ul>
            <h3>Intake and diagnostic process</h3>
            <p>ElectroGold records the full nameplate (for example, VFD075C43A), load type and fault conditions (startup, steady operation or braking). The control board, gate-driver circuitry, IGBT module, DC-bus capacitors and current sensors are then assessed separately. After repair, the drive is function-tested under a simulated rated load.</p>
        """,
    },
}


for _brand in BRANDS:
    _guide = BRAND_PAGE_GUIDES.get(_brand["slug"])
    if not _guide:
        continue
    _intro_override = BRAND_PAGE_INTRO_HTML.get(_brand["slug"], {})
    _brand["content_fa"] = (
        (_intro_override.get("fa") or "".join(
            f"<p>{html.escape(paragraph)}</p>"
            for paragraph in _guide["intro_fa"].split("\n\n")
        ))
        + "<h2>مدل‌های رایج و کاربردها</h2>"
        + _brand_reference_table(("سری / مدل", "کاربرد اصلی", "ویژگی و وضعیت بازار"), _guide["models_fa"])
        + "<h2>کدهای خطا و محور عیب‌یابی</h2>"
        + _brand_reference_table(("مدل مرتبط", "کد و عنوان خطا", "علت محتمل", "محور بررسی و تعمیر"), _guide["faults_fa"], errors=True, related_label="مقالهٔ مرتبط")
        + "<p><strong>یادآوری:</strong> معنی کد و حدود حفاظتی بین مدل‌ها و نسخه‌ها فرق می‌کند. علت‌ها محتمل‌اند؛ منوال همان دستگاه مرجع نهایی است و اندازه‌گیری داخل درایو باید توسط تعمیرکار واجد صلاحیت انجام شود.</p>"
    )
    _brand["content_en"] = (
        (_intro_override.get("en") or "".join(
            f"<p>{html.escape(paragraph)}</p>"
            for paragraph in _guide["intro_en"].split("\n\n")
        ))
        + "<h2>Common models and applications</h2>"
        + _brand_reference_table(("Series / model", "Main application", "Features and market note"), _guide["models_en"])
        + "<h2>Fault codes and diagnostic focus</h2>"
        + _brand_reference_table(("Related model", "Code and fault", "Possible cause", "Repair focus"), _guide["faults_en"], errors=True, related_label="Read guide")
        + "<p><strong>Note:</strong> Codes and protection limits vary by model and revision. Causes are possibilities; the exact manual is authoritative. Internal measurements should be performed only by a qualified repair technician.</p>"
    )


def _brand_profile_html(slug, lang):
    profile = BRAND_PROFILE_DATA[slug]
    fa = lang == "fa"
    country = profile["country_fa" if fa else "country_en"]
    applications = profile["uses_fa" if fa else "uses_en"]
    if fa:
        return (
            f"<p><strong>خاستگاه برند:</strong> {html.escape(country)}</p>"
            f"<p><strong>کاربردهای اصلی:</strong> {html.escape(applications)}</p>"
        )
    return (
        f"<p><strong>Country of origin:</strong> {html.escape(country)}</p>"
        f"<p><strong>Main applications:</strong> {html.escape(applications)}</p>"
    )


def _brand_intro_html(slug, lang):
    fa = lang == "fa"
    override = BRAND_PAGE_INTRO_HTML.get(slug, {}).get(lang)
    if override:
        return override
    return _brand_generated_intro_html(slug, lang)


def _brand_generated_intro_html(slug, lang):
    """Build the Siemens/Delta-style overview for brands without bespoke copy."""
    fa = lang == "fa"
    brand = next(item for item in BRANDS if item["slug"] == slug)
    rows = BRAND_MODEL_TABLES[slug]["fa" if fa else "en"]
    index = 0 if fa else 1
    name = brand["name_fa" if fa else "name_en"]
    english_name = brand["name_en"]
    category = brand["category"]

    if fa:
        equipment = {
            "elevator": "درایوهای آسانسوری",
            "industrial": "درایوهای صنعتی",
            "solar": "اینورترهای خورشیدی",
        }.get(category, "درایوها و اینورترهای")
        model_note = {
            "elevator": "نوع موتور، فیدبک انکودر، فرمان ترمز و زمان رخداد خطا باید با مدل نصب‌شده و شرایط حرکت آسانسور تطبیق داده شوند.",
            "industrial": "توان و نوع بار، مشخصات موتور و زمان‌های شتاب و توقف را کنار کد خطا ثبت کنید؛ تنظیمات یک سری را بدون بررسی به سری دیگر منتقل نکنید.",
            "solar": "نوع اتصال (متصل به شبکه، هیبرید یا مستقل)، ولتاژ رشته‌های پنل و سازگاری باتری در مدل‌های مختلف یکسان نیست؛ پیکربندی واقعی سامانه را ثبت کنید.",
        }.get(category, "مشخصات پلاک، پیکربندی دستگاه و شرایط رخداد را پیش از انتخاب مسیر عیب‌یابی ثبت کنید.")
        model_items = "".join(
            "<li><strong>"
            + html.escape(str(model))
            + ":</strong> "
            + html.escape(str(application))
            + (" — " + html.escape(str(note)) if note else "")
            + "</li>"
            for model, application, note in rows
        )
        return (
            f"<p><strong>عیب‌یابی و تعمیر تخصصی {equipment} {html.escape(name)} ({html.escape(english_name)})</strong></p>"
            + f"<p>{html.escape(BRAND_INTRO_COPY[slug][index])}</p>"
            + "<h3>خانواده‌مدل‌ها و کاربردهای شاخص</h3><ul>"
            + model_items
            + "</ul>"
            + "<h3>روش عیب‌یابی</h3>"
            + f"<p>{html.escape(BRAND_INTRO_DETAILS[slug][index])}</p>"
            + f"<p>{html.escape(BRAND_DIAGNOSTIC_CONTEXT[slug][index])}</p>"
            + "<h3>چرا مدل دقیق و شرایط رخداد خطا مهم است؟</h3>"
            + f"<p>{html.escape(model_note)} ثبت شمارهٔ کامل مدل، کد خطا و زمان بروز، مبنای تطبیق با راهنمای همان خانواده و انتخاب مسیر بررسی است.</p>"
        )

    equipment = {
        "elevator": "elevator drives",
        "industrial": "industrial drives",
        "solar": "solar inverters",
    }.get(category, "drives and inverters")
    model_note = {
        "elevator": "Motor type, encoder feedback, brake commands and fault timing should be matched to the installed model and elevator-motion conditions.",
        "industrial": "Record motor and load ratings, acceleration/deceleration timing and the fault code; do not transfer settings between series without verification.",
        "solar": "Grid-tied, hybrid and off-grid configurations differ, as do PV-string voltages and battery compatibility; record the actual system configuration.",
    }.get(category, "Record the nameplate, unit configuration and event conditions before selecting a diagnostic path.")
    model_items = "".join(
        "<li><strong>"
        + html.escape(str(model))
        + ":</strong> "
        + html.escape(str(application))
        + (" — " + html.escape(str(note)) if note else "")
        + "</li>"
        for model, application, note in rows
    )
    return (
        f"<p><strong>Specialist diagnostics and repair for {html.escape(name)} {equipment}</strong></p>"
        + f"<p>{html.escape(BRAND_INTRO_COPY[slug][index])}</p>"
        + "<h3>Key model families and applications</h3><ul>"
        + model_items
        + "</ul>"
        + "<h3>Diagnostic approach</h3>"
        + f"<p>{html.escape(BRAND_INTRO_DETAILS[slug][index])}</p>"
        + f"<p>{html.escape(BRAND_DIAGNOSTIC_CONTEXT[slug][index])}</p>"
        + "<h3>Why the exact model and fault conditions matter</h3>"
        + f"<p>{html.escape(model_note)} Record the complete model number, fault code and timing to match the case to the manual for that family and select the appropriate diagnostic path.</p>"
    )


def _brand_repair_process_html(slug, lang):
    fa = lang == "fa"
    context = BRAND_DIAGNOSTIC_CONTEXT[slug][0 if fa else 1]
    if fa:
        return (
            "<h2>روند پذیرش و عیب‌یابی</h2>"
            "<p>ابتدا مدل، کاربرد، کد خطا و زمان رخداد ثبت می‌شود؛ سپس شرایط بیرونی و اتصالات بررسی می‌شوند. ارزیابی مدارهای داخلی و آزمون پس از تعمیر، در صورت نیاز و متناسب با مدل انجام می‌شود.</p>"
            f"<p>{html.escape(context)}</p>"
        )
    return (
        "<h2>Intake and diagnostic process</h2>"
        "<p>First record the model, application, fault code and timing, then check external conditions and connections. Internal circuits and post-repair operation are assessed where indicated and as appropriate to the model.</p>"
        f"<p>{html.escape(context)}</p>"
    )


def _brand_information_checklist_html(lang):
    if lang == "fa":
        return """
            <h2>برای بررسی دستگاه چه اطلاعاتی بفرستید؟</h2>
            <ul>
              <li>عکس واضح پلاک و شمارهٔ کامل مدل یا سفارش.</li>
              <li>عکس یا متن دقیق کد/پیام خطا و سابقهٔ خطا، اگر در دسترس است.</li>
              <li>زمان رخداد: راه‌اندازی، کار مداوم، تغییر بار یا توقف؛ همراه با شرح کوتاه علائم.</li>
              <li>نوع کاربرد و تجهیزات متصل، مانند موتور، کنترلر یا باتری در صورت مرتبط بودن.</li>
            </ul>
        """
    return """
        <h2>What to send for an assessment</h2>
        <ul>
          <li>A clear photo of the nameplate and full model or order number.</li>
          <li>A photo or exact transcription of the fault code/message and fault history, if available.</li>
          <li>When it occurs: startup, steady operation, load change or stopping, with a short symptom description.</li>
          <li>The application and connected equipment, such as a motor, controller or battery where relevant.</li>
        </ul>
    """


def _brand_related_resources_html(slug, lang):
    fa = lang == "fa"
    articles = BRAND_FAULT_ARTICLE_SETS.get(slug, [])
    if slug in BRAND_PAGE_GUIDES:
        linked_slugs = [
            row[-1]
            for row in BRAND_PAGE_GUIDES[slug]["faults_fa"]
            if row[-1]
        ]
        known_articles = {article["slug"]: article for article in articles}
        articles = [known_articles[item] for item in dict.fromkeys(linked_slugs) if item in known_articles]
    official_url = html.escape(BRAND_PROFILE_DATA[slug]["official_url"], quote=True)
    if fa:
        links = "".join(
            f'<li><a href="../articles/{html.escape(article["slug"], quote=True)}">{html.escape(article["title_fa"])}</a></li>'
            for article in articles
        )
        if not links:
            links = "<li>مقالهٔ اختصاصی دیگری برای این برند در محتوای فعلی ثبت نشده است.</li>"
        manual = ""
        reference = BRAND_MODEL_FAULT_TABLES.get(slug)
        if reference:
            manual_url = html.escape(reference["source_url"], quote=True)
            manual = f'<li><a href="{manual_url}" target="_blank" rel="noopener noreferrer">دفترچهٔ سری مرجع جدول خطا</a></li>'
        return (
            "<h2>مقالات و منابع</h2><ul>"
            + links + manual
            + f'<li><a href="{official_url}" target="_blank" rel="noopener noreferrer">وب‌سایت رسمی سازنده</a></li>'
            + "</ul>"
        )
    links = "".join(
        f'<li><a href="../articles/{html.escape(article["slug"], quote=True)}">{html.escape(article["title_en"])}</a></li>'
        for article in articles
    )
    if not links:
        links = "<li>No additional brand-specific article is currently listed on this site.</li>"
    manual = ""
    reference = BRAND_MODEL_FAULT_TABLES.get(slug)
    if reference:
        manual_url = html.escape(reference["source_url"], quote=True)
        manual = f'<li><a href="{manual_url}" target="_blank" rel="noopener noreferrer">Reference-series fault manual</a></li>'
    return (
        "<h2>Articles and references</h2><ul>"
        + links + manual
        + f'<li><a href="{official_url}" target="_blank" rel="noopener noreferrer">Manufacturer’s official website</a></li>'
        + "</ul>"
    )


def _brand_faq_html(slug, lang):
    fa = lang == "fa"
    brand = next(item for item in BRANDS if item["slug"] == slug)
    name = brand["name_fa" if fa else "name_en"]
    if fa:
        return (
            "<h2>پرسش‌های متداول</h2>"
            "<h3>برای تشخیص مدل دقیق چه چیزی لازم است؟</h3>"
            f"<p>از {html.escape(name)}، عکس پلاک و شمارهٔ کامل مدل را بفرستید؛ نام برند به‌تنهایی برای انتخاب جدول خطا کافی نیست.</p>"
            "<h3>آیا کد خطا در همهٔ سری‌های این برند معنی یکسانی دارد؟</h3>"
            "<p>خیر. کد، پیام، نسخهٔ دستگاه و زمان رخداد باید با دفترچهٔ همان سری تطبیق داده شوند؛ از تعمیم کد یک مدل به مدل دیگر خودداری کنید.</p>"
        )
    return (
        "<h2>Frequently asked questions</h2>"
        "<h3>What is needed to identify the exact model?</h3>"
        f"<p>For {html.escape(name)}, send a clear nameplate photo and the full model number; the brand name alone is not enough to select a fault table.</p>"
        "<h3>Does a fault code mean the same thing across every series?</h3>"
        "<p>No. Match the code, message, unit revision and timing to the manual for that series; do not transfer a code interpretation from one model to another.</p>"
    )


def _brand_guide_fault_html(slug, lang):
    guide = BRAND_PAGE_GUIDES[slug]
    fa = lang == "fa"
    if fa:
        return (
            _brand_reference_table(
                ("مدل مرتبط", "کد و عنوان خطا", "علت محتمل", "محور بررسی و تعمیر"),
                guide["faults_fa"], errors=True, related_label="مقالهٔ مرتبط",
            )
            + "<p><strong>یادآوری:</strong> معنی کد و حدود حفاظتی بین مدل‌ها و نسخه‌ها فرق می‌کند. علت‌ها محتمل‌اند؛ منوال همان دستگاه مرجع نهایی است و اندازه‌گیری داخل درایو باید توسط تعمیرکار واجد صلاحیت انجام شود.</p>"
        )
    return (
        _brand_reference_table(
            ("Related model", "Code and fault", "Possible cause", "Repair focus"),
            guide["faults_en"], errors=True, related_label="Read guide",
        )
        + "<p><strong>Note:</strong> Codes and protection limits vary by model and revision. Causes are possibilities; the exact manual is authoritative. Internal measurements should be performed only by a qualified repair technician.</p>"
    )


def _brand_page_body_html(slug, lang):
    fa = lang == "fa"
    profile = BRAND_PROFILE_DATA[slug]
    model_rows = BRAND_MODEL_TABLES[slug]["fa" if fa else "en"]
    fault_summary = profile["faults_fa" if fa else "faults_en"]
    official_url = html.escape(profile["official_url"], quote=True)
    if fa:
        model_table = _brand_reference_table(("سری / مدل", "کاربرد اصلی", "توضیح"), model_rows)
        codes = (
            _brand_guide_fault_html(slug, lang)
            if slug in BRAND_PAGE_GUIDES
            else _brand_current_fault_html(slug, lang)
        )
        if slug == "yaskawa":
            return (
                "<h2>معرفی برند و ویژگی‌ها</h2>"
                "<p>درایوهای ساخت کمپانی یاسکاوا ژاپن از بالاترین استانداردهای کنترلی و دوام سخت‌افزاری برخوردارند. در پروژه‌های اتوماسیون و به‌ویژه صنعت آسانسور، مدل شاخص L1000A یکی از رایج‌ترین درایوهای نصب‌شده در پروژه‌های مدرن و نوسازی‌شده کشور برای کنترل دقیق موتورهای گیربکس‌دار و گیرلس (مگنت دائم) به شمار می‌رود.</p>"
                "<h2>روش عیب‌یابی در الکتروگلد</h2>"
                "<p>عیب‌یابی درایوهای یاسکاوا نیازمند بررسی چندوجهی است:</p>"
                "<ul>"
                "<li><strong>در کاربردهای آسانسوری:</strong> بررسی هماهنگی سیگنال‌های فیدبک انکودر (PG)، توالی فرمان ترمز مکانیکی و شیب شتاب و توقف، پیش‌نیاز تحلیل خطاست.</li>"
                "<li><strong>در کاربردهای صنعتی:</strong> ارزیابی رفتار گشتاور، اضافه‌بار و پایداری باس DC در شرایط واقعی بار مد نظر قرار می‌گیرد.</li>"
                "<li>در صورت بروز خطاهای مدار قدرت یا سوختگی قطعات، درایو در محیط کارگاه باز شده و سلامت ماژول‌های قدرت (IGBT)، بردهای راه‌انداز گیت (Gate Driver) و مدار شارژ اولیه با تجهیزات اندازه‌گیری دقیق ارزیابی می‌شود.</li>"
                "</ul>"
                "<h2>مدل‌ها و ملاحظات فنی پذیرش</h2>"
                "<p>با توجه به تنوع کد سفارش و نسخه‌های سخت‌افزاری درایوهای یاسکاوا در بازار، مبنای پذیرش فنی و عیب‌یابی در الکتروگلد بر پایهٔ پلاک مشخصات و پارت‌نامبر دقیق دستگاه (Model Code) است. از آن‌جا که تنظیمات پارامتری، ظرفیت جریان‌دهی و نوع بردهای فیدبک در هر کد فنی متفاوت است، بررسی با ثبت عکس پلاک و شرایط لحظهٔ رخداد خطا آغاز می‌شود تا فرایند تست و تعمیر بر پایهٔ مستندات فنی و راهنمای رسمی همان مدل پیاده‌سازی گردد.</p>"
                + "<h2>خطاهای متداول و زمان بروز</h2>"
                + f"<p>{html.escape(fault_summary)}</p>"
                + "<p>این موارد محورهای عیب‌یابی‌اند، نه رتبه‌بندی آماری خرابی. شرایط رخداد و مدل دقیق را کنار کد ثبت کنید.</p>"
                + "<h2>کدهای خطا و محور عیب‌یابی</h2>"
                + codes
                + "<p>تفسیر کد به مدل و نسخهٔ دستگاه وابسته است؛ دفترچهٔ همان سری مرجع نهایی است.</p>"
                + _brand_repair_process_html(slug, lang)
                + _brand_information_checklist_html(lang)
                + _brand_related_resources_html(slug, lang)
                + _brand_faq_html(slug, lang)
            )
        return (
            "<h2>معرفی برند</h2>"
            + _brand_intro_html(slug, lang)
            + _brand_profile_html(slug, lang)
            + "<h2>مدل‌ها و کاربردها</h2>"
            + "<h3>مدل‌های مستند در بازار ایران</h3>"
            + "<p>در داده‌های فعلی سایت، فهرست مستند و قابل استنادی از مدل‌های واردشده یا موجود در بازار ایران برای این برند ثبت نشده است؛ بنابراین مدل جهانی را به‌عنوان مدل وارداتی معرفی نمی‌کنیم.</p>"
            + "<h3>نمونه‌های خانواده‌مدل در سبد جهانی</h3>"
            + model_table
            + "<p>کاربردها در سطح خانواده بیان شده‌اند؛ انتخاب نهایی به شماره‌مدل، توان و پیکربندی دستگاه وابسته است.</p>"
            + "<h2>خطاهای متداول و زمان بروز</h2>"
            + f"<p>{html.escape(fault_summary)}</p>"
            + "<p>این موارد محورهای عیب‌یابی‌اند، نه رتبه‌بندی آماری خرابی. شرایط رخداد و مدل دقیق را کنار کد ثبت کنید.</p>"
            + "<h2>کدهای خطا و محور عیب‌یابی</h2>"
            + codes
            + "<p>تفسیر کد به مدل و نسخهٔ دستگاه وابسته است؛ دفترچهٔ همان سری مرجع نهایی است.</p>"
            + _brand_repair_process_html(slug, lang)
            + _brand_information_checklist_html(lang)
            + _brand_related_resources_html(slug, lang)
            + _brand_faq_html(slug, lang)
        )

    model_table = _brand_reference_table(("Series / model", "Typical application", "Notes"), model_rows)
    codes = (
        _brand_guide_fault_html(slug, lang)
        if slug in BRAND_PAGE_GUIDES
        else _brand_current_fault_html(slug, lang)
    )
    return (
        "<h2>Brand overview</h2>"
        + _brand_intro_html(slug, lang)
        + _brand_profile_html(slug, lang)
        + "<h2>Models and applications</h2>"
        + "<h3>Models documented in the Iranian market</h3>"
        + "<p>The current site data does not contain a documented, verifiable list of models imported into or available in Iran for this brand, so global models are not presented as Iranian imports.</p>"
        + "<h3>Examples from the global product portfolio</h3>"
        + model_table
        + "<p>Applications are described at family level; selection depends on the exact model, rating and configuration.</p>"
        + "<h2>Common fault scenarios and timing</h2>"
        + f"<p>{html.escape(fault_summary)}</p>"
        + "<p>These are diagnostic areas, not a statistical failure ranking. Record the operating conditions and exact model with the code.</p>"
        + "<h2>Fault codes and diagnostic focus</h2>"
        + codes
        + "<p>Code interpretation depends on the exact model and revision; the manual for that series is authoritative.</p>"
        + _brand_repair_process_html(slug, lang)
        + _brand_information_checklist_html(lang)
        + _brand_related_resources_html(slug, lang)
        + _brand_faq_html(slug, lang)
    )


def _brand_current_fault_html(slug, lang):
    fa = lang == "fa"
    model_table = BRAND_MODEL_FAULT_TABLES.get(slug)
    if model_table:
        model_name = html.escape(model_table["model_fa" if fa else "model_en"])
        source_url = html.escape(model_table["source_url"], quote=True)
        rows = [
            (code, meaning_fa if fa else meaning_en)
            for code, meaning_fa, meaning_en in model_table["rows"]
        ]
        if fa:
            return (
                f"<h3>سری مرجع: {model_name}</h3>"
                + _brand_reference_table(
                    ("مدل / سری", "کد / عنوان خطا", "معنی یا علت محتمل", "محور عیب‌یابی"),
                    [(model_name, code, meaning, "تطبیق کد با همین مدل و مراجعه به دفترچهٔ مرجع") for code, meaning in rows],
                )
                + "<p>این کدها مربوط به سری مرجع درج‌شده در جدول‌اند؛ در نسل‌ها و مدل‌های دیگر همان برند ممکن است متفاوت باشند. فهرست، جدول مستندات سازنده است و رتبه‌بندی آماری فراوانی خرابی نیست.</p>"
                + f'<p><a href="{source_url}" target="_blank" rel="noopener noreferrer">راهنمای مرجع این سری</a></p>'
            )
        return (
            f"<h3>Reference series: {model_name}</h3>"
            + _brand_reference_table(
                ("Model / series", "Code / fault title", "Meaning or possible cause", "Diagnostic focus"),
                [(model_name, code, meaning, "Match the code to this model and consult its reference manual") for code, meaning in rows],
            )
            + "<p>These codes apply to the representative series listed above; other models and revisions may differ. This is a manufacturer-documented list, not a statistical ranking of failure frequency.</p>"
            + f'<p><a href="{source_url}" target="_blank" rel="noopener noreferrer">Reference manual for this series</a></p>'
        )

    if slug in BRAND_PAGE_GUIDES:
        # These pages already contain model-specific fault tables.
        return ""
    articles = BRAND_FAULT_ARTICLE_SETS.get(slug, [])
    if not articles:
        if fa:
            return (
                "<h3>کدهای خطای مستند در سایت</h3>"
                "<p>در محتوای فعلی سایت، فهرست کد خطای مشخصی برای این برند ثبت نشده است. برای جلوگیری از درج کد حدسی، جدول کدها تا زمان افزودن منبع معتبر نمایش داده نمی‌شود.</p>"
            )
        return (
            "<h3>Fault codes documented on this site</h3>"
            "<p>No brand-specific fault-code list is currently documented on this site. To avoid guessing, a code table is not shown until a reliable source is added.</p>"
        )

    if fa:
        rows = [
            (
                "در مقاله مشخص نشده؛ پلاک بررسی شود",
                article["title_fa"].replace("SolarX", "SolaX Power").replace("سولارکس", "سولاکس"),
                "شرح و علت در مقالهٔ مرتبط",
                "با مدل و شرایط رخداد تطبیق دهید",
                (article["slug"], "مقالهٔ مرتبط"),
            )
            for article in articles
        ]
        return (
            "<h3>کدها و خطاهای درج‌شده در محتوای فعلی</h3>"
            + _brand_reference_table(("مدل / سری", "کد / عنوان خطا", "علت یا موضوع راهنمای موجود", "محور عیب‌یابی"), rows, errors=True)
            + "<p>این جدول فقط مواردی را خلاصه می‌کند که هم‌اکنون در راهنماهای سایت آمده‌اند؛ عنوان‌هایی که کد عددی یا حرفی ندارند، با همان نام خطا درج شده‌اند. معنی و کاربرد هر کد به مدل دستگاه وابسته است.</p>"
        )

    rows = [
        (
            "Not specified in article; check nameplate",
            article["title_en"].replace("SolarX", "SolaX Power"),
            "See linked article for details",
            "Match to model and event conditions",
            (article["slug"], "Read guide"),
        )
        for article in articles
    ]
    return (
        "<h3>Faults listed in the current site content</h3>"
        + _brand_reference_table(("Model / series", "Code / fault title", "Cause or current guide topic", "Diagnostic focus"), rows, errors=True, related_label="Read guide")
        + "<p>This table summarizes only items already covered by site guides. Fault titles without an alphanumeric code remain listed by their existing name. Code meaning and applicability depend on the exact model.</p>"
    )


for _brand in BRANDS:
    _brand["content_fa"] = _brand_page_body_html(_brand["slug"], "fa")
    _brand["content_en"] = _brand_page_body_html(_brand["slug"], "en")

BRAND_ORDER = {slug: index for index, slug in enumerate((
    "siemens", "delta", "yaskawa", "ls", "fuji", "danfoss", "abb", "inovance",
    "monarch", "kyuma", "hpmont", "growatt", "solarx",
    "voltronic", "sma", "fronius", "huawei", "sungrow", "goodwe", "solis", "sofar", "must",
))}

ARTICLES = [    {
        "slug": "delta-inverter-ov-overvoltage-error-analysis",
        "title_fa": "تحلیل تخصصی خطای OV (Overvoltage) در اینورترهای دلتا؛ چرا درایو شما «اضافه ولتاژ» می‌گیرد؟",
        "title_en": "Technical Analysis of OV (Overvoltage) Error in Delta Inverters",
        "excerpt_fa": "بررسی علل بروز خطای اضافه ولتاژ (OV) در اینورترهای دلتا، خرابی مقاومت ترمز، چاپر و نحوه رفع پایدار آن در مرکز تخصصی الکتروگلد.",
        "excerpt_en": "Comprehensive analysis of Delta inverter Overvoltage (OV) faults, braking resistor issues, DC bus capacitor failures, and professional repairs.",
        "body_fa": """
            <p>خطای <strong>OV (Overvoltage)</strong> در اینورترهای دلتا یکی از مواردی است که اگر به درستی ریشه‌یابی نشود، می‌تواند باعث آسیب‌های جدی به درایو و حتی سوختن یونیت ترمز (Braking Unit) شود. بسیاری از کاربران تصور می‌کنند این خطا فقط مربوط به «نوسانات برق شبکه» است، اما در واقعیت، ماجرا اغلب در داخل خود سیستمِ شما در جریان است.</p>

            <h2>چرا درایو شما دچار OV می‌شود؟</h2>
            <p>این خطا زمانی رخ می‌دهد که ولتاژ در لینک DC (خازن‌های داخل درایو) از حد مجاز فراتر می‌رود. این اتفاق معمولاً در دو حالتِ رایج رخ می‌دهد:</p>
            <ol>
                <li><strong>زمانِ توقف (Deceleration):</strong> وقتی موتور می‌خواهد سریع متوقف شود، اینرسی بار باعث می‌شود موتور مانند یک ژنراتور عمل کرده و انرژی را به سمت درایو برگرداند (Regeneration). اگر درایو نتواند این انرژی را تخلیه کند، ولتاژ بالا می‌رود و خطای OV رخ می‌دهد.</li>
                <li><strong>نوسانات شبکه (Input Voltage):</strong> اگر ولتاژ شبکه ورودی به طور ناگهانی افزایش یابد، درایو برای محافظت از خود، خروجی را قطع کرده و خطای OV می‌دهد.</li>
            </ol>

            <h2>آیا مقاومت ترمزِ شما سوخته است؟</h2>
            <p>یکی از بیشترین مراجعات ما به <strong>الکتروگلد</strong>، مربوط به درایوهایی است که به دلیل خرابی مقاومت ترمز یا سوختن «چاپر ترمز» (Braking Chopper) داخل دستگاه، دائم خطای OV می‌دهند.</p>
            
            <div style="background-color: #fff3cd; border-right: 4px solid #ffeeba; padding: 12px; margin: 15px 0;">
                <strong>هشدار فنی:</strong> اگر درایو شما در زمان توقف یا کاهش سرعت (Ramp Down) خطا می‌دهد، احتمالاً مقاومت ترمز شما در مدار نیست یا یونیت ترمز داخلی درایو دچار مشکل شده است. تکرارِ استارت در این شرایط، فشار شدیدی به خازن‌های باس DC وارد می‌کند و می‌تواند باعث باد کردن یا نشت آن‌ها شود.
            </div>

            <div style="background-color: #f8d7da; border-right: 4px solid #f5c6cb; padding: 12px; margin: 15px 0;">
                <strong>هشدار ایمنی الزامی:</strong> لینک DC در اینورترهای دلتا حتی پس از خاموش شدنِ نمایشگر، تا مدتی ولتاژ خطرناکی را در خود نگه می‌دارد. هرگز قبل از اندازه‌گیری دقیق ولتاژ DC با مولتی‌متر و اطمینان از تخلیه کامل، اقدام به باز کردن درایو یا تعویض مقاومت ترمز نکنید. خطر برق‌گرفتگی در این بخش بسیار بالاست.
            </div>

            <h2>الکتروگلد چگونه مشکل OV شما را حل می‌کند؟</h2>
            <p>ما در الکتروگلد فقط به «ریست کردن» اکتفا نمی‌کنیم. برای رفع دائمی خطای OV، فرآیند زیر را در کارگاه انجام می‌دهیم:</p>
            <ul>
                <li><strong>تست عملکرد چاپر ترمز:</strong> بررسی می‌کنیم که آیا درایو واقعاً فرمانِ تخلیه انرژی به مقاومت را صادر می‌کند یا خیر.</li>
                <li><strong>آنالیز سلامت خازن‌های باس DC:</strong> خازن‌های مستهلک نمی‌توانند نوسانات ولتاژ را جذب کنند و خودشان عامل بروز خطای کاذب OV می‌شوند.</li>
                <li><strong>تنظیم پارامترهای ترمز:</strong> گاهی اوقات مشکل با اصلاحِ «زمانِ کاهش سرعت» (Decel Time) یا تنظیماتِ «ولتاژِ سطحِ ترمز» حل می‌شود.</li>
            </ul>

            <h2>آیا درایو دلتای شما در زمان توقف موتور خطا می‌دهد؟</h2>
            <p>اجازه ندهید این مشکل به آسیب‌های گران‌قیمتِ سخت‌افزاری تبدیل شود. کارشناسان ما آماده‌اند تا با تست دقیقِ مسیر تخلیه انرژی، درایو شما را به پایداری بازگردانند.</p>
        """,
        "body_en": """
            <p>An <strong>OV (overvoltage)</strong> indication can mean that a monitored voltage has exceeded the protection range for the installed Delta drive. The exact code, monitored circuit and braking arrangement vary by series; use the full model and its manual before interpreting the message.</p>
            <h2>Possible causes</h2>
            <ul>
                <li>Regenerative energy during deceleration or an overhauling load, where relevant to the application.</li>
                <li>An input-supply condition outside the permitted range.</li>
                <li>A braking circuit or voltage-sensing issue on models equipped with those functions.</li>
            </ul>
            <h2>Safe next steps</h2>
            <p>Record the exact drive model and when the alarm occurs. Do not open the inverter, measure the DC bus or change protection settings yourself; the bus may retain hazardous energy after shutdown. A qualified drive technician should compare the code and approved settings with the manual for that model.</p>
        """,
        "author": "تیم فنی الکتروگلد",
        "image_query": "delta inverter repair industrial drive electronics",
        "services": ["industrial-inverter-repair"],
        "brands": ["delta"],
        "seo_title_fa": "رفع خطای OV در اینورتر دلتا | تعمیر تخصصی درایو الکتروگلد",
        "seo_title_en": "Delta Inverter OV Error Repair | ElectroGold",
        "seo_description_fa": "علت خطای OV یا اضافه ولتاژ در درایو دلتا چیست؟ عیب‌یابی مقاومت ترمز، چاپر و تست خازن لینک DC در کارگاه تخصصی الکتروگلد.",
        "seo_description_en": "Troubleshoot and fix Delta inverter Overvoltage (OV) faults with ElectroGold's specialized drive repair and diagnostics.",
    },
]
ARTICLES[0].update(DELTA_OV_ARTICLE_SOURCE)
ARTICLES.extend(DELTA_ERROR_ARTICLES)
ARTICLES.extend(SIEMENS_ERROR_ARTICLES)
ARTICLES.extend(DANFOSS_ERROR_ARTICLES)
ARTICLES.extend(ABB_ERROR_ARTICLES)
ARTICLES.extend(YASKAWA_ERROR_ARTICLES)
ARTICLES.extend(SCHNEIDER_ERROR_ARTICLES)
ARTICLES.extend(GROWATT_ERROR_ARTICLES)
ARTICLES.extend(INVT_ERROR_ARTICLES)
ARTICLES.extend(QMA_ERROR_ARTICLES)
ARTICLES.extend(SOLARX_ERROR_ARTICLES)
ARTICLES.extend(GENERAL_COMPARISON_ARTICLES)
ARTICLES.append(SOLAR_IGBT_SUMMER_ARTICLE)
ARTICLES.append(ELEVATOR_INVERTER_LIFECYCLE_ARTICLE)
for _article in SIEMENS_ERROR_ARTICLES:
    _article["brands"] = ["siemens"]

# Fault-code guides link to the manufacturer's documentation, not to copied
# code lists. The note explicitly tells readers to select the exact series and
# revision because codes and safe procedures are not universal across a brand.
ERROR_GUIDE_REFERENCES = (
    ("qma-drive-", "https://usqma.com/en/download-center", "مرکز رسمی دریافت دفترچه‌های QMA", "QMA official download center"),
    ("danfoss-vlt-", DANFOSS_FC301_302_MANUAL_URL, "راهنمای رسمی VLT AutomationDrive FC 301/302", "VLT AutomationDrive FC 301/302 Operating Guide"),
    ("abb-drive-", "https://library.abb.com/", "کتابخانهٔ رسمی مستندات ABB", "ABB Library"),
    ("delta-inverter-", "https://downloadcenter.deltaww.com/en-US/DownloadCenter?CID=06", "مرکز رسمی دریافت دفترچه‌های درایو دلتا", "Delta official download center"),
    ("siemens-drive-", "https://support.industry.siemens.com/", "پشتیبانی رسمی زیمنس؛ جست‌وجو با مدل کامل درایو", "Siemens Industry Online Support; search by exact drive model"),
    ("yaskawa-drive-", "https://www.yaskawa.com/drivemanuals", "دفترچه‌های رسمی درایوهای یاسکاوا", "Yaskawa Drive Manuals"),
    ("schneider-drive-", "https://www.se.com/ww/en/download/", "مرکز رسمی دریافت مستندات اشنایدر الکتریک", "Schneider Electric download center"),
    ("growatt-solar-", "https://en.growatt.com/support/download", "مرکز رسمی دفترچه‌ها و راهنماهای Growatt", "Growatt official manuals and downloads"),
    ("invt-drive-", "https://invt.com/manual/p/6.html", "دفترچه‌های رسمی اینوت (INVT)", "INVT official manuals"),
    ("solarx-", "https://www.solaxpower.com/downloads.html", "دفترچه‌های رسمی SolaX؛ انتخاب بر اساس مدل", "SolaX official downloads; select the exact model"),
)

def _format_plain_article_body(raw):
    """Turn legacy plain-text source documents into semantic article sections."""
    raw = (raw or "").strip()
    if not raw or re.search(r"<\s*h[23]\b", raw, re.IGNORECASE):
        return raw
    if re.search(r"<\s*[a-z][^>]*>", raw, re.IGNORECASE):
        raw = re.sub(r"<\s*li\b[^>]*>", "• ", raw, flags=re.IGNORECASE)
        raw = re.sub(r"</\s*li\s*>", "\n", raw, flags=re.IGNORECASE)
        raw = re.sub(r"<\s*br\s*/?\s*>", "\n", raw, flags=re.IGNORECASE)
        raw = re.sub(r"</\s*p\s*>\s*<\s*p\b[^>]*>", "\n\n", raw, flags=re.IGNORECASE)
        raw = re.sub(r"</\s*(?:p|ul|ol|div|blockquote)\s*>", "\n\n", raw, flags=re.IGNORECASE)
        raw = html.unescape(re.sub(r"<[^>]+>", "", raw)).strip()
    blocks = [block.strip() for block in re.split(r"\n\s*\n", raw) if block.strip()]
    rendered = []
    index = 0
    heading_words = (
        "علت", "چرا", "راهکار", "راهنما", "مراحل", "ایمنی", "هشدار", "چه زمانی",
        "چه اطلاعاتی", "چک‌لیست", "پیشگیری", "نکته", "تست", "منبع", "What ",
        "Why ", "Possible ", "Safe ", "Safety", "Checks ", "How ",
    )
    while index < len(blocks):
        block = blocks[index]
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if lines and all(re.match(r"^(?:•|▪|-|–)\s+", line) for line in lines):
            items = "".join(
                f"<li>{html.escape(re.sub(r'^(?:•|▪|-|–)\s+', '', line))}</li>" for line in lines
            )
            rendered.append(f"<ul>{items}</ul>")
            index += 1
            continue
        numbered = [re.match(r"^(?:[0-9۰-۹]+[.)]|[الف-ی][.)])\s+(.+)$", line) for line in lines]
        if lines and all(numbered):
            items = "".join(f"<li>{html.escape(match.group(1))}</li>" for match in numbered if match)
            rendered.append(f"<ol>{items}</ol>")
            index += 1
            continue
        heading = (
            len(block) <= 140
            and (block.endswith((":", "؟", "?")) or block.startswith(heading_words))
            and not block.endswith((".", "!"))
        )
        if heading:
            rendered.append(f"<h2>{html.escape(block.rstrip(':؟? '))}</h2>")
        else:
            rendered.append(f"<p>{html.escape(block).replace(chr(10), '<br>')}</p>")
        index += 1
    return "\n".join(rendered)


def attach_fault_guide_references(records):
    for record in records:
        source = next((entry for entry in ERROR_GUIDE_REFERENCES if record["slug"].startswith(entry[0])), None)
        if source is None:
            continue
        prefix, url, label_fa, label_en = source
        record["body_fa"] = _format_plain_article_body(record.get("body_fa", ""))
        record["body_en"] = _format_plain_article_body(record.get("body_en", ""))
        record["article_type"] = "brand_specific"
        if prefix == "siemens-drive-" and not record.get("brands"):
            record["brands"] = ["siemens"]
        services = record.get("services", [])
        context = "elevator" if "elevator-inverter-repair" in services else "solar" if "solar-inverter-repair" in services else "industrial"
        href = html.escape(url, quote=True)
        if context == "elevator":
            opening_fa = "<p><strong>پیش از بررسی:</strong> معنی کد به مدل و کنترلر آسانسور وابسته است. اگر حرکت غیرعادی است، استفاده را متوقف و سرویسکار مجاز را خبر کنید؛ بررسی برقی یا مکانیکی را خودتان انجام ندهید.</p>"
            opening_en = "<p><strong>Before troubleshooting:</strong> fault meanings depend on the exact drive and elevator controller. If motion is abnormal, stop using the elevator and contact its qualified service provider; do not attempt electrical or mechanical checks yourself.</p>"
        elif context == "solar":
            opening_fa = "<p><strong>پیش از بررسی:</strong> معنی کد به مدل و نوع سامانه وابسته است. کابل‌های پنل ممکن است در روشنایی روز برق‌دار باشند؛ درپوش اینورتر را باز نکنید و کانکتور DC را زیر بار جدا نکنید.</p>"
            opening_en = "<p><strong>Before troubleshooting:</strong> fault meanings depend on the exact model and system type. PV cables may remain energized in daylight; do not open the inverter or disconnect DC connectors under load.</p>"
        else:
            opening_fa = "<p><strong>پیش از بررسی:</strong> معنی کد به سری و نسخهٔ درایو وابسته است. بازکردن دستگاه، اندازه‌گیری برقی یا تغییر پارامترهای حفاظتی را فقط به نیروی واجد صلاحیت و روش ایمنی محل بسپارید.</p>"
            opening_en = "<p><strong>Before troubleshooting:</strong> fault meanings depend on the drive series and revision. Opening the unit, electrical measurements and protection-setting changes are for qualified personnel following site safety procedures.</p>"
        if opening_fa not in record.get("body_fa", ""):
            record["body_fa"] = opening_fa + "\n" + record.get("body_fa", "")
        if opening_en not in record.get("body_en", ""):
            record["body_en"] = opening_en + "\n" + record.get("body_en", "")
        if url not in record.get("body_fa", ""):
            record["body_fa"] = (record.get("body_fa", "").rstrip() +
                f'\n<h2>تطبیق با دفترچهٔ رسمی مدل</h2><p>معنی کد، پارامترها و روش آزمون ممکن است بین سری‌ها و نسخه‌ها فرق کند. مدل کامل و کد نمایش‌داده‌شده را با مستندات همان دستگاه تطبیق دهید: <a href="{href}">{label_fa}</a>. این راهنما جایگزین دستورالعمل سازنده نیست.</p>')
        if url not in record.get("body_en", ""):
            record["body_en"] = (record.get("body_en", "").rstrip() +
                f'\n<h2>Confirm the exact model</h2><p>Fault meanings, parameters and test procedures can differ by series and revision. Match the full model and displayed code to the documentation for that unit: <a href="{href}">{label_en}</a>. This guide does not replace the manufacturer instructions.</p>')


attach_fault_guide_references(ARTICLES)
ARTICLE_SLUGS = {record["slug"] for record in ARTICLES}
MANAGED_ARTICLE_SLUGS = {
    "delta-inverter-ov-overvoltage-error-analysis",
    "delta-inverter-gf-ground-fault",
    "delta-inverter-oc-overcurrent",
    "delta-inverter-oh-overheat",
    "delta-inverter-ol-overload",
    "delta-inverter-ol1-motor-overload",
    "delta-inverter-orp-output-phase-loss",
    "delta-inverter-phl-phase-loss",
    "delta-inverter-uv-undervoltage",
    "delta-inverter-ef-external-fault",
    "siemens-drive-f0001-instantaneous-overcurrent",
    "siemens-drive-f0002-dc-bus-overvoltage",
    "siemens-drive-f0003-undervoltage",
    "siemens-drive-f0004-heatsink-overtemperature",
    "siemens-drive-f0011-motor-overtemperature",
    "siemens-drive-f0012-model-specific-fault",
    "siemens-drive-f0015-f90-code-meaning",
    "siemens-drive-f0020-input-phase-loss",
    "siemens-drive-f0021-output-phase-loss",
    "siemens-drive-f0085-external-fault",
    "danfoss-vlt-alarm-2-live-zero",
    "danfoss-vlt-alarm-4-mains-phase-loss",
    "danfoss-vlt-alarm-7-dc-overvoltage",
    "danfoss-vlt-alarm-8-dc-undervoltage",
    "danfoss-vlt-alarm-13-overcurrent",
    "danfoss-vlt-alarm-14-earth-fault",
    "danfoss-vlt-alarm-16-short-circuit",
    "danfoss-vlt-alarm-29-heatsink-temperature",
    "danfoss-vlt-alarm-33-inrush-fault",
    "danfoss-vlt-alarm-38-internal-fault",
    "abb-drive-communication-failure",
    "abb-drive-dc-bus-overvoltage",
    "abb-drive-encoder-feedback-fault",
    "abb-drive-encoder-feedback-loss",
    "abb-drive-ground-fault",
    "abb-drive-internal-hardware-fault",
    "abb-drive-motor-overload",
    "abb-drive-overcurrent",
    "abb-drive-overvoltage-diagnosis",
    "abb-drive-undervoltage",
    "yaskawa-drive-ef-external-fault",
    "yaskawa-drive-gf-ground-fault",
    "yaskawa-drive-lf-output-phase-loss",
    "yaskawa-drive-oc-dc-bus-overvoltage",
    "yaskawa-drive-oh1-heatsink-overtemperature",
    "yaskawa-drive-ol1-motor-overload",
    "yaskawa-drive-ol2-inverter-overload",
    "yaskawa-drive-ov-dc-bus-overvoltage",
    "yaskawa-drive-pf-input-phase-loss",
    "yaskawa-drive-uv1-dc-bus-undervoltage",
    "schneider-drive-lff",
    "schneider-drive-ocf",
    "schneider-drive-ohf",
    "schneider-drive-olf",
    "schneider-drive-osf",
    "schneider-drive-phf",
    "schneider-drive-scf",
    "schneider-drive-ssf",
    "schneider-drive-thf",
    "schneider-drive-usf",
    "growatt-solar-ce",
    "growatt-solar-ef",
    "growatt-solar-errfault",
    "growatt-solar-oc",
    "growatt-solar-of",
    "growatt-solar-oh",
    "growatt-solar-ol",
    "growatt-solar-ov",
    "growatt-solar-ug",
    "growatt-solar-uv",
    "invt-drive-overcurrent-oc",
    "invt-drive-communication-error",
    "invt-drive-encoder-error",
    "invt-drive-ground-fault-gf",
    "invt-drive-internal-error",
    "invt-drive-overheating-oh",
    "invt-drive-overload-ol",
    "invt-drive-overvoltage-ov",
    "invt-drive-phase-loss-pl",
    "invt-drive-undervoltage-uv",
    "solarx-battery-fault",
    "solarx-communication-error",
    "solarx-earth-fault-ef",
    "solarx-grid-fault-ac-error",
    "solarx-isolation-fault-iso",
    "solarx-load-output-fault",
    "solarx-overcurrent-oc",
    "solarx-overheating-oh",
    "solarx-pv-overvoltage",
    "solarx-pv-undervoltage",
    "qma-drive-brake-error-be",
    "qma-drive-communication-error-ce",
    "qma-drive-encoder-error",
    "qma-drive-ground-fault-ef",
    "qma-drive-overcurrent-oc",
    "qma-drive-overheating-oh",
    "qma-drive-speed-deviation-sd",
    "qma-drive-undervoltage-uv",
    "qma-drive-overvoltage-ov",
    "qma-drive-phase-loss-pl",
    "huawei-vs-sungrow-solar-inverter-comparison",
    "siemens-sinamics-vs-abb-acs-comparison",
    "delta-vs-invt-industrial-drive-comparison",
    "summer-solar-inverter-igbt-failure-causes-prevention",
    "extend-elevator-inverter-life-high-traffic-buildings",
}
NON_ERROR_ARTICLE_SLUGS = {
    "elevator-inverter-fault-codes",
    "industrial-vfd-maintenance",
    "growatt-solar-errors",
    "monarch-controller-guide",
}

# The image service is best effort; these URLs keep every rendered card useful
# during an outage, and are supplied to find_images without entering a DB
# transaction.
for _record in SERVICES:
    _record["image_url"] = SERVICE_IMAGE_URLS[_record["slug"]]
    _record["focus_keyword_fa"] = _record["title_fa"]
    _record["focus_keyword_en"] = _record["title_en"].lower()
for _record in BRANDS:
    _record["image_url"] = BRAND_LOGO_PATHS[_record["slug"]]
SITE_SETTINGS = [
    {"language": "fa", "site_title": "الکتروگلد", "tagline": "خدمات اینورتر، درایو و خورشیدی",
      "hero_title": "تعمیر تخصصی اینورتر آسانسور، درایو صنعتی و سانورتر خورشیدی",
      "hero_subtitle": "خدمات اینورتر آسانسور، درایوهای صنعتی و نیروگاه‌های خورشیدی و سانورتر؛ با عیب‌یابی دقیق و تست تخصصی.",
      "meta_description": "تعمیر تخصصی اینورتر آسانسور، درایو صنعتی و سانورتر خورشیدی در الکتروگلد؛ عیب‌یابی در سطح قطعه، تست زیر بار و گارانتی خدمات. برای ثبت درخواست تماس بگیرید.",
        "phone": "02140228578", "mobile": "09998703705", "email": "info@electrogold.ir",
         "address": "تهران، پاسداران، میدان فرخی یزدی، پلاک ۸، واحد ۶", "city": "تهران", "org_name": "الکتروگلد",
      "opening_hours_text": "شنبه تا پنجشنبه 8 الی 18"},
    {"language": "en", "site_title": "ElectroGold", "tagline": "Inverter, drive and solar services",
     "hero_title": "Elevator, industrial drive and solar inverter services",
     "hero_subtitle": "Elevator inverters, industrial drives, solar plants and inverters—with precise diagnostics and specialist testing.",
     "meta_description": "Elevator inverter, industrial drive and solar inverter services from ElectroGold.",
        "phone": "02140228578", "mobile": "09998703705", "email": "info@electrogold.ir",
         "address": "Unit 6, No. 8, Farrokhi Yazdi Square, Pasdaran, Tehran, Iran", "city": "Tehran", "org_name": "ElectroGold",
      "opening_hours_text": "Sat–Thu, 8:00–18:00"},
]

PAGE_SEO = [
    {"page": "home", "focus_keyword_fa": "تعمیر اینورتر آسانسور", "focus_keyword_en": "drive repair services",
      "seo_title_fa": "تعمیر اینورتر آسانسور، صنعتی و خورشیدی | الکتروگلد",
      "seo_description_fa": "تعمیر تخصصی اینورتر آسانسور، درایو صنعتی و سانورتر خورشیدی در الکتروگلد؛ عیب‌یابی در سطح قطعه، تست زیر بار و گارانتی خدمات. برای ثبت درخواست تماس بگیرید.",
      "seo_title_en": "Inverter, Drive & Solar Services | ElectroGold"},
    {"page": "services", "focus_keyword_fa": "خدمات تعمیر درایو", "focus_keyword_en": "drive repair services",
     "seo_title_fa": "خدمات اینورتر آسانسور، درایو صنعتی و خورشیدی | الکتروگلد",
     "seo_title_en": "Elevator, Industrial Drive & Solar Services | ElectroGold",
     "seo_description_fa": "خدمات اینورتر آسانسور، درایو صنعتی، نیروگاه خورشیدی و سانورتر در الکتروگلد.",
     "seo_description_en": "Elevator inverters, industrial drives, solar plants and inverters.",
     "intro_fa": "خدمات اینورتر آسانسور، درایوهای صنعتی و نیروگاه‌های خورشیدی و سانورتر.",
     "intro_en": "Elevator inverters, industrial drives, solar plants and inverters."},
    {"page": "brands", "focus_keyword_fa": "تعمیر اینورتر یاسکاوا", "focus_keyword_en": "yaskawa inverter repair",
     "seo_title_fa": "برندهای تحت پوشش: یاسکاوا، مونارک، دلتا | الکتروگلد",
     "seo_title_en": "Supported Brands: Yaskawa, Monarch, Delta | ElectroGold"},
    {"page": "articles", "focus_keyword_fa": "آموزش تعمیر اینورتر", "focus_keyword_en": "inverter troubleshooting guide",
      "seo_title_fa": "مقالات آموزشی تعمیر و عیب‌یابی اینورتر | الکتروگلد",
      "seo_title_en": "Inverter Troubleshooting Guides | ElectroGold"},
    {"page": "error-codes", "focus_keyword_fa": "کد خطای اینورتر", "focus_keyword_en": "inverter fault codes",
      "seo_title_fa": "راهنمای کد خطای اینورتر و درایو | الکتروگلد",
      "seo_title_en": "Inverter & Drive Fault-Code Guides | ElectroGold",
      "seo_description_fa": "کد خطا را بر اساس برند جست‌وجو کنید و راهنمای عیب‌یابی، نکات ایمنی و تعمیر تخصصی را بخوانید.",
      "seo_description_en": "Search inverter and drive fault codes by brand for troubleshooting, safety guidance, and repair information.",
      "intro_fa": "کد خطا یا برند دستگاه را جست‌وجو کنید تا راهنمای عیب‌یابی مرتبط را پیدا کنید. معنای کدها ممکن است با مدل دستگاه تفاوت داشته باشد.",
      "intro_en": "Search by fault code or device brand to find relevant troubleshooting guides. Code meanings can vary by model."},
    {"page": "about", "seo_title_fa": "درباره الکتروگلد | متخصص تعمیر اینورتر", "seo_title_en": "About ElectroGold | Inverter Repair Specialists"},
    {"page": "contact", "seo_title_fa": "تماس و ثبت درخواست تعمیر اینورتر | الکتروگلد",
     "seo_title_en": "Contact & Repair Request | ElectroGold"},
]

# Questions keyed by their Persian text. `service` attaches one to a service
# page; `home` puts it in the homepage FAQ.
FAQS = [
    {"home": True, "question_fa": "هزینه بررسی و تعمیر اینورتر و درایو چقدر است؟",
     "answer_fa": "بررسی و عیب‌یابی اولیه دستگاه در الکتروگلد رایگان است. پس از تحویل و پذیرش دستگاه، کارشناسان فنی آن را بررسی می‌کنند و نتیجه عیب‌یابی، هزینه قطعات موردنیاز و اجرت تعمیر را به‌صورت شفاف به شما اعلام می‌کنند. تعمیر فقط پس از تأیید شما آغاز می‌شود؛ اگر برآورد هزینه را نپذیرید، تعمیر انجام نمی‌شود. مبلغ نهایی به نوع دستگاه، ایراد شناسایی‌شده و قطعات موردنیاز بستگی دارد. اگر هزینه یا دامنه کار در جریان تعمیر تغییر کند، پیش از انجام کار اضافه، تأیید شما گرفته می‌شود.",
     "question_en": "How much do inverter and drive diagnostics and repair cost?",
     "answer_en": "Initial diagnostics are free. After your device is received and accepted, our technicians will share their findings and a clear estimate for parts and labor. Repair begins only with your approval, and any change in cost or scope is approved before additional work."},
    {"home": True, "question_fa": "عیب‌یابی و تعمیر اینورتر و درایو چقدر زمان می‌برد؟",
     "answer_fa": "پس از رسیدن و پذیرش دستگاه در مجموعه، نتیجه عیب‌یابی اولیه و برآورد هزینه در همان روز اعلام می‌شود. این زمان فقط بررسی اولیه و اعلام هزینه را شامل می‌شود و به‌معنای پایان تعمیر یا آماده‌شدن دستگاه در همان روز نیست. مدت تعمیر پس از مشخص‌شدن نوع خرابی، موجودبودن قطعات و تأیید شما برآورد می‌شود؛ زمان تقریبی تعمیر و تحویل نیز هنگام اعلام نتیجه عیب‌یابی به شما گفته خواهد شد.",
     "question_en": "How long do inverter and drive diagnostics and repair take?",
     "answer_en": "After the device arrives and is accepted, the initial diagnostic result and repair estimate are provided the same day. This covers the initial assessment only and does not mean the repair will be completed or the device will be ready that day. Repair time is estimated after the fault and parts availability are known and you approve the repair; the estimated repair and delivery time will be shared with the diagnostic result."},
    {"home": True, "question_fa": "آیا تعمیر دستگاه شامل گارانتی می‌شود؟",
     "answer_fa": "بسته به نوع دستگاه و تعمیر انجام‌شده، در صورت نیاز گارانتی کتبی ارائه می‌کنیم. مدت و شرایط گارانتی را پیش از شروع تعمیر با شما شفاف هماهنگ می‌کنیم تا با خیال آسوده برای تعمیر دستگاه تصمیم بگیرید.",
     "question_en": "Does the repair come with a warranty?",
     "answer_en": "Depending on the device and the repair performed, we can provide a written warranty when applicable. We will clearly discuss the warranty period and terms with you before starting the repair."},
    {"home": True, "question_fa": "تعمیر دستگاه در محل انجام می‌شود یا باید به کارگاه الکتروگلد ارسال شود؟",
     "answer_fa": "بسته به نوع دستگاه، ایراد و شرایط محل، می‌توانیم تعمیر را در محل شما انجام دهیم یا دستگاه را در کارگاه الکتروگلد بررسی و تعمیر کنیم. کافی است نوع دستگاه، برند و مدل، شرح مشکل و نشانی را به ما بگویید تا کارشناسان روش مناسب را با شما هماهنگ کنند.",
     "question_en": "Can you repair the device on-site, or should I send it to your workshop?",
     "answer_en": "Depending on the device, the fault, and the site conditions, we can repair it at your location or inspect and repair it at ElectroGold's workshop. Share the device type, brand and model, a description of the issue, and your location so our team can coordinate the suitable option with you."},
    {"home": True, "question_fa": "چه برندهایی را تعمیر می‌کنید؟",
       "answer_fa": "الکتروگلد انواع درایو و اینورتر صنعتی، آسانسوری و خورشیدی را می‌پذیرد. برندهای درج‌شده در فهرست خدمات عبارت‌اند از:\n\nاینورترهای آسانسوری: Siemens (زیمنس)، Delta (دلتا)، Yaskawa (یاسکاوا)، LS (ال‌اس)، Fuji (فوجی)، Danfoss (دانفوس)، ABB (ای‌بی‌بی)، INVT (اینووت)، Monarch (مونارک)، QMA، HPMont (اچ‌پی‌مونت).\n\nدرایوهای صنعتی: Siemens، Schneider (اشنایدر)، Danfoss، ABB، LS، Fuji و Inovance (اینوونس).\n\nاینورترهای خورشیدی: Growatt (گراوات)، SolaX Power (سولاکس)، Voltronic (ولترونیک)، SMA، Fronius (فرونیوس)، Huawei (هواوی)، Sungrow (سانگرو)، ABB، GoodWe (گودوی)، Solis (سولیس)، Sofar (سوفار) و MUST (ماست). اصطلاح «سانورتر» فقط برای مدل‌هایی به‌کار می‌رود که از این نوع هستند.\n\nپذیرش نهایی به مدل دستگاه و امکان بررسی فنی آن بستگی دارد. برای اطمینان از پوشش مدل خود، نام برند و مدل دقیق را هنگام تماس اعلام کنید.",
     "question_en": "Which brands do you repair?",
       "answer_en": "ElectroGold accepts industrial, elevator, and solar inverters. Supported elevator-drive brands include Siemens, Delta, Yaskawa, LS, Fuji, Danfoss, ABB, INVT, Monarch, QMA and HPMont. Industrial-drive brands include Siemens, Schneider, Danfoss, ABB, LS, Fuji, and Inovance. Supported solar inverter brands include Growatt, SolaX Power, Voltronic, SMA, Fronius, Huawei, Sungrow, ABB, GoodWe, Solis, Sofar, and MUST. The term 'sanverter' applies only to models of that type. Acceptance depends on the exact model and whether it can be technically assessed; please provide the brand and model when you contact us."},
    {"home": True, "question_fa": "چطور می‌توانم دستگاه را برای تعمیر به الکتروگلد تحویل بدهم؟",
     "answer_fa": "هر روشی برایتان راحت‌تر است، همان را انتخاب کنید: دستگاه را برای ما ارسال کنید، حضوری تحویل دهید یا با ما هماهنگ کنید تا برای تحویل‌گرفتن آن به محل شما بیاییم. کافی است پیش از ارسال یا درخواست جمع‌آوری، با ما تماس بگیرید و شهر، نشانی و مشخصات دستگاه را بگویید تا روش و زمان تحویل و هزینهٔ احتمالی هماهنگ شود. بعد از پذیرش دستگاه، نتیجهٔ عیب‌یابی و برآورد هزینه را پیش از شروع تعمیر به شما اعلام می‌کنیم.",
     "question_en": "How can I get my device to ElectroGold for repair?",
     "answer_en": "Choose whichever option is most convenient: send the device to us, bring it in person, or contact us to arrange a pickup from your location. Before shipping it or requesting pickup, call us with your city, address, and device details so we can coordinate the delivery method, timing, and any applicable cost. After we accept the device, we will share the diagnostic findings and repair estimate before starting any work."},
    {"home": True, "question_fa": "برای بررسی دستگاه چه اطلاعاتی بفرستم؟",
     "answer_fa": "برای اینکه کارشناسان‌مان بهتر راهنمایی‌تان کنند، اگر در دسترس دارید، نوع دستگاه، برند و مدل، عکس واضح از پلاک مشخصات، کد خطا و توضیح کوتاهی از زمان و شرایط بروز مشکل را در فرم ثبت درخواست بنویسید یا هنگام تماس اعلام کنید. لازم نیست همهٔ این موارد را داشته باشید؛ هر اطلاعاتی که در دسترس‌تان است برای شروع راهنمایی کمک‌کننده است.",
     "question_en": "What information should I provide about my device?",
     "answer_en": "To help our technicians guide you, please provide the device type, brand and model, a clear photo of its rating plate, any error code, and a brief description of when and under what conditions the problem occurs, if available. You do not need to have every detail; whatever information you can provide will help us get started."},
    {"service": "elevator-inverter-repair", "question_fa": "علائم خرابی اینورتر آسانسور چیست؟",
      "answer_fa": "لرزش یا تکان غیرمعمول، توقف یا حرکت نامنظم، نمایش مکرر کد خطا و پاسخ‌ندادن به فرمان‌ها می‌تواند نیاز به بررسی را نشان دهد. این علائم همیشه به معنی خرابی خود اینورتر نیست و باید همراه با وضعیت موتور، انکودر، ترمز و تابلو کنترل بررسی شود.",
      "question_en": "What are the signs of a failing elevator inverter?",
      "answer_en": "Unusual vibration or jolting, irregular starts or stops, recurring fault codes and failure to respond to commands can indicate a problem. They do not always mean the inverter itself has failed; the motor, encoder, brake and controller may also need checking."},
    {"service": "elevator-inverter-repair", "question_fa": "هزینه تعمیر اینورتر آسانسور چطور مشخص می‌شود؟",
      "answer_fa": "هزینه پس از بررسی مدل دستگاه و عیب‌یابی اعلام می‌شود؛ نوع خرابی و قطعات موردنیاز بر برآورد اثر دارند. پیش از شروع تعمیر، هزینه و زمان تقریبی را شفاف می‌گوییم و کار فقط پس از تأیید شما آغاز می‌شود.",
      "question_en": "How is the cost of elevator-inverter repair determined?",
      "answer_en": "The estimate depends on the exact model, diagnosed fault and any required parts. We explain the expected cost and timing before starting; work begins only after your approval."},
    {"service": "elevator-inverter-repair", "question_fa": "برای بررسی اینورتر آسانسور چه اطلاعاتی بفرستم؟",
      "answer_fa": "اگر در دسترس دارید، برند و مدل، عکس پلاک دستگاه، کد خطا و توضیح کوتاهی از زمان بروز مشکل—مثلاً هنگام شروع حرکت یا توقف—را بفرستید. لازم نیست تابلو را باز کنید یا تنظیمات را تغییر دهید.",
      "question_en": "What information should I send for an elevator-inverter inspection?",
      "answer_en": "If available, send the brand and model, a photo of the nameplate, the displayed fault code and when the issue occurs, such as at startup or stopping. Do not open the cabinet or change settings."},
    {"service": "elevator-inverter-repair", "question_fa": "آیا اینورتر آسانسور همیشه قابل تعمیر است؟",
      "answer_fa": "امکان تعمیر به مدل، شدت آسیب، دسترسی به قطعه و نتیجه تست بستگی دارد. بعد از بررسی، گزینه‌های ممکن و هزینه را اعلام می‌کنیم؛ اگر تعمیر مطمئن یا مقرون‌به‌صرفه نباشد، این موضوع پیش از انجام کار توضیح داده می‌شود.",
      "question_en": "Can every elevator inverter be repaired?",
      "answer_en": "Repairability depends on the model, extent of damage, parts availability and test results. We explain the available options and estimate after inspection; if repair is not a suitable option, we say so before any work."},
    {"service": "industrial-inverter-repair", "question_fa": "چه خرابی‌هایی در درایو صنعتی بررسی می‌شود؟",
      "answer_fa": "بسته به مدل، خطاهای بخش قدرت و کنترل، اضافه‌جریان یا اضافه‌ولتاژ، داغ‌شدن، اختلال تغذیه و مشکلات ارتباطی بررسی می‌شوند. کد خطا به‌تنهایی تشخیص قطعی نیست؛ شرایط بار، موتور و زمان بروز خطا هم اهمیت دارد.",
      "question_en": "What industrial-drive faults can be inspected?",
      "answer_en": "Depending on the model, diagnostics can cover power and control faults, overcurrent or overvoltage, overheating, power-supply issues and communication problems. A code alone is not a diagnosis; load, motor and fault timing also matter."},
    {"service": "industrial-inverter-repair", "question_fa": "برای عیب‌یابی درایو صنعتی چه اطلاعاتی لازم است؟",
      "answer_fa": "برند و مدل دقیق، توان درج‌شده روی پلاک، کد خطا، نوع کاربرد و شرایطی که خطا رخ می‌دهد را بفرستید. اگر اطلاعات موتور یا تغییرات اخیر خط تولید را دارید، گفتن آن‌ها هم به بررسی کمک می‌کند؛ نیازی به بازکردن تابلو نیست.",
      "question_en": "What information is useful for industrial-drive diagnostics?",
      "answer_en": "Share the exact brand and model, nameplate rating, fault code, application and conditions when the issue occurs. Motor details or recent process changes can also help. You do not need to open the panel."},
    {"service": "industrial-inverter-repair", "question_fa": "هزینه و زمان تعمیر درایو صنعتی چه زمانی اعلام می‌شود؟",
      "answer_fa": "پس از دریافت اطلاعات دستگاه و بررسی فنی، علت خرابی و برآورد هزینه و زمان را اعلام می‌کنیم. زمان نهایی به مدل، نوع خرابی و موجودبودن قطعات بستگی دارد و تعمیر بدون تأیید شما شروع نمی‌شود.",
      "question_en": "When will I receive a cost and timing estimate for an industrial drive?",
      "answer_en": "After we identify the unit and complete an initial technical assessment, we share the fault findings and an estimate. Final timing depends on the model, fault and parts availability; repair does not start without your approval."},
    {"service": "industrial-inverter-repair", "question_fa": "آیا درایو صنعتی بعد از تعمیر تست می‌شود؟",
      "answer_fa": "بله. پس از تعمیر، عملکرد دستگاه با توجه به مدل و شرایط آزمون قابل‌اجرا بررسی می‌شود. نوع تست و نتیجه بررسی در زمان تحویل توضیح داده خواهد شد.",
      "question_en": "Is an industrial drive tested after repair?",
      "answer_en": "Yes. After repair, the drive is functionally checked using a test approach appropriate to its model and the available test conditions. The test and its result are explained at handover."},
    {"service": "solar-inverter-repair", "question_fa": "چرا سانورتر گرووات به شبکه وصل نمی‌شود؟",
      "answer_fa": "علت می‌تواند به وضعیت شبکه، سیم‌کشی و حفاظت‌ها، تنظیمات یا خود دستگاه مربوط باشد و به مدل و کد دقیق وابسته است. کد خطا را همراه با مدل و زمان بروز آن ارسال کنید؛ از روی یک کد نمی‌توان علت را قطعی دانست.",
      "question_en": "Why won't my Growatt inverter connect to the grid?",
      "answer_en": "The cause may involve grid conditions, wiring or protection, settings, or the inverter itself, and depends on the exact model and code. Share the model and when the fault occurs; a code alone cannot confirm the cause."},
    {"service": "solar-inverter-repair", "question_fa": "برای عیب‌یابی اینورتر خورشیدی چه اطلاعاتی بفرستم؟",
      "answer_fa": "برند و مدل، نوع دستگاه (متصل به شبکه، هیبرید یا مستقل)، کد خطا و زمان بروز آن را بفرستید. اگر به‌راحتی در دسترس است، تصویر پیام خطا یا گزارش مانیتورینگ هم کمک می‌کند؛ رمز حساب مانیتورینگ یا اطلاعات ورود را ارسال نکنید.",
      "question_en": "What information should I send about a solar inverter fault?",
      "answer_en": "Share the brand and model, inverter type (grid-tied, hybrid or off-grid), fault code and when it appears. A screenshot of the alert or monitoring report can help if readily available; never send monitoring passwords or login details."},
    {"service": "solar-inverter-repair", "question_fa": "آیا افت تولید نیروگاه همیشه از اینورتر است؟",
      "answer_fa": "خیر. وضعیت پنل‌ها، سایه، کابل‌کشی، شرایط آب‌وهوا و شبکه هم می‌تواند روی تولید اثر بگذارد. بررسی کدها و داده‌های دستگاه کمک می‌کند مشخص شود آیا ایراد به اینورتر مربوط است یا بخش دیگری از سامانه نیاز به بررسی دارد.",
      "question_en": "Is low solar-plant output always caused by the inverter?",
      "answer_en": "No. Panel condition, shading, cabling, weather and grid conditions can also affect output. Reviewing inverter alerts and available operating data helps determine whether the inverter or another part of the system needs attention."},
    {"service": "solar-inverter-repair", "question_fa": "بازکردن اینورتر خورشیدی برای بررسی بی‌خطر است؟",
      "answer_fa": "خیر. بخش DC سامانه خورشیدی می‌تواند حتی پس از خاموش‌کردن دستگاه خطرناک باشد. درپوش را باز نکنید و کابل‌ها را لمس نکنید؛ بررسی و اندازه‌گیری باید توسط فرد متخصص و با رعایت دستورالعمل سازنده انجام شود.",
      "question_en": "Is it safe to open a solar inverter for inspection?",
      "answer_en": "No. The DC side of a solar system can remain hazardous even after shutdown. Do not open the enclosure or touch cables; inspection and measurements should be performed by a qualified technician following the manufacturer's instructions."},
]



class Command(BaseCommand):
    help = "Seed this site's content, and demo accounts unless --no-demo."

    def add_arguments(self, parser):
        parser.add_argument("--no-demo", action="store_false", dest="demo",
                            help="Seed content only -- no demo users.")
        parser.add_argument("--refresh-images", action="store_true",
                            help="Look images up again for records that already have one.")
        parser.add_argument("--fresh", action="store_true",
                            help="Local development only: restore seeded values, reset demo "
                                 "passwords, and rebuild demo data from scratch.")

    def handle(self, *args, **options):
        from apps.content.models import Brand, Service
        from apps.seo.models import GlobalSeoSetting, SiteSetting
        self.refresh_images = options["refresh_images"]
        existing_images = set(Service.objects.exclude(image="").values_list("slug", flat=True))
        existing_images |= set(Brand.objects.exclude(logo="").values_list("slug", flat=True))
        images = self.find_images(
            SERVICES + BRANDS,
            "slug",
            options["refresh_images"],
            have=existing_images,
        )
        self.fresh = options["fresh"]
        with transaction.atomic():
            if options["demo"]:
                self.seed_demo(fresh=options["fresh"])
            self.seed_services(images)
            self.seed_brands(images)
            self.seed_articles(images)
            self.seed_seo()
        self.stdout.write(self.style.SUCCESS(
            "Seeded demo data." if options["demo"] else "Nothing to seed."))

    # -- images ----------------------------------------------------------

    def find_images(self, records, key, refresh, have=frozenset()):
        """Return {record key: image result} for records that need a picture.

        Each record is a dict carrying either a literal `image_url` or an
        `image_query` to look up. Best effort throughout: a failed lookup
        leaves a record out of the returned mapping, which keeps whatever image
        it already has.
        """
        wanted = [r for r in records if refresh or r[key] not in have]
        if not wanted:
            return {}

        # A record that ships its own URL is already answered: no request, and
        # no dependence on the image service being up or on the port it was
        # started with. The rest go to the finder.
        images = {r[key]: {"url": r["image_url"]} for r in wanted if r.get("image_url")}
        wanted = [r for r in wanted if not r.get("image_url")]
        if not wanted:
            return images

        # One request per distinct query, so records sharing a query cost one
        # lookup between them.
        queries = list(dict.fromkeys([r["image_query"] for r in wanted] + [FALLBACK_IMAGE_QUERY]))
        results = {query: self.search(query) for query in queries}
        # Non-article records can borrow a generic image as a last resort.
        # Articles must not: an unrelated stand-in is worse than keeping the
        # current image until a result for that article's own query is found.
        spare_candidates = results[FALLBACK_IMAGE_QUERY] or [
            image for query in queries for image in results[query]]
        spares = []
        seen_spares = set()
        for image in spare_candidates:
            url = image.get("url")
            if url and url not in seen_spares:
                spares.append(image)
                seen_spares.add(url)
        if not spares:
            self.stdout.write(self.style.WARNING(
                "No unique images found; records keep whatever image they already have."))

        used_urls = {image.get("url") for image in images.values()
                     if isinstance(image, dict) and image.get("url")}
        for record in wanted:
            found = next((image for image in results[record["image_query"]]
                          if image.get("url") and image["url"] not in used_urls), None)
            if found is None and record[key] not in ARTICLE_SLUGS:
                found = next((image for image in spares if image["url"] not in used_urls), None)
            if found:
                images[record[key]] = found
                used_urls.add(found["url"])
        return images

    def search(self, query):
        try:
            response = requests.post(f"{app_settings.IMAGE_FINDER_URL}/search",
                                     json={"query": query, "provider": "duckduckgo"},
                                     timeout=app_settings.IMAGE_FINDER_TIMEOUT)
            response.raise_for_status()
            return [image for image in response.json().get("images", []) if image.get("url")]
        except (requests.RequestException, ValueError) as exc:
            self.stdout.write(self.style.WARNING(f"Image lookup failed for {query!r}: {exc}"))
            return []

    # -- demo data -------------------------------------------------------

    def upsert(self, model, lookup, values):
        """Create the row, or fill only its blank fields -- unless --fresh.

        Content and SEO fields belong to the editors once the site is live; a
        rerun that rewrote them would silently undo the SEO specialist's work.
        Filling blanks still lets a new seeded field reach existing rows.
        """
        obj = model.objects.filter(**lookup).first()
        if obj is None:
            return model.objects.create(**lookup, **values)
        changed = [k for k, v in values.items()
                   if (self.fresh or getattr(obj, k) in ("", None)) and getattr(obj, k) != v]
        for k in changed:
            setattr(obj, k, values[k])
        if changed:
            obj.save(update_fields=changed)
        return obj

    @staticmethod
    def image_for(images, record):
        found = images.get(record["slug"])
        url = found.get("url", "") if isinstance(found, dict) else (found or "")
        return url or record.get("image_url", "")

    @staticmethod
    def fields(record, names):
        return {n: record[n] for n in names if n in record}

    def seed_services(self, images):
        from apps.content.models import Service
        names = ("category", "title_fa", "title_en", "summary_fa", "summary_en", "body_fa", "body_en",
                 "seo_title_fa", "seo_title_en", "seo_description_fa", "seo_description_en",
                 "focus_keyword_fa", "focus_keyword_en", "image_alt_fa", "image_alt_en")
        # The public service catalogue is explicitly curated in SERVICES. Keep
        # its names, summaries and order aligned with that list on existing
        # databases too; longer editorial body/SEO fields remain editor-owned.
        catalogue_fields = ("category", "title_fa", "title_en", "summary_fa", "summary_en", "ordering", "published")
        for i, r in enumerate(SERVICES):
            service = self.upsert(Service, {"slug": r["slug"]}, {
                **self.fields(r, names), "image": self.image_for(images, r), "ordering": i,
                "schema_type": "Service"})
            sync_fields = catalogue_fields
            if r["slug"] in {"elevator-inverter-repair", "industrial-inverter-repair", "solar-inverter-repair"}:
                # These service pages' long-form copy was supplied as approved
                # editorial copy is maintained here, so keep both languages,
                # their SEO fields, and image descriptions in sync.
                sync_fields += ("body_fa", "body_en", "seo_title_fa", "seo_title_en",
                                "seo_description_fa", "seo_description_en", "focus_keyword_fa",
                                "focus_keyword_en", "image_alt_fa", "image_alt_en")
            changed = []
            for field in sync_fields:
                value = i if field == "ordering" else True if field == "published" else r[field]
                if getattr(service, field) != value:
                    setattr(service, field, value)
                    changed.append(field)
            if changed:
                service.save(update_fields=changed)
        Service.objects.exclude(slug__in=[r["slug"] for r in SERVICES]).update(published=False)

    def seed_brands(self, images):
        from apps.content.models import Brand, Service
        names = ("category", "name_fa", "name_en", "description_fa", "description_en", "content_fa", "content_en",
                 "seo_title_fa", "seo_title_en", "seo_description_fa", "seo_description_en")
        for i, r in enumerate(BRANDS):
            logo = self.image_for(images, r)
            ordering = BRAND_ORDER.get(r["slug"], i)
            b = self.upsert(Brand, {"slug": r["slug"]}, {
                **self.fields(r, names), "logo": logo, "ordering": ordering,
                "schema_type": "Brand"})
            # Keep the short repair summaries synced on existing listings too;
            # ordinary seed upserts otherwise preserve already-filled copy.
            sync_fields = ("category", "description_fa", "description_en", "content_fa", "content_en")
            if r["slug"] in {"kyuma", "inovance", "solarx"}:
                # Corrected or clarified brand names must replace former
                # spellings in existing records too.
                sync_fields = names
            changed_fields = [field for field in sync_fields if getattr(b, field) != r[field]]
            for field in changed_fields:
                setattr(b, field, r[field])
            if changed_fields:
                b.save(update_fields=changed_fields)
            if not b.published:
                b.published = True
                b.save(update_fields=["published"])
            changed = []
            if b.logo != logo:
                b.logo = logo
                changed.append("logo")
            if b.ordering != ordering:
                b.ordering = ordering
                changed.append("ordering")
            if changed:
                b.save(update_fields=changed)
            related_services = list(Service.objects.filter(slug__in=r.get("services", [])))
            if self.fresh or r["slug"] == "invt" or not b.services.exists():
                b.services.set(related_services)
            else:
                # Keep previously curated links while adding newly supported
                # service relationships, such as Delta's elevator coverage.
                b.services.add(*related_services)
            if r["slug"] == "fronius":
                retired_welding_service = Service.objects.filter(slug="welding-inverter-repair").first()
                if retired_welding_service:
                    b.services.remove(retired_welding_service)
        Brand.objects.exclude(slug__in=[r["slug"] for r in BRANDS]).update(published=False)
        # Ziehl-Abegg has been removed from the catalogue entirely; delete its
        # record and associated many-to-many links rather than leaving an orphan.
        Brand.objects.filter(slug="zilabeg").delete()
        # SBT has been removed from the catalogue entirely; delete its record
        # and the associated many-to-many links rather than leaving an orphan.
        Brand.objects.filter(slug="sbt").delete()

    def seed_articles(self, images):
        from datetime import timedelta
        from django.utils import timezone
        from apps.content.models import Article, Brand, Service
        names = ("title_fa", "title_en", "excerpt_fa", "excerpt_en", "body_fa", "body_en", "author",
                 "seo_title_fa", "seo_title_en", "seo_description_fa", "seo_description_en",
                 "focus_keyword_fa", "focus_keyword_en", "image_alt_fa", "image_alt_en")
        for i, r in enumerate(ARTICLES):
            a = self.upsert(Article, {"slug": r["slug"]}, {
                **self.fields(r, names), "image": article_image_path(r),
                "article_type": r.get("article_type", "brand_specific" if r.get("brands") else "general"),
                "published_at": timezone.now() - timedelta(days=r.get("published_days_ago", i)),
                "schema_type": "BlogPosting"})
            if r.get("article_type") == "brand_specific":
                # The manufacturer fault guides are source-authored and safety-
                # reviewed as a set. Keep their copy and SEO fields in sync on
                # deployment so corrections do not remain stranded in seed data.
                # Editorial changes to these guides should be made in their
                # source records; publication state and scheduling remain admin-owned.
                source_fields = (*names, "article_type")
                changed_copy = [field for field in source_fields
                                if field in r and getattr(a, field) != r[field]]
                for field in changed_copy:
                    setattr(a, field, r[field])
                if changed_copy:
                    a.save(update_fields=changed_copy)
            refreshed_image = article_image_path(r)
            if refreshed_image and (
                self.fresh or self.refresh_images
                or a.image in ("", LEGACY_ARTICLE_IMAGE_URL)
                or a.image in PREVIOUS_ARTICLE_IMAGE_PATHS
            ) and a.image != refreshed_image:
                a.image = refreshed_image
                a.save(update_fields=["image"])
            related_brand_slugs = tuple(
                "inovance" if slug == "invt" else slug for slug in r.get("brands", [])
            )
            if self.fresh:
                a.services.set(Service.objects.filter(slug__in=r.get("services", [])))
                a.brands.set(Brand.objects.filter(slug__in=related_brand_slugs))
            else:
                # Add the relationships declared by seed data without removing
                # links an editor may have added directly in the CMS.
                a.services.add(*Service.objects.filter(slug__in=r.get("services", [])))
                a.brands.add(*Brand.objects.filter(slug__in=related_brand_slugs))
        # The public brand catalogue uses Inovance in place of the retired INVT
        # listing, so migrate old manual and seeded INVT relations there.
        invt = Brand.objects.filter(slug="invt").first()
        inovance = Brand.objects.filter(slug="inovance", published=True).first()
        if invt and inovance:
            for article in Article.objects.filter(brands=invt):
                article.brands.remove(invt)
                article.brands.add(inovance)
        # Keep the catalogue focused on brand-specific fault-code articles.
        Article.objects.filter(slug__in=NON_ERROR_ARTICLE_SLUGS).delete()
        # Only retire seed-managed articles; do not unpublish editorial records
        # created directly in the CMS or imported from content backups.
        Article.objects.filter(slug__in=MANAGED_ARTICLE_SLUGS).exclude(
            slug__in=[r["slug"] for r in ARTICLES]).update(published=False)

    def seed_seo(self):
        from apps.content.models import FaqItem, Service
        from apps.seo.models import GlobalSeoSetting, PageSeo, SiteSetting
        for r in SITE_SETTINGS:
            setting = self.upsert(
                SiteSetting, {"language": r["language"]},
                {k: v for k, v in r.items() if k != "language"})
            # Contact details are operational data, not editorial copy: keep
            # existing records in sync when the company details change.
            for field in ("phone", "mobile", "email", "address"):
                if getattr(setting, field) != r[field]:
                    setattr(setting, field, r[field])
                    setting.save(update_fields=[field])
            if setting.opening_hours_text != r["opening_hours_text"]:
                setting.opening_hours_text = r["opening_hours_text"]
                setting.save(update_fields=["opening_hours_text"])
            retired_service_copy_fields = ("tagline", "hero_title", "hero_subtitle", "meta_description")
            changed = [field for field in retired_service_copy_fields
                       if ("automation" in getattr(setting, field).lower()
                           or "اتوماسیون" in getattr(setting, field))
                       and getattr(setting, field) != r[field]]
            for field in changed:
                setattr(setting, field, r[field])
            if changed:
                setting.save(update_fields=changed)
        GlobalSeoSetting.load()
        self.upsert(GlobalSeoSetting, {"pk": 1}, {
            "org_schema_name": "ElectroGold", "canonical_host": "https://electrogold.ir",
        })
        for r in PAGE_SEO:
            page = self.upsert(PageSeo, {"page": r["page"]}, {k: v for k, v in r.items() if k != "page"})
            if r["page"] == "services":
                # Keep the services landing-page summary and search metadata in
                # sync with the three public service categories.
                fields = ("focus_keyword_fa", "focus_keyword_en", "seo_title_fa", "seo_title_en",
                          "seo_description_fa", "seo_description_en", "intro_fa", "intro_en")
                changed = [field for field in fields if getattr(page, field) != r[field]]
                for field in changed:
                    setattr(page, field, r[field])
                if changed:
                    page.save(update_fields=changed)
            elif r["page"] == "home":
                fields = ("seo_title_fa", "seo_title_en", "seo_description_fa", "focus_keyword_fa")
                changed = [field for field in fields if getattr(page, field) != r[field]]
                for field in changed:
                    setattr(page, field, r[field])
                if changed:
                    page.save(update_fields=changed)
        for i, r in enumerate(FAQS):
            service = Service.objects.filter(slug=r["service"]).first() if r.get("service") else None
            faq = self.upsert(FaqItem, {"question_fa": r["question_fa"]}, {
                "answer_fa": r["answer_fa"], "question_en": r["question_en"], "answer_en": r["answer_en"],
                "show_on_home": r.get("home", False), "service": service, "ordering": i})
            if r["question_fa"] in {
                "هزینه بررسی و تعمیر اینورتر و درایو چقدر است؟",
                "عیب‌یابی و تعمیر اینورتر و درایو چقدر زمان می‌برد؟",
                "آیا تعمیر دستگاه شامل گارانتی می‌شود؟",
                "تعمیر دستگاه در محل انجام می‌شود یا باید به کارگاه الکتروگلد ارسال شود؟",
                "چه برندهایی را تعمیر می‌کنید؟",
                "چطور می‌توانم دستگاه را برای تعمیر به الکتروگلد تحویل بدهم؟",
                "برای بررسی دستگاه چه اطلاعاتی بفرستم؟",
            } or r.get("service") in {
                "elevator-inverter-repair", "industrial-inverter-repair", "solar-inverter-repair",
            }:
                canonical_values = {
                    "answer_fa": r["answer_fa"],
                    "question_en": r["question_en"],
                    "answer_en": r["answer_en"],
                    "show_on_home": r.get("home", False),
                    "service": service,
                    "ordering": i,
                }
                corrected_fields = [field for field, value in canonical_values.items()
                                    if getattr(faq, field) != value]
                for field in corrected_fields:
                    setattr(faq, field, canonical_values[field])
                if corrected_fields:
                    faq.save(update_fields=corrected_fields)
        retired_home_questions = [
            "تعمیر اینورتر چقدر زمان می‌برد؟",
            "آیا تعمیرات الکتروگلد گارانتی دارد؟",
            "اینورتر چه برندهایی را تعمیر می‌کنید؟",
            "برای خرابی اضطراری آسانسور چه کنم؟",
            "هزینه بررسی و تعمیر اینورتر چقدر است؟",
            "عیب‌یابی و تعمیر اینورتر چقدر زمان می‌برد؟",
            "چه برندها و انواعی از درایو را تعمیر می‌کنید؟",
            "در خرابی اضطراری اینورتر چه اقدامی انجام دهم؟",
        ]
        FaqItem.objects.filter(question_fa__in=retired_home_questions).update(show_on_home=False)
        FaqItem.objects.filter(
            question_fa__in=(
                "در خرابی اضطراری اینورتر چه اقدامی انجام دهم؟",
                "برای خرابی اضطراری آسانسور چه کنم؟",
                "اینورتر چه برندهایی را تعمیر می‌کنید؟",
                "چه برندها و انواعی از درایو را تعمیر می‌کنید؟",
            )
        ).update(published=False)

    def seed_demo(self, *, fresh):
        customer = self.seed_user("CUSTOMER", "customer@example.com", "customer-password", fresh=fresh)
        self.seed_user("ADMIN", "admin@example.com", "admin-password", fresh=fresh, staff=True)
        return customer

    def seed_user(self, prefix, email, password, *, fresh, staff=False):
        email = getattr(app_settings, f"SEED_{prefix}_EMAIL", email)
        user, created = get_user_model().objects.get_or_create(
            email=email, defaults={"username": email.split("@")[0], "is_active": True})
        # Resetting a password on every run would silently undo a local change.
        if created or fresh:
            user.set_password(getattr(app_settings, f"SEED_{prefix}_PASSWORD", password))
        user.is_active = True
        user.is_staff = user.is_superuser = staff
        user.save()
        return user

