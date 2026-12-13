"""
Real 3D Female Photo-Posing Importer (`opensegra/ai-library` + `wquguru/shisei`).
=================================================================================
Converts 225 real 33-landmark MediaPipe 3D world pose fits (MIT / CC0-1.0) into
graceful feminine studio mannequins rendered as 4-angle turntable cards
(`S / SE / E / NE`, `slotLayout="turntable_4"`, `bodyStyle="feminine"`), with:
  - Right-handed MediaPipe -> PCC axis conversion `(x, -y, -z)` (`det == +1`, zero mirroring)
  - Multi-angle quality selection with upright preference & 180-deg Z-roll recovery
  - Camera-space yaw canonicalization so Slot 0 is clean Front/Hero view
  - Graceful lower-body reconstruction for waist-up Portrait crops
  - Exact anatomical segment-length normalization & zero-clip anti-seam framing
  - Complete bilingual English (`enLabel`) + idiomatic Russian (`ruLabel`) metadata
"""

from __future__ import annotations

import json
import math
import re
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

from ..specs import ARCHETYPES
from .glb_retarget import _unit3, export_turntable_pose

# ==============================================================================
# Opensegra Source URLs & Pure-ASCII Unicode-Escaped Angle Keys
# ==============================================================================

OPENSEGRA_URLS: dict[str, str] = {
    "catalogue.json": "https://raw.githubusercontent.com/opensegra/ai-library/main/data/catalogue.json",
    "autofit.json": "https://raw.githubusercontent.com/opensegra/ai-library/main/data/fits/autofit.json",
}

# Angle keys inside Opensegra autofit.json (written via unicode escapes to keep .py 100% CJK-free)
_ANG_FRONT = "\u6b63\u9762"
_ANG_DIAG = "\u659c\u3081"
_ANG_SIDE = "\u6a2a"
_ANG_HIGH = "\u4e0a\u304b\u3089"
_ANG_LOW = "\u4e0b\u304b\u3089"
_ANGLE_ORDER: tuple[str, ...] = (_ANG_FRONT, _ANG_DIAG, _ANG_SIDE, _ANG_HIGH, _ANG_LOW)

SINGLE_PERSON_LINES: tuple[str, ...] = ("Glamour", "Portrait", "Everyday")

# ==============================================================================
# 7 Photo-Posing Canonical Categories (EN + RU)
# ==============================================================================

PHOTO_CATEGORIES: list[dict[str, str]] = [
    {
        "id": "photo_glamour",
        "emoji": "💃",
        "group": "photo_pose",
        "enLabel": "Glamour & Editorial Standing",
        "ruLabel": "Гламур и подиумные стойки",
    },
    {
        "id": "photo_standing",
        "emoji": "🧍",
        "group": "photo_pose",
        "enLabel": "Everyday & Fashion Standing",
        "ruLabel": "Повседневные фото-стойки",
    },
    {
        "id": "photo_sitting",
        "emoji": "🪑",
        "group": "photo_pose",
        "enLabel": "Sitting, Side-Sit & Squatting",
        "ruLabel": "Позы сидя и на корточках",
    },
    {
        "id": "photo_kneeling",
        "emoji": "🧎",
        "group": "photo_pose",
        "enLabel": "Kneeling & Floor Poses",
        "ruLabel": "На коленях и напольные позы",
    },
    {
        "id": "photo_lying",
        "emoji": "🛋️",
        "group": "photo_pose",
        "enLabel": "Lying & Reclining Poses",
        "ruLabel": "Позы лёжа и полулёжа",
    },
    {
        "id": "photo_flexibility",
        "emoji": "🤸",
        "group": "photo_pose",
        "enLabel": "Flexibility, Splits & Arches",
        "ruLabel": "Гибкость, шпагаты и прогибы",
    },
    {
        "id": "photo_gestures",
        "emoji": "📸",
        "group": "photo_pose",
        "enLabel": "Portrait & Studio Gestures",
        "ruLabel": "Портретные жесты и ракурсы",
    },
]

_PHOTO_CAT_EMOJI: dict[str, str] = {c["id"]: c["emoji"] for c in PHOTO_CATEGORIES}

# Canonical standing rest skeleton in MediaPipe-compatible meter scale (+Y up, +Z forward, +X left)
MEDIAPIPE_REST_JOINTS: dict[str, np.ndarray] = {
    "hips": np.array([0.0, 0.90, 0.0], dtype=np.float64),
    "spine": np.array([0.0, 1.12, 0.0], dtype=np.float64),
    "chest": np.array([0.0, 1.38, 0.0], dtype=np.float64),
    "neck": np.array([0.0, 1.46, 0.0], dtype=np.float64),
    "head": np.array([0.0, 1.58, 0.0], dtype=np.float64),
    "r_shoulder": np.array([-0.15, 1.38, 0.0], dtype=np.float64),
    "r_elbow": np.array([-0.22, 1.12, 0.0], dtype=np.float64),
    "r_hand": np.array([-0.24, 0.88, 0.02], dtype=np.float64),
    "l_shoulder": np.array([+0.15, 1.38, 0.0], dtype=np.float64),
    "l_elbow": np.array([+0.22, 1.12, 0.0], dtype=np.float64),
    "l_hand": np.array([+0.24, 0.88, 0.02], dtype=np.float64),
    "r_hip": np.array([-0.10, 0.90, 0.0], dtype=np.float64),
    "r_knee": np.array([-0.10, 0.49, 0.0], dtype=np.float64),
    "r_ankle": np.array([-0.10, 0.08, 0.0], dtype=np.float64),
    "r_toe": np.array([-0.10, 0.04, 0.14], dtype=np.float64),
    "l_hip": np.array([+0.10, 0.90, 0.0], dtype=np.float64),
    "l_knee": np.array([+0.10, 0.49, 0.0], dtype=np.float64),
    "l_ankle": np.array([+0.10, 0.08, 0.0], dtype=np.float64),
    "l_toe": np.array([+0.10, 0.04, 0.14], dtype=np.float64),
}

# ==============================================================================
# Complete Idiomatic Russian Translations for All 225 Valid Single Poses
# ==============================================================================

POSE_RU_LABELS: dict[str, str] = {
    # --- Glamour (79 valid) ---
    "P-GL-001": "S-образная стойка, бедро отведено в сторону",
    "P-GL-002": "Прогиб в спине, обе руки приподнимают волосы",
    "P-GL-003": "Бедро отведено в сторону, взгляд через плечо",
    "P-GL-004": "Наклон вперёд, ладони на коленях",
    "P-GL-005": "Стоя, колено прижато к груди, спина прогнута",
    "P-GL-006": "Ладони на стене, бёдра отведены назад",
    "P-GL-007": "Стоя спиной, взгляд назад через плечо",
    "P-GL-008": "Стоя, нога поднята к плечу, захват за щиколотку",
    "P-GL-009": "Руки собирают волосы вверх, лёгкий прогиб",
    "P-GL-010": "Стоя, руки прижимают локти к груди",
    "P-GL-011": "На носочках, обе руки вытянуты вверх, поворот талии",
    "P-GL-012": "Стоя в V-балансе, нога высоко поднята в сторону",
    "P-GL-013": "Руки за спиной, грудь расправлена вперёд",
    "P-GL-014": "Глубокий наклон стоя, ладони на полу",
    "P-GL-015": "Руки на бёдрах, колено развёрнуто внутрь, прогиб",
    "P-GL-016": "Сидя боком с опорой на руку, плавный изгиб корпуса",
    "P-GL-017": "На коленях на пятках, грудь вперёд, прогиб в спине",
    "P-GL-018": "Сидя, колени широко разведены, опора руками сзади",
    "P-GL-019": "Сидя, колени разведены, ладони на коленях",
    "P-GL-020": "Сидя в широком V-шпагате, опора руками сзади",
    "P-GL-021": "Сидя, одна нога поднята вверх, захват за щиколотку",
    "P-GL-022": "Полулёжа на обоих локтях, колени широко разведены",
    "P-GL-023": "Сидя с вытянутыми ногами, опора на один локоть",
    "P-GL-024": "Сидя, руки придерживают разведённые ноги",
    "P-GL-025": "Сидя, обнимая одно колено, спина прогнута",
    "P-GL-026": "Сидя боком, руки собирают волосы вверх",
    "P-GL-027": "W-посадка, опора руками спереди, корпус вперёд",
    "P-GL-028": "Сидя с одним поднятым коленом, руки сзади",
    "P-GL-029": "Сидя, одна нога широко отведена в сторону",
    "P-GL-030": "Сидя, обнимая колени, лёгкий разворот",
    "P-GL-031": "На коленях, прогиб корпуса назад, руки за головой",
    "P-GL-032": "На четвереньках, прогиб в спине, взгляд вперёд",
    "P-GL-033": "На коленях с широкой постановкой, таз опущен",
    "P-GL-034": "На коленях на пятках, руки приподнимают волосы",
    "P-GL-035": "На одном колене, ладонь на бедре",
    "P-GL-036": "Широкий присед на коленях, руки вытянуты вперёд",
    "P-GL-037": "Широкая стойка на коленях, руки поднимают волосы",
    "P-GL-038": "На коленях, глубокий прогиб назад, ладони на пятках",
    "P-GL-039": "На коленях, поворот талии, одна рука поднята",
    "P-GL-040": "Кошачий прогиб, грудь к полу, бёдра подняты вверх",
    "P-GL-041": "На четвереньках, одна нога высоко поднята назад",
    "P-GL-042": "На коленях, колени разведены, обе ладони на полу спереди",
    "P-GL-043": "На коленях, бёдра выведены вперёд",
    "P-GL-044": "На коленях, опора рукой сбоку, плавный изгиб тела",
    "P-GL-045": "На коленях с прогибом, рука тянется к пятке",
    "P-GL-046": "Лёжа на боку, изгиб талии, одна нога согнута",
    "P-GL-047": "Лёжа на животе, подбородок на ладонях, стопы подняты",
    "P-GL-048": "Лёжа на животе, корпус поднят в глубоком прогибе",
    "P-GL-049": "Лёжа на спине с приподнятой спиной, нога поднята вверх",
    "P-GL-050": "Лёжа на спине, сомкнутые колени опущены в сторону",
    "P-GL-051": "Лёжа на животе с опорой на локти, ноги вытянуты",
    "P-GL-052": "Лёжа на боку, руки над головой, S-изгиб тела",
    "P-GL-053": "Лёжа на боку в расслабленной студийной позе",
    "P-GL-054": "Лёжа на животе, бёдра высоко приподняты",
    "P-GL-055": "Лёжа на спине, ноги высоко подняты в форме V",
    "P-GL-056": "Лёжа на спине, прогиб в пояснице, руки над головой",
    "P-GL-057": "Лёжа на животе, взгляд назад, колено отведено вбок",
    "P-GL-058": "Лёжа на боку, верхняя нога поднята вверх, захват щиколотки",
    "P-GL-059": "Лёжа на спине, оба колена согнуты, рука над головой",
    "P-GL-060": "Лёжа на животе, колени разведены в стороны",
    "P-GL-061": "Лёжа на боку в пол-оборота, акцент на линии бедра",
    "P-GL-062": "Лёжа на спине, оба колена подтянуты к груди",
    "P-GL-063": "Лёжа на животе, подбородок на руке, одна нога поднята",
    "P-GL-064": "Лёжа на спине, одно колено свободно отведено в сторону",
    "P-GL-065": "Полулёжа на локтях, одно колено поднято",
    "P-GL-066": "Полумостик, таз поднят высоко, колени разведены",
    "P-GL-067": "Перекат ногами за голову с обхватом бёдер (вид сбоку)",
    "P-GL-068": "Перекат ногами за голову, носки тянутся к полу",
    "P-GL-070": "Глубокий широкий присед с разведёнными коленями",
    "P-GL-071": "Широкий присед на носочках, ладони на полу",
    "P-GL-072": "Полный гимнастический мостик на руках и ногах",
    "P-GL-073": "Вертикальный шпагат стоя, нога высоко поднята назад",
    "P-GL-074": "Продольный шпагат с прогибом корпуса назад",
    "P-GL-075": "Поперечный шпагат с прямой спиной",
    "P-GL-076": "Стойка на лопатках («берёзка»), ноги разведены в V",
    "P-GL-077": "Глубокий прогиб с колен, ладони касаются пола",
    "P-GL-078": "Широкий присед, руки заведены за голову",
    "P-GL-079": "Мостик на одной ноге, вторая вытянута вверх",
    "P-GL-080": "Поза обратного стола, бёдра подняты вверх",
    # --- Everyday (73 valid) ---
    "P-EV-001": "Сидя с отклонением назад, одно колено поднято",
    "P-EV-002": "Сидя с опорой на руку, ноги вытянуты вперёд",
    "P-EV-003": "Сидя, обе руки сзади для опоры, грудь расправлена",
    "P-EV-004": "Сидя с поднятыми коленями, наклон коленей влево",
    "P-EV-005": "Сидя, одно колено поднято, рука в волосах",
    "P-EV-006": "Сидя, ноги вытянуты по диагонали, рука на бедре",
    "P-EV-007": "Полулёжа с опорой на оба локтя",
    "P-EV-008": "Сидя, колени подняты, руки за головой",
    "P-EV-009": "Сидя с наклоном вправо и опорой на локоть",
    "P-EV-010": "Сидя, рука свободно лежит на щиколотке",
    "P-EV-011": "Сидя, руки за головой, лёгкий прогиб в груди",
    "P-EV-012": "Сидя с поднятым коленом, подбородок на ладони",
    "P-EV-013": "Сидя с отклонением назад, обе ноги приподняты",
    "P-EV-014": "Сидя, одно колено поднято, рука держит щиколотку",
    "P-EV-015": "Классический контрапост стоя, рука на бедре",
    "P-EV-016": "Стоя, обе руки красиво приподнимают волосы",
    "P-EV-017": "Стоя, взгляд назад через плечо",
    "P-EV-018": "Уверенная стойка, обе руки на бёдрах",
    "P-EV-019": "Стоя, обе руки вытянуты высоко над головой",
    "P-EV-020": "Стоя, одна рука заведена за голову",
    "P-EV-021": "Стоя, одна рука у шеи, другая на бедре",
    "P-EV-022": "Стоя, руки отведены назад, плечи расправлены",
    "P-EV-023": "Стоя, одна стопа игриво приподнята назад",
    "P-EV-024": "Стоя, ноги на ширине плеч, руки на бёдрах",
    "P-EV-025": "Стоя, одна рука поднята вверх, бедро отведено вбок",
    "P-EV-026": "Стоя, обе ладони на затылке",
    "P-EV-027": "Лёгкая подиумная стойка в движении",
    "P-EV-028": "Стоя на носочках, руки подняты в форме V",
    "P-EV-029": "На коленях, ладони спокойно лежат на бёдрах",
    "P-EV-030": "На коленях, руки заведены за голову",
    "P-EV-031": "На одном колене, рука опирается на колено",
    "P-EV-032": "На коленях, корпус плавно прогнут назад",
    "P-EV-033": "На коленях, обе руки вытянуты вверх",
    "P-EV-034": "На коленях, одна рука в волосах, другая на бедре",
    "P-EV-035": "На одном колене, взгляд направлен вверх",
    "P-EV-036": "На коленях, боковой наклон с опорой рукой на пол",
    "P-EV-037": "На коленях, руки на бёдрах, спина прогнута",
    "P-EV-038": "На коленях, бедро отведено вбок, одна рука поднята",
    "P-EV-039": "W-посадка, ладони на бёдрах",
    "P-EV-040": "W-посадка, обе ладони опираются на пол спереди",
    "P-EV-041": "W-посадка, руки заведены за голову",
    "P-EV-042": "W-посадка, опора ладонями на пол сзади",
    "P-EV-043": "Посадка «русалочка», ноги сложены вправо",
    "P-EV-044": "Сидя боком, ладонь мягко касается щеки",
    "P-EV-045": "Сидя боком, одна рука вытянута вверх",
    "P-EV-046": "W-посадка, рука у шеи",
    "P-EV-047": "Лёжа на спине, руки вытянуты над головой",
    "P-EV-048": "Лёжа на боку, голова опирается на ладонь",
    "P-EV-049": "Лёжа на животе, голени игриво подняты вверх",
    "P-EV-050": "Лёжа на спине, одно колено согнуто вверх",
    "P-EV-051": "Лёжа на боку с подчёркнутым изгибом талии",
    "P-EV-052": "Лёжа на спине, обе ноги вытянуты вертикально вверх",
    "P-EV-053": "Лёжа на боку, одна рука вытянута над головой",
    "P-EV-054": "Лёжа на животе, голова лежит на сложенных руках",
    "P-EV-055": "Лёжа на спине, лёгкий прогиб грудной клетки",
    "P-EV-056": "Присед на корточках, ладони на коленях",
    "P-EV-057": "Присед на корточках, одна рука опирается о пол",
    "P-EV-058": "Присед на корточках, подбородок на ладони",
    "P-EV-059": "Присед на корточках, рука поправляет волосы",
    "P-EV-060": "Присед на носочках, обе руки на полу",
    "P-EV-061": "Присед на корточках со взглядом через плечо",
    "P-EV-062": "Наклон корпуса вперёд, ладони на коленях",
    "P-EV-063": "Наклон вперёд, ладони касаются голеней",
    "P-EV-064": "Наклон вперёд, рука на бедре, взгляд вверх",
    "P-EV-065": "Наклон вперёд, ладони на бёдрах, таз отведён назад",
    "P-EV-066": "Расслабленный наклон вперёд, руки свободно опущены",
    "P-EV-067": "Наклон вперёд «ласточка», одна нога поднята назад",
    "P-EV-068": "Глубокий прогиб спины назад стоя",
    "P-EV-069": "На коленях, руки за спиной, глубокий прогиб",
    "P-EV-070": "Прогиб спины назад, обе руки подняты вверх",
    "P-EV-071": "Скрутка корпуса стоя, руки широко разведены",
    "P-EV-072": "Скрутка корпуса на коленях со взглядом назад",
    "P-EV-073": "Скрутка верхней части корпуса сидя",
    # --- Portrait (73 valid) ---
    "P-PT-001": "Жест «сердечко» обеими руками перед грудью",
    "P-PT-002": "Большое «сердце» обеими руками над головой",
    "P-PT-003": "Мини-сердечко пальцами у щеки",
    "P-PT-004": "Двойной знак «мир» (V) под подбородком",
    "P-PT-006": "Игривый жест кулачками у щёк",
    "P-PT-007": "Жест «заячьи ушки» руками над головой",
    "P-PT-008": "Милый жест «кошачья лапка»",
    "P-PT-010": "Жест «тсс», палец у губ",
    "P-PT-011": "Наклон головы, рука прикрывает один глаз",
    "P-PT-012": "Воздушный поцелуй с ладони",
    "P-PT-013": "Подбородок мягко опирается на обе ладони",
    "P-PT-014": "Игривое касание щеки указательным пальцем",
    "P-PT-016": "Просящий жест, ладони сложены вместе",
    "P-PT-018": "Фоторамка из пальцев перед лицом",
    "P-PT-019": "Заправляет прядь волос за ухо",
    "P-PT-020": "Обе ладони нежно обхватывают щёки",
    "P-PT-021": "Игривое приветствие-салют у виска",
    "P-PT-022": "Указательный жест прямо в камеру",
    "P-PT-023": "Сонное потягивание, ладонь у рта",
    "P-PT-024": "Жест «сердце» одной рукой, вторая на груди",
    "P-PT-025": "Выглядывает сквозь пальцы у лица",
    "P-PT-026": "Портретный наклон вперёд, руки сведены у груди",
    "P-PT-027": "Кукольная поза, ладони на коленях",
    "P-PT-028": "Скрутка талии, локти прижаты к корпусу",
    "P-PT-029": "Приподнятые плечи, ладони сложены спереди",
    "P-PT-030": "Руки сложены на груди в портретной стойке",
    "P-PT-031": "Поддерживающий жест обеими ладонями спереди",
    "P-PT-033": "Предплечья вертикально прижаты по бокам",
    "P-PT-034": "Одна рука под грудью, вторая свободно опущена",
    "P-PT-035": "Высокий ракурс, обе ладони на ключицах",
    "P-PT-036": "Руки на талии, осанка расправлена",
    "P-PT-037": "Обе руки мягко сведены с боков у корпуса",
    "P-PT-038": "Руки сцеплены за спиной, плечи расправлены",
    "P-PT-039": "На коленях, опора руками спереди, корпус подан вперёд",
    "P-PT-040": "Локоть на колене, подбородок опирается на ладонь",
    "P-PT-041": "Обе руки мягко обнимают плечи и корпус",
    "P-PT-042": "Одна рука у корпуса, вторая поправляет волосы",
    "P-PT-043": "Одно плечо опущено, лёгкий наклон вперёд",
    "P-PT-044": "Портретная поза на локтях лёжа на животе",
    "P-PT-045": "Прогиб спины, обе руки прижаты к корпусу",
    "P-PT-046": "Одна рука на талии, другая касается шеи",
    "P-PT-047": "Обе ладони у верхней линии ключиц",
    "P-PT-048": "Подбородок на тыльной стороне ладони, наклон вперёд",
    "P-PT-049": "Поза на четвереньках (высокий портретный ракурс)",
    "P-PT-050": "Руки скрещены спереди, акцент на осанке",
    "P-PT-051": "Портретный ракурс, обе руки у груди",
    "P-PT-052": "Портретный жест, ладони сведены у груди",
    "P-PT-053": "Обе руки грациозно прикрывают линию плеч",
    "P-PT-054": "Одна рука на груди, вторая на бедре",
    "P-PT-055": "Одна рука на груди, другая поднимает волосы",
    "P-PT-056": "Жест поправления бретели на плече",
    "P-PT-057": "Обе руки собирают волосы вверх, глубокий прогиб",
    "P-PT-058": "Руки за головой, расправленные плечи",
    "P-PT-059": "Изящный жест пальцами под линией груди",
    "P-PT-060": "Палец у губ, вторая рука на груди",
    "P-PT-061": "Лёгкое касание кончиками пальцев у ключиц",
    "P-PT-062": "Одна рука на груди, вторая на линии талии",
    "P-PT-063": "Опора руками сзади, расправленная осанка",
    "P-PT-064": "Лёжа на животе, одна рука приподнимает корпус",
    "P-PT-065": "На четвереньках, прогиб спины, взгляд вверх",
    "P-PT-066": "На четвереньках, одна рука касается выреза воротника",
    "P-PT-067": "Грациозная «поза пантеры», вид спереди",
    "P-PT-068": "На коленях с прогибом назад, руки на пятках",
    "P-PT-070": "Задумчивый портретный жест: палец у губ",
    "P-PT-071": "Рука на затылке, плавный прогиб спины",
    "P-PT-072": "Наклон вперёд, локти сведены к центру",
    "P-PT-074": "Лёжа на спине, обе руки сложены на груди",
    "P-PT-075": "Лёжа на спине, руки подняты вверх, лёгкий прогиб",
    "P-PT-076": "Наклон вперёд, рука касается бедра",
    "P-PT-077": "Руки заведены за спину на уровне лопаток",
    "P-PT-078": "Асимметричный портретный жест обеими руками",
    "P-PT-079": "Высокий портретный ракурс, рука у воротника",
    "P-PT-080": "Высокий ракурс, ладони на груди, взгляд вверх",
}

# ==============================================================================
# Fetcher (`pcc fetch-photo-poses`)
# ==============================================================================


def fetch_photo_poses(
    dest_dir: str | Path = "/tmp/pcc_anim_sources/opensegra",
    *,
    force: bool = False,
    verbose: bool = True,
) -> dict[str, Any]:
    """Downloads Opensegra AI-Library catalogue.json & autofit.json (MIT / CC0-1.0) to `dest_dir`."""
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    downloaded: list[str] = []
    skipped: list[str] = []

    for fname, url in OPENSEGRA_URLS.items():
        target = dest / fname
        if target.exists() and target.stat().st_size > 1000 and not force:
            skipped.append(str(target))
            continue
        if verbose:
            print(f"[FETCH] {fname} <- {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "pixel-character-craft/2.3"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            target.write_bytes(resp.read())
        downloaded.append(str(target))
    return {"dest": str(dest), "downloaded": downloaded, "skipped": skipped}


# ==============================================================================
# Category, Height Mode & Bilingual Tag Mapping
# ==============================================================================


def classify_photo_pose_category(line_name: str, cls_name: str, pose_name: str) -> str:
    """Maps an Opensegra single-person pose cleanly into one of the 7 photo-posing categories."""
    if line_name == "Portrait":
        return "photo_gestures"
    if line_name == "Glamour":
        if cls_name == "Standing":
            return "photo_glamour"
        if cls_name == "Sitting":
            return "photo_sitting"
        if cls_name == "Kneeling and all fours":
            return "photo_kneeling"
        if cls_name == "Lying down":
            return "photo_lying"
        if cls_name == "Flexibility":
            return "photo_flexibility"
    # Everyday
    if cls_name == "Standing":
        return "photo_standing"
    if cls_name in ("Sitting", "Side-sit and W-sit", "Squatting"):
        return "photo_sitting"
    if cls_name == "Kneeling":
        return "photo_kneeling"
    if cls_name == "Lying down":
        return "photo_lying"
    if cls_name in ("Flexibility", "Arching back", "Bending forward", "Twisting"):
        return "photo_flexibility"
    return "photo_standing"


def infer_photo_height_mode(cat: str, cls_name: str, pose_name: str) -> str:
    low = pose_name.lower()
    if cat == "photo_lying" or any(k in low for k in ("lying", "on the back", "face down", "bridge", "legs-over", "shoulder stand", "split")):
        return "lie"
    if cat == "photo_sitting" or any(k in low for k in ("sit", "seated", "squat", "w-sit", "side-sit")):
        return "sit"
    if cat == "photo_kneeling" or any(k in low for k in ("kneel", "all fours", "panther", "cat stretch")):
        return "crouch"
    return "stand"


def _is_inverted_allowed(cls_name: str, pose_name: str) -> bool:
    if cls_name in ("Flexibility", "Lying down"):
        return True
    low = pose_name.lower()
    return any(
        k in low
        for k in (
            "bridge",
            "shoulder stand",
            "legs-over",
            "standing split",
            "cat stretch",
            "all fours",
            "face down",
            "on the back",
            "lying",
            "forward fold",
            "panther",
        )
    )


def _pose_code_to_action_id(code: str) -> str:
    # P-GL-001 -> pp_gl_001, P-PT-012 -> pp_pt_012, P-EV-045 -> pp_ev_045
    parts = code.strip().upper().split("-")
    if len(parts) == 3 and parts[0] == "P":
        return f"pp_{parts[1].lower()}_{parts[2].zfill(3)}"
    slug = re.sub(r"[^a-z0-9_]+", "_", code.lower()).strip("_")
    return f"pp_{slug}"


def _build_bilingual_tags(cat: str, line_name: str, cls_name: str, en_label: str, ru_label: str) -> list[str]:
    cat_tags: dict[str, list[str]] = {
        "photo_glamour": ["glamour", "model", "studio", "editorial", "гламур", "модель", "студия", "стойка"],
        "photo_standing": ["standing", "fashion", "everyday", "model", "стоя", "поза", "фотосессия"],
        "photo_sitting": ["sitting", "seated", "squat", "floor", "сидя", "присед", "фотопоза"],
        "photo_kneeling": ["kneeling", "floor", "pose", "на коленях", "напольная", "фотопоза"],
        "photo_lying": ["lying", "reclining", "floor", "bed", "лёжа", "полулёжа", "фотопоза"],
        "photo_flexibility": ["flexibility", "split", "bridge", "arch", "yoga", "гибкость", "шпагат", "мостик", "прогиб"],
        "photo_gestures": ["portrait", "gesture", "cute", "hands", "upper", "портрет", "жест", "руки"],
    }
    en_words = [
        w for w in re.findall(r"[a-z]{3,}", f"{line_name} {cls_name} {en_label}".lower())
        if w not in ("the", "and", "with", "for", "from", "into", "one", "both")
    ]
    ru_words = [
        w for w in re.findall(r"[а-яё]{3,}", ru_label.lower())
        if w not in ("для", "при", "под", "над", "или", "вид")
    ]
    tags = [
        "photo_pose",
        "female",
        "feminine",
        "turntable",
        "женская",
        "фотопоза",
        cat,
        *cat_tags.get(cat, []),
        *en_words[:8],
        *ru_words[:6],
    ]
    return list(dict.fromkeys(tags))


# ==============================================================================
# 3D MediaPipe World Landmark Selection, Orientation & Conversion
# ==============================================================================


def _rot_y_mat(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)


def _rot_x_mat(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)


def _rot_z_mat(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def select_best_autofit_angle(
    pose_angles: dict[str, Any],
    *,
    line_name: str,
    cls_name: str,
    pose_name: str,
) -> tuple[str, float, np.ndarray] | None:
    """
    Inspects all 5 camera-angle fits (`front`, `diag`, `side`, `high`, `low`) in `autofit.json`
    and selects the highest-quality 33-joint world fit, strongly preferring upright eye-level
    fits for non-inverted poses.
    """
    allow_inv = _is_inverted_allowed(cls_name, pose_name)
    is_portrait = line_name == "Portrait"
    best: tuple[float, str, float, np.ndarray] | None = None

    angle_bias = {
        _ANG_FRONT: 0.16,
        _ANG_DIAG: 0.11,
        _ANG_SIDE: 0.02,
        _ANG_HIGH: -0.22,
        _ANG_LOW: -0.18,
    }

    for ang in _ANGLE_ORDER:
        av = pose_angles.get(ang)
        if not isinstance(av, dict):
            continue
        figs = av.get("figures")
        if not figs or not isinstance(figs, list):
            continue
        raw_w = figs[0].get("world")
        if not raw_w or len(raw_w) != 33:
            continue

        arr = np.array(raw_w, dtype=np.float64)
        if arr.shape != (33, 4) or not np.all(np.isfinite(arr)):
            continue

        # Convert to right-handed PCC coords (+X left, +Y up, +Z forward)
        pts = np.stack([arr[:, 0], -arr[:, 1], -arr[:, 2]], axis=1)
        vis = arr[:, 3]

        pelv = 0.5 * (pts[23] + pts[24])
        chest = 0.5 * (pts[11] + pts[12])
        spine = chest - pelv
        sp_norm = float(np.linalg.norm(spine))
        sp_y = float(spine[1]) / max(1e-5, sp_norm)
        ank_y = 0.5 * (float(pts[27, 1]) + float(pts[28, 1]))

        upper_vis = float(np.mean(vis[[0, 11, 12, 13, 14, 15, 16]]))
        lower_vis = float(np.mean(vis[[23, 24, 25, 26, 27, 28]]))
        score = float(av.get("score") or 0.0)

        q = score + angle_bias.get(ang, 0.0)
        if not allow_inv:
            # Continuous uprightness reward (strongly prefers straight upright spine over pitched overhead views!)
            if sp_y > 0.0:
                q += 0.65 * sp_y
            else:
                # Among 180-deg-rolled detections, prefer cleaner vertical spine alignment regardless of camera angle
                q = score - 0.70 + 0.45 * abs(sp_y)
            # Penalize upside-down ankles above hips on upright poses
            if sp_y > 0.0 and ank_y > float(pelv[1]) + 0.05:
                q -= 0.25

        if is_portrait:
            q += 0.22 * upper_vis
        else:
            q += 0.16 * lower_vis + 0.08 * upper_vis

        if av.get("found") == 1:
            q += 0.03

        if best is None or q > best[0]:
            best = (q, ang, score, arr)

    if best is None:
        return None
    return best[1], best[2], best[3]


def convert_mediapipe_world_to_joints(
    world_33: np.ndarray,
    *,
    angle_key: str,
    line_name: str,
    cls_name: str,
    pose_name: str,
) -> dict[str, np.ndarray]:
    """
    Converts a 33x4 MediaPipe `world` landmark array `[x, y, z, vis]` into a clean
    PCC canonical 3D skeleton dictionary ready for `export_turntable_pose`.
    """
    arr = np.asarray(world_33, dtype=np.float64)
    if arr.shape != (33, 4):
        raise ValueError(f"Expected (33, 4) MediaPipe world array, got {arr.shape}")

    # 1) Exact right-handed conversion: MediaPipe (+X left, +Y down, +Z away) -> PCC (+X left, +Y up, +Z front)
    #    det(diag(+1, -1, -1)) == +1 (proper 180-deg rotation around X, ZERO mirroring!)
    pts = np.stack([arr[:, 0], -arr[:, 1], -arr[:, 2]], axis=1).copy()
    vis = arr[:, 3].copy()

    allow_inv = _is_inverted_allowed(cls_name, pose_name)
    low_name = pose_name.lower()

    pelv = 0.5 * (pts[23] + pts[24])
    chest = 0.5 * (pts[11] + pts[12])
    spine = chest - pelv
    sp_y = float(spine[1]) / max(1e-5, float(np.linalg.norm(spine)))
    ank_y = 0.5 * (float(pts[27, 1]) + float(pts[28, 1]))

    # 2) Recover 180-deg Z-rolled upside-down MediaPipe detections on non-inverted poses
    #    (det(diag(-1, -1, +1)) == +1 -> proper 180-deg Z-roll, preserves anatomical L/R!)
    need_z180 = False
    if not allow_inv and sp_y < -0.20:
        need_z180 = True
    elif cls_name == "Bending forward" and ank_y > float(pelv[1]) + 0.10:
        need_z180 = True

    if need_z180:
        pts[:, 0] = -pts[:, 0]
        pts[:, 1] = -pts[:, 1]
        pelv = 0.5 * (pts[23] + pts[24])
        chest = 0.5 * (pts[11] + pts[12])
        spine = chest - pelv
        sp_y = float(spine[1]) / max(1e-5, float(np.linalg.norm(spine)))

    # 3) De-pitch artificial camera elevation tilt when high/low angle was chosen for upright pose
    #    Note: R_x(-pitch_rad) rotates spine (0, y, z) -> (0, hypot(y,z), 0) cleanly!
    if (
        angle_key in (_ANG_HIGH, _ANG_LOW)
        and not allow_inv
        and cls_name in ("Standing", "Cute gestures", "Chest emphasis", "Suggestive", "Kneeling", "Sitting")
    ):
        pitch_rad = math.atan2(float(spine[2]), max(1e-4, float(spine[1])))
        is_intentional_arch = any(k in low_name for k in ("leaning", "arched", "arch", "bending", "fold"))
        if not is_intentional_arch and abs(math.degrees(pitch_rad)) > 14.0:
            corr = max(-math.radians(45.0), min(math.radians(45.0), pitch_rad * 0.85))
            R_pitch = _rot_x_mat(-corr)
            pts = (pts - pelv) @ R_pitch.T + pelv
            pelv = 0.5 * (pts[23] + pts[24])
            chest = 0.5 * (pts[11] + pts[12])
            spine = chest - pelv
            sp_y = float(spine[1]) / max(1e-5, float(np.linalg.norm(spine)))
        elif is_intentional_arch and sp_y < 0.40:
            # Overhead camera made a subtle arch look flat horizontal -> restore to graceful ~22-deg arch
            target_pitch = math.copysign(math.radians(22.0), pitch_rad)
            corr = pitch_rad - target_pitch
            R_pitch = _rot_x_mat(-corr)
            pts = (pts - pelv) @ R_pitch.T + pelv
            pelv = 0.5 * (pts[23] + pts[24])
            chest = 0.5 * (pts[11] + pts[12])
            spine = chest - pelv
            sp_y = float(spine[1]) / max(1e-5, float(np.linalg.norm(spine)))

    # 3b) Recover broken sideways camera-roll on upright poses (especially after Z-180 recovery)
    if not allow_inv and (
        need_z180
        or (
            cls_name in ("Kneeling", "Standing")
            and not any(k in low_name for k in ("leaning sideways", "curved", "hand down", "s-curve", "sway"))
        )
    ):
        roll_rad = math.atan2(float(spine[0]), max(1e-4, float(spine[1])))
        if abs(math.degrees(roll_rad)) > (20.0 if need_z180 else 30.0):
            R_roll = _rot_z_mat(roll_rad * (0.90 if need_z180 else 0.80))
            pts = (pts - pelv) @ R_roll.T + pelv
            pelv = 0.5 * (pts[23] + pts[24])
            chest = 0.5 * (pts[11] + pts[12])
            spine = chest - pelv
            sp_y = float(spine[1]) / max(1e-5, float(np.linalg.norm(spine)))

    # 3c) Level diagonal camera framing tilt on horizontal Lying-down poses (e.g. side-lying S-curve shot diagonally)
    if (
        cls_name == "Lying down"
        and not any(k in low_name for k in ("legs raised", "legs straight up", "upper body raised", "propped on elbows"))
    ):
        lower_ank = pts[28] if pts[28, 1] < pts[27, 1] else pts[27]
        body_axis = chest - lower_ank
        xy_len = math.hypot(float(body_axis[0]), float(body_axis[1]))
        if xy_len > 0.35:
            elev = math.atan2(float(body_axis[1]), abs(float(body_axis[0])) + 1e-5)
            if 0.30 < abs(elev) < 1.15:
                sign_x = 1.0 if body_axis[0] >= 0.0 else -1.0
                R_lvl = _rot_z_mat(-sign_x * elev * 0.88)
                pts = (pts - pelv) @ R_lvl.T + pelv
                pelv = 0.5 * (pts[23] + pts[24])
                chest = 0.5 * (pts[11] + pts[12])
                spine = chest - pelv
                sp_y = float(spine[1]) / max(1e-5, float(np.linalg.norm(spine)))

    # 4) Canonicalize camera-space yaw so Slot 0 (`S`, 0 deg) is clean Front/Hero view
    d_sh_l = pts[11] - pts[12]
    d_hip_l = pts[23] - pts[24]
    is_horizontal_body = cls_name in ("Lying down", "Flexibility") and abs(sp_y) < 0.55

    if is_horizontal_body:
        # Align long horizontal torso axis along X so lying/bridge poses read full-length in Slot 0
        sp_xz = np.array([spine[0], 0.0, spine[2]], dtype=np.float64)
        if np.linalg.norm(sp_xz) > 0.08:
            cur_ang = math.atan2(float(sp_xz[2]), float(sp_xz[0]))
            if abs(cur_ang) > math.pi * 0.5:
                target_ang = math.pi if cur_ang > 0 else -math.pi
            else:
                target_ang = 0.0
            rot_y = cur_ang - target_ang
            if abs(math.degrees(rot_y)) > 25.0:
                Ry = _rot_y_mat(rot_y)
                pts = (pts - pelv) @ Ry.T + pelv
    else:
        up_y = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        fwd_sh = np.cross(np.array([d_sh_l[0], 0.0, d_sh_l[2]]), up_y)
        fwd_hip = np.cross(np.array([d_hip_l[0], 0.0, d_hip_l[2]]), up_y)
        fwd_xz = np.zeros(3, dtype=np.float64)
        if np.linalg.norm(fwd_sh) > 1e-4:
            fwd_xz += _unit3(fwd_sh, (0.0, 0.0, 1.0)) * 0.65
        if np.linalg.norm(fwd_hip) > 1e-4:
            fwd_xz += _unit3(fwd_hip, (0.0, 0.0, 1.0)) * 0.35

        if np.linalg.norm(fwd_xz) > 1e-4:
            body_yaw = math.atan2(float(fwd_xz[0]), float(fwd_xz[2]))
            is_facing_away = "facing away" in low_name
            if not is_facing_away and (angle_key != _ANG_FRONT or abs(math.degrees(body_yaw)) > 42.0):
                Ry = _rot_y_mat(-body_yaw)
                pts = (pts - pelv) @ Ry.T + pelv

    # 4b) Recover any residual sideways roll AFTER yaw canonicalization on Z-180 recovered upright poses
    pelv = 0.5 * (pts[23] + pts[24])
    chest = 0.5 * (pts[11] + pts[12])
    spine = chest - pelv
    if not allow_inv and need_z180:
        roll_after = math.atan2(float(spine[0]), max(1e-4, float(spine[1])))
        if abs(math.degrees(roll_after)) > 15.0:
            R_roll2 = _rot_z_mat(roll_after * 0.90)
            pts = (pts - pelv) @ R_roll2.T + pelv

    # Recompute core torso landmarks after orientation alignment
    r_hip = pts[24].copy()
    l_hip = pts[23].copy()
    pelvis = 0.5 * (r_hip + l_hip)

    r_sh = pts[12].copy()
    l_sh = pts[11].copy()
    chest = 0.5 * (r_sh + l_sh)
    spine_pt = pelvis + 0.44 * (chest - pelvis)
    spine_up = _unit3(chest - pelvis, (0.0, 1.0, 0.0))

    # Head center + gaze vector: eliminate MediaPipe's monocular forward-Z face bias!
    # MediaPipe systematically places nose/ears ~15-25cm too close to the camera relative to mid-shoulders,
    # which would cause a hunched-forward neck if raw (head - chest) is used directly.
    ears_mid = 0.5 * (pts[7] + pts[8])
    nose = pts[0]
    head_fwd = _unit3(nose - ears_mid, (0.0, 0.0, 1.0))
    raw_neck_vec = ears_mid - chest
    if float(np.linalg.norm(raw_neck_vec)) < 0.05:
        d_neck = spine_up.copy()
    else:
        raw_neck_u = _unit3(raw_neck_vec, tuple(spine_up))
        # Preserve authentic side tilt & subtle nod while anchoring cervical alignment along spine_up
        d_neck = _unit3(0.78 * spine_up + 0.22 * raw_neck_u, tuple(spine_up))
    head_pt = chest + d_neck * 0.22
    neck_pt = chest + d_neck * 0.08

    # Arms: blend wrist (15/16) slightly toward index knuckle (19/20) for expressive hand poses
    r_el = pts[14].copy()
    l_el = pts[13].copy()
    r_hand = (0.70 * pts[16] + 0.30 * pts[20]) if vis[20] > 0.25 else pts[16].copy()
    l_hand = (0.70 * pts[15] + 0.30 * pts[19]) if vis[19] > 0.25 else pts[15].copy()

    # Legs + graceful reconstruction when waist-up Portrait crops or broken fits have implausible legs
    r_knee = pts[26].copy()
    l_knee = pts[25].copy()
    r_ankle = pts[28].copy()
    l_ankle = pts[27].copy()
    r_toe = pts[32].copy() if vis[32] > 0.20 else (r_ankle + np.array([0.0, -0.04, 0.12]))
    l_toe = pts[31].copy() if vis[31] > 0.20 else (l_ankle + np.array([0.0, -0.04, 0.12]))

    r_leg_vis = 0.5 * (float(vis[26]) + float(vis[28]))
    l_leg_vis = 0.5 * (float(vis[25]) + float(vis[27]))
    is_portrait = line_name == "Portrait"
    leg_lift_ok = any(
        k in low_name
        for k in ("leg raised", "knee hugged", "lifted", "high", "standing v", "extended high", "holding the ankle", "split", "bridge", "shoulder stand", "legs-over", "roll")
    )

    hip_l_dir = _unit3(np.array([l_hip[0] - r_hip[0], 0.0, l_hip[2] - r_hip[2]]), (1.0, 0.0, 0.0))
    hip_fwd = _unit3(np.cross(hip_l_dir, np.array([0.0, 1.0, 0.0])), (0.0, 0.0, 1.0))

    def _reconstruct_leg(side_sign: float, hip_pt: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Reconstructs clean natural lower leg when MediaPipe landmarks are cropped/occluded."""
        if any(k in low_name for k in ("kneeling", "all fours", "panther")):
            kn = hip_pt + hip_l_dir * (side_sign * 0.05) + hip_fwd * 0.10 + np.array([0.0, -0.36, 0.0])
            an = kn - hip_fwd * 0.34 + np.array([0.0, -0.04, 0.0])
            to = an - hip_fwd * 0.10 + np.array([0.0, -0.02, 0.0])
            return kn, an, to
        if any(k in low_name for k in ("lying", "on the back", "face down")):
            along = _unit3(-spine_up, (0.0, -1.0, 0.0))
            kn = hip_pt + along * 0.40 + hip_l_dir * (side_sign * 0.04)
            an = kn + along * 0.38
            to = an + along * 0.08 + np.array([0.0, 0.06, 0.0])
            return kn, an, to
        if any(k in low_name for k in ("w-sit", "side-sit", "seated", "sitting")):
            kn = hip_pt + hip_l_dir * (side_sign * 0.12) + hip_fwd * 0.34 + np.array([0.0, -0.10, 0.0])
            an = kn + hip_l_dir * (side_sign * 0.06) + hip_fwd * 0.06 + np.array([0.0, -0.34, 0.0])
            to = an + hip_fwd * 0.12 + np.array([0.0, -0.03, 0.0])
            return kn, an, to
        # Graceful subtle contrapposto standing stance
        if side_sign < 0.0:
            kn = hip_pt + hip_l_dir * (-0.01) + hip_fwd * 0.03 + np.array([0.0, -0.40, 0.0])
            an = kn + hip_l_dir * (-0.01) - hip_fwd * 0.01 + np.array([0.0, -0.40, 0.0])
            to = an + hip_fwd * 0.12 + np.array([0.0, -0.03, 0.0])
        else:
            kn = hip_pt + hip_l_dir * (+0.05) + hip_fwd * 0.09 + np.array([0.0, -0.39, 0.0])
            an = kn + hip_l_dir * (+0.03) - hip_fwd * 0.03 + np.array([0.0, -0.40, 0.0])
            to = an + hip_fwd * 0.12 + hip_l_dir * 0.03 + np.array([0.0, -0.03, 0.0])
        return kn, an, to

    def _leg_is_implausible(hip_pt: np.ndarray, kn_pt: np.ndarray, an_pt: np.ndarray, leg_v: float) -> bool:
        if is_portrait and leg_v < 0.38:
            return True
        if not allow_inv and leg_v < 0.18:
            return True
        d_th = float(np.linalg.norm(kn_pt - hip_pt))
        d_sh = float(np.linalg.norm(an_pt - kn_pt))
        if d_th < 0.12 or d_sh < 0.12:
            return True
        # Catch inverted/hallucinated legs sticking ABOVE hips on ordinary standing/kneeling/sitting poses
        if not allow_inv and not leg_lift_ok and (kn_pt[1] > hip_pt[1] + 0.14 or an_pt[1] > hip_pt[1] + 0.05):
            return True
        if is_portrait and (an_pt[1] > hip_pt[1] - 0.15) and not any(k in low_name for k in ("lying", "on the back", "face down", "kneeling")):
            return True
        return False

    if _leg_is_implausible(r_hip, r_knee, r_ankle, r_leg_vis):
        r_knee, r_ankle, r_toe = _reconstruct_leg(-1.0, r_hip)
    if _leg_is_implausible(l_hip, l_knee, l_ankle, l_leg_vis):
        l_knee, l_ankle, l_toe = _reconstruct_leg(+1.0, l_hip)

    return {
        "hips": pelvis,
        "spine": spine_pt,
        "chest": chest,
        "neck": neck_pt,
        "head": head_pt,
        "r_shoulder": r_sh,
        "r_elbow": r_el,
        "r_hand": r_hand,
        "l_shoulder": l_sh,
        "l_elbow": l_el,
        "l_hand": l_hand,
        "r_hip": r_hip,
        "r_knee": r_knee,
        "r_ankle": r_ankle,
        "r_toe": r_toe,
        "l_hip": l_hip,
        "l_knee": l_knee,
        "l_ankle": l_ankle,
        "l_toe": l_toe,
        "_head_fwd": head_fwd,
    }


# ==============================================================================
# Discovery & Library Builder (`pcc build-photo-poses`)
# ==============================================================================


def discover_photo_poses(
    sources_dir: str | Path = "/tmp/pcc_anim_sources/opensegra",
) -> list[dict[str, Any]]:
    """
    Loads `catalogue.json` + `autofit.json` from `sources_dir`, filters to single-person
    lines (`Glamour`, `Portrait`, `Everyday`), and returns all 225 valid 3D photo pose specs.
    """
    sroot = Path(sources_dir)
    cat_p = sroot / "catalogue.json"
    af_p = sroot / "autofit.json"
    if not cat_p.exists() or not af_p.exists():
        raise FileNotFoundError(
            f"Opensegra source JSONs missing in {sroot}. "
            "Run `pcc fetch-photo-poses --dest /tmp/pcc_anim_sources/opensegra` first."
        )

    catalogue = json.loads(cat_p.read_text(encoding="utf-8"))
    autofit = json.loads(af_p.read_text(encoding="utf-8"))

    specs: list[dict[str, Any]] = []
    for p in catalogue.get("poses", []):
        line_name = str(p.get("lineName", ""))
        if line_name not in SINGLE_PERSON_LINES:
            continue
        code = str(p.get("code", ""))
        cls_name = str(p.get("cls", ""))
        en_name = str(p.get("name", code)).strip()
        pose_angles = autofit.get(code)
        if not isinstance(pose_angles, dict):
            continue

        picked = select_best_autofit_angle(
            pose_angles,
            line_name=line_name,
            cls_name=cls_name,
            pose_name=en_name,
        )
        if picked is None:
            continue

        ang_key, score, world_33 = picked
        cat = classify_photo_pose_category(line_name, cls_name, en_name)
        height_mode = infer_photo_height_mode(cat, cls_name, en_name)
        act_id = _pose_code_to_action_id(code)
        ru_label = POSE_RU_LABELS.get(code)
        if not ru_label:
            raise KeyError(f"Missing idiomatic Russian translation for photo pose {code!r}: {en_name!r}")

        emoji = _PHOTO_CAT_EMOJI[cat]
        joints = convert_mediapipe_world_to_joints(
            world_33,
            angle_key=ang_key,
            line_name=line_name,
            cls_name=cls_name,
            pose_name=en_name,
        )

        specs.append({
            "id": act_id,
            "code": code,
            "label": f"{emoji} {en_name}",
            "enLabel": en_name,
            "ruLabel": ru_label,
            "cat": cat,
            "kind": "photo_pose",
            "slotLayout": "turntable_4",
            "slotAngles": ["S", "SE", "E", "NE"],
            "bodyStyle": "feminine",
            "source": "Opensegra / Shisei 3D",
            "sourcePack": "opensegra_shisei",
            "sourceClip": code,
            "license": "MIT / CC0-1.0",
            "fitScore": round(score, 3),
            "tags": _build_bilingual_tags(cat, line_name, cls_name, en_name, ru_label),
            "dirs": 2,
            "propScope": "none",
            "heightMode": height_mode,
            "frameCount": 4,
            "defaultDurations": [0.55, 0.55, 0.55, 0.55],
            "_joints": joints,
        })

    return specs


def build_photo_poses(
    sources_dir: str | Path = "/tmp/pcc_anim_sources/opensegra",
    man_root: str | Path | None = None,
    *,
    archetypes: list[str] | None = None,
    merge_catalog: bool = True,
    verbose: bool = True,
) -> dict[str, Any]:
    """
    Renders all 225 Opensegra/Shisei 3D female photo poses into 4-angle studio turnaround cards
    for `oakhaven_96` & `studio_64`, optionally merging cleanly into the unified library catalogs.
    """
    from .cc0_library import merge_entries_into_catalogs

    repo_root = Path(__file__).resolve().parent.parent.parent
    mroot = Path(man_root) if man_root is not None else (repo_root / "mannequins")
    target_archs = list(archetypes) if archetypes is not None else ["oakhaven_96", "studio_64"]

    specs = discover_photo_poses(sources_dir)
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
            rep = export_turntable_pose(
                MEDIAPIPE_REST_JOINTS,
                spec["_joints"],
                aid,
                spec["id"],
                act_dir,
                body_style=spec["bodyStyle"],
                height_mode=spec["heightMode"],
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
                "slotAngles": spec["slotAngles"],
                "bodyStyle": spec["bodyStyle"],
                "source": spec["source"],
                "sourcePack": spec["sourcePack"],
                "sourceClip": spec["sourceClip"],
                "license": spec["license"],
                "tags": spec["tags"],
                "heightMode": spec["heightMode"],
                "dirs": 2,
                "dirOrder": ["SE", "SW"],
                "propScope": spec["propScope"],
                "cell": cell,
                "frames": 4,
                "frameCount": 4,
                "defaultDurations": spec["defaultDurations"],
                "stats": stats,
                "skeleton": _rel(Path(rep["skeletonPath"])),
                "ref2CardSE": _rel(Path(rep["ref2CardSEPath"])),
            }
            entries.append(entry)

            if verbose and (idx % 45 == 0 or idx == len(specs)):
                print(
                    f"[PHOTO] {aid:11s} {idx:3d}/{len(specs)} "
                    f"(clips={total_audit['clipFrames']}, clamps={total_audit['clampedSlots']}, "
                    f"seams={total_audit['seamTouches']})"
                )
        arch_entries[aid] = entries

    if merge_catalog:
        merge_entries_into_catalogs(mroot, arch_entries)

    return {
        "photoPosesPerArchetype": len(specs),
        "archetypes": target_archs,
        "audit": total_audit,
    }
