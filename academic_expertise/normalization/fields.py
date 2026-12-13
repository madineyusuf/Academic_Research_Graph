"""Araştırma alanlarını karşılaştırılabilir hale getirme ve eş anlamlıları birleştirme.

Adımlar:
1. Temizlik: boşluk, büyük/küçük harf, aksan/Türkçe karakter, noktalama, '&' -> 'and'.
2. Parantez içi kısaltmalar atılır: 'Artificial Intelligence (AI)' -> 'artificial intelligence'.
3. İngiliz/Amerikan yazımı eşitlenir: optimisation -> optimization, modelling -> modeling.
4. Basit tekil/çoğul eşitleme: 'networks' -> 'network' (anahtar düzeyinde).
5. Eş anlamlı sözlüğü (İngilizce + Türkçe + yaygın kısaltmalar) ile kanonik etikete eşleme.
6. Sözlükte olmayan alanlar için yazım farkı toleransı (difflib oranı >= 0.92).
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from common.textutil import clean, fold

# Kanonik etiket -> varyantlar. Varyantlar normalize anahtar düzeyinde karşılaştırılır.
SYNONYMS: dict[str, list[str]] = {
    "Artificial Intelligence": ["ai", "artificial intelligence", "yapay zeka", "yapay zeka sistemleri"],
    "Machine Learning": ["ml", "machine learning", "makine ogrenmesi", "makine ogrenme", "makine ogrenimi",
                         "statistical machine learning"],
    "Deep Learning": ["dl", "deep learning", "derin ogrenme", "deep neural networks", "deep neural network"],
    "Reinforcement Learning": ["rl", "reinforcement learning", "pekistirmeli ogrenme"],
    "Computer Vision": ["cv", "computer vision", "vision", "bilgisayarla goru", "bilgisayarli goru",
                        "machine vision", "visual computing"],
    "Image Processing": ["image processing", "goruntu isleme", "imaging"],
    "Pattern Recognition": ["pattern recognition", "oruntu tanima", "statistical pattern recognition"],
    "Natural Language Processing": ["nlp", "natural language processing", "dogal dil isleme",
                                    "computational linguistic", "language technology", "text mining and nlp"],
    "Information Retrieval": ["ir", "information retrieval", "bilgi erisimi", "web search"],
    "Data Mining": ["data mining", "veri madenciligi"],
    "Data Science": ["data science", "veri bilimi"],
    "Big Data": ["big data", "buyuk veri", "big data analytic"],
    "Database Systems": ["database", "database system", "databases", "data management", "veritabani",
                         "veritabani sistemleri", "veri tabani sistemleri", "data base system"],
    "Computer Graphics": ["graphics", "computer graphics", "bilgisayar grafigi", "bilgisayar grafikleri"],
    "Human-Computer Interaction": ["hci", "human computer interaction", "human-computer interaction",
                                   "insan bilgisayar etkilesimi", "human computer system", "chi"],
    "Robotics": ["robotics", "robotic", "robotik", "robot"],
    "Computer Networks": ["networking", "computer network", "network", "bilgisayar aglari",
                          "networked system", "computer communication"],
    "Distributed Systems": ["distributed system", "dagitik sistemler", "dagitilmis sistemler",
                            "dagitik sistem"],
    "Operating Systems": ["operating system", "isletim sistemleri"],
    "Parallel Computing": ["parallel computing", "parallel processing", "paralel hesaplama",
                           "paralel bilgi islem", "paralel programlama", "parallel programming"],
    "High-Performance Computing": ["hpc", "high performance computing", "high-performance computing",
                                   "yuksek basarimli hesaplama", "supercomputing"],
    "Cloud Computing": ["cloud computing", "bulut bilisim", "cloud"],
    "Cybersecurity": ["security", "computer security", "cyber security", "cybersecurity", "siber guvenlik",
                      "systems security"],
    "Information Security": ["information security", "bilgi guvenligi"],
    "Cryptography": ["cryptography", "kriptografi", "kriptoloji", "cryptology"],
    "Privacy": ["privacy", "mahremiyet", "data privacy"],
    "Software Engineering": ["software engineering", "yazilim muhendisligi", "se"],
    "Programming Languages": ["programming language", "programming languages", "pl", "programlama dilleri"],
    "Formal Methods": ["formal methods", "formal method", "bicimsel yontemler", "formal verification"],
    "Theory of Computation": ["theory of computing", "theory of computation", "theoretical computer science",
                              "theory", "hesaplama kurami", "tcs", "computational theory"],
    "Algorithms": ["algorithms", "algorithm", "algoritmalar", "algorithm design", "design and analysis of algorithms"],
    "Computational Complexity": ["complexity theory", "computational complexity", "complexity"],
    "Computer Architecture": ["computer architecture", "architecture", "bilgisayar mimarisi"],
    "Embedded Systems": ["embedded systems", "embedded system", "gomulu sistemler"],
    "Internet of Things": ["iot", "internet of things", "nesnelerin interneti"],
    "Wireless Networks": ["wireless networks", "wireless network", "kablosuz aglar", "wireless communication"],
    "Bioinformatics": ["bioinformatics", "biyoinformatik", "bio informatics"],
    "Computational Biology": ["computational biology", "hesaplamali biyoloji"],
    "Quantum Computing": ["quantum computing", "quantum computation", "kuantum hesaplama", "quantum information"],
    "Signal Processing": ["signal processing", "sinyal isleme", "isaret isleme"],
    "Optimization": ["optimization", "optimizasyon", "eniyileme", "mathematical optimization"],
    "Semantic Web": ["semantic web", "anlamsal web"],
    "Multi-Agent Systems": ["multi agent system", "multiagent system", "multi-agent systems", "agent system",
                            "cok etmenli sistemler"],
    "Visualization": ["visualization", "visualisation", "gorsellestirme", "data visualization"],
    "Speech Processing": ["speech processing", "speech recognition", "konusma tanima", "konusma isleme"],
    "Computational Geometry": ["computational geometry", "hesaplamali geometri"],
    "Game Theory": ["game theory", "oyun kurami", "algorithmic game theory"],
    "Software Testing": ["software testing", "yazilim testi"],
    "Medical Image Analysis": ["medical image analysis", "medical imaging", "tibbi goruntu analizi",
                               "tibbi goruntu isleme"],
    "Edge Computing": ["edge computing", "uc bilisim"],
    "Blockchain": ["blockchain", "blok zinciri"],
    "Logic in Computer Science": ["logic", "logic in computer science", "mantik"],
    "Computer Science Education": ["computer science education", "cs education", "computing education"],
}

_SPELLING = [
    (r"isation\b", "ization"), (r"ise\b", "ize"), (r"yse\b", "yze"), (r"modelling", "modeling"),
    (r"visualis", "visualiz"), (r"behaviour", "behavior"), (r"centre", "center"),
    (r"\bparalel\b", "parallel"),
]
_KEEP_S = ("ss", "is", "us", "ics", "sis")


def _singular(word: str) -> str:
    if len(word) > 3 and word.endswith("s") and not word.endswith(_KEEP_S):
        if word.endswith("ies") and len(word) > 4:
            return word[:-3] + "y"
        return word[:-1]
    return word


def field_key(value: str) -> str:
    """Karşılaştırma anahtarı. Görüntülenecek metni değiştirmez."""
    text = clean(value)
    text = re.sub(r"\s*\((?:[A-Za-z]{1,6}|[A-Z0-9+&/ -]{1,12})\)\s*", " ", text)  # (AI), (CIR)
    text = fold(text).replace("&", " and ").replace("+", " and ")
    text = re.sub(r"[-_/]", " ", text)
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    for pat, rep in _SPELLING:
        text = re.sub(pat, rep, text)
    words = [_singular(w) for w in text.split()]
    return " ".join(words)


_LOOKUP: dict[str, str] = {}
for _label, _variants in SYNONYMS.items():
    for _variant in _variants + [_label]:
        _LOOKUP[field_key(_variant)] = _label


_SMALL = {"and", "or", "of", "in", "for", "the", "to", "with", "on", "at", "by", "a", "an", "via"}

# Web sayfalarındaki iletişim/menü/footer metinlerinin çalışma alanı olarak
# kaydedilmesini önleyen son güvenlik katmanı. "Proof Assistants" gibi gerçek
# araştırma alanları korunur; yalnızca tek başına gürültü olan değerler elenir.
_FIELD_NOISE_EXACT = {
    "assistants",
    "olivia chen",
    "carlyn chinen",
    "ivan ortega",
    "695 soda",
    "465a soda soda",
}
_CONTACT_OR_NOISE_RE = re.compile(
    r"(?:@|https?://|www\.|\(\s*\d{3}\s*\)\s*\d{3}[-. ]\d{4}|"
    r"\b(?:education info|current unit|phone|telephone|tel|fax|office|room|"
    r"address|location|contact|soda)\b)",
    re.IGNORECASE,
)


def is_valid_field(value: str) -> bool:
    """Bir değerin araştırma alanı olarak güvenle tutulup tutulamayacağını döndürür."""
    text = clean(value)
    if not text or text.casefold() in _FIELD_NOISE_EXACT:
        return False
    return _CONTACT_OR_NOISE_RE.search(text) is None


def display_label(value: str) -> str:
    """Kanonik eşleşme yoksa okunabilir 'Title Case' etiketi üretir (kısaltmaları korur)."""
    words = clean(value).split()
    out = []
    for i, w in enumerate(words):
        if any(ch.isupper() for ch in w[1:]) or (w.isupper() and len(w) <= 6):
            out.append(w)  # GPU, HCI, iOS, DeepMind
        elif i > 0 and w.casefold() in _SMALL:
            out.append(w.casefold())
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def canonicalize(value: str) -> tuple[str, str]:
    """(karşılaştırma_anahtarı, görüntü_etiketi). Eş anlamlılar aynı anahtara düşer."""
    key = field_key(value)
    if not key:
        return "", ""
    label = _LOOKUP.get(key)
    if label:
        return field_key(label), label
    return key, display_label(clean(re.sub(r"\s*\([^)]{1,12}\)\s*$", "", clean(value))))


def similar(a: str, b: str, threshold: float = 0.92) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 6:
        return False
    return SequenceMatcher(None, a, b).ratio() >= threshold


def dedupe_source(fields: list[str]) -> list[str]:
    """Kaynağın kendi listesini korur; yalnız boşluk temizliği ve birebir tekrar kaldırma yapar."""
    seen, result = set(), []
    for f in fields or []:
        text = clean(f)
        k = fold(text)
        if is_valid_field(text) and k not in seen:
            seen.add(k)
            result.append(text)
    return result


def combine(*sources: list[str]) -> tuple[list[str], list[dict]]:
    """Kaynakları sırayla birleştirir; eş anlamlı ve yazım varyantlarını tek etikette toplar.

    Dönüş: (combined_fields, birleştirme_günlüğü)
    """
    combined: list[tuple[str, str]] = []  # (key, label)
    merges: list[dict] = []
    for source in sources:
        for raw in source or []:
            key, label = canonicalize(raw)
            if not key:
                continue
            hit = next((i for i, (k, _) in enumerate(combined) if similar(k, key)), None)
            if hit is None:
                combined.append((key, label))
            elif clean(raw) != combined[hit][1]:
                merges.append({"value": clean(raw), "merged_into": combined[hit][1]})
    return [label for _, label in combined], merges


def overlap(a: list[str], b: list[str]) -> list[str]:
    keys_a = {canonicalize(x)[0]: canonicalize(x)[1] for x in a or []}
    keys_b = [canonicalize(x)[0] for x in b or []]
    shared = []
    for ka, label in keys_a.items():
        if ka and any(similar(ka, kb) for kb in keys_b):
            shared.append(label)
    return shared
