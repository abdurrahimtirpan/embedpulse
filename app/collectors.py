"""Paralel RSS/Atom, Hacker News, arXiv ve GitHub toplayıcısı (Tam Detaylı İçerik Desteğiyle)."""

from __future__ import annotations

import hashlib
import html
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse, urlunparse

import requests

from app.config import FEED_SOURCES
from app.models import Article, FeedSource

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "EmbedPulse-Engineering-Reader/3.0 (+https://github.com/embedpulse)"
)
BLOCK_BREAK_RE = re.compile(r"</?(?:p|div|br|li|h[1-6]|tr|blockquote)[^>]*>", re.IGNORECASE)
SCRIPT_STYLE_RE = re.compile(r"<(?:script|style)[^>]*>.*?</(?:script|style)>", re.IGNORECASE | re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"[ \t\r\f\v]+")
MULTI_NL_RE = re.compile(r"\n{3,}")


def clean_html_text(raw: Optional[str], max_len: int = 380, preserve_paragraphs: bool = False) -> str:
    if not raw:
        return ""
    txt = SCRIPT_STYLE_RE.sub(" ", raw)
    txt = html.unescape(txt)
    if preserve_paragraphs:
        txt = BLOCK_BREAK_RE.sub("\n\n", txt)
        txt = HTML_TAG_RE.sub(" ", txt)
        lines = [SPACE_RE.sub(" ", ln).strip() for ln in txt.splitlines()]
        txt = "\n\n".join(ln for ln in lines if len(ln) > 2)
        txt = MULTI_NL_RE.sub("\n\n", txt).strip()
    else:
        txt = HTML_TAG_RE.sub(" ", txt)
        txt = re.sub(r"\s+", " ", txt).strip()

    if len(txt) > max_len:
        return txt[: max_len - 3].rsplit(" ", 1)[0] + "..."
    return txt


def canonicalize_url(url: str) -> str:
    url = url.strip()
    if not url:
        return ""
    parsed = urlparse(url)
    clean_query = "&".join(
        part
        for part in parsed.query.split("&")
        if part and not part.lower().startswith(("utm_", "fbclid=", "gclid="))
    )
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", clean_query, ""))


def make_article_id(url: str, title: str) -> str:
    basis = canonicalize_url(url) or title.strip().lower()
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:16]


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else tag.lower()


def _child_texts_all(elem: ET.Element, names: Tuple[str, ...]) -> List[str]:
    found: List[str] = []
    for child in elem:
        if _local_tag(child.tag) in names:
            txt = "".join(child.itertext()).strip()
            if txt:
                found.append(txt)
    return found


def _child_text(elem: ET.Element, names: Tuple[str, ...]) -> str:
    vals = _child_texts_all(elem, names)
    return vals[0] if vals else ""


def _extract_link(elem: ET.Element) -> str:
    fallback = ""
    for child in elem:
        if _local_tag(child.tag) == "link":
            href = (child.attrib.get("href") or "").strip()
            rel = (child.attrib.get("rel") or "alternate").strip().lower()
            if href and rel == "alternate":
                return href
            if href and not fallback:
                fallback = href
            txt = (child.text or "").strip()
            if txt and not fallback:
                fallback = txt
    return fallback


def parse_rss_or_atom(xml_bytes: bytes, source: FeedSource, per_feed_limit: int = 10) -> List[Article]:
    now_iso = datetime.now().isoformat(timespec="seconds")
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        cleaned = xml_bytes.lstrip().decode("utf-8", errors="ignore")
        root = ET.fromstring(cleaned.encode("utf-8"))

    items = [el for el in root.iter() if _local_tag(el.tag) in ("item", "entry")]
    results: List[Article] = []

    for item in items[:per_feed_limit]:
        title = clean_html_text(_child_text(item, ("title",)), max_len=220)
        url = canonicalize_url(_extract_link(item) or _child_text(item, ("guid", "id")))
        if not title or not url.startswith(("http://", "https://")):
            continue

        # En uzun içerik alanını (content:encoded / content / description / summary) detaylı okuma için sakla
        candidates = _child_texts_all(item, ("encoded", "content", "description", "summary"))
        longest_raw = max(candidates, key=len) if candidates else ""
        short_raw = _child_text(item, ("description", "summary", "content", "encoded"))

        summary = clean_html_text(short_raw, max_len=360, preserve_paragraphs=False) or title
        detailed = clean_html_text(longest_raw, max_len=3600, preserve_paragraphs=True) or summary
        published = _child_text(item, ("pubdate", "published", "updated", "date")) or now_iso

        results.append(
            Article(
                id=make_article_id(url, title),
                title=title,
                url=url,
                source_name=source.name,
                region=source.region,
                category=source.default_category,
                published_at=published[:32],
                fetched_at=now_iso,
                summary=summary,
                detailed_content=detailed,
                score=source.priority_boost,
            )
        )
    return results


def fetch_hn_api(source: FeedSource, timeout: float = 10.0) -> List[Article]:
    now_iso = datetime.now().isoformat(timespec="seconds")
    resp = requests.get(source.url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    articles: List[Article] = []

    for hit in payload.get("hits", [])[:14]:
        title = clean_html_text(hit.get("title") or "", max_len=220)
        object_id = hit.get("objectID", "")
        hn_link = f"https://news.ycombinator.com/item?id={object_id}"
        url = canonicalize_url(hit.get("url") or hn_link)
        if not title or not url.startswith(("http://", "https://")):
            continue

        points = int(hit.get("points") or 0)
        comments = int(hit.get("num_comments") or 0)
        author = hit.get("author") or "hn"
        story_text = clean_html_text(hit.get("story_text") or "", max_len=2200, preserve_paragraphs=True)

        summary = (
            f"Küresel yazılım topluluğu gündeminde {points} puan ve {comments} mühendislik yorumu aldı."
        )
        detailed_parts = [
            f"Bu gelişme Hacker News küresel mühendislik topluluğunda @{author} tarafından paylaşıldı ve kısa sürede {points} oy ile {comments} teknik yoruma ulaştı.",
        ]
        if story_text:
            detailed_parts.append(story_text)
        detailed_parts.append(f"Topluluk tartışması ve ek referanslar: {hn_link}")
        detailed_parts.append(f"Birincil kaynak bağlantısı: {url}")

        articles.append(
            Article(
                id=make_article_id(url, title),
                title=title,
                url=url,
                source_name=source.name,
                region=source.region,
                category=source.default_category,
                published_at=(hit.get("created_at") or now_iso)[:32],
                fetched_at=now_iso,
                summary=summary,
                detailed_content="\n\n".join(detailed_parts),
                score=source.priority_boost + min(points / 20.0, 9.0),
            )
        )
    return articles


def fetch_github_api(source: FeedSource, timeout: float = 10.0) -> List[Article]:
    now_iso = datetime.now().isoformat(timespec="seconds")
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    resp = requests.get(source.url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    articles: List[Article] = []

    for repo in payload.get("items", [])[:10]:
        full_name = repo.get("full_name", "")
        desc = clean_html_text(repo.get("description") or "Açık kaynak mühendislik projesi.", 350)
        lang = repo.get("language") or "Çoklu Dil"
        stars = int(repo.get("stargazers_count") or 0)
        forks = int(repo.get("forks_count") or 0)
        open_issues = int(repo.get("open_issues_count") or 0)
        license_name = (repo.get("license") or {}).get("spdx_id") or "Açık Kaynak"
        url = repo.get("html_url") or ""
        if not full_name or not url.startswith("https://"):
            continue

        topics_list = repo.get("topics") or []
        topics = ", ".join(topics_list[:8])
        is_emb = any(t in ("embedded", "rtos", "riscv", "stm32", "firmware", "esp32") for t in topics_list)
        cat = "embedded" if is_emb else "software_dev"

        title = f"Açık Kaynak Radar: {full_name} ({lang} · ★ {stars:,})"
        summary = f"{desc}" + (f" — Konular: {topics}" if topics else "")
        detailed = (
            f"GitHub Deposu: {full_name}\n\n"
            f"Proje Özeti: {desc}\n\n"
            f"Teknik Metrikler:\n"
            f"• Ana Programlama Dili: {lang}\n"
            f"• Yıldız / Çatallama (Fork): {stars:,} ★ / {forks:,} fork\n"
            f"• Açık Issue Sayısı: {open_issues} (katkı vermek için incelenebilir)\n"
            f"• Lisans: {license_name}\n"
            + (f"• Teknoloji Etiketleri: {topics}\n" if topics else "")
        )

        articles.append(
            Article(
                id=make_article_id(url, title),
                title=title,
                url=url,
                source_name=source.name,
                region="GLOBAL",
                category=cat,
                published_at=(repo.get("pushed_at") or now_iso)[:32],
                fetched_at=now_iso,
                summary=summary,
                detailed_content=detailed,
                score=source.priority_boost + min(stars / 800.0, 8.0),
            )
        )
    return articles


def fetch_single_source(source: FeedSource, timeout: float = 10.0) -> Tuple[str, List[Article], Optional[str]]:
    try:
        if source.source_type == "hn_api":
            return source.name, fetch_hn_api(source, timeout=timeout), None
        if source.source_type == "github_api":
            return source.name, fetch_github_api(source, timeout=timeout), None
        resp = requests.get(source.url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        resp.raise_for_status()
        limit = 8 if source.source_type == "arxiv_api" else 10
        return source.name, parse_rss_or_atom(resp.content, source, per_feed_limit=limit), None
    except Exception as exc:  # noqa: BLE001
        return source.name, [], str(exc)


def deduplicate_articles(articles: List[Article]) -> List[Article]:
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    unique: List[Article] = []
    for art in articles:
        norm_title = re.sub(r"[^a-z0-9çğıöşü]+", "", art.title.lower())[:55]
        if art.id in seen_ids or (norm_title and norm_title in seen_titles):
            continue
        seen_ids.add(art.id)
        if norm_title:
            seen_titles.add(norm_title)
        unique.append(art)
    return unique


def get_verified_fallback_articles() -> List[Article]:
    """Tamamen gerçek, doğrulanmış resmi web sayfalarına işaret eden çevrimdışı test yedeği."""
    now_iso = datetime.now().isoformat(timespec="seconds")
    rows = [
        (
            "Zephyr RTOS Resmi Dokümantasyonu: STM32 ve RISC-V İçin Zero-Copy DMA ve Device Tree Mimarisi",
            "https://docs.zephyrproject.org/latest/hardware/peripherals/dma.html",
            "Zephyr RTOS",
            "GLOBAL",
            "embedded",
            "Zephyr RTOS çekirdeğinde yüksek hızlı UART, SPI ve Ethernet hatları için CPU kesme yükünü azaltan DMA ve Device Tree sürücü soyutlama mimarisi.",
            "Zephyr RTOS, mikrodenetleyici tabanlı gömülü sistemlerde Linux çekirdeğine benzer bir Device Tree (DTS) ve Kconfig soyutlaması sunar.\n\nDMA (Direct Memory Access) alt sistemi sayesinde çevrebirimlerden gelen yüksek frekanslı bayt akışları CPU çekirdeğini her baytta kesmeye sokmadan doğrudan SRAM üzerindeki Ring Buffer bölgelerine taşınır.",
            28.0,
        ),
        (
            "TÜBİTAK BİLGEM Araştırma Portalı: Gömülü Sistemler, Yarı İletken ve Siber Güvenlik Teknolojileri",
            "https://bilgem.tubitak.gov.tr/",
            "TÜBİTAK BİLGEM",
            "TR",
            "tr_tech",
            "Türkiye'de milli yarı iletken, RISC-V tabanlı işlemci mimarileri, gerçek zamanlı işletim sistemleri ve siber güvenlik AR-GE çalışmaları.",
            "TÜBİTAK BİLGEM bünyesinde yürütülen AR-GE çalışmaları; kritik savunma sistemleri, kriptografi, siber güvenlik, yapay zeka ve gömülü donanım/yazılım teknolojilerini kapsar.\n\nBilgisayar mühendisliği öğrencileri için staj, aday mühendislik ve derin teknoloji projelerini takip etmek açısından birincil referans noktasıdır.",
            27.0,
        ),
        (
            "Kubernetes ve Cloud-Native Backend Mimarisi: Konteyner Orkestrasyonu ve Otomatik Ölçekleme",
            "https://kubernetes.io/docs/concepts/overview/",
            "Kubernetes Resmi",
            "GLOBAL",
            "software_dev",
            "Modern backend ve mikroservis yazılımlarında Docker konteynerlerinin kesintisiz dağıtımı, yük dengelemesi ve self-healing yönetimi.",
            "Modern yazılım mühendisliğinde yüksek trafikli web ve API sistemleri tekil sunucular yerine konteyner kümesi üzerinde çalıştırılır.\n\nKubernetes; Linux Namespaces ve cgroups üzerine inşa edilen konteynerleri otomatik ölçekler, çöken kopyaları yeniden başlatır ve sıfır kesintili CI/CD dağıtımlarını mümkün kılar.",
            24.0,
        ),
        (
            "Hugging Face Araştırma Blogu: Açık Kaynak LLM Modelleri, RAG ve Otonom AI Agent Sistemleri",
            "https://huggingface.co/blog",
            "Hugging Face",
            "GLOBAL",
            "ai_data",
            "Büyük dil modellerinde INT8 Quantization, RAG (Retrieval-Augmented Generation) ve araç çağıran otonom yazılım agent mimarileri.",
            "Yapay zeka mühendisliği yalnızca model eğitmekten ibaret değildir; üretim ortamında düşük gecikmeli çıkarım (inference), vektör veritabanlarıyla RAG entegrasyonu ve deterministik araç çağıran AI Agent boru hatları kurmak modern yazılım geliştirmenin merkezine yerleşmiştir.",
            24.0,
        ),
        (
            "Linux Kernel Arşivi: Rust Desteği, eBPF Gözlemlenebilirliği ve Çekirdek Sürücü Gelişmeleri",
            "https://www.kernel.org/",
            "Linux Kernel",
            "GLOBAL",
            "cyber_sys",
            "Linux çekirdeğinde bellek güvenli Rust sürücü altyapısı, eBPF ağ/güvenlik programları ve yeni donanım mimarisi yamaları.",
            "Linux çekirdeği hem dünyadaki bulut sunucularının hem de endüstriyel Embedded Linux cihazlarının kalbidir.\n\neBPF sayesinde çekirdek modülü derlemeden güvenli gözlem yapılabilirken, Rust entegrasyonu sürücü katmanındaki bellek güvenliği zafiyetlerini (CVE) derleme aşamasında engellemeyi hedefler.",
            25.0,
        ),
    ]
    return [
        Article(
            id=make_article_id(url, title),
            title=title,
            url=url,
            source_name=src,
            region=reg,
            category=cat,
            published_at=now_iso,
            fetched_at=now_iso,
            summary=summary,
            detailed_content=detailed,
            score=sc,
        )
        for title, url, src, reg, cat, summary, detailed, sc in rows
    ]


def collect_all_news(
    sources: Optional[List[FeedSource]] = None,
    offline_demo: bool = False,
    max_workers: int = 10,
) -> Tuple[List[Article], Dict[str, str], bool]:
    if offline_demo:
        return get_verified_fallback_articles(), {}, True

    active_sources = sources or FEED_SOURCES
    collected: List[Article] = []
    errors: Dict[str, str] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_map = {pool.submit(fetch_single_source, src): src for src in active_sources}
        for fut in as_completed(future_map):
            name, items, err = fut.result()
            if err:
                errors[name] = err
            else:
                collected.extend(items)

    unique = deduplicate_articles(collected)
    if not unique:
        return get_verified_fallback_articles(), errors, True
    return unique, errors, False
