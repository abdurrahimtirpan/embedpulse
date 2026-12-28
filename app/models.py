"""Veri modelleri: Kademeli yaşlanan haberler, haber altı özeti ve temelden öğretici kavram yapısı."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FeedSource:
    name: str
    url: str
    region: str  # "TR" | "GLOBAL"
    default_category: str  # "embedded" | "software_dev" | "ai_data" | "cyber_sys" | "tr_tech"
    source_type: str = "rss"
    priority_boost: float = 0.0


@dataclass
class Article:
    id: str
    title: str
    url: str
    source_name: str
    region: str
    category: str
    published_at: str
    fetched_at: str
    summary: str
    detailed_content: str = ""
    tldr_summary: str = ""          # Haberin altında görünen net Türkçe özet kutusu
    beginner_guide: str = ""        # Temelden öğrenmek isteyen mühendis için sıfırdan konu anlatımı
    original_title: str = ""
    translated_url: str = ""
    first_seen_date: str = ""       # İlk çekildiği gün (YYYY-MM-DD) — kademeli yaşlanma için!
    days_old: int = 0               # Kaç günlük haber olduğu (0 = Bugün Yeni, 1 = Dün, ...)
    effective_score: float = 0.0    # Yaşlanma düşülmüş güncel sıralama puanı
    score: float = 0.0
    ai_analysis: str = ""
    why_it_matters: str = ""
    key_points: List[str] = field(default_factory=list)
    matched_terms: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    is_saved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TechnicalTerm:
    term_key: str
    title: str
    category: str
    difficulty: str                 # "1. Adım: Temel" | "2. Adım: Orta" | "3. Adım: İleri"
    analogy: str                    # Sıfırdan başlayanlar için günlük hayattan somut benzetme
    short_def: str                  # Sade, anlaşılır teknik tanım
    deep_dive: str                  # Mühendislikte nerede ve neden kullanılır?
    code_snippet: str = ""          # Satır satır Türkçe açıklamalı kod veya şema
    quiz_question: str = ""         # Öğrendiğini test eden tek soruluk mini pekiştirme
    quiz_answer: str = ""           # Mini sorunun açıklamalı cevabı
    step_order: int = 1             # Öğrenme yolundaki sırası (1..40)
    keywords: List[str] = field(default_factory=list)
    source_type: str = "builtin"
    is_learned: bool = False
    learned_at: Optional[str] = None
    last_seen_date: Optional[str] = None
    last_article_title: Optional[str] = None
    last_article_url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DailyBriefing:
    run_date: str
    created_at: str
    mode: str
    executive_summary: str
    articles: List[Article]
    active_terms: List[TechnicalTerm]
    learned_count: int
    total_terms_count: int

    @property
    def embedded_count(self) -> int:
        return sum(1 for a in self.articles if a.category == "embedded")

    @property
    def tr_count(self) -> int:
        return sum(1 for a in self.articles if a.region == "TR")
