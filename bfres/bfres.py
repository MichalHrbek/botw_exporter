import os, dataclasses, io
import numpy as np
import construct as cs
from PIL import Image
from construct_typed import DataclassMixin, DataclassStruct, csfield, csfield_noinit, Array
from bfres.addrlib import deswizzle, surfaceGetBitsPerPixel
from oead import yaz0
from bfres.ftex import FTEXHeader, TEXTURE_FORMATS

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class FRESHeader(DataclassMixin):
    magic: bytes = csfield(cs.Bytes(4))                   # 0x00
    version: int = csfield(U32)                           # 0x04
    bom: int = csfield(U16)                               # 0x08
    header_size: int = csfield(U16)                       # 0x0A
    file_size: int = csfield(U32)                         # 0x0C
    file_alignment: int = csfield(U32)                    # 0x10
    name_offset: int = csfield(S32)                       # 0x14
    string_table_size: int = csfield(S32)                 # 0x18
    string_table_off: int = csfield(S32)                  # 0x1C
    file_offsets: list[int] = csfield(Array(12, S32))     # 0x20
    file_counts: list[int] = csfield(Array(12, U16))      # 0x50
    user_pointer: int = csfield(U32)                      # 0x68
    # 0x6C
    
    name: str = csfield(cs.Pointer(0x14 + cs.this.name_offset, cs.CString("utf8")))

FRESHeaderParser = DataclassStruct(FRESHeader)

@dataclasses.dataclass
class IndexGroupEntry(DataclassMixin):
    search_value: int = csfield(U32) # 0x00
    left_index: int = csfield(U16)   # 0x04
    right_index: int = csfield(U16)  # 0x06
    _name_base: int = csfield_noinit(cs.Tell)
    name_offset: int = csfield(S32)  # 0x08
    _data_base: int = csfield_noinit(cs.Tell)
    data_offset: int = csfield(S32)  # 0x0C
    # 0x10

    name: str | None = csfield(
        cs.If(
            cs.this.name_offset != 0,
            cs.Pointer(cs.this._name_base + cs.this.name_offset, cs.CString("utf8"))
        )
    )

    data: FTEXHeader | None = csfield(cs.If(
            cs.this.data_offset != 0,
            cs.Pointer(cs.this._data_base + cs.this.data_offset, DataclassStruct(FTEXHeader))
        )
    )

@dataclasses.dataclass
class IndexGroup(DataclassMixin):
    size: int = csfield(U32)      # 0x00
    n_entries: int = csfield(U32) # 0x04
    # 0x08
    entries: list[IndexGroupEntry] = csfield(cs.Array(cs.this.n_entries, DataclassStruct(IndexGroupEntry)))

IndexGroupParser = DataclassStruct(IndexGroup)

class Bfres:
    def __init__(self, stream: io.BytesIO):
        self.header: FRESHeader = FRESHeaderParser.parse_stream(stream)
        self.textures: dict[str, list[np.ndarray]] = {}
        assert self.header.magic == b"FRES"

        self.index_groups: list[IndexGroup | None] = []
        for file_type in range(12):
            if self.header.file_counts[file_type] == 0:
                self.index_groups.append(None)
                continue

            stream.seek(0x20 + file_type*4 + self.header.file_offsets[file_type])
            g = IndexGroupParser.parse_stream(stream)

            for entry in g.entries:
                if entry.data and entry.data.file_name == "MaterialAlb":
                    width, height, depth = entry.data.width, entry.data.height, entry.data.depth
                    fmt = TEXTURE_FORMATS[entry.data.format]
                    blocks_x = max(1, (width + 3) // 4)
                    blocks_y = max(1, (height + 3) // 4)
                    slice_size = blocks_x * blocks_y * fmt.block_size
                    self.textures[entry.data.file_name] = []
                    bpp = surfaceGetBitsPerPixel(entry.data.format)

                    for z in range(depth):
                        deswizzled = deswizzle(
                            width,
                            height,
                            depth,
                            entry.data.format,
                            entry.data.aa_mode,
                            entry.data.usage,
                            entry.data.tile_mode,
                            entry.data.swizzle,
                            entry.data.pitch,
                            bpp,
                            z,
                            0,
                            entry.data.texture_data
                        )
                        raw = fmt.decoder(deswizzled[:slice_size], width, height)
                        raw_bgra = np.frombuffer(raw, dtype=np.uint8).reshape((width, height, 4))
                        raw_rgba = raw_bgra[..., [2, 1, 0, 3]]
                        decoded_rgba = np.empty_like(raw_rgba)
                        for target_ch, src in enumerate(entry.data.component_selector):
                            if src in (0, 1, 2, 3):
                                decoded_rgba[..., target_ch] = raw_rgba[..., src]
                            elif src == 4:
                                decoded_rgba[..., target_ch] = 0
                            elif src == 5:
                                decoded_rgba[..., target_ch] = 255

                        self.textures[entry.data.file_name].append(decoded_rgba)

            self.index_groups.append(g)

    def export(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)
        for name, textures in self.textures.items():
            for i, tex in enumerate(textures):
                Image.fromarray(tex, mode="RGBA").save(os.path.join(path, name + f"-{i}.png"))

def decode_bfres(path: str) -> Bfres:
    with open(path, "rb") as f:
        data = yaz0.decompress(f.read())
        stream = io.BytesIO(data)
        return Bfres(stream)