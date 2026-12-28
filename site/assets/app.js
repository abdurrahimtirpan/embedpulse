/* EmbedPulse — Gazete Ön Yüz Yönlendiricisi (Hem GitHub Pages hem Yerel Masaüstü Sunucusu ile Uyumlu) */
(function () {
  "use strict";

  const LS_LEARNED = "ep_learned_v1";
  const LS_SAVED = "ep_saved_v1";
  const LS_CUSTOM = "ep_custom_terms_v1";
  const LS_SCALE = "ep_font_scale";

  const SECTION_META = {
    embedded: { title: "Gömülü Sistemler ve Donanım", sub: "Mikrodenetleyiciler, RTOS, RISC-V, FPGA, kartlar ve sürücü mimarileri" },
    software_dev: { title: "Yazılım ve Sistem Mimarisi", sub: "Backend, programlama dilleri, veritabanları, bulut ve geliştirici araçları" },
    ai_data: { title: "Yapay Zeka ve Veri", sub: "Büyük dil modelleri, otonom yazılım ajanları, çıkarım optimizasyonu ve akademik araştırmalar" },
    cyber_sys: { title: "Siber Güvenlik ve Linux", sub: "Çekirdek geliştirmeleri, güvenlik açıkları (CVE), ağ ve sistem güvenliği" },
    TR: { title: "Türkiye Teknoloji ve Savunma Gündemi", sub: "Yerli yazılım ekosistemi, savunma sanayii, AR-GE ve girişim haberleri" },
    saved: { title: "Kaydedilen Haberler", sub: "Daha sonra okumak üzere arşivlediğiniz başlıklar" }
  };

  let IS_LOCAL_SERVER = false;
  let STATE = {
    generated_at: "",
    articles: [],
    terms: [],
    learnedSet: new Set(JSON.parse(localStorage.getItem(LS_LEARNED) || "[]")),
    savedSet: new Set(JSON.parse(localStorage.getItem(LS_SAVED) || "[]")),
    customTerms: JSON.parse(localStorage.getItem(LS_CUSTOM) || "[]"),
    streamFilter: "all",
    cornerIdx: 0,
    searchQuery: ""
  };

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(window._epToast);
    window._epToast = setTimeout(() => el.classList.remove("show"), 2800);
  }

  function persistLocal() {
    localStorage.setItem(LS_LEARNED, JSON.stringify([...STATE.learnedSet]));
    localStorage.setItem(LS_SAVED, JSON.stringify([...STATE.savedSet]));
    localStorage.setItem(LS_CUSTOM, JSON.stringify(STATE.customTerms));
  }

  window.epSetScale = function (val) {
    document.documentElement.style.setProperty("--scale", String(val));
    localStorage.setItem(LS_SCALE, String(val));
    document.querySelectorAll(".fs-btn").forEach((b) => {
      b.classList.toggle("active", parseFloat(b.getAttribute("data-s")) === val);
    });
  };

  function formatTurkishDate(dt) {
    const months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
    const days = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];
    return `${dt.getDate()} ${months[dt.getMonth()]} ${dt.getFullYear()}, ${days[dt.getDay()]}`;
  }

  function catLabel(a) {
    if (a.category === "embedded") return "Gömülü Sistemler";
    if (a.category === "software_dev") return "Yazılım & Mimari";
    if (a.category === "ai_data") return "Yapay Zeka";
    if (a.category === "cyber_sys") return "Güvenlik & Linux";
    return "Türkiye";
  }

  function ageText(a) {
    const d = Number(a.days_old || 0);
    if (d === 0) return "Bugün";
    if (d === 1) return "Dün";
    return `${d} gün önce`;
  }

  function domainOf(url) {
    try {
      const h = new URL(url).hostname.toLowerCase();
      return h.startsWith("www.") ? h.slice(4) : h;
    } catch (_) {
      return "";
    }
  }

  /* Teknik Çizim İllüstrasyonu (IEEE Spectrum / Economist tarzı ince çizgili mühendislik plakası) */
  function buildEditorialSvgPlate(article) {
    const cat = article.category || "embedded";
    const domain = esc(article.source_domain || domainOf(article.url) || article.source_name);
    let diagram = "";

    if (cat === "embedded") {
      diagram = `
        <rect x="230" y="55" width="180" height="130" fill="#fff" stroke="#111" stroke-width="1.8"/>
        <rect x="252" y="75" width="136" height="90" fill="none" stroke="#111" stroke-width="1" stroke-dasharray="4 3"/>
        <text x="320" y="116" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="13" font-weight="700" fill="#111">MCU / RISC-V</text>
        <text x="320" y="136" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="#6e6e6e">RTOS · DMA · MMIO</text>
        <g stroke="#111" stroke-width="1.4">
          <line x1="170" y1="80" x2="230" y2="80"/><line x1="170" y1="105" x2="230" y2="105"/>
          <line x1="170" y1="135" x2="230" y2="135"/><line x1="170" y1="160" x2="230" y2="160"/>
          <line x1="410" y1="80" x2="470" y2="80"/><line x1="410" y1="105" x2="470" y2="105"/>
          <line x1="410" y1="135" x2="470" y2="135"/><line x1="410" y1="160" x2="470" y2="160"/>
          <line x1="270" y1="25" x2="270" y2="55"/><line x1="320" y1="25" x2="320" y2="55"/><line x1="370" y1="25" x2="370" y2="55"/>
          <line x1="270" y1="185" x2="270" y2="215"/><line x1="320" y1="185" x2="320" y2="215"/><line x1="370" y1="185" x2="370" y2="215"/>
        </g>
        <polyline points="40,185 75,185 75,150 110,150 110,185 145,185 145,150 175,150" fill="none" stroke="#c8102e" stroke-width="1.8"/>
        <text x="42" y="140" font-family="JetBrains Mono, monospace" font-size="9.5" fill="#c8102e">CLK / PWM SİNYAL</text>`;
    } else if (cat === "ai_data") {
      diagram = `
        <g stroke="#bfbcba" stroke-width="1">
          <line x1="150" y1="65" x2="310" y2="95"/><line x1="150" y1="120" x2="310" y2="95"/><line x1="150" y1="175" x2="310" y2="95"/>
          <line x1="150" y1="65" x2="310" y2="150"/><line x1="150" y1="120" x2="310" y2="150"/><line x1="150" y1="175" x2="310" y2="150"/>
          <line x1="310" y1="95" x2="480" y2="120"/><line x1="310" y1="150" x2="480" y2="120"/>
        </g>
        <g stroke="#111" stroke-width="1.3">
          <line x1="150" y1="65" x2="310" y2="95"/><line x1="150" y1="120" x2="310" y2="150"/><line x1="310" y1="95" x2="480" y2="120"/>
          <line x1="150" y1="175" x2="310" y2="150"/><line x1="310" y1="150" x2="480" y2="120"/>
        </g>
        <circle cx="150" cy="65" r="14" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <circle cx="150" cy="120" r="14" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <circle cx="150" cy="175" r="14" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <circle cx="310" cy="95" r="17" fill="#fff" stroke="#c8102e" stroke-width="2"/>
        <circle cx="310" cy="150" r="17" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <rect x="465" y="102" width="110" height="36" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <text x="520" y="124" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700" fill="#111">ÇIKARIM</text>`;
    } else {
      diagram = `
        <rect x="80" y="75" width="130" height="90" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <text x="145" y="118" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="700" fill="#111">İSTEMCİ / KOD</text>
        <text x="145" y="136" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" fill="#6e6e6e">REST · gRPC</text>
        <line x1="210" y1="120" x2="275" y2="120" stroke="#c8102e" stroke-width="2"/>
        <rect x="275" y="65" width="145" height="110" fill="#fff" stroke="#111" stroke-width="1.8"/>
        <text x="347" y="115" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700" fill="#111">SİSTEM & ÇEKİRDEK</text>
        <text x="347" y="135" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" fill="#6e6e6e">Linux · Container</text>
        <line x1="420" y1="120" x2="480" y2="120" stroke="#111" stroke-width="1.6"/>
        <rect x="480" y="82" width="110" height="76" fill="#fff" stroke="#111" stroke-width="1.6"/>
        <text x="535" y="124" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700" fill="#111">VERİ / BELLEK</text>`;
    }

    return `
      <div class="editorial-plate">
        <svg viewBox="0 0 640 235" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Teknik şema">
          <defs>
            <pattern id="epGrid" width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#e5e2d9" stroke-width="0.8"/>
            </pattern>
          </defs>
          <rect width="640" height="235" fill="url(#epGrid)"/>
          ${diagram}
        </svg>
        <div class="plate-caption">
          <span>TEKNİK ŞEMA · ${esc(catLabel(article).toUpperCase())}</span>
          <span>Kaynak: ${domain}</span>
        </div>
      </div>`;
  }

  function getAllTerms() {
    return [...STATE.terms, ...STATE.customTerms];
  }

  function getUnlearnedTerms() {
    const todayKeys = new Set();
    STATE.articles.forEach((a) => {
      if (Number(a.days_old || 0) === 0) {
        (a.matched_terms || []).forEach((k) => todayKeys.add(k));
      }
    });
    return getAllTerms()
      .filter((t) => !STATE.learnedSet.has(t.term_key))
      .sort((a, b) => {
        const ah = todayKeys.has(a.term_key) ? 0 : 1;
        const bh = todayKeys.has(b.term_key) ? 0 : 1;
        if (ah !== bh) return ah - bh;
        return (a.step_order || 50) - (b.step_order || 50);
      });
  }

  /* Harici link açıcı: Yerel masaüstü sunucusunda /api/open_url destekler, web'de yeni sekme açar */
  window.epOpenSource = async function (ev, url) {
    if (!url) return true;
    if (IS_LOCAL_SERVER) {
      if (ev) {
        ev.preventDefault();
        ev.stopPropagation();
      }
      try {
        const r = await fetch("/api/open_url", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url })
        });
        const d = await r.json();
        if (d && d.ok) return false;
      } catch (_) {}
      window.open(url, "_blank", "noopener,noreferrer");
      return false;
    }
    return true;
  };

  window.epToggleLearn = async function (termKey, flag) {
    if (flag) STATE.learnedSet.add(termKey);
    else STATE.learnedSet.delete(termKey);
    persistLocal();

    if (IS_LOCAL_SERVER) {
      try {
        await fetch("/api/terms/learn", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ term_key: termKey, learned: flag })
        });
      } catch (_) {}
    }
    showToast(flag ? "Kavram öğrenildi olarak işaretlendi ve gizlendi." : "Kavram tekrar sözlük listesine alındı.");
    renderRoute();
  };

  window.epToggleSave = async function (articleId) {
    if (STATE.savedSet.has(articleId)) STATE.savedSet.delete(articleId);
    else STATE.savedSet.add(articleId);
    persistLocal();

    if (IS_LOCAL_SERVER) {
      try {
        await fetch("/api/articles/save", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: articleId })
        });
      } catch (_) {}
    }
    renderHeaderCounts();
    renderRoute();
  };

  window.epStepCorner = function (delta) {
    const list = getUnlearnedTerms();
    if (!list.length) return;
    STATE.cornerIdx = (STATE.cornerIdx + delta + list.length) % list.length;
    const slot = document.getElementById("sideColSlot");
    if (slot) slot.innerHTML = buildSidebarHtml();
  };

  window.epFocusTerm = function (termKey) {
    const list = getUnlearnedTerms();
    const pos = list.findIndex((t) => t.term_key === termKey);
    if (pos >= 0) {
      STATE.cornerIdx = pos;
      const slot = document.getElementById("sideColSlot");
      if (slot) {
        slot.innerHTML = buildSidebarHtml();
        const box = document.getElementById("explainerCorner");
        if (box) box.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    } else {
      window.location.hash = "#/sozluk";
    }
  };

  window.epSetStreamFilter = function (mode) {
    STATE.streamFilter = mode;
    renderRoute();
  };

  window.epTriggerLocalRefresh = async function () {
    if (!IS_LOCAL_SERVER) return;
    showToast("Güncel haber kaynakları taranıyor...");
    try {
      await fetch("/api/refresh", { method: "POST" });
      await loadData();
      showToast("Güncel haberler yüklendi.");
    } catch (_) {
      showToast("Güncelleme sırasında bağlantı hatası oluştu.");
    }
  };

  /* SAĞ SÜTUN: ÖNE ÇIKANLAR (1-5) + TEKNİK KAVRAM KÖŞESİ */
  function buildSidebarHtml() {
    const topFive = STATE.articles.slice(0, 5);
    const rankedHtml = topFive
      .map(
        (a) => `
        <li>
          <div>
            <span class="kicker">${esc(catLabel(a))}</span>
            <h4><a class="hl" href="#/haber/${esc(a.id)}">${esc(a.title)}</a></h4>
            <div class="byline-meta"><strong>${esc(a.source_name)}</strong> · ${ageText(a)}</div>
          </div>
        </li>`
      )
      .join("");

    const unlearned = getUnlearnedTerms();
    let cornerHtml = "";
    if (!unlearned.length) {
      cornerHtml = `
        <div class="explainer-box" id="explainerCorner">
          <div class="exp-eyebrow"><span>TEKNİK KAVRAM KÖŞESİ</span></div>
          <h4>Tüm Kavramlar Tamamlandı</h4>
          <p class="exp-def">Sözlükteki tüm aktif konuları öğrendiniz. Arşivi görüntülemek veya yeni terim eklemek için sözlük sayfasına gidebilirsiniz.</p>
          <a class="ext-link" href="#/sozluk">Mühendislik Sözlüğü →</a>
        </div>`;
    } else {
      if (STATE.cornerIdx >= unlearned.length) STATE.cornerIdx = 0;
      const t = unlearned[STATE.cornerIdx];
      cornerHtml = `
        <div class="explainer-box" id="explainerCorner">
          <div class="exp-eyebrow">
            <span>TEKNİK KAVRAM KÖŞESİ</span>
            <span>${STATE.cornerIdx + 1} / ${unlearned.length}</span>
          </div>
          <h4>${esc(t.title)}</h4>
          ${t.analogy ? `<p class="exp-analogy">${esc(t.analogy)}</p>` : ""}
          <p class="exp-def">${esc(t.short_def)}</p>
          ${t.code_snippet ? `<pre class="exp-code">${esc(t.code_snippet)}</pre>` : ""}
          <label class="check-row">
            <input type="checkbox" onchange="epToggleLearn('${esc(t.term_key)}', true)" />
            <span>Öğrendim, bir daha gösterme</span>
          </label>
          <div class="exp-nav">
            <div>
              <button class="plain-btn" onclick="epStepCorner(-1)">‹ Önceki</button>
              <button class="plain-btn" onclick="epStepCorner(1)">Sonraki ›</button>
            </div>
            <a class="ext-link" href="#/sozluk">Tüm Sözlük →</a>
          </div>
        </div>`;
    }

    return `
      <div class="aside-block">
        <div class="sec-header" style="margin-bottom:8px;">
          <h2>Öne Çıkan Başlıklar</h2>
        </div>
        <ol class="ranked-list">${rankedHtml}</ol>
      </div>
      <div class="aside-block">
        ${cornerHtml}
      </div>`;
  }

  /* ANA SAYFA (MANŞET + SÜRMANŞET + BÖLÜMLER + KADEMELİ AKIŞ) */
  function renderFrontPage() {
    const q = STATE.searchQuery.trim().toLowerCase();
    if (q) {
      return renderSectionList("search", `Arama Sonuçları: "${STATE.searchQuery}"`, "Başlık, özet ve temel kavram notlarında eşleşen haberler");
    }

    const all = STATE.articles;
    if (!all.length) {
      return `<p style="padding:40px 0;color:var(--muted);">Henüz yüklü haber bulunmuyor.</p>`;
    }

    const lead = all[0];
    const subleads = all.slice(1, 4);
    const usedTopIds = new Set([lead.id, ...subleads.map((s) => s.id)]);

    const embStories = all.filter((a) => a.category === "embedded" && !usedTopIds.has(a.id)).slice(0, 3);
    const swAiStories = all.filter((a) => (a.category === "software_dev" || a.category === "ai_data") && !usedTopIds.has(a.id)).slice(0, 3);
    const trStories = all.filter((a) => a.region === "TR" && !usedTopIds.has(a.id)).slice(0, 3);

    const streamList = all.filter((a) => {
      if (STATE.streamFilter === "today") return Number(a.days_old || 0) === 0;
      if (STATE.streamFilter === "older") return Number(a.days_old || 0) > 0;
      return true;
    });

    const renderThreeCols = (items) =>
      `<div class="cols-3">` +
      items
        .map(
          (a) => `
          <article class="col-story">
            <div>
              <span class="kicker">${esc(catLabel(a))}<span class="age-note">· ${ageText(a)}</span></span>
              <h3><a class="hl" href="#/haber/${esc(a.id)}">${esc(a.title)}</a></h3>
              <p class="summary-text">${esc(a.tldr_summary || a.summary)}</p>
            </div>
            <div class="byline-meta"><strong>${esc(a.source_name)}</strong></div>
          </article>`
        )
        .join("") +
      `</div>`;

    const leadOutUrl = lead.translated_url || lead.url;

    const mainHtml = `
      <section class="front-top">
        <article class="lead-story">
          <a href="#/haber/${esc(lead.id)}">${buildEditorialSvgPlate(lead)}</a>
          <span class="kicker">${esc(catLabel(lead))} · ${lead.region === "TR" ? "TÜRKİYE" : "DÜNYA"}<span class="age-note">· ${ageText(lead)}</span></span>
          <h1><a class="hl" href="#/haber/${esc(lead.id)}">${esc(lead.title)}</a></h1>
          <p class="spot">${esc(lead.tldr_summary || lead.summary)}</p>
          ${
            lead.beginner_guide
              ? `<div class="lead-tutor"><strong>Temelden Arka Plan</strong>${esc(lead.beginner_guide)}</div>`
              : ""
          }
          <div class="byline-meta">
            <strong>${esc(lead.source_name)}</strong> ·
            <a class="ext-link" href="#/haber/${esc(lead.id)}">Haberin Detayı</a> ·
            <a class="ext-link" href="${esc(leadOutUrl)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(leadOutUrl)}')">
              ${lead.region === "TR" ? "Kaynağa Git ↗" : "Kaynağı Türkçe Aç ↗"}
            </a>
          </div>
        </article>

        <div class="sublead-col">
          ${subleads
            .map(
              (a) => `
              <article class="sublead-item">
                <span class="kicker">${esc(catLabel(a))}<span class="age-note">· ${ageText(a)}</span></span>
                <h2><a class="hl" href="#/haber/${esc(a.id)}">${esc(a.title)}</a></h2>
                <p>${esc(a.tldr_summary || a.summary)}</p>
                <div class="byline-meta"><strong>${esc(a.source_name)}</strong></div>
              </article>`
            )
            .join("")}
        </div>
      </section>

      ${
        embStories.length
          ? `<section class="news-section">
              <div class="sec-header">
                <h2>Gömülü Sistemler ve Donanım</h2>
                <a href="#/kategori/embedded">Tümünü Gör →</a>
              </div>
              ${renderThreeCols(embStories)}
            </section>`
          : ""
      }

      ${
        swAiStories.length
          ? `<section class="news-section">
              <div class="sec-header">
                <h2>Yazılım Mimarisi ve Yapay Zeka</h2>
                <a href="#/kategori/software_dev">Tümünü Gör →</a>
              </div>
              ${renderThreeCols(swAiStories)}
            </section>`
          : ""
      }

      ${
        trStories.length
          ? `<section class="news-section">
              <div class="sec-header">
                <h2>Türkiye Teknoloji ve Savunma Gündemi</h2>
                <a href="#/kategori/TR">Tümünü Gör →</a>
              </div>
              ${renderThreeCols(trStories)}
            </section>`
          : ""
      }

      <section class="news-section">
        <div class="sec-header">
          <h2>Tüm Haber Akışı (7 Günlük Kademeli Arşiv)</h2>
        </div>
        <div class="stream-controls">
          <span>Filtre:</span>
          <span class="filter-link ${STATE.streamFilter === "all" ? "active" : ""}" onclick="epSetStreamFilter('all')">Kademeli Tümü (${all.length})</span>
          <span class="filter-link ${STATE.streamFilter === "today" ? "active" : ""}" onclick="epSetStreamFilter('today')">Bugün Eklenenler</span>
          <span class="filter-link ${STATE.streamFilter === "older" ? "active" : ""}" onclick="epSetStreamFilter('older')">Önceki Günler</span>
        </div>
        <div>
          ${streamList.map(renderStreamRow).join("")}
        </div>
      </section>`;

    return `
      <div class="broadsheet">
        <div class="main-col">${mainHtml}</div>
        <aside class="side-col" id="sideColSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  function renderStreamRow(a) {
    const outUrl = a.translated_url || a.url;
    const unlearnedTags = (a.matched_terms || [])
      .filter((k) => !STATE.learnedSet.has(k))
      .slice(0, 4)
      .map((k) => `<span class="term-ref" onclick="epFocusTerm('${esc(k)}')">Kavram: ${esc(k)}</span>`)
      .join("");

    return `
      <article class="stream-row">
        <div class="stream-time">
          <span class="${Number(a.days_old || 0) === 0 ? "fresh" : ""}">${ageText(a)}</span>
          <span>${esc(a.first_seen_date || "")}</span>
        </div>
        <div class="stream-body">
          <span class="kicker">${esc(catLabel(a))} · ${a.region === "TR" ? "TÜRKİYE" : "DÜNYA"}</span>
          <h3><a class="hl" href="#/haber/${esc(a.id)}">${esc(a.title)}</a></h3>
          <p class="stream-summary"><span class="sum-label">Özet:</span>${esc(a.tldr_summary || a.summary)}</p>
          ${
            a.beginner_guide
              ? `<div class="stream-explainer"><b>Temelden Not:</b> ${esc(a.beginner_guide)}</div>`
              : ""
          }
          <div class="stream-links">
            <span class="byline-meta" style="margin:0;"><strong>${esc(a.source_name)}</strong></span>
            <a class="ext-link" href="#/haber/${esc(a.id)}">Detaylı Oku</a>
            <a class="ext-link" href="${esc(outUrl)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(outUrl)}')">
              ${a.region === "TR" ? "Kaynağa Git ↗" : "Kaynağı Türkçe Aç ↗"}
            </a>
            ${unlearnedTags}
          </div>
        </div>
      </article>`;
  }

  /* KATEGORİ VE ARAMA LİSTESİ */
  function renderSectionList(catKey, customTitle, customSub) {
    const meta = SECTION_META[catKey] || { title: customTitle || "Haberler", sub: customSub || "" };
    const q = STATE.searchQuery.trim().toLowerCase();

    const filtered = STATE.articles.filter((a) => {
      if (catKey === "search") {
        return `${a.title} ${a.tldr_summary} ${a.beginner_guide} ${a.source_name}`.toLowerCase().includes(q);
      }
      if (catKey === "TR") return a.region === "TR";
      if (catKey === "saved") return STATE.savedSet.has(a.id);
      return a.category === catKey;
    });

    const listHtml = filtered.length
      ? filtered.map(renderStreamRow).join("")
      : `<p style="padding:32px 0;color:var(--muted);font-family:var(--serif);font-size:1.1rem;">Bu bölümde gösterilecek haber bulunamadı.</p>`;

    return `
      <div class="broadsheet">
        <div class="main-col">
          <div class="section-banner">
            <h1>${esc(meta.title)}</h1>
            <p>${esc(meta.sub)} (${filtered.length} haber)</p>
          </div>
          ${listHtml}
        </div>
        <aside class="side-col" id="sideColSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  /* TAM SAYFA HABER DETAY GÖRÜNÜMÜ */
  function renderArticleDetail(articleId) {
    const a = STATE.articles.find((x) => x.id === articleId);
    if (!a) {
      return `<p style="padding:40px 0;">Aradığınız haber bulunamadı. <a class="ext-link" href="#/">Ana sayfaya dön →</a></p>`;
    }

    const isSaved = STATE.savedSet.has(a.id);
    const outTr = a.translated_url || a.url;
    const dom = a.source_domain || domainOf(a.url) || a.source_name;

    const termMap = new Map(getUnlearnedTerms().map((t) => [t.term_key, t]));
    const matchedTerms = (a.matched_terms || []).map((k) => termMap.get(k)).filter(Boolean);

    const bodyParagraphs = a.detailed_content
      ? String(a.detailed_content)
          .split(/\n{2,}/)
          .map((p) => p.trim())
          .filter(Boolean)
          .map((p) => `<p>${esc(p)}</p>`)
          .join("")
      : "";

    const related = STATE.articles
      .filter((x) => x.id !== a.id && (x.category === a.category || x.region === a.region))
      .slice(0, 3);

    return `
      <div class="broadsheet">
        <div class="main-col">
          <article class="article-view">
            <div class="breadcrumbs">
              <a href="#/">Manşet</a> / <a href="#/kategori/${esc(a.region === "TR" ? "TR" : a.category)}">${esc(catLabel(a))}</a>
            </div>
            <span class="kicker">${esc(catLabel(a))} · ${a.region === "TR" ? "TÜRKİYE" : "DÜNYA"} · ${ageText(a).toUpperCase()}</span>
            <h1>${esc(a.title)}</h1>
            ${
              a.original_title && a.original_title !== a.title
                ? `<div class="orig-headline">Orijinal Başlık: ${esc(a.original_title)}</div>`
                : ""
            }

            <div class="article-toolbar">
              <div><strong>Kaynak:</strong> ${esc(a.source_name)} (${esc(dom)}) · <strong>Tarih:</strong> ${esc(a.first_seen_date || "")}</div>
              <button class="plain-btn" onclick="epToggleSave('${esc(a.id)}')">
                ${isSaved ? "✓ Arşivde Kayıtlı" : "+ Arşive Kaydet"}
              </button>
            </div>

            ${buildEditorialSvgPlate(a)}

            <h2 class="article-subhead" style="margin-top:6px;">Haber Özeti</h2>
            <p class="article-lede">${esc(a.tldr_summary || a.summary)}</p>

            ${
              a.beginner_guide
                ? `<h2 class="article-subhead">Temelden Arka Plan: Bu Konu Nedir?</h2>
                   <div class="article-prose"><p>${esc(a.beginner_guide)}</p></div>`
                : ""
            }

            ${
              bodyParagraphs
                ? `<h2 class="article-subhead">Haber Detayı</h2>
                   <div class="article-prose">${bodyParagraphs}</div>`
                : ""
            }

            ${
              (a.key_points || []).length
                ? `<h2 class="article-subhead">Mühendislik Analizi ve Çalışma Notları</h2>
                   <ul class="article-points">
                     ${a.key_points.map((pt) => `<li>${esc(pt)}</li>`).join("")}
                   </ul>`
                : ""
            }

            <div class="publisher-callout">
              <p><strong>Birincil Kaynak:</strong> Bu haber <strong>${esc(a.source_name)}</strong> tarafından yayınlanmıştır. Yazının tamamını yayıncının kendi sayfasında okumak için aşağıdaki bağlantıları kullanabilirsiniz:</p>
              <div class="callout-actions">
                <a class="btn-crimson" href="${esc(outTr)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(outTr)}')">
                  ${a.region === "TR" ? `Kaynağa Git (${esc(dom)}) →` : `Kaynağı Türkçe Sayfa Olarak Oku (${esc(dom)}) →`}
                </a>
                ${
                  a.region !== "TR" && a.translated_url && a.translated_url !== a.url
                    ? `<a class="btn-outline" href="${esc(a.url)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(a.url)}')">Orijinal Dilde Aç (EN) →</a>`
                    : ""
                }
              </div>
            </div>

            ${
              matchedTerms.length
                ? `<h2 class="article-subhead">Bu Haberde Geçen Teknik Kavramlar</h2>
                   ${matchedTerms
                     .map(
                       (t) => `
                       <div class="dict-entry" style="padding:14px 0;">
                         <span class="step-tag">${esc(t.category)} · ${esc(t.difficulty)}</span>
                         <h3 style="font-size:1.25rem;">${esc(t.title)}</h3>
                         ${t.analogy ? `<p class="analogy-p">${esc(t.analogy)}</p>` : ""}
                         <p class="tech-p">${esc(t.short_def)}</p>
                         ${t.code_snippet ? `<pre>${esc(t.code_snippet)}</pre>` : ""}
                         <label class="check-row" style="border-top:0;padding-top:2px;">
                           <input type="checkbox" onchange="epToggleLearn('${esc(t.term_key)}', true)" />
                           <span>Bu kavramı öğrendim, bir daha gösterme</span>
                         </label>
                       </div>`
                     )
                     .join("")}`
                : ""
            }

            ${
              related.length
                ? `<h2 class="article-subhead">İlgili Diğer Haberler</h2>
                   <div class="cols-3" style="margin-top:14px;">
                     ${related
                       .map(
                         (r) => `
                         <div class="col-story">
                           <div>
                             <span class="kicker">${esc(catLabel(r))}</span>
                             <h3><a class="hl" href="#/haber/${esc(r.id)}">${esc(r.title)}</a></h3>
                           </div>
                           <div class="byline-meta"><strong>${esc(r.source_name)}</strong></div>
                         </div>`
                       )
                       .join("")}
                   </div>`
                : ""
            }
          </article>
        </div>
        <aside class="side-col" id="sideColSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  /* MÜHENDİSLİK SÖZLÜĞÜ VE TEMELDEN DERSLER SAYFASI */
  function renderDictionaryPage() {
    const allTerms = getAllTerms();
    const unlearned = getUnlearnedTerms().slice().sort((a, b) => (a.step_order || 50) - (b.step_order || 50));
    const learned = allTerms.filter((t) => STATE.learnedSet.has(t.term_key));
    const pct = allTerms.length ? Math.round((learned.length / allTerms.length) * 100) : 0;

    return `
      <div class="broadsheet">
        <div class="main-col">
          <div class="section-banner">
            <h1>Mühendislik Sözlüğü ve Temelden Dersler</h1>
            <p>Gömülü sistemler ve yazılım mühendisliğinin temel kavramları — günlük hayattan benzetmeler, kod örnekleri ve kendini sınama sorularıyla.</p>
          </div>

          <div class="dict-progress">
            <div style="flex:1;min-width:220px;">
              <strong>İlerleme Durumu:</strong> ${learned.length} / ${allTerms.length} kavram tamamlandı (%${pct})
              <div class="p-track"><div class="p-fill" style="width:${pct}%"></div></div>
            </div>
            <div style="display:flex;gap:8px;">
              <button class="plain-btn" onclick="document.getElementById('addTermBox').style.display='block'">+ Yeni Kavram Ekle</button>
              <button class="plain-btn" onclick="epExportBackup()">İlerlemeyi Yedekle / Yükle</button>
            </div>
          </div>

          <div id="addTermBox" class="inline-form" style="display:none;">
            <h4>Kişisel Çalışma Kavramı Ekle</h4>
            <input id="ntTitle" class="form-input" placeholder="Kavram başlığı (örn: Pointer, Thread, DMA)" />
            <input id="ntCat" class="form-input" value="Temel Mühendislik" placeholder="Alan / Kategori" />
            <textarea id="ntAnalogy" class="form-input" rows="2" placeholder="Günlük hayattan benzetme (isteğe bağlı)"></textarea>
            <textarea id="ntDef" class="form-input" rows="3" placeholder="Açıklaması..."></textarea>
            <div style="display:flex;gap:8px;">
              <button class="btn-crimson" onclick="epSaveCustomTerm()">Kaydet</button>
              <button class="btn-outline" onclick="document.getElementById('addTermBox').style.display='none'">Vazgeç</button>
            </div>
          </div>

          <div id="backupBox" class="inline-form" style="display:none;">
            <h4>İlerlemeyi Başka Cihaza Aktar</h4>
            <p style="font-size:0.85rem;color:var(--muted);margin-bottom:8px;">Aşağıdaki metni kopyalayıp telefon veya başka bilgisayarda buraya yapıştırarak ilerlemenizi eşitleyebilirsiniz:</p>
            <textarea id="backupArea" class="form-input" rows="3" style="font-family:var(--mono);font-size:0.8rem;"></textarea>
            <div style="display:flex;gap:8px;">
              <button class="btn-crimson" onclick="epApplyBackup()">Kodu Yükle</button>
              <button class="btn-outline" onclick="document.getElementById('backupBox').style.display='none'">Kapat</button>
            </div>
          </div>

          ${
            unlearned.length
              ? unlearned
                  .map(
                    (t, idx) => `
                    <article class="dict-entry">
                      <span class="step-tag">DERS ${t.step_order || idx + 1} · ${esc(t.category)} · ${esc(t.difficulty)}</span>
                      <h3>${esc(t.title)}</h3>
                      ${t.analogy ? `<p class="analogy-p"><strong>Temel Mantık:</strong> ${esc(t.analogy)}</p>` : ""}
                      <p class="tech-p"><strong>Teknik Tanım:</strong> ${esc(t.short_def)}</p>
                      ${t.code_snippet ? `<pre>${esc(t.code_snippet)}</pre>` : ""}
                      <p class="tech-p"><strong>Uygulama Alanı:</strong> ${esc(t.deep_dive)}</p>
                      ${
                        t.quiz_question
                          ? `<details>
                               <summary>Kendini Sına: ${esc(t.quiz_question)}</summary>
                               <p>${esc(t.quiz_answer)}</p>
                             </details>`
                          : ""
                      }
                      <label class="check-row" style="border-top:0;">
                        <input type="checkbox" onchange="epToggleLearn('${esc(t.term_key)}', true)" />
                        <span>Bu konuyu öğrendim — listeden ve haberlerden gizle</span>
                      </label>
                    </article>`
                  )
                  .join("")
              : `<p style="padding:28px 0;font-family:var(--serif);font-size:1.15rem;">Aktif listedeki tüm kavramları tamamladınız.</p>`
          }

          ${
            learned.length
              ? `<div style="margin-top:32px;">
                   <div class="sec-header"><h2>Tamamlanan ve Gizlenen Kavramlar (${learned.length})</h2></div>
                   ${learned
                     .map(
                       (t) => `
                       <div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--rule);font-size:0.9rem;">
                         <span><strong>${esc(t.title)}</strong> <span style="color:var(--muted);">(${esc(t.category)})</span></span>
                         <button class="plain-btn" onclick="epToggleLearn('${esc(t.term_key)}', false)">Tekrar Göster</button>
                       </div>`
                     )
                     .join("")}
                 </div>`
              : ""
          }
        </div>
        <aside class="side-col" id="sideColSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  function renderPolicyPage() {
    return `
      <div class="article-view" style="max-width:760px;">
        <div class="section-banner">
          <h1>Yayın İlkeleri, Telif Hakkı ve Açık RSS Politikası</h1>
        </div>
        <div class="article-prose">
          <p><strong>1. Tam Metin ve Görsel Kopyalamama İlkesi:</strong> EmbedPulse, yayıncıların halka açık RSS beslemelerini indeksleyen kar amacı gütmeyen bir bilgisayar mühendisliği eğitim yayınıdır. Kaynak sitelerdeki makalelerin tam metinleri veya telifli fotoğrafları kopyalanmaz.</p>
          <p><strong>2. Özgün Eğitim Notları ve Doğrudan Kaynak Yönlendirmesi:</strong> Başlıkların altındaki <em>"Temelden Arka Plan"</em> açıklamaları ve <em>"Mühendislik Sözlüğü"</em> maddeleri öğrenciler için özgün eğitim materyali olarak hazırlanmıştır. Haberin tamamını okumak isteyen okuyucular doğrudan ilgili yayıncının resmi web sayfasına yönlendirilir.</p>
          <p><strong>3. Yayıncı Kaldırma (Opt-Out) Hakkı:</strong> RSS beslemesinin bu dizinde yer almasını istemeyen içerik sağlayıcılar GitHub deposundaki <em>Issues</em> bölümü üzerinden bildirimde bulunduğunda kaynak listesinden derhal çıkarılır.</p>
        </div>
      </div>`;
  }

  window.epSaveCustomTerm = async function () {
    const title = document.getElementById("ntTitle").value.trim();
    const category = document.getElementById("ntCat").value.trim() || "Temel Mühendislik";
    const analogy = document.getElementById("ntAnalogy").value.trim();
    const short_def = document.getElementById("ntDef").value.trim();
    if (!title || !short_def) {
      showToast("Lütfen başlık ve açıklama girin.");
      return;
    }
    const item = {
      term_key: "ozel-" + Date.now(),
      title,
      category,
      difficulty: "Kişisel Not",
      analogy,
      short_def,
      deep_dive: "Kişisel çalışma notu.",
      step_order: 40
    };
    STATE.customTerms.push(item);
    persistLocal();
    if (IS_LOCAL_SERVER) {
      try {
        await fetch("/api/terms/add", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title, category, analogy, short_def })
        });
      } catch (_) {}
    }
    showToast("Yeni kavram sözlüğe eklendi.");
    renderRoute();
  };

  window.epExportBackup = function () {
    const box = document.getElementById("backupBox");
    const area = document.getElementById("backupArea");
    box.style.display = "block";
    area.value = JSON.stringify({
      learned: [...STATE.learnedSet],
      saved: [...STATE.savedSet],
      custom: STATE.customTerms
    });
  };

  window.epApplyBackup = function () {
    try {
      const data = JSON.parse(document.getElementById("backupArea").value.trim());
      if (Array.isArray(data.learned)) STATE.learnedSet = new Set(data.learned);
      if (Array.isArray(data.saved)) STATE.savedSet = new Set(data.saved);
      if (Array.isArray(data.custom)) STATE.customTerms = data.custom;
      persistLocal();
      showToast("İlerleme verisi yüklendi.");
      renderRoute();
    } catch (_) {
      showToast("Geçersiz yedek kodu.");
    }
  };

  function renderHeaderCounts() {
    const savedEl = document.getElementById("savedCountLabel");
    if (savedEl) savedEl.textContent = `Arşiv (${STATE.savedSet.size})`;

    const wireEl = document.getElementById("wireItemsSlot");
    if (wireEl) {
      const fresh = STATE.articles.slice(0, 5);
      wireEl.innerHTML = fresh
        .map((a, i) => `${i > 0 ? '<span class="wire-bull">/</span>' : ""}<a class="wire-item" href="#/haber/${esc(a.id)}">${esc(a.title)}</a>`)
        .join("");
    }
  }

  function updateActiveNav(hash) {
    document.querySelectorAll(".nav-links a").forEach((a) => {
      const href = a.getAttribute("href");
      a.classList.toggle("active", href === hash || (hash === "" && href === "#/"));
    });
  }

  function renderRoute() {
    const hash = window.location.hash || "#/";
    updateActiveNav(hash);
    const root = document.getElementById("appRoot");
    if (!root) return;

    if (hash.startsWith("#/haber/")) {
      const id = decodeURIComponent(hash.slice("#/haber/".length));
      root.innerHTML = renderArticleDetail(id);
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    if (hash.startsWith("#/kategori/")) {
      const cat = decodeURIComponent(hash.slice("#/kategori/".length));
      root.innerHTML = renderSectionList(cat);
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    if (hash === "#/sozluk") {
      root.innerHTML = renderDictionaryPage();
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    if (hash === "#/ilkeler") {
      root.innerHTML = renderPolicyPage();
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    root.innerHTML = renderFrontPage();
  }

  async function loadData() {
    // 1. Önce yerel masaüstü sunucusu (/api/state) var mı kontrol et; yoksa statik data/feed.json oku
    try {
      const apiRes = await fetch("/api/state", { cache: "no-store" });
      if (apiRes.ok && (apiRes.headers.get("content-type") || "").includes("application/json")) {
        const d = await apiRes.json();
        IS_LOCAL_SERVER = true;
        STATE.articles = d.articles || [];
        const allT = [...(d.active_terms || []), ...(d.learned_terms || [])];
        STATE.terms = allT;
        (d.learned_terms || []).forEach((t) => STATE.learnedSet.add(t.term_key));
        STATE.articles.forEach((a) => {
          if (a.is_saved) STATE.savedSet.add(a.id);
        });
        STATE.generated_at = (d.run && d.run.created_at) || "";
        const localBtn = document.getElementById("localRefreshLink");
        if (localBtn) localBtn.style.display = "inline";
        if (d.needs_refresh && !d.is_refreshing) {
          epTriggerLocalRefresh();
        }
      } else {
        throw new Error("static");
      }
    } catch (_) {
      IS_LOCAL_SERVER = false;
      const feedRes = await fetch(`./data/feed.json?t=${Date.now()}`);
      const feed = await feedRes.json();
      STATE.articles = feed.articles || [];
      STATE.terms = feed.curriculum_terms || [];
      STATE.generated_at = feed.generated_at || "";
    }

    const updEl = document.getElementById("editionUpdateLabel");
    if (updEl && STATE.generated_at) {
      updEl.textContent = "Son Güncelleme: " + STATE.generated_at.replace("T", " ").slice(0, 16);
    }

    const countEl = document.getElementById("mastCountLabel");
    if (countEl) {
      const unlearnedCnt = getUnlearnedTerms().length;
      countEl.innerHTML = `<strong>GÜNCEL SAYI</strong>${STATE.articles.length} aktif haber · ${unlearnedCnt} yeni kavram`;
    }

    renderHeaderCounts();
    renderRoute();
  }

  document.addEventListener("DOMContentLoaded", () => {
    const dtEl = document.getElementById("todayDateLabel");
    if (dtEl) dtEl.textContent = formatTurkishDate(new Date());

    const savedScale = parseFloat(localStorage.getItem(LS_SCALE) || "1");
    if (savedScale) window.epSetScale(savedScale);

    const searchInput = document.getElementById("globalSearchInput");
    if (searchInput) {
      searchInput.addEventListener("input", (e) => {
        STATE.searchQuery = e.target.value;
        if (window.location.hash !== "#/") window.location.hash = "#/";
        else renderRoute();
      });
    }

    window.addEventListener("hashchange", renderRoute);
    loadData();
  });
})();
