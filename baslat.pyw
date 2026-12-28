"""Masaüstü kısayolu için Antigravity'den %100 bağımsız, penceresiz tek-tık başlatıcı (.pyw)."""

from __future__ import annotations

import socket
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import requests

from app import __version__
from app.config import APP_PORT
from app.glossary import BUILTIN_ENGINEERING_TERMS
from app.server import start_server
from app.storage import Storage


def is_current_server_running(port: int) -> bool:
    try:
        r = requests.get(f"http://127.0.0.1:{port}/api/health", timeout=1.2)
        return r.status_code == 200 and r.json().get("version") == __version__
    except Exception:  # noqa: BLE001
        return False


def pick_available_port(preferred: int = APP_PORT) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    for candidate in range(preferred + 1, preferred + 15):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    return preferred


def launch() -> None:
    """Kullanıcı masaüstündeki kısayola tıkladığı an Antigravity gerekmeden açılır.

    Mevcut haberleri anında ekrana getirir ve gün değiştiyse arayüz/arka plan
    otomatik olarak günün yeni haberlerini çekip Türkçeye çevirir.
    """
    if is_current_server_running(APP_PORT):
        webbrowser.open(f"http://127.0.0.1:{APP_PORT}", new=2)
        return

    port = pick_available_port(APP_PORT)
    storage = Storage()
    storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
    start_server(storage, host="127.0.0.1", port=port, open_browser=True)


if __name__ == "__main__":
    launch()
