"""Site bağımsız (otomatik) akademik personel dizini ayrıştırıcısı.

Yöntem (tekrarlayan kayıt tespiti):
1. Gezinme, alt bilgi, çerez bandı gibi bölgeler atılır.
2. Metni kişi adına benzeyen kısa öğeler (a, h2-h6, strong, td, ...) aday seçilir.
3. Her aday için, içinde *başka hiçbir kişi adı bulunmayan* en büyük üst öğe "kayıt
   kapsayıcısı" kabul edilir (tablo satırı, kart, liste öğesi ...). Kapsayıcı yalnızca
   isimden ibaretse (h3 + kardeş p'ler düzeni) sonraki kardeşler kayda eklenir.
4. Kapsayıcılar etiket+sınıf imzasına göre gruplanır; en kalabalık grup asıl dizindir.
   Böylece menülerdeki rastgele isimler veri setine karışmaz.
5. Her kayıttan unvan, araştırma alanları ve profil linki çıkarılır.

Farklı HTML yapılarına (tablo, kart ızgarası, A-Z liste, başlık blokları) aynı kodla uyum
sağlar; siteye özgü ayarlar config/website_sources.json içinden verilir.
"""
from __future__ import annotations

import re
from collections import defaultdict
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, NavigableString, Tag

from common.textutil import (clean, fold, looks_like_name, looks_like_title, norm_key,
                             split_title_name, strip_trailing_title)
from website_collector.extract import (labeled_fields, profile_link, record_lines,
                                       remainder_fields, title_from_lines)

NAME_LABEL_RE = re.compile(r"^\s*(name|ad\s*soyad|isim)\s*[:：]\s*", re.I)
TRAILING_PAREN_RE = re.compile(r"\s*\((?:[^()]{3,40})\)\s*$")
ZEBRA_CLASS_RE = re.compile(r"(white|grey|gray|odd|even)$", re.I)

CANDIDATE_TAGS = ["a", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "b", "span", "div",
                  "td", "th", "p", "li", "dt", "dd", "figcaption", "button"]
INLINE_TAGS = {"a", "span", "strong", "b", "em", "i", "br", "small", "abbr", "sup", "sub", "u"}
HONORIFICS = {"dr", "mr", "mrs", "ms", "miss", "sir", "dame"}
DROP_TAGS = ["script", "style", "noscript", "svg", "template", "iframe", "nav", "footer", "aside",
             "select", "option", "input", "textarea"]
DROP_TOKENS = {"breadcrumb", "breadcrumbs", "cookie", "cookies", "cookie-banner", "skip-link",
               "main-menu", "navbar", "site-header", "site-footer", "global-nav", "megamenu",
               "mega-menu", "visually-hidden", "sr-only", "offcanvas", "mobile-menu"}


def make_soup(html: str) -> BeautifulSoup:
    try:
        return BeautifulSoup(html, "lxml")
    except Exception:  # lxml yoksa
        return BeautifulSoup(html, "html.parser")


def strip_chrome(soup: BeautifulSoup) -> None:
    for tag in soup.find_all(DROP_TAGS):
        tag.decompose()
    for tag in soup.find_all(attrs={"role": ["navigation", "banner", "contentinfo", "search"]}):
        tag.decompose()
    for tag in soup.find_all("header"):
        if tag.find_parent(["article", "li", "td"]) is None and (
                tag.parent is None or tag.parent.name in ("body", "html", "div") and tag.find("ul")):
            tag.decompose()
    for tag in list(soup.find_all(True)):
        if getattr(tag, "decomposed", False) or tag.attrs is None:
            continue
        tokens = set()
        for attr in ("class", "id"):
            value = tag.get(attr)
            if isinstance(value, list):
                tokens.update(v.casefold() for v in value)
            elif value:
                tokens.add(str(value).casefold())
        if tokens & DROP_TOKENS:
            tag.decompose()


def cut_after_heading(soup: BeautifulSoup, phrases: list[str]) -> None:
    """'Former Faculty' gibi bir başlıktan sonraki tüm içeriği at."""
    wanted = [fold(p) for p in phrases]
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "strong", "summary", "button", "th"]):  # th: Nottingham tablo bölüm başlıkları
        text = fold(tag.get_text(" ", strip=True))
        if text and len(text) < 80 and any(w in text for w in wanted):
            for el in list(tag.find_all_next()):
                if not getattr(el, "decomposed", False):
                    el.decompose()
            for sib in list(tag.find_all_next(string=True)):
                if isinstance(sib, NavigableString) and sib.parent is not None:
                    sib.extract()
            tag.decompose()
            return


def _is_leafish(tag: Tag) -> bool:
    for child in tag.children:
        if isinstance(child, Tag) and child.name not in INLINE_TAGS:
            return False
    return True


def _candidate_name(tag: Tag) -> tuple[str, str | None] | None:
    if tag.name not in ("a", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "b") and not _is_leafish(tag):
        return None
    text = clean(tag.get_text(" ", strip=True))
    if not text or len(text) > 90:
        return None
    text = NAME_LABEL_RE.sub("", text)               # "Name: Joshua Alcock"
    text = clean(TRAILING_PAREN_RE.sub("", text))    # "M. Elif KARSLIGİL(Bölüm Başkanı)"
    text, role = split_comma_name(text)              # "Almeida, Dr Ricardo" / "Ali Selçuk, Prof. Dr."
    title, name = split_title_name(text)
    name, trailing = strip_trailing_title(name)
    name = name.strip(" ,;-–|")
    if looks_like_name(name):
        return name, title or trailing or role
    return None


def split_comma_name(text: str) -> tuple[str, str | None]:
    """Virgüllü iki biçimi düzeltir:
    'Soyad, [Unvan] Ad'    -> ('Ad Soyad', 'Unvan')        (Glasgow)
    'Ad Soyad, Unvan/Görev' -> ('Ad Soyad', 'Unvan/Görev') (TOBB ETÜ: 'Ali Aydın Selçuk, Prof. Dr.')
    Görev kısmı yalnızca unvana benziyorsa döndürülür; tek virgül yoksa metin aynen kalır."""
    if text.count(",") != 1:
        return text, None
    left, right = (clean(x) for x in text.split(","))
    if not left or not right:
        return text, None
    right_title, right_name = split_title_name(right)
    if len(left.split()) == 1 and 1 <= len(right_name.split()) <= 3 and looks_like_name(f"{right_name} {left}"):
        return f"{right_name} {left}", right_title
    _, left_name = split_title_name(left)
    if looks_like_name(left_name):
        return left, (right if looks_like_title(right) else None)
    return text, None


def find_candidates(soup: BeautifulSoup, name_selector: str | None = None):
    found = []
    for tag in (soup.select(name_selector) if name_selector else soup.find_all(CANDIDATE_TAGS)):
        cand = _candidate_name(tag)
        if cand:
            found.append((tag, cand[0], cand[1]))
    # İç içe adaylarda (h3 > a) aynı isim için yalnız en içtekini tut;
    # dıştaki unvan bilgisini (h3: "Prof. Dr. <a>Ad Soyad</a>") içtekine aktar.
    key_by_id = {id(t): norm_key(n) for t, n, _ in found}
    title_by_id = {id(t): ti for t, _, ti in found}
    result = []
    for tag, name, title in found:
        key = norm_key(name)
        inner = [d for d in tag.find_all(True) if key_by_id.get(id(d)) == key]
        if inner:
            if title and not title_by_id.get(id(inner[0])):
                title_by_id[id(inner[0])] = title
            continue
        result.append((tag, name, title))
    return [(t, n, title_by_id.get(id(t)) or ti) for t, n, ti in result]


def _signature(tag: Tag) -> tuple:
    classes = tag.get("class") or []
    # Satır renklendirme sınıfları (Manchester: tabrowwhite / tabrowgrey) gruplamayı bölmesin.
    classes = tuple(sorted(c for c in classes if not re.search(r"\d", c) and not ZEBRA_CLASS_RE.search(c)))
    return (tag.name, classes)


def build_records(soup: BeautifulSoup, name_selector: str | None = None):
    candidates = find_candidates(soup, name_selector)
    names_in: dict[int, set[str]] = defaultdict(set)
    for tag, name, _ in candidates:
        key = norm_key(name)
        node = tag
        while node is not None and isinstance(node, Tag):
            names_in[id(node)].add(key)
            node = node.parent

    records = []
    for tag, name, title in candidates:
        container = tag
        while True:
            parent = container.parent
            if parent is None or not isinstance(parent, Tag) or parent.name in ("body", "html", "[document]"):
                break
            if len(names_in[id(parent)]) > 1:
                break
            container = parent
        nodes = [container]
        if norm_key(container.get_text(" ", strip=True)) in (norm_key(tag.get_text(" ", strip=True)), norm_key(name)):
            # "h3 + kardeş p" düzeni: sonraki kardeşleri bir sonraki isme kadar ekle.
            for sib in container.find_next_siblings(limit=8):
                if names_in.get(id(sib)):
                    break
                nodes.append(sib)
        records.append({"anchor": tag, "container": container, "nodes": nodes,
                        "name": name, "title_hint": title, "sig": _signature(container)})
    return records


def choose_group(records):
    groups: dict[tuple, list] = defaultdict(list)
    for rec in records:
        groups[rec["sig"]].append(rec)
    if not groups:
        return []

    def score(item):
        sig, recs = item
        unique = len({norm_key(r["name"]) for r in recs})
        return (unique, sum(1 for r in recs if r["title_hint"]))

    _, best = max(groups.items(), key=score)
    return best


def find_next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    host = urlparse(current_url).netloc
    candidates = soup.find_all("a", href=True)
    for a in candidates:
        rel = a.get("rel") or []
        rel = rel if isinstance(rel, list) else [rel]
        text = fold(a.get_text(" ", strip=True))
        aria = fold(a.get("aria-label") or a.get("title") or "")
        is_next = ("next" in rel or text in {"next", "next page", "next ›", "next »", "›", "»",
                                              "load more", "load more people", "show more",
                                              "sonraki", "ileri", "sonraki sayfa"}
                   or aria.startswith(("next", "go to next", "sonraki")))
        if not is_next:
            continue
        href = urljoin(current_url, a["href"])
        if urlparse(href).netloc == host and href.split("#")[0] != current_url.split("#")[0]:
            return href
    return None


def parse_directory(html: str, base_url: str, source: dict) -> tuple[list[dict], str | None]:
    """Bir dizin sayfasını ayrıştırır. Dönüş: (kayıtlar, sonraki_sayfa_url)."""
    soup = make_soup(html)
    next_page = find_next_page(soup, base_url)
    strip_chrome(soup)
    if source.get("stop_at_heading"):
        cut_after_heading(soup, source["stop_at_heading"])

    records = choose_group(build_records(soup, source.get("name_selector")))
    require = fold(source.get("require_text") or "")
    people = []
    for rec in records:
        lines = record_lines(rec["nodes"])
        joined = fold(" ".join(lines))
        if require and require not in joined:
            continue
        name = rec["name"]
        hint = rec["title_hint"]
        line_title = title_from_lines(lines, name)
        if hint and norm_key(hint) in HONORIFICS and line_title:
            title = line_title  # "Dr" yalnız hitap; "Teaching Fellow" gibi gerçek unvanı tercih et
        else:
            title = hint or line_title
        fields = labeled_fields(lines, name)
        if not fields and source.get("fields_mode") == "remainder":
            fields = remainder_fields(lines, name, title, source.get("fields_strip_regex"))
        people.append({
            "name": name,
            "title_raw": title,
            "fields": fields,
            "profile_url": profile_link(rec["nodes"], name, base_url),
        })
    return people, next_page


def find_link_by_text(html: str, base_url: str, texts: list[str]) -> str | None:
    soup = make_soup(html)
    wanted = [fold(t) for t in texts]
    for a in soup.find_all("a", href=True):
        label = fold(a.get_text(" ", strip=True))
        if label and any(label == w or label.startswith(w) for w in wanted):
            return urljoin(base_url, a["href"])
    return None
