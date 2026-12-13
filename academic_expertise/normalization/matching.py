"""Website ve OpenAlex akademisyen kayıtlarını eşleştirme.

Kurallar (yanlış eşleşmeyi önlemek için muhafazakâr):
* ZORUNLU 1 - Üniversite: normalize edilmiş üniversite adı birebir aynı olmalı.
* ZORUNLU 2 - Bölüm uyumu: website bölümü bilgisayar bilimi ailesinden olmalı. OpenAlex
  toplayıcısı yalnız 'Computer Science' alanında konusu olan yazarları alır ve bölüme sabit
  'Computer Engineering-Computer Science' yazar; bu yüzden bölüm, kimlik değil uyumluluk
  kontrolüdür. Bilgisayar dışı bir website bölümü hiçbir zaman eşleşmez.
* ZORUNLU 3 - İsim: unvanlar, büyük/küçük harf, Türkçe karakter ve noktalama farkları
  temizlendikten sonra
    - 'exact'   : tüm isim belirteçleri aynı, ya da
    - 'variant' : soyadı aynı, ilk ad aynı (veya baş harf uyumlu) ve geri kalan ad
                  belirteçleri birbiriyle çelişmiyor (ör. 'A. Aydın Alatan' ~ 'Abdullah Aydın Alatan').
  Yalnız soyadı benzerliği ASLA yeterli değildir.
* 'variant' eşleşmelerde ek kanıt şarttır: ya en az iki tam (baş harf olmayan) ad belirteci
  eşit olmalı ya da iki kaynağın araştırma alanlarında en az bir ortak kanonik alan olmalı.
* Bire-bir: Bir website kaydına birden fazla aday ya da bir OpenAlex kaydına birden fazla
  website kaydı düşerse hiçbiri otomatik eşleştirilmez ('ambiguous' olarak raporlanır).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from common.textutil import fold, norm_key, split_title_name
from normalization.fields import overlap

CS_DEPARTMENT_WORDS = ("computer", "computing", "informatics", "bilgisayar", "bilisim",
                       "eecs", "cis", "cms", "information science", "computation")

_DROP_TOKENS = {
    "prof", "professor", "dr", "doc", "docent", "assoc", "associate", "asst", "assist", "assistant",
    "ogr", "uyesi", "gor", "ars", "yrd", "mr", "mrs", "ms", "miss", "sir", "dame", "emeritus",
    "emerita", "phd", "dphil", "frs", "freng", "jr", "sr", "ii", "iii",
}


def name_tokens(name: str) -> list[str]:
    _, bare = split_title_name(name or "")
    tokens = norm_key(bare).split()
    return [t for t in tokens if t not in _DROP_TOKENS]


def is_cs_department(department: str | None) -> bool:
    d = fold(department or "")
    if not d:
        return False
    return any(w in d for w in CS_DEPARTMENT_WORDS) or d.strip() in {"cs", "ceng", "cmpe"}


def _token_compatible(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) == 1 or len(b) == 1:
        return a[0] == b[0]
    return False


@dataclass
class NameMatch:
    kind: str | None  # "exact" | "variant" | None
    full_token_matches: int = 0
    reasons: list[str] = field(default_factory=list)


def compare_names(a: str, b: str) -> NameMatch:
    ta, tb = name_tokens(a), name_tokens(b)
    if len(ta) < 2 or len(tb) < 2:
        return NameMatch(None)
    if ta == tb:
        return NameMatch("exact", len(ta), ["isim belirteçleri birebir aynı"])
    if sorted(ta) == sorted(tb):
        # 'SOYAD Ad' / 'Ad SOYAD' sırası farkı
        return NameMatch("exact", len(ta), ["isim belirteçleri aynı (sıra farklı)"])
    if ta[-1] != tb[-1]:
        return NameMatch(None)
    given_a, given_b = ta[:-1], tb[:-1]
    if not _token_compatible(given_a[0], given_b[0]):
        return NameMatch(None)
    # Kısa ad listesi, uzun listenin sıralı bir alt dizisi olmalı (baş harfler uyumlu sayılır).
    short, long_ = (given_a, given_b) if len(given_a) <= len(given_b) else (given_b, given_a)
    j = 0
    for tok in short:
        while j < len(long_) and not _token_compatible(tok, long_[j]):
            j += 1
        if j == len(long_):
            return NameMatch(None)
        j += 1
    full = 1 + sum(1 for x in short if len(x) > 1 and x in long_)  # +1 soyadı
    return NameMatch("variant", full, ["soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı)"])


@dataclass
class MatchResult:
    pairs: list[tuple[int, int, dict]]
    ambiguous: list[dict]
    rejected: list[dict]


def match_records(website: list[dict], openalex: list[dict]) -> MatchResult:
    by_uni: dict[str, list[int]] = {}
    for j, rec in enumerate(openalex):
        by_uni.setdefault(norm_key(rec.get("institution")), []).append(j)

    proposals: dict[int, list[tuple[int, dict]]] = {}
    rejected: list[dict] = []
    for i, w in enumerate(website):
        uni_key = norm_key(w.get("institution"))
        if not is_cs_department(w.get("department")):
            continue
        cands = []
        for j in by_uni.get(uni_key, []):
            o = openalex[j]
            if not is_cs_department(o.get("department")):
                continue
            nm = compare_names(w.get("name", ""), o.get("name", ""))
            if nm.kind is None:
                continue
            shared = overlap(w.get("fields") or [], o.get("fields") or [])
            evidence = {
                "name_match": nm.kind,
                "name_reasons": nm.reasons,
                "same_university": True,
                "department_compatible": True,
                "shared_fields": shared,
            }
            if nm.kind == "variant" and nm.full_token_matches < 2 and not shared:
                rejected.append({"website_name": w.get("name"), "openalex_name": o.get("name"),
                                 "university": w.get("institution"),
                                 "reason": "yalnız baş harf/soyadı uyumu; destekleyici kanıt (ortak alan) yok"})
                continue
            cands.append((j, evidence))
        if cands:
            exact = [c for c in cands if c[1]["name_match"] == "exact"]
            proposals[i] = exact if exact else cands

    ambiguous: list[dict] = []
    claimed: dict[int, list[int]] = {}
    for i, cands in proposals.items():
        if len(cands) > 1:
            ambiguous.append({"website_name": website[i].get("name"),
                              "university": website[i].get("institution"),
                              "candidates": [openalex[j].get("name") for j, _ in cands],
                              "reason": "birden fazla OpenAlex adayı"})
            continue
        claimed.setdefault(cands[0][0], []).append(i)

    pairs: list[tuple[int, int, dict]] = []
    for j, ws in claimed.items():
        if len(ws) > 1:
            ambiguous.append({"openalex_name": openalex[j].get("name"),
                              "university": openalex[j].get("institution"),
                              "candidates": [website[i].get("name") for i in ws],
                              "reason": "bir OpenAlex kaydına birden fazla website kaydı"})
            continue
        i = ws[0]
        evidence = proposals[i][0][1]
        pairs.append((i, j, evidence))
    return MatchResult(pairs=pairs, ambiguous=ambiguous, rejected=rejected)
