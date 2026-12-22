/* Aqim Overlay — Web UI Controller (QWebChannel Bridge) */

(() => {
  "use strict";

  const GULF_COUNTRIES = new Set(["الإمارات", "الكويت", "قطر", "البحرين", "عُمان"]);
  const NA_COUNTRIES = new Set(["أمريكا", "كندا"]);
  const ARAB_COUNTRIES = new Set(["مصر", "الأردن", "العراق", "لبنان", "المغرب", "تونس"]);
  const IQAMAH_PRESETS = {
    saudi: { Fajr: 25, Dhuhr: 20, Asr: 20, Maghrib: 10, Isha: 20 },
    fast: { Fajr: 20, Dhuhr: 15, Asr: 15, Maghrib: 7, Isha: 15 },
    slow: { Fajr: 30, Dhuhr: 25, Asr: 25, Maghrib: 12, Isha: 25 },
  };

  let bridge = null;
  let state = {
    app_version: "2.0.0",
    config: null,
    cities: [],
    calc_methods: [],
    prayer_keys: ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"],
    prayer_names_ar: {
      Fajr: "الفجر",
      Dhuhr: "الظهر",
      Asr: "العصر",
      Maghrib: "المغرب",
      Isha: "العشاء",
    },
    prayer_names_en: {
      Fajr: "Fajr",
      Dhuhr: "Dhuhr",
      Asr: "Asr",
      Maghrib: "Maghrib",
      Isha: "Isha",
    },
    obsStyle: "card",
    snapshot: null,
    regionFilter: "all",
    cityQuery: "",
    obStep: 0,
    obCityKey: "al_ahsa",
    obIqamahPreset: "saudi",
    obDisplayMode: "smart",
    obLayout: "classic",
    latestUpdate: null,
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));
  const I18N = () => window.AqimI18n || { isEn: () => false, tr: (a) => a, setLanguage: () => {}, translateCountry: (c) => c };
  const tr = (ar, en) => I18N().tr(ar, en);
  const isEn = () => I18N().isEn();

  // ---------- Progressive Enhancement Fallbacks ----------
  function initPlatformFallbacks() {
    // Switch fallback for Chromium/WebEngine where HTML switch attribute is not native
    if (!("switch" in HTMLInputElement.prototype)) {
      for (const el of $$('input[type="checkbox"][switch]')) {
        el.classList.add("fallback-switch");
        el.setAttribute("role", "switch");
      }
    }

    // Light-dismiss fallback for <dialog closedby="any">
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const outside = (e, dialog) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      for (const dialog of $$('dialog[closedby="any"]')) {
        let pressedOutside = false;
        dialog.addEventListener("pointerdown", (e) => {
          pressedOutside = outside(e, dialog);
        });
        dialog.addEventListener("pointerup", (e) => {
          if (pressedOutside && outside(e, dialog)) dialog.close();
        });
      }
    }
  }

  // ---------- Toast Helper ----------
  function showToast(message, isError = false) {
    const stack = $("#toast-stack");
    if (!stack) return;
    const el = document.createElement("div");
    el.className = "toast" + (isError ? " error" : "");
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.25s ease";
      setTimeout(() => el.remove(), 260);
    }, 2600);
  }

  // ---------- Navigation ----------
  function switchView(viewId) {
    for (const btn of $$(".nav-item")) {
      const active = btn.dataset.view === viewId;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    }
    for (const sec of $$(".view")) {
      sec.classList.toggle("active", sec.id === `view-${viewId}`);
    }
    if (viewId === "streamdeck") {
      refreshStreamDeckStatus();
    }
  }

  function refreshStreamDeckStatus() {
    if (!bridge || typeof bridge.getStreamDeckStatus !== "function") return;
    bridge.getStreamDeckStatus((jsonStr) => {
      try {
        const res = JSON.parse(jsonStr);
        const statusEl = $("#sd-status-text");
        const installBtn = $("#btn-install-sd");
        const uninstallBtn = $("#btn-uninstall-sd");
        if (res.is_installed) {
          statusEl.textContent = tr(
            `✓ الإضافة مفعّلة ومثبّتة على: ${(res.installed || []).join(" و ")}`,
            `✓ Plugin active and installed for: ${(res.installed || []).join(", ")}`
          );
          installBtn.textContent = tr("إعادة تثبيت / تحديث الإضافة", "Reinstall / Update Plugin");
          uninstallBtn.classList.remove("hidden");
        } else if (res.detected && res.detected.length) {
          statusEl.textContent = tr(
            `تم اكتشاف (${res.detected.join(" و ")}) — الإضافة غير مفعّلة بعد.`,
            `Detected (${res.detected.join(", ")}) — plugin not yet enabled.`
          );
          installBtn.textContent = tr("تفعيل وتثبيت الإضافة", "Install & Enable Plugin");
          uninstallBtn.classList.add("hidden");
        } else {
          statusEl.textContent = tr(
            "لم يتم العثور على برنامج Mirabox Stream Dock أو Elgato Stream Deck على الجهاز.",
            "Mirabox Stream Dock or Elgato Stream Deck software was not detected on this PC."
          );
          installBtn.textContent = tr("تفعيل وتثبيت الإضافة", "Install & Enable Plugin");
          uninstallBtn.classList.add("hidden");
        }
      } catch (_) {}
    });
  }

  // ---------- Config Persistence ----------
  function persistConfig(partial, toastMsg = "") {
    if (!state.config || !bridge) return;
    state.config = { ...state.config, ...partial };
    applyUiTheme(state.config.ui_theme, state.config.ui_skin, state.config.ui_layout, state.config.ui_language || "ar");
    bridge.saveConfig(JSON.stringify(state.config), (respStr) => {
      try {
        const resp = JSON.parse(respStr);
        if (resp.ok && resp.config) {
          state.config = resp.config;
          renderConfigBoundControls();
          if (toastMsg) showToast(toastMsg);
        }
      } catch (_) {}
    });
  }

  function applyUiTheme(theme, skin, layout, lang) {
    const val = ["dark", "light", "system"].includes(theme) ? theme : "dark";
    document.documentElement.setAttribute("data-ui-theme", val);
    const sk = ["emerald", "royal_gold", "cyber_purple"].includes(skin) ? skin : "emerald";
    document.documentElement.setAttribute("data-skin", sk);
    const ly = ["classic", "mihrab", "hud_command", "liquid_glass"].includes(layout) ? layout : "classic";
    document.documentElement.setAttribute("data-layout", ly);
    if (lang) {
      I18N().setLanguage(lang);
      const qBtn = $("#btn-quick-lang");
      if (qBtn) qBtn.textContent = lang === "en" ? "عربي" : "EN";
    }
  }

  // ---------- Rendering: Snapshot & Dashboard ----------
  function renderSnapshot(snap) {
    if (!snap) return;
    state.snapshot = snap;

    $("#topbar-city-name").textContent = snap.city_name || tr("الرياض", "Riyadh");
    $("#topbar-hijri").textContent = snap.hijri_date || "";
    $("#topbar-gregorian").textContent = snap.gregorian_date || "";
    $("#topbar-source").textContent = snap.source_label || tr("حساب فلكي محلي", "Offline Calculation");

    if (!snap.ready) return;

    const hero = $("#hero-card");
    hero.setAttribute("data-urgency", snap.urgency || "calm");
    $("#hero-badge").textContent = snap.badge_text || tr("🕌 الصلاة القادمة", "🕌 Next Prayer");
    $("#hero-prayer").textContent = snap.focus_prayer_ar || "--";
    $("#hero-message").textContent = snap.is_dismissed
      ? tr("تم إخفاء تنبيه هذه الصلاة — تقبّل الله منّا ومنك.", "Alert dismissed for this prayer — may Allah accept it.")
      : snap.message_text || "";
    $("#hero-sublabel").textContent = snap.target_label || "";
    $("#hero-countdown").textContent = snap.countdown_text || "--:--";
    $("#sunrise-time").textContent = snap.sunrise_12 || "--:--";

    const progWrap = $("#hero-progress-wrap");
    const ringEl = $("#hero-ring-progress");
    const RING_C = 2 * Math.PI * 72; // 452.39
    if (snap.progress_ratio && snap.progress_ratio > 0) {
      progWrap.classList.remove("hidden");
      const remaining = Math.max(4, Math.round((1 - snap.progress_ratio) * 100));
      $("#hero-progress-fill").style.width = `${remaining}%`;
      if (ringEl) {
        const remFrac = Math.max(0.03, 1 - snap.progress_ratio);
        ringEl.style.strokeDashoffset = String((RING_C * (1 - remFrac)).toFixed(2));
      }
    } else {
      progWrap.classList.add("hidden");
      if (ringEl) {
        // Show smooth clock-dial arc based on remaining seconds within a 3-hour window
        const secs = Math.max(0, Number(snap.seconds_remaining || 0));
        const frac = Math.max(0.08, Math.min(1.0, 1 - Math.min(secs, 10800) / 10800));
        ringEl.style.strokeDashoffset = String((RING_C * (1 - frac)).toFixed(2));
      }
    }

    // Prayer grid cards
    const grid = $("#prayer-grid");
    grid.innerHTML = "";
    for (const entry of snap.entries || []) {
      const card = document.createElement("div");
      card.className = "prayer-card";
      if (entry.is_prayed) card.classList.add("prayed");
      if (entry.is_active) card.classList.add("active");
      else if (entry.is_passed) card.classList.add("passed");

      const statusText = entry.is_prayed
        ? tr("✓ صليتها", "✓ Prayed")
        : entry.is_active
        ? tr("القادمة", "Next")
        : entry.is_passed
        ? tr("مضت", "Passed")
        : tr("لاحقاً", "Later");
      const minUnit = tr("د", "m");
      const adjBadge =
        entry.adjustment !== 0
          ? `<span class="pc-adj" title="${tr("تعديل الأذان", "Adhan Offset")}">${entry.adjustment > 0 ? "+" : "−"}${Math.abs(entry.adjustment)}${minUnit}</span>`
          : "";
      const [adNum, adAm] = splitTime12(entry.adhan_12);
      const [iqNum, iqAm] = splitTime12(entry.iqamah_12);

      card.innerHTML = `
        <div class="pc-top">
          <span class="pc-icon">${PRAYER_ICONS[entry.key] || ""}</span>
          <span class="prayer-tag">${statusText}</span>
        </div>
        <div class="prayer-name">${entry.name_ar}</div>
        <div class="pc-time">
          <span class="pc-num">${adNum}</span><span class="pc-ampm">${adAm}</span>${adjBadge}
        </div>
        <div class="pc-iqamah">
          <span class="pc-iq-label">${tr("الإقامة", "Iqamah")}</span>
          <span class="pc-iq-time">${iqNum}<small>${iqAm}</small></span>
          <span class="pc-iq-off">+${entry.iqamah_offset}${minUnit}</span>
        </div>
      `;
      grid.appendChild(card);
    }

    renderHeroChips(snap);
    renderTimeline(snap);
    renderMosqueRows();
  }

  const PRAYER_ICONS = {
    Fajr: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 19h18"/><path d="M7 19a5 5 0 0 1 10 0"/><path d="M12 4v5"/><path d="M9.8 6.2 12 4l2.2 2.2"/><path d="M4.6 12.4l1.4 1.4M19.4 12.4 18 13.8"/></svg>',
    Dhuhr: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></svg>',
    Asr: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="9" r="3"/><path d="M9 3.2v1M3.2 9h1M4.9 4.9l.7.7M13.1 4.9l-.7.7"/><path d="M8 20a3.6 3.6 0 0 1 .5-7.2A5 5 0 0 1 18.2 13.4 3.3 3.3 0 0 1 17.7 20z"/></svg>',
    Maghrib: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 19h18"/><path d="M7 19a5 5 0 0 1 10 0"/><path d="M12 4v5"/><path d="M9.8 6.8 12 9l2.2-2.2"/><path d="M4.6 12.4l1.4 1.4M19.4 12.4 18 13.8"/></svg>',
    Isha: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.6A8 8 0 1 1 9.4 4a6.4 6.4 0 0 0 10.6 10.6z"/><path d="M17.5 3.5v3M16 5h3"/></svg>',
  };

  function splitTime12(t) {
    const s = String(t || "--:--").trim();
    const m = s.match(/^(\d{1,2}:\d{2})\s*(.*)$/);
    return m ? [m[1], m[2] || ""] : [s, ""];
  }

  function timeToMinutes(hhmm) {
    const m = String(hhmm || "").match(/^(\d{1,2}):(\d{2})/);
    return m ? Number(m[1]) * 60 + Number(m[2]) : null;
  }

  function renderHeroChips(snap) {
    const box = $("#hero-chips");
    if (!box) return;
    const entry = (snap.entries || []).find((e) => e.key === snap.focus_prayer);
    const chips = [];
    if (entry) {
      chips.push(`<span class="hero-chip"><b>${tr("الأذان", "Adhan")}</b>${entry.adhan_12}</span>`);
      chips.push(`<span class="hero-chip"><b>${tr("الإقامة", "Iqamah")}</b>${entry.iqamah_12}</span>`);
    }
    if (snap.sunrise_12 && snap.sunrise_12 !== "--:--") {
      chips.push(`<span class="hero-chip"><b>${tr("الشروق", "Sunrise")}</b>${snap.sunrise_12}</span>`);
    }
    box.innerHTML = chips.join("");
  }

  function renderTimeline(snap) {
    const track = $("#tl-track");
    const marks = $("#tl-marks");
    if (!track || !marks) return;
    const entries = snap.entries || [];
    if (!entries.length) return;

    const pts = entries.map((e) => ({
      key: e.key, name: e.name_ar, label: e.adhan_12, min: timeToMinutes(e.adhan_24), active: !!e.is_active, passed: !!e.is_passed,
    }));
    const sunriseMin = timeToMinutes(snap.sunrise_24);
    if (sunriseMin != null) {
      pts.push({ key: "Sunrise", name: tr("الشروق", "Sunrise"), label: snap.sunrise_12, min: sunriseMin, minor: true });
    }
    pts.sort((a, b) => a.min - b.min);

    const start = pts[0].min - 20;
    const lastIq = timeToMinutes(entries[entries.length - 1].iqamah_24) || pts[pts.length - 1].min;
    const end = lastIq + 25;
    const span = Math.max(60, end - start);
    const pct = (m) => Math.max(0, Math.min(100, ((m - start) / span) * 100));

    const nowMin = timeToMinutes(snap.now_24);
    const nowPct = nowMin == null ? 0 : pct(nowMin);
    $("#tl-fill").style.width = `${nowPct}%`;
    $("#tl-now").style.insetInlineStart = `${nowPct}%`;
    $("#tl-now-label").textContent = `${tr("الآن", "Now")} ${snap.now_12 || snap.now_24 || ""}`;

    marks.innerHTML = pts
      .map((p) => {
        const cls = ["tl-mark"];
        if (p.minor) cls.push("minor");
        if (p.active) cls.push("active");
        if (p.passed) cls.push("passed");
        return `<div class="${cls.join(" ")}" style="inset-inline-start:${pct(p.min).toFixed(2)}%">
          <span class="tl-dot"></span>
          <span class="tl-name">${p.name}</span>
          <span class="tl-time">${p.label}</span>
        </div>`;
      })
      .join("");
  }

  // ---------- Rendering: City Picker ----------
  function filterCities(query, region) {
    const q = (query || "").trim().toLowerCase();
    return state.cities.filter((c) => {
      if (region === "السعودية" && c.country_ar !== "السعودية") return false;
      if (region === "gulf" && !GULF_COUNTRIES.has(c.country_ar)) return false;
      if (region === "na" && !NA_COUNTRIES.has(c.country_ar)) return false;
      if (region === "arab" && !ARAB_COUNTRIES.has(c.country_ar)) return false;
      if (region === "world" && (c.country_ar === "السعودية" || GULF_COUNTRIES.has(c.country_ar) || NA_COUNTRIES.has(c.country_ar) || ARAB_COUNTRIES.has(c.country_ar))) return false;
      if (!q) return true;
      const hay = `${c.name_ar} ${c.city_en} ${c.country_ar} ${c.aliases || ""} ${c.tz_name || ""}`.toLowerCase();
      return hay.includes(q);
    });
  }

  function renderCityGrid() {
    const grid = $("#city-grid");
    if (!grid || !state.config) return;
    const list = filterCities(state.cityQuery, state.regionFilter);
    grid.innerHTML = "";
    if (!list.length) {
      grid.innerHTML = `<div class="muted small">${tr("لا توجد نتائج في القائمة المحلية — اضغط «🌍 بحث عالمي» للبحث عن أي مدينة أو ولاية في أمريكا والعالم.", 'No matches in preset list — click "🌍 Global Search" to find any city worldwide.')}</div>`;
      return;
    }
    for (const c of list) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "city-card" + (!state.config.use_custom_coords && state.config.city_key === c.key ? " selected" : "");
      const primary = isEn() ? c.city_en : c.name_ar;
      const sub = isEn() ? `${I18N().translateCountry(c.country_ar)} • ${c.name_ar}` : `${c.country_ar} • ${c.city_en}`;
      btn.innerHTML = `
        <span class="city-card-name">${primary}</span>
        <span class="city-card-sub">${sub}</span>
      `;
      btn.addEventListener("click", () => {
        const patch = { city_key: c.key, use_custom_coords: false };
        let msg = tr(`تم اختيار مدينة ${c.name_ar} وتحديث المواقيت`, `Selected ${c.city_en} & updated prayer times`);
        if (NA_COUNTRIES.has(c.country_ar) && state.config.calc_method === "umm_al_qura") {
          patch.calc_method = "isna";
          msg = tr(`تم اختيار ${c.name_ar} وضبط طريقة الحساب على ISNA (أمريكا الشمالية)`, `Selected ${c.city_en} & set method to ISNA (North America)`);
        } else if (c.country_ar === "السعودية" && state.config.calc_method === "isna") {
          patch.calc_method = "umm_al_qura";
        }
        persistConfig(patch, msg);
      });
      grid.appendChild(btn);
    }
  }

  function renderGlobalCityResults(payload) {
    const box = $("#global-search-box");
    const grid = $("#global-city-grid");
    const title = $("#global-search-title");
    box.classList.remove("hidden");
    grid.innerHTML = "";

    if (!payload.ok) {
      title.textContent = payload.message || "تعذر البحث العالمي";
      return;
    }
    const results = payload.results || [];
    if (!results.length) {
      title.textContent = "لم يتم العثور على مدن مطابقة — جرّب كتابة الاسم بالإنجليزية (مثل: Orlando أو Dallas).";
      return;
    }
    title.textContent = `نتائج البحث العالمي (${results.length}) — يتم ضبط المنطقة الزمنية والتوقيت الصيفي تلقائياً:`;
    for (const item of results) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "city-card";
      btn.innerHTML = `
        <span class="city-card-name">${item.label}</span>
        <span class="city-card-sub">${item.country} • ${item.tz_name || "UTC" + item.tz_offset}</span>
      `;
      btn.addEventListener("click", () => {
        const patch = {
          use_custom_coords: true,
          custom_city_name: item.label,
          custom_lat: item.lat,
          custom_lon: item.lon,
          custom_tz_offset: item.tz_offset,
          custom_tz_name: item.tz_name || "",
        };
        let msg = `تم اختيار ${item.label} (${item.tz_name || "UTC" + item.tz_offset})`;
        if ((item.country_code === "US" || item.country_code === "CA") && state.config.calc_method === "umm_al_qura") {
          patch.calc_method = "isna";
          msg = `تم اختيار ${item.label} وضبط طريقة الحساب على ISNA`;
        }
        persistConfig(patch, msg);
        box.classList.add("hidden");
      });
      grid.appendChild(btn);
    }
  }

  // ---------- Rendering: Mosque Adjustments ----------
  function renderMosqueRows() {
    const container = $("#mosque-list");
    if (!container || !state.config) return;

    const entriesMap = {};
    for (const e of (state.snapshot && state.snapshot.entries) || []) {
      entriesMap[e.key] = e;
    }

    container.innerHTML = "";
    for (const key of state.prayer_keys) {
      const nameDisplay = isEn() ? (state.prayer_names_en[key] || key) : (state.prayer_names_ar[key] || key);
      const adj = Number(state.config.time_adjustments[key] || 0);
      const iqamah = Number(state.config.iqamah_offsets[key] || 20);
      const entry = entriesMap[key];
      const adhanLabel = entry ? entry.adhan_12 : "--:--";
      const iqamahLabel = entry ? entry.iqamah_12 : "--:--";
      const mUnit = tr(" د", " min");

      const row = document.createElement("div");
      row.className = "mosque-row" + (adj !== 0 ? " has-adj" : "");
      row.innerHTML = `
        <div class="mosque-prayer-info">
          <strong>${nameDisplay}</strong>
          <span>${adj === 0 ? tr("بدون تعديل أذان", "No Adhan offset") : tr(`تعديل الأذان: ${adj > 0 ? "+" : ""}${adj} د`, `Adhan offset: ${adj > 0 ? "+" : ""}${adj} min`)}</span>
        </div>

        <div class="mosque-control">
          <div class="mosque-control-meta">
            <span class="mosque-control-label">${tr("تعديل وقت الأذان (دقائق)", "Adhan Offset (minutes)")}</span>
            <span class="mosque-control-time">${adhanLabel}</span>
          </div>
          <div class="stepper">
            <button type="button" data-action="adj-minus" data-key="${key}" aria-label="${tr("إنقاص دقيقة للأذان", "Decrease Adhan offset")}">−</button>
            <span class="stepper-val">${adj > 0 ? "+" : ""}${adj}${mUnit}</span>
            <button type="button" data-action="adj-plus" data-key="${key}" aria-label="${tr("زيادة دقيقة للأذان", "Increase Adhan offset")}">+</button>
          </div>
        </div>

        <div class="mosque-control">
          <div class="mosque-control-meta">
            <span class="mosque-control-label">${tr("مدة الإقامة بعد الأذان", "Iqamah After Adhan")}</span>
            <span class="mosque-control-time">${iqamahLabel}</span>
          </div>
          <div class="stepper">
            <button type="button" data-action="iq-minus" data-key="${key}" aria-label="${tr("إنقاص دقيقة للإقامة", "Decrease Iqamah offset")}">−</button>
            <span class="stepper-val">${iqamah}${mUnit}</span>
            <button type="button" data-action="iq-plus" data-key="${key}" aria-label="${tr("زيادة دقيقة للإقامة", "Increase Iqamah offset")}">+</button>
          </div>
        </div>
      `;
      container.appendChild(row);
    }

    container.querySelectorAll("button[data-action]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.key;
        const act = btn.dataset.action;
        const adjs = { ...state.config.time_adjustments };
        const iqs = { ...state.config.iqamah_offsets };
        if (act === "adj-plus") adjs[key] = Math.min(60, Number(adjs[key] || 0) + 1);
        if (act === "adj-minus") adjs[key] = Math.max(-60, Number(adjs[key] || 0) - 1);
        if (act === "iq-plus") iqs[key] = Math.min(60, Number(iqs[key] || 20) + 1);
        if (act === "iq-minus") iqs[key] = Math.max(1, Number(iqs[key] || 20) - 1);
        persistConfig({ time_adjustments: adjs, iqamah_offsets: iqs });
      });
    });
  }

  // ---------- Rendering: Config-Bound Controls ----------
  function renderConfigBoundControls() {
    const cfg = state.config;
    if (!cfg) return;

    applyUiTheme(cfg.ui_theme, cfg.ui_skin, cfg.ui_layout, cfg.ui_language || "ar");

    // Refresh localized calc method dropdown labels
    const methodSel = $("#select-calc-method");
    if (methodSel && state.calc_methods.length) {
      methodSel.innerHTML = "";
      for (const m of state.calc_methods) {
        const opt = document.createElement("option");
        opt.value = m.key;
        opt.textContent = isEn() ? (m.name_en || m.name_ar) : m.name_ar;
        methodSel.appendChild(opt);
      }
    }

    // Sidebar version & Store badge
    $("#sidebar-version").textContent = state.is_store_package
      ? tr(`الإصدار ${state.app_version} • Store`, `v${state.app_version} • Store`)
      : tr(`الإصدار ${state.app_version}`, `Version ${state.app_version}`);
    if (state.is_store_package) {
      const msgEl = $("#update-status-message");
      if (msgEl) {
        msgEl.textContent = tr(
          "✓ هذه النسخة الرسمية من Microsoft Store — تصلك التحديثات تلقائياً عبر متجر مايكروسوفت بدون الحاجة لتحديث يدوي.",
          "✓ Official Microsoft Store edition — updates are delivered automatically through Microsoft Store."
        );
      }
      const chkBtn = $("#btn-check-updates");
      if (chkBtn) chkBtn.textContent = tr("فتح صفحة التطبيق في Microsoft Store", "Open App Page in Microsoft Store");
    }

    // Sidebar overlay status
    $("#quick-overlay-toggle").checked = !!cfg.overlay_enabled;
    $("#overlay-status-dot").classList.toggle("off", !cfg.overlay_enabled);
    $("#overlay-status-text").textContent = cfg.overlay_enabled
      ? tr("الأوفرلاي مفعّل", "Overlay Active")
      : tr("الأوفرلاي متوقف", "Overlay Paused");

    // Location tab
    renderCityGrid();
    $("#chk-custom-coords").checked = !!cfg.use_custom_coords;
    $("#input-custom-name").value = cfg.custom_city_name || "";
    $("#input-custom-lat").value = cfg.custom_lat;
    $("#input-custom-lon").value = cfg.custom_lon;
    $("#input-custom-tz").value = cfg.custom_tz_offset;
    $("#custom-coords-fields").style.opacity = cfg.use_custom_coords ? "1" : "0.55";
    $("#select-calc-method").value = cfg.calc_method;
    $("#select-asr-madhab").value = cfg.asr_madhab || "shafi";
    $("#select-hijri-adj").value = String(cfg.hijri_adjustment ?? 0);
    $("#chk-use-online").checked = !!cfg.use_online_api;

    // Mosque tab
    renderMosqueRows();

    // Overlay tab
    $$("#display-mode-cards .option-card").forEach((el) =>
      el.classList.toggle("selected", el.dataset.mode === cfg.display_mode)
    );
    $$("#overlay-theme-swatches .swatch").forEach((el) =>
      el.classList.toggle("selected", el.dataset.theme === cfg.theme)
    );
    $$("#card-style-picker .chip").forEach((el) =>
      el.classList.toggle("active", el.dataset.cardStyle === (cfg.card_style || "classic"))
    );
    $$("#pill-style-picker .chip").forEach((el) =>
      el.classList.toggle("active", el.dataset.pillStyle === (cfg.pill_style || "capsule"))
    );
    $$("#monitor-picker .pos-dot").forEach((el) =>
      el.classList.toggle("selected", el.dataset.pos === cfg.position)
    );
    $$("#scale-segmented button").forEach((el) =>
      el.classList.toggle("selected", el.dataset.scale === cfg.scale)
    );

    const opacityPct = Math.round((cfg.opacity || 0.92) * 100);
    $("#range-opacity").value = opacityPct;
    $("#val-opacity").textContent = `${opacityPct}%`;
    $("#input-margin-x").value = cfg.margin_x;
    $("#input-margin-y").value = cfg.margin_y;
    $("#select-monitor").value = String(cfg.monitor_index ?? -1);
    $("#chk-fallback-monitor").checked = cfg.fallback_to_secondary_monitor !== false;
    $("#chk-win-notify-fs").checked = cfg.windows_notification_on_fullscreen !== false;

    // Live mock overlay
    const mock = $("#mock-overlay");
    mock.setAttribute("data-theme", cfg.theme || "glass_dark");
    mock.setAttribute("data-card-style", cfg.card_style || "classic");
    mock.style.opacity = String(cfg.opacity || 0.92);
    const mockPill = $("#mock-pill");
    if (mockPill) {
      mockPill.setAttribute("data-theme", cfg.theme || "glass_dark");
      mockPill.setAttribute("data-pill-style", cfg.pill_style || "capsule");
      mockPill.style.opacity = String(cfg.opacity || 0.92);
    }
    const scaleMap = { small: "0.9", medium: "1", large: "1.08" };
    mock.style.transform = `scale(${scaleMap[cfg.scale] || "1"})`;
    const hadithSrcEl = $("#mock-hadith-source");
    if (cfg.card_style === "dynamic_island") {
      $("#mock-badge").textContent = tr("🕌 حان وقت صلاة العصر", "🕌 Time for Asr Prayer");
      $("#mock-msg").textContent = tr(
        "قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»",
        'Prophet ﷺ: "Prayer in congregation is twenty-seven degrees superior to praying alone."'
      );
      if (hadithSrcEl) hadithSrcEl.textContent = tr("✦ متفق عليه", "✦ Bukhari & Muslim");
    } else if (cfg.message_tone === "faith") {
      $("#mock-badge").textContent = tr("🕌 حان أذان العصر", "🕌 Time for Asr Adhan");
      $("#mock-msg").textContent = tr(
        "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾",
        '"Indeed, prayer has been decreed upon the believers at specified times."'
      );
    } else if (cfg.message_tone === "classic") {
      $("#mock-badge").textContent = tr("إقامة العصر", "Asr Iqamah");
      $("#mock-msg").textContent = tr(
        "تبقّى 5 دقائق • قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»",
        '5 mins left • "The most beloved deed to Allah is prayer on time."'
      );
    } else {
      $("#mock-badge").textContent = tr("⚡ الحق! إقامة العصر", "⚡ Hurry! Asr Iqamah");
      $("#mock-msg").textContent = tr(
        "باقي 5 دقائق وتقام الصلاة! قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»",
        "5 mins left until prayer starts! Catch the congregation."
      );
    }

    // Alerts tab
    const preAdhan = new Set(cfg.pre_adhan_minutes || []);
    $$("#pre-adhan-chips .chip").forEach((el) =>
      el.classList.toggle("active", preAdhan.has(Number(el.dataset.min)))
    );
    $("#chk-notify-adhan").checked = !!cfg.notify_at_adhan;

    const preIqamah = new Set(cfg.pre_iqamah_minutes || []);
    $$("#pre-iqamah-chips .chip").forEach((el) =>
      el.classList.toggle("active", preIqamah.has(Number(el.dataset.min)))
    );
    $("#range-sticky").value = cfg.sticky_last_minutes;
    $("#val-sticky").textContent = tr(`${cfg.sticky_last_minutes} دقائق`, `${cfg.sticky_last_minutes} mins`);
    $("#range-toast").value = cfg.toast_duration_sec;
    $("#val-toast").textContent = tr(`${cfg.toast_duration_sec} ثانية`, `${cfg.toast_duration_sec} sec`);
    $("#select-friday-early").value = String(cfg.friday_early_minutes ?? 30);

    $$("#tone-cards .option-card").forEach((el) =>
      el.classList.toggle("selected", el.dataset.tone === cfg.message_tone)
    );
    $("#chk-sound-enabled").checked = !!cfg.sound_enabled;
    const vol = Number(cfg.sound_volume ?? 80);
    $("#range-sound-vol").value = vol;
    $("#val-sound-vol").textContent = `${vol}%`;
    $$("#sound-profile-segmented button").forEach((el) =>
      el.classList.toggle("selected", el.dataset.soundProfile === (cfg.sound_profile || "soft"))
    );
    const chkDiscord = $("#chk-discord-rpc");
    if (chkDiscord) chkDiscord.checked = cfg.discord_rpc_enabled !== false;

    // Updates & app settings tab
    $$("#ui-lang-segmented button").forEach((el) =>
      el.classList.toggle("selected", el.dataset.uiLang === (cfg.ui_language || "ar"))
    );
    $$("#ob-lang-bar .ob-lang-btn").forEach((el) =>
      el.classList.toggle("active", el.dataset.obLang === (cfg.ui_language || "ar"))
    );
    $$("#ui-theme-segmented button").forEach((el) =>
      el.classList.toggle("selected", el.dataset.uiTheme === (cfg.ui_theme || "dark"))
    );
    $$("#time-format-segmented button").forEach((el) =>
      el.classList.toggle("selected", el.dataset.timeFormat === (cfg.time_format || "12h"))
    );
    $$("#skin-picker .skin-card").forEach((el) =>
      el.classList.toggle("selected", el.dataset.skin === (cfg.ui_skin || "emerald"))
    );
    $$("#layout-picker .layout-card").forEach((el) =>
      el.classList.toggle("selected", el.dataset.layout === (cfg.ui_layout || "classic"))
    );
    $("#chk-start-minimized").checked = !!cfg.start_minimized;
    $("#chk-startup-windows").checked = !!cfg.startup_with_windows;
    $("#chk-auto-update").checked = !!cfg.auto_check_updates;
    $("#input-update-url").value = cfg.update_manifest_url || "";

    // Custom Hotkeys
    const hkToggle = cfg.hotkey_toggle || "Ctrl+Alt+P";
    const hkDismiss = cfg.hotkey_dismiss || "Ctrl+Alt+S";
    if (!$("#btn-hk-toggle").classList.contains("recording")) {
      $("#btn-hk-toggle").textContent = hkToggle;
    }
    if (!$("#btn-hk-dismiss").classList.contains("recording")) {
      $("#btn-hk-dismiss").textContent = hkDismiss;
    }
    const mockHk = $("#mock-hotkey-hint");
    if (mockHk) mockHk.textContent = tr(`${hkDismiss} للإخفاء`, `${hkDismiss} to dismiss`);
    if (typeof window._renderObsPreview === "function") window._renderObsPreview(state.obsStyle || "card");
  }

  // ---------- Onboarding Wizard ----------
  function renderOnboardingCities(query = "") {
    const grid = $("#ob-city-grid");
    const list = filterCities(query, "all").slice(0, 18);
    grid.innerHTML = "";
    for (const c of list) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "city-card" + (state.obCityKey === c.key ? " selected" : "");
      btn.innerHTML = `
        <span class="city-card-name">${isEn() ? c.city_en : c.name_ar}</span>
        <span class="city-card-sub">${isEn() ? I18N().translateCountry(c.country_ar) : c.country_ar}</span>
      `;
      btn.addEventListener("click", () => {
        state.obCityKey = c.key;
        renderOnboardingCities($("#ob-city-search").value);
      });
      grid.appendChild(btn);
    }
  }

  function updateOnboardingStepUI() {
    const step = state.obStep;
    $$(".ob-step").forEach((el) => el.classList.toggle("active", Number(el.dataset.step) === step));
    $$(".step-dot").forEach((dot) => {
      const idx = Number(dot.dataset.stepDot);
      dot.classList.toggle("active", idx === step);
      dot.classList.toggle("done", idx < step);
    });
    $("#ob-prev-btn").style.visibility = step === 0 ? "hidden" : "visible";
    $("#ob-next-btn").textContent = step === 3 ? tr("ابدأ استخدام أَقِمْ", "Start Using Aqim") : tr("التالي", "Next");
  }

  function openOnboarding() {
    state.obStep = 0;
    state.obCityKey = (state.config && state.config.city_key) || "al_ahsa";
    state.obDisplayMode = (state.config && state.config.display_mode) || "smart";
    state.obLayout = (state.config && state.config.ui_layout) || "classic";
    $$("#ob-layout-chips .chip").forEach((c) =>
      c.classList.toggle("active", c.dataset.obLayout === state.obLayout)
    );
    if ($("#ob-hk-toggle")) {
      $("#ob-hk-toggle").textContent = (state.config && state.config.hotkey_toggle) || "Ctrl+Alt+P";
    }
    if ($("#ob-hk-dismiss")) {
      $("#ob-hk-dismiss").textContent = (state.config && state.config.hotkey_dismiss) || "Ctrl+Alt+S";
    }
    renderOnboardingCities("");
    updateOnboardingStepUI();
    const dlg = $("#onboarding-dialog");
    if (!dlg.open) dlg.showModal();
  }

  function finishOnboarding(applySelections) {
    const dlg = $("#onboarding-dialog");
    if (applySelections) {
      persistConfig(
        {
          city_key: state.obCityKey,
          use_custom_coords: false,
          iqamah_offsets: { ...IQAMAH_PRESETS[state.obIqamahPreset] },
          display_mode: state.obDisplayMode,
          ui_layout: state.obLayout,
          onboarding_completed: true,
          last_seen_version: state.app_version,
        },
        tr("أهلاً بك في أَقِمْ! تم حفظ إعداداتك بنجاح.", "Welcome to Aqim Overlay! Your settings have been saved.")
      );
    } else {
      persistConfig({ onboarding_completed: true, last_seen_version: state.app_version });
    }
    if (dlg.open) dlg.close();
  }

  // ---------- What's New Post-Update Dialog ----------
  function openWhatsNew() {
    const dlg = $("#whats-new-dialog");
    const wn = state.whats_new;
    if (!dlg || !wn) return;
    const en = isEn();
    const ver = wn.version || state.app_version;
    const badge = $("#wn-version-badge");
    if (badge) badge.textContent = en ? `✨ New in v${ver}` : `✨ جديد الإصدار v${ver}`;
    const title = $("#wn-title");
    if (title) title.textContent = en ? (wn.title_en || "What's New") : (wn.title_ar || "ما الجديد في هذا التحديث");
    const sub = $("#wn-subtitle");
    if (sub) sub.textContent = en ? (wn.subtitle_en || "") : (wn.subtitle_ar || "");
    const closeBtn = $("#btn-wn-close");
    if (closeBtn) closeBtn.textContent = en ? "Awesome, Got It!" : "رائع، لنبدأ!";

    const listEl = $("#wn-list");
    if (listEl) {
      listEl.innerHTML = "";
      for (const item of wn.items || []) {
        const card = document.createElement("div");
        card.className = "wn-item";
        const iconSpan = document.createElement("span");
        iconSpan.className = "wn-item-icon";
        iconSpan.textContent = item.icon || "✨";
        const body = document.createElement("div");
        body.className = "wn-item-body";
        const strong = document.createElement("strong");
        strong.textContent = en ? item.title_en : item.title_ar;
        const desc = document.createElement("span");
        desc.textContent = en ? item.desc_en : item.desc_ar;
        body.appendChild(strong);
        body.appendChild(desc);
        card.appendChild(iconSpan);
        card.appendChild(body);
        listEl.appendChild(card);
      }
    }
    if (!dlg.open) dlg.showModal();
  }

  function acknowledgeWhatsNew() {
    const dlg = $("#whats-new-dialog");
    if (dlg && dlg.open) dlg.close();
    if (state.config && state.config.last_seen_version !== state.app_version) {
      persistConfig({ last_seen_version: state.app_version });
    }
  }

  // ---------- Remote Update Events ----------
  function handleUpdateEvent(evt) {
    const msgEl = $("#update-status-message");
    const detailsEl = $("#update-release-details");
    const progWrap = $("#update-progress-wrap");
    const navBadge = $("#update-nav-badge");
    const installBtn = $("#btn-install-update");
    const openRelBtn = $("#btn-open-release");

    if (evt.stage === "checking") {
      msgEl.textContent = evt.message || "جاري التحقق من التحديثات...";
      detailsEl.classList.add("hidden");
      return;
    }

    if (evt.stage === "downloading" || evt.stage === "installing") {
      msgEl.textContent = evt.message || "جاري التنزيل...";
      progWrap.classList.remove("hidden");
      $("#update-progress-bar").value = evt.progress || 0;
      $("#update-progress-pct").textContent = `${evt.progress || 0}%`;
      installBtn.disabled = true;
      return;
    }

    if (evt.stage === "error") {
      msgEl.textContent = evt.message || "حدث خطأ أثناء التحديث.";
      installBtn.disabled = false;
      showToast(evt.message || "فشل التحديث", true);
      return;
    }

    if (evt.stage === "result") {
      msgEl.textContent = evt.message || "";
      if (evt.status === "update_available") {
        state.latestUpdate = evt;
        navBadge.classList.remove("hidden");
        detailsEl.classList.remove("hidden");
        progWrap.classList.add("hidden");
        installBtn.disabled = !evt.download_url;
        $("#update-latest-version").textContent = `الإصدار الجديد: v${evt.latest_version}`;
        $("#update-published-at").textContent = evt.published_at || "";
        const cleanNotes = (evt.changelog || "تحسينات عامة وإصلاحات.")
          .replace(/^#{1,6}\s*/gm, "")
          .replace(/\*\*(.*?)\*\*/g, "$1")
          .replace(/`([^`]+)`/g, "$1")
          .trim();
        $("#update-changelog").textContent = cleanNotes;
        if (evt.release_url) {
          openRelBtn.classList.remove("hidden");
        } else {
          openRelBtn.classList.add("hidden");
        }
        showToast(`يتوفر إصدار جديد (${evt.latest_version})!`);
      } else {
        navBadge.classList.add("hidden");
        detailsEl.classList.add("hidden");
      }
    }
  }

  // ---------- Wire UI Event Listeners ----------
  function bindEvents() {
    // Sidebar tabs
    $$(".nav-item").forEach((btn) =>
      btn.addEventListener("click", () => switchView(btn.dataset.view))
    );

    $("#topbar-city-btn").addEventListener("click", () => switchView("location"));
    $("#btn-goto-mosque").addEventListener("click", () => switchView("mosque"));
    $("#btn-open-onboarding").addEventListener("click", openOnboarding);
    $("#btn-replay-onboarding").addEventListener("click", openOnboarding);
    const btnOpenWn = $("#btn-open-whats-new");
    if (btnOpenWn) btnOpenWn.addEventListener("click", openWhatsNew);
    const btnCloseWn = $("#btn-wn-close");
    if (btnCloseWn) btnCloseWn.addEventListener("click", acknowledgeWhatsNew);
    const wnDlg = $("#whats-new-dialog");
    if (wnDlg) {
      wnDlg.addEventListener("close", () => {
        if (state.config && state.config.last_seen_version !== state.app_version) {
          persistConfig({ last_seen_version: state.app_version });
        }
      });
    }
    $("#btn-quit-app").addEventListener("click", () => bridge && bridge.quitApp());
    $("#btn-refresh-times").addEventListener("click", () => {
      if (bridge) {
        bridge.refreshTimes();
        showToast("جاري تحديث مواقيت الصلاة...");
      }
    });

    $("#quick-overlay-toggle").addEventListener("change", (e) => {
      persistConfig({ overlay_enabled: e.target.checked });
    });

    $("#btn-dismiss-prayer").addEventListener("click", () => {
      if (bridge) {
        bridge.dismissCurrent();
        showToast("تقبّل الله 🤲 أستغفر الله (×3) — اللهم أنت السلام ومنك السلام");
      }
    });

    // Live overlay preview buttons
    $$("[data-preview]").forEach((btn) =>
      btn.addEventListener("click", () => {
        if (bridge) bridge.testPreview(btn.dataset.preview);
      })
    );

    // City search & region filter
    $("#city-search-input").addEventListener("input", (e) => {
      state.cityQuery = e.target.value;
      renderCityGrid();
    });
    const runGlobalSearch = () => {
      const q = ($("#city-search-input").value || "").trim();
      if (!q || q.length < 2) {
        showToast("اكتب اسم المدينة أو الولاية أولاً (مثل: Orlando أو نيويورك)");
        return;
      }
      if (!bridge) return;
      $("#global-search-box").classList.remove("hidden");
      $("#global-search-title").textContent = "جاري البحث في المدن العالمية...";
      $("#global-city-grid").innerHTML = "";
      bridge.searchGlobalCities(q);
    };
    $("#btn-global-city-search").addEventListener("click", runGlobalSearch);
    $("#city-search-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing) {
        const localMatches = filterCities(state.cityQuery, state.regionFilter);
        if (!localMatches.length) runGlobalSearch();
      }
    });
    $("#btn-close-global-search").addEventListener("click", () => {
      $("#global-search-box").classList.add("hidden");
    });
    $$("#region-filters .chip").forEach((chip) =>
      chip.addEventListener("click", () => {
        state.regionFilter = chip.dataset.region;
        $$("#region-filters .chip").forEach((c) => c.classList.toggle("active", c === chip));
        renderCityGrid();
      })
    );

    // Auto-detect location
    const triggerDetect = () => {
      if (!bridge) return;
      showToast("جاري تحديد موقعك...");
      bridge.detectLocation();
    };
    $("#btn-detect-location").addEventListener("click", triggerDetect);
    $("#ob-detect-btn").addEventListener("click", triggerDetect);

    // Custom coords
    $("#chk-custom-coords").addEventListener("change", (e) => {
      persistConfig({ use_custom_coords: e.target.checked });
    });
    $("#btn-save-custom-coords").addEventListener("click", () => {
      persistConfig(
        {
          use_custom_coords: true,
          custom_city_name: $("#input-custom-name").value.trim() || "موقع مخصص",
          custom_lat: parseFloat($("#input-custom-lat").value) || 24.7136,
          custom_lon: parseFloat($("#input-custom-lon").value) || 46.6753,
          custom_tz_offset: parseFloat($("#input-custom-tz").value) || 3.0,
        },
        "تم حفظ الإحداثيات المخصصة وتحديث المواقيت"
      );
    });

    $("#select-calc-method").addEventListener("change", (e) => {
      persistConfig({ calc_method: e.target.value }, "تم تحديث طريقة الحساب");
    });
    $("#select-asr-madhab").addEventListener("change", (e) => {
      persistConfig({ asr_madhab: e.target.value }, "تم تحديث مذهب وقت العصر");
    });
    $("#select-hijri-adj").addEventListener("change", (e) => {
      persistConfig({ hijri_adjustment: parseInt(e.target.value, 10) || 0 }, "تم تعديل التاريخ الهجري");
    });
    $("#chk-use-online").addEventListener("change", (e) => {
      persistConfig({ use_online_api: e.target.checked });
    });

    // Mosque presets & bulk Adhan adjustments
    $$("[data-iqamah-preset]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const preset = IQAMAH_PRESETS[btn.dataset.iqamahPreset];
        if (preset) {
          persistConfig({ iqamah_offsets: { ...preset } }, "تم تطبيق قالب أوقات الإقامة");
        }
      })
    );

    $("#btn-adhan-all-plus").addEventListener("click", () => {
      const adjs = { ...state.config.time_adjustments };
      for (const k of state.prayer_keys) adjs[k] = Math.min(60, Number(adjs[k] || 0) + 1);
      persistConfig({ time_adjustments: adjs }, "تم تأخير جميع الأذانات +1 دقيقة");
    });
    $("#btn-adhan-all-minus").addEventListener("click", () => {
      const adjs = { ...state.config.time_adjustments };
      for (const k of state.prayer_keys) adjs[k] = Math.max(-60, Number(adjs[k] || 0) - 1);
      persistConfig({ time_adjustments: adjs }, "تم تقديم جميع الأذانات -1 دقيقة");
    });
    $("#btn-adhan-all-reset").addEventListener("click", () => {
      const adjs = {};
      for (const k of state.prayer_keys) adjs[k] = 0;
      persistConfig({ time_adjustments: adjs }, "تم تصفير تعديلات الأذان");
    });

    // Overlay settings
    $$("#display-mode-cards .option-card").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ display_mode: btn.dataset.mode }))
    );
    $$("#overlay-theme-swatches .swatch").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ theme: btn.dataset.theme }))
    );
    const replayMockDynamicIsland = () => {
      const mock = $("#mock-overlay");
      if (!mock) return;
      mock.classList.remove("di-animating");
      void mock.offsetWidth;
      mock.classList.add("di-animating");
    };
    $$("#card-style-picker .chip").forEach((btn) =>
      btn.addEventListener("click", () => {
        const style = btn.dataset.cardStyle;
        persistConfig({ card_style: style });
        if (style === "dynamic_island") {
          setTimeout(replayMockDynamicIsland, 30);
        }
      })
    );
    $("#mock-overlay")?.addEventListener("click", () => {
      if (state.config?.card_style === "dynamic_island") {
        replayMockDynamicIsland();
      }
    });
    $$("#pill-style-picker .chip").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ pill_style: btn.dataset.pillStyle }))
    );
    $$("#monitor-picker .pos-dot").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ position: btn.dataset.pos }))
    );
    $$("#scale-segmented button").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ scale: btn.dataset.scale }))
    );
    $("#range-opacity").addEventListener("input", (e) => {
      $("#val-opacity").textContent = `${e.target.value}%`;
      $("#mock-overlay").style.opacity = String(Number(e.target.value) / 100);
    });
    $("#range-opacity").addEventListener("change", (e) => {
      persistConfig({ opacity: Number(e.target.value) / 100 });
    });
    $("#input-margin-x").addEventListener("change", (e) => {
      persistConfig({ margin_x: parseInt(e.target.value, 10) || 24 });
    });
    $("#input-margin-y").addEventListener("change", (e) => {
      persistConfig({ margin_y: parseInt(e.target.value, 10) || 24 });
    });
    $("#select-monitor").addEventListener("change", (e) => {
      persistConfig({ monitor_index: parseInt(e.target.value, 10) });
    });
    $("#chk-fallback-monitor").addEventListener("change", (e) => {
      persistConfig({ fallback_to_secondary_monitor: e.target.checked });
    });
    $("#chk-win-notify-fs").addEventListener("change", (e) => {
      persistConfig({ windows_notification_on_fullscreen: e.target.checked });
    });

    // Alerts & Sound
    $$("#pre-adhan-chips .chip").forEach((chip) =>
      chip.addEventListener("click", () => {
        const m = Number(chip.dataset.min);
        const set = new Set(state.config.pre_adhan_minutes || []);
        if (set.has(m)) set.delete(m);
        else set.add(m);
        persistConfig({ pre_adhan_minutes: Array.from(set) });
      })
    );
    $("#chk-notify-adhan").addEventListener("change", (e) => {
      persistConfig({ notify_at_adhan: e.target.checked });
    });
    $$("#pre-iqamah-chips .chip").forEach((chip) =>
      chip.addEventListener("click", () => {
        const m = Number(chip.dataset.min);
        const set = new Set(state.config.pre_iqamah_minutes || []);
        if (set.has(m)) set.delete(m);
        else set.add(m);
        persistConfig({ pre_iqamah_minutes: Array.from(set) });
      })
    );
    $("#range-sticky").addEventListener("input", (e) => {
      $("#val-sticky").textContent = `${e.target.value} دقائق`;
    });
    $("#range-sticky").addEventListener("change", (e) => {
      persistConfig({ sticky_last_minutes: Number(e.target.value) });
    });
    $("#range-toast").addEventListener("input", (e) => {
      $("#val-toast").textContent = `${e.target.value} ثانية`;
    });
    $("#range-toast").addEventListener("change", (e) => {
      persistConfig({ toast_duration_sec: Number(e.target.value) });
    });
    $("#select-friday-early").addEventListener("change", (e) => {
      persistConfig({ friday_early_minutes: parseInt(e.target.value, 10) || 0 }, "تم حفظ إعداد تنبيه صلاة الجمعة");
    });
    $$("#tone-cards .option-card").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ message_tone: btn.dataset.tone }))
    );
    $("#chk-sound-enabled").addEventListener("change", (e) => {
      persistConfig({ sound_enabled: e.target.checked });
    });
    $("#range-sound-vol").addEventListener("input", (e) => {
      $("#val-sound-vol").textContent = `${e.target.value}%`;
    });
    $("#range-sound-vol").addEventListener("change", (e) => {
      persistConfig({ sound_volume: Number(e.target.value) });
    });
    $$("#sound-profile-segmented button").forEach((btn) =>
      btn.addEventListener("click", () => {
        persistConfig({ sound_profile: btn.dataset.soundProfile });
        if (bridge) setTimeout(() => bridge.testSound(false), 120);
      })
    );
    $("#btn-test-gentle").addEventListener("click", () => bridge && bridge.testSound(false));
    $("#btn-test-urgent").addEventListener("click", () => bridge && bridge.testSound(true));
    const chkDiscord = $("#chk-discord-rpc");
    if (chkDiscord) {
      chkDiscord.addEventListener("change", (e) => {
        persistConfig(
          { discord_rpc_enabled: e.target.checked },
          e.target.checked
            ? tr("تم تفعيل حالة Discord التلقائية", "Discord Activity enabled")
            : tr("تم إيقاف حالة Discord التلقائية", "Discord Activity disabled")
        );
      });
    }
    const btnDiscordTest = $("#btn-test-discord");
    if (btnDiscordTest) {
      btnDiscordTest.addEventListener("click", () => {
        if (bridge && bridge.testDiscordRpc) bridge.testDiscordRpc();
        showToast(tr("تم إرسال حالة التجربة إلى Discord لمدة 15 ثانية!", "Test prayer status sent to Discord for 15s!"));
      });
    }

    // App settings & Remote updates
    $$("#ui-theme-segmented button").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ ui_theme: btn.dataset.uiTheme }))
    );
    $$("#time-format-segmented button").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ time_format: btn.dataset.timeFormat }, "تم تغيير نظام عرض الوقت"))
    );
    $("#btn-export-config").addEventListener("click", () => {
      if (!bridge) return;
      bridge.exportConfig((jsonStr) => {
        try {
          const res = JSON.parse(jsonStr);
          if (!res.cancelled) showToast(res.message || "تم التصدير", !res.ok);
        } catch (_) {}
      });
    });
    $("#btn-import-config").addEventListener("click", () => {
      if (!bridge) return;
      bridge.importConfig((jsonStr) => {
        try {
          const res = JSON.parse(jsonStr);
          if (!res.cancelled) {
            if (res.ok && res.config) {
              state.config = res.config;
              renderConfigBoundControls();
            }
            showToast(res.message || "تم الاستيراد", !res.ok);
          }
        } catch (_) {}
      });
    });
    $("#btn-copy-obs-url").addEventListener("click", () => {
      const inp = $("#input-obs-url");
      if (!inp) return;
      inp.select();
      try {
        navigator.clipboard.writeText(inp.value);
      } catch (_) {
        document.execCommand("copy");
      }
      showToast("تم نسخ رابط OBS البث المباشر!");
    });
    function renderObsPreview(style) {
      state.obsStyle = style || "card";
      const box = $("#obs-preview-box");
      if (!box) return;
      const esc = (v) => String(v || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
      const pName = (state.snapshot && state.snapshot.focus_prayer_ar) || tr("الظهر", "Dhuhr");
      const cd = (state.snapshot && state.snapshot.countdown_text) || "02:14:30";
      const city = (state.snapshot && state.snapshot.city_name) || tr("الدمام", "Riyadh");
      if (style === "pill") {
        box.innerHTML = `<div class="obs-mock-pill"><span class="obs-mock-dot"></span><strong style="font-size:13.5px;">🕌 ${esc(pName)}</strong><span class="obs-mock-timer" style="color:#10b981;margin-inline-start:auto;">${esc(cd)}</span></div>`;
      } else if (style === "bar") {
        box.innerHTML = `<div class="obs-mock-bar"><div style="display:flex;align-items:center;gap:8px;"><strong style="color:#10b981;font-size:13.5px;">🕌 ${tr("الصلاة القادمة:", "Next Prayer:")} ${esc(pName)}</strong><span style="opacity:.25;">•</span><span style="font-size:12px;color:#94a3b8;">${esc(city)}</span></div><span class="obs-mock-timer">${esc(cd)}</span></div>`;
      } else if (style === "smart") {
        box.innerHTML = `<div class="obs-mock-card" style="border-color:rgba(16,185,129,0.55);"><div class="obs-mock-stripe"></div><div class="obs-mock-body"><div class="obs-mock-badge">${tr("✓ متصل بتطبيق أَقِمْ بنجاح", "✓ Connected to Aqim Overlay")}</div><div class="obs-mock-msg" style="white-space:normal;">${tr("الوضع الذكي مفعّل — سيظهر التنبيه هنا تلقائياً عند اقتراب الصلاة أو الأذان.", "Smart mode active — alerts appear here automatically near prayer time.")}</div></div></div>`;
      } else {
        box.innerHTML = `<div class="obs-mock-card"><div class="obs-mock-stripe"></div><div class="obs-mock-body"><div class="obs-mock-top"><span class="obs-mock-badge">🕌 ${esc(pName)}</span><span class="obs-mock-timer">${esc(cd)}</span></div><div class="obs-mock-msg">${tr("قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»", 'Prophet ﷺ: "The most beloved deed to Allah is prayer on time."')}</div><div class="obs-mock-foot"><span>${tr("الأذان القادم:", "Next Adhan:")} ${esc(pName)}</span><span>${esc(city)}</span></div></div></div>`;
      }
    }
    window._renderObsPreview = renderObsPreview;
    $$("#obs-widget-grid .obs-widget-opt").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$("#obs-widget-grid .obs-widget-opt").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const url = btn.dataset.obsUrl;
        const w = btn.dataset.obsW;
        const h = btn.dataset.obsH;
        const style = btn.dataset.obsStyle;
        const inp = $("#input-obs-url");
        if (inp) inp.value = url;
        const dims = $("#obs-selected-dims");
        if (dims) dims.textContent = tr(`الأبعاد المقترحة: ${w} × ${h}`, `Recommended Size: ${w} × ${h}`);
        const stepDims = $("#obs-step-dims");
        if (stepDims) stepDims.innerHTML = tr(`العرض <code>${w}</code> والارتفاع <code>${h}</code>`, `Width <code>${w}</code> & Height <code>${h}</code>`);
        renderObsPreview(style);
      });
    });
    renderObsPreview("card");

    // Language switchers (Topbar quick toggle, Settings segmented, Onboarding Step 0)
    const setLang = (lang) => {
      const target = lang === "en" ? "en" : "ar";
      persistConfig(
        { ui_language: target },
        target === "en" ? "Language switched to English" : "تم تغيير اللغة إلى العربية"
      );
    };
    const quickLangBtn = $("#btn-quick-lang");
    if (quickLangBtn) {
      quickLangBtn.addEventListener("click", () => setLang(isEn() ? "ar" : "en"));
    }
    $$("#ui-lang-segmented button").forEach((btn) =>
      btn.addEventListener("click", () => setLang(btn.dataset.uiLang))
    );
    $$("#ob-lang-bar .ob-lang-btn").forEach((btn) =>
      btn.addEventListener("click", () => setLang(btn.dataset.obLang))
    );
    $$("#skin-picker .skin-card").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ ui_skin: btn.dataset.skin }, "تم تغيير ثيم التطبيق"))
    );
    $$("#layout-picker .layout-card").forEach((btn) =>
      btn.addEventListener("click", () => persistConfig({ ui_layout: btn.dataset.layout }, "تم تغيير ستايل وشكل الواجهة"))
    );
    $("#chk-start-minimized").addEventListener("change", (e) => {
      persistConfig({ start_minimized: e.target.checked });
    });
    $("#chk-startup-windows").addEventListener("change", (e) => {
      persistConfig({ startup_with_windows: e.target.checked });
    });
    $("#chk-auto-update").addEventListener("change", (e) => {
      persistConfig({ auto_check_updates: e.target.checked });
    });
    $("#btn-save-update-url").addEventListener("click", () => {
      persistConfig(
        { update_manifest_url: $("#input-update-url").value.trim() },
        "تم حفظ رابط التحديثات عن بعد"
      );
    });
    $("#btn-check-updates").addEventListener("click", () => {
      if (!bridge) return;
      const url = $("#input-update-url").value.trim();
      if (url !== (state.config.update_manifest_url || "")) {
        persistConfig({ update_manifest_url: url });
      }
      bridge.checkForUpdates(url);
    });
    $("#btn-install-update").addEventListener("click", () => {
      if (!bridge || !state.latestUpdate || !state.latestUpdate.download_url) return;
      bridge.downloadAndInstallUpdate(
        state.latestUpdate.download_url,
        state.latestUpdate.sha256 || ""
      );
    });
    $("#btn-open-release").addEventListener("click", () => {
      if (bridge && state.latestUpdate && state.latestUpdate.release_url) {
        bridge.openExternalUrl(state.latestUpdate.release_url);
      }
    });

    // Stream Deck / Mirabox plugin actions
    $("#btn-install-sd").addEventListener("click", () => {
      if (!bridge) return;
      bridge.installStreamDeckPlugin((jsonStr) => {
        try {
          const res = JSON.parse(jsonStr);
          showToast(res.message || "تم التثبيت", !res.ok);
          refreshStreamDeckStatus();
        } catch (_) {}
      });
    });
    $("#btn-uninstall-sd").addEventListener("click", () => {
      if (!bridge) return;
      bridge.uninstallStreamDeckPlugin((jsonStr) => {
        try {
          const res = JSON.parse(jsonStr);
          showToast(res.message || "تمت الإزالة", !res.ok);
          refreshStreamDeckStatus();
        } catch (_) {}
      });
    });

    // Interactive Keybind Recorder (uses e.code so it works even on Arabic keyboard layout!)
    let recordingBtn = null;
    const CODE_TO_NAME = {
      Space: "Space", Tab: "Tab", Insert: "Insert", Delete: "Delete",
      Home: "Home", End: "End", PageUp: "PageUp", PageDown: "PageDown",
      Pause: "Pause", Backspace: "Backspace", Enter: "Enter",
      ArrowUp: "Up", ArrowDown: "Down", ArrowLeft: "Left", ArrowRight: "Right",
      Minus: "Minus", Equal: "Equal", BracketLeft: "BracketLeft", BracketRight: "BracketRight",
      Semicolon: "Semicolon", Quote: "Quote", Comma: "Comma", Period: "Period",
      Slash: "Slash", Backquote: "Backquote",
    };

    function formatKeyEvent(e) {
      if (["ControlLeft","ControlRight","AltLeft","AltRight","ShiftLeft","ShiftRight","MetaLeft","MetaRight"].includes(e.code)) {
        return null; // Wait for non-modifier key
      }
      let keyName = "";
      if (/^Key[A-Z]$/.test(e.code)) keyName = e.code.slice(3);
      else if (/^Digit[0-9]$/.test(e.code)) keyName = e.code.slice(5);
      else if (/^F([1-9]|1[0-2])$/.test(e.code)) keyName = e.code;
      else if (/^Numpad[0-9]$/.test(e.code)) keyName = "Num" + e.code.slice(6);
      else if (CODE_TO_NAME[e.code]) keyName = CODE_TO_NAME[e.code];
      else return null;

      const parts = [];
      if (e.ctrlKey) parts.push("Ctrl");
      if (e.altKey) parts.push("Alt");
      if (e.shiftKey) parts.push("Shift");
      if (e.metaKey) parts.push("Win");
      parts.push(keyName);
      return parts.join("+");
    }

    function stopRecording() {
      if (!recordingBtn) return;
      recordingBtn.classList.remove("recording");
      recordingBtn = null;
      renderConfigBoundControls();
    }

    [$("#btn-hk-toggle"), $("#btn-hk-dismiss")].forEach((btn) => {
      btn.addEventListener("click", () => {
        if (recordingBtn === btn) {
          stopRecording();
          return;
        }
        stopRecording();
        recordingBtn = btn;
        btn.classList.add("recording");
        btn.textContent = "اضغط الزر الآن...";
      });
    });

    document.addEventListener("keydown", (e) => {
      if (!recordingBtn) return;
      e.preventDefault();
      e.stopPropagation();
      if (e.code === "Escape") {
        stopRecording();
        return;
      }
      const combo = formatKeyEvent(e);
      if (!combo) return;
      const field = recordingBtn.dataset.hk;
      const otherField = field === "hotkey_toggle" ? "hotkey_dismiss" : "hotkey_toggle";
      if (state.config && state.config[otherField] === combo) {
        showToast("هذا الاختصار مستخدم بالفعل للاختصار الآخر!", true);
        stopRecording();
        return;
      }
      recordingBtn.classList.remove("recording");
      recordingBtn = null;
      persistConfig({ [field]: combo }, `تم حفظ الاختصار الجديد: ${combo}`);
    }, true);

    $("#btn-hk-reset").addEventListener("click", () => {
      stopRecording();
      persistConfig(
        { hotkey_toggle: "Ctrl+Alt+P", hotkey_dismiss: "Ctrl+Alt+S" },
        "تمت استعادة الاختصارات الافتراضية"
      );
    });

    // Reset dialog
    const resetDlg = $("#reset-dialog");
    $("#btn-open-reset-dialog").addEventListener("click", () => resetDlg.showModal());
    resetDlg.addEventListener("close", () => {
      const action = resetDlg.returnValue;
      resetDlg.returnValue = "";
      if (action === "confirm" && bridge) {
        bridge.resetConfig((respStr) => {
          try {
            const resp = JSON.parse(respStr);
            if (resp.ok && resp.config) {
              state.config = resp.config;
              renderConfigBoundControls();
              showToast("تمت استعادة الإعدادات الافتراضية");
            }
          } catch (_) {}
        });
      }
    });

    // Onboarding controls
    $("#ob-city-search").addEventListener("input", (e) => renderOnboardingCities(e.target.value));
    $$("#ob-mosque-presets .option-card").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.obIqamahPreset = btn.dataset.obPreset;
        $$("#ob-mosque-presets .option-card").forEach((c) => c.classList.toggle("selected", c === btn));
      })
    );
    $$("#ob-layout-chips .chip").forEach((chip) =>
      chip.addEventListener("click", () => {
        state.obLayout = chip.dataset.obLayout;
        $$("#ob-layout-chips .chip").forEach((c) => c.classList.toggle("active", c === chip));
        document.documentElement.setAttribute("data-layout", state.obLayout);
      })
    );
    $$("#ob-mode-cards .option-card").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.obDisplayMode = btn.dataset.obMode;
        $$("#ob-mode-cards .option-card").forEach((c) => c.classList.toggle("selected", c === btn));
      })
    );
    $("#ob-test-overlay").addEventListener("click", () => {
      if (bridge) bridge.testPreview("iqamah_urgent");
    });
    $("#ob-prev-btn").addEventListener("click", () => {
      if (state.obStep > 0) {
        state.obStep -= 1;
        updateOnboardingStepUI();
      }
    });
    $("#ob-next-btn").addEventListener("click", () => {
      if (state.obStep < 3) {
        state.obStep += 1;
        updateOnboardingStepUI();
      } else {
        finishOnboarding(true);
      }
    });
    $("#ob-skip-btn").addEventListener("click", () => finishOnboarding(false));
  }

  // ---------- Bootstrap QWebChannel ----------
  function bootstrap() {
    initPlatformFallbacks();
    bindEvents();

    if (typeof QWebChannel === "undefined" || !window.qt || !window.qt.webChannelTransport) {
      return;
    }

    new QWebChannel(window.qt.webChannelTransport, (channel) => {
      bridge = channel.objects.aqimBridge;

      bridge.snapshotUpdated.connect((jsonStr) => {
        try {
          renderSnapshot(JSON.parse(jsonStr));
        } catch (_) {}
      });

      bridge.configUpdated.connect((jsonStr) => {
        try {
          state.config = JSON.parse(jsonStr);
          renderConfigBoundControls();
        } catch (_) {}
      });

      bridge.locationDetected.connect((jsonStr) => {
        try {
          const data = JSON.parse(jsonStr);
          if (!data.ok) {
            showToast(data.message || "تعذر تحديد الموقع", true);
            return;
          }
          const isNA = data.country_code === "US" || data.country_code === "CA";
          if (data.matched_city_key) {
            state.obCityKey = data.matched_city_key;
            const patch = { city_key: data.matched_city_key, use_custom_coords: false };
            if (isNA && state.config.calc_method === "umm_al_qura") patch.calc_method = "isna";
            persistConfig(
              patch,
              `تم تحديد مدينتك تلقائياً عبر الشبكة: ${data.city_name}`
            );
            renderOnboardingCities($("#ob-city-search").value);
          } else {
            const patch = {
              use_custom_coords: true,
              custom_city_name: data.city_name,
              custom_lat: data.lat,
              custom_lon: data.lon,
              custom_tz_offset: data.tz_offset,
              custom_tz_name: data.tz_name || "",
            };
            if (isNA && state.config.calc_method === "umm_al_qura") patch.calc_method = "isna";
            persistConfig(
              patch,
              `تم تحديد موقعك عبر الشبكة: ${data.city_name}`
            );
          }
        } catch (_) {}
      });

      bridge.globalCitiesFound.connect((jsonStr) => {
        try {
          renderGlobalCityResults(JSON.parse(jsonStr));
        } catch (_) {}
      });

      bridge.updateEvent.connect((jsonStr) => {
        try {
          handleUpdateEvent(JSON.parse(jsonStr));
        } catch (_) {}
      });

      bridge.getInitialState((jsonStr) => {
        try {
          const init = JSON.parse(jsonStr);
          state.app_version = init.app_version || "2.0.0";
          state.is_store_package = !!init.is_store_package;
          state.store_url = init.store_url || "";
          state.whats_new = init.whats_new || null;
          state.config = init.config;
          state.cities = init.cities || [];
          state.calc_methods = init.calc_methods || [];
          state.prayer_keys = init.prayer_keys || state.prayer_keys;
          state.prayer_names_ar = init.prayer_names_ar || state.prayer_names_ar;
          state.prayer_names_en = init.prayer_names_en || state.prayer_names_en;

          $("#sidebar-version").textContent = state.is_store_package
            ? `الإصدار ${state.app_version} • Store`
            : `الإصدار ${state.app_version}`;
          $("#current-version-label").textContent = `v${state.app_version}`;

          if (state.is_store_package) {
            const msgEl = $("#update-status-message");
            if (msgEl) {
              msgEl.textContent = "✓ هذه النسخة الرسمية من Microsoft Store — تصلك التحديثات تلقائياً عبر متجر مايكروسوفت بدون الحاجة لتحديث يدوي.";
            }
            const chkBtn = $("#btn-check-updates");
            if (chkBtn) {
              chkBtn.textContent = "فتح صفحة التطبيق في Microsoft Store";
              chkBtn.onclick = (ev) => {
                ev.preventDefault();
                ev.stopImmediatePropagation();
                if (bridge && bridge.openStorePage) bridge.openStorePage();
              };
            }
            const urlField = $("#input-update-url");
            if (urlField && urlField.closest(".form-stack")) {
              urlField.closest(".form-stack").style.display = "none";
            }
          }

          const methodSel = $("#select-calc-method");
          methodSel.innerHTML = "";
          for (const m of state.calc_methods) {
            const opt = document.createElement("option");
            opt.value = m.key;
            opt.textContent = m.name_ar;
            methodSel.appendChild(opt);
          }

          const monSel = $("#select-monitor");
          monSel.innerHTML = `<option value="-1">تلقائي (الشاشة الرئيسية)</option>`;
          for (const mon of init.monitors || []) {
            const opt = document.createElement("option");
            opt.value = String(mon.index);
            opt.textContent = mon.label;
            monSel.appendChild(opt);
          }

          renderConfigBoundControls();
          if (init.snapshot && Object.keys(init.snapshot).length) {
            renderSnapshot(init.snapshot);
          }

          if (state.config && !state.config.onboarding_completed) {
            openOnboarding();
          } else if (init.should_show_whats_new && state.whats_new) {
            openWhatsNew();
          }
        } catch (_) {}
      });
    });
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
