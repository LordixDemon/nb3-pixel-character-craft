# Game Engine Import Cheat Sheet (IsoForge · Godot 4 · Unity · Phaser 3 · RPG Maker)

Every sprite sheet assembled by `pcc assemble` (`tools/assemble_sheet.py`) — including locomotion (`iso8`, `iso8_full`, `topdown4`), zero-cost synthesized `idle`, all **618 ready-made poses & animations** (**225 Female 3D Photo Poses** + **162 CMU Mocap clips** + **231 Core CC0/IK actions**), and custom **`.glb`/`.gltf`/`.bvh` retargeted actions** — uses **strict uniform square cells**, **nearest-neighbor crisp pixels**, and a **consistent `foot_y` ground baseline** so Y-sorting, ground shadows, and furniture occlusion align pixel-for-pixel.

---

## 1. Ground Pivot (`foot_y`), Normalized Anchors & Playback Timing

| Archetype | Cell Size | `foot_y` (px from top) | Ground Pivot `(x, y)` | Bottom Margin (`cell - foot_y`) | Normalized Y (`foot_y / cell`) | Godot Offset Y (`-(foot_y - cell/2)`) | Unity Pivot Y (`(cell - foot_y) / cell`) |
|---|---|---|---|---|---|---|---|
| **`chibi_32`** | `32×32` | `27` | `(16, 27)` | `5px` | `0.8438` | `-11px` | `0.15625` |
| **`cozy_48`** | `48×48` | `40` | `(24, 40)` | `8px` | `0.8333` | `-16px` | `0.16667` |
| **`studio_64`** | `64×64` | `58` | `(32, 58)` | `6px` | `0.9063` | `-26px` | `0.09375` |
| **`oakhaven_96`** | `96×96` | `87` | `(48, 87)` | `9px` | `0.9063` | `-39px` | `0.09375` |
| **`heroic_128`** | `128×128` | `110` | `(64, 110)` | `18px` | `0.8594` | `-46px` | `0.140625` |

### Recommended Animation Timing (Synced with `specs.py` & `ACTIONS_CATALOG.json`)

Every entry in the **618-Pose Catalog** ships with hand-tuned per-frame `defaultDurations` inside `ACTIONS_CATALOG.json` (previewable live with `Auto / 2 / 4 / 6 / 8 / 12 FPS` inside `viewer/index.html`!). Baseline defaults by category/state:

| State / Category Group | Frame / Slot Count | Per-Frame Duration (sec) | Approx. FPS | Loop |
|---|---|---|---|---|
| **`walk`** | `8` | `[0.105] × 8` | **`9.5 FPS`** (`8–10 FPS`) | Yes |
| **`run`** | `8` | `[0.075] × 8` | **`13.3 FPS`** (`11–14 FPS`) | Yes |
| **`idle`** *(Zero-Cost Synth)* | `4` | `[0.34, 0.28, 0.28, 0.16]` *(blink on F4)* | Variable (`~4 FPS`) | Yes |
| **`idle`** *(Mannequin 8f)* | `8` | `[0.16] × 8` | **`5–7 FPS`** | Yes |
| **Photo Poses (`pp_*`, `turntable_4`)** | `4` angles (`S/SE/E/NE`) | Static single angle (or `0.55–0.75s` turntable) | Static / Turntable | Static pose reference |
| **CMU Dance & Runway (`dance_ballet`, `dance_social`, `walk_stylized`)** | `4` | `0.14–0.18s` *(use `defaultDurations`!)* | **`6–7 FPS`** | Yes |
| **CMU Yoga, Acting & Martial (`fitness_acro`, `everyday_expressive`, `martial_arts`)** | `4` | `0.14–0.22s` *(use `defaultDurations`!)* | **`5–7 FPS`** | Loop or one-shot |
| **`sit_rest`** (`uni_sleep_bed`, `rpg_sit_chair`, `kk_sit_*`) | `4` | `[0.36, 0.32, 0.36, 0.32]` | **`3 FPS`** | Yes *(one-shot for enter/exit)* |
| **`melee` / `ranged_magic`** (`qt_sword_*`, `kk_melee_*`, `kk_ranged_*`) | `4` | `0.10–0.16s` *(use `defaultDurations`!)* | **`7–10 FPS`** | One-shot *(loop for idle/spin)* |
| **`farming_craft`** (`rpg_forge_hammer`, `qt_farm_*`, `kk_chopping`, `kk_pickaxing`) | `4` | `[0.16, 0.18, 0.12, 0.18]` | **`6 FPS`** | Yes |
| **`fishing` / `traversal` / `social_dance`** (`kk_fishing_*`, `qt_roll`, `qt_dance_loop`) | `4` | `0.14–0.20s` *(use `defaultDurations`!)* | **`5–7 FPS`** | Loop *(one-shot for roll/cast/catch)* |
| **`reactions` / `special`** (`kk_hit_*`, `kk_death_*`, `kk_skeletons_*`, `qt_zombie_*`) | `4` | `0.14–0.22s` | **`5–7 FPS`** | One-shot for hit/death/awaken |

### Row & Column Order (All 5 Perspectives + Photo-Pose Turntable)
- **`topdown4`** (`4 rows × 8 cols`): Row `0 = S (Down)`, `1 = E (Right)`, `2 = N (Up)`, `3 = W (Left)`
- **`iso8`** (`8 rows × 8 cols`, 5 canonical + 3 mirrored): Row `0 = S`, `1 = SE`, `2 = E`, `3 = NE`, `4 = N`, `5 = NW`, `6 = W`, `7 = SW`
- **`iso8_full`** (`8 rows × 8 cols`, all 8 bespoke non-mirrored): Row `0 = S`, `1 = SE`, `2 = E`, `3 = NE`, `4 = N`, `5 = NW`, `6 = W`, `7 = SW`
- **`action2`** (`2 rows × 4 cols`): Row `0 = SE`, `1 = SW`
- **`action4`** (`4 rows × 4 cols`): Row `0 = SE`, `1 = SW`, `2 = NE`, `3 = NW`
- **Photo Poses (`turntable_4`, `2 rows × 4 cols`)**: Col `0 = S 0° Front`, `1 = SE 45° 3/4`, `2 = E 90° Side`, `3 = NE 135° Back` (Row `0 = normal`, Row `1 = horizontal mirror`).

---

## 2. Native IsoForge (`isoforge_schema`) `CharacterDef` & Batch `customClips` Export

`pcc assemble --emit-isoforge-json` exports a schema-native `CharacterDef` JSON directly consumable by IsoForge without manual editing. Open the **Pose Pack Builder** tab in `viewer/index.html` to pick any of **9 curated presets** (including **Editorial Photo Shoot**, **Runway / Ballet / Dance**, **Yoga & Flexibility**, and 6 RPG classes) and 1-click download a ready-to-run batch script!

```bash
# 1. Assemble walk + zero-cost 4-frame idle + synchronized glow + CharacterDef JSON
pcc assemble \
  --perspective iso8 \
  --archetype oakhaven_96 \
  --input-dir pixel_chars/garrick/strips \
  --prefix garrick \
  --state walk \
  --stabilize \
  --synth-idle \
  --emit-isoforge-json \
  --char-id garrick \
  --char-name "Garrick the Blacksmith" \
  --role blacksmith \
  --sheet-asset sprites/characters/garrick_walk.png \
  --idle-sheet-asset sprites/characters/garrick_idle.png \
  --output out/garrick_walk.png

# 2. Merge ANY 2-dir or 4-dir animation (CMU Mocap, KayKit, Quaternius, IK, or custom GLB/BVH) into CharacterDef.customClips
pcc assemble \
  --perspective action2 \
  --archetype oakhaven_96 \
  --input-dir pixel_chars/garrick/strips \
  --prefix cmu_05_02_ballet_pirouette \
  --state custom \
  --custom-clip-id cmu_05_02_ballet_pirouette \
  --sheet-asset sprites/characters/garrick_ballet_pirouette.png \
  --merge-character-json out/garrick_walk.character.json \
  --output out/garrick_ballet_pirouette.png

pcc assemble \
  --perspective action4 \
  --archetype oakhaven_96 \
  --input-dir pixel_chars/garrick/strips \
  --prefix qt_sword_heavy_combo \
  --state custom \
  --custom-clip-id qt_sword_heavy_combo \
  --sheet-asset sprites/characters/garrick_sword_heavy_combo.png \
  --merge-character-json out/garrick_walk.character.json \
  --output out/garrick_sword_heavy_combo.png
```

### What `exporters/isoforge.py` Emits Automatically
- **Exact camelCase `FacingDir` `dirToRow`** across all 8 enum keys (`south`, `southEast`, `east`, `northEast`, `north`, `northWest`, `west`, `southWest`), including mirror-symmetric `topdown4` fallback and `action2`/`action4` mappings, with `dirFlipH` all `false`.
- **Normalized `footPivot`** (`{ "x": 0.5, "y": median(y1) / cell }`) matching `IsoPoint2D`.
- **Automatic Heel-Strike `frameEvents`**: Detects left & right contact frames (`{ "0": "step_left", "4": "step_right" }`) so footstep SFX lock onto actual heel strikes.
- **Companion Emissive Glow Sheets**: When strips were extracted with `--emit-glow`, `pcc assemble` builds `<stem>_glow.png` (and `<idle_stem>_glow.png`) with 100% identical per-frame `dx` shifts and mirroring.
- **Safe Non-Destructive JSON Merge**: `--merge-character-json` preserves `paperDollLayers`, `defaultDialogueId`, `shopId`, `footPivot`, `hitboxRadius`, `moveSpeedCellsPerSec`, and existing `clips`/`customClips`.

```json
{
  "id": "garrick",
  "name": "Garrick the Blacksmith",
  "role": "blacksmith",
  "isPaperDoll": false,
  "clips": {
    "walk": {
      "state": "walk",
      "sheetAsset": "sprites/characters/garrick_walk.png",
      "frameWidth": 96,
      "frameHeight": 96,
      "frameCount": 8,
      "frameDurationsSec": [0.105, 0.105, 0.105, 0.105, 0.105, 0.105, 0.105, 0.105],
      "loop": true,
      "dirToRow": {
        "south": 0, "southEast": 1, "east": 2, "northEast": 3,
        "north": 4, "northWest": 5, "west": 6, "southWest": 7
      },
      "dirFlipH": {
        "south": false, "southEast": false, "east": false, "northEast": false,
        "north": false, "northWest": false, "west": false, "southWest": false
      },
      "frameEvents": { "0": "step_left", "4": "step_right" }
    }
  },
  "customClips": {
    "cmu_05_02_ballet_pirouette": {
      "state": "custom",
      "sheetAsset": "sprites/characters/garrick_ballet_pirouette.png",
      "frameWidth": 96,
      "frameHeight": 96,
      "frameCount": 4,
      "frameDurationsSec": [0.16, 0.16, 0.16, 0.16],
      "loop": true
    },
    "qt_sword_heavy_combo": {
      "state": "custom",
      "sheetAsset": "sprites/characters/garrick_sword_heavy_combo.png",
      "frameWidth": 96,
      "frameHeight": 96,
      "frameCount": 4,
      "frameDurationsSec": [0.11, 0.10, 0.13, 0.14],
      "loop": false
    }
  },
  "footPivot": { "x": 0.5, "y": 0.9063 },
  "hitboxRadius": 0.35,
  "moveSpeedCellsPerSec": 3.4
}
```

---

## 3. Godot 4 (10-Second Setup)

1. Project Settings → Rendering → Textures → Default Texture Filter: **`Nearest`** (disables blurry bilinear filtering).
2. Add a `Sprite2D` under your `CharacterBody2D` (with `Y Sort Enabled = true` on the parent tilemap/world):
   - **Texture**: drop `<char>_walk.png` or any assembled `<char>_<action_id>.png` (and optional `*_glow.png` on a child `Sprite2D` with `CanvasItemMaterial` Additive blend!)
   - **Animation → Hframes**: `8` (`4` for synthesized idle, photo-pose turnarounds, or any 4-frame action clip)
   - **Animation → Vframes**: `4` (`topdown4` / `action4`), `8` (`iso8` / `iso8_full`), or `2` (`action2` / `turntable_4`)
   - **Offset → Centered**: `ON`, **Offset Y**: `-(foot_y - cell / 2)` — e.g., `studio_64`: **`-26px`**, `oakhaven_96`: **`-39px`** so the node's `(0, 0)` origin sits directly between the character's feet!

---

## 4. Unity (2D URP / Built-In)

1. Select `<char>_walk.png` (or `<char>_<action_id>.png`) in Project Inspector:
   - **Texture Type**: `Sprite (2D and UI)`
   - **Sprite Mode**: `Multiple`
   - **Pixels Per Unit**: `32` (or `64` / `96` matching your tilemap)
   - **Filter Mode**: **`Point (no filter)`**
   - **Compression**: **`None`** (prevents pixel color banding!)
2. Open **Sprite Editor → Slice → Grid By Cell Size** (`32×32`, `48×48`, `64×64`, `96×96`, or `128×128`), set **Pivot = Custom** with `X = 0.5` and `Y = (cell - foot_y) / cell` (e.g., `studio_64` & `oakhaven_96`: **`Y = 0.09375`**), click **Slice → Apply**.

---

## 5. Phaser 3 / HTML5 Canvas

```js
// Preload (set pixelArt: true in Phaser.Game config!)
this.load.spritesheet('hero_walk', 'out/hero_walk.png', {
  frameWidth: 96,   // or 32 / 48 / 64 / 128
  frameHeight: 96,
});
this.load.spritesheet('hero_ballet', 'out/hero_cmu_05_02_ballet_pirouette.png', {
  frameWidth: 96,
  frameHeight: 96,
});

// Create animations (iso8 / iso8_full row order: S, SE, E, NE, N, NW, W, SW)
['S', 'SE', 'E', 'NE', 'N', 'NW', 'W', 'SW'].forEach((dir, row) => {
  this.anims.create({
    key: `hero_walk_${dir}`,
    frames: this.anims.generateFrameNumbers('hero_walk', { start: row * 8, end: row * 8 + 7 }),
    frameRate: 9.5,
    repeat: -1,
  });
});

// Create 2-dir CMU dance clip (action2 row order: SE, SW)
['SE', 'SW'].forEach((dir, row) => {
  this.anims.create({
    key: `hero_ballet_${dir}`,
    frames: this.anims.generateFrameNumbers('hero_ballet', { start: row * 4, end: row * 4 + 3 }),
    frameRate: 6.25,
    repeat: -1,
  });
});

// Set foot anchor (oakhaven_96: foot_y = 87 -> 87 / 96 = 0.90625)
hero.setOrigin(0.5, 87 / 96);
```

---

## 6. RPG Maker MZ / MV Notes

- RPG Maker's native `$char.png` uses `3 columns × 4 rows` (`Down, Left, Right, Up`). To adapt a `topdown4` sheet (`8 cols × 4 rows`), either install a standard 8-frame character-movement plugin or sample frames `[F1, F3, F5]` with row order `[0, 3, 1, 2]`.
