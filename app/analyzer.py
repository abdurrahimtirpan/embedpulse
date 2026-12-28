"""Hibrit Zeka Motoru: Haber Altı Özeti + Temelden Öğretici Rehber + Kademeli Yaşlanma."""

from __future__ import annotations

import json
import math
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests

from app.config import (
    CATEGORY_LABELS,
    KEYWORD_WEIGHTS,
    NEGATIVE_KEYWORDS,
    get_gemini_api_key,
    get_gemini_model,
)
from app.glossary import (
    BUILTIN_ENGINEERING_TERMS,
    detect_unlearned_terms_in_text,
    slugify_term,
)
from app.models import Article, DailyBriefing, TechnicalTerm
from app.storage import Storage
from app.translator import build_turkish_web_url, translate_articles_to_turkish


def score_and_classify_article(article: Article) -> Article:
    haystack = f"{article.title} {article.summary} {article.detailed_content[:700]}".lower()
    raw_score = float(article.score)
    cat_votes: Dict[str, float] = {article.category: 11.0}
    matched_tags: List[str] = []

    boundary_left = r"(?<![a-zA-Z0-9çğıöşüÇĞİÖŞÜ])"
    boundary_right = r"(?![a-zA-Z0-9çğıöşüÇĞİÖŞÜ])"

    for kw, weight, target_cat in KEYWORD_WEIGHTS:
        if len(kw) <= 4:
            hit = re.search(boundary_left + re.escape(kw) + boundary_right, haystack) is not None
        else:
            hit = kw in haystack

        if hit:
            in_title = kw in article.title.lower()
            gain = weight * (1.3 if in_title else 1.0)
            raw_score += gain
            cat_votes[target_cat] = cat_votes.get(target_cat, 0.0) + gain
            label = kw.upper() if len(kw) <= 5 else kw.title()
            if len(matched_tags) < 6 and label not in matched_tags:
                matched_tags.append(label)

    penalty_total = sum(p for nkw, p in NEGATIVE_KEYWORDS if nkw in haystack)
    best_cat = max(cat_votes.items(), key=lambda kv: kv[1])[0]
    if article.region == "TR" and best_cat not in ("embedded", "software_dev", "ai_data", "cyber_sys"):
        best_cat = "tr_tech"

    net_raw = raw_score + penalty_total
    if net_raw <= 0:
        normalized = max(4.0, 15.0 + net_raw * 0.4)
    else:
        normalized = 44.0 + 54.0 * (1.0 - math.exp(-net_raw / 64.0))

    article.category = best_cat
    article.score = round(max(1.0, min(normalized, 98.0)), 1)
    article.tags = matched_tags
    return article


def build_card_tldr_summary(article: Article) -> str:
    """Her haberin hemen altında görünecek net, anlaşılır 2-3 cümlelik Türkçe Özet üretir."""
    if article.ai_analysis:
        return article.ai_analysis

    # Detaylı içerikten veya özetten en anlamlı 2 cümleyi temiz şekilde seç
    source_text = (article.detailed_content or article.summary or article.title).strip()
    paragraphs = [p.strip() for p in re.split(r"\n+", source_text) if len(p.strip()) > 25]
    base = " ".join(paragraphs[:2]) if paragraphs else article.summary
    sentences = re.split(r"(?<=[.!?])\s+", base)
    picked: List[str] = []
    total_len = 0
    for s in sentences:
        s_clean = s.strip()
        if not s_clean:
            continue
        picked.append(s_clean)
        total_len += len(s_clean)
        if len(picked) >= 2 or total_len >= 260:
            break

    digest = " ".join(picked).strip() or article.summary
    if len(digest) > 340:
        digest = digest[:337].rsplit(" ", 1)[0] + "..."
    return digest


def build_foundational_beginner_guide(article: Article) -> str:
    """Temelden öğrenmek isteyen mühendis için haberin arkasındaki konuyu sıfırdan anlatır."""
    hay = f"{article.original_title} {article.title} {article.tags} {article.summary}".lower()

    if any(k in hay for k in ("rtos", "zephyr", "freertos", "gerçek zamanlı")):
        return (
            "Sıfırdan Kavrayalım (RTOS Nedir?): Küçük çiplerde başlangıçta tek bir sonsuz döngü (while) içinde kod yazılır. "
            "Ancak iş büyüyüp aynı anda hem ekran hem Wi-Fi hem motor kontrolü gerekince araya RTOS (Gerçek Zamanlı İşletim Sistemi) konur. "
            "RTOS, en kritik görevin milisaniyesi şaşmadan tam zamanında çalışmasını ve görevlerin birbirinin belleğini bozmamasını sağlar."
        )
    if any(k in hay for k in ("risc-v", "riscv")):
        return (
            "Sıfırdan Kavrayalım (RISC-V Nedir?): Telefonlarımızda ARM, bilgisayarlarımızda Intel/AMD işlemci mimarisi vardır ama bunlar kapalı ve lisanslıdır. "
            "RISC-V ise açık kaynaklı, telifsiz bir işlemci mimarisidir. Hem 1 dolarlık küçük geliştirme kartlarında hem de Türkiye'nin yerli çip projelerinde hızla yayılmasının sebebi herkesin özgürce üretip özelleştirebilmesidir."
        )
    if any(k in hay for k in ("stm32", "esp32", "microcontroller", "mikrodenetleyici", "board", "kartı", "renode", "u-boot")):
        return (
            "Sıfırdan Kavrayalım (Geliştirme Kartı & Bellenim): Geliştirme kartları; işlemci, bellek, USB ve pinleri hazır lehimlenmiş eğitim/prototip devreleridir. "
            "Üzerine C/C++ veya Rust ile yazdığımız düşük seviyeli yazılıma 'Firmware' (Bellenim) denir. Fiziksel kart olmadan bilgisayar üzerinde bu çipleri simüle etmeye ise Renode/QEMU denir."
        )
    if any(k in hay for k in ("cuda", "gpu", "nvidia")):
        return (
            "Sıfırdan Kavrayalım (GPU & CUDA Mantığı): Normal işlemci (CPU) az sayıda güçlü çekirdekle işleri sırayla çözerken, ekran kartı (GPU) binlerce küçük çekirdekle binlerce matematik işlemini aynı anda paralel yapar. "
            "CUDA, ekran kartına oyun grafiği yerine yapay zeka ve bilimsel hesaplama yaptırmak için kullanılan programlama altyapısıdır."
        )
    if any(k in hay for k in ("rust",)):
        return (
            "Sıfırdan Kavrayalım (Neden Rust Konuşuluyor?): C ve C++ çok hızlıdır ancak yazılımcı belleği yanlış yönetirse program çöker veya güvenlik açığı doğar. "
            "Rust dili ise ek bir yavaşlatıcı (Garbage Collector) kullanmadan C hızında çalışır ama bellek hatalarını daha kodu derlerken yakalayıp engeller."
        )
    if any(k in hay for k in ("docker", "kubernetes", "container", "cluster", "küme")):
        return (
            "Sıfırdan Kavrayalım (Konteyner & Bulut): Yazdığın bir uygulamanın kendi bilgisayarında çalışıp sunucuda kütüphane farkından çökmesini önlemek için uygulama tüm bağımlılıklarıyla 'Docker Konteyneri' içine paketlenir. "
            "Yüzlerce konteynerin sunucularda yönetildiği yapıya ise Küme (Cluster / Kubernetes) denir."
        )
    if any(k in hay for k in ("rce", "cve", "vulnerability", "kusur", "güvenlik", "savunmasız", "siber")):
        return (
            "Sıfırdan Kavrayalım (Güvenlik Açığı & RCE): Yazılımlarda kullanıcıdan gelen veriler yeterince kontrol edilmezse saldırganlar programa beklenmedik komutlar sızdırabilir. "
            "Özellikle RCE (Uzaktan Kod Çalıştırma) açığı, saldırganın uzaktan o sunucuda kendi kodunu çalıştırabilmesi demektir; bu yüzden yamalar ve güncel Docker sürümleri hayati önem taşır."
        )
    if any(k in hay for k in ("llm", "agent", "ajansal", "yapay zeka", "ai ", "rag")):
        return (
            "Sıfırdan Kavrayalım (LLM ve AI Agent Farkı): Klasik yapay zeka sohbet botları (LLM) sadece soruya metin cevabı üretir. "
            "AI Agent (Yapay Zeka Aracısı) ise bir hedef verildiğinde kendi başına plan yapan, kod/veritabanı/API araçlarını çalıştıran ve sonucu kontrol eden otonom yazılım mimarisidir."
        )
    if article.category == "embedded":
        return (
            "Sıfırdan Kavrayalım (Gömülü Sistem Mühendisliği): Gömülü sistemler, bilgisayar ekranı arkasında değil; sensörler, motorlar ve elektronik kartların içinde kısıtlı bellek ve enerjiyle çalışan özel amaçlı bilgisayar sistemleridir."
        )
    if article.region == "TR":
        return (
            "Sıfırdan Kavrayalım (Türkiye Mühendislik Ekosistemi): Türkiye'deki teknoloji, yazılım ve savunma projelerini takip etmek; hangi programlama dillerinin, standartların ve AR-GE alanlarının staj/kariyer için öne çıktığını erken görmeni sağlar."
        )
    return (
        "Sıfırdan Kavrayalım (Yazılım Mimarisi): İyi bir bilgisayar mühendisi yeni bir teknoloji haberini okurken 'Bu araç hangi dar boğazı (hız, bellek, güvenlik veya bakım kolaylığı) çözüyor?' sorusunu sorarak temel çalışma mantığını inceler."
    )


def _build_engineering_takeaway(article: Article) -> str:
    tags_str = ", ".join(article.tags[:3]) if article.tags else CATEGORY_LABELS.get(article.category, "Mühendislik")
    if article.category == "embedded":
        return f"Gömülü Sistem Odağı ({tags_str}): Donanım-yazılım sınırını, bellek yönetimini ve gerçek zamanlı çalışma mantığını kavramanı sağlar."
    if article.category == "software_dev":
        return f"Yazılım & Backend Odağı ({tags_str}): Modern yazılım mimarisi, performans ve temiz sistem tasarımı pratiğini geliştirir."
    if article.category == "ai_data":
        return f"Yapay Zeka & Veri Odağı ({tags_str}): Yapay zeka modellerinin gerçek yazılım ürünlerine nasıl entegre edildiğini öğretir."
    if article.category == "cyber_sys":
        return f"Güvenlik & Sistem Odağı ({tags_str}): Çekirdek mimarisi ve güvenli yazılım geliştirme bilincini güçlendirir."
    return f"Türkiye Teknoloji Radarı ({tags_str}): Yerli yazılım ve mühendislik ekosistemindeki güncel yönelimleri yakalamanı sağlar."


def _build_detailed_key_points(article: Article) -> List[str]:
    cat_label = CATEGORY_LABELS.get(article.category, "Yazılım Mühendisliği")
    return [
        f"Hangi Alana Giriyor? {cat_label} ({article.source_name}).",
        (
            f"Anahtar Teknolojiler: {', '.join(article.tags)}."
            if article.tags
            else "Anahtar Odak: Temel yazılım ve sistem mühendisliği prensipleri."
        ),
        "Öğrenme Tavsiyesi: Haberin altındaki 'Sıfırdan Kavrayalım' kutusunu ve sağdaki Kavram Laboratuvarı kartlarını okuyup öğrendiğin terimlere tik atarak ilerle.",
    ]


def select_balanced_top_articles(
    scored: List[Article],
    max_total: int = 30,
    max_per_source: int = 3,
) -> List[Article]:
    sorted_all = sorted(scored, key=lambda a: a.score, reverse=True)
    filtered = [a for a in sorted_all if a.score >= 42.0] or sorted_all[:max_total]

    selected: List[Article] = []
    used_ids: set[str] = set()
    source_counts: Dict[str, int] = {}

    def _take(predicate, quota: int) -> None:
        count = 0
        for item in filtered:
            if item.id in used_ids:
                continue
            if source_counts.get(item.source_name, 0) >= max_per_source:
                continue
            if predicate(item):
                selected.append(item)
                used_ids.add(item.id)
                source_counts[item.source_name] = source_counts.get(item.source_name, 0) + 1
                count += 1
                if count >= quota:
                    break

    _take(lambda a: a.category == "embedded", 11)
    _take(lambda a: a.category == "software_dev" and a.region != "TR", 6)
    _take(lambda a: a.category == "ai_data", 4)
    _take(lambda a: a.category == "cyber_sys", 4)
    _take(lambda a: a.region == "TR", 5)
    _take(lambda _: True, max_total - len(selected))

    return sorted(selected[:max_total], key=lambda a: a.score, reverse=True)


def build_executive_summary(articles: List[Article], new_today_count: int) -> str:
    emb = [a for a in articles if a.category == "embedded"]
    sw = [a for a in articles if a.category == "software_dev"]
    ai = [a for a in articles if a.category == "ai_data"]
    cy = [a for a in articles if a.category == "cyber_sys"]
    tr = [a for a in articles if a.region == "TR"]

    lines = [
        f"Kademeli akışta toplam {len(articles)} haber aktif ({new_today_count} tanesi bugün yeni eklendi): "
        f"{len(emb)} Gömülü Sistemler, {len(sw)} Yazılım/Backend, {len(ai)} Yapay Zeka, {len(cy)} Siber Güvenlik/Linux ve {len(tr)} Türkiye haberi."
    ]
    if emb:
        lines.append(f"Gömülü Sistemler: {emb[0].title} ({emb[0].source_name}).")
    if sw or ai:
        top_sw = (sw + ai)[0]
        lines.append(f"Yazılım & Yapay Zeka: {top_sw.title} ({top_sw.source_name}).")
    if tr:
        lines.append(f"Türkiye Gündemi: {tr[0].title} ({tr[0].source_name}).")
    return "\n".join(lines)


def run_hybrid_pipeline(
    raw_articles: List[Article],
    storage: Storage,
    run_date: Optional[str] = None,
    force_rule_only: bool = False,
    translate_non_tr: bool = True,
) -> Tuple[DailyBriefing, bool]:
    today = run_date or datetime.now().strftime("%Y-%m-%d")
    storage.seed_terms(BUILTIN_ENGINEERING_TERMS)

    existing_map = storage.get_existing_article_map()
    scored = [score_and_classify_article(a) for a in raw_articles]
    top_articles = select_balanced_top_articles(scored, max_total=30)

    learned_keys = storage.get_learned_keys()
    known_catalog = storage.get_all_terms(include_learned=False)

    to_translate: List[Article] = []
    for art in top_articles:
        found_keys = detect_unlearned_terms_in_text(
            f"{art.title} {art.summary} {art.detailed_content[:900]}",
            known_catalog,
            learned_keys,
        )
        art.matched_terms = found_keys

        # Eğer bu haber önceki günlerden zaten veritabanında varsa ilk tarihini ve Türkçe çevirisini koru!
        prev = existing_map.get(art.id)
        if prev is not None:
            art.first_seen_date = prev.first_seen_date or today
            if prev.original_title and prev.title != prev.original_title:
                art.original_title = prev.original_title
                art.title = prev.title
                art.summary = prev.summary
                art.detailed_content = prev.detailed_content
                art.translated_url = prev.translated_url or build_turkish_web_url(art.url, art.region)
            else:
                to_translate.append(art)
        else:
            art.first_seen_date = today
            to_translate.append(art)

    if translate_non_tr and to_translate:
        translate_articles_to_turkish(to_translate)

    for art in top_articles:
        if not art.translated_url:
            art.translated_url = build_turkish_web_url(art.url, art.region)
        art.why_it_matters = _build_engineering_takeaway(art)
        art.key_points = _build_detailed_key_points(art)
        art.tldr_summary = build_card_tldr_summary(art)
        art.beginner_guide = build_foundational_beginner_guide(art)
        for tkey in art.matched_terms:
            storage.mark_term_seen(tkey, today, art.title, art.translated_url or art.url)

    storage.save_articles(top_articles, today)

    # Kademeli akıştaki tüm aktif haberleri (bugün + önceki 7 gün) çek
    rolling_articles = storage.get_rolling_articles(reference_date=today, limit=80)
    # Eski kayıtların özet/rehber alanı boşsa anında tamamla
    needs_resave: List[Article] = []
    for r_art in rolling_articles:
        changed = False
        if not r_art.tldr_summary:
            r_art.tldr_summary = build_card_tldr_summary(r_art)
            changed = True
        if not r_art.beginner_guide:
            r_art.beginner_guide = build_foundational_beginner_guide(r_art)
            changed = True
        if changed:
            needs_resave.append(r_art)
    if needs_resave:
        storage.save_articles(needs_resave, today)

    new_today_count = sum(1 for a in rolling_articles if a.days_old == 0)
    active_terms = storage.get_active_sidebar_terms(today, limit=50)
    exec_summary = build_executive_summary(rolling_articles, new_today_count)

    counts = storage.get_term_counts()
    mode = "hybrid-gemini" if (not force_rule_only and get_gemini_api_key()) else "hybrid-rule"
    briefing = DailyBriefing(
        run_date=today,
        created_at=datetime.now().isoformat(timespec="seconds"),
        mode=mode,
        executive_summary=exec_summary,
        articles=rolling_articles,
        active_terms=active_terms,
        learned_count=counts["learned"],
        total_terms_count=counts["total"],
    )
    storage.save_daily_run(
        run_date=today,
        mode=mode,
        executive_summary=exec_summary,
        article_count=len(rolling_articles),
        tr_count=briefing.tr_count,
        embedded_count=briefing.embedded_count,
    )
    return briefing, False
