from __future__ import annotations

from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_health_and_metrics():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["records"] == 1338
    assert data["cv_r2"] > 0.80

    mres = client.get("/api/metrics")
    assert mres.status_code == 200
    mdata = mres.json()
    assert len(mdata["benchmarks"]) == 3
    assert len(mdata["points_3d"]) == 1338


def test_quote_smoker_vs_nonsmoker():
    base = {
        "age": 38,
        "sex": "female",
        "bmi": 32.5,
        "children": 2,
        "region": "southeast",
    }
    res_no = client.post("/api/quote", json={**base, "smoker": "no"}).json()
    res_yes = client.post("/api/quote", json={**base, "smoker": "yes"}).json()
    assert res_yes["annual_charges"] > res_no["annual_charges"] * 2.0
    assert res_yes["quit_smoking_savings"] > 10000.0
