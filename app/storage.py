"""Kalıcı SQLite hafıza katmanı: 7 günlük kademeli haber yaşlandırma + temelden öğrenme ilerlemesi."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import DB_PATH
from app.models import Article, TechnicalTerm

RETENTION_DAYS = 7
DAILY_DECAY_POINTS = 7.5  # Her geçen gün haberin sıralama puanı kademeli olarak 7.5 puan azalır


def _compute_days_old(first_seen_str: str, today_date: Optional[date] = None) -> int:
    ref = today_date or datetime.now().date()
    try:
        seen = datetime.strptime(first_seen_str[:10], "%Y-%m-%d").date()
        return max(0, (ref - seen).days)
    except Exception:  # noqa: BLE001
        return 0


class Storage:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS articles (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    original_title TEXT DEFAULT '',
                    url TEXT NOT NULL,
                    translated_url TEXT DEFAULT '',
                    source_name TEXT NOT NULL,
                    region TEXT NOT NULL,
                    category TEXT NOT NULL,
                    published_at TEXT NOT NULL,
                    fetched_at TEXT NOT NULL,
                    first_seen_date TEXT NOT NULL DEFAULT '',
                    run_date TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    detailed_content TEXT DEFAULT '',
                    tldr_summary TEXT DEFAULT '',
                    beginner_guide TEXT DEFAULT '',
                    score REAL DEFAULT 0,
                    ai_analysis TEXT DEFAULT '',
                    why_it_matters TEXT DEFAULT '',
                    key_points_json TEXT DEFAULT '[]',
                    matched_terms_json TEXT DEFAULT '[]',
                    tags_json TEXT DEFAULT '[]',
                    is_saved INTEGER DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_articles_score ON articles(score DESC);

                CREATE TABLE IF NOT EXISTS terms (
                    term_key TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    analogy TEXT DEFAULT '',
                    short_def TEXT NOT NULL,
                    deep_dive TEXT NOT NULL,
                    code_snippet TEXT DEFAULT '',
                    quiz_question TEXT DEFAULT '',
                    quiz_answer TEXT DEFAULT '',
                    step_order INTEGER DEFAULT 50,
                    keywords_json TEXT DEFAULT '[]',
                    source_type TEXT DEFAULT 'builtin',
                    is_learned INTEGER DEFAULT 0,
                    learned_at TEXT,
                    last_seen_date TEXT,
                    last_article_title TEXT,
                    last_article_url TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_terms_learned ON terms(is_learned);

                CREATE TABLE IF NOT EXISTS daily_runs (
                    run_date TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    executive_summary TEXT NOT NULL,
                    article_count INTEGER DEFAULT 0,
                    tr_count INTEGER DEFAULT 0,
                    embedded_count INTEGER DEFAULT 0
                );
                """
            )
            # Güvenli şema yükseltmesi (mevcut öğrenilen terimleri ve kayıtlı haberleri korur)
            art_cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(articles)").fetchall()}
            for col_name, col_def in [
                ("original_title", "TEXT DEFAULT ''"),
                ("translated_url", "TEXT DEFAULT ''"),
                ("first_seen_date", "TEXT DEFAULT ''"),
                ("tldr_summary", "TEXT DEFAULT ''"),
                ("beginner_guide", "TEXT DEFAULT ''"),
            ]:
                if col_name not in art_cols:
                    conn.execute(f"ALTER TABLE articles ADD COLUMN {col_name} {col_def};")

            conn.execute(
                "UPDATE articles SET first_seen_date = run_date WHERE first_seen_date = '' OR first_seen_date IS NULL;"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_articles_first_seen ON articles(first_seen_date);")

            term_cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(terms)").fetchall()}
            for col_name, col_def in [
                ("analogy", "TEXT DEFAULT ''"),
                ("quiz_question", "TEXT DEFAULT ''"),
                ("quiz_answer", "TEXT DEFAULT ''"),
                ("step_order", "INTEGER DEFAULT 50"),
            ]:
                if col_name not in term_cols:
                    conn.execute(f"ALTER TABLE terms ADD COLUMN {col_name} {col_def};")

    def seed_terms(self, builtin_terms: List[TechnicalTerm]) -> None:
        active_builtin_keys = [t.term_key for t in builtin_terms]
        with self._connect() as conn:
            if active_builtin_keys:
                placeholders = ",".join("?" for _ in active_builtin_keys)
                conn.execute(
                    f"DELETE FROM terms WHERE source_type = 'builtin' AND term_key NOT IN ({placeholders})",
                    active_builtin_keys,
                )
            for term in builtin_terms:
                conn.execute(
                    """
                    INSERT INTO terms (
                        term_key, title, category, difficulty, analogy, short_def,
                        deep_dive, code_snippet, quiz_question, quiz_answer,
                        step_order, keywords_json, source_type
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(term_key) DO UPDATE SET
                        title = excluded.title,
                        category = excluded.category,
                        difficulty = excluded.difficulty,
                        analogy = excluded.analogy,
                        short_def = excluded.short_def,
                        deep_dive = excluded.deep_dive,
                        code_snippet = excluded.code_snippet,
                        quiz_question = excluded.quiz_question,
                        quiz_answer = excluded.quiz_answer,
                        step_order = excluded.step_order,
                        keywords_json = excluded.keywords_json
                    """,
                    (
                        term.term_key,
                        term.title,
                        term.category,
                        term.difficulty,
                        term.analogy,
                        term.short_def,
                        term.deep_dive,
                        term.code_snippet,
                        term.quiz_question,
                        term.quiz_answer,
                        term.step_order,
                        json.dumps(term.keywords, ensure_ascii=False),
                        term.source_type,
                    ),
                )

    def upsert_dynamic_term(self, term: TechnicalTerm) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT is_learned FROM terms WHERE term_key = ?", (term.term_key,)
            ).fetchone()
            if row is not None and int(row["is_learned"]) == 1:
                return False

            conn.execute(
                """
                INSERT INTO terms (
                    term_key, title, category, difficulty, analogy, short_def, deep_dive,
                    code_snippet, quiz_question, quiz_answer, step_order,
                    keywords_json, source_type, last_seen_date, last_article_title, last_article_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(term_key) DO UPDATE SET
                    last_seen_date = COALESCE(excluded.last_seen_date, terms.last_seen_date),
                    last_article_title = COALESCE(excluded.last_article_title, terms.last_article_title),
                    last_article_url = COALESCE(excluded.last_article_url, terms.last_article_url)
                """,
                (
                    term.term_key,
                    term.title,
                    term.category,
                    term.difficulty,
                    term.analogy,
                    term.short_def,
                    term.deep_dive,
                    term.code_snippet,
                    term.quiz_question,
                    term.quiz_answer,
                    term.step_order,
                    json.dumps(term.keywords, ensure_ascii=False),
                    term.source_type,
                    term.last_seen_date,
                    term.last_article_title,
                    term.last_article_url,
                ),
            )
            return True

    def mark_term_seen(
        self,
        term_key: str,
        seen_date: str,
        article_title: Optional[str] = None,
        article_url: Optional[str] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE terms
                SET last_seen_date = ?,
                    last_article_title = ?,
                    last_article_url = ?
                WHERE term_key = ? AND is_learned = 0
                """,
                (seen_date, article_title, article_url, term_key),
            )

    def set_term_learned(self, term_identifier: str, learned: bool = True) -> Optional[TechnicalTerm]:
        ident = term_identifier.strip().lower()
        learned_at = datetime.now().isoformat(timespec="seconds") if learned else None
        flag = 1 if learned else 0

        with self._connect() as conn:
            row = conn.execute(
                "SELECT term_key FROM terms WHERE LOWER(term_key) = ? OR LOWER(title) = ? LIMIT 1",
                (ident, ident),
            ).fetchone()
            if row is None:
                row = conn.execute(
                    "SELECT term_key FROM terms WHERE LOWER(title) LIKE ? LIMIT 1",
                    (f"{ident}%",),
                ).fetchone()
            if row is None:
                return None

            key = row["term_key"]
            conn.execute(
                "UPDATE terms SET is_learned = ?, learned_at = ? WHERE term_key = ?",
                (flag, learned_at, key),
            )
            updated = conn.execute("SELECT * FROM terms WHERE term_key = ?", (key,)).fetchone()
            return self._row_to_term(updated) if updated else None

    def get_learned_keys(self) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT term_key FROM terms WHERE is_learned = 1").fetchall()
            return {str(r["term_key"]) for r in rows}

    def get_all_terms(self, include_learned: bool = False) -> List[TechnicalTerm]:
        query = "SELECT * FROM terms"
        if not include_learned:
            query += " WHERE is_learned = 0"
        query += " ORDER BY step_order ASC, title ASC"
        with self._connect() as conn:
            rows = conn.execute(query).fetchall()
            return [self._row_to_term(r) for r in rows]

    def get_active_sidebar_terms(self, run_date: str, limit: int = 50) -> List[TechnicalTerm]:
        """Temelden öğrenen mühendis için: önce temel/bugün haberde geçen kavramlar!"""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM terms
                WHERE is_learned = 0
                ORDER BY
                    CASE WHEN last_seen_date = ? THEN 0 ELSE 1 END ASC,
                    step_order ASC,
                    title ASC
                LIMIT ?
                """,
                (run_date, limit),
            ).fetchall()
            return [self._row_to_term(r) for r in rows]

    def get_term_counts(self) -> Dict[str, int]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) AS c FROM terms").fetchone()["c"]
            learned = conn.execute("SELECT COUNT(*) AS c FROM terms WHERE is_learned = 1").fetchone()["c"]
            return {"total": int(total), "learned": int(learned), "unlearned": int(total - learned)}

    def save_articles(self, articles: List[Article], run_date: str) -> None:
        """Yeni haberleri eklerken eski haberlerin `first_seen_date` tarihini KORUR!

        Böylece dünkü haberler bir anda silinmez; yaşlarına göre kademeli olarak aşağı kayar
        ve yalnızca 7 günü dolduran (kaydedilmemiş) çok eski haberler temizlenir.
        """
        cutoff = (datetime.strptime(run_date, "%Y-%m-%d").date() - timedelta(days=RETENTION_DAYS)).strftime("%Y-%m-%d")
        with self._connect() as conn:
            for art in articles:
                first_seen = art.first_seen_date or run_date
                conn.execute(
                    """
                    INSERT INTO articles (
                        id, title, original_title, url, translated_url, source_name,
                        region, category, published_at, fetched_at, first_seen_date,
                        run_date, summary, detailed_content, tldr_summary, beginner_guide,
                        score, ai_analysis, why_it_matters, key_points_json,
                        matched_terms_json, tags_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        title = excluded.title,
                        original_title = CASE
                            WHEN excluded.original_title != '' THEN excluded.original_title
                            ELSE articles.original_title
                        END,
                        translated_url = excluded.translated_url,
                        summary = excluded.summary,
                        detailed_content = excluded.detailed_content,
                        tldr_summary = excluded.tldr_summary,
                        beginner_guide = excluded.beginner_guide,
                        score = excluded.score,
                        why_it_matters = excluded.why_it_matters,
                        key_points_json = excluded.key_points_json,
                        matched_terms_json = excluded.matched_terms_json,
                        tags_json = excluded.tags_json
                    """,
                    (
                        art.id,
                        art.title,
                        art.original_title,
                        art.url,
                        art.translated_url or art.url,
                        art.source_name,
                        art.region,
                        art.category,
                        art.published_at,
                        art.fetched_at,
                        first_seen,
                        run_date,
                        art.summary,
                        art.detailed_content or art.summary,
                        art.tldr_summary,
                        art.beginner_guide,
                        art.score,
                        art.ai_analysis,
                        art.why_it_matters,
                        json.dumps(art.key_points, ensure_ascii=False),
                        json.dumps(art.matched_terms, ensure_ascii=False),
                        json.dumps(art.tags, ensure_ascii=False),
                    ),
                )
            # 7 günden eski ve yıldızlanmamış (kaydedilmemiş) haberleri kademeli olarak düşür
            conn.execute(
                "DELETE FROM articles WHERE is_saved = 0 AND first_seen_date != '' AND first_seen_date < ?",
                (cutoff,),
            )

    def get_existing_article_map(self) -> Dict[str, Article]:
        """Daha önce Türkçeye çevrilmiş haberleri tekrar çevirmemek ve ilk tarihini korumak için döner."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM articles").fetchall()
            return {str(r["id"]): self._row_to_article(r) for r in rows}

    def get_rolling_articles(self, reference_date: Optional[str] = None, limit: int = 80) -> List[Article]:
        """Son 7 günün haberlerini KADEMELİ YAŞLANMA puanıyla sıralı döner.

        Bugünün yeni haberleri tam puanla en üstte yer alırken, dünkü ve önceki günlerin
        önemli haberleri hemen kaybolmaz; her gün 7.5 puan yaşlanarak kademeli aşağı iner.
        """
        ref_dt = (
            datetime.strptime(reference_date, "%Y-%m-%d").date()
            if reference_date
            else datetime.now().date()
        )
        learned_keys = self.get_learned_keys()

        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM articles ORDER BY score DESC LIMIT 200").fetchall()

        articles: List[Article] = []
        for r in rows:
            art = self._row_to_article(r, ref_dt)
            art.matched_terms = [t for t in art.matched_terms if t not in learned_keys]
            articles.append(art)

        # Kademeli sıralama: effective_score (puan - yaş * 7.5) yüksekten düşüğe
        articles.sort(key=lambda a: (a.effective_score, a.first_seen_date), reverse=True)
        return articles[:limit]

    # Geriye dönük uyumluluk için
    def get_articles(self, run_date: Optional[str] = None, limit: int = 80) -> List[Article]:
        return self.get_rolling_articles(reference_date=run_date, limit=limit)

    def toggle_article_saved(self, article_id: str) -> Optional[bool]:
        with self._connect() as conn:
            row = conn.execute("SELECT is_saved FROM articles WHERE id = ?", (article_id,)).fetchone()
            if row is None:
                return None
            new_val = 0 if int(row["is_saved"]) == 1 else 1
            conn.execute("UPDATE articles SET is_saved = ? WHERE id = ?", (new_val, article_id))
            return bool(new_val)

    def save_daily_run(
        self,
        run_date: str,
        mode: str,
        executive_summary: str,
        article_count: int,
        tr_count: int,
        embedded_count: int,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO daily_runs (
                    run_date, created_at, mode, executive_summary,
                    article_count, tr_count, embedded_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_date) DO UPDATE SET
                    created_at = excluded.created_at,
                    mode = excluded.mode,
                    executive_summary = excluded.executive_summary,
                    article_count = excluded.article_count,
                    tr_count = excluded.tr_count,
                    embedded_count = excluded.embedded_count
                """,
                (
                    run_date,
                    datetime.now().isoformat(timespec="seconds"),
                    mode,
                    executive_summary,
                    article_count,
                    tr_count,
                    embedded_count,
                ),
            )

    def get_latest_run(self) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM daily_runs ORDER BY run_date DESC LIMIT 1").fetchone()
            return dict(row) if row else None

    def needs_auto_refresh(self, max_age_hours: float = 3.0) -> bool:
        """Gün değiştiyse veya son güncellemenin üzerinden 3 saatten fazla geçtiyse True döner."""
        latest = self.get_latest_run()
        if not latest:
            return True
        today_str = datetime.now().strftime("%Y-%m-%d")
        if str(latest.get("run_date")) != today_str:
            return True
        try:
            last_dt = datetime.fromisoformat(str(latest["created_at"]))
            age_hours = (datetime.now() - last_dt).total_seconds() / 3600.0
            return age_hours >= max_age_hours
        except Exception:  # noqa: BLE001
            return False

    @staticmethod
    def _row_to_term(row: sqlite3.Row) -> TechnicalTerm:
        keys = row.keys()
        return TechnicalTerm(
            term_key=str(row["term_key"]),
            title=str(row["title"]),
            category=str(row["category"]),
            difficulty=str(row["difficulty"]),
            analogy=str(row["analogy"] or "") if "analogy" in keys else "",
            short_def=str(row["short_def"]),
            deep_dive=str(row["deep_dive"]),
            code_snippet=str(row["code_snippet"] or ""),
            quiz_question=str(row["quiz_question"] or "") if "quiz_question" in keys else "",
            quiz_answer=str(row["quiz_answer"] or "") if "quiz_answer" in keys else "",
            step_order=int(row["step_order"] or 50) if "step_order" in keys else 50,
            keywords=json.loads(row["keywords_json"] or "[]"),
            source_type=str(row["source_type"]),
            is_learned=bool(row["is_learned"]),
            learned_at=row["learned_at"],
            last_seen_date=row["last_seen_date"],
            last_article_title=row["last_article_title"],
            last_article_url=row["last_article_url"],
        )

    @staticmethod
    def _row_to_article(row: sqlite3.Row, ref_date: Optional[date] = None) -> Article:
        keys = row.keys()
        first_seen = (
            str(row["first_seen_date"] or row["run_date"])
            if "first_seen_date" in keys
            else str(row["run_date"])
        )
        days_old = _compute_days_old(first_seen, ref_date)
        base_score = float(row["score"])
        eff_score = round(max(5.0, base_score - (days_old * DAILY_DECAY_POINTS)), 1)

        return Article(
            id=str(row["id"]),
            title=str(row["title"]),
            original_title=str(row["original_title"] or "") if "original_title" in keys else "",
            url=str(row["url"]),
            translated_url=str(row["translated_url"] or row["url"]) if "translated_url" in keys else str(row["url"]),
            source_name=str(row["source_name"]),
            region=str(row["region"]),
            category=str(row["category"]),
            published_at=str(row["published_at"]),
            fetched_at=str(row["fetched_at"]),
            summary=str(row["summary"]),
            detailed_content=str(row["detailed_content"] or row["summary"]),
            tldr_summary=str(row["tldr_summary"] or "") if "tldr_summary" in keys else "",
            beginner_guide=str(row["beginner_guide"] or "") if "beginner_guide" in keys else "",
            first_seen_date=first_seen,
            days_old=days_old,
            effective_score=eff_score,
            score=base_score,
            ai_analysis=str(row["ai_analysis"] or ""),
            why_it_matters=str(row["why_it_matters"] or ""),
            key_points=json.loads(row["key_points_json"] or "[]"),
            matched_terms=json.loads(row["matched_terms_json"] or "[]"),
            tags=json.loads(row["tags_json"] or "[]"),
            is_saved=bool(row["is_saved"]),
        )
