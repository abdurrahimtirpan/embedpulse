"""Obsidian ve Git uyumlu günlük Markdown bülten üretici + çift yönlü [x] tik senkronizasyonu."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from app.config import CATEGORY_LABELS, REPORTS_DIR
from app.models import Article, DailyBriefing
from app.storage import Storage

CHECKED_TERM_RE = re.compile(r"^\s*-\s*\[[xX]\]\s+.*?`term:([a-z0-9-]+)`", re.MULTILINE)


def sync_learned_from_markdown_reports(storage: Storage, reports_dir: Path = REPORTS_DIR) -> List[str]:
    if not reports_dir.exists():
        return []
    newly_learned: List[str] = []
    already_learned = storage.get_learned_keys()

    for md_file in sorted(reports_dir.glob("*.md")):
        if md_file.name.upper() == "INDEX.MD":
            continue
        content = md_file.read_text(encoding="utf-8", errors="ignore")
        for match in CHECKED_TERM_RE.finditer(content):
            tkey = match.group(1).strip().lower()
            if tkey and tkey not in already_learned:
                updated = storage.set_term_learned(tkey, learned=True)
                if updated:
                    already_learned.add(updated.term_key)
                    newly_learned.append(updated.term_key)
    return newly_learned


def write_daily_markdown_report(briefing: DailyBriefing, reports_dir: Path = REPORTS_DIR) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"{briefing.run_date}.md"

    lines: List[str] = [
        "---",
        f"date: {briefing.run_date}",
        f"mode: {briefing.mode}",
        f"total_articles: {len(briefing.articles)}",
        f"embedded_articles: {briefing.embedded_count}",
        f"tr_articles: {briefing.tr_count}",
        f"learned_terms_total: {briefing.learned_count}",
        "tags:",
        "  - bilgisayar-muhendisligi",
        "  - gomulu-sistemler",
        "  - yazilim-bulteni",
        "---",
        "",
        f"# EMBEDPULSE // Günlük Yazılım & Gömülü Sistemler Bülteni — {briefing.run_date}",
        "",
        briefing.executive_summary,
        "",
        "---",
        "",
        "## Kavram Laboratuvarı — Öğrendiğinde `[x]` İşaretle",
        "",
    ]

    if not briefing.active_terms:
        lines.append("*Katalogdaki tüm aktif teknik terimler tamamlandı!*")
        lines.append("")
    else:
        for term in briefing.active_terms[:18]:
            hot = " *(Bugünün haberinde geçti)*" if term.last_seen_date == briefing.run_date else ""
            lines.append(
                f"- [ ] **{term.title}** `[{term.category} · {term.difficulty}]` (`term:{term.term_key}`){hot}"
            )
            lines.append(f"  - **Tanım:** {term.short_def}")
            lines.append(f"  - **Mühendis Notu:** {term.deep_dive}")
            if term.last_article_url and term.last_article_title:
                lines.append(f"  - **Geçtiği Haber:** [{term.last_article_title}]({term.last_article_url})")
        lines.append("")

    lines.append("---")
    lines.append("")

    groups = [
        ("Gömülü Sistemler & Donanım (Ana Odak)", [a for a in briefing.articles if a.category == "embedded"]),
        ("Yazılım, Backend, Web & Bulut Mimarisi", [a for a in briefing.articles if a.category == "software_dev" and a.region != "TR"]),
        ("Yapay Zeka, LLM & Veri Mühendisliği", [a for a in briefing.articles if a.category == "ai_data" and a.region != "TR"]),
        ("Siber Güvenlik, Linux & Sistem", [a for a in briefing.articles if a.category == "cyber_sys" and a.region != "TR"]),
        ("Türkiye Yazılım, Girişim & Savunma Gündemi", [a for a in briefing.articles if a.region == "TR" and a.category != "embedded"]),
    ]

    for section_title, items in groups:
        if not items:
            continue
        lines.append(f"## {section_title}")
        lines.append("")
        for idx, art in enumerate(items, start=1):
            primary_url = art.translated_url or art.url
            lines.append(f"### {idx}. [{art.title}]({primary_url})")
            link_info = (
                f"[🇹🇷 Türkçe Kaynak]({art.translated_url}) · [Orijinal EN]({art.url})"
                if art.region != "TR" and art.translated_url and art.translated_url != art.url
                else f"[{art.source_name}]({art.url})"
            )
            lines.append(
                f"**Sinyal:** `{art.score:.0f}` · **Bölge:** `{art.region}` · "
                f"**Kaynak:** {art.source_name} ({link_info}) · "
                f"**Alan:** {CATEGORY_LABELS.get(art.category, art.category)}"
            )
            lines.append("")
            lines.append(art.ai_analysis or art.detailed_content or art.summary)
            lines.append("")
            if art.why_it_matters:
                lines.append(f"> **Mühendislik Çıkarımı:** {art.why_it_matters}")
                lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    _update_index(reports_dir, briefing)
    return report_path


def _update_index(reports_dir: Path, latest: DailyBriefing) -> None:
    files = sorted([p for p in reports_dir.glob("*.md") if p.name.upper() != "INDEX.MD"], reverse=True)
    lines = [
        "# EMBEDPULSE — Günlük Bülten Arşivi",
        "",
        f"- **Son Güncelleme:** `{latest.run_date}`",
        f"- **Öğrenilen Terim:** `{latest.learned_count} / {latest.total_terms_count}`",
        "",
        "## Arşiv",
        "",
    ]
    for f in files:
        lines.append(f"- [[{f.stem}]] — ([{f.name}](./{f.name}))")
    (reports_dir / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
