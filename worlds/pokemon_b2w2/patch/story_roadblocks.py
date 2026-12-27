from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom


def _append_npc_ent(
    raw_ent: bytes,
    obj_code: int,
    flag_id: int,
    scr_1based: int,
    x: int,
    y: int,
    z: int = 0,
    dir_val: int = 0,
) -> bytes:
    import struct

    ba = bytearray(raw_ent)
    sz, nf, nn, nw, nt = struct.unpack_from("<IBBBB", ba, 0)
    tail_off = 8 + nf * 20 + nn * 36
    npc = bytearray(36)
    struct.pack_into("<6H", npc, 0, nn, obj_code, 0, 0, flag_id, scr_1based)
    struct.pack_into("<H", npc, 12, dir_val)
    struct.pack_into("<2H", npc, 28, x, y)
    struct.pack_into("<h", npc, 32, z)
    new_ent = bytearray(ba[:tail_off]) + npc + ba[tail_off:]
    struct.pack_into("<I", new_ent, 0, sz + 36)
    new_ent[5] = nn + 1
    return bytes(new_ent)


def _append_trigger_ent(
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
    import struct

    ba = bytearray(raw_ent)
    sz, nf, nn, nw, nt = struct.unpack_from("<IBBBB", ba, 0)
    tail_off = 8 + nf * 20 + nn * 36 + nw * 20 + nt * 22
    trig = struct.pack("<11H", scr_1based, var_val, var_id, 0, 0, x, y, w, h, z, 0)
    new_ent = bytearray(ba[:tail_off]) + trig + ba[tail_off:]
    struct.pack_into("<I", new_ent, 0, sz + 22)
    new_ent[7] = nt + 1
    return bytes(new_ent)


def _set_npc_scr_ent(raw_ent: bytes, npc_idx: int, scr_1based: int) -> bytes:
    import struct

    ba = bytearray(raw_ent)
    nf = ba[4]
    off = 8 + nf * 20 + npc_idx * 36
    struct.pack_into("<H", ba, off + 10, scr_1based)
    return bytes(ba)


_n03_ctx: list[Any] | None = None


def _get_story_n03(rom: "NintendoDSRom", NARC: Any) -> Any:
    if _n03_ctx is not None:
        if _n03_ctx[0] is None:
            _n03_ctx[0] = NARC(rom.getFileByName("a/0/0/3"))
        return _n03_ctx[0]
    return NARC(rom.getFileByName("a/0/0/3"))


def _save_story_n03(rom: "NintendoDSRom", n03: Any) -> None:
    if _n03_ctx is not None:
        _n03_ctx[1] = True
    else:
        rom.setFileByName("a/0/0/3", n03.save())


def _add_story_msg(rom: "NintendoDSRom", txt_id: int, text_str: str) -> int:
    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import NARC
        except (ImportError, ValueError):
            from nds_compat import NARC
    from .text import decode, encode, insert_line

    n03 = _get_story_n03(rom, NARC)
    tf = decode(n03.files[txt_id])
    msg_idx = len(tf[0])
    insert_line(tf, 0, msg_idx, text_str)
    n03.files[txt_id] = encode(tf)
    _save_story_n03(rom, n03)
    return msg_idx


def _replace_scr_block(s, scr_name: str, new_lines: list) -> None:
    idx = s.find_label(scr_name)
    if idx == -1:
        return
    next_idx = len(s.lines)
    for i in range(idx + 1, len(s.lines)):
        if s.lines[i].type == "label" and not s.lines[i].parts[0].startswith("lbl") and not s.lines[i].parts[0].startswith("act"):
            next_idx = i
            break
    s.lines[idx:next_idx] = new_lines


def _inject_bag_key_gate(
    scr,
    caught_flag: int,
    var_id: int,
    item_id: int,
    anchor_label: str,
    tag: str,
) -> bool:
    from .script_editing import Line

    idx = scr.find_label(anchor_label)
    if idx == -1:
        return False
    lbl_done = f"lbl_{tag}_done"
    lbl_missing = f"lbl_{tag}_missing"
    scr.lines[idx + 1 : idx + 1] = [
        Line("command", ["StackPushFlag", caught_flag]),
        Line("command", ["StackPushConst", 0]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, lbl_done]),
        Line("command", ["StackPush", var_id]),
        Line("command", ["StackPushConst", 2]),
        Line("command", ["StackCmp", 0]),
        Line("command", ["VMJumpIf", 255, lbl_done]),
        Line("command", ["CheckItemBagNumber", item_id, 1, 32804]),
        Line("command", ["StackPush", 32804]),
        Line("command", ["StackPushConst", 1]),
        Line("command", ["StackCmp", 1]),
        Line("command", ["VMJumpIf", 255, lbl_missing]),
        Line("command", ["WorkSetConst", var_id, 1]),
        Line("command", ["VMJump", lbl_done]),
        Line("label", [lbl_missing]),
        Line("command", ["WorkSetConst", var_id, 0]),
        Line("label", [lbl_done]),
    ]
    return True


def apply_story_roadblocks(
    rom: "NintendoDSRom",
    is_white2: bool,
    options: dict[str, Any],
) -> None:
    global _n03_ctx
    _n03_ctx = [None, False]
    try:
        _apply_story_roadblocks_impl(rom, is_white2, options)
    finally:
        ctx = _n03_ctx
        _n03_ctx = None
        if ctx is not None and ctx[0] is not None and ctx[1]:
            rom.setFileByName("a/0/0/3", ctx[0].save())


def _apply_story_roadblocks_impl(rom: "NintendoDSRom", is_white2: bool, options: dict[str, Any]) -> None:
    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import NARC
        except (ImportError, ValueError):
            from nds_compat import NARC

    import struct
    from .script_editing import disassemble, assemble, Line

    scripts_narc = NARC(rom.getFileByName("a/0/5/6"))
    a126_data = rom.getFileByName("a/1/2/6")
    a126 = NARC(a126_data) if a126_data is not None else None
    modified_scripts = False
    modified_entities = False

    skip_cinematics = bool(options.get("faster_story", options.get("skip_cinematic_movies", True)))
    _el_raw = options.get("extra_logic", 0)
    if isinstance(_el_raw, bool):
        _el_tier = 3 if _el_raw else 0
    elif isinstance(_el_raw, int):
        _el_tier = max(0, min(3, _el_raw))
    else:
        _els = str(_el_raw).strip().lower()
        _el_tier = 3 if _els in ("all", "full", "true", "on", "3") else (
            2 if _els in ("post_game_included", "post_game", "postgame", "2") else (
                1 if _els in ("main_path", "main", "1") else 0
            )
        )
    _el_custom_links = _el_tier >= 3

    def _skip_demo_with_fade(lines: list[Any], demo_ids: set[int]) -> tuple[list[Any], bool]:
        out: list[Any] = []
        changed = False
        i = 0
        while i < len(lines):
            if (
                i + 2 < len(lines)
                and lines[i].type == "command" and lines[i].parts == ["FieldClose"]
                and lines[i + 1].type == "command" and lines[i + 1].parts[0] == "Call3DDemo"
                and lines[i + 1].parts[1] in demo_ids
                and lines[i + 2].type == "command" and lines[i + 2].parts == ["FieldOpen"]
            ):
                out.append(Line("command", ["FadeScreen", 3, 0, 16, 4]))
                out.append(Line("command", ["ResetScreen"]))
                changed = True
                i += 3
                continue
            out.append(lines[i])
            i += 1
        return out, changed

    try:
        if a126 is not None and len(a126.files) > 181:
            f181 = bytearray(a126.files[181])
            n_furn = f181[4]
            base = 8 + 20 * n_furn
            cap_offset = base + 36 * 2
            f181[cap_offset + 8 : cap_offset + 10] = (0).to_bytes(2, "little")
            hugh_offset = base + 36 * 3
            f181[hugh_offset + 8 : hugh_offset + 10] = (2801).to_bytes(2, "little")
            a126.files[181] = bytes(f181)
            modified_entities = True

        if len(scripts_narc.files) > 905:
            sf_905 = disassemble(scripts_narc.files[905])
            sf_905.lines = [
                Line("label", ["scr0"]),
                Line("command", ["FlagReset", 723]),
                Line("command", ["FlagSet", 722]),
                Line("command", ["VMHalt"]),
            ]
            scripts_narc.files[905] = bytes(assemble(sf_905))
            modified_scripts = True

        sf_904 = disassemble(scripts_narc.files[904])
        scr2_idx = sf_904.find_label("scr2")
        if scr2_idx != -1:
            new_scr2: list[Line] = [
                Line("label", ["scr2"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["ActorSetEyeToEye"]),
                Line("command", ["StoreBadge", 32804, 1]),
                Line("command", ["StackPush", 32804]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_no_toxic"]),
                Line("command", ["MsgActorEx", 1024, 4, 2, 2, 0]),
                Line("command", ["YesNoWin", 32784]),
                Line("command", ["StackPush", 32784]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl3_5"]),
                Line("command", ["MsgActorEx", 1024, 5, 2, 2, 0]),
                Line("command", ["MsgWinCloseAll"]),
                *(
                    [
                        Line("command", ["BGMFadeOut", 30]),
                        Line("command", ["FadeIntoBlack"]),
                        Line("command", ["Xtransciever7 (0x1A7)"]),
                    ]
                    if skip_cinematics
                    else [
                        Line("command", ["Xtransciever4 (0x1A4)"]),
                        Line("command", ["BGMFadeOut", 30]),
                        Line("command", ["Xtransciever7 (0x1A7)"]),
                        Line("command", ["FieldClose"]),
                        Line("command", ["Call3DDemo", 26, 0]),
                        Line("command", ["FieldOpen"]),
                    ]
                ),
                Line("command", ["FlagSet", 748]),
                Line("command", ["WorkSetConst", 16558, 2]),
                Line("command", ["FlagGet", 2476, 32804]),
                Line("command", ["StackPush", 32804]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl3_harlequin_ok"]),
                Line("command", ["WorkSetConst", 16610, 1]),
                Line("command", ["FlagGet", 312, 32804]),
                Line("command", ["WorkAdd", 16610, 32804]),
                Line("command", ["FlagGet", 313, 32804]),
                Line("command", ["WorkAdd", 16610, 32804]),
                Line("command", ["FlagGet", 314, 32804]),
                Line("command", ["WorkAdd", 16610, 32804]),
                Line("label", ["lbl3_harlequin_ok"]),
                Line("command", ["RTReserveScript", 3]),
                Line("command", ["MapChangeCore", 38, 12, 0, 10, 2]),
                Line("command", ["VMJump", "lbl3_6"]),
                Line("label", ["lbl3_5"]),
                Line("command", ["MsgActorEx", 1024, 6, 2, 2, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["VMJump", "lbl3_6"]),
                Line("label", ["lbl_no_toxic"]),
                Line("command", ["MsgActorEx", 1024, 7, 2, 2, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("label", ["lbl3_6"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ]
            _replace_scr_block(sf_904, "scr2", new_scr2)
            _replace_scr_block(sf_904, "scr3", [
                Line("label", ["scr3"]),
                Line("command", ["VMJump", "scr2"]),
            ])
            scripts_narc.files[904] = bytes(assemble(sf_904))
            modified_scripts = True

        # Castelia City Oceanfront Road (z28, s56 scr19): when 16610 == 1 triggers from any non-Virbank-Pier
        if len(scripts_narc.files) > 56 and scripts_narc.files[56]:
            sf_56 = disassemble(scripts_narc.files[56])
            idx_19 = sf_56.find_label("scr19")
            idx_30 = sf_56.find_label("lbl20_30")
            idx_39 = sf_56.find_label("lbl20_39")
            if idx_19 != -1 and idx_30 != -1 and idx_39 != -1:
                # Clear our custom-meet marker (32807) at start of scr19
                sf_56.lines.insert(idx_19 + 2, Line("command", ["WorkSetConst", 32807, 0]))
                idx_30 = sf_56.find_label("lbl20_30")
                # Redirect the 9th (last) vanilla pier check's miss-jump from lbl20_30 to lbl_hq_custom_meet,
                # and jump the 9th check's hit over lbl_hq_custom_meet straight into lbl20_30
                last_j = next(
                    (k for k in range(idx_30 - 1, idx_19, -1)
                     if sf_56.lines[k].type == "command" and sf_56.lines[k].parts == ["VMJumpIf", 255, "lbl20_30"]),
                    -1,
                )
                if last_j != -1:
                    sf_56.lines[last_j] = Line("command", ["VMJumpIf", 255, "lbl_hq_custom_meet"])
                    sf_56.lines[idx_30:idx_30] = [
                        Line("command", ["VMJump", "lbl20_30"]),
                        Line("label", ["lbl_hq_custom_meet"]),
                        Line("command", ["WorkSetConst", 32807, 1]),
                        Line("command", ["WorkSet", 32802, 32805]),
                        Line("command", ["WorkCmpConst", 32802, 2]),
                        Line("command", ["VMJumpIf", 0, "lbl_hq_front_plus"]),
                        Line("command", ["WorkSub", 32802, 1]),
                        Line("command", ["VMJump", "lbl_hq_place"]),
                        Line("label", ["lbl_hq_front_plus"]),
                        Line("command", ["WorkAdd", 32802, 1]),
                        Line("label", ["lbl_hq_place"]),
                        Line("command", ["ActorSetRailPos", 11, 32804, 32802, 32806]),
                        Line("command", ["ActorCmdExec", 11, "act_hq_excl"]),
                    ]
                    # After MsgActorEx 13 -> MsgWaitAdvance -> MsgWinCloseAll, if custom-meet (32807 == 1),
                    # fade Harlequin back to his pier post (3, 28, -1) and jump to lbl20_39
                    idx_msg13 = next(
                        (k for k in range(sf_56.find_label("lbl20_30"), sf_56.find_label("lbl20_39"))
                         if sf_56.lines[k].type == "command" and sf_56.lines[k].parts == ["MsgActorEx", 1024, 13, 11, 0, 0]),
                        -1,
                    )
                    if idx_msg13 != -1:
                        idx_close13 = next(
                            (k for k in range(idx_msg13 + 1, idx_msg13 + 6)
                             if sf_56.lines[k].type == "command" and sf_56.lines[k].parts == ["MsgWinCloseAll"]),
                            -1,
                        )
                        if idx_close13 != -1:
                            sf_56.lines[idx_close13 + 1 : idx_close13 + 1] = [
                                Line("command", ["WorkCmpConst", 32807, 1]),
                                Line("command", ["VMJumpIf", 5, "lbl_hq_vanilla_exit"]),
                                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                                Line("command", ["ResetScreen"]),
                                Line("command", ["ActorSetRailPos", 11, 3, 28, 65535]),
                                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                                Line("command", ["ResetScreen"]),
                                Line("command", ["WorkSetConst", 32807, 0]),
                                Line("command", ["VMJump", "lbl20_39"]),
                                Line("label", ["lbl_hq_vanilla_exit"]),
                            ]
                    sf_56.lines.extend([
                        Line("label", ["act_hq_excl"]),
                        Line("action", ["Exclamation1", 1]),
                        Line("action", ["EndAction", 0]),
                    ])
                    scripts_narc.files[56] = bytes(assemble(sf_56))
                    modified_scripts = True

        # Castelia -> Virbank ferry (z38, s76 scr0, txt 45): also require Toxic Badge bidirectionally
        if len(scripts_narc.files) > 76 and scripts_narc.files[76]:
            sf_76 = disassemble(scripts_narc.files[76])
            scr0_76 = sf_76.find_label("scr0")
            if scr0_76 != -1:
                msg_76_no_toxic = _add_story_msg(
                    rom,
                    45,
                    "The ship to Virbank City[NextLine]departs from here![End][NextLine]"
                    "You'll need the [c_ff00_#1_6]Toxic Badge[c_ff00_#1_0][NextLine]before you can board!",
                )
                sf_76.lines[scr0_76 + 4 : scr0_76 + 4] = [
                    Line("command", ["StoreBadge", 32804, 1]),
                    Line("command", ["StackPush", 32804]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl_76_no_toxic"]),
                ]
                sf_76.lines.extend([
                    Line("label", ["lbl_76_no_toxic"]),
                    Line("command", ["MsgActorEx", 1024, msg_76_no_toxic, 0, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                scripts_narc.files[76] = bytes(assemble(sf_76))
                modified_scripts = True
    except Exception:
        pass

    try:
        if len(scripts_narc.files) > 60:
            sf_60 = disassemble(scripts_narc.files[60])
            _replace_scr_block(sf_60, "scr2", [
                Line("label", ["scr2"]),
                Line("command", ["WorkSetConst", 16564, 2]),
                Line("command", ["FlagSet", 756]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
            scripts_narc.files[60] = bytes(assemble(sf_60))
            modified_scripts = True

        # Route 4 Colress & Crustle (Insect Badge) - bidirectional South + full North mirror cutscene
        VOLATILE_R4_MIRROR_VAR = 16398

        def _patch_route4_colress(
            ent_id: int,
            scr_id: int,
            txt_id: int,
            colress_npc: int,
            colress_x: int,
            y_mid: int,
            south_trig_scr: str,
            talk_scr: str,
            south_y: int,
            north_y: int,
            north_x: int,
            north_w: int,
            crustle_all: list[int],
            crustle_back: list[tuple[int, int, int]],  # (npc_id, x, vanilla_y)
            msg_deny_idx: int,
            tag: str,
        ) -> None:
            nonlocal modified_scripts, modified_entities
            FLAG_R4_SOUTH_HIDE = 2658
            FLAG_R4_NORTH_HIDE = 2659
            sf_r4 = disassemble(scripts_narc.files[scr_id])
            north_idx = (max(sf_r4.script_links.keys()) + 1) if sf_r4.script_links else 0
            north_lbl = f"scr{north_idx}"
            sf_r4.script_links[north_idx] = north_lbl

            col_south_y = y_mid + 2
            col_north_y = y_mid - 2

            north_colress_npc = colress_npc
            north_back_ids = [c[0] for c in crustle_back]
            if a126 is not None and len(a126.files) > ent_id:
                f_ent = bytearray(a126.files[ent_id])
                sz, nf, nn, nw, nt = struct.unpack_from("<IBBBB", f_ent, 0)
                base = 8 + 20 * nf
                # Set vanilla south Colress + back Crustle to FLAG_R4_SOUTH_HIDE (2658)
                col_off = base + 36 * colress_npc
                struct.pack_into("<H", f_ent, col_off + 8, FLAG_R4_SOUTH_HIDE)
                for cid, _, _ in crustle_back:
                    struct.pack_into("<H", f_ent, base + 36 * cid + 8, FLAG_R4_SOUTH_HIDE)
                if nt > 0:
                    p_trig = base + 36 * nn + 20 * nw
                    struct.pack_into("<H", f_ent, p_trig + 2, 0)  # Var_val = 0

                # Clone north Colress + mirrored back Crustle with FLAG_R4_NORTH_HIDE (2659)
                clones = bytearray()
                north_colress_npc = nn
                col_clone = bytearray(f_ent[col_off : col_off + 36])
                struct.pack_into("<H", col_clone, 0, north_colress_npc)
                struct.pack_into("<H", col_clone, 8, FLAG_R4_NORTH_HIDE)
                struct.pack_into("<H", col_clone, 12, 0)  # face north
                struct.pack_into("<2H", col_clone, 28, colress_x, col_north_y)
                clones.extend(col_clone)

                north_back_ids = []
                for idx_b, (cid, cx, cy) in enumerate(crustle_back):
                    nb_id = nn + 1 + idx_b
                    north_back_ids.append(nb_id)
                    c_off = base + 36 * cid
                    c_clone = bytearray(f_ent[c_off : c_off + 36])
                    struct.pack_into("<H", c_clone, 0, nb_id)
                    struct.pack_into("<H", c_clone, 8, FLAG_R4_NORTH_HIDE)
                    struct.pack_into("<H", c_clone, 12, 3)
                    struct.pack_into("<2H", c_clone, 28, cx, 2 * y_mid - cy)
                    clones.extend(c_clone)

                ins_off = base + 36 * nn
                new_ent = bytearray(f_ent[:ins_off]) + clones + f_ent[ins_off:]
                struct.pack_into("<I", new_ent, 0, sz + len(clones))
                new_ent[5] = nn + 1 + len(crustle_back)

                # North encounter trigger right in front of cloned north Colress (y = north_y)
                # Dual-entity visibility is handled dynamically in ARM9 EventWork_CheckFlag (flags 2658/2659)
                raw_ent = _append_trigger_ent(
                    bytes(new_ent), north_idx + 1, 16566, 0, north_x, north_y, north_w, 1
                )
                a126.files[ent_id] = raw_ent
                modified_entities = True

            s_idx = sf_r4.find_label(south_trig_scr)
            if s_idx != -1:
                sf_r4.lines[s_idx + 2 : s_idx + 2] = [
                    Line("command", ["StoreBadge", 32804, 2]),
                    Line("command", ["StackPush", 32804]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl_colress_no_badge"]),
                    Line("label", ["lbl_colress_vanilla_start"]),
                ]
            _replace_scr_block(sf_r4, talk_scr, [
                Line("label", [talk_scr]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["ActorSetEyeToEye"]),
                # If player is on the north side (talking to cloned north Colress), run the north mirror flow
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["WorkCmpConst", 32802, y_mid]),
                Line("command", ["VMJumpIf", 0, f"lbl_{tag}_n_talk"]),
                Line("command", ["StoreBadge", 32804, 2]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_colress_vanilla_start"]),
                Line("command", ["VMJump", "lbl_colress_no_badge_talk"]),
            ])

            # Build staggered north-mirrored Crustle awakening & southward scatter animations
            mid_crustle = [cid for cid in crustle_all if cid not in {c[0] for c in crustle_back}]
            north_crustle_all = mid_crustle + north_back_ids
            awaken_cmds: list[Line] = []
            for i, cid in enumerate(north_crustle_all):
                act = f"act_{tag}_cr_q" if i in (0, len(north_crustle_all) - 1) else f"act_{tag}_cr_e"
                awaken_cmds.append(Line("command", ["ActorCmdExec", cid, act]))
                if i % 3 == 2:
                    awaken_cmds.append(Line("command", ["VMSleep", 4]))
            awaken_cmds.append(Line("command", ["ActorCmdWait"]))

            scatter_cmds: list[Line] = []
            for cid in north_back_ids:
                scatter_cmds.append(Line("command", ["ActorCmdExec", cid, f"act_{tag}_cr_s7"]))
            scatter_cmds.append(Line("command", ["VMSleep", 4]))
            for cid in mid_crustle:
                scatter_cmds.append(Line("command", ["ActorCmdExec", cid, f"act_{tag}_cr_s8"]))
            scatter_cmds.append(Line("command", ["ActorCmdWait"]))

            sf_r4.lines.extend([
                Line("label", ["lbl_colress_no_badge"]),
                Line("command", ["ActorCmdExec", colress_npc, f"act_{tag}_s_excl"]),
                Line("command", ["ActorCmdWait"]),
                Line("label", ["lbl_colress_no_badge_talk"]),
                Line("command", ["MsgActorEx", 1024, msg_deny_idx, colress_npc, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["StackPush", 32802]),
                Line("command", ["StackPushConst", south_y]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_colress_no_push"]),
                Line("command", ["ActorCmdExec", 255, "act_colress_push_south"]),
                Line("command", ["ActorCmdWait"]),
                Line("label", ["lbl_colress_no_push"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),

                # North mirror encounter (trigger at north_y right in front of cloned north Colress)
                Line("label", [north_lbl]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["WorkCmpConst", 16566, 3]),
                Line("command", ["VMJumpIf", 1, f"lbl_{tag}_n_done"]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_n_excl"]),
                Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_down"]),
                Line("command", ["ActorCmdWait"]),
                Line("label", [f"lbl_{tag}_n_talk"]),
                Line("command", ["StoreBadge", 32804, 2]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_{tag}_n_battle"]),
                Line("command", ["MsgActorEx", 1024, msg_deny_idx, north_colress_npc, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["StackPush", 32802]),
                Line("command", ["StackPushConst", north_y]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_n_done"]),
                Line("command", ["ActorCmdExec", 255, f"act_{tag}_push_north"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["VMJump", f"lbl_{tag}_n_done"]),

                # Full mirrored Colress Machine + Crustle awakening + southward scatter + battle
                Line("label", [f"lbl_{tag}_n_battle"]),
                Line("command", ["ActorWalkRoute", north_colress_npc, colress_x + 1, col_north_y, 0, 8, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorWalkRoute", 255, colress_x, col_north_y, 0, 8, 1]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_c_west"]),
                Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_east"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["MsgActorEx", 1024, 3, north_colress_npc, 0, 0]),
                Line("command", ["MsgActorEx", 1024, 4, north_colress_npc, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_p_down"]),
                Line("command", ["VMSleep", 4]),
                Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_down"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["PlaySound", 1589]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_c_thump"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["WaitSound"]),
                *awaken_cmds,
                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                *scatter_cmds,
                Line("command", ["ResetScreen"]),
                *[Line("command", ["ActorDelete", cid]) for cid in north_crustle_all],
                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["MsgActorEx", 1024, 6, north_colress_npc, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ChangeMusic", 1238]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_c_west"]),
                Line("command", ["VMSleep", 4]),
                Line("command", ["ActorCmdExec", 255, f"act_{tag}_p_east"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["MsgActorEx", 1024, 7, north_colress_npc, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_c_thump"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["WordSetPlayerName", 0]),
                Line("command", ["MsgActorEx", 1024, 8, north_colress_npc, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["SingleTrainerBattle", 358, 0, 0]),
                Line("command", ["StoreBattleResult", 32784]),
                Line("command", ["StackPush", 32784]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_n_lost"]),
                Line("command", ["DisableTrainer"]),
                Line("command", ["WordSetPlayerName", 0]),
                Line("command", ["MsgActorEx", 1024, 9, north_colress_npc, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["StackPush", 32768]),
                Line("command", ["StackPush", 32769]),
                Line("command", ["WorkSet", 32768, 46]),
                Line("command", ["WorkSet", 32769, 1]),
                Line("command", ["RTCallGlobal", 2805]),
                Line("command", ["StackPop", 32769]),
                Line("command", ["StackPop", 32768]),
                Line("command", ["WordSetPlayerName", 0]),
                Line("command", ["MsgActorEx", 1024, 10, north_colress_npc, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorCmdExec", north_colress_npc, f"act_{tag}_c_leave"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorDelete", north_colress_npc]),
                Line("command", ["WorkSetConst", 16566, 3]),
                Line("command", ["FlagSet", 758]),
                Line("command", ["FlagSet", 757]),
                Line("command", ["FlagReset", 988]),
                Line("command", ["FadeToDefaultMusic"]),
                Line("command", ["VMJump", f"lbl_{tag}_n_done"]),
                Line("label", [f"lbl_{tag}_n_lost"]),
                Line("command", ["EndBattle"]),
                Line("label", [f"lbl_{tag}_n_done"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),

                Line("label", ["act_colress_push_south"]),
                Line("action", ["WalkS8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_push_north"]),
                Line("action", ["WalkN8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_s_excl"]),
                Line("action", ["Exclamation1", 1]),
                Line("action", ["LookDown", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_n_excl"]),
                Line("action", ["Exclamation1", 1]),
                Line("action", ["LookUp", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_c_west"]),
                Line("action", ["LookLeft", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_p_east"]),
                Line("action", ["LookRight", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_p_down"]),
                Line("action", ["LookDown", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_c_thump"]),
                Line("action", ["GhetsisCaneThump", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_cr_q"]),
                Line("action", ["LookUp", 1]),
                Line("action", ["QuestionMark", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_cr_e"]),
                Line("action", ["Exclamation1", 1]),
                Line("action", ["LookUp", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_cr_s7"]),
                Line("action", ["WalkS8F", 7]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_cr_s8"]),
                Line("action", ["WalkS8F", 8]),
                Line("action", ["EndAction", 0]),
                Line("label", [f"act_{tag}_c_leave"]),
                Line("action", ["WalkS8F", 6]),
                Line("action", ["EndAction", 0]),
            ])
            scripts_narc.files[scr_id] = bytes(assemble(sf_r4))
            modified_scripts = True

        _patch_route4_colress(
            ent_id=482, scr_id=652, txt_id=525, colress_npc=15,
            colress_x=430, y_mid=581,
            south_trig_scr="scr4", talk_scr="scr6",
            south_y=584, north_y=578, north_x=427, north_w=7,
            crustle_all=[12, 13, 14, 17, 18, 19, 20, 21, 22, 23, 24],
            crustle_back=[(21, 428, 580), (22, 429, 580), (23, 430, 579), (24, 433, 580)],
            msg_deny_idx=19, tag="r4b2",
        )
    except Exception:
        pass

    try:
        _patch_route4_colress(
            ent_id=497, scr_id=1102, txt_id=540, colress_npc=14,
            colress_x=405, y_mid=575,
            south_trig_scr="scr1", talk_scr="scr3",
            south_y=578, north_y=572, north_x=403, north_w=5,
            crustle_all=[15, 16, 17, 18, 19, 20, 21, 22],
            crustle_back=[(20, 404, 573), (21, 403, 574), (22, 407, 574)],
            msg_deny_idx=20, tag="r4w2",
        )
    except Exception:
        pass

    # Route 5 Charles (z329, s658, init s659, txt 541, ent 498):
    if len(scripts_narc.files) > 659 and scripts_narc.files[658] and scripts_narc.files[659] and a126 is not None:
        FLAG_R5_EAST_HIDE = 2656
        FLAG_R5_WEST_HIDE = 2657
        sf_658 = disassemble(scripts_narc.files[658])
        msg_658_west = _add_story_msg(
            rom,
            541,
            "Whoa, you've got the [c_ff00_#1_6]Bolt Badge[c_ff00_#1_0]![End][NextLine]"
            "Step aside, everyone--Charles has[NextLine]a challenger!",
        )
        # Ensure vanilla east-side victory (FlagSet 760) also sets both crowd hide flags
        for i_760 in range(len(sf_658.lines)):
            if sf_658.lines[i_760].type == "command" and sf_658.lines[i_760].parts == ["FlagSet", 760]:
                sf_658.lines[i_760 + 1 : i_760 + 1] = [
                    Line("command", ["FlagSet", FLAG_R5_EAST_HIDE]),
                    Line("command", ["FlagSet", FLAG_R5_WEST_HIDE]),
                ]
                break

        next_scr_658 = (max(sf_658.script_links.keys()) + 1) if sf_658.script_links else 0
        scr_w_charles_idx = next_scr_658
        scr_w_n9_idx = next_scr_658 + 1
        scr_w_spec_idx = next_scr_658 + 2
        sf_658.script_links[scr_w_charles_idx] = f"scr{scr_w_charles_idx}"
        sf_658.script_links[scr_w_n9_idx] = f"scr{scr_w_n9_idx}"
        sf_658.script_links[scr_w_spec_idx] = f"scr{scr_w_spec_idx}"

        # Mirrored west-side positions for cloned N24..N33 (corresponding 1:1 to vanilla N8..N17)
        mirrored_r5 = (
            (8, 24, 339, 433, 2, scr_w_charles_idx + 1),
            (9, 25, 337, 433, 3, scr_w_n9_idx + 1),
            (10, 26, 336, 434, 3, scr_w_spec_idx + 1),
            (11, 27, 340, 436, 0, scr_w_spec_idx + 1),
            (12, 28, 339, 436, 0, scr_w_spec_idx + 1),
            (13, 29, 342, 431, 2, scr_w_spec_idx + 1),
            (14, 30, 343, 432, 2, scr_w_spec_idx + 1),
            (15, 31, 343, 433, 2, scr_w_spec_idx + 1),
            (16, 32, 342, 434, 2, scr_w_spec_idx + 1),
            (17, 33, 341, 435, 2, scr_w_spec_idx + 1),
        )

        sf_658.lines.extend([
            # Mirrored Charles (N24) talk script
            Line("label", [f"scr{scr_w_charles_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["StoreBadge", 32804, 3]),
            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_658_w_battle"]),
            Line("command", ["MsgActorVersioned", 1024, 0, 10, 24, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["ActorCmdExec", 24, "act_658_w_look_left"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            # Mirrored Blue-hair (N25) talk script (normal spectator line - talk directly to Charles N24 to battle)
            Line("label", [f"scr{scr_w_n9_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["MsgActor", 1024, 20, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            # Mirrored spectators & backpackers (N26..N33) talk script
            Line("label", [f"scr{scr_w_spec_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["MsgActor", 1024, 26, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            # West-side Charles battle & clean crowd dispersal
            Line("label", ["lbl_658_w_battle"]),
            Line("command", ["MsgActorVersioned", 1024, 4, 14, 24, 0, 0]),
            Line("command", ["YesNoWin", 32784]),
            Line("command", ["StackPush", 32784]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_658_w_decline"]),
            Line("command", ["WorkSetConst", 32809, 0]),
            Line("command", ["StorePartyCountMore", 32809, 2]),
            Line("command", ["StackPush", 32809]),
            Line("command", ["StackPushConst", 3]),
            Line("command", ["StackCmp", 0]),
            Line("command", ["VMJumpIf", 255, "lbl_658_w_go"]),
            Line("command", ["MsgActorVersioned", 1024, 6, 16, 24, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["VMJump", "lbl_658_w_end"]),
            Line("label", ["lbl_658_w_go"]),
            Line("command", ["MsgActorVersioned", 1024, 5, 15, 24, 0, 0]),
            Line("command", ["MsgActorClose"]),
            # Pre-battle positioning: N25 (Ace Trainer) steps north to (337,432) and N26 steps south
            # to (336,435) to clear the y=433 lane; player walks to (338,433) facing Charles (N24)
            Line("command", ["ActorCmdExec", 25, "act_658_w_n25_clear"]),
            Line("command", ["ActorCmdExec", 26, "act_658_w_n26_clear"]),
            Line("command", ["ActorWalkRoute", 255, 338, 433, 0, 8, 3]),
            Line("command", ["ActorCmdExec", 24, "act_658_w_look_left"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["StoreVersion", 32803]),
            Line("command", ["WorkCmpConst", 32803, 22]),
            Line("command", ["VMJumpIf", 1, "lbl_658_w_b_w2"]),
            Line("command", ["SingleTrainerBattle", 339, 0, 0]),
            Line("command", ["VMJump", "lbl_658_w_b_res"]),
            Line("label", ["lbl_658_w_b_w2"]),
            Line("command", ["SingleTrainerBattle", 340, 0, 0]),
            Line("label", ["lbl_658_w_b_res"]),
            Line("command", ["StoreBattleResult", 32784]),
            Line("command", ["StackPush", 32784]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_658_w_lost"]),
            Line("command", ["DisableTrainer"]),
            Line("command", ["MsgActorVersioned", 1024, 8, 18, 24, 0, 0]),
            Line("command", ["MsgActorClose"]),
            # Player steps aside south to (338,434) looking up so Charles can speed off left to Driftveil
            Line("command", ["ActorCmdExec", 255, "act_658_w_p_aside"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["ActorWalkRoute", 24, 338, 433, 0, 6, 2]),
            Line("command", ["ActorCmdWait"]),
            # Charles's parting line
            Line("command", ["MsgActorVersioned", 1024, 9, 19, 24, 0, 0]),
            Line("command", ["MsgActorClose"]),
            # Charles zooms west (left) toward Driftveil Drawbridge while player & crowd watch left
            Line("command", ["ActorCmdExec", 24, "act5_76"]),
            Line("command", ["VMSleep", 14]),
            Line("command", ["ActorCmdExec", 255, "act5_77"]),
            Line("command", ["ActorCmdExec", 25, "act5_77"]),
            Line("command", ["ActorCmdExec", 26, "act5_77"]),
            Line("command", ["ActorCmdExec", 29, "act5_77"]),
            Line("command", ["ActorCmdExec", 30, "act5_77"]),
            Line("command", ["ActorCmdExec", 31, "act5_77"]),
            Line("command", ["ActorCmdExec", 32, "act5_77"]),
            Line("command", ["ActorCmdExec", 33, "act5_77"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["VMSleep", 20]),
            # Ace Trainer (N25) walks directly in front of player at (338,433) facing south to congratulate
            Line("command", ["ActorWalkRoute", 25, 338, 433, 0, 8, 1]),
            Line("command", ["ActorCmdExec", 255, "act5_60"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["MsgActorEx", 1024, 67, 25, 0, 0]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["MsgMulti", 68, 3, 3, 1]),
            Line("command", ["VMSleep", 10]),
            Line("command", ["MsgMulti", 69, 20, 13, 2]),
            Line("command", ["VMSleep", 10]),
            Line("command", ["MsgMulti", 70, 5, 20, 3]),
            Line("command", ["VMSleep", 30]),
            Line("command", ["MsgWinCloseNo", 1]),
            Line("command", ["VMSleep", 5]),
            Line("command", ["MsgWinCloseNo", 2]),
            Line("command", ["VMSleep", 5]),
            Line("command", ["MsgWinCloseNo", 3]),
            # Clean crowd dispersal: west-side NPCs walk west down open road; east/south NPCs walk east
            Line("command", ["ActorCmdExec", 25, "act_658_w_disp_w6"]),
            Line("command", ["ActorCmdExec", 26, "act_658_w_disp_nw6"]),
            Line("command", ["ActorCmdExec", 27, "act_658_w_disp_se6"]),
            Line("command", ["ActorCmdExec", 28, "act_658_w_disp_se6"]),
            Line("command", ["ActorCmdExec", 29, "act_658_w_disp_e6"]),
            Line("command", ["ActorCmdExec", 30, "act_658_w_disp_e6"]),
            Line("command", ["ActorCmdExec", 31, "act_658_w_disp_e6"]),
            Line("command", ["ActorCmdExec", 32, "act_658_w_disp_e6"]),
            Line("command", ["ActorCmdExec", 33, "act_658_w_disp_e6"]),
            Line("command", ["VMSleep", 30]),
            Line("command", ["FadeScreen", 3, 0, 16, 4]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["ResetScreen"]),
            *[Line("command", ["ActorDelete", nid]) for nid in range(24, 34)],
            Line("command", ["FlagSet", 760]),
            Line("command", ["FlagSet", FLAG_R5_EAST_HIDE]),
            Line("command", ["FlagSet", FLAG_R5_WEST_HIDE]),
            Line("command", ["VMSleep", 30]),
            Line("command", ["FadeScreen", 3, 16, 0, 4]),
            Line("command", ["ResetScreen"]),
            Line("command", ["VMJump", "lbl_658_w_end"]),
            Line("label", ["lbl_658_w_lost"]),
            Line("command", ["EndBattle"]),
            Line("command", ["VMJump", "lbl_658_w_end"]),
            Line("label", ["lbl_658_w_decline"]),
            Line("command", ["MsgActorClose"]),
            Line("label", ["lbl_658_w_end"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["act_658_w_look_left"]),
            Line("action", ["LookLeft", 1]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_n25_clear"]),
            Line("action", ["WalkN8F", 1]),
            Line("action", ["LookDown", 1]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_n26_clear"]),
            Line("action", ["WalkS8F", 1]),
            Line("action", ["LookUp", 1]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_p_aside"]),
            Line("action", ["WalkS8F", 1]),
            Line("action", ["LookUp", 1]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_disp_w6"]),
            Line("action", ["WalkW8F", 6]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_disp_nw6"]),
            Line("action", ["WalkN8F", 1]),
            Line("action", ["WalkW8F", 6]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_disp_se6"]),
            Line("action", ["WalkS8F", 1]),
            Line("action", ["WalkE8F", 6]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_658_w_disp_e6"]),
            Line("action", ["WalkE8F", 6]),
            Line("action", ["EndAction", 0]),
        ])

        scripts_narc.files[658] = bytes(assemble(sf_658))

        # Patch ent498: update N8..N17 hide flag to FLAG_R5_EAST_HIDE and clone N24..N33 with FLAG_R5_WEST_HIDE
        ba_498 = bytearray(a126.files[498])
        sz_498, nf_498, nn_498, nw_498, nt_498 = struct.unpack_from("<IBBBB", ba_498, 0)
        npc_base_498 = 8 + nf_498 * 20
        clones_498 = bytearray()
        for src_id, dst_id, mx, my, mdir, mscr in mirrored_r5:
            src_off = npc_base_498 + src_id * 36
            rec = bytearray(ba_498[src_off : src_off + 36])
            # Update original east-side NPC hide flag
            struct.pack_into("<H", ba_498, src_off + 8, FLAG_R5_EAST_HIDE)
            # Configure mirrored west-side clone
            struct.pack_into("<H", rec, 0, dst_id)
            struct.pack_into("<H", rec, 8, FLAG_R5_WEST_HIDE)
            struct.pack_into("<H", rec, 10, mscr)
            struct.pack_into("<H", rec, 12, mdir)
            struct.pack_into("<H", rec, 28, mx)
            struct.pack_into("<H", rec, 30, my)
            clones_498.extend(rec)
        ins_off_498 = npc_base_498 + nn_498 * 36
        new_498 = bytearray(ba_498[:ins_off_498]) + clones_498 + ba_498[ins_off_498:]
        struct.pack_into("<I", new_498, 0, sz_498 + len(clones_498))
        new_498[5] = nn_498 + len(mirrored_r5)
        a126.files[498] = bytes(new_498)
        modified_scripts = True
        modified_entities = True

    try:
        sf_390 = disassemble(scripts_narc.files[390])
        scr0_idx = sf_390.find_label("scr0")
        scr1_idx = sf_390.find_label("scr1")
        cc_gate_cmd = Line("command", ["StoreBadge", 32804, 4])
        if scr0_idx != -1 and scr1_idx != -1:
            _fs_on = bool(options.get("faster_story", False))
            _n_skip = [
                Line("command", ["FlagSet", 789]),
                Line("command", ["WorkSetConst", 16595, 1]),
            ] if _fs_on else []
            sf_390.lines[scr0_idx + 1 : scr1_idx] = [
                *_n_skip,
                cc_gate_cmd,
                Line("command", ["StackPush", 32804]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_no_quake"]),
                Line("command", ["WorkSetConst", 16594, 1]),
                Line("command", ["VMHalt"]),
                Line("label", ["lbl_no_quake"]),
                Line("command", ["FlagReset", 788]),
                Line("command", ["FlagReset", 962]),
                Line("command", ["WorkSetConst", 16594, 1]),
                Line("command", ["VMHalt"]),
            ]
            # Disperse Bianca (13) across bridge and Workers (12, 14) offscreen when talking with Quake Badge
            msg_b1 = 14
            msg_b2 = 15
            msg_stone_deny = 16
            msg_stairs_deny = 17
            msg_north_allow = 18
            cc_req_txt = "[c_ff00_#1_6]Quake Badge[c_ff00_#1_0]"
            cc_narc = _get_story_n03(rom, NARC)
            if cc_narc is not None:
                from .text import decode, encode, insert_line
                cc_t = decode(cc_narc.files[253])
                msg_b1 = len(cc_t[0])
                msg_b2 = msg_b1 + 1
                msg_stone_deny = msg_b1 + 2
                msg_stairs_deny = msg_b1 + 3
                msg_north_allow = msg_b1 + 4
                insert_line(cc_t, 0, msg_b1, "Thanks for waiting--looks like the[NextLine]bridge is finished being repaired now![End]")
                insert_line(cc_t, 0, msg_b2, "I'm going further in--see you later![End]")
                insert_line(
                    cc_t, 0, msg_stone_deny,
                    "Whoa, hands off this floating stone![End][NextLine]"
                    "We're still repairing the bridge,[NextLine]so this shortcut is closed off.[End][NextLine]"
                    f"Come back with the {cc_req_txt}!",
                )
                insert_line(
                    cc_t, 0, msg_stairs_deny,
                    "Hold on! The lower floor is closed[NextLine]while we're repairing the bridge![End][NextLine]"
                    f"Come back once you have the[NextLine]{cc_req_txt}!",
                )
                insert_line(
                    cc_t, 0, msg_north_allow,
                    f"Oh, you have the {cc_req_txt}![End][NextLine]"
                    "All clear--the cave is open again![NextLine]Go on right ahead!",
                )
                cc_narc.files[253] = encode(cc_t)
                _save_story_n03(rom, cc_narc)

            for talk_lbl in ("scr4", "scr5"):
                t_idx = sf_390.find_label(talk_lbl)
                if t_idx != -1:
                    sf_390.lines[t_idx + 1 : t_idx + 1] = [
                        cc_gate_cmd,
                        Line("command", ["WorkCmpConst", 32804, 1]),
                        Line("command", ["VMJumpIf", 1, "lbl_disp_390"]),
                    ]

            # Two additional Workers on the northern/Mistralton side of Chargestone Cave 1F:
            w_stone_idx = 16
            w_stairs_idx = 17
            if a126 is not None and len(a126.files) > 244:
                f244 = bytearray(a126.files[244])
                nf244 = f244[4]
                nn244 = f244[5]
                nw244 = f244[6]
                nt244 = f244[7]
                if nn244 > 14:
                    npc14_off = 8 + 20 * nf244 + 36 * 14
                    f244[npc14_off + 4 : npc14_off + 6] = (0).to_bytes(2, "little")

                w_stone_idx = nn244
                w_stairs_idx = nn244 + 1
                next_scr_idx = (max(sf_390.script_links.keys()) + 1) if sf_390.script_links else 0
                stone_talk_idx = next_scr_idx
                stairs_talk_idx = next_scr_idx + 1
                stairs_trig_idx = next_scr_idx + 2
                sf_390.script_links[stone_talk_idx] = f"scr{stone_talk_idx}"
                sf_390.script_links[stairs_talk_idx] = f"scr{stairs_talk_idx}"
                sf_390.script_links[stairs_trig_idx] = f"scr{stairs_trig_idx}"

                sz244 = struct.unpack_from("<I", f244, 0)[0]
                npc_tail = 8 + 20 * nf244 + 36 * nn244

                w_stone = bytearray(36)
                struct.pack_into("<6H", w_stone, 0, w_stone_idx, 155, 0, 0, 962, stone_talk_idx + 1)
                struct.pack_into("<H", w_stone, 12, 3)  # dir=3 (East, facing approaching player)
                struct.pack_into("<2H", w_stone, 28, 41, 12)

                w_stairs = bytearray(36)
                struct.pack_into("<6H", w_stairs, 0, w_stairs_idx, 155, 0, 0, 962, stairs_talk_idx + 1)
                struct.pack_into("<H", w_stairs, 12, 3)  # dir=3 (East, facing approaching player)
                struct.pack_into("<2H", w_stairs, 28, 56, 5)
                struct.pack_into("<i", w_stairs, 32, 65536)  # z=1 plateau elevation (matches player height so actor is solid)

                f244 = bytearray(f244[:npc_tail]) + w_stone + w_stairs + f244[npc_tail:]
                nn244 += 2
                sz244 += 72

                trig_tail = 8 + 20 * nf244 + 36 * nn244 + 20 * nw244 + 22 * nt244
                t_stairs = bytearray(22)
                struct.pack_into("<4H", t_stairs, 0, stairs_trig_idx + 1, 0, 16759, 0)
                struct.pack_into("<4H", t_stairs, 10, 57, 5, 1, 1)

                f244 = bytearray(f244[:trig_tail]) + t_stairs + f244[trig_tail:]
                nt244 += 1
                sz244 += 22
                struct.pack_into("<I", f244, 0, sz244)
                f244[5] = nn244
                f244[7] = nt244
                a126.files[244] = bytes(f244)
                modified_entities = True

                sf_390.lines.extend([
                    # Worker #1 (Electric stone at (41, 12)): talk script
                    Line("label", [f"scr{stone_talk_idx}"]),
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["ActorSetEyeToEye"]),
                    cc_gate_cmd,
                    Line("command", ["WorkCmpConst", 32804, 1]),
                    Line("command", ["VMJumpIf", 1, "lbl_cc_stone_allow"]),
                    Line("command", ["MsgActorEx", 1024, msg_stone_deny, w_stone_idx, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                    Line("label", ["lbl_cc_stone_allow"]),
                    Line("command", ["MsgActorEx", 1024, msg_north_allow, w_stone_idx, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["FadeScreen", 3, 0, 16, 4]),
                    Line("command", ["ResetScreen"]),
                    Line("command", ["PlaySound", 1350]),
                    Line("command", ["FlagSet", 788]),
                    Line("command", ["FlagSet", 962]),
                    Line("command", ["WorkSetConst", 16759, 1]),
                    Line("command", ["ActorDelete", w_stone_idx]),
                    Line("command", ["ActorDelete", w_stairs_idx]),
                    Line("command", ["ActorDelete", 12]),
                    Line("command", ["ActorDelete", 13]),
                    Line("command", ["ActorDelete", 14]),
                    Line("command", ["VMSleep", 8]),
                    Line("command", ["FadeScreen", 3, 16, 0, 4]),
                    Line("command", ["ResetScreen"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),

                    # Worker #2 (North stairs at (55, 5)): talk script
                    Line("label", [f"scr{stairs_talk_idx}"]),
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["ActorSetEyeToEye"]),
                    cc_gate_cmd,
                    Line("command", ["WorkCmpConst", 32804, 1]),
                    Line("command", ["VMJumpIf", 1, "lbl_cc_stairs_allow"]),
                    Line("command", ["MsgActorEx", 1024, msg_stairs_deny, w_stairs_idx, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),

                    # Worker #2 (North stairs): 1x1 trigger at (55, 6) with standard roadblock cutscene
                    Line("label", [f"scr{stairs_trig_idx}"]),
                    Line("command", ["StackPushFlag", 962]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl_cc_stairs_t_active"]),
                    Line("command", ["WorkSetConst", 16759, 1]),
                    Line("command", ["VMHalt"]),
                    Line("label", ["lbl_cc_stairs_t_active"]),
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorCmdExec", w_stairs_idx, "act_cc_excl"]),
                    Line("command", ["ActorCmdWait"]),
                    Line("command", ["ActorCmdExec", w_stairs_idx, "act_cc_look_r"]),
                    Line("command", ["ActorCmdExec", 255, "act_cc_look_l"]),
                    Line("command", ["ActorCmdWait"]),
                    cc_gate_cmd,
                    Line("command", ["WorkCmpConst", 32804, 1]),
                    Line("command", ["VMJumpIf", 1, "lbl_cc_stairs_allow"]),
                    Line("command", ["MsgActorEx", 1024, msg_stairs_deny, w_stairs_idx, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["ActorCmdExec", 255, "act_cc_push_e"]),
                    Line("command", ["ActorCmdWait"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),

                    Line("label", ["lbl_cc_stairs_allow"]),
                    Line("command", ["MsgActorEx", 1024, msg_north_allow, w_stairs_idx, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["FadeScreen", 3, 0, 16, 4]),
                    Line("command", ["ResetScreen"]),
                    Line("command", ["PlaySound", 1350]),
                    Line("command", ["FlagSet", 788]),
                    Line("command", ["FlagSet", 962]),
                    Line("command", ["WorkSetConst", 16759, 1]),
                    Line("command", ["ActorDelete", w_stairs_idx]),
                    Line("command", ["ActorDelete", w_stone_idx]),
                    Line("command", ["ActorDelete", 12]),
                    Line("command", ["ActorDelete", 13]),
                    Line("command", ["ActorDelete", 14]),
                    Line("command", ["VMSleep", 8]),
                    Line("command", ["FadeScreen", 3, 16, 0, 4]),
                    Line("command", ["ResetScreen"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),

                    Line("label", ["act_cc_excl"]),
                    Line("action", ["Exclamation1", 1]),
                    Line("action", ["EndAction", 0]),
                    Line("label", ["act_cc_look_r"]),
                    Line("action", ["LookRight", 1]),
                    Line("action", ["EndAction", 0]),
                    Line("label", ["act_cc_look_l"]),
                    Line("action", ["LookLeft", 1]),
                    Line("action", ["EndAction", 0]),
                    Line("label", ["act_cc_push_e"]),
                    Line("action", ["WalkE8F", 1]),
                    Line("action", ["EndAction", 0]),
                ])

            sf_390.lines.extend([
                Line("label", ["lbl_disp_390"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["ActorSetEyeToEye"]),
                Line("command", ["MsgActorEx", 1024, msg_b1, 13, 0, 0]),
                Line("command", ["MsgActorEx", 1024, msg_b2, 13, 0, 0]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["PlaySound", 1350]),
                Line("command", ["ActorDelete", 13]),
                Line("command", ["ActorDelete", 12]),
                Line("command", ["ActorDelete", 14]),
                Line("command", ["ActorDelete", w_stone_idx]),
                Line("command", ["ActorDelete", w_stairs_idx]),
                Line("command", ["FlagSet", 788]),
                Line("command", ["FlagSet", 962]),
                Line("command", ["WorkSetConst", 16594, 1]),
                Line("command", ["WorkSetConst", 16759, 1]),
                Line("command", ["VMSleep", 8]),
                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
                Line("label", ["act_390_p_left"]),
                Line("action", ["WalkW8F", 1]),
                Line("action", ["TurnS8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_390_p_step_look"]),
                Line("action", ["WalkW8F", 1]),
                Line("action", ["TurnE8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_390_p_east_look"]),
                Line("action", ["WalkE8F", 1]),
                Line("action", ["TurnW8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_390_bianca"]),
                Line("action", ["WalkS8F", 4]),
                Line("action", ["WalkE8F", 10]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_390_w12"]),
                Line("action", ["WalkN8F", 7]),
                Line("action", ["WalkW8F", 1]),
                Line("action", ["WalkN8F", 4]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_390_w14"]),
                Line("action", ["WalkS8F", 1]),
                Line("action", ["WalkE8F", 10]),
                Line("action", ["EndAction", 0]),
            ])
            scripts_narc.files[390] = bytes(assemble(sf_390))
            modified_scripts = True
    except Exception:
        pass

    try:
        sf_222 = disassemble(scripts_narc.files[222])
        # Remove Skyla/Juniper/Bianca Cargo Service cutscene (scr2) so it never flies without Jet Badge
        scr2_idx = sf_222.find_label("scr2")
        if scr2_idx != -1 and sf_222.find_label("lbl3_25") != -1:
            sf_222.lines[scr2_idx + 1 : scr2_idx + 1] = [
                Line("command", ["ActorPauseAll"]),
                Line("command", ["FlagSet", 767]),
                Line("command", ["FlagSet", 768]),
                Line("command", ["FlagSet", 769]),
                Line("command", ["VMJump", "lbl3_25"]),
            ]
        # Skip Lentimas arrival cutscene state when flying via Pilot (sub52)
        sub52_idx = sf_222.find_label("sub52")
        if sub52_idx != -1:
            for i in range(sub52_idx, min(sub52_idx + 12, len(sf_222.lines))):
                if sf_222.lines[i].type == "command" and sf_222.lines[i].parts[0] == "MapChangeCore":
                    sf_222.lines[i:i] = [
                        Line("command", ["FlagSet", 776]),
                        Line("command", ["FlagSet", 777]),
                        Line("command", ["WorkSetConst", 16587, 2]),
                        Line("command", ["WorkSetConst", 16672, 1]),
                        Line("command", ["HollowRivalSetValue", 3, 4]),
                        Line("command", ["HollowRivalSetValue", 0, 4]),
                    ]
                    break
        scr5_idx = sf_222.find_label("scr5")
        if scr5_idx != -1:
            for i in range(scr5_idx, scr5_idx + 10):
                if sf_222.lines[i].type == "command" and sf_222.lines[i].parts == ["StackPush", 16587]:
                    sf_222.lines[i:i+4] = [
                        Line("command", ["StoreBadge", 32804, 5]),
                        Line("command", ["WorkCmpConst", 32804, 1]),
                        Line("command", ["VMJumpIf", 1, "lbl6_45"]),
                    ]
                    break
        if skip_cinematics:
            sf_222.lines = [
                l for l in sf_222.lines
                if not (l.type == "command" and l.parts == ["Call3DDemo", 24, 0])
            ]
        scripts_narc.files[222] = bytes(assemble(sf_222))
        modified_scripts = True
    except Exception:
        pass

    # Keep Skyla (767) and Juniper (768) out of Cargo Service after Mistralton runway (Script 214 scr5)
    try:
        sf_214 = disassemble(scripts_narc.files[214])
        changed_214 = False
        scr5_214 = sf_214.find_label("scr5")
        if scr5_214 != -1:
            for i in range(scr5_214, min(scr5_214 + 65, len(sf_214.lines))):
                if sf_214.lines[i].type == "command" and sf_214.lines[i].parts in (["FlagReset", 767], ["FlagReset", 768]):
                    sf_214.lines[i] = Line("command", ["FlagSet", sf_214.lines[i].parts[1]])
                    changed_214 = True
        if changed_214:
            scripts_narc.files[214] = bytes(assemble(sf_214))
            modified_scripts = True
    except Exception:
        pass

    # Celestial Tower 1F Juniper (Script 676 scr1) fixes
    try:
        if len(scripts_narc.files) > 676 and scripts_narc.files[676]:
            sf_676 = disassemble(scripts_narc.files[676])
            scr1_676 = sf_676.find_label("scr1")
            if scr1_676 != -1:
                for i in range(scr1_676, min(scr1_676 + 15, len(sf_676.lines))):
                    if sf_676.lines[i].type == "command" and sf_676.lines[i].parts == ["StoreBadge", 32776, 5]:
                        sf_676.lines[i] = Line("command", ["FlagGet", 1675, 32776])
                        break
                for i in range(scr1_676, min(scr1_676 + 15, len(sf_676.lines))):
                    if sf_676.lines[i].type == "command" and sf_676.lines[i].parts == ["StackPush", 16578]:
                        # If Skyla is defeated, jump straight to departure block else if Flag 1711 == 0, jump to pre-Skyla gift
                        sf_676.lines[i : i + 4] = [
                            Line("command", ["WorkCmpConst", 32776, 1]),
                            Line("command", ["VMJumpIf", 1, "lbl_676_depart"]),
                            Line("command", ["FlagGet", 2289, 32776]),
                            Line("command", ["WorkCmpConst", 32776, 1]),
                            Line("command", ["VMJumpIf", 1, "lbl_676_depart"]),
                            Line("command", ["FlagGet", 1711, 32776]),
                            Line("command", ["WorkCmpConst", 32776, 0]),
                            Line("command", ["VMJumpIf", 1, "lbl_676_give_gift"]),
                            Line("command", ["VMJump", "lbl_676_wait_msg"]),
                            Line("label", ["lbl_676_give_gift"]),
                        ]
                        # Only increment 16578 if it was 1
                        for j in range(i + 10, min(i + 40, len(sf_676.lines))):
                            if sf_676.lines[j].type == "command" and sf_676.lines[j].parts == ["WorkAdd", 16578, 1]:
                                sf_676.lines[j : j + 1] = [
                                    Line("command", ["StackPush", 16578]),
                                    Line("command", ["StackPushConst", 1]),
                                    Line("command", ["StackCmp", 1]),
                                    Line("command", ["VMJumpIf", 255, "lbl_676_no_inc"]),
                                    Line("command", ["WorkAdd", 16578, 1]),
                                    Line("label", ["lbl_676_no_inc"]),
                                ]
                                break
                        # Mark departure block right after VMJumpIf 255, lbl2_4
                        for k in range(i + 10, min(i + 60, len(sf_676.lines))):
                            if sf_676.lines[k].type == "command" and sf_676.lines[k].parts == ["StackCmp", 7]:
                                if k + 1 < len(sf_676.lines) and sf_676.lines[k + 1].parts[:2] == ["VMJumpIf", 255]:
                                    sf_676.lines.insert(k + 2, Line("label", ["lbl_676_depart"]))
                                    break
                        # Skip duplicate Flag 1711 RTCallGlobal 2805 in departure block if Flag 1711 is already set
                        dep_idx = sf_676.find_label("lbl_676_depart")
                        if dep_idx != -1:
                            for k in range(dep_idx, min(dep_idx + 60, len(sf_676.lines))):
                                if sf_676.lines[k].type == "command" and sf_676.lines[k].parts == ["FlagSet", 1711]:
                                    start_g = k - 2 if k >= 2 and sf_676.lines[k - 2].parts == ["StackPush", 32768] else k
                                    sf_676.lines[start_g:start_g] = [
                                        Line("command", ["FlagGet", 1711, 32776]),
                                        Line("command", ["WorkCmpConst", 32776, 1]),
                                        Line("command", ["VMJumpIf", 1, "lbl_676_skip_dup_gift"]),
                                    ]
                                    for m in range(start_g + 4, min(start_g + 16, len(sf_676.lines))):
                                        if sf_676.lines[m].type == "command" and sf_676.lines[m].parts == ["StackPop", 32768]:
                                            sf_676.lines.insert(m + 1, Line("label", ["lbl_676_skip_dup_gift"]))
                                            break
                                    break
                        lbl2_4_idx = sf_676.find_label("lbl2_4")
                        if lbl2_4_idx != -1:
                            for k in range(lbl2_4_idx, min(lbl2_4_idx + 10, len(sf_676.lines))):
                                if sf_676.lines[k].type == "command" and sf_676.lines[k].parts[:2] == ["VMJumpIf", 255]:
                                    sf_676.lines[k] = Line("command", ["VMJumpIf", 255, "lbl_676_wait_msg"])
                                    sf_676.lines.insert(k + 1, Line("label", ["lbl_676_wait_msg"]))
                                    break
                        scripts_narc.files[676] = bytes(assemble(sf_676))
                        modified_scripts = True
                        break
    except Exception:
        pass

    # Lentimas Town (z458, s916): keep plane flight gate (scr7) & 3D demo skip here
    # (the arrival cutscene scr0/scr8 skip lives in patch/faster_story.py under faster_story)
    try:
        sf_916 = disassemble(scripts_narc.files[916])
        if skip_cinematics:
            sf_916.lines, _ = _skip_demo_with_fade(sf_916.lines, {25})
        # Lentimas -> Mistralton plane (z458, s916 scr7, txt 657): require Jet Badge bidirectionally
        scr7_916 = sf_916.find_label("scr7")
        if scr7_916 != -1:
            msg_916_deny = _add_story_msg(
                rom,
                657,
                (
                    "This cargo plane flies back to[NextLine]Mistralton City![End][NextLine]"
                    "To board passenger flights, you'll[NextLine]need the [c_ff00_#1_6]Jet Badge[c_ff00_#1_0]!"
                ),
            )
            sf_916.lines[scr7_916 + 4 : scr7_916 + 4] = [
                Line("command", ["StoreBadge", 32804, 5]),
                Line("command", ["StackPush", 32804]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_916_no_fly"]),
            ]
            sf_916.lines.extend([
                Line("label", ["lbl_916_no_fly"]),
                Line("command", ["MsgActorEx", 1024, msg_916_deny, 7, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
        scripts_narc.files[916] = bytes(assemble(sf_916))
        modified_scripts = True
    except Exception:
        pass

    # Reversal Mountain (B2 s1066/s1067/f312/txt321 & W2 s1078/s1079/f318/txt327):
    for rev_sid, rev_lsid, rev_eid, rev_tid in ((1066, 1067, 312, 321), (1078, 1079, 318, 327)):
        try:
            if len(scripts_narc.files) > rev_lsid and scripts_narc.files[rev_sid]:
                sf_rev = disassemble(scripts_narc.files[rev_sid])
                scr0_rev = sf_rev.find_label("scr0")
                if scr0_rev != -1:
                    sf_rev.lines[scr0_rev + 1 : scr0_rev + 1] = [
                        Line("command", ["StackPush", 16672]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, f"lbl_rev_{rev_sid}_ok"]),
                        Line("command", ["WorkSetConst", 16672, 1]),
                        Line("command", ["FlagReset", 959]),
                        Line("label", [f"lbl_rev_{rev_sid}_ok"]),
                    ]
                # Update text 321/327 and wire Yes/No decline in scr2 (first-time Msg 2 & returning Msg 18)
                decline_msg_id = _add_story_msg(
                    rom,
                    rev_tid,
                    "Bianca: Oh, that's totally fine![NextLine]I'll head on ahead then--good luck!",
                )
                try:
                    a003_rev = _get_story_n03(rom, NARC)
                    t_rev = decode(a003_rev.files[rev_tid])
                    if t_rev and len(t_rev[0]) > 18:
                        t_rev[0][2].line = (
                            "Um, you know what?[End][NextLine]"
                            "There's something I want to investigate[NextLine]"
                            "here in Reversal Mountain.[End][NextLine]"
                            "Could you come with me? Please?"
                        )
                        t_rev[0][18].line = (
                            "There's still something I want to[NextLine]"
                            "look for in Reversal Mountain.[End][NextLine]"
                            "Want to team up again?"
                        )
                        a003_rev.files[rev_tid] = encode(t_rev)
                        _save_story_n03(rom, a003_rev)
                except Exception:
                    pass

                scr2_rev = sf_rev.find_label("scr2")
                if scr2_rev != -1:
                    e2_rev = next(
                        (k for k in range(scr2_rev + 1, len(sf_rev.lines))
                         if sf_rev.lines[k].type == "label" and str(sf_rev.lines[k].parts[0]).startswith(("scr", "sub", "act"))),
                        len(sf_rev.lines),
                    )
                    decline_lbl = f"lbl_rev_{rev_sid}_decline"
                    # Insert YesNoWin after Msg 2 (first time) and Msg 18 (returning)
                    for target_msg in (["MsgActorEx", 1024, 2, 13, 0, 0], ["MsgActorEx", 1024, 18, 13, 0, 0]):
                        p_tm = next((i for i in range(scr2_rev, e2_rev) if sf_rev.lines[i].type == "command" and sf_rev.lines[i].parts == target_msg), -1)
                        if p_tm != -1:
                            yn_block = [
                                Line("command", ["YesNoWin", 32784]),
                                Line("command", ["StackPush", 32784]),
                                Line("command", ["StackPushConst", 0]),
                                Line("command", ["StackCmp", 1]),
                                Line("command", ["VMJumpIf", 255, decline_lbl]),
                            ]
                            sf_rev.lines[p_tm + 1 : p_tm + 1] = yn_block
                            e2_rev += len(yn_block)
                    # Neutralize blind player step (ActorCmdExec 255, act3_7) and replace hardcoded
                    meet_sub = f"sub_rev_{rev_sid}_meet"
                    for k in range(scr2_rev, e2_rev):
                        if sf_rev.lines[k].type == "command" and sf_rev.lines[k].parts == ["ActorCmdExec", 255, "act3_7"]:
                            sf_rev.lines[k] = Line("command", ["VMNop"])
                        elif sf_rev.lines[k].type == "command" and sf_rev.lines[k].parts == ["ActorCmdExec", 13, "act3_6"]:
                            sf_rev.lines[k] = Line("command", ["VMCall", meet_sub])
                            if k + 1 < e2_rev and sf_rev.lines[k + 1].type == "command" and sf_rev.lines[k + 1].parts == ["ActorCmdWait"]:
                                sf_rev.lines[k + 1] = Line("command", ["VMNop"])
                    # Append decline handler + multi-angle meet subroutine at end of scr2 (right before e2_rev)
                    decline_block = [
                        Line("label", [decline_lbl]),
                        Line("command", ["MsgActorEx", 1024, decline_msg_id, 13, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgWinCloseAll"]),
                        Line("command", ["PlayerGetGPos", 32801, 32802]),
                        Line("command", ["WorkCmpConst", 32801, 10]),
                        Line("command", ["VMJumpIf", 0, f"lbl_rev_{rev_sid}_dec_walk"]),
                        Line("command", ["ActorCmdExec", 255, f"act_rev_{rev_sid}_p_aside"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("label", [f"lbl_rev_{rev_sid}_dec_walk"]),
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_b_exit"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["FadeScreen", 3, 0, 16, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["ActorDelete", 13]),
                        Line("command", ["FadeScreen", 3, 16, 0, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["FlagSet", 427]),
                        Line("command", ["WorkSetConst", 16672, 3]),
                        Line("command", ["WorkSetConst", 16673, 3]),
                        Line("command", ["FlagSet", 959]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    sf_rev.lines[e2_rev:e2_rev] = decline_block
                    sf_rev.lines.extend([
                        Line("label", [meet_sub]),
                        Line("command", ["PlayerGetGPos", 32801, 32802]),
                        # East trigger (x >= 10, i.e. x=11, y=7..12)
                        Line("command", ["WorkCmpConst", 32801, 10]),
                        Line("command", ["VMJumpIf", 4, f"lbl_rev_{rev_sid}_east"]),
                        # South trigger (y >= 12, i.e. x=6..11, y=13)
                        Line("command", ["WorkCmpConst", 32802, 12]),
                        Line("command", ["VMJumpIf", 4, f"lbl_rev_{rev_sid}_south"]),
                        # Default: West doorway (x=5, y=8..10)
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_ex_w"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ActorWalkRoute", 13, 6, 32802, 1, 4, 1]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_face_w"]),
                        Line("command", ["ActorCmdExec", 255, f"act_rev_{rev_sid}_p_e"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["VMReturn"]),
                        Line("label", [f"lbl_rev_{rev_sid}_east"]),
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_ex_e"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ActorWalkRoute", 13, 10, 32802, 1, 4, 1]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_face_e"]),
                        Line("command", ["ActorCmdExec", 255, f"act_rev_{rev_sid}_p_w"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["VMReturn"]),
                        Line("label", [f"lbl_rev_{rev_sid}_south"]),
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_ex_s"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ActorWalkRoute", 13, 32801, 12, 1, 4, 1]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ActorCmdExec", 13, f"act_rev_{rev_sid}_face_s"]),
                        Line("command", ["ActorCmdExec", 255, f"act_rev_{rev_sid}_p_n"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["VMReturn"]),
                        Line("label", [f"act_rev_{rev_sid}_ex_w"]),
                        Line("action", ["TurnW8F", 1]),
                        Line("action", ["Exclamation1", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_ex_e"]),
                        Line("action", ["TurnE8F", 1]),
                        Line("action", ["Exclamation1", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_ex_s"]),
                        Line("action", ["TurnS8F", 1]),
                        Line("action", ["Exclamation1", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_face_w"]),
                        Line("action", ["TurnW8F", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_face_e"]),
                        Line("action", ["TurnE8F", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_face_s"]),
                        Line("action", ["TurnS8F", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_p_e"]),
                        Line("action", ["LookRight", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_p_w"]),
                        Line("action", ["LookLeft", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_p_n"]),
                        Line("action", ["LookUp", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_p_aside"]),
                        Line("action", ["WalkN8F", 1]),
                        Line("action", ["LookDown", 1]),
                        Line("action", ["EndAction", 0]),
                        Line("label", [f"act_rev_{rev_sid}_b_exit"]),
                        Line("action", ["WalkE8F", 4]),
                        Line("action", ["EndAction", 0]),
                    ])

                scripts_narc.files[rev_sid] = bytes(assemble(sf_rev))
                # Strip per-frame conditional trigger (16672==1 -> scr2) from level script, keeping tt=2 (scr0) & tt=4
                clean_ls = bytes([
                    2, 0, 1, 0, 0, 0,
                    4, 0, 2, 0, 0, 0,
                    0, 0, 0, 0,
                ])
                scripts_narc.files[rev_lsid] = clean_ls
                modified_scripts = True
            if a126 is not None and len(a126.files) > rev_eid:
                # Also strip the embedded level script at the tail of f312/f318 (B2W2 reads it from a/1/2/6)
                ba_rev = bytearray(a126.files[rev_eid])
                sz_r, nf_r, nn_r, nw_r, nt_r = struct.unpack_from("<IBBBB", ba_rev, 0)
                tail_r = 8 + nf_r * 20 + nn_r * 36 + nw_r * 20 + nt_r * 22
                raw_rev_ent = bytes(ba_rev[:tail_r] + bytes([
                    2, 0, 1, 0, 0, 0,
                    4, 0, 2, 0, 0, 0,
                    0, 0, 0, 0,
                ]))
                # Add trigger lines on all 3 entrances/exits of Bianca's alcove around (8, 9)
                # West trigger widened to (5, 8, 2, 3) so walking straight East off the (5, 9) warp tile triggers it
                for tx, ty, tw, th in ((5, 8, 2, 3), (11, 7, 1, 6), (6, 13, 6, 1)):
                    raw_rev_ent = _append_trigger_ent(
                        raw_rev_ent,
                        scr_1based=3,
                        var_id=16672,
                        var_val=1,
                        x=tx,
                        y=ty,
                        w=tw,
                        h=th,
                    )
                a126.files[rev_eid] = raw_rev_ent
                modified_entities = True
        except Exception:
            pass

    # Heatran chamber (B2 s1068 / W2 s1080): if Bianca is following (Flag 2406), have her step back
    # with a short line and force a solo battle so no partner-double glitch Pokémon appears
    for ht_sid in (1068, 1080):
        try:
            if len(scripts_narc.files) > ht_sid and scripts_narc.files[ht_sid]:
                sf_ht = disassemble(scripts_narc.files[ht_sid])
                scr2_ht = sf_ht.find_label("scr2")
                if scr2_ht != -1:
                    for k in range(scr2_ht + 1, len(sf_ht.lines)):
                        if sf_ht.lines[k].type == "command" and sf_ht.lines[k].parts[:1] == ["StartWildBattle"]:
                            wb_line = sf_ht.lines[k]
                            sf_ht.lines[k : k + 1] = [
                                Line("command", ["StackPushFlag", 2406]),
                                Line("command", ["StackPushConst", 1]),
                                Line("command", ["StackCmp", 1]),
                                Line("command", ["VMJumpIf", 255, f"lbl_ht_{ht_sid}_no_bianca"]),
                                Line("command", ["MsgActorEx", 1024, 5, 254, 0, 0]),
                                Line("command", ["InputWaitLast"]),
                                Line("command", ["MsgWinCloseAll"]),
                                Line("command", ["FlagReset", 2406]),
                                Line("label", [f"lbl_ht_{ht_sid}_no_bianca"]),
                                wb_line,
                                Line("command", ["StackPush", 16672]),
                                Line("command", ["StackPushConst", 2]),
                                Line("command", ["StackCmp", 1]),
                                Line("command", ["VMJumpIf", 255, f"lbl_ht_{ht_sid}_no_restore"]),
                                Line("command", ["FlagSet", 2406]),
                                Line("label", [f"lbl_ht_{ht_sid}_no_restore"]),
                            ]
                            scripts_narc.files[ht_sid] = bytes(assemble(sf_ht))
                            modified_scripts = True
                            break
        except Exception:
            pass

    # Humilau Gym (s946 scr3): never block the player if they bypassed the Humilau bridge splash (var 16671)
    try:
        if len(scripts_narc.files) > 940 and scripts_narc.files[940]:
            sf_940 = disassemble(scripts_narc.files[940])
            for k in range(len(sf_940.lines) - 1):
                if (
                    sf_940.lines[k].type == "command"
                    and sf_940.lines[k].parts == ["StackPush", 16398]
                    and sf_940.lines[k + 1].type == "command"
                    and sf_940.lines[k + 1].parts == ["StackPushConst", 365]
                ):
                    sf_940.lines[k + 1] = Line("command", ["StackPushConst", 1])
                    scripts_narc.files[940] = bytes(assemble(sf_940))
                    modified_scripts = True
                    break
    except Exception:
        pass

    try:
        if len(scripts_narc.files) > 946 and scripts_narc.files[946]:
            sf_946 = disassemble(scripts_narc.files[946])
            scr3_946 = sf_946.find_label("scr3")
            if scr3_946 != -1:
                sf_946.lines[scr3_946 + 1 : scr3_946 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["WorkSetConst", 16671, 1]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                scripts_narc.files[946] = bytes(assemble(sf_946))
                modified_scripts = True
    except Exception:
        pass

    # Skip Castelia/Virbank boat, Royal Unova, and Route 21 Frigate departure 3D demos when faster_story is on
    if skip_cinematics:
        for demo_sid, demo_ids in ((72, {10}), (74, {4}), (904, {23}), (1112, {13})):
            try:
                if len(scripts_narc.files) > demo_sid and scripts_narc.files[demo_sid]:
                    sf_demo = disassemble(scripts_narc.files[demo_sid])
                    sf_demo.lines, changed_demo = _skip_demo_with_fade(sf_demo.lines, demo_ids)
                    if changed_demo:
                        scripts_narc.files[demo_sid] = bytes(assemble(sf_demo))
                        modified_scripts = True
            except Exception:
                pass

    try:
        sf_828 = disassemble(scripts_narc.files[828])
        mt_gate_cmd = Line("command", ["StoreBadge", 32804, 6])
        scr3_idx = sf_828.find_label("scr3")
        if scr3_idx != -1:
            for i in range(scr3_idx, scr3_idx + 10):
                if sf_828.lines[i].type == "command" and sf_828.lines[i].parts == ["StackPush", 16670]:
                    sf_828.lines[i:i+4] = [
                        mt_gate_cmd,
                        Line("command", ["WorkCmpConst", 32804, 1]),
                        Line("command", ["VMJumpIf", 1, "lbl4_4"]),
                    ]
                    break
        scr0_idx = sf_828.find_label("scr0")
        if scr0_idx != -1:
            # On map load (tt=4): if Janitor already let you through (var 16670 == 1), keep him at side post (19, 7)
            sf_828.lines[scr0_idx + 1 : scr0_idx + 1] = [
                Line("command", ["StackPush", 16670]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_828_load_locked"]),
                Line("command", ["ActorSetGPos", 1, 19, 0, 7, 1]),
                Line("label", ["lbl_828_load_locked"]),
            ]
        mt_u_req = "the [c_ff00_#1_6]Legend Badge[c_ff00_#1_0]"
        msg_mt_u_allow = _add_story_msg(
            rom, 643,
            f"Oh! You have {mt_u_req}![End][NextLine]Go right ahead and enjoy the[NextLine]Marine Tube!",
        )
        scr4_idx = sf_828.find_label("scr4")
        if scr4_idx != -1:
            # Bidirectional Undella <-> Marine Tube gate:
            for j in range(scr4_idx, len(sf_828.lines)):
                if sf_828.lines[j].type == "command" and sf_828.lines[j].parts == ["MsgActorEx", 1024, 2, 1, 0, 0]:
                    sf_828.lines[j : j + 1] = [
                        mt_gate_cmd,
                        Line("command", ["WorkCmpConst", 32804, 1]),
                        Line("command", ["VMJumpIf", 1, "lbl_tube_allow_from_west"]),
                        Line("command", ["MsgActorEx", 1024, 2, 1, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                    ]
                    break
            insert_pos = scr4_idx + 2
            sf_828.lines[insert_pos:insert_pos] = [
                Line("command", ["PlayerGetDir", 32800]),
                Line("command", ["WorkCmpConst", 32800, 2]),
                Line("command", ["VMJumpIf", 1, "lbl_tube_from_east"]),
            ]
            sf_828.lines.extend([
                Line("label", ["lbl_tube_allow_from_west"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_u_allow, 1, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorWalkRoute", 1, 19, 7, 1, 4, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", 1, "act5_9"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["WorkSetConst", 16670, 1]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
                Line("label", ["lbl_tube_from_east"]),
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["ActorCmdExec", 1, "act5_7"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorWalkRoute", 1, 16, 32802, 1, 4, 1]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", 1, "act_828_face_west"]),
                Line("command", ["ActorCmdExec", 255, "act_828_face_east"]),
                Line("command", ["ActorCmdWait"]),
                mt_gate_cmd,
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_tube_allow_from_west"]),
                Line("command", ["MsgActorEx", 1024, 2, 1, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorCmdExec", 255, "act_828_push_east"]),
                Line("command", ["ActorWalkRoute", 1, 18, 8, 1, 4, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", 1, "act5_9"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
                Line("label", ["act_828_face_west"]),
                Line("action", ["TurnW8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_828_face_east"]),
                Line("action", ["TurnE8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_828_push_east"]),
                Line("action", ["WalkE8F", 1]),
                Line("action", ["EndAction", 0]),
            ])
            scripts_narc.files[828] = bytes(assemble(sf_828))
            modified_scripts = True
    except Exception:
        pass

    # Marine Tube northern Humilau Entrance (z471, ent 191, s942, init s943, txt 197):
    # Spawn matching Janitor (obj=69) at (22, 12) + 3x1 wall-to-wall trigger (21..23, 12) requiring Legend Badge
    try:
        if a126 is not None and len(a126.files) > 191 and len(scripts_narc.files) > 943:
            import struct as _st_mt

            mt_req = "the [c_ff00_#1_6]Legend Badge[c_ff00_#1_0]"
            mt_gate_cmd_n = Line("command", ["StoreBadge", 32804, 6])
            msg_mt_n_talk_deny = _add_story_msg(
                rom, 197,
                f"The Marine Tube is just ahead.[End][NextLine]Entry is restricted until you[NextLine]have {mt_req}!",
            )
            msg_mt_n_trig_deny = _add_story_msg(
                rom, 197,
                f"Wait! Entry isn't permitted until[NextLine]you show {mt_req}!",
            )
            msg_mt_n_allow_pass = _add_story_msg(
                rom, 197,
                f"Oh! You have {mt_req}![End][NextLine]Go right ahead and enjoy the[NextLine]Marine Tube!",
            )
            msg_mt_n_allow = _add_story_msg(
                rom, 197,
                "The Marine Tube is all clean![End][NextLine]Enjoy the stunning scenery!",
            )

            sf_942 = disassemble(scripts_narc.files[942])
            base_942 = (max(sf_942.script_links.keys()) + 1) if sf_942.script_links else 0
            init_942_idx = base_942
            talk_942_idx = base_942 + 1
            trig_n_942_idx = base_942 + 2
            trig_s_942_idx = base_942 + 3
            load_942_idx = base_942 + 4
            sf_942.script_links[init_942_idx] = f"scr{init_942_idx}"
            sf_942.script_links[talk_942_idx] = f"scr{talk_942_idx}"
            sf_942.script_links[trig_n_942_idx] = f"scr{trig_n_942_idx}"
            sf_942.script_links[trig_s_942_idx] = f"scr{trig_s_942_idx}"
            sf_942.script_links[load_942_idx] = f"scr{load_942_idx}"

            janitor_n_idx = a126.files[191][5]
            VAR_MT_NORTH = 16670  # Shared with Undella side so clearing either side opens both
            a126.files[191] = _append_npc_ent(
                a126.files[191],
                obj_code=69,
                flag_id=0,
                scr_1based=talk_942_idx + 1,
                x=22,
                y=16,
                dir_val=0,
            )
            a126.files[191] = _append_trigger_ent(
                a126.files[191],
                scr_1based=trig_n_942_idx + 1,
                var_id=VAR_MT_NORTH,
                var_val=0,
                x=21,
                y=12,
                w=3,
                h=1,
            )
            a126.files[191] = _append_trigger_ent(
                a126.files[191],
                scr_1based=trig_s_942_idx + 1,
                var_id=VAR_MT_NORTH,
                var_val=0,
                x=21,
                y=18,
                w=3,
                h=1,
            )
            modified_entities = True

            sf_942.lines.extend([
                # Init type 2 (ON_TRANSITION): unused (kept as no-op so triggers only clear after Janitor checks your badge)
                Line("label", [f"scr{init_942_idx}"]),
                Line("command", ["VMHalt"]),

                # Init type 4 (ON_LOAD): once Janitor has let you through (VAR_MT_NORTH == 1), keep him at side post (23, 12)
                Line("label", [f"scr{load_942_idx}"]),
                Line("command", ["WorkCmpConst", VAR_MT_NORTH, 1]),
                Line("command", ["VMJumpIf", 5, "lbl_mtn_load_locked"]),
                Line("command", ["ActorSetGPos", janitor_n_idx, 23, 0, 15, 2]),
                Line("label", ["lbl_mtn_load_locked"]),
                Line("command", ["VMHalt"]),

                # Direct talk script: if already cleared -> greet; if badge held -> greet & step aside; else deny
                Line("label", [f"scr{talk_942_idx}"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["ActorSetEyeToEye"]),
                Line("command", ["WorkCmpConst", VAR_MT_NORTH, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_mtn_talk_already"]),
                mt_gate_cmd_n,
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 5, "lbl_mtn_talk_deny"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_n_allow_pass, janitor_n_idx, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorWalkRoute", janitor_n_idx, 23, 15, 1, 4, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_look_w"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["WorkSetConst", VAR_MT_NORTH, 1]),
                Line("command", ["VMJump", "lbl_mtn_talk_end"]),
                Line("label", ["lbl_mtn_talk_already"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_n_allow, janitor_n_idx, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["VMJump", "lbl_mtn_talk_end"]),
                Line("label", ["lbl_mtn_talk_deny"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_n_talk_deny, janitor_n_idx, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("label", ["lbl_mtn_talk_end"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),

                # North trigger (21..23, 12): sweeps + walks up; if badge held -> greets & steps aside (VAR_MT_NORTH=1)
                Line("label", [f"scr{trig_n_942_idx}"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_sweep_n"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorWalkRoute", janitor_n_idx, 32801, 13, 1, 4, 1]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_look_n"]),
                Line("command", ["ActorCmdExec", 255, "act_mtn_p_look_s"]),
                Line("command", ["ActorCmdWait"]),
                mt_gate_cmd_n,
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_mtn_allow_pass"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_n_trig_deny, janitor_n_idx, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorCmdExec", 255, "act_mtn_pn"]),
                Line("command", ["ActorWalkRoute", janitor_n_idx, 22, 16, 1, 4, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_look_n"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),

                # South trigger (21..23, 18): sweeps + walks down; if badge held -> greets & steps aside (VAR_MT_NORTH=1)
                Line("label", [f"scr{trig_s_942_idx}"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_sweep_s"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorWalkRoute", janitor_n_idx, 32801, 17, 1, 4, 1]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_look_s"]),
                Line("command", ["ActorCmdExec", 255, "act_mtn_p_look_n"]),
                Line("command", ["ActorCmdWait"]),
                mt_gate_cmd_n,
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_mtn_allow_pass"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_n_trig_deny, janitor_n_idx, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorCmdExec", 255, "act_mtn_ps"]),
                Line("command", ["ActorWalkRoute", janitor_n_idx, 22, 16, 1, 4, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_look_n"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),

                # Shared allow-pass handler: steps aside to (23, 15) facing West and sets VAR_MT_NORTH = 1
                Line("label", ["lbl_mtn_allow_pass"]),
                Line("command", ["MsgActorEx", 1024, msg_mt_n_allow_pass, janitor_n_idx, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["ActorWalkRoute", janitor_n_idx, 23, 15, 1, 4, 0]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["ActorCmdExec", janitor_n_idx, "act_mtn_look_w"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["WorkSetConst", VAR_MT_NORTH, 1]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),

                Line("label", ["act_mtn_sweep_n"]),
                Line("action", ["WalkW4F", 1]),
                Line("action", ["WalkE4F", 2]),
                Line("action", ["WalkW4F", 2]),
                Line("action", ["WalkE4F", 2]),
                Line("action", ["WalkW4F", 1]),
                Line("action", ["TurnN8F", 1]),
                Line("action", ["Exclamation1", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_sweep_s"]),
                Line("action", ["WalkW4F", 1]),
                Line("action", ["WalkE4F", 2]),
                Line("action", ["WalkW4F", 2]),
                Line("action", ["WalkE4F", 2]),
                Line("action", ["WalkW4F", 1]),
                Line("action", ["TurnS8F", 1]),
                Line("action", ["Exclamation1", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_look_n"]),
                Line("action", ["TurnN8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_look_s"]),
                Line("action", ["TurnS8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_look_w"]),
                Line("action", ["TurnW8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_p_look_n"]),
                Line("action", ["LookUp", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_p_look_s"]),
                Line("action", ["LookDown", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_p_look_e"]),
                Line("action", ["LookRight", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_p_look_w"]),
                Line("action", ["LookLeft", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_pn"]),
                Line("action", ["WalkN8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_ps"]),
                Line("action", ["WalkS8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_pe"]),
                Line("action", ["WalkE8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_mtn_pw"]),
                Line("action", ["WalkW8F", 1]),
                Line("action", ["EndAction", 0]),
            ])
            scripts_narc.files[942] = bytes(assemble(sf_942))
            scripts_narc.files[943] = _st_mt.pack("<HIHIH", 2, init_942_idx + 1, 4, load_942_idx + 1, 0)
            modified_scripts = True
    except Exception:
        pass

    # Keep Marine Tube gated on Legend Badge even after beating Drayden (prevent s240 from setting var 16670)
    # Also skip Opelucid Plasma Frigate freeze 3D demos (Call3DDemo 14/15) with FadeIntoBlack before MapChange
    try:
        if len(scripts_narc.files) > 240 and scripts_narc.files[240]:
            sf_240 = disassemble(scripts_narc.files[240])
            mod_240 = False
            new_240 = [
                l for l in sf_240.lines
                if not (l.type == "command" and l.parts == ["WorkSetConst", 16670, 1])
            ]
            if len(new_240) != len(sf_240.lines):
                mod_240 = True
            if skip_cinematics:
                new_240, changed_240_demo = _skip_demo_with_fade(new_240, {14, 15})
                if changed_240_demo:
                    mod_240 = True
            if mod_240:
                sf_240.lines = new_240
                scripts_narc.files[240] = bytes(assemble(sf_240))
                modified_scripts = True
    except Exception:
        pass

    if skip_cinematics:
        try:
            if len(scripts_narc.files) > 1208 and scripts_narc.files[1208]:
                sf_1208 = disassemble(scripts_narc.files[1208])
                new_1208, changed_1208 = _skip_demo_with_fade(sf_1208.lines, {16, 17, 18, 19, 20, 21, 22})
                if changed_1208:
                    sf_1208.lines = new_1208
                    scripts_narc.files[1208] = bytes(assemble(sf_1208))
                    modified_scripts = True
        except Exception:
            pass

    # Autocollect missable Opelucid City gifts (flags 236, 240, 241) after Drayden's Kyurem talk in his house
    try:
        if len(scripts_narc.files) > 246 and scripts_narc.files[246]:
            sf_246 = disassemble(scripts_narc.files[246])
            scr2_246 = sf_246.find_label("scr2")
            if scr2_246 != -1:
                for i in range(scr2_246, min(scr2_246 + 80, len(sf_246.lines))):
                    if sf_246.lines[i].type == "command" and sf_246.lines[i].parts == ["FlagSet", 800]:
                        sf_246.lines[i + 1 : i + 1] = [
                            Line("command", ["FlagSet", 236]),
                            Line("command", ["FlagSet", 240]),
                            Line("command", ["FlagSet", 241]),
                        ]
                        scripts_narc.files[246] = bytes(assemble(sf_246))
                        modified_scripts = True
                        break
    except Exception:
        pass

    try:
        sf_462 = disassemble(scripts_narc.files[462])
        sub1_idx = sf_462.find_label("sub1")
        scr0_idx = sf_462.find_label("scr0")
        if sub1_idx != -1 and scr0_idx != -1:
            sf_462.lines[sub1_idx + 1 : scr0_idx] = [
                Line("command", ["StackPushFlag", 885]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl1_2"]),
                Line("command", ["FlagSet", 364]),
                Line("command", ["ObjInitWarpGPos", 1, 34, 0, 47]),
                Line("command", ["VMJump", "lbl1_3"]),
                Line("label", ["lbl1_2"]),
                Line("command", ["FlagReset", 364]),
                Line("command", ["ObjInitWarpGPos", 2, 34, 0, 47]),
                Line("label", ["lbl1_3"]),
                Line("command", ["VMReturn"]),
            ]
        scr0_idx = sf_462.find_label("scr0")
        scr7_idx = sf_462.find_label("scr7")
        if scr0_idx != -1 and scr7_idx != -1:
            sf_462.lines[scr0_idx + 1 : scr7_idx] = [
                Line("command", ["VMCall", "sub1"]),
                Line("command", ["CheckItemBagNumber", 633, 1, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_check_splicers"]),
                Line("command", ["FlagReset", 876]),
                Line("label", ["lbl_check_splicers"]),
                Line("command", ["CheckItemBagNumber", 628, 1, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_chasm_done"]),
                Line("command", ["FlagReset", 879]),
                Line("label", ["lbl_chasm_done"]),
                Line("command", ["VMHalt"]),
            ]
        # Disperse Route 22 Grunts (scr2) with Plasma Card (633) and Left Grunts (scr4/scr5) with Splicers (628)
        scr2_462 = sf_462.find_label("scr2")
        if scr2_462 != -1:
            sf_462.lines[scr2_462 + 1 : scr2_462 + 1] = [
                Line("command", ["CheckItemBagNumber", 633, 1, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_disp_r22_grunts"]),
            ]
        # Disable Giant Chasm Hugh cutscene (scr6) after Route 21 Frigate so it never bypasses the Plasma Card check
        _replace_scr_block(sf_462, "scr6", [
            Line("label", ["scr6"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["WorkSetConst", 16496, 2]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])
        for left_lbl in ("scr4", "scr5"):
            l_idx = sf_462.find_label(left_lbl)
            if l_idx != -1:
                sf_462.lines[l_idx + 1 : l_idx + 1] = [
                    Line("command", ["CheckItemBagNumber", 628, 1, 32804]),
                    Line("command", ["WorkCmpConst", 32804, 1]),
                    Line("command", ["VMJumpIf", 1, "lbl_disp_left_grunts"]),
                ]
        msg_r22_panic = 14
        msg_left_1 = 15
        msg_left_2 = 16
        gc_narc = _get_story_n03(rom, NARC)
        if gc_narc is not None:
            from .text import decode, encode, insert_line
            gc_t = decode(gc_narc.files[290])
            msg_r22_panic = len(gc_t[0])
            msg_left_1 = msg_r22_panic + 1
            msg_left_2 = msg_r22_panic + 2
            insert_line(gc_t, 0, msg_r22_panic, "W-what?! A [c_ff00_#1_6]Plasma Card[c_ff00_#1_0]?![NextLine]Run for it!![End]")
            insert_line(gc_t, 0, msg_left_1, "W-wait! You have the[NextLine][c_ff00_#1_6]DNA Splicers[c_ff00_#1_0]![End]")
            insert_line(gc_t, 0, msg_left_2, "I guess it's all over now...[NextLine]Let's get out of here![End]")
            gc_narc.files[290] = encode(gc_t)
            _save_story_n03(rom, gc_narc)

        sf_462.lines.extend([
            Line("label", ["lbl_disp_r22_grunts"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["MsgActor", 1024, msg_r22_panic, 0, 0]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["PlayerGetGPos", 32801, 32802]),
            Line("command", ["WorkCmpConst", 32802, 40]),
            Line("command", ["VMJumpIf", 0, "lbl_462_r22_south"]),  # player_y < 40 (from north) -> flee south
            Line("command", ["ActorCmdExec", 6, "act_462_n8"]),    # player_y >= 40 (from below) -> flee up along x=61
            Line("command", ["ActorCmdExec", 11, "act_462_n11_up"]),
            Line("command", ["VMJump", "lbl_462_r22_wait"]),
            Line("label", ["lbl_462_r22_south"]),
            Line("command", ["ActorCmdExec", 6, "act_462_s8"]),
            Line("command", ["ActorCmdExec", 11, "act_462_s8"]),
            Line("label", ["lbl_462_r22_wait"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["ActorDelete", 6]),
            Line("command", ["ActorDelete", 11]),
            Line("command", ["FlagSet", 876]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["lbl_disp_left_grunts"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["MsgActorEx", 1024, msg_left_1, 7, 0, 0]),
            Line("command", ["MsgActorEx", 1024, msg_left_2, 8, 0, 0]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["PlayerGetGPos", 32801, 32802]),
            Line("command", ["WorkCmpConst", 32801, 2]),
            Line("command", ["VMJumpIf", 5, "lbl_left_aligned"]),
            Line("command", ["ActorCmdExec", 255, "act_462_p_east"]),
            Line("command", ["VMSleep", 10]),
            Line("label", ["lbl_left_aligned"]),
            Line("command", ["ActorCmdExec", 8, "act_462_bot_line"]),
            Line("command", ["ActorCmdExec", 7, "act_462_top_line"]),
            Line("command", ["VMSleep", 48]),
            Line("command", ["ActorDelete", 7]),
            Line("command", ["ActorDelete", 8]),
            Line("command", ["FlagSet", 879]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["act_462_s8"]),
            Line("action", ["WalkS4F", 8]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_462_n8"]),
            Line("action", ["WalkN4F", 8]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_462_n11_up"]),
            Line("action", ["WalkN4F", 1]),
            Line("action", ["WalkE4F", 1]),
            Line("action", ["WalkN4F", 7]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_462_p_east"]),
            Line("action", ["WalkE8F", 1]),
            Line("action", ["TurnW8F", 1]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_462_bot_line"]),
            Line("action", ["WalkS4F", 2]),
            Line("action", ["WalkE4F", 2]),
            Line("action", ["WalkS4F", 6]),
            Line("action", ["EndAction", 0]),
            Line("label", ["act_462_top_line"]),
            Line("action", ["WalkS4F", 3]),
            Line("action", ["WalkE4F", 2]),
            Line("action", ["WalkS4F", 6]),
            Line("action", ["EndAction", 0]),
        ])
        scripts_narc.files[462] = bytes(assemble(sf_462))
        modified_scripts = True
    except Exception:
        pass

    try:
        sf_466 = disassemble(scripts_narc.files[466])
        mod_466 = False
        for sname in ("scr7", "scr8"):
            idx = sf_466.find_label(sname)
            if idx != -1:
                lbl_reset = f"lbl_chasm_sync_reset_{sname}"
                lbl_done = f"lbl_chasm_sync_done_{sname}"
                sf_466.lines[idx + 1 : idx + 1] = [
                    Line("command", ["StackPushFlag", 885]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, lbl_reset]),
                    Line("command", ["FlagSet", 364]),
                    Line("command", ["VMJump", lbl_done]),
                    Line("label", [lbl_reset]),
                    Line("command", ["FlagReset", 364]),
                    Line("label", [lbl_done]),
                ]
                mod_466 = True
        if mod_466:
            scripts_narc.files[466] = bytes(assemble(sf_466))
            modified_scripts = True
    except Exception:
        pass

    try:
        sf_468 = disassemble(scripts_narc.files[468])
        sub1_idx = sf_468.find_label("sub1")
        scr0_idx = sf_468.find_label("scr0")
        if sub1_idx != -1 and scr0_idx != -1:
            sf_468.lines[sub1_idx + 1 : scr0_idx] = [
                Line("command", ["StackPushFlag", 885]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl1_2"]),
                Line("command", ["FlagSet", 364]),
                Line("command", ["ObjInitWarpGPos", 0, 25, 0, 25]),
                Line("command", ["VMJump", "lbl1_3"]),
                Line("label", ["lbl1_2"]),
                Line("command", ["FlagReset", 364]),
                Line("command", ["ObjInitWarpGPos", 1, 25, 0, 25]),
                Line("label", ["lbl1_3"]),
                Line("command", ["VMReturn"]),
            ]
            scripts_narc.files[468] = bytes(assemble(sf_468))
            modified_scripts = True
    except Exception:
        pass

    blind_trainers_enabled = bool(options.get("blind_trainers", False)) if options else False
    # Area line-of-sight trainer triggers: suppress at the trigger-var level on map load (zero stutter)
    # while keeping live-toggle support via EventWork 16794 (1=blind on, 2=blind off, 0=YAML default)
    gym_sight_scripts = {
        194: ["scr17", "scr18", "scr19", "scr20", "scr21", "scr22", "scr23"],
        678: ["scr3"],
        1288: ["scr7", "scr8", "scr9", "scr10", "scr11", "scr12", "scr13", "scr14", "scr15", "scr16"],
    }
    # (script_id, init_label, [(trig_var, trainer_defeat_flag), ...])
    _blind_onload_sync: list[tuple[int, str, list[tuple[int, int]]]] = [
        (194, "scr8", [
            (16569, 1844), (16570, 1843), (16571, 1841), (16572, 1842),
            (16573, 1840), (16574, 1839), (16575, 1845),
        ]),
        (678, "scr0", [(16623, 1975)]),
    ]
    for _bsid, _blbl, _bpairs in _blind_onload_sync:
        if len(scripts_narc.files) <= _bsid:
            continue
        try:
            gs = disassemble(scripts_narc.files[_bsid])
            i_lbl = gs.find_label(_blbl)
            if i_lbl != -1 and gs.find_label(f"lbl_bsync_{_bsid}_done") == -1:
                lbl_on = f"lbl_bsync_{_bsid}_on"
                lbl_off = f"lbl_bsync_{_bsid}_off"
                lbl_done = f"lbl_bsync_{_bsid}_done"
                sync_cmds: list[Line] = []
                if blind_trainers_enabled:
                    sync_cmds.extend([
                        Line("command", ["WorkCmpConst", 16794, 2]),
                        Line("command", ["VMJumpIf", 1, lbl_off]),
                    ])
                else:
                    sync_cmds.extend([
                        Line("command", ["WorkCmpConst", 16794, 1]),
                        Line("command", ["VMJumpIf", 5, lbl_off]),
                    ])
                sync_cmds.append(Line("label", [lbl_on]))
                for _tvar, _ in _bpairs:
                    sync_cmds.append(Line("command", ["WorkSetConst", _tvar, 1]))
                sync_cmds.append(Line("command", ["VMJump", lbl_done]))
                sync_cmds.append(Line("label", [lbl_off]))
                for _pi, (_tvar, _tflg) in enumerate(_bpairs):
                    _lsk = f"lbl_bsync_{_bsid}_sk_{_pi}"
                    sync_cmds.extend([
                        Line("command", ["FlagGet", _tflg, 32784]),
                        Line("command", ["WorkCmpConst", 32784, 1]),
                        Line("command", ["VMJumpIf", 1, _lsk]),
                        Line("command", ["WorkSetConst", _tvar, 0]),
                        Line("label", [_lsk]),
                    ])
                sync_cmds.append(Line("label", [lbl_done]))
                gs.lines[i_lbl + 1 : i_lbl + 1] = sync_cmds
                scripts_narc.files[_bsid] = bytes(assemble(gs))
                modified_scripts = True
        except Exception:
            pass

    # Plasma Frigate beam room (s1288 scr7..16 uses vars 16714..16718): disable trigger var immediately if skipped
    _s1288_trig_vars = {
        "scr7": 16714, "scr8": 16715, "scr9": 16716, "scr10": 16717, "scr11": 16718,
        "scr12": 16714, "scr13": 16715, "scr14": 16716, "scr15": 16717, "scr16": 16718,
    }
    for gym_sid, scr_names in gym_sight_scripts.items():
        if len(scripts_narc.files) <= gym_sid:
            continue
        try:
            gs = disassemble(scripts_narc.files[gym_sid])
            gs_mod = False
            for sname in scr_names:
                s_idx = gs.find_label(sname)
                if s_idx == -1:
                    continue
                skip_lbl = f"lbl_blind_skip_{sname}"
                if blind_trainers_enabled:
                    check_lines = [
                        Line("command", ["WorkCmpConst", 16794, 2]),
                        Line("command", ["VMJumpIf", 5, skip_lbl]),
                    ]
                else:
                    check_lines = [
                        Line("command", ["WorkCmpConst", 16794, 1]),
                        Line("command", ["VMJumpIf", 1, skip_lbl]),
                    ]
                gs.lines[s_idx + 1 : s_idx + 1] = check_lines
                extra_set = (
                    [Line("command", ["WorkSetConst", _s1288_trig_vars[sname], 1])]
                    if gym_sid == 1288 and sname in _s1288_trig_vars
                    else []
                )
                gs.lines.extend([
                    Line("label", [skip_lbl]),
                    *extra_set,
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                gs_mod = True
            if gs_mod:
                scripts_narc.files[gym_sid] = bytes(assemble(gs))
                modified_scripts = True
        except Exception:
            pass

    # Gate Heatran (magma stone = 458) and Cresselia (lunar wing = 453) on items
    for heatran_sid in (1068, 1080):
        try:
            sf_h = disassemble(scripts_narc.files[heatran_sid])
            if _inject_bag_key_gate(sf_h, 380, 16500, 458, "lbl1_1", f"magma_{heatran_sid}"):
                scripts_narc.files[heatran_sid] = bytes(assemble(sf_h))
                modified_scripts = True
        except Exception:
            pass

    try:
        sf_774 = disassemble(scripts_narc.files[774])
        mod_774 = False
        new_774 = []
        for l in sf_774.lines:
            if l.type == "command" and l.parts == ["WorkSetConst", 16500, 1]:
                mod_774 = True
                continue
            if l.type == "command" and l.parts == ["WorkSet", 32768, 458]:
                new_774.append(Line("command", ["WorkSet", 32768, 29]))
                mod_774 = True
                continue
            new_774.append(l)
        if mod_774:
            sf_774.lines = new_774
            scripts_narc.files[774] = bytes(assemble(sf_774))
            modified_scripts = True
    except Exception:
        pass

    try:
        sf_526 = disassemble(scripts_narc.files[526])
        if _inject_bag_key_gate(sf_526, 379, 16499, 453, "lbl1_1", "lunar_526"):
            scripts_narc.files[526] = bytes(assemble(sf_526))
            modified_scripts = True
    except Exception:
        pass

    try:
        sf_1026 = disassemble(scripts_narc.files[1026])
        mod_1026 = False
        new_1026 = []
        for l in sf_1026.lines:
            if l.type == "command" and l.parts == ["WorkSetConst", 16499, 1]:
                mod_1026 = True
                continue
            new_1026.append(l)
        if mod_1026:
            sf_1026.lines = new_1026
            scripts_narc.files[1026] = bytes(assemble(sf_1026))
            modified_scripts = True
    except Exception:
        pass

    # Make time-dependent events/checks always active regardless of IRL time of day:
    # s822 (Lacunosa Town - Gift: Executive in northeast house (Night)): always reset hide-flag 786
    try:
        if len(scripts_narc.files) > 822:
            sf_822 = disassemble(scripts_narc.files[822])
            _replace_scr_block(sf_822, "scr0", [
                Line("label", ["scr0"]),
                Line("command", ["FlagReset", 786]),
                Line("command", ["VMHalt"]),
            ])
            scripts_narc.files[822] = bytes(assemble(sf_822))
            modified_scripts = True
    except Exception:
        pass

    # s78 (Castelia City - Royal Unova): always allow boarding regardless of time of day
    try:
        if len(scripts_narc.files) > 78:
            sf_78 = disassemble(scripts_narc.files[78])
            for idx, line in enumerate(sf_78.lines[:-1]):
                if (
                    line.type == "command"
                    and line.parts == ["StoreVar0xCD", 32801]
                    and sf_78.lines[idx + 1].type == "command"
                    and sf_78.lines[idx + 1].parts == ["StackPush", 32801]
                ):
                    sf_78.lines[idx + 1] = Line("command", ["StackPushConst", 2])
                    scripts_narc.files[78] = bytes(assemble(sf_78))
                    modified_scripts = True
                    break
    except Exception:
        pass

    # incomplete stadium bypass
    for stadium_sid in (158, 168):
        try:
            if len(scripts_narc.files) > stadium_sid:
                sf_st = disassemble(scripts_narc.files[stadium_sid])
                new_st = [
                    l for l in sf_st.lines
                    if not (l.type == "command" and l.parts == ["FlagSet", 220])
                ]
                if len(new_st) != len(sf_st.lines):
                    sf_st.lines = new_st
                    scripts_narc.files[stadium_sid] = bytes(assemble(sf_st))
                    modified_scripts = True
        except Exception:
            pass

    # s928 (Marine Tube): give Black Sludge check without requiring a held Poison Barb
    try:
        if len(scripts_narc.files) > 928:
            sf_928 = disassemble(scripts_narc.files[928])
            changed_928 = False
            new_928 = []
            for l in sf_928.lines:
                if l.type == "command" and l.parts == ["StackPush", 32803] and any(
                    nl.type == "command" and nl.parts == ["VMJumpIf", 255, "lbl8_21"]
                    for nl in sf_928.lines
                ):
                    new_928.append(Line("command", ["StackPushConst", 1]))
                    changed_928 = True
                elif l.type == "command" and l.parts == ["MsgActor", 1024, 10, 0, 0]:
                    changed_928 = True
                    continue
                else:
                    new_928.append(l)
            if changed_928:
                sf_928.lines = new_928
                scripts_narc.files[928] = bytes(assemble(sf_928))
                modified_scripts = True
    except Exception:
        pass

    # s516 (Village Bridge): Fisherman gives Dive Ball check whenever talked to (no daily fish quest)
    try:
        if len(scripts_narc.files) > 516:
            sf_516 = disassemble(scripts_narc.files[516])
            idx_scr0 = sf_516.find_label("scr0")
            if idx_scr0 != -1:
                sf_516.lines[idx_scr0 + 1 : idx_scr0 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["ActorSetEyeToEye"]),
                    Line("command", ["StackPushFlag", 299]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl1_4"]),
                    Line("command", ["StackPush", 32768]),
                    Line("command", ["StackPush", 32769]),
                    Line("command", ["WorkSet", 32768, 7]),
                    Line("command", ["WorkSet", 32769, 5]),
                    Line("command", ["RTCallGlobal", 2806]),
                    Line("command", ["StackPop", 32769]),
                    Line("command", ["StackPop", 32768]),
                    Line("command", ["FlagSet", 299]),
                    Line("command", ["VMJump", "lbl1_4"]),
                ]
                scripts_narc.files[516] = bytes(assemble(sf_516))
                modified_scripts = True
    except Exception:
        pass

    # s1030 (Seaside Cave 1F): gate Black Belt Rocky & Roggenrola on Colress MCHN (item 635),
    # and strip his north walk-on trigger (ent 390 trig 0) so both directions are talk-only (no cutscene)
    try:
        if a126 is not None and len(a126.files) > 390:
            raw_390 = bytearray(a126.files[390])
            if raw_390[7] >= 1:
                nf_390, nn_390, nw_390, nt_390 = raw_390[4], raw_390[5], raw_390[6], raw_390[7]
                t_off_390 = 8 + nf_390 * 20 + nn_390 * 36 + nw_390 * 20
                if t_off_390 + nt_390 * 22 <= len(raw_390):
                    del raw_390[t_off_390 : t_off_390 + 22]
                    raw_390[7] = nt_390 - 1
                    new_sz_390 = len(raw_390) - 4
                    raw_390[0:4] = new_sz_390.to_bytes(4, "little")
                    a126.files[390] = bytes(raw_390)
                    modified_entities = True
        if len(scripts_narc.files) > 1030:
            sf_1030 = disassemble(scripts_narc.files[1030])
            new_1030 = []
            i = 0
            changed_1030 = False
            lines_1030 = sf_1030.lines
            while i < len(lines_1030):
                l = lines_1030[i]
                if (
                    i + 2 < len(lines_1030)
                    and l.type == "command"
                    and (l.parts == ["StackPush", 16600] or l.parts == ["StackPushFlag", 368])
                    and lines_1030[i + 1].type == "command"
                    and lines_1030[i + 1].parts in (["StackPushConst", 2], ["StackPushConst", 1])
                    and lines_1030[i + 2].type == "command"
                    and lines_1030[i + 2].parts == ["StackCmp", 1]
                ):
                    new_1030.extend([
                        Line("command", ["CheckItemBagNumber", 635, 1, 32800]),
                        Line("command", ["StackPush", 32800]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                    ])
                    changed_1030 = True
                    i += 3
                    continue
                new_1030.append(l)
                i += 1
            if changed_1030:
                sf_1030.lines = new_1030
                scripts_narc.files[1030] = bytes(assemble(sf_1030))
                modified_scripts = True
    except Exception:
        pass


    # z563 (ow 354, s1124): add sleeping grunt blocking south door (warp1 -> z554, Route 21 Hugh multi-battle)
    try:
        import struct

        if a126 is not None and len(a126.files) > 354 and len(scripts_narc.files) > 1124 and scripts_narc.files[1124]:
            raw_354 = bytearray(a126.files[354])
            n_furn, n_npc, n_warp, n_trig = raw_354[4], raw_354[5], raw_354[6], raw_354[7]
            off_npcs = 8 + n_furn * 20
            if n_npc == 5 and len(raw_354) >= off_npcs + 36:
                npc5 = bytearray(raw_354[off_npcs : off_npcs + 36])
                struct.pack_into("<6H", npc5, 0, 5, 293, 0, 0, 2686, 9)
                struct.pack_into("<H", npc5, 12, 1)  # face south
                struct.pack_into("<2H", npc5, 28, 32, 15)  # in front of north loading zone (32, 14)
                tail_off = off_npcs + n_npc * 36
                orig_sz = struct.unpack_from("<I", raw_354, 0)[0]
                new_354 = bytearray(raw_354[:tail_off]) + npc5 + raw_354[tail_off:]
                new_354[5] = n_npc + 1
                struct.pack_into("<I", new_354, 0, orig_sz + 36)
                a126.files[354] = bytes(new_354)
                modified_entities = True

                msg_sleep_563 = 6
                narc_563 = _get_story_n03(rom, NARC)
                if narc_563 is not None:
                    from .text import decode, encode, insert_line
                    t_563 = decode(narc_563.files[363])
                    msg_sleep_563 = len(t_563[0])
                    insert_line(t_563, 0, msg_sleep_563, "Zzz...")
                    narc_563.files[363] = encode(t_563)
                    _save_story_n03(rom, narc_563)

                sf_1124 = disassemble(scripts_narc.files[1124])
                sub11_idx = sf_1124.find_label("sub11")
                if sub11_idx != -1:
                    sf_1124.lines[sub11_idx + 1 : sub11_idx + 1] = [
                        Line("command", ["StackPushFlag", 2679]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_1124_chk_m3"]),
                        Line("command", ["ObjInitWarpGPos", 0, 0, 0, 0]),
                        Line("command", ["ObjInitWarpGPos", 2, 0, 0, 0]),
                        Line("command", ["ObjInitWarpGPos", 3, 0, 0, 0]),
                        Line("command", ["VMJump", "lbl_1124_show_blocker"]),
                        Line("label", ["lbl_1124_chk_m3"]),
                        Line("command", ["StackPushFlag", 2678]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_1124_hide_blocker"]),
                        Line("command", ["StackPushFlag", 975]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_1124_show_blocker"]),
                        Line("label", ["lbl_1124_hide_blocker"]),
                        Line("command", ["FlagSet", 2686]),
                        Line("command", ["VMJump", "lbl_1124_blocker_done"]),
                        Line("label", ["lbl_1124_show_blocker"]),
                        Line("command", ["FlagReset", 2686]),
                        Line("label", ["lbl_1124_blocker_done"]),
                    ]
                    sf_1124.lines.extend([
                        Line("label", ["scr8"]),
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["PlaySound", 1351]),
                        Line("command", ["MsgActor", 1024, msg_sleep_563, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgActorClose"]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ])
                    sf_1124.script_links[8] = "scr8"
                    scripts_narc.files[1124] = bytes(assemble(sf_1124))
                    modified_scripts = True
    except Exception:
        pass

    # Isolate all 4 Plasma Frigate instances (1=PWT, 2=Route 21, 3=Giant Chasm, 4=P2 Lab) via persistent flags
    # (Work vars >= 16700 are temporary/volatile across map loads; EventFlags 2674..2688 persist in save data)
    try:
        import struct

        if a126 is not None:
            for ow_id, npc_flag_pairs in (
                (350, ((3, 997), (4, 997), (5, 998), (6, 998))),
                (352, ((0, 976),)),
                (365, ((3, 976), (6, 976))),
            ):
                if len(a126.files) > ow_id and a126.files[ow_id]:
                    raw_ow = bytearray(a126.files[ow_id])
                    if len(raw_ow) >= 8:
                        fc_ow, nc_ow = raw_ow[4], raw_ow[5]
                        npc_off = 8 + fc_ow * 20
                        changed_ow = False
                        for npc_idx, new_flag in npc_flag_pairs:
                            if npc_idx < nc_ow and npc_off + (npc_idx + 1) * 36 <= len(raw_ow):
                                struct.pack_into("<H", raw_ow, npc_off + npc_idx * 36 + 8, new_flag)
                                changed_ow = True
                        if changed_ow:
                            a126.files[ow_id] = bytes(raw_ow)
                            modified_entities = True

        def _inj_after_cmd(sf, target_parts: list[Any], extra: list[Any]) -> bool:
            for idx, ln in enumerate(sf.lines):
                if ln.type == "command" and ln.parts == target_parts:
                    sf.lines[idx + 1 : idx + 1] = extra
                    return True
            return False

        def _set_mode(mode: int) -> list[Any]:
            cmds: list[Any] = [Line("command", ["FlagSet" if k == mode else "FlagReset", 2675 + k]) for k in (1, 2, 3, 4)]
            if mode != 4:
                cmds.append(Line("command", ["WorkSetConst", 16713, 0]))
            return cmds

        def _jump_if_not_mode(mode: int, lbl: str) -> list[Any]:
            return [
                Line("command", ["StackPushFlag", 2675 + mode]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, lbl]),
            ]

        def _jump_if_mode(mode: int, lbl: str) -> list[Any]:
            return [
                Line("command", ["StackPushFlag", 2675 + mode]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, lbl]),
            ]

        def _flag_branch(chk_flag: int, tag_b: str, on_true: list[Any], on_false: list[Any]) -> list[Any]:
            return [
                Line("command", ["StackPushFlag", chk_flag]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag_b}_f"]),
                *on_true,
                Line("command", ["VMJump", f"lbl_{tag_b}_e"]),
                Line("label", [f"lbl_{tag_b}_f"]),
                *on_false,
                Line("label", [f"lbl_{tag_b}_e"]),
            ]

        def _build_mode2_state(tag: str, include_warp: bool = False) -> list[Any]:
            def _m2_stage_cmds(is_w2: bool) -> list[Any]:
                ver = "w2" if is_w2 else "b2"
                active_var, inactive_var = (16625, 16626) if is_w2 else (16626, 16625)
                set_997, rst_998 = ("FlagSet", "FlagReset") if is_w2 else ("FlagReset", "FlagSet")
                nr_set, nr_rst = (836, 835) if is_w2 else (835, 836)
                s2_extra = [Line("command", ["FlagSet", 832])] if is_w2 else []
                return [
                    Line("command", [set_997, 997]),
                    Line("command", [rst_998, 998]),
                    Line("command", ["WorkSetConst", inactive_var, 0]),
                    Line("command", ["StackPushFlag", 2681]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{tag}_{ver}_s1"]),
                    Line("command", ["WorkSetConst", active_var, 3]),
                    *[Line("command", ["WorkSetConst", v, 1]) for v in (16629, 16630, 16631, 16632, 16635)],
                    Line("command", ["FlagSet", nr_set]),
                    Line("command", ["FlagReset", nr_rst]),
                    *s2_extra,
                    Line("command", ["FlagSet", 830]),
                    Line("command", ["WorkSetConst", 16640, 1]),
                    Line("command", ["StackPushFlag", 2672]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{tag}_{ver}_c1"]),
                    Line("command", ["WorkSetConst", 16639, 2]),
                    Line("command", ["FlagSet", 1036]),
                    Line("command", ["VMJump", f"lbl_{tag}_g19_chk"]),
                    Line("label", [f"lbl_{tag}_{ver}_c1"]),
                    Line("command", ["WorkSetConst", 16639, 1]),
                    Line("command", ["FlagReset", 1036]),
                    Line("command", ["VMJump", f"lbl_{tag}_g19_chk"]),
                    Line("label", [f"lbl_{tag}_{ver}_s1"]),
                    *(
                        [
                            cmd
                            for k in range(4)
                            for cmd in _flag_branch(
                                2689 + k,
                                f"{tag}_{ver}_sw{k}",
                                [Line("command", ["WorkSetConst", 16629 + k, 1])],
                                [Line("command", ["WorkSetConst", 16629 + k, 0])],
                            )
                        ]
                        if not is_w2
                        else [Line("command", ["WorkSetConst", v, 0]) for v in (16629, 16630, 16631, 16632)]
                    ),
                    Line("command", ["WorkSetConst", 16635, 0]),
                    Line("command", ["FlagReset", 835]),
                    Line("command", ["FlagReset", 836]),
                    Line("command", ["FlagReset", 830]),
                    Line("command", ["FlagReset", 1036]),
                    Line("command", ["WorkSetConst", 16639, 0]),
                    Line("command", ["WorkSetConst", 16640, 0]),
                    Line("command", ["StackPushFlag", 2673]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{tag}_{ver}_s0"]),
                    Line("command", ["WorkSetConst", active_var, 2]),
                    Line("command", ["VMJump", f"lbl_{tag}_g19_chk"]),
                    Line("label", [f"lbl_{tag}_{ver}_s0"]),
                    Line("command", ["WorkSetConst", active_var, 1]),
                ]

            cmds: list[Any] = [
                *_set_mode(2),
                Line("command", ["WorkSetConst", 16452, 1]),
                Line("command", ["WorkSetConst", 16624, 4]),
                Line("command", ["WorkSetConst", 16582, 4]),
                Line("command", ["FlagSet", 829]),
                Line("command", ["FlagSet", 1029]),
                Line("command", ["FlagReset", 975]),
                Line("command", ["FlagReset", 364]),
                Line("command", ["StackPushFlag", 2688]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_m2_done_chk"]),
                Line("command", ["FlagReset", 909]),
                Line("command", ["FlagReset", 976]),
                Line("command", ["FlagSet", 977]),
                Line("command", ["FlagSet", 831]),
                Line("command", ["FlagSet", 833]),
                Line("command", ["FlagSet", 834]),
                Line("command", ["FlagReset", 837]),
                Line("command", ["FlagReset", 838]),
                Line("command", ["FlagSet", 839]),
                Line("command", ["StackPush", 16642]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_16642_ok"]),
                Line("command", ["WorkSetConst", 16642, 1]),
                Line("label", [f"lbl_{tag}_16642_ok"]),
                Line("command", ["StackPush", 16643]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_16643_ok"]),
                Line("command", ["WorkSetConst", 16643, 1]),
                Line("label", [f"lbl_{tag}_16643_ok"]),
                Line("command", ["StoreVersion", 32800]),
                Line("command", ["WorkCmpConst", 32800, 23]),
                Line("command", ["VMJumpIf", 5, f"lbl_{tag}_w2"]),
                *_m2_stage_cmds(False),
                Line("command", ["VMJump", f"lbl_{tag}_g19_chk"]),
                Line("label", [f"lbl_{tag}_w2"]),
                *_m2_stage_cmds(True),
                Line("label", [f"lbl_{tag}_g19_chk"]),
                Line("command", ["StackPushFlag", 2660]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_g19_set"]),
                Line("command", ["FlagReset", 832]),
                Line("command", ["VMJump", f"lbl_{tag}_cut_chk"]),
                Line("label", [f"lbl_{tag}_g19_set"]),
                Line("command", ["FlagSet", 832]),
                Line("label", [f"lbl_{tag}_cut_chk"]),
            ]
            if include_warp:
                cmds.extend([
                    Line("command", ["StackPushFlag", 2682]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{tag}_chk_cutscene"]),
                    Line("command", ["WorkSetConst", 16646, 3]),
                    Line("command", ["ObjInitWarpGPos", 2, 800, 65531, 241]),
                    Line("command", ["MapReplaceSetEvent", 5, 0, 0]),
                    Line("command", ["MapReplaceSetEvent", 6, 1, 1]),
                    Line("command", ["FlagReset", 1002]),
                    Line("command", ["FlagSet", 855]),
                    Line("command", ["FlagSet", 856]),
                    Line("command", ["VMJump", f"lbl_{tag}_done"]),
                    Line("label", [f"lbl_{tag}_chk_cutscene"]),
                    Line("command", ["StackPush", 16646]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{tag}_mr_pre"]),
                    Line("command", ["VMJump", f"lbl_{tag}_done"]),
                    Line("label", [f"lbl_{tag}_mr_pre"]),
                    Line("command", ["MapReplaceSetEvent", 5, 1, 1]),
                    Line("command", ["MapReplaceSetEvent", 6, 0, 0]),
                    Line("command", ["StackPush", 16646]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["StackPush", 16646]),
                    Line("command", ["StackPushConst", 3]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["StackCmp", 6]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{tag}_done"]),
                    Line("command", ["WorkSetConst", 16646, 1]),
                    Line("command", ["VMJump", f"lbl_{tag}_done"]),
                ])
            else:
                cmds.append(Line("command", ["VMJump", f"lbl_{tag}_done"]))
            cmds.extend([
                Line("label", [f"lbl_{tag}_m2_done_chk"]),
                Line("command", ["WorkSetConst", 16625, 0]),
                Line("command", ["WorkSetConst", 16626, 0]),
                *[Line("command", ["WorkSetConst", v, 1]) for v in (16629, 16630, 16631, 16632, 16635)],
                Line("command", ["WorkSetConst", 16639, 2]),
                Line("command", ["WorkSetConst", 16640, 2]),
                Line("command", ["WorkSetConst", 16642, 2]),
                Line("command", ["WorkSetConst", 16643, 2]),
                Line("command", ["WorkSetConst", 16646, 4]),
                *[Line("command", ["FlagSet", fl]) for fl in (830, 831, 832, 835, 836, 837, 997, 998, 1036)],
                Line("label", [f"lbl_{tag}_done"]),
            ])
            return cmds

        def _build_mode3_state(tag: str) -> list[Any]:
            w2_switches = []
            for k in range(4):
                w2_switches.extend(_flag_branch(
                    2663 + k,
                    f"{tag}_w2sw{k}",
                    [Line("command", ["WorkSetConst", 16629 + k, 1])],
                    [Line("command", ["WorkSetConst", 16629 + k, 0])],
                ))
            return [
                *_set_mode(3),
                Line("command", ["WorkSetConst", 16452, 2]),
                Line("command", ["WorkSetConst", 16624, 4]),
                Line("command", ["WorkSetConst", 16582, 4]),
                Line("command", ["FlagSet", 829]),
                Line("command", ["FlagSet", 1029]),
                Line("command", ["FlagSet", 975]),
                Line("command", ["FlagSet", 364]),
                Line("command", ["WorkSetConst", 16625, 0]),
                Line("command", ["WorkSetConst", 16626, 0]),
                Line("command", ["StackPushFlag", 2685]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_m3_prog"]),
                Line("command", ["WorkSetConst", 16627, 3]),
                Line("command", ["WorkSetConst", 16628, 4]),
                *[Line("command", ["WorkSetConst", v, 1]) for v in (16629, 16630, 16631, 16632, 16634, 16635, 16644, 16645)],
                *[Line("command", ["WorkSetConst", v, 2]) for v in (16639, 16640, 16641, 16642, 16643, 16677)],
                *[Line("command", ["FlagSet", fl]) for fl in list(range(830, 846)) + [847, 848, 854, 909, 976, 977, 997, 998, 1026, 1036]],
                Line("command", ["FlagReset", 846]),
                Line("command", ["VMJump", f"lbl_{tag}_done"]),
                Line("label", [f"lbl_{tag}_m3_prog"]),
                Line("command", ["FlagReset", 976]),
                Line("command", ["FlagSet", 977]),
                Line("command", ["FlagReset", 1026]),
                Line("command", ["FlagReset", 846]),
                Line("command", ["FlagSet", 833]),
                Line("command", ["FlagSet", 834]),
                Line("command", ["FlagSet", 830]),
                Line("command", ["FlagSet", 831]),
                Line("command", ["StackPushFlag", 2680]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_r1126_open"]),
                Line("command", ["WorkSetConst", 16635, 1]),
                Line("command", ["WorkSetConst", 16640, 1]),
                Line("command", ["StoreVersion", 32800]),
                Line("command", ["WorkCmpConst", 32800, 23]),
                Line("command", ["VMJumpIf", 5, f"lbl_{tag}_m3_w2"]),
                Line("command", ["FlagSet", 836]),
                Line("command", ["FlagReset", 835]),
                *[Line("command", ["WorkSetConst", v, 1]) for v in (16629, 16630, 16631, 16632)],
                Line("command", ["VMJump", f"lbl_{tag}_m3_c_chk"]),
                Line("label", [f"lbl_{tag}_m3_w2"]),
                Line("command", ["FlagSet", 835]),
                Line("command", ["FlagReset", 836]),
                *[Line("command", ["WorkSetConst", v, 1]) for v in (16629, 16630, 16631, 16632)],
                Line("label", [f"lbl_{tag}_m3_c_chk"]),
                *_flag_branch(
                    2671,
                    f"{tag}_m3_c35",
                    [Line("command", ["WorkSetConst", 16639, 2]), Line("command", ["FlagSet", 1036])],
                    [Line("command", ["WorkSetConst", 16639, 1]), Line("command", ["FlagReset", 1036])],
                ),
                Line("command", ["VMJump", f"lbl_{tag}_lower_chk"]),
                Line("label", [f"lbl_{tag}_r1126_open"]),
                *w2_switches,
                Line("command", ["WorkSetConst", 16635, 0]),
                Line("command", ["FlagReset", 835]),
                Line("command", ["FlagReset", 836]),
                Line("command", ["FlagReset", 1036]),
                Line("command", ["WorkSetConst", 16639, 0]),
                Line("command", ["WorkSetConst", 16640, 0]),
                Line("label", [f"lbl_{tag}_lower_chk"]),
                *_flag_branch(
                    2667,
                    f"{tag}_m3_34",
                    [Line("command", ["WorkSetConst", 16634, 1])],
                    [Line("command", ["WorkSetConst", 16634, 0])],
                ),
                *_flag_branch(
                    2668,
                    f"{tag}_m3_44",
                    [Line("command", ["WorkSetConst", 16644, 1]), Line("command", ["WorkSetConst", 16645, 1]), Line("command", ["FlagSet", 842]), Line("command", ["FlagSet", 843])],
                    [Line("command", ["WorkSetConst", 16644, 0]), Line("command", ["WorkSetConst", 16645, 0]), Line("command", ["FlagSet", 842]), Line("command", ["FlagSet", 843])],
                ),
                *_flag_branch(
                    2669,
                    f"{tag}_m3_27a",
                    [Line("command", ["WorkSetConst", 16627, 3])],
                    _flag_branch(
                        2668,
                        f"{tag}_m3_27b",
                        [Line("command", ["WorkSetConst", 16627, 1])],
                        [Line("command", ["WorkSetConst", 16627, 0])],
                    ),
                ),
                *_flag_branch(
                    2670,
                    f"{tag}_m3_77a",
                    [Line("command", ["WorkSetConst", 16677, 2]), Line("command", ["FlagSet", 840]), Line("command", ["FlagSet", 841])],
                    [
                        Line("command", ["FlagReset", 840]),
                        Line("command", ["FlagReset", 841]),
                        *_flag_branch(
                            2669,
                            f"{tag}_m3_77b",
                            [Line("command", ["WorkSetConst", 16677, 1])],
                            [Line("command", ["WorkSetConst", 16677, 0])],
                        ),
                    ],
                ),
                *_flag_branch(
                    2662,
                    f"{tag}_m3_28a",
                    [
                        Line("command", ["WorkSetConst", 16628, 4]),
                        Line("command", ["WorkSetConst", 16641, 2]),
                        *[Line("command", ["FlagSet", fl]) for fl in (844, 845, 847, 848, 909)],
                        Line("command", ["FlagReset", 854]),
                    ],
                    _flag_branch(
                        2661,
                        f"{tag}_m3_28b",
                        [
                            Line("command", ["WorkSetConst", 16628, 2]),
                            Line("command", ["WorkSetConst", 16641, 1]),
                            *[Line("command", ["FlagReset", fl]) for fl in (844, 845, 848, 854)],
                            Line("command", ["FlagSet", 847]),
                            Line("command", ["FlagSet", 909]),
                        ],
                        [
                            Line("command", ["WorkSetConst", 16641, 0]),
                            *[Line("command", ["FlagReset", fl]) for fl in (844, 845, 847, 909)],
                            Line("command", ["FlagSet", 848]),
                            Line("command", ["FlagSet", 854]),
                            *_flag_branch(
                                2669,
                                f"{tag}_m3_28c",
                                [Line("command", ["WorkSetConst", 16628, 1])],
                                [Line("command", ["WorkSetConst", 16628, 0])],
                            ),
                        ],
                    ),
                ),
                Line("command", ["StackPushFlag", 2684]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, f"lbl_{tag}_g19_set"]),
                Line("command", ["FlagReset", 832]),
                Line("command", ["VMJump", f"lbl_{tag}_done"]),
                Line("label", [f"lbl_{tag}_g19_set"]),
                Line("command", ["FlagSet", 832]),
                Line("label", [f"lbl_{tag}_done"]),
            ]

        def _build_p2_state(tag: str) -> list[Any]:
            return [
                *_set_mode(4),
                Line("command", ["WorkSetConst", 16452, 3]),
                Line("command", ["WorkSetConst", 16582, 4]),
                Line("command", ["WorkSetConst", 16624, 4]),
                Line("command", ["WorkSetConst", 16625, 0]),
                Line("command", ["WorkSetConst", 16626, 0]),
                Line("command", ["WorkSetConst", 16627, 3]),
                Line("command", ["WorkSetConst", 16628, 4]),
                *[Line("command", ["WorkSetConst", v, 1]) for v in (16629, 16630, 16631, 16632, 16634, 16635, 16644, 16645)],
                *[Line("command", ["WorkSetConst", v, 2]) for v in (16639, 16640, 16641, 16642, 16643)],
                Line("command", ["WorkSetConst", 16677, 0]),
                Line("command", ["FlagReset", 364]),
                Line("command", ["FlagReset", 840]),
                Line("command", ["FlagReset", 841]),
                Line("command", ["FlagReset", 977]),
                Line("command", ["FlagReset", 2686]),
                *[Line("command", ["FlagSet", fl]) for fl in list(range(829, 840)) + [842, 843, 844, 845, 847, 848, 854, 909, 975, 976, 997, 998, 1026, 1036]],
                Line("command", ["FlagReset", 2793]),
                *_flag_branch(
                    429,
                    f"{tag}_p2_429",
                    [Line("command", ["FlagReset", 1029]), Line("command", ["FlagSet", 846])],
                    [Line("command", ["FlagReset", 846]), Line("command", ["FlagSet", 1029])],
                ),
            ]

        def _hide_p2_balls(tag: str, pairs: list[tuple[int, int]], extra: list[Any] | None = None) -> list[Any]:
            cmds: list[Any] = [*_jump_if_not_mode(4, f"lbl_{tag}_balls_skip")]
            if extra:
                cmds.extend(extra)
            for idx_b, (actor_id, item_flag) in enumerate(pairs):
                lbl_b = f"lbl_{tag}_ball_{idx_b}"
                cmds.extend([
                    Line("command", ["StackPushFlag", item_flag]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, lbl_b]),
                    Line("command", ["ActorSetGPos", actor_id, 0, 0, 0, 0]),
                    Line("label", [lbl_b]),
                ])
            cmds.append(Line("label", [f"lbl_{tag}_balls_skip"]))
            return cmds

        # PWT (s382): set mode 1 when PWT Frigate starts (flag 2683) and restore on map load until done (flag 2687)
        if len(scripts_narc.files) > 382 and scripts_narc.files[382]:
            sf_382 = disassemble(scripts_narc.files[382])
            mod_382 = _inj_after_cmd(sf_382, ["WorkSetConst", 16624, 1], [
                *_set_mode(1),
                Line("command", ["FlagReset", 2674]),
                Line("command", ["FlagReset", 2675]),
                Line("command", ["WorkSetConst", 16452, 0]),
                Line("command", ["FlagSet", 2683]),
                Line("command", ["FlagSet", 1029]),
                Line("command", ["FlagReset", 829]),
                Line("command", ["FlagReset", 830]),
                Line("command", ["FlagReset", 831]),
                Line("command", ["FlagReset", 975]),
                Line("command", ["FlagReset", 364]),
            ])
            for lbl_382 in ("scr4", "scr16"):
                idx_382 = sf_382.find_label(lbl_382)
                if idx_382 != -1:
                    t_382 = f"pwt_{lbl_382}"
                    sf_382.lines[idx_382 + 1 : idx_382 + 1] = [
                        Line("command", ["StackPushFlag", 2683]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["StackPushFlag", 2687]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["StackCmp", 7]),
                        Line("command", ["VMJumpIf", 255, f"lbl_{t_382}_done"]),
                        *_set_mode(1),
                        Line("command", ["WorkSetConst", 16582, 3]),
                        Line("command", ["WorkSetConst", 16452, 0]),
                        Line("command", ["WorkSetConst", 16624, 1]),
                        Line("command", ["StackPushFlag", 2674]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, f"lbl_{t_382}_chk3"]),
                        Line("command", ["WorkSetConst", 16624, 2]),
                        Line("label", [f"lbl_{t_382}_chk3"]),
                        Line("command", ["StackPushFlag", 2675]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, f"lbl_{t_382}_flags"]),
                        Line("command", ["WorkSetConst", 16624, 3]),
                        Line("label", [f"lbl_{t_382}_flags"]),
                        Line("command", ["FlagSet", 1029]),
                        Line("command", ["FlagReset", 829]),
                        Line("command", ["FlagReset", 830]),
                        Line("command", ["FlagReset", 831]),
                        Line("command", ["FlagReset", 975]),
                        Line("command", ["FlagReset", 364]),
                        Line("label", [f"lbl_{t_382}_done"]),
                    ]
                    mod_382 = True
            if mod_382:
                scripts_narc.files[382] = bytes(assemble(sf_382))
                modified_scripts = True

        def _sync_ow_init(ow_id: int, new_init: bytes) -> None:
            nonlocal modified_entities
            if a126 is None or len(a126.files) <= ow_id or not a126.files[ow_id]:
                return
            raw_ow = bytearray(a126.files[ow_id])
            if len(raw_ow) < 8:
                return
            calc = 8 + raw_ow[4] * 20 + raw_ow[5] * 36 + raw_ow[6] * 20 + raw_ow[7] * 22
            if calc <= len(raw_ow):
                a126.files[ow_id] = bytes(raw_ow[:calc]) + new_init
                modified_entities = True

        # Route 21 / Seaside Cave (s926, s1028, s1030): set mode 2 & load Route 21 state on map load / boarding,
        # and ensure Frigate model (MapReplaceSetEvent 5, 1, 1) is queued in Seaside Cave (z514/z515) before scr3
        for sc_sid, sc_ow in ((1028, 327), (1030, 390)):
            if len(scripts_narc.files) > sc_sid and scripts_narc.files[sc_sid]:
                sf_sc = disassemble(scripts_narc.files[sc_sid])
                new_idx = (max(sf_sc.script_links.keys()) + 1) if sf_sc.script_links else 0
                new_lbl = f"scr{new_idx}"
                sf_sc.lines.extend([
                    Line("label", [new_lbl]),
                    Line("command", ["StackPushFlag", 2682]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["StackPushFlag", 2688]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["StackCmp", 7]),
                    Line("command", ["VMJumpIf", 255, f"lbl_{sc_sid}_skip_mr"]),
                    Line("command", ["MapReplaceSetEvent", 5, 1, 1]),
                    Line("command", ["MapReplaceSetEvent", 6, 0, 0]),
                    Line("label", [f"lbl_{sc_sid}_skip_mr"]),
                    Line("command", ["VMHalt"]),
                ])
                sf_sc.script_links[new_idx] = new_lbl
                scripts_narc.files[sc_sid] = bytes(assemble(sf_sc))
                init_sc = struct.pack("<HHHHHHH", 2, new_idx + 1, 0, 4, new_idx + 1, 0, 0)
                if len(scripts_narc.files) > sc_sid + 1:
                    scripts_narc.files[sc_sid + 1] = init_sc
                _sync_ow_init(sc_ow, init_sc)
                modified_scripts = True
        if len(scripts_narc.files) > 926 and scripts_narc.files[926]:
            sf_926 = disassemble(scripts_narc.files[926])
            mod_926 = _inj_after_cmd(sf_926, ["WorkSetConst", 16646, 3], [Line("command", ["FlagSet", 2682])])
            for lbl in ("scr0", "scr1", "scr2"):
                idx_l = sf_926.find_label(lbl)
                if idx_l != -1:
                    sf_926.lines[idx_l + 1 : idx_l + 1] = _build_mode2_state(f"r21_{lbl}", include_warp=True)
                    mod_926 = True
            if mod_926:
                scripts_narc.files[926] = bytes(assemble(sf_926))
                modified_scripts = True

        # Giant Chasm (s462, s466): set mode 3 & load Giant Chasm state on map load
        for gc_sid, gc_lbls in ((462, ("scr0", "scr1", "scr7")), (466, ("scr7", "scr8"))):
            if len(scripts_narc.files) > gc_sid and scripts_narc.files[gc_sid]:
                sf_gc = disassemble(scripts_narc.files[gc_sid])
                mod_gc = False
                for lbl in gc_lbls:
                    idx_l = sf_gc.find_label(lbl)
                    if idx_l != -1:
                        sf_gc.lines[idx_l + 1 : idx_l + 1] = _build_mode3_state(f"gc_{gc_sid}_{lbl}")
                        mod_gc = True
                if mod_gc:
                    scripts_narc.files[gc_sid] = bytes(assemble(sf_gc))
                    modified_scripts = True

        # Postgame P2 Lab (s476 z238 exterior + s478 z239 interior): set mode 4 on map load and on z238 gangplank
        if len(scripts_narc.files) > 476 and scripts_narc.files[476]:
            sf_p2e = disassemble(scripts_narc.files[476])
            new_idx_476 = (max(sf_p2e.script_links.keys()) + 1) if sf_p2e.script_links else 0
            new_lbl_476 = f"scr{new_idx_476}"
            trig_idx_476 = new_idx_476 + 1
            trig_lbl_476 = f"scr{trig_idx_476}"
            sf_p2e.lines.extend([
                Line("label", [new_lbl_476]),
                *_build_p2_state("476"),
                Line("command", ["VMHalt"]),
                Line("label", [trig_lbl_476]),
                Line("command", ["WorkSetConst", 16713, 1]),
                *_jump_if_mode(4, "lbl_476_trig_done"),
                *_build_p2_state("476_trig"),
                Line("label", ["lbl_476_trig_done"]),
                Line("command", ["VMHalt"]),
            ])
            sf_p2e.script_links[new_idx_476] = new_lbl_476
            sf_p2e.script_links[trig_idx_476] = trig_lbl_476
            scripts_narc.files[476] = bytes(assemble(sf_p2e))
            init_477 = struct.pack("<HHHHHHH", 2, new_idx_476 + 1, 0, 4, new_idx_476 + 1, 0, 0)
            if len(scripts_narc.files) > 477:
                scripts_narc.files[477] = init_477
            if a126 is not None and len(a126.files) > 294 and a126.files[294]:
                raw_294 = bytearray(a126.files[294])
                if len(raw_294) >= 8:
                    fc_294, nc_294, wc_294, tc_294 = raw_294[4], raw_294[5], raw_294[6], raw_294[7]
                    trig_off_294 = 8 + fc_294 * 20 + nc_294 * 36 + wc_294 * 20 + tc_294 * 22
                    if trig_off_294 <= len(raw_294):
                        trig_rec_294 = struct.pack("<11H", trig_idx_476 + 1, 0, 16713, 0, 0, 728, 716, 1, 1, 0, 0)
                        new_294 = bytearray(raw_294[:trig_off_294]) + trig_rec_294 + init_477
                        new_294[7] = tc_294 + 1
                        struct.pack_into("<I", new_294, 0, trig_off_294 + 22 - 4)
                        a126.files[294] = bytes(new_294)
                        modified_entities = True
            modified_scripts = True
        if len(scripts_narc.files) > 478 and scripts_narc.files[478]:
            sf_478 = disassemble(scripts_narc.files[478])
            mod_478 = False
            for lbl in ("scr2", "scr4"):
                idx_l = sf_478.find_label(lbl)
                if idx_l != -1:
                    sf_478.lines[idx_l + 1 : idx_l + 1] = _build_p2_state(f"478_{lbl}")
                    mod_478 = True
            if mod_478:
                scripts_narc.files[478] = bytes(assemble(sf_478))
                modified_scripts = True

        # s1110 (Bridge): allow P2 Lab Colress battle/gift (scr5 -> lbl6_13) before Hall of Fame when in mode 4
        if len(scripts_narc.files) > 1110 and scripts_narc.files[1110]:
            sf_1110 = disassemble(scripts_narc.files[1110])
            mod_1110 = _inj_after_cmd(sf_1110, ["WorkSetConst", 16627, 3], [
                *_jump_if_not_mode(3, "lbl_1110_2533_skip"),
                Line("command", ["FlagSet", 2669]),
                Line("label", ["lbl_1110_2533_skip"]),
            ])
            scr5_1110 = sf_1110.find_label("scr5")
            if scr5_1110 != -1 and sf_1110.find_label("lbl6_13") != -1:
                sf_1110.lines[scr5_1110 + 2 : scr5_1110 + 2] = _jump_if_mode(4, "lbl6_13")
                mod_1110 = True
            if mod_1110:
                scripts_narc.files[1110] = bytes(assemble(sf_1110))
                modified_scripts = True

        def _make_deck_sync(tag: str) -> list[Any]:
            return [
                *_jump_if_not_mode(2, f"lbl_{tag}_not_m2"),
                *_build_mode2_state(f"{tag}_m2", include_warp=False),
                Line("command", ["VMJump", f"lbl_{tag}_sync_end"]),
                Line("label", [f"lbl_{tag}_not_m2"]),
                *_jump_if_not_mode(3, f"lbl_{tag}_not_m3"),
                *_build_mode3_state(f"{tag}_m3"),
                Line("command", ["VMJump", f"lbl_{tag}_sync_end"]),
                Line("label", [f"lbl_{tag}_not_m3"]),
                *_jump_if_not_mode(4, f"lbl_{tag}_sync_end"),
                *_build_p2_state(f"{tag}_m4"),
                Line("label", [f"lbl_{tag}_sync_end"]),
            ]

        # s1104 (Deck): guard Postgame Colress (1029) to mode 4, set PWT done (2687), track Grunt 19 & PWT mid-progress
        if len(scripts_narc.files) > 1104 and scripts_narc.files[1104]:
            sf_1104 = disassemble(scripts_narc.files[1104])
            mod_1104 = False
            for pwt_step, pwt_flag in ((2, 2674), (3, 2675)):
                if _inj_after_cmd(sf_1104, ["WorkSetConst", 16624, pwt_step], [
                    *_jump_if_not_mode(1, f"lbl_1104_pwt_s{pwt_step}"),
                    Line("command", ["FlagSet", pwt_flag]),
                    Line("label", [f"lbl_1104_pwt_s{pwt_step}"]),
                ]):
                    mod_1104 = True
            if _inj_after_cmd(sf_1104, ["WorkSetConst", 16624, 4], [Line("command", ["FlagSet", 2687])]):
                mod_1104 = True
            for r21_step_var in (16626, 16625):
                if _inj_after_cmd(sf_1104, ["WorkSetConst", r21_step_var, 2], [
                    Line("command", ["FlagSet", 2673]),
                ]):
                    mod_1104 = True
            if _inj_after_cmd(sf_1104, ["FlagSet", 832], [
                *_jump_if_not_mode(2, "lbl_1104_not_r21"),
                Line("command", ["FlagSet", 2660]),
                Line("command", ["ObjInitWarpGPos", 2, 17, 0, 43]),
                Line("label", ["lbl_1104_not_r21"]),
                *_jump_if_not_mode(3, "lbl_1104_not_gc"),
                Line("command", ["FlagSet", 2684]),
                Line("label", ["lbl_1104_not_gc"]),
            ]):
                mod_1104 = True
            scr2_1104 = sf_1104.find_label("scr2")
            if scr2_1104 != -1:
                ins_scr2 = scr2_1104 + 2 if (scr2_1104 + 1 < len(sf_1104.lines) and sf_1104.lines[scr2_1104 + 1].parts[:1] == ["VMCall"]) else scr2_1104 + 1
                sf_1104.lines[ins_scr2 : ins_scr2] = [
                    *_jump_if_mode(4, "lbl_1104_allow_p2"),
                    Line("command", ["FlagSet", 1029]),
                    Line("command", ["VMHalt"]),
                    Line("label", ["lbl_1104_allow_p2"]),
                ]
                mod_1104 = True
            lbl1_8_1104 = sf_1104.find_label("lbl1_8")
            lbl1_10_1104 = sf_1104.find_label("lbl1_10")
            lbl1_11_1104 = sf_1104.find_label("lbl1_11")
            if lbl1_8_1104 != -1 and lbl1_10_1104 != -1 and lbl1_11_1104 != -1:
                # Insert lbl_1104_p2_warps before ObjInitWarpGPos 4, 0, 0, 0 under lbl1_10 and dispatch all 4 modes on fade
                for k in range(lbl1_10_1104 + 1, min(len(sf_1104.lines), lbl1_10_1104 + 10)):
                    if sf_1104.lines[k].type == "command" and sf_1104.lines[k].parts == ["ObjInitWarpGPos", 4, 0, 0, 0]:
                        sf_1104.lines.insert(k, Line("label", ["lbl_1104_p2_warps"]))
                        sf_1104.lines[lbl1_8_1104 + 1 : lbl1_8_1104 + 1] = [
                            *_jump_if_not_mode(1, "lbl_1104_chk2"),
                            Line("command", ["ObjInitWarpGPos", 6, 0, 0, 0]),
                            Line("command", ["ObjInitWarpGPos", 7, 0, 0, 0]),
                            Line("command", ["VMJump", "lbl1_11"]),
                            Line("label", ["lbl_1104_chk2"]),
                            *_jump_if_not_mode(2, "lbl_1104_chk34"),
                            Line("command", ["ObjInitWarpGPos", 4, 0, 0, 0]),
                            Line("command", ["ObjInitWarpGPos", 7, 0, 0, 0]),
                            Line("command", ["StackPushFlag", 2660]),
                            Line("command", ["StackPushConst", 0]),
                            Line("command", ["StackCmp", 1]),
                            Line("command", ["VMJumpIf", 255, "lbl_1104_stairs_ok"]),
                            Line("command", ["ObjInitWarpGPos", 2, 0, 0, 0]),
                            Line("label", ["lbl_1104_stairs_ok"]),
                            Line("command", ["VMJump", "lbl1_11"]),
                            Line("label", ["lbl_1104_chk34"]),
                            *_jump_if_mode(3, "lbl_1104_p2_warps"),
                            *_jump_if_not_mode(4, "lbl_1104_p2_warps"),
                            Line("command", ["ObjInitWarpGPos", 0, 0, 0, 0]),
                            Line("command", ["ObjInitWarpGPos", 1, 0, 0, 0]),
                            Line("command", ["ObjInitWarpGPos", 2, 0, 0, 0]),
                            Line("command", ["ObjInitWarpGPos", 3, 0, 0, 0]),
                            Line("command", ["VMJump", "lbl_1104_p2_warps"]),
                        ]
                        mod_1104 = True
                        break
            for lbl_s in ("scr0", "scr1"):
                idx_s = sf_1104.find_label(lbl_s)
                if idx_s != -1:
                    sf_1104.lines[idx_s + 1 : idx_s + 1] = [
                        *_make_deck_sync(f"1104_{lbl_s}"),
                        *_hide_p2_balls(f"1104_{lbl_s}", [(26, 1478), (27, 1479)]),
                    ]
                    mod_1104 = True
            scr22_1104 = sf_1104.find_label("scr22")
            if scr22_1104 != -1:
                sf_1104.lines[scr22_1104 + 1 : scr22_1104 + 1] = [
                    Line("command", ["FlagGet", 2660, 32800]),
                    Line("command", ["WorkCmpConst", 32800, 1]),
                    Line("command", ["VMJumpIf", 5, "lbl_1104_scr22_ensure"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                    Line("label", ["lbl_1104_scr22_ensure"]),
                    Line("command", ["FlagGet", 832, 32800]),
                    Line("command", ["WorkCmpConst", 32800, 0]),
                    Line("command", ["VMJumpIf", 1, "lbl_1104_scr22_ok"]),
                    Line("command", ["FlagReset", 832]),
                    Line("command", ["ActorAdd", 14]),
                    Line("command", ["ActorAdd", 15]),
                    Line("label", ["lbl_1104_scr22_ok"]),
                ]
                mod_1104 = True
            if mod_1104:
                scripts_narc.files[1104] = bytes(assemble(sf_1104))
                modified_scripts = True

        # Dynamic progress hooks for North Rooms (s1106 B2 R21 / W2 Chasm, s1126 W2 R21 / B2 Chasm)
        for room_sid, room_src_flag in (
            (1106, 835),
            (1126, 836),
        ):
            if len(scripts_narc.files) > room_sid and scripts_narc.files[room_sid]:
                sf_rm = disassemble(scripts_narc.files[room_sid])
                extra_rm: list[Any] = [
                    *_jump_if_not_mode(2, f"lbl_rm_{room_sid}_chk3"),
                    Line("command", ["FlagSet", 2681]),
                ]
                if room_sid == 1126:
                    extra_rm.append(Line("command", ["FlagSet", 2660]))
                extra_rm.extend([
                    Line("label", [f"lbl_rm_{room_sid}_chk3"]),
                    *_jump_if_not_mode(3, f"lbl_rm_{room_sid}_skip"),
                    Line("command", ["FlagSet", 2680]),
                    Line("label", [f"lbl_rm_{room_sid}_skip"]),
                ])
                if _inj_after_cmd(sf_rm, ["FlagSet", room_src_flag], extra_rm):
                    if room_sid == 1106:
                        for sw_k in range(4):
                            _inj_after_cmd(sf_rm, ["WorkSetConst", 16629 + sw_k, 1], [
                                *_jump_if_not_mode(2, f"lbl_rm1106_sw{sw_k}_chk3"),
                                Line("command", ["FlagSet", 2689 + sw_k]),
                                Line("label", [f"lbl_rm1106_sw{sw_k}_chk3"]),
                                *_jump_if_not_mode(3, f"lbl_rm1106_sw{sw_k}_skip"),
                                Line("command", ["FlagSet", 2663 + sw_k]),
                                Line("label", [f"lbl_rm1106_sw{sw_k}_skip"]),
                            ])
                    scripts_narc.files[room_sid] = bytes(assemble(sf_rm))
                    modified_scripts = True

        # Enforce active mode state table on s1116 (1F Deck) & clear NPCs/barriers in P2 Lab mode (flag 2679)
        if len(scripts_narc.files) > 1116 and scripts_narc.files[1116]:
            sf_1116 = disassemble(scripts_narc.files[1116])
            mod_1116 = False
            if _inj_after_cmd(sf_1116, ["WorkSetConst", 16639, 2], [
                *_jump_if_not_mode(2, "lbl_1116_c_chk3"),
                Line("command", ["FlagSet", 2672]),
                Line("label", ["lbl_1116_c_chk3"]),
                *_jump_if_not_mode(3, "lbl_1116_c_skip"),
                Line("command", ["FlagSet", 2671]),
                Line("label", ["lbl_1116_c_skip"]),
            ]):
                mod_1116 = True
            scr1_1116 = sf_1116.find_label("scr1")
            if scr1_1116 != -1 and sf_1116.find_label("lbl2_7") != -1:
                sf_1116.lines[scr1_1116 + 1 : scr1_1116 + 1] = _make_deck_sync("1116_s1")
                lbl2_7_pos = sf_1116.find_label("lbl_1116_s1_sync_end")
                sf_1116.lines[lbl2_7_pos + 2 : lbl2_7_pos + 2] = [
                    *_jump_if_not_mode(4, "lbl_1116_not_p2"),
                    Line("command", ["FlagSet", 837]),
                    Line("command", ["FlagSet", 997]),
                    Line("command", ["FlagSet", 998]),
                    Line("command", ["VMJump", "lbl2_7"]),
                    Line("label", ["lbl_1116_not_p2"]),
                ]
                mod_1116 = True
            scr2_1116 = sf_1116.find_label("scr2")
            if scr2_1116 != -1:
                sf_1116.lines[scr2_1116 + 1 : scr2_1116 + 1] = _make_deck_sync("1116_s2")
                mod_1116 = True
            if mod_1116:
                scripts_narc.files[1116] = bytes(assemble(sf_1116))
                modified_scripts = True

        # Enforce active mode state table on s1124 (z562 Giant Chasm deck)
        if len(scripts_narc.files) > 1124 and scripts_narc.files[1124]:
            sf_1124_sync = disassemble(scripts_narc.files[1124])
            mod_1124_sync = False
            for lbl_1124 in ("scr5", "scr6", "scr7"):
                idx_1124 = sf_1124_sync.find_label(lbl_1124)
                if idx_1124 != -1:
                    sf_1124_sync.lines[idx_1124 + 1 : idx_1124 + 1] = _make_deck_sync(f"1124_{lbl_1124}")
                    mod_1124_sync = True
            if mod_1124_sync:
                scripts_narc.files[1124] = bytes(assemble(sf_1124_sync))
                modified_scripts = True

        # Hide Frigate item balls in Mode 4 (without setting item flags) & track Mode 3 lower-deck milestones
        m3_hooks: dict[int, list[tuple[list[Any], int]]] = {
            1114: [(["WorkSetConst", 16628, 2], 2661), (["WorkSetConst", 16641, 2], 2662)],
            1122: [(["WorkSetConst", 16634, 1], 2667), (["WorkSetConst", 16644, 1], 2668), (["WorkSetConst", 16677, 2], 2670)],
            1128: [
                *[(["WorkSetConst", 16629 + k, 1], 2663 + k) for k in range(4)],
                (["WorkSetConst", 16645, 1], 2668),
                (["WorkSetConst", 16677, 2], 2670),
            ],
        }
        for hk_sid, hk_list in m3_hooks.items():
            if len(scripts_narc.files) > hk_sid and scripts_narc.files[hk_sid]:
                sf_hk = disassemble(scripts_narc.files[hk_sid])
                mod_hk = False
                for cmd_parts, dst_flag in hk_list:
                    if _inj_after_cmd(sf_hk, cmd_parts, [
                        *_jump_if_not_mode(3, f"lbl_{hk_sid}_{dst_flag}_skip"),
                        Line("command", ["FlagSet", dst_flag]),
                        Line("label", [f"lbl_{hk_sid}_{dst_flag}_skip"]),
                    ]):
                        mod_hk = True
                if hk_sid in (1122, 1128):
                    idx_scr0 = sf_hk.find_label("scr0")
                    if idx_scr0 != -1:
                        sf_hk.lines[idx_scr0 + 1 : idx_scr0 + 1] = [
                            *_jump_if_not_mode(4, f"lbl_{hk_sid}_scr0_p2_skip"),
                            *_build_p2_state(f"{hk_sid}_scr0_p2"),
                            Line("label", [f"lbl_{hk_sid}_scr0_p2_skip"]),
                        ]
                        mod_hk = True
                    extra_balls = [Line("command", ["WorkSetConst", v, 1]) for v in range(16714, 16719)] if hk_sid == 1122 else None
                    pairs_balls = [(12, 1287), (13, 1288), (14, 1290), (15, 1292 if hk_sid == 1122 else 1293)]
                    idx_scr1 = sf_hk.find_label("scr1")
                    if idx_scr1 != -1:
                        sf_hk.lines[idx_scr1 + 1 : idx_scr1 + 1] = _hide_p2_balls(f"{hk_sid}_scr1", pairs_balls, extra_balls)
                        mod_hk = True
                    if hk_sid == 1122:
                        # Password machine (scr11): never require Plasma Card / Flag 356 in either frigate
                        for idx_pw, ln_pw in enumerate(sf_hk.lines):
                            if ln_pw.type == "command" and ln_pw.parts == ["StackPushFlag", 356]:
                                sf_hk.lines[idx_pw] = Line("command", ["StackPushConst", 1])
                                mod_hk = True
                                break
                if mod_hk:
                    scripts_narc.files[hk_sid] = bytes(assemble(sf_hk))
                    modified_scripts = True

        for rm_sid, rm_ow, rm_pairs, preserve_init in (
            (1152, 358, [(0, 1291)], False),
            (1166, 365, [(2, 1289)], True),
        ):
            if len(scripts_narc.files) > rm_sid and scripts_narc.files[rm_sid]:
                sf_rm_b = disassemble(scripts_narc.files[rm_sid])
                new_idx_rm = (max(sf_rm_b.script_links.keys()) + 1) if sf_rm_b.script_links else 0
                new_lbl_rm = f"scr{new_idx_rm}"
                sf_rm_b.lines.extend([
                    Line("label", [new_lbl_rm]),
                    *_hide_p2_balls(f"{rm_sid}_p2", rm_pairs),
                    Line("command", ["VMHalt"]),
                ])
                sf_rm_b.script_links[new_idx_rm] = new_lbl_rm
                scripts_narc.files[rm_sid] = bytes(assemble(sf_rm_b))
                if len(scripts_narc.files) > rm_sid + 1:
                    hdr_rm = struct.pack("<HHH", 4, new_idx_rm + 1, 0)
                    orig_init = bytes(scripts_narc.files[rm_sid + 1]) if preserve_init else b""
                    if orig_init and orig_init != b"\x00\x00\x00\x00":
                        new_init_rm = hdr_rm + orig_init
                    else:
                        new_init_rm = hdr_rm + b"\x00\x00"
                    scripts_narc.files[rm_sid + 1] = new_init_rm
                    _sync_ow_init(rm_ow, new_init_rm)
                modified_scripts = True

        # s1112 (Route 21 departure): mark Route 21 Frigate done (2688) and keep 16452=1 (Route 21)
        if len(scripts_narc.files) > 1112 and scripts_narc.files[1112]:
            sf_1112 = disassemble(scripts_narc.files[1112])
            mod_1112 = _inj_after_cmd(sf_1112, ["WorkSetConst", 16646, 4], [Line("command", ["FlagSet", 2688])])
            for idx_12, ln_12 in enumerate(sf_1112.lines):
                if ln_12.type == "command" and ln_12.parts == ["WorkSetConst", 16452, 2]:
                    sf_1112.lines[idx_12] = Line("command", ["WorkSetConst", 16452, 1])
                    mod_1112 = True
            if mod_1112:
                scripts_narc.files[1112] = bytes(assemble(sf_1112))
                modified_scripts = True

        # s1208 (Giant Chasm Kyurem): mark Giant Chasm Frigate done (2685) and keep western roadblock (879) gated
        if len(scripts_narc.files) > 1208 and scripts_narc.files[1208]:
            sf_1208 = disassemble(scripts_narc.files[1208])
            mod_1208 = _inj_after_cmd(sf_1208, ["FlagSet", 885], [Line("command", ["FlagSet", 2685])])
            new_1208_lines = [l for l in sf_1208.lines if not (l.type == "command" and l.parts == ["FlagSet", 879])]
            if len(new_1208_lines) != len(sf_1208.lines):
                sf_1208.lines = new_1208_lines
                mod_1208 = True
            if mod_1208:
                scripts_narc.files[1208] = bytes(assemble(sf_1208))
                modified_scripts = True
    except Exception:
        pass

    # Driftveil Drawbridge (Script 506): remove Charizard party requirement from Youngster gift (flag 282)
    try:
        raw_506 = scripts_narc.files[506]
        if raw_506:
            sf_506 = disassemble(raw_506)
            changed_506 = False
            for i, line in enumerate(sf_506.lines):
                if (
                    line.type == "command"
                    and len(line.parts) >= 2
                    and line.parts[0] == "PokePartyFindBySpecies"
                    and line.parts[1] == 6
                ):
                    for j in range(i + 1, min(i + 6, len(sf_506.lines))):
                        jl = sf_506.lines[j]
                        if jl.type == "command" and jl.parts[0] == "VMJumpIf":
                            sf_506.lines[j] = Line("command", ["VMJump", jl.parts[-1]])
                            changed_506 = True
                            break
                    break
            if changed_506:
                scripts_narc.files[506] = bytes(assemble(sf_506))
                modified_scripts = True
    except Exception:
        pass

    # Icirrus City Fan Club Chairman (Script 238): grant flags 201/202/203 (25/50/99 levels) for any non-Egg
    try:
        raw_238 = scripts_narc.files[238]
        if raw_238:
            sf_238 = disassemble(raw_238)
            changed_238 = False
            new_238 = []
            for line in sf_238.lines:
                new_238.append(line)
                if not changed_238 and line.type == "command" and line.parts == ["WorkSub", 32804, 32803]:
                    new_238.extend([
                        Line("command", ["StackPushFlag", 201]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "ap_fanclub_chk202"]),
                        Line("command", ["WorkSetConst", 32804, 25]),
                        Line("command", ["VMJump", "ap_fanclub_done"]),
                        Line("label", ["ap_fanclub_chk202"]),
                        Line("command", ["StackPushFlag", 202]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "ap_fanclub_chk203"]),
                        Line("command", ["WorkSetConst", 32804, 50]),
                        Line("command", ["VMJump", "ap_fanclub_done"]),
                        Line("label", ["ap_fanclub_chk203"]),
                        Line("command", ["StackPushFlag", 203]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "ap_fanclub_done"]),
                        Line("command", ["WorkSetConst", 32804, 99]),
                        Line("label", ["ap_fanclub_done"]),
                    ])
                    changed_238 = True
            if changed_238:
                sf_238.lines = new_238
                scripts_narc.files[238] = bytes(assemble(sf_238))
                modified_scripts = True
    except Exception:
        pass

    # Abundant Shrine (Script 752): remove Landorus party + Dream Radar Therian Landorus requirements from Elder
    try:
        raw_752 = scripts_narc.files[752]
        if raw_752:
            sf_752 = disassemble(raw_752)
            changed_752 = False
            for i, line in enumerate(sf_752.lines):
                if line.type == "command" and line.parts == ["PokePartyFindEx", 645, 0, 32803, 32804]:
                    sf_752.lines[i] = Line("command", ["WorkSetConst", 32804, 1])
                    changed_752 = True
                elif line.type == "command" and line.parts == ["IsOneShotDRObtained_02F2", 7, 32805]:
                    sf_752.lines[i] = Line("command", ["WorkSetConst", 32805, 1])
                    changed_752 = True
            if changed_752:
                scripts_narc.files[752] = bytes(assemble(sf_752))
                modified_scripts = True
    except Exception:
        pass

    # Striaton City Pokemon Center (Script 16): remove Shaymin requirement from Gracidea gift (flag 381)
    try:
        raw_16 = scripts_narc.files[16]
        if raw_16:
            sf_16 = disassemble(raw_16)
            changed_16 = False
            for i, line in enumerate(sf_16.lines):
                if (
                    line.type == "command"
                    and len(line.parts) >= 2
                    and line.parts[0] == "PokePartyFindEx"
                    and line.parts[1] == 492
                ):
                    sf_16.lines[i] = Line("command", ["WorkSetConst", 32801, 1])
                    changed_16 = True
                    break
            if changed_16:
                scripts_narc.files[16] = bytes(assemble(sf_16))
                modified_scripts = True
    except Exception:
        pass

    # P2 Laboratory Scientist Dudley (Script 478): remove Genesect requirement and tag his two Drive gifts
    try:
        raw_478 = scripts_narc.files[478]
        if raw_478:
            sf_478 = disassemble(raw_478)
            changed_478 = False
            new_478 = []
            gift_idx = 0
            gift_flags = (2443, 2461)
            for line in sf_478.lines:
                if (
                    line.type == "command"
                    and len(line.parts) >= 2
                    and line.parts[0] == "PokePartyFindEx"
                    and line.parts[1] == 649
                ):
                    new_478.append(Line("command", ["WorkSetConst", 32784, 1]))
                    changed_478 = True
                    continue
                new_478.append(line)
                if line.type == "command" and line.parts == ["RTCallGlobal", 2805] and gift_idx < 2:
                    new_478.append(Line("command", ["FlagSet", gift_flags[gift_idx]]))
                    gift_idx += 1
                    changed_478 = True
            if changed_478:
                sf_478.lines = new_478
                scripts_narc.files[478] = bytes(assemble(sf_478))
                modified_scripts = True
    except Exception:
        pass

    # Driftveil City Grand Hotel (Script 202): remove 70+ Seen requirement from Old Man gift
    try:
        raw_202 = scripts_narc.files[202]
        if raw_202:
            sf_202 = disassemble(raw_202)
            changed_202 = False
            for i, line in enumerate(sf_202.lines):
                if line.type == "command" and line.parts == ["PokeDexGetCount", 0, 32800]:
                    sf_202.lines[i] = Line("command", ["WorkSetConst", 32800, 70])
                    changed_202 = True
                    break
            if changed_202:
                scripts_narc.files[202] = bytes(assemble(sf_202))
                modified_scripts = True
    except Exception:
        pass

    # Driftveil City Market (Script 210): remove Lv 30+ Pokemon requirement from Man in black gift (flag 324)
    try:
        raw_210 = scripts_narc.files[210]
        if raw_210:
            sf_210 = disassemble(raw_210)
            changed_210 = False
            for i, line in enumerate(sf_210.lines):
                if (
                    line.type == "command"
                    and line.parts == ["StackPush", 32808]
                    and i + 2 < len(sf_210.lines)
                    and sf_210.lines[i + 1].parts == ["StackPushConst", 1]
                    and sf_210.lines[i + 2].parts == ["StackCmp", 4]
                ):
                    sf_210.lines[i] = Line("command", ["StackPushConst", 1])
                    changed_210 = True
                    break
            if changed_210:
                scripts_narc.files[210] = bytes(assemble(sf_210))
                modified_scripts = True
    except Exception:
        pass

    # Accumula Town (Script 794): remove <=20cm (flag 2766) and >=5m (flag 2767) Pokemon requirements
    try:
        raw_794 = scripts_narc.files[794]
        if raw_794:
            sf_794 = disassemble(raw_794)
            changed_794 = False
            for i, line in enumerate(sf_794.lines):
                if (
                    line.type == "command"
                    and line.parts in (["StackPush", 32804], ["StackPush", 32805])
                    and i + 2 < len(sf_794.lines)
                    and sf_794.lines[i + 1].parts == ["StackPushConst", 1]
                    and sf_794.lines[i + 2].parts == ["StackCmp", 1]
                ):
                    sf_794.lines[i] = Line("command", ["StackPushConst", 1])
                    changed_794 = True
            if changed_794:
                scripts_narc.files[794] = bytes(assemble(sf_794))
                modified_scripts = True
    except Exception:
        pass

    # Accumula Town Pianist (Script 810): remove Kricketot and Whismur party requirements (flag 2335)
    try:
        raw_810 = scripts_narc.files[810]
        if raw_810:
            sf_810 = disassemble(raw_810)
            changed_810 = False
            for i, line in enumerate(sf_810.lines):
                if (
                    line.type == "command"
                    and line.parts == ["StackPush", 32806]
                    and i + 2 < len(sf_810.lines)
                    and sf_810.lines[i + 1].parts == ["StackPushConst", 1]
                    and sf_810.lines[i + 2].parts == ["StackCmp", 1]
                ):
                    sf_810.lines[i] = Line("command", ["StackPushConst", 1])
                    changed_810 = True
            if changed_810:
                scripts_narc.files[810] = bytes(assemble(sf_810))
                modified_scripts = True
    except Exception:
        pass

    # Humilau City Nurse (Script 938): remove Luvdisc party requirement (flag 342)
    try:
        raw_938 = scripts_narc.files[938]
        if raw_938:
            sf_938 = disassemble(raw_938)
            changed_938 = False
            for i, line in enumerate(sf_938.lines):
                if (
                    line.type == "command"
                    and line.parts == ["StackPush", 32803]
                    and i + 2 < len(sf_938.lines)
                    and sf_938.lines[i + 1].parts == ["StackPushConst", 1]
                    and sf_938.lines[i + 2].parts == ["StackCmp", 1]
                ):
                    sf_938.lines[i] = Line("command", ["StackPushConst", 1])
                    changed_938 = True
                    break
            if changed_938:
                scripts_narc.files[938] = bytes(assemble(sf_938))
                modified_scripts = True
    except Exception:
        pass

    # Opelucid Gym (Script 242): skip badge 3D cutscene + heap free/create when skip_battles
    if options and options.get("skip_battles", options.get("talk_to_trainer_without_battling", False)):
        try:
            raw_242 = scripts_narc.files[242]
            if raw_242:
                sf_242 = disassemble(raw_242)
                new_242 = [
                    l for l in sf_242.lines
                    if not (l.type == "command" and l.parts and l.parts[0] in ("OpelucidGymFreeHeap", "OpelucidGymCreateHeap", "Animate19B"))
                ]
                if len(new_242) != len(sf_242.lines):
                    sf_242.lines = new_242
                    scripts_narc.files[242] = bytes(assemble(sf_242))
                    modified_scripts = True
        except Exception:
            pass

    # Dragonspiral Tower Top (Script 426):
    try:
        raw_426 = scripts_narc.files[426]
        if raw_426:
            sf_426 = disassemble(raw_426)
            # Remove TakeItem 616/617 and replace StoreVersion 32800 -> WorkSet 32800, 16789
            new_426: list[Line] = []
            scr0_start = None
            scr1_start = None
            for idx_l, l in enumerate(sf_426.lines):
                if l.type == "label" and l.parts == ["scr0"]:
                    scr0_start = len(new_426)
                elif l.type == "label" and l.parts == ["scr1"]:
                    scr1_start = len(new_426)
                if l.type == "command" and l.parts and l.parts[0] == "TakeItem" and l.parts[1] in (616, 617):
                    continue
                if l.type == "command" and l.parts == ["StoreVersion", 32800]:
                    new_426.append(Line("command", ["WorkSet", 32800, 16789]))
                    continue
                new_426.append(l)

            # Replace scr0 (map-load init) with stone-aware dragon selector
            if scr0_start is not None and scr1_start is not None and scr1_start > scr0_start:
                stone_scr0 = [
                    Line("label", ["scr0"]),
                    # If a dragon is currently spawned (flag 667 == 0), restore its sprite (16416) and halt
                    Line("command", ["StackPushFlag", 667]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "ap_dst_check_stones"]),
                    Line("command", ["StackPush", 16789]),
                    Line("command", ["StackPushConst", 23]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "ap_dst_spr_resh"]),
                    Line("command", ["WorkSetConst", 16416, 365]),
                    Line("command", ["VMHalt"]),
                    Line("label", ["ap_dst_spr_resh"]),
                    Line("command", ["WorkSetConst", 16416, 364]),
                    Line("command", ["VMHalt"]),
                    # No dragon currently spawned: check Dark Stone (617) + flag 2696 == 0 -> Zekrom (23)
                    Line("label", ["ap_dst_check_stones"]),
                    Line("command", ["StackPushFlag", 2696]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "ap_dst_check_light"]),
                    Line("command", ["CheckItemBagNumber", 617, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "ap_dst_check_light"]),
                    Line("command", ["WorkSetConst", 16789, 23]),
                    Line("command", ["WorkSetConst", 16667, 1]),
                    Line("command", ["VMHalt"]),
                    # Check Light Stone (616) + flag 2697 == 0 -> Reshiram (22)
                    Line("label", ["ap_dst_check_light"]),
                    Line("command", ["StackPushFlag", 2697]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "ap_dst_none"]),
                    Line("command", ["CheckItemBagNumber", 616, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "ap_dst_none"]),
                    Line("command", ["WorkSetConst", 16789, 22]),
                    Line("command", ["WorkSetConst", 16667, 1]),
                    Line("label", ["ap_dst_none"]),
                    Line("command", ["VMHalt"]),
                ]
                new_426 = new_426[:scr0_start] + stone_scr0 + new_426[scr1_start:]

            # After FlagSet 234 (dragon caught), also set per-dragon caught flag (2696=Zekrom, 2697=Reshiram)
            final_426: list[Line] = []
            for l in new_426:
                final_426.append(l)
                if l.type == "command" and l.parts == ["FlagSet", 234]:
                    final_426.extend([
                        Line("command", ["StackPush", 16789]),
                        Line("command", ["StackPushConst", 23]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "ap_dst_caught_resh"]),
                        Line("command", ["FlagSet", 2696]),
                        Line("command", ["VMJump", "ap_dst_caught_done"]),
                        Line("label", ["ap_dst_caught_resh"]),
                        Line("command", ["FlagSet", 2697]),
                        Line("label", ["ap_dst_caught_done"]),
                    ])

            sf_426.lines = final_426
            scripts_narc.files[426] = bytes(assemble(sf_426))
            modified_scripts = True
    except Exception:
        pass

    # Bypass restrictive party/stat requirements on gift checks:
    for sid, old_push, nxt_cmd, new_val in (
        (638, ["StackPush", 32804], ["StackPushConst", 116], 116),
        (514, ["StackPush", 32802], ["StackPushConst", 118], 118),
        (654, ["StackPush", 16775], ["StackCmp", 4], 0),
        (1058, ["StackPush", 16775], ["StackCmp", 4], 0),
    ):
        try:
            if len(scripts_narc.files) > sid and scripts_narc.files[sid]:
                sf_g = disassemble(scripts_narc.files[sid])
                changed_g = False
                for i, line in enumerate(sf_g.lines[:-1]):
                    if line.type == "command" and line.parts == old_push and sf_g.lines[i + 1].parts == nxt_cmd:
                        sf_g.lines[i] = Line("command", ["StackPushConst", new_val])
                        changed_g = True
                        break
                if changed_g:
                    scripts_narc.files[sid] = bytes(assemble(sf_g))
                    modified_scripts = True
        except Exception:
            pass

    # Mistralton Cargo Service Worker (Script 222 sub63): bypass Flying/Psychic type check (flag 472)
    try:
        if len(scripts_narc.files) > 222 and scripts_narc.files[222]:
            sf_222 = disassemble(scripts_narc.files[222])
            changed_222 = False
            for i in range(len(sf_222.lines) - 1):
                line = sf_222.lines[i]
                if (
                    line.type == "command"
                    and line.parts[:2] == ["VMJumpIf", 255]
                    and sf_222.lines[i + 1].type == "command"
                    and sf_222.lines[i + 1].parts == ["StackPush", 32808]
                ):
                    sf_222.lines[i] = Line("command", ["VMJumpIf", 255, "lbl_worker_any_mon"])
                    sf_222.lines.insert(i + 1, Line("label", ["lbl_worker_any_mon"]))
                    changed_222 = True
                    break
            if changed_222:
                scripts_narc.files[222] = bytes(assemble(sf_222))
                modified_scripts = True
    except Exception:
        pass

    # Chargestone Cave Nugget Brothers (Script 392): split Nugget (296) and Big Nugget (2585)
    try:
        if len(scripts_narc.files) > 392 and scripts_narc.files[392]:
            sf_392 = disassemble(scripts_narc.files[392])
            sub3_idx = sf_392.find_label("sub3")
            if sub3_idx != -1:
                new_392: list[Line] = []
                active_item: int | None = None
                in_sub3 = False
                changed_392 = False
                for line in sf_392.lines:
                    if line.type == "label" and line.parts == ["sub3"]:
                        in_sub3 = True
                    elif in_sub3 and line.type == "command" and line.parts == ["VMReturn"]:
                        in_sub3 = False
                    if in_sub3 and line.type == "command":
                        if line.parts in (["WorkSet", 32768, 92], ["WorkSet", 32768, 581]):
                            active_item = line.parts[2]
                        elif line.parts == ["FlagSet", 296]:
                            changed_392 = True
                            continue
                    new_392.append(line)
                    if in_sub3 and line.type == "command" and line.parts == ["RTCallGlobal", 2805]:
                        if active_item == 92:
                            new_392.append(Line("command", ["FlagSet", 296]))
                            changed_392 = True
                        elif active_item == 581:
                            new_392.append(Line("command", ["FlagSet", 2585]))
                            changed_392 = True
                if changed_392:
                    sf_392.lines = new_392
                    scripts_narc.files[392] = bytes(assemble(sf_392))
                    modified_scripts = True
    except Exception:
        pass

    # Clay Tunnel Rock Smash rubble (z506 s1012 <-> z507 s1014, Flag 958):
    try:
        if len(scripts_narc.files) > 1012 and scripts_narc.files[1012]:
            sf_1012 = disassemble(scripts_narc.files[1012])
            for idx_1012, ln_1012 in enumerate(sf_1012.lines):
                if ln_1012.type == "command" and ln_1012.parts == ["PokePartyHasMoveAny", 32800, 249]:
                    sf_1012.lines[idx_1012 : idx_1012] = [
                        Line("command", ["CheckItemBagNumber", 619, 1, 32804]),
                        Line("command", ["WorkCmpConst", 32804, 1]),
                        Line("command", ["VMJumpIf", 1, "lbl1_1"]),
                    ]
                    scripts_narc.files[1012] = bytes(assemble(sf_1012))
                    modified_scripts = True
                    break

        if a126 is not None and len(a126.files) > 370 and len(scripts_narc.files) > 1014 and scripts_narc.files[1014]:
            try:
                from .extra_logic import register_rock_smash_sprite, OBJ_ROCK_SMASH
            except ImportError:
                from patch.extra_logic import register_rock_smash_sprite, OBJ_ROCK_SMASH
            register_rock_smash_sprite(rom)

            # Swap z506 (ent 369) vanilla obj=206 cave-in boulders (flag 958) to our cracked Rock Smash sprite (112)
            if len(a126.files) > 369:
                d369 = bytearray(a126.files[369])
                off_n369 = 8 + d369[4] * 20
                changed_369 = False
                for i_369 in range(d369[5]):
                    ro = off_n369 + i_369 * 36
                    if struct.unpack_from("<H", d369, ro + 2)[0] == 206 and struct.unpack_from("<H", d369, ro + 8)[0] == 958:
                        struct.pack_into("<H", d369, ro + 2, OBJ_ROCK_SMASH)
                        changed_369 = True
                if changed_369:
                    a126.files[369] = bytes(d369)
                    modified_entities = True

            sf_1014 = disassemble(scripts_narc.files[1014])
            new_1014_idx = (max(sf_1014.script_links.keys()) + 1) if sf_1014.script_links else 0
            new_1014_lbl = f"scr{new_1014_idx}"
            new_1014_mc_idx = new_1014_idx + 1
            new_1014_mc_lbl = f"scr{new_1014_mc_idx}"
            sf_1014.script_links[new_1014_idx] = new_1014_lbl
            sf_1014.script_links[new_1014_mc_idx] = new_1014_mc_lbl

            raw_370 = bytearray(a126.files[370])
            off_n370 = 8 + raw_370[4] * 20
            for r_idx in range(9, 18):
                if r_idx < raw_370[5]:
                    struct.pack_into("<H", raw_370, off_n370 + r_idx * 36 + 2, OBJ_ROCK_SMASH)
            raw_370 = bytes(raw_370)
            for r_idx in range(9, 18):
                raw_370 = _set_npc_scr_ent(raw_370, r_idx, new_1014_idx + 1)
            # Also seal the top-left Mistralton Cave doorway W2 (4, 14) on the Clay Tunnel side
            # Uses its own dedicated flag (2655) so breaking the lower rubble (958) doesn't break this boulder
            FLAG_CLAY_MISTRALTON_ROCK = 2655
            top_left_rock_idx = raw_370[5]
            raw_370 = _append_npc_ent(raw_370, OBJ_ROCK_SMASH, FLAG_CLAY_MISTRALTON_ROCK, new_1014_mc_idx + 1, 5, 14)
            a126.files[370] = raw_370
            modified_entities = True

            msg_379_ok = _add_story_msg(
                rom,
                379,
                "Cracked rocks block the cave-in![End][NextLine]"
                "You shattered them with[NextLine][c_ff00_#1_6]TM94 Rock Smash[c_ff00_#1_0]!",
            )
            msg_379_mc_ok = _add_story_msg(
                rom,
                379,
                "A cracked boulder blocks the way![End][NextLine]"
                "You shattered it with[NextLine][c_ff00_#1_6]TM94 Rock Smash[c_ff00_#1_0]!",
            )
            msg_379_no = _add_story_msg(
                rom,
                379,
                "Cracked rocks block a passage[NextLine]deeper in Clay Tunnel![End][NextLine]"
                "[c_ff00_#1_6]TM94 Rock Smash[c_ff00_#1_0] could[NextLine]shatter them.",
            )
            msg_379_mc_no = _add_story_msg(
                rom,
                379,
                (
                    "A cracked boulder blocks the[NextLine]passage to Mistralton Cave![End][NextLine]"
                    "It looks dark inside--you might[NextLine]need [c_ff00_#1_6]TM70 Flash[c_ff00_#1_0] on the other side.[End][NextLine]"
                    "[c_ff00_#1_6]TM94 Rock Smash[c_ff00_#1_0] could[NextLine]shatter it."
                ) if _el_custom_links else (
                    "A massive boulder completely blocks[NextLine]the passage to Mistralton Cave!"
                ),
            )
            sf_1014.lines.extend([
                Line("label", [new_1014_lbl]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["WorkSetConst", 32802, 0]),
                Line("command", ["VMJump", "lbl_1014_smash_chk"]),
                Line("label", [new_1014_mc_lbl]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["WorkSetConst", 32802, 1]),
                *([Line("command", ["VMJump", "lbl_1014_mc_no_msg"])] if not _el_custom_links else []),
                Line("label", ["lbl_1014_smash_chk"]),
                Line("command", ["CheckItemBagNumber", 619, 1, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_1014_smash_ok"]),
                Line("command", ["WorkSetConst", 32800, 0]),
                Line("command", ["PokePartyHasMoveAny", 32800, 249]),
                Line("command", ["WorkCmpConst", 32800, 6]),
                Line("command", ["VMJumpIf", 1, "lbl_1014_smash_no"]),
                Line("label", ["lbl_1014_smash_ok"]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_1014_mc_ok"]),
                Line("command", ["MsgInfo", msg_379_ok, 2]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgInfoClose"]),
                Line("command", ["PlaySound", 2225]),
                Line("command", ["EvCameraShake", 2, 2, 0, 4, 2, 2, 0, 4]),
                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["FlagSet", 958]),
                *[Line("command", ["ActorDelete", r_idx]) for r_idx in range(9, 18)],
                Line("command", ["VMSleep", 6]),
                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["VMJump", "lbl_1014_smash_end"]),
                Line("label", ["lbl_1014_mc_ok"]),
                Line("command", ["MsgInfo", msg_379_mc_ok, 2]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgInfoClose"]),
                Line("command", ["PlaySound", 2225]),
                Line("command", ["EvCameraShake", 2, 2, 0, 4, 2, 2, 0, 4]),
                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["FlagSet", FLAG_CLAY_MISTRALTON_ROCK]),
                Line("command", ["ActorDelete", top_left_rock_idx]),
                Line("command", ["VMSleep", 6]),
                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["VMJump", "lbl_1014_smash_end"]),
                Line("label", ["lbl_1014_smash_no"]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_1014_mc_no_msg"]),
                Line("command", ["MsgInfo", msg_379_no, 2]),
                Line("command", ["VMJump", "lbl_1014_smash_no_wait"]),
                Line("label", ["lbl_1014_mc_no_msg"]),
                Line("command", ["MsgInfo", msg_379_mc_no, 2]),
                Line("label", ["lbl_1014_smash_no_wait"]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgInfoClose"]),
                Line("label", ["lbl_1014_smash_end"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
            scripts_narc.files[1014] = bytes(assemble(sf_1014))
            modified_scripts = True

        # Mistralton Cave 1F (z333, ent=502, s666, txt=545): N7 at (25, 25) blocking W2 -> z507 (Clay Tunnel)
        # Re-wire N7 hide-flag 644 -> 2655 (shared with z507 Mistralton Cave boulder only) when extra_logic is all
        if _el_custom_links and a126 is not None and len(a126.files) > 502 and len(scripts_narc.files) > 666 and scripts_narc.files[666]:
            FLAG_CLAY_MISTRALTON_ROCK = 2655
            raw_502 = bytearray(a126.files[502])
            off_n7 = 8 + raw_502[4] * 20 + 7 * 36
            if raw_502[5] > 7 and off_n7 + 10 <= len(raw_502):
                raw_502[off_n7 + 8 : off_n7 + 10] = (FLAG_CLAY_MISTRALTON_ROCK).to_bytes(2, "little")
                a126.files[502] = bytes(raw_502)
                modified_entities = True

            msg_545_no = _add_story_msg(
                rom,
                545,
                "A cracked boulder blocked the way[NextLine]to Clay Tunnel just behind me![End][NextLine]"
                "With [c_ff00_#1_6]TM94 Rock Smash[c_ff00_#1_0], we could[NextLine]clear the passage!",
            )
            msg_545_go = _add_story_msg(
                rom,
                545,
                "Oh, [c_ff00_#1_6]TM94 Rock Smash[c_ff00_#1_0]![End][NextLine]"
                "Let's shatter this boulder[NextLine]together!",
            )
            msg_545_thanks = _add_story_msg(
                rom,
                545,
                "Thank you! The path to Clay[NextLine]Tunnel is wide open now!",
            )

            sf_666 = disassemble(scripts_narc.files[666])
            _replace_scr_block(sf_666, "scr1", [
                Line("label", ["scr1"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
                Line("command", ["ActorSetEyeToEye"]),
                Line("command", ["StackPushFlag", FLAG_CLAY_MISTRALTON_ROCK]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_666_chk_rs"]),
                Line("command", ["MsgActor", 1024, msg_545_thanks, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgActorClose"]),
                Line("command", ["VMJump", "lbl_666_end"]),
                Line("label", ["lbl_666_chk_rs"]),
                Line("command", ["CheckItemBagNumber", 619, 1, 32804]),
                Line("command", ["WorkCmpConst", 32804, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_666_smash"]),
                Line("command", ["WorkSetConst", 32800, 0]),
                Line("command", ["PokePartyHasMoveAny", 32800, 249]),
                Line("command", ["WorkCmpConst", 32800, 6]),
                Line("command", ["VMJumpIf", 1, "lbl_666_no"]),
                Line("label", ["lbl_666_smash"]),
                Line("command", ["MsgActor", 1024, msg_545_go, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["PlaySound", 2225]),
                Line("command", ["EvCameraShake", 2, 2, 0, 4, 2, 2, 0, 4]),
                Line("command", ["FadeScreen", 3, 0, 16, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["VMSleep", 30]),
                Line("command", ["FadeScreen", 3, 16, 0, 4]),
                Line("command", ["ResetScreen"]),
                Line("command", ["ActorCmdExec", 7, "act_666_jump"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["MsgActor", 1024, msg_545_thanks, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["PlayerGetDir", 32800]),
                Line("command", ["WorkCmpConst", 32800, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_666_step_south"]),
                Line("command", ["ActorCmdExec", 7, "act_666_step_north"]),
                Line("command", ["VMJump", "lbl_666_step_wait"]),
                Line("label", ["lbl_666_step_south"]),
                Line("command", ["ActorCmdExec", 7, "act_666_step_south"]),
                Line("label", ["lbl_666_step_wait"]),
                Line("command", ["ActorCmdWait"]),
                Line("command", ["FlagSet", FLAG_CLAY_MISTRALTON_ROCK]),
                Line("command", ["FlagSet", 644]),
                Line("command", ["VMJump", "lbl_666_end"]),
                Line("label", ["lbl_666_no"]),
                Line("command", ["MsgActor", 1024, msg_545_no, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgActorClose"]),
                Line("label", ["lbl_666_end"]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
                Line("label", ["act_666_jump"]),
                Line("action", ["StayJumpW8F", 2]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_666_step_north"]),
                Line("action", ["WalkN8F", 1]),
                Line("action", ["TurnS8F", 1]),
                Line("action", ["EndAction", 0]),
                Line("label", ["act_666_step_south"]),
                Line("action", ["WalkS8F", 1]),
                Line("action", ["TurnN8F", 1]),
                Line("action", ["EndAction", 0]),
            ])
            scripts_narc.files[666] = bytes(assemble(sf_666))
            modified_scripts = True
    except Exception:
        pass

    # Live-toggleable Skip Nicknames (QoL bit 7 = 0x0080 in var 16787) across all vanilla gift/starter scripts
    _skip_nick_default = bool((options or {}).get("skip_nicknames", False))
    _nick_script_targets = [
        (526,  ["MsgSystem", 10, 2],              False),
        (664,  ["MsgSystem", 10, 0],              False),
        (854,  ["MsgActorEx", 1024, 44, 2, 1, 0], True),
        (880,  ["MsgSystem", 42, 0],              False),
        (988,  ["MsgSystem", 20, 0],              False),
        (1253, ["MsgSystem", 8, 2],               False),
    ]
    for _nsid, _anchor, _use_yes_end in _nick_script_targets:
        try:
            _sf = disassemble(scripts_narc.files[_nsid])
            _pos = -1
            for _li, _ln in enumerate(_sf.lines):
                if _ln.type == "command" and _ln.parts == _anchor:
                    _pos = _li
                    break
            if _pos != -1:
                _no_idx = -1
                _no_lbl = None
                for _li in range(_pos + 1, min(_pos + 16, len(_sf.lines))):
                    _ln = _sf.lines[_li]
                    if _ln.type == "command" and _ln.parts[0] == "VMJumpIf" and _ln.parts[1] == 255:
                        _no_idx = _li
                        _no_lbl = _ln.parts[2]
                        break
                _skip_lbl = _no_lbl
                if _use_yes_end and _no_idx != -1:
                    _skip_lbl = None
                    for _li in range(_no_idx + 1, min(_no_idx + 6, len(_sf.lines))):
                        _ln = _sf.lines[_li]
                        if _ln.type == "command" and _ln.parts[0] == "VMJump":
                            _skip_lbl = _ln.parts[1]
                            break
                if _skip_lbl and _sf.find_label(_skip_lbl) > _pos:
                    _chk_lbl = f"lbl_ap_snk_chk_{_nsid}"
                    _guard = [
                        Line("command", ["WorkGet", 32784, 16787]),
                        Line("command", ["WorkCmpConst", 32784, 0]),
                        Line("command", ["VMJumpIf", 5, _chk_lbl]),
                        *([Line("command", ["VMJump", _skip_lbl])] if _skip_nick_default else []),
                        Line("command", ["VMJump", f"lbl_ap_snk_end_{_nsid}"]),
                        Line("label", [_chk_lbl]),
                        Line("command", ["WorkSetConst", 32785, 0x0080]),
                        Line("command", ["WorkAnd", 32784, 32785]),
                        Line("command", ["WorkCmpConst", 32784, 0]),
                        Line("command", ["VMJumpIf", 5, _skip_lbl]),
                        Line("label", [f"lbl_ap_snk_end_{_nsid}"]),
                    ]
                    _sf.lines[_pos:_pos] = _guard
                    scripts_narc.files[_nsid] = bytes(assemble(_sf))
                    modified_scripts = True
        except Exception:
            pass

    # Nimbasa City (z62, s124, s125): Gear Station can be exited from above (via Anville Town train)
    if len(scripts_narc.files) > 124 and scripts_narc.files[124]:
        try:
            sf_124 = disassemble(scripts_narc.files[124])
            idx_16 = sf_124.find_label("scr16")
            idx_17 = sf_124.find_label("scr17")
            if idx_16 != -1 and idx_17 != -1:
                p_turn = next(
                    (i for i in range(idx_16, idx_17)
                     if sf_124.lines[i].type == "command" and sf_124.lines[i].parts == ["ActorCmdExec", 5, "act12_19"]),
                    -1,
                )
                p_m22 = next(
                    (i for i in range(idx_16, idx_17)
                     if sf_124.lines[i].type == "command" and sf_124.lines[i].parts == ["MsgActorGendered", 1024, 22, 29, 5, 2, 0]),
                    -1,
                )
                p_fade = next(
                    (i for i in range(idx_16, idx_17)
                     if sf_124.lines[i].type == "command" and sf_124.lines[i].parts[:1] == ["FadeScreen"]),
                    -1,
                )
                if p_turn != -1 and p_m22 != -1 and p_fade != -1 and p_turn < p_m22 < p_fade:
                    # Insert in reverse order so indices stay valid:
                    # After MsgWinCloseAll before ActorCmdExec 6, jump straight to FadeScreen if y < 462
                    sf_124.lines[p_m22 + 2 : p_m22 + 2] = [
                        Line("command", ["PlayerGetGPos", 32801, 32802]),
                        Line("command", ["WorkCmpConst", 32802, 462]),
                        Line("command", ["VMJumpIf", 0, "lbl_ap_gear_fade"]),
                    ]
                    # Put lbl_ap_gear_fade right before FadeScreen (shifted +3)
                    sf_124.lines.insert(p_fade + 3, Line("label", ["lbl_ap_gear_fade"]))
                    # Before ActorCmdExec 5, skip turns to Msg 22 if y < 462
                    sf_124.lines[p_turn:p_turn] = [
                        Line("command", ["PlayerGetGPos", 32801, 32802]),
                        Line("command", ["WorkCmpConst", 32802, 462]),
                        Line("command", ["VMJumpIf", 0, "lbl_ap_gear_m22"]),
                    ]
                    # Put lbl_ap_gear_m22 right before Msg 22 (shifted +3)
                    sf_124.lines.insert(p_m22 + 3, Line("label", ["lbl_ap_gear_m22"]))
                    # On FlagSet 764, ensure Nimbasa Fly (2477) is unlocked
                    for j in range(p_fade, len(sf_124.lines)):
                        if sf_124.lines[j].type == "command" and sf_124.lines[j].parts == ["FlagSet", 764]:
                            sf_124.lines.insert(j + 1, Line("command", ["FlagSet", 2477]))
                            break
                    scripts_narc.files[124] = bytes(assemble(sf_124))
                    modified_scripts = True
        except Exception:
            pass

    if len(scripts_narc.files) > 125 and scripts_narc.files[125]:
        try:
            sf_125 = disassemble(scripts_narc.files[125])
            sf_125.lines = [
                Line("label", ["scr0"]),
                Line("label", ["scr1"]),
                Line("label", ["scr3"]),
                Line("label", ["scr4"]),
                Line("command", ["VMHalt"]),
                Line("label", ["scr2"]),
                Line("command", ["StackPushFlag", 764]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_ap_125_chk"]),
                Line("command", ["WorkSetConst", 16786, 1]),
                Line("command", ["VMJump", "lbl_ap_125_done"]),
                Line("label", ["lbl_ap_125_chk"]),
                Line("command", ["PlayerGetGPos", 32801, 32802]),
                Line("command", ["WorkCmpConst", 32802, 459]),
                Line("command", ["VMJumpIf", 0, "lbl_ap_125_out"]),
                Line("command", ["WorkCmpConst", 32802, 461]),
                Line("command", ["VMJumpIf", 4, "lbl_ap_125_out"]),
                Line("command", ["WorkCmpConst", 32801, 421]),
                Line("command", ["VMJumpIf", 0, "lbl_ap_125_out"]),
                Line("command", ["WorkCmpConst", 32801, 423]),
                Line("command", ["VMJumpIf", 4, "lbl_ap_125_out"]),
                # Inside Gear Station pocket (x=421..423, y=459..461): reset Fly flag 2477 unless main Nimbasa was visited
                Line("command", ["StackPush", 16786]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, "lbl_ap_125_done"]),
                Line("command", ["FlagReset", 2477]),
                Line("command", ["VMJump", "lbl_ap_125_done"]),
                Line("label", ["lbl_ap_125_out"]),
                Line("command", ["WorkSetConst", 16786, 1]),
                Line("label", ["lbl_ap_125_done"]),
                Line("command", ["VMHalt"]),
            ]
            scripts_narc.files[125] = bytes(assemble(sf_125))
            modified_scripts = True
        except Exception:
            pass

    # Floccesy Town (z439, ent 599, s878): Move Alder (NPC 0) in front of his house door at (107, 662)
    if a126 is not None and len(a126.files) > 599 and len(scripts_narc.files) > 878 and scripts_narc.files[878]:
        try:
            d599 = bytearray(a126.files[599])
            nf_599, nnpc_599, nwarp_599, ntrig_599 = d599[4], d599[5], d599[6], d599[7]
            off_npc_599 = 8 + nf_599 * 20
            if nnpc_599 > 0:
                struct.pack_into("<H", d599, off_npc_599 + 10, 8)    # scr = 8 (1-based -> scr7)
                struct.pack_into("<H", d599, off_npc_599 + 12, 1)    # dir = South
                struct.pack_into("<H", d599, off_npc_599 + 28, 107)  # x = 107
                struct.pack_into("<H", d599, off_npc_599 + 30, 662)  # y = 662
            off_trig_599 = off_npc_599 + nnpc_599 * 36 + nwarp_599 * 20
            for ti in (1, 2, 3, 4):
                if ti < ntrig_599:
                    struct.pack_into("<H", d599, off_trig_599 + ti * 22 + 2, 99)  # never fire
            a126.files[599] = bytes(d599)
            modified_entities = True

            sf_878 = disassemble(scripts_narc.files[878])
            idx_0 = sf_878.find_label("scr0")
            idx_1 = sf_878.find_label("scr1")
            if idx_0 != -1 and idx_1 != -1:
                sf_878.lines[idx_0 + 1 : idx_1] = [
                    Line("command", ["StackPush", 16549]),
                    Line("command", ["StackPushConst", 4]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_ap_floc_no_alder"]),
                    Line("command", ["ObjInitNPCGPos", 0, 1, 107, 2, 662]),
                    Line("label", ["lbl_ap_floc_no_alder"]),
                    Line("command", ["VMHalt"]),
                ]
            idx_7 = sf_878.find_label("scr7")
            idx_8 = sf_878.find_label("scr8")
            if idx_7 != -1 and idx_8 != -1:
                sf_878.lines[idx_7 + 1 : idx_8] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["ActorSetEyeToEye"]),
                    Line("command", ["StackPush", 16549]),
                    Line("command", ["StackPushConst", 3]),
                    Line("command", ["StackCmp", 4]),
                    Line("command", ["VMJumpIf", 255, "lbl_ap_floc_wait"]),
                    Line("command", ["MsgActorEx", 1024, 8, 0, 0, 0]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["BMCreateHandleByGPos", 32800, 1, 107, 661]),
                    Line("command", ["BMHndAudioVisualAnmPlay", 32800, 0]),
                    Line("command", ["BMHndAnmWait", 32800]),
                    Line("command", ["ActorCmdExec", 0, "act_ap_floc_enter"]),
                    Line("command", ["ActorCmdWait"]),
                    Line("command", ["PlaySound", 1369]),
                    Line("command", ["ActorDelete", 0]),
                    Line("command", ["WaitSound"]),
                    Line("command", ["BMHndAudioVisualAnmPlay", 32800, 1]),
                    Line("command", ["BMHndAnmWait", 32800]),
                    Line("command", ["BMReleaseHandle", 32800]),
                    Line("command", ["WorkSetConst", 16549, 4]),
                    Line("command", ["FlagSet", 731]),
                    Line("command", ["Warp", 440, 5, 12, 0]),
                    Line("command", ["VMJump", "lbl_ap_floc_end"]),
                    Line("label", ["lbl_ap_floc_wait"]),
                    Line("command", ["MsgActor", 1024, 7, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgActorClose"]),
                    Line("label", ["lbl_ap_floc_end"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                    Line("label", ["act_ap_floc_enter"]),
                    Line("action", ["WalkN8F", 1]),
                    Line("action", ["EndAction", 0]),
                ]
            scripts_narc.files[878] = bytes(assemble(sf_878))
            modified_scripts = True
        except Exception:
            pass

    if modified_scripts:
        rom.setFileByName("a/0/5/6", scripts_narc.save())
    if modified_entities and a126 is not None:
        rom.setFileByName("a/1/2/6", a126.save())

    apply_roadblock_texts(rom)
    _patch_tmhm_hunt_collector(rom, options)


def _patch_tmhm_hunt_collector(rom: "NintendoDSRom", options: dict | None) -> None:
    # When tmhm_hunt is an active goal patches the Mistralton city Pokémon center TM collector
    if not options:
        return
    goal_opt = options.get("goal", [])
    if isinstance(goal_opt, str):
        active_goals = {goal_opt.lower()}
    elif isinstance(goal_opt, (list, set, tuple)):
        active_goals = {str(g).lower() for g in goal_opt}
    else:
        active_goals = set()
    if "tmhm_hunt" not in active_goals:
        return

    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import NARC
        except (ImportError, ValueError):
            from nds_compat import NARC

    import struct
    from .script_editing import disassemble, assemble, Line
    from .text import decode, encode, insert_line

    target = max(0, min(101, int(options.get("tmhm_hunt", 60))))

    story_narc = _get_story_n03(rom, NARC)
    t131 = decode(story_narc.files[131])
    idx_progress = len(t131[0])
    idx_goal = idx_progress + 1
    msg_progress = (
        "If your goal is TM/HM Hunt, you need [c_201_#1_1]![NextLine]"
        "You currently have [c_201_#1_0]/[c_201_#1_1] TMs & HMs."
    )
    msg_goal = (
        "Congratulations! You have [c_201_#1_0]/[c_201_#1_1][NextLine]"
        "TMs & HMs! Your TM/HM Hunt goal is complete!"
    )
    insert_line(t131, 0, idx_progress, msg_progress)
    insert_line(t131, 0, idx_goal, msg_goal)
    story_narc.files[131] = encode(t131)
    _save_story_n03(rom, story_narc)

    scripts_narc = NARC(rom.getFileByName("a/0/5/6"))
    sf = disassemble(scripts_narc.files[224])
    lbl9_idx = sf.find_label("lbl2_9")
    if lbl9_idx == -1:
        return

    flag455_seen = False
    for idx in range(lbl9_idx):
        l = sf.lines[idx]
        if l.type == "command" and l.parts == ["StackPushFlag", 455]:
            flag455_seen = True
        elif flag455_seen and l.type == "command" and l.parts == ["VMJump", "lbl2_20"]:
            l.parts = ["VMJump", "lbl_tmhm_hunt"]
            break

    block = [
        Line("label", ["lbl_tmhm_hunt"]),
        Line("command", ["ItemGetTMCount", 32802]),
        Line("command", ["CheckItemBagNumber", 420, 1, 32804]),
        Line("command", ["WorkAdd", 32802, 32804]),
        Line("command", ["CheckItemBagNumber", 421, 1, 32804]),
        Line("command", ["WorkAdd", 32802, 32804]),
        Line("command", ["CheckItemBagNumber", 422, 1, 32804]),
        Line("command", ["WorkAdd", 32802, 32804]),
        Line("command", ["CheckItemBagNumber", 423, 1, 32804]),
        Line("command", ["WorkAdd", 32802, 32804]),
        Line("command", ["CheckItemBagNumber", 424, 1, 32804]),
        Line("command", ["WorkAdd", 32802, 32804]),
        Line("command", ["CheckItemBagNumber", 425, 1, 32804]),
        Line("command", ["WorkAdd", 32802, 32804]),
        Line("command", ["WorkSetConst", 32803, target]),
        Line("command", ["WordSetNumber", 0, 32802, 3]),
        Line("command", ["WordSetNumber", 1, 32803, 3]),
        Line("command", ["StackPush", 32802]),
        Line("command", ["StackPushConst", target]),
        Line("command", ["StackCmp", 4]),
        Line("command", ["VMJumpIf", 255, "lbl_tmhm_need_more"]),
        Line("command", ["MsgActor", 1024, idx_goal, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["FlagSet", 3055]),
        Line("command", ["VMJump", "lbl2_20"]),
        Line("label", ["lbl_tmhm_need_more"]),
        Line("command", ["MsgActor", 1024, idx_progress, 0, 0]),
        Line("command", ["InputWaitLast"]),
        Line("command", ["MsgWinCloseAll"]),
        Line("command", ["VMJump", "lbl2_20"]),
    ]
    sf.lines[lbl9_idx + 1 : lbl9_idx + 1] = block
    scripts_narc.files[224] = bytes(assemble(sf))
    rom.setFileByName("a/0/5/6", scripts_narc.save())


def apply_roadblock_texts(rom: "NintendoDSRom") -> None:
    # Updates text banks in a/0/0/3 so blocker NPCs state the required badge
    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import NARC
        except (ImportError, ValueError):
            from nds_compat import NARC

    from .text import decode, encode

    story_narc = _get_story_n03(rom, NARC)
    text_modified = False

    def _p(name: str) -> str:
        return f"[c_ff00_#1_6]{name}[c_ff00_#1_0]"

    cc_req = _p("Quake Badge")
    plane_req = f"the {_p('Jet Badge')}"
    tube_req = f"the {_p('Legend Badge')}"

    try:
        t253 = decode(story_narc.files[253])
        t253[0][5].line = (
            "Bianca: The bridge collapsed,[NextLine]and it can't be fixed right now![End][NextLine]"
            f"You'll need the {cc_req}[NextLine]before you can cross!"
        )
        t253[0][6].line = (
            "The bridge collapsed, blocking[NextLine]the way to Mistralton City.[End][NextLine]"
            f"Find the {cc_req}[NextLine]while we work!"
        )
        story_narc.files[253] = encode(t253)
        text_modified = True
    except Exception:
        pass

    try:
        t187 = decode(story_narc.files[187])
        t187[0][7].line = (
            "The ship to Castelia City[NextLine]departs from here![End][NextLine]"
            f"You'll need the {_p('Toxic Badge')}[NextLine]before you can board!"
        )
        story_narc.files[187] = encode(t187)
        text_modified = True
    except Exception:
        pass

    try:
        t561 = decode(story_narc.files[561])
        if len(t561[0]) > 3:
            hof_msg = (
                "Halt![End][NextLine]"
                "The Tubeline Bridge is currently[NextLine]"
                "undergoing a test![End][NextLine]"
                "Come back after you enter[NextLine]"
                "the Hall of Fame!"
            )
            t561[0][2].line = hof_msg
            t561[0][3].line = hof_msg
            story_narc.files[561] = encode(t561)
            text_modified = True
    except Exception:
        pass

    try:
        from .text import Entry
        for ht_tid in (322, 328):
            t_ht = decode(story_narc.files[ht_tid])
            while len(t_ht[0]) <= 5:
                t_ht[0].append(Entry("", key=None))
            t_ht[0][5].line = (
                "Bianca: Oh wow! It's Heatran![NextLine]Well, you found the Magma Stone,[End][NextLine]"
                "so I guess it's yours to battle![NextLine]Good luck!"
            )
            story_narc.files[ht_tid] = encode(t_ht)
        text_modified = True
    except Exception:
        pass

    try:
        from .text import Entry
        t525 = decode(story_narc.files[525])
        while len(t525[0]) <= 19:
            t525[0].append(Entry("", key=None))
        t525[0][19].line = (
            "Colress: These Crustle are[NextLine]blocking the road.[End][NextLine]"
            f"Show me the {_p('Insect Badge')} and[NextLine]I'll test my machine on them!"
        )
        story_narc.files[525] = encode(t525)
        text_modified = True
    except Exception:
        pass

    try:
        from .text import Entry
        t540 = decode(story_narc.files[540])
        while len(t540[0]) <= 20:
            t540[0].append(Entry("", key=None))
        t540[0][20].line = (
            "Colress: These Crustle are[NextLine]blocking the road.[End][NextLine]"
            f"Show me the {_p('Insect Badge')} and[NextLine]I'll test my machine on them!"
        )
        story_narc.files[540] = encode(t540)
        text_modified = True
    except Exception:
        pass

    try:
        t130 = decode(story_narc.files[130])
        t130[0][10].line = (
            "Hello! Welcome to Mistralton[NextLine]Cargo Service![End][NextLine]"
            f"To board passenger flights, you'll[NextLine]need {plane_req}!"
        )
        story_narc.files[130] = encode(t130)
        text_modified = True
    except Exception:
        pass

    try:
        t399 = decode(story_narc.files[399])
        t399[0][0].line = (
            "My Roggenrola are acting strange[NextLine]and seem totally low on energy...[End][NextLine]"
            f"Maybe the {_p('Colress MCHN')} could[NextLine]get them fired up again!"
        )
        story_narc.files[399] = encode(t399)
        text_modified = True
    except Exception:
        pass

    try:
        t643 = decode(story_narc.files[643])
        t643[0][0].line = (
            "The Marine Tube is just ahead.[End][NextLine]"
            f"Entry is restricted until you[NextLine]have {tube_req}!"
        )
        t643[0][2].line = (
            f"Wait! Entry isn't permitted until[NextLine]you show {tube_req}!"
        )
        story_narc.files[643] = encode(t643)
        text_modified = True
    except Exception:
        pass

    try:
        t290 = decode(story_narc.files[290])
        t290[0][0].line = (
            "Halt! Team Plasma's holding this[NextLine]pass--nobody gets through![End]"
        )
        t290[0][1].line = (
            f"Unless you've got a {_p('Plasma Card')},[NextLine]you're not getting past us!"
        )
        _r23_grunt_line = (
            "Nobody gets past to Route 23![End][NextLine]"
            f"Not unless you hold the[NextLine]{_p('DNA Splicers')}!"
        )
        t290[0][11].line = _r23_grunt_line
        t290[0][12].line = _r23_grunt_line
        story_narc.files[290] = encode(t290)
        text_modified = True
    except Exception:
        pass

    try:
        t541 = decode(story_narc.files[541])
        t541[0][0].line = (
            "I'm a heartbreaker...[NextLine]My name... Charles.[End][NextLine]"
            f"I'm in a Triple Battle right now![NextLine]Come back with the {_p('Bolt Badge')}!"
        )
        t541[0][10].line = (
            "I'm a heartbreaker...[NextLine]My name... Charles.[End][NextLine]"
            f"I'm in a Rotation Battle now![NextLine]Come back with the {_p('Bolt Badge')}!"
        )
        t541[0][26].line = (
            "Charles is quite tough to beat.[End][NextLine]"
            f"With the {_p('Bolt Badge')}, you might[NextLine]be a match for him."
        )
        story_narc.files[541] = encode(t541)
        text_modified = True
    except Exception:
        pass

    if text_modified:
        _save_story_n03(rom, story_narc)
