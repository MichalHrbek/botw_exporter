import os
from terrain.terrain import Terrain
from bfres.bfres import decode_bfres

GAME_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Game] [00050000101c9400]/"
UPDATE_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Update] [0005000e101c9400]/"
# If your base game and update are combined
# UPDATE_DIRECTORY = GAME_DIRECTORY

terrain = Terrain(GAME_DIRECTORY, UPDATE_DIRECTORY)
terrain.visualize()

print("Decoding textures")
bfres = decode_bfres(os.path.join(GAME_DIRECTORY, "content", "Model", "Terrain.Tex1.sbfres"))

print("Exporting")
terrain.export("export/", [0,1,2,3,4,5,6,7,8])
bfres.export("export/textures/")
