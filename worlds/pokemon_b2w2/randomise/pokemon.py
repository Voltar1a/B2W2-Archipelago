from __future__ import annotations

import math
import random
from typing import Any, Callable
try:
    from ..nds_compat import NintendoDSRom
    from ..nds_compat import NARC
    from ..patch.lz11 import decomp
except (ImportError, ValueError):
    from nds_compat import NintendoDSRom
    from nds_compat import NARC
    from patch.lz11 import decomp
from .species_data import (
    SPECIES_TABLE,
    ALL_SPECIES,
    get_base_stage,
    get_level_appropriate_species,
    get_3stage_starters,
    get_species_by_type,
)


def _is_enabled(opt: Any) -> bool:
    if isinstance(opt, bool):
        return opt
    if isinstance(opt, (list, set, tuple)):
        opts = [str(x).casefold() for x in opt]
        return "randomise" in opts or "randomize" in opts or len(opts) > 0
    return bool(opt)


def _has_mod(opt: Any, name: str) -> bool:
    if isinstance(opt, (list, set, tuple)):
        target = name.casefold()
        return any(target in str(x).casefold() for x in opt)
    return False


# Gym leader, Elite Four, and boss trainer class type themes (B2W2 class IDs)
SPECIALIST_CLASS_TYPES: dict[int, str] = {
    115: "Normal",     # Cheren (Aspertia Gym)
    116: "Poison",     # Roxie (Virbank Gym)
    113: "Bug",        # Burgh (Castelia Gym)
    112: "Electric",   # Elesa (Nimbasa Gym)
    117: "Ground",     # Clay (Driftveil Gym)
    114: "Flying",     # Skyla (Mistralton Gym)
    118: "Dragon",     # Drayden (Opelucid Gym)
    119: "Water",      # Marlon (Humilau Gym)
    78: "Ghost",       # Shauntal (Elite Four)
    79: "Fighting",    # Marshal (Elite Four)
    80: "Dark",        # Grimsley (Elite Four)
    81: "Psychic",     # Caitlin (Elite Four)
    193: "Dragon",     # Champion Iris
    10: "Fire",        # Chili
    11: "Grass",       # Cilan
    12: "Water",       # Cress
    186: "Steel",      # Colress (Plasma Frigate / P2 Lab)
    195: "Steel",      # Colress (Route 4)
    191: "Ice",        # Zinzolin
    192: "Dark",       # Shadow Triad
    233: "Bug",        # Harlequin (Castelia Gym)
}

# World Leader type themes by trainer_id (excluding Blue=847, Red=849, and Cynthia=456)
WORLD_LEADER_TYPES: dict[int, str] = {
    814: "Normal",    # Whitney
    815: "Steel",     # Jasmine
    816: "Psychic",   # Sabrina
    817: "Grass",     # Erika
    818: "Rock",      # Roxanne
    819: "Poison",    # Janine
    820: "Ghost",     # Fantina
    821: "Rock",      # Roark
    822: "Fire",      # Blaine
    823: "Electric",  # Lt; Surge
    824: "Ground",    # Giovanni
    825: "Rock",      # Brock
    826: "Electric",  # Wattson
    827: "Steel",     # Byron
    828: "Fire",      # Flannery
    829: "Water",     # Misty
    830: "Fighting",  # Brawly
    831: "Normal",    # Norman
    832: "Flying",    # Winona
    833: "Grass",     # Gardenia
    834: "Water",     # Juan
    835: "Electric",  # Volkner
    836: "Water",     # Wallace
    837: "Flying",    # Falkner
    838: "Fighting",  # Maylene
    839: "Dragon",    # Lance
    840: "Bug",       # Bugsy
    841: "Fighting",  # Chuck
    842: "Psychic",   # Tate
    843: "Water",     # Crasher Wake
    844: "Ice",       # Pryce
    845: "Ice",       # Candice
    846: "Dragon",    # Clair
    848: "Steel",     # Steven
    850: "Ghost",     # Morty
    851: "Psychic",   # Liza
}

ALL_TYPES = [
    "Normal", "Fire", "Water", "Grass", "Electric", "Ice",
    "Fighting", "Poison", "Ground", "Flying", "Psychic",
    "Bug", "Rock", "Ghost", "Dragon", "Steel", "Dark",
]

LEGENDARY_SPECIES: frozenset[int] = frozenset({
    144, 145, 146, 150, 151,                          # Gen 1
    243, 244, 245, 249, 250, 251,                     # Gen 2
    377, 378, 379, 380, 381, 382, 383, 384, 385, 386, # Gen 3
    480, 481, 482, 483, 484, 485, 486, 487, 488,      # Gen 4
    489, 490, 491, 492, 493,                          # Gen 4 mythicals
    494, 638, 639, 640, 641, 642, 643, 644, 645, 646, # Gen 5
    647, 648, 649,                                    # Gen 5 mythicals
})

_NAME_TO_SPECIES_ID: dict[str, int] = {
    info.name.casefold(): sp_id for sp_id, info in SPECIES_TABLE.items()
}


def _resolve_blacklist(raw: Any) -> set[int]:
    if not raw or not isinstance(raw, (list, set, tuple, frozenset)):
        return set()
    banned: set[int] = set()
    for entry in raw:
        key = str(entry).strip().casefold()
        if not key:
            continue
        if key in ("legendaries", "legendary", "mythicals"):
            banned.update(LEGENDARY_SPECIES)
        elif key.isdigit():
            sp = int(key)
            if sp in SPECIES_TABLE:
                banned.add(sp)
        elif key in _NAME_TO_SPECIES_ID:
            banned.add(_NAME_TO_SPECIES_ID[key])
    return banned


def ensure_early_damaging_moves(
    rom: NintendoDSRom,
    species_list: tuple[int, ...] | list[int] | None = None,
) -> None:
    # Ensures starter Pokémon (and any early encounter species) have a damaging move
    a021_data = rom.getFileByName("a/0/2/1")
    a018_data = rom.getFileByName("a/0/1/8")
    if a021_data is None or a018_data is None:
        return

    moves_narc = NARC(a021_data)
    learnsets = NARC(a018_data)

    def is_damaging(m_id: int) -> bool:
        if 1 <= m_id < len(moves_narc.files):
            return moves_narc.files[m_id][3] > 0
        return False

    targets = list(species_list) if species_list is not None else list(range(1, len(learnsets.files)))
    modified = False

    for sp in targets:
        if not (1 <= sp < len(learnsets.files)):
            continue
        ldata = bytearray(learnsets.files[sp])
        if len(ldata) < 4:
            continue

        slots: list[tuple[int, int]] = []
        has_damaging = False
        earliest_damaging_idx = -1

        for s_idx in range(len(ldata) // 4):
            off = s_idx * 4
            m = int.from_bytes(ldata[off:off + 2], "little")
            lvl = int.from_bytes(ldata[off + 2:off + 4], "little")
            if m == 0xFFFF and lvl == 0xFFFF:
                break
            slots.append((m, lvl))
            if lvl <= 5 and is_damaging(m):
                has_damaging = True
            elif earliest_damaging_idx == -1 and is_damaging(m):
                earliest_damaging_idx = s_idx

        if not has_damaging:
            # Need to ensure a damaging move at level 1 in the very first slot
            if earliest_damaging_idx != -1:
                # move earliest damaging move to level 1 and place it in slot 0
                dmg_move, _ = slots[earliest_damaging_idx]
                slots.pop(earliest_damaging_idx)
                slots.insert(0, (dmg_move, 1))
            else:
                # Species has no damaging moves in its learnset at all - ABRAAAAAA bringer of crashes
                # assign a basic move: confusion for psychic, tackle for others
                dmg_move = 93 if sp in (63, 64, 65) else 33
                slots.insert(0, (dmg_move, 1))

            new_ldata = bytearray()
            for m, lvl in slots:
                new_ldata += m.to_bytes(2, "little") + lvl.to_bytes(2, "little")
            new_ldata += b"\xFF\xFF\xFF\xFF"
            learnsets.files[sp] = bytes(new_ldata)
            modified = True

    if modified:
        rom.setFileByName("a/0/1/8", learnsets.save())


def _append_starter_shiny_palettes(
    rom: NintendoDSRom,
    starters: tuple[int, int, int],
) -> None:
    try:
        src_narc = NARC(rom.getFileByName("a/0/0/4"))
        dest_narc = NARC(rom.getFileByName("a/2/0/2"))
        if len(dest_narc.files) < 42:
            return

        def _darken_rgb555(pltt_bytes: bytes) -> bytes:
            out = bytearray(len(pltt_bytes))
            for off in range(0, len(pltt_bytes) - 1, 2):
                c = int.from_bytes(pltt_bytes[off : off + 2], "little")
                r = (c & 0x1F) >> 1
                g = ((c >> 5) & 0x1F) >> 1
                b = ((c >> 10) & 0x1F) >> 1
                dark_c = (c & 0x8000) | (b << 10) | (g << 5) | r
                out[off : off + 2] = dark_c.to_bytes(2, "little")
            return bytes(out)

        shiny_files: list[bytes] = []
        for i, s in enumerate(starters):
            shiny_colors = src_narc.files[s * 20 + 19][40:72]
            orig_pltt = dest_narc.files[i * 2]
            orig_dark = dest_narc.files[i * 2 + 1]
            shiny_files.append(orig_pltt[:40] + shiny_colors + orig_pltt[72:])
            shiny_files.append(orig_dark[:40] + _darken_rgb555(shiny_colors) + orig_dark[72:])

        dest_narc.files = dest_narc.files[:42] + shiny_files
        rom.setFileByName("a/2/0/2", dest_narc.save())
    except Exception:
        pass


def randomise_starters(rom: NintendoDSRom, options: dict[str, Any], rng: random.Random) -> tuple[int, int, int]:
    # Randomises starter Pokémon choices for Bianca's gift
    opt = options.get("randomise_starter_pokemon", False)
    if not _is_enabled(opt):
        _append_starter_shiny_palettes(rom, (495, 498, 501))
        return (495, 498, 501)

    use_3stage = _has_mod(opt, "Base with 2 evolutions")
    if use_3stage:
        cand_pool = get_3stage_starters()
    else:
        cand_pool = [dex for dex, info in SPECIES_TABLE.items() if info.stage == 1]

    if len(cand_pool) < 3:
        cand_pool = get_3stage_starters()

    starters = rng.sample(cand_pool, 3)
    s_grass, s_fire, s_water = starters[0], starters[1], starters[2]

    # Store in options dict for living_room_starter patch
    options["starter_grass"] = s_grass
    options["starter_fire"] = s_fire
    options["starter_water"] = s_water

    # Also patch Aspertia lookout vanilla script (file 854 in a/0/5/6) in case living room starter is off
    try:
        scripts_narc = NARC(rom.getFileByName("a/0/5/6"))
        s854 = bytearray(scripts_narc.files[854])

        def replace_u16(data: bytearray, old_val: int, new_val: int) -> None:
            old_b = old_val.to_bytes(2, "little")
            new_b = new_val.to_bytes(2, "little")
            idx = 0
            while True:
                idx = data.find(old_b, idx)
                if idx == -1:
                    break
                data[idx:idx + 2] = new_b
                idx += 2

        replace_u16(s854, 495, s_grass)
        replace_u16(s854, 498, s_fire)
        replace_u16(s854, 501, s_water)
        scripts_narc.files[854] = bytes(s854)
        rom.setFileByName("a/0/5/6", scripts_narc.save())
    except Exception:
        pass

    # Patch starter selection screen graphics (NARC a/2/0/2 = arcid_psel) and species table (overlay 316)
    try:
        src_narc = NARC(rom.getFileByName("a/0/0/4"))
        dest_narc = NARC(rom.getFileByName("a/2/0/2"))

        def _darken_rgb555(pltt_bytes: bytes) -> bytes:
            out = bytearray(len(pltt_bytes))
            for off in range(0, len(pltt_bytes) - 1, 2):
                c = int.from_bytes(pltt_bytes[off : off + 2], "little")
                r = (c & 0x1F) >> 1
                g = ((c >> 5) & 0x1F) >> 1
                b = ((c >> 10) & 0x1F) >> 1
                dark_c = (c & 0x8000) | (b << 10) | (g << 5) | r
                out[off : off + 2] = dark_c.to_bytes(2, "little")
            return bytes(out)

        for i, s in enumerate((s_grass, s_fire, s_water)):
            # Preserve 40-byte RLCN header in PLTT (files 0, 2, 4) and PLTTDark (files 1, 3, 5)
            src_pltt_colors = src_narc.files[s * 20 + 18][40:72]
            orig_pltt = dest_narc.files[i * 2]
            dest_narc.files[i * 2] = orig_pltt[:40] + src_pltt_colors + orig_pltt[72:]

            orig_pltt_dark = dest_narc.files[i * 2 + 1]
            dest_narc.files[i * 2 + 1] = orig_pltt_dark[:40] + _darken_rgb555(src_pltt_colors) + orig_pltt_dark[72:]

            # Preserve 48-byte RGCN header in NCGR (files 12, 13, 14) so 1D mapping mode stays intact
            src_ncgr = decomp(src_narc.files[s * 20], 0)
            orig_ncgr = dest_narc.files[12 + i]
            dest_narc.files[12 + i] = orig_ncgr[:48] + src_ncgr[48:]

        # Customise starter select background colours (a/2/0/2[9, 8, 10]) and type names (a/0/0/3[169][37, 36, 35])
        personal_narc = NARC(rom.getFileByName("a/0/1/6"))
        _TYPE_NAMES = (
            "Normal", "Fighting", "Flying", "Poison", "Ground", "Rock",
            "Bug", "Ghost", "Steel", "Fire", "Water", "Grass",
            "Electric", "Psychic", "Ice", "Dragon", "Dark",
        )
        # (dark_rgb5, light_rgb5) matching vanilla Grass (9), Fire (8), Water (10) ramps
        _TYPE_RAMP = {
            0:  ((13, 12, 10), (28, 27, 24)),  # Normal
            1:  ((19,  4,  3), (30, 20, 16)),  # Fighting
            2:  (( 7, 10, 21), (22, 26, 31)),  # Flying
            3:  ((13,  2, 17), (26, 17, 30)),  # Poison
            4:  ((16, 11,  4), (30, 25, 16)),  # Ground
            5:  ((14, 11,  7), (27, 24, 18)),  # Rock
            6:  (( 9, 14,  1), (22, 29, 13)),  # Bug
            7:  (( 8,  4, 16), (20, 17, 29)),  # Ghost
            8:  ((10, 12, 15), (24, 26, 29)),  # Steel
            9:  ((21,  1,  0), (31, 30, 14)),  # Fire
            10: (( 0,  3, 20), (19, 30, 31)),  # Water
            11: (( 0, 10,  0), (12, 31, 23)),  # Grass
            12: ((20, 14,  0), (31, 30, 15)),  # Electric
            13: ((21,  2, 13), (31, 20, 27)),  # Psychic
            14: (( 4, 15, 20), (22, 31, 31)),  # Ice
            15: (( 7,  3, 21), (20, 19, 31)),  # Dragon
            16: (( 6,  4,  8), (19, 17, 22)),  # Dark
        }
        _VANILLA_TYPE_PAL = {11: dest_narc.files[9], 9: dest_narc.files[8], 10: dest_narc.files[10]}
        _NEUTRAL_PAL = dest_narc.files[7]
        _SLOT_PAL_IDX = (9, 8, 10)
        _SLOT_MSG_IDX = (37, 36, 35)

        def _tint_bg_palette(type_id: int) -> bytes:
            if type_id in _VANILLA_TYPE_PAL:
                return _VANILLA_TYPE_PAL[type_id]
            dark_rgb, light_rgb = _TYPE_RAMP.get(type_id, ((10, 10, 10), (28, 28, 28)))
            out = bytearray(_NEUTRAL_PAL)
            for c_idx in range(128, 256):
                off = 40 + c_idx * 2
                if off + 2 > len(out):
                    break
                c = int.from_bytes(_NEUTRAL_PAL[off : off + 2], "little")
                lum = ((c & 0x1F) + ((c >> 5) & 0x1F) + ((c >> 10) & 0x1F)) / (3.0 * 31.0)
                r = max(0, min(31, int(round(dark_rgb[0] + (light_rgb[0] - dark_rgb[0]) * lum))))
                g = max(0, min(31, int(round(dark_rgb[1] + (light_rgb[1] - dark_rgb[1]) * lum))))
                b = max(0, min(31, int(round(dark_rgb[2] + (light_rgb[2] - dark_rgb[2]) * lum))))
                out[off : off + 2] = ((b << 10) | (g << 5) | r).to_bytes(2, "little")
            return bytes(out)

        try:
            from ..patch.text import decode as _txt_decode, encode as _txt_encode, insert_line as _txt_insert
        except (ImportError, ValueError):
            from patch.text import decode as _txt_decode, encode as _txt_encode, insert_line as _txt_insert

        a003 = NARC(rom.getFileByName("a/0/0/3"))
        t169 = _txt_decode(a003.files[169])
        for i, s in enumerate((s_grass, s_fire, s_water)):
            p_bytes = personal_narc.files[s]
            t1 = p_bytes[6] if len(p_bytes) > 7 else 0
            t2 = p_bytes[7] if len(p_bytes) > 7 else t1
            dest_narc.files[_SLOT_PAL_IDX[i]] = _tint_bg_palette(t1)
            n1 = _TYPE_NAMES[t1] if t1 < len(_TYPE_NAMES) else "Normal"
            n2 = _TYPE_NAMES[t2] if t2 < len(_TYPE_NAMES) else n1
            type_str = n1 if t1 == t2 else f"{n1}/{n2}"
            label = f"[c_bd02_#0]The {type_str}-type Pokémon[NextLine][c_bd02_#0][c_101_#1_1]"
            _txt_insert(t169, 0, _SLOT_MSG_IDX[i], label)
        a003.files[169] = _txt_encode(t169)
        rom.setFileByName("a/0/0/3", a003.save())

        rom.setFileByName("a/2/0/2", dest_narc.save())
    except Exception:
        pass

    try:
        try:
            from ..nds_compat import saveOverlayTable
        except (ImportError, ValueError):
            from nds_compat import saveOverlayTable
        overlay_table = rom.loadArm9Overlays()
        if 316 in overlay_table:
            ov316 = overlay_table[316]
            ov316_data = bytearray(ov316.data)
            ov316_data[0x2c14:0x2c16] = s_grass.to_bytes(2, "little")
            ov316_data[0x2c16:0x2c18] = s_fire.to_bytes(2, "little")
            ov316_data[0x2c18:0x2c1a] = s_water.to_bytes(2, "little")
            ov316.data = bytes(ov316_data)
            rom.files[ov316.fileID] = ov316.save(compress=ov316.compressed)
            rom.arm9OverlayTable = saveOverlayTable(overlay_table)
    except Exception:
        pass

    _append_starter_shiny_palettes(rom, (s_grass, s_fire, s_water))
    ensure_early_damaging_moves(rom, (s_grass, s_fire, s_water))
    return (s_grass, s_fire, s_water)


def _load_species_bst(rom: NintendoDSRom) -> dict[int, int]:
    bst: dict[int, int] = {}
    raw = rom.getFileByName("a/0/1/6")
    if raw is None:
        return bst
    personal = NARC(raw)
    for sp in range(1, min(650, len(personal.files))):
        fdata = personal.files[sp]
        if len(fdata) >= 6:
            bst[sp] = fdata[0] + fdata[1] + fdata[2] + fdata[3] + fdata[4] + fdata[5]
    return bst


def _parse_weighted_bst(options: dict[str, Any]) -> float:
    raw = options.get("weighted_bst", 0)
    if isinstance(raw, bool):
        return 1.0 if raw else 0.0
    try:
        return max(0.0, min(100.0, float(raw))) / 100.0
    except Exception:
        return 0.0


def _weighted_bst_choice(
    cands: list[int],
    target_bst: int,
    bst_map: dict[int, int],
    strength: float,
    rng: random.Random,
    eval_fn: Callable[[int], int] | None = None,
) -> int:
    if strength <= 0.0 or target_bst <= 0 or not bst_map or len(cands) <= 1:
        return rng.choice(cands)
    sigma = 40.0 + (1.0 - strength) * 140.0
    inv_2s2 = 0.5 / (sigma * sigma)
    weights: list[float] = []
    for c in cands:
        sp = eval_fn(c) if eval_fn is not None else c
        diff = bst_map.get(sp, target_bst) - target_bst
        weights.append(math.exp(-(diff * diff) * inv_2s2) + 1e-6)
    return rng.choices(cands, weights=weights, k=1)[0]


def randomise_wild_pokemon(rom: NintendoDSRom, options: dict[str, Any], rng: random.Random) -> None:
    # Randomises wild encounters across all 135 zone tables in NARC a/1/2/7
    opt = options.get("randomise_wild_pokemon", False)
    if not _is_enabled(opt):
        return

    try:
        from ..patch.habitat import HABITAT_TO_ENC_FILES
    except (ImportError, ValueError):
        from patch.habitat import HABITAT_TO_ENC_FILES

    level_appropriate = _has_mod(opt, "Level appropriate evolutions")
    type_themed = _has_mod(opt, "Type themed areas")
    global_1_to_1 = _has_mod(opt, "Global 1 to 1")
    bst_strength = _parse_weighted_bst(options)
    bst_map = _load_species_bst(rom) if bst_strength > 0.0 else {}
    wild_blacklist = _resolve_blacklist(options.get("wild_randomisation_blacklist", []))
    allowed_all = [s for s in ALL_SPECIES if s not in wild_blacklist] or ALL_SPECIES
    global_map: dict[int, int] = {}

    narc = NARC(rom.getFileByName("a/1/2/7"))
    for h_idx in range(58):
        enc_indices = HABITAT_TO_ENC_FILES[h_idx]
        # Pick theme type once per habitat area if enabled
        theme_type = rng.choice(ALL_TYPES) if type_themed else None
        raw_type_cands = [s for s in get_species_by_type(theme_type) if s not in wild_blacklist] if theme_type else allowed_all
        if not raw_type_cands:
            raw_type_cands = allowed_all
        if theme_type and level_appropriate:
            raw_set = set(raw_type_cands)
            type_cands = [c for c in raw_type_cands if get_base_stage(c) in raw_set] or raw_type_cands
        else:
            type_cands = raw_type_cands
        area_map: dict[int, int] = global_map if global_1_to_1 else {}

        for file_idx in enc_indices:
            if file_idx >= len(narc.files):
                continue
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

                    min_lvl = fdata[slot_offset + 2]
                    max_lvl = fdata[slot_offset + 3]
                    avg_lvl = (min_lvl + max_lvl) // 2

                    if dex_num not in area_map:
                        used = set(area_map.values())
                        if level_appropriate:
                            avail = [c for c in type_cands if get_base_stage(c) not in used] or type_cands
                            if bst_strength > 0.0:
                                ref_sp = get_base_stage(dex_num) if global_1_to_1 else get_level_appropriate_species(dex_num, avg_lvl)
                                target_bst = bst_map.get(ref_sp, 0)
                                eval_fn = get_base_stage if global_1_to_1 else (lambda c, lv=avg_lvl: get_level_appropriate_species(c, lv))
                                picked = _weighted_bst_choice(avail, target_bst, bst_map, bst_strength, rng, eval_fn=eval_fn)
                            else:
                                picked = rng.choice(avail)
                            chosen_base = get_base_stage(picked)
                        else:
                            avail = [c for c in type_cands if c not in used] or type_cands
                            target_bst = bst_map.get(dex_num, 0)
                            chosen_base = _weighted_bst_choice(avail, target_bst, bst_map, bst_strength, rng)
                        area_map[dex_num] = chosen_base

                    base_species = area_map[dex_num]
                    final_species = get_level_appropriate_species(base_species, avg_lvl, rng) if level_appropriate else base_species
                    form = (season if season < 4 else 0) if final_species in (585, 586) else 0
                    new_raw = (form << 11) | (final_species & 0x7FF)
                    fdata[slot_offset:slot_offset + 2] = new_raw.to_bytes(2, "little")

            narc.files[file_idx] = bytes(fdata)

    rom.setFileByName("a/1/2/7", narc.save())


def randomise_trainer_pokemon(
    rom: NintendoDSRom,
    options: dict[str, Any],
    rng: random.Random,
    starters: tuple[int, int, int] = (495, 498, 501),
) -> None:
    # Randomises trainer parties in a/0/9/2 with headers in a/0/9/1
    opt = options.get("randomise_trainer_pokemon", False)
    if not _is_enabled(opt):
        return

    level_appropriate = _has_mod(opt, "Level appropriate evolutions")
    consistent_rival = _has_mod(opt, "Consistent enemy teams") or _has_mod(opt, "Consistent rival party")
    type_themed = _has_mod(opt, "Type themed")
    bst_strength = _parse_weighted_bst(options)
    bst_map = _load_species_bst(rom) if bst_strength > 0.0 else {}
    trainer_blacklist = _resolve_blacklist(options.get("trainer_randomisation_blacklist", []))
    allowed_all = [s for s in ALL_SPECIES if s not in trainer_blacklist] or ALL_SPECIES

    n1 = NARC(rom.getFileByName("a/0/9/1"))
    n2 = NARC(rom.getFileByName("a/0/9/2"))

    s_grass, s_fire, s_water = starters

    def _sample_distinct(pool: list[int], count: int, exclude: set[int] | None = None, target_bst: int = 0) -> list[int]:
        avail = [s for s in pool if not exclude or s not in exclude]
        if bst_strength > 0.0 and target_bst > 0 and avail:
            eval_fn = (lambda c: get_level_appropriate_species(c, 55)) if level_appropriate else None
            chosen_list: list[int] = []
            rem = list(avail)
            for _ in range(count):
                if not rem:
                    rem = list(pool)
                pick = _weighted_bst_choice(rem, target_bst, bst_map, bst_strength, rng, eval_fn=eval_fn)
                chosen_list.append(pick)
                if pick in rem:
                    rem.remove(pick)
            return chosen_list
        if len(avail) >= count:
            return rng.sample(avail, count)
        return [rng.choice(pool) for _ in range(count)]

    hugh_rosters: dict[int, list[int]] = {
        1: [s_fire] + _sample_distinct(allowed_all, 5, {s_fire}, target_bst=500),
        2: [s_water] + _sample_distinct(allowed_all, 5, {s_water}, target_bst=500),
        0: [s_grass] + _sample_distinct(allowed_all, 5, {s_grass}, target_bst=500),
    }

    def _type_cands_for_roster(t: str | None) -> list[int]:
        if not t:
            return allowed_all
        raw = [s for s in get_species_by_type(t) if s not in trainer_blacklist] or allowed_all
        if level_appropriate:
            raw_set = set(raw)
            return [c for c in raw if get_base_stage(c) in raw_set] or raw
        return raw

    colress_cands = _type_cands_for_roster("Steel" if type_themed else None)
    colress_roster = _sample_distinct(colress_cands, 6, target_bst=510)

    zinzolin_cands = _type_cands_for_roster("Ice" if type_themed else None)
    zinzolin_roster = _sample_distinct(zinzolin_cands, 6, target_bst=490)

    triad_cands = _type_cands_for_roster("Dark" if type_themed else None)
    triad_rosters: dict[str, list[int]] = {
        "m1": _sample_distinct(triad_cands, 6, target_bst=480),
        "m2": _sample_distinct(triad_cands, 6, target_bst=480),
        "m3": _sample_distinct(triad_cands, 6, target_bst=480),
    }

    cheren_cands = _type_cands_for_roster("Normal" if type_themed else None)
    cheren_roster = _sample_distinct(cheren_cands, 6, target_bst=480)

    for tid in range(1, len(n1.files)):
        tdata = bytearray(n1.files[tid])
        pdata = bytearray(n2.files[tid])
        num_pokemon = tdata[3]
        if num_pokemon == 0 or len(pdata) == 0:
            continue

        trainer_class = tdata[1]
        has_custom_moves = bool(tdata[0] & 1)
        has_custom_item = bool(tdata[0] & 2)
        entry_len = 8 + (8 if has_custom_moves else 0) + (2 if has_custom_item else 0)
        kept_len = 10 if has_custom_item else 8

        is_hugh = (trainer_class == 145)
        is_mixed_boss = is_hugh or tid in (456, 847, 849) or trainer_class in (100, 175, 234)

        vanilla_species = [
            int.from_bytes(pdata[i * entry_len + 4 : i * entry_len + 6], "little")
            for i in range(num_pokemon)
            if i * entry_len + 6 <= len(pdata)
        ]

        hugh_branch = 1
        if is_hugh:
            if any(sp in (501, 502, 503) for sp in vanilla_species):
                hugh_branch = 2
            elif any(sp in (495, 496, 497) for sp in vanilla_species):
                hugh_branch = 0
            else:
                hugh_branch = 1

        theme_type: str | None = None
        if type_themed and not is_mixed_boss:
            theme_type = WORLD_LEADER_TYPES.get(tid) or SPECIALIST_CLASS_TYPES.get(trainer_class)
        type_cands = ([s for s in get_species_by_type(theme_type) if s not in trainer_blacklist] or allowed_all) if theme_type else allowed_all

        # Pre-assign Hugh's consistent roster slots so dynamically added filler mons (from level scaling)
        # never collide with his starter (slot 0) or another vanilla team slot
        hugh_slot_map: dict[int, int] = {}
        if is_hugh and consistent_rival:
            used_hugh_slots: set[int] = set()
            unmatched_indices: list[int] = []
            for idx, orig_sp in enumerate(vanilla_species):
                if orig_sp in (495, 496, 497, 498, 499, 500, 501, 502, 503):
                    slot = 0
                elif orig_sp in (519, 520, 521):
                    slot = 1
                elif orig_sp in (512, 514, 516):
                    slot = 2
                elif orig_sp == 626:
                    slot = 3
                elif orig_sp in (328, 329, 330):
                    slot = 4
                elif orig_sp in (602, 603, 604):
                    slot = 5
                else:
                    unmatched_indices.append(idx)
                    continue
                hugh_slot_map[idx] = slot
                used_hugh_slots.add(slot)
            free_slots = [s for s in (1, 2, 3, 4, 5, 0) if s not in used_hugh_slots]
            for j, idx in enumerate(unmatched_indices):
                hugh_slot_map[idx] = free_slots[j % len(free_slots)] if free_slots else (idx % 6)

        new_pdata = bytearray()
        for poke_idx in range(num_pokemon):
            off = poke_idx * entry_len
            if off + kept_len > len(pdata):
                break

            level = int.from_bytes(pdata[off + 2:off + 4], "little")
            orig_sp = vanilla_species[poke_idx] if poke_idx < len(vanilla_species) else 0

            if is_hugh and consistent_rival:
                base_mon = hugh_rosters[hugh_branch][hugh_slot_map.get(poke_idx, poke_idx % 6)]

            elif tid in (358, 344, 813) and consistent_rival:
                base_mon = colress_roster[poke_idx % 6]

            elif tid in (704, 584, 347, 497) and consistent_rival:
                base_mon = zinzolin_roster[poke_idx % 6]

            elif tid in (583, 348, 687) and consistent_rival:
                base_mon = triad_rosters["m1"][poke_idx % 6]

            elif tid in (498, 688) and consistent_rival:
                base_mon = triad_rosters["m2"][poke_idx % 6]

            elif tid in (499, 689) and consistent_rival:
                base_mon = triad_rosters["m3"][poke_idx % 6]

            elif tid in (156, 700, 706, 707, 708) and consistent_rival:
                base_mon = cheren_roster[poke_idx % 6]

            else:
                if theme_type and level_appropriate:
                    type_cands_set = set(type_cands)
                    slot_cands = [
                        c for c in type_cands
                        if get_level_appropriate_species(c, level) in type_cands_set
                    ] or type_cands
                else:
                    slot_cands = type_cands
                if bst_strength > 0.0 and orig_sp > 0:
                    ref_sp = get_level_appropriate_species(orig_sp, level) if level_appropriate else orig_sp
                    target_bst = bst_map.get(ref_sp, 0)
                    eval_fn = (lambda c, lv=level: get_level_appropriate_species(c, lv)) if level_appropriate else None
                    base_mon = _weighted_bst_choice(slot_cands, target_bst, bst_map, bst_strength, rng, eval_fn=eval_fn)
                else:
                    base_mon = rng.choice(slot_cands)

            if level_appropriate:
                new_species = get_level_appropriate_species(base_mon, level, rng)
            else:
                new_species = base_mon

            # Clear custom moveset flag & strip move bytes so randomized species use their own learnset
            entry = bytearray(pdata[off : off + kept_len])
            entry[4:6] = new_species.to_bytes(2, "little")
            if new_species != orig_sp:
                entry[6:8] = b"\x00\x00"
            new_pdata.extend(entry)

        if has_custom_moves and len(new_pdata) == num_pokemon * kept_len:
            tdata[0] &= ~1
            n1.files[tid] = bytes(tdata)
            n2.files[tid] = bytes(new_pdata)
        else:
            # Fallback if truncated vanilla entry
            n2.files[tid] = bytes(new_pdata) if len(new_pdata) == num_pokemon * kept_len else bytes(pdata)

    rom.setFileByName("a/0/9/1", n1.save())
    rom.setFileByName("a/0/9/2", n2.save())


_LEGENDARY_SCRIPTS: frozenset[int] = frozenset({
    32, 304, 426, 526, 684, 730, 740, 948, 950, 1018, 1068, 1080, 1208, 1222, 1224, 1226,
})
_STATIC_SCRIPTS: frozenset[int] = frozenset({
    364, 480, 652, 1030, 1102, 1168, 1273,
})
_GIFT_SCRIPTS: frozenset[int] = frozenset({
    54, 208, 526, 664, 880, 988, 1253,
})
_FOSSIL_SPECIES: frozenset[int] = frozenset({
    138, 140, 142, 345, 347, 408, 410, 564, 566,
})


# Randomise stationary overworld (static) and/or stationary legendary encounters in a/0/5/6
def randomise_static_and_legendary_pokemon(
    rom: NintendoDSRom,
    options: dict[str, Any],
    rng: random.Random,
) -> None:
    static_opt = options.get("randomise_static_pokemon", False)
    leg_opt = options.get("randomise_legendary_pokemon", False)
    do_static = _is_enabled(static_opt)
    do_leg = _is_enabled(leg_opt)
    if not do_static and not do_leg:
        return

    try:
        from ..patch.script_editing import disassemble, assemble
    except (ImportError, ValueError):
        from patch.script_editing import disassemble, assemble

    static_match_type = _has_mod(static_opt, "Match type")
    static_lvl_evo = _has_mod(static_opt, "Level appropriate evolutions")
    leg_for_leg = _has_mod(leg_opt, "Legendary for legendary")
    leg_lvl_evo = _has_mod(leg_opt, "Level appropriate evolutions")
    bst_strength = _parse_weighted_bst(options)
    bst_map = _load_species_bst(rom) if bst_strength > 0.0 else {}
    leg_pool = sorted(LEGENDARY_SPECIES)

    a056_raw = rom.getFileByName("a/0/5/6")
    if a056_raw is None:
        return
    a056 = NARC(a056_raw)

    target_scripts: set[int] = set()
    if do_static:
        target_scripts.update(_STATIC_SCRIPTS)
    if do_leg:
        target_scripts.update(_LEGENDARY_SCRIPTS)

    chosen_by_script_sp: dict[tuple[int, int], int] = {}
    modified = False
    for sidx in sorted(target_scripts):
        if sidx >= len(a056.files) or len(a056.files[sidx]) < 8:
            continue
        try:
            sf = disassemble(a056.files[sidx])
        except Exception:
            continue
        is_leg_scr = sidx in _LEGENDARY_SCRIPTS
        use_lvl_evo = leg_lvl_evo if is_leg_scr else static_lvl_evo
        scr_mod = False
        for line in sf.lines:
            if line.type != "command" or not line.parts:
                continue
            cmd = line.parts[0]
            if cmd not in ("StartWildBattle", "CallWildBattleEx") or len(line.parts) < 2:
                continue
            orig_sp = line.parts[1]
            if not isinstance(orig_sp, int) or orig_sp not in SPECIES_TABLE:
                continue
            if len(line.parts) >= 3 and isinstance(line.parts[2], int) and 1 <= line.parts[2] <= 100:
                lvl = line.parts[2]
            elif sidx == 1273 and orig_sp == 590:
                lvl = 29
            elif sidx == 1273 and orig_sp == 591:
                lvl = 40
            else:
                lvl = 50
            key = (sidx, orig_sp)
            if key not in chosen_by_script_sp:
                if is_leg_scr:
                    pool = leg_pool if leg_for_leg else ALL_SPECIES
                elif static_match_type:
                    orig_types = set(SPECIES_TABLE[orig_sp].types)
                    pool = [
                        s for s in ALL_SPECIES
                        if orig_types & set(SPECIES_TABLE[get_level_appropriate_species(s, lvl) if use_lvl_evo else s].types)
                    ] or ALL_SPECIES
                else:
                    pool = ALL_SPECIES
                eval_fn = (lambda c, lv=lvl: get_level_appropriate_species(c, lv)) if use_lvl_evo else None
                base_pick = _weighted_bst_choice(
                    pool, bst_map.get(orig_sp, 0), bst_map, bst_strength, rng, eval_fn=eval_fn
                )
                chosen_by_script_sp[key] = get_base_stage(base_pick) if use_lvl_evo else base_pick
            new_sp = get_level_appropriate_species(chosen_by_script_sp[key], lvl) if use_lvl_evo else chosen_by_script_sp[key]
            line.parts[1] = new_sp
            if cmd == "CallWildBattleEx" and len(line.parts) >= 4 and new_sp != orig_sp:
                line.parts[3] = 0  # Clear form ID (e.g. Black/White Kyurem) for replacement species
            scr_mod = True
        if scr_mod:
            a056.files[sidx] = bytes(assemble(sf))
            modified = True

    if modified:
        rom.setFileByName("a/0/5/6", a056.save())


# Randomise NPC gift and fossil Pokémon in a/0/5/6
def randomise_gift_pokemon(
    rom: NintendoDSRom,
    options: dict[str, Any],
    rng: random.Random,
) -> None:
    opt = options.get("randomise_gift_pokemon", False)
    if not _is_enabled(opt):
        return

    try:
        from ..patch.script_editing import disassemble, assemble
    except (ImportError, ValueError):
        from patch.script_editing import disassemble, assemble

    lvl_evo = _has_mod(opt, "Level appropriate evolutions")
    bst_strength = _parse_weighted_bst(options)
    bst_map = _load_species_bst(rom) if bst_strength > 0.0 else {}

    a056_raw = rom.getFileByName("a/0/5/6")
    if a056_raw is None:
        return
    a056 = NARC(a056_raw)

    modified = False
    for sidx in sorted(_GIFT_SCRIPTS):
        if sidx >= len(a056.files) or len(a056.files[sidx]) < 8:
            continue
        try:
            sf = disassemble(a056.files[sidx])
        except Exception:
            continue
        scr_mod = False
        chosen_map: dict[int, int] = {}
        for line in sf.lines:
            if line.type != "command" or not line.parts:
                continue
            cmd = line.parts[0]
            if sidx == 1253 and cmd in ("WorkSetConst", "WorkSet") and len(line.parts) >= 3:
                if line.parts[1] == 32803 and isinstance(line.parts[2], int) and line.parts[2] in _FOSSIL_SPECIES:
                    orig_sp = line.parts[2]
                    lvl = 25
                    eval_fn = (lambda c, lv=lvl: get_level_appropriate_species(c, lv)) if lvl_evo else None
                    if orig_sp not in chosen_map:
                        pick = _weighted_bst_choice(ALL_SPECIES, bst_map.get(orig_sp, 0), bst_map, bst_strength, rng, eval_fn=eval_fn)
                        chosen_map[orig_sp] = get_level_appropriate_species(pick, lvl) if lvl_evo else pick
                    line.parts[2] = chosen_map[orig_sp]
                    scr_mod = True
            elif cmd in ("GivePokèmon", "GivePKM (0x10E)", "GiveEgg (0x10F)", "PokePartyAddNPoke") and len(line.parts) >= 3:
                orig_sp = line.parts[2]
                if not isinstance(orig_sp, int) or orig_sp not in SPECIES_TABLE:
                    continue
                if cmd == "GiveEgg (0x10F)":
                    lvl = 1
                elif cmd == "PokePartyAddNPoke":
                    lvl = line.parts[3] if len(line.parts) > 3 and isinstance(line.parts[3], int) and 1 <= line.parts[3] <= 100 else 25
                else:
                    lvl = line.parts[4] if len(line.parts) > 4 and isinstance(line.parts[4], int) and 1 <= line.parts[4] <= 100 else 15
                eval_fn = (lambda c, lv=lvl: get_level_appropriate_species(c, lv)) if lvl_evo else None
                if orig_sp not in chosen_map:
                    pick = _weighted_bst_choice(ALL_SPECIES, bst_map.get(orig_sp, 0), bst_map, bst_strength, rng, eval_fn=eval_fn)
                    chosen_map[orig_sp] = get_level_appropriate_species(pick, lvl) if lvl_evo else pick
                new_sp = chosen_map[orig_sp]
                line.parts[2] = new_sp
                if cmd in ("GivePokèmon", "GivePKM (0x10E)") and len(line.parts) >= 4 and new_sp not in (585, 586):
                    line.parts[3] = 0  # Clear seasonal Deerling form if replaced
                scr_mod = True
        if scr_mod:
            a056.files[sidx] = bytes(assemble(sf))
            modified = True

    if modified:
        rom.setFileByName("a/0/5/6", a056.save())


# Randomise Pokémon received from in-game NPC trades (a/1/6/3)
def randomise_trade_pokemon(
    rom: NintendoDSRom,
    options: dict[str, Any],
    rng: random.Random,
) -> None:
    opt = options.get("randomise_trade_pokemon", False)
    if not _is_enabled(opt):
        return

    lvl_evo = _has_mod(opt, "Level appropriate evolutions")
    bst_strength = _parse_weighted_bst(options)
    bst_map = _load_species_bst(rom) if bst_strength > 0.0 else {}

    raw = rom.getFileByName("a/1/6/3")
    if raw is None:
        return
    narc = NARC(raw)
    modified = False
    for idx in range(len(narc.files)):
        fdata = bytearray(narc.files[idx])
        if len(fdata) < 16:
            continue
        orig_sp = int.from_bytes(fdata[4:8], "little")
        if orig_sp not in SPECIES_TABLE:
            continue
        lvl = int.from_bytes(fdata[12:16], "little")
        if not (1 <= lvl <= 100):
            lvl = 30
        eval_fn = (lambda c, lv=lvl: get_level_appropriate_species(c, lv)) if lvl_evo else None
        pick = _weighted_bst_choice(ALL_SPECIES, bst_map.get(orig_sp, 0), bst_map, bst_strength, rng, eval_fn=eval_fn)
        new_sp = get_level_appropriate_species(pick, lvl) if lvl_evo else pick
        fdata[4:8] = new_sp.to_bytes(4, "little")
        if new_sp != orig_sp:
            fdata[8:12] = (0).to_bytes(4, "little")  # Reset form
        narc.files[idx] = bytes(fdata)
        modified = True

    if modified:
        rom.setFileByName("a/1/6/3", narc.save())
