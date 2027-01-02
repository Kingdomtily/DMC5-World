"""Checks the room before the game starts."""
import asyncio
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import NamedTuple, Tuple

from .mod_setup import SetupError

GAME = "Devil May Cry 5"
DEFAULT_PORT = "38281"
ROOM_LINK = re.compile(r"(?:(https?)://)?([^/\s]+)/room/([\w-]+)")
PORT_NEEDED = ("archipelago.gg runs many rooms at once, so its name alone isn't enough. Paste the link of your room "
               "page into Server, like archipelago.gg/room/..., or add the port the page shows.")
REFUSED = {
    "InvalidSlot": "There is no player with that slot name in this room. Check the spelling and the capitals.",
    "InvalidPassword": "The password is wrong.",
    "IncompatibleVersion": "The server needs a newer Archipelago version.",
}


class Room(NamedTuple):
    seed: str
    mod_version: str  # "" for a seed made before 0.1.0
    server: str  # with its port


def parse_link(link: str) -> Tuple[str, str, str]:
    """archipelago://slot:password@host:port from a room page, to (server, slot, password)"""
    url = urllib.parse.urlparse(link)
    if url.scheme != "archipelago" or not url.hostname:
        raise SetupError(f"This isn't an Archipelago link: {link}")
    password = urllib.parse.unquote(url.password or "")
    server = url.hostname + (f":{url.port}" if url.port else "")
    return server, urllib.parse.unquote(url.username or ""), "" if password == "None" else password


def find_server(link: "re.Match") -> str:
    """The current address of the room with this page"""
    from CommonClient import get_ssl_context

    scheme, site, room = link[1] or "https", link[2], link[3]

    def get(path: str) -> bytes:
        request = urllib.request.Request(f"{scheme}://{site}/{path}", headers={"User-Agent": "DMC5-Client"})
        context = get_ssl_context() if scheme == "https" else None
        with urllib.request.urlopen(request, timeout=10, context=context) as answer:
            return answer.read()

    try:
        get(f"room/{room}")  # wakes a sleeping room
        port = json.loads(get(f"api/room_status/{room}"))["last_port"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise SetupError("There is no room at that link. Check that you copied all of it.")
        raise SetupError(f"{site} didn't tell where the room is (error {error.code}). Use the port from the room page "
                         f"instead, like {site}:12345.")
    if not port or port < 0:
        raise OSError("the room is still starting")
    return f"{site.split(':')[0]}:{port}"


async def ask_room(server: str, slot: str, password: str) -> Room:
    """Ask the room behind an address or a room page link"""
    link = ROOM_LINK.match(server)
    if not link:
        if server.rstrip("/").lower() in ("archipelago.gg", "archipelago.gg:", f"archipelago.gg:{DEFAULT_PORT}"):
            raise SetupError(PORT_NEEDED)
        try:
            return await ask_server(server, slot, password)
        except ConnectionError as error:
            raise SetupError(str(error))

    for wait in (3, 5, 7, 0):  # a room that was asleep needs some seconds
        try:
            return await ask_server(await asyncio.to_thread(find_server, link), slot, password)
        except (OSError, ValueError) as error:
            problem = error
        if wait:
            await asyncio.sleep(wait)
    raise SetupError(f"Couldn't reach the room. Open its page in your browser and try again. ({problem})")


async def ask_server(server: str, slot: str, password: str) -> Room:
    import websockets
    from CommonClient import get_ssl_context
    from Utils import version_tuple

    address = server.strip()
    if "://" in address:
        addresses = [address]
    else:
        address = address.rstrip(":")
        if ":" not in address:
            address += f":{DEFAULT_PORT}"
        addresses = [f"ws://{address}", f"wss://{address}"]
        if address.startswith("archipelago.gg"):
            addresses.reverse()

    async def ask(uri: str) -> Room:
        async with websockets.connect(uri, ssl=get_ssl_context() if uri.startswith("wss://") else None,
                                      max_size=16 * 1024 * 1024) as socket:
            seed = None
            async for data in socket:
                for message in json.loads(data):
                    if message["cmd"] == "RoomInfo":
                        seed = message["seed_name"]
                        await socket.send(json.dumps([{
                            "cmd": "Connect", "game": "", "name": slot, "password": password, "uuid": str(uuid.uuid4()),
                            "version": {"major": version_tuple.major, "minor": version_tuple.minor,
                                        "build": version_tuple.build, "class": "Version"},
                            "tags": ["TextOnly", "NoText"], "items_handling": 0, "slot_data": True,
                        }]))
                    elif message["cmd"] == "ConnectionRefused":
                        errors = message.get("errors") or ["unknown reason"]
                        raise SetupError(" ".join(REFUSED.get(error, f"The server said no: {error}.")
                                                  for error in errors))
                    elif message["cmd"] == "Connected":
                        game = message["slot_info"][str(message["slot"])]["game"]
                        if game != GAME:
                            raise SetupError(f"{slot} plays {game} in this room, not {GAME}.")
                        return Room(seed, message.get("slot_data", {}).get("mod_version", ""), address)
        raise SetupError("The server closed the connection.")

    problem = None
    for uri in addresses:
        try:
            return await asyncio.wait_for(ask(uri), 15)
        except (OSError, ValueError, asyncio.TimeoutError, websockets.WebSocketException) as error:
            problem = error
    raise ConnectionError(f"Couldn't reach {server}. Is the room open, and is the port right? "
                     f"({type(problem).__name__}: {problem})")
