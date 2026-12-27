from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any, Callable
from BaseClasses import Region

from .roadblocks import (
    has_basic_badge,
    has_toxic_badge,
    has_insect_badge,
    has_bolt_badge,
    has_quake_badge,
    has_jet_badge,
    has_legend_badge,
    has_wave_badge,
    has_all_badges,
    badge_count,
    has_badge_count,
    can_use_cut,
    can_use_fly,
    can_use_surf,
    can_use_strength,
    can_use_waterfall,
    can_use_dive,
    can_use_flash,
    has_dowsing_machine,
    has_bicycle,
    has_super_rod,
    has_colress_mchn,
    has_plasma_card,
    has_dna_splicers,
    has_card_key,
    can_enter_giant_chasm,
    can_access_black_tower,
    can_access_white_treehollow,
    can_battle_benga,
    can_travel_by_ship,
    can_travel_by_plane,
    can_access_top_trainer,
    can_access_legendary_location,
    check_goal_completion,
    can_enter_hall_of_fame,
)
from .location_rules import LOCATION_RULES
from .unova import (
    ConnectionInfo,
    REGION_LIST,
    REGION_CONNECTIONS,
    infer_region_from_name,
)

if TYPE_CHECKING:
    from .. import PokemonB2W2World


# Version-exclusive locations
BLACK2_EXCLUSIVE_LOCATIONS: frozenset[str] = frozenset({
    "Route 4 - Item near sign in the west",
    "Route 4 - Item hill on western side",
    "Route 4 - Item south of Roughnecks in the west",
    "Route 4 - Item 2F of second house on right",
    "Route 4 - Gift from Ace Trainer in first house on right",
    "Route 4 - Gift from Black Belt in 2F of first left house",
    "Route 4 - Gift from maid in third house on right (Guess Pokémon cry)",
    "Route 4 - Fisherman Hubert by water in southwest top",
    "Route 4 - Breeder Irene by Castelia Gate",
    "Route 4 - Hidden item western area between stairways southeast of rest house",
    "Route 4 - Hidden item in deep sand between two stairways south of Policeman",
    "Route 4 - Hidden item deep sand north of fences east of the Roughnecks",
    "Route 4 - Hidden item in the middle of a deep sand patch in the west",
    "Route 4 - Hidden item western area west of Bikers in deep sand next to barricade",
    "Route 4 - Policeman Braven in south near Castelia Gate",
    "Route 4 - Policeman Dell in north near Nimbasa Gate",
    "Route 4 - Policeman Neagle south of rest house on western side",
    "Route 4 - Roughneck Joey in the west south of the stairs",
    "Route 4 - Roughneck Silvester in northwest fenced area",
    "Route 4 - Biker Stanley in the west",
    "Route 4 - Hooligans Rob & Sal by the south fence in the west",
    "Route 4 - Youngster Sinclair in the west",
    "Reversal Mountain 1F - Item in dead-end tunnel north of Battle Girl",
    "Reversal Mountain 1F - Item in dead-end tunnel east of Doctor in south of main cavern",
    "Reversal Mountain 1F - Item south of Hiker in north of main cavern",
    "Reversal Mountain 1F - Item east of Black Belt in west of main cavern",
    "Reversal Mountain 1F - Item dead-end tunnel east of Backpacker and Hiker in southwest of main cavern",
    "Reversal Mountain B1F - Item next to the Ranger",
    "Reversal Mountain B1F - Hidden item in the stalagmite below the stairs",
    "Reversal Mountain 1F - Hidden item in the stalagmite north of Backpacker and Hiker in the west",
    "Reversal Mountain 1F - Hidden item in stalagmite south of Scientist in east of main cavern",
    "Reversal Mountain 1F - Hidden item in stalagmite in the southeast of main cavern",
    "Reversal Mountain 1F - Hidden item dead end south of Ace Trainers in north of main cavern",
    "Reversal Mountain 1F - Hidden item dead-end tunnel east of Backpacker and Hiker in south",
    "Reversal Mountain 1F - Backpacker Kiyo in southwest of main cavern",
    "Reversal Mountain 1F - Backpacker Kumiko in north of main cavern",
    "Reversal Mountain B1F - Ranger Lewis to the left",
    "Reversal Mountain B1F - Gift from beating Ranger Lewis to the left",
    "Reversal Mountain 1F - Ranger Eliza in south of the main cavern",
    "Reversal Mountain 1F - Gift from beating Ranger Eliza in south of the main cavern",
    "Reversal Mountain 1F - Ace Trainer Ray in north of main cavern",
    "Reversal Mountain 1F - Ace Trainer Cora in north of main cavern",
    "Reversal Mountain 1F - Hiker Jared in north of main cavern",
    "Reversal Mountain 1F - Hiker Markus in southwest of main cavern",
    "Reversal Mountain 1F - Black Belt Corey in the west of the main cavern",
    "Reversal Mountain 1F - Battle Girl Chan in south of main cavern",
    "Reversal Mountain 1F - Doctor Derek by stairs to B1F in south of main cavern",
    "Plasma Frigate Giant Chasm - Item near Grunt in southwest of beam puzzle room left ball",
    "Plasma Frigate Giant Chasm - Item near Grunt in southwest of beam puzzle room right ball",
    "Plasma Frigate Giant Chasm - Item right of beam puzzle pit",
    "Plasma Frigate Route 21 - Item in the northeast room",
    "Plasma Frigate Route 21 - Team Plasma Grunt by teleporter in southwestern room",
    "Plasma Frigate Route 21 - Team Plasma Grunt by teleporter in northwest room",
    "Plasma Frigate Route 21 - Team Plasma Grunt between beds in northwest room",
    "Plasma Frigate Route 21 - Team Plasma Grunt next to teleporter in centre east room",
    "Plasma Frigate Route 21 - Team Plasma Grunt between beds in centre east room",
    "Plasma Frigate Route 21 - Team Plasma Grunt between beds in southwestern room",
    "Plasma Frigate Route 21 - Team Plasma Grunt southeastern room",
    "Plasma Frigate Route 21 - Team Plasma Grunt patrolling western side",
    "Plasma Frigate Route 21 - Team Plasma Grunt patrolling eastern side",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt in northeast of beam puzzle room",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt in southwest of beam puzzle room near two item balls",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt in southeast of beam puzzle room",
    "Plasma Frigate Giant Chasm - Doctor Julius in southeast of beam puzzle room",
    "Plasma Frigate Giant Chasm - Team Plasma Password Grunt northwest of beam puzzle room",
    "Plasma Frigate Giant Chasm - Team Plasma Password Grunt northwest of beam puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Password Grunt northeast of beam puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Password Grunt in southeast of beam puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Password Grunt southeast of beam puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Password Grunt north of beam puzzle pit",
    "Plasma Frigate Giant Chasm - Gift from Team Plasma Password Grunt north of beam puzzle pit",
    "Mistralton City - Item south of runway between greenhouses",
    'Victory Road Section 3 (Cave) - Gift from beating Ranger Eddie accessed from southeast of League gate',
    'Victory Road Section 3 (Cave) - Gift from beating Ranger Elle northwest lower',
    'Victory Road Section 2 (Black Bridge) - Item northwest',
    'Victory Road Section 4 (Mountain) - Item outside Flash cave',
    'Victory Road Section 2 (Black Bridge) - Item southwest',
    'Victory Road Section 3 (Cave) - Item north in Flash section',
    'Victory Road Bonus (Grove) - Item southwestern corner',
    'Victory Road Bonus (Grove) - Item northeastern corner',
    'Victory Road Bonus (White Bridge) - Item southeast of cave entrance',
    'Victory Road Section 2 (Black Bridge) - Item southeast',
    'Victory Road Section 4 (Mountain) - Item far southeast of League exit',
    'Victory Road Section 3 (Cave) - Item southeast across pond in Flash section',
    'Victory Road Section 4 (Mountain) - Item up second set of stairs north in southwest',
    'Victory Road Section 3 (Cave) - Hidden item south in Flash section',
    'Victory Road Section 3 (Cave) - Hidden item east across pond in Flash section',
    'Victory Road Section 4 (Mountain) - Hidden item southwest halfway up stairs east of Battle Girl',
    'Victory Road Section 4 (Mountain) - Hidden item southeast of League gate in rock',
    'Victory Road Section 3 (Cave) - Hidden item southeast',
    'Victory Road Section 3 (Cave) - Hidden item in rock in southwest',
    'Victory Road Section 1 (Ruins) - Ace Trainer Billy in southeast',
    'Victory Road Section 1 (Ruins) - Psychic Alia in north',
    'Victory Road Section 2 (Black Bridge) - Ace Trainer Beckett north',
    'Victory Road Section 2 (Black Bridge) - Ace Trainer Shelly centre',
    'Victory Road Section 2 (Black Bridge) - Veteran Cathy southwest',
    'Victory Road Section 2 (Black Bridge) - Doctor Logan northwest',
    'Victory Road Section 3 (Cave) - Ace Trainer Webster in southeast',
    'Victory Road Section 3 (Cave) - Ace Trainer Shanta in southeast',
    'Victory Road Section 4 (Mountain) - Veteran Sterling outside League gate atop stairs',
    'Victory Road Section 4 (Mountain) - Veteran Portia outside League gate below stairs',
    'Victory Road Section 4 (Mountain) - Ace Trainer Caroll down stairs southeast of League gate',
    'Victory Road Section 4 (Mountain) - Black Belt Martell down stairs far southeast of League gate',
    'Victory Road Section 4 (Mountain) - Ace Trainer Elmer southwest up stairs',
    'Victory Road Section 4 (Mountain) - Battle Girl Chalina halfway up stairs in southwest',
    'Victory Road Bonus (White Bridge) - Ace Trainer Pierce by water',
    'Victory Road Bonus (Grove) - Ace Trainer Chandra north',
    'Victory Road Section 3 (Cave) - Veteran Abraham southwest',
    'Victory Road Section 1 (Grove) - Ace Trainer Jamie centre',
    'Victory Road Section 1 (Grove) - Psychic Al south',
    'Victory Road Section 3 (Cave) - Ranger Eddie accessed from southeast of League gate',
    'Victory Road Section 3 (Cave) - Ranger Elle northwest lower',
})

WHITE2_EXCLUSIVE_LOCATIONS: frozenset[str] = frozenset({
    "Route 4 - Item between two houses in central ruins",
    "Route 4 - Item northwest ruins",
    "Route 4 - Item hidden behind Pokéfan in northeast of ruins",
    "Route 4 - Item inside Cottonee trade house",
    "Route 4 - Gift from Ace Trainer in first house east of ruins crossroads",
    "Route 4 - Gift from Black Belt in house in the far southeast of ruins",
    "Route 4 - Gift from maid in southwest house (Guess Pokémon cry)",
    "Route 4 - Fisherman Hubert at south water top",
    "Route 4 - Breeder Irene along road in the south",
    "Route 4 - Hidden item in deep sand in southwest of ruins",
    "Route 4 - Hidden item northwest of crossroads along ruins road",
    "Route 4 - Hidden item far east deep sand in ruins",
    "Route 4 - Hidden item southeast of ruins between two houses",
    "Route 4 - Hidden item west of Pokéfan in east of ruins",
    "Route 4 - Rich Boy Keenan along ruins road to the west",
    "Route 4 - Backpacker Roland along road north of ruins",
    "Route 4 - Backpacker Rachel east along ruins road",
    "Route 4 - Pokéfan Norbert in far southeast of ruins",
    "Route 4 - Pokéfan Sachiko in northeast ruins",
    "Route 4 - Twins Tara & Val at start of ruins road",
    "Route 4 - Backpacker Clifford in southeast on road",
    "Route 4 - Lady Lina in central ruins",
    "Reversal Mountain 1F - Item above Hiker in the southeast",
    "Reversal Mountain 1F - Item in the west southeast of male Backpacker and Hiker",
    "Reversal Mountain 1F - Item northwest of Black Belt southwest of Ace Trainers",
    "Reversal Mountain 1F - Item south of Scientist in northeast",
    "Reversal Mountain 1F - Item in the west east of the entrance",
    "Reversal Mountain B1F - Item near the entrance to 1F",
    "Reversal Mountain B1F - Hidden item in a rock near the big rock",
    "Reversal Mountain 1F - Hidden item rock centre-east by B1F stairs",
    "Reversal Mountain 1F - Hidden item north in southern dead end west of Ace Trainers, in a rock",
    "Reversal Mountain 1F - Hidden item north in rock west of Ace Trainers",
    "Reversal Mountain 1F - Hidden item in central west, northeast of Battle Girl",
    "Reversal Mountain 1F - Hidden item far southeast in a rock",
    "Reversal Mountain 1F - Backpacker Kiyo in west",
    "Reversal Mountain 1F - Backpacker Kumiko southeast",
    "Reversal Mountain 1F - Ranger Lewis in the southwest",
    "Reversal Mountain 1F - Gift from beating Ranger Lewis in the southwest",
    "Reversal Mountain B1F - Ranger Eliza in the northwest",
    "Reversal Mountain B1F - Gift from beating Ranger Eliza in the northwest",
    "Reversal Mountain 1F - Ace Trainer Ray in north",
    "Reversal Mountain 1F - Ace Trainer Cora in north",
    "Reversal Mountain 1F - Hiker Jared southeast",
    "Reversal Mountain 1F - Hiker Markus in west",
    "Reversal Mountain 1F - Black Belt Corey centre east",
    "Reversal Mountain 1F - Battle Girl Chan central west",
    "Reversal Mountain 1F - Doctor Derek in south",
    "Plasma Frigate Giant Chasm - Item near Grunt in southeast of beam puzzle room right ball",
    "Plasma Frigate Giant Chasm - Item near Grunt in southeast of beam puzzle room left ball",
    "Plasma Frigate Route 21 - Item left big room",
    "Plasma Frigate Giant Chasm - Item in the yellow warp panel to left of the puzzle pit",
    "Plasma Frigate Route 21 - Team Plasma Grunt patrolling on right",
    "Plasma Frigate Route 21 - Team Plasma Grunt patrolling on left",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt northwest of beam puzzle room",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt northeast of beam puzzle room",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt top left of puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt northeast of beam puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt centre left of puzzle pit",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt in southwest of beam puzzle room near Doctor",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt in southeast of beam puzzle room near two item balls",
    "Plasma Frigate Giant Chasm - Team Plasma Grunt centre right of puzzle pit",
    "Plasma Frigate Giant Chasm - Doctor Julius in southwest of beam puzzle room",
    "Plasma Frigate Route 21 - Team Plasma Password Grunt in bottom right room between beds",
    "Plasma Frigate Route 21 - Team Plasma Password Grunt at bottom of left big room",
    "Plasma Frigate Route 21 - Team Plasma Password Grunt in top left room",
    "Plasma Frigate Route 21 - Team Plasma Password Grunt on right of bottom right room",
    "Plasma Frigate Route 21 - Team Plasma Password Grunt in top right room",
    "Plasma Frigate Route 21 - Team Plasma Password Grunt in left big room middle",
    "Plasma Frigate Route 21 - Gift from Team Plasma Password Grunt in left big room middle",
    "Mistralton City - Item south of runway between fields",
    'Victory Road Section 4 (Cave) - Gift from beating Ranger Eddie accessed from southeast of League gate',
    'Victory Road Section 4 (Cave) - Gift from beating Ranger Elle northwest lower',
    'Victory Road Bonus (Black Bridge) - Item east of entrance',
    'Victory Road Section 5 (Mountain) - Item outside Flash cave',
    'Victory Road Bonus (Black Bridge) - Item near Ace Trainer by water',
    'Victory Road Section 4 (Cave) - Item north in Flash section',
    'Victory Road Section 2 (Grove) - Item southwestern corner',
    'Victory Road Section 2 (Grove) - Item northeastern corner',
    'Victory Road Section 3 (White Bridge) - Item southeast of cave entrance',
    'Victory Road Bonus (Black Bridge) - Item across water in southeast',
    'Victory Road Section 5 (Mountain) - Item far southeast of League exit',
    'Victory Road Section 4 (Cave) - Item southeast across pond in Flash section',
    'Victory Road Section 5 (Mountain) - Item up second set of stairs north in southwest',
    'Victory Road Section 4 (Cave) - Hidden item south in Flash section',
    'Victory Road Section 4 (Cave) - Hidden item east across pond in Flash section',
    'Victory Road Section 5 (Mountain) - Hidden item southwest halfway up stairs east of Battle Girl',
    'Victory Road Section 5 (Mountain) - Hidden item southeast of League gate in rock',
    'Victory Road Section 4 (Cave) - Hidden item southeast',
    'Victory Road Section 4 (Cave) - Hidden item in rock in southwest',
    'Victory Road Section 1 - Ace Trainer Jamie centre',
    'Victory Road Section 1 - Psychic Al northwest',
    'Victory Road Section 1 (Black Bridge) - Ace Trainer Billy past Strength boulder',
    'Victory Road Bonus (Black Bridge) - Psychic Alia north',
    'Victory Road Section 2 (Grove) - Ace Trainer Beckett north',
    'Victory Road Section 2 (Grove) - Ace Trainer Shelly south',
    'Victory Road Section 3 (White Bridge) - Veteran Cathy by entrance',
    'Victory Road Section 3 (White Bridge) - Doctor Logan north',
    'Victory Road Section 4 (Cave) - Ace Trainer Webster in southeast',
    'Victory Road Section 4 (Cave) - Ace Trainer Shanta in southeast',
    'Victory Road Section 5 (Mountain) - Veteran Sterling outside League gate atop stairs',
    'Victory Road Section 5 (Mountain) - Veteran Portia outside League gate below stairs',
    'Victory Road Section 5 (Mountain) - Ace Trainer Caroll down stairs southeast of League gate',
    'Victory Road Section 5 (Mountain) - Black Belt Martell down stairs far southeast of League gate',
    'Victory Road Section 5 (Mountain) - Ace Trainer Elmer southwest up stairs',
    'Victory Road Section 5 (Mountain) - Battle Girl Chalina halfway up stairs in southwest',
    'Victory Road Bonus (Black Bridge) - Ace Trainer Pierce by water',
    'Victory Road Bonus (Black Bridge) - Ace Trainer Chandra across water in southeast',
    'Victory Road Section 4 (Cave) - Veteran Abraham southwest',
    'Victory Road Section 4 (Cave) - Ranger Eddie accessed from southeast of League gate',
    'Victory Road Section 4 (Cave) - Ranger Elle northwest lower',
})

_RULE_PARAM_COUNTS: dict[Any, int] = {}

HABITAT_LIST_LOCATIONS: frozenset[str] = frozenset({
    "Pinwheel Forest Inside - Gift from scientist after Habitat List south",
    "Route 3 - Gift from school Kid after Habitat List in the north",
    "Virbank Complex - Gift from girl at southernmost end after filling Habitat List",
    "Reversal Mountain 1F - Gift from scientist after Habitat List in northeast of main cavern",
})


def create_regions_and_locations(world: "PokemonB2W2World") -> dict[str, Region]:
    from ..locations import (
        PokemonB2W2Location,
        BASE_LOCATION_TABLE,
        TRAINER_LOCATION_TABLE,
        WORLD_LEADER_LOCATION_TABLE,
        WORLD_LEADER_TRAINER_LOCATION_TABLE,
        get_starting_town_bianca_location,
        get_starting_town_hugh_location,
        get_driftveil_chateau_location,
        get_castelia_street_11f_location,
        get_humilau_couple_location,
        SANITY_LOCATION_TABLE,
    )
    from ..locations.items import HIDDEN_ITEM_LOCATIONS
    from itertools import chain

    v_opt = getattr(world.options, "version", None)
    v_key = v_opt.current_key if v_opt is not None else "black2"
    player = world.player

    regions: dict[str, Region] = {
        name: Region(name, player, world.multiworld)
        for name in REGION_LIST
    }

    # Connect regions (reroute Menu -> starting_town when Starting Town Randomisation is active)
    starting_town = getattr(world, "starting_town", "Aspertia City")
    if starting_town not in regions:
        starting_town = "Aspertia City"

    from .roadblocks import (
        extra_logic_tier,
        can_use_rock_smash,
        can_enter_pwt,
        can_pass_chargestone_bridge,
        can_fly_to_lentimas,
        can_enter_marine_tube,
        can_pass_route_4_colress,
        can_pass_village_bridge,
        can_pass_striaton_route_3,
        can_pass_nacrene_pinwheel,
        can_access_pinwheel_east,
        can_enter_liberty_garden,
        can_use_main_boulder_link,
        can_use_extra_cave_link,
        can_board_plasma_frigate,
        can_pass_giant_chasm_to_route_23,
        can_access_spring,
        can_access_summer,
        can_access_autumn,
        can_access_winter,
    )
    el_tier = extra_logic_tier(world)
    el_main = (el_tier & 1) != 0
    el_post = (el_tier & 2) != 0
    el_caves = el_tier >= 3
    flash_opt = getattr(world.options, "flash_logic", None)
    flash_req = True if flash_opt is None else bool(flash_opt.value)
    sf_for_lib = bool(getattr(getattr(world.options, "world_leaders", None), "value", False)) or (
        "living_legend" in world._get_active_goals()
    )
    _always_false = lambda _s: False
    _fast_rules: dict[Any, Any] = {
        can_use_cut: (lambda s, p=player: s.has("HM01 Cut", p)),
        can_use_fly: (lambda s, p=player: s.has("HM02 Fly", p)),
        can_use_surf: (lambda s, p=player: s.has("HM03 Surf", p)),
        can_use_strength: (lambda s, p=player: s.has("HM04 Strength", p)),
        can_use_flash: (lambda s, p=player: s.has("TM70 Flash", p)) if flash_req else None,
        has_basic_badge: (lambda s, p=player: s.has("Basic Badge", p)),
        has_toxic_badge: (lambda s, p=player: s.has("Toxic Badge", p)),
        has_insect_badge: (lambda s, p=player: s.has("Insect Badge", p)),
        has_bolt_badge: (lambda s, p=player: s.has("Bolt Badge", p)),
        has_quake_badge: (lambda s, p=player: s.has("Quake Badge", p)),
        has_jet_badge: (lambda s, p=player: s.has("Jet Badge", p)),
        has_legend_badge: (lambda s, p=player: s.has("Legend Badge", p)),
        has_wave_badge: (lambda s, p=player: s.has("Wave Badge", p)),
        can_pass_chargestone_bridge: (lambda s, p=player: s.has("Quake Badge", p)),
        can_fly_to_lentimas: (lambda s, p=player: s.has("Jet Badge", p)),
        can_enter_marine_tube: (lambda s, p=player: s.has("Legend Badge", p)),
        can_travel_by_ship: (lambda s, p=player: s.has("Toxic Badge", p)),
        can_travel_by_plane: (lambda s, p=player: s.has("Jet Badge", p)),
        can_enter_giant_chasm: (lambda s, p=player: s.has("Plasma Card", p)),
        can_pass_giant_chasm_to_route_23: (lambda s, p=player: s.has("DNA Splicers", p)),
        can_pass_route_4_colress: (lambda s, p=player: s.has("Insect Badge", p)),
        can_access_spring: (lambda s, p=player: s.has("Spring", p)),
        can_access_summer: (lambda s, p=player: s.has("Summer", p)),
        can_access_autumn: (lambda s, p=player: s.has("Autumn", p)),
        can_access_winter: (lambda s, p=player: s.has("Winter", p)),
        can_board_plasma_frigate: None,
        can_use_rock_smash: (lambda s, p=player: s.has("TM94 Rock Smash", p)) if el_main else None,
        can_enter_pwt: (lambda s, p=player: s.has("Member Card", p)) if el_main else None,
        can_pass_village_bridge: (lambda s, p=player: s.has("HM03 Surf", p) or s.has("Vs. Recorder", p)) if el_main else None,
        can_enter_liberty_garden: (lambda s, p=player: s.has("Liberty Pass", p)) if (el_main and sf_for_lib) else None,
        can_use_main_boulder_link: None if el_main else _always_false,
        can_use_extra_cave_link: None if el_caves else _always_false,
        can_pass_striaton_route_3: (lambda s, p=player: s.has("Parcel", p)) if el_post else None,
        can_pass_nacrene_pinwheel: (lambda s, p=player: s.has("HM01 Cut", p)) if el_post else None,
        can_access_pinwheel_east: (lambda s, p=player: s.has("Spring", p)) if el_post else None,
    }
    _sentinel = object()

    for conn in REGION_CONNECTIONS:
        src = regions[conn.source]
        dst_name = starting_town if (conn.source == "Menu" and conn.destination == "Aspertia City") else conn.destination
        dst = regions[dst_name]
        conn_name = conn.name or f"{conn.source} -> {dst_name}"
        if conn.rule is not None:
            rule_fn = conn.rule
            fast = _fast_rules.get(rule_fn, _sentinel)
            if fast is not _sentinel:
                if fast is None:
                    src.connect(dst, conn_name)
                else:
                    src.connect(dst, conn_name, fast)
            else:
                param_count = _RULE_PARAM_COUNTS.get(rule_fn)
                if param_count is None:
                    param_count = len(inspect.signature(rule_fn).parameters)
                    _RULE_PARAM_COUNTS[rule_fn] = param_count
                if param_count >= 3:
                    src.connect(dst, conn_name, lambda state, fn=rule_fn, p=player, w=world: fn(state, p, w))
                else:
                    src.connect(dst, conn_name, lambda state, fn=rule_fn, p=player: fn(state, p))
        else:
            src.connect(dst, conn_name)

    world.multiworld.regions.extend(regions.values())

    dowsing_opt = getattr(world.options, "dowsing_machine_logic", None)
    dowsing_required = dowsing_opt is None or int(getattr(dowsing_opt, "value", dowsing_opt)) != 2
    dowsing_single_rule = (lambda state, p=player: state.has("Dowsing Machine", p)) if dowsing_required else None
    dowsing_pair_fn = (lambda state, p: state.has("Dowsing Machine", p)) if dowsing_required else None
    rule_cache: dict[str, Callable[[Any], bool] | None] = {}

    def make_access_rule(loc_name: str, base_rule):
        if loc_name in rule_cache:
            return rule_cache[loc_name]
        is_hidden = dowsing_required and (loc_name in HIDDEN_ITEM_LOCATIONS)
        rule_cb = LOCATION_RULES.get(loc_name)
        if base_rule is None and rule_cb is None:
            compiled = dowsing_single_rule if is_hidden else None
        elif base_rule is None and not is_hidden:
            compiled = lambda state, cb=rule_cb, p=player, w=world: cb(state, p, w)
        else:
            tags = []
            if base_rule is not None:
                tags.append(base_rule)
            if is_hidden:
                tags.append(dowsing_pair_fn)
            if rule_cb is not None:
                tags.append(lambda state, p, cb=rule_cb, w=world: cb(state, p, w))
            if len(tags) == 1:
                t0 = tags[0]
                compiled = lambda state, fn0=t0, p=player: fn0(state, p)
            elif len(tags) == 2:
                t0, t1 = tags
                compiled = lambda state, fn0=t0, fn1=t1, p=player: fn0(state, p) and fn1(state, p)
            else:
                tag_tuple = tuple(tags)
                compiled = lambda state, fns=tag_tuple, p=player: all(fn(state, p) for fn in fns)
        rule_cache[loc_name] = compiled
        return compiled

    is_b2 = v_key in ("black2", "black_2", "b2")
    is_w2 = v_key in ("white2", "white_2", "w2")
    excluded_by_version = WHITE2_EXCLUSIVE_LOCATIONS if is_b2 else (BLACK2_EXCLUSIVE_LOCATIONS if is_w2 else frozenset())

    goal_opt_pre = getattr(world.options, "goal", None)
    if hasattr(goal_opt_pre, "value") and isinstance(goal_opt_pre.value, set):
        pre_goals = set(goal_opt_pre.value)
    elif hasattr(goal_opt_pre, "current_key"):
        pre_goals = {goal_opt_pre.current_key}
    elif isinstance(goal_opt_pre, (list, set, tuple)):
        pre_goals = set(goal_opt_pre)
    else:
        pre_goals = {"champion"}
    extra_logic_full = int(getattr(getattr(world.options, "extra_logic", None), "value", 0)) >= 2
    remove_postgame = bool(pre_goals) and pre_goals.issubset({"champion", "iris"})
    remove_postgame_areas = remove_postgame and not extra_logic_full

    from ..locations.items import OVERWORLD_ITEM_LOCATIONS
    from ..locations.gifts import NPC_GIFT_LOCATIONS, TM_REWARD_LOCATIONS
    overworld_enabled = getattr(world.options, "shuffle_overworld_items", None) is None or bool(world.options.shuffle_overworld_items.value)
    gifts_enabled = getattr(world.options, "shuffle_npc_gifts", None) is None or bool(world.options.shuffle_npc_gifts.value)
    hidden_enabled = getattr(world.options, "hidden_items", None) is None or bool(world.options.hidden_items.value)
    habitat_enabled = getattr(world.options, "habitat_list_checks", None) is None or bool(world.options.habitat_list_checks.value)
    sf_opt = getattr(world.options, "world_leaders", None)
    sf_enabled = bool(getattr(sf_opt, "value", False)) or ("living_legend" in pre_goals)
    trainers_enabled = bool(getattr(getattr(world.options, "trainersanity", None), "value", 0))

    # Place AP Event locations & locked progression items for flag-dependent story/quest triggers
    from BaseClasses import ItemClassification as _IC
    from ..items import PokemonB2W2Item
    from .roadblocks import has_level_cap_for_tier as _hlc_ev, can_enter_hall_of_fame as _chof_ev, has_super_rod as _hsr_ev, can_use_strength as _cus_ev
    leg_hunt_on = "legendary_hunt" in pre_goals
    if leg_hunt_on:
        from .roadblocks import _DEFAULT_LEGENDARIES
        _leg_opt = getattr(world.options, "legendary_hunt_allowed", None)
        _allowed_legs = (
            set(_leg_opt.value)
            if (_leg_opt is not None and hasattr(_leg_opt, "value") and _leg_opt.value)
            else set(_DEFAULT_LEGENDARIES)
        )
    else:
        _allowed_legs = set()
    _EVENT_DEFS: list[tuple[str, str, str, Any]] = [
        ("Event: Defeat Cheren", "Defeat Cheren", "Aspertia Gym", None),
        ("Event: Defeat Roxie", "Defeat Roxie", "Virbank Gym", lambda s, p=world.player, w=world: _hlc_ev(s, p, w, 1)),
        ("Event: Defeat Virbank Harbour Grunt", "Defeat Virbank Harbour Grunt", "Virbank City", lambda s, p=world.player: s.has("Defeat Roxie", p)),
        ("Event: Defeat Skyla", "Defeat Skyla", "Mistralton Gym", lambda s, p=world.player, w=world: _hlc_ev(s, p, w, 5)),
        ("Event: Defeat Marlon", "Defeat Marlon", "Humilau Gym", lambda s, p=world.player, w=world: _hlc_ev(s, p, w, 7)),
        ("Event: Clear PWT Plasma Frigate", "Clear PWT Plasma Frigate", "Plasma Frigate (PWT)", None),
        ("Event: Defeat Ghetsis", "Defeat Ghetsis", "Giant Chasm - Post-Frigate", None),
        ("Event: Enter Hall of Fame", "Hall of Fame", "Pokemon League", lambda s, p=world.player, w=world: not getattr(w, "_evaluating_pre_goal", False) and _hlc_ev(s, p, w, 8)),
        ("Event: Defeat Undella Hugh (Post-Game)", "Defeat Undella Hugh (Post-Game)", "Undella Town", lambda s, p=world.player, w=world: _chof_ev(s, p, w)),
        ("Event: Talk to Anville Girl", "Talk to Anville Girl", "Anville Town", None),
        ("Event: Find Musical Theatre Pansage", "Find Musical Theatre Pansage", "Nimbasa City", lambda s, p=world.player: s.has("Talk to Anville Girl", p)),
        ("Event: Start Celestial Tower Quest", "Start Celestial Tower Quest", "Aspertia City" if starting_town == "Humilau City" else "Humilau City", lambda s, p=world.player, w=world: _chof_ev(s, p, w)),
        ("Event: Ring Celestial Tower Bell", "Ring Celestial Tower Bell", "Celestial Tower", lambda s, p=world.player: s.has("Start Celestial Tower Quest", p)),
        ("Event: Open Cave of Being", "Open Cave of Being", "Route 20 - Waterfall", None),
        ("Event: Meet Runner (Skyarrow Bridge)", "Meet Runner (Skyarrow Bridge)", "Skyarrow Bridge", None),
        ("Event: Meet Runner (Driftveil Drawbridge)", "Meet Runner (Driftveil Drawbridge)", "Driftveil Drawbridge", lambda s, p=world.player: s.has("Meet Runner (Skyarrow Bridge)", p)),
        ("Event: Meet Runner (Tubeline Bridge)", "Meet Runner (Tubeline Bridge)", "Tubeline Bridge", lambda s, p=world.player: s.has("Meet Runner (Driftveil Drawbridge)", p)),
        ("Event: Meet Runner (Village Bridge)", "Meet Runner (Village Bridge)", "Village Bridge - West", lambda s, p=world.player: s.has("Meet Runner (Tubeline Bridge)", p)),
        ("Event: Meet Runner (Marvelous Bridge)", "Meet Runner (Marvelous Bridge)", "Marvelous Bridge", lambda s, p=world.player: s.has("Meet Runner (Village Bridge)", p)),
        ("Event: Meet Runner (Marine Tube)", "Meet Runner (Marine Tube)", "Marine Tube", lambda s, p=world.player: s.has("Meet Runner (Marvelous Bridge)", p)),
    ]
    if gifts_enabled and not remove_postgame_areas:
        _EVENT_DEFS.append(("Event: Meet Route 8 Fisherman", "Meet Route 8 Fisherman", "Route 8", lambda s, p=world.player: _hsr_ev(s, p)))
    if not remove_postgame_areas:
        _EVENT_DEFS.append(("Event: Awaken Dragonspiral Dragon", "Awaken Dragonspiral Dragon", "Dragonspiral Tower", lambda s, p=world.player: s.has("Dark Stone", p) or s.has("Light Stone", p)))
    if leg_hunt_on and bool(_allowed_legs & {"regirock", "registeel", "regice", "registeel_regice", "regigigas"}):
        _EVENT_DEFS.append(("Event: Catch Regirock", "Catch Regirock", "Clay Tunnel - Surf", lambda s, p=world.player, w=world: _cus_ev(s, p, w)))
    if leg_hunt_on and bool(_allowed_legs & {"registeel", "registeel_regice", "regigigas"}):
        _EVENT_DEFS.append(("Event: Catch Registeel", "Catch Registeel", "Clay Tunnel - Surf", lambda s, p=world.player: s.has("Catch Regirock", p) and s.has("Iron Key", p)))
    if leg_hunt_on and bool(_allowed_legs & {"regice", "registeel_regice", "regigigas"}):
        _EVENT_DEFS.append(("Event: Catch Regice", "Catch Regice", "Clay Tunnel - Surf", lambda s, p=world.player: s.has("Catch Regirock", p) and s.has("Iceberg Key", p)))
    for _ev_loc_name, _ev_item_name, _ev_reg_name, _ev_rule in _EVENT_DEFS:
        _ev_reg = regions.get(_ev_reg_name)
        if _ev_reg is not None:
            _ev_loc = PokemonB2W2Location(world.player, _ev_loc_name, None, _ev_reg)
            if _ev_rule is not None:
                _ev_loc.access_rule = _ev_rule
            _ev_loc.place_locked_item(PokemonB2W2Item(_ev_item_name, _IC.progression, None, world.player))
            _ev_reg.locations.append(_ev_loc)

    excluded_postgame_locations: set[str] = set()

    if remove_postgame:
        # Determine locations that are logically only accessible after the goal is completed
        world._evaluating_pre_goal = True
        try:
            from collections import deque
            from BaseClasses import CollectionState
            from ..items import PROGRESSION_ITEM_TABLE, TM_ITEM_TABLE
            test_state = CollectionState(world.multiworld)
            for item_name in PROGRESSION_ITEM_TABLE:
                test_state.collect(world.create_item(item_name), prevent_sweep=True)
            # Collect enough Level Cap Upgrades to reach max level cap when level_cap_type is item-based
            for _ in range(100):
                test_state.collect(world.create_item("Level Cap Upgrade"), prevent_sweep=True)
            for item_name in TM_ITEM_TABLE:
                test_state.collect(world.create_item(item_name), prevent_sweep=True)
            test_state.collect(world.create_item("Prop Case"), prevent_sweep=True)

            # BFS reachability of regions starting from the player's starting town
            reachable_regions: set[str] = set()
            start_reg = regions.get(starting_town) or regions.get("Aspertia City")
            if start_reg:
                queue = deque([start_reg])
                reachable_regions.add(start_reg.name)
                while queue:
                    curr = queue.popleft()
                    for exit_conn in curr.exits:
                        if exit_conn.connected_region and exit_conn.connected_region.name not in reachable_regions:
                            if exit_conn.access_rule(test_state):
                                reachable_regions.add(exit_conn.connected_region.name)
                                queue.append(exit_conn.connected_region)
                # Collect reachable pre-goal event items in fixed-point order so event-gated checks stay reachable
                _ev_prog = True
                while _ev_prog:
                    _ev_prog = False
                    for _ev_loc_name, _ev_item_name, _ev_reg_name, _ev_rule in _EVENT_DEFS:
                        if _ev_reg_name in reachable_regions and not test_state.has(_ev_item_name, world.player):
                            if _ev_rule is None or _ev_rule(test_state):
                                test_state.collect(PokemonB2W2Item(_ev_item_name, _IC.progression, None, world.player), prevent_sweep=True)
                                _ev_prog = True
                    for _r_name in list(reachable_regions):
                        _r_obj = regions.get(_r_name)
                        if not _r_obj:
                            continue
                        for exit_conn in _r_obj.exits:
                            if exit_conn.connected_region and exit_conn.connected_region.name not in reachable_regions:
                                if exit_conn.access_rule(test_state):
                                    reachable_regions.add(exit_conn.connected_region.name)
                                    _ev_prog = True

            from ..patch.world_leaders_data import WORLD_LEADERS, CHAMPION_TO_REGION
            from .roadblocks import can_access_regional_champion, can_access_living_legend_red
            sf_key_by_loc = {
                **{wl.gift_location_name: wl.key for wl in WORLD_LEADERS},
                **{wl.location_name: wl.key for wl in WORLD_LEADERS},
            }

            def _sf_rule_fn(loc_name: str, base_rule):
                sf_key = sf_key_by_loc.get(loc_name)
                if sf_key in CHAMPION_TO_REGION:
                    reg_k = CHAMPION_TO_REGION[sf_key]
                    return lambda s, rk=reg_k, br=base_rule: (br is None or br(s)) and can_access_regional_champion(rk, s, world.player, world)
                if sf_key == "red":
                    return lambda s, br=base_rule: (br is None or br(s)) and can_access_living_legend_red(s, world.player, world)
                return base_rule

            tables_to_check = [BASE_LOCATION_TABLE.items()]
            if trainers_enabled:
                tables_to_check.append(TRAINER_LOCATION_TABLE.items())
            if sf_enabled:
                if gifts_enabled:
                    tables_to_check.append(WORLD_LEADER_LOCATION_TABLE.items())
                if trainers_enabled:
                    tables_to_check.append(WORLD_LEADER_TRAINER_LOCATION_TABLE.items())

            living_room_reloc = (
                bool(getattr(getattr(world.options, "living_room_starter", None), "value", True))
                or starting_town != "Aspertia City"
            )
            _living_room_locs = {
                "Aspertia City - Gift from Bianca",
                "Aspertia City - PkMn Trainer Hugh",
                "Aspertia City - Gift from Cedric after entering Hall of Fame",
                "Aspertia City - Gift from Mom after entering Hall of Fame",
            }
            for loc_name, loc_info in chain(*tables_to_check):
                if loc_name in excluded_by_version:
                    continue
                if living_room_reloc and loc_name in _living_room_locs:
                    reg_name = starting_town
                elif starting_town == "Humilau City" and loc_name == "Humilau City - Gift from couple in central northern house after ringing Celestial Tower bell":
                    reg_name = "Aspertia City"
                else:
                    reg_name = loc_info.region or infer_region_from_name(loc_name)
                if reg_name not in reachable_regions:
                    excluded_postgame_locations.add(loc_name)
                elif loc_info.rule is not None or loc_name in LOCATION_RULES or loc_name in sf_key_by_loc:
                    rule_fn = _sf_rule_fn(loc_name, make_access_rule(loc_name, loc_info.rule))
                    if rule_fn and not rule_fn(test_state):
                        excluded_postgame_locations.add(loc_name)
        finally:
            world._evaluating_pre_goal = False

    def is_loc_allowed(name: str) -> bool:
        return name not in excluded_postgame_locations and name not in excluded_by_version

    # Place base item/gift/badge/tm locations
    living_room_active = (
        bool(getattr(getattr(world.options, "living_room_starter", None), "value", True))
        or starting_town != "Aspertia City"
    )
    for loc_name, loc_info in BASE_LOCATION_TABLE.items():
        if not is_loc_allowed(loc_name):
            continue
        if loc_name in OVERWORLD_ITEM_LOCATIONS and not overworld_enabled:
            continue
        if (loc_name in NPC_GIFT_LOCATIONS or loc_name in TM_REWARD_LOCATIONS) and not gifts_enabled:
            continue
        if loc_name in HIDDEN_ITEM_LOCATIONS and not hidden_enabled:
            continue
        if loc_name in HABITAT_LIST_LOCATIONS and not habitat_enabled:
            continue
        place_name, place_info = loc_name, loc_info
        if living_room_active and loc_name in (
            "Aspertia City - Gift from Bianca",
            "Aspertia City - Gift from Cedric after entering Hall of Fame",
            "Aspertia City - Gift from Mom after entering Hall of Fame",
        ):
            reg_name = starting_town
            if loc_name == "Aspertia City - Gift from Bianca":
                place_name, place_info = get_starting_town_bianca_location(starting_town)
        elif starting_town == "Driftveil City" and loc_name == "Driftveil City - Gift from gentleman on 25F of Driftveil Chateau Hotel":
            reg_name = "Aspertia City"
            place_name, place_info = get_driftveil_chateau_location(starting_town)
        elif starting_town == "Castelia City" and loc_name == "Castelia City - Castelia Street - Gift from guitarist in building on left 11F":
            reg_name = "Aspertia City"
            place_name, place_info = get_castelia_street_11f_location(starting_town)
        elif starting_town == "Humilau City" and loc_name == "Humilau City - Gift from couple in central northern house after ringing Celestial Tower bell":
            reg_name = "Aspertia City"
            place_name, place_info = get_humilau_couple_location(starting_town)
        else:
            reg_name = loc_info.region or infer_region_from_name(loc_name)
        region = regions.get(reg_name, regions["Aspertia City"])
        loc = PokemonB2W2Location(world.player, place_name, place_info.id, region)
        rule_fn = make_access_rule(loc_name, place_info.rule)
        if rule_fn is not None:
            loc.access_rule = rule_fn
        region.locations.append(loc)

    from ..patch.world_leaders_data import WORLD_LEADERS, CHAMPION_TO_REGION
    from .roadblocks import can_access_regional_champion, can_access_living_legend_red
    _sf_key_by_loc = {
        **{wl.gift_location_name: wl.key for wl in WORLD_LEADERS},
        **{wl.location_name: wl.key for wl in WORLD_LEADERS},
    }

    def _attach_sf_rule(loc_name: str, base_rule):
        sf_key = _sf_key_by_loc.get(loc_name)
        if sf_key in CHAMPION_TO_REGION:
            reg_k = CHAMPION_TO_REGION[sf_key]
            return lambda s, rk=reg_k, br=base_rule: (br is None or br(s)) and can_access_regional_champion(rk, s, world.player, world)
        if sf_key == "red":
            return lambda s, br=base_rule: (br is None or br(s)) and can_access_living_legend_red(s, world.player, world)
        return base_rule

    # Place World Leader post-battle Gift checks when both World Leaders and Shuffle NPC Gifts are enabled
    # (placed before Trainersanity so loc_check_info maps each sf.flag_id to its Gift check)
    if sf_enabled and gifts_enabled:
        extra_on = int(getattr(getattr(world.options, "extra_logic", None), "value", 0)) >= 2
        for loc_name, loc_info in WORLD_LEADER_LOCATION_TABLE.items():
            if not is_loc_allowed(loc_name):
                continue
            reg_name = loc_info.region or infer_region_from_name(loc_name)
            if extra_on and _sf_key_by_loc.get(loc_name) == "bugsy":
                reg_name = "Pinwheel Forest - East"
            region = regions.get(reg_name, regions["Aspertia City"])
            loc = PokemonB2W2Location(world.player, loc_name, loc_info.id, region)
            rule_fn = _attach_sf_rule(loc_name, make_access_rule(loc_name, loc_info.rule))
            if rule_fn is not None:
                loc.access_rule = rule_fn
            region.locations.append(loc)

    # Place trainer locations (including World Leaders when both World Leaders and Trainersanity are enabled)
    trainersanity_val = getattr(world.options, "trainersanity", None)
    if trainersanity_val is not None and trainersanity_val.value:
        count = int(trainersanity_val.value)
        allowed_trainers = [
            (loc_name, loc_info)
            for loc_name, loc_info in TRAINER_LOCATION_TABLE.items()
            if is_loc_allowed(loc_name)
        ]
        if sf_enabled:
            for loc_name, loc_info in WORLD_LEADER_TRAINER_LOCATION_TABLE.items():
                if is_loc_allowed(loc_name):
                    allowed_trainers.append((loc_name, loc_info))
        allowed_trainers.sort(key=lambda t: t[0])
        passthrough = getattr(world.multiworld, "re_gen_passthrough", {}).get(world.game)
        if isinstance(passthrough, dict) and "trainer_checks" in passthrough:
            trainer_id_set = set(passthrough["trainer_checks"])
            st_hugh_id = get_starting_town_hugh_location(starting_town)[1].id if living_room_active else None
            chosen_trainers = [
                t for t in allowed_trainers
                if (st_hugh_id if (st_hugh_id is not None and t[0] == "Aspertia City - PkMn Trainer Hugh") else t[1].id) in trainer_id_set
            ]
        elif count < len(allowed_trainers):
            prio_bosses = bool(getattr(getattr(world.options, "trainersanity_prioritise_bosses", None), "value", True))
            if prio_bosses:
                _story_boss_tokens = (
                    "PkMn Trainer Hugh", "Colress", "Ghetsis", "Zinzolin", "Team Plasma Shadow",
                    "Subway Boss", "PkMn Trainer Alder", "Trainer Cynthia", "Benga",
                    "Morimoto", "Nishino", "PkMn Trainer N", "Trainer N",
                )
                tiers: list[list[tuple[str, Any]]] = [[], [], [], [], []]
                for item in allowed_trainers:
                    ln = item[0]
                    if ln in WORLD_LEADER_TRAINER_LOCATION_TABLE:
                        tiers[0].append(item)
                    elif any(tok in ln for tok in _story_boss_tokens):
                        tiers[1].append(item)
                    elif "Gym Leader " in ln:
                        tiers[2].append(item)
                    elif "Elite Four " in ln or "Champion Iris" in ln:
                        tiers[3].append(item)
                    else:
                        tiers[4].append(item)
                chosen_trainers = []
                for bucket in tiers:
                    if len(chosen_trainers) >= count:
                        break
                    need = count - len(chosen_trainers)
                    if len(bucket) <= need:
                        chosen_trainers.extend(bucket)
                    else:
                        chosen_trainers.extend(world.random.sample(bucket, need))
            else:
                chosen_trainers = world.random.sample(allowed_trainers, count)
        else:
            chosen_trainers = allowed_trainers

        for loc_name, loc_info in chosen_trainers:
            place_name, place_info = loc_name, loc_info
            if living_room_active and loc_name == "Aspertia City - PkMn Trainer Hugh":
                reg_name = starting_town
                place_name, place_info = get_starting_town_hugh_location(starting_town)
            else:
                reg_name = loc_info.region or infer_region_from_name(loc_name)
            region = regions.get(reg_name, regions[starting_town])
            loc = PokemonB2W2Location(world.player, place_name, place_info.id, region)
            rule_fn = _attach_sf_rule(loc_name, make_access_rule(loc_name, place_info.rule))
            if rule_fn is not None:
                loc.access_rule = rule_fn
            region.locations.append(loc)

    # Place sanity locations when implemented
    for loc_name, loc_info in SANITY_LOCATION_TABLE.items():
        if not is_loc_allowed(loc_name):
            continue
        reg_name = loc_info.region or infer_region_from_name(loc_name)
        region = regions.get(reg_name, regions["Aspertia City"])
        loc = PokemonB2W2Location(world.player, loc_name, loc_info.id, region)
        rule_fn = make_access_rule(loc_name, loc_info.rule)
        if rule_fn is not None:
            loc.access_rule = rule_fn
        region.locations.append(loc)

    # Exclude locations that only unlock strictly postgame if the goal is only Champion
    goal_opt = getattr(world.options, "goal", None)
    if hasattr(goal_opt, "value") and isinstance(goal_opt.value, set):
        active_goals = set(goal_opt.value)
    elif hasattr(goal_opt, "current_key"):
        active_goals = {goal_opt.current_key}
    elif isinstance(goal_opt, (list, set, tuple)):
        active_goals = set(goal_opt)
    else:
        active_goals = {"champion"}

    if active_goals.issubset({"champion", "iris"}):
        from BaseClasses import LocationProgressType
        extra_logic_on = int(getattr(getattr(world.options, "extra_logic", None), "value", 0)) >= 2
        if extra_logic_on:
            post_game_regions = {"Nature Preserve", "N's Castle"}
        else:
            post_game_regions = {
                "Route 1", "Route 2", "Route 3", "Nuvema Town", "Accumula Town", "Striaton City",
                "Dreamyard", "Pinwheel Forest", "Pinwheel Forest Outside", "Nacrene City",
                "Route 17", "Route 18", "P2 Laboratory", "Nature Preserve",
                "N's Castle",
            }
        post_game_locs = {
            "Floccesy Town - PkMn Trainer Alder",
            "Undella Town - Trainer Cynthia",
        }
        for region in regions.values():
            is_post_game_reg = region.name in post_game_regions
            for loc in region.locations:
                if is_post_game_reg or loc.name in post_game_locs or "Rematch" in loc.name or "Post-Game" in loc.name or "Hall of Fame" in loc.name:
                    loc.progress_type = LocationProgressType.EXCLUDED

    return regions


# Evaluate actual region reachability from Menu using REGION_CONNECTIONS and current items
def compute_reachable_regions(
    slot_data: dict[str, Any],
    received_item_counts: dict[str, int],
) -> set[str]:
    opts_raw: dict[str, Any] = {}
    if isinstance(slot_data, dict):
        # Support both top-level slot_data keys and nested slot_data["options"]
        for k, v in slot_data.items():
            if k not in ("options", "region_caps", "region_distances", "sphere_cap_milestones", "pokemon_locations", "trainer_checks", "world_leader_info"):
                opts_raw[k] = v
        if isinstance(slot_data.get("options"), dict):
            opts_raw.update(slot_data["options"])

    class _LiveOpt:
        def __init__(self, val: Any) -> None:
            self.value = set(val) if isinstance(val, list) else val
            self.current_key = str(val) if isinstance(val, str) else ""

        def __bool__(self) -> bool:
            return bool(self.value)

        def __int__(self) -> int:
            return int(self.value)

    class _LiveOptions:
        pass

    live_opts = _LiveOptions()
    for k, v in opts_raw.items():
        setattr(live_opts, k, _LiveOpt(v))
    if not hasattr(live_opts, "version"):
        setattr(live_opts, "version", _LiveOpt(slot_data.get("version", "black2")))

    class _LiveWorld:
        def __init__(self) -> None:
            self.options = live_opts
            self.starting_town = str(slot_data.get("starting_town", "Aspertia City"))
            self._evaluating_pre_goal = False
            g = slot_data.get("goal", ["champion"])
            self._active_goals = {str(x).lower() for x in (g if isinstance(g, (list, set, tuple)) else [g])}

        def _get_active_goals(self) -> set[str]:
            return self._active_goals

    live_world = _LiveWorld()

    # Include starting season/day in case they aren't explicitly in received_item_counts
    counts = dict(received_item_counts)
    seasons = ("Spring", "Summer", "Autumn", "Winter")
    days = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
    st_season = slot_data.get("starting_season")
    if isinstance(st_season, int) and 0 <= st_season < len(seasons):
        counts.setdefault(seasons[st_season], 1)
    elif isinstance(st_season, str) and st_season:
        counts.setdefault(st_season, 1)
    st_day = slot_data.get("starting_day")
    if isinstance(st_day, int) and 0 <= st_day < len(days):
        counts.setdefault(days[st_day], 1)
    elif isinstance(st_day, str) and st_day:
        counts.setdefault(st_day, 1)

    starting_town = live_world.starting_town
    if starting_town not in REGION_LIST:
        starting_town = "Aspertia City"

    adj: dict[str, list[tuple[str, Any]]] = {}
    for conn in REGION_CONNECTIONS:
        dst_name = starting_town if (conn.source == "Menu" and conn.destination == "Aspertia City") else conn.destination
        adj.setdefault(conn.source, []).append((dst_name, conn.rule))

    reachable: set[str] = {"Menu"}

    class _LiveState:
        def has(self, item: str, player: int = 1, count: int = 1) -> bool:
            return counts.get(item, 0) >= count

        def has_all(self, items: Any, player: int = 1) -> bool:
            return all(counts.get(it, 0) >= 1 for it in items)

        def has_any(self, items: Any, player: int = 1) -> bool:
            return any(counts.get(it, 0) >= 1 for it in items)

        def count(self, item: str, player: int = 1) -> int:
            return counts.get(item, 0)

        def can_reach(self, spot: str, resolution_hint: str = "Location", player: int = 1) -> bool:
            return spot in reachable

    state = _LiveState()

    # Fixed-point BFS so rules that check state.can_reach(other_region) also converge
    changed = True
    while changed:
        changed = False
        queue = list(reachable)
        while queue:
            curr = queue.pop(0)
            for dst_name, rule_fn in adj.get(curr, ()):
                if dst_name in reachable:
                    continue
                if rule_fn is None:
                    allowed = True
                else:
                    param_count = _RULE_PARAM_COUNTS.get(rule_fn)
                    if param_count is None:
                        param_count = len(inspect.signature(rule_fn).parameters)
                        _RULE_PARAM_COUNTS[rule_fn] = param_count
                    allowed = bool(
                        rule_fn(state, 1, live_world) if param_count >= 3 else rule_fn(state, 1)
                    )
                if allowed:
                    reachable.add(dst_name)
                    queue.append(dst_name)
                    changed = True

    return reachable


__all__ = [
    "ConnectionInfo",
    "REGION_LIST",
    "REGION_CONNECTIONS",
    "infer_region_from_name",
    "create_regions_and_locations",
    "compute_reachable_regions",
    "has_basic_badge",
    "has_toxic_badge",
    "has_insect_badge",
    "has_bolt_badge",
    "has_quake_badge",
    "has_jet_badge",
    "has_legend_badge",
    "has_wave_badge",
    "has_all_badges",
    "badge_count",
    "has_badge_count",
    "can_use_cut",
    "can_use_fly",
    "can_use_surf",
    "can_use_strength",
    "can_use_waterfall",
    "can_use_dive",
    "can_use_flash",
    "has_dowsing_machine",
    "has_bicycle",
    "has_super_rod",
    "has_colress_mchn",
    "has_plasma_card",
    "has_dna_splicers",
    "has_card_key",
    "can_enter_giant_chasm",
    "can_access_black_tower",
    "can_access_white_treehollow",
    "can_battle_benga",
    "can_travel_by_ship",
    "can_travel_by_plane",
    "can_access_top_trainer",
    "can_access_legendary_location",
    "check_goal_completion",
    "can_enter_hall_of_fame",
]
