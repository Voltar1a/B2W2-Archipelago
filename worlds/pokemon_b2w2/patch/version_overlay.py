from __future__ import annotations

import struct
from typing import TYPE_CHECKING

try:
    from ..nds_compat import NARC
except (ImportError, ValueError):
    try:
        from worlds.pokemon_b2w2.nds_compat import NARC
    except (ImportError, ValueError):
        from nds_compat import NARC

if TYPE_CHECKING:
    from ..nds_compat import NintendoDSRom

# Compact 3x5 bitmap font (rows top-to-bottom; 1px dot width for '.')
_FONT_3X5: dict[str, tuple[str, ...]] = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
    "a": ("010", "101", "111", "101", "101"),
    "b": ("110", "101", "110", "101", "110"),
    "c": ("011", "100", "100", "100", "011"),
    "d": ("110", "101", "101", "101", "110"),
    "e": ("111", "100", "110", "100", "111"),
    "f": ("111", "100", "110", "100", "100"),
    "g": ("011", "100", "101", "101", "011"),
    "h": ("101", "101", "111", "101", "101"),
    "i": ("111", "010", "010", "010", "111"),
    "j": ("001", "001", "001", "101", "010"),
    "k": ("101", "101", "110", "101", "101"),
    "l": ("100", "100", "100", "100", "111"),
    "m": ("101", "111", "111", "101", "101"),
    "n": ("110", "101", "101", "101", "101"),
    "o": ("010", "101", "101", "101", "010"),
    "p": ("110", "101", "110", "100", "100"),
    "q": ("010", "101", "101", "011", "001"),
    "r": ("110", "101", "110", "101", "101"),
    "s": ("011", "100", "010", "001", "110"),
    "t": ("111", "010", "010", "010", "010"),
    "u": ("101", "101", "101", "101", "111"),
    "v": ("101", "101", "101", "101", "010"),
    "w": ("101", "101", "111", "111", "101"),
    "x": ("101", "101", "010", "101", "101"),
    "y": ("101", "101", "010", "010", "010"),
    "z": ("111", "001", "010", "100", "111"),
    ".": ("0", "0", "0", "0", "1"),
    "-": ("000", "000", "111", "000", "000"),
    "_": ("000", "000", "000", "000", "111"),
    " ": ("00", "00", "00", "00", "00"),
}


def is_prerelease_version(version: str | None) -> bool:
    # Return True when version carries a prerelease tag such as -pre.1
    if not version:
        return False
    return "-" in str(version).strip()


def _render_label_grid(label: str) -> tuple[list[list[int]], int]:
    # Render label onto an 8px-tall grid (0=transparent, 1=white, 2=shadow)
    text = label.strip().lower()
    glyphs = [_FONT_3X5.get(ch, _FONT_3X5[" "]) for ch in text]
    width = sum(len(g[0]) + 1 for g in glyphs) + 1
    n_tiles = max(1, min(30, (width + 7) // 8))
    canvas_w = n_tiles * 8
    grid = [[0] * canvas_w for _ in range(8)]

    x_cur = 0
    y_off = 1
    for g in glyphs:
        gw = len(g[0])
        if x_cur + gw + 1 >= canvas_w:
            break
        for gy, row in enumerate(g):
            for gx, bit in enumerate(row):
                if bit == "1":
                    grid[y_off + gy][x_cur + gx] = 1
                    if grid[y_off + gy + 1][x_cur + gx + 1] == 0:
                        grid[y_off + gy + 1][x_cur + gx + 1] = 2
        x_cur += gw + 1
    return grid, n_tiles


def _render_label_tiles_4bpp(label: str) -> tuple[bytes, int]:
    grid, n_tiles = _render_label_grid(label)
    out = bytearray(n_tiles * 32)
    for t in range(n_tiles):
        base = t * 32
        x0 = t * 8
        for py in range(8):
            row = grid[py]
            off = base + py * 4
            for px_i in range(0, 8, 2):
                out[off + (px_i >> 1)] = (row[x0 + px_i] & 0xF) | ((row[x0 + px_i + 1] & 0xF) << 4)
    return bytes(out), n_tiles


def _render_label_tiles_8bpp(label: str, white_idx: int, dark_idx: int) -> tuple[list[bytes], int]:
    grid, n_tiles = _render_label_grid(label)
    cmap = (0, white_idx & 0xFF, dark_idx & 0xFF)
    tiles: list[bytes] = []
    for t in range(n_tiles):
        x0 = t * 8
        buf = bytearray(64)
        for py in range(8):
            row = grid[py]
            off = py * 8
            for px_i in range(8):
                buf[off + px_i] = cmap[row[x0 + px_i]]
        tiles.append(bytes(buf))
    return tiles, n_tiles


def _set_subpal15_white_shadow(narc: NARC, pal_indices: tuple[int, ...]) -> None:
    for pidx in pal_indices:
        if pidx >= len(narc.files):
            continue
        rlcn = bytearray(narc.files[pidx])
        if rlcn[:4] != b"RLCN":
            continue
        ttlp = rlcn.find(b"TTLP")
        if ttlp < 0:
            continue
        poff = ttlp + 8 + struct.unpack_from("<I", rlcn, ttlp + 20)[0]
        sp15 = poff + 15 * 32
        if sp15 + 32 <= len(rlcn):
            struct.pack_into("<H", rlcn, sp15 + 2, 0x7FFF)  # white
            struct.pack_into("<H", rlcn, sp15 + 4, 0x0421)  # near-black shadow
            narc.files[pidx] = bytes(rlcn)


def _stamp_rcsn_bottom_left(rcsn_bytes: bytes, base_tile: int, n_tiles: int, pal_idx: int = 0xF, ty: int = 23, tx_start: int = 1) -> bytes:
    rcsn = bytearray(rcsn_bytes)
    nrcs = rcsn.find(b"NRCS")
    if nrcs < 0:
        return rcsn_bytes
    m_off = nrcs + 20
    for k in range(n_tiles):
        pos = m_off + (ty * 32 + tx_start + k) * 2
        if pos + 2 <= len(rcsn):
            entry = ((pal_idx & 0xF) << 12) | ((base_tile + k) & 0x3FF)
            struct.pack_into("<H", rcsn, pos, entry)
    return bytes(rcsn)


def _patch_title_screen_version(rom: "NintendoDSRom", label: str) -> bool:
    # Stamp label onto bottom-left of the Title Screen (a/0/2/6, 8bpp LZ10)
    try:
        from .world_leader_cutins import _lz10_compress, _lz10_decompress
    except (ImportError, ValueError):
        from patch.world_leader_cutins import _lz10_compress, _lz10_decompress

    a026_data = rom.getFileByName("a/0/2/6")
    if a026_data is None:
        return False
    a026 = NARC(a026_data)
    if len(a026.files) < 3:
        return False

    rg = bytearray(_lz10_decompress(a026.files[0]))
    rcsn = bytearray(_lz10_decompress(a026.files[1]))
    rlcn = a026.files[2]

    rahc = rg.find(b"RAHC")
    ttlp = rlcn.find(b"TTLP")
    nrcs = rcsn.find(b"NRCS")
    if min(rahc, ttlp, nrcs) < 0:
        return False

    tsz = struct.unpack_from("<I", rg, rahc + 24)[0]
    toff = rahc + 8 + struct.unpack_from("<I", rg, rahc + 28)[0]
    ntiles = tsz // 64
    poff = ttlp + 8 + struct.unpack_from("<I", rlcn, ttlp + 20)[0]
    m_off = nrcs + 20

    # Pick closest white and dark colors from the 256-color title palette
    n_pal_cols = min(256, (len(rlcn) - poff) // 2)
    pal256 = [
        ((c & 31) * 8, ((c >> 5) & 31) * 8, ((c >> 10) & 31) * 8)
        for c in struct.unpack_from(f"<{n_pal_cols}H", rlcn, poff)
    ]
    white_idx = min(
        range(1, n_pal_cols),
        key=lambda i: (248 - pal256[i][0]) ** 2 + (248 - pal256[i][1]) ** 2 + (248 - pal256[i][2]) ** 2,
    )
    dark_idx = min(
        range(1, n_pal_cols),
        key=lambda i: pal256[i][0] ** 2 + pal256[i][1] ** 2 + pal256[i][2] ** 2,
    )

    used = {
        struct.unpack_from("<H", rcsn, m_off + i * 2)[0] & 0x3FF
        for i in range(32 * 24)
        if m_off + i * 2 + 2 <= len(rcsn)
    }
    tiles_8bpp, n_tiles = _render_label_tiles_8bpp(label, white_idx, dark_idx)
    free_tiles = [t for t in range(ntiles) if t not in used]
    if len(free_tiles) < n_tiles:
        return False

    chosen = free_tiles[:n_tiles]
    for k, tid in enumerate(chosen):
        base = toff + tid * 64
        rg[base : base + 64] = tiles_8bpp[k]
        pos = m_off + (23 * 32 + 1 + k) * 2
        if pos + 2 <= len(rcsn):
            struct.pack_into("<H", rcsn, pos, tid & 0x3FF)

    a026.files[0] = _lz10_compress(bytes(rg))
    a026.files[1] = _lz10_compress(bytes(rcsn))
    rom.setFileByName("a/0/2/6", a026.save())
    return True


def _patch_default_bottom_screen(a287: NARC, label: str) -> bool:
    # Stamp label onto default screen
    for pidx in (0, 1):
        rlcn = bytearray(a287.files[pidx])
        if rlcn[:4] != b"RLCN":
            return False
        ttlp = rlcn.find(b"TTLP")
        if ttlp < 0:
            return False
        poff = ttlp + 8 + struct.unpack_from("<I", rlcn, ttlp + 20)[0]
        sp15 = poff + 15 * 32
        if sp15 + 32 > len(rlcn):
            return False
        rlcn[sp15 : sp15 + 32] = rlcn[poff : poff + 32]
        struct.pack_into("<H", rlcn, sp15 + 14 * 2, 0x7FFF)  # white
        struct.pack_into("<H", rlcn, sp15 + 15 * 2, 0x0421)  # near-black shadow
        a287.files[pidx] = bytes(rlcn)

    rg = bytearray(a287.files[2])
    rcsn = bytearray(a287.files[3])
    rahc = rg.find(b"RAHC")
    nrcs = rcsn.find(b"NRCS")
    if rahc < 0 or nrcs < 0:
        return False
    tsz = struct.unpack_from("<I", rg, rahc + 24)[0]
    toff = rahc + 8 + struct.unpack_from("<I", rg, rahc + 28)[0]
    ntiles = tsz // 32
    m_off = nrcs + 20

    used = {
        struct.unpack_from("<H", rcsn, m_off + i * 2)[0] & 0x3FF
        for i in range(32 * 24)
        if m_off + i * 2 + 2 <= len(rcsn)
    }
    grid, n_tiles = _render_label_grid(label)
    free_tiles = [t for t in range(1, ntiles) if t not in used]
    if len(free_tiles) < n_tiles:
        return False

    for k in range(n_tiles):
        pos = m_off + (23 * 32 + 1 + k) * 2
        if pos + 2 > len(rcsn):
            break
        bg_tid = struct.unpack_from("<H", rcsn, pos)[0] & 0x3FF
        bg_off = toff + bg_tid * 32
        tile = bytearray(rg[bg_off : bg_off + 32])
        x0 = k * 8
        for py in range(8):
            row = grid[py]
            row_off = py * 4
            for px_i in range(8):
                val = row[x0 + px_i]
                if val == 0:
                    continue
                col_idx = 14 if val == 1 else 15
                b_off = row_off + (px_i >> 1)
                if px_i & 1:
                    tile[b_off] = (tile[b_off] & 0x0F) | (col_idx << 4)
                else:
                    tile[b_off] = (tile[b_off] & 0xF0) | col_idx
        dst_tid = free_tiles[k]
        dst_off = toff + dst_tid * 32
        rg[dst_off : dst_off + 32] = tile
        struct.pack_into("<H", rcsn, pos, (0xF << 12) | (dst_tid & 0x3FF))

    a287.files[2] = bytes(rg)
    a287.files[3] = bytes(rcsn)
    return True


def _patch_cgear_bottom_screen(rom: "NintendoDSRom", label: str) -> bool:
    # Stamp label onto default and C-Gear bottom screens
    a287_data = rom.getFileByName("a/2/8/7")
    if a287_data is None:
        return False
    a287 = NARC(a287_data)
    if len(a287.files) <= 12:
        return False

    default_ok = _patch_default_bottom_screen(a287, label)

    tile_bytes, n_tiles = _render_label_tiles_4bpp(label)
    _set_subpal15_white_shadow(a287, (4, 5, 6, 7))

    rg = bytearray(a287.files[8])
    rahc = rg.find(b"RAHC")
    if rahc < 0:
        return False
    h_tiles, w_tiles = struct.unpack_from("<HH", rg, rahc + 8)
    tsz = struct.unpack_from("<I", rg, rahc + 24)[0]
    toff = struct.unpack_from("<I", rg, rahc + 28)[0]
    insert_at = rahc + 8 + toff + tsz
    base_tile = tsz // 32
    extra = bytearray(32 * 32)
    extra[: len(tile_bytes)] = tile_bytes
    rg = rg[:insert_at] + extra + rg[insert_at:]

    struct.pack_into("<I", rg, 8, len(rg))
    struct.pack_into("<I", rg, rahc + 4, struct.unpack_from("<I", rg, rahc + 4)[0] + len(extra))
    struct.pack_into("<H", rg, rahc + 8, h_tiles + 1)
    struct.pack_into("<I", rg, rahc + 24, tsz + len(extra))
    sopc = rg.find(b"SOPC", insert_at + len(extra))
    if sopc >= 0 and sopc + 16 <= len(rg):
        struct.pack_into("<HH", rg, sopc + 12, w_tiles, h_tiles + 1)
    a287.files[8] = bytes(rg)

    for scr_idx in (10, 11, 12):
        a287.files[scr_idx] = _stamp_rcsn_bottom_left(a287.files[scr_idx], base_tile, n_tiles)

    rom.setFileByName("a/2/8/7", a287.save())
    return True


def _patch_dowsing_machine_bottom_screen(rom: "NintendoDSRom", label: str) -> bool:
    # Stamp label onto Dowsing Machine bottom-screen layers (a/2/8/5[5..7])
    a285_data = rom.getFileByName("a/2/8/5")
    if a285_data is None:
        return False
    a285 = NARC(a285_data)
    if len(a285.files) <= 7:
        return False

    tile_bytes, n_tiles = _render_label_tiles_4bpp(label)
    _set_subpal15_white_shadow(a285, (0, 1))

    rg = bytearray(a285.files[2])
    rahc = rg.find(b"RAHC")
    if rahc < 0:
        return False
    tsz = struct.unpack_from("<I", rg, rahc + 24)[0]
    toff = rahc + 8 + struct.unpack_from("<I", rg, rahc + 28)[0]
    ntiles = tsz // 32

    max_used = 0
    for scr_idx in (5, 6, 7):
        rcsn = a285.files[scr_idx]
        nrcs = rcsn.find(b"NRCS")
        if nrcs < 0:
            continue
        m_off = nrcs + 20
        for i in range(32 * 24):
            pos = m_off + i * 2
            if pos + 2 <= len(rcsn):
                tid = struct.unpack_from("<H", rcsn, pos)[0] & 0x3FF
                if tid > max_used:
                    max_used = tid

    base_tile = max_used + 1
    if base_tile + n_tiles > ntiles:
        return False
    write_off = toff + base_tile * 32
    rg[write_off : write_off + len(tile_bytes)] = tile_bytes
    a285.files[2] = bytes(rg)

    for scr_idx in (5, 6, 7):
        a285.files[scr_idx] = _stamp_rcsn_bottom_left(a285.files[scr_idx], base_tile, n_tiles)

    rom.setFileByName("a/2/8/5", a285.save())
    return True


def apply_version_overlay(rom: "NintendoDSRom", version: str | None) -> bool:
    # Stamp v<version> onto Title Screen always, and bottom screens on prereleases
    if not version or not str(version).strip():
        return False
    label = f"v{str(version).strip()}"
    patched = _patch_title_screen_version(rom, label)
    if is_prerelease_version(version):
        patched = _patch_cgear_bottom_screen(rom, label) or patched
        patched = _patch_dowsing_machine_bottom_screen(rom, label) or patched
    return patched
