# Insurance Cost Prediction

Actuarial Medical Insurance Cost Predictor trained on the real Kaggle Medical Cost Personal dataset (`mirichoi0218/insurance`), featuring interaction-aware regression (`smoker × BMI × age`), 5-fold CV benchmarking across Ridge, RandomForest, and GradientBoosting, counterfactual savings analysis, and a Three.js 3D Risk & Cost Manifold.

## Quickstart
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.insurance_engine
uvicorn app:app --host 127.0.0.1 --port 8025
```

## Verification
```bash
python -m pytest -v
```
