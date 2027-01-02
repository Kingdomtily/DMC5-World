from typing import TYPE_CHECKING
from .names import locations, items
from worlds.generic.Rules import add_rule, set_rule

if TYPE_CHECKING:
    from BaseClasses import CollectionState
    from . import DMC5World


def can_access_nero(state: "CollectionState", player: int):
    return state.has_any([locations.prologue, locations.chapter1, locations.chapter2, locations.chapter3,
                          locations.chapter6, items.chapter7, locations.chapter8, items.chapter13, locations.chapter15],
                         player)


def can_access_v(state: "CollectionState", player: int):
    return state.has_any([locations.chapter4, locations.chapter5, items.chapter7, locations.chapter9,
                          items.chapter13, locations.chapter14], player)


def can_access_dante(state: "CollectionState", player: int):
    return state.has_any([locations.chapter10, locations.chapter11, locations.chapter12,
                          items.chapter13, locations.chapter16, locations.chapter17, locations.chapter18,
                          locations.chapter19], player)


def set_extra_rules(world: "DMC5World"):
    from .checks import can_hold_payment  # checks.py imports this file
    player = world.player
    for name, check in world.get_enabled_checks().items():
        location = world.get_location(name)
        weapon = check.weapon if world.options.dante_weapon_checks else None
        if check.access:
            add_rule(location, lambda state, access=check.access: access(state, player))
        if weapon:
            add_rule(location, lambda state, weapon=weapon: state.has(weapon, player))
        if check.region == "Menu":
            # No progression behind grinding, except payments
            payment = items.child_support if can_hold_payment(check) else None
            location.item_rule = lambda item, payment=payment: not item.advancement or item.name == payment


def set_rules(world: "DMC5World"):
    player = world.player
    world.multiworld.completion_condition[player] = lambda state: state.has("Victory against Vergil", player)
    if world.options.m20_unlock == "payments":
        set_rule(world.get_location(locations.chapter20),
                 lambda state: state.has(items.child_support, player, world.options.payments_required.value))
    else:
        set_rule(world.get_location(locations.chapter20),
                 lambda state: state.has_group_unique("Chapters", player, world.options.missions_required.value))
    set_extra_rules(world)
