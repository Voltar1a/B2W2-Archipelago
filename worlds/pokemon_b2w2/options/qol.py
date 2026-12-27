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
    Leave empty (or false) for the normal player sprite only. Or put Default in the list, it has the same effect.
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
    """All dialogue and textboxes display instantly. Changeable ingame via APtransceiver."""
    display_name = "Instant Text"
    default = True


class BlindTrainers(Toggle):
    """Trainers will not initiate battle on sight (talk to them to battle). Changeable ingame via APtransceiver."""
    display_name = "Blind Trainers"
    default = False


class SkipBattles(Toggle):
    """Talking to trainers (including scripted battles) skips the battle and marks them defeated. Not changeable ingame."""
    display_name = "Skip Battles"
    default = False


class GuaranteedCatch(Toggle):
    """Any Poké Ball thrown guarantees a catch. Changeable ingame via APtransceiver."""
    display_name = "Guaranteed Catch Rate"
    default = False


class TMHMFullyCompatible(Toggle):
    """Allows all Pokémon to learn all TMs and HMs. Changeable ingame via APtransceiver."""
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
    """Keeps area background music playing while surfing or biking. Changeable ingame via APtransceiver."""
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
    """Fleeing from wild Pokémon battles is always successful. Changeable ingame via APtransceiver."""
    display_name = "Guaranteed Escape"
    default = False


class FastEggs(Toggle):
    """Guarantees Day Care eggs after 1 egg cycle and hatches eggs in 1 egg cycle. Changeable ingame via APtransceiver."""
    display_name = "Fast Eggs (Day Care & Hatching)"
    default = True


# class EfficientDialogue(Toggle):
#     """Shortens lengthy dialogue and non-essential cutscenes."""
#     display_name = "Efficient Dialogue"
#     Default = True


class PermaRepel(Toggle):
    """Enables Perma Repel by default in the APTransceiver Modifiers menu (disables all random wild encounters regardless of level) and removes Repels from the item pool. Toggleable in-game."""
    display_name = "Perma Repel"
    default = False


class AutoDowsing(Toggle):
    """Once the Dowsing Machine is obtained, automatically keeps it active on the bottom screen instead of the blank C-Gear screen (disabling manual use/closing). Toggleable in-game via APtransceiver."""
    display_name = "Auto Dowsing"
    default = False


class FasterStory(Toggle):
    """Skips or trims non-essential story cutscenes, dialogue, Xtransceiver calls, the catching tutorial, 3D full-screen cinematic movies, and Pokémon Center healing animations/confirmations."""
    display_name = "Faster Story"
    default = True


class SkipPokestarStudios(Toggle):
    """Skips the mandatory Pokéstar Studios movie detour after defeating Roxie in Virbank Gym."""
    display_name = "Skip Pokéstar Studios"
    default = True


class SkipPWT(Toggle):
    """Skips the mandatory Driftveil Pokémon World Tournament (Hugh, Cheren, Colress)."""
    display_name = "Skip PWT"
    default = True


class SkipJoinAvenue(Toggle):
    """Skips the mandatory Join Avenue introduction and setup sequence when passing between Route 4 and Nimbasa City."""
    display_name = "Skip Join Avenue"
    default = True


class LivingRoomStarter(Toggle):
    """Puts all Aspertia intro cutscenes into the player's house saving lots of time."""
    display_name = "Living Room Starter Event"
    default = True


class MaxFriendship(Toggle):
    """All obtained Pokémon join with maximum friendship (255). Changeable ingame via APtransceiver."""
    display_name = "Max Friendship"
    default = True


class LowHPMusic(Toggle):
    """Plays the low-HP pinch BGM when your active Pokémon is in red health. Disable to stop it from playing over normal battle music. Changeable ingame via APtransceiver."""
    display_name = "Low HP Battle Music"
    default = True


class GymFinalMonMusic(Toggle):
    """Plays 'Victory Lies Before You!' on a Gym Leader's last Pokémon. Disable to keep normal Gym Leader music. Changeable ingame via APtransceiver."""
    display_name = "Gym Leader Final Pokémon Music"
    default = True


class SkipNicknames(Toggle):
    """Skips the nicknaming prompt after catching/obtaining a Pokémon. Note: APtransceiver Name Rater exists to nickname. Changeable ingame via APtransceiver."""
    display_name = "Skip Nickname Prompt"
    default = False


class SkipDexRegistration(Toggle):
    """Skips the Pokédex registration screen when catching a new species (still registers the Pokémon as caught). Changeable ingame via APtransceiver."""
    display_name = "Skip Pokédex Registration"
    default = False


class BetterMarts(Toggle):
    """Unlocks all badge-gated Poké Mart items (Ultra Balls, Hyper/Max Potions, Full Restores, Revives, Max Repels, etc.) from the start of the game."""
    display_name = "Better Poké Marts"
    default = False


class StartingMoney(Range):
    """Starting Pokédollars on a new save (0 to 999,999; vanilla is 3,000)."""
    display_name = "Starting Money"
    range_start = 0
    range_end = 999999
    default = 3000


class ExpAll(Range):
    """Percentage of EXP given to all living non-participating party Pokémon in battle (0 to 100; 0 = OFF / vanilla Gen 5, 50 = half EXP, 100 = full EXP).
    Doesn't detract from EXP given to participating members.
    Changeable ingame via APtransceiver."""
    display_name = "Exp. All (%)"
    range_start = 0
    range_end = 100
    default = 0

    @classmethod
    def from_any(cls, data):
        if isinstance(data, bool):
            return cls(100 if data else 0)
        if isinstance(data, str):
            s = data.strip().lower().rstrip("%")
            aliases = {"off": 0, "false": 0, "none": 0, "half": 50, "full": 100, "on": 100, "true": 100}
            if s in aliases:
                return cls(aliases[s])
            if s.isdigit():
                return cls(max(0, min(100, int(s))))
        return super().from_any(data)


class FastHPBars(Toggle):
    """Makes HP and EXP bars in battle update instantly. Changeable ingame via APtransceiver."""
    display_name = "Fast Battle HP & EXP Bars"
    default = False


class MoreUncaughtEncounters(Toggle):
    """Rerolls a wild encounter slot once if the rolled species is already caught in your Pokédex. Changeable ingame via APtransceiver."""
    display_name = "More Uncaught Encounters"
    default = False


class CatchExp(Toggle):
    """Awards EXP when catching a wild Pokémon. Changeable ingame via APtransceiver."""
    display_name = "Capture EXP"
    default = False


class ShortFanfares(Toggle):
    """Skips the item-pickup fanfare wait so grabbing overworld items and NPC gifts doesn't block you while the chime plays. Changeable ingame via APtransceiver."""
    display_name = "Short Item Fanfares"
    default = False


class FastLevelUp(Toggle):
    """Speeds up levelling up: skips the post-level-up stat-gain popup in battle and Rare Candies, and (with Infinite Rare Candies) holding L + Rare Candy gives +5 levels while holding R + Rare Candy levels straight to the current level cap (when level caps are enabled). Changeable ingame via APtransceiver."""
    display_name = "Fast Level Up"
    default = False


class SkipMoveConfirmations(Toggle):
    """Skips the second confirmation Yes/No prompt when learning or declining a new move (both forgetting an old move and keeping old moves). Changeable ingame via APtransceiver."""
    display_name = "Skip Move Confirmations"
    default = False


class SkipEvolution(Toggle):
    """Skips the evolution animation while still evolving Pokémon. Changeable ingame via APtransceiver."""
    display_name = "Skip Evolution"
    default = False


class RandomiseMusic(Choice):
    """Randomises background music tracks. Toggleable between randomised, vanilla, and silent in-game via APtransceiver.
    - off: Vanilla music.
    - by_category: Shuffles towns, routes/bridges, dungeons/gyms/facilities, cutscene/event themes, trainer encounter themes, and battles within their own categories.
    - all: Shuffles all tracks together freely and normalises volume.
    - silent: Disables all background music while keeping sound effects."""
    display_name = "Randomise Music"
    option_off = 0
    option_by_category = 1
    option_all = 2
    option_silent = 3
    default = 0


class ColouredItemBalls(Choice):
    """Recolours overworld Poké Ball item sprites.
    - off: Vanilla red/yellow item balls.
    - by_classification: Uses Gen 5 ball sprites by Archipelago classification (Master Ball = Progression, Great Ball = Useful, Poké Ball = Filler; Traps and Foongus/Amoonguss balls each roll a random ball).
    - randomised: Assigns a random ball sprite (from all Gen 5 Poké Balls) to every overworld item ball."""
    display_name = "Coloured Item Balls"
    option_off = 0
    option_by_classification = 1
    option_randomised = 2
    default = 0


class ShinyRate(Range):
    """
    Multiplier on wild/static/legendary shiny odds (1 to 8192; 1 = 1/8192 vanilla, 2 = 1/4096, 16 = 1/512, 64 = 1/128, 256 = 1/32, 8192 = Guaranteed).
    Changeable ingame via APtransceiver Modifiers menu.
    """
    display_name = "Shiny Rate Multiplier"
    range_start = 1
    range_end = 8192
    default = 1

    @classmethod
    def from_any(cls, data):
        if isinstance(data, str):
            s = data.strip().lower().rstrip("x")
            aliases = {
                "vanilla": 1, "default": 1, "normal": 1,
                "gen6": 2, "modern": 2,
                "guaranteed": 8192, "max": 8192, "always": 8192,
            }
            if s in aliases:
                return cls(aliases[s])
            if s.isdigit():
                return cls(max(1, min(8192, int(s))))
        return super().from_any(data)


class ExpMultiplier(FreeText):
    """
    Multiplier applied to all gained experience points (decimal from 0 to 100, up to 3 decimal places, e.g. 0, 0.5, 1, 2.5).
    Changeable ingame via APtransceiver.
    """
    display_name = "EXP Multiplier"
    default = "1"

    @classmethod
    def from_any(cls, data) -> "ExpMultiplier":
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


class MemoryLink(Toggle):
    """
    Enables Unova Link's Memory Link content:
    Flashback scenes across Unova, Cheren & Bianca rematches, N's 15 released wild Pokémon, and extra Musical props.
    """
    display_name = "Memory Link"
    default = True


class MemoryLinkStarter(Choice):
    """BW1 protagonist's starter Pokémon for Memory Link (determines Cheren and Bianca's Memory Link rematch teams)."""
    display_name = "Memory Link Starter"
    option_snivy = 0
    option_tepig = 1
    option_oshawott = 2
    default = "random"


class BW1TrainerName(FreeText):
    """BW1 protagonist shown in Memory Link flashbacks (up to 7 characters). Blank defaults to Hilbert (male) or Hilda (female) matching Skip Intro Gender."""
    display_name = "Memory Link BW1 Trainer Name"
    default = ""


class Difficulty(Choice):
    """
    Unova Link Key System difficulty mode, irrelevant if scaling is on:
    - normal: Standard.
    - easy: Easy Mode.
    - challenge: Challenge Mode.
    """
    display_name = "Difficulty"
    option_normal = 0
    option_easy = 1
    option_challenge = 2
    default = 0

