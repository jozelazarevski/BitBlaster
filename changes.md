# Bit Blaster 2.0 - Change Log

All changes made by Claude across sessions.

---

## v2.6.0 - Pixel Art Sprite System

### New Features

#### Sprite-Based Rendering
- **New `sprites.py` module**: Generates all game sprites programmatically using pygame surfaces at startup.
- **9 unique chassis sprites** (48x48): Standard, Tank, Ninja, Vampire, Berserker, Sentinel, Wraith, Drone Commander, Titan. Each with distinct silhouette, color scheme, cockpit, and detail work.
- **8 enemy sprites**: Chaser (40x40), Sniper (36x36), Brute (64x64), Phantom (40x40), Aegis (58x58), Goliath (78x78), Tick (22x22), Swarmer (18x18). Scaled dynamically for elite variants.
- **5 boss sprites** (80x80): Sentinel (hexagonal shield), Ironclad (armored rectangle), Wraith Queen (ethereal crown), Hive Mind (organic hive cells), Overlord (crowned power core).
- **4 copilot sprites** (24x24): Vex (dark sniper drone), Mira (orange scavenger), Jax (silver shield sphere), Kael (dark hunter).
- **5 pickup sprites** (24x24): Health (green cross), Shield (blue diamond), Ammo (yellow bullet), Power (red lightning), Weapon (cyan star).
- **5 celestial material sprites** (20x20): Diamond-shaped crystals with faceted inner detail per material type.
- **4 bullet sprites** (12x12): One per damage type (Kinetic, Energy, Explosive, Elemental) + enemy bullet.
- **Object sprites**: 3 asteroid sizes, derelict ship, space mine, gravity well.

#### Engine Flame System
- Per-chassis engine flame data (position + color) replaces hardcoded per-type drawing.
- Animated procedural flame effects layered behind ship sprite.
- Engine colors match chassis theme (e.g. cyan for Standard, purple for Vampire, green for Ninja).

### Technical Changes
- Player ship drawing: ~90 lines of per-chassis polygon code replaced with sprite blit + data-driven engine flames.
- Enemy drawing: ~120 lines of per-type polygon code replaced with sprite scale/rotate/blit + fallback.
- Hit flash: sprites tinted white via `BLEND_RGB_ADD` when `hit_timer > 0`.
- Elite enemies: sprites scale to match 1.3x radius automatically.
- Phantom visibility: sprite hidden when cloaked, dim outline fallback.
- Tick pulsing: sprite scaled with sine wave.
- All sprite rendering has primitive-drawing fallback if sprite is missing.
- `save_all_sprites()` function to export all sprites as PNGs for external editing.

### Files Changed
- `sprites.py` (NEW): Sprite generation module. `init_sprites()`, `get_sprite(category, name)`, `save_all_sprites()`.
- `main.py`: Added `init_sprites()` call and import.
- `game_states.py`: Replaced player ship polygon drawing with sprite rendering. Added `get_sprite` import.
- `enemies.py`: Replaced Enemy/Boss/CelestialDrop/Pickup draw methods with sprite-based rendering.
- `copilots.py`: Copilot draw uses sprite with polygon fallback.

---

## v2.5.0 - Boss Progression, Workshop, Weapon Resistances, Ammo Scarcity, Objective FOMO

### New Features

#### Boss Progression System
- **5 unique boss types** appearing every 5 waves with unique armor, attacks, and summons:
  - **Sentinel** (Wave 5) - SHIELDED armor, summons phantoms. Unlocks Berserker chassis + Ion Repeater.
  - **Ironclad** (Wave 10) - ARMORED armor, summons brutes. Unlocks Wraith chassis + Mine Layer.
  - **Wraith Queen** (Wave 15) - UNARMORED, summons swarmers. Unlocks Drone Commander chassis + Acid Spitter.
  - **Hive Mind** (Wave 20) - SWARM armor, summons ticks. Unlocks Titan chassis + Nuke Silo.
  - **Overlord** (Wave 25) - Cycles armor type each phase, summons chasers.
- Boss HP doubled (200 base, up from 100) with per-type multipliers (1.0x to 4.0x).
- Bosses summon 1-3 minions periodically (more in later phases).
- After wave 25, bosses cycle with +50% HP per cycle.
- First-kill rewards: unlock chassis + weapon with splash announcement.
- Boss name, description, armor type, and health bar displayed in HUD.
- Boss-locked chassis shown in Garage as "DEFEAT [BOSS NAME]" in dark red.

#### Celestial Materials & Workshop
- **5 collectible celestial materials**: Neutronium, Plasma Shard, Void Dust, Cryo Core, Solar Ember.
- Materials drop from asteroids (30%), elite enemies (50%), bosses (2-4 guaranteed).
- CelestialDrop entity: diamond-shaped crystal with pulsing glow, 10-second lifetime, magnet-attracted.
- **Workshop menu** accessible from main menu with [F] key.
- **7 craftable recipes**: Plasma Shield, Cryo Barrier, Nova Cannon, Void Piercer, Neutron Hull, Ember Drive, Stellar Converter.
- Workshop shows material inventory, recipe costs, craft status (READY/LOCKED/CRAFTED).
- Material count displayed on main menu when > 0.

#### Weapon-Enemy Resistance System
- **Data-driven resistance matrix** (`ENEMY_RESISTANCES` in settings.py):
  - UNARMORED: all damage types deal 1.0x.
  - SHIELDED: immune to KINETIC/EXPLOSIVE (0x), weak to ENERGY (2x), ELEMENTAL 1.5x.
  - ARMORED: immune to KINETIC/ENERGY (0x), weak to EXPLOSIVE (2x), ELEMENTAL 1.5x.
  - SWARM: resists ENERGY/ELEMENTAL (0.5x), weak to KINETIC (1.5x) and EXPLOSIVE (2x).
- **Visual feedback**: "IMMUNE" gray text when 0x damage, "WEAK!" yellow text when 2x+ damage.
- **Armor indicator dots** on enemies: blue (SHIELDED), orange (ARMORED), green (SWARM).
- Replaced all hardcoded armor checks with data-driven lookups.

#### Objective FOMO System
- **2 new objectives**: "Kill 10 in 15s" (timed) and "80% accuracy".
- **Countdown timer bar** for timed objectives, pulses red < 25%, "LAST CHANCE!" warning.
- **Speed clear** shows live countdown timer.
- **Bonus multiplier decay**: starts 2.0x, decays to 1.0x. Early completion = more reward.
- **Streak counter**: +50cr per consecutive objective completion. "STREAK xN" in HUD.
- **"PERFECT WAVE"**: no damage + objective complete = 3x bonus with golden splash.

### Balance Changes
- **Removed automatic ammo refill between waves.** Ammo only from pickups, Thrift upgrade, and exploration events. Slot 0 always infinite ammo.

### Bug Fixes
- Fixed synergy effects (Splitter, Chain Lightning, Shrapnel, Thermite) only triggering on normal hits. Now fires on all hits including crits and weakness.
- Fixed stale `else` block and incorrect `return` in `apply_damage_logic`.

### Files Changed
- `settings.py`: Added `ENEMY_RESISTANCES`, `BOSS_TYPES`, `BOSS_LOCKED_CHASSIS`, `CELESTIAL_MATERIALS`, `WORKSHOP_RECIPES`. Updated `WAVE_OBJECTIVES` with `time_limit` field + 2 new objectives.
- `enemies.py`: Rewrote `Boss` class (type system, summoning, armor cycling). Added `CelestialDrop` class.
- `game_states.py`: Added `WorkshopState`. Updated `apply_damage_logic` to data-driven. Added celestial drops, boss unlocks, objective FOMO, GarageState boss-lock, armor dots, `[F] Workshop` menu nav.
- `main.py`: Added `WorkshopState` import/registration. Added `bosses_defeated`, `celestial_inventory`, `crafted_items` to save data with backward compat.

---

## v2.4.0 - Objective Splash, Bullet Glow, Chassis Passives, New Ships

### New Features
- Objective splash announcements (32px bold, bordered panel, scale-up animation).
- Enhanced bullet rendering: outer glow, colored body, white core, motion trails.
- Enhanced enemy bullet rendering: red glow, red body, bright core, red trail.
- Critical hit system: 10% chance, 3x damage, yellow "CRIT!" text, screen shake.
- Screen flash on elite and boss kills.
- Chassis passive abilities: Vampire lifesteal, Berserker low-HP scaling, Sentinel auto-shield regen, Drone Commander auto-drones.
- 6 new chassis: Vampire, Berserker, Sentinel, Wraith, Drone Commander, Titan.
- 6 new ultimates: Blood Nova, Rage Mode, Fortress, Phase Shift, Swarm Strike, Orbital Cannon.
- GarageState scrolling with UP/DOWN for 9 chassis.
- Generic ship drawing for new chassis types.

### Bug Fixes
- Fixed shield pickup having no visible effect (added shield_timer with visible bubble + HUD bar).
- Fixed objective not being set on wave 1.
- Fixed submenu text readability (all menus updated to bold 18-22px fonts with brighter colors).

### Balance Changes
- Added detailed descriptions to all 20 weapons.

### Files Changed
- `settings.py`: Added 6 new chassis with desc fields. Updated all 20 weapon descriptions.
- `game_states.py`: Shield system, objective splash, bullet rendering, chassis passives, new ults, submenu fonts, GarageState scrolling.

---

## v2.3.0 - Wave Variety Systems

### New Features
- 8 wave types with themed enemy compositions (Standard, Swarm, Heavy, Phantom, Sniper, Armored, Rush, Mixed).
- 7 wave modifiers with random per-wave mutations (Overdrive, Shielded, Regenerating, Dense, Volatile, Sensor Jam, Bounty).
- Elite enemies: 8% spawn chance wave 4+, 3x HP, 1.15x speed, 1.3x radius, gold ring, guaranteed drop.
- Combo/kill streak system: 5 tiers from Triple Kill (3, 1.5x) to Godlike (20, 6x).
- Per-wave objectives with bonus credits and scraps.
- 7 exploration events with unique spawns (asteroid_field, supply_drop, data_cache, scrap_storm, derelict_fleet, rest_stop, shop_beacon).
- Space hazards: SpaceMine (proximity explosive), GravityWell (pulls player off course).

### Files Changed
- `settings.py`: Added `WAVE_TYPES`, `WAVE_MODIFIERS`, `COMBO_TIERS`, `WAVE_OBJECTIVES`, `EXPLORE_EVENTS`, `ELITE_CHANCE`, `ELITE_MULT`.
- `enemies.py`: Added `enemy_type` and `is_elite` params to `Enemy.__init__`. Elite visuals.
- `game_states.py`: Wave selection, modifier effects, combo tracking, objective system, explore events, HUD additions.

---

## v2.2.0 - Armory, Exploration, Pickups

### New Features
- Weapon shop (Armory): buy and upgrade 20 weapons with credits.
- Exploration phase between waves: asteroids (mine for scraps), derelicts (salvage for loot).
- Pickups: health, shield, ammo, power (2x dmg), weapon drops mid-combat.
- Wave progress bar in HUD.
- Chassis-specific ship graphics (Standard fighter, Tank gunship, Ninja stealth).
- Phase Laser beam weapon with raycast and glow.

### Files Changed
- `settings.py`: Added `WEAPONS` dict (20 weapons), `WEAPON_UPGRADE_COST`, `WEAPON_MAX_LEVEL`.
- `enemies.py`: Added `Asteroid`, `Derelict`, `Pickup` classes.
- `game_states.py`: Added `ArmoryState`, exploration phase, pickup collection, laser beam rendering.
- `main.py`: Added `ARMORY` state, `unlocked_weapons`/`weapon_levels` save fields.

---

## v2.1.0 - Co-Pilots & Blueprints

### New Features
- 4 co-pilot companions (Vex auto-target, Mira scrap bonus, Jax bullet shield, Kael boss hunter).
- 10 blueprint synergies craftable from scraps and data cores.
- Permanent upgrade system (10 upgrades: health, speed, dash, ammo, magnet, scrapper, hardlight, thrift, overcharge, bargain).

### Blueprints Implemented
| Blueprint       | Effect |
|-----------------|--------|
| Overclock       | Fire rate +20% for all weapons |
| Heavy Caliber   | Dmg +50%, Bullet Spd -30% |
| Vampirism       | 1% chance to heal 1 HP on kill |
| Splitter        | Kinetic bullets fragment on hit |
| Chain Lightning | Energy weapons arc to new targets |
| Shrapnel        | Explosives spawn mini-bombs |
| Thermite        | Elemental weapons apply burn |
| Nanobots        | Regen 1 HP every 60 seconds |
| Engine Trail    | Dashing drops fire pools |
| Last Stand      | Ignore lethal damage once per run |

### Files Changed
- `copilots.py`: CoPilot class with Vex, Mira, Jax, Kael implementations.
- `game_states.py`: Co-pilot logic, blueprint effects, perm upgrade shop.

---

## v2.0.0 - Initial Release

### Features
- Top-down space shooter with state machine architecture (MENU, DIFFICULTY, SHOP, GARAGE, COPILOTS, LOADOUT, LAB, PLAYING, GAME_OVER).
- 8 enemy types with AI behavior (chasers, snipers, brutes, phantoms, aegis, goliaths, ticks, swarmers).
- 3-phase boss on every 5th wave.
- 3 difficulty levels (Recon, Strike, Overkill).
- 3 chassis (Standard, Tank, Ninja) with unique stats and ultimates.
- 20 weapons across 4 damage types (Kinetic, Energy, Explosive, Elemental).
- Save/load system with JSON (`bit_blaster_save.json`).
- CRT scanline visual effect.
- Parallax star background.
- Dash mechanic with cooldown.
- 3 weapon slots (slot 0 infinite ammo).

### Earlier Fixes (pre-versioning)
- Added `SHIELD_COLOR` constant (was missing, caused runtime error).
- Kael copilot boss damage: +50% multiplier in `apply_damage_logic`.
- Thrift blueprint ammo drop: 15% chance for +10 ammo on kill.
- Magnetism: scrap drops move toward player within range.
- Arc Emitter targeting: fixed to target closest enemy.
- Lightning line cleanup: visual lines removed in `update()` to prevent memory leak.
- Ammo refill on wave clear (later removed in v2.5.0).
- Dynamic tension passive recovery toward baseline.
- LoadoutState backward cycling with Shift+1/2/3.

---

## Notes
- Save file: `bit_blaster_save.json`
- All code in 6 files: `main.py`, `settings.py`, `game_states.py`, `enemies.py`, `copilots.py`, `ui_renderer.py`
