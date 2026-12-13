# 🎨 Nano Banana 3 Pixel Character Craft v2.3 (`nb3-pixel-character-craft`)

> **Pick a Studio-Grade Pixel Style Starter → Restyle into Your Character in Nano Banana 3 → Stamp onto 100% Clean-Room 2-Bone IK Mannequins (`32 / 48 / 64 / 96 / 128px`) or Any of 618 Ready-Made Poses & Animations (`225` Female 3D Photo Poses + `162` CMU Mocap Dance/Runway/Fitness Clips + `231` CC0 Game Actions — or Import ANY `.glb`/`.gltf`/`.bvh` Motion with Zero Blender!) → Extract with Vector RGB Medoid & Phase-Lock → Synthesize Zero-Cost Idle → Auto-Assemble & Export Game-Ready Sprite Sheets.**

> **🇷🇺 Краткий обзор (Русский):** Выберите готовый пиксель-арт стартер → переоденьте его в своего персонажа за 1 промпт → наложите на любой из **618 готовых манекенов поз и анимаций** (**225 женских 3D-фотопоз** с 4 ракурсами `S/SE/E/NE`, **162 реальных CMU Mocap клипа** — балет, сальса, подиумные походки, йога, актёрка, тайцзи, плюс **231 игровая CC0-анимация** KayKit / Quaternius / IK) или импортируйте любой `.glb`/`.gltf`/`.bvh` без Blender → извлеките без потерь через `pcc extract` и откройте интерактивный двуязычный стенд **`RU / EN`** (`http://<LAN-IP>:8899/viewer/`)!

---

## 📦 What's Included in v2.3

Everything below is **100% commercial-friendly (MIT / CC0-1.0 / Public Domain)**, bundled directly inside this repository (`0` clipped frames, `0` clamped slots, `0` seam touches):

| Module | What You Get | License |
|---|---|---|
| **📦 `pixel_character_craft/`** | **Modular Python Package + Unified `pcc` CLI** (`pip install -e .`): single-source specs (`specs.py`), Soft-Spine 2-Bone IK engine (`math3d.py`, `raster.py`, `mannequins.py`, `catalog.py`), **Zero-Blender Importers** (`glb_retarget.py`, `bvh_retarget.py`, `cc0_library.py`, `landmark_retarget.py`, `cmu_mocap.py`), violet-safe chroma-key + OKLab palette lock + zero-false-positive glow (`color.py`), per-slot 2D phase-locked Vector RGB Medoid extractor (`extract.py`), ground-safe head+upper-spine core stabilizer (`stabilize.py`), cycle-aware QC (`qc.py`), zero-cost skin-agnostic idle synthesizer (`idle_synth.py`), 5-perspective assembler (`assemble.py`), and native **IsoForge `CharacterDef` / `customClips` exporter** (`exporters/isoforge.py`) | **MIT** |
| **📸 Female 3D Photo Poses (`225` Poses)** | **225 Ready-Made 4-Angle Turntable Female Photo Poses** (`pp_*`, Opensegra / Shisei 3D landmarks) across **7 Photo-Posing categories** (`glamour`, `standing`, `sitting`, `kneeling`, `lying`, `flexibility`, `gestures`), each rendered in **4 simultaneous angles (`S 0° Front`, `SE 45° 3/4`, `E 90° Side`, `NE 135° Back`)** at both `oakhaven_96` and `studio_64` | **MIT / CC0-1.0** |
| **🎬 CMU Mocap Animations (`162` Clips)** | **162 Real Motion-Capture BVH Clips** (`cmu_*`, CMU Graphics Lab Public Domain) across **6 expressive categories** (`dance_ballet`, `dance_social`, `walk_stylized`, `fitness_acro`, `everyday_expressive`, `martial_arts`) — including `108` feminine dance/runway/yoga/ballet clips and `54` expressive/martial clips | **Public Domain (CMU)** |
| **⚔️ Core CC0 & Built-in IK Actions (`231` Clips)** | **231 Ready-Made Game Actions** (`130` KayKit CC0 + `42` Quaternius UAL1 CC0 + `42` Quaternius UAL2 CC0 + `17` Built-in 2-Bone IK) across **10 RPG categories** (`melee`, `traversal`, `ranged_magic`, `farming_craft`, `everyday`, `sit_rest`, `special`, `social_dance`, `reactions`, `fishing`) | **CC0-1.0** |
| **🦴 `mannequins/` (Locomotion)** | **30 Procedural Soft-Spine 2-Bone IK Locomotion Sheets (1,440 frames, 0 clipping)** across **5 archetypes (`chibi_32`, `cozy_48`, `studio_64`, `oakhaven_96`, `heroic_128`)** × **2 perspectives (`iso8`, `topdown4`)** × **`idle / walk / run`**, with **96 Single-Shot `4:3 2×4` cards** and **240 Split `16:9 1×4` `h0/h1` cards** | **CC0-1.0** |
| **⭐ `starters/`** | **12 Studio-Grade Style Starters** (`4 archetypes × 3 art styles`), each with a 1:1 transparent pixel PNG, a ready-to-drop `512×512 #FF00FF` NB3 card, and a copyable restyle prompt | **CC0-1.0** |
| **🖥️ `viewer/index.html`** | **Bilingual `RU / EN` 618-Pose Interactive Stand** (default `RU`, instant `RU / EN` toggle persisted in `localStorage`, zero `.innerHTML`, `IntersectionObserver` 60fps virtualization, **4-angle Photo-Pose turnaround switcher + per-card `S/SE/E/NE` chips**, **Studio Inspector Modal** with 4-angle reference strip + single-angle `#FF00FF` & transparent PNG crop downloads + bilingual NB3/Flux prompts, **Pose Pack Builder** with 9 curated presets, Starters, 3×4 Style Matrix, Playable WASD Sandbox, and 8-Dir Mannequin Compass) | **MIT** |
| **✅ `tests/`** | **59 Automated `pytest` Tests** across 6 test modules verifying IK specs, GLB/BVH/Landmark/CMU retargeting, zero-defect audits, medoid extraction, violet-safe keying, stabilization, idle synthesis, and IsoForge export | **MIT** |

> **Library Audit (`MANNEQUIN_CATALOG.json` schemaVersion 2):** `618` poses & animations per archetype (`oakhaven_96` & `studio_64`), **`1,656` `#FF00FF` NB3 pose/action ref2 cards** (`828` per archetype), **`0` `clipFrames`**, **`0` `clampedSlots`**, **`0` `seamTouches`**, **100% bilingual EN + RU metadata & tags**.

---

## 🎭 1. v2.3 Mega-Library: 618 Ready-Made Poses & Animations Across 23 Categories

Every one of our **618 poses & animations** (`333` feminine + `285` neutral; `225` 4-angle photo poses + `393` 4-frame animations) ships pre-retargeted at native anatomical scale for **BOTH `oakhaven_96` (`96×96`, `224×126 → 2688×1512`, `12×`)** and **`studio_64` (`64×64`, `160×90 → 2560×1440`, `16×`)** with **0 clipped frames**, **4-tone left/right limb coding**, and **bilingual EN + RU labels & search tags**:

### Source Breakdown (Commercial-Friendly Licensing)

| Source Pack (`sourcePack`) | Entries | Kind / Layout | Body Style | License |
|---|---:|---|---|---|
| **Opensegra / Shisei 3D** (`opensegra_shisei`) | **225** | `photo_pose` (`turntable_4`: `S / SE / E / NE`) | `225` Feminine | **MIT / CC0-1.0** |
| **CMU Graphics Lab Mocap** (`cmu_mocap`) | **162** | `animation` (`motion_4`, real BVH) | `108` Feminine · `54` Neutral | **Public Domain (CMU)** |
| **KayKit Character Animations** (`kaykit_cc0`) | **130** | `animation` (`motion_4`, GLB) | `130` Neutral | **CC0-1.0** |
| **Quaternius UAL1 + UAL2** (`quaternius_ual1`, `quaternius_ual2`) | **84** | `animation` (`motion_4`, `42 + 42` GLB) | `84` Neutral | **CC0-1.0** |
| **Built-in Soft-Spine 2-Bone IK** (`builtin_ik`) | **17** | `animation` (`motion_4`, procedural IK) | `17` Neutral | **CC0-1.0** |
| **Total** | **618** | **225 Photo Poses + 393 Animations** | **333 Feminine + 285 Neutral** | **MIT / CC0-1.0 / PD** |

### All 23 Categories

#### A. Female 3D Photo-Posing (`7` Categories · `225` Poses · `turntable_4` `S / SE / E / NE`)

| Category (`id`) | Emoji | Russian Label | Count | Example IDs |
|---|---|---|---:|---|
| **Glamour & Editorial Standing** (`photo_glamour`) | 💃 | Гламур и подиумные стойки | **15** | `pp_gl_001`, `pp_gl_002`, `pp_gl_003`, `pp_gl_004` |
| **Everyday & Fashion Standing** (`photo_standing`) | 🧍 | Повседневные фото-стойки | **14** | `pp_ev_015`, `pp_ev_016`, `pp_ev_017`, `pp_ev_018` |
| **Sitting, Side-Sit & Squatting** (`photo_sitting`) | 🪑 | Позы сидя и на корточках | **43** | `pp_gl_016`, `pp_gl_017`, `pp_gl_018`, `pp_gl_020` |
| **Kneeling & Floor Poses** (`photo_kneeling`) | 🧎 | На коленях и напольные позы | **25** | `pp_gl_031`, `pp_gl_032`, `pp_gl_034`, `pp_gl_035` |
| **Lying & Reclining Poses** (`photo_lying`) | 🛋️ | Позы лёжа и полулёжа | **29** | `pp_gl_046`, `pp_gl_047`, `pp_gl_048`, `pp_gl_049` |
| **Flexibility, Splits & Arches** (`photo_flexibility`) | 🤸 | Гибкость, шпагаты и прогибы | **26** | `pp_gl_066`, `pp_gl_067`, `pp_gl_068`, `pp_gl_070` |
| **Portrait & Studio Gestures** (`photo_gestures`) | 📸 | Портретные жесты и ракурсы | **73** | `pp_pt_001`, `pp_pt_002`, `pp_pt_003`, `pp_pt_004` |

#### B. CMU Mocap Real Dance, Runway, Fitness & Acting (`6` Categories · `162` Clips · `motion_4`)

| Category (`id`) | Emoji | Russian Label | Count | Example IDs |
|---|---|---|---:|---|
| **Ballet & Modern Dance** (`dance_ballet`) | 🩰 | Балет и современный танец | **26** | `cmu_05_02_ballet_pirouette`, `cmu_05_03_sideways_arabesque`, `cmu_05_17_grand_jete_leap` |
| **Salsa, Charleston & Pop Dance** (`dance_social`) | 💃 | Сальса, чарльстон и поп-танцы | **32** | `cmu_60_01_salsa_basic_a`, `cmu_60_05_salsa_turn_combo`, `cmu_103_08_charleston_footwork` |
| **Runway, Feminine & Stylized Walks** (`walk_stylized`) | 👠 | Подиумные и стилизованные походки | **28** | `cmu_137_38_runway_catwalk_strut`, `cmu_137_24_graceful_lady_walk`, `cmu_142_18_confident_runway_walk` |
| **Yoga, Stretch & Acrobatics** (`fitness_acro`) | 🧘 | Йога, растяжка и акробатика | **28** | `cmu_144_30_yoga_sun_salutation_a`, `cmu_42_01_full_body_stretch`, `cmu_144_01_female_cartwheel` |
| **Expressive Acting & Everyday** (`everyday_expressive`) | 🎭 | Актёрская игра и бытовые сцены | **28** | `cmu_79_29_putting_on_dress`, `cmu_79_84_combing_hair`, `cmu_79_17_playing_violin` |
| **Tai Chi, Karate & Female Combat** (`martial_arts`) | 🥋 | Тайцзи, каратэ и женский бой | **20** | `cmu_144_05_female_front_kick`, `cmu_144_20_female_boxing_combo`, `cmu_12_04_tai_chi_form` |

#### C. Core CC0 & Built-in IK Game Actions (`10` Categories · `231` Clips · `motion_4`)

| Category (`id`) | Emoji | Russian Label | Count | Example IDs |
|---|---|---|---:|---|
| **Melee Combat & Weapons** (`melee`) | ⚔️ | Ближний бой и оружие | **40** | `qt_sword_attack`, `qt_sword_heavy_combo`, `kk_melee_1h_attack_stab`, `qt_shield_dash` |
| **Movement, Stealth & Acrobatics** (`traversal`) | 🏃 | Движение, скрытность и паркур | **40** | `qt_roll`, `qt_slide_loop`, `qt_climbup_1m`, `kk_sneaking`, `qt_ninjajump_start` |
| **Ranged & Magic** (`ranged_magic`) | 🏹 | Дальний бой и магия | **31** | `kk_ranged_bow_draw`, `kk_ranged_magic_spellcasting`, `qt_spell_simple_shoot`, `qt_pistol_shoot` |
| **Farming, Tools & Crafting** (`farming_craft`) | 🔨 | Ферма, ремесло и инструменты | **28** | `rpg_forge_hammer`, `qt_farm_harvest`, `qt_farm_watering`, `kk_chopping`, `kk_pickaxing` |
| **Everyday Life & Idle** (`everyday`) | 🌿 | Быт и ожидание | **21** | `uni_toast_tea`, `uni_eat_bowl`, `qt_idle_lantern_loop`, `qt_chest_open` |
| **Sit, Lie & Rest** (`sit_rest`) | 🪑 | Сидение, сон и отдых | **19** | `uni_sleep_bed`, `rpg_sit_chair`, `qt_sitting_talking_loop`, `kk_lie_idle` |
| **Undead, Monsters & Special** (`special`) | 💀 | Нежить, монстры и особое | **18** | `qt_zombie_idle_loop`, `kk_skeletons_awaken_floor`, `kk_skeletons_death_resurrect` |
| **Social, Emotes & Dance** (`social_dance`) | 💃 | Эмоции, общение и танцы | **15** | `uni_chat`, `uni_bow_greet`, `uni_clap_cheer`, `qt_dance_loop` |
| **Hit, Hurt & Death** (`reactions`) | 💥 | Урон, реакции и падение | **10** | `kk_hit_a`, `kk_hit_b`, `qt_hit_knockback`, `kk_death_a`, `qt_death01` |
| **Fishing & Water** (`fishing`) | 🎣 | Рыбалка и плавание | **9** | `kk_fishing_cast`, `kk_fishing_reeling`, `kk_fishing_catch`, `qt_swim_fwd_loop` |

![Universal Everyday NPC Actions Animated Demo](./samples/gifs/demo_universal_actions.gif)

---

## 🖥️ 2. Bilingual `RU / EN` 618-Pose Interactive Stand (`viewer/index.html`)

Launch the local workbench (`python3 -m http.server 8899` → `http://<LAN-IP>:8899/viewer/`) to browse, inspect, download, and batch-export all **618 poses & animations**:

- **Live `RU / EN` Switcher (Default `RU`)**: Instant zero-reload language toggle persisted in `localStorage` (`pcc_lang`). Every title, tab, KPI badge, category pill, modal control, and NB3/Flux prompt switches live; search ALWAYS matches **both Russian and English** labels and tags regardless of UI language!
- **Top Mode Bar**: Switch instantly between `All (618)`, `📸 Photo Poses (225)`, `🎬 Animations (393)`, and `💃 Feminine / Model / Dance (333)`, combined with 6 Source Pack pills and 23 grouped Category pills with live counts.
- **Smart Photo-Posing Turntable UX**:
  - Toolbar angle switch: `Front (Static S 0°)` (default for crisp scanning), `3/4 (SE 45°)`, `Side (E 90°)`, `Back (NE 135°)`, and `🔄 Turntable Spin 360°`.
  - Per-card `S / SE / E / NE` quick-angle chips for instant hover preview or angle pinning right on the card!
- **Upgraded Studio Inspector Modal (Click Any Card)**:
  - **Photo Poses (`turntable_4`)**: Large integer-scaled viewer (`2×/3×/4×`) with 4 angle buttons, auto-turntable play/pause, mirror toggle, a **4-Angle Reference Strip** displaying all 4 angles simultaneously, **1-click full 4-angle `#FF00FF` card download**, **1-click single-angle `#FF00FF` PNG crop download**, **1-click single-angle transparent PNG download**, and **bilingual NB3 / Flux ControlNet prompt copy**!
  - **Animations (`motion_4`)**: Play/Pause, `Auto / 2 / 4 / 6 / 8 / 12 FPS` selector, `SE / SW / NE / NW` direction switch, 4-frame reference strip, `oakhaven_96` vs `studio_64` toggle, download `#FF00FF` card, and copy NB3 prompt / CLI commands!
- **Pose Pack Builder (`🎒 Конструктор пака` / `🎒 Pose Pack Builder`)**: 9 verified presets (including **Editorial Photo Shoot**, **Runway / Ballet / Dance**, **Yoga & Flexibility**, plus 6 RPG class packs) with live NB3 call budget, JSON manifest export, and ready-to-run Batch Bash CLI script download.
- **60fps Virtualized Performance & Strict DOM Security**: `IntersectionObserver` renders only cards visible in the viewport; zero `.innerHTML`, zero `eval`, crisp dark studio checkerboard backdrop (`#FF00FF` never leaks visually).

---

## 🧬 3. Zero-Blender Importers & Library Rebuild CLI

Convert **ANY** humanoid `.glb`, `.gltf`, or `.bvh` animation (Mixamo, KayKit, Quaternius, Ready Player Me, VRM, CMU Mocap, Blender) or rebuild any of the v2.3 pose/animation libraries cleanly in pure Python + NumPy + Pillow (**ZERO Blender required**):

```bash
# 1. Fetch & rebuild 225 Female 3D Photo Poses (Opensegra MIT / Shisei CC0, 4-angle turntable)
pcc fetch-photo-poses --dest /tmp/pcc_anim_sources/opensegra
pcc build-photo-poses --sources-dir /tmp/pcc_anim_sources/opensegra --archetypes oakhaven_96 studio_64

# 2. Fetch & rebuild 162 Real CMU Mocap BVH Animations (Public Domain: ballet, salsa, runway, yoga, acting, martial)
pcc fetch-cmu-mocap --dest /tmp/pcc_anim_sources/cmu_mocap
pcc build-cmu-mocap --sources-dir /tmp/pcc_anim_sources/cmu_mocap --archetypes oakhaven_96 studio_64

# 3. Fetch & rebuild 231 Core CC0 Actions (KayKit CC0 + Quaternius UAL1/UAL2 CC0 + Built-in IK)
pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources --archetypes oakhaven_96 studio_64

# 4. Import ANY custom .glb / .gltf or .bvh motion clip into crisp #FF00FF pose cards
pcc import-glb --input path/to/custom.glb --clip all --archetype oakhaven_96 --frames 4 --dirs 4 --output-dir my_char/custom_poses
pcc import-bvh --input path/to/custom.bvh --archetype oakhaven_96 --frames 4 --dirs 4 --action-id custom_move --output-dir my_char/custom_poses
```

---

## 🦴 4. All 5 Anatomical Body Archetypes (`32 / 48 / 64 / 96 / 128px`)

![Isometric 8-Direction CC0 Mannequin Walk and Run Compass](./samples/gifs/demo_iso8_compass_walk.gif)

![4 Body Archetypes Live CC0 Mannequin and NB3 Stamped Walk](./samples/gifs/demo_4_archetypes_ik_walk.gif)

| Archetype | Cell | `foot_y` | Char Height | Proportions | Style & Use Case | Single-Shot `2×4` Card (4:3) | Split `1×4` Card (16:9) |
|---|---|---|---|---|---|---|---|
| **`chibi_32`** | `32×32` | `27` | `22–24px` | `~1.8` heads | Classic 16-bit handheld chibi RPG, pet & farming sims | **`104×78`** → `2080×1560` (**`20×`**) ⭐ | `96×54` → `1920×1080` (`20×`) |
| **`cozy_48`** | `48×48` | `40` | `33–35px` | `~2.2` heads | Cozy 3/4 life-sim RPG, village & dungeon adventure | **`140×105`** → `2240×1680` (**`16×`**) ⭐ | `128×72` → `2560×1440` (`20×`) |
| **`studio_64`** ⭐ | `64×64` | `58` | `56–59px` | `~2.7` heads | Flagship 2:1 isometric & lush 16-bit RPG craft + **all 618 poses** | **`180×135`** → `2160×1620` (**`12×`**) ⭐ | `160×90` → `2560×1440` (`16×`) |
| **`oakhaven_96`** ⭐ | `96×96` | `87` | `76–82px` | `~3.0` heads | HiDPI IsoForge RPG matched 1:1 to `128×64` tiles + **all 618 poses** | **`240×180`** → `2400×1800` (**`10×`**) ⭐ | `224×126` → `2688×1512` (`12×`) |
| **`heroic_128`** | `128×128` | `110` | `84–88px` | `~3.7` heads | Tall HD tactical strategy & action-RPG sprites with ornate armor | *(1×4 `h0+h1` split only)* | **`256×144`** → `2560×1440` (**`10×`**) ⭐ |

---

## ⭐ 5. 12 Studio-Grade Style Starters & Visual Proof

![4 Archetypes x 3 Style Starters](./starters/showcase_style_starters_4x3.png)

![Cyberpunk End-to-End Animated Demo](./samples/gifs/demo_restyle_cyberpunk_walk.gif)

![Top-Down 4-Direction Animated Demo](./samples/gifs/demo_topdown4_playable.gif)

---

## 🚀 6. Installation, CLI Quickstart & Test Suite

```bash
# Editable install (exposes the unified `pcc` CLI) + dev test suite
pip install -e ".[dev]"
pytest -q   # 59 automated tests across 6 modules

# 1. Extract an 8-frame 2x4 (or 4-frame 1x4 action / photo-pose turntable) strip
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

# 3. Merge ANY of the 618 actions (e.g., cmu_05_02_ballet_pirouette or qt_sword_heavy_combo) into CharacterDef.customClips
pcc assemble \
  --perspective action2 \
  --archetype oakhaven_96 \
  --input-dir my_char/strips \
  --prefix cmu_05_02_ballet_pirouette \
  --state custom \
  --custom-clip-id cmu_05_02_ballet_pirouette \
  --merge-character-json my_char/out/hero_walk.character.json \
  --output my_char/out/hero_ballet_pirouette.png

# 4. Launch the Bilingual RU/EN 618-Pose Interactive Stand
python3 -m http.server 8899
# Open http://127.0.0.1:8899/viewer/ (or http://<LAN-IP>:8899/viewer/)
```

### 🇷🇺 Быстрый старт (RU)
1. Установите пакет: `pip install -e ".[dev]"` и проверьте тесты: `pytest -q`.
2. Запустите локальный стенд: `python3 -m http.server 8899` и откройте `http://127.0.0.1:8899/viewer/`.
3. Выберите режим **«📸 Фотопозы (225)»**, **«🎬 Анимации (393)»** или **«💃 Женские / Модели / Танцы (333)»**, найдите нужную позу по-русски или по-английски, скачайте 4-ракурсную `#FF00FF` карту или вырежьте один ракурс в 1 клик, либо соберите набор в **«🎒 Конструктор пака»**.

See [references/engine-import-guide.md](./references/engine-import-guide.md) for IsoForge `CharacterDef`, Godot 4, Unity, Phaser 3, and RPG Maker import guides, and [references/prompt-templates.md](./references/prompt-templates.md) for Nano Banana 3 & Flux ControlNet prompt templates.

---

## 📁 7. Repository Structure

```text
nb3-pixel-character-craft/
├── pyproject.toml                       # PEP 621 package metadata & `pcc` console script
├── SKILL.md                             # Main v2.3 Agent Skill instructions & dual-channel guide
├── README.md                            # v2.3 documentation & RU/EN quickstart
├── LICENSE                              # Commercial-friendly licensing (CC0-1.0 + MIT + Public Domain)
├── pixel_character_craft/               # Modular v2.3 Python package
│   ├── specs.py                         # 5 archetypes, 5 perspectives, 17 IK actions
│   ├── math3d.py                        # 3D rotation & analytic 2-Bone IK solvers
│   ├── raster.py                        # PixelZCanvas painter's Z-buffer & feminine/neutral silhouette renderer
│   ├── mannequins.py                    # Locomotion & action/photo-pose mannequin + exact-integer card renderer
│   ├── catalog.py                       # Unified schemaVersion 2 bilingual catalog builder
│   ├── color.py                         # Violet-safe #FF00FF chroma-key, OKLab palette lock & emissive glow
│   ├── extract.py                       # Per-slot 2D phase-locked (0.985 guard) Vector RGB Medoid extractor
│   ├── qc.py                            # Honest cycle-aware gait physics & stability QC auditor
│   ├── stabilize.py                     # Ground-safe head+upper-spine core stabilizer
│   ├── idle_synth.py                    # Zero-cost 4-frame breathing + skin-agnostic eye-blink synthesizer
│   ├── assemble.py                      # 5-perspective assembler, auto-mirror & synchronized glow/idle pipeline
│   ├── cli.py                           # Unified `pcc` CLI (12 commands)
│   ├── importers/                       # Zero-Blender retargeting & 618-pose library builders
│   │   ├── glb_retarget.py
│   │   ├── bvh_retarget.py
│   │   ├── cc0_library.py               # 231 Core CC0/IK actions builder
│   │   ├── landmark_retarget.py         # 225 Female 3D Photo Poses (4-angle turntable) builder
│   │   └── cmu_mocap.py                 # 162 CMU Graphics Lab BVH mocap animations builder
│   └── exporters/
│       └── isoforge.py                  # Native IsoForge `CharacterDef` / `AnimClipDef` / `customClips` exporter
├── tools/                               # Backward-compatible CLI & Python import shims
├── tests/                               # 59 automated pytest unit & integration tests (6 modules)
├── starters/                            # 12 Studio-Grade Style Starters (4 archetypes × 3 styles)
├── mannequins/                          # 618-Pose Commercial-Safe Library (1,656 action/pose cards, 0 clips)
│   ├── MANNEQUIN_CATALOG.json           # schemaVersion 2 master manifest + 23 categories + audit
│   ├── {chibi_32,cozy_48,studio_64,oakhaven_96,heroic_128}/{iso8,topdown4}/
│   ├── actions/                         # 618 studio_64 poses & animations (160×90, 16×) + ACTIONS_CATALOG.json
│   └── oakhaven_96/actions/             # 618 oakhaven_96 poses & animations (224×126, 12×) + ACTIONS_CATALOG.json
├── references/
│   ├── prompt-templates.md              # Restyle, 2×4 / h0+h1 stamping, 618-pose/photo-pose & troubleshooting templates
│   └── engine-import-guide.md           # IsoForge / Godot 4 / Unity / Phaser 3 / RPG Maker import guide
├── samples/                             # Verified showcase posters, 5 animated GIFs & playable strips
└── viewer/
    └── index.html                       # Bilingual RU/EN 618-Pose Interactive Stand + Studio Inspector Modal
```

---

## 📜 Commercial-Friendly License Table

| Asset / Code Component | Source | License | Commercial Use |
|---|---|---|---|
| **Package code, importers, exporters, CLI, tests, viewer, docs** (`pixel_character_craft/`, `tools/`, `tests/`, `viewer/`, `*.md`) | Clean-room original | **MIT** | Allowed (keep copyright notice) |
| **Style Starters, 5-Archetype IK Mannequins, Built-in IK, KayKit & Quaternius Retargets** (`starters/`, `mannequins/`, `samples/`) | Clean-room IK · KayKit · Quaternius UAL1/UAL2 | **CC0-1.0 (Public Domain)** | Allowed, zero attribution required |
| **225 Female 3D Photo Poses** (`pp_*`) | Opensegra Pose Library (MIT) & Shisei 3D (CC0-1.0) | **MIT / CC0-1.0** | Allowed |
| **162 CMU Mocap BVH Animations** (`cmu_*`) | CMU Graphics Lab Motion Capture Database | **Public Domain** | Allowed |
