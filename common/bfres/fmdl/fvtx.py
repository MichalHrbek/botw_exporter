import dataclasses
import construct as cs
from construct_typed import DataclassMixin, csfield, DataclassStruct, csfield_noinit, csfield_const
import numpy as np

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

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

    buffers: list[FVTXBuffer] = csfield(cs.Pointer(
        cs.this._base + 0x18 + cs.this.buffer_array_offset,
        cs.Array(
            cs.this.buffer_count,
            DataclassStruct(FVTXBuffer)
        )
    ))

    def get_attribute_raw(self, name: str) -> bytes | None:
        for attr in self.attributes:
            if attr.name != name:
                continue

            buffer = self.buffers[attr.buffer_index]
            attr_size = GX2_ATTRIB_FORMAT_SIZES.get(attr.buffer_format & 0xFF)
            if attr_size is None:
                raise ValueError(f"Unknown GX2AttribFormat: {attr.buffer_format:#x}")

            stride = buffer.stride
            offset = attr.buffer_offset
            data = buffer.buffer

            arr = np.frombuffer(data, dtype=np.uint8, count=self.vertex_count * stride)
            arr = arr.reshape(self.vertex_count, stride)
            return arr[:, offset : offset + attr_size].tobytes()

        return None

    def get_attribute(self, name: str) -> np.ndarray | None:
        for attr in self.attributes:
            if attr.name != name:
                continue

            buffer = self.buffers[attr.buffer_index]
            fmt = attr.buffer_format
            stride = buffer.stride
            offset = attr.buffer_offset

            spec = GX2_STANDARD_FORMATS.get(fmt)
            if spec is not None:
                dtype_str, count, mode = spec
                dt = np.dtype(dtype_str)
                attr_size = dt.itemsize * count
            else:
                attr_size = 1 if fmt == 0x0001 else 4  # 4_4 vs 10_10_10_2 / 10_11_11

            # interleaved
            arr = np.frombuffer(
                buffer.buffer, dtype=np.uint8, count=self.vertex_count * stride
            ).reshape(self.vertex_count, stride)
            raw = np.ascontiguousarray(arr[:, offset : offset + attr_size])

            if spec is None:
                return _decode_packed(raw, fmt)

            data = raw.view(dt).reshape(self.vertex_count, count)

            if mode == "raw":
                return data
            if mode == "to_float":
                return data.astype(np.float32)
            if mode == "unorm":
                max_val = np.iinfo(dt).max
                return data.astype(np.float32) / max_val
            if mode == "snorm":
                max_val = np.iinfo(dt).max
                return np.maximum(data.astype(np.float32) / max_val, -1.0)

        return None

GX2_ATTRIB_FORMAT_SIZES: dict[int, int] = {
    0x00: 1,   # 8
    0x01: 1,   # 4_4
    0x02: 2,   # 16
    0x03: 2,   # 16_FLOAT
    0x04: 2,   # 8_8
    0x05: 4,   # 32
    0x06: 4,   # 32_FLOAT
    0x07: 4,   # 16_16
    0x08: 4,   # 16_16_FLOAT
    0x09: 4,   # 10_11_11_FLOAT
    0x0A: 4,   # 8_8_8_8
    0x0B: 4,   # 10_10_10_2
    0x0C: 8,   # 32_32
    0x0D: 8,   # 32_32_FLOAT
    0x0E: 8,   # 16_16_16_16
    0x0F: 8,   # 16_16_16_16_FLOAT
    0x10: 12,  # 32_32_32
    0x11: 12,  # 32_32_32_FLOAT
    0x12: 16,  # 32_32_32_32
    0x13: 16,  # 32_32_32_32_FLOAT
}

GX2_STANDARD_FORMATS: dict[int, tuple[str, int, str]] = {
    # 8-bit (x1)
    0x0000: (">u1", 1, "unorm"),     # 8_UNORM
    0x0100: (">u1", 1, "raw"),       # 8_UINT
    0x0200: (">i1", 1, "snorm"),     # 8_SNORM
    0x0300: (">i1", 1, "raw"),       # 8_SINT
    0x0800: (">u1", 1, "to_float"),  # 8_UINT_TO_FLOAT
    0x0A00: (">i1", 1, "to_float"),  # 8_SINT_TO_FLOAT
    # 16-bit (x1)
    0x0002: (">u2", 1, "unorm"),     # 16_UNORM
    0x0102: (">u2", 1, "raw"),       # 16_UINT
    0x0202: (">i2", 1, "snorm"),     # 16_SNORM
    0x0302: (">i2", 1, "raw"),       # 16_SINT
    0x0803: (">f2", 1, "raw"),       # 16_FLOAT
    0x0802: (">u2", 1, "to_float"),  # 16_UINT_TO_FLOAT
    0x0A02: (">i2", 1, "to_float"),  # 16_SINT_TO_FLOAT
    # 8-bit (x2)
    0x0004: (">u1", 2, "unorm"),     # 8_8_UNORM
    0x0104: (">u1", 2, "raw"),       # 8_8_UINT
    0x0204: (">i1", 2, "snorm"),     # 8_8_SNORM
    0x0304: (">i1", 2, "raw"),       # 8_8_SINT
    0x0804: (">u1", 2, "to_float"),  # 8_8_UINT_TO_FLOAT
    0x0A04: (">i1", 2, "to_float"),  # 8_8_SINT_TO_FLOAT
    # 32-bit (x1)
    0x0105: (">u4", 1, "raw"),       # 32_UINT
    0x0305: (">i4", 1, "raw"),       # 32_SINT
    0x0806: (">f4", 1, "raw"),       # 32_FLOAT
    # 16-bit (x2)
    0x0007: (">u2", 2, "unorm"),     # 16_16_UNORM
    0x0107: (">u2", 2, "raw"),       # 16_16_UINT
    0x0207: (">i2", 2, "snorm"),     # 16_16_SNORM
    0x0307: (">i2", 2, "raw"),       # 16_16_SINT
    0x0808: (">f2", 2, "raw"),       # 16_16_FLOAT
    0x0807: (">u2", 2, "to_float"),  # 16_16_UINT_TO_FLOAT
    0x0A07: (">i2", 2, "to_float"),  # 16_16_SINT_TO_FLOAT
    # 8-bit (x4)
    0x000A: (">u1", 4, "unorm"),     # 8_8_8_8_UNORM
    0x010A: (">u1", 4, "raw"),       # 8_8_8_8_UINT
    0x020A: (">i1", 4, "snorm"),     # 8_8_8_8_SNORM
    0x030A: (">i1", 4, "raw"),       # 8_8_8_8_SINT
    0x080A: (">u1", 4, "to_float"),  # 8_8_8_8_UINT_TO_FLOAT
    0x0A0A: (">i1", 4, "to_float"),  # 8_8_8_8_SINT_TO_FLOAT
    # 32-bit (x2)
    0x010C: (">u4", 2, "raw"),       # 32_32_UINT
    0x030C: (">i4", 2, "raw"),       # 32_32_SINT
    0x080D: (">f4", 2, "raw"),       # 32_32_FLOAT
    # 16-bit (x4)
    0x000E: (">u2", 4, "unorm"),     # 16_16_16_16_UNORM
    0x010E: (">u2", 4, "raw"),       # 16_16_16_16_UINT
    0x020E: (">i2", 4, "snorm"),     # 16_16_16_16_SNORM
    0x030E: (">i2", 4, "raw"),       # 16_16_16_16_SINT
    0x080F: (">f2", 4, "raw"),       # 16_16_16_16_FLOAT
    0x080E: (">u2", 4, "to_float"),  # 16_16_16_16_UINT_TO_FLOAT
    0x0A0E: (">i2", 4, "to_float"),  # 16_16_16_16_SINT_TO_FLOAT
    # 32-bit (x3)
    0x0110: (">u4", 3, "raw"),       # 32_32_32_UINT
    0x0310: (">i4", 3, "raw"),       # 32_32_32_SINT
    0x0811: (">f4", 3, "raw"),       # 32_32_32_FLOAT
    # 32-bit (x4)
    0x0112: (">u4", 4, "raw"),       # 32_32_32_32_UINT
    0x0312: (">i4", 4, "raw"),       # 32_32_32_32_SINT
    0x0813: (">f4", 4, "raw"),       # 32_32_32_32_FLOAT
}

def _sign_extend(vals: np.ndarray, bits: int) -> np.ndarray:
    sign_bit = 1 << (bits - 1)
    return ((vals ^ sign_bit) - sign_bit).astype(np.int32)


def _decode_packed(raw: np.ndarray, fmt: int) -> np.ndarray:
    # 4_4_UNORM (1 byte)
    if fmt == 0x0001:
        b = raw.reshape(-1)
        x = (b & 0x0F).astype(np.float32) / 15.0
        y = ((b >> 4) & 0x0F).astype(np.float32) / 15.0
        return np.stack([x, y], axis=-1)

    # 10_10_10_2 variants (4 bytes, be uint32)
    if fmt in (0x000B, 0x010B, 0x020B, 0x030B):
        words = np.ascontiguousarray(raw).view(">u4").reshape(-1)
        x = words & 0x3FF
        y = (words >> 10) & 0x3FF
        z = (words >> 20) & 0x3FF
        w = (words >> 30) & 0x3

        if fmt == 0x000B:  # UNORM
            return np.stack([
                x.astype(np.float32) / 1023.0,
                y.astype(np.float32) / 1023.0,
                z.astype(np.float32) / 1023.0,
                w.astype(np.float32) / 3.0,
            ], axis=-1)
        if fmt == 0x010B:  # UINT
            return np.stack([x, y, z, w], axis=-1).astype(np.uint32)
        if fmt == 0x020B:  # SNORM ("2" part is UNORM per GX2 header)
            sx = np.maximum(_sign_extend(x, 10).astype(np.float32) / 511.0, -1.0)
            sy = np.maximum(_sign_extend(y, 10).astype(np.float32) / 511.0, -1.0)
            sz = np.maximum(_sign_extend(z, 10).astype(np.float32) / 511.0, -1.0)
            uw = w.astype(np.float32) / 3.0
            return np.stack([sx, sy, sz, uw], axis=-1)
        if fmt == 0x030B:  # SINT
            return np.stack([
                _sign_extend(x, 10),
                _sign_extend(y, 10),
                _sign_extend(z, 10),
                _sign_extend(w, 2),
            ], axis=-1)

    raise NotImplementedError(f"Unsupported GX2AttribFormat: {fmt:#x}")