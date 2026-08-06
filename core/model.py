"""The scoring model for the what-if section.

CHAMPION ARTIFACT — `models/wh065_champion_catboost_3var.cbm`, described by
`models/predict_manifest.json`: CatBoost, 700 iterations, lr 0.06, depth 8,
monotone-increasing in wind speed, seven features in a fixed order. The artifact
stores feature names positionally ('0'…'6'), so order is a hard contract: the
wrong order returns plausible-looking nonsense rather than raising. It is checked
against the manifest on load and scoring is refused on a mismatch.

RECORDED-RUN SURROGATE — a fallback used only when no artifact will load, so the
dashboard still runs. Distilled from the (setpoint -> prediction) pairs recorded
in the run output.

Note that the champion is a local refit of the v3 champion spec, not the sandbox
model that wrote the recorded `pred_current_kw` and `uplift_kw` columns, so the
what-if panel and the results tables are scored by different models. The tables
show what the run recorded; the panel shows what this artifact predicts.
"""
import json
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd
import streamlit as st

from core.config import CONTROLLABLES, FEATURES, MODELS

CHAMPION = "champion"
SURROGATE = "surrogate"


# --------------------------------------------------------------------- the twin
@dataclass
class Twin:
    predict_fn: object
    kind: str
    label: str
    detail: str
    fidelity: dict = field(default_factory=dict)
    source: str = ""

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        """Always hand the model a positional array in the contracted order.

        The champion artifact carries positional feature names, so passing a
        differently ordered frame would silently return wrong numbers.
        """
        X = frame[FEATURES].to_numpy("float64")
        return np.asarray(self.predict_fn(X), dtype="float64").ravel()


def _manifest() -> Optional[dict]:
    p = MODELS / "predict_manifest.json"
    if not p.exists():
        return None
    try:
        return json.load(open(p))
    except Exception:
        return None


def _artifact_paths(man: Optional[dict]):
    """Candidate model files, native CatBoost format first — it is portable
    across library versions where the joblib pickle is not."""
    named = []
    if man:
        for k in ("model_file", "model_file_joblib"):
            if man.get(k) and (MODELS / man[k]).exists():
                named.append(MODELS / man[k])
    rest = sorted(p for p in MODELS.iterdir()
                  if p.suffix.lower() in {".cbm", ".pkl", ".joblib"} and p not in named)
    return named + rest


@st.cache_resource(show_spinner="Loading the champion artifact…")
def _load_champion():
    """Return (predict_fn, label, detail) or (None, None, reason)."""
    man = _manifest()
    if man:
        order = man.get("feature_order")
        if order and list(order) != list(FEATURES):
            return None, None, (
                "the manifest's feature_order does not match the dashboard's feature "
                f"contract. Manifest: {order}. Expected: {FEATURES}. Refusing to score — "
                "with positional feature names a mismatch returns wrong numbers silently "
                "rather than raising.")

    for p in _artifact_paths(man):
        try:
            if p.suffix.lower() == ".cbm":
                from catboost import CatBoostRegressor
                m = CatBoostRegressor()
                m.load_model(str(p))
            else:
                try:
                    import joblib
                    m = joblib.load(p)
                except Exception:
                    import pickle
                    m = pickle.load(open(p, "rb"))
            probe = np.array([[6.0, 0.08, 27.0, 11.5, 3.1, 1.176, 0.0]])
            if not np.isfinite(float(np.asarray(m.predict(probe)).ravel()[0])):
                continue

            pr = man.get("params", {}) if man else {}
            bits = []
            if pr.get("iterations"):
                bits.append(f"{pr['iterations']} iterations")
            if pr.get("learning_rate"):
                bits.append(f"lr {pr['learning_rate']}")
            if pr.get("depth"):
                bits.append(f"depth {pr['depth']}")
            spec = ", ".join(bits)
            detail = (f"{p.name}"
                      + (f" — CatBoost, {spec}." if spec else ".")
                      + (" Monotone-increasing in wind speed."
                         if pr.get("monotone_constraints") else "")
                      + (f" Trained on {man['trained_on']['pool_rows']:,} pool rows, "
                         f"{man['trained_on']['split']}."
                         if man and man.get("trained_on") else ""))
            return m.predict, f"Champion artifact — {p.name}", detail
        except ModuleNotFoundError as e:
            return None, None, (f"{p.name} needs a library that is not installed ({e.name}). "
                                f"Run `pip install {e.name}` and reload.")
        except Exception:
            continue
    return None, None, "no loadable model artifact found in models/"


@st.cache_resource(show_spinner="Distilling a surrogate from the recorded run…")
def _load_surrogate():
    from sklearn.ensemble import HistGradientBoostingRegressor

    from core.data import per_row
    df = per_row()

    def frame(kind, target):
        d = pd.DataFrame({
            "ws_corrected": df["ws_corrected"].values,
            "turbulence_intensity": df["turbulence_intensity"].values,
            "NAC_TempOutdoor": df["NAC_TempOutdoor"].values,
            "ROT_RotSpeed": df[f"{kind}_ROT_RotSpeed"].values,
            "ROT_PitchAngleAvg": df[f"{kind}_ROT_PitchAngleAvg"].values,
            "air_density": df["air_density"].values,
            "yaw_error": df[f"{kind}_yaw_error"].values,
        })
        d["y"] = df[target].values
        d["ord"] = np.arange(len(df))
        return d

    op = frame("op", "pred_current_kw")
    rec = frame("set", "pred_optimized_kw")
    train = (pd.concat([op, rec], ignore_index=True).dropna()
             .drop_duplicates(subset=FEATURES + ["y"]).reset_index(drop=True))

    kw = dict(learning_rate=0.06, max_iter=900, max_leaf_nodes=31, min_samples_leaf=8,
              early_stopping=False, random_state=42)
    cut = int(len(df) * 0.8)
    tr, te = train[train["ord"] <= cut], train[train["ord"] > cut]
    hold = HistGradientBoostingRegressor(**kw).fit(
        tr[FEATURES].to_numpy("float64"), tr["y"].to_numpy("float64"))
    level_rmse = float(np.sqrt(np.mean(
        (hold.predict(te[FEATURES].to_numpy("float64")) - te["y"].values) ** 2)))

    model = HistGradientBoostingRegressor(**kw).fit(
        train[FEATURES].to_numpy("float64"), train["y"].to_numpy("float64"))
    fid = {"n_points": int(len(train)), "n_holdout": int(len(te)),
           "level_rmse_kw": level_rmse}
    return model.predict, fid


def load_twin(which: str = CHAMPION) -> Twin:
    if which == CHAMPION:
        fn, label, detail = _load_champion()
        if fn is not None:
            return Twin(predict_fn=fn, kind=CHAMPION, label=label, detail=detail,
                        source="models/")
    fn, fid = _load_surrogate()
    return Twin(
        predict_fn=fn, kind=SURROGATE,
        label="Recorded-run surrogate",
        detail=(f"Distilled from {fid['n_points']:,} (setpoint → prediction) pairs recorded in "
                f"the run output. Reproduces the recorded predictions to "
                f"±{fid['level_rmse_kw']:.1f} kW on a {fid['n_holdout']:,}-point time-blocked "
                f"holdout. Fidelity to the recorded run, not accuracy against measurement."),
        fidelity=fid, source="data/pso_per_row.parquet")


def build_feature_frame(row: pd.Series, setpoints: dict) -> pd.DataFrame:
    """One-row feature frame: environmentals from the SCADA row, controllables set."""
    vals = {
        "ws_corrected": float(row["ws_corrected"]),
        "turbulence_intensity": float(row["turbulence_intensity"]),
        "NAC_TempOutdoor": float(row["NAC_TempOutdoor"]),
        "air_density": float(row["air_density"]),
    }
    for ax in CONTROLLABLES:
        vals[ax] = float(setpoints[ax])
    return pd.DataFrame([[vals[f] for f in FEATURES]], columns=FEATURES)


