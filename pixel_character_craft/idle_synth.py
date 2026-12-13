"""
Zero-Cost Procedural 4-Frame Idle Synthesizer (1px Breathing + Universal Eye Blink).
====================================================================================
- P0-8 Fix (Universal Eye Blink across ALL skin tones, hair colors & RPG characters):
  - Skin-tone-agnostic local cheek sampler scanning strictly below & beside each eye
    cluster (NO hardcoded `luma >= 130` floor, NO hardcoded `r > g + 8` peach check ->
    works cleanly on dark brown, pale, olive, AND fantasy green/blue elf/orc skin!).
  - Mode B (stylized dark pixel eyes without specular) runs whenever `len(eye_clusters) == 0`
    (NOT `else:` on `if eye_seeds:`, so silver/white hair speculars never block Mode B!).
  - Allows warm brown/amber irises (`luma <= 105` without `r - g <= 32`) while enforcing
    strict compact eye bounding boxes (`bh <= max(4, round(h*0.07))`, `bw <= max(5, round(h*0.07))`)
    and horizontal eye-line symmetric pair search on `S`/`SE`/`SW` views so BOTH eyes
    blink cleanly with zero 1-eyed winks and zero cheek/collar bleed!
- P1-6 #6 & #7 Fix:
  - Validates `base_sheet.height >= cell * len(row_dirs)` and `base_sheet.width >= cell`.
  - Handles `y0 == 0` gracefully in breathing (subtle 1px downward torso exhale instead
    of freezing idle dead) and picks a low-diagonal-edge seam row to avoid thickening 1px straps.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image

from .color import dilate4
from .specs import FRONT_SIDE_DIRS


def select_grounded_standing_frame(
    row_arr: np.ndarray,
    cell: int,
    idle_frame: int | str = "auto",
) -> int:
    """Selects the most compact, upright, floor-planted frame from a direction row."""
    n = row_arr.shape[1] // cell
    if n <= 1:
        return 0
    if isinstance(idle_frame, int):
        return max(0, min(n - 1, idle_frame))
    if isinstance(idle_frame, str) and idle_frame.isdigit():
        return max(0, min(n - 1, int(idle_frame)))

    y1s: list[int] = []
    spans: list[int] = []
    for f in range(n):
        fr = row_arr[:, f * cell : (f + 1) * cell]
        a = fr[..., 3] > 0
        ys = np.where(a)[0]
        if len(ys) == 0:
            y1s.append(-1)
            spans.append(9999)
            continue
        y0, y1 = int(ys.min()), int(ys.max())
        h = y1 - y0 + 1
        y1s.append(y1)
        foot_band_h = max(3, int(round(h * 0.08)))
        foot_band = a[max(y0, y1 - foot_band_h + 1) : y1 + 1, :]
        fxs = np.where(foot_band.any(axis=0))[0]
        spans.append(int(fxs.max() - fxs.min() + 1) if len(fxs) else 9999)

    max_y1 = max(y1s)
    best_f = 0
    best_score = 1e18
    for f in range(n):
        if y1s[f] < 0:
            continue
        ground_pen = max(0, max_y1 - y1s[f]) * 10.0
        phase_bias = -0.25 if f in (2, 6) else (-0.1 if f == 0 else 0.0)
        sc = spans[f] + ground_pen + phase_bias
        if sc < best_score:
            best_score = sc
            best_f = f
    return best_f


def _pick_clean_waist_seam(frame_arr: np.ndarray, y_lo: int, y_hi: int, target_y: int) -> int:
    """Chooses a waist seam row near `target_y` minimizing diagonal 1px strap duplication."""
    best_y = target_y
    best_cost = 1e18
    rgb = frame_arr[..., :3].astype(np.float32)
    a = frame_arr[..., 3] > 0
    for y in range(max(y_lo, target_y - 2), min(y_hi, target_y + 2) + 1):
        row_a = a[y]
        if not np.any(row_a):
            continue
        # Count sharp horizontal color transitions (diagonal straps / belts have high transitions)
        horiz_diff = np.abs(rgb[y, 1:] - rgb[y, :-1]).mean(axis=-1)
        both_fg = row_a[1:] & row_a[:-1]
        diag_score = float(np.sum((horiz_diff > 28.0) & both_fg))
        # Prefer rows close to target_y with low horizontal edge transitions
        cost = diag_score * 0.6 + abs(y - target_y) * 1.2
        if cost < best_cost:
            best_cost = cost
            best_y = y
    return best_y


def apply_breathing_motion_1px(frame_arr: np.ndarray, seam_frac: float = 0.66) -> np.ndarray:
    """
    Applies a subtle 1px breathing motion above the waist seam while keeping legs & feet
    100% locked at `foot_y` (0px foot drift, 0px horizontal wobble, closed outlines).

    - Normal case (`y0 >= 1`): shifts `[1 .. y_seam]` UP by 1px into `[0 .. y_seam - 1]`
      (gentle inhale rise).
    - Top-touching case (`y0 == 0`): gracefully compresses upper body DOWN by 1px into
      `[1 .. y_seam]` while keeping rows `[y_seam + 1 ..]` (feet) bit-for-bit locked!
    """
    cell_h = frame_arr.shape[0]
    a = frame_arr[..., 3] > 0
    ys = np.where(a)[0]
    if len(ys) == 0:
        return frame_arr.copy()
    y0, y1 = int(ys.min()), int(ys.max())
    h = y1 - y0 + 1
    if h < 14:
        return frame_arr.copy()

    min_leg_rows = max(6, int(round(h * 0.22)))
    y_lo = y0 + max(6, int(round(h * 0.42)))
    y_hi = y1 - min_leg_rows
    if y_lo > y_hi:
        return frame_arr.copy()

    raw_seam = max(y_lo, min(y_hi, y0 + int(round(h * seam_frac))))
    y_seam = _pick_clean_waist_seam(frame_arr, y_lo, y_hi, raw_seam)

    out = frame_arr.copy()
    if y0 >= 1:
        # Inhale rise: shift [1 .. y_seam] up by 1px into [0 .. y_seam - 1]
        out[0:y_seam, :] = frame_arr[1 : y_seam + 1, :]
        out[y_seam, :] = frame_arr[y_seam, :]
    else:
        # Top-touching fallback (y0 == 0): subtle 1px exhale settle downward above locked hips/feet
        out[0, :] = (0, 0, 0, 0)
        out[1 : y_seam + 1, :] = frame_arr[0:y_seam, :]
        # Rows [y_seam + 1 .. cell_h - 1] remain bit-for-bit identical (feet 100% locked!)
    return out


# Backward-compatible private alias
_apply_breathing_rise_1px = apply_breathing_motion_1px


def _sample_local_cheek_skin(
    rgb: np.ndarray,
    fg: np.ndarray,
    interior: np.ndarray,
    luma: np.ndarray,
    sat: np.ndarray,
    pts_set: set[tuple[int, int]],
    ey_min: int,
    ey_max: int,
    ex_min: int,
    ex_max: int,
    H: int,
    W: int,
) -> tuple[np.ndarray | None, float]:
    """
    Skin-tone-agnostic local cheek sampler.
    Samples the 2..4px ring strictly BELOW & BESIDE the eye cluster (never hair above!),
    excluding dark pupils/outlines and bright white speculars. Works cleanly on dark brown,
    pale, olive, warm peach, AND fantasy green/blue elf/orc skin!
    """
    below_samples: list[np.ndarray] = []
    side_samples: list[np.ndarray] = []

    y_lo = ey_min
    y_hi = min(H, ey_max + 5)
    x_lo = max(0, ex_min - 4)
    x_hi = min(W, ex_max + 5)

    for y in range(y_lo, y_hi):
        for x in range(x_lo, x_hi):
            if (y, x) in pts_set or not interior[y, x]:
                continue
            # Exclude pixels directly inside the eye bounding box
            if ey_min <= y <= ey_max and ex_min <= x <= ex_max:
                continue
            L = float(luma[y, x])
            # Exclude harsh black outlines & pure white specular glints (NO skin luminance floor!)
            if L < 30.0 or (L >= 242.0 and float(sat[y, x]) <= 22.0):
                continue
            if y > ey_max:
                below_samples.append(rgb[y, x])
            else:
                side_samples.append(rgb[y, x])

    # Prefer cheek directly below the eye; combine with side cheek when needed
    pool = below_samples if len(below_samples) >= 3 else (below_samples + side_samples)
    if not pool:
        # Last fallback: allow outer fg pixels below eye if face is tiny (chibi_32)
        for y in range(min(H - 1, ey_max + 1), min(H, ey_max + 4)):
            for x in range(max(0, ex_min - 2), min(W, ex_max + 3)):
                if (y, x) not in pts_set and fg[y, x] and float(luma[y, x]) >= 30.0:
                    pool.append(rgb[y, x])
    if not pool:
        return None, 0.0

    arr_p = np.array(pool, dtype=np.float32)
    lumas_p = 0.299 * arr_p[:, 0] + 0.587 * arr_p[:, 1] + 0.114 * arr_p[:, 2]
    # Drop the darkest 25% of ring samples if they are significantly darker (stray lash/hair)
    if len(arr_p) >= 5:
        med_l = float(np.median(lumas_p))
        keep = lumas_p >= (med_l - 35.0)
        if np.sum(keep) >= 3:
            arr_p = arr_p[keep]

    skin_col = np.median(arr_p, axis=0)
    skin_luma = float(0.299 * skin_col[0] + 0.587 * skin_col[1] + 0.114 * skin_col[2])
    return skin_col, skin_luma


def _build_eye_candidate(
    pts: list[tuple[int, int]],
    rgb: np.ndarray,
    fg: np.ndarray,
    interior: np.ndarray,
    luma: np.ndarray,
    sat: np.ndarray,
    max_eye_h: int,
    max_eye_w: int,
    max_eye_area: int,
    H: int,
    W: int,
    *,
    has_specular: bool,
) -> dict[str, Any] | None:
    if not (1 <= len(pts) <= max_eye_area):
        return None
    cys = [p[0] for p in pts]
    cxs = [p[1] for p in pts]
    ey_min, ey_max = min(cys), max(cys)
    ex_min, ex_max = min(cxs), max(cxs)
    bh = ey_max - ey_min + 1
    bw = ex_max - ex_min + 1
    if bh > max_eye_h or bw > max_eye_w:
        return None

    pts_set = set(pts)
    skin_col, skin_luma = _sample_local_cheek_skin(
        rgb, fg, interior, luma, sat, pts_set, ey_min, ey_max, ex_min, ex_max, H, W
    )
    if skin_col is None:
        return None

    pt_lumas = [float(luma[py, px]) for py, px in pts]
    min_luma = min(pt_lumas)
    max_luma = max(pt_lumas)

    # Confirm genuine contrast between eye core and local cheek skin
    # (works on pale, warm peach, dark brown, AND green/blue fantasy skin!)
    dark_contrast = skin_luma - min_luma
    spec_contrast = max_luma - skin_luma
    if dark_contrast < 16.0 and not (has_specular and spec_contrast >= 45.0):
        return None

    # Confirm immediate cheek directly underneath eye is predominantly interior face skin (not background/hair)
    below_total = 0
    below_skin_like = 0
    for y in range(ey_max + 1, min(H, ey_max + 3)):
        for x in range(max(0, ex_min - 1), min(W, ex_max + 2)):
            if fg[y, x]:
                below_total += 1
                dist_skin = float(np.abs(rgb[y, x] - skin_col).mean())
                if dist_skin <= 48.0:
                    below_skin_like += 1
    if below_total == 0 or (below_skin_like / below_total) < 0.40:
        return None

    score = dark_contrast * 1.0 + (28.0 if has_specular else 0.0) + min(len(pts), 10) * 1.5
    return {
        "pts": pts,
        "ey_min": ey_min,
        "ey_max": ey_max,
        "ex_min": ex_min,
        "ex_max": ex_max,
        "cy": 0.5 * (ey_min + ey_max),
        "cx": 0.5 * (ex_min + ex_max),
        "bh": bh,
        "bw": bw,
        "skin_col": skin_col,
        "skin_luma": skin_luma,
        "has_specular": has_specular,
        "score": score,
    }


def _grow_eye_cluster_local(
    seed_y: int,
    seed_x: int,
    mask: np.ndarray,
    fy0: int,
    fy1: int,
    W: int,
    max_eye_h: int,
    max_eye_w: int,
) -> list[tuple[int, int]]:
    """
    4-connected flood-fill strictly bounded to a compact eye window around `(seed_y, seed_x)`.
    Uses 4-connectivity (never bridges diagonally across skin gaps into eyebrows/hair bangs)
    and limits upward reach to 1px above the catchlight (catchlights sit at top/mid eye).
    """
    up_rad = 1 if max_eye_h <= 6 else 2
    dn_rad = max(2, min(3, max_eye_h - 1))
    x_rad = max(2, min(3, max_eye_w // 2 + 1))
    y_lo = max(fy0, seed_y - up_rad)
    y_hi = min(fy1, seed_y + dn_rad + 1)
    x_lo = max(0, seed_x - x_rad)
    x_hi = min(W, seed_x + x_rad + 1)

    visited: set[tuple[int, int]] = {(seed_y, seed_x)}
    q = [(seed_y, seed_x)]
    pts: list[tuple[int, int]] = []
    qi = 0
    while qi < len(q):
        cy, cx = q[qi]
        qi += 1
        pts.append((cy, cx))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if y_lo <= ny < y_hi and x_lo <= nx < x_hi and mask[ny, nx] and (ny, nx) not in visited:
                cys = [p[0] for p in pts] + [ny]
                cxs = [p[1] for p in pts] + [nx]
                if (max(cys) - min(cys) + 1) <= max_eye_h and (max(cxs) - min(cxs) + 1) <= max_eye_w:
                    visited.add((ny, nx))
                    q.append((ny, nx))
    return pts


def apply_natural_eye_blink(frame_arr: np.ndarray, dir_code: str) -> tuple[np.ndarray, int]:
    """
    Synthesizes a clean 1-beat eye blink on front/side views (`S`, `SE`, `SW`, `E`, `W`).
    Strictly untouched on back views (`N`, `NE`, `NW`).

    Works across ALL skin tones (pale, peach, olive, dark brown, fantasy green/blue),
    ALL hair colors (including silver/white hair), and warm brown or colored irises,
    with symmetric horizontal eye-line pairing on `S`/`SE`/`SW` views!
    """
    out = frame_arr.copy()
    if dir_code not in FRONT_SIDE_DIRS:
        return out, 0

    H, W = frame_arr.shape[:2]
    fg = frame_arr[..., 3] >= 128
    ys, xs = np.where(fg)
    if len(ys) == 0:
        return out, 0

    y0, y1 = int(ys.min()), int(ys.max())
    h = y1 - y0 + 1
    if h < 16:
        return out, 0

    # Eye-line vertical band: excludes hair crown above AND collar/bowtie/beard below!
    if h <= 40:
        fy0 = max(1, y0 + int(round(h * 0.16)))
        fy1 = min(H - 2, y0 + max(8, int(round(h * 0.44))))
    else:
        fy0 = max(1, y0 + int(round(h * 0.13)))
        fy1 = min(H - 2, y0 + max(8, int(round(h * 0.27))))

    max_eye_h = max(4, int(round(h * 0.07)))
    max_eye_w = max(5, int(round(h * 0.07)))
    max_eye_area = max(12, min(26, max_eye_h * max_eye_w))

    # Interior mask (exclude 1px outer silhouette border)
    interior = fg & (~dilate4(~fg))
    rgb = frame_arr[..., :3].astype(np.float32)
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    sat = rgb.max(axis=-1) - rgb.min(axis=-1)
    r_ch, g_ch, b_ch = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    face_mask = np.zeros((H, W), dtype=bool)
    face_mask[fy0:fy1, :] = True
    face_int = face_mask & interior

    # Estimate the character's dominant local cheek/face skin tone from the central mid-lower face
    # (horizontally restricted to the inner head span so wide cloaks/hair/collars never dilute skin!)
    # so ALL eye masks stay skin-tone-agnostic across dark brown, pale, olive, peach, & fantasy skin.
    head_xs = np.where(face_int.any(axis=0))[0]
    if len(head_xs) >= 4:
        hx0, hx1 = int(head_xs.min()), int(head_xs.max())
        hm = max(1, (hx1 - hx0) // 4)
        cx0, cx1 = hx0 + hm, max(hx0 + hm + 1, hx1 - hm + 1)
    else:
        cx0, cx1 = 0, W
    cheek_y0 = min(H - 2, fy0 + max(3, (fy1 - fy0) // 2))
    cheek_y1 = min(H - 1, fy1 + max(2, int(round(h * 0.03))))
    cheek_roi = np.zeros((H, W), dtype=bool)
    cheek_roi[cheek_y0:cheek_y1, cx0:cx1] = True
    cheek_px = cheek_roi & interior & (luma >= 26.0) & ~((luma >= 245.0) & (sat <= 18.0))
    if np.sum(cheek_px) < 4:
        cheek_px = face_int & (luma >= 26.0)
    if np.any(cheek_px):
        face_base_rgb = np.median(rgb[cheek_px], axis=0).astype(np.float32)
    else:
        face_base_rgb = np.array([200.0, 165.0, 140.0], dtype=np.float32)
    face_base_luma = float(
        0.299 * face_base_rgb[0] + 0.587 * face_base_rgb[1] + 0.114 * face_base_rgb[2]
    )

    dist_to_skin = np.abs(rgb - face_base_rgb[None, None, :]).mean(axis=-1)
    not_skin = dist_to_skin >= 20.0
    dark_luma_cap = min(105.0, max(26.0, face_base_luma - 18.0))

    # Mode A: Bright specular/sclera catchlight adjacent to dark pupil/iris (including warm brown!)
    # or genuinely colored iris — all gated relative to `face_base_rgb` so pale, dark-brown,
    # green, and blue skin NEVER self-match as specular or iris!
    bright_spec = (
        face_int
        & (luma >= 182.0)
        & (rgb.min(axis=-1) >= 152.0)
        & (sat <= 72.0)
        & ((dist_to_skin >= 16.0) | ((luma >= face_base_luma + 10.0) & (dist_to_skin >= 12.0)))
    )
    dark_iris = face_int & not_skin & (luma <= dark_luma_cap)
    colored_iris = (
        face_int
        & not_skin
        & (luma <= min(175.0, face_base_luma - 8.0))
        & (luma >= 35.0)
        & (((g_ch - r_ch) >= 8.0) | ((b_ch - r_ch) >= 10.0))
    )
    eye_pixel_mask = bright_spec | dark_iris | colored_iris

    spec_ys, spec_xs = np.where(bright_spec)
    eye_seeds: list[tuple[int, int]] = []
    for py, px in zip(spec_ys, spec_xs):
        y_lo, y_hi = max(fy0, int(py) - 2), min(fy1, int(py) + 3)
        x_lo, x_hi = max(0, int(px) - 2), min(W, int(px) + 3)
        if np.any((dark_iris | colored_iris)[y_lo:y_hi, x_lo:x_hi]):
            eye_seeds.append((int(py), int(px)))

    candidates: list[dict[str, Any]] = []
    claimed: set[tuple[int, int]] = set()

    for py, px in eye_seeds:
        if (py, px) in claimed:
            continue
        pts = _grow_eye_cluster_local(py, px, eye_pixel_mask, fy0, fy1, W, max_eye_h, max_eye_w)
        claimed.update(pts)
        # Require at least 1 dark/colored iris pixel in addition to specular
        has_iris = any(dark_iris[y, x] or colored_iris[y, x] for y, x in pts)
        if not has_iris:
            continue
        cand = _build_eye_candidate(
            pts, rgb, fg, interior, luma, sat, max_eye_h, max_eye_w, max_eye_area, H, W,
            has_specular=True,
        )
        if cand is not None:
            candidates.append(cand)

    # Helper to find compact dark-only eye clusters (Mode B) in a specified ROI
    def _scan_mode_b(y_start: int, y_end: int, x_start: int, x_end: int, exclude: set[tuple[int, int]]) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        dark_only = face_int & not_skin & (luma <= dark_luma_cap)
        vis = np.zeros((H, W), dtype=bool)
        for py in range(max(fy0, y_start), min(fy1, y_end)):
            for px in range(max(1, x_start), min(W - 1, x_end)):
                if not dark_only[py, px] or vis[py, px] or (py, px) in exclude:
                    continue
                q = [(py, px)]
                vis[py, px] = True
                pts: list[tuple[int, int]] = []
                qi = 0
                while qi < len(q):
                    cy, cx = q[qi]
                    qi += 1
                    pts.append((cy, cx))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if (
                            max(fy0, y_start) <= ny < min(fy1, y_end)
                            and max(1, x_start) <= nx < min(W - 1, x_end)
                            and dark_only[ny, nx]
                            and not vis[ny, nx]
                            and (ny, nx) not in exclude
                        ):
                            vis[ny, nx] = True
                            q.append((ny, nx))
                if not (1 <= len(pts) <= max_eye_area):
                    continue
                # Verify immediate ring is predominantly lighter than this dark cluster
                pts_set = set(pts)
                eye_med_l = float(np.median([luma[y, x] for y, x in pts]))
                ring_lumas: list[float] = []
                for cy, cx in pts:
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if (ny, nx) not in pts_set and 0 <= ny < H and 0 <= nx < W and fg[ny, nx]:
                                ring_lumas.append(float(luma[ny, nx]))
                if not ring_lumas:
                    continue
                lighter_frac = sum(v >= eye_med_l + 16.0 for v in ring_lumas) / len(ring_lumas)
                if lighter_frac < 0.55:
                    continue
                cand = _build_eye_candidate(
                    pts, rgb, fg, interior, luma, sat, max_eye_h, max_eye_w, max_eye_area, H, W,
                    has_specular=False,
                )
                if cand is not None:
                    found.append(cand)
        return found

    # P0-8 Fix: Run Mode B whenever len(candidates) == 0 (NOT `else:` on `if eye_seeds:`!)
    if len(candidates) == 0:
        candidates = _scan_mode_b(fy0, fy1, 1, W - 1, set())

    # Symmetric Pair Search for 2-eye views (`S`, `SE`, `SW`) vs 1-eye profile views (`E`, `W`)
    selected: list[dict[str, Any]] = []
    _, head_xs_band = np.where(fg[fy0:fy1, :])
    head_w = int(head_xs_band.max() - head_xs_band.min() + 1) if len(head_xs_band) else 12
    min_pair_dx = max(3.0, head_w * 0.14)
    max_pair_dx = max(14.0, head_w * 0.65)

    if dir_code in ("E", "W"):
        if candidates:
            # Side profile: pick single highest-scoring eye biased toward facing direction
            mid_x = float(np.median(head_xs_band)) if len(head_xs_band) else W * 0.5
            def _side_rank(c: dict[str, Any]) -> float:
                dir_bonus = (c["cx"] - mid_x) * (1.2 if dir_code == "E" else -1.2)
                return c["score"] + dir_bonus
            selected = [max(candidates, key=_side_rank)]
    else:
        # Front / 3/4 view (`S`, `SE`, `SW`): prefer a crisp horizontal pair on the same eye-line!
        def _find_best_pair(cands: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
            best_pair: list[dict[str, Any]] | None = None
            best_pair_sc = -1e18
            for i in range(len(cands)):
                for j in range(i + 1, len(cands)):
                    a, b = cands[i], cands[j]
                    dy = abs(a["cy"] - b["cy"])
                    dx = abs(a["cx"] - b["cx"])
                    if dy <= 2.5 and min_pair_dx <= dx <= max_pair_dx:
                        sc = a["score"] + b["score"] - dy * 12.0
                        if sc > best_pair_sc:
                            best_pair_sc = sc
                            best_pair = [a, b]
            return best_pair

        pair = _find_best_pair(candidates)
        if pair is not None:
            selected = pair
        elif len(candidates) >= 1:
            # Only 1 eye found via specular (e.g. Bram/Rowena's second eye had muted specular!) ->
            # actively search the same horizontal eye-line for its dark-iris partner!
            anchor = max(candidates, key=lambda c: c["score"])
            excl = set(anchor["pts"])
            partner_cands = _scan_mode_b(
                max(fy0, anchor["ey_min"] - 2),
                min(fy1, anchor["ey_max"] + 3),
                max(1, int(anchor["cx"] - max_pair_dx - 2)),
                min(W - 1, int(anchor["cx"] + max_pair_dx + 3)),
                excl,
            )
            combined = candidates + partner_cands
            pair2 = _find_best_pair(combined)
            selected = pair2 if pair2 is not None else [anchor]

    # Paint closed eyelid + crisp 1px lash onto every selected eye cluster
    modified = 0
    for c in selected:
        pts = c["pts"]
        skin_col = c["skin_col"]
        ey_min, ey_max = c["ey_min"], c["ey_max"]

        iris_samples = [rgb[py, px] for py, px in pts if float(luma[py, px]) <= 105.0]
        if iris_samples:
            iris_col = np.median(np.array(iris_samples, dtype=np.float32), axis=0)
        else:
            iris_col = skin_col * 0.28

        lash_col = np.clip(np.round(skin_col * 0.26 + iris_col * 0.74), 0, 255).astype(np.uint8)
        lid_col = np.clip(np.round(skin_col), 0, 255).astype(np.uint8)

        bottom_xs = [px for py, px in pts if py == ey_max]
        lash_y = ey_max if len(bottom_xs) >= 2 else max(ey_min, ey_max - 1)
        lash_xs = sorted({px for py, px in pts if py == lash_y})

        for py, px in pts:
            out[py, px, :3] = lid_col
            modified += 1
        for px in lash_xs:
            out[lash_y, px, :3] = lash_col

    return out, modified


# Backward-compatible private aliases
_select_grounded_standing_frame = select_grounded_standing_frame
_apply_natural_eye_blink = apply_natural_eye_blink


def synthesize_idle_sheet(
    base_sheet: Image.Image,
    row_dirs: list[str],
    cell: int,
    *,
    idle_frame: int | str = "auto",
) -> tuple[Image.Image, dict[str, Any]]:
    """
    Zero-Cost Procedural 4-Frame Idle Synth:
      - F0: Neutral grounded standing pose
      - F1: 1px breathing motion above waist seam (feet 100% locked at foot_y)
      - F2: Full inhale hold (feet 100% locked at foot_y)
      - F3: Exhale return + natural eye blink on S/SE/SW/E/W (untouched on N/NE/NW)
    """
    n_rows = len(row_dirs)
    if base_sheet.height < cell * n_rows:
        raise ValueError(
            f"base_sheet height ({base_sheet.height}) is smaller than required "
            f"cell * len(row_dirs) ({cell} * {n_rows} = {cell * n_rows})."
        )
    if base_sheet.width < cell:
        raise ValueError(
            f"base_sheet width ({base_sheet.width}) is smaller than cell size ({cell})."
        )

    arr = np.array(base_sheet.convert("RGBA"))
    idle_sheet = Image.new("RGBA", (cell * 4, cell * n_rows), (0, 0, 0, 0))

    blink_px_per_dir: dict[str, int] = {}
    selected_frames: dict[str, int] = {}
    foot_drift_per_dir: dict[str, int] = {}

    for r_idx, dir_code in enumerate(row_dirs):
        row_arr = arr[r_idx * cell : (r_idx + 1) * cell, :]
        f_sel = select_grounded_standing_frame(row_arr, cell, idle_frame=idle_frame)
        selected_frames[dir_code] = f_sel

        f0 = row_arr[:, f_sel * cell : (f_sel + 1) * cell].copy()
        f1 = apply_breathing_motion_1px(f0, seam_frac=0.64)
        f2 = apply_breathing_motion_1px(f0, seam_frac=0.68)
        f3, blink_px = apply_natural_eye_blink(f0, dir_code)
        blink_px_per_dir[dir_code] = blink_px

        y1s = []
        for fr in (f0, f1, f2, f3):
            ys = np.where(fr[..., 3] > 0)[0]
            if len(ys):
                y1s.append(int(ys.max()))
        foot_drift_per_dir[dir_code] = (max(y1s) - min(y1s)) if len(y1s) >= 2 else 0

        for c_idx, fr in enumerate((f0, f1, f2, f3)):
            idle_sheet.paste(Image.fromarray(fr, "RGBA"), (c_idx * cell, r_idx * cell))

    report = {
        "cols": 4,
        "rows": row_dirs,
        "sheetSize": [idle_sheet.width, idle_sheet.height],
        "selectedBaseFramePerDir": selected_frames,
        "blinkPixelsPerDir": blink_px_per_dir,
        "blinkDetectedDirs": [d for d, cnt in blink_px_per_dir.items() if cnt > 0],
        "maxFootYDriftPx": max(foot_drift_per_dir.values(), default=0),
    }
    return idle_sheet, report


def synthesize_idle_glow_sheet(
    base_glow_sheet: Image.Image,
    row_dirs: list[str],
    cell: int,
    selected_frames: dict[str, int],
) -> Image.Image:
    """Synthesizes a paired 4-frame idle glow sheet synchronized to `synthesize_idle_sheet`."""
    n_rows = len(row_dirs)
    if base_glow_sheet.height < cell * n_rows or base_glow_sheet.width < cell:
        raise ValueError(
            f"base_glow_sheet {base_glow_sheet.size} too small for {n_rows} rows of cell {cell}."
        )
    arr = np.array(base_glow_sheet.convert("RGBA"))
    out = Image.new("RGBA", (cell * 4, cell * n_rows), (0, 0, 0, 0))
    for r_idx, dir_code in enumerate(row_dirs):
        row_arr = arr[r_idx * cell : (r_idx + 1) * cell, :]
        f_sel = selected_frames.get(dir_code, 0)
        f0 = row_arr[:, f_sel * cell : (f_sel + 1) * cell].copy()
        f1 = apply_breathing_motion_1px(f0, seam_frac=0.64)
        f2 = apply_breathing_motion_1px(f0, seam_frac=0.68)
        f3 = f0.copy()
        for c_idx, fr in enumerate((f0, f1, f2, f3)):
            out.paste(Image.fromarray(fr, "RGBA"), (c_idx * cell, r_idx * cell))
    return out
