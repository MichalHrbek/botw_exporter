import os, json
import numpy as np
from terrain.tscb import *
from terrain.hght import decode_hght, HeightMapTile
from terrain.mate import decode_mate, MaterialMapTile
from terrain.water import decode_water
from config import INPUT_MAT_TYPES, OUTPUT_MAT_COLORS, LOD_LEVEL_COLORS

class Terrain:
    def __init__(self, game_path: str, update_path: str):
        self.game_path = game_path
        self.update_path = update_path
        self.tscb = TscbParser.parse_file(game_path + os.path.join("content", "Terrain", "A", "MainField.tscb"))
        self.loader = TerrainLoader(self.tscb, self.game_path, self.update_path)
        
    def colorize_heightmap(heightmap: np.ndarray, lowland_rgb = (41,24,0), peak_rgb = (201, 196, 181), interval: int = 10, h_min = 0.0, h_max = 800.0) -> np.ndarray:
        h = np.asarray(heightmap.T, dtype=np.float32)
        h = np.floor(h / interval) * interval

        if h_max - h_min == 0:
            t = np.zeros_like(h)
        else:
            t = (h - h_min) / (h_max - h_min)

        low = np.asarray(lowland_rgb, dtype=np.float32)
        peak = np.asarray(peak_rgb, dtype=np.float32)

        rgb = low + t[..., np.newaxis] * (peak - low)
        return np.clip(rgb, 0, 255).astype(np.uint8)


    def colorize_matmap(matmap: bytes) -> np.ndarray:
        MAT_TO_COLOR = {i: OUTPUT_MAT_COLORS[INPUT_MAT_TYPES[i]] for i in INPUT_MAT_TYPES}
        palette = np.zeros((256,3), dtype=np.uint8)
        for i in MAT_TO_COLOR:
            palette[i] = MAT_TO_COLOR[i]

        bm = np.frombuffer(matmap, dtype=np.uint8).reshape(256, 256, 4).swapaxes(0, 1)
        c1 = palette[bm[..., 0]].astype(np.uint16)
        c2 = palette[bm[..., 1]].astype(np.uint16)
        w = bm[..., 2][..., np.newaxis].astype(np.uint16)

        rgb = ((c1 * (255 - w) + c2 * w) >> 8)
        return rgb.astype(np.uint8)

    def export(self, folder: str, lods: list[int], do_hght: bool = True, do_mate: bool = True, do_water: bool = True) -> None:
        tiles = []
        scales = set([LEVEL2SCALE[i] for i in lods])
        for i in self.tscb.tiles:
            if i.scale not in scales:
                continue
            tiles.append({
                "x": i.x,
                "z": i.z,
                "scale": i.scale,
                "lod": SCALE2LEVEL[i.scale],
                "name": i.name,
                "water": i.has_water(),
            })

        header = {
            "max_height": self.tscb.max_height,
            "world_scale": self.tscb.world_scale,
            "tiles": tiles,
            "uv_scales": [[i.uvx, i.uvy] for i in self.tscb.materials]
        }

        for i in tiles:
            os.makedirs(folder, exist_ok=True)
            os.makedirs(os.path.join(folder, "hght"), exist_ok=True)
            os.makedirs(os.path.join(folder, "mate"), exist_ok=True)
            os.makedirs(os.path.join(folder, "water"), exist_ok=True)

            if do_hght:
                fp = os.path.join(folder, "hght", i["name"] + ".hght")
                with open(fp, "wb") as f:
                    f.write(self.loader.get_heightmap(i["name"]).tobytes())

            if do_mate:
                fp = os.path.join(folder, "mate", i["name"] + ".mate")
                with open(fp, "wb") as f:
                    f.write(self.loader.get_matmap(i["name"]))

            if do_water:
                if i["water"]:
                    fp = os.path.join(folder, "water", i["name"] + ".water")
                    with open(fp, "wb") as f:
                        f.write(self.loader.get_watermap(i["name"]))

        with open(os.path.join(folder, "terrain.json"), "w") as f:
            json.dump(header, f)


    def visualize(self, resolution=1000, texture_lod=2, heightmap_or_material: bool = False, visible_lod_bounds = [0,1,2,3,4,5,6,7,8]):
        try:
            import pygame as pg
        except ImportError as e:
            print("Visualization requires pygame", e)
            return

        pg.init()
        screen = pg.display.set_mode((resolution, resolution))
        running = True

        screen.fill((255,255,255))

        scale = LEVEL2SCALE[texture_lod]
        hmaps: list[tuple[Tile,HeightMapTile]] = []
        mmaps: list[tuple[Tile,MaterialMapTile]] = []
        bbox = self.tscb.get_lod_bbox(LEVEL2SCALE[texture_lod])
        
        for i in self.tscb.tiles:
            if i.scale == scale:
                hmaps.append((i, self.loader.get_heightmap(i.name)))
                mmaps.append((i, self.loader.get_matmap(i.name)))
        
        # bbox = self.tscb.get_lod_bbox(scale)
        bbox = -16.0, -16.0, 16.0, 16.0
        ox = -bbox[0]/scale
        oy = -bbox[1]/scale
        w = int((bbox[2]-bbox[0])/scale)
        h = int((bbox[3]-bbox[1])/scale)


        surf = pg.Surface((w*256,h*256))
        for (tile, hm), (_, mm) in zip(hmaps, mmaps):
            if heightmap_or_material:
                hm = hm.astype(np.float32) * (self.tscb.max_height / np.iinfo(np.uint16).max)
                colored = pg.pixelcopy.make_surface(Terrain.colorize_heightmap(hm))
            else:
                colored = pg.pixelcopy.make_surface(Terrain.colorize_matmap(mm))

            tile.get_normalized_rect()
            rect = pg.Rect(
                (tile.x/scale+ox)*256-128,
                (tile.z/scale+oy)*256-128,
                256,
                256
            )
            surf.blit(colored, rect)
        surf_scaled = pg.transform.smoothscale(surf, (resolution,resolution))
        screen.blit(surf_scaled, (0,0,w,h))

        for i in sorted(self.tscb.tiles, key=lambda tile: -tile.scale):
            level = SCALE2LEVEL[i.scale]
            if level not in visible_lod_bounds:
                continue
            x,y,w,h = i.get_uv_normalized_rect()
            border = 9-SCALE2LEVEL[i.scale]
            pg.draw.rect(screen, LOD_LEVEL_COLORS[SCALE2LEVEL[i.scale]], pg.Rect(x*resolution,y*resolution,w*resolution,h*resolution), border)

        
        while running:
            pg.display.update()
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    running = False
                    pg.quit()

class TerrainLoader:
    def __init__(self, tscb: Tscb, game_path: str, update_path: str):
        self.tscb = tscb
        self.heightmaps: dict[str, HeightMapTile] = {}
        self.materialmaps: dict[str, MaterialMapTile] = {}
        self.watermaps: dict[str, bytes] = {}
        
        self.game_path = game_path
        self.update_path = update_path

    def get_heightmap(self, name: str) -> HeightMapTile:
        if name in self.heightmaps:
            return self.heightmaps[name]

        parent_name = f"{((int(name, 16) // 4) * 4):X}"
        data = decode_hght(os.path.join(self.game_path, "content", "Terrain", "A", "MainField", parent_name + ".hght.sstera"))
        for i in data:
            self.heightmaps[i.removesuffix(".hght")] = data[i]
        return self.heightmaps.get(name)

    def get_matmap(self, name: str) -> MaterialMapTile:
        if name in self.materialmaps:
            return self.materialmaps[name]

        parent_name = f"{((int(name, 16) // 4) * 4):X}"
        data = decode_mate(os.path.join(self.game_path, "content", "Terrain", "A", "MainField", parent_name + ".mate.sstera"))
        for i in data:
            self.materialmaps[i.removesuffix(".mate")] = data[i]
        return self.materialmaps.get(name)

    def get_watermap(self, name: str) -> bytes:
        if name in self.watermaps:
            return self.watermaps[name]

        parent_name = f"{((int(name, 16) // 4) * 4):X}"
        data = decode_water(os.path.join(self.update_path, "content", "Terrain", "A", "MainField", parent_name + ".water.extm.sstera"))
        for i in data:
            self.watermaps[i.removesuffix(".water.extm")] = data[i]
        return self.watermaps.get(name)
