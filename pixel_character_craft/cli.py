"""
Unified CLI for Pixel Character Craft v2 (`pcc` / `python3 -m pixel_character_craft.cli`).
==========================================================================================
Subcommands:
  - `build`     : Rebuild all 5 archetypes + 17 actions + unified v2 catalogs
  - `extract`   : Per-slot phase-locked RGB-medoid strip extractor (+ `--strict`)
  - `stabilize` : Ground-safe head+upper-spine stabilizer (+ optional `--lock-head`)
  - `assemble`  : Multi-perspective sheet assembler + `--synth-idle` + `--emit-isoforge-json`
"""

from __future__ import annotations

import argparse
import json
import sys

from .assemble import assemble_character
from .catalog import build_library
from .extract import extract_strip
from .specs import ALL_ARCHETYPES, ANIM_STATES, PERSPECTIVE_SPECS
from .stabilize import stabilize_strip


def _add_build_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("build", help="Build clean-room 2-Bone IK mannequin library & 17 actions.")
    p.add_argument("--out-dir", default=None, help="Target mannequins directory (default: repo mannequins/)")
    p.add_argument(
        "--archetypes",
        nargs="+",
        choices=ALL_ARCHETYPES,
        default=None,
        help="Subset of archetypes to build (default: all 5)",
    )
    p.add_argument("--no-actions", action="store_true", help="Skip generating 17 action skeletons")
    p.add_argument("--qc-boards", action="store_true", help="Also render master comparison QC boards")
    p.add_argument("--quiet", action="store_true", help="Suppress per-sheet progress output")


def _add_extract_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("extract", help="Extract crisp transparent pixel strip from an NB3 pose card.")
    p.add_argument("--input", required=True, help="Raw NB3 image path (4:3 2x4 or 16:9 1x4)")
    p.add_argument("--archetype", required=True, choices=ALL_ARCHETYPES)
    p.add_argument("--layout", default="auto", choices=["auto", "2x4", "1x4"])
    p.add_argument("--output", required=True, help="Output transparent sprite strip PNG")
    p.add_argument("--ref2", default=None, help="Legacy optional flag (accepted for CLI compatibility)")
    p.add_argument("--outline-hex", default=None, help="Optional warm contour hex (e.g. 3B2D36)")
    p.add_argument("--palette-lock", default=None, help="Optional OKLab palette lock ('oakhaven' or JSON/PNG path)")
    p.add_argument("--palette-strength", type=float, default=0.62, help="Palette lock blend 0..1 (default 0.62)")
    p.add_argument("--emit-glow", action="store_true", help="Extract emissive lantern/rune mask into <stem>_glow.png")
    p.add_argument("--stabilize", action="store_true", help="Apply ground-safe core-band dx alignment")
    p.add_argument("--lock-head", action="store_true", help="Apply rigid head+hat lock (best for <=48px)")
    p.add_argument("--keep-detached", action="store_true", help="Keep non-border detached 1-2px interior particles")
    p.add_argument("--cycle", default="walk", choices=["walk", "run", "idle", "action"], help="Animation cycle for honest QC")
    p.add_argument("--no-qc-json", action="store_true", help="Do not write sidecar .qc.json")
    p.add_argument("--strict", action="store_true", help="Exit with code 2 when QC pass == False")


def _add_stabilize_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("stabilize", help="Ground-safe stabilizer & honest gait physics QC.")
    p.add_argument("--input", required=True, help="Input multi-frame horizontal sprite strip PNG")
    p.add_argument("--output", required=True, help="Output stabilized sprite strip PNG")
    p.add_argument("--lock-head", action="store_true", help="Optional Rigid Head+Hat Lock")
    p.add_argument("--neck-y", type=int, default=None, help="Explicit chin/collar seam row Y")
    p.add_argument("--head-ratio", type=float, default=None, help="Expected head+hat height fraction")
    p.add_argument("--ref-frame", type=int, default=0, help="0-based reference frame index (default 0)")
    p.add_argument("--sym-bob", action="store_true", help="Force symmetric F1..F4 == F5..F8 head bob")
    p.add_argument("--no-sym-bob", action="store_true", help="Legacy no-op flag (off by default)")
    p.add_argument("--cycle", default="walk", choices=["walk", "run", "idle", "action"])
    p.add_argument("--strict", action="store_true", help="Exit with code 2 when afterQC pass == False")


def _add_assemble_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("assemble", help="Assemble extracted strips into a mirrored game-ready spritesheet.")
    p.add_argument("--perspective", required=True, choices=list(PERSPECTIVE_SPECS.keys()))
    p.add_argument("--archetype", required=True, choices=ALL_ARCHETYPES)
    p.add_argument("--input-dir", required=True, help="Directory containing extracted strip PNGs")
    p.add_argument("--prefix", default="", help="Filename prefix (e.g. aiden_walk)")
    p.add_argument("--pattern", default=None, help="Optional custom format string with {prefix}, {dir}, {half}")
    p.add_argument("--output", required=True, help="Output assembled sprite sheet PNG")
    p.add_argument("--state", default="walk", choices=list(ANIM_STATES))
    p.add_argument("--custom-clip-id", default=None, help="Write clip into CharacterDef.customClips[<id>]")
    p.add_argument("--char-id", default=None, help="CharacterDef id for --emit-isoforge-json")
    p.add_argument("--char-name", default=None, help="CharacterDef display name")
    p.add_argument("--role", default="villager", help="CharacterDef role")
    p.add_argument("--sheet-asset", default=None, help="Asset path string for AnimClipDef.sheetAsset")
    p.add_argument("--idle-sheet-asset", default=None, help="Asset path string for synthesized idle clip")
    p.add_argument("--synth-idle", action="store_true", help="Synthesize 4-frame breathing + eye-blink idle sheet")
    p.add_argument("--idle-output", default=None, help="Output path for synthesized idle spritesheet PNG")
    p.add_argument("--idle-source", default=None, help="Optional dedicated standing sheet/strip for idle synth")
    p.add_argument("--idle-frame", default="auto", help="Standing frame index (0..7) or 'auto'")
    p.add_argument("--emit-isoforge-json", action="store_true", help="Emit native isoforge_schema CharacterDef JSON")
    p.add_argument("--isoforge-json", default=None, help="Custom output path for CharacterDef JSON")
    p.add_argument("--merge-character-json", default=None, help="Existing CharacterDef JSON to merge into")
    p.add_argument("--emit-meta", action="store_true", help="Emit sidecar .meta.json QC report")
    p.add_argument("--stabilize", action="store_true", help="Run ground-safe core-band horizontal alignment")
    p.add_argument("--lock-head", action="store_true", help="Optional rigid head+hat lock")
    p.add_argument("--head-ratio", type=float, default=None)
    p.add_argument("--neck-y", type=int, default=None)
    p.add_argument("--move-speed", type=float, default=3.4)
    p.add_argument("--hitbox-radius", type=float, default=0.35)


def run_build_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build clean-room 2-Bone IK mannequin library & 17 actions.")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--archetypes", nargs="+", choices=ALL_ARCHETYPES, default=None)
    ap.add_argument("--no-actions", action="store_true")
    ap.add_argument("--qc-boards", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    build_library(
        man_root=args.out_dir,
        archetypes=args.archetypes,
        build_actions=not args.no_actions,
        emit_qc_boards=args.qc_boards,
        verbose=not args.quiet,
    )
    return 0


def run_extract_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Per-Slot Phase-Locked RGB-Medoid NB3 Strip Extractor.")
    ap.add_argument("--input", required=True)
    ap.add_argument("--archetype", required=True, choices=ALL_ARCHETYPES)
    ap.add_argument("--layout", default="auto", choices=["auto", "2x4", "1x4"])
    ap.add_argument("--output", required=True)
    ap.add_argument("--ref2", default=None)
    ap.add_argument("--outline-hex", default=None)
    ap.add_argument("--palette-lock", default=None)
    ap.add_argument("--palette-strength", type=float, default=0.62)
    ap.add_argument("--emit-glow", action="store_true")
    ap.add_argument("--stabilize", action="store_true")
    ap.add_argument("--lock-head", action="store_true")
    ap.add_argument("--keep-detached", action="store_true")
    ap.add_argument("--cycle", default="walk", choices=["walk", "run", "idle", "action"])
    ap.add_argument("--no-qc-json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args(argv)

    rep = extract_strip(
        img_path=args.input,
        archetype=args.archetype,
        layout=args.layout,
        out_strip_path=args.output,
        outline_hex=args.outline_hex,
        palette_lock=args.palette_lock,
        palette_strength=args.palette_strength,
        emit_glow=args.emit_glow,
        stabilize=args.stabilize,
        lock_head=args.lock_head,
        keep_detached=args.keep_detached,
        cycle=args.cycle,
        emit_qc_json=not args.no_qc_json,
    )
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if args.strict and not rep["pass"]:
        return 2
    return 0


def run_stabilize_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Ground-Safe Stabilizer & Gait Physics QC.")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--lock-head", action="store_true")
    ap.add_argument("--neck-y", type=int, default=None)
    ap.add_argument("--head-ratio", type=float, default=None)
    ap.add_argument("--ref-frame", type=int, default=0)
    ap.add_argument("--sym-bob", action="store_true")
    ap.add_argument("--no-sym-bob", action="store_true")
    ap.add_argument("--cycle", default="walk", choices=["walk", "run", "idle", "action"])
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args(argv)

    rep = stabilize_strip(
        in_path=args.input,
        out_path=args.output,
        lock_head=args.lock_head,
        neck_y_override=args.neck_y,
        head_ratio=args.head_ratio,
        ref_frame=args.ref_frame,
        symmetric_bob=args.sym_bob and not args.no_sym_bob,
        cycle=args.cycle,
    )
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if args.strict and not rep["afterQC"]["pass"]:
        return 2
    return 0


def run_assemble_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Multi-Perspective Sprite Sheet Assembler & Schema Exporter.")
    ap.add_argument("--perspective", required=True, choices=list(PERSPECTIVE_SPECS.keys()))
    ap.add_argument("--archetype", required=True, choices=ALL_ARCHETYPES)
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--prefix", default="")
    ap.add_argument("--pattern", default=None)
    ap.add_argument("--output", required=True)
    ap.add_argument("--state", default="walk", choices=list(ANIM_STATES))
    ap.add_argument("--custom-clip-id", default=None)
    ap.add_argument("--char-id", default=None)
    ap.add_argument("--char-name", default=None)
    ap.add_argument("--role", default="villager")
    ap.add_argument("--sheet-asset", default=None)
    ap.add_argument("--idle-sheet-asset", default=None)
    ap.add_argument("--synth-idle", action="store_true")
    ap.add_argument("--idle-output", default=None)
    ap.add_argument("--idle-source", default=None)
    ap.add_argument("--idle-frame", default="auto")
    ap.add_argument("--emit-isoforge-json", action="store_true")
    ap.add_argument("--isoforge-json", default=None)
    ap.add_argument("--merge-character-json", default=None)
    ap.add_argument("--emit-meta", action="store_true")
    ap.add_argument("--stabilize", action="store_true")
    ap.add_argument("--lock-head", action="store_true")
    ap.add_argument("--head-ratio", type=float, default=None)
    ap.add_argument("--neck-y", type=int, default=None)
    ap.add_argument("--move-speed", type=float, default=3.4)
    ap.add_argument("--hitbox-radius", type=float, default=0.35)
    args = ap.parse_args(argv)

    rep = assemble_character(
        perspective=args.perspective,
        archetype=args.archetype,
        input_dir=args.input_dir,
        prefix=args.prefix,
        output_path=args.output,
        pattern=args.pattern,
        state=args.state,
        char_id=args.char_id,
        char_name=args.char_name,
        role=args.role,
        sheet_asset=args.sheet_asset,
        idle_sheet_asset=args.idle_sheet_asset,
        custom_clip_id=args.custom_clip_id,
        emit_meta=args.emit_meta,
        emit_isoforge_json=args.emit_isoforge_json,
        isoforge_json_path=args.isoforge_json,
        merge_character_json=args.merge_character_json,
        synth_idle=args.synth_idle,
        idle_output_path=args.idle_output,
        idle_source_path=args.idle_source,
        idle_frame=args.idle_frame,
        stabilize=args.stabilize,
        lock_head=args.lock_head,
        head_ratio=args.head_ratio,
        neck_y=args.neck_y,
        move_speed=args.move_speed,
        hitbox_radius=args.hitbox_radius,
    )
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if not rep["qc"]["pass"]:
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="pcc",
        description="Pixel Character Craft v2 — Mannequin Library, Extractor, Stabilizer & Assembler.",
    )
    sub = ap.add_subparsers(dest="command", required=True)
    _add_build_parser(sub)
    _add_extract_parser(sub)
    _add_stabilize_parser(sub)
    _add_assemble_parser(sub)

    args = ap.parse_args(argv)
    if args.command == "build":
        build_library(
            man_root=args.out_dir,
            archetypes=args.archetypes,
            build_actions=not args.no_actions,
            emit_qc_boards=args.qc_boards,
            verbose=not args.quiet,
        )
        return 0
    if args.command == "extract":
        rep = extract_strip(
            img_path=args.input,
            archetype=args.archetype,
            layout=args.layout,
            out_strip_path=args.output,
            outline_hex=args.outline_hex,
            palette_lock=args.palette_lock,
            palette_strength=args.palette_strength,
            emit_glow=args.emit_glow,
            stabilize=args.stabilize,
            lock_head=args.lock_head,
            keep_detached=args.keep_detached,
            cycle=args.cycle,
            emit_qc_json=not args.no_qc_json,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 2 if (args.strict and not rep["pass"]) else 0
    if args.command == "stabilize":
        rep = stabilize_strip(
            in_path=args.input,
            out_path=args.output,
            lock_head=args.lock_head,
            neck_y_override=args.neck_y,
            head_ratio=args.head_ratio,
            ref_frame=args.ref_frame,
            symmetric_bob=args.sym_bob and not args.no_sym_bob,
            cycle=args.cycle,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 2 if (args.strict and not rep["afterQC"]["pass"]) else 0
    if args.command == "assemble":
        rep = assemble_character(
            perspective=args.perspective,
            archetype=args.archetype,
            input_dir=args.input_dir,
            prefix=args.prefix,
            output_path=args.output,
            pattern=args.pattern,
            state=args.state,
            char_id=args.char_id,
            char_name=args.char_name,
            role=args.role,
            sheet_asset=args.sheet_asset,
            idle_sheet_asset=args.idle_sheet_asset,
            custom_clip_id=args.custom_clip_id,
            emit_meta=args.emit_meta,
            emit_isoforge_json=args.emit_isoforge_json,
            isoforge_json_path=args.isoforge_json,
            merge_character_json=args.merge_character_json,
            synth_idle=args.synth_idle,
            idle_output_path=args.idle_output,
            idle_source_path=args.idle_source,
            idle_frame=args.idle_frame,
            stabilize=args.stabilize,
            lock_head=args.lock_head,
            head_ratio=args.head_ratio,
            neck_y=args.neck_y,
            move_speed=args.move_speed,
            hitbox_radius=args.hitbox_radius,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 2 if not rep["qc"]["pass"] else 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
