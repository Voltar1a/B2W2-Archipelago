from __future__ import annotations

import os
import struct
from zipfile import BadZipFile, ZipFile
from typing import TYPE_CHECKING, Any, Dict

try:
    import orjson
except ImportError:
    import json as orjson
try:
    import NetUtils
except ImportError:
    NetUtils = None
try:
    import Utils
except ImportError:
    Utils = None
try:
    from settings import get_settings
except ImportError:
    get_settings = None
try:
    from worlds.Files import APAutoPatchInterface
except ImportError:
    APAutoPatchInterface = object

if TYPE_CHECKING:
    from . import PokemonB2W2World
    from .nds_compat import NintendoDSRom


class PokemonB2W2Patch(APAutoPatchInterface):
    game = "Pokemon Black 2 and White 2"
    patch_file_ending = ".apb2w2"
    result_file_ending = ".nds"

    def __init__(self, path: str, player=None, player_name="", world=None, server: str = ""):
        self.world = world
        self.player_name = player_name
        self.player = player
        self.files: dict[str, bytes] = {}
        self.path = path
        self.server = server
        if APAutoPatchInterface is not object:
            super().__init__(path, player, player_name, server)
        if os.path.isfile(path) and not world:
            try:
                self.read()
            except (BadZipFile, OSError, KeyError, ValueError):
                pass

    def write_contents(self, opened_zipfile: ZipFile) -> None:
        super().write_contents(opened_zipfile)
        if self.world:
            patch_data = self.world.build_patch_data() if hasattr(self.world, "build_patch_data") else self.world.fill_slot_data()
            slot_data = NetUtils.convert_to_base_types(patch_data)
            if getattr(self, "server", None):
                slot_data["server"] = self.server
            opened_zipfile.writestr(
                "slot_data.json",
                orjson.dumps(slot_data)
            )
            opened_zipfile.writestr(
                "seed_name.txt",
                self.world.multiworld.seed_name.encode("utf-8")
            )

    def get_manifest(self) -> Dict[str, Any]:
        manifest = super().get_manifest()
        manifest["b2w2_patch_version"] = 1
        if getattr(self, "server", None):
            manifest["server"] = self.server
        return manifest

    def read(self) -> None:
        if APAutoPatchInterface is not object and hasattr(super(), "read"):
            super().read()
            return
        with ZipFile(self.path, "r") as z:
            self.read_contents(z)

    def read_contents(self, opened_zipfile: ZipFile) -> Dict[str, Any]:
        manifest = super().read_contents(opened_zipfile) if APAutoPatchInterface is not object and hasattr(super(), "read_contents") else {}
        if not manifest and "archipelago.json" in opened_zipfile.namelist():
            try:
                manifest = orjson.loads(opened_zipfile.read("archipelago.json"))
            except (BadZipFile, OSError, KeyError, ValueError):
                pass
        for name in opened_zipfile.namelist():
            if name != "archipelago.json":
                self.files[name] = opened_zipfile.read(name)
        if "seed_name.txt" in self.files:
            self.seed_name = self.files["seed_name.txt"].decode("utf-8", errors="ignore").strip()
        elif hasattr(self, "world") and self.world:
            self.seed_name = self.world.multiworld.seed_name
        else:
            self.seed_name = ""
        if manifest.get("server"):
            self.server = manifest["server"]
        elif "slot_data.json" in self.files:
            try:
                sd = orjson.loads(self.files["slot_data.json"])
                if sd.get("server"):
                    self.server = sd["server"]
            except (KeyError, ValueError, TypeError):
                pass
        return manifest

    def get_file(self, file_name: str) -> bytes:
        if file_name not in self.files:
            self.read()
        return self.files[file_name]

    def patch(self, target: str) -> None:
        self.read()
        try:
            from .nds_compat import NintendoDSRom
        except (ImportError, ValueError):
            from nds_compat import NintendoDSRom

        version = "black2"
        slot_data: dict[str, Any] = {}
        options: dict[str, Any] = {}
        if "slot_data.json" in self.files:
            try:
                slot_data = orjson.loads(self.files["slot_data.json"])
                options = slot_data.get("options", {})
                version = options.get("version", "black2")
            except Exception as exc:
                raise ValueError(f"Failed to parse slot_data.json in patch file: {exc}") from exc
        options["slot_data"] = slot_data

        base_rom_path = get_base_rom_path(version)
        with open(base_rom_path, "rb") as f:
            base_data = f.read()

        rom = NintendoDSRom(base_data)
        is_white2 = (b"IRDO" in rom.name or rom.name[8:10] == b"W2" or rom.idCode[:4] == b"IRDO")

        if options.get("skip_intro", True):
            try:
                from .nds_compat import saveOverlayTable
            except (ImportError, ValueError):
                from nds_compat import saveOverlayTable
            ov_table = rom.loadArm9Overlays()
            ov162 = ov_table[162]
            ov_data = bytearray(ov162.data)

            addr = (
                (0x021A04D8, 0x0219CEC0, 0x3330)
                if is_white2
                else (0x021A0460, 0x0219CE80, 0x32F8)
            )
            strcopy_addr = 0x020486E4 if is_white2 else 0x020486B8

            custom_name = options.get("trainer_name")
            name = (
                str(custom_name).strip() if custom_name else self.player_name
            )[:7]
            if not name:
                name = "Player"
            gender = options.get("skip_intro_gender", "male")
            if str(gender).casefold() == "random":
                import hashlib, random
                _g_p = getattr(self, "player", 0) or options.get("player", 0) or 0
                _g_base = getattr(self, "seed_name", "") or str(options.get("seed", 0))
                _g_seed = int.from_bytes(hashlib.sha256(f"{_g_base}_{_g_p}_gender".encode("utf-8")).digest()[:8], "little")
                gender = "female" if random.Random(_g_seed).random() < 0.5 else "male"
            rival = (str(options.get("rival_name", "Hugh")).strip() or "Hugh")[:7]

            from_int = lambda num: num.to_bytes(2, byteorder="little")
            output = bytearray()
            output += b"\xe1\x6a"
            output += b"\xa0\x6d"
            output += b"\x09\x6a"
            output += (
                b"\x01\x22"
                if str(gender).casefold() in ("female", "rosa", "1", "hilda", "3")
                else b"\x00\x22"
            )
            output += from_int(0x2300 + len(name))
            output += b"\x8b\x70"

            for i in range(len(name)):
                enc = name[i].encode("utf-16-le")
                output += from_int(0x2300 + enc[0])
                output += from_int(0x700B + 0x40 * (i * 2 + 8))
                output += from_int(0x2300 + enc[1])
                output += from_int(0x700B + 0x40 * (i * 2 + 9))

            output += b"\xff\x23"
            output += from_int(0x700B + 0x40 * (len(name) * 2 + 8))
            output += from_int(0x700B + 0x40 * (len(name) * 2 + 9))

            offset = (addr[0] - (addr[1] + addr[2] + len(output) + 4)) & 0x7FFFFF
            output += from_int(
                ((offset >> 12) & 0x07FF) | 0xF000
            ) + from_int(((offset >> 1) & 0x07FF) | 0xF800)

            output += b"\x21\x1c\x64\x31"

            for i in range(len(rival)):
                enc = rival[i].encode("utf-16-le")
                output += from_int(0x2300 + enc[0])
                output += from_int(0x700B + 0x40 * (i * 2))
                output += from_int(0x2300 + enc[1])
                output += from_int(0x700B + 0x40 * (i * 2 + 1))

            output += b"\xff\x23"
            output += from_int(0x700B + 0x40 * (len(rival) * 2))
            output += from_int(0x700B + 0x40 * (len(rival) * 2 + 1))

            output += b"\x01\x20\xf8\xbd"

            ov_data[addr[2] : addr[2] + len(output)] = output

            # Skip unused NewGame_Init preloads (ov280/ov294 loads, intro sound preload, Cinccino cry)
            ng_init_off = 0x3284 if is_white2 else 0x324C
            ng_exit_unload_off = 0x34A2 if is_white2 else 0x346A
            if ov_data[ng_init_off : ng_init_off + 2] == b"\x38\x1c":
                ov_data[ng_init_off : ng_init_off + 6] = b"\xa5\x63\x00\x20\x32\xe0"
                ov_data[ng_exit_unload_off : ng_exit_unload_off + 4] = b"\xc0\x46\xc0\x46"

            ov162.data = bytes(ov_data)
            rom.files[ov162.fileID] = ov162.save(compress=ov162.compressed)
            rom.arm9OverlayTable = saveOverlayTable(ov_table)

        try:
            from .patch.faster_story import apply_faster_story
        except (ImportError, ValueError):
            from patch.faster_story import apply_faster_story
        apply_faster_story(rom, is_white2, options)

        try:
            from .patch.story_roadblocks import apply_story_roadblocks
        except (ImportError, ValueError):
            from patch.story_roadblocks import apply_story_roadblocks
        apply_story_roadblocks(rom, is_white2, options)

        try:
            from .patch.extra_logic import apply_extra_logic
        except (ImportError, ValueError):
            from patch.extra_logic import apply_extra_logic
        apply_extra_logic(rom, is_white2, options)

        try:
            from .patch.world_leaders import apply_world_leaders
        except (ImportError, ValueError):
            from patch.world_leaders import apply_world_leaders
        apply_world_leaders(rom, is_white2, options)

        import hashlib
        try:
            from .randomise import apply_randomisation
        except (ImportError, ValueError):
            from randomise import apply_randomisation
        p_num = getattr(self, "player", 0) or options.get("player", 0) or 0
        seed_base = getattr(self, "seed_name", "") or str(options.get("seed", 0))
        seed_str = f"{seed_base}_{p_num}" if seed_base else str(p_num)
        seed_int = int.from_bytes(hashlib.sha256(seed_str.encode("utf-8")).digest()[:8], "little")
        options["seed"] = seed_int
        apply_randomisation(rom, options, is_white2, seed=seed_int)

        if options.get("living_room_starter", True) or (options.get("starting_town") and options.get("starting_town") != "Aspertia City"):
            try:
                from .patch.living_room_starter import apply_living_room_starter
            except (ImportError, ValueError):
                from patch.living_room_starter import apply_living_room_starter
            apply_living_room_starter(rom, options)

        try:
            from .patch.starting_town import apply_starting_town
        except (ImportError, ValueError):
            from patch.starting_town import apply_starting_town
        apply_starting_town(rom, is_white2, options)

        apply_qol_patches(rom, options)

        try:
            from .patch.player_sprite import apply_player_sprite, apply_randomise_back_sprite
        except (ImportError, ValueError):
            from patch.player_sprite import apply_player_sprite, apply_randomise_back_sprite
        apply_player_sprite(rom, options)
        apply_randomise_back_sprite(rom, options, seed=seed_int)

        try:
            from .patch.world_leaders import apply_world_leaders_bgm_hook
        except (ImportError, ValueError):
            from patch.world_leaders import apply_world_leaders_bgm_hook
        apply_world_leaders_bgm_hook(rom, is_white2, options)

        try:
            from .patch.text import apply_check_text
        except (ImportError, ValueError):
            from patch.text import apply_check_text
        apply_check_text(rom, slot_data)

        try:
            from .patch.scripts import patch_scripts_from_rom
        except (ImportError, ValueError):
            from patch.scripts import patch_scripts_from_rom
        patch_scripts_from_rom(rom, slot_data, options=options)

        try:
            from .patch.aptransceiver import apply_aptransceiver
        except (ImportError, ValueError):
            from patch.aptransceiver import apply_aptransceiver
        apply_aptransceiver(rom, options)

        try:
            from .patch.version_overlay import apply_version_overlay
        except (ImportError, ValueError):
            from patch.version_overlay import apply_version_overlay
        _apw_ver = str(slot_data.get("apworld_version") or options.get("apworld_version") or "")
        if not _apw_ver:
            try:
                from . import APWORLD_VERSION as _apw_ver
            except (ImportError, ValueError):
                _apw_ver = ""
        apply_version_overlay(rom, _apw_ver)

        if getattr(rom, "_decompressed_arm9", None) is not None:
            try:
                from .nds_compat import codeCompression
            except (ImportError, ValueError):
                from nds_compat import codeCompression
            old_end_addr = rom.arm9RamAddress + len(rom.arm9)
            arm9_comp = bytearray(codeCompression.compress(bytes(rom._decompressed_arm9), isArm9=True))
            new_end_addr = rom.arm9RamAddress + len(arm9_comp)
            target_bytes = struct.pack("<I", old_end_addr)
            ptr_idx = arm9_comp[:0x4000].find(target_bytes)
            if ptr_idx != -1:
                struct.pack_into("<I", arm9_comp, ptr_idx, new_end_addr)
            elif len(arm9_comp) >= 0xFC8:
                struct.pack_into("<I", arm9_comp, 0xFC4, new_end_addr)
            rom.arm9 = bytes(arm9_comp)

        p_name = getattr(self, "player_name", "") or options.get("trainer_name", "Volt")
        player_name_bytes = p_name.encode("utf-8")[:31]
        seed_bytes = getattr(self, "seed_name", "").encode("utf-8")
        avail_seed = 31 - len(player_name_bytes)
        if avail_seed > 4 and seed_bytes:
            header_name_field = player_name_bytes + b"\0" + seed_bytes[:avail_seed]
        else:
            header_name_field = player_name_bytes

        pad = rom.pad088[:0x15] + b"\x01\x00\x00" + header_name_field
        rom.pad088 = pad + bytes(0x38 - len(pad))

        with open(target, "wb") as f:
            finished = rom.save(updateDeviceCapacity=True)
            k = 1
            while k < len(finished):
                k <<= 1
            f.write(finished + b"\0" * (k - len(finished)))


class PokemonB2Patch(PokemonB2W2Patch):
    game = "Pokemon Black 2 and White 2"
    patch_file_ending = ".apb2"
    result_file_ending = ".nds"


class PokemonW2Patch(PokemonB2W2Patch):
    game = "Pokemon Black 2 and White 2"
    patch_file_ending = ".apw2"
    result_file_ending = ".nds"


def make_bl(from_addr: int, to_addr: int) -> bytes:
    diff = to_addr - (from_addr + 4)
    imm24 = diff >> 1
    h1 = 0xF000 | ((imm24 >> 11) & 0x7FF)
    h2 = 0xF800 | (imm24 & 0x7FF)
    return h1.to_bytes(2, "little") + h2.to_bytes(2, "little")


def apply_qol_patches(rom: "NintendoDSRom", options: dict[str, Any]) -> None:
    # QoL patches to ARM9, overlays 36 & 167, and NARCs based on user options
    try:
        from .nds_compat import codeCompression
        from .nds_compat import saveOverlayTable
        from .nds_compat import NARC
    except (ImportError, ValueError):
        from nds_compat import codeCompression
        from nds_compat import saveOverlayTable
        from nds_compat import NARC

    battle_style = str(options.get("battle_style", "shift")).casefold()
    battle_scene = str(options.get("battle_scene", "on")).casefold()
    instant_text = bool(options.get("instant_text", False))
    is_white2 = (b"IRDO" in rom.name or rom.name[8:10] == b"W2" or rom.idCode[:4] == b"IRDO")

    arm9 = getattr(rom, "_decompressed_arm9", None)
    if arm9 is None:
        arm9 = bytearray(codeCompression.decompress(rom.arm9))
        rom._decompressed_arm9 = arm9
    ov_chk_pat = b"\xF0\xB5\x97\xB0\x05\x1C\x0E\x1C\x17\x1C\x12\xAA\x00\x21\x14\x22\x1C\x1C"
    ov_chk_idx = arm9.find(ov_chk_pat)
    if ov_chk_idx != -1:
        arm9[ov_chk_idx : ov_chk_idx + 4] = b"\x01\x20\x70\x47"

    if battle_style in ("set", "1") or battle_scene in ("off", "turned_off", "1") or instant_text:
        is_white2 = (b"IRDO" in rom.name or rom.name[8:10] == b"W2" or rom.idCode[:4] == b"IRDO")
        if instant_text:
            a002_data = rom.getFileByName("a/0/0/2")
            if a002_data is not None:
                a002 = NARC(a002_data)
                try:
                    from .patch.text import decode, encode
                except (ImportError, ValueError):
                    from patch.text import decode, encode
                texts = decode(a002.files[19])
                modified = False
                for idx in (7, 8, 9, 10, 54):
                    if idx < len(texts[0]) and "[End]" in texts[0][idx].line:
                        texts[0][idx].line = texts[0][idx].line.replace("[End]", "")
                        modified = True
                if modified:
                    a002.files[19] = encode(texts)
                    rom.setFileByName("a/0/0/2", a002.save())

        cfg_pat = b"\x0F\x20\x81\x43\x01\x20"
        cfg_idx = arm9.find(cfg_pat)
        if cfg_idx != -1:
            if instant_text:
                arm9[cfg_idx + 4] = 0x02  # Default to fast text speed in config_init
            if battle_style in ("set", "1") and arm9[cfg_idx + 0x16 : cfg_idx + 0x18] == b"\x40\x21":
                arm9[cfg_idx + 0x18] = 0x0A  # Set mode bit
            if battle_scene in ("off", "turned_off", "1") and arm9[cfg_idx + 0x1E : cfg_idx + 0x20] == b"\x80\x21":
                arm9[cfg_idx + 0x20] = 0x0A  # Battle scene off bit

    hold_a_turbo_enabled = bool(options.get("hold_a_turbo", False))
    auto_run_enabled = bool(options.get("auto_run", False))
    guaranteed_escape_enabled = bool(options.get("guaranteed_escape", False))
    fast_fishing_enabled = bool(options.get("fast_fishing", True))
    bike_everywhere_enabled = bool(options.get("bike_everywhere", True))
    perma_repel_enabled = bool(options.get("perma_repel", options.get("infinite_repels", False)))

    arm9_base = rom.arm9RamAddress
    delta = 0x2C if is_white2 else 0
    get_repeat_addr = 0x0203DEFC + delta
    freespot_pat = b"\xf8\x43\x2d\xe9\x00\x60\xa0\xe1\xba\x30\xd6\xe1\x01\x50\xa0\xe1\x02\x40\xa0\xe1\x20\x00\x53\xe3"
    freespot_idx = arm9.find(freespot_pat)
    dwc_base = (arm9_base + freespot_idx) if freespot_idx != -1 else (0x02059178 if is_white2 else 0x0205914C)

    # IsQoLEnabled(R0=work_sub_off, R1=default_on) helper at dwc_base + 0x00 (0x34 bytes)
    helper_addr = dwc_base
    helper_code = bytearray()
    helper_code += b"\x30\xb5\x04\x1c\x0d\x1c"
    helper_code += make_bl(helper_addr + 0x06, 0x020072FC)
    helper_code += b"\x00\x28\x0c\xd0\x2d\x21"
    helper_code += make_bl(helper_addr + 0x10, 0x02017A5C)
    helper_code += b"\x00\x28\x07\xd0"
    helper_code += b"\x03\x21\x09\x02\x09\x19\x40\x5a"
    helper_code += b"\x01\x28\x03\xd0\x02\x28\x03\xd0"
    helper_code += b"\x28\x1c\x30\xbd\x01\x20\x30\xbd\x00\x20\x30\xbd"
    assert len(helper_code) == 0x34

    # BikeHook(R0=zone_header_ptr) at dwc_base + 0x34 (0x20 bytes)
    bike_hook_addr = dwc_base + 0x34
    bike_code = bytearray()
    bike_code += b"\x10\xb5\xc4\x8b\x64\x05\xe4\x0f"
    bike_code += b"\x54\x20" + (b"\x01\x21" if bike_everywhere_enabled else b"\x00\x21")
    bike_code += make_bl(bike_hook_addr + 0x0C, helper_addr)
    bike_code += b"\x00\x28\x01\xd0\x01\x20\x10\xbd\x20\x1c\x10\xbd\xc0\x46\xc0\x46"
    assert len(bike_code) == 0x20

    # AutoRunGridHook() at dwc_base + 0x54 (0x20 bytes)
    autorun_grid_addr = dwc_base + 0x54
    autorun_grid_code = bytearray()
    autorun_grid_code += b"\x0d\xb5\x4e\x20" + (b"\x01\x21" if auto_run_enabled else b"\x00\x21")
    autorun_grid_code += make_bl(autorun_grid_addr + 0x06, helper_addr)
    autorun_grid_code += b"\x01\x9a\x02\x21\x0a\x40\x52\x08\x50\x40\x00\x28\x02\xd1\x03\x98\x0c\x30\x03\x90\x0d\xbd"
    assert len(autorun_grid_code) == 0x20

    # AutoRunRailHook() at dwc_base + 0x74 (0x20 bytes)
    autorun_rail_addr = dwc_base + 0x74
    autorun_rail_code = bytearray()
    autorun_rail_code += b"\x0d\xb5\x4e\x20" + (b"\x01\x21" if auto_run_enabled else b"\x00\x21")
    autorun_rail_code += make_bl(autorun_rail_addr + 0x06, helper_addr)
    autorun_rail_code += b"\x02\x9a\x02\x21\x0a\x40\x52\x08\x50\x40\x00\x28\x02\xd1\x03\x98\x06\x30\x03\x90\x0d\xbd"
    assert len(autorun_rail_code) == 0x20

    # FishTimerHook() at dwc_base + 0x94 (0x18 bytes)
    fish_timer_addr = dwc_base + 0x94
    fish_timer_code = bytearray()
    fish_timer_code += b"\x00\xb5\x52\x20" + (b"\x01\x21" if fast_fishing_enabled else b"\x00\x21")
    fish_timer_code += make_bl(fish_timer_addr + 0x06, helper_addr)
    fish_timer_code += b"\x00\x28\x00\xd1\x5a\x20"
    fish_timer_code += make_bl(fish_timer_addr + 0x10, 0x02005784)
    fish_timer_code += b"\x00\xbd\xc0\x46"
    assert len(fish_timer_code) == 0x18

    # FishBiteHook() at dwc_base + 0xAC (0x1C bytes)
    fish_bite_addr = dwc_base + 0xAC
    fish_bite_code = bytearray()
    fish_bite_code += b"\x0f\xb5\x52\x20" + (b"\x01\x21" if fast_fishing_enabled else b"\x00\x21")
    fish_bite_code += make_bl(fish_bite_addr + 0x06, helper_addr)
    fish_bite_code += b"\x00\x28\x02\xd1\x00\x98\xa0\x42\x02\xd8\x04\x98\x06\x30\x04\x90\x0f\xbd"
    assert len(fish_bite_code) == 0x1C

    # EscapeHook() at dwc_base + 0xC8 (0x1C bytes)
    escape_hook_addr = dwc_base + 0xC8
    escape_code = bytearray()
    escape_code += b"\x0f\xb5\x50\x20" + (b"\x01\x21" if guaranteed_escape_enabled else b"\x00\x21")
    escape_code += make_bl(escape_hook_addr + 0x06, helper_addr)
    escape_code += b"\x00\x28\x02\xd1\x01\x99\x8c\x42\x02\xd9\x04\x98\x24\x30\x04\x90\x0f\xbd"
    assert len(escape_code) == 0x1C

    # Debounces 30vs60 a press problems
    turbo_keypad_addr = dwc_base + 0xE4
    copy_p30_addr = dwc_base + 0x10C
    raw_pressed_addr = dwc_base + 0x120
    raw_p60_addr = raw_pressed_addr + 0x1C

    turbo_keypad_code = bytearray()
    turbo_keypad_code += b"\xe0\x60\x0d\xb5\x21\x69\x07\x4a\x11\x60\x53\x68\x0b\x43\x53\x60\x36\x20"
    turbo_keypad_code += (b"\x01\x21" if hold_a_turbo_enabled else b"\x00\x21")
    turbo_keypad_code += make_bl(turbo_keypad_addr + 0x14, helper_addr)
    turbo_keypad_code += b"\x00\x28\x01\xd0\x61\x69\x00\xe0\x21\x69\x0d\xbd"
    turbo_keypad_code += struct.pack("<I", raw_p60_addr)
    assert len(turbo_keypad_code) == 0x28

    copy_p30_code = bytearray()
    copy_p30_code += b"\x60\x6b\xa0\x62\x02\x48\x41\x68\x81\x60\x00\x21\x41\x60\x70\x47"
    copy_p30_code += struct.pack("<I", raw_p60_addr)
    assert len(copy_p30_code) == 0x14

    get_mgr_addr = 0x0203D2D8 + delta
    raw_pressed_code = bytearray()
    raw_pressed_code += b"\x10\xb5"
    raw_pressed_code += make_bl(raw_pressed_addr + 0x02, get_mgr_addr)
    raw_pressed_code += b"\x3d\x30\x04\x78\x03\x48\x1e\x2c\x01\xd1\x80\x68\x10\xbd\x00\x68\x10\xbd"
    raw_pressed_code += struct.pack("<I", raw_p60_addr)
    raw_pressed_code += b"\x00" * 12
    assert len(raw_pressed_code) == 0x28

    qol_blob = (
        helper_code + bike_code + autorun_grid_code + autorun_rail_code
        + fish_timer_code + fish_bite_code + escape_code
        + turbo_keypad_code + copy_p30_code + raw_pressed_code
    )
    assert len(qol_blob) == 0x148
    dwc_off = dwc_base - arm9_base
    arm9[dwc_off : dwc_off + len(qol_blob)] = qol_blob

    keypad_pat = bytes.fromhex("e0602169e161a06160692062201c")
    keypad_idx = arm9.find(keypad_pat)
    if keypad_idx != -1:
        arm9[keypad_idx : keypad_idx + 4] = make_bl(arm9_base + keypad_idx, turbo_keypad_addr)
        if arm9[keypad_idx + 0x3C : keypad_idx + 0x40] == b"\x60\x6b\xa0\x62":
            arm9[keypad_idx + 0x3C : keypad_idx + 0x40] = make_bl(
                arm9_base + keypad_idx + 0x3C, copy_p30_addr
            )

    # Stop Turbo A at choices
    for menu_off in (
        0x218A8, 0x276D2, 0x276EC, 0x27700, 0x27714, 0x27738,
        0x2774C, 0x277F4, 0x27808, 0x27952, 0x27964, 0x27976, 0x29F44,
    ):
        site_off = menu_off + delta
        arm9[site_off : site_off + 4] = make_bl(arm9_base + site_off, raw_pressed_addr)

    bike_allowed_pat = b"\xc0\x8b\x40\x05\xc0\x0f\x08\xbd"
    bike_allowed_off = arm9.find(bike_allowed_pat)
    if bike_allowed_off != -1:
        arm9[bike_allowed_off : bike_allowed_off + 6] = make_bl(
            arm9_base + bike_allowed_off, bike_hook_addr
        ) + b"\xc0\x46"

    # Unova Link - Key System Difficulty (0x02010528, identical in B2 & W2: 0=Easy, 1=Normal, 2=Challenge)
    difficulty_opt = str(options.get("difficulty", "normal")).casefold()
    diff_off = 0x02010528 - arm9_base
    if difficulty_opt in ("easy", "1"):
        arm9[diff_off : diff_off + 4] = b"\x00\x20\x70\x47"
    elif difficulty_opt in ("challenge", "2"):
        arm9[diff_off : diff_off + 4] = b"\x02\x20\x70\x47"

    # Unova Link - Underground Ruins Chamber Key (0x020105A0, identical in B2 & W2)
    # Reads EventWork 16728 (offset 0x2B0 = 0xAC << 2): 0=Rock Peak, 1=Iron, 2=Iceberg
    chamber_addr = 0x020105A0
    chamber_off = chamber_addr - arm9_base
    chamber_code = bytearray()
    chamber_code += b"\x00\xb5"
    chamber_code += make_bl(chamber_addr + 0x02, 0x020072FC)
    chamber_code += b"\x00\x28\x08\xd0"
    chamber_code += b"\x2d\x21"
    chamber_code += make_bl(chamber_addr + 0x0C, 0x02017A5C)
    chamber_code += b"\x00\x28\x03\xd0"
    chamber_code += b"\xac\x21\x89\x00\x40\x5a\x00\xbd"
    chamber_code += b"\x00\x20\x00\xbd"
    assert len(chamber_code) == 0x20
    arm9[chamber_off : chamber_off + len(chamber_code)] = chamber_code

    # Unova Link - Memory Link ARM9 getters (0x02010B90..0x02010BEC, identical in B2 & W2)
    if bool(options.get("memory_link", True)):
        ml_starter = int(options.get("memory_link_starter", 0))
        if ml_starter not in (0, 1, 2):
            ml_starter = 0
        raw_gender = str(options.get("skip_intro_gender", "nate")).casefold()
        bw1_is_female = raw_gender in ("female", "rosa", "1", "hilda", "3")
        bw1_gender_byte = 1 if bw1_is_female else 0
        raw_bw1_name = str(options.get("bw1_trainer_name", "")).strip()
        if not raw_bw1_name:
            raw_bw1_name = "Hilda" if bw1_is_female else "Hilbert"
        raw_bw1_name = raw_bw1_name[:7]
        bw1_name_bytes = raw_bw1_name.encode("utf-16-le") + b"\xff\xff"
        bw1_name_bytes = bw1_name_bytes.ljust(16, b"\xff")[:16]

        ml_flag_off = 0x02010B90 - arm9_base
        arm9[ml_flag_off : ml_flag_off + 4] = b"\x01\x20\x70\x47"
        arm9[ml_flag_off + 4 : ml_flag_off + 20] = bw1_name_bytes

        ml_var_off = 0x02010BC0 - arm9_base
        arm9[ml_var_off : ml_var_off + 12] = bytes([
            0x00, 0x29,
            0x01, 0xD1,
            ml_starter & 0xFF, 0x20,
            0x70, 0x47,
            0x01, 0x20,
            0x70, 0x47,
        ])

        ml_linked_off = 0x02010BCC - arm9_base
        arm9[ml_linked_off : ml_linked_off + 4] = b"\x01\x20\x70\x47"

        ml_gender_off = 0x02010BD8 - arm9_base
        arm9[ml_gender_off : ml_gender_off + 4] = bytes([bw1_gender_byte, 0x20, 0x70, 0x47])

        ml_name_off = 0x02010BE4 - arm9_base
        arm9[ml_name_off : ml_name_off + 8] = b"\x00\x48\x70\x47" + struct.pack("<I", 0x02010B94)

    ov_table = rom.loadArm9Overlays()
    dirty_ovs: set[int] = set()

    if 167 in ov_table:
        ov167 = ov_table[167]
        ov167_data = bytearray(ov167.data)
        modified_ov167 = False

        # Dynamic catch rate (var 16792 / 16812), EXP (var 16793 / 16811), and Sphere Level Cap (var 16797) hooks
        if len(ov167_data) >= 0x20600:
            # Decode BtlPoke_GetValue(btl_poke, val_id) dynamically from ov167 + 0x1572E (works on B2 & W2)
            _h1 = int.from_bytes(ov167_data[0x1572E:0x15730], "little")
            _h2 = int.from_bytes(ov167_data[0x15730:0x15732], "little")
            _imm = ((_h1 & 0x7FF) << 12) | ((_h2 & 0x7FF) << 1)
            if _imm & 0x400000:
                _imm -= 0x800000
            fn_btlpoke_get_val = ov167.ramAddress + 0x1572E + 4 + _imm

            # Decode BtlPoke_GetPokePara(btl_poke) dynamically from ov167 + 0x15716 (works on B2 & W2)
            _bp1 = int.from_bytes(ov167_data[0x15716:0x15718], "little")
            _bp2 = int.from_bytes(ov167_data[0x15718:0x1571A], "little")
            _bpimm = ((_bp1 & 0x7FF) << 12) | ((_bp2 & 0x7FF) << 1)
            if _bpimm & 0x400000:
                _bpimm -= 0x800000
            fn_btlpoke_get_pkm = ov167.ramAddress + 0x15716 + 4 + _bpimm
            fn_calc_min_exp = 0x0201D5E0 if is_white2 else 0x0201D5B4
            exp_clamp_addr = dwc_base + 0x780

            # Decode PokePara_GetParam(poke, param, buf) dynamically from ov165 + 0x8B26 (B2=0x0201CCF8, W2=0x0201CD24)
            fn_pokepara_get_param = 0x0201CD24 if is_white2 else 0x0201CCF8
            if 165 in ov_table and len(ov_table[165].data) > 0x8B2A:
                _ov165_d = ov_table[165].data
                if _ov165_d[0x8B22:0x8B26] == b"\x9e\x21\x00\x22":
                    _ph1 = int.from_bytes(_ov165_d[0x8B26:0x8B28], "little")
                    _ph2 = int.from_bytes(_ov165_d[0x8B28:0x8B2A], "little")
                    _pimm = ((_ph1 & 0x7FF) << 12) | ((_ph2 & 0x7FF) << 1)
                    if _pimm & 0x400000:
                        _pimm -= 0x800000
                    fn_pokepara_get_param = ov_table[165].ramAddress + 0x8B26 + 4 + _pimm

            # RareCandyCapHook at dwc_base + 0x4C0 (0x30 bytes):
            # Called from ov165 + 0x8B26 & 0x9068; returns 100 when var 16797 > 0 and level >= cap
            rare_candy_cap_addr = dwc_base + 0x4C0
            rc_code = bytearray()
            rc_code += b"\x10\xb5"
            rc_code += make_bl(rare_candy_cap_addr + 0x02, fn_pokepara_get_param)
            rc_code += b"\x04\x1c"
            rc_code += make_bl(rare_candy_cap_addr + 0x08, 0x020072FC)
            rc_code += b"\x00\x28\x0d\xd0"
            rc_code += b"\x2d\x21"
            rc_code += make_bl(rare_candy_cap_addr + 0x12, 0x02017A5C)
            rc_code += b"\x00\x28\x08\xd0"
            rc_code += b"\xce\x21\x89\x00\x02\x31\x41\x5a"
            rc_code += b"\x00\x29\x02\xd0"
            rc_code += b"\x8c\x42\x00\xdb"
            rc_code += b"\x64\x24"
            rc_code += b"\x20\x1c\x10\xbd"
            assert len(rc_code) == 0x30

            # MulDecU32(r0=base, r1=int_part, r2=frac_milli) at dwc_base + 0x4F0 (0x30 bytes)
            # Returns base * int_part + (base * frac_milli) / 1000 using DS HW Divider
            mul_div_addr = dwc_base + 0x4F0
            md_code = bytearray()
            md_code += b"\x03\x1c\x41\x43"
            md_code += b"\x00\x2a\x0c\xd0"
            md_code += b"\x5a\x43"
            md_code += b"\x07\x4b"
            md_code += b"\x00\x20\x18\x80"
            md_code += b"\x1a\x61"
            md_code += b"\x06\x48\x98\x61"
            md_code += b"\x18\x88\xc0\x0b\xfc\xd1"
            md_code += b"\x18\x6a\x40\x18\x70\x47"
            md_code += b"\x08\x1c\x70\x47\xc0\x46"
            md_code += (0x04000280).to_bytes(4, "little")
            md_code += (1000).to_bytes(4, "little")
            assert len(md_code) == 0x30

            # ExpCapAndMultHook at dwc_base + 0x520 (0x5C bytes)
            exp_hook_addr = dwc_base + 0x520
            exp_code = bytearray()
            exp_code += b"\x70\xb5"
            exp_code += make_bl(exp_hook_addr + 0x02, 0x020137F0)
            exp_code += b"\x04\x1c"
            exp_code += make_bl(exp_hook_addr + 0x08, 0x020072FC)
            exp_code += b"\x00\x28\x22\xd0"
            exp_code += b"\x2d\x21"
            exp_code += make_bl(exp_hook_addr + 0x12, 0x02017A5C)
            exp_code += b"\x00\x28\x1d\xd0"
            exp_code += b"\x05\x1c"
            exp_code += b"\xce\x21\x89\x00\x02\x31\x6e\x5a"
            exp_code += b"\x00\x2e\x07\xd0"
            exp_code += b"\x38\x1c\x0f\x21"
            exp_code += make_bl(exp_hook_addr + 0x2C, fn_btlpoke_get_val)
            exp_code += b"\xb0\x42\x01\xdb"
            exp_code += b"\x00\x20\x70\xbd"
            exp_code += b"\xcc\x21\x89\x00\x02\x31\x69\x5a"
            exp_code += b"\xd5\x22\x92\x00\x02\x32\xaa\x5a"
            exp_code += b"\x20\x1c"
            exp_code += make_bl(exp_hook_addr + 0x4A, mul_div_addr)
            exp_code += b"\x31\x1c"
            exp_code += make_bl(exp_hook_addr + 0x50, exp_clamp_addr)
            exp_code += b"\x70\xbd"
            exp_code += b"\x20\x1c\x70\xbd"
            exp_code += b"\xc0\x46"
            assert len(exp_code) == 0x5C

            # ClampExpToCap(r0=gained_exp, r1=cap, r7=btl_poke) at dwc_base + 0x780 (0x54 bytes):
            clamp_code = bytearray()
            clamp_code += b"\x00\x29\x00\xd1\x70\x47"
            clamp_code += b"\xf0\xb5\x04\x1c\x0e\x1c\x38\x1c"
            clamp_code += make_bl(exp_clamp_addr + 0x0E, fn_btlpoke_get_pkm)
            clamp_code += b"\x05\x1c\x08\x21\x00\x22"
            clamp_code += make_bl(exp_clamp_addr + 0x18, fn_pokepara_get_param)
            clamp_code += b"\x07\x1c\x28\x1c\x05\x21\x00\x22"
            clamp_code += make_bl(exp_clamp_addr + 0x24, fn_pokepara_get_param)
            clamp_code += b"\x01\xb4\x28\x1c\x6f\x21\x00\x22"
            clamp_code += make_bl(exp_clamp_addr + 0x30, fn_pokepara_get_param)
            clamp_code += b"\x01\x1c\x01\xbc\x32\x1c"
            clamp_code += make_bl(exp_clamp_addr + 0x3A, fn_calc_min_exp)
            clamp_code += b"\x87\x42\x03\xd2"
            clamp_code += b"\xc0\x1b\x84\x42\x02\xd9"
            clamp_code += b"\xf0\xbd"
            clamp_code += b"\x00\x20\xf0\xbd"
            clamp_code += b"\x20\x1c\xf0\xbd\xc0\x46"
            assert len(clamp_code) == 0x54

            # CatchMultHook at dwc_base + 0x57C (0x44 bytes)
            cap_hook_addr = dwc_base + 0x57C
            cap_code = bytearray()
            cap_code += b"\x30\xb5"
            cap_code += make_bl(cap_hook_addr + 0x02, 0x02013838)
            cap_code += b"\x04\x1c"
            cap_code += make_bl(cap_hook_addr + 0x08, 0x020072FC)
            cap_code += b"\x00\x28\x16\xd0"
            cap_code += b"\x2d\x21"
            cap_code += make_bl(cap_hook_addr + 0x12, 0x02017A5C)
            cap_code += b"\x00\x28\x11\xd0"
            cap_code += b"\x05\x1c"
            cap_code += b"\xcc\x21\x89\x00\x69\x5a"
            cap_code += b"\xd6\x22\x92\x00\xaa\x5a"
            cap_code += b"\xff\x29\x04\xd1"
            cap_code += b"\x00\x2a\x02\xd1"
            cap_code += b"\xff\x20\x00\x03\x30\xbd"
            cap_code += b"\x20\x1c"
            cap_code += make_bl(cap_hook_addr + 0x38, mul_div_addr)
            cap_code += b"\x30\xbd"
            cap_code += b"\x20\x1c\x30\xbd"
            cap_code += b"\xc0\x46"
            assert len(cap_code) == 0x44

            cap_blob = rc_code + md_code + exp_code + cap_code
            arm9[dwc_off + 0x4C0 : dwc_off + 0x4C0 + len(cap_blob)] = cap_blob
            arm9[dwc_off + 0x780 : dwc_off + 0x780 + len(clamp_code)] = clamp_code

            ov167_data[0x157b0 : 0x157b4] = make_bl(ov167.ramAddress + 0x157b0, exp_hook_addr)
            ov167_data[0x15f26 : 0x15f2a] = make_bl(ov167.ramAddress + 0x15f26, cap_hook_addr)
            modified_ov167 = True

            # Patch ov165 Rare Candy level < 100 checks (0x8B26 CanUseItem & 0x9068 UseItem)
            if 165 in ov_table:
                ov165 = ov_table[165]
                ov165_data = bytearray(ov165.data)
                modified_ov165 = False
                if ov165_data[0x8B22:0x8B26] == b"\x9e\x21\x00\x22" and ov165_data[0x9064:0x9068] == b"\x9e\x21\x00\x22":
                    ov165_data[0x8B26:0x8B2A] = make_bl(ov165.ramAddress + 0x8B26, rare_candy_cap_addr)
                    ov165_data[0x9068:0x906C] = make_bl(ov165.ramAddress + 0x9068, rare_candy_cap_addr)
                    modified_ov165 = True
                if ov165_data[0x1B54:0x1B5A] == b"\x54\x32\x12\x88\xe1\x6b":
                    ov165_data[0x1B6A:0x1B6E] = b"\xc0\x46\xc0\x46"
                    modified_ov165 = True
                if modified_ov165:
                    ov165.data = bytes(ov165_data)
                    dirty_ovs.add(165)

            # Patch ov284 (Evolution Scene) so held evolution items (methods 6, 19, 20) are never consumed
            if 284 in ov_table:
                ov284 = ov_table[284]
                ov284_data = bytearray(ov284.data)
                if ov284_data[0x5A8:0x5AC] == b"\xe8\x7a\x06\x28":
                    ov284_data[0x5EC:0x5F0] = b"\xc0\x46\xc0\x46"
                    ov284.data = bytes(ov284_data)
                    dirty_ovs.add(284)

        esc_pat = b"\x8C\x42\x11\xD8"
        esc_pos = ov167_data.find(esc_pat)
        if esc_pos != -1:
            ov167_data[esc_pos : esc_pos + 4] = make_bl(ov167.ramAddress + esc_pos, escape_hook_addr)
            modified_ov167 = True

        if modified_ov167:
            ov167.data = bytes(ov167_data)
            dirty_ovs.add(167)

    if 33 in ov_table:
        ov33 = ov_table[33]
        ov33_data = bytearray(ov33.data)
        if ov33_data[0x294C : 0x294E] == b"\x5A\x20":
            ov33_data[0x294C : 0x2952] = make_bl(ov33.ramAddress + 0x294C, fish_timer_addr) + b"\xc0\x46"
            ov33.data = bytes(ov33_data)
            dirty_ovs.add(33)

    ov36 = ov_table[36]
    ov36_data = bytearray(ov36.data)
    modified_ov36 = False

    # Dynamic blind trainers (var 16794)
    if len(ov36_data) >= 0x28ADC:
        hook_off = 0x28AAC
        hook_ram = ov36.ramAddress + hook_off
        vanilla_func = ov36.ramAddress + 0x26894

        blind_trainers_enabled = bool(options.get("blind_trainers", False))
        hook_code = bytearray()
        hook_code += b"\x07\xb5"
        # Bypass blind trainers in Nimbasa Gym (zone 63)
        hook_code += b"\xe8\x23\xc3\x5a\x3f\x2b\x06\xd0"
        # Call IsQoLEnabled(work_sub_off=0x34, default_on) for EventWork var 16794 (0x334) without relying on r7
        hook_code += b"\x34\x20" + (b"\x01\x21" if blind_trainers_enabled else b"\x00\x21")
        hook_code += make_bl(hook_ram + 0x0E, helper_addr)
        hook_code += b"\x00\x28\x00\xd0\x05\xe0"
        # call_vanilla (0x18): restore r0, r1, r2 and tail-return
        hook_code += b"\x00\x98\x01\x99\x02\x9a"
        hook_code += make_bl(hook_ram + 0x1E, vanilla_func)
        hook_code += b"\x0e\xbd"
        # return_zero (0x24): trainer is blind
        hook_code += b"\x00\x20\x0e\xbd"
        hook_code += b"\xc0\x46" * ((48 - len(hook_code)) // 2)
        assert len(hook_code) == 48

        for sight_call_off in (0x26744, 0x2678A, 0x267BE):
            ov36_data[sight_call_off : sight_call_off + 4] = make_bl(ov36.ramAddress + sight_call_off, hook_ram)
        ov36_data[hook_off : hook_off + len(hook_code)] = hook_code
        modified_ov36 = True

    if len(ov36_data) >= 0x2245E:
        if ov36_data[0x2245A : 0x2245E] == b"\xa0\x42\x02\xd9":
            ov36_data[0x2245A : 0x2245E] = make_bl(ov36.ramAddress + 0x2245A, fish_bite_addr)
            modified_ov36 = True

    grid_pat = b"\x31\x42\x08\xD0\x6A\x68\x02\x21\x11\x42\x04\xD0"
    grid_pos = ov36_data.find(grid_pat)
    if grid_pos != -1:
        ov36_data[grid_pos + 6 : grid_pos + 12] = make_bl(ov36.ramAddress + grid_pos + 6, autorun_grid_addr) + b"\xc0\x46"
        modified_ov36 = True

    rail_pat = b"\x02\x20\x18\x42\x01\xD0"
    rail_pos = ov36_data.find(rail_pat)
    if rail_pos != -1:
        ov36_data[rail_pos : rail_pos + 6] = make_bl(ov36.ramAddress + rail_pos, autorun_rail_addr) + b"\xc0\x46"
        modified_ov36 = True

    # Turbo A debouncer for cutscene starts
    fep_pat = b"\x70\xb5\x0e\x1c\x14\x1c\x00\x21\x40\x22\x05\x1c"
    fep_search = 0
    while True:
        fep_pos = ov36_data.find(fep_pat, fep_search)
        if fep_pos == -1 or fep_pos + 0x3C > len(ov36_data):
            break
        if ov36_data[fep_pos + 0x34 : fep_pos + 0x36] == b"\xa8\x62":
            ov36_data[fep_pos + 0x30 : fep_pos + 0x34] = make_bl(
                ov36.ramAddress + fep_pos + 0x30, raw_pressed_addr
            )
            modified_ov36 = True
            break
        fep_search = fep_pos + 2

    # Skip HM field move cutscenes
    is_fast_hm = True
    surf_pat = b"\x06\x28\x02\xD0\x02\xB0\x0A\x48\xF8\xBD"
    surf_pos = ov36_data.find(surf_pat)
    if surf_pos != -1:
        ov36_data[surf_pos + 2 : surf_pos + 4] = b"\xC0\x46"
        modified_ov36 = True

    # Dynamic Perma Repel (var 16814, work_sub_off=0x5C): disables all step wild encounters regardless of level
    if len(ov36_data) >= 0x03516 and ov36_data[0x03508 : 0x03512] == b"\x03\xd0\x00\x21\x1e\xf0\x20\xfe\x10\xbd":
        repel_hook_addr = dwc_base + 0x820
        repel_code = bytearray()
        repel_code += b"\x07\xb5"
        repel_code += b"\x5c\x20" + (b"\x01\x21" if perma_repel_enabled else b"\x00\x21")
        repel_code += make_bl(repel_hook_addr + 0x06, helper_addr)
        repel_code += b"\x00\x28\x01\xd0"
        repel_code += b"\x00\x20\x0e\xbd"
        repel_code += b"\x03\xbc"
        repel_code += make_bl(repel_hook_addr + 0x14, ov36.ramAddress + 0x22150)
        repel_code += b"\x04\xbd\xc0\x46"
        assert len(repel_code) == 0x1C
        arm9[dwc_off + 0x820 : dwc_off + 0x820 + len(repel_code)] = repel_code
        ov36_data[0x0350C : 0x03510] = make_bl(ov36.ramAddress + 0x0350C, repel_hook_addr)
        modified_ov36 = True

    # Dynamic O(1) Shiny Rate Modifier (var 16790, offset 0x32C = 0xCB << 2) at dwc_base + 0x8E0
    default_shiny_rate = max(1, min(8192, int(options.get("shiny_rate", 1))))
    fn_rand_mt = 0x02005748
    fn_is_shiny = 0x0201CDD8 + delta

    def _b_rel(buf: bytearray, cond: int, tgt: int) -> bytes:
        imm = ((tgt - (len(buf) + 4)) // 2) & 0xFF
        return bytes([imm, cond])

    def _ldr_lit(buf: bytearray, reg: int, lit_off: int) -> bytes:
        pc_aligned = (len(buf) + 4) & ~3
        imm8 = (lit_off - pc_aligned) // 4
        assert 0 <= imm8 <= 255
        return bytes([imm8, 0x48 | reg])

    # ApplyShinyRate(r0=tid, r1=pid) -> r0=pid at dwc_base + 0x8E0 (0x64 bytes)
    asr_addr = dwc_base + 0x8E0
    asr_code = bytearray()
    asr_use_def = 0x22
    asr_check = 0x24
    asr_force = 0x38
    asr_ret_orig = 0x5A
    asr_lit_def = 0x60

    asr_code += b"\x70\xb5\x04\x1c\x0d\x1c"
    asr_code += make_bl(asr_addr + len(asr_code), 0x020072FC)
    asr_code += b"\x00\x28"; asr_code += _b_rel(asr_code, 0xD0, asr_use_def)
    asr_code += b"\x2d\x21"
    asr_code += make_bl(asr_addr + len(asr_code), 0x02017A5C)
    asr_code += b"\x00\x28"; asr_code += _b_rel(asr_code, 0xD0, asr_use_def)
    asr_code += b"\xcb\x21\x89\x00\x46\x5a"
    asr_code += b"\x00\x2e"; asr_code += _b_rel(asr_code, 0xD1, asr_check)
    assert len(asr_code) == asr_use_def
    asr_code += _ldr_lit(asr_code, 6, asr_lit_def)
    assert len(asr_code) == asr_check
    asr_code += b"\x01\x2e"; asr_code += _b_rel(asr_code, 0xD9, asr_ret_orig)
    asr_code += b"\x01\x20\x40\x03"
    asr_code += b"\x86\x42"; asr_code += _b_rel(asr_code, 0xD2, asr_force)
    asr_code += make_bl(asr_addr + len(asr_code), fn_rand_mt)
    asr_code += b"\xb0\x42"; asr_code += _b_rel(asr_code, 0xD2, asr_ret_orig)
    assert len(asr_code) == asr_force
    # O(1) force shiny preserving pid_lo (gender) and orig_pid_hi & 7 (ability slot)
    asr_code += (
        b"\x20\x0c"
        b"\x60\x40"
        b"\x68\x40"
        b"\x00\x04"
        b"\xc0\x0c"
        b"\xc0\x04"
        b"\x29\x0c"
        b"\x49\x07"
        b"\x49\x0f"
        b"\x09\x04"
        b"\x08\x43"
        b"\x29\x04"
        b"\x09\x0c"
        b"\x08\x43"
        b"\x70\xbd"
        b"\xc0\x46"
    )
    assert len(asr_code) == asr_ret_orig - 2
    asr_code += b"\xc0\x46"
    assert len(asr_code) == asr_ret_orig
    asr_code += b"\x28\x1c\x70\xbd\xc0\x46"
    assert len(asr_code) == asr_lit_def
    asr_code += default_shiny_rate.to_bytes(4, "little")
    assert len(asr_code) == 0x64
    arm9[dwc_off + 0x8E0 : dwc_off + 0x8E0 + len(asr_code)] = asr_code

    # WildShinyPidHook at dwc_base + 0x944 (0x14 bytes), hooking ov36 + 0x21804 (wild/static/legendary PID roll)
    wild_pid_site_off = 0x21804
    wild_pid_orig = ov36.ramAddress + 0x21F08
    if len(ov36_data) >= 0x21810 and ov36_data[wild_pid_site_off : wild_pid_site_off + 4] == make_bl(ov36.ramAddress + wild_pid_site_off, wild_pid_orig):
        wsh_addr = dwc_base + 0x944
        wsh_code = bytearray()
        wsh_code += b"\x00\xb5"
        wsh_code += make_bl(wsh_addr + len(wsh_code), wild_pid_orig)
        wsh_code += b"\x01\x1c\x28\x6a"
        wsh_code += make_bl(wsh_addr + len(wsh_code), asr_addr)
        wsh_code += b"\x00\xbd\xc0\x46"
        assert len(wsh_code) == 0x12
        wsh_code += b"\xc0\x46"
        assert len(wsh_code) == 0x14
        arm9[dwc_off + 0x944 : dwc_off + 0x944 + len(wsh_code)] = wsh_code
        ov36_data[wild_pid_site_off : wild_pid_site_off + 4] = make_bl(ov36.ramAddress + wild_pid_site_off, wsh_addr)
        modified_ov36 = True

    # GiftShinyPidHook at dwc_base + 0x958 (0x38 bytes), hooking PokePara_Init PID roll (0x0201C53C + delta)
    starter_pids_ram = dwc_base + 0xA60      # 3 x u32 pre-rolled PIDs
    starter_mask_ram = dwc_base + 0xA6C      # u32 bitmask of shiny starters (bits 0..2)
    pending_pid_ram = dwc_base + 0xA70       # u32 chosen starter PID to consume in GivePokemon

    gift_pid_ram = 0x0201C53C + delta
    gift_pid_off = gift_pid_ram - arm9_base
    if arm9[gift_pid_off : gift_pid_off + 4] == make_bl(gift_pid_ram, fn_rand_mt):
        gsh_addr = dwc_base + 0x958
        gsh_code = bytearray()
        gsh_fallback_off = 0x26
        gsh_lit_pending = 0x30
        gsh_code += b"\x00\xb5"
        gsh_code += b"\x00\x2c"; gsh_code += _b_rel(gsh_code, 0xD1, gsh_fallback_off)
        gsh_code += _ldr_lit(gsh_code, 2, gsh_lit_pending)
        gsh_code += b"\x10\x68\x00\x28\x02\xd0"
        gsh_code += b"\x00\x21\x11\x60\x00\xbd"
        assert len(gsh_code) == 0x14
        gsh_code += b"\x00\x20"
        gsh_code += make_bl(gsh_addr + len(gsh_code), fn_rand_mt)
        gsh_code += b"\x01\x1c\x28\x1c"
        gsh_code += make_bl(gsh_addr + len(gsh_code), asr_addr)
        gsh_code += b"\x00\xbd\xc0\x46"
        assert len(gsh_code) == gsh_fallback_off
        gsh_code += b"\x00\x20"
        gsh_code += make_bl(gsh_addr + len(gsh_code), fn_rand_mt)
        gsh_code += b"\x00\xbd\xc0\x46"
        assert len(gsh_code) == gsh_lit_pending
        gsh_code += pending_pid_ram.to_bytes(4, "little")
        assert len(gsh_code) == 0x34
        arm9[dwc_off + 0x958 : dwc_off + 0x958 + len(gsh_code)] = gsh_code
        arm9[gift_pid_off : gift_pid_off + 4] = make_bl(gift_pid_ram, gsh_addr)

        # Hook ov316 (starter selection) to pre-roll 3 PIDs in O(1), display shiny palettes, and store chosen PID
        if 316 in ov_table:
            ov316 = ov_table[316]
            ov316_data = bytearray(ov316.data)
            fn_init_orig = 0x0203D554 + delta
            fn_free_orig = 0x0203AB10 + delta
            fn_pltt_orig = 0x02033E34 + delta
            if (
                len(ov316_data) >= 0x2C50
                and ov316_data[0x00B2 : 0x00B6] == make_bl(ov316.ramAddress + 0x00B2, fn_init_orig)
                and ov316_data[0x012E : 0x0132] == make_bl(ov316.ramAddress + 0x012E, fn_free_orig)
                and ov316_data[0x0712 : 0x0716] == make_bl(ov316.ramAddress + 0x0712, fn_pltt_orig)
            ):
                # StarterPreRollHook at dwc_base + 0x98C (0x80 bytes, pure O(1) per starter)
                pr_addr = dwc_base + 0x98C
                pr_code = bytearray()
                pr_ret_off = 0x6E
                pr_lit_pids = 0x74
                pr_lit_tbl = 0x78
                pr_lit_mask = 0x7C

                pr_code += b"\xf0\xb5\x81\xb0"
                pr_code += make_bl(pr_addr + len(pr_code), fn_init_orig)
                pr_code += b"\x07\x1c"
                pr_code += make_bl(pr_addr + len(pr_code), 0x020072FC)
                pr_code += b"\x00\x28"; pr_code += _b_rel(pr_code, 0xD0, pr_ret_off)
                pr_code += make_bl(pr_addr + len(pr_code), 0x02008DDC)
                pr_code += b"\x00\x28"; pr_code += _b_rel(pr_code, 0xD0, pr_ret_off)
                pr_code += b"\x40\x69\x00\x90"
                pr_code += b"\x00\x26\x00\x25"
                outer_off = len(pr_code)
                pr_code += b"\x00\x20"
                pr_code += make_bl(pr_addr + len(pr_code), fn_rand_mt)
                pr_code += b"\x01\x1c\x00\x98"
                pr_code += make_bl(pr_addr + len(pr_code), asr_addr)
                pr_code += b"\x04\x1c\x01\x1c\x00\x98"
                pr_code += make_bl(pr_addr + len(pr_code), fn_is_shiny)
                pr_code += _ldr_lit(pr_code, 2, pr_lit_pids)
                pr_code += b"\xb3\x00\xd4\x50"
                pr_code += b"\x01\x22\xb2\x40\x00\x28\x00\xd0\x15\x43"
                pr_code += _ldr_lit(pr_code, 2, pr_lit_tbl)
                pr_code += b"\x05\x23\x73\x43\xd2\x18"
                pr_code += b"\x73\x00\x00\x28\x00\xd0\x2a\x33"
                pr_code += b"\x53\x70\x01\x33\x13\x71"
                pr_code += b"\x01\x36\x03\x2e"; pr_code += _b_rel(pr_code, 0xD3, outer_off)
                pr_code += _ldr_lit(pr_code, 2, pr_lit_mask)
                pr_code += b"\x15\x60\x00\x20\x50\x60"
                assert len(pr_code) == pr_ret_off
                pr_code += b"\x38\x1c\x01\xb0\xf0\xbd"
                assert len(pr_code) == pr_lit_pids
                pr_code += starter_pids_ram.to_bytes(4, "little")
                pr_code += (ov316.ramAddress + 0x2C40).to_bytes(4, "little")
                pr_code += starter_mask_ram.to_bytes(4, "little")
                assert len(pr_code) == 0x80
                arm9[dwc_off + 0x98C : dwc_off + 0x98C + len(pr_code)] = pr_code

                # StarterSpritePlttHook at dwc_base + 0xA18 (0x20 bytes)
                sp_addr = dwc_base + 0xA18
                sp_code = bytearray()
                sp_code += b"\x05\x4a"
                sp_code += b"\x12\x68"
                sp_code += b"\xf2\x40"
                sp_code += b"\xd2\x07\xd2\x0f"
                sp_code += b"\x00\x92\x00\x22"
                sp_code += b"\x03\x4b\x9c\x46\x00\x23\x60\x47\xc0\x46"
                assert len(sp_code) == 0x18
                sp_code += starter_mask_ram.to_bytes(4, "little")
                sp_code += (fn_pltt_orig | 1).to_bytes(4, "little")
                assert len(sp_code) == 0x20
                arm9[dwc_off + 0xA18 : dwc_off + 0xA18 + len(sp_code)] = sp_code

                # StarterConfirmHook at dwc_base + 0xA38 (0x20 bytes)
                cf_addr = dwc_base + 0xA38
                cf_code = bytearray()
                cf_code += b"\x07\xb5"
                cf_code += b"\x02\x29\x03\xd8"
                cf_code += b"\x05\x4a\x89\x00\x51\x58\x11\x61"
                cf_code += b"\x00\x98\x01\x99\x02\x9a"
                cf_code += make_bl(cf_addr + len(cf_code), fn_free_orig)
                cf_code += b"\x0e\xbd\xc0\x46"
                assert len(cf_code) == 0x1C
                cf_code += starter_pids_ram.to_bytes(4, "little")
                assert len(cf_code) == 0x20
                arm9[dwc_off + 0xA38 : dwc_off + 0xA38 + len(cf_code)] = cf_code
                arm9[dwc_off + 0xA60 : dwc_off + 0xA74] = b"\x00" * 0x14

                ov316_data[0x00B2 : 0x00B6] = make_bl(ov316.ramAddress + 0x00B2, pr_addr)
                ov316_data[0x012E : 0x0132] = make_bl(ov316.ramAddress + 0x012E, cf_addr)
                ov316_data[0x0712 : 0x0716] = make_bl(ov316.ramAddress + 0x0712, sp_addr)
                ov316.data = bytes(ov316_data)
                dirty_ovs.add(316)

        # GiftRndExHook at dwc_base + 0xA80 (0x28 bytes), hooking PokePara_CalcPersonalRndEx return (0x0201D7AC)
        rndex_ret_ram = 0x0201D7B8 + delta
        rndex_ret_off = rndex_ret_ram - arm9_base
        if arm9[rndex_ret_off : rndex_ret_off + 4] == b"\x20\x1c\xf8\xbd":
            gre_addr = dwc_base + 0xA80
            gre_code = bytearray()
            gre_check_rare = 0x0E
            gre_ret_r4 = 0x1E
            gre_lit_pending = 0x24
            gre_code += _ldr_lit(gre_code, 2, gre_lit_pending)
            gre_code += b"\x10\x68\x00\x28"; gre_code += _b_rel(gre_code, 0xD0, gre_check_rare)
            gre_code += b"\x00\x21\x11\x60\xf8\xbd"
            assert len(gre_code) == gre_check_rare
            gre_code += b"\x07\x98\x02\x28"; gre_code += _b_rel(gre_code, 0xD1, gre_ret_r4)
            gre_code += b"\x30\x1c\x21\x1c"
            gre_code += make_bl(gre_addr + len(gre_code), asr_addr)
            gre_code += b"\xf8\xbd"
            assert len(gre_code) == gre_ret_r4
            gre_code += b"\x20\x1c\xf8\xbd\xc0\x46"
            assert len(gre_code) == gre_lit_pending
            gre_code += pending_pid_ram.to_bytes(4, "little")
            assert len(gre_code) == 0x28
            arm9[dwc_off + 0xA80 : dwc_off + 0xA80 + len(gre_code)] = gre_code
            arm9[rndex_ret_off : rndex_ret_off + 4] = make_bl(rndex_ret_ram, gre_addr)

    # Live In-Game QoL Bitmask Suite (var 16787 @ EventWork+0x326, var 16779 @ EventWork+0x316)
    # Placed in ARM9 DWC dead code starting at dwc_base + 0xAC0
    default_qol_bits = 0
    if bool(options.get("instant_text", True)):
        default_qol_bits |= (1 << 0)
    if bool(options.get("remove_surf_bike_music", True)):
        default_qol_bits |= (1 << 1)
    if bool(options.get("tmhm_fully_compatible", False)):
        default_qol_bits |= (1 << 2)
    if bool(options.get("max_friendship", True)):
        default_qol_bits |= (1 << 3)
    if bool(options.get("fast_eggs", options.get("fast_hatch", True))):
        default_qol_bits |= (1 << 4)
    if bool(options.get("low_hp_music", True)):
        default_qol_bits |= (1 << 5)
    if bool(options.get("gym_final_mon_music", True)):
        default_qol_bits |= (1 << 6)
    if bool(options.get("skip_nicknames", False)):
        default_qol_bits |= (1 << 7)
    if bool(options.get("skip_dex_registration", False)):
        default_qol_bits |= (1 << 8)
    if bool(options.get("fast_hp_bars", False)):
        default_qol_bits |= (1 << 9)
    if bool(options.get("more_uncaught_encounters", False)):
        default_qol_bits |= (1 << 10)
    if bool(options.get("catch_exp", False)):
        default_qol_bits |= (1 << 11)
    if bool(options.get("short_fanfares", False)):
        default_qol_bits |= (1 << 12)
    raw_rand_music = options.get("randomise_music", 0)
    if isinstance(raw_rand_music, str):
        rand_music_mode = {"off": 0, "0": 0, "by_category": 1, "1": 1, "all": 2, "2": 2, "silent": 3, "3": 3}.get(raw_rand_music.strip().lower(), 0)
    else:
        rand_music_mode = max(0, min(3, int(raw_rand_music)))
    if bool(options.get("fast_level_up", False)):
        default_qol_bits |= (1 << 14)

    raw_exp_all = options.get("exp_all", 0)
    if isinstance(raw_exp_all, str):
        _ea_s = raw_exp_all.strip().lower().rstrip("%")
        _ea_aliases = {"off": 0, "false": 0, "none": 0, "half": 50, "full": 100, "on": 100, "true": 100}
        default_exp_all_pct = _ea_aliases[_ea_s] if _ea_s in _ea_aliases else (max(0, min(100, int(_ea_s))) if _ea_s.isdigit() else 0)
    else:
        default_exp_all_pct = max(0, min(100, int(raw_exp_all)))
    default_exp_all_stored = default_exp_all_pct + 1  # var 16779 stores pct+1 (1=0% off .. 101=100%, 0=uninitialized)

    def _emit_thumb(buf: bytearray, hw: int) -> None:
        buf += hw.to_bytes(2, "little")

    def _ldr_lit_qol(buf: bytearray, reg: int, lit_off: int) -> bytes:
        cur = len(buf)
        pc_aligned = (cur + 4) & ~3
        imm8 = (lit_off - pc_aligned) >> 2
        assert 0 <= imm8 <= 255 and (lit_off & 3) == 0, f"bad lit {lit_off} from {cur}"
        return (0x4800 | (reg << 8) | imm8).to_bytes(2, "little")

    def _b_cond_qol(buf: bytearray, cond_hi: int, target_off: int) -> bytes:
        delta_hw = (target_off - (len(buf) + 4)) >> 1
        assert -128 <= delta_hw <= 127, f"b_cond out of range: {delta_hw}"
        return ((cond_hi << 8) | (delta_hw & 0xFF)).to_bytes(2, "little")

    def _b_uncond_qol(buf: bytearray, target_off: int) -> bytes:
        delta_hw = (target_off - (len(buf) + 4)) >> 1
        assert -1024 <= delta_hw <= 1023, f"b_uncond out of range: {delta_hw}"
        return (0xE000 | (delta_hw & 0x7FF)).to_bytes(2, "little")

    qol_cursor = 0xAC0

    def _place_arm9_hook(code: bytearray) -> int:
        nonlocal qol_cursor
        while len(code) & 3:
            code += b"\xc0\x46"
        addr = dwc_base + qol_cursor
        arm9[dwc_off + qol_cursor : dwc_off + qol_cursor + len(code)] = code
        qol_cursor += len(code)
        return addr

    # IsQoLBitEnabled(r0=bit_idx) -> r0 (0/1) at dwc_base + 0xAC0 (0x30 bytes)
    qol_bit_addr = dwc_base + qol_cursor
    qb = bytearray()
    qb_use_def = 0x22
    qb_test = 0x24
    qb_lit = 0x2C
    qb += b"\x10\xb5\x04\x1c"
    qb += make_bl(qol_bit_addr + len(qb), 0x020072FC)
    qb += b"\x00\x28"; qb += _b_cond_qol(qb, 0xD0, qb_use_def)
    qb += b"\x2d\x21"
    qb += make_bl(qol_bit_addr + len(qb), 0x02017A5C)
    qb += b"\x00\x28"; qb += _b_cond_qol(qb, 0xD0, qb_use_def)
    qb += b"\x32\x21\x09\x01\x06\x31\x40\x5a"
    qb += b"\xc1\x0b"; qb += _b_cond_qol(qb, 0xD1, qb_test)
    assert len(qb) == qb_use_def
    qb += _ldr_lit_qol(qb, 0, qb_lit)
    assert len(qb) == qb_test
    qb += b"\xe0\x40\x01\x21\x08\x40\x10\xbd"
    assert len(qb) == qb_lit
    qb += default_qol_bits.to_bytes(4, "little")
    assert _place_arm9_hook(qb) == qol_bit_addr

    # InstantTextHook1 (0x02022554 + delta: adds r0,r5,#0; adds r0,#0x22)
    it1_site_ram = 0x02022554 + delta
    it1_site_off = it1_site_ram - arm9_base
    if arm9[it1_site_off : it1_site_off + 4] == b"\x28\x1c\x22\x30":
        it1_addr = dwc_base + qol_cursor
        c = bytearray()
        c += b"\x00\xb5\x00\x20"
        c += make_bl(it1_addr + len(c), qol_bit_addr)
        c += b"\x00\x28\x00\xd0\xff\x24"
        c += b"\x28\x1c\x22\x30\x00\xbd"
        _place_arm9_hook(c)
        arm9[it1_site_off : it1_site_off + 4] = make_bl(it1_site_ram, it1_addr)

    # InstantTextHook2 (0x0202261E + delta: bl 0x02048244 + delta, right after strb r0,[r5,#0x1e])
    # Hooking the 4-byte BL at 0x0202261E avoids overwriting the branch target at 0x0202261C (end-of-string loop)
    it2_site_ram = 0x0202261E + delta
    it2_site_off = it2_site_ram - arm9_base
    it2_orig_target = 0x02048244 + delta
    if arm9[it2_site_off - 4 : it2_site_off] == b"\xa8\x77\xa8\x68":
        it2_addr = dwc_base + qol_cursor
        c = bytearray()
        c += b"\x01\xb5\x00\x20"
        c += make_bl(it2_addr + len(c), qol_bit_addr)
        c += b"\x00\x28\x01\xd0\x00\x20\xa8\x77"
        c += b"\x01\xbc"
        c += make_bl(it2_addr + len(c), it2_orig_target)
        c += b"\x00\xbd"
        _place_arm9_hook(c)
        arm9[it2_site_off : it2_site_off + 4] = make_bl(it2_site_ram, it2_addr)

    # RideBgmHook (0x020189C4 + delta: lsls r0,r0,#0x11; lsrs r0,r0,#0x1f)
    rb_site_ram = 0x020189C4 + delta
    rb_site_off = rb_site_ram - arm9_base
    if arm9[rb_site_off : rb_site_off + 4] == b"\x40\x04\xc0\x0f":
        rb_addr = dwc_base + qol_cursor
        c = bytearray()
        c += b"\x10\xb5\x44\x04\xe4\x0f"
        c += b"\x00\x2c\x05\xd0\x01\x20"
        c += make_bl(rb_addr + len(c), qol_bit_addr)
        c += b"\x00\x28\x00\xd0\x00\x24"
        c += b"\x20\x1c\x10\xbd"
        _place_arm9_hook(c)
        arm9[rb_site_off : rb_site_off + 4] = make_bl(rb_site_ram, rb_addr)

    # PersonalParamHook (0x020202AC + delta: Personal_GetParam leaf function)
    # Handles fast_eggs (param 0x15, bit 4), max_friendship (param 0x16, bit 3), tmhm_fully_compatible (0x25, bit 2)
    pp_site_ram = 0x020202AC + delta
    pp_site_off = pp_site_ram - arm9_base
    if arm9[pp_site_off : pp_site_off + 8] == b"\x2f\x29\x00\xd9\xad\xe0\x49\x18":
        pp_addr = dwc_base + qol_cursor
        pp_cont_ram = (0x020202B4 + delta) | 1
        c = bytearray()
        # Layout:
        pp_chk_16 = 0x0A
        pp_chk_tm = 0x14
        pp_fallback = 0x26
        pp_ret0 = 0x32
        pp_check_qol = 0x36
        pp_restore = 0x48
        pp_lit_cont = 0x54
        c += b"\x15\x29"; c += _b_cond_qol(c, 0xD1, pp_chk_16)
        c += b"\x04\x22\x01\x23"; c += _b_uncond_qol(c, pp_check_qol)
        assert len(c) == pp_chk_16
        c += b"\x16\x29"; c += _b_cond_qol(c, 0xD1, pp_chk_tm)
        c += b"\x03\x22\xff\x23"; c += _b_uncond_qol(c, pp_check_qol)
        assert len(c) == pp_chk_tm
        c += b"\x27\x29"; c += _b_cond_qol(c, 0xD3, pp_fallback)
        c += b"\x2a\x29"; c += _b_cond_qol(c, 0xD8, pp_fallback)
        c += b"\x02\x22\x00\x23\xdb\x43"
        c += _b_uncond_qol(c, pp_check_qol)
        c += b"\xc0\x46"
        assert len(c) == pp_fallback
        c += b"\x2f\x29"; c += _b_cond_qol(c, 0xD8, pp_ret0)
        c += b"\x49\x18"
        c += _ldr_lit_qol(c, 3, pp_lit_cont)
        c += b"\x18\x47\xc0\x46"
        assert len(c) == pp_ret0
        c += b"\x00\x20\x70\x47"
        assert len(c) == pp_check_qol
        c += b"\x0b\xb5\x10\x1c"
        c += make_bl(pp_addr + len(c), qol_bit_addr)
        c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, pp_restore)
        c += b"\x02\x98\x03\xb0\x00\xbd"
        assert len(c) == pp_restore
        c += b"\x0b\xbc\x04\xbc\x96\x46"
        c += b"\x49\x18"
        c += _ldr_lit_qol(c, 3, pp_lit_cont)
        c += b"\x18\x47"
        assert len(c) == pp_lit_cont
        c += pp_cont_ram.to_bytes(4, "little")
        _place_arm9_hook(c)
        # Patch 0x020202AC + delta (4-byte aligned): ldr r3,[pc,#0]; bx r3; .word (pp_addr|1)
        arm9[pp_site_off : pp_site_off + 8] = b"\x00\x4b\x18\x47" + (pp_addr | 1).to_bytes(4, "little")

    # LowHpMusicHook (ov168 + 0x13F02: bl GaugeColor(cur_hp, max_hp); cmp r0, #2; bne ...)
    # Hook before PMSND_FadeOutBGM(8) so disabling keeps original battle music playing (no silence)
    if 168 in ov_table:
        ov168 = ov_table[168]
        ov168_data = bytearray(ov168.data)
        mod_ov168 = False

        # LowHpMusicHook
        lh_off = 0x13F02
        if ov168_data[lh_off + 4 : lh_off + 8] == b"\x02\x28\x00\xd1":
            lh_orig = 0x0203373C + (0x2C if is_white2 else 0)
            lh_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x03\xb5\x05\x20"              # push {r0, r1, lr}; movs r0, #5
            c += make_bl(lh_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x03\xd0"              # cmp r0, #0; beq +6 (disabled)
            c += b"\x03\xbc"                      # pop {r0, r1}
            c += make_bl(lh_addr + len(c), lh_orig)
            c += b"\x00\xbd"                      # pop {pc}
            c += b"\x02\xb0\x00\x20\x00\xbd"      # disabled: add sp, #8; movs r0, #0; pop {pc}
            _place_arm9_hook(c)
            ov168_data[lh_off : lh_off + 4] = make_bl(ov168.ramAddress + lh_off, lh_addr)
            mod_ov168 = True

        # FastHpBarsHook
        fb_off = 0x13326
        if ov168_data[fb_off : fb_off + 4] == b"\x07\x9e\x93\x42":
            fb_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x0f\xb5\x0c\x9e\x09\x20"
            c += make_bl(fb_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x00\xd0\x00\x26"
            c += b"\x0f\xbc\x93\x42\x00\xbd"
            _place_arm9_hook(c)
            ov168_data[fb_off : fb_off + 4] = make_bl(ov168.ramAddress + fb_off, fb_addr)
            mod_ov168 = True

        if mod_ov168:
            ov168.data = bytes(ov168_data)
            dirty_ovs.add(168)

    # GymFinalMusicHook (ov167 + 0x1A0FE: bl IsGymLeaderFinalMon(r0); cmp r0, #0; beq skip_to_state2)
    # Hook before PMSND_FadeOutBGM(8) so disabling keeps Gym Leader BGM playing (no silence)
    if 167 in ov_table:
        ov167 = ov_table[167]
        ov167_data = bytearray(ov167.data)
        mod_ov167 = False

        # GymFinalMusicHook
        gf_off = 0x1A0FE
        if ov167_data[gf_off + 4 : gf_off + 8] == b"\x00\x28\x10\xd0":
            gf_orig = ov167.ramAddress + 0x23EA0
            gf_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x01\xb5\x06\x20"              # push {r0, lr}; movs r0, #6
            c += make_bl(gf_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x03\xd0"              # cmp r0, #0; beq +6 (disabled)
            c += b"\x01\xbc"                      # pop {r0}
            c += make_bl(gf_addr + len(c), gf_orig)
            c += b"\x00\xbd"                      # pop {pc}
            c += b"\x01\xb0\x00\x20\x00\xbd"      # disabled: add sp, #4; movs r0, #0; pop {pc}
            _place_arm9_hook(c)
            ov167_data[gf_off : gf_off + 4] = make_bl(ov167.ramAddress + gf_off, gf_addr)
            mod_ov167 = True

        # SkipDexBattleHook (ov167 + 0x15D96: bl ov167+0x26B0)
        sdb_off = 0x15D96
        if ov167_data[sdb_off + 4 : sdb_off + 8] == b"\x00\x28\x01\xd1":
            sdb_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x03\xb5\x08\x20"
            c += make_bl(sdb_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x02\xd0"
            c += b"\x02\xb0\x01\x20\x00\xbd"
            c += b"\x03\xbc"
            c += make_bl(sdb_addr + len(c), ov167.ramAddress + 0x26B0)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            ov167_data[sdb_off : sdb_off + 4] = make_bl(ov167.ramAddress + sdb_off, sdb_addr)
            mod_ov167 = True

        # ExpAllHook (ov167 + 0x156EC: ldr r0,[sp,#0x24]; movs r6,#0)
        # Reads var 16779 (EventWork+0x316): 0=YAML default, 1..101 = percentage+1 (0%..100%)
        ea_off = 0x156EC
        if ov167_data[ea_off : ea_off + 4] == b"\x09\x98\x00\x26":
            ea_addr = dwc_base + qol_cursor
            btl_party_get_mon = ov167.ramAddress + 0x03C34
            btl_poke_get_param = ov167.ramAddress + 0x218F4
            mul_dec_u32 = dwc_base + 0x4F0                    # MulDecU32(r0=base, r1=int_part, r2=frac_milli)
            c = bytearray()
            ea_use_def = 0x20
            ea_have_val = 0x22
            ea_find_loop = 0x34
            ea_find_next = 0x42
            ea_apply_loop = 0x62
            ea_apply_next = 0x84
            ea_done = 0x8C
            c += b"\x90\xb5"
            c += make_bl(ea_addr + len(c), 0x020072FC)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, ea_use_def)
            c += b"\x2d\x21"
            c += make_bl(ea_addr + len(c), 0x02017A5C)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, ea_use_def)
            c += b"\x31\x21\x09\x01\x06\x31\x40\x5a"
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD1, ea_have_val)
            assert len(c) == ea_use_def
            c += bytes([default_exp_all_stored, 0x20])
            assert len(c) == ea_have_val
            c += b"\x01\x38\x00\x28"; c += _b_cond_qol(c, 0xD0, ea_done)
            c += b"\x04\x1c"
            c += b"\x0c\x9a\x00\x2a"; c += _b_cond_qol(c, 0xD0, ea_done)
            c += b"\x00\x27\x00\x26"
            assert len(c) == ea_find_loop
            c += b"\x0c\x20\x70\x43\x28\x58"
            c += b"\xb8\x42"; c += _b_cond_qol(c, 0xD9, ea_find_next)
            c += b"\x07\x1c\xc0\x46"
            assert len(c) == ea_find_next
            c += b"\x76\x1c\x96\x42"; c += _b_cond_qol(c, 0xD3, ea_find_loop)
            c += b"\x00\x2f"; c += _b_cond_qol(c, 0xD0, ea_done)
            # share_exp = MulDecU32(max_exp, 0, pct * 10) = (max_exp * pct) // 100
            c += b"\x38\x1c\x00\x21\x0a\x22\x62\x43"
            c += make_bl(ea_addr + len(c), mul_dec_u32)
            c += b"\x07\x1c\x00\x2f\x00\xd1\x01\x27"
            c += b"\x00\x26"
            assert len(c) == ea_apply_loop
            c += b"\x0c\x20\x70\x43\x28\x58"
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD1, ea_apply_next)
            c += b"\x04\x98\x31\x1c"
            c += make_bl(ea_addr + len(c), btl_party_get_mon)
            c += b"\x0d\x21"
            c += make_bl(ea_addr + len(c), btl_poke_get_param)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, ea_apply_next)
            c += b"\x0c\x20\x70\x43\x2f\x50"
            assert len(c) == ea_apply_next
            c += b"\x0c\x9a\x76\x1c\x96\x42"; c += _b_cond_qol(c, 0xD3, ea_apply_loop)
            assert len(c) == ea_done
            c += b"\x0c\x98\x00\x26\x90\xbd"
            _place_arm9_hook(c)
            ov167_data[ea_off : ea_off + 4] = make_bl(ov167.ramAddress + ea_off, ea_addr)
            mod_ov167 = True

        # CatchExpHook (ov167 + 0x15A90: bl TryCapture(r5, attacker_btl_poke, ball_id))
        ce_off = 0x15A90
        if ov167_data[ce_off + 4 : ce_off + 8] == b"\x00\x28\x04\xd0":
            ce_addr = dwc_base + qol_cursor
            c = bytearray()
            ce_ret = 0x4A
            ce_lit_pos = 0x50
            ce_lit_buf = 0x54
            c += b"\x70\xb5\x05\x1c"
            c += make_bl(ce_addr + len(c), ov167.ramAddress + 0x15CFC)
            c += b"\x06\x1c\x00\x28"; c += _b_cond_qol(c, 0xD0, ce_ret)
            c += b"\x68\x69\x06\x28"; c += _b_cond_qol(c, 0xD1, ce_ret)
            c += b"\x0b\x20"
            c += make_bl(ce_addr + len(c), qol_bit_addr)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, ce_ret)
            c += _ldr_lit_qol(c, 0, ce_lit_pos)
            c += b"\x29\x5c\xa8\x68"
            c += make_bl(ce_addr + len(c), ov167.ramAddress + 0x038C0)
            c += b"\x04\x1c\x00\x2c"; c += _b_cond_qol(c, 0xD0, ce_ret)
            c += b"\x68\x68"
            c += make_bl(ce_addr + len(c), ov167.ramAddress + 0x02FA0)
            c += b"\x01\x1c\xa8\x68"
            c += make_bl(ce_addr + len(c), ov167.ramAddress + 0x03B08)
            c += b"\x01\x1c\x28\x1c\x22\x1c"
            c += _ldr_lit_qol(c, 3, ce_lit_buf)
            c += b"\xeb\x18"
            c += make_bl(ce_addr + len(c), ov167.ramAddress + 0x1554C)
            assert len(c) == ce_ret
            c += b"\x30\x1c\x70\xbd\xc0\x46"
            assert len(c) == ce_lit_pos
            c += (0x00000784).to_bytes(4, "little")
            assert len(c) == ce_lit_buf
            c += (0x00001B0C).to_bytes(4, "little")
            _place_arm9_hook(c)
            ov167_data[ce_off : ce_off + 4] = make_bl(ov167.ramAddress + ce_off, ce_addr)
            mod_ov167 = True

        if mod_ov167:
            ov167.data = bytes(ov167_data)
            dirty_ovs.add(167)

    # SkipDexPostHook (ov166 + 0x21C) & SkipNickLaunchHook (ov166 + 0x262)
    if 166 in ov_table:
        ov166 = ov_table[166]
        ov166_data = bytearray(ov166.data)
        mod_ov166 = False

        # SkipDexPostHook (ov166 + 0x21C: bl 0x0200D660 ZukanWork_GetPokeGetFlag)
        sdp_off = 0x21C
        if ov166_data[sdp_off + 4 : sdp_off + 8] == b"\x00\x28\x00\xd1":
            sdp_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x03\xb5\x08\x20"
            c += make_bl(sdp_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x02\xd0"
            c += b"\x02\xb0\x01\x20\x00\xbd"
            c += b"\x03\xbc"
            c += make_bl(sdp_addr + len(c), 0x0200D660)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            ov166_data[sdp_off : sdp_off + 4] = make_bl(ov166.ramAddress + sdp_off, sdp_addr)
            mod_ov166 = True

        # SkipNickLaunchHook (ov166 + 0x262: bl 0x0203A988 + delta LaunchSubProc ov297)
        snl_off = 0x262
        if ov166_data[snl_off - 2 : snl_off] == b"\x23\x1c":
            snl_addr = dwc_base + qol_cursor
            c = bytearray()
            snl_call = 0x1A
            c += b"\x0f\xb5"
            c += b"\x18\x68\x00\x28"; c += _b_cond_qol(c, 0xD0, snl_call)
            c += b"\x07\x20"
            c += make_bl(snl_addr + len(c), qol_bit_addr)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, snl_call)
            c += b"\x03\x9b\x00\x20\xd8\x61\x0f\xbd"
            assert len(c) == snl_call
            c += b"\x0f\xbc"
            c += make_bl(snl_addr + len(c), 0x0203A988 + delta)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            ov166_data[snl_off : snl_off + 4] = make_bl(ov166.ramAddress + snl_off, snl_addr)
            mod_ov166 = True

        if mod_ov166:
            ov166.data = bytes(ov166_data)
            dirty_ovs.add(166)

    # SkipNickPromptHook (ov297 + 0x2BC) & SkipNickDoneHook (ov297 + 0x176)
    # Handles the case where skip_dex_registration=off (so ov297 runs for new Dex entry) and skip_nicknames=on
    if 297 in ov_table:
        ov297 = ov_table[297]
        ov297_data = bytearray(ov297.data)
        mod_ov297 = False

        snp_off = 0x2BC
        if ov297_data[snp_off - 2 : snp_off] == b"\x60\x6a":
            snp_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x01\xb5\x07\x20"
            c += make_bl(snp_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x00\xd0\x01\xbd"
            c += b"\x01\xbc"
            c += make_bl(snp_addr + len(c), ov297.ramAddress + 0x9F0)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            ov297_data[snp_off : snp_off + 4] = make_bl(ov297.ramAddress + snp_off, snp_addr)
            mod_ov297 = True

        snd_off = 0x176
        if ov297_data[snd_off - 2 : snd_off] == b"\x60\x6a":
            snd_addr = dwc_base + qol_cursor
            c = bytearray()
            snd_orig = 0x18
            c += b"\x01\xb5"
            c += b"\x20\x69\x01\x28"; c += _b_cond_qol(c, 0xD1, snd_orig)
            c += b"\x07\x20"
            c += make_bl(snd_addr + len(c), qol_bit_addr)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, snd_orig)
            c += b"\x01\xb0\x01\x20\x00\xbd"
            assert len(c) == snd_orig
            c += b"\x01\xbc"
            c += make_bl(snd_addr + len(c), ov297.ramAddress + 0x804)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            ov297_data[snd_off : snd_off + 4] = make_bl(ov297.ramAddress + snd_off, snd_addr)
            mod_ov297 = True

        if mod_ov297:
            ov297.data = bytes(ov297_data)
            dirty_ovs.add(297)

    # MoreUncaughtHook (ov36 + 0x2226C: bl ov36+0x21638 RollWildEncounter)
    # Rerolls the wild encounter slot once if bit 10 (more_uncaught_encounters) is on and the species is caught
    if ov36_data is not None:
        mu_off = 0x2226C
        if ov36_data[mu_off + 4 : mu_off + 8] == b"\x00\x28\x02\xd1":
            mu_addr = dwc_base + qol_cursor
            roll_wild_ram = ov36.ramAddress + 0x21638
            c = bytearray()
            mu_ret = 0x46
            c += b"\x1f\xb5"
            c += make_bl(mu_addr + len(c), roll_wild_ram)
            c += b"\x04\x1c\x00\x28"; c += _b_cond_qol(c, 0xD0, mu_ret)
            c += b"\x0a\x20"
            c += make_bl(mu_addr + len(c), qol_bit_addr)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, mu_ret)
            c += make_bl(mu_addr + len(c), 0x020072FC)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, mu_ret)
            c += make_bl(mu_addr + len(c), 0x0200D184)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, mu_ret)
            c += b"\x03\x99\x09\x88\x00\x29"; c += _b_cond_qol(c, 0xD0, mu_ret)
            c += make_bl(mu_addr + len(c), 0x0200D660)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, mu_ret)
            c += b"\x00\x98\x01\x99\x02\x9a\x03\x9b"
            c += make_bl(mu_addr + len(c), roll_wild_ram)
            c += b"\x04\xb0\x10\xbd"
            assert len(c) == mu_ret
            c += b"\x20\x1c\x04\xb0\x10\xbd"
            _place_arm9_hook(c)
            ov36_data[mu_off : mu_off + 4] = make_bl(ov36.ramAddress + mu_off, mu_addr)
            modified_ov36 = True

        # ShortFanfareHook (ov36 + 0x27854 MEWait & ov36 + 0x27CAC ItemGet MEWait -> bl 0x02005FA8 PMSND_IsMEPlay)
        sf_sites = [off for off in (0x27854, 0x27CAC) if ov36_data[off + 4 : off + 6] == b"\x00\x28"]
        if sf_sites:
            sf_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x00\xb5\x0c\x20"
            c += make_bl(sf_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x01\xd0\x00\x20\x00\xbd"
            c += make_bl(sf_addr + len(c), 0x02005FA8)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            for off in sf_sites:
                ov36_data[off : off + 4] = make_bl(ov36.ramAddress + off, sf_addr)
            modified_ov36 = True

        # FastEggMakeHook (ov36 Sodateya_CheckEggCycle -> bl 0x02005784 GFL_Random(1600))
        # Returns 0 when fast_eggs (bit 4) is on: guarantees egg if compatible (chance > 0), still 0 if incompatible
        fe_pat = b"\x19\x20\x80\x01"
        fe_idx = ov36_data.find(fe_pat, 0x3D000, 0x40000)
        fe_off = (fe_idx + 4) if (fe_idx != -1 and ov36_data[fe_idx + 8 : fe_idx + 12] == b"\xa0\x42\x01\xd2") else -1
        if fe_off != -1:
            fe_addr = dwc_base + qol_cursor
            c = bytearray()
            c += b"\x01\xb5\x04\x20"
            c += make_bl(fe_addr + len(c), qol_bit_addr)
            c += b"\x00\x28\x02\xd0\x01\xb0\x00\x20\x00\xbd"
            c += b"\x01\xbc"
            c += make_bl(fe_addr + len(c), 0x02005784)
            c += b"\x00\xbd"
            _place_arm9_hook(c)
            ov36_data[fe_off : fe_off + 4] = make_bl(ov36.ramAddress + fe_off, fe_addr)
            modified_ov36 = True

        # Remove Abyssal Ruins 500-step limit & wave interruptions (ov36 + 0x2E24 on both B2 & W2)
        if len(ov36_data) >= 0x2E68 and ov36_data[0x2E24:0x2E2C] == b"\xf8\xb5\x00\x92\x06\x1c\x0f\x1c":
            ov36_data[0x2E24:0x2E28] = b"\x00\x20\x70\x47"
            modified_ov36 = True

        # Expand FieldBillboardActor MatCache & AsyncLoader from 0x20 (32) to 0x40 (64)
        if len(ov36_data) >= 0x1488 and ov36_data[0x1480:0x1488] == b"\xc0\x31\x28\x6c\x09\x68\x20\x22":
            ov36_data[0x1486] = 0x40
            modified_ov36 = True

    # RandomMusicHook (ARM9 0x02005DA0: bl 0x02005D44 inside PMSND_PlayBGMCore, delta=0 on W2)
    if True:
        rm_site_ram = 0x02005DA0
        rm_site_off = rm_site_ram - arm9_base
        if arm9[rm_site_off - 4 : rm_site_off] == b"\x04\x1c\x0d\x1c":
            import random as _rm_random
            rm_rng = _rm_random.Random(int(options.get("seed", 0)) ^ 0x524D5553)
            bgm_towns = (
                list(range(1018, 1037)) + [1104, 1105, 1106, 1186, 1187, 1241]
            )
            bgm_routes = (
                [1012, 1013, 1014] + list(range(1037, 1060))
                + list(range(1176, 1186)) + [1199]
            )
            bgm_dungeons = (
                [1060, 1061, 1062, 1063] + list(range(1064, 1086)) + list(range(1096, 1101))
                + list(range(1153, 1159)) + [1168] + list(range(1188, 1199))
                + [1200, 1201, 1203, 1220, 1221, 1222, 1223, 1224, 1225, 1226, 1227, 1264, 1265]
            )
            bgm_events = (
                list(range(1086, 1096)) + [1101, 1103, 1160]
                + list(range(1237, 1241)) + [1266]
            )
            bgm_eyes = list(range(1110, 1128)) + [1243, 1244]
            bgm_battles = (
                list(range(1128, 1146)) + [1159] + list(range(1161, 1165))
                + [1206, 1208, 1210, 1212, 1214, 1216, 1218]
                + list(range(1245, 1263)) + [1267]
            )
            bgm_fanfares = [1148, 1149, 1150, 1151, 1152, 1165, 1202, 1263]
            bgm_groups = (bgm_towns, bgm_routes, bgm_dungeons, bgm_events, bgm_eyes, bgm_battles, bgm_fanfares)
            bgm_cat_bytes = bytearray(512)
            for group in bgm_groups:
                shuffled = list(group)
                rm_rng.shuffle(shuffled)
                for orig, dest in zip(group, shuffled):
                    if 1012 <= orig <= 1267:
                        struct.pack_into("<H", bgm_cat_bytes, (orig - 1012) * 2, dest)

            bgm_all_bytes = bytearray(512)
            all_tracks = [t for g in bgm_groups for t in g]
            battle_set = set(bgm_battles)
            non_battle_set = set(bgm_towns) | set(bgm_routes) | set(bgm_dungeons) | set(bgm_events) | set(bgm_eyes)
            shuffled_all = list(all_tracks)
            rm_rng.shuffle(shuffled_all)
            for orig, dest in zip(all_tracks, shuffled_all):
                if 1012 <= orig <= 1267:
                    # Mark bit 15 (0x8000) when a loud battle track is mapped onto a non-battle/overworld slot
                    # so StartSeqEx ducks extVolume to 88/127 (~69%) to match overworld volume balance
                    val = dest | (0x8000 if (orig in non_battle_set and dest in battle_set) else 0)
                    struct.pack_into("<H", bgm_all_bytes, (orig - 1012) * 2, val)

            bgm_cat_table_addr = _place_arm9_hook(bgm_cat_bytes)
            bgm_all_table_addr = _place_arm9_hook(bgm_all_bytes)
            rm_duck_flag_addr = _place_arm9_hook(b"\x00\x00\x00\x00")
            default_rm_stored = rand_music_mode + 1  # var 16776: 0=uninit, 1=off, 2=By Category, 3=All, 4=Silent
            # Shared RemapBgm(r0 -> r0) helper (remaps SEQ_BGM 1012..1267, or silences 1002..1299 to 1001 via var 16776; preserves MEs 1300+)
            rm_remap_addr = dwc_base + qol_cursor
            c = bytearray()
            rm_use_def = 0x2A
            rm_chk = 0x2C
            rm_not_silent = 0x44
            rm_cat = 0x5A
            rm_lookup = 0x5C
            rm_done = 0x70
            rm_lit_base = 0x74
            rm_lit_cat = 0x78
            rm_lit_all = 0x7C
            rm_lit_duck = 0x80
            rm_lit_silent = 0x84
            rm_lit_me = 0x88
            c += b"\x0e\xb5"
            c += _ldr_lit_qol(c, 1, rm_lit_duck)
            c += b"\x00\x22\x0a\x70"
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, rm_done)
            c += b"\x01\xb4"
            c += make_bl(rm_remap_addr + len(c), 0x020072FC)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, rm_use_def)
            c += b"\x2d\x21"
            c += make_bl(rm_remap_addr + len(c), 0x02017A5C)
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD0, rm_use_def)
            c += b"\xc4\x21\x89\x00\x40\x5a"
            c += b"\x00\x28"; c += _b_cond_qol(c, 0xD1, rm_chk)
            assert len(c) == rm_use_def
            c += bytes([default_rm_stored, 0x20])
            assert len(c) == rm_chk
            c += b"\x03\x1c\x01\xbc"
            c += b"\x04\x2b"; c += _b_cond_qol(c, 0xD1, rm_not_silent)
            c += _ldr_lit_qol(c, 1, rm_lit_silent)
            c += b"\x88\x42"; c += _b_cond_qol(c, 0xD9, rm_done)
            c += _ldr_lit_qol(c, 2, rm_lit_me)
            c += b"\x90\x42"; c += _b_cond_qol(c, 0xD2, rm_done)
            c += b"\x08\x1c"; c += _b_uncond_qol(c, rm_done)
            assert len(c) == rm_not_silent
            c += b"\x02\x2b"; c += _b_cond_qol(c, 0xDB, rm_done)
            c += _ldr_lit_qol(c, 1, rm_lit_base)
            c += b"\x42\x1a"; c += _b_cond_qol(c, 0xD3, rm_done)
            c += b"\xff\x2a"; c += _b_cond_qol(c, 0xD8, rm_done)
            c += b"\x02\x2b"; c += _b_cond_qol(c, 0xD0, rm_cat)
            c += _ldr_lit_qol(c, 1, rm_lit_all); c += _b_uncond_qol(c, rm_lookup)
            assert len(c) == rm_cat
            c += _ldr_lit_qol(c, 1, rm_lit_cat)
            assert len(c) == rm_lookup
            c += b"\x52\x00"
            c += b"\x89\x5a\x00\x29"; c += _b_cond_qol(c, 0xD0, rm_done)
            c += b"\xca\x0b"
            c += _ldr_lit_qol(c, 3, rm_lit_duck)
            c += b"\x1a\x70"
            c += b"\x49\x04\x49\x0c"
            c += b"\x08\x1c"
            assert len(c) == rm_done
            c += b"\x0e\xbd\xc0\x46"
            assert len(c) == rm_lit_base
            c += (1012).to_bytes(4, "little")
            assert len(c) == rm_lit_cat
            c += bgm_cat_table_addr.to_bytes(4, "little")
            assert len(c) == rm_lit_all
            c += bgm_all_table_addr.to_bytes(4, "little")
            assert len(c) == rm_lit_duck
            c += rm_duck_flag_addr.to_bytes(4, "little")
            assert len(c) == rm_lit_silent
            c += (1001).to_bytes(4, "little")
            assert len(c) == rm_lit_me
            c += (1300).to_bytes(4, "little")
            _place_arm9_hook(c)

            # Wrapper 6: StartSeqEx volume balancer (0x02005DD0 & 0x02005E3E)
            # Ducks extVolume to 88/127 (~69%) when a battle track plays in a non-battle slot
            snd_delta = 0x2C if is_white2 else 0
            fn_start_seq_ex = 0x0206D9A0 + snd_delta
            fn_set_vol = 0x0206BE54 + snd_delta
            rm_vol_addr = dwc_base + qol_cursor
            wv = bytearray()
            wv_done = 0x28
            wv_lit_duck = 0x2C
            wv += b"\x10\xb5\x81\xb0"
            wv += b"\x04\x1c\x03\x98\x00\x90\x20\x1c"
            wv += make_bl(rm_vol_addr + len(wv), fn_start_seq_ex)
            wv += b"\x00\x28"; wv += _b_cond_qol(wv, 0xD0, wv_done)
            wv += _ldr_lit_qol(wv, 1, wv_lit_duck)
            wv += b"\x09\x78\x00\x29"; wv += _b_cond_qol(wv, 0xD0, wv_done)
            wv += b"\x01\xb4\x20\x1c\x58\x21"
            wv += make_bl(rm_vol_addr + len(wv), fn_set_vol)
            wv += b"\x01\xbc"
            assert len(wv) == wv_done
            wv += b"\x01\xb0\x10\xbd"
            assert len(wv) == wv_lit_duck
            wv += rm_duck_flag_addr.to_bytes(4, "little")
            _place_arm9_hook(wv)

            # Wrapper 1: PMSND_PlayBGMCore (0x02005DA0) & PMSND_PlayBGMEx (0x02005E1C) - hard warps/battles/cutscenes
            rm_addr = dwc_base + qol_cursor
            w1 = bytearray()
            w1 += b"\x00\xb5\x20\x1c"
            w1 += make_bl(rm_addr + len(w1), rm_remap_addr)
            w1 += b"\x04\x1c"
            w1 += make_bl(rm_addr + len(w1), 0x02005D44)
            w1 += b"\x00\xbd\xc0\x46"
            _place_arm9_hook(w1)

            # Wrapper 2: PMSND_UpdateFadeChangeBGM (0x0200610E) - soft loading zones
            # Remaps r0 before wave/bank async load (0x02006370) and writes it back to [r4,#0x28]
            rm_fade_addr = dwc_base + qol_cursor
            w2 = bytearray()
            w2 += b"\x02\xb5"
            w2 += make_bl(rm_fade_addr + len(w2), rm_remap_addr)
            w2 += b"\xa0\x62\x02\xbc"
            w2 += make_bl(rm_fade_addr + len(w2), 0x02006370)
            w2 += b"\x00\xbd"
            _place_arm9_hook(w2)

            # Wrapper 3: PMSND_LoadAndPlayBGM (0x02006428) - initial field / living room starter async BGM load
            rm_async_addr = dwc_base + qol_cursor
            w3 = bytearray()
            w3 += b"\x0e\xb5"
            w3 += make_bl(rm_async_addr + len(w3), rm_remap_addr)
            w3 += b"\x05\x1c\x0e\xbc\x0c\x1c\x00\xbd"
            _place_arm9_hook(w3)

            # Wrapper 4: PMSND_PlayBGM_Simple (0x02006568)
            rm_simple_addr = dwc_base + qol_cursor
            w4 = bytearray()
            w4 += b"\x00\xb5\x20\x1c"
            w4 += make_bl(rm_simple_addr + len(w4), rm_remap_addr)
            w4 += b"\x04\x1c"
            w4 += make_bl(rm_simple_addr + len(w4), 0x02005968)
            w4 += b"\x00\xbd\xc0\x46"
            _place_arm9_hook(w4)

            # Wrapper 5: ISS_DecideUsedSubsystem BL BGMInfo_GetISSSubsystem (0x02031C0A + delta)
            rm_iss_addr = dwc_base + qol_cursor
            w5 = bytearray()
            w5_use_def = 0x30
            w5_done = 0x3A
            w5 += b"\x06\xb5"
            w5 += make_bl(rm_iss_addr + len(w5), 0x02006F24)
            w5 += b"\x00\x28"; w5 += _b_cond_qol(w5, 0xD0, w5_done)
            w5 += b"\x02\x28"; w5 += _b_cond_qol(w5, 0xD0, w5_done)
            w5 += b"\x05\x28"; w5 += _b_cond_qol(w5, 0xD0, w5_done)
            w5 += b"\x01\xb4"
            w5 += make_bl(rm_iss_addr + len(w5), 0x020072FC)
            w5 += b"\x00\x28"; w5 += _b_cond_qol(w5, 0xD0, w5_use_def)
            w5 += b"\x2d\x21"
            w5 += make_bl(rm_iss_addr + len(w5), 0x02017A5C)
            w5 += b"\x00\x28"; w5 += _b_cond_qol(w5, 0xD0, w5_use_def)
            w5 += b"\xc4\x21\x89\x00\x41\x5a"
            w5 += b"\x00\x29\x00\xd1"
            assert len(w5) == w5_use_def
            w5 += bytes([default_rm_stored, 0x21])
            w5 += b"\x01\xbc\x01\x29\x00\xdd\x00\x20"
            assert len(w5) == w5_done
            w5 += b"\x06\xbd"
            _place_arm9_hook(w5)

            # Disable SpecialBGMTable's Plasma Frigate silence override (zone=552, flag=2560 -> 1001):
            pf_sil_off = (0x02092290 + delta) - arm9_base
            if arm9[pf_sil_off : pf_sil_off + 8] == struct.pack("<HHI", 2560, 552, 1001):
                struct.pack_into("<H", arm9, pf_sil_off + 2, 0xFFFF)

            # Patch all 5 BGM entry sites (all delta=0 on W2) + ISS hook (0x02031C0A + delta)
            iss_site_ram = 0x02031C0A + delta
            iss_site_off = iss_site_ram - arm9_base
            if arm9[iss_site_off : iss_site_off + 4] == make_bl(iss_site_ram, 0x02006F24):
                arm9[iss_site_off : iss_site_off + 4] = make_bl(iss_site_ram, rm_iss_addr)
            arm9[rm_site_off : rm_site_off + 4] = make_bl(rm_site_ram, rm_addr)
            if arm9[0x02005E1C - arm9_base : 0x02005E20 - arm9_base] == make_bl(0x02005E1C, 0x02005D44):
                arm9[0x02005E1C - arm9_base : 0x02005E20 - arm9_base] = make_bl(0x02005E1C, rm_addr)
            if arm9[0x0200610E - arm9_base : 0x02006112 - arm9_base] == make_bl(0x0200610E, 0x02006370):
                arm9[0x0200610E - arm9_base : 0x02006112 - arm9_base] = make_bl(0x0200610E, rm_fade_addr)
            if arm9[0x02006428 - arm9_base : 0x0200642C - arm9_base] == b"\x05\x1c\x0c\x1c":
                arm9[0x02006428 - arm9_base : 0x0200642C - arm9_base] = make_bl(0x02006428, rm_async_addr)
            if arm9[0x02006568 - arm9_base : 0x0200656C - arm9_base] == make_bl(0x02006568, 0x02005968):
                arm9[0x02006568 - arm9_base : 0x0200656C - arm9_base] = make_bl(0x02006568, rm_simple_addr)
            for _vsite in (0x02005DD0, 0x02005E3E):
                if arm9[_vsite - arm9_base : _vsite - arm9_base + 4] == make_bl(_vsite, fn_start_seq_ex):
                    arm9[_vsite - arm9_base : _vsite - arm9_base + 4] = make_bl(_vsite, rm_vol_addr)

    # FastLevelUpHook (live-toggleable via bit 14)
    if 167 in ov_table:
        ov167 = ov_table[167]
        ov167_data = bytearray(ov167.data)
        modified_ov167 = False
        if len(ov167_data) >= 0x1E724 and ov167_data[0x1E6EA:0x1E6EE] == b"\xb8\x68\x40\x1c":
            fl_wait_addr = dwc_base + qol_cursor
            fw = bytearray()
            fw_van = 0x0C
            fw += b"\x02\xb5"
            fw += b"\x0e\x20"
            fw += make_bl(fl_wait_addr + len(fw), qol_bit_addr)
            fw += b"\x00\x28"; fw += _b_cond_qol(fw, 0xD0, fw_van)
            fw += b"\x51\x20\x02\xbd"
            assert len(fw) == fw_van + 4
            # Put vanilla at +0x10 (adjust fw_van to 0x10)
            fw = bytearray()
            fw_van = 0x10
            fw += b"\x02\xb5"
            fw += b"\x0e\x20"
            fw += make_bl(fl_wait_addr + len(fw), qol_bit_addr)
            fw += b"\x00\x28"; fw += _b_cond_qol(fw, 0xD0, fw_van)
            fw += b"\x51\x20\x02\xbd"
            assert len(fw) == fw_van
            fw += b"\xb8\x68\x40\x1c\x02\xbd"
            assert _place_arm9_hook(fw) == fl_wait_addr
            ov167_data[0x1E6EA:0x1E6EE] = make_bl(ov167.ramAddress + 0x1E6EA, fl_wait_addr)
            modified_ov167 = True

        if len(ov167_data) >= 0x1E724 and ov167_data[0x1E71E:0x1E720] == b"\x09\x20":
            _hi = int.from_bytes(ov167_data[0x1E71A:0x1E71C], "little")
            _lo = int.from_bytes(ov167_data[0x1E71C:0x1E71E], "little")
            fn_stat_box = None
            if (_hi & 0xF800) == 0xF000 and (_lo & 0xF800) == 0xF800:
                _imm = ((_hi & 0x7FF) << 12) | ((_lo & 0x7FF) << 1)
                if _imm & 0x400000:
                    _imm -= 0x800000
                fn_stat_box = (ov167.ramAddress + 0x1E71A + 4 + _imm) & 0xFFFFFFFF
            if fn_stat_box is not None:
                fl_box_addr = dwc_base + qol_cursor
                fbx = bytearray()
                fbx_van = 0x12
                fbx_lit = 0x1C
                fbx += b"\x07\xb5"
                fbx += b"\x0e\x20"
                fbx += make_bl(fl_box_addr + len(fbx), qol_bit_addr)
                fbx += b"\x00\x28"; fbx += _b_cond_qol(fbx, 0xD0, fbx_van)
                fbx += b"\x07\xbc\x0c\x20\x00\xbd"
                assert len(fbx) == fbx_van
                fbx += b"\x07\xbc"
                fbx += _ldr_lit_qol(fbx, 3, fbx_lit)
                fbx += b"\x98\x47\x09\x20\x00\xbd"
                assert len(fbx) == fbx_lit
                fbx += (fn_stat_box | 1).to_bytes(4, "little")
                assert _place_arm9_hook(fbx) == fl_box_addr
                ov167_data[0x1E71A:0x1E720] = make_bl(ov167.ramAddress + 0x1E71A, fl_box_addr) + b"\xc0\x46"
                modified_ov167 = True

        if modified_ov167:
            ov167.data = bytes(ov167_data)
            dirty_ovs.add(167)

    if 165 in ov_table:
        ov165_fl = ov_table[165]
        ov165_fl_data = bytearray(ov165_fl.data)
        modified_ov165_fl = False

        # Skip Party Menu 2-page stat-gain box (States 0..5) before State 0 creates the window,
        # jumping straight to State 6 (0x7168, PokePara_CheckLevelUpMove loop) for all Rare Candies
        if len(ov165_fl_data) >= 0x6D44 and ov165_fl_data[0x6D40:0x6D44] == b"\x04\x1c\xa0\x7b":
            party_fl_addr = dwc_base + qol_cursor
            pfl = bytearray()
            pfl += b"\x04\x1c\xa0\x7b"
            pfl += b"\x00\x28\x0a\xd1"
            pfl += b"\x02\xb5\x0e\x20"
            pfl += make_bl(party_fl_addr + len(pfl), qol_bit_addr)
            pfl += b"\x00\x28\x02\xd0"
            pfl += b"\x06\x20\xa0\x73\x02\xbd"
            pfl += b"\x00\x20\x02\xbd"
            pfl += b"\x70\x47"
            assert _place_arm9_hook(pfl) == party_fl_addr
            ov165_fl_data[0x6D40:0x6D44] = make_bl(ov165_fl.ramAddress + 0x6D40, party_fl_addr)
            modified_ov165_fl = True

        # Bulk Rare Candy (ov165 + 0x6A6A & 0x909A, plus ARM9 PokePara_CheckLearnMove 0x0201D3C6/0x0201D444):
        rc_last_lvl_ram = dwc_base + 0xA74
        rc_old_lvl_ram = dwc_base + 0xA78
        rc_seg_max_ram = dwc_base + 0xAA8
        rc_test_lvl_ram = dwc_base + 0xAAC
        arm9[dwc_off + 0xA74 : dwc_off + 0xA7C] = b"\x00" * 8
        arm9[dwc_off + 0xAA8 : dwc_off + 0xAB0] = b"\x00" * 8
        if (
            bool(options.get("infinite_rare_candies", False))
            and len(ov165_fl_data) >= 0x90A0
            and ov165_fl_data[0x6A6A:0x6A6E] == b"\x7b\x1c\x1b\x04"
            and ov165_fl_data[0x909A:0x909E] == b"\x30\x04\x52\x1c"
        ):
            rc_calc_addr = dwc_base + qol_cursor
            rcb = bytearray()
            rcb_read_cap = 0x20
            rcb_capok = 0x40
            rcb_l_held = 0x54
            rcb_l_chkcap = 0x5C
            rcb_one = 0x6C
            rcb_store_ret = 0x6E
            rcb_store_old = 0x7A
            rcb_lit_keys = 0x80
            rcb_lit_lvl = 0x84
            rcb += b"\x70\xb5\x3c\x1c"
            rcb += b"\x0e\x20"
            rcb += make_bl(rc_calc_addr + len(rcb), qol_bit_addr)
            rcb += b"\x00\x28"; rcb += _b_cond_qol(rcb, 0xD0, rcb_one)
            rcb += _ldr_lit_qol(rcb, 0, rcb_lit_keys)
            rcb += b"\x05\x88"
            rcb += b"\x01\x21\x09\x02\x29\x42"
            rcb += _b_cond_qol(rcb, 0xD0, rcb_read_cap)
            rcb += b"\x49\x00\x29\x42"
            rcb += _b_cond_qol(rcb, 0xD1, rcb_one)
            assert len(rcb) == rcb_read_cap
            rcb += make_bl(rc_calc_addr + len(rcb), 0x020072FC)
            rcb += b"\x00\x28"; rcb += _b_cond_qol(rcb, 0xD0, rcb_capok)
            rcb += b"\x2d\x21"
            rcb += make_bl(rc_calc_addr + len(rcb), 0x02017A5C)
            rcb += b"\x00\x28"; rcb += _b_cond_qol(rcb, 0xD0, rcb_capok)
            rcb += b"\xce\x21\x89\x00\x02\x31\x40\x5a"
            rcb += b"\x64\x28"; rcb += _b_cond_qol(rcb, 0xDD, rcb_capok)
            rcb += b"\x64\x20"
            assert len(rcb) == rcb_capok
            rcb += b"\x01\x21\x09\x02\x29\x42"
            rcb += _b_cond_qol(rcb, 0xD1, rcb_l_held)
            rcb += b"\x00\x28"; rcb += _b_cond_qol(rcb, 0xD0, rcb_one)
            rcb += b"\xa0\x42"; rcb += _b_cond_qol(rcb, 0xDD, rcb_one)
            rcb += b"\x02\x1c"; rcb += _b_uncond_qol(rcb, rcb_store_ret)
            assert len(rcb) == rcb_l_held
            rcb += b"\x62\x1d"
            rcb += b"\x64\x2a"; rcb += _b_cond_qol(rcb, 0xDD, rcb_l_chkcap)
            rcb += b"\x64\x22"
            assert len(rcb) == rcb_l_chkcap
            rcb += b"\x00\x28"; rcb += _b_cond_qol(rcb, 0xD0, rcb_store_ret)
            rcb += b"\xa0\x42"; rcb += _b_cond_qol(rcb, 0xDD, rcb_store_ret)
            rcb += b"\x82\x42"; rcb += _b_cond_qol(rcb, 0xDD, rcb_store_ret)
            rcb += b"\x02\x1c"; rcb += _b_uncond_qol(rcb, rcb_store_ret)
            assert len(rcb) == rcb_one
            rcb += b"\x62\x1c"
            assert len(rcb) == rcb_store_ret
            rcb += _ldr_lit_qol(rcb, 0, rcb_lit_lvl)
            rcb += b"\x02\x60"
            rcb += b"\x61\x1c\x8a\x42"
            rcb += _b_cond_qol(rcb, 0xDC, rcb_store_old)
            rcb += b"\x00\x24"
            assert len(rcb) == rcb_store_old
            rcb += b"\x44\x60"
            rcb += b"\x13\x04\x70\xbd"
            assert len(rcb) == rcb_lit_keys
            rcb += (0x04000130).to_bytes(4, "little")
            assert len(rcb) == rcb_lit_lvl
            rcb += rc_last_lvl_ram.to_bytes(4, "little")
            assert _place_arm9_hook(rcb) == rc_calc_addr
            ov165_fl_data[0x6A6A:0x6A6E] = make_bl(ov165_fl.ramAddress + 0x6A6A, rc_calc_addr)

            # Consumer hook at ov165 + 0x909A: read & clear rc_last_lvl_ram (falling back to r2 + 1)
            rc_apply_addr = dwc_base + qol_cursor
            rca = bytearray()
            rca += b"\x05\x48\x03\x68\x00\x2b\x03\xd0"
            rca += b"\x1a\x1c\x00\x23\x03\x60\x00\xe0"
            rca += b"\x52\x1c\x30\x04\x70\x47\xc0\x46"
            rca += rc_last_lvl_ram.to_bytes(4, "little")
            assert len(rca) == 0x1C
            assert _place_arm9_hook(rca) == rc_apply_addr
            ov165_fl_data[0x909A:0x909E] = make_bl(ov165_fl.ramAddress + 0x909A, rc_apply_addr)
            modified_ov165_fl = True

            # Queue all intermediate level-up moves in PokePara_CheckLearnMove (0x0201D3C6 + delta):
            lm_chk_ram = 0x0201D3C6 + delta
            lm_chk_off = lm_chk_ram - arm9_base
            lm_clr_ram = 0x0201D444 + delta
            lm_clr_off = lm_clr_ram - arm9_base
            fn_heap_free = 0x0203A24C + delta
            if (
                arm9[lm_chk_off : lm_chk_off + 4] == b"\x61\x88\x61\x82"
                and arm9[lm_clr_off : lm_clr_off + 4] == make_bl(lm_clr_ram, fn_heap_free)
            ):
                lm_range_addr = dwc_base + qol_cursor
                lmr = bytearray()
                lmr += b"\x61\x88\x61\x82"
                lmr += b"\x0a\x4b\x1b\x68"
                lmr += b"\x00\x2b\x0c\xd0"
                lmr += b"\x09\x4a\x12\x68"
                lmr += b"\x00\x2a\x00\xd0"
                lmr += b"\x10\x1c"
                lmr += b"\x81\x42\x05\xdc"
                lmr += b"\x99\x42\x02\xdd"
                lmr += b"\x08\x1c\x22\x88\x70\x47"
                lmr += b"\x00\x20\x22\x88\x70\x47"
                lmr += b"\xc0\x46\xc0\x46\xc0\x46"
                lmr += rc_old_lvl_ram.to_bytes(4, "little")
                lmr += rc_seg_max_ram.to_bytes(4, "little")
                assert len(lmr) == 0x38
                assert _place_arm9_hook(lmr) == lm_range_addr
                arm9[lm_chk_off : lm_chk_off + 4] = make_bl(lm_chk_ram, lm_range_addr)

                lm_clear_addr = dwc_base + qol_cursor
                lmc = bytearray()
                lmc += b"\x00\x2e\x05\xd1"
                lmc += b"\x04\x4b\x1b\x68\x00\x2b\x02\xd1"
                lmc += b"\x04\x4b\x00\x22\x1a\x60"
                lmc += b"\x04\x4b\x18\x47\xc0\x46\xc0\x46"
                lmc += rc_seg_max_ram.to_bytes(4, "little")
                lmc += rc_old_lvl_ram.to_bytes(4, "little")
                lmc += (fn_heap_free | 1).to_bytes(4, "little")
                # Re-encode PC-relative literals cleanly using _ldr_lit_qol:
                lmc = bytearray()
                lmc += b"\x00\x2e\x06\xd1"
                lmc += _ldr_lit_qol(lmc, 3, 0x18)
                lmc += b"\x1b\x68\x00\x2b\x02\xd1"
                lmc += _ldr_lit_qol(lmc, 3, 0x1C)
                lmc += b"\x00\x22\x1a\x60"
                lmc += _ldr_lit_qol(lmc, 3, 0x20)
                lmc += b"\x18\x47\xc0\x46"
                assert len(lmc) == 0x18
                lmc += rc_seg_max_ram.to_bytes(4, "little")
                lmc += rc_old_lvl_ram.to_bytes(4, "little")
                lmc += (fn_heap_free | 1).to_bytes(4, "little")
                assert _place_arm9_hook(lmc) == lm_clear_addr
                arm9[lm_clr_off : lm_clr_off + 4] = make_bl(lm_clr_ram, lm_clear_addr)

        # In-place chained evolution on the Party Screen (ov165 + 0x7174 & 0x7252, ARM9 0x02020866 + delta):
        fn_check_evo = 0x02020788 + delta
        ce_getlvl_ram = 0x02020866 + delta
        ce_getlvl_off = ce_getlvl_ram - arm9_base
        fn_pp_getparam = 0x0201CCF8 + delta
        fn_pp_setparam = 0x0201CD1C + delta
        fn_pp_evolve = 0x0201C7B4 + delta
        fn_pp_checklm = 0x0201D358 + delta
        fn_save_active = 0x020072FC
        fn_zukan_get = 0x0200D184
        fn_zukan_seen = 0x0200D72C
        fn_zukan_caught = 0x0200D568
        fn_ws_species = 0x02024434 + delta
        fn_msg_alloc_str = 0x0204898C + delta
        fn_str_free = 0x02048564 + delta
        fn_clact_remove = 0x0204C108 + delta
        fn_cgr_release = 0x0204B98C + delta
        g_species_msgdata = 0x0209A474 if is_white2 else 0x0209A434
        if (
            len(ov165_fl_data) >= 0x7288
            and arm9[ce_getlvl_off : ce_getlvl_off + 4] == make_bl(ce_getlvl_ram, fn_pp_getparam)
            and ov165_fl_data[0x7174:0x7178] == make_bl(ov165_fl.ramAddress + 0x7174, fn_pp_checklm)
            and ov165_fl_data[0x7252:0x7256] == make_bl(ov165_fl.ramAddress + 0x7252, fn_check_evo)
        ):
            # Append "<Nick> evolved into <Species>!" at entry 0xC0 (192) of a/0/0/2[178] with proper XOR key
            try:
                from .patch.text import decode as _dec_evo_txt, encode as _enc_evo_txt, insert_line as _ins_evo_txt
            except ImportError:
                from patch.text import decode as _dec_evo_txt, encode as _enc_evo_txt, insert_line as _ins_evo_txt
            n02_evo = NARC(rom.getFileByName("a/0/0/2"))
            t178_evo = _dec_evo_txt(n02_evo.files[178])
            if len(t178_evo[0]) == 0xC0:
                _ins_evo_txt(t178_evo, 0, 0xC0, "[c_102_#1_0] evolved into[NextLine][c_100_#1_1]![c_be05_#1_2][c_be05_#1_5]")
                n02_evo.files[178] = _enc_evo_txt(t178_evo)
                rom.setFileByName("a/0/0/2", n02_evo.save())

            # CheckEvo_GetLvl override (0x02020866 + delta): returns rc_test_lvl_ram when non-zero
            ce_lvl_addr = dwc_base + qol_cursor
            cel = bytearray()
            cel += _ldr_lit_qol(cel, 3, 0x10)
            cel += b"\x1b\x68\x00\x2b\x01\xd0"
            cel += b"\x18\x1c\x70\x47"
            cel += _ldr_lit_qol(cel, 3, 0x14)
            cel += b"\x18\x47"
            assert len(cel) == 0x10
            cel += rc_test_lvl_ram.to_bytes(4, "little")
            cel += (fn_pp_getparam | 1).to_bytes(4, "little")
            assert _place_arm9_hook(cel) == ce_lvl_addr
            arm9[ce_getlvl_off : ce_getlvl_off + 4] = make_bl(ce_getlvl_ram, ce_lvl_addr)

            # ov165 + 0x7174 wrapper: on start of learnset scan (*r1 == 0) with skip_evolution on,
            seg_addr = dwc_base + qol_cursor
            sg = bytearray()
            sg_call_lm = 0x76
            sg_loop = 0x3C
            sg_done_loop = 0x66
            sg_lit_old = 0x80
            sg_lit_seg = 0x84
            sg_lit_tst = 0x88
            sg += b"\x77\xb5"
            sg += b"\x0b\x68\x00\x2b"
            sg += _b_cond_qol(sg, 0xD1, sg_call_lm)
            sg += b"\x0d\x20"
            sg += make_bl(seg_addr + len(sg), qol_bit_addr)
            sg += b"\x00\x28"
            sg += _b_cond_qol(sg, 0xD0, sg_call_lm)
            sg += b"\x00\x98\x9e\x21\x00\x22"
            sg += make_bl(seg_addr + len(sg), fn_pp_getparam)
            sg += b"\x05\x1c"
            sg += _ldr_lit_qol(sg, 3, sg_lit_old)
            sg += b"\x1e\x68\x00\x2e\x01\xd1"
            sg += b"\x6e\x1e\x1e\x60"
            sg += b"\x76\x1c"
            sg += b"\xae\x42"
            sg += _b_cond_qol(sg, 0xDC, sg_done_loop)
            sg += b"\x83\xb0"
            sg += b"\xc0\x46\xc0\x46\xc0\x46\xc0\x46\xc0\x46"
            assert len(sg) == sg_loop
            sg += _ldr_lit_qol(sg, 3, sg_lit_tst)
            sg += b"\x1e\x60"
            sg += b"\xe3\x59"
            sg += b"\x18\x1c\x6f\x30\x00\x78\x00\x90"
            sg += b"\x00\x20\x01\x90"
            sg += b"\x20\x88\x02\x90"
            sg += b"\x18\x68"
            sg += b"\x40\x33\x1b\x88"
            sg += b"\x03\x99\x00\x22"
            sg += make_bl(seg_addr + len(sg), fn_check_evo)
            sg += b"\x00\x28\x02\xd1"
            sg += b"\x76\x1c\xae\x42"
            sg += _b_cond_qol(sg, 0xDD, sg_loop)
            sg += b"\x03\xb0"
            # Rebuild cleanly so both loop-exit and found-evo hit add sp,#12
            sg = sg[:0x60]
            sg += b"\x00\x28\x02\xd1"
            sg += b"\x76\x1c\xae\x42"
            sg += _b_cond_qol(sg, 0xDD, sg_loop)
            sg += b"\x03\xb0"
            sg += _ldr_lit_qol(sg, 3, sg_lit_tst)
            sg += b"\x00\x20\x18\x60"
            sg += b"\xae\x42\x00\xdd\x2e\x1c"
            assert len(sg) == 0x78
            # Patch sg_done_loop branch target (at +0x2E) and sg_call_lm target (at +0x06, +0x10)
            sg += _ldr_lit_qol(sg, 3, 0x8C)
            sg += b"\x1e\x60"
            sg += b"\x77\xbc"
            sg += make_bl(seg_addr + len(sg), fn_pp_checklm)
            sg += b"\x00\xbd\xc0\x46"
            assert len(sg) == 0x86
            sg += b"\xc0\x46"
            # Fix branch offsets cleanly:
            sg[0x06:0x08] = bytes([0x39, 0xD1])
            sg[0x10:0x12] = bytes([0x34, 0xD0])
            sg[0x2E:0x30] = bytes([0x23, 0xDC])
            # Fix literal offsets:
            sg[0x1E:0x20] = bytes([0x1A, 0x4B])
            sg[0x3C:0x3E] = bytes([0x14, 0x4B])
            sg[0x6C:0x6E] = bytes([0x08, 0x4B])
            sg[0x78:0x7A] = bytes([0x04, 0x4B])
            assert len(sg) == 0x88
            sg += rc_old_lvl_ram.to_bytes(4, "little")
            sg += rc_seg_max_ram.to_bytes(4, "little")
            sg += rc_test_lvl_ram.to_bytes(4, "little")
            assert _place_arm9_hook(sg) == seg_addr
            ov165_fl_data[0x7174:0x7178] = make_bl(ov165_fl.ramAddress + 0x7174, seg_addr)

            # ov165 + 0x7252 wrapper (Substate 7): when skip_evolution is on and CheckEvolution
            evo_ip_addr = dwc_base + qol_cursor
            eip = bytearray()
            ov165_base = ov165_fl.ramAddress
            eip_lit_patches: list[tuple[int, int, str]] = []  # (code_off, reg, lit_key)
            eip_br_patches: list[tuple[int, int, str]] = []   # (code_off, cond_byte, label)
            eip_labels: dict[str, int] = {}

            def _eip_ldr(reg: int, key: str) -> None:
                eip_lit_patches.append((len(eip), reg, key))
                eip.extend(b"\x00\x48")

            def _eip_bcond(cond: int, lbl: str) -> None:
                eip_br_patches.append((len(eip), cond, lbl))
                eip.extend(bytes([0, cond]))

            eip += b"\xf0\xb5\x83\xb0"
            # Forward 3 stack args from [sp+32..40] -> [sp+0..8]
            eip += b"\x08\x9e\x00\x96\x09\x9e\x01\x96\x0a\x9e\x02\x96"
            _eip_ldr(6, "seg"); eip += b"\x36\x68"
            _eip_ldr(7, "tst"); eip += b"\x3e\x60"
            eip += make_bl(evo_ip_addr + len(eip), fn_check_evo)
            eip += b"\x00\x26\x3e\x60\x03\xb0"                # clear tst; add sp,#12
            eip += b"\x06\x1c\x00\x2e"
            _eip_bcond(0xD0, "ret_clear")
            eip += b"\x0d\x20"
            eip += make_bl(evo_ip_addr + len(eip), qol_bit_addr)
            eip += b"\x00\x28"
            _eip_bcond(0xD0, "ret_clear")
            # In-place evolve r4=ov165_work, r5=0x28c, r6=new_species
            eip += b"\x55\x27\xbf\x00\xe7\x59"
            eip += b"\x20\x1c\x39\x1c"
            eip += make_bl(evo_ip_addr + len(eip), ov165_base + 0x5FD8)  # WordSet_Create
            eip += b"\x20\x1c\x39\x1c\x00\x22\xe3\x6b"
            eip += make_bl(evo_ip_addr + len(eip), ov165_base + 0x5FF8)  # WordSet_Nick (old name)
            # PokePara_Evolve(poke, new_species)
            eip += b"\xe0\x6b\x31\x1c"
            eip += make_bl(evo_ip_addr + len(eip), fn_pp_evolve)
            # Update default species nickname if not nicknamed (GetParam(0x9D) == 0)
            eip += b"\xe0\x6b\x9d\x21\x00\x22"
            eip += make_bl(evo_ip_addr + len(eip), fn_pp_getparam)
            eip += b"\x00\x28"
            _eip_bcond(0xD1, "skip_nick")
            _eip_ldr(0, "spmsg"); eip += b"\x00\x68\x31\x1c"
            eip += make_bl(evo_ip_addr + len(eip), fn_msg_alloc_str)
            eip += b"\x05\xb4\x02\x1c\xe0\x6b\x73\x21"
            eip += make_bl(evo_ip_addr + len(eip), fn_pp_setparam)
            eip += b"\x05\xbc"
            eip += make_bl(evo_ip_addr + len(eip), fn_str_free)
            eip += b"\xe0\x6b\x9d\x21\x00\x22"
            eip += make_bl(evo_ip_addr + len(eip), fn_pp_setparam)
            eip_labels["skip_nick"] = len(eip)
            # ZukanSave_SetSeen & ZukanSave_SetCaught
            eip += make_bl(evo_ip_addr + len(eip), fn_save_active)
            eip += make_bl(evo_ip_addr + len(eip), fn_zukan_get)
            eip += b"\x05\xb4\xe1\x6b"
            eip += make_bl(evo_ip_addr + len(eip), fn_zukan_seen)
            eip += b"\x05\xbc\xe1\x6b"
            eip += make_bl(evo_ip_addr + len(eip), fn_zukan_caught)
            # Reload Party Screen slot icon & panel (panel = [r4 + [r4,#0x30]*4 + 0x164])
            eip += b"\x21\x6b\x89\x00\x09\x19\x59\x22\x92\x00\x89\x58"
            eip += b"\x06\xb4"
            eip += b"\x08\x6b"
            eip += make_bl(evo_ip_addr + len(eip), fn_clact_remove)
            eip += b"\x00\x99\xc8\x6a"
            eip += make_bl(evo_ip_addr + len(eip), fn_cgr_release)
            eip += b"\x20\x1c\x00\x99"
            eip += make_bl(evo_ip_addr + len(eip), ov165_base + 0x5018)  # CreateSlotIcon
            eip += b"\x20\x1c\x06\xbc"
            eip += make_bl(evo_ip_addr + len(eip), ov165_base + 0x5910)  # RedrawSlotPanel
            # WordSet_RegisterMonsNameWithArticle([r7,#0x2c], 1, new_species) + ShowMsgWithCallback(0xC0)
            eip += b"\xf8\x6a\x01\x21\x32\x1c"
            eip += make_bl(evo_ip_addr + len(eip), fn_ws_species)
            eip += b"\x20\x1c\xc0\x21\x01\x22"
            _eip_ldr(3, "cb")
            eip += make_bl(evo_ip_addr + len(eip), ov165_base + 0x3D4C)
            eip += b"\x20\x1c\x39\x1c"
            eip += make_bl(evo_ip_addr + len(eip), ov165_base + 0x5FE8)
            # Reset learn_idx = 0 & advance rc_old_lvl_ram = seg_max - 1, rc_seg_max_ram = 0
            eip += b"\x60\x59\x00\x21\x01\x66"
            _eip_ldr(2, "seg"); eip += b"\x13\x68\x00\x2b"
            _eip_bcond(0xD0, "clr_seg")
            eip += b"\x5b\x1e"
            _eip_ldr(0, "old"); eip += b"\x03\x60"
            eip_labels["clr_seg"] = len(eip)
            eip += b"\x11\x60"
            eip += b"\xf0\xbc\x02\xbc\x2e\x31\x08\x47"
            eip_labels["ret_clear"] = len(eip)
            eip += b"\x00\x20"
            _eip_ldr(1, "old"); eip += b"\x08\x60"
            _eip_ldr(1, "seg"); eip += b"\x08\x60"
            eip += b"\x30\x1c\xf0\xbd"
            while len(eip) & 3:
                eip += b"\xc0\x46"
            eip_lit_vals = {
                "old": rc_old_lvl_ram,
                "seg": rc_seg_max_ram,
                "tst": rc_test_lvl_ram,
                "cb": ov165_base + 0x6D31,
                "spmsg": g_species_msgdata,
            }
            eip_lit_offs: dict[str, int] = {}
            for k, v in eip_lit_vals.items():
                eip_lit_offs[k] = len(eip)
                eip += v.to_bytes(4, "little")
            for off_i, reg_i, key_i in eip_lit_patches:
                pc_al = (off_i + 4) & ~3
                disp = (eip_lit_offs[key_i] - pc_al) // 4
                assert 0 <= disp <= 255, f"evo_ip lit {key_i} out of range: {disp}"
                eip[off_i : off_i + 2] = bytes([disp, 0x48 | reg_i])
            for off_i, cond_i, lbl_i in eip_br_patches:
                disp = (eip_labels[lbl_i] - (off_i + 4)) // 2
                assert -128 <= disp <= 127, f"evo_ip br {lbl_i} out of range: {disp}"
                eip[off_i : off_i + 2] = bytes([disp & 0xFF, cond_i])
            assert _place_arm9_hook(eip) == evo_ip_addr
            ov165_fl_data[0x7252:0x7256] = make_bl(ov165_fl.ramAddress + 0x7252, evo_ip_addr)
            modified_ov165_fl = True

        if modified_ov165_fl:
            ov165_fl.data = bytes(ov165_fl_data)
            dirty_ovs.add(165)

    # DayCareLevelCapHook (ov36 Sodateya_AddExp & Sodateya_GetAfterLevel -> var 16797)
    # Caps Day Care step EXP so deposited Pokémon never level past var 16797 (and never de-level if already over)
    dc_add_pat = ov36_data.find(b"\x30\x1c\x08\x21\x00\x22", 0x3D000, 0x3F000)
    dc_prev_pat = ov36_data.find(b"\x00\x99\x02\x1c\x38\x04\x09\x04", 0x3D000, 0x3F000)
    if dc_add_pat != -1 and ov36_data[dc_add_pat + 0x10 : dc_add_pat + 0x18] == b"\x02\x1c\x95\x42\x00\xd2\x2a\x1c":
        dc_add_hook_off = dc_add_pat + 0x0C
        dc_add_addr = dwc_base + qol_cursor
        dc_prev_addr = dc_add_addr + 4
        fn_dc_get_param = 0x0201CCF8 + delta
        fn_dc_calc_min_exp = 0x0201D5B4 + delta
        dc = bytearray()
        dc_ret_cap = 0x60
        dc_ret_cur = 0x62
        dc_uncapped = 0x66
        dc += b"\x32\x1c\x00\xe0"
        dc += b"\x22\x1c"
        dc += b"\xf0\xb5\x04\x1c\x0d\x1c\x16\x1c"
        dc += make_bl(dc_add_addr + len(dc), 0x020072FC)
        dc += b"\x00\x28"; dc += _b_cond_qol(dc, 0xD0, dc_uncapped)
        dc += b"\x2d\x21"
        dc += make_bl(dc_add_addr + len(dc), 0x02017A5C)
        dc += b"\x00\x28"; dc += _b_cond_qol(dc, 0xD0, dc_uncapped)
        dc += b"\xce\x21\x89\x00\x02\x31\x47\x5a"
        dc += b"\x00\x2f"; dc += _b_cond_qol(dc, 0xD0, dc_uncapped)
        dc += b"\x64\x2f"; dc += _b_cond_qol(dc, 0xDA, dc_uncapped)
        dc += b"\x30\x1c\x05\x21\x00\x22"
        dc += make_bl(dc_add_addr + len(dc), fn_dc_get_param)
        dc += b"\x01\xb4\x30\x1c\x6f\x21\x00\x22"
        dc += make_bl(dc_add_addr + len(dc), fn_dc_get_param)
        dc += b"\x01\x1c\x01\xbc\x3a\x1c"
        dc += make_bl(dc_add_addr + len(dc), fn_dc_calc_min_exp)
        dc += b"\x84\x42"; dc += _b_cond_qol(dc, 0xD2, dc_ret_cur)
        dc += b"\x61\x19"; dc += _b_cond_qol(dc, 0xD2, dc_ret_cap)
        dc += b"\x81\x42"; dc += _b_cond_qol(dc, 0xD2, dc_ret_cap)
        dc += b"\x08\x1c\xf0\xbd"
        assert len(dc) == dc_ret_cap
        dc += b"\xf0\xbd"
        assert len(dc) == dc_ret_cur
        dc += b"\x20\x1c\xf0\xbd"
        assert len(dc) == dc_uncapped
        dc += b"\x60\x19\x01\xd3\x00\x20\xc0\x43\xf0\xbd"
        assert _place_arm9_hook(dc) == dc_add_addr
        ov36_data[dc_add_hook_off : dc_add_hook_off + 4] = make_bl(ov36.ramAddress + dc_add_hook_off, dc_add_addr)
        if dc_prev_pat != -1 and ov36_data[dc_prev_pat - 6 : dc_prev_pat - 4] == b"\x01\x98":
            dc_prev_hook_off = dc_prev_pat - 4
            ov36_data[dc_prev_hook_off : dc_prev_hook_off + 4] = make_bl(ov36.ramAddress + dc_prev_hook_off, dc_prev_addr)
        modified_ov36 = True

    # HMAlwaysForgettable (ov142 + 0x501C: Move_IsHM -> always return 0)
    # Allows HM moves to be freely forgotten/overwritten in level-up, TM/HM, Move Reminder, and Move Tutor screens
    if 142 in ov_table:
        ov142 = ov_table[142]
        ov142_data = bytearray(ov142.data)
        if len(ov142_data) >= 0x5060 and ov142_data[0x501C:0x5020] == b"\x10\xb5\x04\x1c" and ov142_data[0x502E:0x5030] == b"\x46\x28":
            ov142_data[0x501C:0x5020] = b"\x00\x20\x70\x47"
            ov142.data = bytes(ov142_data)
            dirty_ovs.add(142)

    # SkipMoveConfirmationsHook (ov165 +0x44F2 & +0x4678, ov167 +0x1E99E, live-toggleable via var 16788)
    default_skip_move_conf = 1 if bool(options.get("skip_move_confirmations", options.get("skip_level_up_moves", False))) else 2
    smc_chk_addr = dwc_base + qol_cursor
    smc = bytearray()
    smc_use_def = 0x1E
    smc_chk_lbl = 0x20
    smc_ret0 = 0x28
    smc += b"\x0e\xb5"
    smc += make_bl(smc_chk_addr + len(smc), 0x020072FC)
    smc += b"\x00\x28"; smc += _b_cond_qol(smc, 0xD0, smc_use_def)
    smc += b"\x2d\x21"
    smc += make_bl(smc_chk_addr + len(smc), 0x02017A5C)
    smc += b"\x00\x28"; smc += _b_cond_qol(smc, 0xD0, smc_use_def)
    smc += b"\xca\x21\x89\x00\x40\x5a"
    smc += b"\x00\x28"; smc += _b_cond_qol(smc, 0xD1, smc_chk_lbl)
    assert len(smc) == smc_use_def
    smc += bytes([default_skip_move_conf, 0x20])
    assert len(smc) == smc_chk_lbl
    smc += b"\x01\x28"; smc += _b_cond_qol(smc, 0xD1, smc_ret0)
    smc += b"\x01\x20\x0e\xbd"
    assert len(smc) == smc_ret0
    smc += b"\x00\x20\x0e\xbd"
    assert len(smc) == 0x2C
    assert _place_arm9_hook(smc) == smc_chk_addr

    if 165 in ov_table:
        ov165 = ov_table[165]
        d165 = bytearray(ov165.data)
        mod_165 = False
        # Hook A: ov165 +0x44D2 (Keep old moves -> skip "Give up learning?" Yes/No #2 without double-freeing work)
        if len(d165) > 0x44D6 and d165[0x44D2:0x44D6] == make_bl(ov165.ramAddress + 0x44D2, ov165.ramAddress + 0x5FD8):
            ha_addr = dwc_base + qol_cursor
            ha = bytearray()
            ha_orig = 0x14
            ha_lit = 0x20
            ha += b"\x0f\xb5"
            ha += make_bl(ha_addr + len(ha), smc_chk_addr)
            ha += b"\x01\x28"; ha += _b_cond_qol(ha, 0xD1, ha_orig)
            ha += b"\x0f\xbc\x01\xb0\x34\x1c"
            ha += _ldr_lit_qol(ha, 3, ha_lit)
            ha += b"\x18\x47"
            assert len(ha) == ha_orig
            ha += b"\x0f\xbc"
            ha += _ldr_lit_qol(ha, 3, ha_lit + 4)
            ha += b"\x98\x47\x00\xbd\xc0\x46\xc0\x46"
            assert len(ha) == ha_lit
            ha += struct.pack("<2I", (ov165.ramAddress + 0x452C) | 1, (ov165.ramAddress + 0x5FD8) | 1)
            assert _place_arm9_hook(ha) == ha_addr
            d165[0x44D2:0x44D6] = make_bl(ov165.ramAddress + 0x44D2, ha_addr)
            mod_165 = True
        # Hook B: ov165 +0x4514 (Summary-cancel "Give up learning?" Yes/No #2 callback dispatcher)
        if len(d165) > 0x4518 and struct.unpack_from("<I", d165, 0x4514)[0] == ((ov165.ramAddress + 0x3DD4) | 1):
            hb_addr = dwc_base + qol_cursor
            hb = bytearray()
            hb_orig = 0x14
            hb_lit = 0x1C
            hb += b"\x03\xb5"
            hb += make_bl(hb_addr + len(hb), smc_chk_addr)
            hb += b"\x01\x28"; hb += _b_cond_qol(hb, 0xD1, hb_orig)
            hb += b"\x03\xbc\x0b\x1c\x0e\x21\x98\x47\x00\xbd"
            assert len(hb) == hb_orig
            hb += b"\x03\xbc"
            hb += _ldr_lit_qol(hb, 3, hb_lit)
            hb += b"\x98\x47\x00\xbd"
            assert len(hb) == hb_lit
            hb += ((ov165.ramAddress + 0x3DD4) | 1).to_bytes(4, "little")
            assert _place_arm9_hook(hb) == hb_addr
            struct.pack_into("<I", d165, 0x4514, hb_addr | 1)
            mod_165 = True
        if mod_165:
            ov165.data = bytes(d165)
            dirty_ovs.add(165)

    if 167 in ov_table:
        ov167 = ov_table[167]
        d167 = bytearray(ov167.data)
        # Hook C: ov167 +0x1E99E (Battle keep old moves -> skip "Give up learning?" Yes/No #2)
        if len(d167) > 0x1E9A2 and d167[0x1E99E:0x1E9A2] == b"\x0a\x20\x68\xe7":
            hc_addr = dwc_base + qol_cursor
            hc = bytearray()
            hc_orig = 0x0C
            hc_lit = 0x14
            hc += make_bl(hc_addr + len(hc), smc_chk_addr)
            hc += b"\x01\x28"; hc += _b_cond_qol(hc, 0xD1, hc_orig)
            hc += _ldr_lit_qol(hc, 3, hc_lit)
            hc += b"\x18\x47"
            assert len(hc) == hc_orig
            hc += b"\x0a\x20"
            hc += _ldr_lit_qol(hc, 3, hc_lit + 4)
            hc += b"\x18\x47\xc0\x46"
            assert len(hc) == hc_lit
            hc += struct.pack("<2I", (ov167.ramAddress + 0x1EAB6) | 1, (ov167.ramAddress + 0x1E874) | 1)
            assert _place_arm9_hook(hc) == hc_addr
            d167[0x1E99E:0x1E9A2] = make_bl(ov167.ramAddress + 0x1E99E, hc_addr)
            ov167.data = bytes(d167)
            dirty_ovs.add(167)

    # Auto-Scale Acquired Pokémon to Level Cap (var 16797), live-toggleable via var 16778 (1=on, 2=off)
    has_any_cap = int(options.get("level_cap_type", 0)) != 0
    if has_any_cap:
        hook_site_ram = 0x0201FD9A + delta
        hook_site_off = hook_site_ram - arm9_base
        fn_set_dirty = 0x0202015C + delta
        fn_get_param_as = 0x0201CCF8 + delta
        fn_set_param_as = 0x0201CD1C + delta
        fn_calc_min_exp_as = 0x0201D5B4 + delta
        fn_calc_stats_as = 0x0201D5F4 + delta
        expected_bl = make_bl(hook_site_ram, fn_set_dirty)
        if arm9[hook_site_off : hook_site_off + 4] == expected_bl:
            default_auto_scale = 1 if bool(options.get("auto_scale_acquired_pokemon", False)) else 2
            as_addr = dwc_base + qol_cursor
            as_code = bytearray()
            as_done = 0x9C
            as_lit = 0xA0

            as_code += b"\xf0\xb5\x04\x1c\x0d\x1c"
            as_code += make_bl(as_addr + len(as_code), fn_set_dirty)
            as_code += make_bl(as_addr + len(as_code), 0x020072FC)
            as_code += b"\x00\x28"; as_code += _b_cond_qol(as_code, 0xD0, as_done)
            as_code += b"\x2d\x21"
            as_code += make_bl(as_addr + len(as_code), 0x02017A5C)
            as_code += b"\x00\x28"; as_code += _b_cond_qol(as_code, 0xD0, as_done)
            as_code += b"\xc5\x21\x89\x00\x41\x5a"
            as_code += b"\x00\x29\x00\xd1"
            as_code += bytes([default_auto_scale, 0x21])
            as_code += b"\x01\x29"; as_code += _b_cond_qol(as_code, 0xD1, as_done)
            as_code += _ldr_lit_qol(as_code, 1, as_lit)
            as_code += b"\x41\x1a\x8c\x42"; as_code += _b_cond_qol(as_code, 0xD1, as_done)
            as_code += b"\xce\x21\x89\x00\x02\x31\x46\x5a"
            as_code += b"\x00\x2e"; as_code += _b_cond_qol(as_code, 0xD0, as_done)
            as_code += b"\x64\x2e"; as_code += _b_cond_qol(as_code, 0xD8, as_done)
            as_code += b"\xdc\x20\x68\x43\x24\x18\x08\x34"
            as_code += b"\x20\x1c\x3a\x21\x00\x22"
            as_code += make_bl(as_addr + len(as_code), fn_get_param_as)
            as_code += b"\x00\x28"; as_code += _b_cond_qol(as_code, 0xD1, as_done)
            as_code += b"\x20\x1c\x9e\x21\x00\x22"
            as_code += make_bl(as_addr + len(as_code), fn_get_param_as)
            as_code += b"\x00\x28"; as_code += _b_cond_qol(as_code, 0xD0, as_done)
            as_code += b"\xb0\x42"; as_code += _b_cond_qol(as_code, 0xDA, as_done)
            as_code += b"\x20\x1c\x05\x21\x00\x22"
            as_code += make_bl(as_addr + len(as_code), fn_get_param_as)
            as_code += b"\x07\x1c\x20\x1c\x6f\x21\x00\x22"
            as_code += make_bl(as_addr + len(as_code), fn_get_param_as)
            as_code += b"\x01\x1c\x38\x1c\x32\x1c"
            as_code += make_bl(as_addr + len(as_code), fn_calc_min_exp_as)
            as_code += b"\x02\x1c\x20\x1c\x08\x21"
            as_code += make_bl(as_addr + len(as_code), fn_set_param_as)
            as_code += b"\x20\x1c"
            as_code += make_bl(as_addr + len(as_code), fn_calc_stats_as)
            assert len(as_code) == as_done
            as_code += b"\xf0\xbd\xc0\x46"
            assert len(as_code) == as_lit
            as_code += (0x00007100).to_bytes(4, "little")
            assert _place_arm9_hook(as_code) == as_addr
            arm9[hook_site_off : hook_site_off + 4] = make_bl(hook_site_ram, as_addr)

    # Fast Saving:
    fs_delta = 0x2C if is_white2 else 0
    fs_cap_ram = 0x0203B88C + fs_delta
    fs_cap_off = fs_cap_ram - arm9_base
    if arm9[fs_cap_off : fs_cap_off + 2] == b"\xc0\x02":
        arm9[fs_cap_off : fs_cap_off + 2] = b"\x80\x04"

    fs_read_sync_off = (0x0203C028 + fs_delta) - arm9_base
    if arm9[fs_read_sync_off : fs_read_sync_off + 4] == b"\x01\x21\x01\x91":
        arm9[fs_read_sync_off : fs_read_sync_off + 2] = b"\x00\x21"

    fs_sync_off = (0x0203C0E2 + fs_delta) - arm9_base
    if arm9[fs_sync_off : fs_sync_off + 4] == b"\x01\x20\x01\x90":
        arm9[fs_sync_off : fs_sync_off + 2] = b"\x00\x20"

    fs_noverify_off = (0x0203C0EE + fs_delta) - arm9_base
    if arm9[fs_noverify_off : fs_noverify_off + 4] == b"\x02\x20\x04\x90":
        arm9[fs_noverify_off : fs_noverify_off + 2] = b"\x01\x20"

    # Direct ARM9 IR-cart SPI Flash Page Write hook at StartCardWriteAsync's CARDi_Request call (0x0203C0FA)
    fs_spi_call_ram = 0x0203C0FA + fs_delta
    fs_spi_call_off = fs_spi_call_ram - arm9_base
    fn_cardi_req = 0x0206F80C + (0x2C if is_white2 else 0)
    # Locate CARDi_Request target dynamically by decoding the existing bl at 0x0203C0FA + fs_delta
    _spi_h1, _spi_h2 = struct.unpack_from("<HH", arm9, fs_spi_call_off)
    if (_spi_h1 & 0xF800) == 0xF000 and (_spi_h2 & 0xF800) == 0xF800:
        spi_addr = dwc_base + qol_cursor
        spi = bytearray()
        # Note: CARDi_RequestStreamCommand(r0=ram_src, r1=flash_dst, r2=len, r3=cb) for write (req_type=7)
        spi += b"\xf0\xb5\x83\xb0"
        spi += b"\x0c\x1c\x05\x1c"
        spi += b"\x02\x92\x00\x93"
        # Load r7 = 0x040001A0 from literal pool (placeholder patched below)
        _lit_ldr_off = len(spi)
        spi += b"\x00\x4f"
        # Save EXMEMCNT ([r7,#0x64]) -> [sp,#4], clear bit 11 (0x0800) so ARM9 owns SPI Flash
        spi += b"\x64\x21\x78\x5a"
        spi += b"\x01\x90"
        spi += b"\x08\x22\x12\x02"
        spi += b"\x90\x43\x78\x52"
        # Precompute r2 = 0xA040 (HoldCS), r3 = 0xA000 (ReleaseCS)
        spi += b"\xa0\x22\x12\x02"
        spi += b"\x13\x1c\x40\x32"
        # Main page_loop:
        _page_loop = len(spi)
        spi += b"\x02\x9e\x00\x2e"
        _beq_done = len(spi)
        spi += b"\x00\xd0"
        # chunk = min(rem, 256 - (dst & 0xFF))
        spi += b"\x20\x06\x00\x0e"
        spi += b"\x01\x21\x09\x02"
        spi += b"\x09\x1a"
        spi += b"\x8e\x42\x00\xd9"
        spi += b"\x0e\x1c"
        spi += b"\x02\x98\x80\x1b\x02\x90"
        # Record bl spi_xfer sites to patch once spi_xfer offset is known
        _xfer_calls: list[int] = []
        def _emit_xfer_call() -> None:
            _xfer_calls.append(len(spi))
            spi.extend(b"\x00\x00\x00\x00")
        # WREN (0x06): AUXSPICNT=0xA040 -> 0x00 -> AUXSPICNT=0xA000 -> 0x06 -> AUXSPICNT=0x0000
        spi += b"\x3a\x80\x00\x20"; _emit_xfer_call()
        spi += b"\x3b\x80\x06\x20"; _emit_xfer_call()
        spi += b"\x00\x20\x38\x80"
        # Page Write (0x0A) + 24-bit BE addr + chunk data bytes -> AUXSPICNT=0x0000
        spi += b"\x3a\x80\x00\x20"; _emit_xfer_call()
        spi += b"\x0a\x20"; _emit_xfer_call()
        spi += b"\x20\x0c"; _emit_xfer_call()
        spi += b"\x20\x0a"; _emit_xfer_call()
        spi += b"\x20\x1c"; _emit_xfer_call()
        spi += b"\xa4\x19"
        _byte_loop = len(spi)
        spi += b"\x01\x2e\x00\xd1"
        spi += b"\x3b\x80"
        spi += b"\x28\x78\x01\x35"; _emit_xfer_call()
        spi += b"\x76\x1e"
        spi += _b_cond_qol(spi, 0xD1, _byte_loop)
        spi += b"\x00\x20\x38\x80"
        # Poll RDSR (0x05) until WIP (bit 0) == 0 (capped at 4096 polls) -> AUXSPICNT=0x0000
        spi += b"\x3a\x80\x00\x20"; _emit_xfer_call()
        spi += b"\x05\x20"; _emit_xfer_call()
        spi += b"\x01\x26\x36\x03"
        _poll_wip = len(spi)
        spi += b"\x00\x20"; _emit_xfer_call()
        spi += b"\x40\x08\x01\xd3"
        spi += b"\x76\x1e"
        spi += _b_cond_qol(spi, 0xD1, _poll_wip)
        spi += b"\x3b\x80\x00\x20"; _emit_xfer_call()
        spi += b"\x00\x20\x38\x80"
        spi += _b_uncond_qol(spi, _page_loop)
        # done: restore EXMEMCNT, call CardCallback (r3), return 1
        _done = len(spi)
        spi[_beq_done : _beq_done + 2] = _b_cond_qol(spi[:_beq_done], 0xD0, _done)
        spi += b"\x01\x98\x64\x21\x78\x52"
        spi += b"\x00\x9b\x00\x2b\x00\xd0\x98\x47"
        spi += b"\x01\x20\x03\xb0\xf0\xbd"
        # Local spi_xfer subroutine (r0=byte, r7=0x040001A0; clobbers r1; preserves r2-r6)
        # Uses 16-bit strh/ldrh on REG_AUXSPIDATA ([r7,#2]) as required by NDS hardware & MelonDS
        _spi_xfer = len(spi)
        spi += b"\x00\x06\x00\x0e"
        spi += b"\x78\x80"
        spi += b"\x39\x88\x09\x06\xfc\xd4"
        spi += b"\x78\x88\x70\x47"
        for _xc in _xfer_calls:
            spi[_xc : _xc + 4] = make_bl(spi_addr + _xc, spi_addr + _spi_xfer)
        if len(spi) % 4 != 0:
            spi += b"\xc0\x46"
        _lit_off = len(spi)
        spi[_lit_ldr_off : _lit_ldr_off + 2] = _ldr_lit_qol(spi[:_lit_ldr_off], 7, _lit_off)
        spi += (0x040001A0).to_bytes(4, "little")      # REG_AUXSPICNT
        assert _place_arm9_hook(spi) == spi_addr
        arm9[fs_spi_call_off : fs_spi_call_off + 4] = make_bl(fs_spi_call_ram, spi_addr)

    fn_poll_save_inner = 0x0203B9BC + fs_delta
    fs_hook_sites = [
        0x0203AEE0 + fs_delta,
        0x0203AF52 + fs_delta,
        0x0203AF88 + fs_delta,
        0x0203AFCC + fs_delta,
        0x0203AFEC + fs_delta,
    ]
    matched_fs_sites = [
        ram for ram in fs_hook_sites
        if arm9[ram - arm9_base : ram - arm9_base + 4] == make_bl(ram, fn_poll_save_inner)
    ]
    if matched_fs_sites:
        fs_addr = dwc_base + qol_cursor
        fs_code = bytearray()
        fs_code += b"\x70\xb5\x04\x1c\x0d\x1c"
        fs_code += b"\x01\x26\xb6\x03"
        fs_code += b"\x20\x1c\x29\x1c"
        fs_code += make_bl(fs_addr + len(fs_code), fn_poll_save_inner)
        fs_code += b"\x02\x28\x01\xda"
        fs_code += b"\x76\x1e\xf7\xd1"
        fs_code += b"\x70\xbd\xc0\x46"
        assert len(fs_code) == 0x1E
        fs_code += b"\xc0\x46"                                          # 4-byte align to 0x20
        assert _place_arm9_hook(fs_code) == fs_addr
        for ram in matched_fs_sites:
            off = ram - arm9_base
            arm9[off : off + 4] = make_bl(ram, fs_addr)

    # Skip the X-Menu Save "Would you like to save the game? yes / no" confirmation in ov12 (state 1 -> state 2)
    if 12 in ov_table:
        ov12_sv = ov_table[12]
        ov12_sv_data = bytearray(ov12_sv.data)
        if len(ov12_sv_data) > 0x1385A and ov12_sv_data[0x13854:0x1385A] == b"\x02\x20\xb7\xe7\x02\x21":
            ov12_sv_data[0x13854:0x13856] = b"\x05\x20"
            ov12_sv.data = bytes(ov12_sv_data)
            dirty_ovs.add(12)

    if ov36 is not None and len(ov36_data) >= 0xF3A0:
        if (
            ov36_data[0xF1E2:0xF1E4] == b"\x19\x21"
            and ov36_data[0xF1EA:0xF1EC] == b"\x00\x21"
            and ov36_data[0xF386:0xF38A] == b"\xff\xf7\x3b\xfe"
            and int.from_bytes(ov36_data[0xF398:0xF39C], "little") == (ov36.ramAddress + 0xF2CD)
        ):
            ov36_data[0xF1E2:0xF1E4] = b"\x1c\x21"
            ov36_data[0xF1EA:0xF1EC] = b"\x01\x21"
            ov36_data[0xF386:0xF38A] = make_bl(ov36.ramAddress + 0xF386, ov36.ramAddress + 0xDD48)
            ov36_data[0xF398:0xF39C] = (ov36.ramAddress + 0xF265).to_bytes(4, "little")             # > FieldStartSave state
            modified_ov36 = True

    # Skip Evolution (live-toggleable via QoL bit 13 in var 16787):
    if 284 in ov_table:
        ov284_se = ov_table[284]
        ov284_se_data = bytearray(ov284_se.data)
        if len(ov284_se_data) >= 0x0310 and ov284_se_data[0x0302:0x0304] == b"\x00\x20":
            _eh1 = int.from_bytes(ov284_se_data[0x02E8:0x02EA], "little")
            _eh2 = int.from_bytes(ov284_se_data[0x02EA:0x02EC], "little")
            if (_eh1 & 0xF800) == 0xF000 and (_eh2 & 0xF800) == 0xF800:
                fn_spr_hide = 0x0201ADA8 if is_white2 else 0x0201AD7C
                fn_spr_show = 0x0201ADB8 if is_white2 else 0x0201AD8C
                fn_spr_play = 0x0201AD54 if is_white2 else 0x0201AD28
                se_addr = dwc_base + qol_cursor
                sec = bytearray()
                sec += b"\x21\xb5\x05\x1c\x0d\x20"
                sec += make_bl(se_addr + len(sec), qol_bit_addr)
                sec += b"\x00\x28\x17\xd0"
                # Hide pre-evo sprite ([r5,#0x50])
                sec += b"\x28\x6d\x00\x28\x01\xd0"
                sec += make_bl(se_addr + len(sec), fn_spr_hide)
                # Show & play evolved sprite ([r5,#0x54]), set active index [r5,#0x48]=1
                sec += b"\x68\x6d\x00\x28\x07\xd0"
                sec += make_bl(se_addr + len(sec), fn_spr_show)
                sec += b"\x68\x6d"
                sec += make_bl(se_addr + len(sec), fn_spr_play)
                sec += b"\x01\x20\x48\x21\x68\x54"
                # Advance SoundState=5, State=9, jump to ov284 + 0x0302
                sec += b"\x05\x20\x20\x63\x09\x20\xa0\x62"
                sec += b"\x21\xbc\x02\xbc\x16\x31\x08\x47"
                # Vanilla StartEvoAnim (+0x3E)
                sec += b"\x21\xbc\x01\x21\x41\x62\x00\xbd"
                assert len(sec) == 0x46
                sec += b"\xc0\x46"
                assert _place_arm9_hook(sec) == se_addr
                ov284_se_data[0x02E8:0x02EC] = make_bl(ov284_se.ramAddress + 0x02E8, se_addr)
                ov284_se.data = bytes(ov284_se_data)
                dirty_ovs.add(284)

    # Dynamic Auto Dowsing (var 16815, work_sub_off=0x5E):
    auto_dowsing_enabled = bool(options.get("auto_dowsing", options.get("perma_dowsing_machine", False)))
    pda_addr = dwc_base + qol_cursor
    pda = bytearray()
    pda += b"\x00\xb5\x5e\x20" + (b"\x01\x21" if auto_dowsing_enabled else b"\x00\x21")
    pda += make_bl(pda_addr + len(pda), helper_addr)
    pda += b"\x00\x28\x0f\xd0"
    pda += make_bl(pda_addr + len(pda), 0x020072FC)
    pda += b"\x00\x28\x0b\xd0\x19\x21"
    pda += make_bl(pda_addr + len(pda), 0x02007448)  # SaveControl_GetBlock(sc, 0x19 = MyItem/Bag)
    pda += b"\x00\x28\x06\xd0\x04\x49"
    pda += make_bl(pda_addr + len(pda), 0x02008538)  # MyItem_GetItemQuantity(bag, 0x01D7)
    pda += b"\x00\x28\x01\xd0\x01\x20\x00\xbd\x00\x20\x00\xbd\xc0\x46"
    pda += (0x000001D7).to_bytes(4, "little")
    assert len(pda) == 0x38
    assert _place_arm9_hook(pda) == pda_addr

    # ov36 FieldSubscreen_GetIDForChange & FieldSubscreen_Update hooks
    if len(ov36_data) >= 0x18ED0:
        sid_addr = dwc_base + qol_cursor
        sid = bytearray()
        sid += b"\x03\xb5\x00\x29\x01\xd0\x05\x29\x06\xd1"
        sid += make_bl(sid_addr + len(sid), pda_addr)
        sid += b"\x00\x28\x02\xd0\x06\xbc\x06\x20\x00\xbd"
        sid += b"\x03\xbc\x01\x4b\x98\x47\x00\xbd"
        sid += ((ov36.ramAddress + 0x18E10) | 1).to_bytes(4, "little")
        assert len(sid) == 0x24
        assert _place_arm9_hook(sid) == sid_addr
        for _call_off in (0x18BC0, 0x18E70, 0x18E80, 0x18EC0):
            ov36_data[_call_off : _call_off + 4] = make_bl(ov36.ramAddress + _call_off, sid_addr)

    # Route 5 Charles (2656/2657) & Route 4 Colress (2658/2659) dynamic on-load dual-entity hook
    ew_chk_bl_addr = 0x020191B0 + delta
    ew_chk_bl_off = ew_chk_bl_addr - arm9_base
    ew_get_addr = 0x0201924C + delta
    if arm9[ew_chk_bl_off : ew_chk_bl_off + 4] == make_bl(ew_chk_bl_addr, ew_get_addr):
        r5_addr = dwc_base + qol_cursor
        r4_y_mid = 575 if is_white2 else 581
        gsys_ptr = 0x02141134 if is_white2 else 0x021410F4

        def _r5_imm8(from_off: int, target_off: int) -> int:
            diff = target_off - ((from_off + 4) & ~3)
            assert diff >= 0 and diff % 4 == 0 and diff // 4 < 256
            return diff // 4

        def _r5_bcond(from_off: int, target_off: int, cond: int) -> bytes:
            diff = (target_off - (from_off + 4)) // 2
            assert -128 <= diff <= 127
            return struct.pack("<bB", diff, 0xD0 | cond)

        def _r5_buncond(from_off: int, target_off: int) -> bytes:
            diff = (target_off - (from_off + 4)) // 2
            assert -1024 <= diff <= 1023
            return (0xE000 | (diff & 0x7FF)).to_bytes(2, "little")

        # Offsets of code targets and 4-byte-aligned literal pool
        off_ret_inv = 0x34
        off_r4 = 0x3A
        off_ret_r2 = 0x64
        off_ret_1 = 0x68
        pool = 0x6C
        r5c = bytearray()
        r5c += bytes([_r5_imm8(len(r5c), pool + 0), 0x4A])
        r5c += b"\x8a\x1a\x03\x2a"
        r5c += _r5_bcond(len(r5c), 0x0C, 9)
        r5c += bytes([_r5_imm8(len(r5c), pool + 4), 0x4B])
        r5c += b"\x18\x47"
        r5c += b"\x02\x2a"
        r5c += _r5_bcond(len(r5c), off_r4, 2)
        r5c += bytes([_r5_imm8(len(r5c), pool + 8), 0x4B])
        r5c += b"\xc3\x5c\xdb\x07"
        r5c += _r5_bcond(len(r5c), off_ret_1, 1)
        r5c += bytes([_r5_imm8(len(r5c), pool + 12), 0x4B])
        r5c += b"\x1b\x68\x00\x2b"
        r5c += _r5_bcond(len(r5c), off_ret_r2, 0)
        r5c += b"\xdb\x69\x00\x2b"
        r5c += _r5_bcond(len(r5c), off_ret_r2, 0)
        # PlayerState = GameData + 0x114; X is at PlayerState + 0x04
        r5c += b"\xff\x33\x15\x33\x5b\x68\x1b\x0c"
        r5c += bytes([_r5_imm8(len(r5c), pool + 16), 0x48])
        r5c += b"\x83\x42"
        r5c += _r5_bcond(len(r5c), off_ret_r2, 2)
        assert len(r5c) == off_ret_inv
        r5c += b"\x01\x20\x50\x40\x38\xbd"
        assert len(r5c) == off_r4
        r5c += b"\x92\x1e"
        r5c += bytes([_r5_imm8(len(r5c), pool + 20), 0x4B])
        r5c += b"\xc3\x5c\x20\x21\x0b\x42"
        r5c += _r5_bcond(len(r5c), off_ret_1, 1)
        r5c += bytes([_r5_imm8(len(r5c), pool + 12), 0x4B])
        r5c += b"\x1b\x68\x00\x2b"
        r5c += _r5_bcond(len(r5c), off_ret_r2, 0)
        r5c += b"\xdb\x69\x00\x2b"
        r5c += _r5_bcond(len(r5c), off_ret_r2, 0)
        # PlayerState = GameData + 0x114; Z is at PlayerState + 0x0C
        r5c += b"\xff\x33\x15\x33\xdb\x68\x1b\x0c"
        r5c += bytes([_r5_imm8(len(r5c), pool + 24), 0x48])
        r5c += b"\x83\x42"
        r5c += _r5_bcond(len(r5c), off_ret_r2, 2)
        r5c += _r5_buncond(len(r5c), off_ret_inv)
        assert len(r5c) == off_ret_r2
        r5c += b"\x10\x1c\x38\xbd"
        assert len(r5c) == off_ret_1
        r5c += b"\x01\x20\x38\xbd"
        assert len(r5c) == pool
        r5c += struct.pack("<7I", 2656, ew_get_addr | 1, 0x03BD, gsys_ptr, 340, 0x03BC, r4_y_mid)
        assert len(r5c) == 0x88
        assert _place_arm9_hook(r5c) == r5_addr
        # Expand GetIndexOfObjID (0x0200FE34 in B2 & W2) upper bound for 0x2000+ custom models
        obj_idx_off = 0x0200FE5A - arm9_base
        if arm9[obj_idx_off : obj_idx_off + 2] == b"\x0b\x31":
            arm9[obj_idx_off] = 0x30

        arm9[ew_chk_bl_off : ew_chk_bl_off + 4] = make_bl(ew_chk_bl_addr, r5_addr)

    if len(ov36_data) >= 0x18ED0:

        sup_addr = dwc_base + qol_cursor
        sup = bytearray()
        sup += b"\x10\xb5\x04\x1c\xa1\x68\x00\x29\x20\xd1\x21\x68\x06\x29\x0c\xd0\x00\x29\x01\xd0\x05\x29\x19\xd1"
        sup += make_bl(sup_addr + len(sup), pda_addr)
        sup += b"\x00\x28\x15\xd0\x20\x1c\x06\x21\x0b\x4b\x98\x47\x10\xe0"
        sup += make_bl(sup_addr + len(sup), 0x020072FC)
        sup += b"\x00\x28\x0c\xd0"
        sup += make_bl(sup_addr + len(sup), 0x02017A5C)
        sup += b"\x00\x28\x08\xd0\x08\x49\x42\x5a\x01\x2a\x04\xd1\x00\x22\x42\x52\x20\x1c\x05\x21\xeb\xe7"
        sup += b"\x20\x1c\x02\x4b\x98\x47\x10\xbd"
        sup += ((ov36.ramAddress + 0x18E6C) | 1).to_bytes(4, "little")
        sup += ((ov36.ramAddress + 0x18C30) | 1).to_bytes(4, "little")
        sup += (0x00000360).to_bytes(4, "little")  # var 16816 (1-shot dismiss flag set by APtransceiver)
        assert len(sup) == 0x60
        assert _place_arm9_hook(sup) == sup_addr
        ov36_data[0x0A22:0x0A26] = make_bl(ov36.ramAddress + 0x0A22, sup_addr)

        # Allow X-menu to open while Auto Dowsing is active (grid + rail maps)
        xmenu_addr = dwc_base + qol_cursor
        xmenu = bytearray()
        xmenu += b"\x10\xb5\x04\x1c"
        xmenu += make_bl(xmenu_addr + len(xmenu), pda_addr)
        xmenu += b"\x00\x28\x01\xd0\x05\x20\x10\xbd\x20\x68\x10\xbd"
        assert len(xmenu) == 0x14
        assert _place_arm9_hook(xmenu) == xmenu_addr
        for _xm_off in (0x021D6, 0x0263E):
            if ov36_data[_xm_off + 4 : _xm_off + 6] == b"\x06\x28":
                ov36_data[_xm_off : _xm_off + 4] = make_bl(ov36.ramAddress + _xm_off, xmenu_addr)
        modified_ov36 = True

    # ov86 Dowsing_Init + Dowsing_UpdateButton hooks (hide exit button on init + update so it never flashes)
    if 86 in ov_table:
        ov86 = ov_table[86]
        ov86_data = bytearray(ov86.data)
        if len(ov86_data) >= 0xB60:
            dbtn_addr = dwc_base + qol_cursor
            dbtn = bytearray()
            dbtn += b"\x30\xb5\x04\x1c"
            dbtn += make_bl(dbtn_addr + len(dbtn), pda_addr)
            dbtn += b"\x05\x1c\x60\x6a\x01\x21\x69\x40"
            dbtn += make_bl(dbtn_addr + len(dbtn), 0x0204C124 + delta)
            dbtn += b"\x00\x2d\x02\xd1\x20\x1c\x01\x4b\x98\x47\x30\xbd"
            dbtn += ((ov86.ramAddress + 0xB54) | 1).to_bytes(4, "little")
            assert len(dbtn) == 0x24
            assert _place_arm9_hook(dbtn) == dbtn_addr
            ov86_data[0x626:0x62A] = make_bl(ov86.ramAddress + 0x626, dbtn_addr)

            if ov86_data[0xAF8:0xAFC] == b"\x68\x62\x01\x21":
                dinit_addr = dwc_base + qol_cursor
                dinit = bytearray()
                dinit += b"\x10\xb5\x04\x1c"
                dinit += make_bl(dinit_addr + len(dinit), pda_addr)
                dinit += b"\x01\x21\x41\x40\x20\x1c"
                dinit += make_bl(dinit_addr + len(dinit), 0x0204C124 + delta)
                dinit += b"\x10\xbd\xc0\x46\xc0\x46"
                assert len(dinit) == 0x18
                assert _place_arm9_hook(dinit) == dinit_addr
                ov86_data[0xAFC:0xB00] = make_bl(ov86.ramAddress + 0xAFC, dinit_addr)

            ov86.data = bytes(ov86_data)
            dirty_ovs.add(86)

    # ov142 FindItemUseTableIndex hook (treat Dowsing MCHN as unusable in Bag while Auto Dowsing is active)
    if 142 in ov_table:
        ov142 = ov_table[142]
        ov142_data = bytearray(ov142.data)
        if len(ov142_data) >= 0xCF0 and ov142_data[0xCDC:0xCE0] == make_bl(ov142.ramAddress + 0xCDC, ov142.ramAddress + 0xBE0):
            bdows_addr = dwc_base + qol_cursor
            bdows = bytearray()
            bdows += b"\x10\xb5\x04\x1c\x06\x49\x8c\x42\x06\xd1"
            bdows += make_bl(bdows_addr + len(bdows), pda_addr)
            bdows += b"\x00\x28\x02\xd0\x00\x20\xc0\x43\x10\xbd\x20\x1c\x02\x4b\x98\x47\x10\xbd"
            bdows += (0x000001D7).to_bytes(4, "little")
            bdows += ((ov142.ramAddress + 0xBE0) | 1).to_bytes(4, "little")
            assert len(bdows) == 0x28
            assert _place_arm9_hook(bdows) == bdows_addr
            ov142_data[0xCDC:0xCE0] = make_bl(ov142.ramAddress + 0xCDC, bdows_addr)
            if ov142_data[0xCEA:0xCEE] == make_bl(ov142.ramAddress + 0xCEA, ov142.ramAddress + 0xBE0):
                ov142_data[0xCEA:0xCEE] = make_bl(ov142.ramAddress + 0xCEA, bdows_addr)
            ov142.data = bytes(ov142_data)
            dirty_ovs.add(142)

    # ov12 EventFieldToggleDowsing_Callback hook (disable Y-button toggle while Auto Dowsing is active)
    if 12 in ov_table:
        ov12_dm = ov_table[12]
        ov12_dm_data = bytearray(ov12_dm.data)
        if len(ov12_dm_data) >= 0xEE7C and ov12_dm_data[0xEE78:0xEE7C] == ((ov12_dm.ramAddress + 0xEE34) | 1).to_bytes(4, "little"):
            ydows_addr = dwc_base + qol_cursor
            ydows = bytearray()
            ydows += b"\x07\xb5"
            ydows += make_bl(ydows_addr + len(ydows), pda_addr)
            ydows += b"\x00\x28\x02\xd0\x0e\xbc\x01\x20\x00\xbd\x07\xbc\x01\x4b\x98\x47\x00\xbd"
            ydows += ((ov12_dm.ramAddress + 0xEE34) | 1).to_bytes(4, "little")
            assert len(ydows) == 0x1C
            assert _place_arm9_hook(ydows) == ydows_addr
            ov12_dm_data[0xEE78:0xEE7C] = (ydows_addr | 1).to_bytes(4, "little")
            ov12_dm.data = bytes(ov12_dm_data)
            dirty_ovs.add(12)

    if modified_ov36:
        ov36.data = bytes(ov36_data)
        dirty_ovs.add(36)

    if 302 in ov_table:
        ov302 = ov_table[302]
        ov302_data = bytearray(ov302.data)
        modified_ov302 = False

        # Pokedexcommon_createlist return patch: ldr r0, [sp, #4] -> adds r0, r7, #0
        ret_pat = b"\x02\x99\x00\x98\x01\x60\x01\x98\x03\xb0\xf0\xbd"
        ret_idx = ov302_data.find(ret_pat)
        if ret_idx != -1:
            ov302_data[ret_idx + 6 : ret_idx + 8] = b"\x38\x1c"
            modified_ov302 = True

        # Pokedexcommon_getconditions patch: unconditionally set conditions[0..2] = 1 and return
        cond_pat = b"\x70\xb5\x08\x4e\x05\x1c\x0c\x1c\x01\x20"
        cond_idx = ov302_data.find(cond_pat)
        if cond_idx != -1:
            ov302_data[cond_idx : cond_idx + 10] = b"\x01\x21\x01\x60\x41\x60\x81\x60\x70\x47"
            modified_ov302 = True

        if modified_ov302:
            ov302.data = bytes(ov302_data)
            dirty_ovs.add(302)

    # ov132 (Dragonspiral Tower Top stone release cutscene) version check;
    # Replace BL GetGameVersion (0x02015878) at ov132+0x22 with a self-contained hook
    # reading EventWork var 16789 (0x4195 -> EventWork+0x32A): returns 22 (Light Stone /
    # a/3/0/6[4]) or 23 (Dark Stone / a/3/0/6[5]) if set, else falls back to GetGameVersion().
    if 132 in ov_table:
        ov132 = ov_table[132]
        ov132_data = bytearray(ov132.data)
        if len(ov132_data) >= 0x28 and ov132_data[0x22:0x26] == make_bl(ov132.ramAddress + 0x22, 0x02015878):
            dt9_ver_addr = dwc_base + qol_cursor
            dt9 = bytearray()
            dt9 += b"\x00\xb5"
            dt9 += make_bl(dt9_ver_addr + len(dt9), 0x020072FC)
            dt9 += b"\x00\x28\x0c\xd0"
            dt9 += b"\x2d\x21"
            dt9 += make_bl(dt9_ver_addr + len(dt9), 0x02017A5C)
            dt9 += b"\x00\x28\x07\xd0"
            dt9 += b"\xca\x21\x89\x00\x02\x31\x40\x5a"
            dt9 += b"\x16\x28\x03\xd0"
            dt9 += b"\x17\x28\x01\xd0"
            dt9 += make_bl(dt9_ver_addr + len(dt9), 0x02015878)
            dt9 += b"\x00\xbd\xc0\x46"
            assert len(dt9) == 0x2C
            assert _place_arm9_hook(dt9) == dt9_ver_addr
            ov132_data[0x22:0x26] = make_bl(ov132.ramAddress + 0x22, dt9_ver_addr)
            ov132.data = bytes(ov132_data)
            dirty_ovs.add(132)

    if dirty_ovs:
        for _oid in sorted(dirty_ovs):
            _ov = ov_table[_oid]
            rom.files[_ov.fileID] = _ov.save(compress=_ov.compressed)
        rom.arm9OverlayTable = saveOverlayTable(ov_table)

    if is_fast_hm:
        try:
            from .patch.script_editing import disassemble, assemble, Line
        except (ImportError, ValueError):
            from patch.script_editing import disassemble, assemble, Line
        a056 = NARC(rom.getFileByName("a/0/5/6"))
        sf1243 = disassemble(a056.files[1243])
        new_lines: list[Line] = []
        skip_until: str | None = None
        for l in sf1243.lines:
            lbl = l.parts[0] if l.type == "label" and l.parts else None
            if skip_until is not None:
                if lbl == skip_until:
                    skip_until = None
                else:
                    continue

            if lbl == "scr0":
                # Strength: check HM04 (423) in bag or strength (70) in party, skip yes/no prompt
                new_lines.extend([
                    l,
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["FlagGet", 2404, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl1_1"]),
                    Line("command", ["VMCall", "sub9"]),
                    Line("command", ["VMJump", "lbl1_3"]),
                    Line("label", ["lbl1_1"]),
                    Line("command", ["CheckItemBagNumber", 423, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl1_2"]),
                    Line("command", ["PokePartyHasMoveAny", 32784, 70]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 6]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl1_2"]),
                    Line("command", ["VMCall", "sub8"]),
                    Line("command", ["VMJump", "lbl1_3"]),
                    Line("label", ["lbl1_2"]),
                    Line("command", ["VMCall", "sub4"]),
                    Line("label", ["lbl1_3"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                skip_until = "sub9"
            elif lbl == "sub4":
                # Strength effect without PlayHMCutInEffect (safe when used from bag with party index 6)
                new_lines.extend([
                    l,
                    Line("command", ["FlagSet", 2404]),
                    Line("command", ["BroadcastGameBeacon", 1, 70, 0]),
                    Line("command", ["MsgSystem", 11, 2]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgSystemClose"]),
                    Line("command", ["VMReturn"]),
                ])
                skip_until = "scr1"
            elif lbl == "scr2":
                # Surf water interaction: check HM03 (422) in bag or surf (57) in party, check partner flag 2406
                new_lines.extend([
                    l,
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["CheckItemBagNumber", 422, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl3_14"]),
                    Line("command", ["PokePartyHasMoveAny", 32784, 57]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 6]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl3_14"]),
                    Line("command", ["VMJump", "lbl3_16"]),
                    Line("label", ["lbl3_14"]),
                    Line("command", ["StackPushFlag", 2406]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl3_15"]),
                    Line("command", ["WordSetMoveName", 0, 57]),
                    Line("command", ["VMCall", "sub18"]),
                    Line("command", ["VMJump", "lbl3_16"]),
                    Line("label", ["lbl3_15"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["VMCall", "sub17"]),
                    Line("label", ["lbl3_16"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                skip_until = "sub17"
            elif lbl == "sub17":
                # Sub17: surf
                new_lines.extend([
                    l,
                    Line("command", ["PlayerSetSpecialSequence", 1]),
                    Line("command", ["SurfAnimation"]),
                    Line("command", ["BroadcastGameBeacon", 1, 57, 0]),
                    Line("command", ["VMReturn"]),
                ])
                skip_until = "scr3"
            elif lbl == "scr3":
                # Scr3: party menu surf
                new_lines.extend([
                    l,
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlayerSetSpecialSequence", 1]),
                    Line("command", ["SurfAnimation"]),
                    Line("command", ["BroadcastGameBeacon", 1, 57, 0]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                skip_until = "scr4"
            elif lbl == "scr4":
                # Cut: check HM01 (420) in bag or cut (15) in party, skip yes/no prompt
                new_lines.extend([
                    l,
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["CheckItemBagNumber", 420, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl5_22"]),
                    Line("command", ["PokePartyHasMoveAny", 32784, 15]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 6]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl5_22"]),
                    Line("command", ["VMCall", "sub26"]),
                    Line("command", ["VMJump", "lbl5_25"]),
                    Line("label", ["lbl5_22"]),
                    Line("command", ["VMCall", "sub24"]),
                    Line("label", ["lbl5_25"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                skip_until = "sub26"
            elif lbl == "sub24":
                # Cut effect without PlayHMCutInEffect
                new_lines.extend([
                    l,
                    Line("command", ["SpecialAnimation2"]),
                    Line("command", ["BroadcastGameBeacon", 1, 15, 0]),
                    Line("command", ["VMSleep", 3]),
                    Line("command", ["ActorDelete", 32785]),
                    Line("command", ["PlaySound", 1651]),
                    Line("command", ["VMSleep", 1]),
                    Line("command", ["VMReturn"]),
                ])
                skip_until = "scr5"
            elif lbl == "scr6":
                # Waterfall: check HM05 (424) in bag or waterfall (127) in party, skip yes/no prompt
                new_lines.extend([
                    l,
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["PlaySound", 1351]),
                    Line("command", ["CheckItemBagNumber", 424, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl7_30"]),
                    Line("command", ["PokePartyHasMoveAny", 32784, 127]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 6]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl7_30"]),
                    Line("command", ["VMCall", "sub34"]),
                    Line("command", ["VMJump", "lbl7_32"]),
                    Line("label", ["lbl7_30"]),
                    Line("command", ["StackPushFlag", 2406]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl7_31"]),
                    Line("command", ["WordSetMoveName", 0, 127]),
                    Line("command", ["VMCall", "sub18"]),
                    Line("command", ["VMJump", "lbl7_32"]),
                    Line("label", ["lbl7_31"]),
                    Line("command", ["VMCall", "sub33"]),
                    Line("label", ["lbl7_32"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                skip_until = "sub34"
            elif lbl == "sub33":
                # Waterfall effect without PlayHMCutInEffect
                new_lines.extend([
                    l,
                    Line("command", ["SpecialAnimation", 0]),
                    Line("command", ["BroadcastGameBeacon", 1, 127, 0]),
                    Line("command", ["VMReturn"]),
                ])
                skip_until = "scr7"
            elif lbl == "scr11":
                # Dive: check HM06 (425) in bag or dive (291) in party, skip yes/no prompt
                new_lines.extend([
                    l,
                    Line("command", ["ActorPauseAll"]),
                    Line("command", ["CheckItemBagNumber", 425, 1, 32784]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 0]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl12_40"]),
                    Line("command", ["PokePartyHasMoveAny", 32784, 291]),
                    Line("command", ["StackPush", 32784]),
                    Line("command", ["StackPushConst", 6]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl12_40"]),
                    Line("command", ["MsgSystem", 30, 2]),
                    Line("command", ["InputWaitLast"]),
                    Line("command", ["MsgSystemClose"]),
                    Line("command", ["VMJump", "lbl12_42"]),
                    Line("label", ["lbl12_40"]),
                    Line("command", ["StackPushFlag", 2406]),
                    Line("command", ["StackPushConst", 1]),
                    Line("command", ["StackCmp", 1]),
                    Line("command", ["VMJumpIf", 255, "lbl12_41"]),
                    Line("command", ["WordSetMoveName", 0, 291]),
                    Line("command", ["VMCall", "sub18"]),
                    Line("command", ["VMJump", "lbl12_42"]),
                    Line("label", ["lbl12_41"]),
                    Line("command", ["VMCall", "sub43"]),
                    Line("label", ["lbl12_42"]),
                    Line("command", ["RTFinishSubEvents"]),
                    Line("command", ["ActorUnlockAll"]),
                    Line("command", ["VMHalt"]),
                ])
                skip_until = "sub43"
            elif lbl == "sub43":
                # Dive effect without PlayHMCutInEffect
                new_lines.extend([
                    l,
                    Line("command", ["CallAnimation", 0]),
                    Line("command", ["BroadcastGameBeacon", 1, 291, 0]),
                    Line("command", ["VMReturn"]),
                ])
                skip_until = "scr12"
            else:
                if l.type == "command" and (
                    l.parts == ["VMCall", "sub5"]
                    or l.parts == ["VMCall", "sub7"]
                    or (l.parts and l.parts[0] == "PlayHMCutInEffect")
                ):
                    continue
                new_lines.append(l)
        sf1243.lines = new_lines
        a056.files[1243] = bytes(assemble(sf1243))
        rom.setFileByName("a/0/5/6", a056.save())

    # Catch rate, exp multipliers, fast_eggs, tmhm_fully_compatible, and max_friendship are handled dynamically
    raw_col_balls = options.get("coloured_item_balls", 0)
    if isinstance(raw_col_balls, str):
        col_balls_mode = {"off": 0, "0": 0, "by_classification": 1, "1": 1, "randomised": 2, "randomized": 2, "random": 2, "2": 2}.get(raw_col_balls.strip().lower(), 0)
    else:
        col_balls_mode = int(raw_col_balls)
    if col_balls_mode != 0:
        def _ball_bgr555(r: int, g: int, b: int) -> int:
            return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)

        # Append recoloured clones of model 110's BTX0 (a/0/4/8[115]) to a/0/4/8 and register them
        PROG_BALL_MODEL = 0x200C
        USEFUL_BALL_MODEL = 0x200D
        a047_data = rom.getFileByName("a/0/4/7")
        a048_data = rom.getFileByName("a/0/4/8")
        balls_registered = False
        all_ball_models: list[int] = [110, PROG_BALL_MODEL, USEFUL_BALL_MODEL]
        if a047_data is not None and a048_data is not None:
            a047 = NARC(a047_data)
            a048 = NARC(a048_data)
            if len(a047.files) > 0 and len(a048.files) > 115:
                tbl = bytearray(a047.files[0])
                n_rec = struct.unpack_from("<I", tbl, 0)[0]
                if n_rec >= 1008 and len(tbl) >= 4 + 111 * 28:
                    rec_110_off = 4 + 110 * 28
                    # (model_id, pal_map, 9-char rows starting at y=22, x=12..20)
                    # All balls share vanilla's crisp white center button ('FDFF4FFDF') on y=27
                    core_ball_specs = [
                        # Master Ball (Progression): royal purple dome + pink side bumps + white 'M'
                        (PROG_BALL_MODEL, {
                            1: _ball_bgr555(248, 104, 176), 2: _ball_bgr555(200, 48, 128),
                            14: _ball_bgr555(216, 176, 248), 10: _ball_bgr555(168, 96, 232),
                            5: _ball_bgr555(136, 64, 208), 9: _ball_bgr555(112, 48, 184),
                            6: _ball_bgr555(88, 32, 152), 7: _ball_bgr555(64, 24, 120), 8: _ball_bgr555(48, 16, 88),
                        }, ("..FFFFF..", ".F1A592F.", "F114E422F", "F6646466F")),
                        # Great Ball (Useful): Gen 5 cobalt blue dome + red side stripes
                        (USEFUL_BALL_MODEL, {
                            1: _ball_bgr555(240, 48, 56), 2: _ball_bgr555(184, 24, 32),
                            14: _ball_bgr555(136, 200, 248), 10: _ball_bgr555(80, 152, 248),
                            5: _ball_bgr555(48, 112, 224), 9: _ball_bgr555(32, 88, 200),
                            6: _ball_bgr555(24, 64, 168), 7: _ball_bgr555(16, 48, 136), 8: _ball_bgr555(16, 32, 96),
                        }, ("..FFFFF..", ".F1A592F.", "F1159622F", "F6596666F")),
                    ]
                    extra_ball_specs = [
                        (0x200E, {
                            1: _ball_bgr555(248, 216, 56), 2: _ball_bgr555(216, 168, 24), 3: _ball_bgr555(160, 112, 16),
                            14: _ball_bgr555(120, 120, 128), 10: _ball_bgr555(88, 88, 96), 5: _ball_bgr555(64, 64, 72),
                            9: _ball_bgr555(56, 56, 64), 6: _ball_bgr555(48, 48, 56), 7: _ball_bgr555(36, 36, 44), 8: _ball_bgr555(28, 28, 36),
                        }, ("..FFFFF..", ".F11112F.", "F61E5626F", "F6156636F")),
                        (0x200F, {
                            1: _ball_bgr555(192, 176, 104), 2: _ball_bgr555(144, 128, 72), 3: _ball_bgr555(48, 88, 40),
                            14: _ball_bgr555(160, 208, 112), 10: _ball_bgr555(120, 176, 80), 5: _ball_bgr555(88, 144, 64),
                            9: _ball_bgr555(72, 120, 48), 6: _ball_bgr555(56, 104, 40), 8: _ball_bgr555(40, 72, 32),
                        }, ("..FFFFF..", ".F8A113F.", "F3E51238F", "F6396236F")),
                        (0x2010, {
                            1: _ball_bgr555(32, 40, 48),
                            14: _ball_bgr555(144, 232, 232), 10: _ball_bgr555(80, 208, 208), 5: _ball_bgr555(48, 176, 184),
                            9: _ball_bgr555(32, 144, 160), 6: _ball_bgr555(24, 120, 136), 8: _ball_bgr555(16, 80, 96),
                        }, ("..FFFFF..", ".F1A191F.", "F8E19168F", "F1511161F")),
                        (0x2011, {
                            1: _ball_bgr555(248, 248, 248), 2: _ball_bgr555(192, 232, 248), 3: _ball_bgr555(120, 192, 248),
                            14: _ball_bgr555(144, 216, 248), 10: _ball_bgr555(88, 168, 240), 5: _ball_bgr555(56, 136, 224),
                            9: _ball_bgr555(40, 112, 200), 6: _ball_bgr555(32, 88, 176), 8: _ball_bgr555(24, 64, 136),
                        }, ("..FFFFF..", ".F8A598F.", "F8E35398F", "F2121212F")),
                        (0x2012, {
                            1: _ball_bgr555(240, 216, 112), 2: _ball_bgr555(200, 168, 72),
                            14: _ball_bgr555(168, 232, 112), 10: _ball_bgr555(120, 208, 64), 5: _ball_bgr555(80, 176, 48),
                            9: _ball_bgr555(64, 144, 40), 6: _ball_bgr555(48, 120, 32), 8: _ball_bgr555(32, 80, 24),
                        }, ("..FFFFF..", ".F8A598F.", "F1159622F", "F6112266F")),
                        (0x2013, {
                            1: _ball_bgr555(248, 216, 48), 2: _ball_bgr555(208, 160, 24), 3: _ball_bgr555(40, 32, 32),
                            14: _ball_bgr555(248, 160, 112), 10: _ball_bgr555(240, 96, 48), 5: _ball_bgr555(216, 64, 32),
                            9: _ball_bgr555(184, 40, 24), 6: _ball_bgr555(152, 24, 16), 8: _ball_bgr555(104, 16, 16),
                        }, ("..FFFFF..", ".F83138F.", "F8315138F", "F6831386F")),
                        (0x2014, {
                            1: _ball_bgr555(232, 48, 40), 2: _ball_bgr555(176, 24, 24), 3: _ball_bgr555(48, 48, 56),
                            14: _ball_bgr555(248, 248, 248), 10: _ball_bgr555(232, 232, 240), 5: _ball_bgr555(216, 216, 224),
                            9: _ball_bgr555(192, 192, 200), 6: _ball_bgr555(168, 168, 176), 8: _ball_bgr555(120, 120, 128),
                        }, ("..FFFFF..", ".F3A193F.", "F8E51668F", "F3592663F")),
                        (0x2015, {
                            1: _ball_bgr555(248, 208, 64), 2: _ball_bgr555(200, 152, 32), 3: _ball_bgr555(224, 48, 48),
                            14: _ball_bgr555(120, 120, 128), 10: _ball_bgr555(88, 88, 96), 5: _ball_bgr555(64, 64, 72),
                            9: _ball_bgr555(52, 52, 60), 6: _ball_bgr555(44, 44, 52), 8: _ball_bgr555(32, 32, 40),
                            13: _ball_bgr555(72, 72, 80), 12: _ball_bgr555(48, 48, 56), 11: _ball_bgr555(32, 32, 40),
                        }, ("..FFFFF..", ".F81318F.", "F8E59668F", "F2111112F")),
                        (0x2016, {
                            1: _ball_bgr555(232, 48, 48), 2: _ball_bgr555(176, 24, 24),
                            14: _ball_bgr555(248, 248, 248), 10: _ball_bgr555(240, 240, 248), 5: _ball_bgr555(224, 224, 232),
                            9: _ball_bgr555(208, 208, 216), 6: _ball_bgr555(184, 184, 192), 8: _ball_bgr555(136, 136, 144),
                        }, ("..FFFFF..", ".F8A598F.", "F8E59668F", "F6596666F", "FF12F21FF")),
                        (0x2017, {
                            1: _ball_bgr555(88, 192, 72), 2: _ball_bgr555(48, 144, 48), 3: _ball_bgr555(240, 88, 32),
                            14: _ball_bgr555(96, 104, 104), 10: _ball_bgr555(64, 72, 72), 5: _ball_bgr555(48, 56, 56),
                            9: _ball_bgr555(40, 48, 48), 6: _ball_bgr555(32, 40, 40), 8: _ball_bgr555(24, 32, 32),
                            13: _ball_bgr555(72, 80, 76), 12: _ball_bgr555(48, 56, 52), 11: _ball_bgr555(32, 36, 36),
                        }, ("..FFFFF..", ".F81118F.", "F1621261F", "F2662662F", "FF38F83FF")),
                        (0x2018, {
                            1: _ball_bgr555(248, 232, 128), 2: _ball_bgr555(120, 208, 248), 3: _ball_bgr555(80, 168, 224),
                            14: _ball_bgr555(248, 216, 232), 10: _ball_bgr555(248, 168, 208), 5: _ball_bgr555(240, 136, 184),
                            9: _ball_bgr555(224, 112, 168), 6: _ball_bgr555(200, 88, 144), 8: _ball_bgr555(160, 64, 112),
                            13: _ball_bgr555(248, 192, 216), 12: _ball_bgr555(232, 144, 184), 11: _ball_bgr555(176, 88, 128),
                        }, ("..FFFFF..", ".F1A591F.", "F1E59661F", "F6596666F", "FF23F32FF")),
                        (0x2019, {
                            1: _ball_bgr555(248, 224, 48), 2: _ball_bgr555(216, 176, 24),
                            14: _ball_bgr555(128, 216, 248), 10: _ball_bgr555(64, 176, 248), 5: _ball_bgr555(32, 136, 232),
                            9: _ball_bgr555(24, 112, 208), 6: _ball_bgr555(16, 88, 184), 8: _ball_bgr555(16, 56, 128),
                            13: _ball_bgr555(72, 168, 240), 12: _ball_bgr555(32, 112, 200), 11: _ball_bgr555(24, 64, 136),
                        }, ("..FFFFF..", ".F8A198F.", "F1151622F", "F6511266F", "FF68F86FF", "FDFF4FFDF", "FCDBFBDCF", ".FC212CF.")),
                        (0x201A, {
                            14: _ball_bgr555(248, 152, 144), 10: _ball_bgr555(240, 64, 56), 5: _ball_bgr555(216, 32, 32),
                            9: _ball_bgr555(184, 24, 24), 6: _ball_bgr555(152, 16, 16), 8: _ball_bgr555(104, 8, 8),
                            13: _ball_bgr555(216, 40, 40), 12: _ball_bgr555(168, 24, 24), 11: _ball_bgr555(96, 16, 16),
                        }, ("..FFFFF..", ".F8A598F.", "F8E59668F", "F6596666F", "FFFF8FFFF")),
                        (0x201B, {
                            1: _ball_bgr555(248, 232, 56), 2: _ball_bgr555(216, 176, 24),
                            14: _ball_bgr555(248, 184, 112), 10: _ball_bgr555(248, 128, 48), 5: _ball_bgr555(232, 88, 24),
                            9: _ball_bgr555(208, 64, 16), 6: _ball_bgr555(176, 48, 16), 8: _ball_bgr555(120, 24, 8),
                        }, ("..FFFFF..", ".F1A591F.", "F8119228F", "F6159626F")),
                        (0x201C, {
                            1: _ball_bgr555(248, 216, 48), 2: _ball_bgr555(216, 168, 24), 3: _ball_bgr555(232, 48, 40),
                            14: _ball_bgr555(112, 112, 120), 10: _ball_bgr555(80, 80, 88), 5: _ball_bgr555(64, 64, 72),
                            9: _ball_bgr555(52, 52, 60), 6: _ball_bgr555(44, 44, 52), 8: _ball_bgr555(28, 28, 36),
                        }, ("..FFFFF..", ".F85358F.", "F8633368F", "F2111112F")),
                        (0x201D, {
                            1: _ball_bgr555(232, 48, 48), 2: _ball_bgr555(176, 24, 24), 3: _ball_bgr555(248, 216, 56),
                            14: _ball_bgr555(128, 216, 248), 10: _ball_bgr555(64, 176, 248), 5: _ball_bgr555(32, 144, 232),
                            9: _ball_bgr555(24, 112, 200), 6: _ball_bgr555(16, 88, 168), 8: _ball_bgr555(16, 56, 112),
                        }, ("..FFFFF..", ".F81118F.", "F8E13268F", "F6512266F")),
                        (0x201E, {
                            1: _ball_bgr555(88, 168, 248), 2: _ball_bgr555(40, 112, 216),
                            14: _ball_bgr555(184, 192, 208), 10: _ball_bgr555(144, 152, 168), 5: _ball_bgr555(112, 120, 136),
                            9: _ball_bgr555(96, 104, 120), 6: _ball_bgr555(80, 88, 104), 8: _ball_bgr555(56, 64, 80),
                        }, ("..FFFFF..", ".F1A192F.", "F1159622F", "F6596666F")),
                        (0x201F, {
                            1: _ball_bgr555(248, 224, 240), 2: _ball_bgr555(248, 192, 224),
                            14: _ball_bgr555(248, 184, 216), 10: _ball_bgr555(248, 128, 184), 5: _ball_bgr555(232, 88, 152),
                            9: _ball_bgr555(216, 64, 128), 6: _ball_bgr555(184, 48, 112), 8: _ball_bgr555(136, 32, 80),
                        }, ("..FFFFF..", ".F81518F.", "F8112118F", "F6512166F")),
                        (0x2020, {
                            1: _ball_bgr555(248, 216, 48), 2: _ball_bgr555(232, 48, 48),
                            14: _ball_bgr555(144, 232, 120), 10: _ball_bgr555(88, 208, 72), 5: _ball_bgr555(56, 176, 48),
                            9: _ball_bgr555(40, 144, 40), 6: _ball_bgr555(32, 120, 32), 8: _ball_bgr555(24, 80, 24),
                        }, ("..FFFFF..", ".F8A298F.", "F8152618F", "F6596666F")),
                        (0x2021, {
                            1: _ball_bgr555(248, 224, 56), 2: _ball_bgr555(72, 192, 200), 3: _ball_bgr555(40, 136, 152),
                            14: _ball_bgr555(104, 112, 136), 10: _ball_bgr555(64, 72, 96), 5: _ball_bgr555(48, 56, 72),
                            9: _ball_bgr555(40, 48, 64), 6: _ball_bgr555(32, 36, 52), 8: _ball_bgr555(24, 24, 36),
                        }, ("..FFFFF..", ".F81523F.", "F8152233F", "F6113333F")),
                        (0x2022, {
                            1: _ball_bgr555(248, 248, 248), 2: _ball_bgr555(200, 200, 208),
                            14: _ball_bgr555(248, 144, 136), 10: _ball_bgr555(232, 72, 64), 5: _ball_bgr555(200, 40, 32),
                            9: _ball_bgr555(176, 24, 24), 6: _ball_bgr555(144, 16, 16), 8: _ball_bgr555(96, 8, 8),
                        }, ("..FFFFF..", ".F8A198F.", "F8E12168F", "F6591666F")),
                        (0x2023, {
                            1: _ball_bgr555(232, 168, 248), 2: _ball_bgr555(192, 112, 232),
                            14: _ball_bgr555(248, 176, 224), 10: _ball_bgr555(248, 104, 184), 5: _ball_bgr555(232, 64, 152),
                            9: _ball_bgr555(208, 48, 128), 6: _ball_bgr555(176, 32, 104), 8: _ball_bgr555(128, 24, 72),
                            13: _ball_bgr555(248, 176, 216), 12: _ball_bgr555(224, 120, 176), 11: _ball_bgr555(168, 64, 120),
                        }, ("..FFFFF..", ".F81128F.", "F81E5228F", "F6596666F")),
                        (0x2024, {
                            14: _ball_bgr555(248, 248, 184), 10: _ball_bgr555(248, 224, 88), 5: _ball_bgr555(240, 200, 48),
                            9: _ball_bgr555(224, 176, 32), 6: _ball_bgr555(192, 144, 24), 7: _ball_bgr555(160, 112, 16), 8: _ball_bgr555(128, 88, 16),
                        }, ()),
                    ]
                    base_ball_btx = a048.files[115]
                    base_rec = tbl[rec_110_off : rec_110_off + 28]

                    def _set_custom_rec(obj_id: int, rec_bytes: bytes) -> None:
                        nonlocal n_rec
                        idx = (obj_id - 0x2000) + 0x3E5
                        need_len = 4 + (idx + 1) * 28
                        if len(tbl) < need_len:
                            tbl.extend(b"\x00" * (need_len - len(tbl)))
                        if idx + 1 > n_rec:
                            n_rec = idx + 1
                        off = 4 + idx * 28
                        tbl[off : off + 28] = rec_bytes

                    def _build_ball_rec(new_model_id: int, pal_map: dict[int, int], px_rows: tuple[str, ...]) -> bytes:
                        btx = bytearray(base_ball_btx)
                        if btx[:4] == b"BTX0" and len(btx) >= 0x2C4:
                            tex_off = struct.unpack_from("<I", btx, 0x10)[0]
                            px_off = tex_off + struct.unpack_from("<I", btx, tex_off + 0x14)[0]
                            pal_off = tex_off + struct.unpack_from("<I", btx, tex_off + 0x38)[0]
                            for c_idx, bgr in pal_map.items():
                                struct.pack_into("<H", btx, pal_off + c_idx * 2, bgr)
                            for dy, row9 in enumerate(px_rows):
                                y = 22 + dy
                                row32 = ("." * 12) + row9 + ("." * 11)
                                for x, ch in enumerate(row32):
                                    val = 0 if ch == "." else int(ch, 16)
                                    boff = px_off + (y * 32 + x) // 2
                                    if x & 1:
                                        btx[boff] = (btx[boff] & 0x0F) | (val << 4)
                                    else:
                                        btx[boff] = (btx[boff] & 0xF0) | val
                        new_res_id = len(a048.files)
                        a048.files.append(bytes(btx))
                        rec = bytearray(base_rec)
                        struct.pack_into("<H", rec, 0, new_model_id)
                        struct.pack_into("<H", rec, 16, new_res_id)  # fields[15] at byte offset 16
                        return bytes(rec)

                    for new_model_id, pal_map, px_rows in core_ball_specs:
                        _set_custom_rec(new_model_id, _build_ball_rec(new_model_id, pal_map, px_rows))

                    if col_balls_mode == 2:
                        for new_model_id, pal_map, px_rows in extra_ball_specs:
                            _set_custom_rec(new_model_id, _build_ball_rec(new_model_id, pal_map, px_rows))
                            all_ball_models.append(new_model_id)

                    struct.pack_into("<I", tbl, 0, n_rec)
                    a047.files[0] = bytes(tbl)
                    rom.setFileByName("a/0/4/7", a047.save())
                    rom.setFileByName("a/0/4/8", a048.save())
                    balls_registered = True

        a126_data = rom.getFileByName("a/1/2/6")
        if balls_registered and a126_data is not None:
            import random as _cb_random
            a126 = NARC(a126_data)
            loc_info = options.get("loc_check_info", {}) or options.get("slot_data", {}).get("loc_check_info", {})
            cb_seed = int(options.get("seed", 0)) ^ 0x4342414C
            ball_choices = tuple(all_ball_models) if col_balls_mode == 2 else (110, PROG_BALL_MODEL, USEFUL_BALL_MODEL)
            modified_126 = False
            for fi in range(len(a126.files)):
                raw_ent = a126.files[fi]
                if len(raw_ent) < 8:
                    continue
                n_20 = raw_ent[4]
                n_ow = raw_ent[5]
                base = 8 + 20 * n_20
                if base + n_ow * 36 > len(raw_ent):
                    continue
                ent_buf = None
                for k in range(n_ow):
                    off = base + k * 36
                    spr_id = struct.unpack_from("<H", raw_ent, off + 2)[0]
                    scr_id = struct.unpack_from("<H", raw_ent, off + 10)[0]
                    if spr_id not in (110, 210, 216):
                        continue
                    flag_id = struct.unpack_from("<H", raw_ent, off + 8)[0]
                    is_foongus = scr_id in (10520, 10521)
                    is_item_ball = (7000 <= scr_id <= 7999) or (str(flag_id) in loc_info)
                    if not is_foongus and not is_item_ball:
                        continue
                    ball_rng_seed = cb_seed ^ (fi << 16) ^ (k << 8) ^ flag_id
                    if col_balls_mode == 2 or is_foongus:
                        # Randomised mode or Foongus/Amoonguss (treated as Trap balls: random colour per entity)
                        new_spr = _cb_random.Random(ball_rng_seed).choice(ball_choices)
                    else:
                        entry = loc_info.get(str(flag_id))
                        if entry is None:
                            new_spr = 110
                        else:
                            cls_val = int(entry[2])
                            if cls_val & 1:
                                new_spr = PROG_BALL_MODEL  # Progression -> AP Purpley-Blue
                            elif cls_val & 2:
                                new_spr = USEFUL_BALL_MODEL  # Useful -> AP Blue
                            elif cls_val & 4:
                                # Trap -> disguised as a random colour per placed trap ball
                                new_spr = _cb_random.Random(ball_rng_seed).choice(ball_choices)
                            else:
                                new_spr = 110  # Filler -> Red
                    if new_spr != spr_id:
                        if ent_buf is None:
                            ent_buf = bytearray(raw_ent)
                        struct.pack_into("<H", ent_buf, off + 2, new_spr)
                    if (
                        is_foongus
                        and new_spr in (PROG_BALL_MODEL, USEFUL_BALL_MODEL)
                        and not bool(options.get("randomise_static_pokemon", False))
                    ):
                        if ent_buf is None:
                            ent_buf = bytearray(raw_ent)
                        struct.pack_into("<H", ent_buf, off + 16, 1)  # param1 = 1 -> force shiny in s1273
                if ent_buf is not None:
                    a126.files[fi] = bytes(ent_buf)
                    modified_126 = True
            if modified_126:
                rom.setFileByName("a/1/2/6", a126.save())
            if not bool(options.get("randomise_static_pokemon", False)):
                try:
                    from .patch.script_editing import disassemble as _fng_dis, assemble as _fng_asm, Line as _FngLine
                except (ImportError, ValueError):
                    from patch.script_editing import disassemble as _fng_dis, assemble as _fng_asm, Line as _FngLine
                a056_fng = NARC(rom.getFileByName("a/0/5/6"))
                if len(a056_fng.files) > 1273 and a056_fng.files[1273]:
                    sf_1273 = _fng_dis(a056_fng.files[1273])
                    mod_1273 = False
                    for sp_id, lvl_var in ((590, 32800), (591, 32801)):
                        for k in range(len(sf_1273.lines)):
                            if sf_1273.lines[k].type == "command" and sf_1273.lines[k].parts == ["StartWildBattle", sp_id, lvl_var, 1024]:
                                sf_1273.lines[k : k + 1] = [
                                    _FngLine("command", ["ActorGetUserParam", 32785, 1, 32784]),
                                    _FngLine("command", ["StackPush", 32784]),
                                    _FngLine("command", ["StackPushConst", 1]),
                                    _FngLine("command", ["StackCmp", 1]),
                                    _FngLine("command", ["VMJumpIf", 255, f"lbl_fng_{sp_id}_norm"]),
                                    _FngLine("command", ["StartWildBattle", sp_id, lvl_var, 1056]),  # 1024 | 0x20 = shiny
                                    _FngLine("command", ["VMJump", f"lbl_fng_{sp_id}_done"]),
                                    _FngLine("label", [f"lbl_fng_{sp_id}_norm"]),
                                    _FngLine("command", ["StartWildBattle", sp_id, lvl_var, 1024]),
                                    _FngLine("label", [f"lbl_fng_{sp_id}_done"]),
                                ]
                                mod_1273 = True
                                break
                    if mod_1273:
                        a056_fng.files[1273] = bytes(_fng_asm(sf_1273))
                        rom.setFileByName("a/0/5/6", a056_fng.save())

    if bool(options.get("better_marts", False)):
        a282_data = rom.getFileByName("a/2/8/2")
        if a282_data is not None:
            a282 = NARC(a282_data)
            if len(a282.files) > 5:
                for tier_idx in range(5):
                    a282.files[tier_idx] = a282.files[5]
                rom.setFileByName("a/2/8/2", a282.save())

    # Convert trade and single-branch time-based evolutions in a/0/1/9
    a019_data = rom.getFileByName("a/0/1/9")
    if a019_data is not None:
        a019 = NARC(a019_data)
        modified_019 = False
        for i in range(len(a019.files)):
            edata = a019.files[i]
            if len(edata) < 6:
                continue
            num_slots = len(edata) // 6
            existing: list[tuple[int, int, int]] = []
            for s in range(num_slots):
                m, p, t = struct.unpack_from("<HHH", edata, s * 6)
                if m != 0:
                    existing.append((m, p, t))
            new_entries: list[tuple[int, int, int]] = []
            seen: set[tuple[int, int, int]] = set()
            changed = False

            def _add(entry: tuple[int, int, int]) -> None:
                if entry not in seen:
                    seen.add(entry)
                    new_entries.append(entry)

            for m, p, t in existing:
                if m in (5, 7):
                    _add((4, 37, t))
                    changed = True
                elif m == 6:
                    _add((19, p, t))
                    _add((20, p, t))
                    changed = True
                elif m in (2, 3) and i != 133:
                    _add((1, p, t))
                    changed = True
                elif m in (19, 20):
                    _add((19, p, t))
                    _add((20, p, t))
                    if (19 if m == 20 else 20, p, t) not in existing:
                        changed = True
                else:
                    _add((m, p, t))
            if changed:
                out = bytearray(num_slots * 6)
                for idx, (m, p, t) in enumerate(new_entries[:num_slots]):
                    struct.pack_into("<HHH", out, idx * 6, m, p, t)
                a019.files[i] = bytes(out)
                modified_019 = True
        if modified_019:
            rom.setFileByName("a/0/1/9", a019.save())

    # (remove_surf_bike_music is now handled dynamically in ARM9 via ZoneData_CanPlayRideBGM hook)

    # Recolor unused font palette slots (#1_6 progression, #1_3 useful) so vanilla #1_2 key items stay untouched
    a023_data = rom.getFileByName("a/0/2/3")
    if a023_data is not None:
        def _bgr555(r: int, g: int, b: int) -> int:
            return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)

        light_updates = {
            7: _bgr555(56, 96, 216),
            8: _bgr555(160, 184, 248),
            13: _bgr555(120, 80, 216),
            14: _bgr555(192, 176, 240),
        }
        dark_updates = {
            7: _bgr555(104, 136, 232),
            8: _bgr555(40, 56, 104),
            13: _bgr555(176, 152, 240),
            14: _bgr555(72, 56, 112),
        }
        a023 = NARC(a023_data)
        palette_specs = ((5, light_updates), (6, light_updates), (7, dark_updates))
        modified_a023 = False
        for pal_idx, updates in palette_specs:
            if pal_idx < len(a023.files):
                pdata = bytearray(a023.files[pal_idx])
                ttlp = pdata.find(b"TTLP")
                if ttlp != -1 and len(pdata) >= ttlp + 0x18 + 30:
                    for col_idx, bgr in updates.items():
                        struct.pack_into("<H", pdata, ttlp + 0x18 + col_idx * 2, bgr)
                    a023.files[pal_idx] = bytes(pdata)
                    modified_a023 = True
        if modified_a023:
            rom.setFileByName("a/0/2/3", a023.save())


def validate(version: str, file_name: str) -> None:
    with open(file_name, "rb", buffering=0) as f:
        header = f.read(18)
    full = (b'POKEMON B2\0\0IREO01', b'POKEMON W2\0\0IRDO01')

    if version == "black2":
        if header != full[0]:
            raise ValueError(f"Supplied base ROM appears to not be an English copy of Pokémon Black 2 ({header}).")
    elif version == "white2":
        if header != full[1]:
            raise ValueError(f"Supplied base ROM appears to not be an English copy of Pokémon White 2 ({header}).")


def get_base_rom_path(version: str = "black2", file_name: str = "") -> str:
    if not file_name:
        v_str = str(version).lower()
        if v_str in ("white2", "white_2", "w2", "1"):
            key, default_name = "white2", "PokemonWhite2.nds"
        else:
            key, default_name = "black2", "PokemonBlack2.nds"
        if get_settings is not None:
            try:
                file_name = get_settings()["pokemon_b2w2_settings"][f"{key}_rom"]
            except (KeyError, AttributeError, TypeError):
                pass
        if not file_name:
            file_name = default_name
    if not os.path.exists(file_name) and Utils is not None:
        file_name = Utils.user_path(file_name)
    return file_name
