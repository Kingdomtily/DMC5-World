"""Installs the mod and switches between saves. The game always uses win64_save, so switching only renames folders."""
import hashlib
import io
import json
import pkgutil
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, Dict, List, Optional

GAME_ID = "601150"
GAME_EXE = "DevilMayCry5.exe"
STEAM_ID_BASE = 76561197960265728  # Steam ID of account 0

# The version of REFramework the mod was tested with
REFRAMEWORK_URL = ("https://github.com/praydog/REFramework-nightly/releases/download/"
                   "nightly-01086-5bae4701396248a776c1de19f5be9552022295d5/DMC5.zip")
REFRAMEWORK_DLL = "dinput8.dll"
REFRAMEWORK_SHA256 = "de62459cc912900c11c73760b74958646ca30dc85d877e415a8d00e1a82ae9b0"

# File in our data folder -> place in the game folder
MOD_FILES = {
    "lua-apclientpp.dll": "lua-apclientpp.dll",
    "dmc5_ap.lua": "reframework/autorun/dmc5_ap.lua",
    "PirataOne-Regular.ttf": "reframework/fonts/PirataOne-Regular.ttf",
    "PirataOne-OFL.txt": "reframework/fonts/PirataOne-OFL.txt",
}
KEPT = ".before_dmc5_ap"  # added to the name of a file we replace
SETTINGS = "data00-1.bin"  # options and agreements, no progress
MARKER = "dmc5_ap_save.json"  # marks an Archipelago save
LIVE, NORMAL, OLD = "win64_save", "win64_save_normal", "win64_save_archipelago"


class SetupError(Exception):
    """A problem the launcher shows to the player"""


def read_json(file: Path) -> dict:
    try:
        return json.loads(file.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def write_json(file: Path, data: dict) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data, indent=4), "utf-8")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_name(text: str) -> str:
    """dmc5_ap.lua names its files the same way"""
    return re.sub(rb"[^A-Za-z0-9_-]", b"_", text.encode("utf-8")).decode("ascii")


# Finding the game

def registry_value(key: str, name: str):
    if sys.platform != "win32":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as opened:
            return winreg.QueryValueEx(opened, name)[0]
    except OSError:
        return None


def find_steam() -> Path:
    for folder in (registry_value(r"Software\Valve\Steam", "SteamPath"), r"C:\Program Files (x86)\Steam"):
        if folder and (Path(folder) / "steamapps").is_dir():
            return Path(folder)
    raise SetupError("Couldn't find Steam on this computer.")


def find_game(steam: Path) -> Path:
    libraries = [steam]
    library_file = steam / "steamapps" / "libraryfolders.vdf"
    if library_file.exists():
        for path in re.findall(r'"path"\s+"([^"]+)"', library_file.read_text("utf-8", "replace")):
            libraries.append(Path(path.replace("\\\\", "\\")))
    for library in libraries:
        game = library / "steamapps" / "common" / "Devil May Cry 5"
        if (game / GAME_EXE).exists():
            return game
    raise SetupError("Couldn't find Devil May Cry 5 in your Steam libraries.")


def current_account(steam: Path) -> Optional[str]:
    """The Steam account that was used last"""
    active = registry_value(r"Software\Valve\Steam\ActiveProcess", "ActiveUser")
    if active:
        return str(active)
    users = steam / "config" / "loginusers.vdf"
    if users.exists():
        for steam_id, info in re.findall(r'"(\d{17})"\s*\{([^}]*)\}', users.read_text("utf-8", "replace")):
            if re.search(r'"MostRecent"\s+"1"', info, re.IGNORECASE):
                return str(int(steam_id) - STEAM_ID_BASE)
    return None


def find_saves(steam: Path) -> Path:
    found = [folder for folder in steam.glob(f"userdata/*/{GAME_ID}/remote")
             if (folder / LIVE).is_dir() or (folder / NORMAL).is_dir()]
    if len(found) > 1:
        account = current_account(steam)
        found = [folder for folder in found if folder.parent.parent.name == account]
    if len(found) != 1:
        raise SetupError("Couldn't find your DMC5 save. Start the game normally once, go to the main menu, close it "
                         "and try again.")
    return found[0]


def is_game_running() -> bool:
    if sys.platform != "win32":
        return False
    result = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/NH"], capture_output=True, text=True,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode != 0:
        raise SetupError("Couldn't check whether DMC5 is running, so nothing was changed.")
    return GAME_EXE.lower() in result.stdout.lower()


def download_reframework() -> bytes:
    import certifi
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urllib.request.urlopen(REFRAMEWORK_URL, context=context, timeout=60) as response:
            packed = response.read()
        return zipfile.ZipFile(io.BytesIO(packed)).read(REFRAMEWORK_DLL)
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise SetupError(f"Couldn't download REFramework from GitHub: {error}") from error


class ModSetup:
    def __init__(self, steam: Path, backups: Path, version: str,
                 data: Optional[Callable[[str], bytes]] = None,
                 download: Callable[[], bytes] = download_reframework,
                 running: Callable[[], bool] = is_game_running):
        self.game = find_game(steam)
        self.steam = steam
        self.backups = backups
        self.version = version
        self.data = data or self.packed_file
        self.download = download
        self.running = running
        self.state = self.game / "reframework" / "data" / "dmc5_ap"  # shared with dmc5_ap.lua
        self.record_file = self.state / "installed.json"

    @staticmethod
    def packed_file(name: str) -> bytes:
        try:
            return pkgutil.get_data(__package__, f"data/{name}")
        except OSError as error:
            raise SetupError(f"{name} is missing from dmc5.apworld. If you run from source, use build_apworld.py "
                             f"first.") from error

    def check_closed(self) -> None:
        if self.running():
            raise SetupError("Close Devil May Cry 5 first.")

    # The mod

    def installed_version(self) -> Optional[str]:
        """None if the mod or one of its files is missing"""
        record = read_json(self.record_file)
        files = record.get("files", {})
        if not files or not all((self.game / name).exists() for name in files):
            return None
        return record.get("version")

    def other_reframework(self) -> bool:
        """Is there a dinput8.dll that isn't our version of REFramework?"""
        dll = self.game / REFRAMEWORK_DLL
        return dll.exists() and sha256(dll.read_bytes()) != REFRAMEWORK_SHA256

    def install(self, replace_reframework: bool = False) -> None:
        self.check_closed()
        if self.other_reframework() and not replace_reframework:
            raise SetupError("Another version of REFramework is installed.")

        # Get every file before changing anything
        files: Dict[str, bytes] = {target: self.data(name) for name, target in MOD_FILES.items()}
        dll = self.game / REFRAMEWORK_DLL
        if dll.exists() and not self.other_reframework():
            files[REFRAMEWORK_DLL] = dll.read_bytes()
        else:
            files[REFRAMEWORK_DLL] = self.download()
            if sha256(files[REFRAMEWORK_DLL]) != REFRAMEWORK_SHA256:
                raise SetupError("The REFramework download isn't the file we expected, so nothing was installed.")

        record = read_json(self.record_file)
        ours: Dict[str, str] = record.get("files", {})
        for name, content in files.items():
            target = self.game / name
            if target.exists():
                current = sha256(target.read_bytes())
                if current == sha256(content):
                    ours.setdefault(name, "")  # not ours, so uninstalling leaves it
                    continue
                if current != ours.get(name):
                    self.keep(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            ours[name] = sha256(content)
            write_json(self.record_file, {"version": record.get("version"), "files": ours})

        self.close_menu()
        write_json(self.record_file, {"version": self.version, "files": ours})

    def close_menu(self) -> None:
        """Start the game with REFramework's menu closed"""
        config = self.game / "re2_fw_config.txt"
        lines = config.read_text("utf-8").splitlines() if config.exists() else []
        if "REFrameworkConfig_RememberMenuState=true" in lines:
            return  # then it opens the way the player left it
        names = ("REFrameworkConfig_MenuOpen=", "REFrameworkConfig_RememberMenuState=")
        lines = [line for line in lines if not line.startswith(names)]
        config.write_text("\n".join(lines + [names[0] + "false", names[1] + "true"]) + "\n", "utf-8")

    @staticmethod
    def keep(file: Path) -> None:
        """Rename a file that isn't ours"""
        kept = file.with_name(file.name + KEPT)
        number = 2
        while kept.exists():
            kept = file.with_name(f"{file.name}{KEPT}{number}")
            number += 1
        file.rename(kept)

    def uninstall(self) -> None:
        """Remove the mod and restore the files it replaced. Archipelago saves stay."""
        self.check_closed()
        if any(self.steam.glob(f"userdata/*/{GAME_ID}/remote/{NORMAL}")):
            self.use_normal()
        for name, installed in read_json(self.record_file).get("files", {}).items():
            target = self.game / name
            if installed and target.exists() and sha256(target.read_bytes()) == installed:
                target.unlink()
                kept = target.with_name(target.name + KEPT)
                if kept.exists():
                    kept.rename(target)
        self.record_file.unlink(missing_ok=True)

    # The saves

    def active_save(self, saves: Path) -> Optional[str]:
        """Where the Archipelago save in use belongs, or None for the normal save"""
        name = read_json(saves / LIVE / MARKER).get("folder")
        if (saves / NORMAL).exists():
            return name or OLD  # made before the launcher
        if name:
            raise SetupError(f"An Archipelago save is in use, but your normal save isn't at {saves / NORMAL}. "
                             f"Nothing was changed. There may be a copy in {self.backups}.")
        return None

    def back_up(self, save: Path) -> None:
        """Copy the normal save, unless the newest backup is the same"""
        def contents(folder: Path) -> Dict[str, str]:
            return {file.relative_to(folder).as_posix(): sha256(file.read_bytes())
                    for file in folder.rglob("*") if file.is_file()}

        older: List[Path] = sorted(self.backups.glob("20*")) if self.backups.exists() else []
        if older and contents(older[-1]) == contents(save):
            return
        target = self.backups / time.strftime("%Y-%m-%d %H-%M-%S")
        partial = self.backups / f"unfinished {target.name}"
        shutil.copytree(save, partial)
        if contents(partial) != contents(save):
            raise SetupError("The backup of your normal save doesn't match it, so nothing was changed.")
        partial.rename(target)

    def tell_mod(self, use: str, controls_copied: Optional[bool] = None) -> None:
        info = read_json(self.state / "save.json")
        info["use"] = use
        if controls_copied is not None:
            info["controlsCopied"] = controls_copied
        write_json(self.state / "save.json", info)

    def put_away(self, saves: Path, active: str) -> None:
        """Move the Archipelago save out of win64_save"""
        marker = read_json(saves / LIVE / MARKER)
        marker["controlsCopied"] = read_json(self.state / "save.json").get("controlsCopied", False)
        marker["folder"] = active
        if (saves / active).exists():
            raise SetupError(f"{saves / active} already exists, so nothing was changed.")
        write_json(saves / LIVE / MARKER, marker)
        (saves / LIVE).rename(saves / active)

    def use_normal(self) -> None:
        self.check_closed()
        saves = find_saves(self.steam)
        if (saves / LIVE).exists():
            active = self.active_save(saves)
            if active is not None:
                self.put_away(saves, active)
        if not (saves / LIVE).exists():
            (saves / NORMAL).rename(saves / LIVE)
        self.tell_mod("normal")

    def use_archipelago(self, seed: str, slot: str) -> bool:
        """Switch to the save of this seed. Returns True if it's new."""
        self.check_closed()
        saves = find_saves(self.steam)
        seed_name = f"{safe_name(seed)}_{safe_name(slot)}"
        wanted = f"win64_save_ap_{seed_name}"
        if (saves / LIVE).exists():
            active = self.active_save(saves)
            if active == wanted:
                self.tell_mod("archipelago")
                return False
            if active is None:
                if not any((saves / LIVE).glob("*.bin")):
                    raise SetupError("Your normal save is empty. Start the game normally once, go to the main menu, "
                                     "close it and try again.")
                self.back_up(saves / LIVE)
                (saves / LIVE).rename(saves / NORMAL)
            else:
                self.put_away(saves, active)

        if (saves / wanted).exists():
            (saves / wanted).rename(saves / LIVE)
            self.tell_mod("archipelago", read_json(saves / LIVE / MARKER).get("controlsCopied", False))
            return False

        (saves / wanted).mkdir()
        write_json(saves / wanted / MARKER, {"folder": wanted, "seed": seed, "slot": slot})
        settings = saves / NORMAL / SETTINGS
        if settings.exists():
            shutil.copy2(settings, saves / wanted / SETTINGS)
        state_file = self.state / f"{safe_name(seed)}_{safe_name(slot)}.json"
        if state_file.exists():
            # The new save has no orbs yet, so give them again
            state = read_json(state_file)
            state["consumed"] = 0
            write_json(state_file, state)
        (saves / wanted).rename(saves / LIVE)
        self.tell_mod("archipelago", False)
        return True

    def has_controls(self) -> bool:
        """The mod copies them in the main menu of the normal save"""
        return (self.state / "controls.json").exists()

    def set_connection(self, entered: str, server: str, slot: str, password: str, seed: str) -> None:
        write_json(self.state / "settings.json",
                   {"entered": entered, "server": server, "slot": slot, "password": password, "seed": seed})

    def last_connection(self) -> dict:
        return read_json(self.state / "settings.json")
