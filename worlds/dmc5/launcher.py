"""The "DMC5 Client" window in the Archipelago Launcher"""
import asyncio
import logging
import os
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Callable

from .mod_setup import GAME_ID, ModSetup, SetupError, find_steam, read_json, write_json
from .room import ask_room, parse_link

logger = logging.getLogger("DMC5 Client")

CLOUD_TEXT = ("Each seed gets its own save, and your normal save is kept next to it. Steam Cloud can mix them up, so "
              "turn it off for this game first:\n\n"
              "Steam > right-click Devil May Cry 5 > Properties > General > Steam Cloud")
REFRAMEWORK_TEXT = ("You already have another version of REFramework, or another mod that uses dinput8.dll. This mod "
                    "needs its own version.\n\nYour file is kept, and Uninstall puts it back. Other mods may not work "
                    "until then.")


def start_game() -> None:
    link = f"steam://rungameid/{GAME_ID}"
    if sys.platform == "win32":
        os.startfile(link)
    else:
        webbrowser.open(link)


def make_app(setup: ModSetup, version: str, link: str = "", start: Callable[[], None] = start_game):
    from kvui import (ButtonsPrompt, Clock, MDBoxLayout, MDButton, MDButtonText, MDLabel, MDTextField, ThemedApp,
                      Window)
    from kivymd.uix.textfield import MDTextFieldHintText

    class DMC5Launcher(ThemedApp):
        title = f"DMC5 Client {version}"

        def build(self):
            self.set_colors()
            last = setup.last_connection()
            server = last.get("entered", last.get("server", ""))
            slot, password = last.get("slot", ""), last.get("password", "")
            problem = ""
            if link:
                try:
                    server, slot, password = parse_link(link)
                except SetupError as error:
                    problem = str(error)
            self.prompt = None

            root = MDBoxLayout(orientation="vertical", padding="20dp", spacing="14dp",
                               md_bg_color=self.theme_cls.backgroundColor)
            self.fields = {}
            for name, text, secret in (("Server (room page link, or localhost)", server, False),
                                       ("Slot name", slot, False), ("Password (usually empty)", password, True)):
                field = MDTextField(MDTextFieldHintText(text=name), text=text, mode="outlined", password=secret,
                                    multiline=False, write_tab=False)
                self.fields[name.split()[0]] = field
                root.add_widget(field)

            self.buttons = []
            self.play_button = self.add_button(root, "Play", self.play, "filled")
            row = MDBoxLayout(spacing="10dp", size_hint_y=None, height="44dp")
            self.install_button = self.add_button(row, "Install the mod", self.install, "tonal")
            self.add_button(row, "Back to normal save", self.normal, "tonal")
            self.add_button(row, "Uninstall", self.uninstall, "outlined")
            root.add_widget(row)

            self.status = MDLabel(text=problem, valign="top", halign="left")
            self.status.bind(size=lambda label, size: setattr(label, "text_size", size))
            root.add_widget(self.status)
            self.refresh()
            if not problem:
                self.show_state()
            return root

        def add_button(self, parent, text, action, style):
            label = MDButtonText(text=text, pos_hint={"center_x": 0.5, "center_y": 0.5})
            button = MDButton(label, style=style, theme_width="Custom", size_hint_x=1,
                              on_release=lambda *_: action())
            button.label = label
            self.buttons.append(button)
            parent.add_widget(button)
            return button

        def refresh(self):
            installed = setup.installed_version()
            self.install_button.label.text = ("Install the mod" if installed is None else
                                              "Reinstall the mod" if installed == version else "Update the mod")

        def show_state(self):
            if setup.installed_version() is None:
                self.say("The mod isn't installed yet. Play installs it for you.")
            elif not setup.has_controls():
                self.say("Changed your controls in DMC5? To bring them along, start the game from Steam once with your "
                         "normal save, go to the main menu and close it. Then press Play here.")
            else:
                self.say("Ready.")

        def say(self, text: str):
            self.status.text = text

        def work(self, text: str, job: Callable[[], str]):
            """Run a job in the background and show what it returns"""
            self.say(text)
            for button in self.buttons:
                button.disabled = True

            def run_job():
                try:
                    result = job()
                except SetupError as error:
                    result = str(error)
                except PermissionError as error:
                    logger.exception(error)
                    result = (f"Windows didn't allow a change to {error.filename}. Close the game and any window that "
                              f"has this folder open, and try again.")
                except Exception as error:
                    logger.exception(error)
                    result = f"Something went wrong: {type(error).__name__}: {error}"
                Clock.schedule_once(lambda _: done(result))

            def done(result: str):
                for button in self.buttons:
                    button.disabled = False
                self.refresh()
                self.say(result)

            threading.Thread(target=run_job, daemon=True).start()

        def ask(self, title: str, text: str, yes: str, action: Callable[[], None]):
            def answer(pressed: str):
                self.prompt.dismiss()
                self.prompt = None
                if pressed == yes:
                    action()
            self.prompt = ButtonsPrompt(title, text, answer, yes, "Cancel")
            self.prompt.open()

        def with_reframework(self, action: Callable[[bool], None]):
            """Ask before replacing another REFramework"""
            if setup.other_reframework():
                self.ask("Replace REFramework?", REFRAMEWORK_TEXT, "Replace it", lambda: action(True))
            else:
                action(False)

        def install(self):
            def job(replace: bool) -> str:
                setup.install(replace)
                return "The mod is installed. Fill in your room above and press Play."
            self.with_reframework(lambda replace: self.work("Installing...", lambda: job(replace)))

        def play(self):
            choices = setup.state / "launcher.json"
            if not read_json(choices).get("cloudOff"):
                def confirmed():
                    write_json(choices, {"cloudOff": True})
                    self.play()
                self.ask("Turn off Steam Cloud", CLOUD_TEXT, "I turned it off", confirmed)
                return
            server, slot, password = (self.fields[name].text.strip() for name in ("Server", "Slot", "Password"))
            if not server or not slot:
                self.say("Paste the link of your room page into Server, or type localhost, and fill in your slot name.")
                return
            def job(install: bool, replace: bool) -> str:
                setup.check_closed()
                room = asyncio.run(ask_room(server, slot, password))
                if install:
                    setup.install(replace)
                new = setup.use_archipelago(room.seed, slot)
                setup.set_connection(server, room.server, slot, password, room.seed)
                start()
                text = ("Starting DMC5 with a new save for this seed." if new else
                        "Starting DMC5 with the save of this seed.")
                text += " It connects at the title screen."
                if room.mod_version.split(".")[:2] != version.split(".")[:2]:
                    text += (f"\n\nThis seed was made with version {room.mod_version or 'unknown'} of dmc5.apworld and "
                             f"you have {version}. Some checks may not work.")
                return text + "\n\nWhen you're done, close the game and press Back to normal save."

            if setup.installed_version() != version:
                self.with_reframework(lambda replace: self.work(
                    "Installing the mod, then starting the game...", lambda: job(True, replace)))
            else:
                self.work("Checking the room...", lambda: job(False, False))

        def normal(self):
            def job() -> str:
                setup.use_normal()
                return "Your normal save is back. Press Play to continue with Archipelago."
            self.work("Switching saves...", job)

        def uninstall(self):
            def job() -> str:
                setup.uninstall()
                return "The mod is removed and your normal save is back. Your Archipelago saves are still there."
            self.ask("Uninstall the mod?", "This removes the mod and puts your normal save back. Your Archipelago "
                                           "saves are kept.", "Uninstall", lambda: self.work("Uninstalling...", job))

    Window.size = (720, 560)
    return DMC5Launcher()


def run(*args: str) -> None:
    import Utils
    from . import DMC5World

    Utils.init_logging("DMC5 Client")
    version = DMC5World.world_version.as_simple_string()
    link = next((arg for arg in args if arg.startswith("archipelago://")), "")
    try:
        setup = ModSetup(find_steam(), Path(Utils.user_path("DMC5 save backups")), version)
    except SetupError as error:
        Utils.messagebox("DMC5 Client", str(error), error=True)
        return
    make_app(setup, version, link).run()
