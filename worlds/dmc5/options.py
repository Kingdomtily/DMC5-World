from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions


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


@dataclass
class DMC5Options(PerGameCommonOptions):
    minimum_rank: MinimumRank
