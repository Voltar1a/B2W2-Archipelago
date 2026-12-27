from __future__ import annotations

from typing import TYPE_CHECKING
from BaseClasses import CollectionState

if TYPE_CHECKING:
    from .. import PokemonB2W2World


# Gym badge logic

def has_basic_badge(state: CollectionState, player: int) -> bool:
    return state.has("Basic Badge", player)


def has_toxic_badge(state: CollectionState, player: int) -> bool:
    return state.has("Toxic Badge", player)


def has_insect_badge(state: CollectionState, player: int) -> bool:
    return state.has("Insect Badge", player)


def has_bolt_badge(state: CollectionState, player: int) -> bool:
    return state.has("Bolt Badge", player)


def has_quake_badge(state: CollectionState, player: int) -> bool:
    return state.has("Quake Badge", player)


def has_jet_badge(state: CollectionState, player: int) -> bool:
    return state.has("Jet Badge", player)


def has_legend_badge(state: CollectionState, player: int) -> bool:
    return state.has("Legend Badge", player)


def has_wave_badge(state: CollectionState, player: int) -> bool:
    return state.has("Wave Badge", player)


from ..items.tms import TM_ITEM_TABLE
from ..items.progression import PROGRESSION_ITEM_TABLE
from ..patch.world_leaders_data import REGION_LEADERS, REGION_CHAMPIONS, WORLD_LEADER_BY_KEY

TM_NAMES: tuple[str, ...] = tuple(TM_ITEM_TABLE.keys())
TM_HM_NAMES: tuple[str, ...] = TM_NAMES + tuple(k for k in PROGRESSION_ITEM_TABLE if k.startswith("HM"))


def has_tm_count(state: CollectionState, player: int, count: int) -> bool:
    if count <= 0:
        return True
    prog_items = getattr(state, "prog_items", None)
    if prog_items is not None:
        prog_get = prog_items[player].get
        found = 0
        for item_name in TM_NAMES:
            if prog_get(item_name):
                found += 1
                if found >= count:
                    return True
        return False
    found = 0
    for item_name in TM_NAMES:
        if state.has(item_name, player):
            found += 1
            if found >= count:
                return True
    return False


ALL_BADGES = (
    "Basic Badge",
    "Toxic Badge",
    "Insect Badge",
    "Bolt Badge",
    "Quake Badge",
    "Jet Badge",
    "Legend Badge",
    "Wave Badge",
)


def has_all_badges(state: CollectionState, player: int) -> bool:
    return state.has_all(ALL_BADGES, player)


def badge_count(state: CollectionState, player: int) -> int:
    prog_items = getattr(state, "prog_items", None)
    if prog_items is not None:
        prog_get = prog_items[player].get
        return sum(1 for badge in ALL_BADGES if prog_get(badge))
    return sum(1 for badge in ALL_BADGES if state.has(badge, player))


def has_badge_count(state: CollectionState, player: int, count: int) -> bool:
    return badge_count(state, player) >= count

# HM & field move helpers

def can_use_cut(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("HM01 Cut", player)


def can_use_fly(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("HM02 Fly", player)


def can_use_surf(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("HM03 Surf", player)


def can_use_strength(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("HM04 Strength", player)


def can_use_waterfall(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("HM05 Waterfall", player) and can_use_surf(state, player, world)


def can_use_dive(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("HM06 Dive", player) and can_use_surf(state, player, world)


def get_version_key(world: "PokemonB2W2World" | None, default: str = "black2") -> str:
    if world is None:
        return default
    cached = getattr(world, "_cached_version_key", None)
    if cached is not None:
        return cached
    ver = getattr(getattr(world, "options", None), "version", None)
    res = ver.current_key if ver is not None else default
    world._cached_version_key = res
    return res


def can_use_flash(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    if world is not None:
        req = getattr(world, "_cached_flash_req", None)
        if req is None:
            flash_logic = getattr(getattr(world, "options", None), "flash_logic", None)
            req = True if flash_logic is None else bool(flash_logic.value)
            world._cached_flash_req = req
        if not req:
            return True
    return state.has("TM70 Flash", player)


def has_dowsing_machine(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    if world is not None:
        req = getattr(world, "_cached_dowsing_req", None)
        if req is None:
            dowsing_logic = getattr(getattr(world, "options", None), "dowsing_machine_logic", None)
            req = True if dowsing_logic is None else (int(getattr(dowsing_logic, "value", dowsing_logic)) != 2)
            world._cached_dowsing_req = req
        if not req:
            return True
    return state.has("Dowsing Machine", player)


def has_bicycle(state: CollectionState, player: int) -> bool:
    return state.has("Bicycle", player)


def has_super_rod(state: CollectionState, player: int) -> bool:
    return state.has("Super Rod", player)


def has_colress_mchn(state: CollectionState, player: int) -> bool:
    return state.has("Colress MCHN", player)


def has_plasma_card(state: CollectionState, player: int) -> bool:
    return state.has("Plasma Card", player)


def has_dna_splicers(state: CollectionState, player: int) -> bool:
    return state.has("DNA Splicers", player)


def has_card_key(state: CollectionState, player: int) -> bool:
    return state.has("Card Key", player)


def has_permit(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Permit", player)


def has_prop_case(state: CollectionState, player: int) -> bool:
    return state.has("Prop Case", player)


def can_enter_giant_chasm(state: CollectionState, player: int) -> bool:
    return has_plasma_card(state, player)


def can_access_black_tower(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    if not has_all_badges(state, player):
        return False
    return get_version_key(world) in ("black2", "black_2", "b2")


def can_access_white_treehollow(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    if not has_all_badges(state, player):
        return False
    return get_version_key(world) in ("white2", "white_2", "w2")


def can_battle_benga(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_enter_hall_of_fame(state, player, world)


def extra_logic_tier(world: "PokemonB2W2World" | None) -> int:
    if world is None:
        return 0
    cached = getattr(world, "_cached_extra_logic_tier", None)
    if cached is not None:
        return cached
    val = getattr(getattr(getattr(world, "options", None), "extra_logic", None), "value", 0)
    if isinstance(val, bool):
        res = 3 if val else 0
    elif isinstance(val, int):
        res = max(0, min(3, val))
    else:
        s = str(val).strip().lower()
        if s in ("all", "full", "true", "on", "3"):
            res = 3
        elif s in ("post_game_included", "post_game", "postgame", "2"):
            res = 2
        elif s in ("main_path", "main", "1"):
            res = 1
        else:
            res = 0
    world._cached_extra_logic_tier = res
    return res


# True when main-path extra roadblocks & main-story links are active (main_path=1 or all=3)
def is_extra_logic_main(world: "PokemonB2W2World" | None) -> bool:
    return (extra_logic_tier(world) & 1) != 0


# True when pre-HoF postgame unlocks are active (post_game_included=2 or all=3)
def is_extra_logic(world: "PokemonB2W2World" | None) -> bool:
    return (extra_logic_tier(world) & 2) != 0


# True when extra subterranean cave links (Wellspring/Mistralton <-> Clay Tunnel) are active
def is_extra_logic_all(world: "PokemonB2W2World" | None) -> bool:
    return extra_logic_tier(world) >= 3


def can_enter_marine_tube(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_legend_badge(state, player)


def can_use_rock_smash(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("TM94 Rock Smash", player) if is_extra_logic_main(world) else True


def can_pass_route_4_colress(state: CollectionState, player: int) -> bool:
    return state.has("Insect Badge", player)


def can_enter_skyarrow_bridge(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Journal", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_enter_marvelous_bridge(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Machine Part", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_enter_clay_tunnel(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Explorer Kit", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_enter_twist_mountain(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Storage Key", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_pass_marshal_twist_mountain(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Enigma Stone", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_enter_pwt(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Member Card", player) if is_extra_logic_main(world) else True


def can_pass_chargestone_bridge(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_quake_badge(state, player)


def can_fly_to_lentimas(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_jet_badge(state, player)


def can_enter_tubeline_bridge(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Rule Book", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_pass_route_14_dancers(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("GB Sounds", player) if is_extra_logic(world) else can_enter_hall_of_fame(state, player, world)


def can_pass_striaton_route_3(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has("Parcel", player) if is_extra_logic(world) else True


def can_pass_nacrene_pinwheel(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_use_cut(state, player, world) if is_extra_logic(world) else True


def can_access_pinwheel_east(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_spring(state, player, world) if is_extra_logic(world) else True


def can_pass_village_bridge(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return (can_use_surf(state, player, world) or state.has("Vs. Recorder", player)) if is_extra_logic_main(world) else True


def can_take_undella_ferry(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return is_extra_logic_main(world) and state.has("S.S. Ticket", player) and can_access_summer(state, player, world)


def can_enter_liberty_garden(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    if not is_extra_logic_main(world):
        return True
    if world is not None:
        req = getattr(world, "_cached_liberty_pass_req", None)
        if req is None:
            sf_on = bool(getattr(getattr(world.options, "world_leaders", None), "value", False)) or (
                "living_legend" in world._get_active_goals()
            )
            req = sf_on
            world._cached_liberty_pass_req = req
        if not req:
            return True
    return state.has("Liberty Pass", player)


def can_use_main_boulder_link(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return is_extra_logic_main(world)


def can_use_extra_cave_link(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return is_extra_logic_all(world)


def can_use_extra_pledge_anville_link(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return is_extra_logic_main(world) and can_use_cut(state, player, world)

# Day of the week access rules

def can_access_day(state: CollectionState, player: int, day_name: str, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has(day_name, player)


def can_access_sunday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Sunday", world)


def can_access_monday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Monday", world)


def can_access_tuesday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Tuesday", world)


def can_access_wednesday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Wednesday", world)


def can_access_thursday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Thursday", world)


def can_access_friday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Friday", world)


def can_access_saturday(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_day(state, player, "Saturday", world)


# Seasons access rules

def can_access_season(state: CollectionState, player: int, season_name: str, world: "PokemonB2W2World" | None = None) -> bool:
    return state.has(season_name, player)


def can_access_spring(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_season(state, player, "Spring", world)


def can_access_summer(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_season(state, player, "Summer", world)


def can_access_autumn(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_season(state, player, "Autumn", world)


def can_access_winter(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return can_access_season(state, player, "Winter", world)


def can_board_plasma_frigate(state: CollectionState, player: int) -> bool:
    return True


def can_pass_giant_chasm_to_route_23(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_dna_splicers(state, player)


def can_travel_by_ship(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_toxic_badge(state, player)


def can_travel_by_plane(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_jet_badge(state, player)


# Goal eval

# When level_cap_type is 'items' (2) or 'items_badge_gated' (3), require enough
def has_level_cap_for_tier(
    state: CollectionState,
    player: int,
    world: "PokemonB2W2World" | None,
    tier: int,
) -> bool:
    if world is None or tier <= 0:
        return True
    cfg = getattr(world, "_cached_level_cap_logic", None)
    if cfg is None:
        opts = getattr(world, "options", None)
        lc_type = int(getattr(getattr(opts, "level_cap_type", None), "value", 0))
        if lc_type not in (2, 3):
            cfg = (0, None, 1)
        else:
            prog_caps = getattr(getattr(opts, "progressive_level_cap", None), "value", None)
            if not isinstance(prog_caps, (list, tuple)) or len(prog_caps) != 9:
                prog_caps = (13, 18, 24, 30, 33, 39, 48, 51, 59)
            else:
                prog_caps = tuple(int(x) for x in prog_caps)
            item_val = max(1, int(getattr(getattr(opts, "level_cap_item_value", None), "value", 2)))
            cfg = (lc_type, prog_caps, item_val)
        world._cached_level_cap_logic = cfg
    lc_type, prog_caps, item_val = cfg
    if lc_type not in (2, 3):
        return True
    t = min(8, max(0, tier))
    diff = max(0, prog_caps[t] - prog_caps[0])
    needed = (diff + item_val - 1) // item_val
    placed = getattr(world, "_level_cap_upgrades_placed", None)
    if placed is not None and needed > placed:
        needed = placed
    if needed > 0 and not state.has("Level Cap Upgrade", player, needed):
        return False
    if lc_type == 3 and badge_count(state, player) < t:
        return False
    return True


def can_enter_pokemon_league(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    return has_level_cap_for_tier(state, player, world, 8)


def can_enter_hall_of_fame(state: CollectionState, player: int, world: "PokemonB2W2World" | None = None) -> bool:
    if world and getattr(world, "_evaluating_pre_goal", False):
        return False
    if hasattr(state, "multiworld"):
        return state.has("Hall of Fame", player)
    return (
        has_all_badges(state, player)
        and can_use_strength(state, player, world)
        and can_enter_giant_chasm(state, player)
        and can_pass_giant_chasm_to_route_23(state, player, world)
        and has_level_cap_for_tier(state, player, world, 8)
    )


def can_access_top_trainer(
    trainer: str,
    state: CollectionState,
    player: int,
    world: "PokemonB2W2World",
    champion_ok: bool | None = None,
) -> bool:
    if trainer == "colress":
        return state.can_reach("Plasma Frigate (P2 Laboratory)", "Region", player)
    if trainer == "ghetsis":
        return state.can_reach("Plasma Frigate", "Region", player)
    if champion_ok is None:
        champion_ok = can_enter_hall_of_fame(state, player, world)
    if not champion_ok:
        return False
    if trainer == "cynthia":
        return can_access_cynthia(state, player, world, champion_ok=champion_ok)
    if trainer == "alder":
        return state.can_reach("Floccesy Town", "Region", player)
    if trainer == "gamefreak_morimoto":
        return state.can_reach("Castelia City", "Region", player)
    if trainer == "n":
        return (
            state.can_reach("N's Castle", "Region", player)
            and (
                can_access_legendary_location("zekrom", state, player, world, champion_ok=champion_ok)
                or can_access_legendary_location("reshiram", state, player, world, champion_ok=champion_ok)
            )
        )
    if trainer == "league_rematch":
        return state.can_reach("Pokemon League", "Region", player)
    if trainer == "benga":
        return state.can_reach("Black City", "Region", player) or state.can_reach("White Forest", "Region", player)
    return False


def can_access_legendary_location(
    loc_key: str,
    state: CollectionState,
    player: int,
    world: "PokemonB2W2World",
    champion_ok: bool | None = None,
) -> bool:
    if loc_key == "volcarona":
        return state.can_reach("Relic Castle - Volcarona", "Region", player)
    if loc_key == "haxorus":
        return state.can_reach("Nature Preserve", "Region", player)
    if loc_key == "cobalion":
        return state.can_reach("Route 13", "Region", player)
    if loc_key == "virizion":
        return state.can_reach("Route 11", "Region", player)
    if loc_key == "terrakion":
        return state.can_reach("Route 22", "Region", player)
    if loc_key == "heatran":
        return state.can_reach("Reversal Mountain", "Region", player) and state.has("Magma Stone", player)
    if loc_key == "zekrom":
        return state.can_reach("Dragonspiral Tower", "Region", player) and state.has("Dark Stone", player)
    if loc_key == "reshiram":
        return state.can_reach("Dragonspiral Tower", "Region", player) and state.has("Light Stone", player)
    if loc_key == "zekrom_reshiram":
        return state.can_reach("Dragonspiral Tower", "Region", player) and (
            state.has("Dark Stone", player) or state.has("Light Stone", player)
        )
    if loc_key == "latios_latias":
        return state.can_reach("Dreamyard - Cut Area", "Region", player)
    if loc_key == "uxie":
        cave_ok = state.has("Open Cave of Being", player) if hasattr(state, "multiworld") else state.can_reach("Route 20 - Waterfall", "Region", player)
        return cave_ok and state.can_reach("Nacrene City", "Region", player)
    if loc_key == "mesprit":
        cave_ok = state.has("Open Cave of Being", player) if hasattr(state, "multiworld") else state.can_reach("Route 20 - Waterfall", "Region", player)
        return cave_ok and state.can_reach("Celestial Tower", "Region", player)
    if loc_key == "azelf":
        cave_ok = state.has("Open Cave of Being", player) if hasattr(state, "multiworld") else state.can_reach("Route 20 - Waterfall", "Region", player)
        return (
            cave_ok
            and state.can_reach("Route 23", "Region", player)
            and can_use_cut(state, player, world)
        )
    if loc_key == "cresselia":
        return (
            state.can_reach("Marvelous Bridge", "Region", player)
            and state.has("Lunar Wing", player)
        )
    if loc_key == "regirock":
        if hasattr(state, "multiworld"):
            return state.has("Catch Regirock", player)
        return (
            state.can_reach("Clay Tunnel - Surf", "Region", player)
            and can_use_strength(state, player, world)
        )
    if loc_key == "registeel":
        if hasattr(state, "multiworld"):
            return state.has("Catch Registeel", player)
        return can_access_legendary_location("regirock", state, player, world, champion_ok=champion_ok) and state.has("Iron Key", player)
    if loc_key == "regice":
        if hasattr(state, "multiworld"):
            return state.has("Catch Regice", player)
        return can_access_legendary_location("regirock", state, player, world, champion_ok=champion_ok) and state.has("Iceberg Key", player)
    if loc_key == "registeel_regice":
        if hasattr(state, "multiworld"):
            return state.has("Catch Registeel", player) or state.has("Catch Regice", player)
        return (
            can_access_legendary_location("regirock", state, player, world, champion_ok=champion_ok)
            and (state.has("Iron Key", player) or state.has("Iceberg Key", player))
        )
    if loc_key == "regigigas":
        if hasattr(state, "multiworld"):
            return (
                state.can_reach("Twist Mountain", "Region", player)
                and state.has("Catch Regirock", player)
                and state.has("Catch Registeel", player)
                and state.has("Catch Regice", player)
            )
        return (
            state.can_reach("Twist Mountain", "Region", player)
            and can_access_legendary_location("regirock", state, player, world, champion_ok=champion_ok)
            and state.has("Iron Key", player)
            and state.has("Iceberg Key", player)
        )
    if loc_key == "kyurem":
        if hasattr(state, "multiworld"):
            return (
                state.can_reach("Giant Chasm - Post-Frigate", "Region", player)
                and state.has("Awaken Dragonspiral Dragon", player)
            )
        return (
            state.can_reach("Giant Chasm - Post-Frigate", "Region", player)
            and state.can_reach("Dragonspiral Tower", "Region", player)
            and (state.has("Dark Stone", player) or state.has("Light Stone", player))
        )
    return False


_DEFAULT_TOP_TRAINERS: tuple[str, ...] = (
    "ghetsis", "cynthia", "alder", "gamefreak_morimoto",
    "n", "colress", "league_rematch", "benga",
)

_DEFAULT_LEGENDARIES: tuple[str, ...] = (
    "volcarona", "haxorus", "cobalion", "virizion", "terrakion", "kyurem", "zekrom", "reshiram",
    "mesprit", "azelf", "uxie", "heatran", "cresselia",
    "regirock", "registeel", "regice", "regigigas", "latios_latias",
)


def is_world_leaders_active(world: "PokemonB2W2World") -> bool:
    wl_opt = getattr(getattr(world, "options", None), "world_leaders", None)
    if bool(getattr(wl_opt, "value", False)):
        return True
    get_goals = getattr(world, "_get_active_goals", None)
    return bool(get_goals and "living_legend" in get_goals())


def can_access_cynthia(
    state: CollectionState,
    player: int,
    world: "PokemonB2W2World",
    champion_ok: bool | None = None,
) -> bool:
    if is_world_leaders_active(world):
        return can_access_regional_champion("sinnoh", state, player, world, champion_ok=champion_ok)
    if champion_ok is None:
        champion_ok = can_enter_hall_of_fame(state, player, world)
    return champion_ok and state.can_reach("Undella Town", "Region", player)


def can_access_regional_champion(
    region_key: str,
    state: CollectionState,
    player: int,
    world: "PokemonB2W2World",
    champion_ok: bool | None = None,
) -> bool:
    champ_info = REGION_CHAMPIONS.get(region_key)
    if champ_info is None:
        return False
    _, _, champ_region = champ_info
    if not state.can_reach(champ_region, "Region", player):
        return False
    if region_key == "sinnoh":
        if champion_ok is None:
            champion_ok = can_enter_hall_of_fame(state, player, world)
        if not champion_ok:
            return False
    leaders = REGION_LEADERS.get(region_key, ())
    extra_on = is_extra_logic(world)
    return all(
        state.can_reach(
            "Pinwheel Forest - East" if (extra_on and lk == "bugsy") else WORLD_LEADER_BY_KEY[lk].region,
            "Region",
            player,
        )
        for lk in leaders
    )


def can_access_living_legend_red(
    state: CollectionState,
    player: int,
    world: "PokemonB2W2World",
    champion_ok: bool | None = None,
) -> bool:
    if not state.can_reach("Nature Preserve", "Region", player):
        return False
    ll_cfg = getattr(world, "_cached_ll_cfg", None)
    if ll_cfg is None:
        allowed_regions = ("kanto", "johto", "hoenn", "sinnoh")
        req_opt = getattr(world.options, "living_legend_champions_required", None)
        needed = min(int(req_opt.value if req_opt is not None else 4), 4)
        ll_cfg = (allowed_regions, needed)
        world._cached_ll_cfg = ll_cfg
    allowed_regions, needed = ll_cfg
    if needed <= 0:
        return True
    if champion_ok is None:
        champion_ok = can_enter_hall_of_fame(state, player, world)
    count = 0
    for reg in allowed_regions:
        if can_access_regional_champion(reg, state, player, world, champion_ok=champion_ok):
            count += 1
            if count >= needed:
                return True
    return False


def _get_goal_cfg(world: "PokemonB2W2World"):
    cfg = getattr(world, "_cached_goal_cfg", None)
    if cfg is not None:
        return cfg
    goal_opt = getattr(world.options, "goal", None)
    if goal_opt is None:
        cfg = None
    else:
        if hasattr(goal_opt, "value") and isinstance(goal_opt.value, set):
            active_goals = tuple(sorted(goal_opt.value))
        elif hasattr(goal_opt, "current_key"):
            active_goals = (goal_opt.current_key,)
        elif isinstance(goal_opt, (list, set, tuple)):
            active_goals = tuple(sorted(goal_opt))
        else:
            active_goals = ("champion",)
        if "tmhm_hunt" in active_goals and active_goals[0] != "tmhm_hunt":
            active_goals = ("tmhm_hunt",) + tuple(g for g in active_goals if g != "tmhm_hunt")

        top_req_opt = getattr(world.options, "top_trainers_required", None)
        top_allowed_opt = getattr(world.options, "top_trainers_allowed", None)
        top_allowed = tuple(sorted(top_allowed_opt.value)) if top_allowed_opt is not None else tuple(sorted(_DEFAULT_TOP_TRAINERS))
        top_needed = min(top_req_opt.value if top_req_opt is not None else 5, len(top_allowed)) if top_allowed else 0

        leg_req_opt = getattr(world.options, "legendary_hunt_required", None)
        leg_allowed_opt = getattr(world.options, "legendary_hunt_allowed", None)
        leg_allowed = tuple(sorted(leg_allowed_opt.value)) if leg_allowed_opt is not None else tuple(sorted(_DEFAULT_LEGENDARIES))
        leg_needed = min(leg_req_opt.value if leg_req_opt is not None else 3, len(leg_allowed)) if leg_allowed else 0

        cnt_opt = getattr(world.options, "tmhm_hunt", None)
        tmhm_target = max(0, min(len(TM_HM_NAMES), int(cnt_opt.value if cnt_opt is not None else 60)))

        cfg = (active_goals, top_allowed, top_needed, leg_allowed, leg_needed, tmhm_target)
    world._cached_goal_cfg = cfg
    return cfg


def check_goal_completion(state: CollectionState, player: int, world: "PokemonB2W2World") -> bool:
    # Whether all requirements for the world's configured goal(s) are met
    cfg = _get_goal_cfg(world)
    if cfg is None:
        return has_all_badges(state, player)

    active_goals, top_allowed, top_needed, leg_allowed, leg_needed, tmhm_target = cfg
    champion_ok: bool | None = None

    for key in active_goals:
        if key == "champion":
            if champion_ok is None:
                champion_ok = can_enter_hall_of_fame(state, player, world)
            if not champion_ok:
                return False
        elif key == "top_trainers":
            if top_needed > 0:
                if champion_ok is None:
                    champion_ok = can_enter_hall_of_fame(state, player, world)
                count = 0
                for t in top_allowed:
                    if can_access_top_trainer(t, state, player, world, champion_ok):
                        count += 1
                        if count >= top_needed:
                            break
                if count < top_needed:
                    return False
        elif key == "legendary_hunt":
            if leg_needed > 0:
                if champion_ok is None:
                    champion_ok = can_enter_hall_of_fame(state, player, world)
                count = 0
                for loc in leg_allowed:
                    if can_access_legendary_location(loc, state, player, world, champion_ok):
                        count += 1
                        if count >= leg_needed:
                            break
                if count < leg_needed:
                    return False
        elif key == "tmhm_hunt":
            if not state.can_reach("Mistralton City", "Region", player):
                return False
            if tmhm_target > 0:
                prog_items = getattr(state, "prog_items", None)
                tms_found = 0
                if prog_items is not None:
                    prog_get = prog_items[player].get
                    for item_name in TM_HM_NAMES:
                        if prog_get(item_name):
                            tms_found += 1
                            if tms_found >= tmhm_target:
                                break
                else:
                    for item_name in TM_HM_NAMES:
                        if state.has(item_name, player):
                            tms_found += 1
                            if tms_found >= tmhm_target:
                                break
                if tms_found < tmhm_target:
                    return False
        elif key == "living_legend":
            if champion_ok is None:
                champion_ok = can_enter_hall_of_fame(state, player, world)
            if not can_access_living_legend_red(state, player, world, champion_ok=champion_ok):
                return False

    return True
