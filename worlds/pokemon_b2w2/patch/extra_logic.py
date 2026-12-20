from __future__ import annotations

import struct
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom

# Key Item internal IDs (items/progression.py)
ITEM_EXPLORER_KIT = 0x01AC      # 428 -> Clay Tunnel
ITEM_RULE_BOOK = 0x01AE         # 430 -> Tubeline Bridge
ITEM_JOURNAL = 0x01B1           # 433 -> Skyarrow Bridge
ITEM_WORKS_KEY = 0x01B6         # 438 -> Chargestone Cave (handled in story_roadblocks.py)
ITEM_MEMBER_CARD = 0x01C6       # 454 -> PWT Gate
ITEM_SS_TICKET = 0x01C8         # 456 -> Castelia <-> Undella Summer Ferry
ITEM_PARCEL = 0x01CB            # 459 -> Striaton <-> Route 3
ITEM_STORAGE_KEY = 0x01CF       # 463 -> Twist Mountain <-> Clay Tunnel
ITEM_ENIGMA_STONE = 0x0218      # 536 -> Route 7 Marshal (Twist Mountain)
ITEM_SECRETPOTION = 0x01D0      # 464 -> Route 4 Colress (handled in story_roadblocks.py)
ITEM_VS_RECORDER = 0x01D1       # 465 -> Village Bridge Stonewall
ITEM_BLUE_CARD = 0x01D8         # 472 -> Marine Tube (handled in story_roadblocks.py)
ITEM_PASS = 0x01E0              # 480 -> Mistralton Plane (handled in story_roadblocks.py)
ITEM_MACHINE_PART = 0x01E1      # 481 -> Marvelous Bridge
ITEM_GB_SOUNDS = 0x01F6         # 502 -> Route 14 Dancing Men
ITEM_LIBERTY_PASS = 0x023E      # 574 -> Liberty Garden
ITEM_TM94_ROCK_SMASH = 0x026B   # 619 -> Breakable rocks (Desert Resort, Undella-R13, Mistralton-Twist)
OBJ_ROCK_SMASH = 0x200B         # Custom objCode (index 1008 in a/0/4/7[0], unlocked via GetIndexOfObjID patch) for cracked Rock Smash boulders

# Persistent flags for extra_logic NPCs (2640..2655, unused by World Leaders 2600..2637)
FLAG_R14_DANCERS = 2640
FLAG_CLAY_TUNNEL_GATE = 2641
FLAG_PWT_GATE = 2642
FLAG_SKYARROW_GATE = 2643
FLAG_TUBELINE_GATE = 2644
FLAG_DESERT_ROCK = 2645
FLAG_UNDELLA_R13_ROCK = 2646
FLAG_STRIATON_PARCEL = 2647
FLAG_PINWHEEL_SPRING = 2648
FLAG_TWIST_STORAGE = 2649
FLAG_MARVELOUS_BRIDGE = 2651
FLAG_TWIST_MARSHAL = 2652

# Dedicated persistent trigger work vars per roadblock flag (16742..16770, unused in vanilla & AP)
# so unlocking one roadblock never disables any other roadblock's trigger
VOLATILE_TRIG_VAR = 16760
VOLATILE_R13_STR_VAR = 16761


def _blocker_trig_var(flag_id: int) -> int:
    if 2640 <= flag_id <= 2665:
        return 16742 + (flag_id - 2640)
    return 16770


def _append_npc(
    raw_ent: bytes,
    obj_code: int,
    flag_id: int,
    scr_idx_1based: int,
    x: int,
    y: int,
    z: int = 0,
    dir_val: int = 1,
) -> bytes:
    ba = bytearray(raw_ent)
    sz, nf, nn, nw, nt = struct.unpack("<IBBBB", ba[:8])
    tail_off = 8 + nf * 20 + nn * 36
    npc = bytearray(36)
    struct.pack_into("<6H", npc, 0, nn, obj_code, 0, 0, flag_id, scr_idx_1based)
    struct.pack_into("<H", npc, 12, dir_val)
    struct.pack_into("<2H", npc, 28, x, y)
    struct.pack_into("<h", npc, 32, z)
    new_ent = bytearray(ba[:tail_off]) + npc + ba[tail_off:]
    struct.pack_into("<I", new_ent, 0, sz + 36)
    new_ent[5] = nn + 1
    return bytes(new_ent)


def _append_trigger(
    raw_ent: bytes,
    scr_1based: int,
    var_id: int,
    var_val: int,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int = 0,
) -> bytes:
    ba = bytearray(raw_ent)
    sz, nf, nn, nw, nt = struct.unpack("<IBBBB", ba[:8])
    tail_off = 8 + nf * 20 + nn * 36 + nw * 20 + nt * 22
    trig = struct.pack("<11H", scr_1based, var_val, var_id, 0, 0, x, y, w, h, z, 0)
    new_ent = bytearray(ba[:tail_off]) + trig + ba[tail_off:]
    struct.pack_into("<I", new_ent, 0, sz + 22)
    new_ent[7] = nt + 1
    return bytes(new_ent)


def _append_warp(
    raw_ent: bytes,
    dest_zone: int,
    dest_warp: int,
    exit_dir: int,
    anim_type: int,
    x: int,
    y: int,
    z_px: int = 0,
    w: int = 1,
    h: int = 1,
) -> tuple[bytes, int]:
    ba = bytearray(raw_ent)
    sz, nf, nn, nw, nt = struct.unpack("<IBBBB", ba[:8])
    warp_off = 8 + nf * 20 + nn * 36 + nw * 20
    warp = struct.pack(
        "<HHBBHHhHHHH",
        dest_zone,
        dest_warp,
        exit_dir,
        anim_type,
        0,
        x * 16 + 8,
        z_px,
        y * 16 + 8,
        w,
        h,
        0,
    )
    new_ent = bytearray(ba[:warp_off]) + warp + ba[warp_off:]
    struct.pack_into("<I", new_ent, 0, sz + 20)
    new_ent[6] = nw + 1
    return bytes(new_ent), nw


def _set_wall_warp_perm(
    n08: Any,
    n09: Any,
    zd: bytes,
    zone_id: int,
    x: int,
    y: int,
    perm_bytes: bytes = b"\x00\x00\x03\x00\x01\x00\x81\x00",
) -> None:
    mat_id = struct.unpack_from("<H", zd, zone_id * 48 + 4)[0]
    m = n09.files[mat_id]
    _, mw, _ = struct.unpack_from("<IHH", m, 0)
    gx, gy = x // 32, y // 32
    lx, ly = x % 32, y % 32
    mid = struct.unpack_from("<I", m, 8 + (gy * mw + gx) * 4)[0]
    md = bytearray(n08.files[mid])
    offs = struct.unpack_from("<6I", md, 4)
    perm_off = next(
        o + 4 for o in offs if 0 < o < len(md) - 8 and struct.unpack_from("<HH", md, o) == (32, 32)
    )
    tile_off = perm_off + (ly * 32 + lx) * 8
    md[tile_off : tile_off + 8] = perm_bytes
    n08.files[mid] = bytes(md)


def _add_hint_npc(
    zd: bytes,
    n126: Any,
    n56: Any,
    n03: Any,
    zone_id: int,
    obj_code: int,
    x: int,
    y: int,
    dir_val: int,
    text_str: str,
) -> None:
    from .script_editing import Line, assemble, disassemble

    scr_id, _, txt_id = struct.unpack("<3H", zd[zone_id * 48 + 6 : zone_id * 48 + 12])
    ent_id = struct.unpack("<H", zd[zone_id * 48 + 22 : zone_id * 48 + 24])[0]
    msg_id = _add_msg(n03, txt_id, text_str)
    scr = disassemble(n56.files[scr_id])
    new_idx = (max(scr.script_links.keys()) + 1) if scr.script_links else 0
    scr.script_links[new_idx] = f"scr{new_idx}"
    scr.lines.extend([
        Line("label", [f"scr{new_idx}"]),
        Line("command", ["ActorPauseAll"]),
        Line("command", ["PlaySound", 1351]),
        Line("command", ["ActorSetEyeToEye"]),
        Line("command", ["MsgActor", 1024, msg_id, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgActorClose"]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),
    ])
    n56.files[scr_id] = assemble(scr)
    n126.files[ent_id] = _append_npc(n126.files[ent_id], obj_code, 0, new_idx + 1, x, y, dir_val=dir_val)


def _set_npc_flag(raw_ent: bytes, npc_idx: int, flag_id: int) -> bytes:
    ba = bytearray(raw_ent)
    nf = ba[4]
    off = 8 + nf * 20 + npc_idx * 36
    struct.pack_into("<H", ba, off + 8, flag_id)
    return bytes(ba)


def _set_trig_var(raw_ent: bytes, scr_1based: int, new_var: int, new_cond: int = 0) -> bytes:
    ba = bytearray(raw_ent)
    nf, nn, nw, nt = ba[4], ba[5], ba[6], ba[7]
    t_off = 8 + nf * 20 + nn * 36 + nw * 20
    for i in range(nt):
        off = t_off + i * 22
        scr = struct.unpack_from("<H", ba, off)[0]
        if scr == scr_1based:
            struct.pack_into("<2H", ba, off + 2, new_cond, new_var)
    return bytes(ba)


def _replace_scr_block(scr_obj: Any, scr_name: str, new_lines: list[Any]) -> None:
    idx = scr_obj.find_label(scr_name)
    if idx == -1:
        return
    next_idx = len(scr_obj.lines)
    for i in range(idx + 1, len(scr_obj.lines)):
        if (
            scr_obj.lines[i].type == "label"
            and not scr_obj.lines[i].parts[0].startswith("lbl")
        ):
            next_idx = i
            break
    scr_obj.lines[idx:next_idx] = new_lines


def _prog(name: str) -> str:
    return f"[c_ff00_#1_6]{name}[c_ff00_#1_0]"


def _add_msg(n03: Any, txt_id: int, text_str: str) -> int:
    from .text import decode, encode, insert_line

    tf = decode(n03.files[txt_id])
    msg_idx = len(tf[0])
    insert_line(tf, 0, msg_idx, text_str)
    n03.files[txt_id] = encode(tf)
    return msg_idx


def _build_face_and_excl(npc_idx: int, tag: str) -> tuple[list[Any], list[Any]]:
    from .script_editing import Line

    cmds = [
        Line("command", ["PlayerGetDir", 32805]),
        Line("command", ["PlayerGetGPos", 32800, 32801]),
        Line("command", ["ActorGetGPos", npc_idx, 32802, 32803]),
        Line("command", ["ActorCmdExec", npc_idx, f"act_{tag}_excl"]),
        Line("command", ["ActorCmdWait"]),
        # player_x < npc_x (StackCmp 0 = <) -> player is west of NPC (NPC looks West, player looks East)
        Line("command", ["StackPush", 32800]),
        Line("command", ["StackPush", 32802]),
        Line("command", ["StackCmp", 0]),
        Line("command", ["VMJumpIf", 255, f"lbl_{tag}_not_w"]),
        Line("command", ["ActorCmdExec", npc_idx, f"act_{tag}_f_w"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_pf_e"]),
        Line("command", ["VMJump", f"lbl_{tag}_f_wait"]),
        # player_x > npc_x (StackCmp 2 = >) -> player is east of NPC (NPC looks East, player looks West)
        Line("label", [f"lbl_{tag}_not_w"]),
        Line("command", ["StackPush", 32800]),
        Line("command", ["StackPush", 32802]),
        Line("command", ["StackCmp", 2]),
        Line("command", ["VMJumpIf", 255, f"lbl_{tag}_not_e"]),
        Line("command", ["ActorCmdExec", npc_idx, f"act_{tag}_f_e"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_pf_w"]),
        Line("command", ["VMJump", f"lbl_{tag}_f_wait"]),
        # player_y < npc_y (StackCmp 0 = <) -> player is north of NPC (NPC looks North, player looks South)
        Line("label", [f"lbl_{tag}_not_e"]),
        Line("command", ["StackPush", 32801]),
        Line("command", ["StackPush", 32803]),
        Line("command", ["StackCmp", 0]),
        Line("command", ["VMJumpIf", 255, f"lbl_{tag}_not_n"]),
        Line("command", ["ActorCmdExec", npc_idx, f"act_{tag}_f_n"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_pf_s"]),
        Line("command", ["VMJump", f"lbl_{tag}_f_wait"]),
        # else player is south of NPC (NPC looks South, player looks North)
        Line("label", [f"lbl_{tag}_not_n"]),
        Line("command", ["ActorCmdExec", npc_idx, f"act_{tag}_f_s"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_pf_n"]),
        Line("label", [f"lbl_{tag}_f_wait"]),
        Line("command", ["ActorCmdWait"]),
    ]
    acts = [
        Line("label", [f"act_{tag}_excl"]),
        Line("action", ["Exclamation1", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_f_s"]),
        Line("action", ["LookDown", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_f_n"]),
        Line("action", ["LookUp", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_f_e"]),
        Line("action", ["LookRight", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_f_w"]),
        Line("action", ["LookLeft", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_pf_s"]),
        Line("action", ["LookDown", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_pf_n"]),
        Line("action", ["LookUp", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_pf_e"]),
        Line("action", ["LookRight", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_pf_w"]),
        Line("action", ["LookLeft", 1]),
        Line("action", ["EndAction", 0]),
    ]
    return cmds, acts


# Push the player 1 tile backward in the exact opposite of their saved approach direction (32805)
def _build_dynamic_push(tag: str, npc_idx: int | None = None) -> tuple[list[Any], list[Any]]:
    from .script_editing import Line

    cmds = [
        Line("command", ["WorkCmpConst", 32805, 0]),
        Line("command", ["VMJumpIf", 1, f"lbl_{tag}_p_s"]),
        Line("command", ["WorkCmpConst", 32805, 1]),
        Line("command", ["VMJumpIf", 1, f"lbl_{tag}_p_n"]),
        Line("command", ["WorkCmpConst", 32805, 2]),
        Line("command", ["VMJumpIf", 1, f"lbl_{tag}_p_e"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_w"]),
        Line("command", ["VMJump", f"lbl_{tag}_p_wait"]),
        Line("label", [f"lbl_{tag}_p_s"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_s"]),
        Line("command", ["VMJump", f"lbl_{tag}_p_wait"]),
        Line("label", [f"lbl_{tag}_p_n"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_n"]),
        Line("command", ["VMJump", f"lbl_{tag}_p_wait"]),
        Line("label", [f"lbl_{tag}_p_e"]),
        Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_e"]),
        Line("label", [f"lbl_{tag}_p_wait"]),
        Line("command", ["ActorCmdWait"]),
    ]
    acts = [
        Line("label", [f"act_{tag}_p_s"]),
        Line("action", ["WalkS8F", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_p_n"]),
        Line("action", ["WalkN8F", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_p_e"]),
        Line("action", ["WalkE8F", 1]),
        Line("action", ["EndAction", 0]),
        Line("label", [f"act_{tag}_p_w"]),
        Line("action", ["WalkW8F", 1]),
        Line("action", ["EndAction", 0]),
    ]
    return cmds, acts


def _build_nitro_patricia_trie(names16: list[bytes]) -> list[tuple[int, int, int, int]]:
    nodes: list[list[int]] = [[0x7F, 0, 0, 0]]
    node_names: list[bytes] = [b"\x00" * 16]

    def _bit(name: bytes, pos: int) -> int:
        return (name[pos >> 3] >> (pos & 7)) & 1

    for entry_idx, name in enumerate(names16):
        cur = nodes[0][1]
        p_ref = 0x7F
        while nodes[cur][0] < p_ref:
            p_ref = nodes[cur][0]
            cur = nodes[cur][2] if _bit(name, p_ref) else nodes[cur][1]
        other = node_names[cur]
        diff_bit = 127
        while diff_bit >= 0 and _bit(name, diff_bit) == _bit(other, diff_bit):
            diff_bit -= 1
        if diff_bit < 0:
            raise ValueError(f"Duplicate Nitro ResDict entry name: {name!r}")

        parent = 0
        parent_side = 1
        cur = nodes[0][1]
        while nodes[cur][0] > diff_bit and nodes[cur][0] < nodes[parent][0]:
            parent = cur
            if _bit(name, nodes[cur][0]):
                parent_side = 2
                cur = nodes[cur][2]
            else:
                parent_side = 1
                cur = nodes[cur][1]

        new_idx = len(nodes)
        if _bit(name, diff_bit):
            nodes.append([diff_bit, cur, new_idx, entry_idx])
        else:
            nodes.append([diff_bit, new_idx, cur, entry_idx])
        node_names.append(name)
        nodes[parent][parent_side] = new_idx

    return [(n[0], n[1], n[2], n[3]) for n in nodes]


def _pack_nitro_resdict(entries: list[tuple[bytes, bytes]], unit_sz: int) -> bytes:
    cnt = len(entries)
    names16 = [nm for nm, _ in entries]
    trie = _build_nitro_patricia_trie(names16)
    tree_bytes = struct.pack("<HH", 0x0008, 8 + (cnt + 1) * 4) + b"".join(
        struct.pack("<BBBB", *n) for n in trie
    )
    data_hdr = struct.pack("<HH", unit_sz, 4 + cnt * unit_sz)
    body = tree_bytes + data_hdr + b"".join(ent for _, ent in entries) + b"".join(names16)
    return struct.pack("<BBH", 0, cnt, 4 + len(body)) + body


def _merge_btx0_textures(
    dst_btx: bytes,
    src_btx: bytes,
    tex_names: tuple[str, ...],
    pal_names: tuple[str, ...],
) -> bytes:
    def _parse(btx: bytes) -> dict[str, Any]:
        tex0_off = struct.unpack_from("<I", btx, 16)[0]
        t = btx[tex0_off:]
        assert t[:4] == b"TEX0"
        _, tex_sz_8, tex_dict_off, tex_flag, _, tex_data_off = struct.unpack_from("<IHHHHI", t, 8)
        _, t4_sz_8, t4_dict_off, t4_flag, _, t4_data_off, t4_idx_off = struct.unpack_from("<IHHHHII", t, 24)
        _, pal_sz_8, pal_flag, pal_dict_off, _, pal_data_off = struct.unpack_from("<IHHHHI", t, 44)

        def _read_dict(doff: int) -> list[tuple[bytes, bytes]]:
            _, cnt, _ = struct.unpack_from("<BBH", t, doff)
            data_hdr_off = doff + 8 + (cnt + 1) * 4
            unit_sz, _ = struct.unpack_from("<HH", t, data_hdr_off)
            entries_off = data_hdr_off + 4
            names_off = entries_off + cnt * unit_sz
            return [
                (
                    t[names_off + i * 16 : names_off + (i + 1) * 16],
                    t[entries_off + i * unit_sz : entries_off + (i + 1) * unit_sz],
                )
                for i in range(cnt)
            ]

        return {
            "hdr_prefix": btx[:tex0_off],
            "tex_data": bytearray(t[tex_data_off : tex_data_off + tex_sz_8 * 8]),
            "t4_data": bytes(t[t4_data_off : t4_data_off + t4_sz_8 * 8]),
            "t4_idx": bytes(t[t4_idx_off : t4_idx_off + (t4_sz_8 * 8) // 2]) if t4_sz_8 else b"",
            "pal_data": bytearray(t[pal_data_off : pal_data_off + pal_sz_8 * 8]),
            "tex_flag": tex_flag,
            "t4_flag": t4_flag,
            "pal_flag": pal_flag,
            "texs": _read_dict(tex_dict_off),
            "pals": _read_dict(pal_dict_off),
        }

    dst = _parse(dst_btx)
    src = _parse(src_btx)
    assert len(dst["t4_data"]) == 0, "Expected dst BTX0 to have no 4x4 textures"

    dst_tex_set = {nm.rstrip(b"\x00").decode("ascii") for nm, _ in dst["texs"]}
    src_tex_map = {nm.rstrip(b"\x00").decode("ascii"): (nm, ent) for nm, ent in src["texs"]}
    bpp_map = {1: 8, 2: 2, 3: 4, 4: 8, 5: 2, 6: 8, 7: 16}

    for tname in tex_names:
        if tname in dst_tex_set or tname not in src_tex_map:
            continue
        nm16, ent = src_tex_map[tname]
        p0, p1 = struct.unpack("<II", ent)
        fmt = (p0 >> 26) & 7
        assert fmt != 5, f"4x4 texture {tname} not supported by simple merger"
        w = 8 << ((p0 >> 20) & 7)
        h = 8 << ((p0 >> 23) & 7)
        src_off = (p0 & 0xFFFF) * 8
        sz = (w * h * bpp_map[fmt]) // 8
        raw_pixels = src["tex_data"][src_off : src_off + sz]
        while len(dst["tex_data"]) % 8:
            dst["tex_data"].append(0)
        new_off = len(dst["tex_data"])
        dst["tex_data"].extend(raw_pixels)
        while len(dst["tex_data"]) % 8:
            dst["tex_data"].append(0)
        new_p0 = (p0 & ~0xFFFF) | (new_off // 8)
        dst["texs"].append((nm16, struct.pack("<II", new_p0, p1)))
        dst_tex_set.add(tname)

    dst_pal_set = {nm.rstrip(b"\x00").decode("ascii") for nm, _ in dst["pals"]}
    src_pal_map = {nm.rstrip(b"\x00").decode("ascii"): (nm, ent) for nm, ent in src["pals"]}
    src_pal_offs = sorted({struct.unpack("<HH", ent)[0] * 8 for _, ent in src["pals"]} | {len(src["pal_data"])})

    for pname in pal_names:
        if pname in dst_pal_set or pname not in src_pal_map:
            continue
        nm16, ent = src_pal_map[pname]
        poff_8, pflg = struct.unpack("<HH", ent)
        src_off = poff_8 * 8
        next_off = next((o for o in src_pal_offs if o > src_off), len(src["pal_data"]))
        raw_pal = src["pal_data"][src_off:next_off]
        while len(dst["pal_data"]) % 8:
            dst["pal_data"].append(0)
        new_off = len(dst["pal_data"])
        dst["pal_data"].extend(raw_pal)
        while len(dst["pal_data"]) % 8:
            dst["pal_data"].append(0)
        dst["pals"].append((nm16, struct.pack("<HH", new_off // 8, pflg)))
        dst_pal_set.add(pname)

    tex_dict = _pack_nitro_resdict(dst["texs"], 8)
    pal_dict = _pack_nitro_resdict(dst["pals"], 4)
    tex_dict_off = 60  # Right after 60-byte TEX0 header
    pal_dict_off = tex_dict_off + len(tex_dict)
    pad_after_dicts = (8 - ((pal_dict_off + len(pal_dict)) % 8)) % 8
    tex_data_off = pal_dict_off + len(pal_dict) + pad_after_dicts
    t4_data_off = tex_data_off + len(dst["tex_data"])
    t4_idx_off = t4_data_off
    pal_data_off = t4_idx_off

    tex0_body = (
        tex_dict
        + pal_dict
        + bytes(pad_after_dicts)
        + bytes(dst["tex_data"])
        + bytes(dst["pal_data"])
    )
    tex0_sz = 60 + len(tex0_body)
    tex0_hdr = struct.pack(
        "<4sIIHHHHI" + "IHHHHII" + "IHHHHI",
        b"TEX0",
        tex0_sz,
        0,
        len(dst["tex_data"]) // 8,
        tex_dict_off,
        dst["tex_flag"],
        0,
        tex_data_off,
        0,
        0,
        tex_dict_off,
        dst["t4_flag"],
        0,
        t4_data_off,
        t4_idx_off,
        0,
        len(dst["pal_data"]) // 8,
        dst["pal_flag"],
        pal_dict_off,
        0,
        pal_data_off,
    )
    out = bytearray(dst["hdr_prefix"]) + tex0_hdr + tex0_body
    struct.pack_into("<I", out, 8, len(out))
    return bytes(out)


def _add_unity_boat_to_undella(n174: Any, n225: Any, n08: Any, n010: Any) -> None:
    # Merge Unity boat textures (C3Ship_wa, c3ship4_1 + palettes; h_mado already exists in pack 17)
    n174.files[17] = _merge_btx0_textures(
        n174.files[17],
        n174.files[46],
        tex_names=("C3Ship_wa", "c3ship4_1"),
        pal_names=("C3Ship_wa_pl", "c3ship4_1_pl"),
    )

    # Append Unity boat metadata (id 0x00d0, untouched vanilla meta + animations) + BMD0 into a/2/2/5[17]
    def _unpack_ab(raw: bytes) -> list[bytes]:
        cnt = struct.unpack_from("<H", raw, 2)[0]
        offs = struct.unpack_from(f"<{cnt + 1}I", raw, 4)
        return [raw[offs[i] : offs[i + 1]] for i in range(cnt)]

    def _pack_ab(subs: list[bytes]) -> bytes:
        cnt = len(subs)
        cur = 4 + (cnt + 1) * 4
        offs: list[int] = []
        chunks: list[bytes] = []
        for s in subs:
            offs.append(cur)
            pad = (4 - (len(s) % 4)) % 4
            chunks.append(s + bytes(pad))
            cur += len(s) + pad
        offs.append(cur)
        return b"AB" + struct.pack("<H", cnt) + struct.pack(f"<{cnt + 1}I", *offs) + b"".join(chunks)

    subs46 = _unpack_ab(n225.files[46])
    half46 = len(subs46) // 2
    boat_slot = next(i for i in range(half46) if struct.unpack_from("<H", subs46[i], 0)[0] == 0x00D0)
    boat_meta = subs46[boat_slot]
    boat_bmd = subs46[boat_slot + half46]

    subs17 = _unpack_ab(n225.files[17])
    half17 = len(subs17) // 2
    if not any(struct.unpack_from("<H", subs17[i], 0)[0] == 0x00D0 for i in range(half17)):
        new_subs17 = subs17[:half17] + [boat_meta] + subs17[half17:] + [boat_bmd]
        n225.files[17] = _pack_ab(new_subs17)

    # Clone vanilla Undella Town map 94 (chunk 23, 9) into a new Summer-only map chunk in a/0/0/8,
    md = bytearray(n08.files[94])
    _, _, o2, o3 = struct.unpack_from("<4I", md, 4)
    bm_cnt = struct.unpack_from("<I", md, o2)[0]
    boat_rec = struct.pack(
        "<iiiH",
        int(13.0 * 65536),   # tx = 23*32 + 16 + 13.0 = 765.0
        int(-5.5 * 65536),   # Undella Bay water surface height (matches sea rocks BM2..7)
        int(-6.0 * 65536),   # ty = 9*32 + 16 - (-6.0) = 310.0
        0xC000,              # 270 deg: stern West near beach/Sailor, bow East out into Undella Bay
    ) + struct.pack(">H", 0x00D0)
    struct.pack_into("<I", md, o2, bm_cnt + 1)
    md[o3:o3] = boat_rec
    struct.pack_into("<I", md, 16, o3 + 16)
    summer_map_id = len(n08.files)
    n08.files.append(bytes(md))

    # Register native seasonal chunk replacement in a/0/1/0[0] (OV12 reads len // 16 dynamically):
    # matrix=0, sub=0, type=0 (seasonal), Spring=94, Summer=summer_map_id, Autumn=94, Winter=94
    a010_entry = struct.pack("<HBB6H", 0, 0, 0, 94, summer_map_id, 94, 94, 0, 0xFFFF)
    n010.files[0] = bytes(n010.files[0]) + a010_entry


def _patch_unity_undella_ferry(
    zd: bytes,
    n126: Any,
    n56: Any,
    n03: Any,
    n08: Any,
    n010: Any,
    n225: Any,
    n174: Any,
) -> None:
    from .script_editing import Line, assemble, disassemble

    # Inject the 3D Unity boat into a Summer-only Undella Town chunk via a/0/1/0
    _add_unity_boat_to_undella(n174, n225, n08, n010)

    # Castelia Unity Pier (z37, s74, txt 44): Sailor N1 (obj=76, (12,10)) & Unity boat always present
    scr_74_id, _, txt_44_id = struct.unpack("<3H", zd[37 * 48 + 6 : 37 * 48 + 12])
    msg_c_not_summer = _add_msg(
        n03, txt_44_id,
        f"Since Nintendo Wi-Fi closed down,[NextLine]we opened a new route to Undella![End][NextLine]"
        f"We only sail in {_prog('Summer')}, though,[NextLine]and you'll need an {_prog('S.S. Ticket')}!",
    )
    msg_c_no_ticket = _add_msg(
        n03, txt_44_id,
        f"Since Nintendo Wi-Fi closed down,[NextLine]we sail to Undella in {_prog('Summer')}![End][NextLine]"
        f"Show me an {_prog('S.S. Ticket')} and I'll[NextLine]get you right on board!",
    )
    msg_c_ready = _add_msg(
        n03, txt_44_id,
        f"Since Nintendo Wi-Fi closed down,[NextLine]we sail a new route to Undella![End][NextLine]"
        f"Ah, an {_prog('S.S. Ticket')} in {_prog('Summer')}![NextLine]Ready to sail to Undella Town?",
    )

    sf_74 = disassemble(n56.files[scr_74_id])
    # Update sub6 destination to Undella Town beach (412, 753, 306, dir=3 East) and remove Unity Tower reservation
    sub6_idx = sf_74.find_label("sub6")
    if sub6_idx != -1:
        sub6_end = next(
            (i for i in range(sub6_idx + 1, len(sf_74.lines)) if sf_74.lines[i].type == "command" and sf_74.lines[i].parts == ["VMReturn"]),
            len(sf_74.lines),
        )
        new_sub6: list[Line] = []
        for l in sf_74.lines[sub6_idx:sub6_end]:
            if l.type == "command" and l.parts == ["RTReserveScript", 1]:
                continue
            if l.type == "command" and l.parts and l.parts[0] == "MapChangeCore":
                new_sub6.append(Line("command", ["BGMFadeOut", 30]))
                new_sub6.append(Line("command", ["Warp", 412, 755, 307, 3]))
                continue
            new_sub6.append(l)
        sf_74.lines[sub6_idx:sub6_end] = new_sub6

    _replace_scr_block(sf_74, "scr1", [
        Line("label", ["scr1"]),
        Line("command", ["ActorPauseAll"]),
        Line("command", ["PlaySound", 1351]),
        Line("command", ["ActorSetEyeToEye"]),
        Line("command", ["WorkSetConst", 32804, 0]),
        Line("command", ["Store0xD2", 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, "lbl_el_unity_not_summer"]),
        Line("command", ["CheckItemBagNumber", ITEM_SS_TICKET, 1, 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, "lbl_el_unity_no_ticket"]),
        Line("command", ["MsgActorEx", 1024, msg_c_ready, 1, 2, 0]),
        Line("command", ["YesNoWin", 32801]),
        Line("command", ["StackPush", 32801]),
        Line("command", ["StackPushConst", 0]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, "lbl_el_unity_bye"]),
        Line("command", ["VMCall", "sub6"]),
        Line("command", ["VMJump", "lbl_el_unity_end"]),
        Line("label", ["lbl_el_unity_bye"]),
        Line("command", ["MsgActorEx", 1024, 4, 1, 2, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["VMJump", "lbl_el_unity_end"]),
        Line("label", ["lbl_el_unity_not_summer"]),
        Line("command", ["MsgActorEx", 1024, msg_c_not_summer, 1, 2, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["VMJump", "lbl_el_unity_end"]),
        Line("label", ["lbl_el_unity_no_ticket"]),
        Line("command", ["MsgActorEx", 1024, msg_c_no_ticket, 1, 2, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("label", ["lbl_el_unity_end"]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),
    ])
    n56.files[scr_74_id] = assemble(sf_74)

    # Undella Town (z412, ent 589, s824, txt 641):
    # Sailor NPC (obj=76, flag=678 Summer-only) at (754, 306); Unity Boat spawns natively in Summer via a/0/1/0
    scr_824_id, _, txt_641_id = struct.unpack("<3H", zd[412 * 48 + 6 : 412 * 48 + 12])
    ent_589_id = struct.unpack("<H", zd[412 * 48 + 22 : 412 * 48 + 24])[0]

    msg_u_no_ticket = _add_msg(
        n03, txt_641_id,
        f"Since Nintendo Wi-Fi closed down,[NextLine]we dock here for the {_prog('Summer')}![End][NextLine]"
        f"Bring an {_prog('S.S. Ticket')} to sail[NextLine]back to Castelia's Unity Pier!",
    )
    msg_u_ready = _add_msg(
        n03, txt_641_id,
        f"Since Nintendo Wi-Fi closed down,[NextLine]we dock here for the {_prog('Summer')}![End][NextLine]"
        f"Ah, an {_prog('S.S. Ticket')}! Ready to[NextLine]sail back to Castelia Unity Pier?",
    )
    msg_u_board = _add_msg(
        n03, txt_641_id,
        "All aboard! Next stop:[NextLine]Castelia City's Unity Pier![End]",
    )
    msg_u_bye = _add_msg(
        n03, txt_641_id,
        f"Come back anytime this {_prog('Summer')}!",
    )

    sf_824 = disassemble(n56.files[scr_824_id])
    sailor_scr_idx = (max(sf_824.script_links.keys()) + 1) if sf_824.script_links else 0
    sf_824.script_links[sailor_scr_idx] = f"scr{sailor_scr_idx}"

    sailor_npc_idx = n126.files[ent_589_id][5]
    # Flag 678 is Undella's vanilla Summer-only flag (set by s824 scr2, reset only when Store0xD2 == 1 Summer)
    n126.files[ent_589_id] = _append_npc(
        n126.files[ent_589_id],
        obj_code=76,
        flag_id=678,
        scr_idx_1based=sailor_scr_idx + 1,
        x=756,
        y=307,
        z=-32768,
        dir_val=2,
    )

    sf_824.lines.extend([
        # Undella Summer Sailor talk script (no on talk)
        Line("label", [f"scr{sailor_scr_idx}"]),
        Line("command", ["ActorPauseAll"]),
        Line("command", ["PlaySound", 1351]),
        Line("command", ["ActorSetEyeToEye"]),
        Line("command", ["CheckItemBagNumber", ITEM_SS_TICKET, 1, 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, "lbl_el_u_no_ticket"]),
        Line("command", ["MsgActorEx", 1024, msg_u_ready, sailor_npc_idx, 0, 0]),
        Line("command", ["YesNoWin", 32801]),
        Line("command", ["StackPush", 32801]),
        Line("command", ["StackPushConst", 0]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, "lbl_el_u_bye"]),
        Line("command", ["MsgActorEx", 1024, msg_u_board, sailor_npc_idx, 0, 0]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["PlayerGetExState", 32784]),
        Line("command", ["StackPush", 32784]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, "lbl_el_u_nobike"]),
        Line("command", ["PlayerSetSpecialSequence", 1]),
        Line("label", ["lbl_el_u_nobike"]),
        Line("command", ["PlaySound", 1350]),
        Line("command", ["BGMFadeOut", 30]),
        Line("command", ["VMSleep", 8]),
        Line("command", ["Warp", 37, 12, 11, 0]),
        Line("command", ["VMJump", "lbl_el_u_end"]),
        Line("label", ["lbl_el_u_bye"]),
        Line("command", ["MsgActorEx", 1024, msg_u_bye, sailor_npc_idx, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["VMJump", "lbl_el_u_end"]),
        Line("label", ["lbl_el_u_no_ticket"]),
        Line("command", ["MsgActorEx", 1024, msg_u_no_ticket, sailor_npc_idx, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("label", ["lbl_el_u_end"]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),
    ])
    n56.files[scr_824_id] = assemble(sf_824)


def _append_init_triggers(raw_init: bytes, new_pairs: list[tuple[int, int]]) -> bytes:
    entries: list[bytes] = []
    pos = 0
    while pos + 2 <= len(raw_init):
        ttype = struct.unpack_from("<H", raw_init, pos)[0]
        if ttype == 0:
            break
        entries.append(raw_init[pos : pos + 6])
        pos += 6
    for ttype, scr_1b in new_pairs:
        entries.append(struct.pack("<HI", ttype, scr_1b))
    out = b"".join(entries) + b"\x00\x00"
    if len(out) % 4:
        out += b"\x00\x00"
    return out


def _strip_relic_passage_ledge_visual(n08: Any, n09: Any, zd: bytes) -> None:
    mat_id = struct.unpack_from("<H", zd, 503 * 48 + 4)[0]
    m = n09.files[mat_id]
    _, mw, _ = struct.unpack_from("<IHH", m, 0)
    mid = struct.unpack_from("<I", m, 8 + (1 * mw + 0) * 4)[0]  # chunk (0, 1) covers x=0..31, y=32..63
    md = bytearray(n08.files[mid])
    offs = struct.unpack_from("<6I", md, 4)
    bmd_off, bmd_end = offs[0], offs[1]
    bmd = bytearray(md[bmd_off:bmd_end])

    # Locate polygon1 (d0dan_001) in MDL0 -> model 0 -> shp dict
    mdl0 = 20
    mod_ofs_ent = struct.unpack_from("<H", bmd, mdl0 + 8 + 6)[0]
    mod_unit = struct.unpack_from("<H", bmd, mdl0 + 8 + mod_ofs_ent)[0]
    mod_off = mdl0 + struct.unpack_from("<I", bmd, mdl0 + 8 + mod_ofs_ent + 4)[0]
    shp_off = mod_off + struct.unpack_from("<I", bmd, mod_off + 12)[0]
    shp_ofs_ent = struct.unpack_from("<H", bmd, shp_off + 6)[0]
    shp_unit = struct.unpack_from("<H", bmd, shp_off + shp_ofs_ent)[0]
    p1_off = shp_off + struct.unpack_from("<I", bmd, shp_off + shp_ofs_ent + 4 + 1 * shp_unit)[0]
    _, _, _, ofs_dl, sz_dl = struct.unpack_from("<HHIII", bmd, p1_off)
    dl_abs = p1_off + ofs_dl
    dl = bytes(bmd[dl_abs : dl_abs + sz_dl])

    def _s10(v: int) -> int:
        v &= 0x3FF
        return (v - 0x400 if v >= 0x200 else v) << 6

    def _s16(v: int) -> int:
        v &= 0xFFFF
        return v - 0x10000 if v >= 0x8000 else v

    # Parse GX display list into (cmd, param_bytes)
    items: list[tuple[int, bytes]] = []
    i = 0
    while i < len(dl):
        cmds = dl[i : i + 4]
        i += 4
        for c in cmds:
            if c == 0x00:
                continue
            elif c == 0x41:
                items.append((c, b""))
            elif c in (0x40, 0x20, 0x21, 0x22, 0x24, 0x25, 0x26, 0x27, 0x28):
                items.append((c, dl[i : i + 4]))
                i += 4
            elif c == 0x23:
                items.append((c, dl[i : i + 8]))
                i += 8
            else:
                return

    # Filter out primitive groups / triangles at x >= 31.0 (15360 in chunk space)
    kept: list[tuple[int, bytes]] = []
    x = y = z = 0
    dropped_prev = False
    idx = 0
    while idx < len(items):
        c, p = items[idx]
        if c != 0x40:
            kept.append((c, p))
            idx += 1
            continue
        ptype = struct.unpack("<I", p)[0]
        # Collect until END_VTXS (0x41)
        end_idx = idx + 1
        while end_idx < len(items) and items[end_idx][0] != 0x41:
            end_idx += 1
        body = items[idx + 1 : end_idx]

        # Decode vertex positions for each vertex in body
        # Each vertex consists of optional attributes (0x20..0x22) followed by a VTX_* (0x23..0x28)
        verts_data: list[tuple[list[tuple[int, bytes]], tuple[int, int, int]]] = []
        attrs: list[tuple[int, bytes]] = []
        for bc, bp in body:
            if bc in (0x20, 0x21, 0x22):
                attrs.append((bc, bp))
            elif bc in (0x23, 0x24, 0x25, 0x26, 0x27, 0x28):
                if bc == 0x23:
                    xy, zw = struct.unpack("<II", bp)
                    x, y, z = _s16(xy), _s16(xy >> 16), _s16(zw)
                elif bc == 0x24:
                    v = struct.unpack("<I", bp)[0]
                    x, y, z = _s10(v), _s10(v >> 10), _s10(v >> 20)
                elif bc == 0x25:
                    xy = struct.unpack("<I", bp)[0]
                    x, y = _s16(xy), _s16(xy >> 16)
                elif bc == 0x26:
                    xz = struct.unpack("<I", bp)[0]
                    x, z = _s16(xz), _s16(xz >> 16)
                elif bc == 0x27:
                    yz = struct.unpack("<I", bp)[0]
                    y, z = _s16(yz), _s16(yz >> 16)
                elif bc == 0x28:
                    d = struct.unpack("<I", bp)[0]
                    x += _s10(d) >> 6
                    y += _s10(d >> 10) >> 6
                    z += _s10(d >> 20) >> 6
                if dropped_prev and bc in (0x25, 0x26, 0x27, 0x28):
                    v16 = struct.pack("<II", (x & 0xFFFF) | ((y & 0xFFFF) << 16), z & 0xFFFF)
                    attrs.append((0x23, v16))
                else:
                    attrs.append((bc, bp))
                dropped_prev = False
                verts_data.append((attrs, (x, y, z)))
                attrs = []

        def _is_ledge_v(pt: tuple[int, int, int]) -> bool:
            return pt[0] >= 15360  # x_tile >= 31.0

        if ptype == 0 and len(verts_data) % 3 == 0:
            kept_tris: list[tuple[int, bytes]] = []
            for t in range(0, len(verts_data), 3):
                tri = verts_data[t : t + 3]
                if all(_is_ledge_v(v[1]) for v in tri):
                    dropped_prev = True
                else:
                    for v_items, _ in tri:
                        kept_tris.extend(v_items)
            if kept_tris:
                kept.append((0x40, p))
                kept.extend(kept_tris)
                kept.append((0x41, b""))
        else:
            if verts_data and all(_is_ledge_v(v[1]) for v in verts_data):
                dropped_prev = True
            else:
                kept.append((0x40, p))
                for v_items, _ in verts_data:
                    kept.extend(v_items)
                kept.append((0x41, b""))
        idx = end_idx + 1

    # Re-pack kept items into 4-byte command words + params, padded with 0x00 NOPs to sz_dl
    new_dl = bytearray()
    k = 0
    while k < len(kept):
        chunk = kept[k : k + 4]
        k += 4
        cmd_word = bytearray(4)
        param_buf = bytearray()
        for ci, (c, p) in enumerate(chunk):
            cmd_word[ci] = c
            param_buf.extend(p)
        new_dl.extend(cmd_word)
        new_dl.extend(param_buf)
    if len(new_dl) > sz_dl:
        return
    new_dl.extend(b"\x00" * (sz_dl - len(new_dl)))
    bmd[dl_abs : dl_abs + sz_dl] = new_dl
    md[bmd_off:bmd_end] = bmd
    n08.files[mid] = bytes(md)


def _patch_wellspring_clay_entrances(n08: Any, include_wellspring_clay: bool = True) -> None:
    def _s10(v: int) -> int:
        v &= 0x3FF
        return (v - 0x400 if v >= 0x200 else v) << 6

    def _s16(v: int) -> int:
        v &= 0xFFFF
        return v - 0x10000 if v >= 0x8000 else v

    def _parse_dl_tris(dl: bytes) -> list[tuple]:
        tris = []
        i = 0
        cx = cy = cz = cs = ct = 0
        col = 0x7FFF
        nrm: int | None = None
        prim = -1
        cur = []
        while i + 4 <= len(dl):
            cmds = dl[i : i + 4]
            i += 4
            for c in cmds:
                if c == 0:
                    continue
                elif c == 0x40:
                    prim = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                    cur = []
                elif c == 0x41:
                    if prim == 0:
                        for k in range(0, len(cur) - 2, 3):
                            tris.append((cur[k], cur[k + 1], cur[k + 2]))
                    elif prim == 1:
                        for k in range(0, len(cur) - 3, 4):
                            tris.append((cur[k], cur[k + 1], cur[k + 2]))
                            tris.append((cur[k], cur[k + 2], cur[k + 3]))
                    elif prim == 2:
                        for k in range(len(cur) - 2):
                            tris.append((cur[k + 1], cur[k], cur[k + 2]) if (k & 1) else (cur[k], cur[k + 1], cur[k + 2]))
                    elif prim == 3:
                        for k in range(0, len(cur) - 3, 2):
                            tris.append((cur[k], cur[k + 1], cur[k + 3]))
                            tris.append((cur[k], cur[k + 3], cur[k + 2]))
                    cur = []
                    prim = -1
                elif c == 0x20:
                    col = struct.unpack_from("<I", dl, i)[0] & 0x7FFF
                    nrm = None
                    i += 4
                elif c == 0x21:
                    nrm = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                elif c == 0x22:
                    uv = struct.unpack_from("<I", dl, i)[0]
                    cs, ct = _s16(uv), _s16(uv >> 16)
                    i += 4
                elif c in (0x14, 0x30, 0x31, 0x32, 0x33, 0x34):
                    i += 4
                elif c == 0x23:
                    p0, p1 = struct.unpack_from("<II", dl, i)
                    i += 8
                    cx, cy, cz = _s16(p0), _s16(p0 >> 16), _s16(p1)
                    cur.append((cx, cy, cz, cs, ct, col, nrm))
                elif c == 0x24:
                    p0 = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                    cx, cy, cz = _s10(p0), _s10(p0 >> 10), _s10(p0 >> 20)
                    cur.append((cx, cy, cz, cs, ct, col, nrm))
                elif c == 0x25:
                    p0 = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                    cx, cy = _s16(p0), _s16(p0 >> 16)
                    cur.append((cx, cy, cz, cs, ct, col, nrm))
                elif c == 0x26:
                    p0 = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                    cx, cz = _s16(p0), _s16(p0 >> 16)
                    cur.append((cx, cy, cz, cs, ct, col, nrm))
                elif c == 0x27:
                    p0 = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                    cy, cz = _s16(p0), _s16(p0 >> 16)
                    cur.append((cx, cy, cz, cs, ct, col, nrm))
                elif c == 0x28:
                    p0 = struct.unpack_from("<I", dl, i)[0]
                    i += 4
                    cx += (p0 & 0x3FF) - (0x400 if (p0 & 0x200) else 0)
                    cy += ((p0 >> 10) & 0x3FF) - (0x400 if ((p0 >> 10) & 0x200) else 0)
                    cz += ((p0 >> 20) & 0x3FF) - (0x400 if ((p0 >> 20) & 0x200) else 0)
                    cur.append((cx, cy, cz, cs, ct, col, nrm))
        return tris

    def _dl_first_nrm(dl: bytes) -> int | None:
        i = 0
        while i + 4 <= len(dl):
            cmds = dl[i : i + 4]
            i += 4
            for c in cmds:
                if c == 0:
                    continue
                elif c == 0x21:
                    return struct.unpack_from("<I", dl, i)[0]
                elif c in (0x1B, 0x1C, 0x20, 0x22, 0x24, 0x25, 0x26, 0x27, 0x28, 0x40):
                    i += 4
                elif c == 0x23:
                    i += 8
        return None

    def _encode_dl_tris(tris: list[tuple], nrm: int | None = None) -> bytes:
        if not tris:
            return b"\x00\x00\x00\x00"
        items: list[tuple[int, bytes]] = [(0x40, struct.pack("<I", 0))]
        last_col = -1
        last_nrm: int | None = None
        last_uv = None
        for tri in tris:
            for v in tri:
                x, y, z, s, t, col = v[0], v[1], v[2], v[3], v[4], v[5]
                vn = v[6] if len(v) > 6 else nrm
                if vn is not None:
                    if vn != last_nrm:
                        items.append((0x21, struct.pack("<I", vn)))
                        last_nrm = vn
                        last_col = -1
                elif col != last_col:
                    items.append((0x20, struct.pack("<I", col & 0x7FFF)))
                    last_col = col
                    last_nrm = None
                uv = (int(round(s)) & 0xFFFF, int(round(t)) & 0xFFFF)
                if uv != last_uv:
                    items.append((0x22, struct.pack("<HH", uv[0], uv[1])))
                    last_uv = uv
                xi = max(-32768, min(32767, int(round(x))))
                yi = max(-32768, min(32767, int(round(y))))
                zi = max(-32768, min(32767, int(round(z))))
                items.append((0x23, struct.pack("<hhHH", xi, yi, zi & 0xFFFF, 0)))
        items.append((0x41, b""))
        out = bytearray()
        for k in range(0, len(items), 4):
            grp = items[k : k + 4]
            out += bytes([g[0] for g in grp] + [0] * (4 - len(grp)))
            for g in grp:
                out += g[1]
        return bytes(out)

    def _lerp_v(a: tuple, b: tuple, frac: float) -> tuple:
        r = int(round((a[5] & 31) + ((b[5] & 31) - (a[5] & 31)) * frac))
        g = int(round(((a[5] >> 5) & 31) + (((b[5] >> 5) & 31) - ((a[5] >> 5) & 31)) * frac))
        bl = int(round(((a[5] >> 10) & 31) + (((b[5] >> 10) & 31) - ((a[5] >> 10) & 31)) * frac))
        return (
            a[0] + (b[0] - a[0]) * frac,
            a[1] + (b[1] - a[1]) * frac,
            a[2] + (b[2] - a[2]) * frac,
            a[3] + (b[3] - a[3]) * frac,
            a[4] + (b[4] - a[4]) * frac,
            (r & 31) | ((g & 31) << 5) | ((bl & 31) << 10),
            a[6] if len(a) > 6 else None,
        )

    def _clip_axis(poly: list[tuple], axis: int, val: float, keep_le: bool) -> list[tuple]:
        out = []
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            da = (val - a[axis]) if keep_le else (a[axis] - val)
            db = (val - b[axis]) if keep_le else (b[axis] - val)
            if da >= 0:
                out.append(a)
                if db < 0:
                    out.append(_lerp_v(a, b, da / (da - db)))
            elif db >= 0:
                out.append(_lerp_v(a, b, da / (da - db)))
        return out

    def _carve_z_slab(tris: list[tuple], x0: float, x1: float, z0: float, z1: float) -> list[tuple]:
        out = []
        for tri in tris:
            xs = (tri[0][0], tri[1][0], tri[2][0])
            zs = (tri[0][2], tri[1][2], tri[2][2])
            if max(xs) <= x0 or min(xs) >= x1 or max(zs) <= z0 or min(zs) >= z1:
                out.append(tri)
                continue
            for keep_le, zval in ((True, z0), (False, z1)):
                p = _clip_axis(list(tri), 2, zval, keep_le)
                for k in range(1, len(p) - 1):
                    out.append((p[0], p[k], p[k + 1]))
        return out

    def _carve_xz_box(tris: list[tuple], x0: float, x1: float, z0: float, z1: float) -> list[tuple]:
        out = []
        for tri in tris:
            xs = (tri[0][0], tri[1][0], tri[2][0])
            zs = (tri[0][2], tri[1][2], tri[2][2])
            if max(xs) <= x0 or min(xs) >= x1 or max(zs) <= z0 or min(zs) >= z1:
                out.append(tri)
                continue
            for keep_le, zval in ((True, z0), (False, z1)):
                p = _clip_axis(list(tri), 2, zval, keep_le)
                for k in range(1, len(p) - 1):
                    out.append((p[0], p[k], p[k + 1]))
            mid = _clip_axis(_clip_axis(list(tri), 2, z0, False), 2, z1, True)
            if mid:
                for keep_le, xval in ((True, x0), (False, x1)):
                    p = _clip_axis(mid, 0, xval, keep_le)
                    for k in range(1, len(p) - 1):
                        out.append((p[0], p[k], p[k + 1]))
        return out

    def _read_resdict(buf: bytes, doff: int) -> list[tuple[bytes, bytes]]:
        n = buf[doff + 1]
        oe = struct.unpack_from("<H", buf, doff + 6)[0]
        unit = struct.unpack_from("<H", buf, doff + oe)[0]
        data_off = doff + oe + 4
        names_off = data_off + n * unit
        return [
            (bytes(buf[names_off + i * 16 : names_off + (i + 1) * 16]), bytes(buf[data_off + i * unit : data_off + (i + 1) * unit]))
            for i in range(n)
        ]

    def _read_bmd_full(bmd: bytes) -> dict[str, Any]:
        mdl0 = 20
        mod_ofs_ent = struct.unpack_from("<H", bmd, mdl0 + 8 + 6)[0]
        mod_off = mdl0 + struct.unpack_from("<I", bmd, mdl0 + 8 + mod_ofs_ent + 4)[0]
        sbc_rel, mat_rel, shp_rel = struct.unpack_from("<3I", bmd, mod_off + 4)
        sbc_off, mat_off, shp_off = mod_off + sbc_rel, mod_off + mat_rel, mod_off + shp_rel
        ofs_tex_dict, ofs_pltt_dict = struct.unpack_from("<HH", bmd, mat_off)
        mat_dict = _read_resdict(bmd, mat_off + 4)
        tex_dict = _read_resdict(bmd, mat_off + ofs_tex_dict)
        pltt_dict = _read_resdict(bmd, mat_off + ofs_pltt_dict)
        mats = []
        for mi, (nm16, raw_rel) in enumerate(mat_dict):
            mo = mat_off + struct.unpack_from("<I", raw_rel, 0)[0]
            m_sz = struct.unpack_from("<H", bmd, mo + 2)[0]
            mats.append({"idx": mi, "name16": nm16, "name": nm16.split(b"\x00")[0].decode("ascii", "ignore"), "data": bytes(bmd[mo : mo + m_sz])})
        mat_to_tex: dict[int, bytes] = {}
        for nm16, d in tex_dict:
            lo, cnt = struct.unpack_from("<HB", d, 0)
            for k in range(cnt):
                mat_to_tex[bmd[mat_off + lo + k]] = nm16
        mat_to_pltt: dict[int, bytes] = {}
        for nm16, d in pltt_dict:
            lo, cnt = struct.unpack_from("<HB", d, 0)
            for k in range(cnt):
                mat_to_pltt[bmd[mat_off + lo + k]] = nm16
        for m in mats:
            m["tex16"] = mat_to_tex.get(m["idx"])
            m["pltt16"] = mat_to_pltt.get(m["idx"])
        shp_to_mat: dict[int, int] = {}
        cur_m = -1
        p = sbc_off
        sbc_end = sbc_off
        while p < mat_off:
            op = bmd[p]
            cmd = op & 0x1F
            if cmd == 1:
                sbc_end = p + 1
                break
            elif cmd == 4:
                cur_m = bmd[p + 1]; p += 2
            elif cmd == 5:
                shp_to_mat[bmd[p + 1]] = cur_m; p += 2
            elif cmd in (0, 11): p += 1
            elif cmd == 2: p += 3
            elif cmd in (3, 13): p += 2
            elif cmd == 6: p += 4 + (1 if ((op >> 5) & 1) else 0) + (1 if ((op >> 5) & 2) else 0)
            elif cmd == 7: p += 5 + (1 if ((op >> 5) & 1) else 0) + (1 if ((op >> 5) & 2) else 0)
            elif cmd == 8: p += 5
            elif cmd == 9: p += 2 + bmd[p + 1] * 3
            elif cmd == 12: p += 4
            else: p += 1
        shp_dict = _read_resdict(bmd, shp_off)
        shapes = []
        for si, (nm16, raw_rel) in enumerate(shp_dict):
            so = shp_off + struct.unpack_from("<I", raw_rel, 0)[0]
            _, _, _, ofs_dl, sz_dl = struct.unpack_from("<HHIII", bmd, so)
            mi = shp_to_mat.get(si, -1)
            shapes.append({
                "idx": si, "name16": nm16, "mat_idx": mi,
                "mat_name": mats[mi]["name"] if 0 <= mi < len(mats) else "?",
                "hdr": bytes(bmd[so : so + 16]), "dl": bytes(bmd[so + ofs_dl : so + ofs_dl + sz_dl]),
            })
        return {"mdl0": mdl0, "mod_off": mod_off, "sbc_off": sbc_off, "sbc_end": sbc_end, "mats": mats, "shapes": shapes}

    def _rebuild_bmd_full(bmd: bytes, new_dls: dict[int, bytes], extra_items: list[tuple[dict[str, Any], bytes, bytes]]) -> bytes:
        info = _read_bmd_full(bmd)
        mod_off, sbc_off, sbc_end = info["mod_off"], info["sbc_off"], info["sbc_end"]
        mats, shapes = list(info["mats"]), list(info["shapes"])
        tail_len = 2 if (sbc_end >= sbc_off + 2 and bmd[sbc_end - 2] == 0x2B) else 1
        sbc_bytes = bytearray(bmd[sbc_off : sbc_end - tail_len])
        for (d_mat, shp_hdr, dl_bytes) in extra_items:
            new_mi, new_si = len(mats), len(shapes)
            mats.append({"idx": new_mi, "name16": d_mat["name16"], "name": d_mat["name"], "data": d_mat["data"], "tex16": d_mat["tex16"], "pltt16": d_mat["pltt16"]})
            shapes.append({"idx": new_si, "name16": f"polygon{new_si}".encode("ascii")[:16].ljust(16, b"\x00"), "mat_idx": new_mi, "mat_name": d_mat["name"], "hdr": shp_hdr, "dl": dl_bytes})
            sbc_bytes += bytes([0x04, new_mi, 0x05, new_si])
        sbc_bytes += bmd[sbc_end - tail_len : sbc_end]
        while len(sbc_bytes) & 3:
            sbc_bytes += b"\x00"
        tex_groups: dict[bytes, list[int]] = {}
        pltt_groups: dict[bytes, list[int]] = {}
        for m in mats:
            if m["tex16"] is not None:
                tex_groups.setdefault(m["tex16"], []).append(m["idx"])
            if m["pltt16"] is not None:
                pltt_groups.setdefault(m["pltt16"], []).append(m["idx"])
        ofs_tex = 4 + len(_pack_nitro_resdict([(m["name16"], b"\x00\x00\x00\x00") for m in mats], 4))
        ofs_pltt = ofs_tex + len(_pack_nitro_resdict([(nm, b"\x00\x00\x00\x00") for nm in tex_groups], 4))
        id_base = ofs_pltt + len(_pack_nitro_resdict([(nm, b"\x00\x00\x00\x00") for nm in pltt_groups], 4))
        id_blob = bytearray()
        tex_ent = []
        for nm, mids in tex_groups.items():
            tex_ent.append((nm, struct.pack("<HBB", id_base + len(id_blob), len(mids), 0)))
            id_blob += bytes(mids)
        pltt_ent = []
        for nm, mids in pltt_groups.items():
            pltt_ent.append((nm, struct.pack("<HBB", id_base + len(id_blob), len(mids), 0)))
            id_blob += bytes(mids)
        while (id_base + len(id_blob)) & 3:
            id_blob += b"\x00"
        mat_base = id_base + len(id_blob)
        mat_ent, mat_blob = [], bytearray()
        for m in mats:
            mat_ent.append((m["name16"], struct.pack("<I", mat_base + len(mat_blob))))
            mat_blob += m["data"]
            while len(mat_blob) & 3:
                mat_blob += b"\x00"
        mat_sec = struct.pack("<HH", ofs_tex, ofs_pltt) + _pack_nitro_resdict(mat_ent, 4) + _pack_nitro_resdict(tex_ent, 4) + _pack_nitro_resdict(pltt_ent, 4) + id_blob + mat_blob
        hdr_base = len(_pack_nitro_resdict([(s["name16"], b"\x00\x00\x00\x00") for s in shapes], 4))
        dl_base = hdr_base + len(shapes) * 16
        shp_ent, shp_hdrs, dl_blob = [], bytearray(), bytearray()
        for si, sh in enumerate(shapes):
            dl = new_dls.get(si, sh["dl"])
            while len(dl) & 3:
                dl += b"\x00"
            s_rel = hdr_base + si * 16
            shp_ent.append((sh["name16"], struct.pack("<I", s_rel)))
            h = bytearray(sh["hdr"])
            struct.pack_into("<II", h, 8, (dl_base + len(dl_blob)) - s_rel, len(dl))
            shp_hdrs += h
            dl_blob += dl
        shp_sec = _pack_nitro_resdict(shp_ent, 4) + shp_hdrs + dl_blob
        out = bytearray(bmd[:sbc_off]) + sbc_bytes + mat_sec + shp_sec
        new_mat_rel = (sbc_off - mod_off) + len(sbc_bytes)
        new_shp_rel = new_mat_rel + len(mat_sec)
        struct.pack_into("<IIII", out, mod_off + 4, sbc_off - mod_off, new_mat_rel, new_shp_rel, len(out) - mod_off)
        out[mod_off + 24] = len(mats)
        out[mod_off + 25] = len(shapes)
        struct.pack_into("<I", out, mod_off, len(out) - mod_off)
        struct.pack_into("<I", out, info["mdl0"] + 4, len(out) - info["mdl0"])
        struct.pack_into("<I", out, 8, len(out))
        return bytes(out)

    def _get_bmd(cid: int) -> bytes:
        md = n08.files[cid]
        o0, o1 = struct.unpack_from("<II", md, 4)
        return bytes(md[o0:o1])

    def _set_bmd(cid: int, new_bmd: bytes) -> None:
        md = bytearray(n08.files[cid])
        sec_cnt = struct.unpack_from("<H", md, 2)[0]
        offs = list(struct.unpack_from(f"<{sec_cnt + 1}I", md, 4))
        while len(new_bmd) & 3:
            new_bmd += b"\x00"
        delta = len(new_bmd) - (offs[1] - offs[0])
        md[offs[0]:offs[1]] = new_bmd
        for k in range(1, sec_cnt + 1):
            struct.pack_into("<I", md, 4 + k * 4, offs[k] + delta)
        n08.files[cid] = bytes(md)

    def _mirror_translate(tris: list[tuple], x_sum: float, dy: float, dz: float, floor_y: float | None = None) -> list[tuple]:
        out = []
        for tri in tris:
            m = []
            for v in tri:
                ny = floor_y if (floor_y is not None and v[1] == 128) else (v[1] + dy)
                m.append((x_sum - v[0], ny, v[2] + dz, v[3], v[4], v[5], v[6] if len(v) > 6 else None))
            out.append((m[0], m[2], m[1]))
        return out

    if include_wellspring_clay:
        # Wellspring Cave 1F (chunk 486):
        def _shift_ws_west_step(tris: list[tuple], is_flat_cap: bool = False) -> list[tuple]:
            out = []
            for tri in tris:
                xs = (tri[0][0], tri[1][0], tri[2][0])
                zs = (tri[0][2], tri[1][2], tri[2][2])
                if is_flat_cap:
                    if min(xs) >= -14400 and max(xs) <= -8500 and any(z in (11264, 12288) for z in zs):
                        out.append(tuple(
                            (v[0], v[1], v[2] + 2048, v[3], v[4], v[5], v[6])
                            if (-14400 <= v[0] <= -8500 and v[2] in (11264, 12288)) else v
                            for v in tri
                        ))
                    else:
                        out.append(tri)
                    continue
                if min(xs) >= -13500 and max(xs) <= -8100:
                    if min(zs) >= 10240 and max(zs) <= 11264:
                        out.append(tuple((v[0], v[1], v[2] + 2048, v[3], v[4], v[5], v[6]) for v in tri))
                        continue
                    if any(z == 11264 for z in zs) and (min(zs) < 10240 or max(zs) > 11264):
                        out.append(tuple(
                            (v[0], v[1], v[2] + 2048, v[3] - 512, v[4], v[5], v[6])
                            if v[2] == 11264 else v
                            for v in tri
                        ))
                        continue
                out.append(tri)
            return out

        info653 = _read_bmd_full(_get_bmd(653))
        extra_486 = []
        # Fit chunk 653's west arch (X=-13312..-11264, Y=64..2048) onto chunk 486's west cliff
        for mat_nm in ("d0ana_001", "d0ana_002"):
            sh = next(s for s in info653["shapes"] if s["mat_name"] == mat_nm)
            tris = []
            for tri in _parse_dl_tris(sh["dl"]):
                if not (
                    -14000 <= (tri[0][0] + tri[1][0] + tri[2][0]) / 3.0 <= -9500
                    and -7680 <= (tri[0][2] + tri[1][2] + tri[2][2]) / 3.0 <= -3584
                ):
                    continue
                new_v = []
                for v in tri:
                    # Keep full 1:1 depth into the west wall (-9216..-11264, like Mistralton Cave)
                    # and Y=[64..1664] so the player's hat clears the arch cleanly without clipping
                    nx = -9216.0 + (v[0] - (-11264.0))
                    ny = 64.0 + max(0.0, v[1] - 64.0) * (1600.0 / 1984.0)
                    new_v.append((nx, ny, v[2] + 16384.0, v[3], v[4], v[5], v[6]))
                tris.append(tuple(new_v))
            extra_486.append((info653["mats"][sh["mat_idx"]], sh["hdr"], _encode_dl_tris(tris)))
        bmd486 = _get_bmd(486)
        info486 = _read_bmd_full(bmd486)
        new_dls_486 = {}
        for sh in info486["shapes"]:
            mnm = sh["mat_name"]
            if mnm in ("d0gake_001", "d0gake_001b", "d0gake_002b"):
                tris = _shift_ws_west_step(_parse_dl_tris(sh["dl"]))
                carved = _carve_z_slab(tris, -11400, -9000, 9600, 11904)
                new_dls_486[sh["idx"]] = _encode_dl_tris(carved)
            elif mnm in ("d0yuka_002", "d0gake_heri"):
                tris = _shift_ws_west_step(_parse_dl_tris(sh["dl"]), is_flat_cap=True)
                carved = _carve_xz_box(tris, -11264, -9216, 9600, 11904)
                new_dls_486[sh["idx"]] = _encode_dl_tris(carved)
        _set_bmd(486, _rebuild_bmd_full(bmd486, new_dls_486, extra_486))

        # Clay Tunnel (chunk 745): mirror the narrow horizontal wooden mine-shaft connector from chunk 703
        info703 = _read_bmd_full(_get_bmd(703))
        extra_745 = []
        for mat_nm, fy in (("d29cave02", None), ("d29ana2", 0.0)):
            sh = next(s for s in info703["shapes"] if s["mat_name"] == mat_nm)
            tris = _mirror_translate(_parse_dl_tris(sh["dl"]), -4096.0, -128.0, 9408.0, floor_y=fy)
            extra_745.append((info703["mats"][sh["mat_idx"]], sh["hdr"], _encode_dl_tris(tris)))
        sh703_bed = next(s for s in info703["shapes"] if s["mat_name"] == "d29bedrock")
        shadow_703 = [
            t for t in _parse_dl_tris(sh703_bed["dl"])
            if all(-11264 <= v[0] <= -10240 and -2432 <= v[2] <= -1024 for v in t)
        ]
        shadow_745 = _mirror_translate(shadow_703, -4096.0, -128.0, 9408.0)
        bmd745 = _get_bmd(745)
        info745 = _read_bmd_full(bmd745)
        new_dls_745 = {}
        for sh in info745["shapes"]:
            if sh["mat_name"] == "d29cliff":
                tris = _parse_dl_tris(sh["dl"])
                carved = _carve_z_slab(tris, 7000, 9000, 6720, 8640)
                if len(carved) != len(tris):
                    new_dls_745[sh["idx"]] = _encode_dl_tris(carved)
            elif sh["mat_name"] == "d29cliffue":
                tris = _parse_dl_tris(sh["dl"])
                carved = _carve_z_slab(tris, 7700, 8500, 6720, 8640)
                if len(carved) != len(tris):
                    new_dls_745[sh["idx"]] = _encode_dl_tris(carved)
            elif sh["mat_name"] == "d29bedrock" and shadow_745:
                tris = _carve_xz_box(_parse_dl_tris(sh["dl"]), 6144, 7168, 6976, 8384)
                tris = _carve_xz_box(tris, 7168, 10240, 6720, 8640)
                new_dls_745[sh["idx"]] = _encode_dl_tris(tris + shadow_745)
        _set_bmd(745, _rebuild_bmd_full(bmd745, new_dls_745, extra_745))

    # Pledge Grove (z614, Spring/Summer/Winter chunk 821 + Autumn chunk 823):
    info69 = _read_bmd_full(_get_bmd(69))
    sh69_mori = next(s for s in info69["shapes"] if s["mat_name"] == "mori01s")
    mori_pg = [
        tuple((v[0] + 13312.0, (192.0 if v[1] <= 128.0 else v[1]), v[2], v[3], v[4], v[5], v[6]) for v in tri)
        for tri in _parse_dl_tris(sh69_mori["dl"])
    ]
    arch69_trees: dict[str, list[tuple]] = {}
    for mnm in ("ki02c", "ki03ax", "ki03bx", "ki03dx"):
        sh = next((s for s in info69["shapes"] if s["mat_name"] == mnm), None)
        if sh is None:
            continue
        # Extract only the front curved tree arch framing mori01s (tZ >= 4.0, raw >= -12288)
        arch_tris = []
        for tri in _parse_dl_tris(sh["dl"]):
            cx = (tri[0][0] + tri[1][0] + tri[2][0]) / 3.0
            cz = (tri[0][2] + tri[1][2] + tri[2][2]) / 3.0
            xs_t = [v[0] for v in tri]
            if (
                -9216.0 <= cx <= -3072.0
                and -12288.0 <= cz <= -9216.0
                and max(xs_t) - min(xs_t) >= 64.0
                and all(v[2] >= -12288.0 for v in tri)
                and all(4096.0 <= v[0] + 13312.0 <= 10240.0 for v in tri)
            ):
                arch_tris.append(tuple((v[0] + 13312.0, v[1], v[2], v[3], v[4], v[5], v[6]) for v in tri))
        arch69_trees[mnm] = arch_tris

    for pg_cid in (821, 823):
        bmd_pg = _get_bmd(pg_cid)
        info_pg = _read_bmd_full(bmd_pg)
        new_dls_pg = {}
        # Chunk 823 (Autumn) uses red ki02ay/ki02by/ki02dy for the north forest instead of olive ki03ax/bx/dx
        arch_map_pg = (
            {"ki02c": "ki02c", "ki02ay": "ki03ax", "ki02by": "ki03bx", "ki02dy": "ki03dx"}
            if pg_cid == 823
            else {"ki02c": "ki02c", "ki03ax": "ki03ax", "ki03bx": "ki03bx", "ki03dx": "ki03dx"}
        )
        for sh in info_pg["shapes"]:
            mnm = sh["mat_name"]
            if mnm.startswith("ki"):
                tris = _parse_dl_tris(sh["dl"])
                # Duplicate the north border trees (tZ=[0..4], raw -16384..-12288) shifted 4 tiles north (-4096)
                # so the camera at y=6 never sees blue sky/void past the northern tree line
                north_fill = []
                for tri in tris:
                    if min(v[2] for v in tri) < -12288.0 and max(v[2] for v in tri) > -16384.0:
                        clipped = _clip_axis(_clip_axis(list(tri), 2, -16384.0, False), 2, -12288.0, True)
                        for k in range(1, len(clipped) - 1):
                            nt = (clipped[0], clipped[k], clipped[k + 1])
                            north_fill.append(tuple((v[0], v[1], v[2] - 4096.0, v[3], v[4], v[5], v[6]) for v in nt))
                # Carve arch pocket on exact arch69 bounds tX=[20..26], tZ=[4..8] and neck tX=[22..24], tZ=[8..13]
                carved = _carve_xz_box(tris, 4096, 10240, -12288, -8128)
                carved = _carve_xz_box(carved, 6144, 8192, -8256, -3072)
                src_key = arch_map_pg.get(mnm)
                new_dls_pg[sh["idx"]] = _encode_dl_tris(carved + north_fill + (arch69_trees.get(src_key, []) if src_key else []))
            elif mnm == "grass01ax":
                tris = _parse_dl_tris(sh["dl"])
                # Extend grass floor north to tZ=-8 so no blue void shows under the extra north trees
                g_col = tris[0][0][5] if tris else 0x7FFF
                x0, x1, z0, z1 = -20480.0, 22528.0, -24576.0, -16384.0
                g_quad = [
                    ((x0, 0.0, z0, 0, 0, g_col), (x0, 0.0, z1, 0, 2048, g_col), (x1, 0.0, z1, 10752, 2048, g_col)),
                    ((x0, 0.0, z0, 0, 0, g_col), (x1, 0.0, z1, 10752, 2048, g_col), (x1, 0.0, z0, 10752, 0, g_col)),
                ]
                new_dls_pg[sh["idx"]] = _encode_dl_tris(tris + g_quad, nrm=_dl_first_nrm(sh["dl"]))
        _set_bmd(pg_cid, _rebuild_bmd_full(bmd_pg, new_dls_pg, [(info69["mats"][sh69_mori["mat_idx"]], sh69_mori["hdr"], _encode_dl_tris(mori_pg))]))

    # Anville Town (z418, chunk 160): graft Route 19's parallel-to-cliff stairs (kaidan01a from chunk 282)
    info282 = _read_bmd_full(_get_bmd(282))
    sh282_kaid = next(s for s in info282["shapes"] if s["mat_name"] == "kaidan01a")
    step_tris_160 = []
    for tri in _parse_dl_tris(sh282_kaid["dl"]):
        if not all(-13000.0 <= v[2] <= -9000.0 for v in tri):
            continue
        nv = []
        for v in tri:
            nx = v[0] - 16384.0  # tX [21.78..27.50] -> [5.78..11.50]
            nz = v[2] + 17920.0  # tZ [4.00..6.00] -> [21.50..23.50] (flush against cliff wall)
            # Remap tY [+0.94..+6.00] (960..6144) -> [-1.50..+4.88] (-1536..+4992), keeping railing offset
            t_y = (v[1] - 960.0) / (6144.0 - 960.0)
            ny = -1536.0 + t_y * (4992.0 - (-1536.0))
            nv.append((nx, ny, nz, v[3], v[4], v[5], v[6]))
        step_tris_160.append(tuple(nv))

    # Clone chunk 822's native south-facing forest exit (same style as Pledge Grove south exit),
    # clipping mori01s to Z<=12160 so zero dark floor peeks out beneath the south tree trunks
    info822 = _read_bmd_full(_get_bmd(822))
    sh822_mori = next(s for s in info822["shapes"] if s["mat_name"] == "mori01s")
    mori_160 = []
    for tri in _parse_dl_tris(sh822_mori["dl"]):
        sh_t = [(v[0] - 11264.0, v[1] - 1408.0, v[2] + 3584.0, v[3], v[4], v[5], v[6]) for v in tri]
        clipped_m = _clip_axis(sh_t, 2, 12160.0, True)
        for k in range(1, len(clipped_m) - 1):
            mori_160.append((clipped_m[0], clipped_m[k], clipped_m[k + 1]))
    arch160_trees: dict[str, list[tuple]] = {}
    for mnm in ("ki02c", "ki03ax", "ki03bx", "ki03dx"):
        sh = next((s for s in info822["shapes"] if s["mat_name"] == mnm), None)
        if sh is None:
            continue
        arch_tris = []
        for tri in _parse_dl_tris(sh["dl"]):
            # Keep only whole curved arch tree quads (all 3 verts inside X=[-3072..3072], Z=[7040..10368])
            # so zero background sheets or half-sliced diagonal quads leak into the grass clearing
            if all(-3072.0 <= v[0] <= 3072.0 and 7040.0 <= v[2] <= 10368.0 for v in tri):
                arch_tris.append(tuple((v[0] - 11264.0, v[1] - 1280.0, v[2] + 3584.0, v[3], v[4], v[5], v[6]) for v in tri))
        arch160_trees[mnm] = arch_tris

    bmd160 = _get_bmd(160)
    info160 = _read_bmd_full(bmd160)
    new_dls_160 = {}
    # Landing & stair cliff coordinates (raw units: tile tX -> (tX-16)*1024, tZ -> (tZ-16)*1024):
    for sh in info160["shapes"]:
        mnm = sh["mat_name"]
        if mnm in ("out34_saku01", "h_kage"):
            # Open the right fence and its ground shadow cleanly flush with the post at tX=14.0 (X=-2048)
            tris = _parse_dl_tris(sh["dl"])
            carved = _carve_xz_box(tris, -6144, -2048, 4096, 5120)
            new_dls_160[sh["idx"]] = _encode_dl_tris(carved)
        elif mnm == "grass01ax":
            tris = _parse_dl_tris(sh["dl"])
            up_sample = next((t for t in tris if t[0][1] > 4000.0), tris[0])
            lo_sample = next((t for t in tris if t[0][1] < -1000.0), tris[0])
            u_col = up_sample[0][5]
            l_col = lo_sample[0][5]
            extra_g = [
                # Upper landing quad at Y=4992, tX=[11.50..13.0] (-4608..-3072), flush with kaidan01a top edge (zero Z-fighting)
                ((-4608.0, 4992.0, 5120.0, 7040, 2304, u_col), (-4608.0, 4992.0, 7168.0, 7040, 2816, u_col), (-3072.0, 4992.0, 7168.0, 7424, 2816, u_col)),
                ((-4608.0, 4992.0, 5120.0, 7040, 2304, u_col), (-3072.0, 4992.0, 7168.0, 7424, 2816, u_col), (-3072.0, 4992.0, 5120.0, 7424, 2304, u_col)),
                # Lower south grass padding at Y=-1536, X=[-16384..16384], Z=[16384..24576]
                ((-16384.0, -1536.0, 16384.0, 0, 0, l_col), (-16384.0, -1536.0, 24576.0, 0, 2048, l_col), (16384.0, -1536.0, 24576.0, 8192, 2048, l_col)),
                ((-16384.0, -1536.0, 16384.0, 0, 0, l_col), (16384.0, -1536.0, 24576.0, 8192, 2048, l_col), (16384.0, -1536.0, 16384.0, 8192, 0, l_col)),
            ]
            new_dls_160[sh["idx"]] = _encode_dl_tris(tris + extra_g, nrm=_dl_first_nrm(sh["dl"]))
        elif mnm == "gake1_1":
            tris = _parse_dl_tris(sh["dl"])
            # Remove old cliff lip behind the landing tX=[11.0..13.0], tZ=[20.5..22.0]
            carved = _carve_xz_box(tris, -5120, -3072, 4608, 6144)
            c_col = tris[0][0][5] if tris else 0x7FFF
            lip = [
                # South lip along tX=[11.50..13.0], tZ=23.0->23.5
                ((-4608.0, 4992.0, 7168.0, 128, 0, c_col), (-4608.0, 4736.0, 7680.0, 128, 128, c_col), (-3072.0, 4736.0, 7680.0, 512, 128, c_col)),
                ((-4608.0, 4992.0, 7168.0, 128, 0, c_col), (-3072.0, 4736.0, 7680.0, 512, 128, c_col), (-3072.0, 4992.0, 7168.0, 512, 0, c_col)),
                # East lip along tX=13.0->13.5, tZ=[21.0..23.0]
                ((-3072.0, 4992.0, 7168.0, 0, 0, c_col), (-2560.0, 4736.0, 7168.0, 0, 128, c_col), (-2560.0, 4736.0, 5632.0, 384, 128, c_col)),
                ((-3072.0, 4992.0, 7168.0, 0, 0, c_col), (-2560.0, 4736.0, 5632.0, 384, 128, c_col), (-3072.0, 4992.0, 5120.0, 512, 0, c_col)),
                # Chamfered SE corner triangle connecting south & east lips
                ((-3072.0, 4992.0, 7168.0, 0, 0, c_col), (-3072.0, 4736.0, 7680.0, 0, 128, c_col), (-2560.0, 4736.0, 7168.0, 128, 128, c_col)),
            ]
            new_dls_160[sh["idx"]] = _encode_dl_tris(carved + lip, nrm=0x7FC00)
        elif mnm == "yamagake01":
            tris = _parse_dl_tris(sh["dl"])
            carved = _carve_xz_box(tris, -5120, -3072, 4608, 6144)
            c_col = tris[0][0][5] if tris else 0x7FFF
            y_nrm = next((v[6] for t in tris for v in t if v[6] is not None and abs(t[0][2] - t[1][2]) < 64 and abs(t[0][2] - t[2][2]) < 64), _dl_first_nrm(sh["dl"]))
            y_top, y_mid = 4736.0, -640.0
            support = [
                # Sloped cliff rock wedge recessed behind kaidan01a front railing (Z=7552, X=[-9216..-4576])
                ((-9216.0, y_mid, 7552.0, 0, 512, c_col), (-4576.0, y_mid, 7552.0, 1160, 512, c_col), (-4576.0, y_top, 7552.0, 1160, 0, c_col)),
                # Vertical seam sealer facing -X at X=-4608 (flush with kaidan01a right end & gake1_1 lip, zero coplanar overlap)
                ((-4608.0, y_top, 7488.0, 0, 0, c_col), (-4608.0, y_mid, 7712.0, 48, 512, c_col), (-4608.0, y_mid, 7488.0, 0, 512, c_col)),
                ((-4608.0, y_top, 7488.0, 0, 0, c_col), (-4608.0, y_top, 7712.0, 48, 0, c_col), (-4608.0, y_mid, 7712.0, 48, 512, c_col)),
                # South cliff face under landing at Z=7680, starting flush at X=-4608 (never overlaps kaidan01a railing)
                ((-4608.0, y_top, 7680.0, 0, 0, c_col), (-4608.0, y_mid, 7680.0, 0, 512, c_col), (-3072.0, y_mid, 7680.0, 384, 512, c_col)),
                ((-4608.0, y_top, 7680.0, 0, 0, c_col), (-3072.0, y_mid, 7680.0, 384, 512, c_col), (-3072.0, y_top, 7680.0, 384, 0, c_col)),
                # Chamfered SE corner wall (-3072, 7680) -> (-2560, 7168)
                ((-3072.0, y_top, 7680.0, 0, 0, c_col), (-3072.0, y_mid, 7680.0, 0, 512, c_col), (-2560.0, y_mid, 7168.0, 192, 512, c_col)),
                ((-3072.0, y_top, 7680.0, 0, 0, c_col), (-2560.0, y_mid, 7168.0, 192, 512, c_col), (-2560.0, y_top, 7168.0, 192, 0, c_col)),
                # East cliff face at X=-2560, Z=[5632..7168]
                ((-2560.0, y_top, 7168.0, 0, 0, c_col), (-2560.0, y_mid, 7168.0, 0, 512, c_col), (-2560.0, y_mid, 5632.0, 384, 512, c_col)),
                ((-2560.0, y_top, 7168.0, 0, 0, c_col), (-2560.0, y_mid, 5632.0, 384, 512, c_col), (-2560.0, y_top, 5632.0, 384, 0, c_col)),
            ]
            new_dls_160[sh["idx"]] = _encode_dl_tris(carved + support, nrm=y_nrm)
        elif mnm == "gake01a":
            tris = _parse_dl_tris(sh["dl"])
            # Carve old sloping cliff base behind the stairs + landing (tX=[5.8..13.0]) and replace the
            carved = _carve_xz_box(tris, -10445, -3072, 4608, 6656)
            c_col = tris[0][0][5] if tris else 0x7FFF
            g_nrm = next((v[6] for t in tris for v in t if v[6] is not None and max(u[0] for u in t) - min(u[0] for u in t) > 512), _dl_first_nrm(sh["dl"]))
            y_mid, y_bot = -512.0, -1536.0
            base_skirt = [
                # Flush vertical tan cliff base behind kaidan01a at Z=5632, extended left to -10573 to seal bottom edge
                ((-10573.0, 0.0, 5632.0, 0, 0, c_col), (-10573.0, y_bot, 5632.0, 0, 256, c_col), (-5120.0, y_bot, 5632.0, 1363, 256, c_col)),
                ((-10573.0, 0.0, 5632.0, 0, 0, c_col), (-5120.0, y_bot, 5632.0, 1363, 256, c_col), (-5120.0, 0.0, 5632.0, 1363, 0, c_col)),
                # Rounded rocky cliff base along under-stair wedge (Z=7552->8064, X<=-4576) + landing south face
                ((-8704.0, y_mid, 7552.0, 0, 0, c_col), (-8704.0, y_bot, 8064.0, 0, 256, c_col), (-4576.0, y_bot, 8064.0, 1032, 256, c_col)),
                ((-8704.0, y_mid, 7552.0, 0, 0, c_col), (-4576.0, y_bot, 8064.0, 1032, 256, c_col), (-4576.0, y_mid, 7552.0, 1032, 0, c_col)),
                ((-4608.0, y_mid, 7488.0, 0, 0, c_col), (-4608.0, y_bot, 8224.0, 48, 256, c_col), (-4608.0, y_bot, 8000.0, 0, 256, c_col)),
                ((-4608.0, y_mid, 7488.0, 0, 0, c_col), (-4608.0, y_mid, 7712.0, 48, 0, c_col), (-4608.0, y_bot, 8224.0, 48, 256, c_col)),
                ((-4608.0, y_mid, 7680.0, 0, 0, c_col), (-4608.0, y_bot, 8192.0, 0, 256, c_col), (-3072.0, y_bot, 8192.0, 384, 256, c_col)),
                ((-4608.0, y_mid, 7680.0, 0, 0, c_col), (-3072.0, y_bot, 8192.0, 384, 256, c_col), (-3072.0, y_mid, 7680.0, 384, 0, c_col)),
                # Chamfered SE base corner (-3072, 7680/8192) -> (-2560/-2048, 7168)
                ((-3072.0, y_mid, 7680.0, 0, 0, c_col), (-3072.0, y_bot, 8192.0, 0, 256, c_col), (-2048.0, y_bot, 7168.0, 256, 256, c_col)),
                ((-3072.0, y_mid, 7680.0, 0, 0, c_col), (-2048.0, y_bot, 7168.0, 256, 256, c_col), (-2560.0, y_mid, 7168.0, 256, 0, c_col)),
                # East cliff base skirt X=-2560->-2048, Z=[5632..7168]
                ((-2560.0, y_mid, 7168.0, 0, 0, c_col), (-2048.0, y_bot, 7168.0, 0, 256, c_col), (-2048.0, y_bot, 6144.0, 256, 256, c_col)),
                ((-2560.0, y_mid, 7168.0, 0, 0, c_col), (-2048.0, y_bot, 6144.0, 256, 256, c_col), (-2560.0, y_mid, 5632.0, 384, 0, c_col)),
            ]
            new_dls_160[sh["idx"]] = _encode_dl_tris(carved + base_skirt, nrm=g_nrm)
        elif mnm.startswith("ki0"):
            tris = _parse_dl_tris(sh["dl"])
            # Duplicate bottom 4 tiles of trees (Z=[12288..16384] -> shifted +4096 south) with UV-preserving carve
            pad_south = []
            for tri in tris:
                clipped_s = _clip_axis(list(tri), 2, 12288.0, False)
                for k in range(1, len(clipped_s) - 1):
                    t_s = (clipped_s[0], clipped_s[k], clipped_s[k + 1])
                    pad_south.append(tuple((v[0], v[1], v[2] + 4096.0, v[3], v[4], v[5], v[6]) for v in t_s))
            # Fill the empty left grass strip (tX=[-2..0], tZ=[22..34]) by cloning tX=[0..2] west by 2 tiles
            pad_extra = []
            for tri in tris:
                xs = [v[0] for v in tri]
                zs = [v[2] for v in tri]
                if min(xs) >= -16448.0 and max(xs) <= -14272.0 and min(zs) >= 6080.0:
                    pad_extra.append(tuple((v[0] - 2048.0, v[1], v[2], v[3], v[4], v[5], v[6]) for v in tri))
                    if max(zs) <= 8256.0:
                        pad_extra.append(tuple((v[0] - 2048.0, v[1], v[2] + 10240.0, v[3], v[4], v[5], v[6]) for v in tri))
                        pad_extra.append(tuple((v[0] + 6144.0, v[1], v[2] + 1536.0, v[3], v[4], v[5], v[6]) for v in tri))
            # Carve exact 2048-unit tree cells with UV-preserving _carve_xz_box (no diagonal half-quads or clipped faces)
            carved = _carve_xz_box(tris, -12288.0, -2048.0, 5120.0, 8192.0)
            carved = _carve_xz_box(carved, -14336.0, -8192.0, 8192.0, 12288.0)
            # Only strip vertical X-const billboard side-panels inside the carved trail pocket (not on intact trees)
            clean = []
            for tri in carved + pad_south + pad_extra + arch160_trees.get(mnm, []):
                xs = [v[0] for v in tri]
                zs = [v[2] for v in tri]
                if max(xs) - min(xs) < 128.0 and -14208.0 <= xs[0] <= -8320.0 and min(zs) >= 8064.0 and max(zs) <= 12416.0:
                    continue
                clean.append(tri)
            new_dls_160[sh["idx"]] = _encode_dl_tris(clean)
    extra_160 = [
        (info282["mats"][sh282_kaid["mat_idx"]], sh282_kaid["hdr"], _encode_dl_tris(step_tris_160)),
        (info822["mats"][sh822_mori["mat_idx"]], sh822_mori["hdr"], _encode_dl_tris(mori_160)),
    ]
    _set_bmd(160, _rebuild_bmd_full(bmd160, new_dls_160, extra_160))


# Make Relic Passage A (z503) and Route 13 Lacunosa<->Giant Chasm (z370) Strength boulders bid
def _patch_bidirectional_strength_boulders(
    zd: bytes,
    n126: Any,
    n56: Any,
    n08: Any,
    n09: Any,
) -> None:
    from .script_editing import Line, assemble, disassemble

    # Relic Passage A (z503, s1006, init s1007): Castelia Sewers (east) <-> Driftveil/PWT (west)
    cave_floor_perm = b"\x00\x00\x03\x00\x0a\x00\x84\x00"
    _set_wall_warp_perm(n08, n09, zd, 503, 31, 46, cave_floor_perm)
    _set_wall_warp_perm(n08, n09, zd, 503, 31, 47, cave_floor_perm)
    _strip_relic_passage_ledge_visual(n08, n09, zd)

    scr_503_id, init_503_id = struct.unpack("<2H", zd[503 * 48 + 6 : 503 * 48 + 10])
    ent_503_id = struct.unpack("<H", zd[503 * 48 + 22 : 503 * 48 + 24])[0]
    sf_503 = disassemble(n56.files[scr_503_id])
    rp_idx = (max(sf_503.script_links.keys()) + 1) if sf_503.script_links else 0
    sf_503.script_links[rp_idx] = f"scr{rp_idx}"
    # Separate floor-trigger script for approaching from Castelia Sewers: in z503, the Castelia Sewers
    rp_trig_idx = rp_idx + 1
    sf_503.script_links[rp_trig_idx] = f"scr{rp_trig_idx}"
    sf_503.lines.extend([
        Line("label", [f"scr{rp_idx}"]),
        Line("command", ["WorkSetConst", 32800, 0]),
        Line("command", ["ActorGetGPos", 5, 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 0]),
        Line("command", ["VMJumpIf", 1, "lbl_el_rp_done"]),
        Line("command", ["WorkCmpConst", 32800, 25]),
        Line("command", ["VMJumpIf", 5, "lbl_el_rp_not_sunk"]),
        Line("command", ["WorkCmpConst", 32801, 47]),
        Line("command", ["VMJumpIf", 1, "lbl_el_rp_done"]),
        Line("label", ["lbl_el_rp_not_sunk"]),
        Line("command", ["PlayerGetGPos", 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 27]),
        Line("command", ["VMJumpIf", 0, "lbl_el_rp_drift_chk"]),
        Line("command", ["ActorSetGPos", 5, 27, 0, 47, 1]),  # Castelia side -> push west into (25, 47)
        Line("command", ["VMJump", "lbl_el_rp_done"]),
        Line("label", ["lbl_el_rp_drift_chk"]),
        Line("command", ["ActorGetGPos", 5, 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 27]),
        Line("command", ["VMJumpIf", 0, "lbl_el_rp_done"]),
        Line("command", ["ActorSetGPos", 5, 20, 0, 47, 1]),  # Driftveil side -> push east into (25, 47)
        Line("label", ["lbl_el_rp_done"]),
        Line("command", ["VMHalt"]),

        Line("label", [f"scr{rp_trig_idx}"]),
        Line("command", ["WorkSetConst", 32800, 0]),
        Line("command", ["ActorGetGPos", 5, 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 0]),
        Line("command", ["VMJumpIf", 1, "lbl_el_rpt_end"]),  # N5 not loaded yet -> keep var 0x4000=0
        Line("command", ["WorkSetConst", 16384, 1]),         # N5 is loaded -> mark done for this visit
        Line("command", ["WorkCmpConst", 32800, 25]),
        Line("command", ["VMJumpIf", 5, "lbl_el_rpt_not_sunk"]),
        Line("command", ["WorkCmpConst", 32801, 47]),
        Line("command", ["VMJumpIf", 1, "lbl_el_rpt_end"]),  # Already sunk in hole at (25, 47)
        Line("label", ["lbl_el_rpt_not_sunk"]),
        Line("command", ["PlayerGetGPos", 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 27]),
        Line("command", ["VMJumpIf", 0, "lbl_el_rpt_west"]),
        Line("command", ["ActorSetGPos", 5, 27, 0, 47, 1]),  # Castelia side (x=38, 11 tiles off-screen)
        Line("command", ["VMJump", "lbl_el_rpt_end"]),
        Line("label", ["lbl_el_rpt_west"]),
        Line("command", ["ActorSetGPos", 5, 20, 0, 47, 1]),  # Driftveil side (y=38, 9 tiles off-screen)
        Line("label", ["lbl_el_rpt_end"]),
        Line("command", ["VMHalt"]),
    ])
    n56.files[scr_503_id] = assemble(sf_503)
    n56.files[init_503_id] = _append_init_triggers(
        n56.files[init_503_id],
        [(3, rp_idx + 1), (4, rp_idx + 1)],
    )
    # Move N5's default spawn in a/1/2/6 to (27, 47) (Castelia side) so approaching from Castelia Sewers
    raw_503 = bytearray(n126.files[ent_503_id])
    n5_off = 8 + raw_503[4] * 20 + 5 * 36
    struct.pack_into("<2H", raw_503, n5_off + 28, 27, 47)
    raw_503_b = bytes(raw_503)
    raw_503_b = _append_trigger(raw_503_b, rp_trig_idx + 1, 16384, 0, 16, 38, 3, 1)
    n126.files[ent_503_id] = raw_503_b

    # Route 13 (z370, s740, init s741, ent 539): Lacunosa Town (west) <-> Giant Chasm (east)
    scr_370_id, init_370_id = struct.unpack("<2H", zd[370 * 48 + 6 : 370 * 48 + 10])
    ent_370_id = struct.unpack("<H", zd[370 * 48 + 22 : 370 * 48 + 24])[0]
    raw_370 = bytearray(n126.files[ent_370_id])
    f_cnt_370 = raw_370[4]
    n0_off = 8 + f_cnt_370 * 20  # NPC 0 is the Strength boulder
    struct.pack_into("<2H", raw_370, n0_off + 28, 684, 175)
    n126.files[ent_370_id] = bytes(raw_370)

    sf_370 = disassemble(n56.files[scr_370_id])
    init_idx = (max(sf_370.script_links.keys()) + 1) if sf_370.script_links else 0
    sf_370.script_links[init_idx] = f"scr{init_idx}"
    sf_370.lines.extend([
        # Init script (type 3 & type 4) for warp from Giant Chasm, save/load, or seamless zone crossing
        Line("label", [f"scr{init_idx}"]),
        Line("command", ["ActorGetGPos", 0, 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 686]),
        Line("command", ["VMJumpIf", 5, "lbl_el_r13i_not_sunk"]),
        Line("command", ["WorkCmpConst", 32801, 175]),
        Line("command", ["VMJumpIf", 1, "lbl_el_r13i_done"]),
        Line("label", ["lbl_el_r13i_not_sunk"]),
        Line("command", ["PlayerGetGPos", 32800, 32801]),
        Line("command", ["WorkCmpConst", 32800, 688]),
        Line("command", ["VMJumpIf", 0, "lbl_el_r13i_west"]),  # x < 688 -> Lacunosa / south side
        Line("command", ["WorkCmpConst", 32801, 177]),
        Line("command", ["VMJumpIf", 4, "lbl_el_r13i_west"]),  # y >= 177 -> Route 13 south side
        Line("command", ["ActorSetGPos", 0, 688, 0, 175, 1]),  # Giant Chasm side -> push west into (686, 175)
        Line("command", ["VMJump", "lbl_el_r13i_done"]),
        Line("label", ["lbl_el_r13i_west"]),
        Line("command", ["ActorSetGPos", 0, 684, 0, 175, 1]),  # Lacunosa side -> push east into (686, 175)
        Line("label", ["lbl_el_r13i_done"]),
        Line("command", ["VMHalt"]),
    ])
    n56.files[scr_370_id] = assemble(sf_370)
    n56.files[init_370_id] = _append_init_triggers(
        n56.files[init_370_id],
        [(3, init_idx + 1), (4, init_idx + 1)],
    )


def _add_breakable_rock_line(
    zd: bytes,
    n126: Any,
    n56: Any,
    n03: Any,
    zone_id: int,
    flag_id: int,
    coords: list[tuple[int, int]],
    tag: str,
) -> None:
    from .script_editing import Line, assemble, disassemble

    scr_id, _, txt_id = struct.unpack("<3H", zd[zone_id * 48 + 6 : zone_id * 48 + 12])
    ent_id = struct.unpack("<H", zd[zone_id * 48 + 22 : zone_id * 48 + 24])[0]

    msg_break = _add_msg(
        n03, txt_id,
        f"These cracked rocks look brittle![End][NextLine]You shattered them with[NextLine]{_prog('TM94 Rock Smash')}!",
    )
    msg_no = _add_msg(
        n03, txt_id,
        f"Cracked boulders block the whole[NextLine]passage.[End][NextLine]{_prog('TM94 Rock Smash')} could[NextLine]shatter them.",
    )

    scr = disassemble(n56.files[scr_id])
    new_idx = (max(scr.script_links.keys()) + 1) if scr.script_links else 0
    scr.script_links[new_idx] = f"scr{new_idx}"

    raw_ent = n126.files[ent_id]
    rock_indices: list[int] = []
    for rx, ry in coords:
        rock_indices.append(raw_ent[5])
        raw_ent = _append_npc(raw_ent, OBJ_ROCK_SMASH, flag_id, new_idx + 1, rx, ry)
    n126.files[ent_id] = raw_ent

    lbl_ok = f"lbl_{tag}_ok"
    lbl_no = f"lbl_{tag}_no"
    lbl_end = f"lbl_{tag}_end"
    scr.lines.extend([
        Line("label", [f"scr{new_idx}"]),
        Line("command", ["ActorPauseAll"]),
        Line("command", ["PlaySound", 1351]),
        Line("command", ["CheckItemBagNumber", ITEM_TM94_ROCK_SMASH, 1, 32804]),
        Line("command", ["WorkCmpConst", 32804, 1]),
        Line("command", ["VMJumpIf", 1, lbl_ok]),
        Line("command", ["WorkSetConst", 32800, 0]),
        Line("command", ["PokePartyHasMoveAny", 32800, 249]),
        Line("command", ["WorkCmpConst", 32800, 6]),
        Line("command", ["VMJumpIf", 1, lbl_no]),
        Line("label", [lbl_ok]),
        Line("command", ["MsgInfo", msg_break, 2]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgInfoClose"]),
        Line("command", ["PlaySound", 2225]),
        Line("command", ["EvCameraShake", 2, 2, 0, 4, 2, 2, 0, 4]),
        Line("command", ["FadeScreen", 3, 0, 16, 4]),
        Line("command", ["ResetScreen"]),
        Line("command", ["FlagSet", flag_id]),
        *[Line("command", ["ActorDelete", ridx]) for ridx in rock_indices],
        Line("command", ["VMSleep", 6]),
        Line("command", ["FadeScreen", 3, 16, 0, 4]),
        Line("command", ["ResetScreen"]),
        Line("command", ["VMJump", lbl_end]),
        Line("label", [lbl_no]),
        Line("command", ["MsgInfo", msg_no, 2]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgInfoClose"]),
        Line("label", [lbl_end]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),
    ])
    n56.files[scr_id] = assemble(scr)


def _gate_vanilla_blocker(
    zd: bytes,
    n126: Any,
    n56: Any,
    n03: Any,
    zone_id: int,
    npc_idx: int,
    new_flag: int,
    talk_scr_name: str,
    trig_scr_name: str | None,
    item_id: int,
    allow_text: str,
    deny_text: str,
    tag: str,
    extra_unlock_flags: tuple[int, ...] = (),
) -> None:
    from .script_editing import Line, assemble, disassemble

    scr_id, _, txt_id = struct.unpack("<3H", zd[zone_id * 48 + 6 : zone_id * 48 + 12])
    ent_id = struct.unpack("<H", zd[zone_id * 48 + 22 : zone_id * 48 + 24])[0]

    msg_allow = _add_msg(n03, txt_id, allow_text)
    msg_deny = _add_msg(n03, txt_id, deny_text)

    n126.files[ent_id] = _set_npc_flag(n126.files[ent_id], npc_idx, new_flag)
    if trig_scr_name:
        trig_var = _blocker_trig_var(new_flag)
        n126.files[ent_id] = _set_trig_var(n126.files[ent_id], int(trig_scr_name[3:]) + 1, trig_var, 0)
    else:
        trig_var = None

    scr = disassemble(n56.files[scr_id])
    lbl_deny = f"lbl_{tag}_deny"
    lbl_end = f"lbl_{tag}_end"

    _ent_raw = n126.files[ent_id]
    _off_n = 8 + _ent_raw[4] * 20 + npc_idx * 36
    _default_dir = struct.unpack_from("<H", _ent_raw, _off_n + 12)[0] if _off_n + 14 <= len(_ent_raw) else 1
    _dir_look_cmd = {0: "LookUp", 1: "LookDown", 2: "LookLeft", 3: "LookRight"}.get(_default_dir, "LookDown")
    act_reset_dir = f"act_{tag}_reset_dir"
    reset_dir_cmds: list[Line] = [
        Line("command", ["ActorCmdExec", npc_idx, act_reset_dir]),
        Line("command", ["ActorCmdWait"]),
    ]
    reset_dir_acts: list[Line] = [
        Line("label", [act_reset_dir]),
        Line("action", [_dir_look_cmd, 1]),
        Line("action", ["EndAction", 0]),
    ]

    unlock_cmds: list[Line] = [
        Line("command", ["MsgActorEx", 1024, msg_allow, npc_idx, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["FadeScreen", 3, 0, 16, 4]),
        Line("command", ["ResetScreen"]),
        Line("command", ["PlaySound", 1350]),
        Line("command", ["FlagSet", new_flag]),
        *[Line("command", ["FlagSet", fl]) for fl in extra_unlock_flags],
        Line("command", ["ActorDelete", npc_idx]),
    ]
    if trig_var is not None:
        unlock_cmds.append(Line("command", ["WorkSetConst", trig_var, 1]))
    unlock_cmds.extend([
        Line("command", ["VMSleep", 8]),
        Line("command", ["FadeScreen", 3, 16, 0, 4]),
        Line("command", ["ResetScreen"]),
    ])

    _replace_scr_block(scr, talk_scr_name, [
        Line("label", [talk_scr_name]),
        Line("command", ["ActorPauseAll"]),
        Line("command", ["PlaySound", 1351]),
        Line("command", ["ActorSetEyeToEye"]),
        Line("command", ["CheckItemBagNumber", item_id, 1, 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, lbl_deny]),
        *unlock_cmds,
        Line("command", ["VMJump", lbl_end]),
        Line("label", [lbl_deny]),
        Line("command", ["MsgActorEx", 1024, msg_deny, npc_idx, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        *reset_dir_cmds,
        Line("label", [lbl_end]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),
        *reset_dir_acts,
    ])

    if trig_scr_name is not None:
        lbl_t_not_done = f"lbl_{tag}_t_active"
        lbl_t_deny = f"lbl_{tag}_t_deny"
        lbl_t_end = f"lbl_{tag}_t_end"
        face_cmds, face_acts = _build_face_and_excl(npc_idx, f"{tag}_t")
        push_cmds, push_acts = _build_dynamic_push(f"{tag}_t", npc_idx)

        trig_lines: list[Line] = [
            Line("label", [trig_scr_name]),
            Line("command", ["StackPushFlag", new_flag]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, lbl_t_not_done]),
        ]
        if trig_var is not None:
            trig_lines.append(Line("command", ["WorkSetConst", trig_var, 1]))
        trig_lines.extend([
            Line("command", ["VMHalt"]),
            Line("label", [lbl_t_not_done]),
            Line("command", ["ActorPauseAll"]),
            *face_cmds,
            Line("command", ["CheckItemBagNumber", item_id, 1, 32804]),
            Line("command", ["StackPush", 32804]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, lbl_t_deny]),
            *unlock_cmds,
            Line("command", ["VMJump", lbl_t_end]),
            Line("label", [lbl_t_deny]),
            Line("command", ["MsgActorEx", 1024, msg_deny, npc_idx, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            *push_cmds,
            *reset_dir_cmds,
            Line("label", [lbl_t_end]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
            *face_acts,
            *push_acts,
        ])
        _replace_scr_block(scr, trig_scr_name, trig_lines)

    n56.files[scr_id] = assemble(scr)


def _add_bidirectional_blocker(
    zd: bytes,
    n126: Any,
    n56: Any,
    n03: Any,
    zone_id: int,
    obj_code: int,
    npc_x: int,
    npc_y: int,
    npc_dir: int,
    trig_x: int,
    trig_y: int,
    trig_w: int,
    trig_h: int,
    flag_id: int,
    item_id: int,
    allow_text: str,
    deny_text: str,
    tag: str,
    extra_unlock_flags: tuple[int, ...] = (),
    stay_after_unlock: bool = False,
    after_text: str | None = None,
    add_trigger: bool = True,
) -> None:
    from .script_editing import Line, assemble, disassemble

    scr_id, _, txt_id = struct.unpack("<3H", zd[zone_id * 48 + 6 : zone_id * 48 + 12])
    ent_id = struct.unpack("<H", zd[zone_id * 48 + 22 : zone_id * 48 + 24])[0]

    msg_allow = _add_msg(n03, txt_id, allow_text)
    msg_deny = _add_msg(n03, txt_id, deny_text)
    msg_after = _add_msg(n03, txt_id, after_text) if (stay_after_unlock and after_text) else msg_allow

    scr = disassemble(n56.files[scr_id])
    talk_idx = (max(scr.script_links.keys()) + 1) if scr.script_links else 0
    trig_idx = talk_idx + 1
    talk_lbl = f"scr{talk_idx}"
    trig_lbl = f"scr{trig_idx}"
    scr.script_links[talk_idx] = talk_lbl
    if add_trigger:
        scr.script_links[trig_idx] = trig_lbl

    raw_ent = n126.files[ent_id]
    npc_idx = raw_ent[5]
    trig_var = _blocker_trig_var(flag_id)
    npc_spawn_flag = 0 if stay_after_unlock else flag_id
    raw_ent = _append_npc(raw_ent, obj_code, npc_spawn_flag, talk_idx + 1, npc_x, npc_y, dir_val=npc_dir)
    if add_trigger:
        raw_ent = _append_trigger(raw_ent, trig_idx + 1, trig_var, 0, trig_x, trig_y, trig_w, trig_h)
    n126.files[ent_id] = raw_ent

    act_happy = f"act_{tag}_happy"
    face_cmds, face_acts = _build_face_and_excl(npc_idx, f"{tag}_t")
    push_cmds, push_acts = _build_dynamic_push(f"{tag}_t", npc_idx)

    act_reset_dir = f"act_{tag}_reset_dir"
    _dir_look_cmd = {0: "LookUp", 1: "LookDown", 2: "LookLeft", 3: "LookRight"}.get(npc_dir, "LookDown")
    reset_dir_cmds: list[Line] = [
        Line("command", ["ActorCmdExec", npc_idx, act_reset_dir]),
        Line("command", ["ActorCmdWait"]),
    ]
    reset_dir_acts: list[Line] = [
        Line("label", [act_reset_dir]),
        Line("action", [_dir_look_cmd, 1]),
        Line("action", ["EndAction", 0]),
    ]

    if stay_after_unlock:
        unlock_cmds: list[Line] = [
            Line("command", ["MsgActorEx", 1024, msg_allow, npc_idx, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["FlagSet", flag_id]),
            *[Line("command", ["FlagSet", fl]) for fl in extra_unlock_flags],
            Line("command", ["WorkSetConst", trig_var, 1]),
            *reset_dir_cmds,
        ]
    else:
        unlock_cmds = [
            Line("command", ["MsgActorEx", 1024, msg_allow, npc_idx, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["FadeScreen", 3, 0, 16, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["FlagSet", flag_id]),
            *[Line("command", ["FlagSet", fl]) for fl in extra_unlock_flags],
            Line("command", ["WorkSetConst", trig_var, 1]),
            Line("command", ["ActorDelete", npc_idx]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["FadeScreen", 3, 16, 0, 4]),
            Line("command", ["ResetScreen"]),
        ]

    already_check_cmds: list[Line] = (
        [
            Line("command", ["StackPushFlag", flag_id]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 1, f"lbl_{tag}_after"]),
        ]
        if stay_after_unlock
        else []
    )
    already_block_cmds: list[Line] = (
        [
            Line("label", [f"lbl_{tag}_after"]),
            Line("command", ["MsgActorEx", 1024, msg_after, npc_idx, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            *reset_dir_cmds,
        ]
        if stay_after_unlock
        else []
    )

    scr.lines.extend([
        # Talk script (no Exclamation1 when directly spoken to)
        Line("label", [talk_lbl]),
        Line("command", ["ActorPauseAll"]),
        Line("command", ["PlaySound", 1351]),
        Line("command", ["ActorSetEyeToEye"]),
        *already_check_cmds,
        Line("command", ["CheckItemBagNumber", item_id, 1, 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, f"lbl_{tag}_deny"]),
        *unlock_cmds,
        Line("command", ["VMJump", f"lbl_{tag}_end"]),
        Line("label", [f"lbl_{tag}_deny"]),
        Line("command", ["MsgActorEx", 1024, msg_deny, npc_idx, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        *reset_dir_cmds,
        Line("command", ["VMJump", f"lbl_{tag}_end"]),
        *already_block_cmds,
        Line("label", [f"lbl_{tag}_end"]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),

        # Trigger script (wall-to-wall, bidirectional; shows when trying to walk past)
        Line("label", [trig_lbl]),
        Line("command", ["StackPushFlag", flag_id]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, f"lbl_{tag}_t_active"]),
        Line("command", ["WorkSetConst", trig_var, 1]),
        Line("command", ["VMHalt"]),
        Line("label", [f"lbl_{tag}_t_active"]),
        Line("command", ["ActorPauseAll"]),
        *face_cmds,
        Line("command", ["CheckItemBagNumber", item_id, 1, 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, f"lbl_{tag}_t_deny"]),
        *unlock_cmds,
        Line("command", ["VMJump", f"lbl_{tag}_t_end"]),
        Line("label", [f"lbl_{tag}_t_deny"]),
        Line("command", ["MsgActorEx", 1024, msg_deny, npc_idx, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        *push_cmds,
        *reset_dir_cmds,
        Line("label", [f"lbl_{tag}_t_end"]),
        Line("command", ["RTFinishSubEvents"]),
        Line("command", ["ActorUnlockAll"]),
        Line("command", ["VMHalt"]),

        *face_acts,
        *push_acts,
        *reset_dir_acts,
    ])
    n56.files[scr_id] = assemble(scr)


# Register custom cracked ochre/terracotta Rock Smash boulder sprite at custom objCode 0x200B
def register_rock_smash_sprite(rom: Any) -> None:
    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import NARC
        except (ImportError, ValueError):
            from nds_compat import NARC
    a047_data = rom.getFileByName("a/0/4/7")
    a048_data = rom.getFileByName("a/0/4/8")
    if a047_data is None or a048_data is None:
        return
    a047 = NARC(a047_data)
    a048 = NARC(a048_data)
    if len(a047.files) == 0 or len(a048.files) <= 184:
        return
    tbl = bytearray(a047.files[0])
    n_rec = struct.unpack_from("<I", tbl, 0)[0]
    rec_206_off = 4 + 206 * 28
    target_idx = (OBJ_ROCK_SMASH - 0x2000) + 0x3E5  # 1008
    slot_off = 4 + target_idx * 28
    if len(tbl) < rec_206_off + 28:
        return
    if len(tbl) >= slot_off + 28 and struct.unpack_from("<H", tbl, slot_off)[0] == OBJ_ROCK_SMASH and struct.unpack_from("<H", tbl, slot_off + 16)[0] >= 185:
        return

    def _rs_bgr555(r: int, g: int, b: int) -> int:
        return ((r >> 3) & 31) | (((g >> 3) & 31) << 5) | (((b >> 3) & 31) << 10)

    rock_pal = {
        1: _rs_bgr555(224, 176, 112),  # bright ochre highlight
        2: _rs_bgr555(184, 128,  72),  # warm sandstone mid
        3: _rs_bgr555(128,  80,  44),  # dark terracotta
        4: _rs_bgr555( 80,  48,  28),  # deep crack / shadow
        5: _rs_bgr555( 40,  24,  16),  # outline / deepest crack
    }
    rock_rows = (
        "................................",
        "...............333..............",
        ".............331123.............",
        "............31112223............",
        "...........3122112433...........",
        "...........3112444113...........",
        "..........311124121125..........",
        "..........321142222435..........",
        ".........52144332343335.........",
        ".........52224223433235.........",
        ".........53234222432325.........",
        ".........52342223343235.........",
        "..........535433334535..........",
        "...........5554334555...........",
        ".............555555.............",
        "................................",
    )
    btx = bytearray(a048.files[184])
    if btx[:4] == b"BTX0" and len(btx) >= 0x2C4:
        tex_off = struct.unpack_from("<I", btx, 0x10)[0]
        px_off = tex_off + struct.unpack_from("<I", btx, tex_off + 0x14)[0]
        pal_off = tex_off + struct.unpack_from("<I", btx, tex_off + 0x38)[0]
        for c_idx, bgr in rock_pal.items():
            struct.pack_into("<H", btx, pal_off + c_idx * 2, bgr)
        btx[px_off : px_off + 512] = bytes(512)
        for dy, row in enumerate(rock_rows):
            y = 16 + dy
            for x, ch in enumerate(row):
                val = 0 if ch == "." else int(ch, 16)
                boff = px_off + (y * 32 + x) // 2
                if x & 1:
                    btx[boff] = (btx[boff] & 0x0F) | (val << 4)
                else:
                    btx[boff] = (btx[boff] & 0xF0) | val
    new_res_id = len(a048.files)
    a048.files.append(bytes(btx))
    rec = bytearray(tbl[rec_206_off : rec_206_off + 28])
    struct.pack_into("<H", rec, 0, OBJ_ROCK_SMASH)
    struct.pack_into("<H", rec, 16, new_res_id)
    need_len = slot_off + 28
    if len(tbl) < need_len:
        tbl.extend(b"\x00" * (need_len - len(tbl)))
    if target_idx + 1 > n_rec:
        struct.pack_into("<I", tbl, 0, target_idx + 1)
    tbl[slot_off : slot_off + 28] = rec
    a047.files[0] = bytes(tbl)
    rom.setFileByName("a/0/4/7", a047.save())
    rom.setFileByName("a/0/4/8", a048.save())


# Apply bidirectional non-linear Unova roadblocks, key-item/HM/season gates, and 3 cave links
def apply_extra_logic(rom: "NintendoDSRom", is_white2: bool, options: dict[str, Any]) -> None:
    _el_raw = options.get("extra_logic", 0)
    if isinstance(_el_raw, bool):
        extra_tier = 3 if _el_raw else 0
    elif isinstance(_el_raw, int):
        extra_tier = max(0, min(3, _el_raw))
    else:
        _s = str(_el_raw).strip().lower()
        extra_tier = (
            3 if _s in ("all", "full", "true", "on", "3")
            else (2 if _s in ("post_game_included", "post_game", "postgame", "2")
                  else (1 if _s in ("main_path", "main", "1") else 0))
        )
    if extra_tier <= 0:
        return
    has_main = (extra_tier & 1) != 0
    has_postgame = (extra_tier & 2) != 0
    has_caves = extra_tier >= 3

    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        from nds_compat import NARC

    from .script_editing import Line, assemble, disassemble

    zd = NARC(rom.getFileByName("a/0/1/2")).files[0]
    n126 = NARC(rom.getFileByName("a/1/2/6"))
    n56 = NARC(rom.getFileByName("a/0/5/6"))
    n03 = NARC(rom.getFileByName("a/0/0/3"))
    n08 = NARC(rom.getFileByName("a/0/0/8"))
    n09 = NARC(rom.getFileByName("a/0/0/9"))
    n010 = NARC(rom.getFileByName("a/0/1/0"))
    n225 = NARC(rom.getFileByName("a/2/2/5"))
    n174 = NARC(rom.getFileByName("a/1/7/4"))

    if has_postgame:
        # Skyarrow Bridge Gate (zone 252, N/S corridor) -> Journal
        _gate_vanilla_blocker(
            zd, n126, n56, n03,
            zone_id=252, npc_idx=1, new_flag=FLAG_SKYARROW_GATE,
            talk_scr_name="scr3", trig_scr_name="scr4",
            item_id=ITEM_JOURNAL,
            allow_text=(
                f"Oh, our inspection {_prog('Journal')} from[NextLine]"
                "last time! That saves us hours![End][NextLine]"
                "Skyarrow Bridge is strong enough--[NextLine]"
                "go right ahead!"
            ),
            deny_text=(
                "We're inspecting the Skyarrow Bridge[NextLine]"
                "to make sure it's strong enough.[End][NextLine]"
                "This is the first inspection in a few[NextLine]"
                "years, so it may take a while.[End][NextLine]"
                "If only we had the inspection[NextLine]"
                f"{_prog('Journal')} from last time!"
            ),
            tag="el_skyarrow",
            extra_unlock_flags=(809,),
        )
        _add_bidirectional_blocker(
            zd, n126, n56, n03,
            zone_id=251, obj_code=67,
            npc_x=13, npc_y=2, npc_dir=1,
            trig_x=12, trig_y=2, trig_w=3, trig_h=1,
            flag_id=FLAG_SKYARROW_GATE,
            item_id=ITEM_JOURNAL,
            allow_text=(
                f"Oh, our inspection {_prog('Journal')} from[NextLine]"
                "last time! That saves us hours![End][NextLine]"
                "Skyarrow Bridge is strong enough--[NextLine]"
                "go right ahead!"
            ),
            deny_text=(
                "We're inspecting the Skyarrow Bridge[NextLine]"
                "to make sure it's strong enough.[End][NextLine]"
                "This is the first inspection in a few[NextLine]"
                "years, so it may take a while.[End][NextLine]"
                "If only we had the inspection[NextLine]"
                f"{_prog('Journal')} from last time!"
            ),
            tag="el_skyarrow_pw",
            extra_unlock_flags=(809,),
        )

        # Driftveil <-> Clay Tunnel (zone 96, E/W corridor) -> Explorer Kit
        _gate_vanilla_blocker(
            zd, n126, n56, n03,
            zone_id=96, npc_idx=20, new_flag=FLAG_CLAY_TUNNEL_GATE,
            talk_scr_name="scr27", trig_scr_name="scr29",
            item_id=ITEM_EXPLORER_KIT,
            allow_text=(
                f"Whoa, an {_prog('Explorer Kit')}! That makes[NextLine]"
                "digging way easier![End][NextLine]"
                "The shortcut through Clay Tunnel[NextLine]"
                "is open--go right ahead!"
            ),
            deny_text=(
                "Construction on a shortcut[NextLine]"
                "to Twist Mountain has started.[End][NextLine]"
                "But it's going to take a while[NextLine]"
                "'cause digging's difficult.[End][NextLine]"
                "...Well, unless you've got an[NextLine]"
                f"{_prog('Explorer Kit')} to dig yourself!"
            ),
            tag="el_clay",
            extra_unlock_flags=(718,),
        )
        # Also gate the Clay Tunnel (z506) exit to Driftveil (W0 at (16, 60)) so exiting from inside Clay Tunnel
        # without the Explorer Kit cannot enter z96 and activate Driftveil City's Fly point early
        _add_bidirectional_blocker(
            zd, n126, n56, n03,
            zone_id=506, obj_code=155,
            npc_x=16, npc_y=59, npc_dir=0,
            trig_x=13, trig_y=59, trig_w=7, trig_h=1,
            flag_id=FLAG_CLAY_TUNNEL_GATE, item_id=ITEM_EXPLORER_KIT,
            allow_text=(
                f"Whoa, an {_prog('Explorer Kit')}! That makes[NextLine]"
                "digging way easier![End][NextLine]"
                "The exit out to Driftveil City[NextLine]"
                "is open--go right ahead!"
            ),
            deny_text=(
                "We're still clearing the exit out[NextLine]"
                "to Driftveil City.[End][NextLine]"
                "But it's going to take a while[NextLine]"
                "'cause digging's difficult.[End][NextLine]"
                "...Well, unless you've got an[NextLine]"
                f"{_prog('Explorer Kit')} to dig yourself!"
            ),
            tag="el_clay_in",
            extra_unlock_flags=(718,),
            add_trigger=False,
        )

    if has_main:
        # Driftveil <-> PWT Gate (zone 106, N/S corridor) -> Member Card
        # Adapts facing & dialogue to the player's entry side (North/Driftveil vs South/PWT)
        ent_106_id = struct.unpack("<H", zd[106 * 48 + 22 : 106 * 48 + 24])[0]
        scr_106_id, _, txt_106_id = struct.unpack("<3H", zd[106 * 48 + 6 : 106 * 48 + 12])
        n126.files[ent_106_id] = _set_npc_flag(n126.files[ent_106_id], 0, FLAG_PWT_GATE)
        pwt_trig_var = _blocker_trig_var(FLAG_PWT_GATE)
        n126.files[ent_106_id] = _set_trig_var(n126.files[ent_106_id], 2, pwt_trig_var, 0)
        msg_pwt_allow_n = _add_msg(
            n03, txt_106_id,
            f"Oh, a {_prog('Member Card')}![End][NextLine]"
            "Right this way to the Pokémon[NextLine]"
            "World Tournament!",
        )
        msg_pwt_deny_n = _add_msg(
            n03, txt_106_id,
            "I'm very sorry.[End][NextLine]"
            "The Pokémon World Tournament[NextLine]"
            "will commence shortly,[Scroll][NextLine]"
            "but we're still preparing the area.[End][NextLine]"
            f"Oh, you don't have a {_prog('Member Card')}[NextLine]"
            "yet? Then you'll have to wait!",
        )
        msg_pwt_allow_s = _add_msg(
            n03, txt_106_id,
            f"Oh, a {_prog('Member Card')}![End][NextLine]"
            "Right this way up to[NextLine]"
            "Driftveil City!",
        )
        msg_pwt_deny_s = _add_msg(
            n03, txt_106_id,
            "I'm very sorry.[End][NextLine]"
            "Passage up to Driftveil City is[NextLine]"
            "restricted while we prepare[Scroll][NextLine]"
            "for the tournament.[End][NextLine]"
            f"Oh, you don't have a {_prog('Member Card')}[NextLine]"
            "yet? Then you'll have to wait!",
        )
        sf_106 = disassemble(n56.files[scr_106_id])
        pwt_init_idx = (max(sf_106.script_links.keys()) + 1) if sf_106.script_links else 0
        sf_106.script_links[pwt_init_idx] = f"scr{pwt_init_idx}"
        pwt_face_cmds, pwt_face_acts = _build_face_and_excl(0, "el_pwt_t")
        pwt_push_cmds, pwt_push_acts = _build_dynamic_push("el_pwt_t", 0)

        def _pwt_unlock_block(pfx: str) -> list[Line]:
            return [
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["WorkCmpConst", 32802, 8]),
                Line("command", ["VMJumpIf", 2, f"lbl_el_pwt_{pfx}_allow_s"]),
                Line("command", ["MsgActorEx", 1024, msg_pwt_allow_n, 0, 0, 0]),
                Line("command", ["VMJump", f"lbl_el_pwt_{pfx}_allow_go"]),
                Line("label", [f"lbl_el_pwt_{pfx}_allow_s"]),
                Line("command", ["MsgActorEx", 1024, msg_pwt_allow_s, 0, 0, 0]),
                Line("label", [f"lbl_el_pwt_{pfx}_allow_go"]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["PlaySound", 1350]),
                Line("command", ["FlagSet", FLAG_PWT_GATE]),
                Line("command", ["FlagSet", 708]),
                Line("command", ["ActorDelete", 0]),
                Line("command", ["WorkSetConst", pwt_trig_var, 1]),
                Line("command", ["VMSleep", 8]),
                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                Line("command", ["ResetScreen"]),
            ]

        def _pwt_reset_dir(pfx: str) -> list[Line]:
            return [
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["WorkCmpConst", 32802, 8]),
                Line("command", ["VMJumpIf", 2, f"lbl_el_pwt_{pfx}_rd_s"]),
                Line("command", ["ActorCmdExec", 0, "act_el_pwt_look_u"]),
                Line("command", ["VMJump", f"lbl_el_pwt_{pfx}_rd_w"]),
                Line("label", [f"lbl_el_pwt_{pfx}_rd_s"]),
                Line("command", ["ActorCmdExec", 0, "act_el_pwt_look_d"]),
                Line("label", [f"lbl_el_pwt_{pfx}_rd_w"]),
                Line("command", ["ActorCmdWait"]),
            ]

        _replace_scr_block(sf_106, "scr0", [
            Line("label", ["scr0"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["CheckItemBagNumber", ITEM_MEMBER_CARD, 1, 32804]),
            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_el_pwt_deny"]),
            *_pwt_unlock_block("talk"),
            Line("command", ["VMJump", "lbl_el_pwt_end"]),
            Line("label", ["lbl_el_pwt_deny"]),
            Line("command", ["PlayerGetGPos", 32801, 32802]),
            Line("command", ["WorkCmpConst", 32802, 8]),
            Line("command", ["VMJumpIf", 2, "lbl_el_pwt_deny_s"]),
            Line("command", ["MsgActorEx", 1024, msg_pwt_deny_n, 0, 0, 0]),
            Line("command", ["VMJump", "lbl_el_pwt_deny_w"]),
            Line("label", ["lbl_el_pwt_deny_s"]),
            Line("command", ["MsgActorEx", 1024, msg_pwt_deny_s, 0, 0, 0]),
            Line("label", ["lbl_el_pwt_deny_w"]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            *_pwt_reset_dir("talk"),
            Line("label", ["lbl_el_pwt_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])
        _replace_scr_block(sf_106, "scr1", [
            Line("label", ["scr1"]),
            Line("command", ["StackPushFlag", FLAG_PWT_GATE]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_el_pwt_t_active"]),
            Line("command", ["WorkSetConst", pwt_trig_var, 1]),
            Line("command", ["VMHalt"]),
            Line("label", ["lbl_el_pwt_t_active"]),
            Line("command", ["ActorPauseAll"]),
            *pwt_face_cmds,
            Line("command", ["CheckItemBagNumber", ITEM_MEMBER_CARD, 1, 32804]),
            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_el_pwt_t_deny"]),
            *_pwt_unlock_block("trig"),
            Line("command", ["VMJump", "lbl_el_pwt_t_end"]),
            Line("label", ["lbl_el_pwt_t_deny"]),
            Line("command", ["PlayerGetDir", 32800]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_el_pwt_t_deny_s"]),
            Line("command", ["MsgActorEx", 1024, msg_pwt_deny_n, 0, 0, 0]),
            Line("command", ["VMJump", "lbl_el_pwt_t_deny_w"]),
            Line("label", ["lbl_el_pwt_t_deny_s"]),
            Line("command", ["MsgActorEx", 1024, msg_pwt_deny_s, 0, 0, 0]),
            Line("label", ["lbl_el_pwt_t_deny_w"]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            *pwt_push_cmds,
            *_pwt_reset_dir("trig"),
            Line("label", ["lbl_el_pwt_t_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
            *pwt_face_acts,
            *pwt_push_acts,
        ])
        sf_106.lines.extend([
            # Init tt=4 (ON_LOAD): face South if entered from PWT (y > 8), else North
            Line("label", [f"scr{pwt_init_idx}"]),
            Line("command", ["StackPushFlag", FLAG_PWT_GATE]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 1, "lbl_el_pwt_init_done"]),
            Line("command", ["PlayerGetGPos", 32801, 32802]),
            Line("command", ["WorkCmpConst", 32802, 8]),
            Line("command", ["VMJumpIf", 2, "lbl_el_pwt_init_s"]),
            Line("command", ["ActorSetGPos", 0, 5, 0, 8, 0]),
            Line("command", ["VMHalt"]),
            Line("label", ["lbl_el_pwt_init_s"]),
            Line("command", ["ActorSetGPos", 0, 5, 0, 8, 1]),
            Line("label", ["lbl_el_pwt_init_done"]),
            Line("command", ["VMHalt"]),
            Line("label", ["act_el_pwt_look_u"]),
            Line("action", ["LookUp", 1]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_pwt_look_d"]),
            Line("action", ["LookDown", 1]),
            Line("action", ["EndAction", 0]),
        ])
        n56.files[scr_106_id] = assemble(sf_106)
        n56.files[scr_106_id + 1] = (4).to_bytes(2, "little") + (pwt_init_idx + 1).to_bytes(4, "little") + b"\x00\x00"

    if has_postgame:
        # Tubeline Bridge (Rule Book) - both Route 9 Gate (z349) and Route 8 Gate (z347), sharing FLAG_TUBELINE
        tubeline_allow = (
            f"What?! A {_prog('Rule Book')}?! Let me see...[End][NextLine]"
            "Section 4... Fine, 4,935 people[NextLine]"
            "can cross. Go right ahead!"
        )
        tubeline_deny = (
            "Halt![End][NextLine]"
            "The Tubeline Bridge is currently[NextLine]"
            "undergoing a test to see how[Scroll][NextLine]"
            "many people it can hold![End][NextLine]"
            "That's right! I can't let any[NextLine]"
            "more people in right now![End][NextLine]"
            f"...Unless you have a {_prog('Rule Book')}[NextLine]"
            "saying I have to!"
        )
        # Route 9 Gate (z349, s698): re-wire init scr0 + N2 + T0 (3,7) 1x3
        scr_698_id, _, _ = struct.unpack("<3H", zd[349 * 48 + 6 : 349 * 48 + 12])
        sf_698 = disassemble(n56.files[scr_698_id])
        _replace_scr_block(sf_698, "scr0", [
            Line("label", ["scr0"]),
            Line("command", ["StackPushFlag", FLAG_TUBELINE_GATE]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_698_init_done"]),
            Line("command", ["ActorSetGPos", 2, 3, 0, 8, 3]),
            Line("label", ["lbl_698_init_done"]),
            Line("command", ["VMHalt"]),
        ])
        n56.files[scr_698_id] = assemble(sf_698)
        _gate_vanilla_blocker(
            zd, n126, n56, n03,
            zone_id=349, npc_idx=2, new_flag=FLAG_TUBELINE_GATE,
            talk_scr_name="scr3", trig_scr_name="scr4",
            item_id=ITEM_RULE_BOOK,
            allow_text=tubeline_allow,
            deny_text=tubeline_deny,
            tag="el_tubeline_east",
        )
        # Route 8 Gate (z347, s694): add matching Guard + 1x3 trigger at (12, 7..9)
        _add_bidirectional_blocker(
            zd, n126, n56, n03,
            zone_id=347, obj_code=20,
            npc_x=12, npc_y=8, npc_dir=2,
            trig_x=12, trig_y=7, trig_w=1, trig_h=3,
            flag_id=FLAG_TUBELINE_GATE, item_id=ITEM_RULE_BOOK,
            allow_text=tubeline_allow,
            deny_text=tubeline_deny,
            tag="el_tubeline_west",
        )

        # Route 14 <-> Black City / White Forest Dancing Men (zone 375) -> GB Sounds
        # Depart in a single-file conga line through the opposite doorway from the player
        dancer_indices = (1, 3, 4, 5, 6, 7, 8)
        ent_375_id = struct.unpack("<H", zd[375 * 48 + 22 : 375 * 48 + 24])[0]
        ent_375 = n126.files[ent_375_id]
        for di in dancer_indices:
            ent_375 = _set_npc_flag(ent_375, di, FLAG_R14_DANCERS)
        n126.files[ent_375_id] = ent_375
        scr_750_id, _, txt_750_id = struct.unpack("<3H", zd[375 * 48 + 6 : 375 * 48 + 12])
        msg_dancers_ok = _add_msg(
            n03, txt_750_id,
            f"Ah! {_prog('GB Sounds')}![NextLine]Let's go and dance elsewhere!",
        )
        msg_dancers_no = _add_msg(
            n03, txt_750_id,
            "Today, we're dancing for no reason. ♪[NextLine]"
            "Someday, we'll disappear for no reason.[End][NextLine]"
            "...Although, if someone was to give[NextLine]"
            f"us {_prog('GB Sounds')} to dance to,[Scroll][NextLine]"
            "we would disappear for good reason.",
        )
        scr_750 = disassemble(n56.files[scr_750_id])
        _replace_scr_block(scr_750, "scr3", [
            Line("label", ["scr3"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["CheckItemBagNumber", ITEM_GB_SOUNDS, 1, 32804]),
            Line("command", ["StackPush", 32804]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_el_dancers_no"]),
            *[Line("command", ["ActorCmdExec", di, "act_el_dancer_jump"]) for di in dancer_indices],
            Line("command", ["ActorCmdWait"]),
            Line("command", ["MsgActor", 1024, msg_dancers_ok, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["PlayerGetGPos", 32801, 32802]),
            Line("command", ["WorkCmpConst", 32802, 5]),
            Line("command", ["VMJumpIf", 2, "lbl_el_dancers_go_north"]),  # player y > 5 (south) -> depart north
            # Player is north (y <= 4) -> single-file conga line south out W0 (5, 14)
            Line("command", ["ActorCmdExec", 5, "act_el_ds_5"]),
            Line("command", ["ActorCmdExec", 4, "act_el_ds_4"]),
            Line("command", ["ActorCmdExec", 3, "act_el_ds_3"]),
            Line("command", ["ActorCmdExec", 1, "act_el_ds_1"]),
            Line("command", ["ActorCmdExec", 6, "act_el_ds_6"]),
            Line("command", ["ActorCmdExec", 7, "act_el_ds_7"]),
            Line("command", ["ActorCmdExec", 8, "act_el_ds_8"]),
            Line("command", ["VMSleep", 72]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 5]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 4]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 3]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 1]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 6]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 7]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 8]),
            Line("command", ["FlagSet", FLAG_R14_DANCERS]),
            Line("command", ["VMJump", "lbl_el_dancers_end"]),
            # Player is south (y >= 6) -> single-file conga line north out W1 (5, 1)
            Line("label", ["lbl_el_dancers_go_north"]),
            Line("command", ["ActorCmdExec", 5, "act_el_dn_5"]),
            Line("command", ["ActorCmdExec", 4, "act_el_dn_4"]),
            Line("command", ["ActorCmdExec", 3, "act_el_dn_3"]),
            Line("command", ["ActorCmdExec", 1, "act_el_dn_1"]),
            Line("command", ["ActorCmdExec", 6, "act_el_dn_6"]),
            Line("command", ["ActorCmdExec", 7, "act_el_dn_7"]),
            Line("command", ["ActorCmdExec", 8, "act_el_dn_8"]),
            Line("command", ["VMSleep", 32]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 5]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 4]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 3]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 1]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 6]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 7]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 8]),
            Line("command", ["FlagSet", FLAG_R14_DANCERS]),
            Line("command", ["VMJump", "lbl_el_dancers_end"]),
            Line("label", ["lbl_el_dancers_no"]),
            Line("command", ["MsgActor", 1024, msg_dancers_no, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("label", ["lbl_el_dancers_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
            Line("label", ["act_el_dancer_jump"]),
            Line("action", ["StayJumpS8F", 2]),
            Line("action", ["EndAction", 0]),
            # Southbound conga actions (out W0 at x=5, y=14)
            Line("label", ["act_el_ds_5"]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_ds_4"]),
            Line("action", ["WalkE8F", 1]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_ds_3"]),
            Line("action", ["WalkE8F", 2]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_ds_1"]),
            Line("action", ["WalkE8F", 3]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_ds_6"]),
            Line("action", ["StayJumpS8F", 3]),
            Line("action", ["WalkW8F", 1]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_ds_7"]),
            Line("action", ["StayJumpS8F", 3]),
            Line("action", ["WalkW8F", 2]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_ds_8"]),
            Line("action", ["StayJumpS8F", 3]),
            Line("action", ["WalkW8F", 3]),
            Line("action", ["WalkS8F", 9]),
            Line("action", ["EndAction", 0]),
            # Northbound conga actions (out W1 at x=5, y=1)
            Line("label", ["act_el_dn_5"]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_dn_4"]),
            Line("action", ["WalkE8F", 1]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_dn_3"]),
            Line("action", ["WalkE8F", 2]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_dn_1"]),
            Line("action", ["WalkE8F", 3]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_dn_6"]),
            Line("action", ["StayJumpN8F", 3]),
            Line("action", ["WalkW8F", 1]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_dn_7"]),
            Line("action", ["StayJumpN8F", 3]),
            Line("action", ["WalkW8F", 2]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_el_dn_8"]),
            Line("action", ["StayJumpN8F", 3]),
            Line("action", ["WalkW8F", 3]),
            Line("action", ["WalkN8F", 4]),
            Line("action", ["EndAction", 0]),
        ])
        n56.files[scr_750_id] = assemble(scr_750)

        # Marvelous Bridge both sides (West: z384 s768 N2; East: z380 s760 N3) -> Machine Part (shared flag)
        mb_ok_text = (
            f"Oh, a {_prog('Machine Part')}! Let's try[NextLine]"
            "putting that in the elevator...[End][NextLine]"
            "It's working! Go right ahead!"
        )
        mb_no_text = (
            "What? Oh no![NextLine]"
            "Is the elevator broken?[End][NextLine]"
            f"Maybe a {_prog('Machine Part')} could get[NextLine]"
            "it working again!"
        )
        # West Gate (Route 16, z384, s768, N2 standing in front of W1 (20,3) at (20,4))
        scr_768_id, _, txt_596_id = struct.unpack("<3H", zd[384 * 48 + 6 : 384 * 48 + 12])
        msg_mb_w_ok = _add_msg(n03, txt_596_id, mb_ok_text)
        msg_mb_w_no = _add_msg(n03, txt_596_id, mb_no_text)
        msg_mb_w_after = _add_msg(
            n03, txt_596_id,
            "That elevator wasn't broken.[NextLine]"
            "I heard a Pokémon called Rotom[Scroll][NextLine]"
            "was playing a prank![End][NextLine]"
            f"It must've loved that {_prog('Machine Part')}[NextLine]"
            "you put in, because it hopped[Scroll][NextLine]"
            "right out to play with it!",
        )
        sf_768 = disassemble(n56.files[scr_768_id])
        _replace_scr_block(sf_768, "scr0", [
            Line("label", ["scr0"]),
            Line("command", ["StackPushFlag", FLAG_MARVELOUS_BRIDGE]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_el_mbw_open"]),
            Line("command", ["ActorSetGPos", 2, 20, 0, 4, 0]),
            Line("label", ["lbl_el_mbw_open"]),
            Line("command", ["VMHalt"]),
        ])
        _replace_scr_block(sf_768, "scr1", [
            Line("label", ["scr1"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["StackPushFlag", FLAG_MARVELOUS_BRIDGE]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_el_mbw_locked"]),
            Line("command", ["MsgActor", 1024, msg_mb_w_after, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["VMJump", "lbl_el_mbw_end"]),
            Line("label", ["lbl_el_mbw_locked"]),
            Line("command", ["CheckItemBagNumber", ITEM_MACHINE_PART, 1, 32804]),
            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_el_mbw_no"]),
            Line("command", ["MsgActorEx", 1024, msg_mb_w_ok, 2, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["FadeScreen", 3, 0, 16, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["FlagSet", FLAG_MARVELOUS_BRIDGE]),
            Line("command", ["ActorSetGPos", 2, 22, 0, 5, 2]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["FadeScreen", 3, 16, 0, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["VMJump", "lbl_el_mbw_end"]),
            Line("label", ["lbl_el_mbw_no"]),
            Line("command", ["MsgActorEx", 1024, msg_mb_w_no, 2, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("label", ["lbl_el_mbw_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])
        n56.files[scr_768_id] = assemble(sf_768)

        # East Gate (Route 15, z380, s760, ent 549): spawn matching NPC (obj=21) in front of elevator W0
        scr_760_id, _, txt_592_id = struct.unpack("<3H", zd[380 * 48 + 6 : 380 * 48 + 12])
        ent_549_id = struct.unpack("<H", zd[380 * 48 + 22 : 380 * 48 + 24])[0]
        msg_mb_e_ok = _add_msg(n03, txt_592_id, mb_ok_text)
        msg_mb_e_no = _add_msg(n03, txt_592_id, mb_no_text)
        sf_760 = disassemble(n56.files[scr_760_id])
        mb_e_idx = (max(sf_760.script_links.keys()) + 1) if sf_760.script_links else 0
        sf_760.script_links[mb_e_idx] = f"scr{mb_e_idx}"
        mb_e_npc = n126.files[ent_549_id][5]
        n126.files[ent_549_id] = _append_npc(
            n126.files[ent_549_id],
            obj_code=21,
            flag_id=FLAG_MARVELOUS_BRIDGE,
            scr_idx_1based=mb_e_idx + 1,
            x=4,
            y=2,
            dir_val=1,
        )
        sf_760.lines.extend([
            Line("label", [f"scr{mb_e_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["CheckItemBagNumber", ITEM_MACHINE_PART, 1, 32804]),
            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_el_mbe_no"]),
            Line("command", ["MsgActorEx", 1024, msg_mb_e_ok, mb_e_npc, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["FadeScreen", 3, 0, 16, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["FlagSet", FLAG_MARVELOUS_BRIDGE]),
            Line("command", ["ActorDelete", mb_e_npc]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["FadeScreen", 3, 16, 0, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["VMJump", "lbl_el_mbe_end"]),
            Line("label", ["lbl_el_mbe_no"]),
            Line("command", ["MsgActorEx", 1024, msg_mb_e_no, mb_e_npc, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("label", ["lbl_el_mbe_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])
        n56.files[scr_760_id] = assemble(sf_760)

    if has_main:
        # Village Bridge Stonewall (zone 255, scr 510) -> Vs; Recorder
        scr_510_id, _, txt_510_id = struct.unpack("<3H", zd[255 * 48 + 6 : 255 * 48 + 12])
        msg_stonewall_no = _add_msg(
            n03, txt_510_id,
            "Wait! Waaait![End][NextLine]"
            "I've been waiting for this day![NextLine]"
            "You're the 1,000th opponent![End][NextLine]"
            f"...Wait, no {_prog('Vs. Recorder')}?![NextLine]"
            "How will I record my 1,000th win?![End][NextLine]"
            "I can't let you go further unless[NextLine]"
            f"you bring a {_prog('Vs. Recorder')}![End][NextLine]"
            "And there's definitely no way around me.[NextLine]"
            f"Nope. You shouldn't use {_prog('HM03 Surf')}[End][NextLine]"
            "to cross the river, for example.",
        )
        scr_510 = disassemble(n56.files[scr_510_id])
        idx_sw = next(
            (i for i, l in enumerate(scr_510.lines) if l.type == "command" and l.parts == ["MsgActorEx", 1024, 1, 8, 0, 0]),
            -1,
        )
        idx_sw_end = scr_510.find_label("lbl9_39")
        if idx_sw != -1 and idx_sw_end != -1:
            scr_510.lines[idx_sw:idx_sw] = [
                Line("command", ["CheckItemBagNumber", ITEM_VS_RECORDER, 1, 32804]),
                Line("command", ["StackPush", 32804]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_el_stonewall_no"]),
            ]
            idx_sw_end = scr_510.find_label("lbl9_39")
            # Find vanilla's PlayerGetDir right after lbl9_39's decline MsgWinCloseAll so we reuse
            # vanilla's native rail push-back + Stonewall walk-back animation
            idx_sw_push = next(
                (i for i in range(idx_sw_end + 1, idx_sw_end + 10)
                 if scr_510.lines[i].type == "command" and scr_510.lines[i].parts == ["PlayerGetDir", 32784]),
                -1,
            )
            if idx_sw_push != -1:
                scr_510.lines.insert(idx_sw_push, Line("label", ["lbl_el_sw_pushback"]))
                idx_sw_end = scr_510.find_label("lbl9_39")
                scr_510.lines[idx_sw_end:idx_sw_end] = [
                    Line("label", ["lbl_el_stonewall_no"]),
                    Line("command", ["MsgActorEx", 1024, msg_stonewall_no, 8, 0, 0]),
                    Line("command", ["MsgWaitAdvance"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["VMJump", "lbl_el_sw_pushback"]),
                ]
                # Face Stonewall (NPC 8) Left on frame 1 after fade-in whenever entering Village Bridge from the left
                sw_face_idx = (max(scr_510.script_links.keys()) + 1) if scr_510.script_links else 0
                sw_face_lbl = f"scr{sw_face_idx}"
                scr_510.script_links[sw_face_idx] = sw_face_lbl
                scr_510.lines.extend([
                    Line("label", [sw_face_lbl]),
                    Line("command", ["WorkSetConst", 16399, 1]),
                    Line("command", ["PlayerGetDir", 32800]),
                    Line("command", ["WorkCmpConst", 32800, 3]),
                    Line("command", ["VMJumpIf", 5, "lbl_el_sw_face_done"]),
                    Line("command", ["ActorCmdExec", 8, "act9_133"]),
                    Line("label", ["lbl_el_sw_face_done"]),
                    Line("command", ["VMHalt"]),
                ])
                n56.files[scr_510_id] = assemble(scr_510)
                # Update both s511 (init) and ent 401's embedded level-script tail so tt=1 fires reliably
                sw_init_bytes = struct.pack(
                    "<HIHIHHHHHH",
                    1, 8,          # tt=1, rel offset +8 (points to byte 14)
                    4, 14,         # tt=4 -> vanilla scr13 (1-based 14)
                    0,             # end of header list
                    16399, 0, sw_face_idx + 1,  # var 16399 == 0 -> sw_face_lbl
                    0, 0,          # end of condition list
                )
                init_510_id = scr_510_id + 1
                n56.files[init_510_id] = sw_init_bytes
                ent_255_id = struct.unpack("<H", zd[255 * 48 + 22 : 255 * 48 + 24])[0]
                raw_255 = n126.files[ent_255_id]
                nf_255, nn_255, nw_255, nt_255 = raw_255[4], raw_255[5], raw_255[6], raw_255[7]
                tail_255 = 8 + nf_255 * 20 + nn_255 * 36 + nw_255 * 20 + nt_255 * 22
                n126.files[ent_255_id] = raw_255[:tail_255] + sw_init_bytes

        # Custom Ship Links (only in extra_logic = all, tier >= 3):
        scr_36_id, _, txt_36_id = struct.unpack("<3H", zd[36 * 48 + 6 : 36 * 48 + 12])
        from .text import decode as _dec_txt, encode as _enc_txt
        _tf36 = _dec_txt(n03.files[txt_36_id])
        if len(_tf36[0]) > 6:
            _tf36[0][3].line = (
                f"Ah, you have a {_prog('Liberty Pass')}![End][NextLine]"
                "Would you like to sail to[NextLine]"
                "Liberty Garden?"
            )
            _tf36[0][6].line = (
                f"Your {_prog('Liberty Pass')} checks out![End][NextLine]"
                "Would you like to go to[NextLine]"
                "Liberty Garden again?"
            )
            n03.files[txt_36_id] = _enc_txt(_tf36)
        msg_lib_no = _add_msg(
            n03, txt_36_id,
            "This ship sails to Liberty Garden,[NextLine]"
            "but boarding is strictly restricted![End][NextLine]"
            f"You must have a {_prog('Liberty Pass')}[NextLine]"
            "to board this ship![End][NextLine]"
            f"Please come back once you've found[NextLine]"
            f"a {_prog('Liberty Pass')}.",
        )
        scr_36 = disassemble(n56.files[scr_36_id])
        idx_s2 = scr_36.find_label("scr2")
        if idx_s2 != -1:
            scr_36.lines[idx_s2 + 4 : idx_s2 + 4] = [
                Line("command", ["CheckItemBagNumber", ITEM_LIBERTY_PASS, 1, 32804]),
                Line("command", ["StackPush", 32804]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_el_lib_no"]),
            ]
            scr_36.lines.extend([
                Line("label", ["lbl_el_lib_no"]),
                Line("command", ["MsgActorEx", 1024, msg_lib_no, 0, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
            n56.files[scr_36_id] = assemble(scr_36)

        _patch_unity_undella_ferry(zd, n126, n56, n03, n08, n010, n225, n174)

        # Bidirectional HM Bottlenecks (100% wall-to-wall from both sides):
        _add_breakable_rock_line(
            zd, n126, n56, n03,
            zone_id=157, flag_id=FLAG_DESERT_ROCK,
            coords=[(383, 490), (383, 491), (383, 492), (383, 493)],
            tag="el_desert_rock",
        )
        from .text import decode as _decode_txt, encode as _encode_txt
        scr_157_id, _, txt_157_id = struct.unpack("<3H", zd[157 * 48 + 6 : 157 * 48 + 12])
        tf_157 = _decode_txt(n03.files[txt_157_id])
        if len(tf_157[0]) >= 2:
            tf_157[0][0].line = (
                "The Desert Resort is vast, and[NextLine]"
                "the Pokémon here are strong![End][NextLine]"
                "To test your skills, clear those[NextLine]"
                f"rocks with {_prog('TM94 Rock Smash')}!"
            )
            tf_157[0][1].line = (
                "Go through the gate and head[NextLine]"
                "straight for the Relic Castle.[End][NextLine]"
                "Just smash through those rocks[NextLine]"
                f"ahead with {_prog('TM94 Rock Smash')}!"
            )
            n03.files[txt_157_id] = _encode_txt(tf_157)
            msg_157_0_after = _add_msg(
                n03, txt_157_id,
                "The Desert Resort is vast, and[NextLine]"
                "the Pokémon here are strong![End][NextLine]"
                "Whoa--you smashed right through[NextLine]"
                "those rocks! You'll do great!",
            )
            msg_157_1_after = _add_msg(
                n03, txt_157_id,
                "Go through the gate and head[NextLine]"
                "straight for the Relic Castle.[End][NextLine]"
                "Nice work smashing right through[NextLine]"
                "those rocks!",
            )
            sf_157 = disassemble(n56.files[scr_157_id])
            _replace_scr_block(sf_157, "scr1", [
                Line("label", ["scr1"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["ActorSetEyeToEye"]),
                Line("command", ["FlagGet", FLAG_DESERT_ROCK, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_el_157_1_after"]),
                Line("command", ["MsgActor", 1024, 1, 0, 0]),
                Line("command", ["VMJump", "lbl_el_157_1_end"]),
                Line("label", ["lbl_el_157_1_after"]),
                Line("command", ["MsgActor", 1024, msg_157_1_after, 0, 0]),
                Line("label", ["lbl_el_157_1_end"]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgActorClose"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
            _replace_scr_block(sf_157, "scr2", [
                Line("label", ["scr2"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["ActorSetEyeToEye"]),
                Line("command", ["FlagGet", FLAG_DESERT_ROCK, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_el_157_0_after"]),
                Line("command", ["MsgActor", 1024, 0, 0, 0]),
                Line("command", ["VMJump", "lbl_el_157_0_end"]),
                Line("label", ["lbl_el_157_0_after"]),
                Line("command", ["MsgActor", 1024, msg_157_0_after, 0, 0]),
                Line("label", ["lbl_el_157_0_end"]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgActorClose"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
            n56.files[scr_157_id] = assemble(sf_157)
        # Route 13 just outside Undella Gate (z370, x=751..755 y=284..285): 5 linked Rock Smash boulders
        _add_breakable_rock_line(
            zd, n126, n56, n03,
            zone_id=370, flag_id=FLAG_UNDELLA_R13_ROCK,
            coords=[(751, 284), (752, 285), (753, 284), (754, 285), (755, 284)],
            tag="el_r13_rock",
        )
    if has_postgame:
        # Nacrene <-> Pinwheel Forest Inside (z155): 6 vertical Cut trees across (84, 73..78)
        ent_155_id = struct.unpack("<H", zd[155 * 48 + 22 : 155 * 48 + 24])[0]
        raw_155 = n126.files[ent_155_id]
        for cy in range(73, 79):
            raw_155 = _append_npc(raw_155, 108, 0, 10004, 84, cy)

        # Pinwheel Forest East / Rumination Field fence gap (z155):
        FLAG_PINWHEEL_NONSPRING = 2654
        scr_155_id, _, txt_155_id = struct.unpack("<3H", zd[155 * 48 + 6 : 155 * 48 + 12])
        msg_pinwheel_block = _add_msg(
            n03, txt_155_id,
            "Hold on! I'm blocking this path to[NextLine]"
            "monopolise the search for a[Scroll][NextLine]"
            "legendary Grass-type Pokémon![End][NextLine]"
            "No one else is getting past here--[NextLine]"
            f"at least until I head out in {_prog('Spring')}!",
        )
        msg_pinwheel_allow = _add_msg(
            n03, txt_155_id,
            f"Oh, it's {_prog('Spring')} already![End][NextLine]"
            "Guess I'll pack up--go right ahead!",
        )
        msg_pinwheel_spring = _add_msg(
            n03, txt_155_id,
            f"It's {_prog('Spring')}! I gave up the[NextLine]"
            "search, so the eastern clearing is[Scroll][NextLine]"
            "wide open--go right ahead!",
        )
        sf_155 = disassemble(n56.files[scr_155_id])
        # Remove Gorm cutscene's ActorDelete 24 so meeting Gorm outside Spring doesn't delete the blocker
        sf_155.lines = [
            ln for ln in sf_155.lines
            if not (ln.type == "command" and ln.parts == ["ActorDelete", 24])
        ]
        pw_base_idx = (max(sf_155.script_links.keys()) + 1) if sf_155.script_links else 0
        pw_init_idx = pw_base_idx
        pw_talk_idx = pw_base_idx + 1
        pw_spring_talk_idx = pw_base_idx + 2
        sf_155.script_links[pw_init_idx] = f"scr{pw_init_idx}"
        sf_155.script_links[pw_talk_idx] = f"scr{pw_talk_idx}"
        sf_155.script_links[pw_spring_talk_idx] = f"scr{pw_spring_talk_idx}"

        # Retarget vanilla NPC 24 at (77, 44) to FLAG_PINWHEEL_NONSPRING + pw_talk_idx
        raw_155 = _set_npc_flag(raw_155, 24, FLAG_PINWHEEL_NONSPRING)
        _n155_buf = bytearray(raw_155)
        _npc24_off = 8 + _n155_buf[4] * 20 + 24 * 36
        struct.pack_into("<H", _n155_buf, _npc24_off + 10, pw_talk_idx + 1)
        raw_155 = bytes(_n155_buf)
        # Append Spring-moved copy of NPC 24 up-and-left at (76, 43) facing East (dir=3)
        pw_spring_npc_idx = raw_155[5]
        raw_155 = _append_npc(raw_155, 19, FLAG_PINWHEEL_SPRING, pw_spring_talk_idx + 1, 76, 43, dir_val=3)
        n126.files[ent_155_id] = raw_155

        sf_155.lines.extend([
            Line("label", [f"scr{pw_init_idx}"]),
            Line("command", ["VMCall", "sub_el_pw_season_flags"]),
            Line("command", ["VMHalt"]),
            Line("label", ["sub_el_pw_season_flags"]),
            Line("command", ["WorkSetConst", 32804, 0]),
            Line("command", ["Store0xD2", 32804]),
            Line("command", ["StackPush", 32804]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_el_pw_init_nonspring"]),
            Line("command", ["FlagReset", FLAG_PINWHEEL_SPRING]),
            Line("command", ["FlagSet", FLAG_PINWHEEL_NONSPRING]),
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_el_pw_init_nonspring"]),
            Line("command", ["FlagSet", FLAG_PINWHEEL_SPRING]),
            Line("command", ["FlagReset", FLAG_PINWHEEL_NONSPRING]),
            Line("command", ["VMReturn"]),

            Line("label", [f"scr{pw_talk_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["WorkSetConst", 32804, 0]),
            Line("command", ["Store0xD2", 32804]),
            Line("command", ["StackPush", 32804]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_el_pw_talk_block"]),
            Line("command", ["MsgActorEx", 1024, msg_pinwheel_allow, 24, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["FadeScreen", 3, 0, 16, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["ActorDelete", 24]),
            Line("command", ["FlagReset", FLAG_PINWHEEL_SPRING]),
            Line("command", ["FlagSet", FLAG_PINWHEEL_NONSPRING]),
            Line("command", ["VMSleep", 6]),
            Line("command", ["FadeScreen", 3, 16, 0, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["VMJump", "lbl_el_pw_talk_end"]),
            Line("label", ["lbl_el_pw_talk_block"]),
            Line("command", ["MsgActorEx", 1024, msg_pinwheel_block, 24, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("label", ["lbl_el_pw_talk_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", [f"scr{pw_spring_talk_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["MsgActorEx", 1024, msg_pinwheel_spring, pw_spring_npc_idx, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])

        # Hook tt=2 (ON_TRANSITION, runs before NPCs spawn) in z155's level script (scr_155_id + 1),
        # and also register tt=3, 4 if not already present
        init_155_id = scr_155_id + 1
        raw_init_155 = n56.files[init_155_id]
        pw_entries: list[bytes] = []
        pw_existing_tt: dict[int, int] = {}
        pw_pos = 0
        while pw_pos + 2 <= len(raw_init_155):
            tt = int.from_bytes(raw_init_155[pw_pos : pw_pos + 2], "little")
            if tt == 0:
                break
            sid = int.from_bytes(raw_init_155[pw_pos + 2 : pw_pos + 6], "little")
            pw_existing_tt.setdefault(tt, sid)
            pw_entries.append(raw_init_155[pw_pos : pw_pos + 6])
            pw_pos += 6
        if 2 in pw_existing_tt:
            t2_lbl = f"scr{pw_existing_tt[2] - 1}"
            for li, ln in enumerate(sf_155.lines):
                if ln.type == "label" and ln.parts[0] == t2_lbl:
                    sf_155.lines.insert(li + 1, Line("command", ["VMCall", "sub_el_pw_season_flags"]))
                    break
        else:
            pw_entries.append((2).to_bytes(2, "little") + (pw_init_idx + 1).to_bytes(4, "little"))
        for tt in (3, 4):
            if tt not in pw_existing_tt:
                pw_entries.append(tt.to_bytes(2, "little") + (pw_init_idx + 1).to_bytes(4, "little"))
        out_init_155 = b"".join(pw_entries) + b"\x00\x00"
        if len(out_init_155) % 4:
            out_init_155 += b"\x00\x00"
        n56.files[scr_155_id] = assemble(sf_155)
        n56.files[init_155_id] = out_init_155

        # Striaton <-> Route 3: Old Man stands at (753, 568) in Route 3 (z321) facing down
        ent_z6_id = struct.unpack("<H", zd[6 * 48 + 22 : 6 * 48 + 24])[0]
        raw_z6 = bytearray(n126.files[ent_z6_id])
        if raw_z6[5] > 12:
            npc12_off = 8 + raw_z6[4] * 20 + 12 * 36
            if struct.unpack_from("<H", raw_z6, npc12_off + 2)[0] == 28:
                struct.pack_into("<H", raw_z6, npc12_off + 8, 0)       # flag=0 (matches stay_after_unlock)
                struct.pack_into("<H", raw_z6, npc12_off + 12, 1)      # dir=1 (South)
                struct.pack_into("<2H", raw_z6, npc12_off + 28, 753, 568)
                n126.files[ent_z6_id] = bytes(raw_z6)

        _add_bidirectional_blocker(
            zd, n126, n56, n03,
            zone_id=321, obj_code=28,
            npc_x=753, npc_y=568, npc_dir=1,
            trig_x=749, trig_y=568, trig_w=4, trig_h=1,
            flag_id=FLAG_STRIATON_PARCEL,
            item_id=ITEM_PARCEL,
            allow_text=(
                f"Oh, a {_prog('Parcel')}! Thank you kindly![End][NextLine]"
                "...Still no idea what I needed it[NextLine]"
                "for, though! Go on right ahead!"
            ),
            deny_text=(
                "Hold on, youngster! Nobody gets[NextLine]"
                f"past until I get my {_prog('Parcel')}![End][NextLine]"
                "...Honestly, I don't even remember[NextLine]"
                f"why I need a {_prog('Parcel')} anymore,[End][NextLine]"
                "but I'm not budging without it!"
            ),
            tag="el_striaton",
            stay_after_unlock=True,
            after_text=(
                f"You know, I got a {_prog('Parcel')} two[NextLine]"
                "years ago too, and I went and lost it![End][NextLine]"
                "I'll hang on tight to this one.[NextLine]"
                "Go on right ahead!"
            ),
        )

        # Twist Mountain roadblocks:
        # Route 7 <-> Twist Mountain Entrance (z198, s396): re-wire vanilla N0 (Marshal, 142,203) + T0
        _gate_vanilla_blocker(
            zd, n126, n56, n03,
            zone_id=198, npc_idx=0, new_flag=FLAG_TWIST_MARSHAL,
            talk_scr_name="scr1", trig_scr_name="scr2",
            item_id=ITEM_ENIGMA_STONE,
            allow_text=(
                f"You found the {_prog('Enigma Stone')}![End][NextLine]"
                "The workers can wrap up their dig--[NextLine]"
                "Twist Mountain is open to you now!"
            ),
            deny_text=(
                "I'm Marshal, one of the Elite Four![End][NextLine]"
                "You look like you're a[NextLine]"
                "Pokémon Trainer with potential,[Scroll][NextLine]"
                "but I can't let you into Twist Mountain![End][NextLine]"
                "A wall collapsed inside, and the[NextLine]"
                "workers won't clear it until they[Scroll][NextLine]"
                f"find the {_prog('Enigma Stone')}!"
            ),
            tag="el_twist_r7",
            extra_unlock_flags=(668,),
        )
        # Clay Tunnel north neck (z508, x=8..12 y=18) -> Twist Mountain (Storage Key)
        _add_bidirectional_blocker(
            zd, n126, n56, n03,
            zone_id=508, obj_code=67,
            npc_x=10, npc_y=18, npc_dir=1,
            trig_x=8, trig_y=18, trig_w=5, trig_h=1,
            flag_id=FLAG_TWIST_STORAGE, item_id=ITEM_STORAGE_KEY,
            allow_text=f"You've got the {_prog('Storage Key')}![End][NextLine]The passage into Twist Mountain[NextLine]is open--go right ahead!",
            deny_text=f"The Twist Mountain gate is locked[NextLine]tight![End][NextLine]We need the {_prog('Storage Key')} to[NextLine]open it.",
            tag="el_twist_clay",
        )
        # Twist Mountain south neck (z203, x=20..25 y=23) -> Clay Tunnel (Storage Key)
        _add_bidirectional_blocker(
            zd, n126, n56, n03,
            zone_id=203, obj_code=67,
            npc_x=22, npc_y=23, npc_dir=0,
            trig_x=20, trig_y=23, trig_w=6, trig_h=1,
            flag_id=FLAG_TWIST_STORAGE, item_id=ITEM_STORAGE_KEY,
            allow_text=f"You've got the {_prog('Storage Key')}![End][NextLine]The passage into Clay Tunnel is[NextLine]open--go right ahead!",
            deny_text=f"The Clay Tunnel gate is locked[NextLine]tight![End][NextLine]We need the {_prog('Storage Key')} to[NextLine]open it.",
            tag="el_twist_south",
        )

    # Moved Strength Boulders & Custom Map Links (only in extra_logic = all, tier >= 3)
    if has_caves:
        # Subterranean Tunnel Shortcut: Wellspring Cave 1F (z324) <-> Clay Tunnel (z508)
        ws_ent_id = struct.unpack("<H", zd[324 * 48 + 22 : 324 * 48 + 24])[0]
        ct_ent_id = struct.unpack("<H", zd[508 * 48 + 22 : 508 * 48 + 24])[0]
        ws_warp_idx = n126.files[ws_ent_id][6]
        ct_warp_idx = n126.files[ct_ent_id][6]

        n126.files[ws_ent_id], _ = _append_warp(
            n126.files[ws_ent_id],
            dest_zone=508, dest_warp=ct_warp_idx,
            exit_dir=4, anim_type=4, x=6, y=26,
        )
        _set_wall_warp_perm(n08, n09, zd, 324, 6, 26, b"\x00\x00\x03\x00\x01\x00\x81\x00")
        # Open the 2 trimmed west-wall tiles (7, 26) & (7, 27) to walkable cave floor
        ws_floor_perm = b"\x00\x00\x03\x00\x0a\x00\x84\x00"
        _set_wall_warp_perm(n08, n09, zd, 324, 7, 26, ws_floor_perm)
        _set_wall_warp_perm(n08, n09, zd, 324, 7, 27, ws_floor_perm)
        _add_hint_npc(
            zd, n126, n56, n03,
            zone_id=324, obj_code=67, x=7, y=24, dir_val=3,
            text_str=(
                "We just finished boring this[NextLine]"
                "shortcut straight through to[Scroll][NextLine]"
                "Clay Tunnel![End][NextLine]"
                "Head on inside whenever you're[NextLine]"
                "ready!"
            ),
        )

        n126.files[ct_ent_id], _ = _append_warp(
            n126.files[ct_ent_id],
            dest_zone=324, dest_warp=ws_warp_idx,
            exit_dir=3, anim_type=4, x=23, y=87,
        )
        _set_wall_warp_perm(n08, n09, zd, 508, 23, 87, b"\x00\x00\x03\x00\x01\x00\x81\x00")
        _add_hint_npc(
            zd, n126, n56, n03,
            zone_id=508, obj_code=67, x=22, y=85, dir_val=2,
            text_str=(
                "We dug a brand-new mine shaft[NextLine]"
                "connecting right over to[Scroll][NextLine]"
                "Wellspring Cave![End][NextLine]"
                "Step right in if you want to[NextLine]"
                "head east!"
            ),
        )

    if has_main:
        # Woodland Trail Shortcut: Pledge Grove (z614) <-> Anville Town (z418), gated by HM01 Cut
        pg_ent_id = struct.unpack("<H", zd[614 * 48 + 22 : 614 * 48 + 24])[0]
        av_ent_id = struct.unpack("<H", zd[418 * 48 + 22 : 418 * 48 + 24])[0]
        pg_warp_idx = n126.files[pg_ent_id][6]
        av_warp_idx = n126.files[av_ent_id][6]

        pg_warp_perm = b"\x00\x00\x03\x00\x01\x00\x81\x00"
        n126.files[pg_ent_id], _ = _append_warp(
            n126.files[pg_ent_id],
            dest_zone=418, dest_warp=av_warp_idx,
            exit_dir=2, anim_type=4, x=22, y=5, w=2, h=1,
        )
        pg_grass_perm = b"\x00\x00\x03\x00\x00\x00\x80\x00"
        for px in (22, 23):
            _set_wall_warp_perm(n08, n09, zd, 614, px, 5, pg_warp_perm)
            for py in range(6, 12):
                _set_wall_warp_perm(n08, n09, zd, 614, px, py, pg_grass_perm)
        md823 = bytearray(n08.files[823])
        o1_823 = struct.unpack_from("<I", md823, 8)[0] + 4
        for px in (22, 23):
            p_off = o1_823 + (5 * 32 + px) * 8
            md823[p_off : p_off + 8] = pg_warp_perm
            for py in range(6, 12):
                p_off = o1_823 + (py * 32 + px) * 8
                md823[p_off : p_off + 8] = pg_grass_perm
        n08.files[823] = bytes(md823)
        n126.files[pg_ent_id] = _append_npc(n126.files[pg_ent_id], 108, 0, 10004, 22, 10)
        n126.files[pg_ent_id] = _append_npc(n126.files[pg_ent_id], 108, 0, 10004, 23, 10)

        n126.files[av_ent_id], _ = _append_warp(
            n126.files[av_ent_id],
            dest_zone=614, dest_warp=pg_warp_idx,
            exit_dir=1, anim_type=4, x=36, y=60, z_px=0, w=2, h=1,
        )
        av_upper_perm = b"\x00\x00\x23\x00\x00\x00\x80\x00"
        av_upper_solid = b"\x00\x00\x23\x00\x01\x00\x81\x00"
        av_stair_perm = b"\x2c\x00\x1d\x00\x00\x00\x80\x00"
        av_lower_perm = b"\x00\x00\x03\x00\x00\x00\x80\x00"
        av_lower_solid = b"\x00\x00\x03\x00\x01\x00\x81\x00"
        for ax in range(34, 38):
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 54, av_lower_solid)
            for ay in range(55, 59):
                _set_wall_warp_perm(n08, n09, zd, 418, ax, ay, av_lower_perm)
        for ax in (36, 37):
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 59, av_lower_perm)
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 60, pg_warp_perm)
        for ax in (38, 39):
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 58, av_lower_perm)
        for ay in range(54, 59):
            _set_wall_warp_perm(n08, n09, zd, 418, 33, ay, av_lower_solid)
        for ax in range(38, 43):
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 53, av_upper_solid)
            for ay in (54, 55):
                _set_wall_warp_perm(n08, n09, zd, 418, ax, ay, av_stair_perm)
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 56, av_lower_solid)
        for ax in range(42, 46):
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 52, av_upper_perm)
        for ax in (43, 44):
            for ay in range(53, 56):
                _set_wall_warp_perm(n08, n09, zd, 418, ax, ay, av_upper_perm)
            _set_wall_warp_perm(n08, n09, zd, 418, ax, 56, av_lower_solid)
        for ay in range(53, 56):
            _set_wall_warp_perm(n08, n09, zd, 418, 45, ay, av_upper_solid)

        _patch_wellspring_clay_entrances(n08, include_wellspring_clay=has_caves)

        # Bidirectional Strength boulder changes (Relic Passage A + Route 13)
        _patch_bidirectional_strength_boulders(zd, n126, n56, n08, n09)

    # Update key item descriptions in a/0/0/2[63] for extra_logic roadblock items
    try:
        from .text import decode as _dec_txt, encode as _enc_txt
        n02 = NARC(rom.getFileByName("a/0/0/2"))
        t63 = _dec_txt(n02.files[63])
        extra_key_descs: dict[int, str] = {}
        if has_main:
            extra_key_descs.update({
                ITEM_MEMBER_CARD: (
                    "A card needed for entering exclusive[NextLine]"
                    "VIP locations. The gate to the Pokémon[NextLine]"
                    "World Tournament seems to accept it."
                ),
                ITEM_VS_RECORDER: (
                    "An amazing device that can record a[NextLine]"
                    "battle. A Gentleman on Village Bridge is[NextLine]"
                    "insistent to see one before fighting you."
                ),
            })
            extra_key_descs[ITEM_SS_TICKET] = (
                "The ticket required for sailing on[NextLine]"
                "steam ships. The Unity Pier sailor[NextLine]"
                "in Castelia accepts it during Summer."
            )
        if has_postgame:
            extra_key_descs.update({
                ITEM_EXPLORER_KIT: (
                    "A bag filled with convenient tools for[NextLine]"
                    "exploring. Workers at Driftveil's Clay[NextLine]"
                    "Tunnel entrance would find it useful."
                ),
                ITEM_RULE_BOOK: (
                    "It lists the rules for bridge testing.[NextLine]"
                    "The inspectors at Tubeline Bridge[NextLine]"
                    "might step aside if you show it."
                ),
                ITEM_JOURNAL: (
                    "A notebook for keeping a record of[NextLine]"
                    "inspection findings. The Skyarrow[NextLine]"
                    "Bridge inspectors are looking for it."
                ),
                ITEM_PARCEL: (
                    "A parcel entrusted in your care.[NextLine]"
                    "Someone between Striaton City and[NextLine]"
                    "Route 3 seems to be waiting for it."
                ),
                ITEM_STORAGE_KEY: (
                    "The key to Twist Mountain's lower[NextLine]"
                    "exit. It opens the locked gate[NextLine]"
                    "linking it to Clay Tunnel."
                ),
                ITEM_ENIGMA_STONE: (
                    "A crystal ball excavated from the[NextLine]"
                    "ground. Marshal won't open Route 7's[NextLine]"
                    "Twist Mountain path until it's found."
                ),
                ITEM_MACHINE_PART: (
                    "An important machine part for an[NextLine]"
                    "elevator that went missing. It could[NextLine]"
                    "help get Marvelous Bridge moving."
                ),
                ITEM_GB_SOUNDS: (
                    "A music player that allows you to listen[NextLine]"
                    "to nostalgic songs. The dancing men in[NextLine]"
                    "Black City's east gate would love to hear it."
                ),
            })
        for iid, desc in extra_key_descs.items():
            if len(t63[0]) > iid:
                t63[0][iid].line = desc
        n02.files[63] = _enc_txt(t63)
        rom.setFileByName("a/0/0/2", n02.save())
    except Exception:
        pass

    register_rock_smash_sprite(rom)

    rom.setFileByName("a/0/0/8", n08.save())
    rom.setFileByName("a/0/1/0", n010.save())
    rom.setFileByName("a/1/2/6", n126.save())
    rom.setFileByName("a/0/5/6", n56.save())
    rom.setFileByName("a/0/0/3", n03.save())
    rom.setFileByName("a/2/2/5", n225.save())
    rom.setFileByName("a/1/7/4", n174.save())
