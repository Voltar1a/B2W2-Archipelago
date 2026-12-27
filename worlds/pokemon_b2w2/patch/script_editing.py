from enum import Enum
import struct
from typing import Literal
from dataclasses import dataclass

from .script_actions import actions_table
from .script_commands import commands_table


class ByteType(Enum):
    UNKNOWN = 0
    IGNORE = 1
    RAW = 2
    COMMAND_HEADER = 3
    COMMAND_TAIL = 4
    ACTION_HEADER = 5
    ACTION_TAIL = 6


_BT_UNKNOWN = 0
_BT_IGNORE = 1
_BT_RAW = 2
_BT_CMD_HDR = 3
_BT_CMD_TAIL = 4
_BT_ACT_HDR = 5
_BT_ACT_TAIL = 6

_UNPACK_U16 = struct.Struct("<H").unpack_from
_UNPACK_U32 = struct.Struct("<I").unpack_from

_CMD_NAMES: dict[int, str] = {num: names[0] for num, names in commands_table.items()}
_CMD_PARAM_LENS: dict[int, tuple[int, ...]] = {
    num: tuple(int(par[0]) for par in names[1:]) for num, names in commands_table.items()
}
_CMD_PARAM_SIZES: dict[int, int] = {num: sum(lens) for num, lens in _CMD_PARAM_LENS.items()}

_ASM_COMMANDS: dict[str, tuple[tuple[str, ...], int]] = {
    names[0]: (names[1:], num) for num, names in commands_table.items()
}
for _num, _names in commands_table.items():
    for _prefix in (f"CMD_{_num:03x}", f"CMD_{_num:x}", f"CMD_{_num:03X}", f"CMD_{_num:X}"):
        _ASM_COMMANDS.setdefault(_prefix, (_names[1:], _num))
_ASM_COMMANDS["Store0xD3"] = (('2a',), 0xd3)
_ASM_COMMANDS["FieldGetZoneID"] = (('2r',), 0xd3)
_ASM_COMMANDS["SetTextScriptMessage"] = (('2a', '2a', '2a'), 0xaf)
_ASM_COMMANDS["ListMenuAdd"] = (('2c', '2c', '2a'), 0xaf)
_ASM_COMMANDS["CloseMulti"] = ((), 0xb0)
_ASM_COMMANDS["ListMenuShow"] = ((), 0xb0)
_ASM_COMMANDS["ListMenuShow2"] = ((), 0xb1)
_ASM_COMMANDS["Multi2"] = (('1b', '1b', '2a', '1b', '2v'), 0xb2)
_ASM_COMMANDS["ListMenuInitTR"] = (('1b', '1b', '2a', '1b', '2v'), 0xb2)
_ASM_COMMANDS["ListMenuInitCommon"] = (('1b', '1b', '2a', '1b', '2v'), 0xad)
_ASM_COMMANDS["ListMenuInitTL"] = (('1b', '1b', '2a', '1b', '2v'), 0xae)
_ASM_COMMANDS["HealPokemon"] = ((), 0x104)
_ASM_COMMANDS["GivePokemon"] = (('2a', '2a', '2a', '2a'), 0x10c)
_ASM_ACTIONS: dict[str, int] = {name: num for num, name in actions_table.items()}


@dataclass
class Line:
    type: Literal["command", "raw", "action", "label", "comment"]
    parts: list[str | int]


@dataclass
class ScriptFile:
    script_links: dict[int, str]
    stop_bytes: bool
    lines: list[Line]

    def find_label(self, label: str) -> int:
        for i in range(len(self.lines)):
            if self.lines[i].type == "label" and self.lines[i].parts[0] == label:
                return i
        return -1


def disassemble(data: bytes | bytearray) -> ScriptFile:
    script_file = ScriptFile({}, True, [])
    data_len = len(data)
    unpack_u16 = _UNPACK_U16
    unpack_u32 = _UNPACK_U32
    cmd_sizes = _CMD_PARAM_SIZES
    cmd_names = _CMD_NAMES
    cmd_lens = _CMD_PARAM_LENS

    pointer = 0
    scripts: list[int] = []
    while data[pointer:pointer + 2] != b'\x13\xfd':
        if pointer in scripts:
            break
        scr_addr = 4 + pointer + (unpack_u32(data, pointer)[0] if pointer + 4 <= data_len else int.from_bytes(data[pointer:pointer + 4], "little"))
        scripts.append(scr_addr)
        pointer += 4

    # Structure analysis using a compact bytearray instead of a list of Enum objects
    structure = bytearray(data_len)
    links: dict[int, str] = {}

    def _u16_safe(off: int) -> int:
        return unpack_u16(data, off)[0] if off + 2 <= data_len else int.from_bytes(data[off:off + 2], "little")

    def _u32_safe(off: int) -> int:
        return unpack_u32(data, off)[0] if off + 4 <= data_len else int.from_bytes(data[off:off + 4], "little")

    def fill_raw_action(addr: int):
        st = structure[addr]
        if st == _BT_CMD_HDR:
            structure[addr : addr + 4] = b"\x02\x02\x02\x02"
            down_params_len = cmd_sizes.get(_u16_safe(addr), 0)
            end = addr + down_params_len + 2
            structure[addr:end] = bytes([_BT_RAW]) * (end - addr)
        elif st == _BT_CMD_TAIL:
            down_addr = addr - 1
            while structure[down_addr] == _BT_CMD_TAIL:
                down_addr -= 1
            down_params_len = cmd_sizes.get(_u16_safe(down_addr), 0)
            end = down_addr + down_params_len + 2
            structure[down_addr:end] = bytes([_BT_RAW]) * (end - down_addr)
        elif st == _BT_ACT_TAIL:
            down_addr = addr - 1
            while structure[down_addr] == _BT_ACT_TAIL:
                down_addr -= 1
            structure[down_addr : down_addr + 4] = b"\x02\x02\x02\x02"
        structure[addr] = _BT_RAW
        for next_addr in range(addr + 1, min(addr + 4, len(structure))):
            nst = structure[next_addr]
            if nst == _BT_CMD_HDR:
                down_params_len = cmd_sizes.get(_u16_safe(next_addr), 0)
                end = next_addr + down_params_len + 2
                structure[next_addr:end] = bytes([_BT_RAW]) * (end - next_addr)
            elif nst == _BT_ACT_HDR:
                structure[next_addr : next_addr + 4] = b"\x02\x02\x02\x02"
            structure[next_addr] = _BT_RAW

    def fill_raw_command(addr: int, params_len: int):
        st = structure[addr]
        if st == _BT_CMD_TAIL:
            down_addr = addr - 1
            while structure[down_addr] == _BT_CMD_TAIL:
                down_addr -= 1
            down_params_len = cmd_sizes.get(_u16_safe(down_addr), 0)
            end = down_addr + down_params_len + 2
            structure[down_addr:end] = bytes([_BT_RAW]) * (end - down_addr)
        elif st == _BT_ACT_HDR:
            structure[addr : addr + 4] = b"\x02\x02\x02\x02"
        elif st == _BT_ACT_TAIL:
            down_addr = addr - 1
            while structure[down_addr] == _BT_ACT_TAIL:
                down_addr -= 1
            structure[down_addr : down_addr + 4] = b"\x02\x02\x02\x02"
        structure[addr] = _BT_RAW
        limit = addr + params_len + 2
        if limit > data_len:
            limit = data_len
        for next_addr in range(addr + 1, limit):
            nst = structure[next_addr]
            if nst == _BT_CMD_HDR:
                down_params_len = cmd_sizes.get(_u16_safe(next_addr), 0)
                end = next_addr + down_params_len + 2
                structure[next_addr:end] = bytes([_BT_RAW]) * (end - next_addr)
            elif nst == _BT_ACT_HDR:
                structure[next_addr : next_addr + 4] = b"\x02\x02\x02\x02"
            structure[next_addr] = _BT_RAW

    def walk_action(addr: int):
        while addr < data_len:
            st = structure[addr]
            if st == _BT_ACT_HDR:
                return
            action = unpack_u16(data, addr)[0] if addr + 2 <= data_len else data[addr]
            if st != _BT_UNKNOWN:
                fill_raw_action(addr)
            else:
                for param_addr in range(addr + 1, min(addr + 4, data_len)):
                    if structure[param_addr] in (_BT_RAW, _BT_CMD_HDR, _BT_ACT_HDR):
                        fill_raw_action(addr)
                        break
            if structure[addr] == _BT_UNKNOWN:
                structure[addr] = _BT_ACT_HDR
                end_a = min(addr + 4, data_len)
                structure[addr + 1 : end_a] = b"\x06" * (end_a - addr - 1)
            if action == 0xfe:
                return
            addr += 4

    visited_cmd_addrs: set[int] = set()

    def walk_command(addr: int):
        try:
            while addr < data_len:
                if addr in visited_cmd_addrs:
                    return
                visited_cmd_addrs.add(addr)
                st = structure[addr]
                if st == _BT_CMD_HDR:
                    return
                command = unpack_u16(data, addr)[0] if addr + 2 <= data_len else data[addr]
                params_len = cmd_sizes.get(command, 0)
                if st != _BT_UNKNOWN:
                    fill_raw_command(addr, params_len)
                else:
                    limit = addr + params_len + 2
                    if limit > data_len:
                        limit = data_len
                    for param_addr in range(addr + 1, limit):
                        pst = structure[param_addr]
                        if pst == _BT_RAW or pst == _BT_CMD_HDR or pst == _BT_ACT_HDR:
                            fill_raw_command(addr, params_len)
                            break
                if structure[addr] == _BT_UNKNOWN:
                    structure[addr] = _BT_CMD_HDR
                    structure[addr + 1 : addr + params_len + 2] = bytes([_BT_CMD_TAIL]) * (params_len + 1)
                if command == 2 or command == 5 or command == 0x8c or command == 0x17a:
                    return
                if command == 4:
                    link_addr = (addr + 2 + params_len + _u32_safe(addr + 2)) & 0xFFFFFFFF
                    if 0 <= link_addr < data_len:
                        if link_addr not in links:
                            links[link_addr] = f"sub{len(links)}"
                        walk_command(link_addr)
                elif command == 0x1e:
                    link_addr = (addr + 2 + params_len + _u32_safe(addr + 2)) & 0xFFFFFFFF
                    if 0 <= link_addr < data_len:
                        if link_addr not in links:
                            links[link_addr] = f"lbl{script_num}_{len(links)}"
                        addr = link_addr
                        continue
                    return
                elif command == 0x1f:
                    link_addr = (addr + 2 + params_len + _u32_safe(addr + 3)) & 0xFFFFFFFF
                    if 0 <= link_addr < data_len:
                        if link_addr not in links:
                            links[link_addr] = f"lbl{script_num}_{len(links)}"
                        walk_command(link_addr)
                elif command == 0x20:
                    link_addr = (addr + 2 + params_len + _u32_safe(addr + 3)) & 0xFFFFFFFF
                    if 0 <= link_addr < data_len:
                        if link_addr not in links:
                            links[link_addr] = f"sub{len(links)}"
                        walk_command(link_addr)
                elif command == 0x64:
                    link_addr = (addr + 2 + params_len + _u32_safe(addr + 4)) & 0xFFFFFFFF
                    if 0 <= link_addr < data_len:
                        if link_addr not in links:
                            links[link_addr] = f"act{script_num}_{len(links)}"
                        walk_action(link_addr)
                addr += params_len + 2
        except OverflowError as e:
            raise Exception(e.args, f"Address {addr}")

    script_num = 0
    for script_addr in scripts:
        if script_addr not in links:
            links[script_addr] = f"scr{script_num}"
        script_num += 1
        walk_command(script_addr)

    pointer = len(scripts) * 4 + 2
    while pointer < data_len:
        if structure[pointer] != _BT_UNKNOWN:
            pointer += 1
            continue
        search = pointer + 1
        zero = data[pointer] == 0
        while search < data_len and structure[search] == _BT_UNKNOWN:
            if data[search] != 0:
                zero = False
            search += 1
        if search >= data_len:
            fill_byte = _BT_IGNORE if (zero and data_len - pointer < 4) else _BT_RAW
            structure[pointer:] = bytes([fill_byte]) * (data_len - pointer)
        elif structure[search] == _BT_ACT_HDR and zero and search - pointer < 4:
            structure[pointer:search] = bytes([_BT_IGNORE]) * (search - pointer)
        else:
            structure[pointer:search] = bytes([_BT_RAW]) * (search - pointer)
        pointer = search + 1

    for script_num in range(len(scripts)):
        script_file.script_links[script_num] = links[scripts[script_num]]
    pointer = len(scripts) * 4
    if data[pointer:pointer + 2] == b'\x13\xfd':
        pointer += 2
    else:
        script_file.stop_bytes = False
    out_lines = script_file.lines
    append_line = out_lines.append
    while pointer < data_len:
        if pointer in links:
            append_line(Line("label", [links[pointer]]))
        st = structure[pointer]
        if st == _BT_IGNORE:
            pointer += 1
        elif st == _BT_CMD_HDR:
            comm_num = _u16_safe(pointer)
            parts: list[str | int] = [cmd_names.get(comm_num, f"CMD_{comm_num:03x}")]
            pointer += 2
            if comm_num == 4 or comm_num == 0x1e:
                value = _u32_safe(pointer)
                dest = (value + pointer + 4) & 0xFFFFFFFF
                parts.append(links.get(dest, f"sub_{dest:04x}"))
                pointer += 4
            elif comm_num == 0x1f or comm_num == 0x20:
                cond = data[pointer]
                value = _u32_safe(pointer + 1)
                dest = (value + pointer + 5) & 0xFFFFFFFF
                parts.append(cond)
                parts.append(links.get(dest, f"sub_{dest:04x}"))
                pointer += 5
            elif comm_num == 0x64:
                actor = _u16_safe(pointer)
                value = _u32_safe(pointer + 2)
                dest = (value + pointer + 6) & 0xFFFFFFFF
                parts.append(actor)
                parts.append(links.get(dest, f"act_{dest:04x}"))
                pointer += 6
            else:
                lens = cmd_lens.get(comm_num)
                if lens:
                    for length in lens:
                        if length == 2:
                            parts.append(_u16_safe(pointer))
                        elif length == 1:
                            parts.append(data[pointer])
                        elif length == 4:
                            parts.append(_u32_safe(pointer))
                        else:
                            parts.append(int.from_bytes(data[pointer:pointer + length], "little"))
                        pointer += length
            append_line(Line("command", parts))
        elif st == _BT_ACT_HDR:
            act_num = _u16_safe(pointer)
            value = _u16_safe(pointer + 2)
            append_line(Line("action", [actions_table[act_num], value]))
            pointer += 4
        else:
            append_line(Line("raw", [data[pointer]]))
            pointer += 1
    return script_file


def assemble(script_file: ScriptFile) -> bytearray:
    commands = _ASM_COMMANDS
    actions = _ASM_ACTIONS
    links: dict[str, int] = {}
    assembly: bytearray = bytearray()
    # {calling address: label name}
    link_calls: dict[int, str] = {}

    # Write script list
    for index, lbl in script_file.script_links.items():
        link_calls[index*4] = lbl
        if len(assembly) < index*4+4:
            assembly.extend(bytes(index*4+4-len(assembly)))
    if script_file.stop_bytes:
        assembly.extend(b'\x13\xfd')
    # Write command lines
    last_link = ""  # Only used for actions right after a label
    for line in script_file.lines:
        if line.type == "label":
            if len(line.parts) != 1:
                raise Exception(f"Bad label definition: {' '.join(line.parts)}")
            if line.parts[0] in links:
                raise Exception(f"Double label definition: {line.parts[0]}")
            links[line.parts[0]] = len(assembly)
            last_link = line.parts[0]
        elif line.type == "comment":
            pass
        elif line.type == "raw":
            if line.parts[0] > 0xff:
                raise Exception(f"Raw value out of bounds: {line.parts[0]}")
            assembly.append(line.parts[0])
            last_link = ""
        elif line.type == "command":
            given_param_count = len(line.parts) - 1
            cmd_name = str(line.parts[0])
            if cmd_name in commands:
                param_spec = commands[cmd_name][0]
                command = commands[cmd_name][1]
                param_lengths = [int(p[0]) for p in param_spec]
                if given_param_count != len(param_lengths):
                    if given_param_count > len(param_lengths):
                        param_lengths.extend([2] * (given_param_count - len(param_lengths)))
                    else:
                        param_lengths = param_lengths[:given_param_count]
            elif cmd_name.startswith("CMD_"):
                command = int(cmd_name[4:], 16)
                param_lengths = [2] * given_param_count
            else:
                # Robust fallback: check commands_table case-insensitively
                found = False
                for num, names in commands_table.items():
                    if cmd_name.lower() in [n.lower() for n in names]:
                        command = num
                        param_lengths = [int(p[0]) for p in names[1:]]
                        found = True
                        break
                if not found:
                    raise Exception(f"Unknown command: {cmd_name}")
            assembly.extend(command.to_bytes(2, "little"))
            last_link = ""
            for param_num in range(given_param_count):
                param_val = line.parts[param_num+1]
                if isinstance(param_val, int):
                    assembly.extend(param_val.to_bytes(param_lengths[param_num], "little"))
                else:
                    link_calls[len(assembly)] = param_val
                    assembly.extend(b"\0\0\0\0")
        elif line.type == "action":
            if len(line.parts) != 2:
                raise Exception(f"Bad action call: {' '.join(line.parts)}")
            if last_link != "" and links[last_link] % 4 != 0:
                links[last_link] += (4 - (links[last_link] % 4))
            action = actions[line.parts[0]]
            value = line.parts[1]
            if len(assembly) % 4 != 0:
                assembly.extend(bytes(4 - (len(assembly) % 4)))
            assembly.extend(action.to_bytes(2, "little"))
            assembly.extend(value.to_bytes(2, "little"))
            last_link = ""
        else:
            raise Exception(f"Unknown command: [{line.type}] {' '.join(line.parts)}")
    # Fill link calls
    for addr, link_name in link_calls.items():
        if link_name in links:
            target = links[link_name]
        elif link_name.startswith("sub_") or link_name.startswith("act_"):
            target = int(link_name.split("_")[1], 16)
        else:
            raise Exception(f"Unknown label: {link_name}")
        jump = ((target - addr - 4) % 0x100000000)
        assembly[addr:addr+4] = jump.to_bytes(4, "little")
    if len(assembly) % 4 != 0:
        assembly.extend([0] * (4 - (len(assembly) % 4)))
    return assembly
