from __future__ import annotations

import struct
from typing import TYPE_CHECKING, Any

try:
    from ..nds_compat import NARC, codeCompression, saveOverlayTable
except (ImportError, ValueError):
    try:
        from worlds.pokemon_b2w2.nds_compat import NARC, codeCompression, saveOverlayTable
    except (ImportError, ValueError):
        from nds_compat import NARC, codeCompression, saveOverlayTable

try:
    from .script_editing import disassemble, assemble, Line
    from .text import decode, encode, Entry
except (ImportError, ValueError):
    from patch.script_editing import disassemble, assemble, Line
    from patch.text import decode, encode, Entry

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom


def replace_between(s, start_lbl: str, end_lbl: str, new_lines: list[Line]) -> None:
    i_start = s.find_label(start_lbl)
    i_end = s.find_label(end_lbl) if end_lbl else len(s.lines)
    if i_start != -1 and i_end != -1:
        s.lines[i_start:i_end] = new_lines


def replace_scr_block(s, scr_name: str, new_lines: list[Line]) -> None:
    idx = s.find_label(scr_name)
    if idx == -1:
        return
    next_idx = -1
    for i in range(idx + 1, len(s.lines)):
        if s.lines[i].type == "label" and not s.lines[i].parts[0].startswith("lbl"):
            next_idx = i
            break
    if next_idx == -1:
        next_idx = len(s.lines)
    s.lines[idx:next_idx] = new_lines


def apply_living_room_starter(rom: "NintendoDSRom", options: dict) -> None:
    a003_data = rom.getFileByName("a/0/0/3")
    if a003_data is not None:
        a003 = NARC(a003_data)
        entries = decode(a003.files[173])
        rival = (str(options.get("rival_name", "Hugh")).strip() or "Hugh")[:7]
        if entries:
            while len(entries[0]) < 77:
                entries[0].append(Entry("", key=None))
            entries[0][55].line = "Mom: [c_100_#1_0]![NextLine]Come over here for a second!"
            entries[0][56].line = "Bianca: Hi, [c_100_#1_0]![NextLine]It's so wonderful to meet you![End][NextLine]I have a present for you[NextLine]from Professor Juniper!"
            entries[0][57].line = "Bianca: Go on, open the case[NextLine]and choose your partner Pokémon!"
            entries[0][58].line = "[c_100_#1_0] received[NextLine]the [c_101_#1_1]!"
            entries[0][59].line = "Would you like to give a nickname[NextLine]to your partner [c_101_#1_1]?"
            entries[0][60].line = "Bianca: That is such a great name![NextLine]It suits your partner perfectly!"
            entries[0][61].line = "Bianca: Gotcha! Keeping the[NextLine]original name is cool too!"
            entries[0][62].line = "Bianca: Now you've got your Pokémon,[NextLine]so I'll give you this, too--a Pokédex!"
            entries[0][63].line = "[c_100_#1_0] received[NextLine]the [c_ff00_#1_2]Pokédex[c_ff00_#1_0]!"
            entries[0][64].line = "Bianca: That Pokédex will record[NextLine]all the Pokémon you meet in Unova!"
            entries[0][65].line = f"{rival}: Alright, [c_100_#1_0]![NextLine]We both have Pokémon now![End][NextLine]There's only one thing to do![NextLine]Let's see what you're made of!"
            entries[0][66].line = "Bianca: Wait, don't battle in here![NextLine]At least take it outside first!"
            entries[0][67].line = f"{rival}: Tch... You're pretty good,[NextLine][c_100_#1_0]! Don't you dare fall behind!"
            entries[0][68].line = f"Mom: Wait a moment, [c_100_#1_0]![NextLine]{rival} dashed out of here so fast...[End][NextLine]I couldn't give him his Town Map![NextLine]Take two, and give one to him later!"
            entries[0][69].line = "[c_100_#1_0] received[NextLine]the [c_ff00_#1_2]Town Map[c_ff00_#1_0]!"
            entries[0][70].line = "Mom: And take these Running Shoes[NextLine]for your adventure, too!"
            entries[0][71].line = "[c_100_#1_0] received a pair of[NextLine][c_ff00_#1_2]Running Shoes[c_ff00_#1_0]!"
            entries[0][72].line = "Mom: Hold the B Button to run fast![NextLine]Put them on and race around![End][NextLine]And remember, you can always come[NextLine]home to rest your Pokémon!"
            entries[0][73].line = "Bianca: Oh, and before I head out![NextLine]Professor Juniper sent these too!"
            entries[0][74].line = "Bianca: Have fun on your journey[NextLine]with your partner Pokémon!"
            entries[0][75].line = "Mom: Welcome home, [c_100_#1_0]![NextLine]Let me rest your Pokémon!"
            entries[0][76].line = (
                "Mom: One more thing--the dev[NextLine]wanted me to tell you this:[End][NextLine]"
                "“Press START to open the APtransceiver,[NextLine]which contains useful features!\""
            )
            a003.files[173] = encode(entries)
            rom.setFileByName("a/0/0/3", a003.save())

    # Add Bianca and Hugh NPCs to player's house
    a126_data = rom.getFileByName("a/1/2/6")
    if a126_data is not None:
        a126 = NARC(a126_data)
        f167 = bytearray(a126.files[167])
        n_20 = f167[4]
        base = 8 + 20 * n_20

        # NPC 0 (Mom): sprite=251, flag=0 (always spawn), script=4 (scr3), dir=3 (east), x=4, y=4
        f167[base + 0 : base + 2] = (0).to_bytes(2, "little")
        f167[base + 2 : base + 4] = (251).to_bytes(2, "little")
        f167[base + 8 : base + 10] = (0).to_bytes(2, "little")
        f167[base + 10 : base + 12] = (4).to_bytes(2, "little")
        f167[base + 12 : base + 14] = (3).to_bytes(2, "little")
        f167[base + 28 : base + 30] = (4).to_bytes(2, "little")
        f167[base + 30 : base + 32] = (4).to_bytes(2, "little")

        # NPC 1 (Bianca): sprite=249 (green hat), flag=2401 (despawn after starter event), script=3 (scr2), dir=1
        b1 = base + 36
        f167[b1 + 0 : b1 + 2] = (1).to_bytes(2, "little")
        f167[b1 + 2 : b1 + 4] = (249).to_bytes(2, "little")
        f167[b1 + 8 : b1 + 10] = (2401).to_bytes(2, "little")
        f167[b1 + 10 : b1 + 12] = (3).to_bytes(2, "little")
        f167[b1 + 12 : b1 + 14] = (1).to_bytes(2, "little")
        f167[b1 + 28 : b1 + 30] = (5).to_bytes(2, "little")
        f167[b1 + 30 : b1 + 32] = (3).to_bytes(2, "little")

        # NPC 2 (Hugh): sprite=291 (canonical Hugh sprite), flag=2401 (despawn after starter event), script=5 (scr4)
        b2 = base + 72
        f167[b2 + 0 : b2 + 2] = (2).to_bytes(2, "little")
        f167[b2 + 2 : b2 + 4] = (291).to_bytes(2, "little")
        f167[b2 + 8 : b2 + 10] = (2401).to_bytes(2, "little")
        f167[b2 + 10 : b2 + 12] = (5).to_bytes(2, "little")
        f167[b2 + 12 : b2 + 14] = (2).to_bytes(2, "little")
        f167[b2 + 28 : b2 + 30] = (6).to_bytes(2, "little")
        f167[b2 + 30 : b2 + 32] = (4).to_bytes(2, "little")

        # Configure coordinate trigger 0 at bedroom doorway (x=10, y=8):
        p_trig = base + 36 * f167[5] + 20 * f167[6]

        # Trigger 0: doorway tile (10, 8) -> script_id = 3 (scr2) when var 16544 == 0
        tb0 = p_trig
        f167[tb0 + 0 : tb0 + 2] = (3).to_bytes(2, "little")
        f167[tb0 + 2 : tb0 + 4] = (0).to_bytes(2, "little")
        f167[tb0 + 4 : tb0 + 6] = (16544).to_bytes(2, "little")
        f167[tb0 + 6 : tb0 + 8] = (0).to_bytes(2, "little")
        f167[tb0 + 8 : tb0 + 10] = (0).to_bytes(2, "little")
        f167[tb0 + 10 : tb0 + 12] = (10).to_bytes(2, "little")
        f167[tb0 + 12 : tb0 + 14] = (8).to_bytes(2, "little")
        f167[tb0 + 14 : tb0 + 16] = (1).to_bytes(2, "little")
        f167[tb0 + 16 : tb0 + 18] = (1).to_bytes(2, "little")
        f167[tb0 + 18 : tb0 + 20] = (0).to_bytes(2, "little")
        f167[tb0 + 20 : tb0 + 22] = (0).to_bytes(2, "little")

        a126.files[167] = bytes(f167)
        rom.setFileByName("a/1/2/6", a126.save())

    # Patch level scripts and event scripts in a/0/5/6
    scr18_idx = 18
    a056_data = rom.getFileByName("a/0/5/6")
    if a056_data is not None:
        a056 = NARC(a056_data)

        a056.files[857] = bytes([
            2, 0, 1, 0, 0, 0,
            4, 0, 2, 0, 0, 0,
            3, 0, 18, 0, 0, 0,
            0, 0, 0, 0, 0, 0,
        ])

        s854 = disassemble(a056.files[854])
        for nop_scr in ("scr1", "scr2", "scr3", "scr7", "scr8", "scr21", "scr31", "scr32"):
            replace_scr_block(s854, nop_scr, [
                Line("label", [nop_scr]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])
        replace_scr_block(s854, "scr29", [
            Line("label", ["scr29"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["FadeIntoBlack"]),
            Line("command", ["FlagReset", 739]),
            Line("command", ["FlagReset", 740]),
            Line("command", ["RTReserveScript", 17]),
            Line("command", ["Xtransciever7 (0x1A7)"]),
            Line("command", ["CMD_0c4", 428, 14, 0, 3, 1]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])
        a056.files[854] = bytes(assemble(s854))

        s = disassemble(a056.files[856])

        replace_between(s, "scr1", "scr17", [
            Line("label", ["scr1"]),
            Line("command", ["StackPushFlag", 2401]),
            Line("command", ["StackPushConst", 1]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_scr1_end"]),
            Line("command", ["ActorSetGPos", 0, 5, 0, 3, 1]),
            Line("label", ["lbl_scr1_end"]),
            Line("command", ["VMHalt"]),
        ])

        replace_between(s, "scr17", "scr16", [
            Line("label", ["scr17"]),
            Line("command", ["VMHalt"]),
        ])

        starting_day = options.get("starting_day", 0)
        starting_season = options.get("starting_season", 0)
        hold_a_turbo = 1 if options.get("hold_a_turbo", False) else 2
        blind_trainers = 1 if options.get("blind_trainers", False) else 2
        auto_run = 1 if options.get("auto_run", False) else 2
        guaranteed_escape = 1 if options.get("guaranteed_escape", False) else 2
        fast_fishing = 1 if options.get("fast_fishing", True) else 2
        bike_everywhere = 1 if options.get("bike_everywhere", True) else 2
        perma_repel = 1 if options.get("perma_repel", options.get("infinite_repels", False)) else 2
        perma_dowsing = 1 if options.get("auto_dowsing", options.get("perma_dowsing_machine", False)) else 2
        def _parse_dec_mult(raw_val: Any, default_int: int = 1) -> tuple[int, int]:
            try:
                v = max(0.0, min(100.0, float(str(raw_val).strip())))
                milli = int(round(v * 1000))
                return (milli // 1000, milli % 1000)
            except (TypeError, ValueError):
                return (default_int, 0)

        if bool(options.get("guaranteed_catch", False)):
            catch_mult, catch_frac = 255, 0
        else:
            catch_mult, catch_frac = _parse_dec_mult(options.get("catch_rate_multiplier", 1), 1)
            if catch_mult == 0 and catch_frac == 0:
                catch_mult, catch_frac = 1, 0
        exp_mult, exp_frac = _parse_dec_mult(options.get("exp_multiplier", 1), 1)
        log_filter = int(options.get("check_log_filter", 0))
        shiny_rate = max(1, min(8192, int(options.get("shiny_rate", 1))))

        slot_data = options.get("slot_data", {})
        starting_town = (
            options.get("starting_town")
            or (slot_data.get("starting_town") if isinstance(slot_data, dict) else None)
            or "Aspertia City"
        )
        try:
            from .starting_town import STARTING_TOWN_RESPAWN_ID
        except (ImportError, ValueError):
            from patch.starting_town import STARTING_TOWN_RESPAWN_ID
        respawn_id = STARTING_TOWN_RESPAWN_ID.get(starting_town, 18)

        is_aspertia_start = str(options.get("starting_town", "Aspertia City")) == "Aspertia City"
        aspertia_fly_cmd = [Line("command", ["FlagSet", 2488])] if is_aspertia_start else []
        has_level_cap = int(options.get("level_cap_type", 0)) != 0
        init_level_cap = int(options.get("initial_level_cap", options.get("sphere_0_cap", 13))) if has_level_cap else 0
        init_qol_bits = 0x8000 | (
            (1 << 0 if bool(options.get("instant_text", True)) else 0)
            | (1 << 1 if bool(options.get("remove_surf_bike_music", True)) else 0)
            | (1 << 2 if bool(options.get("tmhm_fully_compatible", False)) else 0)
            | (1 << 3 if bool(options.get("max_friendship", True)) else 0)
            | (1 << 4 if bool(options.get("fast_eggs", options.get("fast_hatch", True))) else 0)
            | (1 << 5 if bool(options.get("low_hp_music", True)) else 0)
            | (1 << 6 if bool(options.get("gym_final_mon_music", True)) else 0)
            | (1 << 7 if bool(options.get("skip_nicknames", False)) else 0)
            | (1 << 8 if bool(options.get("skip_dex_registration", False)) else 0)
            | (1 << 9 if bool(options.get("fast_hp_bars", False)) else 0)
            | (1 << 10 if bool(options.get("more_uncaught_encounters", False)) else 0)
            | (1 << 11 if bool(options.get("catch_exp", False)) else 0)
            | (1 << 12 if bool(options.get("short_fanfares", False)) else 0)
            | (1 << 13 if bool(options.get("skip_evolution", False)) else 0)
            | (1 << 14 if bool(options.get("fast_level_up", False)) else 0)
        )
        init_exp_all = max(0, min(100, int(options.get("exp_all", 0)))) + 1
        scr16_cmds = [
            Line("label", ["scr16"]),
            Line("command", ["FlagReset", 739]),
            Line("command", ["FlagReset", 740]),
            Line("command", ["CMD_2e9", 1, 1]),
            Line("command", ["WorkSetConst", 16796, 428]),
            Line("command", ["FieldSetTeleportZone", respawn_id]),
            Line("command", ["FlagSet", 2801]),
            *aspertia_fly_cmd,
            Line("command", ["WorkSetConst", 16791, log_filter]),
            Line("command", ["WorkSetConst", 16790, shiny_rate]),
            Line("command", ["WorkSetConst", 16787, init_qol_bits]),
            Line("command", ["WorkSetConst", 16779, init_exp_all]),
            Line("command", ["WorkSetConst", 16792, catch_mult]),
            Line("command", ["WorkSetConst", 16793, exp_mult]),
            Line("command", ["WorkSetConst", 16811, exp_frac]),
            Line("command", ["WorkSetConst", 16812, catch_frac]),
            Line("command", ["WorkSetConst", 16797, init_level_cap]),
            Line("command", ["WorkSetConst", 16794, blind_trainers]),
            Line("command", ["WorkSetConst", 16795, hold_a_turbo]),
            Line("command", ["WorkSetConst", 16807, auto_run]),
            Line("command", ["WorkSetConst", 16808, guaranteed_escape]),
            Line("command", ["WorkSetConst", 16809, fast_fishing]),
            Line("command", ["WorkSetConst", 16810, bike_everywhere]),
            Line("command", ["WorkSetConst", 16814, perma_repel]),
            Line("command", ["WorkSetConst", 16815, perma_dowsing]),
            Line("command", ["WorkSetConst", 16799, starting_day]),
            Line("command", ["WorkSetConst", 16800, starting_season]),
            Line("command", ["FlagSet", 3040]),
            Line("command", ["FlagSet", 3041 + starting_season]),
            Line("command", ["FlagSet", 3045 + starting_day]),
            Line("command", ["ActorCmdExec", 255, "act_lrs_face_down"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
            Line("label", ["act_lrs_face_down"]),
            Line("action", ["LookDown", 1]),
            Line("action", ["EndAction", 0]),
        ]
        replace_between(s, "scr16", "scr2", scr16_cmds)

        s_grass = options.get("starter_grass", 495)
        s_fire = options.get("starter_fire", 498)
        s_water = options.get("starter_water", 501)
        loc_check_info = options.get("slot_data", {}).get("loc_check_info", {})
        all_flags = sorted(int(k) for k in loc_check_info.keys())
        flag_to_text_id = {f_id: 21 + i for i, f_id in enumerate(all_flags)}

        scr2_lines = [
            Line("label", ["scr2"]),
            # Initialise APTransceiver flag and archi options unconditionally on first step
            *aspertia_fly_cmd,
            Line("command", ["WorkSetConst", 16794, blind_trainers]),
            Line("command", ["WorkSetConst", 16795, hold_a_turbo]),
            Line("command", ["WorkSetConst", 16807, auto_run]),
            Line("command", ["WorkSetConst", 16808, guaranteed_escape]),
            Line("command", ["WorkSetConst", 16809, fast_fishing]),
            Line("command", ["WorkSetConst", 16810, bike_everywhere]),
            Line("command", ["WorkSetConst", 16814, perma_repel]),
            Line("command", ["WorkSetConst", 16815, perma_dowsing]),
            Line("command", ["WorkSetConst", 16799, starting_day]),
            Line("command", ["WorkSetConst", 16800, starting_season]),
            Line("command", ["WorkSetConst", 16791, log_filter]),
            Line("command", ["WorkSetConst", 16790, shiny_rate]),
            Line("command", ["WorkSetConst", 16779, init_exp_all]),
            Line("command", ["WorkSetConst", 16792, catch_mult]),
            Line("command", ["WorkSetConst", 16793, exp_mult]),
            Line("command", ["WorkSetConst", 16811, exp_frac]),
            Line("command", ["WorkSetConst", 16812, catch_frac]),
            Line("command", ["WorkSetConst", 16797, init_level_cap]),
            Line("command", ["StackPushFlag", 2401]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_scr2_done"]),
        ]

        skip_living_room = bool(options.get("skip_living_room", False))
        if skip_living_room:
            scr2_body = [
                Line("label", ["lbl_start_cutscene"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["WorkSetConst", 16432, 0]),
                Line("command", ["CMD_10c", 32784, 334, 0, 100]),  # Lv. 100 Altaria
                Line("command", ["CMD_10c", 32784, 181, 0, 100]),  # Lv. 100 Ampharos
                Line("command", ["FlagSet", 2401]),
                Line("command", ["FlagSet", 2402]),
                Line("command", ["StorePokemonCaughtWF"]),
                Line("command", ["PlayerEnableRunningShoes"]),
                Line("command", ["DeactiveTrainerId", 161]),
                Line("command", ["DeactiveTrainerId", 162]),
                Line("command", ["DeactiveTrainerId", 163]),
                Line("command", ["FlagSet", 1681]),
                Line("command", ["FlagSet", 1682]),
                Line("command", ["FlagSet", 1683]),
                Line("command", ["StackPush", 32768]),
                Line("command", ["StackPush", 32769]),
                Line("command", ["WorkSet", 32768, 442]),
                Line("command", ["WorkSet", 32769, 1]),
                Line("command", ["RTCallGlobal", 2805]),
                Line("command", ["StackPop", 32769]),
                Line("command", ["StackPop", 32768]),
                Line("command", ["StackPush", 32768]),
                Line("command", ["StackPush", 32769]),
                *(
                    [
                        Line("command", ["WorkSetConst", 16798, flag_to_text_id[2802]]),
                        Line("command", ["WorkSetConst", 32768, 639]),
                        Line("command", ["WorkSetConst", 32769, 1]),
                    ]
                    if 2802 in flag_to_text_id
                    else [
                        Line("command", ["WorkSet", 32768, 4]),
                        Line("command", ["WorkSet", 32769, 5]),
                    ]
                ),
                Line("command", ["RTCallGlobal", 2805]),
                Line("command", ["StackPop", 32769]),
                Line("command", ["StackPop", 32768]),
                Line("command", ["FlagSet", 2802]),
                Line("command", ["ActorDelete", 1]),
                Line("command", ["ActorDelete", 2]),
                Line("command", ["WorkSetConst", 16545, 7]),
                Line("command", ["WorkSetConst", 16549, 2]),
                Line("command", ["WorkSetConst", 16544, 1]),
                Line("command", ["WorkSetConst", 16661, 4]),
                Line("command", ["FlagReset", 2430]),
                Line("command", ["FlagSet", 732]),
                Line("command", ["FlagSet", 738]),
                Line("command", ["FlagSet", 739]),
                Line("command", ["FlagSet", 740]),
                Line("command", ["FlagSet", 742]),
                Line("command", ["FlagSet", 743]),
                Line("command", ["FlagSet", 744]),
                Line("command", ["FlagSet", 745]),
                Line("command", ["FlagSet", 747]),
                Line("command", ["FlagSet", 748]),
                Line("command", ["FlagSet", 987]),
                Line("command", ["WorkSetConst", 16547, 2]),
                Line("command", ["WorkSetConst", 16610, 1]),
                Line("command", ["FlagSet", 499]),
                *aspertia_fly_cmd,
                Line("command", ["CMD_262", 4, 1]),
            ]
        else:
            scr2_body = [
                Line("label", ["lbl_start_cutscene"]),
            Line("command", ["ActorPauseAll"]),

            Line("command", ["WorkSetConst", 16544, 1]),

            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 55, 0, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["ChangeMusic", 1088]),
            Line("command", ["CMD_24f", 255, 5, 5, 0, 8, 0]),
            Line("command", ["ActorCmdWait"]),

            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 56, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["MsgActorEx", 1024, 57, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["WorkSetConst", 32804, 0]),
            Line("command", ["WorkSetConst", 32805, 0]),
            Line("command", ["Xtransciever4 (0x1A4)"]),
            Line("command", ["Xtransciever7 (0x1A7)"]),
            Line("command", ["CMD_14b"]),
            Line("command", ["CallPoke3Select", 32804]),
            Line("command", ["CMD_14a"]),
            Line("command", ["Xtransciever5 (0x1A5)"]),
            Line("command", ["Xtransciever7 (0x1A7)"]),

            Line("command", ["WorkCmpConst", 32804, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_starter_snivy"]),

            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_starter_tepig"]),

            Line("command", ["WorkSetConst", 16432, 2]),
            Line("command", ["CMD_209", 8, 2]),
            Line("command", ["WorkSetConst", 32805, s_water]),
            Line("command", ["WordSetPokeSpecies", 1, s_water]),
            Line("command", ["WordSetPokeSpecies", 2, s_water]),
            Line("command", ["VMJump", "lbl_starter_received"]),

            Line("label", ["lbl_starter_snivy"]),
            Line("command", ["WorkSetConst", 16432, 0]),
            Line("command", ["CMD_209", 8, 3]),
            Line("command", ["WorkSetConst", 32805, s_grass]),
            Line("command", ["WordSetPokeSpecies", 1, s_grass]),
            Line("command", ["WordSetPokeSpecies", 2, s_grass]),
            Line("command", ["VMJump", "lbl_starter_received"]),

            Line("label", ["lbl_starter_tepig"]),
            Line("command", ["WorkSetConst", 16432, 1]),
            Line("command", ["CMD_209", 8, 1]),
            Line("command", ["WorkSetConst", 32805, s_fire]),
            Line("command", ["WordSetPokeSpecies", 1, s_fire]),
            Line("command", ["WordSetPokeSpecies", 2, s_fire]),

            Line("label", ["lbl_starter_received"]),
            Line("command", ["PlayFanfare", 1304]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgSystem", 58, 2]),
            Line("command", ["WaitFanfare"]),
            Line("command", ["MsgWaitAdvance"]),
            Line("command", ["MsgSystemClose"]),

            Line("command", ["CMD_10c", 32784, 32805, 0, 5]),
            Line("command", ["FlagSet", 2401]),

            # Skip nickname prompt & surrounding dialogue when QoL bit 7 (skip_nicknames) is on
            Line("command", ["WorkGet", 32784, 16787]),
            Line("command", ["WorkSetConst", 32785, 0x0080]),
            Line("command", ["WorkAnd", 32784, 32785]),
            Line("command", ["WorkCmpConst", 32784, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_after_nickname"]),

            Line("command", ["MsgActorEx", 1024, 59, 1, 2, 0]),
            Line("command", ["YesNoWin", 32784]),
            Line("command", ["WorkCmpConst", 32784, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_skip_nickname"]),

            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["Xtransciever4 (0x1A4)"]),
            Line("command", ["Xtransciever7 (0x1A7)"]),
            Line("command", ["CMD_105", 32784, 0, 0]),
            Line("command", ["FlashBlackInstant"]),
            Line("command", ["Xtransciever7 (0x1A7)"]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 60, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["VMJump", "lbl_after_nickname"]),

            Line("label", ["lbl_skip_nickname"]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 61, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("label", ["lbl_after_nickname"]),

            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 62, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["FlagSet", 2402]),
            Line("command", ["PlayFanfare", 1303]),
            Line("command", ["StoreHeroGender", 32784]),
            Line("command", ["StackPush", 32784]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_dex_male"]),
            Line("command", ["Animate19B", 63]),
            Line("command", ["VMJump", "lbl_dex_done"]),
            Line("label", ["lbl_dex_male"]),
            Line("command", ["Animate19B", 64]),
            Line("label", ["lbl_dex_done"]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgSystem", 63, 2]),
            Line("command", ["WaitFanfare"]),
            Line("command", ["MsgWaitAdvance"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["StorePokemonCaughtWF"]),
            Line("command", ["WorkSetConst", 16547, 2]),
            Line("command", ["FlagSet", 738]),
            Line("command", ["FlagSet", 987]),
            Line("command", ["FlagSet", 744]),
            Line("command", ["FlagSet", 743]),

            Line("command", ["MsgActorEx", 1024, 64, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["ChangeMusic", 1237]),
            Line("command", ["CMD_24f", 2, 5, 4, 1, 8, 0]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["ActorCmdExec", 2, "act3_12"]),
            Line("command", ["ActorCmdWait"]),

            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 65, 2, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["MsgActorEx", 1024, 66, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            *(
                [
                    Line("command", ["WorkSetConst", 32784, 1]),
                ]
                if bool(options.get("skip_battles", options.get("talk_to_trainer_without_battling", False)))
                else [
                    Line("command", ["WorkCmpConst", 16432, 0]),
                    Line("command", ["VMJumpIf", 1, "lbl_fight_hugh_161"]),

                    Line("command", ["WorkCmpConst", 16432, 1]),
                    Line("command", ["VMJumpIf", 1, "lbl_fight_hugh_162"]),

                    Line("command", ["SingleTrainerBattle", 163, 0, 1]),
                    Line("command", ["VMJump", "lbl_fight_done"]),

                    Line("label", ["lbl_fight_hugh_161"]),
                    Line("command", ["SingleTrainerBattle", 161, 0, 1]),
                    Line("command", ["VMJump", "lbl_fight_done"]),

                    Line("label", ["lbl_fight_hugh_162"]),
                    Line("command", ["SingleTrainerBattle", 162, 0, 1]),

                    Line("label", ["lbl_fight_done"]),
                    Line("command", ["DisableTrainer"]),
                    Line("command", ["CMD_290", 1]),
                    Line("command", ["StoreBattleResult", 32784]),
                ]
            ),
            Line("command", ["WorkSetConst", 16545, 5]),
            Line("command", ["DeactiveTrainerId", 161]),
            Line("command", ["DeactiveTrainerId", 162]),
            Line("command", ["DeactiveTrainerId", 163]),
            Line("command", ["FlagSet", 1681]),
            Line("command", ["FlagSet", 1682]),
            Line("command", ["FlagSet", 1683]),
            *(
                [
                    Line("command", ["StackPush", 32768]),
                    Line("command", ["StackPush", 32769]),
                    Line("command", ["WorkSetConst", 16798, flag_to_text_id[1681]]),
                    Line("command", ["WorkSetConst", 32768, 639]),
                    Line("command", ["WorkSetConst", 32769, 1]),
                    Line("command", ["RTCallGlobal", 2805]),
                    Line("command", ["StackPop", 32769]),
                    Line("command", ["StackPop", 32768]),
                ]
                if 1681 in flag_to_text_id
                else []
            ),
            Line("command", ["CMD_104"]),

            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 67, 2, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["FadeToDefaultMusic"]),
            Line("command", ["ActorCmdExec", 2, "act_hugh_exit"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 2]),
            Line("command", ["WaitSound"]),
            Line("command", ["VMSleep", 20]),
            Line("command", ["FlagSet", 739]),

            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActorEx", 1024, 68, 0, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["StackPush", 32768]),
            Line("command", ["StackPush", 32769]),
            Line("command", ["WorkSet", 32768, 442]),
            Line("command", ["WorkSet", 32769, 1]),
            Line("command", ["RTCallGlobal", 2805]),
            Line("command", ["StackPop", 32769]),
            Line("command", ["StackPop", 32768]),

            Line("command", ["MsgActorEx", 1024, 70, 0, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["PlayerEnableRunningShoes"]),
            Line("command", ["PlayFanfare", 1303]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgSystem", 71, 2]),
            Line("command", ["WaitFanfare"]),
            Line("command", ["MsgWaitAdvance"]),
            Line("command", ["MsgSystemClose"]),

            Line("command", ["MsgActorEx", 1024, 72, 0, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["MsgActorEx", 1024, 73, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["StackPush", 32768]),
            Line("command", ["StackPush", 32769]),
            *(
                [
                    Line("command", ["WorkSetConst", 16798, flag_to_text_id[2802]]),
                    Line("command", ["WorkSetConst", 32768, 639]),
                    Line("command", ["WorkSetConst", 32769, 1]),
                ]
                if 2802 in flag_to_text_id
                else [
                    Line("command", ["WorkSet", 32768, 4]),
                    Line("command", ["WorkSet", 32769, 5]),
                ]
            ),
            Line("command", ["RTCallGlobal", 2805]),
            Line("command", ["StackPop", 32769]),
            Line("command", ["StackPop", 32768]),
            Line("command", ["FlagSet", 2802]),

            Line("command", ["MsgActorEx", 1024, 74, 1, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),
            Line("command", ["ActorCmdExec", 1, "act_bianca_exit"]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["PlaySound", 1369]),
            Line("command", ["ActorDelete", 1]),
            Line("command", ["WaitSound"]),
            Line("command", ["FlagSet", 740]),

            Line("command", ["MsgActorEx", 1024, 76, 0, 2, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["MsgWinCloseAll"]),

            Line("command", ["CMD_24f", 0, 5, 3, 1, 8, 0]),
            Line("command", ["ActorCmdWait"]),
            Line("command", ["ActorCmdExec", 0, "act3_12"]),
            Line("command", ["ActorCmdWait"]),

            Line("command", ["WorkSetConst", 16545, 7]),
            Line("command", ["WorkSetConst", 16549, 2]),
            Line("command", ["WorkSetConst", 16544, 1]),
            Line("command", ["WorkSetConst", 16661, 4]),
            Line("command", ["FlagReset", 2430]),
            Line("command", ["FlagSet", 732]),
            Line("command", ["FlagSet", 742]),
            Line("command", ["FlagSet", 743]),
            Line("command", ["FlagSet", 744]),
            Line("command", ["FlagSet", 745]),
            Line("command", ["FlagSet", 747]),
            Line("command", ["FlagSet", 748]),
            Line("command", ["WorkSetConst", 16547, 2]),
            Line("command", ["FlagSet", 738]),
            Line("command", ["WorkSetConst", 16610, 1]),
            Line("command", ["FlagSet", 499]),
            *aspertia_fly_cmd,
            Line("command", ["WorkSetConst", 16794, blind_trainers]),
            Line("command", ["WorkSetConst", 16795, hold_a_turbo]),
            Line("command", ["WorkSetConst", 16807, auto_run]),
            Line("command", ["WorkSetConst", 16808, guaranteed_escape]),
            Line("command", ["WorkSetConst", 16809, fast_fishing]),
            Line("command", ["WorkSetConst", 16810, bike_everywhere]),
            Line("command", ["WorkSetConst", 16814, perma_repel]),
            Line("command", ["WorkSetConst", 16815, perma_dowsing]),
            Line("command", ["WorkSetConst", 16799, starting_day]),
            Line("command", ["WorkSetConst", 16800, starting_season]),
            Line("command", ["CMD_262", 4, 1]),
            ]
        scr2_lines.extend(scr2_body)
        scr2_lines.extend([
            Line("label", ["lbl_scr2_done"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["act_hugh_exit"]),
            Line("action", ["WalkE4F", 1]),
            Line("action", ["WalkS4F", 2]),
            Line("action", ["WalkW4F", 1]),
            Line("action", ["WalkS4F", 4]),
            Line("action", ["EndAction", 0]),

            Line("label", ["act_bianca_exit"]),
            Line("action", ["WalkS8F", 1]),
            Line("action", ["WalkE8F", 1]),
            Line("action", ["WalkS8F", 2]),
            Line("action", ["WalkW8F", 1]),
            Line("action", ["WalkS8F", 4]),
            Line("action", ["EndAction", 0]),
        ])
        replace_between(s, "scr2", "scr15", scr2_lines)

        new_scr3 = [
            Line("label", ["scr3"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["ActorSetEyeToEye"]),

            Line("command", ["StackPushFlag", 2401]),
            Line("command", ["StackPushConst", 0]),
            Line("command", ["StackCmp", 1]),
            Line("command", ["VMJumpIf", 255, "lbl_mom_heal"]),

            Line("command", ["PlaySound", 1351]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActor", 1024, 55, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["VMJump", "lbl_mom_done"]),

            Line("label", ["lbl_mom_heal"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActor", 1024, 75, 0, 0]),
            Line("command", ["PlayFanfare", 1300]),
            Line("command", ["CMD_104"]),
            Line("command", ["WaitFanfare"]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),

            Line("label", ["lbl_mom_done"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ]
        replace_between(s, "scr3", "scr4", new_scr3)

        new_scr4 = [
            Line("label", ["scr4"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["ActorSetEyeToEye"]),
            Line("command", ["PlaySound", 1351]),
            Line("command", ["WordSetPlayerName", 0]),
            Line("command", ["MsgActor", 1024, 55, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgActorClose"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ]
        replace_between(s, "scr4", "scr5", new_scr4)

        scr18_idx = (max(s.script_links.keys()) + 1) if s.script_links else 18
        s.script_links[scr18_idx] = f"scr{scr18_idx}"
        s.lines.extend([
            Line("label", [f"scr{scr18_idx}"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["FlagReset", 739]),
            Line("command", ["FlagReset", 740]),
            Line("command", ["RTReserveScript", 17]),
            Line("command", ["Xtransciever7 (0x1A7)"]),
            Line("command", ["CMD_0c4", 428, 14, 0, 3, 1]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),
        ])

        a056.files[856] = bytes(assemble(s))
        rom.setFileByName("a/0/5/6", a056.save())

    # Spawn directly inside Player's House (z428) at (14, 0, 3) facing Down, bypassing the
    a012_data = rom.getFileByName("a/0/1/2")
    if a012_data is not None:
        a012 = NARC(a012_data)
        zd = bytearray(a012.files[0])
        if len(zd) >= 429 * 48:
            struct.pack_into("<iii", zd, 428 * 48 + 0x24, 14, 0, 3)
            a012.files[0] = bytes(zd)
            rom.setFileByName("a/0/1/2", a012.save())

    arm9 = getattr(rom, "_decompressed_arm9", None)
    if arm9 is None:
        arm9 = bytearray(codeCompression.decompress(rom.arm9))
        rom._decompressed_arm9 = arm9
    start_zone_pat = b"\x01\x49\x02\x4b\x18\x47\xc0\x46\xab\x01\x00\x00"
    sz_idx = arm9.find(start_zone_pat)
    if sz_idx != -1:
        struct.pack_into("<I", arm9, sz_idx + 8, 428)

    ov_table = rom.loadArm9Overlays()
    if 35 in ov_table:
        ov35 = ov_table[35]
        ov35_data = bytearray(ov35.data)
        if (
            ov35_data[0x152 : 0x156] == b"\x8c\x00\xa8\x00"
            and ov35_data[0x1BA : 0x1BC] == b"\x04\x21"
            and ov35_data[0x1C6 : 0x1C8] == b"\x1d\x21"
            and ov35_data[0x1FA : 0x1FC] == b"\x1e\x21"
        ):
            ov35_data[6] = 0x0A  # Skip EventSeasonBanner + Event3DDemo in EventGameOpening -> jump straight to EventFieldFirst_Create
            ov35_data[0x152 : 0x154] = b"\xa8\x00"  # State 4: skip OV35 fade-in -> run MapChangeCore while black
            ov35_data[0x154 : 0x156] = b"\xb2\x00"  # State 5: return 1 (exit OV35 cleanly)
            ov35_data[0x1BA : 0x1BC] = b"\x00\x21"  # Keep player visible (don't set actor hidden bit 4)
            ov35_data[0x1C6 : 0x1C8] = b"\x12\x21"  # State 3: s856 scr17 (1-based 18, instant VMHalt)
            ov35_data[0x1FA : 0x1FC] = bytes([scr18_idx + 1, 0x21])  # State 4: silent MapChangeCore -> z428 + scr16
            ov35.data = bytes(ov35_data)
            rom.files[ov35.fileID] = ov35.save(compress=ov35.compressed)
            rom.arm9OverlayTable = saveOverlayTable(ov_table)
