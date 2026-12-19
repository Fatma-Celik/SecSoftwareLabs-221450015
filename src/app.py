"""DLP Doküman Risk Analizörü - Streamlit web arayüzü (iş paketi 13).

Arayüz yalnızca REST API'yi çağırır; src/ içindeki modülleri içe aktarmaz.

Çalıştırma (iki ayrı terminalde):
    uvicorn src.api:app --reload
    streamlit run src/app.py --server.port 8501

API adresi DLP_API_URL ortam değişkeniyle değiştirilebilir
(varsayılan http://127.0.0.1:8000).
"""

from __future__ import annotations

import os

import requests

API_URL = os.environ.get("DLP_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 30

RISK_LEVELS = ["LOW", "MEDIUM", "HIGH"]
DECISIONS = ["ALLOW", "REVIEW", "QUARANTINE"]
FILE_TYPES = ["txt", "csv", "json"]
FINDING_LABELS = {
    "EMAIL": "E-posta",
    "PHONE": "Telefon",
    "CARD_LIKE": "Kart benzeri numara",
    "SECRET_KEYWORD": "Gizlilik kelimesi",
}
DECISION_LABELS = {
    "ALLOW": "ALLOW · izin verildi",
    "REVIEW": "REVIEW · incelenmeli",
    "QUARANTINE": "QUARANTINE · karantinaya alındı",
}
STATUS_MESSAGES = {
    403: "Erişim reddedildi. Dosya izin verilen klasörün dışında olabilir ya da türü veya boyutu uygun değil.",
    404: "Dosya bulunamadı. Adı yanlış yazılmış ya da dosya karantinaya taşınmış olabilir.",
    413: "Dosya çok büyük.",
    415: "Bu dosya türü desteklenmiyor. Yalnızca .txt, .csv ve .json taranabilir.",
    422: "Dosya okunamadı. İçerik bozuk ya da uzantısıyla uyuşmuyor olabilir.",
}


class ApiError(Exception):
    """API'den hata dönünce ya da API'ye ulaşılamayınca fırlatılır."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def error_message(status: int, detail: object) -> str:
    """HTTP hata kodunu kullanıcının anlayacağı bir mesaja çevirir."""
    base = STATUS_MESSAGES.get(status, f"Beklenmeyen bir hata oluştu (HTTP {status}).")
    if isinstance(detail, list):
        detail = ", ".join(str(d.get("msg", d)) if isinstance(d, dict) else str(d) for d in detail)
    return f"{base} Ayrıntı: {detail}" if detail else base


def _request(method: str, path: str, **kwargs) -> object:
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError(
            f"API'ye ulaşılamıyor ({API_URL}). API'nin çalıştığından emin olun: "
            "uvicorn src.api:app --reload"
        ) from None
    if not response.ok:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None
        raise ApiError(error_message(response.status_code, detail), response.status_code)
    return response.json()


def get_health() -> bool:
    try:
        return _request("GET", "/api/health").get("status") == "ok"
    except ApiError:
        return False


def get_documents() -> list[str]:
    return _request("GET", "/api/documents")


def get_stats() -> dict:
    return _request("GET", "/api/stats")


def get_incidents() -> list[dict]:
    return _request("GET", "/api/incidents")


def scan_file(filename: str) -> dict:
    return _request("POST", "/api/scan", json={"filename": filename})


def upload_file(name: str, content: bytes) -> dict:
    return _request("POST", "/api/upload", files={"dosya": (name, content)})


def find_incident(filename: str, incidents: list[dict]) -> dict | None:
    """Olaylar listesinde dosyanın en son kaydını bulur."""
    matches = [i for i in incidents if i.get("filename") == filename]
    return matches[-1] if matches else None


def incident_to_result(incident: dict) -> dict:
    """Olay kaydını sonuç ekranında gösterilecek biçime çevirir.

    Olay kayıtlarında risk seviyesi, ML tahmini ve gerekçe bulunmaz.
    """
    counts: dict[str, int] = {}
    for ftype in incident.get("finding_types", []):
        counts[ftype] = counts.get(ftype, 0) + 1
    return {
        "filename": incident.get("filename"),
        "risk_score": incident.get("risk_score"),
        "risk_level": None,
        "decision": incident.get("decision"),
        "ml_prediction": None,
        "decision_reason": None,
        "scanned_at": incident.get("scanned_at"),
        "findings": [
            {"rule_id": "", "finding_type": t, "finding_count": None, "severity": "", "reason": ""}
            for t in counts
        ],
        "from_incidents": True,
    }


def lookup_file(filename: str) -> dict:
    """Dosyayı tarar; karantinadaysa (404) sonucu olay kayıtlarından getirir."""
    try:
        return scan_file(filename)
    except ApiError as exc:
        if exc.status != 404:
            raise
        incident = find_incident(filename, get_incidents())
        if incident is None:
            raise
        return incident_to_result(incident)


def rule_label(decision: str | None) -> str | None:
    """Kural kararını ML etiketleriyle karşılaştırılabilir hale getirir (MEDIUM ve üstü SENSITIVE)."""
    if decision is None:
        return None
    return "SAFE" if decision == "ALLOW" else "SENSITIVE"


def distribution(counts: dict | None, order: list[str], labels: dict | None = None) -> list[dict]:
    """Sayım sözlüğünü sabit sırada grafik satırlarına çevirir."""
    counts = counts or {}
    keys = order + [k for k in counts if k not in order]
    return [{"kategori": (labels or {}).get(k, k), "sayı": counts.get(k, 0)} for k in keys]


def render_result(st, result: dict) -> None:
    decision = result.get("decision")
    st.subheader(result.get("filename") or "Sonuç")

    if result.get("from_incidents"):
        st.info("Dosya karantinaya taşındığı için sonuç olay kayıtlarından gösteriliyor. "
                "Bu kayıtlarda risk seviyesi, ML tahmini ve gerekçe bulunmaz.")

    message = DECISION_LABELS.get(decision, decision or "-")
    if decision == "QUARANTINE":
        st.error(f"Karar: {message}")
    elif decision == "REVIEW":
        st.warning(f"Karar: {message}")
    else:
        st.success(f"Karar: {message}")

    col1, col2, col3, col4 = st.columns(4)
    score = result.get("risk_score")
    col1.metric("Risk skoru", f"{score} / 100" if score is not None else "-")
    col2.metric("Risk seviyesi", result.get("risk_level") or "-")
    col3.metric("Kural kararı", decision or "-")
    col4.metric("ML tahmini", result.get("ml_prediction") or "-")
    if isinstance(score, int):
        st.progress(max(0, min(100, score)) / 100)

    ml = result.get("ml_prediction")
    rule = rule_label(decision)
    if ml and rule:
        if ml == rule:
            st.caption(f"Kural ve ML aynı sonuca vardı: {rule}.")
        else:
            st.caption(f"Kural ve ML farklı karar verdi: kurala göre {rule}, ML'e göre {ml}. "
                       "(Kural tarafında MEDIUM ve üstü SENSITIVE sayılır.)")

    findings = result.get("findings") or []
    st.markdown("**Bulgular**")
    if not findings:
        st.write("Hassas veri bulgusu yok.")
    else:
        rows = [{
            "Kural": f.get("rule_id", ""),
            "Veri türü": FINDING_LABELS.get(f.get("finding_type"), f.get("finding_type")),
            "Sayı": f.get("finding_count") if f.get("finding_count") is not None else "-",
            "Önem": f.get("severity", ""),
            "Gerekçe": f.get("reason", ""),
        } for f in findings]
        st.dataframe(rows, hide_index=True, use_container_width=True)
        st.caption("Bulunan değerlerin kendisi gösterilmez; yalnızca türü ve sayısı raporlanır.")

    if result.get("decision_reason"):
        st.markdown(f"**Gerekçe:** {result['decision_reason']}")
    if result.get("scanned_at"):
        st.caption(f"Tarama zamanı: {str(result['scanned_at']).replace('T', ' ')}")


STATUS_COLORS = {
    "LOW": "#2e9e5b", "ALLOW": "#2e9e5b",
    "MEDIUM": "#d99a00", "REVIEW": "#d99a00",
    "HIGH": "#d64545", "QUARANTINE": "#d64545",
}
NEUTRAL_COLOR = "#4c8fe0"


def chart_rows(rows: list[dict], colors: dict | None = None) -> list[dict]:
    """Grafik satırlarına yüzde, çubuk etiketi ve renk ekler."""
    total = sum(r["sayı"] for r in rows) or 1
    result = []
    for r in rows:
        percent = round(r["sayı"] / total * 100)
        result.append({
            **r,
            "oran": percent,
            "etiket": f"{r['sayı']}  (%{percent})",
            "renk": (colors or {}).get(r["kategori"], NEUTRAL_COLOR),
        })
    return result


def _text_color(st) -> str:
    try:
        return "#e8e8e8" if st.context.theme.type == "dark" else "#31333f"
    except Exception:
        return "#8a8a8a"


def bar_chart(st, title: str, rows: list[dict], colors: dict | None = None, note: str = "") -> None:
    import altair as alt
    import pandas as pd

    frame = pd.DataFrame(chart_rows(rows, colors))
    order = list(frame["kategori"])
    upper = max(int(frame["sayı"].max()), 1) * 1.3

    with st.container(border=True):
        st.markdown(f"**{title}**")
        base = alt.Chart(frame).encode(
            y=alt.Y("kategori:N", sort=order, title=None,
                    axis=alt.Axis(ticks=False, domain=False, labelPadding=8, labelLimit=200)),
        )
        bars = base.mark_bar(cornerRadiusEnd=4, size=22).encode(
            x=alt.X("sayı:Q", title=None, axis=None, scale=alt.Scale(domain=[0, upper])),
            color=alt.Color("renk:N", scale=None, legend=None),
            tooltip=[alt.Tooltip("kategori:N", title="Kategori"),
                     alt.Tooltip("sayı:Q", title="Sayı"),
                     alt.Tooltip("oran:Q", title="Yüzde")],
        )
        labels = base.mark_text(align="left", dx=6, fontSize=13, color=_text_color(st)).encode(
            x="sayı:Q", text="etiket:N",
        )
        chart = (bars + labels).properties(height=36 * len(frame) + 10).configure_view(strokeWidth=0)
        st.altair_chart(chart, use_container_width=True)
        if note:
            st.caption(note)


def kpi(st, label: str, value: object) -> None:
    with st.container(border=True):
        st.metric(label, value)


def show_error(st, exc: ApiError) -> None:
    st.error(str(exc))


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="DLP Doküman Risk Analizörü", layout="wide")
    st.title("DLP Doküman Risk Analizörü")

    healthy = get_health()
    if healthy:
        st.caption(f"API çalışıyor: {API_URL}")
    else:
        st.error(f"API'ye ulaşılamıyor ({API_URL}). Önce API'yi başlatın: uvicorn src.api:app --reload")

    query_file = st.query_params.get("file")
    if query_file and healthy:
        if st.session_state.get("query_file") != query_file:
            st.session_state["query_file"] = query_file
            try:
                st.session_state["result"] = lookup_file(query_file)
                st.session_state["error"] = None
            except ApiError as exc:
                st.session_state["result"] = None
                st.session_state["error"] = str(exc)

    tab_scan, tab_stats, tab_incidents = st.tabs(["Tarama", "İstatistikler", "Olaylar"])

    with tab_scan:
        left, right = st.columns([1, 2])
        with left:
            st.markdown("**Dosya adıyla tara**")
            only_uploaded = st.checkbox(
                "Yalnızca yüklenen dosyaları listele", value=True,
                help="Veri setindeki bir doküman QUARANTINE alırsa klasörden karantinaya taşınır. "
                     "Eğitim verisini korumak için varsayılan olarak yalnızca yüklenen dosyalar listelenir.",
            )
            documents: list[str] = []
            if healthy:
                try:
                    documents = get_documents()
                except ApiError as exc:
                    show_error(st, exc)
            if only_uploaded:
                documents = [d for d in documents if d.startswith("yuklenen_")]
            choice = st.selectbox("Taranabilir dosyalar", [""] + documents,
                                  format_func=lambda d: d or "Listeden seçin")
            typed = st.text_input("ya da dosya adını yazın", placeholder="ornek.txt")
            filename = (typed or choice or "").strip()
            if st.button("Tara", type="primary", disabled=not (healthy and filename)):
                try:
                    st.session_state["result"] = lookup_file(filename)
                    st.session_state["error"] = None
                except ApiError as exc:
                    st.session_state["result"] = None
                    st.session_state["error"] = str(exc)

            st.divider()
            st.markdown("**Dosya yükleyerek tara**")
            uploaded = st.file_uploader("TXT, CSV veya JSON", type=["txt", "csv", "json"])
            if st.button("Yükle ve tara", disabled=not (healthy and uploaded)):
                try:
                    st.session_state["result"] = upload_file(uploaded.name, uploaded.getvalue())
                    st.session_state["error"] = None
                except ApiError as exc:
                    st.session_state["result"] = None
                    st.session_state["error"] = str(exc)

        with right:
            if st.session_state.get("error"):
                st.error(st.session_state["error"])
            elif st.session_state.get("result"):
                render_result(st, st.session_state["result"])
            else:
                st.info("Bir dosya seçip Tara'ya basın ya da dosya yükleyin.")

    with tab_stats:
        if healthy:
            try:
                stats = get_stats()
            except ApiError as exc:
                show_error(st, exc)
            else:
                decisions = stats.get("decisions") or {}
                k1, k2, k3, k4 = st.columns(4)
                with k1:
                    kpi(st, "Toplam tarama", stats.get("total_scans", 0))
                with k2:
                    kpi(st, "ALLOW", decisions.get("ALLOW", 0))
                with k3:
                    kpi(st, "REVIEW", decisions.get("REVIEW", 0))
                with k4:
                    kpi(st, "QUARANTINE", decisions.get("QUARANTINE", 0))

                if not stats.get("total_scans"):
                    st.info("Henüz tarama yapılmadı. Tarama sekmesinden bir dosya tarayın.")
                else:
                    c1, c2 = st.columns(2)
                    with c1:
                        bar_chart(st, "Risk seviyesi dağılımı",
                                  distribution(stats.get("risk_levels"), RISK_LEVELS), STATUS_COLORS)
                        bar_chart(st, "Veri türü dağılımı",
                                  distribution(stats.get("finding_types"), list(FINDING_LABELS), FINDING_LABELS),
                                  note="Her taramada bulunan veri türleri sayılır.")
                    with c2:
                        bar_chart(st, "Karar dağılımı",
                                  distribution(stats.get("decisions"), DECISIONS), STATUS_COLORS)
                        bar_chart(st, "Dosya türü dağılımı",
                                  distribution(stats.get("file_types"), FILE_TYPES))

    with tab_incidents:
        if healthy:
            try:
                incidents = get_incidents()
            except ApiError as exc:
                show_error(st, exc)
            else:
                if not incidents:
                    st.info("Henüz REVIEW ya da QUARANTINE kararı alan tarama yok.")
                else:
                    rows = [{
                        "Dosya": i.get("filename"),
                        "Skor": i.get("risk_score"),
                        "Karar": i.get("decision"),
                        "Veri türleri": ", ".join(
                            sorted({FINDING_LABELS.get(t, t) for t in i.get("finding_types", [])})),
                        "Zaman": str(i.get("scanned_at", "")).replace("T", " "),
                    } for i in reversed(incidents)]
                    st.dataframe(rows, hide_index=True, use_container_width=True)


if __name__ == "__main__":
    main()