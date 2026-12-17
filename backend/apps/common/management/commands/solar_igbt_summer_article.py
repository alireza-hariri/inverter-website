"""Summer solar-inverter IGBT failure prevention guide."""

SOLAR_IGBT_SUMMER_ARTICLE = {
    "slug": "summer-solar-inverter-igbt-failure-causes-prevention",
    "article_type": "general",
    "published_days_ago": 0,
    "title_fa": "۵ دلیل اصلی سوختن IGBT اینورترهای خورشیدی در تابستان (و روش‌های پیشگیری از آن)",
    "title_en": "5 Main Causes of Solar Inverter IGBT Failure in Summer—and How to Prevent Them",
    "excerpt_fa": "گرمای تابستان، تهویهٔ نامناسب، اضافه‌بار و نوسان شبکه می‌توانند به IGBT اینورتر خورشیدی فشار وارد کنند. با این راهنمای کاربردی، علت‌های رایج و راه‌های پیشگیری را بشناسید.",
    "excerpt_en": "Summer heat, poor ventilation, overload and grid disturbances can stress a solar inverter's IGBTs. Learn the common causes and practical ways to reduce the risk.",
    "body_fa": """
<p>تابستان برای نیروگاه‌های خورشیدی و اینورترهای آن‌ها فصل پرفشاری است. هم‌زمان با افزایش تابش و تولید، دمای محیط و تجهیزات نیز بالا می‌رود. IGBT یکی از قطعات اصلی بخش قدرت اینورتر است و ترکیب گرما، بار نامناسب و اختلال‌های الکتریکی می‌تواند عمر آن را کم کند یا به خرابی آن بینجامد.</p>
<p>سوختن IGBT ممکن است دستگاه را از مدار خارج کند و هزینهٔ تعمیر قابل‌توجهی داشته باشد. در این راهنما پنج علت رایج و راهکارهای پیشگیری را مرور می‌کنیم. علت دقیق خرابی را باید با بررسی مدل دستگاه، سابقهٔ خطا و شرایط نصب مشخص کرد؛ یک نشانه به‌تنهایی برای تشخیص قطعی کافی نیست.</p>

<h2>۱. افت عملکرد سامانهٔ خنک‌کننده؛ فن و هیت‌سینک</h2>
<p>اینورترها برای دفع حرارت از فن، مسیر عبور هوا و هیت‌سینک استفاده می‌کنند. گردوغبار و گرفتگی فیلتر می‌تواند جریان هوا را کم کند و کارکرد طولانی فن در محیط گرم نیز احتمال فرسودگی آن را بالا می‌برد. در نتیجه دمای قطعات قدرت ممکن است از محدودهٔ کاری مجاز فراتر برود.</p>
<p><strong>راه پیشگیری:</strong> طبق دستورالعمل سازنده، فیلترها و مسیرهای هوا را بازبینی و تمیز کنید و صدای غیرعادی، لرزش یا افت دور فن را جدی بگیرید. سرویس یا تعویض قطعه باید با رعایت دستورالعمل ایمنی دستگاه انجام شود.</p>

<h2>۲. بارگذاری نامناسب یا کار مداوم بیرون از محدودهٔ مجاز</h2>
<p>بار AC فراتر از ظرفیت نامی، طراحی نامناسب آرایهٔ پنل‌ها یا تنظیمات نادرست می‌تواند باعث افزایش دما و فعال‌شدن محدودسازی توان شود. نسبت DC به AC در بعضی طراحی‌ها عمداً بزرگ‌تر انتخاب می‌شود؛ این موضوع به‌تنهایی به معنی اضافه‌بارِ غیرمجاز نیست و باید با محدوده‌های مجاز همان مدل و شرایط پروژه سنجیده شود. گرمای محیط نیز می‌تواند توان قابل‌دسترس و حاشیهٔ حرارتی دستگاه را کاهش دهد.</p>
<p><strong>راه پیشگیری:</strong> ظرفیت و آرایش پنل‌ها را با مشخصات اینورتر تطبیق دهید و در ساعت‌های اوج تولید، روند دما، جریان، کاهش توان و کدهای خطا را از سامانهٔ پایش بررسی کنید. تکرار محدودسازی توان یا خطا را به‌عنوان نشانه‌ای برای بررسی علت در نظر بگیرید، نه دلیلی برای خاموش‌کردن حفاظت‌ها.</p>

<h2>۳. اضافه‌ولتاژهای گذرا، صاعقه و اختلال شبکه</h2>
<p>صاعقه، قطع‌و‌وصل شبکه یا اضافه‌ولتاژهای گذرا می‌توانند به بخش‌های حفاظتی و قدرت اینورتر فشار وارد کنند. اگر حفاظت‌ها وجود نداشته باشند، آسیب دیده باشند یا متناسب با طراحی سامانه انتخاب نشده باشند، تنش الکتریکی ممکن است به قطعات قدرت از جمله IGBTها برسد.</p>
<p><strong>راه پیشگیری:</strong> وضعیت SPDهای مناسبِ سمت DC و AC، اتصالات و سامانهٔ هم‌بندی و ارت را به‌صورت دوره‌ای و مطابق نقشهٔ پروژه، استانداردهای محلی و دستورالعمل سازنده بررسی کنید. مقدار مقاومت ارت باید بر اساس همین الزامات تعیین شود؛ یک عدد ثابت، مانند ۳ اهم، برای همهٔ سایت‌ها قابل تعمیم نیست. طراحی و آزمون حفاظت را به فرد واجد صلاحیت بسپارید.</p>

<h2>۴. ایراد در مدار درایور گیت یا کلیدزنی IGBT</h2>
<p>مدار درایور، فرمان روشن و خاموش‌شدن IGBT را فراهم می‌کند. فرسودگی قطعات، افت تغذیه، اتصال نامناسب یا نویز می‌تواند شکل و زمان‌بندی فرمان را مختل کند. کلیدزنی نامناسب، در صورت وجود، ممکن است تلفات و گرمای موضعی را بالا ببرد. این ایراد معمولاً با مشاهدهٔ ظاهری به‌تنهایی قابل تشخیص نیست و باید در کنار عوامل دیگر بررسی شود.</p>
<p><strong>راه پیشگیری:</strong> خطاهای تکرارشونده یا خرابی مشابه را برای بررسی تخصصی ثبت کنید. تست درایور گیت، خازن‌ها و قطعات برد قدرت باید پس از ایمن‌سازی کامل دستگاه و توسط تعمیرکار آشنا با همان مدل انجام شود؛ دست‌کاری بردِ برقدار خطر برق‌گرفتگی و قوس الکتریکی دارد.</p>

<h2>۵. نصب در محل داغ یا با تهویهٔ ناکافی</h2>
<p>نصب زیر تابش مستقیم آفتاب، رعایت‌نکردن فاصله‌های تهویه یا قرارگرفتن اینورتر در اتاقک بسته می‌تواند دمای ورودی هوا و داخل دستگاه را بالا ببرد. تجمع هوای گرم باعث می‌شود هیت‌سینک و فن نتوانند حرارت را به‌اندازهٔ کافی دفع کنند و اینورتر بیشتر وارد محدودسازی توان یا حفاظت دمایی شود.</p>
<p><strong>راه پیشگیری:</strong> محل نصب، فاصله‌های پیرامونی و گردش هوای ورودی و خروجی را مطابق دفترچهٔ همان مدل انتخاب کنید. سایه‌بان باید مانع تابش مستقیم باشد، بدون آنکه مسیر تهویه را مسدود کند. برای اتاقک، تهویهٔ مناسب و خروج هوای گرم را در نظر بگیرید و از محبوس‌کردن دستگاه در کابینت نامناسب بپرهیزید.</p>

<h2>اگر اینورتر خطا داد یا بوی سوختگی داشت چه کنید؟</h2>
<p>خاموشی ناگهانی، کاهش توان، خطای دما یا بوی سوختگی را نادیده نگیرید و دستگاه را بدون یافتن علت، پی‌درپی ریست نکنید؛ ریست مکرر می‌تواند خرابی را تشدید کند. از بازکردن دستگاه یا لمس اتصالات خودداری کنید، چون حتی پس از قطع برق ممکن است انرژی خطرناک در مدار باقی بماند. کد خطا، مدل دستگاه و عکس واضح از نمایشگر یا پلاک را برای ارزیابی اولیه آماده کنید و بررسی داخلی را به تکنسین واجد صلاحیت بسپارید.</p>

<h2>خدمات تخصصی الکتروگلد</h2>
<p>الکتروگلد خدمات عیب‌یابی اینورترهای خورشیدی و آسانسوری، تست سرد و گرم زیر بار و تعمیر یا تعویض قطعات را ارائه می‌دهد. عکس خطا یا مدل اینورتر را در واتساپ برای کارشناسان بفرستید تا دربارهٔ مراحل بعدی و هزینهٔ بررسی راهنمایی شوید.</p>
<p><a href="https://wa.me/989998703705">ارسال عکس خطا یا مدل دستگاه در واتساپ — استعلام هزینه</a></p>
""",
    "body_en": """
<p>Summer puts solar plants and their inverters under additional thermal and electrical stress. Higher ambient temperatures, installation conditions, load and electrical disturbances can all contribute to power-stage failures. IGBTs are key components in an inverter's power stage, but the exact cause of a failure must be confirmed from the model, fault history and site conditions.</p>
<p>This guide reviews five common risk factors and practical prevention steps. A single alarm or symptom is not enough to diagnose a failed IGBT.</p>

<h2>1. Reduced cooling performance</h2>
<p>Fans, air paths and heat sinks remove heat from an inverter. Dusty filters, blocked vents or a worn fan can reduce airflow and raise component temperatures, especially during long periods of high output.</p>
<p><strong>Prevention:</strong> Inspect and clean filters and air paths according to the manufacturer's instructions. Investigate unusual fan noise, vibration or reduced speed, and have service performed using the equipment's safety procedure.</p>

<h2>2. Inappropriate loading or operation outside permitted limits</h2>
<p>AC loading beyond the inverter's rating, an incorrectly designed PV array or unsuitable settings can increase thermal stress and trigger power derating. A DC-to-AC ratio above one may be an intentional design choice; it is not automatically an overload. Check the exact inverter's limits and project conditions. High ambient temperature can also reduce available output and thermal headroom.</p>
<p><strong>Prevention:</strong> Verify array sizing and configuration against the inverter specifications. During peak production, monitor temperature, current, derating and recurring fault codes. Do not disable protection functions to keep the unit running.</p>

<h2>3. Transient overvoltage, lightning and grid disturbances</h2>
<p>Lightning, grid switching and transient overvoltages can stress an inverter's protection and power stages. Missing, damaged or incorrectly selected protection may leave power components, including IGBTs, exposed to excessive electrical stress.</p>
<p><strong>Prevention:</strong> Have suitable AC- and DC-side surge protection, connections, bonding and earthing inspected against the project design, local requirements and manufacturer instructions. Earthing limits are site-specific; a single resistance value cannot be applied to every installation. Protection design and testing should be handled by a qualified person.</p>

<h2>4. Gate-driver or switching faults</h2>
<p>The gate-driver circuit provides the commands that switch IGBTs on and off. A deteriorated component, unstable supply, poor connection or noise may affect those commands. Abnormal switching, if present, can increase losses and local heating. It requires proper diagnosis and cannot be confirmed by visual inspection alone.</p>
<p><strong>Prevention:</strong> Keep a record of recurring faults and have the driver, capacitors and power board checked by a technician familiar with the model. Internal tests must only be performed after the equipment has been made safe; energized boards present electric-shock and arc-flash hazards.</p>

<h2>5. Hot installation location or inadequate ventilation</h2>
<p>Direct sun, insufficient clearance or an enclosed equipment room can raise inlet-air and internal temperatures. Trapped hot air makes it harder for the fan and heat sink to dissipate heat and can lead to repeated thermal derating or protective shutdowns.</p>
<p><strong>Prevention:</strong> Follow the model-specific clearance and airflow requirements. A shade should block direct sun without obstructing ventilation. Provide a suitable path for cool air to enter and hot air to leave any equipment room.</p>

<h2>What to do if the inverter reports a fault or smells burnt</h2>
<p>Do not ignore a sudden shutdown, loss of output, overtemperature alarm or burning smell, and do not repeatedly reset the inverter without addressing the cause. Avoid opening the unit or touching its connections: hazardous energy may remain after power is disconnected. Record the fault code and model, take a clear photo of the display or nameplate, and leave internal inspection to a qualified technician.</p>

<h2>ElectroGold specialist services</h2>
<p>ElectroGold provides diagnostics for solar and elevator inverters, cold and hot load testing, and component repair or replacement. Send the inverter model or a clear fault photo on WhatsApp to ask about next steps and assessment costs.</p>
<p><a href="https://wa.me/989998703705">Send a fault photo or inverter model on WhatsApp — ask about assessment costs</a></p>
""",
    "author": "تیم فنی الکتروگلد",
    "image_query": "technician inspecting inverter power electronics board",
    "services": ["solar-inverter-repair"],
    "brands": [],
    "seo_title_fa": "۵ علت سوختن IGBT اینورتر خورشیدی در تابستان و راه پیشگیری | الکتروگلد",
    "seo_title_en": "Solar Inverter IGBT Failure in Summer: 5 Causes and Prevention | ElectroGold",
    "seo_description_fa": "با ۵ علت رایج خرابی IGBT اینورتر خورشیدی در گرمای تابستان و روش‌های پیشگیری از آن، از تهویه تا حفاظت اضافه‌ولتاژ، آشنا شوید.",
    "seo_description_en": "Learn five common causes of solar-inverter IGBT failure in summer and how to reduce the risk, from cooling and loading to surge protection.",
    "focus_keyword_fa": "سوختن IGBT اینورتر خورشیدی",
    "focus_keyword_en": "solar inverter IGBT failure",
    "image_alt_fa": "تکنسین در حال بررسی برد الکترونیکی",
    "image_alt_en": "Technician inspecting an electronic control board",
}
