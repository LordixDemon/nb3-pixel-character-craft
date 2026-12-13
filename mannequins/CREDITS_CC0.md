# Pixel Character Craft — Open Commercial Pose & Animation Credits

All mannequin sprites, retargeted skeleton strips, 4-angle studio turnaround cards, and
`#FF00FF` NB3 pose cards in this directory are derived from 100% open, commercially clean
sources (**CC0 1.0 Universal**, **MIT**, and **Public Domain**).

## Pose & Animation Sources

| Source | License | Poses / Clips | Link |
| :--- | :--- | ---: | :--- |
| **Built-in 2-Bone IK Starter Pack** (Original) | MIT / CC0-1.0 | 17 | Native `pixel_character_craft` procedural IK |
| **KayKit Character Animations 1.1** (Kay Lousberg) | CC0-1.0 | 130 | https://kaylousberg.itch.io/kaykit-character-animations |
| **Universal Animation Library 1 Standard** (Quaternius) | CC0-1.0 | 42 | https://quaternius.com/packs/universalanimationlibrary.html |
| **Universal Animation Library 2 Standard** (Quaternius) | CC0-1.0 | 42 | https://quaternius.com/packs/universalanimationlibrary2.html |
| **Opensegra AI-Library & Shisei 3D Pose Library** (`opensegra/ai-library`, `wquguru/shisei`) | MIT / CC0-1.0 | 225 | https://github.com/opensegra/ai-library |
| **CMU Graphics Lab Motion Capture Database** (+ Bruce Hahne BVH Conversion) | Public Domain (CMU) | 162 | http://mocap.cs.cmu.edu · https://github.com/una-dinosauria/cmu-mocap |
| **Grand Total Curated Library** | **Open Commercial** | **618** | Available at `oakhaven_96` (96×96) & `studio_64` (64×64) |

## Category Breakdown

| Category | Group | English | Русский | Items |
| :--- | :--- | :--- | :--- | ---: |
| `everyday` | `core_cc0` | 🌿 Everyday Life & Idle | Быт и ожидание | 21 |
| `sit_rest` | `core_cc0` | 🪑 Sit, Lie & Rest | Сидение, сон и отдых | 19 |
| `melee` | `core_cc0` | ⚔️ Melee Combat & Weapons | Ближний бой и оружие | 40 |
| `ranged_magic` | `core_cc0` | 🏹 Ranged & Magic | Дальний бой и магия | 31 |
| `farming_craft` | `core_cc0` | 🔨 Farming, Tools & Crafting | Ферма, ремесло и инструменты | 28 |
| `fishing` | `core_cc0` | 🎣 Fishing & Water | Рыбалка и плавание | 9 |
| `traversal` | `core_cc0` | 🏃 Movement, Stealth & Acrobatics | Движение, скрытность и паркур | 40 |
| `social_dance` | `core_cc0` | 💃 Social, Emotes & Dance | Эмоции, общение и танцы | 15 |
| `reactions` | `core_cc0` | 💥 Hit, Hurt & Death | Урон, реакции и падение | 10 |
| `special` | `core_cc0` | 💀 Undead, Monsters & Special | Нежить, монстры и особое | 18 |
| `photo_glamour` | `photo_pose` | 💃 Glamour & Editorial Standing | Гламур и подиумные стойки | 15 |
| `photo_standing` | `photo_pose` | 🧍 Everyday & Fashion Standing | Повседневные фото-стойки | 14 |
| `photo_sitting` | `photo_pose` | 🪑 Sitting, Side-Sit & Squatting | Позы сидя и на корточках | 43 |
| `photo_kneeling` | `photo_pose` | 🧎 Kneeling & Floor Poses | На коленях и напольные позы | 25 |
| `photo_lying` | `photo_pose` | 🛋️ Lying & Reclining Poses | Позы лёжа и полулёжа | 29 |
| `photo_flexibility` | `photo_pose` | 🤸 Flexibility, Splits & Arches | Гибкость, шпагаты и прогибы | 26 |
| `photo_gestures` | `photo_pose` | 📸 Portrait & Studio Gestures | Портретные жесты и ракурсы | 73 |
| `dance_ballet` | `cmu_mocap` | 🩰 Ballet & Modern Dance | Балет и современный танец | 26 |
| `dance_social` | `cmu_mocap` | 💃 Salsa, Charleston & Pop Dance | Сальса, чарльстон и поп-танцы | 32 |
| `walk_stylized` | `cmu_mocap` | 👠 Runway, Feminine & Stylized Walks | Подиумные и стилизованные походки | 28 |
| `fitness_acro` | `cmu_mocap` | 🧘 Yoga, Stretch & Acrobatics | Йога, растяжка и акробатика | 28 |
| `everyday_expressive` | `cmu_mocap` | 🎭 Expressive Acting & Everyday | Актёрская игра и бытовые сцены | 28 |
| `martial_arts` | `cmu_mocap` | 🥋 Tai Chi, Karate & Female Combat | Тайцзи, каратэ и женский бой | 20 |

## Rebuilding From Raw Sources

Raw multi-megabyte `.glb`, `.bvh`, and MediaPipe JSON source packs are NOT committed to this
repository. Anyone can re-download and rebuild the complete 600+ library at any time via:

```bash
pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources
pcc fetch-photo-poses --dest /tmp/pcc_anim_sources/opensegra
pcc build-photo-poses --sources-dir /tmp/pcc_anim_sources/opensegra
pcc fetch-cmu-mocap --dest /tmp/pcc_anim_sources/cmu_mocap
pcc build-cmu-mocap --sources-dir /tmp/pcc_anim_sources/cmu_mocap
```
