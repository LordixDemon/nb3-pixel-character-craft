# Nano Banana 3 & Flux ControlNet Prompt Templates (v2.3)

Battle-tested prompt templates for **Pixel Character Craft v2.3** (`nb3-pixel-character-craft`) — covering all **5 body archetypes**, **12 Style Starters**, **618 ready-made poses & animations** (**225 Female 3D Photo Poses** + **162 CMU Mocap dance/runway/fitness clips** + **231 CC0 game actions**), and **custom `.glb`/`.gltf`/`.bvh` retargeted pose cards**. Replace bracketed `<PLACEHOLDERS>` with your character details.

> **Tip:** Open the **Bilingual `RU / EN` 618-Pose Interactive Stand** (`viewer/index.html`) and click any card to auto-generate and 1-click copy a pre-filled **NB3 / Flux Prompt** (in Russian or English!) and exact **`pcc extract` + `pcc assemble` CLI** commands — or download a single cropped photo-pose angle PNG!

---

## 1. Template A1 (Recommended!) — Restyle a Bundled Style Starter into Your Own Character

**Why use this instead of text-only?** Passing one of our 12 studio-grade starter cards (`starters/<arch>/<style>_nb3_card.png`) as **Image 1** locks exact pixel block density, closed 1px outlines, 4-tone shading, and jewel eyes automatically! (For `oakhaven_96`, pick any `studio_64` or `heroic_128` starter as Image 1 and specify `#3B2D36` warm plum-charcoal 1px outline.)

- **Input**: `Image 1 = <SKILL_DIR>/starters/<arch>/<style>_nb3_card.png`
- **Aspect Ratio / Resolution**: `1:1`, `1K`

```text
Redesign the pixel-art character in Image 1 into a brand-new original character while
preserving Image 1's EXACT pixel craftsmanship, exact virtual pixel block size, exact
head-to-body ratio, exact 1px closed dark colored outline, exact 4-tone shading style,
and exact eye rendering style.

NEW CHARACTER DESIGN:
- Role / Theme: <e.g., silver-haired cyber-alchemist girl / warm medieval village blacksmith>.
- Hair & Accessories: <hairstyle, hair color, hairpin/hat/apron/scarf>.
- Outfit & Palette (3-4 signature colors): <layered outfit details & boots>.
- Camera & Pose: Keep the exact same standing angle and compact silhouette as Image 1.

STRICT RULES:
- <COPY EXACT FACE BUDGET FROM TABLE BELOW>.
- 100% flat solid pure magenta (#FF00FF) background.
- ZERO ground shadow, ZERO anti-aliasing, ZERO blur, ZERO text or labels, crisp square pixel blocks.
```

---

## 2. Template A2 — Text-Only Character Design Reference (`ref1`, Without Starter)

```text
Pure 2D retro pixel-art game character sprite, crisp 1:1 hard-edged pixel blocks
on a 100% flat solid pure magenta (#FF00FF) background. ZERO anti-aliasing, ZERO blur,
ZERO gradients, ZERO drop shadow, ZERO background props or text.

Character: <CHARACTER DESCRIPTION — hair, outfit silhouette, 3-4 signature colors, accessories>.
Camera: <2:1 isometric 3/4 front-right (SE) | classic 3/4 top-down front (S)>.
Proportions: <ARCHETYPE PROPORTIONS — see table below>.
Face rule: <FACE BUDGET — see table below>.
Pixel craft: 1px closed dark colored outline (warm dark plum-charcoal #3B2D36 for oakhaven_96,
or warm dark brown/charcoal ink; never noisy dotted pure black), 3-4 flat shading tones per material,
consistent top-left key light, instantly readable silhouette at native game scale.
```

### All 5 Archetypes & Face Budget Insert Table (Exact Integer Grids)

| Archetype | Proportions & Exact Integer Block Lock | Face Budget |
|---|---|---|
| **`chibi_32`** (`32×32`, `foot_y=27`) | `~1.8-head ultra-cute chibi (~22-24 virtual pixel blocks tall, head ~11 blocks wide on a 104x78 2x4 grid [20x] or 96x54 1x4 grid [20x])` | `Clean 1x2 vertical dark pixel eyes + tiny 1px cheek blush only. NO white sclera, NO eyebrows, NO mouth.` |
| **`cozy_48`** (`48×48`, `foot_y=40`) | `~2.2-head cozy life-sim RPG (~33-35 virtual pixel blocks tall, head ~13 blocks wide on a 140x105 2x4 grid [16x] or 128x72 1x4 grid [20x])` | `Clean 1x2 vertical dark pixel eyes (+ optional 1px blush). NO white sclera, NO thick eyebrows, NO cartoon mouth.` |
| **`studio_64`** (`64×64`, `foot_y=58`) | `~2.7-head lush studio RPG (~56-59 virtual pixel blocks tall, head ~18 blocks wide on a 180x135 2x4 grid [12x] or 160x90 1x4 grid [16x])` | `Expressive jewel 2x3 colored anime pixel eyes (dark top lash + colored iris + crisp 1px white specular catchlight) framed by cheek side-locks, soft colored closed 1px outline; ZERO cartoon mouth line, ZERO heavy eyebrows, NEVER simplify to 1x2 dot eyes.` |
| **`oakhaven_96`** (`96×96`, `foot_y=87`) | `~3.0-head HiDPI warm storybook RPG (~76-82 virtual pixel blocks tall, head ~24 blocks wide on a 240x180 2x4 grid [10x] or 224x126 1x4 grid [12x]), warm #3B2D36 plum-charcoal 1px closed contour` | `Expressive 3x4 jewel anime pixel eyes (deep upper lash + rich colored iris + crisp 1px white specular catchlight) framed by soft bangs, warm #3B2D36 closed 1px contour, delicate layered cloth/leather folds; ZERO cartoon mouth line, ZERO oversized sclera.` |
| **`heroic_128`** (`128×128`, `foot_y=110`) | `~3.7-head tall heroic HD tactical pixel (~84-88 virtual pixel blocks tall, head ~21 blocks wide on a 256x144 1x4 grid [10x])` | `Clean HD pixel anime eyes, delicate eyebrows, and subtle composed expression; crisp armor/garment folds.` |

---

## 3A. Template B0 (Flagship!) — Single-Shot `2×4` Full 8-Frame Sheet (1 Call!)

Use for **`chibi_32` (`104×78`, `20×`)**, **`cozy_48` (`140×105`, `16×`)**, **`studio_64` (`180×135`, `12×`)**, and **`oakhaven_96` (`240×180`, `10×`)**. Generates **all 8 frames in ONE forward pass** — 50% cheaper, zero `h0/h1` height drift, grounded foot planting, and natural living-spine motion!

- **Inputs**: `Image 1 = ref1` (your locked character), `Image 2 = mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_2x4.png`
- **Aspect Ratio / Resolution**: **`4:3`, `2K`**

```text
Dress ALL 8 greyscale pixel-art mannequin poses in Image 2 (2 rows x 4 columns:
Top row = Frames 1-4, Bottom row = Frames 5-8 opposite stride) as the exact character
from Image 1, preserving EVERY pixel block position, limb angle, foot placement, and
body silhouette from Image 2.

STRICT 2x4 GRID & STYLE LOCK:
- Output a 4:3 image (2 rows x 4 columns = 8 frames) on a 100% flat solid #FF00FF magenta background.
- Match Image 2's EXACT coarse virtual pixel grid (<GW>x<GH> blocks: <ARCHETYPE BLOCK LOCK>).
  Each virtual pixel must be a crisp solid square block — ZERO sub-pixel fine lines, ZERO blur,
  ZERO anti-aliasing, ZERO magenta halo, ZERO ground shadow, ZERO text, ZERO grid lines.
- Keep all 8 frames strictly inside their slots with clean magenta separation between rows and columns.
- Limb color guide in Image 2: Bright Silver = character's RIGHT arm/leg & torso;
  Deep Slate = character's LEFT arm/leg; Mid Grey = head & waist. Follow the exact left/right
  limb swap across Top Row (F1-F4) and Bottom Row (F5-F8 opposite stride) pixel-for-pixel!
- Camera & Facing: <DIRECTION — e.g. "2:1 Isometric facing Southeast (3/4 front-right)" or "3/4 Top-Down facing South">.
- NATURAL LIVING MOTION (NO ROBOTIC FROZEN HEAD): Keep identity, hair volume, outfit palette,
  and proportions 100% consistent across all 8 frames while letting head, neck, shoulders, and hem
  follow Image 2's gentle 1-2px weight-transfer walk bob.
- LONG-ROBE / COAT LEG READABILITY: Give the front hem a clear center slit that parts naturally
  over the leading knee, with clear contrast between hem, legs, and boots.
- Face rule: <FACE BUDGET — OR FOR BACK VIEWS (N / NE / NW): "BACK VIEW ONLY: show back of hair, neck, and back of clothing. ZERO eyes, ZERO face visible!">.
```

---

## 3B. Template B — Split `h0` (Frames 1–4) Mannequin Stamping (`heroic_128` / Optional `1×4`)

- **Inputs**: `Image 1 = ref1`, `Image 2 = mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_h0.png`
- **Aspect Ratio / Resolution**: `16:9`, `2K`

```text
Dress the 4-frame greyscale pixel-art mannequin strip in Image 2 as the exact character
from Image 1, preserving EVERY pixel block position, limb angle, foot placement, and
body silhouette from Image 2.

STRICT GRID & STYLE LOCK:
- Output a 16:9 horizontal 4-frame sprite strip on a 100% flat solid #FF00FF magenta background.
- Match Image 2's EXACT coarse virtual pixel grid (<GW>x<GH> blocks: <ARCHETYPE BLOCK LOCK>).
  ZERO sub-pixel fine lines, ZERO blur, ZERO anti-aliasing, ZERO ground shadow, ZERO text or labels.
- Limb color guide: Bright Silver = RIGHT arm/leg & torso; Deep Slate = LEFT arm/leg; Mid Grey = head & waist.
- Camera & Facing: <DIRECTION>.
- Face rule: <FACE BUDGET — OR FOR BACK VIEWS (N / NE / NW): "BACK VIEW ONLY: ZERO eyes, ZERO face!">.
```

---

## 4. Template C — Continuity `h1` (Frames 5–8) Stamping (`heroic_128` / Split `1×4`)

- **Inputs**: `Image 1 = verified raw h0 (F1–F4) output`, `Image 2 = mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_h1.png`
- **Aspect Ratio / Resolution**: `16:9`, `2K`

```text
Continue the exact pixel-art character sprite from Image 1 onto the 4 opposite-stride
greyscale mannequin poses (Frames 5 to 8) in Image 2.

STRICT CONTINUITY & GRID LOCK:
- Maintain 100% identical pixel block size (<GW>x<GH> virtual grid), exact color palette,
  hairstyle, outfit details, outline color, and face style from Image 1.
- Follow the exact opposite-leg / opposite-arm stride poses in Image 2 pixel-for-pixel
  (Bright Silver = RIGHT limb, Deep Slate = LEFT limb).
- 100% flat solid #FF00FF magenta background, zero blur, zero anti-aliasing, zero ground shadow,
  zero labels, clean magenta separation between all 4 frames.
- <FOR BACK VIEWS ONLY: Back of head/hair/outfit only, ZERO eyes or face!>
```

---

## 5. Template D — All 393 Animations (`cmu_*`, `kk_*`, `qt_*`, `uni_*`, `rpg_*`) & Custom GLB/BVH Cards

Works identically for all **162 CMU Mocap animations** (`dance_ballet`, `dance_social`, `walk_stylized`, `fitness_acro`, `everyday_expressive`, `martial_arts`), all **231 Core CC0 / IK actions**, and any custom 4-frame card generated by `pcc import-glb` or `pcc import-bvh`:

- **`oakhaven_96`** (`96×96`): `mannequins/oakhaven_96/actions/cards/ref2_<action_id>_{SE|NE}.png` → **`224×126`** (`2688×1512`, **`12×`**)
- **`studio_64`** (`64×64`): `mannequins/actions/cards/ref2_<action_id>_{SE|NE}.png` → **`160×90`** (`2560×1440`, **`16×`**)
- **Aspect Ratio / Resolution**: `16:9`, `2K`

```text
Dress the 4-frame greyscale action mannequin strip in Image 2 as the exact character
from Image 1 performing "<EN_LABEL>" (<ACTION_ID>, heightMode=<stand|sit|lie|crouch|air>).

STRICT RULES:
- Output a 16:9 horizontal 4-frame sprite strip on a 100% flat solid #FF00FF magenta background.
- Match Image 2's EXACT coarse virtual pixel grid (<224x126 for oakhaven_96 [12x] | 160x90 for studio_64 [16x]>),
  exact posture, torso tilt, limb angles, seated/crouched/airborne silhouette, and hand gesture on every frame.
- Limb color guide in Image 2: Bright Silver = character's RIGHT arm/leg & chest;
  Deep Slate = character's LEFT arm/leg; Mid Grey = head & waist. Follow left/right poses pixel-for-pixel!
- Zero blur, zero anti-aliasing, zero ground shadow, zero text or grid lines, clean magenta gap between slots.
- PROP SCOPE RULE (check `propScope` in ACTIONS_CATALOG.json):
  * If propScope == "none": Draw ONLY the character's body and clothing. STRICTLY ZERO chairs, stools,
    benches, tables, beds, pillows, weapons, cups, or background furniture!
  * If propScope == "handheld": Draw the character plus ONLY the small handheld item/weapon/tool
    matching "<EN_LABEL>" gripped in their hand(s). STRICTLY ZERO chairs, desks, tables, or room furniture!
- Face rule: <FACE BUDGET — OR IF _NE CARD: "BACK VIEW ONLY (NE/NW): show ONLY the back of hair, neck, and shoulders. STRICTLY ZERO eyes or front face!">.
```

---

## 6. Template E (NEW v2.3!) — 225 Female 3D Photo Poses (`pp_*`, 4-Angle Turnaround `S / SE / E / NE`)

Use for all **225 Female 3D Photo Poses** (`photo_glamour`, `photo_standing`, `photo_sitting`, `photo_kneeling`, `photo_lying`, `photo_flexibility`, `photo_gestures`). You can stamp the **entire 4-angle turnaround (`S 0° / SE 45° / E 90° / NE 135°`)** in ONE 16:9 call, OR export a **single cropped angle PNG** from the Studio Inspector Modal in `viewer/index.html` for Nano Banana 3 / Flux ControlNet!

- **Inputs**: `Image 1 = ref1`, `Image 2 = mannequins/oakhaven_96/actions/cards/ref2_<pp_id>_SE.png` (or `mannequins/actions/cards/ref2_<pp_id>_SE.png` for `studio_64`)
- **Aspect Ratio / Resolution**: `16:9`, `2K` (4-angle turnaround) or `1:1` / `3:4` (single cropped angle)

```text
Dress the 4-angle feminine 3D photo-pose mannequin turnaround in Image 2
(Left-to-right: Slot 1 = S 0° Front, Slot 2 = SE 45° 3/4, Slot 3 = E 90° Side, Slot 4 = NE 135° Back)
as the exact character from Image 1 holding the studio pose "<EN_LABEL>" (<PP_ID>).

STRICT PHOTO-POSE TURNAROUND RULES:
- Output a 16:9 horizontal 4-angle reference strip on a 100% flat solid #FF00FF magenta background.
- Preserve Image 2's EXACT feminine body curve, hip tilt, spinal arch, head angle, hand placement,
  and leg silhouette across ALL 4 turnaround angles on the exact virtual pixel grid
  (<224x126 @ 12x for oakhaven_96 | 160x90 @ 16x for studio_64>).
- Keep 100% consistent outfit, hair length, accessories, and color palette across all 4 angles.
- Limb color guide: Bright Silver = RIGHT arm/leg & torso; Deep Slate = LEFT arm/leg; Mid Grey = head & waist.
- Slot-specific face rule:
  * Slots 1-3 (S 0°, SE 45°, E 90°): match Image 1's exact pixel eye style and clean 1px closed contour.
  * Slot 4 (NE 135° Back): BACK VIEW ONLY — show back of hair, shoulders, and clothing; ZERO eyes or front face!
- PROP SCOPE = NONE: STRICTLY ZERO chairs, stools, couches, beds, studio lights, or background props.
- ZERO blur, ZERO anti-aliasing, ZERO ground shadow, ZERO text, clean magenta gap between all 4 angles.
```

---

## 7. v2.3 QC Metrics & Failure Recovery

| Symptom | Metric Signal | Root Cause | Fix |
|---|---|---|---|
| **Fine/mixel sub-pixels** | `var_score > 3.0` or `leak_pct > 2.5%` | NB3 copied high-res detail from `ref1` instead of `ref2`'s exact virtual grid | Explicitly state `<GW>x<GH>` block count & `coarse chunky square virtual pixel blocks` |
| **Phantom outline/edge colors** | Color bleed along crisp borders | Channel-independent median mixes RGB channels across sharp edges | Automatically eliminated by **Vector RGB Medoid (`rgb_medoid_3x3`)** + **Per-Slot 2D Phase-Lock (`0.985` guard)** |
| **Violets / pink ribbons eaten by chroma-key** | Holes inside purple/berry clothing | Over-broad magenta hue key | Automatically fixed by **violet-safe adaptive chroma-key** (preserves `#9066A0`, `#B68EC2`, berry, crimson & dark purple outlines) |
| **False glow on skin, blonde hair, wood, or brass** | Noisy `<stem>_glow.png` | Low-threshold warm-color detector | Automatically fixed by **OKLab+RGB high-luminance/high-chroma gating (`>= 3px` core)** |
| **Goofy / cartoonish face** | Visual check on `48px` / `64px` / `96px` | Too many facial lines inside a compact head | Enforce the archetype Face Budget (`ZERO cartoon mouth line, ZERO oversized white sclera`) |
| **Eyes appearing on back view (`N`/`NE`/`NW` or Slot 4)** | Visual check | NB3 copied `ref1`'s front face | Add bold `BACK VIEW ONLY — back of hair/cape, ZERO eyes, ZERO face` |
| **Neighbor frame cape/weapon sliver or overflow** | `overflowFrames > 0` or border sliver | Wide cape/sword crossed slot midpoint | Edge slivers auto-pruned while keeping `<= 3px` sparks (use `--keep-detached` for floating spell sparks) |
| **False `floatingFootAlert` on jump / dance / photo pose** | `floatingFootAlert: true` | Extracted action/photo strip without `--cycle action` | Always pass `--cycle action` when running `pcc extract` on any of the 618 poses/animations |
| **Cape/arm pulling head horizontally off-center** | `torsoCxWobblePx` / `crownCxWobblePx` drift | Naive whole-frame centroid alignment | Run `pcc stabilize` (aligns strictly on trimmed **head+upper-spine core `12%..46%`** with a do-no-harm guard) |
| **Asymmetric weapon/shield flips hands when turning West** | Visual check in `iso8` | `iso8` mirrors `NW/W/SW` from `NE/E/SE` | Use **`--perspective iso8_full`** and generate all 8 canonical directions |
