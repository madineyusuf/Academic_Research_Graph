"""Resmî profil sayfasından araştırma alanı (ve eksikse unvan) zenginleştirmesi.

Dizin sayfasında alan bilgisi bulunmayan üniversitelerde (Oxford, Cambridge, Stanford ...)
yalnız üniversitenin kendi alan adındaki profil sayfaları ziyaret edilir.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from bs4 import Tag

from common.textutil import clean, fold, looks_like_title
from website_collector.extract import LABEL_RE, STOP_LABEL_RE, split_fields
from website_collector.generic import make_soup, strip_chrome

LABEL_ONLY_RE = re.compile(
    r"^\s*(research\s+(interests?|areas?|topics?|focus|themes?|expertise|summary)|"
    r"areas?\s+of\s+(expertise|interest|research)|expertise|interests?|research|"
    r"ara[sş]t[ıi]rma\s+alan(lar)?[ıi]|[cç]al[ıi][sş]ma\s+alan(lar)?[ıi]|"
    r"uzmanl[ıi]k\s+alan(lar)?[ıi])\s*[:：]?\s*$",
    re.IGNORECASE,
)


def registrable(host: str) -> str:
    parts = host.casefold().split(".")
    if len(parts) >= 3 and parts[-2] in {"ac", "edu", "co", "gov", "org"}:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def same_institution(url: str, directory_url: str) -> bool:
    return registrable(urlparse(url).netloc) == registrable(urlparse(directory_url).netloc)


def _content_after(label: Tag) -> list[str]:
    """Etiketten (başlık, dt, strong) sonra gelen içerik: liste öğeleri veya paragraf."""
    chunks: list[str] = []
    if label.name == "dt":
        dd = label.find_next_sibling("dd")
        return [dd.get_text("\n", strip=True)] if dd else []
    node = label
    # strong/b bir paragrafın içindeyse kalan metin aynı paragraftadır.
    if label.name in ("strong", "b", "span") and label.parent is not None:
        rest = clean(label.parent.get_text(" ", strip=True)[len(label.get_text(" ", strip=True)):])
        rest = rest.lstrip(":： -")
        if len(rest) > 3:
            return [rest]
        node = label.parent
    for sib in node.find_next_siblings(limit=4):
        if sib.name and re.match(r"h[1-6]$", sib.name):
            break
        text = sib.get_text("\n", strip=True)
        if not text:
            continue
        if STOP_LABEL_RE.match(text):
            break
        chunks.append(text)
        if sum(len(c) for c in chunks) > 700:
            break
        if sib.name in ("ul", "ol", "p", "div", "dd"):
            break
    return chunks


def extract_profile(html: str) -> dict:
    soup = make_soup(html)
    strip_chrome(soup)
    fields: list[str] = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "dt", "th", "strong", "b", "span", "p", "div"]):
        text = clean(tag.get_text(" ", strip=True))
        if not text or len(text) > 120:
            continue
        if LABEL_ONLY_RE.match(text):
            chunks = _content_after(tag)
            if tag.name == "th":
                td = tag.find_next_sibling("td")
                chunks = [td.get_text("\n", strip=True)] if td else []
            fields = split_fields("\n".join(chunks))
        else:
            m = LABEL_RE.match(text)
            if m and m.group(2) and tag.name in ("p", "div", "span", "dd", "li"):
                fields = split_fields(m.group(2))
        if fields:
            break
    title = None
    h1 = soup.find("h1")
    if h1 is not None:
        for sib in h1.find_all_next(["p", "div", "span", "h2", "h3"], limit=6):
            line = clean(sib.get_text(" ", strip=True))
            if line and len(line) < 140 and looks_like_title(line) and "@" not in line:
                title = line
                break
    return {"fields": fields[:25], "title_raw": title}


def is_enrichable(url: str | None, directory_url: str) -> bool:
    if not url:
        return False
    if not same_institution(url, directory_url):
        return False
    return not fold(url).endswith((".pdf", ".doc", ".docx"))
