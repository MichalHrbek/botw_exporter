import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from climate.beco import Beco, BecoParser
from oead import aamp, byml, Sarc, yaz0, Color4f

CLIMATE_NAME_TO_IDX: dict[str, int] = {
    "HyrulePlainClimate": 0,
    "NorthHyrulePlainClimate": 1,
    "HebraFrostClimate": 2,
    "TabantaAridClimate": 3,
    "FrostClimate": 4,
    "GerudoDesertClimate": 5,
    "GerudoPlateauClimate": 6,
    "EldinClimateLv0": 7,
    "TamourPlainClimate": 8,
    "ZoraTemperateClimate": 9,
    "HateruPlainClimate": 10,
    "FiloneSubtropicalClimate": 11,
    "SouthHateruHumidTemperateClimate": 12,
    "EldinClimateLv1": 13,
    "EldinClimateLv2": 14,
    "DarkWoodsClimat": 15,
    "LostWoodClimate": 16,
    "GerudoFrostClimate": 17,
    "KorogForest": 18,
    "GerudoDesertClimateLv2": 19,
}

def plot_beco(beco: Beco):
    grid = beco.to_grid()

    unique_vals, inverse = np.unique(grid, return_inverse=True)
    indexed_grid = inverse.reshape(grid.shape)

    rng = np.random.default_rng(42)
    colors = rng.random((len(unique_vals), 3))
    cmap = ListedColormap(colors)

    im = plt.imshow(indexed_grid, cmap=cmap, interpolation="nearest", origin="upper")
    
    plt.tight_layout()
    plt.show()

def area_id_to_climate_id(area_data, area_id: int) -> int:
    return CLIMATE_NAME_TO_IDX[area_data[area_id]["Climate"]]

def normalize_color(color) -> tuple[float,float,float]:
    size = np.sqrt(color[0]**2+color[1]**2+color[2]**2)
    if size == 0.0:
        return (0.0,0.0,0.0)
    return (color[0]/size, color[1]/size, color[2]/size)

with open("../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Game] [00050000101c9400]/content/Pack/Bootup.pack", "rb") as f:
    sarc = Sarc(f.read())
    beco_yaz = sarc.get_file("Ecosystem/FieldMapArea.sbeco").data
    beco_raw = yaz0.decompress(beco_yaz)

    area_data_yaz = sarc.get_file("Ecosystem/AreaData.sbyml").data
    area_data_raw = yaz0.decompress(area_data_yaz)
    area_data = byml.from_binary(area_data_raw)
    beco = BecoParser.parse(beco_raw)

with open("../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Game] [00050000101c9400]/content/Pack/TitleBG.pack", "rb") as f:
    sarc = Sarc(f.read())
    bwinfo_data = sarc.get_file("WorldMgr/normal.bwinfo").data
    bwinfo = aamp.ParameterIO.from_binary(bwinfo_data)

grid = beco.to_grid()

unique_vals, inverse = np.unique(grid, return_inverse=True)
indexed_grid = inverse.reshape(grid.shape)

rng = np.random.default_rng(42)
colors = rng.random((len(unique_vals), 3))
for i,j in enumerate(unique_vals):
    idx = area_id_to_climate_id(area_data, i)
    climate: aamp.ParameterObject = bwinfo.objects.get(f"ClimateDefines_{idx}")
    pal_set_id = climate.params.get("PaletteSetSelect")
    env_attr = bwinfo.objects.get(f"EnvAttribute_{pal_set_id}")
    pal_id = env_attr.params.get("PaletteSel00")
    pal0 = bwinfo.objects.get(f"EnvPalette_{pal_id}")

    c: Color4f = pal0.params.get("Cloud0_ColorBase").v
    colors[i] = normalize_color((c.r, c.g, c.b))

cmap = ListedColormap(colors)
im = plt.imshow(indexed_grid, cmap=cmap, interpolation="nearest", origin="upper")

plt.tight_layout()
plt.show()