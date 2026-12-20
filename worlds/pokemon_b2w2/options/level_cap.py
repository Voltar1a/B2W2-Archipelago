from __future__ import annotations

from typing import Any
from Options import Choice, OptionList, Range, Toggle


class InfiniteRareCandies(Toggle):
    """Starts the player with 999 Rare Candies and automatically replenishes them upon use. Not changeable ingame."""
    display_name = "Infinite Rare Candies"
    default = False


class LevelCapType(Choice):
    """
    Controls how the level cap is enforced and increased (unlocks to Lv. 100 after Hall of Fame):
    - none: Level cap disabled.
    - badges: Gym Badges raise the cap along `progressive_level_cap` (0 to 8 badges).
    - items: Collectible 'Level Cap Upgrade' items are shuffled into the pool, raising the cap by `level_cap_item_value` each.
    - items_badge_gated: 'Level Cap Upgrade' items raise the cap, gated by your current badge milestone.
    - sphere: Dynamic cap equal to the highest boss ace level in your max reachable progression sphere.
    """
    display_name = "Level Cap Type"
    option_none = 0
    option_badges = 1
    option_items = 2
    option_items_badge_gated = 3
    option_sphere = 4
    alias_disabled = 0
    alias_off = 0
    alias_false = 0
    alias_badge = 1
    alias_item = 2
    alias_upgrades = 2
    alias_both = 3
    alias_items_with_badges = 3
    alias_items_with_badge_gating = 3
    alias_badge_gated = 3
    alias_gated = 3
    default = 0

    @classmethod
    def from_any(cls, data: Any):
        if isinstance(data, str):
            s = data.strip().lower().replace(" ", "_").replace("/", "_").replace("-", "_")
            if s in (
                "items_w_badge_gating",
                "items_with_badge_gating",
                "items_badge_gated",
                "items_and_badges",
                "both",
                "gated",
            ):
                return cls(cls.option_items_badge_gated)
        return super().from_any(data)


class LevelCapItemValue(Range):
    """How many levels each 'Level Cap Upgrade' item increases your level cap by (1 to 5)."""
    display_name = "Level Cap Item Value"
    range_start = 1
    range_end = 5
    default = 2


class AutoScaleAcquiredPokemon(Toggle):
    """When active alongside a level cap, newly acquired Pokémon added to your party below the current level cap are auto-scaled up to the cap."""
    display_name = "Auto-Scale Acquired Pokémon to Level Cap"
    default = False


class ProgressiveLevelCap(OptionList):
    """
    Defines the level cap curve across 0 to 8 Gym Badges (used by `badges`, `items`, and `items_badge_gated`):
    - normal: [13, 18, 24, 30, 33, 39, 48, 51, 59]
    - hard: [12, 16, 22, 28, 31, 37, 45, 48, 56]
    - custom: a list of 9 ascending levels (0 to 8 badges)
    """
    display_name = "Progressive Level Cap"
    default = [13, 18, 24, 30, 33, 39, 48, 51, 59]
    value: list[int]

    @classmethod
    def from_any(cls, data: Any):
        standard_caps = [13, 18, 24, 30, 33, 39, 48, 51, 59]
        hard_caps = [12, 16, 22, 28, 31, 37, 45, 48, 56]
        if data in (0, "disabled", "off", False, "false", "none", []):
            return cls(list(standard_caps))
        if data in (1, "normal", "standard", "on", True, "true", "default"):
            return cls(list(standard_caps))
        if data in (2, "hard"):
            return cls(list(hard_caps))
        if isinstance(data, (list, tuple)):
            if len(data) != 9:
                return cls(list(standard_caps))
            try:
                vals = [max(1, min(100, int(x))) for x in data]
            except (TypeError, ValueError):
                return cls(list(standard_caps))
            for i in range(1, len(vals)):
                if vals[i] < vals[i - 1]:
                    vals[i] = vals[i - 1]
            return cls(vals)
        if isinstance(data, dict):
            if len(data) != 9:
                return cls(list(standard_caps))
            vals = []
            for b in range(9):
                key = b if b in data else str(b)
                if key not in data:
                    return cls(list(standard_caps))
                try:
                    vals.append(max(1, min(100, int(data[key]))))
                except (TypeError, ValueError):
                    return cls(list(standard_caps))
            for i in range(1, len(vals)):
                if vals[i] < vals[i - 1]:
                    vals[i] = vals[i - 1]
            return cls(vals)
        return cls(list(standard_caps))
