# Deploying the WH065 dashboard

Target: GitHub repo → Streamlit Community Cloud → shareable `https://<app>.streamlit.app` URL.

---

## 0. Read this before you push

Streamlit Community Cloud's free tier deploys **only from public repositories**. A public repo
means these files are directly downloadable by anyone who finds the URL, with or without the
dashboard:

| File | What it exposes |
|---|---|
| `data/pso_per_row.parquet` | 4,292 rows of WH065 SCADA at 10-min resolution (2026-05-14 → 2026-06-10): wind speed, outdoor temp, air density, measured power, and the pitch/rotor/yaw setpoints per row |
| `data/validation_perrow.parquet` | 5,646 rows of operating-history validation, both pools |
| `models/wh065_champion_catboost_3var.cbm` | The trained champion model — reusable by anyone who downloads it |
| `core/config.py` | Names the asset: Vestas V120, Continuum farm 3853, Rajkot |

The site is also indexed by search engines. Hosting was confirmed as cleared by the repo owner
(B. Singh, Spector AI) before this deploy was prepared. If that clearance is narrower than
"public internet", use the private options in §5 instead.

---

## 1. Pre-flight (local)

```bash
cd wh065_dashboard
python deploy_check.py          # verifies artifacts, contract, imports
python -m streamlit run app.py  # confirm it renders
```

`deploy_check.py` must print `ALL CHECKS PASSED`. It halts on a missing artifact rather than
letting the app boot onto the surrogate model unnoticed.

## 2. Create the repo

```bash
cd wh065_dashboard
git init -b main
git add .
git commit -m "WH065 what-if sensitivity dashboard"
```

Then make an empty repo on github.com (no README, no .gitignore — this repo has both) and:

```bash
git remote add origin https://github.com/<you>/wh065-dashboard.git
git push -u origin main
```

Confirm `.streamlit/secrets.toml` and `__pycache__/` are absent from the push — `.gitignore`
covers both. `git status --porcelain` should be empty afterwards.

## 3. Deploy

1. Go to <https://share.streamlit.io> and sign in with GitHub.
2. **New app** → **Deploy a public app from a GitHub repo**.
3. Repository `<you>/wh065-dashboard`, branch `main`, main file `app.py`.
4. Deploy.

First build takes **5–10 minutes** — `catboost` is a ~100 MB wheel. Later boots are fast.
The resulting `https://<app>.streamlit.app` URL is what you share.

## 4. Resource notes

Community Cloud free tier gives ~1 GB RAM per app. This app fits comfortably:

- Repo is 5.2 MB total; both parquets load fully into memory (~10 MB as DataFrames).
- `@st.cache_data` on the loaders means each file is parsed once per container, not per visit.
- Apps sleep after ~7 days idle and wake on the next visit (slow first load, then normal).
- `runtime.txt` pins Python 3.12 — CatBoost wheels are reliable there. Do not raise it to 3.13
  without first confirming a `catboost` wheel exists, or the build will attempt a source
  compile and time out.

## 5. If you need it NOT public

- **Password gate** — add a shared secret in the app's Streamlit dashboard under
  *Settings → Secrets* (`APP_PASSWORD = "..."`), then gate `main()` on it. Repo stays public,
  so the data files remain downloadable — this protects the dashboard, not the artifacts.
- **Private repo** — requires Streamlit paid, or self-hosting.
- **Anonymise instead** — blank `ASSET_LONG` in `core/config.py` and shift the timestamps.
  Removes the site/operator identification while keeping the analysis intact.
- **Genuinely private** — keep it local and share over the LAN/VPN:
  `python -m streamlit run app.py --server.port 8721 --server.address 0.0.0.0`

## 6. Framing (non-negotiable — CLAUDE.md §7)

The masthead carries the framing text on every page, and it must stay there:

> What-if sensitivity study — not deployable setpoints. On WH065 pitch and yaw are fully
> automatic and rotor speed is not a manual setpoint. Uplift is prediction-vs-prediction, not
> actual-vs-predicted.

Reviewers who did not sit through the caveats will read the headline uplift number as an
achievable gain. It is not one. Do not remove that block to tidy the layout.

Also note: the What-if panel and the results tables are scored by **different models** — the
panel by the local champion refit, the tables by the recorded sandbox run. `core/model.py`
documents this; it is visible in the app's model caption. Expect the question and answer it
plainly.
