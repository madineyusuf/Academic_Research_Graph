"""Website ve OpenAlex verisini eşleştirip normalize eder.

Kullanım:
    python normalize_academics.py

Girdiler:
    data/website/website_academics.json    (collect_website.py)
    data/openalex/academics.json           (openalex_collector/data içinden kopyalanır)
Çıktılar (data/normalized/):
    normalized_academics.json / .csv
    normalization_report.json   (eşleşme kanıtları, belirsiz/elenen eşleşmeler, alan birleştirmeleri)
    quality_report.md           (toplama + normalizasyon kalite raporu, okunabilir)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from common.paths import Paths  # noqa: E402
from normalization.normalize import run  # noqa: E402


def main() -> int:
    paths = Paths(ROOT)
    missing = [str(p.relative_to(ROOT)) for p in (paths.website_academics, paths.openalex_academics)
               if not p.exists()]
    if missing:
        print(f"Uyarı: eksik girdi dosyası: {', '.join(missing)} (boş liste olarak işlenecek).")
        print("Eski düzendeki dosyalar için önce: python organize_data.py")
    report = run(ROOT)
    out = report["outputs"]
    print("Normalizasyon tamamlandı.")
    print(f"  Toplam kayıt      : {out['normalized_records']}")
    print(f"  Eşleşen           : {out['matched']}")
    print(f"  Yalnız website    : {out['website_only']}")
    print(f"  Yalnız OpenAlex   : {out['openalex_only']}")
    print(f"  Belirsiz (birleştirilmedi): {out['ambiguous_not_merged']}")
    print(f"  Zayıf isim eşleşmesi (reddedildi): {out['rejected_weak_name_matches']}")
    print(f"  Kayıp yok kontrolü: {report['integrity']['no_record_lost']}")
    print("Çıktılar: data/normalized/ (normalized_academics.json, normalized_academics.csv, normalization_report.json)")
    print("Kalite raporu: data/normalized/quality_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
