"""Dengeli kaynak yapılandırması: Gömülü Sistemler (%35-40 Ana Odak) + Tüm Yazılım Dalları (%60-65)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Tuple

from app.models import FeedSource

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
DB_PATH = DATA_DIR / "embedpulse.db"
ENV_PATH = BASE_DIR / ".env"
APP_PORT = 8765


def load_dotenv_file(env_path: Path = ENV_PATH) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_gemini_api_key() -> str:
    load_dotenv_file()
    return os.environ.get("GEMINI_API_KEY", "").strip()


def get_gemini_model() -> str:
    load_dotenv_file()
    return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()


CATEGORY_LABELS: Dict[str, str] = {
    "embedded": "Gömülü Sistemler & Donanım",
    "software_dev": "Yazılım, Backend & Web Mimarisi",
    "ai_data": "Yapay Zeka, LLM & Veri",
    "cyber_sys": "Siber Güvenlik, Linux & Sistem",
    "tr_tech": "Türkiye Yazılım & Teknoloji",
}


# ---------------------------------------------------------------------------
# GERÇEK CANLI KAYNAKLAR (Gömülü Ağırlıklı + Tüm Yazılım Mühendisliği Dalları)
# ---------------------------------------------------------------------------
FEED_SOURCES: List[FeedSource] = [
    # 1) GÖMÜLÜ SİSTEMLER & DONANIM (Ağırlıklı Ana Odak)
    FeedSource(
        name="Interrupt (Memfault)",
        url="https://interrupt.memfault.com/feed.xml",
        region="GLOBAL",
        default_category="embedded",
        priority_boost=22.0,
    ),
    FeedSource(
        name="CNX Software Embedded",
        url="https://www.cnx-software.com/feed/",
        region="GLOBAL",
        default_category="embedded",
        priority_boost=19.0,
    ),
    FeedSource(
        name="Hackaday",
        url="https://hackaday.com/blog/feed/",
        region="GLOBAL",
        default_category="embedded",
        priority_boost=18.0,
    ),
    FeedSource(
        name="Embedded.com",
        url="https://www.embedded.com/feed/",
        region="GLOBAL",
        default_category="embedded",
        priority_boost=19.0,
    ),
    FeedSource(
        name="Zephyr RTOS Blog",
        url="https://www.zephyrproject.org/feed/",
        region="GLOBAL",
        default_category="embedded",
        priority_boost=20.0,
    ),
    FeedSource(
        name="Embedded Artistry",
        url="https://embeddedartistry.com/feed/",
        region="GLOBAL",
        default_category="embedded",
        priority_boost=19.0,
    ),
    # 2) YAZILIM MÜHENDİSLİĞİ, BACKEND, WEB, BULUT & DEVOPS
    FeedSource(
        name="InfoQ (Yazılım Mimarisi)",
        url="https://feed.infoq.com/",
        region="GLOBAL",
        default_category="software_dev",
        priority_boost=17.0,
    ),
    FeedSource(
        name="The New Stack (Backend & Cloud)",
        url="https://thenewstack.io/feed/",
        region="GLOBAL",
        default_category="software_dev",
        priority_boost=16.0,
    ),
    FeedSource(
        name="DEV Community (Yazılım Geliştirme)",
        url="https://dev.to/feed",
        region="GLOBAL",
        default_category="software_dev",
        priority_boost=14.0,
    ),
    FeedSource(
        name="Hacker News (Yazılım & Sistem)",
        url=(
            "https://hn.algolia.com/api/v1/search_by_date?"
            "tags=story&query=software%20OR%20programming%20OR%20embedded%20OR%20backend%20OR%20rust%20OR%20linux"
            "&numericFilters=points>25&hitsPerPage=14"
        ),
        region="GLOBAL",
        default_category="software_dev",
        source_type="hn_api",
        priority_boost=16.0,
    ),
    # 3) YAPAY ZEKA, LLM, VERİ BİLİMİ & AKADEMİK
    FeedSource(
        name="Hugging Face Blog (AI & LLM)",
        url="https://huggingface.co/blog/feed.xml",
        region="GLOBAL",
        default_category="ai_data",
        priority_boost=17.0,
    ),
    FeedSource(
        name="arXiv (Yazılım, AI & Mimari)",
        url=(
            "http://export.arxiv.org/api/query?"
            "search_query=cat:cs.SE+OR+cat:cs.AI+OR+cat:cs.AR&sortBy=submittedDate&sortOrder=descending&max_results=8"
        ),
        region="GLOBAL",
        default_category="ai_data",
        source_type="arxiv_api",
        priority_boost=15.0,
    ),
    # 4) SİBER GÜVENLİK, LINUX ÇEKİRDEĞİ & AÇIK KAYNAK
    FeedSource(
        name="The Hacker News (Siber Güvenlik)",
        url="https://feeds.feedburner.com/TheHackersNews",
        region="GLOBAL",
        default_category="cyber_sys",
        priority_boost=17.0,
    ),
    FeedSource(
        name="LWN.net (Linux & Kernel)",
        url="https://lwn.net/headlines/rss",
        region="GLOBAL",
        default_category="cyber_sys",
        priority_boost=17.0,
    ),
    FeedSource(
        name="Phoronix (Linux & Donanım)",
        url="https://www.phoronix.com/rss.php",
        region="GLOBAL",
        default_category="cyber_sys",
        priority_boost=15.0,
    ),
    FeedSource(
        name="GitHub Açık Kaynak Radarı",
        url=(
            "https://api.github.com/search/repositories?"
            "q=stars:>150+pushed:>2026-01-01+(topic:embedded+OR+topic:rust+OR+topic:backend+OR+topic:ai)"
            "&sort=updated&order=desc&per_page=10"
        ),
        region="GLOBAL",
        default_category="software_dev",
        source_type="github_api",
        priority_boost=15.0,
    ),
    # 5) TÜRKİYE YAZILIM, GİRİŞİM, SAVUNMA VE GÖMÜLÜ EKOSİSTEMİ
    FeedSource(
        name="Google News TR (Yazılım & Yapay Zeka)",
        url=(
            "https://news.google.com/rss/search?"
            "q=%22yaz%C4%B1l%C4%B1m%22+OR+%22yapay+zeka%22+OR+%22siber+g%C3%BCvenlik%22+OR+%22bilgisayar+m%C3%BChendisli%C4%9Fi%22"
            "&hl=tr&gl=TR&ceid=TR:tr"
        ),
        region="TR",
        default_category="tr_tech",
        priority_boost=17.0,
    ),
    FeedSource(
        name="Google News TR (Gömülü & Savunma Teknolojisi)",
        url=(
            "https://news.google.com/rss/search?"
            "q=%22g%C3%B6m%C3%BCl%C3%BC+sistemler%22+OR+ASELSAN+OR+T%C3%9CB%C4%B0TAK+OR+HAVELSAN+OR+TEKNOFEST+OR+%22yerli+%C3%A7ip%22"
            "&hl=tr&gl=TR&ceid=TR:tr"
        ),
        region="TR",
        default_category="tr_tech",
        priority_boost=19.0,
    ),
    FeedSource(
        name="Webrazzi (TR Yazılım & Girişim)",
        url="https://webrazzi.com/feed/",
        region="TR",
        default_category="tr_tech",
        priority_boost=15.0,
    ),
    FeedSource(
        name="Technopat (TR Teknoloji & Yazılım)",
        url="https://www.technopat.net/feed/",
        region="TR",
        default_category="tr_tech",
        priority_boost=14.0,
    ),
    FeedSource(
        name="SavunmaSanayiST (TR Savunma & Aviyonik)",
        url="https://www.savunmasanayist.com/feed/",
        region="TR",
        default_category="tr_tech",
        priority_boost=17.0,
    ),
]


KEYWORD_WEIGHTS: List[Tuple[str, float, str]] = [
    # Gömülü Sistemler (En yüksek katsayı — ana ağırlık)
    ("embedded", 18.0, "embedded"),
    ("gömülü", 21.0, "embedded"),
    ("firmware", 19.0, "embedded"),
    ("rtos", 20.0, "embedded"),
    ("freertos", 19.0, "embedded"),
    ("zephyr", 19.0, "embedded"),
    ("risc-v", 19.0, "embedded"),
    ("riscv", 19.0, "embedded"),
    ("stm32", 20.0, "embedded"),
    ("esp32", 18.0, "embedded"),
    ("rp2350", 18.0, "embedded"),
    ("cortex-m", 19.0, "embedded"),
    ("fpga", 18.0, "embedded"),
    ("verilog", 17.0, "embedded"),
    ("microcontroller", 18.0, "embedded"),
    ("mikrodenetleyici", 20.0, "embedded"),
    ("bare-metal", 18.0, "embedded"),
    ("device tree", 18.0, "embedded"),
    ("yocto", 17.0, "embedded"),
    ("bootloader", 16.0, "embedded"),
    ("u-boot", 17.0, "embedded"),
    ("dma", 16.0, "embedded"),
    ("uart", 14.0, "embedded"),
    ("spi", 14.0, "embedded"),
    ("i2c", 14.0, "embedded"),
    ("can bus", 16.0, "embedded"),
    ("pcb", 14.0, "embedded"),
    ("tinyml", 17.0, "embedded"),
    ("aviyonik", 18.0, "embedded"),
    # Yazılım Mühendisliği, Web, Backend, Veritabanı & Bulut
    ("software architecture", 15.0, "software_dev"),
    ("yazılım", 14.0, "software_dev"),
    ("backend", 15.0, "software_dev"),
    ("frontend", 12.0, "software_dev"),
    ("typescript", 13.0, "software_dev"),
    ("python", 13.0, "software_dev"),
    ("golang", 13.0, "software_dev"),
    ("rust", 15.0, "software_dev"),
    ("c++", 14.0, "software_dev"),
    ("postgresql", 14.0, "software_dev"),
    ("database", 13.0, "software_dev"),
    ("veritabanı", 14.0, "software_dev"),
    ("redis", 13.0, "software_dev"),
    ("kafka", 14.0, "software_dev"),
    ("docker", 13.0, "software_dev"),
    ("kubernetes", 13.0, "software_dev"),
    ("microservice", 14.0, "software_dev"),
    ("api", 11.0, "software_dev"),
    ("grpc", 14.0, "software_dev"),
    ("webassembly", 15.0, "software_dev"),
    ("wasm", 14.0, "software_dev"),
    ("open source", 12.0, "software_dev"),
    ("açık kaynak", 13.0, "software_dev"),
    ("compiler", 14.0, "software_dev"),
    # Yapay Zeka, LLM & Veri
    ("llm", 15.0, "ai_data"),
    ("yapay zeka", 15.0, "ai_data"),
    ("artificial intelligence", 13.0, "ai_data"),
    ("machine learning", 13.0, "ai_data"),
    ("agent", 13.0, "ai_data"),
    ("rag", 14.0, "ai_data"),
    ("transformer", 14.0, "ai_data"),
    ("quantization", 15.0, "ai_data"),
    ("pytorch", 14.0, "ai_data"),
    ("cuda", 15.0, "ai_data"),
    ("npu", 14.0, "embedded"),
    # Siber Güvenlik, Linux & Sistem
    ("linux kernel", 16.0, "cyber_sys"),
    ("kernel", 14.0, "cyber_sys"),
    ("ebpf", 16.0, "cyber_sys"),
    ("vulnerability", 14.0, "cyber_sys"),
    ("zero-day", 16.0, "cyber_sys"),
    ("cve-", 15.0, "cyber_sys"),
    ("cybersecurity", 14.0, "cyber_sys"),
    ("siber güvenlik", 16.0, "cyber_sys"),
    ("encryption", 13.0, "cyber_sys"),
    # Türkiye Ekosistemi
    ("aselsan", 18.0, "tr_tech"),
    ("havelsan", 18.0, "tr_tech"),
    ("roketsan", 17.0, "tr_tech"),
    ("tusaş", 17.0, "tr_tech"),
    ("tübitak", 18.0, "tr_tech"),
    ("teknofest", 16.0, "tr_tech"),
    ("yerli çip", 20.0, "tr_tech"),
]

NEGATIVE_KEYWORDS: List[Tuple[str, float]] = [
    ("indirim", -22.0),
    ("kampanya", -22.0),
    ("hediye çeki", -25.0),
    ("dizi", -25.0),
    ("fragman", -25.0),
    ("magazin", -30.0),
    ("futbol", -30.0),
    ("burç", -30.0),
    ("dedikodu", -25.0),
]
