"""
CC0-1.0 Universal Skeletal Animation Library Curation, Fetcher & Builder (231 Actions).
=======================================================================================
Unifies all 17 Built-in 2-Bone IK actions + 130 KayKit Character Animations (CC0-1.0)
+ 84 Quaternius Universal Animation Library 1 & 2 Standard clips (CC0-1.0) into 10
canonical categories with full English & Russian metadata, search tags, and zero-clip
`oakhaven_96` & `studio_64` skeleton sheets + `#FF00FF` NB3 ref2 pose cards.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any

from ..mannequins import build_archetype_actions
from ..specs import ARCHETYPES, MANNEQUIN_PERSPECTIVES
from .cmu_mocap import CMU_CATEGORIES
from .glb_retarget import GlbAnimationReader, export_retargeted_action
from .landmark_retarget import PHOTO_CATEGORIES

# ==============================================================================
# 10 Core CC0/IK Categories + Unified 23-Category Taxonomy (EN + RU)
# ==============================================================================

CANONICAL_CATEGORIES: list[dict[str, str]] = [
    {"id": "everyday", "emoji": "🌿", "group": "core_cc0", "enLabel": "Everyday Life & Idle", "ruLabel": "Быт и ожидание"},
    {"id": "sit_rest", "emoji": "🪑", "group": "core_cc0", "enLabel": "Sit, Lie & Rest", "ruLabel": "Сидение, сон и отдых"},
    {"id": "melee", "emoji": "⚔️", "group": "core_cc0", "enLabel": "Melee Combat & Weapons", "ruLabel": "Ближний бой и оружие"},
    {"id": "ranged_magic", "emoji": "🏹", "group": "core_cc0", "enLabel": "Ranged & Magic", "ruLabel": "Дальний бой и магия"},
    {"id": "farming_craft", "emoji": "🔨", "group": "core_cc0", "enLabel": "Farming, Tools & Crafting", "ruLabel": "Ферма, ремесло и инструменты"},
    {"id": "fishing", "emoji": "🎣", "group": "core_cc0", "enLabel": "Fishing & Water", "ruLabel": "Рыбалка и плавание"},
    {"id": "traversal", "emoji": "🏃", "group": "core_cc0", "enLabel": "Movement, Stealth & Acrobatics", "ruLabel": "Движение, скрытность и паркур"},
    {"id": "social_dance", "emoji": "💃", "group": "core_cc0", "enLabel": "Social, Emotes & Dance", "ruLabel": "Эмоции, общение и танцы"},
    {"id": "reactions", "emoji": "💥", "group": "core_cc0", "enLabel": "Hit, Hurt & Death", "ruLabel": "Урон, реакции и падение"},
    {"id": "special", "emoji": "💀", "group": "core_cc0", "enLabel": "Undead, Monsters & Special", "ruLabel": "Нежить, монстры и особое"},
]

ALL_CATEGORIES: list[dict[str, str]] = [
    *CANONICAL_CATEGORIES,
    *PHOTO_CATEGORIES,
    *CMU_CATEGORIES,
]

CATEGORY_EMOJI: dict[str, str] = {c["id"]: c["emoji"] for c in CANONICAL_CATEGORIES}
CATEGORY_DIRS_DEFAULT: dict[str, int] = {
    "everyday": 2,
    "sit_rest": 2,
    "melee": 4,
    "ranged_magic": 4,
    "farming_craft": 4,
    "fishing": 4,
    "traversal": 4,
    "social_dance": 2,
    "reactions": 2,
    "special": 4,
}

# ==============================================================================
# Official CC0-1.0 Source Pack Download Manifest (for `pcc fetch-cc0-packs`)
# ==============================================================================

_KAYKIT_BASE = (
    "https://raw.githubusercontent.com/GeorgeQLe/assets-kaykit-3d-characters/main/"
    "assets/kaykit/character-animations-1.1/Animations/gltf/Rig_Medium"
)
_QUATERNIUS_BASE = (
    "https://raw.githubusercontent.com/NafisRayan/Animate-Rigged-Humanoid-No-Blender/main"
)

CC0_PACK_DOWNLOADS: list[tuple[str, str]] = [
    ("kaykit/Med_CombatMelee.glb", f"{_KAYKIT_BASE}/Rig_Medium_CombatMelee.glb"),
    ("kaykit/Med_CombatRanged.glb", f"{_KAYKIT_BASE}/Rig_Medium_CombatRanged.glb"),
    ("kaykit/Med_General.glb", f"{_KAYKIT_BASE}/Rig_Medium_General.glb"),
    ("kaykit/Med_MovementAdvanced.glb", f"{_KAYKIT_BASE}/Rig_Medium_MovementAdvanced.glb"),
    ("kaykit/Med_MovementBasic.glb", f"{_KAYKIT_BASE}/Rig_Medium_MovementBasic.glb"),
    ("kaykit/Med_Simulation.glb", f"{_KAYKIT_BASE}/Rig_Medium_Simulation.glb"),
    ("kaykit/Med_Special.glb", f"{_KAYKIT_BASE}/Rig_Medium_Special.glb"),
    ("kaykit/Med_Tools.glb", f"{_KAYKIT_BASE}/Rig_Medium_Tools.glb"),
    (
        "kaykit/LICENSE",
        "https://raw.githubusercontent.com/GeorgeQLe/assets-kaykit-3d-characters/main/LICENSES/KayKit-CC0-License.txt",
    ),
    (
        "quaternius/UAL1_Standard.glb",
        f"{_QUATERNIUS_BASE}/Universal%20Animation%20Library%5BStandard%5D/"
        "Universal%20Animation%20Library%5BStandard%5D/Unreal-Godot/UAL1_Standard.glb",
    ),
    (
        "quaternius/UAL2_Standard.glb",
        f"{_QUATERNIUS_BASE}/Universal%20Animation%20Library%202%5BStandard%5D/"
        "Universal%20Animation%20Library%202%5BStandard%5D/Unreal-Godot/UAL2_Standard.glb",
    ),
]


def fetch_cc0_packs(dest_dir: str | Path = "/tmp/pcc_anim_sources", *, force: bool = False, verbose: bool = True) -> dict[str, Any]:
    """Downloads all 10 CC0-1.0 KayKit + Quaternius GLB source packs to `dest_dir`."""
    dest = Path(dest_dir)
    downloaded: list[str] = []
    skipped: list[str] = []
    for rel, url in CC0_PACK_DOWNLOADS:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size > 100 and not force:
            skipped.append(str(target))
            continue
        if verbose:
            print(f"[FETCH] {rel} <- {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "pixel-character-craft/2.2"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            target.write_bytes(resp.read())
        downloaded.append(str(target))
    return {"dest": str(dest), "downloaded": downloaded, "skipped": skipped}


# ==============================================================================
# Built-in 17 IK Actions — Canonical 10-Category & Bilingual Enrichment
# ==============================================================================

BUILTIN_ACTION_META: dict[str, dict[str, Any]] = {
    "uni_sleep_bed": {
        "cat": "sit_rest", "ruLabel": "Сон в кровати (дыхание)",
        "tags": ["sleep", "bed", "rest", "breathing", "lie", "сон", "кровать", "отдых", "лежать"],
        "defaultDurations": [0.36, 0.34, 0.36, 0.34],
    },
    "uni_nap_desk": {
        "cat": "sit_rest", "ruLabel": "Дрёма за столом",
        "tags": ["nap", "desk", "sleep", "sit", "rest", "дрёма", "стол", "сон", "сидеть"],
        "defaultDurations": [0.34, 0.32, 0.34, 0.32],
    },
    "uni_chat": {
        "cat": "social_dance", "ruLabel": "Обычный разговор",
        "tags": ["chat", "talk", "conversation", "social", "npc", "разговор", "беседа", "общение"],
        "defaultDurations": [0.22, 0.22, 0.22, 0.22],
    },
    "uni_argue": {
        "cat": "social_dance", "ruLabel": "Горячий спор",
        "tags": ["argue", "angry", "debate", "social", "emote", "спор", "ссора", "злость"],
        "defaultDurations": [0.16, 0.16, 0.18, 0.16],
    },
    "uni_happy": {
        "cat": "social_dance", "ruLabel": "Радостный прыжок и восторг",
        "tags": ["happy", "cheer", "jump", "joy", "celebrate", "радость", "прыжок", "восторг"],
        "defaultDurations": [0.14, 0.18, 0.14, 0.18],
    },
    "uni_toast_tea": {
        "cat": "everyday", "ruLabel": "Чайный тост за столом",
        "tags": ["tea", "toast", "drink", "cup", "sit", "tavern", "чай", "тост", "кружка", "пить"],
        "defaultDurations": [0.24, 0.24, 0.28, 0.22],
    },
    "uni_eat_bowl": {
        "cat": "everyday", "ruLabel": "Еда из миски за столом",
        "tags": ["eat", "bowl", "food", "meal", "sit", "tavern", "еда", "миска", "обед", "есть"],
        "defaultDurations": [0.22, 0.20, 0.24, 0.22],
    },
    "uni_snack": {
        "cat": "everyday", "ruLabel": "Перекус на ходу",
        "tags": ["snack", "eat", "food", "standing", "перекус", "еда", "есть"],
        "defaultDurations": [0.22, 0.22, 0.24, 0.22],
    },
    "uni_surprised": {
        "cat": "social_dance", "ruLabel": "Удивление и испуг",
        "tags": ["surprised", "shock", "startle", "emote", "удивление", "испуг", "шок"],
        "defaultDurations": [0.14, 0.14, 0.24, 0.18],
    },
    "uni_sad_sigh": {
        "cat": "social_dance", "ruLabel": "Грустный вздох",
        "tags": ["sad", "sigh", "upset", "emote", "грусть", "вздох", "печаль"],
        "defaultDurations": [0.24, 0.26, 0.30, 0.24],
    },
    "uni_bow_greet": {
        "cat": "social_dance", "ruLabel": "Почтительный поклон",
        "tags": ["bow", "greet", "salute", "polite", "npc", "поклон", "приветствие", "уважение"],
        "defaultDurations": [0.18, 0.20, 0.28, 0.20],
    },
    "uni_wave_beckon": {
        "cat": "social_dance", "ruLabel": "Приветственный взмах рукой",
        "tags": ["wave", "beckon", "hello", "greet", "помахать", "привет", "позвать"],
        "defaultDurations": [0.16, 0.16, 0.16, 0.16],
    },
    "uni_stretch_yawn": {
        "cat": "everyday", "ruLabel": "Потягивание и зевота",
        "tags": ["stretch", "yawn", "morning", "idle", "потягивание", "зевота", "утро"],
        "defaultDurations": [0.24, 0.28, 0.30, 0.24],
    },
    "uni_clap_cheer": {
        "cat": "social_dance", "ruLabel": "Аплодисменты и одобрение",
        "tags": ["clap", "applaud", "cheer", "crowd", "аплодисменты", "хлопать", "браво"],
        "defaultDurations": [0.15, 0.15, 0.15, 0.15],
    },
    "rpg_sit_chair": {
        "cat": "sit_rest", "ruLabel": "Отдых на стуле (дыхание)",
        "tags": ["sit", "chair", "rest", "idle", "tavern", "стул", "сидеть", "отдых"],
        "defaultDurations": [0.36, 0.32, 0.36, 0.32],
    },
    "rpg_forge_hammer": {
        "cat": "farming_craft", "ruLabel": "Ковка молотом у наковальни",
        "tags": ["forge", "hammer", "blacksmith", "craft", "smith", "ковка", "кузнец", "молот"],
        "defaultDurations": [0.16, 0.18, 0.12, 0.18],
    },
    "rpg_write_alchemy": {
        "cat": "farming_craft", "ruLabel": "Письмо пером и алхимия",
        "tags": ["write", "alchemy", "scholar", "quill", "vial", "craft", "алхимия", "учёный", "перо", "зелье"],
        "defaultDurations": [0.22, 0.22, 0.26, 0.22],
    },
}

# ==============================================================================
# Curated KayKit (130) & Quaternius UAL1/UAL2 (84) Clip Metadata Tables
# Format: clip_key -> (cat, enLabel, ruLabel, emoji, propScope, heightMode, extra_tags)
# ==============================================================================

_CC0_CURATED: dict[str, tuple[str, str, str, str, str, str, list[str]]] = {
    # --- KayKit: Med_CombatMelee (21) ---
    "Melee_1H_Attack_Chop": ("melee", "1H Overhead Chop", "Удар сверху (одноручное)", "⚔️", "handheld", "stand", ["sword", "axe", "1h", "chop", "меч", "топор", "удар"]),
    "Melee_1H_Attack_Jump_Chop": ("melee", "1H Jump Chop", "Удар в прыжке (одноручное)", "⚔️", "handheld", "air", ["jump", "chop", "1h", "прыжок", "удар", "меч"]),
    "Melee_1H_Attack_Slice_Diagonal": ("melee", "1H Diagonal Slice", "Диагональный взмах (одноручное)", "⚔️", "handheld", "stand", ["slice", "slash", "diagonal", "sword", "взмах", "рубящий", "меч"]),
    "Melee_1H_Attack_Slice_Horizontal": ("melee", "1H Horizontal Slice", "Горизонтальный взмах (одноручное)", "⚔️", "handheld", "stand", ["slice", "slash", "horizontal", "взмах", "меч"]),
    "Melee_1H_Attack_Stab": ("melee", "1H Thrust Stab", "Колющий выпад (одноручное)", "🗡️", "handheld", "stand", ["stab", "thrust", "dagger", "sword", "выпад", "укол", "кинжал"]),
    "Melee_2H_Attack_Chop": ("melee", "2H Heavy Overhead Chop", "Тяжёлый удар сверху (двуручное)", "🪓", "handheld", "stand", ["2h", "greatsword", "axe", "heavy", "двуручный", "тяжёлый", "удар"]),
    "Melee_2H_Attack_Slice": ("melee", "2H Sweeping Slice", "Широкий взмах (двуручное)", "⚔️", "handheld", "stand", ["2h", "sweep", "slice", "двуручный", "взмах"]),
    "Melee_2H_Attack_Spin": ("melee", "2H Spin Slash", "Вихревой удар (двуручное)", "🌀", "handheld", "stand", ["2h", "spin", "whirlwind", "вихрь", "круговой", "удар"]),
    "Melee_2H_Attack_Spinning": ("melee", "2H Whirlwind Spin Loop", "Круговая атака вихрем", "🌀", "handheld", "stand", ["2h", "spinning", "whirlwind", "loop", "вихрь", "вращение"]),
    "Melee_2H_Attack_Stab": ("melee", "2H Spear Thrust", "Двуручный колющий выпад", "🔱", "handheld", "stand", ["2h", "spear", "stab", "thrust", "копьё", "выпад"]),
    "Melee_2H_Idle": ("melee", "2H Combat Stance Idle", "Боевая стойка (двуручное)", "⚔️", "handheld", "stand", ["2h", "idle", "stance", "стойка", "двуручный"]),
    "Melee_Block": ("melee", "Shield Block Raise", "Поднятие щита в блок", "🛡️", "handheld", "stand", ["block", "shield", "guard", "щит", "блок", "защита"]),
    "Melee_Block_Attack": ("melee", "Shield Bash Counter", "Контрудар щитом", "🛡️", "handheld", "stand", ["shield", "bash", "counter", "удар щитом", "контратака"]),
    "Melee_Block_Hit": ("melee", "Shield Block Impact", "Отдача при блоке щитом", "🛡️", "handheld", "stand", ["shield", "block", "impact", "блок", "отдача", "щит"]),
    "Melee_Blocking": ("melee", "Holding Shield Guard", "Удержание блока щитом", "🛡️", "handheld", "stand", ["blocking", "shield", "guard", "loop", "защита", "щит"]),
    "Melee_Dualwield_Attack_Chop": ("melee", "Dual-Wield Cross Chop", "Двойной рубящий удар", "⚔️", "handheld", "stand", ["dual", "chop", "rogue", "парные", "клинки", "удар"]),
    "Melee_Dualwield_Attack_Slice": ("melee", "Dual-Wield Twin Slice", "Двойной режущий взмах", "⚔️", "handheld", "stand", ["dual", "slice", "rogue", "парные", "взмах"]),
    "Melee_Dualwield_Attack_Stab": ("melee", "Dual-Wield Twin Stab", "Двойной колющий выпад", "🗡️", "handheld", "stand", ["dual", "stab", "dagger", "парные", "кинжалы", "укол"]),
    "Melee_Unarmed_Attack_Kick": ("melee", "Unarmed Front Kick", "Удар ногой в ближнем бою", "🦵", "none", "stand", ["kick", "unarmed", "martial", "пинок", "удар ногой", "рукопашный"]),
    "Melee_Unarmed_Attack_Punch_A": ("melee", "Unarmed Straight Punch", "Прямой удар кулаком", "🥊", "none", "stand", ["punch", "fist", "unarmed", "удар кулаком", "рукопашный"]),
    "Melee_Unarmed_Idle": ("melee", "Unarmed Boxing Stance", "Рукопашная боевая стойка", "🥊", "none", "stand", ["boxing", "unarmed", "idle", "стойка", "бокс"]),

    # --- KayKit: Med_CombatRanged (19) ---
    "Ranged_1H_Aiming": ("ranged_magic", "1H Ranged Aiming", "Прицеливание (одноручное)", "🎯", "handheld", "stand", ["aim", "pistol", "crossbow", "1h", "прицел", "пистолет"]),
    "Ranged_1H_Reload": ("ranged_magic", "1H Ranged Reload", "Перезарядка (одноручное)", "🔄", "handheld", "stand", ["reload", "pistol", "1h", "перезарядка"]),
    "Ranged_1H_Shoot": ("ranged_magic", "1H Ranged Single Shot", "Выстрел (одноручное)", "🔫", "handheld", "stand", ["shoot", "fire", "pistol", "выстрел", "пистолет"]),
    "Ranged_1H_Shooting": ("ranged_magic", "1H Rapid Fire Loop", "Стрельба очередью (1H)", "🔫", "handheld", "stand", ["shooting", "rapid", "1h", "стрельба"]),
    "Ranged_2H_Aiming": ("ranged_magic", "2H Rifle/Crossbow Aim", "Прицеливание из арбалета/ружья", "🎯", "handheld", "stand", ["aim", "rifle", "crossbow", "2h", "арбалет", "ружьё", "прицел"]),
    "Ranged_2H_Reload": ("ranged_magic", "2H Rifle/Crossbow Reload", "Перезарядка арбалета/ружья", "🔄", "handheld", "stand", ["reload", "rifle", "crossbow", "2h", "перезарядка", "арбалет"]),
    "Ranged_2H_Shoot": ("ranged_magic", "2H Rifle/Crossbow Shot", "Выстрел из арбалета/ружья", "💥", "handheld", "stand", ["shoot", "rifle", "crossbow", "2h", "выстрел", "арбалет"]),
    "Ranged_2H_Shooting": ("ranged_magic", "2H Continuous Fire", "Непрерывная стрельба (2H)", "💥", "handheld", "stand", ["shooting", "rifle", "2h", "стрельба"]),
    "Ranged_Bow_Aiming_Idle": ("ranged_magic", "Bow Full-Draw Aim", "Удержание натянутого лука", "🏹", "handheld", "stand", ["bow", "aim", "archer", "лук", "лучник", "прицел"]),
    "Ranged_Bow_Draw": ("ranged_magic", "Bow Draw String", "Натягивание тетивы лука", "🏹", "handheld", "stand", ["bow", "draw", "archer", "лук", "натяжение", "тетива"]),
    "Ranged_Bow_Draw_Up": ("ranged_magic", "Bow Draw Upward", "Натягивание лука вверх", "🏹", "handheld", "stand", ["bow", "draw", "up", "volley", "лук", "вверх"]),
    "Ranged_Bow_Idle": ("ranged_magic", "Bow Ready Stance", "Стойка лучника с луком", "🏹", "handheld", "stand", ["bow", "idle", "archer", "лучник", "стойка"]),
    "Ranged_Bow_Release": ("ranged_magic", "Bow Arrow Release", "Выпуск стрелы из лука", "🏹", "handheld", "stand", ["bow", "release", "arrow", "shoot", "выстрел", "стрела", "лук"]),
    "Ranged_Bow_Release_Up": ("ranged_magic", "Bow Volley Release Up", "Выпуск стрелы навесом", "🏹", "handheld", "stand", ["bow", "release", "up", "volley", "залп", "стрела"]),
    "Ranged_Magic_Raise": ("ranged_magic", "Magic Staff Raise", "Поднятие посоха для чар", "🪄", "handheld", "stand", ["magic", "staff", "raise", "mage", "магия", "посох", "маг"]),
    "Ranged_Magic_Shoot": ("ranged_magic", "Magic Bolt Cast", "Выпуск магического заряда", "✨", "handheld", "stand", ["magic", "bolt", "cast", "spell", "заклинание", "магия", "заряд"]),
    "Ranged_Magic_Spellcasting": ("ranged_magic", "Arcane Spellcasting", "Сотворение заклинания", "🔮", "none", "stand", ["magic", "spell", "cast", "mage", "колдовство", "чары"]),
    "Ranged_Magic_Spellcasting_Long": ("ranged_magic", "Channeled Ritual Cast", "Длительное чтение чар", "🔮", "none", "stand", ["magic", "ritual", "channel", "ритуал", "чары", "маг"]),
    "Ranged_Magic_Summon": ("ranged_magic", "Arcane Summoning", "Призыв магией", "🌟", "none", "stand", ["magic", "summon", "ritual", "призыв", "магия"]),

    # --- KayKit: Med_General (14) ---
    "Death_A": ("reactions", "Collapse Death Forward", "Падение и гибель (вариант A)", "💀", "none", "lie", ["death", "fall", "die", "ko", "смерть", "падение", "нокаут"]),
    "Death_A_Pose": ("reactions", "Fallen Body Pose A", "Лежащее тело (поза A)", "💀", "none", "lie", ["death", "pose", "fallen", "лежащий", "тело"]),
    "Death_B": ("reactions", "Collapse Death Backward", "Падение на спину (вариант B)", "💀", "none", "lie", ["death", "fall", "back", "смерть", "падение"]),
    "Death_B_Pose": ("reactions", "Fallen Body Pose B", "Лежащее тело (поза B)", "💀", "none", "lie", ["death", "pose", "fallen", "лежащий", "тело"]),
    "Hit_A": ("reactions", "Light Hit Flinch", "Лёгкое вздрагивание от удара", "💢", "none", "stand", ["hit", "hurt", "damage", "flinch", "урон", "попадание"]),
    "Hit_B": ("reactions", "Heavy Hit Stagger", "Сильное пошатывание от удара", "💥", "none", "stand", ["hit", "hurt", "stagger", "heavy", "урон", "отдача"]),
    "Idle_A": ("everyday", "Relaxed Idle Stance A", "Спокойное ожидание A", "🧍", "none", "stand", ["idle", "stand", "breath", "ожидание", "стоять"]),
    "Idle_B": ("everyday", "Alert Idle Stance B", "Внимательное ожидание B", "🧍", "none", "stand", ["idle", "look", "stand", "ожидание", "осмотр"]),
    "Interact": ("everyday", "Interact & Activate", "Взаимодействие с объектом", "🖐️", "none", "stand", ["interact", "activate", "switch", "взаимодействие", "нажать"]),
    "PickUp": ("everyday", "Pick Up From Ground", "Подбор предмета с земли", "📦", "none", "crouch", ["pickup", "loot", "grab", "подобрать", "лут", "взять"]),
    "Spawn_Air": ("special", "Drop-In Air Spawn", "Появление падением с воздуха", "✨", "none", "air", ["spawn", "appear", "air", "появление", "десант"]),
    "Spawn_Ground": ("special", "Pop-In Ground Spawn", "Появление из-под земли", "✨", "none", "stand", ["spawn", "appear", "ground", "появление", "выход"]),
    "Throw": ("ranged_magic", "Underhand Item Throw", "Бросок предмета/зелья", "💣", "handheld", "stand", ["throw", "toss", "bomb", "potion", "бросок", "бомба"]),
    "Use_Item": ("everyday", "Use / Drink Item", "Использование предмета", "🧪", "handheld", "stand", ["use", "item", "potion", "consume", "предмет", "зелье"]),

    # --- KayKit: Med_MovementAdvanced (12) ---
    "Crawling": ("traversal", "Low Crawl Loop", "Ползание по-пластунски", "🦎", "none", "lie", ["crawl", "prone", "stealth", "ползти", "скрытность"]),
    "Crouching": ("traversal", "Crouch Walk Loop", "Ходьба в приседе", "🥷", "none", "crouch", ["crouch", "stealth", "low", "присед", "красться"]),
    "Dodge_Backward": ("traversal", "Backstep Dodge", "Уклонение отскоком назад", "💨", "none", "stand", ["dodge", "evade", "back", "уклонение", "отскок"]),
    "Dodge_Forward": ("traversal", "Forward Dash Dodge", "Рывок-уклонение вперёд", "💨", "none", "stand", ["dodge", "dash", "forward", "рывок", "уклонение"]),
    "Dodge_Left": ("traversal", "Sidestep Dodge Left", "Уклонение шагом влево", "💨", "none", "stand", ["dodge", "strafe", "left", "уклонение", "влево"]),
    "Dodge_Right": ("traversal", "Sidestep Dodge Right", "Уклонение шагом вправо", "💨", "none", "stand", ["dodge", "strafe", "right", "уклонение", "вправо"]),
    "Running_HoldingBow": ("traversal", "Run Holding Bow", "Бег с луком в руках", "🏹", "handheld", "stand", ["run", "bow", "archer", "бег", "лук"]),
    "Running_HoldingRifle": ("traversal", "Run Holding Crossbow/Rifle", "Бег с арбалетом/ружьём", "🏃", "handheld", "stand", ["run", "rifle", "crossbow", "бег", "ружьё"]),
    "Running_Strafe_Left": ("traversal", "Strafe Run Left", "Бег боком влево", "🏃", "none", "stand", ["run", "strafe", "left", "бег", "стрейф"]),
    "Running_Strafe_Right": ("traversal", "Strafe Run Right", "Бег боком вправо", "🏃", "none", "stand", ["run", "strafe", "right", "бег", "стрейф"]),
    "Sneaking": ("traversal", "Tiptoe Sneak Loop", "Крадущаяся походка", "🥷", "none", "crouch", ["sneak", "stealth", "tiptoe", "красться", "стелс"]),
    "Walking_Backwards": ("traversal", "Walk Backwards Loop", "Отступление шагом назад", "🚶", "none", "stand", ["walk", "backwards", "retreat", "ходьба назад", "отступление"]),

    # --- KayKit: Med_MovementBasic (10) ---
    "Jump_Full_Long": ("traversal", "Long Leap Jump", "Длинный прыжок с разбега", "🦘", "none", "air", ["jump", "leap", "air", "прыжок", "полёт"]),
    "Jump_Full_Short": ("traversal", "Short Hop Jump", "Короткий прыжок на месте", "🦘", "none", "air", ["jump", "hop", "прыжок", "подскок"]),
    "Jump_Idle": ("traversal", "Mid-Air Fall Loop", "Парение в воздухе", "🪂", "none", "air", ["jump", "fall", "air", "loop", "падение", "воздух"]),
    "Jump_Land": ("traversal", "Jump Landing Recovery", "Приземление после прыжка", "👟", "none", "crouch", ["jump", "land", "приземление"]),
    "Jump_Start": ("traversal", "Jump Takeoff Launch", "Толчок в прыжок", "🦘", "none", "air", ["jump", "start", "takeoff", "толчок", "прыжок"]),
    "Running_A": ("traversal", "Heroic Run Cycle A", "Бодрый бег (вариант A)", "🏃", "none", "stand", ["run", "sprint", "бег"]),
    "Running_B": ("traversal", "Fast Sprint Cycle B", "Быстрый спринт (вариант B)", "🏃", "none", "stand", ["run", "fast", "sprint", "быстрый бег"]),
    "Walking_A": ("traversal", "Casual Walk Cycle A", "Спокойная ходьба A", "🚶", "none", "stand", ["walk", "casual", "ходьба"]),
    "Walking_B": ("traversal", "Brisk Walk Cycle B", "Уверенная ходьба B", "🚶", "none", "stand", ["walk", "brisk", "ходьба"]),
    "Walking_C": ("traversal", "Heavy Carry Walk C", "Тяжёлая походка C", "🚶", "none", "stand", ["walk", "heavy", "походка"]),

    # --- KayKit: Med_Simulation (13) ---
    "Cheering": ("social_dance", "Victory Cheering Loop", "Ликование и ура!", "🎉", "none", "stand", ["cheer", "victory", "celebrate", "ура", "победа", "радость"]),
    "Lie_Down": ("sit_rest", "Lie Down on Ground", "Ложится на землю/кровать", "🛏️", "none", "lie", ["lie", "down", "sleep", "лечь", "отдых"]),
    "Lie_Idle": ("sit_rest", "Lying Flat Rest Idle", "Отдых лёжа на спине", "🛏️", "none", "lie", ["lie", "idle", "rest", "sleep", "лежать", "отдых"]),
    "Lie_StandUp": ("sit_rest", "Get Up From Lying", "Подъём из положения лёжа", "🌅", "none", "stand", ["lie", "standup", "wake", "встать", "подъём"]),
    "Push_Ups": ("sit_rest", "Push-Ups Workout Loop", "Отжимания от пола", "💪", "none", "lie", ["pushups", "workout", "exercise", "отжимания", "тренировка"]),
    "Sit_Chair_Down": ("sit_rest", "Sit Down on Chair", "Садится на стул", "🪑", "none", "sit", ["sit", "chair", "down", "сесть", "стул"]),
    "Sit_Chair_Idle": ("sit_rest", "Sitting on Chair Idle", "Сидение на стуле", "🪑", "none", "sit", ["sit", "chair", "idle", "сидеть", "стул"]),
    "Sit_Chair_StandUp": ("sit_rest", "Stand Up From Chair", "Встаёт со стула", "🪑", "none", "stand", ["sit", "chair", "standup", "встать", "стул"]),
    "Sit_Floor_Down": ("sit_rest", "Sit Down on Floor", "Садится на пол/траву", "🧘", "none", "sit", ["sit", "floor", "camp", "сесть на пол", "привал"]),
    "Sit_Floor_Idle": ("sit_rest", "Sitting on Floor Idle", "Сидение на полу у костра", "🧘", "none", "sit", ["sit", "floor", "campfire", "сидеть на полу", "костёр"]),
    "Sit_Floor_StandUp": ("sit_rest", "Stand Up From Floor", "Подъём с пола", "🧘", "none", "stand", ["sit", "floor", "standup", "встать с пола"]),
    "Sit_Ups": ("sit_rest", "Sit-Ups Workout Loop", "Качание пресса", "💪", "none", "lie", ["situps", "workout", "exercise", "пресс", "тренировка"]),
    "Waving": ("social_dance", "Friendly Waving Loop", "Дружелюбное махание рукой", "👋", "none", "stand", ["wave", "hello", "greet", "привет", "махать"]),

    # --- KayKit: Med_Special (13) ---
    "Skeletons_Awaken_Floor": ("special", "Skeleton Awaken (Floor)", "Пробуждение скелета с пола", "💀", "none", "stand", ["skeleton", "undead", "awaken", "скелет", "пробуждение", "нежить"]),
    "Skeletons_Awaken_Floor_Long": ("special", "Skeleton Slow Reassemble", "Медленная сборка скелета", "💀", "none", "stand", ["skeleton", "undead", "reassemble", "скелет", "сборка"]),
    "Skeletons_Awaken_Standing": ("special", "Skeleton Stand Awaken", "Оживание стоящего скелета", "💀", "none", "stand", ["skeleton", "undead", "awaken", "скелет", "оживание"]),
    "Skeletons_Death": ("special", "Skeleton Crumble Collapse", "Рассыпание скелета", "🦴", "none", "lie", ["skeleton", "death", "crumble", "скелет", "распад"]),
    "Skeletons_Death_Pose": ("special", "Skeleton Fallen Pile Pose", "Груда костей (поза)", "🦴", "none", "lie", ["skeleton", "pose", "bones", "кости", "скелет"]),
    "Skeletons_Death_Resurrect": ("special", "Skeleton Necro Resurrect", "Воскрешение скелета", "🔮", "none", "stand", ["skeleton", "resurrect", "necro", "воскрешение", "некромантия"]),
    "Skeletons_Idle": ("special", "Skeleton Creepy Idle", "Жуткая стойка скелета", "💀", "none", "stand", ["skeleton", "idle", "undead", "скелет", "ожидание"]),
    "Skeletons_Inactive_Floor_Pose": ("special", "Dormant Skeleton (Floor)", "Спящий скелет на полу", "🦴", "none", "lie", ["skeleton", "inactive", "dormant", "скелет", "неактивный"]),
    "Skeletons_Inactive_Standing_Pose": ("special", "Dormant Skeleton (Standing)", "Застывший скелет стоя", "💀", "none", "stand", ["skeleton", "inactive", "statue", "скелет", "статуя"]),
    "Skeletons_Spawn_Ground": ("special", "Skeleton Rise From Grave", "Выход нежити из могилы", "🪦", "none", "stand", ["skeleton", "spawn", "grave", "могила", "восстание"]),
    "Skeletons_Taunt": ("special", "Monster Taunt Roar", "Насмешка / рёв монстра", "👹", "none", "stand", ["skeleton", "taunt", "roar", "насмешка", "рёв"]),
    "Skeletons_Taunt_Longer": ("special", "Extended Monster Taunt", "Долгая насмешка монстра", "👹", "none", "stand", ["skeleton", "taunt", "mock", "провокация", "монстр"]),
    "Skeletons_Walking": ("special", "Skeleton Shambling Walk", "Ковыляющая походка скелета", "💀", "none", "stand", ["skeleton", "walk", "shamble", "скелет", "ходьба"]),

    # --- KayKit: Med_Tools (28) ---
    "Chop": ("farming_craft", "Wood Axe Single Chop", "Одиночный удар топором", "🪓", "handheld", "stand", ["chop", "axe", "wood", "топор", "рубка", "дрова"]),
    "Chopping": ("farming_craft", "Woodcutting Chop Loop", "Рубка дерева (цикл)", "🪓", "handheld", "stand", ["chopping", "lumber", "woodcut", "лесоруб", "рубка"]),
    "Dig": ("farming_craft", "Shovel Single Dig", "Одиночный коп лопатой", "⛏️", "handheld", "stand", ["dig", "shovel", "farm", "лопата", "копать"]),
    "Digging": ("farming_craft", "Shovel Digging Loop", "Копание земли (цикл)", "⛏️", "handheld", "stand", ["digging", "shovel", "garden", "копка", "лопата", "огород"]),
    "Fishing_Bite": ("fishing", "Fishing Rod Bite Alert", "Поклёвка на удочку!", "🎣", "handheld", "stand", ["fishing", "bite", "rod", "рыбалка", "поклёвка"]),
    "Fishing_Cast": ("fishing", "Fishing Rod Cast", "Заброс удочки в воду", "🎣", "handheld", "stand", ["fishing", "cast", "rod", "заброс", "удочка"]),
    "Fishing_Catch": ("fishing", "Fishing Big Catch Pull", "Вытягивание улова!", "🐟", "handheld", "stand", ["fishing", "catch", "fish", "улов", "рыба"]),
    "Fishing_Idle": ("fishing", "Fishing Waiting Idle", "Ожидание клёва с удочкой", "🎣", "handheld", "stand", ["fishing", "idle", "wait", "рыбалка", "ожидание"]),
    "Fishing_Reeling": ("fishing", "Fishing Reeling In Loop", "Подмотка лески (цикл)", "🎣", "handheld", "stand", ["fishing", "reel", "pull", "вываживание", "рыбалка"]),
    "Fishing_Struggling": ("fishing", "Fishing Struggle Pull", "Борьба с крупной рыбой", "🎣", "handheld", "stand", ["fishing", "struggle", "pull", "борьба", "рыбалка"]),
    "Fishing_Tug": ("fishing", "Fishing Rod Hook Tug", "Подсечка удочкой", "🎣", "handheld", "stand", ["fishing", "tug", "hook", "подсечка", "удочка"]),
    "Hammer": ("farming_craft", "Craft Hammer Single Tap", "Одиночный удар молотком", "🔨", "handheld", "stand", ["hammer", "build", "craft", "молоток", "стройка"]),
    "Hammering": ("farming_craft", "Carpentry Hammering Loop", "Забивание молотком (цикл)", "🔨", "handheld", "stand", ["hammering", "carpenter", "craft", "плотник", "молоток"]),
    "Holding_A": ("farming_craft", "Holding Light Crate A", "Удержание предмета A", "📦", "handheld", "stand", ["hold", "carry", "box", "держать", "ящик"]),
    "Holding_B": ("farming_craft", "Holding Two-Hand Load B", "Удержание груза двумя руками B", "📦", "handheld", "stand", ["hold", "carry", "heavy", "нести", "груз"]),
    "Holding_C": ("farming_craft", "Holding Shoulder Load C", "Удержание инструмента C", "🧰", "handheld", "stand", ["hold", "tool", "держать", "инструмент"]),
    "Lockpick": ("farming_craft", "Lockpick Single Attempt", "Попытка взлома замка", "🗝️", "handheld", "crouch", ["lockpick", "rogue", "chest", "отмычка", "взлом"]),
    "Lockpicking": ("farming_craft", "Lockpicking Loop", "Взлом замка отмычкой", "🗝️", "handheld", "crouch", ["lockpicking", "thief", "chest", "отмычка", "сундук"]),
    "Pickaxe": ("farming_craft", "Mining Pickaxe Strike", "Одиночный удар киркой", "⛏️", "handheld", "stand", ["pickaxe", "mine", "ore", "кирка", "шахта"]),
    "Pickaxing": ("farming_craft", "Mining Pickaxe Loop", "Добыча руды киркой (цикл)", "⛏️", "handheld", "stand", ["pickaxing", "mining", "ore", "добыча", "кирка", "руда"]),
    "Saw": ("farming_craft", "Handsaw Single Stroke", "Одиночный распил пилой", "🪚", "handheld", "stand", ["saw", "wood", "carpenter", "пила", "пилить"]),
    "Sawing": ("farming_craft", "Carpentry Sawing Loop", "Распил доски пилой (цикл)", "🪚", "handheld", "stand", ["sawing", "carpenter", "wood", "пила", "столяр"]),
    "Work_A": ("farming_craft", "Workbench Tinker A", "Работа за верстаком A", "🔧", "none", "stand", ["work", "craft", "bench", "верстак", "ремесло"]),
    "Work_B": ("farming_craft", "Alchemy/Cooking Stir B", "Помешивание / готовка B", "🍲", "none", "stand", ["work", "cook", "stir", "готовка", "ремесло"]),
    "Work_C": ("farming_craft", "Fine Crafting Detail C", "Тонкая ручная работа C", "🪡", "none", "stand", ["work", "tailor", "craft", "шитье", "мастер"]),
    "Working_A": ("farming_craft", "Workbench Crafting Loop A", "Непрерывный крафт A", "🔧", "none", "stand", ["working", "craft", "bench", "верстак", "крафт"]),
    "Working_B": ("farming_craft", "Cooking / Mixing Loop B", "Готовка и смешивание B", "🍲", "none", "stand", ["working", "cook", "alchemy", "готовка", "алхимия"]),
    "Working_C": ("farming_craft", "Detailed Crafting Loop C", "Детальное ремесло C", "🪡", "none", "stand", ["working", "tailor", "craft", "ремесло", "мастерская"]),

    # --- Quaternius: UAL1_Standard (42) ---
    "Crouch_Fwd_Loop": ("traversal", "Crouch Walk Forward", "Крадущаяся ходьба вперёд", "🥷", "none", "crouch", ["crouch", "walk", "stealth", "присед", "красться"]),
    "Crouch_Idle_Loop": ("traversal", "Crouch Stealth Idle", "Ожидание в приседе", "🥷", "none", "crouch", ["crouch", "idle", "stealth", "присед", "засада"]),
    "Dance_Loop": ("social_dance", "Groovy Tavern Dance", "Зажигательный танец", "💃", "none", "stand", ["dance", "party", "tavern", "music", "танец", "танцевать", "таверна"]),
    "Death01": ("reactions", "Dramatic Collapse Death", "Драматичное падение (смерть)", "💀", "none", "lie", ["death", "die", "collapse", "смерть", "гибель"]),
    "Driving_Loop": ("everyday", "Driving / Steering Cart", "Управление повозкой/рулём", "🛞", "none", "sit", ["drive", "steer", "cart", "mount", "повозка", "руль", "ехать"]),
    "Fixing_Kneeling": ("farming_craft", "Kneeling Repair & Fix", "Починка на коленях", "🔧", "none", "crouch", ["fix", "repair", "kneel", "craft", "ремонт", "починка", "колени"]),
    "Hit_Chest": ("reactions", "Chest Impact Recoil", "Удар в грудь (реакция)", "💥", "none", "stand", ["hit", "chest", "hurt", "удар в грудь", "урон"]),
    "Hit_Head": ("reactions", "Head Impact Recoil", "Удар в голову (реакция)", "💫", "none", "stand", ["hit", "head", "stun", "удар в голову", "оглушение"]),
    "Idle_Loop": ("everyday", "Natural Breathing Idle", "Естественное дыхание стоя", "🧍", "none", "stand", ["idle", "stand", "breath", "ожидание", "дыхание"]),
    "Idle_Talking_Loop": ("social_dance", "Animated Talking Loop", "Живая беседа с жестами", "💬", "none", "stand", ["talk", "chat", "npc", "разговор", "жесты"]),
    "Idle_Torch_Loop": ("everyday", "Holding Burning Torch", "Стойка с факелом", "🔥", "handheld", "stand", ["torch", "light", "dungeon", "idle", "факел", "свет", "подземелье"]),
    "PickUp_Table": ("everyday", "Pick Up From Table", "Взять предмет со стола", "🖐️", "none", "stand", ["pickup", "table", "grab", "стол", "взять"]),
    "Jog_Fwd_Loop": ("traversal", "Steady Jogging Loop", "Лёгкий бег трусцой", "🏃", "none", "stand", ["jog", "run", "трусца", "бег"]),
    "Jump_Loop": ("traversal", "Mid-Air Jump Loop", "Полёт в прыжке", "🪂", "none", "air", ["jump", "air", "loop", "полёт", "прыжок"]),
    "Pistol_Aim_Down": ("ranged_magic", "Pistol Aim Downward", "Прицел пистолета вниз", "🎯", "handheld", "stand", ["pistol", "aim", "down", "пистолет", "прицел"]),
    "Pistol_Aim_Neutral": ("ranged_magic", "Pistol Aim Straight", "Прямой прицел пистолета", "🎯", "handheld", "stand", ["pistol", "aim", "gun", "пистолет", "прицел"]),
    "Pistol_Aim_Up": ("ranged_magic", "Pistol Aim Upward", "Прицел пистолета вверх", "🎯", "handheld", "stand", ["pistol", "aim", "up", "пистолет", "прицел"]),
    "Pistol_Idle_Loop": ("ranged_magic", "Pistol Ready Stance", "Стойка с пистолетом", "🔫", "handheld", "stand", ["pistol", "idle", "gun", "пистолет", "стойка"]),
    "Pistol_Reload": ("ranged_magic", "Pistol Quick Reload", "Перезарядка пистолета", "🔄", "handheld", "stand", ["pistol", "reload", "перезарядка", "пистолет"]),
    "Pistol_Shoot": ("ranged_magic", "Pistol Recoil Shot", "Выстрел из пистолета", "🔫", "handheld", "stand", ["pistol", "shoot", "fire", "выстрел", "пистолет"]),
    "Punch_Cross": ("melee", "Right Cross Punch", "Мощный кросс правой", "🥊", "none", "stand", ["punch", "cross", "brawl", "кросс", "удар кулаком"]),
    "Punch_Jab": ("melee", "Quick Left Jab", "Быстрый джеб левой", "🥊", "none", "stand", ["punch", "jab", "brawl", "джеб", "удар"]),
    "Push_Loop": ("traversal", "Pushing Heavy Crate", "Толкание тяжёлого ящика", "📦", "none", "stand", ["push", "crate", "puzzle", "толкать", "ящик"]),
    "Roll": ("traversal", "Acrobatic Forward Roll", "Кувырок вперёд (перекат)", "🤸", "none", "crouch", ["roll", "dodge", "tumble", "parkour", "кувырок", "перекат"]),
    "Sitting_Enter": ("sit_rest", "Sit Down Smoothly", "Плавная посадка на стул", "🪑", "none", "sit", ["sit", "enter", "down", "сесть"]),
    "Sitting_Exit": ("sit_rest", "Stand Up From Seat", "Плавный подъём со стула", "🪑", "none", "stand", ["sit", "exit", "standup", "встать"]),
    "Sitting_Idle_Loop": ("sit_rest", "Relaxed Seated Idle", "Спокойное сидение", "🪑", "none", "sit", ["sit", "idle", "tavern", "сидеть", "таверна"]),
    "Sitting_Talking_Loop": ("sit_rest", "Seated Tavern Chat", "Беседа сидя за столом", "💬", "none", "sit", ["sit", "talk", "tavern", "беседа", "сидя"]),
    "Spell_Simple_Enter": ("ranged_magic", "Begin Spell Channel", "Начало сотворения чар", "✨", "none", "stand", ["spell", "magic", "enter", "заклинание", "начало"]),
    "Spell_Simple_Exit": ("ranged_magic", "Finish Spell Channel", "Завершение заклинания", "✨", "none", "stand", ["spell", "magic", "exit", "заклинание", "конец"]),
    "Spell_Simple_Idle_Loop": ("ranged_magic", "Holding Magic Charge", "Удержание магического заряда", "🔮", "none", "stand", ["spell", "magic", "idle", "заряд", "магия"]),
    "Spell_Simple_Shoot": ("ranged_magic", "Release Magic Blast", "Выброс заклинания вперёд", "⚡", "none", "stand", ["spell", "shoot", "blast", "выброс", "магия"]),
    "Sprint_Loop": ("traversal", "Full-Speed Sprint", "Стремительный спринт", "⚡", "none", "stand", ["sprint", "run", "fast", "спринт", "бег"]),
    "Swim_Fwd_Loop": ("fishing", "Swimming Forward Stroke", "Плавание вперёд кролем", "🏊", "none", "lie", ["swim", "water", "stroke", "плавание", "вода", "плыть"]),
    "Swim_Idle_Loop": ("fishing", "Treading Water Idle", "Удержание на воде", "🌊", "none", "lie", ["swim", "water", "tread", "вода", "плавать"]),
    "Sword_Attack": ("melee", "Classic Sword Slash", "Классический удар мечом", "⚔️", "handheld", "stand", ["sword", "attack", "slash", "меч", "атака"]),
    "Sword_Idle": ("melee", "Sword Guard Idle", "Боевая стойка с мечом", "⚔️", "handheld", "stand", ["sword", "idle", "guard", "меч", "стойка"]),
    "Walk_Formal_Loop": ("traversal", "Noble Formal Walk", "Статная походка дворянина", "👑", "none", "stand", ["walk", "formal", "noble", "статная", "походка", "дворянин"]),
    "Walk_Loop": ("traversal", "Smooth Natural Walk", "Плавная естественная ходьба", "🚶", "none", "stand", ["walk", "loop", "ходьба"]),

    # --- Quaternius: UAL2_Standard (42) ---
    "Chest_Open": ("everyday", "Open Treasure Chest", "Открытие сундука с лутом", "🧰", "none", "crouch", ["chest", "open", "loot", "treasure", "сундук", "открыть", "клад"]),
    "ClimbUp_1m": ("traversal", "Vault & Climb Ledge (1m)", "Залезание на уступ (1 м)", "🧗", "none", "air", ["climb", "ledge", "parkour", "vault", "залезть", "уступ", "паркур"]),
    "Consume": ("everyday", "Drink Potion / Eat", "Выпить зелье / съесть", "🧪", "handheld", "stand", ["consume", "drink", "potion", "eat", "зелье", "выпить"]),
    "Farm_Harvest": ("farming_craft", "Harvest Crops Kneeling", "Сбор урожая с грядки", "🌾", "none", "crouch", ["farm", "harvest", "crops", "gather", "урожай", "ферма", "сбор"]),
    "Farm_PlantSeed": ("farming_craft", "Plant Seeds in Soil", "Посадка семян в землю", "🌱", "none", "crouch", ["farm", "plant", "seed", "sow", "посадка", "семена", "ферма"]),
    "Farm_Watering": ("farming_craft", "Watering Crops Can", "Полив грядок из лейки", "🚿", "handheld", "stand", ["farm", "water", "can", "garden", "полив", "лейка", "грядка"]),
    "Hit_Knockback": ("reactions", "Heavy Knockback Fall", "Отбрасывание от сильного удара", "💥", "none", "lie", ["hit", "knockback", "fall", "отбрасывание", "нокдаун"]),
    "Idle_FoldArms_Loop": ("everyday", "Crossed Arms Confident Idle", "Уверенная стойка (руки на груди)", "😎", "none", "stand", ["fold", "arms", "crossed", "guard", "руки на груди", "стража"]),
    "Idle_Lantern_Loop": ("everyday", "Holding Glowing Lantern", "Стойка с фонарём", "🏮", "handheld", "stand", ["lantern", "light", "night", "idle", "фонарь", "ночь", "свет"]),
    "Idle_No_Loop": ("social_dance", "Head Shake Refusal", "Отрицательное покачивание головой", "🙅", "none", "stand", ["no", "refuse", "shake", "нет", "отказ"]),
    "Idle_Rail_Call": ("everyday", "Lean on Rail & Wave", "Опереться на перила и позвать", "👋", "none", "stand", ["rail", "balcony", "call", "перила", "балкон", "позвать"]),
    "Idle_Rail_Loop": ("everyday", "Leaning on Balcony Rail", "Опора на перила / прилавок", "🪟", "none", "stand", ["rail", "lean", "counter", "перила", "прилавок", "отдых"]),
    "Idle_Shield_Break": ("melee", "Guard Break Stagger", "Пробитие блока щита", "💔", "handheld", "stand", ["shield", "break", "stagger", "пробитие", "щит"]),
    "Idle_Shield_Loop": ("melee", "Shield Guard Stance", "Защитная стойка со щитом", "🛡️", "handheld", "stand", ["shield", "guard", "idle", "щит", "стойка"]),
    "Idle_TalkingPhone_Loop": ("social_dance", "Talking on Phone / Stone", "Разговор по телефону / кристаллу", "📱", "handheld", "stand", ["phone", "call", "talk", "телефон", "звонок"]),
    "LayToIdle": ("sit_rest", "Wake & Stand From Ground", "Подъём с земли в стойку", "🌅", "none", "stand", ["lay", "wakeup", "stand", "подъём", "проснуться"]),
    "Melee_Hook": ("melee", "Heavy Hook Punch", "Мощный боковой хук", "🥊", "none", "stand", ["hook", "punch", "melee", "хук", "удар"]),
    "Melee_Hook_Rec": ("melee", "Hook Punch Recovery", "Возврат после хука", "🥊", "none", "stand", ["hook", "recovery", "возврат", "хук"]),
    "NinjaJump_Idle_Loop": ("traversal", "Acrobatic Tuck Air Loop", "Акробатический прыжок в воздухе", "🥷", "none", "air", ["ninja", "jump", "acrobatic", "ниндзя", "прыжок"]),
    "NinjaJump_Land": ("traversal", "Heroic Ninja Landing", "Приземление ниндзя в присед", "🥷", "none", "crouch", ["ninja", "land", "приземление", "ниндзя"]),
    "NinjaJump_Start": ("traversal", "Springboard Ninja Leap", "Отталкивание в прыжок ниндзя", "🥷", "none", "air", ["ninja", "jump", "start", "толчок", "ниндзя"]),
    "OverhandThrow": ("ranged_magic", "Overhand Heavy Throw", "Силовой бросок из-за головы", "⚾", "handheld", "stand", ["throw", "overhand", "spear", "bomb", "бросок", "метание"]),
    "Shield_Dash": ("melee", "Shield Charge Bash", "Таранный рывок со щитом", "🛡️", "handheld", "stand", ["shield", "dash", "charge", "таран", "щит", "рывок"]),
    "Shield_OneShot": ("melee", "Quick Shield Parry", "Быстрое парирование щитом", "🛡️", "handheld", "stand", ["shield", "parry", "block", "парирование", "щит"]),
    "Slide_Exit": ("traversal", "Slide Recovery Stand", "Выход из подката", "💨", "none", "stand", ["slide", "exit", "parkour", "выход из подката"]),
    "Slide_Loop": ("traversal", "Low Ground Slide Loop", "Длинный подкат по земле", "💨", "none", "lie", ["slide", "parkour", "dodge", "подкат", "скольжение"]),
    "Slide_Start": ("traversal", "Dive Into Ground Slide", "Вход в подкат", "💨", "none", "crouch", ["slide", "start", "вход в подкат"]),
    "Sword_Block": ("melee", "Sword Blade Parry", "Парирование клинком меча", "⚔️", "handheld", "stand", ["sword", "block", "parry", "парирование", "меч"]),
    "Sword_Dash": ("melee", "Lunging Sword Dash", "Выпад-рывок с мечом", "⚔️", "handheld", "stand", ["sword", "dash", "lunge", "рывок", "выпад", "меч"]),
    "Sword_Heavy_Combo": ("melee", "Heavy Spinning Sword Combo", "Тяжёлое комбо с разворотом", "⚔️", "handheld", "stand", ["sword", "heavy", "combo", "spin", "комбо", "меч", "тяжёлый"]),
    "Sword_Regular_A": ("melee", "Sword Combo Slash 1", "Комбо мечом — удар 1", "⚔️", "handheld", "stand", ["sword", "combo", "slash", "меч", "удар"]),
    "Sword_Regular_A_Rec": ("melee", "Sword Slash 1 Recovery", "Возврат после удара 1", "⚔️", "handheld", "stand", ["sword", "recovery", "возврат", "меч"]),
    "Sword_Regular_B": ("melee", "Sword Combo Slash 2", "Комбо мечом — удар 2", "⚔️", "handheld", "stand", ["sword", "combo", "backhand", "меч", "удар"]),
    "Sword_Regular_B_Rec": ("melee", "Sword Slash 2 Recovery", "Возврат после удара 2", "⚔️", "handheld", "stand", ["sword", "recovery", "возврат", "меч"]),
    "Sword_Regular_C": ("melee", "Sword Combo Finisher 3", "Финальный удар комбо 3", "⚔️", "handheld", "stand", ["sword", "finisher", "combo", "финишер", "меч"]),
    "Sword_Regular_Combo": ("melee", "Full 3-Hit Sword Combo", "Полное 3-ударное комбо мечом", "⚔️", "handheld", "stand", ["sword", "combo", "3hit", "серия ударов", "меч"]),
    "TreeChopping_Loop": ("farming_craft", "Lumberjack Tree Chop", "Валка дерева топором", "🪓", "handheld", "stand", ["tree", "chop", "lumberjack", "axe", "дерево", "рубка", "топор"]),
    "Walk_Carry_Loop": ("everyday", "Walk Carrying Crate", "Ходьба с тяжёлым ящиком", "📦", "handheld", "stand", ["walk", "carry", "crate", "delivery", "нести", "ящик", "доставка"]),
    "Yes": ("social_dance", "Enthusiastic Nod Yes", "Утвердительный кивок «Да»", "👍", "none", "stand", ["yes", "nod", "agree", "да", "кивок", "согласие"]),
    "Zombie_Idle_Loop": ("special", "Zombie Shambling Idle", "Зомби-стойка с вытянутыми руками", "🧟", "none", "stand", ["zombie", "undead", "idle", "зомби", "нежить"]),
    "Zombie_Scratch": ("special", "Zombie Claw Swipe", "Атака когтями зомби", "🧟", "none", "stand", ["zombie", "claw", "attack", "зомби", "когти", "атака"]),
    "Zombie_Walk_Fwd_Loop": ("special", "Zombie Shamble Walk", "Походка зомби вперёд", "🧟", "none", "stand", ["zombie", "walk", "undead", "зомби", "ходьба"]),
}

_SKIP_CLIPS: set[str] = {
    "T-Pose",
    "A_TPose",
    "EXPERIMENTAL_Medium_Transform",
}

_SOURCE_PACKS: list[tuple[str, str, str]] = [
    ("kaykit/Med_CombatMelee.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_CombatRanged.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_General.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_MovementAdvanced.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_MovementBasic.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_Simulation.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_Special.glb", "kk", "KayKit CC0"),
    ("kaykit/Med_Tools.glb", "kk", "KayKit CC0"),
    ("quaternius/UAL1_Standard.glb", "qt", "Quaternius UAL1 CC0"),
    ("quaternius/UAL2_Standard.glb", "qt", "Quaternius UAL2 CC0"),
]


def _default_durations_for(cat: str, clip_key: str) -> list[float]:
    low = clip_key.lower()
    if "_pose" in low or "inactive" in low:
        return [0.40, 0.40, 0.40, 0.40]
    if cat in ("melee", "ranged_magic"):
        return [0.11, 0.10, 0.13, 0.14] if "idle" not in low else [0.24, 0.24, 0.24, 0.24]
    if cat == "traversal":
        if any(k in low for k in ("run", "sprint", "dodge", "roll", "slide", "jump")):
            return [0.10, 0.10, 0.10, 0.10]
        return [0.14, 0.14, 0.14, 0.14]
    if cat == "reactions":
        return [0.12, 0.14, 0.18, 0.28]
    if cat == "sit_rest":
        return [0.30, 0.28, 0.30, 0.28]
    if cat in ("farming_craft", "fishing"):
        return [0.16, 0.16, 0.14, 0.18]
    if cat == "social_dance":
        return [0.16, 0.16, 0.16, 0.16]
    return [0.22, 0.22, 0.22, 0.22]


def _make_clip_spec(
    prefix: str,
    source_name: str,
    raw_clip_name: str,
    glb_rel_path: str,
) -> dict[str, Any]:
    """Builds complete bilingual metadata for a single CC0 GLB animation clip."""
    clip_key = raw_clip_name.split("|")[-1].strip()
    slug = re.sub(r"[^a-z0-9_]+", "_", clip_key.lower()).strip("_")
    act_id = f"{prefix}_{slug}"

    if clip_key in _CC0_CURATED:
        cat, en_label, ru_label, emoji, prop_scope, height_mode, extra_tags = _CC0_CURATED[clip_key]
    else:
        # Sensible automatic fallback if a future pack adds new clips
        cat = "everyday"
        en_label = clip_key.replace("_", " ")
        ru_label = en_label
        emoji = CATEGORY_EMOJI[cat]
        prop_scope = "none"
        height_mode = "stand"
        extra_tags = [w for w in slug.split("_") if len(w) > 1]

    dirs = CATEGORY_DIRS_DEFAULT[cat]
    # Keep 2-dir for static death/inactive poses in special to stay compact while keeping 4-dir for dynamic actions
    if "_pose" in clip_key.lower():
        dirs = 2

    base_tags = list(dict.fromkeys([
        cat,
        prefix,
        source_name.lower().split()[0],
        *extra_tags,
        *[w for w in slug.split("_") if len(w) > 1],
    ]))

    source_pack_id = (
        "kaykit_cc0"
        if prefix == "kk"
        else ("quaternius_ual1" if "UAL1" in glb_rel_path else "quaternius_ual2")
    )

    return {
        "id": act_id,
        "label": f"{emoji} {en_label}",
        "enLabel": en_label,
        "ruLabel": ru_label,
        "cat": cat,
        "kind": "animation",
        "slotLayout": "motion_4",
        "bodyStyle": "neutral",
        "source": source_name,
        "sourcePack": source_pack_id,
        "sourceRelPath": glb_rel_path,
        "sourceClip": raw_clip_name,
        "license": "CC0-1.0",
        "tags": base_tags,
        "dirs": dirs,
        "propScope": prop_scope,
        "heightMode": height_mode,
        "frameCount": 4,
        "defaultDurations": _default_durations_for(cat, clip_key),
    }


def discover_cc0_clips(sources_dir: str | Path) -> list[dict[str, Any]]:
    """Scans all downloaded KayKit & Quaternius GLB packs and returns curated unique clip specs."""
    sroot = Path(sources_dir)
    specs: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for rel_path, prefix, source_name in _SOURCE_PACKS:
        p = sroot / rel_path
        if not p.exists():
            continue
        reader = GlbAnimationReader(p)
        for cname in reader.list_clips():
            clip_key = cname.split("|")[-1].strip()
            if clip_key in _SKIP_CLIPS or "t-pose" in clip_key.lower() or "tpose" in clip_key.lower():
                continue
            spec = _make_clip_spec(prefix, source_name, cname, rel_path)
            if spec["id"] in seen_ids:
                continue
            seen_ids.add(spec["id"])
            specs.append(spec)
    return specs


def _enrich_builtin_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Upgrades a built-in IK action entry with canonical bilingual RU/EN metadata & v2.3 schema fields."""
    meta = BUILTIN_ACTION_META.get(entry["id"], {})
    out = dict(entry)
    if "cat" in meta:
        out["cat"] = meta["cat"]
    emoji = CATEGORY_EMOJI.get(out["cat"], "🎭")
    # Guarantee clean English label with zero CJK
    raw_lbl = str(entry.get("label", ""))
    if raw_lbl and raw_lbl.split(" ")[0] and not raw_lbl[0].isascii():
        lead_emoji = raw_lbl.split(" ")[0]
        out["label"] = f"{lead_emoji} {entry['enLabel']}"
    else:
        out["label"] = f"{emoji} {entry['enLabel']}"
    out["ruLabel"] = meta.get("ruLabel", entry.get("ruLabel", entry["enLabel"]))
    out["kind"] = "animation"
    out["slotLayout"] = "motion_4"
    out["bodyStyle"] = "neutral"
    out["source"] = "Built-in IK"
    out["sourcePack"] = "builtin_ik"
    out["sourceClip"] = entry["id"]
    out["license"] = "CC0-1.0"
    out["tags"] = list(meta.get("tags", [entry["id"]]))
    out["frameCount"] = int(entry.get("frames", 4))
    out["defaultDurations"] = list(meta.get("defaultDurations", [0.18, 0.18, 0.18, 0.18]))
    return out


def _refresh_manifest_bilingual_headers(manifest: dict[str, Any]) -> None:
    """Ensures `perspectives` and `archetypes` metadata in MANNEQUIN_CATALOG.json is 100% EN+RU (zero CJK)."""
    manifest["schemaVersion"] = 2
    manifest["license"] = "Open Commercial (CC0-1.0 / MIT / Public Domain)"

    persp_out = manifest.setdefault("perspectives", {})
    for pid, pdef in MANNEQUIN_PERSPECTIVES.items():
        if pid in persp_out:
            persp_out[pid]["label"] = pdef["en_label"]
            persp_out[pid]["enLabel"] = pdef["en_label"]
            persp_out[pid]["ruLabel"] = pdef["ru_label"]

    archs = manifest.get("archetypes", {})
    for aid, cfg in ARCHETYPES.items():
        if aid not in archs:
            continue
        ae = archs[aid]
        ae["name"] = cfg["en_name"]
        ae["enName"] = cfg["en_name"]
        ae["ruName"] = cfg["ru_name"]
        ae["ratio"] = cfg["ratio"]
        ae["ruRatio"] = cfg["ru_ratio"]
        ae["games"] = cfg["games"]
        ae["ruGames"] = cfg["ru_games"]
        ae["styleNote"] = cfg["style_note"]
        ae["ruStyleNote"] = cfg["ru_style_note"]
        loco = ae.get("locomotion", {})
        for pid, pdef in MANNEQUIN_PERSPECTIVES.items():
            if pid in loco:
                loco[pid]["label"] = pdef["en_label"]
                loco[pid]["enLabel"] = pdef["en_label"]
                loco[pid]["ruLabel"] = pdef["ru_label"]


def _write_credits_markdown(man_root: Path, counts_by_source: dict[str, int], counts_by_cat: dict[str, int]) -> Path:
    total = sum(counts_by_source.values())
    lines = [
        "# Pixel Character Craft — Open Commercial Pose & Animation Credits",
        "",
        "All mannequin sprites, retargeted skeleton strips, 4-angle studio turnaround cards, and",
        "`#FF00FF` NB3 pose cards in this directory are derived from 100% open, commercially clean",
        "sources (**CC0 1.0 Universal**, **MIT**, and **Public Domain**).",
        "",
        "## Pose & Animation Sources",
        "",
        "| Source | License | Poses / Clips | Link |",
        "| :--- | :--- | ---: | :--- |",
        f"| **Built-in 2-Bone IK Starter Pack** (Original) | MIT / CC0-1.0 | {counts_by_source.get('Built-in IK', 0)} | Native `pixel_character_craft` procedural IK |",
        f"| **KayKit Character Animations 1.1** (Kay Lousberg) | CC0-1.0 | {counts_by_source.get('KayKit CC0', 0)} | https://kaylousberg.itch.io/kaykit-character-animations |",
        f"| **Universal Animation Library 1 Standard** (Quaternius) | CC0-1.0 | {counts_by_source.get('Quaternius UAL1 CC0', 0)} | https://quaternius.com/packs/universalanimationlibrary.html |",
        f"| **Universal Animation Library 2 Standard** (Quaternius) | CC0-1.0 | {counts_by_source.get('Quaternius UAL2 CC0', 0)} | https://quaternius.com/packs/universalanimationlibrary2.html |",
        f"| **Opensegra AI-Library & Shisei 3D Pose Library** (`opensegra/ai-library`, `wquguru/shisei`) | MIT / CC0-1.0 | {counts_by_source.get('Opensegra / Shisei 3D', 0)} | https://github.com/opensegra/ai-library |",
        f"| **CMU Graphics Lab Motion Capture Database** (+ Bruce Hahne BVH Conversion) | Public Domain (CMU) | {counts_by_source.get('CMU Mocap (Public Domain)', 0)} | http://mocap.cs.cmu.edu · https://github.com/una-dinosauria/cmu-mocap |",
        f"| **Grand Total Curated Library** | **Open Commercial** | **{total}** | Available at `oakhaven_96` (96×96) & `studio_64` (64×64) |",
        "",
        "## Category Breakdown",
        "",
        "| Category | Group | English | Русский | Items |",
        "| :--- | :--- | :--- | :--- | ---: |",
    ]
    for c in ALL_CATEGORIES:
        cnt = counts_by_cat.get(c["id"], 0)
        if cnt > 0 or c["group"] == "core_cc0":
            lines.append(
                f"| `{c['id']}` | `{c.get('group', 'core_cc0')}` | {c['emoji']} {c['enLabel']} | {c['ruLabel']} | {cnt} |"
            )
    lines.extend([
        "",
        "## Rebuilding From Raw Sources",
        "",
        "Raw multi-megabyte `.glb`, `.bvh`, and MediaPipe JSON source packs are NOT committed to this",
        "repository. Anyone can re-download and rebuild the complete 600+ library at any time via:",
        "",
        "```bash",
        "pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources",
        "pcc build-cc0-library --sources-dir /tmp/pcc_anim_sources",
        "pcc fetch-photo-poses --dest /tmp/pcc_anim_sources/opensegra",
        "pcc build-photo-poses --sources-dir /tmp/pcc_anim_sources/opensegra",
        "pcc fetch-cmu-mocap --dest /tmp/pcc_anim_sources/cmu_mocap",
        "pcc build-cmu-mocap --sources-dir /tmp/pcc_anim_sources/cmu_mocap",
        "```",
        "",
    ])
    credits_path = man_root / "CREDITS_CC0.md"
    credits_path.write_text("\n".join(lines), encoding="utf-8")
    return credits_path


def merge_entries_into_catalogs(
    man_root: str | Path,
    new_entries_by_arch: dict[str, list[dict[str, Any]]],
    *,
    replace_existing: bool = False,
) -> dict[str, Any]:
    """
    Merges action/pose entries by `id` (preserving existing order, updating matching IDs in place,
    and appending new IDs) into each archetype's `ACTIONS_CATALOG.json`, unified
    `MANNEQUIN_CATALOG.json`, and `CREDITS_CC0.md`.
    """
    mroot = Path(man_root)
    cat_path = mroot / "MANNEQUIN_CATALOG.json"
    if cat_path.exists():
        manifest = json.loads(cat_path.read_text(encoding="utf-8"))
    else:
        manifest = {"schemaVersion": 2, "archetypes": {}}

    _refresh_manifest_bilingual_headers(manifest)

    merged_by_arch: dict[str, list[dict[str, Any]]] = {}
    for aid, incoming in new_entries_by_arch.items():
        cfg = ARCHETYPES[aid]
        cell = int(cfg["cell"])
        act_dir = (mroot / "actions") if aid == "studio_64" else (mroot / aid / "actions")
        act_cat_p = act_dir / "ACTIONS_CATALOG.json"

        existing: list[dict[str, Any]] = []
        if not replace_existing and act_cat_p.exists():
            prev = json.loads(act_cat_p.read_text(encoding="utf-8"))
            existing = list(prev.get("actions", []))

        by_id: dict[str, dict[str, Any]] = {e["id"]: e for e in existing}
        order: list[str] = [e["id"] for e in existing]
        for item in incoming:
            iid = item["id"]
            if iid not in by_id:
                order.append(iid)
            by_id[iid] = item

        merged = [by_id[iid] for iid in order]
        merged_by_arch[aid] = merged

        # Compute categories actually present (preserving ALL_CATEGORIES canonical order)
        present_cats = {e["cat"] for e in merged}
        active_categories = [c for c in ALL_CATEGORIES if c["id"] in present_cats]

        actions_catalog = {
            "schemaVersion": 2,
            "license": "Open Commercial (CC0-1.0 / MIT / Public Domain)",
            "baseArchetype": aid,
            "cell": cell,
            "frames": 4,
            "nb3Grid": list(cfg["nb3_grid"]),
            "nb3CardSize1x4": list(cfg["card_size_1x4"]),
            "nb3Scale1x4": int(cfg["nb3_scale_1x4"]),
            "categories": active_categories,
            "actionCount": len(merged),
            "actions": merged,
        }
        act_dir.mkdir(parents=True, exist_ok=True)
        act_cat_p.write_text(
            json.dumps(actions_catalog, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        if aid in manifest.get("archetypes", {}):
            manifest["archetypes"][aid]["actionCount"] = len(merged)
            manifest["archetypes"][aid]["actions"] = merged

    # Recompute unified global category list, counts & zero-defect audit
    ref_aid = "oakhaven_96" if "oakhaven_96" in merged_by_arch else next(iter(merged_by_arch))
    ref_entries = merged_by_arch[ref_aid]
    present_all = {e["cat"] for e in ref_entries}
    manifest["categories"] = [c for c in ALL_CATEGORIES if c["id"] in present_all]

    total_clips = 0
    total_clamps = 0
    total_seams = 0
    total_cards = 0
    for entries in merged_by_arch.values():
        for e in entries:
            st = e.get("stats", {})
            total_clips += int(st.get("clipFrames", 0))
            total_clamps += int(st.get("clampedSlots", 0))
            total_seams += int(st.get("seamTouches", 0))
            total_cards += 2 if e.get("ref2CardNE") else 1

    manifest["audit"] = {
        "clipFrames": total_clips,
        "clampedSlots": total_clamps,
        "seamTouches": total_seams,
        "cardsBuilt": total_cards,
        "actionCountPerArchetype": len(ref_entries),
    }
    cat_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    counts_by_source: dict[str, int] = {}
    counts_by_cat: dict[str, int] = {}
    for e in ref_entries:
        counts_by_source[e["source"]] = counts_by_source.get(e["source"], 0) + 1
        counts_by_cat[e["cat"]] = counts_by_cat.get(e["cat"], 0) + 1

    credits_path = _write_credits_markdown(mroot, counts_by_source, counts_by_cat)
    return {
        "totalActionsPerArchetype": len(ref_entries),
        "countsBySource": counts_by_source,
        "countsByCategory": counts_by_cat,
        "creditsPath": str(credits_path),
    }


def build_cc0_library(
    sources_dir: str | Path = "/tmp/pcc_anim_sources",
    man_root: str | Path | None = None,
    *,
    archetypes: list[str] | None = None,
    verbose: bool = True,
) -> dict[str, Any]:
    """
    Builds the unified 231-action CC0/IK core library (17 Built-in IK + 130 KayKit + 84 Quaternius)
    for BOTH `oakhaven_96` and `studio_64`, updating catalogs & credits cleanly.
    """
    repo_root = Path(__file__).resolve().parent.parent.parent
    mroot = Path(man_root) if man_root is not None else (repo_root / "mannequins")
    sroot = Path(sources_dir)
    target_archs = list(archetypes) if archetypes is not None else ["oakhaven_96", "studio_64"]

    cc0_specs = discover_cc0_clips(sroot)
    if not cc0_specs:
        raise FileNotFoundError(
            f"No KayKit/Quaternius GLB packs found in {sroot}. "
            "Run `pcc fetch-cc0-packs --dest /tmp/pcc_anim_sources` first."
        )

    # Cache readers per GLB pack (fast! only 10 GLB files total)
    readers: dict[str, GlbAnimationReader] = {}
    for spec in cc0_specs:
        rel_p = spec["sourceRelPath"]
        if rel_p not in readers:
            readers[rel_p] = GlbAnimationReader(sroot / rel_p)

    # Pre-sample all 4-frame joint trajectories ONCE across all archetypes
    sampled_clips: dict[str, tuple[dict[str, Any], list[dict[str, Any]], float]] = {}
    for spec in cc0_specs:
        r = readers[spec["sourceRelPath"]]
        sampled_clips[spec["id"]] = r.sample_clip_joints(spec["sourceClip"], n_frames=4)

    total_audit = {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0, "cardsBuilt": 0}
    arch_results: dict[str, list[dict[str, Any]]] = {}

    for aid in target_archs:
        cfg = ARCHETYPES[aid]
        cell = int(cfg["cell"])
        if aid == "studio_64":
            act_dir = mroot / "actions"
            path_prefix = "mannequins/"
            write_legacy_se = True
        else:
            act_dir = mroot / aid / "actions"
            path_prefix = ""
            write_legacy_se = False

        def _rel(p: Path) -> str:
            rel = p.relative_to(mroot).as_posix()
            return f"{path_prefix}{rel}" if path_prefix else rel

        # 1) Build & enrich all 17 built-in 2-Bone IK actions first (preserving 100% compatibility!)
        builtin_entries, builtin_audit = build_archetype_actions(
            aid,
            act_dir,
            mroot,
            write_legacy_se_alias=write_legacy_se,
            path_prefix=path_prefix,
            verbose=False,
        )
        entries: list[dict[str, Any]] = [_enrich_builtin_entry(e) for e in builtin_entries]
        for k in total_audit:
            total_audit[k] += builtin_audit[k]

        # 2) Build all curated CC0 KayKit + Quaternius actions
        for idx, spec in enumerate(cc0_specs, start=1):
            rest_j, frames_j, _dur = sampled_clips[spec["id"]]
            rep = export_retargeted_action(
                rest_j,
                frames_j,
                aid,
                spec["id"],
                act_dir,
                dirs=int(spec["dirs"]),
                n_frames=4,
                clip_name=spec["sourceClip"],
                body_style="neutral",
            )
            stats = dict(rep["stats"])
            stats["clampedSlots"] = int(rep["clampedSlots"])
            stats["seamTouches"] = int(rep["seamTouches"])
            total_audit["clipFrames"] += int(stats["clipFrames"])
            total_audit["clampedSlots"] += int(rep["clampedSlots"])
            total_audit["seamTouches"] += int(rep["seamTouches"])
            total_audit["cardsBuilt"] += int(rep["cardsBuilt"])

            entry: dict[str, Any] = {
                "id": spec["id"],
                "label": spec["label"],
                "enLabel": spec["enLabel"],
                "ruLabel": spec["ruLabel"],
                "cat": spec["cat"],
                "kind": spec["kind"],
                "slotLayout": spec["slotLayout"],
                "bodyStyle": spec["bodyStyle"],
                "source": spec["source"],
                "sourcePack": spec["sourcePack"],
                "sourceClip": spec["sourceClip"],
                "license": spec["license"],
                "tags": spec["tags"],
                "heightMode": spec["heightMode"],
                "dirs": int(spec["dirs"]),
                "dirOrder": ["SE", "SW"] if int(spec["dirs"]) == 2 else ["SE", "SW", "NE", "NW"],
                "propScope": spec["propScope"],
                "cell": cell,
                "frames": 4,
                "frameCount": 4,
                "defaultDurations": spec["defaultDurations"],
                "stats": stats,
                "skeleton": _rel(Path(rep["skeletonPath"])),
                "ref2CardSE": _rel(Path(rep["ref2CardSEPath"])),
            }
            if rep["ref2CardNEPath"] is not None:
                entry["ref2CardNE"] = _rel(Path(rep["ref2CardNEPath"]))

            entries.append(entry)
            if verbose and (idx % 40 == 0 or idx == len(cc0_specs)):
                print(
                    f"[CC0] {aid:11s} {idx:3d}/{len(cc0_specs)} "
                    f"(clips={total_audit['clipFrames']}, clamps={total_audit['clampedSlots']}, "
                    f"seams={total_audit['seamTouches']})"
                )

        arch_results[aid] = entries

    merge_rep = merge_entries_into_catalogs(mroot, arch_results, replace_existing=False)
    summary = {
        "totalActionsPerArchetype": merge_rep["totalActionsPerArchetype"],
        "archetypesBuilt": target_archs,
        "countsBySource": merge_rep["countsBySource"],
        "countsByCategory": merge_rep["countsByCategory"],
        "audit": total_audit,
        "creditsPath": merge_rep["creditsPath"],
    }
    if verbose:
        print(f"[DONE] Built {len(arch_results[target_archs[0]])} CC0/IK actions × {len(target_archs)} archetypes -> {summary}")
    return summary
