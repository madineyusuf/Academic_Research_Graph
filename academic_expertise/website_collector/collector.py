"""universities.json içindeki üniversitelerin resmî akademik personel sayfalarından veri toplayan ana akış."""
from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common.textutil import canonical_title, clean, is_non_academic_title, norm_key
from common.paths import Paths
from website_collector.extract import split_fields
from website_collector.fetch import Fetcher, FetchError
from website_collector.generic import find_link_by_text, parse_directory
from website_collector.metu import parse_metu
from website_collector.profile import extract_profile, is_enrichable

OUTPUT_KEYS = ["name", "title", "country", "institution", "department", "fields", "source_url"]
MIN_RECORDS_FLOOR = 5


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def clean_field_list(fields: list[str]) -> list[str]:
    """Kaynak alan listesini anlamını değiştirmeden temizle (gürültü önekleri, boş/tekrarlı öğeler)."""
    return split_fields("\n".join(fields))


NETWORK_CODES = {"network_blocked", "network_error", "timeout", "ssl_error"}
ROOT_CAUSE_ORDER = ["blocked_by_robots_txt", "network_blocked", "network_error", "timeout", "ssl_error",
                    "http_error", "directory_link_not_found", "js_rendering_unavailable", "js_render_failed",
                    "not_html", "parser_exception"]


def root_cause(attempts: list[dict]) -> tuple[str, str] | None:
    """Başarısızlığın asıl nedenini seç (ör. ağ engeli, sonradan gelen render hatasını gölgelemesin)."""
    errors = [a for a in attempts if a.get("error_code") and not a.get("ok")]
    if not errors:
        return None
    rank = {c: i for i, c in enumerate(ROOT_CAUSE_ORDER)}
    best = min(errors, key=lambda a: rank.get(a["error_code"], len(rank)))
    if best["error_code"] == "js_rendering_unavailable" and any(a.get("ok") for a in attempts):
        return None  # sayfa indi ama yetersiz kayıt: aşağıdaki mantık açıklar
    return best["error_code"], best.get("error") or ""


def threshold(source: dict) -> int:
    return max(MIN_RECORDS_FLOOR, int(source.get("expected_min") or 0))


class UniversityCollector:
    def __init__(self, fetcher: Fetcher, enrich: bool = True, max_profiles: int = 150,
                 render_mode: str = "auto", log=print):
        self.fetcher = fetcher
        self.enrich = enrich
        self.max_profiles = max_profiles
        self.render_mode = render_mode  # auto | never | always
        self.log = log

    # ------------------------------------------------------------------ fetch
    def _fetch(self, url: str, source: dict, attempts: list, prefer_render: bool):
        render_cfg = source.get("render", "auto")
        use_render = self.render_mode != "never" and (
            self.render_mode == "always" or render_cfg == "playwright" or prefer_render)
        if use_render:
            if self.fetcher.playwright_available():
                return self.fetcher.render(url)
            # Playwright yoksa yine de statik dene; sonuç yetersizse açık hata kodu verilecek.
            attempts.append({"url": url, "method": "playwright", "ok": False,
                             "error_code": "js_rendering_unavailable",
                             "error": "Playwright kurulu değil; statik HTML deneniyor."})
        return self.fetcher.get(url)

    def _parse(self, html: str, url: str, source: dict):
        if source.get("parser") == "metu_faculty_directory":
            return parse_metu(html, url), None
        return parse_directory(html, url, source)

    def _collect_from_url(self, start_url: str, source: dict, attempts: list, prefer_render: bool):
        url = start_url
        if source.get("discover_link_text"):
            home = self._fetch(url, source, attempts, prefer_render)
            found = find_link_by_text(home.html, home.final_url, source["discover_link_text"])
            attempts.append({"url": url, "method": home.method, "ok": bool(found),
                             "note": f"keşfedilen dizin linki: {found}"})
            if not found:
                raise FetchError("directory_link_not_found",
                                 "Ana sayfada akademik kadro bağlantısı bulunamadı.")
            url = found

        people: list[dict] = []
        visited: set[str] = set()
        pages = 0
        max_pages = int(source.get("max_pages") or 25)
        method = None
        while url and url not in visited and pages < max_pages:
            visited.add(url)
            result = self._fetch(url, source, attempts, prefer_render)
            method = result.method
            page_people, next_url = self._parse(result.html, result.final_url, source)
            pages += 1
            attempts.append({"url": url, "method": result.method, "ok": True,
                             "http_status": result.http_status, "records_on_page": len(page_people)})
            if not page_people and pages > 1:
                break
            people.extend(page_people)
            url = next_url
        return people, pages, method

    # --------------------------------------------------------------- per-uni
    def collect(self, source: dict) -> tuple[dict, list[dict], list[dict]]:
        """Dönüş: (audit_kaydı, başarılı_kayıtlar, kısmi_kayıtlar)."""
        started = time.monotonic()
        uni = source["university"]
        attempts: list[dict] = []
        need = threshold(source)
        best: list[dict] = []
        best_url = None
        pages_used = 0
        last_error = None

        plans = []
        for url in source["urls"]:
            plans.append((url, False))
            if source.get("render", "auto") == "auto" and self.render_mode == "auto":
                plans.append((url, True))  # statik yetersizse render ile tekrar dene

        network_failed: set[str] = set()
        for url, prefer_render in plans:
            if prefer_render and (len(best) >= need or not self.fetcher.playwright_available()
                                  or url in network_failed):
                continue
            try:
                people, pages, _ = self._collect_from_url(url, source, attempts, prefer_render)
            except FetchError as exc:
                last_error = exc
                if exc.code in NETWORK_CODES:
                    network_failed.add(url)  # render da aynı ağ hatasını alır; tekrar deneme
                attempts.append({"url": url, "method": "playwright" if prefer_render else "static",
                                 "ok": False, "error_code": exc.code, "error": str(exc),
                                 "http_status": exc.http_status})
                continue
            except Exception as exc:  # beklenmeyen ayrıştırma hatası raporlanır, akış durmaz
                last_error = FetchError("parser_exception", f"{type(exc).__name__}: {exc}")
                attempts.append({"url": url, "ok": False, "error_code": "parser_exception",
                                 "error": f"{type(exc).__name__}: {exc}"})
                continue
            people = self._postprocess(people, source)
            if len(people) > len(best):
                best, best_url, pages_used = people, url, pages
            if len(best) >= need:
                break

        profiles_fetched = 0
        if best and len(best) >= need and self.enrich:
            profiles_fetched = self._enrich(best, source)

        records = [self._to_output(p, source, best_url) for p in best]
        success = len(records) >= need
        if success:
            status, code, message = "success", None, None
        elif records:
            status, code = "failed", "below_expected_minimum"
            message = (f"{len(records)} kayıt bulundu; en az {need} bekleniyordu. "
                       "Sayfa yapısı değişmiş veya liste JavaScript ile yükleniyor olabilir.")
        else:
            status = "failed"
            root = root_cause(attempts)
            if root:
                code, message = root
            else:
                code = last_error.code if last_error else "no_records_parsed"
                message = str(last_error) if last_error else "Sayfada akademisyen kaydı ayrıştırılamadı."
            if not last_error and any(a.get("error_code") == "js_rendering_unavailable" for a in attempts):
                code = "js_rendering_unavailable"
                message = ("Liste JavaScript ile yükleniyor ve Playwright kurulu değil "
                           "(pip install playwright && python -m playwright install chromium).")

        audit = {
            "university": uni,
            "country": source["country"],
            "department": source["department"],
            "status": status,
            "error_code": code,
            "error": message,
            "all_error_codes": sorted({a["error_code"] for a in attempts if a.get("error_code")}),
            "directory_url_used": best_url,
            "records": len(records) if success else 0,
            "records_found_but_rejected": 0 if success else len(records),
            "expected_min": need,
            "with_title": sum(1 for r in records if r["title"]) if success else 0,
            "with_fields": sum(1 for r in records if r["fields"]) if success else 0,
            "with_profile_url": sum(1 for p in best if p.get("profile_url")) if success else 0,
            "pages_fetched": pages_used,
            "profiles_fetched": profiles_fetched,
            "attempts": attempts,
            "duration_seconds": round(time.monotonic() - started, 1),
            "finished_at": now(),
        }
        return audit, (records if success else []), ([] if success else records)

    def _postprocess(self, people: list[dict], source: dict) -> list[dict]:
        unique: dict[str, dict] = {}
        for person in people:
            name = clean(person.get("name"))
            key = norm_key(name)
            if not key:
                continue
            if source.get("title_filter") == "academic" and is_non_academic_title(person.get("title_raw")):
                continue
            if source.get("require_title") and not person.get("title_raw"):
                continue
            if key in unique:
                old = unique[key]
                old["fields"] = old["fields"] or person.get("fields") or []
                old["title_raw"] = old.get("title_raw") or person.get("title_raw")
                old["profile_url"] = old.get("profile_url") or person.get("profile_url")
                continue
            person["name"] = name
            person["fields"] = clean_field_list(person.get("fields") or [])
            unique[key] = person
        return list(unique.values())

    def _enrich(self, people: list[dict], source: dict) -> int:
        directory = source["urls"][0]
        fetched = 0
        for person in people:
            if fetched >= self.max_profiles:
                break
            if person["fields"] and person.get("title_raw"):
                continue
            url = person.get("profile_url")
            if not is_enrichable(url, directory):
                continue
            try:
                result = self.fetcher.get(url)
            except FetchError:
                fetched += 1
                continue
            fetched += 1
            info = extract_profile(result.html)
            if not person["fields"] and info["fields"]:
                person["fields"] = info["fields"]
                person["fields_from_profile"] = True
            if not person.get("title_raw") and info["title_raw"]:
                person["title_raw"] = info["title_raw"]
        return fetched

    @staticmethod
    def _to_output(person: dict, source: dict, directory_url: str | None) -> dict:
        return {
            "name": person["name"],
            "title": canonical_title(person.get("title_raw")),
            "country": source["country"],
            "institution": source["university"],
            "department": source["department"],
            "fields": person.get("fields") or [],
            "source_url": person.get("profile_url") or directory_url,
        }


# ----------------------------------------------------------------------------
def run(root: Path, sources_path: Path, only: list[str] | None = None, fresh: bool = False,
        enrich: bool = True, max_profiles: int = 150, render_mode: str = "auto",
        respect_robots: bool = True, log=print) -> dict:
    paths = Paths(root).ensure()
    checkpoint_path = paths.website_checkpoint
    sources = load_json(sources_path, [])
    universities = load_json(root / "universities.json", [])
    if fresh and checkpoint_path.exists():
        checkpoint_path.unlink()
    checkpoint = load_json(checkpoint_path, {"results": {}})
    results: dict[str, dict] = checkpoint.get("results", {})

    # Kaynak listesi ile universities.json tutarlı mı?
    by_name = {s["university"]: s for s in sources}
    missing_sources = [u["name"] for u in universities if u["name"] not in by_name]

    fetcher = Fetcher(respect_robots=respect_robots)
    collector = UniversityCollector(fetcher, enrich=enrich, max_profiles=max_profiles,
                                    render_mode=render_mode, log=log)
    wanted = [s for s in sources if s.get("enabled", True)]
    if only:
        keys = {norm_key(o) for o in only}
        wanted = [s for s in wanted if norm_key(s["university"]) in keys]
    try:
        for index, source in enumerate(wanted, start=1):
            uni = source["university"]
            previous = results.get(uni)
            if previous and previous["audit"]["status"] == "success" and not only:
                log(f"[{index}/{len(wanted)}] {uni} - önceden başarılı, atlanıyor.")
                continue
            log(f"[{index}/{len(wanted)}] {uni}")
            audit, records, partial = collector.collect(source)
            results[uni] = {"audit": audit, "records": records, "partial_records": partial}
            save_json(checkpoint_path, {"results": results, "updated_at": now()})
            if audit["status"] == "success":
                log(f"    BAŞARILI: {audit['records']} akademisyen "
                    f"(unvan: {audit['with_title']}, alan: {audit['with_fields']})")
            else:
                log(f"    BAŞARISIZ [{audit['error_code']}]: {audit['error']}")
    except KeyboardInterrupt:
        log("\nDurduruldu; ilerleme data/website_checkpoint.json dosyasında.")
    finally:
        fetcher.close()

    return export(root, sources, universities, results, missing_sources)


def export(root: Path, sources: list[dict], universities: list[dict], results: dict,
           missing_sources: list[str]) -> dict:
    paths = Paths(root).ensure()
    order = [u["name"] for u in universities] or [s["university"] for s in sources]
    records: list[dict] = []
    partial: list[dict] = []
    audit: list[dict] = []
    for uni in order:
        entry = results.get(uni)
        if entry is None:
            audit.append({"university": uni, "status": "not_attempted",
                          "error_code": "no_source_config" if uni in missing_sources else "not_run",
                          "error": "Bu üniversite için kaynak tanımı yok." if uni in missing_sources
                          else "Bu çalıştırmada denenmedi.", "records": 0})
            continue
        audit.append(entry["audit"])
        records.extend({k: r[k] for k in OUTPUT_KEYS} for r in entry["records"])
        partial.extend(entry.get("partial_records", []))

    save_json(paths.website_academics, records)
    # Kısmi kayıtlar yalnızca başarısız üniversite varsa yazılır; yoksa eski dosya kaldırılır.
    if partial:
        save_json(paths.website_partial, partial)
    elif paths.website_partial.exists():
        paths.website_partial.unlink()
    save_json(paths.website_audit, audit)
    with paths.website_csv.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=OUTPUT_KEYS)
        writer.writeheader()
        for r in records:
            row = dict(r)
            row["fields"] = "; ".join(r["fields"])
            writer.writerow(row)
    ok = sum(1 for a in audit if a["status"] == "success")
    return {"universities_total": len(order), "succeeded": ok, "failed": len(order) - ok,
            "records": len(records)}
