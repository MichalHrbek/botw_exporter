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
    magic: bytes                      = csfield_const(cs.Bytes(4), b"FTEX") # 0x00 - Always "FTEX" in ASCII
    dim: int                          = csfield(U32)                        # 0x04 - GX2SurfaceDim
    width: int                        = csfield(U32)                        # 0x08 - Texture width in pixels
    height: int                       = csfield(U32)                        # 0x0C - Texture height in pixels
    depth: int                        = csfield(U32)                        # 0x10 - Texture depth
    num_mipmaps: int                  = csfield(U32)                        # 0x14 - Number of mipmaps
    format: int                       = csfield(U32)                        # 0x18 - GX2SurfaceFormat
    aa_mode: int                      = csfield(U32)                        # 0x1C - GX2AAMode
    usage: int                        = csfield(U32)                        # 0x20 - GX2SurfaceUse
    data_size: int                    = csfield(U32)                        # 0x24 - Length of texture data in bytes
    data_ptr: int                     = csfield(U32)                        # 0x28 - Data pointer (set at runtime)
    mipmaps_data_size: int            = csfield(U32)                        # 0x2C - Length of mipmaps data in bytes
    mipmaps_ptr: int                  = csfield(U32)                        # 0x30 - Mipmaps pointer (set at runtime)
    tile_mode: int                    = csfield(U32)                        # 0x34 - GX2TileMode
    swizzle: int                      = csfield(U32)                        # 0x38 - Swizzle value
    alignment: int                    = csfield(U32)                        # 0x3C - Always 512 * bytes per pixel
    pitch: int                        = csfield(U32)                        # 0x40 - Pitch
    mipmap_offsets: list[int]         = csfield(cs.Array(13, U32))          # 0x44 - 13 offsets relative to mipmap data start (0x34 bytes)
    first_mipmap: int                 = csfield(U32)                        # 0x78 - First mipmap
    num_mipmaps_2: int                = csfield(U32)                        # 0x7C - Number of mipmaps (again)
    first_slice: int                  = csfield(U32)                        # 0x80 - First slice (always 0)
    num_slices: int                   = csfield(U32)                        # 0x84 - Number of slices (always 1)
    component_selector: list[int]     = csfield(cs.Array(4, U8))            # 0x88 - R, G, B, A selectors (0=R, 1=G, 2=B, 3=A, 4=0, 5=1)
    texture_registers: list[int]      = csfield(cs.Array(5, U32))           # 0x8C - 5 texture registers (0x14 bytes)
    texture_handle: int               = csfield(U32)                        # 0xA0 - Texture handle (set at runtime)
    array_length: int                 = csfield(U32)                        # 0xA4 - Array length
    file_name_offset: int             = csfield(S32)                        # 0xA8 - Relative file name offset
    file_path_offset: int             = csfield(S32)                        # 0xAC - Relative file path offset
    data_offset: int                  = csfield(S32)                        # 0xB0 - Relative offset to texture data
    mipmap_offset: int                = csfield(S32)                        # 0xB4 - Relative offset to mipmap texture data
    user_data_offset: int             = csfield(S32)                        # 0xB8 - Relative User Data Index Group offset
    user_data_count: int              = csfield(U16)                        # 0xBC - User Data entry count
    _padding: bytes                   = csfield_noinit(cs.Padding(2))       # 0xBE - Padding (end of header at 0xC0)

    file_name: str = csfield(cs.Pointer(cs.this._base + 0xA8 + cs.this.file_name_offset, cs.CString("utf8")))
    file_path: str = csfield(cs.Pointer(cs.this._base + 0xA8 + cs.this.file_path_offset, cs.CString("utf8")))
    texture_data: bytes = csfield(cs.Pointer(cs.this._base + 0xB0 + cs.this.data_offset, cs.Bytes(cs.this.data_size)))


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