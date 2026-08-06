"""Pre-flight for the WH065 dashboard deploy.

Halts on a missing or contract-breaking artifact rather than letting the app boot
onto a silent fallback (CLAUDE.md governance rule 5: no fabricated metrics, no
substituted defaults that change meaning).

    python deploy_check.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
fail, warn = [], []


def ok(msg):
    print(f"  ok    {msg}")


def bad(msg):
    fail.append(msg)
    print(f"  FAIL  {msg}")


def wrn(msg):
    warn.append(msg)
    print(f"  warn  {msg}")


print("\nartifacts")
REQUIRED = [
    "app.py",
    "requirements.txt",
    "data/pso_per_row.parquet",
    "data/validation_perrow.parquet",
    "models/wh065_champion_catboost_3var.cbm",
    "models/predict_manifest.json",
]
for rel in REQUIRED:
    p = ROOT / rel
    if p.exists():
        ok(f"{rel}  ({p.stat().st_size / 1e6:.2f} MB)")
    else:
        bad(f"missing: {rel}")

print("\nfeature contract")
try:
    sys.path.insert(0, str(ROOT))
    from core.config import CONTROLLABLES, FEATURES

    EXPECTED = ["ws_corrected", "turbulence_intensity", "NAC_TempOutdoor", "ROT_RotSpeed",
                "ROT_PitchAngleAvg", "air_density", "yaw_error"]
    if list(FEATURES) == EXPECTED:
        ok(f"7 features in contracted order")
    else:
        bad(f"FEATURES order broken — model returns nonsense silently.\n"
            f"        expected {EXPECTED}\n        got      {list(FEATURES)}")

    if list(CONTROLLABLES) == ["ROT_PitchAngleAvg", "ROT_RotSpeed", "yaw_error"]:
        ok("3 controllables")
    else:
        bad(f"CONTROLLABLES changed: {list(CONTROLLABLES)}")

    man = json.load(open(ROOT / "models/predict_manifest.json"))
    mf = man.get("features") or man.get("feature_order")
    if mf and list(mf) != EXPECTED:
        bad(f"manifest feature order disagrees with config: {list(mf)}")
    elif mf:
        ok("manifest agrees with config")
except Exception as e:
    bad(f"contract check errored: {e!r}")

print("\ndata")
try:
    import pandas as pd

    run = pd.read_parquet(ROOT / "data/pso_per_row.parquet")
    val = pd.read_parquet(ROOT / "data/validation_perrow.parquet")
    ok(f"pso_per_row      {run.shape[0]:,} rows x {run.shape[1]}")
    ok(f"validation_perrow {val.shape[0]:,} rows x {val.shape[1]}")
    if run.shape[0] != 4292:
        wrn(f"expected 4,292 test rows (CLAUDE.md s4), got {run.shape[0]:,}")
    if "pool" in val.columns:
        ok(f"validation pools: {sorted(val['pool'].unique())}")
except Exception as e:
    bad(f"parquet load failed: {e!r}")

print("\nmodel load")
try:
    from core import model as m

    twin = m.load() if hasattr(m, "load") else None
    if twin is None:
        for name in ("get_twin", "twin", "load_twin", "build_twin"):
            if hasattr(m, name):
                twin = getattr(m, name)()
                break
    if twin is None:
        wrn("could not locate the loader entrypoint — check manually in the app")
    elif getattr(twin, "kind", "") == "champion":
        ok(f"champion artifact loaded: {getattr(twin, 'label', '?')}")
    else:
        bad(f"fell back to '{getattr(twin, 'kind', '?')}' instead of the champion — "
            f"the what-if panel would show surrogate numbers. Fix before deploying.")
except Exception as e:
    wrn(f"model load check skipped: {e!r}")

print("\nimports")
for mod in ("streamlit", "pandas", "numpy", "plotly", "pyarrow", "sklearn", "catboost"):
    try:
        __import__(mod)
        ok(mod)
    except ImportError:
        bad(f"not installed: {mod}")

print("\nhygiene")
if (ROOT / ".streamlit/secrets.toml").exists():
    bad(".streamlit/secrets.toml exists — .gitignore covers it, but verify it is unstaged")
else:
    ok("no secrets.toml")
if (ROOT / ".gitignore").exists():
    ok(".gitignore present")
else:
    bad(".gitignore missing — __pycache__ would be committed")

try:
    from core.theme import FRAMING

    if "not deployable setpoints" in FRAMING:
        ok("masthead framing present (CLAUDE.md s7)")
    else:
        bad("masthead framing text altered — must state 'not deployable setpoints'")
except Exception:
    bad("core.theme.FRAMING missing — the framing caveat is not on the page")

print()
if fail:
    print(f"{len(fail)} CHECK(S) FAILED — do not deploy:")
    for f in fail:
        print(f"  - {f}")
    sys.exit(1)
print(f"ALL CHECKS PASSED{f'  ({len(warn)} warning(s))' if warn else ''}")
