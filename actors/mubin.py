from common.byml import BymlDataclass
from dataclasses import dataclass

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