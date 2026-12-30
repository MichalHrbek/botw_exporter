import json, os
from actors.actorinfo import ActorInfo
from actors.mubin import Mubin, ActorInstance
from oead import yaz0
from dataclasses import asdict
from oead import yaz0, Sarc
from pathlib import Path
from common.bfres.bfres import Bfres
from fs.loader import FSLoader
from tqdm import tqdm

import logging
logger = logging.getLogger(__name__)

def parse_static_actors(loader: FSLoader) -> dict[str, Mubin]:
    data = {}
    for letter in "ABCDEFGHIJ":
        for number in range(1,9):
            area_name = f"{letter}-{number}"
            mubin_raw = yaz0.decompress(loader.find_exact(f"content/0010/Map/MainField/{area_name}/{area_name}_Static.smubin").read_bytes())
            map_area: Mubin = Mubin.from_bytes(mubin_raw)
            data[area_name] = map_area
    return data

def export_static_actors(dlc_path: str, export_path: str) -> None:
    os.makedirs(export_path, exist_ok=True)
    data = {i: asdict(j) for i,j in parse_static_actors(dlc_path).items()}

    with open(Path(export_path, "props.json"), "w") as f:
        json.dump(data, f)

def find_bfres(loader: FSLoader, model_name: str) -> list[Path]:
    base = Path("content/Model/")
    
    if p := loader.find_exact(base / (model_name + ".sbfres")):
        return [p]

    files = []
    for part in range(100):
        if p := loader.find_exact(base / f"{model_name}-{part:0>2}.sbfres"):
            files.append(p)
        elif part:
            # TODO: figure out why some multipart files start at 00 and others at 01
            return files
    
    return files

def export_static_actors_with_models(loader: FSLoader, export_path: str) -> None:
    os.makedirs(export_path, exist_ok=True)
    os.makedirs(Path(export_path, "models/"), exist_ok=True)
    actors_by_area = parse_static_actors(loader)

    with open(Path(export_path, "props.json"), "w") as f:
        json.dump({i: asdict(j) for i,j in actors_by_area.items()}, f)

    actor_names: set[str] = set()
    for i in actors_by_area.values():
        for j in i.Objs:
            actor_names.add(j.UnitConfigName)

    decompressed = yaz0.decompress(loader.find_exact("content/Actor/ActorInfo.product.sbyml").read_bytes())
    actor_info = ActorInfo.from_bytes(decompressed)
    cache: dict[tuple[str, str | None], str | None] = {}
    logger.setLevel(logging.WARNING)

    for i in tqdm(actor_names):
        info = actor_info.find_by_name(i)

        if info:
            if not info.bfres:
                continue

            cache_key = (info.bfres, info.mainModel)
            if cache_key in cache:
                info.mainModel = cache[cache_key]
                continue

            bfres_files = find_bfres(loader, info.bfres)
            if not bfres_files:
                logger.warning("BFRES not found: %s, %s", info.bfres, info.mainModel) # Theese files have a .sbitemico present
                info.mainModel = None
                cache[cache_key] = None
                continue

            for file in bfres_files:
                model_bfres = Bfres.from_path(file)

                if info.mainModel is None:
                    contents = model_bfres.list_models()
                    assert len(contents) == 1
                    info.mainModel = contents[0]

                scene = model_bfres.decode_model(info.mainModel)

                if scene is not None:
                    break
            else:
                logger.warning("Model not found in bfres: %s, %s, %s", bfres_files, info.bfres, info.mainModel)
                info.mainModel = None
                cache[cache_key] = None
                continue

            if scene.is_empty:
                logger.warning("Scene empty: %s, %s, %s", bfres_files, info.bfres, info.mainModel)
                info.mainModel = None
                cache[cache_key] = None
                continue

            cache[cache_key] = info.mainModel

            scene.export(os.path.join("export/models/", f"{info.mainModel}.glb"))
            # TODO: Names might not be unique

        else:
            logger.warning("No ActorInfo for: %s", i)

    with open(Path(export_path, "actor_info.json"), "w") as f:
        json.dump(actor_info.as_clean_dict(), f)