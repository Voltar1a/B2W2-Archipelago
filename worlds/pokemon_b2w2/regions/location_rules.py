from __future__ import annotations

from typing import TYPE_CHECKING, Callable
from BaseClasses import CollectionState

from .roadblocks import (
    can_use_cut,
    can_use_surf,
    can_use_strength,
    can_use_waterfall,
    can_use_dive,
    can_use_flash,
    has_super_rod,
    can_access_spring,
    can_access_summer,
    can_access_autumn,
    can_access_winter,
    can_access_sunday,
    can_access_wednesday,
    can_access_thursday,
    can_access_saturday,
    has_basic_badge,
    has_insect_badge,
    has_bolt_badge,
    has_jet_badge,
    has_prop_case,
    has_tm_count,
    can_enter_hall_of_fame,
    has_level_cap_for_tier,
    can_access_cynthia,
    is_extra_logic_main,
)

if TYPE_CHECKING:
    from .. import PokemonB2W2World




LOCATION_RULES: dict[str, Callable[[CollectionState, int, PokemonB2W2World], bool]] = {
    # Route 20 south (across river, requires Basic Badge, surf and autumn)
    "Route 20 - Hiker Jerome blocking middle of route": lambda s, p, w: has_basic_badge(s, p),
    "Route 20 - Hidden item on eastern island": lambda s, p, w: can_use_surf(s, p, w),
    "Route 20 - Hidden item between central ledges": lambda s, p, w: can_use_surf(s, p, w) and can_use_waterfall(s, p, w),
    "Route 20 - Item behind leaf pile north of Youngster (Autumn)": lambda s, p, w: can_access_autumn(s, p, w),

    # Route 19 & Aspertia City & Virbank City
    "Route 19 - Item northwest across water": lambda s, p, w: can_use_surf(s, p, w),
    "Route 19 - Item northeast up stairs across water": lambda s, p, w: can_use_surf(s, p, w),
    "Route 19 - Hidden item below Alder on cliff after beating Cheren": lambda s, p, w: can_use_surf(s, p, w) and s.has("Defeat Cheren", p),
    "Aspertia City - Item across pond southeast": lambda s, p, w: can_use_surf(s, p, w),
    "Aspertia City - Gift from girl in northeast house after defeating Cheren": lambda s, p, w: s.has("Defeat Cheren", p),
    "Aspertia City - Gift from Bianca after defeating Cheren": lambda s, p, w: s.has("Defeat Cheren", p),
    "Aspertia City - Gift from Cedric after entering Hall of Fame": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Aspertia City - Gift from Mom after entering Hall of Fame": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Floccesy Town - Gift from Bianca after defeating Cheren": lambda s, p, w: s.has("Defeat Cheren", p),
    "Virbank City - Item west of the Pokémon Center accessed from path above the Gym": lambda s, p, w: can_use_surf(s, p, w),
    "Virbank Complex - Item end of the path behind the Cut tree near the inside entrance": lambda s, p, w: can_use_cut(s, p, w),

    # Castelia Sewers
    "Castelia Sewers - Item west of Janitor in east (Autumn/Winter or Spring/Summer + Surf)": lambda s, p, w: can_access_autumn(s, p, w) or can_access_winter(s, p, w) or (can_use_surf(s, p, w) and (can_access_spring(s, p, w) or can_access_summer(s, p, w))),
    "Castelia Sewers - Item near Worker in west (Autumn/Winter or Spring/Summer + Surf)": lambda s, p, w: can_access_autumn(s, p, w) or can_access_winter(s, p, w) or (can_use_surf(s, p, w) and (can_access_spring(s, p, w) or can_access_summer(s, p, w))),
    "Castelia Sewers - Worker Scott in west (Autumn/Winter or Spring/Summer + Surf)": lambda s, p, w: can_access_autumn(s, p, w) or can_access_winter(s, p, w) or (can_use_surf(s, p, w) and (can_access_spring(s, p, w) or can_access_summer(s, p, w))),

    # Mistralton City TM Collector
    "Mistralton City - Gift from TM collector in house east of Pokémon Center (10 TMs)": lambda s, p, w: has_tm_count(s, p, 10),
    "Mistralton City - Gift from TM collector in house east of Pokémon Center (20 TMs)": lambda s, p, w: has_tm_count(s, p, 20),
    "Mistralton City - Gift from TM collector in house east of Pokémon Center (35 TMs)": lambda s, p, w: has_tm_count(s, p, 35),
    "Mistralton City - Gift from TM collector in house east of Pokémon Center (50 TMs)": lambda s, p, w: has_tm_count(s, p, 50),
    "Mistralton City - Gift from TM collector in house east of Pokémon Center (70 TMs)": lambda s, p, w: has_tm_count(s, p, 70),
    "Mistralton City - Gift from TM collector in house east of Pokémon Center (95 TMs)": lambda s, p, w: has_tm_count(s, p, 95),
    "Mistralton City - Item in southwest of runway after speaking to Youngster in house north of Pokemon Center after defeating Skyla": lambda s, p, w: s.has("Defeat Skyla", p),

    # Event-gated cross-region checks
    "Route 22 - Gift from Colress at Terrakion plateau in the northwest after beating Marlon": lambda s, p, w: s.has("Defeat Marlon", p),
    "Anville Town - Gift from girl on platform after talking, finding Pansage outside Musical Theatre, then talking again": lambda s, p, w: s.has("Find Musical Theatre Pansage", p),

    # Village Bridge
    "Village Bridge - Gentleman Stonewall on bridge": lambda s, p, w: s.has("Vs. Recorder", p) if is_extra_logic_main(w) else True,
    "Village Bridge - Fisherman Dean on the central island below the bridge": lambda s, p, w: can_use_surf(s, p, w),
    "Village Bridge - Item on the central island below the bridge": lambda s, p, w: can_use_surf(s, p, w),
    "Village Bridge - Item on the isle on the north part of the river": lambda s, p, w: can_use_surf(s, p, w),

    # Route 11, Route 13, Route 14 & Abundant Shrine
    "Route 11 - Item at the end of the short land strip west of the bridge, behind the fence": lambda s, p, w: can_use_surf(s, p, w),

    "Route 13 - Item behind Cut tree in the southwest": lambda s, p, w: can_use_cut(s, p, w),
    "Route 13 - Item on a hill in the southwest": lambda s, p, w: can_use_strength(s, p, w),
    "Route 13 - Fisherman Vince in shallow water in the centre east across the water": lambda s, p, w: can_use_surf(s, p, w),
    "Route 13 - Item in shallow water in the centre east across the water": lambda s, p, w: can_use_surf(s, p, w),
    "Route 13 - Item on the island with dark grass in the centre east": lambda s, p, w: can_use_surf(s, p, w),

    "Route 14 - Backpacker Reece on the cliffs between waterfalls in the northeast": lambda s, p, w: can_use_surf(s, p, w),
    "Route 14 - Item between three waterfalls in the northeast": lambda s, p, w: can_use_surf(s, p, w),


    # Twist Mountain & Icirrus City
    "Icirrus City - Item west of Pokémon Center (Winter)": lambda s, p, w: can_access_winter(s, p, w),

    # Route 8 & Moor of Icirrus
    "Route 8 - Item southwest from the Fisherman in the east": lambda s, p, w: can_use_surf(s, p, w),
    "Route 8 - Hidden item between Fisherman and Parasol Lady in north (Surf, Winter)": lambda s, p, w: can_use_surf(s, p, w) or can_access_winter(s, p, w),
    "Moor of Icirrus - Item in the gap between trees northeast of the entrance (Spring/Summer/Autumn)": lambda s, p, w: can_access_spring(s, p, w) or can_access_summer(s, p, w) or can_access_autumn(s, p, w),
    "Moor of Icirrus - Item east of Fisherman in the north (Surf)": lambda s, p, w: can_use_surf(s, p, w),

    # Clay Tunnel & Seaside Cave
    "Clay Tunnel - Item Driftveil side behind central Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Clay Tunnel - Item Driftveil side behind rock near Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Clay Tunnel - Hidden item Twist Mountain side rock by Underground Ruins entrance": lambda s, p, w: can_use_surf(s, p, w) and can_use_strength(s, p, w),
    "Clay Tunnel - Hidden item Twist Mountain side rock right of pond": lambda s, p, w: can_use_surf(s, p, w) and can_use_strength(s, p, w),

    "Seaside Cave 1F - Item on the small island east of Black Belt in southeast": lambda s, p, w: can_use_surf(s, p, w),
    "Seaside Cave B1F - Black Belt Rich north": lambda s, p, w: can_use_strength(s, p, w),
    "Seaside Cave B1F - Battle Girl Maki southeast": lambda s, p, w: can_use_strength(s, p, w),
    "Seaside Cave B1F - Item between all the Strength boulders": lambda s, p, w: can_use_strength(s, p, w),
    "Seaside Cave 1F - Item north accessible from B1F": lambda s, p, w: can_use_strength(s, p, w),

    # Route 2, Route 3, Route 22, Route 23, Dragonspiral Tower & Pinwheel Forest
    "Route 2 - Item behind Strength boulder in the south": lambda s, p, w: can_use_strength(s, p, w),
    "Route 2 - Item south of Lass behind Cut tree in the northwest": lambda s, p, w: can_use_cut(s, p, w),
    "Route 2 - Hidden item near the Lass behind Cut tree in the northwest": lambda s, p, w: can_use_cut(s, p, w),
    "Route 2 - Lass Henrietta behind Cut tree in the northwest": lambda s, p, w: can_use_cut(s, p, w),


    "Route 22 - Item west of the pond in the south": lambda s, p, w: can_use_surf(s, p, w),

    "Route 23 - Gift from old man in house at end of stream across the water": lambda s, p, w: can_use_surf(s, p, w),
    "Route 23 - Item at the end of a stream past the first house in the southeast": lambda s, p, w: can_use_cut(s, p, w) or can_use_surf(s, p, w),
    "Route 23 - Item near Battle Girl on a mountaintop in the north after the Strength puzzle": lambda s, p, w: can_use_surf(s, p, w),
    "Route 23 - Item on a lone mountaintop in the north after the Strength puzzle": lambda s, p, w: can_use_surf(s, p, w),
    "Route 23 - Hidden item on a lone mountaintop in the north after the Strength puzzle": lambda s, p, w: can_use_surf(s, p, w),
    "Route 23 - Battle Girl Tiffany in the north after the Strength puzzle": lambda s, p, w: can_use_surf(s, p, w),

    "Giant Chasm Crater - DNA Splicers after defeating Ghetsis": lambda s, p, w: s.has("Defeat Ghetsis", p) and s.has("Awaken Dragonspiral Dragon", p),
    "Pinwheel Forest Inside - Item centre inner forest accessed with Surf from the east": lambda s, p, w: can_use_surf(s, p, w),

    "Dragonspiral Tower - Gift from Cedric at tower entrance": lambda s, p, w: s.has("Light Stone", p) or s.has("Dark Stone", p),
    "Dragonspiral Tower - Item eastern edge of the outside area": lambda s, p, w: can_use_surf(s, p, w),
    "Dragonspiral Tower - Item on the slope at the exit of Icirrus City (Winter)": lambda s, p, w: can_access_winter(s, p, w),

    # Route 4 & Route 5
    "Route 4 - Gift from Colress after battle": lambda s, p, w: has_insect_badge(s, p),
    "Route 4 - Trainer Colress blocking north road": lambda s, p, w: has_insect_badge(s, p),
    "Route 5 - Motorcyclist Charles on road": lambda s, p, w: has_bolt_badge(s, p),
    "Route 5 - Musician Preston on road": lambda s, p, w: has_prop_case(s, p),

    # Victory Road
    "Victory Road Section 1 (Black Bridge) - Ace Trainer Billy past Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Victory Road Bonus (Black Bridge) - Ace Trainer Chandra across water in southeast": lambda s, p, w: can_use_surf(s, p, w),
    "Victory Road Bonus (Black Bridge) - Item across water in southeast": lambda s, p, w: can_use_surf(s, p, w),
    "Victory Road Section 3 (Cave) - Item southeast across pond in Flash section": lambda s, p, w: can_use_surf(s, p, w),
    "Victory Road Section 4 (Cave) - Item southeast across pond in Flash section": lambda s, p, w: can_use_surf(s, p, w),
    "Victory Road Section 3 (Cave) - Hidden item east across pond in Flash section": lambda s, p, w: can_use_surf(s, p, w),
    "Victory Road Section 4 (Cave) - Hidden item east across pond in Flash section": lambda s, p, w: can_use_surf(s, p, w),

    # Route 15 & Route 16 & Route 18
    "Route 15 - Item southeast past the Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Route 15 - Hidden item on the ground by the dark grass in the north past the Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Route 16 - Item in the area north of the Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Route 16 - Item behind Cut tree in northwest": lambda s, p, w: can_use_cut(s, p, w),
    "Route 16 - Hidden item north of Backpacker behind the Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Route 16 - Backpacker Blossom behind the Strength boulder": lambda s, p, w: can_use_strength(s, p, w),

    # Route 1, Route 3, Pinwheel Forest, Striaton City, Dreamyard & Nacrene City
    "Route 3 - Gift from school Kid after Habitat List in the north": lambda s, p, w: has_super_rod(s, p),
    "Pinwheel Forest Inside - Gift from scientist after Habitat List south": lambda s, p, w: can_use_surf(s, p, w) and has_super_rod(s, p),
    "Striaton City - Gift from fisherman left of Route 3 gate across the water": lambda s, p, w: can_use_surf(s, p, w),
    "Striaton City - Hidden item to the right of the Route 3 entrance across the water": lambda s, p, w: can_use_surf(s, p, w),
    "Nacrene City - Gift from waitress in lower section of Café Warehouse (Sun)": lambda s, p, w: can_access_sunday(s, p, w),
    "Nacrene City - Gift from waitress in lower section of Café Warehouse (Sun/Thu)": lambda s, p, w: s.has("Grubby Hanky", p) and can_access_sunday(s, p, w) and can_access_thursday(s, p, w),
    "Nacrene City - Gift from waitress by entrance inside of Café Warehouse (Wed/Sat)": lambda s, p, w: can_access_wednesday(s, p, w) or can_access_saturday(s, p, w),
    "Abyssal Ruins 4F - Gift from central altar chamber crown": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 2F - Item southwest quadrant": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item near entrance from 1F": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item northeast quadrant": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item southwest quadrant silver": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item northwest quadrant": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item northeast quadrant gold": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item along east wall": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item northwest corner": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item southeast corner": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item northeast quadrant band": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 2F - Item southwest corner statue": lambda s, p, w: can_use_flash(s, p, w),
    "Abyssal Ruins 3F - Item south side": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item southwest corner": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item northeast corner": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item along west wall": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item northeast quadrant band": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item southeast quadrant band": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item center of room": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Abyssal Ruins 3F - Item northwest corner statue": lambda s, p, w: can_use_flash(s, p, w) and can_use_strength(s, p, w),
    "Undella Town - Gift from Zinzolin in front of gate": lambda s, p, w: can_use_surf(s, p, w) and can_use_dive(s, p, w) and can_use_flash(s, p, w) and can_use_strength(s, p, w),

    # Wellspring Cave B1F (across water from stairs)
    "Wellspring Cave B1F - Chuck in northwest": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Gift after beating Chuck in northwest": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Veteran Shaun north": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Item northern end": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Item southeast of Black Belt, before ledge in the southeast": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Hidden item centre east in dead end": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Hidden item east of Veteran in the north": lambda s, p, w: can_use_surf(s, p, w),
    "Wellspring Cave B1F - Hidden item southwest of Veteran in north": lambda s, p, w: can_use_surf(s, p, w),

    # Route 6
    "Route 6 - Gift from Cheren after PWT Plasma Frigate in Season Research Lab": lambda s, p, w: s.has("Clear PWT Plasma Frigate", p),

    # Pinwheel Forest (Spring-only Bugsy)
    "Pinwheel Forest Inside - Bugsy in Rumination Field": lambda s, p, w: can_access_spring(s, p, w),
    "Pinwheel Forest Inside - Gift after beating Bugsy in Rumination Field": lambda s, p, w: can_access_spring(s, p, w),

    # Route 20 (requires Virbank Gym / harbour Grunt + crossing Hiker Jerome into Route 20)
    "Route 20 - Team Plasma Grunt near ledge below western grass patch after beating Grunt at Virbank harbour": lambda s, p, w: s.has("Defeat Virbank Harbour Grunt", p),
    "Virbank City - Team Plasma Grunt at harbour": lambda s, p, w: s.has("Defeat Roxie", p),

    # Relic Passage & Relic Castle
    "Relic Passage - Item middle section west across the water": lambda s, p, w: can_use_surf(s, p, w),
    "Relic Castle - Item easternmost room accessed from Relic Passage": lambda s, p, w: can_use_strength(s, p, w),
    "Relic Castle - Hidden item centre of room below Volcarona's room accessed from Relic Passage": lambda s, p, w: can_use_strength(s, p, w),

    # Giant Chasm & Humilau City & Nature Preserve
    "Giant Chasm Cave - Item northwest behind Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Giant Chasm Cave - Item northeast of southwest corner, on the other side of a Strength boulder": lambda s, p, w: can_use_strength(s, p, w),
    "Giant Chasm Cave - Item at the north end of the pool of water near the Route 22 entrance": lambda s, p, w: can_use_surf(s, p, w),
    "Giant Chasm Cave - Hidden item behind a Strength boulder near the northeastern corner": lambda s, p, w: can_use_strength(s, p, w),
    "Humilau City - Item northwest behind the Gym": lambda s, p, w: can_use_surf(s, p, w),
    "Nature Preserve - Item on the cliff in the extreme northeast": lambda s, p, w: can_use_waterfall(s, p, w),
    "Nature Preserve - Item in the dark grass above the Haxorus": lambda s, p, w: can_use_surf(s, p, w),
    "Nature Preserve - Item northwest of the plane": lambda s, p, w: can_use_surf(s, p, w),

    # Postgame / Hall of Fame locations
    "Floccesy Town - PkMn Trainer Alder": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Driftveil City - PkMn Trainer Hugh (Post-HoF)": lambda s, p, w: s.has("Defeat Undella Hugh (Post-Game)", p),
    "Undella Town - Trainer Cynthia": lambda s, p, w: can_access_cynthia(s, p, w),
    "Undella Town - Gift from Hugh in front of Marine Tube gate": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Driftveil City - Hidden item in the pile of dirt south of the Clay Tunnel entrance, accessible after entering the Hall of Fame": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Castelia City - Castelia Street - GAME FREAK Morimoto at Game Freak (Post-HoF)": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Castelia City - Castelia Street - GAME FREAK Nishino at Game Freak (Post-HoF)": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Celestial Tower 1F - Waitress Jan after starting quest in Humilau": lambda s, p, w: s.has("Start Celestial Tower Quest", p),
    "Celestial Tower 2F - Nursery Aide Ilse after starting quest in Humilau": lambda s, p, w: s.has("Start Celestial Tower Quest", p),
    "Celestial Tower 3F - Clerk (F) Lana after starting quest in Humilau": lambda s, p, w: s.has("Start Celestial Tower Quest", p),
    "Celestial Tower 4F - Maid Tammy after starting quest in Humilau": lambda s, p, w: s.has("Start Celestial Tower Quest", p),
    "Undella Town - PkMn Trainer Hugh (Post-Game)": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Humilau City - Gift from couple in central northern house after ringing Celestial Tower bell": lambda s, p, w: s.has("Ring Celestial Tower Bell", p),
    "Humilau City - Gift from nurse in northeastern house": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Village Bridge - Gift from baker after battle (Post-Game)": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Village Bridge - Gift from fisherman in third house from the right after meeting him on Route 8 east": lambda s, p, w: s.has("Meet Route 8 Fisherman", p) and has_super_rod(s, p),
    "Skyarrow Bridge - Gift from runner after bridge quest": lambda s, p, w: s.has("Meet Runner (Marine Tube)", p),
    "Pokémon League - Rematch Elite Four Shauntal": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Pokémon League - Rematch Elite Four Grimsley": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Pokémon League - Rematch Elite Four Marshal": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Pokémon League - Rematch Elite Four Caitlin": lambda s, p, w: can_enter_hall_of_fame(s, p, w),
    "Pokémon League - Rematch Champion Iris": lambda s, p, w: can_enter_hall_of_fame(s, p, w),

    # Gym Leader level-cap gates (leader checks only; gym doors remain free)
    # Tier 1: Roxie (Virbank Gym)
    "Virbank Gym - Gym Leader Roxie Toxic Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 1),
    "Virbank Gym - Gym Leader Roxie": lambda s, p, w: has_level_cap_for_tier(s, p, w, 1),
    "Virbank Gym - Gift from Roxie after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 1),
    "Virbank City - Gift from Roxie after defeating Team Plasma Grunt at harbour after Gym": lambda s, p, w: s.has("Defeat Virbank Harbour Grunt", p),
    # Tier 2: Burgh (Castelia Gym)
    "Castelia Gym - Gym Leader Burgh Insect Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 2),
    "Castelia Gym - Gym Leader Burgh": lambda s, p, w: has_level_cap_for_tier(s, p, w, 2),
    "Castelia City - Gift from Burgh after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 2),
    # Tier 3: Elesa (Nimbasa Gym)
    "Nimbasa Gym - Gym Leader Elesa Bolt Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 3),
    "Nimbasa Gym - Gym Leader Elesa": lambda s, p, w: has_level_cap_for_tier(s, p, w, 3),
    "Nimbasa City - Gift from Elesa after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 3),
    # Tier 4: Clay (Driftveil Gym)
    "Driftveil Gym - Gym Leader Clay Quake Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 4),
    "Driftveil Gym - Gym Leader Clay": lambda s, p, w: has_level_cap_for_tier(s, p, w, 4),
    "Driftveil City - Gift from Clay after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 4),
    # Tier 5: Skyla (Mistralton Gym)
    "Mistralton Gym - Gym Leader Skyla Jet Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 5),
    "Mistralton Gym - Gym Leader Skyla": lambda s, p, w: has_level_cap_for_tier(s, p, w, 5),
    "Mistralton City - Gift from Skyla after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 5),
    # Tier 6: Drayden (Opelucid Gym)
    "Opelucid Gym - Gym Leader Drayden Legend Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 6),
    "Opelucid Gym - Gym Leader Drayden": lambda s, p, w: has_level_cap_for_tier(s, p, w, 6),
    "Opelucid City - Gift from Drayden after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 6),
    # Tier 7: Marlon (Humilau Gym)
    "Humilau Gym - Gym Leader Marlon Wave Badge": lambda s, p, w: has_level_cap_for_tier(s, p, w, 7),
    "Humilau Gym - Gym Leader Marlon": lambda s, p, w: has_level_cap_for_tier(s, p, w, 7),
    "Humilau Gym - Gift from Marlon after defeating Gym": lambda s, p, w: has_level_cap_for_tier(s, p, w, 7),
}
