"""Hafta 3: seçime göre değişen temel güvenlik dashboard'u."""
import plotly.express as px
import streamlit as st

from core.data_loader import load_training_data
from core.attack_analytics import dashboard_metrics, attack_category_summary
from core.analysis import protocol_attack_summary


@st.cache_data(show_spinner="Veri seti yükleniyor...")
def get_data():
    return load_training_data()


st.title("🛡️ CyberGuard | Ana Dashboard")
st.caption("UNSW-NB15 eğitim verisi | Etiketli trafiğin etkileşimli analizi")

try:
    df = get_data()
except (FileNotFoundError, ValueError, OSError) as error:
    st.error(f"Veri yüklenemedi: {error}")
    st.stop()

st.subheader("Filtreler")
c1, c2 = st.columns(2)
with c1:
    proto_choice = st.selectbox(
        "Protokol", ["Tümü"] + sorted(df["proto"].unique().tolist())
    )
with c2:
    service_choice = st.selectbox(
        "Servis", ["Tümü"] + sorted(df["service"].unique().tolist())
    )

selected = df.copy()
if proto_choice != "Tümü":
    selected = selected.loc[selected["proto"] == proto_choice].copy()
if service_choice != "Tümü":
    selected = selected.loc[selected["service"] == service_choice].copy()

metrics = dashboard_metrics(selected)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Kayıt", f"{metrics['toplam']:,}")
m2.metric("Normal", f"{metrics['normal']:,}")
m3.metric("Saldırı", f"{metrics['saldiri']:,}")
m4.metric("Saldırı oranı", f"%{metrics['saldiri_orani']:.2f}")

if selected.empty:
    st.warning("Bu filtrelerde kayıt yok. Başka filtre seçin.")
    st.stop()

left, right = st.columns(2)
with left:
    st.subheader("Saldırı kategorileri")
    cat_counts = attack_category_summary(selected, top_n=8)
    if cat_counts.empty:
        st.info("Bu seçimde saldırı kayıtları bulunmuyor.")
    else:
        fig = px.bar(
            cat_counts, x="attack_cat", y="kayit_sayisi",
            title="En sık 8 saldırı kategorisi",
            labels={"attack_cat": "Kategori", "kayit_sayisi": "Kayıt"},
        )
        st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Protokol dağılımı")
    proto_counts = selected["proto"].value_counts().head(8)
    fig = px.bar(
        x=proto_counts.index, y=proto_counts.values,
        labels={"x": "Protokol", "y": "Kayıt"},
        title="En sık 8 protokol",
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Protokol başına normal / saldırı")
protocols = protocol_attack_summary(selected).head(10)
if not protocols.empty:
    comparison = protocols.melt(
        id_vars="proto", value_vars=["normal", "saldiri"],
        var_name="Sinif", value_name="Kayit",
    )
    fig = px.bar(
        comparison, x="proto", y="Kayit", color="Sinif", barmode="group",
        labels={"proto": "Protokol"},
        title="Protokole göre etiket dağılımı",
    )
    st.plotly_chart(fig, use_container_width=True)

st.caption("Bu grafikler veri setindeki hazır label / attack_cat alanlarını kullanır; model tahmini değildir.")
