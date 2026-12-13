"""
Single Source of Truth for Pixel Character Craft v2 Archetypes, Grids, Perspectives & Actions.
==============================================================================================
Defines all 5 anatomical archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`,
`heroic_128`), all 5 camera/assembly perspectives (`iso8`, `iso8_full`, `topdown4`,
`action2`, `action4`), exact `FacingDir` camelCase mappings, and all 17 2-Bone IK action
definitions (14 universal everyday actions + 3 medieval RPG actions).
"""

from __future__ import annotations

from typing import Any

# ==============================================================================
# Palette & Body-Part IDs for Clean-Room Greyscale Mannequins
# ==============================================================================

COL_OUTLINE = (18, 18, 22, 255)      # #121216 Pitch Charcoal (1px closed outline + creases + eyes)
COL_LEFT = (94, 98, 107, 255)        # #5E626B Deep Slate (character's LEFT arm & leg)
COL_MID = (156, 160, 166, 255)       # #9C9FA6 Mid Grey (head & waist/pelvis belt)
COL_RIGHT = (216, 220, 227, 255)     # #D8DCE3 Bright Silver (character's RIGHT arm & leg + upper chest)
COL_PROP_LIGHT = (232, 234, 238, 255)
COL_PROP_DARK = (122, 126, 134, 255)

PID_NONE = 0
PID_HEAD = 1
PID_CHEST = 2
PID_WAIST = 3
PID_R_ARM = 4
PID_L_ARM = 5
PID_R_LEG = 6
PID_L_LEG = 7
PID_NECK = 8
PID_PROP = 9

ISO_PITCH_SIN = 0.4472  # True 2:1 isometric: sin(arctan(0.5)) = 1/sqrt(5) ≈ 0.4472136
TOPDOWN_PITCH_SIN = 0.50  # Classic 3/4 oblique top-down (Stardew / Zelda / Eastward)

# ==============================================================================
# Directions & Perspectives
# ==============================================================================

DIR_TO_FACING_ENUM: dict[str, str] = {
    "S": "south",
    "SE": "southEast",
    "E": "east",
    "NE": "northEast",
    "N": "north",
    "NW": "northWest",
    "W": "west",
    "SW": "southWest",
}

ALL_FACING_DIRS_CANONICAL_ORDER: list[str] = [
    "south",
    "southEast",
    "east",
    "northEast",
    "north",
    "northWest",
    "west",
    "southWest",
]

FRONT_SIDE_DIRS: set[str] = {"S", "SE", "SW", "E", "W"}
BACK_DIRS: set[str] = {"N", "NE", "NW"}

MANNEQUIN_PERSPECTIVES: dict[str, dict[str, Any]] = {
    "iso8": {
        "label": "Isometric 2:1 (8-Dir)",
        "en_label": "Isometric 2:1 (8-Dir)",
        "ru_label": "Изометрия 2:1 (8 направлений)",
        "pitch_sin": ISO_PITCH_SIN,
        "dirs": [
            (0, "S", 0.0),
            (1, "SE", 45.0),
            (2, "E", 90.0),
            (3, "NE", 135.0),
            (4, "N", 180.0),
            (5, "NW", 225.0),
            (6, "W", 270.0),
            (7, "SW", 315.0),
        ],
        "canonical_count": 5,  # S, SE, E, NE, N (NW/W/SW mirror cleanly)
    },
    "topdown4": {
        "label": "3/4 Top-Down RPG (4-Dir)",
        "en_label": "3/4 Top-Down (4-Dir)",
        "ru_label": "Вид сверху 3/4 RPG (4 направления)",
        "pitch_sin": TOPDOWN_PITCH_SIN,
        "dirs": [
            (0, "S", 0.0),    # Down
            (2, "E", 90.0),   # Right
            (4, "N", 180.0),  # Up
            (6, "W", 270.0),  # Left
        ],
        "canonical_count": 3,  # S, E, N (W mirrors E cleanly)
    },
}

PERSPECTIVE_SPECS: dict[str, dict[str, Any]] = {
    "iso8": {
        "frames": 8,
        "halves": ("h0", "h1"),
        "rows": [
            ("S", "S", False),
            ("SE", "SE", False),
            ("E", "E", False),
            ("NE", "NE", False),
            ("N", "N", False),
            ("NW", "NE", True),
            ("W", "E", True),
            ("SW", "SE", True),
        ],
    },
    "iso8_full": {
        "frames": 8,
        "halves": ("h0", "h1"),
        "rows": [
            ("S", "S", False),
            ("SE", "SE", False),
            ("E", "E", False),
            ("NE", "NE", False),
            ("N", "N", False),
            ("NW", "NW", False),
            ("W", "W", False),
            ("SW", "SW", False),
        ],
    },
    "topdown4": {
        "frames": 8,
        "halves": ("h0", "h1"),
        "rows": [
            ("S", "S", False),
            ("E", "E", False),
            ("N", "N", False),
            ("W", "E", True),
        ],
    },
    "action2": {
        "frames": 4,
        "halves": (None,),
        "rows": [
            ("SE", "SE", False),
            ("SW", "SE", True),
        ],
    },
    "action4": {
        "frames": 4,
        "halves": (None,),
        "rows": [
            ("SE", "SE", False),
            ("SW", "SE", True),
            ("NE", "NE", False),
            ("NW", "NE", True),
        ],
    },
}

DEFAULT_STATE_DURATIONS: dict[str, list[float]] = {
    "walk": [0.105] * 8,
    "run": [0.075] * 8,
    "idle": [0.34, 0.28, 0.28, 0.16],
    "sit": [0.36, 0.32, 0.36, 0.32],
    "craft": [0.16, 0.18, 0.12, 0.18],
    "interact": [0.18, 0.18, 0.22, 0.18],
    "trade": [0.22, 0.22, 0.22, 0.22],
    "custom": [0.18, 0.18, 0.18, 0.18],
}

ANIM_STATES: tuple[str, ...] = (
    "idle",
    "walk",
    "run",
    "interact",
    "trade",
    "craft",
    "sit",
    "custom",
)


def build_dir_to_row_map(perspective: str) -> dict[str, int]:
    """
    Maps all 8 exact `FacingDir` camelCase enum names to valid row indices.
    For `topdown4` (rows 0:S, 1:E, 2:N, 3:W), uses a clean mirror-symmetric mapping:
      south -> 0 (S), southEast/east -> 1 (E), north/northEast/northWest -> 2 (N),
      west/southWest -> 3 (W).
    """
    if perspective in ("iso8", "iso8_full"):
        return {
            "south": 0,
            "southEast": 1,
            "east": 2,
            "northEast": 3,
            "north": 4,
            "northWest": 5,
            "west": 6,
            "southWest": 7,
        }
    if perspective == "topdown4":
        # Rows: 0:S, 1:E, 2:N, 3:W (mirror-symmetric across E/W & NE/NW & SE/SW!)
        return {
            "south": 0,
            "southEast": 1,
            "east": 1,
            "northEast": 2,
            "north": 2,
            "northWest": 2,
            "west": 3,
            "southWest": 3,
        }
    if perspective == "action2":
        # Rows: 0:SE, 1:SW
        return {
            "south": 0,
            "southEast": 0,
            "east": 0,
            "northEast": 0,
            "north": 1,
            "northWest": 1,
            "west": 1,
            "southWest": 1,
        }
    if perspective == "action4":
        # Rows: 0:SE, 1:SW, 2:NE, 3:NW
        return {
            "south": 0,
            "southEast": 0,
            "east": 0,
            "southWest": 1,
            "west": 1,
            "northEast": 2,
            "north": 2,
            "northWest": 3,
        }
    raise ValueError(f"Unsupported perspective: {perspective!r}")


# ==============================================================================
# All 5 Hand-Tuned Anatomical Archetypes (Exact Int foot_y & Exact Int Scales!)
# ==============================================================================

ARCH_HEAD_RATIO: dict[int, float] = {
    32: 0.50,
    48: 0.52,
    64: 0.36,
    96: 0.34,
    128: 0.30,
}

ARCHETYPES: dict[str, dict[str, Any]] = {
    "chibi_32": {
        "id": "chibi_32",
        "name": "Chibi Cute (32×32)",
        "en_name": "Chibi Cute (32×32)",
        "ru_name": "Чиби мини (32×32)",
        "cell": 32,
        "foot_y": 27,
        "head_ratio": 0.50,
        "target_h": "22–24px",
        "ratio": "~1.8 heads",
        "ru_ratio": "~1.8 головы",
        "games": "Pokemon GBA/DS · Zelda Minish Cap · Classic 16-bit Cute JRPG",
        "ru_games": "Pokemon GBA/DS · Zelda Minish Cap · Классические 16-bit JRPG",
        "style_note": "Oversized round head nearly half the total height with compact cute limbs, high silhouette readability, and top headroom for hats or ears; ideal for cozy/pet/farming games.",
        "ru_style_note": "Крупная круглая голова почти в половину роста, компактные конечности, высокая читаемость силуэта и запас сверху для шляп или ушей; идеально для уютных и фермерских игр.",
        # 16:9 1x4: 96x54 * 20 = 1920x1080 (exact 16:9 AND exact 20x integer upscale!)
        "nb3_grid": (96, 54),
        "nb3_centers": [12, 36, 60, 84],
        "nb3_x_bounds": [0, 24, 48, 72, 96],
        "nb3_base_y": 46,
        "nb3_scale_1x4": 20,
        "card_size_1x4": (1920, 1080),
        # 4:3 2x4: 104x78 * 20 = 2080x1560 (exact 4:3 AND exact 20x integer upscale!)
        "nb3_grid_2x4": (104, 78),
        "nb3_centers_2x4": [13, 39, 65, 91],
        "nb3_x_bounds_2x4": [0, 26, 52, 78, 104],
        "nb3_y_bounds_2x4": [0, 39, 78],
        "nb3_row_base_y_2x4": [34, 73],
        "nb3_scale_2x4": 20,
        "card_size_2x4": (2080, 1560),
        # Anatomy (~23-24px tall with generous 4-5px hat/ear headroom)
        "head_rx": 5.3, "head_ry": 4.9, "head_rz": 4.9,
        "head_y": 19.0, "neck_r": 0.0,
        "chest_rx": 3.7, "chest_ry": 2.9, "chest_rz": 3.1, "chest_y": 11.9,
        "waist_rx": 3.6, "waist_ry": 1.9, "waist_rz": 3.0, "waist_y": 9.1,
        "hip_y": 7.2, "hip_x": 1.95,
        "sh_y": 12.8, "sh_x": 3.9,
        "upper_arm": 2.8, "fore_arm": 2.6, "arm_ra": 1.55, "arm_rb": 1.4, "hand_r": 1.5,
        "leg_ra": 1.8, "leg_rb": 1.6, "foot_r": 1.6, "toe_len": 1.2, "ankle_y0": 1.65,
        "walk_stride": 3.5, "walk_lift": 2.1, "walk_bob": 0.8, "walk_arm_amp": 28.0,
        "run_stride": 4.7, "run_lift": 3.2, "run_bob": 1.25, "run_lean": 11.5, "run_arm_amp": 36.0,
        "idle_stagger": 0.85, "idle_bob": 0.6,
        "crease_dz": 3.6,
        "eye_h": 2, "eye_w": 1,
        "eye_rel": {
            0: [(-2, 1), (2, 1)],
            1: [(1, 1), (3, 0)],
            2: [(3, 0)],
            6: [(-3, 0)],
            7: [(-1, 1), (-3, 0)],
        },
    },
    "cozy_48": {
        "id": "cozy_48",
        "name": "Cozy Indie RPG (48×48)",
        "en_name": "Cozy Indie RPG (48×48)",
        "ru_name": "Уютная инди-RPG (48×48)",
        "cell": 48,
        "foot_y": 40,
        "head_ratio": 0.52,
        "target_h": "33–35px",
        "ratio": "~2.2 heads",
        "ru_ratio": "~2.2 головы",
        "games": "Stardew Valley · Eastward · Moonlighter",
        "ru_games": "Stardew Valley · Eastward · Moonlighter",
        "style_note": "Golden balance between charming rounded proportions and outfit readability; slightly chunkier and warmer than 64px for everyday life-sim worlds.",
        "ru_style_note": "Золотой баланс между очаровательной округлой головой и читаемостью одежды; плотнее и уютнее формата 64px, отлично подходит для симуляторов жизни.",
        # 16:9 1x4: 128x72 * 20 = 2560x1440 (exact 20x!)
        "nb3_grid": (128, 72),
        "nb3_centers": [16, 48, 80, 112],
        "nb3_x_bounds": [0, 32, 64, 96, 128],
        "nb3_base_y": 58,
        "nb3_scale_1x4": 20,
        "card_size_1x4": (2560, 1440),
        # 4:3 2x4: 140x105 * 16 = 2240x1680 (exact 16x! row_base_y=[45, 97] gives >=2px margin on all sides!)
        "nb3_grid_2x4": (140, 105),
        "nb3_centers_2x4": [18, 53, 88, 123],
        "nb3_x_bounds_2x4": [0, 35, 70, 105, 140],
        "nb3_y_bounds_2x4": [0, 52, 105],
        "nb3_row_base_y_2x4": [45, 97],
        "nb3_scale_2x4": 16,
        "card_size_2x4": (2240, 1680),
        # Chunkier Stardew/Eastward ~2.2-head anatomy
        "head_rx": 6.8, "head_ry": 6.4, "head_rz": 6.3,
        "head_y": 27.6, "neck_r": 0.0,
        "chest_rx": 5.0, "chest_ry": 3.9, "chest_rz": 4.1, "chest_y": 17.8,
        "waist_rx": 4.8, "waist_ry": 2.6, "waist_rz": 4.0, "waist_y": 13.7,
        "hip_y": 10.7, "hip_x": 2.65,
        "sh_y": 19.2, "sh_x": 5.2,
        "upper_arm": 4.0, "fore_arm": 3.6, "arm_ra": 2.15, "arm_rb": 1.85, "hand_r": 1.95,
        "leg_ra": 2.55, "leg_rb": 2.2, "foot_r": 2.1, "toe_len": 1.75, "ankle_y0": 2.0,
        "walk_stride": 4.8, "walk_lift": 3.0, "walk_bob": 0.95, "walk_arm_amp": 30.0,
        "run_stride": 6.2, "run_lift": 4.3, "run_bob": 1.5, "run_lean": 12.0, "run_arm_amp": 38.0,
        "idle_stagger": 1.25, "idle_bob": 0.8,
        "crease_dz": 2.7,
        "eye_h": 2, "eye_w": 1,
        "eye_rel": {
            0: [(-2, 1), (2, 1)],
            1: [(1, 1), (4, 0)],
            2: [(4, 0)],
            6: [(-4, 0)],
            7: [(-1, 1), (-4, 0)],
        },
    },
    "studio_64": {
        "id": "studio_64",
        "name": "Studio Iso/RPG (64×64)",
        "en_name": "Studio Iso/RPG (64×64)",
        "ru_name": "Студийный Iso/RPG (64×64)",
        "cell": 64,
        "foot_y": 58,
        "head_ratio": 0.36,
        "target_h": "56–59px",
        "ratio": "~2.7 heads",
        "ru_ratio": "~2.7 головы",
        "games": "Witchbrook · Sea of Stars · Chrono Trigger",
        "ru_games": "Witchbrook · Sea of Stars · Chrono Trigger",
        "style_note": "Flagship 56–59px studio proportion aligned 1:1 with detailed starter masters: soft closed outlines, expressive jewel eyes, layered robes, capes, hairpins, and cyberpunk gear.",
        "ru_style_note": "Флагманский студийный масштаб 56–59px с выравниванием 1:1 под детальные референсы: мягкий замкнутый контур, выразительные глаза, многослойная одежда, плащи и экипировка.",
        # 16:9 1x4: 160x90 * 16 = 2560x1440 (exact 16x!)
        "nb3_grid": (160, 90),
        "nb3_centers": [20, 60, 100, 140],
        "nb3_x_bounds": [0, 40, 80, 120, 160],
        "nb3_base_y": 75,
        "nb3_scale_1x4": 16,
        "card_size_1x4": (2560, 1440),
        # 4:3 2x4: 180x135 * 12 = 2160x1620 (exact 12x!)
        "nb3_grid_2x4": (180, 135),
        "nb3_centers_2x4": [23, 68, 113, 158],
        "nb3_x_bounds_2x4": [0, 45, 90, 135, 180],
        "nb3_y_bounds_2x4": [0, 67, 135],
        "nb3_row_base_y_2x4": [59, 126],
        "nb3_scale_2x4": 12,
        "card_size_2x4": (2160, 1620),
        # True 56-59px lush studio_64 anatomy
        "head_rx": 9.25, "head_ry": 8.95, "head_rz": 8.85,
        "head_y": 50.1, "neck_r": 0.0,
        "chest_rx": 7.45, "chest_ry": 6.7, "chest_rz": 6.15, "chest_y": 33.8,
        "waist_rx": 7.1, "waist_ry": 4.4, "waist_rz": 5.95, "waist_y": 26.1,
        "hip_y": 20.8, "hip_x": 4.05,
        "sh_y": 36.4, "sh_x": 7.7,
        "upper_arm": 7.45, "fore_arm": 6.9, "arm_ra": 3.35, "arm_rb": 2.75, "hand_r": 2.9,
        "leg_ra": 3.9, "leg_rb": 3.3, "ankle_r": 2.7, "foot_r": 3.05, "toe_len": 3.1, "ankle_y0": 3.1,
        "walk_stride": 8.4, "walk_lift": 3.8, "walk_bob": 1.0, "walk_arm_amp": 18.5,
        "walk_foot_x_scale": 0.74,
        "front_stride_scale": 0.78, "front_lift_scale": 0.80,
        "run_stride": 8.8, "run_lift": 5.0, "run_bob": 1.0, "run_lean": 10.5, "run_arm_amp": 29.0,
        "idle_stagger": 2.1, "idle_bob": 1.05,
        "crease_dz": 2.5,
        "eye_h": 3, "eye_w": 2,
        "eye_rel": {
            0: [(-3, 1), (2, 1)],
            1: [(1, 1), (5, 0)],
            2: [(5, 0)],
            6: [(-6, 0)],
            7: [(-2, 1), (-6, 0)],
        },
    },
    "oakhaven_96": {
        "id": "oakhaven_96",
        "name": "Oakhaven HiDPI (96×96)",
        "en_name": "Oakhaven HiDPI (96×96)",
        "ru_name": "Oakhaven HiDPI (96×96)",
        "cell": 96,
        "foot_y": 87,
        "head_ratio": 0.34,
        "target_h": "76–82px",
        "ratio": "~3.0 heads",
        "ru_ratio": "~3.0 головы",
        "games": "Oakhaven · IsoForge HD-2D · Octopath Cozy-Heroic",
        "ru_games": "Oakhaven · IsoForge HD-2D · Octopath Cozy-Heroic",
        "style_note": "HiDPI 96×96 medium-large proportion matching 128×64 isometric tiles and 104px doorways 1:1; single 4:3 2×4 card packs all 8 frames at exact 10× integer scale.",
        "ru_style_note": "HiDPI-формат 96×96, идеально соразмерный изометрическим тайлам 128×64 и дверным проёмам 104px; одна карточка 4:3 2×4 вмещает все 8 кадров в точном масштабе 10×.",
        # 16:9 1x4: 224x126 * 12 = 2688x1512 (exact 12x!)
        "nb3_grid": (224, 126),
        "nb3_centers": [28, 84, 140, 196],
        "nb3_x_bounds": [0, 56, 112, 168, 224],
        "nb3_base_y": 106,
        "nb3_scale_1x4": 12,
        "card_size_1x4": (2688, 1512),
        # 4:3 2x4: 240x180 * 10 = 2400x1800 (exact 10x!)
        "nb3_grid_2x4": (240, 180),
        "nb3_centers_2x4": [30, 90, 150, 210],
        "nb3_x_bounds_2x4": [0, 60, 120, 180, 240],
        "nb3_y_bounds_2x4": [0, 90, 180],
        "nb3_row_base_y_2x4": [82, 172],
        "nb3_scale_2x4": 10,
        "card_size_2x4": (2400, 1800),
        # Anatomy (~76-82px tall in iso8, ~3.0 head ratio)
        "head_rx": 12.0, "head_ry": 12.2, "head_rz": 11.6,
        "head_y": 70.5, "neck_r": 3.5,
        "chest_rx": 9.2, "chest_ry": 9.0, "chest_rz": 7.2, "chest_y": 49.0,
        "waist_rx": 8.0, "waist_ry": 5.4, "waist_rz": 6.4, "waist_y": 37.5,
        "hip_y": 30.8, "hip_x": 5.1,
        "sh_y": 53.2, "sh_x": 10.4,
        "upper_arm": 11.2, "fore_arm": 10.4, "arm_ra": 3.8, "arm_rb": 3.1, "hand_r": 3.25,
        "arm_out_mult": 1.18,
        "leg_ra": 4.6, "leg_rb": 3.65, "ankle_r": 2.9, "foot_r": 3.4, "toe_len": 4.2, "ankle_y0": 3.4,
        "stance_x": 0.45, "walk_foot_x_scale": 0.74,
        "walk_stride": 11.4, "walk_lift": 5.0, "walk_bob": 1.35, "walk_arm_amp": 20.0,
        "front_stride_scale": 0.74, "front_lift_scale": 0.78,
        "run_stride": 12.0, "run_lift": 7.6, "run_bob": 2.0, "run_lean": 10.5, "run_arm_amp": 30.0,
        "idle_stagger": 2.4, "idle_bob": 1.2,
        "crease_dz": 2.6,
        "eye_h": 4, "eye_w": 2,
        "eye_rel": {
            0: [(-4, 1), (3, 1)],
            1: [(1, 1), (6, 0)],
            2: [(7, 0)],
            6: [(-8, 0)],
            7: [(-2, 1), (-7, 0)],
        },
    },
    "heroic_128": {
        "id": "heroic_128",
        "name": "Tall Heroic HD (128×128)",
        "en_name": "Tall Heroic HD (128×128)",
        "ru_name": "Высокий героический HD (128×128)",
        "cell": 128,
        "foot_y": 110,
        "head_ratio": 0.30,
        "target_h": "84–88px",
        "ratio": "~3.7 heads",
        "ru_ratio": "~3.7 головы",
        "games": "Fire Emblem Tactical HD · Octopath Traveler · Castlevania / Blasphemous",
        "ru_games": "Fire Emblem Tactical HD · Octopath Traveler · Castlevania / Blasphemous",
        "style_note": "Classic 3.7-head tactical/action HD pixel proportion with natural sloped shoulders, tapered waist, slender ankles, and grounded stride for ornate armor, capes, and weapon silhouettes.",
        "ru_style_note": "Классическая пропорция 3.7 головы для тактических и экшен-игр в высоком разрешении: естественные плечи, узкая талия, стройные ноги и уверенный шаг для детальной брони и оружия.",
        # 16:9 1x4: 256x144 * 10 = 2560x1440 (exact 10x!)
        "nb3_grid": (256, 144),
        "nb3_centers": [32, 96, 160, 224],
        "nb3_x_bounds": [0, 64, 128, 192, 256],
        "nb3_base_y": 127,
        "nb3_scale_1x4": 10,
        "card_size_1x4": (2560, 1440),
        "nb3_grid_2x4": None,
        "card_size_2x4": None,
        # Redesigned Heroic ~3.7-head anatomy (~85px tall in 128x128)
        "head_rx": 9.8, "head_ry": 11.0, "head_rz": 9.6,
        "head_y": 78.5, "neck_r": 3.8, "neck_style": "collar",
        "chest_rx": 8.3, "chest_ry": 9.8, "chest_rz": 6.0, "chest_y": 57.5,
        "waist_rx": 6.6, "waist_ry": 5.4, "waist_rz": 5.3, "waist_y": 44.5,
        "hip_y": 38.5, "hip_x": 4.7,
        "sh_y": 62.5, "sh_x": 9.6,
        "upper_arm": 13.0, "fore_arm": 12.2, "arm_ra": 3.15, "arm_rb": 2.55, "hand_r": 2.75,
        "arm_out_mult": 1.35,
        "leg_ra": 4.25, "leg_rb": 3.25, "ankle_r": 2.55, "foot_r": 3.05, "toe_len": 4.4, "ankle_y0": 3.4,
        "stance_x": 0.4, "walk_foot_x_scale": 0.72,
        "walk_stride": 11.4, "walk_lift": 4.8, "walk_bob": 1.4, "walk_arm_amp": 19.0,
        "front_stride_scale": 0.68, "front_lift_scale": 0.72,
        "run_stride": 14.5, "run_lift": 8.8, "run_bob": 2.8, "run_lean": 12.5, "run_arm_amp": 36.0,
        "idle_stagger": 2.2, "idle_bob": 1.3,
        "crease_dz": 2.6,
        "eye_h": 3, "eye_w": 2,
        "eye_rel": {
            0: [(-4, 1), (2, 1)],
            1: [(1, 1), (5, 0)],
            2: [(6, 0)],
            6: [(-7, 0)],
            7: [(-2, 1), (-6, 0)],
        },
    },
}

ALL_ARCHETYPES: list[str] = list(ARCHETYPES.keys())

ARCH_SPEC: dict[str, dict[str, int]] = {
    aid: {"cell": int(cfg["cell"]), "foot_y": int(cfg["foot_y"])}
    for aid, cfg in ARCHETYPES.items()
}

ARCH_GRID_1X4: dict[str, dict[str, Any]] = {
    aid: {
        "cell": int(cfg["cell"]),
        "foot_y": int(cfg["foot_y"]),
        "grid": cfg["nb3_grid"],
        "centers": list(cfg["nb3_centers"]),
        "x_bounds": list(cfg["nb3_x_bounds"]),
        "base_y": int(cfg["nb3_base_y"]),
        "scale": int(cfg["nb3_scale_1x4"]),
        "card_size": cfg["card_size_1x4"],
    }
    for aid, cfg in ARCHETYPES.items()
}

ARCH_GRID_2X4: dict[str, dict[str, Any]] = {
    aid: {
        "cell": int(cfg["cell"]),
        "foot_y": int(cfg["foot_y"]),
        "grid": cfg["nb3_grid_2x4"],
        "centers": list(cfg["nb3_centers_2x4"]),
        "x_bounds": list(cfg["nb3_x_bounds_2x4"]),
        "y_bounds": list(cfg["nb3_y_bounds_2x4"]),
        "row_base_y": list(cfg["nb3_row_base_y_2x4"]),
        "scale": int(cfg["nb3_scale_2x4"]),
        "card_size": cfg["card_size_2x4"],
    }
    for aid, cfg in ARCHETYPES.items()
    if cfg.get("nb3_grid_2x4") is not None
}


# ==============================================================================
# All 17 Action Definitions (14 Universal Everyday + 3 Medieval RPG)
# Reference pose coordinates are authored in canonical `oakhaven_96` space
# (leg_rest = 27.4, arm_reach = 21.6) and scaled cleanly for any archetype!
# ==============================================================================

ACTION_REF_LEG_REST = 30.8 - 3.4   # oakhaven_96 hip_y - ankle_y0 = 27.4
ACTION_REF_ARM_REACH = 11.2 + 10.4  # oakhaven_96 upper_arm + fore_arm = 21.6

ACTION_SPECS: list[dict[str, Any]] = [
    # --- 14 Universal Everyday Actions ---
    {
        "id": "uni_sleep_bed",
        "label": "🛏️ Sleep in Bed (Breathing)",
        "enLabel": "Sleep in Bed (Breathing)",
        "ruLabel": "Сон в кровати (дыхание)",
        "cat": "sit",
        "heightMode": "lie",
        "dirs": 2,
        "propScope": "none",
        "customRenderer": "sleep_bed",
    },
    {
        "id": "uni_nap_desk",
        "label": "💤 Nap on Desk",
        "enLabel": "Nap on Desk",
        "ruLabel": "Дрёма за столом",
        "cat": "sit",
        "heightMode": "sit",
        "dirs": 4,
        "propScope": "none",
        "frames": [
            {
                "seated": True, "bob": 0.0, "lean_deg": 24.0, "head_lean_extra": 10.0,
                "head_shift": (0.0, -3.5, 4.5), "eye_mode": "closed", "eye_dy_extra": 1,
                "r_hand_rel": (8.0, -5.0, 12.5), "l_hand_rel": (-6.0, -5.5, 13.5),
                "r_pole": (-0.9, -0.3, 0.2), "l_pole": (0.9, -0.3, 0.2),
            },
            {
                "seated": True, "bob": 0.7, "lean_deg": 23.0, "head_lean_extra": 9.5,
                "head_shift": (0.0, -3.0, 4.3), "eye_mode": "closed", "eye_dy_extra": 1,
                "r_hand_rel": (8.0, -5.4, 12.5), "l_hand_rel": (-6.0, -5.8, 13.5),
                "r_pole": (-0.9, -0.3, 0.2), "l_pole": (0.9, -0.3, 0.2),
            },
            {
                "seated": True, "bob": 1.1, "lean_deg": 22.0, "head_lean_extra": 9.0,
                "head_shift": (0.0, -2.7, 4.1), "eye_mode": "closed", "eye_dy_extra": 1,
                "r_hand_rel": (8.0, -5.7, 12.5), "l_hand_rel": (-6.0, -6.0, 13.5),
                "r_pole": (-0.9, -0.3, 0.2), "l_pole": (0.9, -0.3, 0.2),
            },
            {
                "seated": True, "bob": 0.4, "lean_deg": 23.5, "head_lean_extra": 9.8,
                "head_shift": (0.0, -3.2, 4.4), "eye_mode": "closed", "eye_dy_extra": 1,
                "r_hand_rel": (8.0, -5.2, 12.5), "l_hand_rel": (-6.0, -5.6, 13.5),
                "r_pole": (-0.9, -0.3, 0.2), "l_pole": (0.9, -0.3, 0.2),
            },
        ],
    },
    {
        "id": "uni_chat",
        "label": "💬 Casual Conversation",
        "enLabel": "Casual Conversation",
        "ruLabel": "Обычный разговор",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 4,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 2.0, "twist_deg": 0.0,
                "r_hand_rel": (2.5, -14.5, 6.5), "l_hand_rel": (1.0, -17.0, 3.0),
            },
            {
                "bob": 0.8, "lean_deg": 3.5, "twist_deg": -7.0,
                "r_hand_rel": (2.0, -13.5, 7.5), "l_hand_rel": (4.0, -4.0, 14.5),
                "l_pole": (0.7, -0.8, -0.2),
            },
            {
                "bob": 0.4, "lean_deg": 4.0, "twist_deg": 8.0,
                "r_hand_rel": (4.5, -7.5, 13.5), "l_hand_rel": (2.5, -9.5, 14.0),
                "r_pole": (-0.8, -0.7, -0.2), "l_pole": (0.8, -0.6, -0.2),
            },
            {
                "bob": 0.0, "lean_deg": 2.0, "twist_deg": -2.0,
                "r_hand_rel": (2.0, -15.0, 6.0), "l_hand_rel": (1.5, -16.5, 4.0),
            },
        ],
    },
    {
        "id": "uni_argue",
        "label": "💢 Heated Argument",
        "enLabel": "Heated Argument",
        "ruLabel": "Горячий спор",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 4,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 4.0, "twist_deg": 4.0,
                "r_hand_rel": (3.2, -14.0, 2.0), "l_hand_rel": (-3.0, -14.0, 2.0),
                "r_pole": (-1.0, 0.0, -0.3), "l_pole": (1.0, 0.0, -0.3),
            },
            {
                "bob": 0.6, "lean_deg": 8.5, "twist_deg": 11.0,
                "r_hand_rel": (3.5, -4.5, 16.0), "l_hand_rel": (-3.0, -14.0, 2.0),
                "r_pole": (-0.7, -0.6, -0.3), "l_pole": (1.0, 0.0, -0.3),
            },
            {
                "bob": 1.0, "lean_deg": 6.0, "twist_deg": -7.5,
                "r_hand_rel": (-7.5, -9.5, 10.0), "l_hand_rel": (6.8, -6.5, 12.2),
                "r_pole": (-0.8, -0.6, -0.4), "l_pole": (0.8, -0.6, -0.4),
            },
            {
                "bob": 0.0, "lean_deg": 4.0, "twist_deg": 2.0,
                "r_hand_rel": (3.2, -14.0, 2.5), "l_hand_rel": (-2.0, -15.5, 3.0),
                "r_pole": (-1.0, 0.0, -0.3), "l_pole": (0.9, -0.2, -0.3),
            },
        ],
    },
    {
        "id": "uni_happy",
        "label": "🎉 Happy Cheer / Jump",
        "enLabel": "Happy Cheer / Jump",
        "ruLabel": "Радостный прыжок и восторг",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "none",
        "frames": [
            {
                "bob": -3.2, "lean_deg": 8.0, "stance_spread": 1.2,
                "r_hand_rel": (2.5, -10.0, 10.5), "l_hand_rel": (2.0, -8.5, 12.0),
                "r_pole": (-0.9, -0.6, -0.4), "l_pole": (0.9, -0.6, -0.4),
            },
            {
                "bob": 4.2, "lean_deg": -4.0, "r_foot_lift": 5.2, "l_foot_lift": 5.2,
                "r_hand_rel": (-6.5, 13.8, 4.5), "l_hand_rel": (5.8, 14.2, 5.2),
                "r_pole": (-0.9, -0.4, -0.3), "l_pole": (0.9, -0.4, -0.3),
            },
            {
                "bob": 1.2, "lean_deg": 3.0, "r_foot_lift": 1.0, "l_foot_lift": 1.0,
                "r_hand_rel": (3.0, -2.0, 14.0), "l_hand_rel": (-2.0, -1.5, 14.5),
                "r_pole": (-0.8, -0.7, -0.2), "l_pole": (0.8, -0.7, -0.2),
            },
            {
                "bob": -1.8, "lean_deg": 5.0, "stance_spread": 1.0,
                "r_hand_rel": (1.5, -10.5, 9.5), "l_hand_rel": (3.5, -7.5, 12.5),
                "r_pole": (-0.9, -0.6, -0.4), "l_pole": (0.9, -0.6, -0.4),
            },
        ],
    },
    {
        "id": "uni_toast_tea",
        "label": "🍵 Seated Tea Toast",
        "enLabel": "Seated Tea Toast",
        "ruLabel": "Чайный тост за столом",
        "cat": "sit",
        "heightMode": "sit",
        "dirs": 4,
        "propScope": "handheld",
        "frames": [
            {
                "seated": True, "bob": 0.0, "lean_deg": 3.0,
                "r_hand_rel": (5.5, -10.5, 11.5), "l_hand_rel": (-2.0, -14.5, 6.5),
                "prop": {"kind": "teacup", "offset": (0.5, 1.5, 2.2)},
            },
            {
                "seated": True, "bob": 0.8, "lean_deg": 6.0, "twist_deg": 8.0,
                "r_hand_rel": (9.0, 3.5, 17.8), "l_hand_rel": (-1.5, -14.5, 6.0),
                "r_pole": (-0.6, -0.8, -0.2),
                "prop": {"kind": "teacup", "offset": (0.8, 1.8, 2.6)},
            },
            {
                "seated": True, "bob": 0.4, "lean_deg": -3.0, "head_lean_extra": -6.0, "eye_mode": "closed",
                "r_hand_rel": (8.0, 6.5, 11.0), "l_hand_rel": (-2.0, -14.5, 6.5),
                "r_pole": (-0.8, -0.7, 0.2),
                "prop": {"kind": "teacup", "offset": (1.0, 1.4, 1.6)},
            },
            {
                "seated": True, "bob": 0.0, "lean_deg": 3.0,
                "r_hand_rel": (5.5, -10.5, 11.5), "l_hand_rel": (-2.0, -14.5, 6.5),
                "prop": {"kind": "teacup", "offset": (0.5, 1.5, 2.2)},
            },
        ],
    },
    {
        "id": "uni_eat_bowl",
        "label": "🍚 Seated Eating Bowl",
        "enLabel": "Seated Eating Bowl",
        "ruLabel": "Еда из миски за столом",
        "cat": "sit",
        "heightMode": "sit",
        "dirs": 4,
        "propScope": "handheld",
        "frames": [
            {
                "seated": True, "bob": 0.0, "lean_deg": 5.0,
                "l_hand_rel": (-3.5, -11.0, 12.0), "r_hand_rel": (6.0, -8.5, 11.5),
                "prop": {"kind": "bowl_utensil", "utensil_vec": (3.2, -2.5, 2.6)},
            },
            {
                "seated": True, "bob": 0.5, "lean_deg": 7.0,
                "l_hand_rel": (-3.5, -10.5, 12.2), "r_hand_rel": (7.0, -1.5, 12.5),
                "r_pole": (-0.8, -0.6, 0.1),
                "prop": {"kind": "bowl_utensil", "utensil_vec": (2.5, 2.2, 2.2)},
            },
            {
                "seated": True, "bob": 0.3, "lean_deg": 3.0, "head_lean_extra": 4.0,
                "l_hand_rel": (-3.5, -10.8, 12.0), "r_hand_rel": (7.8, 4.5, 10.5),
                "r_pole": (-0.85, -0.5, 0.2),
                "prop": {"kind": "bowl_utensil", "utensil_vec": (1.8, 2.4, 1.2)},
            },
            {
                "seated": True, "bob": 0.0, "lean_deg": 5.0,
                "l_hand_rel": (-3.5, -11.0, 12.0), "r_hand_rel": (6.0, -8.5, 11.5),
                "prop": {"kind": "bowl_utensil", "utensil_vec": (3.2, -2.5, 2.6)},
            },
        ],
    },
    {
        "id": "uni_snack",
        "label": "🍡 Standing Snack",
        "enLabel": "Standing Snack",
        "ruLabel": "Перекус на ходу",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "handheld",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (6.5, -10.5, 10.5), "l_hand_rel": (0.5, -17.5, 2.0),
                "prop": {"kind": "snack"},
            },
            {
                "bob": 0.5, "lean_deg": 1.0, "head_lean_extra": 4.0,
                "r_hand_rel": (8.0, 4.0, 10.5), "l_hand_rel": (0.5, -17.5, 2.0),
                "r_pole": (-0.85, -0.6, 0.1),
                "prop": {"kind": "snack"},
            },
            {
                "bob": 0.8, "lean_deg": 0.0, "head_lean_extra": -2.0,
                "r_hand_rel": (6.5, -5.5, 11.0), "l_hand_rel": (0.5, -17.5, 2.0),
                "prop": {"kind": "snack"},
            },
            {
                "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (6.5, -10.5, 10.5), "l_hand_rel": (0.5, -17.5, 2.0),
                "prop": {"kind": "snack"},
            },
        ],
    },
    {
        "id": "uni_surprised",
        "label": "❗ Surprised Startle",
        "enLabel": "Surprised Startle",
        "ruLabel": "Удивление и испуг",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 0.0,
                "r_hand_rel": (-1.5, -17.5, 2.0), "l_hand_rel": (1.5, -17.5, 2.0),
            },
            {
                "bob": -1.6, "lean_deg": -10.0, "stance_spread": 1.4, "r_leg_fwd": -3.2, "l_leg_fwd": 3.5,
                "r_hand_rel": (4.5, 1.0, 12.5), "l_hand_rel": (2.5, 2.5, 14.5),
                "r_pole": (-0.9, -0.6, -0.3), "l_pole": (0.9, -0.6, -0.3),
            },
            {
                "bob": -2.6, "lean_deg": -13.0, "stance_spread": 1.8, "r_leg_fwd": -3.8, "l_leg_fwd": 4.2,
                "r_hand_rel": (3.0, -1.5, 13.5), "l_hand_rel": (4.0, 0.5, 15.0),
                "r_pole": (-0.9, -0.6, -0.3), "l_pole": (0.9, -0.6, -0.3),
            },
            {
                "bob": -0.8, "lean_deg": -4.0, "stance_spread": 0.8,
                "r_hand_rel": (2.0, -10.5, 10.5), "l_hand_rel": (2.5, -10.0, 11.5),
            },
        ],
    },
    {
        "id": "uni_sad_sigh",
        "label": "😔 Sad Sigh",
        "enLabel": "Sad Sigh",
        "ruLabel": "Грустный вздох",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (-1.5, -17.5, 2.0), "l_hand_rel": (1.5, -17.5, 2.0),
            },
            {
                "bob": -0.8, "lean_deg": 5.0, "head_lean_extra": 7.0, "eye_mode": "closed", "eye_dy_extra": 1,
                "r_hand_rel": (8.0, 4.5, 10.0), "l_hand_rel": (1.0, -17.5, 2.0),
                "r_pole": (-0.8, -0.5, 0.2),
            },
            {
                "bob": -2.5, "lean_deg": 12.0, "head_lean_extra": 12.0, "eye_mode": "closed", "eye_dy_extra": 2,
                "r_hand_rel": (0.5, -18.5, 4.5), "l_hand_rel": (-0.5, -18.5, 4.5),
            },
            {
                "bob": -0.4, "lean_deg": 3.0,
                "r_hand_rel": (-1.5, -17.5, 2.5), "l_hand_rel": (1.5, -17.5, 2.5),
            },
        ],
    },
    {
        "id": "uni_bow_greet",
        "label": "🙏 Respectful Bow / Salute",
        "enLabel": "Respectful Bow / Salute",
        "ruLabel": "Почтительный поклон",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 1.0,
                "r_hand_rel": (-1.5, -17.5, 2.0), "l_hand_rel": (1.5, -17.5, 2.0),
            },
            {
                "bob": -0.4, "lean_deg": 5.0,
                "r_hand_rel": (8.5, -6.5, 11.5), "l_hand_rel": (-8.5, -6.5, 11.5),
                "r_pole": (-0.9, -0.4, -0.2), "l_pole": (0.9, -0.4, -0.2),
            },
            {
                "bob": -2.6, "lean_deg": 24.0, "head_lean_extra": 8.0, "eye_dy_extra": 1,
                "r_hand_rel": (8.5, -8.5, 12.5), "l_hand_rel": (-8.5, -8.5, 12.5),
                "r_pole": (-0.9, -0.4, -0.2), "l_pole": (0.9, -0.4, -0.2),
            },
            {
                "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (1.5, -16.0, 5.5), "l_hand_rel": (1.0, -16.5, 5.0),
            },
        ],
    },
    {
        "id": "uni_wave_beckon",
        "label": "👋 Wave & Beckon",
        "enLabel": "Wave & Beckon",
        "ruLabel": "Приветственный взмах рукой",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 1.0,
                "r_hand_rel": (-10.0, 10.5, 5.5), "l_hand_rel": (1.5, -17.5, 2.0),
                "r_pole": (-0.9, -0.6, -0.2),
            },
            {
                "bob": 0.8, "lean_deg": 0.0,
                "r_hand_rel": (-11.0, 14.0, 4.5), "l_hand_rel": (1.5, -17.5, 2.0),
                "r_pole": (-0.9, -0.5, -0.2),
            },
            {
                "bob": 0.4, "lean_deg": 2.0,
                "r_hand_rel": (-2.0, 13.5, 8.5), "l_hand_rel": (1.5, -17.5, 2.0),
                "r_pole": (-0.9, -0.4, 0.2),
            },
            {
                "bob": 0.0, "lean_deg": 1.0,
                "r_hand_rel": (-10.5, 12.0, 5.0), "l_hand_rel": (1.5, -17.5, 2.0),
                "r_pole": (-0.9, -0.6, -0.2),
            },
        ],
    },
    {
        "id": "uni_stretch_yawn",
        "label": "🥱 Stretch & Yawn",
        "enLabel": "Stretch & Yawn",
        "ruLabel": "Потягивание и зевота",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "none",
        "frames": [
            {
                "bob": -0.6, "lean_deg": 3.0,
                "r_hand_rel": (3.0, -9.5, 11.5), "l_hand_rel": (2.5, -8.5, 12.5),
            },
            {
                "bob": 1.4, "lean_deg": -5.0,
                "r_hand_rel": (-5.5, 14.5, 3.0), "l_hand_rel": (5.5, 14.5, 3.0),
                "r_pole": (-0.9, -0.3, -0.2), "l_pole": (0.9, -0.3, -0.2),
            },
            {
                "bob": 1.5, "lean_deg": -9.0, "head_lean_extra": -7.0, "eye_mode": "closed",
                "r_hand_rel": (-9.5, 12.0, -1.5), "l_hand_rel": (9.2, 12.5, -1.0),
                "r_pole": (-0.9, -0.4, -0.3), "l_pole": (0.9, -0.4, -0.3),
            },
            {
                "bob": 0.0, "lean_deg": 1.0,
                "r_hand_rel": (-1.5, -17.5, 2.5), "l_hand_rel": (1.5, -17.5, 2.5),
            },
        ],
    },
    {
        "id": "uni_clap_cheer",
        "label": "👏 Clap & Applaud",
        "enLabel": "Clap & Applaud",
        "ruLabel": "Аплодисменты и одобрение",
        "cat": "idle",
        "heightMode": "stand",
        "dirs": 4,
        "propScope": "none",
        "frames": [
            {
                "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (3.5, -7.5, 14.5), "l_hand_rel": (-1.5, -7.5, 14.5),
                "r_pole": (-0.9, -0.5, -0.2), "l_pole": (0.9, -0.5, -0.2),
            },
            {
                "bob": 0.9, "lean_deg": 4.0,
                "r_hand_rel": (9.5, -6.0, 13.0), "l_hand_rel": (-9.5, -6.0, 13.0),
                "r_pole": (-0.9, -0.5, -0.2), "l_pole": (0.9, -0.5, -0.2),
            },
            {
                "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (2.0, -8.0, 14.5), "l_hand_rel": (1.5, -8.0, 14.5),
                "r_pole": (-0.9, -0.5, -0.2), "l_pole": (0.9, -0.5, -0.2),
            },
            {
                "bob": 0.9, "lean_deg": 4.0,
                "r_hand_rel": (9.5, -6.0, 13.0), "l_hand_rel": (-9.5, -6.0, 13.0),
                "r_pole": (-0.9, -0.5, -0.2), "l_pole": (0.9, -0.5, -0.2),
            },
        ],
    },
    # --- 3 Medieval RPG 2-Bone IK Actions ---
    {
        "id": "rpg_sit_chair",
        "label": "🪑 Seated in Chair (Breathing)",
        "enLabel": "Seated in Chair (Breathing)",
        "ruLabel": "Отдых на стуле (дыхание)",
        "cat": "sit",
        "heightMode": "sit",
        "dirs": 4,
        "propScope": "none",
        "frames": [
            {
                "seated": True, "bob": 0.0, "lean_deg": 2.0,
                "r_hand_rel": (1.6, -15.5, 9.0), "l_hand_rel": (-1.6, -15.5, 9.0),
                "r_pole": (-0.9, -0.4, -0.45), "l_pole": (0.9, -0.4, -0.45),
            },
            {
                "seated": True, "bob": 0.7, "lean_deg": 1.2,
                "r_hand_rel": (1.6, -16.0, 9.2), "l_hand_rel": (-1.6, -16.0, 9.2),
                "r_pole": (-0.9, -0.4, -0.45), "l_pole": (0.9, -0.4, -0.45),
            },
            {
                "seated": True, "bob": 1.1, "lean_deg": 0.5,
                "r_hand_rel": (1.6, -16.3, 9.3), "l_hand_rel": (-1.6, -16.3, 9.3),
                "r_pole": (-0.9, -0.4, -0.45), "l_pole": (0.9, -0.4, -0.45),
            },
            {
                "seated": True, "bob": 0.4, "lean_deg": 1.6,
                "r_hand_rel": (1.6, -15.7, 9.1), "l_hand_rel": (-1.6, -15.7, 9.1),
                "r_pole": (-0.9, -0.4, -0.45), "l_pole": (0.9, -0.4, -0.45),
            },
        ],
    },
    {
        "id": "rpg_forge_hammer",
        "label": "🔨 Blacksmith Forge Hammer Strike",
        "enLabel": "Blacksmith Forge Hammer Strike",
        "ruLabel": "Ковка молотом у наковальни",
        "cat": "craft",
        "heightMode": "stand",
        "dirs": 2,
        "propScope": "handheld",
        "frames": [
            {
                "bob": -0.8, "lean_deg": 5.0, "twist_deg": -5.0,
                "stance_spread": 1.6, "r_leg_fwd": -3.2, "l_leg_fwd": 3.8,
                "r_hand_rel": (-5.0, -3.0, 14.5), "l_hand_rel": (-1.0, -12.5, 11.0),
                "r_pole": (-0.9, -0.5, -0.3), "l_pole": (0.85, -0.5, -0.2),
                "prop": {
                    "kind": "forge_hammer",
                    "handle_dir": (-0.15, 0.88, 0.45),
                    "head_axis": (0.0, -0.45, 0.89),
                    "handle_len": 14.0,
                },
            },
            {
                "bob": 1.0, "lean_deg": -6.0, "twist_deg": -15.0,
                "stance_spread": 1.8, "r_leg_fwd": -3.6, "l_leg_fwd": 3.8,
                "r_hand_rel": (-7.2, 13.8, 1.5), "l_hand_rel": (-1.0, -12.5, 11.0),
                "r_pole": (-0.9, -0.35, -0.35), "l_pole": (0.85, -0.5, -0.2),
                "prop": {
                    "kind": "forge_hammer",
                    "handle_dir": (-0.28, 0.86, -0.42),
                    "head_axis": (0.0, 0.44, 0.90),
                    "handle_len": 12.8,
                },
            },
            {
                "bob": -2.8, "lean_deg": 16.0, "twist_deg": 13.0,
                "stance_spread": 2.0, "r_leg_fwd": -3.4, "l_leg_fwd": 4.4,
                "r_hand_rel": (2.5, -9.8, 16.0), "l_hand_rel": (-2.0, -13.0, 10.5),
                "r_pole": (-0.85, -0.4, -0.3), "l_pole": (0.85, -0.5, -0.2),
                "prop": {
                    "kind": "forge_hammer",
                    "handle_dir": (0.0, -0.18, 0.98),
                    "head_axis": (0.0, -0.98, -0.18),
                    "handle_len": 13.2,
                },
            },
            {
                "bob": -1.2, "lean_deg": 8.0, "twist_deg": 4.0,
                "stance_spread": 1.7, "r_leg_fwd": -3.2, "l_leg_fwd": 4.0,
                "r_hand_rel": (-2.5, 1.5, 14.5), "l_hand_rel": (-1.0, -12.5, 11.0),
                "r_pole": (-0.9, -0.5, -0.3), "l_pole": (0.85, -0.5, -0.2),
                "prop": {
                    "kind": "forge_hammer",
                    "handle_dir": (-0.12, 0.74, 0.66),
                    "head_axis": (0.0, -0.66, 0.75),
                    "handle_len": 13.8,
                },
            },
        ],
    },
    {
        "id": "rpg_write_alchemy",
        "label": "🧪 Scholar Writing & Inspecting Vial",
        "enLabel": "Scholar Writing & Inspecting Vial",
        "ruLabel": "Письмо пером и алхимия",
        "cat": "craft",
        "heightMode": "sit",
        "dirs": 4,
        "propScope": "handheld",
        "frames": [
            {
                "seated": True, "bob": 0.0, "lean_deg": 10.0, "head_lean_extra": 6.0,
                "r_hand_rel": (2.5, -10.0, 15.0), "l_hand_rel": (-1.5, -9.5, 12.5),
                "r_pole": (-0.85, -0.4, -0.2), "l_pole": (0.85, -0.4, -0.2),
                "prop": {
                    "kind": "quill_vial",
                    "quill_tip": (1.2, -4.0, 3.6),
                    "quill_top": (-4.5, 9.8, 2.6),
                    "vial_offset": (0.0, 2.2, 2.2),
                },
            },
            {
                "seated": True, "bob": 0.4, "lean_deg": 11.0, "head_lean_extra": 6.5, "twist_deg": 4.0,
                "r_hand_rel": (5.2, -9.2, 15.5), "l_hand_rel": (-1.0, -7.5, 13.2),
                "r_pole": (-0.85, -0.4, -0.2), "l_pole": (0.85, -0.4, -0.2),
                "prop": {
                    "kind": "quill_vial",
                    "quill_tip": (1.5, -3.8, 3.8),
                    "quill_top": (-4.8, 9.6, 2.4),
                    "vial_offset": (0.2, 2.4, 2.4),
                },
            },
            {
                "seated": True, "bob": 0.8, "lean_deg": 4.0, "head_lean_extra": -2.0, "twist_deg": -6.0,
                "r_hand_rel": (2.0, -10.0, 14.2), "l_hand_rel": (-1.5, 2.8, 14.5),
                "r_pole": (-0.85, -0.4, -0.2), "l_pole": (0.8, -0.6, -0.1),
                "prop": {
                    "kind": "quill_vial",
                    "quill_tip": (1.0, -3.5, 3.2),
                    "quill_top": (-4.2, 9.8, 2.4),
                    "vial_offset": (0.0, 2.8, 2.2),
                },
            },
            {
                "seated": True, "bob": 0.3, "lean_deg": 8.5, "head_lean_extra": 5.0,
                "r_hand_rel": (1.0, -9.0, 14.5), "l_hand_rel": (-1.5, -9.0, 12.8),
                "r_pole": (-0.85, -0.4, -0.2), "l_pole": (0.85, -0.4, -0.2),
                "prop": {
                    "kind": "quill_vial",
                    "quill_tip": (1.0, -4.0, 3.5),
                    "quill_top": (-4.4, 9.8, 2.6),
                    "vial_offset": (0.0, 2.2, 2.2),
                },
            },
        ],
    },
]
