import dataclasses
import construct as cs
from construct_typed import DataclassMixin, DataclassStruct, csfield, csfield_noinit, Array
from typing import TypeVar

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

T = TypeVar('T')

@dataclasses.dataclass
class IndexGroupEntry[T](DataclassMixin):
    _base: int
    search_value: int
    left_index: int
    right_index: int
    name_offset: int
    data_offset: int
    name: str | None
    data: T | None

@dataclasses.dataclass
class IndexGroup[T](DataclassMixin):
    size: int
    n_entries: int
    entries: list[IndexGroupEntry[T]]

def make_index_group_entry_struct(data_cls: type[T]) -> DataclassStruct[IndexGroupEntry[T]]:
    @dataclasses.dataclass
    class _IndexGroupEntry(IndexGroupEntry[T]):
        _base: int        = csfield_noinit(cs.Tell)
        search_value: int = csfield(U32)            # 0x00
        left_index: int   = csfield(U16)            # 0x04
        right_index: int  = csfield(U16)            # 0x06
        name_offset: int  = csfield(S32)            # 0x08
        data_offset: int  = csfield(S32)            # 0x0C

        name: str | None = csfield(
            cs.If(
                cs.this.name_offset != 0,
                cs.Pointer(cs.this._base + 0x08 + cs.this.name_offset, cs.CString("utf8"))
            )
        )

        data: T | None = csfield(
            cs.If(
                cs.this.data_offset != 0,
                cs.Pointer(cs.this._base + 0x0C + cs.this.data_offset, DataclassStruct(data_cls))
            )
        )

    return DataclassStruct(_IndexGroupEntry)  # type: ignore[return-value]


def make_index_group_struct(data_cls: type[T]) -> DataclassStruct[IndexGroup[T]]:
    entry_struct = make_index_group_entry_struct(data_cls)

    @dataclasses.dataclass
    class _IndexGroup(IndexGroup[T]):
        size: int      = csfield(U32) # 0x00
        n_entries: int = csfield(U32) # 0x04
        entries: list[IndexGroupEntry[T]] = csfield(
            cs.Array(cs.this.n_entries+1, entry_struct)
        )

    return DataclassStruct(_IndexGroup)  # type: ignore[return-value]