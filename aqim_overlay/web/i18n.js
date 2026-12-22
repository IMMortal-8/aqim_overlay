/* Bilingual Arabic / English localization engine for Aqim Overlay */
(function () {
  "use strict";

  const AR_TO_EN = {
    // Brand & Sidebar
    "أَقِمْ — تذكير الصلاة للاعبين": "Aqim Overlay — Prayer Times for Gamers",
    "أَقِمْ": "Aqim",
    "الإصدار 2.0.0": "Version 2.0.0",
    "الأوفرلاي مفعّل": "Overlay Active",
    "الأوفرلاي متوقف": "Overlay Paused",
    "الرئيسية والمواقيت": "Dashboard & Times",
    "المدينة والموقع": "City & Location",
    "أوقات المسجد": "Mosque Times",
    "الأوفرلاي والمظهر": "Overlay & Style",
    "التنبيهات والصوت": "Alerts & Audio",
    "الإعدادات والتحديث": "Settings & Updates",
    "جديد": "New",
    "إضافة Stream Deck": "Stream Deck Plugin",
    "البث المباشر (OBS)": "Live Stream (OBS)",
    "الجولة التعريفية": "Welcome Tour",
    "إنهاء التطبيق": "Quit App",
    "تطوير:": "Built by:",
    "نواف": "Nawaf",

    // Topbar
    "الرياض": "Riyadh",
    "تغيير": "Change",
    "تغيير المدينة": "Change City",
    "حساب فلكي محلي": "Offline Calculation",
    "تحديث المواقيت": "Refresh Prayer Times",
    "التنقل الرئيسي": "Main Navigation",
    "تفعيل أو إيقاف الأوفرلاي": "Toggle Overlay",
    "أقسام التطبيق": "App Sections",

    // Dashboard Hero & Timeline
    "🕌 الصلاة القادمة": "🕌 Next Prayer",
    "جاري تحميل مواقيت الصلاة...": "Loading prayer times...",
    "متبقي": "Remaining",
    "✓ صليت / إخفاء التنبيه الحالي": "✓ Prayed / Dismiss Current Alert",
    "معاينة قبل الأذان": "Preview Pre-Adhan",
    "معاينة الأذان": "Preview Adhan",
    "معاينة الإقامة (عاجل)": "Preview Iqamah (Urgent)",
    "إخفاء المعاينة": "Hide Preview",
    "مواقيت اليوم": "Today's Prayer Times",
    "وقت الشروق اليوم:": "Sunrise today:",
    "تعديل أوقات المسجد (الأذان والإقامة) ←": "Adjust Mosque Times (Adhan & Iqamah) →",
    "خط سير اليوم": "Day Timeline",
    "من الفجر إلى العشاء — ومؤشر الوقت الحالي": "From Fajr to Isha — with live current time marker",
    "الآن --:--": "Now --:--",

    // Location View
    "اختر مدينتك (مثل الأحساء، الرياض، جدة...) أو حدد موقعك تلقائياً لضبط المواقيت بدقة.": "Choose your city or auto-detect your location for accurate prayer times.",
    "تحديد موقعي تلقائياً": "Auto-Detect Location",
    "🌍 بحث عالمي": "🌍 Global Search",
    "ابحث عن أي مدينة (الأحساء، نيويورك، هيوستن، Orlando، London...)": "Search any city (Riyadh, New York, Houston, Orlando, London...)",
    "الكل": "All",
    "السعودية": "Saudi Arabia",
    "الخليج": "Gulf",
    "أمريكا وكندا": "US & Canada",
    "العالم العربي": "Arab World",
    "أوروبا والعالم": "Europe & World",
    "نتائج البحث العالمي (توقيت تلقائي حسب الولاية والـ DST):": "Global Search Results (automatic timezone & DST):",
    "إغلاق": "Close",
    "إحداثيات مخصصة (اختياري)": "Custom Coordinates (Optional)",
    "تفعيل الإحداثيات المخصصة": "Enable custom coordinates",
    "استخدم هذا الخيار إذا لم تكن مدينتك في القائمة أو أردت إحداثيات مسجدك بالضبط.": "Use this if your city isn't listed or you want exact coordinates for your local mosque.",
    "اسم المدينة / الحي": "City / Neighborhood Name",
    "مثال: الهفوف — حي السلمانية": "e.g., Downtown Mosque",
    "خط العرض (Latitude)": "Latitude",
    "خط الطول (Longitude)": "Longitude",
    "فرق التوقيت (UTC)": "UTC Offset",
    "حفظ الإحداثيات المخصصة": "Save Custom Coordinates",
    "طريقة الحساب والمزامنة": "Calculation Method & Sync",
    "طريقة حساب المواقيت": "Calculation Method",
    "مذهب وقت العصر": "Asr Juristic Method",
    "الجمهور (الشافعي / الحنبلي)": "Standard (Shafi / Maliki / Hanbali)",
    "الحنفي (العصر المتأخر)": "Hanafi (Later Asr)",
    "تعديل التاريخ الهجري": "Hijri Date Adjustment",
    "-2 يوم": "-2 Days",
    "-1 يوم": "-1 Day",
    "0 (تلقائي)": "0 (Auto)",
    "+1 يوم": "+1 Day",
    "+2 يوم": "+2 Days",
    "المزامنة عبر الإنترنت (Aladhan API)": "Online Sync (Aladhan API)",
    "يزامن المواقيت يومياً ويحتفظ بنسخة محلية للعمل أوفلاين.": "Syncs daily prayer times and caches them locally for offline use.",

    // Mosque View
    "تعديل أوقات المسجد (الأذان والإقامة)": "Mosque Times (Adhan & Iqamah)",
    "بعض المساجد تتقدم أو تتأخر في الأذان أو تختلف في مدة الإقامة — عدّل كل صلاة وشاهد الوقت الفعلي مباشرة.": "Fine-tune Adhan offsets and Iqamah durations per prayer to match your local mosque to the minute.",
    "قوالب سريعة للإقامة:": "Quick Iqamah Presets:",
    "الافتراضي السعودي (25/20/20/10/20)": "Saudi Standard (25/20/20/10/20)",
    "إقامة سريعة (20/15/15/7/15)": "Fast Iqamah (20/15/15/7/15)",
    "إقامة متأخرة (30/25/25/12/25)": "Extended Iqamah (30/25/25/12/25)",
    "تعديل جماعي للأذان:": "Bulk Adhan Offset:",
    "-1 دقيقة للكل": "-1 min All",
    "+1 دقيقة للكل": "+1 min All",
    "تصفير الكل": "Reset All",

    // Overlay & Appearance View
    "خصّص شكل الأوفرلاي وموقعه على الشاشة بدون التأثير على لعبك (Click-Through).": "Customize the click-through overlay style and screen position without interrupting gameplay.",
    "معاينة الشريط المصغّر": "Preview Mini Pill",
    "معاينة بطاقة التنبيه": "Preview Alert Card",
    "معاينة تفاعلية لشكل بطاقة التنبيه والشريط المصغّر": "Interactive preview of the notification card & mini pill",
    "⚡ الحق! إقامة العصر": "⚡ Hurry! Asr Iqamah",
    "باقي 5 دقائق وتقام الصلاة — وقف اللعب والحق الجماعة!": "5 minutes left until Iqamah — catch the congregation!",
    "متبقي على الإقامة": "Time until Iqamah",
    "Ctrl+Alt+S للإخفاء": "Ctrl+Alt+S to dismiss",
    "العصر": "Asr",
    "وضع العرض": "Display Mode",
    "ذكي (موصى به)": "Smart Mode (Recommended)",
    "يختفي وقت اللعب العادي ويظهر قبل الأذان وقبل الإقامة.": "Stays hidden during gameplay and appears before Adhan & Iqamah.",
    "شريط مصغّر دائم (Mini Pill)": "Always-On Mini Pill",
    "شريط صغير جداً في الزاوية يظهر العدّاد دائماً.": "Compact corner badge showing the live countdown at all times.",
    "تنبيهات مؤقتة فقط": "Temporary Toasts Only",
    "يظهر لثوانٍ معدودة عند كل تنبيه ثم يختفي.": "Briefly pops up for a few seconds on each milestone then fades away.",
    "شكل بطاقة التنبيه (الوضع الذكي / المؤقت)": "Alert Card Shape (Smart / Toast Mode)",
    "✨ الجزيرة التفاعلية (Dynamic Island)": "✨ Dynamic Island (Animated)",
    "كلاسيكي": "Classic",
    "ساعة دائرية": "Ring Dial",
    "تكتيكي قيمنق": "Cyber HUD",
    "شريط مدمج (Slim Banner)": "Slim Banner",
    "شكل الشريط المصغّر الدائم (Mini Pill)": "Mini Pill Shape",
    "✨ جزيرة مصغّرة (Dynamic Island)": "✨ Mini Dynamic Island",
    "كبسولة": "Capsule",
    "دائرة مصغّرة": "Compact Orb",
    "تكتيكي HUD": "HUD Bar",
    "نص عائم شفاف": "Floating Text",
    "ثيم الأوفرلاي": "Overlay Theme",
    "زجاجي داكن": "Glass Dark",
    "ليلي زمردي": "Emerald Night",
    "ذهبي ملكي": "Royal Gold",
    "أرجواني قيمنق": "Cyber Purple",
    "بسيط شفاف": "Minimal Translucent",
    "موقع الأوفرلاي على الشاشة": "Screen Position",
    "أعلى اليمين": "Top Right",
    "أعلى الوسط": "Top Center",
    "أعلى اليسار": "Top Left",
    "أسفل اليمين": "Bottom Right",
    "أسفل اليسار": "Bottom Left",
    "الشفافية": "Opacity",
    "الحجم": "Scale",
    "صغير": "Small",
    "متوسط": "Medium",
    "كبير": "Large",
    "الهامش الأفقي (px)": "Horizontal Margin (px)",
    "الهامش العمودي (px)": "Vertical Margin (px)",
    "شاشة العرض (Monitor)": "Display Monitor",
    "تلقائي (الشاشة الرئيسية)": "Auto (Primary Display)",
    "نقل تلقائي للشاشة الثانية عند Fullscreen": "Auto-Move to Secondary Monitor in Fullscreen",
    "إذا لعبت بوضع ملء الشاشة الحصري وعندك شاشتين، يظهر الأوفرلاي على الشاشة الثانية.": "Automatically displays the overlay on your second monitor during Exclusive Fullscreen games.",
    "إشعار ويندوز احتياطي في وضع Fullscreen": "Windows Notification Fallback in Fullscreen",
    "يرسل إشعار نظام + صوت التنبيه إذا كانت اللعبة تحجب النوافذ العلوية.": "Sends a native Windows toast + chime if a game blocks topmost windows.",
    "💡 ملاحظة مهمة لألعاب Fullscreen (مثل Overwatch 2 و Valorant)": "💡 Tip for Fullscreen Games (e.g., Overwatch 2 & Valorant)",
    "للحفاظ على أمان حسابك 100% من الحظر (Anti-Cheat)، لا يقوم «أَقِمْ» بحقن أي ملفات داخل ملفات اللعبة. لظهور الأوفرلاي مباشرة فوق اللعبة في Windows 11/10، اختر": "To keep your account 100% Anti-Cheat safe, Aqim never injects into game processes. For direct in-game overlay on Windows 10/11, choose",
    "Borderless Windowed (ملء الشاشة بلا حدود)": "Borderless Windowed",
    "من إعدادات اللعبة (في ألعاب DirectX 12/11 الحديثة على ويندوز 11 يعمل بنفس الأداء والـ FPS وبدون تأخير إدخال بفضل DXGI Flip Model).": "in your game's display settings (modern DX11/DX12 games on Windows 11 run at full FPS and zero input lag via DXGI Flip Model).",

    // Alerts & Audio View
    "تحكّم في أوقات التنبيه قبل الأذان وقبل الإقامة وأسلوب الرسائل.": "Configure pre-Adhan and pre-Iqamah reminders, message tone, and audio chimes.",
    "مواعيد التنبيه": "Reminder Schedule",
    "التنبيه قبل الأذان (دقائق)": "Notify Before Adhan (minutes)",
    "30 د": "30m",
    "20 د": "20m",
    "15 د": "15m",
    "10 د": "10m",
    "5 د": "5m",
    "3 د": "3m",
    "2 د": "2m",
    "1 د": "1m",
    "إظهار تنبيه عند دخول وقت الأذان": "Notify Exactly at Adhan Time",
    "ينبّهك فور دخول الأذان لتستعد وتتوضأ.": "Alerts you right as Adhan begins so you can prepare for prayer.",
    "التنبيه قبل الإقامة (دقائق)": "Notify Before Iqamah (minutes)",
    "تثبيت الأوفرلاي في آخر دقائق الإقامة": "Keep Overlay Sticky in Final Iqamah Minutes",
    "5 دقائق": "5 mins",
    "مدة بقاء التنبيه المؤقت": "Temporary Toast Duration",
    "12 ثانية": "12 sec",
    "تنبيه مبكر لصلاة الجمعة (التبكير وسورة الكهف)": "Early Friday (Jumu'ah) Reminder",
    "إيقاف": "Off",
    "قبل الأذان بـ 15 دقيقة": "15 mins before Adhan",
    "قبل الأذان بـ 30 دقيقة (موصى به)": "30 mins before Adhan (Recommended)",
    "قبل الأذان بـ 45 دقيقة": "45 mins before Adhan",
    "قبل الأذان بساعة": "1 hour before Adhan",
    "أسلوب الرسائل والصوت": "Message Tone & Audio",
    "آيات وأحاديث صحيحة 🕌📖": "Authentic Quran & Hadith 🕌📖",
    "«﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾»": '"Indeed, prayer has been decreed upon the believers at specified times."',
    "قيمنق حماسي + آيات 🎮": "Gamer Friendly + Verses 🎮",
    "«﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾ — القيم يتعوّض، جهّز نفسك وتوضّأ»": '"Matches can wait — time to make Wudu and prepare for prayer."',
    "كلاسيكي هادئ + آيات 🌙": "Calm Classic + Verses 🌙",
    "«تبقّى 5 دقائق • قال ﷺ: أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»": '"5 mins left • The most beloved deed to Allah is prayer on time."',
    "تفعيل نغمات التنبيه الصوتية": "Enable Audio Alert Chimes",
    "نغمة ناعمة وهادئة لا تشتّت تركيزك أثناء اللعب.": "Gentle chime that notifies you without breaking focus.",
    "مستوى صوت التنبيه": "Alert Volume",
    "نوع النغمة الصوتية": "Chime Profile",
    "ناعم هادئ": "Soft Calm",
    "كريستال": "Crystal",
    "رنين عميق": "Deep Resonance",
    "🔊 تجربة النغمة الهادئة": "🔊 Test Soft Chime",
    "🔔 تجربة النغمة العاجلة": "🔔 Test Urgent Chime",
    "حالة الديسكورد التلقائية (Discord Activity)": "Automatic Discord Activity (Rich Presence)",
    "تظهر «رايح أصلي» مع حديث نبوي صحيح وعدّاد الإقامة وقت الصلاة، وتختفي تلقائياً بعدها.": 'Shows "Heading to pray" with an authentic Hadith & Iqamah timer at prayer time, then clears automatically.',
    "🎮 تجربة الظهور في Discord (15 ث)": "🎮 Test Discord Status (15s)",

    // Settings & Updates View
    "إعدادات التطبيق والتحديث عن بعد": "App Settings & Updates",
    "تحكّم بمظهر الواجهة، التشغيل مع ويندوز، ونظام التحديث التلقائي عن بعد.": "Manage app language, interface style, Windows startup, hotkeys, backups, and updates.",
    "نظام التحديث عن بعد": "App Updates",
    "الإصدار المثبّت حالياً:": "Installed Version:",
    "التحقق من التحديثات الآن": "Check for Updates",
    "اضغط «التحقق من التحديثات الآن» لفحص وجود إصدار جديد.": 'Click "Check for Updates" to check for a newer release.',
    "الإصدار الجديد": "New Version",
    "تنزيل وتثبيت التحديث تلقائياً": "Download & Install Automatically",
    "فتح صفحة الإصدار": "Open Release Page",
    "رابط مصدر التحديثات (GitHub Releases API أو ملف version.json)": "Update Source URL (GitHub Releases API or version.json)",
    "حفظ الرابط": "Save URL",
    "التحقق التلقائي من التحديثات عند تشغيل التطبيق": "Auto-Check for Updates on Startup",
    "يفحص بهدوء في الخلفية بدون إزعاج، ويحفظ إعداداتك عند التحديث.": "Quietly checks in the background and preserves your settings on update.",
    "إعدادات التطبيق": "Application Preferences",
    "لغة التطبيق (Language)": "App Language",
    "ستايل وشكل الواجهة الكامل (Layout Style)": "Full UI Layout Style",
    "الكلاسيكي (الحالي)": "Classic",
    "قائمة جانبية + عدّاد رقمي": "Sidebar + Digital Countdown",
    "المحراب الدائري": "Mihrab Circular",
    "شريط علوي + ساعة دائرية": "Top Bar + Ring Dial",
    "لوحة قيمنق (HUD)": "Gaming HUD",
    "أيقونات جانبية + عدّاد تكتيكي": "Icon Rail + Tactical HUD",
    "زجاج أبل (Liquid Glass)": "Liquid Glass",
    "زجاج شفاف عائم + انعكاس ضوئي": "Floating Frosted Glass",
    "ثيم التطبيق (الألوان والشكل)": "Color Theme Skin",
    "زمردي كلاسيكي": "Emerald Classic",
    "وضع الإضاءة (داكن / فاتح)": "Appearance Mode",
    "داكن": "Dark",
    "فاتح": "Light",
    "تلقائي": "System",
    "نظام عرض الوقت": "Time Format",
    "12 ساعة (ص/م)": "12-Hour (AM/PM)",
    "24 ساعة": "24-Hour",
    "البدء مصغّراً في شريط المهام": "Start Minimized to System Tray",
    "يشتغل التطبيق في الخلفية مباشرة بدون فتح النافذة.": "Launches quietly in the background tray without opening the window.",
    "التشغيل التلقائي مع ويندوز": "Launch on Windows Startup",
    "يشتغل «أَقِمْ» تلقائياً كل مرة تفتح جهازك.": "Starts Aqim Overlay automatically when you sign in to Windows.",
    "الاختصارات والتحكم": "Global Hotkeys & Backup",
    "إعادة الافتراضي": "Reset Defaults",
    "اضغط على الزر بجانب أي اختصار ثم اضغط المفتاح الجديد من الكيبورد (مثل": "Click any hotkey button below, then press your new key combo (e.g.,",
    "أو": "or",
    "إظهار / إخفاء الأوفرلاي داخل اللعبة": "Toggle In-Game Overlay",
    "صليت / إخفاء تنبيه الصلاة الحالية": "Prayed / Dismiss Current Alert",
    "تصدير نسخة احتياطية": "Export Backup (JSON)",
    "استيراد إعدادات": "Import Settings",
    "✨ ما الجديد في الإصدار": "✨ What's New",
    "إعادة الجولة التعريفية": "Replay Welcome Tour",
    "رائع، لنبدأ!": "Awesome, Got It!",
    "استعادة الافتراضي": "Factory Reset",

    // Stream Deck View
    "تفعيل إضافة Stream Deck / Mirabox N4": "Stream Deck & Mirabox N4 Plugin",
    "اعرض عدّاد الأذان والإقامة مباشرة على أزرار جهازك (Mirabox N4 أو Elgato Stream Deck) واضغط الزر لتسجيل «صليت».": "Display live Adhan & Iqamah countdowns directly on your Mirabox N4 or Elgato Stream Deck keys.",
    "حالة الإضافة على جهازك": "Plugin Status on Your PC",
    "جاري فحص برامج Stream Dock / Stream Deck...": "Checking Stream Dock / Stream Deck software...",
    "تفعيل وتثبيت الإضافة": "Install & Enable Plugin",
    "إزالة الإضافة": "Remove Plugin",
    "طريقة التفعيل والاستخدام (خطوة بخطوة)": "Setup Guide (Step by Step)",
    "اضغط زر": "Click",
    "«تفعيل وتثبيت الإضافة»": '"Install & Enable Plugin"',
    "أعلاه ليتم نسخ الإضافة تلقائياً إلى برنامج Stream Dock أو Stream Deck.": "above to automatically install the plugin into Stream Dock or Stream Deck.",
    "أغلق برنامج Stream Dock / Stream Deck بالكامل": "Fully quit Stream Dock / Stream Deck",
    "(كليك يمين على أيقونته بجانب الساعة ←": "(right-click its system tray icon →",
    ") ثم": ") then",
    "أعد تشغيله": "relaunch it",
    "من القائمة الجانبية في البرنامج، انزل للأسفل وستجد قسماً جديداً باسم": "In the app's right sidebar, scroll down to find the new category",
    "«أَقِمْ (Aqim Overlay)»": '"Aqim Overlay"',
    "يحتوي على زرّين:": "with two actions:",
    "«عدّاد الصلاة والإقامة»": '"Prayer & Iqamah Countdown"',
    "و": "and",
    "«إظهار / إخفاء الأوفرلاي»": '"Toggle Overlay"',
    "اسحب الزر وأفلته": "Drag and drop the action",
    "على أي مفتاح فارغ في جهازك (مثل Mirabox N4)، وسيظهر لك العدّاد مباشرة — وعند الضغط عليه يسجّل «صليت» ويخفي التنبيه!": "onto any empty key on your deck — press it anytime to mark prayed and dismiss alerts!",
    "مثال حي لشكل زر «أَقِمْ» ومكانه في القائمة الجانبية داخل برنامج Mirabox Stream Dock": "Live example of the Aqim key and category inside Mirabox Stream Dock",

    // OBS Streaming View
    "البث المباشر (OBS & Streamlabs)": "Live Streaming (OBS & Streamlabs)",
    "أضف ودجت مواقيت الصلاة والعدّاد التنازلي مباشرة إلى بثّك في Twitch أو YouTube أو Kick بخلفية شفافة.": "Add transparent live prayer countdown widgets directly to your Twitch, YouTube, or Kick stream.",
    "تجربة ظهور التنبيه في البث": "Test Alert in Stream",
    "اختر شكل الودجت للبث المباشر": "Choose Stream Widget Style",
    "الودجتات الثابتة تظهر فوراً في OBS وتعرض الصلاة القادمة والعدّاد طوال البث، وتتحوّل تلقائياً للون التنبيه وقت الأذان والإقامة.": "Always-visible widgets appear instantly in OBS with a live countdown and automatically highlight at Adhan & Iqamah.",
    "بطاقة دائمة (موصى به)": "Always-Visible Card (Recommended)",
    "تظهر دائماً بالعدّاد والحديث والمدينة، وتتحوّل لتنبيه الأذان والإقامة تلقائياً.": "Always displays countdown, reminder quote & city, shifting color at Adhan/Iqamah.",
    "شريط مصغّر دائم (Pill)": "Always-Visible Mini Pill",
    "كبسولة مدمجة وخفيفة لزاوية البث تعرض اسم الصلاة والعدّاد التنازلي دائماً.": "Sleek compact corner pill showing the next prayer and ticking countdown.",
    "شريط عرضي (Ticker Bar)": "Horizontal Ticker Bar",
    "شريط أفقي أنيق لأعلى أو أسفل شاشة البث مع المدينة والعدّاد المباشر.": "Slim top/bottom stream bar with prayer name, city, and live timer.",
    "تنبيه ذكي فقط وقت الصلاة": "Smart Alert Only (Auto-Hide)",
    "يبقى شفافاً أثناء البث ويظهر فقط عند اقتراب الصلاة (يعرض رسالة تأكيد 6 ثواني عند الإضافة).": "Stays transparent during gameplay and appears only near prayer time (shows a 6s confirmation on load).",
    "معاينة شكل الودجت المختار داخل OBS": "Live preview of selected OBS widget",
    "رابط مصدر المتصفح (Browser Source URL)": "Browser Source URL",
    "الأبعاد المقترحة: 380 × 150": "Recommended Size: 380 × 150",
    "نسخ الرابط": "Copy URL",
    "طريقة الإضافة في OBS Studio / Streamlabs (3 خطوات)": "How to Add in OBS Studio / Streamlabs (3 Steps)",
    "في قائمة": "In OBS",
    "Sources (المصادر)": "Sources",
    "داخل OBS اضغط علامة": "click",
    "واختر": "and choose",
    "Browser (متصفح)": "Browser",
    "ثم سمّه": "then name it",
    "«أَقِمْ»": '"Aqim Overlay"',
    "الصق الرابط أعلاه في خانة": "Paste the URL above into",
    "، واضبط الأبعاد على": "and set dimensions to",
    "العرض": "Width",
    "والارتفاع": "Height",
    "اضغط": "Click",
    "— سيظهر الودجت فوراً في المشهد! ويمكنك الضغط على": "— the widget appears immediately! Click",
    "«تجربة ظهور التنبيه في البث»": '"Test Alert in Stream"',
    "بالأعلى لمعاينة شكل تنبيه الإقامة العاجل مباشرة داخل OBS.": "above to preview an urgent Iqamah alert live in OBS.",

    // Onboarding Modal
    "أهلاً بك في أَقِمْ": "Welcome to Aqim Overlay",
    "رفيقك الذكي لمواقيت الصلاة أثناء اللعب أو العمل — مفتوح المصدر، أنيق، وقابل للتخصيص بالكامل.": "Your smart prayer-time companion for gaming & work — open source, lightweight, and fully customizable.",
    "🎮 بدون مقاطعة للعب + 8 أشكال للأوفرلاي": "🎮 Zero Interruption + 8 Overlay Shapes",
    "شفاف للماوس ولا يخرجك من اللعبة، ببطاقات دائرية وتكتيكية و Dynamic Island.": "Click-through HUD that never steals focus, with Ring Dial, Cyber HUD & Dynamic Island.",
    "🎨 4 ستايلات كاملة + زجاج أبل": "🎨 4 Full UI Layouts + Liquid Glass",
    "الكلاسيكي، المحراب الدائري، لوحة قيمنق، و Liquid Glass.": "Classic, Circular Mihrab, Gaming HUD, and Apple-inspired Liquid Glass.",
    "🌍 السعودية، أمريكا والعالم + DST": "🌍 Worldwide Cities + Automatic DST",
    "69+ مدينة، بحث عالمي، وتحديد تلقائي عبر الشبكة.": "69+ preset cities, global search, and automatic timezone/DST handling.",
    "🕌 مخصّص لمسجدك + آيات وأحاديث": "🕌 Tailored to Your Mosque",
    "عدّل دقائق الأذان والإقامة مع آيات وأحاديث صحيحة.": "Customize Adhan & Iqamah per prayer with authentic Quranic & Hadith reminders.",
    "🎛️ دعم Stream Deck / Mirabox N4": "🎛️ Stream Deck & OBS Ready",
    "اعرض العدّاد مباشرة على أزرار جهازك بضغطة زر.": "Show live countdowns on Stream Deck keys and transparent OBS stream widgets.",
    "⌨️ اختصارات مخصصة + تحديث عن بعد": "⌨️ Custom Hotkeys & Offline Ready",
    "اختر أي زر يناسبك، مع تحديث تلقائي يحفظ إعداداتك.": "Set any global hotkey you prefer, with full offline astronomical support.",
    "اختر مدينتك": "Choose Your City",
    "حدد مدينتك الآن لنضبط لك مواقيت الصلاة بدقة. يمكنك تغييرها في أي وقت.": "Select your city to calculate accurate prayer times. You can change it anytime.",
    "ابحث عن مدينتك... (مثل: الأحساء، الرياض، جدة، الدمام)": "Search your city... (e.g., Riyadh, New York, London, Dubai)",
    "تحديد تلقائي": "Auto-Detect",
    "أوقات الإقامة في مسجدك": "Local Mosque Iqamah Times",
    "اختر النمط الأقرب لمسجدك الآن، ويمكنك تعديل كل صلاة والأذان بالتفصيل من تبويب «أوقات المسجد».": "Choose the preset closest to your mosque. You can fine-tune each prayer later.",
    "مساجد السعودية الافتراضي": "Standard Preset",
    "الفجر 25 د • الظهر 20 د • العصر 20 د • المغرب 10 د • العشاء 20 د": "Fajr 25m • Dhuhr 20m • Asr 20m • Maghrib 10m • Isha 20m",
    "مسجد إقامة سريعة": "Fast Iqamah Preset",
    "الفجر 20 د • الظهر 15 د • العصر 15 د • المغرب 7 د • العشاء 15 د": "Fajr 20m • Dhuhr 15m • Asr 15m • Maghrib 7m • Isha 15m",
    "مسجد إقامة متأخرة": "Extended Iqamah Preset",
    "الفجر 30 د • الظهر 25 د • العصر 25 د • المغرب 12 د • العشاء 25 د": "Fajr 30m • Dhuhr 25m • Asr 25m • Maghrib 12m • Isha 25m",
    "اختر ستايلك وجاهز للانطلاق!": "Pick Your Style & Ready to Go!",
    "جرّب ستايل الواجهة اللي يناسب ذوقك، ويمكنك تخصيص الأزرار وباقي الأشكال بأي وقت من الإعدادات:": "Try the interface layout you love — customize hotkeys and overlay shapes anytime:",
    "الكلاسيكي": "Classic",
    "الوضع الذكي (موصى به)": "Smart Mode (Recommended)",
    "يظهر قبل الأذان والإقامة ويختفي باقي الوقت.": "Appears before Adhan & Iqamah and hides otherwise.",
    "شريط مصغّر دائم (4 أشكال)": "Always-On Mini Pill (4 Styles)",
    "عدّاد صغير في الزاوية طوال الوقت.": "Compact corner countdown visible at all times.",
    "إظهار / إخفاء الأوفرلاي (قابل للتغيير)": "Toggle Overlay (Customizable)",
    "صليت / إخفاء التنبيه (قابل للتغيير)": "Prayed / Dismiss Alert (Customizable)",
    "جرّب ظهور الأوفرلاي الآن": "Test Overlay Now",
    "السابق": "Back",
    "تخطي": "Skip",
    "التالي": "Next",

    // Reset Dialog
    "استعادة الإعدادات الافتراضية؟": "Restore Default Settings?",
    "سيتم إرجاع جميع إعدادات الأوفرلاي والتنبيهات وتعديلات المسجد إلى القيم الافتراضية.": "All overlay, alert, and mosque adjustments will be reset to their default values.",
    "إلغاء": "Cancel",
    "نعم، استعادة الافتراضي": "Yes, Reset Defaults",
  };

  const COUNTRY_AR_TO_EN = {
    "السعودية": "Saudi Arabia",
    "الإمارات": "UAE",
    "الكويت": "Kuwait",
    "قطر": "Qatar",
    "البحرين": "Bahrain",
    "عُمان": "Oman",
    "مصر": "Egypt",
    "الأردن": "Jordan",
    "العراق": "Iraq",
    "لبنان": "Lebanon",
    "المغرب": "Morocco",
    "تونس": "Tunisia",
    "أمريكا": "USA",
    "كندا": "Canada",
    "بريطانيا": "UK",
    "فرنسا": "France",
    "ألمانيا": "Germany",
    "تركيا": "Turkey",
    "ماليزيا": "Malaysia",
    "أستراليا": "Australia",
  };

  const origText = new WeakMap();
  const origAttrs = new WeakMap();
  let currentLang = "ar";

  function norm(s) {
    return String(s || "").replace(/\s+/g, " ").trim();
  }

  function applyDomLanguage(lang) {
    currentLang = lang === "en" ? "en" : "ar";
    document.documentElement.lang = currentLang;
    document.documentElement.dir = currentLang === "en" ? "ltr" : "rtl";
    document.title = currentLang === "en"
      ? "Aqim Overlay — Prayer Times for Gamers"
      : "أَقِمْ — تذكير الصلاة للاعبين";

    // Walk all text nodes cleanly
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const parent = node.parentElement;
      if (!parent || parent.tagName === "SCRIPT" || parent.tagName === "STYLE") continue;
      if (!origText.has(node)) {
        const raw = node.nodeValue || "";
        const key = norm(raw);
        if (key && Object.prototype.hasOwnProperty.call(AR_TO_EN, key)) {
          origText.set(node, { raw, key });
        }
      }
      const saved = origText.get(node);
      if (saved) {
        if (currentLang === "en") {
          const lead = /^\s/.test(saved.raw) ? " " : "";
          const trail = /\s$/.test(saved.raw) ? " " : "";
          node.nodeValue = lead + AR_TO_EN[saved.key] + trail;
        } else {
          node.nodeValue = saved.raw;
        }
      }
    }

    // Translate placeholder / title / aria-label attributes
    const ATTR_LIST = ["placeholder", "title", "aria-label"];
    document.querySelectorAll("[placeholder],[title],[aria-label]").forEach((el) => {
      if (!origAttrs.has(el)) {
        const map = {};
        for (const a of ATTR_LIST) {
          const val = el.getAttribute(a);
          if (val && Object.prototype.hasOwnProperty.call(AR_TO_EN, norm(val))) {
            map[a] = val;
          }
        }
        if (Object.keys(map).length) origAttrs.set(el, map);
      }
      const saved = origAttrs.get(el);
      if (!saved) return;
      for (const [a, arVal] of Object.entries(saved)) {
        el.setAttribute(a, currentLang === "en" ? AR_TO_EN[norm(arVal)] : arVal);
      }
    });
  }

  function tr(ar, en) {
    return currentLang === "en" ? en : ar;
  }

  function translateCountry(countryAr) {
    if (currentLang !== "en") return countryAr;
    return COUNTRY_AR_TO_EN[countryAr] || countryAr;
  }

  window.AqimI18n = {
    get lang() { return currentLang; },
    isEn() { return currentLang === "en"; },
    setLanguage: applyDomLanguage,
    tr,
    translateCountry,
  };
})();
