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
    """Extracts a crisp transparent pixel-art strip PNG + Honest Gait Physics QC JSON."""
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

    global_off, global_var = find_global_phase(arr, gw, gh)

    strip_arr = np.zeros((cell, cell * n_frames, 4), dtype=np.uint8)
    leaks: list[float] = []
    vars_: list[float] = []
    slot_offsets: list[list[float]] = []
    overflow_flags: list[bool] = []
    total_despilled = 0
    overflow_frames = 0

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
    applied_dxs = [0] * n_frames
    if stabilize or lock_head:
        strip_arr, applied_dxs, _, _ = stabilize_strip_array(
            strip_arr, cell, lock_head=lock_head
        )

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
