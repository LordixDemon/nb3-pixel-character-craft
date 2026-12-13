"""Tests for honest cycle-aware QC, cape-immune head+spine stabilization, and --lock-head fixes."""

from __future__ import annotations

import numpy as np

from pixel_character_craft.qc import measure_strip_qc
from pixel_character_craft.stabilize import (
    auto_detect_neck_y,
    find_core_dx,
    shift_frame,
    stabilize_strip_array,
)


def _make_sprite_cell(
    cell: int = 64,
    *,
    cx: int = 32,
    y0: int = 8,
    h: int = 50,
    cape_dx: int = 0,
    ahoge_dx: int | None = None,
) -> np.ndarray:
    """Builds a clean synthetic character with head, neck pinch, torso, legs, and optional billowing cape."""
    fr = np.zeros((cell, cell, 4), dtype=np.uint8)
    # Head (top 30%): centered at cx, width 12
    head_end = y0 + int(round(h * 0.30))
    fr[y0:head_end, cx - 6 : cx + 6] = (230, 188, 156, 255)
    # Eyes inside face
    fr[y0 + 5 : y0 + 8, cx - 3 : cx - 1] = (28, 22, 34, 255)
    fr[y0 + 5 : y0 + 8, cx + 2 : cx + 4] = (28, 22, 34, 255)
    # Optional 1px ahoge hair spike at y0 - 1
    if ahoge_dx is not None and y0 >= 1:
        fr[y0 - 1, cx + ahoge_dx] = (90, 60, 40, 255)
    # Neck pinch (width 6)
    neck_end = head_end + 3
    fr[head_end:neck_end, cx - 3 : cx + 3] = (210, 165, 135, 255)
    # Upper torso (width 12)
    mid_end = y0 + int(round(h * 0.65))
    fr[neck_end:mid_end, cx - 6 : cx + 6] = (75, 125, 85, 255)
    # Billowing lower cape sticking far out on the flank (50%..80% of h)
    if cape_dx != 0:
        c0 = y0 + int(round(h * 0.50))
        c1 = y0 + int(round(h * 0.80))
        if cape_dx > 0:
            fr[c0:c1, cx + 6 : min(cell - 1, cx + 6 + cape_dx)] = (170, 38, 46, 255)
        else:
            fr[c0:c1, max(1, cx - 6 + cape_dx) : cx - 6] = (170, 38, 46, 255)
    # Legs & feet down to y0 + h - 1
    fr[mid_end : y0 + h, cx - 5 : cx - 1] = (60, 70, 95, 255)
    fr[mid_end : y0 + h, cx + 1 : cx + 5] = (60, 70, 95, 255)
    return fr


def test_p0_2_empty_frame_no_crash_in_qc_and_stabilize() -> None:
    """P0-2 Regression: Empty Frame 0, empty middle frames, and <2 non-empty frames never raise IndexError."""
    cell = 64
    empty = np.zeros((cell, cell, 4), dtype=np.uint8)
    valid = _make_sprite_cell(cell)

    # Case A: Frame 0 empty, frames 1..3 populated
    strip_f0_empty = np.concatenate([empty, valid, valid, empty], axis=1)
    qc = measure_strip_qc(strip_f0_empty, cell, cycle="walk")
    assert qc["emptyFrames"] == 2
    assert qc["y0PerFrame"][0] is None and qc["y0PerFrame"][3] is None
    assert qc["y0PerFrame"][1] is not None
    stab, dxs, _, _ = stabilize_strip_array(strip_f0_empty, cell, lock_head=True)
    assert stab.shape == strip_f0_empty.shape
    assert len(dxs) == 4

    # Case B: Only 1 non-empty frame
    strip_one = np.concatenate([empty, valid, empty, empty], axis=1)
    qc1 = measure_strip_qc(strip_one, cell)
    assert qc1["emptyFrames"] == 3
    assert qc1["headPixelBoilPct"] == 0.0
    stab1, _, _, _ = stabilize_strip_array(strip_one, cell, lock_head=True)
    assert stab1.shape == strip_one.shape

    # Case C: Completely empty strip
    strip_all_empty = np.concatenate([empty] * 4, axis=1)
    qc0 = measure_strip_qc(strip_all_empty, cell)
    assert qc0["emptyFrames"] == 4
    assert qc0["pass"] is False


def test_p0_1_cape_does_not_drag_find_core_dx_and_genuine_drift_is_fixed() -> None:
    """
    P0-1 Regression:
      1. A massive billowing cape on the lower flank must NOT pull `find_core_dx` away from 0.
      2. A genuine +2px horizontal shift of the whole character IS snapped back (`dx == -2`).
    """
    cell = 64
    ref = _make_sprite_cell(cell, cx=32, cape_dx=0)
    cur_cape = _make_sprite_cell(cell, cx=32, cape_dx=14)
    dx_cape = find_core_dx(ref, cur_cape, 8, 8, 50, max_shift=2)
    assert dx_cape == 0, f"Billowing cape pulled head alignment off-center: dx={dx_cape}"

    cur_drifted = shift_frame(cur_cape, +2, 0)
    dx_fix = find_core_dx(ref, cur_drifted, 8, 8, 50, max_shift=2)
    assert dx_fix == -2, f"Expected genuine +2px drift to snap back with dx=-2, got {dx_fix}"


def test_p1_1_cycle_aware_floating_foot_and_robust_crown_and_spine_wobble() -> None:
    """P1-1 Regression: Cycle-gated floatingFootAlert + ahoge-immune crownCxWobblePx + cape-immune torsoCxWobblePx."""
    cell = 64
    # Build 8 frames where F5 (idx 4) foot y1 is 2px HIGHER than F4 (idx 3) — triggers floatingFootAlert on walk ONLY!
    frames = []
    for i in range(8):
        y0 = 6 if i == 4 else 8
        ahoge = -5 if i % 2 == 0 else +5  # Wildly flipping 1px ahoge spike!
        cape = 12 if i % 2 == 1 else 0    # Billowing lower cape!
        frames.append(_make_sprite_cell(cell, cx=32, y0=y0, h=50, cape_dx=cape, ahoge_dx=ahoge))
    strip = np.concatenate(frames, axis=1)

    qc_walk = measure_strip_qc(strip, cell, cycle="walk")
    qc_idle = measure_strip_qc(strip, cell, cycle="idle")
    qc_run = measure_strip_qc(strip, cell, cycle="run")
    qc_act = measure_strip_qc(strip, cell, cycle="action")

    assert qc_walk["floatingFootAlert"] is True
    assert qc_idle["floatingFootAlert"] is False
    assert qc_run["floatingFootAlert"] is False
    assert qc_act["floatingFootAlert"] is False

    # Crown wobble over top rows ignores 10px ahoge spike (stays <= 1.0px!)
    assert qc_walk["crownCxWobblePx"] <= 1.0
    assert qc_walk["hatTipWobblePx"] == qc_walk["crownCxWobblePx"]
    # Upper-spine core wobble ignores billowing lower cape (stays == 0.0px!)
    assert qc_walk["torsoCxWobblePx"] == 0.0


def test_p1_2_lock_head_off_by_one_ref_frame_and_top_clamp() -> None:
    """
    P1-2 Regression:
      1. `auto_detect_neck_y` respects `ref_frame != 0`.
      2. `--lock-head` clears inclusive `neck_y + bob + 1` (leaving zero stray ghost row).
      3. `--lock-head` clamps `bob` so head top NEVER clips at `y < 0`.
    """
    cell = 64
    # Frame 0 sits lower (y0=10); Frame 1 (our ref_frame!) sits at y0=2; Frame 2 sits at y0=0 (bob=-2!)
    f0 = _make_sprite_cell(cell, cx=32, y0=10, h=48)
    f1 = _make_sprite_cell(cell, cx=32, y0=2, h=48)
    # Paint bright green marker in Frame 0 right at its own neck row so we detect any off-by-one un-cleared residue!
    neck_f1 = auto_detect_neck_y([f0, f1], [10, 2], 48, default_ratio=0.36, ref_frame=1)
    assert 12 <= neck_f1 <= 24, f"Unexpected ref_frame=1 neck_y: {neck_f1}"
    # Frame 0 bob relative to Frame 1 is +8, so neck_f1 + 8 is the exact seam row on Frame 0!
    seam_row_f0 = neck_f1 + 8
    f0[seam_row_f0, 10:15] = (0, 255, 0, 255)  # Stray pixel on neck_y + bob row MUST be cleared!

    # Frame 2 sits at y0=0 -> raw bob = -2, which matches -y0_ref (= -2) cleanly; make Frame 3 at y0=0 while ref at y0=1
    f2 = _make_sprite_cell(cell, cx=32, y0=0, h=48)
    strip = np.concatenate([f0, f1, f2], axis=1)

    stab, _, bobs, neck_y = stabilize_strip_array(
        strip, cell, lock_head=True, neck_y_override=neck_f1, ref_frame=1
    )
    assert neck_y == neck_f1
    # Stray green pixel at `neck_y + bob` on Frame 0 MUST be cleared (inclusive clearing!)
    assert int(stab[seam_row_f0, 12, 3]) == 0, "Off-by-one bug: stray pixel at neck_y + bob was not cleared!"
    # Head top on Frame 2 must remain intact (no top clipping above y=0)
    f2_out = stab[:, 2 * cell : 3 * cell]
    assert int(np.where(f2_out[..., 3] > 0)[0].min()) == 0
    assert bobs[2] >= -2
