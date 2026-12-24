/* ==========================================================================
   Prophetic-Medicine-Knowledge-Base — Interactive showcase app
   Vanilla JS, no external dependencies. Data: window.PMKB_DATA (assets/data.js)
   ========================================================================== */
(() => {
  "use strict";
  const D = window.PMKB_DATA;
  if (!D) return;

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n) => Number(n || 0).toLocaleString("en-US");
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const DIACRITICS = /[\u064B-\u065F\u0670\u0640]/g;

  const normAr = (s) => String(s ?? "")
    .replace(DIACRITICS, "")
    .replace(/[\u0623\u0625\u0622\u0671\u0672\u0673]/g, "\u0627")
    .replace(/[\u0649\u0626]/g, "\u064A")
    .replace(/\u0629/g, "\u0647")
    .replace(/\u0624/g, "\u0648")
    .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .replace(/\s+/g, " ")
    .trim();

  // ------------------------------------------------------------------ maps
  const entities = D.entities;
  const cards = D.cards;
  const passages = D.passages;
  const chapters = D.chapters;
  const sections = D.sections;
  const hadiths = D.hadiths;
  const quran = D.quran;
  const recipes = D.recipes;
  const safety = D.safety;
  const claims = D.claims;
  const edges = D.edges;
  const mentions = D.mentions || {};
  const typeMeta = D.typeMeta || {};
  const taxonomyStatusMeta = {
    verified_accepted: ["اسم مقبول متحقق", "badge-ok", true],
    verified_genus: ["جنس متحقق", "badge-ok", true],
    verified_synonym: ["مرادف باسم مقبول", "badge-ok", true],
    verified_name_in_use: ["مستخدم مع تحفظ GBIF", "badge-warn", true],
    verified_multi_candidate: ["مرشحان متحققان", "badge-ok", true],
    verified_chemical_identity: ["هوية كيميائية متحققة", "badge-info", true],
    verified_inat_only: ["في iNaturalist فقط", "badge-warn", false],
    partially_verified: ["تحقق جزئي", "badge-warn", false],
    needs_review: ["يحتاج مراجعة", "badge-warn", false],
    not_found: ["لم يُعثر عليه", "badge-danger", false],
  };
  const sciStatusMeta = {
    commonly_identified: ["تعريف شائع", "badge-brand"],
    genus_level: ["على مستوى الجنس", "badge-info"],
    uncertain: ["تعريف غير مؤكد", "badge-warn"],
  };
  const claimLabels = D.claimLabels || {};
  const claimTone = {
    author_statement: "emerald", quoted_other: "slate", hadith: "amber",
    quran_verse: "teal", transmitted_experience: "violet", author_inference: "blue",
  };
  const entById = new Map(entities.map((e, i) => [e.id, e]));
  const entIdx = new Map(entities.map((e, i) => [e.id, i]));
  const cardByEid = new Map(cards.map((c) => [c.eid, c]));
  const chapterById = new Map(chapters.map((c) => [c.id, c]));
  const sectionById = new Map(sections.map((s) => [s.id, s]));
  const passageByIdx = new Map(passages.map((p, i) => [p.id, i]));
  const mentionsById = mentions;
  const safetyByEntity = {};
  safety.forEach((s, i) => { if (s.eid) (safetyByEntity[s.eid] = safetyByEntity[s.eid] || []).push(i); });

  // per-entity extra lookup indices
  const passageMetaCache = passages.map((p) => ({
    ch: p.ch ? (chapterById.get(p.ch)?.title || "") : "",
    sec: p.sec ? (sectionById.get(p.sec)?.title || "") : "",
  }));
  const claimsByPassage = new Map();
  claims.forEach((c, i) => { if (c.p >= 0) (claimsByPassage.get(c.p) || claimsByPassage.set(c.p, []).get(c.p)).push(i); });
  const hadithsByPassage = new Map();
  hadiths.forEach((h, i) => { if (h.p >= 0) (hadithsByPassage.get(h.p) || hadithsByPassage.set(h.p, []).get(h.p)).push(i); });
  const quranByPassage = new Map();
  quran.forEach((q, i) => { if (q.p >= 0) (quranByPassage.get(q.p) || quranByPassage.set(q.p, []).get(q.p)).push(i); });

  // ------------------------------------------------------------------ helpers
  const toneOf = (e) => (typeMeta[e.type] || {}).tone || "slate";
  const emojiOf = (e) => (typeMeta[e.type] || {}).emoji || "•";
  const taxInfo = (e) => {
    if (!e.tax) return null;
    const m = taxonomyStatusMeta[e.tax.status] || [e.tax.label || e.tax.status, "badge-muted", false];
    return { cls: m[1], label: m[0], verified: m[2], raw: e.tax };
  };
  const sciInfo = (e) => sciStatusMeta[e.sciStatus] || [e.sciStatusLabel || "", "badge-muted"];
  const imgTag = (e, cls = "") => e.img
    ? `<img class="${cls}" src="${esc(e.img.file)}" alt="صورة توضيحية للعنصر ${esc(e.name)}" loading="lazy" decoding="async">`
    : "";
  const imgOrFallback = (e, cls = "") => e.img
    ? `<img class="${cls}" src="${esc(e.img.file)}" alt="صورة توضيحية للعنصر ${esc(e.name)}" loading="lazy" decoding="async">`
    : `<span class="fallback-emoji">${emojiOf(e)}</span>`;

  function snippet(text, n = 140) {
    const t = String(text || "").replace(/\s+/g, " ").trim();
    return t.length > n ? t.slice(0, n).trimEnd() + "…" : t;
  }
  function highlightAlias(text, alias) {
    const raw = String(text || "");
    const letters = [...String(alias || "").replace(DIACRITICS, "")];
    if (letters.length < 2) return esc(raw);
    try {
      const pat = letters.map((ch) => ch.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("[\\u064B-\\u065F\\u0670\\u0640]*");
      const re = new RegExp(pat, "u");
      const m = re.exec(raw);
      if (!m || m.index < 0) return esc(raw);
      return esc(raw.slice(0, m.index)) + `<span class="hl">${esc(m[0])}</span>` + esc(raw.slice(m.index + m[0].length));
    } catch { return esc(raw); }
  }
  function safeUrl(u) {
    const s = String(u || "");
    return /^https?:\/\//i.test(s) ? s : "";
  }
  let toastTimer;
  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-visible"), 2200);
  }
  async function copyText(text, okMsg = "تم النسخ") {
    try {
      await navigator.clipboard.writeText(text);
      toast(okMsg);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); toast(okMsg); } catch { toast("تعذّر النسخ"); }
      ta.remove();
    }
  }
  function debounce(fn, ms = 130) {
    let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
  }
  const safeStorage = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* ignore */ } },
  };

  // ------------------------------------------------------------------ overlays
  const openOverlays = new Set();
  function openOverlay(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.hidden = false;
    openOverlays.add(id);
    document.body.classList.add("no-scroll");
  }
  function closeOverlay(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.hidden = true;
    openOverlays.delete(id);
    if (!openOverlays.size) document.body.classList.remove("no-scroll");
  }
  function closeAllOverlays() { Array.from(openOverlays).forEach(closeOverlay); }
  document.addEventListener("click", (e) => {
    const closer = e.target.closest("[data-close]");
    if (closer) closeOverlay(closer.dataset.close);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && openOverlays.size) {
      const ids = Array.from(openOverlays);
      closeOverlay(ids[ids.length - 1]);
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      openSearch();
    }
  });

  // ------------------------------------------------------------------ theme
  const root = document.documentElement;
  function setTheme(t) {
    root.dataset.theme = t;
    safeStorage.set("pmkb-theme", t);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", t === "dark" ? "#0a1613" : "#0f4c3a");
  }
  const urlTheme = new URLSearchParams(location.search).get("theme");
  const savedTheme = (urlTheme === "light" || urlTheme === "dark") ? urlTheme : safeStorage.get("pmkb-theme");
  setTheme(savedTheme || (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  $("#themeToggle")?.addEventListener("click", () => setTheme(root.dataset.theme === "dark" ? "light" : "dark"));

  // ------------------------------------------------------------------ header & nav & reveal & counters
  const header = $("#siteHeader");
  const progress = $("#scrollProgress");
  const toTop = $("#toTop");
  function onScroll() {
    const y = window.scrollY || document.documentElement.scrollTop;
    header.classList.toggle("is-scrolled", y > 8);
    toTop.hidden = y < 520;
    const h = document.documentElement.scrollHeight - window.innerHeight;
    progress.style.width = (h > 0 ? clamp((y / h) * 100, 0, 100) : 0) + "%";
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  const menuToggle = $("#menuToggle"), mainNav = $("#mainNav");
  menuToggle?.addEventListener("click", () => {
    const open = mainNav.classList.toggle("is-open");
    menuToggle.setAttribute("aria-expanded", String(open));
  });
  $$("a", mainNav).forEach((a) => a.addEventListener("click", () => {
    mainNav.classList.remove("is-open");
    menuToggle?.setAttribute("aria-expanded", "false");
  }));
  document.addEventListener("click", (e) => {
    if (mainNav.classList.contains("is-open") && !e.target.closest("#mainNav") && !e.target.closest("#menuToggle")) {
      mainNav.classList.remove("is-open");
      menuToggle?.setAttribute("aria-expanded", "false");
    }
  });
  // scroll spy
  const navLinks = $$("a", mainNav);
  const spy = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (en.isIntersecting) {
        const id = en.target.id;
        navLinks.forEach((a) => a.classList.toggle("is-active", a.getAttribute("href") === "#" + id));
      }
    });
  }, { rootMargin: "-38% 0px -55% 0px", threshold: 0 });
  ["entities", "cards", "chapters", "hadiths", "quran", "knowledge", "graph", "data"].forEach((id) => {
    const el = document.getElementById(id); if (el) spy.observe(el);
  });
  const revealObs = new IntersectionObserver((entries, obs) => {
    entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add("in"); obs.unobserve(en.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.06 });
  $$(".reveal").forEach((el) => revealObs.observe(el));

  // counters
  const counterEls = $$("[data-stat]");
  const easeOut = (t) => 1 - Math.pow(1 - t, 3);
  function animateCounters() {
    counterEls.forEach((el) => {
      const key = el.dataset.stat;
      const target = key === "images" ? D.meta.counts.images : Number(D.meta.counts[key] || 0);
      el.textContent = fmt(target);
    });
  }
  animateCounters();

  // ------------------------------------------------------------------ hero
  function initHero() {
    const e = entById.get("black_seed") || entities[0];
    if (!e) return;
    const img = $("#heroImg"), fb = $("#heroFallback");
    if (e.img) {
      img.hidden = false; img.src = e.img.file; img.alt = "صورة توضيحية للعنصر " + e.name;
      img.addEventListener("error", () => { img.hidden = true; fb.hidden = false; }, { once: true });
      fb.hidden = true;
    } else { fb.textContent = emojiOf(e); }
    $("#heroName").textContent = e.name;
    const sciParts = [];
    if (e.sci) sciParts.push(`<em>${esc(e.sci)}</em>`);
    const ti = taxInfo(e);
    if (ti) sciParts.push(`<span class="badge ${ti.cls}">${esc(ti.label)}</span>`);
    $("#heroSci").innerHTML = sciParts.join(" ") || "—";
    const c = cardByEid.get(e.id);
    $("#heroQuote").textContent = "«" + snippet(c?.summary || e.summary || "", 160).replace(/^«|»$/g, "") + "»";
    $("#heroMentions").textContent = `${fmt(e.mentions)} إشارة`;
    $("#heroPages").textContent = `${fmt(e.pages)} صفحات`;
    $("#heroCard").addEventListener("click", () => openEntity(e.id));
    $("#fbHadiths").textContent = fmt(D.meta.counts.hadiths);
    $("#fbQuran").textContent = fmt(D.meta.counts.quran);
    $("#fbVerified").textContent = fmt(D.meta.counts.taxonomy_verified);
    $("#fbImages").textContent = fmt(D.meta.counts.images);
    const totalTax = D.meta.coverage?.taxonomy_verification?.names_total || 98;
    const note = `طريقة العرض: ${fmt(D.meta.counts.entities)} عنصراً قابلاً للاستكشاف (من ${fmt(D.meta.counts.entities_total_public)} سجلاً في التصدير العام، منها ${D.meta.counts.toc_headings} مداخل فهرس تحريرية مستبعدة من العرض) · ${fmt(D.meta.counts.cards)} بطاقة (من ${fmt(D.meta.coverage?.knowledge?.cards_public ?? 232)} في التصدير) · ${fmt(D.meta.counts.images)} صورة عامة من ${fmt(D.meta.coverage?.images?.publishable ?? D.meta.counts.images)} صورة موثقة الترخيص في القاعدة المحلية · إجمالي الأسماء العلمية المتحققة في المعجم: ${fmt(totalTax)} (المعروض هنا ${fmt(D.meta.counts.taxonomy_verified)} ضمن العناصر العامة).`;
    $("#statsNote").textContent = note;
    const yearEl = $("#year"); if (yearEl) yearEl.textContent = String(new Date().getFullYear());
    $("#footerBuilt").textContent = "بُنيت الصفحة من التصدير العام · " + (D.meta.generated_at || "").slice(0, 10);
  }

  // ------------------------------------------------------------------ entity explorer
  const state = {
    entityType: "", entityQuery: "", entitySort: "mentions", entityLimit: 24,
    cardCat: "", cardLimit: 12,
    hadithQuery: "", hadithSort: "page", hadithLimit: 10,
    quranQuery: "", quranLimit: 12,
    tab: "claims",
    claimQuery: "", claimType: "", claimLimit: 15,
    safetyQuery: "", safetySource: "", safetyLimit: 15,
  };
  const entitySearchText = new Map();
  entities.forEach((e) => {
    entitySearchText.set(e.id, normAr([e.name, ...(e.aliases || []), e.sci, e.catName, e.typeLabel, e.sciStatusLabel, e.tax?.accepted, e.tax?.family, snippet(cardByEid.get(e.id)?.summary || "", 300)].join(" ")));
  });

  function renderEntityChips() {
    const wrap = $("#entityChips");
    const rows = [{ type: "", label: "الكل", emoji: "✦", count: entities.length, tone: "emerald" },
      ...(D.meta.stats.byType || []).map((t) => ({ type: t.type, label: t.plural, emoji: t.emoji, count: t.count, tone: t.tone }))];
    wrap.innerHTML = rows.map((r) => `<button type="button" class="chip ${state.entityType === r.type ? "is-active" : ""}" data-etype="${esc(r.type)}">${r.emoji} ${esc(r.label)} <span class="n">${fmt(r.count)}</span></button>`).join("");
    $$(".chip", wrap).forEach((b) => b.addEventListener("click", () => { state.entityType = b.dataset.etype; state.entityLimit = 24; renderEntityChips(); renderEntities(); }));
  }
  function filteredEntities() {
    const tokens = normAr(state.entityQuery).split(" ").filter(Boolean);
    let arr = entities.filter((e) => {
      if (state.entityType && e.type !== state.entityType) return false;
      if (!tokens.length) return true;
      const hay = entitySearchText.get(e.id) || "";
      return tokens.every((t) => hay.includes(t));
    });
    if (state.entitySort === "alpha") arr.sort((a, b) => a.name.localeCompare(b.name, "ar"));
    else if (state.entitySort === "page") arr.sort((a, b) => (a.firstPage || 99999) - (b.firstPage || 99999));
    else arr.sort((a, b) => b.mentions - a.mentions || a.name.localeCompare(b.name, "ar"));
    return arr;
  }
  function entityCardHtml(e) {
    const tone = toneOf(e), ti = taxInfo(e), si = sciInfo(e);
    const summary = cardByEid.get(e.id)?.summary || e.summary || "";
    return `<article class="entity-card" data-tone="${tone}" data-eid="${esc(e.id)}" tabindex="0" role="button" aria-label="فتح بطاقة ${esc(e.name)}">
      <div class="ec-media">
        ${e.img ? imgTag(e) : `<div class="ec-fallback">${emojiOf(e)}</div>`}
        <span class="ec-type">${emojiOf(e)} ${esc(e.typeLabel)}</span>
        ${ti ? `<span class="ec-check ${ti.verified ? "is-verified" : ""}" title="${esc(ti.label)}">${ti.verified ? "✓ متحقق" : "◐ " + esc(ti.label)}</span>` : ""}
      </div>
      <div class="ec-body">
        <h3>${esc(e.name)}</h3>
        <div class="ec-sci">${e.sci ? `<em>${esc(e.sci)}</em>` : `<span>${esc(e.typeLabel)}</span>`}${e.sciStatus ? `<span class="badge ${si[1]}">${esc(si[0])}</span>` : ""}</div>
        <div class="ec-kicker">${esc(e.catName || "")}</div>
        <p class="ec-summary">${esc(snippet(summary, 130)) || "—"}</p>
        <div class="ec-foot">
          <span class="m">💬 <b>${fmt(e.mentions)}</b> إشارة</span>
          <span class="m">📄 <b>${fmt(e.pages)}</b> صفحة${e.firstPage ? ` · ص ${esc(e.firstPage)}` : ""}</span>
        </div>
      </div>
    </article>`;
  }
  function renderEntities() {
    const all = filteredEntities();
    const shown = all.slice(0, state.entityLimit);
    const grid = $("#entityGrid");
    grid.innerHTML = shown.map(entityCardHtml).join("");
    $("#entityEmpty").hidden = all.length > 0;
    $("#entitiesCount").innerHTML = `عرض <b>${fmt(shown.length)}</b> من <b>${fmt(all.length)}</b> عنصراً`;
    const more = $("#entityMore");
    more.hidden = all.length <= shown.length;
    more.textContent = `عرض المزيد (${fmt(all.length - shown.length)} متبقٍ)`;
    $$(".entity-card", grid).forEach((card) => {
      card.addEventListener("click", () => openEntity(card.dataset.eid));
      card.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); openEntity(card.dataset.eid); }
      });
    });
  }
  $("#entitySearch").addEventListener("input", debounce((e) => { state.entityQuery = e.target.value; state.entityLimit = 24; renderEntities(); }, 120));
  $("#entitySort").addEventListener("change", (e) => { state.entitySort = e.target.value; state.entityLimit = 24; renderEntities(); });
  $("#entityMore").addEventListener("click", () => { state.entityLimit += 24; renderEntities(); });

  // ------------------------------------------------------------------ cards explorer
  function renderCardChips() {
    const wrap = $("#cardChips");
    const cats = D.meta.stats.cardsByCategory || [];
    const total = cards.length;
    wrap.innerHTML = `<button type="button" class="chip ${state.cardCat === "" ? "is-active" : ""}" data-ccat="">✦ الكل <span class="n">${fmt(total)}</span></button>` +
      cats.map((c) => `<button type="button" class="chip ${state.cardCat === c.name ? "is-active" : ""}" data-ccat="${esc(c.name)}">${esc(c.name)} <span class="n">${fmt(c.count)}</span></button>`).join("");
    $$(".chip", wrap).forEach((b) => b.addEventListener("click", () => { state.cardCat = b.dataset.ccat; state.cardLimit = 12; renderCardChips(); renderCards(); }));
  }
  function filteredCards() {
    let arr = cards.filter((c) => !state.cardCat || c.catName === state.cardCat);
    return arr;
  }
  function renderCards() {
    const all = filteredCards();
    const shown = all.slice(0, state.cardLimit);
    const grid = $("#cardGrid");
    grid.innerHTML = shown.map((c) => {
      const e = entById.get(c.eid);
      return `<article class="kcard" data-eid="${esc(c.eid)}" tabindex="0" role="button" aria-label="فتح عنصر ${esc(c.title)}">
        <div class="kcard-head"><span class="kcard-cat">${esc(c.catName || "بطاقة")}</span>${c.conf != null ? `<span class="badge badge-muted">ثقة الاستخراج ${(Math.round(c.conf * 100))}%</span>` : ""}</div>
        <h3>${esc(c.title)}</h3>
        <p class="kcard-quote">${esc(c.summary)}</p>
        <div class="kcard-foot">
          <span>📄 ${fmt(c.src?.length || 0)} مقطعاً مصدرياً · ص ${esc(e?.firstPage || "—")}</span>
          <span class="open-link">بطاقة العنصر ←</span>
        </div>
      </article>`;
    }).join("");
    $("#cardsCount").innerHTML = `عرض <b>${fmt(shown.length)}</b> من <b>${fmt(all.length)}</b> بطاقة`;
    const more = $("#cardMore");
    more.hidden = all.length <= shown.length;
    more.textContent = `عرض المزيد من البطاقات (${fmt(all.length - shown.length)} متبقية)`;
    $$(".kcard", grid).forEach((card) => {
      const open = () => openEntity(card.dataset.eid);
      card.addEventListener("click", open);
      card.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); open(); } });
    });
  }
  $("#cardMore").addEventListener("click", () => { state.cardLimit += 12; renderCards(); });

  // ------------------------------------------------------------------ chapters
  function renderChapters() {
    const grid = $("#chapterGrid");
    grid.innerHTML = chapters.map((c) => {
      const secNames = (c.sections || []).slice(0, 4).map((s) => s.title).join(" · ");
      return `<article class="chapter-card" data-chid="${esc(c.id)}" tabindex="0" role="button" aria-label="فتح فصل ${esc(c.title)}">
        <div class="chapter-num">${esc(c.num ?? "•")}</div>
        <div class="chapter-body">
          <h3>${esc(c.title)}</h3>
          <div class="chapter-meta"><span>📄 ص ${esc(c.start)}–${esc(c.end)}</span><span>🧩 <b>${fmt((c.sections || []).length)}</b> قسماً</span><span>📜 <b>${fmt(c.passages)}</b> مقطعاً</span></div>
          <div class="chapter-sections">${esc(secNames || "—")}</div>
        </div>
        <span class="go-arrow">←</span>
      </article>`;
    }).join("");
    $("#chaptersCount").innerHTML = `<b>${fmt(chapters.length)}</b> فصلاً · <b>${fmt(sections.length)}</b> قسماً · <b>${fmt(passages.length)}</b> مقطعاً`;
    $$(".chapter-card", grid).forEach((card) => {
      const open = () => openChapter(card.dataset.chid);
      card.addEventListener("click", open);
      card.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); open(); } });
    });
  }

  // ------------------------------------------------------------------ hadiths
  const hadithSearch = new Map(hadiths.map((h, i) => [i, normAr([h.text, h.narrator, h.ref, "ص " + h.pg].join(" "))]));
  function filteredHadiths() {
    const tokens = normAr(state.hadithQuery).split(" ").filter(Boolean);
    let arr = hadiths.map((h, i) => ({ h, i })).filter(({ i }) => tokens.every((t) => hadithSearch.get(i).includes(t)));
    if (state.hadithSort === "text") arr.sort((a, b) => a.h.text.localeCompare(b.h.text, "ar"));
    else arr.sort((a, b) => (a.h.pg || 0) - (b.h.pg || 0) || (a.h.id < b.h.id ? -1 : 1));
    return arr;
  }
  function renderHadiths() {
    const all = filteredHadiths();
    const shown = all.slice(0, state.hadithLimit);
    const list = $("#hadithList");
    list.innerHTML = shown.map(({ h }) => `<article class="hadith-card">
      <div class="hadith-top">
        <span class="page-pill">📄 ص ${esc(h.pg || "—")}</span>
        <span class="badge badge-warn">◌ تخريج غير متحقق</span>
        <span class="badge badge-muted">الحكم: غير محكوم</span>
        ${h.marker ? `<span class="page-pill">حاشية (${esc(h.marker)})</span>` : ""}
      </div>
      <div class="hadith-text">«${esc(h.text)}»</div>
      <div class="hadith-foot">
        ${h.narrator ? `<span>الراوي: <b>${esc(h.narrator)}</b></span>` : ""}
        ${h.ref ? `<span>المرجع المذكور: <b>${esc(h.ref)}</b></span>` : ""}
        <button class="link-btn" type="button" data-passage="${h.p}" data-pview="hadith">عرض المقطع كاملاً ←</button>
      </div>
    </article>`).join("");
    $("#hadithsCount").innerHTML = `عرض <b>${fmt(shown.length)}</b> من <b>${fmt(all.length)}</b> حديثاً · الإجمالي ${fmt(hadiths.length)}`;
    $("#hadithEmpty").hidden = all.length > 0;
    const more = $("#hadithMore"); more.hidden = all.length <= shown.length; more.textContent = `عرض المزيد من الأحاديث (${fmt(all.length - shown.length)} متبقٍ)`;
    $$("[data-passage]", list).forEach((b) => b.addEventListener("click", () => openPassage(Number(b.dataset.passage))));
  }
  $("#hadithSearch").addEventListener("input", debounce((e) => { state.hadithQuery = e.target.value; state.hadithLimit = 10; renderHadiths(); }, 130));
  $("#hadithSort").addEventListener("change", (e) => { state.hadithSort = e.target.value; state.hadithLimit = 10; renderHadiths(); });
  $("#hadithMore").addEventListener("click", () => { state.hadithLimit += 10; renderHadiths(); });

  // ------------------------------------------------------------------ quran
  const quranSearch = new Map(quran.map((q, i) => [i, normAr([q.text, q.surah, q.ref, q.sn ? `سورة ${q.sn}` : ""].join(" "))]));
  function filteredQuran() {
    const tokens = normAr(state.quranQuery).split(" ").filter(Boolean);
    return quran.map((q, i) => ({ q, i })).filter(({ i }) => tokens.every((t) => quranSearch.get(i).includes(t)));
  }
  function renderQuran() {
    const all = filteredQuran();
    const shown = all.slice(0, state.quranLimit);
    const grid = $("#quranList");
    grid.innerHTML = shown.map(({ q }) => `<article class="quran-card" data-passage="${q.p}" tabindex="0" role="button" aria-label="فتح مقطع المرجع القرآني">
      <div class="quran-text">﴿ ${esc(q.text)} ﴾</div>
      <div class="quran-foot">
        <span class="surah-badge">${q.surah ? esc(q.surah) : "مرجع قرآني"}${q.sn ? ` ${esc(q.sn)}` : ""}${q.ayah ? `:${esc(q.ayah)}` : ""}</span>
        <span>📄 ص ${esc(q.pg || "—")} ${q.ref ? `· ${esc(q.ref)}` : ""}</span>
      </div>
    </article>`).join("");
    $("#quranCount").innerHTML = `عرض <b>${fmt(shown.length)}</b> من <b>${fmt(all.length)}</b> مرجعاً`;
    $("#quranEmpty").hidden = all.length > 0;
    const more = $("#quranMore"); more.hidden = all.length <= shown.length; more.textContent = `عرض المزيد (${fmt(all.length - shown.length)} متبقٍ)`;
    $$(".quran-card", grid).forEach((card) => {
      const p = Number(card.dataset.passage);
      card.addEventListener("click", () => openPassage(p));
      card.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); openPassage(p); } });
    });
  }
  $("#quranSearch").addEventListener("input", debounce((e) => { state.quranQuery = e.target.value; state.quranLimit = 12; renderQuran(); }, 130));
  $("#quranMore").addEventListener("click", () => { state.quranLimit += 12; renderQuran(); });

  // ------------------------------------------------------------------ knowledge (claims / safety / recipes)
  const claimSearch = new Map(claims.map((c, i) => [i, normAr([c.x, c.a, c.ctx, claimLabels[c.t] || c.t, "ص " + c.pg].join(" "))]));
  let claimByIdx = new Map();
  function renderClaimChips() {
    const wrap = $("#claimChips");
    const rows = [{ t: "", label: "الكل", count: claims.length }].concat(
      (D.meta.stats.claimsByType || []).map((t) => ({ t: t.type, label: t.label, count: t.count }))
    );
    wrap.innerHTML = rows.map((r) => `<button type="button" class="chip ${state.claimType === r.t ? "is-active" : ""}" data-ctype="${esc(r.t)}">${esc(r.label)} <span class="n">${fmt(r.count)}</span></button>`).join("");
    $$(".chip", wrap).forEach((b) => b.addEventListener("click", () => { state.claimType = b.dataset.ctype; state.claimLimit = 15; renderClaimChips(); renderClaims(); }));
  }
  function renderClaims() {
    const tokens = normAr(state.claimQuery).split(" ").filter(Boolean);
    let arr = claims.map((c, i) => ({ c, i })).filter(({ c, i }) => {
      if (state.claimType && c.t !== state.claimType) return false;
      if (!tokens.length) return true;
      const hay = claimSearch.get(i);
      return tokens.every((t) => hay.includes(t));
    });
    const shown = arr.slice(0, state.claimLimit);
    const list = $("#claimList");
    list.innerHTML = shown.map(({ c, i }) => {
      const eTags = (c.e || []).map((ix) => {
        const e = entities[ix];
        return e ? `<button type="button" class="e-tag" data-ceid="${esc(e.id)}">${emojiOf(e)} ${esc(e.name)}</button>` : "";
      }).join("");
      const typeLabel = claimLabels[c.t] || c.t;
      const tone = claimTone[c.t] || "slate";
      const long = (c.x || "").length > 190;
      return `<article class="claim-card" data-tone="${tone}">
        <div class="claim-top">
          <span class="badge" data-tone="${tone}" style="background:var(--tone-soft);color:var(--tone)">${esc(typeLabel)}</span>
          <span class="page-pill">📄 ص ${esc(c.pg || "—")}</span>
          ${c.cf != null && c.cf < 0.6 ? `<span class="badge badge-warn">ثقة تصنيف منخفضة ${Math.round(c.cf * 100)}%</span>` : ""}
          ${c.a ? `<span class="page-pill">القائل: ${esc(snippet(c.a, 42))}</span>` : ""}
        </div>
        <div class="claim-text ${long ? "is-clamped" : ""}" data-claim-toggle="${i}" title="اضغط للتوسيع/الطي">${esc(c.x)}</div>
        ${c.ctx ? `<div class="claim-ctx">السياق: ${esc(snippet(c.ctx, 110))}</div>` : ""}
        ${c.s ? `<div class="notice notice-amber" style="margin:0;padding:.55rem .7rem;font-size:.8rem"><span class="notice-ico">⚠️</span><div>${esc(c.s)}</div></div>` : ""}
        <div class="claim-foot">
          ${c.p >= 0 ? `<button class="link-btn" type="button" data-passage="${c.p}">المقطع والسياق ←</button>` : ""}
          ${eTags ? `<span>العناصر:</span>${eTags}` : ""}
        </div>
      </article>`;
    }).join("");
    $("#claimEmpty").hidden = arr.length > 0;
    $("#claimMore").hidden = arr.length <= shown.length;
    $("#claimMore").textContent = `عرض المزيد من الادعاءات (${fmt(arr.length - shown.length)} متبقٍ)`;
    $("#tabClaims").textContent = fmt(arr.length);
    $("#knowledgeCount").innerHTML = `<b>${fmt(claims.length)}</b> ادعاءً · <b>${fmt(safety.length)}</b> ملاحظة سلامة · <b>${fmt(recipes.length)}</b> وصفة/رقية`;
    $$("[data-ceid]", list).forEach((b) => b.addEventListener("click", (ev) => { ev.stopPropagation(); openEntity(b.dataset.ceid); }));
    $$("[data-passage]", list).forEach((b) => b.addEventListener("click", () => openPassage(Number(b.dataset.passage))));
    $$("[data-claim-toggle]", list).forEach((el) => el.addEventListener("click", () => {
      el.classList.toggle("is-clamped"); el.classList.toggle("is-open");
    }));
    $$(".e-tag", list).forEach((b) => b.addEventListener("click", () => openEntity(b.dataset.ceid)));
  }
  $("#claimSearch").addEventListener("input", debounce((e) => { state.claimQuery = e.target.value; state.claimLimit = 15; renderClaims(); }, 130));
  $("#claimMore").addEventListener("click", () => { state.claimLimit += 15; renderClaims(); });

  function renderSafety() {
    const tokens = normAr(state.safetyQuery).split(" ").filter(Boolean);
    const arr = [];
    safety.forEach((s, i) => {
      if (state.safetySource && s.src !== state.safetySource) return;
      if (!tokens.length) { arr.push({ s, i }); return; }
      const hay = normAr([s.text, s.eid, s.type, s.src, "ص " + s.pg].join(" "));
      if (tokens.every((t) => hay.includes(t))) arr.push({ s, i });
    });
    const shown = arr.slice(0, state.safetyLimit);
    const list = $("#safetyList");
    list.innerHTML = shown.map(({ s }) => {
      const modern = s.src === "project_curation";
      const e = s.eid ? entById.get(s.eid) : null;
      return `<article class="safety-card ${modern ? "is-modern" : ""}">
        <span class="s-ico">${modern ? "🚨" : "⚠️"}</span>
        <div class="safety-body">
          <div class="safety-text">${esc(s.text)}</div>
          <div class="safety-meta">
            <span class="badge ${modern ? "badge-danger" : "badge-warn"}">${modern ? "تنبيه سلامة حديث (إعداد المشروع)" : "إشارة تحذير/ضرر من نص الكتاب"}</span>
            <span class="page-pill">📄 ص ${esc(s.pg || "—")}</span>
            <span class="page-pill">حالة الدليل الحديث: ${esc(s.modern || "not_reviewed")}</span>
            ${e ? `<button class="link-btn" type="button" data-seid="${esc(e.id)}">${emojiOf(e)} ${esc(e.name)} ←</button>` : ""}
            ${s.p >= 0 ? `<button class="link-btn" type="button" data-spassage="${s.p}">المقطع ←</button>` : ""}
          </div>
        </div>
      </article>`;
    }).join("");
    $("#safetyEmpty").hidden = arr.length > 0;
    $("#safetyMore").hidden = arr.length <= shown.length;
    $("#safetyMore").textContent = `عرض المزيد من الملاحظات (${fmt(arr.length - shown.length)} متبقية)`;
    $("#tabSafety").textContent = fmt(arr.length);
    $$("[data-seid]", list).forEach((b) => b.addEventListener("click", () => openEntity(b.dataset.seid)));
    $$("[data-spassage]", list).forEach((b) => b.addEventListener("click", () => openPassage(Number(b.dataset.spassage))));
  }
  $("#safetySearch").addEventListener("input", debounce((e) => { state.safetyQuery = e.target.value; state.safetyLimit = 15; renderSafety(); }, 130));
  $("#safetySource").addEventListener("change", (e) => { state.safetySource = e.target.value; state.safetyLimit = 15; renderSafety(); });
  $("#safetyMore").addEventListener("click", () => { state.safetyLimit += 15; renderSafety(); });

  function renderRecipes() {
    const grid = $("#recipeGrid");
    grid.innerHTML = recipes.map((r) => {
      const ing = (r.ings || []).map((eid) => {
        const e = entById.get(eid); if (!e) return "";
        return `<button type="button" class="r-chip" data-reid="${esc(eid)}">${emojiOf(e)} ${esc(e.name)}</button>`;
      }).join("");
      return `<article class="recipe-card" data-rid="${esc(r.id)}">
        <div class="recipe-top">
          <span class="badge badge-gold">${esc(r.kindLabel || r.kind)}</span>
          <span class="page-pill">📄 ص ${esc(r.pg || "—")}</span>
          <span class="badge badge-warn">وصفة مرشحة آلياً — تحتاج مراجعة</span>
        </div>
        <p class="recipe-text">${esc(r.text)}</p>
        ${r.qty?.length ? `<div class="recipe-chips">${r.qty.slice(0, 8).map((q) => `<span class="r-chip" style="cursor:default">${esc(q)}</span>`).join("")}</div>` : ""}
        ${ing ? `<div class="recipe-chips">${ing}</div>` : ""}
        <p class="recipe-note">${esc(r.methodNote || r.form || "")}${r.flag ? ` · <code>${esc(r.flag)}</code>` : ""}</p>
      </article>`;
    }).join("");
    $("#tabRecipes").textContent = fmt(recipes.length);
    $$(".recipe-text", grid).forEach((el) => el.addEventListener("click", () => el.closest(".recipe-card").classList.toggle("is-open")));
    $$("[data-reid]", grid).forEach((b) => b.addEventListener("click", () => openEntity(b.dataset.reid)));
  }
  // knowledge tabs
  function showKnowledgeTab(tab) {
    state.tab = tab;
    $$("#knowledgeTabs .tab").forEach((b) => {
      const on = b.dataset.tab === tab;
      b.classList.toggle("is-active", on); b.setAttribute("aria-selected", String(on));
    });
    $$(".tab-panel", $("#knowledge")).forEach((p) => { p.hidden = p.dataset.panel !== tab; });
  }
  $$("#knowledgeTabs .tab").forEach((b) => b.addEventListener("click", () => showKnowledgeTab(b.dataset.tab)));

  // ------------------------------------------------------------------ entity modal
  let lastEntityOpen = null;
  function infoBox(label, value, mono = false) {
    if (value == null || value === "") return "";
    return `<div class="info-box"><small>${esc(label)}</small><b class="${mono ? "mono" : ""}">${esc(value)}</b></div>`;
  }
  function entityModalHtml(e) {
    const c = cardByEid.get(e.id);
    const tone = toneOf(e), ti = taxInfo(e), si = sciInfo(e);
    const mList = mentionsById[e.id] || [];
    const rels = (e.related || []).filter(([id]) => entById.has(id));
    const sList = (safetyByEntity[e.id] || []).map((i) => safety[i]).filter(Boolean);
    const img = e.img;
    const tax = e.tax;
    const metaBits = [];
    metaBits.push(`<span class="badge" data-tone="${tone}" style="background:var(--tone-soft);color:var(--tone)">${emojiOf(e)} ${esc(e.typeLabel)}</span>`);
    if (e.catName) metaBits.push(`<span class="badge badge-muted">${esc(e.catName)}</span>`);
    if (e.sciStatus) metaBits.push(`<span class="badge ${si[1]}">${esc(si[0])}</span>`);
    if (ti) metaBits.push(`<span class="badge ${ti.cls}">✓ ${esc(ti.label)}</span>`);
    const taxLinks = [];
    if (tax?.gbif?.url) taxLinks.push(`<a class="ext-link" href="${esc(safeUrl(tax.gbif.url))}" target="_blank" rel="noopener">GBIF ${esc(tax.gbif.key)} ↗</a>`);
    if (tax?.inat?.url) taxLinks.push(`<a class="ext-link" href="${esc(safeUrl(tax.inat.url))}" target="_blank" rel="noopener">iNaturalist ${esc(tax.inat.id)} ↗</a>`);
    if (tax?.pubchem?.url) taxLinks.push(`<a class="ext-link" href="${esc(safeUrl(tax.pubchem.url))}" target="_blank" rel="noopener">PubChem CID ${esc(tax.pubchem.cid)} ↗</a>`);
    if (tax?.url && tax.status !== "verified_chemical_identity") taxLinks.push(`<a class="ext-link" href="${esc(safeUrl(tax.url))}" target="_blank" rel="noopener">صفحة المصدر ↗</a>`);

    let taxBlock = "";
    if (tax) {
      const boxes = [
        infoBox("الاسم العلمي الخام", e.sci, true),
        infoBox("الاسم المقبول / المتحقق", tax.accepted, true),
        infoBox("الرتبة", tax.rank === "MULTI" ? "عدة مرشحين" : tax.rank, true),
        infoBox("العائلة", tax.family, true),
        infoBox("المملكة", tax.kingdom, true),
        tax.gbif ? infoBox("GBIF", `مفتاح ${tax.gbif.key} · ${tax.gbif.match || "—"} · ${tax.gbif.status || "—"}${tax.gbif.confidence != null ? " · ثقة " + tax.gbif.confidence : ""}`, true) : "",
        tax.inat ? infoBox("iNaturalist", `${tax.inat.name || "—"} · ${tax.inat.rank || "—"} · ${tax.inat.active ? "نشط" : "غير نشط"}${tax.inat.id ? " · #" + tax.inat.id : ""}`, true) : "",
        tax.pubchem ? infoBox("PubChem", `${tax.pubchem.formula || "—"} · ${tax.pubchem.mw || "—"}`, true) : "",
      ].join("");
      taxBlock = `<div class="info-grid">${boxes}</div>
        ${taxLinks.length ? `<div class="em-links">${taxLinks.join("")}</div>` : ""}
        ${tax.notes ? `<div class="info-note">${esc(tax.notes)}</div>` : ""}
        ${e.identNote ? `<div class="info-note">💡 <b>ملاحظة التعريف التاريخي:</b> ${esc(e.identNote)}</div>` : ""}`;
    } else {
      taxBlock = `<div class="info-note">لا يوجد اسم علمي/كيميائي مسجل لهذا العنصر في المعجم (عنصر وصفي أو طريقة علاج أو عَلَم أو كتاب)؛ لذلك لا ينطبق عليه جدول التحقق التصنيفي.${e.identNote ? " " + esc(e.identNote) : ""}</div>`;
    }

    const mentionCards = mList.map(([pidx, pg, alias]) => {
      const p = passages[pidx]; if (!p) return "";
      const meta = passageMetaCache[pidx] || {};
      return `<div class="mention-card">
        <div class="mention-top">
          <span class="page-pill">📄 ص ${esc(pg || p.pg)}</span>
          ${meta.sec ? `<span class="page-pill">${esc(meta.sec)}</span>` : meta.ch ? `<span class="page-pill">${esc(meta.ch)}</span>` : ""}
          ${alias ? `<span class="badge badge-muted">اللفظ: ${esc(alias)}</span>` : ""}
          <button type="button" class="link-btn" data-mpassage="${pidx}">السياق الكامل ←</button>
        </div>
        <div class="mention-text">${highlightAlias(p.text, alias)}</div>
      </div>`;
    });
    const mentionsHtml = mentionCards.length
      ? `<div class="list-stack" style="max-width:none" data-mentions>${mentionCards.map((h, i) => i < 4 ? h : h.replace('class="mention-card"', 'class="mention-card" data-more hidden')).join("")}</div>
         ${mentionCards.length > 4 ? `<div class="detail-more"><button type="button" class="btn btn-soft btn-sm" data-more-mentions>عرض كل المقاطع (${fmt(mentionCards.length)})</button></div>` : ""}`
      : `<div class="empty-mini">لم تُرصد إشارات لهذا العنصر في المقاطع العامة.</div>`;

    const relHtml = rels.length ? `<div class="rel-grid">${rels.map(([rid, w, cnt]) => {
      const re = entById.get(rid); if (!re) return "";
      return `<button type="button" class="rel-chip" data-rel="${esc(rid)}">${re.img ? `<img src="${esc(re.img.file)}" alt="" loading="lazy">` : `<span>${emojiOf(re)}</span>`}<span>${esc(re.name)}</span><span class="w">${fmt(w)}</span></button>`;
    }).join("")}</div>` : `<div class="empty-mini">لا توجد علاقات تلازم مسجلة ضمن الشبكة.</div>`;

    const safetyHtml = sList.length ? sList.map((s) => `<div class="safety-mini ${s.src === "project_curation" ? "is-modern" : ""}">
        <span>${s.src === "project_curation" ? "🚨" : "⚠️"}</span>
        <div><div>${esc(s.text)}</div><div class="safety-meta" style="margin-top:.25rem"><span class="badge ${s.src === "project_curation" ? "badge-danger" : "badge-warn"}">${s.src === "project_curation" ? "تنبيه حديث (إعداد المشروع)" : "من نص الكتاب"}</span><span class="page-pill">ص ${esc(s.pg || "—")}</span><span class="page-pill">${esc(s.modern || "not_reviewed")}</span></div></div>
      </div>`).join("") : `<div class="empty-mini">لا توجد ملاحظات سلامة مرتبطة بهذا العنصر في القاعدة.</div>`;

    const summaryText = c?.summary || e.summary || "";
    return `
      <div class="em-hero" data-tone="${tone}">
        <div class="em-photo">
          ${img ? `<img src="${esc(img.file)}" alt="صورة توضيحية للعنصر ${esc(e.name)}">` : `<div class="em-photo-fallback">${emojiOf(e)}</div>`}
          ${img ? `<div class="em-photo-credit">📷 ${esc(img.author)} · ${esc(img.license)} · <a href="${esc(safeUrl(img.pageUrl))}" target="_blank" rel="noopener">صفحة الملف</a>${img.licenseUrl ? ` · <a href="${esc(safeUrl(img.licenseUrl))}" target="_blank" rel="noopener">الترخيص</a>` : ""}</div>` : ""}
        </div>
        <div class="em-info">
          <div class="em-badges">${metaBits.join("")}</div>
          <h2 id="entityTitle">${esc(e.name)}</h2>
          ${e.sci ? `<div class="em-sci"><em>${esc(e.sci)}</em>${ti ? ` <span class="badge ${ti.cls}">${esc(ti.label)}</span>` : ""}</div>` : ""}
          ${e.aliases?.length ? `<div class="em-aliases">${e.aliases.slice(0, 12).map((a) => `<span class="alias">${esc(a)}</span>`).join("")}</div>` : ""}
          <div class="em-stats">
            <span class="em-stat">💬 <b>${fmt(e.mentions)}</b> إشارة</span>
            <span class="em-stat">📜 <b>${fmt(e.pCount)}</b> مقطعاً</span>
            <span class="em-stat">📄 <b>${fmt(e.pages)}</b> صفحة</span>
            ${e.firstPage ? `<span class="em-stat">أول ظهور: ص <b>${esc(e.firstPage)}</b></span>` : ""}
            ${c?.conf != null ? `<span class="em-stat">ثقة البطاقة: <b>${Math.round(c.conf * 100)}%</b></span>` : ""}
          </div>
          <div class="em-actions">
            <button type="button" class="btn btn-soft btn-sm" data-copy-entity="${esc(e.id)}">🔗 نسخ رابط العنصر</button>
            ${img ? `<button type="button" class="btn btn-soft btn-sm" data-copy-credit="${esc(e.id)}">© نسخ نسبة الصورة</button>` : ""}
          </div>
        </div>
      </div>
      <div class="em-body">
        ${summaryText ? `<section class="em-block">
          <h4 class="em-block-title">الخلاصة الاقتباسية من الكتاب</h4>
          <div class="em-summary"><div class="q">${esc(summaryText)}</div>
            <div class="src">${c ? `<span class="badge badge-brand">بطاقة ${esc(c.id)}</span><span class="badge badge-muted">استخراج حرفي غير مراجع بشرياً</span>${(c.src || []).map((pi) => `<button type="button" class="link-btn" data-mpassage="${pi}">ص ${esc(passages[pi]?.pg ?? "—")} ←</button>`).join("")}` : ""}</div>
          </div>
        </section>` : ""}
        <section class="em-block">
          <h4 class="em-block-title">التعريف والتحقق العلمي</h4>
          <div class="info-note">🔬 <b>ماذا يعني «متحقق»؟</b> يثبت وجود الاسم اللاتيني/الكيميائي وحالته في قواعد خارجية مفتوحة (GBIF + iNaturalist + PubChem). أما أن الاسم العربي التاريخي في الكتاب يعادل هذا النوع بعينه فهو تقدير المشروع: <b>${esc(si[0] || "—")}</b>.${tax?.at ? ` تاريخ التحقق: ${esc(String(tax.at).slice(0, 10))}.` : ""}</div>
          ${taxBlock}
        </section>
        <section class="em-block">
          <h4 class="em-block-title">في الكتاب — ${fmt(mList.length)} إشارة ضمن ${fmt(e.pCount)} مقطعاً</h4>
          ${mentionsHtml}
        </section>
        <section class="em-block">
          <h4 class="em-block-title">علاقات التلازم (${fmt(rels.length)} علاقة أقوى)</h4>
          ${relHtml}
        </section>
        <section class="em-block">
          <h4 class="em-block-title">ملاحظات السلامة (${fmt(sList.length)})</h4>
          ${safetyHtml}
        </section>
      </div>`;
  }
  function openEntity(eid, opts = {}) {
    const e = entById.get(eid);
    if (!e) return;
    lastEntityOpen = eid;
    const body = $("#entityModalBody");
    body.innerHTML = entityModalHtml(e);
    openOverlay("entityModal");
    const dlg = body.closest(".entity-dialog");
    if (dlg) dlg.scrollTop = 0;
    // wire modal actions
    $$("[data-mpassage]", body).forEach((b) => b.addEventListener("click", () => openPassage(Number(b.dataset.mpassage))));
    $$("[data-rel]", body).forEach((b) => b.addEventListener("click", () => openEntity(b.dataset.rel)));
    const moreBtn = $("[data-more-mentions]", body);
    if (moreBtn) moreBtn.addEventListener("click", () => {
      $$("[data-more]", body).forEach((el) => { el.hidden = false; });
      moreBtn.parentElement.hidden = true;
    });
    const copyBtn = $("[data-copy-entity]", body);
    if (copyBtn) copyBtn.addEventListener("click", () => {
      const url = location.href.split("#")[0] + "#entity=" + encodeURIComponent(eid);
      copyText(url, "تم نسخ رابط العنصر");
      try { history.replaceState(null, "", "#entity=" + encodeURIComponent(eid)); } catch { /* file:// may disallow */ }
    });
    const creditBtn = $("[data-copy-credit]", body);
    if (creditBtn) creditBtn.addEventListener("click", () => {
      const im = e.img; if (!im) return;
      copyText(`${im.credit} | ${im.license} | ${im.pageUrl}`, "تم نسخ نسبة الصورة");
    });
  }
  function openPassage(pidx, highlight) {
    if (!Number.isFinite(pidx) || pidx < 0) { toast("لا يوجد مقطع مرتبط"); return; }
    const p = passages[pidx]; if (!p) return;
    const meta = passageMetaCache[pidx] || {};
    const hs = (hadithsByPassage.get(pidx) || []).map((i) => hadiths[i]);
    const qs = (quranByPassage.get(pidx) || []).map((i) => quran[i]);
    const cs = (claimsByPassage.get(pidx) || []).map((i) => claims[i]);
    const ss = safety.map((s, i) => ({ s, i })).filter(({ s }) => s.p === pidx);
    const rc = recipes.filter((r) => r.p === pidx);
    let html = `<div class="detail-head">
      <span class="kicker">مقطع من المتن · ${esc(p.id)}</span>
      <h2 id="detailTitle">صفحة ${esc(p.pg)} — ${esc(meta.sec || meta.ch || "من الكتاب")}</h2>
      <p>${meta.ch && meta.sec ? `الفصل: ${esc(meta.ch)} · ` : ""}${p.sec ? `القسم: ${esc(meta.sec || "")}` : ""} ${p.ch ? `· الفصل: ${esc(meta.ch || "")}` : ""}</p>
    </div>
    <div class="detail-body">
      <div class="q-block">${esc(p.text)}</div>`;
    if (hs.length) html += `<section><h4 class="section-kicker">أحاديث مستخرجة من المقطع (${hs.length})</h4>${hs.map((h) => `<div class="hadith-card" style="margin-top:.55rem"><div class="hadith-top"><span class="page-pill">📄 ص ${esc(h.pg)}</span><span class="badge badge-warn">تخريج غير متحقق</span></div><div class="hadith-text">«${esc(h.text)}»</div><div class="hadith-foot">${h.narrator ? `الراوي: <b>${esc(h.narrator)}</b>` : ""} ${h.ref ? `· المرجع: <b>${esc(h.ref)}</b>` : ""}</div></div>`).join("")}</section>`;
    if (qs.length) html += `<section><h4 class="section-kicker">مراجع قرآنية (${qs.length})</h4>${qs.map((q) => `<div class="quran-card" style="margin-top:.55rem;cursor:default"><div class="quran-text">﴿ ${esc(q.text)} ﴾</div><div class="quran-foot"><span class="surah-badge">${esc(q.surah || "مرجع")}${q.sn ? ` ${esc(q.sn)}` : ""}${q.ayah ? `:${esc(q.ayah)}` : ""}</span><span>${esc(q.ref || "")}</span></div></div>`).join("")}</section>`;
    if (cs.length) html += `<section><h4 class="section-kicker">جمل مصنّفة في المقطع (${cs.length})</h4><div class="list-stack" style="max-width:none">${cs.slice(0, 8).map((c) => `<div class="claim-card" data-tone="${claimTone[c.t] || "slate"}"><div class="claim-top"><span class="badge" data-tone="${claimTone[c.t] || "slate"}" style="background:var(--tone-soft);color:var(--tone)">${esc(claimLabels[c.t] || c.t)}</span>${c.a ? `<span class="page-pill">${esc(snippet(c.a, 36))}</span>` : ""}</div><div class="claim-text" style="font-size:1rem;line-height:1.9">${esc(c.x)}</div>${c.s ? `<div class="notice notice-amber" style="margin:0;padding:.5rem .65rem;font-size:.78rem"><span class="notice-ico">⚠️</span><div>${esc(c.s)}</div></div>` : ""}</div>`).join("")}</div></section>`;
    if (ss.length) html += `<section><h4 class="section-kicker">ملاحظات السلامة (${ss.length})</h4><div class="list-stack" style="max-width:none">${ss.map(({ s }) => `<div class="safety-card ${s.src === "project_curation" ? "is-modern" : ""}"><span class="s-ico">${s.src === "project_curation" ? "🚨" : "⚠️"}</span><div class="safety-body"><div class="safety-text">${esc(s.text)}</div><div class="safety-meta"><span class="badge ${s.src === "project_curation" ? "badge-danger" : "badge-warn"}">${s.src === "project_curation" ? "تنبيه حديث (إعداد المشروع)" : "من نص الكتاب"}</span></div></div></div>`).join("")}</div></section>`;
    if (rc.length) html += `<section><h4 class="section-kicker">وصفات/رقى مرشحة (${rc.length})</h4>${rc.map((r) => `<div class="recipe-card" style="margin-top:.55rem"><div class="recipe-top"><span class="badge badge-gold">${esc(r.kindLabel || r.kind)}</span><span class="badge badge-warn">مرشحة آلياً</span></div><div class="recipe-text" style="display:block">${esc(r.text)}</div></div>`).join("")}</section>`;
    html += `<div class="detail-more"><button type="button" class="btn btn-soft btn-sm" data-copy-passage="${esc(p.id)}">نسخ معرّف المقطع</button></div></div>`;
    $("#detailModalBody").innerHTML = html;
    openOverlay("detailModal");
    const dlg = $("#detailModalBody").closest(".detail-dialog"); if (dlg) dlg.scrollTop = 0;
    const cb = $("[data-copy-passage]", $("#detailModalBody"));
    if (cb) cb.addEventListener("click", () => copyText(p.id, "تم نسخ معرّف المقطع"));
  }

  // ------------------------------------------------------------------ chapter modal
  function openChapter(chid) {
    const ch = chapterById.get(chid); if (!ch) return;
    const pArr = passages.map((p, i) => ({ p, i })).filter(({ p }) => p.ch === chid);
    let html = `<div class="detail-head">
      <span class="kicker">فصل ${esc(ch.num ?? "")} · القسم ${esc(ch.id)}</span>
      <h2 id="detailTitle">${esc(ch.title)}</h2>
      <p>صفحات ${esc(ch.start)}–${esc(ch.end)} · ${fmt((ch.sections || []).length)} قسماً · ${fmt(ch.passages)} مقطعاً${ch.verified ? " · العنوان متحقق في OCR" : " · العنوان غير متحقق"}</p>
    </div><div class="detail-body">`;
    if (!pArr.length) html += `<div class="empty-mini">لا توجد مقاطع مرتبطة بهذا الفصل في النطاق العام.</div>`;
    let currentSec = "__init__";
    let shownCount = 0;
    const parts = [];
    pArr.forEach(({ p, i }) => {
      const s = p.sec ? sectionById.get(p.sec) : null;
      const secId = s?.id || "";
      if (secId !== currentSec) {
        currentSec = secId;
        parts.push(`<h3 class="chapter-section-title">${esc(s ? s.title : "مقاطع الفصل")} <small>${s ? `ص ${esc(s.start)}–${esc(s.end)}` : ""}</small></h3>`);
      }
      const hidden = shownCount >= 8 ? " hidden data-pmore" : "";
      shownCount += 1;
      parts.push(`<div class="chapter-passage"${hidden}><div class="meta"><span class="page-pill">📄 ص ${esc(p.pg)}</span><span class="page-pill">${esc(p.id)}</span><button type="button" class="link-btn" data-cpassage="${i}">فتح في نافذة ←</button></div><div class="text">${esc(p.text)}</div></div>`);
    });
    html += parts.join("");
    if (shownCount > 8) html += `<div class="detail-more"><button type="button" class="btn btn-soft btn-sm" data-ch-more>عرض كل مقاطع الفصل (${fmt(shownCount)})</button></div>`;
    html += `</div>`;
    $("#detailModalBody").innerHTML = html;
    openOverlay("detailModal");
    const dlg = $("#detailModalBody").closest(".detail-dialog"); if (dlg) dlg.scrollTop = 0;
    $$("[data-cpassage]", $("#detailModalBody")).forEach((b) => b.addEventListener("click", () => openPassage(Number(b.dataset.cpassage))));
    const more = $("[data-ch-more]", $("#detailModalBody"));
    if (more) more.addEventListener("click", () => { $$("[data-pmore]", $("#detailModalBody")).forEach((el) => { el.hidden = false; }); more.parentElement.hidden = true; });
  }

  // ------------------------------------------------------------------ global search
  let searchIndex = null;
  function buildSearchIndex() {
    const idx = [];
    entities.forEach((e) => {
      idx.push({
        kind: "entity", id: e.id, eid: e.id, title: e.name,
        sub: `${emojiOf(e)} ${e.typeLabel}${e.catName ? " · " + e.catName : ""}${e.sci ? " · " + e.sci : ""}`,
        text: entitySearchText.get(e.id) || "", img: e.img?.file || "", score: 1 + Math.min(e.mentions, 400) / 400,
      });
    });
    cards.forEach((c) => {
      idx.push({
        kind: "card", id: c.id, eid: c.eid, pidx: c.src?.[0] ?? -1, title: c.title,
        sub: `بطاقة اقتباسية · ${c.catName || ""}`, text: normAr([c.title, c.catName, c.summary].join(" ")),
        img: entById.get(c.eid)?.img?.file || "", score: 0.9,
      });
    });
    hadiths.forEach((h, i) => {
      idx.push({
        kind: "hadith", id: h.id, pidx: h.p, title: `حديث نبوي — ص ${h.pg || "—"}`,
        sub: snippet(h.text, 120), text: hadithSearch.get(i),
        snippet: h.text, score: 0.8,
      });
    });
    quran.forEach((q, i) => {
      idx.push({
        kind: "quran", id: q.id, pidx: q.p, title: `${q.surah || "مرجع قرآني"}${q.sn ? " " + q.sn : ""}${q.ayah ? ":" + q.ayah : ""}`,
        sub: snippet(q.text, 130), text: quranSearch.get(i),
        snippet: q.text, score: 0.75,
      });
    });
    claims.forEach((c, i) => {
      idx.push({
        kind: "claim", id: "claim-" + i, pidx: c.p, title: `${claimLabels[c.t] || c.t} — ص ${c.pg || "—"}`,
        sub: snippet(c.x, 130), text: claimSearch.get(i),
        snippet: c.x, score: 0.6,
      });
    });
    recipes.forEach((r, i) => {
      idx.push({
        kind: "recipe", id: r.id, pidx: r.p, title: `${r.kindLabel || "وصفة"} — ص ${r.pg || "—"}`,
        sub: snippet(r.text, 130), text: normAr([r.text, r.kindLabel, r.methodNote, r.form].join(" ")),
        snippet: r.text, score: 0.7,
      });
    });
    return idx;
  }
  const SEARCH_GROUPS = [
    ["entity", "العناصر", "🌿"], ["card", "البطاقات", "🧠"], ["hadith", "الأحاديث", "📜"],
    ["quran", "المراجع القرآنية", "📖"], ["claim", "الادعاءات", "💬"], ["recipe", "الوصفات", "🧪"],
  ];
  const searchState = { q: "", filter: "all" };
  function renderSearch() {
    const box = $("#searchResults");
    const q = searchState.q.trim();
    const tokens = normAr(q).split(" ").filter(Boolean);
    if (!tokens.length) {
      box.innerHTML = `<div class="search-hint"><p>اكتب كلمة للبحث الفوري في كل الموسوعة — البحث يتجاهل التشكيل والهمزات والتاء المربوطة.</p>
        <div class="search-suggest">${["الحبة السوداء", "الحجامة", "العسل", "التلبينة", "الحمى", "السواك", "القسط", "الصبر"].map((x) => `<button type="button" data-q="${x}">${x}</button>`).join("")}</div></div>`;
      $$("[data-q]", box).forEach((b) => b.addEventListener("click", () => { $("#globalSearchInput").value = b.dataset.q; searchState.q = b.dataset.q; renderSearch(); }));
      return;
    }
    if (!searchIndex) searchIndex = buildSearchIndex();
    const kinds = searchState.filter === "all" ? SEARCH_GROUPS.map((g) => g[0]) : [searchState.filter];
    let total = 0;
    const groups = [];
    kinds.forEach((kind) => {
      const hits = [];
      for (const it of searchIndex) {
        if (it.kind !== kind) continue;
        if (!tokens.every((t) => it.text.includes(t))) continue;
        let sc = it.score;
        const first = tokens[0];
        if (normAr(it.title).startsWith(first)) sc += 2;
        else if (normAr(it.title).includes(first)) sc += 1;
        hits.push([sc, it]);
      }
      hits.sort((a, b) => b[0] - a[0]);
      total += hits.length;
      const limit = searchState.filter === "all" ? 5 : 40;
      if (hits.length) groups.push({ kind, hits: hits.slice(0, limit), totalKinds: hits.length });
    });
    if (!total) { box.innerHTML = `<div class="sr-empty">لا توجد نتائج مطابقة لـ «${esc(q)}». جرّب كلمة أقصر أو ابحث بمرادف.</div>`; return; }
    box.innerHTML = `<div class="sr-summary" style="padding:.35rem .65rem .55rem;font-size:.78rem;color:var(--muted)">عدد النتائج: <b>${fmt(total)}</b>${searchState.filter === "all" ? " (تظهر أفضل النتائج لكل نوع)" : ""}</div>` +
      groups.map((g) => {
        const meta = SEARCH_GROUPS.find((x) => x[0] === g.kind);
        return `<div class="sr-group"><div class="sr-group-title">${meta[2]} ${meta[1]} <span style="color:var(--muted);font-weight:400">(${fmt(g.totalKinds)})</span></div>` +
          g.hits.map(([, it]) => `<button type="button" class="sr-item" data-skind="${it.kind}" data-sid="${esc(it.id)}" data-seid="${esc(it.eid || "")}" data-spidx="${it.pidx ?? -1}">
            <span class="sr-ico">${it.img ? `<img src="${esc(it.img)}" alt="" loading="lazy">` : (meta[2] || "•")}</span>
            <span class="sr-main"><span class="sr-title">${esc(it.title)}</span><span class="sr-snip">${esc(it.sub)}</span></span>
          </button>`).join("") + `</div>`;
      }).join("");
    $$(".sr-item", box).forEach((b) => b.addEventListener("click", () => {
      const kind = b.dataset.skind;
      closeOverlay("searchModal");
      if (kind === "entity") openEntity(b.dataset.seid);
      else if (kind === "card") openEntity(b.dataset.seid);
      else {
        const pidx = Number(b.dataset.spidx);
        openPassage(pidx);
      }
    }));
  }
  function openSearch() {
    openOverlay("searchModal");
    const inp = $("#globalSearchInput");
    setTimeout(() => { inp.focus(); inp.select(); }, 40);
  }
  $("#searchOpen").addEventListener("click", openSearch);
  $("#heroSearchBtn")?.addEventListener("click", openSearch);
  $("#globalSearchInput").addEventListener("input", debounce((e) => { searchState.q = e.target.value; renderSearch(); }, 120));
  $("#globalSearchInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const first = $("#searchResults .sr-item");
      if (first) first.click();
    }
  });
  $$("#searchFilters .s-filter").forEach((b) => b.addEventListener("click", () => {
    searchState.filter = b.dataset.sf;
    $$("#searchFilters .s-filter").forEach((x) => x.classList.toggle("is-active", x === b));
    renderSearch();
  }));

  // ------------------------------------------------------------------ knowledge graph
  const graph = (() => {
    const canvas = $("#graphCanvas");
    if (!canvas) return null;
    const ctx = canvas.getContext("2d");
    const wrap = canvas.parentElement;
    const tip = $("#graphTip");
    const legend = $("#graphLegend");
    const stateG = { nodes: [], links: [], alpha: 1, running: true, paused: false, drag: null, hover: null, raf: 0, W: 0, H: 0, dpr: 1, size: 90, type: "" };

    const TONE_COLORS = {
      emerald: ["#1f7a5c", "#63c7a3"], amber: ["#a86d17", "#e6b25e"], rose: ["#a83a52", "#ef9aa8"],
      violet: ["#6a4aa0", "#bca1f0"], sky: ["#22708e", "#7ec8e8"], slate: ["#52616b", "#b0c0cb"],
      lime: ["#5b811f", "#b4d97a"], yellow: ["#9c7b16", "#e6cf7a"], teal: ["#157a78", "#6fd6d1"],
      blue: ["#2c5f9e", "#8cbcf0"], orange: ["#a85c1c", "#efab73"], brown: ["#7a5636", "#d0a982"],
    };
    const isDark = () => document.documentElement.dataset.theme === "dark";
    const colorFor = (e) => {
      const t = toneOf(e); const pair = TONE_COLORS[t] || TONE_COLORS.slate; return isDark() ? pair[1] : pair[0];
    };

    function build() {
      const size = stateG.size, type = stateG.type;
      // rank by mentions; if type filter, only that type but keep neighbors of selected type?
      let pool;
      if (type) pool = entities.map((e, i) => [e, i]).filter(([e]) => e.type === type).sort((a, b) => b[0].mentions - a[0].mentions).slice(0, size);
      else pool = entities.map((e, i) => [e, i]).sort((a, b) => b[0].mentions - a[0].mentions).slice(0, size);
      // ensure black_seed & heart etc? natural ranking fine
      const keep = new Map(pool.map(([e, i]) => [i, e]));
      // add a few high-degree neighbors of other types for a connected graph if type filter yields a small pool
      if (type) {
        const extra = [];
        edges.forEach(([a, b, w]) => {
          if (keep.has(a) && !keep.has(b) && !keep.has(Number(b) + 0)) extra.push([b, w]);
          if (keep.has(b) && !keep.has(a)) extra.push([a, w]);
        });
        const byIdx = new Map();
        extra.forEach(([ix, w]) => byIdx.set(ix, (byIdx.get(ix) || 0) + w));
        [...byIdx.entries()].sort((a, b) => b[1] - a[1]).slice(0, Math.min(22, size)).forEach(([ix]) => { if (!keep.has(ix) && entities[ix]) keep.set(ix, entities[ix]); });
      }
      const idxList = [...keep.keys()];
      const nodes = idxList.map((ix) => {
        const e = entities[ix];
        const angle = Math.random() * Math.PI * 2;
        const rad = 60 + Math.random() * Math.min(stateG.W, stateG.H) * 0.28;
        return {
          ix, e, x: stateG.W / 2 + Math.cos(angle) * rad, y: stateG.H / 2 + Math.sin(angle) * rad,
          vx: 0, vy: 0, r: 5 + Math.min(18, Math.sqrt(e.mentions || 0) * 1.35), deg: 0,
        };
      });
      const nodeMap = new Map(nodes.map((n) => [n.ix, n]));
      const maxW = Math.max(1, ...edges.map((e) => e[2] || 0));
      const links = [];
      edges.forEach(([a, b, w]) => {
        const na = nodeMap.get(a), nb = nodeMap.get(b);
        if (!na || !nb) return;
        const strength = clamp(Math.log(1 + w) / Math.log(1 + maxW), 0.05, 1);
        links.push({ a: na, b: nb, w, strength });
        na.deg++; nb.deg++;
      });
      stateG.nodes = nodes; stateG.links = links; stateG.alpha = 1; stateG.hover = null;
      // legend
      const types = [...new Set(nodes.map((n) => n.e.type))];
      legend.innerHTML = types.map((t) => {
        const tm = typeMeta[t] || {}; const pair = TONE_COLORS[tm.tone] || TONE_COLORS.slate;
        return `<span><i class="lg-dot" style="background:${isDark() ? pair[1] : pair[0]}"></i>${esc(tm.plural || t)}</span>`;
      }).join("");
      $("#graphCount").innerHTML = `<b>${fmt(nodes.length)}</b> عقدة · <b>${fmt(links.length)}</b> علاقة من ${fmt(edges.length)}`;
      $("#graphEmpty").hidden = nodes.length > 0;
    }

    function resize() {
      const rect = wrap.getBoundingClientRect();
      stateG.dpr = Math.min(window.devicePixelRatio || 1, 2);
      stateG.W = Math.max(300, rect.width); stateG.H = Math.max(300, rect.height);
      canvas.width = Math.floor(stateG.W * stateG.dpr); canvas.height = Math.floor(stateG.H * stateG.dpr);
      ctx.setTransform(stateG.dpr, 0, 0, stateG.dpr, 0, 0);
    }

    function tick() {
      const { nodes, links, W, H } = stateG;
      const alpha = stateG.alpha;
      const n = nodes.length;
      // repulsion
      const REP = 3600;
      for (let i = 0; i < n; i++) {
        const a = nodes[i];
        for (let j = i + 1; j < n; j++) {
          const b = nodes[j];
          let dx = b.x - a.x, dy = b.y - a.y;
          let d2 = dx * dx + dy * dy;
          if (d2 < 1) { dx = (Math.random() - 0.5) * 2; dy = (Math.random() - 0.5) * 2; d2 = 2; }
          const d = Math.sqrt(d2);
          const force = Math.min(10, (REP / d2) * alpha);
          const fx = (dx / d) * force, fy = (dy / d) * force;
          a.vx -= fx; a.vy -= fy; b.vx += fx; b.vy += fy;
          const minD = a.r + b.r + 4;
          if (d < minD) { const push = (minD - d) * 0.35; a.vx -= (dx / d) * push; a.vy -= (dy / d) * push; b.vx += (dx / d) * push; b.vy += (dy / d) * push; }
        }
      }
      // springs
      for (const l of links) {
        const a = l.a, b = l.b;
        let dx = b.x - a.x, dy = b.y - a.y;
        const d = Math.max(1, Math.hypot(dx, dy));
        const ideal = 265 - 120 * l.strength;
        const k = 0.003 + 0.011 * l.strength;
        const f = (d - ideal) * k * alpha;
        const fx = (dx / d) * f, fy = (dy / d) * f;
        a.vx += fx; a.vy += fy; b.vx -= fx; b.vy -= fy;
      }
      // gravity to center + damping + integrate
      for (const nd of nodes) {
        nd.vx += (W / 2 - nd.x) * 0.0011 * alpha;
        nd.vy += (H / 2 - nd.y) * 0.0011 * alpha;
        nd.vx *= 0.84; nd.vy *= 0.84;
        const speed = Math.hypot(nd.vx, nd.vy);
        if (speed > 18) { nd.vx = (nd.vx / speed) * 18; nd.vy = (nd.vy / speed) * 18; }
        if (stateG.drag !== nd) { nd.x += nd.vx; nd.y += nd.vy; }
        nd.x = clamp(nd.x, nd.r + 10, W - nd.r - 10);
        nd.y = clamp(nd.y, nd.r + 10, H - nd.r - 10);
      }
      // keep dragged node under pointer
      if (stateG.drag) { stateG.drag.x = clamp(stateG.drag.x, stateG.drag.r + 10, W - stateG.drag.r - 10); stateG.drag.y = clamp(stateG.drag.y, stateG.drag.r + 10, H - stateG.drag.r - 10); }
      stateG.alpha *= 0.985;
      if (stateG.alpha < 0.004) stateG.alpha = 0.004;
    }

    function draw() {
      const { nodes, links, W, H } = stateG;
      ctx.clearRect(0, 0, W, H);
      const dark = isDark();
      const textCol = dark ? "#d7e2da" : "#243a2e";
      // links
      for (const l of links) {
        const a = l.a, b = l.b;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
        const alpha = 0.08 + l.strength * 0.42;
        ctx.strokeStyle = dark ? `rgba(221,184,106,${alpha * 0.9})` : `rgba(15,76,58,${alpha * 0.75})`;
        ctx.lineWidth = 0.6 + l.strength * 2.2;
        ctx.stroke();
      }
      // nodes
      const sorted = [...nodes].sort((a, b) => (a.deg + a.e.mentions / 100) - (b.deg + b.e.mentions / 100));
      sorted.forEach((nd) => {
        const isHover = stateG.hover === nd;
        const isScholar = nd.e.type === "person" || nd.e.type === "book";
        const col = colorFor(nd.e);
        ctx.beginPath(); ctx.arc(nd.x, nd.y, nd.r, 0, Math.PI * 2);
        if (isScholar) {
          ctx.fillStyle = isDark() ? "#e6c477" : "#c79a3f";
        } else ctx.fillStyle = col;
        ctx.globalAlpha = isHover ? 1 : 0.9;
        ctx.fill();
        ctx.globalAlpha = 1;
        ctx.lineWidth = isHover ? 3 : 1.4;
        ctx.strokeStyle = dark ? "rgba(10,22,18,.85)" : "rgba(255,255,255,.9)";
        ctx.stroke();
        if (isHover) {
          ctx.beginPath(); ctx.arc(nd.x, nd.y, nd.r + 6, 0, Math.PI * 2);
          ctx.strokeStyle = isDark() ? "#e6c477" : "#a87a22"; ctx.lineWidth = 1.5; ctx.stroke();
        }
      });
      // labels for important / hovered nodes
      const maxDeg = Math.max(1, ...nodes.map((n) => n.deg));
      ctx.textAlign = "center"; ctx.textBaseline = "top";
      nodes.forEach((nd) => {
        const isHover = stateG.hover === nd;
        const important = isHover || nd.r >= 15 || nd.deg >= maxDeg * 0.72;
        if (!important) return;
        const label = nd.e.name;
        ctx.font = `${isHover ? "600 12px" : "11px"} "IBM Plex Sans Arabic", "Segoe UI", Tahoma, sans-serif`;
        ctx.lineWidth = 3.5; ctx.strokeStyle = dark ? "rgba(8,22,17,.85)" : "rgba(255,253,248,.92)";
        ctx.strokeText(label, nd.x, nd.y + nd.r + 3);
        ctx.fillStyle = isHover ? (dark ? "#f0d18f" : "#0f4c3a") : textCol;
        ctx.fillText(label, nd.x, nd.y + nd.r + 3);
      });
    }

    function frame() {
      if (!stateG.running) return;
      if (!stateG.paused) tick();
      draw();
      // continue while alpha > threshold or user interacting
      if (!stateG.paused && (stateG.alpha > 0.006 || stateG.drag || stateG.hover)) stateG.raf = requestAnimationFrame(frame);
      else stateG.raf = 0;
    }
    function kick() {
      if (stateG.paused) { draw(); return; }
      if (!stateG.raf) stateG.raf = requestAnimationFrame(frame);
    }
    function rebuild() { resize(); build(); kick(); }

    function nodeAt(x, y) {
      let best = null;
      for (const nd of stateG.nodes) {
        const d = Math.hypot(nd.x - x, nd.y - y);
        if (d <= nd.r + 8 && (!best || d < best._d)) { best = nd; best._d = d; }
      }
      return best;
    }
    let pointerDown = null;
    function localPos(ev) {
      const r = canvas.getBoundingClientRect();
      return { x: ev.clientX - r.left, y: ev.clientY - r.top };
    }
    canvas.addEventListener("pointerdown", (ev) => {
      const p = localPos(ev); const nd = nodeAt(p.x, p.y);
      if (!nd) return;
      stateG.drag = nd; stateG.hover = nd; pointerDown = { x: p.x, y: p.y, t: Date.now(), nd };
      canvas.setPointerCapture(ev.pointerId);
      stateG.alpha = Math.max(stateG.alpha, 0.25); kick();
    });
    canvas.addEventListener("pointermove", (ev) => {
      const p = localPos(ev);
      if (stateG.drag) {
        stateG.drag.x = p.x; stateG.drag.y = p.y; stateG.drag.vx = 0; stateG.drag.vy = 0;
        stateG.alpha = Math.max(stateG.alpha, 0.2); kick();
      } else {
        const nd = nodeAt(p.x, p.y);
        if (nd !== stateG.hover) { stateG.hover = nd; kick(); }
      }
      if (stateG.hover) {
        const nd = stateG.hover; const tm = typeMeta[nd.e.type] || {};
        tip.hidden = false;
        tip.innerHTML = `<b>${esc(nd.e.name)}</b> · ${esc(tm.ar || nd.e.type)}<br>${fmt(nd.e.mentions)} إشارة · ${nd.e.sci ? esc(nd.e.sci) : ""}${nd.e.tax ? `<br>✓ ${esc(nd.e.tax.label || "")}` : ""}`;
        const wr = wrap.getBoundingClientRect();
        let left = clamp(p.x + 14, 8, wr.width - 250), top = clamp(p.y + 14, 8, wr.height - 80);
        tip.style.left = left + "px"; tip.style.top = top + "px";
      } else tip.hidden = true;
    });
    function pointerEnd(ev) {
      if (stateG.drag) {
        const nd = stateG.drag; stateG.drag = null;
        if (pointerDown && pointerDown.nd === nd && Date.now() - pointerDown.t < 550 && Math.hypot(localPos(ev).x - pointerDown.x, localPos(ev).y - pointerDown.y) < 7) {
          openEntity(nd.e.id);
        }
        stateG.alpha = Math.max(stateG.alpha, 0.08);
        pointerDown = null; kick();
      }
    }
    canvas.addEventListener("pointerup", pointerEnd);
    canvas.addEventListener("pointercancel", pointerEnd);
    canvas.addEventListener("pointerleave", () => { if (!stateG.drag) { stateG.hover = null; tip.hidden = true; kick(); } });
    window.addEventListener("resize", debounce(() => { resize(); kick(); }, 160));

    // controls
    const typeSel = $("#graphType");
    typeSel.innerHTML = `<option value="">كل الأنواع</option>` + (D.meta.stats.byType || []).map((t) => `<option value="${esc(t.type)}">${esc(t.plural)}</option>`).join("");
    typeSel.addEventListener("change", () => { stateG.type = typeSel.value; rebuild(); });
    const sizeSel = $("#graphSize");
    sizeSel.addEventListener("change", () => { stateG.size = Number(sizeSel.value) || 90; rebuild(); });
    $("#graphReheat").addEventListener("click", () => {
      stateG.nodes.forEach((nd) => { const a = Math.random() * Math.PI * 2; nd.x = stateG.W / 2 + Math.cos(a) * 80; nd.y = stateG.H / 2 + Math.sin(a) * 80; nd.vx = 0; nd.vy = 0; });
      stateG.alpha = 1; kick();
    });
    $("#graphPause").addEventListener("click", (e) => {
      stateG.paused = !stateG.paused;
      wrap.classList.toggle("is-paused", stateG.paused);
      e.currentTarget.textContent = stateG.paused ? "تشغيل الحركة" : "إيقاف الحركة";
      if (!stateG.paused) { stateG.alpha = Math.max(stateG.alpha, 0.5); kick(); }
    });
    // init when visible
    setTimeout(() => {
      resize(); build();
      const io = new IntersectionObserver((ents) => {
        ents.forEach((en) => { if (en.isIntersecting) { stateG.running = true; stateG.alpha = Math.max(stateG.alpha, 0.6); kick(); } });
      }, { threshold: 0.1 });
      io.observe(wrap);
      kick();
    }, 100);
    // redraw on theme change
    new MutationObserver(() => { build(); kick(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return stateG;
  })();

  // ------------------------------------------------------------------ data section
  const CODE_SAMPLES = {
    sql: `-- 1) بحث عربي مطبّع عبر FTS5 (يتجاهل التشكيل والهمزات والتاء المربوطة)
SELECT kind, title,
       substr(body, 1, 140) AS snippet
FROM search_docs
WHERE doc_id IN (
  SELECT rowid FROM search_fts
  WHERE search_fts MATCH '"الحبه"* AND "السودا"*'
)
LIMIT 5;

-- 2) الاسم العلمي + حالة التحقق الخارجي (GBIF / iNaturalist / PubChem)
SELECT e.entity_id, e.name_ar, e.scientific_name, e.mentions,
       t.verification_status, t.accepted_name, t.family,
       t.gbif_usage_key, t.inat_taxon_id
FROM entities e
LEFT JOIN taxonomy_verifications t USING (entity_id)
WHERE e.entity_type = 'plant'
ORDER BY e.mentions DESC
LIMIT 10;

-- 3) بطاقة عنصر ومقاطعها المصدرية
SELECT c.card_id, c.title, c.summary_ar, cp.passage_id, p.page_number
FROM knowledge_cards c
JOIN card_passages cp ON cp.card_id = c.card_id
JOIN passages p ON p.passage_id = cp.passage_id
WHERE c.entity_id = 'black_seed';`,
    python: `import sqlite3

con = sqlite3.connect("data/exports/public/pmkb_public.sqlite")
con.row_factory = sqlite3.Row

# أكثر العناصر ذكراً مع الاسم العلمي المتحقق منه
rows = con.execute("""
    SELECT e.name_ar, e.scientific_name, e.mentions,
           t.verification_status, t.accepted_name
    FROM entities e
    LEFT JOIN taxonomy_verifications t USING (entity_id)
    ORDER BY e.mentions DESC
    LIMIT 8
""").fetchall()

for r in rows:
    print(f"{r['name_ar']} — {r['scientific_name']} -> {r['accepted_name']} ({r['verification_status']})")

# البطاقة الاقتباسية ومقاطعها
card = con.execute(
    "SELECT card_id, summary_ar FROM knowledge_cards WHERE entity_id = ?",
    ("black_seed",),
).fetchone()
print(card["card_id"], card["summary_ar"][:160])`,
    js: `// npm i better-sqlite3
import Database from "better-sqlite3";

const db = new Database("data/exports/public/pmkb_public.sqlite", { readonly: true });

const rows = db.prepare(\`
  SELECT e.name_ar, e.scientific_name, e.mentions, t.accepted_name, t.family
  FROM entities e
  JOIN taxonomy_verifications t USING (entity_id)
  WHERE e.entity_type = 'plant'
  ORDER BY e.mentions DESC
  LIMIT 8
\`).all();

console.table(rows);

const hadiths = db.prepare(\`
  SELECT hadith_id, page_number, substr(hadith_text, 1, 80) AS text
  FROM hadiths ORDER BY page_number LIMIT 5
\`).all();
console.log(hadiths);`,
    cli: `# 1) تثبيت المشروع (من جذر المستودع)
pip install -e .
# أو مؤقتاً: $env:PYTHONPATH="src"  (PowerShell)

# 2) بحث عربي في قاعدة العمل المحلية
python -m pmkb search "الحبة السوداء"

# 3) فحوص القبول وتقرير التغطية
python -m pmkb validate

# 4) إعادة توليد طبقات البيانات (محلياً)
python scripts/verify_taxonomy.py
python scripts/extract_takhrij_hints.py
python scripts/enrich_images.py
python scripts/build_site.py

# 5) المخرجات العامة
#    data/exports/public/pmkb_public.sqlite
#    data/exports/public/{json,jsonl,csv,parquet}/
#    data/exports/rag/corpus_public.jsonl
#    data/exports/training/`,
  };
  function initCodeTabs() {
    const pre = $("#codeBlock");
    const tabs = $$("#codeTabs .code-tab");
    function set(kind) {
      tabs.forEach((t) => t.classList.toggle("is-active", t.dataset.code === kind));
      pre.textContent = CODE_SAMPLES[kind] || "";
    }
    tabs.forEach((t) => t.addEventListener("click", () => set(t.dataset.code)));
    set("sql");
    $("#copyCode").addEventListener("click", () => {
      const active = tabs.find((t) => t.classList.contains("is-active"));
      copyText(CODE_SAMPLES[active?.dataset.code || "sql"], "تم نسخ مثال الكود");
    });
  }
  function initDataSection() {
    const cs = D.meta.counts;
    const tiles = [
      ["tables", fmt(cs.tables || 34), "جدولاً في SQLite"], ["passages", fmt(cs.passages), "مقطعاً منظّماً"],
      ["claims", fmt(cs.claims), "جملة مصنّفة"], ["relations", fmt(cs.relations), "علاقة تلازم"],
      ["hadiths", fmt(cs.hadiths), "حديثاً مستخرجاً"], ["quran", fmt(cs.quran), "مرجعاً قرآنياً"],
      ["entities", fmt(cs.entities), "عنصراً معرفياً"], ["images", fmt(cs.images), "صورة بترخيص حر"],
      ["taxonomy", fmt(cs.taxonomy_verified), "اسماً متحققاً"], ["cards", fmt(cs.cards), "بطاقة اقتباسية"],
      ["recipes", fmt(cs.recipes), "وصفة/رقية مرشحة"], ["safety", fmt(cs.safety), "ملاحظة سلامة"],
    ];
    $("#schemaStats").innerHTML = tiles.map(([k, v, l]) => `<div class="ss-item"><b>${v}</b><small>${esc(l)}</small></div>`).join("");
    const limits = [
      ["ok", "<b>تحقق الاسم العلمي:</b> كل الأسماء اللاتينية/الكيميائية في المعجم (98) فُحصت خارجياً عبر GBIF وiNaturalist وPubChem — لكن تعريف الاسم العربي التاريخي للنوع يبقى تقدير المشروع."],
      ["warn", "<b>لا تخريج خارجي ولا أحكام:</b> حقول <code>grade*</code> فارغة عمداً؛ الأحاديث 383 نصاً مستخرجاً آلياً يحتاج مراجعة. حواشي المحقق مستخرجة محلياً فقط ولا تُنشر."],
      ["warn", "<b>الاستخراج الآلي:</b> الادعاءات والبطاقات والوصفات والعلاقات مستخرجة بقواعد <code>rule_based_v1</code> ولم تُراجع بشرياً بالكامل؛ حالة الدليل الحديث <code>not_reviewed</code> افتراضاً."],
      ["ok", "<b>الحقوق:</b> النطاق العام ص 11–598 (متن المؤلف في الملك العام)؛ استُبعدت مقدمات الطبعة والفهرس وحواشي المحقق وصور المسح. الكود MIT والبيانات بموجب <code>LICENSE-DATA</code>، والصور CC0/PD/CC BY/CC BY-SA بنسب محفوظ."],
      ["warn", "<b>الصور توضيحية:</b> 240 صورة حرّة الترخيص (223 مرتبطة بعناصر التصدير العام) اختيرت آلياً من ويكيبيديا/كومنز وiNaturalist؛ ليست تحققاً تصنيفياً ولا صوراً للطبعة."],
    ];
    $("#limitsList").innerHTML = limits.map(([cls, html]) => `<li><span class="ci ${cls === "warn" ? "warn" : ""}">${cls === "warn" ? "!" : "✓"}</span><span>${html}</span></li>`).join("");
  }

  // ------------------------------------------------------------------ deep links & init
  function initFromHash() {
    const m = location.hash.match(/^#entity=(.+)$/);
    if (m) {
      const eid = decodeURIComponent(m[1]);
      if (entById.has(eid)) openEntity(eid);
    }
  }
  window.addEventListener("hashchange", () => {
    if (/^#entity=/.test(location.hash)) initFromHash();
  });
  function init() {
    initHero();
    renderEntityChips(); renderEntities();
    renderCardChips(); renderCards();
    renderChapters();
    renderHadiths();
    renderQuran();
    renderClaimChips(); renderClaims();
    renderSafety(); renderRecipes();
    showKnowledgeTab("claims");
    initCodeTabs();
    initDataSection();
    // preload search data lazily on first search; build here for instant response
    setTimeout(() => { if (!searchIndex) searchIndex = buildSearchIndex(); }, 800);
    initFromHash();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
