import trimesh
import os, dataclasses, io
import numpy as np
import construct as cs
from PIL import Image
from construct_typed import DataclassMixin, DataclassStruct, csfield, csfield_const, Array
from common.bfres.addrlib import deswizzle, surfaceGetBitsPerPixel
from oead import yaz0
from common.bfres.ftex import FTEXHeader, TEXTURE_FORMATS
from common.bfres.fmdl.fmdl import FMDLHeader
from common.bfres.index import IndexGroup, make_index_group_struct
from common.bfres.fmdl.util import fmat_to_trimesh_material
from common.bfres.fmdl.fmat import FMATHeader
from trimesh.visual.material import Material, PBRMaterial
from trimesh.visual import TextureVisuals

import logging
logger = logging.getLogger(__name__)

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class FRESHeader(DataclassMixin):
    magic: bytes            = csfield_const(cs.Bytes(4), b"FRES") # 0x00
    version: int            = csfield(U32)                        # 0x04
    bom: int                = csfield(U16)                        # 0x08
    header_size: int        = csfield(U16)                        # 0x0A
    file_size: int          = csfield(U32)                        # 0x0C
    file_alignment: int     = csfield(U32)                        # 0x10
    name_offset: int        = csfield(S32)                        # 0x14
    string_table_size: int  = csfield(S32)                        # 0x18
    string_table_off: int   = csfield(S32)                        # 0x1C
    file_offsets: list[int] = csfield(Array(12, S32))             # 0x20
    file_counts: list[int]  = csfield(Array(12, U16))             # 0x50
    user_pointer: int       = csfield(U32)                        # 0x68
    # 0x6C
    
    name: str = csfield(cs.Pointer(0x14 + cs.this.name_offset, cs.CString("utf8")))

GROUP_TYPES: list[None | DataclassStruct[IndexGroup]] = [
    make_index_group_struct(FMDLHeader),
    make_index_group_struct(FTEXHeader),
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
]

class Bfres:
    def __init__(self, stream: io.BytesIO):
        self.header: FRESHeader = DataclassStruct(FRESHeader).parse_stream(stream)
        assert self.header.magic == b"FRES"

        self.index_groups: list[IndexGroup | None] = []
        for file_type in range(12):
            if self.header.file_counts[file_type] == 0:
                self.index_groups.append(None)
                continue

            stream.seek(0x20 + file_type*4 + self.header.file_offsets[file_type])
            if GROUP_TYPES[file_type]:
                g = GROUP_TYPES[file_type].parse_stream(stream)
                self.index_groups.append(g)
            else:
                self.index_groups.append(None)
                logger.warning("Unsupported type: %d", file_type)

    def fmdl(self) -> IndexGroup[FMDLHeader]:
        return self.index_groups[0]

    def ftex(self) -> IndexGroup[FTEXHeader]:
        return self.index_groups[1]

    def list_models(self) -> list[str]:
        igroup: IndexGroup[FMDLHeader] = self.index_groups[0]
        return [i.name for i in igroup.entries if i.name]

    def list_textures(self) -> list[str]:
        igroup: IndexGroup[FTEXHeader] = self.index_groups[1]
        return [i.name for i in igroup.entries if i.name]
    
    def decode_model(self, model_name: str | None, lod_level: int = 0, texture_bfres: Bfres | None = None) -> trimesh.Scene | None:
        igroup: IndexGroup[FMDLHeader] = self.index_groups[0]
        
        for entry in igroup.entries:
            if not entry.data:
                continue

            if model_name is None:
                logger.warning("Model name is None, assuming first model out of %d '%s'", len(igroup.entries)-1, entry.name)

            elif entry.data.file_name != model_name:
                continue

            material_cache: dict[int, Material] = {}
            def fetch_material(index: int):
                if index in material_cache:
                    return material_cache[index]
                
                fmat: FMATHeader | None = None
                for fmat_entry in entry.data.fmat.entries:
                    if fmat_entry.data and fmat_entry.data.section_index == index:
                        fmat = fmat_entry.data

                if texture_bfres and fmat:
                    material = fmat_to_trimesh_material(fmat, texture_bfres)
                else:
                    material = PBRMaterial()

                material_cache[index] = material
                return material
            

            scene = trimesh.Scene()
            for shape in entry.data.fshp.entries:
                if not shape.data:
                    continue
                
                
                raw_vertices = entry.data.fvtx[shape.data.fvtx_index].get_attribute("_p0")
                raw_normals = entry.data.fvtx[shape.data.fvtx_index].get_attribute("_n0")
                raw_uvs = entry.data.fvtx[shape.data.fvtx_index].get_attribute("_u0")
                
                vertices = raw_vertices[:, :3].astype(np.float32)
                normals = raw_normals[:, :3].astype(np.float32)

                lod = shape.data.lods[lod_level]
                raw_indices = lod.build_indices()
                faces = raw_indices.astype(np.int32).reshape(-1, 3)
                mesh = trimesh.Trimesh(vertices=vertices, faces=faces, vertex_normals=normals, process=False)

                if raw_uvs is not None:
                    uvs = raw_uvs[:, :2].astype(np.float32)
                    uvs[:, 1] = 1.0 - uvs[:, 1] # bruh
                    mesh.visual = TextureVisuals(uv=uvs, material=fetch_material(shape.data.fmat_index))

                scene.add_geometry(mesh, node_name=shape.data.name)
            return scene

        return None

    def decode_texture(self, tex_name: str) -> list[np.ndarray]:
        igroup: IndexGroup[FTEXHeader] = self.index_groups[1]
        texture: list[np.ndarray] = []
        for entry in igroup.entries:
            if entry.data and entry.data.file_name == tex_name:
                width, height, depth = entry.data.width, entry.data.height, entry.data.depth
                
                if entry.data.format not in TEXTURE_FORMATS:
                    logger.error("Mode %i not supported, skipping texture %s", entry.data.format, tex_name)
                    return []
                
                fmt = TEXTURE_FORMATS[entry.data.format]
                blocks_x = max(1, (width + 3) // 4)
                blocks_y = max(1, (height + 3) // 4)
                slice_size = blocks_x * blocks_y * fmt.block_size
                texture = []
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

                    texture.append(decoded_rgba)

        return texture

    def export_texture(self, path: str, tex_name: str) -> None:
        os.makedirs(path, exist_ok=True)
        for i, tex in enumerate(self.decode_texture(tex_name)):
            Image.fromarray(tex, mode="RGBA").save(os.path.join(path, tex_name + f"-{i}.png"))

    @staticmethod
    def from_bytes(data: bytes) -> Bfres:
        return Bfres(io.BytesIO(data))

    @staticmethod
    def from_path(path: str) -> Bfres:
        with open(path, "rb") as f:
            data = yaz0.decompress(f.read())
            stream = io.BytesIO(data)
            return Bfres(stream)