from oead import yaz0, Sarc, aamp
from pathlib import Path


class ActorPack:
    def __init__(self, name: str, game_path: str):
        self.name = name
        sarc = Sarc(yaz0.decompress(Path(game_path, f"/content/Actor/Pack/{name}.sbactorpack").read_bytes()))
        mlist_aamp = sarc.get_file(f"Actor/ModelList/{name}.bmodellist").data
        self.model_list = aamp.ParameterIO.from_binary(mlist_aamp)

    def get_models(self) -> list[tuple[str, str]]:
        print(self.model_list.to_text())
        raise NotImplementedError