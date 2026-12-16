"""Tests for specs, 2-Bone IK math, rasterizer edge safety, and rebuilt mannequin library."""

from __future__ import annotations

import importlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageFont

from pixel_character_craft.catalog import build_library
from pixel_character_craft.mannequins import build_locomotion_frame
from pixel_character_craft.math3d import solve_2bone_ik_yz, solve_arm_ik_3d, v_norm, v_sub
from pixel_character_craft.qc import measure_strip_qc
from pixel_character_craft.raster import PixelZCanvas, load_font
from pixel_character_craft.specs import (
    ACTION_SPECS,
    ALL_ARCHETYPES,
    ALL_FACING_DIRS_CANONICAL_ORDER,
    ARCH_HEAD_RATIO,
    ARCHETYPES,
    COL_LEFT,
    COL_OUTLINE,
    COL_RIGHT,
    MANNEQUIN_PERSPECTIVES,
    PERSPECTIVE_SPECS,
    PID_CHEST,
    PID_L_ARM,
    PID_L_LEG,
    PID_R_ARM,
    PID_R_LEG,
    build_dir_to_row_map,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
MAN_ROOT = REPO_ROOT / "mannequins"


def test_all_5_archetypes_specs_and_integer_scales() -> None:
    assert ALL_ARCHETYPES == ["chibi_32", "cozy_48", "studio_64", "oakhaven_96", "heroic_128"]
    assert ARCHETYPES["cozy_48"]["foot_y"] == 40
    assert isinstance(ARCHETYPES["cozy_48"]["foot_y"], int)
    assert ARCH_HEAD_RATIO[96] == pytest.approx(0.34)

    for aid, cfg in ARCHETYPES.items():
        assert isinstance(cfg["foot_y"], int), f"{aid} foot_y must be exact int"
        gw, gh = cfg["nb3_grid"]
        cw, ch = cfg["card_size_1x4"]
        sc1 = cfg["nb3_scale_1x4"]
        assert (cw, ch) == (gw * sc1, gh * sc1), f"{aid} 1x4 non-integer scale"
        assert sc1 >= 10, f"{aid} 1x4 pixel scale must be >=10x"
        if cfg["nb3_grid_2x4"] is not None:
            gw2, gh2 = cfg["nb3_grid_2x4"]
            cw2, ch2 = cfg["card_size_2x4"]
            sc2 = cfg["nb3_scale_2x4"]
            assert (cw2, ch2) == (gw2 * sc2, gh2 * sc2), f"{aid} 2x4 non-integer scale"
            assert sc2 >= 10, f"{aid} 2x4 pixel scale must be >=10x"

    # chibi_32 1x4 must be exact 1920x1080 (20x integer scale, exact 16:9!)
    assert ARCHETYPES["chibi_32"]["card_size_1x4"] == (1920, 1080)
    assert ARCHETYPES["oakhaven_96"]["card_size_1x4"] == (2688, 1512)
    assert ARCHETYPES["oakhaven_96"]["card_size_2x4"] == (2400, 1800)


def test_perspectives_and_symmetric_topdown4_dir_to_row() -> None:
    assert set(PERSPECTIVE_SPECS.keys()) == {"iso8", "iso8_full", "topdown4", "action2", "action4"}
    assert len(ACTION_SPECS) == 17
    ids = {a["id"] for a in ACTION_SPECS}
    assert {"rpg_sit_chair", "rpg_forge_hammer", "rpg_write_alchemy"}.issubset(ids)

    td = build_dir_to_row_map("topdown4")
    assert set(td.keys()) == set(ALL_FACING_DIRS_CANONICAL_ORDER)
    # P1-6 #8: Cleanly mirror-symmetric mapping (S=0, E/SE=1, N/NE/NW=2, W/SW=3)
    assert td == {
        "south": 0,
        "southEast": 1,
        "east": 1,
        "northEast": 2,
        "north": 2,
        "northWest": 2,
        "west": 3,
        "southWest": 3,
    }


def test_zero_import_time_makedirs_side_effects(monkeypatch: pytest.MonkeyPatch) -> None:
    """P1-3 #1: Importing package modules & tools shims must NEVER invoke os.makedirs."""
    def _forbid_makedirs(*args, **kwargs):
        raise AssertionError(f"Unexpected import-time os.makedirs({args}, {kwargs})")

    monkeypatch.setattr(os, "makedirs", _forbid_makedirs)
    for mod_name in (
        "pixel_character_craft.specs",
        "pixel_character_craft.math3d",
        "pixel_character_craft.raster",
        "pixel_character_craft.color",
        "pixel_character_craft.mannequins",
        "pixel_character_craft.catalog",
        "pixel_character_craft.qc",
        "pixel_character_craft.stabilize",
        "pixel_character_craft.extract",
        "pixel_character_craft.idle_synth",
        "pixel_character_craft.assemble",
        "pixel_character_craft.importers.glb_retarget",
        "pixel_character_craft.importers.bvh_retarget",
        "pixel_character_craft.importers.cc0_library",
        "pixel_character_craft.importers.landmark_retarget",
        "pixel_character_craft.importers.cmu_mocap",
    ):
        mod = importlib.import_module(mod_name)
        importlib.reload(mod)

    # Also verify tools/build_mannequin_library.py shim triggers zero makedirs on reload
    tools_dir = str(REPO_ROOT / "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    shim = importlib.import_module("build_mannequin_library")
    importlib.reload(shim)


def test_cross_platform_font_loader_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """P1-3 #2: load_font must gracefully fall back to ImageFont.load_default() when no system fonts exist."""
    import pixel_character_craft.raster as raster_mod

    monkeypatch.setattr(raster_mod, "_CANDIDATE_FONTS", ("/nonexistent/font/does_not_exist.ttf",))
    font = load_font(14)
    assert isinstance(font, (ImageFont.ImageFont, ImageFont.FreeTypeFont))


@pytest.mark.parametrize(
    "hip,ankle,L1,L2",
    [
        ((0.0, 20.0, 0.0), (0.0, 3.0, 6.0), 10.0, 9.0),        # normal reachable
        ((0.0, 20.0, 0.0), (0.0, -50.0, 20.0), 10.0, 9.0),     # over-extended (d > max_d)
        ((0.0, 20.0, 0.0), (0.0, 19.6, 0.2), 10.0, 9.0),       # over-compressed (d < min_d)
        ((0.0, 20.0, 0.0), (0.0, 20.0, 0.0), 10.0, 9.0),       # degenerate (d_orig == 0)
        ((0.0, 20.0, 0.0), (0.0, 20.0, 1e-9), 10.0, 10.0),     # near-zero equal bones
    ],
)
def test_solve_2bone_ik_yz_exact_bone_lengths(hip, ankle, L1, L2) -> None:
    """P1-3 #3: Exact sagittal bone length preservation across normal, compressed, stretched & degenerate targets."""
    knee, ankle_out = solve_2bone_ik_yz(hip, ankle, L1, L2)
    d1 = math.hypot(knee[1] - hip[1], knee[2] - hip[2])
    d2 = math.hypot(ankle_out[1] - knee[1], ankle_out[2] - knee[2])
    assert d1 == pytest.approx(L1, abs=1e-6)
    assert d2 == pytest.approx(L2, abs=1e-6)


def test_solve_arm_ik_3d_exact_bone_lengths() -> None:
    sh = (-10.0, 50.0, 0.0)
    for tgt in ((-12.0, 35.0, 8.0), (-10.0, 50.0, 0.0), (-50.0, 10.0, 40.0), (-10.0, 49.8, 0.1)):
        el, hand = solve_arm_ik_3d(sh, tgt, 11.2, 10.4, (-0.85, -0.45, -0.45))
        assert v_norm(v_sub(el, sh)) == pytest.approx(11.2, abs=1e-5)
        assert v_norm(v_sub(hand, el)) == pytest.approx(10.4, abs=1e-5)


def test_finalize_pixel_art_zero_edge_wraparound() -> None:
    """P1-3 #5: Pixels at row 0 / col 0 must NOT wrap outlines onto opposite edges row H-1 / col W-1."""
    cv = PixelZCanvas(32, 27, 0.4472)
    # Paint a 3x3 solid block anchored right at the top-left corner (x=0..2, y=0..2)
    cv.pbuf[0:3, 0:3] = PID_CHEST
    cv.zbuf[0:3, 0:3] = 10.0
    cv.cbuf[0:3, 0:3] = COL_RIGHT
    cfg = ARCHETYPES["chibi_32"]
    im = cv.finalize_pixel_art(4, (0.0, 19.0, 0.0), math.pi, cfg, eye_mode="none")
    arr = np.array(im)
    # Opposite edges (bottom row 31, right col 31) MUST be completely transparent!
    assert int((arr[31, :, 3] > 0).sum()) == 0, "Outline wrapped around from row 0 to row 31!"
    assert int((arr[:, 31, 3] > 0).sum()) == 0, "Outline wrapped around from col 0 to col 31!"


def test_hip_sway_applied_to_neck_and_trapezius() -> None:
    """P1-3 #4: Walk passing frames with neck_r > 0 render cleanly with symmetric sway between F2 and F6."""
    cfg = ARCHETYPES["heroic_128"]
    f2 = np.array(build_locomotion_frame(cfg, 0.4472, "walk", 2, 0, 0.0))
    f6 = np.array(build_locomotion_frame(cfg, 0.4472, "walk", 6, 0, 0.0))
    # F2 and F6 on South walk are left-right symmetric opposites: neck/upper-chest center X shifts symmetrically!
    ys2, xs2 = np.where(f2[42:56, :, 3] > 0)
    ys6, xs6 = np.where(f6[42:56, :, 3] > 0)
    cx2 = float(np.mean(xs2))
    cx6 = float(np.mean(xs6))
    # Centered symmetrically around 63.5
    assert abs((cx2 + cx6) / 2.0 - 63.5) <= 0.6


def test_rebuilt_mannequin_catalog_and_zero_defect_audit() -> None:
    """Verifies all 5 archetypes + 17 actions (studio_64 & oakhaven_96) have 0 clips, 0 clamps, 0 seams, 0 idle drift."""
    cat = json.loads((MAN_ROOT / "MANNEQUIN_CATALOG.json").read_text(encoding="utf-8"))
    assert cat["schemaVersion"] == 2
    assert set(cat["archetypes"].keys()) == set(ALL_ARCHETYPES)
    assert cat["audit"]["clipFrames"] == 0
    assert cat["audit"]["clampedSlots"] == 0
    assert cat["audit"]["seamTouches"] == 0

    s64_act = json.loads((MAN_ROOT / "actions" / "ACTIONS_CATALOG.json").read_text(encoding="utf-8"))
    oak_act = json.loads((MAN_ROOT / "oakhaven_96" / "actions" / "ACTIONS_CATALOG.json").read_text(encoding="utf-8"))
    assert s64_act["actionCount"] >= 17
    assert oak_act["actionCount"] >= 17
    assert s64_act["actionCount"] == oak_act["actionCount"]
    assert s64_act["nb3CardSize1x4"] == [2560, 1440]
    assert oak_act["nb3CardSize1x4"] == [2688, 1512]

    # Every archetype's idle sheet must have 0px foot drift and floatingFootAlert == False!
    for aid, cfg in ARCHETYPES.items():
        cell = cfg["cell"]
        for pid, pdef in MANNEQUIN_PERSPECTIVES.items():
            idle_arr = np.array(Image.open(MAN_ROOT / aid / pid / "idle.png").convert("RGBA"))
            for r_i in range(len(pdef["dirs"])):
                row = idle_arr[r_i * cell : (r_i + 1) * cell]
                qc = measure_strip_qc(row, cell, neck_rel=cfg["head_ratio"], cycle="idle")
                assert qc["floatingFootAlert"] is False
                assert qc["clipFrames"] == 0
                y1s = [v for v in qc["y1PerFrame"] if v is not None]
                assert max(y1s) - min(y1s) == 0, f"Idle foot drift on {aid}/{pid} row {r_i}: {y1s}"


def test_v52_v53_tuned_specs_and_oakhaven_96_preserved() -> None:
    """Verifies V5.2/V5.3 tuned proportions on studio_64, heroic_128, and proportional oakhaven_96."""
    s64 = ARCHETYPES["studio_64"]
    assert s64["walk_arm_amp"] == pytest.approx(14.5)
    assert s64["front_stride_scale"] == pytest.approx(0.62)
    assert s64["front_lift_scale"] == pytest.approx(0.66)

    h128 = ARCHETYPES["heroic_128"]
    assert h128["sh_y"] == pytest.approx(61.5)
    assert h128["sh_x"] == pytest.approx(9.0)
    assert h128["upper_arm"] == pytest.approx(12.6)
    assert h128["fore_arm"] == pytest.approx(11.8)
    assert h128["arm_ra"] == pytest.approx(3.05)
    assert h128["arm_rb"] == pytest.approx(2.5)
    assert h128["hand_r"] == pytest.approx(2.7)
    assert h128["arm_out_mult"] == pytest.approx(1.15)
    assert h128["walk_arm_amp"] == pytest.approx(14.0)

    oak = ARCHETYPES["oakhaven_96"]
    assert oak["cell"] == 96
    assert oak["upper_arm"] == pytest.approx(11.2)
    assert oak["fore_arm"] == pytest.approx(10.4)
    assert oak["walk_arm_amp"] == pytest.approx(14.5)
    assert oak["front_stride_scale"] == pytest.approx(0.65)
    assert oak["front_lift_scale"] == pytest.approx(0.69)


def test_v53_zero_walk_head_wobble_and_natural_arm_swing() -> None:
    """
    V5.2 + V5.3 Regression:
      - Zero horizontal head wobble (`hip_sway == 0.0`, decoupled `head_lean_deg`) on S/N walk
        across studio_64, oakhaven_96, and heroic_128.
      - Natural curved-elbow asymmetric walk arm swing renders with zero clips and hands outside torso.
    """
    for aid in ("studio_64", "oakhaven_96", "heroic_128"):
        cfg = ARCHETYPES[aid]
        hr = cfg["head_ratio"]
        for dir_num, yaw in ((0, 0.0), (4, 180.0)):
            head_cxs: list[float] = []
            for f_idx in range(8):
                arr = np.array(build_locomotion_frame(cfg, 0.4472, "walk", f_idx, dir_num, yaw))
                ys, xs = np.where(arr[..., 3] > 0)
                y0, y1 = int(ys.min()), int(ys.max())
                hband = max(4, int((y1 - y0) * hr * 0.75))
                _, hxs = np.where(arr[y0 : y0 + hband, :, 3] > 0)
                head_cxs.append(float(hxs.mean()))
            assert max(head_cxs) - min(head_cxs) == pytest.approx(0.0, abs=1e-6), (
                f"{aid} dir={dir_num} head horizontal wobble != 0: {head_cxs}"
            )

        # East walk: verify zero clips across all 8 frames with V5.2 curved-elbow asymmetric swing
        cell = cfg["cell"]
        for f_idx in range(8):
            arr = np.array(build_locomotion_frame(cfg, 0.4472, "walk", f_idx, 2, 90.0))
            ys, xs = np.where(arr[..., 3] > 0)
            assert int(ys.min()) > 0 and int(ys.max()) < cell - 1
            assert int(xs.min()) > 0 and int(xs.max()) < cell - 1


def test_v53_sn_front_back_arm_torso_and_inner_thigh_seams_zero_wraparound() -> None:
    """
    V5.3 S/N Front & Back Symmetry Seam Regression:
      - Pure Front (dir=0) & Back (dir=4) inject crisp 1px arm-torso seams below shoulder line
        and a 1px inner-thigh seam even when Z depth is identical.
      - Strictly zero-padded (`shift_2d`): arm on col 0 NEVER creates a wrap-around seam on chest at col W-1.
      - Side views (dir=2) do NOT inject S/N flat-depth seams.
    """
    cfg = ARCHETYPES["studio_64"]

    def _make_canvas(edge_wrap_test: bool = False) -> PixelZCanvas:
        cv = PixelZCanvas(64, 58, 0.4472)
        if edge_wrap_test:
            # Arm strictly at col 0..2, chest strictly at col 61..63 (same Z depth)
            cv.pbuf[20:34, 0:3] = PID_R_ARM
            cv.zbuf[20:34, 0:3] = 5.0
            cv.cbuf[20:34, 0:3] = COL_RIGHT
            cv.pbuf[20:34, 61:64] = PID_CHEST
            cv.zbuf[20:34, 61:64] = 5.0
            cv.cbuf[20:34, 61:64] = COL_RIGHT
            return cv

        # Flat-Z chest (x=26..37, y=20..35) flanked by R_ARM (x=22..25) and L_ARM (x=38..41)
        cv.pbuf[20:36, 26:38] = PID_CHEST
        cv.zbuf[20:36, 26:38] = 5.0
        cv.cbuf[20:36, 26:38] = COL_RIGHT
        cv.pbuf[20:36, 22:26] = PID_R_ARM
        cv.zbuf[20:36, 22:26] = 5.0
        cv.cbuf[20:36, 22:26] = COL_RIGHT
        cv.pbuf[20:36, 38:42] = PID_L_ARM
        cv.zbuf[20:36, 38:42] = 5.0
        cv.cbuf[20:36, 38:42] = COL_LEFT
        # Flat-Z adjacent legs: R_LEG (x=27..31) touching L_LEG (x=32..36) at y=36..48
        cv.pbuf[36:49, 27:32] = PID_R_LEG
        cv.zbuf[36:49, 27:32] = 5.0
        cv.cbuf[36:49, 27:32] = COL_RIGHT
        cv.pbuf[36:49, 32:37] = PID_L_LEG
        cv.zbuf[36:49, 32:37] = 5.0
        cv.cbuf[36:49, 32:37] = COL_LEFT
        return cv

    outline_rgb = COL_OUTLINE[:3]

    # S (dir=0) and N (dir=4) MUST have symmetric 1px arm-torso seams below sh_cut (y >= 22) + inner thigh seam at x=32
    for dnum, yaw in ((0, 0.0), (4, math.pi)):
        arr = np.array(_make_canvas().finalize_pixel_art(dnum, (0.0, 50.0, 0.0), yaw, cfg, eye_mode="none"))
        # Right arm-torso seam on chest col x=26, Left arm-torso seam on chest col x=37 (below sh_cut=22)
        assert tuple(int(v) for v in arr[28, 26, :3]) == outline_rgb
        assert tuple(int(v) for v in arr[28, 37, :3]) == outline_rgb
        # Shoulder top row y=20 stays smoothly connected (above sh_cut=22)
        assert tuple(int(v) for v in arr[20, 26, :3]) != outline_rgb
        # Inner-thigh 1px seam on L_LEG col x=32
        assert tuple(int(v) for v in arr[42, 32, :3]) == outline_rgb

    # East (dir=2) must NOT trigger S/N flat-depth seams
    arr_e = np.array(_make_canvas().finalize_pixel_art(2, (0.0, 50.0, 0.0), math.pi / 2, cfg, eye_mode="none"))
    assert tuple(int(v) for v in arr_e[28, 26, :3]) != outline_rgb
    assert tuple(int(v) for v in arr_e[42, 32, :3]) != outline_rgb

    # Edge wrap-around safety: arm on col 0 MUST NOT paint a crease seam onto chest at col 63!
    arr_edge = np.array(_make_canvas(edge_wrap_test=True).finalize_pixel_art(0, (0.0, 50.0, 0.0), 0.0, cfg, eye_mode="none"))
    assert tuple(int(v) for v in arr_edge[28, 63, :3]) == COL_RIGHT[:3], "S/N arm seam wrapped around from col 0 to col 63!"


def test_catalog_build_library_preserves_existing_keys_and_actions(tmp_path: Path) -> None:
    """build_library() preserves pre-existing MANNEQUIN_CATALOG.json keys, actions, and merged audit.cardsBuilt."""
    cat_p = tmp_path / "MANNEQUIN_CATALOG.json"
    cat_p.write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "license": "Open Commercial (CC0-1.0 / MIT / Public Domain)",
                "customMeta": "preserve_me",
                "categories": [{"id": "sit_rest", "enLabel": "Sitting & Rest"}],
                "perspectives": {"custom_persp": {"label": "Custom"}},
                "archetypes": {
                    "custom_arch": {"id": "custom_arch", "cell": 64},
                    "oakhaven_96": {
                        "id": "oakhaven_96",
                        "cell": 96,
                        "actionCount": 2,
                        "actions": [
                            {
                                "id": "kk_oak_wave",
                                "ref2CardSE": "oakhaven_96/actions/cards/ref2_kk_oak_wave_SE.png",
                                "stats": {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0},
                            },
                            {
                                "id": "kk_oak_slash",
                                "ref2CardSE": "oakhaven_96/actions/cards/ref2_kk_oak_slash_SE.png",
                                "ref2CardNE": "oakhaven_96/actions/cards/ref2_kk_oak_slash_NE.png",
                                "stats": {"clipFrames": 1, "clampedSlots": 2, "seamTouches": 3},
                            },
                        ],
                    },
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    act_dir = tmp_path / "actions"
    act_dir.mkdir(parents=True, exist_ok=True)
    (act_dir / "ACTIONS_CATALOG.json").write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "license": "Open Commercial (CC0-1.0 / MIT / Public Domain)",
                "categories": [{"id": "sit_rest", "enLabel": "Sitting & Rest"}],
                "actionCount": 2,
                "actions": [
                    {
                        "id": "uni_sleep_bed",
                        "cat": "sit_rest",
                        "source": "Built-in IK",
                        "sourcePack": "builtin_ik",
                        "license": "CC0-1.0",
                        "tags": ["sleep", "сон"],
                    },
                    {
                        "id": "kk_mock_wave",
                        "cat": "social_dance",
                        "source": "KayKit CC0",
                        "sourcePack": "kaykit_cc0",
                        "license": "CC0-1.0",
                        "tags": ["wave", "привет"],
                        "ref2CardSE": "mannequins/actions/cards/ref2_kk_mock_wave_SE.png",
                        "stats": {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0},
                    },
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    manifest = build_library(man_root=tmp_path, archetypes=["studio_64"], build_actions=True, verbose=False)
    assert manifest["customMeta"] == "preserve_me"
    assert manifest["license"] == "Open Commercial (CC0-1.0 / MIT / Public Domain)"
    assert "custom_persp" in manifest["perspectives"]
    assert "custom_arch" in manifest["archetypes"]
    assert manifest["categories"] == [{"id": "sit_rest", "enLabel": "Sitting & Rest"}]

    act_cat = json.loads((act_dir / "ACTIONS_CATALOG.json").read_text(encoding="utf-8"))
    by_id = {a["id"]: a for a in act_cat["actions"]}
    # Imported KayKit action preserved AND built-in action enriched metadata preserved!
    assert "kk_mock_wave" in by_id
    assert by_id["uni_sleep_bed"]["source"] == "Built-in IK"
    assert by_id["uni_sleep_bed"]["cat"] == "sit_rest"
    assert by_id["uni_sleep_bed"]["stats"]["clipFrames"] == 0
    assert act_cat["actionCount"] == 18  # 17 built-in + 1 preserved mock CC0 action

    # Audit aggregates across ALL merged + preserved action entries (25 built-in + 1 mock in studio_64 + 3 preserved in oakhaven_96 = 29)
    expected_builtin_cards = sum(2 if a["dirs"] == 4 else 1 for a in ACTION_SPECS)
    expected_total_cards = expected_builtin_cards + 1 + 3
    assert manifest["audit"]["cardsBuilt"] == expected_total_cards
    assert manifest["audit"]["clipFrames"] == 1
    assert manifest["audit"]["clampedSlots"] == 2
    assert manifest["audit"]["seamTouches"] == 3
    assert manifest["audit"]["actionCountPerArchetype"] == 18

    # Rebuilding locomotion only (`build_actions=False`) MUST still preserve the full action card total!
    manifest_loco = build_library(man_root=tmp_path, archetypes=["chibi_32"], build_actions=False, verbose=False)
    assert manifest_loco["audit"]["cardsBuilt"] == expected_total_cards
    assert manifest_loco["audit"]["clipFrames"] == 1
    assert manifest_loco["audit"]["clampedSlots"] == 2
    assert manifest_loco["audit"]["seamTouches"] == 3
