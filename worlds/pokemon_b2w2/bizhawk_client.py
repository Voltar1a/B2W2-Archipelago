import time
from typing import TYPE_CHECKING, Dict, Any
import worlds._bizhawk as bizhawk
from worlds._bizhawk.client import BizHawkClient
import logging

if TYPE_CHECKING:
    from worlds._bizhawk.context import BizHawkClientContext
else:
    BizHawkClientContext = object


class PokemonB2W2Client(BizHawkClient):
    game = "Pokemon Black 2 and White 2"
    system = "NDS"
    patch_suffix = (".apb2w2", ".apb2", ".apw2")

    ram_Segment = "Main RAM"
    header_address = 0x3FFA80  # DSi-enhanced header copy in main RAM
    pointer_address = 0x000024  # Fallback pointer slot

    # All offsets below are relative to save_data_address:

    main_items_bag_offset = 0x18400
    key_items_bag_offset = 0x188D8
    tm_hm_bag_offset = 0x18A24
    medicine_bag_offset = 0x18BD8
    berry_bag_offset = 0x18C98

    main_items_bag_size = 310
    key_items_bag_size = 83
    tm_hm_bag_size = 109
    medicine_bag_size = 48
    berry_bag_size = 64

    party_offset = 0x18E00
    trainer_data_offset = 0x19400
    player_save_offset = 0x19500
    map_id_offset = 0x19580
    var_offset = 0x1FF00
    flags_offset = 0x2025E
    badges_offset = 0x21104
    dex_offset = 0x21400

    flags_amount = 3088  # 386 Bytes (0x182) in block 45

    data_address_confirmed = False
    save_data_address = 0
    current_map = -1
    goal_checked = False
    flags_cache: bytearray
    vars_cache: bytearray
    missing_flags: list[int]
    flags_buffer: list[int] | None = None
    bag_buffers: list[bytearray] | None = None
    dex_caught_buffer: bytes | None = None

    logger = logging.getLogger("Client")

    def __init__(self):
        super().__init__()
        self.flags_cache = bytearray(self.flags_amount // 8)
        self.vars_cache = bytearray(0x240)
        self.missing_flags = []
        self._cleared_legendaries: set[str] = set()
        self.flags_buffer = None
        self.bag_buffers = None
        self.dex_caught_buffer = None
        self.data_address_confirmed = False
        self.save_data_address = 0
        self.ctrl_inner_address = 0
        self.player_state_address = 0
        self.bag_valid = False
        self.is_field = False
        self.is_battle = False
        self.game_version = -1
        self.ctrl_ptr_address = 0
        self._scan_attempts = 0
        self.current_map = -1
        self._last_map_state = None
        self.local_season = None
        self.local_seen_pokemon = None
        self.local_caught_pokemon = None
        self.local_tracked_events = None

    async def validate_rom(self, ctx: BizHawkClientContext) -> bool:
        import asyncio
        from CommonClient import logger

        header = b""
        for _ in range(10):
            try:
                rom_info = await bizhawk.read(
                    ctx.bizhawk_ctx,
                    [
                        (0x3FFA80, 0xC0, self.ram_Segment),
                        (0x3FFDE0, 0xC0, self.ram_Segment),
                    ]
                )
                if rom_info and rom_info[0][:10] in (b"POKEMON B2", b"POKEMON W2"):
                    header = rom_info[0]
                    break
                elif rom_info and len(rom_info) > 1 and rom_info[1][:10] in (b"POKEMON B2", b"POKEMON W2"):
                    header = rom_info[1]
                    break
            except Exception:
                pass

            await asyncio.sleep(0.5)

        game_title = header[:12].decode("ascii", errors="ignore").strip("\x00")
        game_code = header[12:16].decode("ascii", errors="ignore")

        if game_title not in ("POKEMON B2", "POKEMON W2"):
            return False
        if game_code not in ("IREO", "IRDO"):
            logger.warning(f"Loaded ROM has game code {game_code}. Only English/European (IREO/IRDO) ROMs are supported.")
            return False

        if game_code == "IREO":
            self.game_version = 0  # Black 2
            self.ctrl_ptr_address = 0x140F60
        else:
            self.game_version = 1  # White 2
            self.ctrl_ptr_address = 0x140FA0

        parts = [p for p in header[0xA0:0xC0].split(b"\x00") if p]
        self.player_name = parts[0].decode("utf-8", errors="ignore").strip() if parts else ""
        self.rom_seed_name = parts[1].decode("utf-8", errors="ignore").strip() if len(parts) > 1 else None
        if self.rom_seed_name:
            self.rom_seed_name = self.rom_seed_name.replace("\x00", "").strip()

        if ctx.seed_name and self.rom_seed_name:
            if not ctx.seed_name.startswith(self.rom_seed_name):
                msg = f"ERROR: Loaded ROM seed '{self.rom_seed_name}' does not match server seed '{ctx.seed_name}'! Please load the correct ROM in BizHawk."
                logger.error(msg)
                ctx.gui_error("Wrong ROM loaded", msg)
                return False

        ctx.game = self.game
        ctx.items_handling = 0b111
        ctx.want_slot_data = True
        ctx.watcher_timeout = 1

        from .client.setup import early_setup
        early_setup(self)

        return True

    async def set_auth(self, ctx: BizHawkClientContext) -> None:
        if getattr(self, "player_name", None):
            ctx.auth = self.player_name

    async def game_watcher(self, ctx: BizHawkClientContext) -> None:
        if not ctx.server or not ctx.server.socket.open or ctx.server.socket.closed or ctx.slot_data is None:
            if self.save_data_address != 0:
                from .client.setup import early_return
                early_return(self)
            try:
                await bizhawk.ping(ctx.bizhawk_ctx)
            except Exception:
                pass
            return

        from .client.setup import (
            check_save_address, check_Dynamic_addresses, late_setup,
        )
        from .client.locations import check_flag_locations, check_goal
        from .client.items import receive_items, ensure_infinite_rare_candies
        from .client.tracker import sync_datastorage

        try:
            if not await check_save_address(self, ctx):
                return
            if not await check_Dynamic_addresses(self, ctx):
                return

            if not self.data_address_confirmed:
                await late_setup(self, ctx)

            await check_flag_locations(self, ctx)
            if getattr(self, "bag_valid", False) and not getattr(self, "is_battle", False) and getattr(self, "is_field", False):
                await receive_items(self, ctx)
            await check_goal(self, ctx)
            await sync_datastorage(self, ctx)

            opts = ctx.slot_data.get("options", {})
            want_candies = bool(ctx.slot_data.get("infinite_rare_candies", opts.get("infinite_rare_candies", 0)))

            # Sync dynamic Level Cap (sphere / badges / items / items_badge_gated) to EventWork var 16797
            lc_type = int(ctx.slot_data.get("level_cap_type", opts.get("level_cap_type", 0)))
            if lc_type != 0:
                try:
                    if self.flag_cached(2400):
                        target_cap = 100
                    elif lc_type == 4:
                        region_caps = ctx.slot_data.get("region_caps")
                        item_count = len(ctx.items_received)
                        if isinstance(region_caps, dict) and region_caps:
                            if item_count != getattr(self, "_last_cap_item_count", -1):
                                if not hasattr(self, "_item_id_to_name"):
                                    from .items import AP_ID_TO_NAME
                                    self._item_id_to_name = dict(AP_ID_TO_NAME)
                                from .regions import compute_reachable_regions
                                rec_name_counts: Dict[str, int] = {}
                                for ni in ctx.items_received:
                                    nm = self._item_id_to_name.get(int(ni.item))
                                    if nm:
                                        rec_name_counts[nm] = rec_name_counts.get(nm, 0) + 1
                                reachable = compute_reachable_regions(ctx.slot_data, rec_name_counts)
                                self._cached_reach_cap = max(
                                    (
                                        int(region_caps[r][1])
                                        for r in reachable
                                        if r in region_caps and isinstance(region_caps[r], (list, tuple)) and len(region_caps[r]) >= 2
                                    ),
                                    default=int(ctx.slot_data.get("sphere_0_cap", 13)),
                                )
                                self._last_cap_item_count = item_count
                            target_cap = int(getattr(self, "_cached_reach_cap", ctx.slot_data.get("sphere_0_cap", 13)))
                        else:
                            milestones = ctx.slot_data.get("sphere_cap_milestones", [])
                            if milestones:
                                rec_counts: Dict[str, int] = {}
                                for ni in ctx.items_received:
                                    k_id = str(ni.item)
                                    rec_counts[k_id] = rec_counts.get(k_id, 0) + 1
                                target_cap = int(milestones[0].get("cap", 13))
                                for m in milestones:
                                    req = m.get("req", {})
                                    if all(rec_counts.get(str(k), 0) >= int(v) for k, v in req.items()):
                                        target_cap = max(target_cap, int(m.get("cap", target_cap)))
                            else:
                                target_cap = int(ctx.slot_data.get("sphere_0_cap", 13))
                    else:
                        prog_caps = ctx.slot_data.get("progressive_level_cap", opts.get("progressive_level_cap"))
                        if not isinstance(prog_caps, (list, tuple)) or len(prog_caps) != 9:
                            prog_caps = [13, 18, 24, 30, 33, 39, 48, 51, 59]
                        prog_caps = [int(x) for x in prog_caps]
                        item_val = max(1, int(ctx.slot_data.get("level_cap_item_value", opts.get("level_cap_item_value", 2))))
                        badges_received = len({int(ni.item) for ni in ctx.items_received if 400001 <= int(ni.item) <= 400008})
                        badge_byte = getattr(self, "_last_badges_byte", 0)
                        badge_count = min(8, max(badges_received, int(badge_byte).bit_count()))
                        upgrades = sum(1 for ni in ctx.items_received if int(ni.item) == 400100)
                        if lc_type == 1:  # badges
                            target_cap = prog_caps[badge_count]
                        elif lc_type == 2:  # items
                            target_cap = min(prog_caps[-1], prog_caps[0] + upgrades * item_val)
                        else:  # 3: items_badge_gated
                            target_cap = min(prog_caps[badge_count], prog_caps[0] + upgrades * item_val)
                    if target_cap != getattr(self, "_last_sphere_level_cap", -1) or self.get_var(16797) != target_cap:
                        await self.write_var(ctx, 16797, target_cap)
                        self._last_sphere_level_cap = target_cap
                except Exception as exc:
                    self.logger.warning(f"Level cap sync error: {exc}")

            if not getattr(self, "is_battle", False) and getattr(self, "bag_valid", False) and want_candies:
                now = time.time()
                if getattr(self, "_last_bag_check", 0.0) + 3.0 < now:
                    self._last_bag_check = now
                    await ensure_infinite_rare_candies(self, ctx)

            # Mark all 649 Pokémon as seen in Pokédex when all_pokemon_seen is enabled
            if (
                not getattr(self, "is_battle", False)
                and self.data_address_confirmed
                and not getattr(self, "_all_seen_applied", False)
                and bool(ctx.slot_data.get("all_pokemon_seen", opts.get("all_pokemon_seen", False)))
            ):
                try:
                    # Female-only species (gender ratio 254); all others use seen[male] (male + genderless)
                    female_only = {
                        29, 30, 31, 113, 115, 124, 238, 241, 242, 314,
                        380, 413, 416, 440, 478, 488, 548, 549, 629, 630,
                    }
                    # (bit_offset, form_count) in PokeDexSave::seenForms / shownForms (POKEDEX_FORM_BYTES = 11)
                    form_spans = (
                        (0, 28), (28, 4), (32, 2), (34, 2), (36, 6), (42, 2), (44, 2),
                        (46, 3), (49, 3), (52, 4), (56, 2), (58, 4), (62, 4), (66, 2),
                        (68, 2), (70, 2), (72, 3), (75, 2), (77, 2), (79, 2), (81, 2),
                    )
                    dex_base = self.save_data_address + self.dex_offset
                    seen_male_addr = dex_base + 0x5C
                    seen_female_addr = dex_base + 0xB0
                    shown_base_addr = dex_base + 0x1AC
                    seen_forms_addr = dex_base + 0x2FC
                    shown_forms_addr = dex_base + 0x312
                    cur = await bizhawk.read(
                        ctx.bizhawk_ctx,
                        [
                            (seen_male_addr, 84, self.ram_Segment),
                            (seen_female_addr, 84, self.ram_Segment),
                            (shown_base_addr, 84 * 4, self.ram_Segment),
                            (seen_forms_addr, 11, self.ram_Segment),
                            (shown_forms_addr, 22, self.ram_Segment),
                        ],
                    )
                    if cur and len(cur) == 5:
                        seen_m = bytearray(cur[0])
                        seen_f = bytearray(cur[1])
                        shown_all = bytearray(cur[2])
                        seen_forms = bytearray(cur[3])
                        shown_forms = bytearray(cur[4])
                        for sp in range(1, 650):
                            b_idx = (sp - 1) >> 3
                            b_bit = 1 << ((sp - 1) & 7)
                            if sp in female_only:
                                seen_f[b_idx] |= b_bit
                            else:
                                seen_m[b_idx] |= b_bit
                            has_shown = any(shown_all[k * 84 + b_idx] & b_bit for k in range(4))
                            if not has_shown:
                                target_k = 1 if sp in female_only else 0
                                shown_all[target_k * 84 + b_idx] |= b_bit
                        for f_off, f_cnt in form_spans:
                            seen_forms[f_off >> 3] |= 1 << (f_off & 7)
                            has_form = any(
                                (shown_forms[bank * 11 + ((f_off + j) >> 3)] & (1 << ((f_off + j) & 7)))
                                for bank in range(2)
                                for j in range(f_cnt)
                            )
                            if not has_form:
                                shown_forms[f_off >> 3] |= 1 << (f_off & 7)
                        writes = []
                        if bytes(seen_m) != cur[0]:
                            writes.append((seen_male_addr, bytes(seen_m), self.ram_Segment))
                        if bytes(seen_f) != cur[1]:
                            writes.append((seen_female_addr, bytes(seen_f), self.ram_Segment))
                        if bytes(shown_all[:168]) != cur[2][:168]:
                            writes.append((shown_base_addr, bytes(shown_all[:168]), self.ram_Segment))
                        if bytes(seen_forms) != cur[3]:
                            writes.append((seen_forms_addr, bytes(seen_forms), self.ram_Segment))
                        if bytes(shown_forms[:11]) != cur[4][:11]:
                            writes.append((shown_forms_addr, bytes(shown_forms[:11]), self.ram_Segment))
                        if writes:
                            await bizhawk.write(ctx.bizhawk_ctx, writes)
                        self._all_seen_applied = True
                except Exception:
                    pass

            # Apply custom starting_money once on a fresh save (tracked via var 16787 bit 14)
            if (
                not getattr(self, "is_battle", False)
                and self.data_address_confirmed
                and not getattr(self, "_starting_money_checked", False)
            ):
                target_money = int(ctx.slot_data.get("starting_money", opts.get("starting_money", 3000)))
                if target_money == 3000:
                    self._starting_money_checked = True
                else:
                    try:
                        qol_val = await self.read_var(ctx, 16787)
                        if qol_val is not None:
                            if not (qol_val & 0x4000):
                                clamped = max(0, min(999999, target_money))
                                money_addr = self.save_data_address + 0x21100
                                await bizhawk.write(
                                    ctx.bizhawk_ctx,
                                    [(money_addr, clamped.to_bytes(4, "little"), self.ram_Segment)],
                                )
                                # Mark bit 14 set (preserve existing QoL bits, or initialize with bit 15 if 0)
                                new_qol = qol_val | 0x4000
                                if not (new_qol & 0x8000):
                                    # Build default QoL bitmask matching rom.py so bit 15 is valid
                                    default_bits = 0
                                    if bool(opts.get("instant_text", True)): default_bits |= 0x0001
                                    if bool(opts.get("remove_surf_bike_music", True)): default_bits |= 0x0002
                                    if bool(opts.get("tmhm_fully_compatible", False)): default_bits |= 0x0004
                                    if bool(opts.get("max_friendship", True)): default_bits |= 0x0008
                                    if bool(opts.get("fast_eggs", opts.get("fast_hatch", True))): default_bits |= 0x0010
                                    if bool(opts.get("low_hp_music", True)): default_bits |= 0x0020
                                    if bool(opts.get("gym_final_mon_music", True)): default_bits |= 0x0040
                                    if bool(opts.get("skip_nicknames", False)): default_bits |= 0x0080
                                    if bool(opts.get("skip_dex_registration", False)): default_bits |= 0x0100
                                    if bool(opts.get("fast_hp_bars", False)): default_bits |= 0x0200
                                    if bool(opts.get("more_uncaught_encounters", False)): default_bits |= 0x0400
                                    if bool(opts.get("catch_exp", False)): default_bits |= 0x0800
                                    if bool(opts.get("short_fanfares", False)): default_bits |= 0x1000
                                    if bool(opts.get("fast_level_up", False)): default_bits |= 0x4000
                                    new_qol = 0x8000 | default_bits
                                await self.write_var(ctx, 16787, new_qol)
                            self._starting_money_checked = True
                    except Exception:
                        pass

        except (bizhawk.RequestFailedError, bizhawk.ConnectorError, TimeoutError, Exception):
            pass

    async def ensure_infinite_rare_candies(self, ctx: BizHawkClientContext) -> None:
        from .client.items import ensure_infinite_rare_candies
        await ensure_infinite_rare_candies(self, ctx)

    async def ensure_infinite_repels(self, ctx: BizHawkClientContext) -> None:
        from .client.items import ensure_infinite_repels
        await ensure_infinite_repels(self, ctx)

    def on_package(self, ctx: BizHawkClientContext, cmd: str, args: Dict[str, Any]) -> None:
        if cmd == "RoomInfo":
            ctx.seed_name = args.get("seed_name", "")
            if self.rom_seed_name and not ctx.seed_name.startswith(self.rom_seed_name):
                msg = f"ERROR: Loaded ROM seed '{self.rom_seed_name}' does not match server seed '{ctx.seed_name}'! Please load the correct ROM in BizHawk."
                self.logger.error(msg)
                ctx.gui_error("Wrong ROM loaded", msg)
                import asyncio
                asyncio.create_task(ctx.disconnect(allow_autoreconnect=False))
                return
        elif cmd == "Connected":
            self._cleared_legendaries = set()
            self._cleared_legendaries_loaded = False
            self._synced_cleared_legendaries = set()
            if getattr(ctx, "slot", None) is not None and getattr(ctx, "team", None) is not None:
                import asyncio
                key = f"pokemon_b2w2_cleared_legendaries_{ctx.team}_{ctx.slot}"
                asyncio.create_task(ctx.send_msgs([{"cmd": "Get", "keys": [key]}]))
        elif cmd == "Retrieved":
            if getattr(ctx, "slot", None) is not None and getattr(ctx, "team", None) is not None:
                key = f"pokemon_b2w2_cleared_legendaries_{ctx.team}_{ctx.slot}"
                keys = args.get("keys", {})
                if key in keys:
                    val = keys[key]
                    if not hasattr(self, "_cleared_legendaries") or self._cleared_legendaries is None:
                        self._cleared_legendaries = set()
                    if isinstance(val, list):
                        server_set = {str(x) for x in val}
                        self._cleared_legendaries.update(server_set)
                        self._synced_cleared_legendaries = server_set
                    else:
                        self._synced_cleared_legendaries = set()
                    self._cleared_legendaries_loaded = True
        elif cmd == "Bounced":
            pass

    async def read_var(self, ctx: BizHawkClientContext, var_id: int) -> int:
        # Reads 16-bit script variable 0x4000 + var_id (var_id is 0..430)
        index = var_id - 0x4000 if var_id >= 0x4000 else var_id
        data = await bizhawk.read(
            ctx.bizhawk_ctx,
            [(self.save_data_address + self.var_offset + (2 * index), 2, self.ram_Segment)]
        )
        return int.from_bytes(data[0], "little")

    async def write_var(self, ctx: BizHawkClientContext, var_id: int, value: int) -> None:
        # Writes 16-bit script variable 0x4000 + var_id (var_id is 0..430)
        index = var_id - 0x4000 if var_id >= 0x4000 else var_id
        await bizhawk.write(
            ctx.bizhawk_ctx,
            [(self.save_data_address + self.var_offset + (2 * index), value.to_bytes(2, "little"), self.ram_Segment)]
        )

    async def write_set_flag(self, ctx: BizHawkClientContext, flag_id: int) -> None:
        byte_offset = flag_id // 8
        bit_mask = 1 << (flag_id % 8)
        for _ in range(3):
            if await bizhawk.guarded_write(
                ctx.bizhawk_ctx,
                [(
                    self.save_data_address + self.flags_offset + byte_offset,
                    (self.flags_cache[byte_offset] | bit_mask).to_bytes(1, "little"),
                    self.ram_Segment
                )],
                [(
                    self.save_data_address + self.flags_offset + byte_offset,
                    self.flags_cache[byte_offset].to_bytes(1, "little"),
                    self.ram_Segment
                )]
            ):
                break
            byte = await bizhawk.read(
                ctx.bizhawk_ctx,
                [(self.save_data_address + self.flags_offset + byte_offset, 1, self.ram_Segment)]
            )
            self.flags_cache[byte_offset] = byte[0][0]
        self.flags_cache[byte_offset] |= bit_mask

    async def write_unset_flag(self, ctx: BizHawkClientContext, flag_id: int) -> None:
        byte_offset = flag_id // 8
        bit_mask = 255 - (1 << (flag_id % 8))
        for _ in range(3):
            if await bizhawk.guarded_write(
                ctx.bizhawk_ctx,
                [(
                    self.save_data_address + self.flags_offset + byte_offset,
                    (self.flags_cache[byte_offset] & bit_mask).to_bytes(1, "little"),
                    self.ram_Segment
                )],
                [(
                    self.save_data_address + self.flags_offset + byte_offset,
                    self.flags_cache[byte_offset].to_bytes(1, "little"),
                    self.ram_Segment
                )]
            ):
                break
            byte = await bizhawk.read(
                ctx.bizhawk_ctx,
                [(self.save_data_address + self.flags_offset + byte_offset, 1, self.ram_Segment)]
            )
            self.flags_cache[byte_offset] = byte[0][0]
        self.flags_cache[byte_offset] &= bit_mask

    def flag_cached(self, flag_id: int) -> bool:
        byte_idx = flag_id // 8
        if 0 <= byte_idx < len(self.flags_cache):
            return (self.flags_cache[byte_idx] & (1 << (flag_id % 8))) != 0
        return False

    def get_flag(self, flag_id: int) -> bool:
        return self.flag_cached(flag_id)

    def get_var(self, var_id: int) -> int:
        # Cached 16-bit script variable 0x4000 + index (0 if uncached)
        index = var_id - 0x4000 if var_id >= 0x4000 else var_id
        byte_idx = index * 2
        cache = getattr(self, "vars_cache", b"")
        if 0 <= byte_idx and byte_idx + 2 <= len(cache):
            return int.from_bytes(cache[byte_idx : byte_idx + 2], "little")
        return 0


def register_client() -> None:
    from worlds._bizhawk.client import BizHawkClient
    _ = PokemonB2W2Client
