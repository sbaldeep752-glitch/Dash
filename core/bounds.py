"""Per-operating-point local search bounds — the same rule the optimizer used.

From `wpo/layer8_optimization/bounds.py`:

    half_width_i = local_pct_i * (P95_i - P5_i)
    lo_i         = max(envelope_lo_i, op_i - half_width_i)
    hi_i         = min(envelope_hi_i, op_i + half_width_i)

and if the window inverts because the operating point sits outside the safety
envelope, it collapses to `clip(op, env_lo, env_hi)` — a single feasible point.
That collapse is the guardrail working, and it is visible on 9.2% of pitch rows.

The envelope percentiles came from the training pool, which is not in this
bundle. They were recovered from the run output instead: rows whose window
collapsed all wrote the same `set_` value, and that value is the envelope edge.
Checked against every one of the 3,195 rows where the optimizer actually moved —
all of their recommended setpoints fall inside the windows reproduced here.
"""
from typing import Dict, Tuple

from core.config import CONTROLLABLES, ENVELOPE, LOCAL_PCT, SAFETY_WINDOW_PCT


def axis_geometry(axis: str) -> Dict[str, float]:
    env_lo, env_hi = ENVELOPE[axis]
    span = (env_hi - env_lo) / (1.0 - 2.0 * SAFETY_WINDOW_PCT)
    shrink = SAFETY_WINDOW_PCT * span
    return {
        "env_lo": env_lo,
        "env_hi": env_hi,
        "span": span,
        "p5": env_lo - shrink,
        "p95": env_hi + shrink,
        "half_width": LOCAL_PCT[axis] * span,
        "local_pct": LOCAL_PCT[axis],
    }


GEOMETRY = {ax: axis_geometry(ax) for ax in CONTROLLABLES}


def local_bounds(axis: str, op_value: float) -> Tuple[float, float, bool]:
    """Return (lo, hi, collapsed) for one axis at one operating point."""
    g = GEOMETRY[axis]
    lo = max(g["env_lo"], op_value - g["half_width"])
    hi = min(g["env_hi"], op_value + g["half_width"])
    if hi < lo:
        mid = min(max(op_value, g["env_lo"]), g["env_hi"])
        return mid, mid, True
    return lo, hi, False


def row_bounds(row) -> Dict[str, Dict[str, float]]:
    """Bounds for all three controllable axes at one SCADA row."""
    out = {}
    for ax in CONTROLLABLES:
        op = float(row[f"op_{ax}"])
        lo, hi, collapsed = local_bounds(ax, op)
        out[ax] = {"op": op, "lo": lo, "hi": hi, "collapsed": collapsed,
                   "rec": float(row[f"set_{ax}"]), **GEOMETRY[ax]}
    return out
