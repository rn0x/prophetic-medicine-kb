/* ==========================================================================
   موسوعة الطب النبوي — static site enhancements (no dependencies, no emoji)
   Works from file:// and any static host. Content is always server-rendered;
   this file only adds theme, navigation, filters, copy buttons, search and graph.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n) => Number(n || 0).toLocaleString("en-US");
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

  // ---- icons for JS-rendered UI -------------------------------------------------
  const PATHS = {
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.6-3.6"/>',
    leaf: '<path d="M5 19c0-8 5.2-14 14-14 0 8.8-5.8 14-14 14Z"/><path d="M5 19c3.2-5.2 7.2-8.4 11-10.4"/>',
    card: '<path d="M12 3 3 7.6 12 12.2l9-4.6L12 3Z"/><path d="m3 12.2 9 4.6 9-4.6M3 16.8l9 4.6 9-4.6"/>',
    scroll: '<path d="M6 4h11a2 2 0 0 1 2 2v12.5a1.5 1.5 0 0 0 1.5 1.5H8a2 2 0 0 1-2-2V4Z"/><path d="M6 4a2 2 0 0 0-2 2v2h2M9.2 9h6.6M9.2 13h6.6M9.2 17h4"/>',
    "book-open": '<path d="M12 6.2C10 4.6 7.8 4 5 4v14c2.8 0 5 .6 7 2.2 2-1.6 4.2-2.2 7-2.2V4c-2.8 0-5 .6-7 2.2Z"/><path d="M12 6.2v14"/>',
    passage: '<path d="M5 5h14M5 9h14M5 13h10M5 17h7"/>',
    claim: '<path d="M4 5h16v11H9l-5 4V5Z"/><path d="M8 9h8M8 12h5"/>',
    recipe: '<path d="M9 3h6M10 3v6l-5.2 9.1A2 2 0 0 0 6.6 21h10.8a2 2 0 0 0 1.8-2.9L14 9V3"/><path d="M7.4 15.5h9.2"/>',
  };
  const ico = (name, size = 16) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${PATHS[name] || PATHS.passage}</svg>`;

  // ---- toast / copy -------------------------------------------------------------
  let toastTimer;
  function toast(msg) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-visible"), 2200);
  }
  async function copyText(text, ok = "تم النسخ") {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); } catch { /* ignore */ }
      ta.remove();
    }
    toast(ok);
  }

  // ---- theme --------------------------------------------------------------------
  const rootEl = document.documentElement;
  const themeMeta = document.querySelector('meta[name="theme-color"]');
  function applyTheme(t) {
    rootEl.dataset.theme = t;
    try { localStorage.setItem("pmkb-theme", t); } catch { /* ignore */ }
    if (themeMeta) themeMeta.setAttribute("content", t === "dark" ? "#081512" : "#0e4a38");
    $$("[data-theme-toggle]").forEach((b) => b.setAttribute("aria-label", t === "dark" ? "التبديل إلى الوضع النهاري" : "التبديل إلى الوضع الليلي"));
  }
  $$("[data-theme-toggle]").forEach((b) => b.addEventListener("click", () => applyTheme(rootEl.dataset.theme === "dark" ? "light" : "dark")));

  // ---- header / nav / scroll ----------------------------------------------------
  const header = $("#siteHeader");
  const toTop = $("#toTop");
  function onScroll() {
    const y = window.scrollY || rootEl.scrollTop;
    if (header) header.classList.toggle("is-scrolled", y > 8);
    if (toTop) toTop.hidden = y < 520;
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  const menuBtn = $("#menuToggle"), nav = $("#mainNav");
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", () => {
      const open = nav.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("click", (e) => {
      if (nav.classList.contains("is-open") && !e.target.closest("#mainNav") && !e.target.closest("#menuToggle")) {
        nav.classList.remove("is-open"); menuBtn.setAttribute("aria-expanded", "false");
      }
    });
    $$("a", nav).forEach((a) => a.addEventListener("click", () => { nav.classList.remove("is-open"); menuBtn.setAttribute("aria-expanded", "false"); }));
  }
  const yearEl = $("#year"); if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  // ---- copy buttons / code tabs -------------------------------------------------
  document.addEventListener("click", (e) => {
    const cp = e.target.closest("[data-copy]");
    if (cp) {
      const sel = cp.dataset.copy;
      const src = sel ? document.querySelector(sel) : null;
      const text = src ? (src.dataset.copyText || src.textContent) : (cp.dataset.copyText || "");
      copyText(text.trim(), cp.dataset.copyMsg || "تم النسخ");
      return;
    }
    const linkBtn = e.target.closest("[data-copy-link]");
    if (linkBtn) {
      copyText(location.href.split("#")[0], "تم نسخ الرابط");
      return;
    }
    const tab = e.target.closest("[data-code-tab]");
    if (tab) {
      const group = tab.closest("[data-code-group]") || document;
      $$("[data-code-tab]", group).forEach((t) => t.classList.toggle("is-active", t === tab));
      $$("[data-code-panel]", group).forEach((p) => { p.hidden = p.dataset.codePanel !== tab.dataset.codeTab; });
    }
  });

  // ---- index filters ------------------------------------------------------------
  function initFilter(page) {
    const items = $$("[data-item]");
    if (!items.length) return;
    const chips = $$("[data-chip]");
    const input = $("[data-filter-input]");
    const countEl = $("[data-filter-count]");
    const emptyEl = $("[data-filter-empty]");
    const state = { key: "", q: "" };
    function apply() {
      const tokens = normAr(state.q).split(" ").filter(Boolean);
      let shown = 0;
      items.forEach((el) => {
        let ok = true;
        if (state.key) {
          const keys = (el.dataset.keys || el.dataset.type || "").split("|");
          ok = keys.includes(state.key);
        }
        if (ok && tokens.length) {
          const hay = el.dataset.q || "";
          ok = tokens.every((t) => hay.includes(t));
        }
        el.hidden = !ok;
        if (ok) shown += 1;
      });
      if (countEl) countEl.textContent = fmt(shown);
      if (emptyEl) emptyEl.hidden = shown > 0;
    }
    chips.forEach((c) => c.addEventListener("click", () => {
      state.key = c.dataset.chip || "";
      chips.forEach((x) => x.classList.toggle("is-active", x === c));
      apply();
    }));
    if (input) input.addEventListener("input", () => { state.q = input.value; apply(); });
    // URL ?type= or ?q= preselect
    const params = new URLSearchParams(location.search);
    const t = params.get("type") || params.get("key");
    if (t) {
      const c = chips.find((x) => x.dataset.chip === t);
      if (c) { state.key = t; chips.forEach((x) => x.classList.toggle("is-active", x === c)); }
    }
    const q = params.get("q");
    if (q && input) { input.value = q; state.q = q; }
    apply();
    if (page === "safety") {
      const sel = $("[data-filter-select]");
      if (sel) sel.addEventListener("change", () => { state.key = sel.value; apply(); });
      if (t && sel) { sel.value = t; state.key = t; apply(); }
    }
  }

  // ---- global search page -------------------------------------------------------
  const KIND_META = {
    entity: { label: "العناصر", icon: "leaf", href: (it, base) => `${base}entities/${encodeURIComponent(it[0])}/index.html` },
    card: { label: "البطاقات", icon: "card", href: (it, base) => `${base}cards/${encodeURIComponent(it[0])}/index.html` },
    hadith: { label: "الأحاديث", icon: "scroll", href: (it, base) => `${base}hadiths/${encodeURIComponent(it[0])}/index.html` },
    quran: { label: "المراجع القرآنية", icon: "book-open", href: (it, base) => `${base}quran/${encodeURIComponent(it[0])}/index.html` },
    passage: { label: "المقاطع", icon: "passage", href: (it, base) => `${base}passages/${encodeURIComponent(it[0])}/index.html` },
    claim: { label: "الادعاءات", icon: "claim", href: (it, base) => `${base}passages/${encodeURIComponent(it[0])}/index.html#claims` },
    recipe: { label: "الوصفات", icon: "recipe", href: (it, base) => `${base}recipes/${encodeURIComponent(it[0])}/index.html` },
  };
  function initSearch() {
    const data = window.PMK_SEARCH;
    const input = $("#searchInput");
    const box = $("#searchResults");
    const filters = $$("[data-sfilter]");
    if (!data || !input || !box) return;
    const base = document.body.dataset.base || "../";
    const state = { q: "", kind: "all" };
    const lists = {
      entity: data.entities.map((it) => ({ kind: "entity", it, text: normAr([it[1], it[2], it[3], it[4], it[5], ...(it[7] || [])].join(" ")) })),
      card: data.cards.map((it) => ({ kind: "card", it, text: normAr([it[1], it[2], it[3]].join(" ")) })),
      hadith: data.hadiths.map((it) => ({ kind: "hadith", it, text: normAr([it[2], "ص " + it[1]].join(" ")) })),
      quran: data.quran.map((it) => ({ kind: "quran", it, text: normAr([it[3], it[2], it[4], "ص " + it[1]].join(" ")) })),
      passage: data.passages.map((it) => ({ kind: "passage", it, text: normAr([it[2], "ص " + it[1]].join(" ")) })),
      claim: data.claims.map((it) => ({ kind: "claim", it, text: normAr([it[3], it[2], "ص " + it[1]].join(" ")) })),
      recipe: data.recipes.map((it) => ({ kind: "recipe", it, text: normAr([it[1], it[2]].join(" ")) })),
    };
    function snippetOf(kind, it) {
      if (kind === "entity") return `${it[2]}${it[3] ? " · " + it[3] : ""} — ${it[5] || ""}`;
      if (kind === "card") return it[3] || "";
      if (kind === "hadith") return "«" + (it[2] || "") + "»";
      if (kind === "quran") return "﴿ " + (it[3] || "") + " ﴾" + (it[2] ? " — " + it[2] : "");
      if (kind === "passage") return it[2] || "";
      if (kind === "claim") return it[3] || "";
      if (kind === "recipe") return it[2] || "";
      return "";
    }
    function titleOf(kind, it) {
      if (kind === "entity") return it[1];
      if (kind === "card") return it[1];
      if (kind === "hadith") return "حديث نبوي — صفحة " + (it[1] ?? "—");
      if (kind === "quran") return it[2] || "مرجع قرآني";
      if (kind === "passage") return "مقطع من المتن — صفحة " + (it[1] ?? "—");
      if (kind === "claim") return (it[2] || "ادعاء") + " — صفحة " + (it[1] ?? "—");
      if (kind === "recipe") return it[1] || "وصفة/رقية";
      return "";
    }
    function iconHtml(kind, it) {
      if (kind === "entity" && it[6]) return `<img src="${base}assets/img/${esc(it[6])}.jpg" alt="" loading="lazy">`;
      return ico(KIND_META[kind].icon, 16);
    }
    function render() {
      const q = state.q.trim();
      const tokens = normAr(q).split(" ").filter(Boolean);
      if (!tokens.length) {
        box.innerHTML = `<div class="search-hint"><p>اكتب كلمة للبحث الفوري في كل الموسوعة — البحث يتجاهل التشكيل والهمزات والتاء المربوطة والألف المقصورة. جرّب:</p><div class="search-suggest">${["الحبة السوداء", "الحجامة", "العسل", "التلبينية", "الحمى", "السواك", "القسط", "الصبر", "العين", "الرمان"].map((x) => `<button type="button" data-sq="${x}">${x}</button>`).join("")}</div></div>`;
        $$("[data-sq]", box).forEach((b) => b.addEventListener("click", () => { input.value = b.dataset.sq; state.q = input.value; syncUrl(); render(); }));
        return;
      }
      const kinds = state.kind === "all" ? ["entity", "card", "hadith", "quran", "passage", "claim", "recipe"] : [state.kind];
      let total = 0;
      const groups = [];
      kinds.forEach((kind) => {
        const hits = [];
        for (const row of lists[kind]) if (tokens.every((t) => row.text.includes(t))) hits.push(row);
        total += hits.length;
        if (hits.length) groups.push({ kind, hits, total: hits.length });
      });
      if (!total) {
        box.innerHTML = `<div class="sr-empty">لا توجد نتائج مطابقة لـ «${esc(q)}». جرّب كلمة أقصر أو ابحث بمرادف آخر.</div>`;
        return;
      }
      // relevance: title/name match first; shorter text first
      const first = tokens[0];
      groups.forEach((g) => g.hits.sort((a, b) => {
        const at = normAr(titleOf(g.kind, a.it)).includes(first) ? 0 : 1;
        const bt = normAr(titleOf(g.kind, b.it)).includes(first) ? 0 : 1;
        return at - bt || (a.text.length - b.text.length);
      }));
      const limit = state.kind === "all" ? 6 : 80;
      box.innerHTML = `<div class="sr-summary">عدد النتائج: <b>${fmt(total)}</b>${state.kind === "all" ? " (تظهر أفضل النتائج لكل نوع)" : ""}</div>` +
        groups.map((g) => {
          const meta = KIND_META[g.kind];
          return `<section class="sr-group"><h2 class="sr-group-title">${ico(meta.icon, 15)} ${meta.label} <span class="muted">(${fmt(g.total)})</span></h2>` +
            g.hits.slice(0, limit).map(({ it }) => `<a class="sr-item" href="${meta.href(it, base)}">
              <span class="sr-ico">${iconHtml(g.kind, it)}</span>
              <span class="sr-main"><span class="sr-title">${esc(titleOf(g.kind, it))}</span><span class="sr-snip">${esc(snippetOf(g.kind, it).slice(0, 260))}</span></span>
            </a>`).join("") +
            (g.total > limit ? `<p class="fine">عرض ${fmt(limit)} من ${fmt(g.total)} — حدّد نوع «${meta.label}» أو أضف كلمة أدق لتحصيل النتائج.</p>` : "") +
            `</section>`;
        }).join("");
    }
    function syncUrl() {
      try {
        const u = new URL(location.href);
        if (state.q) u.searchParams.set("q", state.q); else u.searchParams.delete("q");
        if (state.kind !== "all") u.searchParams.set("kind", state.kind); else u.searchParams.delete("kind");
        history.replaceState(null, "", u.pathname + (u.search ? u.search : "") + u.hash);
      } catch { /* file:// may disallow */ }
    }
    const params = new URLSearchParams(location.search);
    const q0 = params.get("q") || ""; const k0 = params.get("kind") || "all";
    if (q0) input.value = q0;
    state.q = q0;
    if (KIND_META[k0]) state.kind = k0;
    filters.forEach((f) => {
      f.classList.toggle("is-active", f.dataset.sfilter === state.kind);
      f.addEventListener("click", () => {
        state.kind = f.dataset.sfilter;
        filters.forEach((x) => x.classList.toggle("is-active", x === f));
        syncUrl(); render();
      });
    });
    let timer;
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => { state.q = input.value; syncUrl(); render(); }, 110);
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); state.q = input.value; syncUrl(); render(); }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== input && !/input|textarea|select/i.test(document.activeElement?.tagName || "")) {
        e.preventDefault(); input.focus(); input.select();
      }
    });
    render();
  }

  // ---- knowledge graph page -----------------------------------------------------
  function initGraph() {
    const G = window.PMK_GRAPH;
    const canvas = $("#graphCanvas");
    if (!G || !canvas) return;
    const ctx = canvas.getContext("2d");
    const wrap = canvas.parentElement;
    const tip = $("#graphTip");
    const legend = $("#graphLegend");
    const typeSel = $("#graphType");
    const sizeSel = $("#graphSize");
    const emptyEl = $("#graphEmpty");
    const state = { nodes: [], links: [], alpha: 1, paused: false, drag: null, hover: null, raf: 0, W: 0, H: 0, dpr: 1, size: Number(sizeSel?.value) || 90, type: "" };
    const COLORS = {
      plant: ["#1f7a5c", "#74d1ad"], food: ["#a86d17", "#e6b25e"], disease: ["#a83a52", "#ef9aa8"], symptom: ["#b3424f", "#f09aa2"],
      body_part: ["#6a4aa0", "#bca1f0"], method: ["#22708e", "#7ec8e8"], mineral: ["#52616b", "#b0c0cb"], animal: ["#5b811f", "#b4d97a"],
      oil: ["#9c7b16", "#e6cf7a"], substance: ["#157a78", "#6fd6d1"], beverage: ["#2c5f9e", "#8cbcf0"], person: ["#a85c1c", "#efab73"], book: ["#7a5636", "#d0a982"],
    };
    const isDark = () => rootEl.dataset.theme === "dark";
    const colorFor = (t) => { const p = COLORS[t] || COLORS.mineral; return isDark() ? p[1] : p[0]; };
    const entityHref = (id) => `${document.body.dataset.base || "../"}entities/${encodeURIComponent(id)}/index.html`;
    const nodeById = new Map(G.nodes.map((n) => [n.id, n]));

    function build() {
      // choose top nodes by mentions; when a type filter is active, include strongest neighbors too
      const byMentions = [...G.nodes].sort((a, b) => b.mentions - a.mentions);
      let pool;
      if (state.type) {
        const own = byMentions.filter((n) => n.type === state.type).slice(0, state.size);
        const keep = new Map(own.map((n) => [n.id, n]));
        const score = new Map();
        G.edges.forEach(([a, b, w]) => {
          if (keep.has(a) && !keep.has(b)) score.set(b, (score.get(b) || 0) + w);
          if (keep.has(b) && !keep.has(a)) score.set(a, (score.get(a) || 0) + w);
        });
        [...score.entries()].sort((a, b) => b[1] - a[1]).slice(0, 22).forEach(([id]) => {
          const n = nodeById.get(id);
          if (n && !keep.has(id)) keep.set(id, n);
        });
        pool = [...keep.values()];
      } else pool = byMentions.slice(0, state.size);
      const index = new Map(pool.map((n, i) => [n.id, i]));
      const nodes = pool.map((n) => {
        const angle = Math.random() * Math.PI * 2, rad = 60 + Math.random() * Math.min(state.W, state.H) * 0.28;
        return { n, x: state.W / 2 + Math.cos(angle) * rad, y: state.H / 2 + Math.sin(angle) * rad, vx: 0, vy: 0, r: 5 + Math.min(18, Math.sqrt(n.mentions || 0) * 1.35), deg: 0 };
      });
      const links = [];
      const maxW = Math.max(1, ...G.edges.map((e) => e[2] || 0));
      G.edges.forEach(([a, b, w]) => {
        const ia = index.get(a), ib = index.get(b);
        if (ia === undefined || ib === undefined || ia === ib) return;
        const strength = Math.max(0.05, Math.min(1, Math.log(1 + w) / Math.log(1 + maxW)));
        links.push({ a: nodes[ia], b: nodes[ib], w, strength });
        nodes[ia].deg++; nodes[ib].deg++;
      });
      state.nodes = nodes; state.links = links; state.alpha = 1; state.hover = null;
      const types = [...new Set(nodes.map((n) => n.n.type))];
      if (legend) legend.innerHTML = types.map((t) => {
        const meta = G.typeMeta[t] || { label: t };
        return `<span><i class="lg-dot" style="background:${colorFor(t)}"></i>${esc(meta.label)}</span>`;
      }).join("");
      const cnt = $("#graphCount");
      if (cnt) cnt.innerHTML = `<b>${fmt(nodes.length)}</b> عقدة · <b>${fmt(links.length)}</b> علاقة`;
      if (emptyEl) emptyEl.hidden = nodes.length > 0;
    }
    function resize() {
      const rect = wrap.getBoundingClientRect();
      state.dpr = Math.min(window.devicePixelRatio || 1, 2);
      state.W = Math.max(300, rect.width); state.H = Math.max(300, rect.height);
      canvas.width = Math.floor(state.W * state.dpr); canvas.height = Math.floor(state.H * state.dpr);
      ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
    }
    function tick() {
      const { nodes, links, W, H } = state, alpha = state.alpha, n = nodes.length, REP = 3600;
      for (let i = 0; i < n; i++) {
        const a = nodes[i];
        for (let j = i + 1; j < n; j++) {
          const b = nodes[j];
          let dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy;
          if (d2 < 1) { dx = (Math.random() - 0.5) * 2; dy = (Math.random() - 0.5) * 2; d2 = 2; }
          const d = Math.sqrt(d2), force = Math.min(10, (REP / d2) * alpha);
          const fx = (dx / d) * force, fy = (dy / d) * force;
          a.vx -= fx; a.vy -= fy; b.vx += fx; b.vy += fy;
          const minD = a.r + b.r + 4;
          if (d < minD) { const push = (minD - d) * 0.35; a.vx -= (dx / d) * push; a.vy -= (dy / d) * push; b.vx += (dx / d) * push; b.vy += (dy / d) * push; }
        }
      }
      for (const l of links) {
        const a = l.a, b = l.b, dx = b.x - a.x, dy = b.y - a.y, d = Math.max(1, Math.hypot(dx, dy));
        const ideal = 265 - 120 * l.strength, k = 0.003 + 0.011 * l.strength, f = (d - ideal) * k * alpha;
        const fx = (dx / d) * f, fy = (dy / d) * f;
        a.vx += fx; a.vy += fy; b.vx -= fx; b.vy -= fy;
      }
      for (const nd of nodes) {
        nd.vx += (W / 2 - nd.x) * 0.0011 * alpha; nd.vy += (H / 2 - nd.y) * 0.0011 * alpha;
        nd.vx *= 0.84; nd.vy *= 0.84;
        const speed = Math.hypot(nd.vx, nd.vy);
        if (speed > 18) { nd.vx = (nd.vx / speed) * 18; nd.vy = (nd.vy / speed) * 18; }
        if (state.drag !== nd) { nd.x += nd.vx; nd.y += nd.vy; }
        nd.x = Math.max(nd.r + 10, Math.min(W - nd.r - 10, nd.x));
        nd.y = Math.max(nd.r + 10, Math.min(H - nd.r - 10, nd.y));
      }
      if (state.drag) { state.drag.x = Math.max(state.drag.r + 10, Math.min(W - state.drag.r - 10, state.drag.x)); state.drag.y = Math.max(state.drag.r + 10, Math.min(H - state.drag.r - 10, state.drag.y)); }
      state.alpha *= 0.985; if (state.alpha < 0.004) state.alpha = 0.004;
    }
    function draw() {
      const { nodes, links, W, H } = state, dark = isDark();
      ctx.clearRect(0, 0, W, H);
      for (const l of links) {
        const a = l.a, b = l.b, alpha = 0.08 + l.strength * 0.42;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
        ctx.strokeStyle = dark ? `rgba(224,189,119,${alpha * 0.9})` : `rgba(14,74,56,${alpha * 0.75})`;
        ctx.lineWidth = 0.6 + l.strength * 2.2; ctx.stroke();
      }
      const sorted = [...nodes].sort((a, b) => (a.deg + a.n.mentions / 100) - (b.deg + b.n.mentions / 100));
      sorted.forEach((nd) => {
        const hover = state.hover === nd, scholar = nd.n.type === "person" || nd.n.type === "book";
        ctx.beginPath(); ctx.arc(nd.x, nd.y, nd.r, 0, Math.PI * 2);
        ctx.fillStyle = scholar ? (dark ? "#e6c477" : "#c79a3f") : colorFor(nd.n.type);
        ctx.globalAlpha = hover ? 1 : 0.9; ctx.fill(); ctx.globalAlpha = 1;
        ctx.lineWidth = hover ? 3 : 1.4; ctx.strokeStyle = dark ? "rgba(8,21,18,.85)" : "rgba(255,255,255,.9)"; ctx.stroke();
        if (hover) { ctx.beginPath(); ctx.arc(nd.x, nd.y, nd.r + 6, 0, Math.PI * 2); ctx.strokeStyle = dark ? "#e6c477" : "#a87a22"; ctx.lineWidth = 1.5; ctx.stroke(); }
      });
      const maxDeg = Math.max(1, ...nodes.map((n) => n.deg));
      ctx.textAlign = "center"; ctx.textBaseline = "top";
      nodes.forEach((nd) => {
        const hover = state.hover === nd, important = hover || nd.r >= 15 || nd.deg >= maxDeg * 0.72;
        if (!important) return;
        ctx.font = `${hover ? "600 12px" : "11px"} "IBM Plex Sans Arabic", "Segoe UI", Tahoma, sans-serif`;
        ctx.lineWidth = 3.5; ctx.strokeStyle = dark ? "rgba(8,22,17,.85)" : "rgba(255,253,248,.92)";
        ctx.strokeText(nd.n.name, nd.x, nd.y + nd.r + 3);
        ctx.fillStyle = hover ? (dark ? "#f0d18f" : "#0e4a38") : (dark ? "#d7e2da" : "#243a2e");
        ctx.fillText(nd.n.name, nd.x, nd.y + nd.r + 3);
      });
    }
    function frame() {
      if (!state.paused) tick();
      draw();
      if (!state.paused && (state.alpha > 0.006 || state.drag || state.hover)) state.raf = requestAnimationFrame(frame); else state.raf = 0;
    }
    function kick() { if (state.paused) { draw(); return; } if (!state.raf) state.raf = requestAnimationFrame(frame); }
    function rebuild() { resize(); build(); kick(); }
    function nodeAt(x, y) {
      let best = null;
      for (const nd of state.nodes) { const d = Math.hypot(nd.x - x, nd.y - y); if (d <= nd.r + 8 && (!best || d < best._d)) { best = nd; best._d = d; } }
      return best;
    }
    const local = (ev) => { const r = canvas.getBoundingClientRect(); return { x: ev.clientX - r.left, y: ev.clientY - r.top }; };
    let down = null;
    canvas.addEventListener("pointerdown", (ev) => {
      const p = local(ev), nd = nodeAt(p.x, p.y); if (!nd) return;
      state.drag = nd; state.hover = nd; down = { x: p.x, y: p.y, t: Date.now(), nd };
      canvas.setPointerCapture(ev.pointerId); state.alpha = Math.max(state.alpha, 0.25); kick();
    });
    canvas.addEventListener("pointermove", (ev) => {
      const p = local(ev);
      if (state.drag) { state.drag.x = p.x; state.drag.y = p.y; state.drag.vx = 0; state.drag.vy = 0; state.alpha = Math.max(state.alpha, 0.2); kick(); }
      else { const nd = nodeAt(p.x, p.y); if (nd !== state.hover) { state.hover = nd; kick(); } }
      if (state.hover) {
        const nd = state.hover, meta = G.typeMeta[nd.n.type] || { label: nd.n.type };
        tip.hidden = false;
        tip.innerHTML = `<b>${esc(nd.n.name)}</b> · ${esc(meta.label)}<br>${fmt(nd.n.mentions)} إشارة${nd.n.sci ? " · " + esc(nd.n.sci) : ""}`;
        const wr = wrap.getBoundingClientRect();
        tip.style.left = Math.max(8, Math.min(p.x + 14, wr.width - 250)) + "px";
        tip.style.top = Math.max(8, Math.min(p.y + 14, wr.height - 80)) + "px";
      } else tip.hidden = true;
    });
    function end(ev) {
      if (state.drag) {
        const nd = state.drag; state.drag = null;
        if (down && down.nd === nd && Date.now() - down.t < 550 && Math.hypot(local(ev).x - down.x, local(ev).y - down.y) < 7) {
          location.href = entityHref(nd.n.id);
        }
        state.alpha = Math.max(state.alpha, 0.08); down = null; kick();
      }
    }
    canvas.addEventListener("pointerup", end);
    canvas.addEventListener("pointercancel", end);
    canvas.addEventListener("pointerleave", () => { if (!state.drag) { state.hover = null; tip.hidden = true; kick(); } });
    let rt; window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { resize(); kick(); }, 160); });
    if (typeSel) typeSel.addEventListener("change", () => { state.type = typeSel.value; rebuild(); });
    if (sizeSel) sizeSel.addEventListener("change", () => { state.size = Number(sizeSel.value) || 90; rebuild(); });
    $("#graphReheat")?.addEventListener("click", () => {
      state.nodes.forEach((nd) => { const a = Math.random() * Math.PI * 2; nd.x = state.W / 2 + Math.cos(a) * 80; nd.y = state.H / 2 + Math.sin(a) * 80; nd.vx = 0; nd.vy = 0; });
      state.alpha = 1; kick();
    });
    $("#graphPause")?.addEventListener("click", (e) => {
      state.paused = !state.paused; wrap.classList.toggle("is-paused", state.paused);
      e.currentTarget.textContent = state.paused ? "تشغيل الحركة" : "إيقاف الحركة";
      if (!state.paused) { state.alpha = Math.max(state.alpha, 0.5); kick(); }
    });
    new MutationObserver(() => { build(); kick(); }).observe(rootEl, { attributes: true, attributeFilter: ["data-theme"] });
    setTimeout(() => {
      resize(); build();
      const io = new IntersectionObserver((ents) => { ents.forEach((en) => { if (en.isIntersecting) { state.alpha = Math.max(state.alpha, 0.6); kick(); } }); }, { threshold: 0.1 });
      io.observe(wrap); kick();
    }, 80);
  }

  // ---- init ---------------------------------------------------------------------
  const page = document.body.dataset.page || "";
  if (["entities", "cards", "hadiths", "quran", "safety", "recipes"].includes(page)) initFilter(page);
  if (page === "search") initSearch();
  if (page === "graph") initGraph();
  // Keyboard shortcut: Ctrl/Cmd+K or "/" on non-search pages jumps to the search page.
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && page !== "search") {
      const a = $("#searchLink"); if (a) { e.preventDefault(); a.click(); }
    }
  });
})();
