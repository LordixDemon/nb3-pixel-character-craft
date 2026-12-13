"""
Zero-Dependency GLB/glTF 2.0 Skeletal Animation Reader & Anatomical Pixel-Art Retargeter.
=========================================================================================
Pure Python + NumPy + Pillow — ZERO Blender, ZERO PyAssimp, ZERO external 3D engine deps.

Capabilities:
  1. `GlbAnimationReader`: parses binary `.glb` and JSON `.gltf` (+ external `.bin` or
     base64 data URIs), supporting all glTF 2.0 accessor types (`SCALAR/VEC2/VEC3/VEC4/MAT4`),
     component types (`BYTE/UNSIGNED_BYTE/SHORT/UNSIGNED_SHORT/UNSIGNED_INT/FLOAT`, including
     normalized integers and sparse/interleaved bufferViews), `LINEAR/STEP/CUBICSPLINE`
     interpolation, quaternion SLERP, and parent-before-child Forward Kinematics.
  2. Universal humanoid bone-name auto-mapper (`BONE_ALIASES`) supporting KayKit, Quaternius
     UAL1/UAL2, Mixamo (`mixamorig:*`), Ready Player Me, VRM / Unity Humanoid, Godot Skeleton3D,
     and CMU / Blender BVH rigs.
  3. Proper right-handed coordinate axis normalization (detects `+Y` up and `+Z` forward from
     rest-pose toes & shoulders; applies a proper 180° Y-rotation `(x, y, z) -> (-x, y, -z)`
     for `-Z`-facing rigs — NEVER a mirror reflection — so RIGHT limbs are always bright silver
     at `-X` and LEFT limbs are always deep slate at `+X`).
  4. Direction-based anatomical retargeting onto ANY of the 5 PCC archetypes (`chibi_32`,
     `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`) with smart vertical grounding,
     auto-fit anti-clip bounds scaling (`clipFrames == 0`, `clampedSlots == 0`, `seamTouches == 0`),
     seamless neck/trapezius attachment, smart 3D head/eye visibility, and 4-frame (`1x4`) or
     8-frame (`2x4`) NB3 card export.
"""

from __future__ import annotations

import base64
import json
import math
import re
import struct
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from ..mannequins import measure_sheet_stats, pack_1x4_card, pack_2x4_card
from ..math3d import Vec3, local_to_world
from ..raster import PixelZCanvas
from ..specs import (
    ARCHETYPES,
    COL_LEFT,
    COL_MID,
    COL_RIGHT,
    ISO_PITCH_SIN,
    PID_CHEST,
    PID_HEAD,
    PID_L_ARM,
    PID_L_LEG,
    PID_NECK,
    PID_R_ARM,
    PID_R_LEG,
    PID_WAIST,
)

# ==============================================================================
# glTF 2.0 Binary & Accessor Constants
# ==============================================================================

_GLB_MAGIC = b"glTF"
_CHUNK_JSON = b"JSON"
_CHUNK_BIN = b"BIN\x00"

_COMPONENT_DTYPES: dict[int, tuple[np.dtype[Any], float]] = {
    5120: (np.dtype("<i1"), 127.0),       # BYTE
    5121: (np.dtype("<u1"), 255.0),       # UNSIGNED_BYTE
    5122: (np.dtype("<i2"), 32767.0),     # SHORT
    5123: (np.dtype("<u2"), 65535.0),     # UNSIGNED_SHORT
    5125: (np.dtype("<u4"), 4294967295.0),  # UNSIGNED_INT
    5126: (np.dtype("<f4"), 1.0),         # FLOAT
}

_ACCESSOR_COMPONENTS: dict[str, int] = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT4": 16,
}

# ==============================================================================
# Universal Humanoid Bone-Name Auto-Mapper
# ==============================================================================
# Names are normalized to lowercase alphanumeric with separators stripped/collapsed
# before matching. Order matters: earlier patterns have higher priority.

BONE_ALIASES: dict[str, tuple[str, ...]] = {
    "hips": (
        "hips", "pelvis", "hip", "rootpelvis", "bip01pelvis", "bip001pelvis",
        "mixamorighips", "j_bip_c_hips", "c_hips", "hips_m", "pelvis_m",
    ),
    "spine": (
        "spine_01", "spine", "lowerback", "waist", "abdomen", "spine1",
        "spine01", "j_bip_c_spine", "c_spine", "spinea", "spine_a",
    ),
    "chest": (
        "spine_03", "spine03", "upperchest", "chest", "spine2", "spine_02",
        "spine02", "spine1", "thorax", "upperback", "ribcage", "j_bip_c_upperchest",
        "j_bip_c_chest", "c_chest", "spinec", "spineb",
    ),
    "neck": (
        "neck_01", "neck01", "neck", "neck1", "j_bip_c_neck", "c_neck",
    ),
    "head": (
        "head", "head_01", "head01", "head1", "j_bip_c_head", "c_head",
    ),
    # Right Arm (must match upperarm/arm BEFORE clavicle/shoulder!)
    "r_shoulder": (
        "upperarm.r", "upperarm_r", "upperarmr", "rightupperarm", "rightarm",
        "arm.r", "arm_r", "r_upperarm", "r_arm", "rarm", "rshldr", "r_shldr",
        "upper_arm.r", "upper_arm_r", "j_bip_r_upperarm", "arm_upper_r",
        "shoulder.r", "shoulder_r",
    ),
    "r_elbow": (
        "lowerarm.r", "lowerarm_r", "lowerarmr", "rightlowerarm", "rightforearm",
        "forearm.r", "forearm_r", "r_lowerarm", "r_forearm", "rforearm",
        "elbow.r", "elbow_r", "lower_arm.r", "lower_arm_r", "j_bip_r_lowerarm",
    ),
    "r_hand": (
        "hand.r", "hand_r", "handr", "righthand", "r_hand", "rhand",
        "wrist.r", "wrist_r", "rightwrist", "j_bip_r_hand",
    ),
    # Left Arm
    "l_shoulder": (
        "upperarm.l", "upperarm_l", "upperarml", "leftupperarm", "leftarm",
        "arm.l", "arm_l", "l_upperarm", "l_arm", "larm", "lshldr", "l_shldr",
        "upper_arm.l", "upper_arm_l", "j_bip_l_upperarm", "arm_upper_l",
        "shoulder.l", "shoulder_l",
    ),
    "l_elbow": (
        "lowerarm.l", "lowerarm_l", "lowerarml", "leftlowerarm", "leftforearm",
        "forearm.l", "forearm_l", "l_lowerarm", "l_forearm", "lforearm",
        "elbow.l", "elbow_l", "lower_arm.l", "lower_arm_l", "j_bip_l_lowerarm",
    ),
    "l_hand": (
        "hand.l", "hand_l", "handl", "lefthand", "l_hand", "lhand",
        "wrist.l", "wrist_l", "leftwrist", "j_bip_l_hand",
    ),
    # Right Leg
    "r_hip": (
        "upperleg.r", "upperleg_r", "upperlegr", "thigh.r", "thigh_r", "thighr",
        "rightupleg", "rightupperleg", "rightthigh", "r_thigh", "rthigh",
        "r_upleg", "upleg.r", "upleg_r", "hip.r", "hip_r", "j_bip_r_upperleg",
    ),
    "r_knee": (
        "lowerleg.r", "lowerleg_r", "lowerlegr", "calf.r", "calf_r", "calfr",
        "shin.r", "shin_r", "rightleg", "rightlowerleg", "rightshin", "rightcalf",
        "r_calf", "r_shin", "rshin", "r_leg", "knee.r", "knee_r", "leg.r", "leg_r",
        "j_bip_r_lowerleg",
    ),
    "r_ankle": (
        "foot.r", "foot_r", "footr", "rightfoot", "r_foot", "rfoot",
        "ankle.r", "ankle_r", "rightankle", "j_bip_r_foot",
    ),
    "r_toe": (
        "toes.r", "toes_r", "toe.r", "toe_r", "ball.r", "ball_r", "ballr",
        "righttoebase", "righttoes", "righttoe", "r_toe", "rtoe", "r_toes",
        "ball_leaf_r", "toebase.r", "toebase_r", "j_bip_r_toebase",
    ),
    # Left Leg
    "l_hip": (
        "upperleg.l", "upperleg_l", "upperlegl", "thigh.l", "thigh_l", "thighl",
        "leftupleg", "leftupperleg", "leftthigh", "l_thigh", "lthigh",
        "l_upleg", "upleg.l", "upleg_l", "hip.l", "hip_l", "j_bip_l_upperleg",
    ),
    "l_knee": (
        "lowerleg.l", "lowerleg_l", "lowerlegl", "calf.l", "calf_l", "calfl",
        "shin.l", "shin_l", "leftleg", "leftlowerleg", "leftshin", "leftcalf",
        "l_calf", "l_shin", "lshin", "l_leg", "knee.l", "knee_l", "leg.l", "leg_l",
        "j_bip_l_lowerleg",
    ),
    "l_ankle": (
        "foot.l", "foot_l", "footl", "leftfoot", "l_foot", "lfoot",
        "ankle.l", "ankle_l", "leftankle", "j_bip_l_foot",
    ),
    "l_toe": (
        "toes.l", "toes_l", "toe.l", "toe_l", "ball.l", "ball_l", "balll",
        "lefttoebase", "lefttoes", "lefttoe", "l_toe", "ltoe", "l_toes",
        "ball_leaf_l", "toebase.l", "toebase_l", "j_bip_l_toebase",
    ),
}

_STRIP_PREFIXES: tuple[str, ...] = (
    "mixamorig:",
    "mixamorig_",
    "mixamorig",
    "rig_medium:",
    "rig_medium|",
    "armature|",
    "armature:",
    "bip001 ",
    "bip001_",
    "bip01 ",
    "bip01_",
    "valvebiped.bip01_",
    "cc_base_",
    "def-",
    "def_",
    "org-",
    "mch-",
    "bn_",
    "bone_",
    "sk_",
)

_LOOP_KEYWORDS: tuple[str, ...] = (
    "loop", "idle", "walk", "run", "running", "jog", "sprint",
    "crawl", "crouch", "sneak", "chopping", "digging", "hammering",
    "pickaxing", "sawing", "lockpicking", "working", "reeling",
    "struggling", "cheering", "waving", "blocking", "aiming",
    "shooting", "spinning", "spellcasting", "push_ups", "sit_ups",
    "holding", "swim", "dance", "driving", "watering", "talking",
    "carry", "formal", "strafe",
)

_CLOSED_EYE_KEYWORDS: tuple[str, ...] = (
    "death", "lie_", "sleep", "nap", "inactive", "laytoidle",
)


def _clean_bone_name(raw_name: str) -> str:
    """Normalizes a bone name for cross-rig matching (retaining `.r`/`.l` and `_r`/`_l`)."""
    s = raw_name.strip().lower()
    # Remove namespace prefixes like `Character:` or `Armature|`
    if "|" in s:
        s = s.rsplit("|", 1)[-1]
    if ":" in s:
        s = s.rsplit(":", 1)[-1]
    for pref in _STRIP_PREFIXES:
        if s.startswith(pref):
            s = s[len(pref) :]
            break
    s = s.replace("-", "_").replace(" ", "_")
    return s


def _compact_name(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s)


def map_humanoid_bones(node_names: list[str]) -> dict[str, int]:
    """
    Maps a list of skeleton node names to canonical humanoid joint indices.
    Returns `{canonical_joint: node_index}`.
    """
    cleaned = [_clean_bone_name(n) for n in node_names]
    compacted = [_compact_name(c) for c in cleaned]

    # Build lookup maps (preserving first match, skipping obvious finger/handslot leaves)
    exact_map: dict[str, int] = {}
    compact_map: dict[str, int] = {}
    for idx, (cl, cp) in enumerate(zip(cleaned, compacted)):
        if any(tok in cl for tok in ("handslot", "index_", "middle_", "ring_", "pinky_", "thumb_")):
            continue
        exact_map.setdefault(cl, idx)
        compact_map.setdefault(cp, idx)

    result: dict[str, int] = {}
    used_indices: set[int] = set()

    for canonical, aliases in BONE_ALIASES.items():
        found: int | None = None
        # Pass 1: exact cleaned match
        for alias in aliases:
            if alias in exact_map and exact_map[alias] not in used_indices:
                found = exact_map[alias]
                break
        # Pass 2: compacted alphanumeric match
        if found is None:
            for alias in aliases:
                cp_a = _compact_name(alias)
                if cp_a in compact_map and compact_map[cp_a] not in used_indices:
                    found = compact_map[cp_a]
                    break
        # Pass 3: suffix match (handles prefixed Unity/Godot/Mixamo variants)
        if found is None:
            for alias in aliases:
                cp_a = _compact_name(alias)
                if len(cp_a) < 4:
                    continue
                for idx, cp in enumerate(compacted):
                    if idx in used_indices:
                        continue
                    if any(tok in cleaned[idx] for tok in ("handslot", "clavicle", "index", "middle", "ring", "pinky", "thumb")):
                        continue
                    if cp.endswith(cp_a):
                        found = idx
                        break
                if found is not None:
                    break
        if found is not None:
            result[canonical] = found
            used_indices.add(found)

    # Graceful fallbacks for rigs with fewer spine bones
    if "chest" not in result and "spine" in result:
        result["chest"] = result["spine"]
    if "spine" not in result and "hips" in result:
        result["spine"] = result["hips"]
    return result


# ==============================================================================
# Quaternion & Matrix Math (Pure NumPy)
# ==============================================================================


def quat_normalize(q: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(q))
    if n < 1e-12:
        return np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64)
    return q / n


def quat_slerp(q0: np.ndarray, q1: np.ndarray, u: float) -> np.ndarray:
    """Shortest-arc quaternion SLERP (`[x, y, z, w]` glTF convention)."""
    a = quat_normalize(q0)
    b = quat_normalize(q1)
    dot = float(np.dot(a, b))
    if dot < 0.0:
        b = -b
        dot = -dot
    if dot > 0.9995:
        return quat_normalize(a + u * (b - a))
    theta0 = math.acos(max(-1.0, min(1.0, dot)))
    sin_t0 = math.sin(theta0)
    theta = theta0 * u
    s0 = math.sin(theta0 - theta) / sin_t0
    s1 = math.sin(theta) / sin_t0
    return quat_normalize(s0 * a + s1 * b)


def quat_to_mat3(q: np.ndarray) -> np.ndarray:
    """Converts `[x, y, z, w]` unit quaternion to a 3x3 rotation matrix."""
    x, y, z, w = quat_normalize(q)
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    xw, yw, zw = x * w, y * w, z * w
    return np.array(
        [
            [1.0 - 2.0 * (yy + zz), 2.0 * (xy - zw), 2.0 * (xz + yw)],
            [2.0 * (xy + zw), 1.0 - 2.0 * (xx + zz), 2.0 * (yz - xw)],
            [2.0 * (xz - yw), 2.0 * (yz + xw), 1.0 - 2.0 * (xx + yy)],
        ],
        dtype=np.float64,
    )


def trs_to_mat4(t: np.ndarray, r: np.ndarray, s: np.ndarray) -> np.ndarray:
    M = np.eye(4, dtype=np.float64)
    M[:3, :3] = quat_to_mat3(r) * s[None, :]
    M[:3, 3] = t
    return M


def _unit3(v: np.ndarray, fallback: tuple[float, float, float] = (0.0, 1.0, 0.0)) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if n < 1e-6 or not np.isfinite(n):
        return np.array(fallback, dtype=np.float64)
    return v / n


# ==============================================================================
# GlbAnimationReader (Binary .glb + JSON .gltf)
# ==============================================================================


class GlbAnimationReader:
    """
    Pure-NumPy glTF 2.0 / GLB skeletal animation reader with full FK evaluation.
    Supports `.glb` (binary container) and `.gltf` (JSON + external `.bin` or data URI).
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.gltf: dict[str, Any] = {}
        self._buffers: list[bytes] = []
        self._load(self.path)

        self.nodes: list[dict[str, Any]] = list(self.gltf.get("nodes", []))
        self.node_names: list[str] = [
            str(n.get("name", f"node_{i}")) for i, n in enumerate(self.nodes)
        ]
        self.parents: dict[int, int] = {}
        for i, node in enumerate(self.nodes):
            for ch in node.get("children", []):
                self.parents[int(ch)] = i

        # Topological parent-before-child evaluation order
        self._topo_order: list[int] = self._compute_topo_order()
        self.bone_map: dict[str, int] = map_humanoid_bones(self.node_names)

        # Pre-index animations by name
        self.animations: list[dict[str, Any]] = list(self.gltf.get("animations", []))
        self._anim_by_name: dict[str, dict[str, Any]] = {}
        for idx, anim in enumerate(self.animations):
            aname = str(anim.get("name") or f"anim_{idx}")
            self._anim_by_name[aname] = anim

        self._accessor_cache: dict[int, np.ndarray] = {}

        # Compute rest pose & proper right-handed normalization matrix R_norm (det == +1)
        self.rest_positions, self.rest_rotations = self._eval_fk_state(self._default_node_transforms())
        self.norm_rot: np.ndarray = detect_coordinate_normalization(
            self._extract_mapped_joints(self.rest_positions)
        )

    def _load(self, path: Path) -> None:
        raw = path.read_bytes()
        if path.suffix.lower() == ".glb" or raw[:4] == _GLB_MAGIC:
            if len(raw) < 20:
                raise ValueError(f"Invalid GLB file (too short): {path}")
            magic, version, _total_len = struct.unpack_from("<4sII", raw, 0)
            if magic != _GLB_MAGIC or version != 2:
                raise ValueError(f"Unsupported GLB header in {path}: magic={magic!r}, v={version}")
            offset = 12
            bin_chunk: bytes = b""
            while offset + 8 <= len(raw):
                clen, ctype = struct.unpack_from("<I4s", raw, offset)
                cdata = raw[offset + 8 : offset + 8 + clen]
                offset += 8 + clen
                if ctype == _CHUNK_JSON:
                    self.gltf = json.loads(cdata.decode("utf-8"))
                elif ctype == _CHUNK_BIN:
                    bin_chunk = cdata
            if not self.gltf:
                raise ValueError(f"GLB missing JSON chunk: {path}")
            bufs = self.gltf.get("buffers", [])
            self._buffers = []
            for idx, bdef in enumerate(bufs):
                uri = bdef.get("uri")
                if uri is None and idx == 0:
                    self._buffers.append(bin_chunk)
                elif isinstance(uri, str):
                    self._buffers.append(self._load_uri(uri, path.parent))
                else:
                    self._buffers.append(bin_chunk)
            if not self._buffers and bin_chunk:
                self._buffers.append(bin_chunk)
        else:
            self.gltf = json.loads(raw.decode("utf-8"))
            self._buffers = [
                self._load_uri(str(bdef.get("uri", "")), path.parent)
                for bdef in self.gltf.get("buffers", [])
            ]

    @staticmethod
    def _load_uri(uri: str, base_dir: Path) -> bytes:
        if uri.startswith("data:"):
            _, b64 = uri.split(",", 1)
            return base64.b64decode(b64)
        return (base_dir / uri).read_bytes()

    def _compute_topo_order(self) -> list[int]:
        visited: set[int] = set()
        order: list[int] = []

        def visit(i: int) -> None:
            if i in visited:
                return
            p = self.parents.get(i)
            if p is not None and p not in visited:
                visit(p)
            visited.add(i)
            order.append(i)

        for idx in range(len(self.nodes)):
            visit(idx)
        return order

    def read_accessor(self, accessor_idx: int) -> np.ndarray:
        """Reads any glTF 2.0 accessor (all types, componentTypes, normalized, stride, sparse)."""
        if accessor_idx in self._accessor_cache:
            return self._accessor_cache[accessor_idx]

        acc = self.gltf["accessors"][accessor_idx]
        comp_type = int(acc["componentType"])
        if comp_type not in _COMPONENT_DTYPES:
            raise ValueError(f"Unsupported glTF componentType: {comp_type}")
        dt, norm_div = _COMPONENT_DTYPES[comp_type]
        acc_type = str(acc["type"])
        nc = _ACCESSOR_COMPONENTS[acc_type]
        count = int(acc["count"])
        normalized = bool(acc.get("normalized", False))

        if "bufferView" in acc:
            bv = self.gltf["bufferViews"][int(acc["bufferView"])]
            buf = self._buffers[int(bv["buffer"])]
            byte_off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
            stride = bv.get("byteStride")
            elem_bytes = nc * dt.itemsize
            if stride is None or int(stride) == elem_bytes:
                raw_arr = np.frombuffer(buf, dtype=dt, count=count * nc, offset=byte_off).reshape(count, nc)
                arr = raw_arr.astype(np.float64, copy=True)
            else:
                st = int(stride)
                arr = np.empty((count, nc), dtype=np.float64)
                for i in range(count):
                    arr[i] = np.frombuffer(buf, dtype=dt, count=nc, offset=byte_off + i * st)
        else:
            arr = np.zeros((count, nc), dtype=np.float64)

        if normalized and comp_type != 5126:
            arr = arr / norm_div
            if comp_type in (5120, 5122):
                arr = np.maximum(arr, -1.0)

        # Sparse overrides (glTF 2.0 §3.6.2.3)
        if "sparse" in acc:
            sp = acc["sparse"]
            sp_cnt = int(sp["count"])
            idx_def = sp["indices"]
            idx_bv = self.gltf["bufferViews"][int(idx_def["bufferView"])]
            idx_dt, _ = _COMPONENT_DTYPES[int(idx_def["componentType"])]
            idx_off = int(idx_bv.get("byteOffset", 0)) + int(idx_def.get("byteOffset", 0))
            sp_indices = np.frombuffer(
                self._buffers[int(idx_bv["buffer"])],
                dtype=idx_dt,
                count=sp_cnt,
                offset=idx_off,
            )
            val_def = sp["values"]
            val_bv = self.gltf["bufferViews"][int(val_def["bufferView"])]
            val_off = int(val_bv.get("byteOffset", 0)) + int(val_def.get("byteOffset", 0))
            sp_vals = np.frombuffer(
                self._buffers[int(val_bv["buffer"])],
                dtype=dt,
                count=sp_cnt * nc,
                offset=val_off,
            ).reshape(sp_cnt, nc).astype(np.float64)
            if normalized and comp_type != 5126:
                sp_vals = sp_vals / norm_div
                if comp_type in (5120, 5122):
                    sp_vals = np.maximum(sp_vals, -1.0)
            arr[sp_indices] = sp_vals

        if acc_type == "MAT4":
            # glTF stores column-major MAT4; transpose to row-major (N, 4, 4)
            arr = arr.reshape(count, 4, 4).transpose(0, 2, 1)
        elif acc_type == "SCALAR":
            arr = arr.reshape(count)

        self._accessor_cache[accessor_idx] = arr
        return arr

    def list_clips(self) -> list[str]:
        return list(self._anim_by_name.keys())

    def get_clip_duration(self, clip_name: str) -> float:
        anim = self._anim_by_name[clip_name]
        max_t = 0.0
        for ch in anim.get("channels", []):
            samp = anim["samplers"][int(ch["sampler"])]
            times = self.read_accessor(int(samp["input"]))
            if len(times) > 0:
                max_t = max(max_t, float(times[-1]))
        return max_t

    def _default_node_transforms(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for n in self.nodes:
            if "matrix" in n:
                mat = np.array(n["matrix"], dtype=np.float64).reshape(4, 4).T
                out.append({"matrix": mat})
            else:
                out.append(
                    {
                        "translation": np.array(n.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64),
                        "rotation": np.array(n.get("rotation", [0.0, 0.0, 0.0, 1.0]), dtype=np.float64),
                        "scale": np.array(n.get("scale", [1.0, 1.0, 1.0]), dtype=np.float64),
                    }
                )
        return out

    def _eval_fk_state(
        self, local_trs: list[dict[str, Any]]
    ) -> tuple[np.ndarray, np.ndarray]:
        """Parent-before-child Forward Kinematics returning world `(positions[N,3], rotations[N,3,3])`."""
        n = len(self.nodes)
        world_m = [np.eye(4, dtype=np.float64) for _ in range(n)]
        world_r = [np.eye(3, dtype=np.float64) for _ in range(n)]

        for idx in self._topo_order:
            st = local_trs[idx]
            if "matrix" in st:
                local_m = st["matrix"]
                # Orthonormalize upper 3x3 for rotation tracking
                u_svd, _, vt_svd = np.linalg.svd(local_m[:3, :3])
                local_r = u_svd @ vt_svd
            else:
                local_r = quat_to_mat3(st["rotation"])
                local_m = np.eye(4, dtype=np.float64)
                local_m[:3, :3] = local_r * st["scale"][None, :]
                local_m[:3, 3] = st["translation"]

            p = self.parents.get(idx)
            if p is not None:
                world_m[idx] = world_m[p] @ local_m
                world_r[idx] = world_r[p] @ local_r
            else:
                world_m[idx] = local_m
                world_r[idx] = local_r

        positions = np.array([m[:3, 3] for m in world_m], dtype=np.float64)
        rotations = np.array(world_r, dtype=np.float64)
        return positions, rotations

    def _sample_sampler(self, sampler: dict[str, Any], path: str, t: float) -> np.ndarray:
        times = self.read_accessor(int(sampler["input"]))
        vals = self.read_accessor(int(sampler["output"]))
        interp = str(sampler.get("interpolation", "LINEAR")).upper()

        n_keys = len(times)
        if n_keys == 0:
            return np.array([0.0, 0.0, 0.0, 1.0] if path == "rotation" else [0.0, 0.0, 0.0])

        is_cubic = interp == "CUBICSPLINE"
        if n_keys == 1 or t <= float(times[0]):
            v = vals[1] if is_cubic else vals[0]
            return quat_normalize(v) if path == "rotation" else v.copy()
        if t >= float(times[-1]):
            v = vals[(n_keys - 1) * 3 + 1] if is_cubic else vals[-1]
            return quat_normalize(v) if path == "rotation" else v.copy()

        k1 = int(np.searchsorted(times, t, side="right"))
        k1 = max(1, min(n_keys - 1, k1))
        k0 = k1 - 1
        t0, t1 = float(times[k0]), float(times[k1])
        dt = max(1e-9, t1 - t0)
        u = max(0.0, min(1.0, (t - t0) / dt))

        if interp == "STEP":
            v = vals[k0]
            return quat_normalize(v) if path == "rotation" else v.copy()

        if is_cubic:
            v0 = vals[k0 * 3 + 1]
            b0 = vals[k0 * 3 + 2]
            a1 = vals[k1 * 3 + 0]
            v1 = vals[k1 * 3 + 1]
            u2 = u * u
            u3 = u2 * u
            h00 = 2.0 * u3 - 3.0 * u2 + 1.0
            h10 = u3 - 2.0 * u2 + u
            h01 = -2.0 * u3 + 3.0 * u2
            h11 = u3 - u2
            out = h00 * v0 + dt * h10 * b0 + h01 * v1 + dt * h11 * a1
            return quat_normalize(out) if path == "rotation" else out

        # LINEAR
        v0, v1 = vals[k0], vals[k1]
        if path == "rotation":
            return quat_slerp(v0, v1, u)
        return (1.0 - u) * v0 + u * v1

    def _extract_mapped_joints(
        self, positions: np.ndarray, rotations: np.ndarray | None = None
    ) -> dict[str, np.ndarray]:
        out: dict[str, np.ndarray] = {}
        for jname, nidx in self.bone_map.items():
            out[jname] = positions[nidx].copy()
        if rotations is not None and "head" in self.bone_map:
            out["_head_rot"] = rotations[self.bone_map["head"]].copy()
        return out

    def sample_clip_joints(
        self,
        clip_name: str,
        *,
        n_frames: int = 4,
        is_loop: bool | None = None,
        sample_fracs: list[float] | None = None,
    ) -> tuple[dict[str, np.ndarray], list[dict[str, np.ndarray]], float]:
        """
        Samples `n_frames` normalized 3D humanoid joint poses for `clip_name`.
        Returns `(rest_joints_norm, frame_joints_norm_list, duration_sec)`.
        """
        anim = self._anim_by_name[clip_name]
        duration = self.get_clip_duration(clip_name)

        if sample_fracs is not None:
            fracs = list(sample_fracs)
        else:
            loop_flag = is_clip_loop(clip_name) if is_loop is None else bool(is_loop)
            if duration < 1e-4:
                fracs = [0.0] * n_frames
            elif loop_flag:
                fracs = [k / float(n_frames) for k in range(n_frames)]
            elif n_frames == 4:
                fracs = [0.06, 0.34, 0.66, 0.94]
            else:
                fracs = [0.04 + 0.92 * k / float(max(1, n_frames - 1)) for k in range(n_frames)]

        rest_raw = self._extract_mapped_joints(self.rest_positions, self.rest_rotations)
        rest_norm = apply_coord_rotation(rest_raw, self.norm_rot)

        # Also check if the clip has a T-Pose sibling for cleaner rest measurement (already rest_norm)
        frames_norm: list[dict[str, np.ndarray]] = []
        base_trs = self._default_node_transforms()

        for frac in fracs:
            t = frac * duration
            local_trs = [
                (
                    {"matrix": st["matrix"].copy()}
                    if "matrix" in st
                    else {
                        "translation": st["translation"].copy(),
                        "rotation": st["rotation"].copy(),
                        "scale": st["scale"].copy(),
                    }
                )
                for st in base_trs
            ]
            for ch in anim.get("channels", []):
                target = ch.get("target", {})
                if "node" not in target:
                    continue
                nidx = int(target["node"])
                path = str(target.get("path", ""))
                if path not in ("translation", "rotation", "scale"):
                    continue
                samp = anim["samplers"][int(ch["sampler"])]
                val = self._sample_sampler(samp, path, t)
                if "matrix" in local_trs[nidx]:
                    local_trs[nidx] = {
                        "translation": np.zeros(3, dtype=np.float64),
                        "rotation": np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64),
                        "scale": np.ones(3, dtype=np.float64),
                    }
                local_trs[nidx][path] = val

            pos, rot = self._eval_fk_state(local_trs)
            j_raw = self._extract_mapped_joints(pos, rot)
            frames_norm.append(apply_coord_rotation(j_raw, self.norm_rot))

        return rest_norm, frames_norm, duration


# ==============================================================================
# Coordinate Normalization (Proper Right-Handed Rotation, det == +1!)
# ==============================================================================


def is_clip_loop(clip_name: str) -> bool:
    low = clip_name.lower()
    if any(k in low for k in ("_enter", "_exit", "_start", "_land", "_down", "_standup", "_pose", "laytoidle")):
        return False
    return any(k in low for k in _LOOP_KEYWORDS)


def detect_coordinate_normalization(rest_joints: dict[str, np.ndarray]) -> np.ndarray:
    """
    Computes a proper right-handed 3x3 rotation matrix `R` (`det(R) == +1`, NEVER a reflection!)
    that orients any humanoid skeleton to PCC canonical local space:
      - `+Y` = UP (hips -> head)
      - `+Z` = FORWARD (ankle -> toes, and `(l_sh - r_sh) x (+Y)`)
      - `-X` = Character RIGHT (`COL_RIGHT`, bright silver)
      - `+X` = Character LEFT (`COL_LEFT`, deep slate)

    Specifically, if the source rig faces `-Z` (`toe_z < 0` and `r_sh.x > l_sh.x`), returns
    the exact 180° Y-rotation `diag(-1, 1, -1)` mapping `(x, y, z) -> (-x, y, -z)`.
    """
    R_up = np.eye(3, dtype=np.float64)

    # Step 1: Ensure +Y is UP (handles Z-up rigs without root rotation)
    hips = rest_joints.get("hips")
    if hips is None and "r_hip" in rest_joints and "l_hip" in rest_joints:
        hips = 0.5 * (rest_joints["r_hip"] + rest_joints["l_hip"])
    head = rest_joints.get("head", rest_joints.get("chest"))
    if hips is not None and head is not None:
        up_v = head - hips
        if abs(up_v[2]) > abs(up_v[1]) * 1.2 and abs(up_v[2]) > abs(up_v[0]) * 1.2:
            if up_v[2] > 0.0:
                # +Z is up -> rotate -90 deg around X: (x, y, z) -> (x, z, -y)
                R_up = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]], dtype=np.float64)
            else:
                # -Z is up -> rotate +90 deg around X: (x, y, z) -> (x, -z, y)
                R_up = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]], dtype=np.float64)
        elif up_v[1] < -1e-4 and abs(up_v[1]) >= abs(up_v[0]):
            # Upside-down -Y -> rotate 180 deg around X
            R_up = np.diag([1.0, -1.0, -1.0])

    # Transform rest joints by R_up
    rj = {k: (R_up @ v) for k, v in rest_joints.items() if not k.startswith("_")}

    # Step 2: Detect forward vector in XZ plane from shoulders AND toes
    fwd_accum = np.zeros(3, dtype=np.float64)

    r_sh = rj.get("r_shoulder", rj.get("r_hip"))
    l_sh = rj.get("l_shoulder", rj.get("l_hip"))
    if r_sh is not None and l_sh is not None:
        sh_left = l_sh - r_sh
        sh_left_xz = np.array([sh_left[0], 0.0, sh_left[2]], dtype=np.float64)
        if np.linalg.norm(sh_left_xz) > 1e-5:
            # Right-handed: (+X left) x (+Y up) = (+Z forward)
            fwd_sh = np.cross(sh_left_xz, np.array([0.0, 1.0, 0.0], dtype=np.float64))
            fwd_accum += _unit3(fwd_sh, (0.0, 0.0, 1.0)) * 1.0

    toe_fwd = np.zeros(3, dtype=np.float64)
    if "r_toe" in rj and "r_ankle" in rj:
        toe_fwd += rj["r_toe"] - rj["r_ankle"]
    if "l_toe" in rj and "l_ankle" in rj:
        toe_fwd += rj["l_toe"] - rj["l_ankle"]
    toe_xz = np.array([toe_fwd[0], 0.0, toe_fwd[2]], dtype=np.float64)
    if np.linalg.norm(toe_xz) > 1e-5:
        fwd_accum += _unit3(toe_xz, (0.0, 0.0, 1.0)) * 0.9

    R_yaw = np.eye(3, dtype=np.float64)
    if np.linalg.norm(fwd_accum) > 1e-5:
        fx, fz = float(fwd_accum[0]), float(fwd_accum[2])
        if abs(fz) >= abs(fx):
            if fz < 0.0:
                # Faces -Z -> exact proper 180 deg Y-rotation: (x, y, z) -> (-x, y, -z)
                R_yaw = np.diag([-1.0, 1.0, -1.0])
        else:
            if fx > 0.0:
                # Faces +X -> rotate +90 deg around Y: (x, y, z) -> (z, y, -x)? Wait:
                # Check: R @ (1, 0, 0) = (0, 0, 1), det = +1:
                # row0 = [0, 0, -1], row1 = [0, 1, 0], row2 = [1, 0, 0] -> det = +1!
                R_yaw = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float64)
            else:
                # Faces -X -> R @ (-1, 0, 0) = (0, 0, 1), det = +1:
                # row0 = [0, 0, 1], row1 = [0, 1, 0], row2 = [-1, 0, 0] -> det = +1!
                R_yaw = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]], dtype=np.float64)

    R = R_yaw @ R_up
    assert np.linalg.det(R) > 0.99, "Coordinate normalization must be a proper rotation (det=+1)"
    return R


def apply_coord_rotation(joints: dict[str, np.ndarray], R: np.ndarray) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for k, v in joints.items():
        if k == "_head_rot":
            out[k] = R @ v
        else:
            out[k] = R @ v
    return out


# ==============================================================================
# Anatomical Retargeting + Smart Auto-Fit Anti-Clip Pixel-Art Rendering
# ==============================================================================


def _retarget_frame_anatomy(
    frame_j: dict[str, np.ndarray],
    rest_j: dict[str, np.ndarray],
    cfg: dict[str, Any],
    clip_pelvis_xz_mean: np.ndarray,
    *,
    body_style: str = "neutral",
) -> dict[str, Any]:
    """
    Maps a single normalized 3D skeleton frame onto target archetype `cfg`'s exact
    anatomical bone lengths while preserving real 3D limb directions, spine lean/twist,
    and pelvis height variation.

    `body_style`: `"neutral"` (original mannequin silhouette, 100% unchanged) or
    `"feminine"` (graceful hourglass studio mannequin contour for photo poses & dance).
    """
    is_fem = body_style == "feminine"
    ankle_y0 = float(cfg["ankle_y0"])
    hip_y_rest = float(cfg["hip_y"])
    waist_y_rest = float(cfg["waist_y"])
    chest_y_rest = float(cfg["chest_y"])
    sh_y_rest = float(cfg["sh_y"])
    head_y_rest = float(cfg["head_y"])
    hip_x = float(cfg["hip_x"]) * (1.08 if is_fem else 1.0)
    sh_x = float(cfg["sh_x"]) * (0.72 if is_fem else 1.0)
    l_uarm = float(cfg["upper_arm"]) * (1.08 if is_fem else 1.0)
    l_farm = float(cfg["fore_arm"]) * (1.08 if is_fem else 1.0)
    toe_len = float(cfg["toe_len"]) * (0.86 if is_fem else 1.0)

    l_rest = max(4.0, hip_y_rest - ankle_y0)
    l_thigh = l_rest * (0.585 if is_fem else 0.535)
    l_shin = l_rest * (0.555 if is_fem else 0.495)
    l_waist = max(1.5, (waist_y_rest - hip_y_rest) * (1.08 if is_fem else 1.0))
    l_chest = max(2.0, (chest_y_rest - waist_y_rest) * (0.96 if is_fem else 1.0))
    l_sh_up = max(0.5, (sh_y_rest - chest_y_rest) * (0.88 if is_fem else 1.0))
    l_head = max(4.0, (head_y_rest - chest_y_rest) * (0.86 if is_fem else 1.0))
    body_scale = (head_y_rest - hip_y_rest) / (70.5 - 30.8)

    # Rest-pose source reference scale
    r_hip_rest = rest_j.get("r_hip", rest_j.get("hips", np.array([-0.15, 0.8, 0.0])))
    l_hip_rest = rest_j.get("l_hip", rest_j.get("hips", np.array([+0.15, 0.8, 0.0])))
    pelvis_rest = 0.5 * (r_hip_rest + l_hip_rest)
    r_ank_rest = rest_j.get("r_ankle", np.array([-0.15, 0.1, 0.0]))
    l_ank_rest = rest_j.get("l_ankle", np.array([+0.15, 0.1, 0.0]))
    src_ankle_y_rest = 0.5 * (float(r_ank_rest[1]) + float(l_ank_rest[1]))
    src_leg_h = max(0.05, float(pelvis_rest[1]) - src_ankle_y_rest)

    # Rest ankle->toe downward bias (to keep standing toes level with ankle floor)
    rest_toe_dy_bias = 0.0
    if "r_toe" in rest_j and "r_ankle" in rest_j:
        rt_u = _unit3(rest_j["r_toe"] - rest_j["r_ankle"], (0.0, 0.0, 1.0))
        if rt_u[1] < -0.15:
            rest_toe_dy_bias = -float(rt_u[1])

    # Helper to safely fetch a joint with fallback
    def _g(name: str, fallback: np.ndarray) -> np.ndarray:
        v = frame_j.get(name)
        if v is None or not np.all(np.isfinite(v)):
            return fallback
        return v

    s_hips = _g("hips", pelvis_rest)
    s_r_hip = _g("r_hip", s_hips + np.array([-0.15, 0.0, 0.0]))
    s_l_hip = _g("l_hip", s_hips + np.array([+0.15, 0.0, 0.0]))
    s_pelvis = 0.5 * (s_r_hip + s_l_hip)

    s_spine = _g("spine", s_pelvis + np.array([0.0, 0.15, 0.0]))
    s_chest = _g("chest", s_spine + np.array([0.0, 0.25, 0.0]))
    s_head = _g("head", s_chest + np.array([0.0, 0.25, 0.0]))

    # Stabilize horizontal pelvis translation to in-place sprite center
    # (preserve tiny subtle body shift up to 12% of leg length, strip giant root walk/dodge drift)
    dx_rel = float(s_pelvis[0] - clip_pelvis_xz_mean[0]) / src_leg_h * l_rest
    dz_rel = float(s_pelvis[2] - clip_pelvis_xz_mean[1]) / src_leg_h * l_rest
    max_shift = l_rest * 0.14
    px = max(-max_shift, min(max_shift, dx_rel * 0.35))
    pz = max(-max_shift, min(max_shift, dz_rel * 0.35))

    rel_h = (float(s_pelvis[1]) - src_ankle_y_rest) / src_leg_h
    pelvis_y = ankle_y0 + rel_h * l_rest
    pelvis = np.array([px, pelvis_y, pz], dtype=np.float64)

    # Spine chain
    d_waist = _unit3(s_spine - s_pelvis, (0.0, 1.0, 0.0))
    if np.linalg.norm(s_spine - s_pelvis) < 1e-4:
        d_waist = _unit3(s_chest - s_pelvis, (0.0, 1.0, 0.0))
    d_chest = _unit3(s_chest - s_spine, tuple(d_waist))
    d_head = _unit3(s_head - s_chest, tuple(d_chest))

    waist_c = pelvis + d_waist * l_waist
    chest_c = waist_c + d_chest * l_chest
    sh_center = chest_c + d_head * l_sh_up
    head_c = chest_c + d_head * l_head

    # Hip & shoulder lateral axes (pure unit directions -> immune to exploding skeleton bones!)
    d_hip_l = _unit3(s_l_hip - s_r_hip, (1.0, 0.0, 0.0))
    r_hip = pelvis - d_hip_l * hip_x
    l_hip = pelvis + d_hip_l * hip_x

    s_r_sh = _g("r_shoulder", s_chest - d_hip_l * 0.2)
    s_l_sh = _g("l_shoulder", s_chest + d_hip_l * 0.2)
    d_sh_l = _unit3(s_l_sh - s_r_sh, tuple(d_hip_l))
    r_sh = sh_center - d_sh_l * sh_x
    l_sh = sh_center + d_sh_l * sh_x

    # Torso forward facing vector for smart eye visibility
    chest_fwd = _unit3(np.cross(d_sh_l, d_head), (0.0, 0.0, 1.0))

    # Legs
    def _build_leg(side: str, hip_pt: np.ndarray, s_hip_pt: np.ndarray):
        s_knee = _g(f"{side}_knee", s_hip_pt + np.array([0.0, -0.3, 0.0]))
        s_ankle = _g(f"{side}_ankle", s_knee + np.array([0.0, -0.3, 0.0]))
        d_thigh = _unit3(s_knee - s_hip_pt, (0.0, -1.0, 0.0))
        d_shin = _unit3(s_ankle - s_knee, (0.0, -1.0, 0.0))
        knee_pt = hip_pt + d_thigh * l_thigh
        ankle_pt = knee_pt + d_shin * l_shin

        if f"{side}_toe" in frame_j:
            raw_foot = _unit3(frame_j[f"{side}_toe"] - s_ankle, tuple(chest_fwd))
            # Remove rest-pose downward toe-bone slant when leg is roughly upright
            if d_shin[1] < -0.45 and rest_toe_dy_bias > 0.0:
                lifted = raw_foot + np.array([0.0, rest_toe_dy_bias * 0.86, 0.0], dtype=np.float64)
                d_foot = _unit3(lifted, tuple(chest_fwd))
            else:
                d_foot = raw_foot
        else:
            d_foot = _unit3(np.array([chest_fwd[0], -0.08, chest_fwd[2]], dtype=np.float64), (0.0, 0.0, 1.0))
        toe_pt = ankle_pt + d_foot * toe_len
        return knee_pt, ankle_pt, toe_pt

    r_knee, r_ankle, r_toe = _build_leg("r", r_hip, s_r_hip)
    l_knee, l_ankle, l_toe = _build_leg("l", l_hip, s_l_hip)

    # Arms
    def _build_arm(side: str, sh_pt: np.ndarray, s_sh_pt: np.ndarray):
        s_el = _g(f"{side}_elbow", s_sh_pt + np.array([0.0, -0.25, 0.0]))
        s_ha = _g(f"{side}_hand", s_el + np.array([0.0, -0.25, 0.0]))
        d_uarm = _unit3(s_el - s_sh_pt, (0.0, -1.0, 0.0))
        d_farm = _unit3(s_ha - s_el, tuple(d_uarm))
        el_pt = sh_pt + d_uarm * l_uarm
        hand_pt = el_pt + d_farm * l_farm
        return el_pt, hand_pt

    r_el, r_hand = _build_arm("r", r_sh, s_r_sh)
    l_el, l_hand = _build_arm("l", l_sh, s_l_sh)

    # Neck & trapezius attachment along d_head (never detached!)
    trap_c = chest_c + d_head * (l_sh_up + 1.4 * body_scale)
    head_ry_eff = float(cfg["head_ry"]) * (0.72 if is_fem else 1.0)
    neck_c = head_c - d_head * max(1.8, head_ry_eff - 0.6 * body_scale)

    head_fwd = frame_j.get("_head_fwd")
    if head_fwd is None or not np.all(np.isfinite(head_fwd)) or np.linalg.norm(head_fwd) < 1e-4:
        head_fwd_u = chest_fwd
    else:
        head_fwd_u = _unit3(head_fwd, tuple(chest_fwd))

    return {
        "pelvis": pelvis,
        "waist_c": waist_c,
        "chest_c": chest_c,
        "sh_center": sh_center,
        "trap_c": trap_c,
        "neck_c": neck_c,
        "head_c": head_c,
        "r_hip": r_hip, "r_knee": r_knee, "r_ankle": r_ankle, "r_toe": r_toe,
        "l_hip": l_hip, "l_knee": l_knee, "l_ankle": l_ankle, "l_toe": l_toe,
        "r_sh": r_sh, "r_el": r_el, "r_hand": r_hand,
        "l_sh": l_sh, "l_el": l_el, "l_hand": l_hand,
        "d_waist": d_waist,
        "d_chest": d_chest,
        "d_head": d_head,
        "d_sh_l": d_sh_l,
        "d_hip_l": d_hip_l,
        "chest_fwd": chest_fwd,
        "head_fwd": head_fwd_u,
        "body_scale": body_scale,
    }


def _safe_cell_bounds(cfg: dict[str, Any], n_frames: int = 4) -> tuple[int, int, int, int]:
    """
    Computes the strict `(safe_x0, safe_x1, safe_y0, safe_y1)` bounding box inside a
    `cell x cell` frame such that:
      - `clipFrames == 0` (at least 2px margin from every cell edge)
      - `clampedSlots == 0` and `seamTouches == 0` when packed onto 1x4 (and 2x4 if n_frames==8)
        NB3 `#FF00FF` pose cards!
    """
    cell = int(cfg["cell"])
    margin = 2 if cell >= 48 else 1

    safe_x0 = margin
    safe_x1 = cell - 1 - margin
    safe_y0 = margin
    safe_y1 = cell - 1 - margin

    # Constrain to 1x4 card slot boundaries (exact inverse of pack_1x4_card)
    x_bounds = cfg["nb3_x_bounds"]
    centers = cfg["nb3_centers"]
    gw, gh = cfg["nb3_grid"]
    dy_1x4 = int(cfg["nb3_base_y"]) - int(cfg["foot_y"])
    slot_lo_1x4 = x_bounds[0] + 2  # +2px magenta safety inside slot
    slot_hi_1x4 = x_bounds[1] - 2
    cx0_1x4 = centers[0] - cell // 2
    safe_x0 = max(safe_x0, slot_lo_1x4 - cx0_1x4)
    safe_x1 = min(safe_x1, slot_hi_1x4 - 1 - cx0_1x4)
    safe_y0 = max(safe_y0, 2 - dy_1x4)
    safe_y1 = min(safe_y1, gh - 3 - dy_1x4)

    # If packing 8-frame 2x4 cards, also constrain to 2x4 slot boundaries
    if n_frames == 8 and cfg.get("nb3_grid_2x4") is not None:
        xb2 = cfg["nb3_x_bounds_2x4"]
        yb2 = cfg["nb3_y_bounds_2x4"]
        c2 = cfg["nb3_centers_2x4"]
        rby2 = cfg["nb3_row_base_y_2x4"]
        cx0_2 = c2[0] - cell // 2
        safe_x0 = max(safe_x0, xb2[0] + 2 - cx0_2)
        safe_x1 = min(safe_x1, xb2[1] - 3 - cx0_2)
        for r_f in range(2):
            dy_r = rby2[r_f] - int(cfg["foot_y"])
            safe_y0 = max(safe_y0, yb2[r_f] + 2 - dy_r)
            safe_y1 = min(safe_y1, yb2[r_f + 1] - 3 - dy_r)

    return int(safe_x0), int(safe_x1), int(safe_y0), int(safe_y1)


def _project_pose_bbox_2d(
    pose: dict[str, Any],
    cfg: dict[str, Any],
    yaw_rad: float,
    pitch_sin: float,
    scale: float = 1.0,
    *,
    body_style: str = "neutral",
) -> tuple[float, float, float, float]:
    """Computes approximate 2D projected `(min_x, max_x, min_y, max_y)` including part radii + 1px outline."""
    is_fem = body_style == "feminine"
    cell = int(cfg["cell"])
    cx = cell * 0.5
    foot_y = float(cfg["foot_y"])
    pcos = math.sqrt(max(0.0, 1.0 - pitch_sin * pitch_sin))

    ankle_r = float(cfg.get("ankle_r", cfg["foot_r"])) * (0.66 if is_fem else 1.0)
    head_r = max(float(cfg["head_rx"]), float(cfg["head_ry"]), float(cfg["head_rz"])) * (0.86 if is_fem else 1.0)
    chest_r = max(float(cfg["chest_rx"]), float(cfg["chest_ry"]), float(cfg["chest_rz"])) * (0.86 if is_fem else 1.0)
    waist_r = max(float(cfg["waist_rx"]), float(cfg["waist_ry"]), float(cfg["waist_rz"])) * (0.96 if is_fem else 1.0)
    leg_ra = float(cfg["leg_ra"]) * (0.94 if is_fem else 1.0)
    leg_rb = float(cfg["leg_rb"]) * (0.74 if is_fem else 1.0)
    foot_r = float(cfg["foot_r"]) * (0.70 if is_fem else 1.0)
    arm_ra = float(cfg["arm_ra"]) * (0.72 if is_fem else 1.0)
    arm_rb = float(cfg["arm_rb"]) * (0.66 if is_fem else 1.0)
    hand_r = float(cfg["hand_r"]) * (0.62 if is_fem else 1.0)

    parts: list[tuple[np.ndarray, float]] = [
        (pose["head_c"], head_r),
        (pose["chest_c"], chest_r),
        (pose["waist_c"], waist_r),
        (pose["pelvis"], waist_r),
        (pose["r_hip"], leg_ra),
        (pose["r_knee"], leg_rb),
        (pose["r_ankle"], ankle_r),
        (pose["r_toe"], foot_r),
        (pose["l_hip"], leg_ra),
        (pose["l_knee"], leg_rb),
        (pose["l_ankle"], ankle_r),
        (pose["l_toe"], foot_r),
        (pose["r_sh"], arm_ra),
        (pose["r_el"], arm_rb),
        (pose["r_hand"], hand_r),
        (pose["l_sh"], arm_ra),
        (pose["l_el"], arm_rb),
        (pose["l_hand"], hand_r),
    ]

    min_x, max_x = 1e9, -1e9
    min_y, max_y = 1e9, -1e9
    pad = 1.5  # 1px outer outline + raster rounding margin
    for pt, r in parts:
        p = pt * scale
        rs = r * scale + pad
        wx, wy, wz = local_to_world(float(p[0]), float(p[1]), float(p[2]), yaw_rad)
        sx = cx + wx
        sy = foot_y - wy * pcos + wz * pitch_sin
        min_x = min(min_x, sx - rs)
        max_x = max(max_x, sx + rs)
        min_y = min(min_y, sy - rs)
        max_y = max(max_y, sy + rs)

    return min_x, max_x, min_y, max_y


def _render_retargeted_pose(
    pose: dict[str, Any],
    cfg: dict[str, Any],
    dir_code_num: int,
    yaw_deg: float,
    pitch_sin: float,
    *,
    scale: float = 1.0,
    shift_sx: float = 0.0,
    shift_sy: float = 0.0,
    clip_eye_mode: str = "open",
    body_style: str = "neutral",
) -> Image.Image:
    """Rasterizes one retargeted anatomical 3D pose onto `PixelZCanvas` with optional scale, 2D shift & body style."""
    yaw_rad = math.radians(yaw_deg)
    cv = PixelZCanvas(int(cfg["cell"]), float(cfg["foot_y"]) + shift_sy, pitch_sin)
    cv.cx = cv.w * 0.5 + shift_sx
    s = float(scale)

    def _p(key: str) -> Vec3:
        v = pose[key] * s
        return (float(v[0]), float(v[1]), float(v[2]))

    def _pt(v: np.ndarray) -> Vec3:
        vs = v * s
        return (float(vs[0]), float(vs[1]), float(vs[2]))

    if body_style == "feminine":
        bs = float(pose["body_scale"])
        d_head = pose["d_head"]
        d_waist = pose["d_waist"]
        d_sh_l = pose["d_sh_l"]
        d_hip_l = pose["d_hip_l"]
        chest_fwd = pose["chest_fwd"]
        head_fwd = pose["head_fwd"]

        c_rx = float(cfg["chest_rx"]) * 0.70
        c_ry = float(cfg["chest_ry"]) * 0.80
        c_rz = float(cfg["chest_rz"]) * 0.72
        w_rx = float(cfg["waist_rx"])
        w_ry = float(cfg["waist_ry"])
        w_rz = float(cfg["waist_rz"])

        # Sleek upper ribcage + delicate collarbone bridge
        cv.draw_ellipsoid(
            _p("chest_c"),
            c_rx * s, c_ry * s, c_rz * s,
            yaw_rad, PID_CHEST, COL_RIGHT,
        )
        sh_bridge_rx = float(cfg["sh_x"]) * 0.68
        cv.draw_ellipsoid(
            _p("sh_center"),
            sh_bridge_rx * s, 2.2 * bs * s, c_rz * 0.70 * s,
            yaw_rad, PID_CHEST, COL_RIGHT, z_bias=0.02,
        )

        # Subtle anatomical bust contour in solid semantic COL_RIGHT (same PID_CHEST -> zero harsh creases)
        bust_base = pose["chest_c"] + chest_fwd * (c_rz * 0.50) - d_head * (c_ry * 0.08)
        for sign in (-1.0, +1.0):
            bc = bust_base + d_sh_l * (sign * c_rx * 0.36)
            cv.draw_ellipsoid(
                _pt(bc),
                c_rx * 0.42 * s, c_ry * 0.38 * s, c_rz * 0.50 * s,
                yaw_rad, PID_CHEST, COL_RIGHT, z_bias=0.03,
            )

        # Cinched narrow hourglass waist
        cv.draw_ellipsoid(
            _p("waist_c"),
            w_rx * 0.50 * s, w_ry * 0.92 * s, w_rz * 0.60 * s,
            yaw_rad, PID_WAIST, COL_MID, z_bias=0.05,
        )

        # Sculpted curved pelvis & feminine hip flare
        cv.draw_ellipsoid(
            _p("pelvis"),
            w_rx * 0.96 * s, w_ry * 0.94 * s, w_rz * 0.90 * s,
            yaw_rad, PID_WAIST, COL_MID, z_bias=0.07,
        )
        hip_flare_off = float(cfg["hip_x"]) * 0.66
        for sign in (-1.0, +1.0):
            hc = pose["pelvis"] + d_hip_l * (sign * hip_flare_off) - d_waist * (w_ry * 0.24)
            cv.draw_ellipsoid(
                _pt(hc),
                w_rx * 0.56 * s, w_ry * 0.80 * s, w_rz * 0.74 * s,
                yaw_rad, PID_WAIST, COL_MID, z_bias=0.06,
            )

        # Slender sculpted neck (works cleanly on both oakhaven_96 and studio_64)
        fem_neck_r = max(1.9 * bs, float(cfg["neck_r"]) * 0.62)
        cv.draw_capsule(
            _p("sh_center"),
            _p("neck_c"),
            fem_neck_r * 1.02 * s,
            fem_neck_r * 0.84 * s,
            yaw_rad, PID_NECK, COL_RIGHT, z_bias=0.08, steps=8,
        )

        # Graceful faceless anatomical oval head (editorial mannequin ~4.5-head proportion!)
        h_rx = float(cfg["head_rx"]) * 0.64
        h_ry = float(cfg["head_ry"]) * 0.72
        h_rz = float(cfg["head_rz"]) * 0.66
        head_c = _p("head_c")
        cv.draw_ellipsoid(
            head_c,
            h_rx * s, h_ry * s, h_rz * s,
            yaw_rad, PID_HEAD, COL_MID, z_bias=0.45,
        )
        jaw_c = pose["head_c"] - d_head * (h_ry * 0.28) + head_fwd * (h_rz * 0.22)
        cv.draw_ellipsoid(
            _pt(jaw_c),
            h_rx * 0.52 * s, h_ry * 0.50 * s, h_rz * 0.54 * s,
            yaw_rad, PID_HEAD, COL_MID, z_bias=0.46,
        )

        # Graceful tapered legs (curvy upper thigh -> slender knee -> delicate ankle & foot)
        leg_ra = float(cfg["leg_ra"]) * 0.96 * s
        leg_rb = float(cfg["leg_rb"]) * 0.72 * s
        ankle_r = float(cfg.get("ankle_r", cfg["foot_r"])) * 0.62 * s
        foot_r = float(cfg["foot_r"]) * 0.64 * s

        cv.draw_capsule(_p("r_hip"), _p("r_knee"), leg_ra, leg_rb, yaw_rad, PID_R_LEG, COL_RIGHT)
        cv.draw_capsule(_p("r_knee"), _p("r_ankle"), leg_rb, ankle_r, yaw_rad, PID_R_LEG, COL_RIGHT)
        cv.draw_capsule(_p("r_ankle"), _p("r_toe"), foot_r, foot_r * 0.72, yaw_rad, PID_R_LEG, COL_RIGHT)

        cv.draw_capsule(_p("l_hip"), _p("l_knee"), leg_ra, leg_rb, yaw_rad, PID_L_LEG, COL_LEFT)
        cv.draw_capsule(_p("l_knee"), _p("l_ankle"), leg_rb, ankle_r, yaw_rad, PID_L_LEG, COL_LEFT)
        cv.draw_capsule(_p("l_ankle"), _p("l_toe"), foot_r, foot_r * 0.72, yaw_rad, PID_L_LEG, COL_LEFT)

        # Slender tapered arms
        arm_ra = float(cfg["arm_ra"]) * 0.68 * s
        arm_rb = float(cfg["arm_rb"]) * 0.62 * s
        hand_r = float(cfg["hand_r"]) * 0.58 * s

        cv.draw_capsule(_p("r_sh"), _p("r_el"), arm_ra, arm_rb, yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.18)
        cv.draw_capsule(_p("r_el"), _p("r_hand"), arm_rb, hand_r, yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.22)

        cv.draw_capsule(_p("l_sh"), _p("l_el"), arm_ra, arm_rb, yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.18)
        cv.draw_capsule(_p("l_el"), _p("l_hand"), arm_rb, hand_r, yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.22)

        # Faceless studio mannequin by default for feminine body style
        return cv.finalize_pixel_art(dir_code_num, head_c, yaw_rad, cfg, eye_mode="none")

    # --- Default "neutral" mannequin silhouette (100% unchanged!) ---
    # Torso
    cv.draw_ellipsoid(
        _p("chest_c"),
        float(cfg["chest_rx"]) * s,
        float(cfg["chest_ry"]) * s,
        float(cfg["chest_rz"]) * s,
        yaw_rad, PID_CHEST, COL_RIGHT,
    )
    cv.draw_ellipsoid(
        _p("waist_c"),
        float(cfg["waist_rx"]) * s,
        float(cfg["waist_ry"]) * s,
        float(cfg["waist_rz"]) * s,
        yaw_rad, PID_WAIST, COL_MID, z_bias=0.06,
    )

    # Seamless neck & trapezius attachment when neck_r > 0 (e.g. oakhaven_96, heroic_128)
    neck_r = float(cfg["neck_r"])
    if neck_r > 0.0:
        bs = float(pose["body_scale"])
        cv.draw_ellipsoid(
            _p("trap_c"),
            float(cfg["chest_rx"]) * 0.85 * s,
            3.3 * bs * s,
            float(cfg["chest_rz"]) * 0.82 * s,
            yaw_rad, PID_CHEST, COL_RIGHT, z_bias=0.04,
        )
        cv.draw_capsule(
            _p("trap_c"),
            _p("neck_c"),
            neck_r * 1.12 * s,
            neck_r * 0.96 * s,
            yaw_rad, PID_NECK, COL_RIGHT, z_bias=0.08, steps=8,
        )

    # Head
    head_c = _p("head_c")
    cv.draw_ellipsoid(
        head_c,
        float(cfg["head_rx"]) * s,
        float(cfg["head_ry"]) * s,
        float(cfg["head_rz"]) * s,
        yaw_rad, PID_HEAD, COL_MID, z_bias=0.45,
    )

    # Legs (RIGHT = bright silver COL_RIGHT, LEFT = deep slate COL_LEFT)
    ankle_r = float(cfg.get("ankle_r", cfg["foot_r"])) * s
    leg_ra = float(cfg["leg_ra"]) * s
    leg_rb = float(cfg["leg_rb"]) * s
    foot_r = float(cfg["foot_r"]) * s

    cv.draw_capsule(_p("r_hip"), _p("r_knee"), leg_ra, leg_rb, yaw_rad, PID_R_LEG, COL_RIGHT)
    cv.draw_capsule(_p("r_knee"), _p("r_ankle"), leg_rb, ankle_r, yaw_rad, PID_R_LEG, COL_RIGHT)
    cv.draw_capsule(_p("r_ankle"), _p("r_toe"), foot_r, foot_r * 0.88, yaw_rad, PID_R_LEG, COL_RIGHT)

    cv.draw_capsule(_p("l_hip"), _p("l_knee"), leg_ra, leg_rb, yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(_p("l_knee"), _p("l_ankle"), leg_rb, ankle_r, yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(_p("l_ankle"), _p("l_toe"), foot_r, foot_r * 0.88, yaw_rad, PID_L_LEG, COL_LEFT)

    # Arms
    arm_ra = float(cfg["arm_ra"]) * s
    arm_rb = float(cfg["arm_rb"]) * s
    hand_r = float(cfg["hand_r"]) * s

    cv.draw_capsule(_p("r_sh"), _p("r_el"), arm_ra, arm_rb, yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.18)
    cv.draw_capsule(_p("r_el"), _p("r_hand"), arm_rb, hand_r, yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.22)

    cv.draw_capsule(_p("l_sh"), _p("l_el"), arm_ra, arm_rb, yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.18)
    cv.draw_capsule(_p("l_el"), _p("l_hand"), arm_rb, hand_r, yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.22)

    # Smart 3D face/eye visibility check
    eye_mode = clip_eye_mode
    if dir_code_num in (3, 4, 5):
        eye_mode = "none"
    else:
        d_head = pose["d_head"]
        chest_fwd = pose["chest_fwd"]
        # Suppress eyes if head pitches downward > 45 deg or flips upside-down (e.g. Roll, Crawl)
        if float(d_head[1]) < 0.62:
            eye_mode = "none"
        else:
            # Suppress eyes if the animated torso spins away from camera (e.g. 360 Spin Attack)
            cam_local = np.array([-math.sin(yaw_rad), 0.0, math.cos(yaw_rad)], dtype=np.float64)
            fwd_xz = np.array([float(chest_fwd[0]), 0.0, float(chest_fwd[2])], dtype=np.float64)
            if np.linalg.norm(fwd_xz) > 1e-4:
                fwd_xz /= np.linalg.norm(fwd_xz)
                if float(np.dot(fwd_xz, cam_local)) < 0.15:
                    eye_mode = "none"

    return cv.finalize_pixel_art(dir_code_num, head_c, yaw_rad, cfg, eye_mode=eye_mode)


def _classify_clip_grounding(
    poses: list[dict[str, Any]],
    cfg: dict[str, Any],
    clip_name: str,
) -> tuple[bool, float]:
    """
    Decides whether a clip is grounded-standing (`is_grounded=True`) or horizontal/floating
    (`is_grounded=False`, e.g., Swim, Lie, Death, Crawl, Roll, Push_Ups, Sit_Ups, Slide),
    and returns `(is_grounded, clip_min_foot_y)`.
    """
    low = clip_name.lower()
    force_float = any(
        k in low
        for k in ("swim", "lie_", "laytoidle", "death", "crawl", "push_up", "sit_up", "roll", "slide", "spawn_ground", "spawn_air")
    )

    ankle_y0 = float(cfg["ankle_y0"])
    foot_ys: list[float] = []
    min_head_dy = 1e9
    for p in poses:
        fy = min(float(p["r_ankle"][1]), float(p["l_ankle"][1]), float(p["r_toe"][1]), float(p["l_toe"][1]))
        foot_ys.append(fy)
        min_head_dy = min(min_head_dy, float(p["head_c"][1] - p["pelvis"][1]))

    min_fy = min(foot_ys)
    max_fy = max(foot_ys)

    if force_float or min_head_dy < 0.35 * (float(cfg["head_y"]) - float(cfg["hip_y"])):
        return False, min_fy
    # Extreme underground/airborne offsets (e.g. submerged or floating way off floor)
    if min_fy < ankle_y0 - float(cfg["hip_y"]) * 0.55 or min_fy > ankle_y0 + float(cfg["hip_y"]) * 0.85:
        return False, min_fy
    return True, min_fy


def retarget_skeleton_frames(
    rest_joints: dict[str, np.ndarray],
    frame_joints_list: list[dict[str, np.ndarray]],
    archetype: str,
    *,
    dir_code_num: int = 1,
    yaw_deg: float = 45.0,
    pitch_sin: float = ISO_PITCH_SIN,
    clip_name: str = "",
    eye_mode: str | None = None,
    n_frames_card: int | None = None,
    body_style: str = "neutral",
) -> list[Image.Image]:
    """
    Retargets normalized 3D skeleton frames onto `archetype` and renders crisp pixel-art frames
    with automatic anti-clip bounds fitting (`clipFrames == 0`, `clampedSlots == 0`, `seamTouches == 0`).
    """
    if archetype not in ARCHETYPES:
        raise ValueError(f"Unknown archetype {archetype!r}; choose from {list(ARCHETYPES.keys())}")
    if body_style not in ("neutral", "feminine"):
        raise ValueError(f"Unknown body_style {body_style!r}; expected 'neutral' or 'feminine'")
    cfg = ARCHETYPES[archetype]
    cell = int(cfg["cell"])
    n_card = n_frames_card if n_frames_card is not None else len(frame_joints_list)
    safe_x0, safe_x1, safe_y0, safe_y1 = _safe_cell_bounds(cfg, n_frames=n_card)
    safe_w = float(safe_x1 - safe_x0 + 1)
    safe_h = float(safe_y1 - safe_y0 + 1)
    safe_cx = 0.5 * (safe_x0 + safe_x1)
    safe_cy = 0.5 * (safe_y0 + safe_y1)

    if eye_mode is None:
        low = clip_name.lower()
        clip_eye_mode = "closed" if any(k in low for k in _CLOSED_EYE_KEYWORDS) else "open"
    else:
        clip_eye_mode = eye_mode

    # Compute mean horizontal pelvis position across clip for in-place centering
    pelvis_xzs: list[np.ndarray] = []
    for fj in frame_joints_list:
        if "r_hip" in fj and "l_hip" in fj:
            p = 0.5 * (fj["r_hip"] + fj["l_hip"])
        elif "hips" in fj:
            p = fj["hips"]
        else:
            p = np.zeros(3, dtype=np.float64)
        pelvis_xzs.append(np.array([p[0], p[2]], dtype=np.float64))
    clip_pelvis_xz_mean = np.mean(pelvis_xzs, axis=0) if pelvis_xzs else np.zeros(2, dtype=np.float64)

    poses = [
        _retarget_frame_anatomy(fj, rest_joints, cfg, clip_pelvis_xz_mean, body_style=body_style)
        for fj in frame_joints_list
    ]

    is_grounded, clip_min_foot_y = _classify_clip_grounding(poses, cfg, clip_name)
    ankle_y0 = float(cfg["ankle_y0"])

    # Ground standing/walking/combat clips cleanly so lowest planted foot sits on ankle_y0
    if is_grounded:
        ground_dy = ankle_y0 - clip_min_foot_y
        # Only pull up/down if feet drifted noticeably off ankle_y0 (preserve true jump apex!)
        if abs(ground_dy) > 0.2:
            for p in poses:
                for k, v in p.items():
                    if isinstance(v, np.ndarray) and v.shape == (3,) and k not in (
                        "d_waist", "d_chest", "d_head", "d_sh_l", "d_hip_l", "chest_fwd", "head_fwd"
                    ):
                        p[k] = v + np.array([0.0, ground_dy, 0.0], dtype=np.float64)

    # Measure clip-wide projected 2D envelope at scale=1.0
    yaw_rad = math.radians(yaw_deg)
    bboxes = [_project_pose_bbox_2d(p, cfg, yaw_rad, pitch_sin, scale=1.0, body_style=body_style) for p in poses]
    clip_min_x = min(b[0] for b in bboxes)
    clip_max_x = max(b[1] for b in bboxes)
    clip_min_y = min(b[2] for b in bboxes)
    clip_max_y = max(b[3] for b in bboxes)
    max_frame_w = max(b[1] - b[0] for b in bboxes)
    max_frame_h = max(b[3] - b[2] for b in bboxes)

    # Determine clip-consistent scale (ONLY shrink gently when a pose exceeds safe slot bounds!)
    scale = 1.0
    if max_frame_w > safe_w - 1.0:
        scale = min(scale, (safe_w - 1.5) / max_frame_w)
    if max_frame_h > safe_h - 1.0:
        scale = min(scale, (safe_h - 1.5) / max_frame_h)
    scale = max(0.55, min(1.0, scale))

    # Re-evaluate projected 2D envelope at chosen scale
    bboxes_s = [_project_pose_bbox_2d(p, cfg, yaw_rad, pitch_sin, scale=scale, body_style=body_style) for p in poses]
    clip_min_x_s = min(b[0] for b in bboxes_s)
    clip_max_x_s = max(b[1] for b in bboxes_s)
    clip_min_y_s = min(b[2] for b in bboxes_s)
    clip_max_y_s = max(b[3] for b in bboxes_s)

    # Clip-wide horizontal shift (keeps inter-frame motion smooth while centering inside cell)
    clip_shift_x = safe_cx - 0.5 * (clip_min_x_s + clip_max_x_s)
    if not is_grounded:
        # Center horizontal/swimming/lying/rolling poses slightly below vertical center (cozy bed feel)
        target_cy = safe_cy + safe_h * 0.06
        clip_shift_y = target_cy - 0.5 * (clip_min_y_s + clip_max_y_s)
    else:
        # Keep feet on ground plane; nudge vertically ONLY if top or bottom would breach safe_y0/safe_y1
        clip_shift_y = 0.0
        if clip_max_y_s > safe_y1:
            clip_shift_y = safe_y1 - clip_max_y_s
        if clip_min_y_s + clip_shift_y < safe_y0:
            clip_shift_y = safe_y0 - clip_min_y_s

    rendered: list[Image.Image] = []
    for idx, pose in enumerate(poses):
        bx0, bx1, by0, by1 = bboxes_s[idx]
        # Per-frame nudge ONLY if an individual extreme frame exceeds safe bounds even after clip shift
        fx_shift = clip_shift_x
        if bx0 + fx_shift < safe_x0:
            fx_shift = safe_x0 - bx0
        elif bx1 + fx_shift > safe_x1:
            fx_shift = safe_x1 - bx1

        fy_shift = clip_shift_y
        if by0 + fy_shift < safe_y0:
            fy_shift = safe_y0 - by0
        elif by1 + fy_shift > safe_y1:
            fy_shift = safe_y1 - by1

        cur_scale = scale
        im = _render_retargeted_pose(
            pose, cfg, dir_code_num, yaw_deg, pitch_sin,
            scale=cur_scale, shift_sx=fx_shift, shift_sy=fy_shift,
            clip_eye_mode=clip_eye_mode, body_style=body_style,
        )

        # Deterministic post-rasterization guarantee: 0 clipFrames, 0 clampedSlots, 0 seamTouches!
        for _attempt in range(5):
            arr = np.array(im)
            ys, xs = np.where(arr[..., 3] > 0)
            if len(ys) == 0:
                break
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            if x0 >= safe_x0 and x1 <= safe_x1 and y0 >= safe_y0 and y1 <= safe_y1:
                break
            fw = x1 - x0 + 1
            fh = y1 - y0 + 1
            if fw > safe_w or fh > safe_h:
                shrink = min((safe_w - 2.0) / max(1.0, float(fw)), (safe_h - 2.0) / max(1.0, float(fh)), 0.92)
                cur_scale = max(0.45, cur_scale * shrink)
                b_new = _project_pose_bbox_2d(pose, cfg, yaw_rad, pitch_sin, scale=cur_scale, body_style=body_style)
                fx_shift = safe_cx - 0.5 * (b_new[0] + b_new[1])
                fy_shift = (safe_cy if not is_grounded else 0.0) - (0.5 * (b_new[2] + b_new[3]) if not is_grounded else 0.0)
                if b_new[3] + fy_shift > safe_y1:
                    fy_shift = safe_y1 - b_new[3]
                if b_new[2] + fy_shift < safe_y0:
                    fy_shift = safe_y0 - b_new[2]
                im = _render_retargeted_pose(
                    pose, cfg, dir_code_num, yaw_deg, pitch_sin,
                    scale=cur_scale, shift_sx=fx_shift, shift_sy=fy_shift,
                    clip_eye_mode=clip_eye_mode, body_style=body_style,
                )
            else:
                # Pure pixel-exact translation inside safe box (preserves exact crisp pixels!)
                dx = 0
                dy = 0
                if x0 < safe_x0:
                    dx = safe_x0 - x0
                elif x1 > safe_x1:
                    dx = safe_x1 - x1
                if y0 < safe_y0:
                    dy = safe_y0 - y0
                elif y1 > safe_y1:
                    dy = safe_y1 - y1
                shifted = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
                crop = im.crop((x0, y0, x1 + 1, y1 + 1))
                shifted.paste(crop, (x0 + dx, y0 + dy))
                im = shifted
                break

        rendered.append(im)

    return rendered


def save_compact_indexed_png(path: Path) -> None:
    """Losslessly re-saves an RGB PNG as an indexed palette `P`-mode PNG when <= 256 unique colors."""
    rgb = np.array(Image.open(path).convert("RGB"))
    codes = (
        (rgb[..., 0].astype(np.uint32) << 16)
        | (rgb[..., 1].astype(np.uint32) << 8)
        | rgb[..., 2].astype(np.uint32)
    )
    uniq, inv = np.unique(codes, return_inverse=True)
    if len(uniq) <= 256:
        idx_im = Image.fromarray(inv.reshape(rgb.shape[:2]).astype(np.uint8), mode="P")
        pal: list[int] = []
        for c in uniq:
            pal.extend([int((c >> 16) & 0xFF), int((c >> 8) & 0xFF), int(c & 0xFF)])
        pal.extend([0] * (768 - len(pal)))
        idx_im.putpalette(pal)
        idx_im.save(path, optimize=True)
    else:
        Image.fromarray(rgb, mode="RGB").save(path, optimize=True)


def export_retargeted_action(
    rest_joints: dict[str, np.ndarray],
    frame_joints_list: list[dict[str, np.ndarray]],
    archetype: str,
    action_id: str,
    out_dir: str | Path,
    *,
    dirs: int = 2,
    n_frames: int = 4,
    clip_name: str = "",
    eye_mode: str | None = None,
    pitch_sin: float = ISO_PITCH_SIN,
    body_style: str = "neutral",
) -> dict[str, Any]:
    """
    Renders and saves a full retargeted action skeleton strip + `#FF00FF` NB3 ref2 card(s)
    (1x4 for `n_frames=4`, or 2x4 for `n_frames=8` when supported by the archetype).
    """
    if dirs not in (2, 4):
        raise ValueError(f"dirs must be 2 or 4, got {dirs}")
    if n_frames not in (4, 8):
        raise ValueError(f"n_frames must be 4 or 8, got {n_frames}")

    cfg = ARCHETYPES[archetype]
    cell = int(cfg["cell"])
    out_root = Path(out_dir)
    card_dir = out_root / "cards"
    out_root.mkdir(parents=True, exist_ok=True)
    card_dir.mkdir(parents=True, exist_ok=True)

    se_frames = retarget_skeleton_frames(
        rest_joints,
        frame_joints_list[:n_frames],
        archetype,
        dir_code_num=1,
        yaw_deg=45.0,
        pitch_sin=pitch_sin,
        clip_name=clip_name or action_id,
        eye_mode=eye_mode,
        n_frames_card=n_frames,
        body_style=body_style,
    )
    sw_frames = [fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in se_frames]
    rows_frames: list[list[Image.Image]] = [se_frames, sw_frames]

    ne_frames: list[Image.Image] | None = None
    if dirs == 4:
        ne_frames = retarget_skeleton_frames(
            rest_joints,
            frame_joints_list[:n_frames],
            archetype,
            dir_code_num=3,
            yaw_deg=135.0,
            pitch_sin=pitch_sin,
            clip_name=clip_name or action_id,
            eye_mode=eye_mode,
            n_frames_card=n_frames,
            body_style=body_style,
        )
        nw_frames = [fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in ne_frames]
        rows_frames.extend([ne_frames, nw_frames])

    skel = Image.new("RGBA", (cell * n_frames, cell * len(rows_frames)), (0, 0, 0, 0))
    for r_i, row in enumerate(rows_frames):
        for f_i, fr in enumerate(row):
            skel.paste(fr, (f_i * cell, r_i * cell))

    skel_path = out_root / f"{action_id}_skeleton.png"
    skel.save(skel_path, optimize=True)
    stats = measure_sheet_stats(skel, cell)

    def _pack(frames: list[Image.Image], suffix: str) -> dict[str, Any]:
        if n_frames == 8 and cfg.get("nb3_grid_2x4") is not None:
            p = card_dir / f"ref2_{action_id}_{suffix}_2x4.png"
            meta = pack_2x4_card(frames, cfg, p)
        else:
            p = card_dir / f"ref2_{action_id}_{suffix}.png"
            meta = pack_1x4_card(frames[:4], cfg, p)
        save_compact_indexed_png(p)
        return meta

    m_se = _pack(se_frames, "SE")
    clamped = int(m_se["clampedSlots"])
    seams = int(m_se["seamTouches"])
    cards_built = 1

    card_ne_path: str | None = None
    if ne_frames is not None:
        m_ne = _pack(ne_frames, "NE")
        clamped += int(m_ne["clampedSlots"])
        seams += int(m_ne["seamTouches"])
        cards_built += 1
        card_ne_path = m_ne["path"]

    return {
        "id": action_id,
        "archetype": archetype,
        "cell": cell,
        "frames": n_frames,
        "dirs": dirs,
        "bodyStyle": body_style,
        "skeletonPath": str(skel_path),
        "ref2CardSEPath": m_se["path"],
        "ref2CardNEPath": card_ne_path,
        "stats": stats,
        "clampedSlots": clamped,
        "seamTouches": seams,
        "cardsBuilt": cards_built,
    }


TURNTABLE_4_ANGLES: tuple[tuple[int, str, float], ...] = (
    (0, "S", 0.0),
    (1, "SE", 45.0),
    (2, "E", 90.0),
    (3, "NE", 135.0),
)


def render_turntable_pose_frames(
    rest_joints: dict[str, np.ndarray],
    pose_joints: dict[str, np.ndarray],
    archetype: str,
    *,
    pitch_sin: float = ISO_PITCH_SIN,
    body_style: str = "feminine",
    height_mode: str = "stand",
    eye_mode: str = "none",
) -> list[Image.Image]:
    """
    Renders a single 3D pose from 4 canonical studio turnaround angles:
      Slot 0: Front (`S`, yaw 0 deg)
      Slot 1: 3/4 Front (`SE`, yaw +45 deg)
      Slot 2: Side Profile (`E`, yaw +90 deg)
      Slot 3: 3/4 Back (`NE`, yaw +135 deg)
    Uses ONE uniform scale across all 4 angles so proportions never jump on turntable rotation,
    places lowest contact point cleanly on the floor plane, and guarantees 0 clips / 0 clamps / 0 seams.
    """
    if archetype not in ARCHETYPES:
        raise ValueError(f"Unknown archetype {archetype!r}")
    cfg = ARCHETYPES[archetype]
    cell = int(cfg["cell"])
    safe_x0, safe_x1, safe_y0, safe_y1 = _safe_cell_bounds(cfg, n_frames=4)
    safe_w = float(safe_x1 - safe_x0 + 1)
    safe_h = float(safe_y1 - safe_y0 + 1)
    safe_cx = 0.5 * (safe_x0 + safe_x1)
    safe_cy = 0.5 * (safe_y0 + safe_y1)

    # Center horizontally on pelvis
    if "r_hip" in pose_joints and "l_hip" in pose_joints:
        pelv_src = 0.5 * (pose_joints["r_hip"] + pose_joints["l_hip"])
    else:
        pelv_src = pose_joints.get("hips", np.zeros(3, dtype=np.float64))
    pelvis_xz = np.array([pelv_src[0], pelv_src[2]], dtype=np.float64)

    pose = _retarget_frame_anatomy(pose_joints, rest_joints, cfg, pelvis_xz, body_style=body_style)

    # Ground exact lowest body contact point cleanly on the floor plane (`ankle_y0`)
    contact_keys = (
        "r_ankle", "l_ankle", "r_toe", "l_toe",
        "r_knee", "l_knee", "pelvis", "r_hip", "l_hip",
        "r_hand", "l_hand", "r_el", "l_el", "chest_c", "head_c",
    )
    min_y = min(float(pose[k][1]) for k in contact_keys)
    ankle_y0 = float(cfg["ankle_y0"])
    ground_dy = ankle_y0 - min_y
    if abs(ground_dy) > 1e-4:
        for k, v in pose.items():
            if isinstance(v, np.ndarray) and v.shape == (3,) and k not in (
                "d_waist", "d_chest", "d_head", "d_sh_l", "d_hip_l", "chest_fwd", "head_fwd"
            ):
                pose[k] = v + np.array([0.0, ground_dy, 0.0], dtype=np.float64)

    # Re-center XZ around 3D body midpoint so wide lying/split poses pivot cleanly around center
    xs_3d = [float(pose[k][0]) for k in contact_keys]
    zs_3d = [float(pose[k][2]) for k in contact_keys]
    mid_x = 0.5 * (min(xs_3d) + max(xs_3d))
    mid_z = 0.5 * (min(zs_3d) + max(zs_3d))
    for k, v in pose.items():
        if isinstance(v, np.ndarray) and v.shape == (3,) and k not in (
            "d_waist", "d_chest", "d_head", "d_sh_l", "d_hip_l", "chest_fwd", "head_fwd"
        ):
            pose[k] = v - np.array([mid_x, 0.0, mid_z], dtype=np.float64)

    # Measure 2D envelope across all 4 turnaround angles to find one crisp uniform scale
    bboxes = [
        _project_pose_bbox_2d(pose, cfg, math.radians(yaw), pitch_sin, scale=1.0, body_style=body_style)
        for _, _, yaw in TURNTABLE_4_ANGLES
    ]
    max_w = max(b[1] - b[0] for b in bboxes)
    max_h = max(b[3] - b[2] for b in bboxes)

    scale = 1.0
    if max_w > safe_w - 1.5:
        scale = min(scale, (safe_w - 2.0) / max_w)
    if max_h > safe_h - 1.5:
        scale = min(scale, (safe_h - 2.0) / max_h)
    scale = max(0.46, min(1.0, scale))

    bboxes_s = [
        _project_pose_bbox_2d(pose, cfg, math.radians(yaw), pitch_sin, scale=scale, body_style=body_style)
        for _, _, yaw in TURNTABLE_4_ANGLES
    ]
    all_min_y = min(b[2] for b in bboxes_s)
    all_max_y = max(b[3] for b in bboxes_s)

    is_low_floor = height_mode in ("lie", "sit", "crouch")
    if is_low_floor:
        # Rest cleanly in lower-middle of cell so floor poses sit naturally on the ground plane
        target_bottom = safe_y1 - max(2.0, safe_h * 0.08)
        base_shift_y = target_bottom - all_max_y
        if all_min_y + base_shift_y < safe_y0:
            base_shift_y = safe_cy - 0.5 * (all_min_y + all_max_y)
    else:
        base_shift_y = 0.0
        if all_max_y > safe_y1:
            base_shift_y = safe_y1 - all_max_y
        if all_min_y + base_shift_y < safe_y0:
            base_shift_y = safe_y0 - all_min_y

    frames: list[Image.Image] = []
    for idx, (dnum, _dcode, yaw) in enumerate(TURNTABLE_4_ANGLES):
        bx0, bx1, by0, by1 = bboxes_s[idx]
        fx_shift = safe_cx - 0.5 * (bx0 + bx1)
        fy_shift = base_shift_y
        if by0 + fy_shift < safe_y0:
            fy_shift = safe_y0 - by0
        elif by1 + fy_shift > safe_y1:
            fy_shift = safe_y1 - by1

        cur_scale = scale
        im = _render_retargeted_pose(
            pose, cfg, dnum, yaw, pitch_sin,
            scale=cur_scale, shift_sx=fx_shift, shift_sy=fy_shift,
            clip_eye_mode=eye_mode, body_style=body_style,
        )

        # Deterministic post-rasterization zero-clip / zero-clamp guard
        for _attempt in range(5):
            arr = np.array(im)
            ys, xs = np.where(arr[..., 3] > 0)
            if len(ys) == 0:
                break
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            if x0 >= safe_x0 and x1 <= safe_x1 and y0 >= safe_y0 and y1 <= safe_y1:
                break
            fw = x1 - x0 + 1
            fh = y1 - y0 + 1
            if fw > safe_w or fh > safe_h:
                shrink = min((safe_w - 2.0) / max(1.0, float(fw)), (safe_h - 2.0) / max(1.0, float(fh)), 0.92)
                cur_scale = max(0.38, cur_scale * shrink)
                bn = _project_pose_bbox_2d(pose, cfg, math.radians(yaw), pitch_sin, scale=cur_scale, body_style=body_style)
                fx_shift = safe_cx - 0.5 * (bn[0] + bn[1])
                fy_shift = safe_cy - 0.5 * (bn[2] + bn[3])
                im = _render_retargeted_pose(
                    pose, cfg, dnum, yaw, pitch_sin,
                    scale=cur_scale, shift_sx=fx_shift, shift_sy=fy_shift,
                    clip_eye_mode=eye_mode, body_style=body_style,
                )
            else:
                dx = (safe_x0 - x0) if x0 < safe_x0 else ((safe_x1 - x1) if x1 > safe_x1 else 0)
                dy = (safe_y0 - y0) if y0 < safe_y0 else ((safe_y1 - y1) if y1 > safe_y1 else 0)
                shifted = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
                shifted.paste(im.crop((x0, y0, x1 + 1, y1 + 1)), (x0 + dx, y0 + dy))
                im = shifted
                break

        frames.append(im)

    return frames


def export_turntable_pose(
    rest_joints: dict[str, np.ndarray],
    pose_joints: dict[str, np.ndarray],
    archetype: str,
    action_id: str,
    out_dir: str | Path,
    *,
    body_style: str = "feminine",
    height_mode: str = "stand",
    pitch_sin: float = ISO_PITCH_SIN,
) -> dict[str, Any]:
    """
    Exports a 4-angle studio turntable photo pose (`S / SE / E / NE`):
      - `<action_id>_skeleton.png`: `(cell*4, cell*2)` (Row 0: S/SE/E/NE, Row 1: mirrored)
      - `cards/ref2_<action_id>_SE.png`: indexed `P`-mode `#FF00FF` NB3 turnaround card
    """
    cfg = ARCHETYPES[archetype]
    cell = int(cfg["cell"])
    out_root = Path(out_dir)
    card_dir = out_root / "cards"
    out_root.mkdir(parents=True, exist_ok=True)
    card_dir.mkdir(parents=True, exist_ok=True)

    turn_frames = render_turntable_pose_frames(
        rest_joints,
        pose_joints,
        archetype,
        pitch_sin=pitch_sin,
        body_style=body_style,
        height_mode=height_mode,
    )
    mirror_frames = [fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in turn_frames]

    skel = Image.new("RGBA", (cell * 4, cell * 2), (0, 0, 0, 0))
    for r_i, row in enumerate((turn_frames, mirror_frames)):
        for f_i, fr in enumerate(row):
            skel.paste(fr, (f_i * cell, r_i * cell))

    skel_path = out_root / f"{action_id}_skeleton.png"
    skel.save(skel_path, optimize=True)
    stats = measure_sheet_stats(skel, cell)

    card_path = card_dir / f"ref2_{action_id}_SE.png"
    meta = pack_1x4_card(turn_frames, cfg, card_path)
    save_compact_indexed_png(card_path)

    return {
        "id": action_id,
        "archetype": archetype,
        "cell": cell,
        "frames": 4,
        "dirs": 2,
        "bodyStyle": body_style,
        "slotLayout": "turntable_4",
        "slotAngles": ["S", "SE", "E", "NE"],
        "skeletonPath": str(skel_path),
        "ref2CardSEPath": meta["path"],
        "ref2CardNEPath": None,
        "stats": stats,
        "clampedSlots": int(meta["clampedSlots"]),
        "seamTouches": int(meta["seamTouches"]),
        "cardsBuilt": 1,
    }


def import_glb_clips(
    glb_path: str | Path,
    archetype: str,
    out_dir: str | Path,
    *,
    clip: str = "all",
    n_frames: int = 4,
    dirs: int = 2,
    skip_tpose: bool = True,
) -> list[dict[str, Any]]:
    """High-level helper powering `pcc import-glb`."""
    reader = GlbAnimationReader(glb_path)
    all_clips = reader.list_clips()
    if clip.lower() == "all":
        target_clips = [
            c for c in all_clips
            if not (skip_tpose and ("t-pose" in c.lower() or "tpose" in c.lower()))
        ]
    else:
        if clip not in all_clips:
            # Allow suffix match without Rig_Medium| prefix
            matches = [c for c in all_clips if c.split("|")[-1] == clip]
            if not matches:
                raise ValueError(f"Clip {clip!r} not found in {glb_path}; available: {all_clips}")
            target_clips = [matches[0]]
        else:
            target_clips = [clip]

    reports: list[dict[str, Any]] = []
    for cname in target_clips:
        clean_id = re.sub(r"[^a-z0-9_]+", "_", cname.split("|")[-1].lower()).strip("_")
        rest_j, frames_j, dur = reader.sample_clip_joints(cname, n_frames=n_frames)
        rep = export_retargeted_action(
            rest_j,
            frames_j,
            archetype,
            clean_id,
            out_dir,
            dirs=dirs,
            n_frames=n_frames,
            clip_name=cname,
        )
        rep["sourceClip"] = cname
        rep["durationSec"] = round(dur, 4)
        reports.append(rep)
    return reports
