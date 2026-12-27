import dataclasses
import numpy as np
import construct as cs
from construct_typed import DataclassMixin, DataclassStruct, csfield, csfield_const

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class BecoSegment(DataclassMixin):
    data: int = csfield(U16)
    length: int = csfield(U16)

def _calc_row_segments(ctx, idx) -> int:
    offs = ctx.row_offsets
    return max(0, (offs[idx + 1] - offs[idx]) // 2)

@dataclasses.dataclass
class Beco(DataclassMixin):
    magic: int = csfield_const(U32, 0x00112233)
    n_rows: int = csfield(U32)
    divisor: int = csfield(U32)
    padding: int = csfield(U32)

    row_offsets: list[int] = csfield(
        cs.Array(cs.this.n_rows, U32)
    )

    rows: list[list[BecoSegment]] = csfield(
        cs.Array(
            cs.this.n_rows - 1,
            cs.Pointer(
                lambda ctx: 16 + ctx.n_rows * 4 + 2 * ctx.row_offsets[ctx._index],
                cs.Array(
                    lambda ctx: _calc_row_segments(ctx, ctx._index),
                    DataclassStruct(BecoSegment)
                )
            )
        )
    )

    def to_grid(self) -> np.ndarray:
        width = max(
            (sum(seg.length for seg in row) for row in self.rows if row),
            default=0,
        )
        height = len(self.rows)

        grid = np.zeros((height, width), dtype=np.uint16)
        for y, row in enumerate(self.rows):
            x = 0
            for seg in row:
                grid[y, x : x + seg.length] = seg.data
                x += seg.length

        return grid

BecoParser = DataclassStruct(Beco)