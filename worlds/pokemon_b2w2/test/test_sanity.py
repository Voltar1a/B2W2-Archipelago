from . import PokemonB2W2TestBase


class TestTrainersanityVanilla(PokemonB2W2TestBase):
    options = {"trainersanity": True}


class TestTrainersanityWithRandomWild(PokemonB2W2TestBase):
    options = {
        "trainersanity": True,
        "randomise_wild_pokemon": ["Randomise"],
    }
