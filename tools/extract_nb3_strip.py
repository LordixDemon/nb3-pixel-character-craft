"""
Backward-compatible CLI & module shim delegating to `pixel_character_craft.extract`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pixel_character_craft.cli import run_extract_cli
from pixel_character_craft.color import (
    OAKHAVEN_PALETTE_64,
    apply_gentle_palette_lock,
    extract_emissive_glow,
    harmonize_outer_contour,
    is_magenta_bg,
    load_palette_spec,
    parse_hex_rgb,
    remove_magenta_and_despill,
    srgb_to_oklab,
)
from pixel_character_craft.extract import (
    _detect_native_period,
    align_strip_head_x_integer,
    detect_native_period,
    extract_strip,
    find_global_phase,
    find_slot_phase_2d,
    prune_slot_slivers,
    rgb_medoid_3x3,
    sample_slot_medoid,
)
from pixel_character_craft.specs import (
    ALL_ARCHETYPES,
    ARCH_GRID_1X4 as ARCH_GRID,
    ARCH_GRID_1X4,
    ARCH_GRID_2X4,
)

SKILL_ROOT = _REPO_ROOT


def remove_magenta_and_defringe(grid_rgb):
    rgba, _ = remove_magenta_and_despill(grid_rgb)
    return rgba


def extract_4_frames(
    img_path: str | Path,
    archetype: str,
    ref2_path: str | Path | None = None,
    out_strip_path: str | Path | None = None,
) -> dict[str, Any]:
    _ = ref2_path
    return extract_strip(
        img_path=img_path,
        archetype=archetype,
        layout="1x4",
        out_strip_path=out_strip_path,
        emit_qc_json=False,
    )


def extract_4_frames_auto_pitch(
    img_path: str | Path,
    archetype: str,
    out_strip_path: str | Path | None = None,
) -> dict[str, Any]:
    return extract_strip(
        img_path=img_path,
        archetype=archetype,
        layout="1x4",
        auto_pitch=True,
        out_strip_path=out_strip_path,
        emit_qc_json=False,
    )


def extract_8_frames_2x4(
    img_path: str | Path,
    archetype: str,
    ref2_path: str | Path | None = None,
    out_strip_path: str | Path | None = None,
) -> dict[str, Any]:
    _ = ref2_path
    return extract_strip(
        img_path=img_path,
        archetype=archetype,
        layout="2x4",
        out_strip_path=out_strip_path,
        emit_qc_json=False,
    )


def main() -> None:
    sys.exit(run_extract_cli())


__all__ = [
    "ALL_ARCHETYPES",
    "ARCH_GRID",
    "ARCH_GRID_1X4",
    "ARCH_GRID_2X4",
    "OAKHAVEN_PALETTE_64",
    "SKILL_ROOT",
    "_detect_native_period",
    "align_strip_head_x_integer",
    "apply_gentle_palette_lock",
    "detect_native_period",
    "extract_4_frames",
    "extract_4_frames_auto_pitch",
    "extract_8_frames_2x4",
    "extract_emissive_glow",
    "extract_strip",
    "find_global_phase",
    "find_slot_phase_2d",
    "harmonize_outer_contour",
    "is_magenta_bg",
    "load_palette_spec",
    "main",
    "parse_hex_rgb",
    "prune_slot_slivers",
    "remove_magenta_and_defringe",
    "remove_magenta_and_despill",
    "rgb_medoid_3x3",
    "sample_slot_medoid",
    "srgb_to_oklab",
]


if __name__ == "__main__":
    main()
