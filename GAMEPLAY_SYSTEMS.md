# Bit Blaster 2.0 - Gameplay Systems Documentation

This document describes every gameplay system in Bit Blaster 2.0. Any code change that adds, removes, or modifies a gameplay mechanic MUST be reflected here.

---

## Table of Contents

1. [Core Loop](#core-loop)
2. [Currencies & Resources](#currencies--resources)
3. [Research Laboratory](#research-laboratory)
4. [Perk Engine](#perk-engine)
5. [Weapon Evolution (L0-L6)](#weapon-evolution-l0-l6)
6. [Armory System](#armory-system)
7. [Shop System](#shop-system)
8. [Workshop & Crafting](#workshop--crafting)
9. [Deployable Devices](#deployable-devices)
10. [Mercenary Squads](#mercenary-squads)
11. [Combat Mechanics](#combat-mechanics)
10. [Boss Progression](#boss-progression)
11. [Chassis & Copilots](#chassis--copilots)
12. [Wave & Objective System](#wave--objective-system)
13. [Physics System](#physics-system)
14. [Combat Feel & QoL](#combat-feel--qol)
15. [Wave Environments](#wave-environments)
16. [Boss Special Attacks](#boss-special-attacks)
17. [Enemy Ship Designs](#enemy-ship-designs)
18. [Enemy AI Behaviors](#enemy-ai-behaviors)
19. [Run Modifiers](#run-modifiers)
20. [Save Data Structure](#save-data-structure)
21. [Controls & Key Bindings](#controls--key-bindings)
22. [Wave Curses / Mutators](#wave-curses--mutators)
23. [Rogue-lite Run Perks](#rogue-lite-run-perks)
24. [Enemy Escalation Behaviors](#enemy-escalation-behaviors)
25. [Destructible Drones](#destructible-drones)
26. [Ship Glow](#ship-glow)
27. [Guide Screen](#guide-screen)
28. [Combat Codex](#combat-codex)
29. [Pirate Marauder Encounters](#pirate-marauder-encounters)
30. [Test Arena](#test-arena)
31. [Sprite Assignment Editor](#sprite-assignment-editor)
32. [Game Theory Systems](#31-game-theory-systems)
33. [Enemy Seeking Missiles](#enemy-seeking-missiles)
34. [Enemy Laser Beams](#enemy-laser-beams)
35. [Enemy Weapon Descriptions](#enemy-weapon-descriptions)
36. [3-Layer Enemy AI System](#3-layer-enemy-ai-system)

---

## Core Loop

1. HUB MENU - Player accesses Shop, Garage, Research, Armory, Workshop
2. LOADOUT - Select weapons, devices, copilots, synergies
3. COMBAT WAVE - Fight enemies, collect pickups, complete objectives
4. EXPLORE PHASE - Mine asteroids, salvage derelicts between waves
5. BOSS WAVE - Every 5 waves; bosses cycle after wave 25
6. GAME OVER / VICTORY - Stats, discoveries, tips shown
7. Return to HUB with earned currencies

Resolution: 1280x720 at 60 FPS. Internal: 1920x1080 with smoothscale.

### Loading Screen
- Displays during `init_sprites()` startup via `SPRITE_LOAD_STEPS` (sprites.py) — 8 stepped sprite generation functions.
- `GameApp._draw_loading_frame()` renders title, progress bar (`draw_bar`), percentage, step label, and static star background.
- Progress bar advances once per generation step. `pygame.event.get()` runs between steps to keep window responsive.

### New Game vs Resume
- **RESUME WAVE {cp}**: Starts from `checkpoint_wave` with all progress intact.
- **NEW GAME**: Starts from wave 1 but preserves the checkpoint. The player can resume from their old checkpoint later if desired.
- Checkpoint updates when reaching a new highest wave during gameplay (`checkpoint_wave = current_wave + 1`).
- Full progress reset (credits, upgrades, unlocks) requires pressing DELETE twice on the main menu.

---

## Currencies & Resources

| Currency | Earned From | Spent At | Persistence |
|----------|------------|----------|-------------|
| **Credits** | Kills, wave rewards, objectives | Shop (upgrades, supplies, equipment), Armory (weapon levels) | Permanent |
| **Scraps** | Kills, asteroids, explore events | Research Lab (all items) | Permanent |
| **Data Cores** | Boss kills, every 3rd wave, data caches, Core Extractor equipment | Research Lab (all items) | Permanent |
| **Celestial Materials** | Asteroids (30%), elites (50%), bosses (2-4), Material Scanner equipment | Research Lab (T3-T4 items), Workshop (crafting) | Permanent |

### Salvage Drops (Scrap Conversion)

Salvage drops are diamond-shaped pickups in 9 tiers (`SALVAGE_TYPES` in settings.py). Each tier has a distinct name (e.g. "Circuit Board", "Capacitor Bank", "Memory Crystal") but all convert to scraps on pickup. The floating text now clearly shows the conversion: `"{NAME} +{value} SCRAPS"` (medium font size, `_dmg:5`). This replaces the old `"+{value} {name}"` text that did not communicate the scrap conversion.

### Celestial Materials (5 types)

| Material | Thematic Domain | Used By Research Categories |
|----------|----------------|----------------------------|
| **Neutronium** | Dense, structural | KINETIC, DEFENSE, CHASSIS |
| **Plasma Shard** | Power source | ENERGY, DRONE, COPILOT |
| **Solar Ember** | Fire, energy | EXPLOSIVE, OFFENSE, COMBO, ECONOMY |
| **Cryo Core** | Temperature | ELEMENTAL, SURVIVAL |
| **Void Dust** | Exotic | MOBILITY, SPECIALIST, ULTIMATE, EXOTIC |

---

## Research Laboratory

### Overview

300+ research items organized across 3 top-level tabs: WEAPONS, CHASSIS, and CRAFTING. Research tabs show Tier 1-4 items only. Tier 5 mastery items are in the CRAFTING tab under MASTERY category. Items cost Scraps + Data Cores, with Tier 3-4 items also requiring Celestial Materials.

### Tab Structure (3 Tabs)

```
WEAPONS tab (orange)                    CHASSIS tab (cyan)                   CRAFTING tab (purple)
  KINETIC (T1-T4 research + weapons)      DEFENSE (T1-T4)                    DEVICES (crafted items)
  ENERGY (T1-T4 research + weapons)       SURVIVAL (T1-T4)                   BLUEPRINTS (10 recipes)
  EXPLOSIVE (T1-T4 research + weapons)    MOBILITY (T1-T4)                   MASTERY (39 T5 items)
  ELEMENTAL (T1-T4 research + weapons)    DRONE (T1-T4)
  COMBAT (T1-T4 merged offense+combo)     ULTIMATE (T1-T4)
                                          SUPPORT (T1-T4 merged spec+copilot)
                                          ECONOMY (T1-T4)
```

The WEAPONS tab merges research nodes + weapon upgrade cards + workshop weapon recipes into a unified scrollable tree per category. For KINETIC/ENERGY/EXPLOSIVE/ELEMENTAL categories, the tree shows: research nodes (T1-T4) -> weapon cards (T6) -> workshop recipes (T7).

### Tier Progression

| Tier | Scrap Cost | Core Cost | Material Cost | Slot Required | Prereqs |
|------|-----------|-----------|---------------|---------------|---------|
| T1 | 100-200 | 1 | None | No | None |
| T2 | 200-350 | 2 | None | No | T1 prereq |
| T3 | 450-550 | 3-4 | 1 material | Yes (mod slot) | T2 prereq |
| T4 | 800-1000 | 5-8 | 2 materials | Yes (mod slot) | T3 prereq |

### Mastery Items (T5, in CRAFTING > MASTERY)

T5 mastery items are displayed in the CRAFTING tab under the MASTERY category. They still use `researched_items` save data (same research action), but are visually separated from the main research tree for clarity.

- **22 Weapon Masteries**: Require `prereq_weapon` (weapon must be owned). Scrap 220-400, Cores 2-3.
- **17 Chassis Masteries**: Require `prereq_chassis` (chassis must be unlocked). Scrap 300-500, Cores 2-3.

### Cross-References

- **Research -> Shop**: Research detail panel shows "UNLOCKS IN SHOP" section listing which shop upgrades require this research.
- **Shop -> Research**: Shop detail panel shows "RESEARCH REQUIREMENT" section with the exact research tab, category, and tier to find the prerequisite.

### UI Navigation

- **Top bar**: 3 group tabs (WEAPONS / CHASSIS / CRAFTING)
- **Left sidebar**: Category list with completion counts
- **Center**: Research nodes in tier-column tree view with bezier prerequisite lines
- **Right**: Detail panel with description, costs, prereqs, effects, cross-references

### Research Effect Types

Each item has an `effect` dict with a `type` field:

| Effect Type | Description | Example |
|------------|-------------|---------|
| `stat` | Flat stat bonus | `{"type": "stat", "stat": "crit_chance", "value": 0.05}` |
| `weapon_perk` | Consumed by PerkEngine | `{"type": "weapon_perk", "perk": "shotgun_extra_pellets", "value": 2}` |
| `unlock` | Gate for weapon upgrades | `{"type": "unlock"}` -- referenced by WEAPON_RESEARCH_GATES |

### Data Location

- Item definitions: `research_lab.py` -- `RESEARCH_LAB` dict (300+ entries), `LAB_TAG_COLORS`
- Effect aggregation: `research_effects.py` -- `get_research_bonuses()`
- UI: `research_tree_state.py` (3-tab structure: WEAPONS/CHASSIS/CRAFTING, sidebar categories, tree view, detail panel)

---

## Perk Engine

### Overview

`perk_engine.py` -- `PerkEngine` class. Bridges the gap between researched `weapon_perk` items and actual gameplay. Called at specific hooks in `PlayingState`.

Initialized once per run:
```
self.perks = PerkEngine(self.r_bonus.get("weapon_perk", {}))
```

All 230+ perk attributes are pre-cached in `__slots__` for zero-allocation per-frame performance.

### Hook Methods

| Hook | Called When | Returns | Example Perks |
|------|-----------|---------|---------------|
| `get_bonus_ammo(w_id)` | Ammo init per weapon | int bonus ammo | railgun_ammo, shotgun_ammo, missile_pod_ammo |
| `has_free_shot()` | Per shot (ammo check) | bool | free_shot_chance |
| `get_resistance_bypass(dmg_type, mult)` | Per hit (resistance calc) | adjusted mult | kinetic_armor_ignore, energy_shield_bypass |
| `get_armor_damage_mult(dmg_type, armor)` | Per hit (damage calc) | bonus mult | kinetic_vs_armored, energy_vs_shielded |
| `get_conditional_dmg_mult(...)` | Per hit (situational) | mult | dmg_vs_below_50_hp, dmg_vs_elite, dmg_vs_frozen |
| `register_hit(target_id)` | Per hit (tracking) | None | consecutive_hit_bonus |
| `on_kill(dmg_type, is_elite, is_boss)` | Per kill | side effects | kill_heal_chance, ammo_recovery, chain_kills |

### Perk Categories (15 groups, 230+ individual perks)

1. **Ammo Bonuses** (7): Per-weapon max ammo increases
2. **Fire Modifiers** (30+): Extra pellets, chains, bounces, pierce, projectile width, tracking, turret duration
3. **Damage Modifiers** (20+): Type-vs-armor bonuses, armor ignore, conditional damage (low HP, frozen, elite)
4. **On-Kill Effects** (15+): Heal chance, ammo recovery, stun shockwave, explosive chain, streak damage
5. **Defense** (12+): Shield, regen, reflection, fatal blow survival, damage reduction, projectile jamming
6. **Mobility** (10+): Strafe speed, dodge chance, acceleration, afterburner, dash invulnerability
7. **Drone** (12+): Accuracy, HP, orbit speed, engagement range, damage, healing, auto-collect
8. **Ultimate** (12+): Charge rate, duration, kill refunds, effect bonuses, burst on expire
9. **Economy** (6+): Celestial drop rate, salvage value, double drops, shop discounts, pickup speed
10. **Combo** (8+): Shield points, damage bonuses, speed bonuses, healing, timer resets
11. **Specialist** (5+): Elite/boss visibility, armor display, vendetta damage, phase stuns
12. **Survival** (5+): Health pickup bonuses, ammo regen, healing immunity, revive
13. **Copilot** (10+): Cooldown reduction, invulnerability, orbit distance, specific copilot buffs
14. **Chassis Masteries** (30+): Per-chassis perks and ultimate ability enhancements
15. **Weapon Masteries** (12+): Per-weapon specialized enhancements
16. **Exotic** (15+): Cross-type bonuses, dual weapon mechanics, element application

### Integration Points in PlayingState

| Location | Hook |
|----------|------|
| `__init__` (ammo setup) | `perks.get_bonus_ammo()` per weapon |
| Ammo consumption (firing) | `perks.has_free_shot()` + `_equip_free_shot` |
| `apply_damage_logic()` | `perks.get_resistance_bypass()`, `perks.get_armor_damage_mult()`, `perks.get_conditional_dmg_mult()`, `perks.register_hit()` |
| Enemy kill handler | `perks.on_kill()`, `perks.celestial_drop_rate`, `perks.elite_guaranteed_material` |
| `fire_weapon()` | Perk-based fire modifications (extra pellets, chains, etc.) |

---

## Weapon Evolution (L0-L6)

### Overview

Weapons progress from Level 0 to Level 6 (MK2 Evolution). Research unlocks the *ability* to upgrade; the Armory charges credits for the actual upgrade.

- `WEAPON_MAX_LEVEL = 6` (settings.py)
- `WEAPON_EVOLVE_COST = 3000` (settings.py, used for L6)
- L1-L5 cost: `WEAPON_UPGRADE_COST * level`

### Gate Structure

| Level | Research Gate | Cross-Type? | Description |
|-------|-------------|-------------|-------------|
| L0 -> L1 | None | No | Credits only (accessible) |
| L1 -> L2 | T1 from weapon's own type | No | First research requirement |
| L2 -> L3 | T2 from weapon's own type | No | Deeper specialization |
| L3 -> L4 | **T1 from a DIFFERENT type** | **Yes** | Cross-type dependency |
| L4 -> L5 | T3 from weapon's own type | No | Advanced mastery |
| L5 -> L6 | **T4 own-type + T1 another type** | **Yes** | MK2 Evolution (dict gate) |

### Cross-Type Mapping (L4)

| Weapon Type | L4 Requires Research From |
|------------|--------------------------|
| KINETIC | DEFENSE T1 |
| ENERGY | OFFENSE T1 |
| EXPLOSIVE | MOBILITY T1 |
| ELEMENTAL | SURVIVAL T1 |

### L6 Cross-Type Mapping (Evolution)

| Weapon Type | L6 Cross Requires |
|------------|-------------------|
| KINETIC | ENERGY T1 |
| ENERGY | ELEMENTAL T1 |
| EXPLOSIVE | KINETIC T1 |
| ELEMENTAL | EXPLOSIVE T1 |

### Gate Data Format

```python
WEAPON_RESEARCH_GATES = {
    10: {  # Railgun (KINETIC)
        "lv2": "Rifled Barrels",                                          # KINETIC T1
        "lv3": "Magnetic Accelerator",                                    # KINETIC T2
        "lv4": "Reinforced Plating",                                      # DEFENSE T1 (cross)
        "lv5": "Railgun Overdrive",                                       # KINETIC T3
        "lv6": {"primary": "Kinetic Storm", "cross": "Focused Emitters"}, # KINETIC T4 + ENERGY T1
        "mastery": "Railgun Mastery",
    },
    # ... 19 more weapons
}
```

L6 gates use a dict with `"primary"` and `"cross"` keys. Both must be researched.

### Evolution Mechanics

- When a weapon reaches L6, it is automatically added to `evolved_weapons` in save data.
- MK2 weapons get +50% base damage (`is_evolved` check in `fire_weapon()`).
- MK2 weapons receive additional perk-based bonuses from their mastery research.
- The separate Evolve (E key) path is removed; L6 upgrade IS evolution.

### Save Migration

Old saves with weapons in `evolved_weapons` at level <6 are auto-migrated to level 6 in `_merge_loaded()`.

### Data Location

- Gate definitions: `research_effects.py` -- `WEAPON_RESEARCH_GATES`
- Gate checking (Armory): `game_states.py` -- Armory K_u handler
- Gate checking (Research detail): `research_tree_state.py` -- `_do_action()` WEAPONS section
- Constants: `settings.py` -- `WEAPON_MAX_LEVEL`, `WEAPON_EVOLVE_COST`

### Weapon Animation Previews

Each of the 47 weapons has a unique procedural animation showing its firing cycle (muzzle flash, projectile, impact/effect). Animations loop continuously and are rendered via `weapon_animations.py`.

**Menu Display Locations:**
- **Armory detail panel**: Compact animated preview between the type/tier info and "BEST FOR" section (45% width, 48% aspect ratio).
- **Armory weapon list**: Selected weapon row shows inline animation preview on the right side.
- **Garage loadout tooltip**: When hovering a weapon in the loadout dropdown, the tooltip includes a small animation preview above the stats/description text.

**In-Game Bullet Rendering:**
- All player bullets have radial glow underlays (pre-cached per weapon color, no per-frame allocation).
- Glow surfaces are cached in `_glow_cache` dict keyed by color tuple, built once on first encounter.
- Special bullet types (gravity, cluster, nanite) have custom glow effects.
- Enemy bullets also have a red radial glow pre-cached as a single shared surface.
- Visual primitives imported from weapon_animations.py: `radial_glow`.

**Technical Details:**
- Animation dispatch table: `ANIM_FNS` dict maps weapon ID (1-47) to animation function
- Function signature: `anim_fn(surface, rect, time)` — renders within the given rect
- Time parameter: `pygame.time.get_ticks() / 1000.0` for smooth animation
- Standalone showcase: `python weapon_animations.py` opens a grid viewer with fullscreen preview

---

## Armory System

### Overview

The Armory is the central hub for weapons, combat equipment, and consumable supplies. It has 6 tabs organized by content type:

| Tab | Type | Items | Currency | Persistence |
|-----|------|-------|----------|-------------|
| KINETIC | Weapons (kinetic damage) | 5 weapons | Credits | Permanent unlock |
| ENERGY | Weapons (energy damage) | 6 weapons | Credits | Permanent unlock |
| EXPLOSIVE | Weapons (explosive damage) | 6 weapons | Credits | Permanent unlock |
| ELEMENTAL | Weapons (elemental damage) | 5 weapons | Credits | Permanent unlock |
| EQUIPMENT | Permanent passive gear | 10 items | Credits | Permanent levels |
| SUPPLY | Per-run consumables | 10 items | Credits | Reset each run |

Weapons are sorted within each tab by tier then cost. Equipment and Supply items were previously in the Shop and have been moved here to consolidate all combat-related purchases.

### Weapon Purchase Gates (WEAPON_PURCHASE_GATES)

Weapons require a research prerequisite before they can be purchased. Each weapon's purchase gate is its T1 research item from `WEAPON_RESEARCH_GATES["lv2"]`. The player starts with weapon ID 10 already unlocked, so they always have at least one weapon.

```python
WEAPON_PURCHASE_GATES = {w_id: gates["lv2"] for w_id, gates in WEAPON_RESEARCH_GATES.items() if "lv2" in gates}
```

**Visual indicators (weapon tabs):**
- List view: "LOCKED" badge (red) for unresearched weapons, description replaced with "Requires Research: {name}" in red
- Detail panel: "RESEARCH REQUIREMENT" section with status icon ([+] completed / [X] required)
- If gate not met: shows "Find in Research Lab" hint in orange
- Action button: "RESEARCH REQUIRED" (red, disabled) when gate not met; normal "BUY XXXcr" when gate met

**Data:** `research_effects.py` -- `WEAPON_PURCHASE_GATES` dict (derived from `WEAPON_RESEARCH_GATES`)

### Weapon Upgrade / Evolution

Weapon leveling (L0-L6) and MK2 evolution are performed in the Armory via the U key on weapon tabs. See [Weapon Evolution (L0-L6)](#weapon-evolution-l0-l6) for full details on gate structure and costs.

### Equipment Tab

See [Shop System -- EQUIPMENT Items](#equipment-items-10-permanent-gear) for item definitions, effects, and discovery conditions. Equipment purchase and upgrade is now handled in the Armory's EQUIPMENT tab.

### Supply Tab

See [Shop System -- SUPPLY Items](#supply-items-10-per-run-consumables) for item definitions, effects, and discovery conditions. Supply purchase is now handled in the Armory's SUPPLY tab.

### Navigation

| Key | Action |
|-----|--------|
| UP/DOWN | Navigate item list |
| LEFT/RIGHT or TAB | Switch between 6 tabs |
| ENTER | Purchase weapon / equipment / supply |
| U | Upgrade or evolve weapon (weapon tabs only) |
| ESC | Return to main menu |

### Data Location

- Armory UI (6 tabs): `game_states.py` -- `ArmoryState`
- Purchase gate definitions: `research_effects.py` -- `WEAPON_PURCHASE_GATES`
- Weapon definitions: `settings.py` -- `WEAPONS`
- Equipment definitions: `settings.py` -- `SHOP_EQUIPMENT`
- Supply definitions: `settings.py` -- `SHOP_SUPPLIES`
- Discovery conditions: `settings.py` -- `DISCOVERY_CONDITIONS`

---

## Shop System

### Overview

The Shop has 5 tabs for permanent upgrades. Equipment and Supply items are also accessible in the [Armory System](#armory-system).

| Tab | Type | Currency | Persistence | Items |
|-----|------|----------|-------------|-------|
| SHIP | Permanent stat upgrades | Credits | Permanent levels | 7 PERM_UPGRADES |
| COMBAT | Permanent stat upgrades | Credits | Permanent levels | 8 PERM_UPGRADES |
| DRONES | Drone bay upgrades | Credits | Permanent levels | 6 drone levels (0-5, level 0 = not installed) |
| GEAR | Equipment purchases | Credits | Permanent levels | 10 SHOP_EQUIPMENT |
| ALIEN TECH | Exotic alien technology | Credits | Permanent levels | 8 SHOP_ALIEN_TECH |
| SUPPLIES | Pre-run consumables | Credits | Reset per run | 10 SHOP_SUPPLIES |

### GEAR Tab (SHOP_EQUIPMENT)
One-time/levelable permanent equipment purchases. Items appear as discovered through the Discovery system. Cost scales with level (base_cost x (level+1)).

### ALIEN TECH Tab (SHOP_ALIEN_TECH)
Exotic alien technology unlocked through boss defeats and combat milestones. Features rarity tiers (RARE/EXOTIC/LEGENDARY), pulsing "NEW" badges on freshly discovered items, and dramatic unlock requirements. Items: Quantum Phase Shield, Plasma Converter, Void Siphon, Neural Uplink, Gravity Lens, Chrono Stabilizer, Bio-Regenerator, Dark Matter Rounds. Save data: `alien_tech_levels` (dict), `seen_alien_tech` (list).

### SUPPLIES Tab (SHOP_SUPPLIES)
Per-run consumable items purchased before each run. Supplies are consumed when the run starts and the purchased quantities reset after each run ends. Discovery-gated. Items include: Emergency Health Pack, Ammo Resupply Crate, Shield Cell, Overcharge Cell, Radar Sweep, Emergency Flare, Cryo Grenade, Decoy Drone, Scrap Booster, Ultimate Primer. Each has a max quantity per run (1-3). Save data: `purchased_supplies` (dict, reset per run).

### Research Gates (SHIP/COMBAT/DRONES tabs)

Permanent upgrades (PERM_UPGRADES) require specific research items to be completed before they can be purchased. This creates a progression link between the Research Laboratory and the Shop.

| Upgrade Key | Required Research | Research Category |
|-------------|------------------|-------------------|
| health | Reinforced Plating | DEFENSE T1 |
| speed | Thruster Boost | MOBILITY T1 |
| dash | Thruster Boost | MOBILITY T1 |
| ammo | Rifled Barrels | KINETIC T1 |
| magnet | Scrap Collector | ECONOMY T1 |
| scrapper | Scrap Collector | ECONOMY T1 |
| hardlight | Reinforced Plating | DEFENSE T1 |
| thrift | Scrap Collector | ECONOMY T1 |
| overcharge | Ult Capacitor | ULTIMATE T1 |
| bargain | Scrap Collector | ECONOMY T1 |
| credit_boost | Scrap Collector | ECONOMY T1 |
| crit | Sharpened Sights | OFFENSE T1 |
| mat_find | Scrap Collector | ECONOMY T1 |
| regen | First Aid Kit | SURVIVAL T1 |
| multi_drop | Scrap Collector | ECONOMY T1 |

**Visual indicators:**
- List view: "LOCKED" badge in red, description replaced with "Requires Research: {name}"
- Detail panel: "RESEARCH REQUIREMENT" section with status icon ([+] completed / [X] required)
- Action button: Shows "RESEARCH REQUIRED" instead of upgrade cost

**Data:** `settings.py` -- `SHOP_RESEARCH_GATES` dict

### Discovery System

SUPPLY and EQUIPMENT items are hidden (shown as "???") until the player meets discovery conditions. Discovery hints are shown in the detail panel (e.g., "Defeat Sentinel to discover").

Discoveries are checked:
1. **Retroactively** at save load (`_merge_loaded()` in `main.py`)
2. **At run end** (`_record_run_history()` in `PlayingState`)

New discoveries trigger a "NEW DISCOVERY!" notification on the Game Over and Victory screens.

### SUPPLY Items (10 per-run consumables)

Purchased before each run, consumed during combat, reset between runs via `sd["purchased_supplies"] = {}`.

| Item | Cost | Max Qty | Effect | Value | Discover Condition |
|------|------|---------|--------|-------|--------------------|
| Emergency Health Pack | 200cr | 3 | start_health | +1 HP pickup in inventory | Wave 5 |
| Ammo Resupply Crate | 250cr | 3 | start_ammo | +25 ammo all weapons | Wave 3 |
| Shield Cell | 400cr | 2 | start_shield | +1 shield charge in inventory | Defeat Sentinel |
| Overcharge Cell | 500cr | 1 | start_dmg_boost | +30% damage for 10s | Wave 10 |
| Radar Sweep | 300cr | 2 | start_radar | Enemies glow for 5s at wave start | 5 elite kills |
| Emergency Flare | 350cr | 1 | pickup_magnet_once | Auto-attract all pickups when HP<=2 | 100 pickups collected |
| Cryo Grenade | 600cr | 1 | freeze_all_once | Freeze all enemies 3s when HP<=1 | Defeat Wraith Queen |
| Decoy Drone | 450cr | 2 | start_decoy | Lure draws enemy fire for 10s at run start | Wave 15 |
| Scrap Booster | 300cr | 2 | scrap_mult | +20% scrap yield entire run | 500 total scraps |
| Ultimate Primer | 500cr | 1 | start_ult | Start with 25% ultimate charge | Wave 20 |

### Supply Effect Implementation

| Effect | Trigger | Code Location |
|--------|---------|---------------|
| start_health | Run init | Adds to `self.inventory["health"]` |
| start_ammo | After ammo init | Adds `_supply_start_ammo` to all weapon ammo |
| start_shield | Run init | Adds to `self.inventory["shield"]` |
| start_dmg_boost | Run init | Sets `self.power_boost_timer` |
| start_ult | Run init | Sets `self.ult_meter` to 25% |
| start_radar | Each wave start | Sets `_supply_radar_timer`; enemies get pulsing green ring |
| pickup_magnet_once | Auto on HP<=2 | Pulls all scraps + pickups toward player (one-time) |
| freeze_all_once | Auto on HP<=1 | Stuns all enemies for `_supply_cryo_dur * FPS` frames (one-time) |
| start_decoy | Run start | Decoy orbits player for 10s; enemies target decoy instead of player |
| scrap_mult | Passive | `_supply_scrap_mult` multiplies all scrap collection |

### EQUIPMENT Items (10 permanent gear)

One-time purchase (or levelable). Permanent passive effects. Cost scales with level.

| Item | Cost | Max Lv | Effect | Value/Lv | Discover Condition |
|------|------|--------|--------|----------|--------------------|
| Graviton Attractor | 3000cr | 3 | pickup_range | +60px magnet per lv | 100 pickups |
| Ammo Recycler | 4000cr | 3 | free_shot_chance | +3% free shot per lv | Ammo empty 3x |
| Combat Stimulant | 5000cr | 1 | low_hp_dmg | +10% dmg below 50% HP | Survive 5 waves low HP |
| Scrap Compressor | 3500cr | 3 | scrap_mult | +10% scrap per lv | 500 total scraps |
| Hardened Cockpit | 6000cr | 1 | stun_immune | No screen shake on hit | Defeat Ironclad |
| Core Extractor | 4500cr | 3 | core_chance | +15% core drop per lv | Defeat Sentinel |
| Adaptive Plating | 5500cr | 2 | dmg_reduction | +5% absorb chance per lv | Wave 15 |
| Threat Detector | 3000cr | 1 | show_hp_bars | HP bars on all enemies | Wave 10 |
| Overclock Module | 5000cr | 2 | speed_bonus | +5% speed per lv | 10 elite kills |
| Material Scanner | 4000cr | 3 | mat_drop_rate | +10% mat drops per lv | Defeat Hive Mind |

### Equipment Effect Implementation

| Effect | Code Location | How Applied |
|--------|---------------|-------------|
| pickup_range | Magnet range calc | `+ int(self._equip_pickup_range)` added to `magnet_range` |
| free_shot_chance | Ammo consumption | `random.random() < self._equip_free_shot` before deducting ammo |
| low_hp_dmg | `apply_damage_logic()` | `final_dmg *= (1.0 + self._equip_low_hp_dmg)` when HP<=50% |
| scrap_mult | Scrap collection | `_scrap_val = int(_scrap_val * (1.0 + _equip_scrap_mult + _supply_scrap_mult))` |
| stun_immune | `damage_player()` | `screen_shake = 0` instead of 15 |
| core_chance | Enemy kill handler | `random.random() < _equip_core_chance` -> +1 data core |
| dmg_reduction | `damage_player()` | Stacks with research `damage_reduction` as absorb chance |
| show_hp_bars | `draw()` method | Renders HP bar rects above all enemies and bosses |
| speed_bonus | `_update_impl()` | `_spd_bonus += self._equip_speed_bonus` |
| mat_drop_rate | Kill handler + asteroid handler | Adds to elite celestial drop rate + asteroid `mat_find` chance |

### Discovery Conditions (15 conditions)

| Key | Type | Value | Hint |
|-----|------|-------|------|
| wave_3 | wave_reached | 3 | Reach wave 3 |
| wave_5 | wave_reached | 5 | Reach wave 5 |
| wave_10 | wave_reached | 10 | Reach wave 10 |
| wave_15 | wave_reached | 15 | Reach wave 15 |
| wave_20 | wave_reached | 20 | Reach wave 20 |
| boss_sentinel | boss_defeated | Sentinel | Defeat Sentinel |
| boss_ironclad | boss_defeated | Ironclad | Defeat Ironclad |
| boss_wraith_queen | boss_defeated | Wraith Queen | Defeat Wraith Queen |
| boss_hive_mind | boss_defeated | Hive Mind | Defeat Hive Mind |
| elite_kills_5 | stat_reached | elite_kills >= 5 | Defeat 5 elite enemies |
| elite_kills_10 | stat_reached | elite_kills >= 10 | Defeat 10 elite enemies |
| pickups_100 | stat_reached | total_pickups >= 100 | Collect 100 pickups |
| total_scraps_500 | stat_reached | total_scraps >= 500 | Collect 500 scraps |
| ammo_empty_3 | stat_reached | ammo_empty_count >= 3 | Run out of ammo 3 times |
| survive_low_hp_5 | stat_reached | survive_low_hp >= 5 | Survive 5 waves below 50% HP |

### Run Stats Tracked (for discovery)

| Stat | Tracked Where | When |
|------|--------------|------|
| `_run_elite_kills` | Enemy kill handler | Elite enemy killed |
| `_run_pickups` | Pickup collection | Any pickup collected |
| `_run_scraps` | Scrap collection | Any scrap drop collected |
| `_run_ammo_empty` | Ammo consumption | Ammo hits 0 for any weapon |
| `_run_low_hp_waves` | Wave completion | Wave cleared with HP <= 50% max |

Stats are flushed to `save_data["run_stats"]` at `_record_run_history()`.

### Data Location

- Perm upgrade definitions: `settings.py` -- `PERM_UPGRADES`
- Shop UI (3 tabs): `game_states.py` -- `ShopState`
- Research gate definitions: `settings.py` -- `SHOP_RESEARCH_GATES`
- Supply/Equipment purchase UI: moved to `game_states.py` -- `ArmoryState` (EQUIPMENT and SUPPLY tabs)
- Supply consumption: `game_states.py` -- `PlayingState.__init__`
- Equipment application: `game_states.py` -- scattered across gameplay hooks
- Discovery checking: `main.py` -- `_merge_loaded()`, `game_states.py` -- `_record_run_history()`
- Discovery display: `game_states.py` -- `GameOverState.draw()`, `VictoryState.draw()`

---

## Workshop & Crafting

### Overview

16 recipes craft shields, weapons, chassis buffs, and blueprints from celestial materials. Accessible via the CRAFTING tab in the Research Laboratory.

### CRAFTING Tab Categories

- **DEVICES**: Shields, chassis buffs, and utility items (7 recipes)
- **BLUEPRINTS**: Unlock synergy abilities (10 recipes)

Note: Weapon crafting recipes are now shown in the WEAPONS tab alongside weapon research nodes and upgrade cards.

### Blueprint Recipes (10 total)

| Recipe | Materials | Unlocks Synergy |
|--------|-----------|----------------|
| Stellar Converter | 3 Solar Ember, 2 Neutronium | Overclock |
| Harmonic Calibrator | 2 Plasma Shard, 1 Cryo Core | Splitter |
| Volatile Compound | 2 Solar Ember, 1 Neutronium | Shrapnel |
| Neural Interface | 2 Void Dust, 1 Plasma Shard | Chain Lightning |
| Cryo Lattice | 3 Cryo Core | Thermite |
| Nano Fabricator | 2 Void Dust, 1 Neutronium | Nanobots |
| Graviton Lens | 3 Void Dust, 1 Solar Ember | Proximity Fuse |
| Bioelectric Catalyst | 2 Cryo Core, 2 Solar Ember | Acid Pools |
| Combat Stimpack Formula | 2 Neutronium, 2 Plasma Shard | Adrenaline Rush |
| Phase Distortion Matrix | 3 Void Dust, 2 Plasma Shard | Engine Trail |

Blueprint unlock mapping: `settings.py` -- `BLUEPRINT_UNLOCKS` dict

### Data Location

- Recipe definitions: `settings.py` -- `WORKSHOP_RECIPES`
- Blueprint unlock mapping: `settings.py` -- `BLUEPRINT_UNLOCKS`
- UI: `research_tree_state.py` -- CRAFTING tab (DEVICES + BLUEPRINTS categories)
- Save data: `crafted_items` (list), `celestial_inventory` (dict)

---

## Deployable Devices

### Overview

4 deployable combat/support devices that auto-fight alongside the player. Each requires a 2-step Research chain (T2 stat bonus + T3 blueprint unlock) then Workshop crafting. Deployed with [E] key at the player's current position.

### Device List

| Device | Type | Damage Type | Behavior | Duration | Range |
|--------|------|-------------|----------|----------|-------|
| Missile Battery | Combat | EXPLOSIVE | Fires slow homing missiles with 60px AoE, 1 per 90 frames | 6s (12s evolved) | 350px |
| Tesla Pylon | Combat | ENERGY | Chain lightning hits 3 enemies (5 evolved) every 45 frames | 5s (10s evolved) | 250px |
| Shield Drone | Support | — | Orbits player, intercepts enemy bullets within 35px | 8s (16s evolved) | Orbits at 50px |
| Flame Sentry | Combat | ELEMENTAL | Creates fire pools at nearest enemy position every 60 frames | 5s (10s evolved) | 200px |

### Research Chains (research_lab.py)

Each device has 2 research items:

- **Missile Battery**: Warhead Guidance Systems (EXPLOSIVE T2, 350 scrap, 3 cores) -> Missile Battery Blueprint (EXPLOSIVE T3, 800 scrap, 5 cores, 2 Neutronium)
- **Tesla Pylon**: Arc Conductor Theory (ENERGY T2, 350 scrap, 3 cores) -> Tesla Pylon Blueprint (ENERGY T3, 800 scrap, 5 cores, 2 Plasma Shard)
- **Shield Drone**: Defensive Drone Protocols (DEFENSE T2, 350 scrap, 3 cores) -> Shield Drone Blueprint (DEFENSE T3, 800 scrap, 5 cores, 2 Cryo Core)
- **Flame Sentry**: Thermal Projector Design (ELEMENTAL T2, 350 scrap, 3 cores) -> Flame Sentry Blueprint (ELEMENTAL T3, 800 scrap, 5 cores, 2 Solar Ember)

### Workshop Recipes (settings.py WORKSHOP_RECIPES)

| Device | Materials | Prereq Research |
|--------|-----------|----------------|
| Missile Battery | 4 Neutronium, 2 Solar Ember | Missile Battery Blueprint |
| Tesla Pylon | 4 Plasma Shard, 2 Void Dust | Tesla Pylon Blueprint |
| Shield Drone | 4 Cryo Core, 2 Neutronium | Shield Drone Blueprint |
| Flame Sentry | 4 Solar Ember, 2 Plasma Shard | Flame Sentry Blueprint |

### Deploy Mechanics

- Each device has its own deploy key: [Z] Missile Battery, [X] Tesla Pylon, [C] Shield Drone, [V] Flame Sentry.
- Each device has 1 charge. Charge restores when the deployed instance expires.
- Only 1 instance of each device type active at a time. Multiple different devices can be active simultaneously.
- Stored in `_deployed_turrets` list with `"type"` discriminator field.
- Deploy charges tracked in `_deploy_charges` dict.

### HUD Display

Bottom-left HUD, third row: shows each equipped deployable with status:
- **Ready**: [KEY] + device name + "RDY" (green) — press assigned key to deploy
- **Active**: Device name + remaining seconds + timer bar (pulsing glow)
- **Depleted**: Device name dimmed (charge used, waiting for expiry)

### Data Location

- Research items: `research_lab.py` (EXPLOSIVE/ENERGY/DEFENSE/ELEMENTAL tags)
- Research effects: `research_effects.py` (stat bonuses + unlock flags)
- Workshop recipes: `settings.py` -- `WORKSHOP_RECIPES`
- Deploy logic: `playing_state.py` -- [E] key handler, `_deployed_turrets` update loop
- Render: `playing_state.py` -- turret render loop (type-specific visuals)

---

## Mercenary Squads

### Overview

Hireable combat squads purchased as supplies in the Shop. Each squad type has its own deploy key (F5-F9), distinct AI behavior, and ship count. Most mercs are HP-based (fight until destroyed). Bombers are time-based (timed sortie). Multiple squads can be purchased and deployed independently in the same run.

### Squad Types

| Squad | Key | Ships | HP Each | Damage | Lifetime | Behavior | Cost | Discover |
|-------|-----|-------|---------|--------|----------|----------|------|----------|
| Strike Team | F5 | 3 | 8 | 2.0 | HP-based | Chase nearest enemy, strafe AI, rapid fire | 800 | wave 10 |
| Heavy Escort | F6 | 2 | 20 | 4.0 | HP-based | Guard player at formation offsets, cluster targeting | 1200 | Ironclad boss |
| Bomber Wing | F7 | 2 | 10 | 8.0 | 15s timer | Horizontal bombing runs dropping heavy nuke bombs (90 AoE) | 1000 | Sentinel boss |
| Laser Escort | F8 | 2 | 8 | 0.4/tick | HP-based | Stay near player, continuous laser beam on nearest enemy | 1100 | Wraith Queen boss |
| Swarm Pack | F9 | 5 | 4 | 1.0 | HP-based | Orbit nearest enemy, burst fire, scatter on hit | 700 | wave 8 |

### Purchase & Activation

1. Buy in Shop (MERCENARIES tab): `merc_strike`, `merc_heavy`, `merc_bomber`, `merc_sniper`, `merc_swarm`
2. Max 1 of each type per run (max_qty: 1), but multiple different types can be purchased
3. Each type has its own deploy key: F5 (Strike), F6 (Heavy), F7 (Bomber), F8 (Sniper), F9 (Swarm)
4. During combat, press the corresponding F-key to spawn that squad at player position
5. One use per type per run — each squad's `deployed` flag set after deployment

### MercSquadShip Class (enemies.py)

Ships are added to `ally_ships` list and receive updates/collision via the ally system. Each has:
- Type-specific AI with smart targeting (`_pick_target()` with modes: lowest_hp, highest_hp, nearest, cluster)
- Unique ship shape per type (6-point fighter, wide gunship, flat bomber, slim sniper, diamond dart)
- Exhaust trail (last 4 positions as fading circles), HP bar (green-yellow-red gradient), chevron badge
- Screen edge avoidance (uses ENEMY_EDGE_MARGIN), separation force, smooth angle rotation (tier 1 enemy values)
- Most types HP-based (fight until destroyed). Bomber is time-based (timed sortie with timer ring)
- `take_hit(pos)` triggers type-specific reactions (swarm scatter)
- All bullets include `"owner"` field for type-specific projectile visuals

### AI Behaviors

- **Strike**: Lead-aim targeting via `lead_aim()`, picks lowest-HP enemy, strafe/approach/retreat cycle (mirrors enemy strafe AI), orange elongated bullet streaks
- **Heavy**: Formation offsets based on ship index (guards player), targets enemy clusters, lead-aim shooting, shield shimmer when HP>75%, large blue-white round bullets
- **Bomber**: TIME-BASED (15s sortie). Flies into enemy clusters and orbits over them, dropping heavy nuke bombs (8 dmg, 90px AoE). Nuke explosions deal AoE damage with falloff, push enemies/asteroids, screen shake + flash + expanding shockwave ring. Pulsing bomb bay indicator, timer ring on ship.
- **Laser Escort**: Stays near player at formation offset (tight orbit), fires rapid low-damage laser bolts (0.4 dmg, 6-frame interval) at nearest enemy. Draws continuous green laser beam to target. Compact hull with dual emitter pods.
- **Swarm**: Distributed targeting (each picks different enemy by index), orbit behavior, burst fire (3 rapid then pause), scatter on hit (15 frames), small yellow dot bullets

### HUD Display

Bottom-left HUD, third row (after deployable devices): shows one box per purchased merc type in key order (F5-F9):
- **Available**: "[F5] STRIKE" (colored border, key label) — press F-key to deploy
- **Active (HP types)**: "STRIKE x3 24HP" with alive count, total remaining HP, HP bar (pulsing glow)
- **Active (Bomber)**: "BOMBER x2 12s" with alive count, remaining seconds, timer bar
- **Fallen**: "STRIKE FALLEN" dim text (all ships destroyed)

Multiple boxes can appear side-by-side if multiple types are purchased. Each box is 95px wide with 3px gap.

### Data Location

- Squad stats: `settings.py` -- `MERC_STATS` dict
- Key mapping: `settings.py` -- `MERC_KEY_ORDER`, `MERC_KEY_LABELS`, `MERC_DISPLAY_NAMES`
- Shop entries: `settings.py` -- `SHOP_MERCS` dict (merc_strike through merc_swarm), separate from SHOP_SUPPLIES
- Ship class: `enemies.py` -- `MercSquadShip`
- Deploy: `playing_state.py` -- F5-F9 key handler + per-type click buttons
- State: `_merc_squads` dict (type -> {available, ships, deployed}), `_merc_ships` list

---

## Combat Mechanics

### Damage Pipeline

```
base_dmg = weapon base * (1 + level * 0.15)
if evolved: base_dmg *= 1.5
if power_boost: base_dmg *= 2.0
-> apply_damage_logic():
  resistance_mult = ENEMY_RESISTANCES[armor][dmg_type]
  resistance_mult = perks.get_resistance_bypass(dmg_type, mult)
  if mult <= 0: IMMUNE (no damage)
  final_dmg = base_dmg * resistance_mult
  final_dmg *= (1 + perks.get_armor_damage_mult())
  final_dmg *= perks.get_conditional_dmg_mult(target_hp%, player_hp%, is_frozen, is_elite, is_boss)
  if equipment low_hp_dmg and player HP <= 50%: final_dmg *= (1 + _equip_low_hp_dmg)
  if Predator Scope device and target < 50% HP: final_dmg *= 1.5
  if Overcharge Core device: final_dmg *= 1.25
  crit_check -> if crit: final_dmg *= crit_mult
  target.health -= final_dmg
```

### Damage Types & Resistance

| Armor Type | KINETIC | ENERGY | EXPLOSIVE | ELEMENTAL |
|-----------|---------|--------|-----------|-----------|
| UNARMORED | 1.0x | 1.0x | 1.0x | 1.0x |
| SHIELDED | 0 (IMMUNE) | 2.0x (WEAK) | 0 (IMMUNE) | 1.5x |
| ARMORED | 0 (IMMUNE) | 0 (IMMUNE) | 2.0x (WEAK) | 1.5x |
| SWARM | 1.5x | 0.5x | 2.0x (WEAK) | 0.5x |

Shows "IMMUNE" (gray) or "WEAK!" (yellow) floating text on hit.

### Boss-Specific Resistances (Soft Ship Gates)

Certain bosses have overridden resistance values that differ from the standard armor-type table. This prevents a single damage type (particularly ELEMENTAL at 1.5x against both SHIELDED and ARMORED) from being universally effective against all bosses.

**BOSS_RESISTANCES** dict (settings.py) stores per-boss overrides. The `_get_resistance(target, dmg_type)` helper method checks boss overrides first, then falls back to the standard `ENEMY_RESISTANCES` table. All damage paths (apply_damage_logic, beam weapons, chain lightning, explosion damage) use this helper.

| Boss | Standard Armor | ELEMENTAL Override | Effect |
|------|---------------|-------------------|--------|
| Sentinel | SHIELDED (ELEMENTAL 1.5x) | 0.5x | Forces ENERGY weapons |
| Ironclad | ARMORED (ELEMENTAL 1.5x) | 0.5x | Forces EXPLOSIVE weapons |
| Iron Sentinel | SHIELDED | 0.5x | Forces ENERGY |
| Storm Sentinel | SHIELDED | 0.5x | Forces ENERGY |
| Iron Bastion | ARMORED | 0.5x | Forces EXPLOSIVE |
| Siege Ironclad | ARMORED | 0.5x | Forces EXPLOSIVE |
| Frost Sentinel | SHIELDED | 0.5x | Forces ENERGY |
| Blaze Ironclad | ARMORED | 0.5x | Forces EXPLOSIVE |

This creates soft ship gates: players must equip the correct damage type for each boss, encouraging chassis switching and weapon variety rather than relying on a single loadout for all content.

### Player Damage (damage_player())

Damage pipeline for hits against the player:
1. **Hardlight Plate**: If active, absorb hit completely (resets per wave)
2. **Shield Timer**: If shield active, absorb 60 frames of shield
3. **Damage Reduction**: `research_reduction + equipment_reduction` -> random chance to negate hit
4. **Take 1 HP damage**: `current_health -= 1`, screen_shake (0 if stun_immune), combo reset
5. **Post-damage triggers**: Reactive Armor reflect, Cryo Barrier freeze
6. **Supply auto-triggers**: Emergency Flare (HP<=2), Cryo Grenade (HP<=1)

### Soul Siphon Drain Cooldown

The Soul Siphon weapon (Vampire chassis exclusive, w_id 4) heals +1 HP when a drain bullet damages an enemy. To prevent excessive healing at high fire rates, drain heals are rate-limited by `DRAIN_COOLDOWN_FRAMES` (45 frames = 0.75 seconds). The bullet still deals full damage on every hit, but the heal only triggers when the cooldown has expired. Maximum drain healing: ~1.3 HP/second. The cooldown is shared across all drain hit types (regular enemies, bosses, nemesis). Other Vampire healing sources (passive lifesteal, Blood Pact, Vampirism synergy, research tree) are unaffected by this cooldown.

### Active Supply Abilities In Combat

| Ability | Trigger | Visual | Effect |
|---------|---------|--------|--------|
| Radar Sweep | Auto at wave start | Pulsing green ring on enemies | `_supply_radar_timer` countdown |
| Emergency Flare | Auto when HP<=2 | Yellow flash + "EMERGENCY FLARE!" | All scraps/pickups pulled to player |
| Cryo Grenade | Auto when HP<=1 | Blue flash + "CRYO GRENADE!" | All enemies stunned for 3s |
| Decoy Drone | Active from run start | Blue holographic circle orbiting player | Enemies target decoy for 10s |

### Enemy Targeting Priority

```
if cloak active: target off-screen (enemies wander)
elif decoy active: target decoy position
else: target player position
```

Mission defend/defend_count: 40% of enemies target ally ships instead.

---

## Boss Progression

| Boss | Wave | Armor | Unlock on Defeat |
|------|------|-------|-----------------|
| Sentinel | 5 | SHIELDED | Berserker chassis + Tesla Coil |
| Ironclad | 10 | ARMORED | Wraith chassis + Missile Pod |
| Wraith Queen | 15 | UNARMORED | Drone Commander chassis + Nanite Swarm |
| Hive Mind | 20 | SWARM | Titan chassis + Nuke |
| Overlord | 25 | Cycling | No chassis unlock |

Boss HP = `300 * hp_mult * diff_mult * wave_scale(cap 4.0) * cycle_mult(cap 1.5)`

HP multipliers: Sentinel 1.0, Ironclad 2.0, Wraith Queen 4.5, Hive Mind 6.0, Overlord 8.0. Later bosses scale up to Primordial 14.0.

Bosses cycle after wave 25. wave_scale caps at 4.0 (was 8.0), cycle_mult caps at 1.5 (was 2.0).

### Early Boss Tuning (Sentinel & Ironclad)
The first two bosses are intentionally gentler to help new players progress:
- **Sentinel**: HP mult 1.0 (was 1.5), slower summons (360 interval, was 240), milder enrage (1.5x fire, was 2.0x), 8 shield pulse bullets (was 12), shorter invuln window (40 frames, was 60)
- **Ironclad**: HP mult 2.0 (was 3.0), slower summons (420 interval, was 300), milder enrage (1.8x fire, was 2.5x), slower charge speed, 10 shockwave bullets (was 16)

### Phase Recovery Windows
When a boss transitions to a new phase (60%, 30%, 15% HP), it pauses attacks. Early bosses (Sentinel, Ironclad) get 3 seconds (180 frames); all others get 2 seconds (120 frames). A white pulsing ring visual indicates the recovery window.

### Boss Phase Telegraph
When a boss enters a new phase, a warning label appears above the boss:
- Phase 2: "BOSS ENRAGED!" (yellow)
- Phase 3: "BOSS DESPERATE!" (orange)
- Phase 4: "FINAL PHASE!" (red)

### Pre-Boss Warning
During the explore phase before a boss wave, a floating warning displays the boss name and armor type (e.g. "WARNING: SENTINEL INCOMING! Armor: SHIELDED - Equip accordingly!"). This gives players time to prepare.

### Boss HP Bar Weakness Hint
The boss HP bar now shows which damage type deals the most damage: e.g. "Weak to: ENERGY (2.0x)". Color-coded by damage type.

### Mini-Boss Captains (A6)
Two waves before each boss wave, an elite "captain" enemy spawns with the same armor type as the upcoming boss. This teaches the player which damage type to equip.

---

## Chassis & Copilots

### Chassis (17 types)

Each chassis has unique stats (speed, HP modifier), a unique built-in weapon, slot configuration (weapons/mods/devices/copilots), a passive ability, and an ultimate ability. Each chassis description explains its playstyle and the "when" field tells the player why to pick it. The `weapon_desc` field describes the chassis's combat capability, recommended weapon pairings, and ultimate ability combat effect.

Chassis are unlocked by defeating bosses (see `BOSS_LOCKED_CHASSIS` in settings.py).

Chassis can be leveled (affects slot counts via `CHASSIS_SLOTS`).

### Ultimate Abilities

Each chassis has a unique ultimate that charges via kills (5 charge per kill, 100 to fill). Duration = 300 frames base, modified by research. Activation: [Y] key. Each ultimate has a distinct visual aura effect during its duration.

| Chassis | Ultimate | Effect |
|---------|----------|--------|
| Standard | Chronos Sphere | Freezes all enemies for 5 seconds |
| Tank | Aegis Core | 10 seconds total invincibility |
| Ninja | Death Blossom | 36 piercing shots in all directions |
| Vampire | Blood Nova | Damages all enemies on screen, heals player |
| Berserker | Rage Mode | 3x damage for 8 seconds |
| Sentinel | Fortress | 10 second reflective shield + hardlight |
| Wraith | Phase Shift | 5 seconds intangibility |
| Drone Commander | Swarm Strike | Doubles drones + 8 homing missiles |
| Titan | Orbital Cannon | Massive damage to every enemy on screen |
| Phantom | Void Rift | Pulls enemies inward then damages all |
| Harbinger | Doomsday Pulse | Fire explosion damages all enemies |
| Corsair | Plunder Storm | 24 explosive shots rain from above + bonus credits |
| Valkyrie | Divine Shield | 6 seconds damage immunity + shield |
| Scorpion | Venom Burst | Damages all enemies + applies 5 poison stacks |
| Colossus | Meteor Strike | 12 meteor impacts at random positions |
| Specter | Mirror Image | 3 homing exploding decoys |
| Juggernaut | Unstoppable | Full duration invincibility for ramming |

Each ultimate has a unique per-chassis visual color (defined in `ULT_COLORS` dict in settings.py) and distinct visual aura pattern rendered around the ship during the active duration.

### Copilots (8: Vex, Mira, Jax, Kael, Nova, Zara, Rex, None)

Companion AI with unique abilities. Selected in the Copilot screen. Up to 2 copilots depending on chassis slot config. Each copilot follows the player on a wing position (left or right) with floating animation and exhaust trail.

#### Boss Unlock Gates
Copilots are locked behind boss defeats. Must defeat the required boss before purchasing/recruiting.

| Copilot | Unlock Boss | Cost | Role |
|---------|-------------|------|------|
| None | - | Free | - |
| Vex | Sentinel (Wave 5) | 2000cr | DPS |
| Mira | Sentinel (Wave 5) | 2000cr | SUPPORT |
| Jax | Ironclad (Wave 10) | 2500cr | DEFENSE |
| Kael | Wraith Queen (Wave 15) | 3000cr | DPS |
| Nova | Hive Mind (Wave 20) | 3500cr | DPS |
| Zara | Overlord (Wave 25) | 4000cr | SUPPORT |
| Rex | Ironclad (Wave 10) | 2500cr | UTILITY |

#### Copilot Abilities

| Copilot | Ability | Effect |
|---------|---------|--------|
| Vex | Lightning Strike | Every 2 seconds, fires lightning at the highest-HP enemy for 4 damage |
| Mira | Repair Drone | Passive healing aura (handled in PlayingState) |
| Jax | Deflector Shield | Every 10 seconds, creates a 110px shield bubble that destroys enemy bullets for 1 second |
| Kael | Boss Hunter | Locks onto bosses, fires lightning every 2 seconds. All player damage to bosses is multiplied by 1.5x |
| Nova | Solar Flare | Every 5 seconds, erupts in a plasma nova dealing 3 damage to all enemies and bosses within 150px |
| Zara | Time Fracture | When the player takes actual HP damage, all enemies and bosses within 200px are slowed by 60% for 3 seconds |
| Rex | Lucky Magnet | Doubles pickup collection range. Every pickup has a 25% chance to give double value (shown as "LUCKY!" floating text) |

Locked copilots show "LOCKED" badge in the list and "Defeat [boss] to unlock" in the detail panel. Gate checks reference `save_data["bosses_defeated"]`.

---

## Wave & Objective System

### Wave Types

Standard, elite_surge, swarm, reinforced, dense, armored_up, bounty, hazard, swarm_rush

- **swarm_rush**: enemy_count_mult=3.0, hp_mult=0.4. Triple enemies with 40% HP each. Cap raised to 80 enemies.

### Wave Modifiers

Applied randomly to non-boss, non-hazard waves for variety.

- **glass_enemies**: Enemies have 50% HP but 1.6x speed. Fragile but fast.
- **explode_death**: Enemies chain-react on death, dealing 5 damage to nearby enemies within 100px. Particle burst on death.
- **magnet_rocks**: Asteroids home toward the player at 0.03 acceleration within 400px range.
- **cloaked_spawn**: Enemies spawn cloaked (low alpha). Must be discovered through proximity or damage.

### Objectives

Per-wave optional goals with credit + scrap rewards. Streak bonuses (+50cr per consecutive completion). PERFECT WAVE (no damage + objective) = 3x reward.

### Enemy Spawn Limits (Size Budget System)

- **Enemies per wave:** `min(40, 4 + wave * 1.2)`. Modified by "dense" (1.5x) and curse multipliers.
- **Size budget cap:** `ENEMY_SIZE_BUDGET` (30). Each enemy consumes a number of slots based on its base radius. The wave spawner pauses when the total budget is consumed. Queued enemies resume spawning as others are killed. A hard cap of `MAX_ACTIVE_ENEMIES` (25) still applies as a safety limit.
- **Slot cost by radius** (`ENEMY_SIZE_THRESHOLDS`):

| Max Radius | Slot Cost | Typical Enemies |
|------------|-----------|-----------------|
| 10 | 1 | seeker, scout, drone, swarmling |
| 14 | 1 | sniper, assassin, striker, warper |
| 22 | 2 | berserker, artillery, nexus, stalker |
| 35 | 3 | juggernaut, goliath, brute, harbinger |
| 36+ | 4 (default) | colossus, dreadnought, hive_queen |

- **Effect:** The budget naturally limits large enemies. A screen full of 30 swarmlings (cost 1 each) fills the budget, but only 7-8 large tanks (cost 3-4 each) can spawn simultaneously. This prevents screen cramping while preserving large swarm waves.
- **Budget pre-check:** Before spawning each enemy, the system checks if adding its slot cost would exceed the budget. If so, that spawn is deferred until budget frees up.
- **Helper:** `_current_enemy_budget()` computes `sum(e.slot_cost for e in self.enemies)` at spawn time.
- **Exempt from cap:** Boss summons, splitter/infestor death spawns, hive carrier spawns, trap crate elites, pre-wave special spawns (captains, nemesis, pirates).
- **HP compensation:** `wave_boost = 1 + min(wave * 0.12, 3.0)`. Individual enemies are tougher to compensate for lower total counts. At wave 25, enemies have 4.0x base HP (up from 2.5x).

**Increased HP for large tank enemies** (to compensate for fewer spawns):

| Enemy | Old HP | New HP |
|-------|--------|--------|
| juggernaut | 20 | 30 |
| goliath | 25 | 40 |
| colossus | 40 | 60 |
| dreadnought | 50 | 75 |
| harbinger | 35 | 50 |
| brute | 16 | 24 |
| hive_queen | 30 | 45 |
| hive_carrier | 18 | 28 |

### Explore Events

Between combat waves, a weighted random event is selected from the explore event pool. Events add variety to rest phases.

**Original Events:** asteroid_field, supply_drop, data_cache, scrap_storm, derelict_fleet, rest_stop, shop_beacon, rare_asteroid, nebula

**New Explore Events (6 enhancements):**

| Event | Weight | Effect |
|-------|--------|--------|
| mine_drift | 10 | Spawns 8-12 SpaceMines drifting through the field. "MINES DETECTED" warning. |
| gravity_riptide | 10 | Spawns 1-2 GravityWells + 2-4 pickups near each. Navigate around the pull. |
| solar_surge | 8 | Activates pulsing orange tint + 1 HP damage every 180 frames (respects i-frames/shields). Spawns asteroids + pickups. |
| pirate_ambush | 8 | Spawns a Pirate Marauder during explore with negotiation overlay. Weight 0 if pirate already active or wave too low. |
| nemesis_ambush | 5 | Spawns a Nemesis Enemy during explore. Weight 0 if nemesis interval not reached. |
| lore_beacon | 12 | Spawns a collectible LoreBeacon. Weight 0 if all 16 lore entries already seen. |

**Event Pool Weights:** Each event has a configurable weight in `EXPLORE_EVENT_WEIGHTS`. Ineligible events have weight zeroed at runtime.

### Explore Mini-Objectives

40% chance (`EXPLORE_OBJECTIVE_CHANCE`) per explore phase, an optional timed objective appears with bonus rewards.

| Objective | Target | Reward |
|-----------|--------|--------|
| Salvage Derelicts | 3 | 300 CR + 1 material |
| Clear Asteroids | 8 | 200 CR |
| Collect Pickups | 5 | 250 CR + 1 material |
| Survive Ambush | 1 (kill) | 500 CR + 2 materials |

- "Survive Ambush" only offered when pirate_ambush or nemesis_ambush is the active event
- Progress tracked via hooks in derelict salvage, asteroid destroy, pickup collect, and enemy kill code paths
- HUD shows objective label, progress counter, and progress bar in the top-right during explore
- Rewards granted immediately on completion with floating text

### Wandering Trader

A rare merchant ship that crosses the screen during explore, offering discounted goods.

- **First appearance:** Wave 3+
- **Spawn chance:** 18% per explore phase (independent of event)
- **Activation:** Fly within 100px proximity to trigger the shop overlay
- **Items:** 3 random items from pool (celestial materials at 105 CR, pickups at 70 CR)
- **Discount:** 30% off base prices (0.7 multiplier)
- **Entity:** WanderingTrader class, teal/green merchant ship, drifts horizontally, does not shoot
- **Shop overlay:** Dark overlay with 3 item cards, keys 1/2/3 or arrows+enter, ESC to close
- **Timer freeze:** Explore timer paused while shop is open

### Lore Beacons

Collectible floating beacons containing world-building text and a small credit bonus.

- **Entity:** LoreBeacon class, pulsing blue diamond with "LORE" label
- **Collection:** Magnet-pulled toward player, collected on contact
- **Content:** 16 unique lore entries about bosses, materials, chassis, and the game world
- **Credit bonus:** +50 CR per beacon (`LORE_BEACON_CREDIT_BONUS`)
- **Persistence:** Collected lore indices saved to `save_data["lore_seen"]`; once all 16 seen, lore_beacon weight drops to 0

### Space Weather Transitions

During the explore phase, the environment gradually transitions to preview the next wave's conditions.

- **Pre-selection:** Next wave's environment selected at explore start using `WAVE_ENV_WEIGHTS`
- **Gradual tint:** If next environment has a tint, it ramps from 0% to 100% over the explore duration
- **Asteroid density:** If next environment is asteroid_belt, density gradually increases during explore
- **Combat application:** When combat starts, the pre-selected environment is used instead of random selection
- **Boss waves:** Always preview "normal" (boss waves force normal environment)

### Ammo System

- No automatic ammo refill between waves (intentional tension)
- Ammo pickups spawn from kills and explore events
- Ammo Fabricator device regenerates ammo over time
- Equipment Ammo Recycler adds free shot chance
- Perk engine provides weapon-specific ammo bonuses

---

## Physics System

Realistic physics governs all entity interactions: momentum conservation, mass-based collisions, and gravitational effects.

### Mass Values
| Entity | Mass | Notes |
|--------|------|-------|
| Player ship | 5.0 | |
| Asteroid (large) | 12.0 | Radius 25-40 |
| Asteroid (medium) | 6.0 | Radius 15-22 |
| Asteroid (small) | 2.0 | Radius 8-12 |
| Enemy (base) | 3.0 | Elites: x2 |
| Boss | 50.0 | Barely pushed |
| Bullet | 0.3 | Momentum = mass * speed * (1 + dmg*0.1) |
| Pickup | 0.5 | Affected by gravity wells |

### Ship Movement
- **Drag:** 0.86 per frame (slightly drifty feel)
- **Soft boundary:** Spring force push-back at screen edges (strength 0.3) instead of hard clamp. Hard limit at -10/+10 past edges prevents escape.
- **Collision drag:** 0.7 multiplier applied to player velocity after asteroid impact

### Collision Types
All collisions use elastic impulse formula: `j = -(1+e) * relVel.dot(normal) / (1/m1 + 1/m2)`

1. **Asteroid-Player** (restitution 0.5): Elastic impulse with asteroid kick capped at 0.5 velocity to prevent asteroids from flying away on impact. Overlap separation runs independently of impulse.
2. **Bullet-Asteroid:** Momentum transfer scales with bullet speed, damage, and inverse asteroid mass. Heavy weapons visibly shove asteroids.
3. **Bullet-Enemy:** Enemies get pushed when hit. Bosses (mass 50) barely move; basic enemies slide noticeably.
4. **Asteroid-Asteroid** (restitution 0.7): Pairwise elastic collisions with overlap separation and rotation transfer. Conserves momentum.
5. **Asteroid-Enemy** (restitution 0.6): Asteroids bounce off enemies and deal impact damage when relative speed > 1.0. Damage = impactSpeed * asteroidMass * 0.1.

### Asteroid Physics
- **No drag:** Space has no air resistance. Asteroids maintain velocity indefinitely (realistic). Only max speed capped at 6.0 to prevent bullet-launched runaways.
- **Lifetime:** 1200 frames (20 seconds) safety net. In practice, asteroids drift offscreen naturally.
- **Entry directions:** Top (35%), top-left (15%), top-right (15%), left (12%), right (12%), bottom (11%). Bottom-entry asteroids drift upward at 0.8x speed.
- **Tumbling rotation:** Random speed (-1.5 to 1.5 deg/frame), creating realistic erratic tumbling.
- **Fragment inheritance:** When destroyed, child asteroids inherit 70% of parent velocity plus random spread (simulating fragmentation debris).
- **Collision behavior:** Bullet impacts transfer momentum proportional to bullet mass and speed / asteroid mass, capped at 0.4 velocity per hit.

### Sprite Sheet System (`sprite_sheet.py`)
Generic, reusable sprite sheet loader used by both chassis blueprints and asteroid sprites.
- **Two grid modes:**
  - *Divider mode:* auto-detects colored grid lines (e.g. pink borders in `blueprints.png`). Set `border_color`.
  - *Uniform mode:* simple `cols x rows` split (e.g. asteroid sheets). Set `cols` and `rows`.
- **Configurable colors:**
  - `border_color` + `border_tolerance` — grid divider line color for auto-detection and per-pixel removal.
  - `sprite_bg` + `bg_tolerance` — chroma key background color to remove.
- **Background removal:** When both colors are set, uses per-pixel scan (handles tolerance + two colors). When only `sprite_bg` is set, uses fast `set_colorkey` + `convert_alpha`.
- **Content cropping:** Optional `crop=True` trims each cell to its non-transparent bounding box with configurable `padding`.
- **Returns:** List of `(row, col, Surface)` tuples for the caller to map however needed.

### Asteroid Rendering
- **Procedural vector asteroids** generated per-instance via `_gen_shape()` + `_gen_details()` + `_render_surface()`.
- **Rotation:** 5-degree snap rotation cache (`_rot_snap`, `_rot_cache`).
- **Draw accents:** Type-specific ring outlines (ember=orange, crystal=purple, void=purple) and damage crack lines render on top in `draw()`.

### Gravity Well Effects
Gravity wells now affect all entity types:
- **Player:** Full pull strength within radius (existing)
- **Enemies:** 30% pull strength for friendly wells (existing)
- **Asteroids:** 60% pull strength within 1.5x radius (new)
- **Scrap/Celestial drops:** 80% pull strength within 1.5x radius (new)

### Explosion Push
When an AOE explosion occurs (radius > 0):
- Enemies within radius are pushed away: `force * (1 - dist/radius) / mass`
- Asteroids within 1.5x radius are pushed away with same falloff
- Push force: 8.0 base (configurable via EXPLOSION_PUSH_FORCE)

### Data Location
All physics constants defined in `settings.py` under `# --- Physics Constants ---`. Asteroid mass set in `enemies.py` Asteroid.__init__. Collision logic in `game_states.py` PlayingState.update().

### Visual Feedback
Every collision type produces visible sparks at the contact point:
- **Asteroid-Asteroid:** 3-6 sparks (blended color), count scales with impact speed
- **Asteroid-Player:** 4-8 sparks (cyan/asteroid blend) + screen flash in asteroid color
- **Asteroid-Enemy:** 2-4 sparks (enemy color) when impact speed > 1.0
- **Bullet-Asteroid:** 2-3 sparks (weapon color) reflected off asteroid surface

**Directional screen shake:** Impacts push the screen in the hit direction. `shake_dir` adds directional bias on top of random shake.

**Micro-flashes:** High-damage hits (dmg >= 8) trigger a 2-frame screen flash in weapon color.

**Bullet trails:** Heavy weapons (Railgun, Missile Pod, Nuke, Ion Cannon) store last 5 positions as fading afterimage lines. Nuke emits smoke particles, Ion Cannon emits electric sparks, Missile Pod has bright engine glow.

### Weapon Special Mechanics

Several weapons have unique mechanics beyond simple projectiles:

#### Acid Pool (ID 18) — Dissolving Zone
- Fires a slow projectile (speed 0.6x) that creates a dissolving zone on impact or expiry
- Pool lasts 3 seconds (180 frames), 4.5s when evolved (MK2: pool size +50%)
- Pool radius: 40px base, 55px evolved
- Deals 0.8 damage every 0.5 seconds to all enemies inside the zone
- Perks can increase tick damage and add slow effect
- Pool visuals: animated green bubbling circle with fade-out

#### Napalm Launcher (ID 35) — Burning Pools
- Fires incendiary rounds that create burning pools on impact
- Pool lasts 5 seconds (300 frames), affected by napalm_pool_duration perk
- Pool radius: 50px, deals 0.8 damage every 0.5 seconds
- Enemies standing in napalm pools also receive burn DOT (1.5s burn)
- Pool visuals: animated orange/red fire effect with fade-out
- True area denial — forces enemies to move or take continuous fire damage

#### Plasma Cutter (ID 32) — Short Range
- Focused plasma blade with limited range (~234px, ~292px with range perk)
- High damage (2.0x multiplier) and piercing (1 base, 2 with perk)
- Designed for close-quarters combat — requires aggressive positioning
- Rapid fire (18-frame cooldown)

#### Hellfire Lance (ID 25) — Burn Amplification
- Burning projectile that ignites targets for 3-second burn DOT
- ALL damage sources deal +30% to burning targets (global amplification)
- Rewards aggressive play: ignite then follow up with heavy hits
- Burn duration extendable via hellfire_lance_burn_duration perk

#### Holy Lance (ID 27) — Execute Healing
- Blessed energy spear with +100% damage to targets below 50% HP (EXECUTE!)
- Execute kills restore 1 HP to the player
- Execute threshold can be raised above 50% via perk
- Encourages target prioritization — finish wounded enemies for healing

#### Frost Ray (ID 36) — Frozen Crit Bonus
- Cryo beam that freezes (stuns) targets on hit
- Built-in mechanic: frozen enemies take DOUBLE crit damage from ALL weapons
- Freeze duration affected by cryo_caster_freeze_duration perk
- Freeze spread perk: frozen status spreads to nearby enemies within 80px
- Combo weapon: freeze targets then switch to high-crit weapon for massive damage

#### Glitch Shot (ID 30) — Confusion (Enemies Attack Each Other)
- Electronic warfare rounds that apply CONFUSED status to enemies
- Confused enemies attack other enemies every 20 frames (0.33s)
- Confusion lasts ~3 seconds (180 frames), duration affected by perk
- Confused enemies also receive a stun (half confusion duration)
- Friendly-fire bullets from confused enemies deal contact_dmg damage
- Targets other non-confused enemies within 200px

#### Lightning Chain (ID 37) — Chain Arcing
- Arcing electricity that jumps between up to 5 nearby enemies (8 when evolved)
- Each chain target within 200px receives 70% of primary damage
- Secondary chains (after first jump) deal 40% damage
- Additional chains available via perk

#### Cluster Bomb (ID 34) — Sub-munition Split
- Fragmentation ordnance that splits into 8 sub-munitions on expiry
- Each bomblet has 30px AOE and deals 1 damage
- Homing bomblets available via perk
- Extra bomblets available via perk

#### Gatling Turret (ID 38) — Deployable Auto-Turret
- Deploys a stationary auto-turret at your current position
- Turret lasts 10 seconds (20 seconds when evolved/MK2)
- Auto-targets and fires at nearest enemy within 300px range
- Fires every 3 frames with slight spread
- Multiple turrets can be deployed simultaneously
- Turret damage scales with weapon level and upgrades
- Visual: circle with range indicator and rotating barrel pointing at target
- 60-frame deployment cooldown (longer than normal weapons)

### Ion Cannon Charge Mechanic (Weapon ID 33)

The Ion Cannon uses a unique hold-to-charge, release-to-fire system unlike any other weapon:

**Charging:**
- Hold SPACE (or fire button) while Ion Cannon is selected to accumulate charge
- Charge builds over 90 frames (1.5 seconds) from 0% to 100%
- Visual: cyan particles spiral inward toward the ship during charge
- Charge bar appears below the ship showing current charge level
- Bar turns white and ship glows with pulsing ring at full charge

**Firing (on release):**
- Minimum 10% charge required to fire
- Damage scales: 2x base at min charge -> 10x base at full charge
- AOE scales: 30px at min -> 100px at full charge
- Speed scales: 0.5x at min -> 1.0x at full charge
- Pierce: 0 at low charge, 1 at 80%+, 3 at 100% with Ion Cannon Mastery
- Slow effect: bullets are slow at <50% charge, full speed at 50%+
- Cooldown: 20 frames at min charge -> 60 frames at full charge

**Full Charge Rewards (80%+):**
- Screen shake + cyan flash
- "CHARGED!" or "FULL CHARGE!" floating text
- Larger glowing energy orb projectile visual

**Ion Cannon Mastery (Research):**
- +30% charge speed (charges faster)
- Full charge grants 3 pierce (penetrates multiple targets)

**Data:** `_ion_charging`, `_ion_charge`, `_ion_charge_pct` in PlayingState. Bullet stores `ion_charge` key for visual scaling.

---

## Combat Feel & QoL

### Weapon Recoil
Heavy weapons kick the ship backward on fire. Defined in `WEAPON_RECOIL` dict (settings.py).
- Applies velocity kick: `player_vel -= fire_direction * recoil_strength`
- Visual offset: ship sprite shifts backward 2-4px, decays at 0.6x per frame
- Weapons with recoil: Heavy Cannon (1.2), Siege Mortar (1.8), Railgun (1.5), Missile Pod (0.8), Nuke (2.0), Flak Cannon (0.6), Gravity Bomb (1.0), Hellfire Lance (1.0), Siege Breaker (1.4), Ion Cannon (1.2)

### Engine Flame Animation (REMOVED)

Per-frame animated engine exhaust flames have been removed from both enemy and player ships. The animated flame rendering added visual noise without gameplay value, making the screen harder to read during dense combat.

- **Removed from settings.py:** `BEHAVIOR_ENGINE_POS` dict, `ENGINE_FLAME_CORE`, `ENGINE_FLAME_MID`, `ENGINE_FLAME_OUTER`, `ENGINE_FLAME_TIP`, `ENGINE_FLAME_FLICKER_SPEED`, `ENGINE_FLAME_FLICKER_AMP` constants.
- **Removed from enemies.py:** Per-frame 4-layer flame rendering block in `Enemy.draw()`.
- **Removed from playing_state.py:** Player ship twin engine exhaust flame rendering.
- **Retained:** Static metallic engine nozzle housings baked into sprites at generation time (sprites.py). Ships still have visible engine bells, just no animated flames.

### Damage Number Scaling
Floating damage text scales with hit magnitude using 3 font tiers:
- Small (< 5 dmg): `BODY_SM` font
- Medium (5-14 dmg): `BODY_MD` font, also used for keywords (CRIT, WEAK!, IMMUNE, etc.)
- Large (15+ dmg): `BODY_LG` font, faster upward velocity (-3.5), scale pop animation (shrinks from 1.6x to 1.0x over 20 frames)

### Off-Screen Threat Indicators
Arrow indicators at screen edges during combat, pointing toward off-screen enemies/bosses:
- Red arrows for regular enemies (8px), gold for elites, purple for bosses (12px)
- Max 8 indicators, prioritized: bosses > elites > nearest enemies
- 20px margin from screen edges, 30px from top (below HUD bar)

### Pickup Types & Collection

In-combat pickups drop from enemies and asteroids:

| Type | Auto-Apply | Effect |
|------|-----------|--------|
| Health | Yes | +1 HP immediately |
| Shield | No | Adds to inventory, activate with [Q] |
| Ammo | Yes | +30 ammo to all weapons immediately |
| Power | No | Adds to inventory, activate with [T] for 2x damage 10s |
| Weapon | Yes | +50 ammo + 100 credits |

Shield and Power pickups are stored in the player's inventory for manual activation via keyboard (Q/T) or HUD button clicks. This lets the player choose when to use them strategically.

### Pickup Magnetism
All pickups (health, shield, ammo, power) are attracted toward player within magnet_range:
- Base magnet range: 100px (was 80px)
- Accelerating pull: `speed = 3.0 + (1.0 - dist/range) * 5.0` (closer = faster)
- Visual trail: 25% chance per frame of colored particle between pickup and player
- Stacks with existing magnet upgrades (perm_levels, Scrap Magnet device, research)

### Mercy Pickup System
When the player is below 40% HP, pickup drops are biased toward health pickups:
- Normal weights: health 30, ammo 25, power 20, shield 15, weapon 10
- Mercy weights: health 55, ammo 15, power 10, shield 15, weapon 5

### Early Game Pickup Rate
Waves 1-10 have a 10% base pickup drop rate per enemy kill (was 6%). This helps new players sustain themselves through the learning period.

### Early Game Balance Tuning

**Wave Clear Healing:**
- Waves 1-10: +2 HP per wave clear (with floating text indicator)
- Waves 11+: +1 HP per wave clear (unchanged)

**Rest Stop Healing:**
- Below 50% HP: rest stop heals +2 HP (was always +1)
- Above 50% HP: rest stop heals +1 HP (unchanged)

**Rest Stop Event Weight:**
- Increased to 12 (was 5), making healing events 2.4x more common

**Early Wave Enemy Scaling:**
- Waves 1-5: `min(40, 3 + wave * 1.0)` enemies (fewer, gentler)
- Waves 6+: `min(40, 4 + wave * 1.2)` enemies (unchanged)

**Early Wave Spawn Rate:**
- Waves 1-4: minimum 1200ms between spawns (slower cadence)
- Waves 5+: normal formula `max(400, 1500 - wave * 80)`

**Early Wave Credit Bonus:**
- Waves 1-8: +150 bonus credits per wave clear to help afford shop items

**Early Explore Duration:**
- Waves 1-5: 600 frame base (10 seconds, was 8 seconds)
- Waves 6+: 480 frame base (unchanged)

**Guaranteed Early Explore Events:**
- Wave 1: always supply_drop (free pickups)
- Wave 2: rest_stop if damaged, otherwise data_cache/supply_drop/scrap_storm
- Wave 3: guaranteed mine_drift/gravity_riptide/lore_beacon for variety
- Wave 4: guaranteed field_requisition (pre-boss preparation)

**Invincibility Frames:**
- Normal damage: 50 frames (was 40), giving ~0.83 seconds of safety

**Combo Window:**
- Increased to 150 frames (was 120), making kill chains 25% easier to maintain

---

## Wave Environments

Random environmental conditions applied per wave (boss waves always "normal"):

| Environment | Weight | Asteroid Density | Tint | Special Effect |
|---|---|---|---|---|
| Normal | 50% | 1.0x | None | None |
| Asteroid Belt | 20% | 3.0x | None | Triple asteroid spawns |
| Nebula | 15% | 0.5x | Purple (40,20,60) | Reduced asteroid count, purple overlay |
| Solar Flare | 15% | 1.0x | Orange (60,30,0) | Pulsing orange overlay, periodic 1 HP damage to ALL entities (every 300 frames) |

Environment is announced in wave intro banner alongside wave modifier.

### Environment Announcements

When a non-normal environment is selected, a center-screen splash announcement appears for `ENV_SPLASH_DURATION` (90 frames = 1.5 seconds). Announcements are defined in `WAVE_ENV_ANNOUNCEMENTS` dict (settings.py):

| Environment | Announcement Text | Color |
|---|---|---|
| Asteroid Belt | ENTERING ASTEROID BELT | Orange (255, 180, 80) |
| Nebula | NEBULA DETECTED | Purple (180, 120, 255) |
| Solar Flare | SOLAR FLARE WARNING | Red-orange (255, 120, 60) |

The splash renders centered below the wave announce banner, using a pulsing alpha fade effect (sin-based). Timer decays alongside other game timers in the update loop.

Defined in `WAVE_ENVIRONMENTS`, `WAVE_ENV_WEIGHTS`, and `WAVE_ENV_ANNOUNCEMENTS` (settings.py).

### Sector Backgrounds (SECTOR_THEMES in settings.py)

The space background changes color per sector (every 5 waves), cycling through 8 distinct themes. Stars are tinted to match. Transitions between sectors are smooth (lerped over 90 frames).

| Sector | Waves | Background | Star Tint | Mood |
|--------|-------|-----------|-----------|------|
| Deep Space | 1-5 | Cool blue (4,8,22) | Blue-white | Calm starting zone |
| Nebula Drift | 6-10 | Violet (14,6,24) | Purple | Mysterious |
| Crimson Expanse | 11-15 | Dark red (22,5,10) | Red | Hostile territory |
| Emerald Void | 16-20 | Teal-green (4,18,14) | Green | Alien space |
| Solar Corona | 21-25 | Amber (22,14,4) | Warm gold | Near a star |
| Twilight Rift | 26-30 | Indigo (10,6,20) | Deep purple | Dimensional rift |
| Blood Nebula | 31-35 | Magenta-red (20,4,14) | Pink-red | Danger zone |
| Frozen Abyss | 36-40 | Icy cyan (6,14,22) | Cyan | Cold depths |

After wave 40, sectors cycle from the beginning. Sector name is shown in the wave intro banner above the wave number.

Implementation: `main.py` `update_and_draw_stars()` computes sector index from `bg_wave`, lerps `bg` fill and star tint multipliers between previous and current sector using `_sector_blend` (0..1).

---

## Boss Special Attacks

Each of the 5 boss types now has unique special attacks in addition to the shared 4-phase pattern:

### Sentinel (SHIELDED)
- Phase 2+: Shield pulse every 180 frames (12 bullets in expanding ring)
- Phase 3+: Full invulnerability for 60 frames every 300 frames (shows "SHIELDED!" text, all damage blocked)

### Ironclad (ARMORED)
- Phase 2+: Charge attack every 240 frames (lunges toward player, leaves trail bullets with 90-frame lifetime)
- Phase 3+: Slam shockwave on charge arrival (16 bullets in 360-degree burst)
- Trail bullets are stationary hazard zones that expire after 1.5 seconds

### Wraith Queen (UNARMORED)
- Phase 2+: Teleport strike every 200 frames (relocates + 5-bullet aimed burst)
- Phase 3+: Summons mirror images (2 extra minions every 360 frames)

### Hive Mind (SWARM)
- Phase 2+: Focused fire burst every 150 frames (5 rapid aimed shots)
- Phase 3+: Passive regeneration (1% max HP every 60 frames)

### Overlord (CYCLES)
- Phase 1: Armor set by phase number (standard rate)
- Phase 2+: Faster timer-based armor cycling (every 180 frames, overrides phase-based cycling)
- Phase 3+: Fires color-coded bullets matching current armor phase every 25 frames

### Cycling Boss Specials (Waves 30-75)
After wave 25, bosses cycle through 10 new types. Each has unique phase 2+ and phase 3+ attacks:

| Boss | Wave | Armor | Phase 2 Attack | Phase 3 Enhancement |
|------|------|-------|----------------|---------------------|
| Void Reaver | 30 | UNARMORED | Dimensional Rift: 8 slow bullets in ring at offset position (200f) | Teleport + 16-bullet homing burst (homing=0.02) |
| Storm Titan | 35 | SHIELDED | Lightning Chain: 3 fast tight-spread bullets (160f, spd=8) | Storm Surge: 20-bullet horizontal wall (300f) |
| Plague Mother | 40 | SWARM | Toxic Cloud: 6 slow lingering bullets at player position (180f, life=300) | 12-bullet homing ring (homing=0.01) |
| Siege Breaker | 45 | ARMORED | Artillery Barrage: 3 large spread shots (200f) | Siege Mode: locks position, rapid dual fire for 120 frames (400f) |
| Dark Archon | 50 | SHIELDED | Mind Spike: 1 fast homing bullet (homing=0.04, spd=5, 150f) | Psionic Storm: 8-bullet homing ring (homing=0.015, 240f) |
| Crimson Warden | 55 | ARMORED | Blood Lance: 5 tight-spread fast burst (180f) | Vampiric Drain: heals 0.5% max HP/120f + 3 aimed shots/90f |
| Null Wyrm | 60 | UNARMORED | Void Coils: 6 bullets in weaving sin(timer) pattern (140f) | Gravity Pull: 4 bullets/frame random burst for 60 frames (300f) |
| Omega Construct | 65 | SHIELDED | Turret Deploy: 4 stationary bullets placed around boss (spd=0, life=300, 200f) | Seeking missiles (_missile=True, homing=0.06, 120f) |
| Entropy Lord | 70 | SWARM | Chaos Volley: 5 bullets randomized speed/dir/color (120f) | Entropy Ring: 16 bullets alternating speeds (240f) |
| Primordial | 75 | SHIELDED | Primordial Echo: cycles simplified versions of all 5 original boss attacks (180f) | Genesis Spiral: dual counter-rotating 10-bullet spirals (200f) |

- Siege Breaker's Siege Mode freezes movement for 120 frames during rapid fire
- Crimson Warden's Vampiric Drain heals based on max HP, capped at 0.5% per tick
- Primordial Echo cycles: shield ring, charge burst, teleport burst, focused fire, armor-colored shots

---

## Enemy Ship Designs

Sprite reference for all 56 enemy ships. All sprites are procedurally generated in `sprites.py` (`_gen_enemy_sprites()`), sized by `max(64, int(radius * 9.8))` pixels. Pirate variants use dedicated `_draw_pirate_*` functions with darker metallic palettes and crimson accent markings. Tier 3+ enemies get a colored badge dot (T3=gold, T4=orange, T5=red) in the top-right corner.

### Tier 4-5 Capital Ship Enhancements

Tier 4 and tier 5 enemies receive dramatic visual upgrades to match their combat significance. These enhancements are applied ON TOP of the base behavior hull via `if tier >= 4:` and `if tier >= 5:` blocks in each `_draw_*_ship()` function.

**Tier 4+ Enhancements (all behaviors):**
- Extended wing/armor plate structures beyond the base hull width
- Additional weapon ports and gun barrels on wing hardpoints
- Extra engine nacelles (side-mounted, typically 2 additional)
- Reinforced hull plating and structural extensions

**Tier 5+ Enhancements (all behaviors except swarm):**
- Large central **reactor core** (`_reactor_core()` helper) — glowing multi-layered energy orb with outer glow halo, concentric ring details, and white-hot center. This is the most visually striking tier 5 feature.
- **Weapon pods** (`_weapon_pod()` helper) — housing blocks with vertical gun barrels at wing extremities
- Extended outer wing structures reaching 1.0-1.14x the base hull radius
- Triple gun batteries on armor wings (3 barrels per side)
- Additional outer engine pods (6-7+ total engines on tanks)
- Side-mounted weapon arrays

**Per-Behavior Tier 5 Identity:**

| Behavior | Tier 5 Name | Capital Ship Feel |
|----------|-------------|-------------------|
| rush | Capital Interceptor | Extended blade wings, dual nose guns, small reactor |
| strafe | Heavy Fighter | Double wing layer, 6+ engines, central reactor |
| snipe | Heavy Sniper | Dual barrel system, extended stabilizers, wing engines |
| orbit | Heavy Gunship | Massive reactor dome (0.2x radius), wing gun batteries |
| teleport | Phase Capital | 5-prong array, triple energy cores, phase nodes |
| bomb | Heavy Bomber | Extended warhead pods, heavier armor ring, thicker spikes |
| tank | Capital Warship | Massive reactor (0.22x), triple gun batteries, weapon pods, 7+ engines |

### Hull Archetypes (by behavior)

Each behavior type has a distinct hull silhouette so players can identify enemy types at a glance:

| Behavior | Hull Silhouette | Key Features |
|----------|----------------|--------------|
| rush | Arrow / missile | Pointed nose, swept wing fins, single cockpit eye, single rear engine |
| strafe | Fighter | Swept-back wings (7-point polygon), twin wing accent stripes, twin rear engines |
| snipe | Rifle | Long thin body, forward scope barrel with lens tip, stabilizer tail fins, single engine |
| orbit | Octagon | Bulky 8-sided hull (alternating radii), vertical armor plate stripes, twin engines |
| teleport | Ghost | Irregular 8-point jagged shape, vertical phase-line slits, glowing tinted cockpit |
| swarm | Dart | Tiny diamond arrow, single cockpit dot, single engine pip |
| bomb | Mine | Circular body, 6 radial spike protrusions, glowing core center |
| tank | Fortress | Wide 8-point hull, cross-pattern armor seams, gun port bar, triple engines |

### Reds (R dominant, low G/B)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Seeker | seeker | (255, 50, 50) | 1 | rush | 8 | Tiny bright-red missile. Needle nose, micro wing fins. Smallest rush hull. |
| Scout | scout | (255, 80, 80) | 1 | rush | 10 | Small coral-red arrow. Pointed nose, two swept fins, single cockpit dot. |
| Berserker | berserker_e | (255, 50, 0) | 3 | rush | 20 | Large flame-red missile. Extended nose (tier 3+), prominent wing fins, big cockpit eye. |
| Assassin | assassin | (180, 50, 50) | 3 | teleport | 11 | Small dark-crimson ghost hull. Jagged 8-point silhouette, three vertical phase slits, blue-tinted cockpit. |
| Stalker | stalker | (140, 60, 60) | 4 | snipe | 13 | Medium maroon rifle body. Long barrel with scope lens, small tail fins. Dark, stealthy sniper. |
| Brute | brute | (200, 50, 50) | 4 | tank | 28 | Large blood-red fortress. Wide armored hull, cross seams, gun port bar, triple engine glow. |
| Annihilator | annihilator | (255, 50, 30) | 5 | strafe | 24 | Large scarlet fighter. Broad swept wings, twin accent stripes, big cockpit, heavy twin engines. |
| Cutlass Jack | pirate_cutlass | (220, 50, 60) | 5 | rush | 22 | Aggressive ram ship. Blade-edge wings with crimson accent stripes, reinforced ram plate at nose, twin afterburner nacelles. Darkened pirate palette. |
| Big Hank | pirate_tank | (200, 80, 80) | 5 | tank | 28 | Massive armored dreadnought. Triple heavy engines, side turret mounts with weapon ports, layered armor plates, crimson command stripe. Darkened pirate palette. |

### Oranges (R high, G medium, B low)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Interceptor | interceptor | (255, 120, 80) | 1 | strafe | 12 | Small orange fighter. Swept wings, twin accent stripes, cockpit dot, small twin engines. |
| Bomber | bomber | (255, 160, 50) | 1 | bomb | 16 | Medium amber mine. Round body, 6 radial spikes, orange-red glowing core center. |
| Raider | raider | (255, 140, 80) | 1 | strafe | 14 | Medium peach-orange fighter. Swept wings, accent stripes, twin engines. |
| Grunt | grunt | (200, 80, 60) | 1 | orbit | 18 | Medium burnt-orange octagon. Bulky body, vertical armor plates, large cockpit, twin engines. |
| Heavy Drone | heavy_drone | (255, 130, 100) | 2 | strafe | 16 | Medium salmon-orange fighter. Wider swept wings, thicker accent stripes, bigger engines. |
| Enforcer | enforcer | (200, 100, 60) | 2 | orbit | 22 | Large rust-orange octagon. Thick armor plates, prominent vertical seams, big cockpit, twin engines. |
| Charger | charger | (255, 80, 40) | 2 | rush | 18 | Medium red-orange missile. Large pointed nose, prominent wing fins, big engine. |
| Marauder | marauder | (255, 160, 100) | 2 | strafe | 16 | Medium peach fighter. Swept wings, light accent stripes, twin engines. |
| Artillery | artillery | (255, 180, 80) | 3 | snipe | 18 | Medium gold-orange rifle. Long barrel with big scope lens, stabilizer fins, single engine. |
| Demolisher | demolisher | (255, 100, 30) | 4 | bomb | 24 | Large dark-orange mine. Big round body, 6 thick spikes, bright glowing core. Massive blast radius. |
| Iron Mags | pirate_gunner | (255, 120, 80) | 5 | strafe | 22 | Heavy gunship with wing-mounted gun pods. Four weapon barrels, wide attack wings with crimson leading-edge stripes, dual crimson command stripes on hull. Darkened pirate palette. |
| Boom Betty | pirate_bomber | (255, 160, 50) | 5 | bomb | 24 | Bulky demolition ship. Wide bomb-bay wings with X-pattern warning markings, glowing crimson payload core, blunt armored nose. Darkened pirate palette. |

### Golds / Yellows / Tans (R+G high, B low)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Swarm Drone | swarm_drone | (200, 200, 100) | 1 | swarm | 6 | Tiny yellow-green dart. Minimal diamond arrow, single dot cockpit, orange engine pip. |
| Juggernaut | juggernaut | (200, 140, 50) | 3 | tank | 32 | Very large bronze fortress. Wide hull, thick cross seams, gun port, triple big engines. |
| Goliath | goliath | (220, 160, 50) | 3 | tank | 35 | Huge gold-bronze fortress. Massive body, heavy cross armor, gun port, triple engines. |
| Tick | tick | (220, 160, 50) | 3 | swarm | 8 | Tiny gold dart. Same color as Goliath but miniature. Armored micro-unit. |
| Colossus | colossus | (180, 160, 120) | 4 | tank | 40 | Enormous tan fortress. Widest tank hull, thick armor seams, gun port, big triple engines. |
| Templar | templar | (255, 220, 100) | 5 | strafe | 18 | Medium bright-gold fighter. Gleaming swept wings, accent stripes, cockpit, twin engines. |
| Judicator | judicator | (255, 200, 80) | 5 | snipe | 16 | Medium warm-gold rifle. Long barrel, scope lens, tail fins, single engine. |
| Dreadnought | dreadnought | (150, 130, 100) | 5 | tank | 45 | Massive gray-brown fortress. Largest enemy hull, heavy cross armor, gun port, triple engines. |
| Dead-Eye Voss | pirate_sniper | (180, 140, 60) | 5 | snipe | 20 | Long-range precision ship. Asymmetric scope housing with crimson lens, extended barrel with muzzle ring, stabilizer fins with crimson stripes. Darkened pirate palette. |

### Greens (G dominant)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Sentry | sentry | (100, 200, 100) | 1 | snipe | 12 | Small mid-green rifle. Thin body, forward scope barrel with lens, small tail fins, single engine. |
| Swarm Alpha | swarm_alpha | (180, 255, 80) | 2 | swarm | 8 | Tiny lime-green dart. Bright diamond arrow, dot cockpit, small engine pip. |
| Sniper | sniper | (50, 255, 100) | 2 | snipe | 12 | Small neon-green rifle. Thin body, prominent scope barrel, stabilizer fins. |
| Splitter | splitter | (200, 255, 100) | 3 | rush | 18 | Medium yellow-green missile. Extended nose (tier 3+), wing fins. Splits on death. |
| Infestor | infestor | (100, 200, 50) | 3 | orbit | 16 | Medium olive-green octagon. Bulky body, armor plates, cockpit, twin engines. |
| Swarmer | swarmer | (100, 200, 80) | 4 | swarm | 6 | Tiny teal-green dart. Smallest swarm arrow, single dot, engine pip. |
| Hive Carrier | hive_carrier | (80, 180, 60) | 4 | orbit | 28 | Large forest-green octagon. Wide hull, thick armor plates, big cockpit, twin engines. |
| Lich | lich | (120, 255, 80) | 5 | orbit | 20 | Medium bright-green octagon. Glowing hull, armor plates, big cockpit, twin engines. |
| Hive Queen | hive_queen | (80, 220, 50) | 5 | orbit | 30 | Large dark-green octagon. Massive body, thick plates, big cockpit, twin engines. |

### Blues (B dominant)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Probe | probe | (150, 200, 255) | 1 | swarm | 8 | Tiny ice-blue dart. Pale diamond arrow, dot cockpit, engine pip. |
| Drone | drone | (255, 100, 100) | 1 | strafe | 14 | Medium coral-pink fighter. Swept wings, accent stripes, cockpit dot, twin engines. |
| Shield Bearer | shield_bearer | (80, 180, 255) | 2 | orbit | 20 | Medium sky-blue octagon. Bulky body, vertical armor plates, big cockpit, twin engines. |
| Phantom | phantom | (100, 150, 255) | 2 | teleport | 14 | Medium indigo ghost hull. Jagged 8-point shape, phase slits, blue-white glowing cockpit. |
| Pulse Mine | pulse_mine | (150, 180, 255) | 2 | bomb | 14 | Medium pale-blue mine. Round body, 6 spikes, glowing core. Shielded EMP bomb. |
| Aegis | aegis | (80, 160, 255) | 3 | tank | 26 | Large blue fortress. Wide hull, cross armor, gun port, triple engines. |
| Nexus | nexus | (100, 180, 255) | 4 | orbit | 22 | Large azure octagon. Thick armor plates, big cockpit, twin engines. |
| Plasma Knight | plasma_knight | (50, 200, 255) | 4 | strafe | 18 | Medium cyan fighter. Swept wings, bright accent stripes, cockpit, twin engines. |

### Purples / Pinks (R+B mix)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Cloaker | cloaker | (100, 100, 140) | 2 | teleport | 12 | Small gray-violet ghost. Muted jagged shape, faint phase slits, dim cockpit. |
| Wraith | wraith | (160, 120, 255) | 3 | teleport | 14 | Medium lavender ghost. Jagged 8-point hull, bright phase slits, vivid blue-tinted cockpit. |
| Revenant | revenant | (180, 100, 255) | 4 | teleport | 16 | Medium violet ghost. Jagged hull, prominent phase slits, bright cockpit. |
| Voidwalker | voidwalker | (150, 50, 200) | 4 | teleport | 14 | Medium dark-purple ghost. Deep violet jagged hull, phase slits, glowing cockpit. |
| Phase Lord | phase_lord | (200, 150, 255) | 5 | teleport | 16 | Medium bright-lilac ghost. Vivid jagged hull, many phase slits, intense cockpit. |
| Omega Drone | omega_drone | (255, 100, 200) | 5 | strafe | 20 | Large hot-pink fighter. Swept wings, magenta accent stripes, cockpit, twin engines. |
| Harbinger | harbinger | (200, 180, 220) | 5 | orbit | 34 | Very large mauve octagon. Pale hull, thick armor plates, big cockpit, twin engines. |
| Shade Wrynn | pirate_ghost | (150, 80, 200) | 5 | teleport | 20 | Sleek stealth corvette. Angular faceted hull, phase generator fins with crimson glow slits, phase core with pink glow, crimson accent lines on hull flanks. Darkened pirate palette. |

### Darks (Very low brightness)

| Name | Key | RGB | T | Behavior | R | Hull |
|------|-----|-----|---|----------|---|------|
| Shadow | shadow | (60, 40, 80) | 5 | teleport | 10 | Small near-black ghost. Ultra-dark violet jagged hull, barely visible phase slits. Nearly invisible. |

### Boss Ships (96x96, facing down)

All 15 bosses have unique, highly detailed 96x96 sprites generated procedurally in `sprites.py` (`_gen_boss_sprites()`). Each boss is instantly recognizable by its silhouette and design language.

#### Original 5 Bosses (Redesigned)

| Name | Wave | Armor | RGB | Hull |
|------|------|-------|-----|------|
| Sentinel | 5 | SHIELDED | (80, 160, 255) | "Ancient Shield Nexus" — Hexagonal shield frame with nested inner hex, 6 orbiting shield node circles on outer ring, central eye with bright core and iris ring, etched circuit lines radiating from center to vertices, shield rune marks on each face. |
| Ironclad | 10 | ARMORED | (200, 140, 50) | "Indestructible War Engine" — Heavy rectangular tank body with beveled armor plates, 4 corner turret mounts (small squares with gun barrels), central reinforced viewport with layered plating, rivet dots along armor seams, exhaust ports with engine glow, cross-hatch armor texture lines. |
| Wraith Queen | 15 | UNARMORED | (140, 80, 220) | "Phantom Matriarch" — Flowing organic crown shape with 5 spires, ghostly wisps trailing below (flowing tendrils), dual glowing eyes with fading trails, translucent layered body (lighter toward edges), small orbs orbiting the crown. |
| Hive Mind | 20 | SWARM | (80, 180, 60) | "Living Superorganism" — Asymmetric organic mass with 7 cell node circles, pulsating veins connecting cells (thick lines), central nucleus with bright core, spore sacs budding off edges (small bumps), 5-6 tendril extensions reaching outward, layered membrane shading (lighter inner, darker outer). |
| Overlord | 25 | CYCLES | (200, 50, 200) | "Supreme Fleet Commander" — Grand command ship silhouette (diamond + wing extensions), golden crown ridge with 7 spires, triple concentric power rings, 3 satellite weapon pods on ring positions, central eye/core with multi-layered glow, command bridge viewport detail. |

#### 10 New Bosses (Waves 30-75)

| Name | Wave | Armor | RGB | Hull |
|------|------|-------|-----|------|
| Void Reaver | 30 | UNARMORED | (100, 50, 200) | Jagged angular predator shape (star-like with asymmetric points), dark near-black void center with bright rim, distortion lines radiating from void center, sharp blade-like wing extensions. |
| Storm Titan | 35 | SHIELDED | (50, 200, 255) | Massive cloud-like body with lightning bolt shapes, bright crackling arcs between nodes, eye of storm at center (calm bright circle), jagged electric crown. |
| Plague Mother | 40 | SWARM | (120, 200, 50) | Bulbous organic sac body (irregular blob), multiple spawning pods (small circles budding off), toxic drip tendrils below, pustule details with varying green shading, infection veins spreading outward. |
| Siege Breaker | 45 | ARMORED | (200, 180, 100) | Massive siege cannon front (barrel shape), heavy tracked fortress body, reinforced plate armor with bolt marks, smoke stacks / exhaust pipes. |
| Dark Archon | 50 | SHIELDED | (200, 100, 255) | Humanoid upper silhouette (shoulders, head, floating), psionic crown halo above head, energy wings spreading from shoulders, rune circle at center. |
| Crimson Warden | 55 | ARMORED | (255, 60, 60) | Tower shield front profile, crossed blade emblem on shield face, spiked pauldrons on sides, fortification battlements on top. |
| Null Wyrm | 60 | UNARMORED | (40, 40, 80) | Serpentine S-curve body, multiple segmented sections, dim glowing dots along spine, open maw at head with teeth, tail trailing off with fade. |
| Omega Construct | 65 | SHIELDED | (255, 200, 255) | Perfect geometric form (dodecagon + internal star), precise technical circuit-board lines, central processor core (bright), symmetrical weapon arrays. |
| Entropy Lord | 70 | SWARM | (150, 255, 200) | Fractal-inspired shape (recursive triangles), chaotic swirling pattern lines, multiple unstable cores (3-4 glowing points), cracking/breaking edges. |
| Primordial | 75 | SHIELDED | (255, 255, 200) | Largest/most complex design. Ancient stone-like texture (concentric irregular rings), rune carvings (angular marks on body), central ancient eye (layered glow), 4 elemental nodes at cardinal points (each a different color: red, blue, green, gold), weathered crack lines across surface. |

### Boss Visual FX System

Each boss has unique animated visual effects rendered live each frame in `Boss.draw()` (enemies.py). Effects use `pygame.time.get_ticks()` for smooth real-time animation with no per-frame surface allocations.

#### Per-Boss Animated Effects

Unique overlays drawn after the sprite but before the HP bar:

| Boss | Animation | Details |
|------|-----------|---------|
| Sentinel | Rotating shield ring | 6 shield node dots orbit slowly (BOSS_ROT_SLOW = 0.001 rad/tick) |
| Overlord | Triple counter-rotating power rings | 3 rings at different speeds (slow, -med, fast), each with 4 dots |
| Wraith Queen | Ghostly wisps | 4 wisps at varying radii with sin() offset, fading alpha |
| Hive Mind | Orbiting spore cells | 5 cells orbit at medium speed with slight radius variation |
| Dark Archon | Rotating rune circle | 12-point rune circle rotates at medium speed + 4 rune nodes |
| Omega Construct | Rotating star pattern | 6-line star rotates precisely at slow speed |
| Primordial | Elemental orbit | 4 colored nodes (red, cyan, green, gold) orbit slowly |
| Storm Titan | Lightning arcs | Flickering arcs between random positions, refreshed each frame |
| Void Reaver | Distortion wave | Expanding/contracting ring ripple using sin() modulation |
| Entropy Lord | Chaotic fragments | 3 orbiting fragments at varying speeds and radii |
| Null Wyrm | Spine glow trail | Glowing dots along serpentine path with sin() offset |
| Crimson Warden | Shield sparks | Small spark points at 4 cardinal positions |
| Plague Mother | Toxic drip particles | Green drip dots falling below the boss |
| Siege Breaker | Smoke puffs | Small gray circles rising above the boss |

#### Phase-Specific Auras

Escalating visual intensity as boss takes damage:

| Phase | HP Threshold | Visual Effect |
|-------|-------------|---------------|
| Phase 1 | 100%-60% | No aura (clean sprite only) |
| Phase 2 | 60%-30% | Subtle glow ring in boss color (thin, alpha-blended) |
| Phase 3 | 30%-15% | Boss color aura + red warning shimmer ring |
| Phase 4 | Below 15% | Multi-layer aura: inner red + outer white crackling ring (BOSS_PHASE4_PULSE speed) |

#### Enrage Effect

When boss enrages: rapid flickering multi-ring with red-orange-yellow gradient (3 concentric rings) plus 4 directional flame wisps rotating at BOSS_ENRAGE_FLICKER speed. Replaces the old single-ring enrage.

#### Armor-Typed Rings

Visual ring style matches boss armor type:

| Armor Type | Ring Style |
|-----------|------------|
| SHIELDED | Hexagonal shield segments (6 arcs) with bright nodes at vertices (BOSS_ARMOR_NODE_R, BOSS_SHIELD_HEX_GAP) |
| ARMORED | Thick angular bracket lines at 4 cardinal points |
| SWARM | Organic dotted ring with 8 small orbiting cell dots |
| UNARMORED | Dim broken/dashed ring (8 segments with gaps) |

#### Constants (settings.py)

| Constant | Value | Purpose |
|----------|-------|---------|
| BOSS_AURA_BASE_R | 6 | Added to boss radius for base aura size |
| BOSS_ROT_SLOW | 0.001 | Slow rotation speed (rad/tick) |
| BOSS_ROT_MED | 0.003 | Medium rotation speed |
| BOSS_ROT_FAST | 0.005 | Fast rotation speed |
| BOSS_ENRAGE_FLICKER | 0.025 | Enrage ring flicker speed |
| BOSS_PHASE4_PULSE | 0.018 | Phase 4 aura pulse speed |
| BOSS_ARMOR_NODE_R | 3 | Armor ring node dot radius |
| BOSS_SHIELD_HEX_GAP | 4 | Gap between hexagonal shield segments |

### Summary

- 50 standard enemies + 6 pirate variants = **56 total enemy ships**
- **15 boss ships** (96x96) with unique sprites and per-boss animated visual FX
- Column key: T = Tier, R = collision radius, RGB = base color tuple

---

## Enemy AI Behaviors

### Flanking
- Strafe enemies use `_flank_side` (-1 or 1) to prefer one side of the player during approach
- Creates natural pincer movements when multiple strafe enemies engage

### Low-HP Retreat
- Strafe, orbit, and snipe enemies retreat when below 25% HP
- Retreat lasts 120 frames: move away from player at 1.5x base speed
- Triggers once per enemy (does not re-trigger after expiry)
- Speed is restored to original (wave-scaled, elite-boosted) value after retreat ends

### Swarm Pack Coordination
- Swarm-type enemies gain +20% speed when 2+ allies within 100px
- Encourages natural clustering behavior

### Formation Spawning
Squad spawns use formations instead of random scatter:
- V-Formation (30% chance, 3+ units): Arrow shape, leader ahead of wings
- Line Formation (20% chance, 2+ units): Side-by-side sweep
- Scattered (50%): Current random positioning

### Behavior-Specific Bullet Visuals (BEHAVIOR_BULLET_STYLES)

Each enemy behavior type fires visually distinct projectiles so players can identify threats by bullet appearance:

| Behavior | Bullet Color | Trail | Size | Description |
|----------|-------------|-------|------|-------------|
| strafe | Cyan (0, 220, 220) | 6px | 3 | Rapid blaster bolts. Medium trail, standard size. |
| snipe | Lime (100, 255, 80) | 16px | 2 | Laser-like shots. Long bright trail with mid-section glow. |
| orbit | Amber (255, 180, 50) | 8px | 4 | Plasma rounds. Medium trail, larger projectile with outer glow. |
| teleport | Purple (180, 80, 255) | 12px | 3 | Phase bolts. Long trail with mid-section glow. |
| tank | Red-orange (255, 100, 60) | 4px | 5 | Heavy cannon rounds. Short trail, largest projectile with outer glow. |

- Rush, swarm, and bomb behaviors do not fire bullets (melee/suicide attackers).
- Boss bullets retain their own color system (defaults to ENEMY_COLOR pink if no color specified).
- Bullet style attributes (color, trail_len, bsize, bwidth) are set at Enemy creation from `BEHAVIOR_BULLET_STYLES` and passed into each bullet dict.
- The bullet sprite cache keys include size, so different-sized bullets get distinct cached sprites.
- Snipe and teleport bullets (trail >= 12px) render an extra brighter mid-section trail line for a laser-like appearance.

### Fleet Composition Announcement

The wave intro banner now shows a "FLEET:" line announcing which behavior types are in the incoming wave:

- Appears as a third line below the wave type label and modifier/hostile count
- Each behavior label is rendered in its bullet color (from BEHAVIOR_BULLET_STYLES) or CLR.DIM for non-shooting types
- Labels use `BEHAVIOR_FLEET_LABELS` dict: Rushers, Fighters, Snipers, Gunships, Warpers, Swarm, Bombers, Tanks
- Only shows behaviors whose enemy types are unlocked at the current wave
- Boss waves show the boss name and armor type instead of fleet composition
- Helps players prepare weapon loadout strategy by knowing which enemy types to expect

---

## Run Modifiers

Roguelike modifiers that alter run stats. Selected from main menu with [M] key (max 2 active).

| Modifier | Unlock Wave | Effect |
|---|---|---|
| Glass Cannon | 10 | 2x damage, 50% HP |
| Scavenger | 10 | 2x pickup range, 0.75x damage |
| Berserker | 20 | +1% damage per kill, resets on hit |
| Minimalist | 20 | 1 weapon slot, 3x damage |
| Lucky | 30 | 1.5x crit chance, 2x material drops |

- Unlocked based on `run_history.best_wave`
- Stored in `save_data["active_run_modifiers"]`
- Berserker stacks displayed in HUD badge (e.g. "BERSERKER x15")
- Active modifiers shown as orange badges below research buffs in left HUD panel

---

## Combat Variety Overhaul

### Bounty Targets

Named elite enemies that spawn randomly during non-boss waves (wave 8+, 12% chance, minimum 5-wave interval). Each bounty has a unique base type, HP/speed multipliers, color, and a behavior twist.

- **Behavior twists**: spawn_minions (spawns 2 ticks every 120 frames), armor_cycle (cycles armor type every 180 frames), clone_self (spawns 1HP clone every 200 frames), teleport_spam (teleports near player every 60 frames)
- **Rewards**: Bonus credits + celestial materials on kill, shown as gold floating text and splash announcement
- Tracked via `self._bounty_target` and `self._bounty_name`

### Dimensional Rifts (replaces Skip Explore + Route Choices)

After wave clear (every RIFT_INTERVAL waves, wave RIFT_MIN_WAVE+, non-boss), a **Dimensional Rift** is detected. Players choose from 3 random alternate dimensions or stay in normal space.

**Trigger**: Combat-to-explore transition, every 3 non-boss waves starting at wave 3

**Choosing a rift**:
- Skips the explore phase entirely (risk: no field req, no black market, no healing pickups)
- Next wave plays in the chosen dimension with unique combat modifiers
- Rewards multiplied by the rift's reward_mult (1.5x to 3.5x)
- Rift effects reset after the wave ends

**Choosing Stay ([4] or ESC)**:
- Normal explore phase proceeds as usual

**10 Dimensions** (DIMENSIONAL_RIFTS dict in settings.py):

| Dimension | Risk | Reward | Effect |
|-----------|------|--------|--------|
| Shadow Realm | HIGH | 2.0x | 300px visibility radius around player; darkness everywhere else |
| Mirror Dimension | MEDIUM | 1.5x | All bullets gain +2 bounces off screen edges |
| Temporal Rift | MEDIUM | 1.75x | Enemies half speed, double enemy count |
| Void Pocket | LOW | 1.5x | Zero-gravity drift, erratic enemy movement, 2x materials |
| Inferno Core | EXTREME | 3.0x | All enemies take 1 burn damage every 60 frames |
| Nano Swarm | HIGH | 2.5x | Triple enemy count at 30% HP |
| Phantom Zone | MEDIUM | 2.0x | Enemies phase in/out (immune when phased), player gets 2x fire rate |
| Gravity Maelstrom | HIGH | 1.75x | Everything pulled toward screen center, heal 2 HP on wave clear |
| Chaos Dimension | EXTREME | 3.5x | Wave modifier rotates every 8 seconds |
| Crystal Cavern | MEDIUM | 2.0x | Indestructible crystal asteroid barriers, 3x materials |

**Overlay**: Full-screen dark overlay with 3 rift cards showing icon, name, risk badge, reward multiplier, word-wrapped description, and key hints [1][2][3]. Stay option shown below as [4]. Supports keyboard and mouse input.

**State variables**: `_rift_active`, `_rift_options`, `_rift_selection`, `_rift_effects`, `_rift_reward_mult`

### Random Mid-Wave Events

During combat (wave 5+, non-boss), random events can trigger with RANDOM_WAVE_EVENT_CHANCE probability per frame, with RANDOM_WAVE_EVENT_COOLDOWN between events.

**6 Event Types** (RANDOM_WAVE_EVENTS dict):

| Event | Effect |
|-------|--------|
| Asteroid Shower | Spawns 15 asteroids at once |
| Supply Drop | Spawns 5 random pickups |
| Enemy Reinforcements | Spawns 2-6 extra enemies (scales with wave) |
| Solar Pulse | All enemies take 3 damage, screen flash |
| Power Surge | Player gets 2x damage for 5 seconds |
| Gravity Anomaly | All enemies pulled toward random point, asteroids displaced |

Events announce with floating text and screen shake. Power surge shows a pulsing HUD countdown.

### Escort Waves

Every ESCORT_WAVE_INTERVAL waves (starting at ESCORT_FIRST_WAVE), a CargoShip spawns that the player must protect. Enemy bullets deal 3 damage to the escort.

- **Success**: Escort exits screen alive = ESCORT_SURVIVE_CREDITS credits + ESCORT_SURVIVE_MATERIALS celestial materials
- **Failure**: Escort destroyed = particle explosion + "CARGO DESTROYED!" text
- Escort HP shown as top-center percentage HUD element with color-coded health

### Dual Boss Encounters

At wave 30+ (DUAL_BOSS_START_WAVE), boss waves have a 50% chance to spawn two bosses instead of one:

- Each boss has DUAL_BOSS_HP_MULT (40%) of normal HP
- Bosses are spaced DUAL_BOSS_SPACING pixels apart
- Both bosses have 80% radius for visual clarity
- "DUAL BOSS ENCOUNTER!" announced with red floating text

### Weapon Mods

Temporary weapon modifications that drop from elite enemies (15% chance) and bosses (40% chance):

- Displayed as collectible pickups on the battlefield
- Active mod shown as left-side HUD badge with remaining wave count
- Duration decrements by 1 each wave; mod expires when waves_left reaches 0
- Only one weapon mod can be active at a time
- Defined in WEAPON_MODS dict (settings.py)

### Route Choices (REMOVED)

Replaced by Dimensional Rifts system above. The ROUTE_CHOICES dict has been removed from settings.py.

### Wave Milestones

Specific wave numbers trigger title unlocks (WAVE_MILESTONES dict). When reached:

- Title added to `save_data["unlocked_titles"]`
- First title auto-set as `active_title`
- Splash announcement with milestone-specific color
- Screen flash and shake for impact

### Elite Affixes (New)

Three new elite affixes added to ELITE_AFFIXES:

- **splitting**: On death, spawns 2 smaller copies with 40% HP and 80% radius. Copies have `_affix_split_done=True` to prevent infinite splitting.
- **haste_aura**: Nearby allies within 100px get +30% speed. Speed boost applied once per enemy (tracked via `_haste_boosted`).
- **phase_shift**: Every 150 frames, becomes immune to bullets for 30 frames. During phase shift, bullets pass through the enemy.

---

## Save Data Structure

### Core Fields

```
credits, scraps, data_cores, perm_levels, unlocked_chassis, current_chassis,
loadout, unlocked_weapons, weapon_levels, unlocked_synergies,
unlocked_copilots, current_copilot, bosses_defeated,
celestial_inventory, crafted_items, evolved_weapons
```

### Phase 5 Additions

```
discovered_shop_items: []     # list of discovered supply/equipment keys
purchased_supplies: {}        # per-run: {"health_pack": 2} -- reset at run end
equipment_levels: {}          # permanent: {"auto_magnet": 1, "ammo_recycler": 2}
active_run_modifiers: []      # list of active modifier keys (max 2)
run_stats: {                  # cumulative stats for discovery conditions
    "elite_kills": 0,
    "total_pickups": 0,
    "total_scraps": 0,
    "ammo_empty_count": 0,
    "survive_low_hp": 0,
    "pirate_kills": 0
}
```

### AI System Data

```
ai_learned_data: {               # AI persistence (saved at wave end, game over, victory)
    "ai_system": {               # EnemyAISystem learned state
        "mode": "EVOLVED",       # AI mode at time of save (OFF/ADAPTIVE/EVOLVED/APEX)
        "frame": 12450,          # total frames processed
        "adaptive": {...},       # MLP weights, mood, multipliers, total_updates, flow_reward
        "neat": {...},           # genomes (nodes, connections), generation, best_fitness
        "ppo": {...}             # actor/critic MLP weights, total_updates, avg_loss/entropy
    },
    "director": {                # AIDirector state (delegates to AdaptiveLearner)
        "mood": "BALANCED"       # current mood label
    }
}
```

### Explore Phase Additions

```
lore_seen: []                # list of lore entry indices the player has collected
```

### Save Migration

- `_merge_loaded()` in `main.py` uses `setdefault()` for all new fields
- Evolved weapons at old level 5 auto-migrate to level 6
- Retroactive discovery checking runs against existing save data
- `lore_seen` defaults to empty list for old saves
- `drone_level` defaults to 0 (no drones) for new saves. Old saves with drone_level >= 1 keep their existing level.
- `ascension_level` defaults to 0 for new saves.

---

## Ascension (Prestige) System

Endgame progression loop. After reaching wave 25+ and dying, the player can ascend for a permanent damage bonus.

### How It Works
- **Eligibility**: Reach wave 25+ in a run, then die. The [A] ASCEND button appears on the Game Over screen.
- **Reward**: Each ascension level grants +5% permanent damage bonus (applied as multiplier to `_run_mod_dmg` in `enter()`).
- **Max Level**: 10 (max +50% damage at `ASCENSION_DMG_CAP`).
- **HUD**: Golden "ASCENSION X" badge on left panel during gameplay when level > 0.

### What Resets vs. What Stays

| Resets | Stays |
|--------|-------|
| Credits to 0 | Unlocked weapons, chassis, copilots |
| Checkpoint to wave 1 | Weapon levels, perm upgrades |
| Purchased supplies | Research, crafted items |
| Active run modifiers | Celestial materials, equipment |
| | Bosses defeated, run history |
| | Scraps, data cores, reputation |
| | Ascension level (increments) |

### Constants
- `ASCENSION_MIN_WAVE = 25` — minimum wave to unlock ascension
- `ASCENSION_DMG_BONUS = 0.05` — +5% per level
- `ASCENSION_DMG_CAP = 0.50` — max +50%
- `ASCENSION_MAX_LEVEL = 10`
- `CLR_ASCENSION = (255, 220, 150)` — golden color for UI elements

### Save Data
- `ascension_level`: integer (0-10), persists permanently

---

## Controls & Key Bindings

### Movement

| Key | Action |
|-----|--------|
| W / UP | Move Up |
| S / DOWN | Move Down |
| A / LEFT | Move Left |
| D / RIGHT | Move Right |
| SHIFT | Dash |
| SPACE / CLICK | Fire Weapon |

### Weapon Slots

| Key | Action |
|-----|--------|
| 1-6 | Switch Weapon Slot |

### Items & Abilities (QERTY layout, skipping W to avoid movement conflict)

| Key | Action | HUD Label |
|-----|--------|-----------|
| Q | Shield Charge | [Q] SHIELD |
| E | HP Ration | [E] HP |
| R | Ammo Refill | [R] AMMO |
| T | Power Surge | [T] PWR |
| Y | Ultimate Ability | [Y] ULT |
| Z | Deploy Missile Battery | [Z] MISSI RDY |
| X | Deploy Tesla Pylon | [X] TESLA RDY |
| C | Deploy Shield Drone | [C] SHIEL RDY |
| V | Deploy Flame Sentry | [V] FLAME RDY |
| F5 | Deploy Strike Team (one-use per run) | [F5] STRIKE |
| F6 | Deploy Heavy Escort (one-use per run) | [F6] ESCORT |
| F7 | Deploy Bomber Wing (one-use per run) | [F7] BOMBER |
| F8 | Deploy Sniper Pair (one-use per run) | [F8] SNIPER |
| F9 | Deploy Swarm Pack (one-use per run) | [F9] SWARM |

Legacy keys F1-F4 still work as secondary bindings for the 4 consumables.

### System

| Key | Action |
|-----|--------|
| ESC | Pause (gameplay) / Back (menus) |
| F11 | Toggle Fullscreen |
| TAB | Controls screen (from menus) |

### Data Location

- Key bindings: `game_states.py` -- `PlayingState.handle_events()` (KEYDOWN handlers)
- Controls screen: `game_states.py` -- `ControlsState`
- In-game controls overlay: `game_states.py` -- `PlayingState.draw()` (controls overlay section)
- HUD action button labels: `game_states.py` -- `_action_btns` list in `PlayingState.draw()`

---

## File Map

| File | Responsibility |
|------|---------------|
| `main.py` | GameApp entry point, save/load, state machine, star background |
| `settings.py` | All constants: WEAPONS, CHASSIS, SHOP_SUPPLIES, SHOP_EQUIPMENT, DISCOVERY_CONDITIONS, SHOP_RESEARCH_GATES, BLUEPRINT_UNLOCKS, colors, tuning |
| `game_states.py` | Re-export shim. Menu states in menu_states.py, PlayingState in playing_state.py |
| `weapon_animations.py` | 47 procedural weapon animation functions (ANIM_FNS dispatch table), standalone showcase viewer, integrated into Armory and Garage UI |
| `research_lab.py` | RESEARCH_LAB (300+ items), LAB_TAG_COLORS, LAB_FILTER_TABS |
| `research_effects.py` | get_research_bonuses(), WEAPON_RESEARCH_GATES, effect aggregation |
| `research_tree_state.py` | Research Laboratory UI (3 tabs: WEAPONS/CHASSIS/CRAFTING, sidebar categories, tree view, detail panel, cross-references) |
| `perk_engine.py` | PerkEngine class (230+ pre-cached perk attributes, gameplay hooks) |
| `sprite_sheet.py` | Generic sprite sheet loader: divider scanning, chroma key removal, uniform/auto grid, configurable colors |
| `enemies.py` | Enemy, Boss, Asteroid (sprite sheet + procedural fallback), Derelict, Pickup, CelestialDrop, etc. |
| `copilots.py` | CoPilot companion AI |
| `ui_renderer.py` | UIRenderer: scanlines, sci-fi panels, HUD bars |
| `test_arena.py` | TestArenaState: debug sandbox extending PlayingState with spawn menu, god mode, AI freeze |

---

## Wave Curses / Mutators

Every 3 waves (non-boss, starting wave 6), a selection screen offers 2 random curses. Player picks one or skips (ESC/3). Curses add difficulty in exchange for rewards.

### Curse Definitions (WAVE_CURSES in settings.py)
| Curse | Effect | Reward |
|-------|--------|--------|
| Bullet Hell | Enemies fire 2x faster | +50% credits |
| Glass Cannon | 2x player damage, HP capped at 1 | +75% credits |
| Famine | No ammo pickups spawn | Kills refund 5 ammo |
| Nemesis | Elite stalker spawns each wave | Drops rare materials |
| Iron Will | No healing pickups | +100% scraps |
| Swarm Surge | +50% enemy count | +30% all drops |

### Implementation
- `self.curse_selection_active`: Pauses gameplay for selection overlay
- `self.active_curse`: Dict with curse properties, or None
- Selection UI: 2 cards + skip button, keyboard (1/2/3) or mouse click
- Curse resets on death
- `enemy_fire_mult`: Applied in Enemy.update() via `fire_rate_mult` parameter
- `hp_cap`: Enforced each frame in _update_impl()
- Pickup filtering: CURSED! text when ammo/health blocked
- HUD: Active curse badge shown in top-right (red)

---

## Rogue-lite Run Perks

During explore phases (every 2 waves from wave 3+), player chooses 1 of 3 random perks **only if the wave objective was completed** (not failed). Only 1 perk is chosen per selection event. Perks stack within a run and reset on death.

### Perk Definitions (RUN_PERKS in settings.py)
| Perk | Effect |
|------|--------|
| Ricochet | Bullets bounce once off screen edges |
| Vampiric | 10% chance to heal 1 HP on kill |
| Overclock | +25% fire rate, +15% speed |
| Scavenger | +50% pickup magnet range |
| Armor Pierce | Ignore 50% enemy resistance |
| Critical Eye | +10% crit chance |
| Thick Skin | +2 max HP (immediate) |
| Ammo Hoarder | +25% ammo from all sources |
| Chain Lightning | ENERGY hits arc to 1 nearby enemy |
| Explosive Rounds | EXPLOSIVE hits have +20% AOE |

### Implementation
- `self.run_perks`: List of active perk keys
- `self.perk_selection_active`: Pauses for selection overlay
- Selection UI: 3 cards with icon/name/desc, keyboard (1/2/3) or mouse
- Perks never repeat within a run (excluded from pool once picked)
- HUD: Perk icons shown as green badges on left side

---

## Enemy Escalation Behaviors

Progressive enemy upgrades at wave thresholds. Applied automatically, no UI needed.

### Wave 10+ (ESCALATION_DODGE_WAVE): Bullet Dodging
- Strafe, snipe, and orbit enemies dodge player bullets within 80px
- Perpendicular dodge for 20 frames, 60-frame cooldown
- Dodge direction based on _flank_side for consistency

### Wave 20+ (ESCALATION_AFFIX_WAVE): Elite Affixes
Elite enemies gain 1 random affix from ELITE_AFFIXES:
| Affix | Effect |
|-------|--------|
| Shielded | 50% damage reduction for first 3 seconds |
| Teleport | Repositions every 4 seconds |
| Explosive Death | Spawns 8-bullet ring on death |
| Vampiric | Heals 1 HP per hit landed on player |

### Wave 25+ (ESCALATION_ADAPT_WAVE): Adaptive Resistance
- Tracks player's most-used damage type per wave
- After 50% of enemies killed, remaining spawns gain reduced resistance to top damage type
- "ENEMIES ADAPTING" floating text when triggered
- Counter: Vary damage types throughout the wave

---

## Destructible Drones

Drones are now entity-based with HP, replacing the old bullet-only system. Drones must be purchased as a device — players start at level 0 (no drones). Level 1 costs 1500cr to install.

### Drone Stats (DRONE_LEVELS in settings.py)
| Level | Count | Damage | Range | Fire Rate | HP | Cost |
|-------|-------|--------|-------|-----------|-----|------|
| 0 | 0 | - | - | - | - | Free (default) |
| 1 | 1 | 0.4 | 300 | 35 | 3 | 1500cr |
| 2 | 1 | 0.6 | 350 | 28 | 4 | Upgrade cost |
| 3 | 2 | 0.8 | 400 | 22 | 5 | Upgrade cost |
| 4 | 2 | 1.0 | 500 | 18 | 6 | Upgrade cost |
| 5 | 3 | 1.2 | 600 | 15 | 8 | Upgrade cost |

### Mechanics
- Drones orbit the player in concentric rings and fire at the nearest enemy in range
- Base drones orbit at DRONE_ORBIT_INNER (40px), colored yellow (DRONE_BASE_COLOR)
- Drone Commander bonus drones orbit at DRONE_ORBIT_OUTER (65px), colored cyan (DRONE_BONUS_COLOR)
- Bonus drones have a pulsing glow ring, slightly larger diamond shape, and fire cyan projectiles
- Enemy bullets can hit and destroy drones (collision radius DRONE_HIT_RADIUS = 20px)
- Destroyed drones respawn after DRONE_RESPAWN_TIME (300 frames = 5 seconds)
- "DRONE DESTROYED" floating text on destruction; "DRONE ONLINE" on respawn
- Visual: Diamond shapes with tiny HP bar; ghost outline when dead (yellow for base, blue-gray for bonus)
- "Drone Armor" research adds +2 HP to all drones
- Each drone independently targets the nearest enemy within its range (not round-robin)

---

## Ship Glow

A cached radial gradient glow rendered behind the player ship for visibility on dark backgrounds.

### Settings (settings.py)
- `SHIP_GLOW_RADIUS = 72` pixels
- `SHIP_GLOW_COLOR = (30, 140, 220)` cyan-blue base
- `SHIP_GLOW_ALPHA = 55` peak alpha at center
- `SHIP_GLOW_LAYERS = 24` gradient rings for smoothness

### Implementation
- `_build_ship_glow()`: Pre-renders a SRCALPHA surface once at game start
- Cubic ease-out falloff for soft edges, slight color brightening toward center
- Drawn with `BLEND_ADD` flag for additive blending (glows over dark areas, transparent on bright)
- Zero per-frame surface creation (cached single blit)

---

## Guide Screen

A 5-page tutorial/guide accessible from the main menu (GUIDE button or H key).

### Pages
1. Getting Started: Mission overview, wave flow, controls
2. Combat & Weapons: Damage types, armor system, weapon slots
3. Progression: Currencies, menu overview, boss unlocks
4. Advanced Systems: Wave curses, run perks, enemy escalation
5. Tips & Strategies: Survival tips, boss strategies, economy advice

### Navigation
- A/D or Left/Right arrows: Page navigation
- ESC: Return to menu
- Click: Prev/Next/Back buttons

---

## Combat Codex

An in-game knowledge base teaching weapon matchups, recommended loadouts, and boss strategies. Accessible from the main menu via the CODEX button or [X] key.

### Menu Screen (CodexState in menu_states.py)

Three tabs navigated with Left/Right arrows or Tab key:

**MATCHUPS Tab** - Damage Type vs Armor Type resistance matrix
- 4x4 grid showing KINETIC/ENERGY/EXPLOSIVE/ELEMENTAL vs UNARMORED/SHIELDED/ARMORED/SWARM
- Color-coded multipliers: gray (IMMUNE), brown (<1.0x resistant), white (1.0x neutral), yellow (>1.0x effective), bright yellow (WEAK 2x)
- Legend explaining value meanings + tip directing to COMBOS tab

**COMBOS Tab** - Recommended weapon combinations (CODEX_COMBOS in settings.py)
- 8 curated loadout recommendations with name, weapon list, and tactical description
- Scrollable list with alternating row backgrounds
- Examples: "Cryo Shatter" (Cryo Ray + Railgun), "Energy Storm" (Plasma Beam + Tesla Coil)

**BOSSES Tab** - Boss strategies (CODEX_BOSS_STRATEGIES in settings.py)
- 15 boss entries with wave number, armor type badge, weakness, and tactical tips
- Color-coded armor badges matching the resistance system colors
- Scrollable list ordered by wave appearance

### Contextual Wave Tips (in-game)

At each wave start, a contextual tip appears below the wave announce banner:

- **Wave-type tips** (`WAVE_ARMOR_TIPS` in settings.py): Maps wave types to armor advice. Example: "reinforced" wave shows "ARMORED foes ahead -- bring EXPLOSIVE weapons"
- **Boss armor tips** (`ARMOR_WEAKNESS_TIPS` in settings.py): On boss waves, shows the boss's weakness. Example: "SHIELDED boss -- ENERGY weapons deal 2x damage"
- Tips render centered below the wave number banner, using the tip's defined color
- Tips are visible for the duration of the wave announce timer

### Data Constants (settings.py)
- `CODEX_COMBOS`: 8 entries with name, weapons list, description, color
- `CODEX_BOSS_STRATEGIES`: 15 entries with name, wave, armor, weakness, tip, chassis
- `WAVE_ARMOR_TIPS`: 8 wave-type to tip mappings
- `ARMOR_WEAKNESS_TIPS`: 4 armor-type to tip mappings

### Navigation
- Main menu: CODEX button (right column) or [X] key
- Registered as "CODEX" state in main.py state dict
- ESC returns to main menu

---

## Pirate Encounters

Six unique pirate characters, each with a distinct personality, weapon style, and standard enemy behavior. Defeating pirates unlocks alien technology in the shop.

### The Pirate Crew (PIRATE_VARIANTS in settings.py)

| # | Key | Name | Behavior | HP | Speed | Armor | Weapon |
|---|-----|------|----------|----|----|-------|--------|
| 0 | pirate_cutlass | Cutlass Jack | rush | 18 | 4.5 | UNARMORED | Ramming berserker, no guns |
| 1 | pirate_gunner | Iron Mags | strafe | 22 | 3.2 | SHIELDED | Burst-fire strafing gunner |
| 2 | pirate_sniper | Dead-Eye Voss | snipe | 14 | 2.5 | UNARMORED | Long-range precision |
| 3 | pirate_bomber | Boom Betty | bomb | 25 | 2.0 | ARMORED | Explosive kamikaze |
| 4 | pirate_ghost | Shade Wrynn | teleport | 16 | 3.5 | SHIELDED | Blink ambusher |
| 5 | pirate_tank | Big Hank | tank | 35 | 1.5 | ARMORED | Slow heavy, spread-fire |

All pirates share: tier 5, unlock_wave 99 (not in normal spawn pool), accel 0.35, turn 3.0.

### Pirate Ship Visual Designs (sprites.py)

All pirate ships share a **crimson accent palette** (`_PIRATE_ACCENT = (220, 50, 60)`, highlight `(255, 100, 80)`) that marks them as hostile pirates. Each has a unique hull silhouette drawn procedurally:

**Cutlass Jack** (rush)
- Blade-like prow with reinforced ram plate at the nose, crimson edge accents along swept cutlass-shaped wings
- Twin afterburner nacelles for speed, narrow aggressive cockpit
- Central crimson war stripe running hull-length, battle scar details at high tiers
- Icon signature: sharp forward-pointing ram plate, swept blade wings

**Iron Mags** (strafe)
- Wide attack wings bristling with weapon mounts, wing-mounted gun pod nacelles with visible barrels
- Inboard engine nacelles, twin crimson command stripes flanking spine
- Forward weapon port on nose, heavy armor plates on wing surfaces
- Icon signature: widest wingspan of the crew, visible gun barrels extending forward from wing pods

**Dead-Eye Voss** (snipe)
- Elongated sleek hull with extended barrel forward of the cockpit, single high-power main engine
- Asymmetric stabilizer fins (port side heavier for scope housing), crimson scope lens dot
- Muzzle flash ring at barrel tip, narrow slit cockpit
- Icon signature: long thin profile with protruding barrel and asymmetric scope bulge on left side

**Boom Betty** (bomb)
- Bulky round-ish hull with heavy bomb bay doors on each wing, X-shaped crimson warning stripes on bay doors
- Glowing crimson payload core at center (pulsing explosive), twin heavy engines
- Blunt armored nose, crimson warning stripes on hull sides
- Icon signature: widest/bulkiest hull, visible bomb bay doors with warning markings, glowing center core

**Shade Wrynn** (teleport)
- Angular stealth-profile hull with faceted inner panels, phase generator fins extending from sides
- Crimson phase glow slits (vertical) on each fin, central phase core with glow dot
- Sharp stealthy nose cone, angular stealth markings as crimson accent lines
- Icon signature: angular faceted silhouette, vertical glowing slits on side fins, phase core glow

**Big Hank** (tank)
- Massive blocky hull with triple heavy engine cluster, heavy side armor blocks with turret weapon mounts
- Layered upper and lower armor plates, prominent forward gun port with thick weapon barrel
- Wide crimson command stripe down center, cross armor seams, most detail ports of any pirate
- Icon signature: largest and widest hull, visible side turret mounts, triple rear engines

### Shared Pirate Visual Overlay (enemies.py)

All 6 variants share an in-combat overlay rendered on top of their sprite:
- **Crimson pulsing ring**: Radius = ship radius + 14, pulses via `sin(ticks * 0.006)` between dim and bright crimson
- **Skull crossbones marker**: X-shaped lines in `(255, 100, 80)` drawn at ship center
- **Health bar**: Wide bar below ship showing HP fraction, shifts from crimson `(220, 50, 60)` to orange `(255, 80, 30)` below 30% HP
- **Name label**: Variant name in uppercase (e.g. "CUTLASS JACK") rendered in `(255, 180, 120)` above health bar
- **Armor state indicator**: "SHIELDED" in blue `(100, 180, 255)` or "ARMORED" in gold `(200, 140, 50)` below health bar when applicable

### Bounty Hunter Visual Design (enemies.py)

The Bounty Hunter is a hand-drawn entity (no sprite system):
- **Diamond shape**: 4-point polygon (radius 24), body color `(200, 50, 50)`, border in `(255, 200, 100)` gold
- **Skull-like inner face**: Two dark circles for eyes `(40, 10, 10)` at (-5, -3) and (+5, -3), dark rectangle mouth at (0, +2)
- **"BOUNTY HUNTER" label**: Gold `CLR_KEY_HINT (255, 200, 100)` text at FONT_TINY (15px) above ship
- **HP bar**: 40px wide, dark red track `(30, 10, 10)`, gold fill `(255, 200, 100)`
- **Combat**: Aggressive pursuit AI, caps at speed 3.5, fires crimson bullets `(255, 100, 80)` at speed 8 every 35 frames within 350px range

### Spawn Conditions (PIRATE_MARAUDER in settings.py)
- Pirates appear after the 1st boss, starting wave 6 (spawn_wave: 6)
- 18% random chance per eligible non-boss wave (spawn_chance: 0.18)
- **Guaranteed** if 7+ waves pass without a pirate encounter (guaranteed_interval: 7)
- Only 1 active at a time (_pirate_marauder_active flag)
- Never spawns on boss waves
- Random variant selected from PIRATE_VARIANTS on each spawn
- Stats multiplied: hp_mult 5.0 (stronger hull, no speed boost)
- Announced with "<PIRATE NAME> INCOMING" + screen shake
- `_last_pirate_wave` tracks when the last pirate appeared (0 = never)

### Negotiation System
When a pirate spawns, a negotiation overlay pauses gameplay with 3 choices:

| Option | Cost | Effect | Card Color |
|--------|------|--------|------------|
| FIGHT (key 1) | None | Engage in combat. Defeat for 500cr + 2 materials + alien tech discovery progress | Red `(255, 80, 80)` |
| PAY RANSOM (key 2) | 30% of credits (max 1000, min 200) | Pirate leaves peacefully. No combat, no rewards | Gold `(255, 220, 80)` |
| TRADE TECH (key 3) | 2 random materials | Pirate leaves + +5% crit chance this run | Blue `(100, 200, 255)` |

**Overlay UI**: 3 cards (350x140px each) centered horizontally, 20px gap between cards. Each card shows label, description, and detail text in its theme color. Mouse-clickable or key-selectable (1/2/3). If PAY is chosen but credits are insufficient, or TRADE is chosen with no materials, the player is forced to FIGHT.

**Gameplay Pause**: While the pirate negotiation overlay is active, the game update loop returns early (same pattern as perk/curse overlays). Enemies, bullets, and hazards are frozen until the player makes a choice. This prevents deaths while reading negotiation options.

### Combat AI
Pirates use **standard enemy behaviors** (rush, strafe, snipe, bomb, teleport, tank) — the same movement system as all other enemies. Each pirate fights according to its assigned behavior, giving each a distinct combat personality.

### Standard AI (all pirates)
Pirates use the exact same dodge, movement, and shooting code as regular enemies. No enhanced dodge or special impulse. They are standard enemies with boosted HP (5x) and unique pirate sprites.
- Uses velocity impulse (dodge_impulse: 6.0) instead of position teleport for smooth movement
- Always active regardless of wave (no escalation wave threshold needed)

### Defeat Rewards
- +500 credits
- 2 CelestialDrop material pickups spawned at death location
- **Center-screen splash**: "PIRATE DEFEATED: {name}" using `obj_splash` (120 frames, red)
- **Staggered floating texts**: "+500 CREDITS" (gold, large `_dmg:15`) at y-30, "+2 CELESTIAL MATERIALS" (purple, medium `_dmg:8`) at y+20
- Triple explosion (3 burst spawns), screen shake 25 (increased from 15)
- **Milestone announcements** at 1st, 3rd, 5th, 10th, 25th pirate kill (`PIRATE_KILL_MILESTONES` in settings.py): floating text "1ST PIRATE KILL!" / "PIRATE HUNTER!" etc.
- Increments run_stats.pirate_kills for discovery conditions

### Alien Tech Items (SHOP_ALIEN_TECH in settings.py)
Unlocked progressively by defeating pirates. Purchased in the shop ALIEN TECH tab. Each item has a pirate-themed flavor description.

| Item | Cost | Max Level | Effect | Value/Level | Unlock | Icon/Theme |
|------|------|-----------|--------|-------------|--------|------------|
| Evasion Matrix | 8,000 | 2 | Passive dodge chance vs enemy bullets | 5% | 1 pirate kill | Stolen reflex enhancer (agility) |
| Plunder Protocol | 10,000 | 2 | Bonus credits and material drops from all kills | 10% | 3 pirate kills | Salvage algorithms (loot multiplier) |
| Marauder Engine | 12,000 | 2 | Dash distance +15%, dash cooldown -15% | 15% | 5 pirate kills | Overclocked pirate thruster (mobility) |
| Signal Jammer | 15,000 | 2 | Enemies within 150px fire slower | 15% | 10 pirate kills | Pirate ECM array (area denial) |

### Alien Tech Effect Application Points
- **Evasion Matrix** (`passive_dodge`): Checked before `damage_player()` on enemy bullet hits. Rolls passive_dodge chance, shows "EVADE!" floating text on success
- **Plunder Protocol** (`plunder_bonus`): Applied as credit multiplier `(1 + bonus)` on kill credit awards
- **Marauder Engine** (`dash_enhance`): Multiplies `dash_range` by `(1 + bonus)`, reduces `dash_cd` by `(1 - bonus)`
- **Signal Jammer** (`enemy_slow_aura`): Enemies within 150px of player receive reduced `fire_rate_mult` in update loop

### Discovery Conditions
| Condition Key | Requirement |
|--------------|-------------|
| pirate_defeated | pirate_kills >= 1 |
| pirate_defeated_3 | pirate_kills >= 3 |
| pirate_defeated_5 | pirate_kills >= 5 |
| pirate_defeated_10 | pirate_kills >= 10 |

### Data Location
- Config: settings.py -- PIRATE_MARAUDER dict, pirate_marauder in ENEMY_TYPES
- Shop items: settings.py -- SHOP_ALIEN_TECH (evasion_matrix, plunder_protocol, marauder_engine, pirate_jammer)
- Discovery: settings.py -- DISCOVERY_CONDITIONS (pirate_defeated, _3, _5, _10)
- AI behavior: enemies.py -- Enemy.update() pirate_marauder branch
- Visuals: enemies.py -- Enemy.draw() pirate section, sprites.py pirate sprite loading
- Spawn/rewards: playing_state.py -- wave setup, enemy death handler
- Negotiation: playing_state.py -- _generate_pirate_offer(), _handle_pirate_negotiate_event(), _resolve_pirate_negotiate()
- Save data: main.py -- run_stats.pirate_kills default

---

## Test Arena

Debug sandbox for testing all gameplay elements without playing through normal waves. Inherits from PlayingState to reuse full combat mechanics (bullets, collisions, damage, particles, pickups, etc.).

### Access
- Main menu: [T] key or footer "Test Arena" hint
- Starts at wave 1 with god mode and infinite ammo ON by default

### Features
- **God Mode**: Player takes no damage (shows "GOD MODE" text on hit). Toggle with G or F9
- **Infinite Ammo**: Ammo auto-refills to 999 each frame. Toggle via panel
- **Freeze AI**: All enemies and bosses receive stun each frame, freezing them in place. Toggle with F10
- **No Wave Progression**: Game stays in combat phase, no automatic wave advancement
- **Debug Panel**: Right-side overlay with stats, spawn controls, and hotkey reference. Toggle with TAB

### Spawn Controls (Panel Buttons + Hotkeys)

| Action | Hotkey | Description |
|--------|--------|-------------|
| Spawn Enemy | F5 | Spawns next enemy type in cycle (all 50 types, sorted by tier) |
| Spawn Tier 1-5 | 1-5 | Spawns one of every enemy in that tier, spread across the screen |
| Spawn Pirate | F6 | Spawns a random pirate variant (no negotiation, unlimited count) |
| Spawn Boss | F7 | Spawns next boss in cycle (all 15 types, sorted by wave) |
| Spawn Asteroids | Panel | Spawns 8 random asteroids |
| Spawn Pickups | Panel | Spawns all pickup types + 3 celestial materials near player |
| Clear Enemies | F8 | Removes all enemies, bosses, and enemy bullets |
| Clear All | Panel | Removes all entities, particles, and floating text |
| Wave +5 | Panel | Increases wave counter by 5 (affects enemy scaling) |
| Give Resources | Panel | +5000 credits, +5 of each celestial material |

### Panel Display
- Current wave, enemy count, boss count
- Player HP and credits
- Next enemy and boss to spawn (preview)
- Event log showing recent spawn/action events (fades after 5 seconds)

### Navigation
- ESC: Return to main menu
- TAB: Toggle debug panel visibility
- All normal combat controls work (WASD movement, SPACE fire, SHIFT dash, weapon slots 1-6)

### Data Location
- State class: test_arena.py -- TestArenaState (extends PlayingState)
- Registration: main.py -- states dict, "TEST_ARENA" key
- Menu access: menu_states.py -- MainMenuState K_t handler

---

## Sprite Assignment Editor

Standalone pygame tool for loading sprite sheets, inspecting cells, and assigning sprite cells to enemy/boss classes. Exports assigned sprites as individual PNGs and saves mappings to JSON. The game loads these assignments at startup to replace procedural sprites.

### Access
```
python sprite_tester.py                          # loads pirates.png by default
python sprite_tester.py path/to/sheet.png        # loads specified sheet
```

### Window Layout (1400x800)
```
+----------------------------+------------+--------------------+
|                            |  CELL      | ENEMY CLASSES      |
|   SPRITE SHEET VIEW        |  PREVIEW   | (scrollable list)  |
|   (680x460, grid overlay)  |  (300x220) |                    |
|   Click cells to select    +------------+ [TIER 1]           |
|   Green dots = assigned    | GAME       |  Scout (rush)      |
|                            | PREVIEW    |  Drone (strafe)    |
+----------------------------+ (300x130)  +  ...               |
| Path: [___] Cols/Rows Mode +------------+ [TIER 5]           |
| [Open][Reload][BG][Border] | BUTTONS    | [PIRATES]          |
| [Assign][Unassign][Auto]   | (300x100)  | [BOSSES]           |
| [Save][Load][Clear Lines]  |            |                    |
+----------------------------+------------+--------------------+
| All Cells: [0] [1] [2] [3] [4] [5]                          |
+--------------------------------------------------------------+
```

### Features
- **Sheet View**: Loaded PNG with red grid overlay, blue selection highlight, cell numbers. Green dots mark cells that have assignments.
- **Cell Preview**: Selected cell enlarged with checkerboard transparency, pixel dimensions.
- **Game Preview**: Shows how the selected enemy sprite will look during actual gameplay. Renders at the real game size (`max(20, radius * 2.8)` for enemies, 96x96 for bosses) on a dark space background with a radius hit-circle overlay. Also shows a 2x scaled version for visibility, plus the enemy name, armor type, and assignment status.
- **Enemy Class List**: All 56 enemy types + 5 bosses grouped by tier (TIER 1-5, PIRATES, BOSSES). Shows 24x24 sprite thumbnail for assigned enemies, gray placeholder otherwise. Green text indicates assigned entries.
- **Pink Border Removal**: Toggle [B] key. Removes pink divider pixels (255, 206, 227) from extracted cells. ON by default.
- **Three BG Modes**: [M] cycles RAW / AUTO / GREEN.
- **Draw Mode**: Toggle between Grid mode (standard cols/rows grid) and Draw mode (click on sheet to add horizontal/vertical divider lines, right-click to remove nearest divider). Dividers define custom cell boundaries.
- **Auto Assign**: Automatically maps extracted cells to enemies in tier order. Assign individually with [A], or bulk-assign with Auto Assign button.
- **Assignment Workflow**: Select a cell, select an enemy class, press [A] to assign. Press [S] to save.
- **Save/Export**: [S] saves `sprite_assignments.json` and exports each assigned sprite as an individual PNG to `images/sprites/enemies/` or `images/sprites/bosses/`.
- **Auto-Load**: Existing assignments load automatically on startup from `sprite_assignments.json`.
- **Fully Clickable**: All controls are buttons. Cols/Rows fields are clickable for inline editing. All operations available via both keyboard and mouse.

### Controls

| Key | Action |
|-----|--------|
| O | Open file picker to browse for a sprite sheet |
| Tab | Toggle focus between sheet panel and enemy list |
| A | Assign selected cell to selected enemy class |
| D | Remove assignment for selected enemy class |
| S | Save all assignments to JSON + export PNGs |
| L | Reload assignments from JSON file |
| B | Toggle pink border removal on/off |
| Arrow Keys | Navigate cells (sheet focus) or enemy list (enemy focus) |
| PgUp / PgDn | Scroll enemy list by page |
| R | Reload current sheet |
| M | Cycle BG mode (RAW / AUTO / GREEN) |
| +/- | Adjust bg_tolerance by 5 |
| P | Edit file path (type + ENTER) |
| C / V | Edit column / row count (type + ENTER) |
| Mouse Click | Select cells, enemy list entries. Mouse wheel scrolls enemy list. |
| Q / ESC | Quit |

### Assignment Data Format (`sprite_assignments.json`)
```json
{
    "version": 1,
    "assignments": {
        "scout": {
            "sheet": "images/blueprints/enemies/reds.png",
            "row": 0, "col": 2,
            "cols": 4, "rows": 3,
            "bg_mode": "auto", "bg_tolerance": 40,
            "border_color": true,
            "sprite_file": "images/sprites/enemies/scout.png"
        }
    },
    "boss_assignments": { }
}
```

### Game Integration
- `sprites.py` loads `sprite_assignments.json` during `init_sprites()`.
- For each assigned enemy, loads the exported PNG from `images/sprites/enemies/{key}.png` (fast path) or re-extracts from the source sheet (fallback).
- Assigned sprites replace procedural generation for that enemy type.
- Unassigned enemies still use procedural sprites (no regression).
- Boss assignments work the same way, exporting to `images/sprites/bosses/`.

### Dependencies
- pygame, tkinter (file picker), json
- sprite_sheet.py (load_sprite_sheet, _detect_bg_colors)
- settings.py (ENEMY_TYPES, BOSS_TYPES, PIRATE_VARIANTS for enemy list)

### Data Location
- Script: `sprite_tester.py` (root directory, standalone)
- Config: `sprite_assignments.json` (root directory)
- Exported sprites: `images/sprites/enemies/*.png`, `images/sprites/bosses/*.png`
- Default sheet: `images/blueprints/enemies/pirates.png`

---

## 31. Game Theory Systems

Six interconnected systems that create emergent strategic depth. Game Theory concepts are woven in as mechanics but never explicitly named to the player.

### 31.1 The Gambit (Risk Escalation)
After every 3rd wave clear (wave 3+, `GAMBIT_INTERVAL = 3`), a choice overlay appears:
- **RAISE**: Add +0.5x to current multiplier. Carries forward.
- **BANK**: Lock current multiplier for end-of-run credit bonus. Resets to 1.0x.
- **ALL IN**: Double current multiplier. Die next wave = lose ALL accumulated bonus.
- HUD shows current gambit multiplier (top center). Banked value shown alongside.
- On death: if ALL IN was active, banked resets to 1.0x. Otherwise, banked value applies.
- Constants: `GAMBIT_RAISE_AMOUNT`, `GAMBIT_ALL_IN_MULT`, `GAMBIT_START_MULT`, `GAMBIT_MIN_WAVE`, `GAMBIT_INTERVAL`

### 31.2 Boss Wagers
Before every boss wave, a wager overlay with 4 tiers:
| Tier | Cost | Boss Buff | Win Reward |
|------|------|-----------|------------|
| Pass | 0 | Normal | Normal |
| Bold | 500cr | +25% HP | 1500cr |
| Reckless | 1500cr | +50% HP, +15% speed | 5000cr + material |
| Legendary | 3000cr | +100% HP, +25% speed | 12000cr + material + title |
- Credits deducted immediately (commitment device).
- Legendary titles saved permanently (e.g. "Sentinel Slayer").
- **Wager Reward Scaling**: Rewards scale with wave number to keep late-game wagers meaningful.
  - Formula: `reward * max(1.0, min(1.0 + (wave - 5) * 0.1, 10.0))`
  - +10% per wave above wave 5, capped at 10x multiplier
  - Example (Legendary 12,000cr base): Wave 5: 12,000 | Wave 25: 36,000 | Wave 50: 66,000 | Wave 75: 96,000
  - Scaled payout shown in wager selection overlay
- Constants: `BOSS_WAGERS` dict, `WAGER_WAVE_SCALE_RATE`, `WAGER_WAVE_SCALE_CAP`, `WAGER_WAVE_SCALE_BASE`

### 31.3 Black Market
Explore event with mystery crates:
| Crate | Cost | Info Given | Distribution |
|-------|------|-----------|-------------|
| Rusty | 100cr | Category icon | 70% okay, 25% good, 5% great |
| Sealed | 300cr | Rarity glow | 50% good, 35% great, 15% jackpot |
| Void | 600cr | Nothing | 30% okay, 30% great, 25% jackpot, 15% trap |
| Insider | 400cr | Guaranteed | 100% great (unlocks after 5 purchases) |
- Trap: spawns 3 elite enemies. Jackpot: 500-800cr + 3 materials.
- Pirate reputation discount: -15% at rep -3.
- Constants: `BLACK_MARKET` dict

### 31.3b Field Requisition
Explore event offering temporary single-wave buffs for credits. Available from wave 2 (was wave 5). Guaranteed to appear on wave 4 (pre-boss prep) if not seen yet.

| Item | Effect | Base Cost | Wave Scaling | Duration |
|------|--------|-----------|-------------|----------|
| DAMAGE AMPLIFIER | +50% weapon damage | 400cr | +35cr/wave | 1 wave |
| EMERGENCY SHIELD | Absorb 2 hits | 500cr | +40cr/wave | 1 wave |
| AMMO RESUPPLY | Refill all weapon ammo | 300cr | +25cr/wave | Instant |
| THRUSTER OVERCLOCK | +30% ship speed | 300cr | +25cr/wave | 1 wave |
| TARGETING MATRIX | +25% crit chance | 450cr | +35cr/wave | 1 wave |

- Cost formula: `base_cost + wave * wave_cost_scale`
- All buffs reset at wave start (except AMMO RESUPPLY which is instant)
- Each item can only be purchased once per encounter
- Explore timer freezes while shopping
- Spawns as explore event with weight 22 (was 10)
- Guaranteed on wave 4 if not seen, so players can prep for first boss
- Keyboard: UP/DOWN to browse, ENTER to buy, ESC to close
- Constants: `FIELD_REQUISITION` dict

### 31.4 Nemesis System
Adaptive elite spawning every 8 waves (from wave 12):
- Tracks player's damage type distribution across the run.
- Nemesis is immune to most-used type, resistant to 2nd, weak to least-used.
- Tier 1 (wave 12-20): adapts to top 1 type. Tier 2 (21-30): top 2. Tier 3 (31+): full + 2x HP.
- Rewards: 2x credits + guaranteed material.
- HUD pie chart shows damage distribution when Nemesis present.
- Constants: `NEMESIS_CONFIG` dict

**Nemesis Visual Design (Capital Warship):**
- Pre-cached 160px sprite generated once at first spawn (`NemesisEnemy._generate_sprite()`)
- Hexagonal weapons platform design (6 armor segments, 6 weapon turrets, 6 engine points)
- 6 gun barrels extending outward from hex vertices with glowing tips
- Central reactor housing ring (core color drawn per-frame matching dominant resistance type)
- Detail vents between weapon points, radial panel seam lines
- Engine glow points at armor segment midpoints
- Slow rotation via `bob_timer * 15` degrees, quantized to 5-degree steps for cached rotation
- Pulsing glow ring effect on outer edge (SRCALPHA surface, quantized to 4px)
- Hit flash uses white BLEND_RGB_ADD on rotated sprite copy
- "NEMESIS" label and HP bar rendered on top

### 31.5 Reputation Duality
Persistent rep meter (-10 to +10):
- **Earning rep**: Protect cargo (+1), save civilians (+1), cooperate with mercs (+1).
- **Losing rep**: Destroy cargo (-2), betray mercs (-2), plunder (-1).
- **Hero path** (positive): allies at boss waves, shop discount, emergency backup, GUARDIAN title.
- **Pirate path** (negative): plunder bonus, Black Market discount, bounty hunters, hijack chance, OUTLAW title.
- NPC spawns: cargo ships and civilian pods every 5-8 waves.
- Bounty Hunters spawn for pirate-path players (rep -5 or worse).
- Constants: `REPUTATION_CONFIG` dict
- Save fields: `reputation`, `merc_reputation`

### 31.6 Mercenary Encounters
Prisoner's Dilemma during explore (every 4-6 waves from wave 6):
- **ALLY**: Cooperate. Merc cooperates = ally next wave. Merc defects = steals pickups.
- **AMBUSH**: Defect. If merc trusts you = instant loot. If not = hostile fight.
- **IGNORE**: Nothing happens.
- Merc decision based on `merc_reputation` (persists across runs):
  - Rep 5+: always cooperates. Rep 1-4: 70%. Rep 0: 50%. Rep -3: always defects. Rep -6: brings backup.
- Constants: `MERC_ENCOUNTER` dict

### 31.7 HUD Elements
- **Gambit badge** (top center, below wave counter): Shows current multiplier. Gold if raised, red if ALL IN, dim if default. Banked value shown adjacent.
- **Boss Wager badge** (top center, stacked below gambit): Shows active wager tier and color during boss fights.
- **Reputation badge** (left side, below perk badges): HERO (teal) or PIRATE (red) with value. Titles GUARDIAN/OUTLAW at extremes.
- **Merc status badge** (left side, below reputation): "MERC ALLIED" (teal) or "MERC STEALING" (red) during active merc cooperation/betrayal.
- **Damage type pie chart** (right side, below curse badge): 4-segment chart showing KINETIC/ENERGY/EXPLOSIVE/ELEMENTAL distribution. Only visible when Nemesis enemies are present.
- Entity labels: NEMESIS, BOUNTY HUNTER, MERC ALLY/HOSTILE MERC/MERCENARY rendered at FONT_TINY (15px) for combat readability.

### 31.8 Color Constants (settings.py)
All Game Theory colors are defined as named semantic constants:
`CLR_GAMBIT_GOLD`, `CLR_GAMBIT_BANK`, `CLR_GAMBIT_ALLIN`, `CLR_WAGER_TITLE`, `CLR_BM_PURPLE`, `CLR_HERO`, `CLR_PIRATE`, `CLR_MERC_ALLY`, `CLR_MERC_HOSTILE`, `CLR_MERC_NEUTRAL`, `CLR_DMG_KINETIC`, `CLR_DMG_ENERGY`, `CLR_DMG_EXPLOSIVE`, `CLR_DMG_ELEMENTAL`, `CLR_KEY_HINT`, `CLR_GT_CARD_BG`, `CLR_GT_CARD_DIM`, `CLR_GT_BADGE_BG`.

### Save Data Fields
- `merc_reputation`: Mercenary trust level (int, persists across runs)
- `reputation`: Hero/Pirate alignment (-10 to +10, persists across runs)
- `black_market_purchases`: Total purchases for trust unlock (int)
- `wager_titles`: List of boss wager legendary titles earned
- `gambit_lifetime_banked`: Total multiplier banked across all runs (float)

---

## Enemy Seeking Missiles

Homing projectiles fired by heavy tier 3-5 enemies. Forces strategic targeting — players must prioritize missile-launching enemies first rather than circling and killing everything.

### Missile Mechanics

- Missiles are enemy bullets with a `"homing"` key (lerp factor toward player direction each frame)
- **Homing rate:** `MISSILE_HOMING_RATE` (0.08) — dodgeable with perpendicular movement but dangerous if ignored
- **Speed:** `MISSILE_SPEED` (4.0) — slightly faster than most enemy bullets
- **Lifetime:** `MISSILE_LIFE` (180 frames = 3 seconds) — limited range prevents infinite tracking
- **Can be shot down:** Player bullets collide with missiles (`"_missile": True` flag). Destroying a missile shows "MISSILE DOWN!" floating text + small explosion particles
- **Visual:** Triangle polygon pointing in travel direction + smoke trail line behind, using `MISSILE_COLOR` (255, 80, 40) and `MISSILE_TRAIL_COLOR` (180, 60, 30)

### Missile-Launching Enemies

Each missile-launching enemy has independent missile timers that fire alongside their normal weapons:

| Enemy | Tier | Missiles Per Salvo | Cooldown (frames) | Speed | Why This Enemy |
|-------|------|-------------------|-------------------|-------|----------------|
| nexus | 4 | 1 | 150 | 3.5 | Support ship, missiles alongside shield buffing |
| demolisher | 4 | 1 | 180 | 3.0 | Fires missiles while closing for detonation |
| annihilator | 5 | 2 | 120 | 4.0 | Heavy assault, missiles + spread fire |
| dreadnought | 5 | 3 | 100 | 3.5 | Mini-boss, devastating missile salvos |
| harbinger | 5 | 2 | 140 | 3.5 | Support tank, missiles + ally buffing |

- Multi-missile salvos use spread angles (evenly distributed around center)
- Missile configuration stored in `ENEMY_MISSILE_TYPES` dict (settings.py)
- Enemy state: `_missile_timer` (increments each frame), `_missile_cfg` (config from ENEMY_MISSILE_TYPES or None)

### Implementation

- **settings.py:** `MISSILE_*` constants and `ENEMY_MISSILE_TYPES` dict
- **enemies.py:** `_missile_timer` and `_missile_cfg` initialized in `__init__`. Missile firing block in `update()` after behavior-specific shooting
- **playing_state.py:** Homing logic lerps `eb["dir"]` toward player each frame. Shoot-down collision between player bullets and `_missile` enemy bullets. Triangle + trail rendering in enemy bullet draw loop

---

## Enemy Laser Beams

Charged beam attacks with visible telegraph. Forces movement — standing still gets the player hit. The charge telegraph lets skilled players dodge by moving perpendicular to the beam direction.

### Laser Mechanics

- **NOT a bullet** — laser state lives on the Enemy instance as charge/fire state machine
- **Charge phase** (`LASER_CHARGE_FRAMES` = 60 frames): Pulsing red telegraph line from enemy toward player. The line tracks the player during charge, growing in intensity with progress dots along its length
- **Fire phase** (`LASER_FIRE_FRAMES` = 6 frames): Instant beam that deals damage. Direction **locks** at the moment of firing (rewarding movement to dodge)
- **Damage:** 1 HP on first hit frame only (respects i-frames and evasion mechanics via `damage_player()`)
- **Cooldown:** 150-200 frames depending on enemy type, ensuring periodic threat without spam
- **Hit detection:** Line-to-circle intersection between beam endpoint and player position

### Laser Visual Rendering

- **Charge phase:** Thin pulsing `LASER_TELEGRAPH_COLOR` (255, 80, 80) line from enemy to player. Pulse uses `sin(ticks)` for alpha oscillation. Progress dots along the line show charge advancement
- **Fire phase:** 3-layer beam matching the player laser beam style:
  1. Dim outer glow (beam color at reduced alpha, `LASER_BEAM_WIDTH` * 3)
  2. Color core (enemy-specific color, `LASER_BEAM_WIDTH`)
  3. White center highlight (1px width)

### Laser-Equipped Enemies

| Enemy | Tier | Behavior | Cooldown | Range | Beam Color | Why This Enemy |
|-------|------|----------|----------|-------|------------|----------------|
| sniper | 2 | snipe | 200 | 450 | Green (100, 255, 80) | Precision sniper, laser fits perfectly |
| artillery | 3 | snipe | 150 | 500 | Amber (255, 180, 80) | Heavy fire support |
| stalker | 4 | snipe | 180 | 420 | Dark red (140, 60, 60) | Cloaked sniper |
| judicator | 5 | snipe | 160 | 480 | Gold (255, 200, 80) | Ultimate sniper |

- Laser configuration stored in `ENEMY_LASER_TYPES` dict (settings.py)
- All laser enemies use the snipe behavior — lasers complement their long-range playstyle

### Implementation

- **settings.py:** `LASER_*` constants and `ENEMY_LASER_TYPES` dict
- **enemies.py:** Laser state fields (`_laser_cfg`, `_laser_cooldown`, `_laser_charge`, `_laser_firing`, `_laser_target`, `_laser_target_preview`, `_laser_active`) initialized in `__init__`. Charge/fire state machine in `update()` for snipe-behavior enemies with laser config
- **playing_state.py:** Laser damage check (line-to-circle intersection with player) runs after enemy updates. Laser rendering (charge telegraph + active beam) draws after enemy bullets

---

## Enemy Weapon Descriptions

Every enemy type in `ENEMY_TYPES` (settings.py) now includes a `"weapon_desc"` field describing the enemy's primary weapon and tactical role. This helps players understand what each ship does at a glance.

### Display

- Weapon descriptions are available wherever `ENEMY_TYPES[type]` data is shown (Combat Codex, enemy detail panels)
- Each description is 1 sentence covering the weapon type and its combat role

### Description Categories

| Weapon Pattern | Example Description | Enemy Types |
|---------------|--------------------|----|
| Ramming / collision | "Ramming attack. Collision damage on contact." | scout, seeker, berserker_e, ravager, blitz |
| Light blaster | "Light blaster. Single shots during strafing runs." | drone, striker, interceptor |
| Spread shots | "Triple cannon. Fires 3-way spread shots." | juggernaut, goliath, brute |
| Heavy spread | "Quad spread. Fires 4-way heavy shots." | colossus, dreadnought |
| Sniper shots | "Sniper rifle. Precise long-range shots." | sniper, marksman |
| Precision laser | "Precision laser. Charged beam attack at extreme range." | sniper (with laser), stalker, judicator |
| Seeking missiles | "Missile pod. Fires seeking missiles that track the player." | nexus, demolisher |
| Missile barrage | "Missile barrage. Fires salvos of 3 seeking missiles plus quad spread." | dreadnought |
| Orbit fire | "Plasma turret. Fires while orbiting at fixed range." | guardian, sentinel_e, warden |
| Teleport attack | "Phase bolts. Fires after teleporting to new position." | warper, shifter, phantom |
| Swarm melee | "Swarmer claws. Collision damage in coordinated packs." | swarmling, locust, scarab |
| Suicide bomber | "None. Explodes on death dealing area damage." | bomber, demolisher |
| Support | "Shield emitter. Buffs nearby allies with shields." | nexus, harbinger |
| Spawn | "Spawner. Releases smaller enemies from carrier bays." | hive_queen, hive_carrier, infestor |

### Data Location

- **settings.py:** `"weapon_desc"` field in each entry of the `ENEMY_TYPES` dict (all 52 types)
- Descriptions are static text, not computed — they describe the enemy's designed role regardless of wave modifiers or escalation behaviors

## Popup Frequency Management

To prevent popup fatigue, overlay frequency is tuned and capped:

| Popup | Interval | First Wave | Notes |
|-------|----------|------------|-------|
| Gambit | Every 3 waves | Wave 3 | `GAMBIT_INTERVAL = 3` |
| Dimensional Rift | Every 5 waves | Wave 3 | `RIFT_INTERVAL = 5`, skips boss waves |
| Run Perk | Every 3 waves | Wave 3 | Only even waves, requires 3+ available perks |
| Wave Curse | Every 4 waves | Wave 8 | Skips boss waves |
| Boss Wager | Every boss wave | Wave 5 | Always shows on boss waves |
| Pirate | Guaranteed every 10 waves | Wave 6 | 18% random chance, `guaranteed_interval = 10` |
| Merc Encounter | Every 6-8 waves | Wave 6 | `spawn_interval_min = 6`, `spawn_interval_max = 8` |

**Hard cap:** Maximum 2 popups per wave transition (`_popups_this_wave` counter). Priority order: Wager > Gambit > Rift > Perk > Curse > Merc.

## Enemy AI System

Enemy intelligence is built from 4 practical systems: Adaptive difficulty (ML), lead targeting (math), coordinated volleys (scripted), and adaptive spawn composition (rule-based). NEAT and PPO were removed — they added complexity without proportional gameplay impact.

---

### Architecture Overview

```
PlayingState (per frame)
  |
  +-- ai_system.update(player_pos)           <-- feeds player data to tracker
  |     +-- Adaptive: samples performance, updates MLP weights
  |
  +-- _attack_coordinator.update(count)      <-- ticks volley timer
  |
  +-- for each enemy:
  |     enemy.update(..., player_vel, coordinator)
  |       |
  |       +-- Lead targeting: lead_aim(enemy_pos, player_pos, player_vel, bullet_speed, lead_factor)
  |       |     +-- Predicts player position based on velocity and time-to-hit
  |       |     +-- lead_factor scales by tier: T1=0, T2=0.3, T3=0.6, T4=0.8, T5=1.0
  |       |
  |       +-- Volley check: coordinator.is_volley triggers early firing
  |       |     +-- Enemies fire when timer >= fire_rate * 0.7 during volley window
  |       |
  |       +-- Director aim scaling from Adaptive learner
  |
  +-- Adaptive spawn: counter-weight overlay on enemy type selection
        +-- Boosts enemies resistant to player's dominant weapon type
```

---

---

### 1. Adaptive Difficulty (AdaptiveLearner)

**Goal:** Automatically tune game difficulty parameters to keep the player in a "flow state."

**Architecture:** 2-layer MLP (8 inputs -> 12 hidden tanh -> 4 sigmoid outputs) trained online using numerical gradient descent. Pure numpy implementation. Code in `enemy_ai.py`.

**Output multipliers:**

| Output | Range | Applied to |
|--------|-------|-----------|
| spawn_mult | 0.7 - 1.5 | Enemy spawn interval timer |
| hp_mult | 0.8 - 1.3 | Enemy HP at spawn |
| aim_scale | 0.5 - 1.5 | Director aim effectiveness (scales lead targeting accuracy) |
| pickup_mult | 0.6 - 1.4 | Pickup drop rate |

**Mood system:** MERCIFUL / LENIENT / BALANCED / AGGRESSIVE / RUTHLESS (derived from multiplier pressure).

**Persistence:** Saves MLP weights to `save_data["ai_learned_data"]` at wave boundaries and game end.

---

### 2. Lead Targeting (enemies.py)

**Goal:** Higher-tier enemies predict where the player will be and aim ahead.

**Formula (`lead_aim` function):**
```
time_to_hit = distance / bullet_speed
predicted_pos = player_pos + player_vel * time_to_hit * lead_factor
aim_dir = normalize(predicted_pos - enemy_pos)
```

**Lead factor by tier:**

| Tier | Lead Factor | Effect |
|------|------------|--------|
| 1 | 0.0 | Aim directly at player (no prediction) |
| 2 | 0.3 | Slight leading |
| 3 | 0.6 | Moderate leading |
| 4 | 0.8 | Strong leading |
| 5 | 1.0 | Perfect prediction |

**Boss lead factor:** 0.5 (moderate, since bosses already have spread patterns).

Applied to all shooting behaviors: strafe, snipe, orbit, teleport, tank, missiles.

---

### 3. Coordinated Attacks (AttackCoordinator)

**Goal:** Nearby enemies synchronize shots into volleys, creating harder-to-dodge attack patterns.

**Mechanism (`AttackCoordinator` class in enemies.py):**
- Ticks a timer every frame
- Every `VOLLEY_INTERVAL` (90 frames / 1.5 sec), opens a `VOLLEY_WINDOW` (15 frames)
- Only activates when `VOLLEY_MIN_ENEMIES` (3) shooting enemies are alive
- During volley window, enemies whose shoot timer >= `fire_rate * VOLLEY_READY_THRESHOLD` (0.7) fire early
- Applies to strafe, snipe, orbit, and tank behaviors

**Effect:** Instead of enemies firing at random intervals, they occasionally fire together in synchronized bursts. This forces the player to dodge coordinated patterns rather than individual shots.

---

### 4. Adaptive Spawn Composition (playing_state.py)

**Goal:** Game analyzes the player's weapon loadout and spawns enemies that counter the dominant damage type.

**Loadout analysis (at game start):**
1. Count weapon damage types in `gameplay_loadout`
2. Identify `dominant_type` (most weapons of same type)
3. Look up `COUNTER_ARMOR_MAP` for the armor type that resists it

**Counter mapping:**

| Player Dominant | Counter Armor | Resistance |
|----------------|---------------|------------|
| KINETIC | SHIELDED | 0.25x damage |
| ENERGY | ARMORED | 0.25x damage |
| EXPLOSIVE | SHIELDED | 0.25x damage |
| ELEMENTAL | SWARM | 0.5x damage |

**Scaling with wave progression:**

| Wave Range | Weight Multiplier |
|-----------|------------------|
| 1-5 | 1.0x (no adaptation) |
| 6-14 | 1.5x boost to counter enemies |
| 15-24 | 2.0x boost |
| 25+ | 3.0x boost |

The multiplier is applied as a weight boost when selecting enemy types for spawning, making resistant enemies more likely but not guaranteed.

---

### AI Director (Backward-Compatible Wrapper)

The `AIDirector` class delegates to `AdaptiveLearner`. Provides multipliers for spawn rate, HP, aim, and pickups.

**Boss-fight awareness:** When `boss_active = True`, reduces aim multiplier by 0.5.

**AI Toggle:** Press [A] during gameplay to disable/enable the AI system.

---

### Constants (settings.py)

| Constant | Value | Purpose |
|----------|-------|---------|
| LEAD_FACTOR_BY_TIER | {1: 0.0, 2: 0.3, 3: 0.6, 4: 0.8, 5: 1.0} | Lead targeting accuracy per enemy tier |
| BOSS_LEAD_FACTOR | 0.5 | Boss lead targeting accuracy |
| VOLLEY_INTERVAL | 90 | Frames between coordinated volleys |
| VOLLEY_WINDOW | 15 | Frames during which volley is active |
| VOLLEY_MIN_ENEMIES | 3 | Minimum shooting enemies to trigger volley |
| VOLLEY_READY_THRESHOLD | 0.7 | Early fire threshold during volley |
| COUNTER_ARMOR_MAP | {KINETIC: SHIELDED, ENERGY: ARMORED, ...} | Loadout counter mapping |
| COUNTER_WEIGHT_SCALE | [(5, 1.0), (14, 1.5), (24, 2.0), (999, 3.0)] | Spawn counter scaling |
| AI_ADAPT_* | various | Adaptive learner parameters (unchanged) |

---

### Integration Points

- **enemy_ai.py:** AdaptiveLearner, PlayerTracker, EnemyAISystem (Adaptive only), AIDirector
- **enemies.py:** `lead_aim()` function, `AttackCoordinator` class, `Enemy.update()` uses lead targeting + volley system, `Boss.update()` uses lead targeting
- **playing_state.py:** Creates `AttackCoordinator` in `enter()`, analyzes loadout for counter-spawning, passes `player_vel` and `coordinator` to enemy updates, applies counter-weights to spawn selection
- **settings.py:** Lead targeting, volley, and spawn counter constants
- **Dependencies:** `numpy` (for Adaptive MLP)

---

### Performance Budget

| Operation | Frequency | Budget |
|-----------|-----------|--------|
| PlayerTracker.update | Every frame | < 0.1ms |
| AdaptiveLearner.record | Every 60 frames | < 0.1ms |
| AdaptiveLearner.update | Every 300 frames | < 5ms |
| NEAT.get_tactical_params | Per enemy per frame | < 0.3ms |
| NEAT.end_wave (evolve) | Per wave end | < 50ms |
| PPO.select_action | Per enemy shot | < 0.3ms |
| PPO.update (128 steps) | Every ~10 sec | < 15ms |

---

### Design Notes

**Why 3 layers instead of 1:** Each layer operates at a different abstraction level and timescale. AdaptiveLearner adjusts difficulty every 5 seconds. NEAT evolves squad tactics every wave (30-60 seconds). PPO learns aim per-shot. A single algorithm can't efficiently span all three timescales.

**Why NEAT for tactics:** Neuroevolution discovers novel network topologies without gradient computation. This means enemy squads can develop genuinely different strategies (aggressive rushers vs cautious flankers) through evolution rather than parameter tuning.

**Why PPO for aim:** PPO is the state-of-the-art on-policy algorithm for discrete action spaces. Its clipped surrogate objective prevents catastrophic policy updates, and GAE provides low-variance advantage estimates. This is a massive upgrade from the old single-layer REINFORCE.

**Why bosses are excluded:** Boss fights are hand-designed set-piece encounters. AI aim adjustment would undermine the designed difficulty curve.

**Why numerical gradient for AdaptiveLearner:** The flow reward depends on aggregate player performance over 300 frames. Analytical gradients through the gameplay loop are not possible, so finite differences provide a simple, effective alternative. Perturbing only 20 random weights per step keeps it fast.

**AI Toggle:** Press [A] during gameplay to disable/enable the entire AI system. When disabled: all layers stop, multipliers revert to 1.0, HUD panels hidden. Toggling back on resumes from previous state.

## Super Hull System

### Overview

Super Hulls are premium chassis upgrades for 5 specific ships: Titan, Juggernaut, Drone Commander, Harbinger, and Wraith. Each transforms into an S-tier variant with a unique superpower activated via [Q] key.

Unlike standard chassis that unlock by defeating bosses, Super Hulls require deep multi-step investment:
1. Research a 4-item chain (T1 -> T2 -> T3 -> T4 Protocols)
2. Complete the chassis Mastery (T5 research item)
3. Meet a gameplay achievement (wave goal, kill count, etc.)
4. Forge the Super Hull Core (consumes celestial materials)

### The 5 Super Hulls

| Base Chassis | Super Hull Title | Superpower | Cooldown | Duration |
|---|---|---|---|---|
| Titan | SIEGE TITAN | Gravity Well Generator | 45s | 6s |
| Juggernaut | WAR JUGGERNAUT | Kinetic Overdrive | 50s | 8s |
| Drone Commander | SWARM ADMIRAL | Drone Singularity | 30s | 30s (regen) |
| Harbinger | INFERNAL HARBINGER | Solar Flare Nova | 60s | 10s |
| Wraith | VOID WRAITH | Dimensional Rift | 40s | 5s |

### Superpower Details

**SIEGE TITAN - Gravity Well Generator [Q]**
- Deploy a stationary gravity well at player position
- Pulls enemies, bullets, and pickups into a kill zone for 6 seconds
- Enemies inside take 1 dps
- 120px pull radius, bosses pulled at 30% strength
- Visual: Pulsing concentric circles at well position

**WAR JUGGERNAUT - Kinetic Overdrive [Q]**
- Speed doubles for 8 seconds
- Destructive shockwaves pulse every 6 frames in 60px radius
- Shockwaves deal 3 damage to all entities in range
- Visual: Expanding ring around player, trail particles

**SWARM ADMIRAL - Drone Singularity [Q]**
- Sacrifices ALL current drones in synchronized explosion
- Each drone detonates for 15 damage in 80px radius
- Enters 30s drone regeneration phase with +50% personal fire rate
- Visual: Explosion effects at each drone position

**INFERNAL HARBINGER - Solar Flare Nova [Q]**
- Ignites ALL enemies on screen for 10 seconds
- Base ignite: 2 dps. Already-burning enemies: 4 dps
- Fire spreads to nearby enemies within 50px on contact
- Visual: Burning circle indicator on each ignited enemy

**VOID WRAITH - Dimensional Rift [Q]**
- Shadow clone appears at mirrored position (opposite side of screen)
- Clone fires your second equipped weapon (auto-targeting nearest enemy)
- Both player and clone deal full damage simultaneously
- Clone cannot take damage. Duration: 5 seconds
- Visual: Clone marker, connecting line between player and clone

### Research Chains

Each Super Hull requires researching a 4-item deep chain plus the chassis Mastery:

**SIEGE TITAN (DEFENSE tag):**
1. Hull Reinforcement Fundamentals (200 scrap, 2 cores) -> +5% hull integrity
2. Gravitonic Field Theory (500 scrap, 4 cores) -> +3% damage reduction
3. Mass Singularity Engine (1200 scrap, 6 cores, 3 Neutronium) -> Pickup pull +30%
4. Titan Protocols (3000 scrap, 8 cores, 5 Neutronium, 3 Cryo Core) -> Requires Titan Mastery

**WAR JUGGERNAUT (COMBAT tag):**
1. Impact Dynamics (200 scrap, 2 cores) -> +10% collision damage
2. Kinetic Amplification Matrix (500 scrap, 4 cores) -> Ram damage +15%
3. Shockwave Resonator (1200 scrap, 6 cores, 3 Solar Ember) -> Ram kills create shockwave
4. Juggernaut Protocols (3000 scrap, 8 cores, 4 Solar Ember, 4 Cryo Core) -> Requires Juggernaut Mastery

**SWARM ADMIRAL (DRONE tag):**
1. Drone Firmware Alpha (200 scrap, 2 cores) -> Drone fire rate +10%
2. Neural Swarm Link (500 scrap, 4 cores) -> Drones share target priority
3. Hive Detonation Protocol (1200 scrap, 6 cores, 3 Plasma Shard) -> Drones explode on death (5 dmg)
4. Swarm Protocols (3000 scrap, 8 cores, 4 Plasma Shard, 3 Void Dust) -> Requires Commander Mastery

**INFERNAL HARBINGER (COMBAT tag):**
1. Thermal Containment Basics (200 scrap, 2 cores) -> Burn aura damage +10%
2. Plasma Ignition System (500 scrap, 4 cores) -> Burn duration +20%
3. Inferno Catalyst (1200 scrap, 6 cores, 3 Solar Ember) -> Burn spreads to nearby enemies
4. Harbinger Protocols (3000 scrap, 8 cores, 5 Solar Ember, 3 Plasma Shard) -> Requires Harbinger Mastery

**VOID WRAITH (MOBILITY tag):**
1. Phase Frequency Analysis (200 scrap, 2 cores) -> Phase Shift duration +0.5s
2. Dimensional Echo Theory (500 scrap, 4 cores) -> Dash leaves damaging afterimage (2 dmg)
3. Void Projection Engine (1200 scrap, 6 cores, 4 Void Dust) -> Phase Shift fires burst on exit
4. Wraith Protocols (3000 scrap, 8 cores, 6 Void Dust, 2 Cryo Core) -> Requires Wraith Mastery

### Forge Costs

After completing all research + mastery + achievement, forge the Core in the Garage:

| Super Hull | Forge Materials | Achievement |
|---|---|---|
| Siege Titan | 8 Neutronium, 5 Cryo Core | Reach Wave 25 |
| War Juggernaut | 6 Cryo Core, 6 Solar Ember | Ram-kill 50 enemies |
| Swarm Admiral | 6 Plasma Shard, 4 Void Dust | Wave 20 with Drone Commander |
| Infernal Harbinger | 8 Solar Ember, 4 Plasma Shard | 100 burn kills |
| Void Wraith | 10 Void Dust, 3 Cryo Core | Wave 20 with Wraith |

### Total Investment Per Super Hull

| Step | Scrap | Cores | Materials |
|---|---|---|---|
| T1 | 200 | 2 | -- |
| T2 | 500 | 4 | -- |
| T3 | 1,200 | 6 | 3-4 mats |
| T4 Protocols | 3,000 | 8 | 4-6 mats |
| Forge Core | -- | -- | 6-10 mats |
| **TOTAL** | **4,900** | **20** | **~20 mats** |

### Garage UI

- Super hull chassis show a gold "SUPER HULL" badge in the list (forged), "FORGE READY" (researched but not forged), or "SUPER" (locked)
- Detail panel shows: super hull title, superpower name and description, research chain progress checklist, mastery requirement, achievement progress, and forge cost
- [F] key forges the Super Hull when all requirements are met (consumes materials)

### HUD

- Superpower bar appears below Threat bar on the left HUD panel
- Shows "READY" (green) when available, cooldown timer when recharging, "ACTIVE" when in use
- Duration/cooldown tracked per-frame as `_sp_active_timer` and `_sp_cooldown`

### Save Data

- `super_hull_forged`: list of chassis names that have been forged
- `ram_kills`: total ram kills (Juggernaut achievement)
- `burn_kills`: total burn kills (Harbinger achievement)
- `chassis_best_wave_<name>`: per-chassis best wave reached

### Data Location

- `settings.py`: SUPER_HULLS dict, SUPER_HULL_RESEARCH dict, SUPER_HULL_CHASSIS list, color constants
- `research_lab.py`: 20 research items (4 per hull chain)
- `research_effects.py`: Effect mappings for all 20 items
- `menu_states.py`: GarageState super hull UI, forge handling
- `playing_state.py`: Superpower activation, update, HUD, visual rendering

---

## Guided Laser Array

### Overview

A workshop-craftable combat device available to ALL ships. Fires auto-targeting guided laser beams at the nearest enemy.

### Research Prerequisite (ENERGY tag)

1. Beam Focus Optics (180 scrap, 2 cores) -> +5% energy weapon accuracy
2. Target Lock Algorithms (400 scrap, 3 cores) -> +8% damage to tracked targets
3. Guided Beam Prototype (900 scrap, 5 cores, 2 Plasma Shard) -> Unlocks recipe in Workshop

### Workshop Recipe

- Materials: 5 Plasma Shard, 4 Void Dust, 2 Solar Ember
- Type: device_combat
- Requires: "Guided Beam Prototype" researched

### Mechanics

- Fires every 30 frames (0.5 seconds)
- Auto-targets nearest enemy within 300px range
- Deals 1.5 damage per hit (2.25 with Reinforced perk)
- Does NOT consume ammo
- Visual: Curved cyan/blue beam from player to target using 2-segment bezier approximation
- Stacks with normal weapon fire as bonus damage source

### Data Location

- `settings.py`: WORKSHOP_RECIPES entry with `prereq_research` field
- `research_lab.py`: 3 research items in ENERGY tag
- `research_effects.py`: Effect mappings for 3 items
- `playing_state.py`: `_guided_laser_timer`, targeting logic, beam rendering
