"""EmbedPulse v3.1 Komut Satırı ve Bağımsız Otomatik Güncelleyici Giriş Noktası."""

from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.rule import Rule

from app.analyzer import run_hybrid_pipeline
from app.collectors import collect_all_news
from app.config import APP_PORT, CATEGORY_LABELS
from app.glossary import BUILTIN_ENGINEERING_TERMS
from app.reporter import sync_learned_from_markdown_reports, write_daily_markdown_report
from app.server import build_current_briefing, perform_safe_refresh, start_server
from app.storage import Storage


def get_console() -> Console:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    return Console()


def cmd_run(args: argparse.Namespace) -> int:
    storage = Storage()
    storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
    sync_learned_from_markdown_reports(storage)

    if args.silent:
        if storage.needs_auto_refresh(max_age_hours=3.0):
            perform_safe_refresh(storage)
        return 0

    console = get_console()
    with console.status("[bold cyan]Türkiye ve Dünya yazılım + gömülü sistem kaynakları taranıyor...[/bold cyan]"):
        raw_articles, _, _ = collect_all_news(offline_demo=args.offline)
        briefing, _ = run_hybrid_pipeline(raw_articles, storage)
        report_path = write_daily_markdown_report(briefing)

    console.print()
    console.print(Rule(f"[bold cyan]EMBEDPULSE v3.1 — {briefing.run_date}[/bold cyan]", style="cyan"))
    console.print(f"[bold]{briefing.executive_summary}[/bold]\n")
    for idx, art in enumerate(briefing.articles[:10], start=1):
        cat_name = CATEGORY_LABELS.get(art.category, art.category)
        age = "BUGÜN YENİ" if art.days_old == 0 else f"{art.days_old} gün önce"
        console.print(f"  [bold white]{idx:02d}. [{age}] {art.title}[/bold white]")
        console.print(f"      [green]{art.effective_score:.0f} Puan[/green] · [cyan]{cat_name}[/cyan] · [dim]{art.source_name}[/dim]")
        console.print(f"      [yellow]Özet:[/yellow] {art.tldr_summary}\n")

    console.print(f"[dim]Markdown Raporu:[/dim] {report_path}\n")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    storage = Storage()
    storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
    sync_learned_from_markdown_reports(storage)
    start_server(storage, host=args.host, port=args.port, open_browser=not args.no_browser)
    return 0


def cmd_learn(args: argparse.Namespace, flag: bool = True) -> int:
    console = get_console()
    storage = Storage()
    storage.seed_terms(BUILTIN_ENGINEERING_TERMS)
    for key in args.term_keys:
        res = storage.set_term_learned(key, learned=flag)
        if res:
            state_txt = "öğrenildi (gizlendi)" if flag else "tekrar aktif edildi"
            console.print(f"[green]✓ {res.title} ({res.term_key}) -> {state_txt}[/green]")
        else:
            console.print(f"[red]✗ '{key}' bulunamadı.[/red]")
    cur = build_current_briefing(storage)
    if cur:
        write_daily_markdown_report(cur)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="embedpulse", description="EmbedPulse v3.1")
    sub = parser.add_subparsers(dest="command")

    p_run = sub.add_parser("run", help="Günlük haberleri çek ve kademeli arşive ekle")
    p_run.add_argument("--offline", action="store_true")
    p_run.add_argument("--silent", action="store_true", help="Windows Görev Zamanlayıcı için sessiz arka plan güncellemesi")

    p_serve = sub.add_parser("serve", help="Otomatik güncellenen Web uygulamasını başlat")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=APP_PORT)
    p_serve.add_argument("--offline", action="store_true")
    p_serve.add_argument("--no-browser", action="store_true")

    p_learn = sub.add_parser("learn", help="Terimi öğrenildi olarak işaretle")
    p_learn.add_argument("term_keys", nargs="+")

    p_unlearn = sub.add_parser("unlearn", help="Öğrenilen terimi geri al")
    p_unlearn.add_argument("term_keys", nargs="+")

    args = parser.parse_args(argv)
    if args.command in (None, "serve"):
        if args.command is None:
            args = parser.parse_args(["serve"])
        return cmd_serve(args)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "learn":
        return cmd_learn(args, True)
    if args.command == "unlearn":
        return cmd_learn(args, False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
