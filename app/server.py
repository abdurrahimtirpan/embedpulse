"""EmbedPulse v3.1 Web Sunucusu — Otomatik Güncelleme, Kademeli Haber Akışı, Haber Altı Özeti ve Sıfırdan Öğrenme Yolu."""

from __future__ import annotations

import json
import os
import threading
import time
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from app import __version__
from app.analyzer import run_hybrid_pipeline
from app.collectors import collect_all_news
from app.config import APP_PORT, CATEGORY_LABELS, ENV_PATH, get_gemini_api_key
from app.glossary import BUILTIN_ENGINEERING_TERMS, slugify_term
from app.models import DailyBriefing, TechnicalTerm
from app.reporter import sync_learned_from_markdown_reports, write_daily_markdown_report
from app.storage import Storage

_REFRESH_LOCK = threading.Lock()
_IS_REFRESHING = False


def perform_safe_refresh(storage: Storage) -> Dict[str, Any]:
    """Aynı anda tek bir güncelleme çalışmasını garanti eden güvenli haber çekme ve Türkçe çeviri."""
    global _IS_REFRESHING
    if not _REFRESH_LOCK.acquire(blocking=False):
        return {"ok": True, "already_running": True, "article_count": 0}
    _IS_REFRESHING = True
    try:
        storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
        sync_learned_from_markdown_reports(storage)
        raw_articles, errors, used_offline = collect_all_news()
        briefing, used_gemini = run_hybrid_pipeline(raw_articles, storage)
        report_path = write_daily_markdown_report(briefing)
        return {
            "ok": True,
            "already_running": False,
            "article_count": len(briefing.articles),
            "used_offline": used_offline,
            "used_gemini": used_gemini,
            "report_path": str(report_path),
            "errors_count": len(errors),
        }
    finally:
        _IS_REFRESHING = False
        _REFRESH_LOCK.release()


def _autonomous_scheduler_loop(storage: Storage) -> None:
    """Uygulama açık kaldığı sürece Antigravity gerekmeden her yeni günde ve 4 saatte bir kendi kendini günceller."""
    while True:
        try:
            if storage.needs_auto_refresh(max_age_hours=4.0):
                perform_safe_refresh(storage)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1800)  # 30 dakikada bir kontrol et


APP_HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>EmbedPulse — Sıfırdan Zirveye Yazılım & Gömülü Sistemler Radarı</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  :root {
    --scale: 1;
    --bg: #070a12;
    --panel: #101726;
    --panel-hover: #151f33;
    --panel-elev: #182338;
    --panel-code: #060911;
    --border: rgba(148, 163, 184, 0.17);
    --border-active: rgba(34, 211, 238, 0.52);
    --text: #f8fafc;
    --text-body: #dce6f5;
    --muted: #94a3b8;
    --cyan: #22d3ee;
    --emerald: #10b981;
    --blue: #3b82f6;
    --violet: #a78bfa;
    --amber: #f59e0b;
    --rose: #f43f5e;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
    background-color: var(--bg);
    background-image:
      radial-gradient(at 0% 0%, rgba(34, 211, 238, 0.10) 0px, transparent 45%),
      radial-gradient(at 100% 0%, rgba(16, 185, 129, 0.08) 0px, transparent 45%);
    color: var(--text);
    font-size: calc(16.5px * var(--scale));
    line-height: 1.66;
    min-height: 100vh;
    -webkit-font-smoothing: antialiased;
  }
  .mono, code, pre {
    font-family: 'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace;
    font-variant-numeric: tabular-nums;
  }
  a { color: inherit; text-decoration: none; }

  /* OTOMATİK GÜNCELLEME CANLI BİLDİRİM ŞERİDİ */
  .autoupdate-banner {
    display: none;
    background: linear-gradient(90deg, rgba(6, 182, 212, 0.2), rgba(16, 185, 129, 0.22));
    border-bottom: 1px solid rgba(16, 185, 129, 0.45);
    padding: 10px 24px; text-align: center;
    font-size: calc(14.5px * var(--scale)); font-weight: 700; color: #a7f3d0;
  }
  .autoupdate-banner.active { display: block; }

  .topbar {
    position: sticky; top: 0; z-index: 50;
    backdrop-filter: blur(16px);
    background: rgba(7, 10, 18, 0.92);
    border-bottom: 1px solid var(--border);
  }
  .topbar-inner {
    max-width: 1700px; margin: 0 auto; padding: 14px 30px;
    display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  }
  .brand { display: flex; align-items: center; gap: 14px; }
  .brand-badge {
    width: 44px; height: 44px; border-radius: 12px;
    background: linear-gradient(135deg, #06b6d4, #10b981);
    display: grid; place-items: center; color: #031518; font-weight: 900; font-size: 18px;
  }
  .brand h1 { font-size: calc(19px * var(--scale)); font-weight: 800; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .auto-pill {
    font-size: calc(12px * var(--scale)); font-weight: 700;
    padding: 3px 10px; border-radius: 99px;
    background: rgba(16,185,129,0.14); border: 1px solid rgba(16,185,129,0.4); color: #6ee7b7;
  }
  .brand p { font-size: calc(13.5px * var(--scale)); color: var(--muted); }

  .search-wrap { position: relative; flex: 1; max-width: 410px; min-width: 230px; }
  .search-box {
    width: 100%; background: var(--panel); border: 1px solid var(--border);
    color: var(--text); padding: 11px 16px 11px 40px; border-radius: 12px;
    font-size: calc(15px * var(--scale));
  }
  .search-box:focus { outline: none; border-color: var(--cyan); }
  .search-icon { position: absolute; left: 13px; top: 50%; transform: translateY(-50%); }

  .top-actions { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
  .font-controls {
    display: inline-flex; background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; overflow: hidden;
  }
  .font-btn {
    cursor: pointer; border: none; background: transparent; color: var(--muted);
    padding: 8px 11px; font-weight: 700; font-size: 14px;
  }
  .font-btn:hover, .font-btn.active { background: var(--panel-elev); color: #fff; }

  .btn {
    cursor: pointer; border: 1px solid var(--border); background: var(--panel-elev);
    color: var(--text); padding: 10px 15px; border-radius: 11px;
    font-size: calc(14px * var(--scale)); font-weight: 700;
    display: inline-flex; align-items: center; gap: 7px; transition: 0.15s;
  }
  .btn:hover { border-color: var(--cyan); }
  .btn-primary {
    background: linear-gradient(135deg, #06b6d4, #10b981);
    color: #031318; font-weight: 800; border: none;
  }
  .btn-primary:disabled { opacity: 0.6; cursor: wait; }

  .page { max-width: 1700px; margin: 0 auto; padding: 24px 30px 72px; }

  /* ÜST ÖZET VE SEVİYE */
  .overview-grid {
    display: grid; grid-template-columns: 1.85fr 1fr; gap: 20px; margin-bottom: 22px;
  }
  @media (max-width: 1100px) { .overview-grid { grid-template-columns: 1fr; } }

  .overview-card {
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 18px; padding: 20px 24px;
  }
  .section-label {
    font-size: calc(12.5px * var(--scale)); font-weight: 800; letter-spacing: 0.7px;
    text-transform: uppercase; color: var(--cyan); margin-bottom: 9px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }
  .exec-lines { display: flex; flex-direction: column; gap: 7px; font-size: calc(15.5px * var(--scale)); color: var(--text-body); }

  .xp-panel { display: flex; align-items: center; gap: 18px; }
  .xp-ring {
    width: 82px; height: 82px; border-radius: 50%;
    border: 6px solid rgba(34, 211, 238, 0.22);
    border-top-color: var(--emerald); border-right-color: var(--cyan);
    display: grid; place-items: center; font-weight: 800; font-size: calc(18px * var(--scale));
    flex-shrink: 0;
  }

  /* İKİ SÜTUNLU GÖVDE */
  .main-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.8fr) minmax(420px, 1fr);
    gap: 26px;
    align-items: start;
  }
  @media (max-width: 1180px) { .main-grid { grid-template-columns: 1fr; } }

  .tabs-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
  .tab-btn {
    cursor: pointer; padding: 10px 16px; border-radius: 12px;
    font-size: calc(14.5px * var(--scale)); font-weight: 700;
    background: var(--panel); border: 1px solid var(--border); color: var(--muted);
    display: inline-flex; align-items: center; gap: 8px; transition: 0.15s;
  }
  .tab-btn:hover { color: #fff; border-color: rgba(148,163,184,0.4); }
  .tab-btn.active {
    color: #fff; background: rgba(34, 211, 238, 0.15);
    border-color: var(--cyan);
  }
  .tab-btn.academy-tab {
    border-color: rgba(16, 185, 129, 0.45); color: #6ee7b7;
  }
  .tab-btn.academy-tab.active {
    background: rgba(16, 185, 129, 0.2); border-color: var(--emerald); color: #fff;
  }
  .count-chip {
    font-size: calc(12.5px * var(--scale)); padding: 1px 8px; border-radius: 99px;
    background: rgba(255,255,255,0.09); color: var(--text);
  }

  /* ZAMAN / KADEMELİ AKIŞ ÇUBUĞU */
  .time-filter-bar {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 10px; margin-bottom: 18px; padding: 10px 14px;
    background: rgba(16, 23, 38, 0.65); border: 1px solid var(--border); border-radius: 12px;
    font-size: calc(13.5px * var(--scale)); color: var(--muted);
  }
  .time-pills { display: flex; gap: 6px; flex-wrap: wrap; }
  .time-pill {
    cursor: pointer; padding: 5px 12px; border-radius: 8px; border: 1px solid var(--border);
    background: transparent; color: var(--muted); font-size: calc(13px * var(--scale)); font-weight: 700;
  }
  .time-pill.active { background: var(--panel-elev); color: var(--cyan); border-color: var(--cyan); }

  /* HABER KARTLARI + ALT ÖZET + SIFIRDAN ÖĞRETİCİ KUTU */
  .feed-stack { display: flex; flex-direction: column; gap: 20px; }

  .story-card {
    cursor: pointer;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 24px 28px;
    position: relative;
    transition: transform 0.16s ease, border-color 0.16s ease, background 0.16s ease;
  }
  .story-card:hover {
    background: var(--panel-hover);
    border-color: var(--border-active);
    transform: translateY(-2px);
  }
  .story-card.older-story {
    opacity: 0.93;
  }
  .story-stripe {
    position: absolute; left: 0; top: 18px; bottom: 18px; width: 4px;
    border-radius: 0 4px 4px 0; background: var(--stripe, var(--cyan));
  }

  .story-top {
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; flex-wrap: wrap; margin-bottom: 12px;
  }
  .badges-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .pill {
    font-size: calc(13px * var(--scale)); font-weight: 700;
    padding: 4px 11px; border-radius: 8px; border: 1px solid transparent;
  }
  .pill-new { background: rgba(16,185,129,0.2); color: #6ee7b7; border-color: rgba(16,185,129,0.5); }
  .pill-age { background: rgba(148,163,184,0.12); color: #94a3b8; border-color: rgba(148,163,184,0.25); }
  .pill-emb { background: rgba(34,211,238,0.13); color: #67e8f9; border-color: rgba(34,211,238,0.3); }
  .pill-sw  { background: rgba(59,130,246,0.15); color: #93c5fd; border-color: rgba(59,130,246,0.35); }
  .pill-ai  { background: rgba(167,139,250,0.15); color: #ddd6fe; border-color: rgba(167,139,250,0.35); }
  .pill-cy  { background: rgba(245,158,11,0.15); color: #fde68a; border-color: rgba(245,158,11,0.35); }
  .pill-tr  { background: rgba(244,63,94,0.16); color: #fda4af; border-color: rgba(244,63,94,0.38); }
  .pill-glb { background: rgba(148,163,184,0.12); color: #cbd5e1; border-color: rgba(148,163,184,0.22); }

  .score-badge {
    font-size: calc(13.5px * var(--scale)); font-weight: 800; color: #34d399;
    background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.3);
    padding: 4px 11px; border-radius: 8px;
  }

  .story-title {
    font-size: calc(22px * var(--scale));
    font-weight: 800; line-height: 1.38; color: #ffffff; margin-bottom: 6px;
  }
  .story-source {
    font-size: calc(14px * var(--scale)); color: var(--muted); font-weight: 600; margin-bottom: 14px;
  }

  /* HABERİN ALTINDAKİ NET ÖZET KUTUSU */
  .card-summary-box {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-left: 4px solid var(--cyan);
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 12px;
  }
  .box-kicker {
    font-size: calc(12.5px * var(--scale)); font-weight: 800; text-transform: uppercase;
    letter-spacing: 0.6px; color: var(--cyan); margin-bottom: 5px;
  }
  .card-summary-text {
    font-size: calc(15.8px * var(--scale)); color: var(--text-body); line-height: 1.65;
  }

  /* HABERİN ALTINDAKİ TEMELDEN ÖĞRETİCİ KUTU */
  .card-tutor-box {
    background: rgba(16, 185, 129, 0.07);
    border: 1px solid rgba(16, 185, 129, 0.24);
    border-radius: 12px;
    padding: 13px 17px;
    margin-bottom: 15px;
    font-size: calc(15px * var(--scale));
    color: #d1fae5;
    line-height: 1.62;
  }
  .tutor-kicker {
    font-size: calc(12.5px * var(--scale)); font-weight: 800; text-transform: uppercase;
    letter-spacing: 0.6px; color: #34d399; margin-bottom: 4px;
  }

  .story-footer {
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; flex-wrap: wrap; padding-top: 13px;
    border-top: 1px solid rgba(148, 163, 184, 0.12);
  }
  .term-tags { display: flex; flex-wrap: wrap; gap: 7px; }
  .term-tag {
    cursor: pointer; font-size: calc(13px * var(--scale)); font-weight: 700;
    padding: 4px 11px; border-radius: 8px;
    background: rgba(34, 211, 238, 0.1); border: 1px solid rgba(34, 211, 238, 0.32);
    color: #67e8f9;
  }
  .term-tag:hover { background: rgba(34, 211, 238, 0.25); }

  .card-actions { display: flex; align-items: center; gap: 10px; }
  .detail-hint-btn {
    font-size: calc(13.5px * var(--scale)); font-weight: 700;
    padding: 8px 14px; border-radius: 10px;
    background: rgba(255,255,255,0.07); border: 1px solid var(--border); color: #fff;
  }
  .source-link-btn {
    font-size: calc(13.5px * var(--scale)); font-weight: 700;
    padding: 8px 15px; border-radius: 10px;
    background: rgba(59, 130, 246, 0.18); border: 1px solid rgba(59, 130, 246, 0.48);
    color: #93c5fd;
  }
  .source-link-btn:hover { background: #2563eb; color: #fff; }

  /* SAĞ YAPIŞKAN PANEL & SIFIRDAN DERS KARTLARI */
  .sidebar {
    position: sticky; top: 86px;
    background: linear-gradient(180deg, #11192b 0%, #0c1220 100%);
    border: 1px solid rgba(34, 211, 238, 0.3);
    border-radius: 20px;
    padding: 22px;
    max-height: calc(100vh - 104px);
    overflow-y: auto;
  }
  .sidebar::-webkit-scrollbar { width: 6px; }
  .sidebar::-webkit-scrollbar-thumb { background: #293852; border-radius: 4px; }

  .sidebar h2 { font-size: calc(19px * var(--scale)); font-weight: 800; margin-bottom: 4px; }
  .sidebar-lead { font-size: calc(14px * var(--scale)); color: var(--muted); margin-bottom: 14px; }

  .mode-tabs {
    display: grid; grid-template-columns: 1fr 1fr; gap: 6px;
    background: #070b13; padding: 4px; border-radius: 12px; border: 1px solid var(--border);
    margin-bottom: 15px;
  }
  .mode-tab {
    cursor: pointer; border: none; background: transparent; color: var(--muted);
    padding: 9px 12px; border-radius: 9px; font-size: calc(13.5px * var(--scale)); font-weight: 700;
  }
  .mode-tab.active { background: var(--panel-elev); color: var(--cyan); }

  .term-card {
    background: var(--panel-elev); border: 1px solid var(--border);
    border-radius: 17px; padding: 20px; margin-bottom: 14px;
  }
  .term-title { font-size: calc(20px * var(--scale)); font-weight: 800; color: #fff; margin: 9px 0; line-height: 1.32; }
  .analogy-box {
    background: rgba(245, 158, 11, 0.09); border: 1px solid rgba(245, 158, 11, 0.3);
    border-radius: 12px; padding: 12px 14px; margin-bottom: 12px;
    font-size: calc(15px * var(--scale)); color: #fef3c7; line-height: 1.6;
  }
  .term-def { font-size: calc(15.5px * var(--scale)); color: var(--text-body); margin-bottom: 12px; line-height: 1.62; }
  .code-box {
    background: var(--panel-code); border: 1px solid rgba(34,211,238,0.22);
    border-radius: 11px; padding: 12px 14px; margin-bottom: 12px;
    font-size: calc(13.5px * var(--scale)); color: #67e8f9;
    overflow-x: auto; white-space: pre-wrap; word-break: break-word;
  }
  .term-note {
    font-size: calc(14.5px * var(--scale)); color: #a7f3d0;
    background: rgba(16,185,129,0.08); border-left: 3px solid var(--emerald);
    padding: 10px 13px; border-radius: 0 10px 10px 0; margin-bottom: 12px;
  }
  .quiz-box {
    background: rgba(167, 139, 250, 0.09); border: 1px dashed rgba(167, 139, 250, 0.4);
    border-radius: 11px; padding: 11px 14px; margin-bottom: 14px;
    font-size: calc(14.2px * var(--scale));
  }
  .quiz-ans { display: none; margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.1); color: #6ee7b7; font-weight: 600; }
  .quiz-box.revealed .quiz-ans { display: block; }

  .learn-btn {
    cursor: pointer; width: 100%; padding: 13px 16px; border-radius: 12px;
    border: 1px solid rgba(16,185,129,0.55);
    background: linear-gradient(135deg, rgba(16,185,129,0.24), rgba(6,182,212,0.2));
    color: #ecfdf5; font-size: calc(14.5px * var(--scale)); font-weight: 800;
    display: flex; align-items: center; justify-content: center; gap: 8px;
  }
  .learn-btn:hover { background: linear-gradient(135deg, #10b981, #06b6d4); color: #021510; }

  /* DETAYLI HABER OKUMA MODALI */
  .modal-overlay {
    position: fixed; inset: 0; z-index: 90;
    background: rgba(3, 6, 13, 0.84); backdrop-filter: blur(10px);
    display: none; align-items: center; justify-content: center; padding: 22px;
  }
  .modal-overlay.open { display: flex; }
  .reader-modal {
    background: #0e1525; border: 1px solid rgba(34, 211, 238, 0.45);
    border-radius: 22px; width: 100%; max-width: 980px; max-height: 90vh;
    overflow-y: auto; padding: 32px 36px; box-shadow: 0 28px 80px rgba(0,0,0,0.75);
  }
  .reader-top {
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; margin-bottom: 18px; padding-bottom: 14px; border-bottom: 1px solid var(--border);
  }
  .close-btn {
    cursor: pointer; background: var(--panel-elev); border: 1px solid var(--border);
    color: #fff; padding: 8px 15px; border-radius: 10px; font-size: 14px; font-weight: 700;
  }
  .reader-title { font-size: calc(28px * var(--scale)); font-weight: 800; line-height: 1.32; margin-bottom: 14px; }
  .reader-cta-bar {
    display: flex; flex-wrap: wrap; align-items: center; gap: 12px;
    margin-bottom: 22px; padding: 14px 18px; border-radius: 14px;
    background: rgba(37, 99, 235, 0.1); border: 1px solid rgba(59, 130, 246, 0.32);
  }
  .open-origin-btn {
    cursor: pointer; padding: 12px 20px; border-radius: 11px;
    background: linear-gradient(135deg, #2563eb, #06b6d4); color: #fff;
    font-weight: 800; font-size: calc(15px * var(--scale)); border: none;
  }
  .reader-content { font-size: calc(17.5px * var(--scale)); line-height: 1.78; color: #e5eefb; margin-bottom: 22px; }
  .reader-content p { margin-bottom: 14px; }
  .reader-box { background: var(--panel); border: 1px solid var(--border); border-radius: 16px; padding: 20px 24px; margin-bottom: 18px; }
  .reader-box h4 { font-size: calc(16.5px * var(--scale)); font-weight: 800; color: var(--cyan); margin-bottom: 10px; }
  .field {
    width: 100%; background: #070b13; border: 1px solid var(--border);
    color: var(--text); padding: 11px 14px; border-radius: 10px;
    font-size: calc(14.5px * var(--scale)); margin-bottom: 12px;
  }

  .toast {
    position: fixed; bottom: 26px; right: 28px; z-index: 120;
    background: #065f46; border: 1px solid var(--emerald); color: #ecfdf5;
    padding: 14px 20px; border-radius: 13px; font-size: 15px; font-weight: 700;
    box-shadow: 0 14px 35px rgba(0,0,0,0.55); opacity: 0; transform: translateY(10px);
    pointer-events: none; transition: 0.22s ease;
  }
  .toast.show { opacity: 1; transform: translateY(0); }
</style>
</head>
<body>

<div id="autoUpdateBanner" class="autoupdate-banner">
  🔄 Antigravity gerekmeden günün yeni haberleri otomatik çekiliyor ve Türkçeye çevriliyor... (Mevcut haberleri okumaya devam edebilirsin)
</div>

<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <div class="brand-badge mono">EP</div>
      <div>
        <h1>
          <span>EmbedPulse Mühendislik Akademisi & Radarı</span>
          <span id="autoStatusPill" class="auto-pill">🟢 Otomatik Güncelleme Aktif</span>
        </h1>
        <p>Antigravity gerektirmeden kendi kendini günceller · Eski haberler silinmez, 7 günde kademeli yaşlanır</p>
      </div>
    </div>

    <div class="search-wrap">
      <span class="search-icon">🔍</span>
      <input id="searchInput" class="search-box" type="text" placeholder="Konu veya teknoloji ara (STM32, RTOS, Docker, Rust, AI)..." oninput="renderMainArea()" />
    </div>

    <div class="top-actions">
      <div class="font-controls" title="Yazı Boyutu">
        <button class="font-btn" data-scale="0.95" onclick="setFontScale(0.95)">A-</button>
        <button class="font-btn active" data-scale="1" onclick="setFontScale(1)">A</button>
        <button class="font-btn" data-scale="1.14" onclick="setFontScale(1.14)">A+</button>
        <button class="font-btn" data-scale="1.26" onclick="setFontScale(1.26)">A++</button>
      </div>
      <button class="btn" onclick="openSimpleModal('termModal')">+ Terim Ekle</button>
      <button id="refreshBtn" class="btn btn-primary" onclick="triggerRefresh(false)">Şimdi Yenile</button>
    </div>
  </div>
</header>

<div class="page">
  <section class="overview-grid">
    <div class="overview-card">
      <div class="section-label">
        <span>GÜNÜN YAZILIM & GÖMÜLÜ MÜHENDİSLİK ÖZETİ</span>
        <span id="lastSyncLabel" class="mono" style="color:var(--muted);"></span>
      </div>
      <div id="execLines" class="exec-lines">Yükleniyor...</div>
    </div>

    <div class="overview-card xp-panel">
      <div id="xpRing" class="xp-ring mono">0%</div>
      <div>
        <div class="section-label" style="margin-bottom:4px;">TEMELDEN ZİRVEYE İLERLEME</div>
        <h3 id="rankLabel" style="font-size:calc(18.5px * var(--scale));font-weight:800;margin-bottom:4px;">Mühendis Adayı</h3>
        <div id="xpText" style="font-size:calc(14.5px * var(--scale));color:var(--muted);">0 / 0 temel ders tamamlandı</div>
      </div>
    </div>
  </section>

  <div class="main-grid">
    <!-- SOL ANA ALAN -->
    <main>
      <div class="tabs-bar" id="tabsBar">
        <button class="tab-btn active" data-cat="all" onclick="setCat('all')">Tüm Haberler <span id="cAll" class="count-chip mono">0</span></button>
        <button class="tab-btn academy-tab" data-cat="academy" onclick="setCat('academy')">🎓 Sıfırdan Öğrenme Yolu <span id="cAcad" class="count-chip mono">0</span></button>
        <button class="tab-btn" data-cat="embedded" onclick="setCat('embedded')">Gömülü Sistemler <span id="cEmb" class="count-chip mono">0</span></button>
        <button class="tab-btn" data-cat="software_dev" onclick="setCat('software_dev')">Yazılım & Backend <span id="cSw" class="count-chip mono">0</span></button>
        <button class="tab-btn" data-cat="ai_data" onclick="setCat('ai_data')">Yapay Zeka <span id="cAi" class="count-chip mono">0</span></button>
        <button class="tab-btn" data-cat="cyber_sys" onclick="setCat('cyber_sys')">Güvenlik & Linux <span id="cCy" class="count-chip mono">0</span></button>
        <button class="tab-btn" data-cat="TR" onclick="setCat('TR')">Türkiye <span id="cTr" class="count-chip mono">0</span></button>
        <button class="tab-btn" data-cat="saved" onclick="setCat('saved')">Kaydedilenler <span id="cSaved" class="count-chip mono">0</span></button>
      </div>

      <div id="timeFilterBar" class="time-filter-bar">
        <span>📅 <strong>Kademeli Akış:</strong> Yeni haberler en üstte başlar; eski haberler silinmez, 7 gün boyunca kademeli aşağı kayar.</span>
        <div class="time-pills">
          <button class="time-pill active" data-tf="rolling" onclick="setTimeFilter('rolling')">Kademeli Tümü (7 Gün)</button>
          <button class="time-pill" data-tf="today" onclick="setTimeFilter('today')">🆕 Sadece Bugün Yeni</button>
          <button class="time-pill" data-tf="older" onclick="setTimeFilter('older')">Önceki Günler</button>
        </div>
      </div>

      <div id="feedStack" class="feed-stack"></div>
    </main>

    <!-- SAĞ YAPIŞKAN PANEL: SIFIRDAN ÖĞRETİCİ KAVRAM LABORATUVARI -->
    <aside class="sidebar">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
        <h2>Temelden Kavram Kartları</h2>
        <span id="remTermsBadge" class="pill pill-emb mono">0</span>
      </div>
      <p class="sidebar-lead">Her kart konuyu önce günlük hayattan benzetmeyle sıfırdan anlatır. Öğrendiğine tik at, bir daha gösterilmesin.</p>

      <div class="mode-tabs">
        <button id="mDeck" class="mode-tab active" onclick="setLabMode('deck')">Adım Adım Ders Kartı</button>
        <button id="mList" class="mode-tab" onclick="setLabMode('list')">Tüm Liste</button>
      </div>

      <div id="labContent"></div>

      <details style="margin-top:16px;padding-top:14px;border-top:1px solid var(--border);">
        <summary style="cursor:pointer;font-size:calc(14px * var(--scale));color:var(--muted);font-weight:700;">
          Öğrenip Bitirdiğim Konular (<span id="learnedCnt">0</span>)
        </summary>
        <div id="learnedList" style="margin-top:10px;"></div>
      </details>
    </aside>
  </div>
</div>

<!-- TIKLAYINCA BÜYÜYEN DETAYLI HABER & DERS PENCERESİ -->
<div id="readerOverlay" class="modal-overlay" onclick="if(event.target===this)closeReader()">
  <div class="reader-modal">
    <div class="reader-top">
      <div id="rBadges" class="badges-row"></div>
      <div style="display:flex;gap:8px;">
        <button class="close-btn" onclick="stepReader(-1)">◀ Önceki</button>
        <button class="close-btn" onclick="stepReader(1)">Sonraki ▶</button>
        <button class="close-btn" onclick="closeReader()">✕ Kapat (ESC)</button>
      </div>
    </div>

    <h2 id="rTitle" class="reader-title"></h2>
    <div id="rOrigTitle" style="font-size:calc(14px * var(--scale));color:var(--muted);margin-top:-6px;margin-bottom:14px;display:none;"></div>

    <div class="reader-cta-bar">
      <a id="rOriginBtn" href="#" target="_blank" rel="noopener noreferrer" class="open-origin-btn" onclick="openExternalLink(event, this.href)">
        🇹🇷 Kaynağı Türkçe Web Sayfası Olarak Aç ↗
      </a>
      <a id="rRawEnBtn" href="#" target="_blank" rel="noopener noreferrer" class="btn" style="display:none;" onclick="openExternalLink(event, this.href)">
        🌐 Orijinal (EN) ↗
      </a>
      <button id="rSaveBtn" class="btn" onclick="toggleSaveCurrent()">☆ Kaydet</button>
    </div>

    <div class="reader-box" style="border-left:4px solid var(--cyan);">
      <h4>📌 Kısaca Haber Özeti</h4>
      <p id="rTldr" style="font-size:calc(16.5px * var(--scale));color:var(--text-body);"></p>
    </div>

    <div class="reader-box" style="background:rgba(16,185,129,0.08);border-color:rgba(16,185,129,0.32);">
      <h4 style="color:#34d399;">🎓 Sıfırdan Öğretici Anlatım (Bu Konunun Temeli Nedir?)</h4>
      <p id="rBeginner" style="font-size:calc(16.5px * var(--scale));color:#d1fae5;"></p>
    </div>

    <div class="reader-box">
      <h4>📰 Haberin Tam Detayı</h4>
      <div id="rBody" class="reader-content" style="margin-bottom:0;"></div>
    </div>

    <div id="rTermsSection" class="reader-box" style="display:none;">
      <h4>🧠 Bu Haberde Geçen Bilmediğin Kavramlar (Sıfırdan Öğren & Tik At)</h4>
      <div id="rTermsCards"></div>
    </div>
  </div>
</div>

<!-- YENİ TERİM EKLE MODALI -->
<div id="termModal" class="modal-overlay" onclick="if(event.target===this)closeSimpleModal('termModal')">
  <div class="reader-modal" style="max-width:540px;">
    <h3 style="font-size:22px;font-weight:800;margin-bottom:8px;">Kendi Çalışma Konunu Ekle</h3>
    <input id="ntTitle" class="field" placeholder="Konu / Terim Adı (örn: Pointer, Thread, WebSocket)" />
    <input id="ntCat" class="field" value="Temel Mühendislik" placeholder="Kategori" />
    <textarea id="ntAnalogy" class="field" rows="2" placeholder="Günlük hayattan benzetmen (opsiyonel)..."></textarea>
    <textarea id="ntDef" class="field" rows="3" placeholder="Türkçe açıklaması..."></textarea>
    <div style="display:flex;justify-content:flex-end;gap:10px;">
      <button class="btn" onclick="closeSimpleModal('termModal')">İptal</button>
      <button class="btn btn-primary" onclick="addCustomTerm()">Ekle</button>
    </div>
  </div>
</div>

<div id="toast" class="toast"></div>

<script>
let STATE = {
  run: null, articles: [], active_terms: [], learned_terms: [],
  counts: { learned: 0, total: 0, unlearned: 0 },
  needs_refresh: false, is_refreshing: false
};
let CURRENT_CAT = 'all';
let TIME_FILTER = 'rolling';
let LAB_MODE = 'deck';
let DECK_IDX = 0;
let VISIBLE_ARTICLES = [];
let READER_IDX = -1;
let AUTO_TRIGGERED_ONCE = false;

const savedScale = parseFloat(localStorage.getItem('ep_font_scale') || '1');
if (savedScale) setFontScale(savedScale);

function setFontScale(val) {
  document.documentElement.style.setProperty('--scale', String(val));
  localStorage.setItem('ep_font_scale', String(val));
  document.querySelectorAll('.font-btn').forEach(b => {
    b.classList.toggle('active', parseFloat(b.getAttribute('data-scale')) === val);
  });
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { closeReader(); closeSimpleModal('termModal'); }
  if (document.getElementById('readerOverlay').classList.contains('open')) {
    if (e.key === 'ArrowRight') stepReader(1);
    if (e.key === 'ArrowLeft') stepReader(-1);
  }
});

function esc(s) {
  return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(window._tt);
  window._tt = setTimeout(() => el.classList.remove('show'), 3400);
}

async function openExternalLink(event, url) {
  if (event) { event.preventDefault(); event.stopPropagation(); }
  if (!url || !url.startsWith('http')) return false;
  try {
    const res = await fetch('/api/open_url', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });
    const data = await res.json();
    if (data && data.ok) { showToast('Kaynak sayfa tarayıcıda açıldı ↗'); return false; }
  } catch (_) {}
  window.open(url, '_blank', 'noopener,noreferrer');
  return false;
}

function catStyle(a) {
  if (a.category === 'embedded') return { pill: 'pill-emb', label: 'Gömülü Sistemler', color: '#22d3ee' };
  if (a.category === 'software_dev') return { pill: 'pill-sw', label: 'Yazılım & Backend', color: '#3b82f6' };
  if (a.category === 'ai_data') return { pill: 'pill-ai', label: 'Yapay Zeka & Veri', color: '#a78bfa' };
  if (a.category === 'cyber_sys') return { pill: 'pill-cy', label: 'Siber Güvenlik & Linux', color: '#f59e0b' };
  return { pill: 'pill-tr', label: 'Türkiye Teknoloji', color: '#f43f5e' };
}

function ageLabelHtml(a) {
  if (!a.days_old || a.days_old === 0) {
    return `<span class="pill pill-new">🆕 BUGÜN YENİ</span>`;
  }
  if (a.days_old === 1) {
    return `<span class="pill pill-age">Dün eklendi</span>`;
  }
  return `<span class="pill pill-age">${a.days_old} gün önce</span>`;
}

async function loadState() {
  const res = await fetch('/api/state');
  STATE = await res.json();
  renderOverview();
  renderMainArea();
  renderLab();
  if (READER_IDX >= 0 && document.getElementById('readerOverlay').classList.contains('open')) {
    populateReader(READER_IDX);
  }

  // ANTIGRAVITY OLMADAN OTOMATİK GÜNCELLEME:
  // Kullanıcı sadece masaüstü kısayolundan uygulamayı açtığında yeni gün geldiyse veya >3 saat geçtiyse otomatik çeker!
  if (STATE.needs_refresh && !STATE.is_refreshing && !AUTO_TRIGGERED_ONCE) {
    AUTO_TRIGGERED_ONCE = true;
    triggerRefresh(true);
  }
}

function renderOverview() {
  const run = STATE.run || {};
  const createdStr = run.created_at ? run.created_at.replace('T', ' ').slice(0, 16) : 'Henüz yok';
  document.getElementById('lastSyncLabel').textContent = `Son Otomatik Kontrol: ${createdStr}`;

  const lines = String(run.executive_summary || 'Uygulama açılışta güncel haberleri otomatik tarar.')
    .split('\n').filter(Boolean);
  document.getElementById('execLines').innerHTML = lines.map(l => `<div>▸ ${esc(l)}</div>`).join('');

  const { learned, total, unlearned } = STATE.counts;
  const pct = total > 0 ? Math.round((learned / total) * 100) : 0;
  document.getElementById('xpRing').textContent = `${pct}%`;
  document.getElementById('xpText').textContent = `${learned} / ${total} temel mühendislik konusu tamamlandı (${learned * 25} XP)`;
  document.getElementById('remTermsBadge').textContent = `${unlearned} Ders`;
  document.getElementById('cAcad').textContent = unlearned;
  document.getElementById('rankLabel').textContent =
    learned >= 18 ? 'Kıdemli Sistem & Yazılım Mimarı' :
    learned >= 10 ? 'Uygulamalı Yazılım & Gömülü Mühendisi' :
    learned >= 4  ? 'Temelleri Sağlam Geliştirici' : 'Sıfırdan Yükselen Mühendis Adayı';

  const arts = STATE.articles || [];
  document.getElementById('cAll').textContent = arts.length;
  document.getElementById('cEmb').textContent = arts.filter(a => a.category === 'embedded').length;
  document.getElementById('cSw').textContent = arts.filter(a => a.category === 'software_dev').length;
  document.getElementById('cAi').textContent = arts.filter(a => a.category === 'ai_data').length;
  document.getElementById('cCy').textContent = arts.filter(a => a.category === 'cyber_sys').length;
  document.getElementById('cTr').textContent = arts.filter(a => a.region === 'TR').length;
  document.getElementById('cSaved').textContent = arts.filter(a => a.is_saved).length;
}

function setCat(cat) {
  CURRENT_CAT = cat;
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.getAttribute('data-cat') === cat));
  document.getElementById('timeFilterBar').style.display = (cat === 'academy') ? 'none' : 'flex';
  renderMainArea();
}

function setTimeFilter(tf) {
  TIME_FILTER = tf;
  document.querySelectorAll('.time-pill').forEach(b => b.classList.toggle('active', b.getAttribute('data-tf') === tf));
  renderMainArea();
}

function renderMainArea() {
  if (CURRENT_CAT === 'academy') {
    renderAcademyCurriculum();
  } else {
    renderFeed();
  }
}

/* SIFIRDAN ÖĞRENME YOLU (ADIM ADIM MÜFREDAT SEKMESİ) */
function renderAcademyCurriculum() {
  const q = document.getElementById('searchInput').value.trim().toLowerCase();
  const stack = document.getElementById('feedStack');
  const terms = (STATE.active_terms || []).slice().sort((a, b) => (a.step_order || 50) - (b.step_order || 50));
  const filtered = terms.filter(t => !q || `${t.title} ${t.analogy} ${t.short_def} ${t.category}`.toLowerCase().includes(q));

  if (!filtered.length) {
    stack.innerHTML = `<div class="overview-card" style="text-align:center;padding:42px;color:var(--emerald);font-weight:800;">🎉 Tebrikler! Müfredattaki tüm temel ve ileri dersleri tamamladın.</div>`;
    return;
  }

  stack.innerHTML = filtered.map((t, i) => renderEducationalTermCardHtml(t, i + 1, true)).join('');
}

function renderEducationalTermCardHtml(t, displayStep, wideMode) {
  return `
    <div class="term-card" style="${wideMode ? 'padding:26px 30px;border-radius:20px;' : ''}">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;">
        <div class="badges-row">
          <span class="pill pill-new mono">DERS #${t.step_order || displayStep}</span>
          <span class="pill pill-emb">${esc(t.category)}</span>
          <span class="pill pill-glb">${esc(t.difficulty)}</span>
        </div>
        <span class="score-badge mono">+25 XP</span>
      </div>

      <h3 class="term-title" style="${wideMode ? 'font-size:calc(23px * var(--scale));' : ''}">${esc(t.title)}</h3>

      ${t.analogy ? `
        <div class="analogy-box">
          <strong>💡 Sıfırdan Günlük Hayat Benzetmesi:</strong><br/>
          ${esc(t.analogy)}
        </div>
      ` : ''}

      <p class="term-def"><strong>📘 Teknik Tanımı:</strong> ${esc(t.short_def)}</p>

      ${t.code_snippet ? `<pre class="code-box mono">${esc(t.code_snippet)}</pre>` : ''}

      <div class="term-note"><strong>🚀 Gerçek Mühendislikte Nerede İşine Yarar?</strong><br/>${esc(t.deep_dive)}</div>

      ${t.quiz_question ? `
        <div class="quiz-box" onclick="this.classList.toggle('revealed')" style="cursor:pointer;">
          <div style="color:#ddd6fe;font-weight:700;">🎯 Kendini Test Et (Cevabı görmek için tıkla):</div>
          <div style="margin-top:4px;color:var(--text);">${esc(t.quiz_question)}</div>
          <div class="quiz-ans">✓ Cevap: ${esc(t.quiz_answer)}</div>
        </div>
      ` : ''}

      <button class="learn-btn" onclick="markLearned('${esc(t.term_key)}', true)">
        ✓ Bu Konuyu Tamamen Öğrendim — Gizle ve İlerle (+25 XP)
      </button>
    </div>
  `;
}

function renderFeed() {
  const q = document.getElementById('searchInput').value.trim().toLowerCase();
  const learnedSet = new Set((STATE.learned_terms || []).map(t => t.term_key));

  VISIBLE_ARTICLES = (STATE.articles || []).filter(a => {
    if (TIME_FILTER === 'today' && (a.days_old || 0) > 0) return false;
    if (TIME_FILTER === 'older' && (a.days_old || 0) === 0) return false;
    if (CURRENT_CAT === 'embedded' && a.category !== 'embedded') return false;
    if (CURRENT_CAT === 'software_dev' && a.category !== 'software_dev') return false;
    if (CURRENT_CAT === 'ai_data' && a.category !== 'ai_data') return false;
    if (CURRENT_CAT === 'cyber_sys' && a.category !== 'cyber_sys') return false;
    if (CURRENT_CAT === 'TR' && a.region !== 'TR') return false;
    if (CURRENT_CAT === 'saved' && !a.is_saved) return false;
    if (q && !`${a.title} ${a.tldr_summary} ${a.beginner_guide} ${a.source_name}`.toLowerCase().includes(q)) return false;
    return true;
  });

  const stack = document.getElementById('feedStack');
  if (!VISIBLE_ARTICLES.length) {
    stack.innerHTML = `<div class="overview-card" style="text-align:center;color:var(--muted);padding:42px;">Bu filtrede gösterilecek haber bulunamadı.</div>`;
    return;
  }

  stack.innerHTML = VISIBLE_ARTICLES.map((a, idx) => {
    const cs = catStyle(a);
    const termChips = (a.matched_terms || [])
      .filter(k => !learnedSet.has(k))
      .slice(0, 5)
      .map(k => `<span class="term-tag mono" onclick="event.stopPropagation();focusTermInLab('${esc(k)}')">🧠 #${esc(k)}</span>`)
      .join('');

    return `
      <article class="story-card ${(a.days_old || 0) > 0 ? 'older-story' : ''}" style="--stripe:${cs.color}" onclick="openReader(${idx})">
        <span class="story-stripe"></span>
        <div class="story-top">
          <div class="badges-row">
            ${ageLabelHtml(a)}
            <span class="pill ${a.region === 'TR' ? 'pill-tr' : 'pill-glb'}">${a.region === 'TR' ? '🇹🇷 TÜRKİYE' : '🌍 DÜNYA'}</span>
            <span class="pill ${cs.pill}">${cs.label}</span>
          </div>
          <span class="score-badge mono">${Math.round(a.effective_score || a.score)} Puan</span>
        </div>

        <h3 class="story-title">${esc(a.title)}</h3>
        <div class="story-source">${esc(a.source_name)} · İlk eklenme: ${esc(a.first_seen_date || '')} · Karta tıklayınca tam okuma penceresi açılır</div>

        <!-- HABERİN ALTINDAKİ NET ÖZET BÖLÜMÜ -->
        <div class="card-summary-box">
          <div class="box-kicker">📌 Kısaca Haber Özeti</div>
          <div class="card-summary-text">${esc(a.tldr_summary || a.summary)}</div>
        </div>

        <!-- SIFIRDAN ÖĞRETİCİ TEMEL ANLATIM KUTUSU -->
        ${a.beginner_guide ? `
          <div class="card-tutor-box">
            <div class="tutor-kicker">🎓 Temelden Öğrenelim</div>
            <div>${esc(a.beginner_guide)}</div>
          </div>
        ` : ''}

        <div class="story-footer">
          <div class="term-tags">${termChips}</div>
          <div class="card-actions">
            <span class="detail-hint-btn">🔍 Büyüt & Tam Detay</span>
            <a class="source-link-btn" href="${esc(a.translated_url || a.url)}" target="_blank" rel="noopener noreferrer" onclick="openExternalLink(event, '${esc(a.translated_url || a.url)}')">
              ${a.region === 'TR' ? 'Kaynağa Git ↗' : '🇹🇷 Kaynağı Türkçe Aç ↗'}
            </a>
          </div>
        </div>
      </article>
    `;
  }).join('');
}

function openReader(idx) {
  READER_IDX = idx;
  populateReader(idx);
  document.getElementById('readerOverlay').classList.add('open');
}
function closeReader() { document.getElementById('readerOverlay').classList.remove('open'); }
function stepReader(d) {
  if (!VISIBLE_ARTICLES.length) return;
  READER_IDX = (READER_IDX + d + VISIBLE_ARTICLES.length) % VISIBLE_ARTICLES.length;
  populateReader(READER_IDX);
}

function populateReader(idx) {
  const a = VISIBLE_ARTICLES[idx];
  if (!a) return;
  const cs = catStyle(a);
  document.getElementById('rBadges').innerHTML = `
    ${ageLabelHtml(a)}
    <span class="pill ${a.region === 'TR' ? 'pill-tr' : 'pill-glb'}">${a.region === 'TR' ? '🇹🇷 TÜRKİYE' : '🌍 DÜNYA'}</span>
    <span class="pill ${cs.pill}">${cs.label}</span>
    <span style="color:var(--muted);font-weight:700;">${esc(a.source_name)}</span>
  `;
  document.getElementById('rTitle').textContent = a.title;
  const origEl = document.getElementById('rOrigTitle');
  if (a.original_title && a.original_title !== a.title) {
    origEl.style.display = 'block';
    origEl.textContent = `Orijinal Başlık: ${a.original_title}`;
  } else {
    origEl.style.display = 'none';
  }

  const trLink = a.translated_url || a.url;
  const originBtn = document.getElementById('rOriginBtn');
  originBtn.href = trLink;
  originBtn.textContent = a.region === 'TR'
    ? `🌐 Haberi Kaynağında Aç (${a.source_name}) ↗`
    : `🇹🇷 Kaynağı Türkçe Web Sayfası Olarak Aç (${a.source_name}) ↗`;

  const rawBtn = document.getElementById('rRawEnBtn');
  if (a.region !== 'TR' && a.translated_url && a.translated_url !== a.url) {
    rawBtn.style.display = 'inline-flex';
    rawBtn.href = a.url;
  } else {
    rawBtn.style.display = 'none';
  }

  document.getElementById('rSaveBtn').textContent = a.is_saved ? '★ Kaydedildi' : '☆ Arşive Kaydet';
  document.getElementById('rTldr').textContent = a.tldr_summary || a.summary;
  document.getElementById('rBeginner').textContent = a.beginner_guide || a.why_it_matters || '';

  const paragraphs = String(a.detailed_content || a.summary).split(/\n{2,}/).map(p => p.trim()).filter(Boolean);
  document.getElementById('rBody').innerHTML = paragraphs.map(p => `<p>${esc(p)}</p>`).join('');

  const termMap = new Map((STATE.active_terms || []).map(t => [t.term_key, t]));
  const matchedObjs = (a.matched_terms || []).map(k => termMap.get(k)).filter(Boolean);
  const termsSec = document.getElementById('rTermsSection');
  if (matchedObjs.length) {
    termsSec.style.display = 'block';
    document.getElementById('rTermsCards').innerHTML = matchedObjs.map((t, i) => renderEducationalTermCardHtml(t, i + 1, false)).join('');
  } else {
    termsSec.style.display = 'none';
  }
}

async function toggleSaveCurrent() {
  const a = VISIBLE_ARTICLES[READER_IDX];
  if (!a) return;
  await fetch('/api/articles/save', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: a.id })
  });
  await loadState();
}

function setLabMode(m) {
  LAB_MODE = m;
  document.getElementById('mDeck').classList.toggle('active', m === 'deck');
  document.getElementById('mList').classList.toggle('active', m === 'list');
  renderLab();
}

function focusTermInLab(termKey) {
  const idx = (STATE.active_terms || []).findIndex(t => t.term_key === termKey);
  if (idx >= 0) {
    DECK_IDX = idx;
    setLabMode('deck');
    document.querySelector('.sidebar').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}

function renderLab() {
  const terms = STATE.active_terms || [];
  const box = document.getElementById('labContent');

  if (!terms.length) {
    box.innerHTML = `<div class="term-card" style="text-align:center;color:var(--emerald);font-weight:700;">Tebrikler! Tüm ders kartlarını tamamladın.</div>`;
  } else if (LAB_MODE === 'deck') {
    if (DECK_IDX >= terms.length) DECK_IDX = 0;
    if (DECK_IDX < 0) DECK_IDX = terms.length - 1;
    const t = terms[DECK_IDX];
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <span class="mono" style="color:var(--muted);font-weight:700;">KART ${DECK_IDX + 1} / ${terms.length}</span>
        <div style="display:flex;gap:6px;">
          <button class="btn" style="padding:5px 12px;" onclick="DECK_IDX--;renderLab()">◀ Önceki</button>
          <button class="btn" style="padding:5px 12px;" onclick="DECK_IDX++;renderLab()">Sonraki ▶</button>
        </div>
      </div>
      ${renderEducationalTermCardHtml(t, DECK_IDX + 1, false)}
    `;
  } else {
    box.innerHTML = terms.map(t => `
      <div class="term-card" style="padding:15px;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
          <div>
            <div style="font-size:calc(16.5px * var(--scale));font-weight:800;margin-bottom:3px;">${esc(t.title)}</div>
            <div style="font-size:calc(13px * var(--scale));color:var(--cyan);margin-bottom:6px;">${esc(t.difficulty)} · ${esc(t.category)}</div>
          </div>
          <button class="btn btn-primary" style="padding:6px 11px;flex-shrink:0;" onclick="markLearned('${esc(t.term_key)}', true)">✓ Öğrendim</button>
        </div>
        <p style="font-size:calc(14.5px * var(--scale));color:var(--text-body);">${esc(t.analogy || t.short_def)}</p>
      </div>
    `).join('');
  }

  const learned = STATE.learned_terms || [];
  document.getElementById('learnedCnt').textContent = learned.length;
  document.getElementById('learnedList').innerHTML = learned.length
    ? learned.map(t => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:7px 0;border-bottom:1px solid var(--border);font-size:calc(14px * var(--scale));">
          <span style="color:var(--muted);">✓ ${esc(t.title)}</span>
          <button class="btn" style="padding:4px 10px;font-size:12px;" onclick="markLearned('${esc(t.term_key)}', false)">Geri Al</button>
        </div>
      `).join('')
    : `<div style="color:var(--muted);font-size:14px;">Henüz tamamlanan konu yok.</div>`;
}

async function markLearned(termKey, flag) {
  const res = await fetch('/api/terms/learn', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ term_key: termKey, learned: flag })
  });
  const data = await res.json();
  if (data.ok) {
    showToast(flag ? `✓ "${data.term.title}" öğrenildi ve gizlendi! (+25 XP)` : `"${data.term.title}" geri alındı.`);
    await loadState();
  }
}

async function triggerRefresh(isAutomatic) {
  const btn = document.getElementById('refreshBtn');
  const banner = document.getElementById('autoUpdateBanner');
  btn.disabled = true;
  btn.textContent = 'Güncelleniyor...';
  if (isAutomatic) banner.classList.add('active');
  try {
    const res = await fetch('/api/refresh', { method: 'POST' });
    const data = await res.json();
    if (!data.already_running) {
      showToast(`Güncel haberler çekildi ve Türkçeye çevrildi (${data.article_count} aktif haber)!`);
    }
    await loadState();
  } catch (_) {
    if (!isAutomatic) showToast('Bağlantı hatası: İnternet erişimini kontrol edin.');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Şimdi Yenile';
    banner.classList.remove('active');
  }
}

function openSimpleModal(id) { document.getElementById(id).classList.add('open'); }
function closeSimpleModal(id) { document.getElementById(id).classList.remove('open'); }

async function addCustomTerm() {
  const title = document.getElementById('ntTitle').value.trim();
  const category = document.getElementById('ntCat').value.trim() || 'Temel Mühendislik';
  const analogy = document.getElementById('ntAnalogy').value.trim();
  const short_def = document.getElementById('ntDef').value.trim();
  if (!title || !short_def) { showToast('Konu adı ve açıklaması gerekli.'); return; }
  await fetch('/api/terms/add', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, category, analogy, short_def })
  });
  document.getElementById('ntTitle').value = '';
  document.getElementById('ntAnalogy').value = '';
  document.getElementById('ntDef').value = '';
  closeSimpleModal('termModal');
  showToast(`"${title}" öğrenme listene eklendi!`);
  await loadState();
}

loadState();
</script>
</body>
</html>
"""


def build_current_briefing(storage: Storage) -> Optional[DailyBriefing]:
    latest = storage.get_latest_run()
    if not latest:
        return None
    rdate = str(latest["run_date"])
    articles = storage.get_rolling_articles(reference_date=rdate, limit=80)
    active_terms = storage.get_active_sidebar_terms(rdate, limit=50)
    counts = storage.get_term_counts()
    return DailyBriefing(
        run_date=rdate,
        created_at=str(latest["created_at"]),
        mode=str(latest["mode"]),
        executive_summary=str(latest["executive_summary"]),
        articles=articles,
        active_terms=active_terms,
        learned_count=counts["learned"],
        total_terms_count=counts["total"],
    )


class RequestHandler(BaseHTTPRequestHandler):
    storage: Storage = Storage()

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            raw = APP_HTML.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/health":
            self._send_json({"ok": True, "version": __version__, "refreshing": _IS_REFRESHING})
            return

        if path == "/api/state":
            self.storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
            sync_learned_from_markdown_reports(self.storage)
            today_str = datetime.now().strftime("%Y-%m-%d")
            latest = self.storage.get_latest_run()
            # KADEMELİ AKIŞ: Sadece tek bir günü değil, 7 günlük yaşlanan tüm haberleri getir!
            articles = self.storage.get_rolling_articles(reference_date=today_str, limit=80)
            active_terms = self.storage.get_active_sidebar_terms(today_str, limit=50)
            all_terms = self.storage.get_all_terms(include_learned=True)
            learned_terms = [t.to_dict() for t in all_terms if t.is_learned]
            counts = self.storage.get_term_counts()
            self._send_json(
                {
                    "run": latest,
                    "articles": [a.to_dict() for a in articles],
                    "active_terms": [t.to_dict() for t in active_terms],
                    "learned_terms": learned_terms,
                    "counts": counts,
                    "categories": CATEGORY_LABELS,
                    "has_api_key": bool(get_gemini_api_key()),
                    "needs_refresh": self.storage.needs_auto_refresh(max_age_hours=3.0),
                    "is_refreshing": _IS_REFRESHING,
                }
            )
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        body = self._read_json()

        if path == "/api/open_url":
            url = str(body.get("url") or "").strip()
            if not url.startswith(("https://", "http://")):
                self._send_json({"ok": False, "error": "Geçersiz URL"}, status=HTTPStatus.BAD_REQUEST)
                return
            try:
                webbrowser.open(url, new=2)
                self._send_json({"ok": True})
            except Exception as exc:  # noqa: BLE001
                self._send_json({"ok": False, "error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        if path == "/api/terms/learn":
            term_key = str(body.get("term_key") or "").strip()
            learned = bool(body.get("learned", True))
            updated = self.storage.set_term_learned(term_key, learned=learned)
            if not updated:
                self._send_json({"ok": False, "error": "Terim bulunamadı"}, status=HTTPStatus.NOT_FOUND)
                return
            briefing = build_current_briefing(self.storage)
            if briefing:
                write_daily_markdown_report(briefing)
            self._send_json({"ok": True, "term": updated.to_dict()})
            return

        if path == "/api/terms/add":
            title = str(body.get("title") or "").strip()
            category = str(body.get("category") or "Temel Mühendislik").strip()
            analogy = str(body.get("analogy") or "").strip()
            short_def = str(body.get("short_def") or "").strip()
            if not title or not short_def:
                self._send_json({"ok": False}, status=HTTPStatus.BAD_REQUEST)
                return
            custom = TechnicalTerm(
                term_key=slugify_term(title),
                title=title,
                category=category,
                difficulty="1. Adım: Temel",
                analogy=analogy,
                short_def=short_def,
                deep_dive="Kendi eklediğin çalışma konusu — tam öğrendiğinde tik atarak arşivleyebilirsin.",
                step_order=25,
                keywords=[title.lower()],
                source_type="user_custom",
                last_seen_date=datetime.now().strftime("%Y-%m-%d"),
            )
            self.storage.upsert_dynamic_term(custom)
            self._send_json({"ok": True, "term": custom.to_dict()})
            return

        if path == "/api/articles/save":
            art_id = str(body.get("id") or "").strip()
            saved = self.storage.toggle_article_saved(art_id)
            self._send_json({"ok": saved is not None, "is_saved": saved})
            return

        if path == "/api/refresh":
            result = perform_safe_refresh(self.storage)
            self._send_json(result)
            return

        if path == "/api/apikey":
            api_key = str(body.get("api_key") or "").strip()
            os.environ["GEMINI_API_KEY"] = api_key
            ENV_PATH.write_text(f"GEMINI_API_KEY={api_key}\nGEMINI_MODEL=gemini-2.5-flash\n", encoding="utf-8")
            self._send_json({"ok": True})
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)


def start_server(
    storage: Storage,
    host: str = "127.0.0.1",
    port: int = APP_PORT,
    open_browser: bool = True,
) -> None:
    RequestHandler.storage = storage
    server = None
    bound_port = port
    for candidate in range(port, port + 15):
        try:
            server = ThreadingHTTPServer((host, candidate), RequestHandler)
            bound_port = candidate
            break
        except OSError:
            continue
    if server is None:
        raise RuntimeError("Uygun yerel port bulunamadi.")

    # Antigravity olmadan kendi kendini güncelleyen arka plan zamanlayıcı iş parçacığı
    sched = threading.Thread(target=_autonomous_scheduler_loop, args=(storage,), daemon=True)
    sched.start()

    url = f"http://{host}:{bound_port}"
    print(f"\nEmbedPulse Calisiyor: {url}", flush=True)
    print("Otomatik Guncelleme Zamanlayicisi Aktif (Antigravity gerektirmez).\n", flush=True)
    if open_browser:
        try:
            webbrowser.open(url, new=2)
        except Exception:  # noqa: BLE001
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
