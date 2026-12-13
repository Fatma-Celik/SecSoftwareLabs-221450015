"""CyberGuard Hafta 2: Arayüzden bağımsız Pandas analiz fonksiyonları."""
import pandas as pd


def column_overview(df: pd.DataFrame) -> pd.DataFrame:
    """Sütun adı, veri tipi, eksik hücre ve benzersiz değer sayısını döndür."""
    return pd.DataFrame({
        "sutun": df.columns,
        "veri_tipi": [str(t) for t in df.dtypes],
        "eksik_sayisi": df.isna().sum().values,
        "benzersiz_deger": df.nunique(dropna=True).values,
    })


def missing_value_report(df: pd.DataFrame) -> pd.DataFrame:
    """Tüm sütunların eksik değer sayılarını ve yüzdelerini göster."""
    missing = df.isna().sum()
    return pd.DataFrame({
        "sutun": missing.index,
        "eksik_sayisi": missing.values,
        "eksik_oran_yuzde": (missing.values / max(len(df), 1) * 100).round(2),
    })


def value_counts_table(
    df: pd.DataFrame, column: str, top_n: int = 10
) -> pd.DataFrame:
    """Bir kategorik sütunun en sık görülen ilk N değerini say."""
    allowed = {"proto", "service", "state", "attack_cat"}
    if column not in allowed:
        raise ValueError(f"İzin verilmeyen sütun: {column}")
    if top_n < 1:
        raise ValueError("top_n pozitif olmalıdır.")

    counts = df[column].fillna("(eksik)").value_counts().head(top_n)
    result = counts.rename_axis("deger").reset_index(name="kayit_sayisi")
    result["oran_yuzde"] = (
        result["kayit_sayisi"] / max(len(df), 1) * 100
    ).round(2)
    return result


def filter_traffic(
    df: pd.DataFrame,
    label: int | None = None,
    proto: str | None = None,
) -> pd.DataFrame:
    """Etiket ve protokol seçimine uyan kayıtları filtrele."""
    if label not in (None, 0, 1):
        raise ValueError("label yalnızca 0, 1 veya None olabilir.")
    mask = pd.Series(True, index=df.index)
    if label is not None:
        mask &= df["label"] == label
    if proto is not None:
        mask &= df["proto"] == proto
    return df.loc[mask].copy()


def protocol_attack_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Protokol bazında toplam/normal/saldırı ve saldırı oranını hesapla."""
    columns = ["proto", "toplam", "normal", "saldiri", "saldiri_orani"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    result = df.groupby("proto", dropna=False).agg(
        toplam=("label", "size"),
        saldiri=("label", "sum"),
    ).reset_index()
    result["normal"] = result["toplam"] - result["saldiri"]
    result["saldiri_orani"] = (
        result["saldiri"] / result["toplam"] * 100
    ).round(2)
    return result[columns].sort_values(
        "toplam", ascending=False
    ).reset_index(drop=True)


def duration_by_label(df: pd.DataFrame) -> pd.DataFrame:
    """Normal ve saldırı trafiğinin dur sürelerini karşılaştır."""
    columns = ["sinif", "kayit_sayisi", "ortalama_sure", "medyan_sure"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    result = df.groupby("label")["dur"].agg(
        kayit_sayisi="count",
        ortalama_sure="mean",
        medyan_sure="median",
    ).reset_index()
    result["sinif"] = result["label"].map({0: "Normal", 1: "Saldırı"})
    return result[columns].round(3)
