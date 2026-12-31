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
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import defaultdict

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

def find_bfres(loader: FSLoader, model_name: str) -> tuple[Path | None, list[Path]]:
    base = Path("content/Model/")
    tex_p = loader.find_exact(base / (model_name + ".Tex1.sbfres"))
    
    if p := loader.find_exact(base / (model_name + ".sbfres")):
        return tex_p, [p]

    files = []
    for part in range(100):
        if p := loader.find_exact(base / f"{model_name}-{part:0>2}.sbfres"):
            files.append(p)
        elif part:
            # TODO: figure out why some multipart files start at 00 and others at 01
            return tex_p, files
    
    return tex_p, files

def export_model_by_name(bfres_name: str, main_model: str | None, loader: FSLoader, export_path: str) -> tuple[tuple[str, str | None], str | None, str | None]:
    # -> (cache_key, resolved_main_model, warning_message)
    cache_key = (bfres_name, main_model)

    texture_file, bfres_files = find_bfres(loader, bfres_name)
    texture_bfres = Bfres.from_path(texture_file) if texture_file else None

    if not bfres_files:
        return cache_key, None, f"BFRES not found: {bfres_name}, {main_model}"

    scene = None
    resolved_model = main_model

    for file in bfres_files:
        model_bfres = Bfres.from_path(file)

        if resolved_model is None:
            contents = model_bfres.list_models()
            assert len(contents) == 1
            resolved_model = contents[0]

        scene = model_bfres.decode_model(resolved_model, 0, texture_bfres)
        if scene is not None:
            break
    else:
        return cache_key, None, f"Model not found in bfres: {bfres_files}, {bfres_name}, {resolved_model}"

    if scene.is_empty:
        return cache_key, None, f"Scene empty: {bfres_files}, {bfres_name}, {resolved_model}"

    scene.export(os.path.join(export_path, f"{resolved_model}.glb"))
    return cache_key, resolved_model, None


def export_static_actors_with_models(loader: FSLoader, export_path: str, max_workers: int | None = None) -> None:
    os.makedirs(export_path, exist_ok=True)
    export_models_dir = os.path.join(export_path, "models")
    os.makedirs(export_models_dir, exist_ok=True)

    actors_by_area = parse_static_actors(loader)

    with open(Path(export_path, "props.json"), "w") as f:
        json.dump({i: asdict(j) for i, j in actors_by_area.items()}, f)

    actor_names: set[str] = set()
    for i in actors_by_area.values():
        for j in i.Objs:
            actor_names.add(j.UnitConfigName)

    decompressed = yaz0.decompress(loader.find_exact("content/Actor/ActorInfo.product.sbyml").read_bytes())
    actor_info = ActorInfo.from_bytes(decompressed)
    logger.setLevel(logging.WARNING)

    # Group actors by (bfres, mainModel) so each unique model is only decoded once
    groups: dict[tuple[str, str | None], list] = defaultdict(list)
    for name in actor_names:
        info = actor_info.find_by_name(name)
        if not info:
            logger.warning("No ActorInfo for: %s", name)
            continue
        if not info.bfres:
            continue
        groups[(info.bfres, info.mainModel)].append(info)

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(export_model_by_name, bfres_name, main_model, loader, export_models_dir)
            for (bfres_name, main_model) in groups
        ]
        for future in tqdm(as_completed(futures), total=len(futures)):
            cache_key, resolved_model, warning = future.result()
            if warning:
                logger.warning("%s", warning)
            for info in groups[cache_key]:
                info.mainModel = resolved_model

    with open(Path(export_path, "actor_info.json"), "w") as f:
        json.dump(actor_info.as_clean_dict(), f)