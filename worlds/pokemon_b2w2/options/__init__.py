from __future__ import annotations

import typing
from dataclasses import dataclass
from Options import Choice, Range, PerGameCommonOptions, OptionError, OptionSet, StartInventoryPool, FreeText, Toggle

from .sanity import (
    # Incomplete: Dexsanity, Dexcountsanity, Seensanity, Seencountsanity, trainersanitybosses,
    # Trainercountsanity, Itemcountsanity, Medalsanity, Medalcountsanity, pokestarstudioschecks,
    # abyssalruins, pokedexchecks, showchecks, Grottosanity
    Trainersanity,
    TrainersanityPrioritiseBosses,
    ShuffleOverworldItems,
    ShuffleNPCGifts,
    HiddenItems,
    HabitatListChecks,
)

from .level_cap import (
    LevelCapType,
    LevelCapItemValue,
    InfiniteRareCandies,
    AutoScaleAcquiredPokemon,
    ProgressiveLevelCap,
)

from .extra_logic import (
    # Incomplete: fieldrocksmash, hmbadgerequirements, strengthboulders, extracuttrees
    ExtraLogic,
    FlashLogic,
    DowsingMachineLogic,
    RandomiseStartingTown,
    StartingTownBlacklist,
)

from .encounter import (
    RandomiseAbilities,
    RandomiseLevelUpMovesets,
    RandomiseWildPokemon,
    RandomiseTrainerPokemon,
    RandomiseStarterPokemon,
    RandomiseStaticPokemon,
    RandomiseGiftPokemon,
    RandomiseTradePokemon,
    RandomiseLegendaryPokemon,
    WildRandomisationBlacklist,
    TrainerRandomisationBlacklist,
    AllPokemonSeen,
    WeightedBST,
    AdjustLevels,
    ModifyLevels,
    # Incomplete: modifyitempool, modifylogic, filleritemsblacklist
    CatchRateMultiplier,
)

from .qol import (
    SkipIntro,
    TrainerName,
    SkipIntroGender,
    RandomiseBackSprite,
    RivalName,
    InstantText,
    # Incomplete: efficientdialogue
    BlindTrainers,
    TalkToTrainerWithoutBattling,
    GuaranteedCatch,
    TMHMFullyCompatible,
    BikeEverywhere,
    FastFishing,
    HoldATurbo,
    ExpMultiplier,
    ShinyRate,
    CheckLogFilter,
    RemoveSurfBikeMusic,
    BattleScene,
    BattleStyle,
    AutoRun,
    GuaranteedEscape,
    FastEggs,
    PermaRepel,
    AutoDowsing,
    FasterStory,
    SkipPokestarStudios,
    SkipPWT,
    SkipJoinAvenue,
    LivingRoomStarter,
    MaxFriendship,
    LowHPMusic,
    GymFinalMonMusic,
    SkipNicknames,
    SkipDexRegistration,
    BetterMarts,
    StartingMoney,
    ExpAll,
    FastHPBars,
    MoreUncaughtEncounters,
    CatchExp,
    ShortFanfares,
    FastLevelUp,
    SkipEvolution,
    SkipMoveConfirmations,
    RandomiseMusic,
    ColouredItemBalls,
    MemoryLink,
    MemoryLinkStarter,
    BW1TrainerName,
    Difficulty,
)


class GameVersion(Choice):
    """
    Select your game version.

    - Black 2 - Enforces Pokémon Black 2 logic, encounters, and version specifics.
    - White 2 - Enforces Pokémon White 2 logic, encounters, and version specifics.
    """
    display_name = "Game Version"
    option_black2 = 0
    option_white2 = 1
    default = 0


class Goal(OptionSet):
    """
    Win condition to consider the game beaten. Supports a single goal or a list of multiple goals:
    - champion: Defeat Champion Iris at the Pokémon League
    - legendary_hunt: Clear/encounter a required number of eligible legendary Pokémon locations (configured by legendary_hunt_required and legendary_hunt_allowed)
    - tmhm_hunt: Collect a required number of TMs and HMs (configured by tmhm_hunt)
    - top_trainers: Defeat a required number of eligible top trainers (configured by top_trainers_required and top_trainers_allowed)
    - living_legend: Defeat Red in Nature Preserve after defeating the required number of regional Champions (each Champion requires all 8 of their region's Gym Leaders)
    """
    display_name = "Goal"
    valid_keys = [
        "champion",
        "legendary_hunt",
        "tmhm_hunt",
        "top_trainers",
        "living_legend",
    ]
    default = {"champion"}

    def __init__(self, value: typing.Any = None):
        if isinstance(value, str):
            super().__init__({value.lower()})
        elif isinstance(value, (list, set, tuple)):
            super().__init__({str(v).lower() for v in value})
        else:
            super().__init__(value or self.default)


class TopTrainersRequired(Range):
    """Number of top trainers required to defeat when 'top_trainers' is an active goal (1 to 8)."""
    display_name = "Top Trainers Required"
    range_start = 1
    range_end = 8
    default = 5


class TopTrainersAllowed(OptionSet):
    """Allowed top trainers / superbosses that count towards the 'top_trainers' goal."""
    display_name = "Top Trainers Allowed"
    valid_keys = [
        "ghetsis",
        "cynthia",
        "alder",
        "gamefreak_morimoto",
        "n",
        "colress",
        "league_rematch",
        "benga",
    ]
    default = [
        "ghetsis",
        "cynthia",
        "alder",
        "gamefreak_morimoto",
        "n",
        "colress",
        "league_rematch",
        "benga",
    ]


class TmhmHuntCount(Range):
    """Number of TMs and HMs required to collect when 'tmhm_hunt' is an active goal (0 to 101; 95 TMs + 6 HMs)."""
    display_name = "TM/HM Hunt Required"
    range_start = 0
    range_end = 101
    default = 60


class LegendaryHuntRequired(Range):
    """Number of legendary encounter locations required to clear when 'legendary_hunt' is an active goal (1 to 18)."""
    display_name = "Legendaries Required"
    range_start = 1
    range_end = 18
    default = 3


class LegendaryHuntAllowed(OptionSet):
    """Allowed legendary encounter locations that count towards the 'legendary_hunt' goal."""
    display_name = "Legendaries Allowed"
    valid_keys = [
        "volcarona",
        "haxorus",
        "cobalion",
        "virizion",
        "terrakion",
        "kyurem",
        "zekrom",
        "reshiram",
        "mesprit",
        "azelf",
        "uxie",
        "heatran",
        "cresselia",
        "regirock",
        "registeel",
        "regice",
        "regigigas",
        "latios_latias",
    ]
    default = [
        "volcarona",
        "haxorus",
        "cobalion",
        "virizion",
        "terrakion",
        "kyurem",
        "zekrom",
        "reshiram",
        "mesprit",
        "azelf",
        "uxie",
        "heatran",
        "cresselia",
        "regirock",
        "registeel",
        "regice",
        "regigigas",
        "latios_latias",
    ]


class WorldLeaders(Toggle):
    """
    Spawn Gen 1-4 Gym Leaders and Champions as overworld boss encounters across Unova,
    each awarding a post-battle gift (when Shuffle NPC Gifts is enabled) and prioritised in Trainersanity.
    Each regional Champion (Blue, Lance, Steven & Wallace, and Cynthia) requires defeating all 8 of their region's Gym Leaders,
    and Red in Nature Preserve requires defeating the number of regional Champions set by `living_legend_champions_required` (1 to 4).
    """
    display_name = "World Leaders"
    default = False


class LivingLegendChampionsRequired(Range):
    """Number of regional Champions required to challenge Red in Nature Preserve when World Leaders or the 'living_legend' goal is active (1 to 4)."""
    display_name = "Living Legend Champions Required"
    range_start = 1
    range_end = 4
    default = 4


class LocalFillerPercentage(Range):
    """
    Percentage of distinct filler items forced to stay in your own world (0 to 100).
    Adds a proportional subset of filler item types to your local_items pool.
    """
    display_name = "Local Filler Percentage"
    range_start = 0
    range_end = 100
    default = 0


@dataclass
class PokemonB2W2Options(PerGameCommonOptions):
    """Options container for Pokémon Black 2 and White 2 Archipelago randomizer."""
    # Version & Goals
    version: GameVersion
    goal: Goal
    world_leaders: WorldLeaders
    living_legend_champions_required: LivingLegendChampionsRequired
    top_trainers_required: TopTrainersRequired
    top_trainers_allowed: TopTrainersAllowed
    legendary_hunt_required: LegendaryHuntRequired
    legendary_hunt_allowed: LegendaryHuntAllowed
    tmhm_hunt: TmhmHuntCount

    # World & Logic
    extra_logic: ExtraLogic
    randomise_starting_town: RandomiseStartingTown
    starting_town_blacklist: StartingTownBlacklist
    flash_logic: FlashLogic
    dowsing_machine_logic: DowsingMachineLogic

    # Locations & Checks
    shuffle_overworld_items: ShuffleOverworldItems
    shuffle_npc_gifts: ShuffleNPCGifts
    hidden_items: HiddenItems
    habitat_list_checks: HabitatListChecks
    trainersanity: Trainersanity
    trainersanity_prioritise_bosses: TrainersanityPrioritiseBosses
    local_filler_percentage: LocalFillerPercentage

    # Pokémon Randomisation
    randomise_starter_pokemon: RandomiseStarterPokemon
    randomise_wild_pokemon: RandomiseWildPokemon
    wild_randomisation_blacklist: WildRandomisationBlacklist
    randomise_trainer_pokemon: RandomiseTrainerPokemon
    trainer_randomisation_blacklist: TrainerRandomisationBlacklist
    randomise_static_pokemon: RandomiseStaticPokemon
    randomise_legendary_pokemon: RandomiseLegendaryPokemon
    randomise_gift_pokemon: RandomiseGiftPokemon
    randomise_trade_pokemon: RandomiseTradePokemon
    weighted_bst: WeightedBST
    randomise_abilities: RandomiseAbilities
    randomise_level_up_movesets: RandomiseLevelUpMovesets

    # Levels & Difficulty
    difficulty: Difficulty
    adjust_levels: AdjustLevels
    modify_levels: ModifyLevels
    level_cap_type: LevelCapType
    level_cap_item_value: LevelCapItemValue
    progressive_level_cap: ProgressiveLevelCap
    auto_scale_acquired_pokemon: AutoScaleAcquiredPokemon

    # Rates & Economy
    exp_multiplier: ExpMultiplier
    exp_all: ExpAll
    catch_exp: CatchExp
    catch_rate_multiplier: CatchRateMultiplier
    guaranteed_catch: GuaranteedCatch
    shiny_rate: ShinyRate
    starting_money: StartingMoney
    better_marts: BetterMarts
    infinite_rare_candies: InfiniteRareCandies
    perma_repel: PermaRepel

    # Overworld & Exploration
    auto_run: AutoRun
    bike_everywhere: BikeEverywhere
    auto_dowsing: AutoDowsing
    blind_trainers: BlindTrainers
    talk_to_trainer_without_battling: TalkToTrainerWithoutBattling
    fast_fishing: FastFishing
    more_uncaught_encounters: MoreUncaughtEncounters
    all_pokemon_seen: AllPokemonSeen

    # Battle & Training
    battle_scene: BattleScene
    battle_style: BattleStyle
    guaranteed_escape: GuaranteedEscape
    fast_hp_bars: FastHPBars
    fast_level_up: FastLevelUp
    skip_move_confirmations: SkipMoveConfirmations
    skip_evolution: SkipEvolution
    tmhm_fully_compatible: TMHMFullyCompatible
    max_friendship: MaxFriendship
    fast_eggs: FastEggs
    skip_nicknames: SkipNicknames
    skip_dex_registration: SkipDexRegistration

    # Speed & Cutscenes
    instant_text: InstantText
    hold_a_turbo: HoldATurbo
    short_fanfares: ShortFanfares
    faster_story: FasterStory
    skip_pokestar_studios: SkipPokestarStudios
    skip_pwt: SkipPWT
    skip_join_avenue: SkipJoinAvenue
    skip_intro: SkipIntro
    living_room_starter: LivingRoomStarter
    check_log_filter: CheckLogFilter

    # Character, Cosmetics & Audio
    trainer_name: TrainerName
    rival_name: RivalName
    skip_intro_gender: SkipIntroGender
    randomise_back_sprite: RandomiseBackSprite
    coloured_item_balls: ColouredItemBalls
    randomise_music: RandomiseMusic
    remove_surf_bike_music: RemoveSurfBikeMusic
    low_hp_music: LowHPMusic
    gym_final_mon_music: GymFinalMonMusic

    # Unova Link
    memory_link: MemoryLink
    memory_link_starter: MemoryLinkStarter
    bw1_trainer_name: BW1TrainerName

    start_inventory_from_pool: StartInventoryPool


# WebHost RestrictedUnpickler requires Option __module__ to end with "options"
from Options import Option as _AP_Option

for _name, _obj in list(locals().items()):
    if isinstance(_obj, type) and issubclass(_obj, _AP_Option) and not _name.startswith("_"):
        if getattr(_obj, "__module__", "").startswith("worlds.pokemon_b2w2"):
            _obj.__module__ = __name__
