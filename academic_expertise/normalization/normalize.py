"""Website + OpenAlex verisini eşleştirip normalize edilmiş tek veri setine dönüştürür."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from common.textutil import clean, norm_key
from common.paths import Paths
from normalization.fields import combine, dedupe_source
from normalization.quality import write_quality_report
from normalization.matching import match_records

OUTPUT_KEYS = ["name", "title", "country", "university", "department",
               "official_profile", "openalex", "combined_fields"]


def _load(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _author_id_lookup(entries: list[dict]) -> dict[tuple[str, str], str]:
    lookup = {}
    for e in entries:
        if e.get("author_id"):
            lookup[(norm_key(e.get("name")), norm_key(e.get("institution")))] = e["author_id"]
    return lookup


def _record(name, title, country, university, department, url, web_fields, author_id, oa_fields):
    web_fields = dedupe_source(web_fields)
    oa_fields = dedupe_source(oa_fields)
    combined, merges = combine(web_fields, oa_fields)
    return {
        "name": clean(name) or None,
        "title": clean(title) or None,
        "country": clean(country) or None,
        "university": clean(university) or None,
        "department": clean(department) or None,
        "official_profile": {"url": url or None, "fields": web_fields},
        "openalex": {"author_id": author_id or None, "fields": oa_fields},
        "combined_fields": combined,
    }, merges


def normalize(website: list[dict], openalex: list[dict], author_ids: list[dict] | None = None):
    ids = _author_id_lookup(author_ids or [])
    result = match_records(website, openalex)
    matched_w = {i: (j, ev) for i, j, ev in result.pairs}
    matched_o = {j for _, j, _ in result.pairs}

    out: list[dict] = []
    match_log: list[dict] = []
    merge_log: list[dict] = []

    for i, w in enumerate(website):
        if i in matched_w:
            j, evidence = matched_w[i]
            o = openalex[j]
            aid = o.get("openalex_id") or ids.get((norm_key(o.get("name")), norm_key(o.get("institution"))))
            rec, merges = _record(w.get("name"), w.get("title"), w.get("country"), w.get("institution"),
                                  w.get("department"), w.get("source_url"), w.get("fields"),
                                  aid, o.get("fields"))
            match_log.append({"status": "matched", "website_name": w.get("name"),
                              "openalex_name": o.get("name"), "university": w.get("institution"),
                              "evidence": evidence})
        else:
            rec, merges = _record(w.get("name"), w.get("title"), w.get("country"), w.get("institution"),
                                  w.get("department"), w.get("source_url"), w.get("fields"), None, [])
            match_log.append({"status": "website_only", "website_name": w.get("name"),
                              "university": w.get("institution")})
        out.append(rec)
        if merges:
            merge_log.append({"name": rec["name"], "university": rec["university"], "merges": merges})

    for j, o in enumerate(openalex):
        if j in matched_o:
            continue
        aid = o.get("openalex_id") or ids.get((norm_key(o.get("name")), norm_key(o.get("institution"))))
        # OpenAlex toplayıcısının yazdığı sabit bölüm ('Computer Engineering-Computer Science')
        # gerçek bir bölüm bilgisi olmadığından resmî bölüm gibi gösterilmez -> null.
        rec, merges = _record(o.get("name"), o.get("title"), o.get("country"), o.get("institution"),
                              None, None, [], aid, o.get("fields"))
        out.append(rec)
        match_log.append({"status": "openalex_only", "openalex_name": o.get("name"),
                          "university": o.get("institution")})
        if merges:
            merge_log.append({"name": rec["name"], "university": rec["university"], "merges": merges})

    counts = Counter(m["status"] for m in match_log)
    per_uni: dict[str, Counter] = {}
    for m in match_log:
        per_uni.setdefault(m["university"], Counter())[m["status"]] += 1
    report = {
        "inputs": {"website_records": len(website), "openalex_records": len(openalex),
                   "openalex_author_ids_available": len(ids)},
        "outputs": {"normalized_records": len(out), "matched": counts["matched"],
                    "website_only": counts["website_only"], "openalex_only": counts["openalex_only"],
                    "ambiguous_not_merged": len(result.ambiguous),
                    "rejected_weak_name_matches": len(result.rejected)},
        "integrity": {
            "no_record_lost": len(out) == len(website) + len(openalex) - counts["matched"],
        },
        "per_university": {u: dict(c) for u, c in sorted(per_uni.items(), key=lambda x: str(x[0]))},
        "ambiguous": result.ambiguous,
        "rejected_weak_name_matches": result.rejected,
        "matches": [m for m in match_log if m["status"] == "matched"],
        "field_merges": merge_log,
    }
    return out, report


def run(root: Path) -> dict:
    paths = Paths(root).ensure()
    website = _load(paths.website_academics, [])
    openalex = _load(paths.openalex_academics, [])
    author_ids = _load(paths.openalex_author_ids, [])
    # Yalnızca universities.json'daki (güncel) üniversiteler işlenir. Listeden çıkarılan
    # üniversitelerin eski OpenAlex kayıtları dosyada kalsa bile sonuca girmez.
    current = {norm_key(u["name"]) for u in _load(root / "universities.json", [])}
    excluded = {"website": 0, "openalex": 0}
    if current:
        excluded["website"] = sum(1 for r in website if norm_key(r.get("institution")) not in current)
        excluded["openalex"] = sum(1 for r in openalex if norm_key(r.get("institution")) not in current)
        website = [r for r in website if norm_key(r.get("institution")) in current]
        openalex = [r for r in openalex if norm_key(r.get("institution")) in current]
    records, report = normalize(website, openalex, author_ids)
    report["excluded_not_in_universities_json"] = excluded
    _save(paths.normalized_json, records)
    _save(paths.normalization_report, report)
    with paths.normalized_csv.open("w", encoding="utf-8-sig", newline="") as fh:
        cols = ["name", "title", "country", "university", "department", "official_profile_url",
                "official_fields", "openalex_author_id", "openalex_fields", "combined_fields"]
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()
        for r in records:
            writer.writerow({
                "name": r["name"], "title": r["title"], "country": r["country"],
                "university": r["university"], "department": r["department"],
                "official_profile_url": r["official_profile"]["url"],
                "official_fields": "; ".join(r["official_profile"]["fields"]),
                "openalex_author_id": r["openalex"]["author_id"],
                "openalex_fields": "; ".join(r["openalex"]["fields"]),
                "combined_fields": "; ".join(r["combined_fields"]),
            })
    write_quality_report(root, records, report)
    return report
