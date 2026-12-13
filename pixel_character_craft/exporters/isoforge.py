"""
Native `isoforge_schema` CharacterDef & AnimClipDef Exporter.
=============================================================
- P1-6 #5 Fix:
  - Supports `--custom-clip-id <id>` writing into `CharacterDef.customClips`.
  - Safely handles `"clips": null` / `"customClips": null` on JSON merge.
  - Preserves all existing fields (`paperDollLayers`, `defaultDialogueId`, `shopId`,
    `customClips`, `footPivot`, `hitboxRadius`, `moveSpeedCellsPerSec`, etc.) on merge.
  - When `merge_character_json` is passed without `isoforge_json_path`, writes back
    cleanly to the merged JSON path.
- P1-6 #8 Fix: Uses symmetric `topdown4` `dirToRow` from `specs.build_dir_to_row_map`.
- P1-6 #9 Fix: Proportionally scaled `foot_band` (`max(3, round(h*0.08))`) in
  `detect_heel_strike_frames` + flat-span noise guard (`span_rng < 3` favors canonical
  Richard Williams `(0, half)` contact frames!).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from ..specs import (
    ALL_FACING_DIRS_CANONICAL_ORDER,
    DEFAULT_STATE_DURATIONS,
    build_dir_to_row_map,
)


def detect_heel_strike_frames(
    sheet: Image.Image,
    row_dirs: list[str],
    cell: int,
    n_frames: int,
) -> dict[str, str]:
    """
    Detects left & right heel-strike contact frames from lowest foot y1 + widest foot span.
    Scales `foot_band` proportionally (`max(3, round(h*0.08))`) and guards against flat-span
    1px silhouette noise (`span_rng < 3` -> favor canonical Richard Williams `(0, half)`).
    """
    if n_frames < 4:
        return {}
    arr = np.array(sheet.convert("RGBA"))
    scores = np.zeros(n_frames, dtype=np.float64)
    total_weight = 0.0

    for r_idx, dir_code in enumerate(row_dirs):
        w = 2.0 if dir_code in ("SE", "SW", "E", "W") else 1.0
        y1s = np.zeros(n_frames, dtype=np.float64)
        spans = np.zeros(n_frames, dtype=np.float64)
        valid = True
        for f in range(n_frames):
            fr = arr[r_idx * cell : (r_idx + 1) * cell, f * cell : (f + 1) * cell]
            a = fr[..., 3] > 0
            ys = np.where(a)[0]
            if len(ys) == 0:
                valid = False
                break
            y0, y1 = int(ys.min()), int(ys.max())
            h = y1 - y0 + 1
            y1s[f] = float(y1)
            foot_band_h = max(3, int(round(h * 0.08)))
            foot_band = a[max(y0, y1 - foot_band_h + 1) : y1 + 1, :]
            fxs = np.where(foot_band.any(axis=0))[0]
            spans[f] = float(fxs.max() - fxs.min() + 1) if len(fxs) else 0.0

        if not valid:
            continue

        span_rng = float(spans.max() - spans.min())
        y1_rng = float(y1s.max() - y1s.min())

        # Guard against flat-span 1-2px silhouette noise hijacking canonical contact frames!
        norm_span = (spans - spans.min()) / span_rng if span_rng >= 3.0 else np.zeros_like(spans)
        norm_y1 = (y1s - y1s.min()) / y1_rng if y1_rng >= 1.0 else np.zeros_like(y1s)

        scores += w * (0.65 * norm_span + 0.35 * norm_y1)
        total_weight += w

    half = n_frames // 2
    if total_weight <= 0.0:
        return {"0": "step_left", str(half): "step_right"}

    scores /= total_weight
    best_k = 0
    best_pair_score = -1e9
    for k in range(half):
        pair_sc = float(scores[k] + scores[k + half])
        # Gentle tie-break favoring canonical Richard Williams Contact pair (0, half)
        if k == 0:
            pair_sc += 0.06
        if pair_sc > best_pair_score:
            best_pair_score = pair_sc
            best_k = k

    return {
        str(best_k): "step_left",
        str(best_k + half): "step_right",
    }


def build_anim_clip_def(
    *,
    state: str,
    sheet_asset: str,
    cell: int,
    frame_count: int,
    perspective: str,
    frame_events: dict[str, str] | None = None,
    frame_durations_sec: list[float] | None = None,
    loop: bool = True,
) -> dict[str, Any]:
    """Builds a 100% native `AnimClipDef` JSON dict matching `isoforge_schema`."""
    if frame_durations_sec is None:
        base_dur = DEFAULT_STATE_DURATIONS.get(state, [0.12] * frame_count)
        if len(base_dur) == frame_count:
            durs = list(base_dur)
        else:
            durs = [round(base_dur[0], 4)] * frame_count
    else:
        durs = [float(x) for x in frame_durations_sec]

    dir_to_row = build_dir_to_row_map(perspective)
    dir_flip_h = {d: False for d in ALL_FACING_DIRS_CANONICAL_ORDER}

    clip: dict[str, Any] = {
        "state": state,
        "sheetAsset": sheet_asset,
        "frameWidth": int(cell),
        "frameHeight": int(cell),
        "frameCount": int(frame_count),
        "frameDurationsSec": durs,
        "loop": bool(loop),
        "dirToRow": dir_to_row,
        "dirFlipH": dir_flip_h,
    }
    if frame_events:
        clip["frameEvents"] = dict(frame_events)
    return clip


def compute_normalized_foot_pivot(
    sheet: Image.Image,
    cell: int,
    default_foot_y: int,
) -> dict[str, float]:
    """Computes normalized IsoPoint2D footPivot matching `CharacterDef.footPivot`."""
    arr = np.array(sheet.convert("RGBA"))
    n_rows = sheet.height // cell
    n_cols = sheet.width // cell
    y1s: list[int] = []
    for r in range(n_rows):
        for c in range(n_cols):
            sub = arr[r * cell : (r + 1) * cell, c * cell : (c + 1) * cell]
            ys = np.where(sub[..., 3] > 0)[0]
            if len(ys):
                y1s.append(int(ys.max()))
    foot_y_px = float(np.median(y1s)) if y1s else float(default_foot_y)
    return {
        "x": 0.5,
        "y": round(foot_y_px / float(cell), 4),
    }


def export_character_def(
    *,
    sheet: Image.Image,
    out_png_path: Path,
    cell: int,
    default_foot_y: int,
    n_frames: int,
    perspective: str,
    state: str,
    prefix: str = "",
    char_id: str | None = None,
    char_name: str | None = None,
    role: str = "villager",
    sheet_asset: str | None = None,
    idle_sheet_asset: str | None = None,
    idle_out_path: str | Path | None = None,
    frame_events: dict[str, str] | None = None,
    custom_clip_id: str | None = None,
    isoforge_json_path: str | Path | None = None,
    merge_character_json: str | Path | None = None,
    move_speed: float = 3.4,
    hitbox_radius: float = 0.35,
) -> tuple[Path, dict[str, Any]]:
    """
    Creates or merges a native `isoforge_schema` `CharacterDef` JSON file.

    - Safely handles `"clips": null` / `"customClips": null` in merged files.
    - Preserves `paperDollLayers`, `defaultDialogueId`, `shopId`, `customClips`, etc.
    - Writes to `customClips[custom_clip_id]` when `custom_clip_id` is supplied.
    - When `merge_character_json` is provided without `isoforge_json_path`, writes back
      cleanly to `merge_character_json`.
    """
    cid = char_id or (prefix if prefix else out_png_path.stem)
    cname = char_name or cid.replace("_", " ").title()
    main_asset = sheet_asset or f"sprites/characters/{out_png_path.name}"

    clip_state = "custom" if custom_clip_id and state not in DEFAULT_STATE_DURATIONS else state
    main_clip = build_anim_clip_def(
        state=clip_state,
        sheet_asset=main_asset,
        cell=cell,
        frame_count=n_frames,
        perspective=perspective,
        frame_events=frame_events,
        loop=True,
    )

    merge_p = Path(merge_character_json) if merge_character_json else None
    if merge_p is not None and merge_p.exists():
        character_def = json.loads(merge_p.read_text(encoding="utf-8"))
        # Safely handle null clips / customClips
        clips_map: dict[str, Any] = dict(character_def.get("clips") or {})
        raw_custom = character_def.get("customClips")
        custom_clips_map: dict[str, Any] | None = (
            dict(raw_custom) if isinstance(raw_custom, dict) else (None if raw_custom is None else {})
        )
    else:
        clips_map = {}
        custom_clips_map = None
        character_def = {
            "id": cid,
            "name": cname,
            "role": role,
            "isPaperDoll": False,
            "clips": clips_map,
            "footPivot": compute_normalized_foot_pivot(sheet, cell, default_foot_y),
            "hitboxRadius": float(hitbox_radius),
            "moveSpeedCellsPerSec": float(move_speed),
        }

    if custom_clip_id:
        if custom_clips_map is None:
            custom_clips_map = {}
        custom_clips_map[custom_clip_id] = main_clip
        character_def["customClips"] = custom_clips_map
    else:
        clips_map[state] = main_clip
        if custom_clips_map is not None:
            character_def["customClips"] = custom_clips_map

    if idle_out_path is not None:
        idle_p = Path(idle_out_path)
        i_asset = idle_sheet_asset or f"sprites/characters/{idle_p.name}"
        clips_map["idle"] = build_anim_clip_def(
            state="idle",
            sheet_asset=i_asset,
            cell=cell,
            frame_count=4,
            perspective=perspective,
            frame_events=None,
            loop=True,
        )

    character_def["clips"] = clips_map

    # When --merge-character-json is passed without --isoforge-json, write back to merged path!
    if isoforge_json_path is not None:
        json_p = Path(isoforge_json_path)
    elif merge_p is not None:
        json_p = merge_p
    else:
        json_p = out_png_path.with_suffix(".character.json")

    json_p.parent.mkdir(parents=True, exist_ok=True)
    json_p.write_text(json.dumps(character_def, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return json_p, character_def
