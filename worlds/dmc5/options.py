from dataclasses import dataclass

from Options import Choice, DefaultOnToggle, PerGameCommonOptions, Range, Toggle


class MinimumRank(Choice):
    """The lowest total mission rank that sends a mission's check.
    With "any", clearing the mission is enough. If your rank is too low, play the mission again."""
    display_name = "Minimum Rank"
    # The numbers are the game's own rank numbers (app.ResultControl.RankType): lower is better.
    option_any = 5
    option_c = 4
    option_b = 3
    option_a = 2
    option_s = 1
    option_ss = 0
    default = 5


class RedOrbMultiplier(Range):
    """How many red orbs you get, in percent. 100 is the normal amount, 250 is two and a half times as much."""
    display_name = "Red Orb Multiplier"
    range_start = 100
    range_end = 1000
    default = 100


class EnemyKillChecks(Toggle):
    """Defeating 25, 50, 100, 150, 200, 300, 400, 500, 750 and 1000 enemies in total sends a check each."""
    display_name = "Enemy Kill Checks"


class AbilityChecks(DefaultOnToggle):
    """Buying an ability in the shop sends a check. The ability itself is an item someone has to find."""
    display_name = "Ability Checks"


class ExProvocationChecks(Toggle):
    """Also include the three EX Provocations, which cost 3,000,000 red orbs each. Needs Ability Checks."""
    display_name = "EX Provocation Checks"


class DanteWeaponChecks(DefaultOnToggle):
    """Clearing the mission where Dante earns a weapon sends a check. The weapon itself is an item."""
    display_name = "Dante Weapon Checks"


class NeroDevilItems(DefaultOnToggle):
    """Nero's Devil Trigger and his Devil Bringer are items. Otherwise he only gets them by clearing M20, like normal.
    In M20 itself he always has both, because the story gives them to him there."""
    display_name = "Nero Devil Trigger and Devil Bringer"


class SecretMissionChecks(DefaultOnToggle):
    """Clearing each of the 12 secret missions is a check."""
    display_name = "Secret Mission Checks"


class BossChecks(DefaultOnToggle):
    """Defeating each boss is a check, whatever your rank. The Goliath, Cavaliere Angelo and Artemis rematches
    in M14 count separately."""
    display_name = "Boss Checks"


class OrbChecks(DefaultOnToggle):
    """Each blue and purple orb you buy, and each fragment you find in a mission, sends a check.
    Your health and Devil Trigger only grow from the orbs you receive as items."""
    display_name = "Blue and Purple Orb Checks"


class M20Unlock(Choice):
    """What opens M20. Clearing M20 wins the game.
    Missions: clear enough other missions. See Missions Required.
    Payments: find enough of Vergil's Child Support Payments, which are items. See Payments Required."""
    display_name = "M20 Unlock"
    option_missions = 0
    option_payments = 1
    default = 0


class MissionsRequired(Range):
    """How many of the 20 other missions (the Prologue and M1 to M19) you have to clear before M20 opens.
    Clearing M20 wins the game. A clear counts at any rank, even below the Minimum Rank."""
    display_name = "Missions Required"
    range_start = 1
    range_end = 20
    default = 20


class PaymentsRequired(Range):
    """How many of Vergil's Child Support Payments open M20. Only used when M20 Unlock is set to payments."""
    display_name = "Payments Required"
    range_start = 1
    range_end = 30
    default = 10


class PaymentsInPool(Range):
    """How many payments exist. There are always at least as many as Payments Required.
    They take the place of red orbs first. If that isn't enough, some Blue Orb Shards make room too."""
    display_name = "Payments in Pool"
    range_start = 1
    range_end = 40
    default = 15


@dataclass
class DMC5Options(PerGameCommonOptions):
    m20_unlock: M20Unlock
    missions_required: MissionsRequired
    payments_required: PaymentsRequired
    payments_in_pool: PaymentsInPool
    minimum_rank: MinimumRank
    red_orb_multiplier: RedOrbMultiplier
    enemy_kill_checks: EnemyKillChecks
    ability_checks: AbilityChecks
    ex_provocation_checks: ExProvocationChecks
    dante_weapon_checks: DanteWeaponChecks
    nero_devil_items: NeroDevilItems
    secret_mission_checks: SecretMissionChecks
    boss_checks: BossChecks
    orb_checks: OrbChecks
