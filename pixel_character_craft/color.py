"""
Color Processing: Adaptive #FF00FF Chroma-Key, Despill, OKLab Palette Lock & Emissive Glow.
===========================================================================================
- P0-4 Fix: Tightened magenta chroma-key & despill preserves ALL Oakhaven violets
  ((144,102,160), (182,142,194)), pink blossoms ((220,120,175)), berry ribbons
  ((196,68,160)), crimson capes, warm rosy blush, and dark purple outlines ((80,35,85)),
  while cleanly keying #FF00FF backgrounds + JPEG magenta ringing/halos!
- P1-5 #2 Fix: `apply_gentle_palette_lock` protects outer contour pixels via
  `protect_outer_contour: bool = True` regardless of outline luminance.
- P0-7 Fix: `extract_emissive_glow` uses strict high-luminance high-chroma OKLab + RGB
  gating with minimum connected core area (`>= 3px`) so non-glowing warm peach skin,
  blonde/ochre hair, wood, and brass trim produce ZERO false-positive glow pixels while
  true flames, lanterns, and arcane cyan/emerald runes extract cleanly with 1px halo.
- Zero `np.roll` wraparound anywhere (all morphological ops use zero-padded `dilate4`).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

# Curated 64-color warm storybook medieval Oakhaven palette (anchored on #3B2D36 contour)
OAKHAVEN_PALETTE_64 = np.array(
    [
        # Warm plum-charcoal outlines & deep shadows
        (59, 45, 54), (44, 34, 44), (78, 59, 68), (104, 83, 92),
        # Warm stone & slate neutrals
        (134, 122, 124), (166, 156, 154), (198, 190, 184), (228, 222, 212), (247, 243, 232),
        # Oak & walnut timber / leather browns
        (82, 52, 38), (112, 72, 48), (146, 98, 64), (178, 128, 86), (208, 162, 116), (232, 196, 152),
        # Warm skin & rosy blush ramps
        (140, 88, 68), (182, 124, 96), (216, 158, 126), (240, 192, 160), (252, 220, 196),
        (228, 146, 138), (206, 116, 110),
        # Ranger / meadow / pine greens
        (42, 74, 52), (60, 102, 66), (86, 136, 82), (124, 168, 102), (168, 200, 126), (204, 224, 160),
        # Crimson / burgundy / terracotta cloak reds
        (114, 34, 44), (154, 48, 54), (190, 68, 66), (220, 102, 88), (238, 142, 118),
        # Sunlit ochre / gold / amber lantern tones
        (158, 106, 36), (198, 142, 46), (230, 178, 66), (250, 212, 104), (255, 238, 162),
        # Steel / iron / cobalt / river blues
        (54, 68, 92), (76, 98, 130), (104, 132, 166), (140, 168, 198), (182, 206, 228), (214, 230, 244),
        # Royal plum / berry / mage violets
        (78, 52, 92), (108, 72, 126), (144, 102, 160), (182, 142, 194),
        # Teal / alchemy emerald accents
        (42, 96, 100), (62, 134, 134), (96, 174, 168), (146, 214, 204),
        # Hair browns, auburn, blonde, silver-ash
        (68, 46, 40), (102, 66, 46), (148, 86, 52), (188, 116, 62),
        (218, 168, 86), (242, 206, 128), (112, 108, 116), (176, 172, 180),
        # Pure highlights & deep accent inks
        (255, 252, 244), (36, 30, 38), (255, 192, 72), (120, 232, 220),
    ],
    dtype=np.uint8,
)


def dilate4(mask: np.ndarray) -> np.ndarray:
    """4-connected boolean dilation strictly without wraparound artifacts."""
    h, w = mask.shape
    out = mask.copy()
    if h > 1:
        out[1:, :] |= mask[:-1, :]
        out[:-1, :] |= mask[1:, :]
    if w > 1:
        out[:, 1:] |= mask[:, :-1]
        out[:, :-1] |= mask[:, 1:]
    return out


# Backward-compatible private alias
_dilate4 = dilate4


def srgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    """Convert uint8/float RGB (..., 3) in 0..255 to OKLab float32 (..., 3)."""
    c = np.clip(np.asarray(rgb, dtype=np.float32) / 255.0, 0.0, 1.0)
    c = np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))
    l = 0.4122214708 * c[..., 0] + 0.5363325363 * c[..., 1] + 0.0514459929 * c[..., 2]
    m = 0.2119034982 * c[..., 0] + 0.6806995451 * c[..., 1] + 0.1073969566 * c[..., 2]
    s = 0.0883024619 * c[..., 0] + 0.2817188376 * c[..., 1] + 0.6299787005 * c[..., 2]
    l_c, m_c, s_c = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack(
        [
            0.2104542553 * l_c + 0.7936177850 * m_c - 0.0040720468 * s_c,
            1.9779984951 * l_c - 2.4285922050 * m_c + 0.4505937099 * s_c,
            0.0259040371 * l_c + 0.7827717662 * m_c - 0.8086757660 * s_c,
        ],
        axis=-1,
    ).astype(np.float32)


def parse_hex_rgb(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Expected 6-digit hex color (e.g. 3B2D36), got {hex_str!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _estimate_border_magenta(grid_rgb: np.ndarray) -> np.ndarray | None:
    border = np.concatenate(
        [grid_rgb[0], grid_rgb[-1], grid_rgb[:, 0], grid_rgb[:, -1]],
        axis=0,
    )
    r = border[:, 0].astype(np.int16)
    g = border[:, 1].astype(np.int16)
    b = border[:, 2].astype(np.int16)
    m_excess = np.minimum(r, b) - g
    mag = (r >= 185) & (b >= 180) & (g <= 72) & (m_excess >= 120) & (np.abs(r - b) <= 45)
    if np.sum(mag) < max(4, len(border) // 10):
        return None
    return np.median(border[mag], axis=0).astype(np.int16)


def is_magenta_bg(
    rgb: np.ndarray,
    bg_ref: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Adaptive #FF00FF chroma-key background & soft magenta-halo mask.

    Strictly preserves artistic violets ((144,102,160), (182,142,194)), pink blossoms
    ((220,120,175)), berry ribbons ((196,68,160)), crimson capes, warm rosy blush,
    and dark purple outlines ((80,35,85)), while keying true #FF00FF and JPEG ringing.
    """
    r = rgb[..., 0].astype(np.int16)
    g = rgb[..., 1].astype(np.int16)
    b = rgb[..., 2].astype(np.int16)
    m_excess = np.minimum(r, b) - g
    rb_diff = np.abs(r - b)

    # Strong neon magenta (pure #FF00FF + JPEG-compressed background / enclosed gaps)
    strong = (
        (r >= 190)
        & (b >= 185)
        & (g <= 68)
        & (m_excess >= 125)
        & (rb_diff <= 50)
    )
    if bg_ref is not None:
        dist_ref = (
            np.abs(r - int(bg_ref[0]))
            + np.abs(g - int(bg_ref[1]))
            + np.abs(b - int(bg_ref[2]))
        )
        strong |= (dist_ref < 55) & (m_excess >= 115) & (rb_diff <= 48)

    # Soft magenta halo (border flood-fill only): requires high magenta purity (>= 100)
    # and tight R-B symmetry (<= 35), completely sparing violets, pinks, berries & dark purple!
    soft = (
        (r >= 150)
        & (b >= 145)
        & (m_excess >= 100)
        & (rb_diff <= 35)
    )
    return strong, soft


def remove_magenta_and_despill(grid_rgb: np.ndarray) -> tuple[np.ndarray, int]:
    """
    Adaptive border flood-fill magenta removal + interior strong-magenta gap removal +
    1px silhouette neon-magenta halo strip + RGB spill despill.

    Preserves Oakhaven violets, pink blossoms, berry ribbons, crimson capes, warm blush,
    and dark purple outlines with zero holes and zero outline greying.
    """
    gh, gw = grid_rgb.shape[:2]
    bg_ref = _estimate_border_magenta(grid_rgb)
    strong, soft = is_magenta_bg(grid_rgb, bg_ref=bg_ref)

    # 1) 4-connected border flood-fill through strong | soft magenta
    bg = np.zeros((gh, gw), dtype=bool)
    queue: list[tuple[int, int]] = []
    for x in range(gw):
        for y in (0, gh - 1):
            if strong[y, x] or soft[y, x]:
                bg[y, x] = True
                queue.append((y, x))
    for y in range(gh):
        for x in (0, gw - 1):
            if not bg[y, x] and (strong[y, x] or soft[y, x]):
                bg[y, x] = True
                queue.append((y, x))

    head = 0
    while head < len(queue):
        cy, cx = queue[head]
        head += 1
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < gh and 0 <= nx < gw and not bg[ny, nx]:
                if strong[ny, nx] or soft[ny, nx]:
                    bg[ny, nx] = True
                    queue.append((ny, nx))

    # 2) Remove enclosed interior strong-magenta gaps (between legs / arm-torso gaps)
    bg |= strong

    # 3) Strip bright translucent neon-magenta 1px halo pixels touching bg (never touches
    #    muted violets, pink blossoms, berry ribbons, crimson capes, or dark purple outlines)
    out_rgb = grid_rgb.copy()
    for _ in range(2):
        edge = (~bg) & dilate4(bg)
        r = out_rgb[..., 0].astype(np.int16)
        g = out_rgb[..., 1].astype(np.int16)
        b = out_rgb[..., 2].astype(np.int16)
        m_excess = np.minimum(r, b) - g
        fringe = (
            edge
            & (r >= 165)
            & (b >= 160)
            & (m_excess >= 105)
            & (np.abs(r - b) <= 32)
        )
        if not np.any(fringe):
            break
        bg |= fringe

    # 4) RGB Spill Despill on remaining 1px outer silhouette edges:
    #    Neutralizes genuine near-symmetric #FF00FF spill (e.g. (112, 46, 110)) without
    #    eroding the closed outline and without touching muted violets, pink blossoms,
    #    berry ribbons, crimson capes, rosy blush, or dark purple outlines ((80, 35, 85)).
    fg = ~bg
    edge_fg = fg & dilate4(bg)
    r = out_rgb[..., 0].astype(np.int16)
    g = out_rgb[..., 1].astype(np.int16)
    b = out_rgb[..., 2].astype(np.int16)
    m_excess = np.minimum(r, b) - g
    rb_max = np.maximum(r, b).astype(np.float32)
    spill_mask = (
        edge_fg
        & (r >= 98)
        & (b >= 95)
        & (m_excess >= 52)
        & (m_excess >= 0.42 * rb_max)
        & (np.abs(r - b) <= 24)
    )
    despilled_count = int(np.sum(spill_mask))
    if despilled_count > 0:
        spill_amt = np.maximum(0, m_excess[spill_mask] - 8).astype(np.float32)
        new_r = np.clip(np.round(r[spill_mask] - 0.88 * spill_amt), 0, 255).astype(np.uint8)
        new_b = np.clip(np.round(b[spill_mask] - 0.88 * spill_amt), 0, 255).astype(np.uint8)
        out_rgb[spill_mask, 0] = new_r
        out_rgb[spill_mask, 2] = new_b

    # 5) Remove isolated 1px orphan dust specks floating in transparency (zero-padded!)
    nb = np.zeros((gh, gw), dtype=np.int16)
    if gh > 1:
        nb[1:, :] += fg[:-1, :]
        nb[:-1, :] += fg[1:, :]
    if gw > 1:
        nb[:, 1:] += fg[:, :-1]
        nb[:, :-1] += fg[:, 1:]
    fg = fg & (nb >= 1)

    rgba = np.zeros((gh, gw, 4), dtype=np.uint8)
    rgba[..., :3] = np.where(fg[..., None], out_rgb, 0)
    rgba[..., 3] = np.where(fg, 255, 0)
    return rgba, despilled_count


def harmonize_outer_contour(
    rgba: np.ndarray,
    outline_rgb: tuple[int, int, int] = (59, 45, 54),
    luma_threshold: float = 45.0,
) -> tuple[np.ndarray, int]:
    """
    Gently harmonizes near-black outer 1px silhouette contour pixels (luma < luma_threshold)
    toward a target warm outline tone (e.g. Oakhaven #3B2D36).
    """
    out = rgba.copy()
    fg = out[..., 3] > 0
    if not np.any(fg):
        return out, 0
    outer_edge = fg & dilate4(~fg)
    rgb = out[..., :3].astype(np.float32)
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    target_mask = outer_edge & (luma < luma_threshold)
    count = int(np.sum(target_mask))
    if count == 0:
        return out, 0

    tgt = np.array(outline_rgb, dtype=np.float32)
    very_dark = target_mask & (luma < 24.0)
    mid_dark = target_mask & (~very_dark)
    if np.any(very_dark):
        blended = rgb[very_dark] * 0.12 + tgt * 0.88
        out[very_dark, :3] = np.clip(np.round(blended), 0, 255).astype(np.uint8)
    if np.any(mid_dark):
        blended = rgb[mid_dark] * 0.25 + tgt * 0.75
        out[mid_dark, :3] = np.clip(np.round(blended), 0, 255).astype(np.uint8)
    return out, count


def load_palette_spec(spec: str) -> np.ndarray:
    """Loads 'oakhaven' built-in 64-color palette, a JSON list of hex/RGB colors, or a reference PNG."""
    if spec.lower() in ("oakhaven", "oakhaven_64", "default"):
        return OAKHAVEN_PALETTE_64.copy()
    p = Path(spec)
    if not p.exists():
        raise FileNotFoundError(f"Palette spec not found: {spec}")
    if p.suffix.lower() == ".json":
        raw = json.loads(p.read_text(encoding="utf-8"))
        cols = []
        for item in raw:
            if isinstance(item, str):
                cols.append(parse_hex_rgb(item))
            elif isinstance(item, (list, tuple)) and len(item) >= 3:
                cols.append((int(item[0]), int(item[1]), int(item[2])))
        return np.array(cols, dtype=np.uint8)
    im = Image.open(p).convert("RGBA")
    arr = np.array(im)
    fg = arr[..., 3] >= 128
    rgb = arr[fg, :3]
    if len(rgb) == 0:
        return OAKHAVEN_PALETTE_64.copy()
    packed = (
        (rgb[:, 0].astype(np.uint32) << 16)
        | (rgb[:, 1].astype(np.uint32) << 8)
        | rgb[:, 2].astype(np.uint32)
    )
    u, counts = np.unique(packed, return_counts=True)
    order = np.argsort(-counts)[:64]
    u = u[order]
    return np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], axis=-1).astype(np.uint8)


def apply_gentle_palette_lock(
    rgba: np.ndarray,
    palette: np.ndarray,
    strength: float = 0.62,
    *,
    protect_outer_contour: bool = True,
) -> np.ndarray:
    """
    Gently pulls interior foreground colors toward the nearest OKLab palette anchor while
    protecting bright eye specular catchlights and (when `protect_outer_contour=True`)
    ALL outer 1px contour pixels regardless of luminance (so mid/light `--outline-hex`
    contours are never overwritten!).
    """
    out = rgba.copy()
    fg = out[..., 3] > 0
    if not np.any(fg) or len(palette) == 0:
        return out

    rgb_f = out[..., :3].astype(np.float32)
    luma = 0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2]
    cmax = rgb_f.max(axis=-1)
    cmin = rgb_f.min(axis=-1)

    outer_edge = fg & dilate4(~fg)
    eye_glint = fg & (luma >= 225.0) & ((cmax - cmin) < 28.0)
    if protect_outer_contour:
        lock_mask = fg & (~eye_glint) & (~outer_edge)
    else:
        lock_mask = fg & (~eye_glint)

    if not np.any(lock_mask):
        return out

    src_rgb = out[lock_mask, :3]
    lab_src = srgb_to_oklab(src_rgb)
    lab_pal = srgb_to_oklab(palette)
    d2 = ((lab_src[:, None, :] - lab_pal[None, :, :]) ** 2).sum(axis=-1)
    nearest_rgb = palette[np.argmin(d2, axis=1)].astype(np.float32)

    blended = src_rgb.astype(np.float32) * (1.0 - strength) + nearest_rgb * strength
    out[lock_mask, :3] = np.clip(np.round(blended), 0, 255).astype(np.uint8)
    return out


def extract_emissive_glow(
    strip_rgba: np.ndarray,
    cell: int,
    *,
    min_cluster_area: int = 3,
) -> tuple[np.ndarray, int]:
    """
    Detects compact high-luminance, high-chroma emissive clusters (lanterns, candles,
    flames, glowing arcane cyan/emerald runes & vials) per frame cell and emits a
    matching *_glow.png RGBA mask with a 1px soft halo.

    Strictly calibrated to yield ZERO false positives on warm peach skin, blonde/ochre
    hair, timber, and brass buttons/buckles, while cleanly extracting saturated flames
    ((255,210,60), (255,240,140), (255,208,72)) and arcane runes ((70,245,255)).
    """
    H, W = strip_rgba.shape[:2]
    n_frames = W // cell
    glow = np.zeros((H, W, 4), dtype=np.uint8)
    total_core_px = 0

    for fi in range(n_frames):
        sub = strip_rgba[:, fi * cell : (fi + 1) * cell]
        fg = sub[..., 3] >= 128
        fg_area = int(np.sum(fg))
        if fg_area == 0:
            continue

        rgb = sub[..., :3]
        lab = srgb_to_oklab(rgb)
        L = lab[..., 0]
        b_lab = lab[..., 2]
        chroma = np.hypot(lab[..., 1], b_lab)
        r = rgb[..., 0].astype(np.float32)
        g = rgb[..., 1].astype(np.float32)
        b = rgb[..., 2].astype(np.float32)

        # 1) High-chroma warm lantern / flame / candle core (excludes peach skin, blonde hair, wood & brass)
        warm_lamp = (
            fg
            & (L >= 0.84)
            & (r >= 242.0)
            & (g >= 180.0)
            & ((g - b) >= 90.0)
            & ((r - b) >= 105.0)
            & (chroma >= 0.115)
            & (b_lab >= 0.105)
        )
        # 2) Bright arcane cyan / emerald / magic rune glow (excludes blue cloth & skin)
        arcane = (
            fg
            & (L >= 0.78)
            & (chroma >= 0.10)
            & (g >= 200.0)
            & ((b >= 185.0) | (g >= 230.0))
            & (r <= 150.0)
        )
        cand = warm_lamp | arcane
        if not np.any(cand):
            continue

        # 4-connected cluster filter: rejects isolated 1-2px metallic specular glints
        # AND huge non-emissive garment regions.
        max_area = max(24, int(fg_area * 0.085))
        visited = np.zeros((H, cell), dtype=bool)
        core = np.zeros((H, cell), dtype=bool)
        for y in range(H):
            for x in range(cell):
                if cand[y, x] and not visited[y, x]:
                    q = [(y, x)]
                    visited[y, x] = True
                    pts: list[tuple[int, int]] = []
                    qi = 0
                    while qi < len(q):
                        cy, cx = q[qi]
                        qi += 1
                        pts.append((cy, cx))
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < H and 0 <= nx < cell and cand[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((ny, nx))
                    if min_cluster_area <= len(pts) <= max_area:
                        for py, px in pts:
                            core[py, px] = True

        if not np.any(core):
            continue

        total_core_px += int(np.sum(core))
        cell_glow = np.zeros((H, cell, 4), dtype=np.uint8)
        halo = dilate4(core) & (~core)
        hy, hx = np.where(halo)
        for py, px in zip(hy, hx):
            nbs = []
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = py + dy, px + dx
                if 0 <= ny < H and 0 <= nx < cell and core[ny, nx]:
                    nbs.append(rgb[ny, nx])
            if nbs:
                col = np.mean(nbs, axis=0)
                cell_glow[py, px, :3] = np.clip(np.round(col), 0, 255).astype(np.uint8)
                cell_glow[py, px, 3] = 115

        cell_glow[core, :3] = rgb[core]
        cell_glow[core, 3] = 255
        glow[:, fi * cell : (fi + 1) * cell] = cell_glow

    return glow, total_core_px
