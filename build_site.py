"""Telif-Güvenli Statik Web Sitesi Veri Üreticisi (GitHub Pages & Bulut Yayını İçin).

Bu betik herkese açık web sitesi için `site/data/feed.json` dosyasını üretir:
1. TELİF GÜVENLİĞİ: Kaynak sitelerin tam makale metinlerini (`detailed_content`) veya
   görsellerini KESİNLİKLE kopyalamaz ve yayınlamaz. Yalnızca başlık, yayıncı adı,
   kısa bilgilendirici özet (<= 240 karakter), bizim sıfırdan ürettiğimiz özgün
   'Temelden Öğrenelim' mühendislik ders notu ve orijinal kaynağa doğrudan trafik
   bağlantısı içerir.
2. BULUTTA 7 GÜNLÜK KADEMELİ AKIŞ: Harici bir sunucu/veritabanı gerektirmeden önceki
   `site/data/feed.json` dosyasını okuyarak eski haberlerin `first_seen_date` tarihini
   korur; yeni haberleri en üste ekler, eski haberleri 7 gün boyunca kademeli yaşlandırır.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

from app.analyzer import (
    _build_detailed_key_points,
    _build_engineering_takeaway,
    build_foundational_beginner_guide,
    score_and_classify_article,
    select_balanced_top_articles,
)
from app.collectors import collect_all_news
from app.config import BASE_DIR, CATEGORY_LABELS, get_gemini_api_key, get_gemini_model
from app.glossary import BUILTIN_ENGINEERING_TERMS, detect_unlearned_terms_in_text
from app.models import Article
from app.translator import build_turkish_web_url, is_already_turkish, translate_text_to_tr

SITE_DIR = BASE_DIR / "site"
FEED_JSON_PATH = SITE_DIR / "data" / "feed.json"
RETENTION_DAYS = 7
DAILY_DECAY = 7.5
MAX_PUBLIC_ABSTRACT_CHARS = 240


def _extract_domain(url: str) -> str:
    try:
        host = urlparse(url).netloc.lower()
        return host[4:] if host.startswith("www.") else host
    except Exception:  # noqa: BLE001
        return ""


def _make_copyright_safe_abstract(text: str) -> str:
    """Tam metin paylaşmadan en fazla 1-2 kısa cümlelik (<= 240 karakter) tanıtım özeti çıkarır."""
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    first_two = " ".join(s.strip() for s in sentences[:2] if s.strip())
    candidate = first_two or clean
    if len(candidate) > MAX_PUBLIC_ABSTRACT_CHARS:
        candidate = candidate[: MAX_PUBLIC_ABSTRACT_CHARS - 3].rsplit(" ", 1)[0] + "..."
    return candidate


def _paraphrase_batch_with_gemini(articles: List[Article], api_key: str) -> Dict[str, Dict[str, str]]:
    """GEMINI_API_KEY tanımlıysa birebir çeviri yerine %100 özgün Türkçe özet ve ders notu üretir."""
    if not api_key or not articles:
        return {}
    import requests

    model = get_gemini_model()
    items = [
        {"id": a.id, "title": a.original_title or a.title, "source": a.source_name, "hint": a.summary[:260]}
        for a in articles[:20]
    ]
    prompt = (
        "Sen bir bilgisayar mühendisliği eğitmenisin. Aşağıdaki teknoloji haberlerini telif kurallarına "
        "uygun biçimde, orijinal cümleleri birebir çevirmeden TAMAMEN KENDİ ÖZGÜN TÜRKÇE CÜMLELERİNLE açıkla.\n"
        f"HABERLER:\n{json.dumps(items, ensure_ascii=False)}\n\n"
        "SADECE JSON döndür:\n"
        '{"items": [{"id": "...", "tr_title": "Özgün Türkçe başlık", '
        '"abstract": "En fazla 2 kısa cümlelik özgün Türkçe özet", '
        '"lesson": "Sıfırdan başlayan bir mühendislik öğrencisi için bu konunun temel mantığı"}]}'
    )
    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": api_key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
            },
            timeout=28.0,
        )
        resp.raise_for_status()
        raw = (
            resp.json()
            .get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        ).strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
        parsed = json.loads(raw)
        return {
            str(x["id"]): x
            for x in (parsed.get("items") or [])
            if isinstance(x, dict) and x.get("id")
        }
    except Exception:  # noqa: BLE001
        return {}


def _load_previous_rolling_items(feed_path: Path, today_dt: date) -> Dict[str, Dict[str, Any]]:
    """Önceki `feed.json` içindeki son 7 günlük haberleri yükler (kademeli yaşlanma için)."""
    if not feed_path.exists():
        return {}
    try:
        data = json.loads(feed_path.read_text(encoding="utf-8"))
        cutoff_str = (today_dt - timedelta(days=RETENTION_DAYS)).strftime("%Y-%m-%d")
        kept: Dict[str, Dict[str, Any]] = {}
        for item in data.get("articles") or []:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            fseen = str(item.get("first_seen_date") or today_dt.strftime("%Y-%m-%d"))[:10]
            if fseen >= cutoff_str:
                kept[str(item["id"])] = item
        return kept
    except Exception:  # noqa: BLE001
        return {}


def build_public_feed(offline: bool = False, feed_path: Path = FEED_JSON_PATH) -> Dict[str, Any]:
    now = datetime.now()
    today_dt = now.date()
    today_str = today_dt.strftime("%Y-%m-%d")

    previous_map = _load_previous_rolling_items(feed_path, today_dt)
    raw_articles, _, _ = collect_all_news(offline_demo=offline)
    scored = [score_and_classify_article(a) for a in raw_articles]
    selected = select_balanced_top_articles(scored, max_total=30, max_per_source=3)

    # Yeni gelen haberler için terim tespiti (tüm terimler gönderilir; filtrelemeyi kullanıcının tarayıcısı yapar!)
    for art in selected:
        art.matched_terms = detect_unlearned_terms_in_text(
            f"{art.title} {art.summary}",
            BUILTIN_ENGINEERING_TERMS,
            set(),
        )

    api_key = "" if offline else get_gemini_api_key()
    gemini_map = _paraphrase_batch_with_gemini(selected, api_key) if api_key else {}

    for art in selected:
        art_id = art.id
        prev = previous_map.get(art_id)
        orig_title = art.title

        if prev:
            first_seen = str(prev.get("first_seen_date") or today_str)
            tr_title = str(prev.get("title") or orig_title)
            abstract = str(prev.get("tldr_summary") or "")
        else:
            first_seen = today_str
            g_item = gemini_map.get(art_id)
            if g_item:
                tr_title = str(g_item.get("tr_title") or orig_title).strip()
                abstract = _make_copyright_safe_abstract(str(g_item.get("abstract") or art.summary))
            elif not offline and not is_already_turkish(f"{orig_title} {art.summary}", art.region):
                short_en = _make_copyright_safe_abstract(art.summary)
                combined = translate_text_to_tr(f"{orig_title}\n\n|||\n\n{short_en}")
                parts = [p.strip() for p in combined.split("|||")]
                tr_title = parts[0] if parts and parts[0] else orig_title
                abstract = _make_copyright_safe_abstract(parts[1] if len(parts) > 1 else short_en)
            else:
                tr_title = orig_title
                abstract = _make_copyright_safe_abstract(art.summary)

        art.original_title = orig_title if orig_title != tr_title else ""
        art.title = tr_title
        art.first_seen_date = first_seen
        art.translated_url = build_turkish_web_url(art.url, art.region)
        art.tldr_summary = abstract or _make_copyright_safe_abstract(art.summary)

        g_lesson = (gemini_map.get(art_id) or {}).get("lesson")
        art.beginner_guide = str(g_lesson).strip() if g_lesson else build_foundational_beginner_guide(art)
        art.why_it_matters = _build_engineering_takeaway(art)
        art.key_points = _build_detailed_key_points(art)

        # Telif güvenliği: Tam metin (`detailed_content`) asla dışa aktarılmaz!
        previous_map[art_id] = {
            "id": art.id,
            "title": art.title,
            "original_title": art.original_title,
            "url": art.url,
            "translated_url": art.translated_url,
            "source_name": art.source_name,
            "source_domain": _extract_domain(art.url),
            "region": art.region,
            "category": art.category,
            "published_at": art.published_at,
            "first_seen_date": art.first_seen_date,
            "score": art.score,
            "tldr_summary": art.tldr_summary,
            "beginner_guide": art.beginner_guide,
            "why_it_matters": art.why_it_matters,
            "key_points": art.key_points,
            "matched_terms": art.matched_terms,
            "tags": art.tags,
        }

    # Tüm 7 günlük havuz için güncel yaş (`days_old`) ve kademeli puan (`effective_score`) hesapla
    public_articles: List[Dict[str, Any]] = []
    for item in previous_map.values():
        try:
            seen_dt = datetime.strptime(str(item["first_seen_date"])[:10], "%Y-%m-%d").date()
            days_old = max(0, (today_dt - seen_dt).days)
        except Exception:  # noqa: BLE001
            days_old = 0
        if days_old > RETENTION_DAYS:
            continue
        base_sc = float(item.get("score") or 60.0)
        item["days_old"] = days_old
        item["effective_score"] = round(max(5.0, base_sc - (days_old * DAILY_DECAY)), 1)
        public_articles.append(item)

    public_articles.sort(
        key=lambda x: (float(x.get("effective_score") or 0), str(x.get("first_seen_date") or "")),
        reverse=True,
    )
    public_articles = public_articles[:75]

    new_today = sum(1 for a in public_articles if int(a.get("days_old") or 0) == 0)
    emb_cnt = sum(1 for a in public_articles if a.get("category") == "embedded")
    sw_cnt = sum(1 for a in public_articles if a.get("category") == "software_dev")
    ai_cnt = sum(1 for a in public_articles if a.get("category") == "ai_data")
    cy_cnt = sum(1 for a in public_articles if a.get("category") == "cyber_sys")
    tr_cnt = sum(1 for a in public_articles if a.get("region") == "TR")

    payload: Dict[str, Any] = {
        "generated_at": now.isoformat(timespec="seconds"),
        "run_date": today_str,
        "copyright_policy": (
            "EmbedPulse açık RSS indeksleyici ve mühendislik eğitim platformudur. "
            "Haberlerin tam metni veya görselleri kopyalanmaz; yalnızca kısa tanıtım ve özgün eğitim "
            "notları sunularak okuyucular doğrudan orijinal yayıncı sayfasına yönlendirilir."
        ),
        "stats": {
            "total_active": len(public_articles),
            "new_today": new_today,
            "embedded": emb_cnt,
            "software_dev": sw_cnt,
            "ai_data": ai_cnt,
            "cyber_sys": cy_cnt,
            "tr": tr_cnt,
        },
        "categories": CATEGORY_LABELS,
        "curriculum_terms": [t.to_dict() for t in BUILTIN_ENGINEERING_TERMS],
        "articles": public_articles,
    }

    feed_path.parent.mkdir(parents=True, exist_ok=True)
    feed_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="EmbedPulse Telif-Güvenli Statik Site Üreticisi")
    parser.add_argument("--offline", action="store_true", help="Çevrimdışı test verisiyle üret")
    args = parser.parse_args()
    data = build_public_feed(offline=args.offline)
    print(
        f"Basarili: site/data/feed.json uretildi "
        f"({data['stats']['total_active']} haber, {len(data['curriculum_terms'])} ders karti)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
