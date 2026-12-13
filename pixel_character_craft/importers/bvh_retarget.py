"""
Pure-Python Biovision Hierarchy (`.bvh`) Skeletal Animation Reader & Retargeter.
================================================================================
Parses CMU, Mixamo, and Blender `.bvh` files (`HIERARCHY` + `MOTION`), supporting
arbitrary per-joint Euler rotation orders (`ZXY`, `XYZ`, `YXZ`, `ZYX`, `YZX`, `XZY`),
root translation, `End Site` toe/head leaves, and parent-before-child Forward Kinematics.
Feeds directly into `retarget_skeleton_frames` / `export_retargeted_action`.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .glb_retarget import (
    apply_coord_rotation,
    detect_coordinate_normalization,
    export_retargeted_action,
    is_clip_loop,
    map_humanoid_bones,
)


@dataclass
class BvhJoint:
    name: str
    index: int
    parent: int | None
    offset: np.ndarray
    channels: list[str] = field(default_factory=list)
    channel_start: int = 0
    is_end_site: bool = False


def _rot_axis(axis: str, deg: float) -> np.ndarray:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    if axis == "X":
        return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)
    if axis == "Y":
        return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)
    if axis == "Z":
        return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    raise ValueError(f"Unknown rotation axis: {axis!r}")


class BvhAnimationReader:
    """Pure-Python + NumPy `.bvh` parser and Forward Kinematics evaluator."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.joints: list[BvhJoint] = []
        self.frame_time: float = 1.0 / 30.0
        self.frames: np.ndarray = np.zeros((0, 0), dtype=np.float64)
        self._parse(self.path.read_text(encoding="utf-8", errors="replace"))

        self.node_names: list[str] = [j.name for j in self.joints]
        self.bone_map: dict[str, int] = map_humanoid_bones(self.node_names)

        # If toe bones are absent, use Foot's End Site child automatically
        for side in ("r", "l"):
            toe_key = f"{side}_toe"
            ank_key = f"{side}_ankle"
            if toe_key not in self.bone_map and ank_key in self.bone_map:
                ank_idx = self.bone_map[ank_key]
                for j in self.joints:
                    if j.parent == ank_idx and j.is_end_site:
                        self.bone_map[toe_key] = j.index
                        break

        self.rest_positions = self._eval_fk(None)
        self.norm_rot = detect_coordinate_normalization(
            self._extract_mapped_joints(self.rest_positions)
        )

    def _parse(self, text: str) -> None:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        idx = 0
        n_lines = len(lines)
        stack: list[int] = []
        total_channels = 0

        # Parse HIERARCHY section
        while idx < n_lines:
            ln = lines[idx]
            idx += 1
            if ln.upper() == "MOTION":
                break
            if ln.upper() == "HIERARCHY":
                continue

            parts = ln.split()
            tok = parts[0]
            if tok in ("ROOT", "JOINT"):
                jname = " ".join(parts[1:])
                parent = stack[-1] if stack else None
                j = BvhJoint(
                    name=jname,
                    index=len(self.joints),
                    parent=parent,
                    offset=np.zeros(3, dtype=np.float64),
                )
                self.joints.append(j)
                stack.append(j.index)
            elif tok == "End" and len(parts) > 1 and parts[1] == "Site":
                parent = stack[-1] if stack else None
                p_name = self.joints[parent].name if parent is not None else "Root"
                j = BvhJoint(
                    name=f"{p_name}_EndSite",
                    index=len(self.joints),
                    parent=parent,
                    offset=np.zeros(3, dtype=np.float64),
                    is_end_site=True,
                )
                self.joints.append(j)
                stack.append(j.index)
            elif tok == "{":
                continue
            elif tok == "}":
                if stack:
                    stack.pop()
            elif tok == "OFFSET":
                if stack:
                    self.joints[stack[-1]].offset = np.array(
                        [float(parts[1]), float(parts[2]), float(parts[3])],
                        dtype=np.float64,
                    )
            elif tok == "CHANNELS":
                if stack:
                    n_ch = int(parts[1])
                    chs = parts[2 : 2 + n_ch]
                    j = self.joints[stack[-1]]
                    j.channels = chs
                    j.channel_start = total_channels
                    total_channels += n_ch

        # Parse MOTION section
        n_frames = 0
        motion_rows: list[list[float]] = []
        while idx < n_lines:
            ln = lines[idx]
            idx += 1
            low = ln.lower()
            if low.startswith("frames:"):
                n_frames = int(ln.split(":", 1)[1].strip())
            elif low.startswith("frame time:"):
                self.frame_time = float(ln.split(":", 1)[1].strip())
            else:
                vals = [float(x) for x in ln.split()]
                if len(vals) >= total_channels and total_channels > 0:
                    motion_rows.append(vals[:total_channels])

        if motion_rows:
            self.frames = np.array(motion_rows, dtype=np.float64)
        else:
            self.frames = np.zeros((max(1, n_frames), max(1, total_channels)), dtype=np.float64)

    @property
    def num_frames(self) -> int:
        return int(self.frames.shape[0])

    @property
    def duration(self) -> float:
        return max(0.0, (self.num_frames - 1) * self.frame_time)

    def _eval_fk(self, frame_vals: np.ndarray | None) -> np.ndarray:
        """Evaluates parent-before-child Forward Kinematics for a BVH frame (or rest pose if None)."""
        n = len(self.joints)
        world_m = [np.eye(4, dtype=np.float64) for _ in range(n)]

        for j in self.joints:
            t = j.offset.copy()
            R = np.eye(3, dtype=np.float64)
            if frame_vals is not None and j.channels:
                pos_override = np.zeros(3, dtype=np.float64)
                has_pos = False
                for c_off, cname in enumerate(j.channels):
                    val = float(frame_vals[j.channel_start + c_off])
                    cl = cname.lower()
                    if cl == "xposition":
                        pos_override[0] = val
                        has_pos = True
                    elif cl == "yposition":
                        pos_override[1] = val
                        has_pos = True
                    elif cl == "zposition":
                        pos_override[2] = val
                        has_pos = True
                    elif cl == "xrotation":
                        R = R @ _rot_axis("X", val)
                    elif cl == "yrotation":
                        R = R @ _rot_axis("Y", val)
                    elif cl == "zrotation":
                        R = R @ _rot_axis("Z", val)
                if has_pos:
                    t = j.offset + pos_override

            local_m = np.eye(4, dtype=np.float64)
            local_m[:3, :3] = R
            local_m[:3, 3] = t
            if j.parent is not None:
                world_m[j.index] = world_m[j.parent] @ local_m
            else:
                world_m[j.index] = local_m

        return np.array([m[:3, 3] for m in world_m], dtype=np.float64)

    def _extract_mapped_joints(self, positions: np.ndarray) -> dict[str, np.ndarray]:
        return {jname: positions[idx].copy() for jname, idx in self.bone_map.items()}

    def sample_clip_joints(
        self,
        *,
        n_frames: int = 4,
        is_loop: bool | None = None,
        sample_fracs: list[float] | None = None,
    ) -> tuple[dict[str, np.ndarray], list[dict[str, np.ndarray]], float]:
        """Samples `n_frames` normalized 3D humanoid poses from the BVH motion data."""
        clip_name = self.path.stem
        if sample_fracs is not None:
            fracs = list(sample_fracs)
        else:
            loop_flag = is_clip_loop(clip_name) if is_loop is None else bool(is_loop)
            if self.num_frames <= 1:
                fracs = [0.0] * n_frames
            elif loop_flag:
                fracs = [k / float(n_frames) for k in range(n_frames)]
            elif n_frames == 4:
                fracs = [0.06, 0.34, 0.66, 0.94]
            else:
                fracs = [0.04 + 0.92 * k / float(max(1, n_frames - 1)) for k in range(n_frames)]

        rest_norm = apply_coord_rotation(
            self._extract_mapped_joints(self.rest_positions), self.norm_rot
        )
        frames_norm: list[dict[str, np.ndarray]] = []
        max_idx = max(0, self.num_frames - 1)
        for frac in fracs:
            f_pos = frac * max_idx
            i0 = max(0, min(max_idx, int(math.floor(f_pos))))
            i1 = max(0, min(max_idx, i0 + 1))
            u = f_pos - i0
            if i0 == i1 or u < 1e-6:
                vals = self.frames[i0]
            else:
                # Angle-aware interpolation for Euler channels (avoid +-180 wraparound spikes)
                v0 = self.frames[i0]
                v1 = self.frames[i1]
                vals = (1.0 - u) * v0 + u * v1
                for j in self.joints:
                    for c_off, cname in enumerate(j.channels):
                        if "rotation" in cname.lower():
                            ci = j.channel_start + c_off
                            a0, a1 = float(v0[ci]), float(v1[ci])
                            diff = ((a1 - a0 + 180.0) % 360.0) - 180.0
                            vals[ci] = a0 + u * diff
            pos = self._eval_fk(vals)
            frames_norm.append(
                apply_coord_rotation(self._extract_mapped_joints(pos), self.norm_rot)
            )
        return rest_norm, frames_norm, self.duration


def import_bvh_clip(
    bvh_path: str | Path,
    archetype: str,
    out_dir: str | Path,
    *,
    action_id: str | None = None,
    n_frames: int = 4,
    dirs: int = 2,
) -> dict[str, Any]:
    """High-level helper powering `pcc import-bvh`."""
    p = Path(bvh_path)
    reader = BvhAnimationReader(p)
    aid = action_id or re.sub(r"[^a-z0-9_]+", "_", p.stem.lower()).strip("_") or "bvh_clip"
    rest_j, frames_j, dur = reader.sample_clip_joints(n_frames=n_frames)
    rep = export_retargeted_action(
        rest_j,
        frames_j,
        archetype,
        aid,
        out_dir,
        dirs=dirs,
        n_frames=n_frames,
        clip_name=p.stem,
    )
    rep["sourceClip"] = p.name
    rep["durationSec"] = round(dur, 4)
    return rep
