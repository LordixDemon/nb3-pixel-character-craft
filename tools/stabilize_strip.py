"""
Backward-compatible CLI & module shim delegating to `pixel_character_craft.qc` & `.stabilize`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pixel_character_craft.cli import run_stabilize_cli
from pixel_character_craft.qc import measure_strip_qc
from pixel_character_craft.specs import ARCH_HEAD_RATIO
from pixel_character_craft.stabilize import (
    apply_dx_shifts_to_strip,
    auto_detect_neck_y,
    find_core_dx,
    shift_frame,
    stabilize_row_image,
    stabilize_strip,
    stabilize_strip_array,
)


def main() -> None:
    sys.exit(run_stabilize_cli())


__all__ = [
    "ARCH_HEAD_RATIO",
    "apply_dx_shifts_to_strip",
    "auto_detect_neck_y",
    "find_core_dx",
    "main",
    "measure_strip_qc",
    "shift_frame",
    "stabilize_row_image",
    "stabilize_strip",
    "stabilize_strip_array",
]


if __name__ == "__main__":
    main()
