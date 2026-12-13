"""Tests for color chroma-key/despill, palette lock, emissive glow, and strip extraction."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pixel_character_craft.color import (
    OAKHAVEN_PALETTE_64,
    apply_gentle_palette_lock,
    extract_emissive_glow,
    harmonize_outer_contour,
    is_magenta_bg,
    parse_hex_rgb,
    remove_magenta_and_despill,
)
from pixel_character_craft.extract import (
    _place_crop_in_isolated_cell,
    extract_strip,
    prune_slot_slivers,
    rgb_medoid_3x3,
)
from pixel_character_craft.specs import ARCH_GRID_2X4

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_p0_4_magenta_key_preserves_violets_pinks_berries_and_dark_purple_outline() -> None:
    """
    P0-4 Regression: Oakhaven violets, pink blossoms, berry ribbons, crimson capes,
    rosy blush, and dark purple outlines must survive chroma-key + despill 100% intact,
    while true #FF00FF background, JPEG magenta ringing, and edge spill are cleanly removed.
    """
    protected_colors = {
        "oakhaven_violet_1": (144, 102, 160),
        "oakhaven_lavender": (182, 142, 194),
        "pink_blossom": (220, 120, 175),
        "berry_ribbon": (196, 68, 160),
        "crimson_cape": (186, 36, 46),
        "rosy_blush": (232, 152, 146),
        "dark_purple_outline": (80, 35, 85),
    }

    grid = np.full((32, 32, 3), (255, 0, 255), dtype=np.uint8)
    # Add JPEG-compressed magenta ringing around border
    grid[0:2, :] = (242, 18, 244)
    grid[2:4, 0:4] = (210, 42, 214)

    # Draw a character block outlined with dark purple (80, 35, 85) and filled with protected colors
    grid[6:26, 6:26] = protected_colors["dark_purple_outline"]
    # Also place each protected color both in interior AND touching the outer edge!
    cols_list = list(protected_colors.values())
    for idx, col in enumerate(cols_list):
        y = 7 + idx * 2
        grid[y : y + 2, 7:25] = col
    # Enclosed #FF00FF gap between legs inside the sprite
    grid[20:24, 14:18] = (255, 0, 255)
    # Real edge magenta spill pixel on outer right silhouette
    grid[10, 25] = (112, 46, 110)

    rgba, despilled = remove_magenta_and_despill(grid)

    # Background & enclosed leg gap MUST be transparent
    assert rgba[0, 0, 3] == 0
    assert rgba[2, 2, 3] == 0
    assert rgba[21, 15, 3] == 0

    # Real edge spill pixel MUST be despilled (and remain opaque)
    assert despilled >= 1
    assert rgba[10, 25, 3] == 255
    assert int(rgba[10, 25, 0]) < 95 and int(rgba[10, 25, 2]) < 95

    # EVERY SINGLE protected color (including outer dark purple outline!) must be 100% opaque & unchanged!
    assert tuple(int(v) for v in rgba[6, 6]) == (*protected_colors["dark_purple_outline"], 255)
    for idx, (name, col) in enumerate(protected_colors.items()):
        y = 7 + idx * 2
        px = tuple(int(v) for v in rgba[y, 10])
        assert px == (*col, 255), f"Protected color {name} {col} was damaged -> {px}"

    # Verify is_magenta_bg flags NONE of the protected colors as strong or soft
    swatch = np.array([[list(c) for c in cols_list]], dtype=np.uint8)
    strong, soft = is_magenta_bg(swatch)
    assert not np.any(strong), f"Protected colors marked strong: {strong}"
    assert not np.any(soft), f"Protected colors marked soft: {soft}"


def test_p1_5_palette_lock_protects_outer_contour_regardless_of_luminance() -> None:
    """P1-5 #2: Mid/bright outer contour colors harmonized to --outline-hex must survive palette lock."""
    arr = np.zeros((16, 16, 4), dtype=np.uint8)
    bright_outline = (118, 92, 134)  # luma ~104 (well above old hardcoded 52.0!)
    arr[3:13, 3:13, :3] = (120, 180, 110)
    arr[3:13, 3:13, 3] = 255
    # Paint bright outer contour around perimeter
    arr[3, 3:13, :3] = bright_outline
    arr[12, 3:13, :3] = bright_outline
    arr[3:13, 3, :3] = bright_outline
    arr[3:13, 12, :3] = bright_outline

    locked = apply_gentle_palette_lock(arr, OAKHAVEN_PALETTE_64, strength=0.85, protect_outer_contour=True)
    assert tuple(int(v) for v in locked[3, 5, :3]) == bright_outline
    assert tuple(int(v) for v in locked[12, 8, :3]) == bright_outline
    # Interior should still be gently pulled toward palette
    assert tuple(int(v) for v in locked[7, 7, :3]) != (120, 180, 110)


def test_p0_7_emissive_glow_zero_false_positives_and_true_flames_runes() -> None:
    """P0-7 Regression: Zero false positives on skin/blonde hair/wood/brass; clean extraction on flames & cyan runes."""
    cell = 64
    # Frame 0: Non-glowing character (peach skin, blonde hair, wood, brass, 1px brass glint)
    # Frame 1: Character with warm 3x3 flame (255, 210, 60) + core (255, 240, 140)
    # Frame 2: Character with arcane cyan rune (70, 245, 255)
    strip = np.zeros((cell, cell * 3, 4), dtype=np.uint8)
    for f in range(3):
        sub = strip[:, f * cell : (f + 1) * cell]
        sub[10:56, 20:44, 3] = 255
        sub[10:20, 22:42, :3] = (242, 206, 128)  # blonde hair
        sub[20:32, 22:42, :3] = (252, 220, 196)  # warm peach skin
        sub[32:44, 20:44, :3] = (178, 128, 86)   # oak timber / leather
        sub[44:56, 20:44, :3] = (230, 178, 66)   # brass trim
        sub[40, 32, :3] = (254, 233, 128)        # isolated 1px brass buckle glint

    # Frame 1: True warm flame cluster (3x3 = 9px)
    strip[34:37, cell + 30 : cell + 33, :3] = (255, 210, 60)
    strip[35, cell + 31, :3] = (255, 240, 140)
    # Frame 2: True arcane cyan rune cluster (2x3 = 6px)
    strip[34:36, 2 * cell + 30 : 2 * cell + 33, :3] = (70, 245, 255)

    glow, total_core = extract_emissive_glow(strip, cell)
    assert int((glow[:, :cell, 3] > 0).sum()) == 0, "Non-glowing skin/hair/brass triggered false-positive glow!"
    assert int((glow[:, cell : 2 * cell, 3] == 255).sum()) == 9, "Warm flame core not extracted cleanly!"
    assert int((glow[:, cell : 2 * cell, 3] == 115).sum()) > 0, "Warm flame 1px halo missing!"
    assert int((glow[:, 2 * cell :, 3] == 255).sum()) == 6, "Arcane cyan rune not extracted cleanly!"
    assert total_core == 15


def test_p0_5_oversized_crop_isolated_buffer_no_cross_cell_bleed() -> None:
    """P0-5 Regression: Oversized crop (fh > cell or fw > cell) must NEVER overwrite adjacent cells & keeps feet."""
    cell = 32
    crop = np.zeros((40, 36, 4), dtype=np.uint8)
    crop[..., :3] = (100, 150, 200)
    crop[..., 3] = 255
    # Distinct bright red marker at grounded foot bottom row (y = 39)
    crop[39, :, :3] = (255, 20, 20)

    buf, tx, ty, overflowed = _place_crop_in_isolated_cell(crop, cell, raw_tx=-4, raw_ty=-5)
    assert buf.shape == (cell, cell, 4)
    assert overflowed is True
    # Grounded bottom foot row MUST be preserved at row cell-1 (not chopped off!)
    assert tuple(int(v) for v in buf[cell - 1, cell // 2, :3]) == (255, 20, 20)


def test_p0_6_rgb_medoid_zero_phantom_colors() -> None:
    c_outline = (24, 18, 30)
    c_gold = (244, 198, 62)
    c_teal = (44, 182, 224)
    allowed = {c_outline, c_gold, c_teal}
    pixels = [c_outline] * 3 + [c_gold] * 3 + [c_teal] * 3
    stack = np.zeros((9, 6, 6, 3), dtype=np.uint8)
    for i, col in enumerate(pixels):
        stack[i] = col
    medoid = rgb_medoid_3x3(stack)
    found = {tuple(int(v) for v in px) for px in medoid.reshape(-1, 3)}
    assert found.issubset(allowed)


def test_p1_4_prune_slot_slivers_protects_chibi_and_nearby_sparks() -> None:
    """P1-4 Regression: Sliver pruning drops border slivers while preserving chibi silhouettes & nearby sparks."""
    slot = np.zeros((39, 26, 4), dtype=np.uint8)
    # Compact chibi silhouette (16x14 = 224px)
    slot[10:26, 6:20, :3] = (180, 140, 120)
    slot[10:26, 6:20, 3] = 255
    # Border-touching neighbor sliver (6px touching left seam x=0) -> MUST be dropped!
    slot[14:20, 0, :3] = (200, 50, 50)
    slot[14:20, 0, 3] = 255
    # Nearby interior magic spark (2px, distance 2px from main body) -> MUST be preserved!
    slot[12:14, 22, :3] = (70, 245, 255)
    slot[12:14, 22, 3] = 255
    # Distant floating dust speck (1px, distance > 3px) -> dropped when keep_detached=False, kept when True
    slot[2, 24, :3] = (255, 255, 255)
    slot[2, 24, 3] = 255

    cleaned = prune_slot_slivers(slot.copy(), keep_detached=False)
    assert cleaned[15, 0, 3] == 0, "Border-touching sliver should be pruned!"
    assert cleaned[12, 22, 3] == 255, "Nearby interior magic spark should be preserved!"
    assert cleaned[18, 12, 3] == 255, "Chibi silhouette must stay intact!"
    assert cleaned[2, 24, 3] == 0, "Far background dust speck should be pruned!"

    kept = prune_slot_slivers(slot.copy(), keep_detached=True)
    assert kept[15, 0, 3] == 0, "Border sliver still pruned even with keep_detached=True!"
    assert kept[2, 24, 3] == 255, "Detached interior speck preserved with keep_detached=True!"


def test_p1_5_extract_sanity_checks_bare_filename_fresh_stats_and_strict(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Tests:
      1. 1:1 square input passed to layout='auto' raises ValueError.
      2. Low-res input (sx < 2) succeeds with warning and clamped phase search.
      3. Bare filename output (no directory prefix) never crashes.
      4. frame_stats reflect post-stabilize coordinates (never stale).
      5. CLI `--strict` exits with code 2 when pass == False.
    """
    # 1) 1:1 square auto-layout rejection
    sq_path = tmp_path / "square.png"
    Image.new("RGB", (512, 512), (255, 0, 255)).save(sq_path)
    with pytest.raises(ValueError, match="Ambiguous 1:1 square"):
        extract_strip(sq_path, "studio_64", layout="auto")

    # 2) Low-res 2x4 input (sx = 1.0 < 2.0) warns cleanly and doesn't crash
    low_path = tmp_path / "lowres.png"
    Image.new("RGB", (104, 78), (255, 0, 255)).save(low_path)
    rep_low = extract_strip(low_path, "chibi_32", layout="2x4", emit_qc_json=False)
    assert any("Low-resolution" in w for w in rep_low["warnings"])
    assert rep_low["pass"] is False  # all frames empty

    # 3) Bare filename output (chdir into tmp_path so file lands safely in tmp_path)
    card_src = REPO_ROOT / "mannequins" / "chibi_32" / "iso8" / "cards" / "ref2_walk_SE_2x4.png"
    monkeypatch.chdir(tmp_path)
    rep_bare = extract_strip(card_src, "chibi_32", layout="auto", out_strip_path="bare_out.png", stabilize=True)
    assert (tmp_path / "bare_out.png").exists()
    assert rep_bare["pass"] is True
    # 4) Verify frame_stats match actual pixels on disk (not stale pre-stabilize!)
    arr = np.array(Image.open(tmp_path / "bare_out.png").convert("RGBA"))
    for i, fs in enumerate(rep_bare["frames"]):
        sub = arr[:, i * 32 : (i + 1) * 32]
        ys, xs = np.where(sub[..., 3] > 0)
        assert fs["y0"] == int(ys.min()) and fs["y1"] == int(ys.max())
        assert fs["tx"] == int(xs.min())

    # 5) CLI --strict exits with code 2 on failed QC (empty strip)
    proc = subprocess.run(
        [
            sys.executable, "-m", "pixel_character_craft.cli", "extract",
            "--input", str(low_path),
            "--archetype", "chibi_32",
            "--layout", "2x4",
            "--output", str(tmp_path / "strict_out.png"),
            "--strict",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
