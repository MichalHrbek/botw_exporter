import dataclasses
import construct as cs
from construct_typed import DataclassMixin, csfield, DataclassStruct, csfield_noinit, csfield_const
from common.bfres.fmdl.fvtx import FVTXBuffer
import numpy as np

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class VisibilityGroup(DataclassMixin):
    index_buffer_offset: int = csfield(U32) # offset from the start of the buffer in bytes
    point_count: int = csfield(U32)

@dataclasses.dataclass
class LODModel(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    primitive_type: int = csfield(U32) # GX2PrimitiveType ( GX2_PRIMITIVE_TRIANGLES = 4 )
    index_format: int = csfield(U32) # GX2IndexFormat ( GX2_INDEX_FORMAT_U16_BE = 4 )
    point_count: int = csfield(U32)
    visibility_group_count: int = csfield(U16)
    _padding: int = csfield(U16)

    visibility_group_offset: int = csfield(S32)
    index_buffer_offset: int = csfield(S32)
    skip_verts: int = csfield(U32)

    visibility_groups: list[VisibilityGroup] = csfield(cs.Pointer(
        cs.this._base + 0x10 + cs.this.visibility_group_offset,
        cs.Array(
            cs.this.visibility_group_count,
            DataclassStruct(VisibilityGroup)
        )
    ))

    index_buffer: FVTXBuffer | None = csfield(cs.If(
        cs.this.index_format == 4,
        cs.Pointer(
            cs.this._base + 0x14 + cs.this.index_buffer_offset,
            DataclassStruct(FVTXBuffer)
        )
    ))

    def build_indices(self) -> np.ndarray:
            assert self.index_format == 4
            assert self.primitive_type == 4
            assert self.index_buffer is not None

            raw = self.index_buffer.buffer
            parts = []
            for vg in self.visibility_groups:
                start = vg.index_buffer_offset
                end = start + vg.point_count * 2
                arr = np.frombuffer(raw[start:end], dtype=">u2")
                parts.append(arr)

            indices = np.concatenate(parts)
            if self.skip_verts:
                indices = indices.astype(np.uint32) + self.skip_verts
            return indices


@dataclasses.dataclass
class FSHPHeader(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    magic: bytes = csfield_const(cs.Bytes(4), b"FSHP")

    polygon_name_offset: int = csfield(S32)
    flags: int = csfield(U32)  # &0b10: has vertex buffer (always 2)

    section_index: int = csfield(U16)
    fmat_index: int = csfield(U16)
    fskl_index: int = csfield(U16)
    fvtx_index: int = csfield(U16)
    fskl_bone_skin_index: int = csfield(U16)

    vertex_skin_count: int = csfield(U8)  # 0: rigid (no skin), 1: rigid, 2+: smooth
    lods_count: int = csfield(U8)
    key_shape_count: int = csfield(U8)  # always 0
    target_attribute_count: int = csfield(U8)  # always 0
    visibility_group_tree_node_count: int = csfield(U16)

    radius: float = csfield(F32)

    fvtx_offset: int = csfield(S32)
    lods_offset: int = csfield(S32)
    fskl_index_array_offset: int = csfield(S32)
    key_shape_index_group_offset: int = csfield(S32)  # always 0
    visibility_group_tree_nodes_offset: int = csfield(S32)
    visibility_group_tree_ranges_offset: int = csfield(S32)
    visibility_group_tree_indices_offset: int = csfield(S32)

    user_pointer: int = csfield(U32)  # runtime

    name: str = csfield(cs.Pointer(cs.this._base + 0x04 + cs.this.polygon_name_offset, cs.CString("utf8")))
    lods: list[LODModel] = csfield(cs.Pointer(
        cs.this._base + 0x24 + cs.this.lods_offset,
        cs.Array(
            cs.this.lods_count,
            DataclassStruct(LODModel)
        )
    ))
