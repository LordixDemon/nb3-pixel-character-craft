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


def _merge_actions_catalog(
    act_cat_path: Path,
    base_catalog: dict[str, Any],
    new_entries: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Updates `ACTIONS_CATALOG.json` in place while preserving existing imported CC0 / photo /
    CMU action entries, enriched taxonomy metadata (`source`, `sourcePack`, `tags`, `cat`,
    `license`, `kind`, `slotLayout`, `bodyStyle`, `defaultDurations`), and top-level fields
    like `categories` and `license`.
    """
    if not act_cat_path.exists():
        catalog = dict(base_catalog)
        catalog["actionCount"] = len(new_entries)
        catalog["actions"] = list(new_entries)
        act_cat_path.write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return list(new_entries)

    prev = json.loads(act_cat_path.read_text(encoding="utf-8"))
    existing_actions = list(prev.get("actions", []))
    by_id: dict[str, dict[str, Any]] = {e["id"]: dict(e) for e in existing_actions if "id" in e}
    order: list[str] = [e["id"] for e in existing_actions if "id" in e]

    _STRUCTURAL_KEYS = (
        "label",
        "heightMode",
        "dirs",
        "dirOrder",
        "propScope",
        "cell",
        "frames",
        "stats",
        "skeleton",
        "ref2CardSE",
        "ref2CardNE",
    )

    for item in new_entries:
        iid = item["id"]
        if iid in by_id:
            merged_item = dict(by_id[iid])
            for key in _STRUCTURAL_KEYS:
                if key in item:
                    merged_item[key] = item[key]
            # Refresh enLabel/ruLabel only if missing in existing entry
            merged_item.setdefault("enLabel", item.get("enLabel", item["label"]))
            merged_item.setdefault("ruLabel", item.get("ruLabel", merged_item["enLabel"]))
            by_id[iid] = merged_item
        else:
            order.append(iid)
            by_id[iid] = dict(item)

    merged_actions = [by_id[iid] for iid in order]
    catalog = dict(prev)
    for k, v in base_catalog.items():
        if k in ("license", "categories") and k in prev:
            continue
        if k not in ("actionCount", "actions"):
            catalog[k] = v
    catalog["actionCount"] = len(merged_actions)
    catalog["actions"] = merged_actions
    act_cat_path.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return merged_actions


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

    cat_path = mroot / "MANNEQUIN_CATALOG.json"
    if cat_path.exists():
        manifest: dict[str, Any] = json.loads(cat_path.read_text(encoding="utf-8"))
    else:
        manifest = {}

    manifest["schemaVersion"] = 2
    manifest.setdefault("license", "CC0-1.0 Clean-Room Original")
    manifest.setdefault("perspectives", {})
    manifest.setdefault("archetypes", {})

    for pid, pdef in MANNEQUIN_PERSPECTIVES.items():
        manifest["perspectives"][pid] = {
            "label": pdef["en_label"],
            "enLabel": pdef["en_label"],
            "ruLabel": pdef["ru_label"],
            "dirs": [{"code": dc, "dirNum": dn, "yaw": yw} for dn, dc, yw in pdef["dirs"]],
            "canonicalCount": pdef["canonical_count"],
        }

    loco_audit_totals: dict[str, int] = {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0, "cardsBuilt": 0}
    prev_audit = manifest.get("audit") if isinstance(manifest.get("audit"), dict) else {}

    for aid in target_archs:
        cfg = ARCHETYPES[aid]
        loco_meta, loco_audit = build_archetype_locomotion(aid, mroot, verbose=verbose)
        for k in ("clipFrames", "clampedSlots", "seamTouches", "cardsBuilt"):
            loco_audit_totals[k] += int(loco_audit[k])

        prev_arch = manifest["archetypes"].get(aid)
        arch_entry: dict[str, Any] = dict(prev_arch) if isinstance(prev_arch, dict) else {}
        arch_entry.update(
            {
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
        )
        manifest["archetypes"][aid] = arch_entry

    # Build all 17 actions for studio_64 (mannequins/actions/) AND oakhaven_96 (mannequins/oakhaven_96/actions/)
    action_counts: list[int] = []
    if build_actions:
        if "studio_64" in target_archs:
            s64_act_dir = mroot / "actions"
            s64_entries, _ = build_archetype_actions(
                "studio_64",
                s64_act_dir,
                mroot,
                write_legacy_se_alias=True,
                path_prefix="mannequins/",
                verbose=verbose,
            )

            base_s64_catalog = {
                "schemaVersion": 2,
                "license": "CC0-1.0 Clean-Room Original",
                "baseArchetype": "studio_64",
                "cell": 64,
                "frames": 4,
                "nb3Grid": list(ARCHETYPES["studio_64"]["nb3_grid"]),
                "nb3CardSize1x4": list(ARCHETYPES["studio_64"]["card_size_1x4"]),
                "nb3Scale1x4": int(ARCHETYPES["studio_64"]["nb3_scale_1x4"]),
            }
            merged_s64 = _merge_actions_catalog(
                s64_act_dir / "ACTIONS_CATALOG.json", base_s64_catalog, s64_entries
            )
            manifest["archetypes"]["studio_64"]["actionCount"] = len(merged_s64)
            manifest["archetypes"]["studio_64"]["actions"] = merged_s64
            action_counts.append(len(merged_s64))

        if "oakhaven_96" in target_archs:
            oak_act_dir = mroot / "oakhaven_96" / "actions"
            oak_entries, _ = build_archetype_actions(
                "oakhaven_96",
                oak_act_dir,
                mroot,
                write_legacy_se_alias=False,
                path_prefix="",
                verbose=verbose,
            )

            base_oak_catalog = {
                "schemaVersion": 2,
                "license": "CC0-1.0 Clean-Room Original",
                "baseArchetype": "oakhaven_96",
                "cell": 96,
                "frames": 4,
                "nb3Grid": list(ARCHETYPES["oakhaven_96"]["nb3_grid"]),
                "nb3CardSize1x4": list(ARCHETYPES["oakhaven_96"]["card_size_1x4"]),
                "nb3Scale1x4": int(ARCHETYPES["oakhaven_96"]["nb3_scale_1x4"]),
            }
            merged_oak = _merge_actions_catalog(
                oak_act_dir / "ACTIONS_CATALOG.json", base_oak_catalog, oak_entries
            )
            manifest["archetypes"]["oakhaven_96"]["actionCount"] = len(merged_oak)
            manifest["archetypes"]["oakhaven_96"]["actions"] = merged_oak
            action_counts.append(len(merged_oak))

    # Aggregate audit totals consistently across all preserved + newly built action entries
    # (matching cc0_library.merge_entries_into_catalogs() and viewer/index.html semantics:
    # `cardsBuilt` counts action ref2 cards across all archetypes with action libraries).
    action_archs: dict[str, list[dict[str, Any]]] = {
        aid: arch["actions"]
        for aid, arch in manifest["archetypes"].items()
        if isinstance(arch, dict) and isinstance(arch.get("actions"), list) and arch["actions"]
    }

    if action_archs:
        action_clips = 0
        action_clamps = 0
        action_seams = 0
        action_cards = 0
        for entries in action_archs.values():
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                st = entry.get("stats") if isinstance(entry.get("stats"), dict) else {}
                action_clips += int(st.get("clipFrames", 0))
                action_clamps += int(st.get("clampedSlots", 0))
                action_seams += int(st.get("seamTouches", 0))
                action_cards += 2 if entry.get("ref2CardNE") else 1

        ref_aid = (
            "oakhaven_96"
            if "oakhaven_96" in action_archs
            else ("studio_64" if "studio_64" in action_archs else next(iter(action_archs)))
        )
        total_audit: dict[str, Any] = {
            "clipFrames": loco_audit_totals["clipFrames"] + action_clips,
            "clampedSlots": loco_audit_totals["clampedSlots"] + action_clamps,
            "seamTouches": loco_audit_totals["seamTouches"] + action_seams,
            "cardsBuilt": action_cards,
            "actionCountPerArchetype": action_counts[0] if action_counts else len(action_archs[ref_aid]),
        }
    else:
        total_audit = dict(loco_audit_totals)
        if "actionCountPerArchetype" in prev_audit:
            total_audit["actionCountPerArchetype"] = prev_audit["actionCountPerArchetype"]

    manifest["audit"] = total_audit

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
