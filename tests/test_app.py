"""EmbedPulse v3.1 birim ve entegrasyon testleri (Kademeli yaşlanma, özet, sıfırdan müfredat, oto-yenileme)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.analyzer import run_hybrid_pipeline
from app.collectors import get_verified_fallback_articles
from app.glossary import BUILTIN_ENGINEERING_TERMS
from app.models import Article
from app.reporter import sync_learned_from_markdown_reports, write_daily_markdown_report
from app.storage import Storage
from app.translator import build_turkish_web_url, is_already_turkish
from build_site import MAX_PUBLIC_ABSTRACT_CHARS, build_public_feed


class CleanAppV31Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.storage = Storage(db_path=base / "test.db")
        self.reports_dir = base / "reports"
        self.storage.seed_terms(BUILTIN_ENGINEERING_TERMS)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_gradual_decay_keeps_previous_days_and_ranks_new_on_top(self) -> None:
        """Yeni günün haberleri gelince dünkü haberler sıfırlanmamalı; puanı azalarak kademeli aşağı kaymalı."""
        yesterday_item = Article(
            id="old-1",
            title="Dünkü STM32 RTOS Gelişmesi",
            url="https://docs.zephyrproject.org/old",
            source_name="Zephyr",
            region="GLOBAL",
            category="embedded",
            published_at="2026-12-27",
            fetched_at="2026-12-27",
            summary="STM32 ve RTOS üzerine dünkü haber.",
            score=25.0,
        )
        run_hybrid_pipeline([yesterday_item], self.storage, run_date="2026-12-27", force_rule_only=True, translate_non_tr=False)

        today_item = Article(
            id="new-1",
            title="Bugünkü Yeni STM32 RTOS Gelişmesi",
            url="https://docs.zephyrproject.org/new",
            source_name="Zephyr",
            region="GLOBAL",
            category="embedded",
            published_at="2026-12-28",
            fetched_at="2026-12-28",
            summary="STM32 ve RTOS üzerine bugünkü yeni haber.",
            score=25.0,
        )
        briefing, _ = run_hybrid_pipeline([today_item], self.storage, run_date="2026-12-28", force_rule_only=True, translate_non_tr=False)

        ids = [a.id for a in briefing.articles]
        # Hem bugünkü hem dünkü haber hala listede!
        self.assertIn("new-1", ids)
        self.assertIn("old-1", ids)
        # Aynı ham puana sahip iki haberden bugünkü olan (days_old=0) dünkünün (days_old=1) üstünde!
        self.assertEqual(ids[0], "new-1")
        old_loaded = next(a for a in briefing.articles if a.id == "old-1")
        new_loaded = next(a for a in briefing.articles if a.id == "new-1")
        self.assertEqual(old_loaded.days_old, 1)
        self.assertEqual(new_loaded.days_old, 0)
        self.assertGreater(new_loaded.effective_score, old_loaded.effective_score)

    def test_every_article_has_bottom_summary_and_beginner_guide(self) -> None:
        items = get_verified_fallback_articles()
        briefing, _ = run_hybrid_pipeline(items, self.storage, run_date="2026-12-28", force_rule_only=True, translate_non_tr=False)
        for art in briefing.articles:
            self.assertTrue(len(art.tldr_summary) > 20)
            self.assertTrue(len(art.beginner_guide) > 30)

    def test_curriculum_terms_have_analogy_and_quiz_and_hide_when_learned(self) -> None:
        terms = self.storage.get_all_terms(include_learned=False)
        self.assertGreaterEqual(len(terms), 20)
        for t in terms:
            self.assertTrue(len(t.analogy) > 20)
            self.assertTrue(len(t.quiz_question) > 10)
            self.assertTrue(len(t.quiz_answer) > 10)

        self.storage.set_term_learned("dma", True)
        active_keys = {t.term_key for t in self.storage.get_active_sidebar_terms("2026-12-28")}
        self.assertNotIn("dma", active_keys)

    def test_auto_refresh_detection(self) -> None:
        self.assertTrue(self.storage.needs_auto_refresh())
        items = get_verified_fallback_articles()
        today_str = __import__("datetime").datetime.now().strftime("%Y-%m-%d")
        run_hybrid_pipeline(items, self.storage, run_date=today_str, force_rule_only=True, translate_non_tr=False)
        self.assertFalse(self.storage.needs_auto_refresh(max_age_hours=3.0))
        self.assertTrue(is_already_turkish("Türkiye yazılım ve gömülü sistemler gündemi", "TR"))
        self.assertIn("translate.google.com", build_turkish_web_url("https://kernel.org", "GLOBAL"))

    def test_public_site_feed_is_copyright_safe_and_omits_full_text(self) -> None:
        """Herkese açık site JSON çıktısı tam makale metnini (detailed_content) ASLA içermemeli."""
        feed_file = Path(self.tmp.name) / "site" / "data" / "feed.json"
        payload = build_public_feed(offline=True, feed_path=feed_file)
        self.assertTrue(feed_file.exists())
        self.assertGreater(len(payload["articles"]), 0)
        self.assertGreaterEqual(len(payload["curriculum_terms"]), 20)
        for item in payload["articles"]:
            self.assertNotIn("detailed_content", item)
            self.assertLessEqual(len(item["tldr_summary"]), MAX_PUBLIC_ABSTRACT_CHARS)
            self.assertTrue(item["source_name"])
            self.assertTrue(item["source_domain"])
            self.assertTrue(item["beginner_guide"])


if __name__ == "__main__":
    unittest.main()
