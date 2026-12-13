"""Zero-dependency GLB/glTF & BVH skeletal retargeting and CC0-1.0 animation library builders."""

from .bvh_retarget import BvhAnimationReader, import_bvh_clip
from .cc0_library import (
    BUILTIN_ACTION_META,
    CANONICAL_CATEGORIES,
    build_cc0_library,
    discover_cc0_clips,
    fetch_cc0_packs,
)
from .glb_retarget import (
    BONE_ALIASES,
    GlbAnimationReader,
    apply_coord_rotation,
    detect_coordinate_normalization,
    export_retargeted_action,
    import_glb_clips,
    is_clip_loop,
    map_humanoid_bones,
    quat_slerp,
    quat_to_mat3,
    retarget_skeleton_frames,
)

__all__ = [
    "BONE_ALIASES",
    "BUILTIN_ACTION_META",
    "CANONICAL_CATEGORIES",
    "BvhAnimationReader",
    "GlbAnimationReader",
    "apply_coord_rotation",
    "build_cc0_library",
    "detect_coordinate_normalization",
    "discover_cc0_clips",
    "export_retargeted_action",
    "fetch_cc0_packs",
    "import_bvh_clip",
    "import_glb_clips",
    "is_clip_loop",
    "map_humanoid_bones",
    "quat_slerp",
    "quat_to_mat3",
    "retarget_skeleton_frames",
]
