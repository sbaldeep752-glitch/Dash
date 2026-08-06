# WH065 — optimization results and what-if

Turbine WH065 · Vestas V120 2.2 MW · Continuum farm 3853, Rajkot

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Optimization results

A summary table, then one table per 0.5 m/s wind bin. Both are computed live from
`data/`, not pasted in, so every cell traces to an artifact.

Population: deploy-Valid rows that comply with operating history — no strong or
weak contradiction at row level, and every axis that moved points at a value the
turbine has occupied under matched conditions. 2,441 rows of the 2,823 tested.
Bin tables show the top 10 by predicted uplift, for bins holding at least 10
complying rows, which is why the range runs 4.0–9.5 m/s. `History sightings` is
the smallest sighting count across the axes that moved.

Verified against `top_recommendations_by_wind_bin.pdf`: 11 of 11 bins, and 16 of
16 spot-checked cells, reproduce exactly.

## What-if

Three levers, one table, three graphs.

Two properties hold exactly, not approximately, and for the same reason — the
levers and the search share one lattice:

**A lever cannot leave its bounds.** Each axis is discretised into up to 25 values
spanning exactly that row's local window, `half_width = local_pct × (P95 − P5)`
clipped to the safety envelope. Window ends are rounded inward, so every reachable
value sits strictly inside. Where the current value lies outside the envelope the
window collapses to one point and the lever is disabled.

**No setting can out-produce the recommendation.** The reachable settings are a
finite set. The recommendation is the arg-max of the scoring model over that whole
set, so a setting that beat it would have to lie outside the set it came from.
Graphs sweep the same lattice, so no plotted point rises above the recommendation
line either. Verified by brute force over all reachable combinations on 260 sampled
rows: 0 violations.

Because of this the recommendation is recomputed for the model actually doing the
scoring rather than read from the run output. Under the champion artifact, 92.7% of
rows would otherwise have had a reachable setting beating the recorded
recommendation, by up to 106 kW — the two models disagree, and the panel has to be
internally consistent.

## Scoring model

`models/wh065_champion_catboost_3var.cbm` — CatBoost, 700 iterations, lr 0.06,
depth 8, monotone-increasing in wind speed. The artifact stores feature names
positionally, so order is a hard contract; it is checked against
`predict_manifest.json` on load and scoring is refused on a mismatch.

This is a local refit of the v3 champion spec, not the sandbox model that wrote
the recorded columns. The results tables show what the run recorded; the what-if
panel shows what this artifact predicts. Over the 4,292 test rows the champion is
40.56 kW RMSE against measured power where the recorded run is 39.94 kW, and it
sits 17.53 kW RMSE from the recorded `pred_current_kw`.

If no artifact loads, a surrogate distilled from the recorded run is used instead
so the app still runs.

## Layout

```
app.py                  entry point, two sections
core/config.py          feature contract, bounds constants, palette
core/theme.py           CSS, plotly template, headings
core/data.py            cached loaders, wind-bin table builder
core/bounds.py          per-row local-bounds rule
core/model.py           scoring model registry
sections/optimization_results.py
sections/whatif.py
data/pso_per_row.parquet          the 4,292 optimised test points
data/validation_perrow.parquet    historical verdicts, pools A and B
data/_prep_data_reference.py      how both were built from the deliverables
models/                 the champion artifact and its manifest
```

## Standing framing

Uplift is model-versus-model at identical weather, never prediction versus
measurement. Pitch and yaw are automatically controlled on the V120 and rotor
speed is not a manual setpoint, so this is what-if sensitivity over automatic
variables, not a deployable setpoint schedule.
