# Model artifacts

## What is here

`wh065_champion_catboost_3var.cbm` — the 3-variable champion, with
`predict_manifest.json` describing it: CatBoost, 700 iterations, lr 0.06,
depth 8, monotone-increasing in wind speed, trained on 24,324 pool rows
(chronological, first 85% of the std-available cleaned set).

The `.pkl` from the delivered zip was left out. It is bit-identical to the
`.cbm` (verified: max |difference| = 0.0 across all 4,292 test rows) and a joblib
pickle is brittle across catboost/numpy versions, whereas the native `.cbm` is
portable. Keep the `.pkl` in your own archive; the dashboard does not need it.

## Feature order is a hard contract

The artifact stores feature names positionally (`'0'`…`'6'`), so a differently
ordered input returns plausible-looking wrong numbers instead of raising. The app
checks `feature_order` in the manifest against its own contract on load and
refuses to score on a mismatch. The order is:

```
ws_corrected, turbulence_intensity, NAC_TempOutdoor,
ROT_RotSpeed, ROT_PitchAngleAvg, air_density, yaw_error
```

## This is not the model behind the recorded columns

Sections 01–03 display columns written by the sandbox model of the fixed-trust
run. This champion is a local refit of the same v3 spec, and its own manifest
says so ("refit locally. NOT the production bakeoff winner"). Measured over all
4,292 test rows:

| | Champion | Recorded run |
|---|---|---|
| RMSE against measured power | 40.56 kW | 39.94 kW |
| Bias (predicted − measured) | +4.13 kW | +11.17 kW |
| R² | 0.99593 | 0.99606 |

And against the recorded predictions themselves: 17.53 kW RMSE on
`pred_current_kw` (−7.04 kW mean, 77 kW worst row). Valuing the optimizer's own
recommended setpoints, the champion returns 34.40 kW mean uplift where the run
recorded 45.21 kW — while still agreeing on direction for 96.2% of rows
(r = 0.94).

The manifest's own `reproduction_check` is against the **RAW 3-var run** CSVs,
not the governed fixed-trust run, which is consistent with all of the above.

This is the documented model-dependence of uplift, not a fault. The what-if panel
states the gap on screen and lets you switch scorers to see it row by row.

## Adding a different model

Drop it in and restart. Accepted: `.cbm` / `.json` via
`CatBoostRegressor.load_model()`, `.pkl` / `.joblib` via joblib then pickle. The
native CatBoost format is tried first. A `predict_manifest.json` with a
`feature_order` key is honoured and validated; without one, files are tried in
name order. The model must expose `.predict(X)` for a positional `(n, 7)` array.
