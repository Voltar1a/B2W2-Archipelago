from . import PokemonB2W2TestBase


class TestRandomiseLevelupMovesSimple(PokemonB2W2TestBase):
    options = {"randomise_level_up_movesets": ["Randomise"]}


class TestRandomiseAbilities(PokemonB2W2TestBase):
    options = {"randomise_abilities": ["Randomise", "One per pokemon", "Include hidden abilities"]}
