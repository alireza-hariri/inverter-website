import type { Lang } from "@/lib/i18n";

export default function FloatingCallButton({
  lang,
  phone,
  mobile,
}: {
  lang: Lang;
  phone: string;
  mobile: string;
}) {
  if (!phone && !mobile) return null;

  const fa = lang === "fa";
  const contactLink = (number: string) => `tel:${number.replace(/[^\d+]/g, "")}`;

  return (
    <details className="floating-call">
      <summary
        className="floating-call__trigger"
        aria-label={fa ? "نمایش شماره‌های تماس" : "Show call options"}
        title={fa ? "تماس با ما" : "Call us"}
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
          {fa ? "سؤالی دارید؟" : "Need a quick call?"}
        </span>
        <span className="sr-only">{fa ? "تماس با ما" : "Call us"}</span>
      </summary>
      <div className="floating-call__panel" role="group" aria-label={fa ? "شماره‌های تماس" : "Call numbers"}>
        <p className="floating-call__title">{fa ? "تماس مستقیم با شرکت" : "Call the company"}</p>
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
      </div>
    </details>
  );
}
