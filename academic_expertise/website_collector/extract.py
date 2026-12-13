"""Kayıt metninden unvan, araştırma alanı ve profil linki çıkaran yardımcılar."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from common.textutil import clean, fold, looks_like_title, norm_key

LABEL_RE = re.compile(
    r"^\s*(research\s+(?:interests?|areas?|topics?|focus|themes?|expertise)|"
    r"areas?\s+of\s+(?:expertise|interest|research)|fields?\s+of\s+(?:research|interest)|"
    r"expertise|interests?|research|keywords|"
    r"ara[sş]t[ıi]rma\s+alan(?:lar)?[ıi]|[cç]al[ıi][sş]ma\s+alan(?:lar)?[ıi]|"
    r"uzmanl[ıi]k\s+alan(?:lar)?[ıi]|ilgi\s+alan(?:lar)?[ıi])\s*(?:[:：]\s*(.*)|$)",
    re.IGNORECASE,
)
STOP_LABEL_RE = re.compile(
    r"^\s*(e-?mail|mail|phone|tel|telephone|fax|office|room|address|location|web\s*site|website|"
    r"homepage|home page|web|profile|cv|education|biography|bio|contact|links?|publications|"
    r"selected publications|teaching|courses|google scholar|orcid|e-posta|telefon|ofis|adres|"
    r"eğitim|egitim|yayınlar|yayinlar|i̇ş deneyimi|iş deneyimi|is deneyimi|deneyim|experience)\b\s*[:：]?",
    re.IGNORECASE,
)
CONTACT_RE = re.compile(
    r"(@|\[at\]|\(at\)|https?://|www\.|^\+?\d[\d\s().-]{5,}$|^(tel|phone|fax|office|room|ext)\b)",
    re.IGNORECASE,
)
NOISE_PREFIX_RE = re.compile(r"^(homepage|home page|website|web site|web page|profile|personal page)\s+", re.I)
NOISE_LINES = {
    "website", "web site", "homepage", "home page", "profile", "view profile", "cv", "email",
    "e-mail", "contact", "more", "read more", "google scholar", "personal website", "lab website",
    "group website", "cornell tech profile", "twitter", "linkedin", "x", "mail", "profil", "web",
    "--", "-", "n/a", "none", "back to top", "top", "»", "›",
}
SOCIAL_HOSTS = ("facebook.com", "linkedin.com", "twitter.com", "x.com", "instagram.com",
                "youtube.com", "google.com", "scholar.google", "orcid.org", "researchgate.net",
                "github.com", "bsky.app")


def split_fields(text: str) -> list[str]:
    """'A, B; C | D' -> ['A','B','C','D'] (temiz, tekrarsız, aşırı uzun cümleler elenir)."""
    result: list[str] = []
    seen: set[str] = set()
    for part in re.split(r"[,;|•·\n]+|\s+[-–]\s+(?=[A-ZÇĞİÖŞÜ])", clean(text) if "\n" not in text else text):
        item = clean(part).strip(" .:-–*")
        item = re.sub(r"^(and|or|ve|ile|including|such as)\s+", "", item, flags=re.I)
        item = NOISE_PREFIX_RE.sub("", item)
        item = item.strip(" .:-–*")
        if not item or fold(item) in NOISE_LINES:
            continue
        words = item.split()
        if len(words) > 10 or len(item) > 90 or CONTACT_RE.search(item):
            continue
        key = norm_key(item)
        if len(key) > 1 and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def record_lines(nodes) -> list[str]:
    lines: list[str] = []
    for node in nodes:
        text = node.get_text("\n", strip=True) if hasattr(node, "get_text") else str(node)
        for line in text.split("\n"):
            line = clean(line)
            if line:
                lines.append(line)
    return lines


def labeled_fields(lines: list[str], name: str) -> list[str]:
    """'Research interests: X, Y' veya etiketi takip eden satırlar."""
    name_key = norm_key(name)
    for index, line in enumerate(lines):
        match = LABEL_RE.match(line)
        if not match:
            continue
        inline = clean(match.group(2) or "")
        collected: list[str] = [inline] if inline else []
        if not inline:
            for nxt in lines[index + 1: index + 12]:
                if LABEL_RE.match(nxt) or STOP_LABEL_RE.match(nxt) or norm_key(nxt) == name_key:
                    break
                collected.append(nxt)
        fields = split_fields("\n".join(collected))
        if fields:
            return fields
    return []


def remainder_fields(lines: list[str], name: str, title: str | None, strip_regex: str | None) -> list[str]:
    """Etiket yoksa: isim, unvan ve iletişim satırları dışındaki kısa listeyi alan olarak yorumla."""
    name_key = norm_key(name)
    title_key = norm_key(title or "")
    kept: list[str] = []
    for line in lines:
        key = norm_key(line)
        if not key or key == name_key or (title_key and key == title_key):
            continue
        if name_key and name_key in key and len(key) <= len(name_key) + 40:
            continue  # "Prof. Dr. Ad Soyad" satırı
        if fold(line) in NOISE_LINES or CONTACT_RE.search(line) or STOP_LABEL_RE.match(line):
            continue
        if looks_like_title(line) and len(line.split()) <= 14 and "," not in line and ";" not in line:
            continue
        if len(line.split()) > 60:
            continue
        kept.append(line)
    text = "\n".join(kept)
    if strip_regex:
        text = "\n".join(re.sub(strip_regex, "", ln, count=1) for ln in text.split("\n"))
    return split_fields(text)


ROLE_PREFIX_RE = re.compile(r"^\s*(role|position|title|job title|unvan|unvanı|görev|gorev|kadro)\s*[:：]\s*", re.I)
NAME_PREFIX_RE = re.compile(r"^\s*(name|ad soyad|isim)\s*[:：]", re.I)


def title_from_lines(lines: list[str], name: str) -> str | None:
    name_key = norm_key(name)
    for raw_line in lines[:8]:
        if NAME_PREFIX_RE.match(raw_line):
            continue
        line = ROLE_PREFIX_RE.sub("", raw_line)
        key = norm_key(line)
        if key == name_key:
            continue
        if name_key and key.startswith(name_key):
            rest = clean(line[len(name):]) if line.lower().startswith(name.lower()) else ""
            if rest and looks_like_title(rest):
                return rest.strip(" ,-–|()")
            continue
        if CONTACT_RE.search(line) or LABEL_RE.match(line):
            continue
        if looks_like_title(line) and len(line) <= 160:
            return line.strip(" ,-–|()")
    return None


def is_profile_href(href: str, base_url: str) -> bool:
    if not href or href.startswith(("mailto:", "tel:", "javascript:", "#")) or "@" in href:  # "mailto:" yazılmamış e-posta linkleri
        return False
    absolute = urljoin(base_url, href)
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.netloc.casefold()
    if any(host == s or host.endswith("." + s) or s in host for s in SOCIAL_HOSTS):
        return False
    if parsed.path.lower().endswith((".pdf", ".jpg", ".jpeg", ".png", ".gif", ".doc", ".docx")):
        return False
    if absolute.split("#")[0].rstrip("/") == base_url.split("#")[0].rstrip("/"):
        return False
    # Cornell'de görülen bozuk link: profil yolunun içine gömülü başka bir URL
    if "http" in parsed.path or "http" in parsed.query and "google" in parsed.query:
        return False
    return True


def profile_link(nodes, name: str, base_url: str) -> str | None:
    anchors = []
    for node in nodes:
        if getattr(node, "name", None) == "a":
            anchors.append(node)
        if hasattr(node, "find_all"):
            anchors.extend(node.find_all("a", href=True))
    name_key = norm_key(name)
    fallback = None
    for a in anchors:
        href = clean(a.get("href"))
        if not is_profile_href(href, base_url):
            continue
        absolute = urljoin(base_url, href)
        text_key = norm_key(a.get_text(" ", strip=True))
        if text_key and name_key and (name_key in text_key or text_key in name_key and len(text_key) > 4):
            return absolute
        if fallback is None:
            fallback = absolute
    return fallback
