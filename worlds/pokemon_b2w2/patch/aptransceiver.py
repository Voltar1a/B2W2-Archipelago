from __future__ import annotations

from typing import TYPE_CHECKING, Any

try:
    from ..nds_compat import NARC
except (ImportError, ValueError):
    try:
        from worlds.pokemon_b2w2.nds_compat import NARC
    except (ImportError, ValueError):
        from nds_compat import NARC

try:
    from ..nds_compat import saveOverlayTable
except (ImportError, ValueError):
    try:
        from worlds.pokemon_b2w2.nds_compat import saveOverlayTable
    except (ImportError, ValueError):
        from nds_compat import saveOverlayTable

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom

from .script_editing import Line, assemble, disassemble
from .text import decode, encode, insert_line


# Town fly data for B2W2: (town_id, visit_flag, text_id, (zone_id, x, z, dir))
# Castelia city (zone 28) is a rail map and uses WarpRail (28, 3, 8, 4, 1)
TOWN_FLY_DATA = [
    (1, 2488, 135, (427, 47, 762, 1)),    # Aspertia City
    (2, 2491, 136, (439, 105, 694, 1)),   # Floccesy Town
    (3, 2489, 137, (448, 210, 650, 1)),   # Virbank City
    (16, 2469, 270, (566, 31, 50, 1)),    # Pokéstar Studios
    (4, 2476, 138, (28, 3, 1, 8)),        # Castelia City (rail: line=3, frontpos=8, sidepos=1, dir=1)
    (5, 2477, 139, (62, 406, 469, 1)),    # Nimbasa City
    (6, 2478, 140, (96, 188, 414, 1)),    # Driftveil City
    (17, 2471, 271, (191, 197, 469, 1)),  # PWT (outdoor plaza)
    (7, 2479, 141, (107, 108, 306, 1)),   # Mistralton City
    (8, 2492, 142, (458, 634, 305, 1)),   # Lentimas Town
    (11, 2485, 145, (412, 760, 301, 1)),  # Undella Town
    (10, 2482, 144, (406, 660, 186, 1)),  # Lacunosa Town
    (9, 2481, 143, (120, 425, 174, 1)),   # Opelucid City
    (12, 2490, 146, (465, 775, 178, 1)),  # Humilau City
    (18, 2530, 272, (573, 43, 18, 1)),    # Victory Road
    (13, 2483, 147, (136, 19, 49, 1)),    # Pokémon League
    (20, 2484, 274, (0, 42, 38, 1)),      # Black City / White Forest
    (19, 2480, 273, (113, 184, 197, 1)),  # Icirrus City
    (15, 2475, 149, (16, 637, 599, 1)),   # Nacrene City
    (14, 2474, 148, (6, 781, 589, 1)),    # Striaton City
    (21, 2473, 275, (397, 796, 659, 1)),  # Accumula Town
    (22, 2472, 276, (389, 782, 750, 1)),  # Nuvema Town
    (23, 2486, 277, (418, 36, 56, 1)),    # Anville Town
]


def _get_town_fly_data(is_white2: bool) -> list[tuple[int, int, int, tuple[int, int, int, int]]]:
    if not is_white2:
        return TOWN_FLY_DATA
    return [
        (20, 2484, 274, (424, 45, 37, 1)) if entry[0] == 20 else entry
        for entry in TOWN_FLY_DATA
    ]


def _build_goal_info_menu(text_479: Any, options: dict[str, Any]) -> tuple[int, list[Line]]:
    from .world_leaders_data import REGION_LEADERS, WORLD_LEADER_BY_KEY

    next_tid = max(len(text_479[0]), 460)

    def _t(s: str) -> int:
        nonlocal next_tid
        tid = next_tid
        next_tid += 1
        insert_line(text_479, 0, tid, s)
        return tid

    raw_goals = options.get("goal", ["champion"])
    if isinstance(raw_goals, str):
        goals_list = [raw_goals]
    elif isinstance(raw_goals, (list, set, tuple)):
        goals_list = [str(g) for g in raw_goals]
    else:
        goals_list = ["champion"]
    goals_set = {g.casefold() for g in goals_list} or {"champion"}
    wl_enabled = bool(options.get("world_leaders", False)) or ("living_legend" in goals_set)

    goal_btn_tid = _t("Goal Info")
    goal_hdr_tid = _t("Goal Info")
    back_tid = 313  # existing "Back"

    menu_items: list[tuple[int, int, str]] = []  # (label_tid, choice_val, sub_label)
    sub_blocks: list[Line] = []

    def _msg_wait(tid: int) -> list[Line]:
        return [
            Line("command", ["MsgSystem", tid, 0]),
            Line("command", ["MsgWaitAdvance"]),
            Line("command", ["MsgSystemClose"]),
        ]

    def _check_any_flags(flags: tuple[int, ...], lbl_true: str) -> list[Line]:
        out: list[Line] = []
        for f in flags:
            out.extend([
                Line("command", ["FlagGet", f, 32802]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 1, lbl_true]),
            ])
        return out

    # Champion Goal
    if "champion" in goals_set:
        t_champ_btn = _t("Champion")
        t_champ_done = _t("Champion Goal: COMPLETE![NextLine]You have defeated Champion Iris!")
        t_champ_ready = _t("Champion Goal: 8/8 Badges![NextLine]League Access: UNLOCKED.[End][NextLine]Go defeat Champion Iris at the[NextLine]Pokémon League!")
        t_champ_prog = _t("Champion Goal: [c_100_#1_0]/8 Badges.[NextLine]League Access: LOCKED (need 8).[End][NextLine]Show missing Badges?")
        badge_names = [
            "Basic Badge", "Toxic Badge", "Insect Badge", "Bolt Badge",
            "Quake Badge", "Jet Badge", "Legend Badge", "Wave Badge",
        ]
        badge_tids = [_t(f"Missing: {bn}") for bn in badge_names]
        menu_items.append((t_champ_btn, 1, "sub_goal_champion"))

        blk: list[Line] = [
            Line("label", ["sub_goal_champion"]),
            *_check_any_flags((1861, 2296, 2056, 2301, 468), "lbl_g_champ_done"),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for b_idx in range(8):
            blk.extend([
                Line("command", ["StoreBadge", 32802, b_idx]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 5, f"lbl_g_b_no_{b_idx}"]),
                Line("command", ["WorkAdd", 32801, 1]),
                Line("label", [f"lbl_g_b_no_{b_idx}"]),
            ])
        blk.extend([
            Line("command", ["WorkCmpConst", 32801, 8]),
            Line("command", ["VMJumpIf", 4, "lbl_g_champ_ready"]),
            Line("command", ["WordSetNumber", 0, 32801, 1]),
            Line("command", ["MsgSystem", t_champ_prog, 0]),
            Line("command", ["YesNoWin", 32802]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32802, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_g_champ_ret"]),
        ])
        for b_idx, b_tid in enumerate(badge_tids):
            blk.extend([
                Line("command", ["StoreBadge", 32802, b_idx]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_g_bm_skip_{b_idx}"]),
                *_msg_wait(b_tid),
                Line("label", [f"lbl_g_bm_skip_{b_idx}"]),
            ])
        blk.extend([
            Line("command", ["VMJump", "lbl_g_champ_ret"]),
            Line("label", ["lbl_g_champ_ready"]),
            *_msg_wait(t_champ_ready),
            Line("command", ["VMJump", "lbl_g_champ_ret"]),
            Line("label", ["lbl_g_champ_done"]),
            *_msg_wait(t_champ_done),
            Line("label", ["lbl_g_champ_ret"]),
            Line("command", ["VMReturn"]),
        ])
        sub_blocks.extend(blk)

    # Legendary Hunt Goal
    if "legendary_hunt" in goals_set:
        t_leg_btn = _t("Legendary Hunt")
        leg_req = int(options.get("legendary_hunt_required", 3))
        leg_allowed_raw = options.get("legendary_hunt_allowed", [])
        leg_allowed = [str(x).casefold() for x in leg_allowed_raw] if isinstance(leg_allowed_raw, (list, set, tuple)) else []
        _LEG_MAP: list[tuple[str, str, tuple[int, ...]]] = [
            ("volcarona", "Volcarona (Relic Castle)", (2690,)),
            ("haxorus", "Shiny Haxorus (Nature Preserve)", (2691,)),
            ("cobalion", "Cobalion (Route 13)", (2692,)),
            ("virizion", "Virizion (Route 11)", (2693,)),
            ("terrakion", "Terrakion (Route 22)", (2694,)),
            ("kyurem", "Kyurem (Giant Chasm)", (2695,)),
            ("zekrom", "Zekrom (Dragonspiral Tower)", (2696,)),
            ("reshiram", "Reshiram (Dragonspiral Tower)", (2697,)),
            ("mesprit", "Mesprit (Celestial Tower)", (2698,)),
            ("azelf", "Azelf (Route 23)", (2699,)),
            ("uxie", "Uxie (Nacrene City)", (2700,)),
            ("heatran", "Heatran (Reversal Mountain)", (2701,)),
            ("cresselia", "Cresselia (Marvelous Bridge)", (2702,)),
            ("regirock", "Regirock (Underground Ruins)", (2703,)),
            ("registeel", "Registeel (Underground Ruins)", (2704,)),
            ("regice", "Regice (Underground Ruins)", (2705,)),
            ("regigigas", "Regigigas (Twist Mountain)", (2706,)),
            ("latios_latias", "Latios/Latias (Dreamyard)", (2707,)),
        ]
        active_legs = [row for row in _LEG_MAP if (not leg_allowed or row[0] in leg_allowed)]
        t_leg_done = _t(f"Legendary Hunt: [c_100_#1_0]/{leg_req} cleared.[NextLine]Goal COMPLETE!")
        t_leg_prog = _t(f"Legendary Hunt: [c_100_#1_0]/{leg_req} cleared.[NextLine]Show remaining Legendaries?")
        leg_tids = [(k, _t(f"Remaining: {lbl}"), flgs) for k, lbl, flgs in active_legs]
        menu_items.append((t_leg_btn, 2, "sub_goal_legendary"))

        blk = [
            Line("label", ["sub_goal_legendary"]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for idx_l, (_, _, flgs) in enumerate(leg_tids):
            blk.extend([
                *_check_any_flags(flgs, f"lbl_gl_hit_{idx_l}"),
                Line("command", ["VMJump", f"lbl_gl_end_{idx_l}"]),
                Line("label", [f"lbl_gl_hit_{idx_l}"]),
                Line("command", ["WorkAdd", 32801, 1]),
                Line("label", [f"lbl_gl_end_{idx_l}"]),
            ])
        blk.extend([
            Line("command", ["WordSetNumber", 0, 32801, 2]),
            Line("command", ["WorkCmpConst", 32801, leg_req]),
            Line("command", ["VMJumpIf", 4, "lbl_gl_done"]),
            Line("command", ["MsgSystem", t_leg_prog, 0]),
            Line("command", ["YesNoWin", 32802]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32802, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_gl_ret"]),
        ])
        for idx_l, (_, l_tid, flgs) in enumerate(leg_tids):
            blk.extend([
                *_check_any_flags(flgs, f"lbl_gl_skip_{idx_l}"),
                *_msg_wait(l_tid),
                Line("label", [f"lbl_gl_skip_{idx_l}"]),
            ])
        blk.extend([
            Line("command", ["VMJump", "lbl_gl_ret"]),
            Line("label", ["lbl_gl_done"]),
            *_msg_wait(t_leg_done),
            Line("label", ["lbl_gl_ret"]),
            Line("command", ["VMReturn"]),
        ])
        sub_blocks.extend(blk)

    # Living Legend / World Leaders
    if wl_enabled:
        t_wl_btn = _t("Living Legend" if "living_legend" in goals_set else "World Leaders")
        req_champs = int(options.get("living_legend_champions_required", 4))
        t_wl_hdr = _t("World Leaders")
        t_wl_ov_btn = _t("Overview")
        t_wl_red_done = _t("Living Legend: COMPLETE![NextLine]You defeated Red in Nature Preserve!")
        t_wl_ov_perm = _t(f"Champions defeated: [c_100_#1_0]/{req_champs}.[NextLine]Nature Preserve Access: UNLOCKED!")
        t_wl_ov_noperm = _t(f"Champions defeated: [c_100_#1_0]/{req_champs}.[NextLine]Nature Preserve: LOCKED (need Permit).")
        menu_items.append((t_wl_btn, 3, "sub_goal_world_leaders"))

        reg_defs = [
            ("kanto", "Kanto", 2633, "Blue"),
            ("johto", "Johto", 2625, "Lance"),
            ("hoenn", "Hoenn", 2634, "Steven & Wallace"),
            ("sinnoh", "Sinnoh", 1976, "Cynthia"),
        ]
        reg_btn_tids = {rk: _t(rname) for rk, rname, _, _ in reg_defs}

        wl_blk: list[Line] = [
            Line("label", ["sub_goal_world_leaders"]),
            Line("command", ["StackPush", 32800]),
            Line("label", ["lbl_gwl_root"]),
            Line("command", ["MsgSystem", t_wl_hdr, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32812, 1, 32800]),
            Line("command", ["ListMenuAdd", t_wl_ov_btn, 65535, 1]),
            Line("command", ["ListMenuAdd", reg_btn_tids["kanto"], 65535, 2]),
            Line("command", ["ListMenuAdd", reg_btn_tids["johto"], 65535, 3]),
            Line("command", ["ListMenuAdd", reg_btn_tids["hoenn"], 65535, 4]),
            Line("command", ["ListMenuAdd", reg_btn_tids["sinnoh"], 65535, 5]),
            Line("command", ["ListMenuAdd", back_tid, 65535, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_exit"]),
            Line("command", ["WorkCmpConst", 32800, 5]),
            Line("command", ["VMJumpIf", 2, "lbl_gwl_exit"]),
            Line("command", ["WorkGet", 32812, 32800]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["WorkSub", 32812, 32801]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_overview"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_reg_kanto"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_reg_johto"]),
            Line("command", ["WorkCmpConst", 32800, 4]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_reg_hoenn"]),
            Line("command", ["WorkCmpConst", 32800, 5]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_reg_sinnoh"]),
            Line("label", ["lbl_gwl_exit"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
            # Overview
            Line("label", ["lbl_gwl_overview"]),
            Line("command", ["FlagGet", 2635, 32802]),
            Line("command", ["WorkCmpConst", 32802, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_gwl_red_done"]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for idx_c, (_, _, c_flag, _) in enumerate(reg_defs):
            wl_blk.extend([
                Line("command", ["FlagGet", c_flag, 32802]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 5, f"lbl_gwl_cno_{idx_c}"]),
                Line("command", ["WorkAdd", 32801, 1]),
                Line("label", [f"lbl_gwl_cno_{idx_c}"]),
            ])
        wl_blk.extend([
            Line("command", ["WordSetNumber", 0, 32801, 1]),
            Line("command", ["CheckItemBagNumber", 636, 1, 32802]),  # Permit
            Line("command", ["WorkCmpConst", 32802, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_gwl_noperm"]),
            *_msg_wait(t_wl_ov_perm),
            Line("command", ["VMJump", "lbl_gwl_root"]),
            Line("label", ["lbl_gwl_noperm"]),
            *_msg_wait(t_wl_ov_noperm),
            Line("command", ["VMJump", "lbl_gwl_root"]),
            Line("label", ["lbl_gwl_red_done"]),
            *_msg_wait(t_wl_red_done),
            Line("command", ["VMJump", "lbl_gwl_root"]),
        ])

        # Per-region sub-handlers
        for rk, rname, c_flag, cname in reg_defs:
            leaders = [WORLD_LEADER_BY_KEY[lk] for lk in REGION_LEADERS[rk]]
            t_r_all = _t(f"{rname}: 8/8 Gym Leaders beaten![NextLine]Champion {cname}: DEFEATED!")
            t_r_champ_open = _t(f"{rname}: 8/8 Gym Leaders beaten![NextLine]Champion {cname}: UNLOCKED!")
            t_r_prog = _t(f"{rname}: [c_100_#1_0]/8 Gym Leaders beaten.[NextLine]Show missing {rname} Leaders?")
            l_tids = []
            for ld in leaders:
                _la = ld.location_name.replace(f" - {ld.name} & Wallace", "").replace(f" - {ld.name}", "")
                if len(_la) > 34:
                    _la = ld.location_name.split(" - ")[0]
                l_tids.append((ld.flag_id, _t(f"Missing: {ld.name}[NextLine]({_la})")))

            wl_blk.extend([
                Line("label", [f"lbl_gwl_reg_{rk}"]),
                Line("command", ["WorkSetConst", 32801, 0]),
            ])
            for idx_ld, (lf_id, _) in enumerate(l_tids):
                wl_blk.extend([
                    Line("command", ["FlagGet", lf_id, 32802]),
                    Line("command", ["WorkCmpConst", 32802, 1]),
                    Line("command", ["VMJumpIf", 5, f"lbl_gwl_{rk}_no_{idx_ld}"]),
                    Line("command", ["WorkAdd", 32801, 1]),
                    Line("label", [f"lbl_gwl_{rk}_no_{idx_ld}"]),
                ])
            wl_blk.extend([
                Line("command", ["WorkCmpConst", 32801, 8]),
                Line("command", ["VMJumpIf", 4, f"lbl_gwl_{rk}_all8"]),
                Line("command", ["WordSetNumber", 0, 32801, 1]),
                Line("command", ["MsgSystem", t_r_prog, 0]),
                Line("command", ["YesNoWin", 32802]),
                Line("command", ["MsgSystemClose"]),
                Line("command", ["WorkCmpConst", 32802, 0]),
                Line("command", ["VMJumpIf", 5, "lbl_gwl_root"]),
            ])
            for idx_ld, (lf_id, l_tid) in enumerate(l_tids):
                wl_blk.extend([
                    Line("command", ["FlagGet", lf_id, 32802]),
                    Line("command", ["WorkCmpConst", 32802, 1]),
                    Line("command", ["VMJumpIf", 1, f"lbl_gwl_{rk}_sk_{idx_ld}"]),
                    *_msg_wait(l_tid),
                    Line("label", [f"lbl_gwl_{rk}_sk_{idx_ld}"]),
                ])
            wl_blk.extend([
                Line("command", ["VMJump", "lbl_gwl_root"]),
                Line("label", [f"lbl_gwl_{rk}_all8"]),
                Line("command", ["FlagGet", c_flag, 32802]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_gwl_{rk}_cdone"]),
                *_msg_wait(t_r_champ_open),
                Line("command", ["VMJump", "lbl_gwl_root"]),
                Line("label", [f"lbl_gwl_{rk}_cdone"]),
                *_msg_wait(t_r_all),
                Line("command", ["VMJump", "lbl_gwl_root"]),
            ])
        sub_blocks.extend(wl_blk)

    # TM/HM Hunt Goal
    if "tmhm_hunt" in goals_set:
        t_tm_btn = _t("TM/HM Hunt")
        tm_req = int(options.get("tmhm_hunt", 60))
        t_tm_done = _t(f"TM/HM Hunt: [c_100_#1_0]/{tm_req} TMs & HMs.[NextLine]Goal COMPLETE!")
        t_tm_prog = _t(f"TM/HM Hunt: [c_100_#1_0]/{tm_req} TMs & HMs[NextLine]collected.")
        menu_items.append((t_tm_btn, 4, "sub_goal_tmhm"))

        tm_ids = list(range(328, 426)) + [618, 619, 620]
        blk = [
            Line("label", ["sub_goal_tmhm"]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for idx_tm, iid in enumerate(tm_ids):
            blk.extend([
                Line("command", ["CheckItemBagNumber", iid, 1, 32802]),
                Line("command", ["WorkCmpConst", 32802, 1]),
                Line("command", ["VMJumpIf", 5, f"lbl_gtm_no_{idx_tm}"]),
                Line("command", ["WorkAdd", 32801, 1]),
                Line("label", [f"lbl_gtm_no_{idx_tm}"]),
            ])
        blk.extend([
            Line("command", ["WordSetNumber", 0, 32801, 3]),
            Line("command", ["WorkCmpConst", 32801, tm_req]),
            Line("command", ["VMJumpIf", 4, "lbl_gtm_done"]),
            *_msg_wait(t_tm_prog),
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_gtm_done"]),
            *_msg_wait(t_tm_done),
            Line("command", ["VMReturn"]),
        ])
        sub_blocks.extend(blk)

    # Top Trainers Goal
    if "top_trainers" in goals_set:
        t_tt_btn = _t("Top Trainers")
        tt_req = int(options.get("top_trainers_required", 5))
        tt_allowed_raw = options.get("top_trainers_allowed", [])
        tt_allowed = [str(x).casefold() for x in tt_allowed_raw] if isinstance(tt_allowed_raw, (list, set, tuple)) else []
        _TT_MAP: list[tuple[str, str, tuple[int, ...], int | None]] = [
            ("ghetsis", "Ghetsis (Giant Chasm)", (1865, 885), None),
            ("cynthia", "Cynthia (Undella Town)", (1976,), None),
            ("alder", "Alder (Floccesy Town)", (2102,), None),
            ("gamefreak_morimoto", "Morimoto (Castelia City)", (1660,), None),
            ("n", "N (N's Castle)", (2302, 2303, 2304, 2305), None),
            ("colress", "Colress (Plasma Frigate)", (2333,), None),
            ("league_rematch", "Champion Iris Rematch (League)", (2056, 2301), None),
            ("benga", "Benga (Black Tower / Treehollow)", (), 16708),
        ]
        active_tts = [row for row in _TT_MAP if (not tt_allowed or row[0] in tt_allowed)]
        t_tt_done = _t(f"Top Trainers: [c_100_#1_0]/{tt_req} defeated.[NextLine]Goal COMPLETE!")
        t_tt_prog = _t(f"Top Trainers: [c_100_#1_0]/{tt_req} defeated.[NextLine]Show remaining Top Trainers?")
        tt_tids = [(k, _t(f"Remaining: {lbl}"), flgs, v_id) for k, lbl, flgs, v_id in active_tts]
        menu_items.append((t_tt_btn, 5, "sub_goal_top_trainers"))

        blk = [
            Line("label", ["sub_goal_top_trainers"]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for idx_t, (_, _, flgs, v_id) in enumerate(tt_tids):
            if v_id is not None:
                blk.extend([
                    Line("command", ["WorkCmpConst", v_id, 1]),
                    Line("command", ["VMJumpIf", 4, f"lbl_gtt_hit_{idx_t}"]),
                    Line("command", ["VMJump", f"lbl_gtt_end_{idx_t}"]),
                ])
            else:
                blk.extend([
                    *_check_any_flags(flgs, f"lbl_gtt_hit_{idx_t}"),
                    Line("command", ["VMJump", f"lbl_gtt_end_{idx_t}"]),
                ])
            blk.extend([
                Line("label", [f"lbl_gtt_hit_{idx_t}"]),
                Line("command", ["WorkAdd", 32801, 1]),
                Line("label", [f"lbl_gtt_end_{idx_t}"]),
            ])
        blk.extend([
            Line("command", ["WordSetNumber", 0, 32801, 2]),
            Line("command", ["WorkCmpConst", 32801, tt_req]),
            Line("command", ["VMJumpIf", 4, "lbl_gtt_done"]),
            Line("command", ["MsgSystem", t_tt_prog, 0]),
            Line("command", ["YesNoWin", 32802]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32802, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_gtt_ret"]),
        ])
        for idx_t, (_, t_tid, flgs, v_id) in enumerate(tt_tids):
            if v_id is not None:
                blk.extend([
                    Line("command", ["WorkCmpConst", v_id, 1]),
                    Line("command", ["VMJumpIf", 4, f"lbl_gtt_skip_{idx_t}"]),
                ])
            else:
                blk.extend(_check_any_flags(flgs, f"lbl_gtt_skip_{idx_t}"))
            blk.extend([
                *_msg_wait(t_tid),
                Line("label", [f"lbl_gtt_skip_{idx_t}"]),
            ])
        blk.extend([
            Line("command", ["VMJump", "lbl_gtt_ret"]),
            Line("label", ["lbl_gtt_done"]),
            *_msg_wait(t_tt_done),
            Line("label", ["lbl_gtt_ret"]),
            Line("command", ["VMReturn"]),
        ])
        sub_blocks.extend(blk)

    root: list[Line] = [
        Line("label", ["sub_goal_info"]),
        Line("command", ["StackPush", 32800]),
        Line("label", ["lbl_ginfo_root"]),
        Line("command", ["MsgSystem", goal_hdr_tid, 2]),
        Line("command", ["ListMenuInitTR", 31, 1, 32811, 1, 32800]),
        *[Line("command", ["ListMenuAdd", tid, 65535, val]) for tid, val, _ in menu_items],
        Line("command", ["ListMenuAdd", back_tid, 65535, 0]),
        Line("command", ["ListMenuShow2"]),
        Line("command", ["MsgSystemClose"]),
    ]
    for _, val, sub_lbl in menu_items:
        root.extend([
            Line("command", ["WorkCmpConst", 32800, val]),
            Line("command", ["VMJumpIf", 1, f"lbl_ginfo_go_{val}"]),
        ])
    root.extend([
        Line("command", ["StackPop", 32800]),
        Line("command", ["VMReturn"]),
    ])
    for row_idx, (_, val, sub_lbl) in enumerate(menu_items):
        root.extend([
            Line("label", [f"lbl_ginfo_go_{val}"]),
            Line("command", ["WorkSetConst", 32811, row_idx]),
            Line("command", ["WorkSetConst", 32812, 0]),
            Line("command", ["VMCall", sub_lbl]),
            Line("command", ["VMJump", "lbl_ginfo_root"]),
        ])
    root.extend(sub_blocks)
    return goal_btn_tid, root


def apply_aptransceiver(rom: NintendoDSRom, options: dict[str, Any]) -> None:
    is_white2 = (b"IRDO" in rom.name or rom.name[8:10] == b"W2" or rom.idCode[:4] == b"IRDO")
    fly_data = _get_town_fly_data(is_white2)
    a003_data = rom.getFileByName("a/0/0/3")
    if a003_data is not None:
        a003 = NARC(a003_data)
        text_479 = decode(a003.files[479])

        insert_line(text_479, 0, 93, "APtransceiver")
        insert_line(text_479, 0, 94, "PC")
        insert_line(text_479, 0, 98, "Seasons")
        insert_line(text_479, 0, 99, "Which season would you like?")
        insert_line(text_479, 0, 100, "Spring")
        insert_line(text_479, 0, 101, "Summer")
        insert_line(text_479, 0, 102, "Autumn")
        insert_line(text_479, 0, 103, "Winter")
        insert_line(text_479, 0, 104, "Changed to Spring.")
        insert_line(text_479, 0, 105, "Changed to Summer.")
        insert_line(text_479, 0, 106, "Changed to Autumn.")
        insert_line(text_479, 0, 107, "Changed to Winter.")

        insert_line(text_479, 0, 170, "Days")
        insert_line(text_479, 0, 171, "Which day would you like?")
        insert_line(text_479, 0, 172, "Sunday")
        insert_line(text_479, 0, 173, "Monday")
        insert_line(text_479, 0, 174, "Tuesday")
        insert_line(text_479, 0, 175, "Wednesday")
        insert_line(text_479, 0, 176, "Thursday")
        insert_line(text_479, 0, 177, "Friday")
        insert_line(text_479, 0, 178, "Saturday")
        insert_line(text_479, 0, 180, "Changed to Sunday.")
        insert_line(text_479, 0, 181, "Changed to Monday.")
        insert_line(text_479, 0, 182, "Changed to Tuesday.")
        insert_line(text_479, 0, 183, "Changed to Wednesday.")
        insert_line(text_479, 0, 184, "Changed to Thursday.")
        insert_line(text_479, 0, 185, "Changed to Friday.")
        insert_line(text_479, 0, 186, "Changed to Saturday.")

        insert_line(text_479, 0, 120, "Field Moves")
        insert_line(text_479, 0, 121, "Check Log")
        insert_line(text_479, 0, 122, "Level Cap")
        insert_line(text_479, 0, 123, "Close")
        insert_line(text_479, 0, 124, "Teleport")
        insert_line(text_479, 0, 125, "Dig")
        insert_line(text_479, 0, 126, "Fly")
        insert_line(text_479, 0, 127, "Modifiers")
        insert_line(text_479, 0, 212, "Flash")

        insert_line(text_479, 0, 133, "It can't be used here.")
        insert_line(text_479, 0, 134, "Where would you like to fly?")

        town_names = {
            135: "Aspertia City",
            136: "Floccesy Town",
            137: "Virbank City",
            138: "Castelia City",
            139: "Nimbasa City",
            140: "Driftveil City",
            141: "Mistralton City",
            142: "Lentimas Town",
            143: "Opelucid City",
            144: "Lacunosa Town",
            145: "Undella Town",
            146: "Humilau City",
            147: "Pokémon League",
            148: "Striaton City",
            149: "Nacrene City",
            270: "Pokéstar Studios",
            271: "PWT",
            272: "Victory Road",
            273: "Icirrus City",
            274: "White Forest" if is_white2 else "Black City",
            275: "Accumula Town",
            276: "Nuvema Town",
            277: "Anville Town",
        }
        for _, _, text_id, _ in fly_data:
            insert_line(text_479, 0, text_id, town_names[text_id])

        insert_line(text_479, 0, 150, "Your current level cap is [c_100_#1_0].")
        insert_line(text_479, 0, 151, "Recent items received:[NextLine]- [c_109_#1_0]")
        insert_line(text_479, 0, 152, "No new items logged since last opened.")
        insert_line(text_479, 0, 153, "Recent items received:[NextLine]- [c_109_#1_0][Scroll][NextLine]- [c_109_#1_1]")
        insert_line(text_479, 0, 154, "Recent items received:[NextLine]- [c_109_#1_0][Scroll][NextLine]- [c_109_#1_1][Scroll][NextLine]- [c_109_#1_2]")
        insert_line(text_479, 0, 155, "Recent items received:[NextLine]- [c_109_#1_0][Scroll][NextLine]- [c_109_#1_1][Scroll][NextLine]- [c_109_#1_2][Scroll][NextLine]- [c_109_#1_3]")
        insert_line(text_479, 0, 156, "Recent items received:[NextLine]- [c_109_#1_0][Scroll][NextLine]- [c_109_#1_1][Scroll][NextLine]- [c_109_#1_2][Scroll][NextLine]- [c_109_#1_3][Scroll][NextLine]- [c_109_#1_4]")

        insert_line(text_479, 0, 160, "Catch Rate Multiplier: [c_100_#1_0]x")
        insert_line(text_479, 0, 161, "EXP Multiplier: [c_100_#1_0]x")
        insert_line(text_479, 0, 162, "+1")
        insert_line(text_479, 0, 163, "+5")
        insert_line(text_479, 0, 164, "-1")
        insert_line(text_479, 0, 165, "-5")
        insert_line(text_479, 0, 166, "Cancel")
        insert_line(text_479, 0, 167, "Catch Rate")
        insert_line(text_479, 0, 168, "EXP Rate")
        insert_line(text_479, 0, 187, "Blind Trainers: OFF")
        insert_line(text_479, 0, 188, "Hold A Turbo: OFF")
        insert_line(text_479, 0, 189, "Log Filter")
        insert_line(text_479, 0, 190, "Trainers will not battle on sight.")
        insert_line(text_479, 0, 191, "Trainers will battle on sight.")
        insert_line(text_479, 0, 192, "Holding A advances text rapidly.")
        insert_line(text_479, 0, 193, "Holding A advances text normally.")
        insert_line(text_479, 0, 194, "Current Log: Progression Only")
        insert_line(text_479, 0, 195, "Current Log: Progression + Useful")
        insert_line(text_479, 0, 196, "Current Log: All Checks")
        insert_line(text_479, 0, 197, "Catch Rate: 100% Guaranteed")
        insert_line(text_479, 0, 198, "Select EXP Multiplier:")
        insert_line(text_479, 0, 199, "Select Catch Multiplier:")
        insert_line(text_479, 0, 200, "1x")
        insert_line(text_479, 0, 201, "2x")
        insert_line(text_479, 0, 202, "3x")
        insert_line(text_479, 0, 203, "5x")
        insert_line(text_479, 0, 204, "10x")
        insert_line(text_479, 0, 205, "Guaranteed")
        insert_line(text_479, 0, 206, "Progression Only")
        insert_line(text_479, 0, 207, "Progression + Useful")
        insert_line(text_479, 0, 208, "All Checks")
        insert_line(text_479, 0, 210, "Blind Trainers: ON")
        insert_line(text_479, 0, 211, "Hold A Turbo: ON")
        insert_line(text_479, 0, 250, "Auto Run: OFF")
        insert_line(text_479, 0, 251, "Auto Run: ON")
        insert_line(text_479, 0, 252, "Running Shoes are toggled automatically.")
        insert_line(text_479, 0, 253, "Hold B to use Running Shoes.")
        insert_line(text_479, 0, 254, "Guaranteed Escape: OFF")
        insert_line(text_479, 0, 255, "Guaranteed Escape: ON")
        insert_line(text_479, 0, 256, "Fleeing from wild battles always succeeds.")
        insert_line(text_479, 0, 257, "Fleeing from wild battles uses normal odds.")
        insert_line(text_479, 0, 258, "Fast Fishing: OFF")
        insert_line(text_479, 0, 259, "Fast Fishing: ON")
        insert_line(text_479, 0, 260, "Fishing bites occur quickly.")
        insert_line(text_479, 0, 261, "Fishing uses normal timing and bite rates.")
        insert_line(text_479, 0, 262, "Bike Everywhere: OFF")
        insert_line(text_479, 0, 263, "Bike Everywhere: ON")
        insert_line(text_479, 0, 264, "Bicycle can be ridden indoors.")
        insert_line(text_479, 0, 265, "Bicycle follows normal area restrictions.")
        insert_line(text_479, 0, 266, "Perma Repel: OFF")
        insert_line(text_479, 0, 267, "Perma Repel: ON")
        insert_line(text_479, 0, 268, "Wild encounters are disabled.")
        insert_line(text_479, 0, 269, "Wild encounters occur normally.")

        insert_line(text_479, 0, 280, "Unova Link")
        insert_line(text_479, 0, 281, "Which Underground Ruins chamber?")
        insert_line(text_479, 0, 282, "Rock Peak Chamber")
        insert_line(text_479, 0, 283, "Iron Chamber")
        insert_line(text_479, 0, 284, "Iceberg Chamber")
        insert_line(text_479, 0, 285, "Chamber set to Rock Peak (Regirock).")
        insert_line(text_479, 0, 286, "Chamber set to Iron (Registeel).")
        insert_line(text_479, 0, 287, "Chamber set to Iceberg (Regice).")
        insert_line(text_479, 0, 288, "Catch Rate: [c_100_#1_0].[c_100_#1_1]x")
        insert_line(text_479, 0, 289, "EXP Multiplier: [c_100_#1_0].[c_100_#1_1]x")
        insert_line(text_479, 0, 290, "Custom")
        insert_line(text_479, 0, 291, "0x")
        insert_line(text_479, 0, 292, "Invalid value! Enter 0 to 100[NextLine](max 4 digits total, up to 3 dp).")
        insert_line(text_479, 0, 293, "Catch Rate: [c_100_#1_0].0[c_100_#1_1]x")
        insert_line(text_479, 0, 294, "Catch Rate: [c_100_#1_0].00[c_100_#1_1]x")
        insert_line(text_479, 0, 295, "EXP Multiplier: [c_100_#1_0].0[c_100_#1_1]x")
        insert_line(text_479, 0, 296, "EXP Multiplier: [c_100_#1_0].00[c_100_#1_1]x")
        insert_line(text_479, 0, 297, "Shiny Rate")
        insert_line(text_479, 0, 298, "Shiny Rate: [c_100_#1_0]x")
        insert_line(text_479, 0, 299, "Shiny Rate: Guaranteed")
        insert_line(text_479, 0, 300, "1x (1/8192)")
        insert_line(text_479, 0, 301, "2x (1/4096)")
        insert_line(text_479, 0, 302, "16x (1/512)")
        insert_line(text_479, 0, 303, "64x (1/128)")
        insert_line(text_479, 0, 304, "256x (1/32)")
        insert_line(text_479, 0, 305, "Guaranteed")

        insert_line(text_479, 0, 310, "Exp. All")
        insert_line(text_479, 0, 313, "Back")
        insert_line(text_479, 0, 380, "World State")
        insert_line(text_479, 0, 381, "AP Info")
        insert_line(text_479, 0, 382, "EXP & Levelling")
        insert_line(text_479, 0, 383, "Overworld & Catch")
        insert_line(text_479, 0, 384, "Battle & Text")
        insert_line(text_479, 0, 385, "Party & Care")
        insert_line(text_479, 0, 386, "Audio")
        insert_line(text_479, 0, 387, "Invalid value! Enter a whole number[NextLine]from 0 to 100.")
        insert_line(text_479, 0, 388, "Invalid value! Enter a whole number[NextLine]from 1 to 8192.")
        insert_line(text_479, 0, 314, "Exp. All: OFF")
        insert_line(text_479, 0, 315, "Exp. All: [c_100_#1_0]%")
        insert_line(text_479, 0, 316, "0% (OFF)")
        insert_line(text_479, 0, 317, "25%")
        insert_line(text_479, 0, 318, "50%")
        insert_line(text_479, 0, 319, "75%")
        insert_line(text_479, 0, 364, "100%")

        qol_toggle_texts = [
            (320, "Instant Text: OFF", "Instant Text: ON", "Dialogue and text display instantly.", "Dialogue displays at normal speed."),
            (324, "Universal TM/HM: OFF", "Universal TM/HM: ON", "All Pokémon can learn any TM or HM.", "TM and HM compatibility is normal."),
            (328, "Max Friendship: OFF", "Max Friendship: ON", "New Pokémon join with max friendship.", "New Pokémon join with normal friendship."),
            (332, "Fast Eggs: OFF", "Fast Eggs: ON", "Day Care eggs generate and hatch in 1 cycle.", "Day Care eggs generate and hatch normally."),
            (336, "Skip Nicknames: OFF", "Skip Nicknames: ON", "Nickname prompt on catch is skipped.", "Nickname prompt on catch is enabled."),
            (340, "Skip Dex Reg.: OFF", "Skip Dex Reg.: ON", "Pokédex registration screen is skipped.", "Pokédex registration screen is shown."),
            (344, "More Uncaught: OFF", "More Uncaught: ON", "Caught wild rolls reroll once.", "Wild encounters roll normally."),
            (348, "Fast HP/EXP Bars: OFF", "Fast HP/EXP Bars: ON", "Battle HP and EXP bars update instantly.", "Battle HP and EXP bars animate normally."),
            (352, "No Surf/Bike BGM: OFF", "No Surf/Bike BGM: ON", "Area music continues while surfing/biking.", "Surf and Bike music plays normally."),
            (356, "Low HP Music: OFF", "Low HP Music: ON", "Low HP battle music is enabled.", "Low HP battle music is muted."),
            (360, "Gym Final Music: OFF", "Gym Final Music: ON", "Gym Leader final Pokémon music is enabled.", "Gym Leader final Pokémon music is muted."),
            (365, "Capture EXP: OFF", "Capture EXP: ON", "Catching wild Pokémon awards EXP.", "Catching wild Pokémon gives no EXP."),
            (369, "Short Fanfares: OFF", "Short Fanfares: ON", "Item fanfare wait delays are skipped.", "Item fanfares play at normal length."),
            (390, "Fast Level Up: OFF", "Fast Level Up: ON", "Popups skipped; Candy: L=+5, R=cap.", "Level-up popups and Rare Candies work normally."),
            (430, "Skip Evolution: OFF", "Skip Evolution: ON", "Evolution animations will be skipped.", "Evolution animations will play normally."),
            (394, "Skip Move Confirms: OFF", "Skip Move Confirms: ON", "Second move-learn confirmations are skipped.", "Second move-learn confirmations are shown."),
            (401, "Auto-Scale Mons: OFF", "Auto-Scale Mons: ON", "New Pokémon auto-scale to the level cap.", "New Pokémon keep their original levels."),
            (450, "Auto Dowsing: OFF", "Auto Dowsing: ON", "Dowsing Machine activates automatically.", "Dowsing Machine works normally."),
        ]
        for base_tid, t_off, t_on, m_on, m_off in qol_toggle_texts:
            insert_line(text_479, 0, base_tid + 0, t_off)
            insert_line(text_479, 0, base_tid + 1, t_on)
            insert_line(text_479, 0, base_tid + 2, m_on)
            insert_line(text_479, 0, base_tid + 3, m_off)

        insert_line(text_479, 0, 398, "Move Reminder")
        insert_line(text_479, 0, 399, "An Egg can't remember any moves!")
        insert_line(text_479, 0, 400, "There are no moves for this Pokémon[NextLine]to remember.")
        insert_line(text_479, 0, 405, "Back Sprite")
        insert_line(text_479, 0, 406, "Random (ON)")
        insert_line(text_479, 0, 407, "Default (OFF)")
        insert_line(text_479, 0, 408, "Hero")
        insert_line(text_479, 0, 409, "Ninja")
        insert_line(text_479, 0, 410, "Scientist")
        insert_line(text_479, 0, 411, "Royalty")
        insert_line(text_479, 0, 412, "UDF")
        insert_line(text_479, 0, 413, "Casual")
        insert_line(text_479, 0, 414, "Back sprite set to Random.")
        insert_line(text_479, 0, 415, "Back sprite set to Default.")
        insert_line(text_479, 0, 416, "Back sprite costume updated!")
        insert_line(text_479, 0, 417, "Services")
        insert_line(text_479, 0, 418, "Move Deleter")
        insert_line(text_479, 0, 419, "Name Rater")
        insert_line(text_479, 0, 420, "This Pokémon only knows one move!")
        insert_line(text_479, 0, 421, "Move deleted!")
        insert_line(text_479, 0, 422, "An Egg can't be renamed!")
        insert_line(text_479, 0, 423, "Random Music")
        insert_line(text_479, 0, 424, "Vanilla: OFF")
        insert_line(text_479, 0, 425, "Vanilla: ON")
        insert_line(text_479, 0, 426, "By Category: OFF")
        insert_line(text_479, 0, 427, "By Category: ON")
        insert_line(text_479, 0, 428, "All: OFF")
        insert_line(text_479, 0, 429, "All: ON")
        bs_toggle_texts = [
            (434, "Random: OFF", "Random: ON"),
            (436, "Default: OFF", "Default: ON"),
            (438, "Hero: OFF", "Hero: ON"),
            (440, "Ninja: OFF", "Ninja: ON"),
            (442, "Scientist: OFF", "Scientist: ON"),
            (444, "Royalty: OFF", "Royalty: ON"),
            (446, "UDF: OFF", "UDF: ON"),
            (448, "Casual: OFF", "Casual: ON"),
        ]
        for base_tid, t_off, t_on in bs_toggle_texts:
            insert_line(text_479, 0, base_tid, t_off)
            insert_line(text_479, 0, base_tid + 1, t_on)

        special_log_names = {
            220: "Basic Badge", 221: "Toxic Badge", 222: "Insect Badge", 223: "Bolt Badge",
            224: "Quake Badge", 225: "Jet Badge", 226: "Legend Badge", 227: "Wave Badge",
            230: "Spring", 231: "Summer", 232: "Autumn", 233: "Winter",
            240: "Sunday", 241: "Monday", 242: "Tuesday", 243: "Wednesday",
            244: "Thursday", 245: "Friday", 246: "Saturday",
            247: "Iron Key", 248: "Iceberg Key", 249: "Level Cap Upgrade",
        }
        for tid, label in special_log_names.items():
            insert_line(text_479, 0, tid, f"Recent items received:[NextLine]- {label}")

        goal_btn_tid, sub_goal_info = _build_goal_info_menu(text_479, options)

        a003.files[479] = encode(text_479)
        rom.setFileByName("a/0/0/3", a003.save())

    # Custom data entry prompt on unused NameIn mode 4 (Pal Pad friend name: plain 7-char keyboard, no emotes)
    a002_data = rom.getFileByName("a/0/0/2")
    if a002_data is not None:
        a002 = NARC(a002_data)
        if len(a002.files) > 101:
            t101 = decode(a002.files[101])
            insert_line(t101, 0, 4, "Enter value (max 4 digits):[NextLine]0-100 (or 1-8192 for Shiny Rate).")
            a002.files[101] = encode(t101)
            rom.setFileByName("a/0/0/2", a002.save())

    a012_data = rom.getFileByName("a/0/1/2")
    outdoor_zids: list[int] = []
    cave_zids: list[int] = []
    dark_zids: list[int] = []
    if a012_data is not None:
        a012 = NARC(a012_data)
        z_bytes = a012.files[0]
        for zid in range(len(z_bytes) // 48):
            entry = z_bytes[zid * 48 : (zid + 1) * 48]
            if entry[31] & 0x20:
                outdoor_zids.append(zid)
            if entry[31] & 0x10:
                cave_zids.append(zid)
            if (entry[31] & 0x10) or entry[27] == 12 or (241 <= zid <= 248):
                dark_zids.append(zid)

    a056_data = rom.getFileByName("a/0/5/6")
    if a056_data is not None:
        a056 = NARC(a056_data)
        s1244 = disassemble(a056.files[1244])

        sub6_idx = s1244.find_label("sub6")
        lbl1_8_idx = s1244.find_label("lbl1_8")
        if sub6_idx != -1 and lbl1_8_idx != -1:
            msg_idx = -1
            for i in range(sub6_idx, lbl1_8_idx):
                if s1244.lines[i].type == "command" and s1244.lines[i].parts == ["MsgSystem", 14, 2]:
                    msg_idx = i
                    break
            if msg_idx != -1:
                s1244.lines[msg_idx + 1 : lbl1_8_idx] = [Line("command", ["VMJump", "lbl1_8"])]

        s1244.script_links[1] = "scr1"

        lc_type_opt = int(options.get("level_cap_type", 0))
        has_level_cap = lc_type_opt != 0

        new_scr1: list[Line] = [
            Line("label", ["scr1"]),
            Line("command", ["StorePartyCountMore", 32800, 0]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_phone_exit"]),
            Line("command", ["FieldGetZoneID", 32800]),
            Line("command", ["WorkCmpConst", 32800, 428]),
            Line("command", ["VMJumpIf", 1, "lbl_check_starter_flag"]),
            Line("command", ["VMJump", "lbl_phone_ok"]),
            Line("label", ["lbl_check_starter_flag"]),
            Line("command", ["FlagGet", 2401, 32800]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_phone_ok"]),
            Line("label", ["lbl_phone_exit"]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["lbl_phone_ok"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["WorkSetConst", 32800, 0]),
            Line("command", ["WorkSetConst", 32809, 0]),  # root cursor
            Line("command", ["WorkSetConst", 32813, 0]),  # bgm dirty flag
            Line("command", ["WorkCmpConst", 16814, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_root_repel_inited"]),
            Line("command", ["WorkSetConst", 16814, 1 if bool(options.get("perma_repel", options.get("infinite_repels", False))) else 2]),
            Line("label", ["lbl_root_repel_inited"]),
            Line("label", ["lbl_root_menu"]),
            Line("command", ["MsgSystem", 93, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32809, 1, 32800]),
            Line("command", ["ListMenuAdd", 94, 65535, 1]),
            Line("command", ["ListMenuAdd", 120, 65535, 2]),
            Line("command", ["ListMenuAdd", 417, 65535, 6]),
            Line("command", ["ListMenuAdd", 380, 65535, 3]),
            Line("command", ["ListMenuAdd", 381, 65535, 4]),
            Line("command", ["ListMenuAdd", 127, 65535, 5]),
            Line("command", ["WorkCmpConst", 16814, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_root_repel_on"]),
            Line("command", ["ListMenuAdd", 266, 65535, 7]),
            Line("command", ["VMJump", "lbl_root_repel_done"]),
            Line("label", ["lbl_root_repel_on"]),
            Line("command", ["ListMenuAdd", 267, 65535, 7]),
            Line("label", ["lbl_root_repel_done"]),
            Line("command", ["ListMenuAdd", 123, 65535, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_pc"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_travel"]),
            Line("command", ["WorkCmpConst", 32800, 6]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_services"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_world_state"]),
            Line("command", ["WorkCmpConst", 32800, 4]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_ap_info"]),
            Line("command", ["WorkCmpConst", 32800, 5]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_modifiers"]),
            Line("command", ["WorkCmpConst", 32800, 7]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_repel"]),
            Line("command", ["WorkCmpConst", 32813, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_phone_close_nobgm"]),
            Line("command", ["MapChangeFlyWarp", 9, 0]),
            Line("label", ["lbl_phone_close_nobgm"]),
            Line("command", ["WorkSetConst", 32800, 0]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["lbl_menu_repel"]),
            Line("command", ["WorkSetConst", 32809, 6]),
            Line("command", ["WorkCmpConst", 16814, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_menu_repel_off"]),
            Line("command", ["WorkSetConst", 16814, 1]),
            Line("command", ["VMJump", "lbl_root_menu"]),
            Line("label", ["lbl_menu_repel_off"]),
            Line("command", ["WorkSetConst", 16814, 2]),
            Line("command", ["VMJump", "lbl_root_menu"]),

            Line("label", ["lbl_menu_pc"]),
            Line("command", ["WorkSetConst", 32809, 0]),
            Line("command", ["VMCall", "sub6"]),
            Line("command", ["VMJump", "lbl_root_menu"]),

            Line("label", ["lbl_menu_travel"]),
            Line("command", ["WorkSetConst", 32809, 1]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_travel"]),
            Line("command", ["VMJump", "lbl_root_menu"]),

            Line("label", ["lbl_menu_world_state"]),
            Line("command", ["WorkSetConst", 32809, 3]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_world_state"]),
            Line("command", ["VMJump", "lbl_root_menu"]),

            Line("label", ["lbl_menu_ap_info"]),
            Line("command", ["WorkSetConst", 32809, 4]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_ap_info"]),
            Line("command", ["VMJump", "lbl_root_menu"]),

            Line("label", ["lbl_menu_modifiers"]),
            Line("command", ["WorkSetConst", 32809, 5]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_modifiers"]),
            Line("command", ["VMJump", "lbl_root_menu"]),
            Line("label", ["lbl_menu_services"]),
            Line("command", ["WorkSetConst", 32809, 2]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_services"]),
            Line("command", ["VMJump", "lbl_root_menu"]),
        ]

        sub_services: list[Line] = [
            Line("label", ["sub_services"]),
            Line("command", ["StackPush", 32800]),
            Line("label", ["lbl_services_menu"]),
            Line("command", ["MsgSystem", 417, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32810, 1, 32800]),
            Line("command", ["ListMenuAdd", 398, 65535, 1]),  # Move Reminder
            Line("command", ["ListMenuAdd", 418, 65535, 2]),  # Move Deleter
            Line("command", ["ListMenuAdd", 419, 65535, 3]),  # Name Rater
            Line("command", ["ListMenuAdd", 313, 65535, 0]),  # Back
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_svc_exit"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 2, "lbl_svc_exit"]),
            Line("command", ["WorkGet", 32810, 32800]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["WorkSub", 32810, 32801]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_svc_reminder"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_svc_deleter"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 1, "lbl_svc_namerater"]),
            Line("label", ["lbl_svc_exit"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),

            # Move Reminder (free, no Heart Scale)
            Line("label", ["lbl_svc_reminder"]),
            Line("command", ["WorkSetConst", 32801, 0]),
            Line("command", ["OpenChoosePokemonMenu", 0, 32801, 32802, 0]),
            Line("command", ["WorkCmpConst", 32801, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_services_menu"]),
            Line("command", ["StorePartyNotEgg", 32803, 32802]),
            Line("command", ["WorkCmpConst", 32803, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mr_not_egg"]),
            Line("command", ["MsgSystem", 399, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_services_menu"]),
            Line("label", ["lbl_mr_not_egg"]),
            Line("command", ["MoveReminderCheckPkm", 32803, 32802]),
            Line("command", ["WorkCmpConst", 32803, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mr_none"]),
            Line("command", ["MoveReminderCallMoveSelect", 32803, 32802]),
            Line("command", ["VMJump", "lbl_services_menu"]),
            Line("label", ["lbl_mr_none"]),
            Line("command", ["MsgSystem", 400, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_services_menu"]),

            # Move Deleter
            Line("label", ["lbl_svc_deleter"]),
            Line("command", ["WorkSetConst", 32801, 0]),
            Line("command", ["OpenChoosePokemonMenu", 0, 32801, 32802, 0]),
            Line("command", ["WorkCmpConst", 32801, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_services_menu"]),
            Line("command", ["StorePartyNotEgg", 32803, 32802]),
            Line("command", ["WorkCmpConst", 32803, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_md_not_egg"]),
            Line("command", ["MsgSystem", 399, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_services_menu"]),
            Line("label", ["lbl_md_not_egg"]),
            Line("command", ["PokePartyGetMoveCount", 32803, 32802]),
            Line("command", ["WorkCmpConst", 32803, 2]),
            Line("command", ["VMJumpIf", 0, "lbl_md_one_move"]),
            Line("command", ["WorkSetConst", 32804, 0]),
            Line("command", ["CallPokeMoveReplace", 32804, 32805, 32802, 0]),
            Line("command", ["WorkCmpConst", 32804, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_services_menu"]),
            Line("command", ["PokePartyLearnMove", 32802, 32805, 0]),
            Line("command", ["MsgSystem", 421, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_services_menu"]),
            Line("label", ["lbl_md_one_move"]),
            Line("command", ["MsgSystem", 420, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_services_menu"]),

            # Name Rater
            Line("label", ["lbl_svc_namerater"]),
            Line("command", ["WorkSetConst", 32801, 0]),
            Line("command", ["OpenChoosePokemonMenu", 0, 32801, 32802, 0]),
            Line("command", ["WorkCmpConst", 32801, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_services_menu"]),
            Line("command", ["StorePartyNotEgg", 32803, 32802]),
            Line("command", ["WorkCmpConst", 32803, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_nr_not_egg"]),
            Line("command", ["MsgSystem", 422, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_services_menu"]),
            Line("label", ["lbl_nr_not_egg"]),
            Line("command", ["CallPokeNameInput", 32803, 32802, 1]),
            Line("command", ["VMJump", "lbl_services_menu"]),
        ]

        sub_world_state: list[Line] = [
            Line("label", ["sub_world_state"]),
            Line("command", ["StackPush", 32800]),
            Line("label", ["lbl_ws_root"]),
            Line("command", ["MsgSystem", 380, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32810, 1, 32800]),
            Line("command", ["FlagGet", 3040, 32801]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_ws_add_seasons"]),
            Line("command", ["VMJump", "lbl_ws_skip_seasons"]),
            Line("label", ["lbl_ws_add_seasons"]),
            Line("command", ["ListMenuAdd", 98, 65535, 1]),   # Seasons
            Line("label", ["lbl_ws_skip_seasons"]),
            Line("command", ["ListMenuAdd", 170, 65535, 2]),  # Days
            Line("command", ["ListMenuAdd", 280, 65535, 3]),  # Unova Link
            Line("command", ["ListMenuAdd", 313, 65535, 0]),  # Back
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_ws_seasons"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_ws_days"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 1, "lbl_ws_unova_link"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_ws_seasons"]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_seasons_menu"]),
            Line("command", ["VMJump", "lbl_ws_root"]),
            Line("label", ["lbl_ws_days"]),
            Line("command", ["FlagGet", 3040, 32810]),
            Line("command", ["VMCall", "sub_days_menu"]),
            Line("command", ["VMJump", "lbl_ws_root"]),
            Line("label", ["lbl_ws_unova_link"]),
            Line("command", ["FlagGet", 3040, 32810]),
            Line("command", ["WorkAdd", 32810, 1]),
            Line("command", ["VMCall", "sub_chambers_menu"]),
            Line("command", ["VMJump", "lbl_ws_root"]),
        ]

        sub_ap_info: list[Line] = [
            Line("label", ["sub_ap_info"]),
            Line("command", ["StackPush", 32800]),
            Line("label", ["lbl_apinfo_root"]),
            Line("command", ["MsgSystem", 381, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32810, 1, 32800]),
            Line("command", ["ListMenuAdd", 121, 65535, 1]),  # Check Log
            Line("command", ["ListMenuAdd", 189, 65535, 2]),  # Log Filter
            Line("command", ["ListMenuAdd", goal_btn_tid, 65535, 4]),  # Goal Info
            *([Line("command", ["ListMenuAdd", 122, 65535, 3])] if has_level_cap else []),  # Level Cap
            Line("command", ["ListMenuAdd", 313, 65535, 0]),  # Back
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_apinfo_check_log"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_apinfo_log_filter"]),
            Line("command", ["WorkCmpConst", 32800, 4]),
            Line("command", ["VMJumpIf", 1, "lbl_apinfo_goal_info"]),
            *([
                Line("command", ["WorkCmpConst", 32800, 3]),
                Line("command", ["VMJumpIf", 1, "lbl_apinfo_level_cap"]),
            ] if has_level_cap else []),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_apinfo_check_log"]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_check_log"]),
            Line("command", ["VMJump", "lbl_apinfo_root"]),
            Line("label", ["lbl_apinfo_log_filter"]),
            Line("command", ["WorkSetConst", 32810, 1]),
            Line("command", ["VMCall", "sub_log_filter"]),
            Line("command", ["VMJump", "lbl_apinfo_root"]),
            Line("label", ["lbl_apinfo_goal_info"]),
            Line("command", ["WorkSetConst", 32810, 2]),
            Line("command", ["WorkSetConst", 32811, 0]),
            Line("command", ["VMCall", "sub_goal_info"]),
            Line("command", ["VMJump", "lbl_apinfo_root"]),
            *([
                Line("label", ["lbl_apinfo_level_cap"]),
                Line("command", ["WorkSetConst", 32810, 3]),
                Line("command", ["VMCall", "sub_level_cap"]),
                Line("command", ["VMJump", "lbl_apinfo_root"]),
            ] if has_level_cap else []),
        ]

        sub_log_filter: list[Line] = [
            Line("label", ["sub_log_filter"]),
            Line("command", ["StackPush", 32800]),
            Line("command", ["WorkCmpConst", 16791, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_filter_disp_0"]),
            Line("command", ["WorkCmpConst", 16791, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_filter_disp_1"]),
            Line("command", ["MsgSystem", 196, 0]),
            Line("command", ["VMJump", "lbl_filter_menu"]),
            Line("label", ["lbl_filter_disp_0"]),
            Line("command", ["MsgSystem", 194, 0]),
            Line("command", ["VMJump", "lbl_filter_menu"]),
            Line("label", ["lbl_filter_disp_1"]),
            Line("command", ["MsgSystem", 195, 0]),
            Line("label", ["lbl_filter_menu"]),
            Line("command", ["ListMenuInitTR", 31, 1, 0, 1, 32800]),
            Line("command", ["ListMenuAdd", 206, 65535, 0]),   # Progression Only
            Line("command", ["ListMenuAdd", 207, 65535, 1]),   # Progression + Useful
            Line("command", ["ListMenuAdd", 208, 65535, 2]),   # All Checks
            Line("command", ["ListMenuAdd", 166, 65535, 99]),  # Cancel
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 2, "lbl_filter_done"]),
            Line("command", ["WorkSet", 16791, 32800]),
            Line("label", ["lbl_filter_done"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
        ]

        sub_travel: list[Line] = [
            Line("label", ["sub_travel"]),
            Line("command", ["MsgSystem", 120, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32810, 1, 32784]),
            Line("command", ["ListMenuAdd", 124, 65535, 1]),  # Teleport
            Line("command", ["ListMenuAdd", 125, 65535, 2]),  # Dig
            Line("command", ["CheckItemBagNumber", 421, 1, 32800]),  # HM02 Fly
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_travel_no_fly"]),
            Line("command", ["ListMenuAdd", 126, 65535, 3]),  # Fly
            Line("label", ["lbl_travel_no_fly"]),
            Line("command", ["CheckItemBagNumber", 397, 1, 32800]),  # TM70 Flash
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 5, "lbl_travel_no_flash"]),
            Line("command", ["ListMenuAdd", 212, 65535, 4]),  # Flash
            Line("label", ["lbl_travel_no_flash"]),
            Line("command", ["ListMenuAdd", 166, 65535, 0]),  # Cancel
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32784, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_travel_tp"]),
            Line("command", ["WorkCmpConst", 32784, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_travel_dig"]),
            Line("command", ["WorkCmpConst", 32784, 3]),
            Line("command", ["VMJumpIf", 1, "lbl_travel_fly"]),
            Line("command", ["WorkCmpConst", 32784, 4]),
            Line("command", ["VMJumpIf", 1, "lbl_travel_flash"]),
            Line("command", ["VMReturn"]),

            Line("label", ["lbl_travel_flash"]),
            Line("command", ["CheckItemBagNumber", 421, 1, 32810]),
            Line("command", ["WorkAdd", 32810, 2]),
            Line("command", ["VMCall", "sub_check_dark"]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_flash_exec"]),
            Line("command", ["MsgSystem", 133, 2]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "sub_travel"]),

            Line("label", ["lbl_flash_exec"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["MapChangeFlyWarp", 2]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["lbl_travel_tp"]),
            Line("command", ["WorkSetConst", 32810, 0]),
            Line("command", ["VMCall", "sub_check_outdoors"]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_tp_exec"]),
            Line("command", ["MsgSystem", 133, 2]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "sub_travel"]),

            Line("label", ["lbl_tp_exec"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["MapChangeFlyWarp", 0]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["lbl_travel_dig"]),
            Line("command", ["WorkSetConst", 32810, 1]),
            Line("command", ["VMCall", "sub_check_caves"]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_dig_exec"]),
            Line("command", ["MsgSystem", 133, 2]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "sub_travel"]),

            Line("label", ["lbl_dig_exec"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["VMSleep", 8]),
            Line("command", ["MapChangeFlyWarp", 1]),
            Line("command", ["RTFinishSubEvents"]),
            Line("command", ["ActorUnlockAll"]),
            Line("command", ["VMHalt"]),

            Line("label", ["lbl_travel_fly"]),
            Line("command", ["WorkSetConst", 32810, 2]),
            Line("command", ["VMCall", "sub_check_outdoors"]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_fly_exec"]),
            Line("command", ["MsgSystem", 133, 2]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "sub_travel"]),

            Line("label", ["lbl_fly_exec"]),
            Line("command", ["MsgSystem", 134, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 0, 1, 32808]),
        ]

        for town_id, flag_id, text_id, _ in fly_data:
            sub_travel.extend([
                Line("command", ["FlagGet", flag_id, 32800]),
                Line("command", ["WorkCmpConst", 32800, 0]),
                Line("command", ["VMJumpIf", 1, f"lbl_fly_skip_{town_id}"]),
                Line("command", ["ListMenuAdd", text_id, 65535, town_id]),
                Line("label", [f"lbl_fly_skip_{town_id}"]),
            ])

        sub_travel.extend([
            Line("command", ["ListMenuAdd", 166, 65535, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32808, 0]),
            Line("command", ["VMJumpIf", 1, "sub_travel"]),
            Line("command", ["WorkCmpConst", 32808, 65534]),
            Line("command", ["VMJumpIf", 1, "sub_travel"]),
            Line("command", ["ActorPauseAll"]),
            Line("command", ["PlaySound", 1350]),
            Line("command", ["VMSleep", 8]),
        ])

        for town_id, _, _, coords in fly_data:
            sub_travel.extend([
                Line("command", ["WorkCmpConst", 32808, town_id]),
                Line("command", ["VMJumpIf", 1, f"lbl_fly_to_{town_id}"]),
            ])

        sub_travel.append(Line("command", ["VMReturn"]))

        for town_id, _, _, coords in fly_data:
            warp_cmd = (
                Line("command", ["MapChangeWarpRail", 28, 3, 1, 8, 1])
                if coords[0] == 28
                else Line("command", ["TeleportWarp", coords[0], coords[1], coords[2], coords[3]])
            )
            sub_travel.extend([
                Line("label", [f"lbl_fly_to_{town_id}"]),
                warp_cmd,
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ])

        sub_check_outdoors: list[Line] = [
            Line("label", ["sub_check_outdoors"]),
            Line("command", ["FieldGetZoneID", 32800]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for zid in outdoor_zids:
            sub_check_outdoors.extend([
                Line("command", ["WorkCmpConst", 32800, zid]),
                Line("command", ["VMJumpIf", 1, "lbl_is_outdoor"]),
            ])
        sub_check_outdoors.extend([
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_is_outdoor"]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["VMReturn"]),
        ])

        sub_check_caves: list[Line] = [
            Line("label", ["sub_check_caves"]),
            Line("command", ["FieldGetZoneID", 32800]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for zid in cave_zids:
            sub_check_caves.extend([
                Line("command", ["WorkCmpConst", 32800, zid]),
                Line("command", ["VMJumpIf", 1, "lbl_is_cave"]),
            ])
        sub_check_caves.extend([
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_is_cave"]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["VMReturn"]),
        ])

        sub_check_dark: list[Line] = [
            Line("label", ["sub_check_dark"]),
            Line("command", ["FieldGetZoneID", 32800]),
            Line("command", ["WorkSetConst", 32801, 0]),
        ]
        for zid in dark_zids:
            sub_check_dark.extend([
                Line("command", ["WorkCmpConst", 32800, zid]),
                Line("command", ["VMJumpIf", 1, "lbl_is_dark"]),
            ])
        sub_check_dark.extend([
            Line("command", ["VMReturn"]),
            Line("label", ["lbl_is_dark"]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["VMReturn"]),
        ])

        sub_level_cap: list[Line] = [
            Line("label", ["sub_level_cap"]),
            Line("command", ["StackPush", 32800]),
            Line("command", ["WorkSet", 32800, 16797]),
            Line("command", ["WordSetNumber", 0, 32800, 3]),
            Line("command", ["MsgSystem", 150, 2]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
        ]

        sub_check_log: list[Line] = [
            Line("label", ["sub_check_log"]),
            Line("command", ["StackPush", 32800]),
            Line("command", ["WorkCmpConst", 16801, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_log_empty"]),
        ]
        for slot_idx, var_id in enumerate((16801, 16802, 16803, 16804, 16805)):
            lbl_item = f"lbl_log_slot_{slot_idx}_item"
            lbl_next = f"lbl_log_slot_{slot_idx}_next"
            sub_check_log.extend([
                Line("command", ["WorkCmpConst", var_id, 0]),
                Line("command", ["VMJumpIf", 1, "lbl_log_done"]),
                Line("command", ["WorkSet", 32800, var_id]),
                Line("command", ["WorkCmpConst", 32800, 1000]),
                Line("command", ["VMJumpIf", 0, lbl_item]),  # < 1000 -> real item ID
                Line("command", ["WorkSetConst", 32801, 780]),
                Line("command", ["WorkSub", 32800, 32801]),
                Line("command", ["MsgSystem", 32800, 2]),
                Line("command", ["VMJump", lbl_next]),
                Line("label", [lbl_item]),
                Line("command", ["WordSetItemName", 0, 32800]),
                Line("command", ["MsgSystem", 151, 2]),
                Line("label", [lbl_next]),
                Line("command", ["InputWaitLast"]),
            ])
        sub_check_log.extend([
            Line("command", ["VMJump", "lbl_log_done"]),
            Line("label", ["lbl_log_empty"]),
            Line("command", ["MsgSystem", 152, 2]),
            Line("command", ["InputWaitLast"]),
            Line("label", ["lbl_log_done"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkSetConst", 16801, 0]),
            Line("command", ["WorkSetConst", 16802, 0]),
            Line("command", ["WorkSetConst", 16803, 0]),
            Line("command", ["WorkSetConst", 16804, 0]),
            Line("command", ["WorkSetConst", 16805, 0]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
        ])

        # Seasons menu: dynamically show unlocked seasons from flags 3041..3044
        sub_seasons_menu: list[Line] = [
            Line("label", ["sub_seasons_menu"]),
            Line("command", ["StackPush", 32800]),
            Line("command", ["ListMenuInitTR", 31, 10, 0, 1, 32808]),
        ]
        for s_idx, s_name_id in enumerate(range(100, 104)):
            sub_seasons_menu.extend([
                Line("command", ["FlagGet", 3041 + s_idx, 32801]),
                Line("command", ["WorkCmpConst", 32801, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_add_season_{s_idx}"]),
                Line("command", ["VMJump", f"lbl_skip_season_{s_idx}"]),
                Line("label", [f"lbl_add_season_{s_idx}"]),
                Line("command", ["ListMenuAdd", s_name_id, 65535, s_idx]),
                Line("label", [f"lbl_skip_season_{s_idx}"]),
            ])

        sub_seasons_menu.extend([
            Line("command", ["ListMenuAdd", 166, 65535, 99]),
            Line("command", ["MsgSystem", 99, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32808, 99]),
            Line("command", ["VMJumpIf", 1, "lbl_seasons_back"]),
            Line("command", ["WorkCmpConst", 32808, 4]),
            Line("command", ["VMJumpIf", 2, "lbl_seasons_back"]),
            Line("command", ["WorkSet", 16800, 32808]),
            Line("command", ["WorkSetConst", 32800, 104]),
            Line("command", ["WorkAdd", 32800, 16800]),
            Line("command", ["MsgSystem", 32800, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("label", ["lbl_seasons_back"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
        ])

        sub_days_menu: list[Line] = [
            Line("label", ["sub_days_menu"]),
            Line("command", ["StackPush", 32800]),
            Line("command", ["ListMenuInitTR", 31, 10, 0, 1, 32808]),
        ]
        for d_idx in (1, 2, 3, 4, 5, 6, 0):
            d_name_id = 172 + d_idx
            sub_days_menu.extend([
                Line("command", ["FlagGet", 3045 + d_idx, 32801]),
                Line("command", ["WorkCmpConst", 32801, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_add_day_{d_idx}"]),
                Line("command", ["VMJump", f"lbl_skip_day_{d_idx}"]),
                Line("label", [f"lbl_add_day_{d_idx}"]),
                Line("command", ["ListMenuAdd", d_name_id, 65535, d_idx]),
                Line("label", [f"lbl_skip_day_{d_idx}"]),
            ])

        sub_days_menu.extend([
            Line("command", ["ListMenuAdd", 166, 65535, 99]),
            Line("command", ["MsgSystem", 171, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32808, 99]),
            Line("command", ["VMJumpIf", 1, "lbl_days_back"]),
            Line("command", ["WorkCmpConst", 32808, 7]),
            Line("command", ["VMJumpIf", 2, "lbl_days_back"]),
            Line("command", ["WorkSet", 16799, 32808]),
            Line("command", ["WorkSetConst", 32800, 180]),
            Line("command", ["WorkAdd", 32800, 16799]),
            Line("command", ["MsgSystem", 32800, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("label", ["lbl_days_back"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
        ])

        # Unova Link Regi Chambers menu: Rock Peak (always), Iron (flag 3055), Iceberg (flag 3056) -> Work 16812
        sub_chambers_menu: list[Line] = [
            Line("label", ["sub_chambers_menu"]),
            Line("command", ["StackPush", 32800]),
            Line("command", ["ListMenuInitTR", 31, 10, 0, 1, 32808]),
            Line("command", ["ListMenuAdd", 282, 65535, 0]),  # Rock Peak Chamber (always unlocked)
            Line("command", ["FlagGet", 3055, 32801]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_add_chamber_iron"]),
            Line("command", ["VMJump", "lbl_skip_chamber_iron"]),
            Line("label", ["lbl_add_chamber_iron"]),
            Line("command", ["ListMenuAdd", 283, 65535, 1]),  # Iron Chamber
            Line("label", ["lbl_skip_chamber_iron"]),
            Line("command", ["FlagGet", 3056, 32801]),
            Line("command", ["WorkCmpConst", 32801, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_add_chamber_iceberg"]),
            Line("command", ["VMJump", "lbl_skip_chamber_iceberg"]),
            Line("label", ["lbl_add_chamber_iceberg"]),
            Line("command", ["ListMenuAdd", 284, 65535, 2]),  # Iceberg Chamber
            Line("label", ["lbl_skip_chamber_iceberg"]),
            Line("command", ["ListMenuAdd", 166, 65535, 99]),  # Cancel
            Line("command", ["MsgSystem", 281, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32808, 99]),
            Line("command", ["VMJumpIf", 1, "lbl_chambers_back"]),
            Line("command", ["WorkCmpConst", 32808, 3]),
            Line("command", ["VMJumpIf", 2, "lbl_chambers_back"]),
            Line("command", ["WorkSet", 16812, 32808]),
            Line("command", ["WorkSetConst", 32800, 285]),
            Line("command", ["WorkAdd", 32800, 16812]),
            Line("command", ["MsgSystem", 32800, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("label", ["lbl_chambers_back"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),
        ]

        blind_trainers_opt = 1 if bool(options.get("blind_trainers", False)) else 2
        hold_a_turbo_opt = 1 if bool(options.get("hold_a_turbo", False)) else 2
        auto_run_opt = 1 if bool(options.get("auto_run", False)) else 2
        guaranteed_escape_opt = 1 if bool(options.get("guaranteed_escape", False)) else 2
        fast_fishing_opt = 1 if bool(options.get("fast_fishing", True)) else 2
        bike_everywhere_opt = 1 if bool(options.get("bike_everywhere", True)) else 2
        perma_repel_opt = 1 if bool(options.get("perma_repel", options.get("infinite_repels", False))) else 2
        perma_dowsing_opt = 1 if bool(options.get("auto_dowsing", options.get("perma_dowsing_machine", False))) else 2
        skip_move_confirms_opt = 1 if bool(options.get("skip_move_confirmations", options.get("skip_level_up_moves", False))) else 2
        auto_scale_opt = 1 if bool(options.get("auto_scale_acquired_pokemon", False)) else 2
        has_any_cap = int(options.get("level_cap_type", 0)) != 0
        from .player_sprite import resolve_back_sprite_default_mask
        back_sprite_default = resolve_back_sprite_default_mask(options.get("randomise_back_sprite", False))
        rand_music_default = max(0, min(2, int(options.get("randomise_music", 0)))) + 1
        can_back_sprite = not (
            bool(options.get("skip_intro", True))
            and str(options.get("skip_intro_gender", "nate")).casefold() in ("hilbert", "hilda", "2", "3")
        )

        def _toggle_init(var_id: int, default_val: int, tag: str) -> list[Line]:
            return [
                Line("command", ["WorkCmpConst", var_id, 0]),
                Line("command", ["VMJumpIf", 1, f"lbl_init_{tag}"]),
                Line("command", ["VMJump", f"lbl_next_{tag}"]),
                Line("label", [f"lbl_init_{tag}"]),
                Line("command", ["WorkSetConst", var_id, default_val]),
                Line("label", [f"lbl_next_{tag}"]),
            ]

        def _toggle_menu_add(var_id: int, off_tid: int, on_tid: int, choice_id: int, tag: str) -> list[Line]:
            return [
                Line("command", ["WorkCmpConst", var_id, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_add_{tag}_on"]),
                Line("command", ["ListMenuAdd", off_tid, 65535, choice_id]),
                Line("command", ["VMJump", f"lbl_add_{tag}_done"]),
                Line("label", [f"lbl_add_{tag}_on"]),
                Line("command", ["ListMenuAdd", on_tid, 65535, choice_id]),
                Line("label", [f"lbl_add_{tag}_done"]),
            ]

        def _toggle_handler(var_id: int, on_msg: int, off_msg: int, tag: str, ret_lbl: str) -> list[Line]:
            return [
                Line("label", [f"lbl_mod_{tag}"]),
                Line("command", ["WorkCmpConst", var_id, 1]),
                Line("command", ["VMJumpIf", 1, f"lbl_{tag}_off"]),
                Line("command", ["WorkSetConst", var_id, 1]),
                Line("command", ["MsgSystem", on_msg, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgSystemClose"]),
                Line("command", ["VMJump", ret_lbl]),
                Line("label", [f"lbl_{tag}_off"]),
                Line("command", ["WorkSetConst", var_id, 2]),
                *([Line("command", ["WorkSetConst", 16816, 1])] if var_id == 16815 else []),
                Line("command", ["MsgSystem", off_msg, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgSystemClose"]),
                Line("command", ["VMJump", ret_lbl]),
            ]

        sub_modifiers: list[Line] = [
            Line("label", ["sub_modifiers"]),
            Line("command", ["StackPush", 32800]),
            *_toggle_init(16794, blind_trainers_opt, "blind"),
            *_toggle_init(16795, hold_a_turbo_opt, "turbo"),
            *_toggle_init(16807, auto_run_opt, "autorun"),
            *_toggle_init(16808, guaranteed_escape_opt, "escape"),
            *_toggle_init(16809, fast_fishing_opt, "fishing"),
            *_toggle_init(16810, bike_everywhere_opt, "bike"),
            *_toggle_init(16814, perma_repel_opt, "repel"),
            *_toggle_init(16815, perma_dowsing_opt, "dowsing"),
            *_toggle_init(16788, skip_move_confirms_opt, "skipmoves"),
            *_toggle_init(16778, auto_scale_opt, "autoscale"),
            *_toggle_init(16777, back_sprite_default, "backsprite"),
            *_toggle_init(16776, rand_music_default, "randmus"),
            Line("command", ["WorkCmpConst", 16790, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_init_shiny"]),
            Line("command", ["VMJump", "lbl_init_shiny_done"]),
            Line("label", ["lbl_init_shiny"]),
            Line("command", ["WorkSetConst", 16790, max(1, min(8192, int(options.get("shiny_rate", 1))))]),
            Line("label", ["lbl_init_shiny_done"]),
            Line("command", ["WorkGet", 32801, 16787]),
            Line("command", ["WorkSetConst", 32802, 0x8000]),
            Line("command", ["WorkAnd", 32801, 32802]),
            Line("command", ["WorkCmpConst", 32801, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_init_qol_done"]),
            Line("command", ["WorkCmpConst", 16792, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_init_catch_done"]),
            Line("command", ["WorkSetConst", 16792, 1]),
            Line("label", ["lbl_init_catch_done"]),
            Line("command", ["WorkSetConst", 16787, 0x8000 | (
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
            )]),
            Line("label", ["lbl_init_qol_done"]),
            Line("command", ["WorkCmpConst", 16779, 0]),
            Line("command", ["VMJumpIf", 5, "lbl_init_expall_done"]),
            Line("command", ["WorkSetConst", 16779, max(0, min(100, int(options.get("exp_all", 0)))) + 1]),
            Line("label", ["lbl_init_expall_done"]),

            Line("label", ["lbl_mod_root"]),
            Line("command", ["MsgSystem", 127, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32810, 1, 32800]),
            Line("command", ["ListMenuAdd", 382, 65535, 1]),
            Line("command", ["ListMenuAdd", 383, 65535, 2]),
            Line("command", ["ListMenuAdd", 384, 65535, 3]),
            Line("command", ["ListMenuAdd", 385, 65535, 4]),
            Line("command", ["ListMenuAdd", 386, 65535, 5]),
            *([Line("command", ["ListMenuAdd", 405, 65535, 6])] if can_back_sprite else []),
            Line("command", ["ListMenuAdd", 313, 65535, 0]),  # Back
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_root_exit"]),
            Line("command", ["WorkCmpConst", 32800, 6]),
            Line("command", ["VMJumpIf", 2, "lbl_mod_root_exit"]),
            Line("command", ["WorkGet", 32810, 32800]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["WorkSub", 32810, 32801]),
            Line("command", ["WorkSetConst", 32811, 0]),
            Line("command", ["WorkCmpConst", 32800, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_exp_menu"]),
            Line("command", ["WorkCmpConst", 32800, 2]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_ow_menu"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_bt_menu"]),
            Line("command", ["WorkCmpConst", 32800, 4]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_pc_menu"]),
            Line("command", ["WorkCmpConst", 32800, 5]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_audio_menu"]),
            *([
                Line("command", ["WorkCmpConst", 32800, 6]),
                Line("command", ["VMJumpIf", 1, "lbl_mod_bs_menu"]),
            ] if can_back_sprite else []),
            Line("label", ["lbl_mod_root_exit"]),
            Line("command", ["StackPop", 32800]),
            Line("command", ["VMReturn"]),

            Line("label", ["lbl_mod_catch"]),
            Line("command", ["WorkCmpConst", 16792, 255]),
            Line("command", ["VMJumpIf", 5, "lbl_catch_disp_num"]),
            Line("command", ["WorkCmpConst", 16812, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_catch_disp_guar"]),
            Line("label", ["lbl_catch_disp_num"]),
            Line("command", ["WorkGet", 32800, 16792]),
            Line("command", ["WordSetNumber", 0, 32800, 3]),
            Line("command", ["WorkCmpConst", 16812, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_catch_disp_int"]),
            Line("command", ["WorkGet", 32801, 16812]),
            Line("command", ["WordSetNumber", 1, 32801, 3]),
            Line("command", ["WorkCmpConst", 16812, 10]),
            Line("command", ["VMJumpIf", 0, "lbl_catch_disp_00"]),
            Line("command", ["WorkCmpConst", 16812, 100]),
            Line("command", ["VMJumpIf", 0, "lbl_catch_disp_0"]),
            Line("command", ["MsgSystem", 288, 0]),
            Line("command", ["VMJump", "lbl_catch_menu"]),
            Line("label", ["lbl_catch_disp_0"]),
            Line("command", ["MsgSystem", 293, 0]),
            Line("command", ["VMJump", "lbl_catch_menu"]),
            Line("label", ["lbl_catch_disp_00"]),
            Line("command", ["MsgSystem", 294, 0]),
            Line("command", ["VMJump", "lbl_catch_menu"]),
            Line("label", ["lbl_catch_disp_int"]),
            Line("command", ["MsgSystem", 160, 0]),
            Line("command", ["VMJump", "lbl_catch_menu"]),
            Line("label", ["lbl_catch_disp_guar"]),
            Line("command", ["MsgSystem", 197, 0]),
            Line("label", ["lbl_catch_menu"]),
            Line("command", ["ListMenuInitTR", 31, 1, 0, 1, 32800]),
            Line("command", ["ListMenuAdd", 200, 65535, 1]),   # 1x
            Line("command", ["ListMenuAdd", 201, 65535, 2]),   # 2x
            Line("command", ["ListMenuAdd", 205, 65535, 255]), # guaranteed
            Line("command", ["ListMenuAdd", 290, 65535, 254]), # Custom
            Line("command", ["ListMenuAdd", 166, 65535, 0]),   # cancel
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_ow_menu"]),
            Line("command", ["WorkCmpConst", 32800, 65534]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_ow_menu"]),
            Line("command", ["WorkCmpConst", 32800, 254]),
            Line("command", ["VMJumpIf", 1, "lbl_catch_custom"]),
            Line("command", ["WorkGet", 16792, 32800]),
            Line("command", ["WorkSetConst", 16812, 0]),
            Line("command", ["VMJump", "lbl_mod_ow_menu"]),
            Line("label", ["lbl_catch_custom"]),
            Line("command", ["MapChangeFlyWarp", 3]),
            Line("command", ["CallRivalNameInput", 32800]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_catch_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 5]),
            Line("command", ["WorkCmpConst", 16813, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_catch"]),
            Line("command", ["MsgSystem", 292, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_catch_custom"]),
            Line("label", ["lbl_catch_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 6]),
            Line("command", ["VMJump", "lbl_mod_catch"]),

            Line("label", ["lbl_mod_exp"]),
            Line("command", ["WorkGet", 32800, 16793]),
            Line("command", ["WordSetNumber", 0, 32800, 3]),
            Line("command", ["WorkCmpConst", 16811, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_exp_disp_int"]),
            Line("command", ["WorkGet", 32801, 16811]),
            Line("command", ["WordSetNumber", 1, 32801, 3]),
            Line("command", ["WorkCmpConst", 16811, 10]),
            Line("command", ["VMJumpIf", 0, "lbl_exp_disp_00"]),
            Line("command", ["WorkCmpConst", 16811, 100]),
            Line("command", ["VMJumpIf", 0, "lbl_exp_disp_0"]),
            Line("command", ["MsgSystem", 289, 0]),
            Line("command", ["VMJump", "lbl_exp_menu"]),
            Line("label", ["lbl_exp_disp_0"]),
            Line("command", ["MsgSystem", 295, 0]),
            Line("command", ["VMJump", "lbl_exp_menu"]),
            Line("label", ["lbl_exp_disp_00"]),
            Line("command", ["MsgSystem", 296, 0]),
            Line("command", ["VMJump", "lbl_exp_menu"]),
            Line("label", ["lbl_exp_disp_int"]),
            Line("command", ["MsgSystem", 161, 0]),
            Line("label", ["lbl_exp_menu"]),
            Line("command", ["ListMenuInitTR", 31, 1, 0, 1, 32800]),
            Line("command", ["ListMenuAdd", 291, 65535, 253]), # 0x
            Line("command", ["ListMenuAdd", 200, 65535, 1]),   # 1x
            Line("command", ["ListMenuAdd", 201, 65535, 2]),   # 2x
            Line("command", ["ListMenuAdd", 290, 65535, 254]), # Custom
            Line("command", ["ListMenuAdd", 166, 65535, 0]),   # cancel
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_exp_menu"]),
            Line("command", ["WorkCmpConst", 32800, 65534]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_exp_menu"]),
            Line("command", ["WorkCmpConst", 32800, 254]),
            Line("command", ["VMJumpIf", 1, "lbl_exp_custom"]),
            Line("command", ["WorkCmpConst", 32800, 253]),
            Line("command", ["VMJumpIf", 1, "lbl_exp_zero"]),
            Line("command", ["WorkGet", 16793, 32800]),
            Line("command", ["WorkSetConst", 16811, 0]),
            Line("command", ["VMJump", "lbl_mod_exp_menu"]),
            Line("label", ["lbl_exp_zero"]),
            Line("command", ["WorkSetConst", 16793, 0]),
            Line("command", ["WorkSetConst", 16811, 0]),
            Line("command", ["VMJump", "lbl_mod_exp_menu"]),
            Line("label", ["lbl_exp_custom"]),
            Line("command", ["MapChangeFlyWarp", 3]),
            Line("command", ["CallRivalNameInput", 32800]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_exp_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 4]),
            Line("command", ["WorkCmpConst", 16813, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_exp"]),
            Line("command", ["MsgSystem", 292, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_exp_custom"]),
            Line("label", ["lbl_exp_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 6]),
            Line("command", ["VMJump", "lbl_mod_exp"]),

            Line("label", ["lbl_mod_shiny"]),
            Line("command", ["WorkCmpConst", 16790, 8192]),
            Line("command", ["VMJumpIf", 1, "lbl_shiny_disp_guar"]),
            Line("command", ["WorkGet", 32800, 16790]),
            Line("command", ["WordSetNumber", 0, 32800, 4]),
            Line("command", ["MsgSystem", 298, 0]),
            Line("command", ["VMJump", "lbl_shiny_menu"]),
            Line("label", ["lbl_shiny_disp_guar"]),
            Line("command", ["MsgSystem", 299, 0]),
            Line("label", ["lbl_shiny_menu"]),
            Line("command", ["ListMenuInitTR", 31, 1, 0, 1, 32800]),
            Line("command", ["ListMenuAdd", 300, 65535, 1]),
            Line("command", ["ListMenuAdd", 301, 65535, 2]),
            Line("command", ["ListMenuAdd", 302, 65535, 16]),
            Line("command", ["ListMenuAdd", 303, 65535, 64]),
            Line("command", ["ListMenuAdd", 304, 65535, 256]),
            Line("command", ["ListMenuAdd", 305, 65535, 8192]),
            Line("command", ["ListMenuAdd", 290, 65535, 254]), # Custom
            Line("command", ["ListMenuAdd", 166, 65535, 0]),
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_ow_menu"]),
            Line("command", ["WorkCmpConst", 32800, 65534]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_ow_menu"]),
            Line("command", ["WorkCmpConst", 32800, 254]),
            Line("command", ["VMJumpIf", 1, "lbl_shiny_custom"]),
            Line("command", ["WorkGet", 16790, 32800]),
            Line("command", ["VMJump", "lbl_mod_ow_menu"]),
            Line("label", ["lbl_shiny_custom"]),
            Line("command", ["MapChangeFlyWarp", 3]),
            Line("command", ["CallRivalNameInput", 32800]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_shiny_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 8]),
            Line("command", ["WorkCmpConst", 16813, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_shiny"]),
            Line("command", ["MsgSystem", 388, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_shiny_custom"]),
            Line("label", ["lbl_shiny_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 6]),
            Line("command", ["VMJump", "lbl_mod_shiny"]),

            # Exp. All submenu (var 16779 stores pct + 1: 1=0% off .. 101=100%)
            Line("label", ["lbl_mod_expall"]),
            Line("command", ["WorkCmpConst", 16779, 1]),
            Line("command", ["VMJumpIf", 3, "lbl_expall_disp_off"]),  # <= 1 -> off
            Line("command", ["WorkGet", 32800, 16779]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["WorkSub", 32800, 32801]),
            Line("command", ["WordSetNumber", 0, 32800, 3]),
            Line("command", ["MsgSystem", 315, 0]),
            Line("command", ["VMJump", "lbl_expall_menu"]),
            Line("label", ["lbl_expall_disp_off"]),
            Line("command", ["MsgSystem", 314, 0]),
            Line("label", ["lbl_expall_menu"]),
            Line("command", ["ListMenuInitTR", 31, 1, 0, 1, 32800]),
            Line("command", ["ListMenuAdd", 316, 65535, 1]),    # 0% (off)
            Line("command", ["ListMenuAdd", 317, 65535, 26]),   # 25%
            Line("command", ["ListMenuAdd", 318, 65535, 51]),   # 50%
            Line("command", ["ListMenuAdd", 319, 65535, 76]),   # 75%
            Line("command", ["ListMenuAdd", 364, 65535, 101]),  # 100%
            Line("command", ["ListMenuAdd", 290, 65535, 254]),  # Custom
            Line("command", ["ListMenuAdd", 166, 65535, 0]),    # Cancel
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_exp_menu"]),
            Line("command", ["WorkCmpConst", 32800, 65534]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_exp_menu"]),
            Line("command", ["WorkCmpConst", 32800, 254]),
            Line("command", ["VMJumpIf", 1, "lbl_expall_custom"]),
            Line("command", ["WorkGet", 16779, 32800]),
            Line("command", ["VMJump", "lbl_mod_exp_menu"]),
            Line("label", ["lbl_expall_custom"]),
            Line("command", ["MapChangeFlyWarp", 3]),
            Line("command", ["CallRivalNameInput", 32800]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_expall_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 7]),
            Line("command", ["WorkCmpConst", 16813, 1]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_expall"]),
            Line("command", ["MsgSystem", 387, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["VMJump", "lbl_expall_custom"]),
            Line("label", ["lbl_expall_custom_cancel"]),
            Line("command", ["MapChangeFlyWarp", 6]),
            Line("command", ["VMJump", "lbl_mod_expall"]),
        ]

        def _bit_menu_add(bit_idx: int, off_tid: int, on_tid: int, choice_id: int, tag: str, bit_var: int = 16787) -> list[Line]:
            mask = 1 << bit_idx
            return [
                Line("command", ["WorkGet", 32801, bit_var]),
                Line("command", ["WorkSetConst", 32802, mask]),
                Line("command", ["WorkAnd", 32801, 32802]),
                Line("command", ["WorkCmpConst", 32801, 0]),
                Line("command", ["VMJumpIf", 5, f"lbl_badd_{tag}_on"]),
                Line("command", ["ListMenuAdd", off_tid, 65535, choice_id]),
                Line("command", ["VMJump", f"lbl_badd_{tag}_done"]),
                Line("label", [f"lbl_badd_{tag}_on"]),
                Line("command", ["ListMenuAdd", on_tid, 65535, choice_id]),
                Line("label", [f"lbl_badd_{tag}_done"]),
            ]

        def _bit_toggle_handler(
            bit_idx: int, on_msg: int | None, off_msg: int | None, tag: str, ret_lbl: str, bit_var: int = 16787
        ) -> list[Line]:
            mask = 1 << bit_idx
            inv_mask = 0xFFFF ^ mask
            on_msg_lines = [
                Line("command", ["MsgSystem", on_msg, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgSystemClose"]),
            ] if on_msg is not None else []
            off_msg_lines = [
                Line("command", ["MsgSystem", off_msg, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgSystemClose"]),
            ] if off_msg is not None else []
            return [
                Line("label", [f"lbl_btog_{tag}"]),
                Line("command", ["WorkGet", 32801, bit_var]),
                Line("command", ["WorkSetConst", 32802, mask]),
                Line("command", ["WorkAnd", 32801, 32802]),
                Line("command", ["WorkCmpConst", 32801, 0]),
                Line("command", ["VMJumpIf", 5, f"lbl_btog_{tag}_off"]),
                Line("command", ["WorkSetConst", 32802, mask]),
                Line("command", ["WorkOr", bit_var, 32802]),
                *([Line("command", ["WorkSetConst", 32813, 1])] if tag == "nosurfbike" else []),
                *on_msg_lines,
                Line("command", ["VMJump", ret_lbl]),
                Line("label", [f"lbl_btog_{tag}_off"]),
                Line("command", ["WorkSetConst", 32802, inv_mask]),
                Line("command", ["WorkAnd", bit_var, 32802]),
                *([Line("command", ["WorkSetConst", 32813, 1])] if tag == "nosurfbike" else []),
                *off_msg_lines,
                Line("command", ["VMJump", ret_lbl]),
            ]

        # Each submenu entry:
        def _build_toggle_submenu(lbl: str, title_tid: int, entries: list[tuple]) -> list[Line]:
            lines: list[Line] = [
                Line("label", [lbl]),
                Line("command", ["MsgSystem", title_tid, 2]),
                Line("command", ["ListMenuInitTR", 31, 1, 32811, 1, 32800]),
            ]
            for e in entries:
                if e[0] == "var":
                    _, var_id, off_tid, on_tid, _, _, cid, tag = e
                    lines.extend(_toggle_menu_add(var_id, off_tid, on_tid, cid, tag))
                elif e[0] == "jump":
                    _, tid, cid, _ = e
                    lines.append(Line("command", ["ListMenuAdd", tid, 65535, cid]))
                elif e[0] == "varbit":
                    _, var_id, bit_i, off_tid, on_tid, cid, tag = e
                    lines.extend(_bit_menu_add(bit_i, off_tid, on_tid, cid, tag, bit_var=var_id))
                else:
                    _, bit_i, tid, cid, tag = e
                    lines.extend(_bit_menu_add(bit_i, tid, tid + 1, cid, tag))
            lines.extend([
                Line("command", ["ListMenuAdd", 313, 65535, 0]),
                Line("command", ["ListMenuShow2"]),
                Line("command", ["MsgSystemClose"]),
            ])
            for row_idx, e in enumerate(entries):
                if e[0] == "jump":
                    _, _, cid, tgt = e
                else:
                    cid, tag = e[-2], e[-1]
                    tgt = f"lbl_mod_{tag}" if e[0] == "var" else f"lbl_btog_{tag}"
                skip_lbl = f"lbl_skp_{lbl}_{row_idx}"
                lines.extend([
                    Line("command", ["WorkCmpConst", 32800, cid]),
                    Line("command", ["VMJumpIf", 5, skip_lbl]),
                    Line("command", ["WorkSetConst", 32811, row_idx]),
                    Line("command", ["WorkSetConst", 32812, 0]),
                    Line("command", ["VMJump", tgt]),
                    Line("label", [skip_lbl]),
                ])
            lines.append(Line("command", ["VMJump", "lbl_mod_root"]))
            for e in entries:
                if e[0] == "var":
                    _, var_id, _, _, on_msg, off_msg, _, tag = e
                    lines.extend(_toggle_handler(var_id, on_msg, off_msg, tag, lbl))
                elif e[0] == "bit":
                    _, bit_i, tid, _, tag = e
                    lines.extend(_bit_toggle_handler(bit_i, tid + 2, tid + 3, tag, lbl))
                elif e[0] == "varbit":
                    _, var_id, bit_i, _, _, _, tag = e
                    lines.extend(_bit_toggle_handler(bit_i, None, None, tag, lbl, bit_var=var_id))
            return lines

        exp_entries = [
            ("jump", 168, 1, "lbl_mod_exp"),
            ("jump", 310, 2, "lbl_mod_expall"),
            ("bit", 11, 365, 3, "catchexp"),
            ("bit", 14, 390, 4, "fastlvl"),
            ("var", 16788, 394, 395, 396, 397, 5, "skipmoves"),
            ("bit", 13, 430, 6, "skipevo"),
            *([("var", 16778, 401, 402, 403, 404, 7, "autoscale")] if has_any_cap else []),
        ]
        ow_entries = [
            ("var", 16807, 250, 251, 252, 253, 1, "autorun"),
            ("var", 16810, 262, 263, 264, 265, 2, "bike"),
            ("var", 16794, 187, 210, 190, 191, 3, "blind"),
            ("var", 16809, 258, 259, 260, 261, 4, "fishing"),
            ("var", 16815, 450, 451, 452, 453, 8, "dowsing"),
            ("bit", 10, 344, 5, "uncaught"),
            ("jump", 167, 6, "lbl_mod_catch"),
            ("jump", 297, 7, "lbl_mod_shiny"),
        ]
        bt_entries = [
            ("var", 16808, 254, 255, 256, 257, 1, "escape"),
            ("bit", 9, 348, 2, "fastbars"),
            ("bit", 0, 320, 3, "insttext"),
            ("var", 16795, 188, 211, 192, 193, 4, "turbo"),
            ("bit", 12, 369, 5, "shortfanf"),
            ("bit", 7, 336, 6, "skipnick"),
            ("bit", 8, 340, 7, "skipdex"),
        ]
        pc_entries = [
            ("bit", 2, 324, 1, "tmhm"),
            ("bit", 3, 328, 2, "maxfriend"),
            ("bit", 4, 332, 3, "fasteggs"),
        ]
        audio_entries = [
            ("jump", 423, 1, "lbl_mod_rm_menu"),
            ("bit", 1, 352, 2, "nosurfbike"),
            ("bit", 5, 356, 3, "lowhp"),
            ("bit", 6, 360, 4, "gymfinal"),
        ]

        sub_modifiers.extend(_build_toggle_submenu("lbl_mod_exp_menu", 382, exp_entries))
        sub_modifiers.extend(_build_toggle_submenu("lbl_mod_ow_menu", 383, ow_entries))
        sub_modifiers.extend(_build_toggle_submenu("lbl_mod_bt_menu", 384, bt_entries))
        sub_modifiers.extend(_build_toggle_submenu("lbl_mod_pc_menu", 385, pc_entries))
        sub_modifiers.extend(_build_toggle_submenu("lbl_mod_audio_menu", 386, audio_entries))

        def _rm_row_add(mode_val: int, off_tid: int, on_tid: int, tag: str) -> list[Line]:
            return [
                Line("command", ["WorkCmpConst", 16776, mode_val]),
                Line("command", ["VMJumpIf", 1, f"lbl_rm_add_{tag}_on"]),
                Line("command", ["ListMenuAdd", off_tid, 65535, mode_val]),
                Line("command", ["VMJump", f"lbl_rm_add_{tag}_done"]),
                Line("label", [f"lbl_rm_add_{tag}_on"]),
                Line("command", ["ListMenuAdd", on_tid, 65535, mode_val]),
                Line("label", [f"lbl_rm_add_{tag}_done"]),
            ]

        sub_modifiers.extend([
            Line("label", ["lbl_mod_rm_menu"]),
            Line("command", ["MsgSystem", 423, 2]),
            Line("command", ["ListMenuInitTR", 31, 1, 32812, 1, 32800]),
            *_rm_row_add(1, 424, 425, "van"),   # Vanilla: off / on
            *_rm_row_add(2, 426, 427, "cat"),   # By Category: off / on
            *_rm_row_add(3, 428, 429, "all"),   # All: off / on
            Line("command", ["ListMenuAdd", 313, 65535, 0]),  # Back
            Line("command", ["ListMenuShow2"]),
            Line("command", ["MsgSystemClose"]),
            Line("command", ["WorkCmpConst", 32800, 0]),
            Line("command", ["VMJumpIf", 1, "lbl_mod_audio_menu"]),
            Line("command", ["WorkCmpConst", 32800, 3]),
            Line("command", ["VMJumpIf", 2, "lbl_mod_audio_menu"]),
            Line("command", ["WorkSet", 16776, 32800]),
            Line("command", ["WorkSetConst", 32813, 1]),
            Line("command", ["WorkGet", 32812, 32800]),
            Line("command", ["WorkSetConst", 32801, 1]),
            Line("command", ["WorkSub", 32812, 32801]),
            Line("command", ["VMJump", "lbl_mod_rm_menu"]),
        ])
        if can_back_sprite:
            bs_entries = [
                ("varbit", 16777, 1, 436, 437, 1, "bs_def"),
                ("varbit", 16777, 2, 438, 439, 2, "bs_hero"),
                ("varbit", 16777, 3, 440, 441, 3, "bs_ninja"),
                ("varbit", 16777, 4, 442, 443, 4, "bs_sci"),
                ("varbit", 16777, 5, 444, 445, 5, "bs_roy"),
                ("varbit", 16777, 6, 446, 447, 6, "bs_udf"),
                ("varbit", 16777, 7, 448, 449, 7, "bs_cas"),
            ]
            sub_modifiers.extend(_build_toggle_submenu("lbl_mod_bs_menu", 405, bs_entries))

        s1244.lines.extend(new_scr1)
        s1244.lines.extend(sub_world_state)
        s1244.lines.extend(sub_ap_info)
        s1244.lines.extend(sub_goal_info)
        s1244.lines.extend(sub_log_filter)
        s1244.lines.extend(sub_travel)
        s1244.lines.extend(sub_check_outdoors)
        s1244.lines.extend(sub_check_caves)
        s1244.lines.extend(sub_check_dark)
        s1244.lines.extend(sub_level_cap)
        s1244.lines.extend(sub_check_log)
        s1244.lines.extend(sub_seasons_menu)
        s1244.lines.extend(sub_days_menu)
        s1244.lines.extend(sub_chambers_menu)
        s1244.lines.extend(sub_modifiers)
        s1244.lines.extend(sub_services)





        a056.files[1244] = bytes(assemble(s1244))

        if not options.get("living_room_starter", True):
            starting_day = options.get("starting_day", 0)
            starting_season = options.get("starting_season", 0)
            blind_trainers = 1 if bool(options.get("blind_trainers", False)) else 2
            hold_a_turbo = 1 if bool(options.get("hold_a_turbo", False)) else 2
            auto_run = 1 if bool(options.get("auto_run", False)) else 2
            guaranteed_escape = 1 if bool(options.get("guaranteed_escape", False)) else 2
            fast_fishing = 1 if bool(options.get("fast_fishing", True)) else 2
            bike_everywhere = 1 if bool(options.get("bike_everywhere", True)) else 2
            perma_repel = 1 if bool(options.get("perma_repel", options.get("infinite_repels", False))) else 2
            perma_dowsing = 1 if bool(options.get("auto_dowsing", options.get("perma_dowsing_machine", False))) else 2
            def _parse_dec_mult(raw_val: Any, default_int: int = 1) -> tuple[int, int]:
                try:
                    v = max(0.0, min(100.0, float(str(raw_val).strip())))
                    milli = int(round(v * 1000))
                    return (milli // 1000, milli % 1000)
                except Exception:
                    return (default_int, 0)

            if bool(options.get("guaranteed_catch", False)):
                catch_mult, catch_frac = 255, 0
            else:
                catch_mult, catch_frac = _parse_dec_mult(options.get("catch_rate_multiplier", 1), 1)
                if catch_mult == 0 and catch_frac == 0:
                    catch_mult, catch_frac = 1, 0
            exp_mult, exp_frac = _parse_dec_mult(options.get("exp_multiplier", 1), 1)
            log_filter = int(options.get("check_log_filter", 0))
            s856 = disassemble(a056.files[856])
            scr16_856 = s856.find_label("scr16")
            if scr16_856 != -1:
                is_aspertia_start = str(options.get("starting_town", "Aspertia City")) == "Aspertia City"
                init_cmds = [
                    *([Line("command", ["FlagSet", 2488])] if is_aspertia_start else []),
                    Line("command", ["WorkSetConst", 16791, log_filter]),
                    Line("command", ["WorkSetConst", 16790, max(1, min(8192, int(options.get("shiny_rate", 1))))]),
                    Line("command", ["WorkSetConst", 16787, 0x8000 | (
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
                    )]),
                    Line("command", ["WorkSetConst", 16779, max(0, min(100, int(options.get("exp_all", 0)))) + 1]),
                    Line("command", ["WorkSetConst", 16792, catch_mult]),
                    Line("command", ["WorkSetConst", 16793, exp_mult]),
                    Line("command", ["WorkSetConst", 16811, exp_frac]),
                    Line("command", ["WorkSetConst", 16812, catch_frac]),
                    Line("command", ["WorkSetConst", 16797, int(options.get("initial_level_cap", options.get("sphere_0_cap", 13))) if has_level_cap else 0]),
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
                ]
                for cmd_i, cmd in enumerate(init_cmds):
                    s856.lines.insert(scr16_856 + 1 + cmd_i, cmd)
                a056.files[856] = bytes(assemble(s856))

        rom.setFileByName("a/0/5/6", a056.save())

    def _encode_thumb_bl(src_addr: int, dst_addr: int) -> bytes:
        rel = (dst_addr - (src_addr + 4)) & 0x7FFFFF
        hw1 = 0xF000 | ((rel >> 12) & 0x7FF)
        hw2 = 0xF800 | ((rel >> 1) & 0x7FF)
        return hw1.to_bytes(2, "little") + hw2.to_bytes(2, "little")

    try:
        from ..nds_compat import codeCompression
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import codeCompression
        except (ImportError, ValueError):
            from nds_compat import codeCompression

    arm9 = getattr(rom, "_decompressed_arm9", None)
    if arm9 is None:
        arm9 = bytearray(codeCompression.decompress(rom.arm9))
        rom._decompressed_arm9 = arm9
    arm9_base = rom.arm9RamAddress

    freespot_pat = b"\xf8\x43\x2d\xe9\x00\x60\xa0\xe1\xba\x30\xd6\xe1\x01\x50\xa0\xe1\x02\x40\xa0\xe1\x20\x00\x53\xe3"
    freespot_idx = arm9.find(freespot_pat)
    dwc_base = (arm9_base + freespot_idx) if freespot_idx != -1 else (0x02059178 if is_white2 else 0x0205914C)
    cmd28a_dwc_ram = dwc_base + 0x300
    cmd28a_dwc_off = cmd28a_dwc_ram - arm9_base
    flash_ram = dwc_base + 0x7E0
    flash_off = flash_ram - arm9_base
    backup_rival_ram = dwc_base + 0x388
    backup_rival_off = backup_rival_ram - arm9_base
    namein_mode_ram = dwc_base + 0x3D0
    namein_mode_off = namein_mode_ram - arm9_base
    listmenu_scroll_ram = dwc_base + 0x400
    listmenu_scroll_off = listmenu_scroll_ram - arm9_base
    rival_save_ram = dwc_base + 0x4A0
    custom_flag_ram = dwc_base + 0x4B0
    parse_frac_ram = dwc_base + 0x5D0
    parse_frac_off = parse_frac_ram - arm9_base

    ov_table = rom.loadArm9Overlays()

    if 12 in ov_table:
        ov12 = ov_table[12]
        ov12_data = bytearray(ov12.data)

        # Override weekday getter (ov12 + 0x12DB0) with var 16799 (EventWork + 0x33E)
        arm9_delta = 0x2C if is_white2 else 0
        dow_off = 0x12DB0
        dow_patch = (
            b"\x08\xb5"
            + _encode_thumb_bl(ov12.ramAddress + dow_off + 0x02, 0x02017394)
            + b"\xcf\x21"
            + b"\x89\x00"
            + b"\x02\x31"
            + b"\x40\x5a"
            + b"\x08\xbd"
        )
        assert len(dow_patch) == 16
        ov12_data[dow_off : dow_off + len(dow_patch)] = dow_patch

        # Enable DiscoverOnVisit (|= 0x02 at +2) in respawn_zone_info (ov12 + 0x1bf7c, 20 bytes/entry)
        respawn_table_off = 0x1BF7C
        for entry_idx in (4, 6, 9, 10, 21):
            flag_byte_off = respawn_table_off + entry_idx * 20 + 2
            if flag_byte_off < len(ov12_data):
                ov12_data[flag_byte_off] |= 0x02

        # Fix ListMenu initial scroll offset when initial_cursor >= 6 (ov12 + 0x50E0):
        lm_hook_off = 0x50E0
        if ov12_data[lm_hook_off : lm_hook_off + 6] == b"\x00\x20\x01\x90\xa8\x88":
            lm_helper = (
                b"\xa8\x88"
                b"\x00\x21"
                b"\x05\x28"
                b"\x01\xdd"
                b"\x41\x1f"
                b"\x05\x20"
                b"\x70\x47"
            )
            arm9[listmenu_scroll_off : listmenu_scroll_off + len(lm_helper)] = lm_helper
            ov12_data[lm_hook_off : lm_hook_off + 6] = (
                _encode_thumb_bl(ov12.ramAddress + lm_hook_off, listmenu_scroll_ram)
                + b"\x01\x91"
            )

        ov12.data = bytes(ov12_data)
        rom.files[ov12.fileID] = ov12.save(compress=ov12.compressed)

    if 36 in ov_table:
        ov36 = ov_table[36]
        ov36_data = bytearray(ov36.data)

        if 12 in ov_table:
            def _dec_bl(ram: int, off: int, data: bytes) -> int:
                h1 = int.from_bytes(data[off : off + 2], "little")
                h2 = int.from_bytes(data[off + 2 : off + 4], "little")
                imm = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
                if imm & 0x400000:
                    imm -= 0x800000
                return ram + off + 4 + imm

            ov12_ram = ov_table[12].ramAddress
            ov12_raw = ov_table[12].data
            fn_get_gamedata = _dec_bl(ov12_ram, 0x9330, ov12_raw)
            fn_get_flash_save = _dec_bl(ov12_ram, 0x933C, ov12_raw)
            fn_get_field_map = _dec_bl(ov12_ram, 0x9344, ov12_raw)
            fn_get_light_sys = _dec_bl(ov12_ram, 0x9348, ov12_raw)
            fn_get_flash_sys = _dec_bl(ov12_ram, 0x934C, ov12_raw)
            fn_set_flash_act = _dec_bl(ov12_ram, 0x93A8, ov12_raw)
            fn_start_flash = _dec_bl(ov12_ram, 0x93B6, ov12_raw)

            # Null-guarded Flash helper at dwc_base + 0x7E0 (0x34 bytes):
            # Prevents crashes in zones like Abyssal Ruins where light_sys or flash_sys is null
            flash_patch = (
                b"\x10\xb5"
                b"\x04\x1c"
                + _encode_thumb_bl(flash_ram + 0x04, fn_get_gamedata)
                + _encode_thumb_bl(flash_ram + 0x08, fn_get_flash_save)
                + b"\x01\x21"
                + _encode_thumb_bl(flash_ram + 0x0E, fn_set_flash_act)
                + b"\x20\x1c"
                + _encode_thumb_bl(flash_ram + 0x14, fn_get_field_map)
                + b"\x00\x28\x0a\xd0"
                + _encode_thumb_bl(flash_ram + 0x1C, fn_get_light_sys)
                + b"\x00\x28\x06\xd0"
                + _encode_thumb_bl(flash_ram + 0x24, fn_get_flash_sys)
                + b"\x00\x28\x02\xd0"
                + b"\x01\x21"
                + _encode_thumb_bl(flash_ram + 0x2E, fn_start_flash)
                + b"\x10\xbd"
            )
            assert len(flash_patch) == 0x34
            arm9[flash_off : flash_off + len(flash_patch)] = flash_patch

        cmd28a_off = 0x28C64
        cmd28a_ram = ov36.ramAddress + cmd28a_off
        ov36_ram = ov36.ramAddress

        class _ThumbBuilder:
            def __init__(self, base_addr: int) -> None:
                self.base = base_addr
                self.buf = bytearray()
                self.labels: dict[str, int] = {}
                self.fixups: list[tuple[int, str, str, int]] = []
                self.literals: list[tuple[int, int, int]] = []

            def lbl(self, name: str) -> None:
                self.labels[name] = len(self.buf)

            def h(self, *vals: int) -> None:
                for v in vals:
                    self.buf.extend((v & 0xFFFF).to_bytes(2, "little"))

            def bl(self, target_addr: int) -> None:
                self.buf.extend(_encode_thumb_bl(self.base + len(self.buf), target_addr))

            def bcond(self, cond_hi: int, target: str) -> None:
                self.fixups.append((len(self.buf), "bcond", target, cond_hi))
                self.h(0xD000 | (cond_hi << 8))

            def b(self, target: str) -> None:
                self.fixups.append((len(self.buf), "b", target, 0))
                self.h(0xE000)

            def ldr_lit(self, reg: int, val: int) -> None:
                self.literals.append((len(self.buf), reg, val & 0xFFFFFFFF))
                self.h(0x4800 | (reg << 8))

            def finish(self) -> bytes:
                if len(self.buf) & 2:
                    self.h(0x46C0)
                lit_map: dict[int, int] = {}
                for pos, reg, val in self.literals:
                    if val not in lit_map:
                        lit_map[val] = len(self.buf)
                        self.buf.extend(val.to_bytes(4, "little"))
                    lit_off = lit_map[val]
                    pc_aligned = (pos + 4) & ~3
                    delta = lit_off - pc_aligned
                    assert delta >= 0 and (delta & 3) == 0 and (delta >> 2) < 256
                    insn = 0x4800 | (reg << 8) | (delta >> 2)
                    self.buf[pos : pos + 2] = insn.to_bytes(2, "little")
                for pos, kind, target, extra in self.fixups:
                    tgt = self.labels[target]
                    delta = tgt - (pos + 4)
                    assert (delta & 1) == 0
                    if kind == "bcond":
                        imm = delta >> 1
                        assert -128 <= imm <= 127, f"bcond {target} out of range: {imm}"
                        insn = 0xD000 | (extra << 8) | (imm & 0xFF)
                    else:
                        imm = delta >> 1
                        assert -1024 <= imm <= 1023, f"b {target} out of range: {imm}"
                        insn = 0xE000 | (imm & 0x7FF)
                    self.buf[pos : pos + 2] = insn.to_bytes(2, "little")
                return bytes(self.buf)

        # Backup Rival Name (0x0200F6F4 + 0xA4) to rival_save_ram, clear it, and arm custom NameIn mode 12
        bk = _ThumbBuilder(backup_rival_ram)
        bk.h(0xB510)
        bk.bl(0x02016AD8)               # GetGameData(gamesys)
        bk.bl(0x02017934)               # GetMiscSave(gamedata)
        bk.bl(0x0200F6F4)               # GetRivalSaveBlock(misc_save) -> r0
        bk.h(0x30A4)
        bk.ldr_lit(1, rival_save_ram)
        bk.h(0xC80C, 0xC10C)            # ldmia r0, {r2,r3}; stmia r1, {r2,r3}
        bk.h(0xC80C, 0xC10C)            # ldmia r0, {r2,r3}; stmia r1, {r2,r3}
        bk.h(0x3810)
        bk.h(0x2200, 0x3A01, 0x8002)
        bk.ldr_lit(1, custom_flag_ram)
        bk.h(0x2201, 0x700A)
        bk.h(0xBD10)
        backup_rival_patch = bk.finish()
        assert len(backup_rival_patch) <= 0x48, f"backup_rival_patch too big: {len(backup_rival_patch)}"
        arm9[backup_rival_off : backup_rival_off + len(backup_rival_patch)] = backup_rival_patch

        # NameIn mode hook (called from ov36 CreateRivalNameInEvent + 0x40 in place of movs r1, #3; movs r2, #0):
        # Returns r1=12 (custom prompt, no Hugh sprite) when armed, else r1=3 (normal Rival Name); preserves r0
        nm = _ThumbBuilder(namein_mode_ram)
        nm.ldr_lit(2, custom_flag_ram)
        nm.h(0x7811, 0x2900)
        nm.bcond(0x0, "normal")
        nm.h(0x2100, 0x7011)
        nm.h(0x2104, 0x2200, 0x4770)
        nm.lbl("normal")
        nm.h(0x2103, 0x2200, 0x4770)
        namein_mode_patch = nm.finish()
        assert len(namein_mode_patch) <= 0x28
        arm9[namein_mode_off : namein_mode_off + len(namein_mode_patch)] = namein_mode_patch

        # Patch CreateRivalNameInEvent + 0x40 (03 21 00 22) dynamically on B2 & W2
        _cr_fn = _dec_bl(ov36_ram, 0x2ED22, ov36_data)
        _cr_off = _cr_fn - ov36_ram
        if ov36_data[_cr_off + 0x40 : _cr_off + 0x44] == b"\x03\x21\x00\x22":
            ov36_data[_cr_off + 0x40 : _cr_off + 0x44] = _encode_thumb_bl(_cr_fn + 0x40, namein_mode_ram)

        # Parse 7-char decimal (0..100, up to 3 decimal places) from Rival Name (+0xA4),
        # restore Rival Name, store (int_part, frac_milli) to EventWork, and set var 16813 = 1 (valid) or 0 (invalid)
        pf = _ThumbBuilder(parse_frac_ram)
        pf.h(0xB5F0, 0xB083)
        pf.h(0x1C0F)
        pf.bl(0x02016AD8)               # GetGameData
        pf.bl(0x02017934)               # GetMiscSave
        pf.bl(0x0200F6F4)               # GetRivalSaveBlock
        pf.h(0x30A4, 0x1C04)
        pf.h(0x2F02)
        pf.bcond(0x1, "do_parse")
        pf.b("cancel_restore")
        pf.lbl("do_parse")
        pf.h(0x2500, 0x2600)
        pf.h(0x9500, 0x9501, 0x9502)    # [sp,#0]=dec_weight=0, [sp,#4]=flags=0, [sp,#8]=idx=0
        pf.lbl("loop")
        pf.h(0x9802, 0x2807)
        pf.bcond(0xA, "parse_done")
        pf.h(0x0041, 0x5A60)
        pf.h(0x9902, 0x3101, 0x9102)    # idx++
        pf.h(0x2800)
        pf.bcond(0x0, "parse_done")
        pf.h(0x1C41, 0x0409)
        pf.bcond(0x0, "parse_done")
        pf.h(0x2820)
        pf.bcond(0x0, "loop")
        pf.ldr_lit(1, 0xFF01)
        pf.h(0x4288)
        pf.bcond(0xB, "not_fw")
        pf.ldr_lit(1, 0xFEE0)
        pf.h(0x1A40)
        pf.lbl("not_fw")
        pf.h(0x1C01, 0x3930, 0x2909)
        pf.bcond(0x8, "not_digit")
        pf.h(0x9A01, 0x2301, 0x431A, 0x9201)  # flags |= 1 (has_digit)
        pf.h(0x9A00, 0x2A00)
        pf.bcond(0x1, "dig_frac")
        pf.h(0x230A, 0x435D, 0x186D)    # int_part = int_part*10 + d
        pf.b("loop")
        pf.lbl("dig_frac")
        pf.h(0x2AFF)
        pf.bcond(0x0, "invalid")
        pf.h(0x4351, 0x1876)
        pf.h(0x2A64)
        pf.bcond(0x1, "chk_w10")
        pf.h(0x220A, 0x9200)            # dec_weight = 10
        pf.b("loop")
        pf.lbl("chk_w10")
        pf.h(0x2A0A)
        pf.bcond(0x1, "set_w_done")
        pf.h(0x2201, 0x9200)            # dec_weight = 1
        pf.b("loop")
        pf.lbl("set_w_done")
        pf.h(0x22FF, 0x9200)            # dec_weight = 255 (next digit is 4th dp -> invalid)
        pf.b("loop")
        pf.lbl("not_digit")
        pf.h(0x2F03)
        pf.bcond(0x2, "invalid")        # bhs invalid
        pf.h(0x282E)
        pf.bcond(0x1, "invalid")
        pf.h(0x9A00, 0x2A00)
        pf.bcond(0x1, "invalid")
        pf.h(0x2264, 0x9200)            # dec_weight = 100
        pf.b("loop")
        pf.lbl("invalid")
        pf.h(0x9A01, 0x2302, 0x431A, 0x9201)  # flags |= 2 (invalid)
        pf.lbl("parse_done")
        # Always restore Rival Name
        pf.ldr_lit(0, rival_save_ram)
        pf.h(0x1C21, 0xC80C, 0xC10C, 0xC80C, 0xC10C)
        # Validate flags == 1 and range per mode (r7: 0=EXP, 1=Catch, 3=ExpAll 0..100, 4=Shiny 1..8192)
        pf.h(0x9801, 0x2801)
        pf.bcond(0x1, "mark_invalid")
        pf.h(0x2F04)
        pf.bcond(0x1, "chk_0_100")
        pf.h(0x2D00)
        pf.bcond(0x0, "mark_invalid")
        pf.ldr_lit(1, 8192)
        pf.h(0x428D)
        pf.bcond(0x8, "mark_invalid")
        pf.b("store")
        pf.lbl("chk_0_100")
        pf.h(0x2D64)
        pf.bcond(0x8, "mark_invalid")
        pf.bcond(0x1, "store")
        pf.h(0x2E00)                    # int_part == 100: frac_milli must be 0
        pf.bcond(0x1, "mark_invalid")
        pf.lbl("store")
        pf.bl(0x020072FC)               # SaveControl_Get
        pf.h(0x2800)
        pf.bcond(0x0, "exit")
        pf.h(0x212D)
        pf.bl(0x02017A5C)               # EventWork base -> r0
        pf.h(0x2800)
        pf.bcond(0x0, "exit")
        pf.h(0x2F00)
        pf.bcond(0x1, "chk_store_catch")
        pf.h(0x21CC, 0x0089, 0x3102, 0x5245)
        pf.h(0x21D5, 0x0089, 0x3102, 0x5246)
        pf.b("mark_valid")
        pf.lbl("chk_store_catch")
        pf.h(0x2F01)
        pf.bcond(0x1, "chk_store_expall")
        pf.h(0x21CC, 0x0089, 0x5245)
        pf.h(0x21D6, 0x0089, 0x5246)
        pf.b("mark_valid")
        pf.lbl("chk_store_expall")
        pf.h(0x2F03)
        pf.bcond(0x1, "store_shiny")
        pf.h(0x3501)
        pf.h(0x21C5, 0x0089, 0x3102, 0x5245)
        pf.b("mark_valid")
        pf.lbl("store_shiny")
        pf.h(0x21CB, 0x0089, 0x5245)
        pf.lbl("mark_valid")
        pf.h(0x2201, 0x21D6, 0x0089, 0x3102, 0x5242)  # var 16813 (+0x35A) = 1 (valid)
        pf.b("exit")
        pf.lbl("mark_invalid")
        pf.bl(0x020072FC)
        pf.h(0x2800)
        pf.bcond(0x0, "exit")
        pf.h(0x212D)
        pf.bl(0x02017A5C)
        pf.h(0x2800)
        pf.bcond(0x0, "exit")
        pf.h(0x2200, 0x21D6, 0x0089, 0x3102, 0x5242)  # var 16813 (+0x35A) = 0 (invalid)
        pf.b("exit")
        pf.lbl("cancel_restore")
        pf.ldr_lit(0, rival_save_ram)
        pf.h(0x1C21, 0xC80C, 0xC10C, 0xC80C, 0xC10C)
        pf.lbl("exit")
        pf.h(0xB003, 0xBDF0)
        parse_frac_patch = pf.finish()
        assert len(parse_frac_patch) <= 0x200, f"parse_frac_patch too big: {len(parse_frac_patch)}"
        arm9[parse_frac_off : parse_frac_off + len(parse_frac_patch)] = parse_frac_patch

        # Unified MapChangeFlyWarp dispatcher at cmd28a_dwc_ram (dwc_base + 0x300):
        # mode 0=Teleport, 1=Dig, 2=Flash, 3=BackupRival, 4..8=parse_frac(mode-4), 9=RefreshFieldBGM
        cb = _ThumbBuilder(cmd28a_dwc_ram)
        cb.h(0xB538, 0x1C0D)
        cb.bl(0x020159E8)               # VM_ReadU16 -> mode
        cb.h(0x1C04, 0x1C28)
        cb.bl(ov36_ram - 0x2A494)       # GetGameSys -> r0
        cb.h(0x1C05)
        cb.h(0x2C02)
        cb.bcond(0x1, "chk_m3")
        cb.bl(flash_ram)
        cb.h(0x2000, 0xBD38)
        cb.lbl("chk_m3")
        cb.h(0x2C03)
        cb.bcond(0x1, "chk_m9")
        cb.bl(backup_rival_ram)
        cb.h(0x2000, 0xBD38)
        cb.lbl("chk_m9")
        cb.h(0x2C09)
        cb.bcond(0x1, "chk_m45")
        cb.bl(0x02016AD8)               # GSYS_GetGameData(gsys) -> r0
        cb.h(0x1C01, 0x888A)
        cb.h(0x23C5, 0x009B, 0x58C8)
        cb.h(0x2800)
        cb.bcond(0x0, "m9_done")
        cb.h(0x2300, 0x6083)
        cb.bl(0x02030010 + (0x2C if is_white2 else 0))  # FieldSnd_SetBGMOnPlayerExStateChange(fieldSound, gameData, zoneId)
        cb.lbl("m9_done")
        cb.h(0x2000, 0xBD38)
        cb.lbl("chk_m45")
        cb.h(0x2C04)
        cb.bcond(0xB, "chk_tp_dig")
        cb.h(0x1F21)
        cb.bl(parse_frac_ram)
        cb.h(0x2000, 0xBD38)
        cb.lbl("chk_tp_dig")
        cb.h(0x2C00)
        cb.bcond(0x1, "do_dig")
        cb.bl(ov36_ram - 0x18AC)        # CreateTeleportEvent
        cb.b("run_evt")
        cb.lbl("do_dig")
        cb.bl(ov36_ram - 0x1900)        # CreateDigEvent
        cb.lbl("run_evt")
        cb.h(0x1C04, 0x1C28)
        cb.bl(0x02016AE8)
        cb.h(0x1C21)
        cb.bl(0x02016D68)
        cb.h(0x2001, 0xBD38)
        cmd28a_dwc_patch = cb.finish()
        assert len(cmd28a_dwc_patch) <= 0x80, f"cmd28a_dwc_patch too big: {len(cmd28a_dwc_patch)}"
        arm9[cmd28a_dwc_off : cmd28a_dwc_off + len(cmd28a_dwc_patch)] = cmd28a_dwc_patch

        cmd28a_tramp = (
            b"\x00\xb5"
            + _encode_thumb_bl(cmd28a_ram + 0x02, cmd28a_dwc_ram)
            + b"\x00\xbd"
        )
        assert len(cmd28a_tramp) == 8
        ov36_data[cmd28a_off : cmd28a_off + len(cmd28a_tramp)] = cmd28a_tramp

        # Patch button-to-action mapper in ov36 + 0x278a
        ov36_data[0x278A:0x2798] = (
            b"\x01\x40"
            b"\x11\x43"
            b"\xe9\x63"
            b"\xaa\x6a"
            b"\x81\x21"
            b"\xc9\x00"
            b"\x11\x42"
        )

        tramp_off = 0x28C98
        tramp_ram = ov36.ramAddress + tramp_off
        field_start_script_addr = ov_table[12].ramAddress + 0x32AC
        open_x_menu_addr = ov_table[12].ramAddress + 0xA3E4

        tramp_patch = (
            b"\x10\xb5"
            b"\x06\x4b"
            b"\x1b\x88"
            b"\x1b\x09"
            b"\x02\xd3"
            + _encode_thumb_bl(tramp_ram + 0x0A, open_x_menu_addr)
            + b"\x10\xbd"
            + b"\x13\x1c"
            + b"\x03\x49"
            + b"\x00\x22"
            + _encode_thumb_bl(tramp_ram + 0x16, field_start_script_addr)
            + b"\x10\xbd"
            + b"\x30\x01\x00\x04"
            + (10091).to_bytes(4, "little")
        )
        ov36_data[tramp_off : tramp_off + len(tramp_patch)] = tramp_patch
        ov36_data[0x21F0:0x21F4] = _encode_thumb_bl(ov36.ramAddress + 0x21F0, tramp_ram)
        ov36_data[0x2652:0x2656] = _encode_thumb_bl(ov36.ramAddress + 0x2652, tramp_ram)

        ov36.data = bytes(ov36_data)
        rom.files[ov36.fileID] = ov36.save(compress=ov36.compressed)

    rom.arm9OverlayTable = saveOverlayTable(ov_table)

    # ARM9 season engine hook
    try:
        from ..nds_compat import codeCompression
    except (ImportError, ValueError):
        try:
            from worlds.pokemon_b2w2.nds_compat import codeCompression
        except (ImportError, ValueError):
            from nds_compat import codeCompression

    season_rt_addr = 0x02034F98 if is_white2 else 0x02034F6C

    arm9 = getattr(rom, "_decompressed_arm9", None)
    if arm9 is None:
        arm9 = bytearray(codeCompression.decompress(rom.arm9))
        rom._decompressed_arm9 = arm9
    arm9_base = rom.arm9RamAddress

    arm9_delta = 0x2C if is_white2 else 0
    season_rt_patch = (
        b"\x08\xb5"
        + _encode_thumb_bl(season_rt_addr + 0x02, 0x020072FC)
        + b"\x2d\x21"
        + _encode_thumb_bl(season_rt_addr + 0x08, 0x02017A5C)
        + b"\xd0\x21"
        + b"\x89\x00"
        + b"\x40\x5c"
        + b"\xc0\x46"
        + b"\x03\x21"
        + b"\x08\x40"
        + b"\x08\xbd"
    )
    season_rt_off = season_rt_addr - arm9_base
    arm9[season_rt_off : season_rt_off + len(season_rt_patch)] = season_rt_patch
