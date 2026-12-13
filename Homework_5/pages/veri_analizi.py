"""Hafta 2: veri kalitesi, dağılım, filtreleme ve grup karşılaştırması."""
import streamlit as st

from core.data_loader import load_training_data
from core.analysis import (
    column_overview,
    missing_value_report,
    value_counts_table,
    filter_traffic,
    protocol_attack_summary,
    duration_by_label,
)


@st.cache_data(show_spinner="UNSW-NB15 okunuyor...")
def get_data():
    return load_training_data()


st.title("🔎 Veri Analizi")
st.caption("UNSW-NB15 eğitim verisi üzerinde Pandas laboratuvarı")

try:
    df = get_data()
except (FileNotFoundError, ValueError, OSError) as error:
    st.error(f"Veri yüklenemedi: {error}")
    st.stop()

st.info(f"{len(df):,} kayıt ve {len(df.columns)} sütun yüklendi.")
tab1, tab2, tab3, tab4 = st.tabs([
    "Veri kalitesi", "Değer dağılımları", "Filtreleme", "Protokol analizi"
])

with tab1:
    st.subheader("Sütunlar ve veri tipleri")
    st.dataframe(column_overview(df), use_container_width=True)
    missing = missing_value_report(df)
    st.metric("Eksik hücre", int(missing["eksik_sayisi"].sum()))
    st.dataframe(missing, use_container_width=True)
    st.caption("Not: service sütunundaki '-' metni boş değer (NaN) değildir.")

with tab2:
    column = st.selectbox(
        "İncelenecek sütun", ["proto", "service", "state", "attack_cat"]
    )
    top_n = st.slider("İlk kaç değer?", min_value=3, max_value=20, value=10)
    counts = value_counts_table(df, column=column, top_n=top_n)
    st.dataframe(counts, use_container_width=True)
    st.bar_chart(counts.set_index("deger")["kayit_sayisi"])
    st.caption("Yüzdeler, filtre uygulanmamış veri setinin tamamına göredir.")

with tab3:
    label_text = st.selectbox("Trafik türü", ["Tümü", "Normal", "Saldırı"])
    label_value = {"Tümü": None, "Normal": 0, "Saldırı": 1}[label_text]
    proto_text = st.selectbox(
        "Protokol", ["Tümü"] + sorted(df["proto"].dropna().unique().tolist())
    )
    proto_value = None if proto_text == "Tümü" else proto_text
    filtered = filter_traffic(df, label=label_value, proto=proto_value)
    st.metric("Filtre sonucu", f"{len(filtered):,} kayıt")
    st.dataframe(filtered.head(100), use_container_width=True)
    st.caption("Performans için ekranda ilk 100 kayıt gösterilir.")

with tab4:
    st.subheader("Protokole göre normal/saldırı karşılaştırması")
    stats = protocol_attack_summary(df)
    st.dataframe(stats.head(15), use_container_width=True)
    st.subheader("Bağlantı süresi (dur) karşılaştırması")
    st.dataframe(duration_by_label(df), use_container_width=True)
    st.caption("Yüksek saldırı oranı tek başına gerçek zamanlı tehdit kanıtı değildir.")
