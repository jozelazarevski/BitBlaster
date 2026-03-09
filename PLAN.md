# Game Plan: Weapon Combos + Ship-Gated Progression

## Core Design Goals
1. **Teach weapon combos** - Players learn to combine weapons (freeze + plasma, burn + explosive, etc.)
2. **Force ship diversity** - Cannot finish the 200-wave game with one ship; each ship has its sector/role
3. **Reward experimentation** - Switching weapons and ships feels rewarding, not punishing

---

## FEATURE 1: Combat Sectors (expand existing SECTOR_THEMES)

Currently sectors are cosmetic only (5 waves, cycling background colors). Expand to **8 major sectors of 25 waves each**, each with a **dominant enemy armor type** that makes the wrong loadout painful.

### Sector Definitions (settings.py)

| Sector | Waves | Name | Dominant Armor | Best Damage Type | Theme |
|--------|-------|------|---------------|-----------------|-------|
| 1 | 1-25 | Frontier Space | Mixed (learn all) | Any | Tutorial zone |
| 2 | 26-50 | Shield Nebula | 65% SHIELDED | ENERGY | Blue/cyan tint |
| 3 | 51-75 | Iron Bastion | 65% ARMORED | EXPLOSIVE | Orange/red tint |
| 4 | 76-100 | Swarm Depths | 65% SWARM | KINETIC/EXPLOSIVE | Green tint |
| 5 | 101-125 | Void Corruption | 65% SHIELDED + ARMORED mixed | ELEMENTAL | Purple tint |
| 6 | 126-150 | Chaos Rift | All types equally | Diverse loadout | White/multi tint |
| 7 | 151-175 | Gauntlet | Cycling per wave | Adapt fast | Red tint |
| 8 | 176-200 | Final Frontier | All types + hard modifiers | Everything | Gold tint |

### Implementation
- New `COMBAT_SECTORS` dict in settings.py with `armor_bias` weights per sector
- Modify enemy spawn logic (playing_state.py ~line 1583): after choosing enemy type via WAVE_TYPES weights, **re-roll armor** based on sector's `armor_bias` percentage
- Keep existing SECTOR_THEMES for visuals but align them to 25-wave sectors instead of 5-wave cycles
- Wave intro banner shows sector name + "DOMINANT: SHIELDED" warning
- Sector transition splash at waves 26, 51, 76, 101, 126, 151, 176

---

## FEATURE 2: Ship Fatigue / Rotation System

After using a ship for one full sector (25 waves), it enters **"Maintenance Cooldown"** for the next sector. Forces owning 2+ ships minimum, ideally 3-4 for comfortable rotation.

### Mechanics
- `ship_cooldowns` dict in save_data: `{"Standard": 0, "Tank": 12, ...}` (waves remaining)
- When a sector ends (wave 25, 50, 75...), current ship gets cooldown = 25 waves
- Cooldown ticks down 1 per wave regardless of which ship is active
- At sector boundary: forced return to menu with "SHIP ROTATION" screen
  - Shows current ship grayed out with "MAINTENANCE: 25 waves"
  - Must pick a different ship (that's not on cooldown)
  - If player only owns 1 ship: give them a free loaner "Rental Standard" for 1 sector with warning to buy more ships
- Garage shows cooldown badges on ships: "READY" (green) or "COOLDOWN: Xw" (orange)

### Save Data
- `save_data["ship_cooldowns"]`: dict mapping chassis name to remaining cooldown waves
- Decremented in wave transition code
- Reset to 0 when countdown reaches 0

---

## FEATURE 3: Weapon Combo System (Tactical Combos)

Define specific **2-weapon combos** that trigger bonus effects when used together against enemies. This teaches players to think about loadout synergies.

### Combo Definitions (settings.py: TACTICAL_COMBOS dict)

| Combo Name | Trigger | Effect | Floating Text |
|-----------|---------|--------|---------------|
| SHATTER | Hit frozen enemy with any damage | 2x damage + ice particle burst | "SHATTER!" (cyan) |
| DETONATION | Hit burning enemy with EXPLOSIVE | AoE chain explosion (60px) | "DETONATION!" (orange) |
| MELTDOWN | Hit frozen enemy with ENERGY | Instant kill if <30% HP, else 3x | "MELTDOWN!" (blue-white) |
| HEMORRHAGE | Hit poisoned enemy with KINETIC | +1 damage per poison stack | "HEMORRHAGE!" (green-red) |
| OVERLOAD | Hit slowed/EMP'd enemy with ENERGY | 2s stun + 2x damage | "OVERLOAD!" (yellow) |
| CORRODE | Hit burning enemy with ELEMENTAL | Defense shred: remove armor type for 5s | "CORRODE!" (dark green) |

### Implementation
- In `apply_damage_logic` (playing_state.py): after calculating base damage, check enemy status effects (frozen, burning, poisoned, slowed) against incoming bullet damage type
- If combo condition met: apply bonus, show combo floating text, screen flash, track in `_combo_discovery` set
- First-time combo discovery: large celebration text "NEW COMBO DISCOVERED: SHATTER!" + add to guide
- `save_data["discovered_combos"]`: list of discovered combo names (persists across runs)

### Cryo-Caster becomes KEY weapon
- Cryo-Caster (ID 16, 800cr, ELEMENTAL) freezes enemies
- Frozen enemies are vulnerable to SHATTER (any weapon) or MELTDOWN (energy)
- This creates a natural **freeze + kill** loop that teaches combo thinking
- Similarly: Napalm Launcher burns, Venom Spike poisons, Ion Disruptor slows

---

## FEATURE 4: Sector Loadout Advisor

At the start of each sector (wave intro for first wave of sector), show a **"SECTOR INTEL"** panel:

### Content
- "SECTOR 2: SHIELD NEBULA"
- "DOMINANT THREAT: SHIELDED ENEMIES"
- "RECOMMENDED: ENERGY weapons (Tesla Coil, Phase Laser, Guardian Ray)"
- "TIP: Freeze with Cryo-Caster, then finish with Energy for MELTDOWN combo"
- "SHIP BONUS: Wraith, Sentinel, Standard get +25% damage this sector"

### Implementation
- New overlay during wave_announce_timer for first wave of each sector
- Pulls data from COMBAT_SECTORS dict
- Shows recommended weapons (filter WEAPONS by matching damage type)
- Shows which chassis have matching infinity weapons

---

## FEATURE 5: Ship Sector Affinity Bonuses

Each chassis has a **preferred sector** where it gets +25% all damage. In non-preferred sectors, no penalty (just no bonus). This makes the "right" ship feel powerful without making the "wrong" ship impossible.

### Affinity Table (settings.py: add to CHASSIS dict)

| Chassis | Infinity Weapon Type | Strong Sector | Why |
|---------|---------------------|---------------|-----|
| Standard | ENERGY | Shield Nebula (S2) | Pulse Blaster vs shields |
| Tank | EXPLOSIVE | Iron Bastion (S3) | Heavy Cannon vs armor |
| Ninja | KINETIC | Swarm Depths (S4) | Twin Needles vs swarms |
| Vampire | ELEMENTAL | Void Corruption (S5) | Soul Siphon sustain |
| Berserker | KINETIC | Swarm Depths (S4) | Fury Chain AoE |
| Sentinel | ENERGY | Shield Nebula (S2) | Guardian Ray sustained |
| Wraith | ENERGY | Shield Nebula (S2) | Phase Bolt pierce |
| Drone Commander | ENERGY | Chaos Rift (S6) | Command Pulse versatile |
| Titan | EXPLOSIVE | Iron Bastion (S3) | Siege Mortar |

- +25% all damage when chassis affinity matches current sector
- Shown as "SECTOR BONUS: +25% DMG" badge in HUD when active
- Advanced chassis (Phantom, Harbinger, etc.) get affinities for later sectors

---

## FEATURE 6: Tactical Hints System

First-time contextual tips that teach through gameplay:

| Trigger | Hint Text | Shows Once |
|---------|-----------|------------|
| Player hits IMMUNE for first time | "IMMUNE! This enemy resists your weapon type. Try ENERGY against SHIELDED!" | Yes |
| Player hits WEAK for first time | "WEAK! You found the right damage type! Keep exploiting weaknesses." | Yes |
| Player triggers first combo | "COMBO DISCOVERED! Combine status effects with damage for massive bonuses." | Yes |
| Player enters sector 2+ for first time | Full sector intel panel (Feature 4) | Per sector |
| Player's ship on cooldown | "Your ship needs maintenance. Pick a different ship for this sector!" | Yes |
| 3+ enemies frozen on screen | "Multiple enemies frozen! AoE weapons deal bonus damage to frozen targets." | Yes |

- Stored in `save_data["hints_shown"]`: set of hint IDs
- Rendered as top-center banner, 4-second display, semi-transparent background

---

## FEATURE 7: Guide Page - "Weapon Combos & Sectors"

Add page 6 to GuideState:

### Content
- **Damage Type Chart**: Visual grid showing KINETIC/ENERGY/EXPLOSIVE/ELEMENTAL vs UNARMORED/SHIELDED/ARMORED/SWARM with color-coded multipliers
- **Tactical Combos**: List all 6 combos with trigger condition + effect
- **Sector Overview**: 8-sector table with dominant armor type and recommended ships
- **Ship Rotation**: Explain maintenance cooldown system
- **Pro Tips**: "Always bring 1 status weapon (Cryo/Napalm/Venom) + 1 damage weapon matching the sector"

---

## Implementation Order

### Step 1: COMBAT_SECTORS dict + armor bias spawning (settings.py + playing_state.py)
- Define 8 sectors with armor_bias weights
- Modify enemy spawn to apply sector armor override
- Update SECTOR_THEMES to 25-wave sectors (keep as visual layer)
- Sector name in wave intro banner

### Step 2: Tactical Combos system (settings.py + playing_state.py)
- Define TACTICAL_COMBOS dict
- Add combo detection in apply_damage_logic
- Floating text + screen flash for combos
- Track discovered combos in save_data

### Step 3: Ship Fatigue/Rotation (settings.py + playing_state.py + menu_states.py)
- Add ship_cooldowns to save_data
- Sector boundary forces ship switch
- Garage shows cooldown badges
- Ship rotation screen at sector transitions

### Step 4: Sector Loadout Advisor (playing_state.py)
- Sector intel overlay at first wave of each sector
- Recommended weapons + ships display

### Step 5: Ship Sector Affinity Bonuses (settings.py + playing_state.py)
- Add "sector_affinity" to CHASSIS dict
- Apply +25% damage in matching sector
- HUD badge when bonus active

### Step 6: Tactical Hints (playing_state.py + main.py)
- Hint trigger system
- save_data persistence
- Banner rendering

### Step 7: Guide page + GAMEPLAY_SYSTEMS.md (menu_states.py + docs)
- New guide page with combo chart, sector table
- Full documentation update

---

## What This Achieves

1. **Can't finish with 1 ship**: Ship cooldown forces rotation every 25 waves. Need minimum 2 ships, ideally 4+.
2. **Teaches weapon combos**: Tactical Combos reward freeze+kill, burn+explode patterns. First discovery celebrated.
3. **Each ship has its place**: Sector affinity gives +25% damage when using the right ship in the right sector.
4. **Enforces research/buying**: Need multiple upgraded ships + diverse weapon types to handle all 8 sectors.
5. **Organic learning**: Hints teach on first encounter, sector intel previews threats, guide provides reference.
