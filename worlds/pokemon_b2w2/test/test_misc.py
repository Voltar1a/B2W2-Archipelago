from . import PokemonB2W2TestBase, multiply_random_combinations
from ..options import Goal


###################################################
# Goal                                            #
###################################################


class TestGoalChampion(PokemonB2W2TestBase):
    options = {"goal": "champion"}


class TestGoalTopTrainers(PokemonB2W2TestBase):
    options = {"goal": "top_trainers"}


class TestGoalTMHMHunt(PokemonB2W2TestBase):
    options = {"goal": "tmhm_hunt"}


class TestGoalLegendaryHunt(PokemonB2W2TestBase):
    options = {"goal": "legendary_hunt"}


class TestGoalLivingLegend(PokemonB2W2TestBase):
    options = {"goal": "living_legend", "world_leaders": True}


@multiply_random_combinations("goal", tuple(Goal.valid_keys), 4)
class TestCombinedGoals(PokemonB2W2TestBase):
    pass
