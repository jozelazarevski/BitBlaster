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
9. [Combat Mechanics](#combat-mechanics)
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
28. [Pirate Marauder Encounters](#pirate-marauder-encounters)
29. [Test Arena](#test-arena)
30. [Sprite Assignment Editor](#sprite-assignment-editor)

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

### Player Damage (damage_player())

Damage pipeline for hits against the player:
1. **Hardlight Plate**: If active, absorb hit completely (resets per wave)
2. **Shield Timer**: If shield active, absorb 60 frames of shield
3. **Damage Reduction**: `research_reduction + equipment_reduction` -> random chance to negate hit
4. **Take 1 HP damage**: `current_health -= 1`, screen_shake (0 if stun_immune), combo reset
5. **Post-damage triggers**: Reactive Armor reflect, Cryo Barrier freeze
6. **Supply auto-triggers**: Emergency Flare (HP<=2), Cryo Grenade (HP<=1)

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

HP multipliers (rebalanced): Sentinel 1.5, Ironclad 3.0, Wraith Queen 4.5, Hive Mind 6.0, Overlord 8.0. Later bosses scale up to Primordial 14.0.

Bosses cycle after wave 25. wave_scale caps at 4.0 (was 8.0), cycle_mult caps at 1.5 (was 2.0).

### Phase Recovery Windows
When a boss transitions to a new phase (60%, 30%, 15% HP), it pauses attacks for 2 seconds (120 frames). A white pulsing ring visual indicates the recovery window.

### Boss HP Bar Weakness Hint
The boss HP bar now shows which damage type deals the most damage: e.g. "Weak to: ENERGY (2.0x)". Color-coded by damage type.

### Mini-Boss Captains (A6)
Two waves before each boss wave, an elite "captain" enemy spawns with the same armor type as the upcoming boss. This teaches the player which damage type to equip.

---

## Chassis & Copilots

### Chassis (17 types)

Each chassis has unique stats (speed, HP modifier), a unique built-in weapon, slot configuration (weapons/mods/devices/copilots), a passive ability, and an ultimate ability. Each chassis description explains its playstyle and the "when" field tells the player why to pick it.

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

### Copilots (5: Vex, Mira, Jax, Kael, None)

Companion AI with unique abilities. Selected in the Copilot screen. Up to 2 copilots depending on chassis slot config.

#### Boss Unlock Gates
Copilots are locked behind boss defeats. Must defeat the required boss before purchasing/recruiting.

| Copilot | Unlock Boss | Cost |
|---------|-------------|------|
| None | - | Free |
| Vex | Sentinel (Wave 5) | 2000cr |
| Mira | Sentinel (Wave 5) | 2000cr |
| Jax | Ironclad (Wave 10) | 2500cr |
| Kael | Wraith Queen (Wave 15) | 3000cr |

Locked copilots show "LOCKED" badge in the list and "Defeat [boss] to unlock" in the detail panel. Gate checks reference `save_data["bosses_defeated"]`.

---

## Wave & Objective System

### Wave Types

Standard, elite_surge, swarm, reinforced, dense, armored_up, bounty, hazard

### Wave Modifiers

Applied randomly to non-boss, non-hazard waves for variety.

### Objectives

Per-wave optional goals with credit + scrap rewards. Streak bonuses (+50cr per consecutive completion). PERFECT WAVE (no damage + objective) = 3x reward.

### Explore Events

Between combat waves: asteroid_field, supply_drop, data_cache, scrap_storm, etc.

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

---

## Combat Feel & QoL

### Weapon Recoil
Heavy weapons kick the ship backward on fire. Defined in `WEAPON_RECOIL` dict (settings.py).
- Applies velocity kick: `player_vel -= fire_direction * recoil_strength`
- Visual offset: ship sprite shifts backward 2-4px, decays at 0.6x per frame
- Weapons with recoil: Heavy Cannon (1.2), Siege Mortar (1.8), Railgun (1.5), Missile Pod (0.8), Nuke (2.0), Flak Cannon (0.6), Gravity Bomb (1.0), Hellfire Lance (1.0), Siege Breaker (1.4), Ion Cannon (1.2)

### Engine Flame Animation

All ships (player and enemies) have per-frame animated engine exhaust flames:

**Flame Structure (4 layers, back to front):**
1. **Tip** (ENGINE_FLAME_TIP): Dark red, longest reach (120% of flame_len), narrowest, wobbles laterally
2. **Outer** (ENGINE_FLAME_OUTER): Orange, 85% length, medium width
3. **Mid** (ENGINE_FLAME_MID): Yellow, 55% length, wider
4. **Core** (ENGINE_FLAME_CORE): White-hot, 30% length, bright nozzle dot

**Animation:**
- Flame length scales with ship velocity (idle=20% thrust, full speed=100%)
- Per-engine flicker uses `sin(ticks * 0.012 + engine_index * offset)` for independent wobble
- Lateral wobble on the tip layer creates a realistic wind-shear effect
- Flicker amplitude: 25% of base flame length (ENGINE_FLAME_FLICKER_AMP)

**Per-Behavior Engine Layout (BEHAVIOR_ENGINE_POS):**

| Behavior | Engines | Flame Length | Notes |
|----------|---------|-------------|-------|
| rush | 2 (twin) | 0.5x radius | Long flames for speed feel |
| strafe | 2 (wide-set) | 0.4x radius | Outboard nacelle engines |
| snipe | 1 (center) | 0.55x radius | Single powerful thruster |
| orbit | 3 (triple) | 0.35x radius | Three-engine cluster |
| teleport | 1 (compact) | 0.4x radius | Hidden thrust profile |
| swarm | 1 (tiny) | 0.35x radius | Small but proportional |
| bomb | 1 (center) | 0.3x radius | Short, low-power |
| tank | 3 (triple) | 0.35x radius | Heavy engine cluster |

**Player Ship:** Twin engines at +-6px lateral offset, 12px below center. Flame extends downward (ship faces UP). Same 4-layer rendering with velocity-based thrust scaling.

**Sprite Nozzles:** Static metallic bell housings baked into sprites (dark ring + inner ring + combustion core). Per-frame flames overlay on top of the sprite.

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
- Accelerating pull: `speed = 3.0 + (1.0 - dist/range) * 5.0` (closer = faster)
- Visual trail: 25% chance per frame of colored particle between pickup and player
- Stacks with existing magnet upgrades (perm_levels, Scrap Magnet device, research)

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

Defined in `WAVE_ENVIRONMENTS` and `WAVE_ENV_WEIGHTS` (settings.py).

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

---

## Enemy Ship Designs

Sprite reference for all 56 enemy ships. All sprites are procedurally generated in `sprites.py` (`_gen_enemy_sprites()`), sized by `max(20, int(radius * 2.8))` pixels. Pirate variants use dedicated `_draw_pirate_*` functions with darker metallic palettes and crimson accent markings. Tier 3+ enemies get a colored badge dot (T3=gold, T4=orange, T5=red) in the top-right corner.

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

| Name | Wave | Armor | RGB | Hull |
|------|------|-------|-----|------|
| Sentinel | 5 | SHIELDED | (80, 160, 255) | Blue hexagon. 6-sided polygon with inner hex, radial accent lines, central layered dome, shield ring overlay. |
| Ironclad | 10 | ARMORED | (200, 140, 50) | Orange-brown rectangle. Rounded-corner box, grid seam lines, corner turret mounts, central armored cockpit. |
| Wraith Queen | 15 | UNARMORED | (140, 80, 220) | Purple organic blob. Teardrop body, 5 crown spikes on top, 4 trailing tendrils, twin eye dots, mouth line. |
| Hive Mind | 20 | SWARM | (80, 180, 60) | Green organic mass. Rounded blob, 7 internal cell circles (honeycomb), central glowing eye, 5 radial antennae. |
| Overlord | 25 | CYCLES | (200, 50, 200) | Magenta/gold crown. Rounded body, 7 gold crown triangles on top, triple concentric rings, 3 gold turret squares. |

### Summary

- 50 standard enemies + 6 pirate variants = **56 total enemy ships**
- 5 boss ships (96x96)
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

### Save Migration

- `_merge_loaded()` in `main.py` uses `setdefault()` for all new fields
- Evolved weapons at old level 5 auto-migrate to level 6
- Retroactive discovery checking runs against existing save data
- `drone_level` defaults to 0 (no drones) for new saves. Old saves with drone_level >= 1 keep their existing level.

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

| Option | Cost | Effect |
|--------|------|--------|
| FIGHT (key 1) | None | Engage in combat. Defeat for 500cr + 2 materials + alien tech discovery progress |
| PAY RANSOM (key 2) | 30% of credits (max 1000, min 200) | Pirate leaves peacefully. No combat, no rewards |
| TRADE TECH (key 3) | 2 random materials | Pirate leaves + +5% crit chance this run |

### Combat AI
Pirates use **standard enemy behaviors** (rush, strafe, snipe, bomb, teleport, tank) — the same movement system as all other enemies. Each pirate fights according to its assigned behavior, giving each a distinct combat personality.

### Standard AI (all pirates)
Pirates use the exact same dodge, movement, and shooting code as regular enemies. No enhanced dodge or special impulse. They are standard enemies with boosted HP (5x) and unique pirate sprites.
- Uses velocity impulse (dodge_impulse: 6.0) instead of position teleport for smooth movement
- Always active regardless of wave (no escalation wave threshold needed)

### Defeat Rewards
- +500 credits
- 2 CelestialDrop material pickups spawned at death location
- Screen shake 15, explosion particles, "<NAME> DEFEATED +500cr" floating text
- Increments run_stats.pirate_kills for discovery conditions

### Visuals (sprites.py + enemies.py draw)
- 6 procedurally drawn sprites using `_draw_pirate_*` functions in sprites.py
- Each variant has a unique hull design with crimson accent (`_PIRATE_ACCENT`)
- Crimson pulsing ring (larger than elite halo)
- Skull crossbones marker above head (X-shaped lines)
- Always-visible wide health bar with variant name label
- Armor state indicator (SHIELDED/ARMORED text when applicable)

### Alien Tech Items (SHOP_ALIEN_TECH in settings.py)
Unlocked progressively by defeating pirates. Purchased in the shop ALIEN TECH tab.

| Item | Cost | Max Level | Effect | Value/Level | Unlock |
|------|------|-----------|--------|-------------|--------|
| Evasion Matrix | 8,000 | 2 | Passive dodge chance vs enemy bullets | 5% | 1 pirate kill |
| Plunder Protocol | 10,000 | 2 | Bonus credits from all kills | 10% | 3 pirate kills |
| Marauder Engine | 12,000 | 2 | Dash distance +, cooldown - | 15% | 5 pirate kills |
| Signal Jammer | 15,000 | 2 | Enemies within 150px fire slower | 15% | 10 pirate kills |

### Alien Tech Effect Application Points
- **Evasion Matrix**: Checked before damage_player() on enemy bullet hits. Rolls passive_dodge chance, shows "EVADE!" text on success
- **Plunder Protocol**: Applied as credit multiplier (1 + bonus) on kill credit awards
- **Marauder Engine**: Multiplies dash_range by (1 + bonus), reduces dash_cd by (1 - bonus)
- **Signal Jammer**: Enemies within 150px of player receive reduced fire_rate_mult in update loop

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
