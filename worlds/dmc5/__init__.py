from BaseClasses import ItemClassification, Tutorial
from Options import OptionError
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch

from .checks import (ability_checks, boss_checks, can_hold_payment, ex_provocations, kill_checks, orb_checks,
                     orb_items, secret_checks, weapon_checks)
from .items import DMC5Item, all_items, chapter_items, filler_item_weights, item_groups, item_lookup
from .names import items
from .options import DMC5Options
from .regions import create_regions, location_lookup
from .rules import set_rules


def launch_client(*args: str) -> None:
    from .launcher import run
    launch(run, name="DMC5 Client", args=args)


components.append(Component("DMC5 Client", func=launch_client, component_type=Type.CLIENT,
                            game_name="Devil May Cry 5", supports_uri=True,
                            description="Install the Devil May Cry 5 mod and play your seed."))


class DMC5WebWorld(WebWorld):
    theme = "stone"
    tutorials = [Tutorial(
        "Multiworld Setup Guide",
        "How to install the Devil May Cry 5 mod and play with Archipelago.",
        "English",
        "setup_en.md",
        "setup/en",
        ["Kingdomtily"]
    )]


class DMC5World(World):
    game = "Devil May Cry 5"
    options_dataclass = DMC5Options
    options: DMC5Options
    web = DMC5WebWorld()
    item_name_to_id = item_lookup
    location_name_to_id = location_lookup
    item_name_groups = item_groups

    def create_item(self, name: str):
        if name not in all_items:
            raise OptionError(f"{name} is not a valid item name for Devil May Cry 5")
        item = all_items[name]
        classification = ItemClassification.filler
        if item.progression:
            classification |= ItemClassification.progression
        if item.useful:
            classification |= ItemClassification.useful
        if name == items.child_support:
            classification = ItemClassification.progression_skip_balancing
        return DMC5Item(name, classification, item.code, self.player)

    def get_enabled_checks(self):
        checks = {}
        if self.options.enemy_kill_checks:
            checks.update(kill_checks)
        if self.options.ability_checks:
            checks.update({name: check for name, check in ability_checks.items()
                           if self.options.ex_provocation_checks or check.item not in ex_provocations})
        if self.options.dante_weapon_checks:
            checks.update(weapon_checks)
        if self.options.orb_checks:
            checks.update(orb_checks)
        if self.options.secret_mission_checks:
            checks.update(secret_checks)
        if self.options.boss_checks:
            checks.update(boss_checks)
        return checks

    def get_filler_item_name(self):
        return self.random.choices(list(filler_item_weights), list(filler_item_weights.values()))[0]

    def fill_slot_data(self):
        slot_data = self.options.as_dict("m20_unlock", "missions_required", "payments_required", "minimum_rank",
                                         "red_orb_multiplier", "enemy_kill_checks", "ability_checks",
                                         "ex_provocation_checks", "dante_weapon_checks", "nero_devil_items",
                                         "orb_checks", "secret_mission_checks", "boss_checks")
        slot_data["mod_version"] = self.world_version.as_simple_string()
        return slot_data

    def create_payments(self, itempool):
        """Add the payments, and make room for them if needed"""
        required = self.options.payments_required.value
        amount = max(required, self.options.payments_in_pool.value)
        locations = self.multiworld.get_unfilled_locations(self.player)
        free = len(locations) - len(itempool)
        # Four shards make one orb
        shards = [item for item in itempool if item.name == items.blue_orb_shard]
        while free < amount and len(shards) >= 4:
            for _ in range(4):
                itempool.remove(shards.pop())
            free += 4
        blocked = sum(not can_hold_payment(check) for check in self.get_enabled_checks().values())
        places = len(locations) - blocked - sum(item.advancement for item in itempool)
        amount = min(amount, free, places)
        if amount < required:
            raise OptionError(f"Devil May Cry 5 ({self.player_name}): only {max(amount, 0)} payments fit, but "
                              f"payments_required is {required}. Ask for fewer, or turn on more checks.")
        itempool.extend(self.create_item(items.child_support) for _ in range(amount))

    def create_items(self):
        missions = [name for name, item in chapter_items.items() if item.code]
        first_mission = self.random.choice(missions)
        self.multiworld.push_precollected(self.create_item(first_mission))
        itempool = [self.create_item(name) for name in missions if name != first_mission]
        itempool.extend(self.create_item(check.item) for check in self.get_enabled_checks().values() if check.item)
        if self.options.orb_checks:
            itempool.extend(self.create_item(name) for name, amount in orb_items.items() for _ in range(amount))
        if self.options.nero_devil_items:
            itempool += [self.create_item(items.nero_devil_trigger), self.create_item(items.nero_devil_bringer)]
        if self.options.m20_unlock == "payments":
            self.create_payments(itempool)
        filler = len(self.multiworld.get_unfilled_locations(self.player)) - len(itempool)
        itempool.extend(self.create_filler() for _ in range(filler))
        self.multiworld.itempool.extend(itempool)

    create_regions = create_regions
    set_rules = set_rules
