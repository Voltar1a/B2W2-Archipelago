from __future__ import annotations

import struct
import textwrap
from typing import TYPE_CHECKING, Any

from .world_leaders_data import (
    CHAMPION_TO_REGION,
    REGION_CHAMPIONS,
    REGION_LEADERS,
    WORLD_LEADER_BY_KEY,
    WORLD_LEADERS,
    WorldLeaderDef,
)

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom


def _prefix_speaker(name: str, text: str, max_width: int = 36) -> str:
    normalized = text.replace("[End][NextLine]", "[End]").strip()
    if not normalized.startswith(f"{name}:"):
        normalized = f"{name}: {normalized}"
    pages: list[str] = []
    for raw_page in normalized.split("[End]"):
        flat = raw_page.replace("[Scroll][NextLine]", " ").replace("[NextLine]", " ").strip()
        if not flat:
            continue
        lines = textwrap.wrap(flat, width=max_width, break_long_words=False, break_on_hyphens=False) or [flat]
        page_str = lines[0]
        for idx, line in enumerate(lines[1:], start=1):
            sep = "[NextLine]" if idx == 1 else "[Scroll][NextLine]"
            page_str += sep + line
        pages.append(page_str)
    return "[End]".join(pages)


# Return all standalone WorldLeaderDef entries when World Leaders or the living_legend goal is
def get_active_world_leaders(options: dict[str, Any]) -> tuple[WorldLeaderDef, ...]:
    standalone = tuple(sf for sf in WORLD_LEADERS if not sf.partner_only)
    sf_opt = options.get("world_leaders", False)
    goal_opt = options.get("goal", [])
    goals = [str(g).casefold() for g in goal_opt] if isinstance(goal_opt, (list, set, tuple)) else [str(goal_opt).casefold()]
    if "living_legend" in goals or "world_leaders" in goals:
        return standalone
    if isinstance(sf_opt, bool):
        return standalone if sf_opt else ()
    if str(sf_opt).casefold() in ("true", "1", "all", "gym_leaders", "champions", "2", "3"):
        return standalone
    return ()


def _bl_encode(from_addr: int, to_addr: int) -> bytes:
    off = (to_addr - (from_addr + 4)) & 0x7FFFFF
    hi = 0xF000 | ((off >> 12) & 0x7FF)
    lo = 0xF800 | ((off >> 1) & 0x7FF)
    return struct.pack("<2H", hi, lo)


# Install the ov036 battle BGM hook (must run after arm9 is decompressed by apply_qol_patches)
def apply_world_leaders_bgm_hook(rom: "NintendoDSRom", is_white2: bool, options: dict[str, Any]) -> None:
    if not get_active_world_leaders(options):
        return
    _install_bgm_hook(rom, is_white2)


def _install_bgm_hook(rom: "NintendoDSRom", is_white2: bool) -> None:
    try:
        from ..nds_compat import saveOverlayTable
    except (ImportError, ValueError):
        from nds_compat import saveOverlayTable

    ov_table = rom.loadArm9Overlays([36])
    if 36 not in ov_table:
        return

    ov36_entry = ov_table[36]
    ov36 = bytearray(ov36_entry.data)
    pat = bytes.fromhex("f0b583b000910121151c1c1c0126")
    idx = ov36.find(pat)
    if idx == -1 or ov36[idx + 0x20 : idx + 0x24] != b"\x0e\x2f\x08\xd2":
        return

    decompressed = getattr(rom, "_decompressed_arm9", None)
    arm9 = decompressed if decompressed is not None else bytearray(rom.arm9)
    arm9_base = rom.arm9RamAddress
    freespot_pat = b"\xf8\x43\x2d\xe9\x00\x60\xa0\xe1\xba\x30\xd6\xe1\x01\x50\xa0\xe1\x02\x40\xa0\xe1\x20\x00\x53\xe3"
    freespot_idx = arm9.find(freespot_pat)
    dwc_base = (arm9_base + freespot_idx) if freespot_idx != -1 else (0x02059178 if is_white2 else 0x0205914C)

    # Tiny helper at dwc_base + 0x200 to save r0 (trainerId) into [sp, #8] at ov36 + 0x04
    save_addr = dwc_base + 0x200
    save_off = save_addr - arm9_base
    save_stub = struct.pack(
        "<4H",
        0x9100,
        0x9002,
        0x2101,
        0x4770,
    )
    arm9[save_off : save_off + len(save_stub)] = save_stub

    hook_addr = dwc_base + 0x208
    hook_off = hook_addr - arm9_base
    sf_slot_addr = dwc_base + 0x298
    vs_entry_addr = dwc_base + 0x29C
    vs_hook_addr = dwc_base + 0x2A8
    heap_hook_addr = dwc_base + 0x2D0

    # BGM + VS-bar cut-in trigger hook at dwc_base + 0x208 (0x90 bytes, ends at 0x298)
    stub = bytearray()
    stub += struct.pack(
        "<30H",
        0x9A02,
        0x4B0E,
        0x429A,
        0xD310,
        0x1AD2,
        0x2A26,
        0xD20D,
        0x4B0C,
        0x601A,
        0x0052,
        0xA30B,
        0x5A9B,
        0x8023,
        0x230B,
        0x602B,
        0xB003,
        0x4672,
        0x3210,
        0x4710,
        0x0000,
        0x0000,
        0x4B05,
        0x22FF,
        0x601A,
        0x2F0E,
        0xD200,
        0x4770,
        0x4672,
        0x3212,
        0x4710,
    )
    stub += struct.pack("<2I", 814, sf_slot_addr)
    bgm_by_tid = {sf.trainer_id: sf.bgm_id for sf in WORLD_LEADERS}
    for i in range(len(WORLD_LEADERS)):
        stub += struct.pack("<H", bgm_by_tid[814 + i])
    if len(stub) % 4:
        stub += b"\x00\x00"
    assert len(stub) == 0x90
    arm9[hook_off : hook_off + len(stub)] = stub

    # Static RAM state: sf_slot (4B = 0xFF) + vs_entry_buf (12B = {0, 0, 0x52947fff})
    slot_off = sf_slot_addr - arm9_base
    arm9[slot_off : slot_off + 16] = struct.pack("<4I", 0xFF, 0, 0, 0x52947FFF)

    # Locate ov36 VS-bar hooks:
    p_heap = ov36.find(bytes.fromhex("a2008958884201d2"))
    p_vs = -1
    for off in range(0, len(ov36) - 10, 2):
        if ov36[off : off + 2] == b"\x20\x1c" and ov36[off + 6 : off + 10] == b"\x04\x1c\x22\x68":
            p_vs = off + 2
            break

    if p_heap != -1 and p_vs != -1:
        # Decode original ov147:GetVsEntry target address from the BL at p_vs
        h1, h2 = struct.unpack_from("<HH", ov36, p_vs)
        imm = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if imm & 0x400000:
            imm -= 0x800000
        ov147_get_vs = ov36_entry.ramAddress + p_vs + 4 + imm

        # vs_hook at dwc_base + 0x2A8 (0x28 bytes, ends at 0x2D0)
        vs_stub = struct.pack(
            "<16H",
            0x4A07,
            0x6811,
            0x2926,
            0xD209,
            0x23FF,
            0x6013,
            0x1D10,
            0x1C0B,
            0x3375,
            0x6003,
            0x1C0B,
            0x3313,
            0x6043,
            0x4770,
            0x4B01,
            0x4718,
        ) + struct.pack("<2I", sf_slot_addr, ov147_get_vs | 1)
        assert len(vs_stub) == 0x28
        vs_off = vs_hook_addr - arm9_base
        arm9[vs_off : vs_off + len(vs_stub)] = vs_stub

        # heap_hook at dwc_base + 0x2D0 (0x14 bytes, ends at 0x2E4)
        heap_stub = struct.pack(
            "<8H",
            0x2C75,
            0xD301,
            0x4902,
            0x4770,
            0x00A2,
            0x5889,
            0x4770,
            0x0000,
        ) + struct.pack("<I", 0xE570)
        assert len(heap_stub) == 0x14
        heap_off = heap_hook_addr - arm9_base
        arm9[heap_off : heap_off + len(heap_stub)] = heap_stub

        ov36[p_vs : p_vs + 4] = _bl_encode(ov36_entry.ramAddress + p_vs, vs_hook_addr)
        ov36[p_heap : p_heap + 4] = _bl_encode(ov36_entry.ramAddress + p_heap, heap_hook_addr)

    # Guard ov12 SetTrainerFlag(ev_work, tid) so World Leader trainers (tid >= 814)
    ov12_table = rom.loadArm9Overlays([12])
    ov12_entry = ov12_table.get(12)
    if ov12_entry is not None:
        ov12 = bytearray(ov12_entry.data)
        tr_flag_pat = bytes.fromhex("5f2212018918")
        hits = []
        pos = 0
        while True:
            idx12 = ov12.find(tr_flag_pat, pos)
            if idx12 == -1:
                break
            hits.append(idx12)
            pos = idx12 + 2
        if len(hits) >= 2:
            # hits[0]=CheckTrainerFlag, hits[1]=SetTrainerFlag, hits[2]=ResetTrainerFlag
            set_pool_off = hits[1] + 0x10
            orig_flag_set = struct.unpack_from("<I", ov12, set_pool_off)[0]
            set_guard_addr = dwc_base + 0x2E4
            set_guard_stub = struct.pack(
                "<6H",
                0x4A02,
                0x4291,
                0xD201,
                0x4B02,
                0x4718,
                0x4770,
            ) + struct.pack("<2I", 0x5F0 + 814, orig_flag_set)
            assert len(set_guard_stub) == 0x14
            sg_off = set_guard_addr - arm9_base
            arm9[sg_off : sg_off + len(set_guard_stub)] = set_guard_stub
            struct.pack_into("<I", ov12, set_pool_off, set_guard_addr | 1)
            ov12_entry.data = bytes(ov12)
            rom.files[ov12_entry.fileID] = ov12_entry.save(compress=ov12_entry.compressed)

    if decompressed is None:
        rom.arm9 = bytes(arm9)

    save_from_addr = ov36_entry.ramAddress + idx + 0x04
    ov36[idx + 0x04 : idx + 0x08] = _bl_encode(save_from_addr, save_addr)
    from_addr = ov36_entry.ramAddress + idx + 0x20
    ov36[idx + 0x20 : idx + 0x24] = _bl_encode(from_addr, hook_addr)
    ov36_entry.data = bytes(ov36)
    rom.files[ov36_entry.fileID] = ov36_entry.save(compress=ov36_entry.compressed)
    full_ov_table = rom.loadArm9Overlays()
    full_ov_table[36] = ov36_entry
    if ov12_entry is not None:
        full_ov_table[12] = ov12_entry
    rom.arm9OverlayTable = saveOverlayTable(full_ov_table)


# Inject World Leader trainers, overworld NPCs, Yes/No scripts, dialogue, and BGM hook
def apply_world_leaders(rom: "NintendoDSRom", is_white2: bool, options: dict[str, Any]) -> None:
    active = get_active_world_leaders(options)
    if not active:
        return

    try:
        from ..nds_compat import NARC
    except (ImportError, ValueError):
        from nds_compat import NARC

    from .script_editing import Line, assemble, disassemble
    from .text import Entry, decode, encode, insert_line

    from .world_leader_cutins import apply_world_leader_cutin_assets
    from .world_leaders_data import PWT_TEAMS, WORLD_LEADER_MID_BATTLE, WORLD_LEADER_POST_WIN

    # Resolve Trainersanity message IDs for World Leaders (text_437 slots after loc_check_info)
    _sd_loc_info = options.get("loc_check_info", {}) or {}
    _sd_all_flags = sorted(int(k) for k in _sd_loc_info.keys())
    _sd_wl_tr_info = options.get("wl_trainer_check_info", {}) or {}
    _sd_wl_tr_flags = sorted(int(k) for k in _sd_wl_tr_info.keys())
    _wl_base_tid = 21 + len(_sd_all_flags)
    _wl_trainer_flag_to_text_id: dict[int, int] = {
        f_id: _wl_base_tid + i for i, f_id in enumerate(_sd_wl_tr_flags)
    }
    _loc_flag_to_text_id: dict[int, int] = {
        f_id: 21 + i for i, f_id in enumerate(_sd_all_flags)
    }
    _gifts_on_wl = bool(options.get("shuffle_npc_gifts", True))

    apply_world_leader_cutin_assets(rom)

    # Append trainer data (a/0/9/1), parties (a/0/9/2), names (a/0/0/2[382]),
    # class names (a/0/0/2[383]), and in-battle defeat messages (a/0/8/9, a/0/9/0, a/0/0/2[381])
    n91 = NARC(rom.getFileByName("a/0/9/1"))
    n92 = NARC(rom.getFileByName("a/0/9/2"))
    n02 = NARC(rom.getFileByName("a/0/0/2"))
    n89 = NARC(rom.getFileByName("a/0/8/9"))
    n90 = NARC(rom.getFileByName("a/0/9/0"))
    tr_names = decode(n02.files[382])
    cls_names = decode(n02.files[383])
    tr_msgs = decode(n02.files[381])
    trtbl = bytearray(n89.files[0])
    trtbl_ofs = bytearray(n90.files[0])

    max_tid = max(sf.trainer_id for sf in WORLD_LEADERS)
    while len(n91.files) <= max_tid:
        n91.files.append(b"\x00" * 20)
    while len(n92.files) <= max_tid:
        n92.files.append(b"\x00" * 8)
    while len(trtbl_ofs) < (max_tid + 1) * 2:
        trtbl_ofs += struct.pack("<H", len(trtbl))

    all_pwt_by_species = {
        sp: (item, mvs)
        for mons in PWT_TEAMS.values()
        for sp, item, mvs in mons
    }

    for sf in WORLD_LEADERS:
        pwt_by_species = {sp: (item, mvs) for sp, item, mvs in PWT_TEAMS.get(sf.key, ())}
        max_lvl = max(lvl for _, lvl in sf.party)
        use_pwt_sets = (max_lvl >= 32) and all(
            (sp in pwt_by_species or sp in all_pwt_by_species) for sp, _ in sf.party
        )

        tdata = bytearray(20)
        tdata[0] = 3 if use_pwt_sets else 2  # 3 = PWT moves + item, 2 = level-up + item
        tdata[1] = sf.trainer_class
        tdata[2] = 0 if sf.key in ("steven", "wallace", "tate_liza", "liza") else sf.battle_type
        tdata[3] = len(sf.party)
        tdata[12] = 0x87 if sf.battle_type == 1 else 7
        tdata[17] = 30  # prize money multiplier
        n91.files[sf.trainer_id] = bytes(tdata)

        pdata = bytearray()
        for idx, (sp, level) in enumerate(sf.party):
            is_ace = (idx == len(sf.party) - 1)
            item = 158 if is_ace else 0  # Ace holds Sitrus Berry; others hold nothing
            if use_pwt_sets:
                _, mvs = pwt_by_species.get(sp) or all_pwt_by_species[sp]
                pdata += struct.pack("<9H", 100, level, sp, 0, item, mvs[0], mvs[1], mvs[2], mvs[3])
            else:
                pdata += struct.pack("<5H", 100, level, sp, 0, item)
        n92.files[sf.trainer_id] = bytes(pdata)

        tr_label = "Tate" if sf.key == "tate_liza" else sf.name
        insert_line(tr_names, 0, sf.trainer_id, tr_label)
        cls_label = "Pokémon Trainer" if sf.key == "red" else ("Champion" if sf.tier == "champion" else "Gym Leader")
        insert_line(cls_names, 0, sf.trainer_class, cls_label)

        # In-battle messages: first turn (17), last Pokémon (19), last Pokémon low HP (20), defeat (1)
        struct.pack_into("<H", trtbl_ofs, sf.trainer_id * 2, len(trtbl))
        lose_line = sf.dialogue[3].replace("[End][NextLine]", "[End]")
        mid_lines = WORLD_LEADER_MID_BATTLE.get(sf.key)
        entries_to_add: list[tuple[int, str]] = []
        if mid_lines is not None:
            entries_to_add.append((17, mid_lines[0]))
            entries_to_add.append((19, mid_lines[1]))
            entries_to_add.append((20, mid_lines[2]))
        entries_to_add.append((1, lose_line))
        for mtype, msg_text in entries_to_add:
            msg_idx = len(trtbl) // 4
            trtbl += struct.pack("<2H", sf.trainer_id, mtype)
            insert_line(tr_msgs, 0, msg_idx, msg_text)

    n89.files[0] = bytes(trtbl)
    n90.files[0] = bytes(trtbl_ofs)
    n02.files[381] = encode(tr_msgs)
    n02.files[382] = encode(tr_names)
    n02.files[383] = encode(cls_names)
    rom.setFileByName("a/0/8/9", n89.save())
    rom.setFileByName("a/0/9/0", n90.save())
    rom.setFileByName("a/0/9/1", n91.save())
    rom.setFileByName("a/0/9/2", n92.save())
    rom.setFileByName("a/0/0/2", n02.save())

    # Spawn overworld NPCs (a/1/2/6), scripts (a/0/5/6), and dialogue (a/0/0/3)
    zd = NARC(rom.getFileByName("a/0/1/2")).files[0]
    n126 = NARC(rom.getFileByName("a/1/2/6"))
    n56 = NARC(rom.getFileByName("a/0/5/6"))
    n03 = NARC(rom.getFileByName("a/0/0/3"))

    for sf in active:
        scr_id, _, txt_id = struct.unpack("<3H", zd[sf.zone_id * 48 + 6 : sf.zone_id * 48 + 12])
        ent_id = struct.unpack("<H", zd[sf.zone_id * 48 + 22 : sf.zone_id * 48 + 24])[0]

        # Text bank: normalize [End][NextLine] -> [End] for continuous textboxes and add post-win gift/farewell
        txt_file = decode(n03.files[txt_id])
        base_msg = len(txt_file[0])
        post_gift_txt, post_farewell_txt = WORLD_LEADER_POST_WIN[sf.key]

        greeting_msg_text: str | None = None
        locked_msg_text: str | None = None
        unlocked_msg_text: str | None = None
        wallace_greeting_text: str | None = None
        wallace_locked_text: str | None = None
        wallace_unlocked_text: str | None = None
        champ_leader_msgs: list[tuple[int, str]] = []
        if sf.key == "blue":
            greeting_msg_text = (
                "Small town, big ocean view--not a bad spot to take a breather! "
                "I'm Blue, and I just stopped by Nuvema to check out Unova."
            )
            locked_msg_text = (
                "C'mon! I'm not gonna fight you until you've beaten all 8 Kanto Gym Leaders![End]"
                "You still have [c_100_#1_0] left to beat. Want me to remind you who's left?"
            )
            unlocked_msg_text = (
                "Alright! Now we're talking! You actually beat all 8 Kanto Gym Leaders![End]"
                "I am the most powerful Trainer in the world--let's see what you've got!"
            )
        elif sf.key == "lance":
            greeting_msg_text = (
                "Making it this far along Victory Road speaks volumes about your resolve. "
                "I'm Lance--the quiet of these ruins drew my dragons here to train."
            )
            locked_msg_text = (
                "Your spirit is admirable, Trainer, but a true challenger earns the right first.[End]"
                "You still have [c_100_#1_0] Johto Gym Leaders left to defeat. Shall I tell you who remains?"
            )
            unlocked_msg_text = (
                "Magnificent! You've bested all eight Johto Gym Leaders.[End]"
                "I've been waiting for you--prepare to face the full might of my dragons!"
            )
        elif sf.key == "steven":
            greeting_msg_text = (
                "Oh, hello there. Wallace and I came down here to examine the rare stones buried in these ruins."
            )
            wallace_greeting_text = (
                "And what a magnificent stage this ancient chamber makes--don't you agree, Steven?"
            )
            locked_msg_text = (
                "Your Pokémon look promising, though you still have [c_100_#1_0] Hoenn Gym Leaders left to defeat."
            )
            wallace_locked_text = (
                "Once you've bested all eight, return here and dance with us in battle![End]"
                "Would you like us to list who still awaits you?"
            )
            unlocked_msg_text = (
                "You've defeated every single Gym Leader in Hoenn. Truly remarkable."
            )
            wallace_unlocked_text = (
                "Then there is no holding back! Show us the brilliance of your bond in a Double Battle!"
            )
        elif sf.key == "red":
            greeting_msg_text = (
                "... ... ...[End]"
                "(Red stands silently in the untouched wilds.)"
            )
            ll_regions_raw = options.get("living_legend_regions", ["kanto", "johto", "hoenn", "sinnoh"])
            ll_regions = [str(r).casefold() for r in ll_regions_raw] if isinstance(ll_regions_raw, (list, set, tuple)) else ["kanto", "johto", "hoenn", "sinnoh"]
            if not ll_regions:
                ll_regions = ["kanto", "johto", "hoenn", "sinnoh"]
            req_champs = min(int(options.get("living_legend_champions_required", 4)), len(ll_regions))
            if req_champs > 0:
                locked_msg_text = (
                    f"... ... ...[NextLine](Red glances away silently.)[End]"
                    f"(Defeat {req_champs} regional Champions[NextLine]before challenging Red.)"
                )
                unlocked_msg_text = (
                    "(Red nods--he recognizes the Champions[NextLine]"
                    "you've defeated.)"
                )

        if sf.key in CHAMPION_TO_REGION:
            _reg_k = CHAMPION_TO_REGION[sf.key]
            for _lk in REGION_LEADERS[_reg_k]:
                _ld = WORLD_LEADER_BY_KEY[_lk]
                _loc_area = _ld.location_name.replace(f" - {_ld.name} & Wallace", "").replace(f" - {_ld.name}", "")
                if len(_loc_area) > 34:
                    _loc_area = _ld.location_name.split(" - ")[0]
                champ_leader_msgs.append((_ld.flag_id, f"- {_ld.name}[NextLine]({_loc_area})"))

        entries_txt = [
            _prefix_speaker(sf.name, sf.dialogue[0]),
            _prefix_speaker(sf.name, sf.dialogue[1]),
            _prefix_speaker(sf.name, sf.dialogue[2]),
            _prefix_speaker(sf.name, post_gift_txt),
            _prefix_speaker(sf.name, post_farewell_txt),
            _prefix_speaker(sf.name, sf.dialogue[4]),
        ]
        msg_greeting = -1
        msg_locked = -1
        msg_unlocked = -1
        msg_w_greeting = -1
        msg_w_locked = -1
        msg_w_unlocked = -1
        msg_champ_leaders: list[tuple[int, int]] = []
        msg_wake_short = -1
        msg_need_two = -1
        if sf.key == "crasher_wake":
            msg_wake_short = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker(sf.name, "Back for more? Ready to ride my tidal wave now, challenger?"))
        if sf.battle_type == 1:
            msg_need_two = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker(sf.name, "Come back when you have at[NextLine]least two Pokémon that can battle!"))
        if greeting_msg_text is not None:
            msg_greeting = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker(sf.name, greeting_msg_text))
        if wallace_greeting_text is not None:
            msg_w_greeting = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker("Wallace", wallace_greeting_text))
        if locked_msg_text is not None:
            msg_locked = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker(sf.name, locked_msg_text))
        if wallace_locked_text is not None:
            msg_w_locked = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker("Wallace", wallace_locked_text))
        if unlocked_msg_text is not None:
            msg_unlocked = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker(sf.name, unlocked_msg_text))
        if wallace_unlocked_text is not None:
            msg_w_unlocked = base_msg + len(entries_txt)
            entries_txt.append(_prefix_speaker("Wallace", wallace_unlocked_text))
        for _lf, _ltxt in champ_leader_msgs:
            _lmid = base_msg + len(entries_txt)
            entries_txt.append(_ltxt)
            msg_champ_leaders.append((_lf, _lmid))
        for idx_msg, text_str in enumerate(entries_txt):
            insert_line(txt_file, 0, base_msg + idx_msg, text_str)
        n03.files[txt_id] = encode(txt_file)

        msg_intro = base_msg
        msg_no = base_msg + 1
        msg_yes = base_msg + 2
        msg_post_gift = base_msg + 3
        msg_post_farewell = base_msg + 4
        msg_repeat = base_msg + 5

        def gift_cmds() -> list[Line]:
            return [
                Line("command", ["StackPush", 32768]),
                Line("command", ["StackPush", 32769]),
                Line("command", ["WorkSetConst", 32768, 50]),
                Line("command", ["WorkSetConst", 32769, 1]),
                Line("command", ["RTCallGlobal", 2805]),
                Line("command", ["StackPop", 32769]),
                Line("command", ["StackPop", 32768]),
            ]

        def trainer_check_cmds(f_id: int) -> list[Line]:
            t_id = _wl_trainer_flag_to_text_id.get(f_id)
            if t_id is None and not _gifts_on_wl:
                t_id = _loc_flag_to_text_id.get(f_id)
            if t_id is None:
                return []
            return [
                Line("command", ["StackPush", 32768]),
                Line("command", ["StackPush", 32769]),
                Line("command", ["WorkSetConst", 16798, t_id]),
                Line("command", ["WorkSetConst", 32768, 639]),
                Line("command", ["WorkSetConst", 32769, 1]),
                Line("command", ["RTCallGlobal", 2805]),
                Line("command", ["StackPop", 32769]),
                Line("command", ["StackPop", 32768]),
            ]

        # Script bank
        sf_scr = disassemble(n56.files[scr_id])

        # Special case: Crasher Wake adapts his existing Route 18 cliff cutscene (Zone 387, scr0)
        if sf.key == "crasher_wake":
            idx_wbt = next(
                (i for i, l in enumerate(sf_scr.lines) if l.type == "command" and l.parts and l.parts[0] == "WbtIsTrainerBeaten"),
                -1,
            )
            idx_scr0 = sf_scr.find_label("scr0")
            idx_halt = next(
                (i for i, l in enumerate(sf_scr.lines) if l.type == "command" and l.parts == ["VMHalt"] and i > idx_wbt),
                len(sf_scr.lines) - 1,
            )
            idx_pgd = next(
                (i for i, l in enumerate(sf_scr.lines) if l.type == "command" and l.parts and l.parts[0] == "PlayerGetDir" and idx_scr0 < i < idx_wbt),
                -1,
            )
            if idx_scr0 != -1 and idx_wbt != -1 and idx_pgd != -1:
                # Crasher Wake is an existing NPC in Route 18 (uid 2, model 281) - not num_npcs
                _eb = n126.files[ent_id]
                _nf, _no = _eb[4], _eb[5]
                wake_npc = 2
                for _i in range(_no):
                    _u, _m = struct.unpack_from("<HH", _eb, 8 + _nf * 20 + _i * 36)
                    if _m == sf.obj_code:
                        wake_npc = _u
                        break
                wake_pre = [
                    Line("label", ["scr0"]),
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["FlagGet", sf.flag_id, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl_wake_check_seen"]),
                    Line("command", ["MsgActorEx", 1024, msg_repeat, wake_npc, 0, 0]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["VMJump", "lbl_wake_end"]),
                    Line("label", ["lbl_wake_check_seen"]),
                    Line("command", ["FlagGet", 2637, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl_wake_song"]),
                    Line("command", ["WorkSetConst", 32785, 1]),
                    Line("command", ["VMJump", "lbl_wake_turn"]),
                    Line("label", ["lbl_wake_song"]),
                    Line("command", ["WorkSetConst", 32785, 0]),
                    Line("command", ["FlagSet", 2637]),
                ]
                wake_mid = (
                    sf_scr.lines[idx_scr0 + 2 : idx_pgd]
                    + [Line("label", ["lbl_wake_turn"])]
                    + sf_scr.lines[idx_pgd:idx_wbt]
                )
                wake_body = (
                    [
                        Line("command", ["WorkCmpConst", 32785, 1]),
                        Line("command", ["VMJumpIf", 1, "lbl_wake_short"]),
                        Line("command", ["MsgActorEx", 1024, msg_intro, wake_npc, 0, 0]),
                        Line("command", ["VMJump", "lbl_wake_yn"]),
                        Line("label", ["lbl_wake_short"]),
                        Line("command", ["MsgActorEx", 1024, msg_wake_short, wake_npc, 0, 0]),
                        Line("label", ["lbl_wake_yn"]),
                        Line("command", ["YesNoWin", 32784]),
                        Line("command", ["StackPush", 32784]),
                        Line("command", ["StackPushConst", 0]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_wake_no"]),
                        Line("command", ["MsgActorEx", 1024, msg_yes, wake_npc, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgWinCloseAll"]),
                        Line("command", ["SingleTrainerBattle", sf.trainer_id, 0, 0]),
                        Line("command", ["StoreBattleResult", 32784]),
                        Line("command", ["StackPush", 32784]),
                        Line("command", ["StackPushConst", 1]),
                        Line("command", ["StackCmp", 1]),
                        Line("command", ["VMJumpIf", 255, "lbl_wake_lose"]),
                        Line("command", ["DisableTrainer"]),
                        Line("command", ["FlagSet", sf.flag_id]),
                    ]
                    + trainer_check_cmds(sf.flag_id)
                    + [
                        Line("command", ["MsgActorEx", 1024, msg_post_gift, wake_npc, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgWinCloseAll"]),
                    ]
                    + gift_cmds()
                    + [
                        Line("command", ["MsgActorEx", 1024, msg_post_farewell, wake_npc, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgWinCloseAll"]),
                        Line("command", ["VMJump", "lbl_wake_end"]),
                        Line("label", ["lbl_wake_lose"]),
                        Line("command", ["EndBattle"]),
                        Line("command", ["VMJump", "lbl_wake_end"]),
                        Line("label", ["lbl_wake_no"]),
                        Line("command", ["MsgActorEx", 1024, msg_no, wake_npc, 0, 0]),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgWinCloseAll"]),
                        Line("label", ["lbl_wake_end"]),
                        Line("command", ["RTFinishSubEvents"]),
                        Line("command", ["ActorUnlockAll"]),
                        Line("command", ["VMHalt"]),
                    ]
                )
                sf_scr.lines = (
                    sf_scr.lines[:idx_scr0]
                    + wake_pre
                    + wake_mid
                    + wake_body
                    + sf_scr.lines[idx_halt + 1:]
                )
                n56.files[scr_id] = assemble(sf_scr)
                continue

        new_scr_idx = len(sf_scr.script_links)
        sf_scr.script_links[new_scr_idx] = f"scr{new_scr_idx}"
        tag = f"sf_{sf.key}"
        lbl_chal = f"lbl_{tag}_chal"
        lbl_locked = f"lbl_{tag}_locked"
        lbl_no = f"lbl_{tag}_no"
        lbl_lose = f"lbl_{tag}_lose"
        lbl_end = f"lbl_{tag}_end"

        gate_cmds: list[Line] = []
        if sf.key in CHAMPION_TO_REGION:
            reg_key = CHAMPION_TO_REGION[sf.key]
            gate_cmds.append(Line("command", ["WorkSetConst", 32785, 0]))
            for idx_l, leader_key in enumerate(REGION_LEADERS[reg_key]):
                leader_flag = WORLD_LEADER_BY_KEY[leader_key].flag_id
                lbl_l_beat = f"lbl_{tag}_lbeat_{idx_l}"
                gate_cmds.extend([
                    Line("command", ["FlagGet", leader_flag, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 1, lbl_l_beat]),
                    Line("command", ["WorkAdd", 32785, 1]),
                    Line("label", [lbl_l_beat]),
                ])
            gate_cmds.extend([
                Line("command", ["WorkCmpConst", 32785, 0]),
                Line("command", ["VMJumpIf", 5, lbl_locked]),
            ])
        elif sf.key == "red" and msg_locked != -1:
            ll_regions_raw = options.get("living_legend_regions", ["kanto", "johto", "hoenn", "sinnoh"])
            ll_regions = [str(r).casefold() for r in ll_regions_raw] if isinstance(ll_regions_raw, (list, set, tuple)) else ["kanto", "johto", "hoenn", "sinnoh"]
            if not ll_regions:
                ll_regions = ["kanto", "johto", "hoenn", "sinnoh"]
            champ_flags = [REGION_CHAMPIONS[r][1] for r in ("kanto", "johto", "hoenn", "sinnoh") if r in ll_regions and r in REGION_CHAMPIONS]
            req_champs = min(int(options.get("living_legend_champions_required", 4)), max(1, len(champ_flags)))
            gate_cmds.append(Line("command", ["WorkSetConst", 32785, 0]))
            for idx_c, cf in enumerate(champ_flags):
                lbl_skip_c = f"lbl_{tag}_skip_{idx_c}"
                gate_cmds.extend([
                    Line("command", ["FlagGet", cf, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, lbl_skip_c]),
                    Line("command", ["WorkAdd", 32785, 1]),
                    Line("label", [lbl_skip_c]),
                ])
            gate_cmds.extend([
                Line("command", ["StackPush", 32785]),
                Line("command", ["StackPushConst", req_champs]),
                Line("command", ["StackCmp", 4]),
                Line("command", ["VMJumpIf", 255, lbl_locked]),
            ])
        npc_idx = n126.files[ent_id][5]

        def _msg_line(msg_id: int) -> Line:
            if sf.key == "tate_liza":
                return Line("command", ["MsgActor", 1024, msg_id, 0, 0])
            return Line("command", ["MsgActorEx", 1024, msg_id, npc_idx, 0, 0])

        def _msg_wallace(msg_id: int) -> Line:
            return Line("command", ["MsgActorEx", 1024, msg_id, npc_idx + 1, 0, 0])

        if msg_unlocked != -1:
            gate_cmds.extend([
                _msg_line(msg_unlocked),
                Line("command", ["InputWaitLast"]),
            ])
            if msg_w_unlocked != -1:
                gate_cmds.extend([
                    Line("command", ["MsgWinCloseAll"]),
                    _msg_wallace(msg_w_unlocked),
                    Line("command", ["InputWaitLast"]),
                ])

        locked_block: list[Line] = []
        if msg_locked != -1:
            locked_block.append(Line("label", [lbl_locked]))
            if sf.key in CHAMPION_TO_REGION:
                locked_block.append(Line("command", ["WordSetNumber", 0, 32785, 1]))
            locked_block.append(_msg_line(msg_locked))
            if msg_w_locked != -1:
                locked_block.extend([
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    _msg_wallace(msg_w_locked),
                ])
            if sf.key in CHAMPION_TO_REGION and msg_champ_leaders:
                lbl_no_list = f"lbl_{tag}_nolist"
                locked_block.extend([
                    Line("command", ["YesNoWin", 32784]),
                    Line("command", ["WorkCmpConst", 32784, 0]),
                    Line("command", ["VMJumpIf", 5, lbl_no_list]),
                    Line("command", ["MsgWinCloseAll"]),
                ])
                for idx_cl, (lf_id, l_mid) in enumerate(msg_champ_leaders):
                    lbl_cl_skip = f"lbl_{tag}_clskip_{idx_cl}"
                    locked_block.extend([
                        Line("command", ["FlagGet", lf_id, 32784]),
                        Line("command", ["WorkCmpConst", 32784, 1]),
                        Line("command", ["VMJumpIf", 1, lbl_cl_skip]),
                        _msg_line(l_mid),
                        Line("command", ["InputWaitLast"]),
                        Line("command", ["MsgWinCloseAll"]),
                        Line("label", [lbl_cl_skip]),
                    ])
                locked_block.extend([
                    Line("label", [lbl_no_list]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["VMJump", lbl_end]),
                ])
            else:
                locked_block.extend([
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgWinCloseAll"]),
                    Line("command", ["VMJump", lbl_end]),
                ])

        pre_gate_cmds: list[Line] = []
        if msg_greeting != -1:
            pre_gate_cmds.extend([
                _msg_line(msg_greeting),
                Line("command", ["InputWaitLast"]),
            ])
            if msg_w_greeting != -1:
                pre_gate_cmds.extend([
                    Line("command", ["MsgWinCloseAll"]),
                    _msg_wallace(msg_w_greeting),
                    Line("command", ["InputWaitLast"]),
                ])
            pre_gate_cmds.append(Line("command", ["MsgWinCloseAll"]))

        lbl_need_two = f"lbl_{sf.key}_need_two"
        double_check_cmds: list[Line] = (
            [
                Line("command", ["StorePartyCountMore", 32784, 2]),
                Line("command", ["StackPush", 32784]),
                Line("command", ["StackPushConst", 2]),
                Line("command", ["StackCmp", 4]),
                Line("command", ["VMJumpIf", 255, lbl_need_two]),
            ]
            if msg_need_two != -1
            else []
        )
        need_two_block: list[Line] = (
            [
                Line("label", [lbl_need_two]),
                _msg_line(msg_need_two),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["VMJump", lbl_end]),
            ]
            if msg_need_two != -1
            else []
        )

        # Norman stands on rotated Village Bridge rail 14 where PlayerGetDir is rotated
        # (0=Screen-Right/from left, 1=Screen-Left/from right, 2=Screen-Down/from above, 3=Screen-Up/from below),
        face_cmds: list[Line]
        face_acts: list[Line] = []
        if sf.key == "norman":
            face_cmds = [
                Line("command", ["PlayerGetDir", 32784]),
                Line("command", ["WorkCmpConst", 32784, 0]),
                Line("command", ["VMJumpIf", 1, "lbl_norman_face_w"]),
                Line("command", ["WorkCmpConst", 32784, 1]),
                Line("command", ["VMJumpIf", 1, "lbl_norman_face_e"]),
                Line("command", ["WorkCmpConst", 32784, 2]),
                Line("command", ["VMJumpIf", 1, "lbl_norman_face_n"]),
                Line("command", ["ActorCmdExec", npc_idx, "act_norman_s"]),
                Line("command", ["VMJump", "lbl_norman_face_done"]),
                Line("label", ["lbl_norman_face_w"]),
                Line("command", ["ActorCmdExec", npc_idx, "act_norman_w"]),
                Line("command", ["VMJump", "lbl_norman_face_done"]),
                Line("label", ["lbl_norman_face_e"]),
                Line("command", ["ActorCmdExec", npc_idx, "act_norman_e"]),
                Line("command", ["VMJump", "lbl_norman_face_done"]),
                Line("label", ["lbl_norman_face_n"]),
                Line("command", ["ActorCmdExec", npc_idx, "act_norman_n"]),
                Line("label", ["lbl_norman_face_done"]),
                Line("command", ["ActorCmdWait"]),
            ]
            face_acts = [
                Line("label", ["act_norman_s"]), Line("action", ["LookUp", 1]), Line("action", ["EndAction", 0]),
                Line("label", ["act_norman_n"]), Line("action", ["LookUp", 1]), Line("action", ["EndAction", 0]),
                Line("label", ["act_norman_e"]), Line("action", ["LookRight", 1]), Line("action", ["EndAction", 0]),
                Line("label", ["act_norman_w"]), Line("action", ["LookLeft", 1]), Line("action", ["EndAction", 0]),
            ]
        else:
            face_cmds = [Line("command", ["ActorSetEyeToEye"])]

        partner_tid = (
            WORLD_LEADER_BY_KEY["wallace"].trainer_id
            if sf.key == "steven"
            else (WORLD_LEADER_BY_KEY["liza"].trainer_id if sf.key == "tate_liza" else 0)
        )
        sf_scr.lines.extend(
            [
                Line("label", [f"scr{new_scr_idx}"]),
                Line("command", ["ActorPauseAll"]),
                Line("command", ["PlaySound", 1351]),
            ]
            + face_cmds
            + [
                Line("command", ["FlagGet", sf.flag_id, 32784]),
                Line("command", ["StackPush", 32784]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, lbl_chal]),
                _msg_line(msg_repeat),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["VMJump", lbl_end]),
                Line("label", [lbl_chal]),
            ]
            + pre_gate_cmds
            + gate_cmds
            + [
                _msg_line(msg_intro),
                Line("command", ["YesNoWin", 32784]),
                Line("command", ["StackPush", 32784]),
                Line("command", ["StackPushConst", 0]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, lbl_no]),
                _msg_line(msg_yes),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
            ]
            + double_check_cmds
            + [
                Line("command", ["SingleTrainerBattle", sf.trainer_id, partner_tid, 0]),
                Line("command", ["StoreBattleResult", 32784]),
                Line("command", ["StackPush", 32784]),
                Line("command", ["StackPushConst", 1]),
                Line("command", ["StackCmp", 1]),
                Line("command", ["VMJumpIf", 255, lbl_lose]),
                Line("command", ["DisableTrainer"]),
                Line("command", ["FlagSet", sf.flag_id]),
            ]
            + trainer_check_cmds(sf.flag_id)
            + [
                _msg_line(msg_post_gift),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
            ]
            + gift_cmds()
            + [
                _msg_line(msg_post_farewell),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("command", ["VMJump", lbl_end]),
                Line("label", [lbl_lose]),
                Line("command", ["EndBattle"]),
                Line("command", ["VMJump", lbl_end]),
                Line("label", [lbl_no]),
                _msg_line(msg_no),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
            ]
            + locked_block
            + need_two_block
            + [
                Line("label", [lbl_end]),
                Line("command", ["RTFinishSubEvents"]),
                Line("command", ["ActorUnlockAll"]),
                Line("command", ["VMHalt"]),
            ]
            + face_acts
        )
        _SEASON_SPAWN = {"bugsy": (0, 2653)}
        if sf.key in _SEASON_SPAWN:
            req_season, s_flag = _SEASON_SPAWN[sf.key]
            c_init_idx = new_scr_idx + 1
            sf_scr.script_links[c_init_idx] = f"scr{c_init_idx}"
            lbl_sub = f"sub_{sf.key}_season_flags"
            lbl_show = f"lbl_{sf.key}_season_show"
            sf_scr.lines.extend([
                Line("label", [f"scr{c_init_idx}"]),
                Line("command", ["VMCall", lbl_sub]),
                Line("command", ["VMHalt"]),
                Line("label", [lbl_sub]),
                Line("command", ["Store0xD2", 32800]),
                Line("command", ["WorkCmpConst", 32800, req_season]),
                Line("command", ["VMJumpIf", 1, lbl_show]),
                Line("command", ["FlagSet", s_flag]),
                Line("command", ["VMReturn"]),
                Line("label", [lbl_show]),
                Line("command", ["FlagReset", s_flag]),
                Line("command", ["VMReturn"]),
            ])
            init_id = scr_id + 1
            raw_init = n56.files[init_id]
            entries: list[bytes] = []
            existing_tt: dict[int, int] = {}
            pos = 0
            while pos + 2 <= len(raw_init):
                tt = int.from_bytes(raw_init[pos : pos + 2], "little")
                if tt == 0:
                    break
                sid = int.from_bytes(raw_init[pos + 2 : pos + 6], "little")
                existing_tt.setdefault(tt, sid)
                entries.append(raw_init[pos : pos + 6])
                pos += 6
            if 2 in existing_tt:
                t2_lbl = f"scr{existing_tt[2] - 1}"
                for li, ln in enumerate(sf_scr.lines):
                    if ln.type == "label" and ln.parts[0] == t2_lbl:
                        sf_scr.lines.insert(li + 1, Line("command", ["VMCall", lbl_sub]))
                        break
            else:
                entries.append((2).to_bytes(2, "little") + (c_init_idx + 1).to_bytes(4, "little"))
            for tt in (3, 4):
                if tt not in existing_tt:
                    entries.append(tt.to_bytes(2, "little") + (c_init_idx + 1).to_bytes(4, "little"))
            out_init = b"".join(entries) + b"\x00\x00"
            if len(out_init) % 4:
                out_init += b"\x00\x00"
            n56.files[init_id] = out_init

        n56.files[scr_id] = assemble(sf_scr)

        # Overworld entity: append 36-byte NPC to a/1/2/6[ent_id]
        raw_ent = bytearray(n126.files[ent_id])
        sz, nf, nn, nw, nt = struct.unpack("<IBBBB", raw_ent[:8])
        tail_off = 8 + nf * 20 + nn * 36
        npc = bytearray(36)
        npc_flag = _SEASON_SPAWN[sf.key][1] if sf.key in _SEASON_SPAWN else 0
        npc_mv = 69 if sf.rail else 0
        struct.pack_into("<6H", npc, 0, nn, sf.obj_code, npc_mv, 0, npc_flag, new_scr_idx + 1)
        struct.pack_into("<H", npc, 12, sf.facing)  # dir (default 1 = South/Down)
        struct.pack_into("<H", npc, 24, sf.rail)
        struct.pack_into("<2H", npc, 28, sf.x, sf.y)
        struct.pack_into("<i" if abs(sf.z) > 32768 else "<h", npc, 32, sf.z)

        new_ent = bytearray(raw_ent[:tail_off]) + npc + raw_ent[tail_off:]
        struct.pack_into("<I", new_ent, 0, sz + 36)
        new_ent[5] = nn + 1

        if sf.key in ("tate_liza", "steven"):
            partner_obj = 275 if sf.key == "tate_liza" else 288
            partner_npc = bytearray(36)
            struct.pack_into("<6H", partner_npc, 0, nn + 1, partner_obj, 0, 0, 0, new_scr_idx + 1)
            struct.pack_into("<H", partner_npc, 12, 1)  # dir = 1 (South/Down)
            struct.pack_into("<H", partner_npc, 24, sf.rail)
            struct.pack_into("<2H", partner_npc, 28, sf.x + 1, sf.y)
            struct.pack_into("<h", partner_npc, 32, sf.z)
            partner_off = tail_off + 36
            new_ent = bytearray(new_ent[:partner_off]) + partner_npc + new_ent[partner_off:]
            struct.pack_into("<I", new_ent, 0, sz + 72)
            new_ent[5] = nn + 2

        n126.files[ent_id] = bytes(new_ent)

    _gate_cynthia_undella(n56, n03, zd)

    rom.setFileByName("a/1/2/6", n126.save())
    rom.setFileByName("a/0/5/6", n56.save())
    rom.setFileByName("a/0/0/3", n03.save())


def _gate_cynthia_undella(n56: Any, n03: Any, zd: bytes) -> None:
    from .script_editing import Line, assemble, disassemble
    from .text import decode, encode, insert_line

    scr_id, _, txt_id = struct.unpack("<3H", zd[416 * 48 + 6 : 416 * 48 + 12])
    txt_file = decode(n03.files[txt_id])
    msg_locked = len(txt_file[0])
    insert_line(
        txt_file,
        0,
        msg_locked,
        _prefix_speaker(
            "Cynthia",
            "Oh, I can tell you're eager to test[NextLine]your team against mine![End]"
            "You still have [c_100_#1_0] Sinnoh Gym[NextLine]Leaders left to beat. Want to hear who?",
        ),
    )
    msg_unlocked = msg_locked + 1
    insert_line(
        txt_file,
        0,
        msg_unlocked,
        _prefix_speaker(
            "Cynthia",
            "You defeated all eight Sinnoh Gym[NextLine]Leaders! I can feel your bond from here.[End]"
            "Now, let's see what you and your[NextLine]Pokémon are truly capable of!",
        ),
    )
    cyn_leader_msgs: list[tuple[int, int]] = []
    for _lk in REGION_LEADERS["sinnoh"]:
        _ld = WORLD_LEADER_BY_KEY[_lk]
        _loc_area = _ld.location_name.replace(f" - {_ld.name} & Wallace", "").replace(f" - {_ld.name}", "")
        if len(_loc_area) > 34:
            _loc_area = _ld.location_name.split(" - ")[0]
        _mid = len(txt_file[0])
        insert_line(txt_file, 0, _mid, f"- {_ld.name}[NextLine]({_loc_area})")
        cyn_leader_msgs.append((_ld.flag_id, _mid))
    n03.files[txt_id] = encode(txt_file)

    cyn_scr = disassemble(n56.files[scr_id])
    sinnoh_flags = [WORLD_LEADER_BY_KEY[lk].flag_id for lk in REGION_LEADERS["sinnoh"]]

    def _flag_gate(lbl_fail: str, tag_suffix: str) -> list[Line]:
        cmds: list[Line] = [Line("command", ["WorkSetConst", 32785, 0])]
        for _i, f_id in enumerate(sinnoh_flags):
            _lb = f"lbl_cyn_beat_{tag_suffix}_{_i}"
            cmds.extend([
                Line("command", ["FlagGet", f_id, 32784]),
                Line("command", ["WorkCmpConst", 32784, 1]),
                Line("command", ["VMJumpIf", 1, _lb]),
                Line("command", ["WorkAdd", 32785, 1]),
                Line("label", [_lb]),
            ])
        cmds.extend([
            Line("command", ["WorkCmpConst", 32785, 0]),
            Line("command", ["VMJumpIf", 5, lbl_fail]),
        ])
        return cmds

    def _cyn_locked_lines(lbl_fail: str, tag_suffix: str, extra_tail: list[Line]) -> list[Line]:
        lbl_nl = f"lbl_cyn_nl_{tag_suffix}"
        lines: list[Line] = [
            Line("label", [lbl_fail]),
            Line("command", ["WordSetNumber", 0, 32785, 1]),
            Line("command", ["MsgActorEx", 1024, msg_locked, 1, 0, 0]),
            Line("command", ["YesNoWin", 32784]),
            Line("command", ["WorkCmpConst", 32784, 0]),
            Line("command", ["VMJumpIf", 5, lbl_nl]),
            Line("command", ["MsgWinCloseAll"]),
        ]
        for _i, (lf_id, l_mid) in enumerate(cyn_leader_msgs):
            _ls = f"lbl_cyn_ls_{tag_suffix}_{_i}"
            lines.extend([
                Line("command", ["FlagGet", lf_id, 32784]),
                Line("command", ["WorkCmpConst", 32784, 1]),
                Line("command", ["VMJumpIf", 1, _ls]),
                Line("command", ["MsgActorEx", 1024, l_mid, 1, 0, 0]),
                Line("command", ["InputWaitLast"]),
                Line("command", ["MsgWinCloseAll"]),
                Line("label", [_ls]),
            ])
        lines.extend([
            Line("label", [lbl_nl]),
            Line("command", ["MsgWinCloseAll"]),
        ] + extra_tail)
        return lines

    # Gate scr0 first-time battle prompt (before MsgActorEx 1024, 3, 1, 0, 0)
    idx_prompt0 = next(
        (i for i, l in enumerate(cyn_scr.lines) if l.type == "command" and l.parts == ["MsgActorEx", 1024, 3, 1, 0, 0]),
        -1,
    )
    idx_lbl1_9 = cyn_scr.find_label("lbl1_9")
    if idx_prompt0 != -1 and idx_lbl1_9 != -1:
        cyn_scr.lines[idx_prompt0:idx_prompt0] = _flag_gate("lbl_cyn_locked0", "0") + [
            Line("command", ["MsgActorEx", 1024, msg_unlocked, 1, 0, 0]),
            Line("command", ["InputWaitLast"]),
            Line("command", ["MsgWinCloseAll"]),
        ]
        idx_lbl1_9 = cyn_scr.find_label("lbl1_9")
        cyn_scr.lines[idx_lbl1_9:idx_lbl1_9] = _cyn_locked_lines("lbl_cyn_locked0", "0", [
            Line("command", ["FadeToDefaultMusic"]),
            Line("command", ["WorkSetConst", 16536, 2]),
            Line("command", ["VMJump", "lbl1_9"]),
        ])

    # Gate scr1 repeat/rematch battle prompt (right after label lbl2_31)
    idx_lbl2_31 = cyn_scr.find_label("lbl2_31")
    idx_lbl2_28 = cyn_scr.find_label("lbl2_28")
    if idx_lbl2_31 != -1 and idx_lbl2_28 != -1:
        cyn_scr.lines[idx_lbl2_31 + 1 : idx_lbl2_31 + 1] = _flag_gate("lbl_cyn_locked1", "1")
        idx_lbl2_28 = cyn_scr.find_label("lbl2_28")
        cyn_scr.lines[idx_lbl2_28:idx_lbl2_28] = _cyn_locked_lines("lbl_cyn_locked1", "1", [
            Line("command", ["VMJump", "lbl2_28"]),
        ])

    n56.files[scr_id] = assemble(cyn_scr)
