"use client";

import { useState } from "react";
import type { Lang } from "@/lib/i18n";

const FAULT_EXPLANATIONS = [
  {
    code: "Overcurrent",
    faTitle: "اضافه جریان لحظه‌ای",
    enTitle: "Overcurrent",
    fa: "این هشدار یعنی جریان خروجی از حد مجاز دستگاه بالاتر رفته است. بار سنگین، گیر مکانیکی موتور یا تنظیم نامتناسب پارامترها از علت‌های محتمل‌اند.",
    en: "This warning means the output current has exceeded the drive’s permitted limit. Excessive load, a mechanically stuck motor, or unsuitable parameter settings are possible causes.",
  },
  {
    code: "Overvoltage",
    faTitle: "اضافه ولتاژ DC",
    enTitle: "Overvoltage",
    fa: "ولتاژ باس DC از محدوده مجاز بالاتر رفته است. افزایش ولتاژ ورودی یا برگشت انرژی هنگام کاهش سرعت می‌تواند باعث آن شود.",
    en: "The DC bus voltage has risen above its permitted range. High supply voltage or energy returning during deceleration can cause this warning.",
  },
  {
    code: "Undervoltage",
    faTitle: "افت ولتاژ ورودی DC",
    enTitle: "Undervoltage",
    fa: "ولتاژ ورودی یا باس DC کمتر از حد مجاز است. افت شبکه، قطع یا شل بودن اتصال‌ها و منبع تغذیه نامناسب از علت‌های محتمل‌اند.",
    en: "The input or DC bus voltage is below the permitted range. A supply dip, loose or interrupted connections, or an unsuitable power source may be responsible.",
  },
  {
    code: "Drive Overheat",
    faTitle: "داغ شدن هیت‌سینک",
    enTitle: "Drive Overheat",
    fa: "دمای درایو یا هیت‌سینک از حد مجاز گذشته است. تهویه ناکافی، دمای محیط بالا یا کارکرد سنگین می‌تواند موجب هشدار شود.",
    en: "The drive or its heatsink has exceeded its temperature limit. Poor ventilation, high ambient temperature, or sustained heavy operation can trigger the warning.",
  },
  {
    code: "Motor Overload",
    faTitle: "اضافه بار موتور",
    enTitle: "Motor Overload",
    fa: "موتور برای مدت مشخص بیش از ظرفیت نامی بار کشیده است. بار مکانیکی زیاد یا تنظیم نادرست جریان نامی موتور می‌تواند عامل آن باشد.",
    en: "The motor has drawn more than its rated load for a set period. Excessive mechanical load or an incorrect motor rated-current setting may be the cause.",
  },
  {
    code: "Inverter Overload",
    faTitle: "اضافه بار اینورتر",
    enTitle: "Inverter Overload",
    fa: "خروجی اینورتر برای مدت مشخص از ظرفیت مجاز آن فراتر رفته است. بار زیاد یا انتخاب اینورتر کوچک‌تر از نیاز سیستم از علت‌های رایج‌اند.",
    en: "The inverter output has exceeded its rated capacity for a set period. Excessive load or an inverter undersized for the system are common causes.",
  },
  {
    code: "Ground Fault",
    faTitle: "اتصال به زمین / نشتی",
    enTitle: "Ground Fault",
    fa: "دستگاه نشتی جریان به زمین یا ضعف عایقی در مدار خروجی را تشخیص داده است. این هشدار می‌تواند به کابل، موتور یا رطوبت مربوط باشد و نیازمند بررسی تخصصی است.",
    en: "The drive has detected current leakage to ground or weak insulation on the output circuit. The cable, motor, or moisture may be involved, so the cause needs qualified inspection.",
  },
  {
    code: "Input Phase Loss",
    faTitle: "قطع فاز ورودی برق",
    enTitle: "Input Phase Loss",
    fa: "یکی از فازهای ورودی وجود ندارد یا ولتاژ فازها نامتوازن است. قطع فاز، فیوز یا اتصال ورودی معیوب از علت‌های محتمل‌اند.",
    en: "An input phase is missing or the phase voltages are unbalanced. A supply interruption, fuse, or faulty input connection may be responsible.",
  },
  {
    code: "Output Phase Loss",
    faTitle: "قطع فاز خروجی موتور",
    enTitle: "Output Phase Loss",
    fa: "یکی از فازهای خروجی به موتور برقرار نیست یا جریان فازها نامتوازن است. کابل، اتصالات یا سیم‌پیچ موتور ممکن است نیاز به بررسی داشته باشند.",
    en: "An output phase to the motor is missing or the phase currents are unbalanced. The cable, connections, or motor windings may need inspection.",
  },
  {
    code: "External Fault",
    faTitle: "خطای خارجی",
    enTitle: "External Fault",
    fa: "ورودی خطای خارجی دستگاه فعال شده است. علت دقیق به تجهیز متصل و مدار فرمان یا اینترلاک دستگاه وابسته است.",
    en: "The drive’s external-fault input has been activated. The exact cause depends on the connected equipment and its control or interlock circuit.",
  },
] as const;

type FaultCode = (typeof FAULT_EXPLANATIONS)[number]["code"];

export default function FaultCodeExplanations({ lang }: { lang: Lang }) {
  const fa = lang === "fa";
  const [selectedCode, setSelectedCode] = useState<FaultCode>(FAULT_EXPLANATIONS[0].code);
  const selectedFault = FAULT_EXPLANATIONS.find((fault) => fault.code === selectedCode) ?? FAULT_EXPLANATIONS[0];

  return (
    <section
      className="mt-5 overflow-hidden rounded-3xl border border-white/15 bg-gradient-to-b from-[#14294d] to-[#09142b] p-4 text-start shadow-lg md:p-6"
      aria-labelledby="fault-code-explanations-title"
      dir={fa ? "rtl" : "ltr"}
    >
      <div className="flex items-center justify-between gap-4">
        <h3 id="fault-code-explanations-title" className="font-extrabold text-white">
          {fa ? "کدهای خطای متداول" : "Common fault codes"}
        </h3>
        <div className="flex items-center gap-3 text-[10px] font-bold tracking-wider text-white/60" aria-hidden="true">
          <span className="inline-flex items-center gap-1.5"><i className="size-2 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />RUN</span>
          <span className="inline-flex items-center gap-1.5"><i className="size-2 rounded-full bg-rose-500 shadow-[0_0_8px_#f43f5e]" />FAULT</span>
        </div>
      </div>

      <div className="my-4 rounded-2xl border border-sky-300/15 bg-[#030a18] px-4 py-5 text-center shadow-inner md:py-6">
        <span className="block text-[10px] font-bold tracking-[0.25em] text-sky-300/70" dir="ltr">FAULT</span>
        <span className="mt-2 block font-mono text-xl font-black tracking-wide text-cyan-300 drop-shadow-[0_0_10px_rgba(103,232,249,0.45)] md:text-2xl" dir="ltr" aria-live="polite">
          {selectedFault.code}
        </span>
      </div>

      <div className="flex flex-wrap justify-center gap-2">
        {FAULT_EXPLANATIONS.map((fault) => (
          <button
            key={fault.code}
            type="button"
            aria-pressed={selectedCode === fault.code}
            onClick={() => setSelectedCode(fault.code)}
            className={`min-h-16 min-w-32 max-w-56 basis-32 grow rounded-xl border px-3 py-2 text-center transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#f5cf5e] ${
              selectedCode === fault.code
                ? "border-[#f5cf5e] bg-[#f5cf5e] text-[#1a1405] shadow-md"
                : "border-white/15 bg-white/5 text-white hover:border-white/40 hover:bg-white/10"
            }`}
          >
            <span className="block text-xs font-extrabold leading-5">{fa ? fault.faTitle : fault.enTitle}</span>
            {fa ? <span className={`mt-0.5 block text-[10px] leading-4 ${selectedCode === fault.code ? "text-[#51420b]" : "text-white/55"}`} dir="ltr">{fault.code}</span> : null}
          </button>
        ))}
      </div>

      <article className="mt-4 rounded-2xl border border-white/10 bg-white/[0.06] p-4" aria-live="polite">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="rounded-md bg-[#f5cf5e] px-2 py-1 font-mono text-xs font-black text-[#1a1405]" dir="ltr">{selectedFault.code}</span>
          <h4 className="font-bold text-white">{fa ? selectedFault.faTitle : selectedFault.enTitle}</h4>
        </div>
        <p className="mt-2 text-sm leading-7 text-white/75">{selectedFault[lang]}</p>
      </article>

      <p className="mt-2 border-t border-white/10 pt-3 text-xs leading-5 text-white/60">
        {fa
          ? "معنای دقیق هشدار و حدود مجاز با توجه به برند و مدل فرق می‌کند؛ برای تشخیص قطعی، دفترچه همان دستگاه را بررسی کنید."
          : "Exact meanings and limits vary by brand and model; consult the device’s manual for a definitive interpretation."}
      </p>
    </section>
  );
}
