"""
Offline Unit & Integration Tests for GLB/glTF & BVH Skeletal Retargeting + CC0 Library.
=======================================================================================
Runs 100% offline using synthetic in-memory `.glb`, `.gltf`, and `.bvh` fixtures plus
full catalog & zero-defect audit verification on `mannequins/`.
"""

from __future__ import annotations

import base64
import json
import math
import re
import struct
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pixel_character_craft.cli import main as cli_main
from pixel_character_craft.importers import (
    ALL_CATEGORIES,
    BvhAnimationReader,
    CANONICAL_CATEGORIES,
    GlbAnimationReader,
    MEDIAPIPE_REST_JOINTS,
    convert_mediapipe_world_to_joints,
    detect_coordinate_normalization,
    export_retargeted_action,
    export_turntable_pose,
    import_bvh_clip,
    import_glb_clips,
    map_humanoid_bones,
    quat_slerp,
    retarget_skeleton_frames,
    sample_cmu_active_frames,
)
from pixel_character_craft.specs import ACTION_SPECS, COL_LEFT, COL_RIGHT

REPO_ROOT = Path(__file__).resolve().parent.parent
MAN_ROOT = REPO_ROOT / "mannequins"


# ==============================================================================
# Synthetic glTF / GLB / BVH Builders (100% Offline, Zero External Files)
# ==============================================================================


def _build_synthetic_humanoid_gltf(
    *,
    facing_sign: float = 1.0,
    interpolation: str = "LINEAR",
    use_normalized_short: bool = False,
) -> tuple[dict, bytes]:
    """
    Constructs a valid glTF 2.0 humanoid rig facing `+Z` (facing_sign=+1) or `-Z`
    (facing_sign=-1, rotated 180 deg around Y) with an animated right-arm raise.
    """
    s = float(facing_sign)
    # Parent-child node offsets in rig space (if facing -Z, rotate all offsets 180 deg around Y)
    # Nodes:
    #  0: hips, 1: spine, 2: chest, 3: head,
    #  4: upperarm.r, 5: lowerarm.r, 6: hand.r,
    #  7: upperarm.l, 8: lowerarm.l, 9: hand.l,
    # 10: upperleg.r, 11: lowerleg.r, 12: foot.r, 13: toes.r,
    # 14: upperleg.l, 15: lowerleg.l, 16: foot.l, 17: toes.l
    nodes = [
        {"name": "hips", "translation": [0.0, 0.90, 0.0], "children": [1, 10, 14]},
        {"name": "spine", "translation": [0.0, 0.18, 0.0], "children": [2]},
        {"name": "chest", "translation": [0.0, 0.28, 0.0], "children": [3, 4, 7]},
        {"name": "head", "translation": [0.0, 0.28, 0.0]},
        # Right arm at x = -0.20*s (so -X when facing +Z, +X when facing -Z)
        {"name": "upperarm.r", "translation": [-0.20 * s, 0.08, 0.0], "children": [5]},
        {"name": "lowerarm.r", "translation": [0.0, -0.28, 0.0], "children": [6]},
        {"name": "hand.r", "translation": [0.0, -0.26, 0.0]},
        # Left arm at x = +0.20*s
        {"name": "upperarm.l", "translation": [0.20 * s, 0.08, 0.0], "children": [8]},
        {"name": "lowerarm.l", "translation": [0.0, -0.28, 0.0], "children": [9]},
        {"name": "hand.l", "translation": [0.0, -0.26, 0.0]},
        # Right leg
        {"name": "upperleg.r", "translation": [-0.10 * s, -0.02, 0.0], "children": [11]},
        {"name": "lowerleg.r", "translation": [0.0, -0.40, 0.0], "children": [12]},
        {"name": "foot.r", "translation": [0.0, -0.38, 0.0], "children": [13]},
        {"name": "toes.r", "translation": [0.0, -0.04, 0.14 * s]},
        # Left leg
        {"name": "upperleg.l", "translation": [0.10 * s, -0.02, 0.0], "children": [15]},
        {"name": "lowerleg.l", "translation": [0.0, -0.40, 0.0], "children": [16]},
        {"name": "foot.l", "translation": [0.0, -0.38, 0.0], "children": [17]},
        {"name": "toes.l", "translation": [0.0, -0.04, 0.14 * s]},
    ]

    # Animate right upper arm swinging forward toward the character's facing direction (+Z*s)
    # Rotation around X by -angle*s lifts a -Y hanging arm toward +Z*s!
    # Check: rot_x(theta) on (0, -1, 0) = (0, -cos(theta), -sin(theta)).
    # For theta = -90 deg: (0, 0, +1) (+Z!). For s = -1, theta = +90 deg: (0, 0, -1) (-Z!).
    times = np.array([0.0, 0.5, 1.0], dtype=np.float32)

    def _qx(deg: float) -> list[float]:
        r = math.radians(deg) * 0.5
        return [math.sin(r), 0.0, 0.0, math.cos(r)]

    if interpolation == "CUBICSPLINE":
        # Pack [in_tan, value, out_tan] for each of the 3 keyframes
        q0 = _qx(-10.0 * s)
        q1 = _qx(-95.0 * s)
        q2 = _qx(-35.0 * s)
        z0 = [0.0, 0.0, 0.0, 0.0]
        rots = np.array([z0, q0, z0, z0, q1, z0, z0, q2, z0], dtype=np.float32)
    else:
        rots = np.array([_qx(-10.0 * s), _qx(-95.0 * s), _qx(-35.0 * s)], dtype=np.float32)

    # Also animate hips subtle vertical bob
    hips_t = np.array(
        [[0.0, 0.90, 0.0], [0.0, 0.96, 0.0], [0.0, 0.90, 0.0]], dtype=np.float32
    )
    if interpolation == "CUBICSPLINE":
        z3 = [0.0, 0.0, 0.0]
        hips_t = np.array(
            [z3, [0.0, 0.90, 0.0], z3, z3, [0.0, 0.96, 0.0], z3, z3, [0.0, 0.90, 0.0], z3],
            dtype=np.float32,
        )

    buf = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []

    def _add_acc(arr: np.ndarray, acc_type: str, comp_type: int = 5126, normalized: bool = False) -> int:
        while len(buf) % 4 != 0:
            buf.append(0)
        off = len(buf)
        raw = arr.tobytes()
        buf.extend(raw)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": off, "byteLength": len(raw)})
        acc_idx = len(accessors)
        acc = {
            "bufferView": bv_idx,
            "componentType": comp_type,
            "count": int(arr.shape[0]),
            "type": acc_type,
        }
        if normalized:
            acc["normalized"] = True
        accessors.append(acc)
        return acc_idx

    t_acc = _add_acc(times, "SCALAR")
    if use_normalized_short:
        rots_i16 = np.clip(np.round(rots * 32767.0), -32767, 32767).astype("<i2")
        r_acc = _add_acc(rots_i16, "VEC4", comp_type=5122, normalized=True)
    else:
        r_acc = _add_acc(rots, "VEC4")
    p_acc = _add_acc(hips_t, "VEC3")

    gltf = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": nodes,
        "buffers": [{"byteLength": len(buf)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "animations": [
            {
                "name": "Wave_Right_Arm",
                "samplers": [
                    {"input": t_acc, "output": r_acc, "interpolation": interpolation},
                    {"input": t_acc, "output": p_acc, "interpolation": interpolation},
                ],
                "channels": [
                    {"sampler": 0, "target": {"node": 4, "path": "rotation"}},
                    {"sampler": 1, "target": {"node": 0, "path": "translation"}},
                ],
            }
        ],
    }
    return gltf, bytes(buf)


def _write_glb(path: Path, gltf: dict, bin_data: bytes) -> Path:
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    bin_padded = bin_data + (b"\x00" * ((4 - len(bin_data) % 4) % 4))
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_padded)
    header = struct.pack("<4sII", b"glTF", 2, total_len)
    c_json = struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes
    c_bin = struct.pack("<I4s", len(bin_padded), b"BIN\x00") + bin_padded
    path.write_bytes(header + c_json + c_bin)
    return path


def _write_synthetic_bvh(path: Path, *, facing_sign: float = 1.0) -> Path:
    s = float(facing_sign)
    bvh_text = f"""HIERARCHY
ROOT Hips
{{
  OFFSET 0.0 90.0 0.0
  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation
  JOINT Spine
  {{
    OFFSET 0.0 18.0 0.0
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT Chest
    {{
      OFFSET 0.0 28.0 0.0
      CHANNELS 3 Zrotation Xrotation Yrotation
      JOINT Head
      {{
        OFFSET 0.0 28.0 0.0
        CHANNELS 3 Zrotation Xrotation Yrotation
        End Site
        {{
          OFFSET 0.0 16.0 0.0
        }}
      }}
      JOINT RightArm
      {{
        OFFSET {-20.0 * s:.1f} 8.0 0.0
        CHANNELS 3 Zrotation Xrotation Yrotation
        JOINT RightForeArm
        {{
          OFFSET 0.0 -28.0 0.0
          CHANNELS 3 Zrotation Xrotation Yrotation
          JOINT RightHand
          {{
            OFFSET 0.0 -26.0 0.0
            CHANNELS 3 Zrotation Xrotation Yrotation
            End Site
            {{
              OFFSET 0.0 -8.0 0.0
            }}
          }}
        }}
      }}
      JOINT LeftArm
      {{
        OFFSET {20.0 * s:.1f} 8.0 0.0
        CHANNELS 3 Zrotation Xrotation Yrotation
        JOINT LeftForeArm
        {{
          OFFSET 0.0 -28.0 0.0
          CHANNELS 3 Zrotation Xrotation Yrotation
          JOINT LeftHand
          {{
            OFFSET 0.0 -26.0 0.0
            CHANNELS 3 Zrotation Xrotation Yrotation
            End Site
            {{
              OFFSET 0.0 -8.0 0.0
            }}
          }}
        }}
      }}
    }}
  }}
  JOINT RightUpLeg
  {{
    OFFSET {-10.0 * s:.1f} -2.0 0.0
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT RightLeg
    {{
      OFFSET 0.0 -40.0 0.0
      CHANNELS 3 Zrotation Xrotation Yrotation
      JOINT RightFoot
      {{
        OFFSET 0.0 -38.0 0.0
        CHANNELS 3 Zrotation Xrotation Yrotation
        End Site
        {{
          OFFSET 0.0 -4.0 {14.0 * s:.1f}
        }}
      }}
    }}
  }}
  JOINT LeftUpLeg
  {{
    OFFSET {10.0 * s:.1f} -2.0 0.0
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT LeftLeg
    {{
      OFFSET 0.0 -40.0 0.0
      CHANNELS 3 Zrotation Xrotation Yrotation
      JOINT LeftFoot
      {{
        OFFSET 0.0 -38.0 0.0
        CHANNELS 3 Zrotation Xrotation Yrotation
        End Site
        {{
          OFFSET 0.0 -4.0 {14.0 * s:.1f}
        }}
      }}
    }}
  }}
}}
MOTION
Frames: 4
Frame Time: 0.100000
0 0 0  0 0 0   0 0 0   0 0 0   0 0 0   0 {-15.0 * s:.1f} 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0
0 3 0  0 0 0   0 0 0   0 5 0   0 0 0   0 {-70.0 * s:.1f} 0   0 {-25.0 * s:.1f} 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0
0 5 0  0 0 0   0 0 0   0 8 0   0 0 0   0 {-110.0 * s:.1f} 0  0 {-35.0 * s:.1f} 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0
0 1 0  0 0 0   0 0 0   0 2 0   0 0 0   0 {-30.0 * s:.1f} 0   0 {-10.0 * s:.1f} 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0   0 0 0
"""
    path.write_text(bvh_text, encoding="utf-8")
    return path


# ==============================================================================
# Unit Tests: GLB/glTF Parsing, Interpolation, Bone Mapping, Axis Normalization
# ==============================================================================


@pytest.mark.parametrize("interp", ["LINEAR", "STEP", "CUBICSPLINE"])
@pytest.mark.parametrize("norm_i16", [False, True])
def test_glb_reader_fk_and_interpolations(tmp_path: Path, interp: str, norm_i16: bool) -> None:
    gltf, bin_data = _build_synthetic_humanoid_gltf(
        facing_sign=1.0, interpolation=interp, use_normalized_short=norm_i16
    )
    glb_path = _write_glb(tmp_path / f"rig_{interp}_{norm_i16}.glb", gltf, bin_data)
    reader = GlbAnimationReader(glb_path)

    assert reader.list_clips() == ["Wave_Right_Arm"]
    assert reader.get_clip_duration("Wave_Right_Arm") == pytest.approx(1.0, abs=1e-4)
    assert len(reader.bone_map) == 18

    rest_j, frames_j, dur = reader.sample_clip_joints("Wave_Right_Arm", n_frames=4)
    assert dur == pytest.approx(1.0, abs=1e-4)
    assert len(frames_j) == 4
    # At t=0.66 (frames_j[2]), all interpolation modes (LINEAR, STEP, CUBICSPLINE) reflect the peak raise at t=0.5
    assert frames_j[2]["r_hand"][2] > frames_j[2]["r_shoulder"][2] + 0.35
    if interp == "STEP":
        # STEP holds keyframe 0 (-10 deg) strictly until t=0.5, so frames_j[1] (t=0.34) equals frames_j[0] (t=0.06)
        assert np.allclose(frames_j[1]["r_hand"], frames_j[0]["r_hand"], atol=1e-4)
    else:
        # LINEAR & CUBICSPLINE smoothly interpolate forward by t=0.34
        assert frames_j[1]["r_hand"][2] > frames_j[0]["r_hand"][2] + 0.15


def test_gltf_json_data_uri_loading(tmp_path: Path) -> None:
    gltf, bin_data = _build_synthetic_humanoid_gltf(facing_sign=1.0)
    b64 = base64.b64encode(bin_data).decode("ascii")
    gltf["buffers"][0]["uri"] = f"data:application/octet-stream;base64,{b64}"
    gltf_path = tmp_path / "embedded.gltf"
    gltf_path.write_text(json.dumps(gltf), encoding="utf-8")

    reader = GlbAnimationReader(gltf_path)
    assert reader.list_clips() == ["Wave_Right_Arm"]
    rest_j, frames_j, _ = reader.sample_clip_joints("Wave_Right_Arm", n_frames=4)
    frs = retarget_skeleton_frames(rest_j, frames_j, "oakhaven_96", clip_name="Wave_Right_Arm")
    assert len(frs) == 4
    assert all(im.size == (96, 96) for im in frs)


def test_universal_bone_aliases_all_ecosystems() -> None:
    rigs = {
        "mixamo": [
            "mixamorig:Hips", "mixamorig:Spine", "mixamorig:Spine2", "mixamorig:Neck", "mixamorig:Head",
            "mixamorig:RightShoulder", "mixamorig:RightArm", "mixamorig:RightForeArm", "mixamorig:RightHand",
            "mixamorig:LeftShoulder", "mixamorig:LeftArm", "mixamorig:LeftForeArm", "mixamorig:LeftHand",
            "mixamorig:RightUpLeg", "mixamorig:RightLeg", "mixamorig:RightFoot", "mixamorig:RightToeBase",
            "mixamorig:LeftUpLeg", "mixamorig:LeftLeg", "mixamorig:LeftFoot", "mixamorig:LeftToeBase",
        ],
        "vrm_unity": [
            "J_Bip_C_Hips", "J_Bip_C_Spine", "J_Bip_C_UpperChest", "J_Bip_C_Neck", "J_Bip_C_Head",
            "J_Bip_R_UpperArm", "J_Bip_R_LowerArm", "J_Bip_R_Hand",
            "J_Bip_L_UpperArm", "J_Bip_L_LowerArm", "J_Bip_L_Hand",
            "J_Bip_R_UpperLeg", "J_Bip_R_LowerLeg", "J_Bip_R_Foot", "J_Bip_R_ToeBase",
            "J_Bip_L_UpperLeg", "J_Bip_L_LowerLeg", "J_Bip_L_Foot", "J_Bip_L_ToeBase",
        ],
        "quaternius": [
            "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head",
            "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
            "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
            "thigh_r", "calf_r", "foot_r", "ball_r",
            "thigh_l", "calf_l", "foot_l", "ball_l",
        ],
    }
    required = {
        "hips", "spine", "chest", "head",
        "r_shoulder", "r_elbow", "r_hand",
        "l_shoulder", "l_elbow", "l_hand",
        "r_hip", "r_knee", "r_ankle", "r_toe",
        "l_hip", "l_knee", "l_ankle", "l_toe",
    }
    for name, nodes in rigs.items():
        bm = map_humanoid_bones(nodes)
        assert required.issubset(bm.keys()), f"{name} missing {required - set(bm.keys())}"
        # Clavicle must NEVER steal r_shoulder / l_shoulder
        assert "clavicle" not in nodes[bm["r_shoulder"]].lower()
        assert "shoulder" not in nodes[bm["r_shoulder"]].lower()


def test_right_handed_axis_normalization_neg_z_matches_pos_z_pixel_exact(tmp_path: Path) -> None:
    """
    A rig facing `-Z` (r_sh.x > l_sh.x, toe.z < ankle.z) MUST be rotated 180 deg around Y
    `(x, y, z) -> (-x, y, -z)` (det == +1, NOT mirrored!), producing BIT-EXACT identical SE
    pixels to a `+Z`-facing rig, with bright silver RIGHT arm & deep slate LEFT arm!
    """
    g_pos, b_pos = _build_synthetic_humanoid_gltf(facing_sign=+1.0)
    g_neg, b_neg = _build_synthetic_humanoid_gltf(facing_sign=-1.0)
    r_pos = GlbAnimationReader(_write_glb(tmp_path / "pos_z.glb", g_pos, b_pos))
    r_neg = GlbAnimationReader(_write_glb(tmp_path / "neg_z.glb", g_neg, b_neg))

    assert np.allclose(r_pos.norm_rot, np.eye(3))
    assert np.allclose(r_neg.norm_rot, np.diag([-1.0, 1.0, -1.0]))
    assert np.linalg.det(r_neg.norm_rot) == pytest.approx(1.0)

    rp, fp, _ = r_pos.sample_clip_joints("Wave_Right_Arm", n_frames=4)
    rn, fn, _ = r_neg.sample_clip_joints("Wave_Right_Arm", n_frames=4)

    # Normalized right shoulder is strictly -X, left shoulder strictly +X, toes strictly +Z
    for rest in (rp, rn):
        assert rest["r_shoulder"][0] < 0.0
        assert rest["l_shoulder"][0] > 0.0
        assert rest["r_toe"][2] > rest["r_ankle"][2]

    im_pos = retarget_skeleton_frames(rp, fp, "oakhaven_96", dir_code_num=1, yaw_deg=45.0)
    im_neg = retarget_skeleton_frames(rn, fn, "oakhaven_96", dir_code_num=1, yaw_deg=45.0)

    for k in range(4):
        a_pos = np.array(im_pos[k])
        a_neg = np.array(im_neg[k])
        assert np.array_equal(a_pos, a_neg), f"Frame {k} differed between +Z and -Z normalized rigs!"

        # Confirm BOTH bright silver right-limb pixels and deep slate left-limb pixels exist
        has_silver = np.any(np.all(a_neg == np.array(COL_RIGHT, dtype=np.uint8), axis=-1))
        has_slate = np.any(np.all(a_neg == np.array(COL_LEFT, dtype=np.uint8), axis=-1))
        assert has_silver and has_slate


def test_quat_slerp_shortest_arc_antipodal() -> None:
    q0 = np.array([0.0, 0.0, 0.0, 1.0])
    q1 = np.array([0.0, 0.0, 0.0, -1.0])  # antipodal representation of same identity rotation
    mid = quat_slerp(q0, q1, 0.5)
    assert abs(float(np.dot(mid, q0))) == pytest.approx(1.0, abs=1e-6)


# ==============================================================================
# Unit Tests: Pure-Python BVH Parser, 4-Frame & 8-Frame Card Export, CLI
# ==============================================================================


@pytest.mark.parametrize("facing_sign", [+1.0, -1.0])
def test_bvh_reader_and_retarget_4f_and_8f(tmp_path: Path, facing_sign: float) -> None:
    bvh_path = _write_synthetic_bvh(tmp_path / f"wave_{int(facing_sign)}.bvh", facing_sign=facing_sign)
    reader = BvhAnimationReader(bvh_path)
    assert reader.num_frames == 4
    assert reader.duration == pytest.approx(0.3, abs=1e-6)
    assert {"hips", "head", "r_shoulder", "r_hand", "r_toe", "l_toe"}.issubset(reader.bone_map.keys())

    # 4-frame 1x4 card export (4-dir SE/SW/NE/NW)
    rep4 = import_bvh_clip(bvh_path, "oakhaven_96", tmp_path / "out4", n_frames=4, dirs=4)
    assert rep4["stats"]["clipFrames"] == 0
    assert rep4["clampedSlots"] == 0
    assert rep4["seamTouches"] == 0
    assert Image.open(rep4["ref2CardSEPath"]).size == (2688, 1512)
    assert Image.open(rep4["ref2CardNEPath"]).size == (2688, 1512)

    # 8-frame 2x4 card export (4:3 2400x1800!)
    rep8 = import_bvh_clip(bvh_path, "oakhaven_96", tmp_path / "out8", n_frames=8, dirs=2)
    assert rep8["stats"]["clipFrames"] == 0
    assert rep8["clampedSlots"] == 0
    assert rep8["seamTouches"] == 0
    assert Image.open(rep8["ref2CardSEPath"]).size == (2400, 1800)


def test_cli_import_glb_and_import_bvh_smoke(tmp_path: Path) -> None:
    g, b = _build_synthetic_humanoid_gltf(facing_sign=-1.0)
    glb_p = _write_glb(tmp_path / "cli_test.glb", g, b)
    bvh_p = _write_synthetic_bvh(tmp_path / "cli_test.bvh", facing_sign=+1.0)

    rc1 = cli_main([
        "import-glb", "--input", str(glb_p), "--clip", "all",
        "--archetype", "studio_64", "--frames", "4", "--dirs", "2",
        "--output-dir", str(tmp_path / "glb_out"),
    ])
    rc2 = cli_main([
        "import-bvh", "--input", str(bvh_p),
        "--archetype", "cozy_48", "--frames", "4", "--dirs", "2",
        "--output-dir", str(tmp_path / "bvh_out"),
    ])
    assert rc1 == 0
    assert rc2 == 0
    assert (tmp_path / "glb_out" / "wave_right_arm_skeleton.png").exists()
    assert (tmp_path / "glb_out" / "cards" / "ref2_wave_right_arm_SE.png").exists()
    assert (tmp_path / "bvh_out" / "cli_test_skeleton.png").exists()
    assert (tmp_path / "bvh_out" / "cards" / "ref2_cli_test_SE.png").exists()


# ==============================================================================
# Unit Tests: Feminine Contour, Turntable Export, MediaPipe 3D & CMU Sampling
# ==============================================================================


def test_feminine_body_style_and_turntable_export(tmp_path: Path) -> None:
    """Verifies feminine hourglass contour & 4-angle turntable card export with zero defects."""
    neutral_frames = retarget_skeleton_frames(
        MEDIAPIPE_REST_JOINTS, [MEDIAPIPE_REST_JOINTS], "oakhaven_96", body_style="neutral"
    )
    default_frames = retarget_skeleton_frames(
        MEDIAPIPE_REST_JOINTS, [MEDIAPIPE_REST_JOINTS], "oakhaven_96"
    )
    fem_frames = retarget_skeleton_frames(
        MEDIAPIPE_REST_JOINTS, [MEDIAPIPE_REST_JOINTS], "oakhaven_96", body_style="feminine"
    )
    # Default MUST remain bit-exact identical to explicit "neutral"
    assert np.array_equal(np.array(neutral_frames[0]), np.array(default_frames[0]))
    # Feminine silhouette MUST differ visibly from neutral silhouette
    assert not np.array_equal(np.array(neutral_frames[0]), np.array(fem_frames[0]))

    for aid, expected_card_size in (("oakhaven_96", (2688, 1512)), ("studio_64", (2560, 1440))):
        rep = export_turntable_pose(
            MEDIAPIPE_REST_JOINTS,
            MEDIAPIPE_REST_JOINTS,
            aid,
            "test_turn_pose",
            tmp_path / aid,
            body_style="feminine",
            height_mode="stand",
        )
        assert rep["slotLayout"] == "turntable_4"
        assert rep["slotAngles"] == ["S", "SE", "E", "NE"]
        assert rep["stats"]["clipFrames"] == 0
        assert rep["clampedSlots"] == 0
        assert rep["seamTouches"] == 0
        card_im = Image.open(rep["ref2CardSEPath"])
        assert card_im.size == expected_card_size
        assert card_im.mode == "P"


def test_mediapipe_landmark_conversion_right_handed_and_portrait_legs() -> None:
    """Verifies MediaPipe -> PCC right-handed conversion, 180-deg Z-roll recovery & portrait legs."""
    # Construct synthetic upright MediaPipe 33x4 world pose (+X left, +Y down, -Z forward)
    w = np.zeros((33, 4), dtype=np.float64)
    w[:, 3] = 0.99
    w[0, :3] = [0.0, -0.62, -0.20]    # nose
    w[7, :3] = [+0.08, -0.62, -0.04]  # left ear
    w[8, :3] = [-0.08, -0.62, -0.04]  # right ear
    w[11, :3] = [+0.16, -0.48, 0.0]   # left shoulder
    w[12, :3] = [-0.16, -0.48, 0.0]   # right shoulder
    w[13, :3] = [+0.22, -0.26, -0.05] # left elbow
    w[14, :3] = [-0.22, -0.26, -0.05] # right elbow
    w[15, :3] = [+0.14, -0.35, -0.22] # left wrist (raised in front)
    w[16, :3] = [-0.14, -0.35, -0.22] # right wrist
    w[19, :3] = [+0.10, -0.38, -0.25] # left index
    w[20, :3] = [-0.10, -0.38, -0.25] # right index
    w[23, :3] = [+0.10, 0.0, 0.0]     # left hip
    w[24, :3] = [-0.10, 0.0, 0.0]     # right hip
    w[25, :3] = [+0.10, +0.40, 0.0]   # left knee
    w[26, :3] = [-0.10, +0.40, 0.0]   # right knee
    w[27, :3] = [+0.10, +0.80, 0.0]   # left ankle
    w[28, :3] = [-0.10, +0.80, 0.0]   # right ankle
    w[31, :3] = [+0.10, +0.84, -0.12] # left toe
    w[32, :3] = [-0.10, +0.84, -0.12] # right toe

    j = convert_mediapipe_world_to_joints(
        w, angle_key="\u6b63\u9762", line_name="Glamour", cls_name="Standing", pose_name="Standing pose"
    )
    assert j["head"][1] > j["chest"][1] > j["hips"][1] > j["r_ankle"][1]
    assert j["l_shoulder"][0] > 0.0 and j["r_shoulder"][0] < 0.0
    assert j["r_hand"][2] > j["chest"][2]  # hands raised in front (+Z)

    # Test 180-deg Z-rolled upside-down detection recovery
    w_inv = w.copy()
    w_inv[:, 0] = -w_inv[:, 0]
    w_inv[:, 1] = -w_inv[:, 1]
    j_rec = convert_mediapipe_world_to_joints(
        w_inv, angle_key="\u6b63\u9762", line_name="Everyday", cls_name="Kneeling", pose_name="Kneeling hands up"
    )
    assert j_rec["head"][1] > j_rec["hips"][1] > j_rec["r_ankle"][1]
    assert j_rec["l_shoulder"][0] > j_rec["r_shoulder"][0]

    # Test Portrait waist-up crop with occluded mangled lower body (vis=0.01) -> clean standing legs!
    w_pt = w.copy()
    for idx in (25, 26, 27, 28, 31, 32):
        w_pt[idx, :3] = [0.0, -0.2, +0.5]  # garbage legs above hips!
        w_pt[idx, 3] = 0.01
    j_pt = convert_mediapipe_world_to_joints(
        w_pt, angle_key="\u6b63\u9762", line_name="Portrait", cls_name="Cute gestures", pose_name="Heart gesture"
    )
    assert j_pt["r_ankle"][1] < j_pt["hips"][1] - 0.60
    assert j_pt["l_ankle"][1] < j_pt["hips"][1] - 0.60


def test_cmu_active_motion_window_sampling(tmp_path: Path) -> None:
    """Verifies active-window trimming drops leading/trailing T-pose pauses and captures peak motion."""
    bvh_p = _write_synthetic_bvh(tmp_path / "cmu_test.bvh", facing_sign=+1.0)
    # Expand synthetic BVH with 20 leading idle frames, 8 dynamic arm-swing frames, 20 trailing idle frames
    base_txt = bvh_p.read_text(encoding="utf-8")
    hier, _motion = base_txt.split("MOTION", 1)
    idle_row = "0 0 0  " + " ".join(["0 0 0"] * 17)
    dyn_rows = [
        "0 2 0  0 0 0   0 0 0   0 5 0   0 0 0   0 -40 0   0 -15 0   " + " ".join(["0 0 0"] * 11),
        "0 4 0  0 0 0   0 0 0   0 8 0   0 0 0   0 -95 0   0 -35 0   " + " ".join(["0 0 0"] * 11),
        "0 6 0  0 0 0   0 0 0   0 10 0  0 0 0   0 -140 0  0 -45 0   " + " ".join(["0 0 0"] * 11),
        "0 3 0  0 0 0   0 0 0   0 4 0   0 0 0   0 -70 0   0 -25 0   " + " ".join(["0 0 0"] * 11),
        "0 1 0  0 0 0   0 0 0   0 2 0   0 0 0   0 -20 0   0 -10 0   " + " ".join(["0 0 0"] * 11),
    ]
    rows = [idle_row] * 20 + dyn_rows + [idle_row] * 20
    full_txt = f"{hier}MOTION\nFrames: {len(rows)}\nFrame Time: 0.040000\n" + "\n".join(rows) + "\n"
    bvh_long = tmp_path / "cmu_padded.bvh"
    bvh_long.write_text(full_txt, encoding="utf-8")

    reader = BvhAnimationReader(bvh_long)
    rest_j, frames_j, dur = sample_cmu_active_frames(reader, n_frames=4)
    assert len(frames_j) == 4
    assert dur > 0.0
    # At least one sampled frame MUST capture the high arm raise from the active middle burst!
    max_arm_fwd = max(float(f["r_hand"][2] - f["r_shoulder"][2]) for f in frames_j)
    assert max_arm_fwd > 20.0, f"Active motion burst was missed: max_arm_fwd={max_arm_fwd}"


# ==============================================================================
# Integration Tests: Zero-CJK Policy & Full 600+ Library Zero-Defect Audit
# ==============================================================================

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]")


def test_zero_cjk_in_code_and_catalogs() -> None:
    """Asserts ZERO Chinese/CJK/fullwidth characters across Python source, catalogs, starters & sample metadata."""
    targets: list[Path] = []
    targets.extend(sorted((REPO_ROOT / "pixel_character_craft").rglob("*.py")))
    targets.extend(sorted((REPO_ROOT / "mannequins").rglob("*.json")))
    targets.append(REPO_ROOT / "mannequins" / "CREDITS_CC0.md")
    targets.append(REPO_ROOT / "starters" / "STARTER_CATALOG.json")
    targets.extend(sorted((REPO_ROOT / "samples").rglob("*_META.json")))

    offenders: list[str] = []
    for p in targets:
        assert p.exists(), f"Expected file missing: {p}"
        txt = p.read_text(encoding="utf-8")
        hits = _CJK_RE.findall(txt)
        if hits:
            offenders.append(f"{p.relative_to(REPO_ROOT)}: {len(hits)} CJK chars (sample: {''.join(hits[:10])})")
    assert not offenders, "CJK characters found:\n" + "\n".join(offenders)


def test_full_cc0_catalog_integrity_and_zero_defects() -> None:
    """
    Verifies our unified 600+ open commercial pose & animation library in `mannequins/`:
      - All 17 built-in IK actions preserved with exact original `dirs`
      - 130 KayKit + 84 Quaternius + 225 Opensegra/Shisei 3D Photo Poses + 162 CMU Mocap BVH (>= 600 total!)
      - All 23 unified categories populated
      - Every single entry has `enLabel`, `ruLabel` (Cyrillic), `kind`, `slotLayout`, `bodyStyle`,
        `source`, `sourcePack`, valid open commercial `license`, `tags`, `defaultDurations`,
        existing PNG files on disk, and `clipFrames == 0`, `clampedSlots == 0`, `seamTouches == 0`
      - Global audit: `clipFrames == 0`, `clampedSlots == 0`, `seamTouches == 0`
    """
    man_cat = json.loads((MAN_ROOT / "MANNEQUIN_CATALOG.json").read_text(encoding="utf-8"))
    assert man_cat["audit"]["clipFrames"] == 0
    assert man_cat["audit"]["clampedSlots"] == 0
    assert man_cat["audit"]["seamTouches"] == 0
    assert (MAN_ROOT / "CREDITS_CC0.md").exists()

    builtin_dirs = {a["id"]: int(a["dirs"]) for a in ACTION_SPECS}
    all_cat_ids = {c["id"] for c in ALL_CATEGORIES}
    valid_licenses = {"CC0-1.0", "MIT", "MIT / CC0-1.0", "Public Domain (CMU)"}

    for aid, cat_rel, path_base, card_size in (
        ("studio_64", "actions/ACTIONS_CATALOG.json", REPO_ROOT, [2560, 1440]),
        ("oakhaven_96", "oakhaven_96/actions/ACTIONS_CATALOG.json", MAN_ROOT, [2688, 1512]),
    ):
        cat = json.loads((MAN_ROOT / cat_rel).read_text(encoding="utf-8"))
        actions = cat["actions"]
        assert cat["actionCount"] == len(actions)
        assert cat["nb3CardSize1x4"] == card_size
        assert len(actions) >= 600, f"{aid} expected >=600 actions, got {len(actions)}"

        by_id = {a["id"]: a for a in actions}
        assert len(by_id) == len(actions), f"Duplicate action IDs in {aid}"

        # All 17 built-in actions preserved with exact original dirs
        for bid, bdirs in builtin_dirs.items():
            assert bid in by_id, f"Missing built-in action {bid} in {aid}"
            assert by_id[bid]["dirs"] == bdirs
            assert by_id[bid]["source"] == "Built-in IK"

        # Verify all 23 categories populated
        seen_cats = {a["cat"] for a in actions}
        assert seen_cats == all_cat_ids, f"Categories mismatch: {seen_cats ^ all_cat_ids}"

        photo_cnt = sum(1 for a in actions if a["kind"] == "photo_pose")
        cmu_cnt = sum(1 for a in actions if a["sourcePack"] == "cmu_mocap")
        assert photo_cnt == 225, f"Expected 225 photo poses in {aid}, got {photo_cnt}"
        assert cmu_cnt >= 150, f"Expected >=150 CMU mocap clips in {aid}, got {cmu_cnt}"

        for a in actions:
            assert a["enLabel"].strip()
            assert a["ruLabel"].strip()
            assert any("\u0400" <= ch <= "\u04ff" for ch in a["ruLabel"]), f"Missing Russian label: {a['id']}"
            assert a["kind"] in ("animation", "photo_pose")
            assert a["slotLayout"] in ("motion_4", "turntable_4")
            assert a["bodyStyle"] in ("neutral", "feminine")
            assert a["sourcePack"].strip()
            assert a["license"] in valid_licenses, f"Unexpected license on {a['id']}: {a['license']}"
            assert isinstance(a["tags"], list) and len(a["tags"]) >= 2
            assert a["frameCount"] == 4
            assert len(a["defaultDurations"]) == 4
            assert a["stats"]["clipFrames"] == 0, f"Clip detected on {aid}/{a['id']}"
            assert a["stats"].get("clampedSlots", 0) == 0, f"Clamp detected on {aid}/{a['id']}"
            assert a["stats"].get("seamTouches", 0) == 0, f"Seam touch detected on {aid}/{a['id']}"
            assert (path_base / a["skeleton"]).exists(), f"Missing skeleton: {a['skeleton']}"
            assert (path_base / a["ref2CardSE"]).exists(), f"Missing SE card: {a['ref2CardSE']}"
            if a["dirs"] == 4:
                assert "ref2CardNE" in a and (path_base / a["ref2CardNE"]).exists()
