import os
from terrain.terrain import Terrain
from common.bfres.bfres import decode_bfres
from actors.mubin import export_static_actors

GAME_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Game] [00050000101c9400]/"
UPDATE_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Update] [0005000e101c9400]/"
DLC_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [DLC] [0005000c101c9400]/"

terrain = Terrain(GAME_DIRECTORY, UPDATE_DIRECTORY)
terrain.visualize()

bfres = decode_bfres(os.path.join(GAME_DIRECTORY, "content", "Model", "Terrain.Tex1.sbfres"))

print("Exporting hght, mate, water")
terrain.export("export/", [0,1,2,3,4,5,6,7,8])

for name in [i.name for i in bfres.index_groups[1].entries if i.name]:
    print("Exporting texture:", name)
    bfres.export("export/textures/", name)

print("Exporting static actors")
export_static_actors(DLC_DIRECTORY, "export/")

model_bfres = decode_bfres(os.path.join(UPDATE_DIRECTORY, "content/Model/Obj_RockSnow_A-00.sbfres"))
os.makedirs("export/models/", exist_ok=True)

for (name, model) in model_bfres.decode_model("Obj_RockSetSnow_A_04").items():
    model.export(os.path.join("export/models/", f"Obj_RockSetSnow_A_04-{name}.obj"))