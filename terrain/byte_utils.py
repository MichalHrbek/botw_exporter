def cstring(data: bytes, offset: int = 0) -> bytes:
    end = data.index(b'\x00', offset)
    return data[offset:end]