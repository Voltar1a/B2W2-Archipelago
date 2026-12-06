# Incomplete: efficientdialogue is not yet implemented and is disabled in options/__init__.py
from __future__ import annotations

from Options import Choice, FreeText, OptionSet, Toggle, Range


class SkipIntro(Toggle):
    """Skips Professor Juniper's intro sequence and starts in your house."""
    display_name = "Skip Intro"
    default = True


class TrainerName(FreeText):
    """Custom in-game character name (up to 7 characters). Blank defaults to player name."""
    display_name = "In-Game Character Name"
    default = ""


class SkipIntroGender(Choice):
    """Player character/gender when the intro is skipped (Nate, Rosa, Hilbert, or Hilda)."""
    display_name = "Skip Intro Gender"
    option_nate = 0
    option_rosa = 1
    option_hilbert = 2
    option_hilda = 3
    alias_male = 0
    alias_female = 1
    default = "random"


class RandomiseBackSprite(OptionSet):
    """Pool of battle back sprites to randomise between each battle when playing as Nate or Rosa (Pokéstar Studios itself is unaffected).
    Leave empty (or false) for the normal player sprite only.
    Valid entries: Default, Hero, Ninja, Scientist, Royalty, UDF, Casual."""
    display_name = "Randomise Battle Back Sprite"
    valid_keys = [
        "Default",
        "Hero",
        "Ninja",
        "Scientist",
        "Royalty",
        "UDF",
        "Casual",
    ]
    default = frozenset()

    @classmethod
    def from_any(cls, data):
        if isinstance(data, bool):
            return cls(set(cls.valid_keys) - {"Default"} if data else set())
        if isinstance(data, str):
            low = data.strip().lower()
            if low in ("true", "1", "on"):
                return cls(set(cls.valid_keys) - {"Default"})
            if low in ("false", "0", "off", ""):
                return cls(set())
            data = [data]
        if isinstance(data, (list, set, tuple, frozenset)):
            norm = {k.casefold(): k for k in cls.valid_keys}
            return cls({norm.get(str(x).strip().casefold(), str(x).strip()) for x in data})
        return super().from_any(data)


class RivalName(FreeText):
    """Custom in-game rival name (up to 7 characters). Defaults to Hugh."""
    display_name = "In-Game Rival Name"
    default = "Hugh"


class InstantText(Toggle):
    """All dialogue and textboxes display instantly. Not changeable ingame."""
    display_name = "Instant Text"
    default = True


class BlindTrainers(Toggle):
    """Trainers will not initiate battle on sight (talk to them to battle). Changeable ingame via APtransceiver."""
    display_name = "Blind Trainers"
    default = False


class TalkToTrainerWithoutBattling(Toggle):
    """Talking to trainers (including scripted battles) skips the battle and marks them defeated. Not changeable ingame."""
    display_name = "Talk to Trainer Without Battling"
    default = False


class GuaranteedCatch(Toggle):
    """Any Poké Ball thrown guarantees a catch. Changeable ingame via APtransceiver."""
    display_name = "Guaranteed Catch Rate"
    default = False


class TMHMFullyCompatible(Toggle):
    """Allows all Pokémon to learn all TMs and HMs. Not changeable ingame."""
    display_name = "Universal TM/HM Compatibility"
    default = False


class BikeEverywhere(Toggle):
    """Ride bicycle indoors etc. Changeable ingame via APtransceiver."""
    display_name = "Ride Bicycle Everywhere"
    default = True


class FastFishing(Toggle):
    """Immediate bite and 100% bite rate on fishing rods. Changeable ingame via APtransceiver."""
    display_name = "Fast Fishing"
    default = True


class HoldATurbo(Toggle):
    """Holding A (or B) advances text and menus rapidly. Changeable ingame via APtransceiver."""
    display_name = "Hold A Turbo"
    default = False


class CheckLogFilter(Choice):
    """Default check log filter in APtransceiver. Changeable ingame via APtransceiver."""
    display_name = "Check Log Filter"
    option_progression = 0
    option_progression_plus_useful = 1
    option_all_checks = 2
    default = 0


class RemoveSurfBikeMusic(Toggle):
    """Keeps area background music playing while surfing or biking. NOT changeable ingame."""
    display_name = "Remove Surfing and Bicycle Music"
    default = True


class BattleScene(Choice):
    """Move battle animations. Changeable via vanilla options menu."""
    display_name = "Battle Scene Animations"
    option_on = 0
    option_off = 1
    default = 1


class BattleStyle(Choice):
    """In-battle switch prompt when opponent faints. Changeable via vanilla options menu."""
    display_name = "Battle Style"
    option_shift = 0
    option_set = 1
    default = 0


class AutoRun(Toggle):
    """Player automatically runs without needing to hold B. Changeable ingame via APtransceiver."""
    display_name = "Auto-Run"
    default = False


class GuaranteedEscape(Toggle):
    """Fleeing from wild Pokémon battles is always 100% successful. Changeable ingame via APtransceiver."""
    display_name = "Guaranteed Escape"
    default = False


class FastHatch(Toggle):
    """Eggs hatch after walking just a few steps (1 egg cycle). Not changeable ingame."""
    display_name = "Fast Egg Hatching"
    default = True


# class EfficientDialogue(Toggle):
#     """Shortens lengthy dialogue and non-essential cutscenes."""
#     display_name = "Efficient Dialogue"
#     Default = True


class InfiniteRepels(Toggle):
    """Starts you with 999 Max Repels and refills them automatically upon use. Not changeable ingame."""
    display_name = "Infinite Repels"
    default = False


class SkipPWT(Toggle):
    """Skips the mandatory Driftveil PWT tournament and unlocks the Plasma Frigate immediately."""
    display_name = "Skip Driftveil PWT"
    default = True


class SkipJoinAvenue(Toggle):
    """Skip Join Avenue via direct warp from Nimbasa City to Route 4."""
    display_name = "Skip Join Avenue"
    default = True


class SkipCinematicMovies(Toggle):
    """Skip 3D full-screen movies (Virbank boat, Mistralton plane, Opelucid freeze, Giant Chasm Kyurem)."""
    display_name = "Skip 3D Cinematic Movies"
    default = True


class SkipCatchingTutorial(Toggle):
    """Skips Bianca's mandatory Route 19 wild Pokémon catching tutorial."""
    display_name = "Skip Route 19 Catching Tutorial"
    default = True


class LivingRoomStarter(Toggle):
    """Puts all Aspertia intro cutscenes into the player's house saving lots of time."""
    display_name = "Living Room Starter Event"
    default = True


class MaxFriendship(Toggle):
    """All obtained Pokémon join with maximum friendship (255). Not changeable ingame."""
    display_name = "Max Friendship"
    default = True


class ExpMultiplier(Range):
    """
    Multiplier applied to all gained experience points (1x to 10x).
    Changeable ingame via APtransceiver.
    """
    display_name = "EXP Multiplier"
    range_start = 1
    range_end = 10
    default = 1

