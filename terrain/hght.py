from oead import yaz0, Sarc
import numpy as np

type HeightMapTile = np.ndarray[(256,256), np.uint16]

def decode_hght(filepath: str) -> dict[str, HeightMapTile]:
    with open(filepath, "rb") as f:
        yaz0_data = f.read()
        sarc_data = yaz0.decompress(yaz0_data)
        sarc = Sarc(sarc_data)
        return {
            i.name: np.frombuffer(i.data, dtype=">u2").reshape((256, 256)) for i in sarc.get_files()
        }