# MASTER_PROMPT — Insurance Cost Prediction

## Goal
Build an Actuarial Medical Insurance Cost Predictor trained on the real Kaggle Medical Cost Personal dataset (`mirichoi0218/insurance`), capturing non-linear `smoker × BMI × age` risk interactions with 5-fold CV benchmarking, counterfactual savings analysis, and a Three.js 3D Risk & Cost Manifold.

## Architecture
- `scripts/fetch_data.py`: Downloads `mirichoi0218/insurance` via `kagglehub`.
- `src/insurance_engine.py`: Engineers interaction features, runs 5-fold CV across `Ridge`, `RandomForestRegressor`, and `GradientBoostingRegressor`, and exports `data/processed/`.
- `app.py`: FastAPI server exposing `/`, `/api/health`, `/api/metrics`, `/api/quote`.
- `templates/index.html`, `static/css/insurance.css`, `static/js/insurance3d.js`, `static/js/insurance.js`: Dark-first Actuarial Studio UI with Three.js 3D manifold and Chart.js risk breakdowns.
- `tests/test_insurance.py`: FastAPI TestClient verification.
