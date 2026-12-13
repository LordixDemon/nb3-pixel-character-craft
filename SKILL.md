---
name: nb3-pixel-character-craft
description: >-
  Use this skill when creating, restyling, animating, extracting, or exporting true-pixel
  2D game character sprite sheets (Isometric 8-direction `iso8` / asymmetric `iso8_full`,
  Top-Down 4-direction `topdown4`, zero-cost procedural idle synthesis, and 17 everyday &
  medieval RPG NPC actions) with Nano Banana 3 (NB3). Bundles 5 clean-room CC0 Soft-Spine
  2-Bone IK body archetypes (32x32 Chibi, 48x48 Cozy RPG, 64x64 Studio Iso/RPG, 96x96
  Oakhaven HiDPI, 128x128 Heroic HD), 12 Style Starters, the modular `pixel_character_craft`
  v2.0 package (`pcc` CLI + backward-compatible `tools/*.py` shims), Vector RGB Medoid
  phase-locked extraction, violet-safe chroma-keying, emissive glow masks, ground-safe
  core stabilization, and native IsoForge / Godot 4 / Unity / Phaser 3 / RPG Maker export.
---

# Nano Banana 3 Pixel Character Craft v2.0 (`nb3-pixel-character-craft`)

**Pick a Studio Style Starter → Restyle it into your character in Nano Banana 3 → Stamp onto CC0 Soft-Spine 2-Bone IK Mannequins → Extract with Vector RGB Medoid & Per-Slot Phase-Lock → Synthesize Zero-Cost Idle → Auto-Assemble & Export Game-Ready Sprite Sheets.**

- **5 anatomical body archetypes**: `chibi_32` · `cozy_48` · `studio_64` *(Flagship 64px)* · **`oakhaven_96`** *(New HiDPI 96px, `foot_y=87`, `#3B2D36` warm contour)* · `heroic_128`.
- **Single-Shot `2×4` Flagship Workflow**: For `chibi_32`, `cozy_48`, `studio_64`, and `oakhaven_96`, use the bundled **4:3 `2×4` cards (`ref2_<cycle>_<DIR>_2x4.png`)** to generate **all 8 frames in ONE single NB3 call** — cutting generation cost by 50% (`5 calls` for `iso8`, `3 calls` for `topdown4`, `8 calls` for non-mirrored `iso8_full`) and eliminating `h0/h1` height drift. (`heroic_128` uses `16:9` `1×4` `h0 + h1` split cards at `10×`.)
- **5 camera / assembly perspectives**: `iso8` (5 canonical + 3 auto-mirrored), **`iso8_full`** (8 bespoke non-mirrored directions for asymmetric shields/weapons), `topdown4` (3 canonical + `W ← E` mirror), `action2` (`SE → SE, SW`), and `action4` (`SE, NE → SE, SW, NE, NW`).
- **17 clean-room action skeletons (`14 uni_*` everyday + `3 rpg_*` medieval RPG)** built natively for **BOTH `studio_64` (`160×90`, `16×`)** in [ACTIONS_CATALOG.json](./mannequins/actions/ACTIONS_CATALOG.json) AND **`oakhaven_96` (`224×126`, `12×`)** in [oakhaven_96/actions/ACTIONS_CATALOG.json](./mannequins/oakhaven_96/actions/ACTIONS_CATALOG.json).
- **Zero-Cost Procedural Idle Synth (`--synth-idle`)**: Derives a 4-frame breathing + symmetric skin-agnostic eye-blink idle sheet directly from your assembled walk sheet at **0 extra NB3 calls**.
- **Modular v2.0 Package (`pixel_character_craft`)**: Install with `pip install -e .` to run the unified `pcc` CLI (`pcc extract`, `pcc stabilize`, `pcc assemble`, `pcc build`), or run the 100% backward-compatible `tools/*.py` shims via `uv run --with pillow --with numpy`.

---

## 0. Mandatory Agent Protocol (Read Before Generating Anything!)

1. **Interactive 4-Question Onboarding** — If the user gives a broad request (e.g., *"make a pixel RPG character"*), NEVER guess blindly or burn image credits immediately. Confirm these 4 choices first:
   - **Perspective**: `iso8` (Isometric 8-dir, **5 calls/cycle** via `2×4`), `iso8_full` (Asymmetric 8-dir, **8 calls/cycle**), or `topdown4` (Top-Down 4-dir, **3 calls/cycle**)?
   - **Body Archetype**: `chibi_32` (`32×32`), `cozy_48` (`48×48`), `studio_64` (`64×64`, Flagship), `oakhaven_96` (`96×96`, HiDPI `#3B2D36`), or `heroic_128` (`128×128`)?
   - **Starting Point**: Restyle one of our 12 bundled **Style Starters** (`jp_urban` / `cn_xianxia` / `west_fantasy` in [STARTER_CATALOG.json](./starters/STARTER_CATALOG.json)) OR use the user's own character sprite (`ref1`)?
   - **Animation Scope**: Single-direction **Pilot Test** (**2 calls** with `2×4`), full **Walk** (+ optional **0-call `--synth-idle`**!), **Walk + Run + Idle**, or **Everyday / RPG Actions** (`studio_64` or `oakhaven_96`, 1–2 calls each)?
2. **Strict Workspace Isolation** — **NEVER write user character files into the installed Skill directory!** Create a clean output folder inside the user's current project workspace (e.g., `./pixel_chars/<char_id>/{raw,strips,out}`) and only **read** `starters/`, `mannequins/`, `pixel_character_craft/`, and `tools/` from `<SKILL_DIR>`.
3. **Mandatory Pilot Gate (Anti-Waste Brake)** — Always verify **Step 1 (`ref1` character design)** AND **1 canonical direction (`SE` for `iso8`/`iso8_full`, or `S` for `topdown4`)** with the user BEFORE batch-generating the remaining directions!
4. **Dual-Channel NB3 Execution**:
   - **Mode A (Automatic — Agent image tool / API)**: Invoke Nano Banana 3 directly (**`4:3`, `2K`** for `2×4` cards; `16:9`, `2K` for `heroic_128` `h0/h1` or 4-frame actions; `1:1`, `1K` for `ref1`), then run extraction & assembly automatically.
   - **Mode B (Zero-API Web Relay — Gemini / Flow / AI Studio web)**: Output exact local paths for **Image 1** (`starters/...` or `ref1`) and **Image 2** (`mannequins/.../ref2_*.png`) plus the ready-to-copy prompt, specify where to save downloaded images in `./pixel_chars/<char_id>/raw/`, and run `pcc extract` + `pcc assemble` once saved.

---

## 1. Choose Archetype, Style Starter & Budget

Inspect [STARTER_CATALOG.json](./starters/STARTER_CATALOG.json) and [MANNEQUIN_CATALOG.json](./mannequins/MANNEQUIN_CATALOG.json) (`schemaVersion: 2`).

### 5 Clean-Room Game Body Archetypes (Exact Integer v2.0 Grids)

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
| **1 Action Template** (`studio_64` or `oakhaven_96`, 4f) | `SE` (2-dir) or `SE, NE` (4-dir) | `SW←SE`, `NW←NE` | **1–2 calls** | 1–2 calls |

---

## 2. The 5 Iron Laws of Pixel Character Craft v2.0

1. **Exact-Integer Virtual-Pixel Block Law (`10×–20×` per block)**: Always stamp onto our bundled `#FF00FF` `ref2` cards (`2×4` at `4:3 2K` for `chibi_32`/`cozy_48`/`studio_64`/`oakhaven_96`, or `1×4` `h0/h1` at `16:9 2K` for `heroic_128` and 4-frame actions). Never generate small sprites directly at 1×/2×.
2. **Resolution-Aware Pixel Face Budget** *(prevents goofy faces)*:
   - `chibi_32` & `cozy_48`: clean `1×2` dark vertical eyes (+ optional `1px` blush). **NO white sclera, NO eyebrows, NO mouth.**
   - `studio_64`: **56–59px studio craft** — expressive **jewel `2×3` colored anime eyes with a crisp `1px` white specular catchlight** framed by cheek side-locks, soft colored closed 1px outlines, layered hair highlights. **ZERO cartoon mouth line, ZERO heavy eyebrows.**
   - `oakhaven_96`: **76–82px HiDPI warm storybook craft** — expressive **`3×4` jewel eyes with 1px white catchlight**, warm **`#3B2D36` plum-charcoal 1px closed contour**, layered medieval/RPG cloth & leather shading. **ZERO cartoon mouth line.**
   - `heroic_128`: crisp HD anime pixel eyes, delicate eyebrows, subtle composed expression, fine armor/garment folds.
   - **Back-View Zero-Eyes**: For `N`, `NE`, `NW`, strictly command: `BACK VIEW ONLY — back of hair & clothing, ZERO eyes or face`.
3. **Natural Living Spine & Ground-Safe Core Stabilization**:
   - Let the head, neck, shoulders, and hair move together naturally as one connected spine following the mannequin's gentle **1–2px walk bob**. Keep `--lock-head` OFF on `studio_64` / `oakhaven_96` / `heroic_128` (reserve `--lock-head` only for oversized hats on `chibi_32`/`cozy_48`).
   - Use `--stabilize` (`pcc stabilize` / `stabilize_strip.py`) to align horizontally on the trimmed **head+neck+upper-spine core (`12%..46%` from `y0`, `2.0×` weight on upper head/face)** with a strict do-no-harm guard against `dx == 0` — immune to billowing capes/arms and zero vertical foot lifting (`--sym-bob` is OFF by default).
   - For long robes/coats, prompt a front-slit hem parting over the leading knee + clear brightness contrast between robe hem, pants/wrappings, and boots.
4. **Vector RGB Medoid, Per-Slot 2D Phase-Lock (`0.985` Guard), Violet-Safe Chroma-Key & Emissive Glow**:
   - `pcc extract` (`tools/extract_nb3_strip.py`) uses **3×3 inner-core Vector RGB Medoid** (zero phantom colors across sharp outlines) and **Per-Slot 2D Phase-Lock with a `0.985` anti-jitter guard** on both `2×4` and `1×4` layouts.
   - Isolated `(cell, cell)` buffers prevent cross-cell bleed; archetype-scaled sliver pruning preserves `chibi_32` silhouettes and nearby detached sparks (`<= 3px`, or all non-border particles with `--keep-detached`).
   - Adaptive `#FF00FF` chroma-key & despill preserves violets, berry ribbons, pink blossoms, crimson capes, and dark purple outlines.
   - Optional `--outline-hex 3B2D36`, `--palette-lock oakhaven` (protects outer contours!), and `--emit-glow` (strict high-luminance/high-chroma OKLab+RGB gating with `>= 3px` core -> zero false positives on skin/blonde hair/brass!).
5. **Honest Cycle-Aware QC & `--strict` Gate**:
   - `qc.py` gates `floatingFootAlert` strictly for `cycle == "walk"` (never false-alarming on `idle`, airborne `run`, or `action`), measures `crownCxWobblePx` over the top crown band and `torsoCxWobblePx` on the central spine core, and exits with code **`2`** when `--strict` fails (or when `pcc assemble` QC fails).

---

## 3. End-to-End 4-Step Workflow

### Step 1 — Restyle a Style Starter into Your `ref1` (or Use Your Own Sprite)
- Pick a starter card: `<SKILL_DIR>/starters/<arch>/<style>_nb3_card.png` (`512×512 #FF00FF`; for `oakhaven_96`, start from any `studio_64` or `heroic_128` starter).
- Pass it as **Image 1** to Nano Banana 3 (`1:1`, `1K`) using **Template A1** in [prompt-templates.md](./references/prompt-templates.md).
- Inspect `ref1` (`read_file`) with the user and lock it before animating!

### Step 2 — Pilot Gate: Stamp 1 Canonical Direction (Single-Shot `2×4` Recommended!)
- Pick `<DIR> = SE` (`iso8`/`iso8_full`) or `S` (`topdown4`).
- **Single-Shot `2×4` (`chibi_32` / `cozy_48` / `studio_64` / `oakhaven_96` — 1 NB3 call = ALL 8 frames)**:
  - `Image 1 = ref1`, `Image 2 = <SKILL_DIR>/mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_2x4.png` (**`4:3`, `2K`**, **Template B0**).
  - Extract directly into an 8-frame strip (`--layout auto` detects `4:3 2×4` vs `16:9 1×4`):
```bash
# Using unified `pcc` CLI (or `uv run --with pillow --with numpy python3 <SKILL_DIR>/tools/extract_nb3_strip.py ...`)
pcc extract \
  --input pixel_chars/<char>/raw/<char>_<DIR>_2x4.jpg \
  --archetype <arch> \
  --cycle walk \
  --strict \
  --output pixel_chars/<char>/strips/<char>_<DIR>_2x4.png

# For `oakhaven_96` warm storybook assets (optional contour + palette lock + emissive glow):
pcc extract \
  --input pixel_chars/<char>/raw/<char>_<DIR>_2x4.jpg \
  --archetype oakhaven_96 \
  --outline-hex 3B2D36 \
  --palette-lock oakhaven \
  --emit-glow \
  --strict \
  --output pixel_chars/<char>/strips/<char>_<DIR>_2x4.png
```
- **Split `1×4` `h0 + h1` Mode (Required for `heroic_128`, optional for others)**:
  - Generate `h0` (`16:9 2K`, **Template B** + `ref2_<cycle>_<DIR>_h0.png`) and `h1` (**Template C** + `ref2_<cycle>_<DIR>_h1.png`), extracting each to `strips/<char>_<DIR>_h0.png` and `strips/<char>_<DIR>_h1.png`.
- Inspect (`read_file`) the extracted 8-frame strip with the user before batching remaining directions!

### Step 3 — Batch Remaining Canonical Directions
- Repeat Step 2 for remaining canonical directions:
  - `iso8`: `S, E, NE, N` (4 more `2×4` calls)
  - `iso8_full`: `S, E, NE, N, NW, W, SW` (7 more `2×4` calls — zero mirroring for asymmetric gear!)
  - `topdown4`: `E, N` (2 more `2×4` calls)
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
- Automatically loads single-shot `*_2x4.png` strips (or `*_h0.png` + `*_h1.png`), mirrors canonical rows cleanly, synchronizes `_glow.png` companion strips through the exact same `dx` shifts and idle synthesis, and writes:
  - `<char>_walk.png` (+ `<char>_walk_glow.png` if glow present)
  - `<char>_idle.png` (4-frame breathing + skin-agnostic eye-blink idle at **0 NB3 calls**, + `<char>_idle_glow.png` if glow present)
  - `<char>_walk.character.json` (native IsoForge `CharacterDef` with camelCase `FacingDir` `dirToRow`, normalized `footPivot`, and auto-detected heel-strike `frameEvents`)
  - `<char>_walk.meta.json` (complete QC report + `canonicalFilesUsed`)
- Visually inspect the assembled sheet (`read_file`) and deliver the import specs from [engine-import-guide.md](./references/engine-import-guide.md).

---

## 4. All 17 Action Skeletons (`studio_64` & `oakhaven_96`)

14 Universal Everyday Actions (`uni_*`) + 3 Medieval RPG Actions (`rpg_sit_chair`, `rpg_forge_hammer`, `rpg_write_alchemy`) are available at native scale for both archetypes:
- **`studio_64`**: `<SKILL_DIR>/mannequins/actions/cards/ref2_<action_id>_{SE,NE}.png` (**`160×90`**, `2560×1440`, `16×`)
- **`oakhaven_96`**: `<SKILL_DIR>/mannequins/oakhaven_96/actions/cards/ref2_<action_id>_{SE,NE}.png` (**`224×126`**, `2688×1512`, `12×`)

Use **Template D** in [prompt-templates.md](./references/prompt-templates.md) and enforce `propScope`:
- **`propScope: none`** (`uni_sleep_bed`, `uni_nap_desk`, `uni_chat`, `uni_argue`, `uni_happy`, `uni_surprised`, `uni_sad_sigh`, `uni_bow_greet`, `uni_wave_beckon`, `uni_stretch_yawn`, `uni_clap_cheer`, **`rpg_sit_chair`**): **STRICTLY ZERO furniture/chairs/tables/beds/props**.
- **`propScope: handheld`** (`uni_toast_tea`, `uni_eat_bowl`, `uni_snack`, **`rpg_forge_hammer`**, **`rpg_write_alchemy`**): draw **ONLY the tiny handheld cup/bowl/skewer/hammer/quill+vial**; strictly zero stools, tables, anvils, or room furniture!

Assemble 2-dir (`action2`) or 4-dir (`action4`) and merge directly into an existing IsoForge `CharacterDef.customClips`:
```bash
pcc assemble \
  --perspective <action2|action4> \
  --archetype <studio_64|oakhaven_96> \
  --input-dir pixel_chars/<char>/strips_<action_id> \
  --prefix <action_id> \
  --state <sit|craft|idle|interact> \
  --custom-clip-id <action_id> \
  --merge-character-json pixel_chars/<char>/out/<char>_walk.character.json \
  --output pixel_chars/<char>/out/<char>_<action_id>.png
```

---

## 5. Interactive Local Viewer, Library Rebuild & Tests

- Preview all 5 archetypes, all 17 actions (`studio_64` & `oakhaven_96`), `2×4` / `h0` / `h1` cards, 12 Style Starters, and the playable WASD Top-Down sandbox:
```bash
cd <SKILL_DIR> && python3 -m http.server 8899
# Open http://127.0.0.1:8899/viewer/
```
- Rebuild all 5 archetypes + 17 actions + `schemaVersion: 2` catalogs: `pcc build` (or `tools/build_mannequin_library.py`).
- Run the 41-test verification suite: `pytest -q`.
