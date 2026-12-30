"""The checks that are not mission clears.

The client works out the same location IDs from the game's own numbers:
  enemy kills    5000 + the number of kills
  Dante weapon   the item ID of the weapon + 1000
"""
from typing import NamedTuple, Optional

from .names import items, locations

weapon_offset = 1000
kill_offset = 5000


class CheckData(NamedTuple):
    code: int
    item: Optional[str]  # the item that normally sits here
    region: str  # "Menu", or the mission clear location whose region this belongs to


# How many enemies you have to defeat for each check. The client has the same list
kill_milestones = (25, 50, 100, 150, 200, 300, 400, 500, 750, 1000)
kill_checks = {f"Defeat {amount} Enemies": CheckData(kill_offset + amount, None, "Menu") for amount in kill_milestones}

# Weapon item -> the mission whose clear earns it. Balrog and Coyote are starting weapons, so they aren't here.
weapon_missions = {
    items.devil_sword_sparda: (locations.chapter10, 1001),
    items.kalina_ann: (locations.chapter10, 1007),
    items.cavaliere: (locations.chapter11, 1004),
    items.devil_sword_dante: (locations.chapter12, 1002),
    items.dr_faust: (locations.chapter12, 1009),
    items.cerberus: (locations.chapter16, 1005),
    items.w_kalina_ann: (locations.chapter17, 1008),
}
weapon_checks = {f"{mission} - {weapon}": CheckData(code + weapon_offset, weapon, mission)
                 for weapon, (mission, code) in weapon_missions.items()}

extra_checks = {**kill_checks, **weapon_checks}
