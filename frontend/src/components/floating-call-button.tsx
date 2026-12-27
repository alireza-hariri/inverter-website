import type { Lang } from "@/lib/i18n";
import { BALE_BOT_URL } from "@/lib/contact-links";

export default function FloatingCallButton({
  lang,
  phone,
  mobile,
}: {
  lang: Lang;
  phone: string;
  mobile: string;
}) {
  const fa = lang === "fa";
  const contactLink = (number: string) => `tel:${number.replace(/[^\d+]/g, "")}`;

  return (
    <details className="floating-call">
      <summary
        className="floating-call__trigger"
        aria-label={fa ? "نمایش راه‌های تماس و پیام" : "Show call and message options"}
        title={fa ? "تماس یا پیام" : "Call or message us"}
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
          <path
            d="M5.2 3.8h3.1l1.5 4.1-1.9 1.6a15.3 15.3 0 0 0 6.6 6.6l1.6-1.9 4.1 1.5v3.1c0 .8-.7 1.5-1.5 1.5A15.9 15.9 0 0 1 3.7 5.3c0-.8.7-1.5 1.5-1.5Z"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <span className="floating-call__bubble" dir={fa ? "rtl" : "ltr"} aria-hidden="true">
          {fa ? "تماس یا پیام؟" : "Call or message?"}
        </span>
        <span className="sr-only">{fa ? "تماس یا پیام با ما" : "Call or message us"}</span>
      </summary>
      <div className="floating-call__panel" role="group" aria-label={fa ? "راه‌های تماس و پیام" : "Contact options"}>
        <p className="floating-call__title">{fa ? "تماس یا پیام در بله" : "Call or message on Bale"}</p>
        {phone ? (
          <a href={contactLink(phone)} className="floating-call__link">
            <span>{fa ? "تلفن شرکت" : "Company phone"}</span>
            <bdi dir="ltr">{phone}</bdi>
          </a>
        ) : null}
        {mobile ? (
          <a href={contactLink(mobile)} className="floating-call__link">
            <span>{fa ? "شماره همراه" : "Mobile"}</span>
            <bdi dir="ltr">{mobile}</bdi>
          </a>
        ) : null}
        <a href={BALE_BOT_URL} className="floating-call__link" target="_blank" rel="noopener noreferrer">
          <span>{fa ? "پیام در بله" : "Message on Bale"}</span>
          <bdi dir="ltr">ElectroGold</bdi>
        </a>
      </div>
    </details>
  );
}
