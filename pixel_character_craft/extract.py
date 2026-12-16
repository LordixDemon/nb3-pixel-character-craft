"""
Per-Slot 2D Phase-Locked Vector RGB-Medoid Sprite Strip Extractor.
==================================================================
Supports ALL 5 archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`)
and BOTH `2x4` (4:3 8-frame) and `1x4` (16:9 4-frame) NB3 pose cards.

Key fixes:
  - P0-5 Fix: Isolated `(cell, cell)` RGBA buffer per slot — cross-cell bleed is
    impossible; oversized crops (`fh > cell` or `fw > cell`) anchor to `foot_y`
    (preserving grounded feet) and report `overflowFrames > 0`.
  - P0-6 Fix: `rgb_medoid_3x3` + Per-Slot 2D Phase-Lock (`0.985` anti-jitter guard) on
    BOTH `1x4` and `2x4`; safe `Path(out).parent.mkdir(parents=True, exist_ok=True)`
    (works on bare filenames); zero dead `ref_boxes` code.
  - P1-4 Fix: Archetype-scaled `_prune_slot_slivers` (`max(8, int(max_area * 0.10))`),
    preserving `chibi_32` silhouettes and nearby detached sparks/magic particles
    (`distance <= 3px` or `keep_detached=True`).
  - P1-5 Fix: Recomputes `frame_stats` AFTER `--stabilize` / `--lock-head`, adds
    1:1 aspect-ratio & low-res sanity checks (clamping `rad_x`/`rad_y` when `sx < 2`),
    protects outer contours during `--palette-lock`, and supports `--strict` exit code 2.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .color import (
    apply_gentle_palette_lock,
    extract_emissive_glow,
    harmonize_outer_contour,
    is_magenta_bg,
    load_palette_spec,
    parse_hex_rgb,
    remove_magenta_and_despill,
)
from .qc import measure_strip_qc
from .raster import shift_2d
from .specs import ALL_ARCHETYPES, ARCH_GRID_1X4, ARCH_GRID_2X4, ARCH_HEAD_RATIO
from .stabilize import stabilize_strip_array


# ==============================================================================
# Per-Slot 2D Sub-Pixel Phase-Lock
# ==============================================================================


def _phase_discrepancy_score(
    arr: np.ndarray,
    sx: float,
    sy: float,
    vx0: int,
    vx1: int,
    vy0: int,
    vy1: int,
    ox: float,
    oy: float,
) -> float:
    """Multi-radius intra-cell color discrepancy score with symmetric sub-pixel valley minimum."""
    H, W = arr.shape[:2]
    vx = np.arange(vx0, vx1, dtype=np.float32)
    vy = np.arange(vy0, vy1, dtype=np.float32)

    total = 0.0
    for f_lo, f_hi, weight in ((0.30, 0.70, 2.0), (0.18, 0.82, 1.0), (0.06, 0.94, 0.45)):
        xs1 = np.clip(np.floor((vx + f_lo) * sx + ox).astype(int), 0, W - 1)
        xs2 = np.clip(np.floor((vx + f_hi) * sx + ox).astype(int), 0, W - 1)
        ys1 = np.clip(np.floor((vy + f_lo) * sy + oy).astype(int), 0, H - 1)
        ys2 = np.clip(np.floor((vy + f_hi) * sy + oy).astype(int), 0, H - 1)
        a = arr[np.ix_(ys1, xs1)].astype(np.float32)
        b = arr[np.ix_(ys2, xs2)].astype(np.float32)
        c = arr[np.ix_(ys1, xs2)].astype(np.float32)
        d = arr[np.ix_(ys2, xs1)].astype(np.float32)
        diff = np.abs(a - b) + np.abs(c - d)
        total += weight * float(diff.mean())
    return total / 3.45


def find_global_phase(arr: np.ndarray, gw: int, gh: int) -> tuple[tuple[float, float], float]:
    """Coarse global full-period 2D phase estimate across the entire sheet."""
    H, W = arr.shape[:2]
    sx = W / float(gw)
    sy = H / float(gh)
    shifts = np.linspace(-0.45, 0.45, 11)
    best_sc = 1e18
    best_off = (0.0, 0.0)
    for dy_f in shifts:
        oy = float(dy_f * sy)
        for dx_f in shifts:
            ox = float(dx_f * sx)
            sc = _phase_discrepancy_score(arr, sx, sy, 0, gw, 0, gh, ox, oy)
            sc += 1e-5 * (ox * ox + oy * oy)
            if sc < best_sc:
                best_sc = sc
                best_off = (ox, oy)
    return best_off, best_sc


def find_slot_phase_2d(
    arr: np.ndarray,
    sx: float,
    sy: float,
    vx0: int,
    vx1: int,
    vy0: int,
    vy1: int,
    init_off: tuple[float, float] = (0.0, 0.0),
) -> tuple[tuple[float, float], float]:
    """Coarse-to-fine independent 2D sub-pixel phase search with valley-centroid centering."""
    ox_init, oy_init = init_off

    # Stage 1: Full-period coarse grid around global phase
    coarse_fracs = np.linspace(-0.48, 0.48, 13)
    best_sc = 1e18
    best_off = (ox_init, oy_init)
    for dy_f in coarse_fracs:
        oy = oy_init + float(dy_f * sy)
        for dx_f in coarse_fracs:
            ox = ox_init + float(dx_f * sx)
            sc = _phase_discrepancy_score(arr, sx, sy, vx0, vx1, vy0, vy1, ox, oy)
            sc += 1e-6 * ((ox - ox_init) ** 2 + (oy - oy_init) ** 2)
            if sc < best_sc:
                best_sc = sc
                best_off = (ox, oy)

    # Stage 2: Fine grid clamped cleanly even on low-res inputs (sx < 2 or sy < 2)!
    ox0, oy0 = best_off
    rad_x = min(sx * 0.25, 3.0) if sx < 2.0 else max(1.5, min(sx * 0.25, 3.0))
    rad_y = min(sy * 0.25, 3.0) if sy < 2.0 else max(1.5, min(sy * 0.25, 3.0))
    step_x = 0.5 if sx >= 2.0 else max(0.125, rad_x / 3.0)
    step_y = 0.5 if sy >= 2.0 else max(0.125, rad_y / 3.0)
    fine_dx = np.arange(-rad_x, rad_x + 1e-4, step_x) if rad_x > 1e-4 else np.array([0.0])
    fine_dy = np.arange(-rad_y, rad_y + 1e-4, step_y) if rad_y > 1e-4 else np.array([0.0])

    grid_pts: list[tuple[float, float, float]] = []
    min_raw = 1e18
    for ddy in fine_dy:
        oy = oy0 + float(ddy)
        for ddx in fine_dx:
            ox = ox0 + float(ddx)
            raw_sc = _phase_discrepancy_score(arr, sx, sy, vx0, vx1, vy0, vy1, ox, oy)
            grid_pts.append((ox, oy, raw_sc))
            if raw_sc < min_raw:
                min_raw = raw_sc

    tol = max(1e-4, min_raw * 0.005)
    valley = [(ox, oy) for ox, oy, sc in grid_pts if sc <= min_raw + tol]
    if len(valley) == len(grid_pts):
        return (ox_init, oy_init), min_raw

    cx = float(np.mean([p[0] for p in valley]))
    cy = float(np.mean([p[1] for p in valley]))
    final_sc = _phase_discrepancy_score(arr, sx, sy, vx0, vx1, vy0, vy1, cx, cy)

    # Proven 0.985 anti-jitter guard: keep global phase unless local refinement improves >= 1.5%
    init_sc = _phase_discrepancy_score(arr, sx, sy, vx0, vx1, vy0, vy1, ox_init, oy_init)
    if init_sc > 0.0 and final_sc >= init_sc * 0.985:
        return (ox_init, oy_init), init_sc
    return (cx, cy), final_sc


# ==============================================================================
# Vector RGB Medoid Sampling (Zero Phantom Colors!)
# ==============================================================================


def rgb_medoid_3x3(stack: np.ndarray) -> np.ndarray:
    """
    Given a (9, H, W, 3) uint8 stack of 3x3 inner-core RGB samples, returns (H, W, 3) uint8
    selecting at every pixel the ACTUAL input RGB minimizing total L1 distance to all 9
    samples (never synthesizing phantom colors across sharp outline/highlight boundaries).
    """
    if stack.ndim != 4 or stack.shape[0] != 9 or stack.shape[-1] != 3:
        raise ValueError(f"Expected stack shape (9, H, W, 3), got {stack.shape}")
    sh, sw = stack.shape[1], stack.shape[2]
    s = stack.astype(np.int32)
    dists = np.abs(s[:, None, :, :, :] - s[None, :, :, :, :]).sum(axis=-1)
    total_d = dists.sum(axis=1).astype(np.float32)
    total_d[4] -= 0.05  # Deterministic tie-breaker favoring dead-center (0.50, 0.50)
    best_idx = np.argmin(total_d, axis=0)
    yy, xx = np.indices((sh, sw))
    return stack[best_idx, yy, xx].astype(np.uint8)


def sample_slot_medoid(
    arr: np.ndarray,
    sx: float,
    sy: float,
    vx0: int,
    vx1: int,
    vy0: int,
    vy1: int,
    init_off: tuple[float, float] = (0.0, 0.0),
) -> tuple[np.ndarray, float, float, tuple[float, float]]:
    """Per-slot 2D phase-lock + 3x3 inner-core Vector RGB Medoid sampling."""
    H, W = arr.shape[:2]
    (ox, oy), var_sc = find_slot_phase_2d(arr, sx, sy, vx0, vx1, vy0, vy1, init_off=init_off)

    vx = np.arange(vx0, vx1, dtype=np.float32)
    vy = np.arange(vy0, vy1, dtype=np.float32)
    fracs = (0.36, 0.50, 0.64)
    samples = []
    for fy in fracs:
        ys = np.clip(np.floor((vy + fy) * sy + oy).astype(int), 0, H - 1)
        for fx in fracs:
            xs = np.clip(np.floor((vx + fx) * sx + ox).astype(int), 0, W - 1)
            samples.append(arr[np.ix_(ys, xs)])
    stack = np.stack(samples, axis=0)
    grid_rgb = rgb_medoid_3x3(stack)

    mad = np.abs(stack.astype(np.int16) - grid_rgb[None].astype(np.int16)).mean(axis=-1)
    strong_bg, _ = is_magenta_bg(grid_rgb)
    fg = ~strong_bg
    leak_pct = float((mad.mean(axis=0)[fg] > 18.0).mean() * 100.0) if np.any(fg) else 0.0
    return grid_rgb, leak_pct, var_sc, (ox, oy)


# ==============================================================================
# V2 Native-Pitch Gradient-Autocorrelation Detector & Top-45% Head Integer X-Lock
# ==============================================================================


def _detect_native_period(
    grad_1d: np.ndarray,
    p_min: float = 6.0,
    p_max: float = 10.5,
    n: int = 226,
    *,
    default_p: float | None = None,
) -> float:
    """
    Detects exact native NB3 virtual-pixel block pitch via 1D gradient autocorrelation.
    Uses adaptive phase density (>= 2 samples per pixel) so thin 1px pixel-grid spikes
    are never skipped even at large virtual-pixel pitches (e.g. 16-20px).
    """
    g = np.asarray(grad_1d, dtype=np.float64)
    length = len(g)
    fallback = float(default_p) if default_p is not None else float(0.5 * (p_min + p_max))
    if length < 2 or p_max <= p_min or float(g.max()) <= 1e-9:
        return fallback

    n_steps = max(2, int(n))
    scores: list[tuple[float, float]] = []
    best_s = -1.0
    for p in np.linspace(float(p_min), float(p_max), n_steps):
        p_f = float(p)
        if p_f < 1.0:
            continue
        n_phases = max(12, int(math.ceil(p_f * 2.0)))
        mx = -1.0
        for ph in np.linspace(0.0, p_f, n_phases, endpoint=False):
            idx = np.round(np.arange(ph, length, p_f)).astype(int)
            idx = idx[(idx >= 0) & (idx < length)]
            if len(idx) == 0:
                continue
            sc = float(g[idx].mean())
            if sc > mx:
                mx = sc
        scores.append((p_f, mx))
        if mx > best_s:
            best_s = mx

    if not scores or best_s <= 1e-9:
        return fallback

    # Center on the first (fundamental) peak plateau so flat spikes never bias toward p_min
    # and exact harmonics (2*P) separated by a valley never contaminate the estimate.
    tol = max(1e-9, best_s * 1e-4)
    i0 = next(i for i, (_, sc) in enumerate(scores) if sc >= best_s - tol)
    i1 = i0
    while i1 + 1 < len(scores) and scores[i1 + 1][1] >= best_s - tol:
        i1 += 1
    return float(np.mean([scores[i][0] for i in range(i0, i1 + 1)]))


detect_native_period = _detect_native_period


def _auto_pitch_phase_discrepancy(
    arr: np.ndarray,
    step_x: float,
    step_y: float,
    x_origin: float,
    y_origin: float,
    vx: np.ndarray,
    vy: np.ndarray,
    sx_lo: int,
    sx_hi: int,
    sy_lo: int,
    sy_hi: int,
    ox: float,
    oy: float,
) -> float:
    """Multi-radius intra-cell color discrepancy score evaluated at native pitch (step_x, step_y)."""
    total = 0.0
    for f_lo, f_hi, weight in ((0.30, 0.70, 2.0), (0.18, 0.82, 1.0), (0.06, 0.94, 0.45)):
        xs1 = np.clip(np.floor(x_origin + (vx + f_lo) * step_x + ox).astype(int), sx_lo, sx_hi)
        xs2 = np.clip(np.floor(x_origin + (vx + f_hi) * step_x + ox).astype(int), sx_lo, sx_hi)
        ys1 = np.clip(np.floor(y_origin + (vy + f_lo) * step_y + oy).astype(int), sy_lo, sy_hi)
        ys2 = np.clip(np.floor(y_origin + (vy + f_hi) * step_y + oy).astype(int), sy_lo, sy_hi)
        a = arr[np.ix_(ys1, xs1)].astype(np.float32)
        b = arr[np.ix_(ys2, xs2)].astype(np.float32)
        c = arr[np.ix_(ys1, xs2)].astype(np.float32)
        d = arr[np.ix_(ys2, xs1)].astype(np.float32)
        diff = np.abs(a - b) + np.abs(c - d)
        total += weight * float(diff.mean())
    return total / 3.45


def _sample_auto_pitch_slot_medoid(
    arr: np.ndarray,
    step_x: float,
    step_y: float,
    x_origin: float,
    y_origin: float,
    vw: int,
    vh: int,
    sx_lo: int,
    sx_hi: int,
    sy_lo: int,
    sy_hi: int,
) -> tuple[np.ndarray, float, float, tuple[float, float]]:
    """
    Per-slot 2D phase-lock + 3x3 Vector RGB Medoid sampling at detected native pitch
    `(step_x, step_y)`, strictly clamping out-of-slot samples to `#FF00FF` so wide hair,
    capes, or weapons can never bleed across adjacent slots.
    """
    vx_all = np.arange(vw, dtype=np.float32)
    vy_all = np.arange(vh, dtype=np.float32)

    vx_in = vx_all[
        (x_origin + vx_all * step_x >= sx_lo) & (x_origin + (vx_all + 1.0) * step_x <= sx_hi + 1)
    ]
    vy_in = vy_all[
        (y_origin + vy_all * step_y >= sy_lo) & (y_origin + (vy_all + 1.0) * step_y <= sy_hi + 1)
    ]
    vx_eval = vx_in if len(vx_in) >= 2 else vx_all
    vy_eval = vy_in if len(vy_in) >= 2 else vy_all

    # Stage 1: Full-period coarse grid covering [-0.5, +0.5)
    coarse_fracs = np.linspace(-0.5, 0.5, 13, endpoint=False)
    best_sc = 1e18
    best_off = (0.0, 0.0)
    for dy_f in coarse_fracs:
        oy = float(dy_f * step_y)
        for dx_f in coarse_fracs:
            ox = float(dx_f * step_x)
            sc = _auto_pitch_phase_discrepancy(
                arr,
                step_x,
                step_y,
                x_origin,
                y_origin,
                vx_eval,
                vy_eval,
                sx_lo,
                sx_hi,
                sy_lo,
                sy_hi,
                ox,
                oy,
            )
            sc += 1e-6 * (ox * ox + oy * oy)
            if sc < best_sc:
                best_sc = sc
                best_off = (ox, oy)

    # Stage 2: Fine valley-centroid centering
    ox0, oy0 = best_off
    rad_x = min(step_x * 0.25, 3.0) if step_x < 2.0 else max(1.0, min(step_x * 0.25, 3.0))
    rad_y = min(step_y * 0.25, 3.0) if step_y < 2.0 else max(1.0, min(step_y * 0.25, 3.0))
    step_fx = 0.5 if step_x >= 2.0 else max(0.125, rad_x / 3.0)
    step_fy = 0.5 if step_y >= 2.0 else max(0.125, rad_y / 3.0)
    fine_dx = np.arange(-rad_x, rad_x + 1e-4, step_fx) if rad_x > 1e-4 else np.array([0.0])
    fine_dy = np.arange(-rad_y, rad_y + 1e-4, step_fy) if rad_y > 1e-4 else np.array([0.0])

    grid_pts: list[tuple[float, float, float]] = []
    min_raw = 1e18
    for ddy in fine_dy:
        oy = oy0 + float(ddy)
        for ddx in fine_dx:
            ox = ox0 + float(ddx)
            raw_sc = _auto_pitch_phase_discrepancy(
                arr,
                step_x,
                step_y,
                x_origin,
                y_origin,
                vx_eval,
                vy_eval,
                sx_lo,
                sx_hi,
                sy_lo,
                sy_hi,
                ox,
                oy,
            )
            grid_pts.append((ox, oy, raw_sc))
            if raw_sc < min_raw:
                min_raw = raw_sc

    tol = max(1e-4, min_raw * 0.005)
    valley = [(ox, oy) for ox, oy, sc in grid_pts if sc <= min_raw + tol]
    if len(valley) == len(grid_pts):
        ox_best, oy_best, var_sc = ox0, oy0, min_raw
    else:
        ox_best = float(np.mean([p[0] for p in valley]))
        oy_best = float(np.mean([p[1] for p in valley]))
        var_sc = _auto_pitch_phase_discrepancy(
            arr,
            step_x,
            step_y,
            x_origin,
            y_origin,
            vx_eval,
            vy_eval,
            sx_lo,
            sx_hi,
            sy_lo,
            sy_hi,
            ox_best,
            oy_best,
        )

    # 3x3 inner-core Vector RGB Medoid sampling clamped to slot bounds
    fracs = (0.36, 0.50, 0.64)
    samples = []
    for fy in fracs:
        ys = np.clip(np.floor(y_origin + (vy_all + fy) * step_y + oy_best).astype(int), sy_lo, sy_hi)
        for fx in fracs:
            xs = np.clip(np.floor(x_origin + (vx_all + fx) * step_x + ox_best).astype(int), sx_lo, sx_hi)
            samples.append(arr[np.ix_(ys, xs)])
    stack = np.stack(samples, axis=0)
    grid_rgb = rgb_medoid_3x3(stack)

    # Mask any virtual pixels whose center fell outside the slot boundary to pure #FF00FF
    x_centers = x_origin + (vx_all + 0.5) * step_x + ox_best
    y_centers = y_origin + (vy_all + 0.5) * step_y + oy_best
    out_x = (x_centers < sx_lo) | (x_centers > sx_hi)
    out_y = (y_centers < sy_lo) | (y_centers > sy_hi)
    if np.any(out_x):
        grid_rgb[:, out_x] = (255, 0, 255)
    if np.any(out_y):
        grid_rgb[out_y, :] = (255, 0, 255)

    mad = np.abs(stack.astype(np.int16) - grid_rgb[None].astype(np.int16)).mean(axis=-1)
    strong_bg, _ = is_magenta_bg(grid_rgb)
    fg = ~strong_bg
    leak_pct = float((mad.mean(axis=0)[fg] > 18.0).mean() * 100.0) if np.any(fg) else 0.0
    return grid_rgb, leak_pct, var_sc, (ox_best, oy_best)


def align_strip_head_x_integer(
    strip_arr: np.ndarray,
    cell: int,
    *,
    max_dx: int = 2,
    head_band_ratio: float = 0.45,
) -> tuple[np.ndarray, list[int]]:
    """
    Zero-wobble integer X-alignment of F2..Fn against F1 using the top-45% head template
    (eliminating +-0.5px centroid rounding wobble). Uses strictly zero-padded `shift_2d`
    so pixels near cell borders NEVER wrap around to the opposite side!
    """
    out = strip_arr.copy()
    n_frames = out.shape[1] // cell
    applied_dxs = [0] * n_frames
    if n_frames < 2:
        return out, applied_dxs

    ref_idx: int | None = None
    ref_y0 = 0
    ref_y1 = 0
    for fi in range(n_frames):
        sub = out[:, fi * cell : (fi + 1) * cell]
        ys, _ = np.where(sub[..., 3] > 0)
        if len(ys) > 0:
            ref_idx = fi
            ref_y0, ref_y1 = int(ys.min()), int(ys.max())
            break
    if ref_idx is None:
        return out, applied_dxs

    ref_arr = out[:, ref_idx * cell : (ref_idx + 1) * cell]
    h_band = min(cell - ref_y0, max(8, int((ref_y1 - ref_y0) * head_band_ratio)))
    if h_band < 4:
        return out, applied_dxs

    ref_head_full = ref_arr[ref_y0 : ref_y0 + h_band, :, :3].astype(np.float32)
    ref_mask_full = ref_arr[ref_y0 : ref_y0 + h_band, :, 3] > 0
    if not np.any(ref_mask_full):
        return out, applied_dxs

    for fi in range(n_frames):
        if fi == ref_idx:
            continue
        fi_arr = out[:, fi * cell : (fi + 1) * cell]
        ysi, _ = np.where(fi_arr[..., 3] > 0)
        if len(ysi) == 0:
            continue
        y0_i = int(ysi.min())
        band = min(h_band, cell - y0_i)
        if band < max(4, h_band // 2):
            continue

        ref_head = ref_head_full[:band]
        ref_mask = ref_mask_full[:band]

        best_dx = 0
        best_err = 1e18
        for dx_try in range(-max_dx, max_dx + 1):
            shifted = shift_2d(fi_arr, 0, dx_try, 0)
            head_i = shifted[y0_i : y0_i + band, :, :3].astype(np.float32)
            mask_i = shifted[y0_i : y0_i + band, :, 3] > 0
            both = ref_mask & mask_i
            union = ref_mask | mask_i
            if not np.any(union):
                continue
            iou_pen = (1.0 - float(both.sum()) / float(union.sum())) * 255.0
            col_err = float(np.abs(head_i[both] - ref_head[both]).mean()) if np.any(both) else 255.0
            err = col_err + iou_pen * 1.5 + 1e-4 * abs(dx_try)
            if err < best_err:
                best_err = err
                best_dx = dx_try

        if best_dx != 0:
            out[:, fi * cell : (fi + 1) * cell] = shift_2d(fi_arr, 0, best_dx, 0)
            applied_dxs[fi] = best_dx

    return out, applied_dxs


# ==============================================================================
# Archetype-Scaled Sliver Pruning & Isolated Cell Placement
# ==============================================================================


def prune_slot_slivers(slot: np.ndarray, *, keep_detached: bool = False) -> np.ndarray:
    """
    Drops tiny neighbor-slot cape/limb slivers touching slot borders (`area < max(8, 10% of main)`)
    and distant 1-2px background dust specks, while strictly preserving:
      - The main character component (including compact `chibi_32` silhouettes).
      - Detached interior sparks / magic particles / floating pixels within `<= 3px` of
        the main body (or ALL non-border detached components when `keep_detached=True`).
    """
    fg = slot[..., 3] > 0
    sh, sw = fg.shape
    visited = np.zeros((sh, sw), dtype=bool)
    comps: list[tuple[int, bool, list[tuple[int, int]]]] = []
    for y in range(sh):
        for x in range(sw):
            if fg[y, x] and not visited[y, x]:
                q = [(y, x)]
                visited[y, x] = True
                pts: list[tuple[int, int]] = []
                touch = False
                qi = 0
                while qi < len(q):
                    cy, cx = q[qi]
                    qi += 1
                    pts.append((cy, cx))
                    if cx == 0 or cx == sw - 1 or cy == 0 or cy == sh - 1:
                        touch = True
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            if dy == 0 and dx == 0:
                                continue
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < sh and 0 <= nx < sw and fg[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((ny, nx))
                comps.append((len(pts), touch, pts))

    if not comps:
        return slot

    main_idx = int(np.argmax([c[0] for c in comps]))
    max_area = comps[main_idx][0]
    main_pts = comps[main_idx][2]
    main_mask = np.zeros((sh, sw), dtype=bool)
    for py, px in main_pts:
        main_mask[py, px] = True

    border_thr = max(8, int(max_area * 0.10))

    for idx, (area, touch, pts) in enumerate(comps):
        if idx == main_idx:
            continue
        if touch and area < border_thr:
            for py, px in pts:
                slot[py, px] = (0, 0, 0, 0)
            continue
        if area <= 2 and not keep_detached:
            # Keep interior sparks/magic particles within <= 3px of the main character!
            near_main = False
            for py, px in pts:
                y_lo, y_hi = max(0, py - 3), min(sh, py + 4)
                x_lo, x_hi = max(0, px - 3), min(sw, px + 4)
                if np.any(main_mask[y_lo:y_hi, x_lo:x_hi]):
                    near_main = True
                    break
            if not near_main:
                for py, px in pts:
                    slot[py, px] = (0, 0, 0, 0)
    return slot


# Backward-compatible private alias
_prune_slot_slivers = prune_slot_slivers


def _place_crop_in_isolated_cell(
    crop: np.ndarray,
    cell: int,
    raw_tx: int,
    raw_ty: int,
) -> tuple[np.ndarray, int, int, bool]:
    """
    Places `crop` into a strictly isolated `(cell, cell, 4)` buffer so cross-cell
    overwrite is mathematically impossible.
    When `fh > cell`, anchors grounded feet to the bottom (trimming excess top rows)
    and flags `overflowed=True` rather than silently chopping feet off!
    """
    fh, fw = crop.shape[:2]
    buf = np.zeros((cell, cell, 4), dtype=np.uint8)
    overflowed = False

    if fh <= cell:
        ty = max(0, min(cell - fh, raw_ty))
        src_y0, src_y1 = 0, fh
        dst_y0, dst_y1 = ty, ty + fh
    else:
        # Preserve grounded feet at bottom; trim overhanging top rows!
        overflowed = True
        src_y0 = fh - cell
        src_y1 = fh
        dst_y0, dst_y1 = 0, cell
        ty = 0

    if fw <= cell:
        tx = max(0, min(cell - fw, raw_tx))
        src_x0, src_x1 = 0, fw
        dst_x0, dst_x1 = tx, tx + fw
    else:
        overflowed = True
        src_x0 = (fw - cell) // 2
        src_x1 = src_x0 + cell
        dst_x0, dst_x1 = 0, cell
        tx = 0

    buf[dst_y0:dst_y1, dst_x0:dst_x1] = crop[src_y0:src_y1, src_x0:src_x1]
    return buf, tx, ty, overflowed


def _recompute_frame_stats(
    strip_arr: np.ndarray,
    cell: int,
    slot_offsets: list[list[float]],
    overflow_flags: list[bool],
) -> list[dict[str, Any]]:
    """Computes fresh per-frame bounding boxes AFTER any stabilization / post-processing."""
    n_frames = strip_arr.shape[1] // cell
    stats: list[dict[str, Any]] = []
    for f_idx in range(n_frames):
        sub = strip_arr[:, f_idx * cell : (f_idx + 1) * cell]
        ys, xs = np.where(sub[..., 3] > 0)
        ox_k, oy_k = slot_offsets[f_idx] if f_idx < len(slot_offsets) else [0.0, 0.0]
        ov = overflow_flags[f_idx] if f_idx < len(overflow_flags) else False
        if len(ys) == 0:
            stats.append(
                {
                    "frame": f_idx + 1,
                    "h": 0,
                    "w": 0,
                    "oxPx": ox_k,
                    "oyPx": oy_k,
                    "overflow": ov,
                }
            )
            continue
        y0, y1 = int(ys.min()), int(ys.max())
        x0, x1 = int(xs.min()), int(xs.max())
        stats.append(
            {
                "frame": f_idx + 1,
                "h": y1 - y0 + 1,
                "w": x1 - x0 + 1,
                "tx": x0,
                "ty": y0,
                "y0": y0,
                "y1": y1,
                "oxPx": ox_k,
                "oyPx": oy_k,
                "overflow": ov,
            }
        )
    return stats


# ==============================================================================
# Strip Extraction Pipeline (1x4 & 2x4) + Honest Gait Physics QC
# ==============================================================================


def extract_strip(
    img_path: str | Path,
    archetype: str,
    *,
    layout: str = "auto",
    auto_pitch: bool = False,
    out_strip_path: str | Path | None = None,
    outline_hex: str | None = None,
    palette_lock: str | None = None,
    palette_strength: float = 0.62,
    emit_glow: bool = False,
    stabilize: bool = False,
    lock_head: bool = False,
    keep_detached: bool = False,
    cycle: str = "walk",
    emit_qc_json: bool = True,
) -> dict[str, Any]:
    """
    Extracts a crisp transparent pixel-art strip PNG + Honest Gait Physics QC JSON.

    When `auto_pitch=True`, auto-detects native virtual-pixel pitch via gradient
    autocorrelation, applies top-45% head integer X-lock, and applies flat-ground
    foot lock per frame (ideal for grounded idle/walk/run cycles; use default
    extraction with `auto_pitch=False` when preserving airborne vertical lift in
    jump strips).
    """
    if archetype not in ARCH_GRID_1X4:
        raise ValueError(f"Unsupported archetype {archetype!r}; choose from {ALL_ARCHETYPES}")

    im = Image.open(img_path).convert("RGB")
    arr = np.array(im)
    H, W = arr.shape[:2]
    aspect = W / float(max(1, H))
    warnings: list[str] = []

    resolved_layout = layout
    if resolved_layout == "auto":
        if 0.85 <= aspect <= 1.15:
            raise ValueError(
                f"Ambiguous 1:1 square input ({W}x{H}, aspect={aspect:.2f}) passed to --layout auto. "
                "Expected 4:3 (2x4) or 16:9 (1x4) NB3 pose card; pass --layout 2x4 or --layout 1x4 explicitly if intended."
            )
        resolved_layout = "2x4" if (aspect < 1.50 and archetype in ARCH_GRID_2X4) else "1x4"
    elif 0.85 <= aspect <= 1.15:
        warnings.append(f"Input image is ~1:1 square ({W}x{H}); verify layout={resolved_layout!r} matches card.")

    if resolved_layout == "2x4":
        if archetype not in ARCH_GRID_2X4:
            raise ValueError(
                f"Archetype {archetype!r} does not define a 2x4 grid; use --layout 1x4"
            )
        cfg = ARCH_GRID_2X4[archetype]
        n_frames = 8
        gw, gh = cfg["grid"]
        x_bounds = cfg["x_bounds"]
        y_bounds = cfg["y_bounds"]
        centers = cfg["centers"]
        row_base_y = cfg["row_base_y"]
        slots = [
            (
                f,
                x_bounds[f % 4],
                x_bounds[(f % 4) + 1],
                y_bounds[f // 4],
                y_bounds[(f // 4) + 1],
                centers[f % 4],
                row_base_y[f // 4],
            )
            for f in range(8)
        ]
    else:
        cfg = ARCH_GRID_1X4[archetype]
        n_frames = 4
        gw, gh = cfg["grid"]
        x_bounds = cfg["x_bounds"]
        centers = cfg["centers"]
        base_y = cfg["base_y"]
        slots = [
            (f, x_bounds[f], x_bounds[f + 1], 0, gh, centers[f], base_y)
            for f in range(4)
        ]

    cell = int(cfg["cell"])
    foot_y = int(cfg["foot_y"])
    sx = W / float(gw)
    sy = H / float(gh)

    if sx < 2.0 or sy < 2.0:
        warnings.append(
            f"Low-resolution input ({W}x{H} for virtual grid {gw}x{gh}: sx={sx:.2f}, sy={sy:.2f} < 2.0); "
            "fine phase search clamped."
        )

    strip_arr = np.zeros((cell, cell * n_frames, 4), dtype=np.uint8)
    leaks: list[float] = []
    vars_: list[float] = []
    slot_offsets: list[list[float]] = []
    overflow_flags: list[bool] = []
    total_despilled = 0
    overflow_frames = 0
    head_align_dxs = [0] * n_frames
    step_x = sx
    step_y = sy

    if auto_pitch:
        arr_f = arr.astype(np.float32)
        gx = np.abs(np.diff(arr_f, axis=1)).mean(axis=(0, 2))
        gy = np.abs(np.diff(arr_f, axis=0)).mean(axis=(1, 2))
        if sx >= 2.0:
            p_lo_x = max(2.0, sx * 0.78)
            p_hi_x = max(p_lo_x + 0.5, sx * 1.28)
            step_x = _detect_native_period(gx, p_lo_x, p_hi_x, n=201, default_p=sx)
        if sy >= 2.0:
            p_lo_y = max(2.0, sy * 0.78)
            p_hi_y = max(p_lo_y + 0.5, sy * 1.28)
            step_y = _detect_native_period(gy, p_lo_y, p_hi_y, n=201, default_p=sy)

        global_off = (0.0, 0.0)
        global_var = 0.0

        for f_idx, vx0, vx1, vy0, vy1, _slot_cx, _slot_base_y in slots:
            sx_lo = int(round(vx0 * sx))
            sx_hi = min(W - 1, max(sx_lo, int(round(vx1 * sx)) - 1))
            sy_lo = int(round(vy0 * sy))
            sy_hi = min(H - 1, max(sy_lo, int(round(vy1 * sy)) - 1))

            slot_raw = arr[sy_lo : sy_hi + 1, sx_lo : sx_hi + 1]
            strong_bg_raw, _ = is_magenta_bg(slot_raw)
            fg_raw = ~strong_bg_raw
            ys_r, xs_r = np.where(fg_raw)
            if len(ys_r) == 0:
                leaks.append(0.0)
                vars_.append(0.0)
                slot_offsets.append([0.0, 0.0])
                overflow_flags.append(False)
                continue

            xs_r_min = sx_lo + int(xs_r.min())
            xs_r_max = sx_lo + int(xs_r.max())
            ys_r_min = sy_lo + int(ys_r.min())
            ys_r_max = sy_lo + int(ys_r.max())
            cx_raw = 0.5 * (xs_r_min + xs_r_max)
            y_bot_raw = ys_r_max + 0.5

            slot_w_raw = sx_hi - sx_lo + 1
            slot_h_raw = sy_hi - sy_lo + 1
            w_virt = (xs_r_max - xs_r_min + 1) / step_x
            h_virt = (ys_r_max - ys_r_min + 1) / step_y
            # Archetype-generic virtual grid size (never hardcodes vh=62; works for 32/48/64/96/128!)
            vw = max(int(math.ceil(w_virt)) + 4, min(cell, int(round(slot_w_raw / step_x)) + 2))
            vh = max(int(math.ceil(h_virt)) + 4, min(cell, int(round(slot_h_raw / step_y)) + 2))

            x_origin = cx_raw - (vw * 0.5) * step_x
            y_origin = y_bot_raw - (vh - 2) * step_y

            srgb, lk, vs, (ox_k, oy_k) = _sample_auto_pitch_slot_medoid(
                arr, step_x, step_y, x_origin, y_origin, vw, vh, sx_lo, sx_hi, sy_lo, sy_hi
            )
            leaks.append(lk)
            vars_.append(vs)
            slot_offsets.append([round(ox_k, 2), round(oy_k, 2)])

            slot_rgba, despilled = remove_magenta_and_despill(srgb)
            total_despilled += despilled
            slot_rgba = prune_slot_slivers(slot_rgba, keep_detached=keep_detached)

            ys, xs = np.where(slot_rgba[..., 3] > 0)
            if len(ys) == 0:
                overflow_flags.append(False)
                continue

            y_min, y_max = int(ys.min()), int(ys.max())
            x_min, x_max = int(xs.min()), int(xs.max())
            crop = slot_rgba[y_min : y_max + 1, x_min : x_max + 1]

            fg_slot = slot_rgba[..., 3] > 0
            h_top = max(2, int((y_max - y_min) * 0.35))
            _, hxs = np.where(fg_slot[y_min : y_min + h_top, :])
            head_cx = float(hxs.mean()) if len(hxs) > 0 else float(xs.mean())

            raw_tx = int(round((cell * 0.5) - head_cx)) + x_min
            raw_ty = foot_y - (y_max - y_min)
            slot_cell, _, _, overflowed = _place_crop_in_isolated_cell(crop, cell, raw_tx, raw_ty)
            if overflowed:
                overflow_frames += 1
            overflow_flags.append(overflowed)
            strip_arr[:, f_idx * cell : (f_idx + 1) * cell] = slot_cell

        # Top-45% head template integer X-alignment (zero-padded shift_2d; eliminates +-0.5px wobble)
        strip_arr, head_align_dxs = align_strip_head_x_integer(strip_arr, cell)
    else:
        global_off, global_var = find_global_phase(arr, gw, gh)

        for f_idx, vx0, vx1, vy0, vy1, slot_cx, slot_base_y in slots:
            srgb, lk, vs, (ox_k, oy_k) = sample_slot_medoid(
                arr, sx, sy, vx0, vx1, vy0, vy1, init_off=global_off
            )
            leaks.append(lk)
            vars_.append(vs)
            slot_offsets.append([round(ox_k, 2), round(oy_k, 2)])

            slot_rgba, despilled = remove_magenta_and_despill(srgb)
            total_despilled += despilled
            slot_rgba = prune_slot_slivers(slot_rgba, keep_detached=keep_detached)

            ys, xs = np.where(slot_rgba[..., 3] > 0)
            if len(ys) == 0:
                overflow_flags.append(False)
                continue

            y_min, y_max = int(ys.min()), int(ys.max())
            x_min, x_max = int(xs.min()), int(xs.max())
            crop = slot_rgba[y_min : y_max + 1, x_min : x_max + 1]

            raw_tx = (vx0 + x_min) - slot_cx + (cell // 2)
            raw_ty = (vy0 + y_min) - slot_base_y + foot_y
            slot_cell, _, _, overflowed = _place_crop_in_isolated_cell(crop, cell, raw_tx, raw_ty)
            if overflowed:
                overflow_frames += 1
            overflow_flags.append(overflowed)
            strip_arr[:, f_idx * cell : (f_idx + 1) * cell] = slot_cell

    # Optional stabilization BEFORE recomputing frame_stats & QC!
    applied_dxs = list(head_align_dxs)
    if stabilize or lock_head:
        strip_arr, stab_dxs, _, _ = stabilize_strip_array(
            strip_arr, cell, lock_head=lock_head
        )
        applied_dxs = [a + b for a, b in zip(applied_dxs, stab_dxs)]

    # Optional outer contour harmonization
    harmonized_px = 0
    if outline_hex:
        outline_rgb = parse_hex_rgb(outline_hex)
        for fi in range(n_frames):
            sub = strip_arr[:, fi * cell : (fi + 1) * cell]
            sub_h, cnt = harmonize_outer_contour(sub, outline_rgb=outline_rgb)
            strip_arr[:, fi * cell : (fi + 1) * cell] = sub_h
            harmonized_px += cnt

    # Optional Gentle OKLab Palette Lock (protects outer contour regardless of luminance!)
    if palette_lock:
        pal = load_palette_spec(palette_lock)
        for fi in range(n_frames):
            sub = strip_arr[:, fi * cell : (fi + 1) * cell]
            strip_arr[:, fi * cell : (fi + 1) * cell] = apply_gentle_palette_lock(
                sub, pal, strength=palette_strength, protect_outer_contour=True
            )

    # Fresh frame_stats computed AFTER stabilize/outline/palette so coordinates are never stale!
    frame_stats = _recompute_frame_stats(strip_arr, cell, slot_offsets, overflow_flags)

    strip_out = Image.fromarray(strip_arr, "RGBA")
    out_path_str: str | None = None
    glow_out_path_str: str | None = None
    glow_core_px = 0

    if out_strip_path is not None:
        out_p = Path(out_strip_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        strip_out.save(out_p)
        out_path_str = str(out_p)

        if emit_glow:
            glow_arr, glow_core_px = extract_emissive_glow(strip_arr, cell)
            glow_p = out_p.with_name(out_p.stem + "_glow.png")
            Image.fromarray(glow_arr, "RGBA").save(glow_p)
            glow_out_path_str = str(glow_p)

    # Honest cycle-aware Gait Physics QC Report
    head_ratio = ARCH_HEAD_RATIO.get(cell, 0.36)
    gait_qc = measure_strip_qc(strip_arr, cell, neck_rel=head_ratio, cycle=cycle)

    ox_vals = [o[0] for o in slot_offsets]
    oy_vals = [o[1] for o in slot_offsets]
    dx_spread = round(float(max(ox_vals) - min(ox_vals)), 2) if ox_vals else 0.0
    dy_spread = round(float(max(oy_vals) - min(oy_vals)), 2) if oy_vals else 0.0
    max_spread = round(max(dx_spread, dy_spread), 2)

    leak_pct = round(float(np.mean(leaks)), 2) if leaks else 0.0
    var_score = round(float(np.mean(vars_)), 2) if vars_ else round(global_var, 2)

    passed = bool(
        gait_qc["clipFrames"] == 0
        and gait_qc["emptyFrames"] == 0
        and overflow_frames == 0
        and not gait_qc["floatingFootAlert"]
    )

    qc_report: dict[str, Any] = {
        "input": str(img_path),
        "output": out_path_str,
        "archetype": archetype,
        "layout": resolved_layout,
        "autoPitch": bool(auto_pitch),
        "nativePitch": [round(float(step_x), 3), round(float(step_y), 3)],
        "cycle": cycle,
        "cell": cell,
        "grid": [gw, gh],
        "frameCount": n_frames,
        "leakPct": leak_pct,
        "leak_pct": leak_pct,
        "varScore": var_score,
        "var_score": var_score,
        "floatingFootAlert": bool(gait_qc["floatingFootAlert"]),
        "maxBobSpanPx": int(gait_qc["bobSpanPx"]),
        "maxNeckShearPx": float(gait_qc["neckShearSpanPx"]),
        "maxHatTipWobblePx": float(gait_qc["hatTipWobblePx"]),
        "maxTorsoCxWobblePx": float(gait_qc["torsoCxWobblePx"]),
        "maxHeadPixelBoilPct": float(gait_qc["headPixelBoilPct"]),
        "clips": int(gait_qc["clipFrames"]),
        "overflowFrames": overflow_frames,
        "perSlotPhaseSpreadPx": {
            "dxSpreadPx": dx_spread,
            "dySpreadPx": dy_spread,
            "maxSpreadPx": max_spread,
            "globalInitPx": [round(global_off[0], 2), round(global_off[1], 2)],
            "perSlotOffsetsPx": slot_offsets,
        },
        "emptyFrames": int(gait_qc["emptyFrames"]),
        "torsoCxWobblePx": float(gait_qc["torsoCxWobblePx"]),
        "headWidthJitterPx": int(gait_qc["headWidthJitterPx"]),
        "minH": int(gait_qc["minH"]),
        "maxH": int(gait_qc["maxH"]),
        "y0PerFrame": gait_qc["y0PerFrame"],
        "y1PerFrame": gait_qc["y1PerFrame"],
        "footPlantF4toF5Px": gait_qc["footPlantF4toF5Px"],
        "footPlantF8toF1Px": gait_qc["footPlantF8toF1Px"],
        "appliedDxPerFrame": applied_dxs,
        "headAlignDxPerFrame": head_align_dxs,
        "despilledPixels": total_despilled,
        "outlineHex": outline_hex,
        "outlineHarmonizedPixels": harmonized_px,
        "paletteLock": palette_lock,
        "glowOutput": glow_out_path_str,
        "glowCorePixels": glow_core_px,
        "warnings": warnings,
        "frames": frame_stats,
        "pass": passed,
    }

    if emit_qc_json and out_strip_path is not None:
        out_p = Path(out_strip_path)
        qc_path = out_p.with_suffix(".qc.json")
        qc_path.write_text(json.dumps(qc_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        qc_report["qcJson"] = str(qc_path)

    return qc_report
