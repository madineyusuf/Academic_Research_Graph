"""Çıktı dosyalarının tek yerden tanımı.

data/
  website/     web sitesi toplama çıktıları (collect_website.py)
  openalex/    OpenAlex çıktıları (openalex_collector/data içinden buraya kopyalanır)
  normalized/  normalizasyon çıktıları ve kalite raporu (normalize_academics.py)
"""
from __future__ import annotations

from pathlib import Path


class Paths:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.data = self.root / "data"
        self.website_dir = self.data / "website"
        self.openalex_dir = self.data / "openalex"
        self.normalized_dir = self.data / "normalized"

        # web sitesi
        self.website_academics = self.website_dir / "website_academics.json"
        self.website_csv = self.website_dir / "website_academics.csv"
        self.website_audit = self.website_dir / "website_audit.json"
        self.website_partial = self.website_dir / "website_partial_records.json"
        self.website_checkpoint = self.website_dir / "website_checkpoint.json"

        # OpenAlex (dosya adları openalex_collector/data ile aynı; doğrudan kopyalanır)
        self.openalex_academics = self.openalex_dir / "academics.json"
        self.openalex_csv = self.openalex_dir / "academics.csv"
        self.openalex_audit = self.openalex_dir / "collection_audit.json"
        self.openalex_author_ids = self.openalex_dir / "openalex_author_ids.json"

        # normalizasyon
        self.normalized_json = self.normalized_dir / "normalized_academics.json"
        self.normalized_csv = self.normalized_dir / "normalized_academics.csv"
        self.normalization_report = self.normalized_dir / "normalization_report.json"
        self.quality_report = self.normalized_dir / "quality_report.md"

    def ensure(self) -> "Paths":
        for d in (self.website_dir, self.openalex_dir, self.normalized_dir):
            d.mkdir(parents=True, exist_ok=True)
        return self
