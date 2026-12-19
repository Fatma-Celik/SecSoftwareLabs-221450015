from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.models import Document, ScanResult
from src.parser import get_file_type, parse_directory
from src.scoring import assess_document

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DOCUMENTS_DIR = PROJECT_ROOT / "data" / "documents"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"
UPLOAD_PREFIX = "yuklenen_"

RISK_LEVELS = ["LOW", "MEDIUM", "HIGH"]
DECISIONS = ["ALLOW", "REVIEW", "QUARANTINE"]
FILE_TYPES = ["txt", "csv", "json"]
FINDING_TYPES = {
    "EMAIL": "E-posta",
    "PHONE": "Telefon",
    "CARD_LIKE": "Kart benzeri numara",
    "SECRET_KEYWORD": "Gizlilik kelimesi",
}

AssessFn = Callable[[Document], ScanResult]


def scan_directory(documents_dir: Path = DEFAULT_DOCUMENTS_DIR,
                   assess: AssessFn = assess_document) -> list[ScanResult]:
    """Klasördeki dokümanları okur ve Tahir'in skorlamasından geçirir.

    Okunamayan (bozuk) dosyalar ve API'den yüklenen (yuklenen_ ile başlayan)
    dosyalar atlanır; analiz yalnızca veri setindeki dokümanlarla yapılır.
    """
    documents, _errors = parse_directory(documents_dir)
    documents = [d for d in documents if not d.filename.startswith(UPLOAD_PREFIX)]
    return [assess(doc) for doc in documents]


def results_to_frame(results: Iterable[ScanResult]) -> pd.DataFrame:
    
    rows = []
    for result in results:
        counts = {t: 0 for t in FINDING_TYPES}
        for f in result.findings:
            counts[f.finding_type] = counts.get(f.finding_type, 0) + f.finding_count
        rows.append({
            "filename": result.filename,
            "file_type": get_file_type(result.filename),
            "risk_score": result.risk_score,
            "risk_level": result.risk_level,
            "decision": result.decision,
            **counts,
            "total_findings": sum(counts.values()),
            "rule_ids": ";".join(sorted({f.rule_id for f in result.findings})),
        })
    columns = ["filename", "file_type", "risk_score", "risk_level", "decision",
               *FINDING_TYPES, "total_findings", "rule_ids"]
    return pd.DataFrame(rows, columns=columns)


def rule_names(results: Iterable[ScanResult]) -> dict[str, str]:
    """Bulgulardan rule_id -> rule_name eşlemesi çıkarır."""
    return {f.rule_id: f.rule_name for r in results for f in r.findings}


def _with_percent(counts: pd.Series, total: int) -> pd.DataFrame:
    frame = counts.rename("count").to_frame()
    frame["percent"] = (frame["count"] / total * 100).round(1) if total else 0.0
    return frame


def risk_level_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Analiz 1: risk seviyelerine göre doküman sayısı ve yüzdesi."""
    counts = df["risk_level"].value_counts().reindex(RISK_LEVELS, fill_value=0)
    counts.index.name = "risk_level"
    return _with_percent(counts, len(df))


def data_type_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Analiz 2: her hassas veri türünün kaç dokümanda ve toplam kaç kez geçtiği."""
    rows = []
    for ftype, label in FINDING_TYPES.items():
        rows.append({
            "finding_type": ftype,
            "label": label,
            "documents": int((df[ftype] > 0).sum()),
            "total_count": int(df[ftype].sum()),
        })
    frame = pd.DataFrame(rows).set_index("finding_type")
    frame["percent_of_documents"] = (
        (frame["documents"] / len(df) * 100).round(1) if len(df) else 0.0
    )
    return frame.sort_values("documents", ascending=False)


def file_type_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Analiz 3: dosya türüne göre doküman sayısı, ortalama risk ve seviye dağılımı."""
    order = [t for t in FILE_TYPES if t in set(df["file_type"])] + \
            sorted(set(df["file_type"]) - set(FILE_TYPES))
    grouped = df.groupby("file_type")
    summary = pd.DataFrame({
        "documents": grouped.size(),
        "mean_risk": grouped["risk_score"].mean().round(1),
        "max_risk": grouped["risk_score"].max(),
    }).reindex(order)
    levels = pd.crosstab(df["file_type"], df["risk_level"]).reindex(
        index=order, columns=RISK_LEVELS, fill_value=0)
    summary.index.name = "file_type"
    return summary.join(levels)


def top_rules(df: pd.DataFrame, names: dict[str, str] | None = None) -> pd.DataFrame:
    """Analiz 4: kuralların kaç dokümanda tetiklendiği, çoktan aza."""
    exploded = df["rule_ids"].str.split(";").explode()
    exploded = exploded[exploded.astype(bool)]
    counts = exploded.value_counts()
    frame = counts.rename("documents").to_frame()
    frame.index.name = "rule_id"
    frame["rule_name"] = [(names or {}).get(rid, rid) for rid in frame.index]
    frame["percent_of_documents"] = (
        (frame["documents"] / len(df) * 100).round(1) if len(df) else 0.0
    )
    return frame[["rule_name", "documents", "percent_of_documents"]]


def decision_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Analiz 5 (isteğe bağlı): kararlara göre doküman sayısı ve yüzdesi."""
    counts = df["decision"].value_counts().reindex(DECISIONS, fill_value=0)
    counts.index.name = "decision"
    return _with_percent(counts, len(df))


BAR_COLOR = "#257de0"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID_COLOR = "#e5e5e5"


def _bar_chart(labels: list[str], values: list[float], title: str, value_label: str,
               path: Path, horizontal: bool = False, fmt: str = "{:.0f}") -> Path:
    fig, ax = plt.subplots(figsize=(7, 4) if not horizontal else (7, 0.6 * len(labels) + 1.6),
                           dpi=150)
    if horizontal:
        labels, values = labels[::-1], values[::-1]
        bars = ax.barh(labels, values, color=BAR_COLOR, height=0.6)
        ax.set_xlabel(value_label, color=TEXT_SECONDARY)
        ax.xaxis.grid(True, color=GRID_COLOR, linewidth=0.8)
        top = max(values, default=0) or 1
        ax.set_xlim(0, top * 1.15)
        for bar, v in zip(bars, values):
            ax.text(bar.get_width() + top * 0.01, bar.get_y() + bar.get_height() / 2,
                    fmt.format(v), va="center", ha="left", color=TEXT_PRIMARY, fontsize=9)
    else:
        bars = ax.bar(labels, values, color=BAR_COLOR, width=0.6)
        ax.set_ylabel(value_label, color=TEXT_SECONDARY)
        ax.yaxis.grid(True, color=GRID_COLOR, linewidth=0.8)
        top = max(values, default=0) or 1
        ax.set_ylim(0, top * 1.15)
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + top * 0.01,
                    fmt.format(v), ha="center", va="bottom", color=TEXT_PRIMARY, fontsize=9)

    ax.set_axisbelow(True)
    ax.set_title(title, loc="left", color=TEXT_PRIMARY, fontsize=12, pad=12)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID_COLOR)
    ax.tick_params(colors=TEXT_SECONDARY)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_all(df: pd.DataFrame, output_dir: Path = DEFAULT_OUTPUT_DIR,
             names: dict[str, str] | None = None) -> list[Path]:
    """Beş analizin grafiklerini output_dir'e PNG olarak kaydeder."""
    output_dir = Path(output_dir)
    n = len(df)
    paths = []

    risk = risk_level_distribution(df)
    paths.append(_bar_chart(
        list(risk.index), risk["count"].tolist(),
        f"Risk seviyesi dağılımı ({n} doküman)", "Doküman sayısı",
        output_dir / "1_risk_seviyesi_dagilimi.png"))

    types = data_type_distribution(df)
    paths.append(_bar_chart(
        types["label"].tolist(), types["documents"].tolist(),
        "Hassas veri türü dağılımı", "Bu türü içeren doküman sayısı",
        output_dir / "2_hassas_veri_turu_dagilimi.png", horizontal=True))

    files = file_type_summary(df)
    paths.append(_bar_chart(
        [f"{t}\n({c} doküman)" for t, c in zip(files.index, files["documents"])],
        files["mean_risk"].tolist(),
        "Dosya türüne göre ortalama risk skoru", "Ortalama risk skoru (0–100)",
        output_dir / "3_dosya_turune_gore_risk.png", fmt="{:.1f}"))

    rules = top_rules(df, names)
    paths.append(_bar_chart(
        [f"{rid} {name}" if name != rid else rid
         for rid, name in zip(rules.index, rules["rule_name"])],
        rules["documents"].tolist(),
        "En sık tetiklenen kurallar", "Kuralın tetiklendiği doküman sayısı",
        output_dir / "4_en_sik_tetiklenen_kurallar.png", horizontal=True))

    decisions = decision_distribution(df)
    paths.append(_bar_chart(
        list(decisions.index), decisions["count"].tolist(),
        f"Karar dağılımı ({n} doküman)", "Doküman sayısı",
        output_dir / "5_karar_dagilimi.png"))

    return paths


def save_tables(df: pd.DataFrame, output_dir: Path = DEFAULT_OUTPUT_DIR,
                names: dict[str, str] | None = None) -> list[Path]:
    """Analiz tablolarını CSV olarak kaydeder (README ve sunum için)."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    tables = {
        "1_risk_seviyesi_dagilimi.csv": risk_level_distribution(df),
        "2_hassas_veri_turu_dagilimi.csv": data_type_distribution(df),
        "3_dosya_turune_gore_risk.csv": file_type_summary(df),
        "4_en_sik_tetiklenen_kurallar.csv": top_rules(df, names),
        "5_karar_dagilimi.csv": decision_distribution(df),
    }
    paths = []
    for name, table in tables.items():
        path = output_dir / name
        table.to_csv(path, encoding="utf-8")
        paths.append(path)
    return paths


def run(documents_dir: Path = DEFAULT_DOCUMENTS_DIR, output_dir: Path = DEFAULT_OUTPUT_DIR,
        assess: AssessFn = assess_document) -> tuple[pd.DataFrame, dict[str, str]]:
    """Tarar, analiz eder, grafik ve tabloları kaydeder.

    Sonuç tablosunu ve rule_id -> rule_name eşlemesini döndürür.
    """
    results = scan_directory(documents_dir, assess)
    df = results_to_frame(results)
    names = rule_names(results)
    plot_all(df, output_dir, names)
    save_tables(df, output_dir, names)
    return df, names


def main() -> None:
    pd.set_option("display.width", 140)
    pd.set_option("display.max_columns", None)
    df, names = run()
    print(f"{len(df)} doküman analiz edildi.\n")
    print("1. Risk seviyesi dağılımı\n", risk_level_distribution(df), "\n")
    print("2. Hassas veri türü dağılımı\n", data_type_distribution(df), "\n")
    print("3. Dosya türüne göre dağılım ve ortalama risk\n", file_type_summary(df), "\n")
    print("4. En sık tetiklenen kurallar\n", top_rules(df, names), "\n")
    print("5. Karar dağılımı\n", decision_distribution(df), "\n")
    print(f"Grafikler ve tablolar: {DEFAULT_OUTPUT_DIR}")


if __name__ == "__main__":
    main()