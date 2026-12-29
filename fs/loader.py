from pathlib import Path

class FSLoader:
    def __init__(self, game_path, update_path, dlc_path):
        self.game_path = Path(game_path)
        self.update_path = Path(update_path)
        self.dlc_path = Path(dlc_path)

    def find_exact(self, name: str | Path) -> Path | None:
        if (p := self.update_path / name).exists():
            return p

        if (p := self.game_path / name).exists():
            return p

        if (p := self.dlc_path / name).exists():
            return p

        return None