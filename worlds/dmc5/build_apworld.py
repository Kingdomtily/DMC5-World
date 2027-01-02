"""Packs this folder and the mod from the game folder into dmc5.apworld.

python worlds/dmc5/build_apworld.py ["path to Devil May Cry 5"]
"""
import json
import re
import sys
import zipfile
from pathlib import Path

WORLD = Path(__file__).parent
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Devil May Cry 5")
TARGET = WORLD.parent.parent / "output" / "dmc5.apworld"


def build(game: Path, target: Path) -> None:
    mod = {
        "dmc5_ap.lua": game / "reframework/autorun/dmc5_ap.lua",
        "lua-apclientpp.dll": game / "lua-apclientpp.dll",
        "PirataOne-Regular.ttf": game / "reframework/fonts/PirataOne-Regular.ttf",
        "PirataOne-OFL.txt": game / "reframework/fonts/PirataOne-OFL.txt",
    }
    manifest = json.loads((WORLD / "archipelago.json").read_text("utf-8"))
    version = re.search(r'modVersion = "([^"]+)"', mod["dmc5_ap.lua"].read_text("utf-8"))[1]
    if version != manifest["world_version"]:
        sys.exit(f"dmc5_ap.lua is version {version}, but archipelago.json says {manifest['world_version']}.")
    manifest.update(version=7, compatible_version=7)  # of the apworld format

    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as packed:
        for file in sorted(WORLD.rglob("*")):
            name = file.relative_to(WORLD)
            if file.is_file() and "__pycache__" not in name.parts and file.name not in (Path(__file__).name,
                                                                                        "archipelago.json"):
                packed.write(file, f"dmc5/{name.as_posix()}")
        packed.writestr("dmc5/archipelago.json", json.dumps(manifest))
        for name, file in mod.items():
            packed.write(file, f"dmc5/data/{name}")
    print(f"Made {target} (version {version})")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else GAME, TARGET)
