import os, logging
from terrain.terrain import Terrain
from common.bfres.bfres import Bfres
from actors.util import export_static_actors_with_models
from fs.loader import FSLoader

logging.basicConfig(
    level=logging.ERROR,
    format="[%(levelname)s] %(name)s: %(message)s"
)

def main():
    GAME_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Game] [00050000101c9400]/"
    UPDATE_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [Update] [0005000e101c9400]/"
    DLC_DIRECTORY = "../../bin/roms/wiiu/botw/The Legend of Zelda Breath of the Wild [DLC] [0005000c101c9400]/"
    loader = FSLoader(GAME_DIRECTORY, UPDATE_DIRECTORY, DLC_DIRECTORY)

    terrain = Terrain(GAME_DIRECTORY, UPDATE_DIRECTORY)
    terrain.visualize()

    print("Exporting hght, mate, water")
    terrain.export("export/", [0,1,2,3,4,5,6,7,8])

    bfres = Bfres.from_path(os.path.join(GAME_DIRECTORY, "content", "Model", "Terrain.Tex1.sbfres"))

    for name in bfres.list_textures():
        print("Exporting texture:", name)
        bfres.export_texture("export/textures/", name)

    print("Exporting static actors")
    export_static_actors_with_models(loader, "export/")

if __name__ == "__main__":
    main()