"""ODTÜ CENG faculty directory ayrıştırıcısı.

ZIP'teki çalışan pilot koddaki `parse_metu` mantığı birebir korunmuştur; yalnızca çıktı,
çok üniversiteli toplayıcının ortak ara formatına (name/title_raw/fields/profile_url)
uyarlanmıştır.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag

from common.textutil import clean, norm_key


def _norm(value):
    import unicodedata
    value = unicodedata.normalize("NFKD", clean(value))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", value.casefold())).strip()


def split_fields(text):
    """Pilot koddaki split_fields (değiştirilmeden)."""
    result, seen = [], set()
    for part in re.split(r"[,;|•\n]+", clean(text)):
        item = clean(part).strip(" .:-")
        key = _norm(item)
        if len(key) > 1 and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _title_name(heading: str):
    patterns = [
        r"^(Assoc(?:iate)?\.?\s+Prof\.?\s*(?:Dr\.?)?)\s+",
        r"^(Asst\.?\s+Prof\.?\s*(?:Dr\.?)?)\s+",
        r"^(Prof\.?\s*(?:Dr\.?)?)\s+",
        r"^(Dr\.?)\s+",
    ]
    for pattern in patterns:
        m = re.match(pattern, heading, flags=re.I)
        if m:
            return clean(m.group(1)), clean(heading[m.end():])
    return None, clean(heading)


def _academic_heading(tag) -> bool:
    if not isinstance(tag, Tag) or tag.name not in {"h2", "h3", "h4", "h5", "h6"}:
        return False
    text = clean(tag.get_text(" ", strip=True)).casefold()
    return text.startswith(("prof.", "prof ", "assoc.", "associate ", "asst.", "assistant ", "dr."))


def parse_metu(html: str, directory_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    headings = [x for x in soup.find_all(["h2", "h3", "h4", "h5", "h6"]) if _academic_heading(x)]
    people = []
    for heading in headings:
        title, name = _title_name(clean(heading.get_text(" ", strip=True)))
        profile_url = None
        after_profile = []
        profile_seen = False
        for node in heading.next_elements:
            if _academic_heading(node):
                break
            if isinstance(node, Tag) and node.name == "a":
                href = clean(node.get("href"))
                absolute = urljoin(directory_url, href)
                host = urlparse(absolute).netloc.casefold()
                if href and host and host not in {"facebook.com", "www.facebook.com",
                                                  "linkedin.com", "www.linkedin.com"}:
                    if profile_url is None and absolute.rstrip("/") != directory_url.rstrip("/"):
                        profile_url = absolute
                        profile_seen = True
                continue
            if isinstance(node, str) and profile_seen:
                txt = clean(node)
                if txt:
                    after_profile.append(txt)
        fields_text = " ".join(after_profile)
        fields_text = re.sub(r"\b(?:email|e-mail|phone|fax|office)\b[^,;]*", " ", fields_text, flags=re.I)
        people.append({
            "name": name,
            "title_raw": title,
            "fields": split_fields(fields_text),
            "profile_url": profile_url,
        })
    unique = {}
    for person in people:
        key = norm_key(person["name"])
        if key and key not in unique:
            unique[key] = person
    return list(unique.values())
