"""CyberGuard | Hafta 4: dört ekranlı laboratuvar uygulaması."""
import streamlit as st

st.set_page_config(page_title="CyberGuard", page_icon="🛡️", layout="wide")

navigation = st.navigation([
    st.Page("pages/dashboard.py", title="Ana Dashboard", icon="🏠"),
    st.Page("pages/veri_analizi.py", title="Veri Analizi", icon="🔎"),
    st.Page("pages/saldiri_analizi.py", title="Saldırı Analizi", icon="📊"),
    st.Page("pages/makine_ogrenmesi.py", title="Makine Öğrenmesi", icon="🤖"),
])
navigation.run()
