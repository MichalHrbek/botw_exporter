from oead import yaz0, Sarc

def decode_water(filepath: str) -> dict[str, bytes]:
    with open(filepath, "rb") as f:
        yaz0_data = f.read()
        sarc_data = yaz0.decompress(yaz0_data)
        sarc = Sarc(sarc_data)
        return {
            i.name: bytes(i.data) for i in sarc.get_files()
        }