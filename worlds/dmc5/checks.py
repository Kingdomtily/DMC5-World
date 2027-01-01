"""The checks that are not mission clears.

The client works out the same location IDs from the game's own numbers:
  enemy kills    5000 + the number of kills
  ability        1000 + the game's skill number (app.menu.Skill)
  Dante weapon   the item ID of the weapon + 1000
"""
from typing import Callable, NamedTuple, Optional

from BaseClasses import CollectionState

from .items import dante_upgrades, nero_upgrades, v_upgrades
from .names import items, locations
from .rules import can_access_dante, can_access_nero, can_access_v

Access = Callable[[CollectionState, int], bool]

ability_base = 1000
weapon_offset = 1000
kill_offset = 5000


class CheckData(NamedTuple):
    code: int
    item: Optional[str]  # the item that normally sits here
    region: str  # "Menu", or the mission clear location whose region this belongs to
    access: Optional[Access] = None  # which character has to be playable
    weapon: Optional[str] = None  # the Dante weapon it needs


# How many enemies you have to defeat for each check. The client has the same list
kill_milestones = (25, 50, 100, 150, 200, 300, 400, 500, 750, 1000)
kill_checks = {f"Defeat {amount} Enemies": CheckData(kill_offset + amount, None, "Menu") for amount in kill_milestones}

# Abilities that the shop only sells once Dante has the weapon
weapon_needed = {
    items.dante_swords_formation: items.devil_sword_dante,
    items.dante_cross_line: items.cavaliere,
    items.dante_idling: items.cavaliere,
    items.dante_slipstream: items.cavaliere,
    items.dante_highside: items.cavaliere,
    items.dante_braking: items.cavaliere,
    items.dante_revolver: items.cerberus,
    items.dante_crystal: items.cerberus,
    items.dante_ice_age: items.cerberus,
    items.dante_long_revolver: items.cerberus,
    items.dante_thunder_clap: items.cerberus,
    items.dante_high_explosive: items.kalina_ann,
    items.dante_w_high_explosive: items.w_kalina_ann,
    items.dante_hat_trick: items.dr_faust,
    items.dante_man_in_the_red: items.dr_faust,
    items.dante_faust: items.dr_faust,
    items.dante_sin_stinger: items.devil_sword_dante,
    items.dante_sin_inferno: items.devil_sword_dante,
    items.dante_demolition: items.devil_sword_dante,
    items.dante_the_luce: items.devil_sword_dante,
    items.dante_quadruple_s: items.devil_sword_dante,
}

ex_provocations = {items.nero_ex_provocation, items.dante_ex_provocation, items.v_ex_provocation}
# Story abilities that are never sold
not_sold = {items.nero_devil_trigger}


def _ability_checks() -> dict[str, CheckData]:
    checks = {}
    for table, access in ((nero_upgrades, can_access_nero), (dante_upgrades, can_access_dante),
                          (v_upgrades, can_access_v)):
        for item, data in table.items():
            if item in not_sold:
                continue
            base_name = item.removeprefix("Progressive ")
            for level in range(data.count):
                name = f"Shop: {base_name}" if data.count == 1 else f"Shop: {base_name} #{level + 1}"
                checks[name] = CheckData(ability_base + data.code + level, item, "Menu", access, weapon_needed.get(item))
    return checks


ability_checks = _ability_checks()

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

extra_checks = {**kill_checks, **ability_checks, **weapon_checks}
