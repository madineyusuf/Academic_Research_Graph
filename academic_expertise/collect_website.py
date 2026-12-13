"""universities.json içindeki üniversitelerin resmî web sitelerinden akademisyen verisi toplar.

Kullanım:
    python collect_website.py                      # tümü (başarılı olanlar atlanır, başarısızlar yeniden denenir)
    python collect_website.py --only "Bilkent University" --only "University of Oxford"
    python collect_website.py --fresh              # checkpoint'i silip baştan başla
    python collect_website.py --no-enrich          # profil sayfalarını ziyaret etme

Çıktılar (data/website/):
    website_academics.json / .csv   - yalnızca BAŞARILI üniversitelerin kayıtları
    website_partial_records.json    - yalnızca başarısız üniversite varsa: bulunan kısmi kayıtlar
    website_audit.json              - üniversite bazında durum, hata kodu, denemeler
    website_checkpoint.json         - kaldığı yerden devam bilgisi

Bu dosya collect_openalex.py'ye dokunmaz; OpenAlex verisini de okumaz.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from website_collector.collector import run  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sources", default=str(ROOT / "config" / "website_sources.json"))
    parser.add_argument("--only", action="append", help="Yalnız bu üniversite(ler)i topla")
    parser.add_argument("--fresh", action="store_true", help="Checkpoint'i sil, baştan başla")
    parser.add_argument("--no-enrich", action="store_true", help="Profil sayfalarından alan zenginleştirme yapma")
    parser.add_argument("--max-profiles", type=int, default=150, help="Üniversite başına en fazla profil isteği")
    parser.add_argument("--render", choices=["auto", "never", "always"], default="auto",
                        help="JavaScript render (Playwright) kullanımı")
    parser.add_argument("--ignore-robots", action="store_true",
                        help="robots.txt kontrolünü kapat (önerilmez)")
    args = parser.parse_args(argv)

    summary = run(ROOT, Path(args.sources), only=args.only, fresh=args.fresh,
                  enrich=not args.no_enrich, max_profiles=args.max_profiles,
                  render_mode=args.render, respect_robots=not args.ignore_robots)
    print("\nÖzet:")
    print(f"  Başarılı üniversite : {summary['succeeded']}/{summary['universities_total']}")
    print(f"  Başarısız/denenmemiş: {summary['failed']}")
    print(f"  Toplanan akademisyen: {summary['records']}")
    print("  Ayrıntı: data/website/website_audit.json  |  Doğrulama: python verify_website_coverage.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
