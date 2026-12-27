"""Bilingual, model-qualified Danfoss VLT alarm guides."""

import html
import json
import re
from pathlib import Path


DANFOSS_FC301_302_MANUAL_URL = (
    "https://assets.danfoss.com/documents/latest/275726/AQ267037727118en-000101.pdf"
)


def _article(slug, title_en, excerpt_fa, excerpt_en, body_en, *, alarm, keyword_fa):
    return {
        "slug": slug,
        "article_type": "brand_specific",
        "title_en": title_en,
        "excerpt_fa": excerpt_fa,
        "excerpt_en": excerpt_en,
        "body_en": body_en,
        "author": "تیم فنی الکتروگلد",
        "image_query": "Danfoss VLT drive repair workshop",
        "image_alt_fa": "درایو Danfoss VLT Micro Drive FC 51؛ تصویر نمونه از محصولات دانفوس.",
        "image_alt_en": "Danfoss VLT Micro Drive FC 51, shown as a representative product image.",
        "services": ["industrial-inverter-repair"],
        "brands": ["danfoss"],
        "focus_keyword_fa": keyword_fa,
        "focus_keyword_en": f"Danfoss Alarm {alarm}",
        "seo_title_en": f"{title_en} | ElectroGold",
        "seo_description_fa": excerpt_fa,
        "seo_description_en": excerpt_en,
    }


DANFOSS_ERROR_ARTICLES = [
    _article(
        "danfoss-vlt-alarm-2-live-zero",
        "Danfoss VLT FC 301/302 Alarm 2: Live Zero Error",
        "معنی Alarm 2 دانفوس در درایوهای VLT FC 301/302 و بررسی سیگنال آنالوگ، سیم‌کشی و تنظیم پارامتر 6-01.",
        "Understand Alarm 2 on Danfoss VLT FC 301/302 and check the configured analog signal, wiring and parameter 6-01.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 2 is the <strong>Live Zero Error</strong>. It is reported only when the Live Zero Timeout Function is enabled in parameter 6-01 and an analog input falls below 50% of its configured minimum value. The code does not, by itself, prove that the drive is defective.</p>
<h2>Possible causes</h2>
<ul><li>An open, loose or damaged analog-signal wire.</li><li>A transmitter, sensor or controller that is not sending the expected reference signal.</li><li>A mismatch between the configured input type and the connected signal.</li></ul>
<h2>Checks and safety</h2>
<p>A qualified technician should confirm parameter 6-01, identify the analog input in use, compare the configured signal type with the wiring and source device, and test the input signal using the FC 301/302 operating guide. Do not bypass the timeout or force a run command before the source of the missing signal is understood.</p>
""",
        alarm=2,
        keyword_fa="Alarm 2 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-4-mains-phase-loss",
        "Danfoss VLT FC 301/302 Alarm 4: Mains Phase Loss",
        "Alarm 4 در FC 301/302 به فقدان فاز یا عدم‌تعادل برق ورودی مربوط است؛ راهنمای بررسی ایمن تغذیه و یکسوساز را بخوانید.",
        "Alarm 4 on FC 301/302 indicates a missing or imbalanced mains phase; review safe supply and input-rectifier checks.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 4 means <strong>Mains Phase Loss</strong>. A supply phase may be missing, the mains-voltage imbalance may be excessive, or the input rectifier may be faulty. The alarm is a protection indication, not a complete diagnosis of which component has failed.</p>
<h2>Possible causes</h2>
<ul><li>An upstream fuse, breaker, contactor or supply conductor has opened or failed.</li><li>A loose, damaged or overheated input connection, or an abnormal supply-voltage imbalance.</li><li>A fault in the drive's input rectifier.</li></ul>
<h2>Checks and safety</h2>
<p>A qualified electrician should check the supply voltage and currents at the drive input and inspect upstream protective equipment. Isolate the supply and follow site procedures before opening a panel or inspecting terminals. If the supply is confirmed sound and Alarm 4 remains, the drive input section needs specialist assessment.</p>
""",
        alarm=4,
        keyword_fa="Alarm 4 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-7-dc-overvoltage",
        "Danfoss VLT FC 301/302 Alarm 7: DC-Link Overvoltage",
        "Alarm 7 دانفوس نشان‌دهندهٔ عبور ولتاژ لینک DC از حد مجاز است؛ انرژی برگشتی، رمپ توقف و مدار ترمز باید مدل‌محور بررسی شوند.",
        "Alarm 7 means the DC-link voltage has exceeded its limit; review regenerative energy, deceleration and braking hardware for the exact model.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 7 is <strong>DC Overvoltage</strong>. The drive may trip if its DC-link voltage exceeds the permitted limit. Regenerative energy during deceleration or an overhauling load can contribute, but supply conditions and the installed braking arrangement also matter.</p>
<h2>Possible causes</h2>
<ul><li>A deceleration ramp that is too short for the load's inertia.</li><li>A braking resistor, brake chopper or connection that is absent, incorrectly selected or faulty, where the application uses one.</li><li>An abnormal supply condition or another model-specific cause of a high DC-link voltage.</li></ul>
<h2>Checks and safety</h2>
<p>Record when the alarm occurs, such as during stopping, and have a qualified drive technician compare the settings and braking components with the motor, load and FC 301/302 documentation. Do not disable overvoltage protection or change ramp parameters by guesswork. The DC link can retain hazardous voltage after power is removed.</p>
""",
        alarm=7,
        keyword_fa="Alarm 7 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-8-dc-undervoltage",
        "Danfoss VLT FC 301/302 Alarm 8: DC-Link Undervoltage",
        "در FC 301/302، Alarm 8 افت ولتاژ لینک DC است؛ برق ورودی، منبع پشتیبان 24V و مدار شارژ اولیه را بررسی کنید.",
        "Alarm 8 on FC 301/302 is DC-link undervoltage; review the mains supply, 24 V backup and soft-charge circuit.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 8 is <strong>DC Undervoltage</strong>. When the DC-link voltage falls below its limit, the drive checks for a 24 V DC backup supply; if none is connected, it trips after a model-dependent delay.</p>
<h2>Possible causes</h2>
<ul><li>The incoming supply does not match the drive rating or drops under load.</li><li>A supply phase, fuse, contactor or input connection is faulty.</li><li>The soft-charge circuit or another internal DC-link component needs inspection.</li></ul>
<h2>Checks and safety</h2>
<p>A qualified electrician should verify the supply against the drive nameplate and assess the input and soft-charge circuit using the manufacturer procedure. Do not open the drive or make internal measurements unless trained and following the required isolation and discharge steps. Do not raise or defeat protection thresholds to hide the alarm.</p>
""",
        alarm=8,
        keyword_fa="Alarm 8 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-13-overcurrent",
        "Danfoss VLT FC 301/302 Alarm 13: Overcurrent",
        "Alarm 13 در FC 301/302 اضافه‌جریان است؛ بار مکانیکی، شتاب‌گیری، تطابق موتور و داده‌های پلاک را بررسی کنید.",
        "Alarm 13 is overcurrent on FC 301/302; review mechanical load, acceleration, drive sizing and motor nameplate data.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 13 is <strong>Overcurrent</strong>: the inverter peak-current limit has been exceeded. The operating guide notes that shock loading or rapid acceleration of a high-inertia load can contribute; the alarm alone does not identify a failed part.</p>
<h2>Possible causes</h2>
<ul><li>A jammed or heavily loaded mechanism, or a sudden change in load.</li><li>Acceleration that is too rapid for the motor and application.</li><li>Motor data or drive sizing that does not match the connected motor and duty.</li><li>A motor, cable or drive power-stage fault that requires qualified testing.</li></ul>
<h2>Checks and safety</h2>
<p>After the equipment is safely isolated, a qualified technician can check that the mechanism moves freely, confirm that the motor suits the drive and compare its nameplate data with parameters 1-20 through 1-25. Do not repeatedly reset the alarm or increase current limits as a workaround; stop if a short circuit or mechanical obstruction is suspected.</p>
""",
        alarm=13,
        keyword_fa="Alarm 13 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-14-earth-fault",
        "Danfoss VLT FC 301/302 Alarm 14: Earth Fault",
        "Alarm 14 دانفوس به جریان خروجی به زمین در مسیر کابل یا موتور اشاره دارد؛ بررسی عایقی باید با جداسازی کامل درایو انجام شود.",
        "Alarm 14 indicates output current to earth in the motor or cable path; insulation testing must be done with the drive isolated.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 14 is an <strong>Earth (Ground) Fault</strong>. The drive has detected current from an output phase to earth, either in the cable between the drive and motor or in the motor itself.</p>
<h2>Possible causes</h2>
<ul><li>Damaged or contaminated insulation in the motor cable.</li><li>An insulation fault in the motor winding or its connections.</li><li>A drive-side current-sensing or power-stage issue if the external motor circuit is sound.</li></ul>
<h2>Checks and safety</h2>
<p>Treat the alarm as an electrical hazard. A qualified technician should isolate the equipment and assess the motor and cable according to the manufacturer's procedure. Any megohmmeter test must be performed with the motor circuit disconnected from the drive; never apply an insulation tester to connected inverter electronics. Do not defeat protective earth or repeatedly restart the drive.</p>
""",
        alarm=14,
        keyword_fa="Alarm 14 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-16-short-circuit",
        "Danfoss VLT FC 301/302 Alarm 16: Short Circuit",
        "Alarm 16 درایو VLT FC 301/302 به اتصال کوتاه در موتور یا سیم‌کشی موتور مربوط است؛ حفاظت را دور نزنید.",
        "Alarm 16 on VLT FC 301/302 indicates a short circuit in the motor or motor wiring; do not bypass the protection.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 16 is <strong>Short Circuit</strong>. Danfoss describes it as a short circuit in the motor or motor wiring. The drive stops to protect its output stage; the alarm should not be treated as a routine reset condition.</p>
<h2>What may be involved?</h2>
<ul><li>A damaged motor cable or a short between conductors.</li><li>A fault in the motor winding or its terminal connections.</li><li>If the external circuit is sound, a drive output-stage fault requiring workshop diagnosis.</li></ul>
<h2>Safe next steps</h2>
<p>Keep the equipment isolated and have a qualified technician inspect the motor and wiring using procedures suited to the installation. Disconnect the motor circuit from the drive before insulation testing; applying a megohmmeter to connected drive outputs can damage the electronics. Do not repeatedly power-cycle or bypass the short-circuit protection.</p>
""",
        alarm=16,
        keyword_fa="Alarm 16 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-29-heatsink-temperature",
        "Danfoss VLT FC 301/302 Alarm 29: Heatsink Overtemperature",
        "Alarm 29 در FC 301/302 دمای بیش از حد هیت‌سینک است؛ تهویه، فن، دمای محیط و شرایط نصب را بررسی کنید.",
        "Alarm 29 means heatsink overtemperature on FC 301/302; review airflow, the fan, ambient temperature and installation conditions.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 29 is <strong>Heat Sink Temperature</strong>. The drive trips when the heatsink exceeds its permitted temperature; the reset point depends on the unit's power size and the alarm clears only after the temperature falls sufficiently.</p>
<h2>Conditions to review</h2>
<ul><li>High ambient temperature or inadequate clearance around the drive.</li><li>Blocked airflow, a dirty heatsink or a damaged cooling fan.</li><li>Motor-cable length or installation conditions that do not follow the manual.</li></ul>
<h2>Checks and safety</h2>
<p>Check the room and cabinet ventilation and record whether the alarm appears under a particular load or operating period. Internal fan, heatsink or temperature-sensor work should be handled by a qualified technician after isolation. Do not keep restarting a hot drive; correct the cooling or installation cause before returning the equipment to service.</p>
""",
        alarm=29,
        keyword_fa="Alarm 29 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-33-inrush-fault",
        "Danfoss VLT FC 301/302 Alarm 33: Inrush Fault",
        "Alarm 33 در FC 301/302 خطای Inrush است و می‌تواند پس از روشن‌شدن‌های مکرر در فاصلهٔ کوتاه ظاهر شود.",
        "Alarm 33 is an inrush fault on FC 301/302 and can follow too many power-ups within a short period.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 33 is an <strong>Inrush Fault</strong>. Danfoss describes it as too many power-ups within a short time period. It is not the DC-link undervoltage code; check the exact model and message before choosing a diagnostic path.</p>
<h2>What to review</h2>
<ul><li>The number and timing of recent power cycles.</li><li>Whether the drive has returned to its permitted operating temperature.</li><li>If the alarm persists, a possible DC-link fault to earth or another model-specific issue, as directed by the manual.</li></ul>
<h2>Safe next steps</h2>
<p>Stop repeated switching and allow the unit to cool as the operating guide directs. If the alarm returns, have a qualified technician inspect the DC link and installation using the exact model manual. Do not open the drive or attempt internal measurements without the required training and isolation procedure.</p>
""",
        alarm=33,
        keyword_fa="Alarm 33 دانفوس",
    ),
    _article(
        "danfoss-vlt-alarm-38-internal-fault",
        "Danfoss VLT FC 301/302 Alarm 38: Internal Fault",
        "Alarm 38 دانفوس یک خطای داخلی است؛ ثبت شمارهٔ جزئی پیام و تطبیق آن با راهنمای همان نسخه ضروری است.",
        "Alarm 38 is an internal fault; record its subcode and match it to the guide for the exact drive revision.",
        """
<p>On the VLT AutomationDrive FC 301/302, Alarm 38 means an <strong>Internal Fault</strong>. The display provides a code number that narrows the issue; Alarm 38 alone is not enough to identify a failed board or component.</p>
<h2>Information to record</h2>
<ul><li>The full alarm and subcode exactly as displayed.</li><li>The complete drive model, power rating and software or hardware revision, if available.</li><li>What the drive was doing when the alarm appeared and any recent changes or option installations.</li></ul>
<h2>Repair guidance</h2>
<p>Compare the subcode with the official operating guide for the installed FC 301/302 version. A qualified technician may check option installation and wiring where the code indicates it; recurring or unresolved internal faults should be referred to Danfoss service or a specialist repairer. Avoid repeated power cycling and do not replace components based only on the alarm number.</p>
""",
        alarm=38,
        keyword_fa="Alarm 38 دانفوس",
    ),
]


def _format_persian_body(raw):
    """Render the supplied Persian source as safe, readable article HTML."""
    blocks = [block.strip() for block in re.split(r"\n\s*\n", raw) if block.strip()]
    rendered = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) == 1 and len(block) <= 100 and block.endswith(":"):
            rendered.append(f"<h2>{html.escape(block[:-1])}</h2>")
        elif lines and all(line.startswith(("- ", "• ")) for line in lines):
            items = "".join(f"<li>{html.escape(line[2:])}</li>" for line in lines)
            rendered.append(f"<ul>{items}</ul>")
        else:
            escaped = html.escape(block).replace("\n", "<br>")
            rendered.append(f"<p>{escaped}</p>")
    rendered.append(
        '<p>منبع رسمی: '
        f'<a href="{html.escape(DANFOSS_FC301_302_MANUAL_URL, quote=True)}">'
        "راهنمای VLT AutomationDrive FC 301/FC 302</a></p>"
    )
    return "\n".join(rendered)


_source_articles = json.loads(
    Path(__file__).with_name("danfoss_error_articles_source.json").read_text(encoding="utf-8")
)

for _article_record in DANFOSS_ERROR_ARTICLES:
    _source = _source_articles[_article_record["slug"]]
    _article_record["title_fa"] = _source["title_fa"]
    _article_record["body_fa"] = _format_persian_body(_source["body_fa"])
    _article_record["seo_title_fa"] = f'{_source["title_fa"]} | الکتروگلد'
    _article_record["body_en"] += (
        '<p>Official source: '
        f'<a href="{html.escape(DANFOSS_FC301_302_MANUAL_URL, quote=True)}">'
        "VLT AutomationDrive FC 301/FC 302 Operating Guide</a></p>"
    )
