# -*- coding: utf-8 -*-
"""
Bit Blaster 2.0 - Research Lab
300 research elements organized into 17 categories with tier-based progression.
Each element connects to existing game systems (weapons, chassis, enemies, etc.)

Once researched, Tier 1-2 items are permanently active.
Tier 3-4 items require mod slots to equip (strategic loadout choices).
"""

# Filter categories for the Lab UI (CHASSIS/MASTERY/EXOTIC removed — items redistributed)
LAB_FILTER_TABS = [
    "ALL", "KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL",
    "COMBAT", "DEFENSE", "MOBILITY", "DRONE", "ULTIMATE",
    "ECONOMY", "SURVIVAL", "SUPPORT",
]

# Short labels for tab display
LAB_TAB_SHORT = {
    "ALL": "ALL", "KINETIC": "KIN", "ENERGY": "ENR", "EXPLOSIVE": "EXP",
    "ELEMENTAL": "ELE", "COMBAT": "CMB", "DEFENSE": "DEF", "MOBILITY": "MOB",
    "DRONE": "DRN", "ULTIMATE": "ULT", "ECONOMY": "ECO", "SURVIVAL": "SRV",
    "SUPPORT": "SUP",
}

# Color per category
LAB_TAG_COLORS = {
    "KINETIC":   (255, 255, 200), "ENERGY":    (0, 150, 255),
    "EXPLOSIVE": (255, 100, 0),   "ELEMENTAL": (50, 255, 100),
    "COMBAT":    (255, 120, 40),  "DEFENSE":   (100, 200, 255),
    "MOBILITY":  (200, 255, 100), "DRONE":     (255, 220, 100),
    "ULTIMATE":  (200, 50, 255),  "ECONOMY":   (255, 210, 80),
    "SURVIVAL":  (100, 255, 180), "SUPPORT":   (200, 120, 255),
}

# Super-groups for WEAPONS tab (weapon-type categories)
WEAPON_SUPER_GROUPS = {
    "ARSENAL":  {"color": (255, 200, 100), "cats": ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"]},
    "COMBAT":   {"color": (255, 120, 40),  "cats": ["COMBAT"]},
}
WEAPON_SUPER_GROUP_ORDER = ["ARSENAL", "COMBAT"]

# Super-groups for CHASSIS tab (ship component categories)
CHASSIS_SUPER_GROUPS = {
    "HULL":     {"color": (100, 200, 255), "cats": ["DEFENSE", "SURVIVAL", "MOBILITY"]},
    "SYSTEMS":  {"color": (200, 180, 255), "cats": ["DRONE", "ULTIMATE", "SUPPORT", "ECONOMY"]},
}
CHASSIS_SUPER_GROUP_ORDER = ["HULL", "SYSTEMS"]

# Legacy super-groups kept for RESEARCH tab (no longer used — RESEARCH tab removed)
LAB_SUPER_GROUPS = {
    "COMBAT":   {"color": (255, 80, 80),   "cats": ["COMBAT", "DEFENSE", "MOBILITY", "DRONE", "ULTIMATE"]},
    "SUPPORT":  {"color": (100, 255, 180), "cats": ["ECONOMY", "SURVIVAL", "SUPPORT"]},
}
LAB_SUPER_GROUP_ORDER = ["COMBAT", "SUPPORT"]

# ===================================================================
# 300 RESEARCH ELEMENTS
# Fields: scrap, cores, tag, tier, slot (requires mod slot?), desc, prereq
# ===================================================================

RESEARCH_LAB = {
    # =================================================================
    # KINETIC (20 items) - Kinetic weapon enhancements
    # =================================================================
    # -- Tier 1 --
    "Rifled Barrels": {
        "scrap": 100, "cores": 1, "tag": "KINETIC", "tier": 1, "slot": False,
        "desc": "Precision-machined barrel grooves. All KINETIC weapons +8% damage.",
        "prereq": None},
    "Tungsten Tips": {
        "scrap": 120, "cores": 1, "tag": "KINETIC", "tier": 1, "slot": False,
        "desc": "Dense metal projectile cores. KINETIC bullets +15% velocity.",
        "prereq": None},
    "Extended Magazine": {
        "scrap": 100, "cores": 1, "tag": "KINETIC", "tier": 1, "slot": False,
        "desc": "Wider ammo feed. Railgun, Shotgun, Ricochet Disc +10 max ammo.",
        "prereq": None},
    "Stabilized Recoil": {
        "scrap": 130, "cores": 1, "tag": "KINETIC", "tier": 1, "slot": False,
        "desc": "Gyroscopic dampeners. KINETIC accuracy +12%.",
        "prereq": None},
    "Hardened Slugs": {
        "scrap": 140, "cores": 1, "tag": "KINETIC", "tier": 1, "slot": False,
        "desc": "Reinforced round casing. KINETIC weapons deal +20% to ARMORED.",
        "prereq": None},
    # -- Tier 2 --
    "Hollow Points": {
        "scrap": 250, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Expanding projectiles tear through soft targets. +25% vs UNARMORED.",
        "prereq": "Rifled Barrels"},
    "Fragmentation Tips": {
        "scrap": 280, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Rounds shatter on impact. Shotgun pellets +2 per blast.",
        "prereq": "Tungsten Tips"},
    "Magnetic Accelerator": {
        "scrap": 300, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Coilgun upgrade. Railgun damage +30%, penetrates +1 target.",
        "prereq": "Hardened Slugs"},
    "Ricochet Enhancement": {
        "scrap": 260, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Smart-bounce algorithms. Ricochet Disc gains +3 bounces.",
        "prereq": "Stabilized Recoil"},
    "Armor Piercing Core": {
        "scrap": 300, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Depleted alloy tips. KINETIC ignore 25% of enemy armor rating.",
        "prereq": "Hardened Slugs"},
    "Rapid Loader": {
        "scrap": 240, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Autoloader mechanism. KINETIC fire rate +15%.",
        "prereq": "Extended Magazine"},
    # -- Tier 3 --
    "Splitter Rounds": {
        "scrap": 450, "cores": 3, "mats": {"Neutronium": 1}, "tag": "KINETIC", "tier": 3, "slot": True,
        "desc": "Fragmentation payload. KINETIC bullets shatter into 3 shards on impact.",
        "prereq": "Fragmentation Tips"},
    "Railgun Overdrive": {
        "scrap": 500, "cores": 4, "mats": {"Neutronium": 1}, "tag": "KINETIC", "tier": 3, "slot": True,
        "desc": "Overclocked capacitors. Railgun fires twice per shot, -50% ammo cost.",
        "prereq": "Magnetic Accelerator"},
    "Piercing Rounds": {
        "scrap": 450, "cores": 3, "mats": {"Neutronium": 1}, "tag": "KINETIC", "tier": 3, "slot": True,
        "desc": "Depleted uranium tips. All KINETIC rounds punch through +1 enemy.",
        "prereq": "Armor Piercing Core"},
    # -- Tier 4 --
    "Kinetic Storm": {
        "scrap": 800, "cores": 6, "mats": {"Neutronium": 2}, "tag": "KINETIC", "tier": 4, "slot": True,
        "desc": "Mass driver array. Every 5th KINETIC kill fires a free Railgun shot.",
        "prereq": "Railgun Overdrive"},
    "Gatling Supremacy": {
        "scrap": 750, "cores": 5, "mats": {"Neutronium": 2}, "tag": "KINETIC", "tier": 4, "slot": True,
        "desc": "Gatling Turret duration permanent until destroyed. +50% turret HP.",
        "prereq": "Rapid Loader"},

    # =================================================================
    # ENERGY (20 items) - Energy weapon enhancements
    # =================================================================
    # -- Tier 1 --
    "Focused Emitters": {
        "scrap": 100, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Tighter beam focus. All ENERGY weapons +8% damage.",
        "prereq": None},
    "Capacitor Banks": {
        "scrap": 120, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Faster energy cycling. ENERGY fire rate +10%.",
        "prereq": None},
    "Shield Bypass": {
        "scrap": 140, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Modulated frequencies. ENERGY deals +15% to SHIELDED enemies.",
        "prereq": None},
    "Plasma Conduits": {
        "scrap": 110, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Superheated plasma channels. ENERGY bullet velocity +20%.",
        "prereq": None},
    "Beam Stabilizer": {
        "scrap": 130, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Phase-locked optics. Phase Laser and Tesla Coil +12% accuracy.",
        "prereq": None},
    # -- Tier 2 --
    "Overloaded Capacitors": {
        "scrap": 260, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Dangerous power surge. ENERGY weapons +20% damage, +5% overheat.",
        "prereq": "Capacitor Banks"},
    "Chain Conductor": {
        "scrap": 300, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Tesla relay array. Tesla Coil chains to +2 extra targets.",
        "prereq": "Beam Stabilizer"},
    "Photon Amplifier": {
        "scrap": 280, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Light amplification matrix. Phase Laser width +40%.",
        "prereq": "Focused Emitters"},
    "Ion Cascade": {
        "scrap": 290, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Cascading disruption. Ion Disruptor stun spreads to 2 nearby enemies.",
        "prereq": "Shield Bypass"},
    "Plasma Ignition": {
        "scrap": 270, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Superheated plasma coating. Plasma Caster bounces +2, applies burn.",
        "prereq": "Plasma Conduits"},
    "Energy Recycler": {
        "scrap": 240, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Waste heat converter. ENERGY kills refund 5% ammo.",
        "prereq": "Capacitor Banks"},
    # -- Tier 3 --
    "Chain Lightning": {
        "scrap": 500, "cores": 3, "mats": {"Plasma Shard": 1}, "tag": "ENERGY", "tier": 3, "slot": True,
        "desc": "Tesla relay network. ENERGY hits arc electricity to 3 nearby enemies.",
        "prereq": "Chain Conductor"},
    "Quantum Beam": {
        "scrap": 550, "cores": 4, "mats": {"Plasma Shard": 1}, "tag": "ENERGY", "tier": 3, "slot": True,
        "desc": "Phase-shifted beam. Phase Laser ignores all armor types entirely.",
        "prereq": "Photon Amplifier"},
    "EMP Surge": {
        "scrap": 500, "cores": 3, "mats": {"Plasma Shard": 1}, "tag": "ENERGY", "tier": 3, "slot": True,
        "desc": "Electromagnetic discharge. ENERGY kills release a stun shockwave (1s).",
        "prereq": "Ion Cascade"},
    # -- Tier 4 --
    "Stellar Beam": {
        "scrap": 850, "cores": 6, "mats": {"Plasma Shard": 2}, "tag": "ENERGY", "tier": 4, "slot": True,
        "desc": "Solar-focused death ray. Phase Laser damage triples after 2s of contact.",
        "prereq": "Quantum Beam"},
    "Tesla Dominion": {
        "scrap": 800, "cores": 5, "mats": {"Plasma Shard": 2}, "tag": "ENERGY", "tier": 4, "slot": True,
        "desc": "Lightning field generator. Tesla Coil chains to ALL enemies within 400px.",
        "prereq": "Chain Lightning"},

    # =================================================================
    # EXPLOSIVE (20 items) - Explosive weapon enhancements
    # =================================================================
    # -- Tier 1 --
    "Blast Compound": {
        "scrap": 100, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Enhanced detonation mix. All EXPLOSIVE weapons +8% damage.",
        "prereq": None},
    "Expanded Warheads": {
        "scrap": 120, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Wider fragmentation pattern. EXPLOSIVE blast radius +15%.",
        "prereq": None},
    "Guided Fins": {
        "scrap": 130, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Stabilization fins. Missile Pod tracking accuracy +25%.",
        "prereq": None},
    "Shaped Charges": {
        "scrap": 140, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Directional blast. EXPLOSIVE deals +20% to ARMORED targets.",
        "prereq": None},
    "Quick Fuse": {
        "scrap": 110, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Faster detonation timer. EXPLOSIVE fire rate +10%.",
        "prereq": None},
    # -- Tier 2 --
    "Cluster Payload": {
        "scrap": 280, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Sub-munition dispensers. Cluster Bomb splits into +3 extra bomblets.",
        "prereq": "Expanded Warheads"},
    "Homing Warheads": {
        "scrap": 300, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Smart guidance AI. Missile Pod fires +2 missiles, tracks 30% faster.",
        "prereq": "Guided Fins"},
    "Napalm Gel": {
        "scrap": 270, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Sticky incendiary agent. Napalm pools last 2x longer, +25% burn.",
        "prereq": "Blast Compound"},
    "Chain Detonation": {
        "scrap": 290, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Sympathetic explosions. EXPLOSIVE kills have 30% chance to chain.",
        "prereq": "Quick Fuse"},
    "Gravity Well Charge": {
        "scrap": 300, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Enhanced singularity. Gravity Bomb pull radius +50%, hold time +1s.",
        "prereq": "Shaped Charges"},
    "Flak Barrage": {
        "scrap": 260, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Rapid-cycle flak system. Flak Cannon burst count +2 rounds.",
        "prereq": "Quick Fuse"},
    # -- Tier 3 --
    "Shrapnel Storm": {
        "scrap": 500, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "EXPLOSIVE", "tier": 3, "slot": True,
        "desc": "Submunition overload. EXPLOSIVE kills spawn 4 seeking mini-bombs.",
        "prereq": "Chain Detonation"},
    "Thermobaric Warheads": {
        "scrap": 550, "cores": 4, "mats": {"Solar Ember": 1}, "tag": "EXPLOSIVE", "tier": 3, "slot": True,
        "desc": "Fuel-air explosive mix. Nuke blast radius +100px, ignites survivors.",
        "prereq": "Napalm Gel"},
    "Proximity Fuse": {
        "scrap": 480, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "EXPLOSIVE", "tier": 3, "slot": True,
        "desc": "Smart detonation circuits. EXPLOSIVE rounds auto-detonate near targets.",
        "prereq": "Cluster Payload"},
    # -- Tier 4 --
    "Antimatter Payload": {
        "scrap": 900, "cores": 7, "mats": {"Solar Ember": 2}, "tag": "EXPLOSIVE", "tier": 4, "slot": True,
        "desc": "Annihilation warheads. Nuke damage x2, vaporizes asteroids instantly.",
        "prereq": "Thermobaric Warheads"},
    "Carpet Bombing": {
        "scrap": 800, "cores": 5, "mats": {"Solar Ember": 2}, "tag": "EXPLOSIVE", "tier": 4, "slot": True,
        "desc": "Saturation fire protocol. Missile Pod fires 8 missiles in wide spread.",
        "prereq": "Homing Warheads"},

    # =================================================================
    # ELEMENTAL (20 items) - Elemental weapon enhancements
    # =================================================================
    # -- Tier 1 --
    "Reactive Coating": {
        "scrap": 100, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Chemical enhancement layer. All ELEMENTAL weapons +8% damage.",
        "prereq": None},
    "Freeze Compound": {
        "scrap": 120, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Sub-zero crystalline agent. Cryo-Caster freeze duration +0.5s.",
        "prereq": None},
    "Acid Catalyst": {
        "scrap": 110, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Enhanced corrosive compound. Acid Pool damage tick +20%.",
        "prereq": None},
    "Nanite Seeds": {
        "scrap": 130, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Self-replicating starter culture. Nanite Swarm grows 15% faster.",
        "prereq": None},
    "Toxin Amplifier": {
        "scrap": 140, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Concentrated reagents. ELEMENTAL deals +15% to SWARM armor.",
        "prereq": None},
    # -- Tier 2 --
    "Deep Freeze": {
        "scrap": 280, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Absolute zero approach. Frozen enemies take +50% from ALL sources.",
        "prereq": "Freeze Compound"},
    "Plague Vector": {
        "scrap": 290, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Contagion spreader. Nanite Swarm jumps to +2 nearby on kill.",
        "prereq": "Nanite Seeds"},
    "Acid Rain": {
        "scrap": 270, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Aerosolized corrosive. Acid Pool radius +40%, falls from above.",
        "prereq": "Acid Catalyst"},
    "Thermite Coating": {
        "scrap": 300, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Incendiary compound. ELEMENTAL hits apply 3s burn (2 dmg/tick).",
        "prereq": "Reactive Coating"},
    "Frost Chain": {
        "scrap": 280, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Cascading freeze. Frost Ray freeze spreads to 2 nearby enemies.",
        "prereq": "Deep Freeze"},
    "Bio-Corrosion": {
        "scrap": 260, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Organic acid eats shields. ELEMENTAL ignores 30% of SHIELDED armor.",
        "prereq": "Toxin Amplifier"},
    # -- Tier 3 --
    "Absolute Zero": {
        "scrap": 500, "cores": 3, "mats": {"Cryo Core": 1}, "tag": "ELEMENTAL", "tier": 3, "slot": True,
        "desc": "Cryo singularity. Cryo-Caster instant-freezes; frozen enemies shatter on death.",
        "prereq": "Frost Chain"},
    "Pandemic": {
        "scrap": 520, "cores": 4, "mats": {"Cryo Core": 1}, "tag": "ELEMENTAL", "tier": 3, "slot": True,
        "desc": "Unstoppable plague. Nanite Swarm never decays, persists between waves.",
        "prereq": "Plague Vector"},
    "Acid Pools": {
        "scrap": 480, "cores": 3, "mats": {"Cryo Core": 1}, "tag": "ELEMENTAL", "tier": 3, "slot": True,
        "desc": "Corrosive residue. ELEMENTAL kills leave dissolving acid (3s, 150px).",
        "prereq": "Acid Rain"},
    # -- Tier 4 --
    "Elemental Mastery": {
        "scrap": 850, "cores": 6, "mats": {"Cryo Core": 2}, "tag": "ELEMENTAL", "tier": 4, "slot": True,
        "desc": "All elements combined. ELEMENTAL weapons apply freeze+burn+acid simultaneously.",
        "prereq": "Absolute Zero"},
    "Primal Storm": {
        "scrap": 900, "cores": 7, "mats": {"Cryo Core": 2}, "tag": "ELEMENTAL", "tier": 4, "slot": True,
        "desc": "Lightning Chain arcs to 12 targets and applies random elemental effect each.",
        "prereq": "Pandemic"},

    # =================================================================
    # OFFENSE (22 items) - General damage, crit, fire rate
    # =================================================================
    # -- Tier 1 --
    "Sharpened Sights": {
        "scrap": 100, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Calibrated targeting optics. All weapons +5% accuracy.",
        "prereq": None},
    "Power Coupling": {
        "scrap": 120, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Enhanced power distribution. All weapons +5% damage.",
        "prereq": None},
    "Quick Draw": {
        "scrap": 110, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Faster weapon swap servos. Weapon switch speed +30%.",
        "prereq": None},
    "Critical Eye": {
        "scrap": 130, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Weak point scanner. Critical hit chance +3%.",
        "prereq": None},
    "Overclock Primer": {
        "scrap": 140, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Safe overclocking firmware. All weapons fire rate +5%.",
        "prereq": None},
    "Bullet Velocity": {
        "scrap": 100, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Accelerated propellant mix. All bullet speed +10%.",
        "prereq": None},
    # -- Tier 2 --
    "Overclock": {
        "scrap": 200, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Illegal overclocking firmware pushes cyclers past safe limits. Fire rate +20%.",
        "prereq": "Overclock Primer"},
    "Heavy Caliber": {
        "scrap": 250, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Oversized bore conversion. All weapons DMG +25%, bullet speed -15%.",
        "prereq": "Power Coupling"},
    "Precision Core": {
        "scrap": 280, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Neural-linked targeting. Crit chance +5%, crit damage +25%.",
        "prereq": "Critical Eye"},
    "Weak Point Analysis": {
        "scrap": 260, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "AI target scanner. +15% damage to enemies below 50% HP.",
        "prereq": "Sharpened Sights"},
    "Multi-Kill Bonus": {
        "scrap": 240, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Adrenaline feedback loop. Each kill within 2s adds +3% damage (stacks 10x).",
        "prereq": "Quick Draw"},
    "Damage Ramp": {
        "scrap": 270, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Sustained fire heating. Consecutive hits on same target: +5% per hit.",
        "prereq": "Overclock Primer"},
    # -- Tier 3 --
    "Execution Protocol": {
        "scrap": 500, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Lethal targeting mode. Enemies below 20% HP take x3 damage from all sources.",
        "prereq": "Weak Point Analysis"},
    "Glass Cannon": {
        "scrap": 550, "cores": 4, "mats": {"Solar Ember": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Maximum firepower at a cost. All damage +40% but max HP -2.",
        "prereq": "Heavy Caliber"},
    "Adrenaline Rush": {
        "scrap": 480, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Combat stimulant injector. 5+ rapid kills trigger +30% fire rate for 5s.",
        "prereq": "Multi-Kill Bonus"},
    "Critical Cascade": {
        "scrap": 520, "cores": 4, "mats": {"Solar Ember": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Chain reaction crits. Critical hits have 30% chance to crit nearby enemies.",
        "prereq": "Precision Core"},
    # -- Tier 4 --
    "Annihilation Protocol": {
        "scrap": 900, "cores": 7, "mats": {"Solar Ember": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "All systems maximum. All damage +15%, fire rate +15%, crit +10% permanently.",
        "prereq": "Execution Protocol"},
    "Berserker Fury": {
        "scrap": 850, "cores": 6, "mats": {"Solar Ember": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "Rage engine. Below 30% HP: all damage doubled, fire rate doubled.",
        "prereq": "Glass Cannon"},

    # =================================================================
    # DEFENSE (22 items) - Hull, shields, damage reduction
    # =================================================================
    # -- Tier 1 --
    "Reinforced Plating": {
        "scrap": 100, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Thicker hull panels. Max HP +1.",
        "prereq": None},
    "Impact Absorber": {
        "scrap": 120, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Shock dampening gel layer. Collision damage reduced 15%.",
        "prereq": None},
    "Emergency Bulkheads": {
        "scrap": 110, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Compartmentalized hull. Fatal blow prevention: survive at 1 HP once per wave.",
        "prereq": None},
    "Shield Capacitor": {
        "scrap": 130, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Basic energy barrier. Gain 1 shield point (absorbs 1 hit) per wave.",
        "prereq": None},
    "Damage Report": {
        "scrap": 100, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Threat assessment HUD. Incoming damage direction indicator on screen.",
        "prereq": None},
    "Titanium Frame": {
        "scrap": 140, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Structural reinforcement. All incoming damage -5%.",
        "prereq": None},
    # -- Tier 2 --
    "Ablative Coating": {
        "scrap": 260, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Sacrificial armor layer. First 3 hits per wave deal -50% damage.",
        "prereq": "Reinforced Plating"},
    "Shield Generator": {
        "scrap": 300, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Improved barrier tech. Shield points +1 per wave, regen 1 every 30s.",
        "prereq": "Shield Capacitor"},
    "Reactive Armor": {
        "scrap": 280, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Explosive reactive plates. Taking damage deals 2 dmg to nearby enemies.",
        "prereq": "Impact Absorber"},
    "Hardlight Plating": {
        "scrap": 290, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Crystallized light matrix. Block 1 fatal blow per wave.",
        "prereq": "Emergency Bulkheads"},
    "Threat Matrix": {
        "scrap": 240, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Predictive AI. Enemy bullet visualization radius +100px.",
        "prereq": "Damage Report"},
    "Nano Repair": {
        "scrap": 270, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Self-healing nanites. Regenerate 1 HP every 45 seconds in combat.",
        "prereq": "Titanium Frame"},
    # -- Tier 3 --
    "Fortress Mode": {
        "scrap": 500, "cores": 3, "mats": {"Neutronium": 1}, "tag": "DEFENSE", "tier": 3, "slot": True,
        "desc": "Lockdown protocol. Stand still for 2s to gain 50% damage reduction.",
        "prereq": "Ablative Coating"},
    "Energy Absorption": {
        "scrap": 520, "cores": 4, "mats": {"Neutronium": 1}, "tag": "DEFENSE", "tier": 3, "slot": True,
        "desc": "Shield converts damage to energy. Blocked hits refund 10% ult charge.",
        "prereq": "Shield Generator"},
    "Damage Reflection": {
        "scrap": 500, "cores": 3, "mats": {"Neutronium": 1}, "tag": "DEFENSE", "tier": 3, "slot": True,
        "desc": "Mirror plating. 20% of damage taken reflected back at the attacker.",
        "prereq": "Reactive Armor"},
    "Last Stand": {
        "scrap": 550, "cores": 5, "mats": {"Neutronium": 1}, "tag": "DEFENSE", "tier": 3, "slot": True,
        "desc": "Hardlight cocoon activates on death. Survive lethal damage once per run.",
        "prereq": "Hardlight Plating"},
    # -- Tier 4 --
    "Phoenix Protocol": {
        "scrap": 900, "cores": 7, "mats": {"Neutronium": 2}, "tag": "DEFENSE", "tier": 4, "slot": True,
        "desc": "Resurrection matrix. On death, revive with 50% HP and 5s invincibility.",
        "prereq": "Last Stand"},
    "Immortal Hull": {
        "scrap": 1000, "cores": 8, "mats": {"Neutronium": 2}, "tag": "DEFENSE", "tier": 4, "slot": True,
        "desc": "Cannot drop below 1 HP for 3s after taking damage. 20s internal cooldown.",
        "prereq": "Fortress Mode"},

    # =================================================================
    # MOBILITY (18 items) - Speed, dash, evasion
    # =================================================================
    # -- Tier 1 --
    "Thruster Boost": {
        "scrap": 100, "cores": 1, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Enhanced main engines. Movement speed +8%.",
        "prereq": None},
    "Quick Thrusters": {
        "scrap": 120, "cores": 1, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Lateral thrust jets. Strafe speed +15%.",
        "prereq": None},
    "Dash Capacitor": {
        "scrap": 130, "cores": 1, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Faster recharge cycle. Dash cooldown -15%.",
        "prereq": None},
    "Evasive Maneuvers": {
        "scrap": 110, "cores": 1, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Autopilot dodge assist. 5% chance to auto-dodge enemy bullets.",
        "prereq": None},
    "Acceleration Gel": {
        "scrap": 100, "cores": 1, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Friction-reducing compound. Acceleration rate +20%.",
        "prereq": None},
    # -- Tier 2 --
    "Afterburner": {
        "scrap": 260, "cores": 2, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Emergency thrust. Hold shift for 50% speed boost, drains slowly.",
        "prereq": "Thruster Boost"},
    "Phase Dash": {
        "scrap": 300, "cores": 2, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Dimensional shift. Dash grants full invulnerability frames +50% longer.",
        "prereq": "Dash Capacitor"},
    "Engine Trail": {
        "scrap": 280, "cores": 2, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Afterburner exhaust igniter. Dashing leaves deadly fire trail (2s, 3 dmg/s).",
        "prereq": "Acceleration Gel"},
    "Combat Roll": {
        "scrap": 250, "cores": 2, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Tactical repositioning. Dash distance +30%, fires backward on dash.",
        "prereq": "Quick Thrusters"},
    "Slipstream": {
        "scrap": 270, "cores": 2, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Low-drag flight mode. Move 20% faster when no enemies within 200px.",
        "prereq": "Evasive Maneuvers"},
    # -- Tier 3 --
    "Warp Drive": {
        "scrap": 500, "cores": 4, "mats": {"Void Dust": 1}, "tag": "MOBILITY", "tier": 3, "slot": True,
        "desc": "Micro-warp jump. Dash teleports you instead of sliding. +80% range.",
        "prereq": "Phase Dash"},
    "Temporal Dodge": {
        "scrap": 520, "cores": 4, "mats": {"Void Dust": 1}, "tag": "MOBILITY", "tier": 3, "slot": True,
        "desc": "Time-skip evasion. 10% chance to completely phase through any hit.",
        "prereq": "Slipstream"},
    "Dash Strike": {
        "scrap": 480, "cores": 3, "mats": {"Void Dust": 1}, "tag": "MOBILITY", "tier": 3, "slot": True,
        "desc": "Offensive dash. Dashing deals 5 damage to all enemies in your path.",
        "prereq": "Engine Trail"},
    # -- Tier 4 --
    "Quantum Tunneling": {
        "scrap": 850, "cores": 6, "mats": {"Void Dust": 2}, "tag": "MOBILITY", "tier": 4, "slot": True,
        "desc": "Phase through matter. Dash has no cooldown, but each use costs 5 ammo.",
        "prereq": "Warp Drive"},
    "Lightspeed": {
        "scrap": 800, "cores": 5, "mats": {"Void Dust": 2}, "tag": "MOBILITY", "tier": 4, "slot": True,
        "desc": "Maximum velocity unlocked. Move speed +40%, leave afterimages that shoot.",
        "prereq": "Temporal Dodge"},

    # =================================================================
    # DRONE (18 items) - Drone augments
    # =================================================================
    # -- Tier 1 --
    "Drone Targeting": {
        "scrap": 100, "cores": 1, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Improved drone AI targeting. Drone accuracy +20%.",
        "prereq": None},
    "Drone Armor": {
        "scrap": 120, "cores": 1, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Reinforced drone hulls. Drones survive 2 hits before destruction.",
        "prereq": None},
    "Drone Speed": {
        "scrap": 110, "cores": 1, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Enhanced drone thrusters. Drone orbit speed +25%.",
        "prereq": None},
    "Drone Range": {
        "scrap": 100, "cores": 1, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Extended sensor array. Drone engagement range +100px.",
        "prereq": None},
    "Drone Damage": {
        "scrap": 130, "cores": 1, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Upgraded drone weapons. Drone damage +20%.",
        "prereq": None},
    # -- Tier 2 --
    "Shield Drones": {
        "scrap": 280, "cores": 2, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Defensive mode. 1 drone orbits as shield, blocking 1 hit every 15s.",
        "prereq": "Drone Armor"},
    "Healing Drones": {
        "scrap": 300, "cores": 2, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Repair subroutine. Drones heal player 1 HP every 60s collectively.",
        "prereq": "Drone Targeting"},
    "Assault Protocol": {
        "scrap": 270, "cores": 2, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Aggressive AI. Drone fire rate +30%, prioritize low-HP targets.",
        "prereq": "Drone Damage"},
    "Drone Swarm Tactics": {
        "scrap": 290, "cores": 2, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Coordinated strikes. Multiple drones focus same target for +10%/drone.",
        "prereq": "Drone Speed"},
    "Salvage Drones": {
        "scrap": 260, "cores": 2, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Collector subroutine. Drones auto-collect nearby pickups within 80px.",
        "prereq": "Drone Range"},
    # -- Tier 3 --
    "Bomber Drones": {
        "scrap": 500, "cores": 3, "mats": {"Plasma Shard": 1}, "tag": "DRONE", "tier": 3, "slot": True,
        "desc": "Payload upgrade. Drones drop explosive charges on targets (AoE damage).",
        "prereq": "Assault Protocol"},
    "Stealth Drones": {
        "scrap": 520, "cores": 4, "mats": {"Plasma Shard": 1}, "tag": "DRONE", "tier": 3, "slot": True,
        "desc": "Cloaked hunter-killers. Drones turn invisible, deal 2x on first strike.",
        "prereq": "Drone Swarm Tactics"},
    "Drone Commander Link": {
        "scrap": 550, "cores": 4, "mats": {"Plasma Shard": 1}, "tag": "DRONE", "tier": 3, "slot": True,
        "desc": "Neural uplink. Drones inherit your equipped synergy effects.",
        "prereq": "Healing Drones"},
    # -- Tier 4 --
    "Autonomous Fleet": {
        "scrap": 900, "cores": 7, "mats": {"Plasma Shard": 2}, "tag": "DRONE", "tier": 4, "slot": True,
        "desc": "Maximum deployment. +3 drones, all gain your weapon damage type.",
        "prereq": "Bomber Drones"},
    "Hive Intelligence": {
        "scrap": 850, "cores": 6, "mats": {"Plasma Shard": 2}, "tag": "DRONE", "tier": 4, "slot": True,
        "desc": "Emergent AI. Drones auto-upgrade +1 level per 5 waves survived.",
        "prereq": "Drone Commander Link"},

    # =================================================================
    # ULTIMATE (18 items) - Ultimate ability boosts
    # =================================================================
    # -- Tier 1 --
    "Ult Capacitor": {
        "scrap": 100, "cores": 1, "tag": "ULTIMATE", "tier": 1, "slot": False,
        "desc": "Improved energy storage. Ultimate charge rate +10%.",
        "prereq": None},
    "Ult Efficiency": {
        "scrap": 120, "cores": 1, "tag": "ULTIMATE", "tier": 1, "slot": False,
        "desc": "Optimized power routing. Ultimate duration +15%.",
        "prereq": None},
    "Kill Charger": {
        "scrap": 110, "cores": 1, "tag": "ULTIMATE", "tier": 1, "slot": False,
        "desc": "Combat link. Each kill adds +2% extra ultimate charge.",
        "prereq": None},
    "Ult Cooldown": {
        "scrap": 130, "cores": 1, "tag": "ULTIMATE", "tier": 1, "slot": False,
        "desc": "Fast-cycling reactor. Ultimate recharge starts 20% sooner after use.",
        "prereq": None},
    "Emergency Ult": {
        "scrap": 100, "cores": 1, "tag": "ULTIMATE", "tier": 1, "slot": False,
        "desc": "Panic protocol. Taking fatal damage instantly grants 25% ult charge.",
        "prereq": None},
    # -- Tier 2 --
    "Ult Overcharge": {
        "scrap": 280, "cores": 2, "tag": "ULTIMATE", "tier": 2, "slot": False,
        "desc": "Dangerous power levels. Ultimate damage/effect +25%.",
        "prereq": "Ult Capacitor"},
    "Double Cast": {
        "scrap": 300, "cores": 2, "tag": "ULTIMATE", "tier": 2, "slot": False,
        "desc": "Aftershock trigger. Using ult creates a weaker second pulse at 50% power.",
        "prereq": "Ult Efficiency"},
    "Ult Synergy": {
        "scrap": 290, "cores": 2, "tag": "ULTIMATE", "tier": 2, "slot": False,
        "desc": "Weapon-ult link. Active ult boosts weapon damage by +20%.",
        "prereq": "Kill Charger"},
    "Boss Killer Charge": {
        "scrap": 270, "cores": 2, "tag": "ULTIMATE", "tier": 2, "slot": False,
        "desc": "Anti-boss resonance. Ultimate deals +50% to boss enemies specifically.",
        "prereq": "Ult Cooldown"},
    "Combo Charger": {
        "scrap": 260, "cores": 2, "tag": "ULTIMATE", "tier": 2, "slot": False,
        "desc": "Streak link. Combo tier 3+ grants bonus ult charge (+5% per tier).",
        "prereq": "Kill Charger"},
    # -- Tier 3 --
    "Cascade Ult": {
        "scrap": 520, "cores": 4, "mats": {"Void Dust": 1}, "tag": "ULTIMATE", "tier": 3, "slot": True,
        "desc": "Chain reaction. Ult kills instantly refund 20% ultimate charge.",
        "prereq": "Ult Overcharge"},
    "Resonance Field": {
        "scrap": 500, "cores": 3, "mats": {"Void Dust": 1}, "tag": "ULTIMATE", "tier": 3, "slot": True,
        "desc": "Lingering power. Ultimate effects persist 3s after duration ends.",
        "prereq": "Double Cast"},
    "Ult Nova": {
        "scrap": 550, "cores": 4, "mats": {"Void Dust": 1}, "tag": "ULTIMATE", "tier": 3, "slot": True,
        "desc": "Detonation finale. When ult expires, deal massive AoE burst (200px).",
        "prereq": "Ult Synergy"},
    # -- Tier 4 --
    "Singularity Core": {
        "scrap": 900, "cores": 7, "mats": {"Void Dust": 2}, "tag": "ULTIMATE", "tier": 4, "slot": True,
        "desc": "Infinite power source. Ultimate lasts until manually deactivated. -50% charge rate.",
        "prereq": "Cascade Ult"},
    "Transcendence": {
        "scrap": 1000, "cores": 8, "mats": {"Void Dust": 2}, "tag": "ULTIMATE", "tier": 4, "slot": True,
        "desc": "Ascension protocol. At full ult charge, passively deal 2 dmg/s to all enemies.",
        "prereq": "Ult Nova"},

    # =================================================================
    # ECONOMY (18 items) - Resource farming
    # =================================================================
    # -- Tier 1 --
    "Scrap Collector": {
        "scrap": 80, "cores": 1, "tag": "ECONOMY", "tier": 1, "slot": False,
        "desc": "Improved salvage arms. Scrap drops +10%.",
        "prereq": None},
    "Credit Booster": {
        "scrap": 100, "cores": 1, "tag": "ECONOMY", "tier": 1, "slot": False,
        "desc": "Trade network access. Credits earned +10%.",
        "prereq": None},
    "Material Scanner": {
        "scrap": 120, "cores": 1, "tag": "ECONOMY", "tier": 1, "slot": False,
        "desc": "Deep-spectrum resonance. Celestial material drop rate +10%.",
        "prereq": None},
    "Pickup Magnet": {
        "scrap": 100, "cores": 1, "tag": "ECONOMY", "tier": 1, "slot": False,
        "desc": "Tractor beam array. Pickup attraction range +30%.",
        "prereq": None},
    "Salvage Efficiency": {
        "scrap": 90, "cores": 1, "tag": "ECONOMY", "tier": 1, "slot": False,
        "desc": "Nano-disassembly suite. Salvage value +15%.",
        "prereq": None},
    # -- Tier 2 --
    "Double Drop": {
        "scrap": 250, "cores": 2, "tag": "ECONOMY", "tier": 2, "slot": False,
        "desc": "Quantum duplication field. 10% chance for all drops to double.",
        "prereq": "Scrap Collector"},
    "Trade Routes": {
        "scrap": 280, "cores": 2, "tag": "ECONOMY", "tier": 2, "slot": False,
        "desc": "Star chart commerce lanes. Credits earned +20%, shop prices -5%.",
        "prereq": "Credit Booster"},
    "Rare Finder": {
        "scrap": 300, "cores": 2, "tag": "ECONOMY", "tier": 2, "slot": False,
        "desc": "Deep scan algorithm. Higher tier salvage +15% more common.",
        "prereq": "Material Scanner"},
    "Graviton Pull": {
        "scrap": 260, "cores": 2, "tag": "ECONOMY", "tier": 2, "slot": False,
        "desc": "Enhanced tractor. Pickups auto-fly to you from 200px, +20% faster.",
        "prereq": "Pickup Magnet"},
    "Asteroid Prospector": {
        "scrap": 270, "cores": 2, "tag": "ECONOMY", "tier": 2, "slot": False,
        "desc": "Mineral extraction upgrade. Asteroid material drops +25%.",
        "prereq": "Material Scanner"},
    # -- Tier 3 --
    "Treasure Hunter": {
        "scrap": 500, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "ECONOMY", "tier": 3, "slot": True,
        "desc": "Rare loot specialist. Elite enemies guaranteed celestial material drop.",
        "prereq": "Rare Finder"},
    "Cosmic Fortune": {
        "scrap": 520, "cores": 4, "mats": {"Solar Ember": 1}, "tag": "ECONOMY", "tier": 3, "slot": True,
        "desc": "Luck amplifier. All drop rates +25%, shop prices -10%.",
        "prereq": "Trade Routes"},
    "Material Converter": {
        "scrap": 480, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "ECONOMY", "tier": 3, "slot": True,
        "desc": "Transmutation engine. Convert 3 of any material to 1 of any other.",
        "prereq": "Asteroid Prospector"},
    # -- Tier 4 --
    "Midas Touch": {
        "scrap": 850, "cores": 6, "mats": {"Solar Ember": 2}, "tag": "ECONOMY", "tier": 4, "slot": True,
        "desc": "Everything turns to gold. All kills drop credits, +50% all resource gains.",
        "prereq": "Cosmic Fortune"},
    "Void Harvester": {
        "scrap": 900, "cores": 7, "mats": {"Solar Ember": 2}, "tag": "ECONOMY", "tier": 4, "slot": True,
        "desc": "Dark matter extractor. Boss kills drop 2x materials. Lost Elements +50%.",
        "prereq": "Treasure Hunter"},

    # =================================================================
    # SURVIVAL (18 items) - Regen, sustain, lifesteal
    # =================================================================
    # -- Tier 1 --
    "First Aid Kit": {
        "scrap": 100, "cores": 1, "tag": "SURVIVAL", "tier": 1, "slot": False,
        "desc": "Emergency med supplies. Health pickups heal +1 extra HP.",
        "prereq": None},
    "Ammo Scavenger": {
        "scrap": 110, "cores": 1, "tag": "SURVIVAL", "tier": 1, "slot": False,
        "desc": "Battlefield recycler. 5% chance to recover ammo from enemy wreckage.",
        "prereq": None},
    "Hull Patch": {
        "scrap": 120, "cores": 1, "tag": "SURVIVAL", "tier": 1, "slot": False,
        "desc": "Quick repair sealant. Regenerate 1 HP every 60 seconds.",
        "prereq": None},
    "Vampirism Primer": {
        "scrap": 100, "cores": 1, "tag": "SURVIVAL", "tier": 1, "slot": False,
        "desc": "Nanoscale parasites. Kills have 3% chance to heal 1 HP.",
        "prereq": None},
    "Survival Instinct": {
        "scrap": 130, "cores": 1, "tag": "SURVIVAL", "tier": 1, "slot": False,
        "desc": "Threat awareness AI. Speed +15% when below 30% HP.",
        "prereq": None},
    # -- Tier 2 --
    "Vampirism": {
        "scrap": 280, "cores": 2, "tag": "SURVIVAL", "tier": 2, "slot": False,
        "desc": "Full nanoscale parasite network. Kills heal 1 HP per 15 kills.",
        "prereq": "Vampirism Primer"},
    "Nanobots": {
        "scrap": 300, "cores": 2, "tag": "SURVIVAL", "tier": 2, "slot": False,
        "desc": "Self-replicating repair swarm. Regen 1 HP every 45s in combat.",
        "prereq": "Hull Patch"},
    "Ammo Fabricator": {
        "scrap": 270, "cores": 2, "tag": "SURVIVAL", "tier": 2, "slot": False,
        "desc": "Nano-forge ammunition printer. Regen 1 ammo every 8 seconds.",
        "prereq": "Ammo Scavenger"},
    "Combat Medic": {
        "scrap": 260, "cores": 2, "tag": "SURVIVAL", "tier": 2, "slot": False,
        "desc": "Trauma response. Health pickups also grant 3s damage immunity.",
        "prereq": "First Aid Kit"},
    "Desperation": {
        "scrap": 290, "cores": 2, "tag": "SURVIVAL", "tier": 2, "slot": False,
        "desc": "Last-ditch adrenaline. Below 2 HP: +30% damage, +20% speed.",
        "prereq": "Survival Instinct"},
    # -- Tier 3 --
    "Blood Bank": {
        "scrap": 500, "cores": 3, "mats": {"Cryo Core": 1}, "tag": "SURVIVAL", "tier": 3, "slot": True,
        "desc": "Overkill HP storage. Excess healing stored (max 5), auto-heals on damage.",
        "prereq": "Vampirism"},
    "Regeneration Matrix": {
        "scrap": 520, "cores": 4, "mats": {"Cryo Core": 1}, "tag": "SURVIVAL", "tier": 3, "slot": True,
        "desc": "Accelerated cell repair. Regen 1 HP every 20s. Stacks with Nanobots.",
        "prereq": "Nanobots"},
    "Ammo Infinity": {
        "scrap": 550, "cores": 4, "mats": {"Cryo Core": 1}, "tag": "SURVIVAL", "tier": 3, "slot": True,
        "desc": "Matter replicator. 15% chance for any shot to not consume ammo.",
        "prereq": "Ammo Fabricator"},
    # -- Tier 4 --
    "Undying": {
        "scrap": 900, "cores": 7, "mats": {"Cryo Core": 2}, "tag": "SURVIVAL", "tier": 4, "slot": True,
        "desc": "Immortal essence. Regen 1 HP/15s. On death, revive at 3 HP (once/run).",
        "prereq": "Regeneration Matrix"},
    "Eternal Hunger": {
        "scrap": 850, "cores": 6, "mats": {"Cryo Core": 2}, "tag": "SURVIVAL", "tier": 4, "slot": True,
        "desc": "Every kill heals 1 HP. Vampire chassis: every kill heals 2 HP.",
        "prereq": "Blood Bank"},

    # =================================================================
    # COMBO (16 items) - Kill streak bonuses
    # =================================================================
    # -- Tier 1 --
    "Combo Window": {
        "scrap": 100, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Extended targeting memory. Combo timeout +30 frames (0.5s longer).",
        "prereq": None},
    "Combo Credits": {
        "scrap": 110, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Kill streak payout. Each combo tier grants +25 bonus credits.",
        "prereq": None},
    "Streak Shield": {
        "scrap": 120, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Kill momentum barrier. Combo 5+ grants 1 shield point.",
        "prereq": None},
    "Multi-Kill Tracker": {
        "scrap": 100, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Advanced kill counter. Combo multiplier shown on HUD with timer bar.",
        "prereq": None},
    # -- Tier 2 --
    "Combo Damage": {
        "scrap": 260, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Momentum feedback. Each combo kill adds +2% damage (max +30%).",
        "prereq": "Combo Window"},
    "Combo Speed": {
        "scrap": 270, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Adrenaline surge. Combo 3+ grants +10% speed per tier above 3.",
        "prereq": "Multi-Kill Tracker"},
    "Combo Heal": {
        "scrap": 280, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Victory rush. Reaching KILLING SPREE (5) heals 1 HP.",
        "prereq": "Streak Shield"},
    "Combo Extension": {
        "scrap": 250, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Chain memory. Combo timer resets to full on each kill (not just extends).",
        "prereq": "Combo Window"},
    "Bounty Combo": {
        "scrap": 290, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Streak bounty. RAMPAGE (8) drops a guaranteed celestial material.",
        "prereq": "Combo Credits"},
    # -- Tier 3 --
    "Unstoppable Momentum": {
        "scrap": 500, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Cannot be stopped. Combo 8+ grants damage immunity. Breaks on combo drop.",
        "prereq": "Combo Damage"},
    "Combo Ult Charge": {
        "scrap": 480, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Kill chain reactor. GODLIKE combo (20) instantly fills ultimate to 100%.",
        "prereq": "Combo Extension"},
    # -- Tier 4 --
    "Combo Infinity": {
        "scrap": 850, "cores": 6, "mats": {"Solar Ember": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "Perpetual momentum. Combo timer never expires while enemies are on screen.",
        "prereq": "Unstoppable Momentum"},
    "Godlike Ascension": {
        "scrap": 900, "cores": 7, "mats": {"Solar Ember": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "GODLIKE grants: all damage x2, move speed x1.5, regen 1 HP/5s.",
        "prereq": "Combo Ult Charge"},

    # =================================================================
    # SPECIALIST (16 items) - Anti-elite, anti-boss
    # =================================================================
    # -- Tier 1 --
    "Elite Scanner": {
        "scrap": 120, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Priority targeting. Elite enemies highlighted with HP bar at all times.",
        "prereq": None},
    "Boss Tracker": {
        "scrap": 130, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Behavioral analysis. Boss attack patterns telegraphed 0.5s earlier.",
        "prereq": None},
    "Armor Analyzer": {
        "scrap": 100, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Weakness overlay. Enemy armor type displayed above their heads.",
        "prereq": None},
    "Bounty Hunter": {
        "scrap": 110, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Priority kill bonus. Elite kills grant +50% credits.",
        "prereq": None},
    # -- Tier 2 --
    "Elite Slayer": {
        "scrap": 280, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Anti-elite munitions. +25% damage to elite enemies.",
        "prereq": "Elite Scanner"},
    "Boss Breaker": {
        "scrap": 300, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Siege protocols. +20% damage to bosses. Boss summons spawn weaker.",
        "prereq": "Boss Tracker"},
    "Shield Cracker": {
        "scrap": 270, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Frequency modulator. All weapons deal +15% to SHIELDED enemies.",
        "prereq": "Armor Analyzer"},
    "Armor Breaker": {
        "scrap": 270, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Penetration algorithms. All weapons deal +15% to ARMORED enemies.",
        "prereq": "Armor Analyzer"},
    "Swarm Thinner": {
        "scrap": 260, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Anti-swarm protocol. All weapons deal +20% to SWARM enemies.",
        "prereq": "Armor Analyzer"},
    # -- Tier 3 --
    "Nemesis Protocol": {
        "scrap": 500, "cores": 4, "mats": {"Void Dust": 1}, "tag": "SUPPORT", "tier": 3, "slot": True,
        "desc": "Vendetta system. +40% damage to the enemy type that killed you last run.",
        "prereq": "Elite Slayer"},
    "Titan Slayer": {
        "scrap": 550, "cores": 4, "mats": {"Void Dust": 1}, "tag": "SUPPORT", "tier": 3, "slot": True,
        "desc": "Giant killer. +50% damage to enemies with HP > 20. Boss phase transitions stunned 2s.",
        "prereq": "Boss Breaker"},
    # -- Tier 4 --
    "Extinction Protocol": {
        "scrap": 900, "cores": 7, "mats": {"Void Dust": 2}, "tag": "SUPPORT", "tier": 4, "slot": True,
        "desc": "Kill everything. +30% to all enemy types. Immune enemies take 50% instead of 0.",
        "prereq": "Titan Slayer"},
    "Omega Hunter": {
        "scrap": 850, "cores": 6, "mats": {"Void Dust": 2}, "tag": "SUPPORT", "tier": 4, "slot": True,
        "desc": "Apex predator. Boss kills instantly clear all remaining minions on screen.",
        "prereq": "Nemesis Protocol"},

    # =================================================================
    # COPILOT (12 items) - Co-pilot enhancements
    # =================================================================
    # -- Tier 1 --
    "Copilot Link": {
        "scrap": 100, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Neural sync. Copilot ability cooldowns -15%.",
        "prereq": None},
    "Copilot Armor": {
        "scrap": 120, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Reinforced copilot hull. Copilots orbit closer, take no damage.",
        "prereq": None},
    "Copilot Synergy": {
        "scrap": 130, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Shared targeting data. Copilot damage +20%.",
        "prereq": None},
    # -- Tier 2 --
    "Vex Overdrive": {
        "scrap": 280, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Vex's targeting upgraded. Lightning strikes every 1.5s instead of 2s.",
        "prereq": "Copilot Synergy"},
    "Mira Enhancement": {
        "scrap": 280, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Mira's scavenging perfected. Triple scrap drops instead of double.",
        "prereq": "Copilot Synergy"},
    "Jax Fortification": {
        "scrap": 300, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Jax shield radius +50px. Activates every 8s instead of 10s.",
        "prereq": "Copilot Link"},
    "Kael Wrath": {
        "scrap": 300, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "Kael's boss damage bonus increased to +75%. Marks boss weak points.",
        "prereq": "Copilot Link"},
    "Dual Copilot Sync": {
        "scrap": 320, "cores": 2, "tag": "SUPPORT", "tier": 2, "slot": False,
        "desc": "When 2 copilots equipped, both gain +25% ability power.",
        "prereq": "Copilot Armor"},
    # -- Tier 3 --
    "Neural Overlink": {
        "scrap": 550, "cores": 4, "mats": {"Plasma Shard": 1}, "tag": "SUPPORT", "tier": 3, "slot": True,
        "desc": "Full neural merge. Copilot abilities trigger 2x (Vex: double strike, etc.).",
        "prereq": "Dual Copilot Sync"},
    "Copilot Arsenal": {
        "scrap": 500, "cores": 3, "mats": {"Plasma Shard": 1}, "tag": "SUPPORT", "tier": 3, "slot": True,
        "desc": "Armed companions. Copilots fire your chassis weapon independently.",
        "prereq": "Vex Overdrive"},

    # =================================================================
    # CHASSIS MASTERY (17 items) - Redistributed to DEFENSE / SURVIVAL
    # =================================================================
    # -- DEFENSE (9 items: tanky/protective chassis) --
    "Standard Mastery": {
        "scrap": 300, "cores": 2, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Standard gains Versatile early: no weapon type restriction at any level.",
        "prereq": None, "prereq_chassis": "Standard"},
    "Tank Mastery": {
        "scrap": 300, "cores": 2, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Tank devices gain +25% effectiveness. Aegis Core duration +3s.",
        "prereq": None, "prereq_chassis": "Tank"},
    "Sentinel Mastery": {
        "scrap": 350, "cores": 2, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Guardian Ray damage +30%. Fortress reflects 50% more damage.",
        "prereq": None, "prereq_chassis": "Sentinel"},
    "Wraith Mastery": {
        "scrap": 400, "cores": 3, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Phase Bolt pierces +2 targets. Phase Shift duration +2s.",
        "prereq": None, "prereq_chassis": "Wraith"},
    "Titan Mastery": {
        "scrap": 500, "cores": 3, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Siege Mortar blast radius +50%. Orbital Cannon damage +40%.",
        "prereq": None, "prereq_chassis": "Titan"},
    "Valkyrie Mastery": {
        "scrap": 400, "cores": 3, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Holy Lance execute threshold: 60% HP. Divine Shield duration +2s.",
        "prereq": None, "prereq_chassis": "Valkyrie"},
    "Colossus Mastery": {
        "scrap": 450, "cores": 3, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Siege Breaker +30% damage. Meteor Strike calls +2 rocks.",
        "prereq": None, "prereq_chassis": "Colossus"},
    "Juggernaut Mastery": {
        "scrap": 450, "cores": 3, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Ram Driver point-blank 4x damage. Unstoppable duration +3s.",
        "prereq": None, "prereq_chassis": "Juggernaut"},
    "Harbinger Mastery": {
        "scrap": 400, "cores": 3, "tag": "DEFENSE", "tier": 5, "slot": False,
        "desc": "Hellfire Lance burn +2s. Doomsday Pulse leaves fire pools.",
        "prereq": None, "prereq_chassis": "Harbinger"},
    # -- SURVIVAL (8 items: agile/healing/support chassis) --
    "Ninja Mastery": {
        "scrap": 300, "cores": 2, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Ninja dash cooldown halved. Death Blossom range +50%.",
        "prereq": None, "prereq_chassis": "Ninja"},
    "Vampire Mastery": {
        "scrap": 300, "cores": 2, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Vampire heals 1 HP per 10 kills instead of 15. Blood Nova radius +30%.",
        "prereq": None, "prereq_chassis": "Vampire"},
    "Berserker Mastery": {
        "scrap": 350, "cores": 2, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Fury Chain fires 50% faster below 30% HP. Rage Mode duration +3s.",
        "prereq": None, "prereq_chassis": "Berserker"},
    "Commander Mastery": {
        "scrap": 400, "cores": 3, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Command Pulse tracking +40%. Swarm Strike deploys +3 drones.",
        "prereq": None, "prereq_chassis": "Drone Commander"},
    "Phantom Mastery": {
        "scrap": 400, "cores": 3, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Void Fang stealth bonus +50%. Void Rift pull radius doubled.",
        "prereq": None, "prereq_chassis": "Phantom"},
    "Corsair Mastery": {
        "scrap": 350, "cores": 2, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Loot Blaster credit drops +50%. Plunder Storm rains ammo too.",
        "prereq": None, "prereq_chassis": "Corsair"},
    "Scorpion Mastery": {
        "scrap": 350, "cores": 2, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Venom Spike needs 4 stacks to explode. Venom Burst chains +3 targets.",
        "prereq": None, "prereq_chassis": "Scorpion"},
    "Specter Mastery": {
        "scrap": 400, "cores": 3, "tag": "SURVIVAL", "tier": 5, "slot": False,
        "desc": "Glitch Shot confusion lasts +2s. Mirror Image spawns +1 decoy.",
        "prereq": None, "prereq_chassis": "Specter"},

    # =================================================================
    # WEAPON MASTERY (22 items) - Redistributed to weapon damage-type categories
    # =================================================================
    # -- KINETIC (5 items) --
    "Railgun Mastery": {
        "scrap": 300, "cores": 2, "tag": "KINETIC", "tier": 5, "slot": False,
        "desc": "Railgun penetrates all targets. Ignores 30% armor.",
        "prereq": None, "prereq_weapon": 10},
    "Shotgun Mastery": {
        "scrap": 250, "cores": 2, "tag": "KINETIC", "tier": 5, "slot": False,
        "desc": "Shotgun fires +3 pellets. Point-blank range: +50% damage.",
        "prereq": None, "prereq_weapon": 11},
    "Ricochet Disc Mastery": {
        "scrap": 250, "cores": 2, "tag": "KINETIC", "tier": 5, "slot": False,
        "desc": "Ricochet Disc bounces +2. Disc returns to player after last bounce.",
        "prereq": None, "prereq_weapon": 21},
    "Gatling Turret Mastery": {
        "scrap": 280, "cores": 2, "tag": "KINETIC", "tier": 5, "slot": False,
        "desc": "Gatling Turret lasts 15s. Turret inherits 50% of player damage bonuses.",
        "prereq": None, "prereq_weapon": 38},
    "Asteroid Drill Mastery": {
        "scrap": 220, "cores": 2, "tag": "KINETIC", "tier": 5, "slot": False,
        "desc": "Asteroid Drill 4x asteroid damage. Guaranteed material on large asteroid kill.",
        "prereq": None, "prereq_weapon": 39},
    # -- ENERGY (7 items) --
    "Tesla Coil Mastery": {
        "scrap": 300, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Tesla chains to +3 targets. Chain damage no longer decays.",
        "prereq": None, "prereq_weapon": 12},
    "Phase Laser Mastery": {
        "scrap": 300, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Phase Laser heats up: +10% DPS per second of continuous fire.",
        "prereq": None, "prereq_weapon": 13},
    "Plasma Caster Mastery": {
        "scrap": 280, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Plasma Caster bounces +2 times. Each bounce gains +10% damage.",
        "prereq": None, "prereq_weapon": 20},
    "Ion Disruptor Mastery": {
        "scrap": 250, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Ion stun duration +1s. Stunned enemies take +20% from all sources.",
        "prereq": None, "prereq_weapon": 22},
    "Plasma Cutter Mastery": {
        "scrap": 280, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Plasma Cutter range +50%. Slices through asteroids instantly.",
        "prereq": None, "prereq_weapon": 32},
    "Ion Cannon Mastery": {
        "scrap": 300, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Ion Cannon charges 30% faster. Full charge pierces all targets.",
        "prereq": None, "prereq_weapon": 33},
    "Lightning Chain Mastery": {
        "scrap": 300, "cores": 2, "tag": "ENERGY", "tier": 5, "slot": False,
        "desc": "Lightning Chain arcs to +4 targets. Chain range +50%.",
        "prereq": None, "prereq_weapon": 37},
    # -- EXPLOSIVE (5 items) --
    "Missile Pod Mastery": {
        "scrap": 280, "cores": 2, "tag": "EXPLOSIVE", "tier": 5, "slot": False,
        "desc": "Missile Pod fires +1 missile. Tracking speed +30%.",
        "prereq": None, "prereq_weapon": 14},
    "Nuke Mastery": {
        "scrap": 400, "cores": 3, "tag": "EXPLOSIVE", "tier": 5, "slot": False,
        "desc": "Nuke leaves radiation zone (5s, 3 dmg/s). Blast stuns survivors 2s.",
        "prereq": None, "prereq_weapon": 15},
    "Flak Cannon Mastery": {
        "scrap": 220, "cores": 2, "tag": "EXPLOSIVE", "tier": 5, "slot": False,
        "desc": "Flak fires 5-round burst. Reload speed +25%.",
        "prereq": None, "prereq_weapon": 19},
    "Gravity Bomb Mastery": {
        "scrap": 300, "cores": 2, "tag": "EXPLOSIVE", "tier": 5, "slot": False,
        "desc": "Gravity Bomb pull +40%. Trapped enemies take +25% damage.",
        "prereq": None, "prereq_weapon": 23},
    "Cluster Bomb Mastery": {
        "scrap": 280, "cores": 2, "tag": "EXPLOSIVE", "tier": 5, "slot": False,
        "desc": "Cluster Bomb splits into +3 bomblets. Sub-munitions home slightly.",
        "prereq": None, "prereq_weapon": 34},
    # -- ELEMENTAL (5 items) --
    "Cryo-Caster Mastery": {
        "scrap": 250, "cores": 2, "tag": "ELEMENTAL", "tier": 5, "slot": False,
        "desc": "Cryo-Caster freeze duration +1s. Frozen enemies take +30% damage.",
        "prereq": None, "prereq_weapon": 16},
    "Nanite Swarm Mastery": {
        "scrap": 300, "cores": 2, "tag": "ELEMENTAL", "tier": 5, "slot": False,
        "desc": "Nanite Swarm starts with 2 clouds. Growth rate +25%.",
        "prereq": None, "prereq_weapon": 17},
    "Acid Pool Mastery": {
        "scrap": 250, "cores": 2, "tag": "ELEMENTAL", "tier": 5, "slot": False,
        "desc": "Acid Pool radius +30%. Enemies in acid take -20% speed.",
        "prereq": None, "prereq_weapon": 18},
    "Napalm Mastery": {
        "scrap": 280, "cores": 2, "tag": "ELEMENTAL", "tier": 5, "slot": False,
        "desc": "Napalm pools last 2x longer. Burning enemies spread fire on death.",
        "prereq": None, "prereq_weapon": 35},
    "Frost Ray Mastery": {
        "scrap": 280, "cores": 2, "tag": "ELEMENTAL", "tier": 5, "slot": False,
        "desc": "Frost Ray freeze instant. Frozen enemies shatter for AoE damage.",
        "prereq": None, "prereq_weapon": 36},

    # =================================================================
    # CROSS-SYSTEM (21 items) - Redistributed from EXOTIC to relevant categories
    # =================================================================
    # -- Tier 2 (new prereqs point to T1 in destination category) --
    "Fusion Core": {
        "scrap": 350, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Reactor upgrade. ENERGY and EXPLOSIVE weapons gain each other's 10% bonus.",
        "prereq": "Sharpened Sights"},
    "Kinetic-Elemental Bridge": {
        "scrap": 350, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Cross-type catalyst. KINETIC hits apply 1s slow, ELEMENTAL gain +10% pen.",
        "prereq": "Combo Window"},
    "Scavenger Instinct": {
        "scrap": 300, "cores": 2, "tag": "ECONOMY", "tier": 2, "slot": False,
        "desc": "Survival economy link. Every 100 credits earned heals 1 HP.",
        "prereq": "Scrap Collector"},
    "Drone-Weapon Sync": {
        "scrap": 350, "cores": 2, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Fire coordination. Drones focus whatever target you're shooting. +15% drone dmg.",
        "prereq": "Drone Targeting"},
    "Ult-Dash Link": {
        "scrap": 300, "cores": 2, "tag": "ULTIMATE", "tier": 2, "slot": False,
        "desc": "Movement charges power. Each dash grants +5% ult charge.",
        "prereq": "Ult Capacitor"},
    "Shield-Weapon Cycle": {
        "scrap": 320, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Shield break bonus. When shield absorbs hit, next 3 shots deal +50% damage.",
        "prereq": "Reinforced Plating"},
    "Combo-Economy Loop": {
        "scrap": 300, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Kill streak profit. Each combo tier grants +10% credit bonus on wave end.",
        "prereq": "Combo Window"},
    # -- Tier 3 (prereqs point to their T2 in same new category) --
    "Elemental Fusion": {
        "scrap": 550, "cores": 4, "mats": {"Void Dust": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Dual element mastery. Equipping 2 different ELEMENTAL weapons: both gain +30%.",
        "prereq": "Kinetic-Elemental Bridge"},
    "Copilot-Drone Network": {
        "scrap": 500, "cores": 3, "mats": {"Void Dust": 1}, "tag": "DRONE", "tier": 3, "slot": True,
        "desc": "Copilots command drones. Vex targets for drones, Jax shields them.",
        "prereq": "Drone-Weapon Sync"},
    "Material Resonance": {
        "scrap": 520, "cores": 4, "mats": {"Void Dust": 1}, "tag": "ECONOMY", "tier": 3, "slot": True,
        "desc": "Celestial power. Each unique material held grants +3% all damage (max +15%).",
        "prereq": "Scavenger Instinct"},
    "Kill Chain Reactor": {
        "scrap": 550, "cores": 4, "mats": {"Void Dust": 1}, "tag": "ULTIMATE", "tier": 3, "slot": True,
        "desc": "Combo-ult fusion. Kills during ult extend it +0.3s each (max +5s).",
        "prereq": "Ult-Dash Link"},
    "Weapon Type Mastery": {
        "scrap": 600, "cores": 5, "mats": {"Void Dust": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Loadout diversity. If all 3 weapon slots are different types: all gain +20%.",
        "prereq": "Fusion Core"},
    "Volatile Shields": {
        "scrap": 500, "cores": 3, "mats": {"Void Dust": 1}, "tag": "DEFENSE", "tier": 3, "slot": True,
        "desc": "Shield breaks explode. When shield is depleted, deal 8 AoE damage (200px).",
        "prereq": "Shield-Weapon Cycle"},
    "Perfect Wave Engine": {
        "scrap": 550, "cores": 4, "mats": {"Void Dust": 1}, "tag": "COMBAT", "tier": 3, "slot": True,
        "desc": "Perfect wave bonus tripled. No-damage + objective = 5x reward instead of 3x.",
        "prereq": "Combo-Economy Loop"},
    # -- Tier 4 (prereqs preserved — chain within their new categories) --
    "Quantum Entanglement": {
        "scrap": 1000, "cores": 8, "mats": {"Void Dust": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "All systems linked. Every bonus from any source is shared at 25% to all others.",
        "prereq": "Weapon Type Mastery"},
    "Entropy Engine": {
        "scrap": 950, "cores": 7, "mats": {"Void Dust": 2}, "tag": "ULTIMATE", "tier": 4, "slot": True,
        "desc": "Chaos power. Random bonus every 30s: +50% dmg, invincibility 3s, or full ammo.",
        "prereq": "Kill Chain Reactor"},
    "Cosmic Convergence": {
        "scrap": 1100, "cores": 8, "mats": {"Void Dust": 2}, "tag": "ECONOMY", "tier": 4, "slot": True,
        "desc": "Universal mastery. All Tier 1-2 research bonuses doubled retroactively.",
        "prereq": "Material Resonance"},
    "Omega Protocol": {
        "scrap": 1200, "cores": 10, "mats": {"Void Dust": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "Final evolution. All weapons gain +1 tier. All chassis gain +1 to every stat.",
        "prereq": "Quantum Entanglement"},
    "Singularity Drive": {
        "scrap": 1000, "cores": 8, "mats": {"Void Dust": 2}, "tag": "ULTIMATE", "tier": 4, "slot": True,
        "desc": "Black hole reactor. Kills pull nearby enemies inward. Everything orbits you.",
        "prereq": "Entropy Engine"},
    "Ascendant Form": {
        "scrap": 1100, "cores": 9, "mats": {"Void Dust": 2}, "tag": "ECONOMY", "tier": 4, "slot": True,
        "desc": "Transcend mortality. Max HP doubled. All damage +25%. You glow with power.",
        "prereq": "Cosmic Convergence"},
    "The Final Theorem": {
        "scrap": 1500, "cores": 12, "mats": {"Void Dust": 2}, "tag": "COMBAT", "tier": 4, "slot": True,
        "desc": "You solved it. Every single research bonus is permanently active, no slots needed.",
        "prereq": "Omega Protocol"},

    # =================================================================
    # ADDITIONAL ITEMS (29 items to reach 300 total)
    # =================================================================

    # --- KINETIC additions (4) ---
    "Sabot Rounds": {
        "scrap": 150, "cores": 1, "tag": "KINETIC", "tier": 1, "slot": False,
        "desc": "Discarding sabot technology. KINETIC penetration +10% vs all armor types.",
        "prereq": None},
    "Twin-Linked Barrels": {
        "scrap": 280, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Dual barrel conversion. Twin Needles and Ram Driver fire rate +20%.",
        "prereq": "Rifled Barrels"},
    "Flechette Storm": {
        "scrap": 500, "cores": 3, "mats": {"Neutronium": 1}, "tag": "KINETIC", "tier": 3, "slot": True,
        "desc": "Shotgun fires razor flechettes. Shotgun pellets pierce 1 extra target each.",
        "prereq": "Fragmentation Tips"},
    "Mass Driver Array": {
        "scrap": 280, "cores": 2, "tag": "KINETIC", "tier": 2, "slot": False,
        "desc": "Electromagnetic launch system. All KINETIC projectile size +20% (easier hits).",
        "prereq": "Tungsten Tips"},

    # --- ENERGY additions (4) ---
    "Superconductive Coils": {
        "scrap": 140, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Zero-resistance wiring. ENERGY weapons consume 10% less ammo.",
        "prereq": None},
    "Pulse Modulator": {
        "scrap": 260, "cores": 2, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Variable frequency output. Pulse Blaster and Command Pulse damage +25%.",
        "prereq": "Focused Emitters"},
    "Beam Splitter": {
        "scrap": 520, "cores": 3, "mats": {"Plasma Shard": 1}, "tag": "ENERGY", "tier": 3, "slot": True,
        "desc": "Optical fork module. Phase Laser splits into 2 parallel beams.",
        "prereq": "Photon Amplifier"},
    "Charged Particles": {
        "scrap": 150, "cores": 1, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Pre-ionized ammunition. ENERGY shots glow brighter, +8% crit chance.",
        "prereq": None},

    # --- EXPLOSIVE additions (4) ---
    "Blast Shielding": {
        "scrap": 130, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Self-damage protection. Your own explosions cannot hurt you.",
        "prereq": None},
    "Mortar Calibration": {
        "scrap": 270, "cores": 2, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Artillery computer. Siege Mortar and Heavy Cannon accuracy +25%.",
        "prereq": "Blast Compound"},
    "Minefield Protocol": {
        "scrap": 500, "cores": 3, "mats": {"Solar Ember": 1}, "tag": "EXPLOSIVE", "tier": 3, "slot": True,
        "desc": "Gravity Bomb leaves 3 proximity mines at detonation site. Mines last 10s.",
        "prereq": "Gravity Well Charge"},
    "Volatile Payload": {
        "scrap": 150, "cores": 1, "tag": "EXPLOSIVE", "tier": 1, "slot": False,
        "desc": "Unstable compounds. EXPLOSIVE kills have 15% chance for double blast.",
        "prereq": None},

    # --- ELEMENTAL additions (4) ---
    "Cryo Shards": {
        "scrap": 140, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Ice crystal fragments. Cryo-Caster and Frost Ray ammo capacity +15.",
        "prereq": None},
    "Venom Synthesis": {
        "scrap": 280, "cores": 2, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Enhanced toxin lab. Venom Spike stacks deal +20% per stack.",
        "prereq": "Toxin Amplifier"},
    "Spore Cloud": {
        "scrap": 500, "cores": 3, "mats": {"Cryo Core": 1}, "tag": "ELEMENTAL", "tier": 3, "slot": True,
        "desc": "Biological warfare. Nanite Swarm releases healing spores -- regen 1 HP/kill.",
        "prereq": "Plague Vector"},
    "Corrosive Mist": {
        "scrap": 150, "cores": 1, "tag": "ELEMENTAL", "tier": 1, "slot": False,
        "desc": "Ambient acid particles. Enemies within 60px take 0.5 passive elemental dmg/s.",
        "prereq": None},

    # --- OFFENSE additions (2) ---
    "Target Lock": {
        "scrap": 280, "cores": 2, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Sustained focus scanner. Hitting same enemy 5x marks it: +30% from all sources.",
        "prereq": "Sharpened Sights"},
    "War Machine": {
        "scrap": 130, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Combat efficiency firmware. Weapon swap has no fire-rate penalty.",
        "prereq": None},

    # --- DEFENSE additions (2) ---
    "Hull Integrity": {
        "scrap": 150, "cores": 1, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Structural analysis AI. Damage taken reduced by 1 (minimum 1 damage).",
        "prereq": None},
    "Countermeasures": {
        "scrap": 280, "cores": 2, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Electronic warfare suite. 8% chance to jam incoming projectiles (delete them).",
        "prereq": "Threat Matrix"},

    # --- MOBILITY additions (2) ---
    "Drift Control": {
        "scrap": 130, "cores": 1, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Inertia dampeners. Ship deceleration rate +30%. Tighter turns.",
        "prereq": None},
    "Retreat Thrusters": {
        "scrap": 260, "cores": 2, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Reverse burn jets. Moving backward is 80% of forward speed instead of 50%.",
        "prereq": "Quick Thrusters"},

    # --- DRONE additions (1) ---
    "Drone Recycler": {
        "scrap": 130, "cores": 1, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Salvage subroutine. Drone kills have 10% chance to drop ammo pickup.",
        "prereq": None},

    # --- ULTIMATE additions (1) ---
    "Ult Absorb": {
        "scrap": 130, "cores": 1, "tag": "ULTIMATE", "tier": 1, "slot": False,
        "desc": "Damage converter. Taking damage grants +3% ult charge per hit.",
        "prereq": None},

    # --- SURVIVAL additions (1) ---
    "Emergency Rations": {
        "scrap": 130, "cores": 1, "tag": "SURVIVAL", "tier": 1, "slot": False,
        "desc": "Supply reserve. Start each wave with 1 free health pickup in inventory.",
        "prereq": None},

    # --- COMBO additions (1) ---
    "Combo Starter": {
        "scrap": 130, "cores": 1, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Quick kill primer. First kill of each wave instantly starts combo at 2.",
        "prereq": None},

    # --- SPECIALIST additions (1) ---
    "Weak Spot Finder": {
        "scrap": 130, "cores": 1, "tag": "SUPPORT", "tier": 1, "slot": False,
        "desc": "Vulnerability scanner. IMMUNE damage type now deals 25% instead of 0%.",
        "prereq": None},

    # =============================================
    # SUPER HULL RESEARCH CHAINS (20 items, 4 per hull)
    # =============================================

    # --- SIEGE TITAN chain (DEFENSE) ---
    "Hull Reinforcement Fundamentals": {
        "scrap": 200, "cores": 2, "tag": "DEFENSE", "tier": 1, "slot": False,
        "desc": "Foundation theory for advanced hull construction. +5% hull integrity.",
        "prereq": None},
    "Gravitonic Field Theory": {
        "scrap": 500, "cores": 4, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Theoretical framework for gravity manipulation fields. +3% damage reduction.",
        "prereq": "Hull Reinforcement Fundamentals"},
    "Mass Singularity Engine": {
        "scrap": 1200, "cores": 6, "mats": {"Neutronium": 3}, "tag": "DEFENSE", "tier": 3, "slot": False,
        "desc": "Miniaturized gravity well prototype. Unstable but functional. Gravity pull on pickups +30%.",
        "prereq": "Gravitonic Field Theory"},
    "Titan Protocols": {
        "scrap": 3000, "cores": 8, "mats": {"Neutronium": 5, "Cryo Core": 3}, "tag": "DEFENSE", "tier": 4, "slot": False,
        "desc": "Complete Titan-class super hull schematics. Forge the Titan Core to activate SIEGE TITAN.",
        "prereq": "Mass Singularity Engine", "prereq_chassis": "Titan"},

    # --- WAR JUGGERNAUT chain (COMBAT) ---
    "Impact Dynamics": {
        "scrap": 200, "cores": 2, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Study of kinetic energy transfer on contact. +10% collision damage.",
        "prereq": None},
    "Kinetic Amplification Matrix": {
        "scrap": 500, "cores": 4, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Advanced ram-drive amplification framework. Ram damage +15%.",
        "prereq": "Impact Dynamics"},
    "Shockwave Resonator": {
        "scrap": 1200, "cores": 6, "mats": {"Solar Ember": 3}, "tag": "COMBAT", "tier": 3, "slot": False,
        "desc": "Experimental resonance device. Converts ram impact into expanding shockwaves. Ram kills create 30px shockwave (1 dmg).",
        "prereq": "Kinetic Amplification Matrix"},
    "Juggernaut Protocols": {
        "scrap": 3000, "cores": 8, "mats": {"Solar Ember": 4, "Cryo Core": 4}, "tag": "COMBAT", "tier": 4, "slot": False,
        "desc": "Complete Juggernaut-class super hull schematics. Forge the Juggernaut Core to activate WAR JUGGERNAUT.",
        "prereq": "Shockwave Resonator", "prereq_chassis": "Juggernaut"},

    # --- SWARM ADMIRAL chain (DRONE) ---
    "Drone Firmware Alpha": {
        "scrap": 200, "cores": 2, "tag": "DRONE", "tier": 1, "slot": False,
        "desc": "Basic drone targeting firmware upgrade. Drone fire rate +10%.",
        "prereq": None},
    "Neural Swarm Link": {
        "scrap": 500, "cores": 4, "tag": "DRONE", "tier": 2, "slot": False,
        "desc": "Networked AI allowing coordinated drone behavior. Drones share target priority.",
        "prereq": "Drone Firmware Alpha"},
    "Hive Detonation Protocol": {
        "scrap": 1200, "cores": 6, "mats": {"Plasma Shard": 3}, "tag": "DRONE", "tier": 3, "slot": False,
        "desc": "Drone self-destruct sequence. Converts defeated drones into weapons. Drones explode on death for 5 damage.",
        "prereq": "Neural Swarm Link"},
    "Swarm Protocols": {
        "scrap": 3000, "cores": 8, "mats": {"Plasma Shard": 4, "Void Dust": 3}, "tag": "DRONE", "tier": 4, "slot": False,
        "desc": "Complete Swarm Admiral-class super hull schematics. Forge the Swarm Core to activate SWARM ADMIRAL.",
        "prereq": "Hive Detonation Protocol", "prereq_chassis": "Drone Commander"},

    # --- INFERNAL HARBINGER chain (COMBAT) ---
    "Thermal Containment Basics": {
        "scrap": 200, "cores": 2, "tag": "COMBAT", "tier": 1, "slot": False,
        "desc": "Foundation principles of plasma containment. Burn aura damage +10%.",
        "prereq": None},
    "Plasma Ignition System": {
        "scrap": 500, "cores": 4, "tag": "COMBAT", "tier": 2, "slot": False,
        "desc": "Advanced ignition sequence for sustained combustion. Burn duration +20%.",
        "prereq": "Thermal Containment Basics"},
    "Inferno Catalyst": {
        "scrap": 1200, "cores": 6, "mats": {"Solar Ember": 3}, "tag": "COMBAT", "tier": 3, "slot": False,
        "desc": "Experimental catalyst. Fire jumps between targets. Burn damage spreads to nearby enemies within 50px.",
        "prereq": "Plasma Ignition System"},
    "Harbinger Protocols": {
        "scrap": 3000, "cores": 8, "mats": {"Solar Ember": 5, "Plasma Shard": 3}, "tag": "COMBAT", "tier": 4, "slot": False,
        "desc": "Complete Harbinger-class super hull schematics. Forge the Harbinger Core to activate INFERNAL HARBINGER.",
        "prereq": "Inferno Catalyst", "prereq_chassis": "Harbinger"},

    # --- VOID WRAITH chain (MOBILITY) ---
    "Phase Frequency Analysis": {
        "scrap": 200, "cores": 2, "tag": "MOBILITY", "tier": 1, "slot": False,
        "desc": "Study of inter-dimensional phase frequencies. Phase Shift duration +0.5s.",
        "prereq": None},
    "Dimensional Echo Theory": {
        "scrap": 500, "cores": 4, "tag": "MOBILITY", "tier": 2, "slot": False,
        "desc": "Theoretical basis for creating stable dimensional projections. Dash leaves a damaging afterimage (2 dmg).",
        "prereq": "Phase Frequency Analysis"},
    "Void Projection Engine": {
        "scrap": 1200, "cores": 6, "mats": {"Void Dust": 4}, "tag": "MOBILITY", "tier": 3, "slot": False,
        "desc": "Prototype engine that generates semi-stable void projections. Phase Shift fires a burst on exit.",
        "prereq": "Dimensional Echo Theory"},
    "Wraith Protocols": {
        "scrap": 3000, "cores": 8, "mats": {"Void Dust": 6, "Cryo Core": 2}, "tag": "MOBILITY", "tier": 4, "slot": False,
        "desc": "Complete Wraith-class super hull schematics. Forge the Wraith Core to activate VOID WRAITH.",
        "prereq": "Void Projection Engine", "prereq_chassis": "Wraith"},

    # =============================================
    # GUIDED LASER ARRAY RESEARCH CHAIN (3 items)
    # =============================================
    "Beam Focus Optics": {
        "scrap": 180, "cores": 2, "tag": "ENERGY", "tier": 1, "slot": False,
        "desc": "Precision optics for coherent light weapon systems. +5% energy weapon accuracy.",
        "prereq": None},
    "Target Lock Algorithms": {
        "scrap": 400, "cores": 3, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Advanced targeting AI for lock-on weapon systems. Energy weapons deal +8% to tracked targets.",
        "prereq": "Beam Focus Optics"},
    "Guided Beam Prototype": {
        "scrap": 900, "cores": 5, "mats": {"Plasma Shard": 2}, "tag": "ENERGY", "tier": 3, "slot": False,
        "desc": "Breakthrough: steerable coherent energy beams. Unlocks Guided Laser Array in Workshop.",
        "prereq": "Target Lock Algorithms"},

    # =============================================
    # DEPLOYABLE DEVICE RESEARCH CHAINS (8 items)
    # =============================================

    # --- Missile Battery (EXPLOSIVE) ---
    "Warhead Guidance Systems": {
        "scrap": 350, "cores": 3, "tag": "EXPLOSIVE", "tier": 2, "slot": False,
        "desc": "Guided warhead tracking algorithms. +8% explosive projectile accuracy.",
        "prereq": None},
    "Missile Battery Blueprint": {
        "scrap": 800, "cores": 5, "mats": {"Neutronium": 2}, "tag": "EXPLOSIVE", "tier": 3, "slot": False,
        "desc": "Autonomous missile launcher schematics. Unlocks Missile Battery in Workshop.",
        "prereq": "Warhead Guidance Systems"},

    # --- Tesla Pylon (ENERGY) ---
    "Arc Conductor Theory": {
        "scrap": 350, "cores": 3, "tag": "ENERGY", "tier": 2, "slot": False,
        "desc": "Study of sustained electrical arc propagation between conductors. +8% energy chain range.",
        "prereq": None},
    "Tesla Pylon Blueprint": {
        "scrap": 800, "cores": 5, "mats": {"Plasma Shard": 2}, "tag": "ENERGY", "tier": 3, "slot": False,
        "desc": "Deployable arc pylon schematics. Unlocks Tesla Pylon in Workshop.",
        "prereq": "Arc Conductor Theory"},

    # --- Shield Drone (DEFENSE) ---
    "Defensive Drone Protocols": {
        "scrap": 350, "cores": 3, "tag": "DEFENSE", "tier": 2, "slot": False,
        "desc": "Autonomous shielding drone coordination firmware. +5% shield recharge rate.",
        "prereq": None},
    "Shield Drone Blueprint": {
        "scrap": 800, "cores": 5, "mats": {"Cryo Core": 2}, "tag": "DEFENSE", "tier": 3, "slot": False,
        "desc": "Orbital defense drone schematics. Unlocks Shield Drone in Workshop.",
        "prereq": "Defensive Drone Protocols"},

    # --- Flame Sentry (ELEMENTAL) ---
    "Thermal Projector Design": {
        "scrap": 350, "cores": 3, "tag": "ELEMENTAL", "tier": 2, "slot": False,
        "desc": "Incendiary projector targeting systems. +8% burn damage.",
        "prereq": None},
    "Flame Sentry Blueprint": {
        "scrap": 800, "cores": 5, "mats": {"Solar Ember": 2}, "tag": "ELEMENTAL", "tier": 3, "slot": False,
        "desc": "Autonomous flame turret schematics. Unlocks Flame Sentry in Workshop.",
        "prereq": "Thermal Projector Design"},
}

# Auto-derive tag mapping (replaces SYNERGY_TAGS for lab items)
RESEARCH_TAGS = {name: data["tag"] for name, data in RESEARCH_LAB.items()}

# Tier distribution summary
RESEARCH_TIER_COUNT = {}
for _d in RESEARCH_LAB.values():
    RESEARCH_TIER_COUNT[_d["tier"]] = RESEARCH_TIER_COUNT.get(_d["tier"], 0) + 1
# Expected: T1 ~75, T2 ~120, T3 ~65, T4 ~40 = 300 total
