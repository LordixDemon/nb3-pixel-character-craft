"""
3D Coordinate Transforms & Analytic 2-Bone Inverse Kinematics.
==============================================================
Guarantees exact constant bone lengths (||knee - hip|| == L1 and ||ankle - knee|| == L2
in the sagittal YZ plane, and exact 3D arm lengths ||elbow - shoulder|| == l1 and
||hand - elbow|| == l2) across all reachable, stretched, compressed, and degenerate targets.
"""

from __future__ import annotations

import math

Vec3 = tuple[float, float, float]


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_scale(v: Vec3, s: float) -> Vec3:
    return (v[0] * s, v[1] * s, v[2] * s)


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(v: Vec3) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def v_unit(v: Vec3) -> Vec3:
    n = v_norm(v)
    if n < 1e-6:
        return (0.0, -1.0, 0.0)
    return (v[0] / n, v[1] / n, v[2] / n)


def local_to_world(lx: float, ly: float, lz: float, yaw_rad: float) -> Vec3:
    sy, cy = math.sin(yaw_rad), math.cos(yaw_rad)
    return lz * sy + lx * cy, ly, lz * cy - lx * sy


def rot_x_local(
    px: float, py: float, pz: float, cx: float, cy: float, cz: float, deg: float
) -> Vec3:
    r = math.radians(deg)
    dy, dz = py - cy, pz - cz
    cr, sr = math.cos(r), math.sin(r)
    return px, cy + dy * cr - dz * sr, cz + dy * sr + dz * cr


def rot_y_local(
    px: float, py: float, pz: float, cx: float, cy: float, cz: float, deg: float
) -> Vec3:
    r = math.radians(deg)
    dx, dz = px - cx, pz - cz
    cr, sr = math.cos(r), math.sin(r)
    return cx + dx * cr - dz * sr, py, cz + dx * sr + dz * cr


def solve_2bone_ik_yz(
    hip: Vec3,
    ankle: Vec3,
    L1: float,
    L2: float,
) -> tuple[Vec3, Vec3]:
    """
    Exact analytic 2-bone Inverse Kinematics in the sagittal (Y, Z) plane.
    Computes unit direction (uy, uz) from (dy, dz) BEFORE clamping d to [min_d, max_d]
    (falling back to (0.0, -1.0) if d_orig < 1e-6) and updates ankle consistently on BOTH
    over-extension and over-compression, guaranteeing exact bone length preservation:
        hypot(knee.y - hip.y, knee.z - hip.z) == L1
        hypot(ankle.y - knee.y, ankle.z - knee.z) == L2
    """
    dy = ankle[1] - hip[1]
    dz = ankle[2] - hip[2]
    d_orig = math.hypot(dy, dz)
    max_d = (L1 + L2) * 0.996
    min_d = abs(L1 - L2) + 0.5

    if d_orig < 1e-6:
        uy, uz = 0.0, -1.0
    else:
        uy, uz = dy / d_orig, dz / d_orig

    if d_orig > max_d:
        d = max_d
        ankle = (ankle[0], hip[1] + uy * d, hip[2] + uz * d)
    elif d_orig < min_d:
        d = min_d
        ankle = (ankle[0], hip[1] + uy * d, hip[2] + uz * d)
    else:
        d = d_orig

    # Law of cosines for knee position bending strictly FORWARD (+Z)
    cos_a = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))

    # Unit perpendicular to (uy, uz) pointing forward (+Z when leg points down -Y)
    py, pz = uz, -uy
    if pz < 0.0:
        py, pz = -py, -pz

    ky = hip[1] + L1 * (uy * cos_a + py * sin_a)
    kz = hip[2] + L1 * (uz * cos_a + pz * sin_a)
    kx = 0.5 * (hip[0] + ankle[0])
    return (kx, ky, kz), ankle


def solve_arm_ik_3d(
    shoulder: Vec3,
    target: Vec3,
    l1: float,
    l2: float,
    pole_hint: Vec3,
) -> tuple[Vec3, Vec3]:
    """Analytic 3D 2-Bone IK for arms with pole vector hint and exact constant bone lengths."""
    delta = v_sub(target, shoulder)
    d_orig = v_norm(delta)
    max_d = (l1 + l2) * 0.994
    min_d = abs(l1 - l2) + 0.6

    if d_orig < 1e-6:
        u: Vec3 = (0.0, -1.0, 0.0)
        d = min_d
        hand = v_add(shoulder, v_scale(u, d))
    else:
        u = (delta[0] / d_orig, delta[1] / d_orig, delta[2] / d_orig)
        if d_orig > max_d:
            d = max_d
            hand = v_add(shoulder, v_scale(u, d))
        elif d_orig < min_d:
            d = min_d
            hand = v_add(shoulder, v_scale(u, d))
        else:
            d = d_orig
            hand = target

    cos_a = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))

    # Orthogonalize pole_hint against u
    proj = v_dot(pole_hint, u)
    perp = v_sub(pole_hint, v_scale(u, proj))
    if v_norm(perp) < 1e-4:
        alt: Vec3 = (1.0, 0.0, 0.0) if abs(u[0]) < 0.8 else (0.0, 0.0, -1.0)
        perp = v_sub(alt, v_scale(u, v_dot(alt, u)))
    p = v_unit(perp)

    elbow = v_add(
        shoulder,
        v_add(v_scale(u, l1 * cos_a), v_scale(p, l1 * sin_a)),
    )
    return elbow, hand
