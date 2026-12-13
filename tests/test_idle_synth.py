"""Tests for universal skin/hair-agnostic eye blink and procedural 4-frame idle synthesis."""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from pixel_character_craft.idle_synth import (
    apply_breathing_motion_1px,
    apply_natural_eye_blink,
    synthesize_idle_sheet,
)


def _make_face_sprite(
    skin_rgb: tuple[int, int, int],
    *,
    hair_rgb: tuple[int, int, int] = (70, 50, 42),
    iris_rgb: tuple[int, int, int] = (28, 22, 34),
    left_specular: bool = True,
    right_specular: bool = True,
    hair_specular: bool = False,
    y0: int = 8,
    cell: int = 96,
) -> np.ndarray:
    """Builds a synthetic 96x96 character with configurable skin tone, hair, iris & speculars."""
    fr = np.zeros((cell, cell, 4), dtype=np.uint8)
    h = 80
    # Hair cap (y0 .. y0 + 13)
    fr[y0 : y0 + 14, 36:60] = (*hair_rgb, 255)
    if hair_specular:
        # Bright silver/white hair highlight adjacent to dark hair crease (must NOT block Mode B!)
        fr[y0 + 11, 47] = (250, 250, 252, 255)
        fr[y0 + 11, 48] = (22, 22, 26, 255)
    # Face (y0 + 14 .. y0 + 30)
    fr[y0 + 14 : y0 + 31, 38:58] = (*skin_rgb, 255)
    # Torso & legs (y0 + 31 .. y0 + h)
    fr[y0 + 31 : y0 + h, 38:58] = (76, 118, 86, 255)
    # Dark outer silhouette border
    fr[y0, 36:60] = (24, 20, 26, 255)
    fr[y0 + h - 1, 38:58] = (24, 20, 26, 255)

    # Eyes at y = y0 + 17 .. y0 + 19 (rel ~ 21%..24% of h)
    ey = y0 + 17
    fr[ey : ey + 3, 42:45] = (*iris_rgb, 255)  # viewer-left eye
    fr[ey : ey + 3, 51:54] = (*iris_rgb, 255)  # viewer-right eye
    if left_specular:
        fr[ey, 42] = (252, 250, 248, 255)
    if right_specular:
        fr[ey, 51] = (252, 250, 248, 255)
    return fr


def _count_blink_eye_groups(f0: np.ndarray, f3: np.ndarray) -> tuple[int, int]:
    diff = np.any(f0[..., :3] != f3[..., :3], axis=-1)
    dys, dxs = np.where(diff)
    if len(dys) == 0:
        return 0, 0
    xs_sorted = sorted(set(int(x) for x in dxs))
    gaps = [i for i in range(len(xs_sorted) - 1) if xs_sorted[i + 1] - xs_sorted[i] > 2]
    return len(gaps) + 1, int(len(dys))


@pytest.mark.parametrize(
    "label,skin_rgb,hair_rgb,iris_rgb,left_spec,right_spec,hair_spec",
    [
        ("warm_peach", (238, 190, 158), (78, 52, 40), (30, 24, 38), True, True, False),
        ("dark_brown_skin", (82, 50, 36), (34, 24, 22), (18, 12, 16), True, True, False),
        ("dark_brown_no_spec", (86, 54, 40), (34, 24, 22), (16, 12, 14), False, False, False),
        ("pale_alabaster", (244, 232, 224), (110, 92, 82), (40, 34, 46), True, True, False),
        ("olive_skin", (176, 164, 118), (60, 52, 40), (32, 28, 30), True, True, False),
        ("fantasy_green_elf", (116, 178, 108), (226, 228, 232), (24, 36, 28), True, True, False),
        ("fantasy_blue_kin", (124, 172, 224), (218, 226, 236), (22, 30, 56), False, False, False),
        ("silver_hair_mode_b", (232, 186, 154), (224, 226, 232), (32, 26, 36), False, False, True),
        ("warm_brown_iris", (236, 188, 156), (92, 56, 38), (94, 48, 32), True, True, False),
        ("asymmetric_specular_no_wink", (234, 186, 154), (80, 52, 38), (36, 26, 30), True, False, False),
    ],
)
def test_p0_8_universal_eye_blink_all_skin_tones_and_pair_recovery(
    label: str,
    skin_rgb: tuple[int, int, int],
    hair_rgb: tuple[int, int, int],
    iris_rgb: tuple[int, int, int],
    left_spec: bool,
    right_spec: bool,
    hair_spec: bool,
) -> None:
    """P0-8 Regression: Both eyes blink cleanly across all skin tones, hair colors, brown irises & 1-specular cases."""
    f0 = _make_face_sprite(
        skin_rgb,
        hair_rgb=hair_rgb,
        iris_rgb=iris_rgb,
        left_specular=left_spec,
        right_specular=right_spec,
        hair_specular=hair_spec,
    )
    f3, mod = apply_natural_eye_blink(f0, "SE")
    groups, diff_px = _count_blink_eye_groups(f0, f3)
    assert mod > 0 and diff_px > 0, f"{label}: failed to blink!"
    assert groups == 2, f"{label}: expected BOTH eyes (2 groups) to blink, got {groups} (mod={mod})"

    # Eyelid color must match sampled local skin tone (never hardcoded warm peach on green/dark skin!)
    ey = 8 + 17
    lid_px = f3[ey, 43, :3].astype(np.float32)
    dist_to_skin = float(np.abs(lid_px - np.array(skin_rgb, dtype=np.float32)).mean())
    assert dist_to_skin < 12.0, f"{label}: eyelid {lid_px.tolist()} did not match local skin {skin_rgb}!"

    # Back views (N, NE, NW) MUST remain strictly untouched
    for back_dir in ("N", "NE", "NW"):
        fb, bmod = apply_natural_eye_blink(f0, back_dir)
        assert bmod == 0 and np.array_equal(f0, fb)


def test_p1_6_idle_synth_height_validation() -> None:
    """P1-6 #6: synthesize_idle_sheet raises clear ValueError if base_sheet is too short for row_dirs."""
    short_sheet = Image.new("RGBA", (96 * 4, 96 * 2), (0, 0, 0, 0))
    with pytest.raises(ValueError, match="base_sheet height"):
        synthesize_idle_sheet(short_sheet, ["S", "SE", "E", "NE"], cell=96)


def test_p1_6_breathing_y0_zero_still_breathes_with_locked_feet() -> None:
    """P1-6 #7: Top-touching sprite (y0 == 0) still visibly breathes downward while feet stay 100% locked."""
    f0 = _make_face_sprite((236, 188, 156), y0=0, cell=96)
    f1 = apply_breathing_motion_1px(f0, seam_frac=0.66)

    # Head must move down by 1px (visible breathing, NOT frozen identical!)
    assert not np.array_equal(f0, f1), "y0 == 0 sprite froze dead instead of breathing!"
    y0_0 = int(np.where(f0[..., 3] > 0)[0].min())
    y0_1 = int(np.where(f1[..., 3] > 0)[0].min())
    y1_0 = int(np.where(f0[..., 3] > 0)[0].max())
    y1_1 = int(np.where(f1[..., 3] > 0)[0].max())
    assert y0_0 == 0 and y0_1 == 1
    assert y1_0 == y1_1, "Feet drifted during y0 == 0 breathing!"
    assert np.array_equal(f0[y1_0 - 10 : y1_0 + 1], f1[y1_1 - 10 : y1_1 + 1])
