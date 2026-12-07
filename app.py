from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from src.insurance_engine import InsuranceService

PROJECT_ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Insurance Cost Prediction", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(PROJECT_ROOT / "static")), name="static")
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates"))

_service: InsuranceService | None = None


def get_service() -> InsuranceService:
    global _service
    if _service is None:
        _service = InsuranceService(PROJECT_ROOT)
    return _service


class QuoteRequest(BaseModel):
    age: int = Field(ge=18, le=100)
    sex: str = Field(pattern="^(male|female)$")
    bmi: float = Field(ge=12.0, le=60.0)
    children: int = Field(ge=0, le=10)
    smoker: str = Field(pattern="^(yes|no)$")
    region: str


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    svc = get_service()
    return templates.TemplateResponse(request, "index.html", {"metrics": svc.metrics})


@app.get("/api/health")
async def health():
    svc = get_service()
    return {
        "status": "ok",
        "records": svc.metrics["total_records"],
        "best_model": svc.metrics["best_model"],
        "cv_r2": svc.metrics["cv_r2"],
    }


@app.get("/api/metrics")
async def metrics():
    svc = get_service()
    return JSONResponse(svc.metrics)


@app.post("/api/quote")
async def quote(payload: QuoteRequest):
    svc = get_service()
    return svc.quote(
        age=payload.age,
        sex=payload.sex,
        bmi=payload.bmi,
        children=payload.children,
        smoker=payload.smoker,
        region=payload.region,
    )
