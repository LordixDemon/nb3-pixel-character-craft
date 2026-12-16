"""
2-Bone IK Pixel-Art Locomotion & 17-Action Mannequin Generator (CC0).
=====================================================================
- P1-1 #1 Fix: `idle` keeps `hip_y` grounded (breathing lifts waist/chest/shoulders/head
  ONLY, never stretching ankles off the ground -> 0 floatingFootAlert on all 5 archetypes).
- P1-3 #4 Fix: `hip_sway` applied consistently to `trap_c` and `neck_c` alongside
  `chest_c`, `waist_c`, `head_c`, and `sh`.
- P0-3 & P1-3 #6/#7/#8 Fix:
  - Parameterized 17-action generator (14 `uni_*` + 3 `rpg_*`) at native anatomical
    scale for BOTH `studio_64` (160x90 -> 2560x1440 16x) and `oakhaven_96` (224x126 -> 2688x1512 12x).
  - Exact integer upscales for every card across all 5 archetypes.
  - Consistent cell-center horizontal placement (`centers[k] - cell // 2 + x0_c`) on BOTH 1x4 & 2x4.
  - Strict 0 seam touches, 0 clamped slots, 0 clips across all 5 archetypes & 17 actions.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .math3d import (
    Vec3,
    local_to_world,
    rot_x_local,
    rot_y_local,
    solve_2bone_ik_yz,
    solve_arm_ik_3d,
    v_add,
    v_scale,
    v_unit,
)
from .raster import PixelZCanvas, load_font
from .specs import (
    ACTION_REF_ARM_REACH,
    ACTION_REF_LEG_REST,
    ACTION_SPECS,
    ARCHETYPES,
    COL_LEFT,
    COL_MID,
    COL_OUTLINE,
    COL_PROP_DARK,
    COL_PROP_LIGHT,
    COL_RIGHT,
    ISO_PITCH_SIN,
    MANNEQUIN_PERSPECTIVES,
    PID_CHEST,
    PID_HEAD,
    PID_L_ARM,
    PID_L_LEG,
    PID_NECK,
    PID_PROP,
    PID_R_ARM,
    PID_R_LEG,
    PID_WAIST,
)

# Richard Williams 8-frame classic walk gait table (100% left-right symmetric)
# Phases: 0=Contact, 1=Down(Recoil), 2=Passing(Stance), 3=Up(Push-off),
#         4=Toe-Off, 5=Swing-Lift,   6=Swing-Pass,      7=Swing-Reach
WALK_FWD_TABLE = [+0.96, +0.44, -0.08, -0.66, -0.96, -0.54, +0.08, +0.66]
WALK_LIFT_TABLE = [0.00, 0.00, 0.00, 0.04, 0.14, 0.64, 0.88, 0.34]
WALK_PITCH_TABLE = [+12.0, 0.0, 0.0, -18.0, -26.0, -16.0, -6.0, +6.0]
WALK_BOB_TABLE = [-0.15, -1.00, +0.12, +0.95, -0.15, -1.00, +0.12, +0.95]


def build_locomotion_frame(
    cfg: dict[str, Any],
    pitch_sin: float,
    kind: str,
    f_idx: int,
    dir_code_num: int,
    yaw_deg: float,
) -> Image.Image:
    """Renders one frame of an 8-frame `idle`, `walk`, or `run` locomotion cycle."""
    yaw_rad = math.radians(yaw_deg)
    ang = 2.0 * math.pi * (f_idx / 8.0)

    hip_y_base = float(cfg["hip_y"])
    waist_y_base = float(cfg["waist_y"])
    chest_y_base = float(cfg["chest_y"])
    sh_y_base = float(cfg["sh_y"])
    head_y_base = float(cfg["head_y"])
    hip_x = float(cfg["hip_x"])
    sh_x = float(cfg["sh_x"])
    upper_arm = float(cfg["upper_arm"])
    fore_arm = float(cfg["fore_arm"])

    hip_bob = 0.0
    upper_bob = 0.0
    hip_sway = 0.0
    lean_deg = 0.0
    head_lean_deg = 0.0
    twist_deg = 0.0
    l_leg_fwd = r_leg_fwd = 0.0
    l_foot_lift = r_foot_lift = 0.0
    l_toe_pitch = r_toe_pitch = 0.0
    l_arm_swing = r_arm_swing = 0.0
    l_elbow_bend = r_elbow_bend = 16.0
    arm_out = 0.45 * (cfg["cell"] / 64.0)
    use_inline_foot = False

    if kind == "idle":
        # P1-1 #1 Fix: Keep hip_y strictly grounded (hip_bob = 0.0) so ankles never lift
        # off the floor via IK stretch; apply subtle breathing strictly to upper body!
        breath = 0.5 - 0.5 * math.cos(ang)
        hip_bob = 0.0
        upper_bob = float(cfg["idle_bob"]) * breath
        l_arm_swing = -5.0 + 3.0 * breath
        r_arm_swing = 5.0 - 3.0 * breath
        l_elbow_bend = 16.0 + 4.0 * breath
        r_elbow_bend = 16.0 + 4.0 * breath
        l_leg_fwd = float(cfg["idle_stagger"])
        r_leg_fwd = -float(cfg["idle_stagger"])

    elif kind == "walk":
        use_inline_foot = True
        pr = f_idx % 8
        pl = (f_idx + 4) % 8
        s_r = math.cos(ang)
        bob = float(cfg["walk_bob"]) * WALK_BOB_TABLE[pr]
        hip_bob = bob
        upper_bob = bob
        # V5.3: Zero lateral hip_sway & decoupled head_lean_deg so head/eyes stay 0.00px rock-steady horizontally
        hip_sway = 0.0
        lean_deg = 3.2 + 1.0 * math.cos(2.0 * ang)
        head_lean_deg = 3.2 * 0.45
        twist_deg = 5.5 * s_r
        fs = float(cfg.get("front_stride_scale", 0.88))
        fl = float(cfg.get("front_lift_scale", 0.92))
        stride = float(cfg["walk_stride"]) * (fs if dir_code_num in (0, 4) else 1.0)
        lift_amp = float(cfg["walk_lift"]) * (fl if dir_code_num in (0, 4) else 1.0)
        r_leg_fwd = stride * WALK_FWD_TABLE[pr]
        l_leg_fwd = stride * WALK_FWD_TABLE[pl]
        r_foot_lift = lift_amp * WALK_LIFT_TABLE[pr]
        l_foot_lift = lift_amp * WALK_LIFT_TABLE[pl]
        r_toe_pitch = WALK_PITCH_TABLE[pr]
        l_toe_pitch = WALK_PITCH_TABLE[pl]
        # V5.2: Natural relaxed curved-elbow asymmetric arm swing (0.72x back-swing, 16..38 deg elbow curve)
        arm_amp = float(cfg["walk_arm_amp"])
        r_raw = -math.cos(ang)
        l_raw = -math.cos(ang + math.pi)
        r_arm_swing = arm_amp * (r_raw if r_raw >= 0.0 else r_raw * 0.72)
        l_arm_swing = arm_amp * (l_raw if l_raw >= 0.0 else l_raw * 0.72)
        ang_lag = ang - (2.0 * math.pi * 0.45 / 8.0)
        r_fwd_curve = 0.5 - 0.5 * math.cos(ang_lag)
        l_fwd_curve = 0.5 + 0.5 * math.cos(ang_lag)
        r_elbow_bend = 16.0 + 22.0 * r_fwd_curve
        l_elbow_bend = 16.0 + 22.0 * l_fwd_curve
        arm_out = 0.75 * (cfg["cell"] / 64.0) * float(cfg.get("arm_out_mult", 1.0))

    elif kind == "run":
        use_inline_foot = True
        s_r = math.cos(ang)
        s_l = math.cos(ang + math.pi)
        bob = 0.35 * (cfg["cell"] / 64.0) - float(cfg["run_bob"]) * math.sin(2.0 * ang)
        hip_bob = bob
        upper_bob = bob
        lean_deg = float(cfg["run_lean"]) + 2.5 * math.cos(2.0 * ang)
        head_lean_deg = float(cfg["run_lean"]) * 0.45
        twist_deg = 16.0 * s_r
        fs_r = min(0.84, float(cfg.get("front_stride_scale", 0.84)) + 0.08)
        fl_r = min(0.95, float(cfg.get("front_lift_scale", 0.95)) + 0.08)
        stride = float(cfg["run_stride"]) * (fs_r if dir_code_num in (0, 4) else 1.0)
        lift_amp = float(cfg["run_lift"]) * (fl_r if dir_code_num in (0, 4) else 1.0)
        r_leg_fwd, l_leg_fwd = stride * s_r, stride * s_l
        r_sw, l_sw = max(0.0, -math.sin(ang)), max(0.0, math.sin(ang))
        air_boost = max(0.0, -math.sin(2.0 * ang)) * (lift_amp * 0.22)
        r_foot_lift = lift_amp * (r_sw ** 0.78) + air_boost
        l_foot_lift = lift_amp * (l_sw ** 0.78) + air_boost
        r_foot_lift = max(r_foot_lift, max(0.0, -s_r) * (lift_amp * 0.52) + air_boost)
        l_foot_lift = max(l_foot_lift, max(0.0, -s_l) * (lift_amp * 0.52) + air_boost)
        r_toe_pitch = -22.0 * r_sw + 10.0 * max(0.0, s_r)
        l_toe_pitch = -22.0 * l_sw + 10.0 * max(0.0, s_l)
        arm_amp = float(cfg["run_arm_amp"])
        r_arm_swing, l_arm_swing = -arm_amp * s_r, -arm_amp * s_l
        r_elbow_bend = 62.0 + 14.0 * max(0.0, -s_r)
        l_elbow_bend = 62.0 + 14.0 * max(0.0, -s_l)
        arm_out = 0.85 * (cfg["cell"] / 64.0) * float(cfg.get("arm_out_mult", 1.0))

    else:
        raise ValueError(f"Unsupported locomotion cycle: {kind!r}")

    hip_y = hip_y_base + hip_bob
    # Keep running center-of-mass balanced over cell center when leaning forward!
    hip_z = (
        -0.38 * (head_y_base - hip_y_base) * math.sin(math.radians(lean_deg))
        if kind == "run"
        else 0.0
    )
    piv = (hip_sway, hip_y, hip_z)

    def xform_torso(pt: Vec3, apply_twist: bool = True) -> Vec3:
        p = rot_y_local(pt[0], pt[1], pt[2], piv[0], piv[1], piv[2], twist_deg) if apply_twist else pt
        return rot_x_local(p[0], p[1], p[2], piv[0], piv[1], piv[2], lean_deg)

    head_c = rot_x_local(0.0, head_y_base + upper_bob, hip_z, 0.0, hip_y, hip_z, head_lean_deg)
    waist_c = xform_torso((hip_sway, waist_y_base + upper_bob * 0.5, hip_z), apply_twist=False)
    chest_c = xform_torso((hip_sway, chest_y_base + upper_bob, hip_z), apply_twist=False)

    L_rest = max(4.0, hip_y_base - float(cfg["ankle_y0"]))
    L1_thigh = L_rest * 0.535
    L2_shin = L_rest * 0.495

    def build_leg(side_sign: float, leg_fwd: float, foot_lift: float, toe_pitch_deg: float):
        hip = rot_y_local(hip_sway + side_sign * hip_x, hip_y, hip_z, hip_sway, hip_y, hip_z, -twist_deg * 0.45)
        if use_inline_foot:
            foot_x = side_sign * (hip_x * float(cfg.get("walk_foot_x_scale", 0.78)))
        else:
            sx_off = float(cfg.get("stance_x", 0.3 * (cfg["cell"] / 64.0)))
            foot_x = side_sign * (hip_x + sx_off)
        ankle_raw = (foot_x, float(cfg["ankle_y0"]) + foot_lift, hip_z + leg_fwd)
        knee, ankle = solve_2bone_ik_yz(hip, ankle_raw, L1_thigh, L2_shin)
        tp = math.radians(toe_pitch_deg)
        toe = (
            ankle[0],
            max(float(cfg["ankle_y0"]) - 0.35, ankle[1] - 0.35 + float(cfg["toe_len"]) * math.sin(tp)),
            ankle[2] + float(cfg["toe_len"]) * math.cos(tp),
        )
        return hip, knee, ankle, toe

    r_hip, r_knee, r_ankle, r_toe = build_leg(-1.0, r_leg_fwd, r_foot_lift, r_toe_pitch)
    l_hip, l_knee, l_ankle, l_toe = build_leg(+1.0, l_leg_fwd, l_foot_lift, l_toe_pitch)

    def build_arm(side_sign: float, swing_deg: float, elbow_deg: float):
        sh = xform_torso((hip_sway + side_sign * sh_x, sh_y_base + upper_bob, hip_z), apply_twist=True)
        r1 = math.radians(swing_deg + lean_deg * 0.30)
        el = (sh[0] + side_sign * arm_out, sh[1] - upper_arm * math.cos(r1), sh[2] + upper_arm * math.sin(r1))
        r2 = r1 + math.radians(elbow_deg)
        # V5.2: Keep hand naturally outside the hip/thigh silhouette (never tuck inward across groin)
        hand = (
            el[0] + side_sign * 0.15 * (cfg["cell"] / 64.0),
            el[1] - fore_arm * math.cos(r2),
            el[2] + fore_arm * math.sin(r2),
        )
        return sh, el, hand

    r_sh, r_el, r_hand = build_arm(-1.0, r_arm_swing, r_elbow_bend)
    l_sh, l_el, l_hand = build_arm(+1.0, l_arm_swing, l_elbow_bend)

    cv = PixelZCanvas(cfg["cell"], cfg["foot_y"], pitch_sin)

    # Torso
    cv.draw_ellipsoid(chest_c, cfg["chest_rx"], cfg["chest_ry"], cfg["chest_rz"], yaw_rad, PID_CHEST, COL_RIGHT)
    cv.draw_ellipsoid(waist_c, cfg["waist_rx"], cfg["waist_ry"], cfg["waist_rz"], yaw_rad, PID_WAIST, COL_MID, z_bias=0.06)

    # P1-3 #4 Fix: Apply hip_sway consistently to trap_c and neck_c!
    if float(cfg["neck_r"]) > 0.0:
        trap_c = xform_torso((hip_sway, sh_y_base + 2.2 + upper_bob, hip_z), apply_twist=False)
        cv.draw_ellipsoid(
            trap_c, cfg["chest_rx"] * 0.88, 3.6, cfg["chest_rz"] * 0.85,
            yaw_rad, PID_CHEST, COL_RIGHT, z_bias=0.04,
        )
        neck_y = head_y_base - float(cfg["head_ry"]) + 0.4 + upper_bob
        neck_c = xform_torso((hip_sway, neck_y, hip_z), apply_twist=False)
        cv.draw_ellipsoid(
            neck_c, cfg["neck_r"], 3.4, cfg["neck_r"],
            yaw_rad, PID_NECK, COL_RIGHT, z_bias=0.08,
        )

    # Head
    cv.draw_ellipsoid(head_c, cfg["head_rx"], cfg["head_ry"], cfg["head_rz"], yaw_rad, PID_HEAD, COL_MID, z_bias=0.45)

    # Legs
    ankle_r = float(cfg.get("ankle_r", cfg["foot_r"]))
    cv.draw_capsule(r_hip, r_knee, cfg["leg_ra"], cfg["leg_rb"], yaw_rad, PID_R_LEG, COL_RIGHT)
    cv.draw_capsule(r_knee, r_ankle, cfg["leg_rb"], ankle_r, yaw_rad, PID_R_LEG, COL_RIGHT)
    cv.draw_capsule(r_ankle, r_toe, cfg["foot_r"], cfg["foot_r"] * 0.88, yaw_rad, PID_R_LEG, COL_RIGHT)

    cv.draw_capsule(l_hip, l_knee, cfg["leg_ra"], cfg["leg_rb"], yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(l_knee, l_ankle, cfg["leg_rb"], ankle_r, yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(l_ankle, l_toe, cfg["foot_r"], cfg["foot_r"] * 0.88, yaw_rad, PID_L_LEG, COL_LEFT)

    # Arms
    cv.draw_capsule(r_sh, r_el, cfg["arm_ra"], cfg["arm_rb"], yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.18)
    cv.draw_capsule(r_el, r_hand, cfg["arm_rb"], cfg["hand_r"], yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.22)

    cv.draw_capsule(l_sh, l_el, cfg["arm_ra"], cfg["arm_rb"], yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.18)
    cv.draw_capsule(l_el, l_hand, cfg["arm_rb"], cfg["hand_r"], yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.22)

    return cv.finalize_pixel_art(dir_code_num, head_c, yaw_rad, cfg)


# Legacy alias
build_frame = build_locomotion_frame


# ==============================================================================
# Parameterized 17-Action 2-Bone IK Renderer (Works for studio_64 & oakhaven_96!)
# ==============================================================================


def _draw_handheld_prop(
    cv: PixelZCanvas,
    prop_spec: dict[str, Any],
    r_hand: Vec3,
    l_hand: Vec3,
    yaw_rad: float,
    scale: float,
) -> None:
    """Draws strict handheld-only neutral greyscale props scaled cleanly to the archetype."""
    kind = prop_spec["kind"]
    s = float(scale)

    if kind == "teacup":
        off = prop_spec.get("offset", (0.0, 1.4, 2.2))
        c = v_add(r_hand, v_scale(off, s))
        cv.draw_ellipsoid(c, 2.7 * s, 2.4 * s, 2.7 * s, yaw_rad, PID_PROP, COL_PROP_LIGHT, z_bias=0.35)
        cv.draw_ellipsoid((c[0], c[1] + 1.8 * s, c[2]), 2.5 * s, 0.9 * s, 2.5 * s, yaw_rad, PID_PROP, COL_PROP_DARK, z_bias=0.42)

    elif kind == "bowl_utensil":
        bc = v_add(l_hand, (0.0, 1.2 * s, 2.0 * s))
        cv.draw_ellipsoid(bc, 4.4 * s, 2.8 * s, 4.4 * s, yaw_rad, PID_PROP, COL_PROP_LIGHT, z_bias=0.32)
        cv.draw_ellipsoid((bc[0], bc[1] + 1.9 * s, bc[2]), 3.9 * s, 1.0 * s, 3.9 * s, yaw_rad, PID_PROP, COL_PROP_DARK, z_bias=0.40)
        u_tip = v_add(r_hand, v_scale(prop_spec.get("utensil_vec", (3.5, -2.5, 3.0)), s))
        cv.draw_capsule(r_hand, u_tip, max(0.85, 1.15 * s), max(0.75, 0.95 * s), yaw_rad, PID_PROP, COL_PROP_DARK, z_bias=0.44, steps=8)

    elif kind == "snack":
        c = v_add(r_hand, (0.5 * s, 1.4 * s, 2.2 * s))
        cv.draw_ellipsoid(c, 3.2 * s, 2.6 * s, 3.2 * s, yaw_rad, PID_PROP, COL_PROP_LIGHT, z_bias=0.38)

    elif kind == "forge_hammer":
        h_dir = v_unit(prop_spec["handle_dir"])
        handle_len = float(prop_spec.get("handle_len", 14.0)) * s
        grip_back = v_add(r_hand, v_scale(h_dir, -3.0 * s))
        head_center = v_add(r_hand, v_scale(h_dir, handle_len))
        cv.draw_capsule(grip_back, head_center, max(1.1, 1.75 * s), max(1.0, 1.65 * s), yaw_rad, PID_PROP, COL_PROP_DARK, z_bias=0.36, steps=12)
        head_axis = v_unit(prop_spec.get("head_axis", (0.0, -h_dir[2], h_dir[1])))
        h_a = v_add(head_center, v_scale(head_axis, -5.0 * s))
        h_b = v_add(head_center, v_scale(head_axis, +5.0 * s))
        cv.draw_capsule(h_a, h_b, max(2.1, 3.2 * s), max(1.9, 2.9 * s), yaw_rad, PID_PROP, COL_PROP_LIGHT, z_bias=0.42, steps=10)

    elif kind == "quill_vial":
        q_tip = v_add(r_hand, v_scale(prop_spec.get("quill_tip", (1.2, -3.8, 3.2)), s))
        q_feather = v_add(r_hand, v_scale(prop_spec.get("quill_top", (-2.4, 8.2, -2.5)), s))
        cv.draw_capsule(q_tip, r_hand, max(0.75, 0.9 * s), max(0.85, 1.2 * s), yaw_rad, PID_PROP, COL_PROP_DARK, z_bias=0.38, steps=6)
        cv.draw_capsule(r_hand, q_feather, max(1.0, 1.5 * s), max(1.6, 2.4 * s), yaw_rad, PID_PROP, COL_PROP_LIGHT, z_bias=0.42, steps=10)
        v_off = prop_spec.get("vial_offset", (0.0, 2.2, 2.2))
        vc = v_add(l_hand, v_scale(v_off, s))
        cv.draw_ellipsoid(vc, 2.7 * s, 2.9 * s, 2.7 * s, yaw_rad, PID_PROP, COL_PROP_LIGHT, z_bias=0.38)
        cv.draw_capsule(
            (vc[0], vc[1] + 2.2 * s, vc[2]),
            (vc[0], vc[1] + 5.0 * s, vc[2]),
            max(0.95, 1.35 * s),
            max(1.0, 1.45 * s),
            yaw_rad,
            PID_PROP,
            COL_PROP_DARK,
            z_bias=0.42,
            steps=6,
        )


def _render_sleep_bed_frame(
    cfg: dict[str, Any],
    pitch_sin: float,
    f_idx: int,
    dir_code_num: int,
    yaw_deg: float,
) -> Image.Image:
    """Renders cozy curled side-sleeping figure scaled cleanly to the target archetype."""
    yaw_rad = math.radians(yaw_deg)
    cv = PixelZCanvas(cfg["cell"], cfg["foot_y"], pitch_sin)

    # Scale relative to oakhaven_96's total standing height (70.5 + 12.2 = 82.7)
    s = (float(cfg["head_y"]) + float(cfg["head_ry"])) / 82.7
    breath = [0.0, 0.85, 1.3, 0.45][f_idx] * s

    base_y = 36.0 * s
    head_c = (-1.0 * s, base_y + 2.5 * s, -14.5 * s)
    chest_c = (0.0, base_y + 1.2 * s + breath * 0.8, -2.5 * s)
    waist_c = (0.5 * s, base_y + 0.6 * s + breath * 0.3, 6.2 * s)

    r_hip = (-2.0 * s, base_y + 2.2 * s, 8.8 * s)
    r_knee = (-10.8 * s, base_y + 1.2 * s, 14.5 * s)
    r_ankle = (-4.5 * s, base_y - 1.5 * s, 22.8 * s)
    r_toe = (-7.0 * s, base_y - 2.2 * s, 25.0 * s)

    l_hip = (2.2 * s, base_y - 2.0 * s, 9.5 * s)
    l_knee = (-5.5 * s, base_y - 3.6 * s, 15.8 * s)
    l_ankle = (0.8 * s, base_y - 5.2 * s, 23.8 * s)
    l_toe = (-1.8 * s, base_y - 5.8 * s, 25.8 * s)

    r_sh = (-3.0 * s, base_y + 3.2 * s + breath * 0.8, -5.5 * s)
    r_el = (-9.2 * s, base_y + 1.6 * s + breath * 0.4, -8.5 * s)
    r_hand = (-4.8 * s, base_y + 2.0 * s, -13.5 * s)

    l_sh = (2.4 * s, base_y - 1.6 * s, -5.0 * s)
    l_el = (-3.0 * s, base_y - 3.0 * s, -10.5 * s)
    l_hand = (-1.5 * s, base_y - 1.2 * s, -15.0 * s)

    cv.draw_ellipsoid(chest_c, 7.6 * s, 8.2 * s + breath * 0.4, 8.5 * s, yaw_rad, PID_CHEST, COL_RIGHT)
    cv.draw_ellipsoid(waist_c, 6.8 * s, 7.0 * s, 5.8 * s, yaw_rad, PID_WAIST, COL_MID, z_bias=0.05)
    cv.draw_ellipsoid(head_c, 11.2 * s, 11.0 * s, 11.4 * s, yaw_rad, PID_HEAD, COL_MID, z_bias=0.45)

    cv.draw_capsule(l_hip, l_knee, 4.4 * s, 3.6 * s, yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(l_knee, l_ankle, 3.5 * s, 2.8 * s, yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(l_ankle, l_toe, 3.2 * s, 2.8 * s, yaw_rad, PID_L_LEG, COL_LEFT)

    cv.draw_capsule(r_hip, r_knee, 4.5 * s, 3.7 * s, yaw_rad, PID_R_LEG, COL_RIGHT, z_bias=0.14)
    cv.draw_capsule(r_knee, r_ankle, 3.6 * s, 2.9 * s, yaw_rad, PID_R_LEG, COL_RIGHT, z_bias=0.16)
    cv.draw_capsule(r_ankle, r_toe, 3.3 * s, 2.9 * s, yaw_rad, PID_R_LEG, COL_RIGHT, z_bias=0.18)

    cv.draw_capsule(l_sh, l_el, 3.5 * s, 2.9 * s, yaw_rad, PID_L_ARM, COL_LEFT)
    cv.draw_capsule(l_el, l_hand, 2.9 * s, 3.0 * s, yaw_rad, PID_L_ARM, COL_LEFT)

    cv.draw_capsule(r_sh, r_el, 3.7 * s, 3.0 * s, yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.22)
    cv.draw_capsule(r_el, r_hand, 3.0 * s, 3.1 * s, yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.26)

    im = cv.finalize_pixel_art(dir_code_num, head_c, yaw_rad, cfg, eye_mode="none")
    out = np.array(im)
    hwx, hwy, hwz = local_to_world(head_c[0], head_c[1], head_c[2], yaw_rad)
    hsx, hsy, _ = cv.project(hwx, hwy, hwz)
    hcx, hcy = int(round(hsx - 0.5)), int(round(hsy - 0.5))
    eye_len = max(2, int(round(3 * s)))
    offsets = (
        (int(round(-2 * s)), int(round(3 * s))),
        (int(round(3 * s)), 0),
    )
    for dx_e, dy_e in offsets:
        for k in range(eye_len):
            px, py = hcx + dx_e + k, hcy + dy_e - (k // 2)
            if 2 <= px < cv.w - 2 and 2 <= py < cv.h - 2 and cv.pbuf[py, px] == PID_HEAD:
                out[py, px] = COL_OUTLINE
    return Image.fromarray(out, "RGBA")


def render_articulated_action_frame(
    cfg: dict[str, Any],
    pitch_sin: float,
    pose: dict[str, Any],
    dir_code_num: int,
    yaw_deg: float,
) -> Image.Image:
    """
    Renders any standing or seated 2-Bone IK action pose at native anatomical scale
    for any archetype (`studio_64`, `oakhaven_96`, etc.).
    """
    yaw_rad = math.radians(yaw_deg)

    l_rest = max(4.0, float(cfg["hip_y"]) - float(cfg["ankle_y0"]))
    arm_reach = float(cfg["upper_arm"]) + float(cfg["fore_arm"])
    leg_scale = l_rest / ACTION_REF_LEG_REST
    arm_scale = arm_reach / ACTION_REF_ARM_REACH
    body_scale = (float(cfg["head_y"]) - float(cfg["hip_y"])) / (70.5 - 30.8)

    seated = bool(pose.get("seated", False))
    # Adapt positive jump bob gently when tight top headroom exists (e.g. studio_64 58px in 64px cell)
    headroom = float(cfg["foot_y"]) - (float(cfg["head_y"]) + float(cfg["head_ry"])) * math.sqrt(max(0.0, 1.0 - pitch_sin * pitch_sin))
    raw_bob = float(pose.get("bob", 0.0)) * body_scale
    if raw_bob > 0.0 and headroom < 6.0:
        bob = min(raw_bob, max(0.8, headroom - 3.6))
    else:
        bob = raw_bob
    lean_deg = float(pose.get("lean_deg", 0.0))
    twist_deg = float(pose.get("twist_deg", 0.0))
    head_lean_extra = float(pose.get("head_lean_extra", 0.0))
    raw_head_shift = pose.get("head_shift", (0.0, 0.0, 0.0))
    head_shift = (
        raw_head_shift[0] * body_scale,
        raw_head_shift[1] * body_scale,
        raw_head_shift[2] * body_scale,
    )
    eye_mode = str(pose.get("eye_mode", "open"))
    eye_dy_extra = int(round(int(pose.get("eye_dy_extra", 0)) * body_scale))

    seat_drop = -12.4 * leg_scale if seated else 0.0
    # When bottom foot margin is tight (e.g. studio_64 foot_y=58 in 64px cell), tuck seated hips/shins
    # naturally under the chair so toes stay strictly inside [0..cell-2] with zero bottom clipping!
    tight_bottom = (int(cfg["cell"]) - int(cfg["foot_y"])) <= 6
    hip_z_base = (-5.6 if tight_bottom else -3.8) * leg_scale if seated else 0.0
    y_off = seat_drop + bob

    hip_y = float(cfg["hip_y"]) + y_off
    waist_y = float(cfg["waist_y"]) + y_off
    chest_y = float(cfg["chest_y"]) + y_off
    sh_y = float(cfg["sh_y"]) + y_off
    head_y = float(cfg["head_y"]) + y_off

    piv = (0.0, hip_y, hip_z_base)

    def xform_torso(pt: Vec3, apply_twist: bool = True) -> Vec3:
        p = rot_y_local(pt[0], pt[1], pt[2], piv[0], piv[1], piv[2], twist_deg) if apply_twist else pt
        return rot_x_local(p[0], p[1], p[2], piv[0], piv[1], piv[2], lean_deg)

    head_base = (head_shift[0], head_y + head_shift[1], hip_z_base + head_shift[2])
    head_c = rot_x_local(
        head_base[0],
        head_base[1],
        head_base[2],
        piv[0],
        piv[1],
        piv[2],
        lean_deg * 0.72 + head_lean_extra,
    )
    waist_c = xform_torso((0.0, waist_y, hip_z_base), apply_twist=False)
    chest_c = xform_torso((0.0, chest_y, hip_z_base), apply_twist=False)

    l1_thigh = l_rest * 0.535
    l2_shin = l_rest * 0.495

    hip_x = float(cfg["hip_x"])
    stance_spread = float(pose.get("stance_spread", 0.5)) * leg_scale
    r_foot_lift = float(pose.get("r_foot_lift", 0.0)) * leg_scale
    l_foot_lift = float(pose.get("l_foot_lift", 0.0)) * leg_scale
    seated_leg_fwd = 5.4 if tight_bottom else 11.4
    r_leg_fwd = float(pose.get("r_leg_fwd", seated_leg_fwd if seated else -1.6)) * leg_scale
    l_leg_fwd = float(pose.get("l_leg_fwd", seated_leg_fwd if seated else +1.6)) * leg_scale

    def build_leg(side_sign: float, leg_fwd: float, foot_lift: float):
        hip = rot_y_local(
            side_sign * hip_x,
            hip_y,
            hip_z_base,
            0.0,
            hip_y,
            hip_z_base,
            -twist_deg * 0.35,
        )
        foot_x = side_sign * (hip_x + stance_spread)
        ankle_raw = (foot_x, float(cfg["ankle_y0"]) + foot_lift, leg_fwd)
        knee, ankle = solve_2bone_ik_yz(hip, ankle_raw, l1_thigh, l2_shin)
        toe = (
            ankle[0],
            max(float(cfg["ankle_y0"]) - 0.35, ankle[1] - 0.35),
            ankle[2] + float(cfg["toe_len"]),
        )
        return hip, knee, ankle, toe

    r_hip, r_knee, r_ankle, r_toe = build_leg(-1.0, r_leg_fwd, r_foot_lift)
    l_hip, l_knee, l_ankle, l_toe = build_leg(+1.0, l_leg_fwd, l_foot_lift)

    sh_x = float(cfg["sh_x"])
    r_sh = xform_torso((-sh_x, sh_y, hip_z_base), apply_twist=True)
    l_sh = xform_torso((+sh_x, sh_y, hip_z_base), apply_twist=True)

    r_target_rel = v_scale(pose.get("r_hand_rel", (-2.0, -18.0, 2.0)), arm_scale)
    l_target_rel = v_scale(pose.get("l_hand_rel", (+2.0, -18.0, 2.0)), arm_scale)
    r_pole = pose.get("r_pole", (-0.85, -0.45, -0.45))
    l_pole = pose.get("l_pole", (+0.85, -0.45, -0.45))

    r_target = v_add(r_sh, r_target_rel)
    l_target = v_add(l_sh, l_target_rel)
    r_el, r_hand = solve_arm_ik_3d(r_sh, r_target, float(cfg["upper_arm"]), float(cfg["fore_arm"]), r_pole)
    l_el, l_hand = solve_arm_ik_3d(l_sh, l_target, float(cfg["upper_arm"]), float(cfg["fore_arm"]), l_pole)

    cv = PixelZCanvas(cfg["cell"], cfg["foot_y"], pitch_sin)

    cv.draw_ellipsoid(chest_c, cfg["chest_rx"], cfg["chest_ry"], cfg["chest_rz"], yaw_rad, PID_CHEST, COL_RIGHT)
    cv.draw_ellipsoid(waist_c, cfg["waist_rx"], cfg["waist_ry"], cfg["waist_rz"], yaw_rad, PID_WAIST, COL_MID, z_bias=0.06)

    if float(cfg["neck_r"]) > 0.0:
        trap_c = xform_torso((0.0, sh_y + 2.0 * body_scale, hip_z_base), apply_twist=False)
        cv.draw_ellipsoid(
            trap_c, cfg["chest_rx"] * 0.86, 3.4 * body_scale, cfg["chest_rz"] * 0.84,
            yaw_rad, PID_CHEST, COL_RIGHT, z_bias=0.04,
        )
        neck_c = xform_torso((0.0, head_y - float(cfg["head_ry"]) + 0.5 * body_scale, hip_z_base), apply_twist=False)
        cv.draw_ellipsoid(neck_c, cfg["neck_r"], 3.2 * body_scale, cfg["neck_r"], yaw_rad, PID_NECK, COL_RIGHT, z_bias=0.08)

    cv.draw_ellipsoid(head_c, cfg["head_rx"], cfg["head_ry"], cfg["head_rz"], yaw_rad, PID_HEAD, COL_MID, z_bias=0.45)

    ankle_r = float(cfg.get("ankle_r", cfg["foot_r"]))
    cv.draw_capsule(r_hip, r_knee, cfg["leg_ra"], cfg["leg_rb"], yaw_rad, PID_R_LEG, COL_RIGHT)
    cv.draw_capsule(r_knee, r_ankle, cfg["leg_rb"], ankle_r, yaw_rad, PID_R_LEG, COL_RIGHT)
    cv.draw_capsule(r_ankle, r_toe, cfg["foot_r"], cfg["foot_r"] * 0.88, yaw_rad, PID_R_LEG, COL_RIGHT)

    cv.draw_capsule(l_hip, l_knee, cfg["leg_ra"], cfg["leg_rb"], yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(l_knee, l_ankle, cfg["leg_rb"], ankle_r, yaw_rad, PID_L_LEG, COL_LEFT)
    cv.draw_capsule(l_ankle, l_toe, cfg["foot_r"], cfg["foot_r"] * 0.88, yaw_rad, PID_L_LEG, COL_LEFT)

    cv.draw_capsule(r_sh, r_el, cfg["arm_ra"], cfg["arm_rb"], yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.18)
    cv.draw_capsule(r_el, r_hand, cfg["arm_rb"], cfg["hand_r"], yaw_rad, PID_R_ARM, COL_RIGHT, z_bias=0.22)

    cv.draw_capsule(l_sh, l_el, cfg["arm_ra"], cfg["arm_rb"], yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.18)
    cv.draw_capsule(l_el, l_hand, cfg["arm_rb"], cfg["hand_r"], yaw_rad, PID_L_ARM, COL_LEFT, z_bias=0.22)

    if pose.get("prop") is not None:
        _draw_handheld_prop(cv, pose["prop"], r_hand, l_hand, yaw_rad, scale=arm_scale)

    return cv.finalize_pixel_art(
        dir_code_num,
        head_c,
        yaw_rad,
        cfg,
        eye_mode=eye_mode,
        eye_dy_extra=eye_dy_extra,
    )


# ==============================================================================
# Lossless Exact-Integer NB3 Card Packing & Sheet Auditing
# ==============================================================================


def pack_1x4_card(
    frames: list[Image.Image],
    cfg: dict[str, Any],
    out_path: Path,
    *,
    base_y_override: int | None = None,
) -> dict[str, Any]:
    """
    Packs 4 cells onto exact (gw, gh) virtual grid -> exact integer (gw*scale, gh*scale) #FF00FF card
    using consistent cell-center horizontal placement (`centers[k] - cell // 2 + x0_c`).
    """
    cell = int(cfg["cell"])
    gw, gh = cfg["nb3_grid"]
    centers = cfg["nb3_centers"]
    x_bounds = cfg["nb3_x_bounds"]
    base_y = base_y_override if base_y_override is not None else int(cfg["nb3_base_y"])
    scale = int(cfg["nb3_scale_1x4"])
    foot_cell = int(cfg["foot_y"])
    dy_shift = base_y - foot_cell

    canvas = Image.new("RGBA", (gw, gh), (255, 0, 255, 255))
    clamped = 0
    for k, fr in enumerate(frames[:4]):
        arr = np.array(fr)
        ys, xs = np.where(arr[:, :, 3] >= 180)
        if len(ys) == 0:
            continue
        x0_c, x1_c = int(xs.min()), int(xs.max())
        y0_c, y1_c = int(ys.min()), int(ys.max())
        cr = arr[y0_c : y1_c + 1, x0_c : x1_c + 1]
        fh, fw = cr.shape[:2]

        slot_lo, slot_hi = x_bounds[k] + 1, x_bounds[k + 1] - 1
        raw_tx = centers[k] - cell // 2 + x0_c
        raw_ty = y0_c + dy_shift
        tx = max(slot_lo, min(slot_hi - fw, raw_tx))
        ty = max(1, min(gh - 1 - fh, raw_ty))
        if tx != raw_tx or ty != raw_ty:
            clamped += 1
        canvas.alpha_composite(Image.fromarray(cr, "RGBA"), (tx, ty))

    # Verify strict >=1px magenta margin inside every slot
    g_arr = np.array(canvas.convert("RGB"))
    fg = ~((g_arr[..., 0] == 255) & (g_arr[..., 1] == 0) & (g_arr[..., 2] == 255))
    seam_touches = 0
    for k in range(4):
        sub = fg[:, x_bounds[k] : x_bounds[k + 1]]
        if np.any(sub[0, :]) or np.any(sub[-1, :]) or np.any(sub[:, 0]) or np.any(sub[:, -1]):
            seam_touches += 1

    up = canvas.convert("RGB").resize((gw * scale, gh * scale), Image.NEAREST)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    up.save(out_path, optimize=True)
    return {
        "path": str(out_path),
        "virtualGrid": [gw, gh],
        "cardSize": [gw * scale, gh * scale],
        "pixelScale": scale,
        "clampedSlots": clamped,
        "seamTouches": seam_touches,
    }


def pack_2x4_card(
    frames: list[Image.Image],
    cfg: dict[str, Any],
    out_path: Path,
) -> dict[str, Any]:
    """
    Packs 8 cells onto exact (gw, gh) 4:3 virtual grid -> exact integer (gw*scale, gh*scale) #FF00FF card
    with consistent cell-center horizontal placement and >=1px magenta margin inside every slot.
    """
    cell = int(cfg["cell"])
    gw, gh = cfg["nb3_grid_2x4"]
    centers = cfg["nb3_centers_2x4"]
    x_bounds = cfg["nb3_x_bounds_2x4"]
    y_bounds = cfg["nb3_y_bounds_2x4"]
    row_base_y = cfg["nb3_row_base_y_2x4"]
    scale = int(cfg["nb3_scale_2x4"])
    foot_cell = int(cfg["foot_y"])

    canvas = Image.new("RGBA", (gw, gh), (255, 0, 255, 255))
    clamped = 0
    for f_idx, fr in enumerate(frames[:8]):
        r_f, c_f = f_idx // 4, f_idx % 4
        arr = np.array(fr)
        ys, xs = np.where(arr[:, :, 3] >= 180)
        if len(ys) == 0:
            continue
        x0_c, x1_c = int(xs.min()), int(xs.max())
        y0_c, y1_c = int(ys.min()), int(ys.max())
        cr = arr[y0_c : y1_c + 1, x0_c : x1_c + 1]
        fh, fw = cr.shape[:2]

        sx_lo, sx_hi = x_bounds[c_f] + 1, x_bounds[c_f + 1] - 1
        sy_lo, sy_hi = y_bounds[r_f] + 1, y_bounds[r_f + 1] - 1
        raw_tx = centers[c_f] - cell // 2 + x0_c
        raw_ty = row_base_y[r_f] - foot_cell + y0_c
        tx = max(sx_lo, min(sx_hi - fw, raw_tx))
        ty = max(sy_lo, min(sy_hi - fh, raw_ty))
        if tx != raw_tx or ty != raw_ty:
            clamped += 1
        canvas.alpha_composite(Image.fromarray(cr, "RGBA"), (tx, ty))

    g_arr = np.array(canvas.convert("RGB"))
    fg = ~((g_arr[..., 0] == 255) & (g_arr[..., 1] == 0) & (g_arr[..., 2] == 255))
    seam_touches = 0
    for r_f in range(2):
        for c_f in range(4):
            sub = fg[y_bounds[r_f] : y_bounds[r_f + 1], x_bounds[c_f] : x_bounds[c_f + 1]]
            if np.any(sub[0, :]) or np.any(sub[-1, :]) or np.any(sub[:, 0]) or np.any(sub[:, -1]):
                seam_touches += 1

    up = canvas.convert("RGB").resize((gw * scale, gh * scale), Image.NEAREST)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    up.save(out_path, optimize=True)
    return {
        "path": str(out_path),
        "virtualGrid": [gw, gh],
        "cardSize": [gw * scale, gh * scale],
        "pixelScale": scale,
        "clampedSlots": clamped,
        "seamTouches": seam_touches,
    }


def measure_sheet_stats(sheet: Image.Image, cell: int) -> dict[str, Any]:
    arr = np.array(sheet.convert("RGBA"))
    rows = sheet.height // cell
    cols = sheet.width // cell
    hs: list[int] = []
    ws: list[int] = []
    clips = 0
    for r in range(rows):
        for c in range(cols):
            sub = arr[r * cell : (r + 1) * cell, c * cell : (c + 1) * cell]
            ys, xs = np.where(sub[..., 3] > 0)
            if len(ys) == 0:
                continue
            y0, y1 = int(ys.min()), int(ys.max())
            x0, x1 = int(xs.min()), int(xs.max())
            hs.append(y1 - y0 + 1)
            ws.append(x1 - x0 + 1)
            if y0 == 0 or y1 == cell - 1 or x0 == 0 or x1 == cell - 1:
                clips += 1
    return {
        "minH": min(hs) if hs else 0,
        "maxH": max(hs) if hs else 0,
        "minW": min(ws) if ws else 0,
        "maxW": max(ws) if ws else 0,
        "clipFrames": clips,
    }


def build_archetype_locomotion(
    aid: str,
    man_root: Path,
    *,
    verbose: bool = True,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Builds idle/walk/run locomotion sheets + exact-integer 1x4 & 2x4 cards for one archetype."""
    cfg = ARCHETYPES[aid]
    cell = int(cfg["cell"])
    arch_dir = man_root / aid
    loco_meta: dict[str, Any] = {}
    audit = {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0, "cardsBuilt": 0}

    for persp_id, pdef in MANNEQUIN_PERSPECTIVES.items():
        persp_dir = arch_dir / persp_id
        card_dir = persp_dir / "cards"
        persp_dir.mkdir(parents=True, exist_ok=True)
        card_dir.mkdir(parents=True, exist_ok=True)
        n_rows = len(pdef["dirs"])

        loco_meta[persp_id] = {
            "label": pdef["en_label"],
            "enLabel": pdef["en_label"],
            "ruLabel": pdef["ru_label"],
            "dirs": [{"code": dc, "dirNum": dn, "yaw": yw} for dn, dc, yw in pdef["dirs"]],
            "canonicalDirs": [dc for _, dc, _ in pdef["dirs"][: pdef["canonical_count"]]],
            "cycles": {},
        }

        for kind in ("idle", "walk", "run"):
            sheet = Image.new("RGBA", (cell * 8, cell * n_rows), (0, 0, 0, 0))
            dir_frames: dict[str, list[Image.Image]] = {}
            for r_i, (dnum, dcode, yaw) in enumerate(pdef["dirs"]):
                row_frames: list[Image.Image] = []
                for f_i in range(8):
                    im = build_locomotion_frame(cfg, pdef["pitch_sin"], kind, f_i, dnum, yaw)
                    sheet.paste(im, (f_i * cell, r_i * cell))
                    row_frames.append(im)
                dir_frames[dcode] = row_frames

            sheet_path = persp_dir / f"{kind}.png"
            sheet.save(sheet_path)
            stats = measure_sheet_stats(sheet, cell)
            audit["clipFrames"] += stats["clipFrames"]

            cards_h0: dict[str, str] = {}
            cards_h1: dict[str, str] = {}
            cards_2x4: dict[str, str] = {}
            for r_i in range(pdef["canonical_count"]):
                _, dcode, _ = pdef["dirs"][r_i]
                fr8 = dir_frames[dcode]
                p_h0 = card_dir / f"ref2_{kind}_{dcode}_h0.png"
                p_h1 = card_dir / f"ref2_{kind}_{dcode}_h1.png"
                m0 = pack_1x4_card(fr8[:4], cfg, p_h0)
                m1 = pack_1x4_card(fr8[4:], cfg, p_h1)
                audit["clampedSlots"] += m0["clampedSlots"] + m1["clampedSlots"]
                audit["seamTouches"] += m0["seamTouches"] + m1["seamTouches"]
                audit["cardsBuilt"] += 2
                cards_h0[dcode] = str(p_h0.relative_to(man_root))
                cards_h1[dcode] = str(p_h1.relative_to(man_root))

                if cfg.get("nb3_grid_2x4") is not None:
                    p_2x4 = card_dir / f"ref2_{kind}_{dcode}_2x4.png"
                    m2 = pack_2x4_card(fr8, cfg, p_2x4)
                    audit["clampedSlots"] += m2["clampedSlots"]
                    audit["seamTouches"] += m2["seamTouches"]
                    audit["cardsBuilt"] += 1
                    cards_2x4[dcode] = str(p_2x4.relative_to(man_root))

            loco_meta[persp_id]["cycles"][kind] = {
                "sheet": str(sheet_path.relative_to(man_root)),
                "sheetSize": [sheet.width, sheet.height],
                "stats": stats,
                "cardsH0": cards_h0,
                "cardsH1": cards_h1,
                "cards2x4": cards_2x4 if cards_2x4 else None,
            }
            if verbose:
                print(
                    f"[OK] {aid:11s} / {persp_id:8s} / {kind:4s} -> "
                    f"{sheet.width}x{sheet.height} (H={stats['minH']}-{stats['maxH']}px, clips={stats['clipFrames']})"
                )

    return loco_meta, audit


def build_archetype_actions(
    aid: str,
    act_dir: Path,
    rel_base: Path,
    *,
    write_legacy_se_alias: bool = False,
    path_prefix: str = "",
    verbose: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Builds all 17 action skeletons (14 uni_* + 3 rpg_*) and exact-integer 16:9 cards."""
    cfg = ARCHETYPES[aid]
    cell = int(cfg["cell"])
    card_dir = act_dir / "cards"
    act_dir.mkdir(parents=True, exist_ok=True)
    card_dir.mkdir(parents=True, exist_ok=True)

    entries: list[dict[str, Any]] = []
    audit = {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0, "cardsBuilt": 0}

    def _rel(p: Path) -> str:
        rel = p.relative_to(rel_base).as_posix()
        return f"{path_prefix}{rel}" if path_prefix else rel

    for adef in ACTION_SPECS:
        act_id = adef["id"]
        n_dirs = int(adef["dirs"])
        custom = adef.get("customRenderer")

        se_frames: list[Image.Image] = []
        for f_idx in range(4):
            if custom == "sleep_bed":
                fr = _render_sleep_bed_frame(cfg, ISO_PITCH_SIN, f_idx, 1, 45.0)
            else:
                fr = render_articulated_action_frame(cfg, ISO_PITCH_SIN, adef["frames"][f_idx], 1, 45.0)
            se_frames.append(fr)
        sw_frames = [fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in se_frames]

        rows_frames = [se_frames, sw_frames]
        ne_frames: list[Image.Image] | None = None
        if n_dirs == 4:
            ne_frames = [
                render_articulated_action_frame(cfg, ISO_PITCH_SIN, adef["frames"][f_idx], 3, 135.0)
                for f_idx in range(4)
            ]
            nw_frames = [fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in ne_frames]
            rows_frames.extend([ne_frames, nw_frames])

        skel = Image.new("RGBA", (cell * 4, cell * len(rows_frames)), (0, 0, 0, 0))
        for r_i, row in enumerate(rows_frames):
            for f_i, fr in enumerate(row):
                skel.paste(fr, (f_i * cell, r_i * cell))

        skel_path = act_dir / f"{act_id}_skeleton.png"
        skel.save(skel_path, optimize=True)
        stats = measure_sheet_stats(skel, cell)
        audit["clipFrames"] += stats["clipFrames"]

        card_se_path = card_dir / f"ref2_{act_id}_SE.png"
        m_se = pack_1x4_card(se_frames, cfg, card_se_path)
        act_clamped = int(m_se["clampedSlots"])
        act_seams = int(m_se["seamTouches"])
        audit["clampedSlots"] += act_clamped
        audit["seamTouches"] += act_seams
        audit["cardsBuilt"] += 1

        if write_legacy_se_alias:
            legacy_se_path = card_dir / f"ref2_{act_id}.png"
            Image.open(card_se_path).save(legacy_se_path, optimize=True)

        card_ne_path: Path | None = None
        if ne_frames is not None:
            card_ne_path = card_dir / f"ref2_{act_id}_NE.png"
            m_ne = pack_1x4_card(ne_frames, cfg, card_ne_path)
            act_clamped += int(m_ne["clampedSlots"])
            act_seams += int(m_ne["seamTouches"])
            audit["clampedSlots"] += int(m_ne["clampedSlots"])
            audit["seamTouches"] += int(m_ne["seamTouches"])
            audit["cardsBuilt"] += 1

        stats["clampedSlots"] = act_clamped
        stats["seamTouches"] = act_seams

        entry: dict[str, Any] = {
            "id": act_id,
            "label": adef["label"],
            "enLabel": adef["enLabel"],
            "ruLabel": adef.get("ruLabel", adef["enLabel"]),
            "cat": adef["cat"],
            "heightMode": adef["heightMode"],
            "dirs": n_dirs,
            "dirOrder": ["SE", "SW"] if n_dirs == 2 else ["SE", "SW", "NE", "NW"],
            "propScope": adef["propScope"],
            "cell": cell,
            "frames": 4,
            "stats": stats,
            "skeleton": _rel(skel_path),
            "ref2CardSE": _rel(card_se_path),
        }

        if card_ne_path is not None:
            entry["ref2CardNE"] = _rel(card_ne_path)

        entries.append(entry)
        if verbose:
            print(
                f"[OK] {aid:11s} / action  / {act_id:18s} ({n_dirs}d, {adef['propScope']:8s}) -> "
                f"{skel.width}x{skel.height} (H={stats['minH']}-{stats['maxH']}px, clips={stats['clipFrames']})"
            )

    return entries, audit


def render_master_qc_boards(man_root: Path, qc_dir: Path, archetypes: list[str] | None = None) -> list[Path]:
    """Optional master comparison QC boards (cross-platform font loader, never called at import time)."""
    arch_ids = archetypes or ["chibi_32", "cozy_48", "studio_64", "oakhaven_96", "heroic_128"]
    qc_dir.mkdir(parents=True, exist_ok=True)
    font = load_font(14)
    font_s = load_font(12)
    LW = 316
    n_arch = len(arch_ids)
    outputs: list[Path] = []

    for mode, title, slot_fn in (
        (
            "walk",
            "5 Archetypes Walk Master QC — Iso8 SE (F1..F4) | TopDown S (F1,F5) | TopDown E (F1,F5)",
            lambda iso, td: [
                (iso, 1, 0), (iso, 1, 1), (iso, 1, 2), (iso, 1, 3),
                (td, 0, 0), (td, 0, 4),
                (td, 1, 0), (td, 1, 4),
            ],
        ),
        (
            "run",
            "5 Archetypes Run Master QC — Iso8 SE (F1,F4,F5,F8) | Iso8 NE (F1,F5) | TopDown E (F1,F4)",
            lambda iso, td: [
                (iso, 1, 0), (iso, 1, 3), (iso, 1, 4), (iso, 1, 7),
                (iso, 3, 0), (iso, 3, 4),
                (td, 1, 0), (td, 1, 3),
            ],
        ),
    ):
        bd = Image.new("RGBA", (LW + 8 * 116, 42 + n_arch * 124), (226, 218, 206, 255))
        dr = ImageDraw.Draw(bd)
        dr.rectangle([0, 0, bd.width, 36], fill=(32, 30, 28, 255))
        dr.text((14, 9), title, fill=(255, 228, 165, 255), font=font)

        for ri, aid in enumerate(arch_ids):
            cfg = ARCHETYPES[aid]
            cell = int(cfg["cell"])
            y0 = 42 + ri * 124
            dr.rectangle([4, y0, LW - 6, y0 + 118], fill=(48, 44, 40, 255) if ri % 2 == 0 else (58, 53, 48, 255))
            dr.text((12, y0 + 12), f"{cfg['en_name']} {mode.upper()}", fill=(255, 232, 178, 255), font=font)
            dr.text(
                (12, y0 + 38),
                f"H {cfg['target_h']} | grid {cfg['nb3_grid'][0]}x{cfg['nb3_grid'][1]} ({cfg['nb3_scale_1x4']}x)",
                fill=(165, 235, 200, 255),
                font=font_s,
            )
            iso_im = Image.open(man_root / aid / "iso8" / f"{mode}.png").convert("RGBA")
            td_im = Image.open(man_root / aid / "topdown4" / f"{mode}.png").convert("RGBA")
            zoom = max(1, int(round(108 / cell)))
            sz = min(114, cell * zoom)
            for ci, (sh, r_i, f_i) in enumerate(slot_fn(iso_im, td_im)):
                c = sh.crop((f_i * cell, r_i * cell, (f_i + 1) * cell, (r_i + 1) * cell))
                up = c.resize((sz, sz), Image.NEAREST)
                bd.alpha_composite(up, (LW + ci * 116 + (114 - sz) // 2, y0 + (118 - sz) // 2))
            dr.line([(LW - 2 + 4 * 116, y0), (LW - 2 + 4 * 116, y0 + 118)], fill=(180, 96, 84, 255), width=2)
            dr.line([(LW - 2 + 6 * 116, y0), (LW - 2 + 6 * 116, y0 + 118)], fill=(90, 145, 175, 255), width=2)

        out_p = qc_dir / f"qc_archetypes_master_{mode}.png"
        bd.save(out_p)
        outputs.append(out_p)

    return outputs
