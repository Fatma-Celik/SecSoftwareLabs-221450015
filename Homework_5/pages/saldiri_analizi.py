"""Hafta 3: saldırı kategorileri, protokol riski ve ısı haritası."""
import plotly.express as px
import streamlit as st

from core.data_loader import load_training_data
from core.attack_analytics import (
    dashboard_metrics, attack_category_summary, filter_attack_records,
    protocol_risk_summary, attack_protocol_matrix, numeric_feature_comparison,
)


@st.cache_data(show_spinner="Veri yükleniyor...")
def get_data():
    return load_training_data()


st.title("🎯 Saldırı Analizi")
st.caption("UNSW-NB15 / eğitim verisi / gerçek etiketler (model tahmini değil)")

try:
    df = get_data()
except (FileNotFoundError, ValueError, OSError) as error:
    st.error(f"Veri okunamadı: {error}")
    st.stop()

attacks = df.loc[df["label"] == 1]
cat_list = sorted(attacks["attack_cat"].dropna().unique().tolist())
proto_list = sorted(df["proto"].dropna().unique().tolist())
service_list = sorted(df["service"].dropna().unique().tolist())

st.subheader("Saldırı filtreleri")
a, b, c = st.columns(3)
with a:
    category = st.selectbox("Saldırı kategorisi", ["Tümü"] + cat_list)
with b:
    proto = st.selectbox("Protokol", ["Tümü"] + proto_list)
with c:
    service = st.selectbox("Servis", ["Tümü"] + service_list)

filtered = filter_attack_records(
    df,
    attack_cat=None if category == "Tümü" else category,
    proto=None if proto == "Tümü" else proto,
    service=None if service == "Tümü" else service,
)

m = dashboard_metrics(filtered)
st.metric("Filtrelenmiş saldırı kaydı", f"{m['saldiri']:,}")
st.caption("Bu ekrandaki filtreler yalnızca label=1 kayıtlarına uygulanır.")

if filtered.empty:
    st.warning("Seçilen filtrelerde saldırı kaydı yok. Filtreleri değiştirin.")
else:
    categories = attack_category_summary(filtered)
    left, right = st.columns(2)
    with left:
        st.subheader("Saldırı kategorileri")
        st.dataframe(categories, use_container_width=True, hide_index=True)
        fig = px.bar(
            categories, x="attack_cat", y="kayit_sayisi",
            labels={"attack_cat": "Kategori", "kayit_sayisi": "Saldırı sayısı"},
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Kategori × protokol ısı haritası")
        matrix = attack_protocol_matrix(filtered)
        if matrix.empty or not matrix.size:
            st.info("Isı haritası için yeterli kayıt yok.")
        else:
            fig = px.imshow(
                matrix, aspect="auto", text_auto=True,
                labels={"x": "Protokol", "y": "Saldırı kategorisi", "color": "Sayı"},
            )
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Filtrelenmiş ilk 100 saldırı kaydı")
    visible_cols = ["id", "attack_cat", "proto", "service", "dur", "sbytes", "dbytes"]
    st.dataframe(filtered[visible_cols].head(100), use_container_width=True, hide_index=True)

st.divider()
st.subheader("Tüm trafik içinde protokole göre saldırı oranı")
st.caption("Bu tablo NORMAL + SALDIRI kayıtlarını birlikte kullanır; filtrelenmiş saldırılarla karıştırmayın.")
min_records = st.slider("En az kaç kayıt içeren protokoller?", 1, 5000, 100, step=1)
protocol_report = protocol_risk_summary(df, min_records=min_records, top_n=10)
st.dataframe(protocol_report, use_container_width=True, hide_index=True)

st.subheader("Sayısal özellik karşılaştırması (tüm veri)")
feature = st.selectbox("Özellik", ["dur", "sbytes", "dbytes", "spkts", "dpkts"])
st.dataframe(numeric_feature_comparison(df, feature), use_container_width=True, hide_index=True)
st.caption("Yüksek oran tek başına canlı saldırı kanıtı değildir; bu veri setindeki kayıt dağılımıdır.")
