from BaseClasses import Tutorial, MultiWorld, ItemClassification
from worlds.AutoWorld import World, WebWorld
from .items import item_lookup, all_items, chapter_items, DMC5Item, filler_item_weights, item_groups
from .checks import (ability_checks, boss_checks, can_hold_payment, ex_provocations, kill_checks, orb_checks,
                     orb_items, secret_checks, weapon_checks)
from .options import DMC5Options
from .regions import create_regions, location_lookup, all_locations
from .rules import set_rules
from .names import items
from Options import OptionError


class DMC5WebWorld(WebWorld):
    theme = "stone"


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
        item = all_items.get(name)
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
        return self.random.choices(list(filler_item_weights.keys()), list(filler_item_weights.values()))[0]

    def fill_slot_data(self):
        # The client reads these when it connects
        return self.options.as_dict("m20_unlock", "missions_required", "payments_required", "minimum_rank",
                                    "red_orb_multiplier", "enemy_kill_checks", "ability_checks",
                                    "ex_provocation_checks", "dante_weapon_checks", "nero_devil_items", "orb_checks",
                                    "secret_mission_checks", "boss_checks")

    def create_payments(self, itempool):
        """Add the payments to the pool, and make room for them if there isn't enough"""
        required = self.options.payments_required.value
        amount = max(required, self.options.payments_in_pool.value)
        locations = self.multiworld.get_unfilled_locations(self.player)
        free = len(locations) - len(itempool)
        # Shards leave in groups of four, so that the rest still makes whole orbs
        shards = [item for item in itempool if item.name == items.blue_orb_shard]
        while free < amount and len(shards) >= 4:
            for _ in range(4):
                itempool.remove(shards.pop())
            free += 4
        # Some checks can't hold a payment, and the missions and weapons need places too
        blocked = sum(not can_hold_payment(check) for check in self.get_enabled_checks().values())
        places = len(locations) - blocked - sum(item.advancement for item in itempool)
        amount = min(amount, free, places)
        if amount < required:
            raise OptionError(f"Devil May Cry 5 ({self.player_name}): only {max(amount, 0)} payments fit, but "
                              f"payments_required is {required}. Ask for fewer, or turn on more checks.")
        itempool.extend(self.create_item(items.child_support) for _ in range(amount))

    def create_items(self):
        itempool = []
        if True: # self.options.mode in [GameMode.option_classic, GameMode.option_all]:
            first_chapter_options = []
            for name in chapter_items.keys():
                if name != "M20: True Power (Nero)":
                    first_chapter_options.append(name)
            first_chapter = self.random.choice(list(first_chapter_options))
            itempool.extend(self.create_item(name) for name in chapter_items if name != first_chapter and
                            (name not in all_locations or not all_locations[name].event_item))
            self.multiworld.push_precollected(self.create_item(first_chapter))
        # These items go in the pool once for each check they were taken from
        itempool.extend(self.create_item(check.item) for check in self.get_enabled_checks().values() if check.item)
        if self.options.orb_checks:
            itempool.extend(self.create_item(name) for name, amount in orb_items.items() for _ in range(amount))
        if self.options.nero_devil_items:
            itempool += [self.create_item(items.nero_devil_trigger), self.create_item(items.nero_devil_bringer)]
        if self.options.m20_unlock == "payments":
            self.create_payments(itempool)
        filler_items = len(list(self.multiworld.get_unfilled_locations(self.player))) - len(itempool)
        itempool.extend(self.create_item(name) for name in self.random.choices(list(filler_item_weights.keys()),
                                                                               list(filler_item_weights.values()),
                                                                               k=filler_items))
        self.multiworld.itempool.extend(itempool)

    create_regions = create_regions
    set_rules = set_rules
