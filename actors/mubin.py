from common.byml import BymlDataclass
from dataclasses import dataclass

@dataclass
class ActorInstance(BymlDataclass):
    HashId: int
    UnitConfigName: str
    Translate: tuple[float,float,float]
    
    Scale: tuple[float,float,float] | float | None = None
    Rotate: tuple[float,float,float] | float | None = None

@dataclass
class RailPoint(BymlDataclass):
    NextDistance: float
    PrevDistance: float
    Translate: tuple[float,float,float]
    UnitConfigName: str # 'NavigationMeshRoadPoint' / 'GuidePoint' / 'ConnectablePoint' / 'RoutePoint' / 'DebugGuidePoint' / 'RemainGuidePoint'

    Scale: tuple[float,float,float] | float | None = None
    Rotate: tuple[float,float,float] | float | None = None

    # {'EntryPointName', 'Junctions', 'Scale', 'ControlPoints', '!Parameters', 'Translate', 'PrevDistance', 'CheckPointName', 'NextDistance', 'UnitConfigName', 'Rotate'}

@dataclass
class RailInstance(BymlDataclass):
    HashId: str
    IsClosed: bool
    RailPoints: list[RailPoint]
    Translate: tuple[float,float,float]
    UnitConfigName: str # 'DebugGuide' / 'Connectable' / 'Route' / 'NavigationMeshRoad' / 'Guide' / 'RemainGuide'
    RailType: str # 'Bezier' / 'Linear'
    HashId: int
    # LinksToObj: Array[Hash['DestUnitHashId', 'DefinitionName']]
    
    UniqueName: str | None = None

@dataclass
class Mubin(BymlDataclass):
    LocationPosX: float
    LocationPosZ: float
    Objs: list[ActorInstance]
    Rails: list[RailInstance]