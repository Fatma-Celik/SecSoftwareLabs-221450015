"""DLP analizörünün REST API'si."""

from fastapi import FastAPI

app = FastAPI(title="DLP Doküman Risk Analizörü")


@app.get("/api/health")
def health():
    """API'nin çalıştığını kontrol etmek için."""
    return {"status": "ok"}