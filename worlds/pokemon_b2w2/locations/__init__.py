from __future__ import annotations

from typing import NamedTuple, Callable
from BaseClasses import Location, CollectionState

from .items import OVERWORLD_ITEM_LOCATIONS, HIDDEN_ITEM_LOCATIONS
from .gifts import NPC_GIFT_LOCATIONS, BADGE_LOCATIONS, TM_REWARD_LOCATIONS
from .trainers import TRAINER_LOCATIONS
from ..patch.world_leaders_data import WORLD_LEADERS
from ..patch.starting_town import TOWN_LIST, DEFAULT_STARTING_TOWN
from .sanity import (
    MEDAL_LOCATIONS,
    POKESTAR_LOCATIONS,
    DEXSANITY_LOCATIONS,
    SEENSANITY_LOCATIONS,
    COUNTSANITY_LOCATIONS,
    GROTTO_LOCATIONS,
)

game_name = "Pokemon Black 2 and White 2"


class LocationInfo(NamedTuple):
    id: int
    flag_id: int | None
    region: str | None = None
    rule: Callable[[CollectionState, int], bool] | None = None
    alt_flags: tuple[int, ...] = ()


class PokemonB2W2Location(Location):
    game = game_name


def _build_table(
    raw_dict: dict[str, tuple]
) -> dict[str, LocationInfo]:
    return {
        name: LocationInfo(
            id=entry[0],
            flag_id=entry[1],
            region=entry[2],
            alt_flags=entry[4] if len(entry) > 4 else (),
        )
        for name, entry in raw_dict.items()
    }


# Base locations: overworld item balls, hidden items, gifts, badges, TMs
BASE_LOCATION_TABLE: dict[str, LocationInfo] = {
    **_build_table(OVERWORLD_ITEM_LOCATIONS),
    **_build_table(HIDDEN_ITEM_LOCATIONS),
    **_build_table(NPC_GIFT_LOCATIONS),
    **_build_table(BADGE_LOCATIONS),
    **_build_table(TM_REWARD_LOCATIONS),
}

# Defeatable trainer locations
TRAINER_LOCATION_TABLE: dict[str, LocationInfo] = _build_table(TRAINER_LOCATIONS)

# World Leader gift checks (815000..815036) & trainersanity checks (816000..816036)
WORLD_LEADER_LOCATION_TABLE: dict[str, LocationInfo] = {
    wl.gift_location_name: LocationInfo(
        id=815000 + i,
        flag_id=wl.flag_id,
        region=wl.region,
    )
    for i, wl in enumerate(WORLD_LEADERS)
    if not wl.partner_only
}

WORLD_LEADER_TRAINER_LOCATION_TABLE: dict[str, LocationInfo] = {
    wl.location_name: LocationInfo(
        id=816000 + i,
        flag_id=wl.flag_id,
        region=wl.region,
    )
    for i, wl in enumerate(WORLD_LEADERS)
    if not wl.partner_only
}

# Sanity locations
SANITY_LOCATION_TABLE: dict[str, LocationInfo] = {
    **_build_table(MEDAL_LOCATIONS),
    **_build_table(POKESTAR_LOCATIONS),
    **_build_table(DEXSANITY_LOCATIONS),
    **_build_table(SEENSANITY_LOCATIONS),
    **_build_table(COUNTSANITY_LOCATIONS),
    **_build_table(GROTTO_LOCATIONS),
}

# Starting-town adapted aliases for Bianca's starter gift (flag 2802) and intro Hugh battle (flags 1681..1683)
# Registered in ALL_LOCATION_TABLE so every starting town has its own datapackage entry,
# while only the active starting town's location is placed in create_regions
STARTING_TOWN_BIANCA_LOCATIONS: dict[str, LocationInfo] = {
    f"{town} - Gift from Bianca": LocationInfo(
        id=300500 + i,
        flag_id=2802,
        region=town,
    )
    for i, town in enumerate(TOWN_LIST)
    if town != DEFAULT_STARTING_TOWN
}


def _starting_town_hugh_name(town: str) -> str:
    if town == "Undella Town":
        return "Undella Town - PkMn Trainer Hugh (Starting House)"
    return f"{town} - PkMn Trainer Hugh"


STARTING_TOWN_HUGH_LOCATIONS: dict[str, LocationInfo] = {
    _starting_town_hugh_name(town): LocationInfo(
        id=817100 + i,
        flag_id=1681,
        region=town,
        alt_flags=(1682, 1683),
    )
    for i, town in enumerate(TOWN_LIST)
    if town != DEFAULT_STARTING_TOWN
}


DRIFTVEIL_CHATEAU_ASPERTIA_LOCATIONS: dict[str, LocationInfo] = {
    "Aspertia City - Gift from gentleman on 25F of Driftveil Chateau Hotel": LocationInfo(
        id=300599,
        flag_id=318,
        region="Aspertia City",
    ),
}

CASTELIA_STREET_11F_ASPERTIA_LOCATIONS: dict[str, LocationInfo] = {
    "Aspertia City - Gift from guitarist in Castelia Street building 11F": LocationInfo(
        id=500599,
        flag_id=209,
        region="Aspertia City",
    ),
}

HUMILAU_COUPLE_ASPERTIA_LOCATIONS: dict[str, LocationInfo] = {
    "Aspertia City - Gift from couple in southeast house after ringing Celestial Tower bell": LocationInfo(
        id=300600,
        flag_id=2347,
        region="Aspertia City",
    ),
}


def get_driftveil_chateau_location(town: str) -> tuple[str, LocationInfo]:
    if town == "Driftveil City":
        name = "Aspertia City - Gift from gentleman on 25F of Driftveil Chateau Hotel"
        return name, DRIFTVEIL_CHATEAU_ASPERTIA_LOCATIONS[name]
    name = "Driftveil City - Gift from gentleman on 25F of Driftveil Chateau Hotel"
    return name, BASE_LOCATION_TABLE[name]


def get_castelia_street_11f_location(town: str) -> tuple[str, LocationInfo]:
    if town == "Castelia City":
        name = "Aspertia City - Gift from guitarist in Castelia Street building 11F"
        return name, CASTELIA_STREET_11F_ASPERTIA_LOCATIONS[name]
    name = "Castelia City - Castelia Street - Gift from guitarist in building on left 11F"
    return name, BASE_LOCATION_TABLE[name]


def get_humilau_couple_location(town: str) -> tuple[str, LocationInfo]:
    if town == "Humilau City":
        name = "Aspertia City - Gift from couple in southeast house after ringing Celestial Tower bell"
        return name, HUMILAU_COUPLE_ASPERTIA_LOCATIONS[name]
    name = "Humilau City - Gift from couple in central northern house after ringing Celestial Tower bell"
    return name, BASE_LOCATION_TABLE[name]


def get_starting_town_bianca_location(town: str) -> tuple[str, LocationInfo]:
    if town != DEFAULT_STARTING_TOWN:
        name = f"{town} - Gift from Bianca"
        info = STARTING_TOWN_BIANCA_LOCATIONS.get(name)
        if info is not None:
            return name, info
    return "Aspertia City - Gift from Bianca", BASE_LOCATION_TABLE["Aspertia City - Gift from Bianca"]


def get_starting_town_hugh_location(town: str) -> tuple[str, LocationInfo]:
    if town != DEFAULT_STARTING_TOWN:
        name = _starting_town_hugh_name(town)
        info = STARTING_TOWN_HUGH_LOCATIONS.get(name)
        if info is not None:
            return name, info
    return "Aspertia City - PkMn Trainer Hugh", TRAINER_LOCATION_TABLE["Aspertia City - PkMn Trainer Hugh"]


ALL_LOCATION_TABLE: dict[str, LocationInfo] = {
    **BASE_LOCATION_TABLE,
    **TRAINER_LOCATION_TABLE,
    **WORLD_LEADER_LOCATION_TABLE,
    **WORLD_LEADER_TRAINER_LOCATION_TABLE,
    **STARTING_TOWN_BIANCA_LOCATIONS,
    **STARTING_TOWN_HUGH_LOCATIONS,
    **DRIFTVEIL_CHATEAU_ASPERTIA_LOCATIONS,
    **CASTELIA_STREET_11F_ASPERTIA_LOCATIONS,
    **HUMILAU_COUPLE_ASPERTIA_LOCATIONS,
    **SANITY_LOCATION_TABLE,
}


def get_location_lookup_table() -> dict[str, int]:
    return {name: info.id for name, info in ALL_LOCATION_TABLE.items()}


LOCATION_NAME_TO_ID: dict[str, int] = get_location_lookup_table()

LOCATION_ID_TO_FLAG: dict[int, int] = {
    info.id: info.flag_id for info in ALL_LOCATION_TABLE.values()
    if info.flag_id is not None
}

LOCATION_ID_TO_INFO: dict[int, LocationInfo] = {
    info.id: info for info in ALL_LOCATION_TABLE.values()
}

__all__ = [
    "LocationInfo",
    "PokemonB2W2Location",
    "BASE_LOCATION_TABLE",
    "TRAINER_LOCATION_TABLE",
    "WORLD_LEADER_LOCATION_TABLE",
    "WORLD_LEADER_TRAINER_LOCATION_TABLE",
    "STARTING_TOWN_BIANCA_LOCATIONS",
    "STARTING_TOWN_HUGH_LOCATIONS",
    "DRIFTVEIL_CHATEAU_ASPERTIA_LOCATIONS",
    "CASTELIA_STREET_11F_ASPERTIA_LOCATIONS",
    "HUMILAU_COUPLE_ASPERTIA_LOCATIONS",
    "get_starting_town_bianca_location",
    "get_starting_town_hugh_location",
    "get_driftveil_chateau_location",
    "get_castelia_street_11f_location",
    "get_humilau_couple_location",
    "SANITY_LOCATION_TABLE",
    "ALL_LOCATION_TABLE",
    "LOCATION_NAME_TO_ID",
    "LOCATION_ID_TO_FLAG",
    "LOCATION_ID_TO_INFO",
    "OVERWORLD_ITEM_LOCATIONS",
    "HIDDEN_ITEM_LOCATIONS",
    "NPC_GIFT_LOCATIONS",
    "BADGE_LOCATIONS",
    "TM_REWARD_LOCATIONS",
    "TRAINER_LOCATIONS",
    "MEDAL_LOCATIONS",
    "POKESTAR_LOCATIONS",
    "DEXSANITY_LOCATIONS",
    "SEENSANITY_LOCATIONS",
    "COUNTSANITY_LOCATIONS",
    "GROTTO_LOCATIONS",
]
