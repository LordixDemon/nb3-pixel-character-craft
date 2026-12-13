"""
Ground-Safe Head+Upper-Spine Stabilizer & Optional Rigid Head Lock.
===================================================================
- P0-1 Fix: `find_core_dx` aligns strictly on the **head + neck + upper-spine core**
  (`12%..46%` from `y0`, with `2.0x` weight on the upper head/face band `14%..34%` and
  trimmed central horizontal core so billowing capes/arms on the flanks NEVER pull the
  head off-center!), plus a **do-no-harm guard** accepting a non-zero `dx` ONLY when it
  genuinely reduces bob-compensated head+upper-spine discrepancy AND does not inflate
  head pixel boiling vs `dx == 0`.
- P0-2 Fix: Safe `int | None` frame bounds — never crashes when Frame 0 or any middle
  frame is empty.
- P1-2 Fix: `--lock-head` fixes off-by-one clearing (`clear_end = max(0, min(cell, neck_y + bob + 1))`),
  supports `ref_frame != 0` in `auto_detect_neck_y`, guards `h_ref == 0`, and clamps
  `bob` so the head top never clips at `y < 0`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .qc import measure_strip_qc
from .specs import ARCH_HEAD_RATIO


def shift_frame(fr: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """Integer-pixel shift with transparent fill (zero interpolation blur)."""
    H, W = fr.shape[:2]
    out = np.zeros_like(fr)
    src_y0 = max(0, -dy)
    src_y1 = min(H, H - dy)
    src_x0 = max(0, -dx)
    src_x1 = min(W, W - dx)
    dst_y0 = max(0, dy)
    dst_y1 = dst_y0 + (src_y1 - src_y0)
    dst_x0 = max(0, dx)
    dst_x1 = dst_x0 + (src_x1 - src_x0)
    if src_y1 > src_y0 and src_x1 > src_x0:
        out[dst_y0:dst_y1, dst_x0:dst_x1] = fr[src_y0:src_y1, src_x0:src_x1]
    return out


def _weighted_core_cost(
    r_band: np.ndarray,
    c_band: np.ndarray,
    row_weights: np.ndarray,
    x0: int,
    x1: int,
) -> tuple[float, float]:
    """
    Computes weighted head+upper-spine core alignment cost and head-band pixel boil %
    strictly inside the trimmed central horizontal core `[x0:x1]`.
    """
    rb = r_band[:, x0:x1]
    cb = c_band[:, x0:x1]
    ra = rb[..., 3] > 0
    ca = cb[..., 3] > 0
    union = ra | ca
    if not np.any(union):
        return 1e9, 100.0

    w2d = row_weights[:, None]  # (bh, 1)
    xor_map = np.logical_xor(ra, ca).astype(np.float32) * 140.0
    rgb_l1 = np.abs(rb[..., :3].astype(np.float32) - cb[..., :3].astype(np.float32)).mean(axis=-1)
    inter = ra & ca
    per_px_cost = xor_map + np.where(inter, rgb_l1, 0.0)
    total_w = float((w2d * union.astype(np.float32)).sum())
    cost = float((w2d * per_px_cost).sum()) / max(1e-6, total_w)

    # Bob-compensated boil % across the same core region
    diff_a = ra != ca
    diff_rgb = rgb_l1 > 16.0
    changed = (diff_a | diff_rgb) & union
    boil_pct = float(changed.sum() / max(1, union.sum()) * 100.0)
    return cost, boil_pct


def find_core_dx(
    ref: np.ndarray,
    cur: np.ndarray,
    y0_ref: int | None,
    y0_cur: int | None,
    h_ref: int | None,
    max_shift: int = 2,
) -> int:
    """
    Finds optimal integer `dx` aligning `cur`'s head + neck + upper-spine core band
    (`12%..46%` from `y0`, with `2.0x` weight on upper head/face `14%..34%` and trimmed
    central horizontal core) to `ref`, with a strict do-no-harm guard against `dx == 0`.
    """
    if y0_ref is None or y0_cur is None or h_ref is None or h_ref < 8:
        return 0

    H, W = ref.shape[:2]
    band_start = int(round(h_ref * 0.12))
    band_end = int(round(h_ref * 0.46))
    ry0 = max(0, y0_ref + band_start)
    ry1 = min(H, y0_ref + band_end)
    cy0 = max(0, y0_cur + band_start)
    cy1 = min(H, y0_cur + band_end)
    bh = min(ry1 - ry0, cy1 - cy0)
    if bh < 4:
        return 0

    r_band = ref[ry0 : ry0 + bh, :]
    c_band = cur[cy0 : cy0 + bh, :]

    # Trimmed central horizontal core based on upper head/face width (ignores billowing
    # capes & outstretched arms on the flanks!)
    face_rel_start = max(0, int(round(h_ref * 0.14)) - band_start)
    face_rel_end = min(bh, max(face_rel_start + 3, int(round(h_ref * 0.34)) - band_start))
    _, head_xs = np.where(r_band[face_rel_start:face_rel_end, :, 3] > 0)
    if len(head_xs) < 4:
        _, head_xs = np.where(r_band[..., 3] > 0)
    if len(head_xs) < 4:
        return 0

    p10 = int(np.floor(np.percentile(head_xs, 10)))
    p90 = int(np.ceil(np.percentile(head_xs, 90)))
    pad = max_shift + 2
    x0 = max(0, p10 - pad)
    x1 = min(W, p90 + pad + 1)
    if x1 - x0 < 4:
        x0, x1 = 0, W

    # 2.0x weight on upper head/face band (14%..34%), 1.0x on neck/upper-spine (34%..46%)
    row_weights = np.ones(bh, dtype=np.float32)
    row_weights[face_rel_start:face_rel_end] = 2.0

    # Baseline cost & boil at dx == 0 (do-no-harm reference!)
    zero_cost, zero_boil = _weighted_core_cost(r_band, c_band, row_weights, x0, x1)

    best_dx = 0
    best_cost = zero_cost
    best_boil = zero_boil
    for dx in range(-max_shift, max_shift + 1):
        if dx == 0:
            continue
        shifted = shift_frame(c_band, dx, 0)
        raw_cost, boil_pct = _weighted_core_cost(r_band, shifted, row_weights, x0, x1)
        penalized_cost = raw_cost + abs(dx) * 0.25
        if penalized_cost < best_cost:
            best_cost = penalized_cost
            best_dx = dx
            best_boil = boil_pct

    if best_dx == 0:
        return 0

    # Do-no-harm guard: accept non-zero dx ONLY if it meaningfully reduces head+upper-spine
    # core discrepancy (>= 4% improvement) AND does NOT worsen head pixel boil!
    best_raw_cost = best_cost - abs(best_dx) * 0.25
    if best_raw_cost <= zero_cost * 0.96 and best_boil <= zero_boil + 0.5:
        return best_dx
    return 0


def auto_detect_neck_y(
    frames: list[np.ndarray],
    y0s: list[int | None],
    h_ref: int | None,
    default_ratio: float = 0.38,
    *,
    ref_frame: int = 0,
) -> int:
    """
    Detects the chin/collar seam row on `frames[ref_frame]` by finding the local width
    constriction (neck/chin pinch) strictly above the shoulders.
    Supports `ref_frame != 0` and safely handles empty/tiny frames.
    """
    if not frames:
        return 0
    r_idx = max(0, min(len(frames) - 1, int(ref_frame)))
    ref = frames[r_idx]
    H = ref.shape[0]
    y0 = y0s[r_idx] if r_idx < len(y0s) else None
    if y0 is None or h_ref is None or h_ref <= 0:
        ys = np.where(ref[..., 3] > 0)[0]
        if len(ys) == 0:
            return 0
        y0 = int(ys.min())
        h_ref = int(ys.max() - y0 + 1)

    lo_frac = max(0.24, default_ratio - 0.10)
    hi_frac = min(0.58, default_ratio + 0.08)
    search_lo = max(y0 + 4, y0 + int(round(h_ref * lo_frac)))
    search_hi = min(H - 4, y0 + int(round(h_ref * hi_frac)))
    a0 = ref[..., 3] > 0

    best_y = min(H - 1, y0 + int(round(h_ref * default_ratio)))
    if search_lo > search_hi:
        return best_y

    best_score = 1e18
    target_y = y0 + h_ref * default_ratio
    for y in range(search_lo, search_hi + 1):
        w_cur = int(a0[y, :].sum())
        w_above = (
            float(np.mean([a0[yy, :].sum() for yy in range(max(y0, y - 3), y)]))
            if y > y0
            else float(w_cur)
        )
        w_below = (
            float(np.mean([a0[yy, :].sum() for yy in range(y + 1, min(H, y + 4))]))
            if y + 1 < H
            else float(w_cur)
        )
        pinch = w_cur - 0.5 * (w_above + w_below)
        dist_pen = abs(y - target_y) * 0.45
        score = pinch + dist_pen
        if score < best_score:
            best_score = score
            best_y = y
    return best_y


def stabilize_strip_array(
    arr: np.ndarray,
    cell: int,
    *,
    lock_head: bool = False,
    neck_y_override: int | None = None,
    head_ratio: float | None = None,
    ref_frame: int = 0,
    symmetric_bob: bool = False,
) -> tuple[np.ndarray, list[int], list[int], int | None]:
    """
    Runs ground-safe horizontal head+upper-spine core alignment and optional rigid
    head+hat lock on a horizontal sprite strip array.

    Returns `(stabilized_arr, applied_dxs, bobs, neck_y)` so callers (e.g. `assemble.py`)
    can mirror the exact integer `dx` shifts onto paired `*_glow.png` sheets!
    """
    n = arr.shape[1] // cell
    if n < 2:
        return arr.copy(), [0] * n, [0] * n, None
    if head_ratio is None:
        head_ratio = ARCH_HEAD_RATIO.get(cell, 0.38)

    frames = [arr[:, i * cell : (i + 1) * cell].copy() for i in range(n)]
    y0s: list[int | None] = []
    hs: list[int | None] = []
    for fr in frames:
        ys = np.where(fr[..., 3] > 0)[0]
        if len(ys):
            y0s.append(int(ys.min()))
            hs.append(int(ys.max() - ys.min() + 1))
        else:
            y0s.append(None)
            hs.append(None)

    r_idx = max(0, min(n - 1, int(ref_frame)))
    if y0s[r_idx] is None or hs[r_idx] is None or hs[r_idx] == 0:
        # Fall back to first non-empty frame if ref_frame is empty
        non_empty = [i for i, h in enumerate(hs) if h is not None and h > 0]
        if len(non_empty) < 2:
            return arr.copy(), [0] * n, [0] * n, None
        r_idx = non_empty[0]

    ref = frames[r_idx]
    y0_ref = y0s[r_idx]
    h_ref = hs[r_idx]
    assert y0_ref is not None and h_ref is not None

    # Step 1: Whole-body horizontal alignment with do-no-harm guard
    applied_dxs: list[int] = []
    aligned: list[np.ndarray] = []
    for i, fr in enumerate(frames):
        if i == r_idx or y0s[i] is None:
            applied_dxs.append(0)
            aligned.append(fr.copy())
            continue
        dx = find_core_dx(ref, fr, y0_ref, y0s[i], h_ref, max_shift=2)
        applied_dxs.append(dx)
        aligned.append(shift_frame(fr, dx, 0))

    # Step 2: Foot-Safe vertical handling (default symmetric_bob=False protects grounded feet!)
    bobs = [(y0s[i] - y0_ref) if y0s[i] is not None else 0 for i in range(n)]
    if symmetric_bob and n == 8 and all(v is not None for v in y0s):
        sym_bobs = bobs[:4] + bobs[:4]
        for i in range(4, 8):
            dy_adj = sym_bobs[i] - bobs[i]
            if dy_adj != 0:
                aligned[i] = shift_frame(aligned[i], 0, dy_adj)
                bobs[i] = sym_bobs[i]

    # Step 3: Optional Rigid Head+Hat Lock (P1-2 fixes: off-by-one, ref_frame!=0, top clamp!)
    neck_y: int | None = None
    if lock_head and h_ref > 0:
        adj_y0s = [(y0_ref + bobs[i]) if y0s[i] is not None else None for i in range(n)]
        neck_y = (
            int(neck_y_override)
            if neck_y_override is not None
            else auto_detect_neck_y(
                aligned, adj_y0s, h_ref, default_ratio=head_ratio, ref_frame=r_idx
            )
        )
        neck_y = max(0, min(cell - 1, neck_y))
        head_tmpl = np.zeros_like(ref)
        head_tmpl[: neck_y + 1, :] = aligned[r_idx][: neck_y + 1, :]

        for i in range(n):
            if i == r_idx or y0s[i] is None:
                continue
            # Clamp bob so head top NEVER clips above y = 0 and neck stays inside cell!
            bob = max(-y0_ref, min(cell - 1 - neck_y, bobs[i]))
            bobs[i] = bob
            cur = aligned[i].copy()
            # Off-by-one fixed: clear inclusive through neck_y + bob!
            clear_end = max(0, min(cell, neck_y + bob + 1))
            cur[:clear_end, :] = (0, 0, 0, 0)
            shifted_head = shift_frame(head_tmpl, 0, bob)
            hm = shifted_head[..., 3] > 0
            cur[hm] = shifted_head[hm]
            aligned[i] = cur

    return np.concatenate(aligned, axis=1), applied_dxs, bobs, neck_y


def stabilize_row_image(
    row_im: Image.Image,
    cell: int,
    *,
    lock_head: bool = False,
    head_ratio: float | None = None,
    neck_y_override: int | None = None,
    ref_frame: int = 0,
    return_shifts: bool = False,
) -> Image.Image | tuple[Image.Image, list[int]]:
    """Ground-safe stabilizer wrapper for a PIL row image (optionally returning per-frame `dx` shifts)."""
    arr = np.array(row_im.convert("RGBA"))
    out_arr, dxs, _, _ = stabilize_strip_array(
        arr,
        cell,
        lock_head=lock_head,
        neck_y_override=neck_y_override,
        head_ratio=head_ratio,
        ref_frame=ref_frame,
    )
    out_im = Image.fromarray(out_arr, "RGBA")
    if return_shifts:
        return out_im, dxs
    return out_im


def apply_dx_shifts_to_strip(row_im: Image.Image, cell: int, dxs: list[int]) -> Image.Image:
    """Applies exact integer per-frame `dx` shifts to a paired strip (e.g. `*_glow.png`)."""
    arr = np.array(row_im.convert("RGBA"))
    n = arr.shape[1] // cell
    shifted = []
    for i in range(n):
        fr = arr[:, i * cell : (i + 1) * cell]
        dx = dxs[i] if i < len(dxs) else 0
        shifted.append(shift_frame(fr, dx, 0) if dx != 0 else fr.copy())
    return Image.fromarray(np.concatenate(shifted, axis=1), "RGBA")


def stabilize_strip(
    in_path: str | Path,
    out_path: str | Path,
    *,
    lock_head: bool = False,
    neck_y_override: int | None = None,
    head_ratio: float | None = None,
    ref_frame: int = 0,
    symmetric_bob: bool = False,
    cycle: str = "walk",
) -> dict[str, Any]:
    """File-to-file strip stabilizer with honest pre/post QC report."""
    im = Image.open(in_path).convert("RGBA")
    arr = np.array(im)
    cell = im.height
    n = im.width // cell
    if n < 2:
        raise ValueError(f"Expected multi-frame horizontal strip, got {im.size}")
    if head_ratio is None:
        head_ratio = ARCH_HEAD_RATIO.get(cell, 0.38)

    before_qc = measure_strip_qc(arr, cell, neck_rel=head_ratio, cycle=cycle)
    out_arr, applied_dxs, bobs, neck_y = stabilize_strip_array(
        arr,
        cell,
        lock_head=lock_head,
        neck_y_override=neck_y_override,
        head_ratio=head_ratio,
        ref_frame=ref_frame,
        symmetric_bob=symmetric_bob,
    )

    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_arr, "RGBA").save(out_p)

    after_qc = measure_strip_qc(out_arr, cell, neck_rel=head_ratio, cycle=cycle)
    return {
        "input": str(in_path),
        "output": str(out_p),
        "cell": cell,
        "frames": n,
        "cycle": cycle,
        "lockHead": lock_head,
        "symmetricBob": symmetric_bob,
        "refFrame": ref_frame,
        "neckY": neck_y,
        "appliedDxPerFrame": applied_dxs,
        "bobYPerFrame": bobs,
        "beforeQC": before_qc,
        "afterQC": after_qc,
    }
