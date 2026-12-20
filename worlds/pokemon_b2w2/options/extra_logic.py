# Incomplete: fieldrocksmash, hmbadgerequirements, strengthboulders, extracuttrees
# are not yet implemented and are disabled in options/__init__.py
from __future__ import annotations

from typing import Any
from Options import Choice, OptionSet, Toggle


# class FieldRockSmash(Toggle):
#     """
#     makes tm94 rock smash a field move with breakable rocks blocking paths across unova, probably clay tunnel
#     """
#     display_name = "Field Move Rock Smash"
#     Default = True
#
#
# class HMBadgeRequirements(Toggle):
#     """
#     requires specific gym badges to use field moves outside battle
#     """
#     display_name = "HM Badge Requirements"
#     Default = False
#
#
# class StrengthBoulders(Toggle):
#     """
#     repurposes strength boulders to create new physical logic gates across unova
#     """
#     display_name = "Strength Boulders"
#     Default = True
#
#
# class ExtraCutTrees(Toggle):
#     """
#     adds extra cut trees to the overworld to gate progression
#     """
#     display_name = "Extra Cut Trees"
#     Default = True


class ExtraLogic(Choice):
    """
    Controls how much non-linear extra logic is enabled:
    - off: Standard progression (badges and vanilla roadblocks; postgame behind Hall of Fame; 13 main-story starting towns).
    - main_path: Main-story extra roadblocks and links only (Desert Resort and Route 13 Rock Smash boulders, PWT Gate needs Member Card,
      Village Bridge needs Vs. Recorder or Surf, Strength boulders in Relic Passage and Route 13 are bidirectional, Pledge Grove <-> Anville Cut trail,
      Castelia <-> Undella Summer Ferry with S.S. Ticket, Liberty Garden with Liberty Pass). Postgame stays behind Hall of Fame.
    - post_game_included: Includes pre-HoF postgame area unlocks only (Journal for Skyarrow Bridge, Machine Part for Marvelous Bridge,
      Explorer Kit for Clay Tunnel, Storage Key for Twist Mountain from Clay Tunnel, Enigma Stone for Twist Mountain from Route 7,
      Rule Book for Tubeline Bridge, GB Sounds for Route 14 Gate, Parcel for Striaton <-> Route 3, Pinwheel needs Cut and Spring for right part;
      all 18 starting towns eligible), without main-path roadblocks, custom map links, or moved Strength boulders.
    - all: post_game_included combined with main_path, plus extra custom cave links (Wellspring <-> Clay Tunnel and Mistralton Cave <-> Clay Tunnel needing Rock Smash).
    """
    display_name = "Extra Logic"
    option_off = 0
    option_main_path = 1
    option_post_game_included = 2
    option_all = 3
    default = 0

    @classmethod
    def from_any(cls, data: Any):
        if isinstance(data, bool):
            return cls(cls.option_all if data else cls.option_off)
        if isinstance(data, str):
            low = data.strip().lower()
            if low in ("true", "on", "yes", "full", "all"):
                return cls(cls.option_all)
            if low in ("post_game", "postgame"):
                return cls(cls.option_post_game_included)
            if low in ("main",):
                return cls(cls.option_main_path)
            if low in ("false", "none", "no"):
                return cls(cls.option_off)
        return super().from_any(data)


class FlashLogic(Toggle):
    """
    When enabled, TM70 Flash is logically required to traverse pitch-black areas.
    """
    display_name = "Flash Logic"
    default = True

    @classmethod
    def from_any(cls, data: Any):
        if isinstance(data, (list, set, tuple)):
            return cls(bool(data))
        if isinstance(data, str) and data.lower() in ("default", "standard", "_all", "_random"):
            return cls(True)
        if isinstance(data, str) and data.lower() in ("none", "disabled", "off", "[]"):
            return cls(False)
        return super().from_any(data)


class DowsingMachineLogic(Choice):
    """
    Controls how the Dowsing Machine interacts with hidden items:
    - hard_required: logically required, and hidden items cannot be picked up in-game without the Dowsing Machine.
    - logically_required: logically required to collect hidden items, though they can still be picked up without it.
    - not_required: not required in logic or in-game (Dowsing Machine becomes useful instead of progression).
    Note: When set to hard_required or logically_required, Hidden Items do not count as Sphere-0
    checks, so Shuffle Overworld Items will be automatically enabled if NPC Gifts are also off
    and Trainersanity does not provide enough early checks.
    """
    display_name = "Dowsing Machine Logic"
    option_hard_required = 0
    option_logically_required = 1
    option_not_required = 2
    default = 1

    @classmethod
    def from_any(cls, data: Any):
        if isinstance(data, bool):
            return cls(cls.option_logically_required if data else cls.option_not_required)
        return super().from_any(data)


class RandomiseStartingTown(Toggle):
    """
    Swaps your starting house in Aspertia City with a house in another town across Unova.
    Automatically enables Living Room Starter so you receive your starter Pokémon before
    stepping outside. Generation spheres and level scaling adapt to your starting town!
    When Extra Logic is off or main_path, only the 13 main-story towns are eligible;
    when Extra Logic is post_game_included or all, all 18 towns (including East/South Unova) are eligible.
    """
    display_name = "Randomise Starting Town"
    default = False


class StartingTownBlacklist(OptionSet):
    """
    List of towns prevented from being chosen when Randomise Starting Town is enabled.
    Eligible towns:
    Aspertia City, Floccesy Town, Virbank City, Castelia City, Nimbasa City,
    Driftveil City, Mistralton City, Lentimas Town, Undella Town, Lacunosa Town,
    Opelucid City, Humilau City, Anville Town, Nuvema Town, Accumula Town,
    Striaton City, Nacrene City, Icirrus City.
    """
    display_name = "Starting Town Blacklist"
    valid_keys = [
        "Aspertia City",
        "Floccesy Town",
        "Virbank City",
        "Castelia City",
        "Nimbasa City",
        "Driftveil City",
        "Mistralton City",
        "Lentimas Town",
        "Undella Town",
        "Lacunosa Town",
        "Opelucid City",
        "Humilau City",
        "Anville Town",
        "Nuvema Town",
        "Accumula Town",
        "Striaton City",
        "Nacrene City",
        "Icirrus City",
    ]
    default = set()
