from dataclasses import dataclass
from common.byml import BymlDataclass
from typing import Any, Optional


@dataclass
class ActorInfoEntry(BymlDataclass):
    # Core
    name: Optional[str] = None
    profile: Optional[str] = None
    instSize: Optional[int] = None
    bugMask: Optional[int] = None
    sortKey: Optional[int] = None
    yLimitAlgorithm: Optional[str] = None
    isHasFar: Optional[bool] = None

    # Visual
    bfres: Optional[str] = None
    mainModel: Optional[str] = None
    actorScale: Optional[float] = None
    baseScaleX: Optional[float] = None
    baseScaleY: Optional[float] = None
    baseScaleZ: Optional[float] = None
    aabbMax: Optional[float] = None
    aabbMin: Optional[float] = None
    boundingForTraverse: Optional[float] = None
    traverseDist: Optional[float] = None
    cursorOffsetY: Optional[float] = None
    lookAtOffsetY: Optional[float] = None
    rigidBodyCenterY: Optional[float] = None
    variationMatAnim: Optional[str] = None
    variationMatAnimFrame: Optional[int] = None
    addColorA: Optional[float] = None
    addColorB: Optional[float] = None
    addColorG: Optional[float] = None
    addColorR: Optional[float] = None

    # Meta
    elink: Optional[str] = None
    slink: Optional[str] = None
    xlink: Optional[str] = None
    tags: Optional[dict[str, int]] = None
    terrainTextures: Optional[list[int]] = None
    farModelCulling: Optional[dict[str, Any]] = None
    homeArea: Optional[list[Any]] = None
    locators: Optional[list[Any]] = None

    # System
    systemIsGetItemSelf: Optional[bool] = None
    systemSameGroupActorName: Optional[str] = None

    # Only relevant fields included


@dataclass
class ActorInfo(BymlDataclass):
    Actors: list[ActorInfoEntry]
    Hashes: list[int]

# raw_sbyml = Path(base_path, "content/Actor/ActorInfo.product.sbyml").read_bytes()
# decompressed = yaz0.decompress(raw_sbyml)
# actor_info = ActorInfo.from_bytes(decompressed)