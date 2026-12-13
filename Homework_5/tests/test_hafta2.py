"""Hafta 2: Pandas analiz fonksiyonları için otomatik testler."""
import pandas as pd
import pytest

from core.data_loader import load_training_data
from core.analysis import (
    column_overview, missing_value_report, value_counts_table,
    filter_traffic, protocol_attack_summary, duration_by_label,
)


@pytest.fixture(scope="module")
def data():
    return load_training_data()


def test_kolon_sayisi(data):
    assert len(column_overview(data)) == 45


def test_eksik_hucre_yok(data):
    assert int(missing_value_report(data)["eksik_sayisi"].sum()) == 0


def test_tcp_sayisi(data):
    counts = value_counts_table(data, "proto", top_n=3)
    assert counts.iloc[0]["deger"] == "tcp"
    assert int(counts.iloc[0]["kayit_sayisi"]) == 79946


def test_udp_sayisi(data):
    counts = value_counts_table(data, "proto", top_n=3)
    udp = counts.loc[counts["deger"] == "udp", "kayit_sayisi"].iloc[0]
    assert int(udp) == 63283


def test_izin_verilmeyen_sutun(data):
    with pytest.raises(ValueError):
        value_counts_table(data, "password")


def test_tcp_saldiri_filtresi(data):
    result = filter_traffic(data, label=1, proto="tcp")
    assert len(result) == 40825
    assert (result["label"] == 1).all()
    assert (result["proto"] == "tcp").all()


def test_butun_veri_filtresi(data):
    assert len(filter_traffic(data)) == 175341


def test_eslesmeyen_protokol(data):
    assert filter_traffic(data, proto="hayali_protokol").empty


def test_gecersiz_label(data):
    with pytest.raises(ValueError):
        filter_traffic(data, label=5)


def test_tcp_protokol_ozeti(data):
    report = protocol_attack_summary(data)
    tcp = report.loc[report["proto"] == "tcp"].iloc[0]
    assert int(tcp["toplam"]) == 79946
    assert int(tcp["saldiri"]) == 40825
    assert int(tcp["normal"]) == 39121


def test_sure_ozeti(data):
    report = duration_by_label(data)
    assert set(report["sinif"]) == {"Normal", "Saldırı"}
    assert int(report["kayit_sayisi"].sum()) == 175341


def test_fonksiyon_veriyi_degistirmez():
    df = pd.DataFrame({
        "label": [0, 1, 1], "proto": ["tcp", "udp", "tcp"],
        "dur": [0.1, 1.0, 2.0], "service": ["-", "dns", "http"],
        "state": ["FIN", "INT", "FIN"],
        "attack_cat": ["Normal", "DoS", "Generic"],
    })
    original = df.copy(deep=True)
    filter_traffic(df, label=1)
    pd.testing.assert_frame_equal(df, original)
