from . import multiply_random_combinations, PokemonB2W2TestBase
from ..options import RandomiseWildPokemon, RandomiseTrainerPokemon, RandomiseStarterPokemon


class TestRandomiseWildPokemonSimple(PokemonB2W2TestBase):
    options = {"randomise_wild_pokemon": ["Randomise"]}


@multiply_random_combinations("randomise_wild_pokemon", tuple(RandomiseWildPokemon.valid_keys), 3)
class TestRandomiseWildPokemon(PokemonB2W2TestBase):
    pass


class TestRandomiseTrainerPokemonSimple(PokemonB2W2TestBase):
    options = {"randomise_trainer_pokemon": ["Randomise"]}


@multiply_random_combinations("randomise_trainer_pokemon", tuple(RandomiseTrainerPokemon.valid_keys), 3)
class TestRandomiseTrainerPokemon(PokemonB2W2TestBase):
    pass


class TestRandomiseStarterSimple(PokemonB2W2TestBase):
    options = {"randomise_starter_pokemon": ["Randomise"]}


@multiply_random_combinations("randomise_starter_pokemon", tuple(RandomiseStarterPokemon.valid_keys), 3)
class TestRandomiseStarter(PokemonB2W2TestBase):
    pass
