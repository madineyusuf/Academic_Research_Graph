"""Üniversite-Alan grafı oluşturma modülü."""

from pathlib import Path
import json
from field_normalizer import normalize_field

from graph import Graph



def clean_fields(academic):
    """Akademisyenin çalışma alanlarını normalize edip tekrarsız küme döndürür."""
    return {
        normalize_field(field)
        for field in academic.get("fields", [])
        if normalize_field(field)
    }


def get_university(academic):
    """Üniversite adını alır ('university' veya 'institution' anahtarını destekler)."""
    uni = academic.get("university") or academic.get("institution") or ""
    return str(uni).strip()


def build_university_field_graph(academics):
    """Üniversite-Alan ağırlıklı yönsüz grafını oluşturur.

    Düğümler: üniversiteler ('university') ve çalışma alanları ('field').
    Kenar ağırlığı: ilgili üniversitede o alanda çalışan akademisyen sayısı.
    """
    graph = Graph()
    for academic in academics:
        university = get_university(academic)
        if not university:
            continue

        graph.add_node(university, "university")
        for field in clean_fields(academic):
            graph.add_node(field, "field")
            graph.increment_edge(university, field)

    return graph


def load_sample_data(data_path=None):
    """Veri setini JSON dosyasından yükler (önce gerçek normalize veriyi, yoksa örnek veriyi okur)."""
    base_dir = Path(__file__).resolve().parent
    if data_path is not None:
        target_path = Path(data_path)
    else:
        normalized_path = (
            base_dir
            / "academic_expertise"
            / "data"
            / "normalized"
            / "normalized_academics.json"
        )
        sample_path = base_dir / "data" / "academics_sample.json"
        target_path = normalized_path if normalized_path.exists() else sample_path

    if not target_path.exists():
        raise FileNotFoundError(f"Veri dosyası bulunamadı: {target_path}")

    with target_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict) and "academics" in data:
        data = data["academics"]

    if not isinstance(data, list) or not data:
        raise ValueError("Veri dosyası boş veya geçersiz biçimde.")

    return data


def clean_fields(academic):
    """Akademisyenin çalışma alanlarını (combined_fields veya fields) normalize edip tekrarsız küme döndürür."""
    raw_fields = academic.get("combined_fields") or academic.get("fields") or []
    cleaned = set()
    for field in raw_fields:
        norm = normalize_field(field)
        if norm:
            cleaned.add(norm)
    return cleaned