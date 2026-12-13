"""Akademik Uzmanlık Ağı - Streamlit ve PyVis Web Arayüzü"""

import tempfile
from pathlib import Path

import networkx as nx
from pyvis.network import Network
import streamlit as st
import streamlit.components.v1 as components

from academic_algorithms import (
    academic_fields,
    academics_at_university,
    academics_in_field,
    build_academic_field_graph,
    build_academic_similarity_graph,
    build_field_graph,
    degree_ranking,
    similarity_components,
    top_similar_academics,
)
from field_normalizer import normalize_field
from performance import benchmark_similarity
from university_analysis import (
    cross_university_collaborations,
    detect_research_communities,
    rare_fields,
    recommend_advisors,
    similar_university_pairs,
    top_fields_per_university,
)
from university_graph import build_university_field_graph, get_university, load_sample_data
from visualization import to_networkx


st.set_page_config(
    page_title="Akademik Uzmanlık Ağı",
    layout="wide",
)

# Temiz, sade akademik tema (krem arka plan, koyu grafit metin, altın vurgu)
st.markdown(
    """
    <style>
        .stApp {
            background-color: #FAF8F5;
            color: #2C2A29;
        }
        section[data-testid="stSidebar"] {
            background-color: #F2EDE4;
        }
        h1, h2, h3 {
            color: #2C2A29;
            font-family: Baskerville;
        }
        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E6DEC8;
            border-radius: 10px;
            padding: 12px 16px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

PYVIS_COLORS = {
    "academic": "#4C78A8",
    "field": "#C88A2E",
    "university": "#4E8B63",
    "generic": "#8C857B",
}


@st.cache_data
def load_data():
    return load_sample_data()


@st.cache_resource
def build_all_graphs(academics):
    return {
        "Üniversite-Alan Grafı": build_university_field_graph(academics),
        "Akademisyen-Alan Grafı": build_academic_field_graph(academics),
        "Akademisyen Benzerlik Grafı": build_academic_similarity_graph(academics),
        "Alan Grafı": build_field_graph(academics),
    }


def render_pyvis_graph(graph, center_node=None, radius=1, max_nodes=80):
    nx_graph = to_networkx(graph)
    if nx_graph.number_of_nodes() == 0:
        st.warning("Görselleştirilecek düğüm bulunamadı.")
        return

    if center_node:
        nx_graph = nx.ego_graph(nx_graph, center_node, radius=radius)
    elif nx_graph.number_of_nodes() > max_nodes:
        top_nodes = sorted(
            nx_graph.degree, key=lambda item: item[1], reverse=True
        )[:max_nodes]
        nx_graph = nx_graph.subgraph([node for node, _ in top_nodes]).copy()
        st.info(f"Performans için en yüksek dereceli {max_nodes} düğüm gösteriliyor.")

    net = Network(height="600px", width="100%", bgcolor="#FFFFFF", font_color="#2C2A29")
    net.barnes_hut(gravity=-3000, central_gravity=0.3, spring_length=130)

    for node, attrs in nx_graph.nodes(data=True):
        kind = attrs.get("kind", "generic")
        degree = nx_graph.degree(node)
        color = "#C94A4A" if node == center_node else PYVIS_COLORS.get(kind, "#8C857B")
        size = 28 if node == center_node else min(14 + degree * 3, 36)
        net.add_node(
            str(node),
            label=str(node),
            title=f"{node}\nTür: {kind}\nDerece: {degree}",
            color=color,
            size=size,
        )

    for u, v, data in nx_graph.edges(data=True):
        weight = data.get("weight", 1)
        net.add_edge(
            str(u),
            str(v),
            value=float(weight),
            title=f"Ağırlık: {weight:.2f}" if isinstance(weight, float) else f"Ağırlık: {weight}",
            color="#B8B0A4",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp:
        net.save_graph(tmp.name)
        html_content = Path(tmp.name).read_text(encoding="utf-8")

    components.html(html_content, height=620, scrolling=False)


def main():
    try:
        academics = load_data()
    except Exception as exc:
        st.error(f"Veri yüklenirken hata oluştu: {exc}")
        return

    graphs = build_all_graphs(academics)
    af_graph = graphs["Akademisyen-Alan Grafı"]
    uni_graph = graphs["Üniversite-Alan Grafı"]

    all_academics = sorted({str(a["name"]).strip() for a in academics})
    all_universities = sorted({get_university(a) for a in academics if get_university(a)})
    all_fields = sorted(
        {node for node, kind in af_graph.node_types.items() if kind == "field"}
    )

    st.sidebar.title("Akademik Ağ")
    section = st.sidebar.radio(
        "Menü",
        [
            "Genel Bakış",
            "İnteraktif Ağ (PyVis)",
            "Sorgular ve Bağlantılar",
            "Üniversite Analizi",
            "Danışman Önerisi",
            "Performans",
            "Topluluk Tespiti",
        ],
    )
    st.sidebar.divider()
    st.sidebar.caption(
        f"Akademisyen: {len(all_academics)} | "
        f"Üniversite: {len(all_universities)} | "
        f"Alan: {len(all_fields)}"
    )

    st.title("Akademik Uzmanlık Ağı Analiz Platformu")

    # 1. GENEL BAKIŞ
    if section == "Genel Bakış":
        components_list = similarity_components(academics)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Toplam Akademisyen", len(all_academics))
        c2.metric("Toplam Üniversite", len(all_universities))
        c3.metric("Toplam Alan", len(all_fields))
        c4.metric("Bağlantılı Bileşen", len(components_list))

        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("En Çok Alanda Çalışan Akademisyenler")
            top_acad = [
                {"Akademisyen": n, "Alan Sayısı": d}
                for n, d in degree_ranking(af_graph)
                if af_graph.node_types.get(n) == "academic"
            ][:10]
            st.dataframe(top_acad, use_container_width=True, hide_index=True)

        with col_right:
            st.subheader("En Popüler Çalışma Alanları")
            top_fields = [
                {"Alan": n, "Akademisyen Sayısı": d}
                for n, d in degree_ranking(af_graph)
                if af_graph.node_types.get(n) == "field"
            ][:10]
            st.dataframe(top_fields, use_container_width=True, hide_index=True)

    # 2. İNTERAKTİF AĞ
    elif section == "İnteraktif Ağ (PyVis)":
        col1, col2 = st.columns([2, 1])
        graph_name = col1.selectbox("Graf Türü", list(graphs.keys()))
        view_mode = col2.radio("Görünüm", ["Genel Ağ", "Seçilen Düğümün Alt Grafı"], horizontal=True)

        selected_graph = graphs[graph_name]
        center_node = None
        radius = 1

        if view_mode == "Seçilen Düğümün Alt Grafı":
            c_node, c_rad = st.columns([3, 1])
            center_node = c_node.selectbox("Merkez Düğüm", sorted(selected_graph.nodes))
            radius = c_rad.slider("Yarıçap", min_value=1, max_value=2, value=1)

        render_pyvis_graph(selected_graph, center_node=center_node, radius=radius)

    # 3. SORGULAR VE BAĞLANTILAR
    elif section == "Sorgular ve Bağlantılar":
        tab1, tab2, tab3 = st.tabs(["Temel Sorgular", "En Kısa Yol (BFS)", "Benzer Akademisyenler"])

        with tab1:
            query_type = st.radio(
                "Sorgu Tipi",
                ["Alana göre akademisyenler", "Akademisyenin alanları", "Üniversitedeki akademisyenler"],
                horizontal=True,
            )
            if query_type == "Alana göre akademisyenler":
                field = st.selectbox("Çalışma Alanı", all_fields)
                res = academics_in_field(academics, field)
                st.dataframe(
                    [{"Ad": a["name"], "Üniversite": get_university(a)} for a in res],
                    use_container_width=True,
                    hide_index=True,
                )
            elif query_type == "Akademisyenin alanları":
                acad = st.selectbox("Akademisyen", all_academics)
                st.write(", ".join(academic_fields(academics, acad)))
            else:
                uni = st.selectbox("Üniversite", all_universities)
                res = academics_at_university(academics, uni)
                st.dataframe(
                    [{"Ad": a["name"], "Ünvan": a.get("title", "-")} for a in res],
                    use_container_width=True,
                    hide_index=True,
                )

        with tab2:
            c1, c2 = st.columns(2)
            first = c1.selectbox("1. Akademisyen", all_academics, index=0)
            second = c2.selectbox("2. Akademisyen", all_academics, index=min(1, len(all_academics) - 1))
            if st.button("En Kısa Yolu Bul"):
                path = af_graph.bfs_shortest_path(first, second)
                if path:
                    st.success(" → ".join(path))
                else:
                    st.warning("Bu iki akademisyen arasında bağlantı bulunamadı.")

        with tab3:
            target = st.selectbox("Akademisyen Seçin", all_academics, key="sim_acad")
            top_sim = top_similar_academics(academics, target, limit=5)
            st.dataframe(
                [{"Akademisyen": name, "Jaccard Benzerliği": round(score, 3)} for name, score in top_sim],
                use_container_width=True,
                hide_index=True,
            )

    # 4. ÜNİVERSİTE ANALİZİ
    elif section == "Üniversite Analizi":
        t1, t2, t3, t4 = st.tabs(
            ["Güçlü Alanlar", "Benzer Üniversiteler", "İşbirliği Önerileri", "Nadir Alanlar"]
        )

        with t1:
            uni_choice = st.selectbox("Üniversite", ["Tümü"] + all_universities)
            uni_param = None if uni_choice == "Tümü" else uni_choice
            data = top_fields_per_university(academics, university=uni_param, limit=5)
            rows = [
                {
                    "Üniversite": uni,
                    "En Güçlü Alanlar": ", ".join(f"{f} ({c})" for f, c in fields),
                }
                for uni, fields in data.items()
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)

        with t2:
            pairs = similar_university_pairs(academics, limit=10)
            st.dataframe(
                [
                    {"Üniversite 1": a, "Üniversite 2": b, "Benzerlik": round(s, 3)}
                    for a, b, s in pairs
                ],
                use_container_width=True,
                hide_index=True,
            )

        with t3:
            collabs = cross_university_collaborations(academics, limit=10)
            st.dataframe(
                [
                    {
                        "Akademisyen 1": n1,
                        "Üniversite 1": u1,
                        "Akademisyen 2": n2,
                        "Üniversite 2": u2,
                        "Benzerlik": round(s, 3),
                    }
                    for n1, u1, n2, u2, s in collabs
                ],
                use_container_width=True,
                hide_index=True,
            )

        with t4:
            max_u = st.slider("Maksimum Üniversite Sayısı", 1, 3, 2)
            rares = rare_fields(academics, max_universities=max_u)
            st.dataframe(
                [
                    {"Alan": f, "Üniversite Sayısı": c, "Üniversiteler": ", ".join(unis)}
                    for f, c, unis in rares
                ],
                use_container_width=True,
                hide_index=True,
            )

    # 5. DANIŞMAN ÖNERİSİ
    elif section == "Danışman Önerisi":
        raw_interests = st.text_input(
            "İlgi alanlarınız (TR/EN veya kısaltma yazabilirsiniz, virgülle ayırın)",
            placeholder="Örn: Makine Öğrenmesi, NLP, Computer Vision",
        )
        uni_filter = st.selectbox("Üniversite Filtresi (İsteğe bağlı)", ["Tümü"] + all_universities)

        if st.button("Danışman Öner"):
            interests = [
                normalize_field(item)
                for item in raw_interests.split(",")
                if item.strip()
            ]
            if not interests:
                st.warning("Lütfen en az bir ilgi alanı girin.")
            else:
                st.caption(f"Normalize edilen alanlar: {', '.join(interests)}")
                uni_param = None if uni_filter == "Tümü" else uni_filter
                recs = recommend_advisors(academics, interests, university=uni_param, limit=5)
                if recs:
                    st.dataframe(
                        [
                            {"Akademisyen": n, "Üniversite": u, "Uygunluk Skoru": round(s, 3)}
                            for n, u, s in recs
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("Girilen kriterlere uygun danışman bulunamadı.")

    # 6. PERFORMANS
    elif section == "Performans":
        repeats = st.slider("Tekrar Sayısı", min_value=5, max_value=50, value=5)
        if st.button("Karşılaştırmayı Başlat"):
            stats = benchmark_similarity(academics, repeats=repeats)
            c1, c2, c3 = st.columns(3)
            c1.metric("Brute Force (ms)", f"{stats['all_pairs_avg_ms']:.4f}")
            c2.metric("Inverted Index (ms)", f"{stats['inverted_index_avg_ms']:.4f}")
            c3.metric("Hızlanma", f"{stats['speedup']:.2f}x")

            st.dataframe(
                [
                    {
                        "Yöntem": "Tüm Çiftler (Brute Force)",
                        "Ortalama Süre (ms)": round(stats["all_pairs_avg_ms"], 4),
                        "Karşılaştırma Sayısı": stats["all_pairs_comparisons"],
                    },
                    {
                        "Yöntem": "Inverted Index",
                        "Ortalama Süre (ms)": round(stats["inverted_index_avg_ms"], 4),
                        "Karşılaştırma Sayısı": stats["inverted_index_comparisons"],
                    },
                ],
                use_container_width=True,
                hide_index=True,
            )
            st.caption(
                f"Bulunan benzer çift: {stats['similar_pairs_found']} | "
                f"Sonuçlar birebir aynı mı: {'Evet' if stats['results_match'] else 'Hayır'}"
            )
    # 7. TOPLULUK TESPİTİ
    elif section == "Topluluk Tespiti":
        st.subheader("Bilimsel Araştırma Toplulukları (Community Detection)")
        st.caption(
            "Greedy Modularity algoritması ile ortak çalışma alanlarına sahip akademisyen kümeleri tespit edilir."
        )
        min_sim = st.slider("Minimum Benzerlik Eşiği", 0.05, 0.50, 0.15, 0.05)
        comms = detect_research_communities(academics, min_similarity=min_sim, min_size=3)

        if comms:
            cross_count = sum(1 for c in comms if c["is_cross_university"])
            c1, c2 = st.columns(2)
            c1.metric("Tespit Edilen Topluluk Sayısı", len(comms))
            c2.metric("Üniversiteler Arası Topluluk", cross_count)

            st.dataframe(
                [
                    {
                        "Topluluk": f"Küme #{c['community_id']}",
                        "Üye Sayısı": c["size"],
                        "Üniversite Sayısı": c["university_count"],
                        "Ülke Sayısı": c["country_count"],
                        "Öne Çıkan Alanlar": ", ".join(c["top_fields"]),
                        "Örnek Üyeler": ", ".join(c["sample_members"]),
                    }
                    for c in comms
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Seçilen eşik değerinde en az 3 üyeli topluluk bulunamadı.")

if __name__ == "__main__":
    main()