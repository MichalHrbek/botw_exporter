import struct, ctypes
from terrain.byte_utils import cstring

class MatInfo(ctypes.BigEndianStructure):
    _pack_ = 1
    _fields_ = [
        ('mat_index', ctypes.c_uint32),
        ('uvx', ctypes.c_float),
        ('uvy', ctypes.c_float),
        ('unknown_1', ctypes.c_float),
        ('unknown_2', ctypes.c_float),
    ]

class Tile(ctypes.BigEndianStructure):
    _pack_ = 1
    _fields_ = [
        ('x', ctypes.c_float),
        ('z', ctypes.c_float),
        ('scale', ctypes.c_float),
        ('min_terrain_height', ctypes.c_float),
        ('max_terrain_height', ctypes.c_float),
        ('min_water_height', ctypes.c_float),
        ('max_water_height', ctypes.c_float),
        ('unknown_1', ctypes.c_uint32),
        ('file_base', ctypes.c_uint32),
        ('unknown_2', ctypes.c_uint32),
        ('unknown_3', ctypes.c_uint32),
        ('ref_extra', ctypes.c_uint32),
    ]

    @classmethod
    def from_buffer_full(cls, buf: bytes, base: int, z):
        obj = cls.from_buffer_copy(buf[base:base+48])
        obj.name = cstring(buf, base+obj.file_base+32).decode()
        return obj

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

class Tscb:
    def __init__(self, data: bytes):
        # TSCB Header

        magic            = data[0x00:0x04]
        version          = data[0x04:0x08]

        assert magic == b"TSCB"
        assert version == b'\x0a\x00\x00\x00'

        (file_base,)         = struct.unpack(">I", data[0x0c:0x10])
        (self.world_scale,)  = struct.unpack(">f", data[0x10:0x14])
        (self.max_height,)   = struct.unpack(">f", data[0x14:0x18])
        (mat_info_len,)      = struct.unpack(">I", data[0x18:0x1c])
        (tile_arr_len,) = struct.unpack(">I", data[0x1c:0x20])
        # (self.tile_size,)    = struct.unpack(">f", data[0x28:0x2c])

        # Material Information Array
        (mat_info_size,) = struct.unpack(">I", data[0x30:0x34])
        mat_info_offsets: list[int] = list(struct.unpack(f">{mat_info_len}I", data[0x34:0x34+4*mat_info_len]))
        mat_info_positions = [0x34+i*4+mat_info_offsets[i] for i in range(mat_info_len)]

        self.mat_info_arr = [
            MatInfo.from_buffer_copy(data[i:i+20]) for i in mat_info_positions
        ]

        offset = mat_info_positions[-1]+20

        tile_offsets: list[int] = list(struct.unpack(f">{tile_arr_len}I", data[offset:offset+4*tile_arr_len]))
        tile_positions = [offset+i*4+tile_offsets[i] for i in range(tile_arr_len)]
        self.tile_arr = [
            Tile.from_buffer_full(data, i, offset) for i in tile_positions
        ]
        offset = tile_positions[-1]+48

        self.extra_info_array: list[tuple[()] | tuple[int,int,int,int] | tuple[int,int,int,int,int,int,int,int]] = []

        for i in range(tile_arr_len):
            if not self.tile_arr[i].ref_extra:
                self.extra_info_array.append(())
                continue
            base = tile_positions[i]+48

            (extra_arr_len,) = struct.unpack(">I", data[base:base+4])
            assert extra_arr_len == 4 or extra_arr_len == 8

            if extra_arr_len == 4:
                self.extra_info_array.append(struct.unpack(">4I", data[base+4:base+4+4*4]))
            else:
                (_always20,) = struct.unpack(">I", data[base+4:base+8])
                assert _always20 == 20
                self.extra_info_array.append(struct.unpack(">8I", data[base+8:base+8+8*4]))

    def get_bbox(self) -> tuple[float, float, float, float]:
        minx = min(i.x-i.scale/2.0 for i in self.tile_arr)
        minz = min(i.z-i.scale/2.0 for i in self.tile_arr)
        maxx = max(i.x+i.scale/2.0 for i in self.tile_arr)
        maxz = max(i.z+i.scale/2.0 for i in self.tile_arr)

        return minx, minz, maxx, maxz

    def get_lod_bbox(self, lod_scale: float) -> tuple[float, float, float, float]:
        minx = min(i.x-i.scale/2.0 for i in self.tile_arr if i.scale == lod_scale)
        minz = min(i.z-i.scale/2.0 for i in self.tile_arr if i.scale == lod_scale)
        maxx = max(i.x+i.scale/2.0 for i in self.tile_arr if i.scale == lod_scale)
        maxz = max(i.z+i.scale/2.0 for i in self.tile_arr if i.scale == lod_scale)

        return minx, minz, maxx, maxz