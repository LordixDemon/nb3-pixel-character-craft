"""
Curated CMU Graphics Lab Motion Capture BVH Importer (162 Real Human Mocap Clips).
==================================================================================
Downloads and converts 162 high-variety, non-redundant human motion capture `.bvh`
trials from `una-dinosauria/cmu-mocap` (Public Domain, Carnegie Mellon University
Graphics Lab + Bruce Hahne BVH conversion) across 6 expressive categories:
  1. `dance_ballet`       — Ballet & Modern Dance (26 clips, feminine contour)
  2. `dance_social`       — Salsa, Charleston, Pop & Cultural Dance (32 clips, feminine contour)
  3. `walk_stylized`      — Feminine, Runway & Stylized Walks (28 clips)
  4. `fitness_acro`       — Stretching, Yoga, Gymnastics & Acrobatics (28 clips)
  5. `everyday_expressive`— Everyday Living, Sitting & Expressive Acting (28 clips)
  6. `martial_arts`       — Tai Chi, Karate Kata, Swordplay & Female Combat (20 clips)

Features:
  - Parallel `.bvh` caching OUTSIDE git (`/tmp/pcc_anim_sources/cmu_mocap/`)
  - Automatic leading/trailing static T-pose & idle trimming via pelvis-relative joint energy
  - Peak expressive 1.0–2.4s active window detection + 4-keyframe max-separation sampling
  - Window-consistent hero yaw alignment so every clip faces the camera cleanly in `SE`
  - Complete bilingual English (`enLabel`) + idiomatic Russian (`ruLabel`) + search tags
"""

from __future__ import annotations

import concurrent.futures
import math
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

from ..specs import ARCHETYPES
from .bvh_retarget import BvhAnimationReader
from .glb_retarget import _unit3, apply_coord_rotation, export_retargeted_action

CMU_RAW_BASE = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data"

# ==============================================================================
# 6 CMU Mocap Categories (EN + RU)
# ==============================================================================

CMU_CATEGORIES: list[dict[str, str]] = [
    {
        "id": "dance_ballet",
        "emoji": "🩰",
        "group": "cmu_mocap",
        "enLabel": "Ballet & Modern Dance",
        "ruLabel": "Балет и современный танец",
    },
    {
        "id": "dance_social",
        "emoji": "💃",
        "group": "cmu_mocap",
        "enLabel": "Salsa, Charleston & Pop Dance",
        "ruLabel": "Сальса, чарльстон и поп-танцы",
    },
    {
        "id": "walk_stylized",
        "emoji": "👠",
        "group": "cmu_mocap",
        "enLabel": "Runway, Feminine & Stylized Walks",
        "ruLabel": "Подиумные и стилизованные походки",
    },
    {
        "id": "fitness_acro",
        "emoji": "🧘",
        "group": "cmu_mocap",
        "enLabel": "Yoga, Stretch & Acrobatics",
        "ruLabel": "Йога, растяжка и акробатика",
    },
    {
        "id": "everyday_expressive",
        "emoji": "🎭",
        "group": "cmu_mocap",
        "enLabel": "Expressive Acting & Everyday",
        "ruLabel": "Актёрская игра и бытовые сцены",
    },
    {
        "id": "martial_arts",
        "emoji": "🥋",
        "group": "cmu_mocap",
        "enLabel": "Tai Chi, Karate & Female Combat",
        "ruLabel": "Тайцзи, каратэ и женский бой",
    },
]

_CMU_CAT_EMOJI: dict[str, str] = {c["id"]: c["emoji"] for c in CMU_CATEGORIES}

# ==============================================================================
# Curated 162 Distinct Real Human CMU Mocap Trials
# Tuple format:
#   (trial_code, slug, cat, body_style, dirs, height_mode, en_label, ru_label, extra_tags)
# ==============================================================================

CMU_CURATED_TRIALS: list[tuple[str, str, str, str, int, str, str, str, list[str]]] = [
    # --- 1. Ballet & Modern Dance (26 clips, feminine) ---
    ("05_02", "ballet_pirouette", "dance_ballet", "feminine", 2, "stand", "Ballet Pirouette & Expressive Arms", "Балетный пируэт и выразительные руки", ["ballet", "pirouette", "spin", "dance", "балет", "пируэт", "танец"]),
    ("05_03", "sideways_arabesque", "dance_ballet", "feminine", 2, "stand", "Sideways Arabesque & Arm Fold", "Боковой арабеск и поворот", ["ballet", "arabesque", "turn", "балет", "арабеск"]),
    ("05_04", "arabesque_backbend", "dance_ballet", "feminine", 2, "stand", "Arabesque Back-Bend Arch", "Арабеск с прогибом назад", ["ballet", "arabesque", "backbend", "arch", "арабеск", "прогиб"]),
    ("05_05", "high_leg_jete", "dance_ballet", "feminine", 2, "air", "High Leg Raise & Jete Turn", "Подъём ноги и прыжок жете с поворотом", ["ballet", "jete", "leap", "leg", "жете", "прыжок"]),
    ("05_06", "cartwheel_pirouette", "dance_ballet", "feminine", 2, "air", "Cartwheel Entry & Pirouette Jete", "Вход колесом и пируэт жете", ["ballet", "cartwheel", "pirouette", "колесо", "пируэт"]),
    ("05_07", "small_jetes_spin", "dance_ballet", "feminine", 2, "air", "Small Jetes & Shifted Pirouette", "Мелкие жете и смещённый пируэт", ["ballet", "jete", "pirouette", "жете", "вращение"]),
    ("05_08", "rond_de_jambe", "dance_ballet", "feminine", 2, "air", "Rond de Jambe in the Air", "Ронд де жамб в воздухе и жете", ["ballet", "rond", "kick", "leap", "балет", "взмах"]),
    ("05_09", "glissade_arabesque", "dance_ballet", "feminine", 2, "stand", "Glissade & Attitude Arabesque", "Глиссад и аттитюд-арабеск", ["ballet", "glissade", "arabesque", "глиссад", "арабеск"]),
    ("05_11", "side_steps_pirouette", "dance_ballet", "feminine", 2, "stand", "Sideways Ballet Steps & Pirouette", "Боковые шаги и балетный пируэт", ["ballet", "steps", "pirouette", "шаги", "пируэт"]),
    ("05_12", "pointe_tendue_twist", "dance_ballet", "feminine", 2, "stand", "High Arms Pointe Tendue & Twist", "Высокие руки, пуант тандю и скрутка", ["ballet", "pointe", "arms", "twist", "пуанты", "балет"]),
    ("05_13", "rhythmic_jetes", "dance_ballet", "feminine", 2, "air", "Rhythmic Jetes & Ballet Spin", "Ритмичные жете и вращение", ["ballet", "jete", "spin", "жете", "танец"]),
    ("05_14", "retire_arabesque", "dance_ballet", "feminine", 2, "stand", "Retire Derriere & Arabesque", "Ретире дерьер и арабеск", ["ballet", "retire", "arabesque", "ретире", "арабеск"]),
    ("05_16", "coupe_turning_jete", "dance_ballet", "feminine", 2, "air", "Coupe Dessous & Turning Jete", "Купе дессу и жете с поворотом", ["ballet", "coupe", "jete", "купе", "жете"]),
    ("05_17", "grand_jete_leap", "dance_ballet", "feminine", 2, "air", "Grand Jete Leap Turn", "Большой прыжок гран жете", ["ballet", "grand_jete", "leap", "jump", "прыжок", "балет"]),
    ("05_18", "arabesque_deep_arch", "dance_ballet", "feminine", 2, "stand", "Arabesque Jete & Deep Back-Bend", "Арабеск, жете и глубокий прогиб", ["ballet", "arabesque", "arch", "прогиб", "балет"]),
    ("49_04", "modern_run_leap", "dance_ballet", "feminine", 2, "air", "Modern Dance Run & Graceful Leap", "Сценический разбег и прыжок", ["modern", "dance", "leap", "run", "прыжок", "модерн"]),
    ("49_09", "high_arms_arabesque", "dance_ballet", "feminine", 2, "stand", "High Arms Side Arabesque", "Боковой арабеск с поднятыми руками", ["modern", "arabesque", "arms", "арабеск", "танец"]),
    ("49_10", "arabesque_curl_fold", "dance_ballet", "feminine", 2, "crouch", "Arabesque Curl-In Fold", "Сворачивание из бокового арабеска", ["modern", "dance", "curl", "fold", "модерн", "пластика"]),
    ("49_12", "modern_arching_arms", "dance_ballet", "feminine", 2, "stand", "Forward Lean & Arching Arms Sweep", "Наклон вперёд и взмах руками", ["modern", "dance", "sweep", "arms", "танец", "взмах"]),
    ("49_15", "sculptural_dance_pose", "dance_ballet", "feminine", 2, "crouch", "Sculptural Folded Dance Pose", "Сценическая сложенная поза танца", ["modern", "pose", "dance", "поза", "танец"]),
    ("49_18", "one_leg_balance", "dance_ballet", "feminine", 2, "stand", "One-Leg Dance Balance Outstretched", "Равновесие на одной ноге в танце", ["balance", "dance", "arabesque", "равновесие", "баланс"]),
    ("49_21", "aerial_spin_twirl", "dance_ballet", "feminine", 2, "air", "Aerial Spin & Twirl", "Воздушное вращение и поворот", ["spin", "twirl", "dance", "вращение", "танец"]),
    ("49_22", "back_lean_balance", "dance_ballet", "feminine", 2, "stand", "Back-Lean Bent-Leg Balance", "Наклон назад с балансом на согнутой ноге", ["modern", "balance", "lean", "баланс", "прогиб"]),
    ("90_29", "stage_dance_seq", "dance_ballet", "feminine", 2, "stand", "Expressive Stage Dance Sequence", "Сценическая танцевальная связка", ["stage", "dance", "contemporary", "сцена", "танец"]),
    ("90_33", "arm_up_wide_roll", "dance_ballet", "feminine", 2, "lie", "Contemporary Arm-Up Wide Roll", "Контемпорари-перекат с поднятой рукой", ["contemporary", "floor", "roll", "контемпорари", "перекат"]),
    ("90_34", "wide_leg_floor_roll", "dance_ballet", "feminine", 2, "lie", "Contemporary Wide-Leg Floor Roll", "Напольный перекат в стиле контемпорари", ["contemporary", "floor", "roll", "контемпорари", "танец"]),

    # --- 2. Salsa, Charleston, Pop & Cultural Dance (32 clips, feminine) ---
    ("60_01", "salsa_basic_a", "dance_social", "feminine", 2, "stand", "Salsa Rhythm Basic Step A", "Сальса: базовый ритмичный шаг A", ["salsa", "latin", "dance", "сальса", "латина", "танец"]),
    ("60_03", "salsa_cross_body", "dance_social", "feminine", 2, "stand", "Salsa Cross-Body Lead Groove", "Сальса: кросс-боди шаг и грув", ["salsa", "latin", "groove", "сальса", "танец"]),
    ("60_05", "salsa_turn_combo", "dance_social", "feminine", 2, "stand", "Salsa Partner Turn Combination", "Сальса: связка с поворотом", ["salsa", "turn", "latin", "сальса", "поворот"]),
    ("60_07", "salsa_hip_sway", "dance_social", "feminine", 2, "stand", "Salsa Expressive Hip Sway", "Сальса: выразительная работа бёдер", ["salsa", "hips", "latin", "сальса", "бёдра"]),
    ("60_09", "salsa_quick_spin", "dance_social", "feminine", 2, "stand", "Salsa Fast Footwork & Spin", "Сальса: быстрый футворк и вращение", ["salsa", "spin", "footwork", "сальса", "вращение"]),
    ("60_12", "salsa_flourish", "dance_social", "feminine", 2, "stand", "Salsa Styling & Arm Flourish", "Сальса: стайлинг и пластика рук", ["salsa", "styling", "arms", "сальса", "стайлинг"]),
    ("61_01", "salsa_lady_step", "dance_social", "feminine", 2, "stand", "Salsa Follower Basic Step", "Женская сальса: базовый шаг", ["salsa", "female", "latin", "женская", "сальса"]),
    ("61_03", "salsa_lady_turn", "dance_social", "feminine", 2, "stand", "Salsa Follower Graceful Turn", "Женская сальса: изящный поворот", ["salsa", "female", "turn", "сальса", "поворот"]),
    ("61_05", "salsa_lady_spin", "dance_social", "feminine", 2, "stand", "Salsa Follower Double Spin", "Женская сальса: двойное вращение", ["salsa", "female", "spin", "сальса", "вращение"]),
    ("61_08", "salsa_lady_shine", "dance_social", "feminine", 2, "stand", "Salsa Solo Shine Footwork", "Соло-сальса: шайны и шаги", ["salsa", "shine", "solo", "сальса", "соло"]),
    ("61_11", "salsa_lady_sway", "dance_social", "feminine", 2, "stand", "Salsa Follower Latin Sway", "Женская сальса: латинский кач", ["salsa", "sway", "latin", "сальса", "латина"]),
    ("61_14", "salsa_lady_finale", "dance_social", "feminine", 2, "stand", "Salsa Dynamic Turn Finale", "Сальса: финальный динамичный поворот", ["salsa", "finale", "turn", "сальса", "финал"]),
    ("93_03", "charleston_basic", "dance_social", "feminine", 2, "stand", "Classic Charleston Basic", "Классический чарльстон", ["charleston", "swing", "retro", "чарльстон", "свинг"]),
    ("93_04", "charleston_female", "dance_social", "feminine", 2, "stand", "Female Side-by-Side Charleston", "Женский чарльстон шаг-в-шаг", ["charleston", "female", "swing", "женский", "чарльстон"]),
    ("93_06", "lindy_hop_swing", "dance_social", "feminine", 2, "stand", "Lindy Hop Swing Dance", "Свинг-танец линди-хоп", ["lindy", "swing", "jazz", "линди", "свинг", "джаз"]),
    ("93_08", "fancy_charleston", "dance_social", "feminine", 2, "stand", "Extra Fancy Charleston Kick", "Эффектный чарльстон с киками", ["charleston", "kick", "swing", "чарльстон", "кик"]),
    ("103_04", "partner_charleston_f", "dance_social", "feminine", 2, "stand", "Partner Charleston Swing (Female)", "Парный чарльстон (женская партия)", ["charleston", "female", "partner", "чарльстон", "свинг"]),
    ("103_08", "charleston_footwork", "dance_social", "feminine", 2, "stand", "Fancy Charleston Footwork", "Виртуозный чарльстон с работой ног", ["charleston", "footwork", "swing", "чарльстон", "танец"]),
    ("94_01", "indian_dance_a", "dance_social", "feminine", 2, "stand", "Classical Indian Dance Phrase A", "Индийский классический танец A", ["indian", "bollywood", "cultural", "индийский", "танец"]),
    ("94_04", "indian_dance_b", "dance_social", "feminine", 2, "stand", "Classical Indian Dance Mudra B", "Индийский танец с мудрами B", ["indian", "mudra", "cultural", "индийский", "танец"]),
    ("94_07", "indian_dance_c", "dance_social", "feminine", 2, "stand", "Classical Indian Dance Spin C", "Индийский танец с поворотом C", ["indian", "spin", "cultural", "индийский", "поворот"]),
    ("94_11", "indian_dance_d", "dance_social", "feminine", 2, "stand", "Classical Indian Dance Step D", "Индийский ритмичный шаг D", ["indian", "step", "cultural", "индийский", "ритм"]),
    ("94_15", "indian_dance_e", "dance_social", "feminine", 2, "stand", "Classical Indian Dance Finale E", "Индийский танец: финал E", ["indian", "finale", "cultural", "индийский", "танец"]),
    ("15_04", "retro_twist_dance", "dance_social", "feminine", 2, "stand", "Retro Dance (Egyptian Walk & Twist)", "Ретро-танец (твист и египетская походка)", ["retro", "twist", "party", "ретро", "твист"]),
    ("15_12", "party_twist_groove", "dance_social", "feminine", 2, "stand", "Party Dance Twist & Groove", "Зажигательный твист и грув", ["party", "twist", "groove", "вечеринка", "твист"]),
    ("18_15", "chicken_dance", "dance_social", "feminine", 2, "stand", "Playful Chicken Dance", "Задорный «танец утят»", ["playful", "party", "funny", "весёлый", "танец"]),
    ("90_28", "street_breakdance", "dance_social", "feminine", 2, "crouch", "Street Breakdance Groove", "Уличный брейк-данс грув", ["breakdance", "hiphop", "street", "брейк", "хипхоп"]),
    ("90_30", "folk_squat_dance", "dance_social", "feminine", 2, "crouch", "Energetic Folk Squat Dance", "Энергичный народный танец вприсядку", ["folk", "russian", "squat", "народный", "вприсядку"]),
    ("90_32", "moonwalk_glide", "dance_social", "feminine", 2, "stand", "Classic Moonwalk Glide", "Классическая лунная походка", ["moonwalk", "pop", "glide", "лунная походка", "поп"]),
    ("120_05", "playful_stage_dance", "dance_social", "feminine", 2, "stand", "Playful Cartoon Stage Dance", "Игривый сценический танец", ["playful", "cartoon", "dance", "игривый", "танец"]),
    ("131_03", "pop_hop_freeze", "dance_social", "feminine", 2, "air", "Pop Star Hop & Freeze", "Поп-танец: подскок и фиксация", ["pop", "disco", "hop", "поп", "диско"]),
    ("131_05", "pop_smooth_duck", "dance_social", "feminine", 2, "crouch", "Pop Star Smooth Duck Spin", "Поп-танец: плавный нырок и разворот", ["pop", "duck", "smooth", "поп", "танец"]),

    # --- 3. Runway, Feminine & Stylized Walks (28 clips) ---
    ("137_24", "graceful_lady_walk", "walk_stylized", "feminine", 4, "stand", "Graceful Lady Walk", "Грациозная женская походка", ["female", "graceful", "walk", "lady", "женская", "грациозная", "походка"]),
    ("137_23", "graceful_lady_wait", "walk_stylized", "feminine", 2, "stand", "Graceful Lady Standing Wait", "Грациозное ожидание (женская стойка)", ["female", "graceful", "idle", "wait", "женская", "ожидание"]),
    ("137_21", "graceful_lady_mug", "walk_stylized", "feminine", 2, "stand", "Graceful Lady Sipping Mug", "Грациозное чаепитие с кружкой", ["female", "graceful", "coffee", "tea", "чай", "кофе"]),
    ("137_22", "graceful_lady_pickup", "walk_stylized", "feminine", 2, "crouch", "Graceful Lady Delicate Pick Up", "Изящный подбор предмета с пола", ["female", "graceful", "pickup", "подобрать", "изящно"]),
    ("137_38", "runway_catwalk_strut", "walk_stylized", "feminine", 4, "stand", "Runway Catwalk Strut", "Подиумная походка от бедра", ["runway", "catwalk", "female", "model", "подиум", "походка", "модель"]),
    ("137_37", "runway_model_wait", "walk_stylized", "feminine", 2, "stand", "Runway Model Waiting Pose", "Подиумная стойка ожидания", ["runway", "model", "idle", "подиум", "модель", "стойка"]),
    ("137_35", "glam_lady_coffee", "walk_stylized", "feminine", 2, "stand", "Glamorous Lady Coffee Hold", "Гламурная стойка с чашкой кофе", ["glamour", "female", "coffee", "гламур", "кофе"]),
    ("137_36", "glam_lady_pickup", "walk_stylized", "feminine", 2, "crouch", "Glamorous Lady Floor Pick Up", "Изящный наклон и подбор предмета", ["glamour", "female", "pickup", "наклон", "гламур"]),
    ("142_18", "confident_runway_walk", "walk_stylized", "feminine", 4, "stand", "Confident Runway Walk", "Уверенная подиумная походка", ["runway", "confident", "walk", "подиум", "походка"]),
    ("142_19", "shy_timid_walk", "walk_stylized", "feminine", 4, "stand", "Shy Timid Walk", "Застенчивая робкая походка", ["shy", "timid", "walk", "застенчивая", "робкая"]),
    ("142_10", "lavish_regal_strut", "walk_stylized", "feminine", 4, "stand", "Lavish Regal Strut", "Величественная аристократичная походка", ["regal", "noble", "lavish", "walk", "величественная", "походка"]),
    ("142_06", "elated_skip_walk", "walk_stylized", "feminine", 4, "stand", "Elated Skip-Step Walk", "Окрылённая восторженная походка", ["elated", "happy", "skip", "walk", "радостная", "походка"]),
    ("142_08", "happy_bouncy_walk", "walk_stylized", "feminine", 4, "stand", "Happy Bouncy Walk", "Радостная лёгкая походка", ["happy", "bouncy", "walk", "весёлая", "походка"]),
    ("142_09", "joyful_stroll", "walk_stylized", "feminine", 4, "stand", "Joyful Playful Stroll", "Жизнерадостная игривая прогулка", ["joyful", "playful", "stroll", "прогулка", "радость"]),
    ("142_13", "relaxed_casual_stroll", "walk_stylized", "feminine", 4, "stand", "Relaxed Casual Stroll", "Расслабленная непринуждённая прогулка", ["relaxed", "casual", "walk", "спокойная", "прогулка"]),
    ("142_20", "singing_rain_jump", "walk_stylized", "feminine", 2, "air", "Singing in the Rain Joy Jump", "Радостный прыжок «под дождём»", ["jump", "joy", "musical", "прыжок", "радость"]),
    ("82_09", "confident_stride", "walk_stylized", "feminine", 4, "stand", "Confident Stride Forward", "Уверенный стремительный шаг", ["confident", "stride", "walk", "уверенный", "шаг"]),
    ("82_10", "sad_downcast_walk", "walk_stylized", "feminine", 4, "stand", "Sad Downcast Walk", "Грустная поникшая походка", ["sad", "emotional", "walk", "грустная", "походка"]),
    ("106_01", "female_natural_walk_a", "walk_stylized", "feminine", 4, "stand", "Female Natural Walk A", "Естественная женская походка A", ["female", "natural", "walk", "женская", "ходьба"]),
    ("106_06", "female_natural_walk_b", "walk_stylized", "feminine", 4, "stand", "Female Natural Walk B", "Естественная женская походка B", ["female", "natural", "walk", "женская", "ходьба"]),
    ("17_01", "angry_walk", "walk_stylized", "neutral", 4, "stand", "Angry Frustrated Walk", "Сердитая раздражённая походка", ["angry", "frustrated", "walk", "злая", "походка"]),
    ("17_03", "stealth_tiptoe_walk", "walk_stylized", "neutral", 4, "crouch", "Stealthy Tiptoe Walk", "Крадущаяся походка на цыпочках", ["stealth", "sneak", "tiptoe", "красться", "стелс"]),
    ("17_06", "jaunty_whistle_walk", "walk_stylized", "neutral", 4, "stand", "Jaunty Whistling Stroll", "Бодрая беззаботная походка", ["jaunty", "cheerful", "walk", "бодрая", "походка"]),
    ("142_04", "cool_swagger_walk", "walk_stylized", "neutral", 4, "stand", "Cool Swagger Walk", "Стильная уверенная походка", ["cool", "swagger", "walk", "стильная", "походка"]),
    ("142_11", "crisp_marching", "walk_stylized", "neutral", 4, "stand", "Crisp Marching Step", "Чёткий строевой марш", ["march", "soldier", "walk", "марш", "шаг"]),
    ("142_16", "scared_cautious_walk", "walk_stylized", "neutral", 4, "crouch", "Scared Cautious Walk", "Испуганная осторожная походка", ["scared", "cautious", "walk", "испуг", "осторожно"]),
    ("139_19", "wounded_limp_walk", "walk_stylized", "neutral", 4, "stand", "Wounded Leg Limp Walk", "Хромающая походка (ранение ноги)", ["wounded", "limp", "injured", "хромота", "ранение"]),
    ("120_21", "robot_walk", "walk_stylized", "neutral", 4, "stand", "Mechanical Robot Walk", "Механическая походка робота", ["robot", "mech", "walk", "робот", "походка"]),

    # --- 4. Yoga, Stretching, Gymnastics & Acrobatics (28 clips) ---
    ("42_01", "full_body_stretch", "fitness_acro", "feminine", 2, "stand", "Full-Body Warmup Stretch", "Полная разминка и растяжка тела", ["stretch", "warmup", "yoga", "растяжка", "разминка"]),
    ("144_30", "yoga_sun_salutation_a", "fitness_acro", "feminine", 2, "crouch", "Yoga Sun Salutation Flow A", "Йога: Приветствие Солнцу (A)", ["yoga", "sun_salutation", "stretch", "йога", "растяжка"]),
    ("144_31", "yoga_sun_salutation_b", "fitness_acro", "feminine", 2, "crouch", "Yoga Sun Salutation Flow B", "Йога: Приветствие Солнцу (B)", ["yoga", "sun_salutation", "flow", "йога", "гибкость"]),
    ("144_01", "female_cartwheel", "fitness_acro", "feminine", 2, "air", "Female Rhythmic Cartwheel", "Гимнастическое колесо (жен.)", ["cartwheel", "gymnastics", "female", "колесо", "гимнастика"]),
    ("144_03", "figure8_arm_flow", "fitness_acro", "feminine", 2, "stand", "Graceful Figure-Eight Arm Flow", "Плавные «восьмёрки» руками", ["stretch", "arms", "gymnastics", "разминка", "руки"]),
    ("144_15", "spin_reach_left", "fitness_acro", "feminine", 2, "stand", "Gymnastic Spin & Reach Left", "Гимнастический поворот и потягивание влево", ["spin", "reach", "gymnastics", "поворот", "гимнастика"]),
    ("144_28", "spin_reach_right", "fitness_acro", "feminine", 2, "stand", "Gymnastic Spin & Reach Right", "Гимнастический поворот и потягивание вправо", ["spin", "reach", "gymnastics", "поворот", "гимнастика"]),
    ("144_22", "lateral_stretch_left", "fitness_acro", "feminine", 2, "stand", "Wide Lateral Stretch Left", "Глубокое боковое вытяжение влево", ["stretch", "reach", "fitness", "растяжка", "фитнес"]),
    ("144_24", "lateral_stretch_right", "fitness_acro", "feminine", 2, "stand", "Wide Lateral Stretch Right", "Глубокое боковое вытяжение вправо", ["stretch", "reach", "fitness", "растяжка", "фитнес"]),
    ("49_02", "one_foot_hop", "fitness_acro", "feminine", 2, "air", "Energetic One-Foot Hop", "Энергичные подскоки на одной ноге", ["hop", "jump", "fitness", "подскоки", "прыжок"]),
    ("49_06", "gym_cartwheel", "fitness_acro", "feminine", 2, "air", "Clean Gymnastics Cartwheel", "Чистое гимнастическое колесо", ["cartwheel", "gymnastics", "acro", "колесо", "акробатика"]),
    ("140_01", "getup_facedown", "fitness_acro", "feminine", 2, "lie", "Get Up From Face Down", "Подъём с пола из положения на животе", ["getup", "floor", "rise", "подъём", "с пола"]),
    ("140_03", "getup_side", "fitness_acro", "feminine", 2, "lie", "Get Up From Lying on Side", "Подъём с пола с бока", ["getup", "side", "rise", "подъём", "с бока"]),
    ("140_08", "getup_back", "fitness_acro", "feminine", 2, "lie", "Get Up From Lying on Back", "Подъём с пола со спины", ["getup", "back", "rise", "подъём", "со спины"]),
    ("13_29", "jumping_jacks_twists", "fitness_acro", "neutral", 2, "air", "Jumping Jacks & Side Twists", "Прыжки джампинг-джек и скрутки", ["workout", "cardio", "jumping_jacks", "тренировка", "прыжки"]),
    ("14_06", "fitness_squats_stretch", "fitness_acro", "neutral", 2, "crouch", "Fitness Cardio Squats & Stretch", "Фитнес-разминка: приседания и растяжка", ["workout", "squats", "stretch", "приседания", "фитнес"]),
    ("75_06", "acro_180_jump", "fitness_acro", "neutral", 2, "air", "Acrobatic 180-Degree Jump", "Акробатический прыжок с разворотом на 180°", ["jump", "180", "acrobatics", "прыжок", "акробатика"]),
    ("75_08", "aerial_360_jump", "fitness_acro", "neutral", 2, "air", "Aerial 360-Degree Spin Jump", "Прыжок с полным оборотом на 360°", ["jump", "360", "spin", "прыжок", "оборот"]),
    ("75_13", "hopscotch_jump", "fitness_acro", "neutral", 2, "air", "Playful Hopscotch Jump", "Прыжки в классики", ["hopscotch", "jump", "playful", "классики", "прыжки"]),
    ("85_01", "break_jump_twist", "fitness_acro", "neutral", 2, "air", "Breakdance Jump Twist", "Брейк-данс прыжок со скруткой", ["breakdance", "jump", "twist", "брейк", "прыжок"]),
    ("85_04", "break_footwork", "fitness_acro", "neutral", 2, "crouch", "Breakdance Fancy Footwork", "Брейк-данс быстрая работа ног", ["breakdance", "footwork", "floor", "брейк", "футворк"]),
    ("85_05", "handstand_kicks", "fitness_acro", "neutral", 2, "air", "Handstand Kicks Acrobatics", "Удары ногами в стойке на руках", ["handstand", "kicks", "acro", "стойка на руках", "акробатика"]),
    ("85_08", "helicopter_spin", "fitness_acro", "neutral", 2, "lie", "Breakdance Helicopter Spin", "Брейк-данс «вертолёт» на полу", ["breakdance", "helicopter", "spin", "вертолёт", "брейк"]),
    ("87_03", "standing_backflip", "fitness_acro", "neutral", 2, "air", "Standing Backflip", "Сальто назад с места", ["backflip", "flip", "acro", "сальто", "акробатика"]),
    ("88_05", "cartwheel_backflip", "fitness_acro", "neutral", 2, "air", "Cartwheel Into Backflip", "Колесо с переходом в сальто назад", ["cartwheel", "backflip", "combo", "колесо", "сальто"]),
    ("89_03", "one_hand_stand_flip", "fitness_acro", "neutral", 2, "air", "Flip Into One-Hand Stand", "Переворот в стойку на одной руке", ["handstand", "flip", "acro", "стойка на руке", "акробатика"]),
    ("90_08", "aerial_side_flip", "fitness_acro", "neutral", 2, "air", "Aerial Side Flip", "Боковое сальто в воздухе", ["sideflip", "flip", "acro", "боковое сальто", "прыжок"]),
    ("90_11", "front_handspring", "fitness_acro", "neutral", 2, "air", "Front Handspring Vault", "Передний переворот с опорой на руки", ["handspring", "flip", "gymnastics", "переворот", "акробатика"]),

    # --- 5. Everyday Living, Sitting & Expressive Acting (28 clips) ---
    ("79_29", "putting_on_dress", "everyday_expressive", "feminine", 2, "stand", "Putting On a Dress", "Надевание платья", ["dress", "fashion", "female", "платье", "одежда"]),
    ("79_84", "combing_hair", "everyday_expressive", "feminine", 2, "stand", "Combing Hair Gently", "Расчёсывание волос", ["hair", "comb", "daily", "волосы", "расчёска"]),
    ("79_41", "sipping_coffee", "everyday_expressive", "feminine", 2, "stand", "Sipping Warm Coffee", "Неспешное чаепитие / кофе", ["coffee", "drink", "cafe", "кофе", "пить"]),
    ("79_17", "playing_violin", "everyday_expressive", "feminine", 2, "stand", "Playing the Violin", "Игра на скрипке", ["violin", "music", "bard", "скрипка", "музыка"]),
    ("79_19", "playing_piano", "everyday_expressive", "feminine", 2, "sit", "Playing the Piano", "Игра на фортепиано", ["piano", "music", "keys", "пианино", "музыка"]),
    ("79_05", "hand_sewing", "everyday_expressive", "feminine", 2, "sit", "Hand Sewing Stitch", "Ручное шитьё и рукоделие", ["sewing", "tailor", "craft", "шитье", "рукоделие"]),
    ("79_69", "overjoyed_happy", "everyday_expressive", "feminine", 2, "stand", "Overjoyed Happy Reaction", "Восторженная радость", ["happy", "joy", "emote", "радость", "восторг"]),
    ("79_72", "emotional_crying", "everyday_expressive", "feminine", 2, "stand", "Emotional Crying Gesture", "Эмоциональный плач", ["cry", "sad", "emote", "плач", "грусть"]),
    ("13_01", "sit_high_stool", "everyday_expressive", "neutral", 2, "sit", "Sit on High Stool & Stand", "Посадка на высокий стул и подъём", ["sit", "stool", "tavern", "стул", "сидеть"]),
    ("13_04", "stool_chin_in_hand", "everyday_expressive", "neutral", 2, "sit", "Sit on Stool, Chin in Hand", "Сидя на табурете, подбородок в руке", ["sit", "think", "chin", "сидеть", "думать"]),
    ("13_14", "hearty_laugh", "everyday_expressive", "neutral", 2, "stand", "Hearty Belly Laugh", "Искренний заразительный смех", ["laugh", "happy", "emote", "смех", "радость"]),
    ("13_23", "sweeping_floor", "everyday_expressive", "neutral", 2, "stand", "Sweeping the Floor", "Подметание пола метлой", ["sweep", "broom", "chore", "метла", "уборка"]),
    ("13_27", "direct_traffic_wave", "everyday_expressive", "neutral", 2, "stand", "Directing Traffic & Waving", "Регулировка движения и взмахи", ["wave", "point", "signal", "махать", "указывать"]),
    ("14_30", "crossed_ankle_think", "everyday_expressive", "neutral", 2, "sit", "Crossed-Ankle Seated Think", "Сидя, нога на ногу, рука у подбородка", ["sit", "think", "relaxed", "сидеть", "размышлять"]),
    ("15_07", "tiptoe_reach_high", "everyday_expressive", "neutral", 2, "stand", "Tiptoe Reach High Forward", "Потягивание на цыпочках за предметом", ["reach", "tiptoe", "grab", "тянуться", "цыпочки"]),
    ("18_08", "conversation_gestures", "everyday_expressive", "neutral", 2, "stand", "Expressive Conversation Gestures", "Живой разговор с жестикуляцией", ["talk", "conversation", "gestures", "разговор", "жесты"]),
    ("18_10", "heated_quarrel", "everyday_expressive", "neutral", 2, "stand", "Heated Quarrel Gestures", "Эмоциональный спор с жестами", ["quarrel", "argue", "angry", "спор", "ссора"]),
    ("75_17", "casual_medium_sit", "everyday_expressive", "neutral", 2, "sit", "Casual Medium Seat Sit", "Обычная посадка на сиденье", ["sit", "chair", "casual", "сесть", "сидеть"]),
    ("75_20", "low_floor_sit", "everyday_expressive", "neutral", 2, "sit", "Low Floor-Level Sit", "Низкая посадка почти на пол", ["sit", "low", "floor", "сесть на пол"]),
    ("79_18", "playing_drums", "everyday_expressive", "neutral", 2, "sit", "Playing Rock Drums", "Игра на ударной установке", ["drums", "music", "band", "барабаны", "музыка"]),
    ("79_31", "writing_chalkboard", "everyday_expressive", "neutral", 2, "stand", "Writing on a Chalkboard", "Письмо мелом на доске", ["write", "board", "teach", "писать", "доска"]),
    ("79_36", "answering_phone", "everyday_expressive", "neutral", 2, "stand", "Answering the Phone", "Ответ на телефонный звонок", ["phone", "call", "talk", "телефон", "звонок"]),
    ("79_43", "painting_easel", "everyday_expressive", "neutral", 2, "stand", "Artist Painting on Easel", "Рисование кистью на мольберте", ["paint", "artist", "craft", "рисовать", "художник"]),
    ("79_68", "shivering_cold", "everyday_expressive", "neutral", 2, "stand", "Shivering Cold Reaction", "Дрожь от холода", ["cold", "shiver", "emote", "холод", "дрожь"]),
    ("79_73", "startled_scared", "everyday_expressive", "neutral", 2, "stand", "Startled Scared Recoil", "Испуганное отшатывание", ["scared", "fear", "emote", "испуг", "страх"]),
    ("79_85", "typing_laptop", "everyday_expressive", "neutral", 2, "sit", "Typing on a Laptop", "Набор текста на ноутбуке", ["typing", "laptop", "work", "ноутбук", "печать"]),
    ("79_93", "weight_lifting", "everyday_expressive", "neutral", 2, "stand", "Weight Lifting Press", "Подъём штанги (тренировка)", ["weights", "gym", "lift", "штанга", "тренировка"]),
    ("82_05", "sit_ground_relax", "everyday_expressive", "neutral", 2, "sit", "Sitting on Ground Relaxing", "Расслабленный отдых сидя на земле", ["sit", "ground", "relax", "отдых", "сидеть"]),

    # --- 6. Tai Chi, Karate Kata, Swordplay & Female Combat (20 clips) ---
    ("144_05", "female_front_kick", "martial_arts", "feminine", 4, "stand", "Female High Front Kick", "Женский высокий прямой удар ногой", ["female", "kick", "martial", "женский", "удар ногой"]),
    ("144_09", "female_left_kick", "martial_arts", "feminine", 4, "stand", "Female Left Front Kick", "Женский прямой удар левой ногой", ["female", "kick", "left", "удар ногой", "бой"]),
    ("144_07", "female_left_block", "martial_arts", "feminine", 4, "stand", "Female Left Martial Block", "Женский защитный блок слева", ["female", "block", "defense", "блок", "защита"]),
    ("144_26", "female_right_block", "martial_arts", "feminine", 4, "stand", "Female Right Martial Block", "Женский защитный блок справа", ["female", "block", "defense", "блок", "защита"]),
    ("144_11", "female_lunge_left", "martial_arts", "feminine", 4, "stand", "Female Combat Lunge Left", "Женский боевой выпад влево", ["female", "lunge", "combat", "выпад", "бой"]),
    ("144_17", "female_lunge_fwd", "martial_arts", "feminine", 4, "stand", "Female Combat Lunge Forward", "Женский боевой выпад вперёд", ["female", "lunge", "attack", "выпад", "атака"]),
    ("144_13", "female_left_punch", "martial_arts", "feminine", 4, "stand", "Female Left Punch Combo", "Женская серия ударов левой", ["female", "punch", "boxing", "удар", "бокс"]),
    ("144_20", "female_boxing_combo", "martial_arts", "feminine", 4, "stand", "Female Boxing Punch Sequence", "Женская боксёрская комбинация", ["female", "boxing", "combo", "бокс", "серия"]),
    ("12_04", "tai_chi_form", "martial_arts", "neutral", 4, "stand", "Flowing Tai Chi Form", "Плавная форма тайцзицюань", ["taichi", "kungfu", "zen", "тайцзи", "ушу"]),
    ("02_05", "power_straight_punch", "martial_arts", "neutral", 4, "stand", "Power Straight Punch Strike", "Силовой прямой удар кулаком", ["punch", "strike", "combat", "удар", "кулак"]),
    ("02_07", "swordplay_duel_a", "martial_arts", "neutral", 4, "stand", "Dynamic Swordplay Duel A", "Фехтование на мечах (связка A)", ["sword", "duel", "fencing", "меч", "фехтование"]),
    ("02_08", "swordplay_duel_b", "martial_arts", "neutral", 4, "stand", "Dynamic Swordplay Duel B", "Фехтование на мечах (связка B)", ["sword", "duel", "slash", "меч", "бой"]),
    ("135_01", "karate_bassai_kata", "martial_arts", "neutral", 4, "stand", "Karate Bassai Kata", "Каратэ: ката Бассай", ["karate", "kata", "martial", "каратэ", "ката"]),
    ("135_02", "karate_empi_kata", "martial_arts", "neutral", 4, "stand", "Karate Empi Elbow Kata", "Каратэ: ката Эмпи", ["karate", "empi", "kata", "каратэ", "локоть"]),
    ("135_04", "martial_front_kick", "martial_arts", "neutral", 4, "stand", "Martial Front Snap Kick", "Прямой удар ногой (маэ-гэри)", ["karate", "kick", "maegeri", "каратэ", "пинок"]),
    ("135_05", "karate_gedan_barai", "martial_arts", "neutral", 4, "stand", "Karate Gedan Barai Low Block", "Каратэ: нижний блок гэдан-барай", ["karate", "block", "defense", "каратэ", "блок"]),
    ("135_06", "karate_heian_shodan", "martial_arts", "neutral", 4, "stand", "Karate Heian Shodan Kata", "Каратэ: ката Хэйан Сёдан", ["karate", "kata", "heian", "каратэ", "ката"]),
    ("135_07", "mawashi_roundhouse", "martial_arts", "neutral", 4, "stand", "Spinning Roundhouse Kick (Mawashi)", "Круговой удар ногой (маваси-гэри)", ["karate", "roundhouse", "kick", "маваси", "удар ногой"]),
    ("135_09", "karate_oi_zuki", "martial_arts", "neutral", 4, "stand", "Stepping Lunge Punch (Oi-Zuki)", "Выпад с ударом кулаком (ой-дзуки)", ["karate", "punch", "lunge", "каратэ", "выпад"]),
    ("135_11", "yoko_geri_sidekick", "martial_arts", "neutral", 4, "stand", "Side Thrust Kick (Yoko-Geri)", "Боковой пробивной удар ногой (ёко-гэри)", ["karate", "sidekick", "kick", "боковой удар", "каратэ"]),
]


def _trial_rel_url(trial_code: str) -> tuple[str, str]:
    subj_str = trial_code.split("_")[0]
    subj_dir = subj_str.zfill(3)
    rel = f"{subj_dir}/{trial_code}.bvh"
    url = f"{CMU_RAW_BASE}/{rel}"
    return rel, url


def fetch_cmu_mocap(
    dest_dir: str | Path = "/tmp/pcc_anim_sources/cmu_mocap",
    *,
    force: bool = False,
    max_workers: int = 12,
    verbose: bool = True,
) -> dict[str, Any]:
    """Downloads all curated CMU Graphics Lab `.bvh` mocap trials in parallel to `dest_dir`."""
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    downloaded: list[str] = []
    skipped: list[str] = []
    errors: list[str] = []

    def _download_one(trial_code: str) -> tuple[str, str]:
        rel, url = _trial_rel_url(trial_code)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size > 1000 and not force:
            return ("skip", str(target))
        req = urllib.request.Request(url, headers={"User-Agent": "pixel-character-craft/2.3"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        if len(data) < 500 or b"HIERARCHY" not in data[:256]:
            raise ValueError(f"Invalid BVH payload for {trial_code}")
        target.write_bytes(data)
        return ("ok", str(target))

    trial_codes = [t[0] for t in CMU_CURATED_TRIALS]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(_download_one, tc): tc for tc in trial_codes}
        done_cnt = 0
        for fut in concurrent.futures.as_completed(futs):
            tc = futs[fut]
            done_cnt += 1
            try:
                status, path_s = fut.result()
                if status == "ok":
                    downloaded.append(path_s)
                else:
                    skipped.append(path_s)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{tc}: {exc}")
            if verbose and (done_cnt % 40 == 0 or done_cnt == len(trial_codes)):
                print(
                    f"[CMU-FETCH] {done_cnt:3d}/{len(trial_codes)} "
                    f"(downloaded={len(downloaded)}, cached={len(skipped)}, errors={len(errors)})"
                )

    return {
        "dest": str(dest),
        "total": len(trial_codes),
        "downloaded": len(downloaded),
        "skipped": len(skipped),
        "errors": errors,
    }


# ==============================================================================
# Smart Motion Window & Expressive 4-Keyframe Sampling + Hero Yaw Alignment
# ==============================================================================


def _pose_feature_vec(joints: dict[str, np.ndarray]) -> np.ndarray:
    """Pelvis-relative 3D joint feature vector for velocity energy & pose-separation scoring."""
    pelv = joints.get("hips")
    if pelv is None:
        pelv = 0.5 * (joints["r_hip"] + joints["l_hip"])
    keys = (
        "head",
        "r_elbow", "r_hand",
        "l_elbow", "l_hand",
        "r_knee", "r_ankle",
        "l_knee", "l_ankle",
    )
    parts = [joints[k] - pelv for k in keys if k in joints]
    return np.concatenate(parts, axis=0) if parts else np.zeros(3, dtype=np.float64)


def _rot_y_mat(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)


def sample_cmu_active_frames(
    reader: BvhAnimationReader,
    *,
    n_frames: int = 4,
) -> tuple[dict[str, np.ndarray], list[dict[str, np.ndarray]], float]:
    """
    Trims leading/trailing T-pose & static idle segments, locates the most expressive
    1.0–2.4s active motion window, selects `n_frames` chronological keyframes with maximum
    visual pose separation, and rotates the window cleanly around +Y so the character's
    dominant heading faces `+Z` (making `SE` 3/4 view always face the camera!).
    """
    rest_norm = apply_coord_rotation(
        reader._extract_mapped_joints(reader.rest_positions), reader.norm_rot
    )
    total = reader.num_frames
    if total <= n_frames:
        return reader.sample_clip_joints(n_frames=n_frames)

    # Sample ~150 evenly spaced frames (~25-30fps on 120fps CMU clips) for fast energy profiling
    ft = max(1e-4, float(reader.frame_time))
    target_step_sec = 0.04
    stride = max(1, int(round(target_step_sec / ft)))
    if total // stride > 220:
        stride = max(1, total // 220)

    sample_indices = list(range(0, total, stride))
    if sample_indices[-1] != total - 1:
        sample_indices.append(total - 1)
    dt_samp = stride * ft

    sampled_joints: list[dict[str, np.ndarray]] = []
    feats: list[np.ndarray] = []
    for fi in sample_indices:
        pos = reader._eval_fk(reader.frames[fi])
        jn = apply_coord_rotation(reader._extract_mapped_joints(pos), reader.norm_rot)
        sampled_joints.append(jn)
        feats.append(_pose_feature_vec(jn))

    feat_mat = np.stack(feats, axis=0)  # (M, D)
    m = feat_mat.shape[0]
    if m <= n_frames:
        chosen = sampled_joints[:n_frames]
        while len(chosen) < n_frames:
            chosen.append(chosen[-1])
        return rest_norm, chosen, reader.duration

    # Per-step pelvis-relative motion velocity energy
    diffs = np.linalg.norm(np.diff(feat_mat, axis=0), axis=1)
    energy = np.concatenate([[diffs[0]], diffs])
    # Smooth with 3-tap kernel
    if m >= 3:
        energy = np.convolve(energy, np.array([0.25, 0.5, 0.25]), mode="same")

    # Trim leading & trailing static T-pose / standing pauses
    e_max = float(np.max(energy))
    lo, hi = 0, m - 1
    if e_max > 1e-4:
        thr = 0.14 * e_max
        active = np.where(energy >= thr)[0]
        if len(active) >= n_frames:
            lo = int(active[0])
            hi = int(active[-1])
        # Always skip the very first 2 frames when long clip starts in calibration T-pose
        if hi - lo > 12 and lo == 0:
            lo = min(2, hi - n_frames)

    # Slide a 1.0–2.4s window over [lo, hi] to capture the peak expressive motion phrase
    span = hi - lo + 1
    win_len = max(n_frames, min(span, int(round(1.8 / max(1e-3, dt_samp)))))
    best_score = -1.0
    best_w0, best_w1 = lo, min(hi, lo + win_len - 1)
    for w0 in range(lo, hi - win_len + 2):
        w1 = w0 + win_len - 1
        seg = feat_mat[w0 : w1 + 1]
        e_sum = float(np.sum(energy[w0 : w1 + 1]))
        var_sum = float(np.sum(np.var(seg, axis=0)))
        sc = e_sum + 2.2 * math.sqrt(max(0.0, var_sum)) * win_len * 0.15
        if sc > best_score:
            best_score = sc
            best_w0, best_w1 = w0, w1

    # Select 4 chronological keyframes inside [best_w0, best_w1] maximizing visual pose separation
    seg_len = best_w1 - best_w0 + 1
    if seg_len <= n_frames:
        picked_idx = [min(best_w1, best_w0 + k) for k in range(n_frames)]
    elif n_frames == 4:
        # Divide active window into 4 chronological buckets and pick best pose-separated quartet
        buckets: list[list[int]] = []
        for b in range(4):
            b0 = best_w0 + int(math.floor(b * seg_len / 4.0))
            b1 = best_w0 + int(math.ceil((b + 1) * seg_len / 4.0)) - 1
            b1 = max(b0, min(best_w1, b1))
            if b1 - b0 + 1 <= 5:
                cands = list(range(b0, b1 + 1))
            else:
                cands = sorted(set(int(round(x)) for x in np.linspace(b0, b1, 5)))
            buckets.append(cands)

        best_q = (buckets[0][0], buckets[1][0], buckets[2][0], buckets[3][0])
        best_q_sc = -1.0
        for i0 in buckets[0]:
            f0 = feat_mat[i0]
            for i1 in buckets[1]:
                if i1 <= i0:
                    continue
                f1 = feat_mat[i1]
                d01 = float(np.linalg.norm(f1 - f0))
                for i2 in buckets[2]:
                    if i2 <= i1:
                        continue
                    f2 = feat_mat[i2]
                    d12 = float(np.linalg.norm(f2 - f1))
                    d02 = float(np.linalg.norm(f2 - f0))
                    for i3 in buckets[3]:
                        if i3 <= i2:
                            continue
                        f3 = feat_mat[i3]
                        d23 = float(np.linalg.norm(f3 - f2))
                        d13 = float(np.linalg.norm(f3 - f1))
                        d03 = float(np.linalg.norm(f3 - f0))
                        min_step = min(d01, d12, d23)
                        min_all = min(min_step, d02, d13, d03)
                        sc = 1.4 * min_step + 0.8 * min_all + 0.25 * (d01 + d12 + d23)
                        if sc > best_q_sc:
                            best_q_sc = sc
                            best_q = (i0, i1, i2, i3)
        picked_idx = list(best_q)
    else:
        picked_idx = [int(round(x)) for x in np.linspace(best_w0, best_w1, n_frames)]

    chosen_frames = [sampled_joints[i] for i in picked_idx]

    # Auto-orient the chosen window around +Y so dominant torso forward faces +Z (clean SE hero view!)
    fwd_accum = np.zeros(3, dtype=np.float64)
    up_y = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    for k, fr in enumerate(chosen_frames):
        pelv = fr.get("hips", 0.5 * (fr["r_hip"] + fr["l_hip"]))
        chest = fr.get("chest", fr.get("spine", pelv + up_y))
        sp_u = _unit3(chest - pelv, (0.0, 1.0, 0.0))
        upright_w = max(0.05, float(sp_u[1]))
        # Slightly favor earlier frames so spins/turns begin facing the camera cleanly
        time_w = 1.35 if k < 2 else 0.80
        w = upright_w * time_w
        if "l_shoulder" in fr and "r_shoulder" in fr:
            d_sh = fr["l_shoulder"] - fr["r_shoulder"]
            f_sh = np.cross(np.array([d_sh[0], 0.0, d_sh[2]]), up_y)
            if np.linalg.norm(f_sh) > 1e-4:
                fwd_accum += _unit3(f_sh, (0.0, 0.0, 1.0)) * (0.7 * w)
        if "l_hip" in fr and "r_hip" in fr:
            d_hp = fr["l_hip"] - fr["r_hip"]
            f_hp = np.cross(np.array([d_hp[0], 0.0, d_hp[2]]), up_y)
            if np.linalg.norm(f_hp) > 1e-4:
                fwd_accum += _unit3(f_hp, (0.0, 0.0, 1.0)) * (0.3 * w)

    if np.linalg.norm(fwd_accum) > 1e-4:
        mean_yaw = math.atan2(float(fwd_accum[0]), float(fwd_accum[2]))
        if abs(math.degrees(mean_yaw)) > 8.0:
            Ry = _rot_y_mat(-mean_yaw)
            chosen_frames = [apply_coord_rotation(fr, Ry) for fr in chosen_frames]

    win_dur = max(0.25, (best_w1 - best_w0) * dt_samp)
    return rest_norm, chosen_frames, win_dur


def _default_cmu_durations(cat: str, slug: str) -> list[float]:
    if cat in ("dance_ballet", "dance_social"):
        return [0.16, 0.16, 0.16, 0.16]
    if cat == "walk_stylized":
        return [0.15, 0.15, 0.15, 0.15] if "wait" not in slug else [0.26, 0.26, 0.26, 0.26]
    if cat == "fitness_acro":
        if any(k in slug for k in ("flip", "cartwheel", "jump", "hop", "handspring")):
            return [0.12, 0.12, 0.12, 0.14]
        return [0.22, 0.22, 0.22, 0.22]
    if cat == "martial_arts":
        return [0.13, 0.11, 0.13, 0.15] if "tai_chi" not in slug else [0.26, 0.26, 0.26, 0.26]
    return [0.20, 0.20, 0.20, 0.20]


def discover_cmu_clips(
    sources_dir: str | Path = "/tmp/pcc_anim_sources/cmu_mocap",
) -> list[dict[str, Any]]:
    """Returns metadata specs for all downloaded curated CMU mocap BVH files in `sources_dir`."""
    sroot = Path(sources_dir)
    specs: list[dict[str, Any]] = []
    for trial_code, slug, cat, body_style, dirs, height_mode, en_label, ru_label, extra_tags in CMU_CURATED_TRIALS:
        rel, _url = _trial_rel_url(trial_code)
        bvh_p = sroot / rel
        if not bvh_p.exists():
            continue
        act_id = f"cmu_{trial_code}_{slug}"
        emoji = _CMU_CAT_EMOJI[cat]
        tags = list(dict.fromkeys([
            "cmu",
            "mocap",
            "bvh",
            cat,
            body_style,
            *extra_tags,
            *[w for w in slug.split("_") if len(w) > 1],
        ]))
        specs.append({
            "id": act_id,
            "trialCode": trial_code,
            "bvhPath": str(bvh_p),
            "label": f"{emoji} {en_label}",
            "enLabel": en_label,
            "ruLabel": ru_label,
            "cat": cat,
            "kind": "animation",
            "slotLayout": "motion_4",
            "bodyStyle": body_style,
            "source": "CMU Mocap (Public Domain)",
            "sourcePack": "cmu_mocap",
            "sourceClip": f"{trial_code}.bvh",
            "license": "Public Domain (CMU)",
            "tags": tags,
            "dirs": int(dirs),
            "propScope": "none",
            "heightMode": height_mode,
            "frameCount": 4,
            "defaultDurations": _default_cmu_durations(cat, slug),
        })
    return specs


def build_cmu_mocap(
    sources_dir: str | Path = "/tmp/pcc_anim_sources/cmu_mocap",
    man_root: str | Path | None = None,
    *,
    archetypes: list[str] | None = None,
    merge_catalog: bool = True,
    verbose: bool = True,
) -> dict[str, Any]:
    """
    Retargets all curated CMU Mocap BVH clips for `oakhaven_96` & `studio_64` and merges them
    cleanly into the unified library catalogs.
    """
    from .cc0_library import merge_entries_into_catalogs

    repo_root = Path(__file__).resolve().parent.parent.parent
    mroot = Path(man_root) if man_root is not None else (repo_root / "mannequins")
    target_archs = list(archetypes) if archetypes is not None else ["oakhaven_96", "studio_64"]

    specs = discover_cmu_clips(sources_dir)
    if not specs:
        raise FileNotFoundError(
            f"No curated CMU `.bvh` files found in {sources_dir}. "
            "Run `pcc fetch-cmu-mocap --dest /tmp/pcc_anim_sources/cmu_mocap` first."
        )

    # Pre-parse and sample active 4-frame trajectories ONCE across all archetypes!
    sampled: dict[str, tuple[dict[str, np.ndarray], list[dict[str, np.ndarray]], float]] = {}
    for idx, spec in enumerate(specs, start=1):
        reader = BvhAnimationReader(spec["bvhPath"])
        sampled[spec["id"]] = sample_cmu_active_frames(reader, n_frames=4)
        if verbose and (idx % 40 == 0 or idx == len(specs)):
            print(f"[CMU-SAMPLE] {idx:3d}/{len(specs)} clips sampled")

    total_audit = {"clipFrames": 0, "clampedSlots": 0, "seamTouches": 0, "cardsBuilt": 0}
    arch_entries: dict[str, list[dict[str, Any]]] = {}

    for aid in target_archs:
        cfg = ARCHETYPES[aid]
        cell = int(cfg["cell"])
        if aid == "studio_64":
            act_dir = mroot / "actions"
            path_prefix = "mannequins/"
        else:
            act_dir = mroot / aid / "actions"
            path_prefix = ""

        def _rel(p: Path) -> str:
            rel = p.relative_to(mroot).as_posix()
            return f"{path_prefix}{rel}" if path_prefix else rel

        entries: list[dict[str, Any]] = []
        for idx, spec in enumerate(specs, start=1):
            rest_j, frames_j, _dur = sampled[spec["id"]]
            rep = export_retargeted_action(
                rest_j,
                frames_j,
                aid,
                spec["id"],
                act_dir,
                dirs=int(spec["dirs"]),
                n_frames=4,
                clip_name=spec["id"],
                body_style=spec["bodyStyle"],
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

            if verbose and (idx % 40 == 0 or idx == len(specs)):
                print(
                    f"[CMU-BUILD] {aid:11s} {idx:3d}/{len(specs)} "
                    f"(clips={total_audit['clipFrames']}, clamps={total_audit['clampedSlots']}, "
                    f"seams={total_audit['seamTouches']})"
                )
        arch_entries[aid] = entries

    if merge_catalog:
        merge_entries_into_catalogs(mroot, arch_entries)

    return {
        "cmuClipsPerArchetype": len(specs),
        "archetypes": target_archs,
        "audit": total_audit,
    }
