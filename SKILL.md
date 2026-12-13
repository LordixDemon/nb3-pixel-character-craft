---
name: nb3-pixel-character-craft
description: >-
  Use this skill when creating, restyling, animating, extracting, or exporting true-pixel
  2D game character sprite sheets and photo-posing character turnarounds (Isometric
  8-direction `iso8` / asymmetric `iso8_full`, Top-Down 4-direction `topdown4`, zero-cost
  procedural idle synthesis, 618 ready-made poses & animations across 23 categories —
  including 225 4-angle Female 3D Photo Poses, 162 CMU Mocap dance/runway/fitness BVH clips,
  and 231 CC0 game actions — plus zero-Blender `.glb`/`.gltf`/`.bvh` motion retargeting)
  with Nano Banana 3 (NB3) or Flux ControlNet. Bundles 5 clean-room Soft-Spine 2-Bone IK
  body archetypes (32x32 Chibi, 48x48 Cozy RPG, 64x64 Studio Iso/RPG, 96x96 Oakhaven HiDPI,
  128x128 Heroic HD), 12 Style Starters, the modular `pixel_character_craft` v2.3 package
  (`pcc` CLI), Vector RGB Medoid phase-locked extraction, violet-safe chroma-keying,
  emissive glow masks, ground-safe core stabilization, the bilingual RU/EN 618-Pose
  Interactive Stand (`viewer/index.html`), and native IsoForge / Godot 4 / Unity / Phaser 3
  / RPG Maker export.
---

# Nano Banana 3 Pixel Character Craft v2.3 (`nb3-pixel-character-craft`)

**Pick a Studio Style Starter → Restyle it into your character in Nano Banana 3 → Stamp onto Soft-Spine 2-Bone IK Mannequins or Any of 618 Ready-Made Poses & Animations (`225` Female 3D Photo Poses + `162` CMU Mocap Clips + `231` CC0 Game Actions — or Retarget ANY `.glb`/`.gltf`/`.bvh` Motion with Zero Blender!) → Extract with Vector RGB Medoid & Per-Slot Phase-Lock → Synthesize Zero-Cost Idle → Auto-Assemble & Export Game-Ready Sprite Sheets.**

- **5 anatomical body archetypes**: `chibi_32` · `cozy_48` · `studio_64` *(Flagship 64px)* · **`oakhaven_96`** *(HiDPI 96px, `foot_y=87`, `#3B2D36` warm contour)* · `heroic_128`.
- **Single-Shot `2×4` Flagship Locomotion Workflow**: For `chibi_32`, `cozy_48`, `studio_64`, and `oakhaven_96`, use the bundled **4:3 `2×4` cards (`ref2_<cycle>_<DIR>_2x4.png`)** to generate **all 8 frames in ONE single NB3 call** (`5 calls` for `iso8`, `3 calls` for `topdown4`, `8 calls` for non-mirrored `iso8_full`). (`heroic_128` uses `16:9` `1×4` `h0 + h1` split cards at `10×`.)
- **5 camera / assembly perspectives**: `iso8` (5 canonical + 3 auto-mirrored), **`iso8_full`** (8 bespoke non-mirrored directions for asymmetric gear), `topdown4` (3 canonical + `W ← E` mirror), `action2` (`SE → SE, SW`), and `action4` (`SE, NE → SE, SW, NE, NW`).
- **618 Ready-Made Poses & Animations across 23 Categories** (`0` clipFrames, 100% bilingual EN/RU labels & tags) built natively for **BOTH `oakhaven_96` (`224×126`, `12×`)** in [oakhaven_96/actions/ACTIONS_CATALOG.json](./mannequins/oakhaven_96/actions/ACTIONS_CATALOG.json) AND **`studio_64` (`160×90`, `16×`)** in [actions/ACTIONS_CATALOG.json](./mannequins/actions/ACTIONS_CATALOG.json):
  - **`225` Female 3D Photo Poses (`pp_*`, `kind: "photo_pose"`, `slotLayout: "turntable_4"`)**: Opensegra MIT / Shisei CC0 landmarks across 7 photo-posing categories (`photo_glamour`, `photo_standing`, `photo_sitting`, `photo_kneeling`, `photo_lying`, `photo_flexibility`, `photo_gestures`), rendered as **4-angle turnarounds (`S 0° / SE 45° / E 90° / NE 135°`)**.
  - **`162` CMU Mocap Real BVH Clips (`cmu_*`, Public Domain)**: 6 expressive categories (`dance_ballet`, `dance_social`, `walk_stylized`, `fitness_acro`, `everyday_expressive`, `martial_arts` — `108` feminine + `54` neutral).
  - **`231` Core CC0 / Built-in IK Game Actions**: `130` KayKit CC0 (`kk_*`) + `42` Quaternius UAL1 CC0 + `42` Quaternius UAL2 CC0 (`qt_*`) + `17` Built-in 2-Bone IK (`uni_*`, `rpg_*`) across 10 RPG categories.
- **Universal Zero-Blender `.glb` / `.gltf` / `.bvh` Motion Importer**: Convert ANY humanoid animation from Mixamo, KayKit, Quaternius, Ready Player Me, CMU Mocap, or Blender into zero-clip `#FF00FF` pose cards via `pcc import-glb` and `pcc import-bvh`.
- **Zero-Cost Procedural Idle Synth (`--synth-idle`)**: Derives a 4-frame breathing + symmetric skin-agnostic eye-blink idle sheet directly from your assembled walk sheet at **0 extra NB3 calls**.
- **Bilingual `RU / EN` 618-Pose Interactive Stand (`viewer/index.html`)**: Default `RU` with instant `RU / EN` switch, Top Mode Bar (`All 618` / `Photo Poses 225` / `Animations 393` / `Feminine 333`), 4-angle turntable switcher + per-card angle chips, Studio Inspector Modal with 1-click single-angle PNG crop exports & bilingual prompts, and Pose Pack Builder with 9 curated presets.

---

## 0. Mandatory Agent Protocol (Read Before Generating Anything!)

1. **Interactive 4-Question Onboarding** — If the user gives a broad request (e.g., *"make a pixel RPG character"*), NEVER guess blindly or burn image credits immediately. Confirm these 4 choices first:
   - **Perspective**: `iso8` (Isometric 8-dir, **5 calls/cycle** via `2×4`), `iso8_full` (Asymmetric 8-dir, **8 calls/cycle**), `topdown4` (Top-Down 4-dir, **3 calls/cycle**), or **4-Angle Photo-Pose Turnaround (`S/SE/E/NE`)**?
   - **Body Archetype**: `chibi_32` (`32×32`), `cozy_48` (`48×48`), `studio_64` (`64×64`, Flagship), `oakhaven_96` (`96×96`, HiDPI `#3B2D36`), or `heroic_128` (`128×128`)?
   - **Starting Point**: Restyle one of our 12 bundled **Style Starters** (`jp_urban` / `cn_xianxia` / `west_fantasy` in [STARTER_CATALOG.json](./starters/STARTER_CATALOG.json)) OR use the user's own character sprite (`ref1`)?
   - **Pose / Animation Scope**: Single-direction **Pilot Test** (**2 calls** with `2×4`), full **Walk** (+ optional **0-call `--synth-idle`**!), selected **Female Photo Poses (`pp_*`)**, **CMU Dance/Runway/Yoga clips (`cmu_*`)**, **Core CC0 Game Actions (`kk_*`/`qt_*`/`uni_*`/`rpg_*`)**, or custom `.glb`/`.bvh` import?
2. **Strict Workspace Isolation** — **NEVER write user character files into the installed Skill directory!** Create a clean output folder inside the user's current project workspace (e.g., `./pixel_chars/<char_id>/{raw,strips,out}`) and only **read** `starters/`, `mannequins/`, `pixel_character_craft/`, and `tools/` from `<SKILL_DIR>`.
3. **Mandatory Pilot Gate (Anti-Waste Brake)** — Always verify **Step 1 (`ref1` character design)** AND **1 canonical direction (`SE` for `iso8`/`iso8_full`, or `S` for `topdown4`)** with the user BEFORE batch-generating the remaining directions!
4. **Dual-Channel NB3 Execution**:
   - **Mode A (Automatic — Agent image tool / API)**: Invoke Nano Banana 3 directly (**`4:3`, `2K`** for `2×4` cards; `16:9`, `2K` for `heroic_128` `h0/h1`, 4-angle photo poses, or 4-frame actions; `1:1`, `1K` for `ref1`), then run extraction & assembly automatically.
   - **Mode B (Zero-API Web Relay — Gemini / Flow / AI Studio web)**: Output exact local paths for **Image 1** (`starters/...` or `ref1`) and **Image 2** (`mannequins/.../ref2_*.png`) plus the ready-to-copy prompt, specify where to save downloaded images in `./pixel_chars/<char_id>/raw/`, and run `pcc extract` + `pcc assemble` once saved.

---

## 1. Choose Archetype, Style Starter & Budget

Inspect [STARTER_CATALOG.json](./starters/STARTER_CATALOG.json), [MANNEQUIN_CATALOG.json](./mannequins/MANNEQUIN_CATALOG.json) (`schemaVersion: 2`), and [oakhaven_96/actions/ACTIONS_CATALOG.json](./mannequins/oakhaven_96/actions/ACTIONS_CATALOG.json) (`618` poses & animations).

### 5 Clean-Room Game Body Archetypes (Exact Integer Grids)

| Archetype | Cell | `foot_y` | Char Height | Proportions | Single-Shot `2×4` Grid (4:3) | Split `1×4` Grid (16:9) |
|---|---|---|---|---|---|---|
| **`chibi_32`** | `32×32` | `27` | `22–24px` | `~1.8` heads | **`104×78`** (`2080×1560`, **`20×`**) ⭐ | `96×54` (`1920×1080`, `20×`) |
| **`cozy_48`** | `48×48` | `40` | `33–35px` | `~2.2` heads | **`140×105`** (`2240×1680`, **`16×`**) ⭐ | `128×72` (`2560×1440`, `20×`) |
| **`studio_64`** *(Flagship)* | `64×64` | `58` | `56–59px` | `~2.7` heads | **`180×135`** (`2160×1620`, **`12×`**) ⭐ | `160×90` (`2560×1440`, `16×`) |
| **`oakhaven_96`** *(HiDPI)* | `96×96` | `87` | `76–82px` | `~3.0` heads | **`240×180`** (`2400×1800`, **`10×`**) ⭐ | `224×126` (`2688×1512`, `12×`) |
| **`heroic_128`** | `128×128` | `110` | `84–88px` | `~3.7` heads | *(use `1×4` `h0+h1` split)* | **`256×144`** (`2560×1440`, **`10×`**) ⭐ |

### Generation Cost / NB3 Call Budget

| Deliverable | Canonical Dirs Generated | Auto-Mirrored Dirs | Total NB3 Calls (`2×4` ⭐) | Split `h0+h1` (`heroic_128`) |
|---|---|---|---|---|
| **Pilot Validation** (`ref1` + 1 dir 8-frame walk) | `1` dir (`2×4` card) | — | **2 calls** | 3 calls |
| **Full `topdown4` Walk / Run** (4 dirs × 8 frames) | `S, E, N` (3 dirs) | `W ← E` | **3 calls** | 6 calls |
| **Full `iso8` Walk / Run** (8 dirs × 8 frames) | `S, SE, E, NE, N` (5 dirs) | `NW←NE`, `W←E`, `SW←SE` | **5 calls** | 10 calls |
| **Full `iso8_full` Walk / Run** (8 asymmetric dirs) | All 8 (`S..SW`) | *(none)* | **8 calls** | 16 calls |
| **Zero-Cost Idle** (`--synth-idle`, 4 frames × all dirs) | Derived from walk sheet | Mirrors automatically | **0 calls** | **0 calls** |
| **Any of 225 Photo Poses (`pp_*`, 4 angles `S/SE/E/NE`)** | 1 turnaround card (4 angles) | Mirrorable cleanly | **1 call** | 1 call |
| **Any of 393 Animations (`cmu_*`/`kk_*`/`qt_*`/`uni_*`)** | `SE` (2-dir) or `SE, NE` (4-dir) | `SW←SE`, `NW←NE` | **1–2 calls** | 1–2 calls |

---

## 2. The 5 Iron Laws of Pixel Character Craft v2.3

1. **Exact-Integer Virtual-Pixel Block Law (`10×–20×` per block)**: Always stamp onto our bundled `#FF00FF` `ref2` cards (`2×4` at `4:3 2K` for locomotion on `chibi_32`/`cozy_48`/`studio_64`/`oakhaven_96`, or `1×4` at `16:9 2K` for `heroic_128` and all 618 4-slot poses/animations).
2. **Resolution-Aware Pixel Face Budget**:
   - `chibi_32` & `cozy_48`: clean `1×2` dark vertical eyes (+ optional `1px` blush). **NO white sclera, NO eyebrows, NO mouth.**
   - `studio_64`: expressive **jewel `2×3` colored anime eyes with a crisp `1px` white specular catchlight**, soft colored closed 1px outlines. **ZERO cartoon mouth line.**
   - `oakhaven_96`: expressive **`3×4` jewel eyes with 1px white catchlight**, warm **`#3B2D36` plum-charcoal 1px closed contour**, layered cloth/leather shading. **ZERO cartoon mouth line.**
   - `heroic_128`: crisp HD anime pixel eyes, delicate eyebrows, fine armor/garment folds.
   - **Back-View Zero-Eyes**: For `N`, `NE`, `NW` (including slot 4 `NE 135°` on 4-angle photo-pose turnarounds), strictly command: `BACK VIEW ONLY — back of hair & clothing, ZERO eyes or face`.
3. **Natural Living Spine & Ground-Safe Core Stabilization**:
   - Let the head, neck, shoulders, and hair move together naturally as one connected spine following the mannequin's gentle **1–2px walk bob**. Keep `--lock-head` OFF on `studio_64` / `oakhaven_96` / `heroic_128`.
   - Use `--stabilize` (`pcc stabilize`) to align horizontally strictly on the trimmed **head+neck+upper-spine core (`12%..46%` from `y0`, `2.0×` weight on upper head/face)** with a do-no-harm guard against `dx == 0`.
4. **Vector RGB Medoid, Per-Slot 2D Phase-Lock (`0.985` Guard), Violet-Safe Chroma-Key & Emissive Glow**:
   - `pcc extract` uses **3×3 inner-core Vector RGB Medoid** and **Per-Slot 2D Phase-Lock (`0.985` anti-jitter guard)** on both `2×4` and `1×4` layouts.
   - Adaptive `#FF00FF` chroma-key preserves violets, berry ribbons, pink blossoms, crimson capes, and dark purple outlines; supports `--outline-hex 3B2D36`, `--palette-lock oakhaven`, and `--emit-glow`.
5. **Honest Cycle-Aware QC & `--strict` Gate**:
   - Always pass `--cycle action` when extracting any of the **618 poses/animations** (`qc.py` gates `floatingFootAlert` strictly for `cycle == "walk"` and exits with code **`2`** when `--strict` fails).

---

## 3. End-to-End 4-Step Locomotion Workflow

1. **Step 1 — Restyle a Style Starter into Your `ref1`**: Pass `<SKILL_DIR>/starters/<arch>/<style>_nb3_card.png` (`1:1`, `1K`) using **Template A1** in [prompt-templates.md](./references/prompt-templates.md). Lock `ref1` with the user.
2. **Step 2 — Pilot Gate (1 Canonical Dir)**: Stamp `Image 1 = ref1`, `Image 2 = mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_2x4.png` (**`4:3`, `2K`**, **Template B0**) and extract:
```bash
pcc extract \
  --input pixel_chars/<char>/raw/<char>_<DIR>_2x4.jpg \
  --archetype oakhaven_96 --outline-hex 3B2D36 --palette-lock oakhaven \
  --emit-glow --cycle walk --strict \
  --output pixel_chars/<char>/strips/<char>_<DIR>_2x4.png
```
3. **Step 3 — Batch Remaining Canonical Directions**: `iso8` (`S, E, NE, N`), `iso8_full` (all 7 remaining), or `topdown4` (`E, N`). Enforce Back-View Zero-Eyes on `N/NE/NW`.
4. **Step 4 — Assemble + Zero-Cost Idle Synth + IsoForge JSON**:
```bash
pcc assemble \
  --perspective <topdown4|iso8|iso8_full> \
  --archetype <arch> \
  --input-dir pixel_chars/<char>/strips \
  --prefix <char> \
  --state walk \
  --stabilize --synth-idle --emit-isoforge-json \
  --char-id <char> --char-name "<Display Name>" --role <villager|blacksmith|scholar|guard> \
  --output pixel_chars/<char>/out/<char>_walk.png --emit-meta
```

---

## 4. All 618 Ready-Made Poses & Animations (`oakhaven_96` & `studio_64`)

All **618 poses & animations** are pre-rendered at native scale for both archetypes:
- **`oakhaven_96`** (`96×96`): `<SKILL_DIR>/mannequins/oakhaven_96/actions/cards/ref2_<id>_{SE,NE}.png` (**`224×126`**, `2688×1512`, **`12×`**)
- **`studio_64`** (`64×64`): `<SKILL_DIR>/mannequins/actions/cards/ref2_<id>_{SE,NE}.png` (**`160×90`**, `2560×1440`, **`16×`**)

### A. 225 Female 3D Photo Poses (`kind: "photo_pose"`, `slotLayout: "turntable_4"`, `pp_*`)
- 7 categories: `photo_glamour` (15), `photo_standing` (14), `photo_sitting` (43), `photo_kneeling` (25), `photo_lying` (29), `photo_flexibility` (26), `photo_gestures` (73).
- Each card contains **4 turnaround angles in one `1×4` strip (`S 0° Front`, `SE 45° 3/4`, `E 90° Side`, `NE 135° Back`)** (`propScope: "none"`, `bodyStyle: "feminine"`).
- Use **Template E** in [prompt-templates.md](./references/prompt-templates.md) (or copy the pre-filled RU/EN NB3/Flux prompt directly from the Studio Inspector Modal in `viewer/index.html`, or download any single cropped angle PNG!).
- Extract the 4-angle strip cleanly with `pcc extract --layout 1x4 --cycle action --strict`.

### B. 393 Animations (`kind: "animation"`, `slotLayout: "motion_4"`, `cmu_*`, `kk_*`, `qt_*`, `uni_*`, `rpg_*`)
- **162 CMU Mocap BVH clips** across 6 categories: `dance_ballet` (26), `dance_social` (32), `walk_stylized` (28), `fitness_acro` (28), `everyday_expressive` (28), `martial_arts` (20).
- **231 Core CC0 / IK actions** across 10 categories: `melee` (40), `traversal` (40), `ranged_magic` (31), `farming_craft` (28), `everyday` (21), `sit_rest` (19), `special` (18), `social_dance` (15), `reactions` (10), `fishing` (9).
- Enforce `propScope`: **`none`** (`524` entries total including all photo poses & most CMU/everyday clips) = strictly zero furniture/props; **`handheld`** (`94` entries) = small held weapon/tool only, strictly zero room furniture!
- Use **Template D** in [prompt-templates.md](./references/prompt-templates.md), extract with `--layout 1x4 --cycle action`, and merge into `CharacterDef.customClips` with `pcc assemble --perspective <action2|action4> --custom-clip-id <id> --merge-character-json ...`.

---

## 5. Zero-Blender Importers, Library Rebuild & Bilingual Viewer

```bash
# Retarget ANY custom .glb/.gltf or .bvh motion clip into #FF00FF pose cards
pcc import-glb --input path/to/motion.glb --clip all --archetype oakhaven_96 --frames 4 --dirs 4 --output-dir pixel_chars/<char>/custom_cards
pcc import-bvh --input path/to/mocap.bvh --archetype oakhaven_96 --frames 4 --dirs 4 --action-id my_custom_move --output-dir pixel_chars/<char>/custom_cards

# Rebuild all 3 source libraries cleanly (618 total poses & animations)
pcc fetch-photo-poses --dest /tmp/pcc_anim_sources/opensegra
pcc build-photo-poses --sources-dir /tmp/pcc_anim_sources/opensegra --archetypes oakhaven_96 studio_64

pcc fetch-cmu-mocap --dest /tmp/pcc_anim_sources/cmu_mocap
pcc build-cmu-mocap --sources-dir /tmp/pcc_anim_sources/cmu_mocap --archetypes oakhaven_96 studio_64

pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources --archetypes oakhaven_96 studio_64

# Launch the Bilingual RU/EN 618-Pose Interactive Stand
cd <SKILL_DIR> && python3 -m http.server 8899
# Open http://127.0.0.1:8899/viewer/

# Run the 59-test verification suite
pytest -q
```
