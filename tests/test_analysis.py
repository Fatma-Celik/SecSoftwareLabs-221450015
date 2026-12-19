import pandas as pd
import pytest

from src.analysis import (
    data_type_distribution,
    decision_distribution,
    file_type_summary,
    plot_all,
    results_to_frame,
    risk_level_distribution,
    rule_names,
    run,
    save_tables,
    scan_directory,
    top_rules,
)
from src.generator import generate_dataset
from src.models import Finding, ScanResult


def _finding(rule_id, ftype, count):
    return Finding(rule_id, f"{ftype} kuralı", ftype, count, "LOW")


@pytest.fixture
def results():
    return [
        ScanResult("a.txt", [], risk_score=0, risk_level="LOW", decision="ALLOW"),
        ScanResult("b.csv", [_finding("R001", "EMAIL", 2)],
                   risk_score=20, risk_level="LOW", decision="ALLOW"),
        ScanResult("c.json", [_finding("R001", "EMAIL", 1), _finding("R003", "CARD_LIKE", 1)],
                   risk_score=80, risk_level="HIGH", decision="QUARANTINE"),
        ScanResult("d.txt", [_finding("R002", "PHONE", 3)],
                   risk_score=50, risk_level="MEDIUM", decision="REVIEW"),
    ]


@pytest.fixture
def df(results):
    return results_to_frame(results)


def test_tablo_bir_satir_bir_dokuman(df):
    assert len(df) == 4
    assert df.loc[df.filename == "c.json", "total_findings"].item() == 2
    assert df.loc[df.filename == "c.json", "rule_ids"].item() == "R001;R003"
    assert df.loc[df.filename == "a.txt", "rule_ids"].item() == ""
    assert list(df["file_type"]) == ["txt", "csv", "json", "txt"]


def test_risk_seviyesi_dagilimi(df):
    table = risk_level_distribution(df)
    assert list(table.index) == ["LOW", "MEDIUM", "HIGH"]
    assert table["count"].tolist() == [2, 1, 1]
    assert table["percent"].tolist() == [50.0, 25.0, 25.0]


def test_risk_seviyesi_eksik_seviye_sifir():
    df = results_to_frame([ScanResult("a.txt", [], 0, "LOW", decision="ALLOW")])
    assert risk_level_distribution(df)["count"].tolist() == [1, 0, 0]


def test_hassas_veri_turu_dagilimi(df):
    table = data_type_distribution(df)
    assert table.loc["EMAIL", "documents"] == 2
    assert table.loc["EMAIL", "total_count"] == 3
    assert table.loc["PHONE", "total_count"] == 3
    assert table.loc["SECRET_KEYWORD", "documents"] == 0
    assert table["documents"].is_monotonic_decreasing


def test_dosya_turune_gore(df):
    table = file_type_summary(df)
    assert list(table.index) == ["txt", "csv", "json"]
    assert table.loc["txt", "documents"] == 2
    assert table.loc["txt", "mean_risk"] == 25.0
    assert table.loc["json", "HIGH"] == 1
    assert table.loc["csv", "HIGH"] == 0


def test_en_sik_kurallar(df, results):
    table = top_rules(df, rule_names(results))
    assert list(table.index) == ["R001", "R002", "R003"] or table.index[0] == "R001"
    assert table.loc["R001", "documents"] == 2
    assert table.loc["R001", "rule_name"] == "EMAIL kuralı"


def test_karar_dagilimi(df):
    table = decision_distribution(df)
    assert list(table.index) == ["ALLOW", "REVIEW", "QUARANTINE"]
    assert table["count"].tolist() == [2, 1, 1]


def test_grafikler_ve_tablolar_kaydedilir(df, results, tmp_path):
    names = rule_names(results)
    pngs = plot_all(df, tmp_path, names)
    csvs = save_tables(df, tmp_path, names)
    assert len(pngs) == 5 and len(csvs) == 5
    for path in pngs:
        assert path.suffix == ".png"
        assert path.read_bytes()[:4] == b"\x89PNG"
    pd.read_csv(csvs[0])


def test_bos_sonuc_cokmez(tmp_path):
    df = results_to_frame([])
    assert risk_level_distribution(df)["count"].sum() == 0
    assert top_rules(df).empty


def test_uretilen_veriyle_uctan_uca(tmp_path):
    docs = tmp_path / "documents"
    labels = generate_dataset(60, seed=3, output_dir=docs, labels_path=tmp_path / "l.csv")
    results = scan_directory(docs)
    assert len(results) == 60

    df, _ = run(docs, tmp_path / "out")
    assert len(df) == 60
    assert len(list((tmp_path / "out").glob("*.png"))) == 5

    by_name = df.set_index("filename")
    for row in labels:
        assert by_name.loc[row["filename"], "EMAIL"] == row["email_count"]
        assert by_name.loc[row["filename"], "CARD_LIKE"] == row["card_count"]


def test_safe_dokumanlar_dusuk_risk(tmp_path):
    """Yanlış pozitif olmayan SAFE dokümanların hepsi LOW / ALLOW olmalı."""
    docs = tmp_path / "documents"
    labels = generate_dataset(60, seed=4, output_dir=docs, labels_path=tmp_path / "l.csv")
    df = results_to_frame(scan_directory(docs)).set_index("filename")
    for row in labels:
        if row["label"] == "SAFE" and not row["false_positive"]:
            assert df.loc[row["filename"], "risk_level"] == "LOW", row["filename"]
            assert df.loc[row["filename"], "decision"] == "ALLOW", row["filename"]


def test_yuklenen_dosyalar_analize_girmez(tmp_path):
    docs = tmp_path / "documents"
    generate_dataset(10, seed=6, output_dir=docs, labels_path=tmp_path / "l.csv")
    (docs / "yuklenen_deneme.txt").write_text("iletisim: ali.veli@ornekmail.com", encoding="utf-8")
    names = [r.filename for r in scan_directory(docs)]
    assert len(names) == 10
    assert not any(n.startswith("yuklenen_") for n in names)