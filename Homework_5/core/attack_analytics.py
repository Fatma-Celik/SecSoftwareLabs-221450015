"""CyberGuard Hafta 3: saldırı istatistikleri ve etkileşimli grafik verileri.

Uygulama hazır UNSW-NB15 ETİKETLERİNİ analiz eder; canlı saldırı tespiti yapmaz.
Bu dosyada Streamlit kodu yoktur: fonksiyonlar doğrudan test edilebilir.
"""
import pandas as pd

NUMERIC_FEATURES = {"dur", "sbytes", "dbytes", "spkts", "dpkts"}


def dashboard_metrics(df: pd.DataFrame) -> dict:
    """Seçili kayıtlar için genel metrikleri hesaplar."""
    total = len(df)
    attacks = int((df["label"] == 1).sum())
    normal = int((df["label"] == 0).sum())
    return {
        "toplam": total,
        "normal": normal,
        "saldiri": attacks,
        "saldiri_orani": round(attacks / total * 100, 2) if total else 0.0,
    }


def attack_category_summary(
    df: pd.DataFrame, top_n: int | None = None
) -> pd.DataFrame:
    """Saldırı kategorisi sayıları ve TÜM saldırılara göre yüzde."""
    if top_n is not None and top_n < 1:
        raise ValueError("top_n en az 1 olmalıdır.")
    attacks = df.loc[df["label"] == 1]
    counts = attacks["attack_cat"].fillna("Bilinmiyor").value_counts()
    result = counts.rename_axis("attack_cat").reset_index(name="kayit_sayisi")
    result["saldiri_icindeki_oran"] = (
        result["kayit_sayisi"] / max(len(attacks), 1) * 100
    ).round(2)
    if top_n is not None:
        result = result.head(top_n)
    return result.reset_index(drop=True)


def filter_attack_records(
    df: pd.DataFrame,
    attack_cat: str | None = None,
    proto: str | None = None,
    service: str | None = None,
) -> pd.DataFrame:
    """Gerçek saldırı etiketli satırları seçerek özgün df'yi korur."""
    mask = df["label"] == 1
    if attack_cat is not None:
        mask &= df["attack_cat"] == attack_cat
    if proto is not None:
        mask &= df["proto"] == proto
    if service is not None:
        mask &= df["service"] == service
    return df.loc[mask].copy()


def protocol_risk_summary(
    df: pd.DataFrame, min_records: int = 100, top_n: int = 10
) -> pd.DataFrame:
    """Bir protokoldeki saldırı ORANI, o protokolün kendi toplamına göredir.

    Az örnekli protokollerin yanıltıcı %100 göstermemesi için eşik kullanılır.
    """
    if min_records < 1 or top_n < 1:
        raise ValueError("min_records ve top_n en az 1 olmalıdır.")
    names = ["proto", "toplam", "saldiri", "normal", "saldiri_orani"]
    if df.empty:
        return pd.DataFrame(columns=names)
    grouped = df.groupby("proto", dropna=False).agg(
        toplam=("label", "size"), saldiri=("label", "sum")
    ).reset_index()
    grouped["normal"] = grouped["toplam"] - grouped["saldiri"]
    grouped["saldiri_orani"] = (
        grouped["saldiri"] / grouped["toplam"] * 100
    ).round(2)
    grouped = grouped.loc[grouped["toplam"] >= min_records]
    grouped = grouped.sort_values(
        ["toplam", "proto"], ascending=[False, True]
    ).head(top_n)
    return grouped[names].reset_index(drop=True)


def attack_protocol_matrix(
    df: pd.DataFrame, top_categories: int = 6, top_protocols: int = 5
) -> pd.DataFrame:
    """En yaygın saldırı kategorileri × protokoller için olay sayısı."""
    if top_categories < 1 or top_protocols < 1:
        raise ValueError("Gösterilecek kategori ve protokol sayısı pozitif olmalı.")
    attacks = df.loc[df["label"] == 1]
    if attacks.empty:
        return pd.DataFrame(index=pd.Index([], name="attack_cat"))
    cats = attacks["attack_cat"].value_counts().head(top_categories).index
    protos = attacks["proto"].value_counts().head(top_protocols).index
    subset = attacks.loc[
        attacks["attack_cat"].isin(cats) & attacks["proto"].isin(protos)
    ]
    matrix = pd.crosstab(subset["attack_cat"], subset["proto"])
    return matrix.reindex(index=cats, columns=protos, fill_value=0)


def numeric_feature_comparison(
    df: pd.DataFrame, feature: str = "dur"
) -> pd.DataFrame:
    """Etiketlere göre seçilen özelliğin ortalama ve medyanını karşılaştır."""
    if feature not in NUMERIC_FEATURES:
        raise ValueError(f"Desteklenmeyen özellik: {feature}")
    required = ["sinif", "kayit_sayisi", "ortalama", "medyan"]
    if df.empty:
        return pd.DataFrame(columns=required)
    grouped = df.groupby("label")[feature].agg(
        kayit_sayisi="count", ortalama="mean", medyan="median"
    ).reset_index()
    grouped["sinif"] = grouped["label"].map({0: "Normal", 1: "Saldırı"})
    return grouped[required].round(3)
