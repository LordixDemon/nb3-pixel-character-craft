"""
Honest Cycle-Aware Pixel-Level Stability & Gait Physics QC.
===========================================================
- P0-2 Fix: 1:1 alignment of per-frame metrics (`list[int | None]`) — never crashes
  with `IndexError` when Frame 0 or any middle frame is empty, and safely handles
  `< 2` non-empty frames.
- P1-1 Fix:
  - `floatingFootAlert` is gated strictly for `cycle == "walk"` (never false-alarming
    on `idle`, airborne `run`, or `action` strips).
  - `crownCxWobblePx` / `hatTipWobblePx` is measured over the top `max(3, round(h*0.08))`
    crown rows instead of fragile single-row `y0` ahoge spikes.
  - `torsoCxWobblePx` is measured on the central spine core (`14%..48%` from `y0`) so
    billowing lower capes/arms don't cause fake wobble failures.
  - `foot_band` scales proportionally (`max(3, round(h*0.08))`) instead of hardcoded 3-5px.
  - Emits canonical keys compatible with both IsoForge v2 and legacy viewers.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .specs import ARCH_HEAD_RATIO


def measure_strip_qc(
    arr: np.ndarray,
    cell: int,
    neck_rel: float | None = None,
    *,
    cycle: str = "walk",
) -> dict[str, Any]:
    """Honest pixel-level stability & gait physics audit for a horizontal sprite strip."""
    if neck_rel is None:
        neck_rel = ARCH_HEAD_RATIO.get(cell, 0.38)

    n = arr.shape[1] // cell
    frames = [arr[:, i * cell : (i + 1) * cell] for i in range(n)]

    # 1:1 aligned per-frame lists (None when frame is empty — never IndexError!)
    y0s: list[int | None] = []
    y1s: list[int | None] = []
    hs: list[int | None] = []
    crown_cxs: list[float] = []
    head_ws: list[int] = []
    torso_cxs: list[float] = []
    head_cxs: list[float] = []
    foot_spans: list[int] = []
    clips = 0
    empties = 0

    for fr in frames:
        a = fr[..., 3] > 0
        ys, xs = np.where(a)
        if len(ys) == 0:
            empties += 1
            y0s.append(None)
            y1s.append(None)
            hs.append(None)
            continue

        y0, y1 = int(ys.min()), int(ys.max())
        x0, x1 = int(xs.min()), int(xs.max())
        h = y1 - y0 + 1
        y0s.append(y0)
        y1s.append(y1)
        hs.append(h)

        if y0 == 0 or y1 == cell - 1 or x0 == 0 or x1 == cell - 1:
            clips += 1

        # Top crown band (top max(3, round(h*0.08)) rows) — robust against 1px ahoge spikes!
        crown_h = max(3, int(round(h * 0.08)))
        _, crown_xs = np.where(a[y0 : min(cell, y0 + crown_h), :])
        crown_cxs.append(float(np.median(crown_xs)) if len(crown_xs) else float(np.median(xs)))

        # Max horizontal width in upper head/hat band
        head_h = max(4, int(round(h * neck_rel)))
        row_ws = [int(a[y, :].sum()) for y in range(y0, min(cell, y0 + head_h))]
        head_ws.append(max(row_ws) if row_ws else 0)

        # Head center X (top 0..min(0.32, neck_rel))
        _, hxs = np.where(a[y0 : min(cell, y0 + max(4, int(round(h * min(0.32, neck_rel))))), :])
        head_cxs.append(float(np.median(hxs)) if len(hxs) else float(np.median(xs)))

        # Central upper-spine core X (14%..48% from y0 — immune to lower billowing capes & striding feet!)
        ty0 = min(cell - 1, y0 + int(round(h * 0.14)))
        ty1 = min(cell, max(ty0 + 4, y0 + int(round(h * 0.48))))
        _, txs = np.where(a[ty0:ty1, :])
        torso_cxs.append(float(np.median(txs)) if len(txs) else float(np.median(xs)))

        # Proportionally scaled foot band (max(3, round(h*0.08)) rows)
        foot_band_h = max(3, int(round(h * 0.08)))
        foot_rows = a[max(y0, y1 - foot_band_h + 1) : y1 + 1, :]
        fxs = np.where(foot_rows.any(axis=0))[0]
        foot_spans.append(int(fxs.max() - fxs.min() + 1) if len(fxs) else 0)

    valid_indices = [i for i, v in enumerate(y0s) if v is not None]
    valid_y0s = [y0s[i] for i in valid_indices if y0s[i] is not None]
    valid_y1s = [y1s[i] for i in valid_indices if y1s[i] is not None]
    valid_hs = [hs[i] for i in valid_indices if hs[i] is not None]

    # Bob-compensated head+hat pixel boiling percentage vs first non-empty frame
    boil_pcts: list[float] = []
    if len(valid_indices) >= 2:
        ref_idx = valid_indices[0]
        ref = frames[ref_idx]
        ref_y0 = y0s[ref_idx]
        ref_h = hs[ref_idx]
        assert ref_y0 is not None and ref_h is not None
        band_h = max(4, int(round(ref_h * neck_rel)))
        ref_patch = ref[ref_y0 : min(cell, ref_y0 + band_h), :]
        for idx in valid_indices[1:]:
            fy0 = y0s[idx]
            assert fy0 is not None
            cur_patch = frames[idx][fy0 : min(cell, fy0 + band_h), :]
            mh = min(ref_patch.shape[0], cur_patch.shape[0])
            if mh <= 0:
                continue
            rp = ref_patch[:mh]
            cp = cur_patch[:mh]
            union = (rp[..., 3] > 0) | (cp[..., 3] > 0)
            if np.any(union):
                diff_a = (rp[..., 3] > 0) != (cp[..., 3] > 0)
                diff_rgb = (
                    np.abs(rp[..., :3].astype(np.int16) - cp[..., :3].astype(np.int16)).mean(axis=-1)
                    > 16
                )
                changed = (diff_a | diff_rgb) & union
                boil_pcts.append(float(changed.sum() / union.sum() * 100.0))

    # Gait physics & foot planting metrics: strictly gated for cycle == "walk"!
    all_8_valid = len(y1s) == 8 and all(v is not None for v in y1s)
    f4_to_f5 = int(y1s[4] - y1s[3]) if all_8_valid else None  # type: ignore[operator]
    f8_to_f1 = int(y1s[0] - y1s[7]) if all_8_valid else None  # type: ignore[operator]
    floating_foot = bool(
        cycle == "walk"
        and all_8_valid
        and f4_to_f5 is not None
        and f8_to_f1 is not None
        and (f4_to_f5 < 0 or f8_to_f1 < 0)
    )

    bob_span = int(max(valid_y0s) - min(valid_y0s)) if len(valid_y0s) >= 2 else 0
    bh_diffs = [t - h for t, h in zip(torso_cxs, head_cxs)]
    neck_shear = round(float(max(bh_diffs) - min(bh_diffs)), 2) if len(bh_diffs) >= 2 else 0.0
    crown_wobble = round(float(max(crown_cxs) - min(crown_cxs)), 2) if len(crown_cxs) >= 2 else 0.0
    head_w_jitter = int(max(head_ws) - min(head_ws)) if len(head_ws) >= 2 else 0
    torso_wobble = round(float(max(torso_cxs) - min(torso_cxs)), 2) if len(torso_cxs) >= 2 else 0.0
    head_boil = round(float(np.mean(boil_pcts)), 2) if boil_pcts else 0.0

    # Resolution-proportional wobble tolerance (2.0px <=48px, 2.5px 64px, 3.75px 96px, 5.0px 128px)
    wobble_limit_px = max(2.0, round(2.5 * (cell / 64.0), 2))
    passed = bool(
        clips == 0
        and empties == 0
        and not floating_foot
        and torso_wobble <= wobble_limit_px
    )

    return {
        "cycle": cycle,
        "frames": n,
        "emptyFrames": empties,
        "clipFrames": clips,
        "clips": clips,
        "minH": min(valid_hs) if valid_hs else 0,
        "maxH": max(valid_hs) if valid_hs else 0,
        "bobSpanPx": bob_span,
        "maxBobSpanPx": bob_span,
        "y0PerFrame": y0s,
        "y1PerFrame": y1s,
        "footPlantF4toF5Px": f4_to_f5,
        "footPlantF8toF1Px": f8_to_f1,
        "floatingFootAlert": floating_foot,
        "neckShearSpanPx": neck_shear,
        "maxNeckShearPx": neck_shear,
        "minFootSpanPx": min(foot_spans) if foot_spans else 0,
        "maxFootSpanPx": max(foot_spans) if foot_spans else 0,
        "crownCxWobblePx": crown_wobble,
        "hatTipWobblePx": crown_wobble,
        "maxHatTipWobblePx": crown_wobble,
        "headWidthJitterPx": head_w_jitter,
        "torsoCxWobblePx": torso_wobble,
        "maxTorsoCxWobblePx": torso_wobble,
        "headPixelBoilPct": head_boil,
        "maxHeadPixelBoilPct": head_boil,
        "pass": passed,
    }
