import json, os
from actors.actorinfo import ActorInfo
from oead import yaz0, Sarc, byml
from pathlib import Path
from common.byml import BymlDataclass
from dataclasses import dataclass, asdict
from typing import Any, Optional


@dataclass
class ActorInstance(BymlDataclass):
    HashId: str
    UnitConfigName: str
    Translate: list[float,float,float]

@dataclass
class RailPoint(BymlDataclass):
    NextDistance: float
    PrevDistance: float
    Translate: list[float]
    UnitConfigName: str # NavigationMeshRoadPoint / GuidePoint

@dataclass
class RailInstance(BymlDataclass):
    HashId: str
    IsClosed: bool
    RailPoints: list[RailPoint]
    Translate: list[float]
    UnitConfigName: str # NavigationMeshRoad / Guide

@dataclass
class Mubin(BymlDataclass):
    LocationPosX: float
    LocationPosZ: float
    Objs: list[ActorInstance]
    Rails: list[RailInstance]


def export_static_actors(dlc_path: str, export_path: str) -> None:
    os.makedirs(export_path, exist_ok=True)
    data = {}

    for letter in "ABCDEFGHIJ":
        for number in range(1,9):
            area_name = f"{letter}-{number}"
            mubin_raw = yaz0.decompress(Path(dlc_path, f"content/0010/Map/MainField/{area_name}/{area_name}_Static.smubin").read_bytes())
            map_area: Mubin = Mubin.from_bytes(mubin_raw)
            data[area_name] = asdict(map_area)

    with open(Path(export_path, "props.json"), "w") as f:
        json.dump(data, f)