# 🎨 Nano Banana 3 Pixel Character Craft v2.2 (`nb3-pixel-character-craft`)

> **Pick a Studio-Grade Pixel Style Starter → Restyle into Your Character in Nano Banana 3 → Stamp onto 100% Clean-Room CC0 2-Bone IK Mannequins (`32 / 48 / 64 / 96 / 128px`) or Any of 231 Ready-Made CC0 Animations (or Import ANY `.glb`/`.gltf`/`.bvh` Motion with Zero Blender!) → Extract with Vector RGB Medoid & Phase-Lock → Synthesize Zero-Cost Idle → Auto-Assemble & Export Game-Ready Sprite Sheets.**  
> **不用从零硬画像素！挑一个精品风格母版 → Nano Banana 3 一句话改成你的角色 → 套进 100% 原创 CC0 8向/4向 2-Bone IK 白模或 231 套现成 CC0 动作库（更支持零 Blender 一键导入任意 Mixamo / KayKit / Quaternius / CMU `.glb`/`.bvh` 骨骼动画！）→ 向量 RGB Medoid 无损提取 + 零成本合成呼吸眨眼待机 → 一键自动镜像合图并直出 IsoForge / Godot 4 / Unity / Phaser / RPG Maker 资产。**

---

## 📦 What's Included in v2.2 / 安装后会拿到什么？

Everything below is **100% clean-room CC0-1.0 / MIT**, bundled inside this repository (zero 3D-to-pixel blur, zero clipping, ready for commercial indie games):

| Module | What You Get | License |
|---|---|---|
| **📦 `pixel_character_craft/`** | **Modular Python Package + Unified `pcc` CLI** (`pip install -e .`): single-source specs (`specs.py`), Soft-Spine 2-Bone IK engine (`math3d.py`, `raster.py`, `mannequins.py`, `catalog.py`), **Zero-Blender Universal GLB/glTF & BVH Retargeting Importers** (`importers/glb_retarget.py`, `importers/bvh_retarget.py`, `importers/cc0_library.py`), violet-safe chroma-key + OKLab palette lock + zero-false-positive glow (`color.py`), per-slot 2D phase-locked Vector RGB Medoid extractor (`extract.py`), ground-safe head+upper-spine core stabilizer (`stabilize.py`), cycle-aware QC (`qc.py`), zero-cost skin-agnostic idle synthesizer (`idle_synth.py`), multi-perspective assembler (`assemble.py`), and native **IsoForge `CharacterDef` / `customClips` exporter** (`exporters/isoforge.py`) | **MIT** |
| **🦴 `mannequins/` (Locomotion)** | **30 Procedural Soft-Spine 2-Bone IK Locomotion Sheets (1,440 frames, 0 clipping)** across **5 archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`)** × **2 perspectives (`iso8`, `topdown4`)** × **`idle / walk / run`**, including **96 Single-Shot `4:3 2×4` cards** (all 8 frames in 1 call!) and **240 Split `16:9 1×4` `h0/h1` cards** | **CC0-1.0** |
| **🎭 `mannequins/oakhaven_96/actions/` & `mannequins/actions/` (v2.2 231-Action CC0 Library)** | **231 Ready-Made CC0 Animations (`17` Built-in IK + `130` KayKit CC0 + `42` Quaternius UAL1 CC0 + `42` Quaternius UAL2 CC0)** across **10 canonical categories** — built at native anatomical scale for **BOTH `oakhaven_96` (`96×96`, `224×126 → 2688×1512`, `12×`)** AND **`studio_64` (`64×64`, `160×90 → 2560×1440`, `16×`)** (`6,400` action frames across `462` sheets + `800` ready-to-feed `#FF00FF` NB3 pose cards, **`0` clipFrames**), with EN/RU metadata, search tags, `defaultDurations`, and strict `propScope` separation | **CC0-1.0** |
| **⭐ `starters/`** | **12 Studio-Grade Style Starters** (`4 archetypes × 3 art styles` + 2 bonus Xianxia `64×64` starters), each with a 1:1 transparent pixel PNG, a ready-to-drop `512×512 #FF00FF` NB3 card, and a copyable restyle prompt | **CC0-1.0** |
| **🛠️ `tools/`** | **4 Backward-Compatible CLI Shims** (`build_mannequin_library.py`, `extract_nb3_strip.py`, `stabilize_strip.py`, `assemble_sheet.py`) delegating cleanly to `pixel_character_craft` for zero-setup `uv run --with pillow --with numpy` usage | **MIT** |
| **✅ `tests/`** | **55 Automated `pytest` Tests** across 6 test modules (`test_specs_and_ik.py`, `test_extract_and_color.py`, `test_qc_and_stabilize.py`, `test_idle_synth.py`, `test_assemble_and_isoforge.py`, `test_glb_bvh_importers.py`) verifying IK specs, GLB/BVH retargeting, zero-defect audits, medoid extraction, violet-safe keying, core stabilization, skin-agnostic idle blink, and IsoForge export | **MIT** |
| **📖 `SKILL.md` & `references/`** | **Full v2.2 Agent Runbook** (4-question onboarding, Pilot Gate anti-waste brake, Mode A Auto + Mode B Zero-API Web Relay, 231-action catalog & GLB/BVH retargeting workflows), battle-tested NB3 prompt cookbook (`prompt-templates.md`), and IsoForge / Godot 4 / Unity / Phaser 3 / RPG Maker import cheat sheet (`engine-import-guide.md`) | **MIT** |
| **🖥️ `viewer/index.html`** | **Production 231-Pose Interactive Mega-Stand & 8-Tab Local Viewer** (zero dynamic `innerHTML`, `IntersectionObserver` lazy-decoded 60fps 231-pose animated gallery, live EN/RU instant search, 10 category + 4 source + propScope filters, Sticky Pose Inspector with `2×/3×/4×` integer zoom, `F1..F4` scrubber, `foot_y` overlay, `Skeleton ↔ ref2 Card` toggle, 1-click NB3 Prompt & CLI copy, **Pose Pack Builder** with 6 class presets + JSON & Batch CLI export, plus all 5 archetypes & playable WASD Top-Down sandbox) | **MIT** |

> **Library Audit (`MANNEQUIN_CATALOG.json` schemaVersion 2):** `7,840` total mannequin frames (`1,440` locomotion + `6,400` actions across `oakhaven_96` & `studio_64`), `1,186` exact-integer NB3 pose cards (`800` CC0 action cards + locomotion cards), `clipFrames: 0`, `clampedSlots: 0`, `seamTouches: 0`.

---

## 🎭 1. v2.2 Mega-Library: 231 Ready-Made CC0 Animations Across 10 Categories

Stop animating combat, farming, fishing, stealth, dancing, or undead monsters from scratch. Every one of our **231 CC0-1.0 actions** ships pre-retargeted at native anatomical scale for **BOTH `oakhaven_96` (`96×96`, `224×126 → 2688×1512`, `12×`)** and **`studio_64` (`64×64`, `160×90 → 2560×1440`, `16×`)** with **0 clipped frames**, **4-tone limb coding**, **bilingual EN/RU search tags**, per-frame `defaultDurations`, and strict `propScope` rules (`none` = zero furniture/props; `handheld` = small held weapon/tool only, zero rooms/tables/chairs):

### Source Breakdown (100% CC0-1.0 Commercial-Safe)
- **KayKit Character Animations CC0**: **`130`** poses (`kk_*`)
- **Quaternius Universal Animation Library 1 CC0**: **`42`** poses (`qt_*`)
- **Quaternius Universal Animation Library 2 CC0**: **`42`** poses (`qt_*`)
- **Built-in Clean-Room 2-Bone IK**: **`17`** poses (`14 uni_*` everyday + `3 rpg_*` medieval RPG)

### All 10 Canonical Categories (`231` Total · `169` 4-Dir + `62` 2-Dir)

| # | Category | Emoji | Count | Example Verified Action IDs |
|---|---|---|---|---|
| 1 | **Melee Combat & Weapons** (`melee`) | ⚔️ | **40** | `qt_sword_attack`, `qt_sword_heavy_combo`, `qt_sword_regular_combo`, `kk_melee_1h_attack_stab`, `kk_melee_2h_attack_spin`, `kk_melee_blocking`, `qt_shield_dash`, `kk_melee_dualwield_attack_slice` |
| 2 | **Movement, Stealth & Acrobatics** (`traversal`) | 🏃 | **40** | `qt_roll`, `qt_slide_loop`, `qt_climbup_1m`, `kk_sneaking`, `kk_crouching`, `kk_crawling`, `kk_dodge_backward`, `qt_ninjajump_start`, `qt_sprint_loop`, `qt_push_loop` |
| 3 | **Ranged & Magic** (`ranged_magic`) | 🏹 | **31** | `kk_ranged_bow_draw`, `kk_ranged_bow_aiming_idle`, `kk_ranged_bow_release`, `kk_ranged_magic_raise`, `kk_ranged_magic_spellcasting`, `kk_ranged_magic_summon`, `qt_spell_simple_shoot`, `qt_pistol_shoot` |
| 4 | **Farming, Tools & Crafting** (`farming_craft`) | 🔨 | **28** | `rpg_forge_hammer`, `rpg_write_alchemy`, `qt_farm_harvest`, `qt_farm_plantseed`, `qt_farm_watering`, `kk_chopping`, `kk_digging`, `kk_pickaxing`, `kk_hammering`, `kk_sawing`, `kk_lockpicking`, `kk_working_a` |
| 5 | **Everyday Life & Idle** (`everyday`) | 🌿 | **21** | `uni_toast_tea`, `uni_eat_bowl`, `uni_snack`, `uni_stretch_yawn`, `qt_idle_lantern_loop`, `qt_idle_torch_loop`, `qt_chest_open`, `qt_walk_carry_loop`, `qt_driving_loop`, `qt_consume` |
| 6 | **Sit, Lie & Rest** (`sit_rest`) | 🪑 | **19** | `uni_sleep_bed`, `uni_nap_desk`, `rpg_sit_chair`, `qt_sitting_talking_loop`, `kk_sit_chair_idle`, `kk_sit_floor_idle`, `kk_lie_idle`, `kk_push_ups`, `qt_laytoidle` |
| 7 | **Undead, Monsters & Special** (`special`) | 💀 | **18** | `qt_zombie_idle_loop`, `qt_zombie_walk_fwd_loop`, `qt_zombie_scratch`, `kk_skeletons_awaken_floor`, `kk_skeletons_spawn_ground`, `kk_skeletons_taunt`, `kk_skeletons_death`, `kk_skeletons_death_resurrect` |
| 8 | **Social, Emotes & Dance** (`social_dance`) | 💃 | **15** | `uni_chat`, `uni_argue`, `uni_happy`, `uni_bow_greet`, `uni_wave_beckon`, `uni_clap_cheer`, `qt_dance_loop`, `kk_cheering`, `qt_yes`, `qt_idle_no_loop` |
| 9 | **Hit, Hurt & Death** (`reactions`) | 💥 | **10** | `kk_hit_a`, `kk_hit_b`, `qt_hit_chest`, `qt_hit_head`, `qt_hit_knockback`, `kk_death_a`, `kk_death_b`, `qt_death01` |
| 10 | **Fishing & Water** (`fishing`) | 🎣 | **9** | `kk_fishing_cast`, `kk_fishing_idle`, `kk_fishing_bite`, `kk_fishing_tug`, `kk_fishing_reeling`, `kk_fishing_struggling`, `kk_fishing_catch`, `qt_swim_fwd_loop`, `qt_swim_idle_loop` |

![Universal Everyday NPC Actions Animated Demo](./samples/gifs/demo_universal_actions.gif)

---

## 🧬 2. Universal Zero-Blender `.glb` / `.gltf` / `.bvh` Motion Retargeting (`pcc import-glb` / `import-bvh`)

Need a custom move not in the 231 built-in CC0 actions? Convert **ANY** humanoid `.glb`, `.gltf`, or `.bvh` animation from **Mixamo, KayKit, Quaternius, Ready Player Me, VRM / Unity Humanoid, Godot Skeleton3D, CMU Mocap, or Blender** directly into crisp `#FF00FF` NB3 / local-GPU pose cards — **pure Python + NumPy + Pillow, ZERO Blender required**:

- **Full glTF 2.0 & BVH Parsers**: Supports binary `.glb` and JSON `.gltf` (`LINEAR/STEP/CUBICSPLINE`, quaternion SLERP, sparse/interleaved buffers, parent-before-child FK) and arbitrary per-joint Euler `.bvh` orders (`ZXY`, `XYZ`, `YXZ`, `ZYX`, `YZX`, `XZY`).
- **Universal Bone-Name Auto-Mapper**: Automatically maps Mixamo (`mixamorig:*`), KayKit, Quaternius, Ready Player Me, Unity/VRM, Godot, and CMU/Blender bone hierarchies.
- **Proper Right-Handed Axis Normalization**: Detects `+Y` up and `+Z` forward automatically and applies a true 180° Y-rotation (never mirror-reflecting), keeping **Bright Silver (`#D8DCE3`) = RIGHT limbs** and **Deep Slate (`#5E626B`) = LEFT limbs** 100% intact.
- **Auto-Fit Anti-Clip Bounds**: Guarantees `clipFrames == 0`, `clampedSlots == 0`, and `seamTouches == 0` across all 5 PCC archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`).

```bash
# 1. Convert ANY Mixamo / KayKit / Quaternius / Ready Player Me / Blender .glb or .gltf
pcc import-glb \
  --input path/to/custom_animations.glb \
  --clip all \
  --archetype oakhaven_96 \
  --frames 4 \
  --dirs 4 \
  --output-dir my_char/custom_mannequins

# 2. Convert ANY CMU Mocap / Mixamo / Blender .bvh motion capture clip
pcc import-bvh \
  --input path/to/sword_combo.bvh \
  --archetype oakhaven_96 \
  --frames 4 \
  --dirs 4 \
  --action-id custom_sword_combo \
  --output-dir my_char/custom_mannequins

# 3. Fetch official KayKit + Quaternius UAL1/UAL2 CC0-1.0 GLB source packs cleanly
pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources

# 4. Rebuild the entire 231-action CC0 library & catalogs for oakhaven_96 & studio_64
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources --archetypes oakhaven_96 studio_64
```

---

## 🖥️ 3. Upgraded 231-Pose Interactive Mega-Stand (`viewer/index.html`)

Launch the hardened local browser workbench (`python3 -m http.server 8899` → `http://127.0.0.1:8899/viewer/`) to browse, inspect, and batch-export all 231 CC0 animations alongside all 5 archetypes, 12 Style Starters, and the playable WASD Top-Down sandbox:

- **Live EN/RU Instant Search**: Instant multi-token filtering across `id`, `enLabel`, `ruLabel`, `source`, `sourceClip`, `cat`, and bilingual `tags` (try `sword`, `танец`, `рыбалка`, `swim`, `zombie`, `roll`, `sit`, `bow`, `magic`, `лук`, `меч`). Press `/` to focus search immediately.
- **Multi-Facet Filter Deck**: 10 canonical category pills with live counts + 4 source filter pills (`KayKit CC0`, `Quaternius UAL1`, `Quaternius UAL2`, `Built-in IK`) + `Zero Props` / `Handheld` prop scope + `oakhaven_96 (96×96)` / `studio_64 (64×64)` archetype switch + `Live Animated Cards` vs `Compact List` density toggle.
- **`IntersectionObserver` Lazy 60fps Gallery**: Only cards currently intersecting the viewport decode PNGs and tick on `requestAnimationFrame` — instant load and zero memory bloat across all 231 live animated cards!
- **Sticky Rich Pose Inspector**:
  - `SE / SW / NE / NW` direction buttons (auto-disabling `NE/NW` on 2-dir actions), strict integer `2× / 3× / 4×` zoom, Play/Pause, `0.5× / 1.0× / 1.5×` speed, clickable `F1..F4` frame scrubber with exact `defaultDurations`, `foot_y` baseline overlay toggle, and **`Skeleton Live ↔ ref2 Card (#FF00FF)`** preview toggle.
  - **1-Click Copy NB3 Prompt** (auto-tailored to selected pose, grid size, `propScope`, and automatic Back-View Zero-Eyes rule on `NE`/`NW`) + **1-Click Copy CLI Commands** (`pcc extract` + `pcc assemble --custom-clip-id`).
- **Pose Pack Builder («Сборщик набора»)**: Toggle `+ Pack` on any pose or click **6 verified One-Click Class Presets** (`⚔️ Knight / Warrior`, `🧙 Mage / Archer`, `🌾 Cozy Farmer / Crafter`, `🍺 Tavern & Town NPC`, `🥷 Rogue / Acrobat`, `💀 Undead / Dungeon`) to see exact NB3 call counts and copy **Pack JSON** or a ready-to-run **Batch CLI Script**!

---

## 🦴 4. CC0 Original 8-Direction Isometric & 4-Direction Top-Down 2-Bone IK Mannequins

All 8 isometric directions (`S, SE, E, NE, N, NW, W, SW`) and 4 top-down directions (`S, E, N, W`) are generated by an analytic **Soft-Spine 2-Bone IK gait engine** (Contact / Down / Passing / Up stride physics, heel-strike/toe-off, relaxed pendulum arms, and 4-tone left/right limb coding so Nano Banana 3 never confuses left vs. right limbs).

- **`iso8`** *(Standard)*: Generate **5 canonical directions** (`S, SE, E, NE, N`) and auto-mirror `NW ← NE`, `W ← E`, `SW ← SE` (**37.5% lower cost**).
- **`iso8_full`** *(Asymmetric Gear)*: Generate **all 8 bespoke non-mirrored directions** when characters carry asymmetric shields, swords, lanterns, or shoulder scarves!

![Isometric 8-Direction CC0 Mannequin Walk and Run Compass](./samples/gifs/demo_iso8_compass_walk.gif)

---

## 📊 5. All 5 Anatomical Body Archetypes (`32 / 48 / 64 / 96 / 128px`)

Never blindly upscale or downscale a single skeleton. Each resolution tier has hand-tuned proportions, exact integer `foot_y`, exact integer NB3 card scaling (`10×–20×`), and a resolution-aware facial detail budget:

![4 Body Archetypes Live CC0 Mannequin and NB3 Stamped Walk](./samples/gifs/demo_4_archetypes_ik_walk.gif)

| Archetype | Cell | `foot_y` | Char Height | Proportions | Style & Use Case | Single-Shot `2×4` Card (4:3) | Split `1×4` Card (16:9) |
|---|---|---|---|---|---|---|---|
| **`chibi_32`** | `32×32` | `27` | `22–24px` | `~1.8` heads | Classic 16-bit handheld chibi RPG, pet & farming sims | **`104×78`** → `2080×1560` (**`20×`**) ⭐ | `96×54` → `1920×1080` (`20×`) |
| **`cozy_48`** | `48×48` | `40` | `33–35px` | `~2.2` heads | Cozy 3/4 life-sim RPG, village & dungeon adventure | **`140×105`** → `2240×1680` (**`16×`**) ⭐ | `128×72` → `2560×1440` (`20×`) |
| **`studio_64`** ⭐ | `64×64` | `58` | `56–59px` | `~2.7` heads | Flagship 2:1 isometric & lush 16-bit RPG craft, jewel eyes + 231 actions | **`180×135`** → `2160×1620` (**`12×`**) ⭐ | `160×90` → `2560×1440` (`16×`) |
| **`oakhaven_96`** ⭐ | `96×96` | `87` | `76–82px` | `~3.0` heads | HiDPI IsoForge RPG matched 1:1 to `128×64` tiles & `104px` doorways; warm `#3B2D36` contour + 231 actions | **`240×180`** → `2400×1800` (**`10×`**) ⭐ | `224×126` → `2688×1512` (`12×`) |
| **`heroic_128`** | `128×128` | `110` | `84–88px` | `~3.7` heads | Tall HD tactical strategy & action-RPG sprites with ornate armor | *(1×4 `h0+h1` split only)* | **`256×144`** → `2560×1440` (**`10×`**) ⭐ |

---

## ⭐ 6. 12 Studio-Grade Style Starters & End-to-End Visual Proof

Stop fighting pure text prompts for crisp pixel craft. Pick any bundled starter card (`starters/<arch>/<style>_nb3_card.png`), restyle hair/outfit/palette in Nano Banana 3, and lock 100% consistent pixel density. For **`oakhaven_96`**, restyle any `studio_64` or `heroic_128` starter into your `ref1`, then stamp onto `mannequins/oakhaven_96/{iso8,topdown4}/cards/ref2_walk_<DIR>_2x4.png` or any of the **231 CC0 action cards** with `--outline-hex 3B2D36 --palette-lock oakhaven`!

![4 Archetypes x 3 Style Starters](./starters/showcase_style_starters_4x3.png)

Watch our **Urban Girl starter** restyle into a **Cyberpunk Neon Hacker Girl** in one prompt (`0.10%` leak), then stamp onto our CC0 2-Bone IK mannequin (`0.04%` leak) for a grounded 8-frame isometric walk:

![Cyberpunk End-to-End Animated Demo](./samples/gifs/demo_restyle_cyberpunk_walk.gif)

Need a classic 4-direction Top-Down RPG (`S / E / N / W`)? Generate **only 3 canonical directions (`S / E / N` = 3 single-shot `2×4` calls)** — `W` is auto-mirrored cleanly (`0.00%–0.26%` leak):

![Top-Down 4-Direction Animated Demo](./samples/gifs/demo_topdown4_playable.gif)

---

## 🔬 7. Pixel Character Craft v2.2 Pipeline Upgrades

1. **231-Action CC0 Mega-Library & Zero-Blender GLB/BVH Retargeter**: Unified pure-Python skeletal retargeting (`pcc import-glb`, `pcc import-bvh`, `pcc fetch-cc0-packs`, `pcc build-cc0-library`) converting KayKit, Quaternius, Mixamo, Ready Player Me, CMU, and Blender motions into zero-clip `#FF00FF` pose cards.
2. **Vector RGB Medoid (`rgb_medoid_3x3`) + Per-Slot 2D Phase-Lock (`0.985` Anti-Jitter Guard)**: Picks the exact input RGB minimizing total L1 distance across each virtual block's `3×3` inner core (never blending phantom outline colors), and accepts a local slot phase shift only when it improves discrepancy by ≥ 1.5% across both `2×4` and `1×4` layouts.
3. **Isolated `(cell, cell)` Buffers & Archetype-Scaled Sliver Pruning**: Eliminates cross-cell bleed completely, anchors oversized crops to `foot_y`, and preserves compact `chibi_32` silhouettes plus nearby detached sparks (`<= 3px`, or all interior particles via `--keep-detached`).
4. **Violet-Safe Adaptive `#FF00FF` Chroma-Key, OKLab Palette Lock & Zero-False-Positive Emissive Glow**: Preserves mage violets, berry ribbons, and crimson capes; supports `--outline-hex 3B2D36` contour harmonization, `--palette-lock oakhaven`, and strict OKLab+RGB `--emit-glow` masks (`>= 3px` core) synchronized across `--stabilize` and `--synth-idle`.
5. **Ground-Safe Head+Upper-Spine Core Stabilization (`pcc stabilize`)**: Aligns horizontally strictly on the trimmed central head+neck+upper-spine core (`12%..46%` from `y0`, `2.0×` weight on upper head/face) with a do-no-harm guard against `dx == 0`, so billowing capes and swinging arms never pull heads off-center.
6. **Zero-Cost Procedural 4-Frame Idle Synthesizer (`--synth-idle`)**: Derives a 4-frame (`[0.34, 0.28, 0.28, 0.16]s`) 1px waist-seam breathing + skin-tone-agnostic symmetric eye-blink idle spritesheet directly from your walk sheet at **0 NB3 calls**.
7. **Native IsoForge `CharacterDef` / `customClips` JSON Export**: `--emit-isoforge-json`, `--custom-clip-id`, and `--merge-character-json` output schema-compliant `CharacterDef` / `AnimClipDef` JSON with exact camelCase `FacingDir` `dirToRow` mappings, normalized `footPivot`, and automatic heel-strike `frameEvents` (`step_left`, `step_right`).

---

## ⚡ 8. Workflow & NB3 Generation Budget

| Deliverable | Canonical Dirs Generated | Auto-Mirrored Dirs | Total NB3 Calls (`2×4` ⭐) | Split `1×4` (`heroic_128`) |
|---|---|---|---|---|
| **Pilot Check** (`ref1` restyle + 1 dir 8-frame walk) | `1` dir (`2×4` card) | — | **2 calls** | 3 calls |
| **Complete `topdown4` Walk / Run** (4 dirs × 8 frames) | `S, E, N` (3 dirs) | `W ← E` | **3 calls** | 6 calls |
| **Complete `iso8` Walk / Run** (8 dirs × 8 frames) | `S, SE, E, NE, N` (5 dirs) | `NW←NE`, `W←E`, `SW←SE` | **5 calls** | 10 calls |
| **Complete `iso8_full` Walk / Run** (8 asymmetric dirs) | All 8 dirs (`S..SW`) | *(none — all bespoke)* | **8 calls** | 16 calls |
| **Zero-Cost Idle** (`--synth-idle`, 4 frames × all dirs) | Derived from walk sheet | Mirrors automatically | **0 calls** | **0 calls** |
| **Any of 231 CC0 Actions** (`oakhaven_96` or `studio_64`, 4f) | `SE` (2-dir) / `SE, NE` (4-dir) | `SW←SE`, `NW←NE` | **1–2 calls** | 1–2 calls |

> Works in **both Mode A** (Agent image generation tool / API) and **Mode B** (Zero-API Web Relay with Gemini / Flow / AI Studio).

---

## 🚀 9. Installation, CLI Quickstart & Test Suite

### Install as Editable Python Package (`pcc` CLI) + Dev Tests
```bash
# Editable install (exposes the unified `pcc` CLI)
pip install -e .

# Include pytest to run the 55-test verification suite
pip install -e ".[dev]"
pytest -q
```

### Unified `pcc` CLI Quickstart
```bash
# 1. Extract an 8-frame 2x4 (or 4-frame 1x4) strip with Vector RGB Medoid, warm contour, palette lock & glow
pcc extract \
  --input my_char/raw/hero_SE_2x4.jpg \
  --archetype oakhaven_96 \
  --outline-hex 3B2D36 \
  --palette-lock oakhaven \
  --emit-glow \
  --strict \
  --output my_char/strips/hero_SE_2x4.png

# 2. Assemble + auto-mirror + zero-cost idle synth + native IsoForge CharacterDef JSON
pcc assemble \
  --perspective iso8 \
  --archetype oakhaven_96 \
  --input-dir my_char/strips \
  --prefix hero \
  --state walk \
  --stabilize \
  --synth-idle \
  --emit-isoforge-json \
  --char-id hero_blacksmith \
  --char-name "Garrick" \
  --role blacksmith \
  --output my_char/out/hero_walk.png \
  --emit-meta

# 3. Merge ANY of the 231 CC0 actions (e.g. qt_sword_heavy_combo or rpg_forge_hammer) into CharacterDef.customClips
pcc assemble \
  --perspective action4 \
  --archetype oakhaven_96 \
  --input-dir my_char/strips \
  --prefix qt_sword_heavy_combo \
  --state custom \
  --custom-clip-id qt_sword_heavy_combo \
  --merge-character-json my_char/out/hero_walk.character.json \
  --output my_char/out/hero_qt_sword_heavy_combo.png

# 4. Import a custom .glb/.gltf or .bvh motion clip into crisp #FF00FF NB3 pose cards (ZERO Blender!)
pcc import-glb --input custom.glb --clip all --archetype oakhaven_96 --frames 4 --dirs 4 --output-dir my_char/custom_poses
pcc import-bvh --input custom.bvh --archetype oakhaven_96 --frames 4 --dirs 4 --output-dir my_char/custom_poses

# 5. Rebuild core 5-archetype IK locomotion library OR fetch & rebuild all 231 CC0 actions
pcc build
pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources --archetypes oakhaven_96 studio_64

# 6. Launch the Production 231-Pose Interactive Mega-Stand
python3 -m http.server 8899
# Open http://127.0.0.1:8899/viewer/
```

See [references/engine-import-guide.md](./references/engine-import-guide.md) for IsoForge `CharacterDef`, Godot 4, Unity, Phaser 3, and RPG Maker `foot_y` pivot & timing cheat sheets.

---

## 📁 10. Repository Structure

```text
nb3-pixel-character-craft/
├── pyproject.toml                       # PEP 621 package metadata & `pcc` console script
├── SKILL.md                             # Main v2.2 Agent Skill instructions & dual-channel guide
├── README.md                            # Bilingual v2.2 visual tour & quickstart
├── LICENSE                              # Dual License: CC0-1.0 (art/mannequins) + MIT (code)
├── pixel_character_craft/               # Modular v2.2 Python package
│   ├── specs.py                         # Single source of truth: 5 archetypes, 5 perspectives, 17 IK actions
│   ├── math3d.py                        # 3D rotation & analytic 2-Bone IK solvers
│   ├── raster.py                        # PixelZCanvas painter's Z-buffer & 1px outline rasterizer
│   ├── mannequins.py                    # Locomotion & action mannequin + exact-integer card renderer
│   ├── catalog.py                       # Unified schemaVersion 2 catalog builder
│   ├── color.py                         # Violet-safe #FF00FF chroma-key, OKLab palette lock & emissive glow
│   ├── extract.py                       # Per-slot 2D phase-locked (0.985 guard) Vector RGB Medoid extractor
│   ├── qc.py                            # Honest cycle-aware gait physics & stability QC auditor
│   ├── stabilize.py                     # Ground-safe head+upper-spine core stabilizer (+ optional --lock-head)
│   ├── idle_synth.py                    # Zero-cost 4-frame breathing + skin-agnostic eye-blink synthesizer
│   ├── assemble.py                      # 5-perspective assembler, auto-mirror & synchronized glow/idle pipeline
│   ├── cli.py                           # Unified `pcc` CLI (build, extract, stabilize, assemble, import-glb/bvh, fetch/build-cc0)
│   ├── importers/                       # Zero-Blender GLB/glTF & BVH skeletal retargeting + 231 CC0 builder
│   │   ├── glb_retarget.py
│   │   ├── bvh_retarget.py
│   │   └── cc0_library.py
│   └── exporters/
│       └── isoforge.py                  # Native IsoForge `CharacterDef` / `AnimClipDef` / `customClips` exporter
├── tools/                               # Backward-compatible CLI & Python import shims
├── tests/                               # 55 automated pytest unit & integration tests (6 modules)
├── starters/                            # 12 Studio-Grade Style Starters (4 archetypes × 3 styles)
├── mannequins/                          # 100% CC0-1.0 v2.2 Library (7,840 frames, 1,186 cards, 0 clips)
│   ├── MANNEQUIN_CATALOG.json           # schemaVersion 2 master manifest + 10 categories + audit
│   ├── {chibi_32,cozy_48,studio_64,oakhaven_96,heroic_128}/{iso8,topdown4}/
│   ├── actions/                         # 231 studio_64 actions (160×90, 16×) + ACTIONS_CATALOG.json
│   └── oakhaven_96/actions/             # 231 oakhaven_96 actions (224×126, 12×) + ACTIONS_CATALOG.json
├── references/
│   ├── prompt-templates.md              # Restyle, 2×4 / h0+h1 stamping, 231-action & troubleshooting prompts
│   └── engine-import-guide.md           # IsoForge / Godot 4 / Unity / Phaser 3 / RPG Maker import guide
├── samples/                             # Verified showcase posters, 5 animated GIFs & playable strips
└── viewer/
    └── index.html                       # Production 231-Pose Interactive Mega-Stand + 8-Tab Viewer & WASD Sandbox
```

---

## 📜 License

- **All Style Starters, Mannequins, `ref2` Pose Cards, and 231 Action Skeletons (`starters/`, `mannequins/`, `samples/`)**: **CC0 1.0 Universal (Public Domain)** — clean-room built-in IK + CC0-1.0 KayKit & Quaternius UAL1/UAL2 retargets; free for commercial and indie games with no attribution required.
- **All Package Code, Importers, Exporters, CLI Shims, Tests, Viewer, and Documentation (`pixel_character_craft/`, `tools/`, `tests/`, `viewer/`, `*.md`)**: **MIT License**.
