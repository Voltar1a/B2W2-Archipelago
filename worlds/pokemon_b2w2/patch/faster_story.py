from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom


# Prepend commands to a zone's tt=2 (ON_TRANSITION) init script so skipped cutscenes never stu
def _add_transition_skip(
    narc_056: Any,
    scr_id: int,
    cmds: list[Any],
    narc_126: Any = None,
    ent_ids: list[int] | None = None,
) -> tuple[bool, bool]:
    from .script_editing import Line, assemble, disassemble

    if scr_id + 1 >= len(narc_056.files) or not narc_056.files[scr_id]:
        return False, False
    sf = disassemble(narc_056.files[scr_id])
    raw_init = narc_056.files[scr_id + 1] or b""
    entries: list[bytes] = []
    t2_sid: int | None = None
    pos = 0
    while pos + 2 <= len(raw_init):
        tt = int.from_bytes(raw_init[pos : pos + 2], "little")
        if tt == 0:
            break
        if pos + 6 > len(raw_init):
            break
        sid = int.from_bytes(raw_init[pos + 2 : pos + 6], "little")
        if tt == 2 and t2_sid is None:
            t2_sid = sid
        entries.append(raw_init[pos : pos + 6])
        pos += 6

    mod_126 = False
    if t2_sid is not None:
        lbl = f"scr{t2_sid - 1}"
        idx = sf.find_label(lbl)
        if idx == -1:
            return False, False
        sf.lines[idx + 1 : idx + 1] = cmds
    else:
        trailing = raw_init[pos:] if pos < len(raw_init) else b"\x00\x00"
        if not trailing:
            trailing = b"\x00\x00"
        new_idx = (max(sf.script_links.keys()) + 1) if sf.script_links else 0
        lbl = f"scr{new_idx}"
        sf.script_links[new_idx] = lbl
        sf.lines.extend([Line("label", [lbl]), *cmds, Line("command", ["VMHalt"])])
        # Insert at index 0 so every existing entry (including tt=1) and the trailing table shift together
        entries.insert(0, (2).to_bytes(2, "little") + (new_idx + 1).to_bytes(4, "little"))
        out_init = b"".join(entries) + trailing
        if len(out_init) % 4:
            out_init += b"\x00\x00"
        narc_056.files[scr_id + 1] = out_init
        if narc_126 is not None and ent_ids:
            for eid in ent_ids:
                if 0 <= eid < len(narc_126.files) and narc_126.files[eid] and len(narc_126.files[eid]) >= 4:
                    raw_ent = narc_126.files[eid]
                    sz = int.from_bytes(raw_ent[:4], "little")
                    if sz + 4 <= len(raw_ent):
                        narc_126.files[eid] = raw_ent[: sz + 4] + out_init
                        mod_126 = True

    narc_056.files[scr_id] = bytes(assemble(sf))
    return True, mod_126


# Applies streamlined cutscene skips under `faster_story`, plus discrete `skip_pokestar_studios`
def apply_faster_story(rom: NintendoDSRom, is_white2: bool, options: dict[str, Any]) -> None:
    faster = bool(options.get("faster_story", True))
    skip_catching = faster
    skip_pokestar = bool(options.get("skip_pokestar_studios", True))
    skip_pwt = bool(options.get("skip_pwt", True))
    skip_join = bool(options.get("skip_join_avenue", True))
    skip_cinematics = faster

    if not (faster or skip_catching or skip_pokestar or skip_pwt or skip_join or skip_cinematics):
        return

    try:
        from ..nds_compat import NARC, saveOverlayTable
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import NARC, saveOverlayTable
        except (ImportError, ValueError):
            from nds_compat import NARC, saveOverlayTable

    from .script_editing import Line, assemble, disassemble

    narc_056 = NARC(rom.getFileByName("a/0/5/6"))
    narc_126 = NARC(rom.getFileByName("a/1/2/6"))
    scr_to_ents: dict[int, list[int]] = {}
    try:
        narc_012 = NARC(rom.getFileByName("a/0/1/2"))
        hdr_012 = narc_012.files[0]
        for _z in range(len(hdr_012) // 48):
            _base = _z * 48
            _scr_id = int.from_bytes(hdr_012[_base + 6 : _base + 8], "little")
            _ent_id = int.from_bytes(hdr_012[_base + 22 : _base + 24], "little")
            scr_to_ents.setdefault(_scr_id, []).append(_ent_id)
    except Exception:
        pass

    modified_056 = False
    modified_126 = False
    narc_003_cache: Any = None
    modified_003 = False

    def _get_n03() -> Any:
        nonlocal narc_003_cache
        if narc_003_cache is None:
            narc_003_cache = NARC(rom.getFileByName("a/0/0/3"))
        return narc_003_cache

    if skip_catching:
        try:
            s874 = disassemble(narc_056.files[874])
            changed_874 = False
            scr0_874 = s874.find_label("scr0")
            if scr0_874 != -1 and scr0_874 + 1 < len(s874.lines):
                s874.lines[scr0_874 + 1 : scr0_874 + 1] = [
                    Line("command", ["WorkSetConst", 16547, 2]),
                    Line("command", ["FlagSet", 738]),
                    Line("command", ["FlagSet", 987]),
                    Line("command", ["FlagReset", 739]),
                    Line("command", ["FlagSet", 744]),
                    Line("command", ["FlagSet", 743]),
                    Line("command", ["FlagReset", 740]),
                    Line("command", ["FlagReset", 803]),
                    Line("command", ["HollowRivalSetValue", 4, 0]),
                    Line("command", ["WorkSetConst", 16545, 8]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_874 = True
            # Route 19 Alder ledge-jump scene (scr1) - also skip if entered from Floccesy side
            scr1_874 = s874.find_label("scr1")
            if scr1_874 != -1 and scr1_874 + 1 < len(s874.lines):
                s874.lines[scr1_874 + 1 : scr1_874 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 1]),
                    Line("command", ["WorkSetConst", 16547, 2]),
                    Line("command", ["FlagSet", 738]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_874 = True
            if changed_874:
                narc_056.files[874] = bytes(assemble(s874))
                modified_056 = True
        except Exception:
            pass

    if faster:
        # Floccesy Town: skip Alder arrival (scr2), house/Town Map scene (scr3), and post-ranch intercept (scr5/scr6)
        try:
            s878 = disassemble(narc_056.files[878])
            changed_878 = False
            for lbl in ("scr2", "scr3"):
                pos = s878.find_label(lbl)
                if pos != -1 and pos + 1 < len(s878.lines):
                    s878.lines[pos + 1 : pos + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["ActorSetGPos", 0, 107, 2, 662, 1]),
                        Line("command", ["WorkSetConst", 16549, 2]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_878 = True
            for lbl in ("scr5", "scr6"):
                pos = s878.find_label(lbl)
                if pos != -1 and pos + 1 < len(s878.lines):
                    s878.lines[pos + 1 : pos + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["ActorDelete", 0]),
                        Line("command", ["WorkSetConst", 16549, 4]),
                        Line("command", ["FlagSet", 731]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_878 = True
            if changed_878:
                narc_056.files[878] = bytes(assemble(s878))
                modified_056 = True
        except Exception:
            pass

        # Virbank City (z448, s896, txt 180) & Virbank Gym (s1004):
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            s896 = disassemble(narc_056.files[896])
            changed_896 = False
            for lbl_name in ("scr0", "scr8"):
                idx = s896.find_label(lbl_name)
                if idx != -1 and idx + 1 < len(s896.lines):
                    s896.lines[idx + 1 : idx + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["ActorDelete", 0]),
                        Line("command", ["ActorDelete", 1]),
                        Line("command", ["WorkSetConst", 16556, 2]),
                        Line("command", ["FlagSet", 726]),
                        Line("command", ["FlagSet", 2489]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_896 = True
            idx23 = s896.find_label("scr23")
            if idx23 != -1 and s896.find_label("lbl_virbank_init_done") == -1:
                s896.lines[idx23 + 1 : idx23 + 1] = [
                    Line("command", ["StackPush", 16556]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_virbank_init_done"]),
                    Line("command", ["WorkSetConst", 16556, 2]),
                    Line("command", ["FlagSet", 726]),
                    Line("command", ["FlagSet", 2489]),
                    Line("label", ["lbl_virbank_init_done"]),
                ]
                changed_896 = True
            idx9 = s896.find_label("scr9")
            if idx9 != -1 and idx9 + 1 < len(s896.lines):
                s896.lines[idx9 + 1 : idx9 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["WorkSetConst", 16556, 5]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_896 = True
            idx12 = s896.find_label("scr12")
            if idx12 != -1:
                e12 = len(s896.lines)
                for k in range(idx12 + 1, len(s896.lines)):
                    if s896.lines[k].type == "label" and str(s896.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e12 = k
                        break
                # Remove Yes/No prompt (Msg 17..VMJumpIf lbl13_53) before Grunt 690 battle
                p_m17 = next((i for i in range(idx12, e12) if s896.lines[i].type == "command" and s896.lines[i].parts == ["MsgActor", 1024, 17, 0, 0]), -1)
                p_ptm = next((i for i in range(idx12, e12) if s896.lines[i].type == "command" and s896.lines[i].parts == ["PlayTrainerMusic", 751]), -1)
                if p_m17 != -1 and p_ptm != -1 and p_m17 < p_ptm:
                    del s896.lines[p_m17:p_ptm]
                    e12 -= (p_ptm - p_m17)
                    changed_896 = True
                # After Grunts deleted (ActorDelete 11), jump straight to Roxie's Msg 23 (skipping Hugh/Roxie banter)
                p_del11 = next((i for i in range(idx12, e12) if s896.lines[i].type == "command" and s896.lines[i].parts == ["ActorDelete", 11]), -1)
                p_m23 = next((i for i in range(idx12, e12) if s896.lines[i].type == "command" and s896.lines[i].parts == ["MsgActorEx", 1024, 23, 7, 0, 0]), -1)
                if p_del11 != -1 and p_m23 != -1 and p_del11 + 1 < p_m23:
                    del s896.lines[p_del11 + 1 : p_m23]
                    e12 -= (p_m23 - (p_del11 + 1))
                    changed_896 = True
                # Right after HM01 Cut gift (StackPop 32768), replace Roxie/Hugh walk-offs + Hugh Cut tutorial (Msg 24)
                # with a quick fade out deleting Roxie (7) & Hugh (8) before WorkSetConst 16556, 6
                p_rt2805 = next((i for i in range(idx12, e12) if s896.lines[i].type == "command" and s896.lines[i].parts == ["RTCallGlobal", 2805]), -1)
                p_w16556 = next((i for i in range(idx12, e12) if s896.lines[i].type == "command" and s896.lines[i].parts == ["WorkSetConst", 16556, 6]), -1)
                if p_rt2805 != -1 and p_w16556 != -1:
                    p_after_pop = p_rt2805 + 1
                    for m in range(p_rt2805 + 1, min(p_w16556, p_rt2805 + 5)):
                        if s896.lines[m].type == "command" and s896.lines[m].parts == ["StackPop", 32768]:
                            p_after_pop = m + 1
                            break
                    if p_after_pop < p_w16556:
                        s896.lines[p_after_pop:p_w16556] = [
                            Line("command", ["FadeScreen", 3, 0, 16, 4]),
                            Line("command", ["ResetScreen"]),
                            Line("command", ["ActorDelete", 7]),
                            Line("command", ["ActorDelete", 8]),
                            Line("command", ["FadeScreen", 3, 16, 0, 4]),
                            Line("command", ["ResetScreen"]),
                        ]
                        changed_896 = True
            idx22 = s896.find_label("scr22")
            if idx22 != -1 and idx22 + 1 < len(s896.lines):
                s896.lines[idx22 + 1 : idx22 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 0]),
                    Line("command", ["ActorDelete", 1]),
                    Line("command", ["FlagSet", 726]),
                    Line("command", ["FlagReset", 763]),
                    Line("command", ["WorkSetConst", 16556, 8]),
                    Line("command", ["FlagReset", 722]),
                    Line("command", ["FlagReset", 723]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_896 = True
            if changed_896:
                narc_056.files[896] = bytes(assemble(s896))
                modified_056 = True
                narc_003 = _get_n03()
                t180 = _dec_txt(narc_003.files[180])
                if len(t180[0]) > 23:
                    t180[0][23].line = "Roxie: Thanks for the help![NextLine]Here, take this![End]"
                    narc_003.files[180] = _enc_txt(t180)
                    modified_003 = True
        except Exception:
            pass

        # Skip all story Xtransceiver calls (s128, s240, s480, s674, s824, s854, s896):
        for xsid in (128, 240, 480, 674, 824, 854, 896):
            try:
                sf_x = disassemble(narc_056.files[xsid])
                lines_x = sf_x.lines
                # Locate CallXTransceiver spans and strip from PlayFanfare 1327 (or Xtransciever4) through FlashBlackInstant
                to_remove: set[int] = set()
                for idx, ln in enumerate(lines_x):
                    if ln.type == "command" and ln.parts[0] == "CallXTransceiver":
                        # Scan backwards for start of Xtransceiver block (Xtransciever4 or PlayFanfare 1327)
                        start = idx
                        for k in range(idx - 1, max(-1, idx - 16), -1):
                            lk = lines_x[k]
                            if lk.type == "command" and lk.parts == ["PlayFanfare", 1327]:
                                start = k
                                break
                            if lk.type == "command" and lk.parts[0] == "Xtransciever4 (0x1A4)":
                                start = k
                                # keep scanning a bit further back for PlayFanfare 1327
                        # Scan forwards for FlashBlackInstant + Xtransciever7
                        end = idx + 1
                        for k in range(idx + 1, min(len(lines_x), idx + 12)):
                            lk = lines_x[k]
                            if lk.type == "command" and lk.parts[0] == "FlashBlackInstant":
                                end = k + 1
                                if k + 1 < len(lines_x) and lines_x[k + 1].type == "command" and lines_x[k + 1].parts[0] == "Xtransciever7 (0x1A7)":
                                    end = k + 2
                                break
                        for k in range(start, end):
                            if lines_x[k].type != "label":
                                to_remove.add(k)
                if to_remove:
                    sf_x.lines = [ln for i, ln in enumerate(lines_x) if i not in to_remove]
                    narc_056.files[xsid] = bytes(assemble(sf_x))
                    modified_056 = True
            except Exception:
                pass

        # Floccesy Ranch (z445, s890, txt 315):
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            s890 = disassemble(narc_056.files[890])
            changed_890 = False
            # End of scr2: keep WorkSetConst 16551, 1 (so scripts.py still hooks check 2343)
            # and immediately advance 16551 -> 2 with Hugh at northwest (22, 22)
            i = 0
            while i < len(s890.lines):
                l = s890.lines[i]
                if l.type == "command" and l.parts == ["ActorSetGPos", 0, 25, 2, 44, 0]:
                    s890.lines[i] = Line("command", ["ActorSetGPos", 0, 22, 3, 22, 0])
                    changed_890 = True
                elif l.type == "command" and l.parts == ["WorkSetConst", 16551, 1]:
                    s890.lines.insert(i + 1, Line("command", ["WorkSetConst", 16551, 2]))
                    changed_890 = True
                    i += 1
                i += 1
            # End of scr4: keep WorkSetConst 16551, 3 (so scripts.py still hooks check 2344)
            # and advance 16551 -> 4 without teleporting Hugh away so he walks off naturally
            for i, l in enumerate(s890.lines):
                if l.type == "command" and l.parts == ["WorkSetConst", 16551, 3]:
                    s890.lines[i + 1 : i + 1] = [
                        Line("command", ["WorkSetConst", 16551, 4]),
                    ]
                    changed_890 = True
                    break
            # Trim scr6: drop Hugh's MsgInfo 26 + walk-in and Grunt Msg 27/YesNo/28/29 -> Grunt turns & speaks Msg 30
            scr6_i = s890.find_label("scr6")
            if scr6_i != -1:
                p_m26 = next(
                    (i for i in range(scr6_i, len(s890.lines))
                     if s890.lines[i].type == "command" and s890.lines[i].parts == ["WordSetLoadRivalName", 1]),
                    -1,
                )
                p_m30 = next(
                    (i for i in range(scr6_i, len(s890.lines))
                     if s890.lines[i].type == "command" and s890.lines[i].parts == ["MsgActorEx", 1024, 30, 16, 5, 0]),
                    -1,
                )
                if p_m26 != -1 and p_m30 != -1 and p_m26 < p_m30:
                    s890.lines[p_m26:p_m30] = [
                        Line("command", ["ActorCmdExec", 16, "act4_19"]),
                        Line("command", ["ActorCmdWait"]),
                    ]
                    changed_890 = True
            p_app = next((i for i, l in enumerate(s890.lines) if l.type == "command" and l.parts == ["ActorCmdExec", 0, "act7_51"]), -1)
            p_end = next((i for i in range(p_app + 1, len(s890.lines)) if s890.lines[i].type == "command" and s890.lines[i].parts == ["ActorSetGPos", 1, 46, 2, 42, 1]), -1) if p_app != -1 else -1
            if p_app != -1 and p_end != -1 and p_app < p_end:
                s890.lines[p_app + 1 : p_end] = [
                    Line("command", ["VMSleep", 20]),
                    Line("command", ["FadeScreen", 3, 0, 16, 4]),
                    Line("command", ["ActorCmdWait"]),
                    Line("command", ["ResetScreen"]),
                    Line("command", ["ActorDelete", 0]),
                    Line("command", ["ActorDelete", 16]),
                ]
                changed_890 = True
            # Also advance Floccesy Town Alder state (16549 = 3 -> 4, FlagSet 731) at end of scr6
            # so returning to Floccesy Town skips Alder's post-ranch intercept cleanly with zero stutter
            for i, l in enumerate(s890.lines):
                if l.type == "command" and l.parts == ["WorkSetConst", 16549, 3]:
                    s890.lines[i : i + 1] = [
                        Line("command", ["WorkSetConst", 16549, 4]),
                        Line("command", ["FlagSet", 731]),
                    ]
                    changed_890 = True
                    break
            if changed_890:
                narc_056.files[890] = bytes(assemble(s890))
                modified_056 = True
                narc_003 = _get_n03()
                t315 = _dec_txt(narc_003.files[315])
                if len(t315[0]) > 30:
                    t315[0][30].line = (
                        "Tch... You little pest![End][NextLine]"
                        "All of this is your fault![NextLine]"
                        "Take this!"
                    )
                    narc_003.files[315] = _enc_txt(t315)
                    modified_003 = True
        except Exception:
            pass

        # Aspertia City post-Gym (z427, s854 scr22, txt 169):
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            s854 = disassemble(narc_056.files[854])
            scr22_idx = s854.find_label("scr22")
            if scr22_idx != -1:
                scr22_end = len(s854.lines)
                for k in range(scr22_idx + 1, len(s854.lines)):
                    if s854.lines[k].type == "label" and str(s854.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        scr22_end = k
                        break
                p_m81 = next(
                    (i for i in range(scr22_idx, scr22_end)
                     if s854.lines[i].type == "command" and s854.lines[i].parts == ["MsgActorEx", 1024, 81, 2, 0, 0]),
                    -1,
                )
                p_hugh = next(
                    (i for i in range(scr22_idx, scr22_end)
                     if s854.lines[i].type == "command" and s854.lines[i].parts == ["ActorNew", 53, 740, 1, 251, 291, 0]),
                    -1,
                )
                if p_m81 != -1 and p_hugh != -1 and p_m81 < p_hugh:
                    s854.lines[p_m81:p_hugh] = [
                        Line("command", ["PlaySound", 1369]),
                        Line("command", ["FlagReset", 741]),
                        Line("command", ["ActorAdd", 7]),
                        Line("command", ["WaitSound"]),
                        Line("command", ["ActorWalkRoute", 7, 39, 740, 1, 8, 0]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["HollowRivalSetFlag", 2]),
                        Line("command", ["HollowRivalSetFlag", 3]),
                        Line("command", ["HollowRivalSetFlag", 0]),
                    ]
                    narc_056.files[854] = bytes(assemble(s854))
                    modified_056 = True
                    narc_003 = _get_n03()
                    t169 = _dec_txt(narc_003.files[169])
                    if len(t169[0]) > 80:
                        t169[0][80].line = (
                            "Oh, you beat the Gym Leader![NextLine]"
                            "Amazing! Here, this is from me![End]"
                        )
                        narc_003.files[169] = _enc_txt(t169)
                        modified_003 = True
        except Exception:
            pass

        # Castelia City (z28 s56, z31 s62, z40 s80):
        try:
            # z40 Sewer Pier (s80): set 16561=3, 16562=2, FlagSet 751/753/754 on transition (scr3)
            # so Iris/Hugh never spawn, scr4 moves the sewer guard aside, and scr0 never triggers
            s80 = disassemble(narc_056.files[80])
            changed_80 = False
            idx3_80 = s80.find_label("scr3")
            if idx3_80 != -1 and s80.find_label("lbl_castelia_sewer_init") == -1:
                s80.lines[idx3_80 + 1 : idx3_80 + 1] = [
                    Line("command", ["StackPush", 16562]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_castelia_sewer_init"]),
                    Line("command", ["WorkSetConst", 16561, 3]),
                    Line("command", ["WorkSetConst", 16562, 2]),
                    Line("command", ["FlagSet", 751]),
                    Line("command", ["FlagSet", 753]),
                    Line("command", ["FlagSet", 754]),
                    Line("command", ["HollowRivalSetValue", 1, 1]),
                    Line("label", ["lbl_castelia_sewer_init"]),
                ]
                changed_80 = True
            idx0_80 = s80.find_label("scr0")
            if idx0_80 != -1 and idx0_80 + 1 < len(s80.lines):
                s80.lines[idx0_80 + 1 : idx0_80 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["WorkSetConst", 16561, 3]),
                    Line("command", ["WorkSetConst", 16562, 2]),
                    Line("command", ["FlagSet", 751]),
                    Line("command", ["FlagSet", 753]),
                    Line("command", ["FlagSet", 754]),
                    Line("command", ["HollowRivalSetValue", 1, 1]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_80 = True
            for exit_lbl in ("scr5", "scr6"):
                idx_ex = s80.find_label(exit_lbl)
                if idx_ex != -1 and idx_ex + 1 < len(s80.lines):
                    s80.lines[idx_ex + 1 : idx_ex + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["WorkSetConst", 16562, 4]),
                        Line("command", ["FlagSet", 752]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_80 = True
            if changed_80:
                narc_056.files[80] = bytes(assemble(s80))
                modified_056 = True

            # z28 Oceanfront Road (s56): init sewer-open state & skip Iris PokéCenter (scr21) / Pier approach (scr8)
            s56 = disassemble(narc_056.files[56])
            changed_56 = False
            idx22_56 = s56.find_label("scr22")
            if idx22_56 != -1 and s56.find_label("lbl_castelia_56_init") == -1:
                s56.lines[idx22_56 + 1 : idx22_56 + 1] = [
                    Line("command", ["StackPush", 16562]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_castelia_56_init"]),
                    Line("command", ["WorkSetConst", 16561, 3]),
                    Line("command", ["WorkSetConst", 16562, 2]),
                    Line("command", ["FlagSet", 751]),
                    Line("command", ["FlagSet", 753]),
                    Line("command", ["FlagSet", 754]),
                    Line("command", ["HollowRivalSetValue", 1, 1]),
                    Line("label", ["lbl_castelia_56_init"]),
                ]
                changed_56 = True
            for lbl_56 in ("scr21", "scr8"):
                idx_l = s56.find_label(lbl_56)
                if idx_l != -1 and idx_l + 1 < len(s56.lines):
                    s56.lines[idx_l + 1 : idx_l + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["WorkSetConst", 16561, 3]),
                        Line("command", ["WorkSetConst", 16562, 2]),
                        Line("command", ["FlagSet", 751]),
                        Line("command", ["FlagSet", 753]),
                        Line("command", ["FlagSet", 754]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_56 = True
            if changed_56:
                narc_056.files[56] = bytes(assemble(s56))
                modified_056 = True

            # z31 Gym Street (s62 scr1): skip Clyde + Iris cutscene -> straight to Clyde's short reminder
            s62 = disassemble(narc_056.files[62])
            idx1_62 = s62.find_label("scr1")
            if idx1_62 != -1 and s62.find_label("lbl2_2") != -1:
                s62.lines[idx1_62 + 1 : idx1_62 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["StackPush", 16562]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl2_2"]),
                    Line("command", ["WorkSetConst", 16561, 3]),
                    Line("command", ["WorkSetConst", 16562, 2]),
                    Line("command", ["FlagSet", 751]),
                    Line("command", ["FlagSet", 753]),
                    Line("command", ["FlagSet", 754]),
                    Line("command", ["VMJump", "lbl2_2"]),
                ]
                narc_056.files[62] = bytes(assemble(s62))
                modified_056 = True

            # Castelia Sewers (z495, s990):
            s990 = disassemble(narc_056.files[990])
            changed_990 = False
            p_m0 = next((i for i, l in enumerate(s990.lines) if l.type == "command" and l.parts == ["MsgActorEx", 1024, 0, 0, 0, 0]), -1)
            p_m2 = next((i for i in range(p_m0 + 1, len(s990.lines)) if s990.lines[i].type == "command" and s990.lines[i].parts == ["MsgActorEx", 1024, 2, 0, 0, 0]), -1) if p_m0 != -1 else -1
            if p_m0 != -1 and p_m2 != -1 and p_m0 < p_m2:
                del s990.lines[p_m0:p_m2]
                changed_990 = True
            idx2_990 = s990.find_label("scr2")
            if idx2_990 != -1:
                e2_990 = len(s990.lines)
                for k in range(idx2_990 + 1, len(s990.lines)):
                    if s990.lines[k].type == "label" and str(s990.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e2_990 = k
                        break
                # Pre-battle: skip Msg 11..Msg 16 -> jump straight to Msg 17 ("Let's do this!")
                p_m11 = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["MsgActorEx", 1024, 11, 254, 0, 0]), -1)
                p_m17 = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["MsgActorEx", 1024, 17, 254, 4, 0]), -1)
                if p_m11 != -1 and p_m17 != -1 and p_m11 < p_m17:
                    del s990.lines[p_m11:p_m17]
                    e2_990 -= (p_m17 - p_m11)
                    changed_990 = True
                # Post-battle: after Grunts deleted (ActorDelete 2), skip Burgh entrance/chat (Msg 19..25)
                # straight to Hugh turning to player & giving HM04 Strength (Msg 26)
                p_del2 = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["ActorDelete", 2]), -1)
                p_m26 = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["MsgActorEx", 1024, 26, 254, 4, 0]), -1)
                if p_del2 != -1 and p_m26 != -1 and p_del2 + 1 < p_m26:
                    s990.lines[p_del2 + 1 : p_m26] = [
                        Line("command", ["ActorCmdExec", 254, "act3_5"]),
                        Line("command", ["ActorCmdExec", 255, "act3_6"]),
                        Line("command", ["ActorCmdWait"]),
                    ]
                    e2_990 += 3 - (p_m26 - (p_del2 + 1))
                    changed_990 = True
                # After HM04 Strength gift (Msg 27..StopCameraEvent), have Hugh run south then fade out & back in cleanly
                p_m27 = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["MsgActorEx", 1024, 27, 254, 4, 0]), -1)
                p_stopcam = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["StopCameraEvent"]), -1)
                if p_m27 != -1 and p_stopcam != -1 and p_m27 < p_stopcam:
                    fade_block = [
                        Line("command", ["ActorCmdExec", 254, "act_990_hugh_south"]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["FadeScreen", 3, 0, 16, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["ResetCamera", 1]),
                        Line("command", ["EndCameraEvent"]),
                        Line("command", ["ReleaseCamera"]),
                        Line("command", ["StopCameraEvent"]),
                    ]
                    s990.lines[p_m27 : p_stopcam + 1] = fade_block
                    e2_990 += len(fade_block) - (p_stopcam + 1 - p_m27)
                    # Fade back in cleanly right after ActorDelete 21
                    p_del21 = next((i for i in range(idx2_990, e2_990) if s990.lines[i].type == "command" and s990.lines[i].parts == ["ActorDelete", 21]), -1)
                    if p_del21 != -1:
                        s990.lines[p_del21 + 1 : p_del21 + 1] = [
                            Line("command", ["FadeScreen", 3, 16, 0, 4]),
                            Line("command", ["ResetScreen"]),
                        ]
                    if s990.find_label("act_990_hugh_south") == -1:
                        s990.lines.extend([
                            Line("label", ["act_990_hugh_south"]),
                            Line("action", ["WalkS4F", 5]),
                            Line("action", ["EndAction", 0]),
                        ])
                    changed_990 = True
            if changed_990:
                narc_056.files[990] = bytes(assemble(s990))
                modified_056 = True
        except Exception:
            pass

        # Musical Theatre (z77, s154, txt 87):
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            s154 = disassemble(narc_056.files[154])
            changed_154 = False
            # sub40: skip Dress Up tutorial -> just mark var 16519 = 2 and return
            idx_sub40 = s154.find_label("sub40")
            if idx_sub40 != -1 and idx_sub40 + 1 < len(s154.lines):
                s154.lines[idx_sub40 + 1 : idx_sub40 + 1] = [
                    Line("command", ["WorkSetConst", 16519, 2]),
                    Line("command", ["VMReturn"]),
                ]
                changed_154 = True
            # scr10: trim Memory Link intro (Msg 38..42 -> straight to WordSetMemoryLinkPlayerName + MsgSystem 55)
            # and normal intro (skip Msg 0 and Msg 2, keeping Msg 1 + Prop Case AP check RTCallGlobal 2805)
            idx10_154 = s154.find_label("scr10")
            if idx10_154 != -1:
                e10_154 = len(s154.lines)
                for k in range(idx10_154 + 1, len(s154.lines)):
                    if s154.lines[k].type == "label" and str(s154.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e10_154 = k
                        break
                p_m38 = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["MsgActorEx", 1024, 38, 11, 0, 0]), -1)
                p_mlname = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts[0] == "WordSetMemoryLinkPlayerName"), -1)
                if p_m38 != -1 and p_mlname != -1 and p_m38 < p_mlname:
                    del s154.lines[p_m38:p_mlname]
                    e10_154 -= (p_mlname - p_m38)
                    changed_154 = True
                p_m42 = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["MsgActorEx", 1024, 42, 11, 0, 0]), -1)
                p_m55 = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["MsgSystem", 55, 0]), -1)
                if p_m42 != -1 and p_m55 != -1 and p_m42 < p_m55:
                    del s154.lines[p_m42:p_m55]
                    e10_154 -= (p_m55 - p_m42)
                    changed_154 = True
                p_m0 = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["MsgActorEx", 1024, 0, 11, 0, 0]), -1)
                p_m1 = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["MsgActorEx", 1024, 1, 11, 0, 0]), -1)
                if p_m0 != -1 and p_m1 != -1 and p_m0 < p_m1:
                    del s154.lines[p_m0:p_m1]
                    e10_154 -= (p_m1 - p_m0)
                    changed_154 = True
                p_m2 = next((i for i in range(idx10_154, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["MsgActorEx", 1024, 2, 11, 0, 0]), -1)
                p_call40 = next((i for i in range(p_m2 + 1, e10_154) if s154.lines[i].type == "command" and s154.lines[i].parts == ["VMCall", "sub40"]), -1) if p_m2 != -1 else -1
                if p_m2 != -1 and p_call40 != -1 and p_m2 < p_call40:
                    del s154.lines[p_m2:p_call40]
                    changed_154 = True
            if changed_154:
                narc_056.files[154] = bytes(assemble(s154))
                modified_056 = True
                narc_003 = _get_n03()
                t87 = _dec_txt(narc_003.files[87])
                if len(t87[0]) > 55:
                    t87[0][1].line = "Welcome to the Pokémon Musical![NextLine]Here, take this Prop Case![End]"
                    t87[0][55].line = (
                        "Watch the Memory Link Musical flashback[NextLine]"
                        "and receive [c_100_#1_0]'s Props?"
                    )
                    narc_003.files[87] = _enc_txt(t87)
                    modified_003 = True
        except Exception:
            pass

        # Route 5 (z329, s658 scr17): after Bianca gives HM02 Fly check (RTCallGlobal 2805, flag 2373),
        # skip dragging the player into the Hidden Grotto tutorial and fade Bianca out cleanly
        try:
            s658 = disassemble(narc_056.files[658])
            idx17_658 = s658.find_label("scr17")
            if idx17_658 != -1:
                e17_658 = len(s658.lines)
                for k in range(idx17_658 + 1, len(s658.lines)):
                    if s658.lines[k].type == "label" and str(s658.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e17_658 = k
                        break
                p_m48 = next((i for i in range(idx17_658, e17_658) if s658.lines[i].type == "command" and s658.lines[i].parts == ["MsgActorGendered", 1024, 48, 49, 251, 0, 0]), -1)
                p_w16697 = next((i for i in range(idx17_658, e17_658) if s658.lines[i].type == "command" and s658.lines[i].parts == ["WorkSetConst", 16697, 1]), -1)
                if p_m48 != -1 and p_w16697 != -1 and p_m48 < p_w16697:
                    s658.lines[p_m48:p_w16697] = [
                        Line("command", ["FadeScreen", 3, 0, 16, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["ActorDelete", 251]),
                        Line("command", ["FadeToDefaultMusic"]),
                        Line("command", ["FadeScreen", 3, 16, 0, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["HiddenHollowSet", 1, 0, 0, 0]),
                    ]
                    narc_056.files[658] = bytes(assemble(s658))
                    modified_056 = True
        except Exception:
            pass

        # Driftveil City (z96 s192 scr10 & Plasma House z104 s208 scr0):
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            s192 = disassemble(narc_056.files[192])
            idx10_192 = s192.find_label("scr10")
            changed_192 = False
            if idx10_192 != -1 and idx10_192 + 1 < len(s192.lines):
                s192.lines[idx10_192 + 1 : idx10_192 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 2]),
                    Line("command", ["ActorDelete", 3]),
                    Line("command", ["ActorDelete", 5]),
                    Line("command", ["FlagSet", 716]),
                    Line("command", ["FlagSet", 707]),
                    Line("command", ["WorkSetConst", 16579, 1]),
                    Line("command", ["FlagSet", 2478]),
                    Line("command", ["HollowRivalSetValue", 1, 9]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_192 = True
            idx13_192 = s192.find_label("scr13")
            if idx13_192 != -1 and idx13_192 + 1 < len(s192.lines):
                s192.lines[idx13_192 + 1 : idx13_192 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 6]),
                    Line("command", ["ActorDelete", 5]),
                    Line("command", ["WorkSetConst", 16579, 5]),
                    Line("command", ["FlagSet", 716]),
                    Line("command", ["FlagSet", 717]),
                    Line("command", ["FlagSet", 708]),
                    Line("command", ["FlagSet", 1001]),
                    Line("command", ["WorkSetConst", 16581, 1]),
                    Line("command", ["HollowRivalSetValue", 1, 12]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_192 = True
            if changed_192:
                narc_056.files[192] = bytes(assemble(s192))
                modified_056 = True

            s208 = disassemble(narc_056.files[208])
            idx0_208 = s208.find_label("scr0")
            if idx0_208 != -1 and idx0_208 + 1 < len(s208.lines):
                s208.lines[idx0_208 + 1 : idx0_208 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["MsgActorEx", 1024, 0, 0, 3, 0]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["FlagSet", 719]),
                    Line("command", ["WorkSetConst", 16703, 1]),
                    Line("command", ["HollowRivalSetValue", 1, 10]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                narc_056.files[208] = bytes(assemble(s208))
                modified_056 = True
                narc_003 = _get_n03()
                t123 = _dec_txt(narc_003.files[123])
                if len(t123[0]) > 0:
                    t123[0][0].line = (
                        "Rood: Welcome. Feel free to speak with[NextLine]"
                        "me if you'd like to hear about N.[End]"
                    )
                    narc_003.files[123] = _enc_txt(t123)
                    modified_003 = True
        except Exception:
            pass

        # Mistralton City (z107, s214 scr4): trim Juniper intro (Msg 0..2 -> straight to Msg 3 + Master Ball check)
        # and skip Skyla's post-gift walk-over & chat (Msg 4..13 -> fade out deleting Juniper & Skyla)
        try:
            s214 = disassemble(narc_056.files[214])
            idx4_214 = s214.find_label("scr4")
            if idx4_214 != -1:
                e4_214 = len(s214.lines)
                for k in range(idx4_214 + 1, len(s214.lines)):
                    if s214.lines[k].type == "label" and str(s214.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e4_214 = k
                        break
                changed_214 = False
                p_m0_214 = next((i for i in range(idx4_214, e4_214) if s214.lines[i].type == "command" and s214.lines[i].parts == ["MsgActorEx", 1024, 0, 4, 0, 0]), -1)
                p_m3_214 = next((i for i in range(idx4_214, e4_214) if s214.lines[i].type == "command" and s214.lines[i].parts == ["WorkSetConst", 32803, 0]), -1)
                if p_m0_214 != -1 and p_m3_214 != -1 and p_m0_214 < p_m3_214:
                    del s214.lines[p_m0_214:p_m3_214]
                    e4_214 -= (p_m3_214 - p_m0_214)
                    changed_214 = True
                p_m4_214 = next((i for i in range(idx4_214, e4_214) if s214.lines[i].type == "command" and s214.lines[i].parts == ["MsgActorEx", 1024, 4, 4, 0, 0]), -1)
                p_f765 = next((i for i in range(idx4_214, e4_214) if s214.lines[i].type == "command" and s214.lines[i].parts == ["FlagSet", 765]), -1)
                if p_m4_214 != -1 and p_f765 != -1 and p_m4_214 < p_f765:
                    s214.lines[p_m4_214:p_f765] = [
                        Line("command", ["FadeScreen", 3, 0, 16, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["ActorDelete", 4]),
                        Line("command", ["ActorDelete", 3]),
                        Line("command", ["FadeScreen", 3, 16, 0, 4]),
                        Line("command", ["ResetScreen"]),
                        Line("command", ["FadeToDefaultMusic"]),
                    ]
                    changed_214 = True
                if changed_214:
                    narc_056.files[214] = bytes(assemble(s214))
                    modified_056 = True
        except Exception:
            pass

        # Route 6 (z331 s662 scr4 Cobalion & Season Lab z332 s664 scr2 Cheren HM03 Surf):
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            s662 = disassemble(narc_056.files[662])
            idx4_662 = s662.find_label("scr4")
            if idx4_662 != -1 and idx4_662 + 1 < len(s662.lines):
                s662.lines[idx4_662 + 1 : idx4_662 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["FlagSet", 773]),
                    Line("command", ["FlagSet", 774]),
                    Line("command", ["WorkSetConst", 16586, 2]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                narc_056.files[662] = bytes(assemble(s662))
                modified_056 = True

            s664 = disassemble(narc_056.files[664])
            idx2_664 = s664.find_label("scr2")
            if idx2_664 != -1:
                e2_664 = len(s664.lines)
                for k in range(idx2_664 + 1, len(s664.lines)):
                    if s664.lines[k].type == "label" and str(s664.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e2_664 = k
                        break
                changed_664 = False
                p_m0_664 = next((i for i in range(idx2_664, e2_664) if s664.lines[i].type == "command" and s664.lines[i].parts == ["MsgActorEx", 1024, 0, 0, 0, 0]), -1)
                p_m3_664 = next((i for i in range(idx2_664, e2_664) if s664.lines[i].type == "command" and s664.lines[i].parts == ["MsgActorEx", 1024, 3, 0, 0, 0]), -1)
                if p_m0_664 != -1 and p_m3_664 != -1 and p_m0_664 < p_m3_664:
                    del s664.lines[p_m0_664:p_m3_664]
                    e2_664 -= (p_m3_664 - p_m0_664)
                    changed_664 = True
                p_m4_664 = next((i for i in range(idx2_664, e2_664) if s664.lines[i].type == "command" and s664.lines[i].parts == ["MsgActorEx", 1024, 4, 0, 0, 0]), -1)
                p_f2439 = next((i for i in range(idx2_664, e2_664) if s664.lines[i].type == "command" and s664.lines[i].parts == ["FlagSet", 2439]), -1)
                if p_m4_664 != -1 and p_f2439 != -1 and p_m4_664 < p_f2439:
                    del s664.lines[p_m4_664:p_f2439]
                    changed_664 = True
                if changed_664:
                    narc_056.files[664] = bytes(assemble(s664))
                    modified_056 = True
                    narc_003 = _get_n03()
                    t544 = _dec_txt(narc_003.files[544])
                    if len(t544[0]) > 3:
                        t544[0][3].line = "Cheren: Take this--it should help you[NextLine]on your journey![End]"
                        narc_003.files[544] = _enc_txt(t544)
                        modified_003 = True
        except Exception:
            pass

        # Chargestone Cave 1F (z195, s390): skip Bianca floating-stones tutorial (scr2) & N flashback (scr3)
        try:
            s390 = disassemble(narc_056.files[390])
            changed_390 = False
            idx2_390 = s390.find_label("scr2")
            if idx2_390 != -1 and idx2_390 + 1 < len(s390.lines):
                s390.lines[idx2_390 + 1 : idx2_390 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 13]),
                    Line("command", ["WorkSetConst", 16594, 1]),
                    Line("command", ["FlagSet", 788]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_390 = True
            idx3_390 = s390.find_label("scr3")
            if idx3_390 != -1 and idx3_390 + 1 < len(s390.lines):
                s390.lines[idx3_390 + 1 : idx3_390 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 11]),
                    Line("command", ["FlagSet", 789]),
                    Line("command", ["WorkSetConst", 16595, 1]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_390 = True
            if changed_390:
                narc_056.files[390] = bytes(assemble(s390))
                modified_056 = True
        except Exception:
            pass

        # Lentimas Town (z458, s916 scr8/scr0): skip Juniper/Skyla/Bianca arrival lore dump
        try:
            s916 = disassemble(narc_056.files[916])
            changed_916 = False
            idx8_916 = s916.find_label("scr8")
            if idx8_916 != -1 and s916.find_label("lbl_916_arrival_ok") == -1:
                s916.lines[idx8_916 + 1 : idx8_916 + 1] = [
                    Line("command", ["StackPush", 16587]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_916_arrival_ok"]),
                    Line("command", ["FlagSet", 776]),
                    Line("command", ["FlagSet", 777]),
                    Line("command", ["WorkSetConst", 16587, 2]),
                    Line("command", ["WorkSetConst", 16672, 1]),
                    Line("command", ["FlagReset", 959]),
                    Line("label", ["lbl_916_arrival_ok"]),
                ]
                changed_916 = True
            idx0_916 = s916.find_label("scr0")
            if idx0_916 != -1 and idx0_916 + 1 < len(s916.lines):
                s916.lines[idx0_916 + 1 : idx0_916 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 5]),
                    Line("command", ["ActorDelete", 2]),
                    Line("command", ["FlagSet", 776]),
                    Line("command", ["FlagSet", 777]),
                    Line("command", ["WorkSetConst", 16587, 2]),
                    Line("command", ["WorkSetConst", 16672, 1]),
                    Line("command", ["FlagReset", 959]),
                    Line("command", ["HollowRivalSetValue", 3, 4]),
                    Line("command", ["HollowRivalSetValue", 0, 4]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_916 = True
            if changed_916:
                narc_056.files[916] = bytes(assemble(s916))
                modified_056 = True
        except Exception:
            pass

        # Lacunosa Town (z406, s812): skip Juniper/Bianca/Old Lady Kyurem legend (scr2 & scr3)
        # while keeping the Zinzolin & Plasma Grunt Double Battle with Hugh intact
        try:
            s812 = disassemble(narc_056.files[812])
            changed_812 = False
            for lbl_812 in ("scr2", "scr3"):
                idx_812 = s812.find_label(lbl_812)
                if idx_812 != -1 and idx_812 + 1 < len(s812.lines):
                    s812.lines[idx_812 + 1 : idx_812 + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["ActorDelete", 6]),
                        Line("command", ["ActorDelete", 9]),
                        Line("command", ["WorkSetConst", 16588, 3]),
                        Line("command", ["WorkSetConst", 16590, 1]),
                        Line("command", ["FlagReset", 784]),
                        Line("command", ["FlagSet", 781]),
                        Line("command", ["FlagSet", 782]),
                        Line("command", ["FlagSet", 960]),
                        Line("command", ["FlagSet", 776]),
                        Line("command", ["FlagSet", 2482]),
                        Line("command", ["FlagSet", 780]),
                        Line("command", ["FlagSet", 778]),
                        Line("command", ["FlagSet", 779]),
                        Line("command", ["HollowRivalSetValue", 3, 7]),
                        Line("command", ["HollowRivalSetValue", 0, 6]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_812 = True
            if changed_812:
                narc_056.files[812] = bytes(assemble(s812))
                modified_056 = True
        except Exception:
            pass

        # Opelucid City (z120 s240, Drayden's House z123 s246, Opelucid Gym z121 s242):
        try:
            s240 = disassemble(narc_056.files[240])
            changed_240 = False
            idx7_240 = s240.find_label("scr7")
            if idx7_240 != -1 and idx7_240 + 1 < len(s240.lines):
                s240.lines[idx7_240 + 1 : idx7_240 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 11]),
                    Line("command", ["WorkSetConst", 16597, 1]),
                    Line("command", ["FlagSet", 793]),
                    Line("command", ["FlagSet", 2481]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_240 = True
            for walk_lbl in ("scr8", "scr9", "scr10"):
                idx_w = s240.find_label(walk_lbl)
                if idx_w != -1 and idx_w + 1 < len(s240.lines):
                    s240.lines[idx_w + 1 : idx_w + 1] = [
                        Line("command", ["ActorPauseAll"]),
                        Line("command", ["ActorDelete", 0]),
                        Line("command", ["FlagSet", 799]),
                        Line("command", ["WorkSetConst", 16598, 4]),
                        Line("command", ["WorkSetConst", 16601, 1]),
                        Line("command", ["FlagReset", 800]),
                        Line("command", ["FlagSet", 794]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                    changed_240 = True
            idx30_240 = s240.find_label("scr30")
            if idx30_240 != -1 and idx30_240 + 1 < len(s240.lines):
                s240.lines[idx30_240 + 1 : idx30_240 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 1]),
                    Line("command", ["ActorDelete", 19]),
                    Line("command", ["WorkSetConst", 16599, 2]),
                    Line("command", ["FlagSet", 795]),
                    Line("command", ["FlagSet", 1034]),
                    Line("command", ["FlagSet", 2546]),
                    Line("command", ["FlagReset", 2553]),
                    Line("command", ["HollowRivalSetValue", 1, 25]),
                    Line("command", ["FadeFromBlack"]),
                    Line("command", ["Xtransciever7 (0x1A7)"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_240 = True
            if changed_240:
                narc_056.files[240] = bytes(assemble(s240))
                modified_056 = True

            s246 = disassemble(narc_056.files[246])
            idx2_246 = s246.find_label("scr2")
            if idx2_246 != -1:
                changed_246 = False
                e2_246 = len(s246.lines)
                for k in range(idx2_246 + 1, len(s246.lines)):
                    if s246.lines[k].type == "label" and str(s246.lines[k].parts[0]).startswith(("scr", "sub", "act")):
                        e2_246 = k
                        break
                p_m0_246 = next((i for i in range(idx2_246, e2_246) if s246.lines[i].type == "command" and s246.lines[i].parts == ["MsgActorEx", 1024, 0, 0, 0, 0]), -1)
                p_boom = next((i for i in range(idx2_246, e2_246) if s246.lines[i].type == "command" and s246.lines[i].parts == ["MsgScream", 7, 2]), -1)
                if p_m0_246 != -1 and p_boom != -1 and p_m0_246 < p_boom:
                    del s246.lines[p_m0_246:p_boom]
                    e2_246 -= (p_boom - p_m0_246)
                    changed_246 = True
                # Skip s240 scr20 (floating Drayden textbox + 3D freeze demo + MapChangeCore black screen)
                # and s240 scr30 by applying the Frozen Opelucid state directly before s246's FastWarp
                p_rsv21 = next(
                    (i for i in range(idx2_246, e2_246) if s246.lines[i].type == "command" and s246.lines[i].parts == ["RTReserveScript", 21]),
                    -1,
                )
                if p_rsv21 != -1:
                    s246.lines[p_rsv21 : p_rsv21 + 1] = [
                        Line("command", ["FlagSet", 444]),
                        Line("command", ["FlagReset", 796]),
                        Line("command", ["FlagSet", 795]),
                        Line("command", ["FlagSet", 993]),
                        Line("command", ["FlagSet", 1009]),
                        Line("command", ["FlagReset", 1010]),
                        Line("command", ["FlagSet", 1034]),
                        Line("command", ["FlagSet", 2546]),
                        Line("command", ["FlagReset", 2553]),
                        Line("command", ["WorkSetConst", 16599, 2]),
                        Line("command", ["HollowRivalSetValue", 1, 25]),
                        Line("command", ["MapReplaceSetEvent", 0, 1, 1]),
                    ]
                    changed_246 = True
                if changed_246:
                    narc_056.files[246] = bytes(assemble(s246))
                    modified_056 = True

            # Opelucid Gym (z121, s242): warp straight outside Gym door (z120, 405, 145) after defeating Drayden
            s242 = disassemble(narc_056.files[242])
            p_hr24 = next((i for i, l in enumerate(s242.lines) if l.type == "command" and l.parts == ["HollowRivalSetValue", 1, 24]), -1)
            if p_hr24 != -1:
                s242.lines[p_hr24 + 1 : p_hr24 + 1] = [
                    Line("command", ["PlaySound", 1369]),
                    Line("command", ["WaitSound"]),
                    Line("command", ["Warp", 120, 405, 145, 1]),
                ]
                narc_056.files[242] = bytes(assemble(s242))
                modified_056 = True
        except Exception:
            pass

        # Humilau City (z465, s930): skip Hugh arrival (scr2), Marlon water jump (scr8),
        # and Post-Gym Hugh & Marlon chat (scr3) - all have no checks
        try:
            s930 = disassemble(narc_056.files[930])
            changed_930 = False
            idx2_930 = s930.find_label("scr2")
            if idx2_930 != -1 and idx2_930 + 1 < len(s930.lines):
                s930.lines[idx2_930 + 1 : idx2_930 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["WorkSetConst", 16606, 2]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_930 = True
            idx8_930 = s930.find_label("scr8")
            if idx8_930 != -1 and idx8_930 + 1 < len(s930.lines):
                s930.lines[idx8_930 + 1 : idx8_930 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 251]),
                    Line("command", ["WorkSetConst", 16671, 1]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_930 = True
            idx3_930 = s930.find_label("scr3")
            if idx3_930 != -1 and idx3_930 + 1 < len(s930.lines):
                s930.lines[idx3_930 + 1 : idx3_930 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 1]),
                    Line("command", ["ActorDelete", 0]),
                    Line("command", ["WorkSetConst", 16607, 2]),
                    Line("command", ["FlagSet", 804]),
                    Line("command", ["FlagSet", 805]),
                    Line("command", ["HollowRivalSetValue", 1, 28]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                changed_930 = True
            if changed_930:
                narc_056.files[930] = bytes(assemble(s930))
                modified_056 = True
        except Exception:
            pass

        # Pre-apply walk-on cutscene skip states on tt=2 (ON_TRANSITION, before actors spawn / fade-in)
        # so stepping onto skipped cutscene squares never causes a split-second freeze or actor pop-out
        try:
            _fs_init_hooks: list[tuple[int, list[Any]]] = [
                # Route 19 (s874): skip catching tutorial & Alder ledge jump
                (874, [
                    Line("command", ["StackPush", 16545]),
                    Line("command", ["StackPushConst", 8]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i874_a"]),
                    Line("command", ["WorkSetConst", 16545, 8]),
                    Line("label", ["lbl_fs_i874_a"]),
                    Line("command", ["StackPush", 16547]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i874_b"]),
                    Line("command", ["WorkSetConst", 16547, 2]),
                    Line("command", ["FlagSet", 738]),
                    Line("label", ["lbl_fs_i874_b"]),
                ]),
                # Floccesy Town (s878): skip Alder arrival (scr2) & house/Town Map intro (scr3)
                (878, [
                    Line("command", ["StackPush", 16549]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i878_done"]),
                    Line("command", ["WorkSetConst", 16549, 2]),
                    Line("label", ["lbl_fs_i878_done"]),
                ]),
                # Virbank City (s896): skip Harbour standoff (scr9) & Pop Roxie reconciliation (scr22)
                (896, [
                    Line("command", ["WorkCmpConst", 16556, 4]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i896_a"]),
                    Line("command", ["WorkSetConst", 16556, 5]),
                    Line("label", ["lbl_fs_i896_a"]),
                    Line("command", ["WorkCmpConst", 16556, 7]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i896_b"]),
                    Line("command", ["FlagSet", 726]),
                    Line("command", ["FlagReset", 763]),
                    Line("command", ["WorkSetConst", 16556, 8]),
                    Line("command", ["FlagReset", 722]),
                    Line("command", ["FlagReset", 723]),
                    Line("label", ["lbl_fs_i896_b"]),
                ]),
                # Castelia Sewer Pier (s80): skip Iris post-sewer exit (scr5/scr6)
                (80, [
                    Line("command", ["WorkCmpConst", 16562, 3]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i80_done"]),
                    Line("command", ["WorkSetConst", 16562, 4]),
                    Line("command", ["FlagSet", 752]),
                    Line("label", ["lbl_fs_i80_done"]),
                ]),
                # Driftveil City (s192): skip Hugh bridge/entrance cutscene (scr10)
                (192, [
                    Line("command", ["WorkCmpConst", 16579, 0]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i192_done"]),
                    Line("command", ["FlagSet", 716]),
                    Line("command", ["FlagSet", 707]),
                    Line("command", ["WorkSetConst", 16579, 1]),
                    Line("command", ["HollowRivalSetValue", 1, 9]),
                    Line("label", ["lbl_fs_i192_done"]),
                ]),
                # Route 6 (s662): skip Cobalion jump intro (scr4)
                (662, [
                    Line("command", ["StackPush", 16586]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i662_done"]),
                    Line("command", ["FlagSet", 773]),
                    Line("command", ["FlagSet", 774]),
                    Line("command", ["WorkSetConst", 16586, 2]),
                    Line("label", ["lbl_fs_i662_done"]),
                ]),
                # Chargestone Cave 1F (s390): skip N flashback (scr3)
                (390, [
                    Line("command", ["WorkCmpConst", 16595, 0]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i390_done"]),
                    Line("command", ["FlagSet", 789]),
                    Line("command", ["WorkSetConst", 16595, 1]),
                    Line("label", ["lbl_fs_i390_done"]),
                ]),
                # Driftveil City (s192): skip post-Gym Hugh & Clay outside cutscene (scr13)
                (192, [
                    Line("command", ["WorkCmpConst", 16579, 4]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i192_done"]),
                    Line("command", ["WorkSetConst", 16579, 5]),
                    Line("command", ["FlagSet", 716]),
                    Line("command", ["FlagSet", 717]),
                    Line("command", ["FlagSet", 708]),
                    Line("command", ["FlagSet", 1001]),
                    Line("command", ["WorkSetConst", 16581, 1]),
                    Line("command", ["HollowRivalSetValue", 1, 12]),
                    Line("label", ["lbl_fs_i192_done"]),
                ]),
                # Lentimas Town (s916): pre-hide Juniper (776) & Bianca (777) unconditionally before actors spawn
                (916, [
                    Line("command", ["FlagSet", 776]),
                    Line("command", ["FlagSet", 777]),
                    Line("command", ["StackPush", 16587]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i916_done"]),
                    Line("command", ["WorkSetConst", 16587, 2]),
                    Line("command", ["WorkSetConst", 16672, 1]),
                    Line("command", ["FlagReset", 959]),
                    Line("label", ["lbl_fs_i916_done"]),
                ]),
                # Lacunosa Town (s812): skip Juniper/Bianca/Old Lady Kyurem legend (scr2/scr3) while keeping Zinzolin+Grunt battle
                (812, [
                    Line("command", ["StackPush", 16588]),
                    Line("command", ["StackPushConst", 3]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i812_done"]),
                    Line("command", ["WorkSetConst", 16588, 3]),
                    Line("command", ["WorkSetConst", 16590, 1]),
                    Line("command", ["FlagReset", 784]),
                    Line("command", ["FlagSet", 781]),
                    Line("command", ["FlagSet", 782]),
                    Line("command", ["FlagSet", 960]),
                    Line("command", ["FlagSet", 776]),
                    Line("command", ["FlagSet", 780]),
                    Line("command", ["FlagSet", 778]),
                    Line("command", ["FlagSet", 779]),
                    Line("command", ["HollowRivalSetValue", 3, 7]),
                    Line("command", ["HollowRivalSetValue", 0, 6]),
                    Line("label", ["lbl_fs_i812_done"]),
                ]),
                # Opelucid City (s240): skip Iris intro (scr7), Drayden walk (scr8..10), Frozen intro (scr30)
                (240, [
                    Line("command", ["WorkCmpConst", 16597, 0]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i240_a"]),
                    Line("command", ["WorkSetConst", 16597, 1]),
                    Line("command", ["FlagSet", 793]),
                    Line("label", ["lbl_fs_i240_a"]),
                    Line("command", ["WorkCmpConst", 16598, 1]),
                    Line("command", ["VMJumpIf", 0, "lbl_fs_i240_b"]),
                    Line("command", ["WorkCmpConst", 16598, 4]),
                    Line("command", ["VMJumpIf", 4, "lbl_fs_i240_b"]),
                    Line("command", ["FlagSet", 799]),
                    Line("command", ["WorkSetConst", 16598, 4]),
                    Line("command", ["WorkSetConst", 16601, 1]),
                    Line("command", ["FlagReset", 800]),
                    Line("command", ["FlagSet", 794]),
                    Line("label", ["lbl_fs_i240_b"]),
                    Line("command", ["WorkCmpConst", 16599, 1]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i240_c"]),
                    Line("command", ["WorkSetConst", 16599, 2]),
                    Line("command", ["FlagSet", 795]),
                    Line("command", ["FlagSet", 1034]),
                    Line("command", ["FlagSet", 2546]),
                    Line("command", ["FlagReset", 2553]),
                    Line("command", ["HollowRivalSetValue", 1, 25]),
                    Line("label", ["lbl_fs_i240_c"]),
                ]),
                # Humilau City (s930): skip Hugh arrival (scr2), Marlon jump (scr8), post-Gym chat (scr3)
                (930, [
                    Line("command", ["StackPush", 16606]),
                    Line("command", ["StackPushConst", 2]),
                    Line("command", ["StackCmp", 0]),
                    Line("command", ["VMJumpIf", 255, "lbl_fs_i930_a"]),
                    Line("command", ["WorkSetConst", 16606, 2]),
                    Line("label", ["lbl_fs_i930_a"]),
                    Line("command", ["WorkCmpConst", 16671, 0]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i930_b"]),
                    Line("command", ["WorkSetConst", 16671, 1]),
                    Line("label", ["lbl_fs_i930_b"]),
                    Line("command", ["WorkCmpConst", 16607, 1]),
                    Line("command", ["VMJumpIf", 5, "lbl_fs_i930_c"]),
                    Line("command", ["WorkSetConst", 16607, 2]),
                    Line("command", ["FlagSet", 804]),
                    Line("command", ["FlagSet", 805]),
                    Line("command", ["HollowRivalSetValue", 1, 28]),
                    Line("label", ["lbl_fs_i930_c"]),
                ]),
            ]
            for _fs_sid, _fs_cmds in _fs_init_hooks:
                _m056, _m126 = _add_transition_skip(
                    narc_056,
                    _fs_sid,
                    _fs_cmds,
                    narc_126=narc_126,
                    ent_ids=scr_to_ents.get(_fs_sid),
                )
                if _m056:
                    modified_056 = True
                if _m126:
                    modified_126 = True
        except Exception:
            pass

        # Dragonspiral Tower Top (s426): replace Reshiram/Zekrom 3D demos (Call3DDemo 8/9) with a clean fade
        try:
            s426 = disassemble(narc_056.files[426])
            changed_426 = False
            i426 = 0
            while i426 + 2 < len(s426.lines):
                if (
                    s426.lines[i426].type == "command" and s426.lines[i426].parts == ["FieldClose"]
                    and s426.lines[i426 + 1].type == "command"
                    and s426.lines[i426 + 1].parts[0] == "Call3DDemo"
                    and s426.lines[i426 + 1].parts[1] in (8, 9)
                    and s426.lines[i426 + 2].type == "command" and s426.lines[i426 + 2].parts == ["FieldOpen"]
                ):
                    s426.lines[i426 : i426 + 3] = [
                        Line("command", ["FadeScreen", 3, 0, 16, 4]),
                        Line("command", ["ActorCmdWait"]),
                    ]
                    changed_426 = True
                    i426 += 2
                    continue
                i426 += 1
            if changed_426:
                p_add0 = next((k for k, l in enumerate(s426.lines) if l.type == "command" and l.parts == ["ActorAdd", 0]), -1)
                if p_add0 != -1:
                    s426.lines[p_add0 + 1 : p_add0 + 1] = [
                        Line("command", ["FadeScreen", 3, 16, 0, 4]),
                        Line("command", ["ActorCmdWait"]),
                        Line("command", ["ResetScreen"]),
                    ]
                narc_056.files[426] = bytes(assemble(s426))
                modified_056 = True
        except Exception:
            pass

        # Victory Road (z573, s1146): trim N's long monologue (Msg 1..5) before HM05 Waterfall check (flag 2374)
        # while keeping Msg 0 ("You came..."), Msg 7 ("Here Take this!"), Waterfall check, and Msg 8/9 farewell
        try:
            s1146 = disassemble(narc_056.files[1146])
            p_m0_1146 = next((i for i, l in enumerate(s1146.lines) if l.type == "command" and l.parts == ["MsgActorEx", 1024, 0, 0, 0, 0]), -1)
            p_m7_1146 = next((i for i in range(p_m0_1146 + 1, len(s1146.lines)) if s1146.lines[i].type == "command" and s1146.lines[i].parts == ["MsgActorEx", 1024, 7, 0, 0, 0]), -1) if p_m0_1146 != -1 else -1
            if p_m0_1146 != -1 and p_m7_1146 != -1:
                p_after_m0 = p_m0_1146 + 2 if (p_m0_1146 + 1 < p_m7_1146 and s1146.lines[p_m0_1146 + 1].parts == ["MsgWinCloseAll"]) else p_m0_1146 + 1
                if p_after_m0 < p_m7_1146:
                    del s1146.lines[p_after_m0:p_m7_1146]
                    narc_056.files[1146] = bytes(assemble(s1146))
                    modified_056 = True
        except Exception:
            pass

        # Opelucid Gym (ov99): double dragon statue movement speed (2 animation ticks per VBlank)
        # by hooking fn_5d8 prologue (0x05dc) to init r6=2 and State 1 yield (0x063a) to loop once
        try:
            import struct as _struct
            ov_table = rom.loadArm9Overlays()
            if 99 in ov_table:
                ov99 = ov_table[99]
                d99 = bytearray(ov99.data)
                if len(d99) == 0x1820 and d99[0x05DC:0x05E0] == b"\x00\x90\x28\x68" and d99[0x063A:0x063E] == b"\x00\x20\xf8\xbd":
                    def _thumb_bl(src_off: int, dst_off: int) -> bytes:
                        rel = dst_off - (src_off + 4)
                        hi = 0xF000 | ((rel >> 12) & 0x7FF)
                        lo = 0xF800 | ((rel >> 1) & 0x7FF)
                        return _struct.pack("<HH", hi, lo)

                    stub_off = len(d99)  # 0x1820
                    # Stub 1 at 0x1820: str r0, [sp]; ldr r0, [r5]; movs r6, #2; bx lr (8 bytes)
                    stub1 = b"\x00\x90\x28\x68\x02\x26\x70\x47"
                    # Stub 2 at 0x1828: subs r6, #1; bne +2 (0x1830); movs r0, #0; pop {r3..r7, pc}; bl 0x0606 (12 bytes)
                    stub2 = b"\x01\x3e\x01\xd1\x00\x20\xf8\xbd" + _thumb_bl(stub_off + 16, 0x0606)
                    d99[0x05DC:0x05E0] = _thumb_bl(0x05DC, stub_off)
                    d99[0x063A:0x063E] = _thumb_bl(0x063A, stub_off + 8)
                    # Also double 3D dragon BCA animation playback speed (+0x1000 -> +0x2000, -0x1000 -> -0x2000)
                    # so the dragon models stay in sync with the 2x collision/platform tick loop
                    if d99[0x075E:0x0760] == b"\x12\x03":
                        d99[0x075E:0x0760] = b"\x52\x03"  # lsls r2, r2, #0xd (+0x2000)
                    if d99[0x0868:0x086A] == b"\x12\x03":
                        d99[0x0868:0x086A] = b"\x52\x03"  # lsls r2, r2, #0xd (+0x2000)
                    if d99[0x0988:0x098C] == b"\x00\xf0\xff\xff":
                        d99[0x0988:0x098C] = b"\x00\xe0\xff\xff"  # 0x2000
                    d99.extend(stub1 + stub2 + b"\x00" * 12)  # pad to 0x20 alignment (0x1840)
                    ov99.data = bytes(d99)
                    ov99.ramSize = len(d99)
                    rom.files[ov99.fileID] = ov99.save(compress=ov99.compressed)
                    rom.arm9OverlayTable = saveOverlayTable(ov_table)
        except Exception:
            pass

    if skip_pokestar:
        # Virbank Gym (s1004): skip Pokéstar Studios forced detour and spawn Harbour Plasma Grunts
        # var 16556 = 5 skips scr9 standoff when faster_story is on; var 16556 = 4 plays scr9 when faster_story is off
        try:
            s1004 = disassemble(narc_056.files[1004])
            for i, l in enumerate(s1004.lines):
                if (
                    l.type == "command"
                    and l.parts == ["WorkSetConst", 16557, 1]
                    and i + 3 < len(s1004.lines)
                    and s1004.lines[i + 1].parts == ["WorkSetConst", 16650, 1]
                    and s1004.lines[i + 2].parts == ["WorkSetConst", 16556, 3]
                ):
                    s1004.lines[i : i + 3] = [
                        Line("command", ["WorkSetConst", 16557, 2]),
                        Line("command", ["WorkSetConst", 16650, 3]),
                        Line("command", ["WorkSetConst", 16556, 5 if faster else 4]),
                        Line("command", ["FlagSet", 720]),
                        Line("command", ["FlagSet", 721]),
                        Line("command", ["FlagSet", 2440]),
                        Line("command", ["FlagReset", 724]),
                    ]
                    narc_056.files[1004] = bytes(assemble(s1004))
                    modified_056 = True
                    break
        except Exception:
            pass

    if skip_pwt:
        try:
            # PWT outside (s382 scr4 = tt=2 on-load): advance directly to post-scr1 state (16582=3, 16624=1)
            # so scr1 never fires out-of-frame on map load, Colress waits outside PWT, and Frigate is docked
            s382 = disassemble(narc_056.files[382])
            scr4_382 = s382.find_label("scr4")
            if scr4_382 != -1 and s382.find_label("lbl_pwt_skip_done") == -1:
                s382.lines[scr4_382 + 1 : scr4_382 + 1] = [
                    Line("command", ["WorkCmpConst", 16582, 3]),
                    Line("command", ["VMJumpIf", 4, "lbl_pwt_skip_done"]),
                    Line("command", ["MapReplaceSetEvent", 4, 1, 1]),
                    Line("command", ["MapReplaceSetEvent", 3, 0, 0]),
                    Line("command", ["FlagSet", 711]),
                    Line("command", ["FlagSet", 712]),
                    Line("command", ["FlagSet", 713]),
                    Line("command", ["FlagReset", 710]),
                    Line("command", ["FlagSet", 894]),
                    Line("command", ["FlagSet", 893]),
                    Line("command", ["FlagSet", 892]),
                    Line("command", ["FlagSet", 891]),
                    Line("command", ["FlagSet", 890]),
                    Line("command", ["FlagReset", 830]),
                    Line("command", ["FlagReset", 831]),
                    Line("command", ["FlagReset", 829]),
                    Line("command", ["WorkSetConst", 16582, 3]),
                    Line("command", ["WorkSetConst", 16452, 0]),
                    Line("command", ["WorkSetConst", 16624, 1]),
                    Line("command", ["FlagReset", 2441]),
                    Line("command", ["FlagReset", 1001]),
                    Line("command", ["HollowRivalSetValue", 1, 15]),
                    Line("command", ["HollowRivalSetValue", 2, 3]),
                    Line("command", ["WorkSetConst", 16693, 2]),
                    Line("label", ["lbl_pwt_skip_done"]),
                ]
                narc_056.files[382] = bytes(assemble(s382))
                modified_056 = True

            s384 = disassemble(narc_056.files[384])
            scr7_384 = s384.find_label("scr7")
            if scr7_384 != -1:
                s384.lines[scr7_384 + 1 : scr7_384 + 1] = [
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["ActorDelete", 13]),
                    Line("command", ["ActorDelete", 14]),
                    Line("command", ["MapReplaceSetEvent", 4, 1, 1]),
                    Line("command", ["MapReplaceSetEvent", 3, 0, 0]),
                    Line("command", ["FlagSet", 711]),
                    Line("command", ["FlagSet", 712]),
                    Line("command", ["FlagSet", 713]),
                    Line("command", ["FlagReset", 710]),
                    Line("command", ["FlagSet", 894]),
                    Line("command", ["FlagSet", 893]),
                    Line("command", ["FlagSet", 892]),
                    Line("command", ["FlagSet", 891]),
                    Line("command", ["FlagSet", 890]),
                    Line("command", ["FlagReset", 830]),
                    Line("command", ["FlagReset", 831]),
                    Line("command", ["FlagReset", 829]),
                    Line("command", ["WorkSetConst", 16582, 3]),
                    Line("command", ["WorkSetConst", 16452, 0]),
                    Line("command", ["WorkSetConst", 16624, 1]),
                    Line("command", ["FlagReset", 2441]),
                    Line("command", ["FlagReset", 1001]),
                    Line("command", ["HollowRivalSetValue", 1, 15]),
                    Line("command", ["HollowRivalSetValue", 2, 3]),
                    Line("command", ["WorkSetConst", 16693, 2]),
                    Line("command", ["ActorAdd", 17]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                narc_056.files[384] = bytes(assemble(s384))
                modified_056 = True
        except Exception:
            pass

    if skip_join and narc_126 is not None:
        try:
            s124 = disassemble(narc_056.files[124])
            new_124 = [
                l for l in s124.lines
                if not (l.type == "command" and l.parts == ["FlagSet", 242])
            ]
            if len(new_124) != len(s124.lines):
                s124.lines = new_124
                narc_056.files[124] = bytes(assemble(s124))
                modified_056 = True
        except Exception:
            pass

        if len(narc_126.files) > 66:
            d66 = bytearray(narc_126.files[66])
            if len(d66) >= 0x4BC:
                dest_zone = 551 if is_white2 else 326
                d66[0x4B8:0x4BC] = dest_zone.to_bytes(2, "little") + (6).to_bytes(2, "little")
                narc_126.files[66] = bytes(d66)
                modified_126 = True

        for ev_id in (482, 497):
            if len(narc_126.files) > ev_id:
                d_gate = bytearray(narc_126.files[ev_id])
                if len(d_gate) >= 8:
                    furn_c, npc_c, warp_c = d_gate[4], d_gate[5], d_gate[6]
                    warp_off = 8 + furn_c * 0x14 + npc_c * 0x24 + 6 * 0x14
                    if warp_c > 6 and warp_off + 4 <= len(d_gate):
                        d_gate[warp_off : warp_off + 4] = (62).to_bytes(2, "little") + (0).to_bytes(2, "little")
                        narc_126.files[ev_id] = bytes(d_gate)
                        modified_126 = True

    if faster:
        # Fast Pokémon Center healing (s1231 scr0): talk to Nurse Joy -> "I'll heal your Pokémon for you!",
        # instant heal + heal fanfare (no Yes/No, no ball-placing animation), then "We hope to see you again!"
        try:
            from .text import decode as _dec_txt, encode as _enc_txt
            n03_pc = _get_n03()
            t512 = _dec_txt(n03_pc.files[512])
            if len(t512[0]) > 6:
                t512[0][6].line = "I'll heal your Pokémon for you!"
                n03_pc.files[512] = _enc_txt(t512)
                modified_003 = True
        except Exception:
            pass
        try:
            s1231 = disassemble(narc_056.files[1231])
            s0_i = next((i for i, l in enumerate(s1231.lines) if l.type == "label" and l.parts == ["scr0"]), -1)
            s0_end = -1
            if s0_i >= 0:
                for i in range(s0_i + 1, len(s1231.lines)):
                    if s1231.lines[i].type == "command" and s1231.lines[i].parts == ["VMHalt"]:
                        s0_end = i
                        break
            if s0_i >= 0 and s0_end > s0_i:
                s1231.lines[s0_i : s0_end + 1] = [
                    Line("label", ["scr0"]),
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["ActorSetEyeToEye"]),
                    Line("command", ["StackPush", 16504]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl_fast_pc_heal"]),
                    Line("command", ["WorkSetConst", 16504, 2]),
                    Line("label", ["lbl_fast_pc_heal"]),
                    Line("command", ["MsgActor", 1024, 6, 0, 0]),
                    Line("command", ["HealPokèmon"]),
                    Line("command", ["RecordAdd", 11, 1]),
                    Line("command", ["PlayFanfare", 1300]),
                    Line("command", ["WaitFanfare"]),
                    Line("command", ["MsgActor", 1024, 8, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgActorClose"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ]
                narc_056.files[1231] = bytes(assemble(s1231))
                modified_056 = True
        except Exception:
            pass

    if modified_056:
        rom.setFileByName("a/0/5/6", narc_056.save())
    if modified_126 and narc_126 is not None:
        rom.setFileByName("a/1/2/6", narc_126.save())
    if modified_003 and narc_003_cache is not None:
        rom.setFileByName("a/0/0/3", narc_003_cache.save())

    if skip_cinematics:
        ov_table = rom.loadArm9Overlays()
        table_modified = False

        if 35 in ov_table:
            try:
                ov35 = ov_table[35]
                ov35_data = bytearray(ov35.data)
                if len(ov35_data) > 6:
                    ov35_data[6] = 0x0A
                    ov35.data = bytes(ov35_data)
                    rom.files[ov35.fileID] = ov35.save(compress=ov35.compressed)
                    table_modified = True
            except Exception:
                pass

        if table_modified:
            rom.arm9OverlayTable = saveOverlayTable(ov_table)
