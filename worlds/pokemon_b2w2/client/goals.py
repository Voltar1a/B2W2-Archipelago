from typing import TYPE_CHECKING, Coroutine, Any, Callable

if TYPE_CHECKING:
    from ..bizhawk_client import PokemonB2W2Client
    from worlds._bizhawk.context import BizHawkClientContext


TM_HM_ITEM_IDS: set[int] = set(range(100328, 100426)) | {100618, 100619, 100620}


def _get_opt(ctx: "BizHawkClientContext", key: str, default: Any) -> Any:
    if key in ctx.slot_data:
        return ctx.slot_data[key]
    return ctx.slot_data.get("options", {}).get(key, default)


def get_method(client: "PokemonB2W2Client", ctx: "BizHawkClientContext") -> Callable[
    ["PokemonB2W2Client", "BizHawkClientContext"], Coroutine[Any, Any, bool]
]:
    goal_opt = _get_opt(ctx, "goal", "champion")
    if isinstance(goal_opt, list):
        goals_list = goal_opt
    else:
        goals_list = [goal_opt]

    all_goals: list[Callable[["PokemonB2W2Client", "BizHawkClientContext"], Coroutine[Any, Any, bool]]] = []
    for goal in goals_list:
        match goal:
            case "champion":
                all_goals.append(become_champion)
            case "top_trainers":
                all_goals.append(check_top_trainers)
            case "legendary_hunt":
                all_goals.append(check_legendary_hunt)
            case "tmhm_hunt":
                all_goals.append(tmhm_hunt)
            case "living_legend":
                all_goals.append(check_living_legend)
            case _:
                all_goals.append(become_champion)

    if len(all_goals) == 1:
        return all_goals[0]

    async def combined_goals(_client: "PokemonB2W2Client", _ctx: "BizHawkClientContext") -> bool:
        for _g in all_goals:
            if not await _g(_client, _ctx):
                return False
        return True

    return combined_goals


async def become_champion(client: "PokemonB2W2Client", ctx: "BizHawkClientContext") -> bool:
    return bool(
        client.get_flag(1861)
        or client.get_flag(2296)
        or client.get_flag(2056)
        or client.get_flag(2301)
    )


def is_trainer_defeated(trainer: str, client: "PokemonB2W2Client") -> bool:
    match trainer:
        case "cynthia":
            return bool(client.get_flag(1976))
        case "benga":
            return client.get_var(16708) >= 1
        case "alder":
            return bool(client.get_flag(2102))
        case "colress":
            return bool(client.get_flag(2333))
        case "n":
            return any(client.get_flag(f) for f in (2302, 2303, 2304, 2305))
        case "league_rematch":
            return bool(client.get_flag(2056) or client.get_flag(2301))
        case "gamefreak_morimoto":
            return bool(client.get_flag(1660))
        case "ghetsis":
            return bool(client.get_flag(1865) or client.get_flag(885))
        case _:
            return False


async def check_top_trainers(client: "PokemonB2W2Client", ctx: "BizHawkClientContext") -> bool:
    # Defeat of required count of selected top trainers
    required = _get_opt(ctx, "top_trainers_required", 5)
    allowed = _get_opt(ctx, "top_trainers_allowed", [
        "ghetsis", "cynthia", "alder", "gamefreak_morimoto",
        "n", "colress", "league_rematch", "benga"
    ])
    defeated_count = sum(1 for t in allowed if is_trainer_defeated(t, client))
    return defeated_count >= required


async def check_living_legend(client: "PokemonB2W2Client", ctx: "BizHawkClientContext") -> bool:
    if not client.get_flag(2635):  # Red (Nature Preserve)
        return False
    champ_flags = {
        "kanto": 2633,   # Blue
        "johto": 2625,   # Lance
        "hoenn": 2634,   # Steven
        "sinnoh": 1976,  # Cynthia
    }
    required = min(int(_get_opt(ctx, "living_legend_champions_required", 4)), 4)
    defeated = sum(1 for f in champ_flags.values() if client.get_flag(f))
    return defeated >= required


def is_legendary_defeated(loc: str, client: "PokemonB2W2Client", is_white2: bool | None = None) -> bool:
    # Stationary encounter at the specified location was defeated or captured
    get_var = getattr(client, "get_var", lambda _v: 0)
    match loc:
        case "volcarona":
            return bool(client.get_flag(2690) or client.get_flag(403))
        case "haxorus":
            return bool(client.get_flag(2691) or client.get_flag(420))
        case "cobalion":
            return bool(client.get_flag(2692) or client.get_flag(303))
        case "virizion":
            return bool(client.get_flag(2693) or client.get_flag(301))
        case "terrakion":
            return bool(client.get_flag(2694) or client.get_flag(330))
        case "kyurem":
            return bool(client.get_flag(2695) or client.get_flag(249) or client.get_flag(481))
        case "zekrom":
            return bool(client.get_flag(2696) or client.get_flag(2420))
        case "reshiram":
            return bool(client.get_flag(2697) or client.get_flag(2421))
        case "zekrom_reshiram":
            return bool(client.get_flag(2696) or client.get_flag(2697) or client.get_flag(2420) or client.get_flag(2421) or client.get_flag(234))
        case "mesprit":
            return bool(client.get_flag(2698) or client.get_flag(397))
        case "azelf":
            return bool(client.get_flag(2699) or client.get_flag(398))
        case "uxie":
            return bool(client.get_flag(2700) or client.get_flag(396))
        case "heatran":
            return bool(client.get_flag(2701) or client.get_flag(380))
        case "cresselia":
            return bool(client.get_flag(2702) or client.get_flag(379))
        case "regirock":
            return bool(client.get_flag(2703) or client.get_flag(400))
        case "registeel_regice":
            return bool(client.get_flag(2704) or client.get_flag(2705) or client.get_flag(399) or client.get_flag(401))
        case "registeel":
            return bool(client.get_flag(2704) or client.get_flag(401))
        case "regice":
            return bool(client.get_flag(2705) or client.get_flag(399))
        case "regigigas":
            return bool(client.get_flag(2706) or client.get_flag(402))
        case "latios_latias":
            return bool(client.get_flag(2707) or client.get_flag(374))
        case _:
            return False


async def check_legendary_hunt(client: "PokemonB2W2Client", ctx: "BizHawkClientContext") -> bool:
    # Defeat or capture of required count of stationary legendaries across Unova
    required = _get_opt(ctx, "legendary_hunt_required", 3)
    allowed = _get_opt(ctx, "legendary_hunt_allowed", [
        "volcarona", "haxorus", "cobalion", "virizion", "terrakion", "kyurem", "zekrom", "reshiram",
        "mesprit", "azelf", "uxie", "heatran", "cresselia",
        "regirock", "registeel", "regice", "regigigas", "latios_latias"
    ])
    ver_opt = str(_get_opt(ctx, "version", "")).strip().lower()
    is_white2 = True if ver_opt in ("white2", "white_2", "w2", "1") else (False if ver_opt in ("black2", "black_2", "b2", "0") else None)
    cleared = getattr(client, "_cleared_legendaries", None)
    defeated_count = 0
    for loc in allowed:
        if (cleared is not None and loc in cleared) or is_legendary_defeated(loc, client, is_white2=is_white2):
            if cleared is not None:
                cleared.add(loc)
            defeated_count += 1
    if (
        cleared is not None
        and getattr(client, "_cleared_legendaries_loaded", False)
        and getattr(ctx, "slot", None) is not None
        and getattr(ctx, "team", None) is not None
    ):
        synced = getattr(client, "_synced_cleared_legendaries", set())
        if cleared != synced:
            key = f"pokemon_b2w2_cleared_legendaries_{ctx.team}_{ctx.slot}"
            await ctx.send_msgs([{
                "cmd": "Set",
                "key": key,
                "default": [],
                "want_reply": False,
                "operations": [{"operation": "replace", "value": sorted(cleared)}],
            }])
            client._synced_cleared_legendaries = set(cleared)
    return defeated_count >= required


TMHM_HUNT_CASHIN_FLAG = 3055


async def tmhm_hunt(client: "PokemonB2W2Client", ctx: "BizHawkClientContext") -> bool:
    target = max(0, min(101, int(_get_opt(ctx, "tmhm_hunt", 60))))
    count = sum(1 for item in ctx.items_received if item.item in TM_HM_ITEM_IDS)
    return count >= target and bool(client.get_flag(TMHM_HUNT_CASHIN_FLAG))
