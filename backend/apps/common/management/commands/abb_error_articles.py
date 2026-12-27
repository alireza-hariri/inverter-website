"""Bilingual, model-qualified ABB drive fault guides."""

import html
import json
import re
from pathlib import Path


ABB_DRIVES_URL = "https://library.abb.com/"


def _article(slug, title_en, excerpt_fa, excerpt_en, body_en, *, keyword_fa):
    return {
        "slug": slug,
        "article_type": "brand_specific",
        "title_en": title_en,
        "excerpt_fa": excerpt_fa,
        "excerpt_en": excerpt_en,
        "body_en": body_en,
        "author": "تیم فنی الکتروگلد",
        "image_query": "ABB ACS880 variable frequency drive service",
        "image_alt_fa": "درایو ABB ACS880 به‌عنوان تصویر نمونه‌ای از محصولات درایو ABB.",
        "image_alt_en": "ABB ACS880 drive shown as a representative ABB product image.",
        "services": ["industrial-inverter-repair"],
        "brands": ["abb"],
        "focus_keyword_fa": keyword_fa,
        "focus_keyword_en": f"ABB {title_en.split(':', 1)[0]}",
        "seo_title_en": f"{title_en} | ElectroGold",
        "seo_description_fa": excerpt_fa,
        "seo_description_en": excerpt_en,
    }


ABB_ERROR_ARTICLES = [
    _article(
        "abb-drive-communication-failure",
        "ABB Drive Communication Failure: Network and Fieldbus Checks",
        "عیب‌یابی قطع ارتباط در درایو ABB با بررسی کابل، ماژول ارتباطی، تنظیمات شبکه و تطبیق پروتکل با مدل دستگاه.",
        "Troubleshoot ABB drive communication problems by checking cabling, the installed option, network settings and model support.",
        """
<p>A <strong>communication failure</strong> means that a drive and another device are not exchanging expected data, or that communication has become unreliable. ABB drives use different interfaces and optional fieldbus adapters across product families, so the message and supported protocol depend on the exact drive, firmware and installed option.</p>
<h2>Possible causes</h2>
<ul><li>A loose, damaged or incorrectly terminated network cable.</li><li>Electrical interference, poor shielding or an unsuitable cable route.</li><li>A mismatch in node address, baud rate, protocol settings or controller configuration.</li><li>A fault or compatibility issue in the fieldbus adapter, controller port or firmware.</li></ul>
<h2>Checks and safety</h2>
<p>Record the full drive model, displayed message, controller model and adapter type. Compare both ends of the connection with their own manuals, then inspect the cable route and network diagnostics. Do not assume that every ABB drive supports the same protocol, and do not bypass safety-related signals to restore communication.</p>
""",
        keyword_fa="خطای ارتباطی درایو ABB",
    ),
    _article(
        "abb-drive-dc-bus-overvoltage",
        "ABB Drive DC-Bus Overvoltage: Regenerative Energy Checks",
        "افزایش ولتاژ لینک DC در درایو ABB می‌تواند با انرژی برگشتی و توقف سریع مرتبط باشد؛ مقاومت ترمز و مدل دقیق را بررسی کنید.",
        "DC-link overvoltage may involve regenerative energy and rapid stopping; check braking hardware and the exact ABB drive model.",
        """
<p>A <strong>DC-bus overvoltage</strong> indication means the intermediate-circuit voltage has exceeded the limit for that drive. Regenerative energy from the motor during deceleration or an overhauling load is one possible cause, but the exact threshold and protection behavior vary by ABB family.</p>
<h2>Possible causes</h2>
<ul><li>A short deceleration time for the load's inertia or operating cycle.</li><li>A braking resistor, chopper or connection that is unsuitable or faulty, where the drive configuration uses one.</li><li>An input-supply condition or internal sensing issue that requires model-specific assessment.</li></ul>
<h2>Checks and safety</h2>
<p>Record whether the message occurs during stopping, braking or steady operation. A qualified drive technician should compare ramp settings and any braking components with the motor, load and exact ABB manual. Do not disable overvoltage protection or adjust parameters by guesswork; the DC link may remain hazardous after isolation.</p>
""",
        keyword_fa="اضافه‌ولتاژ باس DC درایو ABB",
    ),
    _article(
        "abb-drive-encoder-feedback-fault",
        "ABB Drive Encoder/Feedback Fault: Signal Quality Diagnosis",
        "خطای Encoder/Feedback در درایو ABB را با تطبیق نوع فیدبک، تنظیمات، کابل و کارت رابط با مدل دقیق بررسی کنید.",
        "Diagnose an ABB encoder or feedback fault by matching the feedback device, settings, cable and interface to the exact model.",
        """
<p>An <strong>encoder/feedback fault</strong> can mean the drive is receiving a signal that is noisy, inconsistent or inconsistent with its configured feedback device. Closed-loop and servo arrangements differ, so the exact message, encoder type and interface must be identified before interpreting the fault.</p>
<h2>Possible causes</h2>
<ul><li>A damaged encoder, loose connector or feedback cable fault.</li><li>Electrical interference, poor shield termination or unsuitable cable routing.</li><li>A mismatch between the selected encoder type, signal format, resolution and drive configuration.</li><li>A fault in an encoder interface option or its connection to the control unit.</li></ul>
<h2>Checks and safety</h2>
<p>Record the full model and feedback option, then compare the encoder data and configured settings with the relevant manuals. A qualified technician should test the signal path using appropriate equipment. Do not move a motor or machine by hand while it may be energized, and do not bypass feedback monitoring.</p>
""",
        keyword_fa="خطای انکودر درایو ABB",
    ),
    _article(
        "abb-drive-encoder-feedback-loss",
        "ABB Drive Encoder/Feedback Loss: Missing Signal Checks",
        "در خطای قطع فیدبک ABB، کابل، کانکتور، تغذیه و سازگاری کارت انکودر را طبق مدل بررسی کنید؛ ولتاژ ثابتی برای همه مدل‌ها فرض نکنید.",
        "For ABB feedback loss, check the cable, connector, supply and interface against the exact model; do not assume one supply voltage fits all drives.",
        """
<p><strong>Encoder/feedback loss</strong> describes a condition where the drive does not receive an expected feedback signal. This differs from a signal that is present but noisy or incorrectly scaled. The alarm name and detection logic depend on the drive family and installed feedback option.</p>
<h2>Possible causes</h2>
<ul><li>An open or damaged feedback cable or connector.</li><li>Loss of the encoder's specified supply or a wiring error.</li><li>An incompatible encoder, feedback card or parameter configuration.</li><li>A failed encoder or drive-side interface.</li></ul>
<h2>Checks and safety</h2>
<p>Use the exact model and option manuals to identify the required encoder supply and signal terminals; ABB configurations do not all use the same voltage or pinout. A qualified technician should inspect the connection and test the signal path with the motor secured against unintended movement. Do not probe or reconnect feedback wiring on energized equipment.</p>
""",
        keyword_fa="قطع سیگنال فیدبک درایو ABB",
    ),
    _article(
        "abb-drive-ground-fault",
        "ABB Drive Ground Fault: Motor and Cable Insulation Checks",
        "خطای اتصال زمین در ABB می‌تواند از نشتی در موتور یا کابل خروجی باشد؛ آزمون عایقی را فقط با جداسازی درایو انجام دهید.",
        "An ABB ground-fault indication may involve motor or output-cable leakage; insulation tests must be performed with the drive disconnected.",
        """
<p>A <strong>ground-fault</strong> indication may mean that current is leaking from the motor-output circuit to earth. The monitored circuit and exact fault code vary by ABB drive family; the message alone does not identify whether the motor, cable or drive is responsible.</p>
<h2>Possible causes</h2>
<ul><li>Damaged motor-cable insulation or contamination at a connection.</li><li>An insulation fault in the motor winding.</li><li>A drive-side sensing or power-stage fault if the external circuit is confirmed sound.</li></ul>
<h2>Checks and safety</h2>
<p>Treat the indication as a potential electrical hazard. A qualified technician should isolate the equipment and assess the motor and cable under the applicable ABB procedure. Any megohmmeter test must be made with the motor circuit fully disconnected from the drive; never apply an insulation tester to connected inverter electronics. Keep protective earth connected and do not repeatedly restart the unit.</p>
""",
        keyword_fa="خطای اتصال زمین درایو ABB",
    ),
    _article(
        "abb-drive-internal-hardware-fault",
        "ABB Drive Internal Hardware Fault: Record the Full Message",
        "خطای سخت‌افزاری داخلی ABB بدون مدل و کد کامل قابل تشخیص نیست؛ پیام، زیرکد و نسخه دستگاه را ثبت کنید.",
        "An ABB internal hardware fault cannot be diagnosed from a generic label; record the full message, subcode and drive revision.",
        """
<p>An <strong>internal hardware fault</strong> is a broad description, not a diagnosis of a particular board or component. ABB error messages and subcodes differ across product families, firmware and installed options; obtain the full display text before selecting a repair path.</p>
<h2>Information to record</h2>
<ul><li>The exact fault text, number and any subcode.</li><li>The full drive model, power rating and software or hardware revision, if available.</li><li>Operating conditions when the fault appeared and any recent wiring or option changes.</li></ul>
<h2>Repair guidance</h2>
<p>Match the recorded message to the manual for the installed drive and option. Internal inspection, board testing and power cycling should follow that manual and be performed by qualified personnel. Do not repeatedly reset the drive or replace components based only on a generic “hardware fault” description.</p>
""",
        keyword_fa="خطای سخت‌افزاری داخلی درایو ABB",
    ),
    _article(
        "abb-drive-motor-overload",
        "ABB Drive Motor Overload: Thermal Model and Load Checks",
        "اضافه‌بار موتور در ABB معمولاً به جریان و مدت کار وابسته است؛ بار مکانیکی، داده‌های پلاک و خنک‌کاری را بررسی کنید.",
        "ABB motor overload protection reflects current over time; review mechanical load, nameplate data and motor cooling.",
        """
<p>A <strong>motor-overload</strong> trip generally means the drive's thermal model estimates that the motor has exceeded its permitted operating duty. It is different from an instantaneous overcurrent trip; the exact protection method depends on the drive settings and motor configuration.</p>
<h2>Possible causes</h2>
<ul><li>A process or mechanical load above the motor's rating, including binding or increased friction.</li><li>Incorrect motor nameplate data or thermal-protection settings.</li><li>Repeated starts, a demanding duty cycle or inadequate motor cooling.</li><li>A motor or wiring issue that causes sustained abnormal current.</li></ul>
<h2>Checks and safety</h2>
<p>Compare the motor nameplate, drive configuration and load duty using the correct ABB manual. Check whether the motor fan and cooling path are operating as intended. Do not raise overload limits or repeatedly reset the trip to keep the process running; investigate the cause first.</p>
""",
        keyword_fa="اضافه‌بار موتور درایو ABB",
    ),
    _article(
        "abb-drive-overcurrent",
        "ABB Drive Overcurrent: Motor, Load and Output-Circuit Checks",
        "خطای جریان بیش از حد ABB را از اضافه‌بار حرارتی تفکیک کنید؛ اتصال کوتاه، بار، موتور و کابل را با روش ایمن بررسی کنید.",
        "Distinguish an ABB overcurrent trip from thermal overload and safely assess the motor, load and output circuit.",
        """
<p>An <strong>overcurrent</strong> trip means a monitored current has exceeded a protection limit. It may occur rapidly, unlike a thermal motor-overload trip that accumulates over time. ABB fault numbers and trip behavior vary by model; use the code shown on the installed drive.</p>
<h2>Possible causes</h2>
<ul><li>A short circuit or insulation problem in the motor or output cable.</li><li>A jammed mechanism, shock load or acceleration demand the drive cannot meet.</li><li>Incorrect motor data, drive sizing or application settings.</li><li>A drive-side current-sensing or power-stage fault.</li></ul>
<h2>Checks and safety</h2>
<p>Record whether the trip occurs at startup, during acceleration or under steady load. A qualified technician should isolate the equipment before inspecting the motor circuit. Disconnect the motor and cable from the drive before insulation testing; never apply a megohmmeter to connected inverter outputs. Do not repeatedly reset the trip or raise current limits as a workaround.</p>
""",
        keyword_fa="خطای اضافه‌جریان درایو ABB",
    ),
    _article(
        "abb-drive-overvoltage-diagnosis",
        "ABB Drive Overvoltage: Identify the Source Before Adjusting Settings",
        "عنوان Overvoltage به‌تنهایی علت را مشخص نمی‌کند؛ مدل، کد کامل و زمان رخداد را برای تفکیک برق ورودی از لینک DC ثبت کنید.",
        "An overvoltage label alone is not a diagnosis; record the model, full code and timing to distinguish supply from DC-link causes.",
        """
<p>An <strong>overvoltage</strong> message is not identical across all ABB drive families. Confirm whether the display identifies the DC link, input supply or another protection before changing settings. If the message specifically concerns the DC bus, see the related <a href="../articles/abb-drive-dc-bus-overvoltage">ABB DC-bus overvoltage guide</a>.</p>
<h2>What to record</h2>
<ul><li>The exact fault text or number and the full drive model.</li><li>Whether it appears during deceleration, regenerative operation, startup or steady running.</li><li>Recent changes to the supply, motor, load, braking hardware or drive parameters.</li></ul>
<h2>Safe diagnostic path</h2>
<p>A qualified technician should compare the message with the manual for the installed ABB series, then assess the relevant supply or DC-link measurements and braking arrangement. Do not increase trip thresholds or change ramp settings by guesswork; excessive voltage can damage equipment and the DC link can remain hazardous after shutdown.</p>
""",
        keyword_fa="خطای اضافه‌ولتاژ درایو ABB",
    ),
    _article(
        "abb-drive-undervoltage",
        "ABB Drive Undervoltage: Supply and DC-Link Checks",
        "افت ولتاژ درایو ABB می‌تواند به شبکه ورودی یا لینک DC مربوط باشد؛ برق، اتصالات و کد همان مدل را بررسی کنید.",
        "ABB undervoltage can involve the input supply or DC link; check the supply, connections and model-specific fault code.",
        """
<p>An <strong>undervoltage</strong> indication means a monitored voltage has fallen below the limit for that ABB drive. Depending on the product family, this may concern the incoming supply or the DC link; do not infer the subsystem from the word alone.</p>
<h2>Possible causes</h2>
<ul><li>A supply sag or phase issue, particularly when a large load starts.</li><li>A loose or damaged input connection, fuse or contactor.</li><li>A rectifier, pre-charge or DC-link component that requires specialist assessment.</li></ul>
<h2>Checks and safety</h2>
<p>Record the exact model and message, and note whether the fault occurs at startup or under load. A qualified electrician should verify the supply against the nameplate and inspect upstream connections. If the supply is stable and the fault persists, have the drive's internal circuits checked by a qualified repairer. Do not open the drive or alter undervoltage protection settings as a workaround.</p>
""",
        keyword_fa="خطای افت ولتاژ درایو ABB",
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
            rendered.append(f"<p>{html.escape(block).replace(chr(10), '<br>')}</p>")
    rendered.append(
        '<p>مرجع رسمی: برای تفسیر کد و پارامترها، دفترچهٔ مدل دقیق را از '
        f'<a href="{html.escape(ABB_DRIVES_URL, quote=True)}">'
        "بخش درایوهای ABB</a> دریافت کنید. عنوان خطا بین سری‌ها یکسان نیست.</p>"
    )
    return "\n".join(rendered)


_source_articles = json.loads(
    Path(__file__).with_name("abb_error_articles_source.json").read_text(encoding="utf-8")
)

for _article_record in ABB_ERROR_ARTICLES:
    _source = _source_articles[_article_record["slug"]]
    _article_record["title_fa"] = _source["title_fa"]
    _article_record["body_fa"] = _format_persian_body(_source["body_fa"])
    _article_record["seo_title_fa"] = f'{_source["title_fa"]} | الکتروگلد'
    _article_record["body_en"] += (
        '<p>Official reference: consult the manual for the exact model and fault message through '
        f'<a href="{html.escape(ABB_DRIVES_URL, quote=True)}">'
        "ABB Drives</a>. Fault labels and codes vary by series.</p>"
    )
