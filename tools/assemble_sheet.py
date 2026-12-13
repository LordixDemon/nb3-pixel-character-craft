"""
Backward-compatible CLI & module shim delegating to `pixel_character_craft.assemble`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pixel_character_craft.assemble import (
    assemble_character,
    assemble_sheet,
    flip_strip_cells_h,
    resolve_strip_path,
)
from pixel_character_craft.cli import run_assemble_cli
from pixel_character_craft.exporters.isoforge import (
    build_anim_clip_def,
    compute_normalized_foot_pivot,
    detect_heel_strike_frames,
    export_character_def,
)
from pixel_character_craft.idle_synth import (
    apply_breathing_motion_1px,
    apply_natural_eye_blink,
    select_grounded_standing_frame,
    synthesize_idle_glow_sheet,
    synthesize_idle_sheet,
)
from pixel_character_craft.qc import measure_strip_qc
from pixel_character_craft.specs import (
    ARCH_HEAD_RATIO,
    ARCH_SPEC,
    PERSPECTIVE_SPECS,
    build_dir_to_row_map,
)
from pixel_character_craft.stabilize import stabilize_row_image

ARCH_CELL = {aid: spec["cell"] for aid, spec in ARCH_SPEC.items()}


def qc_row(row_im, cell: int, dir_code: str, head_ratio: float | None = None, *, cycle: str = "walk"):
    import numpy as np

    arr = np.array(row_im.convert("RGBA"))
    m = measure_strip_qc(arr, cell, neck_rel=head_ratio, cycle=cycle)
    m["dir"] = dir_code
    m["headCxWobblePx"] = m["torsoCxWobblePx"]
    return m


def main() -> None:
    sys.exit(run_assemble_cli())


__all__ = [
    "ARCH_CELL",
    "ARCH_HEAD_RATIO",
    "ARCH_SPEC",
    "PERSPECTIVE_SPECS",
    "apply_breathing_motion_1px",
    "apply_natural_eye_blink",
    "assemble_character",
    "assemble_sheet",
    "build_anim_clip_def",
    "build_dir_to_row_map",
    "compute_normalized_foot_pivot",
    "detect_heel_strike_frames",
    "export_character_def",
    "flip_strip_cells_h",
    "main",
    "qc_row",
    "resolve_strip_path",
    "select_grounded_standing_frame",
    "stabilize_row_image",
    "synthesize_idle_glow_sheet",
    "synthesize_idle_sheet",
]


if __name__ == "__main__":
    main()
