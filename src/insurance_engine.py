from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def _add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["smoker_flag"] = (out["smoker"].astype(str).str.lower() == "yes").astype(float)
    out["obese_flag"] = (out["bmi"] >= 30.0).astype(float)
    out["smoker_x_bmi"] = out["smoker_flag"] * out["bmi"]
    out["smoker_x_obese"] = out["smoker_flag"] * out["obese_flag"]
    out["age_sq"] = (out["age"] ** 2) / 100.0
    return out


def build_insurance_artifacts(project_root: Path) -> dict[str, Any]:
    raw_csv = project_root / "data" / "raw" / "insurance.csv"
    if not raw_csv.exists():
        raise FileNotFoundError(f"Missing raw insurance CSV at {raw_csv}. Run scripts/fetch_data.py first.")

    proc_dir = project_root / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(raw_csv).dropna().reset_index(drop=True)
    feat_df = _add_features(df)

    cat_cols = ["sex", "smoker", "region"]
    num_cols = ["age", "bmi", "children", "smoker_flag", "obese_flag", "smoker_x_bmi", "smoker_x_obese", "age_sq"]
    X = feat_df[cat_cols + num_cols]
    y = feat_df["charges"].to_numpy(dtype=np.float64)

    pre = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ("num", StandardScaler(), num_cols),
        ]
    )

    candidates = {
        "Ridge": Ridge(alpha=1.0),
        "RandomForestRegressor": RandomForestRegressor(n_estimators=220, max_depth=8, random_state=42),
        "GradientBoostingRegressor": GradientBoostingRegressor(
            n_estimators=180, max_depth=3, learning_rate=0.05, random_state=42
        ),
    }

    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    benchmarks: list[dict[str, Any]] = []
    best_name = ""
    best_rmse = float("inf")
    best_pipe: Pipeline | None = None

    for name, est in candidates.items():
        pipe = Pipeline([("prep", pre), ("reg", est)])
        cv = cross_validate(
            pipe,
            X,
            y,
            cv=kf,
            scoring={
                "mae": "neg_mean_absolute_error",
                "rmse": "neg_root_mean_squared_error",
                "r2": "r2",
            },
        )
        mae = float(-cv["test_mae"].mean())
        rmse = float(-cv["test_rmse"].mean())
        r2 = float(cv["test_r2"].mean())
        benchmarks.append(
            {
                "model": name,
                "cv_mae": round(mae, 2),
                "cv_rmse": round(rmse, 2),
                "cv_r2": round(r2, 4),
            }
        )
        if rmse < best_rmse:
            best_rmse = rmse
            best_name = name
            best_pipe = pipe

    assert best_pipe is not None
    best_pipe.fit(X, y)
    best_bench = next(b for b in benchmarks if b["model"] == best_name)

    # EDA summaries
    smoker_yes = df[df["smoker"] == "yes"]["charges"]
    smoker_no = df[df["smoker"] == "no"]["charges"]
    reg_grp = df.groupby("region", as_index=False).agg(
        count=("charges", "count"),
        avg_charges=("charges", "mean"),
        avg_bmi=("bmi", "mean"),
    )
    regional_stats = [
        {
            "region": str(r["region"]),
            "count": int(r["count"]),
            "avg_charges": round(float(r["avg_charges"]), 2),
            "avg_bmi": round(float(r["avg_bmi"]), 2),
        }
        for _, r in reg_grp.iterrows()
    ]

    # BMI band vs smoker EDA
    df["bmi_band"] = pd.cut(
        df["bmi"],
        bins=[0, 18.5, 25.0, 30.0, 100.0],
        labels=["Underweight", "Normal", "Overweight", "Obese (30+)"],
    )
    band_rows = []
    for band in ["Underweight", "Normal", "Overweight", "Obese (30+)"]:
        sub = df[df["bmi_band"] == band]
        s_yes = sub[sub["smoker"] == "yes"]["charges"]
        s_no = sub[sub["smoker"] == "no"]["charges"]
        band_rows.append(
            {
                "band": band,
                "smoker_avg": round(float(s_yes.mean()), 2) if len(s_yes) else 0.0,
                "nonsmoker_avg": round(float(s_no.mean()), 2) if len(s_no) else 0.0,
            }
        )

    points_3d = [
        {
            "age": int(r["age"]),
            "bmi": round(float(r["bmi"]), 2),
            "charges": round(float(r["charges"]), 2),
            "smoker": str(r["smoker"]),
            "region": str(r["region"]),
            "children": int(r["children"]),
        }
        for _, r in df.iterrows()
    ]

    metrics = {
        "dataset": "mirichoi0218/insurance",
        "total_records": int(len(df)),
        "best_model": best_name,
        "cv_mae": best_bench["cv_mae"],
        "cv_rmse": best_bench["cv_rmse"],
        "cv_r2": best_bench["cv_r2"],
        "benchmarks": benchmarks,
        "avg_charge_overall": round(float(df["charges"].mean()), 2),
        "avg_charge_smoker": round(float(smoker_yes.mean()), 2),
        "avg_charge_nonsmoker": round(float(smoker_no.mean()), 2),
        "smoker_multiplier": round(float(smoker_yes.mean() / smoker_no.mean()), 2),
        "regional_stats": regional_stats,
        "bmi_band_stats": band_rows,
        "regions": sorted(df["region"].unique().tolist()),
        "points_3d": points_3d,
    }

    with (proc_dir / "insurance_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    with (proc_dir / "insurance_model.pkl").open("wb") as f:
        pickle.dump(best_pipe, f)

    print(
        f"Built Insurance Cost Predictor: {len(df)} records, {best_name} "
        f"CV RMSE=${best_bench['cv_rmse']:,.2f} MAE=${best_bench['cv_mae']:,.2f} R2={best_bench['cv_r2']:.4f}"
    )
    return metrics


class InsuranceService:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        proc_dir = project_root / "data" / "processed"
        if not (proc_dir / "insurance_metrics.json").exists():
            build_insurance_artifacts(project_root)

        self.metrics: dict[str, Any] = json.loads((proc_dir / "insurance_metrics.json").read_text(encoding="utf-8"))
        with (proc_dir / "insurance_model.pkl").open("rb") as f:
            self.model: Pipeline = pickle.load(f)

    def _predict_single(self, age: int, sex: str, bmi: float, children: int, smoker: str, region: str) -> float:
        raw = pd.DataFrame(
            [
                {
                    "age": age,
                    "sex": sex,
                    "bmi": bmi,
                    "children": children,
                    "smoker": smoker,
                    "region": region,
                }
            ]
        )
        feat = _add_features(raw)
        pred = float(self.model.predict(feat)[0])
        return max(1100.0, pred)

    def quote(self, age: int, sex: str, bmi: float, children: int, smoker: str, region: str) -> dict[str, Any]:
        est = self._predict_single(age, sex, bmi, children, smoker, region)
        mae = float(self.metrics["cv_mae"])
        low = max(1100.0, est - mae)
        high = est + mae

        # Counterfactuals
        quit_smoking_savings = 0.0
        if smoker.lower() == "yes":
            no_smoke_est = self._predict_single(age, sex, bmi, children, "no", region)
            quit_smoking_savings = max(0.0, est - no_smoke_est)

        healthy_bmi_savings = 0.0
        if bmi > 25.0:
            norm_bmi_est = self._predict_single(age, sex, 24.5, children, smoker, region)
            healthy_bmi_savings = max(0.0, est - norm_bmi_est)

        return {
            "annual_charges": round(est, 2),
            "monthly_premium": round(est / 12.0, 2),
            "band_low": round(low, 2),
            "band_high": round(high, 2),
            "quit_smoking_savings": round(quit_smoking_savings, 2),
            "healthy_bmi_savings": round(healthy_bmi_savings, 2),
        }


if __name__ == "__main__":
    build_insurance_artifacts(Path(__file__).resolve().parent.parent)
