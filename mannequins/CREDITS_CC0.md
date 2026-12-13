# Pixel Character Craft — CC0-1.0 Animation & Mannequin Credits

All mannequin sprites, retargeted skeleton strips, and `#FF00FF` NB3 pose cards in this
directory are dedicated to the public domain under **CC0 1.0 Universal (CC0-1.0)**.

## Animation Sources

| Source | License | Clips | Link |
| :--- | :--- | ---: | :--- |
| **Built-in 2-Bone IK (Original)** | CC0-1.0 | 17 | Native `pixel_character_craft` procedural IK |
| **KayKit Character Animations 1.1** (by Kay Lousberg) | CC0-1.0 | 130 | https://kaylousberg.itch.io/kaykit-character-animations |
| **Universal Animation Library 1 Standard** (by Quaternius) | CC0-1.0 | 42 | https://quaternius.com/packs/universalanimationlibrary.html |
| **Universal Animation Library 2 Standard** (by Quaternius) | CC0-1.0 | 42 | https://quaternius.com/packs/universalanimationlibrary2.html |
| **Total Curated Actions** | **CC0-1.0** | **231** | Available at `oakhaven_96` (96×96) & `studio_64` (64×64) |

## Category Breakdown

| Category | English | Русский | Clips |
| :--- | :--- | :--- | ---: |
| `everyday` | 🌿 Everyday Life & Idle | Быт и ожидание | 21 |
| `sit_rest` | 🪑 Sit, Lie & Rest | Сидение, сон и отдых | 19 |
| `melee` | ⚔️ Melee Combat & Weapons | Ближний бой и оружие | 40 |
| `ranged_magic` | 🏹 Ranged & Magic | Дальний бой и магия | 31 |
| `farming_craft` | 🔨 Farming, Tools & Crafting | Ферма, ремесло и инструменты | 28 |
| `fishing` | 🎣 Fishing & Water | Рыбалка и плавание | 9 |
| `traversal` | 🏃 Movement, Stealth & Acrobatics | Движение, скрытность и паркур | 40 |
| `social_dance` | 💃 Social, Emotes & Dance | Эмоции, общение и танцы | 15 |
| `reactions` | 💥 Hit, Hurt & Death | Урон, реакции и падение | 10 |
| `special` | 💀 Undead, Monsters & Special | Нежить, монстры и особое | 18 |

## Rebuilding From Source GLBs

Raw multi-megabyte `.glb` packs are NOT committed to this repository. Anyone can
re-download and rebuild the complete CC0 animation library at any time via:

```bash
pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources
pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources
```
