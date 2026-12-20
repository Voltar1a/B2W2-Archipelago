from __future__ import annotations

import struct
from typing import TYPE_CHECKING, Any

try:
    from ..nds_compat import NARC
except (ImportError, ValueError):
    try:
        from worlds.pokemon_b2w2.nds_compat import NARC
    except (ImportError, ValueError):
        from nds_compat import NARC

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom


DEFAULT_STARTING_TOWN = "Aspertia City"

MAIN_STORY_TOWNS: tuple[str, ...] = (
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
)

POSTGAME_TOWNS: tuple[str, ...] = (
    "Nuvema Town",
    "Accumula Town",
    "Striaton City",
    "Nacrene City",
    "Icirrus City",
)

TOWN_LIST: tuple[str, ...] = MAIN_STORY_TOWNS + POSTGAME_TOWNS

# Verified in both Black 2 and White 2 ROMs:
STARTING_HOUSES: dict[str, tuple[int, int, int, int]] = {
    "Aspertia City":   (427,  1, 428, 0),  # Player's House
    "Floccesy Town":   (439,  2, 442, 0),  # West flavor house
    "Virbank City":    (448,  4, 451, 0),  # Team Plasma backstory house
    "Castelia City":   ( 34,  2,  54, 0),  # Castelia Street flavor lobby (0 AP checks)
    "Nimbasa City":    ( 62, 11,  93, 0),  # Battle Institute
    "Driftveil City":  ( 96,  1, 100, 0),  # Move Tutor house
    "Mistralton City": (107,  4, 110, 0),  # Runway greenhouse (extra exits 1, 2)
    "Lentimas Town":   (458,  0, 459, 0),  # Move Tutor house
    "Undella Town":    (412,  1, 415, 0),  # West flavor house
    "Lacunosa Town":   (406,  1, 408, 0),  # Southwest flavor house
    "Opelucid City":   (120,  6, 129, 0),  # Trading flavor house
    "Humilau City":    (465,  4, 468, 0),  # Honeymoon flavor house
    "Anville Town":    (418,  0, 419, 0),  # Train-lovers flavor house (0 AP checks)
    "Nuvema Town":     (389,  1, 392, 0),  # Bianca's house
    "Accumula Town":   (397,  1, 399, 0),  # West apartment building (0 AP checks)
    "Striaton City":   (  6,  3,  13, 0),  # South house
    "Nacrene City":    ( 16,  4,  25, 0),  # Burgh's old studio
    "Icirrus City":    (113,  2, 116, 0),  # Reshiram/Zekrom lore house
}

# Interiors with multiple exit warp tiles pointing back outside
EXTRA_INTERIOR_EXITS: dict[str, tuple[int, ...]] = {
    "Mistralton City": (1, 2),
}

# 1-based ov12 respawn_zone_info index (0x1BF7C, 20 bytes/entry) for FieldSetTeleportZone (0xD9)
STARTING_TOWN_RESPAWN_ID: dict[str, int] = {
    "Aspertia City":   18,
    "Floccesy Town":   76,
    "Virbank City":    22,
    "Castelia City":    5,
    "Nimbasa City":     6,
    "Driftveil City":   7,
    "Mistralton City":  8,
    "Lentimas Town":   77,
    "Undella Town":    13,
    "Lacunosa Town":   11,
    "Opelucid City":   10,
    "Humilau City":    52,
    "Anville Town":    18,  # Player's House (exits right back into Anville Town)
    "Nuvema Town":      1,
    "Accumula Town":    2,
    "Striaton City":    3,
    "Nacrene City":     4,
    "Icirrus City":     9,
}


def _warp_offset(zone_file: bytearray, warp_id: int) -> int:
    return 8 + 20 * zone_file[4] + 36 * zone_file[5] + 20 * warp_id


def _set_warp_target(zone_file: bytearray, warp_id: int, dest_zone: int, dest_warp: int) -> None:
    off = _warp_offset(zone_file, warp_id)
    if off + 4 > len(zone_file):
        raise IndexError(
            f"Warp {warp_id} out of range for zone file ({len(zone_file)} bytes)"
        )
    zone_file[off : off + 4] = struct.pack("<2H", dest_zone, dest_warp)


def _zone_to_entity_file(zone_headers: bytes, zone_id: int) -> int:
    off = zone_id * 48 + 22
    if off + 2 > len(zone_headers):
        raise IndexError(f"Zone ID {zone_id} out of range for a/0/1/2 ({len(zone_headers)} bytes)")
    return struct.unpack_from("<H", zone_headers, off)[0]


# Swap Player's House exterior/interior warps with a house in the chosen starting town
def apply_starting_town(rom: "NintendoDSRom", is_white2: bool, options: dict[str, Any]) -> None:
    slot_data = options.get("slot_data", {})
    starting_town = (
        options.get("starting_town")
        or (slot_data.get("starting_town") if isinstance(slot_data, dict) else None)
        or DEFAULT_STARTING_TOWN
    )
    if not starting_town or starting_town == DEFAULT_STARTING_TOWN:
        return
    if starting_town not in STARTING_HOUSES:
        return

    a012_data = rom.getFileByName("a/0/1/2")
    a126_data = rom.getFileByName("a/1/2/6")
    if a012_data is None or a126_data is None:
        return

    a012 = NARC(a012_data)
    zone_headers = bytearray(a012.files[0])
    a126 = NARC(a126_data)

    p_out_zone, p_out_warp, p_in_zone, p_in_warp = STARTING_HOUSES[DEFAULT_STARTING_TOWN]
    t_out_zone, t_out_warp, t_in_zone, t_in_warp = STARTING_HOUSES[starting_town]

    ent_ids = {
        z: _zone_to_entity_file(zone_headers, z)
        for z in (p_out_zone, p_in_zone, t_out_zone, t_in_zone)
    }
    zfiles = {
        z: bytearray(a126.files[ent_ids[z]])
        for z in ent_ids
    }

    # Front door in Aspertia City -> displaced target house interior
    _set_warp_target(zfiles[p_out_zone], p_out_warp, t_in_zone, t_in_warp)
    # Front door in target starting town -> Player's House interior
    _set_warp_target(zfiles[t_out_zone], t_out_warp, p_in_zone, p_in_warp)

    # Exit(s) of target house interior -> Aspertia City front door
    for w in (t_in_warp,) + EXTRA_INTERIOR_EXITS.get(starting_town, ()):
        _set_warp_target(zfiles[t_in_zone], w, p_out_zone, p_out_warp)
    # Exit of Player's House interior -> target starting town front door
    _set_warp_target(zfiles[p_in_zone], p_in_warp, t_out_zone, t_out_warp)

    for z, data in zfiles.items():
        a126.files[ent_ids[z]] = bytes(data)

    # Swap town-specific a/0/1/2 zone header metadata between Player's House (p_in_zone)
    p_hdr = p_in_zone * 48
    t_hdr = t_in_zone * 48
    if p_hdr + 48 <= len(zone_headers) and t_hdr + 48 <= len(zone_headers):
        for start, end in ((12, 20), (24, 26), (26, 27), (34, 36)):
            tmp = bytes(zone_headers[p_hdr + start : p_hdr + end])
            zone_headers[p_hdr + start : p_hdr + end] = zone_headers[t_hdr + start : t_hdr + end]
            zone_headers[t_hdr + start : t_hdr + end] = tmp
        a012.files[0] = bytes(zone_headers)
        rom.setFileByName("a/0/1/2", a012.save())

    rom.setFileByName("a/1/2/6", a126.save())

    # If Mistralton City is the starting town, its Runway Greenhouse (z110) swaps with Player's House,
    if starting_town == "Mistralton City":
        try:
            try:
                from .script_editing import disassemble, assemble, Line
                from .text import decode, encode, Entry
            except (ImportError, ValueError):
                from patch.script_editing import disassemble, assemble, Line
                from patch.text import decode, encode, Entry

            a003_data = rom.getFileByName("a/0/0/3")
            a056_data = rom.getFileByName("a/0/5/6")
            if a003_data is not None and a056_data is not None:
                a003 = NARC(a003_data)
                t126 = decode(a003.files[126])
                if t126 and t126[0]:
                    m_no_badge = len(t126[0])
                    t126[0].append(Entry("If you have a Gym Badge from Mistralton,[NextLine]I'll tell you something cool!", key=None))
                    m_unlock = len(t126[0])
                    t126[0].append(Entry("Wow! A Jet Badge! You won against Skyla![NextLine]OK, I'll tell you something cool![End][NextLine]We left our treasure at the edge of[NextLine]the runway!", key=None))
                    m_after = len(t126[0])
                    t126[0].append(Entry("It's TM40, Aerial Ace![End][NextLine]We'll be happy if we gave you[NextLine]the key to victory!", key=None))
                    a003.files[126] = encode(t126)
                    rom.setFileByName("a/0/0/3", a003.save())

                    a056 = NARC(a056_data)
                    s214 = disassemble(a056.files[214])
                    y_scr_idx = (max(s214.script_links.keys()) + 1) if s214.script_links else 0
                    y_lbl = f"scr{y_scr_idx}"
                    s214.script_links[y_scr_idx] = y_lbl
                    s214.lines.extend([
                        Line("label", [y_lbl]),
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["PlaySound", 1351]),
                        Line("command", ["ActorSetEyeToEye"]),
                        Line("command", ["FlagGet", 2419, 32776]),
                        Line("command", ["StackPush", 32776]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_tm40_y_nobadge"]),
                        Line("command", ["StackPushFlag", 139]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_tm40_y_after"]),
                        Line("command", ["MsgActor", 1024, m_unlock, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgActorClose"]),
                        Line("command", ["FlagReset", 615]),
                        Line("command", ["VMJump", "lbl_tm40_y_done"]),
                        Line("label", ["lbl_tm40_y_after"]),
                        Line("command", ["MsgActor", 1024, m_after, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgActorClose"]),
                        Line("command", ["VMJump", "lbl_tm40_y_done"]),
                        Line("label", ["lbl_tm40_y_nobadge"]),
                        Line("command", ["MsgActor", 1024, m_no_badge, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgActorClose"]),
                        Line("label", ["lbl_tm40_y_done"]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ])
                    a056.files[214] = bytes(assemble(s214))
                    rom.setFileByName("a/0/5/6", a056.save())

                    # Append Youngster NPC (spr=77, flag=0, dir=1 south, pos=(102, 296)) to z107 (f120)
                    f120 = bytearray(a126.files[120])
                    n_furn, n_npc = f120[4], f120[5]
                    ins_off = 8 + 20 * n_furn + 36 * n_npc
                    npc_bytes = bytearray(36)
                    struct.pack_into("<H", npc_bytes, 0, n_npc)
                    struct.pack_into("<H", npc_bytes, 2, 77)
                    struct.pack_into("<H", npc_bytes, 8, 0)
                    struct.pack_into("<H", npc_bytes, 10, y_scr_idx + 1)
                    struct.pack_into("<H", npc_bytes, 12, 1)
                    struct.pack_into("<HH", npc_bytes, 28, 102, 296)
                    f120[ins_off:ins_off] = npc_bytes
                    f120[5] = n_npc + 1
                    struct.pack_into("<I", f120, 0, len(f120) - 4)
                    a126.files[120] = bytes(f120)
                    rom.setFileByName("a/1/2/6", a126.save())
        except Exception:
            pass
