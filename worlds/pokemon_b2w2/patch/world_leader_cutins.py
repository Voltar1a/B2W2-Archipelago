from __future__ import annotations

import struct
from typing import TYPE_CHECKING

try:
    from ..nds_compat import NARC
except (ImportError, ValueError):
    from nds_compat import NARC

from .lz11 import decomp as _lz11_decompress
from .world_leaders_data import WORLD_LEADERS
from .text import Entry, decode as decode_text, encode as encode_text

if TYPE_CHECKING:
    from nds_compat import NintendoDSRom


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
    # Map 3-byte prefix -> list of recent positions (window 4096)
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


# Base indices where the 38 custom entries are appended in each NARC
CUTIN_EFFECT_BASE = 117
CUTIN_MSG_BASE = 19

# Portrait trainer_class overrides where a World Leader's battle trainer_class
# differs from its PWT palette entry in a/2/9/1
_PORTRAIT_TC_OVERRIDE: dict[str, int] = {
    "brock": 120,
}

# Vertical crop nudges (in source 80x80 pixels) for sprites with tall props/scarves
# that stick above the head so the face stays centered in the 64px VS-bar
_PORTRAIT_Y_NUDGE: dict[str, int] = {
    "bugsy": 12,
    "janine": 4,
}

# VS-bar background/color template in a/1/1/8 for each leader
_BAR_TEMPLATE_BY_KEY: dict[str, int] = {
    # Kanto
    "brock": 18,
    "misty": 21,
    "lt_surge": 17,
    "erika": 16,
    "janine": 15,
    "sabrina": 15,
    "blaine": 106,
    "giovanni": 18,
    "blue": 106,
    "red": 106,
    # Johto
    "falkner": 19,
    "bugsy": 16,
    "whitney": 14,
    "morty": 15,
    "chuck": 18,
    "jasmine": 14,
    "pryce": 19,
    "clair": 20,
    "lance": 20,
    # Hoenn
    "roxanne": 18,
    "brawly": 18,
    "wattson": 17,
    "flannery": 106,
    "norman": 14,
    "winona": 19,
    "tate_liza": 15,
    "liza": 15,
    "juan": 21,
    "wallace": 21,
    "steven": 106,
    # Sinnoh
    "roark": 18,
    "gardenia": 16,
    "maylene": 18,
    "crasher_wake": 21,
    "fantina": 15,
    "byron": 14,
    "candice": 19,
    "volkner": 17,
}


def _encode_4bpp_128x128(pixels: list[list[int]], template_rgcn: bytes) -> bytes:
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


def _rgb555_palette(rlcn: bytes) -> list[tuple[int, int, int]]:
    colors: list[tuple[int, int, int]] = []
    for i in range(16):
        c = struct.unpack_from("<H", rlcn, 0x28 + i * 2)[0]
        colors.append((c & 0x1F, (c >> 5) & 0x1F, (c >> 10) & 0x1F))
    return colors


def _build_pal_remap(src_rlcn: bytes, dst_rlcn: bytes) -> list[int]:
    src = _rgb555_palette(src_rlcn)
    dst = _rgb555_palette(dst_rlcn)
    remap = [0]
    for i in range(1, 16):
        sr, sg, sb = src[i]
        best_j = 1
        best_d = 1 << 30
        for j in range(1, 16):
            dr, dg, db = dst[j]
            d = (sr - dr) ** 2 + (sg - dg) ** 2 + (sb - db) ** 2
            if d < best_d:
                best_d = d
                best_j = j
        remap.append(best_j)
    return remap


def _decode_a071_80x80(rgcn: bytes) -> list[list[int]]:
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


def _build_pal_to_sprite_map(n071: NARC) -> dict[bytes, int]:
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
    y_nudge: int = 0,
) -> tuple[list[list[int]], bytes]:
    rlcn = bytes(n291.files[2 * tc + 1])
    pal_key = rlcn[0x28:0x48]
    sprite_idx = pal_to_sprite[pal_key]
    src = _decode_a071_80x80(_lz11_decompress(n071.files[sprite_idx * 8], 0))

    top_y = next((y for y in range(80) if any(src[y][x] != 0 for x in range(80))), 0) + y_nudge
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


def _merge_duo_palettes(
    rlcn_a: bytes, used_a: set[int], rlcn_b: bytes, used_b: set[int]
) -> tuple[bytes, list[int], list[int]]:
    pal_a = _rgb555_palette(rlcn_a)
    pal_b = _rgb555_palette(rlcn_b)
    # Collect all distinct RGB555 colors used by either sprite (preserving order)
    pool: list[tuple[int, int, int]] = []
    for pal, used in ((pal_a, used_a), (pal_b, used_b)):
        for i in sorted(used):
            if i == 0:
                continue
            c = pal[i]
            if c not in pool:
                pool.append(c)
    # Greedily merge closest color pairs until <= 15 non-transparent colors remain
    while len(pool) > 15:
        best_i, best_j, best_d = 0, 1, 1 << 30
        for i in range(len(pool)):
            r1, g1, b1 = pool[i]
            for j in range(i + 1, len(pool)):
                r2, g2, b2 = pool[j]
                d = (r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2
                if d < best_d:
                    best_d = d
                    best_i, best_j = i, j
        r1, g1, b1 = pool[best_i]
        r2, g2, b2 = pool[best_j]
        pool[best_i] = ((r1 + r2) // 2, (g1 + g2) // 2, (b1 + b2) // 2)
        pool.pop(best_j)

    merged = bytearray(rlcn_a)
    for idx in range(1, 16):
        r, g, b = pool[idx - 1] if (idx - 1) < len(pool) else (0, 0, 0)
        val = (r & 0x1F) | ((g & 0x1F) << 5) | ((b & 0x1F) << 10)
        struct.pack_into("<H", merged, 0x28 + idx * 2, val)
    merged_bytes = bytes(merged)
    return (
        merged_bytes,
        _build_pal_remap(rlcn_a, merged_bytes),
        _build_pal_remap(rlcn_b, merged_bytes),
    )


def _build_mugshot_pixels_duo(
    n071: NARC, n291: NARC, pal_to_sprite: dict[bytes, int], tc_left: int, tc_right: int
) -> tuple[list[list[int]], bytes]:
    rlcn_left = bytes(n291.files[2 * tc_left + 1])
    rlcn_right = bytes(n291.files[2 * tc_right + 1])

    s_left = pal_to_sprite[rlcn_left[0x28:0x48]]
    s_right = pal_to_sprite[rlcn_right[0x28:0x48]]
    pix_left = _decode_a071_80x80(_lz11_decompress(n071.files[s_left * 8], 0))
    pix_right = _decode_a071_80x80(_lz11_decompress(n071.files[s_right * 8], 0))

    top_l = next((y for y in range(80) if any(pix_left[y][x] != 0 for x in range(80))), 0)
    top_r = next((y for y in range(80) if any(pix_right[y][x] != 0 for x in range(80))), 0)
    used_l = {pix_left[y][x] for y in range(top_l, min(80, top_l + 32)) for x in range(80) if pix_left[y][x]}
    used_r = {pix_right[y][x] for y in range(top_r, min(80, top_r + 32)) for x in range(80) if pix_right[y][x]}
    merged_rlcn, remap_left, remap_right = _merge_duo_palettes(rlcn_left, used_l, rlcn_right, used_r)

    dst = [[0] * 128 for _ in range(128)]
    for src, top_y, center_x, remap in ((pix_left, top_l, 34, remap_left), (pix_right, top_r, 94, remap_right)):
        xs = [x for y in range(top_y, min(80, top_y + 32)) for x in range(80) if src[y][x] != 0]
        if not xs:
            continue
        min_x, max_x = min(xs), max(xs)
        w_src = max_x - min_x + 1
        x_off = center_x - w_src
        for y in range(32):
            sy = top_y + y
            if sy >= 80:
                break
            dy = y * 2
            row0 = dst[dy]
            row1 = dst[dy + 1]
            for x in range(min_x, max_x + 1):
                val = src[sy][x]
                if val:
                    val = remap[val]
                    dx = x_off + (x - min_x) * 2
                    if 0 <= dx < 127:
                        row0[dx] = val
                        row0[dx + 1] = val
                        row1[dx] = val
                        row1[dx + 1] = val
    return dst, merged_rlcn


def _build_a268_entry(rgcn_idx: int, rlcn_idx: int) -> bytes:
    tex_name = b"trwb_face001".ljust(20, b"\x00")
    pal_name = b"trwb_face001_pl".ljust(20, b"\x00")
    # Header u32 = 0x00000101 (count=1, vs_bar_flag=1), matching vanilla Gym Leaders [13..25, 106]
    header = struct.pack("<I", 0x00000101)
    params = bytes([0, rgcn_idx, rlcn_idx, 0, 16, 16, 16, 0])
    return header + tex_name + pal_name + params


# Append all 38 World Leader VS-bar cut-in portraits, descriptors, and names
def apply_world_leader_cutin_assets(rom: "NintendoDSRom") -> None:
    sfs = sorted(WORLD_LEADERS, key=lambda sf: sf.trainer_id)
    assert len(sfs) == 38, f"Expected 38 World Leaders, got {len(sfs)}"

    n071 = NARC(rom.getFileByName("a/0/7/1"))
    n291 = NARC(rom.getFileByName("a/2/9/1"))
    n267 = NARC(rom.getFileByName("a/2/6/7"))
    n268 = NARC(rom.getFileByName("a/2/6/8"))
    n118 = NARC(rom.getFileByName("a/1/1/8"))
    pal_to_sprite = _build_pal_to_sprite_map(n071)

    assert len(n267.files) == 76, f"Unexpected a/2/6/7 file count: {len(n267.files)}"
    assert len(n268.files) == CUTIN_EFFECT_BASE, f"Unexpected a/2/6/8 file count: {len(n268.files)}"
    assert len(n118.files) == CUTIN_EFFECT_BASE, f"Unexpected a/1/1/8 file count: {len(n118.files)}"

    # Use Cheren's vanilla RGCN (a/2/6/7[1]) as the 128x128 4bpp header + trailing SOPC template
    rgcn_template = _lz10_decompress(n267.files[1])

    for sf in sfs:
        if sf.key == "tate_liza":
            pixels, rlcn = _build_mugshot_pixels_duo(n071, n291, pal_to_sprite, 142, 143)
        elif sf.key == "steven":
            pixels, rlcn = _build_mugshot_pixels_duo(n071, n291, pal_to_sprite, 177, 178)
        else:
            tc = _PORTRAIT_TC_OVERRIDE.get(sf.key, sf.trainer_class)
            pixels, rlcn = _build_mugshot_pixels_single(
                n071, n291, pal_to_sprite, tc, y_nudge=_PORTRAIT_Y_NUDGE.get(sf.key, 0)
            )

        rgcn_raw = _encode_4bpp_128x128(pixels, rgcn_template)
        rgcn_lz = _lz10_compress(rgcn_raw)

        rgcn_idx = len(n267.files)
        rlcn_idx = rgcn_idx + 1
        n267.files.append(rgcn_lz)
        n267.files.append(rlcn)

        n268.files.append(_build_a268_entry(rgcn_idx, rlcn_idx))

        bar_tmpl = _BAR_TEMPLATE_BY_KEY.get(sf.key, 14)
        n118.files.append(bytes(n118.files[bar_tmpl]))

    rom.setFileByName("a/2/6/7", n267.save())
    rom.setFileByName("a/2/6/8", n268.save())
    rom.setFileByName("a/1/1/8", n118.save())

    # Append all 38 leader names to a/0/0/2[368] (indices 19..56)
    # Pass key=None so patch.text.encode computes Gen 5's required per-entry key ((j + 3) * 0x2983)
    n002 = NARC(rom.getFileByName("a/0/0/2"))
    sections = decode_text(n002.files[368])
    assert len(sections[0]) == CUTIN_MSG_BASE, f"Unexpected a/0/0/2[368] count: {len(sections[0])}"
    for sf in sfs:
        vs_name = "Steven & Wallace" if sf.key == "steven" else sf.name
        sections[0].append(Entry(vs_name, key=None))
    n002.files[368] = encode_text(sections)
    rom.setFileByName("a/0/0/2", n002.save())


# Replace Nate/Rosa's player VS-bar cut-in in a/2/6/7 with flipped Hilbert (tc=182) or Hilda
def apply_bw1_protag_cutin(rom: "NintendoDSRom", is_hilda: bool) -> None:
    n071 = NARC(rom.getFileByName("a/0/7/1"))
    n291 = NARC(rom.getFileByName("a/2/9/1"))
    n267 = NARC(rom.getFileByName("a/2/6/7"))
    pal_to_sprite = _build_pal_to_sprite_map(n071)

    tc = 183 if is_hilda else 182
    rgcn_vs_idx, rgcn_full_idx, rgcn_legs_idx = (50, 51, 52) if is_hilda else (47, 48, 49)
    rlcn_vs_idx, rlcn_full_idx = (74, 75) if is_hilda else (72, 73)

    rgcn_template = _lz10_decompress(n267.files[rgcn_vs_idx])
    pixels_vs, rlcn = _build_mugshot_pixels_single(n071, n291, pal_to_sprite, tc, flip_x=True, y_offset=0)
    rgcn_vs_lz = _lz10_compress(_encode_4bpp_128x128(pixels_vs, rgcn_template))

    # Replace Gym Leader / Rival / World Leader VS-bar slot + palette
    n267.files[rgcn_vs_idx] = rgcn_vs_lz
    n267.files[rlcn_vs_idx] = rlcn

    # Also replace E4/Champion full-body slot (upper half) and clear lower legs tile to transparent
    full_template = _lz10_decompress(n267.files[rgcn_full_idx])
    pixels_full, _ = _build_mugshot_pixels_single(n071, n291, pal_to_sprite, tc, flip_x=True, y_offset=24)
    n267.files[rgcn_full_idx] = _lz10_compress(_encode_4bpp_128x128(pixels_full, full_template))
    legs_template = _lz10_decompress(n267.files[rgcn_legs_idx])
    n267.files[rgcn_legs_idx] = _lz10_compress(_encode_4bpp_128x128([[0] * 128 for _ in range(128)], legs_template))
    n267.files[rlcn_full_idx] = rlcn

    rom.setFileByName("a/2/6/7", n267.save())
