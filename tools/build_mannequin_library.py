"""
Backward-compatible CLI & module shim delegating to `pixel_character_craft`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pixel_character_craft.catalog import build_library
from pixel_character_craft.cli import run_build_cli
from pixel_character_craft.mannequins import (
    WALK_BOB_TABLE,
    WALK_FWD_TABLE,
    WALK_LIFT_TABLE,
    WALK_PITCH_TABLE,
    build_frame,
    build_locomotion_frame,
    pack_1x4_card,
    pack_2x4_card,
)
from pixel_character_craft.math3d import (
    local_to_world,
    rot_x_local,
    rot_y_local,
    solve_2bone_ik_yz,
    solve_arm_ik_3d,
)
from pixel_character_craft.raster import PixelZCanvas
from pixel_character_craft.specs import (
    ARCHETYPES,
    COL_LEFT,
    COL_MID,
    COL_OUTLINE,
    COL_PROP_DARK,
    COL_PROP_LIGHT,
    COL_RIGHT,
    MANNEQUIN_PERSPECTIVES as PERSPECTIVES,
    PID_CHEST,
    PID_HEAD,
    PID_L_ARM,
    PID_L_LEG,
    PID_NECK,
    PID_NONE,
    PID_PROP,
    PID_R_ARM,
    PID_R_LEG,
    PID_WAIST,
)

OUT_ROOT = _REPO_ROOT
MAN_ROOT = str(Path(_REPO_ROOT) / "mannequins")
QC_DIR = str(Path(_REPO_ROOT) / "scratch_qc")


def build_all(out_root: str | Path | None = None, *, emit_qc_boards: bool = False):
    return build_library(man_root=out_root, emit_qc_boards=emit_qc_boards)


__all__ = [
    "ARCHETYPES",
    "COL_LEFT",
    "COL_MID",
    "COL_OUTLINE",
    "COL_PROP_DARK",
    "COL_PROP_LIGHT",
    "COL_RIGHT",
    "MAN_ROOT",
    "OUT_ROOT",
    "PERSPECTIVES",
    "PID_CHEST",
    "PID_HEAD",
    "PID_L_ARM",
    "PID_L_LEG",
    "PID_NECK",
    "PID_NONE",
    "PID_PROP",
    "PID_R_ARM",
    "PID_R_LEG",
    "PID_WAIST",
    "PixelZCanvas",
    "QC_DIR",
    "WALK_BOB_TABLE",
    "WALK_FWD_TABLE",
    "WALK_LIFT_TABLE",
    "WALK_PITCH_TABLE",
    "build_all",
    "build_frame",
    "build_library",
    "build_locomotion_frame",
    "local_to_world",
    "pack_1x4_card",
    "pack_2x4_card",
    "rot_x_local",
    "rot_y_local",
    "solve_2bone_ik_yz",
    "solve_arm_ik_3d",
]


if __name__ == "__main__":
    sys.exit(run_build_cli())
