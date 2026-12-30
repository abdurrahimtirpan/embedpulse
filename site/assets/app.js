/* EmbedPulse — Ferah, Net Hatlı Editoryal Akış ve Sözlük Yönlendiricisi */
(function () {
  "use strict";

  const LS_LEARNED = "ep_learned_v1";
  const LS_SAVED = "ep_saved_v1";
  const LS_CUSTOM = "ep_custom_terms_v1";
  const LS_SCALE = "ep_font_scale";

  const SECTION_META = {
    embedded: { title: "Gömülü Sistemler ve Donanım", sub: "Mikrodenetleyiciler, RTOS, RISC-V, FPGA, kartlar ve sürücü mimarileri" },
    software_dev: { title: "Yazılım ve Sistem Mimarisi", sub: "Backend, programlama dilleri, veritabanları, bulut ve geliştirici araçları" },
    ai_data: { title: "Yapay Zeka ve Veri", sub: "Dil modelleri, yazılım ajanları, çıkarım optimizasyonu ve araştırmalar" },
    cyber_sys: { title: "Siber Güvenlik ve Linux", sub: "Çekirdek geliştirmeleri, güvenlik açıkları ve sistem güvenliği" },
    TR: { title: "Türkiye Teknoloji Gündemi", sub: "Yerli yazılım ekosistemi, savunma sanayii ve AR-GE gelişmeleri" },
    saved: { title: "Kaydedilen Haberler", sub: "Daha sonra okumak üzere ayırdığınız haberler" }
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

  function esc(s) {
    return String(s || "")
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
    window._epToast = setTimeout(() => el.classList.remove("show"), 2600);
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
    return `${dt.getDate()} ${months[dt.getMonth()]} ${dt.getFullYear()} ${days[dt.getDay()]}`;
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

  function buildHeroSchematic(article) {
    const cat = article.category || "embedded";
    let inner = "";
    if (cat === "embedded") {
      inner = `
        <rect x="240" y="42" width="160" height="106" fill="#fff" stroke="#141414" stroke-width="2"/>
        <rect x="258" y="58" width="124" height="74" fill="none" stroke="#141414" stroke-width="1" stroke-dasharray="4 3"/>
        <text x="320" y="92" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="13" font-weight="700" fill="#141414">MCU / RISC-V</text>
        <text x="320" y="112" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="#66635b">RTOS · DMA · MMIO</text>
        <g stroke="#141414" stroke-width="1.5">
          <line x1="175" y1="66" x2="240" y2="66"/><line x1="175" y1="95" x2="240" y2="95"/><line x1="175" y1="124" x2="240" y2="124"/>
          <line x1="400" y1="66" x2="465" y2="66"/><line x1="400" y1="95" x2="465" y2="95"/><line x1="400" y1="124" x2="465" y2="124"/>
        </g>
        <polyline points="45,145 80,145 80,112 115,112 115,145 150,145 150,112 175,112" fill="none" stroke="#c8102e" stroke-width="2"/>`;
    } else {
      inner = `
        <rect x="95" y="58" width="130" height="74" fill="#fff" stroke="#141414" stroke-width="1.8"/>
        <text x="160" y="99" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="700" fill="#141414">UYGULAMA</text>
        <line x1="225" y1="95" x2="275" y2="95" stroke="#c8102e" stroke-width="2.2"/>
        <rect x="275" y="48" width="140" height="94" fill="#fff" stroke="#141414" stroke-width="2"/>
        <text x="345" y="99" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700" fill="#141414">ÇEKİRDEK / API</text>
        <line x1="415" y1="95" x2="465" y2="95" stroke="#141414" stroke-width="1.8"/>
        <rect x="465" y="62" width="105" height="66" fill="#fff" stroke="#141414" stroke-width="1.8"/>
        <text x="517" y="99" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700" fill="#141414">BELLEK</text>`;
    }
    return `
      <div class="hero-visual">
        <svg viewBox="0 0 640 190" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Teknik şema">
          <defs>
            <pattern id="g2" width="22" height="22" patternUnits="userSpaceOnUse">
              <path d="M 22 0 L 0 0 0 22" fill="none" stroke="#e3dfd5" stroke-width="0.9"/>
            </pattern>
          </defs>
          <rect width="640" height="190" fill="url(#g2)"/>
          ${inner}
        </svg>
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

  window.epToggleTutorDrawer = function (id, btn) {
    const el = document.getElementById("tutor-" + id);
    if (!el) return;
    const open = el.classList.toggle("open");
    if (btn) {
      btn.classList.toggle("open", open);
      btn.textContent = open ? "Temel Mantığı Gizle ▴" : "Temelden Nedir? ▾";
    }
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
    showToast(flag ? "Kavram öğrenildi ve listeden gizlendi." : "Kavram tekrar sözlüğe eklendi.");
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
    updateSavedCounter();
    renderRoute();
  };

  window.epStepCorner = function (delta) {
    const list = getUnlearnedTerms();
    if (!list.length) return;
    STATE.cornerIdx = (STATE.cornerIdx + delta + list.length) % list.length;
    const slot = document.getElementById("sideStackSlot");
    if (slot) slot.innerHTML = buildSidebarHtml();
  };

  window.epSetStreamFilter = function (mode) {
    STATE.streamFilter = mode;
    renderRoute();
  };

  window.epTriggerLocalRefresh = async function () {
    if (!IS_LOCAL_SERVER) return;
    showToast("Yeni haberler kontrol ediliyor...");
    try {
      await fetch("/api/refresh", { method: "POST" });
      await loadData();
      showToast("Haber akışı güncellendi.");
    } catch (_) {
      showToast("Güncelleme yapılamadı.");
    }
  };

  /* SAĞ SÜTUN: NET ÇERÇEVELİ "GÜNÜN KAVRAMI" + "KISA GÜNDEM (1-4)" */
  function buildSidebarHtml() {
    const unlearned = getUnlearnedTerms();
    let conceptBox = "";

    if (!unlearned.length) {
      conceptBox = `
        <div class="side-box">
          <div class="side-box-head crimson"><span>Günün Mühendislik Kavramı</span></div>
          <div class="side-box-body">
            <div class="concept-title">Tüm Kavramları Tamamladınız</div>
            <p class="concept-def">Sözlükteki tüm aktif konuları öğrendiniz. Arşivi görmek veya yeni kavram eklemek için sözlüğe geçebilirsiniz.</p>
            <a class="action-link primary" href="#/sozluk">Mühendislik Sözlüğünü Aç →</a>
          </div>
        </div>`;
    } else {
      if (STATE.cornerIdx >= unlearned.length) STATE.cornerIdx = 0;
      const t = unlearned[STATE.cornerIdx];
      conceptBox = `
        <div class="side-box">
          <div class="side-box-head crimson">
            <span>Bilmediğin Teknik Kavramlar</span>
            <span>${STATE.cornerIdx + 1} / ${unlearned.length}</span>
          </div>
          <div class="side-box-body">
            <div class="concept-title">${esc(t.title)}</div>
            ${t.analogy ? `<div class="concept-analogy">${esc(t.analogy)}</div>` : ""}
            <p class="concept-def">${esc(t.short_def)}</p>
            ${t.code_snippet ? `<pre class="concept-code">${esc(t.code_snippet)}</pre>` : ""}
            <label class="master-check">
              <input type="checkbox" onchange="epToggleLearn('${esc(t.term_key)}', true)" />
              <span>Öğrendim, bir daha gösterme</span>
            </label>
            <div class="concept-foot">
              <div style="display:flex;gap:6px;">
                <button class="sq-btn" onclick="epStepCorner(-1)">‹ Önceki</button>
                <button class="sq-btn" onclick="epStepCorner(1)">Sonraki ›</button>
              </div>
              <a class="action-link primary" href="#/sozluk">Tüm Sözlük →</a>
            </div>
          </div>
        </div>`;
    }

    const topFour = STATE.articles.slice(0, 4);
    const topBox = `
      <div class="side-box">
        <div class="side-box-head"><span>Günün Öne Çıkanları</span></div>
        <div class="side-box-body" style="padding-top:14px;padding-bottom:14px;">
          <ol class="top-list">
            ${topFour
              .map(
                (a, idx) => `
                <li>
                  <span class="top-num">0${idx + 1}</span>
                  <div>
                    <h4><a href="#/haber/${esc(a.id)}">${esc(a.title)}</a></h4>
                    <div class="meta-line"><strong>${esc(a.source_name)}</strong> · ${ageText(a)}</div>
                  </div>
                </li>`
              )
              .join("")}
          </ol>
        </div>
      </div>`;

    return conceptBox + topBox;
  }

  /* TEKİL HABER KARTI (FERAH, NET SINIRLI, TIKLANINCA AÇILAN TEMEL ANLATIMLI) */
  function renderStoryCard(a) {
    const outUrl = a.translated_url || a.url;
    const isFresh = Number(a.days_old || 0) === 0;

    return `
      <article class="story-card">
        <div class="story-main">
          <div class="story-head-meta">
            <span class="cat-tag subtle">${esc(catLabel(a))} · ${a.region === "TR" ? "TÜRKİYE" : "DÜNYA"}</span>
            <span class="meta-line">
              ${isFresh ? '<span class="fresh-dot"></span><strong>Bugün Yeni</strong>' : `<span>${ageText(a)}</span>`}
              <span>·</span>
              <strong>${esc(a.source_name)}</strong>
            </span>
          </div>
          <h3><a href="#/haber/${esc(a.id)}">${esc(a.title)}</a></h3>
          <p class="story-summary">${esc(a.tldr_summary || a.summary)}</p>
        </div>

        <div class="story-bar">
          <div class="bar-left">
            ${
              a.beginner_guide
                ? `<button class="tutor-toggle" onclick="epToggleTutorDrawer('${esc(a.id)}', this)">Temelden Nedir? ▾</button>`
                : ""
            }
          </div>
          <div class="bar-right">
            <a class="action-link" href="#/haber/${esc(a.id)}">Haberi İncele →</a>
            <a class="action-link primary" href="${esc(outUrl)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(outUrl)}')">
              ${a.region === "TR" ? "Kaynağa Git ↗" : "Kaynağı Türkçe Aç ↗"}
            </a>
          </div>
        </div>

        ${
          a.beginner_guide
            ? `<div class="story-tutor-drawer" id="tutor-${esc(a.id)}">
                 <strong>Sıfırdan Mühendislik Arka Planı</strong>
                 ${esc(a.beginner_guide)}
               </div>`
            : ""
        }
      </article>`;
  }

  /* ANA SAYFA: 1 FERAH MANŞET + 2 SEÇKİ KARTI + TEMİZ AKIŞ */
  function renderFrontPage() {
    const q = STATE.searchQuery.trim().toLowerCase();
    if (q) {
      return renderCategoryView("search", `Arama: "${STATE.searchQuery}"`, "Eşleşen haber ve konular");
    }

    const all = STATE.articles;
    if (!all.length) {
      return `<div class="page-banner"><h1>Haberler Yükleniyor...</h1></div>`;
    }

    const lead = all[0];
    // İki seçki kartında farklı alanlardan çeşitlilik sun (örn. biri Yazılım/AI, biri Türkiye veya Gömülü)
    const pick1 = all.find((x) => x.id !== lead.id && (x.category === "software_dev" || x.category === "ai_data")) || all[1];
    const pick2 = all.find((x) => x.id !== lead.id && x.id !== (pick1 && pick1.id) && x.region === "TR") || all.find((x) => x.id !== lead.id && x.id !== (pick1 && pick1.id));
    const picks = [pick1, pick2].filter(Boolean);
    const featuredIds = new Set([lead.id, ...picks.map((p) => p.id)]);

    const streamItems = all.filter((a) => {
      if (STATE.streamFilter === "all" && featuredIds.has(a.id)) return false;
      if (STATE.streamFilter === "today") return Number(a.days_old || 0) === 0;
      if (STATE.streamFilter === "older") return Number(a.days_old || 0) > 0;
      return true;
    });

    const leadUrl = lead.translated_url || lead.url;

    const leftHtml = `
      <!-- 1. GÜNÜN ANA MANŞETİ -->
      <article class="hero-card">
        <div class="hero-top-bar">
          <span class="h-label">GÜNÜN MANŞETİ</span>
          <span>${esc(catLabel(lead))} · ${ageText(lead)}</span>
        </div>
        <div class="hero-body">
          <a href="#/haber/${esc(lead.id)}">${buildHeroSchematic(lead)}</a>
          <span class="cat-tag">${esc(catLabel(lead))}</span>
          <h1><a href="#/haber/${esc(lead.id)}">${esc(lead.title)}</a></h1>
          <p class="hero-dek">${esc(lead.tldr_summary || lead.summary)}</p>
          <div class="hero-foot">
            <div class="meta-line"><strong>Kaynak: ${esc(lead.source_name)}</strong></div>
            <div style="display:flex;gap:14px;align-items:center;font-size:0.88rem;">
              <a class="action-link" href="#/haber/${esc(lead.id)}">Detaylı Oku ve Öğren →</a>
              <a class="action-link primary" href="${esc(leadUrl)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(leadUrl)}')">
                ${lead.region === "TR" ? "Kaynağa Git ↗" : "Kaynağı Türkçe Aç ↗"}
              </a>
            </div>
          </div>
        </div>
      </article>

      <!-- 2. EDİTÖRÜN SEÇKİSİ (2 FERAH KART) -->
      ${
        picks.length
          ? `<div class="picks-grid">
               ${picks
                 .map(
                   (p) => `
                   <article class="pick-card">
                     <div>
                       <span class="cat-tag subtle">${esc(catLabel(p))} · ${p.region === "TR" ? "TÜRKİYE" : "DÜNYA"}</span>
                       <h2><a href="#/haber/${esc(p.id)}">${esc(p.title)}</a></h2>
                       <p>${esc(p.tldr_summary || p.summary)}</p>
                     </div>
                     <div class="meta-line" style="justify-content:space-between;padding-top:10px;border-top:1px solid var(--line-soft);">
                       <strong>${esc(p.source_name)}</strong>
                       <a class="action-link primary" href="#/haber/${esc(p.id)}">İncele →</a>
                     </div>
                   </article>`
                 )
                 .join("")}
             </div>`
          : ""
      }

      <!-- 3. KADEMELİ GÜNCEL AKIŞ -->
      <div class="section-divider">
        <h2>Güncel Haber Akışı</h2>
        <div class="filter-tabs">
          <button class="f-tab ${STATE.streamFilter === "all" ? "active" : ""}" onclick="epSetStreamFilter('all')">Kademeli Akış (7 Gün)</button>
          <button class="f-tab ${STATE.streamFilter === "today" ? "active" : ""}" onclick="epSetStreamFilter('today')">Bugün Yeni</button>
          <button class="f-tab ${STATE.streamFilter === "older" ? "active" : ""}" onclick="epSetStreamFilter('older')">Önceki Günler</button>
        </div>
      </div>

      <div class="story-list">
        ${streamItems.map(renderStoryCard).join("")}
      </div>`;

    return `
      <div class="page-grid">
        <div>${leftHtml}</div>
        <aside class="side-stack" id="sideStackSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  function renderCategoryView(catKey, customTitle, customSub) {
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

    return `
      <div class="page-grid">
        <div>
          <div class="page-banner">
            <h1>${esc(meta.title)}</h1>
            <p>${esc(meta.sub)} — ${filtered.length} haber</p>
          </div>
          <div class="story-list">
            ${
              filtered.length
                ? filtered.map(renderStoryCard).join("")
                : `<div class="page-banner"><p>Bu bölümde henüz kayıtlı haber bulunmuyor.</p></div>`
            }
          </div>
        </div>
        <aside class="side-stack" id="sideStackSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  /* TAM SAYFA HABER OKUMA GÖRÜNÜMÜ */
  function renderArticleDetail(articleId) {
    const a = STATE.articles.find((x) => x.id === articleId);
    if (!a) {
      return `<div class="page-banner"><h1>Haber bulunamadı</h1><p><a class="action-link primary" href="#/">Manşet sayfasına dön →</a></p></div>`;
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

    return `
      <div class="page-grid">
        <article class="article-sheet">
          <div class="breadcrumbs">
            <a href="#/">Manşet</a> &nbsp;/&nbsp; <a href="#/kategori/${esc(a.region === "TR" ? "TR" : a.category)}">${esc(catLabel(a))}</a>
          </div>
          <span class="cat-tag">${esc(catLabel(a))} · ${a.region === "TR" ? "TÜRKİYE" : "DÜNYA"}</span>
          <h1>${esc(a.title)}</h1>
          ${
            a.original_title && a.original_title !== a.title
              ? `<div class="orig-headline">Orijinal Başlık: ${esc(a.original_title)}</div>`
              : ""
          }

          <div class="article-meta-bar">
            <span><strong>Kaynak:</strong> ${esc(a.source_name)} (${esc(dom)}) · <strong>Eklenme:</strong> ${ageText(a)} (${esc(a.first_seen_date || "")})</span>
            <button class="sq-btn" onclick="epToggleSave('${esc(a.id)}')">
              ${isSaved ? "✓ Arşivde Kayıtlı" : "+ Arşive Kaydet"}
            </button>
          </div>

          ${buildHeroSchematic(a)}

          <h2 class="subhead" style="margin-top:8px;">Kısaca Haber Özeti</h2>
          <p class="article-lede">${esc(a.tldr_summary || a.summary)}</p>

          ${
            a.beginner_guide
              ? `<h2 class="subhead">Sıfırdan Öğrenelim: Bu Konunun Temeli Nedir?</h2>
                 <div class="prose"><p>${esc(a.beginner_guide)}</p></div>`
              : ""
          }

          ${
            bodyParagraphs
              ? `<h2 class="subhead">Haberin Detayı</h2>
                 <div class="prose">${bodyParagraphs}</div>`
              : ""
          }

          ${
            (a.key_points || []).length
              ? `<h2 class="subhead">Mühendislik Çıkarımları</h2>
                 <div class="prose">
                   <ul>${a.key_points.map((pt) => `<li>${esc(pt)}</li>`).join("")}</ul>
                 </div>`
              : ""
          }

          <div class="source-panel">
            <p><strong>Resmi Kaynak Bağlantısı:</strong> Bu gelişmenin tamamını yayıncının (<strong>${esc(a.source_name)}</strong>) kendi sayfasında okumak için:</p>
            <div class="btn-row">
              <a class="btn-crimson" href="${esc(outTr)}" target="_blank" rel="noopener noreferrer" onclick="return epOpenSource(event, '${esc(outTr)}')">
                ${a.region === "TR" ? `Kaynağa Git (${esc(dom)}) →` : `Kaynağı Türkçe Sayfa Olarak Aç (${esc(dom)}) →`}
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
              ? `<h2 class="subhead">Bu Haberde Geçen Bilmediğin Kavramlar</h2>
                 ${matchedTerms
                   .map(
                     (t) => `
                     <div class="lesson-card" style="margin-top:14px;background:var(--paper-soft);">
                       <span class="cat-tag subtle">${esc(t.category)} · ${esc(t.difficulty)}</span>
                       <h3 style="font-size:1.28rem;">${esc(t.title)}</h3>
                       ${t.analogy ? `<div class="concept-analogy" style="background:#fff;">${esc(t.analogy)}</div>` : ""}
                       <p class="prose" style="font-size:1rem;">${esc(t.short_def)}</p>
                       ${t.code_snippet ? `<pre style="background:#fff;">${esc(t.code_snippet)}</pre>` : ""}
                       <label class="master-check" style="background:#fff;margin-bottom:0;">
                         <input type="checkbox" onchange="epToggleLearn('${esc(t.term_key)}', true)" />
                         <span>Bu kavramı öğrendim, bir daha gösterme</span>
                       </label>
                     </div>`
                   )
                   .join("")}`
              : ""
          }
        </article>

        <aside class="side-stack" id="sideStackSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  /* SÖZLÜK VE TEMELDEN DERSLER */
  function renderDictionaryPage() {
    const allTerms = getAllTerms();
    const unlearned = getUnlearnedTerms().slice().sort((a, b) => (a.step_order || 50) - (b.step_order || 50));
    const learned = allTerms.filter((t) => STATE.learnedSet.has(t.term_key));
    const pct = allTerms.length ? Math.round((learned.length / allTerms.length) * 100) : 0;

    return `
      <div class="page-grid">
        <div>
          <div class="page-banner">
            <h1>Mühendislik Sözlüğü ve Temelden Dersler</h1>
            <p>İlerleme: <strong>${learned.length} / ${allTerms.length}</strong> kavram öğrenildi (%${pct}) — Öğrendiklerinize tik attığınızda haberlerden ve yan kutudan kalıcı gizlenir.</p>
            <div style="display:flex;gap:10px;margin-top:14px;flex-wrap:wrap;">
              <button class="sq-btn" onclick="document.getElementById('addTermBox').style.display='block'">+ Yeni Kavram Ekle</button>
              <button class="sq-btn" onclick="epExportBackup()">İlerlemeyi Yedekle / Başka Cihaza Aktar</button>
            </div>
          </div>

          <div id="addTermBox" class="form-panel" style="display:none;">
            <h3 style="font-family:var(--serif);margin-bottom:10px;">Yeni Kavram Ekle</h3>
            <input id="ntTitle" class="form-input" placeholder="Kavram adı (örn: Pointer, Thread, DMA)" />
            <input id="ntCat" class="form-input" value="Temel Mühendislik" placeholder="Kategori" />
            <textarea id="ntAnalogy" class="form-input" rows="2" placeholder="Günlük hayattan benzetme (isteğe bağlı)"></textarea>
            <textarea id="ntDef" class="form-input" rows="3" placeholder="Açıklaması..."></textarea>
            <div style="display:flex;gap:8px;">
              <button class="btn-crimson" onclick="epSaveCustomTerm()">Kaydet</button>
              <button class="btn-outline" onclick="document.getElementById('addTermBox').style.display='none'">Kapat</button>
            </div>
          </div>

          <div id="backupBox" class="form-panel" style="display:none;">
            <h3 style="font-family:var(--serif);margin-bottom:8px;">İlerlemeyi Yedekle / Cihaza Yükle</h3>
            <textarea id="backupArea" class="form-input" rows="3" style="font-family:var(--mono);font-size:0.8rem;"></textarea>
            <div style="display:flex;gap:8px;">
              <button class="btn-crimson" onclick="epApplyBackup()">Yükle</button>
              <button class="btn-outline" onclick="document.getElementById('backupBox').style.display='none'">Kapat</button>
            </div>
          </div>

          ${unlearned
            .map(
              (t, idx) => `
              <article class="lesson-card">
                <span class="cat-tag subtle">DERS ${t.step_order || idx + 1} · ${esc(t.category)} · ${esc(t.difficulty)}</span>
                <h3>${esc(t.title)}</h3>
                ${t.analogy ? `<div class="concept-analogy"><strong>Sıfırdan Benzetme:</strong> ${esc(t.analogy)}</div>` : ""}
                <p class="prose" style="font-size:1.02rem;margin-bottom:10px;"><strong>Teknik Tanım:</strong> ${esc(t.short_def)}</p>
                ${t.code_snippet ? `<pre>${esc(t.code_snippet)}</pre>` : ""}
                <p class="prose" style="font-size:0.98rem;margin-bottom:12px;"><strong>Nerede Kullanılır?</strong> ${esc(t.deep_dive)}</p>
                ${
                  t.quiz_question
                    ? `<details>
                         <summary>Kendini Dene: ${esc(t.quiz_question)}</summary>
                         <p>${esc(t.quiz_answer)}</p>
                       </details>`
                    : ""
                }
                <label class="master-check" style="margin-bottom:0;">
                  <input type="checkbox" onchange="epToggleLearn('${esc(t.term_key)}', true)" />
                  <span>Bu konuyu öğrendim — listeden ve haberlerden gizle</span>
                </label>
              </article>`
            )
            .join("")}

          ${
            learned.length
              ? `<div class="page-banner" style="margin-top:24px;">
                   <h3 style="font-family:var(--serif);margin-bottom:12px;">Öğrenip Gizlediğim Kavramlar (${learned.length})</h3>
                   ${learned
                     .map(
                       (t) => `
                       <div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid var(--line-soft);font-size:0.9rem;">
                         <span><strong>${esc(t.title)}</strong></span>
                         <button class="sq-btn" onclick="epToggleLearn('${esc(t.term_key)}', false)">Geri Al</button>
                       </div>`
                     )
                     .join("")}
                 </div>`
              : ""
          }
        </div>
        <aside class="side-stack" id="sideStackSlot">${buildSidebarHtml()}</aside>
      </div>`;
  }

  function renderPolicyPage() {
    return `
      <div class="article-sheet" style="max-width:780px;">
        <span class="cat-tag">YAYIN İLKELERİ</span>
        <h1>Telif Hakkı, Açık RSS ve Yayıncı Politikası</h1>
        <div class="prose" style="margin-top:18px;">
          <p><strong>1. Tam Metin ve Görsel Kopyalamama:</strong> EmbedPulse, yayıncıların halka açık RSS beslemelerini indeksleyen kar amacı gütmeyen bir mühendislik eğitim yayınıdır. Kaynak sitelerdeki makalelerin tam metinleri veya telifli fotoğrafları kopyalanmaz.</p>
          <p><strong>2. Özgün Eğitim Notları ve Yönlendirme:</strong> Başlıkların altındaki temel mühendislik açıklamaları ve sözlük maddeleri öğrenciler için özgün olarak üretilmiştir. Haberin tamamı için okuyucular doğrudan ilgili yayıncının resmi sayfasına yönlendirilir.</p>
          <p><strong>3. Yayıncı Kaldırma (Opt-Out):</strong> RSS beslemesinin bu dizinde yer almasını istemeyen içerik sağlayıcılar GitHub deposundaki <em>Issues</em> bölümü üzerinden bildirimde bulunduğunda listeden derhal çıkarılır.</p>
        </div>
      </div>`;
  }

  window.epSaveCustomTerm = async function () {
    const title = document.getElementById("ntTitle").value.trim();
    const category = document.getElementById("ntCat").value.trim() || "Temel Mühendislik";
    const analogy = document.getElementById("ntAnalogy").value.trim();
    const short_def = document.getElementById("ntDef").value.trim();
    if (!title || !short_def) {
      showToast("Başlık ve açıklama gerekli.");
      return;
    }
    STATE.customTerms.push({
      term_key: "ozel-" + Date.now(),
      title,
      category,
      difficulty: "Kişisel Not",
      analogy,
      short_def,
      deep_dive: "Kişisel çalışma notu.",
      step_order: 40
    });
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
    showToast("Kavram eklendi.");
    renderRoute();
  };

  window.epExportBackup = function () {
    const box = document.getElementById("backupBox");
    box.style.display = "block";
    document.getElementById("backupArea").value = JSON.stringify({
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
      showToast("İlerleme yüklendi.");
      renderRoute();
    } catch (_) {
      showToast("Geçersiz kod.");
    }
  };

  function updateSavedCounter() {
    const el = document.getElementById("savedCountLabel");
    if (el) el.textContent = `Arşiv (${STATE.savedSet.size})`;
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
      root.innerHTML = renderArticleDetail(decodeURIComponent(hash.slice("#/haber/".length)));
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    if (hash.startsWith("#/kategori/")) {
      root.innerHTML = renderCategoryView(decodeURIComponent(hash.slice("#/kategori/".length)));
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
    try {
      const apiRes = await fetch("/api/state", { cache: "no-store" });
      if (apiRes.ok && (apiRes.headers.get("content-type") || "").includes("application/json")) {
        const d = await apiRes.json();
        IS_LOCAL_SERVER = true;
        STATE.articles = d.articles || [];
        STATE.terms = [...(d.active_terms || []), ...(d.learned_terms || [])];
        (d.learned_terms || []).forEach((t) => STATE.learnedSet.add(t.term_key));
        STATE.articles.forEach((a) => {
          if (a.is_saved) STATE.savedSet.add(a.id);
        });
        STATE.generated_at = (d.run && d.run.created_at) || "";
        const localBtn = document.getElementById("localRefreshLink");
        if (localBtn) localBtn.style.display = "inline-block";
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

    updateSavedCounter();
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
