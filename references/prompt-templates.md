# Nano Banana 3 Prompt Templates & Troubleshooting Reference (v2.2)

Battle-tested prompt templates for **Pixel Character Craft v2.2** (`nb3-pixel-character-craft`) — covering all **5 body archetypes**, **12 Style Starters**, **231 ready-made CC0 actions**, and **custom `.glb`/`.gltf`/`.bvh` retargeted pose cards**. Replace bracketed `<PLACEHOLDERS>` with your character details.

> **Tip:** Open the **231-Pose Interactive Mega-Stand** (`viewer/index.html`) to auto-generate and 1-click copy a pre-filled **NB3 Prompt** and exact **`pcc extract` + `pcc assemble` CLI** for any of the 231 poses (including automatic `NE`/`NW` Back-View Zero-Eyes rules and `propScope` constraints!).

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

Use for **`chibi_32` (`104×78`, `20×`)**, **`cozy_48` (`140×105`, `16×`)**, **`studio_64` (`180×135`, `12×`)**, and **`oakhaven_96` (`240×180`, `10×`)** (as well as 8-frame cards exported by `pcc import-glb --frames 8` / `pcc import-bvh --frames 8`). Generates **all 8 frames in ONE forward pass** — 50% cheaper, zero `h0/h1` height drift, grounded foot planting, and natural living-spine motion!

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
- Keep all 8 frames strictly inside their slots with clean magenta separation between rows and columns
  (no hair, cape, weapon, or bag touching an adjacent frame).
- Limb color guide in Image 2: Bright Silver = character's RIGHT arm/leg & torso;
  Deep Slate = character's LEFT arm/leg; Mid Grey = head & waist. Follow the exact left/right
  limb swap across Top Row (F1-F4) and Bottom Row (F5-F8 opposite stride) pixel-for-pixel!
- Camera & Facing: <DIRECTION — e.g. "2:1 Isometric facing Southeast (3/4 front-right)" or "3/4 Top-Down facing South">.
- NATURAL LIVING MOTION (NO ROBOTIC FROZEN HEAD): Keep the character's identity, hair volume,
  glasses/accessories, outfit palette, and proportions 100% consistent across all 8 frames,
  while letting the head, neck, shoulders, hair tips, and coat/robe hem move together naturally
  as one connected living spine following Image 2's gentle 1-2px weight-transfer walk bob!
- LONG-ROBE / COAT LEG READABILITY (if wearing a robe, dress, or long coat): Give the front hem
  a clear center slit that parts naturally over the leading knee, and keep clear brightness contrast
  between the robe hem, pants/ankle wraps, and boots so both feet and strides read crisply on every frame.
- Face rule: <FACE BUDGET — OR FOR BACK VIEWS (N / NE / NW): "BACK VIEW ONLY: show back of hair, neck, and back of clothing. ZERO eyes, ZERO face visible!">.
```

---

## 3B. Template B — Split `h0` (Frames 1–4) Mannequin Stamping (`heroic_128` / Optional `1×4`)

- **Inputs**: `Image 1 = ref1` (your locked character), `Image 2 = mannequins/<arch>/<persp>/cards/ref2_<cycle>_<DIR>_h0.png`
- **Aspect Ratio / Resolution**: `16:9`, `2K`

```text
Dress the 4-frame greyscale pixel-art mannequin strip in Image 2 as the exact character
from Image 1, preserving EVERY pixel block position, limb angle, foot placement, and
body silhouette from Image 2.

STRICT GRID & STYLE LOCK:
- Output a 16:9 horizontal 4-frame sprite strip on a 100% flat solid #FF00FF magenta background.
- Match Image 2's EXACT coarse virtual pixel grid (<GW>x<GH> blocks: <ARCHETYPE BLOCK LOCK>).
  Each virtual pixel must be a crisp solid square block — ZERO sub-pixel fine lines, ZERO blur,
  ZERO anti-aliasing, ZERO magenta halo, ZERO ground shadow, ZERO text or labels.
- Keep all 4 frames strictly inside their horizontal slots with clean magenta gap between frames
  (no cape or ribbon touching an adjacent frame).
- Limb color guide in Image 2: Bright Silver = character's RIGHT arm/leg & torso;
  Deep Slate = character's LEFT arm/leg; Mid Grey = head & waist. Follow the exact left/right
  limb swap and stride pose of each of the 4 frames.
- Camera & Facing: <DIRECTION — e.g. "3/4 Top-Down facing South (towards camera)" or "2:1 Isometric facing Southeast">.
- NATURAL LIVING MOTION: Keep identity, hair volume, and palette 100% consistent while letting
  head, neck, and shoulders move naturally together with Image 2's gentle weight-transfer walk bob.
- Face rule: <FACE BUDGET — OR FOR BACK VIEWS (N / NE / NW): "BACK VIEW ONLY: show back of hair, neck, and back of clothing. ZERO eyes, ZERO face visible!">.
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

## 5. Template D — All 231 CC0 Actions (`uni_*`, `rpg_*`, `kk_*`, `qt_*`) & Custom GLB/BVH Cards

Works identically for all **231 pre-built CC0 actions** across 10 categories (`melee`, `traversal`, `ranged_magic`, `farming_craft`, `everyday`, `sit_rest`, `special`, `social_dance`, `reactions`, `fishing`) AND any custom 4-frame card generated by `pcc import-glb` or `pcc import-bvh`:

- **`oakhaven_96`** (`96×96` cell): `mannequins/oakhaven_96/actions/cards/ref2_<action_id>_{SE|NE}.png` → **`224×126`** virtual grid (`2688×1512`, **`12×`** integer blocks).
- **`studio_64`** (`64×64` cell): `mannequins/actions/cards/ref2_<action_id>_{SE|NE}.png` → **`160×90`** virtual grid (`2560×1440`, **`16×`** integer blocks).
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
  * If propScope == "none" (137 actions — e.g. rpg_sit_chair, uni_sleep_bed, qt_dance_loop, qt_roll,
    qt_swim_fwd_loop, kk_sneaking, kk_hit_a, kk_death_a, kk_skeletons_*, qt_zombie_*):
    Draw ONLY the character's body and clothing. STRICTLY ZERO chairs, stools, benches, tables,
    beds, pillows, weapons, cups, or background furniture!
  * If propScope == "handheld" (94 actions — e.g. qt_sword_heavy_combo, kk_ranged_bow_draw,
    kk_ranged_magic_raise, kk_fishing_cast, rpg_forge_hammer, qt_farm_watering, qt_idle_lantern_loop):
    Draw the character plus ONLY the small handheld item/weapon/tool matching "<EN_LABEL>"
    gripped in their hand(s). STRICTLY ZERO chairs, desks, tables, anvils, chests, trees, or room furniture!
- Face rule: <FACE BUDGET — OR IF _NE CARD: "BACK VIEW ONLY (NE/NW): show ONLY the back of hair, neck, and shoulders. STRICTLY ZERO eyes or front face!">.
```

---

## 6. v2.2 QC Metrics & Failure Recovery

| Symptom | Metric Signal | Root Cause | Fix |
|---|---|---|---|
| **Fine/mixel sub-pixels** | `var_score > 3.0` or `leak_pct > 2.5%` | NB3 copied high-res detail from `ref1` instead of `ref2`'s exact virtual grid | Explicitly state `<GW>x<GH>` block count & `coarse chunky square virtual pixel blocks` |
| **Phantom outline/edge colors** | Color bleed along crisp borders | Channel-independent median mixes RGB channels across sharp edges | Automatically eliminated by **Vector RGB Medoid (`rgb_medoid_3x3`)** + **Per-Slot 2D Phase-Lock (`0.985` guard)** |
| **Violets / pink ribbons eaten by chroma-key** | Holes inside purple/berry clothing | Over-broad magenta hue key | Automatically fixed by **violet-safe adaptive chroma-key** (preserves `#9066A0`, `#B68EC2`, berry, crimson & dark purple outlines; still avoid pure `#FF00FF` neon glow directly on character edges) |
| **False glow on skin, blonde hair, wood, or brass** | Noisy `<stem>_glow.png` | Low-threshold warm-color detector | Automatically fixed by **OKLab+RGB high-luminance/high-chroma gating (`>= 3px` core)** — triggers only on genuine flames, lanterns, and bright arcane runes |
| **Goofy / cartoonish face** | Visual check on `48px` / `64px` / `96px` | Too many facial lines inside a compact head | Enforce the archetype Face Budget (`ZERO cartoon mouth line, ZERO oversized white sclera`) |
| **Eyes appearing on back view (`N`/`NE`/`NW`)** | Visual check | NB3 copied `ref1`'s front face | Add bold `BACK VIEW ONLY — back of hair/cape, ZERO eyes, ZERO face` and omit front-view adjectives |
| **Neighbor frame cape/weapon sliver or overflow** | `overflowFrames > 0` or border sliver | Wide cape/sword crossed slot midpoint | Edge slivers (`< max(8, 10% main area)`) auto-pruned while keeping `<= 3px` sparks (use `--keep-detached` for floating spell sparks); keep weapons compact inside slot bounds |
| **False `floatingFootAlert` on jump / swim / combat action** | `floatingFootAlert: true` | Extracted action strip without `--cycle action` | Always pass `--cycle action` when running `pcc extract` on any of the 231 actions (or custom GLB/BVH moves) |
| **Cape/arm pulling head horizontally off-center** | `torsoCxWobblePx` / `crownCxWobblePx` drift | Naive whole-frame centroid alignment pulled by billowing cape | Run `pcc stabilize` (or `--stabilize`) — `find_core_dx` aligns strictly on the trimmed **head+upper-spine core (`12%..46%`)** with a do-no-harm guard! |
| **1px hat-tip jitter (`chibi_32`/`cozy_48` big hats)** | `hatTipWobblePx >= 1.0` on `<= 48px` | Oversized hat tips wobble at low resolution | Run optional `pcc stabilize --lock-head` on `<= 48px` oversized hats only |
| **Robotic "chicken-head" frozen head on `64px`/`96px`/`128px`** | `neckShearSpanPx >= 2.0` | Rigid `--lock-head` froze head while shoulders moved | Keep `--lock-head` OFF on `studio_64` / `oakhaven_96` / `heroic_128`; use single-shot `2×4` cards + **Template B0** |
| **Asymmetric weapon/shield flips hands when turning West** | Visual check in `iso8` | `iso8` mirrors `NW/W/SW` from `NE/E/SE` | Use **`--perspective iso8_full`** and generate all 8 canonical directions |
| **Long robes hiding legs / merged dark stride** | Low `minFootSpanPx` on contact frames | Dark robe hem + dark boots merge | Add a front-slit robe hem + contrasting warm boots/ankle wraps in the prompt |
