"""
Multi-Perspective Sprite Sheet Assembler, Auto-Mirroring & Glow/Idle Sync.
==========================================================================
Supports all 5 archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`)
and all 5 perspectives (`iso8`, `iso8_full`, `topdown4`, `action2`, `action4`).

Key fixes:
  - P1-6 #1: Bare `{prefix}.png` fallback ONLY allowed when `perspective == "action2"`
    and no `_{dir}` exists — NEVER hijacks `SE` in `iso8`/`iso8_full`/`topdown4`/`action4`!
  - P1-6 #2: `--pattern` cleanly loads single-shot 8-frame `2x4` strips as well as split `h0`/`h1`.
  - P1-6 #3: Records `canonicalFilesUsed` in the assembly report & `.meta.json`.
  - P1-6 #4: Applies the EXACT same per-frame `dx` shifts from `stabilize_row_image`
    to `glow_row_im` when `--stabilize` is enabled, AND synthesizes a synchronized
    idle glow sheet when `has_glow` + `synth_idle`!
  - P1-6 #5: Full `--custom-clip-id`, safe null-clip merge, and write-back to
    `--merge-character-json` via `exporters.isoforge.export_character_def`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .exporters.isoforge import detect_heel_strike_frames, export_character_def
from .idle_synth import synthesize_idle_glow_sheet, synthesize_idle_sheet
from .qc import measure_strip_qc
from .specs import ARCH_HEAD_RATIO, ARCH_SPEC, PERSPECTIVE_SPECS
from .stabilize import apply_dx_shifts_to_strip, stabilize_row_image


def flip_strip_cells_h(strip_im: Image.Image, cell: int) -> Image.Image:
    """Horizontally mirrors each cell in place (preserves frame order F0..FN-1)."""
    n_frames = strip_im.width // cell
    out = Image.new("RGBA", strip_im.size, (0, 0, 0, 0))
    for i in range(n_frames):
        fr = strip_im.crop((i * cell, 0, (i + 1) * cell, cell))
        out.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * cell, 0))
    return out


def resolve_strip_path(
    input_dir: str | Path,
    prefix: str,
    dir_code: str,
    half: str | None,
    pattern: str | None = None,
    *,
    perspective: str | None = None,
) -> Path:
    """
    Finds matching strip PNG using custom pattern or standard naming conventions.
    Strictly prevents bare `{prefix}.png` from hijacking `SE` in `iso8`/`iso8_full`/`topdown4`/`action4`
    (bare `{prefix}.png` is ONLY allowed when `perspective == "action2"` and no `_{dir}` exists!).
    """
    in_dir = Path(input_dir)
    if pattern:
        rel = pattern.format(prefix=prefix, dir=dir_code, half=half or "")
        p = Path(rel)
        return p if p.is_absolute() else (in_dir / p)

    candidates: list[str] = []
    if half:
        if prefix:
            candidates.extend(
                [
                    f"{prefix}_{dir_code}_{half}.png",
                    f"{prefix}_{dir_code.lower()}_{half}.png",
                    f"{prefix}-{dir_code}-{half}.png",
                ]
            )
        candidates.extend([f"{dir_code}_{half}.png", f"{dir_code.lower()}_{half}.png"])
    else:
        if prefix:
            candidates.extend(
                [
                    f"{prefix}_{dir_code}.png",
                    f"{prefix}_{dir_code.lower()}.png",
                ]
            )
            # P1-6 #1 Fix: ONLY allow bare `{prefix}.png` for single-canonical `action2`!
            if perspective == "action2" and dir_code == "SE":
                candidates.append(f"{prefix}.png")
        candidates.extend([f"{dir_code}.png", f"{dir_code.lower()}.png"])

    for name in candidates:
        cand = in_dir / name
        if cand.exists():
            return cand
    return in_dir / candidates[0]


def _state_to_qc_cycle(state: str, perspective: str) -> str:
    if perspective in ("action2", "action4"):
        return "action"
    if state in ("walk", "run", "idle"):
        return state
    return "action"


def assemble_character(
    perspective: str,
    archetype: str,
    input_dir: str | Path,
    prefix: str,
    output_path: str | Path,
    *,
    pattern: str | None = None,
    state: str = "walk",
    char_id: str | None = None,
    char_name: str | None = None,
    role: str = "villager",
    sheet_asset: str | None = None,
    idle_sheet_asset: str | None = None,
    custom_clip_id: str | None = None,
    emit_meta: bool = False,
    emit_isoforge_json: bool = False,
    isoforge_json_path: str | Path | None = None,
    merge_character_json: str | Path | None = None,
    synth_idle: bool = False,
    idle_output_path: str | Path | None = None,
    idle_source_path: str | Path | None = None,
    idle_frame: int | str = "auto",
    stabilize: bool = False,
    lock_head: bool = False,
    head_ratio: float | None = None,
    neck_y: int | None = None,
    move_speed: float = 3.4,
    hitbox_radius: float = 0.35,
) -> dict[str, Any]:
    if perspective not in PERSPECTIVE_SPECS:
        raise ValueError(
            f"Unsupported perspective {perspective!r}; choose from {list(PERSPECTIVE_SPECS.keys())}"
        )
    if archetype not in ARCH_SPEC:
        raise ValueError(
            f"Unsupported archetype {archetype!r}; choose from {list(ARCH_SPEC.keys())}"
        )

    spec = PERSPECTIVE_SPECS[perspective]
    cell = int(ARCH_SPEC[archetype]["cell"])
    default_foot_y = int(ARCH_SPEC[archetype]["foot_y"])
    if head_ratio is None:
        head_ratio = ARCH_HEAD_RATIO.get(cell, 0.36)
    n_frames = int(spec["frames"])
    n_rows = len(spec["rows"])

    canonical_rows: dict[str, Image.Image] = {}
    canonical_glow_rows: dict[str, Image.Image] = {}
    canonical_files_used: dict[str, list[str]] = {}
    needed_sources: list[str] = []
    for _, src_dir, _ in spec["rows"]:
        if src_dir not in needed_sources:
            needed_sources.append(src_dir)

    missing: list[str] = []
    for src_dir in needed_sources:
        row_im = Image.new("RGBA", (cell * n_frames, cell), (0, 0, 0, 0))
        glow_row_im: Image.Image | None = None

        if spec["halves"] == ("h0", "h1"):
            # P1-6 #2 Fix: Allow BOTH default conventions AND --pattern to load single-shot 8-frame 2x4 strips!
            full_candidates: list[Path] = []
            if pattern:
                if "{half}" not in pattern:
                    full_candidates.append(
                        resolve_strip_path(input_dir, prefix, src_dir, None, pattern, perspective=perspective)
                    )
                else:
                    full_candidates.append(
                        resolve_strip_path(input_dir, prefix, src_dir, "2x4", pattern, perspective=perspective)
                    )
            else:
                full_candidates.extend(
                    [
                        resolve_strip_path(input_dir, prefix, src_dir, "2x4", None, perspective=perspective),
                        resolve_strip_path(input_dir, prefix, src_dir, None, None, perspective=perspective),
                    ]
                )

            full_hit: Path | None = None
            for cand in full_candidates:
                if cand.exists():
                    with Image.open(cand) as tmp:
                        if tmp.size == (cell * 8, cell):
                            full_hit = cand
                            break

            if full_hit is not None:
                im_full = Image.open(full_hit).convert("RGBA")
                row_im.paste(im_full, (0, 0))
                canonical_files_used[src_dir] = [str(full_hit)]
                glow_cand = full_hit.with_name(full_hit.stem + "_glow.png")
                if glow_cand.exists():
                    glow_row_im = Image.open(glow_cand).convert("RGBA")
            elif pattern and "{half}" not in pattern:
                # Pattern had no {half} placeholder and didn't exist or had wrong dimensions
                p_single = full_candidates[0]
                if not p_single.exists():
                    missing.append(str(p_single))
                    continue
                with Image.open(p_single) as tmp:
                    raise ValueError(f"Expected {(cell * 8, cell)} for {p_single}, got {tmp.size}")
            else:
                p0 = resolve_strip_path(input_dir, prefix, src_dir, "h0", pattern, perspective=perspective)
                p1 = resolve_strip_path(input_dir, prefix, src_dir, "h1", pattern, perspective=perspective)
                if not p0.exists():
                    missing.append(str(p0))
                    continue
                if not p1.exists():
                    missing.append(str(p1))
                    continue
                im0 = Image.open(p0).convert("RGBA")
                im1 = Image.open(p1).convert("RGBA")
                expected = (cell * 4, cell)
                if im0.size != expected:
                    raise ValueError(f"Expected {expected} for {p0}, got {im0.size}")
                if im1.size != expected:
                    raise ValueError(f"Expected {expected} for {p1}, got {im1.size}")
                row_im.paste(im0, (0, 0))
                row_im.paste(im1, (cell * 4, 0))
                canonical_files_used[src_dir] = [str(p0), str(p1)]
                g0 = p0.with_name(p0.stem + "_glow.png")
                g1 = p1.with_name(p1.stem + "_glow.png")
                if g0.exists() or g1.exists():
                    glow_row_im = Image.new("RGBA", (cell * 8, cell), (0, 0, 0, 0))
                    if g0.exists():
                        glow_row_im.paste(Image.open(g0).convert("RGBA"), (0, 0))
                    if g1.exists():
                        glow_row_im.paste(Image.open(g1).convert("RGBA"), (cell * 4, 0))
        else:
            p0 = resolve_strip_path(input_dir, prefix, src_dir, None, pattern, perspective=perspective)
            if not p0.exists():
                missing.append(str(p0))
                continue
            im0 = Image.open(p0).convert("RGBA")
            expected = (cell * 4, cell)
            if im0.size != expected:
                raise ValueError(f"Expected {expected} for {p0}, got {im0.size}")
            row_im.paste(im0, (0, 0))
            canonical_files_used[src_dir] = [str(p0)]
            g0 = p0.with_name(p0.stem + "_glow.png")
            if g0.exists():
                glow_row_im = Image.open(g0).convert("RGBA")

        # P1-6 #4 Fix: Apply EXACT same per-frame dx shifts to glow_row_im when stabilizing!
        if stabilize or lock_head:
            res_stab = stabilize_row_image(
                row_im,
                cell,
                lock_head=lock_head,
                head_ratio=head_ratio,
                neck_y_override=neck_y,
                return_shifts=True,
            )
            assert isinstance(res_stab, tuple)
            row_im, applied_dxs = res_stab
            if glow_row_im is not None:
                glow_row_im = apply_dx_shifts_to_strip(glow_row_im, cell, applied_dxs)

        canonical_rows[src_dir] = row_im
        if glow_row_im is not None:
            canonical_glow_rows[src_dir] = glow_row_im

    if missing:
        raise FileNotFoundError("Missing canonical strip(s):\n  " + "\n  ".join(missing))

    sheet = Image.new("RGBA", (cell * n_frames, cell * n_rows), (0, 0, 0, 0))
    has_glow = len(canonical_glow_rows) > 0
    glow_sheet = Image.new("RGBA", (cell * n_frames, cell * n_rows), (0, 0, 0, 0)) if has_glow else None

    qc_cycle = _state_to_qc_cycle(state, perspective)
    row_reports: list[dict[str, Any]] = []
    row_dirs: list[str] = []
    for r_idx, (dir_code, src_dir, do_flip) in enumerate(spec["rows"]):
        row_dirs.append(dir_code)
        row_im = canonical_rows[src_dir]
        if do_flip:
            row_im = flip_strip_cells_h(row_im, cell)
        sheet.paste(row_im, (0, r_idx * cell))

        if glow_sheet is not None and src_dir in canonical_glow_rows:
            g_im = canonical_glow_rows[src_dir]
            if do_flip:
                g_im = flip_strip_cells_h(g_im, cell)
            glow_sheet.paste(g_im, (0, r_idx * cell))

        m = measure_strip_qc(np.array(row_im.convert("RGBA")), cell, neck_rel=head_ratio, cycle=qc_cycle)
        m["dir"] = dir_code
        m["headCxWobblePx"] = m["torsoCxWobblePx"]
        row_reports.append(m)

    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_p)

    glow_out_str: str | None = None
    if glow_sheet is not None:
        glow_p = out_p.with_name(out_p.stem + "_glow.png")
        glow_sheet.save(glow_p)
        glow_out_str = str(glow_p)

    # Procedural Idle Synth (+ paired idle glow sheet when glow exists!)
    idle_out_str: str | None = None
    idle_glow_out_str: str | None = None
    idle_report: dict[str, Any] | None = None
    if synth_idle:
        idle_base = Image.open(idle_source_path).convert("RGBA") if idle_source_path else sheet
        idle_im, idle_report = synthesize_idle_sheet(
            idle_base, row_dirs, cell, idle_frame=idle_frame
        )
        idle_p = Path(idle_output_path) if idle_output_path else out_p.with_name(out_p.stem + "_idle.png")
        idle_p.parent.mkdir(parents=True, exist_ok=True)
        idle_im.save(idle_p)
        idle_out_str = str(idle_p)
        idle_report["output"] = idle_out_str

        if glow_sheet is not None and idle_source_path is None:
            idle_glow_im = synthesize_idle_glow_sheet(
                glow_sheet, row_dirs, cell, idle_report["selectedBaseFramePerDir"]
            )
            idle_glow_p = idle_p.with_name(idle_p.stem + "_glow.png")
            idle_glow_im.save(idle_glow_p)
            idle_glow_out_str = str(idle_glow_p)
            idle_report["glowOutput"] = idle_glow_out_str

    # Aggregate Honest Cycle-Aware QC
    total_clips = sum(r["clipFrames"] for r in row_reports)
    total_empty = sum(r["emptyFrames"] for r in row_reports)
    max_wobble = max((r["torsoCxWobblePx"] for r in row_reports), default=0.0)
    max_hat_wobble = max((r["hatTipWobblePx"] for r in row_reports), default=0.0)
    max_boil = max((r["headPixelBoilPct"] for r in row_reports), default=0.0)
    max_neck_shear = max((r["neckShearSpanPx"] for r in row_reports), default=0.0)
    max_bob = max((r["bobSpanPx"] for r in row_reports), default=0)
    floating_rows = [r["dir"] for r in row_reports if r.get("floatingFootAlert")]
    wobble_limit_px = max(2.0, round(2.5 * (cell / 64.0), 2))
    passed = (
        total_clips == 0
        and total_empty == 0
        and max_wobble <= wobble_limit_px
        and len(floating_rows) == 0
    )

    frame_events: dict[str, str] = {}
    if state in ("walk", "run") and n_frames >= 4:
        frame_events = detect_heel_strike_frames(sheet, row_dirs, cell, n_frames)

    isoforge_json_out: str | None = None
    should_emit_json = bool(
        emit_isoforge_json or isoforge_json_path or merge_character_json or custom_clip_id
    )
    if should_emit_json:
        json_p, _ = export_character_def(
            sheet=sheet,
            out_png_path=out_p,
            cell=cell,
            default_foot_y=default_foot_y,
            n_frames=n_frames,
            perspective=perspective,
            state=state,
            prefix=prefix,
            char_id=char_id,
            char_name=char_name,
            role=role,
            sheet_asset=sheet_asset,
            idle_sheet_asset=idle_sheet_asset,
            idle_out_path=idle_out_str,
            frame_events=frame_events,
            custom_clip_id=custom_clip_id,
            isoforge_json_path=isoforge_json_path,
            merge_character_json=merge_character_json,
            move_speed=move_speed,
            hitbox_radius=hitbox_radius,
        )
        isoforge_json_out = str(json_p)

    report: dict[str, Any] = {
        "output": str(out_p),
        "glowOutput": glow_out_str,
        "idleGlowOutput": idle_glow_out_str,
        "perspective": perspective,
        "archetype": archetype,
        "state": state,
        "customClipId": custom_clip_id,
        "cellSize": [cell, cell],
        "sheetSize": [sheet.width, sheet.height],
        "cols": n_frames,
        "rows": row_dirs,
        "canonicalDirsUsed": needed_sources,
        "canonicalFilesUsed": canonical_files_used,
        "autoMirroredDirs": [r[0] for r in spec["rows"] if r[2]],
        "asymmetricFull": perspective == "iso8_full",
        "stabilized": bool(stabilize or lock_head),
        "lockHead": bool(lock_head),
        "frameEvents": frame_events,
        "idleSynth": idle_report,
        "isoforgeCharacterJson": isoforge_json_out,
        "qc": {
            "pass": passed,
            "cycle": qc_cycle,
            "clips": total_clips,
            "totalClipFrames": total_clips,
            "emptyFrames": total_empty,
            "totalEmptyFrames": total_empty,
            "floatingFootAlert": len(floating_rows) > 0,
            "floatingFootRows": floating_rows,
            "maxBobSpanPx": max_bob,
            "maxNeckShearPx": max_neck_shear,
            "maxTorsoCxWobblePx": max_wobble,
            "maxHeadCxWobblePx": max_wobble,
            "maxHatTipWobblePx": max_hat_wobble,
            "maxHeadPixelBoilPct": max_boil,
            "perRow": row_reports,
        },
    }

    if emit_meta:
        meta_p = out_p.with_suffix(".meta.json")
        meta_p.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        report["metaFile"] = str(meta_p)

    return report


# Backward-compatible alias
assemble_sheet = assemble_character
