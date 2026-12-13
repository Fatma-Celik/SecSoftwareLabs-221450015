"""Hafta 4 + Ödev: Decision Tree ve Random Forest eğitimi ve ayrı test verisinde değerlendirme."""
import pandas as pd
import plotly.express as px
import streamlit as st
from core.data_loader import load_training_data, load_testing_data
from core.ml_model import train_model, evaluate_model, predict_labels

st.title("🛡️ Makine Öğrenmesi | Saldırı Tahmini")
st.caption("Eğitim: training-set | Değerlendirme: testing-set | İkili sınıflandırma")
st.warning(
    "id, label ve attack_cat alanları modele girdi değildir. "
    "Bu uygulama canlı IDS değil, etiketli ağ akışları üzerinde bir eğitim çalışmasıdır."
)


@st.cache_data(show_spinner="Eğitim ve test CSV dosyaları okunuyor...")
def get_train_test():
    return load_training_data(), load_testing_data()


try:
    train_df, test_df = get_train_test()
except (FileNotFoundError, ValueError, OSError) as error:
    st.error(f"Veri yükleme hatası: {error}")
    st.stop()

c1, c2 = st.columns(2)
c1.metric("Eğitim kayıtları", f"{len(train_df):,}")
c2.metric("Test kayıtları", f"{len(test_df):,}")

st.subheader("Model Parametreleri")
p1, p2 = st.columns(2)
max_depth = p1.slider("max_depth (Ağaç Derinliği)", min_value=2, max_value=30, value=10, step=1)
random_state = p2.number_input("random_state (Rastgelelik Tohumu)", min_value=0, max_value=9999, value=42, step=1)

btn1, btn2 = st.columns(2)

if btn1.button("Decision Tree ile modeli eğit ve sınıflandır", type="primary", use_container_width=True):
    try:
        with st.spinner("Decision Tree eğitiliyor ve test verisinde değerlendiriliyor..."):
            model = train_model(
                train_df,
                model_type="decision_tree",
                max_depth=int(max_depth),
                random_state=int(random_state),
            )
            result = evaluate_model(model, test_df)
            st.session_state["week4_model"] = model
            st.session_state["week4_result"] = result
            st.session_state["week4_meta"] = {
                "algorithm": "Decision Tree",
                "max_depth": int(max_depth),
                "random_state": int(random_state),
            }
        st.success("Decision Tree eğitildi. Test veri setinde değerlendirme tamamlandı.")
    except (ValueError, TypeError, KeyError, OSError) as error:
        st.error(f"Eğitim/değerlendirme hatası: {error}")

if btn2.button("Random Forest ile modeli eğit ve sınıflandır", type="secondary", use_container_width=True):
    try:
        with st.spinner("Random Forest eğitiliyor ve test verisinde değerlendiriliyor..."):
            model = train_model(
                train_df,
                model_type="random_forest",
                max_depth=int(max_depth),
                random_state=int(random_state),
            )
            result = evaluate_model(model, test_df)
            st.session_state["week4_model"] = model
            st.session_state["week4_result"] = result
            st.session_state["week4_meta"] = {
                "algorithm": "Random Forest",
                "max_depth": int(max_depth),
                "random_state": int(random_state),
            }
        st.success("Random Forest eğitildi. Test veri setinde değerlendirme tamamlandı.")
    except (ValueError, TypeError, KeyError, OSError) as error:
        st.error(f"Eğitim/değerlendirme hatası: {error}")

if "week4_model" not in st.session_state:
    st.info("Başlamak için yukarıdaki eğitim düğmelerinden birine basın.")
    st.stop()

meta = st.session_state["week4_meta"]
st.info(
    f"Aktif Model: **{meta['algorithm']}** | "
    f"`max_depth={meta['max_depth']}` | `random_state={meta['random_state']}`"
)

result = st.session_state["week4_result"]
metrics = st.columns(4)
for slot, key, title in zip(
    metrics,
    ["accuracy", "precision", "recall", "f1"],
    ["Accuracy", "Precision", "Recall", "F1-score"],
):
    slot.metric(title, f"{result[key]:.4f}")

st.subheader("Confusion matrix")
cm = result["confusion_matrix"]
cm_table = pd.DataFrame(
    cm,
    index=["Normal (0)", "Saldırı (1)"],
    columns=["Normal (0)", "Saldırı (1)"],
)
cell_texts = [
    [f"True Negative (TN)<br>{cm[0][0]:,}", f"False Positive (FP)<br>{cm[0][1]:,}"],
    [f"False Negative (FN)<br>{cm[1][0]:,}", f"True Positive (TP)<br>{cm[1][1]:,}"],
]
figure = px.imshow(
    cm_table,
    aspect="auto",
    labels={"x": "Tahmin", "y": "Gerçek", "color": "Kayıt sayısı"},
    color_continuous_scale="Blues",
)
figure.update_traces(text=cell_texts, texttemplate="%{text}")
st.plotly_chart(figure, use_container_width=True)
st.caption("Sağ üst: False Positive (FP). Sol alt: False Negative (FN).")

st.subheader("Sınıflandırma raporu")
st.code(result["classification_report"], language="text")

st.subheader("Test verisinden 10 örneğe tahmin")
if st.button("10 örnek tahmin et"):
    sample = test_df.sample(n=10, random_state=int(meta["random_state"])).copy()
    sample["model_tahmini"] = predict_labels(
        st.session_state["week4_model"], sample
    )
    sample["tahmin_adi"] = sample["model_tahmini"].map(
        {0: "Normal", 1: "Saldırı"}
    )
    shown = ["id", "proto", "service", "label", "model_tahmini", "tahmin_adi"]
    st.dataframe(sample[shown], use_container_width=True, hide_index=True)
    st.caption("label: gerçek etiket. model_tahmini: modelin öngörüsü.")

st.caption(
    "Not: Resmî eğitim/test ayrımında bazı tekrarlı özellik kayıtları olabilir. "
    "Sonuçlar tüm ağlara genellenmiş gerçek dünya performansı olarak yorumlanmamalıdır."
)