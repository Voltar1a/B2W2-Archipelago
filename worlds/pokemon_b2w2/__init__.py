from __future__ import annotations

import json
import os
import pkgutil
from collections.abc import Mapping
from typing import Any, ClassVar

import settings
from BaseClasses import MultiWorld, ItemClassification
from Options import Accessibility
from worlds.AutoWorld import WebWorld, World

from . import bizhawk_client, rom
from .groups import get_item_groups, get_location_groups
from .items import ITEM_NAME_TO_ID, ITEM_TABLE, PokemonB2W2Item
from .locations import LOCATION_NAME_TO_ID, LOCATION_ID_TO_FLAG
from .options import PokemonB2W2Options
from .options.groups import option_groups
from .regions import create_regions_and_locations, check_goal_completion
from .rom import PokemonB2W2Patch, PokemonB2Patch, PokemonW2Patch

def _load_world_version() -> str:
    data = None
    try:
        raw = pkgutil.get_data(__name__, "archipelago.json")
        if raw:
            data = json.loads(raw.decode("utf-8"))
    except Exception:
        pass
    if data is None:
        try:
            with open(os.path.join(os.path.dirname(__file__), "archipelago.json"), "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return "0.2.0"
    base = str(data["world_version"])
    pre = str(data.get("prerelease") or "").strip()
    return f"{base}-{pre}" if pre else base


APWORLD_VERSION = _load_world_version()
_CACHED_MAP_ID_TO_NAME: dict[str, str] | None = None

bizhawk_client.register_client()


class PokemonB2W2Settings(settings.Group):

    class PokemonBlack2RomFile(settings.UserFilePath):
        # File name of your Pokémon Black 2 version ROM
        description = "Pokemon Black 2 Version ROM"
        copy_to = "PokemonBlack2.nds"

        @classmethod
        def validate(cls, path: str) -> None:
            rom.validate("black2", path)

    class PokemonWhite2RomFile(settings.UserFilePath):
        # File name of your Pokémon White 2 version ROM
        description = "Pokemon White 2 Version ROM"
        copy_to = "PokemonWhite2.nds"

        @classmethod
        def validate(cls, path: str) -> None:
            rom.validate("white2", path)

    black2_rom: PokemonBlack2RomFile = PokemonBlack2RomFile(PokemonBlack2RomFile.copy_to)
    white2_rom: PokemonWhite2RomFile = PokemonWhite2RomFile(PokemonWhite2RomFile.copy_to)


class PokemonB2W2WebWorld(WebWorld):
    theme = "ocean"
    rich_text_options_doc = True
    option_groups = option_groups


class PokemonB2W2World(World):
    """
    Explore the Unova region two years after the events of Black and White!
    New areas, new story, new characters!
    """
    game = "Pokemon Black 2 and White 2"
    options_dataclass = PokemonB2W2Options
    options: PokemonB2W2Options
    topology_present = True
    ut_can_gen_without_yaml: ClassVar[bool] = True
    web = PokemonB2W2WebWorld()

    item_name_to_id = ITEM_NAME_TO_ID
    location_name_to_id = LOCATION_NAME_TO_ID
    item_name_groups = get_item_groups()
    location_name_groups = get_location_groups()
    settings_key = "pokemon_b2w2_settings"
    settings: ClassVar[PokemonB2W2Settings]

    def __init__(self, multiworld: MultiWorld, player: int):
        super().__init__(multiworld, player)

    def generate_early(self) -> None:
        passthrough = getattr(self.multiworld, "re_gen_passthrough", {}).get(self.game)
        if isinstance(passthrough, dict):
            if "starting_day" in passthrough:
                self.starting_day = int(passthrough["starting_day"])
            if "starting_season" in passthrough:
                self.starting_season = int(passthrough["starting_season"])
            if "starting_town" in passthrough and isinstance(passthrough["starting_town"], str):
                self.starting_town = passthrough["starting_town"]
            pt_opts = passthrough.get("options") if isinstance(passthrough.get("options"), dict) else passthrough
            if isinstance(pt_opts, dict):
                for opt_name in (
                    "version",
                    "goal",
                    "top_trainers_required",
                    "top_trainers_allowed",
                    "world_leaders",
                    "living_legend_champions_required",
                    "tmhm_hunt",
                    "legendary_hunt_required",
                    "legendary_hunt_allowed",
                    "shuffle_overworld_items",
                    "shuffle_npc_gifts",
                    "hidden_items",
                    "habitat_list_checks",
                    "trainersanity",
                    "trainersanity_prioritise_bosses",
                    "extra_logic",
                    "randomise_starting_town",
                    "starting_town_blacklist",
                    "flash_logic",
                    "dowsing_machine_logic",
                    "level_cap_type",
                    "level_cap_item_value",
                    "progressive_level_cap",
                    "infinite_rare_candies",
                    "adjust_levels",
                    "modify_levels",
                ):
                    if opt_name in pt_opts and hasattr(self.options, opt_name):
                        cur_opt = getattr(self.options, opt_name)
                        val = pt_opts[opt_name]
                        if hasattr(cur_opt, "range_start") and hasattr(cur_opt, "range_end") and isinstance(val, int):
                            val = max(cur_opt.range_start, min(cur_opt.range_end, val))
                        setattr(self.options, opt_name, type(cur_opt).from_any(val))

        if not hasattr(self, "starting_day"):
            self.starting_day = self.random.choice(range(7))
        if not hasattr(self, "starting_season"):
            self.starting_season = self.random.choice(range(4))
        if not hasattr(self, "starting_town"):
            from .patch.starting_town import (
                DEFAULT_STARTING_TOWN,
                MAIN_STORY_TOWNS,
                TOWN_LIST,
            )
            if bool(getattr(getattr(self.options, "randomise_starting_town", None), "value", False)):
                extra_tier = int(getattr(getattr(self.options, "extra_logic", None), "value", 0))
                use_extra = extra_tier >= 2
                pool = list(TOWN_LIST if use_extra else MAIN_STORY_TOWNS)
                bl_opt = getattr(self.options, "starting_town_blacklist", None)
                blacklist = {str(t).casefold() for t in (bl_opt.value if bl_opt is not None else ())}
                valid_towns = [t for t in pool if t.casefold() not in blacklist] or pool
                self.starting_town = self.random.choice(valid_towns)
            else:
                self.starting_town = DEFAULT_STARTING_TOWN
        if self.starting_town != "Aspertia City":
            if hasattr(self.options, "living_room_starter"):
                # Guarantee the player receives their starter inside Player's House before exiting into another town
                self.options.living_room_starter.value = 1

        # Validate non-empty goals and allowed target sets
        goal_opt = getattr(self.options, "goal", None)
        active_goals = (
            set(goal_opt.value)
            if (goal_opt is not None and hasattr(goal_opt, "value") and isinstance(goal_opt.value, set))
            else set()
        )
        if "living_legend" in active_goals and not getattr(self.options.world_leaders, "value", 0):
            self.options.world_leaders.value = 1
        if goal_opt is not None and not active_goals:
            goal_opt.value = {"champion"}
            active_goals = {"champion"}

        # tmhm_hunt requires many interchangeable TMs/HMs; minimal accessibility can
        # discard region-unlocking items and trap fill in a pocket smaller than tmhm_hunt
        if "tmhm_hunt" in active_goals:
            tmhm_opt = getattr(self.options, "tmhm_hunt", None)
            tmhm_target = int(tmhm_opt.value) if tmhm_opt is not None else 60
            acc_opt = getattr(self.options, "accessibility", None)
            if tmhm_target > 0 and acc_opt is not None and acc_opt.value == Accessibility.option_minimal:
                acc_opt.value = Accessibility.option_full

        # Guarantee enough check locations exist for all progression items (and all 95 TMs when needed)
        ow_on = bool(getattr(getattr(self.options, "shuffle_overworld_items", None), "value", True))
        gifts_on = bool(getattr(getattr(self.options, "shuffle_npc_gifts", None), "value", True))
        hid_on = bool(getattr(getattr(self.options, "hidden_items", None), "value", False))
        dowsing_val = int(getattr(getattr(self.options, "dowsing_machine_logic", None), "value", 0))
        hid_s0 = hid_on and dowsing_val == 2  # only not_required allows hidden items in Sphere 0
        ts_cnt = int(getattr(getattr(self.options, "trainersanity", None), "value", 0))
        lc_type = int(getattr(getattr(self.options, "level_cap_type", None), "value", 0))
        lc_val = int(getattr(getattr(self.options, "level_cap_item_value", None), "value", 2))
        min_ts = 350 if "tmhm_hunt" in active_goals else 150
        if lc_type in (2, 3) and lc_val <= 3:
            min_ts = max(min_ts, 200)
        if not ow_on and not gifts_on and not hid_s0 and ts_cnt < min_ts:
            if hasattr(self.options, "shuffle_overworld_items"):
                self.options.shuffle_overworld_items.value = 1
        elif self.starting_town != "Aspertia City" and not ow_on and not gifts_on:
            # Ensure the random starting town has immediate sphere-0 checks
            if hasattr(self.options, "shuffle_overworld_items"):
                self.options.shuffle_overworld_items.value = 1

        # Apply local_filler_percentage by marking a proportional subset of distinct filler items as local
        local_filler_pct = int(getattr(getattr(self.options, "local_filler_percentage", None), "value", 0))
        if local_filler_pct > 0 and hasattr(self.options, "local_items"):
            non_local = getattr(getattr(self.options, "non_local_items", None), "value", set()) or set()
            filler_pool = [i for i in self._get_filler_items() if i not in non_local]
            if filler_pool:
                count = round(len(filler_pool) * min(100, local_filler_pct) / 100)
                if count >= len(filler_pool):
                    chosen_local = filler_pool
                elif count > 0:
                    chosen_local = self.random.sample(filler_pool, count)
                else:
                    chosen_local = []
                self.options.local_items.value.update(chosen_local)

        # Clamp goal requirement counts and fill empty allowed sets with a random target
        top_allowed = getattr(self.options, "top_trainers_allowed", None)
        top_req = getattr(self.options, "top_trainers_required", None)
        if top_allowed is not None and top_req is not None:
            if not top_allowed.value and "top_trainers" in active_goals:
                top_allowed.value = {self.random.choice(sorted(top_allowed.valid_keys))}
            allowed_count = len(top_allowed.value)
            if allowed_count > 0 and top_req.value > allowed_count:
                top_req.value = allowed_count

        leg_allowed = getattr(self.options, "legendary_hunt_allowed", None)
        leg_req = getattr(self.options, "legendary_hunt_required", None)
        if leg_allowed is not None and leg_req is not None:
            if not leg_allowed.value and "legendary_hunt" in active_goals:
                leg_allowed.value = {self.random.choice(sorted(leg_allowed.valid_keys))}
            allowed_count = len(leg_allowed.value)
            if allowed_count > 0 and leg_req.value > allowed_count:
                leg_req.value = allowed_count

        # Pull starting inventory from the pool
        start_inv = getattr(self.options, "start_inventory", None)
        start_inv_pool = getattr(self.options, "start_inventory_from_pool", None)
        if start_inv and getattr(start_inv, "value", None) and start_inv_pool is not None:
            for item_name, count in list(start_inv.value.items()):
                start_inv_pool.value[item_name] = start_inv_pool.value.get(item_name, 0) + count
            start_inv.value.clear()

    @staticmethod
    def interpret_slot_data(slot_data: dict[str, Any]) -> dict[str, Any]:
        return slot_data

    def create_regions(self) -> None:
        create_regions_and_locations(self)
        self.multiworld.completion_condition[self.player] = lambda state: check_goal_completion(state, self.player, self)

    def _get_active_goals(self) -> set[str]:
        goal_val = getattr(self.options, "goal", None)
        if hasattr(goal_val, "value") and isinstance(goal_val.value, set):
            return set(goal_val.value)
        if hasattr(goal_val, "current_key"):
            return {goal_val.current_key}
        if isinstance(goal_val, (list, set, tuple)):
            return set(goal_val)
        return {"champion"}

    def _is_postgame_removed(self) -> bool:
        active_goals = self._get_active_goals()
        extra_tier = int(getattr(getattr(self.options, "extra_logic", None), "value", 0))
        return bool(active_goals) and active_goals.issubset({"champion", "iris"}) and extra_tier < 2

    def _build_item_class_overrides(self) -> dict[str, ItemClassification]:
        active_goals = self._get_active_goals()
        extra_tier = int(getattr(getattr(self.options, "extra_logic", None), "value", 0))
        postgame_removed = bool(active_goals) and active_goals.issubset({"champion", "iris"}) and extra_tier < 2

        leg_hunt_on = "legendary_hunt" in active_goals
        if leg_hunt_on:
            from .regions.roadblocks import _DEFAULT_LEGENDARIES
            leg_opt = getattr(self.options, "legendary_hunt_allowed", None)
            allowed_legs = (
                set(leg_opt.value)
                if (leg_opt is not None and hasattr(leg_opt, "value") and leg_opt.value)
                else set(_DEFAULT_LEGENDARIES)
            )
        else:
            allowed_legs = set()

        flash_opt = getattr(self.options, "flash_logic", None)
        flash_on = True if flash_opt is None else bool(flash_opt.value)
        sf_on = bool(getattr(getattr(self.options, "world_leaders", None), "value", False)) or ("living_legend" in active_goals)
        gifts_opt = getattr(self.options, "shuffle_npc_gifts", None)
        gifts_on = True if gifts_opt is None else bool(gifts_opt.value)
        hab_opt = getattr(self.options, "habitat_list_checks", None)
        hab_on = True if hab_opt is None else bool(hab_opt.value)
        inf_candy = getattr(self.options, "infinite_rare_candies", None)
        hidden_opt = getattr(self.options, "hidden_items", None)
        dowsing_opt = getattr(self.options, "dowsing_machine_logic", None)
        ts_opt = getattr(self.options, "trainersanity", None)

        prog = ItemClassification.progression
        prog_sb = ItemClassification.progression_skip_balancing
        prog_deprio_sb = getattr(ItemClassification, "progression_deprioritized_skip_balancing", prog_sb)
        useful = ItemClassification.useful
        filler = ItemClassification.filler

        tms_are_prog = ("tmhm_hunt" in active_goals) or gifts_on
        self._tms_are_prog = tms_are_prog

        has_main_el = (extra_tier & 1) != 0
        has_post_el = (extra_tier & 2) != 0
        overrides: dict[str, ItemClassification] = {
            "TM70 Flash": prog if flash_on else (prog_deprio_sb if tms_are_prog else useful),
            "Member Card": prog if has_main_el else filler,
            "Vs. Recorder": prog if has_main_el else filler,
            "S.S. Ticket": prog if has_main_el else filler,
            "Explorer Kit": prog if has_post_el else filler,
            "Storage Key": prog if has_post_el else filler,
            "Enigma Stone": prog if has_post_el else filler,
            "Parcel": prog if has_post_el else filler,
            "Rule Book": prog if has_post_el else filler,
            "GB Sounds": prog if has_post_el else filler,
            "Machine Part": prog if has_post_el else filler,
            "Journal": prog if has_post_el else filler,
            "Pass": filler,
            "Card Key": filler,
            "Liberty Pass": prog if (has_main_el and sf_on) else filler,
            "Magma Stone": prog if (leg_hunt_on and "heatran" in allowed_legs) else filler,
            "Lunar Wing": prog if (leg_hunt_on and "cresselia" in allowed_legs) else filler,
            "Iron Key": prog if (leg_hunt_on and bool(allowed_legs & {"registeel", "registeel_regice", "regigigas"})) else filler,
            "Iceberg Key": prog if (leg_hunt_on and bool(allowed_legs & {"regice", "registeel_regice", "regigigas"})) else filler,
            "Level Cap Upgrade": (
                getattr(ItemClassification, "progression_deprioritized_skip_balancing", prog)
                if int(getattr(getattr(self.options, "level_cap_type", None), "value", 0)) in (2, 3)
                else useful
            ),
            "Permit": prog,
            "Light Stone": filler if postgame_removed else prog,
            "Dark Stone": filler if postgame_removed else prog,
            "Grubby Hanky": filler if (postgame_removed or not gifts_on) else prog,
            "Super Rod": prog if (not postgame_removed and gifts_on) else useful,
            "Monday": filler,
            "Tuesday": filler,
            "Friday": filler,
            "Sunday": filler if (postgame_removed or not gifts_on) else prog,
            "Wednesday": filler if (postgame_removed or not gifts_on) else prog,
            "Thursday": filler if (postgame_removed or not gifts_on) else prog,
            "Saturday": filler if (postgame_removed or not gifts_on) else prog,
        }
        if (extra_tier & 1) != 0:
            overrides["TM94 Rock Smash"] = prog
        if inf_candy is not None and inf_candy.value:
            overrides["Rare Candy"] = filler
        if (hidden_opt is not None and not hidden_opt.value) or (
            dowsing_opt is not None and int(dowsing_opt.value) == 2
        ):
            overrides["Dowsing Machine"] = useful
        if ts_opt is not None and ts_opt.value:
            overrides["Prop Case"] = prog
        return overrides

    def create_item(self, name: str) -> PokemonB2W2Item:
        info = ITEM_TABLE[name]
        overrides = getattr(self, "_item_class_overrides", None)
        if overrides is None:
            overrides = self._build_item_class_overrides()
            self._item_class_overrides = overrides
        classification = overrides.get(name)
        if classification is None:
            classification = info.classification
            if self._tms_are_prog and name.startswith("TM") and classification == ItemClassification.useful:
                classification = getattr(
                    ItemClassification,
                    "progression_deprioritized_skip_balancing",
                    ItemClassification.progression_skip_balancing,
                )
        return PokemonB2W2Item(name, classification, info.ap_id, self.player)

    _FILLER_ITEMS: tuple[str, ...] = (
        "Potion",
        "Super Potion",
        "Hyper Potion",
        "Full Restore",
        "Revive",
        "Full Heal",
        "Parlyz Heal",
        "Antidote",
        "Awakening",
        "Burn Heal",
        "Ether",
        "Max Ether",
        "Elixir",
        "HP Up",
        "Protein",
        "Iron",
        "Carbos",
        "Calcium",
        "Zinc",
        "Poké Ball",
        "Great Ball",
        "Ultra Ball",
        "Net Ball",
        "Dusk Ball",
        "Quick Ball",
        "Timer Ball",
        "Repel",
        "Super Repel",
        "Max Repel",
        "Escape Rope",
        "Rare Candy",
        "PP Up",
        "Heart Scale",
        "Nugget",
        "Big Pearl",
        "Star Piece",
        "Oran Berry",
        "Cheri Berry",
        "Pecha Berry",
        "Sitrus Berry",
        "Lum Berry",
    )

    def _get_filler_items(self) -> tuple[str, ...]:
        inf_candy = bool(getattr(getattr(self.options, "infinite_rare_candies", None), "value", False))
        inf_repel = bool(getattr(getattr(self.options, "perma_repel", None), "value", False))
        excluded: set[str] = set()
        if inf_candy:
            excluded.add("Rare Candy")
        if inf_repel:
            excluded.update(("Repel", "Super Repel", "Max Repel"))
        if not excluded:
            return self._FILLER_ITEMS
        return tuple(item for item in self._FILLER_ITEMS if item not in excluded)

    def get_filler_item_name(self) -> str:
        return self.random.choice(self._get_filler_items())

    def create_items(self) -> None:
        item_pool: list[PokemonB2W2Item] = []

        # Core progression badges and key items
        badge_names = [
            "Basic Badge",
            "Toxic Badge",
            "Insect Badge",
            "Bolt Badge",
            "Quake Badge",
            "Jet Badge",
            "Legend Badge",
            "Wave Badge",
        ]
        for b in badge_names:
            item_pool.append(self.create_item(b))

        other_progression_items = [
            "Dowsing Machine",
            "Bicycle",
            "Super Rod",
            "HM01 Cut",
            "HM02 Fly",
            "HM03 Surf",
            "HM04 Strength",
            "HM05 Waterfall",
            "HM06 Dive",
            "Colress MCHN",
            "Plasma Card",
            "DNA Splicers",
            "Lunar Wing",
            "Magma Stone",
            "Permit",
            "TM70 Flash",
            "Grubby Hanky",
        ]
        extra_tier = int(getattr(getattr(self.options, "extra_logic", None), "value", 0))
        if (extra_tier & 1) != 0:
            other_progression_items.extend([
                "Vs. Recorder",
                "S.S. Ticket",
                "Member Card",
                "TM94 Rock Smash",
            ])
            sf_on = bool(getattr(getattr(self.options, "world_leaders", None), "value", False)) or (
                "living_legend" in (getattr(getattr(self.options, "goal", None), "value", set()) or set())
            )
            if sf_on:
                other_progression_items.append("Liberty Pass")
        if (extra_tier & 2) != 0:
            other_progression_items.extend([
                "Machine Part",
                "Journal",
                "Explorer Kit",
                "Storage Key",
                "Enigma Stone",
                "Parcel",
                "Rule Book",
                "GB Sounds",
            ])
        other_progression_items.extend(["Dark Stone", "Light Stone"])
        ts_opt = getattr(self.options, "trainersanity", None)
        if ts_opt is not None and ts_opt.value:
            other_progression_items.append("Prop Case")
        for item_name in other_progression_items:
            item_pool.append(self.create_item(item_name))

        # Day of the week progression handling
        days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        if not hasattr(self, "starting_day"):
            self.starting_day = self.random.choice(range(7))
        starting_day_name = days[self.starting_day]

        self.multiworld.push_precollected(self.create_item(starting_day_name))
        for day_idx, d_name in enumerate(days):
            if day_idx != self.starting_day:
                item_pool.append(self.create_item(d_name))

        # Seasons progression handling
        seasons = ["Spring", "Summer", "Autumn", "Winter"]
        if not hasattr(self, "starting_season"):
            self.starting_season = self.random.choice(range(4))
        starting_season_name = seasons[self.starting_season]

        self.multiworld.push_precollected(self.create_item(starting_season_name))
        for s_idx, s_name in enumerate(seasons):
            if s_idx != self.starting_season:
                item_pool.append(self.create_item(s_name))

        # Unova Link Regi Chamber Keys (Rock Peak is unlocked from start; Iron & Iceberg Keys in pool)
        item_pool.append(self.create_item("Iron Key"))
        item_pool.append(self.create_item("Iceberg Key"))

        unfilled_count = len(self.multiworld.get_unfilled_locations(self.player))

        # TMs (skip any already added to progression) - placed before useful/level-cap items
        # because tmhm_hunt and Mistralton's 95-TM collector gift require all 95 TMs in the pool
        from .items.tms import TM_ITEM_TABLE
        prog_set = set(other_progression_items)
        for tm_name in TM_ITEM_TABLE:
            if tm_name not in prog_set and len(item_pool) < unfilled_count:
                item_pool.append(self.create_item(tm_name))

        # Level Cap Upgrade items when level_cap_type is 'items' (2) or 'items_badge_gated' (3)
        lc_type = int(getattr(getattr(self.options, "level_cap_type", None), "value", 0))
        self._level_cap_upgrades_placed = 0
        if lc_type in (2, 3):
            import math
            prog_caps = getattr(getattr(self.options, "progressive_level_cap", None), "value", None)
            if not isinstance(prog_caps, (list, tuple)) or len(prog_caps) != 9:
                prog_caps = [13, 18, 24, 30, 33, 39, 48, 51, 59]
            item_val = max(1, int(getattr(getattr(self.options, "level_cap_item_value", None), "value", 2)))
            num_upgrades = math.ceil(max(0, int(prog_caps[-1]) - int(prog_caps[0])) / item_val)
            for _ in range(num_upgrades):
                if len(item_pool) < unfilled_count:
                    item_pool.append(self.create_item("Level Cap Upgrade"))
                    self._level_cap_upgrades_placed += 1

        # Useful items: training/EV gear, evolution stones & items, held battle items
        useful_items = [
            "Medal Box",
            "Exp. Share",
            "Lucky Egg",
            "Amulet Coin",
            "Soothe Bell",
            "Macho Brace",
            "Power Bracer",
            "Power Belt",
            "Power Lens",
            "Power Band",
            "Power Anklet",
            "Power Weight",
            "Sun Stone",
            "Moon Stone",
            "Fire Stone",
            "Thunderstone",
            "Water Stone",
            "Leaf Stone",
            "Shiny Stone",
            "Dusk Stone",
            "Dawn Stone",
            "Oval Stone",
            "King's Rock",
            "Metal Coat",
            "Dragon Scale",
            "Up-Grade",
            "DeepSeaTooth",
            "DeepSeaScale",
            "Protector",
            "Electirizer",
            "Magmarizer",
            "Dubious Disc",
            "Reaper Cloth",
            "Razor Claw",
            "Razor Fang",
            "Prism Scale",
            "Leftovers",
            "Choice Band",
            "Choice Specs",
            "Choice Scarf",
            "Life Orb",
            "Focus Sash",
            "Eviolite",
            "Rocky Helmet",
            "Expert Belt",
            "Muscle Band",
            "Wise Glasses",
            "Scope Lens",
            "Quick Claw",
            "Shell Bell",
            "Light Clay",
            "Black Sludge",
            "Toxic Orb",
            "Flame Orb",
            "Air Balloon",
        ]
        for item_name in useful_items:
            if len(item_pool) < unfilled_count:
                item_pool.append(self.create_item(item_name))

        # Fill remaining locations with repeating filler items
        filler_items = self._get_filler_items()
        idx = 0
        while len(item_pool) < unfilled_count:
            item_pool.append(self.create_item(filler_items[idx % len(filler_items)]))
            idx += 1

        self.multiworld.itempool.extend(item_pool[:unfilled_count])

    def set_rules(self) -> None:
        pass

    def generate_output(self, output_directory: str) -> None:
        server = ""
        if getattr(self.multiworld, "server_address", None):
            server = str(self.multiworld.server_address).strip()

        ver = getattr(self.options, "version", 0)
        ver_val = ver.value if hasattr(ver, "value") else ver
        if ver_val == 0:
            patch_cls = PokemonB2Patch
        elif ver_val == 1:
            patch_cls = PokemonW2Patch
        else:
            patch_cls = PokemonB2W2Patch

        patch = patch_cls(
            os.path.join(
                output_directory,
                f"{self.multiworld.get_out_file_name_base(self.player)}{patch_cls.patch_file_ending}",
            ),
            player=self.player,
            player_name=self.player_name,
            world=self,
            server=server,
        )
        patch.write()

    def _compute_level_scaling_data(self) -> tuple[dict[str, list[int]], dict[str, int], int]:
        cached = getattr(self, "_level_scaling_data", None)
        if cached is not None:
            return cached

        from collections import deque
        from BaseClasses import Entrance

        B2W2_CAPS = [13, 18, 24, 30, 33, 39, 48, 51, 59]
        B2W2_BADGE_NAMES = {
            "Basic Badge",
            "Toxic Badge",
            "Insect Badge",
            "Bolt Badge",
            "Quake Badge",
            "Jet Badge",
            "Legend Badge",
            "Wave Badge",
        }

        player_regions = {
            r.name: r
            for r in self.multiworld.get_regions(self.player)
        }
        start_town = getattr(self, "starting_town", "Aspertia City")
        zero_cost_hub = {"Menu", start_town}

        # Graph 0-1 BFS distances from Aspertia City (used for *_by_distance and fallback)
        region_distances: dict[str, int] = {}
        dq_g: deque[str] = deque()
        for hub_r in zero_cost_hub:
            if hub_r in player_regions:
                region_distances[hub_r] = 0
                dq_g.append(hub_r)
        while dq_g:
            u = dq_g.popleft()
            d_u = region_distances[u]
            reg_u = player_regions.get(u)
            if not reg_u:
                continue
            u_base = u.split(" - ")[0]
            for ex in reg_u.exits:
                if not ex.connected_region:
                    continue
                v = ex.connected_region.name
                if v not in player_regions:
                    continue
                v_base = v.split(" - ")[0]
                w_edge = (
                    0
                    if (u in zero_cost_hub or v in zero_cost_hub or "Gate" in u or "Gate" in v or u_base == v_base)
                    else 1
                )
                if d_u + w_edge < region_distances.get(v, 999999):
                    region_distances[v] = d_u + w_edge
                    if w_edge == 0:
                        dq_g.appendleft(v)
                    else:
                        dq_g.append(v)

        max_region_distance = max(region_distances.values(), default=1) or 1

        # Skip the full multiworld.get_spheres() sweep when sphere scaling is not enabled
        lc_type = int(getattr(getattr(self.options, "level_cap_type", None), "value", 0))
        sphere_cap_on = (lc_type == 4)
        adj_lvls = getattr(getattr(self.options, "adjust_levels", None), "value", ()) or ()
        need_spheres = sphere_cap_on or ("Wild by sphere" in adj_lvls) or ("Trainer by sphere" in adj_lvls)
        if not need_spheres:
            self._level_scaling_data = ({}, region_distances, max_region_distance, [])
            return self._level_scaling_data

        # Progression sphere indices via multiworld.get_spheres()
        spheres: list[set[Any]] = []
        try:
            spheres = list(self.multiworld.get_spheres())
        except Exception:
            spheres = []

        sphere_distances: dict[str, int] = {
            r: 0 for r in zero_cost_hub if r in player_regions
        }
        for dist, sphere in enumerate(spheres):
            for loc in sphere:
                if loc.player != self.player:
                    continue
                reg = loc.parent_region
                if reg and reg.name not in sphere_distances:
                    sphere_distances[reg.name] = dist

        max_sphere = max(len(spheres) - 1, 1)

        # Relax sphere indices across un-gated entrances
        changed = True
        while changed:
            changed = False
            for reg_name, reg_obj in player_regions.items():
                if reg_name not in sphere_distances:
                    continue
                s_u = sphere_distances[reg_name]
                for ex in reg_obj.exits:
                    if ex.connected_region and ex.access_rule is Entrance.access_rule:
                        v_name = ex.connected_region.name
                        if v_name in player_regions and s_u < sphere_distances.get(v_name, 999999):
                            sphere_distances[v_name] = s_u
                            changed = True

        # Fill any unvisited region proportionally from graph distance
        for reg_name, graph_d in region_distances.items():
            if reg_name not in sphere_distances:
                sphere_distances[reg_name] = round(graph_d * max_sphere / max_region_distance)

        # Gate-depth 0-1 BFS from starting_town: minimum number of gated/key-item entrances
        from BaseClasses import CollectionState
        from .items import PROGRESSION_ITEM_TABLE

        full_state = CollectionState(self.multiworld)
        for _item_name in PROGRESSION_ITEM_TABLE:
            full_state.collect(self.create_item(_item_name), prevent_sweep=True)
        full_state.collect(self.create_item("Prop Case"), prevent_sweep=True)
        full_state.sweep_for_advancements()

        gate_depth: dict[str, int] = {}
        dq_gate: deque[str] = deque()
        for hub_r in zero_cost_hub:
            if hub_r in player_regions:
                gate_depth[hub_r] = 0
                dq_gate.append(hub_r)
        while dq_gate:
            u = dq_gate.popleft()
            g_u = gate_depth[u]
            reg_u = player_regions.get(u)
            if not reg_u:
                continue
            for ex in reg_u.exits:
                if not ex.connected_region:
                    continue
                v = ex.connected_region.name
                if v not in player_regions:
                    continue
                is_gated = ex.access_rule is not Entrance.access_rule
                if is_gated and not ex.access_rule(full_state):
                    continue
                w_gate = 1 if is_gated else 0
                if g_u + w_gate < gate_depth.get(v, 999999):
                    gate_depth[v] = g_u + w_gate
                    if w_gate == 0:
                        dq_gate.appendleft(v)
                    else:
                        dq_gate.append(v)

        max_gate_depth = max(gate_depth.values(), default=1) or 1
        for reg_name, graph_d in region_distances.items():
            if reg_name not in gate_depth:
                gate_depth[reg_name] = round(graph_d * max_gate_depth / max_region_distance)

        # Group regions by non-empty B2W2 sphere so empty multiworld spheres advance levels by 0,
        regs_by_sphere: dict[int, set[str]] = {}
        for reg_name, s_idx in sphere_distances.items():
            regs_by_sphere.setdefault(s_idx, set()).add(reg_name)

        START_LVL = 5
        END_LVL = 66
        ordered_spheres = sorted(regs_by_sphere.keys())
        sphere_rank_map = {s_idx: rank for rank, s_idx in enumerate(ordered_spheres)}
        max_sphere_rank = max(len(ordered_spheres) - 1, 1)

        def _region_score(r_name: str) -> float:
            s_norm = sphere_rank_map.get(sphere_distances.get(r_name, 0), 0) / max_sphere_rank
            g_norm = gate_depth.get(r_name, 0) / max_gate_depth
            h_norm = region_distances.get(r_name, 0) / max_region_distance
            return 0.35 * s_norm + 0.45 * g_norm + 0.20 * h_norm

        ow_scores: dict[str, float] = {
            r_name: _region_score(r_name)
            for r_name in player_regions
            if " - " not in r_name and r_name in sphere_distances
        }
        min_sc = min(ow_scores.values(), default=0.0)
        max_sc = max(ow_scores.values(), default=1.0)
        sc_span = max(1e-9, max_sc - min_sc)

        def _score_to_lvl(sc: float) -> int:
            norm = max(0.0, min(1.0, (sc - min_sc) / sc_span))
            return START_LVL + round(norm * (END_LVL - START_LVL))

        region_caps: dict[str, list[int]] = {}
        for r_name, sc in ow_scores.items():
            reg_normal_lvl = _score_to_lvl(sc)
            boss_ace_lvl = min(75, reg_normal_lvl + 4)
            region_caps[r_name] = [reg_normal_lvl, boss_ace_lvl]

        for r_name in player_regions:
            if " - " not in r_name or r_name not in sphere_distances:
                continue
            parent_name = r_name.split(" - ")[0]
            if (
                parent_name in region_caps
                and gate_depth.get(r_name) == gate_depth.get(parent_name)
                and sphere_distances.get(r_name) == sphere_distances.get(parent_name)
            ):
                reg_normal_lvl = region_caps[parent_name][0]
            else:
                reg_normal_lvl = _score_to_lvl(_region_score(r_name))
            boss_ace_lvl = min(75, reg_normal_lvl + 4)
            region_caps[r_name] = [reg_normal_lvl, boss_ace_lvl]

        # Build sphere_cap_milestones fallback table for older clients
        region_gating_items: frozenset[str] = frozenset({
            # Badges
            "Basic Badge", "Toxic Badge", "Insect Badge", "Bolt Badge",
            "Quake Badge", "Jet Badge", "Legend Badge", "Wave Badge",
            # Field HMs / TMs
            "HM01 Cut", "HM02 Fly", "HM03 Surf", "HM04 Strength",
            "HM05 Waterfall", "HM06 Dive", "TM70 Flash", "TM94 Rock Smash",
            # Seasons & Days
            "Spring", "Summer", "Autumn", "Winter",
            "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
            # Region-gating Key Items
            "Bicycle", "Card Key", "Colress MCHN", "DNA Splicers",
            "Dowsing Machine", "Enigma Stone", "Explorer Kit", "GB Sounds", "Iceberg Key", "Iron Key",
            "Journal", "Lunar Wing", "Machine Part", "Magma Stone", "Member Card",
            "Parcel", "Pass", "Permit", "Plasma Card", "Prop Case", "Rule Book",
            "S.S. Ticket", "Storage Key", "Super Rod",
            "Vs. Recorder",
        })
        sphere_cap_milestones: list[dict[str, Any]] = []
        cum_adv_items: dict[str, int] = {}
        prev_sphere_end = 0
        running_max = START_LVL + 4
        for s_idx in ordered_spheres:
            # Accumulate region-gating items from all spheres strictly before s_idx
            for sp_i in range(prev_sphere_end, min(s_idx, len(spheres))):
                for loc in spheres[sp_i]:
                    if (
                        loc.item is not None
                        and loc.item.player == self.player
                        and loc.item.advancement
                        and loc.item.code is not None
                        and loc.item.name in region_gating_items
                    ):
                        k_code = str(loc.item.code)
                        cum_adv_items[k_code] = cum_adv_items.get(k_code, 0) + 1
            prev_sphere_end = max(prev_sphere_end, s_idx)

            s_regs = regs_by_sphere[s_idx]
            sphere_max_boss = max(
                (region_caps[r][1] for r in s_regs if r in region_caps),
                default=START_LVL + 4,
            )
            running_max = max(running_max, sphere_max_boss)
            req_snapshot = dict(cum_adv_items)
            if sphere_cap_milestones and sphere_cap_milestones[-1]["req"] == req_snapshot:
                sphere_cap_milestones[-1]["cap"] = max(sphere_cap_milestones[-1]["cap"], running_max)
            else:
                sphere_cap_milestones.append({
                    "cap": running_max,
                    "req": req_snapshot,
                })

        self._level_scaling_data = (region_caps, region_distances, max_region_distance, sphere_cap_milestones)
        return self._level_scaling_data

    def fill_slot_data(self) -> Mapping[str, Any]:
        cached = getattr(self, "_cached_slot_data", None)
        if cached is not None:
            return cached

        trainer_checks = sorted(
            loc.address
            for loc in self.multiworld.get_locations(self.player)
            if loc.address is not None and 810000 <= loc.address < 820000
        )

        # Generate Pokemon locations mapping (encounter areas + statics)
        from .randomise.wild_tables import get_pokemon_locations
        is_w2 = (getattr(self.options.version, "current_key", "black2") == "white2")
        rand_wild = bool(self.options.randomise_wild_pokemon.value) if hasattr(self.options.randomise_wild_pokemon, "value") else False
        seed = getattr(self.multiworld, "seed", 0)
        poke_locs = get_pokemon_locations(
            is_white2=is_w2,
            randomise_wild=rand_wild,
            randomise_statics=False,
            seed=seed,
        )

        region_caps, region_distances, max_region_distance, sphere_cap_milestones = self._compute_level_scaling_data()
        lc_type = int(getattr(getattr(self.options, "level_cap_type", None), "value", 0))
        prog_caps = list(getattr(getattr(self.options, "progressive_level_cap", None), "value", [13, 18, 24, 30, 33, 39, 48, 51, 59]))

        self._cached_slot_data = {
            "apworld_version": APWORLD_VERSION,
            "version": getattr(self.options.version, "current_key", "black2"),
            "starting_day": getattr(self, "starting_day", 0),
            "starting_season": getattr(self, "starting_season", 0),
            "starting_town": getattr(self, "starting_town", "Aspertia City"),
            "goal": sorted(self.options.goal.value) if hasattr(self.options.goal, "value") and isinstance(self.options.goal.value, set) else [getattr(self.options.goal, "current_key", "champion")],
            "tmhm_hunt": getattr(self.options.tmhm_hunt, "value", 60),
            "top_trainers_required": getattr(self.options.top_trainers_required, "value", 5),
            "top_trainers_allowed": sorted(self.options.top_trainers_allowed.value) if hasattr(self.options, "top_trainers_allowed") and hasattr(self.options.top_trainers_allowed, "value") else [],
            "world_leaders": bool(getattr(self.options.world_leaders, "value", False)),
            "living_legend_champions_required": getattr(self.options.living_legend_champions_required, "value", 4),
            "legendary_hunt_required": getattr(self.options.legendary_hunt_required, "value", 3),
            "legendary_hunt_allowed": sorted(self.options.legendary_hunt_allowed.value) if hasattr(self.options, "legendary_hunt_allowed") and hasattr(self.options.legendary_hunt_allowed, "value") else [],
            "shuffle_overworld_items": bool(getattr(getattr(self.options, "shuffle_overworld_items", None), "value", True)),
            "shuffle_npc_gifts": bool(getattr(getattr(self.options, "shuffle_npc_gifts", None), "value", True)),
            "hidden_items": bool(self.options.hidden_items.value),
            "habitat_list_checks": bool(self.options.habitat_list_checks.value),
            "extra_logic": int(getattr(getattr(self.options, "extra_logic", None), "value", 0)),
            "randomise_starting_town": bool(getattr(getattr(self.options, "randomise_starting_town", None), "value", False)),
            "starting_town_blacklist": sorted(self.options.starting_town_blacklist.value) if hasattr(self.options, "starting_town_blacklist") and isinstance(self.options.starting_town_blacklist.value, (set, list)) else [],
            "flash_logic": bool(self.options.flash_logic.value),
            "dowsing_machine_logic": int(self.options.dowsing_machine_logic.value),
            "trainersanity": int(self.options.trainersanity.value),
            "trainersanity_prioritise_bosses": bool(getattr(getattr(self.options, "trainersanity_prioritise_bosses", None), "value", True)),
            "trainer_checks": trainer_checks,
            "pokemon_locations": poke_locs,
            "region_caps": region_caps,
            "region_distances": region_distances,
            "max_region_distance": max_region_distance,
            "sphere_cap_milestones": sphere_cap_milestones,
            "sphere_0_cap": sphere_cap_milestones[0]["cap"] if sphere_cap_milestones else 13,
            "level_cap_type": lc_type,
            "level_cap_item_value": int(getattr(getattr(self.options, "level_cap_item_value", None), "value", 2)),
            "progressive_level_cap": prog_caps,
            "initial_level_cap": (
                (sphere_cap_milestones[0]["cap"] if sphere_cap_milestones else 13)
                if lc_type == 4
                else int((prog_caps or [13])[0])
            ),
            "infinite_rare_candies": int(self.options.infinite_rare_candies.value),
            "perma_repel": int(self.options.perma_repel.value),
            "auto_dowsing": int(self.options.auto_dowsing.value),
            "all_pokemon_seen": bool(getattr(getattr(self.options, "all_pokemon_seen", None), "value", False)),
            "starting_money": int(getattr(getattr(self.options, "starting_money", None), "value", 3000)),
            "randomise_wild_pokemon": sorted(self.options.randomise_wild_pokemon.value) if isinstance(self.options.randomise_wild_pokemon.value, (set, list)) else bool(self.options.randomise_wild_pokemon.value),
            "adjust_levels": sorted(self.options.adjust_levels.value) if hasattr(self.options, "adjust_levels") and isinstance(self.options.adjust_levels.value, (set, list)) else [],
            "modify_levels": self.options.modify_levels.value if hasattr(self.options, "modify_levels") else {"Trainer value": 100, "Wild value": 100, "Trainer mode": 0, "Wild mode": 0},
        }
        return self._cached_slot_data

    # Build the full patch payload written into .apb2/.apw2 (never sent to server slot_data)
    def build_patch_data(self) -> dict[str, Any]:
        cached = getattr(self, "_cached_patch_data", None)
        if cached is not None:
            return cached

        remote_flags: list[int] = []
        remote_recipients: set[str] = set()
        loc_check_info: dict[str, list[Any]] = {}
        wl_trainer_check_info: dict[str, list[Any]] = {}
        player_name_cache: dict[int, str] = {self.player: self.player_name}

        for loc in self.multiworld.get_locations(self.player):
            addr = loc.address
            if addr is None:
                continue
            f_id = LOCATION_ID_TO_FLAG.get(addr)
            if f_id is not None and loc.item is not None:
                item_player = loc.item.player
                is_local = (item_player == self.player)
                recipient_name = player_name_cache.get(item_player)
                if recipient_name is None:
                    recipient_name = self.multiworld.get_player_name(item_player)
                    player_name_cache[item_player] = recipient_name
                if not is_local:
                    remote_flags.append(f_id)
                    remote_recipients.add(recipient_name)
                classification = loc.item.classification
                class_val = int(classification.value if hasattr(classification, "value") else classification)
                f_str = str(f_id)
                entry = [
                    loc.item.name,
                    recipient_name,
                    class_val,
                    is_local,
                ]
                if f_str not in loc_check_info:
                    loc_check_info[f_str] = entry
                elif f_str not in wl_trainer_check_info and 2600 <= f_id <= 2636:
                    wl_trainer_check_info[f_str] = entry

        remote_flags.sort()
        recipient_label = (
            next(iter(remote_recipients))
            if len(remote_recipients) == 1
            else ("another world" if not remote_recipients else "their ally")
        )

        # Load map ID mapping (cached once per process)
        global _CACHED_MAP_ID_TO_NAME
        if _CACHED_MAP_ID_TO_NAME is None:
            try:
                from .zones import ZONES
                _CACHED_MAP_ID_TO_NAME = {str(k): v for k, v in ZONES.items()}
            except Exception:
                _CACHED_MAP_ID_TO_NAME = {}

        slot_data = dict(self.fill_slot_data())
        self._cached_patch_data = {
            **slot_data,
            "map_id_to_name": _CACHED_MAP_ID_TO_NAME,
            "remote_flags": remote_flags,
            "loc_check_info": loc_check_info,
            "wl_trainer_check_info": wl_trainer_check_info,
            "recipient_label": recipient_label,
            "options": {
                "check_log_filter": int(self.options.check_log_filter.value),
                "starting_day": slot_data["starting_day"],
                "starting_season": slot_data["starting_season"],
                "version": slot_data["version"],
                "goal": slot_data["goal"],
                "tmhm_hunt": slot_data["tmhm_hunt"],
                "top_trainers_required": slot_data["top_trainers_required"],
                "top_trainers_allowed": slot_data["top_trainers_allowed"],
                "world_leaders": slot_data["world_leaders"],
                "living_legend_champions_required": slot_data["living_legend_champions_required"],
                "legendary_hunt_required": slot_data["legendary_hunt_required"],
                "legendary_hunt_allowed": slot_data["legendary_hunt_allowed"],
                "shuffle_overworld_items": slot_data["shuffle_overworld_items"],
                "shuffle_npc_gifts": slot_data["shuffle_npc_gifts"],
                "hidden_items": slot_data["hidden_items"],
                "habitat_list_checks": slot_data["habitat_list_checks"],
                "extra_logic": slot_data["extra_logic"],
                "randomise_starting_town": slot_data["randomise_starting_town"],
                "starting_town": slot_data["starting_town"],
                "starting_town_blacklist": slot_data["starting_town_blacklist"],
                "flash_logic": slot_data["flash_logic"],
                "dowsing_machine_logic": slot_data["dowsing_machine_logic"],
                "trainersanity": slot_data["trainersanity"],
                "skip_intro": bool(self.options.skip_intro.value),
                "trainer_name": str(self.options.trainer_name.value),
                "skip_intro_gender": self.options.skip_intro_gender.current_key,
                "randomise_back_sprite": sorted(self.options.randomise_back_sprite.value) if isinstance(self.options.randomise_back_sprite.value, (set, list, tuple, frozenset)) else bool(self.options.randomise_back_sprite.value),
                "rival_name": str(self.options.rival_name.value),
                "instant_text": bool(self.options.instant_text.value),
                "battle_scene": self.options.battle_scene.current_key,
                "battle_style": self.options.battle_style.current_key,
                "auto_run": bool(self.options.auto_run.value),
                "guaranteed_escape": bool(self.options.guaranteed_escape.value),
                "guaranteed_catch": bool(self.options.guaranteed_catch.value),
                "catch_rate_multiplier": str(self.options.catch_rate_multiplier.value),
                "exp_multiplier": str(self.options.exp_multiplier.value),
                "shiny_rate": int(getattr(getattr(self.options, "shiny_rate", None), "value", 1)),
                "blind_trainers": bool(self.options.blind_trainers.value),
                "skip_battles": bool(self.options.skip_battles.value),
                "hold_a_turbo": bool(self.options.hold_a_turbo.value),
                "fast_eggs": bool(self.options.fast_eggs.value),
                "fast_fishing": bool(self.options.fast_fishing.value),
                "tmhm_fully_compatible": bool(self.options.tmhm_fully_compatible.value),
                "max_friendship": bool(self.options.max_friendship.value),
                "low_hp_music": bool(getattr(getattr(self.options, "low_hp_music", None), "value", True)),
                "gym_final_mon_music": bool(getattr(getattr(self.options, "gym_final_mon_music", None), "value", True)),
                "skip_nicknames": bool(getattr(getattr(self.options, "skip_nicknames", None), "value", False)),
                "skip_dex_registration": bool(getattr(getattr(self.options, "skip_dex_registration", None), "value", False)),
                "better_marts": bool(getattr(getattr(self.options, "better_marts", None), "value", False)),
                "starting_money": slot_data["starting_money"],
                "exp_all": int(getattr(getattr(self.options, "exp_all", None), "value", 0)),
                "fast_hp_bars": bool(getattr(getattr(self.options, "fast_hp_bars", None), "value", False)),
                "more_uncaught_encounters": bool(getattr(getattr(self.options, "more_uncaught_encounters", None), "value", False)),
                "catch_exp": bool(getattr(getattr(self.options, "catch_exp", None), "value", False)),
                "short_fanfares": bool(getattr(getattr(self.options, "short_fanfares", None), "value", False)),
                "fast_level_up": bool(getattr(getattr(self.options, "fast_level_up", None), "value", False)),
                "skip_evolution": bool(getattr(getattr(self.options, "skip_evolution", None), "value", False)),
                "skip_level_up_moves": bool(getattr(getattr(self.options, "skip_level_up_moves", None), "value", False)),
                "randomise_music": int(getattr(getattr(self.options, "randomise_music", None), "value", 0)),
                "coloured_item_balls": int(getattr(getattr(self.options, "coloured_item_balls", None), "value", 0)),
                "bike_everywhere": bool(self.options.bike_everywhere.value),
                "remove_surf_bike_music": bool(self.options.remove_surf_bike_music.value),
                "perma_repel": bool(self.options.perma_repel.value),
                "auto_dowsing": bool(self.options.auto_dowsing.value),
                "infinite_rare_candies": bool(self.options.infinite_rare_candies.value),
                "level_cap_type": slot_data["level_cap_type"],
                "level_cap_item_value": slot_data["level_cap_item_value"],
                "progressive_level_cap": slot_data["progressive_level_cap"],
                "auto_scale_acquired_pokemon": bool(getattr(getattr(self.options, "auto_scale_acquired_pokemon", None), "value", False)),
                "sphere_0_cap": slot_data["sphere_0_cap"],
                "initial_level_cap": slot_data["initial_level_cap"],
                "faster_story": bool(self.options.faster_story.value),
                "skip_pokestar_studios": bool(self.options.skip_pokestar_studios.value),
                "skip_pwt": bool(self.options.skip_pwt.value),
                "skip_join_avenue": bool(self.options.skip_join_avenue.value),
                "skip_cinematic_movies": bool(self.options.faster_story.value),
                "living_room_starter": bool(self.options.living_room_starter.value),
                "randomise_wild_pokemon": slot_data["randomise_wild_pokemon"],
                "randomise_trainer_pokemon": sorted(self.options.randomise_trainer_pokemon.value) if isinstance(self.options.randomise_trainer_pokemon.value, (set, list)) else bool(self.options.randomise_trainer_pokemon.value),
                "randomise_starter_pokemon": sorted(self.options.randomise_starter_pokemon.value) if isinstance(self.options.randomise_starter_pokemon.value, (set, list)) else bool(self.options.randomise_starter_pokemon.value),
                "randomise_static_pokemon": sorted(self.options.randomise_static_pokemon.value) if hasattr(self.options, "randomise_static_pokemon") and isinstance(self.options.randomise_static_pokemon.value, (set, list)) else bool(getattr(getattr(self.options, "randomise_static_pokemon", None), "value", False)),
                "randomise_legendary_pokemon": sorted(self.options.randomise_legendary_pokemon.value) if hasattr(self.options, "randomise_legendary_pokemon") and isinstance(self.options.randomise_legendary_pokemon.value, (set, list)) else bool(getattr(getattr(self.options, "randomise_legendary_pokemon", None), "value", False)),
                "randomise_gift_pokemon": sorted(self.options.randomise_gift_pokemon.value) if hasattr(self.options, "randomise_gift_pokemon") and isinstance(self.options.randomise_gift_pokemon.value, (set, list)) else bool(getattr(getattr(self.options, "randomise_gift_pokemon", None), "value", False)),
                "randomise_trade_pokemon": sorted(self.options.randomise_trade_pokemon.value) if hasattr(self.options, "randomise_trade_pokemon") and isinstance(self.options.randomise_trade_pokemon.value, (set, list)) else bool(getattr(getattr(self.options, "randomise_trade_pokemon", None), "value", False)),
                "wild_randomisation_blacklist": sorted(self.options.wild_randomisation_blacklist.value) if hasattr(self.options, "wild_randomisation_blacklist") and isinstance(self.options.wild_randomisation_blacklist.value, (set, list)) else [],
                "trainer_randomisation_blacklist": sorted(self.options.trainer_randomisation_blacklist.value) if hasattr(self.options, "trainer_randomisation_blacklist") and isinstance(self.options.trainer_randomisation_blacklist.value, (set, list)) else [],
                "randomise_abilities": sorted(self.options.randomise_abilities.value) if isinstance(self.options.randomise_abilities.value, (set, list)) else bool(self.options.randomise_abilities.value),
                "randomise_level_up_movesets": sorted(self.options.randomise_level_up_movesets.value) if isinstance(self.options.randomise_level_up_movesets.value, (set, list)) else bool(self.options.randomise_level_up_movesets.value),
                "weighted_bst": int(getattr(getattr(self.options, "weighted_bst", None), "value", 0)),
                "all_pokemon_seen": slot_data["all_pokemon_seen"],
                "adjust_levels": slot_data["adjust_levels"],
                "modify_levels": slot_data["modify_levels"],
                "memory_link": bool(getattr(getattr(self.options, "memory_link", None), "value", True)),
                "memory_link_starter": int(getattr(getattr(self.options, "memory_link_starter", None), "value", 0)),
                "bw1_trainer_name": str(getattr(getattr(self.options, "bw1_trainer_name", None), "value", "")),
                "difficulty": getattr(getattr(self.options, "difficulty", None), "current_key", "normal"),
            },
        }
        return self._cached_patch_data

try:
    from worlds.LauncherComponents import Component, SuffixIdentifier, Type, components, launch_subprocess

    def run_client(*args):
        from worlds._bizhawk.context import launch
        launch_subprocess(launch, name="BizHawkClient", args=args)

    components.append(
        Component(
            "Pokemon Black 2 and White 2 Client",
            func=run_client,
            component_type=Type.CLIENT,
            file_identifier=SuffixIdentifier(".apb2w2", ".apb2", ".apw2"),
            description="Open BizHawk Client with a Pokemon Black 2 or White 2 patch file.",
        )
    )
except (ImportError, ModuleNotFoundError):
    pass
