"""Superfície HTTP inicial; rotas de negócio serão adicionadas com persistência."""

from fastapi import FastAPI

app = FastAPI(title="NEXORA API", version="0.1.0")


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": app.version}
