import type { Lang } from "./i18n";

export type FaultCodeSummary = { cause: string; solution: string };

/** A cautious first-check suggestion; the full linked guide covers model-specific details. */
export function quickFaultSolution(slug: string, title: string, lang: Lang): string {
  const text = `${slug} ${title}`.toLocaleLowerCase();
  const fa = lang === "fa";

  if (/f0015|f90/.test(text)) {
    return fa
      ? "کد را با دفترچهٔ مدل دقیق تطبیق دهید؛ معنی این کد بین سری‌های مختلف فرق می‌کند."
      : "Check the exact model manual; this code can mean different things across drive families.";
  }
  if (/communication|comm-error|ارتباط|مخابرات/.test(text)) {
    return fa
      ? "کابل ارتباطی، آدرس و تنظیمات پروتکل را با دفترچهٔ همان مدل تطبیق دهید."
      : "Check the communication cable, address, and protocol settings against the exact model manual.";
  }
  if (/ground|earth|isolation|اتصال.?به.?زمین|اتصال زمین|نشتی جریان|(?:^|[-\s])(gf|ug|iso)(?:$|[-\s])/.test(text)) {
    return fa
      ? "دستگاه را از مدار خارج کنید؛ بررسی عایق موتور و کابل و تست داخلی را به تکنسین بسپارید و حفاظت زمین را غیرفعال نکنید."
      : "Isolate the equipment and have a qualified technician check motor/cable insulation and the drive; never disable ground protection.";
  }
  if (/phase-loss|phase loss|phase.?loss|قطعی فاز|فقدان فاز|(?:^|[-\s])(phl|phf|pl|lf|pf|orp|f0020|f0021)(?:$|[-\s])/.test(text)) {
    return fa
      ? "وضعیت فازها و اتصالات ورودی/خروجی را طبق دستورالعمل بررسی کنید؛ تست برقی را به فرد متخصص بسپارید."
      : "Check phase status and input/output connections per the manual; leave electrical testing to a qualified technician.";
  }
  if (/external.?fault|خطای خارجی|(?:^|[-\s])(ef|f0085)(?:$|[-\s])/.test(text)) {
    return fa
      ? "ورودی خطا، مدار ایمنی و توقف اضطراری را با نقشهٔ همان دستگاه بررسی کنید؛ حفاظت را دور نزنید."
      : "Check the fault input, safety circuit, and emergency stop against the device diagram; do not bypass protections.";
  }
  if (/overvoltage|اضافه.?ولتاژ|dc.?bus.?overvoltage|(?:^|[-\s])(ov|osf|f0002)(?:$|[-\s])/.test(text)) {
    return fa
      ? "ولتاژ ورودی و زمان کاهش سرعت را بررسی کنید؛ بررسی مقاومت ترمز و باس DC را به تعمیرکار بسپارید."
      : "Check input voltage and deceleration settings; have a technician inspect the braking resistor and DC bus.";
  }
  if (/undervoltage|افت ولتاژ|کمبود ولتاژ|(?:^|[-\s])(uv|usf|f0003|uv1)(?:$|[-\s])/.test(text)) {
    return fa
      ? "ولتاژ تغذیه و اتصالات ورودی را طبق دفترچه بررسی کنید؛ داخل درایو را باز نکنید."
      : "Check supply voltage and input connections per the manual; do not open the drive.";
  }
  if (/overload|اضافه.?بار|(?:^|[-\s])(ol|ol1|ol2|olf)(?:$|[-\s])/.test(text)) {
    return fa
      ? "بار مکانیکی و جریان موتور را با ظرفیت درایو و پلاک موتور تطبیق دهید؛ تنظیمات حفاظتی را دستکاری نکنید."
      : "Compare mechanical load and motor current with the drive rating and motor nameplate; do not alter protection settings.";
  }
  if (/overheat|overheating|overtemperature|داغ|دمای بالا|(?:^|[-\s])(oh|oh1|ohf|f0004|f0011)(?:$|[-\s])/.test(text)) {
    return fa
      ? "تهویه، دمای محیط و مسیر گردش هوا را بررسی کنید و اجازه دهید دستگاه خنک شود؛ در صورت تکرار، سرویس لازم است."
      : "Check ventilation, ambient temperature, and airflow; let the unit cool and arrange service if the fault returns.";
  }
  if (/overcurrent|instantaneous.?overcurrent|جریان اضافه|اضافه.?جریان|(?:^|[-\s])(oc|ocf|f0001)(?:$|[-\s])/.test(text)) {
    return fa
      ? "بار مکانیکی، مشخصات موتور و کابل را بررسی کنید؛ از ریست مکرر خودداری کنید."
      : "Check the mechanical load, motor data, and cable; avoid repeated resets.";
  }
  return fa
    ? "کد را با دفترچهٔ مدل دقیق تطبیق دهید و از ریست مکرر یا باز کردن دستگاه خودداری کنید؛ اگر خطا تکرار شد، بررسی تخصصی لازم است."
    : "Match the code to the exact model manual. Avoid repeated resets or opening the unit; seek specialist help if it returns.";
}
