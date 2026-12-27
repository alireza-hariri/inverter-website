"""Bilingual QMA elevator-drive fault guides transcribed from supplied Word files."""

import html
import json
import re
from pathlib import Path


QMA_ERROR_ARTICLES = [
    {
        "slug": "qma-drive-brake-error-be",
        "title_en": "QMA Brake Error (BE): Elevator Brake Diagnosis",
        "excerpt_fa": "علت‌های احتمالی خطای BE در درایو آسانسور QMA و ملاحظات بررسی هماهنگی ترمز و درایو را بخوانید.",
        "excerpt_en": "Review possible QMA BE causes and how qualified technicians assess brake and drive coordination.",
        "body_en": """
<p>A <strong>Brake Error (BE)</strong> may indicate that brake feedback or operation did not match the timing or conditions expected by the QMA drive. The exact meaning and monitored signals depend on the installed model and elevator control system.</p>
<h2>Possible causes</h2>
<p>Potential causes include a brake coil or mechanical brake problem, an interruption in the brake command or feedback circuit, loose wiring, or a supply issue during starting. A drive-side output or brake-control fault is also possible; the code alone does not identify the failed part.</p>
<h2>Professional diagnosis</h2>
<p>A qualified elevator technician records the model, code and motion symptoms, then checks the brake, control sequence, wiring and settings against the installation drawings and the exact manuals. The drive and brake should be function-tested together after any repair.</p>
<h2>Safety</h2>
<p>A brake fault can affect safe elevator operation. Keep the elevator out of service as required by site procedures and do not bypass brake monitoring or attempt an adjustment as a workaround. Inspection and testing belong to qualified elevator personnel.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال بررسی ترمز و موتور کششی آسانسور در موتورخانه",
        "image_alt_en": "Elevator technician inspecting a traction motor and brake assembly in a machine room.",
        "image_query": "QMA elevator drive brake system inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Brake Error (BE) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Brake Error BE Diagnosis | ElectroGold",
        "seo_description_fa": "بررسی تخصصی خطای BE در درایو آسانسور QMA با توجه به ترمز، فرمان‌ها و مدل دقیق دستگاه.",
        "seo_description_en": "Model-specific QMA BE diagnosis covering elevator brake operation, commands and drive coordination.",
    },
    {
        "slug": "qma-drive-communication-error-ce",
        "title_en": "QMA Communication Error (CE): Controller Link Diagnosis",
        "excerpt_fa": "خطای ارتباط CE درایو QMA را با توجه به کابل، نویز و تطابق تنظیمات کنترلر بررسی کنید.",
        "excerpt_en": "Diagnose QMA CE faults by reviewing the controller link, wiring, interference and matching settings.",
        "body_en": """
<p>A <strong>Communication Error (CE)</strong> can mean that expected data is not being exchanged between the QMA drive and the elevator controller. The interface and fault definition vary by model and system configuration.</p>
<h2>Possible causes</h2>
<p>Loose or damaged communication wiring, electrical interference, duplicate device addresses, mismatched communication parameters, or a fault in an interface or controller can interrupt the link. Do not assume a particular protocol or connector without checking the equipment documentation.</p>
<h2>Checks and repair</h2>
<p>A qualified technician identifies both connected devices and verifies cable condition, routing, termination and supported settings against their manuals. If the external link is sound, the drive or controller communication interface may need specialist testing.</p>
<h2>Safety</h2>
<p>Communication faults can stop or disrupt elevator operation. Do not bridge signals or change settings by guesswork to restore service. Work should be performed by qualified elevator personnel with the equipment secured against unintended movement.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال بررسی سیم‌کشی ارتباطی در تابلو درایو آسانسور",
        "image_alt_en": "Technician inspecting communication wiring in an elevator drive control cabinet.",
        "image_query": "elevator drive controller communication wiring inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "رفع خطای Communication Error (CE) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Communication Error CE Diagnosis | ElectroGold",
        "seo_description_fa": "عیب‌یابی خطای CE درایو QMA با بررسی ارتباط کنترلر، کابل‌کشی و تنظیمات مستندشده.",
        "seo_description_en": "QMA CE troubleshooting for the elevator-controller link, wiring and documented communication settings.",
    },
    {
        "slug": "qma-drive-encoder-error",
        "title_en": "QMA Encoder Error: Elevator Feedback Signal Diagnosis",
        "excerpt_fa": "علت‌های خطای انکودر QMA را در بازخورد، کابل، نصب مکانیکی و تنظیمات مدل بررسی کنید.",
        "excerpt_en": "Review QMA encoder-fault causes involving feedback, cabling, mechanical installation and model settings.",
        "body_en": """
<p>An <strong>Encoder Error</strong> may occur when the drive receives missing, noisy or unexpected motor feedback. In an elevator system this feedback is part of motion control, so the exact model, encoder and control configuration must be identified.</p>
<h2>Possible causes</h2>
<p>Causes may include a loose connector or damaged cable, electrical interference, an encoder or interface fault, mechanical movement at the mounting, or a mismatch between the encoder and the drive configuration.</p>
<h2>Professional diagnosis</h2>
<p>A qualified technician checks the feedback path at both ends, cable routing and shielding, mechanical installation and configured encoder data against the relevant manuals. If wiring and configuration are correct, the encoder or drive interface may need specialist testing.</p>
<h2>Safety</h2>
<p>Do not bypass feedback protection or run an elevator with unreliable speed or position feedback. Secure the equipment and have an elevator specialist verify motion and leveling after repair.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال بررسی انکودر و کابل بازخورد موتور آسانسور",
        "image_alt_en": "Elevator technician checking an encoder and feedback cable on a traction motor.",
        "image_query": "elevator motor encoder feedback inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Encoder در درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Encoder Error Diagnosis and Repair | ElectroGold",
        "seo_description_fa": "بررسی خطای انکودر درایو آسانسور QMA از نظر کابل، بازخورد، نصب و تنظیمات مدل.",
        "seo_description_en": "QMA encoder-fault checks for feedback wiring, installation and model-specific settings.",
    },
    {
        "slug": "qma-drive-ground-fault-ef",
        "title_en": "QMA Ground/Earth Fault (EF): Safe Elevator Drive Diagnosis",
        "excerpt_fa": "خطای EF درایو QMA می‌تواند به نشتی عایقی موتور یا کابل مربوط باشد؛ بررسی آن را به متخصص بسپارید.",
        "excerpt_en": "QMA EF may involve motor or cable insulation leakage; have the elevator drive checked by a qualified specialist.",
        "body_en": """
<p>A <strong>Ground Fault / Earth Fault (EF)</strong> indication may mean the drive has detected leakage or an unintended electrical path to earth. The detection method and thresholds are model-specific, and the code is not a location-specific diagnosis.</p>
<h2>Possible causes</h2>
<p>Damaged motor-cable insulation, a motor winding insulation problem, moisture or contamination at electrical connections, an earthing issue, or an internal drive fault may contribute. The exact source must be established using procedures suitable for the connected equipment.</p>
<h2>Professional diagnosis</h2>
<p>A qualified technician isolates the elevator system and assesses the motor, cable, earthing and drive in accordance with the QMA manual and installation requirements. Insulation tests must use suitable equipment and must not be applied through connected drive electronics.</p>
<h2>Safety</h2>
<p>Treat an earth-fault indication as a potential electrical hazard. Do not touch exposed conductors, defeat protective earth or continue repeated resets. Inspection and electrical testing belong to qualified personnel.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال آزمون کابل موتور آسانسور با دستگاه سنجش عایق",
        "image_alt_en": "Qualified technician testing an isolated elevator motor cable with an insulation meter.",
        "image_query": "elevator inverter motor cable insulation inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی ایمن خطای Ground Fault (EF) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Ground Fault EF Diagnosis | ElectroGold",
        "seo_description_fa": "بررسی تخصصی EF درایو QMA با ارزیابی عایق موتور و کابل، اتصال زمین و بخش داخلی درایو.",
        "seo_description_en": "Qualified QMA EF diagnosis covering motor and cable insulation, earthing and drive hardware.",
    },
    {
        "slug": "qma-drive-overcurrent-oc",
        "title_en": "QMA Overcurrent (OC): Elevator Drive Fault Diagnosis",
        "excerpt_fa": "خطای OC درایو QMA می‌تواند به بار، موتور، کابل یا بخش قدرت مربوط باشد؛ مدل و زمان رخداد را ثبت کنید.",
        "excerpt_en": "QMA OC may involve load, motor, cabling or the power stage; record the exact model and when it occurs.",
        "body_en": """
<p>An <strong>Overcurrent (OC)</strong> fault means a monitored current has exceeded a protection limit. The threshold and code behavior depend on the QMA drive model and elevator application; the code alone does not prove that a power component has failed.</p>
<h2>Possible causes</h2>
<p>A mechanical obstruction or excessive load, motor or cable fault, unsuitable motor data, demanding acceleration, or an internal current-sensing or power-stage issue may contribute.</p>
<h2>Diagnosis and repair</h2>
<p>Record whether the fault occurs at startup, during travel or under a particular load. A qualified elevator technician checks the motor, cabling, mechanical system and settings against the nameplates and manuals before assessing internal drive components.</p>
<h2>Safety</h2>
<p>Do not raise current limits, bypass protection or repeatedly reset the drive to keep the elevator running. Electrical and mechanical checks should be performed by qualified personnel with the elevator secured.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین تعمیر درایو در حال اندازه‌گیری جریان موتور با کلمپ‌متر",
        "image_alt_en": "Drive repair specialist checking an isolated motor and inverter output with a clamp meter.",
        "image_query": "elevator inverter power stage technician inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "رفع خطای Overcurrent (OC) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Overcurrent OC Diagnosis and Repair | ElectroGold",
        "seo_description_fa": "عیب‌یابی خطای OC درایو آسانسور QMA با بررسی بار، موتور، کابل و بخش قدرت.",
        "seo_description_en": "QMA OC diagnosis covering elevator load, motor, wiring and drive power hardware.",
    },
    {
        "slug": "qma-drive-overheating-oh",
        "title_en": "QMA Overheating (OH): Cooling and Load Checks",
        "excerpt_fa": "برای بررسی OH درایو QMA، تهویه، فن، دمای محل نصب و شرایط بار را طبق مدل ارزیابی کنید.",
        "excerpt_en": "QMA OH diagnosis considers ventilation, fan operation, installation temperature and load conditions.",
        "body_en": """
<p>An <strong>Overheating (OH)</strong> indication means a temperature protection has reached its model-specific limit. The affected sensor or component and permissible operating conditions should be confirmed from the drive manual.</p>
<h2>Possible causes</h2>
<p>Restricted airflow, a failed fan, dust on cooling surfaces, a hot or poorly ventilated installation space, or sustained operation beyond the intended duty may raise temperature. A sensor or internal drive fault is also possible.</p>
<h2>Diagnosis</h2>
<p>A qualified technician checks the installation clearances, airflow, fan condition and operating history against the QMA documentation. If the fault remains after external conditions are addressed, temperature sensing and power components may need workshop assessment.</p>
<h2>Safety</h2>
<p>Do not open or clean energized equipment, and do not keep resetting a hot drive. Allow inspection and repair to qualified elevator personnel.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال بررسی فن خنک‌کننده و هیت‌سینک تابلو درایو",
        "image_alt_en": "Elevator technician inspecting a drive cabinet's cooling fans and heat sink.",
        "image_query": "elevator drive cooling fan heatsink inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Overheating (OH) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Overheating OH Diagnosis | ElectroGold",
        "seo_description_fa": "بررسی خطای OH درایو QMA با ارزیابی فن، مسیر هوا، دمای نصب و شرایط کاری.",
        "seo_description_en": "Diagnose QMA OH faults by reviewing fans, airflow, installation temperature and operating duty.",
    },
    {
        "slug": "qma-drive-speed-deviation-sd",
        "title_en": "QMA Speed Deviation (SD): Elevator Motion Diagnosis",
        "excerpt_fa": "خطای SD QMA را با بررسی بازخورد سرعت، ترمز، بار و وضعیت مکانیکی آسانسور عیب‌یابی کنید.",
        "excerpt_en": "QMA SD troubleshooting considers speed feedback, brake operation, load and elevator mechanics.",
        "body_en": """
<p>A <strong>Speed Deviation (SD)</strong> indication may mean measured motor speed differs from the commanded or expected speed by more than the configured tolerance. The exact interpretation depends on the QMA model and motion-control setup.</p>
<h2>Possible causes</h2>
<p>Potential causes include unreliable encoder feedback, a brake that does not release as expected, mechanical drag or load conditions, motor performance, or model-specific control settings.</p>
<h2>Professional checks</h2>
<p>A qualified elevator technician records when the deviation occurs and reviews the drive code with controller commands, feedback, brake operation, motor data and mechanical condition. Settings should be compared with approved commissioning records and the exact manuals, not adjusted by trial and error.</p>
<h2>Safety</h2>
<p>Speed or leveling irregularities can affect elevator operation. Do not increase tolerances or disable monitoring to suppress the fault. Verify the complete elevator motion and safety functions after repair.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "مهندسان آسانسور در حال بررسی بازخورد سرعت موتور کششی",
        "image_alt_en": "Elevator engineers reviewing motor speed feedback beside a traction machine.",
        "image_query": "elevator motor speed feedback diagnostic technician",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Speed Deviation (SD) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Speed Deviation SD Diagnosis | ElectroGold",
        "seo_description_fa": "بررسی خطای SD درایو QMA با ارزیابی سرعت موتور، انکودر، ترمز و شرایط مکانیکی آسانسور.",
        "seo_description_en": "QMA SD diagnosis covering motor feedback, brake operation and elevator mechanical conditions.",
    },
    {
        "slug": "qma-drive-undervoltage-uv",
        "title_en": "QMA Undervoltage (UV): Input Supply and DC-Link Diagnosis",
        "excerpt_fa": "علت UV درایو QMA را در پایداری برق ورودی، اتصالات و مدار داخلی بررسی کنید.",
        "excerpt_en": "QMA UV diagnosis considers incoming supply stability, connections and internal drive circuitry.",
        "body_en": """
<p>An <strong>Undervoltage (UV)</strong> indication may mean the drive's input or internal DC-link voltage has fallen below a model-specific threshold. The code should be interpreted using the manual for the installed QMA unit.</p>
<h2>Possible causes</h2>
<p>A supply dip or phase problem, a poor input connection, a heavily loaded start, or an internal rectifier, capacitor or voltage-sensing issue may contribute. Timing and site supply conditions help distinguish possible causes.</p>
<h2>Diagnosis and repair</h2>
<p>A qualified electrician or elevator technician checks supply conditions and connections with correctly rated equipment, then assesses internal drive components only if external causes are ruled out. Record the model and whether the fault appears at startup, during travel or after a supply interruption.</p>
<h2>Safety</h2>
<p>Drive capacitors may retain hazardous voltage after power is removed. Do not open the unit or make internal measurements unless trained and following the manufacturer's isolation and discharge procedure.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال اندازه‌گیری برق ورودی تابلو درایو آسانسور",
        "image_alt_en": "Elevator technician measuring incoming supply at a drive cabinet.",
        "image_query": "elevator inverter incoming power supply inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Undervoltage (UV) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Undervoltage UV Diagnosis and Repair | ElectroGold",
        "seo_description_fa": "بررسی خطای UV درایو QMA با توجه به برق ورودی، اتصالات و مدار باس DC.",
        "seo_description_en": "QMA UV diagnosis covering incoming power, connections and DC-link circuitry.",
    },
    {
        "slug": "qma-drive-overvoltage-ov",
        "title_en": "QMA Overvoltage (OV): Braking Energy and Supply Checks",
        "excerpt_fa": "خطای OV درایو QMA را با توجه به کاهش سرعت، مدار ترمز و وضعیت برق ورودی بررسی کنید.",
        "excerpt_en": "QMA OV checks consider deceleration, braking hardware and incoming supply conditions.",
        "body_en": """
<p>An <strong>Overvoltage (OV)</strong> indication may mean the drive's DC-link voltage exceeded its model-specific limit. In an elevator, returned motor energy during deceleration or an overhauling load can be relevant, but the fault may also involve the supply or drive hardware.</p>
<h2>Possible causes</h2>
<p>Rapid deceleration, braking hardware or wiring problems on models equipped for it, high or unstable input voltage, or an internal DC-link or sensing fault may contribute. Not every QMA model uses the same braking arrangement.</p>
<h2>Professional diagnosis</h2>
<p>A qualified technician records the model and when OV occurs, then checks the supply, approved motion settings and applicable braking components against the manufacturer's documentation. Internal DC-link checks should be performed only by a trained repairer.</p>
<h2>Safety</h2>
<p>Do not disable OV protection or change deceleration settings by guesswork. Hazardous voltage can remain inside the drive after shutdown; isolate and test only under the manufacturer's safe-work procedure.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال بررسی مقاومت ترمز و تابلو اینورتر آسانسور",
        "image_alt_en": "Drive specialist inspecting a braking resistor and inverter cabinet in a machine room.",
        "image_query": "elevator inverter braking resistor drive inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Overvoltage (OV) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Overvoltage OV Diagnosis and Repair | ElectroGold",
        "seo_description_fa": "بررسی OV درایو QMA با ارزیابی کاهش سرعت، مدار ترمز، برق ورودی و باس DC.",
        "seo_description_en": "QMA OV diagnosis covering deceleration, applicable braking hardware, input supply and DC link.",
    },
    {
        "slug": "qma-drive-phase-loss-pl",
        "title_en": "QMA Phase Loss (PL): Supply and Motor Circuit Diagnosis",
        "excerpt_fa": "خطای PL درایو QMA را با تفکیک فاز ورودی و خروجی و بررسی ایمن موتور و کابل پیگیری کنید.",
        "excerpt_en": "Investigate QMA PL faults by distinguishing input and output conditions and checking the motor circuit safely.",
        "body_en": """
<p>A <strong>Phase Loss (PL)</strong> indication may refer to a missing or abnormal input or output phase, depending on the QMA model and protection settings. Check the exact manual before interpreting the code.</p>
<h2>Possible causes</h2>
<p>Input-side causes may include a supply, fuse or connection problem. On the motor side, a loose or damaged cable, winding issue, current-sensing fault or internal power-stage problem may be involved.</p>
<h2>Professional diagnosis</h2>
<p>A qualified electrician or elevator technician distinguishes the input and output sides using appropriately rated instruments, then checks the motor and wiring against the installation records. If external circuits are sound, the drive's sensing and power sections may need workshop testing.</p>
<h2>Safety</h2>
<p>Do not operate the elevator with a confirmed phase fault or bypass the protection. Electrical isolation and testing must follow the applicable site and manufacturer safety procedures.</p>
""",
        "author": "تیم فنی الکتروگلد",
        "image_alt_fa": "تکنسین در حال بررسی اتصالات سه‌فاز در تابلو درایو آسانسور",
        "image_alt_en": "Elevator technician checking three-phase supply connections at a drive cabinet.",
        "image_query": "elevator inverter three phase motor wiring inspection",
        "services": ["elevator-inverter-repair"], "brands": ["kyuma"],
        "seo_title_fa": "عیب‌یابی خطای Phase Loss (PL) درایو QMA | الکتروگلد",
        "seo_title_en": "QMA Phase Loss PL Diagnosis | ElectroGold",
        "seo_description_fa": "عیب‌یابی PL درایو آسانسور QMA با تفکیک ورودی و خروجی و ارزیابی ایمن کابل و موتور.",
        "seo_description_en": "QMA PL troubleshooting that distinguishes input and output faults and safely assesses motor wiring.",
    },
]


_source_articles = json.loads(
    Path(__file__).with_name("qma_error_articles_source.json").read_text(encoding="utf-8")
)


def _format_persian_body(raw):
    """Format the supplied Persian guide while keeping concise labels as headings."""
    blocks = [block.strip() for block in re.split(r"\n\s*\n", raw) if block.strip()]
    rendered = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if lines and all(line.startswith(("• ", "- ")) for line in lines):
            items = "".join(f"<li>{html.escape(line[2:])}</li>" for line in lines)
            rendered.append(f"<ul>{items}</ul>")
        elif len(block) <= 140 and block.endswith((":", "؟")):
            rendered.append(f"<h2>{html.escape(block[:-1])}</h2>")
        else:
            rendered.append(f"<p>{html.escape(block).replace(chr(10), '<br>')}</p>")
    return "\n".join(rendered)


for _article in QMA_ERROR_ARTICLES:
    _source = _source_articles[_article["slug"]]
    _article["title_fa"] = _source["title_fa"]
    _article["body_fa"] = _format_persian_body(_source["body_fa"])
