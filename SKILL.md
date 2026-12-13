---
name: nb3-pixel-character-craft
description: >-
  Use this skill when creating, restyling, animating, extracting, or exporting true-pixel
  2D game character sprite sheets (Isometric 8-direction `iso8` / asymmetric `iso8_full`,
  Top-Down 4-direction `topdown4`, zero-cost procedural idle synthesis, 231 ready-made CC0
  actions across 10 categories, and custom zero-Blender `.glb`/`.gltf`/`.bvh` motion
  retargeting) with Nano Banana 3 (NB3). Bundles 5 clean-room CC0 Soft-Spine 2-Bone IK body
  archetypes (32x32 Chibi, 48x48 Cozy RPG, 64x64 Studio Iso/RPG, 96x96 Oakhaven HiDPI,
  128x128 Heroic HD), 12 Style Starters, 231 CC0 action skeletons (17 Built-in IK + 130
  KayKit CC0 + 84 Quaternius UAL1/UAL2 CC0), the modular `pixel_character_craft` v2.2
  package (`pcc` CLI), Vector RGB Medoid phase-locked extraction, violet-safe chroma-keying,
  emissive glow masks, ground-safe core stabilization, the 231-Pose Interactive Stand
  (`viewer/index.html`), and native IsoForge / Godot 4 / Unity / Phaser 3 / RPG Maker export.
---

# Nano Banana 3 Pixel Character Craft v2.2 (`nb3-pixel-character-craft`)

**Pick a Studio Style Starter → Restyle it into your character in Nano Banana 3 → Stamp onto CC0 Soft-Spine 2-Bone IK Mannequins or Any of 231 Ready-Made CC0 Actions (or Retarget ANY `.glb`/`.gltf`/`.bvh` Motion with Zero Blender!) → Extract with Vector RGB Medoid & Per-Slot Phase-Lock → Synthesize Zero-Cost Idle → Auto-Assemble & Export Game-Ready Sprite Sheets.**

- **5 anatomical body archetypes**: `chibi_32` · `cozy_48` · `studio_64` *(Flagship 64px)* · **`oakhaven_96`** *(HiDPI 96px, `foot_y=87`, `#3B2D36` warm contour)* · `heroic_128`.
- **Single-Shot `2×4` Flagship Locomotion Workflow**: For `chibi_32`, `cozy_48`, `studio_64`, and `oakhaven_96`, use the bundled **4:3 `2×4` cards (`ref2_<cycle>_<DIR>_2x4.png`)** to generate **all 8 frames in ONE single NB3 call** (`5 calls` for `iso8`, `3 calls` for `topdown4`, `8 calls` for non-mirrored `iso8_full`). (`heroic_128` uses `16:9` `1×4` `h0 + h1` split cards at `10×`.)
- **5 camera / assembly perspectives**: `iso8` (5 canonical + 3 auto-mirrored), **`iso8_full`** (8 bespoke non-mirrored directions for asymmetric gear), `topdown4` (3 canonical + `W ← E` mirror), `action2` (`SE → SE, SW`), and `action4` (`SE, NE → SE, SW, NE, NW`).
- **231 Ready-Made CC0 Animations across 10 Canonical Categories** (`17` Built-in IK + `130` KayKit CC0 + `42` Quaternius UAL1 CC0 + `42` Quaternius UAL2 CC0; `0` clipFrames) built natively for **BOTH `oakhaven_96` (`224×126`, `12×`)** in [oakhaven_96/actions/ACTIONS_CATALOG.json](./mannequins/oakhaven_96/actions/ACTIONS_CATALOG.json) AND **`studio_64` (`160×90`, `16×`)** in [actions/ACTIONS_CATALOG.json](./mannequins/actions/ACTIONS_CATALOG.json).
- **Universal Zero-Blender `.glb` / `.gltf` / `.bvh` Motion Importer**: Convert ANY humanoid animation from Mixamo, KayKit, Quaternius, Ready Player Me, CMU Mocap, or Blender into zero-clip `#FF00FF` pose cards via `pcc import-glb` and `pcc import-bvh` (pure Python + NumPy + Pillow!).
- **Zero-Cost Procedural Idle Synth (`--synth-idle`)**: Derives a 4-frame breathing + symmetric skin-agnostic eye-blink idle sheet directly from your assembled walk sheet at **0 extra NB3 calls**.
- **Production 231-Pose Interactive Mega-Stand (`viewer/index.html`)**: Live EN/RU search, 10 category + 4 source + propScope filters, `IntersectionObserver` 60fps animated gallery, Sticky Pose Inspector with `Skeleton ↔ ref2 Card` toggle + 1-click NB3 Prompt & CLI copy, and **Pose Pack Builder** with 6 class presets + Pack JSON & Batch CLI export.

---

## 0. Mandatory Agent Protocol (Read Before Generating Anything!)

1. **Interactive 4-Question Onboarding** — If the user gives a broad request (e.g., *"make a pixel RPG character"*), NEVER guess blindly or burn image credits immediately. Confirm these 4 choices first:
   - **Perspective**: `iso8` (Isometric 8-dir, **5 calls/cycle** via `2×4`), `iso8_full` (Asymmetric 8-dir, **8 calls/cycle**), or `topdown4` (Top-Down 4-dir, **3 calls/cycle**)?
   - **Body Archetype**: `chibi_32` (`32×32`), `cozy_48` (`48×48`), `studio_64` (`64×64`, Flagship), `oakhaven_96` (`96×96`, HiDPI `#3B2D36`), or `heroic_128` (`128×128`)?
   - **Starting Point**: Restyle one of our 12 bundled **Style Starters** (`jp_urban` / `cn_xianxia` / `west_fantasy` in [STARTER_CATALOG.json](./starters/STARTER_CATALOG.json)) OR use the user's own character sprite (`ref1`)?
   - **Animation Scope**: Single-direction **Pilot Test** (**2 calls** with `2×4`), full **Walk** (+ optional **0-call `--synth-idle`**!), **Walk + Run + Idle**, or selected actions from the **231 CC0 Actions Library** (1–2 calls each) / custom `.glb`/`.bvh` import?
2. **Strict Workspace Isolation** — **NEVER write user character files into the installed Skill directory!** Create a clean output folder inside the user's current project workspace (e.g., `./pixel_chars/<char_id>/{raw,strips,out}`) and only **read** `starters/`, `mannequins/`, `pixel_character_craft/`, and `tools/` from `<SKILL_DIR>`.
3. **Mandatory Pilot Gate (Anti-Waste Brake)** — Always verify **Step 1 (`ref1` character design)** AND **1 canonical direction (`SE` for `iso8`/`iso8_full`, or `S` for `topdown4`)** with the user BEFORE batch-generating the remaining directions!
4. **Dual-Channel NB3 Execution**:
   - **Mode A (Automatic — Agent image tool / API)**: Invoke Nano Banana 3 directly (**`4:3`, `2K`** for `2×4` cards; `16:9`, `2K` for `heroic_128` `h0/h1` or 4-frame actions; `1:1`, `1K` for `ref1`), then run extraction & assembly automatically.
   - **Mode B (Zero-API Web Relay — Gemini / Flow / AI Studio web)**: Output exact local paths for **Image 1** (`starters/...` or `ref1`) and **Image 2** (`mannequins/.../ref2_*.png`) plus the ready-to-copy prompt, specify where to save downloaded images in `./pixel_chars/<char_id>/raw/`, and run `pcc extract` + `pcc assemble` once saved.

---

## 1. Choose Archetype, Style Starter & Budget

Inspect [STARTER_CATALOG.json](./starters/STARTER_CATALOG.json), [MANNEQUIN_CATALOG.json](./mannequins/MANNEQUIN_CATALOG.json) (`schemaVersion: 2`), and [oakhaven_96/actions/ACTIONS_CATALOG.json](./mannequins/oakhaven_96/actions/ACTIONS_CATALOG.json) (231 actions).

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
| **Any of 231 CC0 Actions** (`oakhaven_96` / `studio_64`, 4f) | `SE` (2-dir) or `SE, NE` (4-dir) | `SW←SE`, `NW←NE` | **1–2 calls** | 1–2 calls |

---

## 2. The 5 Iron Laws of Pixel Character Craft v2.2

1. **Exact-Integer Virtual-Pixel Block Law (`10×–20×` per block)**: Always stamp onto our bundled `#FF00FF` `ref2` cards (`2×4` at `4:3 2K` for locomotion on `chibi_32`/`cozy_48`/`studio_64`/`oakhaven_96`, or `1×4` at `16:9 2K` for `heroic_128` and all 231 4-frame actions). Never generate small sprites directly at 1×/2×.
2. **Resolution-Aware Pixel Face Budget**:
   - `chibi_32` & `cozy_48`: clean `1×2` dark vertical eyes (+ optional `1px` blush). **NO white sclera, NO eyebrows, NO mouth.**
   - `studio_64`: expressive **jewel `2×3` colored anime eyes with a crisp `1px` white specular catchlight**, soft colored closed 1px outlines, layered hair highlights. **ZERO cartoon mouth line.**
   - `oakhaven_96`: expressive **`3×4` jewel eyes with 1px white catchlight**, warm **`#3B2D36` plum-charcoal 1px closed contour**, layered cloth/leather shading. **ZERO cartoon mouth line.**
   - `heroic_128`: crisp HD anime pixel eyes, delicate eyebrows, subtle composed expression, fine armor/garment folds.
   - **Back-View Zero-Eyes**: For `N`, `NE`, `NW`, strictly command: `BACK VIEW ONLY — back of hair & clothing, ZERO eyes or face`.
3. **Natural Living Spine & Ground-Safe Core Stabilization**:
   - Let the head, neck, shoulders, and hair move together naturally as one connected spine following the mannequin's gentle **1–2px walk bob**. Keep `--lock-head` OFF on `studio_64` / `oakhaven_96` / `heroic_128`.
   - Use `--stabilize` (`pcc stabilize`) to align horizontally strictly on the trimmed **head+neck+upper-spine core (`12%..46%` from `y0`, `2.0×` weight on upper head/face)** with a do-no-harm guard against `dx == 0` — zero vertical foot lifting (`--sym-bob` OFF by default).
4. **Vector RGB Medoid, Per-Slot 2D Phase-Lock (`0.985` Guard), Violet-Safe Chroma-Key & Emissive Glow**:
   - `pcc extract` uses **3×3 inner-core Vector RGB Medoid** and **Per-Slot 2D Phase-Lock (`0.985` anti-jitter guard)** on both `2×4` and `1×4` layouts.
   - Adaptive `#FF00FF` chroma-key preserves violets, berry ribbons, pink blossoms, crimson capes, and dark purple outlines; optional `--outline-hex 3B2D36`, `--palette-lock oakhaven`, and `--emit-glow` (strict OKLab+RGB gating with `>= 3px` core).
5. **Honest Cycle-Aware QC & `--strict` Gate**:
   - `qc.py` gates `floatingFootAlert` strictly for `cycle == "walk"` (never false-alarming on `idle`, `run`, or `action` — always pass `--cycle action` when extracting any of the 231 actions!) and exits with code **`2`** when `--strict` fails.

---

## 3. End-to-End 4-Step Locomotion Workflow

### Step 1 — Restyle a Style Starter into Your `ref1` (or Use Your Own Sprite)
- Pick a starter card: `<SKILL_DIR>/starters/<arch>/<style>_nb3_card.png` (`512×512 #FF00FF`; for `oakhaven_96`, start from any `studio_64` or `heroic_128` starter).
- Pass it as **Image 1** to Nano Banana 3 (`1:1`, `1K`) using **Template A1** in [prompt-templates.md](./references/prompt-templates.md).
- Inspect `ref1` (`read_file`) with the user and lock it before animating!

### Step 2 — Pilot Gate: Stamp 1 Canonical Direction (Single-Shot `2×4` Recommended!)
- Pick `<DIR> = SE` (`iso8`/`iso8_full`) or `S` (`topdown4`).
- `Image 1 = ref1`, `Image 2 = <SKILL_DIR>/mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_2x4.png` (**`4:3`, `2K`**, **Template B0**).
```bash
pcc extract \
  --input pixel_chars/<char>/raw/<char>_<DIR>_2x4.jpg \
  --archetype oakhaven_96 \
  --outline-hex 3B2D36 \
  --palette-lock oakhaven \
  --emit-glow \
  --cycle walk \
  --strict \
  --output pixel_chars/<char>/strips/<char>_<DIR>_2x4.png
```
- For `heroic_128`, use split `1×4` `h0 + h1` (**Template B + C**, `16:9 2K`). Inspect (`read_file`) before batching!

### Step 3 — Batch Remaining Canonical Directions
- `iso8`: `S, E, NE, N` (4 more `2×4` calls) · `iso8_full`: `S, E, NE, N, NW, W, SW` (7 more) · `topdown4`: `E, N` (2 more).
- Enforce the **Back-View Zero-Eyes Rule** on `N`, `NE`, and `NW`!

### Step 4 — One-Click Assemble, Zero-Cost Idle Synth & Engine Export
```bash
pcc assemble \
  --perspective <topdown4|iso8|iso8_full> \
  --archetype <arch> \
  --input-dir pixel_chars/<char>/strips \
  --prefix <char> \
  --state walk \
  --stabilize \
  --synth-idle \
  --emit-isoforge-json \
  --char-id <char> \
  --char-name "<Display Name>" \
  --role <villager|blacksmith|scholar|guard> \
  --output pixel_chars/<char>/out/<char>_walk.png \
  --emit-meta
```

---

## 4. All 231 Ready-Made CC0 Actions (`oakhaven_96` & `studio_64`)

All **231 CC0 animations** (`17` Built-in IK + `130` KayKit CC0 + `42` Quaternius UAL1 CC0 + `42` Quaternius UAL2 CC0) are organized into **10 canonical categories** (`melee`: 40, `traversal`: 40, `ranged_magic`: 31, `farming_craft`: 28, `everyday`: 21, `sit_rest`: 19, `special`: 18, `social_dance`: 15, `reactions`: 10, `fishing`: 9) and pre-rendered at native scale for both archetypes:

- **`oakhaven_96`** (`96×96`): `<SKILL_DIR>/mannequins/oakhaven_96/actions/cards/ref2_<action_id>_{SE,NE}.png` (**`224×126`**, `2688×1512`, **`12×`**)
- **`studio_64`** (`64×64`): `<SKILL_DIR>/mannequins/actions/cards/ref2_<action_id>_{SE,NE}.png` (**`160×90`**, `2560×1440`, **`16×`**)

Search `ACTIONS_CATALOG.json` (by `id`, `enLabel`, `ruLabel`, `cat`, `source`, or `tags`) or pick a pack in the **231-Pose Interactive Mega-Stand** (`viewer/index.html`). Use **Template D** in [prompt-templates.md](./references/prompt-templates.md) and enforce each action's `propScope`:
- **`propScope: "none"`** (`137` actions — including `rpg_sit_chair`, `uni_sleep_bed`, `kk_sit_chair_idle`, `qt_dance_loop`, `qt_roll`, `qt_swim_fwd_loop`, `kk_skeletons_*`, `qt_zombie_*`): **STRICTLY ZERO furniture/chairs/tables/beds/weapons/props**.
- **`propScope: "handheld"`** (`94` actions — including `qt_sword_*`, `kk_melee_*`, `kk_ranged_bow_*`, `kk_fishing_*`, `rpg_forge_hammer`, `qt_farm_watering`, `qt_idle_lantern_loop`): draw **ONLY the small handheld item/weapon/tool**; strictly zero stools, tables, anvils, or room furniture!

Extract with `--layout 1x4 --cycle action` and merge directly into `CharacterDef.customClips`:
```bash
pcc extract \
  --input pixel_chars/<char>/raw/<action_id>_SE.jpg \
  --archetype oakhaven_96 --layout 1x4 --cycle action \
  --outline-hex 3B2D36 --palette-lock oakhaven --strict \
  --output pixel_chars/<char>/strips/<action_id>_SE.png
# (For 4-dir actions, also extract <action_id>_NE.jpg -> <action_id>_NE.png)

pcc assemble \
  --perspective <action2|action4> \
  --archetype <oakhaven_96|studio_64> \
  --input-dir pixel_chars/<char>/strips \
  --prefix <action_id> \
  --state <sit|craft|interact|idle|custom> \
  --custom-clip-id <action_id> \
  --merge-character-json pixel_chars/<char>/out/<char>_walk.character.json \
  --output pixel_chars/<char>/out/<char>_<action_id>.png
```

---

## 5. Universal Zero-Blender `.glb` / `.gltf` / `.bvh` Motion Retargeting

Convert ANY custom 3D humanoid motion clip (Mixamo, KayKit, Quaternius, Ready Player Me, CMU Mocap, Blender) into exact-integer `#FF00FF` NB3 pose cards for ANY of the 5 PCC archetypes — zero Blender needed:

```bash
# Retarget GLB/glTF skeletal clip(s) -> skeleton PNG + #FF00FF NB3 card(s)
pcc import-glb \
  --input path/to/motion.glb \
  --clip all \
  --archetype oakhaven_96 \
  --frames 4 \
  --dirs 4 \
  --output-dir pixel_chars/<char>/custom_cards

# Retarget BVH motion capture clip -> skeleton PNG + #FF00FF NB3 card(s)
pcc import-bvh \
  --input path/to/mocap.bvh \
  --archetype oakhaven_96 \
  --frames 4 \
  --dirs 4 \
  --action-id my_custom_move \
  --output-dir pixel_chars/<char>/custom_cards

# Optional: Re-fetch CC0 source packs & rebuild all 231 CC0 actions
pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources --archetypes oakhaven_96 studio_64
```

---

## 6. Interactive 231-Pose Mega-Stand, Library Rebuild & Tests

- Launch the **231-Pose Interactive Mega-Stand** (`viewer/index.html`) with live EN/RU search, 10 category + 4 source filters, `IntersectionObserver` 60fps gallery, Sticky Pose Inspector (1-click NB3 Prompt & CLI copy), Pose Pack Builder (6 class presets + Pack JSON & Batch CLI export), all 5 archetypes, 12 Starters, and playable WASD Top-Down sandbox:
```bash
cd <SKILL_DIR> && python3 -m http.server 8899
# Open http://127.0.0.1:8899/viewer/
```
- Rebuild core 5-archetype IK library: `pcc build` · Rebuild all 231 CC0 actions: `pcc build-cc0-library`.
- Run the 55-test verification suite: `pytest -q`.
