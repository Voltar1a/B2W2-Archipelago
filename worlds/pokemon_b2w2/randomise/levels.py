from __future__ import annotations

import importlib.util
import os
import random
from typing import Any

try:
    from ..nds_compat import NARC, NintendoDSRom
    from ..patch.habitat import HABITAT_TO_ENC_FILES
    from ..patch.world_leaders_data import (
        CHAMPION_TO_REGION,
        REGION_LEADERS,
        WORLD_LEADER_BY_KEY,
        WORLD_LEADERS,
    )
except (ImportError, ValueError):
    from nds_compat import NARC, NintendoDSRom
    from patch.habitat import HABITAT_TO_ENC_FILES
    from patch.world_leaders_data import (
        CHAMPION_TO_REGION,
        REGION_LEADERS,
        WORLD_LEADER_BY_KEY,
        WORLD_LEADERS,
    )


def _load_trainer_locations() -> dict[str, tuple[Any, ...]]:
    try:
        from ..locations.trainers import TRAINER_LOCATIONS
        return TRAINER_LOCATIONS
    except Exception:
        pass
    try:
        from locations.trainers import TRAINER_LOCATIONS
        return TRAINER_LOCATIONS
    except Exception:
        pass
    tr_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "locations", "trainers.py")
    spec = importlib.util.spec_from_file_location("_b2w2_trainers_data", tr_path)
    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, "TRAINER_LOCATIONS", {})
    return {}

from .species_data import (
    ALL_SPECIES,
    SPECIES_TABLE,
    get_level_appropriate_species,
    get_species_by_type,
)
from .pokemon import (
    WORLD_LEADER_TYPES,
    SPECIALIST_CLASS_TYPES,
    _is_enabled,
)

# B2W2 0..8 badge milestone curve (Cheren 13, Roxie 18, Burgh 24, Elesa 30, Clay 33, Skyla 39, Drayden 48, Marlon 51, Iris 59)
B2W2_CAPS: tuple[int, ...] = (13, 18, 24, 30, 33, 39, 48, 51, 59)

# Mapping from each habitat list file index (0..57 in a/2/9/6, matching HABITAT_TO_ENC_FILES) to B2W2 region
HABITAT_TO_REGION: dict[int, str | tuple[str, ...]] = {
    0: "Route 4",
    1: "Route 15",
    2: "Route 21",
    3: "Clay Tunnel",
    4: "Twist Mountain",
    5: "Village Bridge - East",
    6: "Dragonspiral Tower",
    7: "Relic Passage",
    8: "Route 16",
    9: "Route 5",
    10: "Marvelous Bridge",
    11: "Abundant Shrine",
    12: "Undella Town",
    13: "Route 6",
    14: "Undella Bay",
    15: "Wellspring Cave",
    16: "Nature Preserve",
    17: "Route 18",
    18: "Giant Chasm",
    19: "Route 7",
    20: "Victory Road",
    21: "Relic Castle",
    22: "Striaton City",
    23: "Route 19",
    24: "Aspertia City",
    25: "Route 8",
    26: "Floccesy Ranch",
    27: "Strange House",
    28: "Route 20",
    29: "Virbank City",
    30: "Castelia Sewers",
    31: "Route 9",
    32: "Virbank Complex",
    33: "P2 Laboratory",
    34: "Castelia City",
    35: "Pinwheel Forest",
    36: "Humilau City",
    37: "Reversal Mountain",
    38: "Dreamyard",
    39: "Celestial Tower",
    40: "Route 22",
    41: "Desert Resort",
    42: "Route 11",
    43: "Route 17",
    44: "Route 1",
    45: "Route 23",
    46: "Moor of Icirrus",
    47: "Route 12",
    48: "Route 2",
    49: "Mistralton Cave",
    50: "Route 13",
    51: "Route 3",
    52: "Icirrus City",
    53: "Driftveil Drawbridge",
    54: "Seaside Cave",
    55: "Lostlorn Forest",
    56: "Route 14",
    57: "Chargestone Cave",
}

# First rival battle in Aspertia City - always Lv 5 with 1 Pokémon
STARTER_RIVAL_TIDS: frozenset[int] = frozenset({161, 162, 163})

# World Leader trainer IDs grouped by tier
SECRET_GYM_TIDS: dict[int, str] = {
    sf.trainer_id: sf.region
    for sf in WORLD_LEADERS
    if sf.tier == "gym_leader"
}
SECRET_CHAMPION_BY_TID: dict[int, str] = {
    sf.trainer_id: sf.key
    for sf in WORLD_LEADERS
    if sf.tier == "champion"
}
SECRET_CHAMPION_TIDS: frozenset[int] = frozenset(SECRET_CHAMPION_BY_TID.keys())

# Trainers excluded from level scaling:
DO_NOT_ADJUST_TRAINERS: frozenset[int] = frozenset({
    # E4 & Iris rematches (Normal + Challenge)
    777, 143,  # Shauntal
    778, 145,  # Grimsley
    779, 144,  # Marshal
    780, 146,  # Caitlin
    781, 536,  # Champion Iris
    # Postgame Top Trainers
    582,       # Alder
    456,       # Cynthia
    201, 202,  # Benga (Black Tower / White Treehollow)
    140, 591,  # Post-HoF Morimoto & Nishino
    693, 694, 695,  # Post-Game Hugh (Undella)
    696, 697, 698,  # Post-HoF Hugh (Driftveil)
    782, 783, 784, 785,  # Seasonal N (N's Castle)
})

# Trainer classes treated as major bosses (get boss party size, boss AI difficulty byte, and s_ceil boss cap)
BOSS_TRAINER_CLASSES: frozenset[int] = frozenset({
    78, 79, 80, 81,              # Elite Four (Shauntal, Marshal, Grimsley, Caitlin)
    112, 113, 114, 115, 116, 117, 118, 119,  # Unova Gym Leaders
    145,                         # Rival Hugh
    186, 195,                    # Colress
    191,                         # Zinzolin
    193,                         # Champion Iris
})

BOSS_TRAINER_IDS: frozenset[int] = frozenset({
    345,  # Ghetsis
    357,  # Nishino (first fight)
    592,  # Morimoto (first fight)
}) | frozenset(SECRET_GYM_TIDS.keys()) | SECRET_CHAMPION_TIDS

# Multi-battle (2v2 with partner) trainer IDs: B2W2 caps each participant at 3 Pokémon (6 per side)
MULTI_BATTLE_TIDS: frozenset[int] = frozenset({
    # AI Partners
    496,                         # Striaton Trio Partner
    *range(360, 366),            # Nimbasa Multi Battle Partners
    *range(588, 591),            # Castelia Sewers Hugh Partners
    *range(701, 704),            # Lacunosa Town Hugh Partners
    *range(368, 372),            # Plasma Frigate (PWT) Hugh/Cheren Partners
    *range(794, 797),            # Plasma Frigate (Route 21) Hugh Partners
    # Multi-Battle Opponents
    342, 356,                    # Castelia Sewers Grunts with Hugh
    704, 705,                    # Lacunosa Town Zinzolin + Grunt
    732, 733,                    # Nimbasa City Ingo + Emmet
    374, 375, 376, 377,          # Plasma Frigate (PWT) Grunts with Cheren/Hugh
    347, 797, 798, 799,          # Plasma Frigate (Route 21) Zinzolin + Grunts with Hugh
    494, 495,                    # Striaton City Striaton Trio
    836, 848,                    # World Leaders tag-team Wallace + Steven
    842, 851,                    # World Leaders tag-team Tate & Liza
})


LEADER_TRAINER_CLASSES: frozenset[int] = frozenset({
    78, 79, 80, 81,                          # Elite Four (Shauntal, Marshal, Grimsley, Caitlin)
    112, 113, 114, 115, 116, 117, 118, 119,  # Unova Gym Leaders
    193,                                     # Champion Iris
})

_HEALING_POTION_IDS: frozenset[int] = frozenset({17, 23, 24, 25, 26})


def _potion_for_level(level: int) -> int:
    if level <= 15:
        return 17  # Potion
    if level <= 23:
        return 26  # Super Potion
    if level <= 45:
        return 25  # Hyper Potion
    if level <= 54:
        return 24  # Max Potion
    return 23      # Full Restore


def _apply_leader_potions(tdata: bytearray, tid: int, trainer_class: int, ace_level: int) -> None:
    if len(tdata) < 12:
        return
    is_unova_leader = trainer_class in LEADER_TRAINER_CLASSES
    is_world_gym = tid in SECRET_GYM_TIDS
    is_world_champ = tid in SECRET_CHAMPION_TIDS
    if not (is_unova_leader or is_world_gym or is_world_champ):
        return

    potion_id = _potion_for_level(ace_level)
    if is_unova_leader:
        # Preserve each Unova leader's vanilla healing item count (1 for Gym/E4, 3 for Iris)
        replaced = False
        for slot in range(4):
            off = 4 + slot * 2
            cur = int.from_bytes(tdata[off : off + 2], "little")
            if cur in _HEALING_POTION_IDS:
                tdata[off : off + 2] = potion_id.to_bytes(2, "little")
                replaced = True
        if not replaced:
            tdata[4:6] = potion_id.to_bytes(2, "little")
    elif is_world_gym:
        tdata[4:12] = potion_id.to_bytes(2, "little") + b"\x00" * 6
    else:
        champ_key = SECRET_CHAMPION_BY_TID.get(tid, "")
        count = 3 if champ_key == "red" else (1 if champ_key in ("steven", "wallace") else 2)
        slots = [potion_id] * count + [0] * (4 - count)
        for slot, item_id in enumerate(slots):
            tdata[4 + slot * 2 : 6 + slot * 2] = item_id.to_bytes(2, "little")


def _parse_adjust_flags(options: dict[str, Any]) -> tuple[bool, bool]:
    raw = options.get("adjust_levels", [])
    if isinstance(raw, bool):
        return (raw, raw)
    if isinstance(raw, str):
        items = [raw]
    elif isinstance(raw, (list, set, tuple)):
        items = list(raw)
    else:
        items = []

    norm = {str(x).strip().casefold().replace("_", " ") for x in items}
    wild_sphere = "wild by sphere" in norm or "wild" in norm
    trainer_sphere = "trainer by sphere" in norm or "trainer" in norm
    return wild_sphere, trainer_sphere


def _parse_modify_calcs(options: dict[str, Any]) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    mod_value = options.get("modify_levels")
    if not mod_value:
        return [], []

    mode_aliases = {"multiply": 0, "add": 1, "power": 2}
    raw_calcs: list[dict[str, Any]] = []
    if isinstance(mod_value, dict):
        raw_calcs.append({
            "type": "Wild",
            "mode": mod_value.get("Wild mode", 0),
            "value": mod_value.get("Wild value", 100),
        })
        raw_calcs.append({
            "type": "Trainer",
            "mode": mod_value.get("Trainer mode", 0),
            "value": mod_value.get("Trainer value", 100),
        })
    elif isinstance(mod_value, list):
        raw_calcs = [c for c in mod_value if isinstance(c, dict)]

    wild_calcs: list[tuple[int, int]] = []
    trainer_calcs: list[tuple[int, int]] = []
    for calc in raw_calcs:
        raw_mode = calc.get("mode", 0)
        mode = mode_aliases.get(str(raw_mode).casefold(), raw_mode) if isinstance(raw_mode, str) else int(raw_mode)
        value = int(calc.get("value", 100 if mode != 1 else 0))
        if {0: 100, 1: 0, 2: 100}.get(mode, 100) == value:
            continue
        t_str = str(calc.get("type", "")).casefold()
        if t_str == "wild":
            wild_calcs.append((mode, value))
        elif t_str == "trainer":
            trainer_calcs.append((mode, value))
    return wild_calcs, trainer_calcs


def _apply_modify_calcs(calcs: list[tuple[int, int]], level: int) -> int:
    lvl = level
    for mode, value in calcs:
        if mode == 0:
            lvl = (lvl * value) // 100
        elif mode == 1:
            lvl = lvl + value
        elif mode == 2:
            lvl = int(lvl ** (value / 100))
        lvl = max(1, min(100, lvl))
    return lvl


def _calc_region_cap(
    region: str | tuple[str, ...],
    use_sphere: bool,
    region_caps: dict[str, list[int] | tuple[int, int]],
    region_distances: dict[str, int],
    max_distance: int,
) -> tuple[int, int]:
    regions = region if isinstance(region, tuple) else (region,)

    if use_sphere and region_caps:
        found = []
        for r in regions:
            cap = region_caps.get(r)
            if cap is not None:
                if isinstance(cap, (list, tuple)) and len(cap) >= 2:
                    found.append((int(cap[0]), int(cap[1])))
                else:
                    c_int = int(cap)
                    found.append((max(5, c_int - 4), c_int))
        if found:
            return min(found, key=lambda pair: (pair[0], pair[1]))

    # Distance-based fallback formula
    dists = [region_distances[r] for r in regions if r in region_distances]
    dist = min(dists) if dists else 0
    max_d = max(1, max_distance)
    eff_d = max(0, dist - 1)
    eff_max_d = max(1, max_d - 1)
    s_floor = 5
    s_top = 66
    num_steps = max(1, eff_max_d + 1)
    k = min(eff_d, num_steps - 1)
    reg_lvl = s_floor + round(k * (s_top - s_floor) / max(1, num_steps - 1)) if num_steps > 1 else s_floor
    return reg_lvl, min(75, reg_lvl + 4)


def _get_base_party_size(level: int) -> int:
    if level <= 18:
        return 1
    elif level <= 36:
        return 2
    elif level <= 48:
        return 3
    elif level <= 60:
        return 4
    else:
        return 5


# Return (target_count, level_shift) for a trainer
def _get_party_size_and_shift(
    level: int,
    is_boss: bool,
    rng: random.Random,
    battle_type: int = 0,
) -> tuple[int, int]:
    if battle_type == 1:
        min_count = 2
    elif battle_type in (2, 3):
        min_count = 3
    else:
        min_count = 1

    base = _get_base_party_size(level)
    if is_boss:
        return max(min_count, min(6, base + 1)), 0

    reg_base = min(3, base)
    valid_deltas = [d for d in (-1, 0, 1) if min_count <= reg_base + d <= 4]
    if valid_deltas:
        delta = rng.choice(valid_deltas)
        return reg_base + delta, -2 * delta

    # Fallback when battle_type minimum exceeds reg_base + 1 (e.g. Triple/Rotation at Lv <= 18)
    target_count = max(min_count, min(4, reg_base))
    return target_count, -2 * (target_count - reg_base)


def _build_trainer_region_map() -> dict[int, tuple[str, str]]:
    tid_map: dict[int, tuple[str, str]] = {}
    for loc_name, tup in _load_trainer_locations().items():
        flag = tup[1]
        reg = tup[2]
        if not reg:
            continue
        if flag is not None and flag >= 1521:
            tid_map[flag - 1520] = (reg, loc_name)
        if len(tup) > 4 and tup[4]:
            for af in tup[4]:
                if af >= 1521:
                    tid_map[af - 1520] = (reg, loc_name)
    for sf in WORLD_LEADERS:
        tid_map[sf.trainer_id] = (sf.region, sf.location_name)

    # Multi-battle AI partner trainer IDs (DoubleTrainerBattle arg0) so partners scale with their zone
    partner_entries: tuple[tuple[int, str, str], ...] = (
        (496, "Striaton City", "Striaton City - Striaton Trio Partner"),
        *((t, "Nimbasa City", "Nimbasa City - Multi Battle Partner") for t in range(360, 366)),
        *((t, "Castelia Sewers", "Castelia Sewers - Hugh Multi Battle Partner") for t in range(588, 591)),
        *((t, "Lacunosa Town", "Lacunosa Town - Hugh Multi Battle Partner") for t in range(701, 704)),
        *((t, "Plasma Frigate (PWT)", "Plasma Frigate (PWT) - Multi Battle Partner") for t in range(368, 372)),
        *((t, "Plasma Frigate (Route 21)", "Plasma Frigate (Route 21) - Hugh Multi Battle Partner") for t in range(794, 797)),
    )
    for ptid, preg, ploc in partner_entries:
        tid_map.setdefault(ptid, (preg, ploc))
    return tid_map


def _is_boss_trainer(tid: int, trainer_class: int) -> bool:
    return tid in BOSS_TRAINER_IDS or trainer_class in BOSS_TRAINER_CLASSES


# Scale wild encounter levels (a/1/2/7) using sphere caps and ModifyLevels
def scale_wild_levels(rom: NintendoDSRom, options: dict[str, Any], rng: random.Random) -> None:
    wild_sphere, _ = _parse_adjust_flags(options)
    wild_calcs, _ = _parse_modify_calcs(options)
    wild_adjust = wild_sphere
    if not wild_adjust and not wild_calcs:
        return

    slot_data = options.get("slot_data", {})
    region_caps = slot_data.get("region_caps", {}) if isinstance(slot_data, dict) else {}
    region_distances = slot_data.get("region_distances", {}) if isinstance(slot_data, dict) else {}
    max_distance = int(slot_data.get("max_region_distance", 1) if isinstance(slot_data, dict) else 1) or 1

    # If wild randomisation is disabled, devolve/evolve vanilla wild species to match their new level
    wild_rand_on = _is_enabled(options.get("randomise_wild_pokemon", False))

    enc_file_region_override: dict[int, str | tuple[str, ...]] = {
        8: "Pinwheel Forest Outside",
        9: "Pinwheel Forest",
        33: ("Route 22", "Giant Chasm"),
        35: "Giant Chasm - Post-Frigate",
        36: "Giant Chasm - Post-Frigate",
        102: ("Wellspring Cave", "Wellspring Cave - Clay Tunnel Side"),
        103: "Wellspring Cave - B1F",
    }

    narc = NARC(rom.getFileByName("a/1/2/7"))
    for h_idx in range(58):
        enc_indices = HABITAT_TO_ENC_FILES.get(h_idx, ())
        region = HABITAT_TO_REGION.get(h_idx)
        if not enc_indices or region is None:
            continue

        default_reg_lvl, _ = _calc_region_cap(region, wild_sphere, region_caps, region_distances, max_distance)

        for file_idx in enc_indices:
            if file_idx >= len(narc.files):
                continue
            if file_idx in enc_file_region_override:
                reg_lvl, _ = _calc_region_cap(
                    enc_file_region_override[file_idx], wild_sphere, region_caps, region_distances, max_distance
                )
            else:
                reg_lvl = default_reg_lvl
            fdata = bytearray(narc.files[file_idx])
            if len(fdata) < 232:
                continue

            season_count = len(fdata) // 232
            for season in range(season_count):
                season_offset = season * 232 + 8
                for slot in range(56):
                    slot_offset = season_offset + slot * 4
                    raw_species = int.from_bytes(fdata[slot_offset:slot_offset + 2], "little")
                    dex_num = raw_species & 0x7FF
                    if dex_num == 0:
                        continue

                    if wild_adjust:
                        max_l = max(2, min(100, reg_lvl - 2))
                        min_l = max(2, min(100, reg_lvl - 4))
                    else:
                        min_l = fdata[slot_offset + 2]
                        max_l = fdata[slot_offset + 3]

                    if wild_calcs:
                        min_l = _apply_modify_calcs(wild_calcs, min_l)
                        max_l = _apply_modify_calcs(wild_calcs, max_l)

                    min_l = max(1, min(100, min_l))
                    max_l = max(min_l, min(100, max_l))

                    fdata[slot_offset + 2] = min_l
                    fdata[slot_offset + 3] = max_l

                    if not wild_rand_on and wild_adjust:
                        avg_lvl = (min_l + max_l) // 2
                        new_species = get_level_appropriate_species(dex_num, avg_lvl, rng)
                        if new_species != dex_num:
                            form = (season if season < 4 else 0) if new_species in (585, 586) else 0
                            new_raw = (form << 11) | (new_species & 0x7FF)
                            fdata[slot_offset:slot_offset + 2] = new_raw.to_bytes(2, "little")

            narc.files[file_idx] = bytes(fdata)

    rom.setFileByName("a/1/2/7", narc.save())

    def _scale_single_level(orig_lvl: int, region: str) -> int:
        if wild_adjust:
            reg_lvl, _ = _calc_region_cap(region, wild_sphere, region_caps, region_distances, max_distance)
            lvl = max(2, min(100, reg_lvl - 2))
        else:
            lvl = orig_lvl
        if wild_calcs:
            lvl = _apply_modify_calcs(wild_calcs, lvl)
        return max(1, min(100, lvl))

    # Scale static, legendary, gift, and fossil Pokémon levels in a/0/5/6
    _script_regions: dict[int, str] = {
        32: "Nacrene City",             # Uxie
        208: "Driftveil City",          # N's Zorua
        304: "Dreamyard",               # Latios / Latias
        364: "Relic Castle",            # Volcarona
        426: "Dragonspiral Tower",      # Reshiram / Zekrom
        480: "Undella Bay",             # Jellicent
        526: "Marvelous Bridge",        # Cresselia & Magikarp salesman
        652: "Route 4",                 # Mandibuzz
        664: "Route 6",                 # Seasonal Deerling
        684: "Celestial Tower",         # Mesprit
        730: "Route 11",                # Virizion
        740: "Route 13",                # Cobalion
        880: "Floccesy Town",           # Benga's Gible / Dratini
        948: "Route 22",                # Terrakion
        950: "Route 23",                # Azelf
        988: "Castelia City",           # Amanita's Eevee
        1018: "Twist Mountain",         # Regigigas
        1030: "Seaside Cave",           # Crustle
        1068: "Reversal Mountain",      # Heatran (B2)
        1080: "Reversal Mountain",      # Heatran (W2)
        1102: "Route 4",                # Braviary
        1168: "Nature Preserve",        # Shiny Haxorus
        1208: "Giant Chasm - Post-Frigate",  # Kyurem / Black & White Kyurem
        1222: "Clay Tunnel - Strength", # Regirock
        1224: "Clay Tunnel - Strength", # Regice
        1226: "Clay Tunnel - Strength", # Registeel
        1253: "Nacrene City",           # Fossils
    }
    a056_raw = rom.getFileByName("a/0/5/6")
    if a056_raw is not None:
        try:
            try:
                from ..patch.script_editing import disassemble, assemble
            except (ImportError, ValueError):
                from patch.script_editing import disassemble, assemble
            a056 = NARC(a056_raw)
            mod_056 = False
            for sidx, reg in _script_regions.items():
                if sidx >= len(a056.files) or len(a056.files[sidx]) < 8:
                    continue
                try:
                    sf = disassemble(a056.files[sidx])
                except Exception:
                    continue
                scr_mod = False
                for line in sf.lines:
                    if line.type != "command" or not line.parts:
                        continue
                    cmd = line.parts[0]
                    if cmd in ("StartWildBattle", "CallWildBattleEx") and len(line.parts) >= 3:
                        if isinstance(line.parts[2], int) and 1 <= line.parts[2] <= 100:
                            line.parts[2] = _scale_single_level(line.parts[2], reg)
                            scr_mod = True
                    elif cmd in ("GivePokèmon", "GivePKM (0x10E)") and len(line.parts) >= 5:
                        if isinstance(line.parts[4], int) and 1 <= line.parts[4] <= 100:
                            line.parts[4] = _scale_single_level(line.parts[4], reg)
                            scr_mod = True
                    elif cmd == "PokePartyAddNPoke" and len(line.parts) >= 4:
                        if isinstance(line.parts[3], int) and 1 <= line.parts[3] <= 100:
                            line.parts[3] = _scale_single_level(line.parts[3], reg)
                            scr_mod = True
                if scr_mod:
                    a056.files[sidx] = bytes(assemble(sf))
                    mod_056 = True
            if mod_056:
                rom.setFileByName("a/0/5/6", a056.save())
        except Exception:
            pass

    # Scale Foongus/Amoonguss overworld trap ball levels (param0 in a/1/2/6)
    a012_raw = rom.getFileByName("a/0/1/2")
    a126_raw = rom.getFileByName("a/1/2/6")
    if a012_raw is not None and a126_raw is not None:
        import struct as _st
        zd = NARC(a012_raw).files[0]
        a126 = NARC(a126_raw)
        ent_to_reg: dict[int, str] = {}
        for z_id, reg in ((331, "Route 6"), (337, "Route 7"), (365, "Route 11"), (474, "Route 22"), (475, "Route 23")):
            if z_id * 48 + 24 <= len(zd):
                ent_to_reg[_st.unpack_from("<H", zd, z_id * 48 + 22)[0]] = reg
        mod_126 = False
        for ent_id, reg in ent_to_reg.items():
            if ent_id >= len(a126.files) or len(a126.files[ent_id]) < 8:
                continue
            raw_ent = bytearray(a126.files[ent_id])
            n_20, n_ow = raw_ent[4], raw_ent[5]
            base_off = 8 + 20 * n_20
            if base_off + n_ow * 36 > len(raw_ent):
                continue
            ent_mod = False
            for k in range(n_ow):
                off = base_off + k * 36
                scr_id = _st.unpack_from("<H", raw_ent, off + 10)[0]
                if scr_id in (10520, 10521):
                    orig_lvl = _st.unpack_from("<H", raw_ent, off + 14)[0]
                    if 1 <= orig_lvl <= 100:
                        _st.pack_into("<H", raw_ent, off + 14, _scale_single_level(orig_lvl, reg))
                        ent_mod = True
            if ent_mod:
                a126.files[ent_id] = bytes(raw_ent)
                mod_126 = True
        if mod_126:
            rom.setFileByName("a/1/2/6", a126.save())

    # Scale in-game NPC trade levels (a/1/6/3)
    a163_raw = rom.getFileByName("a/1/6/3")
    if a163_raw is not None:
        a163 = NARC(a163_raw)
        _trade_regions: dict[int, str] = {
            **{i: "Nimbasa City" for i in range(24)},  # Curtis / Yancy trades
            24: "Route 4",        # Petilil
            25: "Route 4",        # Cottonee
            26: "Route 7",        # Gigalith
            27: "Humilau City",   # Tangrowth
            28: "Route 15",       # Rotom
            29: "Accumula Town",  # Ambipom
            30: "Accumula Town",  # Alakazam
        }
        mod_163 = False
        for idx, reg in _trade_regions.items():
            if idx >= len(a163.files) or len(a163.files[idx]) < 16:
                continue
            fdata = bytearray(a163.files[idx])
            orig_lvl = int.from_bytes(fdata[12:16], "little")
            if 1 <= orig_lvl <= 100:
                new_lvl = _scale_single_level(orig_lvl, reg)
                fdata[12:16] = new_lvl.to_bytes(4, "little")
                a163.files[idx] = bytes(fdata)
                mod_163 = True
        if mod_163:
            rom.setFileByName("a/1/6/3", a163.save())


# Scale trainer levels, party sizes, AI difficulty bytes, and evolutions (a/0/9/1 & a/0/9/2)
def scale_trainer_levels(rom: NintendoDSRom, options: dict[str, Any], rng: random.Random) -> None:
    _, trainer_sphere = _parse_adjust_flags(options)
    _, trainer_calcs = _parse_modify_calcs(options)
    trainer_adjust = trainer_sphere
    if not trainer_adjust and not trainer_calcs:
        return

    slot_data = options.get("slot_data", {})
    region_caps = slot_data.get("region_caps", {}) if isinstance(slot_data, dict) else {}
    region_distances = slot_data.get("region_distances", {}) if isinstance(slot_data, dict) else {}
    max_distance = int(slot_data.get("max_region_distance", 1) if isinstance(slot_data, dict) else 1) or 1

    trainer_rand_on = _is_enabled(options.get("randomise_trainer_pokemon", False))
    tid_to_info = _build_trainer_region_map()

    # Precompute World Leader Champion ace levels based on their region's strongest Gym Leader (+2)
    # and Red based on the strongest regional Champion (+4)
    champ_ace_by_tid: dict[int, int] = {}
    if trainer_adjust:
        for champ_key, reg_key in CHAMPION_TO_REGION.items():
            champ_sf = WORLD_LEADER_BY_KEY.get(champ_key)
            if champ_sf is None:
                continue
            leader_aces = [
                _calc_region_cap(
                    WORLD_LEADER_BY_KEY[lk].region,
                    trainer_sphere,
                    region_caps,
                    region_distances,
                    max_distance,
                )[1]
                for lk in REGION_LEADERS.get(reg_key, ())
                if lk in WORLD_LEADER_BY_KEY
            ]
            if leader_aces:
                champ_ace_by_tid[champ_sf.trainer_id] = max(5, min(100, max(leader_aces) + 2))
                if champ_key == "steven":
                    wallace_sf = WORLD_LEADER_BY_KEY.get("wallace")
                    if wallace_sf is not None:
                        champ_ace_by_tid[wallace_sf.trainer_id] = champ_ace_by_tid[champ_sf.trainer_id]
        sinnoh_aces = [
            _calc_region_cap(
                WORLD_LEADER_BY_KEY[lk].region,
                trainer_sphere,
                region_caps,
                region_distances,
                max_distance,
            )[1]
            for lk in REGION_LEADERS.get("sinnoh", ())
            if lk in WORLD_LEADER_BY_KEY
        ]
        all_champ_aces = list(champ_ace_by_tid.values())
        if sinnoh_aces:
            all_champ_aces.append(max(5, min(100, max(sinnoh_aces) + 2)))
        red_sf = WORLD_LEADER_BY_KEY.get("red")
        if red_sf is not None and all_champ_aces:
            champ_ace_by_tid[red_sf.trainer_id] = max(5, min(100, max(all_champ_aces) + 4))

    n1 = NARC(rom.getFileByName("a/0/9/1"))
    n2 = NARC(rom.getFileByName("a/0/9/2"))

    for tid in range(1, len(n1.files)):
        if tid in DO_NOT_ADJUST_TRAINERS:
            continue
        info = tid_to_info.get(tid)
        if info is None:
            continue

        tdata = bytearray(n1.files[tid])
        pdata = bytearray(n2.files[tid])
        num_pokemon = tdata[3]
        if num_pokemon == 0 or len(pdata) == 0:
            continue

        region, loc_name = info
        trainer_class = tdata[1]
        battle_type = tdata[2]
        has_custom_moves = bool(tdata[0] & 1)
        has_custom_item = bool(tdata[0] & 2)
        entry_len = 8 + (8 if has_custom_moves else 0) + (2 if has_custom_item else 0)
        kept_len = 10 if has_custom_item else 8

        # Parse original entries (stripping custom moves so B2W2 rebuilds level-up movesets)
        orig_entries: list[bytearray] = []
        for idx in range(num_pokemon):
            off = idx * entry_len
            if off + kept_len > len(pdata):
                break
            e = bytearray(pdata[off : off + kept_len])
            if has_custom_moves and has_custom_item and off + entry_len <= len(pdata):
                # In Gen 5, entry layout with both moves & item is:
                pass
            orig_entries.append(e)

        if not orig_entries:
            continue

        is_boss = _is_boss_trainer(tid, trainer_class)

        if tid in STARTER_RIVAL_TIDS:
            t_level = 5
            ace_level = 5
            target_count = 1
        elif trainer_adjust:
            if tid in champ_ace_by_tid:
                ace_level = champ_ace_by_tid[tid]
                t_level = max(5, min(100, ace_level - 2))
            else:
                reg_lvl, s_ceil = _calc_region_cap(region, trainer_sphere, region_caps, region_distances, max_distance)
                if is_boss:
                    # Bosses (Gym Leaders, World Leader Gym Leaders, E4, Iris, Colress, Ghetsis, Hugh)
                    # target the sphere ceiling on their ace, with support Pokémon 2 levels below
                    ace_level = max(5, min(100, s_ceil))
                    t_level = max(5, min(100, s_ceil - 2))
                else:
                    t_level = max(5, min(100, reg_lvl))
                    ace_level = t_level
            if trainer_calcs:
                t_level = max(1, min(100, _apply_modify_calcs(trainer_calcs, t_level)))
                ace_level = max(t_level, min(100, _apply_modify_calcs(trainer_calcs, ace_level)))
            target_count, level_shift = _get_party_size_and_shift(ace_level, is_boss, rng, battle_type)
            if level_shift != 0 and not is_boss:
                t_level = max(3, min(100, t_level + level_shift))
                ace_level = t_level
        else:
            # Only ModifyLevels active (no AdjustLevels) - preserve vanilla party sizes & relative spreads
            new_pdata = bytearray()
            changed_any = False
            for e in orig_entries:
                old_lvl = int.from_bytes(e[2:4], "little")
                new_lvl = max(1, min(100, _apply_modify_calcs(trainer_calcs, old_lvl)))
                if new_lvl != old_lvl:
                    changed_any = True
                e[2:4] = new_lvl.to_bytes(2, "little")
                if is_boss:
                    e[0] = min(250, max(25, int(new_lvl * 250 / 65)))
                else:
                    e[0] = min(250, max(15, int(0.7 * new_lvl * 250 / 65)))
                if not trainer_rand_on and abs(new_lvl - old_lvl) >= 5:
                    orig_sp = int.from_bytes(e[4:6], "little")
                    if orig_sp > 0:
                        evo_sp = get_level_appropriate_species(orig_sp, new_lvl, rng)
                        if evo_sp != orig_sp:
                            e[4:6] = evo_sp.to_bytes(2, "little")
                            e[6:8] = b"\x00\x00"
                new_pdata.extend(e)
            if changed_any:
                max_new_lvl = max(int.from_bytes(e[2:4], "little") for e in orig_entries)
                _apply_leader_potions(tdata, tid, trainer_class, max_new_lvl)
                tdata[0] &= ~1
                n1.files[tid] = bytes(tdata)
                n2.files[tid] = bytes(new_pdata)
            continue

        # Ensure Double/Triple/Rotation battle minimums and multi-battle 3-mon cap are always respected
        if battle_type == 1:
            target_count = max(2, target_count)
        elif battle_type in (2, 3):
            target_count = max(3, target_count)
        if tid in MULTI_BATTLE_TIDS:
            target_count = min(3, target_count)
        target_count = max(1, min(6, target_count))

        # Resize party while preserving the signature ace in the final slot
        if target_count < len(orig_entries):
            if target_count == 1:
                selected = [orig_entries[-1]]
            else:
                selected = orig_entries[:target_count - 1] + [orig_entries[-1]]
        elif target_count > len(orig_entries):
            theme_type = WORLD_LEADER_TYPES.get(tid) or SPECIALIST_CLASS_TYPES.get(trainer_class)
            if not theme_type and is_boss:
                # Infer primary type from first Pokémon for type-consistent boss filler
                first_sp = int.from_bytes(orig_entries[0][4:6], "little")
                sp_info = SPECIES_TABLE.get(first_sp)
                if sp_info and trainer_class not in (145, 100, 175, 234) and tid not in (345, 346, 357, 592):
                    theme_type = sp_info.types[0]
            raw_pool = get_species_by_type(theme_type) if theme_type else ALL_SPECIES
            if theme_type:
                raw_set = set(raw_pool)
                cand_pool = [c for c in raw_pool if get_level_appropriate_species(c, t_level) in raw_set] or raw_pool
            else:
                cand_pool = raw_pool
            existing_sp = {int.from_bytes(e[4:6], "little") for e in orig_entries}
            extra_needed = target_count - len(orig_entries)
            extras: list[bytearray] = []
            for _ in range(extra_needed):
                avail = [c for c in cand_pool if c not in existing_sp] or cand_pool
                chosen = rng.choice(avail)
                existing_sp.add(chosen)
                ne = bytearray(kept_len)
                ne[1] = orig_entries[0][1]
                ne[4:6] = chosen.to_bytes(2, "little")
                extras.append(ne)
            # Insert extras before the final ace slot so the ace stays last with its held item
            selected = orig_entries[:-1] + extras + [orig_entries[-1]]
        else:
            selected = orig_entries

        new_pdata = bytearray()
        for slot_idx, e in enumerate(selected):
            old_lvl = int.from_bytes(e[2:4], "little")
            slot_lvl = ace_level if (slot_idx == len(selected) - 1) else t_level
            if is_boss:
                diff_byte = min(250, max(25, int(slot_lvl * 250 / 65)))
            else:
                diff_byte = min(250, max(15, int(0.7 * slot_lvl * 250 / 65)))

            e[0] = diff_byte
            e[2:4] = slot_lvl.to_bytes(2, "little")

            # If trainer randomiser is off, evolve/devolve vanilla species when level shifted meaningfully
            if not trainer_rand_on and (old_lvl == 0 or abs(slot_lvl - old_lvl) >= 5):
                orig_sp = int.from_bytes(e[4:6], "little")
                if orig_sp > 0:
                    evo_sp = get_level_appropriate_species(orig_sp, slot_lvl, rng)
                    if evo_sp != orig_sp:
                        e[4:6] = evo_sp.to_bytes(2, "little")
                        e[6:8] = b"\x00\x00"

            new_pdata.extend(e)

        _apply_leader_potions(tdata, tid, trainer_class, ace_level)
        tdata[0] &= ~1  # Clear custom moveset bit so B2W2 auto-generates level-appropriate learnset moves
        tdata[3] = len(selected)
        n1.files[tid] = bytes(tdata)
        n2.files[tid] = bytes(new_pdata)

    rom.setFileByName("a/0/9/1", n1.save())
    rom.setFileByName("a/0/9/2", n2.save())
