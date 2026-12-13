"""universities.json içindeki TÜM üniversitelerden veri toplanıp toplanamadığını doğrular.

Yalnızca kodun çalışmasını değil, her üniversite için gerçekten kabul edilebilir veri
toplandığını kontrol eder. Bir üniversite ancak şu koşulların HEPSİ sağlanırsa BAŞARILI
sayılır:
  1. config/website_sources.json içinde kaynağı tanımlı,
  2. data/website/website_audit.json içinde durumu "success",
  3. data/website/website_academics.json içinde o üniversiteye ait kayıt sayısı >= expected_min,
  4. kayıtların hepsi şemaya uygun (zorunlu anahtarlar, boş olmayan isim, doğru ülke/kurum),
  5. aynı üniversitede tekrarlanan isim yok.
Aksi halde BAŞARISIZ raporlanır; başarısız bir üniversite asla başarılı gösterilmez.

Sonucu yalnızca ekrana yazar (dosya oluşturmaz); aynı tablo
data/normalized/quality_report.md içinde de yer alır.

Kullanım:
    python verify_website_coverage.py          # mevcut çıktıları doğrula
    python verify_website_coverage.py --run    # önce collect_website.py çalıştır, sonra doğrula
Çıkış kodu: tüm üniversiteler başarılıysa 0, değilse 1.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from common.paths import Paths  # noqa: E402
from common.textutil import norm_key  # noqa: E402

REQUIRED = ["name", "title", "country", "institution", "department", "fields", "source_url"]


def load(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def verify(root: Path) -> dict:
    universities = load(root / "universities.json", [])
    sources = {s["university"]: s for s in load(root / "config" / "website_sources.json", [])}
    paths = Paths(root)
    audit = {a["university"]: a for a in load(paths.website_audit, [])}
    records = load(paths.website_academics, [])
    by_uni: dict[str, list[dict]] = {}
    for r in records:
        by_uni.setdefault(r.get("institution"), []).append(r)

    rows = []
    for uni in universities:
        name = uni["name"]
        src = sources.get(name)
        a = audit.get(name)
        recs = by_uni.get(name, [])
        problems: list[str] = []
        warnings: list[str] = []
        if not src:
            problems.append("kaynak tanımı yok (config/website_sources.json)")
        if not a:
            problems.append("toplayıcı bu üniversite için çalışmamış (audit kaydı yok)")
        elif a.get("status") != "success":
            problems.append(f"toplayıcı durumu '{a.get('status')}' [{a.get('error_code')}]: {a.get('error')}")
        need = max(5, int((src or {}).get("expected_min") or 0))
        if len(recs) < need:
            problems.append(f"kayıt sayısı {len(recs)} < beklenen en az {need}")
        bad_schema = [r for r in recs if any(k not in r for k in REQUIRED) or not (r.get("name") or "").strip()]
        if bad_schema:
            problems.append(f"{len(bad_schema)} kayıt şemaya uymuyor")
        wrong_country = [r for r in recs if r.get("country") != uni["country"]]
        if wrong_country:
            problems.append(f"{len(wrong_country)} kaydın ülkesi hatalı")
        dupes = [n for n, c in Counter(norm_key(r.get("name")) for r in recs).items() if c > 1]
        if dupes:
            problems.append(f"{len(dupes)} tekrarlanan isim")
        if recs:
            with_title = sum(1 for r in recs if r.get("title"))
            with_fields = sum(1 for r in recs if r.get("fields"))
            if with_title / len(recs) < 0.5:
                warnings.append(f"unvan kapsamı düşük ({with_title}/{len(recs)})")
            if with_fields / len(recs) < 0.3:
                warnings.append(f"araştırma alanı kapsamı düşük ({with_fields}/{len(recs)})")
        else:
            with_title = with_fields = 0
        rows.append({
            "university": name,
            "country": uni["country"],
            "passed": not problems,
            "records": len(recs),
            "expected_min": need,
            "with_title": with_title,
            "with_fields": with_fields,
            "directory_url": (a or {}).get("directory_url_used") or ((src or {}).get("urls") or [None])[0],
            "error_code": None if not problems else ((a or {}).get("error_code") or "verification_failed"),
            "problems": problems,
            "warnings": warnings,
            "attempts": (a or {}).get("attempts", []),
        })
    passed = sum(1 for r in rows if r["passed"])
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "universities_total": len(rows),
        "passed": passed,
        "failed": len(rows) - passed,
        "all_passed": bool(rows) and passed == len(rows),
        "total_records_from_passed": sum(r["records"] for r in rows if r["passed"]),
        "error_codes": dict(Counter(r["error_code"] for r in rows if not r["passed"])),
        "universities": rows,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="Önce collect_website.py çalıştır")
    args = parser.parse_args(argv)
    if args.run:
        import collect_website
        collect_website.main([])
    rep = verify(ROOT)
    print(f"Başarılı: {rep['passed']}/{rep['universities_total']}  |  Başarısız: {rep['failed']}")
    for r in rep["universities"]:
        mark = "OK  " if r["passed"] else "FAIL"
        extra = "" if r["passed"] else f"  [{r['error_code']}] {r['problems'][0]}"
        print(f"  {mark} {r['university']}: {r['records']} kayıt{extra}")
    print("Ayrıntılı kalite raporu: python normalize_academics.py -> data/normalized/quality_report.md")
    return 0 if rep["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
