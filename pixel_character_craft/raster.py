"""
Vectorized 3D Pixel-Art Z-Buffer Rasterizer & Cross-Platform Font Loader.
=========================================================================
- ZERO import-time filesystem side effects (never calls `os.makedirs` on import).
- ZERO `np.roll` wraparound artifacts: all morphological ops use zero-padded shifts.
- Cross-platform font loader with automatic fallback to `ImageFont.load_default()`.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageFont

from .math3d import Vec3, local_to_world
from .specs import (
    COL_OUTLINE,
    PID_CHEST,
    PID_HEAD,
    PID_L_ARM,
    PID_L_LEG,
    PID_NECK,
    PID_R_ARM,
    PID_R_LEG,
    PID_WAIST,
)

_CANDIDATE_FONTS: tuple[str, ...] = (
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def load_font(size: int = 14) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Cross-platform font loader with graceful fallback to PIL default bitmap font."""
    for font_path in _CANDIDATE_FONTS:
        if Path(font_path).exists():
            try:
                return ImageFont.truetype(font_path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def shift_2d(arr: np.ndarray, dy: int, dx: int, fill_value: Any = 0) -> np.ndarray:
    """
    Zero/constant-padded 2D array shift matching `np.roll(np.roll(arr, dy, 0), dx, 1)`
    inside interior pixels while NEVER wrapping across opposite image edges.
    """
    h, w = arr.shape[:2]
    out = np.full_like(arr, fill_value)
    src_y0 = max(0, -dy)
    src_y1 = min(h, h - dy)
    src_x0 = max(0, -dx)
    src_x1 = min(w, w - dx)
    dst_y0 = max(0, dy)
    dst_y1 = dst_y0 + (src_y1 - src_y0)
    dst_x0 = max(0, dx)
    dst_x1 = dst_x0 + (src_x1 - src_x0)
    if src_y1 > src_y0 and src_x1 > src_x0:
        out[dst_y0:dst_y1, dst_x0:dst_x1] = arr[src_y0:src_y1, src_x0:src_x1]
    return out


class PixelZCanvas:
    """Orthographic isometric/top-down Z-buffered pixel canvas for clean-room mannequins."""

    def __init__(self, cell: int, foot_y: float, pitch_sin: float) -> None:
        self.w = int(cell)
        self.h = int(cell)
        self.cx = self.w * 0.5
        self.foot_y = float(foot_y)
        self.psin = float(pitch_sin)
        self.pcos = math.sqrt(max(0.0, 1.0 - self.psin * self.psin))
        self.zbuf = np.full((self.h, self.w), -1e9, dtype=np.float32)
        self.pbuf = np.zeros((self.h, self.w), dtype=np.uint8)
        self.cbuf = np.zeros((self.h, self.w, 4), dtype=np.uint8)

    def project(self, wx: float, wy: float, wz: float) -> tuple[float, float, float]:
        sx = self.cx + wx
        sy = self.foot_y - wy * self.pcos + wz * self.psin
        depth = wz * self.pcos + wy * self.psin
        return sx, sy, depth

    def draw_ellipsoid(
        self,
        p0: Vec3,
        rx: float,
        ry: float,
        rz: float,
        yaw_rad: float,
        pid: int,
        col: tuple[int, int, int, int],
        z_bias: float = 0.0,
    ) -> None:
        wx0, wy0, wz0 = local_to_world(p0[0], p0[1], p0[2], yaw_rad)
        sx0, sy0, d0 = self.project(wx0, wy0, wz0)
        rmax = max(rx, ry, rz) + 2.0
        x0 = max(1, int(math.floor(sx0 - rmax)))
        x1 = min(self.w - 2, int(math.ceil(sx0 + rmax)))
        y0 = max(1, int(math.floor(sy0 - rmax)))
        y1 = min(self.h - 2, int(math.ceil(sy0 + rmax)))
        if x0 > x1 or y0 > y1:
            return

        sy_w, cy_w = math.sin(yaw_rad), math.cos(yaw_rad)
        vx_l = -self.pcos * sy_w
        vy_l = self.psin
        vz_l = self.pcos * cy_w
        inv_rx2 = 1.0 / (rx * rx)
        inv_ry2 = 1.0 / (ry * ry)
        inv_rz2 = 1.0 / (rz * rz)
        A = vx_l * vx_l * inv_rx2 + vy_l * vy_l * inv_ry2 + vz_l * vz_l * inv_rz2

        xs = (np.arange(x0, x1 + 1, dtype=np.float32) + 0.5) - sx0
        ys = (np.arange(y0, y1 + 1, dtype=np.float32) + 0.5) - sy0
        dx_s, dy_s = np.meshgrid(xs, ys)
        dwx = dx_s
        dwy = -dy_s * self.pcos
        dwz = dy_s * self.psin
        ox = dwx * cy_w - dwz * sy_w
        oy = dwy
        oz = dwx * sy_w + dwz * cy_w
        B = 2.0 * (ox * vx_l * inv_rx2 + oy * vy_l * inv_ry2 + oz * vz_l * inv_rz2)
        C = ox * ox * inv_rx2 + oy * oy * inv_ry2 + oz * oz * inv_rz2 - 1.0
        disc = B * B - 4.0 * A * C
        hit = disc >= 0.0
        if not np.any(hit):
            return
        t_hit = np.zeros_like(disc)
        t_hit[hit] = (-B[hit] + np.sqrt(disc[hit])) / (2.0 * A)
        z_hit = d0 + t_hit + z_bias
        sub_z = self.zbuf[y0 : y1 + 1, x0 : x1 + 1]
        upd = hit & (z_hit > sub_z)
        if np.any(upd):
            sub_z[upd] = z_hit[upd]
            self.pbuf[y0 : y1 + 1, x0 : x1 + 1][upd] = pid
            self.cbuf[y0 : y1 + 1, x0 : x1 + 1][upd] = col

    def draw_capsule(
        self,
        pa: Vec3,
        pb: Vec3,
        ra: float,
        rb: float,
        yaw_rad: float,
        pid: int,
        col: tuple[int, int, int, int],
        z_bias: float = 0.0,
        steps: int = 14,
    ) -> None:
        for i in range(steps + 1):
            u = i / float(steps)
            px = pa[0] + (pb[0] - pa[0]) * u
            py = pa[1] + (pb[1] - pa[1]) * u
            pz = pa[2] + (pb[2] - pa[2]) * u
            r = ra + (rb - ra) * u
            self.draw_ellipsoid((px, py, pz), r, r, r, yaw_rad, pid, col, z_bias=z_bias)

    def finalize_pixel_art(
        self,
        dir_code_num: int,
        head_c: Vec3,
        yaw_rad: float,
        cfg: dict[str, Any],
        *,
        eye_mode: str = "open",
        eye_dy_extra: int = 0,
    ) -> Image.Image:
        """
        Converts Z/part buffers into crisp pixel art with:
          1. Single-pixel spur pruning (zero-padded, no wraparound).
          2. Closed 1px outer silhouette outline (zero-padded).
          3. Depth-aware internal occlusion creases (zero-padded).
          4. Deterministic head-anchored pixel eyes on front/side views only.
        """
        mask = self.pbuf > 0

        # 1) Prune awkward 1px single spurs (zero-padded 4-neighbor sum)
        nb = (
            shift_2d(mask, 1, 0, False).astype(np.int16)
            + shift_2d(mask, -1, 0, False).astype(np.int16)
            + shift_2d(mask, 0, 1, False).astype(np.int16)
            + shift_2d(mask, 0, -1, False).astype(np.int16)
        )
        spur = mask & (nb <= 1)
        self.pbuf[spur] = 0
        self.cbuf[spur] = 0
        self.zbuf[spur] = -1e9
        mask = self.pbuf > 0

        out = self.cbuf.copy()

        # 2) Closed 1px outer outline (zero-padded 4-dilation)
        dil4 = (
            shift_2d(mask, 1, 0, False)
            | shift_2d(mask, -1, 0, False)
            | shift_2d(mask, 0, 1, False)
            | shift_2d(mask, 0, -1, False)
        )
        outer_ring = dil4 & (~mask)

        # 3) Clean internal occlusion creases (zero-padded shifts!)
        crease = np.zeros((self.h, self.w), dtype=bool)
        dz_thr = float(cfg["crease_dz"])
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            p_nb = shift_2d(self.pbuf, dy, dx, 0)
            z_nb = shift_2d(self.zbuf, dy, dx, -1e9)
            diff_part = mask & (p_nb > 0) & (p_nb != self.pbuf)
            chest_waist = (
                ((self.pbuf == PID_CHEST) & (p_nb == PID_WAIST))
                | ((self.pbuf == PID_WAIST) & (p_nb == PID_CHEST))
                | ((self.pbuf == PID_NECK) & (p_nb == PID_CHEST))
                | ((self.pbuf == PID_CHEST) & (p_nb == PID_NECK))
            )
            head_chin = (
                (self.pbuf != PID_HEAD)
                & (p_nb == PID_HEAD)
                & (dy == -1)
                & (z_nb > self.zbuf + 1.0)
            )
            limb_sep = diff_part & (~chest_waist) & (z_nb > self.zbuf + dz_thr)
            crease |= head_chin | limb_sep

        # V5.3 Front (S=0) & Back (N=4) symmetric 1px arm-torso & inner-thigh crease seams
        # (implemented strictly with zero-padded shift_2d so edge pixels NEVER wrap around!)
        if dir_code_num in (0, 4):
            chest_ys = np.where(self.pbuf == PID_CHEST)[0]
            if len(chest_ys) > 0:
                sh_cut = int(chest_ys.min()) + max(1, int(round(2.0 * cfg["cell"] / 64.0)))
                torso_m = (self.pbuf == PID_CHEST) | (self.pbuf == PID_WAIST)
                arm_m = (self.pbuf == PID_R_ARM) | (self.pbuf == PID_L_ARM)
                yy = np.arange(self.h)[:, None]
                arm_seams = np.zeros((self.h, self.w), dtype=bool)
                for dx_a in (-1, 1):
                    nb_arm = shift_2d(arm_m, 0, dx_a, False)
                    nb_cr = shift_2d(crease, 0, dx_a, False)
                    arm_seams |= torso_m & nb_arm & (yy >= sh_cut) & (~crease) & (~nb_cr)
                crease |= arm_seams

            r_leg_m = self.pbuf == PID_R_LEG
            leg_seams = np.zeros((self.h, self.w), dtype=bool)
            for dx_l in (-1, 1):
                nb_r = shift_2d(r_leg_m, 0, dx_l, False)
                nb_cr = shift_2d(crease, 0, dx_l, False)
                leg_seams |= (self.pbuf == PID_L_LEG) & nb_r & (~crease) & (~nb_cr)
            crease |= leg_seams

        # Remove isolated 1px orphan crease specks (zero-padded 8-neighbors)
        dark_union = outer_ring | crease
        c_nb = np.zeros((self.h, self.w), dtype=np.int16)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                c_nb += shift_2d(dark_union, dy, dx, False).astype(np.int16)
        crease = crease & (c_nb >= 1)

        out[crease] = COL_OUTLINE
        out[outer_ring] = COL_OUTLINE

        # 4) Deterministic head-anchored pixel eyes (front/side only; ZERO on back NE/N/NW!)
        if eye_mode != "none":
            eye_rel = cfg["eye_rel"].get(dir_code_num)
            if eye_rel:
                hwx, hwy, hwz = local_to_world(head_c[0], head_c[1], head_c[2], yaw_rad)
                hsx, hsy, _ = self.project(hwx, hwy, hwz)
                hcx = int(round(hsx - 0.5))
                hcy = int(round(hsy - 0.5)) + int(eye_dy_extra)
                ew, eh = int(cfg["eye_w"]), int(cfg["eye_h"])
                for dx_e, dy_e in eye_rel:
                    ix, iy = hcx + dx_e, hcy + dy_e
                    if eye_mode == "closed":
                        cy = iy + max(1, eh // 2)
                        x0 = max(2, ix - 1)
                        x1 = min(self.w - 3, ix + ew)
                        if 2 <= cy < self.h - 2 and x1 > x0:
                            region = self.pbuf[cy : cy + 1, x0 : x1 + 1]
                            if np.all(region == PID_HEAD):
                                out[cy, x0 : x1 + 1] = COL_OUTLINE
                    else:
                        if 2 <= ix < self.w - ew - 1 and 2 <= iy < self.h - eh - 1:
                            region = self.pbuf[iy : iy + eh, ix : ix + ew]
                            if np.all(region == PID_HEAD):
                                out[iy : iy + eh, ix : ix + ew] = COL_OUTLINE

        return Image.fromarray(out, "RGBA")
