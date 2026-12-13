"""Üniversite odaklı analizler, nadir alanlar ve danışman önerisi modülü."""
import networkx as nx
from itertools import combinations

from academic_algorithms import jaccard_similarity
from university_graph import (
    build_university_field_graph,
    clean_fields,
    get_university,
    load_sample_data,
)


def top_fields_per_university(academics, university=None, limit=5):
    """Her üniversite (veya seçilen tek üniversite) için en güçlü alanları döndürür."""
    graph = build_university_field_graph(academics)
    universities = [
        node for node, kind in graph.node_types.items() if kind == "university"
    ]

    if university is not None:
        wanted = university.strip().casefold()
        matched = next(
            (uni for uni in universities if uni.casefold() == wanted), None
        )
        if matched is None:
            raise KeyError(f"Üniversite bulunamadı: {university}")
        universities = [matched]

    result = {}
    for uni in sorted(universities):
        fields = sorted(
            graph.neighbors(uni).items(),
            key=lambda item: (-item[1], item[0]),
        )
        result[uni] = [(field, int(count)) for field, count in fields[:limit]]
    return result


def similar_university_pairs(academics, limit=5):
    """Alan profili birbirine en çok benzeyen üniversite çiftlerini (Jaccard) döndürür."""
    graph = build_university_field_graph(academics)
    uni_fields = {
        node: set(graph.neighbors(node).keys())
        for node, kind in graph.node_types.items()
        if kind == "university"
    }

    pairs = []
    for uni_a, uni_b in combinations(sorted(uni_fields), 2):
        score = jaccard_similarity(uni_fields[uni_a], uni_fields[uni_b])
        if score > 0:
            pairs.append((uni_a, uni_b, score))

    pairs.sort(key=lambda item: (-item[2], item[0], item[1]))
    return pairs if limit is None else pairs[:limit]


def cross_university_collaborations(academics, limit=5):
    """Farklı üniversitelerde çalışan en benzer akademisyen çiftlerini önerir."""
    records = [
        (
            str(academic["name"]).strip(),
            get_university(academic),
            clean_fields(academic),
        )
        for academic in academics
    ]

    pairs = []
    for (name_a, uni_a, fields_a), (name_b, uni_b, fields_b) in combinations(
        records, 2
    ):
        if uni_a.casefold() == uni_b.casefold():
            continue
        score = jaccard_similarity(fields_a, fields_b)
        if score > 0:
            pairs.append((name_a, uni_a, name_b, uni_b, score))

    pairs.sort(key=lambda item: (-item[4], item[0], item[2]))
    return pairs if limit is None else pairs[:limit]


def rare_fields(academics, max_universities=2):
    """Yalnızca 1 veya 2 üniversitede çalışılan nadir alanları döndürür."""
    graph = build_university_field_graph(academics)
    result = []
    for node, kind in graph.node_types.items():
        if kind == "field":
            unis = sorted(graph.neighbors(node).keys())
            if 1 <= len(unis) <= max_universities:
                result.append((node, len(unis), unis))

    result.sort(key=lambda item: (item[1], item[0]))
    return result


def recommend_advisors(academics, interests, university=None, limit=5):
    """Kullanıcının ilgi alanlarına göre en uygun danışmanları sıralar."""
    wanted_fields = {
        str(field).strip().casefold()
        for field in interests
        if str(field).strip()
    }
    if not wanted_fields:
        return []

    uni_filter = university.strip().casefold() if university else None
    scores = []
    for academic in academics:
        uni = get_university(academic)
        if uni_filter and uni.casefold() != uni_filter:
            continue

        acad_fields = {f.casefold() for f in clean_fields(academic)}
        score = jaccard_similarity(wanted_fields, acad_fields)
        if score > 0:
            scores.append((str(academic["name"]).strip(), uni, score))

    scores.sort(key=lambda item: (-item[2], item[0]))
    return scores if limit is None else scores[:limit]


def detect_research_communities(academics, min_similarity=0.1, min_size=3):
    """Akademisyenler arasında araştırma topluluklarını tespit eder."""
    from academic_algorithms import build_academic_similarity_graph
    from visualization import to_networkx

    sim_graph = build_academic_similarity_graph(academics, minimum_similarity=min_similarity)
    nx_graph = to_networkx(sim_graph)
    if nx_graph.number_of_edges() == 0:
        return []

    uni_map = {str(a["name"]).strip(): get_university(a) for a in academics}
    country_map = {
        str(a["name"]).strip(): str(a.get("country", "")).strip()
        for a in academics
    }

    communities = nx.community.greedy_modularity_communities(nx_graph, weight="weight")
    results = []

    for idx, members in enumerate(communities, start=1):
        if len(members) < min_size:
            continue

        member_list = sorted(members)
        universities = sorted({uni_map.get(m, "") for m in member_list if uni_map.get(m)})
        countries = sorted({country_map.get(m, "") for m in member_list if country_map.get(m)})

        field_counts = {}
        for acad in academics:
            if str(acad["name"]).strip() in members:
                for f in clean_fields(acad):
                    field_counts[f] = field_counts.get(f, 0) + 1

        top_fields = [
            f for f, _ in sorted(field_counts.items(), key=lambda x: (-x[1], x[0]))[:3]
        ]

        results.append(
            {
                "community_id": idx,
                "size": len(member_list),
                "university_count": len(universities),
                "country_count": len(countries),
                "is_cross_university": len(universities) > 1,
                "top_fields": top_fields,
                "sample_members": member_list[:5],
            }
        )

    results.sort(key=lambda item: item["size"], reverse=True)
    return results


if __name__ == "__main__":
    sample_data = load_sample_data()
    print("1) En güçlü alanlar:", top_fields_per_university(sample_data, limit=3))
    print("2) Benzer üniversiteler:", similar_university_pairs(sample_data, limit=3))
    print("3) İşbirliği önerileri:", cross_university_collaborations(sample_data, limit=3))
    print("4) Nadir alanlar (<=2 üni):", rare_fields(sample_data))
    print(
        "5) Danışman önerisi:",
        recommend_advisors(sample_data, ["Machine Learning", "Deep Learning"]),
    )
    print(
        "6) Araştırma toplulukları:",
        len(detect_research_communities(sample_data)),
    )