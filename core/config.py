"""Constants for the WH065 dashboard.

Everything here is either read off the shipped run artifacts or lifted verbatim
from the optimizer runner (`WH065_PSO_OPTIMIZER_FIXED.py`). No tuned values.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MODELS = ROOT / "models"
DOCS = ROOT / "docs"

ASSET = "WH065"
ASSET_LONG = "Vestas V120 · 2.2 MW · Continuum farm 3853, Rajkot"

# ---------------------------------------------------------------- model contract
FEATURES = [
    "ws_corrected",
    "turbulence_intensity",
    "NAC_TempOutdoor",
    "ROT_RotSpeed",
    "ROT_PitchAngleAvg",
    "air_density",
    "yaw_error",
]
CONTROLLABLES = ["ROT_PitchAngleAvg", "ROT_RotSpeed", "yaw_error"]
ENVIRONMENTALS = [f for f in FEATURES if f not in CONTROLLABLES]

AXIS_LABEL = {
    "ROT_PitchAngleAvg": "Pitch angle",
    "ROT_RotSpeed": "Rotor speed",
    "yaw_error": "Yaw misalignment",
}
AXIS_UNIT = {"ROT_PitchAngleAvg": "°", "ROT_RotSpeed": "rpm", "yaw_error": "°"}
AXIS_STEP = {"ROT_PitchAngleAvg": 0.01, "ROT_RotSpeed": 0.01, "yaw_error": 0.01}
# validation sheets use short axis keys
AXIS_SHORT = {"ROT_PitchAngleAvg": "pitch", "ROT_RotSpeed": "rpm", "yaw_error": "yaw"}

# ------------------------------------------------------- local-bounds machinery
# half_width = local_pct * (P95 - P5); lo = max(env_lo, op - hw); hi = min(env_hi, op + hw)
# env = [P5, P95] shrunk inward by 5% of the spread.  Runner values:
LOCAL_PCT = {"ROT_PitchAngleAvg": 0.08, "ROT_RotSpeed": 0.10, "yaw_error": 0.15}
SAFETY_WINDOW_PCT = 0.05

# Envelope recovered from the shipped run output: the repeated `set_` values are
# rows whose local window collapsed onto an envelope edge. Verified — all 3,195
# non-fallback recommended setpoints fall inside the windows these reproduce.
ENVELOPE = {
    "ROT_PitchAngleAvg": (2.391242, 4.225658),
    "ROT_RotSpeed": (8.381586, 14.500084),
    "yaw_error": (-2.841000, 2.901000),
}

# deployment gate: absolute per-axis change caps (Review beyond these)
DEPLOY_ABS_CAP = {"ROT_PitchAngleAvg": 3.0, "ROT_RotSpeed": 2.5, "yaw_error": 8.0}
MIN_UPLIFT_PCT = 1.0

# ------------------------------------------------------------------------ palette
C = {
    "bg": "#0D1A20",
    "panel": "#13252D",
    "panel_hi": "#18303A",
    "line": "#1E3D48",
    "line_soft": "#193440",
    "ink": "#E6F0F2",
    "muted": "#7FA0AC",
    "dim": "#547682",
    "claimed": "#E8A33D",
    "rescored": "#6FC3DF",
    "history": "#57B98A",
    "contra": "#D9614C",
    "measured": "#E6F0F2",
    "violet": "#A98BD8",
}
