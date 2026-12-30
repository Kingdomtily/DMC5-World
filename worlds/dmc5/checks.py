"""The checks that are not mission clears.

The client works out the same location IDs from the game's own numbers:
  enemy kills    5000 + the number of kills
"""
from typing import NamedTuple, Optional

kill_offset = 5000


class CheckData(NamedTuple):
    code: int
    item: Optional[str]  # the item that normally sits here
    region: str  # "Menu", or the mission clear location whose region this belongs to


# How many enemies you have to defeat for each check. The client has the same list
kill_milestones = (25, 50, 100, 150, 200, 300, 400, 500, 750, 1000)
kill_checks = {f"Defeat {amount} Enemies": CheckData(kill_offset + amount, None, "Menu") for amount in kill_milestones}

extra_checks = {**kill_checks}
