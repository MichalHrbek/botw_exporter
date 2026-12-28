import dataclasses
import construct as cs
from construct_typed import DataclassMixin, csfield, DataclassStruct, csfield_noinit, csfield_const

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

# FVTX - https://mk8.tockdom.com/wiki/FMDL_(File_Format)#FVTX

@dataclasses.dataclass
class FVTXAttribute(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    name_offset: int = csfield(S32)

    buffer_index: int = csfield(U8)
    _padding: bytes = csfield(U8)
    buffer_offset: int = csfield(U16) # Offset in each element of the buffer
    buffer_format: int = csfield(U32) # GX2AttribFormat

    name: str = csfield(cs.Pointer(cs.this._base + cs.this.name_offset, cs.CString("utf8")))

@dataclasses.dataclass
class FVTXBuffer(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    data_pointer: int = csfield(U32)       # 0x00
    size: int = csfield(U32)               # 0x04
    handle: int = csfield(U32)             # 0x08 (runtime)
    stride: int = csfield(U16)             # 0x0C (bytes per element)
    buffering_count: int = csfield(U16)    # 0x0E (always 1)
    context_pointer: int = csfield(U32)    # 0x10 (runtime)
    data_offset: int = csfield(S32)        # 0x14
    # 0x18

    buffer: bytes = csfield(cs.Pointer(
        cs.this._base + 0x14 + cs.this.data_offset,
        cs.Bytes(cs.this.size)
    ))

@dataclasses.dataclass
class FVTXHeader(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    magic: bytes = csfield_const(cs.Bytes(4), b"FVTX")
    attribute_count: int = csfield(U8)
    buffer_count: int = csfield(U8)
    section_index: int = csfield(U16)

    vertex_count: int = csfield(U32)
    vertex_skin_count: int = csfield(U8)
    _padding: bytes = csfield(cs.Bytes(3))

    attribute_array_offset: int = csfield(S32)
    attribute_index_group: int = csfield(S32)
    buffer_array_offset: int = csfield(S32)
    user_pointer: int = csfield(U32) # runtime

    attributes: list[FVTXAttribute] = csfield(cs.Pointer(
        cs.this._base + 0x10 + cs.this.attribute_array_offset,
        cs.Array(
            cs.this.attribute_count,
            DataclassStruct(FVTXAttribute)
        )
    ))

    buffer: FVTXBuffer = csfield(cs.Pointer(
        cs.this._base + 0x18 + cs.this.buffer_array_offset,
        DataclassStruct(FVTXBuffer)
    ))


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
