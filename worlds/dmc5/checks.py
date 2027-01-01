"""The checks that are not mission clears.

The client works out the same location IDs from the game's own numbers:
  enemy kills    5000 + the number of kills
  ability        1000 + the game's skill number (app.menu.Skill)
  Dante weapon   the item ID of the weapon + 1000
  fragment       3000 (blue) or 4000 (purple) + 10 * mission + 1, 2, 3...
  shop orb       3900 (blue) or 4900 (purple) + 1, 2, 3...
  secret mission 6100 + 1, 2, 3...
  boss           6200 + 10 * mission + 1, 2, 3...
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
not_sold = {items.nero_devil_trigger, items.nero_devil_bringer}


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

# The missions that have a secret mission in them, in order: secret mission 1 is in M2
secret_missions = {
    2: locations.chapter2, 3: locations.chapter3, 4: locations.chapter4, 5: locations.chapter5,
    8: locations.chapter8, 9: locations.chapter9, 10: locations.chapter10, 11: locations.chapter11,
    12: locations.chapter12, 14: locations.chapter14, 15: locations.chapter15, 16: locations.chapter16,
}
# M12: stay in the air for 15 seconds. M16: get a lot of red orbs from one enemy
secret_weapons = {12: items.cavaliere, 16: items.dr_faust}
secret_checks = {f"{clear} - Secret Mission {number}": CheckData(6100 + number, None, clear, None, secret_weapons.get(mission))
                 for number, (mission, clear) in enumerate(secret_missions.items(), 1)}

# Mission number -> (clear location, its bosses). The final Vergil fight in M20 is the goal, so it isn't here.
bosses = {
    1: (locations.chapter1, ["Qliphoth Roots"]), 2: (locations.chapter2, ["Goliath"]),
    3: (locations.chapter3, ["Artemis"]), 4: (locations.chapter4, ["Nidhogg"]),
    5: (locations.chapter5, ["Elder Geryon Knight"]), 6: (locations.chapter6, ["Gilgamesh"]),
    8: (locations.chapter8, ["Urizen"]), 10: (locations.chapter10, ["Urizen"]),
    11: (locations.chapter11, ["Cavaliere Angelo"]), 12: (locations.chapter12, ["Urizen"]),
    14: (locations.chapter14, ["Goliath", "Cavaliere Angelo", "Artemis"]), 15: (locations.chapter15, ["Malphas"]),
    16: (locations.chapter16, ["King Cerberus"]), 17: (locations.chapter17, ["Urizen"]),
    18: (locations.chapter18, ["Shadow, Griffon and Nightmare"]), 19: (locations.chapter19, ["Vergil"]),
}
boss_checks = {f"{clear} - Defeat {boss}": CheckData(6200 + mission * 10 + number, None, clear)
               for mission, (clear, names) in bosses.items() for number, boss in enumerate(names, 1)}

# Mission number -> (clear location, its bosses). The last Vergil fight, in M20, is the goal, so it isn't here.
bosses = {
    1: (locations.chapter1, ["Qliphoth Roots"]), 2: (locations.chapter2, ["Goliath"]),
    3: (locations.chapter3, ["Artemis"]), 4: (locations.chapter4, ["Nidhogg"]),
    5: (locations.chapter5, ["Elder Geryon Knight"]), 6: (locations.chapter6, ["Gilgamesh"]),
    8: (locations.chapter8, ["Urizen"]), 10: (locations.chapter10, ["Urizen"]),
    11: (locations.chapter11, ["Cavaliere Angelo"]), 12: (locations.chapter12, ["Urizen"]),
    14: (locations.chapter14, ["Goliath", "Cavaliere Angelo", "Artemis"]), 15: (locations.chapter15, ["Malphas"]),
    16: (locations.chapter16, ["King Cerberus"]), 17: (locations.chapter17, ["Urizen"]),
    18: (locations.chapter18, ["Shadow, Griffon and Nightmare"]), 19: (locations.chapter19, ["Vergil"]),
}
boss_checks = {f"{clear} - Defeat {boss}": CheckData(6200 + mission * 10 + number, None, clear)
               for mission, (clear, names) in bosses.items() for number, boss in enumerate(names, 1)}

# Mission number -> (clear location, blue fragments, purple fragments). Secret mission rewards are counted.
fragments = {
    1: (locations.chapter1, 1, 0), 2: (locations.chapter2, 3, 0), 3: (locations.chapter3, 3, 0),
    4: (locations.chapter4, 3, 1), 5: (locations.chapter5, 2, 1), 8: (locations.chapter8, 3, 0),
    9: (locations.chapter9, 3, 1), 10: (locations.chapter10, 2, 1), 11: (locations.chapter11, 2, 1),
    12: (locations.chapter12, 2, 1), 14: (locations.chapter14, 2, 1), 15: (locations.chapter15, 3, 0),
    16: (locations.chapter16, 2, 1), 18: (locations.chapter18, 1, 0),
}
shop_blue_orbs = 6
shop_purple_orbs = 5


def _orb_checks() -> dict[str, CheckData]:
    checks = {}
    for mission, (clear, blue, purple) in fragments.items():
        for colour, base, amount in (("Blue", 3000, blue), ("Purple", 4000, purple)):
            for number in range(1, amount + 1):
                # The last blue one is the reward of the secret mission
                weapon = secret_weapons.get(mission) if colour == "Blue" and number == amount else None
                checks[f"{clear} - {colour} Orb Fragment {number}"] = CheckData(
                    base + mission * 10 + number, None, clear, None, weapon)
    for number in range(1, shop_blue_orbs + 1):
        checks[f"Shop: Blue Orb {number}"] = CheckData(3900 + number, None, "Menu")
    for number in range(1, shop_purple_orbs + 1):
        checks[f"Shop: Purple Orb {number}"] = CheckData(4900 + number, None, "Menu")
    return checks


orb_checks = _orb_checks()
# Fragments stay fragments: four received ones work as one orb
orb_items = {
    items.blue_orb: shop_blue_orbs,
    items.purple_orb: shop_purple_orbs,
    items.blue_orb_shard: sum(blue for _, blue, _ in fragments.values()),
    items.purple_orb_shard: sum(purple for _, _, purple in fragments.values()),
}


def can_hold_payment(check: CheckData) -> bool:
    """M20 should never have to wait for a payment behind a very long grind."""
    if check.item in ex_provocations:
        return False
    return not kill_offset + 300 < check.code <= kill_offset + 1000


extra_checks = {**kill_checks, **ability_checks, **weapon_checks, **orb_checks, **secret_checks, **boss_checks}
