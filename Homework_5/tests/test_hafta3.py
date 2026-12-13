"""Hafta 3: UNSW-NB15 ile doğrulanan Pandas ve saldırı istatistikleri."""
import pandas as pd
import pytest
from core.data_loader import load_training_data
from core.attack_analytics import (
    dashboard_metrics, attack_category_summary, filter_attack_records,
    protocol_risk_summary, attack_protocol_matrix, numeric_feature_comparison,
)


@pytest.fixture(scope="module")
def df():
    return load_training_data()


def test_kpi_tum_kayitlar(df):
    assert dashboard_metrics(df) == {
        "toplam": 175341, "normal": 56000, "saldiri": 119341,
        "saldiri_orani": round(119341 / 175341 * 100, 2),
    }


def test_kpi_bos_veri(df):
    assert dashboard_metrics(df.iloc[:0])["saldiri_orani"] == 0


def test_kategori_generic(df):
    result = attack_category_summary(df)
    assert result.iloc[0]["attack_cat"] == "Generic"
    assert int(result.iloc[0]["kayit_sayisi"]) == 40000


def test_kategori_top3(df):
    result = attack_category_summary(df, top_n=3)
    assert len(result) == 3
    assert int(result["kayit_sayisi"].sum()) == 40000 + 33393 + 18184


def test_kategori_yuzdeleri_tam(df):
    result = attack_category_summary(df)
    assert abs(result["saldiri_icindeki_oran"].sum() - 100) < 0.05


def test_kategori_gecersiz_top(df):
    with pytest.raises(ValueError):
        attack_category_summary(df, top_n=0)


def test_filtre_generic(df):
    x = filter_attack_records(df, attack_cat="Generic")
    assert len(x) == 40000
    assert (x["label"] == 1).all()


def test_filtre_tcp(df):
    x = filter_attack_records(df, proto="tcp")
    assert len(x) == 40825


def test_filtre_uc_kosul(df):
    x = filter_attack_records(df, attack_cat="DoS", proto="tcp", service="http")
    direct = df.loc[(df["label"] == 1) & (df["attack_cat"] == "DoS") & (df["proto"] == "tcp") & (df["service"] == "http")]
    assert len(x) == len(direct)


def test_filtre_eslesmeyen(df):
    assert filter_attack_records(df, attack_cat="Hayali").empty


def test_filtre_mutasyon_yok(df):
    x = df.iloc[:30].copy()
    old = x.copy(deep=True)
    filter_attack_records(x, proto="tcp")
    pd.testing.assert_frame_equal(x,old)


def test_protokol_tcp(df):
    report = protocol_risk_summary(df, min_records=100, top_n=10)
    tcp = report.loc[report["proto"] == "tcp"].iloc[0]
    assert int(tcp["toplam"]) == 79946
    assert int(tcp["saldiri"]) == 40825
    assert int(tcp["normal"]) == 39121


def test_protokol_udp(df):
    report = protocol_risk_summary(df)
    udp = report.loc[report["proto"] == "udp"].iloc[0]
    assert int(udp["saldiri"]) == 49361


def test_protokol_esik(df):
    report = protocol_risk_summary(df, min_records=5000, top_n=10)
    assert (report["toplam"] >= 5000).all()


def test_protokol_gecersiz_esik(df):
    with pytest.raises(ValueError):
        protocol_risk_summary(df, min_records=0)


def test_protokol_bos_veri(df):
    result = protocol_risk_summary(df.iloc[:0])
    assert result.empty
    assert list(result.columns) == ["proto", "toplam", "saldiri", "normal", "saldiri_orani"]


def test_matriks_sadece_saldiri(df):
    result = attack_protocol_matrix(df, 9, 10)
    assert result.loc["Generic", "tcp"] == int(len(df.loc[(df.label == 1) & (df.attack_cat == "Generic") & (df.proto == "tcp")]))


def test_matriks_boyut(df):
    result = attack_protocol_matrix(df, 6, 5)
    assert result.shape == (6,5)


def test_matriks_bos(df):
    result = attack_protocol_matrix(df.loc[df.label == 0])
    assert result.empty


def test_numerik_sure(df):
    result = numeric_feature_comparison(df, "dur")
    assert set(result["sinif"]) == {"Normal", "Saldırı"}
    assert int(result["kayit_sayisi"].sum()) == len(df)


def test_numerik_ozellik(df):
    result = numeric_feature_comparison(df, "sbytes")
    assert (result["ortalama"] >= 0).all()


def test_numerik_bilinmeyen(df):
    with pytest.raises(ValueError):
        numeric_feature_comparison(df, "label")


def test_numerik_bos(df):
    assert numeric_feature_comparison(df.iloc[:0]).empty
