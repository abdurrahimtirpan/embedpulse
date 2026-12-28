"""Yabancı kaynaklı yazılım ve gömülü sistem haberlerini otomatik Türkçeye çeviren modül."""

from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List
from urllib.parse import quote

import requests

from app.models import Article

TR_CHARS_RE = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
TR_WORDS_RE = re.compile(r"\b(ve|bir|için|ile|olan|olarak|yeni|türkiye|göre|daha|üzerinde)\b", re.IGNORECASE)
CLIENTS5_ENDPOINT = "https://clients5.google.com/translate_a/t"
MYMEMORY_ENDPOINT = "https://api.mymemory.translated.net/get"
SEPARATOR = "\n\n|||\n\n"


def is_already_turkish(text: str, region: str = "") -> bool:
    """Metnin zaten Türkçe olup olmadığını hızlıca tespit eder."""
    if not text:
        return True
    tr_char_hits = len(TR_CHARS_RE.findall(text))
    tr_word_hits = len(TR_WORDS_RE.findall(text))
    if region == "TR" and (tr_char_hits >= 1 or tr_word_hits >= 1):
        return True
    return tr_char_hits >= 3 and tr_word_hits >= 2


def build_turkish_web_url(url: str, region: str = "") -> str:
    """Yabancı web sayfalarını tarayıcıda tam sayfa Türkçe açan Google Translate bağlantısı üretir."""
    if not url or not url.startswith(("http://", "https://")):
        return url
    if region == "TR":
        return url
    encoded = quote(url, safe="")
    return f"https://translate.google.com/translate?sl=auto&tl=tr&u={encoded}"


def _translate_via_clients5(text: str, timeout: float = 9.0) -> str:
    resp = requests.post(
        CLIENTS5_ENDPOINT,
        params={"client": "dict-chrome-ex", "sl": "auto", "tl": "tr"},
        data={"q": text[:3400]},
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
        timeout=timeout,
    )
    resp.raise_for_status()
    payload = resp.json()
    if isinstance(payload, list) and payload:
        first = payload[0]
        if isinstance(first, list) and first:
            return str(first[0]).strip()
        if isinstance(first, str):
            return first.strip()
    raise ValueError("Unexpected clients5 payload")


def _translate_via_mymemory(text: str, timeout: float = 9.0) -> str:
    resp = requests.get(
        MYMEMORY_ENDPOINT,
        params={"q": text[:480], "langpair": "en|tr"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=timeout,
    )
    resp.raise_for_status()
    tr = (resp.json().get("responseData") or {}).get("translatedText") or ""
    return str(tr).strip() or text


def translate_text_to_tr(text: str) -> str:
    """Birincil ve yedek çeviri sağlayıcılarıyla yabancı metni güvenilir biçimde Türkçeye çevirir."""
    clean = (text or "").strip()
    if not clean:
        return clean
    try:
        return _translate_via_clients5(clean)
    except Exception:  # noqa: BLE001
        try:
            return _translate_via_mymemory(clean)
        except Exception:  # noqa: BLE001
            return clean


def _translate_single_article(article: Article, delay_sec: float = 0.0) -> Article:
    if delay_sec > 0:
        time.sleep(delay_sec)

    article.translated_url = build_turkish_web_url(article.url, article.region)
    check_basis = f"{article.original_title or article.title} {article.summary}"
    if is_already_turkish(check_basis, article.region):
        return article

    src_title = article.original_title or article.title
    article.original_title = src_title
    detail_src = (article.detailed_content or article.summary)[:2200]
    combined = f"{src_title}{SEPARATOR}{article.summary}{SEPARATOR}{detail_src}"

    tr_combined = translate_text_to_tr(combined)
    parts = [p.strip() for p in tr_combined.split("|||")]
    if len(parts) >= 3:
        article.title = parts[0] or article.title
        article.summary = parts[1] or article.summary
        article.detailed_content = parts[2] or article.detailed_content
    else:
        article.title = translate_text_to_tr(src_title)
        article.summary = translate_text_to_tr(article.summary)
    return article


def translate_articles_to_turkish(articles: List[Article], max_workers: int = 3) -> List[Article]:
    """Hız sınırı (429) tetiklemeden tüm yabancı haberleri paralel olarak Türkçeye çevirir."""
    if not articles:
        return articles

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [
            pool.submit(_translate_single_article, art, (idx % max_workers) * 0.08)
            for idx, art in enumerate(articles)
        ]
        for fut in as_completed(futures):
            fut.result()
    return articles
