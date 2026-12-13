"""
Unified Mannequin Library & Catalog Builder (`schemaVersion: 2`).
=================================================================
Builds ALL 5 archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`)
and ALL 17 actions (14 `uni_*` + 3 `rpg_*`) at native anatomical scale for BOTH
`studio_64` (`mannequins/actions/`, `160x90` -> `2560x1440` 16x) and `oakhaven_96`
(`mannequins/oakhaven_96/actions/`, `224x126` -> `2688x1512` 12x), emitting:
  - `mannequins/MANNEQUIN_CATALOG.json` (`schemaVersion: 2`, 100% viewer backward-compatible)
  - `mannequins/actions/ACTIONS_CATALOG.json` (17 actions for `studio_64`)
  - `mannequins/oakhaven_96/ACTIONS_CATALOG.json` (17 actions for `oakhaven_96`)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .mannequins import (
    build_archetype_actions,
    build_archetype_locomotion,
    render_master_qc_boards,
)
from .specs import ALL_ARCHETYPES, ARCHETYPES, MANNEQUIN_PERSPECTIVES


def default_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def build_library(
    man_root: str | Path | None = None,
    *,
    archetypes: list[str] | None = None,
    build_actions: bool = True,
    emit_qc_boards: bool = False,
    qc_dir: str | Path | None = None,
    verbose: bool = True,
) -> dict[str, Any]:
    """Builds the requested archetypes + 17-action suites and writes unified v2 catalogs."""
    repo_root = default_repo_root()
    mroot = Path(man_root) if man_root is not None else (repo_root / "mannequins")
    mroot.mkdir(parents=True, exist_ok=True)

    target_archs = list(archetypes) if archetypes is not None else list(ALL_ARCHETYPES)
    for aid in target_archs:
        if aid not in ARCHETYPES:
            raise ValueError(f"Unknown archetype {aid!r}; choose from {ALL_ARCHETYPES}")

    manifest: dict[str, Any] = {
        "schemaVersion": 2,
        "license": "CC0-1.0 Clean-Room Original",
        "perspectives": {},
        "archetypes": {},
    }

    for pid, pdef in MANNEQUIN_PERSPECTIVES.items():
        manifest["perspectives"][pid] = {
            "label": pdef["en_label"],
            "enLabel": pdef["en_label"],
            "ruLabel": pdef["ru_label"],
            "dirs": [{"code": dc, "dirNum": dn, "yaw": yw} for dn, dc, yw in pdef["dirs"]],
            "canonicalCount": pdef["canonical_count"],
        }

    total_audit = {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0, "cardsBuilt": 0}

    for aid in target_archs:
        cfg = ARCHETYPES[aid]
        loco_meta, loco_audit = build_archetype_locomotion(aid, mroot, verbose=verbose)
        for k in total_audit:
            total_audit[k] += loco_audit[k]

        arch_entry: dict[str, Any] = {
            "id": aid,
            "name": cfg["en_name"],
            "enName": cfg["en_name"],
            "ruName": cfg["ru_name"],
            "cell": int(cfg["cell"]),
            "footY": int(cfg["foot_y"]),
            "headRatio": float(cfg["head_ratio"]),
            "targetH": cfg["target_h"],
            "ratio": cfg["ratio"],
            "ruRatio": cfg["ru_ratio"],
            "games": cfg["games"],
            "ruGames": cfg["ru_games"],
            "styleNote": cfg["style_note"],
            "ruStyleNote": cfg["ru_style_note"],
            "nb3Grid": list(cfg["nb3_grid"]),
            "nb3CardSize1x4": list(cfg["card_size_1x4"]),
            "nb3Scale1x4": int(cfg["nb3_scale_1x4"]),
            "nb3Grid2x4": list(cfg["nb3_grid_2x4"]) if cfg.get("nb3_grid_2x4") is not None else None,
            "nb3CardSize2x4": list(cfg["card_size_2x4"]) if cfg.get("card_size_2x4") is not None else None,
            "nb3Scale2x4": int(cfg["nb3_scale_2x4"]) if cfg.get("nb3_scale_2x4") is not None else None,
            "locomotion": loco_meta,
        }
        manifest["archetypes"][aid] = arch_entry

    # Build all 17 actions for studio_64 (mannequins/actions/) AND oakhaven_96 (mannequins/oakhaven_96/actions/)
    if build_actions:
        if "studio_64" in target_archs:
            s64_act_dir = mroot / "actions"
            s64_entries, s64_audit = build_archetype_actions(
                "studio_64",
                s64_act_dir,
                mroot,
                write_legacy_se_alias=True,
                path_prefix="mannequins/",
                verbose=verbose,
            )
            for k in total_audit:
                total_audit[k] += s64_audit[k]

            actions_catalog = {
                "schemaVersion": 2,
                "license": "CC0-1.0 Clean-Room Original",
                "baseArchetype": "studio_64",
                "cell": 64,
                "frames": 4,
                "nb3Grid": list(ARCHETYPES["studio_64"]["nb3_grid"]),
                "nb3CardSize1x4": list(ARCHETYPES["studio_64"]["card_size_1x4"]),
                "nb3Scale1x4": int(ARCHETYPES["studio_64"]["nb3_scale_1x4"]),
                "actionCount": len(s64_entries),
                "actions": s64_entries,
            }
            (s64_act_dir / "ACTIONS_CATALOG.json").write_text(
                json.dumps(actions_catalog, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            manifest["archetypes"]["studio_64"]["actionCount"] = len(s64_entries)
            manifest["archetypes"]["studio_64"]["actions"] = s64_entries

        if "oakhaven_96" in target_archs:
            oak_act_dir = mroot / "oakhaven_96" / "actions"
            oak_entries, oak_audit = build_archetype_actions(
                "oakhaven_96",
                oak_act_dir,
                mroot,
                write_legacy_se_alias=False,
                path_prefix="",
                verbose=verbose,
            )
            for k in total_audit:
                total_audit[k] += oak_audit[k]

            oak_actions_catalog = {
                "schemaVersion": 2,
                "license": "CC0-1.0 Clean-Room Original",
                "baseArchetype": "oakhaven_96",
                "cell": 96,
                "frames": 4,
                "nb3Grid": list(ARCHETYPES["oakhaven_96"]["nb3_grid"]),
                "nb3CardSize1x4": list(ARCHETYPES["oakhaven_96"]["card_size_1x4"]),
                "nb3Scale1x4": int(ARCHETYPES["oakhaven_96"]["nb3_scale_1x4"]),
                "actionCount": len(oak_entries),
                "actions": oak_entries,
            }
            (oak_act_dir / "ACTIONS_CATALOG.json").write_text(
                json.dumps(oak_actions_catalog, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            manifest["archetypes"]["oakhaven_96"]["actionCount"] = len(oak_entries)
            manifest["archetypes"]["oakhaven_96"]["actions"] = oak_entries

    manifest["audit"] = total_audit

    cat_path = mroot / "MANNEQUIN_CATALOG.json"
    cat_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if emit_qc_boards:
        qdir = Path(qc_dir) if qc_dir is not None else (repo_root / "scratch_qc")
        render_master_qc_boards(mroot, qdir, archetypes=target_archs)

    if verbose:
        print(
            f"[DONE] Built {len(target_archs)} archetypes -> {cat_path} "
            f"(cards={total_audit['cardsBuilt']}, clips={total_audit['clipFrames']}, "
            f"clamped={total_audit['clampedSlots']}, seams={total_audit['seamTouches']})"
        )
    return manifest
