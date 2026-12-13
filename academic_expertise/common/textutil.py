"""Toplayıcı ve normalizasyon modüllerinin ortak kullandığı metin yardımcıları.

- Türkçe karakterleri (ı, İ, ş, ğ, ç, ö, ü) güvenli biçimde ASCII'ye katlar.
- İsimden akademik unvanı ayırır (Prof. Dr., Doç. Dr., Assoc. Prof., Dr Öğr. Üyesi ...).
- Ham unvanı karşılaştırılabilir bir İngilizce unvana çevirir.
- Bir metnin kişi adına benzeyip benzemediğini sezgisel olarak kontrol eder.
"""
from __future__ import annotations

import re
import unicodedata

_TR_MAP = str.maketrans({
    "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
    "ç": "c", "Ç": "c", "ö": "o", "Ö": "o", "ü": "u", "Ü": "u",
    "â": "a", "Â": "a", "î": "i", "Î": "i", "û": "u", "Û": "u",
    "ß": "ss", "ø": "o", "Ø": "o", "æ": "ae", "Æ": "ae", "ł": "l", "Ł": "l",
    "đ": "d", "Đ": "d", "’": "'", "‘": "'", "–": "-", "—": "-",
})


def clean(value) -> str:
    """Boşlukları sadeleştirir; None -> ''."""
    text = str(value or "").replace("\xa0", " ").replace("​", "")
    return " ".join(text.split()).strip()


def fold(value) -> str:
    """Büyük/küçük harf ve aksan/Türkçe karakter farklarını yok eder."""
    text = clean(value).translate(_TR_MAP)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.casefold()


def norm_key(value) -> str:
    """Harf/rakam dışındaki her şeyi boşluğa çevirip katlanmış anahtar üretir."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", fold(value)).split())


# --------------------------------------------------------------------------
# Unvanlar
# --------------------------------------------------------------------------
# Sıra önemli: uzun/özel kalıplar önce gelir.
_TITLE_PREFIX_PATTERNS = [
    r"prof(?:essor)?\.?\s*dr\.?",
    r"do[cç]\.?\s*dr\.?",
    r"dr\.?\s*[öo][gğ]r\.?\s*[üu]yesi",
    r"yrd\.?\s*do[cç]\.?\s*dr\.?",
    r"[öo][gğ]r\.?\s*g[öo]r\.?\s*(?:dr\.?)?",
    r"ar[sş]\.?\s*g[öo]r\.?\s*(?:dr\.?)?",
    r"assoc(?:iate)?\.?\s*prof(?:essor)?\.?\s*(?:dr\.?)?",
    r"ass?ist(?:ant)?\.?\s*prof(?:essor)?\.?\s*(?:dr\.?)?",
    r"asst\.?\s*prof(?:essor)?\.?\s*(?:dr\.?)?",
    r"res(?:earch)?\.?\s*ass(?:ist|t)?(?:ant)?\.?",
    r"emeritus\s+prof(?:essor)?\.?",
    r"prof(?:essor)?\.?",
    r"dr\.?",
    r"mrs\.?", r"mr\.?", r"ms\.?", r"miss", r"sir", r"dame",
]
_TITLE_PREFIX_RE = re.compile(
    r"^\s*((?:(?:" + "|".join(_TITLE_PREFIX_PATTERNS) + r")(?=[\s.,]|$)[\s.,]*)+)",
    re.IGNORECASE,
)

_TITLE_WORDS_RE = re.compile(
    r"\b(professor|prof\.?|lecturer|reader|instructor|fellow|chair|dean|director|"
    r"emerit(?:us|a)|teaching|scientist|researcher|research\s+associate|"
    r"[öo][gğ]retim|do[cç]ent|do[cç]\.|ara[sş]t[ıi]rma\s+g[öo]revlisi|ar[sş]\.\s*g[öo]r)\b",
    re.IGNORECASE,
)

_NAME_SUFFIX_RE = re.compile(
    r"(\s*[,(]\s*(ph\.?\s*d\.?|d\.?\s*phil\.?|frs|freng|fba|obe|cbe|mbe|frse|emerit(?:us|a)|"
    r"on leave|retired|honorary)\s*\)?)+\s*$",
    re.IGNORECASE,
)


def split_title_name(text: str) -> tuple[str | None, str]:
    """'Prof. Dr. Ahmet Oğuz Akyüz' -> ('Prof. Dr.', 'Ahmet Oğuz Akyüz')."""
    text = clean(text)
    match = _TITLE_PREFIX_RE.match(text)
    title = None
    if match and match.end() < len(text):
        title = clean(match.group(1)).rstrip(",")
        text = clean(text[match.end():])
    text = clean(_NAME_SUFFIX_RE.sub("", text))
    return title, text


def strip_trailing_title(text: str) -> tuple[str, str | None]:
    """'Selim Aksoy Professor' -> ('Selim Aksoy', 'Professor')."""
    text = clean(text)
    m = re.search(
        r"\s+((?:(?:assistant|associate|full|visiting|adjunct|emeritus|senior|principal|"
        r"distinguished|research|teaching|clinical)\s+)*(?:professor|lecturer|instructor|"
        r"reader|fellow)(?:\s+of\s+teaching)?(?:\s+emeritus)?)\s*$",
        text,
        flags=re.IGNORECASE,
    )
    if m:
        return clean(text[: m.start()]), clean(m.group(1))
    return text, None


def canonical_title(raw: str | None) -> str | None:
    """Ham unvanı karşılaştırılabilir İngilizce unvana çevirir; tanınmazsa temizlenmiş hali döner."""
    raw = clean(raw)
    if not raw:
        return None
    k = norm_key(raw)
    words = set(k.split())
    has = lambda *ws: any(w in words for w in ws)  # noqa: E731
    phrase = lambda p: re.search(r"\b" + p + r"\b", k) is not None  # noqa: E731

    professorish = has("professor", "prof") or phrase("doc dr") or has("docent")
    if has("emeritus", "emerita"):
        return "Professor Emeritus" if professorish else "Emeritus"
    if (phrase("dr ogr uyesi") or phrase("yrd doc") or phrase("assistant professor")
            or phrase("asst prof") or phrase("assist prof") or phrase("assistant prof")
            or (has("assistant") and has("professor"))):
        return "Assistant Professor"
    if (phrase("assoc prof") or phrase("associate professor") or phrase("doc dr")
            or has("docent") or (has("associate") and has("professor"))):
        return "Associate Professor"
    if professorish:
        return "Professor"
    if phrase("senior lecturer"):
        return "Senior Lecturer"
    if phrase("principal lecturer"):
        return "Principal Lecturer"
    if has("reader"):
        return "Reader"
    if phrase("ars gor") or phrase("research assistant") or phrase("res asst"):
        return "Research Assistant"
    if phrase("ogr gor") or has("lecturer"):
        return "Lecturer"
    if phrase("teaching fellow"):
        return "Teaching Fellow"
    if phrase("research fellow"):
        return "Research Fellow"
    if has("instructor"):
        return "Instructor"
    if k in {"dr", "doctor"}:
        return "Dr."
    return raw


ACADEMIC_TITLES = {
    "Professor", "Associate Professor", "Assistant Professor", "Professor Emeritus",
    "Reader", "Senior Lecturer", "Principal Lecturer", "Lecturer", "Teaching Fellow",
    "Instructor", "Dr.",
}
_NON_ACADEMIC_RE = re.compile(
    r"(student|phd candidate|doctoral researcher|administrat|manager|secretary|officer|"
    r"coordinator|technician|assistant to|support|postdoc|post-doc|post doctoral|postdoctoral|"
    r"research associate|research assistant|research fellow|research staff|teaching assistant|"
    r"visiting researcher|ara[sş]t[ıi]rma g[öo]revlisi|\bar[sş]\.?\s*g[öo]r|intern\b|"
    r"\bphd\b|\bmsc\b|apprentice|receptionist|advisor to|honorary|specialist|technical)",
    re.IGNORECASE,
)


def is_non_academic_title(raw: str | None) -> bool:
    """Unvan açıkça öğrenci / idari personel / araştırma görevlisi / postdoc mu?

    Unvanı olmayan veya belirsiz olan ("Head of ... Group") kayıtlar elenmez; yalnızca
    açıkça öğretim üyesi olmayanlar elenir.
    """
    if not raw:
        return False
    canon = canonical_title(raw)
    if canon == "Research Assistant":
        return True
    if canon in ACADEMIC_TITLES and canon != "Dr.":
        # "Assistant Professor" gibi unvanlar 'assistant' kelimesine rağmen akademiktir.
        return bool(re.search(r"(student|phd candidate)", raw, re.I))
    return bool(_NON_ACADEMIC_RE.search(raw))


def looks_like_title(text: str) -> bool:
    return bool(_TITLE_WORDS_RE.search(text or "")) and len(clean(text)) <= 160


# --------------------------------------------------------------------------
# İsim sezgileri
# --------------------------------------------------------------------------
_PARTICLES = {
    "van", "von", "de", "der", "den", "da", "di", "du", "la", "le", "del", "della",
    "dos", "das", "bin", "binti", "al", "el", "ter", "ten", "st", "y", "e", "mac", "ibn",
}
_NOT_NAME_WORDS = set("""
department university universitesi computer computing science sciences engineering research faculty
staff people home news events event contact about profile profiles website web site email e-mail mail office
phone tel fax lab labs laboratory group groups center centre institute school menu search filter load more
next previous prev back top directory program programs programme programmes admissions students student
undergraduate graduate postgraduate courses course teaching professor professors lecturer lecturers reader fellow
fellows assistant associate emeritus director head chair dean member members academic academics all view read show
learn apply alumni publications projects project seminar seminars overview introduction welcome skip content main
navigation cookie cookies privacy accessibility policy terms copyright login sign english turkce bolum bilgisayar
muhendisligi akademik kadro personel ogretim uyeleri uyesi iletisim duyurular haberler anasayfa linkedin twitter
facebook instagram youtube intelligence learning machine systems system data theory security networks network
artificial vision graphics software hardware robotics quantum algorithms algorithm language languages information
digital human interaction mathematics mathematical statistics physics biology the and of for in on at to with by an
page pages office hours location room building campus visit giving donate jobs careers vacancies list index
honorary visiting adjunct affiliated affiliate secondary primary emeriti former current full time part
alphabetical surname first last name role position title expertise interests area areas topics
key contacts contacts administration administrative professional services support technical cv homepage
fakulte fakultesi bolumu anabilim dali enstitusu mudurlugu merkezi laboratuvari baskani yardimcisi
koordinatoru sekreterligi elektrik elektronik muhendislik arastirma alanlari alanlari ofis telefon eposta adres
""".split())

_NAME_TOKEN_RE = re.compile(r"^[^\W\d_][\w'’\-.]*$", re.UNICODE)


def looks_like_name(text: str) -> bool:
    # Takma ad parantezlerini/tırnaklarını yok say: 'Animashree (Anima) Anandkumar'
    text = clean(re.sub(r'\([^)]{1,25}\)|"[^"]{1,25}"|“[^”]{1,25}”', " ", clean(text)))
    if not text or len(text) > 60 or any(ch.isdigit() for ch in text):
        return False
    if "@" in text or "http" in text.lower() or "|" in text or ":" in text:
        return False
    tokens = text.replace(",", " ").split()
    if not 2 <= len(tokens) <= 6:
        return False
    capitalised = 0
    for token in tokens:
        if not _NAME_TOKEN_RE.match(token):
            return False
        bare = token.strip(".'’-")
        if not bare:
            return False
        folded = fold(bare)
        if folded in _NOT_NAME_WORDS:
            return False
        if bare[0].isupper():
            capitalised += 1
        elif folded not in _PARTICLES:
            return False
    return capitalised >= 2
