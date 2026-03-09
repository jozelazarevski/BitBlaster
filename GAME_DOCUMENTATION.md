# Bit Blaster 2.0 - Complete Game Documentation

---

## Table of Contents

1. [Overview](#overview)
2. [Technical Foundation](#technical-foundation)
3. [Game States & Navigation](#game-states--navigation)
4. [Player Ship & Controls](#player-ship--controls)
5. [Chassis System (17 Ships)](#chassis-system-17-ships)
6. [Weapon System (39 Weapons)](#weapon-system-39-weapons)
7. [Weapon Evolution (MK2)](#weapon-evolution-mk2)
8. [Damage Type & Resistance Matrix](#damage-type--resistance-matrix)
9. [Co-Pilot System](#co-pilot-system)
10. [Drone System](#drone-system)
11. [Enemy Roster (50 Types)](#enemy-roster-50-types)
12. [Boss Encounters (15 Bosses)](#boss-encounters-15-bosses)
13. [Wave System & Progression](#wave-system--progression)
14. [Objectives & FOMO System](#objectives--fomo-system)
15. [Exploration Phase](#exploration-phase)
16. [Permanent Upgrades (Shop)](#permanent-upgrades-shop)
17. [Synergies & Blueprints (Lab)](#synergies--blueprints-lab)
18. [Celestial Materials & Workshop](#celestial-materials--workshop)
19. [Device System](#device-system)
20. [Campaign Mode](#campaign-mode)
21. [Scoring & Combo System](#scoring--combo-system)
22. [Difficulty Settings](#difficulty-settings)
23. [Save System & Progression Persistence](#save-system--progression-persistence)
24. [Visual & Audio Design](#visual--audio-design)
25. [Proposed Improvements](#proposed-improvements)

---

## Overview

Bit Blaster 2.0 is a top-down space shooter built in Python with pygame. The player pilots customizable ships through 200 waves of increasingly difficult enemies, bosses, and exploration events. Deep progression systems span 17 chassis, 39 weapons, 15 synergies, 13 workshop devices, 4 co-pilots, upgradeable drones, and 4 structured campaigns.

**Core loop:** Prepare (menus) -> Fight (combat waves) -> Explore (exploration events) -> Upgrade (spend resources) -> Repeat.

**Victory condition:** Survive all 200 waves.

---

## Technical Foundation

| Property | Value |
|----------|-------|
| Engine | pygame (Python) |
| Internal resolution | 1920 x 1080 |
| Frame rate | 60 FPS |
| Window | Auto-scales to fit display (96% width, 92% height), supports fullscreen (F11) |
| Web support | Emscripten via `asyncio` game loop, localStorage saves |
| Save file | `bit_blaster_save.json` (local) or `localStorage` (web) |
| Sprite system | Procedural 64x64 pixel art with optional blueprint PNG override |
| Font | DejaVu Sans Mono Bold, dynamically scaled, cached |
| UI | Sci-fi panel system with rounded corners, vignette overlay, proportional layout |

The game renders to an internal 1920x1080 surface, then smooth-scales down to the actual window size. Fonts are scaled up proportionally so text remains readable at any resolution.

---

## Game States & Navigation

The game uses a state machine with fade transitions between screens.

| State | Shortcut | Purpose |
|-------|----------|---------|
| MENU | -- | Main hub. Shows resources, chassis, copilot, checkpoint. |
| DIFFICULTY | D | Select difficulty (Recon / Strike / Overkill) and game mode |
| SHOP | S | Permanent stat upgrades (credits) |
| GARAGE | G | Chassis selection, chassis leveling, mod/device equip |
| LOADOUT | L | Weapon loadout editor (equip 3 weapons) |
| ARMORY | A | Buy, upgrade, and evolve weapons |
| LAB | R | Research synergy blueprints (scraps + data cores) |
| COPILOTS | C | Recruit and assign co-pilots |
| WORKSHOP | W | Craft devices/weapons from celestial materials |
| LIBRARY | I | Enemy/mechanic encyclopedia |
| CAMPAIGN | M | Structured mission sets |
| ROADMAP | P | Visual progression overview |
| PLAYING | ENTER | Active gameplay |
| GAME_OVER | -- | Death summary with tips |
| VICTORY | -- | Win screen (wave 200 cleared) |
| QUIT_CONFIRM | ESC | Exit confirmation |

---

## Player Ship & Controls

The player controls a ship from a top-down perspective. Movement uses WASD or arrow keys. The ship can dash (dodge roll with invincibility frames) and fire weapons mapped to different slots.

**Base stats** (before upgrades):
- HP: 5
- Speed: 5.0
- Dash cooldown: 2.0 seconds
- Max ammo: 100
- Ultimate: Charges from kills, varies by chassis

Stats are modified by: chassis bonuses, permanent shop upgrades, equipped devices, synergies, and difficulty.

---

## Chassis System (17 Ships)

Each chassis has unique stat modifiers, a signature infinite-ammo weapon (slot 0), a unique ultimate ability, and a level 5 perk. Ships unlock via purchase (credits) or boss kills.

### Chassis Table

| Chassis | HP | Speed | Dash | Ultimate | Cost | Unlock |
|---------|----|-------|------|----------|------|--------|
| Standard | +0 | +0 | +0 | Chronos Sphere (freeze time) | Free | Default |
| Tank | +2 | -1.5 | -40 | Aegis Core (invincibility) | 2500 | Purchase |
| Ninja | -1 | +2.0 | +40 | Death Blossom (360 attack) | 2500 | Purchase |
| Vampire | -1 | +0.5 | +0 | Blood Nova (drain all enemies) | 3500 | Purchase |
| Berserker | +1 | +1.0 | +20 | Rage Mode (3x damage, 8s) | 4000 | Kill Sentinel |
| Sentinel | +3 | -2.0 | -60 | Fortress (reflect damage) | 4500 | Purchase |
| Wraith | -2 | +3.0 | +60 | Phase Shift (5s intangible) | 5000 | Kill Ironclad |
| Drone Commander | +0 | -0.5 | -10 | Swarm Strike (deploy 8 drones) | 6000 | Kill Wraith Queen |
| Titan | +5 | -3.0 | -80 | Orbital Cannon (devastate field) | 8000 | Kill Hive Mind |
| Phantom | -2 | +2.5 | +50 | Void Rift (damage vortex) | 5500 | Purchase |
| Harbinger | +2 | -0.5 | -20 | Doomsday Pulse (incinerate field) | 6500 | Purchase |
| Corsair | +0 | +1.5 | +30 | Plunder Storm (rain ordnance) | 4500 | Campaign reward |
| Valkyrie | +1 | +1.0 | +10 | Divine Shield (6s block all) | 5000 | Purchase |
| Scorpion | -1 | +1.5 | +20 | Venom Burst (detonate poison) | 4000 | Purchase |
| Colossus | +4 | -2.5 | -70 | Meteor Strike (orbital rocks) | 7000 | Purchase |
| Specter | -1 | +2.0 | +40 | Mirror Image (3 decoys) | 5500 | Campaign reward |
| Juggernaut | +3 | -1.0 | -30 | Unstoppable (8s infinite ram) | 7500 | Campaign reward |

### Chassis Leveling (1-5)

Each chassis can be upgraded through 5 levels using scraps, data cores, celestial materials, and lost elements. Leveling unlocks additional equipment slots:

| Level | Cost (scraps/mats/cores/elements) |
|-------|-----------------------------------|
| 2 | 500 / 3 / 0 / 0 |
| 3 | 1200 / 5 / 2 / 0 |
| 4 | 2500 / 8 / 5 / 2 |
| 5 | 5000 / 12 / 8 / 5 |

Each chassis has a unique material requirement (e.g., Standard uses Neutronium, Ninja uses Void Dust).

Slot progression varies per chassis. Examples:
- **Standard** Lv1: 2 wpn, 2 mod, 0 dev, 1 cop -> Lv5: 3 wpn, 3 mod, 2 dev, 2 cop
- **Ninja** Lv1: 3 wpn, 1 mod, 0 dev, 1 cop -> Lv5: 5 wpn, 3 mod, 1 dev, 1 cop
- **Titan** Lv1: 1 wpn, 1 mod, 1 dev, 1 cop -> Lv5: 3 wpn, 3 mod, 4 dev, 2 cop

### Level 5 Perks

Each chassis gains a unique perk at max level:
- **Standard - Versatile:** No weapon type restriction
- **Tank - Reinforced:** Devices +50% effectiveness
- **Ninja - Shadow Strike:** First hit after dash deals 3x damage
- **Vampire - Blood Pact:** Copilots gain lifesteal (1 HP / 20 kills)
- **Berserker - Fury Cascade:** Kills during Rage Mode extend it +0.5s
- **Sentinel - Bastion:** Auto-regen 1 shield every 20s
- **Wraith - Phase Walk:** Phase Shift also cloaks for 3s
- **Drone Commander - Hive Mind:** Drones inherit all synergy effects
- **Titan - Siege Engine:** Orbital Cannon hits every enemy on screen
- **Phantom - Void Walker:** Void Rift pulls enemies before detonating
- **Harbinger - Inferno Aura:** Burn radius doubled, enemies ignite on contact
- **Corsair - Black Market:** Plundered loot 2x credits, ammo drops refill all
- **Valkyrie - Second Wind:** Auto-revive grants 3s invincibility + full ammo
- **Scorpion - Neurotoxin:** Poison stacks slow 50%, Venom Burst chains
- **Colossus - Ablative Plating:** -50% damage below 30% HP, Meteor Strike radius doubled
- **Specter - Ghost Protocol:** Mirror Images last 2x longer, deal 50% weapon damage
- **Juggernaut - Battering Ram:** Ram damage 3x, Unstoppable reflects projectiles

---

## Weapon System (39 Weapons)

Weapons are split into two categories:

### Chassis Weapons (17 total, IDs 1-9 + 24-31)

Each chassis has a unique infinite-ammo weapon auto-equipped in slot 0. These cannot be removed or swapped.

| ID | Name | Chassis | Type | Description |
|----|------|---------|------|-------------|
| 1 | Pulse Blaster | Standard | ENERGY | Balanced repeater, reliable all-rounder |
| 2 | Heavy Cannon | Tank | EXPLOSIVE | Siege-grade shells, crater blast zone |
| 3 | Twin Needles | Ninja | KINETIC | Dual hypersonic flechettes, surgical precision |
| 4 | Soul Siphon | Vampire | ELEMENTAL | Rips life from targets to mend hull |
| 5 | Fury Chain | Berserker | KINETIC | Fire rate surges as HP drops |
| 6 | Guardian Ray | Sentinel | ENERGY | Focused stream melts shields |
| 7 | Phase Bolt | Wraith | ENERGY | Pierces multiple targets |
| 8 | Command Pulse | Drone Commander | ENERGY | AI-guided auto-lock seekers |
| 9 | Siege Mortar | Titan | EXPLOSIVE | Orbital bombardment, massive blast |
| 24 | Void Fang | Phantom | ENERGY | Shadow blade, bonus stealth damage |
| 25 | Hellfire Lance | Harbinger | EXPLOSIVE | Ignites targets, 3s burn |
| 26 | Loot Blaster | Corsair | KINETIC | Shakes credits/ammo from targets |
| 27 | Holy Lance | Valkyrie | ENERGY | Bonus to targets below 50% HP |
| 28 | Venom Spike | Scorpion | ELEMENTAL | Stacking poison, 5 stacks = explosion |
| 29 | Siege Breaker | Colossus | EXPLOSIVE | Twin-barrel, massive damage per shell |
| 30 | Glitch Shot | Specter | ENERGY | Scrambles enemy AI, friendly fire |
| 31 | Ram Driver | Juggernaut | KINETIC | Close range pile driver, 3x point-blank |

### Shared Weapons (22 total, IDs 10-23 + 32-39)

Players select up to 3 shared weapons for their loadout (limited ammo, refilled via pickups).

| ID | Name | Type | Tier | Cost | Key Mechanic |
|----|------|------|------|------|--------------|
| 10 | Railgun | KINETIC | 3 | 2000 | 4x damage, penetrates everything |
| 11 | Shotgun | KINETIC | 1 | 600 | 7 pellets, point-blank devastation |
| 12 | Tesla Coil | ENERGY | 3 | 2800 | Arcs to 4 enemies |
| 13 | Phase Laser | ENERGY | 3 | 2500 | Continuous beam, highest sustained DPS |
| 14 | Missile Pod | EXPLOSIVE | 2 | 1500 | Triple homing missiles |
| 15 | Nuke | EXPLOSIVE | 3 | 5000 | 20x damage, 300px blast, screen clear |
| 16 | Cryo-Caster | ELEMENTAL | 1 | 800 | Flash-freeze, pierces through |
| 17 | Nanite Swarm | ELEMENTAL | 3 | 2800 | Grows with kills, snowball effect |
| 18 | Acid Pool | ELEMENTAL | 2 | 1200 | 3s dissolving zone on impact |
| 19 | Flak Cannon | EXPLOSIVE | 1 | 500 | 3-round burst, rapid reload |
| 20 | Plasma Caster | ENERGY | 2 | 1400 | Ricochet off walls 3 times |
| 21 | Ricochet Disc | KINETIC | 2 | 1000 | Bounces between 5 enemies |
| 22 | Ion Disruptor | ENERGY | 1 | 600 | EMP slows 50% for 3s |
| 23 | Gravity Bomb | EXPLOSIVE | 2 | 1800 | Singularity pulls enemies, detonates |
| 32 | Plasma Cutter | ENERGY | 2 | 1600 | Close-range plasma blade |
| 33 | Ion Cannon | ENERGY | 3 | 3200 | Charge-release devastation |
| 34 | Cluster Bomb | EXPLOSIVE | 2 | 2000 | Splits into 5 sub-munitions |
| 35 | Napalm Launcher | EXPLOSIVE | 2 | 1800 | Burning pools, area denial |
| 36 | Frost Ray | ELEMENTAL | 2 | 1400 | Cryo beam, frozen = 2x crit damage |
| 37 | Lightning Chain | ELEMENTAL | 3 | 3000 | Arcs to 8 enemies |
| 38 | Gatling Turret | KINETIC | 2 | 1500 | Deployable auto-turret, 10s duration |
| 39 | Asteroid Drill | KINETIC | 1 | 700 | 3x asteroid damage, bonus materials |

### Weapon Upgrading

- Max level: 5 (each level = roughly +15% damage)
- Upgrade cost: 300 credits per level
- At max level: eligible for MK2 evolution

---

## Weapon Evolution (MK2)

Weapons at max level can be evolved for 2000 credits. Evolution is permanent and grants +50% damage plus a unique perk:

| Weapon | MK2 Perk |
|--------|----------|
| Railgun | Ignores 50% resistance |
| Shotgun | Pellets stun 0.5s |
| Tesla Coil | Chains to 6 targets |
| Phase Laser | Beam width doubled |
| Missile Pod | 5 missiles per volley |
| Nuke | 400px blast radius |
| Cryo-Caster | Freeze duration doubled |
| Nanite Swarm | Starts with 2 clouds |
| Acid Pool | Pool size +50% |
| Flak Cannon | 5-round burst |
| Plasma Caster | 5 bounces |
| Ricochet Disc | 8 bounces |
| Ion Disruptor | 2s full stun |
| Gravity Bomb | Pull radius +50% |
| Plasma Cutter | Range doubled |
| Ion Cannon | Charges 50% faster |
| Cluster Bomb | 8 sub-munitions |
| Napalm | Pools last 2x longer |
| Frost Ray | Instant freeze |
| Lightning Chain | Chains to 12 targets |
| Gatling Turret | Lasts 20s |
| Asteroid Drill | 5x asteroid damage, guaranteed rare drops |

---

## Damage Type & Resistance Matrix

Every weapon belongs to one of four damage types. Every enemy has an armor class. The matrix determines damage multipliers:

| | KINETIC | ENERGY | EXPLOSIVE | ELEMENTAL |
|---|---------|--------|-----------|-----------|
| **UNARMORED** | 1.0x | 1.0x | 1.0x | 1.0x |
| **SHIELDED** | 0.25x | **2.0x** | 0.25x | 1.5x |
| **ARMORED** | 0.25x | 0.25x | **2.0x** | 1.5x |
| **SWARM** | 1.5x | 0.5x | **2.0x** | 0.5x |

- Values below 0.5x display "IMMUNE" in gray floating text
- Values of 1.5x+ display "WEAK!" in yellow floating text
- Players must diversify loadouts across damage types to handle mixed waves

---

## Co-Pilot System

Co-pilots are companion ships that follow the player and provide passive/active abilities.

| Co-Pilot | Role | Cost | Ability |
|----------|------|------|---------|
| None | Solo | Free | No companion |
| Vex | DPS | 1000 | Auto-targets highest HP enemy every 2s with chain lightning (4 damage) |
| Mira | Support | 1000 | Doubles all scrap drops |
| Jax | Defense | 1200 | Projects frontal bullet-deletion field (110px radius, activates every 10s) |
| Kael | Hunter | 1500 | Bosses take +50% damage, rotating boss reticle overlay |

- Chassis at level 5 with 2 copilot slots can equip two different co-pilots simultaneously
- Co-pilots visually orbit the player ship with exhaust trails

---

## Drone System

All chassis can equip autonomous combat drones that fire at nearby enemies independently.

| Level | Drones | Damage | Range | Fire Rate | Cost |
|-------|--------|--------|-------|-----------|------|
| 1 | 1 | 0.4 | 300px | 35 frames | Free |
| 2 | 1 | 0.6 | 350px | 28 frames | 1000 |
| 3 | 2 | 0.8 | 400px | 22 frames | 2500 |
| 4 | 2 | 1.0 | 500px | 18 frames | 5000 |
| 5 | 3 | 1.2 | 600px | 15 frames | 8000 |

The Drone Commander chassis gets bonus drones and a damage multiplier on top:

| Level | Extra Drones | Damage Mult |
|-------|-------------|-------------|
| 1-2 | +1 | 1.25x |
| 3-4 | +2 | 1.5x |
| 5 | +3 | 1.75x |

---

## Enemy Roster (50 Types)

Enemies are organized into 5 tiers, progressively unlocked by wave number.

### Behavior Archetypes

| Behavior | Description |
|----------|-------------|
| Rush | Charges straight at player, some wobble |
| Strafe | Approach, strafe sideways shooting, retreat cycle |
| Snipe | Maintains distance, long-range precision shots |
| Orbit | Circles player at preferred distance, shoots periodically |
| Teleport | Blinks around the arena, shoots after teleporting |
| Swarm | Tiny fast units in large packs, wobbling approach |
| Bomb | Slow approach, explodes on proximity or death |
| Tank | Orbits slowly, deliberate movement, spread shots |

### Tier 1 (Waves 1-5) - 10 Types

| Enemy | Behavior | HP | Armor | Shoots | Key Trait |
|-------|----------|----| ------|--------|-----------|
| Scout | Rush | 1 | UNARMORED | No | Fastest rusher |
| Drone | Strafe | 2 | UNARMORED | Yes | Basic fighter |
| Interceptor | Strafe | 2 | UNARMORED | Yes | Flanks from sides |
| Sentry | Snipe | 1 | UNARMORED | Yes | Long range |
| Swarm Drone | Swarm | 1 | UNARMORED | No | Spawns in packs of 4 |
| Bomber | Bomb | 3 | UNARMORED | No | Explodes on death (80px) |
| Seeker | Rush | 1 | UNARMORED | No | Homing suicide unit |
| Grunt | Orbit | 4 | UNARMORED | Yes | Tough soldier |
| Probe | Swarm | 1 | UNARMORED | No | Drops data on death |
| Raider | Strafe | 3 | UNARMORED | Yes | Aggressive fast strafes |

### Tier 2 (Waves 6-10) - 10 Types

| Enemy | Behavior | HP | Armor | Key Trait |
|-------|----------|----| ------|-----------|
| Shield Bearer | Orbit | 6 | SHIELDED | Requires energy weapons |
| Phantom | Teleport | 3 | SHIELDED | Fires after blinking |
| Heavy Drone | Strafe | 5 | UNARMORED | Burst fire |
| Cloaker | Teleport | 2 | UNARMORED | Invisible until close |
| Enforcer | Orbit | 8 | UNARMORED | Slow but hits hard |
| Swarm Alpha | Swarm | 2 | SWARM | Fast pack unit |
| Sniper | Snipe | 2 | UNARMORED | Precision shots |
| Charger | Rush | 6 | UNARMORED | Bull rush, high HP |
| Pulse Mine | Bomb | 2 | SHIELDED | EMP on death |
| Marauder | Strafe | 5 | UNARMORED | Steals credits on hit |

### Tier 3 (Waves 11-15) - 10 Types

| Enemy | Behavior | HP | Armor | Key Trait |
|-------|----------|----| ------|-----------|
| Juggernaut | Tank | 20 | ARMORED | Massive brute, tri-shot |
| Aegis | Tank | 15 | SHIELDED | Shield tank |
| Wraith | Teleport | 4 | SHIELDED | Phase-shifting hunter |
| Splitter | Rush | 6 | UNARMORED | Splits into 2 on death |
| Assassin | Teleport | 3 | UNARMORED | Backstab damage |
| Goliath | Tank | 25 | ARMORED | Walking fortress, tri-spread |
| Infestor | Orbit | 8 | SWARM | Spawns ticks on death |
| Artillery | Snipe | 5 | ARMORED | Long-range AoE bombardment |
| Tick | Swarm | 1 | ARMORED | Tiny armored, hard to hit |
| Berserker | Rush | 10 | UNARMORED | Enrages at low HP (2x speed) |

### Tier 4 (Waves 16-20) - 10 Types

| Enemy | Behavior | HP | Armor | Key Trait |
|-------|----------|----| ------|-----------|
| Revenant | Teleport | 8 | SHIELDED | Revives once at 50% HP |
| Colossus | Tank | 40 | ARMORED | Enormous, quad-spread |
| Swarmer | Swarm | 1 | SWARM | Micro-unit, huge packs |
| Nexus | Orbit | 12 | SHIELDED | Shields nearby allies |
| Stalker | Snipe | 4 | UNARMORED | Cloaked sniper |
| Hive Carrier | Orbit | 18 | SWARM | Spawns swarmers every 3s |
| Plasma Knight | Strafe | 12 | SHIELDED | Shield + melee combo |
| Demolisher | Bomb | 15 | ARMORED | Huge explosion radius |
| Voidwalker | Teleport | 6 | UNARMORED | Warps through dimensions |
| Brute | Tank | 16 | UNARMORED | Slow and relentless |

### Tier 5 (Waves 21+) - 10 Types

| Enemy | Behavior | HP | Armor | Key Trait |
|-------|----------|----| ------|-----------|
| Dreadnought | Tank | 50 | ARMORED | Mini-boss HP |
| Templar | Strafe | 15 | SHIELDED | Reflects shots |
| Lich | Orbit | 20 | UNARMORED | Resurrects dead enemies |
| Judicator | Snipe | 8 | ARMORED | Explosive rounds, AoE sniper |
| Phase Lord | Teleport | 12 | SHIELDED | Rapid blink master |
| Hive Queen | Orbit | 30 | SWARM | Constantly spawns minions |
| Annihilator | Strafe | 25 | ARMORED | Heavy spread fire |
| Shadow | Teleport | 5 | UNARMORED | Nearly invisible, lightning-fast |
| Omega Drone | Strafe | 18 | SHIELDED | Ultimate combat drone |
| Harbinger | Orbit | 35 | ARMORED | Buffs all nearby enemies |

TODO : ### include more enemies variaties per other waves

### Elite Enemies

Any enemy has an 8% chance to spawn as elite:
- HP x3.0
- Speed x1.15
- Radius x1.3
- Gold crown visual, gold HP bar
- 50% chance to drop celestial materials

TO DO: add more variations and special features
---

## Boss Encounters (15 Bosses)

Bosses appear every 5 waves. The first 5 are the main campaign bosses; the next 10 extend through wave 75. After wave 75, bosses cycle with +25% HP each loop (caps at 2.0x).

### Boss Table

| Boss | Wave | HP Mult | Armor | Summons | Description |
|------|------|---------|-------|---------|-------------|
| Sentinel | 5 | 2.5x | SHIELDED | Phantoms | Ancient Shield Nexus |
| Ironclad | 10 | 4.0x | ARMORED | Brutes | Indestructible War Engine |
| Wraith Queen | 15 | 5.5x | UNARMORED | Swarmers | Phantom Matriarch |
| Hive Mind | 20 | 7.0x | SWARM | Ticks | Living Superorganism |
| Overlord | 25 | 10.0x | Cycles | Omega Drones | Supreme Fleet Commander |
| Void Reaver | 30 | 6.0x | UNARMORED | Phantoms | Dimensional Predator |
| Storm Titan | 35 | 7.5x | SHIELDED | Sentries | Living Thunderstorm |
| Plague Mother | 40 | 8.0x | SWARM | Swarmers | Parasitic Hive Queen |
| Siege Breaker | 45 | 9.0x | ARMORED | Brutes | Unstoppable Siege Engine |
| Dark Archon | 50 | 11.0x | SHIELDED | Phantoms | Psionic Nightmare |
| Crimson Warden | 55 | 12.0x | ARMORED | Brutes | Blood-Forged Fortress |
| Null Wyrm | 60 | 13.0x | UNARMORED | Phantoms | Cosmic Void Serpent |
| Omega Construct | 65 | 14.0x | SHIELDED | Sentries | Perfected War Machine |
| Entropy Lord | 70 | 15.0x | SWARM | Swarmers | Avatar of Chaos |
| Primordial | 75 | 18.0x | SHIELDED | Phantoms | The First and Last Enemy |

TO DO: include more bosses until Wave 200
### Boss HP Formula

```
HP = 300 * hp_mult * difficulty_mult * wave_scale * cycle_mult
```

Where:
- `wave_scale` = min(8.0, 1 + (wave / 5) * 0.25)
- `cycle_mult` = 1.0 + min(cycle, 4) * 0.25 (caps at 2.0x)

### Boss Phases (4 Phases)

| Phase | HP Threshold | Behavior |
|-------|-------------|----------|
| 1 | 100%-60% | Aimed single shots |
| 2 | 60%-30% | Rotating spread + aimed doubles + burst |
| 3 | 30%-15% | 5-way spread + spinning bullets + walls |
| 4 | Below 15% | Bullet hell dual spiral + rapid 5-way burst |
TO DO: increase complexity per Wave progression - make it form easy to Hard. 
### Enrage Mechanic

When boss HP drops below the enrage threshold (varies per boss, 10%-20%):
- Movement speed increases (1.3x-2.0x)
- Fire rate increases (2.0x-3.5x)
- Summon interval drastically reduced
- Visual: Pulsing red ring around boss
TODO: introduce beter complex graphics, like explosions, smoke, everything in bit particles
### Boss Unlocks

| Boss Defeated | Unlocks |
|---------------|---------|
| Sentinel | Berserker chassis + Tesla Coil weapon |
| Ironclad | Wraith chassis + Missile Pod weapon |
| Wraith Queen | Drone Commander chassis + Nanite Swarm weapon |
| Hive Mind | Titan chassis + Nuke weapon |
| Overlord | None (final campaign boss) |

The Overlord uniquely cycles through SHIELDED -> ARMORED -> UNARMORED each phase transition.

---

## Wave System & Progression

### Wave Types

| Type | Label | Composition |
|------|-------|-------------|
| Standard | STANDARD ASSAULT | Mixed basic enemies |
| Swarm | SWARM INBOUND | Swarm drones, seekers, ticks |
| Heavy | HEAVY CONVOY | Grunts, juggernauts, goliaths, colossus |
| Phantom | GHOST FLEET | Phantoms, cloakers, wraiths, voidwalkers |
| Sniper | SNIPER ALLEY | Sentries, snipers, artillery, stalkers |
| Armored | ARMORED CONVOY | Shield bearers, aegis, juggernauts, ticks |
| Rush | BLITZ RUSH | Scouts, seekers, chargers, berserkers |
| Mixed | ALL-OUT WAR | Equal mix of all types |
| Elite | ELITE STRIKE | Tier 5 enemies only |
| Nightmare | NIGHTMARE WAVE | Liches, hive queens, harbingers, dreadnoughts |
| Hazard | HAZARD ZONE | Asteroid storm (no enemies, dodge debris) |

### Wave Modifiers

Random modifiers add variety:

| Modifier | Effect |
|----------|--------|
| Overdrive | Enemies +40% speed |
| Shielded | All enemies spawn shielded |
| Regenerating | Enemies slowly heal |
| Dense Swarm | +50% enemies, -30% HP each |
| Volatile | Enemies explode on death |
| Sensor Jam | Reduced visibility |
| Bounty Hunt | 2x credits per kill |
| Enraged | Enemies deal 2x contact damage |
| Reinforced | All enemies +50% HP |

### Progression Sectors

| Sector | Waves | Boss | Enemy Tier |
|--------|-------|------|------------|
| Alpha | 1-5 | Sentinel | 1 |
| Beta | 6-10 | Ironclad | 2 |
| Gamma | 11-15 | Wraith Queen | 3 |
| Delta | 16-20 | Hive Mind | 4 |
| Omega | 21-25 | Overlord | 5 |
| Endless Abyss | 26-200 | Cycling bosses | 5 |

### Hazard Waves

Special waves with no enemies -- just dense asteroid storms:
- Duration: 10 seconds
- Asteroid spawn rate: every 8 frames
- Speed: 2.5x normal
- 30% chance of debris alongside

---

## Objectives & FOMO System

Each wave has a randomly generated objective from a template system of 20+ condition types.

### Objective Condition Types

| ID | Example | Type |
|----|---------|------|
| no_damage | Take no damage | Survival |
| speed_clear | Clear in 15/20/25/30s | Timed |
| combo | Reach 3/5/8/12-kill combo | Combo |
| full_hp | End at full HP | Survival |
| kill_elite | Kill an elite enemy | Kill |
| timed_kills | Kill 5/10/15 in 10/15/20s | Timed |
| no_miss | 70/80/90% accuracy | Accuracy |
| kill_count | Kill 10/15/20/30 enemies | Kill |
| no_ult | Clear without using ult | Restriction |
| melee_kills | Kill 2/3/5 by ramming | Kill |
| collect_scraps | Collect 50/100/150 scraps | Collect |
| collect_mats | Collect 2/3/5 materials | Collect |
| survive_time | Survive 30/45/60s | Timed |
| headshot | Get 3/5/8 critical hits | Kill |
| no_pickup | Clear without pickups | Restriction |
| kill_type | Kill 3/5 SHIELDED/ARMORED/SWARM | Kill |
| perfect_combo | Never break combo chain | Combo |
| low_ammo | Clear with <20/30/50 ammo | Restriction |
| dash_kills | Dash-kill 2/3/5 enemies | Kill |
| multi_weapon | Use all 3 weapon slots | Restriction |

### FOMO Mechanics

- **Countdown timers** pulse red when below 25% remaining
- **Bonus multiplier** starts at 2.0x, decays to 1.0x over wave duration
- **Streak counter** for consecutive completions: +50 credits each
- **PERFECT WAVE** (no damage taken + objective complete) = 3x bonus
- **"LAST CHANCE"** warning flashes when timer < 25%

### Objective Rewards

Base: 150 credits + 20 scraps per objective, scaling with wave number.

---

## Exploration Phase

Between combat waves, exploration events provide resources and variety:

| Event | Description |
|-------|-------------|
| Asteroid Field | Mine asteroids for scraps and materials |
| Supply Drop | Ammo and health pickups |
| Data Cache | Data core pickups |
| Scrap Storm | Dense scrap drops |
| Derelict Fleet | Explore destroyed ships for loot |
| Rest Stop | Healing zone |
| Supply Beacon | Mini shop with discounted items |
| Rare Asteroid Belt | High-value asteroids with rare materials |
| Cosmic Nebula | Visual event with material drops |

### Asteroid Types

| Type | HP Mult | Materials | Drop Chance | Description |
|------|---------|-----------|-------------|-------------|
| Rocky | 1.0x | Void Dust | 20% | Common space rock |
| Iron | 1.5x | Neutronium | 15% | Dense iron ore |
| Crystal | 2.0x | Plasma Shard, Cryo Core | 25% | Shimmering formation |
| Ember | 2.5x | Solar Ember | 30% | Stellar remnant |
| Void | 3.0x | Void Dust, Neutronium | 40% | Dark matter anomaly |

### Salvage Tiers (9 Types)

| Salvage | Value | Min Wave | Rarity |
|---------|-------|----------|--------|
| Scrap Metal | 5 | 1 | 30% |
| Circuit Board | 10 | 1 | 25% |
| Power Cell | 25 | 3 | 18% |
| Weapon Fragment | 30 | 5 | 10% |
| Shield Matrix | 50 | 7 | 7% |
| Engine Core | 75 | 10 | 5% |
| AI Module | 100 | 13 | 3% |
| Quantum Shard | 150 | 17 | 1.5% |
| Void Crystal | 250 | 20 | 0.5% |

---

## Permanent Upgrades (Shop)

Purchased with credits. Persist across all runs.

### SHIP Upgrades

| Upgrade | Effect/Level | Max Lv | Base Cost |
|---------|-------------|--------|-----------|
| Titanium Hull | +1 max HP | 10 | 500 |
| Better Servos | +10% speed | 8 | 500 |
| Dash Capacitors | -15% dash cooldown | 6 | 500 |
| Ammo Belts | +20 max ammo | 10 | 500 |
| Magnetism | +50% pickup range | 5 | 1000 |
| Scrapper | +20% scrap yield | 5 | 1000 |
| Hardlight Plate | Block 1 fatal blow/wave | 3 | 1500 |
| Thrift | Ammo recycling chance | 3 | 1500 |
| Over-charger | +20% ult charge rate | 5 | 2000 |
| Bargain Hunter | -10% shop prices | 3 | 2000 |
| Trade Routes | +15% credits earned | 5 | 1000 |
| Precision Core | +3% crit chance | 10 | 1500 |
| Mineral Scanner | +15% material drops | 5 | 1500 |
| Auto-Repair | Heal 1 HP per 45s | 3 | 2500 |
| Salvage Expert | +10% double drop chance | 5 | 2000 |

Cost scaling: `base_cost + (current_level * 750)`, modified by Bargain Hunter.

---

## Synergies & Blueprints (Lab)

Researched using Scraps + Data Cores. Equipped in mod slots (limited by chassis level).

### Blueprint Table

| Synergy | Cost | Type | Effect |
|---------|------|------|--------|
| Overclock | 200s/1c | ALL | Fire rate +20% |
| Heavy Caliber | 200s/1c | ALL | DMG +50%, bullet speed -30% |
| Vampirism | 300s/2c | PASSIVE | 1% heal on kill |
| Splitter | 300s/2c | KINETIC | Bullets shatter into shrapnel on impact |
| Chain Lightning | 300s/2c | ENERGY | Hits arc electricity to nearby enemies |
| Shrapnel | 300s/2c | EXPLOSIVE | Kills spawn mini-bombs |
| Thermite | 300s/2c | ELEMENTAL | Hits apply burn DOT |
| Nanobots | 400s/3c | PASSIVE | Regen 1 HP per 60s |
| Engine Trail | 400s/3c | PASSIVE | Dashing leaves fire pools |
| Last Stand | 500s/5c | PASSIVE | Survive lethal damage once per run |
| Piercing Rounds | 300s/2c | KINETIC | Rounds pierce +1 extra enemy |
| EMP Surge | 350s/3c | ENERGY | Energy kills stun nearby enemies 1s |
| Proximity Fuse | 350s/3c | EXPLOSIVE | Rounds auto-detonate near targets |
| Acid Pools | 300s/2c | ELEMENTAL | Kills leave dissolving acid |
| Adrenaline Rush | 400s/3c | PASSIVE | 5+ rapid kills = fire rate +30% |

Type-tagged synergies (KINETIC, ENERGY, etc.) only apply to weapons of that damage type. ALL and PASSIVE apply universally.

---

## Celestial Materials & Workshop

### Materials

| Material | Color | Description |
|----------|-------|-------------|
| Neutronium | Blue-white | Collapsed star core fragment, strongest alloys |
| Plasma Shard | Orange-red | Crystallized solar plasma, still burning |
| Void Dust | Purple | Dark matter residue, bends reality |
| Cryo Core | Cyan | Frozen star heart, absolute zero energy |
| Solar Ember | Gold | Dying sun fragment, burns forever |

**Drop sources:**
- Asteroids: type-specific materials (15-40% based on asteroid type)
- Elite enemies: 50% chance
- Bosses: 2-4 guaranteed drops
- Mineral Scanner upgrade: +15%/level

### Workshop Recipes

#### Devices (13 Craftable)

| Device | Materials | Type | Effect |
|--------|-----------|------|--------|
| Plasma Shield | 3 Plasma Shard + 2 Neutronium | Shield | +1 shield charge/wave |
| Cryo Barrier | 4 Cryo Core + 1 Void Dust | Shield | Freeze nearby on hit |
| Neutron Hull | 5 Neutronium + 2 Cryo Core | Hull | Max HP +2 |
| Reactive Armor | 4 Neutronium + 2 Solar Ember | Hull | Reflect 25% damage |
| Ember Drive | 3 Solar Ember + 2 Plasma Shard | Engine | Speed +1 |
| Void Thrusters | 5 Void Dust + 1 Plasma Shard | Engine | +50% dash range, -20% cooldown |
| Ammo Fabricator | 4 Plasma Shard + 2 Cryo Core | Utility | Regen 1 ammo/5s |
| Scrap Magnet | 3 Neutronium + 1 Solar Ember | Utility | +100% pickup range |
| Targeting Matrix | 3 Plasma Shard + 3 Void Dust | Utility | +20% weapon accuracy |
| Overcharge Core | 4 Solar Ember + 3 Plasma Shard | Combat | +25% weapon damage |
| Critical Lens | 4 Void Dust + 2 Cryo Core | Combat | +15% crit chance |
| Blade Array | 5 Neutronium + 3 Solar Ember | Combat | 1 dmg/s within 80px |
| Predator Scope | 3 Void Dust + 2 Plasma Shard | Combat | +50% dmg to <50% HP enemies |

#### Weapon Unlocks (4 Craftable)

| Recipe | Materials | Unlocks |
|--------|-----------|---------|
| Nova Cannon | 5 Solar Ember + 3 Plasma Shard | Acid Pool |
| Void Piercer | 4 Void Dust + 3 Neutronium | Phase Laser |
| Plasma Assembly | 4 Plasma Shard + 2 Solar Ember | Plasma Caster |
| Gravity Core | 5 Void Dust + 2 Neutronium | Gravity Bomb |

#### Blueprint Unlock (1 Craftable)

| Recipe | Materials | Unlocks |
|--------|-----------|---------|
| Stellar Converter | 3 Neutronium + 3 Solar Ember + 3 Void Dust | Overclock blueprint |

---

## Device System

Devices are crafted in the Workshop and equipped in device slots (limited by chassis level). They provide passive bonuses during combat.

Device categories:
- **Shield:** Damage mitigation (Plasma Shield, Cryo Barrier)
- **Hull:** HP and armor bonuses (Neutron Hull, Reactive Armor)
- **Engine:** Speed and dash bonuses (Ember Drive, Void Thrusters)
- **Utility:** Quality of life (Ammo Fabricator, Scrap Magnet, Targeting Matrix)
- **Combat:** Damage bonuses (Overcharge Core, Critical Lens, Blade Array, Predator Scope)

Slot count depends on chassis and level. Examples at level 5:
- Tank: 3 device slots
- Titan: 4 device slots
- Ninja: 1 device slot
- Colossus: 4 device slots

---

## Campaign Mode

Four structured campaigns with sequential missions:

### Frontier Patrol (Beginner)
- Reward: 5000 credits
- 5 missions: escort, discover derelicts, protect civilians, mine asteroids, defeat Sentinel

### Convoy Raiders (Intermediate)
- Reward: 8000 credits + Corsair chassis
- 5 missions: blockade run, cargo heist, destroy shielded escorts, defeat Ironclad, loot materials

### Shadow Recon (Advanced)
- Reward: 12000 credits + Specter chassis
- 5 missions: survive in Wraith space, data extraction, sabotage, defeat Wraith Queen, minimal damage run

### Last Stand (Expert)
- Reward: 20000 credits + Juggernaut chassis
- 5 missions: defend station, exterminate swarms, supply interdiction, defeat Hive Mind, defeat Overlord

Mission types include: defend (survive N waves), discover (find derelicts), salvage (collect drops), boss (defeat specific boss), survive (reach wave N), armor_kills (kill N of specific armor type), materials (collect celestial materials), asteroids (mine N asteroids), low_damage (survive with minimal hits), defend_count (keep N allies alive).

---

## Scoring & Combo System

### Kill Combos

Kills within a 120-frame window (2 seconds) build combos:

| Tier | Kills | Multiplier | Color |
|------|-------|------------|-------|
| Triple Kill | 3 | 1.5x | Yellow |
| Killing Spree | 5 | 2.0x | Gold |
| Rampage | 8 | 3.0x | Orange |
| Unstoppable | 12 | 4.0x | Red |
| Godlike | 20 | 6.0x | Magenta |

### Credit Earning

- Base credits from enemy kills (scales with enemy tier/HP)
- Wave completion bonus (scales with wave number)
- Objective completion bonus (150 base + wave scaling)
- Combo multiplier applied to kill credits
- Streak bonus: +50 credits per consecutive objective completion
- Perfect Wave: 3x bonus (no damage + objective)
- Bounty Hunt modifier: 2x all credits
- Trade Routes upgrade: +15%/level
- Difficulty multiplier affects all credit earning

---

## Difficulty Settings

| Difficulty | Multiplier | Description |
|------------|-----------|-------------|
| Recon | 0.5x | Easier enemies, lower rewards |
| Strike | 1.0x | Standard experience |
| Overkill | 1.5x | Tougher enemies, higher rewards |

Difficulty affects: enemy HP, enemy speed, wave intensity, reward scaling, boss HP formula.

---

## Save System & Progression Persistence

### Save Data Fields

```
credits, scraps, data_cores, lost_elements
perm_levels (dict of all shop upgrade levels)
unlocked_chassis, current_chassis, chassis_levels
loadout (3 weapon IDs)
unlocked_weapons, weapon_levels, evolved_weapons
unlocked_synergies, active_synergies
unlocked_copilots, current_copilot, current_copilot_2
bosses_defeated
celestial_inventory (material counts)
crafted_items (list of crafted recipe names)
equipped_devices
checkpoint_wave, difficulty, game_mode
drone_level
game_completed
campaign_progress, active_campaign, active_mission
run_history (best_wave, best_score, best_combo, total_runs, total_kills, total_deaths)
```

### Checkpoint System

- Checkpoints saved every 5 waves
- Resuming preserves all progression
- New Game starts from wave 1 with current upgrades
- Full reset option wipes all progress

---

## Visual & Audio Design

### Visual Style

- **"Clean Command" UI theme** with dark navy backgrounds and cyan/blue accents
- Proportional layout system scales to any display resolution
- Procedural 64x64 pixel art sprites with optional hand-drawn blueprint overrides
- Vignette overlay (soft edge darkening) for cinematic feel
- Fade transitions between all menu screens
- Dynamic parallax star background that shifts color with wave progression:
  - Waves 1-5: Deep blue stars
  - Waves 6-10: Teal tint
  - Waves 11-15: Purple tint
  - Waves 16-20: Red/crimson tint
  - Waves 21+: Gold tint
- Enemy visuals: armor rings (hexagonal for shields, corner brackets for armor), elite crowns, tier badges
- Boss visuals: multi-phase core colors, enrage ring, HP bar with phase markers

### Color Coding System

- Cyan: Player, UI borders
- Orange/Red: Enemies, explosive damage
- Green: Health, elemental damage
- Blue: Energy, shields
- Gold: Credits, ammo, elite enemies
- Purple: Bosses, void materials
- White: Text, hit flash

---

## Proposed Improvements

### 1. AUDIO SYSTEM (High Priority)

**The game currently has no sound.** Adding audio would dramatically increase engagement:
- **Music:** Layered adaptive soundtrack that intensifies with wave difficulty. Synthesizer-based sci-fi tracks with distinct themes per sector (Alpha=ambient, Omega=aggressive).
- **SFX:** Weapon fire (distinct per type), enemy death, boss roar, pickup collect, dash whoosh, shield hit, critical hit, combo tier announcements, wave start/end fanfares.
- **Implementation:** Use `pygame.mixer` with channel management. Load .ogg files for efficiency.

### 2. SCREEN SHAKE & JUICE (High Priority)

Add game feel through visual feedback:
- Screen shake on heavy hits, explosions, and boss phase transitions
- Hit-stop (1-2 frame pause) on critical kills and combo tiers
- Bullet impact particles (sparks for kinetic, arcs for energy, fire for explosive, mist for elemental)
- Bigger death explosions for elites and bosses

### 3. LEADERBOARD / HIGH SCORES (Medium Priority)

Currently `run_history` tracks best wave/score/combo but there is no visible leaderboard screen:
- Add a dedicated Stats/Records screen accessible from main menu
- Show top 10 personal runs with date, chassis, wave reached, score, difficulty
- Online leaderboard for competitive players (optional, web build compatible)

### 4. META-PROGRESSION CHALLENGES (Medium Priority)

Add long-term goals beyond campaign missions:
- **Achievements:** "Kill 1000 enemies," "Reach wave 50 with Ninja," "Clear wave without taking damage on Overkill," etc.
- **Mastery system:** Per-chassis mastery tracks (play hours, kills, boss kills per ship) that unlock cosmetic ship skins at milestones.
- **Daily/Weekly challenges:** Rotate a special challenge with bonus rewards (e.g., "Kinetic Only" or "No Dashing" modifiers).

### 5. WEAPON SYNERGY COMBOS (Medium Priority)

Reward players for using specific weapon combinations:
- Equipping Frost Ray + Railgun = "Shatter Combo" (frozen enemies take 3x kinetic)
- Equipping Gravity Bomb + Nuke = "Black Hole" (gravity pull + massive blast)
- Display combo names on loadout screen; provide small stat bonuses for discovered combos

### 6. ENDLESS MODE POST-GAME SCALING (Medium Priority)

After wave 200 (victory), add prestige mechanics:
- **New Game+:** Restart with bonus starting resources but enemies scale faster
- **Prestige tiers:** Each NG+ run grants a small permanent bonus (e.g., +2% all damage)
- **Leaderboard for highest NG+ cycle reached**

### 7. BOSS RUSH MODE (Low Priority)

A mode where players fight all 15 bosses back-to-back with limited resources:
- No exploration phases, just boss fights
- Start with a budget to buy weapons/upgrades before the gauntlet
- Time trial aspect with per-boss and total timer
- Separate leaderboard

### 8. VISUAL POLISH - PARTICLE SYSTEM (Medium Priority)

Replace simple circle/rect drawings with a proper particle system:
- Engine trails with animated flames
- Bullet trails (color-coded by damage type)
- Explosion debris with physics
- Shield break shatter effect
- Boss death cinematic with expanding shockwave
- Ambient space dust particles

### 9. TUTORIAL / ONBOARDING (Medium Priority)

The game has tremendous depth but no guided tutorial:
- Interactive first-run tutorial covering movement, shooting, dashing, weapon switching
- Tooltip system explaining damage types and armor on first encounter
- "Advisor" messages during early waves ("Tip: This enemy is SHIELDED -- use ENERGY weapons!")
- Contextual hints in menus (hovering over locked items shows how to unlock)

### 10. UI/UX IMPROVEMENTS (Medium Priority)

- **Minimap:** Small radar showing enemy positions, boss location, pickup locations
- **Damage numbers:** Floating damage numbers on enemies (already partially implemented with IMMUNE/WEAK)
- **Kill feed:** Side panel showing recent kills and credit earned
- **Quick-restart:** After game over, option to immediately restart with same loadout
- **Loadout presets:** Save/load named loadout configurations
- **Weapon comparison:** Side-by-side stat comparison when hovering weapons in armory

### 11. ENVIRONMENTAL HAZARDS (Low Priority)

Add variety to combat arenas:
- **Nebula zones:** Reduce visibility, energy weapons deal +50%
- **Asteroid belts:** Drifting obstacles that damage both player and enemies
- **Solar flares:** Periodic screen-wide damage pulse (must dash to avoid)
- **Black holes:** Gravity wells that pull everything toward center
- **Wormholes:** Teleport portals that enemies can use strategically

### 12. MULTIPLAYER / CO-OP (Low Priority, High Impact)

Local or online 2-player co-op:
- Split loadouts and shared resources
- Combo chains between both players for higher multipliers
- Revive mechanic (downed player can be rescued within 5 seconds)
- Boss encounters scaled for 2 players

### 13. ENEMY BEHAVIOR IMPROVEMENTS (Low Priority)

- **Formation AI:** Groups of enemies that maintain formation patterns (V-shape, pincer, encircle)
- **Dynamic difficulty (Director AI):** Invisible system that slightly adjusts spawn rates and enemy aggression based on player performance in real-time
- **Enemy callouts:** Brief text showing incoming wave composition before spawn ("WARNING: 3x Juggernauts incoming")

### 14. MOBILE / CONTROLLER SUPPORT (Low Priority)

- Touch controls with virtual joystick for mobile web build
- Full gamepad support (already using pygame, add joystick handling)
- Auto-aim assist for controller players

### 15. STORY / LORE EXPANSION (Low Priority)

The game has excellent flavor text but no narrative thread:
- Brief story beats between sectors (text + static art)
- Boss intro cinematics (text crawl with boss portrait)
- Pilot log entries unlocked by completing campaigns
- Hidden lore fragments in derelict exploration events

---

*Document generated from source code analysis. Reflects the complete state of Bit Blaster 2.0 as of March 2026.*
