from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Callable

from .goals import TMHM_HUNT_CASHIN_FLAG, is_legendary_defeated, is_trainer_defeated

if TYPE_CHECKING:
    from ..bizhawk_client import PokemonB2W2Client
    from worlds._bizhawk.context import BizHawkClientContext

logger = logging.getLogger("Client")

# Tracked events bitmap (bits 0..59 preserved in-place for backwards compatibility; new events appended)
TRACKED_EVENTS: list[tuple[str, Callable[[PokemonB2W2Client], bool]]] = [
    # Gym leaders (1-8) - check actual defeat/clear flags (not badge bitmask, which includes received AP badges)
    ("event_defeat_cheren", lambda c: bool(c.get_flag(2414) or c.get_flag(1676) or c.get_flag(2284))),
    ("event_defeat_roxie", lambda c: bool(c.get_flag(2415) or c.get_flag(1677) or c.get_flag(2285))),
    ("event_defeat_burgh", lambda c: bool(c.get_flag(2416) or c.get_flag(1674) or c.get_flag(2286))),
    ("event_defeat_elesa", lambda c: bool(c.get_flag(2417) or c.get_flag(1673) or c.get_flag(2287))),
    ("event_defeat_clay", lambda c: bool(c.get_flag(2418) or c.get_flag(1678) or c.get_flag(2288))),
    ("event_defeat_skyla", lambda c: bool(c.get_flag(2419) or c.get_flag(1675) or c.get_flag(2289))),
    ("event_defeat_drayden", lambda c: bool(c.get_flag(2420) or c.get_flag(1679) or c.get_flag(2290))),
    ("event_defeat_marlon", lambda c: bool(c.get_flag(2421) or c.get_flag(1680) or c.get_flag(2291))),

    # Elite Four & Champion
    ("event_defeat_shauntal", lambda c: bool(c.get_flag(1558) or c.get_flag(2292) or c.get_flag(1663) or c.get_flag(2297))),
    ("event_defeat_grimsley", lambda c: bool(c.get_flag(1560) or c.get_flag(2293) or c.get_flag(1665) or c.get_flag(2298))),
    ("event_defeat_caitlin", lambda c: bool(c.get_flag(1561) or c.get_flag(2295) or c.get_flag(1666) or c.get_flag(2300))),
    ("event_defeat_marshal", lambda c: bool(c.get_flag(1559) or c.get_flag(2294) or c.get_flag(1664) or c.get_flag(2299))),
    ("event_defeat_iris", lambda c: bool(c.get_flag(1861) or c.get_flag(2296) or c.get_flag(2056) or c.get_flag(2301) or c.get_flag(2400))),

    # Story / boss events
    ("event_defeat_colress", lambda c: bool(c.get_flag(2333))),
    ("event_defeat_ghetsis", lambda c: bool(c.get_flag(1865) or c.get_flag(885))),
    ("event_defeat_kyurem_black_white", lambda c: is_legendary_defeated("kyurem", c)),
    ("event_defeat_hugh_victory_road", lambda c: bool(c.get_flag(2204) or c.get_flag(2205) or c.get_flag(2206))),

    # Multi-step quest events
    ("event_meet_route_8_fisherman", lambda c: bool(c.get_flag(791))),
    ("event_mistralton_youngster_runway", lambda c: bool(not c.get_flag(615) or c.get_flag(139))),
    ("event_village_bridge_room_noise", lambda c: bool(c.get_flag(466))),
    ("event_anville_girl_talk", lambda c: bool(not c.get_flag(864) or not c.get_flag(866) or c.get_flag(365))),
    ("event_find_musical_theatre_pansage", lambda c: bool(not c.get_flag(866) or c.get_flag(365))),
    ("event_castelia_clowns_found", lambda c: bool((c.get_flag(312) and c.get_flag(313) and c.get_flag(314)) or c.get_var(16610) >= 5 or c.get_flag(2339))),
    ("event_humilau_celestial_quest_started", lambda c: bool(c.get_var(16622) >= 1 or c.get_flag(2347))),
    ("event_celestial_tower_bell_rung", lambda c: bool(c.get_var(16622) >= 6 or c.get_flag(2347))),
    ("event_skyarrow_bridge_quest_cleared", lambda c: bool(c.get_var(16648) >= 6 or c.get_flag(2586))),

    # Goals
    ("event_defeat_cynthia", lambda c: bool(c.get_flag(1976))),
    ("event_defeat_benga", lambda c: c.get_var(16708) >= 1),
    ("event_defeat_alder", lambda c: bool(c.get_flag(2102))),
    ("event_defeat_n", lambda c: any(c.get_flag(f) for f in (2302, 2303, 2304, 2305))),
    ("event_defeat_gamefreak_morimoto", lambda c: bool(c.get_flag(1660))),
    ("event_defeat_gamefreak_nishino", lambda c: bool(c.get_flag(2111))),
    ("event_defeat_hugh", lambda c: is_trainer_defeated("hugh", c)),
    ("event_defeat_league_rematch", lambda c: is_trainer_defeated("league_rematch", c)),
    ("event_tmhm_hunt", lambda c: bool(c.get_flag(TMHM_HUNT_CASHIN_FLAG))),

    # Legendary encounters
    ("event_catch_volcarona", lambda c: is_legendary_defeated("volcarona", c)),
    ("event_catch_haxorus", lambda c: is_legendary_defeated("haxorus", c)),
    ("event_catch_cobalion", lambda c: is_legendary_defeated("cobalion", c)),
    ("event_catch_virizion", lambda c: is_legendary_defeated("virizion", c)),
    ("event_catch_terrakion", lambda c: is_legendary_defeated("terrakion", c)),
    ("event_catch_zekrom_reshiram", lambda c: is_legendary_defeated("zekrom_reshiram", c)),
    ("event_catch_kyurem", lambda c: is_legendary_defeated("kyurem", c)),
    ("event_catch_latios_latias", lambda c: is_legendary_defeated("latios_latias", c)),
    ("event_catch_uxie", lambda c: is_legendary_defeated("uxie", c)),
    ("event_catch_mesprit", lambda c: is_legendary_defeated("mesprit", c)),
    ("event_catch_azelf", lambda c: is_legendary_defeated("azelf", c)),
    ("event_catch_heatran", lambda c: is_legendary_defeated("heatran", c)),
    ("event_catch_cresselia", lambda c: is_legendary_defeated("cresselia", c)),
    ("event_catch_regirock", lambda c: is_legendary_defeated("regirock", c)),
    ("event_catch_regice", lambda c: is_legendary_defeated("regice", c)),
    ("event_catch_registeel", lambda c: is_legendary_defeated("registeel", c)),
    ("event_catch_regigigas", lambda c: is_legendary_defeated("regigigas", c)),

    # Extended story, quest & postgame unlock chains (bits 60+) - only events that gate checks/areas
    ("event_floccesy_ranch_cleared", lambda c: bool(c.get_var(16549) >= 3 or c.get_flag(2371))),          # unlocks Alder's House, Mr. Medal, Route 19 Alder gift
    ("event_pokestar_studios_cleared", lambda c: bool(c.get_var(16557) >= 2 or c.get_var(16650) >= 3 or c.get_flag(2440))),  # unlocks Virbank Harbour Grunt
    ("event_virbank_harbour_grunt", lambda c: bool(c.get_var(16556) >= 5 or c.get_flag(724))),            # unlocks Route 20 Plasma Grunt
    ("event_driftveil_rood", lambda c: bool(c.get_var(16579) >= 3 or c.get_flag(719))),                   # unlocks N's Zorua gift
    ("event_pwt_tournament_cleared", lambda c: bool(c.get_var(16582) >= 2)),                              # docks PWT Plasma Frigate
    ("event_pwt_frigate_cleared", lambda c: bool(c.get_var(16582) >= 5 or c.get_flag(962) or c.get_var(16585) >= 1)),  # unlocks Route 6 Cheren gift
    ("event_opelucid_frozen", lambda c: bool(c.get_var(16599) >= 1 or c.get_flag(800))),                  # spawns 3 Frozen Opelucid Grunts & Shadow Triad
    ("event_opelucid_grunts_cleared", lambda c: bool(c.get_flag(2105) and c.get_flag(2106) and c.get_flag(2107))),  # unlocks Frozen Opelucid Zinzolin
    ("event_giant_chasm_frigate_cleared", lambda c: bool(c.get_flag(885) or c.get_flag(1864))),           # unlocks Giant Chasm Post-Frigate crater
    ("event_hall_of_fame", lambda c: bool(c.get_flag(2400) or c.get_flag(1861) or c.get_flag(2296) or c.get_flag(2056) or c.get_flag(2301))),                                            # unlocks Postgame & N's Castle
    ("event_n_castle_cleared", lambda c: bool(c.get_flag(1708) or c.get_var(16712) >= 1)),                # unlocks N's Dark/Light Stone gift
    ("event_dragonspiral_dragon_awakened", lambda c: bool(c.get_flag(667) or c.get_flag(234) or is_legendary_defeated("zekrom_reshiram", c))),  # unlocks Kyurem & DNA Splicers
    ("event_defeat_hugh_undella_postgame", lambda c: bool(c.get_flag(2213) or c.get_flag(2214) or c.get_flag(2215) or c.get_flag(414))),  # unlocks Driftveil Hugh rematch & Undella Zinzolin gift
    ("event_pinwheel_gorm", lambda c: bool(c.get_flag(908) or c.get_flag(999))),                          # unlocks Pinwheel Cheren gift (and East Pinwheel when extra_logic=off)
    ("event_cave_of_being_opened", lambda c: bool(c.get_var(16662) >= 1)),                                # releases Uxie, Mesprit & Azelf
    ("event_regis_unlocked", lambda c: bool(c.get_flag(922) and c.get_flag(921) and c.get_flag(923))),    # unlocks Regigigas in Twist Mountain

    # Intermediate Skyarrow Bridge marathon runner stops (var 16648: 1..5; >=6 is event_skyarrow_bridge_quest_cleared)
    ("event_runner_skyarrow_bridge", lambda c: bool(c.get_var(16648) >= 1 or c.get_flag(2586))),
    ("event_runner_driftveil_drawbridge", lambda c: bool(c.get_var(16648) >= 2 or c.get_flag(2586))),
    ("event_runner_tubeline_bridge", lambda c: bool(c.get_var(16648) >= 3 or c.get_flag(2586))),
    ("event_runner_village_bridge", lambda c: bool(c.get_var(16648) >= 4 or c.get_flag(2586))),
    ("event_runner_marvelous_bridge", lambda c: bool(c.get_var(16648) >= 5 or c.get_flag(2586))),
]

# World Leaders bitmap (38 bits: 33 Gym Leaders + 4 Regional Champions + Red, flags 2600..2636 & Cynthia 1976)
WORLD_LEADER_EVENTS: list[tuple[str, int]] = [
    ("wl_flag_" + str(f), f) for f in range(2600, 2637)
] + [("wl_cynthia", 1976)]

# Town Fly unlock flags bitmap (matching TOWN_FLY_DATA order in patch/aptransceiver.py)
FLY_UNLOCK_FLAGS: list[int] = [
    2488, 2491, 2489, 2469, 2476, 2477, 2478, 2471,
    2479, 2492, 2485, 2482, 2481, 2490, 2530, 2483,
    2484, 2480, 2475, 2474, 2473, 2472, 2486,
]


async def sync_datastorage(client: PokemonB2W2Client, ctx: BizHawkClientContext) -> None:
    # Synchronises seen pokemon, caught pokemon, map ID, and tracked event bitmap flags
    if client.save_data_address == 0 or not client.data_address_confirmed:
        return

    packages: list[dict] = []
    is_battle = getattr(client, "is_battle", False)

    # Map tracking bounce packet from live PlayerState (zoneId/pos) + PlayerSave (nowSpawn/season)
    if not is_battle:
        ps_bytes = getattr(client, "_latest_map_bytes", None)
        live_bytes = getattr(client, "_latest_player_state_bytes", None)
        if ps_bytes and len(ps_bytes) >= 0x90:
            spawn_zone = int.from_bytes(ps_bytes[0x04:0x06], "little", signed=True)
            spawn_warp = int.from_bytes(ps_bytes[0x06:0x08], "little", signed=True)

            if live_bytes and len(live_bytes) >= 0x10:
                current_map = int.from_bytes(live_bytes[0x00:0x02], "little")
                loc_x = int.from_bytes(live_bytes[0x04:0x08], "little", signed=True) >> 16
                loc_z = int.from_bytes(live_bytes[0x0C:0x10], "little", signed=True) >> 16
            else:
                current_map = spawn_zone if 0 < spawn_zone < 615 else int.from_bytes(ps_bytes[0x80:0x82], "little")
                loc_x = int.from_bytes(ps_bytes[0x10:0x14], "little", signed=True) >> 16
                loc_z = int.from_bytes(ps_bytes[0x18:0x1C], "little", signed=True) >> 16

            if 0 < current_map < 615:
                current_warp = spawn_warp if spawn_zone == current_map else -1

                if getattr(client, "vars_cache", None):
                    season_id = client.get_var(16800) & 3
                else:
                    season_id = ps_bytes[0x73] & 3
                season_name = ("spring", "summer", "autumn", "winter")[season_id]

                if season_name != getattr(client, "local_season", None):
                    packages.append({
                        "cmd": "Set",
                        "key": f"pokemon_b2w2_season_{ctx.team}_{ctx.slot}",
                        "default": "spring",
                        "want_reply": False,
                        "operations": [{"operation": "replace", "value": season_name}],
                    })
                    client.local_season = season_name

                state_name = ""
                if current_map == 120:
                    if (client.get_flag(2300) or client.get_flag(2278)) and not (
                        client.get_flag(1865) or client.get_flag(885)
                    ):
                        state_name = "frozen"
                elif current_map == 552:
                    state_name = "postgame" if (client.get_flag(1861) or client.get_flag(2400)) else "pwt"

                map_state = (current_map, current_warp, state_name)
                if map_state != getattr(client, "_last_map_state", None):
                    client._last_map_state = map_state
                    client.current_map = current_map
                    packages.append({
                        "cmd": "Bounce",
                        "slots": [ctx.slot],
                        "data": {
                            "time": time.time(),
                            "map_id": current_map,
                            "warp": current_warp,
                            "x": loc_x,
                            "z": loc_z,
                            "state": state_name,
                        },
                    })

    # Process Pokédex block 54 (0x21400 + 0x08) from batched read
    if not is_battle:
        dex_raw = client.dex_caught_buffer
        if dex_raw and len(dex_raw) >= 420 and dex_raw != getattr(client, "_prev_dex_raw", None):
            client._prev_dex_raw = dex_raw
            caught_bytes = dex_raw[:84]
            seen_bytes = dex_raw[84:420]

            local_caught_pokemon: list[int] = []
            local_seen_pokemon: list[int] = []

            for s in range(1, 650):
                byte_idx = (s - 1) >> 3
                bit_mask = 1 << ((s - 1) & 7)

                if caught_bytes[byte_idx] & bit_mask:
                    local_caught_pokemon.append(s)

                if (
                    (seen_bytes[byte_idx] & bit_mask)
                    or (seen_bytes[84 + byte_idx] & bit_mask)
                    or (seen_bytes[168 + byte_idx] & bit_mask)
                    or (seen_bytes[252 + byte_idx] & bit_mask)
                ):
                    local_seen_pokemon.append(s)

            if local_seen_pokemon != getattr(client, "local_seen_pokemon", None):
                packages.append({
                    "cmd": "Set",
                    "key": f"pokemon_b2w2_seen_pokemon_{ctx.team}_{ctx.slot}",
                    "default": [],
                    "want_reply": False,
                    "operations": [{"operation": "update", "value": local_seen_pokemon}],
                })
                client.local_seen_pokemon = local_seen_pokemon

            if local_caught_pokemon != getattr(client, "local_caught_pokemon", None):
                packages.append({
                    "cmd": "Set",
                    "key": f"pokemon_b2w2_caught_pokemon_{ctx.team}_{ctx.slot}",
                    "default": [],
                    "want_reply": False,
                    "operations": [{"operation": "update", "value": local_caught_pokemon}],
                })
                client.local_caught_pokemon = local_caught_pokemon

    # Evaluate tracked events bitmap
    local_tracked_events = 0
    for idx, (_, check_fn) in enumerate(TRACKED_EVENTS):
        if check_fn(client):
            local_tracked_events |= (1 << idx)

    if local_tracked_events != getattr(client, "local_tracked_events", None):
        total_chunks = (len(TRACKED_EVENTS) + 31) // 32
        for chunk in range(total_chunks):
            chunk_val = (local_tracked_events >> (chunk * 32)) & 0xFFFFFFFF
            packages.append({
                "cmd": "Set",
                "key": f"pokemon_b2w2_tracked_events_{ctx.team}_{ctx.slot}_{chunk}",
                "default": 0,
                "want_reply": False,
                "operations": [{"operation": "or", "value": chunk_val}],
            })
        packages.append({
            "cmd": "Set",
            "key": f"pokemon_b2w2_tracked_events_{ctx.team}_{ctx.slot}",
            "default": 0,
            "want_reply": False,
            "operations": [{"operation": "or", "value": local_tracked_events & 0xFFFFFFFF}],
        })
        client.local_tracked_events = local_tracked_events

    # Evaluate World Leaders bitmap (chunked into 32-bit ints)
    local_wl_events = 0
    for idx, (_, flag_id) in enumerate(WORLD_LEADER_EVENTS):
        if client.get_flag(flag_id):
            local_wl_events |= (1 << idx)
    if local_wl_events != getattr(client, "local_wl_events", None):
        wl_chunks = (len(WORLD_LEADER_EVENTS) + 31) // 32
        for chunk in range(wl_chunks):
            chunk_val = (local_wl_events >> (chunk * 32)) & 0xFFFFFFFF
            packages.append({
                "cmd": "Set",
                "key": f"pokemon_b2w2_world_leaders_{ctx.team}_{ctx.slot}_{chunk}",
                "default": 0,
                "want_reply": False,
                "operations": [{"operation": "or", "value": chunk_val}],
            })
        client.local_wl_events = local_wl_events

    # Evaluate Fly unlock flags bitmap
    local_fly_flags = 0
    for idx, flag_id in enumerate(FLY_UNLOCK_FLAGS):
        if client.get_flag(flag_id):
            local_fly_flags |= (1 << idx)
    if local_fly_flags != getattr(client, "local_fly_flags", None):
        packages.append({
            "cmd": "Set",
            "key": f"pokemon_b2w2_fly_flags_{ctx.team}_{ctx.slot}",
            "default": 0,
            "want_reply": False,
            "operations": [{"operation": "or", "value": local_fly_flags}],
        })
        client.local_fly_flags = local_fly_flags

    if packages:
        await ctx.send_msgs(packages)
