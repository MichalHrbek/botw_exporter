import dataclasses
import construct as cs
from construct_typed import DataclassMixin, DataclassStruct, csfield, csfield_noinit, csfield_const, Array

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class MatInfo(DataclassMixin):
    mat_index: int = csfield(U32)
    uvx: float = csfield(F32)
    uvy: float = csfield(F32)
    unknown_1: float = csfield(F32)
    unknown_2: float = csfield(F32)


@dataclasses.dataclass
class Tile(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    x: float = csfield(F32)
    z: float = csfield(F32)
    scale: float = csfield(F32)
    min_terrain_height: float = csfield(F32)
    max_terrain_height: float = csfield(F32)
    min_water_height: float = csfield(F32)
    max_water_height: float = csfield(F32)
    unknown_1: int = csfield(U32)
    file_name_offset: int = csfield(U32)
    name: str = csfield(cs.Pointer(cs.this._base + 32 + cs.this.file_name_offset, cs.CString("utf8")))
    unknown_2: int = csfield(U32)
    unknown_3: int = csfield(U32)
    ref_extra: int = csfield(U32)

    n_extra_info: list[int] = csfield(
        cs.IfThenElse(cs.this.ref_extra, U32, cs.Computed(0))
    )

    unknown_4: int | None = csfield_noinit(
        cs.If(
            cs.this.n_extra_info == 8,
            cs.Const(20, U32)
        )
    )
    extra_info: list[int] = csfield(cs.Array(cs.this.n_extra_info, U32))

    def has_water(self) -> bool:
        if self.n_extra_info == 8:
            return True
            # return self.extra_info == [3, 1, 1, 0, 3, 0, 1, 0] or self.extra_info == [3, 0, 1, 0, 3, 1, 1, 0]
        elif self.n_extra_info == 4:
            return self.extra_info == [3, 1, 1, 0]
        return False

    def has_grass(self) -> bool:
        if self.n_extra_info == 8:
            return True
            # return self.extra_info == [3, 1, 1, 0, 3, 0, 1, 0] or self.extra_info == [3, 0, 1, 0, 3, 1, 1, 0]
        elif self.n_extra_info == 4:
            return self.extra_info == [3, 0, 1, 0]
        return False

    def get_parent_name(self) -> str:
        return f"{((int(self.name, 16) // 4) * 4):X}"

    def get_normalized_rect(self) -> tuple[float, float, float, float]:
        size = self.scale / 16.0
        half = size / 2.0
        return self.x/16.0-half, self.z/16.0-half, size, size

    def get_uv_normalized_rect(self) -> tuple[float, float, float, float]:
        size = self.scale / 32.0
        half = size / 2.0
        return 0.5+self.x/32.0-half, 0.5+self.z/32.0-half, size, size

    def get_canonical_name(self, minx=-16.0, minz=-16.0) -> str:
        def spread_bits(n: int) -> int:
            n &= 0xFFFF
            n = (n | (n << 8)) & 0x00FF00FF
            n = (n | (n << 4)) & 0x0F0F0F0F
            n = (n | (n << 2)) & 0x33333333
            n = (n | (n << 1)) & 0x55555555
            return n
        
        nx = int((self.x-minx-self.scale/2.0)/self.scale)
        nz = int((self.z-minz-self.scale/2.0)/self.scale)
        mixed = spread_bits(nx) | (spread_bits(nz) << 1)
        return f"5{SCALE2LEVEL[self.scale]}" + f"{mixed:X}".rjust(8, '0')

SCALE2LEVEL = {
    0.125: 8,
    0.25: 7,
    0.5: 6,
    1.0: 5,
    2.0: 4,
    4.0: 3,
    8.0: 2,
    16.0: 1,
    32.0: 0,
}

LEVEL2SCALE = {
    8: 0.125,
    7: 0.25,
    6: 0.5,
    5: 1.0,
    4: 2.0,
    3: 4.0,
    2: 8.0,
    1: 16.0,
    0: 32.0,
}

EXTRA_FLAGS = {
    # (GrassPresent, WaterPresent)
    (): (False, False),
    (3, 1, 1, 0): (False, True),
    (3, 0, 1, 0): (True, False),
    (3, 1, 1, 0, 3, 0, 1, 0): (True, True),
    (3, 0, 1, 0, 3, 1, 1, 0): (True, True),
}

@dataclasses.dataclass
class Tscb(DataclassMixin):
    magic: bytes = csfield_const(cs.Bytes(4), b"TSCB")
    version: int = csfield(U32)
    unknown_1: int = csfield(U32)
    name_offset: int = csfield(U32)
    name: str = csfield(cs.Pointer(cs.this.name_offset+0x0C, cs.CString("utf8")))
    world_scale: float = csfield(F32)
    max_height: float = csfield(F32)
    n_materials: int = csfield(U32)
    n_tiles: int = csfield(U32)
    unknown_2: int = csfield(U32)
    unknown_3: int = csfield(U32)
    max_lod_size: float = csfield(F32)  # Guesses
    n_lods: int = csfield(U32)          # Guesses
    
    materials_size: int = csfield(U32)
    materials_offsets: list[int] = csfield(cs.Array(cs.this.n_materials, U32))
    materials: list[MatInfo] = csfield(
        cs.Array(
            cs.this.n_materials,
            cs.Pointer(
                lambda ctx: 0x34 + ctx._index * 4 + ctx.materials_offsets[ctx._index],
                DataclassStruct(MatInfo),
            ),
        )
    )

    _seek: int = csfield_noinit(cs.Seek(lambda ctx: 0x30 + ctx.materials_size))

    tiles_offsets: list[int] = csfield(cs.Array(cs.this.n_tiles, U32))
    tiles: list[Tile] = csfield(
        cs.Array(
            cs.this.n_tiles,
            cs.Pointer(
                lambda ctx: ctx._seek + ctx._index * 4 + ctx.tiles_offsets[ctx._index],
                DataclassStruct(Tile),
            ),
        )
    )

    def get_bbox(self) -> tuple[float, float, float, float]:
        minx = min(i.x-i.scale/2.0 for i in self.tiles)
        minz = min(i.z-i.scale/2.0 for i in self.tiles)
        maxx = max(i.x+i.scale/2.0 for i in self.tiles)
        maxz = max(i.z+i.scale/2.0 for i in self.tiles)

        return minx, minz, maxx, maxz

    def get_lod_bbox(self, lod_scale: float) -> tuple[float, float, float, float]:
        minx = min(i.x-i.scale/2.0 for i in self.tiles if i.scale == lod_scale)
        minz = min(i.z-i.scale/2.0 for i in self.tiles if i.scale == lod_scale)
        maxx = max(i.x+i.scale/2.0 for i in self.tiles if i.scale == lod_scale)
        maxz = max(i.z+i.scale/2.0 for i in self.tiles if i.scale == lod_scale)

        return minx, minz, maxx, maxz

TscbParser = DataclassStruct(Tscb)