"""EmbedPulse Yerel Sunucusu — `site/` Gazete Arayüzünü ve Yerel SQLite / Otomatik Güncelleme API'sini Sunar."""

from __future__ import annotations

import json
import mimetypes
import os
import threading
import time
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from app import __version__
from app.analyzer import run_hybrid_pipeline
from app.collectors import collect_all_news
from app.config import APP_PORT, BASE_DIR, CATEGORY_LABELS, ENV_PATH, get_gemini_api_key
from app.glossary import BUILTIN_ENGINEERING_TERMS, slugify_term
from app.models import DailyBriefing, TechnicalTerm
from app.reporter import sync_learned_from_markdown_reports, write_daily_markdown_report
from app.storage import Storage

SITE_ROOT = (BASE_DIR / "site").resolve()
_REFRESH_LOCK = threading.Lock()
_IS_REFRESHING = False


def perform_safe_refresh(storage: Storage) -> Dict[str, Any]:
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
    while True:
        try:
            if storage.needs_auto_refresh(max_age_hours=4.0):
                perform_safe_refresh(storage)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1800)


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

    def _serve_static_file(self, rel_path: str) -> bool:
        target = (SITE_ROOT / rel_path.lstrip("/")).resolve()
        if not str(target).startswith(str(SITE_ROOT)) or not target.is_file():
            return False
        ctype, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".svg":
            ctype = "image/svg+xml"
        elif target.suffix == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif target.suffix == ".css":
            ctype = "text/css; charset=utf-8"
        elif target.suffix in (".html", ".htm"):
            ctype = "text/html; charset=utf-8"
        elif target.suffix == ".json":
            ctype = "application/json; charset=utf-8"
        raw = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
        return True

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            if self._serve_static_file("index.html"):
                return

        if path == "/api/health":
            self._send_json({"ok": True, "version": __version__, "refreshing": _IS_REFRESHING})
            return

        if path == "/api/state":
            self.storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
            sync_learned_from_markdown_reports(self.storage)
            today_str = datetime.now().strftime("%Y-%m-%d")
            latest = self.storage.get_latest_run()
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

        if self._serve_static_file(path):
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

    sched = threading.Thread(target=_autonomous_scheduler_loop, args=(storage,), daemon=True)
    sched.start()

    url = f"http://{host}:{bound_port}"
    print(f"\nEmbedPulse Gazetesi Calisiyor: {url}", flush=True)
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
