import dataclasses
import construct as cs
from construct_typed import DataclassMixin, csfield, DataclassStruct, csfield_noinit, csfield_const
from typing import Callable
import numpy as np
import texture2ddecoder

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class FTEXHeader(DataclassMixin):
    _base: int                        = csfield_noinit(cs.Tell)
    magic: bytes                      = csfield_const(cs.Bytes(4), b"FTEX") # 0x00
    dim: int                          = csfield(U32)                        # 0x04 GX2SurfaceDim
    width: int                        = csfield(U32)                        # 0x08
    height: int                       = csfield(U32)                        # 0x0C
    depth: int                        = csfield(U32)                        # 0x10
    num_mipmaps: int                  = csfield(U32)                        # 0x14
    format: int                       = csfield(U32)                        # 0x18 GX2SurfaceFormat
    aa_mode: int                      = csfield(U32)                        # 0x1C GX2AAMode
    usage: int                        = csfield(U32)                        # 0x20 GX2SurfaceUse
    data_size: int                    = csfield(U32)                        # 0x24
    data_ptr: int                     = csfield(U32)                        # 0x28 (set at runtime)
    mipmaps_data_size: int            = csfield(U32)                        # 0x2C
    mipmaps_ptr: int                  = csfield(U32)                        # 0x30 (set at runtime)
    tile_mode: int                    = csfield(U32)                        # 0x34 GX2TileMode
    swizzle: int                      = csfield(U32)                        # 0x38
    alignment: int                    = csfield(U32)                        # 0x3C (always 512 * bpp)
    pitch: int                        = csfield(U32)                        # 0x40
    mipmap_offsets: list[int]         = csfield(cs.Array(13, U32))          # 0x44
    first_mipmap: int                 = csfield(U32)                        # 0x78
    num_mipmaps_2: int                = csfield(U32)                        # 0x7C (again)
    first_slice: int                  = csfield(U32)                        # 0x80 (always 0)
    num_slices: int                   = csfield(U32)                        # 0x84 (always 1)
    component_selector: list[int]     = csfield(cs.Array(4, U8))            # 0x88
    texture_registers: list[int]      = csfield(cs.Array(5, U32))           # 0x8C
    texture_handle: int               = csfield(U32)                        # 0xA0 (set at runtime)
    array_length: int                 = csfield(U32)                        # 0xA4
    file_name_offset: int             = csfield(S32)                        # 0xA8
    file_path_offset: int             = csfield(S32)                        # 0xAC
    texture_data_offset: int          = csfield(S32)                        # 0xB0
    mipmap_offset: int                = csfield(S32)                        # 0xB4
    user_data_offset: int             = csfield(S32)                        # 0xB8
    user_data_count: int              = csfield(U16)                        # 0xBC
    _padding: bytes                   = csfield_noinit(cs.Padding(2))       # 0xBE

    file_name: str = csfield(cs.Pointer(cs.this._base + 0xA8 + cs.this.file_name_offset, cs.CString("utf8")))
    file_path: str = csfield(cs.Pointer(cs.this._base + 0xA8 + cs.this.file_path_offset, cs.CString("utf8")))
    texture_data: bytes = csfield(cs.Pointer(cs.this._base + 0xB0 + cs.this.texture_data_offset, cs.Bytes(cs.this.data_size)))


@dataclasses.dataclass(frozen=True)
class TextureFormat:
    name: str
    block_size: int
    decoder: Callable[[bytearray, int, int], np.ndarray]

TEXTURE_FORMATS: dict[int, TextureFormat] = {
    49: TextureFormat("GX2_SURFACE_FORMAT_T_BC1_UNORM",   8, texture2ddecoder.decode_bc1),
    52: TextureFormat("GX2_SURFACE_FORMAT_T_BC4_UNORM",   8, texture2ddecoder.decode_bc4),
    1073: TextureFormat("GX2_SURFACE_FORMAT_T_BC1_SRGB",  8, texture2ddecoder.decode_bc1),
    1075: TextureFormat("GX2_SURFACE_FORMAT_T_BC3_SRGB", 16, texture2ddecoder.decode_bc3),
}

TILE_MODES = {
    2: "GX2_TILE_MODE_1D_TILED_THIN1",
    4: "GX2_TILE_MODE_2D_TILED_THIN1",
}