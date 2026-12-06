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

from .lz11 import decomp as _lz11_decompress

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


def _lz10_decompress(data: bytes | bytearray) -> bytes:
    if not data or data[0] != 0x10:
        raise ValueError("Not LZ10-compressed data")
    size = data[1] | (data[2] << 8) | (data[3] << 16)
    out = bytearray()
    pos = 4
    n = len(data)
    while len(out) < size and pos < n:
        flags = data[pos]
        pos += 1
        for bit in range(7, -1, -1):
            if len(out) >= size or pos >= n:
                break
            if not (flags & (1 << bit)):
                out.append(data[pos])
                pos += 1
            else:
                b1 = data[pos]
                b2 = data[pos + 1]
                pos += 2
                length = (b1 >> 4) + 3
                disp = (((b1 & 0xF) << 8) | b2) + 1
                for _ in range(length):
                    out.append(out[-disp])
    return bytes(out)


def _lz10_compress(data: bytes) -> bytes:
    n = len(data)
    out = bytearray(struct.pack("<I", 0x10 | (n << 8)))
    heads: dict[bytes, list[int]] = {}
    pos = 0
    while pos < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(7, -1, -1):
            if pos >= n:
                break
            best_len = 0
            best_disp = 0
            if pos + 3 <= n:
                key = data[pos : pos + 3]
                cand = heads.get(key)
                if cand:
                    min_pos = max(0, pos - 4096)
                    max_len = min(18, n - pos)
                    for prev in reversed(cand):
                        if prev < min_pos:
                            break
                        if pos - prev < 2:
                            continue
                        mlen = 3
                        while mlen < max_len and data[prev + mlen] == data[pos + mlen]:
                            mlen += 1
                        if mlen > best_len:
                            best_len = mlen
                            best_disp = pos - prev
                            if best_len == max_len:
                                break
            if best_len >= 3:
                flags |= 1 << bit
                disp = best_disp - 1
                out.append(((best_len - 3) << 4) | (disp >> 8))
                out.append(disp & 0xFF)
                for p in range(pos, min(pos + best_len, n - 2)):
                    k = data[p : p + 3]
                    lst = heads.get(k)
                    if lst is None:
                        heads[k] = [p]
                    else:
                        lst.append(p)
                        if len(lst) > 32:
                            del lst[:-16]
                pos += best_len
            else:
                out.append(data[pos])
                if pos + 3 <= n:
                    k = data[pos : pos + 3]
                    lst = heads.get(k)
                    if lst is None:
                        heads[k] = [pos]
                    else:
                        lst.append(pos)
                        if len(lst) > 32:
                            del lst[:-16]
                pos += 1
        out[flag_pos] = flags
    return bytes(out)


def _decode_a071_80x80(rgcn: bytes) -> list[list[int]]:
    # Decode Gen 5 80x80 4bpp trainer battle front sprite (4 OAM blocks in 1D tile order)
    data = rgcn[0x30:]
    img = [[0] * 80 for _ in range(80)]
    t = 0
    for bx, by, bw, bh in ((0, 0, 8, 8), (8, 0, 2, 8), (0, 8, 8, 2), (8, 8, 2, 2)):
        for ty in range(bh):
            for tx in range(bw):
                base = t * 32
                t += 1
                for py in range(8):
                    row = img[(by + ty) * 8 + py]
                    off = base + py * 4
                    for px in range(0, 8, 2):
                        b = data[off + (px >> 1)]
                        row[(bx + tx) * 8 + px] = b & 0xF
                        row[(bx + tx) * 8 + px + 1] = (b >> 4) & 0xF
    return img


def _encode_4bpp_128x128(pixels: list[list[int]], template_rgcn: bytes) -> bytes:
    # Pack  128x128 4bpp pixel grid into RGCN matching template_rgcn's header + trailing SOPN
    out = bytearray(template_rgcn[:0x30])
    tile_buf = bytearray(16 * 16 * 32)
    for ty in range(16):
        for tx in range(16):
            base = (ty * 16 + tx) * 32
            for py in range(8):
                row = pixels[ty * 8 + py]
                off = base + py * 4
                for px in range(0, 8, 2):
                    lo = row[tx * 8 + px] & 0xF
                    hi = row[tx * 8 + px + 1] & 0xF
                    tile_buf[off + (px >> 1)] = lo | (hi << 4)
    out.extend(tile_buf)
    out.extend(template_rgcn[0x30 + len(tile_buf) :])
    return bytes(out)


def _build_pal_to_sprite_map(n071: NARC) -> dict[bytes, int]:
    # Map 32-byte RGB555 palette payloads to their first matching sprite index in a/0/7/1
    out: dict[bytes, int] = {}
    for s in range(len(n071.files) // 8):
        pal_bytes = bytes(n071.files[s * 8 + 7][0x28:0x48])
        out.setdefault(pal_bytes, s)
    return out


def _build_mugshot_pixels_single(
    n071: NARC,
    n291: NARC,
    pal_to_sprite: dict[bytes, int],
    tc: int,
    flip_x: bool = False,
    y_offset: int = 0,
) -> tuple[list[list[int]], bytes]:
    rlcn = bytes(n291.files[2 * tc + 1])
    pal_key = rlcn[0x28:0x48]
    sprite_idx = pal_to_sprite[pal_key]
    src = _decode_a071_80x80(_lz11_decompress(n071.files[sprite_idx * 8], 0))

    top_y = next((y for y in range(80) if any(src[y][x] != 0 for x in range(80))), 0)
    top_y = max(0, min(48, top_y))
    xs = [x for y in range(top_y, min(80, top_y + 32)) for x in range(80) if src[y][x] != 0]
    dst = [[0] * 128 for _ in range(128)]
    if not xs:
        return dst, rlcn
    min_x, max_x = min(xs), max(xs)
    w_src = max_x - min_x + 1
    x_off = (128 - w_src * 2) // 2

    for y in range(32):
        sy = top_y + y
        if sy >= 80:
            break
        dy = y_offset + y * 2
        if not (0 <= dy < 127):
            continue
        row0 = dst[dy]
        row1 = dst[dy + 1]
        for x in range(min_x, max_x + 1):
            val = src[sy][x]
            if val:
                sx = (max_x - x) if flip_x else (x - min_x)
                dx = x_off + sx * 2
                if 0 <= dx < 127:
                    row0[dx] = val
                    row0[dx + 1] = val
                    row1[dx] = val
                    row1[dx + 1] = val
    return dst, rlcn


def apply_bw1_protag_cutin(rom: "NintendoDSRom", is_hilda: bool) -> None:
    # Replace Nate/Rosa's player VS-bar cut-in in a/2/6/7 with flipped Hilbert (tc=182) or Hilda (tc=183)
    n071 = NARC(rom.getFileByName("a/0/7/1"))
    n291 = NARC(rom.getFileByName("a/2/9/1"))
    n267 = NARC(rom.getFileByName("a/2/6/7"))
    pal_to_sprite = _build_pal_to_sprite_map(n071)

    tc = 183 if is_hilda else 182
    rgcn_vs_idx, rgcn_full_idx, rgcn_legs_idx = (50, 51, 52) if is_hilda else (47, 48, 49)
    rlcn_vs_idx, rlcn_full_idx = (74, 75) if is_hilda else (72, 73)

    rgcn_template = _lz10_decompress(n267.files[rgcn_vs_idx])
    pixels_vs, rlcn = _build_mugshot_pixels_single(n071, n291, pal_to_sprite, tc, flip_x=True, y_offset=0)
    n267.files[rgcn_vs_idx] = _lz10_compress(_encode_4bpp_128x128(pixels_vs, rgcn_template))
    n267.files[rlcn_vs_idx] = rlcn

    full_template = _lz10_decompress(n267.files[rgcn_full_idx])
    pixels_full, _ = _build_mugshot_pixels_single(n071, n291, pal_to_sprite, tc, flip_x=True, y_offset=24)
    n267.files[rgcn_full_idx] = _lz10_compress(_encode_4bpp_128x128(pixels_full, full_template))
    legs_template = _lz10_decompress(n267.files[rgcn_legs_idx])
    n267.files[rgcn_legs_idx] = _lz10_compress(_encode_4bpp_128x128([[0] * 128 for _ in range(128)], legs_template))
    n267.files[rlcn_full_idx] = rlcn

    rom.setFileByName("a/2/6/7", n267.save())


def apply_player_sprite(rom: "NintendoDSRom", options: dict[str, Any]) -> None:
    # Swap Nate/Rosa overworld, battle back, and VS-bar cut-in sprites to Hilbert/Hilda when selected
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


# Pokéstar Studios + default battle back sprite pairs in a/0/7/2
_BACK_SPRITE_MAP: dict[str, tuple[int, int]] = {
    "default": (0, 1),
    "hero": (17, 18),
    "ninja": (19, 20),
    "udf": (21, 22),
    "scientist": (23, 24),
    "casual": (25, 26),
    "royalty": (27, 28),
}


def _resolve_back_sprite_pools(raw_opt: Any) -> tuple[list[int], list[int]]:
    # Resolve randomise_back_sprite option into (nate_pool, rosa_pool)
    if not raw_opt:
        return [], []
    if isinstance(raw_opt, bool):
        keys = [k for k in _BACK_SPRITE_MAP if k != "default"]
    elif isinstance(raw_opt, str):
        low = raw_opt.strip().casefold()
        if low in ("false", "0", "off", ""):
            return [], []
        if low in ("true", "1", "on"):
            keys = [k for k in _BACK_SPRITE_MAP if k != "default"]
        else:
            keys = [low]
    else:
        keys = [str(x).strip().casefold() for x in raw_opt]

    nate_pool: list[int] = []
    rosa_pool: list[int] = []
    seen: set[str] = set()
    for k in keys:
        if k in _BACK_SPRITE_MAP and k not in seen:
            seen.add(k)
            n_idx, r_idx = _BACK_SPRITE_MAP[k]
            nate_pool.append(n_idx)
            rosa_pool.append(r_idx)
    if not nate_pool or (len(nate_pool) == 1 and nate_pool[0] == 0):
        return [], []
    return nate_pool, rosa_pool


def _build_back_sprite_hook(
    orig_arcid_addr: int,
    random_mt_addr: int,
    nate_pool: list[int],
    rosa_pool: list[int],
) -> bytes:
    pool_len = len(nate_pool)
    assert 1 <= pool_len <= 8 and len(rosa_pool) == pool_len

    def imm8_pc(from_off: int, target_off: int) -> int:
        pc_aligned = (from_off + 4) & ~3
        diff = target_off - pc_aligned
        assert diff >= 0 and diff % 4 == 0 and diff // 4 < 256
        return diff // 4

    def br_cond(from_off: int, target_off: int, cond: int) -> bytes:
        diff = (target_off - (from_off + 4)) // 2
        assert -128 <= diff <= 127
        return struct.pack("<bB", diff, 0xD0 | cond)

    code = bytearray()
    code += b"\x00\x2e"                        # 0x00: cmp r6, #0
    code += br_cond(0x02, 0x44, 0)             # 0x02: beq normal
    code += b"\x01\x2d"                        # 0x04: cmp r5, #1
    code += br_cond(0x06, 0x44, 8)             # 0x06: bhi normal
    code += bytes([imm8_pc(0x08, 0x48), 0x4B]) # 0x08: ldr r3, [pc, #pool_rand]
    code += b"\x98\x47"                        # 0x0A: blx r3 (GFL_RandomMT)
    code += b"\x00\x0c"                        # 0x0C: lsr r0, r0, #16
    code += bytes([pool_len, 0x21])            # 0x0E: mov r1, #pool_len (1..8)
    code += b"\x48\x43"                        # 0x10: mul r0, r1
    code += b"\x00\x0c"                        # 0x12: lsr r0, r0, #16 (0..N-1)
    code += b"\xe9\x00"                        # 0x14: lsl r1, r5, #3 (Nate=0, Rosa=8)
    code += b"\x40\x18"                        # 0x16: add r0, r0, r1
    code += bytes([imm8_pc(0x18, 0x50), 0xA1]) # 0x18: adr r1, pool_table (0x50)
    code += b"\x08\x5c"                        # 0x1A: ldrb r0, [r1, r0]
    code += b"\x48\x21"                        # 0x1C: mov r1, #72 (ARCID_TRSPRITE_BACK)
    code += b"\x21\x60"                        # 0x1E: str r1, [r4, #0]
    code += b"\xc0\x00"                        # 0x20: lsl r0, r0, #3
    code += b"\x41\x1c\x61\x60"                # 0x22: add r1, r0, #1; str r1, [r4, #4]
    code += b"\xc1\x1d\xa1\x60"                # 0x26: add r1, r0, #7; str r1, [r4, #8]
    code += b"\x81\x1c\xe1\x60"                # 0x2A: add r1, r0, #2; str r1, [r4, #12]
    code += b"\xc1\x1c\x21\x61"                # 0x2E: add r1, r0, #3; str r1, [r4, #16]
    code += b"\x01\x1d\x61\x61"                # 0x32: add r1, r0, #4; str r1, [r4, #20]
    code += b"\x41\x1d\xa1\x61"                # 0x36: add r1, r0, #5; str r1, [r4, #24]
    code += b"\x81\x1d\xe1\x61"                # 0x3A: add r1, r0, #6; str r1, [r4, #28]
    code += b"\x01\x21\x21\x62"                # 0x3E: mov r1, #1; str r1, [r4, #32]
    code += b"\x70\xbd"                        # 0x42: pop {r4, r5, r6, pc}
    code += bytes([imm8_pc(0x44, 0x4C), 0x4B]) # 0x44: normal: ldr r3, [pc, #pool_arcid]
    code += b"\x18\x47"                        # 0x46: bx r3
    code += struct.pack("<2I", random_mt_addr | 1, orig_arcid_addr | 1)
    code += bytes(nate_pool + [0] * (8 - pool_len))
    code += bytes(rosa_pool + [1] * (8 - pool_len))
    assert len(code) == 0x60
    return bytes(code)


def apply_randomise_back_sprite(rom: "NintendoDSRom", options: dict[str, Any], seed: int = 0x12345678) -> None:
    #Random Pokestar back sprite ARM9 hook when enabled for Nate/Rosa
    nate_pool, rosa_pool = _resolve_back_sprite_pools(options.get("randomise_back_sprite", False))
    if not nate_pool:
        return
    if options.get("skip_intro", True):
        mode = str(options.get("skip_intro_gender", "nate")).casefold()
        if mode in ("hilbert", "hilda", "2", "3"):
            return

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

    hook_bytes = _build_back_sprite_hook(orig_arcid_addr, random_mt_addr, nate_pool, rosa_pool)
    arm9[hook_off : hook_off + len(hook_bytes)] = hook_bytes
    arm9[site_off : site_off + 4] = _make_bl(site_addr, hook_addr)
