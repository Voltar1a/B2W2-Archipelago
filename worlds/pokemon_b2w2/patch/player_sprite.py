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

# Overworld animation BTX0 file indices in a/0/4/8:
# [walk/run, bike, item/save, dowsing, xtransceiver, throw, fishing, surf, special_64x64]
_NATE_OW = (209, 210, 211, 212, 213, 214, 215, 216, 217)
_ROSA_OW = (218, 219, 220, 221, 222, 223, 224, 225, 226)
_HILBERT_OW = (7, 8, 9, 137, 139, 141, 154, 156, 158)
_HILDA_OW = (10, 11, 12, 138, 140, 142, 155, 157, 159)

# Battle back sprite indices in a/0/7/2 (8 files per sprite: idx*8 .. idx*8+7)
_NATE_BACK = 0
_ROSA_BACK = 1
_HILBERT_BACK = 11
_HILDA_BACK = 12


# Swap Nate/Rosa overworld and battle back sprites to Hilbert/Hilda when skip_intro_gender sel
def apply_player_sprite(rom: "NintendoDSRom", options: dict[str, Any]) -> None:
    if not options.get("skip_intro", True):
        return

    mode = str(options.get("skip_intro_gender", "nate")).casefold()
    if mode in ("hilbert", "2"):
        dst_ow, src_ow, dst_back, src_back = _NATE_OW, _HILBERT_OW, _NATE_BACK, _HILBERT_BACK
    elif mode in ("hilda", "3"):
        dst_ow, src_ow, dst_back, src_back = _ROSA_OW, _HILDA_OW, _ROSA_BACK, _HILDA_BACK
    else:
        return

    a048_data = rom.getFileByName("a/0/4/8")
    if a048_data is not None:
        a048 = NARC(a048_data)
        src_files = list(a048.files)
        for dst, src in zip(dst_ow, src_ow):
            a048.files[dst] = src_files[src]
        rom.setFileByName("a/0/4/8", a048.save())

    a072_data = rom.getFileByName("a/0/7/2")
    if a072_data is not None:
        a072 = NARC(a072_data)
        src_files = list(a072.files)
        for k in range(8):
            a072.files[dst_back * 8 + k] = src_files[src_back * 8 + k]
        rom.setFileByName("a/0/7/2", a072.save())

    from .world_leader_cutins import apply_bw1_protag_cutin
    apply_bw1_protag_cutin(rom, is_hilda=mode in ("hilda", "3"))


def _make_bl(src_addr: int, dst_addr: int) -> bytes:
    diff = dst_addr - (src_addr + 4)
    hw1 = 0xF000 | ((diff >> 12) & 0x7FF)
    hw2 = 0xF800 | ((diff >> 1) & 0x7FF)
    return struct.pack("<2H", hw1, hw2)


def _decode_bl(site_addr: int, bl_bytes: bytes) -> int:
    hw1, hw2 = struct.unpack("<2H", bl_bytes)
    off = ((hw1 & 0x7FF) << 12) | ((hw2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return site_addr + 4 + off


# Pokéstar Studios + default battle back sprite pairs in a/0/7/2: key -> (Nate idx, Rosa idx)
_BACK_SPRITE_MAP: dict[str, tuple[int, int]] = {
    "default": (0, 1),
    "hero": (17, 18),       # Brycen-Man (Riolu Kid / Riolu Girl)
    "ninja": (19, 20),      # Ghost Eraser
    "udf": (21, 22),        # Invaders (UDF Trooper)
    "scientist": (23, 24),  # Timegate Traveler
    "casual": (25, 26),     # Guy in Suit (Nate) / Casual Giant Woman (Rosa)
    "royalty": (27, 28),    # Prince / Princess
}


_BACK_SPRITE_BIT_MAP: dict[str, int] = {
    "default": 1,
    "hero": 2,
    "ninja": 3,
    "scientist": 4,
    "royalty": 5,
    "udf": 6,
    "casual": 7,
}


# Resolve `randomise_back_sprite` option into a var 16777 bitmask
def resolve_back_sprite_default_mask(raw_val: Any) -> int:
    if isinstance(raw_val, bool):
        return 0x01FE if raw_val else 0x0100
    if isinstance(raw_val, (list, set, tuple, frozenset)):
        bits = 0
        for entry in raw_val:
            b = _BACK_SPRITE_BIT_MAP.get(str(entry).strip().casefold())
            if b is not None:
                bits |= (1 << b)
        return 0x0100 | bits
    return 0x0100


# Thumb hook replacing GetTrainerSpriteARCID call in GetTrainerSpriteResIDs
def _build_back_sprite_hook(
    hook_addr: int,
    orig_arcid_addr: int,
    random_mt_addr: int,
    default_mask: int,
) -> bytes:
    def imm8_pc(from_off: int, target_off: int) -> int:
        pc_aligned = (from_off + 4) & ~3
        diff = target_off - pc_aligned
        assert diff >= 0 and diff % 4 == 0 and diff // 4 < 256
        return diff // 4

    def br_cond(from_off: int, target_off: int, cond: int) -> bytes:
        diff = (target_off - (from_off + 4)) // 2
        assert -128 <= diff <= 127
        return struct.pack("<bB", diff, 0xD0 | cond)

    def br_uncond(from_off: int, target_off: int) -> bytes:
        diff = (target_off - (from_off + 4)) // 2
        assert -1024 <= diff <= 1023
        return (0xE000 | (diff & 0x7FF)).to_bytes(2, "little")

    use_def_off = 0x28
    have_mask_off = 0x2A
    cnt_loop_off = 0x38
    cnt_next_off = 0x3E
    pick_loop_off = 0x52
    pick_next_off = 0x5A
    pick_done_off = 0x5E
    normal_pop_off = 0x90
    normal_fast_off = 0x98
    lit_rand_off = 0x9C
    lit_arcid_off = 0xA0
    costume_tbl_off = 0xA4

    code = bytearray()
    code += b"\x00\x2e"
    code += br_cond(len(code), normal_fast_off, 0)
    code += b"\x01\x2d"
    code += br_cond(len(code), normal_fast_off, 8)
    code += b"\x00\xb5"
    code += _make_bl(hook_addr + len(code), 0x020072FC)
    code += b"\x00\x28"
    code += br_cond(len(code), use_def_off, 0)
    code += b"\x2d\x21"
    code += _make_bl(hook_addr + len(code), 0x02017A5C)
    code += b"\x00\x28"
    code += br_cond(len(code), use_def_off, 0)
    code += b"\xc4\x21\x89\x00\x02\x31\x40\x5a"
    code += b"\x00\x28"
    code += br_cond(len(code), have_mask_off, 1)
    assert len(code) == use_def_off
    code += bytes([default_mask & 0xFF, 0x20])
    assert len(code) == have_mask_off
    code += b"\x41\x08"
    code += b"\xc0\x46"
    code += b"\x7f\x22\x11\x40"
    code += br_cond(len(code), normal_pop_off, 0)
    code += b"\x00\x22\x0b\x1c"
    assert len(code) == cnt_loop_off
    code += b"\x5b\x08"
    code += br_cond(len(code), cnt_next_off, 3)
    code += b"\x52\x1c"
    assert len(code) == cnt_next_off
    code += b"\x00\x2b"
    code += br_cond(len(code), cnt_loop_off, 1)
    code += b"\x06\xb4"
    code += bytes([imm8_pc(len(code), lit_rand_off), 0x4B])
    code += b"\x98\x47"
    code += b"\x06\xbc"
    code += b"\x00\x0c\x50\x43\x00\x0c"
    code += b"\x00\x22"
    assert len(code) == pick_loop_off
    code += b"\x49\x08"
    code += br_cond(len(code), pick_next_off, 3)
    code += b"\x40\x1e"
    code += br_cond(len(code), pick_done_off, 4)
    assert len(code) == pick_next_off
    code += b"\x52\x1c"
    code += br_uncond(len(code), pick_loop_off)
    assert len(code) == pick_done_off
    code += b"\x52\x00\x50\x19"
    code += bytes([imm8_pc(len(code), costume_tbl_off), 0xA1])
    code += b"\x08\x5c"
    code += b"\x48\x21\x21\x60\xc0\x00"
    code += b"\x41\x1c\x61\x60"
    code += b"\xc1\x1d\xa1\x60"
    code += b"\x81\x1c\xe1\x60"
    code += b"\xc1\x1c\x21\x61"
    code += b"\x01\x1d\x61\x61"
    code += b"\x41\x1d\xa1\x61"
    code += b"\x81\x1d\xe1\x61"
    code += b"\x01\x21\x21\x62\x01\xb0\x70\xbd"
    assert len(code) == normal_pop_off
    code += b"\x30\x1c"
    code += bytes([imm8_pc(len(code), lit_arcid_off), 0x4B])
    code += b"\x98\x47\x00\xbd"
    assert len(code) == normal_fast_off
    code += bytes([imm8_pc(len(code), lit_arcid_off), 0x4B])
    code += b"\x18\x47"
    assert len(code) == lit_rand_off
    code += struct.pack("<2I", random_mt_addr | 1, orig_arcid_addr | 1)
    assert len(code) == costume_tbl_off
    code += bytes([0, 1, 17, 18, 19, 20, 23, 24, 27, 28, 21, 22, 25, 26, 0, 0])
    assert len(code) == 0xB4
    return bytes(code)


# Install per-battle Pokéstar back sprite / costume pool ARM9 hook for Nate/Rosa
def apply_randomise_back_sprite(rom: "NintendoDSRom", options: dict[str, Any], seed: int = 0x12345678) -> None:
    if options.get("skip_intro", True):
        mode = str(options.get("skip_intro_gender", "nate")).casefold()
        if mode in ("hilbert", "hilda", "2", "3"):
            return

    default_mask = resolve_back_sprite_default_mask(options.get("randomise_back_sprite", False))

    arm9 = getattr(rom, "_decompressed_arm9", None)
    if arm9 is None:
        return

    res_pat = b"\x70\xb5\x16\x1c\x05\x1c\x0c\x1c\x30\x1c"
    res_idx = arm9.find(res_pat)
    if res_idx == -1:
        return

    is_white2 = (b"IRDO" in rom.name or rom.name[8:10] == b"W2" or rom.idCode[:4] == b"IRDO")
    arm9_base = rom.arm9RamAddress
    freespot_pat = b"\xf8\x43\x2d\xe9\x00\x60\xa0\xe1\xba\x30\xd6\xe1\x01\x50\xa0\xe1\x02\x40\xa0\xe1\x20\x00\x53\xe3"
    freespot_idx = arm9.find(freespot_pat)
    dwc_base = (arm9_base + freespot_idx) if freespot_idx != -1 else (0x02059178 if is_white2 else 0x0205914C)

    rand_pat = b"\xf8\xb5\x42\x48\x01\x68\x27\x20\x80\x01\x09\x58"
    rand_idx = arm9.find(rand_pat)
    if rand_idx == -1:
        return
    random_mt_addr = arm9_base + rand_idx

    hook_addr = dwc_base + 0x148
    hook_off = hook_addr - arm9_base
    site_off = res_idx + len(res_pat)
    site_addr = arm9_base + site_off
    orig_arcid_addr = _decode_bl(site_addr, bytes(arm9[site_off : site_off + 4]))

    hook_bytes = _build_back_sprite_hook(hook_addr, orig_arcid_addr, random_mt_addr, default_mask)
    arm9[hook_off : hook_off + len(hook_bytes)] = hook_bytes
    arm9[site_off : site_off + 4] = _make_bl(site_addr, hook_addr)

    _align_pokestar_back_sprites(rom, list(range(17, 29)))


_OAM_DIMS: dict[tuple[int, int], tuple[int, int]] = {
    (0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
    (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
    (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64),
}


def _align_pokestar_back_sprites(rom: "NintendoDSRom", indices: list[int], target_bottom_y: int = 8) -> None:
    a072 = NARC(rom.getFileByName("a/0/7/2"))
    modified = False
    for idx in indices:
        ncer_id = idx * 8 + 2
        nmcr_id = idx * 8 + 4
        if nmcr_id >= len(a072.files):
            continue
        ncer = a072.files[ncer_id]
        nmcr = bytearray(a072.files[nmcr_id])
        if len(nmcr) < 60 or nmcr[:4] != b"RCMN":
            continue
        cebk = ncer.find(b"KBEC")
        if cebk == -1:
            continue
        num_cells, bank_type, data_off = struct.unpack_from("<HHI", ncer, cebk + 8)
        if num_cells < 1:
            continue
        base = cebk + 8 + data_off
        entry_sz = 16 if bank_type == 1 else 8
        oam_base = base + num_cells * entry_sz
        n_oam, _ro, oam_off = struct.unpack_from("<HHI", ncer, base)
        if n_oam < 1:
            continue
        oam_max_y = -999
        for oi in range(n_oam):
            a0, a1, _a2 = struct.unpack_from("<HHH", ncer, oam_base + oam_off + oi * 6)
            y = a0 & 0xFF
            if y >= 128:
                y -= 256
            h = _OAM_DIMS.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (8, 8))[1]
            if y + h > oam_max_y:
                oam_max_y = y + h
        cur_nmcr_y = struct.unpack_from("<h", nmcr, 56)[0]
        eff_bottom = oam_max_y + cur_nmcr_y
        if eff_bottom < target_bottom_y:
            new_nmcr_y = cur_nmcr_y + (target_bottom_y - eff_bottom)
            struct.pack_into("<h", nmcr, 56, new_nmcr_y)
            a072.files[nmcr_id] = bytes(nmcr)
            modified = True
    if modified:
        rom.setFileByName("a/0/7/2", a072.save())
