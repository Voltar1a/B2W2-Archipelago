# Incomplete: modifyitempool, modifylogic, and filleritemsblacklist
# are not yet implemented and are disabled in options/__init__.py
from __future__ import annotations

from copy import deepcopy
import typing
from Options import FreeText, OptionCounter, OptionDict, OptionError, OptionSet, Range, Toggle
from .common import ToggleSet
from ..randomise.species_data import SPECIES_TABLE

_ALL_SPECIES_BLACKLIST_KEYS: list[str] = ["Legendaries"] + sorted(info.name for info in SPECIES_TABLE.values())


class RandomiseWildPokemon(ToggleSet):
    """
    Randomises wild Pokémon encounters.
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles wild Pokémon being randomised.
    - Global 1 to 1: Replaces every wild species consistently across all Unova areas.
    - Level appropriate evolutions: Ensures wild encounters have appropriate evolutions.
    - Type themed areas: Tries to give all Pokémon in an area a common type.
    """
    display_name = "Randomise Wild Pokémon"
    valid_keys = [
        "Randomise",
        "Global 1 to 1",
        "Level appropriate evolutions",
        "Type themed areas",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Global 1 to 1",
        "Level appropriate evolutions",
        "Type themed areas",
    ]


class RandomiseTrainerPokemon(ToggleSet):
    """
    Randomises trainer Pokémon.
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles trainer Pokémon being randomised.
    - Consistent enemy teams: Keeps recurring trainer teams (rival, bosses) consistent across encounters.
    - Level appropriate evolutions: Ensures trainer Pokémon have appropriate evolutions.
    - Type themed: Gym Leaders, Elite Four, World Leaders, and specialist bosses keep type-themed teams.
    """
    display_name = "Randomise Trainer Pokémon"
    valid_keys = [
        "Randomise",
        "Consistent enemy teams",
        "Level appropriate evolutions",
        "Type themed",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Consistent enemy teams",
        "Level appropriate evolutions",
        "Type themed",
    ]


class RandomiseStarterPokemon(ToggleSet):
    """
    Randomises starter Pokémon choices.
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles starter Pokémon being randomised.
    - Base with 2 evolutions: Ensures starters have a 3-stage evolution line.
    """
    display_name = "Randomise Starter Pokémon"
    valid_keys = [
        "Randomise",
        "Base with 2 evolutions",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Base with 2 evolutions",
    ]


class RandomiseStaticPokemon(ToggleSet):
    """
    Randomises non-legendary stationary overworld encounters (Volcarona, Jellicent, Mandibuzz/Braviary, Crustle, Shiny Haxorus, Foongus/Amoonguss).
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles static Pokémon being randomised.
    - Match type: Replaces each static encounter with a Pokémon sharing at least one type.
    - Level appropriate evolutions: Ensures static encounters have appropriate evolutions for their level.
    """
    display_name = "Randomise Static Pokémon"
    valid_keys = [
        "Randomise",
        "Match type",
        "Level appropriate evolutions",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Match type",
        "Level appropriate evolutions",
    ]


class RandomiseGiftPokemon(ToggleSet):
    """
    Randomises NPC gift and fossil Pokémon (Happiny Egg, N's Zorua, Magikarp, Deerling, Benga's Gible/Dratini, Eevee, and Fossils).
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles gift and fossil Pokémon being randomised.
    - Level appropriate evolutions: Ensures gift and fossil Pokémon have appropriate evolutions for their level.
    """
    display_name = "Randomise Gift Pokémon"
    valid_keys = [
        "Randomise",
        "Level appropriate evolutions",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Level appropriate evolutions",
    ]


class RandomiseTradePokemon(ToggleSet):
    """
    Randomises the Pokémon received from in-game NPC trades.
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles trade Pokémon being randomised.
    - Level appropriate evolutions: Ensures traded Pokémon have appropriate evolutions for their level.
    """
    display_name = "Randomise Trade Pokémon"
    valid_keys = [
        "Randomise",
        "Level appropriate evolutions",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Level appropriate evolutions",
    ]


class RandomiseLegendaryPokemon(ToggleSet):
    """
    Randomises stationary legendary encounters (Uxie, Mesprit, Azelf, Cobalion, Terrakion, Virizion, Heatran, Cresselia, Latios/Latias, Regis, Zekrom/Reshiram, Kyurem).
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles stationary legendary encounters being randomised.
    - Legendary for legendary: Only replaces legendary encounters with other legendary Pokémon.
    - Level appropriate evolutions: Ensures non-legendary replacements have appropriate evolutions for their level.
    """
    display_name = "Randomise Legendary Pokémon"
    valid_keys = [
        "Randomise",
        "Legendary for legendary",
        "Level appropriate evolutions",
    ]
    auto_add_if_any = "Randomise"
    default = [
        "Randomise",
        "Legendary for legendary",
        "Level appropriate evolutions",
    ]


class RandomiseAbilities(ToggleSet):
    """
    Randomises the abilities of every Pokémon species.
    Selecting any modifier automatically enables 'Randomise'.
    Modifiers:
    - Randomise: Toggles abilities being randomised.
    - Include hidden abilities: Randomises hidden abilities as well.
    - One per pokemon: Gives every species only one ability across all slots.
    """
    display_name = "Randomise Abilities"
    valid_keys = [
        "Randomise",
        "Include hidden abilities",
        "One per pokemon",
    ]
    auto_add_if_any = "Randomise"


class RandomiseLevelUpMovesets(ToggleSet):
    """
    Randomises level-up learnsets for all Pokémon.
    Modifiers:
    - Randomise: Toggles level-up movesets being randomised.
    """
    display_name = "Randomise Level Up Movesets"
    valid_keys = [
        "Randomise",
    ]
    auto_add_if_any = "Randomise"


class WildRandomisationBlacklist(OptionSet):
    """Excludes specific Pokémon (or 'Legendaries') from being chosen during wild encounter randomisation."""
    display_name = "Wild Randomisation Blacklist"
    valid_keys = _ALL_SPECIES_BLACKLIST_KEYS


class TrainerRandomisationBlacklist(OptionSet):
    """Excludes specific Pokémon (or 'Legendaries') from being chosen during trainer randomisation."""
    display_name = "Trainer Randomisation Blacklist"
    valid_keys = _ALL_SPECIES_BLACKLIST_KEYS


class CatchRateMultiplier(FreeText):
    """
    Multiplies base catch rates of all Pokémon (decimal from 0 to 100, up to 3 decimal places, e.g. 0.5, 1.25, 2).
    Changeable ingame via APtransceiver.
    """
    display_name = "Catch Rate Multiplier"
    default = "2"

    @classmethod
    def from_any(cls, data: typing.Any) -> "CatchRateMultiplier":
        if isinstance(data, (int, float)) and not isinstance(data, bool):
            data = str(data)
        inst = super().from_any(data)
        s = str(inst.value).strip()
        try:
            v = float(s)
        except ValueError:
            return cls(cls.default)
        v = max(0.0, min(100.0, round(v, 3)))
        if v == int(v):
            inst.value = str(int(v))
        else:
            inst.value = f"{v:.3f}".rstrip("0").rstrip(".")
        return inst


class WeightedBST(Range):
    """
    Controls how strongly randomised Pokémon match the original Pokémon's Base Stat Total (0 to 100).
    - 0: Completely uniform random selection.
    - 100: Strongly prefers replacements with a similar BST.
    """
    display_name = "Weighted Base Stat Totals"
    range_start = 0
    range_end = 100
    default = 0

    @classmethod
    def from_any(cls, data: typing.Any) -> "WeightedBST":
        if isinstance(data, bool):
            return cls(100 if data else 0)
        return super().from_any(data)


class AdjustLevels(OptionSet):
    """
    Adjusts the levels of wild and trainer Pokémon to follow a consistent progression
    curve across all areas, including postgame areas opened early via Extra Logic.

    - Wild by sphere - Scales wild encounter levels.
    - Trainer by sphere - Scales trainer levels, party sizes, difficulty bytes,
      and level-appropriate evolutions using progression spheres (excludes Champions,
      E4 rematches, Alder, Cynthia, Benga, and Post-HoF rematches).
    """
    display_name = "Adjust Levels"
    valid_keys = [
        "Wild by sphere",
        "Trainer by sphere",
    ]
    default = []

    _ALIASES: typing.ClassVar[dict[str, str]] = {
        "wild_by_sphere": "Wild by sphere",
        "wild by sphere": "Wild by sphere",
        "trainer_by_sphere": "Trainer by sphere",
        "trainer by sphere": "Trainer by sphere",
        "wild": "Wild by sphere",
        "trainer": "Trainer by sphere",
    }

    @classmethod
    def from_any(cls, data: typing.Any) -> "AdjustLevels":
        if isinstance(data, bool):
            return cls(list(cls.valid_keys) if data else [])
        if isinstance(data, str):
            norm = cls._ALIASES.get(data.strip().casefold(), data)
            return cls([norm])
        if isinstance(data, (list, set, tuple)):
            normalized = []
            for item in data:
                s = str(item).strip()
                normalized.append(cls._ALIASES.get(s.casefold(), s))
            return cls(normalized)
        return super().from_any(data)

    @property
    def is_wild_by_sphere(self) -> bool:
        return "Wild by sphere" in self.value

    @property
    def is_trainer_by_sphere(self) -> bool:
        return "Trainer by sphere" in self.value


class ModifyLevels(OptionCounter):
    """
    Modifies the level of all wild and trainer Pokémon after Adjust Levels.

    Modes (name or number):
    - Multiply / 0 - Multiply each level by value% (100 = unchanged, range 1..10000).
    - Add / 1 - Add value directly to each level (0 = unchanged, range -99..99).
    - Power / 2 - Raise each level to the power of value% (100 = unchanged, range 1..700).

    Can also be specified as a list of `{type, mode, value}` entries for chained operations.
    """
    display_name = "Modify Levels"
    valid_keys = [
        "Trainer value",
        "Wild value",
        "Trainer mode",
        "Wild mode",
    ]
    default = {
        "Trainer value": 100,
        "Wild value": 100,
        "Trainer mode": 0,
        "Wild mode": 0,
    }
    value: dict[str, int] | list[dict[str, int | str]]

    def __init__(self, data: typing.Any):
        if isinstance(data, dict):
            super().__init__(data)
        elif isinstance(data, list):
            self.value = deepcopy(data)
        else:
            super().__init__(dict(self.default))

    def get_option_name(self, value: typing.Any) -> str:
        if isinstance(value, dict):
            return super().get_option_name(value)
        elif isinstance(value, list):
            return ", ".join(map(str, value))
        return str(value)

    @classmethod
    def from_any(cls, data: typing.Any) -> OptionDict:
        aliases = {
            "multiply": 0,
            "add": 1,
            "power": 2,
        }
        if isinstance(data, dict):
            data = dict(data)
            for key in cls.valid_keys:
                if key not in data:
                    data[key] = cls.default.get(key, 0)
            for encounter in ("Trainer", "Wild"):
                key = encounter + " mode"
                val_key = encounter + " value"
                if isinstance(data[key], str) and data[key].casefold() in aliases:
                    data[key] = aliases[data[key].casefold()]
                if data[key] not in (0, 1, 2):
                    data[key] = 0
                mode_bounds = {0: (1, 10000), 1: (-99, 99), 2: (1, 700)}[data[key]]
                try:
                    v = int(data[val_key])
                except (TypeError, ValueError):
                    v = cls.default.get(val_key, 100)
                data[val_key] = max(mode_bounds[0], min(mode_bounds[1], v))
            return cls(data)
        elif isinstance(data, list):
            res: list[dict[str, typing.Any]] = []
            list_defaults = {"type": "Trainer", "mode": 0, "value": 100}
            for entry in data:
                if not isinstance(entry, dict):
                    raise OptionError(f"Cannot convert list entry from non-dictionary, got {type(entry)}")
                e = dict(entry)
                for key, dval in list_defaults.items():
                    if key not in e:
                        e[key] = dval
                if isinstance(e["mode"], str) and e["mode"].casefold() in aliases:
                    e["mode"] = aliases[e["mode"].casefold()]
                res.append(e)
            return cls(res)
        else:
            return cls(dict(cls.default))

    def verify(self, world: typing.Type[typing.Any], player_name: str, plando_options: typing.Any) -> None:
        errors: list[str] = []
        mode_min_max: dict[int, tuple[int, int]] = {
            0: (1, 10000),
            1: (-99, 99),
            2: (1, 700),
        }
        if isinstance(self.value, dict):
            for encounter in ("Trainer", "Wild"):
                mode = self.value[f"{encounter} mode"]
                if mode not in mode_min_max:
                    errors.append(f"Bad {encounter} mode {mode}")
                else:
                    _min, _max = mode_min_max[mode]
                    if not _min <= self.value[f"{encounter} value"] <= _max:
                        errors.append(
                            f"{encounter} value {self.value[f'{encounter} value']} "
                            f"out of range {_min} to {_max} for mode {mode}"
                        )
        elif isinstance(self.value, list):
            for entry in self.value:
                mode = entry["mode"]
                if mode not in mode_min_max:
                    errors.append(f"Bad {entry['type']} mode {mode}")
                else:
                    _min, _max = mode_min_max[mode]
                    if not _min <= entry["value"] <= _max:
                        errors.append(
                            f"{entry['type']} value {entry['value']} "
                            f"out of range {_min} to {_max} for mode {mode}"
                        )
        else:
            raise OptionError(f"Cannot convert from non-dictionary, got {type(self.value)}")
        if errors:
            raise OptionError(
                "\n".join([f"For option {getattr(self, 'display_name', self)} of player {player_name}:"] + errors)
            )

    @staticmethod
    def is_modified(mode: int, value: int) -> bool:
        return {0: 100, 1: 0, 2: 100}.get(mode, 100) != value

    @staticmethod
    def cap(level: int) -> int:
        return max(min(level, 100), 1)

    @classmethod
    def modify(cls, mode: int, value: int, level: int) -> int:
        if mode == 0:
            return cls.cap((level * value) // 100)
        if mode == 1:
            return cls.cap(level + value)
        if mode == 2:
            return cls.cap(int(level ** (value / 100)))
        raise ValueError(f"Bad mode {mode} in Modify Levels option")

    @classmethod
    def modify_trainer(cls, value: dict[str, int] | list[dict[str, int | str]], level: int) -> int:
        if isinstance(value, dict):
            return cls.modify(value["Trainer mode"], value["Trainer value"], level)
        if isinstance(value, list):
            calc = level
            for entry in value:
                if str(entry.get("type", "")).casefold() == "trainer":
                    calc = cls.modify(int(entry["mode"]), int(entry["value"]), calc)
            return calc
        return level

    @classmethod
    def modify_wild(cls, value: dict[str, int] | list[dict[str, int | str]], level: int) -> int:
        if isinstance(value, dict):
            return cls.modify(value["Wild mode"], value["Wild value"], level)
        if isinstance(value, list):
            calc = level
            for entry in value:
                if str(entry.get("type", "")).casefold() == "wild":
                    calc = cls.modify(int(entry["mode"]), int(entry["value"]), calc)
            return calc
        return level


class AllPokemonSeen(Toggle):
    """Marks all 649 Pokémon as seen in the Pokédex from the start."""
    display_name = "All Pokémon Seen"
    default = False


class ModifyItemPool(OptionSet):
    """Item pool adjustments (e.g. 'useful_filler', 'ban_bad_filler', 'useless_key_items')."""
    display_name = "Modify Item Pool"
    valid_keys = ["useful_filler", "ban_bad_filler", "useless_key_items"]
    default = ["ban_bad_filler"]


class ModifyLogic(OptionSet):
    """Logical requirement overrides."""
    display_name = "Modify Logic"
    valid_keys = [
        "Require Dowsing Machine",
        "Require flash",
        "Consider evolutions",
        "Consider static pokemon",
        "Consider form change",
        "Consider trainers",
    ]
    default = ["Require Dowsing Machine", "Require flash"]


class FillerItemsBlacklist(OptionSet):
    """Specific item names to never roll as filler (e.g. ['Potion', 'Antidote'])."""
    display_name = "Filler Items Blacklist"
    default = set()
