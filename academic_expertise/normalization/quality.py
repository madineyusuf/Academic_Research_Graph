"""Toplanan ve normalize edilen verinin kalite raporu (data/normalized/quality_report.md).

Yalnızca mevcut çıktıları okur, hiçbir veriyi değiştirmez. normalize_academics.py
normalizasyondan hemen sonra bu raporu yazar.

Kaynaklar:
  - universities.json, config/website_sources.json
  - data/website/website_audit.json + website_academics.json  (web toplama kapsamı)
  - data/openalex/collection_audit.json                      (OpenAlex toplama özeti)
  - normalizasyon sonucu (kayıtlar + rapor)
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from common.paths import Paths
from common.textutil import norm_key

SAMPLES_PER_UNIVERSITY = 3
LOW_MATCH_RATE = 0.15


def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default
    except json.JSONDecodeError:
        return default


def _pct(part: int, whole: int) -> str:
    return f"%{100 * part / whole:.0f}" if whole else "-"


def _esc(text) -> str:
    return str(text if text is not None else "-").replace("|", "\\|")


def _evidence_text(ev) -> str:
    if not isinstance(ev, dict):
        return str(ev or "-")
    parts = [f"isim: {ev.get('name_match', '?')}"]
    reasons = ev.get("name_reasons") or []
    if reasons:
        parts.append("; ".join(map(str, reasons)))
    shared = ev.get("shared_fields") or []
    if shared:
        parts.append("ortak alan: " + ", ".join(map(str, shared[:3])))
    if ev.get("same_university") is False:
        parts.append("FARKLI üniversite")
    if ev.get("department_compatible") is False:
        parts.append("bölüm uyumsuz")
    return " / ".join(parts)


def _website_coverage(root: Path) -> dict | None:
    try:
        from verify_website_coverage import verify
    except ImportError:
        return None
    return verify(root)


def build_quality_report(root: Path, records: list[dict], report: dict) -> str:
    paths = Paths(root)
    universities = [u["name"] for u in _load(root / "universities.json", [])]
    oa_audit = {a.get("university"): a for a in _load(paths.openalex_audit, [])}
    coverage = _website_coverage(root)

    n_web = report["inputs"]["website_records"]
    web_records = records[:n_web]          # normalize() önce web kayıtlarını, sonra yalnız-OpenAlex'i yazar
    oa_only_records = records[n_web:]
    matched_keys = {(norm_key(m["website_name"]), norm_key(m["university"])) for m in report["matches"]}

    def is_matched(r):
        return (norm_key(r["name"]), norm_key(r["university"])) in matched_keys

    matched = [r for r in web_records if is_matched(r)]
    web_only = [r for r in web_records if not is_matched(r)]
    out = report["outputs"]
    lines: list[str] = []
    add = lines.append

    # ------------------------------------------------------------------ özet
    add("# Veri kalitesi raporu")
    add("")
    add(f"Oluşturulma: {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    add("")
    add("## 1. Genel özet")
    add("")
    add("| Ölçüt | Değer |")
    add("|---|---:|")
    add(f"| Üniversite sayısı | {len(universities)} |")
    add(f"| Web sitesinden gelen kişi | {n_web} |")
    add(f"| OpenAlex'ten gelen kişi | {report['inputs']['openalex_records']} |")
    add(f"| Normalize edilmiş toplam kayıt | {out['normalized_records']} |")
    add(f"| Eşleşen (iki kaynakta da var) | {out['matched']} (resmî kadroya oran: {_pct(out['matched'], n_web)}) |")
    add(f"| Yalnız web sitesinde | {out['website_only']} |")
    add(f"| Yalnız OpenAlex'te | {out['openalex_only']} |")
    add(f"| Belirsiz, birleştirilmedi | {out['ambiguous_not_merged']} |")
    add(f"| Zayıf isim eşleşmesi, reddedildi | {out['rejected_weak_name_matches']} |")
    lost_ok = report["integrity"]["no_record_lost"]
    add(f"| Kayıp kayıt kontrolü | {'Geçti' if lost_ok else 'BAŞARISIZ'} |")
    excluded = report.get("excluded_not_in_universities_json") or {}
    if any(excluded.values()):
        add(f"| Listede olmayan üniversite (dışarıda bırakıldı) | web {excluded.get('website', 0)}, "
            f"OpenAlex {excluded.get('openalex', 0)} |")
    add("")
    add("Eşleşme oranı = eşleşen / resmî kadro. Yalnız OpenAlex'te olan kişiler çoğunlukla başka "
        "bölümlerden bilgisayar bilimi yayını yapanlar, doktora öğrencileri, postdoc'lar veya ayrılmış "
        "kişilerdir; OpenAlex'te bölüm/unvan bilgisi olmadığı için bunlar resmî listeyle ayıklanır.")
    add("")

    # ------------------------------------------------------------------ web kapsamı
    add("## 2. Web sitesi toplama kapsamı")
    add("")
    if coverage is None:
        add("_verify_website_coverage.py bulunamadı; bu bölüm atlandı._")
    else:
        add(f"**{coverage['passed']}/{coverage['universities_total']} üniversite doğrulamayı geçti.**")
        add("")
        add("| Üniversite | Durum | Kişi | Beklenen en az | Unvanlı | Alanlı |")
        add("|---|---|---:|---:|---:|---:|")
        for r in coverage["universities"]:
            status = "Geçti" if r["passed"] else f"KALDI `{r['error_code']}`"
            add(f"| {_esc(r['university'])} | {status} | {r['records']} | {r['expected_min']} | "
                f"{_pct(r['with_title'], r['records'])} | {_pct(r['with_fields'], r['records'])} |")
        bad = [r for r in coverage["universities"] if not r["passed"]]
        if bad:
            add("")
            add("Kalan üniversitelerin nedenleri:")
            for r in bad:
                add(f"- {r['university']}: {'; '.join(r['problems'])}")
    add("")

    # ------------------------------------------------------------------ OpenAlex
    add("## 3. OpenAlex toplama")
    add("")
    if not oa_audit:
        add("_data/openalex/collection_audit.json bulunamadı; bu bölüm atlandı._")
    else:
        add("| Üniversite | OpenAlex kurumu | Taranan yazar | Toplanan (bilgisayar bilimi) | Durum |")
        add("|---|---|---:|---:|---|")
        for uni in universities:
            a = oa_audit.get(uni)
            if not a:
                add(f"| {_esc(uni)} | - | - | - | TOPLANMADI |")
                continue
            add(f"| {_esc(uni)} | {_esc(a.get('openalex_institution_name'))} | "
                f"{a.get('authors_scanned', '-')} | {a.get('cs_topic_authors_collected', '-')} | "
                f"{_esc(a.get('status'))} |")
    add("")

    # ------------------------------------------------------------------ eşleşme
    add("## 4. Üniversite bazında eşleşme")
    add("")
    per_uni = report.get("per_university", {})
    rows = []
    for uni in universities:
        c = per_uni.get(uni, {})
        m, w, o = c.get("matched", 0), c.get("website_only", 0), c.get("openalex_only", 0)
        rows.append((uni, m + w, m + o, m, (m / (m + w)) if (m + w) else 0.0))
    add("| Üniversite | Resmî kadro | OpenAlex | Eşleşen | Eşleşme oranı |")
    add("|---|---:|---:|---:|---:|")
    for uni, web, oa, m, rate in rows:
        add(f"| {_esc(uni)} | {web} | {oa} | {m} | {_pct(m, web)} |")
    add("")
    low = sorted((r for r in rows if r[1] and r[4] < LOW_MATCH_RATE), key=lambda r: r[4])
    if low:
        add(f"Eşleşme oranı %{int(LOW_MATCH_RATE * 100)}'in altında kalanlar:")
        add("")
        for uni, web, oa, m, rate in low:
            reasons = []
            a = oa_audit.get(uni)
            if oa == 0:
                reasons.append("OpenAlex'ten hiç kayıt gelmedi" +
                               (f" (durum: {a.get('status')})" if a else " (toplanmamış)"))
            elif a and a.get("authors_scanned"):
                reasons.append(f"OpenAlex'te yalnızca {a['authors_scanned']} yazar tarandı; büyük "
                               "üniversitelerde bu yazarların küçük bir kısmı bölüm kadrosundandır")
            if web and oa and oa < web:
                reasons.append("OpenAlex'ten gelen kişi sayısı resmî kadrodan az")
            add(f"- **{uni}**: {m}/{web} ({_pct(m, web)}). " + ("; ".join(reasons) or "Ayrıntı için §6."))
        add("")

    # ------------------------------------------------------------------ alanlar
    add("## 5. Alan, unvan ve profil doluluğu")
    add("")

    def share(items, pred):
        hit = sum(1 for r in items if pred(r))
        return f"{hit} ({_pct(hit, len(items))})"

    add("| Ölçüt | Eşleşen | Yalnız web | Yalnız OpenAlex |")
    add("|---|---:|---:|---:|")
    add(f"| Kayıt sayısı | {len(matched)} | {len(web_only)} | {len(oa_only_records)} |")
    add(f"| Resmî sitede alan var | {share(matched, lambda r: r['official_profile']['fields'])} | "
        f"{share(web_only, lambda r: r['official_profile']['fields'])} | - |")
    add(f"| OpenAlex alanı var | {share(matched, lambda r: r['openalex']['fields'])} | - | "
        f"{share(oa_only_records, lambda r: r['openalex']['fields'])} |")
    add(f"| Birleşik alan (combined_fields) var | {share(matched, lambda r: r['combined_fields'])} | "
        f"{share(web_only, lambda r: r['combined_fields'])} | "
        f"{share(oa_only_records, lambda r: r['combined_fields'])} |")
    add(f"| Hiç alanı yok | {share(matched, lambda r: not r['combined_fields'])} | "
        f"{share(web_only, lambda r: not r['combined_fields'])} | "
        f"{share(oa_only_records, lambda r: not r['combined_fields'])} |")
    add(f"| Unvan var | {share(matched, lambda r: r['title'])} | {share(web_only, lambda r: r['title'])} | - |")
    add(f"| Resmî profil linki var | {share(matched, lambda r: r['official_profile']['url'])} | "
        f"{share(web_only, lambda r: r['official_profile']['url'])} | - |")
    add("")
    gained = sum(1 for r in matched if not r["official_profile"]["fields"] and r["openalex"]["fields"])
    add(f"Eşleşme sayesinde resmî sitede alanı olmayan {gained} akademisyene OpenAlex'ten alan eklendi.")
    merges = report.get("field_merges") or []
    n_merge = sum(len(m.get("merges", [])) for m in merges)
    add(f"Eş anlamlı/yazım farkı nedeniyle tek alana indirilen alan çifti: {n_merge} "
        f"({len(merges)} kişide).")
    no_field_unis = defaultdict(int)
    for r in web_only:
        if not r["combined_fields"]:
            no_field_unis[r["university"]] += 1
    if no_field_unis:
        top = sorted(no_field_unis.items(), key=lambda x: -x[1])[:5]
        add("Alanı olmayan resmî kadronun en çok olduğu üniversiteler: " +
            ", ".join(f"{u} ({n})" for u, n in top) + ".")
    add("")

    # ------------------------------------------------------------------ örnekler
    add("## 6. Elle doğrulama için örnek eşleşmeler")
    add("")
    add(f"Her üniversiteden en fazla {SAMPLES_PER_UNIVERSITY} eşleşme. Kanıt sütunu eşleşmenin "
        "neden kabul edildiğini gösterir.")
    add("")
    add("| Üniversite | Resmî isim | OpenAlex ismi | Kanıt |")
    add("|---|---|---|---|")
    by_uni = defaultdict(list)
    for m in report["matches"]:
        by_uni[m["university"]].append(m)
    for uni in universities:
        for m in by_uni.get(uni, [])[:SAMPLES_PER_UNIVERSITY]:
            ev = _evidence_text(m.get("evidence"))
            add(f"| {_esc(uni)} | {_esc(m['website_name'])} | {_esc(m['openalex_name'])} | {_esc(ev)} |")
    add("")
    rejected = report.get("rejected_weak_name_matches") or []
    ambiguous = report.get("ambiguous") or []
    if rejected or ambiguous:
        add("### Birleştirilmeyen şüpheli durumlar")
        add("")
        for item in rejected:
            add(f"- Reddedildi: `{json.dumps(item, ensure_ascii=False)}`")
        for item in ambiguous:
            add(f"- Belirsiz: `{json.dumps(item, ensure_ascii=False)}`")
        add("")

    # ------------------------------------------------------------------ sınırlar
    add("## 7. Bilinen sınırlamalar")
    add("")
    add("- OpenAlex'te unvan ve bölüm bilgisi yoktur; kimin bölüm kadrosunda olduğunu resmî web "
        "sitesi belirler.")
    add("- OpenAlex toplayıcısı her üniversitede sınırlı sayıda yazar tarar; çok büyük "
        "üniversitelerde bölüm hocalarının bir kısmı bu taramaya girmeyebilir.")
    add("- Bazı resmî sayfalarda araştırma alanı yazmaz; bu kişilerin alanı yalnızca eşleşirlerse "
        "OpenAlex'ten gelir.")
    add("- Eşleştirme yalnızca isimle yapılmaz: üniversite ve bölüm uyumu da aranır; birden fazla "
        "aday varsa birleştirme yapılmaz.")
    add("")
    return "\n".join(lines)


def write_quality_report(root: Path, records: list[dict], report: dict) -> Path:
    paths = Paths(root).ensure()
    path = paths.quality_report
    path.write_text(build_quality_report(root, records, report), encoding="utf-8")
    return path
