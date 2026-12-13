"""Tests for multi-perspective assembly, glow sync, customClips, merge safety, and CLI shims."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pixel_character_craft.assemble import assemble_character, flip_strip_cells_h, resolve_strip_path
from pixel_character_craft.exporters.isoforge import detect_heel_strike_frames
from pixel_character_craft.specs import ALL_FACING_DIRS_CANONICAL_ORDER
from pixel_character_craft.stabilize import shift_frame

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_row_strip(cell: int = 64, n_frames: int = 8, *, drift_f1: int = 0) -> tuple[Image.Image, Image.Image]:
    """Creates a clean character strip + paired glow strip with an optional deliberate horizontal drift on F1."""
    arr = np.zeros((cell, cell * n_frames, 4), dtype=np.uint8)
    glow = np.zeros((cell, cell * n_frames, 4), dtype=np.uint8)
    for f in range(n_frames):
        fr = np.zeros((cell, cell, 4), dtype=np.uint8)
        gl = np.zeros((cell, cell, 4), dtype=np.uint8)
        # Head + body
        fr[8:24, 26:38] = (236, 190, 158, 255)
        fr[14:17, 28:30] = (28, 22, 34, 255)
        fr[14, 28] = (252, 250, 248, 255)
        fr[14:17, 34:36] = (28, 22, 34, 255)
        fr[14, 34] = (252, 250, 248, 255)
        fr[24:56, 26:38] = (72, 124, 82, 255)
        # Glowing lantern on right hand
        fr[34:37, 36:39] = (255, 210, 60, 255)
        gl[34:37, 36:39] = (255, 210, 60, 255)
        if f == 1 and drift_f1 != 0:
            fr = shift_frame(fr, drift_f1, 0)
            gl = shift_frame(gl, drift_f1, 0)
        arr[:, f * cell : (f + 1) * cell] = fr
        glow[:, f * cell : (f + 1) * cell] = gl
    return Image.fromarray(arr, "RGBA"), Image.fromarray(glow, "RGBA")


def test_p1_6_resolve_strip_path_never_hijacks_se_outside_action2(tmp_path: Path) -> None:
    """P1-6 #1: Bare `{prefix}.png` must NOT hijack SE in iso8/iso8_full/topdown4/action4, ONLY action2."""
    bare = tmp_path / "hero.png"
    Image.new("RGBA", (64 * 4, 64), (0, 0, 0, 0)).save(bare)

    p_iso8 = resolve_strip_path(tmp_path, "hero", "SE", None, perspective="iso8")
    p_act4 = resolve_strip_path(tmp_path, "hero", "SE", None, perspective="action4")
    p_act2 = resolve_strip_path(tmp_path, "hero", "SE", None, perspective="action2")

    assert p_iso8.name == "hero_SE.png" and not p_iso8.exists()
    assert p_act4.name == "hero_SE.png" and not p_act4.exists()
    assert p_act2 == bare and p_act2.exists()


def test_p1_6_pattern_loads_2x4_and_records_canonical_files_and_syncs_glow(tmp_path: Path) -> None:
    """
    Tests P1-6 #2, #3, #4:
      - Custom `--pattern` loads single-shot 8-frame 2x4 strips cleanly.
      - `canonicalFilesUsed` recorded in report & `.meta.json`.
      - `--stabilize` applies identical per-frame `dx` shifts to `*_glow.png` AND
        `--synth-idle` emits paired `*_idle_glow.png`!
    """
    cell = 64
    in_dir = tmp_path / "strips"
    in_dir.mkdir()
    for d in ("S", "E", "N"):
        row_im, glow_im = _make_row_strip(cell, 8, drift_f1=2)
        row_im.save(in_dir / f"custom_{d}_8f.png")
        glow_im.save(in_dir / f"custom_{d}_8f_glow.png")

    out_png = tmp_path / "out" / "hero_td4.png"
    rep = assemble_character(
        perspective="topdown4",
        archetype="studio_64",
        input_dir=in_dir,
        prefix="custom",
        pattern="{prefix}_{dir}_8f.png",
        output_path=out_png,
        state="walk",
        stabilize=True,
        synth_idle=True,
        emit_meta=True,
        emit_isoforge_json=True,
    )

    assert rep["qc"]["pass"] is True
    assert set(rep["canonicalFilesUsed"].keys()) == {"S", "E", "N"}
    assert rep["canonicalFilesUsed"]["S"][0].endswith("custom_S_8f.png")
    assert Path(rep["metaFile"]).exists()
    meta = json.loads(Path(rep["metaFile"]).read_text(encoding="utf-8"))
    assert "canonicalFilesUsed" in meta

    # Verify glow sheet shifted identically with main sheet on Frame 1 (drifted +2 -> snapped -2 back to x=36..38!)
    assert rep["glowOutput"] is not None and Path(rep["glowOutput"]).exists()
    glow_arr = np.array(Image.open(rep["glowOutput"]).convert("RGBA"))
    main_arr = np.array(Image.open(out_png).convert("RGBA"))
    f1_main = main_arr[0:cell, cell : 2 * cell]
    f1_glow = glow_arr[0:cell, cell : 2 * cell]
    # Every opaque glow pixel on Frame 1 must sit directly on top of the lantern pixel in main!
    gy, gx = np.where(f1_glow[..., 3] > 0)
    assert len(gy) == 9
    assert int(gx.min()) == 36 and int(gx.max()) == 38, f"Glow failed to track stabilize dx shift: gx={gx.tolist()}"
    assert np.all(f1_main[gy, gx, 0] == 255)

    # Verify synchronized idle glow sheet exists!
    assert rep["idleGlowOutput"] is not None and Path(rep["idleGlowOutput"]).exists()
    idle_glow = Image.open(rep["idleGlowOutput"])
    assert idle_glow.size == (cell * 4, cell * 4)

    # P1-6 #8: Check exported topdown4 JSON has symmetric dirToRow
    cdef = json.loads(Path(rep["isoforgeCharacterJson"]).read_text(encoding="utf-8"))
    assert cdef["clips"]["walk"]["dirToRow"] == {
        "south": 0,
        "southEast": 1,
        "east": 1,
        "northEast": 2,
        "north": 2,
        "northWest": 2,
        "west": 3,
        "southWest": 3,
    }


def test_p1_6_custom_clip_id_null_clips_merge_and_writeback(tmp_path: Path) -> None:
    """
    P1-6 #5 Regression:
      - Safely merges JSON containing `"clips": null`, `"customClips": null`,
        `paperDollLayers`, `defaultDialogueId`, `shopId`.
      - `--custom-clip-id` writes into `CharacterDef.customClips[<id>]`.
      - Passing `merge_character_json` without `isoforge_json_path` writes back cleanly to merged file.
    """
    cell = 64
    in_dir = tmp_path / "act_strips"
    in_dir.mkdir()
    row_im, _ = _make_row_strip(cell, 4)
    row_im.save(in_dir / "smith_hammer_SE.png")

    existing_json = tmp_path / "garrett.character.json"
    existing_payload = {
        "id": "npc_garrett",
        "name": "Garrett",
        "role": "blacksmith",
        "isPaperDoll": False,
        "paperDollLayers": ["base_body", "apron"],
        "defaultDialogueId": "dlg_garrett_intro",
        "shopId": "shop_oakhaven_forge",
        "clips": None,
        "customClips": None,
    }
    existing_json.write_text(json.dumps(existing_payload, indent=2), encoding="utf-8")

    out_png = tmp_path / "garrett_forge.png"
    rep = assemble_character(
        perspective="action2",
        archetype="studio_64",
        input_dir=in_dir,
        prefix="smith_hammer",
        output_path=out_png,
        state="craft",
        custom_clip_id="rpg_forge_hammer",
        merge_character_json=existing_json,
    )

    # Wrote back cleanly to existing_json!
    assert rep["isoforgeCharacterJson"] == str(existing_json)
    merged = json.loads(existing_json.read_text(encoding="utf-8"))
    assert merged["paperDollLayers"] == ["base_body", "apron"]
    assert merged["defaultDialogueId"] == "dlg_garrett_intro"
    assert merged["shopId"] == "shop_oakhaven_forge"
    assert isinstance(merged["clips"], dict)
    assert "rpg_forge_hammer" in merged["customClips"]
    assert merged["customClips"]["rpg_forge_hammer"]["frameCount"] == 4
    assert set(merged["customClips"]["rpg_forge_hammer"]["dirToRow"].keys()) == set(ALL_FACING_DIRS_CANONICAL_ORDER)


def test_p1_6_heel_strike_flat_span_noise_guard() -> None:
    """P1-6 #9: 1px silhouette noise on flat-span strips must NOT hijack canonical (0, 4) contact frames."""
    cell = 64
    arr = np.zeros((cell, cell * 8, 4), dtype=np.uint8)
    for f in range(8):
        fr = np.zeros((cell, cell, 4), dtype=np.uint8)
        # Constant standing body with tiny 1px noise on F2/F6
        w_extra = 1 if f in (2, 6) else 0
        fr[10:58, 28 : 36 + w_extra] = (140, 140, 140, 255)
        arr[:, f * cell : (f + 1) * cell] = fr
    events = detect_heel_strike_frames(Image.fromarray(arr, "RGBA"), ["SE"], cell, 8)
    assert events == {"0": "step_left", "4": "step_right"}


def test_backward_compatible_tools_shims_and_iso8_full(tmp_path: Path) -> None:
    """Verifies `tools/assemble_sheet.py` shim works cleanly for `iso8_full` via subprocess."""
    cell = 64
    in_dir = tmp_path / "full_strips"
    in_dir.mkdir()
    for idx, d in enumerate(("S", "SE", "E", "NE", "N", "NW", "W", "SW")):
        row_im, _ = _make_row_strip(cell, 8)
        # Give W a unique blue badge so we verify iso8_full does NOT blindly flip E!
        if d == "W":
            arr = np.array(row_im)
            arr[30:35, 20:25] = (40, 180, 255, 255)
            row_im = Image.fromarray(arr, "RGBA")
        row_im.save(in_dir / f"hero_{d}_2x4.png")

    out_png = tmp_path / "hero_iso8_full.png"
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "tools" / "assemble_sheet.py"),
            "--perspective", "iso8_full",
            "--archetype", "studio_64",
            "--input-dir", str(in_dir),
            "--prefix", "hero",
            "--output", str(out_png),
            "--emit-meta",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"Shim failed: {proc.stderr}\n{proc.stdout}"
    rep = json.loads(proc.stdout)
    assert rep["asymmetricFull"] is True
    assert rep["autoMirroredDirs"] == []
    full_im = Image.open(out_png).convert("RGBA")
    row_e = full_im.crop((0, 2 * cell, cell * 8, 3 * cell))
    row_w = full_im.crop((0, 6 * cell, cell * 8, 7 * cell))
    assert not np.array_equal(np.array(row_w), np.array(flip_strip_cells_h(row_e, cell)))
