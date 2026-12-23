from oead import yaz0, Sarc

# 256x256*4 bytes
# [mat1_index:u8, mat2_index:u8, blend:u8, unknow: u8]
type MaterialMapTile = bytes

def decode_mate(filepath: str) -> dict[str, bytes]:
    with open(filepath, "rb") as f:
        yaz0_data = f.read()
        sarc_data = yaz0.decompress(yaz0_data)
        sarc = Sarc(sarc_data)
        return {
            i.name: bytes(i.data) for i in sarc.get_files()
        }