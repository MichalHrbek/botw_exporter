import dataclasses
import construct as cs
from construct_typed import DataclassMixin, csfield, DataclassStruct, csfield_noinit, csfield_const
from common.bfres.index import IndexGroup, make_index_group_struct
from common.bfres.fmdl.fshp import FSHPHeader
from common.bfres.fmdl.fvtx import FVTXHeader
from common.bfres.fmdl.fmat import FMATHeader

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class FMDLHeader(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    magic: bytes = csfield_const(cs.Bytes(4), b"FMDL")
    file_name_offset: int = csfield(S32)
    file_path_offset: int = csfield(S32)
    
    fskl_offset: int = csfield(S32)
    fvtx_offset: int = csfield(S32)
    fshp_offset: int = csfield(S32)
    fmat_offset: int = csfield(S32)
    user_data_offset: int = csfield(S32)

    fvtx_count: int = csfield(U16)
    fshp_count: int = csfield(U16)
    fmat_count: int = csfield(U16)
    user_data_count: int = csfield(U16)

    vertex_count: int = csfield(U32)
    user_pointer: int = csfield(U32) # runtime

    file_name: str = csfield(cs.Pointer(cs.this._base + 0x04 + cs.this.file_name_offset, cs.CString("utf8")))
    file_path: str = csfield(cs.Pointer(cs.this._base + 0x08 + cs.this.file_path_offset, cs.CString("utf8")))

    fvtx: list[FVTXHeader] = csfield(cs.Pointer(
        cs.this._base + 0x10 + cs.this.fvtx_offset,
        cs.Array(
            cs.this.fvtx_count,
            DataclassStruct(FVTXHeader)
        )
    ))

    fshp: IndexGroup[FSHPHeader] = csfield(cs.Pointer(
        cs.this._base + 0x14 + cs.this.fshp_offset,
        make_index_group_struct(FSHPHeader)
    ))

    fmat: IndexGroup[FMATHeader] = csfield(cs.Pointer(
        cs.this._base + 0x18 + cs.this.fmat_offset,
        make_index_group_struct(FMATHeader)
    ))
