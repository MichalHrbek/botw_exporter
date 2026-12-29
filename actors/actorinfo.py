from dataclasses import dataclass
from common.byml import BymlDataclass
from typing import Any, Optional
from bisect import bisect_left
import zlib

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

    def find_by_name(self, name: str) -> ActorInfoEntry | None:
        target_hash = zlib.crc32(name.encode("utf-8")) & 0xFFFFFFFF

        index = bisect_left(self.Hashes, target_hash)

        if index < len(self.Hashes) and self.Hashes[index] == target_hash:
            return self.Actors[index]

        return None

    def as_clean_dict(self) -> dict:
        return {
            "Actors": [_clean_dict(i) for i in self.Actors],
            "Hashes": self.Hashes
        }

def _clean_dict(obj):
    return {k: v for k, v in vars(obj).items() if v is not None}