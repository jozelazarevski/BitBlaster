import pygame
import os as _os

WIDTH, HEIGHT = 1920, 1080
FPS = 60
SAVE_FILE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "bit_blaster_save.json")
CHECKPOINT_INTERVAL = 5  # save checkpoint every N waves
MAX_WAVE = 200  # Victory at wave 200

SPAWN_EVENT = pygame.USEREVENT + 1

# --- Sprite Sheet Loading ---
# These constants are used by _load_border_sheet() in sprites.py for BLUEPRINT sheets
# (chassis, etc.) which have PINK divider lines. Enemy sprite sheets use their own
# config from sprite_assignments.json (brown borders: 139, 60, 25).
# SPRITE_BG_COLOR: the exact (R, G, B) of the sprite sheet background.
# SPRITE_BG_TOLERANCE: per-channel tolerance for matching the background color.
# SPRITE_GREEN_HEURISTIC: also remove pixels where green dominates by this margin.
# SPRITE_BORDER_COLOR: (R, G, B) of the pink divider lines in BLUEPRINT sheets.
# SPRITE_BORDER_TOLERANCE: per-channel tolerance for border color matching.
SPRITE_BG_COLOR = (0, 255, 0)
SPRITE_BG_TOLERANCE = 40
SPRITE_GREEN_HEURISTIC = 80       # green channel must dominate R and B by this much
SPRITE_BORDER_COLOR = (255, 206, 227)  # pink dividers in blueprint sheets only
SPRITE_BORDER_TOLERANCE = 30

# --- Ship Glow ---
SHIP_GLOW_RADIUS = 56  # glow radius in pixels (tight around ship)
SHIP_GLOW_COLOR = (20, 100, 180)  # base glow color (cyan-blue)
SHIP_GLOW_PEAK_ALPHA = 80  # max alpha at center

# --- Base & Entity Colors ---
PLAYER_COLOR = (0, 255, 255); ENEMY_COLOR = (255, 50, 100)
SNIPER_COLOR = (50, 255, 100); BRUTE_COLOR = (200, 50, 50)
BOSS_COLOR = (150, 50, 255); OVERDRIVE_COLOR = (255, 255, 255)
HEALTH_COLOR = (0, 255, 100); AMMO_COLOR = (255, 200, 0); ULT_COLOR = (200, 50, 255)
# Per-ultimate visual theme colors
ULT_COLORS = {
    "Chronos Sphere": (100, 200, 255),    # ice blue - time freeze
    "Aegis Core": (255, 220, 80),          # gold - invincibility
    "Death Blossom": (50, 255, 100),       # green - elemental burst
    "Blood Nova": (220, 30, 60),           # crimson - life drain
    "Rage Mode": (255, 80, 0),             # orange-red - fury
    "Fortress": (100, 200, 255),           # cyan - shield
    "Phase Shift": (160, 120, 255),        # purple - dimensional
    "Swarm Strike": (255, 220, 100),       # gold - drone swarm
    "Orbital Cannon": (200, 200, 240),     # silver-white - beam
    "Void Rift": (180, 50, 255),           # dark purple - void
    "Doomsday Pulse": (255, 80, 30),       # fire red - incinerate
    "Plunder Storm": (255, 180, 50),       # amber - plunder
    "Divine Shield": (220, 200, 255),      # holy white-purple
    "Venom Burst": (120, 255, 50),         # toxic green
    "Meteor Strike": (255, 140, 60),       # meteor orange
    "Mirror Image": (150, 220, 255),       # holographic cyan
    "Unstoppable": (255, 200, 50),         # battering gold
}
SHIELD_COLOR = (100, 200, 255)
DATA_CORE_COLOR = (255, 50, 150); SCRAP_COLOR = (180, 180, 200)

# --- Damage Type Colors ---
KINETIC_COLOR = (255, 255, 200)
ENERGY_COLOR = (0, 150, 255)
EXPLOSIVE_COLOR = (255, 100, 0)
ELEMENTAL_COLOR = (50, 255, 100)

# --- Behavior-Specific Bullet Styles ---
# Each behavior that fires bullets gets a unique visual identity.
# "color": RGB, "trail": trail length in px, "size": bullet radius,
# "label": display name for fleet announcements, "width": trail line width
BEHAVIOR_BULLET_STYLES = {
    "strafe":   {"color": (0, 220, 220),   "trail": 6,  "size": 3, "width": 1, "label": "Blasters"},
    "snipe":    {"color": (100, 255, 80),   "trail": 16, "size": 2, "width": 2, "label": "Snipers"},
    "orbit":    {"color": (255, 180, 50),   "trail": 8,  "size": 4, "width": 1, "label": "Gunships"},
    "teleport": {"color": (180, 80, 255),   "trail": 12, "size": 3, "width": 1, "label": "Phase Bolts"},
    "tank":     {"color": (255, 100, 60),   "trail": 4,  "size": 5, "width": 2, "label": "Heavy Cannons"},
}

# Behavior fleet labels and display colors for wave announcements (all types)
BEHAVIOR_FLEET_LABELS = {
    "rush":     "Rushers",
    "strafe":   "Fighters",
    "snipe":    "Snipers",
    "orbit":    "Gunships",
    "teleport": "Warpers",
    "swarm":    "Swarm",
    "bomb":     "Bombers",
    "tank":     "Tanks",
}
BEHAVIOR_FLEET_COLORS = {
    "rush":     (255, 80, 80),     # aggressive red
    "strafe":   (0, 220, 220),     # matches bullet cyan
    "snipe":    (100, 255, 80),    # matches bullet lime
    "orbit":    (255, 180, 50),    # matches bullet amber
    "teleport": (180, 80, 255),    # matches bullet purple
    "swarm":    (200, 200, 100),   # yellow-green horde
    "bomb":     (255, 160, 50),    # explosive orange
    "tank":     (255, 100, 60),    # matches bullet red-orange
}

# --- Engine Flame Configuration Per Behavior ---
# Fractional positions (relative to radius) where engines sit on the sprite.
# Sprites face UP: positive y = tail = engine location.
# "pos": list of (lateral_offset, rear_offset), "size": engine radius fraction,
# "flame_len": max flame length as fraction of radius at full thrust.
BEHAVIOR_ENGINE_POS = {
    "rush":     {"pos": [(-0.2, 0.6), (0.2, 0.6)], "size": 0.07, "flame_len": 0.5},
    "strafe":   {"pos": [(-0.43, 0.56), (0.43, 0.56)], "size": 0.06, "flame_len": 0.4},
    "snipe":    {"pos": [(0, 0.6)], "size": 0.08, "flame_len": 0.55},
    "orbit":    {"pos": [(-0.3, 0.58), (0, 0.62), (0.3, 0.58)], "size": 0.06, "flame_len": 0.35},
    "teleport": {"pos": [(0, 0.55)], "size": 0.08, "flame_len": 0.4},
    "swarm":    {"pos": [(0, 0.58)], "size": 0.08, "flame_len": 0.35},
    "bomb":     {"pos": [(0, 0.55)], "size": 0.08, "flame_len": 0.3},
    "tank":     {"pos": [(-0.3, 0.62), (0, 0.66), (0.3, 0.62)], "size": 0.08, "flame_len": 0.35},
}

# Engine flame color layers (base to tip): white-hot core -> yellow -> orange -> red
ENGINE_FLAME_CORE = (255, 255, 240)   # white-hot center
ENGINE_FLAME_MID = (255, 200, 80)     # bright yellow-orange
ENGINE_FLAME_OUTER = (255, 120, 20)   # orange
ENGINE_FLAME_TIP = (180, 50, 5)       # dark red tip
ENGINE_FLAME_FLICKER_SPEED = 0.012    # sin wave speed for flicker
ENGINE_FLAME_FLICKER_AMP = 0.25       # flicker amplitude (0-1 range)

PARTICLE_COLOR = (255, 150, 50)

# --- Physics Constants ---
PLAYER_MASS = 5.0
ASTEROID_MASS_LARGE = 12.0
ASTEROID_MASS_MEDIUM = 6.0
ASTEROID_MASS_SMALL = 2.0
ENEMY_MASS_BASE = 3.0
BOSS_MASS = 50.0
BULLET_MASS = 0.3
PICKUP_MASS = 0.5

RESTITUTION_AST_AST = 0.7
RESTITUTION_AST_PLAYER = 0.5
RESTITUTION_AST_ENEMY = 0.6

SHIP_DRAG = 0.86
SHIP_COLLISION_DRAG = 0.7
SHIP_BOUNDARY_SPRING = 0.3

ASTEROID_MAX_VEL = 6.0
ASTEROID_MIN_VEL = 0.3

GWELL_AFFECT_ASTEROIDS = True
GWELL_AFFECT_PICKUPS = True
GWELL_ASTEROID_PULL = 0.6
GWELL_PICKUP_PULL = 0.8

EXPLOSION_PUSH_FORCE = 8.0

# --- Weapon Recoil (w_id -> kick strength, 0 = no recoil) ---
WEAPON_RECOIL = {
    2: 1.2,   # Heavy Cannon
    9: 1.8,   # Siege Mortar
    10: 1.5,  # Railgun
    14: 0.8,  # Missile Pod
    15: 2.0,  # Nuke
    19: 0.6,  # Flak Cannon
    23: 1.0,  # Gravity Bomb
    25: 1.0,  # Hellfire Lance
    29: 1.4,  # Siege Breaker
    33: 1.2,  # Ion Cannon
}

# --- Sector Backgrounds (cycle every 5 waves) ---
# Each sector: bg = dark fill color, star = (r_mult, g_mult, b_mult) for star tinting, name for HUD
SECTOR_THEMES = [
    {"name": "Deep Navy",        "bg": (2,   6,  38), "star": (0.4, 0.5,  1.0)},    # navy #000871 darkened
    {"name": "Sapphire Drift",   "bg": (4,  16,  48), "star": (0.3, 0.6,  1.0)},    # sapphire #0F52BA darkened
    {"name": "Azure Expanse",    "bg": (2,  22,  50), "star": (0.35, 0.7, 1.0)},    # azure #007FFF darkened
    {"name": "Persian Depths",   "bg": (8,  14,  46), "star": (0.5, 0.55, 1.0)},    # persian #2438BD darkened
    {"name": "Cerulean Reach",   "bg": (2,  26,  44), "star": (0.3, 0.75, 0.95)},   # cerulean #007BA7 darkened
    {"name": "Electric Rift",    "bg": (12, 18,  50), "star": (0.5, 0.65, 1.0)},    # electric #5268FF darkened
    {"name": "Aqua Shallows",    "bg": (2,  32,  48), "star": (0.3, 0.9,  1.0)},    # aqua #0AFFFF darkened
    {"name": "Celeste Void",     "bg": (16, 30,  48), "star": (0.6, 0.85, 1.0)},    # celeste #ADFFFF darkened
]
SECTOR_WAVE_LENGTH = 5  # waves per sector before cycling
SECTOR_TRANSITION_FRAMES = 90  # smooth blend duration between sectors

# --- Wave Environments ---
WAVE_ENVIRONMENTS = {
    "normal":        {"ast_density": 1.0, "tint": None},
    "asteroid_belt": {"ast_density": 3.0, "tint": None},
    "nebula":        {"ast_density": 0.5, "tint": (40, 20, 60)},
    "solar_flare":   {"ast_density": 1.0, "tint": (60, 30, 0)},
}
WAVE_ENV_WEIGHTS = {"normal": 50, "asteroid_belt": 20, "nebula": 15, "solar_flare": 15}

# --- Run Modifiers ---
RUN_MODIFIERS = {
    "glass_cannon":  {"label": "GLASS CANNON",  "desc": "2x damage, 50% HP",                "dmg_mult": 2.0, "hp_mult": 0.5, "unlock_wave": 10},
    "scavenger":     {"label": "SCAVENGER",      "desc": "+100% pickup range, -25% damage",  "magnet_mult": 2.0, "dmg_mult": 0.75, "unlock_wave": 10},
    "berserker":     {"label": "BERSERKER",      "desc": "+1% damage per kill, resets on hit","special": "berserker", "unlock_wave": 20},
    "minimalist":    {"label": "MINIMALIST",     "desc": "1 weapon slot, 3x damage",         "slots": 1, "dmg_mult": 3.0, "unlock_wave": 20},
    "lucky":         {"label": "LUCKY",          "desc": "+50% crit, +100% material drops",  "crit_mult": 1.5, "mat_mult": 2.0, "unlock_wave": 30},
}

# --- UI Theme ---
UI_BG = (10, 20, 35, 180); UI_BORDER = (0, 255, 255); UI_ACCENT = (255, 0, 255)
SCANLINE_COLOR = (255, 255, 255, 15)

# --- Text Readability Tiers ---
TEXT_DISABLED  = (165, 165, 180)   # Locked/disabled items
TEXT_SECONDARY = (200, 200, 215)   # Hints, scroll counts, inactive descriptions
TEXT_HINT      = (220, 220, 235)   # Footer hints, stat labels
TEXT_NORMAL    = (240, 240, 248)   # Descriptions, readable text
TEXT_BRIGHT    = (255, 255, 255)   # Selected/active descriptions, headers
TAB_INACTIVE   = (165, 165, 180)   # Inactive tab labels

# --- Semantic UI Colors ---
CLR_PANEL_BG    = (25, 28, 38)     # Right panel / card backgrounds
CLR_PANEL_DARK  = (18, 22, 32)     # Darker inset areas (sub-cards)
CLR_ROW_BG      = (20, 25, 35)     # List row backgrounds
CLR_ROW_HOVER   = (30, 40, 55)     # Selected row highlight
CLR_DIVIDER     = (50, 55, 65)     # Section dividers
CLR_BADGE_BG    = (40, 45, 55)     # Default badge background
CLR_BAR_BG      = (15, 15, 25)     # Progress/stat bar backgrounds
CLR_SUCCESS     = (80, 200, 100)   # Affordable, unlocked, equipped
CLR_ERROR       = (200, 80, 80)    # Locked, unaffordable
CLR_WARNING     = (255, 180, 80)   # Caution, cost warnings
CLR_INFO        = (100, 200, 255)  # Info highlights, active tab default
CLR_GOLD        = (255, 220, 100)  # Currency, premium items

# --- Font Size Tiers ---
FONT_TITLE  = 32   # Screen titles, detail panel names
FONT_HEADER = 28   # Section headers, large labels
FONT_BODY   = 24   # Primary text, list item names
FONT_SMALL  = 19   # Descriptions, secondary text
FONT_TINY   = 17   # Badges, hints, metadata

# --- Layout Constants (1920x1080) ---
LIST_W = 720           # Left panel width for list+detail screens
LIST_X = 50            # Left panel x offset
DP_GAP = 15            # Gap between left and right panels
DP_MARGIN = 20         # Inner padding for right panel content
DP_CONTENT_W = 480     # Max width for text/content columns in right panel
DP_BAR_W = 400         # Max width for stat/progress bars
SHIP_PREVIEW_SZ = 128  # Ship sprite size on detail panels

COPILOTS = {
    "None": {"desc": "The void answers to no one. Fly solo, trust your instincts.", "color": (100, 100, 100), "cost": 0, "unlock_boss": None},
    "Vex": {"desc": "Crimson targeting drone from the Shadow Wars. Auto-locks the highest HP enemy on screen.", "color": (255, 50, 50), "cost": 2000, "unlock_boss": "Sentinel"},
    "Mira": {"desc": "Scavenger AI salvaged from the Frontier Wastes. Doubles all scrap drops.", "color": ELEMENTAL_COLOR, "cost": 2000, "unlock_boss": "Sentinel"},
    "Jax": {"desc": "Prototype shieldbot from Sentinel labs. Projects a frontal bullet-deletion field.", "color": (255, 255, 255), "cost": 2500, "unlock_boss": "Ironclad"},
    "Kael": {"desc": "Rogue hunter-killer drone built to slay titans. Bosses take +50% damage.", "color": EXPLOSIVE_COLOR, "cost": 3000, "unlock_boss": "Wraith Queen"}
}

PERM_UPGRADES = {
    "health": {"name": "Titanium Hull", "base_cost": 1000, "max_level": 10, "desc": "Reinforced plating forged from salvaged dreadnought armor. Max HP +1."},
    "speed": {"name": "Better Servos", "base_cost": 1000, "max_level": 8, "desc": "Military-grade actuators stripped from a dead pilot's interceptor. Speed +10%."},
    "dash": {"name": "Dash Capacitors", "base_cost": 1000, "max_level": 6, "desc": "Overclocked capacitor banks salvaged from the Wraith fleet. Dash cooldown -15%."},
    "ammo": {"name": "Ammo Belts", "base_cost": 1000, "max_level": 10, "desc": "Expanded munitions feed from decommissioned siege platforms. Max ammo +20."},
    "magnet": {"name": "Magnetism", "base_cost": 2000, "max_level": 5, "desc": "Tractor beam array salvaged from an ancient cargo hauler. Pickup range +50%."},
    "scrapper": {"name": "Scrapper", "base_cost": 2000, "max_level": 5, "desc": "Nano-disassembly suite that extracts every useful atom from wreckage. Scrap yield +20%."},
    "hardlight": {"name": "Hardlight Plate", "base_cost": 3000, "max_level": 3, "desc": "Crystallized light matrix that absorbs one fatal blow per wave."},
    "thrift": {"name": "Thrift", "base_cost": 3000, "max_level": 3, "desc": "Black-market ammo recycler that scavenges usable rounds from enemy wreckage."},
    "overcharge": {"name": "Over-charger", "base_cost": 4000, "max_level": 5, "desc": "Prototype power coupling that supercharges your ultimate reactor. Ult charge rate +20%."},
    "bargain": {"name": "Bargain Hunter", "base_cost": 4000, "max_level": 3, "desc": "Encrypted trade network access. Black market connections cut shop prices 10%."},
    "credit_boost": {"name": "Trade Routes", "base_cost": 2000, "max_level": 5, "desc": "Stolen star charts revealing hidden commerce lanes. Credits earned +15%."},
    "crit": {"name": "Precision Core", "base_cost": 3000, "max_level": 10, "desc": "Neural-linked targeting computer from an elite assassin's ship. Crit chance +3%."},
    "mat_find": {"name": "Mineral Scanner", "base_cost": 3000, "max_level": 5, "desc": "Deep-spectrum resonance array that highlights rare mineral signatures. Material drops +15%."},
    "regen": {"name": "Auto-Repair", "base_cost": 5000, "max_level": 3, "desc": "Self-replicating nanobots that slowly patch hull breaches. Heal 1 HP per 45s."},
    "multi_drop": {"name": "Salvage Expert", "base_cost": 4000, "max_level": 5, "desc": "Advanced tractor algorithms that snag extra loot from the wreckage. Double drop chance +10%."},
}

# ===================================================================
# SHOP SUPPLY - Per-run consumables (purchased before each run, consumed in combat)
# discover: key into DISCOVERY_CONDITIONS for when item becomes visible
# ===================================================================
SHOP_SUPPLIES = {
    "health_pack": {
        "name": "Emergency Health Pack", "cost": 400, "max_qty": 3,
        "desc": "Nano-stitched trauma kit. Start the run with +1 health pickup.",
        "effect": "start_health", "value": 1,
        "discover": "wave_5",
    },
    "ammo_crate": {
        "name": "Ammo Resupply Crate", "cost": 500, "max_qty": 3,
        "desc": "Standardized munitions container. Start with +25 ammo for all weapons.",
        "effect": "start_ammo", "value": 25,
        "discover": "wave_3",
    },
    "shield_cell": {
        "name": "Shield Cell", "cost": 800, "max_qty": 2,
        "desc": "Hardlight barrier generator. Start with 1 absorb shield charge.",
        "effect": "start_shield", "value": 1,
        "discover": "boss_sentinel",
    },
    "overcharge_cell": {
        "name": "Overcharge Cell", "cost": 1000, "max_qty": 1,
        "desc": "Volatile power surge. Start with 10s damage boost (+30% all damage).",
        "effect": "start_dmg_boost", "value": 10,
        "discover": "wave_10",
    },
    "radar_sweep": {
        "name": "Radar Sweep", "cost": 600, "max_qty": 2,
        "desc": "Pulse scanner reveals all enemies for 5s at wave start.",
        "effect": "start_radar", "value": 5,
        "discover": "elite_kills_5",
    },
    "emergency_flare": {
        "name": "Emergency Flare", "cost": 700, "max_qty": 1,
        "desc": "Magnetic flare attracts all pickups once per run (auto-triggers below 2 HP).",
        "effect": "pickup_magnet_once", "value": 1,
        "discover": "pickups_100",
    },
    "cryo_grenade": {
        "name": "Cryo Grenade", "cost": 1200, "max_qty": 1,
        "desc": "Flash-freeze ordnance. Freeze all enemies for 3s once per run.",
        "effect": "freeze_all_once", "value": 3,
        "discover": "boss_wraith_queen",
    },
    "decoy_drone": {
        "name": "Decoy Drone", "cost": 900, "max_qty": 2,
        "desc": "Holographic lure draws enemy fire for 10s.",
        "effect": "start_decoy", "value": 10,
        "discover": "wave_15",
    },
    "scrap_booster": {
        "name": "Scrap Booster", "cost": 600, "max_qty": 2,
        "desc": "Magnetic trawler net. +20% scrap yield for the entire run.",
        "effect": "scrap_mult", "value": 0.20,
        "discover": "total_scraps_500",
    },
    "ult_primer": {
        "name": "Ultimate Primer", "cost": 1000, "max_qty": 1,
        "desc": "Pre-charged capacitor. Start with 25% ultimate charge.",
        "effect": "start_ult", "value": 0.25,
        "discover": "wave_20",
    },
}

# ===================================================================
# SHOP EQUIPMENT - Permanent gear (one-time purchase, passive effects)
# Levelable equipment has max_level > 1
# ===================================================================
SHOP_EQUIPMENT = {
    "auto_magnet": {
        "name": "Graviton Attractor", "cost": 5000, "max_level": 3,
        "desc": "Passive pickup magnet. +60px attraction range per level.",
        "effect": "pickup_range", "value": 60,
        "discover": "pickups_100",
    },
    "ammo_recycler": {
        "name": "Ammo Recycler", "cost": 7000, "max_level": 3,
        "desc": "Nano-fabrication unit. 3% free shot chance per level.",
        "effect": "free_shot_chance", "value": 0.03,
        "discover": "ammo_empty_3",
    },
    "combat_stim": {
        "name": "Combat Stimulant", "cost": 9000, "max_level": 1,
        "desc": "Adrenaline injector. +10% damage when below 50% HP.",
        "effect": "low_hp_dmg", "value": 0.10,
        "discover": "survive_low_hp_5",
    },
    "scrap_compressor": {
        "name": "Scrap Compressor", "cost": 6000, "max_level": 3,
        "desc": "Salvage optimizer. +10% scrap yield per level.",
        "effect": "scrap_mult", "value": 0.10,
        "discover": "total_scraps_500",
    },
    "hardened_cockpit": {
        "name": "Hardened Cockpit", "cost": 10000, "max_level": 1,
        "desc": "Reinforced command module. Immune to screen shake stun effects.",
        "effect": "stun_immune", "value": True,
        "discover": "boss_ironclad",
    },
    "core_extractor": {
        "name": "Core Extractor", "cost": 8000, "max_level": 3,
        "desc": "Precision mining beam. +15% data core drop chance per level.",
        "effect": "core_chance", "value": 0.15,
        "discover": "boss_sentinel",
    },
    "adaptive_plating": {
        "name": "Adaptive Plating", "cost": 10000, "max_level": 2,
        "desc": "Smart armor that learns from hits. -5% damage taken per level.",
        "effect": "dmg_reduction", "value": 0.05,
        "discover": "wave_15",
    },
    "threat_detector": {
        "name": "Threat Detector", "cost": 5000, "max_level": 1,
        "desc": "Early warning system. Shows enemy health bars at all times.",
        "effect": "show_hp_bars", "value": True,
        "discover": "wave_10",
    },
    "overclock_module": {
        "name": "Overclock Module", "cost": 9000, "max_level": 2,
        "desc": "Engine overdriver. +5% movement speed per level.",
        "effect": "speed_bonus", "value": 0.05,
        "discover": "elite_kills_10",
    },
    "material_scanner": {
        "name": "Material Scanner", "cost": 7000, "max_level": 3,
        "desc": "Deep-spectrum probe. +10% celestial material drop rate per level.",
        "effect": "mat_drop_rate", "value": 0.10,
        "discover": "boss_hive_mind",
    },
}

# ===================================================================
# SHOP ALIEN TECH - Exotic alien technology (permanent, unlocked via combat)
# Powerful late-game upgrades discovered through boss kills and milestones
# ===================================================================
SHOP_ALIEN_TECH = {
    "quantum_shield": {
        "name": "Quantum Phase Shield", "cost": 6000, "max_level": 2,
        "desc": "Exotic shield matrix that phases through hostile dimensions. 8% phase dodge chance per level.",
        "effect": "phase_dodge", "value": 0.08,
        "discover": "boss_sentinel",
    },
    "plasma_converter": {
        "name": "Plasma Converter", "cost": 8000, "max_level": 2,
        "desc": "Alien matter-to-energy converter. Reclaim 2 ammo per enemy kill per level.",
        "effect": "ammo_on_kill", "value": 2,
        "discover": "wave_10",
    },
    "void_siphon": {
        "name": "Void Siphon", "cost": 10000, "max_level": 1,
        "desc": "Dark energy leech. Drain 1 HP from bosses every 2 seconds.",
        "effect": "boss_drain", "value": 1,
        "discover": "boss_ironclad",
    },
    "neural_link": {
        "name": "Neural Uplink", "cost": 9000, "max_level": 2,
        "desc": "Telepathic drone interface. Drones fire 20% faster per level.",
        "effect": "drone_fire_rate", "value": 0.20,
        "discover": "wave_15",
    },
    "gravity_lens": {
        "name": "Gravity Lens", "cost": 12000, "max_level": 2,
        "desc": "Graviton-warped targeting optic. +20% critical hit damage per level.",
        "effect": "crit_dmg", "value": 0.20,
        "discover": "boss_wraith_queen",
    },
    "chrono_stabilizer": {
        "name": "Chrono Stabilizer", "cost": 15000, "max_level": 1,
        "desc": "Temporal field generator. Slows enemy bullets by 15% within 150px of your ship.",
        "effect": "bullet_slow", "value": 0.15,
        "discover": "wave_20",
    },
    "bio_regenerator": {
        "name": "Bio-Regenerator", "cost": 12000, "max_level": 2,
        "desc": "Living alien tissue that mends hull fractures. Regenerate 1 HP per 30 seconds per level.",
        "effect": "regen_hp", "value": 1,
        "discover": "boss_hive_mind",
    },
    "dark_matter_rounds": {
        "name": "Dark Matter Rounds", "cost": 20000, "max_level": 2,
        "desc": "Dimensionally-unstable ammunition. +8% armor piercing per level against all enemies.",
        "effect": "armor_pierce", "value": 0.08,
        "discover": "boss_overlord",
    },
    # --- Pirate Marauder alien tech (unlocked by defeating pirate marauders) ---
    "evasion_matrix": {
        "name": "Evasion Matrix", "cost": 8000, "max_level": 2,
        "desc": "Stolen pirate reflex enhancer. 5% passive dodge chance per level against enemy bullets.",
        "effect": "passive_dodge", "value": 0.05,
        "discover": "pirate_defeated",
    },
    "plunder_protocol": {
        "name": "Plunder Protocol", "cost": 10000, "max_level": 2,
        "desc": "Pirate salvage algorithms. +10% bonus credits and material drops per level from all kills.",
        "effect": "plunder_bonus", "value": 0.10,
        "discover": "pirate_defeated_3",
    },
    "marauder_engine": {
        "name": "Marauder Engine", "cost": 12000, "max_level": 2,
        "desc": "Overclocked pirate thruster. +15% dash distance and -15% dash cooldown per level.",
        "effect": "dash_enhance", "value": 0.15,
        "discover": "pirate_defeated_5",
    },
    "pirate_jammer": {
        "name": "Signal Jammer", "cost": 15000, "max_level": 2,
        "desc": "Pirate ECM array. Enemies within 150px fire 15% slower per level.",
        "effect": "enemy_slow_aura", "value": 0.15,
        "discover": "pirate_defeated_10",
    },
}

# ===================================================================
# DISCOVERY CONDITIONS - maps condition keys to check logic
# type: wave_reached, boss_defeated, stat_reached
# ===================================================================
DISCOVERY_CONDITIONS = {
    "wave_3":         {"type": "wave_reached", "value": 3, "hint": "Reach wave 3"},
    "wave_5":         {"type": "wave_reached", "value": 5, "hint": "Reach wave 5"},
    "wave_10":        {"type": "wave_reached", "value": 10, "hint": "Reach wave 10"},
    "wave_15":        {"type": "wave_reached", "value": 15, "hint": "Reach wave 15"},
    "wave_20":        {"type": "wave_reached", "value": 20, "hint": "Reach wave 20"},
    "boss_sentinel":  {"type": "boss_defeated", "value": "Sentinel", "hint": "Defeat Sentinel"},
    "boss_ironclad":  {"type": "boss_defeated", "value": "Ironclad", "hint": "Defeat Ironclad"},
    "boss_wraith_queen": {"type": "boss_defeated", "value": "Wraith Queen", "hint": "Defeat Wraith Queen"},
    "boss_hive_mind": {"type": "boss_defeated", "value": "Hive Mind", "hint": "Defeat Hive Mind"},
    "boss_overlord":  {"type": "boss_defeated", "value": "Overlord", "hint": "Defeat the Overlord"},
    "wave_25":        {"type": "wave_reached", "value": 25, "hint": "Reach wave 25"},
    "elite_kills_5":  {"type": "stat_reached", "stat": "elite_kills", "value": 5, "hint": "Defeat 5 elite enemies"},
    "elite_kills_10": {"type": "stat_reached", "stat": "elite_kills", "value": 10, "hint": "Defeat 10 elite enemies"},
    "pickups_100":    {"type": "stat_reached", "stat": "total_pickups", "value": 100, "hint": "Collect 100 pickups"},
    "total_scraps_500": {"type": "stat_reached", "stat": "total_scraps", "value": 500, "hint": "Collect 500 scraps"},
    "ammo_empty_3":   {"type": "stat_reached", "stat": "ammo_empty_count", "value": 3, "hint": "Run out of ammo 3 times"},
    "survive_low_hp_5": {"type": "stat_reached", "stat": "survive_low_hp", "value": 5, "hint": "Survive 5 waves below 50% HP"},
    # Pirate Marauder discoveries
    "pirate_defeated":    {"type": "stat_reached", "stat": "pirate_kills", "value": 1,  "hint": "Defeat a Pirate Marauder"},
    "pirate_defeated_3":  {"type": "stat_reached", "stat": "pirate_kills", "value": 3,  "hint": "Defeat 3 Pirate Marauders"},
    "pirate_defeated_5":  {"type": "stat_reached", "stat": "pirate_kills", "value": 5,  "hint": "Defeat 5 Pirate Marauders"},
    "pirate_defeated_10": {"type": "stat_reached", "stat": "pirate_kills", "value": 10, "hint": "Defeat 10 Pirate Marauders"},
}

CHASSIS = {
    "Standard": {"hp": 0, "speed": 0, "dash": 0, "color": PLAYER_COLOR, "cost": 0, "ult": "Chronos Sphere",
                  "desc": "Balanced starter ship. No stat penalties, works with any weapon or playstyle. Good for learning the game.",
                  "when": "Pick this if you want flexibility. No weaknesses, no extremes. Ultimate freezes all enemies for 5 seconds."},
    "Tank": {"hp": 2, "speed": -1.5, "dash": -40, "color": EXPLOSIVE_COLOR, "cost": 4000, "ult": "Aegis Core",
             "desc": "Extra +2 HP lets you survive hits that kill other ships. Slower speed and dash mean you dodge less, but you outlast everything.",
             "when": "Pick this if you take too many hits. You trade speed for raw survivability. Ultimate grants 10 seconds of total invincibility."},
    "Ninja": {"hp": -1, "speed": 2.0, "dash": 40, "color": ELEMENTAL_COLOR, "cost": 4000, "ult": "Death Blossom",
              "desc": "Fastest ship with longest dash. Only 1 less HP but you die fast if you stop moving. Built for dodging, not tanking.",
              "when": "Pick this if you rely on dodging over armor. Ultimate fires 36 piercing shots in all directions, clearing the screen instantly."},
    "Vampire": {"hp": -1, "speed": 0.5, "dash": 0, "color": (180, 0, 60), "cost": 5500, "ult": "Blood Nova",
                "desc": "PASSIVE: 3% chance to heal +1 HP on every kill. The more you kill, the longer you survive. Slightly faster, 1 less starting HP.",
                "when": "Pick this if you can maintain a high kill rate. Self-healing means you never need health pickups. Ultimate damages all enemies on screen and heals you."},
    "Berserker": {"hp": 1, "speed": 1.0, "dash": 20, "color": (255, 80, 0), "cost": 6000, "ult": "Rage Mode",
                  "desc": "PASSIVE: Damage scales up as HP drops. At half HP you deal 2x damage, at 1 HP you deal 3x. Extra HP and speed help you survive the risk.",
                  "when": "Pick this for high-risk, high-reward play. Stay low HP for massive damage. Ultimate triples ALL damage for 8 seconds."},
    "Sentinel": {"hp": 3, "speed": -2.0, "dash": -60, "color": SHIELD_COLOR, "cost": 7000, "ult": "Fortress",
                 "desc": "PASSIVE: Hardlight shield auto-regenerates every 10 seconds, absorbing one hit of any damage. +3 HP makes you very hard to kill.",
                 "when": "Pick this if you want maximum defense. Free hit absorb every 10s means chip damage barely matters. Ultimate grants a 10s reflective shield."},
    "Wraith": {"hp": -2, "speed": 3.0, "dash": 60, "color": (160, 120, 255), "cost": 8000, "ult": "Phase Shift",
               "desc": "Extreme glass cannon: fastest speed and dash in the game, but only 2 HP less to work with. One mistake and you die.",
               "when": "Pick this if you never get hit. Pure speed build for expert players. Ultimate makes you intangible for 5 seconds, phasing through everything."},
    "Drone Commander": {"hp": 0, "speed": -0.5, "dash": -10, "color": (255, 220, 100), "cost": 10000, "ult": "Swarm Strike",
                        "desc": "PASSIVE: Extra combat drones orbit you and auto-fire at enemies. More drones at higher levels. Your fleet fights for you.",
                        "when": "Pick this if you want AI allies doing damage for you. Drones target enemies independently. Ultimate doubles your drone count and fires 8 homing missiles."},
    "Titan": {"hp": 5, "speed": -3.0, "dash": -80, "color": (200, 200, 220), "cost": 12000, "ult": "Orbital Cannon",
              "desc": "Highest HP in the game (+5). Slowest ship, worst dash. A crawling fortress that can eat dozens of hits before going down.",
              "when": "Pick this if you want to be unkillable. You rely on firepower over agility. Ultimate hits EVERY enemy on screen for massive damage."},
    "Phantom": {"hp": -2, "speed": 2.5, "dash": 50, "color": (180, 100, 255), "cost": 8500, "ult": "Void Rift",
                "desc": "Stealth fighter with very fast speed. Less HP but hard to pin down. Built for ambush tactics and hit-and-run strikes.",
                "when": "Pick this for stealth gameplay. Strike from the shadows, vanish, repeat. Ultimate opens a gravity vortex that pulls enemies in and shreds them."},
    "Harbinger": {"hp": 2, "speed": -0.5, "dash": -20, "color": (255, 50, 50), "cost": 10000, "ult": "Doomsday Pulse",
                  "desc": "PASSIVE: Enemies near you take burn damage over time just from being close. Extra HP lets you get in their face safely.",
                  "when": "Pick this for area denial. Enemies melt as they approach you. Ultimate incinerates the entire battlefield with a massive fire explosion."},
    "Corsair": {"hp": 0, "speed": 1.5, "dash": 30, "color": (255, 160, 50), "cost": 7000, "ult": "Plunder Storm",
                "desc": "PASSIVE: Bonus credits and ammo drops from kills. Faster speed, good dash. You get richer faster than any other ship.",
                "when": "Pick this to earn credits fast and fund upgrades quicker. Great for economy runs. Ultimate rains stolen ordnance across the entire battlefield."},
    "Valkyrie": {"hp": 1, "speed": 1.0, "dash": 10, "color": (220, 180, 255), "cost": 8000, "ult": "Divine Shield",
                 "desc": "PASSIVE: Once per wave, auto-revives on death with a second chance. Extra HP and speed make it forgiving. You get to make one fatal mistake free.",
                 "when": "Pick this if you want a safety net. Auto-revive lets you push harder without fear of instant death. Ultimate blocks all damage for 6 seconds."},
    "Scorpion": {"hp": -1, "speed": 1.5, "dash": 20, "color": (180, 255, 50), "cost": 6500, "ult": "Venom Burst",
                 "desc": "PASSIVE: Weapons apply poison stacks on hit. Poison deals damage over time, stacking with each hit. Good speed, slightly less HP.",
                 "when": "Pick this for damage-over-time builds. Poison stacks melt tanky enemies and bosses. Ultimate detonates ALL active poison stacks at once for burst damage."},
    "Colossus": {"hp": 4, "speed": -2.5, "dash": -70, "color": (100, 160, 200), "cost": 11000, "ult": "Meteor Strike",
                 "desc": "PASSIVE: Takes 50% less damage below 30% HP. Second highest HP (+4). Slow but extremely durable in critical situations.",
                 "when": "Pick this to survive late waves. Damage reduction at low HP means you cling to life when other ships would die. Ultimate calls down orbital rocks."},
    "Specter": {"hp": -1, "speed": 2.0, "dash": 40, "color": (150, 200, 255), "cost": 8500, "ult": "Mirror Image",
                "desc": "PASSIVE: Creates holographic decoys that confuse enemy targeting. Enemies waste shots on fakes while you attack freely.",
                "when": "Pick this for misdirection. Decoys tank hits for you, compensating for lower HP. Ultimate spawns 3 exploding decoys that draw fire."},
    "Juggernaut": {"hp": 3, "speed": -1.0, "dash": -30, "color": (255, 200, 50), "cost": 12000, "ult": "Unstoppable",
                   "desc": "PASSIVE: Ramming enemies deals massive collision damage. You ARE the weapon. +3 HP and moderate speed let you charge into packs.",
                   "when": "Pick this to play as a battering ram. Fly into enemies to kill them. Ultimate grants 8 seconds of infinite ram damage with no recoil."},
}

# ===================================================================
# WEAPONS (30 total) - Each has truly distinct mechanics
# ===================================================================
# === CHASSIS-SPECIFIC INFINITY WEAPONS (auto-assigned, IDs 1-9) ===
# === SHARED WEAPON POOL (player picks 3, IDs 10-18) ===
CHASSIS_WEAPONS = {
    "Standard": 1, "Tank": 2, "Ninja": 3, "Vampire": 4, "Berserker": 5,
    "Sentinel": 6, "Wraith": 7, "Drone Commander": 8, "Titan": 9,
    "Phantom": 24, "Harbinger": 25, "Corsair": 26, "Valkyrie": 27,
    "Scorpion": 28, "Colossus": 29, "Specter": 30, "Juggernaut": 31,
}

WEAPONS = {
    # --- CHASSIS INFINITY WEAPONS (one per ship, infinite ammo in slot 0) ---
    1:  {"name": "Pulse Blaster",  "short": "PULS", "type": "ENERGY",    "tier": 1, "cost": 0,
         "color": (0, 200, 255),    "chassis": "Standard",
         "desc": "Standard-issue energy repeater. Balanced rate of fire and damage at any range.",
         "when": "Reliable all-rounder. Never runs dry, never lets you down."},
    2:  {"name": "Heavy Cannon",   "short": "HVYC", "type": "EXPLOSIVE",  "tier": 2, "cost": 0,
         "color": (255, 180, 80),   "chassis": "Tank",
         "desc": "Siege-grade explosive shells that crater everything in the blast zone.",
         "when": "Obliterates ARMORED targets. Point at a crowd and watch them scatter."},
    3:  {"name": "Twin Needles",   "short": "TWND", "type": "KINETIC",    "tier": 1, "cost": 0,
         "color": (200, 255, 150),  "chassis": "Ninja",
         "desc": "Dual hypersonic flechette launchers. Shreds targets with surgical precision.",
         "when": "Tears through SWARM waves. Built for hit-and-run assassins."},
    4:  {"name": "Soul Siphon",    "short": "SOUL", "type": "ELEMENTAL",  "tier": 2, "cost": 0,
         "color": (180, 50, 100),   "chassis": "Vampire",
         "desc": "Forbidden weapon that rips life force from targets to mend your hull.",
         "when": "Sustains you through endless fights. Bypasses all armor types."},
    5:  {"name": "Fury Chain",     "short": "FURY", "type": "KINETIC",    "tier": 2, "cost": 0,
         "color": (255, 100, 30),   "chassis": "Berserker",
         "desc": "Prototype linked to your pain receptors. Fire rate surges as HP drops.",
         "when": "The closer to death, the deadlier you become. Embrace the pain."},
    6:  {"name": "Guardian Ray",   "short": "GRDN", "type": "ENERGY",     "tier": 2, "cost": 0,
         "color": (100, 200, 255),  "chassis": "Sentinel",
         "desc": "Focused particle stream that melts through shields like paper.",
         "when": "Hold fire to obliterate SHIELDED enemies. Highest sustained DPS."},
    7:  {"name": "Phase Bolt",     "short": "PHSB", "type": "ENERGY",     "tier": 1, "cost": 0,
         "color": (160, 140, 255),  "chassis": "Wraith",
         "desc": "Dimensional-shift rounds that phase through matter, piercing multiple targets.",
         "when": "Line up enemies for multi-kills. Speed is your deadliest weapon."},
    8:  {"name": "Command Pulse",  "short": "CMND", "type": "ENERGY",     "tier": 1, "cost": 0,
         "color": (255, 220, 100),  "chassis": "Drone Commander",
         "desc": "AI-guided seekers that lock on automatically. You don't aim -- they do.",
         "when": "Focus on evasion. Your drones handle the killing."},
    9:  {"name": "Siege Mortar",   "short": "SIGE", "type": "EXPLOSIVE",  "tier": 3, "cost": 0,
         "color": (200, 200, 220),  "chassis": "Titan",
         "desc": "Orbital-grade bombardment shells with massive blast radius. Slow but devastating.",
         "when": "You ARE the artillery strike. Nothing survives the impact zone."},
    # --- NEW CHASSIS INFINITY WEAPONS ---
    24: {"name": "Void Fang",      "short": "VOID", "type": "ENERGY",     "tier": 2, "cost": 0,
         "color": (180, 100, 255),  "chassis": "Phantom",
         "desc": "Dimensional blade that slashes targets from the shadow realm. Bonus damage from stealth.",
         "when": "Strike unseen. Every kill from stealth deals double damage."},
    25: {"name": "Hellfire Lance", "short": "HELL", "type": "EXPLOSIVE",  "tier": 3, "cost": 0,
         "color": (255, 80, 30),    "chassis": "Harbinger",
         "desc": "Superheated lance that ignites targets, dealing burn damage over 3 seconds.",
         "when": "Set the world ablaze. Burning targets take 30% more from all sources."},
    26: {"name": "Loot Blaster",   "short": "LOOT", "type": "KINETIC",    "tier": 1, "cost": 0,
         "color": (255, 160, 50),   "chassis": "Corsair",
         "desc": "Salvage cannon that shakes extra credits and ammo from every target hit.",
         "when": "Get rich or die trying. Every shot is an investment in your fortune."},
    27: {"name": "Holy Lance",     "short": "HOLY", "type": "ENERGY",     "tier": 2, "cost": 0,
         "color": (220, 180, 255),  "chassis": "Valkyrie",
         "desc": "Blessed energy spear that deals bonus damage to targets below 50% HP.",
         "when": "Execute the wounded. Finishing blows restore a fraction of your health."},
    28: {"name": "Venom Spike",    "short": "VENM", "type": "ELEMENTAL",  "tier": 2, "cost": 0,
         "color": (180, 255, 50),   "chassis": "Scorpion",
         "desc": "Toxic dart launcher that applies stacking poison. 5 stacks triggers toxic explosion.",
         "when": "Patience kills. Let the venom build, then watch them pop."},
    29: {"name": "Siege Breaker",  "short": "BRKS", "type": "EXPLOSIVE",  "tier": 3, "cost": 0,
         "color": (100, 160, 200),  "chassis": "Colossus",
         "desc": "Twin-barrel demolition gun. Slow rate of fire, massive damage per shell.",
         "when": "Quality over quantity. Each shot is a statement, not a suggestion."},
    30: {"name": "Glitch Shot",    "short": "GLTC", "type": "ENERGY",     "tier": 1, "cost": 0,
         "color": (150, 200, 255),  "chassis": "Specter",
         "desc": "Electronic warfare rounds that scramble enemy AI, causing them to attack each other.",
         "when": "Turn your enemies against themselves. Chaos is your greatest weapon."},
    31: {"name": "Ram Driver",     "short": "RAMD", "type": "KINETIC",    "tier": 2, "cost": 0,
         "color": (255, 200, 50),   "chassis": "Juggernaut",
         "desc": "Forward-facing pile driver that deals more damage the closer you are to the target.",
         "when": "Close the gap and crush them. Point-blank shots deal triple damage."},
    # --- SHARED WEAPON POOL (player picks 3, limited ammo) ---
    10: {"name": "Railgun",        "short": "RAIL", "type": "KINETIC",    "tier": 3, "cost": 2000,
         "color": (200, 220, 255),
         "desc": "Magnetically accelerated slug that punches through everything in its path. 4x damage.",
         "when": "Line up groups for devastating penetration. The ultimate anti-boss weapon."},
    11: {"name": "Shotgun",        "short": "SHOT", "type": "KINETIC",    "tier": 1, "cost": 600,
         "color": (255, 200, 150),
         "desc": "Seven tungsten pellets in a tight spread. Point-blank devastation.",
         "when": "Get up close and personal with bosses. Risk equals reward."},
    12: {"name": "Tesla Coil",     "short": "TESL", "type": "ENERGY",     "tier": 3, "cost": 2800,
         "color": (100, 200, 255),
         "desc": "Arcing electricity that leaps between up to 4 nearby enemies.",
         "when": "Turns SHIELDED clusters into chain-reaction graveyards."},
    13: {"name": "Phase Laser",    "short": "PHLZ", "type": "ENERGY",     "tier": 3, "cost": 2500,
         "color": (0, 255, 255),
         "desc": "Continuous energy beam that burns through targets as long as you hold fire.",
         "when": "Melts SHIELDED bosses. Highest sustained single-target DPS in the game."},
    14: {"name": "Missile Pod",    "short": "MSSL", "type": "EXPLOSIVE",  "tier": 2, "cost": 1500,
         "color": (255, 120, 30),
         "desc": "Triple-launch homing missiles that track targets around obstacles.",
         "when": "Fire and forget vs ARMORED. Let the missiles do the thinking."},
    15: {"name": "Nuke",           "short": "NUKE", "type": "EXPLOSIVE",  "tier": 3, "cost": 5000,
         "color": (255, 50, 0),
         "desc": "Thermonuclear warhead. 20x damage, 300px blast radius. The last resort.",
         "when": "Screen-clearing panic button. Every round is priceless -- make them count."},
    16: {"name": "Cryo-Caster",    "short": "CRYO", "type": "ELEMENTAL",  "tier": 1, "cost": 800,
         "color": (100, 220, 255),
         "desc": "Sub-zero bolt that flash-freezes targets in their tracks. Pierces through.",
         "when": "Crowd control in SWARM waves. Buys you precious seconds to breathe."},
    17: {"name": "Nanite Swarm",   "short": "NANO", "type": "ELEMENTAL",  "tier": 3, "cost": 2800,
         "color": (150, 255, 150),
         "desc": "Self-replicating nanomachine cloud that grows larger with every kill.",
         "when": "Snowballs in large waves. The more you kill, the deadlier it becomes."},
    18: {"name": "Acid Pool",      "short": "ACID", "type": "ELEMENTAL",  "tier": 2, "cost": 1200,
         "color": (100, 255, 50),
         "desc": "Corrosive payload that leaves a 3-second dissolving zone on impact.",
         "when": "Area denial. Forces enemies to melt or move -- either way, you win."},
    # --- NEW SHARED WEAPONS ---
    19: {"name": "Flak Cannon",    "short": "FLAK", "type": "EXPLOSIVE",  "tier": 1, "cost": 500,
         "color": (255, 180, 100),
         "desc": "Quick-cycling burst cannon. Three explosive rounds, rapid reload.",
         "when": "Cheap and reliable anti-ARMORED workhorse. Great sustained burst damage."},
    20: {"name": "Plasma Caster",  "short": "PLSM", "type": "ENERGY",     "tier": 2, "cost": 1400,
         "color": (80, 220, 255),
         "desc": "Superheated plasma sphere that ricochets off walls 3 times.",
         "when": "Chaos incarnate in tight spaces. Hits SHIELDED targets on every bounce."},
    21: {"name": "Ricochet Disc",  "short": "RICO", "type": "KINETIC",    "tier": 2, "cost": 1000,
         "color": (255, 255, 180),
         "desc": "Razor-edged disc that caroms between up to 5 enemies.",
         "when": "Crowd pressure weapon. Each bounce hunts a new victim."},
    22: {"name": "Ion Disruptor",  "short": "IOND", "type": "ENERGY",     "tier": 1, "cost": 600,
         "color": (150, 180, 255),
         "desc": "EMP pulse that cripples target systems, slowing them 50% for 3 seconds.",
         "when": "Crowd control vs SHIELDED. Pair with a high-DPS weapon for devastating combos."},
    23: {"name": "Gravity Bomb",   "short": "GRAV", "type": "EXPLOSIVE",  "tier": 2, "cost": 1800,
         "color": (180, 100, 255),
         "desc": "Singularity grenade that drags enemies inward before detonating.",
         "when": "Group enemies for devastating AoE combos. Redefines area control."},
    # --- NEW WEAPONS ---
    32: {"name": "Plasma Cutter",  "short": "PCUT", "type": "ENERGY",     "tier": 2, "cost": 1600,
         "color": (255, 120, 200),
         "desc": "Focused plasma blade that slices through targets at close range. High damage, short range.",
         "when": "Deadly up close. Melts SHIELDED targets and carves asteroids."},
    33: {"name": "Ion Cannon",     "short": "IONC", "type": "ENERGY",     "tier": 3, "cost": 3200,
         "color": (50, 200, 255),
         "desc": "Charged particle accelerator. Hold to charge, release for devastating burst.",
         "when": "Single target devastation. SHIELDED enemies evaporate on contact."},
    34: {"name": "Cluster Bomb",   "short": "CLST", "type": "EXPLOSIVE",  "tier": 2, "cost": 2000,
         "color": (255, 160, 40),
         "desc": "Fragmentation ordnance that splits into 5 sub-munitions on impact. Asteroid breaker.",
         "when": "Perfect for clearing asteroid fields. ARMORED targets hate this."},
    35: {"name": "Napalm Launcher","short": "NAPL", "type": "EXPLOSIVE",  "tier": 2, "cost": 1800,
         "color": (255, 80, 20),
         "desc": "Incendiary rounds that leave burning pools. Area denial at its finest.",
         "when": "Controls the battlefield with fire. Burns through any armor."},
    36: {"name": "Frost Ray",      "short": "FRST", "type": "ELEMENTAL",  "tier": 2, "cost": 1400,
         "color": (150, 220, 255),
         "desc": "Cryo beam that slows targets to a crawl. Frozen enemies take double crit damage.",
         "when": "Crowd control specialist. Freeze and shatter with follow-up shots."},
    37: {"name": "Lightning Chain", "short": "LGHT", "type": "ELEMENTAL", "tier": 3, "cost": 3000,
         "color": (255, 255, 100),
         "desc": "Arcing electricity that jumps between up to 8 nearby enemies.",
         "when": "The more enemies, the deadlier it gets. SWARM waves melt."},
    38: {"name": "Gatling Turret",  "short": "GATL", "type": "KINETIC",   "tier": 2, "cost": 1500,
         "color": (220, 200, 150),
         "desc": "Deployable auto-turret that fires rapid kinetic rounds for 10 seconds.",
         "when": "Set and forget. Covers your flanks while you focus forward."},
    39: {"name": "Asteroid Drill",  "short": "DRLL", "type": "KINETIC",   "tier": 1, "cost": 700,
         "color": (200, 180, 140),
         "desc": "Mining laser repurposed for combat. 3x damage to asteroids, extracts bonus materials.",
         "when": "The miner's best friend. Chews through rock and extracts rare salvage."},
}

WEAPON_UPGRADE_COST = 300
WEAPON_MAX_LEVEL = 6
WEAPON_EVOLVE_COST = 3000  # L6 evolution cost (replaces separate evolve path)

EVOLVED_WEAPONS = {
    10: {"name": "Railgun MK2",      "perk": "+50% DMG, ignores 50% resistance. Punches through armor like it's not there."},
    11: {"name": "Shotgun MK2",      "perk": "+50% DMG, pellets stun 0.5s. Concussive slugs leave targets reeling."},
    12: {"name": "Tesla Coil MK2",   "perk": "+50% DMG, chains to 6 targets. The storm only grows."},
    13: {"name": "Phase Laser MK2",  "perk": "+50% DMG, beam width doubled. A wall of burning light."},
    14: {"name": "Missile Pod MK2",  "perk": "+50% DMG, 5 missiles per volley. Nowhere left to hide."},
    15: {"name": "Nuke MK2",         "perk": "+50% DMG, 400px blast. The sky splits open."},
    16: {"name": "Cryo-Caster MK2",  "perk": "+50% DMG, freeze duration doubled. Absolute zero."},
    17: {"name": "Nanite Swarm MK2", "perk": "+50% DMG, starts with 2 clouds. The plague begins hungry."},
    18: {"name": "Acid Pool MK2",    "perk": "+50% DMG, pool size +50%. Nothing escapes the melt."},
    19: {"name": "Flak Cannon MK2",  "perk": "+50% DMG, 5-round burst. Relentless suppressive fire."},
    20: {"name": "Plasma Caster MK2","perk": "+50% DMG, 5 bounces. Endless ricochets of destruction."},
    21: {"name": "Ricochet Disc MK2","perk": "+50% DMG, 8 bounces. A blade that never stops hunting."},
    22: {"name": "Ion Disruptor MK2","perk": "+50% DMG, 2s full stun. Complete system shutdown."},
    23: {"name": "Gravity Bomb MK2", "perk": "+50% DMG, pull radius +50%. A black hole in your pocket."},
    32: {"name": "Plasma Cutter MK2", "perk": "+50% DMG, range doubled. A lightsaber of pure destruction."},
    33: {"name": "Ion Cannon MK2",    "perk": "+50% DMG, charges 50% faster. Rapid devastation."},
    34: {"name": "Cluster Bomb MK2",  "perk": "+50% DMG, 8 sub-munitions. Carpet bombing."},
    35: {"name": "Napalm MK2",       "perk": "+50% DMG, pools last twice as long. Scorched earth."},
    36: {"name": "Frost Ray MK2",    "perk": "+50% DMG, instant freeze. Everything stops."},
    37: {"name": "Lightning MK2",    "perk": "+50% DMG, chains to 12 targets. Storm of the century."},
    38: {"name": "Gatling MK2",      "perk": "+50% DMG, turret lasts 20s. Unrelenting fire."},
    39: {"name": "Asteroid Drill MK2","perk": "+50% DMG, 5x asteroid damage. Guaranteed rare drops."},
}

CHASSIS_MAX_LEVEL = 5

# --- Slot progression per chassis per level ---
CHASSIS_SLOTS = {
    "Standard": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 1},
        4: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 1},
        5: {"weapons": 3, "mods": 3, "devices": 2, "copilots": 2},
    },
    "Tank": {
        1: {"weapons": 1, "mods": 2, "devices": 1, "copilots": 1},
        2: {"weapons": 2, "mods": 2, "devices": 1, "copilots": 1},
        3: {"weapons": 2, "mods": 2, "devices": 2, "copilots": 1},
        4: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 1},
        5: {"weapons": 2, "mods": 3, "devices": 3, "copilots": 2},
    },
    "Ninja": {
        1: {"weapons": 3, "mods": 1, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 4, "mods": 2, "devices": 0, "copilots": 1},
        4: {"weapons": 4, "mods": 3, "devices": 1, "copilots": 1},
        5: {"weapons": 5, "mods": 3, "devices": 1, "copilots": 1},
    },
    "Vampire": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 2, "mods": 3, "devices": 0, "copilots": 1},
        3: {"weapons": 2, "mods": 3, "devices": 1, "copilots": 1},
        4: {"weapons": 3, "mods": 4, "devices": 1, "copilots": 1},
        5: {"weapons": 3, "mods": 4, "devices": 1, "copilots": 2},
    },
    "Berserker": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 3, "mods": 3, "devices": 0, "copilots": 1},
        4: {"weapons": 4, "mods": 3, "devices": 1, "copilots": 1},
        5: {"weapons": 4, "mods": 4, "devices": 1, "copilots": 1},
    },
    "Sentinel": {
        1: {"weapons": 1, "mods": 1, "devices": 2, "copilots": 1},
        2: {"weapons": 1, "mods": 2, "devices": 2, "copilots": 1},
        3: {"weapons": 2, "mods": 2, "devices": 3, "copilots": 1},
        4: {"weapons": 2, "mods": 2, "devices": 3, "copilots": 2},
        5: {"weapons": 2, "mods": 3, "devices": 4, "copilots": 2},
    },
    "Wraith": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 2, "mods": 3, "devices": 0, "copilots": 1},
        3: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 1},
        4: {"weapons": 3, "mods": 4, "devices": 1, "copilots": 1},
        5: {"weapons": 3, "mods": 4, "devices": 2, "copilots": 1},
    },
    "Drone Commander": {
        1: {"weapons": 1, "mods": 2, "devices": 1, "copilots": 1},
        2: {"weapons": 2, "mods": 2, "devices": 1, "copilots": 1},
        3: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 1},
        4: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 2},
        5: {"weapons": 2, "mods": 4, "devices": 3, "copilots": 2},
    },
    "Titan": {
        1: {"weapons": 1, "mods": 1, "devices": 1, "copilots": 1},
        2: {"weapons": 2, "mods": 2, "devices": 2, "copilots": 1},
        3: {"weapons": 2, "mods": 2, "devices": 3, "copilots": 1},
        4: {"weapons": 2, "mods": 3, "devices": 3, "copilots": 1},
        5: {"weapons": 3, "mods": 3, "devices": 4, "copilots": 2},
    },
    "Phantom": {
        1: {"weapons": 3, "mods": 1, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 4, "mods": 2, "devices": 1, "copilots": 1},
        4: {"weapons": 4, "mods": 3, "devices": 1, "copilots": 1},
        5: {"weapons": 5, "mods": 3, "devices": 1, "copilots": 2},
    },
    "Harbinger": {
        1: {"weapons": 1, "mods": 2, "devices": 1, "copilots": 1},
        2: {"weapons": 2, "mods": 2, "devices": 1, "copilots": 1},
        3: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 1},
        4: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 2},
        5: {"weapons": 3, "mods": 4, "devices": 2, "copilots": 2},
    },
    "Corsair": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 1},
        4: {"weapons": 4, "mods": 3, "devices": 1, "copilots": 1},
        5: {"weapons": 4, "mods": 3, "devices": 2, "copilots": 2},
    },
    "Valkyrie": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 2, "mods": 2, "devices": 1, "copilots": 1},
        3: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 1},
        4: {"weapons": 3, "mods": 3, "devices": 2, "copilots": 1},
        5: {"weapons": 3, "mods": 4, "devices": 2, "copilots": 2},
    },
    "Scorpion": {
        1: {"weapons": 3, "mods": 1, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 3, "mods": 2, "devices": 1, "copilots": 1},
        4: {"weapons": 4, "mods": 3, "devices": 1, "copilots": 1},
        5: {"weapons": 4, "mods": 3, "devices": 2, "copilots": 1},
    },
    "Colossus": {
        1: {"weapons": 1, "mods": 1, "devices": 2, "copilots": 1},
        2: {"weapons": 1, "mods": 2, "devices": 2, "copilots": 1},
        3: {"weapons": 2, "mods": 2, "devices": 3, "copilots": 1},
        4: {"weapons": 2, "mods": 2, "devices": 3, "copilots": 2},
        5: {"weapons": 2, "mods": 3, "devices": 4, "copilots": 2},
    },
    "Specter": {
        1: {"weapons": 2, "mods": 2, "devices": 0, "copilots": 1},
        2: {"weapons": 3, "mods": 2, "devices": 0, "copilots": 1},
        3: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 1},
        4: {"weapons": 3, "mods": 3, "devices": 1, "copilots": 2},
        5: {"weapons": 4, "mods": 4, "devices": 2, "copilots": 2},
    },
    "Juggernaut": {
        1: {"weapons": 1, "mods": 2, "devices": 1, "copilots": 1},
        2: {"weapons": 2, "mods": 2, "devices": 1, "copilots": 1},
        3: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 1},
        4: {"weapons": 2, "mods": 3, "devices": 2, "copilots": 2},
        5: {"weapons": 3, "mods": 3, "devices": 3, "copilots": 2},
    },
}

# --- Level 5 unique perks per chassis ---
CHASSIS_PERKS = {
    "Standard":        {"name": "Versatile",      "desc": "Mastery unlocked: no weapon type restriction. Equip anything."},
    "Tank":            {"name": "Reinforced",      "desc": "Fortress protocols engaged. All devices gain +50% effectiveness."},
    "Ninja":           {"name": "Shadow Strike",   "desc": "Strike from the shadows. First hit after dash deals 3x damage."},
    "Vampire":         {"name": "Blood Pact",      "desc": "Dark pact forged. Copilots gain lifesteal -- 1 HP per 20 kills."},
    "Berserker":       {"name": "Fury Cascade",    "desc": "Rage feeds rage. Each kill during Rage Mode extends it +0.5s."},
    "Sentinel":        {"name": "Bastion",         "desc": "Autonomous barrier generators online. Auto-regen 1 shield every 20s."},
    "Wraith":          {"name": "Phase Walk",      "desc": "Between worlds. Phase Shift now cloaks you for 3 seconds."},
    "Drone Commander": {"name": "Hive Mind",       "desc": "Neural uplink complete. Drones inherit all synergy effects."},
    "Titan":           {"name": "Siege Engine",    "desc": "Apocalypse protocol. Orbital Cannon now hits every enemy on screen."},
    "Phantom":         {"name": "Void Walker",     "desc": "Phase between dimensions. Void Rift pulls enemies in before detonating."},
    "Harbinger":       {"name": "Inferno Aura",    "desc": "Passive burn damage radius doubled. Enemies ignite on contact."},
    "Corsair":         {"name": "Black Market",    "desc": "Plundered loot is worth 2x credits. Ammo drops refill all slots."},
    "Valkyrie":        {"name": "Second Wind",     "desc": "Auto-revive grants 3 seconds of invincibility and full ammo."},
    "Scorpion":        {"name": "Neurotoxin",      "desc": "Poison stacks slow enemies by 50%. Venom Burst chains to nearby targets."},
    "Colossus":        {"name": "Ablative Plating", "desc": "Take 50% less damage when below 30% HP. Meteor Strike radius doubled."},
    "Specter":         {"name": "Ghost Protocol",  "desc": "Mirror Images last twice as long and deal 50% of your weapon damage."},
    "Juggernaut":      {"name": "Battering Ram",   "desc": "Ramming damage tripled. Unstoppable also reflects all projectiles."},
}

# --- Drone upgrade tiers (must be purchased as device, level 0 = no drones) ---
DRONE_LEVELS = {
    0: {"count": 0, "damage": 0,    "range": 0,   "fire_rate": 99, "cost": 0,     "hp": 0},
    1: {"count": 1, "damage": 0.4,  "range": 300, "fire_rate": 35, "cost": 1500,  "hp": 3},
    2: {"count": 1, "damage": 0.6,  "range": 350, "fire_rate": 28, "cost": 3000,  "hp": 4},
    3: {"count": 2, "damage": 0.8,  "range": 400, "fire_rate": 22, "cost": 8000,  "hp": 5},
    4: {"count": 2, "damage": 1.0,  "range": 500, "fire_rate": 18, "cost": 16000, "hp": 6},
    5: {"count": 3, "damage": 1.2,  "range": 600, "fire_rate": 15, "cost": 28000, "hp": 8},
}
DRONE_MAX_LEVEL = 5
# Drone Commander gets bonus drones + damage multiplier
DRONE_COMMANDER_BONUS = {
    1: {"extra_count": 1, "dmg_mult": 1.25},
    2: {"extra_count": 1, "dmg_mult": 1.25},
    3: {"extra_count": 2, "dmg_mult": 1.5},
    4: {"extra_count": 2, "dmg_mult": 1.5},
    5: {"extra_count": 3, "dmg_mult": 1.75},
}

# --- Hazard Wave Configuration ---
HAZARD_WAVE_CONFIG = {
    "duration": 600,       # 10 seconds at 60fps
    "asteroid_rate": 8,    # spawn every N frames
    "speed_mult": 2.5,     # asteroid speed multiplier
    "debris_chance": 0.3,  # chance of smaller debris alongside
}

# --- Game Modes ---
GAME_MODES = {"campaign": "CAMPAIGN", "boss_rush": "BOSS RUSH"}

# Which celestial material each chassis requires for visual upgrades
CHASSIS_MATERIAL = {
    "Standard": "Neutronium", "Tank": "Neutronium", "Ninja": "Void Dust",
    "Vampire": "Cryo Core", "Berserker": "Solar Ember", "Sentinel": "Plasma Shard",
    "Wraith": "Void Dust", "Drone Commander": "Plasma Shard", "Titan": "Neutronium",
    "Phantom": "Void Dust", "Harbinger": "Solar Ember", "Corsair": "Cryo Core",
    "Valkyrie": "Plasma Shard", "Scorpion": "Solar Ember", "Colossus": "Neutronium",
    "Specter": "Void Dust", "Juggernaut": "Cryo Core",
}

# Cost per upgrade level (1->2, 2->3, etc). "mats" = amount of chassis-specific celestial material
CHASSIS_UPGRADE_COSTS = {
    2: {"scraps": 500,  "mats": 3,  "data_cores": 0, "lost_elements": 0},
    3: {"scraps": 1200, "mats": 5,  "data_cores": 2, "lost_elements": 0},
    4: {"scraps": 2500, "mats": 8,  "data_cores": 5, "lost_elements": 2},
    5: {"scraps": 5000, "mats": 12, "data_cores": 8, "lost_elements": 5},
}

# ===================================================================
# 50 ENEMY TYPES - Data-driven, tiered, unlocked by wave/boss
# Behavior archetypes: rush, strafe, snipe, orbit, teleport, swarm, bomb, tank
# ===================================================================
ENEMY_TYPES = {
    # --- TIER 1: Waves 1-5 (10 types) ---
    "scout":      {"tier": 1, "name": "Scout",       "behavior": "rush",     "hp": 1,  "speed": 4.5, "accel": 0.45, "turn": 3.0, "radius": 10, "armor": "UNARMORED", "color": (255, 80, 80),   "shoot": False, "preferred_dist": 0,   "unlock_wave": 1, "desc": "Fast rusher. No weapons."},
    "drone":      {"tier": 1, "name": "Drone",       "behavior": "strafe",   "hp": 2,  "speed": 3.5, "accel": 0.35, "turn": 2.5, "radius": 14, "armor": "UNARMORED", "color": (255, 100, 100), "shoot": True,  "preferred_dist": 220, "unlock_wave": 1, "desc": "Basic fighter. Shoots during strafes."},
    "interceptor":{"tier": 1, "name": "Interceptor", "behavior": "strafe",   "hp": 2,  "speed": 4.0, "accel": 0.4,  "turn": 3.0, "radius": 12, "armor": "UNARMORED", "color": (255, 120, 80),  "shoot": True,  "preferred_dist": 200, "unlock_wave": 1, "desc": "Agile. Flanks from the sides."},
    "sentry":     {"tier": 1, "name": "Sentry",      "behavior": "snipe",    "hp": 1,  "speed": 2.5, "accel": 0.25, "turn": 1.5, "radius": 12, "armor": "UNARMORED", "color": (100, 200, 100), "shoot": True,  "preferred_dist": 350, "unlock_wave": 2, "desc": "Stationary shooter. Long range."},
    "swarm_drone":{"tier": 1, "name": "Swarm Drone", "behavior": "swarm",    "hp": 1,  "speed": 4.5, "accel": 0.5,  "turn": 4.0, "radius": 6,  "armor": "UNARMORED", "color": (200, 200, 100), "shoot": False, "preferred_dist": 100, "unlock_wave": 2, "desc": "Tiny. Spawns in packs of 4."},
    "bomber":     {"tier": 1, "name": "Bomber",      "behavior": "bomb",     "hp": 3,  "speed": 2.0, "accel": 0.2,  "turn": 1.5, "radius": 16, "armor": "UNARMORED", "color": (255, 160, 50),  "shoot": False, "preferred_dist": 150, "unlock_wave": 3, "desc": "Slow. Explodes on death for 80px."},
    "seeker":     {"tier": 1, "name": "Seeker",      "behavior": "rush",     "hp": 1,  "speed": 5.0, "accel": 0.5,  "turn": 4.0, "radius": 8,  "armor": "UNARMORED", "color": (255, 50, 50),   "shoot": False, "preferred_dist": 0,   "unlock_wave": 3, "desc": "Homing missile on legs. Suicidal."},
    "grunt":      {"tier": 1, "name": "Grunt",       "behavior": "orbit",    "hp": 4,  "speed": 2.5, "accel": 0.2,  "turn": 1.5, "radius": 18, "armor": "UNARMORED", "color": (200, 80, 60),   "shoot": True,  "preferred_dist": 200, "unlock_wave": 4, "desc": "Tough soldier. Orbits and shoots."},
    "probe":      {"tier": 1, "name": "Probe",       "behavior": "swarm",    "hp": 1,  "speed": 3.5, "accel": 0.4,  "turn": 3.5, "radius": 8,  "armor": "UNARMORED", "color": (150, 200, 255), "shoot": False, "preferred_dist": 120, "unlock_wave": 4, "desc": "Scanning probe. Drops data on death."},
    "raider":     {"tier": 1, "name": "Raider",      "behavior": "strafe",   "hp": 3,  "speed": 3.8, "accel": 0.35, "turn": 2.8, "radius": 14, "armor": "UNARMORED", "color": (255, 140, 80),  "shoot": True,  "preferred_dist": 180, "unlock_wave": 5, "desc": "Aggressive. Fast strafe attacks."},

    # --- TIER 2: Waves 6-10, unlocked after Sentinel boss (10 types) ---
    "shield_bearer": {"tier": 2, "name": "Shield Bearer", "behavior": "orbit",  "hp": 6,  "speed": 2.0, "accel": 0.2,  "turn": 1.5, "radius": 20, "armor": "SHIELDED",  "color": (80, 180, 255),  "shoot": True,  "preferred_dist": 250, "unlock_wave": 6,  "desc": "Energy shields. Requires energy weapons."},
    "phantom":     {"tier": 2, "name": "Phantom",      "behavior": "teleport","hp": 3,  "speed": 2.0, "accel": 0.4,  "turn": 3.0, "radius": 14, "armor": "SHIELDED",  "color": (100, 150, 255), "shoot": True,  "preferred_dist": 220, "unlock_wave": 6,  "desc": "Teleports. Fires after blinking."},
    "heavy_drone": {"tier": 2, "name": "Heavy Drone",  "behavior": "strafe",  "hp": 5,  "speed": 3.0, "accel": 0.3,  "turn": 2.0, "radius": 16, "armor": "UNARMORED", "color": (255, 130, 100), "shoot": True,  "preferred_dist": 200, "unlock_wave": 6,  "desc": "Tougher drone. Burst fire."},
    "cloaker":     {"tier": 2, "name": "Cloaker",      "behavior": "teleport","hp": 2,  "speed": 3.5, "accel": 0.4,  "turn": 3.0, "radius": 12, "armor": "UNARMORED", "color": (100, 100, 140), "shoot": True,  "preferred_dist": 180, "unlock_wave": 7,  "desc": "Invisible until close. Ambush attacks."},
    "enforcer":    {"tier": 2, "name": "Enforcer",     "behavior": "orbit",   "hp": 8,  "speed": 2.0, "accel": 0.15, "turn": 1.2, "radius": 22, "armor": "UNARMORED", "color": (200, 100, 60),  "shoot": True,  "preferred_dist": 220, "unlock_wave": 7,  "desc": "Heavy trooper. Slow but hits hard."},
    "swarm_alpha": {"tier": 2, "name": "Swarm Alpha",  "behavior": "swarm",   "hp": 2,  "speed": 5.0, "accel": 0.5,  "turn": 4.0, "radius": 8,  "armor": "SWARM",     "color": (180, 255, 80),  "shoot": False, "preferred_dist": 80,  "unlock_wave": 8,  "desc": "Fast swarm unit. Spawns in packs."},
    "sniper":      {"tier": 2, "name": "Sniper",       "behavior": "snipe",   "hp": 2,  "speed": 2.5, "accel": 0.25, "turn": 1.5, "radius": 12, "armor": "UNARMORED", "color": (50, 255, 100),  "shoot": True,  "preferred_dist": 400, "unlock_wave": 8,  "desc": "Long-range precision shots."},
    "charger":     {"tier": 2, "name": "Charger",      "behavior": "rush",    "hp": 6,  "speed": 4.5, "accel": 0.5,  "turn": 2.0, "radius": 18, "armor": "UNARMORED", "color": (255, 80, 40),   "shoot": False, "preferred_dist": 0,   "unlock_wave": 9,  "desc": "Bull rush. High HP, rams you."},
    "pulse_mine":  {"tier": 2, "name": "Pulse Mine",   "behavior": "bomb",    "hp": 2,  "speed": 1.5, "accel": 0.15, "turn": 1.0, "radius": 14, "armor": "SHIELDED",  "color": (150, 180, 255), "shoot": False, "preferred_dist": 100, "unlock_wave": 9,  "desc": "Shielded bomb. EMP on death."},
    "marauder":    {"tier": 2, "name": "Marauder",     "behavior": "strafe",  "hp": 5,  "speed": 3.5, "accel": 0.35, "turn": 2.5, "radius": 16, "armor": "UNARMORED", "color": (255, 160, 100), "shoot": True,  "preferred_dist": 190, "unlock_wave": 10, "desc": "Pirate. Steals credits on hit."},

    # --- TIER 3: Waves 11-15, unlocked after Ironclad boss (10 types) ---
    "juggernaut":  {"tier": 3, "name": "Juggernaut",   "behavior": "tank",    "hp": 20, "speed": 1.0, "accel": 0.08, "turn": 0.8, "radius": 32, "armor": "ARMORED",   "color": (200, 140, 50),  "shoot": True,  "preferred_dist": 220, "unlock_wave": 11, "desc": "Massive armored brute. Tri-shot."},
    "aegis":       {"tier": 3, "name": "Aegis",        "behavior": "tank",    "hp": 15, "speed": 1.2, "accel": 0.1,  "turn": 1.0, "radius": 26, "armor": "SHIELDED",  "color": (80, 160, 255),  "shoot": True,  "preferred_dist": 260, "unlock_wave": 11, "desc": "Shield tank. Absorbs energy."},
    "wraith":      {"tier": 3, "name": "Wraith",       "behavior": "teleport","hp": 4,  "speed": 3.0, "accel": 0.4,  "turn": 3.0, "radius": 14, "armor": "SHIELDED",  "color": (160, 120, 255), "shoot": True,  "preferred_dist": 200, "unlock_wave": 12, "desc": "Phase-shifting hunter. Hard to hit."},
    "splitter":    {"tier": 3, "name": "Splitter",     "behavior": "rush",    "hp": 6,  "speed": 3.0, "accel": 0.3,  "turn": 2.5, "radius": 18, "armor": "UNARMORED", "color": (200, 255, 100), "shoot": False, "preferred_dist": 0,   "unlock_wave": 12, "desc": "Splits into 2 smaller copies on death."},
    "assassin":    {"tier": 3, "name": "Assassin",     "behavior": "teleport","hp": 3,  "speed": 4.0, "accel": 0.5,  "turn": 3.5, "radius": 11, "armor": "UNARMORED", "color": (180, 50, 50),   "shoot": True,  "preferred_dist": 150, "unlock_wave": 13, "desc": "Blinks behind you. Backstab damage."},
    "goliath":     {"tier": 3, "name": "Goliath",      "behavior": "tank",    "hp": 25, "speed": 0.8, "accel": 0.05, "turn": 0.8, "radius": 35, "armor": "ARMORED",   "color": (220, 160, 50),  "shoot": True,  "preferred_dist": 240, "unlock_wave": 13, "desc": "Walking fortress. Tri-spread shots."},
    "infestor":    {"tier": 3, "name": "Infestor",     "behavior": "orbit",   "hp": 8,  "speed": 2.0, "accel": 0.2,  "turn": 1.5, "radius": 16, "armor": "SWARM",     "color": (100, 200, 50),  "shoot": False, "preferred_dist": 180, "unlock_wave": 14, "desc": "Spawns ticks on death. Avoid up close."},
    "artillery":   {"tier": 3, "name": "Artillery",    "behavior": "snipe",   "hp": 5,  "speed": 1.5, "accel": 0.15, "turn": 1.0, "radius": 18, "armor": "ARMORED",   "color": (255, 180, 80),  "shoot": True,  "preferred_dist": 450, "unlock_wave": 14, "desc": "Long-range AoE bombardment."},
    "tick":        {"tier": 3, "name": "Tick",         "behavior": "swarm",   "hp": 1,  "speed": 5.5, "accel": 0.6,  "turn": 4.0, "radius": 8,  "armor": "ARMORED",   "color": (220, 160, 50),  "shoot": False, "preferred_dist": 0,   "unlock_wave": 14, "desc": "Tiny armored. Hard to hit."},
    "berserker_e": {"tier": 3, "name": "Berserker",    "behavior": "rush",    "hp": 10, "speed": 4.0, "accel": 0.4,  "turn": 2.0, "radius": 20, "armor": "UNARMORED", "color": (255, 50, 0),    "shoot": False, "preferred_dist": 0,   "unlock_wave": 15, "desc": "Enrages at low HP. Speed doubles."},

    # --- TIER 4: Waves 16-20, unlocked after Wraith Queen boss (10 types) ---
    "revenant":    {"tier": 4, "name": "Revenant",     "behavior": "teleport","hp": 8,  "speed": 3.5, "accel": 0.4,  "turn": 3.0, "radius": 16, "armor": "SHIELDED",  "color": (180, 100, 255), "shoot": True,  "preferred_dist": 200, "unlock_wave": 16, "desc": "Undying. Revives once at 50% HP."},
    "colossus":    {"tier": 4, "name": "Colossus",     "behavior": "tank",    "hp": 40, "speed": 0.6, "accel": 0.04, "turn": 0.6, "radius": 40, "armor": "ARMORED",   "color": (180, 160, 120), "shoot": True,  "preferred_dist": 250, "unlock_wave": 16, "desc": "Enormous. Quad-spread shots."},
    "swarmer":     {"tier": 4, "name": "Swarmer",      "behavior": "swarm",   "hp": 1,  "speed": 5.5, "accel": 0.5,  "turn": 4.0, "radius": 6,  "armor": "SWARM",     "color": (100, 200, 80),  "shoot": False, "preferred_dist": 100, "unlock_wave": 16, "desc": "Micro-unit. Spawns in huge packs."},
    "nexus":       {"tier": 4, "name": "Nexus",        "behavior": "orbit",   "hp": 12, "speed": 1.5, "accel": 0.15, "turn": 1.2, "radius": 22, "armor": "SHIELDED",  "color": (100, 180, 255), "shoot": True,  "preferred_dist": 280, "unlock_wave": 17, "desc": "Shields nearby allies. Priority target."},
    "stalker":     {"tier": 4, "name": "Stalker",      "behavior": "snipe",   "hp": 4,  "speed": 3.0, "accel": 0.3,  "turn": 2.5, "radius": 13, "armor": "UNARMORED", "color": (140, 60, 60),   "shoot": True,  "preferred_dist": 380, "unlock_wave": 17, "desc": "Cloaked sniper. Appears only to fire."},
    "hive_carrier":{"tier": 4, "name": "Hive Carrier", "behavior": "orbit",   "hp": 18, "speed": 1.2, "accel": 0.1,  "turn": 1.0, "radius": 28, "armor": "SWARM",     "color": (80, 180, 60),   "shoot": False, "preferred_dist": 300, "unlock_wave": 18, "desc": "Spawns swarmers every 3 seconds."},
    "plasma_knight":{"tier": 4, "name": "Plasma Knight","behavior": "strafe", "hp": 12, "speed": 3.0, "accel": 0.3,  "turn": 2.5, "radius": 18, "armor": "SHIELDED",  "color": (50, 200, 255),  "shoot": True,  "preferred_dist": 180, "unlock_wave": 18, "desc": "Shield + sword. Melee rush combos."},
    "demolisher":  {"tier": 4, "name": "Demolisher",   "behavior": "bomb",    "hp": 15, "speed": 2.0, "accel": 0.15, "turn": 1.2, "radius": 24, "armor": "ARMORED",   "color": (255, 100, 30),  "shoot": True,  "preferred_dist": 150, "unlock_wave": 19, "desc": "Armored bomber. Huge explosion radius."},
    "voidwalker":  {"tier": 4, "name": "Voidwalker",   "behavior": "teleport","hp": 6,  "speed": 3.5, "accel": 0.4,  "turn": 3.0, "radius": 14, "armor": "UNARMORED", "color": (150, 50, 200),  "shoot": True,  "preferred_dist": 170, "unlock_wave": 19, "desc": "Warps through dimensions. Unpredictable."},
    "brute":       {"tier": 4, "name": "Brute",        "behavior": "tank",    "hp": 16, "speed": 1.5, "accel": 0.1,  "turn": 1.2, "radius": 28, "armor": "UNARMORED", "color": (200, 50, 50),   "shoot": True,  "preferred_dist": 200, "unlock_wave": 20, "desc": "Heavy hitter. Slow and relentless."},

    # --- TIER 5: Waves 21+, unlocked after Hive Mind boss (10 types) ---
    "dreadnought": {"tier": 5, "name": "Dreadnought",  "behavior": "tank",    "hp": 50, "speed": 0.5, "accel": 0.03, "turn": 0.5, "radius": 45, "armor": "ARMORED",  "color": (150, 130, 100), "shoot": True,  "preferred_dist": 260, "unlock_wave": 21, "desc": "Massive war machine. Mini-boss HP."},
    "templar":     {"tier": 5, "name": "Templar",       "behavior": "strafe",  "hp": 15, "speed": 3.5, "accel": 0.35, "turn": 2.5, "radius": 18, "armor": "SHIELDED", "color": (255, 220, 100), "shoot": True,  "preferred_dist": 200, "unlock_wave": 21, "desc": "Elite shield knight. Reflects shots."},
    "lich":        {"tier": 5, "name": "Lich",          "behavior": "orbit",   "hp": 20, "speed": 1.5, "accel": 0.15, "turn": 1.2, "radius": 20, "armor": "UNARMORED","color": (120, 255, 80),  "shoot": True,  "preferred_dist": 300, "unlock_wave": 22, "desc": "Resurrects nearby dead enemies."},
    "judicator":   {"tier": 5, "name": "Judicator",     "behavior": "snipe",   "hp": 8,  "speed": 2.5, "accel": 0.25, "turn": 1.5, "radius": 16, "armor": "ARMORED",  "color": (255, 200, 80),  "shoot": True,  "preferred_dist": 420, "unlock_wave": 22, "desc": "Fires explosive rounds. AoE sniper."},
    "phase_lord":  {"tier": 5, "name": "Phase Lord",    "behavior": "teleport","hp": 12, "speed": 4.0, "accel": 0.5,  "turn": 3.5, "radius": 16, "armor": "SHIELDED", "color": (200, 150, 255), "shoot": True,  "preferred_dist": 180, "unlock_wave": 23, "desc": "Master teleporter. Blinks rapidly."},
    "hive_queen":  {"tier": 5, "name": "Hive Queen",    "behavior": "orbit",   "hp": 30, "speed": 1.0, "accel": 0.1,  "turn": 1.0, "radius": 30, "armor": "SWARM",    "color": (80, 220, 50),   "shoot": True,  "preferred_dist": 320, "unlock_wave": 23, "desc": "Constantly spawns minions."},
    "annihilator": {"tier": 5, "name": "Annihilator",   "behavior": "strafe",  "hp": 25, "speed": 2.5, "accel": 0.25, "turn": 2.0, "radius": 24, "armor": "ARMORED",  "color": (255, 50, 30),   "shoot": True,  "preferred_dist": 200, "unlock_wave": 24, "desc": "Heavy weapons platform. Spread fire."},
    "shadow":      {"tier": 5, "name": "Shadow",        "behavior": "teleport","hp": 5,  "speed": 5.0, "accel": 0.5,  "turn": 4.0, "radius": 10, "armor": "UNARMORED","color": (60, 40, 80),    "shoot": True,  "preferred_dist": 150, "unlock_wave": 24, "desc": "Nearly invisible. Lightning-fast."},
    "omega_drone": {"tier": 5, "name": "Omega Drone",   "behavior": "strafe",  "hp": 18, "speed": 3.0, "accel": 0.3,  "turn": 2.5, "radius": 20, "armor": "SHIELDED", "color": (255, 100, 200), "shoot": True,  "preferred_dist": 210, "unlock_wave": 25, "desc": "Ultimate combat drone. All weapons."},
    "harbinger":   {"tier": 5, "name": "Harbinger",     "behavior": "orbit",   "hp": 35, "speed": 1.2, "accel": 0.1,  "turn": 1.0, "radius": 34, "armor": "ARMORED",  "color": (200, 180, 220), "shoot": True,  "preferred_dist": 280, "unlock_wave": 25, "desc": "Herald of doom. Buffs all nearby."},

    # --- PIRATE CREW: 6 unique pirates (not in normal spawn pool) ---
    "pirate_cutlass":  {"tier": 5, "name": "Cutlass Jack",   "behavior": "rush",     "hp": 18, "speed": 4.5, "accel": 0.35, "turn": 3.0, "radius": 22, "armor": "UNARMORED", "color": (220, 50, 60),  "shoot": False, "preferred_dist": 0,   "unlock_wave": 99, "desc": "Ramming berserker. No guns, all speed."},
    "pirate_gunner":   {"tier": 5, "name": "Iron Mags",      "behavior": "strafe",   "hp": 22, "speed": 3.2, "accel": 0.35, "turn": 3.0, "radius": 22, "armor": "SHIELDED",  "color": (255, 120, 80), "shoot": True,  "preferred_dist": 200, "unlock_wave": 99, "desc": "Burst-fire strafing gunner. Shielded."},
    "pirate_sniper":   {"tier": 5, "name": "Dead-Eye Voss",  "behavior": "snipe",    "hp": 14, "speed": 2.5, "accel": 0.35, "turn": 3.0, "radius": 20, "armor": "UNARMORED", "color": (180, 140, 60), "shoot": True,  "preferred_dist": 400, "unlock_wave": 99, "desc": "Long-range precision. Deadly at distance."},
    "pirate_bomber":   {"tier": 5, "name": "Boom Betty",     "behavior": "bomb",     "hp": 25, "speed": 2.0, "accel": 0.35, "turn": 3.0, "radius": 24, "armor": "ARMORED",   "color": (255, 160, 50), "shoot": False, "preferred_dist": 150, "unlock_wave": 99, "desc": "Explosive kamikaze. Huge blast radius."},
    "pirate_ghost":    {"tier": 5, "name": "Shade Wrynn",    "behavior": "teleport", "hp": 16, "speed": 3.5, "accel": 0.35, "turn": 3.0, "radius": 20, "armor": "SHIELDED",  "color": (150, 80, 200), "shoot": True,  "preferred_dist": 180, "unlock_wave": 99, "desc": "Blink ambusher. Appears, fires, vanishes."},
    "pirate_tank":     {"tier": 5, "name": "Big Hank",       "behavior": "tank",     "hp": 35, "speed": 1.5, "accel": 0.35, "turn": 3.0, "radius": 28, "armor": "ARMORED",   "color": (200, 80, 80),  "shoot": True,  "preferred_dist": 220, "unlock_wave": 99, "desc": "Slow heavy. Spread-fire, massive HP."},
}

# --- Pirate variant keys (indices match sprite sheet positions 0-5) ---
PIRATE_VARIANTS = [
    "pirate_cutlass", "pirate_gunner", "pirate_sniper",
    "pirate_bomber", "pirate_ghost", "pirate_tank",
]

# --- Pirate encounter: shared config for all pirate variants ---
PIRATE_MARAUDER = {
    "spawn_wave": 6,              # first pirate can appear wave 6 (right after 1st boss on wave 5)
    "spawn_chance": 0.18,         # random chance per eligible wave
    "guaranteed_interval": 7,     # force spawn if this many waves pass without a pirate
    "hp_mult": 5.0,
    "reward_credits": 500,
    "reward_materials": 2,
    "color": (220, 50, 60),
    "color_accent": (255, 120, 80),
}

# List of all enemy type keys, ordered by tier then unlock wave
ENEMY_TYPE_LIST = sorted(ENEMY_TYPES.keys(), key=lambda k: (ENEMY_TYPES[k]["tier"], ENEMY_TYPES[k]["unlock_wave"]))

# --- Wave Types: themed enemy compositions ---
WAVE_TYPES = {
    "standard": {"label": "STANDARD ASSAULT", "weights": {"scout": 30, "drone": 20, "interceptor": 15, "sentry": 10, "grunt": 10, "swarm_drone": 15}, "color": UI_BORDER},
    "swarm":    {"label": "SWARM INBOUND",   "weights": {"swarm_drone": 40, "seeker": 20, "swarm_alpha": 25, "tick": 15}, "color": ELEMENTAL_COLOR},
    "heavy":    {"label": "HEAVY CONVOY",    "weights": {"grunt": 20, "enforcer": 20, "juggernaut": 15, "goliath": 15, "brute": 15, "colossus": 15}, "color": BRUTE_COLOR},
    "phantom":  {"label": "GHOST FLEET",     "weights": {"phantom": 35, "cloaker": 20, "wraith": 20, "voidwalker": 15, "shadow": 10}, "color": ENERGY_COLOR},
    "sniper":   {"label": "SNIPER ALLEY",    "weights": {"sentry": 30, "sniper": 30, "artillery": 20, "stalker": 20}, "color": SNIPER_COLOR},
    "armored":  {"label": "ARMORED CONVOY",  "weights": {"shield_bearer": 20, "aegis": 20, "juggernaut": 15, "goliath": 15, "tick": 15, "colossus": 15}, "color": EXPLOSIVE_COLOR},
    "rush":     {"label": "BLITZ RUSH",      "weights": {"scout": 25, "seeker": 20, "charger": 20, "raider": 15, "berserker_e": 10, "swarm_drone": 10}, "color": ENEMY_COLOR},
    "mixed":    {"label": "ALL-OUT WAR",     "weights": {"drone": 10, "interceptor": 10, "sentry": 10, "phantom": 10, "shield_bearer": 10, "grunt": 10, "swarm_drone": 10, "enforcer": 10, "sniper": 10, "bomber": 10}, "color": (255, 255, 255)},
    "elite":    {"label": "ELITE STRIKE",    "weights": {"templar": 20, "annihilator": 20, "omega_drone": 20, "phase_lord": 20, "dreadnought": 20}, "color": (255, 215, 0)},
    "nightmare":{"label": "NIGHTMARE WAVE",  "weights": {"lich": 15, "hive_queen": 15, "harbinger": 15, "dreadnought": 15, "annihilator": 15, "shadow": 10, "phase_lord": 15}, "color": (200, 50, 255)},
    "hazard":   {"label": "HAZARD ZONE",      "weights": {}, "color": (255, 180, 100)},
}

# --- Wave Modifiers ---
WAVE_MODIFIERS = {
    "none":         {"label": "", "color": (100, 100, 100)},
    "double_speed": {"label": "OVERDRIVE", "color": (255, 255, 0), "desc": "Enemies +40% speed"},
    "shield_all":   {"label": "SHIELDED", "color": SHIELD_COLOR, "desc": "All enemies spawn shielded"},
    "regen":        {"label": "REGENERATING", "color": HEALTH_COLOR, "desc": "Enemies slowly heal"},
    "dense":        {"label": "DENSE SWARM", "color": (200, 150, 50), "desc": "+50% enemies, -30% HP each"},
    "volatile":     {"label": "VOLATILE", "color": EXPLOSIVE_COLOR, "desc": "Enemies explode on death"},
    "fog":          {"label": "SENSOR JAM", "color": (80, 80, 120), "desc": "Reduced visibility"},
    "bounty":       {"label": "BOUNTY HUNT", "color": AMMO_COLOR, "desc": "2x credits per kill"},
    "enraged":      {"label": "ENRAGED", "color": (255, 50, 50), "desc": "Enemies deal 2x contact damage"},
    "armored_up":   {"label": "REINFORCED", "color": (200, 150, 80), "desc": "All enemies +50% HP"},
}

# --- Elite enemies ---
ELITE_CHANCE = 0.08
ELITE_MULT = {"hp": 3.0, "speed": 1.15, "radius": 1.3}

# --- Combo / Kill Streak ---
COMBO_WINDOW = 120
COMBO_TIERS = [
    {"name": "TRIPLE KILL", "count": 3, "mult": 1.5, "color": (255, 255, 100)},
    {"name": "KILLING SPREE", "count": 5, "mult": 2.0, "color": (255, 200, 50)},
    {"name": "RAMPAGE", "count": 8, "mult": 3.0, "color": (255, 150, 0)},
    {"name": "UNSTOPPABLE", "count": 12, "mult": 4.0, "color": (255, 50, 50)},
    {"name": "GODLIKE", "count": 20, "mult": 6.0, "color": (255, 0, 255)},
]

# ===================================================================
# DYNAMIC OBJECTIVES - Template system generates 200+ unique objectives
# ===================================================================
OBJ_CONDITIONS = [
    {"id": "no_damage",    "label": "Take no damage",           "type": "survival"},
    {"id": "speed_clear",  "label": "Clear in {time}s",         "type": "timed",    "param": "time",  "values": [15, 20, 25, 30]},
    {"id": "combo",        "label": "Reach {count}-kill combo", "type": "combo",    "param": "count", "values": [3, 5, 8, 12]},
    {"id": "full_hp",      "label": "End at full HP",           "type": "survival"},
    {"id": "kill_elite",   "label": "Kill an elite enemy",      "type": "kill",     "min_wave": 4},
    {"id": "timed_kills",  "label": "Kill {count} in {time}s",  "type": "timed",    "param": "count", "values": [5, 10, 15], "param2": "time", "values2": [10, 15, 20]},
    {"id": "no_miss",      "label": "{pct}% accuracy",          "type": "accuracy", "param": "pct",   "values": [70, 80, 90]},
    {"id": "kill_count",   "label": "Kill {count} enemies",     "type": "kill",     "param": "count", "values": [10, 15, 20, 30]},
    {"id": "no_ult",       "label": "Clear without using ult",  "type": "restriction"},
    {"id": "melee_kills",  "label": "Kill {count} by ramming",  "type": "kill",     "param": "count", "values": [2, 3, 5]},
    {"id": "collect_scraps","label": "Collect {count} scraps",   "type": "collect",  "param": "count", "values": [50, 100, 150]},
    {"id": "collect_mats", "label": "Collect {count} materials", "type": "collect",  "param": "count", "values": [2, 3, 5]},
    {"id": "survive_time", "label": "Survive {time}s",          "type": "timed",    "param": "time",  "values": [30, 45, 60]},
    {"id": "headshot",     "label": "Get {count} critical hits", "type": "kill",    "param": "count", "values": [3, 5, 8]},
    {"id": "no_pickup",    "label": "Clear without pickups",    "type": "restriction"},
    {"id": "kill_type",    "label": "Kill {count} {armor} enemies", "type": "kill", "param": "count", "values": [3, 5], "param2": "armor", "values2": ["SHIELDED", "ARMORED", "SWARM"]},
    {"id": "perfect_combo","label": "Never break combo chain",  "type": "combo"},
    {"id": "low_ammo",     "label": "Clear with <{count} ammo", "type": "restriction", "param": "count", "values": [20, 30, 50]},
    {"id": "dash_kills",   "label": "Dash-kill {count} enemies","type": "kill",     "param": "count", "values": [2, 3, 5]},
    {"id": "multi_weapon", "label": "Use all 3 weapon slots",   "type": "restriction"},
]

OBJ_MODIFIERS = [
    {"id": "timed",     "label": " in {time}s",   "param": "time", "values": [15, 20, 30]},
    {"id": "no_damage", "label": " without damage"},
    {"id": "none",      "label": ""},
]

# Base rewards scale with wave number
OBJ_BASE_CR = 80
OBJ_BASE_SCRAP = 20

# --- Exploration Events ---
EXPLORE_EVENTS = {
    "asteroid_field": {"label": "ASTEROID FIELD", "color": (180, 160, 120)},
    "supply_drop":    {"label": "SUPPLY DROP", "color": AMMO_COLOR},
    "data_cache":     {"label": "DATA CACHE", "color": DATA_CORE_COLOR},
    "scrap_storm":    {"label": "SCRAP STORM", "color": SCRAP_COLOR},
    "derelict_fleet": {"label": "DERELICT FLEET", "color": (80, 90, 100)},
    "rest_stop":      {"label": "REST STOP", "color": HEALTH_COLOR},
    "shop_beacon":    {"label": "SUPPLY BEACON", "color": (255, 255, 255)},
    "rare_asteroid":  {"label": "RARE ASTEROID BELT", "color": (200, 150, 255)},
    "nebula":         {"label": "COSMIC NEBULA", "color": (150, 100, 255)},
}

# --- Weapon-Enemy Resistance Matrix ---
ENEMY_RESISTANCES = {
    "UNARMORED": {"KINETIC": 1.0,  "ENERGY": 1.0,  "EXPLOSIVE": 1.0, "ELEMENTAL": 1.0},
    "SHIELDED":  {"KINETIC": 0.25, "ENERGY": 2.0,  "EXPLOSIVE": 0.25,"ELEMENTAL": 1.5},
    "ARMORED":   {"KINETIC": 0.25, "ENERGY": 0.25, "EXPLOSIVE": 2.0, "ELEMENTAL": 1.5},
    "SWARM":     {"KINETIC": 1.5,  "ENERGY": 0.5,  "EXPLOSIVE": 2.0, "ELEMENTAL": 0.5},
}

# ===================================================================
# BOSS TYPES - MUCH harder now. Multi-phase with enrage mechanics
# ===================================================================
BOSS_TYPES = {
    "Sentinel":     {"wave": 5,  "hp_mult": 1.5,  "armor": "SHIELDED",  "color": SHIELD_COLOR,
                     "summon": "phantom", "summon_interval": 240, "desc": "Ancient Shield Nexus",
                     "unlock_chassis": "Berserker", "unlock_weapon": 12,
                     "enrage_hp": 0.2, "enrage_speed": 1.5, "enrage_fire": 2.0},
    "Ironclad":     {"wave": 10, "hp_mult": 3.0,  "armor": "ARMORED",   "color": EXPLOSIVE_COLOR,
                     "summon": "brute",   "summon_interval": 300, "desc": "Indestructible War Engine",
                     "unlock_chassis": "Wraith", "unlock_weapon": 14,
                     "enrage_hp": 0.15, "enrage_speed": 1.3, "enrage_fire": 2.5},
    "Wraith Queen": {"wave": 15, "hp_mult": 4.5,  "armor": "UNARMORED", "color": (160, 120, 255),
                     "summon": "swarmer", "summon_interval": 150, "desc": "Phantom Matriarch",
                     "unlock_chassis": "Drone Commander", "unlock_weapon": 17,
                     "enrage_hp": 0.2, "enrage_speed": 1.8, "enrage_fire": 2.0},
    "Hive Mind":    {"wave": 20, "hp_mult": 6.0,  "armor": "SWARM",     "color": ELEMENTAL_COLOR,
                     "summon": "tick",    "summon_interval": 100, "desc": "Living Superorganism",
                     "unlock_chassis": "Titan", "unlock_weapon": 15,
                     "enrage_hp": 0.15, "enrage_speed": 1.5, "enrage_fire": 3.0},
    "Overlord":     {"wave": 25, "hp_mult": 8.0,  "armor": "SHIELDED",  "color": (255, 50, 255),
                     "summon": "omega_drone", "summon_interval": 180, "desc": "Supreme Fleet Commander",
                     "unlock_chassis": None, "unlock_weapon": None,
                     "enrage_hp": 0.1, "enrage_speed": 2.0, "enrage_fire": 3.0},
    # --- NEW BOSSES (waves 30-75, cycle every 75 waves) ---
    "Void Reaver":     {"wave": 30,  "hp_mult": 5.0,   "armor": "UNARMORED", "color": (100, 50, 200),
                        "summon": "phantom", "summon_interval": 200, "desc": "Dimensional Predator",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.2, "enrage_speed": 1.6, "enrage_fire": 2.0},
    "Storm Titan":     {"wave": 35,  "hp_mult": 6.0,   "armor": "SHIELDED",  "color": (50, 200, 255),
                        "summon": "sentry", "summon_interval": 250, "desc": "Living Thunderstorm",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.18, "enrage_speed": 1.4, "enrage_fire": 2.5},
    "Plague Mother":   {"wave": 40,  "hp_mult": 6.5,   "armor": "SWARM",     "color": (120, 200, 50),
                        "summon": "swarmer", "summon_interval": 120, "desc": "Parasitic Hive Queen",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.2, "enrage_speed": 1.5, "enrage_fire": 2.5},
    "Siege Breaker":   {"wave": 45,  "hp_mult": 7.0,   "armor": "ARMORED",   "color": (200, 180, 100),
                        "summon": "brute", "summon_interval": 300, "desc": "Unstoppable Siege Engine",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.15, "enrage_speed": 1.3, "enrage_fire": 3.0},
    "Dark Archon":     {"wave": 50,  "hp_mult": 8.5,   "armor": "SHIELDED",  "color": (200, 100, 255),
                        "summon": "phantom", "summon_interval": 180, "desc": "Psionic Nightmare",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.15, "enrage_speed": 1.8, "enrage_fire": 2.5},
    "Crimson Warden":  {"wave": 55,  "hp_mult": 9.5,   "armor": "ARMORED",   "color": (255, 60, 60),
                        "summon": "brute", "summon_interval": 220, "desc": "Blood-Forged Fortress",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.2, "enrage_speed": 1.5, "enrage_fire": 2.5},
    "Null Wyrm":       {"wave": 60,  "hp_mult": 10.0,  "armor": "UNARMORED", "color": (40, 40, 80),
                        "summon": "phantom", "summon_interval": 160, "desc": "Cosmic Void Serpent",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.18, "enrage_speed": 2.0, "enrage_fire": 2.0},
    "Omega Construct": {"wave": 65,  "hp_mult": 11.0,  "armor": "SHIELDED",  "color": (255, 200, 255),
                        "summon": "sentry", "summon_interval": 200, "desc": "Perfected War Machine",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.15, "enrage_speed": 1.6, "enrage_fire": 3.0},
    "Entropy Lord":    {"wave": 70,  "hp_mult": 12.0,  "armor": "SWARM",     "color": (150, 255, 200),
                        "summon": "swarmer", "summon_interval": 140, "desc": "Avatar of Chaos",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.1, "enrage_speed": 1.8, "enrage_fire": 3.0},
    "Primordial":      {"wave": 75,  "hp_mult": 14.0,  "armor": "SHIELDED",  "color": (255, 255, 200),
                        "summon": "phantom", "summon_interval": 150, "desc": "The First and Last Enemy",
                        "unlock_chassis": None, "unlock_weapon": None,
                        "enrage_hp": 0.1, "enrage_speed": 2.0, "enrage_fire": 3.5},
}

# Sorted boss order for rotation
BOSS_ORDER = sorted(BOSS_TYPES.keys(), key=lambda k: BOSS_TYPES[k]["wave"])

BOSS_LOCKED_CHASSIS = {
    "Berserker": "Sentinel", "Wraith": "Ironclad",
    "Drone Commander": "Wraith Queen", "Titan": "Hive Mind",
}

# ===================================================================
# WAVE CURSES / MUTATORS — risk-reward modifiers, offered every 3 waves
# ===================================================================
WAVE_CURSES = {
    "bullet_hell":  {"name": "Bullet Hell",  "desc": "Enemies fire 2x faster", "reward": "+50% credits",  "enemy_fire_mult": 2.0, "credit_mult": 1.5},
    "glass_cannon": {"name": "Glass Cannon", "desc": "2x damage, HP capped at 1", "reward": "+75% credits", "dmg_mult": 2.0, "hp_cap": 1, "credit_mult": 1.75},
    "famine":       {"name": "Famine",       "desc": "No ammo pickups spawn",  "reward": "Kills refund ammo", "no_ammo_pickups": True, "kill_ammo": 5},
    "nemesis":      {"name": "Nemesis",      "desc": "Elite stalker each wave", "reward": "Drops rare materials", "spawn_nemesis": True},
    "iron_will":    {"name": "Iron Will",    "desc": "No healing pickups",     "reward": "+100% scraps",  "no_health_pickups": True, "scrap_mult": 2.0},
    "swarm_surge":  {"name": "Swarm Surge",  "desc": "+50% enemy count",       "reward": "+30% all drops", "enemy_count_mult": 1.5, "drop_mult": 1.3},
}

# ===================================================================
# RUN PERKS — rogue-lite per-run upgrades, offered during explore phases
# ===================================================================
RUN_PERKS = {
    "ricochet":       {"name": "Ricochet",       "desc": "Bullets bounce once off edges",     "icon": "R"},
    "vampiric":       {"name": "Vampiric",       "desc": "Kills have 10% chance to heal 1 HP", "icon": "V"},
    "overclock":      {"name": "Overclock",      "desc": "+25% fire rate, +15% speed",        "icon": "O"},
    "scavenger":      {"name": "Scavenger",      "desc": "+50% pickup magnet range",          "icon": "S"},
    "armor_pierce":   {"name": "Armor Pierce",   "desc": "Ignore 50% enemy resistance",       "icon": "A"},
    "critical_eye":   {"name": "Critical Eye",   "desc": "+10% crit chance",                  "icon": "C"},
    "thick_skin":     {"name": "Thick Skin",     "desc": "+2 max HP",                         "icon": "T"},
    "ammo_hoarder":   {"name": "Ammo Hoarder",   "desc": "+25% ammo from all sources",        "icon": "H"},
    "chain_lightning": {"name": "Chain Lightning", "desc": "ENERGY hits arc to 1 nearby enemy", "icon": "L"},
    "explosive_rounds":{"name": "Explosive Rounds","desc": "EXPLOSIVE hits have +20% AOE",     "icon": "E"},
}

# ===================================================================
# ENEMY ESCALATION — progressive behavior thresholds
# ===================================================================
ESCALATION_DODGE_WAVE = 10       # enemies start dodging bullets
ESCALATION_FORMATION_WAVE = 15   # coordinated attack timing
ESCALATION_AFFIX_WAVE = 20       # elites get random affixes
ESCALATION_ADAPT_WAVE = 25       # enemies adapt to most-used damage type
ELITE_AFFIXES = ["shielded", "teleport", "explosive_death", "vampiric"]

# ===================================================================
# DRONE ENTITY CONSTANTS
# ===================================================================
DRONE_RESPAWN_TIME = 300  # 5 seconds at 60fps
DRONE_ORBIT_INNER = 40   # base drone orbit radius (px)
DRONE_ORBIT_OUTER = 65   # bonus drone orbit radius (px)
DRONE_BASE_COLOR = (255, 220, 100)      # standard drone fill
DRONE_BASE_OUTLINE = (255, 255, 200)    # standard drone border
DRONE_BONUS_COLOR = (80, 220, 255)      # Drone Commander bonus drone fill (cyan)
DRONE_BONUS_OUTLINE = (140, 240, 255)   # bonus drone border
DRONE_BONUS_GLOW = (40, 180, 255)       # bonus drone glow pulse color
DRONE_HIT_RADIUS = 20                   # collision radius for enemy bullets

# ===================================================================
# SALVAGE TYPES - 9 tiers of salvage drops from enemies/asteroids
# ===================================================================
SALVAGE_TYPES = {
    "Scrap Metal":      {"value": 5,   "color": (160, 160, 170), "rarity": 0.30, "min_wave": 1,  "symbol": "S"},
    "Circuit Board":    {"value": 10,  "color": (80, 200, 80),   "rarity": 0.25, "min_wave": 1,  "symbol": "C"},
    "Power Cell":       {"value": 25,  "color": (255, 220, 60),  "rarity": 0.18, "min_wave": 3,  "symbol": "P"},
    "Weapon Fragment":  {"value": 30,  "color": (255, 120, 60),  "rarity": 0.10, "min_wave": 5,  "symbol": "W"},
    "Shield Matrix":    {"value": 50,  "color": (80, 180, 255),  "rarity": 0.07, "min_wave": 7,  "symbol": "M"},
    "Engine Core":      {"value": 75,  "color": (200, 100, 255), "rarity": 0.05, "min_wave": 10, "symbol": "E"},
    "AI Module":        {"value": 100, "color": (255, 50, 200),  "rarity": 0.03, "min_wave": 13, "symbol": "A"},
    "Quantum Shard":    {"value": 150, "color": (100, 255, 200), "rarity": 0.015,"min_wave": 17, "symbol": "Q"},
    "Void Crystal":     {"value": 250, "color": (200, 150, 255), "rarity": 0.005,"min_wave": 20, "symbol": "V"},
}

# ===================================================================
# ASTEROID TYPES - Different materials need different asteroid types
# ===================================================================
ASTEROID_TYPES = {
    "rocky":    {"color": (140, 130, 120), "hp_mult": 1.0, "materials": ["Void Dust"],
                 "material_chance": 0.20, "desc": "Common space rock. Sometimes hides traces of Void Dust within its cracks."},
    "iron":     {"color": (180, 160, 140), "hp_mult": 1.5, "materials": ["Neutronium"],
                 "material_chance": 0.15, "desc": "Dense iron ore forged in ancient supernovae. Tough to crack, but may yield Neutronium."},
    "crystal":  {"color": (200, 150, 255), "hp_mult": 2.0, "materials": ["Plasma Shard", "Cryo Core"],
                 "material_chance": 0.25, "desc": "Shimmering crystalline formation rich in Plasma Shards and Cryo Cores."},
    "ember":    {"color": (255, 180, 80),  "hp_mult": 2.5, "materials": ["Solar Ember"],
                 "material_chance": 0.30, "desc": "Smoldering remnant of a stellar collision. Extremely tough, but rewards Solar Embers."},
    "void":     {"color": (100, 50, 180),  "hp_mult": 3.0, "materials": ["Void Dust", "Neutronium"],
                 "material_chance": 0.40, "desc": "Dark matter anomaly. Nearly indestructible, but rich in Void Dust and Neutronium."},
}

# --- Celestial Materials ---
CELESTIAL_MATERIALS = {
    "Neutronium":   {"color": (200, 220, 255), "rarity": 0.15, "desc": "Impossibly dense fragment of a collapsed star's core. The foundation of the strongest alloys in the galaxy."},
    "Plasma Shard":  {"color": (255, 100, 50),  "rarity": 0.20, "desc": "Crystallized solar plasma, still burning after millennia. Handle with extreme caution -- or don't."},
    "Void Dust":     {"color": (150, 50, 255),  "rarity": 0.25, "desc": "Residue of dark matter, harvested from the spaces between stars. Reality bends around it."},
    "Cryo Core":     {"color": (100, 220, 255), "rarity": 0.20, "desc": "Frozen heart of a dead star, colder than the void itself. Radiates absolute zero energy."},
    "Solar Ember":   {"color": (255, 200, 50),  "rarity": 0.20, "desc": "A fragment of a dying sun, still smoldering with stellar fire. Burns forever."},
}

# --- Workshop Recipes ---
WORKSHOP_RECIPES = {
    # --- Devices: Shields ---
    "Plasma Shield":     {"mats": {"Plasma Shard": 3, "Neutronium": 2}, "type": "device_shield",
                          "desc": "Volatile energy barrier from Sentinel wreckage. +1 shield charge per wave."},
    "Cryo Barrier":      {"mats": {"Cryo Core": 4, "Void Dust": 1}, "type": "device_shield",
                          "desc": "Sub-zero defensive shell. Flash-freezes nearby enemies when you take a hit."},
    # --- Devices: Hull ---
    "Neutron Hull":      {"mats": {"Neutronium": 5, "Cryo Core": 2}, "type": "device_hull",
                          "desc": "Compressed neutron star plating. Nearly indestructible. Max HP +2."},
    "Reactive Armor":    {"mats": {"Neutronium": 4, "Solar Ember": 2}, "type": "device_hull",
                          "desc": "Explosive reactive plates that punish attackers. Reflects 25% damage back."},
    # --- Devices: Engine ---
    "Ember Drive":       {"mats": {"Solar Ember": 3, "Plasma Shard": 2}, "type": "device_engine",
                          "desc": "Micro-fusion drive fueled by solar fragments. Speed +1."},
    "Void Thrusters":    {"mats": {"Void Dust": 5, "Plasma Shard": 1}, "type": "device_engine",
                          "desc": "Dark matter propulsion that warps space around your ship. +50% dash range, -20% cooldown."},
    # --- Devices: Utility ---
    "Ammo Fabricator":   {"mats": {"Plasma Shard": 4, "Cryo Core": 2}, "type": "device_utility",
                          "desc": "Nano-forge that fabricates ammunition from ambient particles. Regen 1 ammo every 5s."},
    "Scrap Magnet":      {"mats": {"Neutronium": 3, "Solar Ember": 1}, "type": "device_utility",
                          "desc": "Graviton tractor array that pulls salvage toward your hull. +100% pickup range."},
    "Targeting Matrix":  {"mats": {"Plasma Shard": 3, "Void Dust": 3}, "type": "device_utility",
                          "desc": "Quantum-locked targeting AI from an assassin dreadnought. +20% weapon accuracy."},
    # --- Devices: Combat ---
    "Overcharge Core":   {"mats": {"Solar Ember": 4, "Plasma Shard": 3}, "type": "device_combat",
                          "desc": "Unstable solar reactor that supercharges weapon systems. +25% weapon damage."},
    "Critical Lens":     {"mats": {"Void Dust": 4, "Cryo Core": 2}, "type": "device_combat",
                          "desc": "Void-tuned optical array that highlights enemy weak points. +15% crit chance."},
    "Blade Array":       {"mats": {"Neutronium": 5, "Solar Ember": 3}, "type": "device_combat",
                          "desc": "Orbiting neutronium blades that shred anything that gets close. 1 dmg/s within 80px."},
    "Predator Scope":    {"mats": {"Void Dust": 3, "Plasma Shard": 2}, "type": "device_combat",
                          "desc": "Thermal predator optics that lock onto wounded prey. +50% dmg to enemies below 50% HP."},
    # --- Weapon unlocks ---
    "Nova Cannon":       {"mats": {"Solar Ember": 5, "Plasma Shard": 3}, "type": "weapon",
                          "desc": "Solar-forged dissolving weapon. Unlocks Acid Pool -- elemental area denial.", "unlock_weapon": 18},
    "Void Piercer":      {"mats": {"Void Dust": 4, "Neutronium": 3}, "type": "weapon",
                          "desc": "Dark matter focusing lens. Unlocks Phase Laser -- a beam that cuts through anything.", "unlock_weapon": 13},
    "Plasma Assembly":   {"mats": {"Plasma Shard": 4, "Solar Ember": 2}, "type": "weapon",
                          "desc": "Superheated plasma containment unit. Unlocks Plasma Caster -- bouncing energy orb.", "unlock_weapon": 20},
    "Gravity Core":      {"mats": {"Void Dust": 5, "Neutronium": 2}, "type": "weapon",
                          "desc": "Miniaturized singularity generator. Unlocks Gravity Bomb -- a black hole on demand.", "unlock_weapon": 23},
    # --- Blueprint unlocks ---
    "Stellar Converter":       {"mats": {"Neutronium": 3, "Solar Ember": 3, "Void Dust": 3}, "type": "blueprint",
                                "desc": "Ancient alien technology that restructures matter at the atomic level. Unlocks Overclock blueprint."},
    "Harmonic Calibrator":     {"mats": {"Plasma Shard": 2, "Cryo Core": 1}, "type": "blueprint",
                                "desc": "Precision frequency tuner that aligns crystal lattice vibrations. Unlocks Splitter blueprint."},
    "Volatile Compound":       {"mats": {"Solar Ember": 2, "Neutronium": 1}, "type": "blueprint",
                                "desc": "Unstable reactive mixture stored in magnetic containment. Unlocks Shrapnel blueprint."},
    "Neural Interface":        {"mats": {"Void Dust": 2, "Plasma Shard": 1}, "type": "blueprint",
                                "desc": "Direct synaptic connection to weapon control systems. Unlocks Chain Lightning blueprint."},
    "Cryo Lattice":            {"mats": {"Cryo Core": 3}, "type": "blueprint",
                                "desc": "Molecular ice framework that channels thermal energy. Unlocks Thermite blueprint."},
    "Nano Fabricator":         {"mats": {"Void Dust": 2, "Neutronium": 1}, "type": "blueprint",
                                "desc": "Microscopic assembly unit for hull-repair nanobots. Unlocks Nanobots blueprint."},
    "Graviton Lens":           {"mats": {"Void Dust": 3, "Solar Ember": 1}, "type": "blueprint",
                                "desc": "Space-warping optic that bends explosive trajectories. Unlocks Proximity Fuse blueprint."},
    "Bioelectric Catalyst":    {"mats": {"Cryo Core": 2, "Solar Ember": 2}, "type": "blueprint",
                                "desc": "Living energy converter from alien biology. Unlocks Acid Pools blueprint."},
    "Combat Stimpack Formula": {"mats": {"Neutronium": 2, "Plasma Shard": 2}, "type": "blueprint",
                                "desc": "Adrenaline synthesis recipe from combat medic archives. Unlocks Adrenaline Rush blueprint."},
    "Phase Distortion Matrix": {"mats": {"Void Dust": 3, "Plasma Shard": 2}, "type": "blueprint",
                                "desc": "Dimensional instability generator for propulsion systems. Unlocks Engine Trail blueprint."},
}

# Device items that can be equipped in device slots (all device_* type recipes)
DEVICE_ITEMS = [name for name, r in WORKSHOP_RECIPES.items() if r["type"].startswith("device_")]

# Maps blueprint recipe name -> synergy name it unlocks
BLUEPRINT_UNLOCKS = {
    "Stellar Converter": "Overclock",
    "Harmonic Calibrator": "Splitter",
    "Volatile Compound": "Shrapnel",
    "Neural Interface": "Chain Lightning",
    "Cryo Lattice": "Thermite",
    "Nano Fabricator": "Nanobots",
    "Graviton Lens": "Proximity Fuse",
    "Bioelectric Catalyst": "Acid Pools",
    "Combat Stimpack Formula": "Adrenaline Rush",
    "Phase Distortion Matrix": "Engine Trail",
}

# Shop upgrade research prerequisites: each PERM_UPGRADE key -> required research item
# Upgrade is disabled until the research is completed. Provides clear guidance.
SHOP_RESEARCH_GATES = {
    "health":       "Reinforced Plating",       # DEFENSE T1
    "speed":        "Thruster Boost",            # MOBILITY T1
    "dash":         "Thruster Boost",            # MOBILITY T1
    "ammo":         "Rifled Barrels",            # KINETIC T1
    "magnet":       "Scrap Collector",           # ECONOMY T1
    "scrapper":     "Scrap Collector",           # ECONOMY T1
    "hardlight":    "Reinforced Plating",        # DEFENSE T1
    "thrift":       "Scrap Collector",           # ECONOMY T1
    "overcharge":   "Ult Capacitor",             # ULTIMATE T1
    "bargain":      "Scrap Collector",           # ECONOMY T1
    "credit_boost": "Scrap Collector",           # ECONOMY T1
    "crit":         "Sharpened Sights",          # OFFENSE T1
    "mat_find":     "Scrap Collector",           # ECONOMY T1
    "regen":        "First Aid Kit",             # SURVIVAL T1
    "multi_drop":   "Scrap Collector",           # ECONOMY T1
}

# Legacy BLUEPRINTS kept for backward compat -- the Research Lab supersedes this
BLUEPRINTS = {
    "Overclock": {"scrap": 200, "cores": 1, "desc": "Illegal overclocking firmware that pushes weapon cyclers past safe limits. Fire rate +20%."},
    "Heavy Caliber": {"scrap": 200, "cores": 1, "desc": "Oversized bore conversion. Massive damage, sluggish muzzle velocity. DMG +50%, Bullet Spd -30%."},
    "Vampirism": {"scrap": 300, "cores": 2, "desc": "Nanoscale parasites harvest cellular energy from destroyed targets. 1% heal on kill."},
    "Splitter": {"scrap": 300, "cores": 2, "desc": "Fragmentation payload for kinetic rounds. Bullets shatter on impact into deadly shrapnel."},
    "Chain Lightning": {"scrap": 300, "cores": 2, "desc": "Tesla relay array for energy weapons. Each hit arcs electricity to nearby enemies."},
    "Shrapnel": {"scrap": 300, "cores": 2, "desc": "Proximity-fused submunitions packed into every explosive round. Kills spawn mini-bombs."},
    "Thermite": {"scrap": 300, "cores": 2, "desc": "Incendiary coating for elemental projectiles. Hits apply searing burn damage over time."},
    "Nanobots": {"scrap": 400, "cores": 3, "desc": "Self-replicating repair swarm that patches hull breaches while you fight. Regen 1 HP/60s."},
    "Engine Trail": {"scrap": 400, "cores": 3, "desc": "Afterburner exhaust igniter. Dashing leaves deadly fire pools in your wake."},
    "Last Stand": {"scrap": 500, "cores": 5, "desc": "Emergency hardlight cocoon activates at the moment of death. Survive lethal damage once per run."},
    "Piercing Rounds": {"scrap": 300, "cores": 2, "desc": "Depleted uranium tips for kinetic ammo. Rounds punch through +1 extra enemy."},
    "EMP Surge": {"scrap": 350, "cores": 3, "desc": "Electromagnetic discharge module. Energy kills release a shockwave that stuns nearby enemies 1s."},
    "Proximity Fuse": {"scrap": 350, "cores": 3, "desc": "Smart detonation circuits for explosive ordnance. Rounds auto-detonate near targets."},
    "Acid Pools": {"scrap": 300, "cores": 2, "desc": "Corrosive residue coating for elemental weapons. Kills leave pools of dissolving acid."},
    "Adrenaline Rush": {"scrap": 400, "cores": 3, "desc": "Combat stimulant injector. 5+ rapid kills trigger an adrenaline spike: fire rate +30%."},
}

SYNERGY_TAGS = {
    "Overclock": "ALL", "Heavy Caliber": "ALL", "Vampirism": "PASSIVE",
    "Splitter": "KINETIC", "Chain Lightning": "ENERGY", "Shrapnel": "EXPLOSIVE",
    "Thermite": "ELEMENTAL", "Nanobots": "PASSIVE", "Engine Trail": "PASSIVE",
    "Last Stand": "PASSIVE", "Piercing Rounds": "KINETIC", "EMP Surge": "ENERGY",
    "Proximity Fuse": "EXPLOSIVE", "Acid Pools": "ELEMENTAL", "Adrenaline Rush": "PASSIVE",
}

# --- Research Lab (300 elements) ---
from research_lab import RESEARCH_LAB, RESEARCH_TAGS, LAB_FILTER_TABS, LAB_TAB_SHORT, LAB_TAG_COLORS

# ===================================================================
# PROGRESSION ROADMAP - Shows the full game structure
# ===================================================================
PROGRESSION_STAGES = [
    {"wave_start": 1,  "wave_end": 5,  "name": "Sector Alpha",   "boss": "Sentinel",     "color": SHIELD_COLOR,    "enemy_tier": 1, "desc": "Training grounds. Basic enemies."},
    {"wave_start": 6,  "wave_end": 10, "name": "Sector Beta",    "boss": "Ironclad",     "color": EXPLOSIVE_COLOR, "enemy_tier": 2, "desc": "Shielded threats appear."},
    {"wave_start": 11, "wave_end": 15, "name": "Sector Gamma",   "boss": "Wraith Queen", "color": (160, 120, 255), "enemy_tier": 3, "desc": "Heavy armor and teleporters."},
    {"wave_start": 16, "wave_end": 20, "name": "Sector Delta",   "boss": "Hive Mind",    "color": ELEMENTAL_COLOR, "enemy_tier": 4, "desc": "Swarms and elite threats."},
    {"wave_start": 21, "wave_end": 25, "name": "Sector Omega",   "boss": "Overlord",     "color": (255, 50, 255),  "enemy_tier": 5, "desc": "Ultimate challenge. All bets off."},
    {"wave_start": 26, "wave_end": 50, "name": "Endless Abyss",  "boss": "Cycling",      "color": (255, 215, 0),   "enemy_tier": 5, "desc": "Bosses cycle. +50% HP each loop."},
]

# ===================================================================
# CAMPAIGNS - Structured mission sets with specific objectives
# ===================================================================
CAMPAIGNS = {
    "Frontier Patrol": {
        "desc": "Patrol the outer rim. Defend civilian vessels and map uncharted sectors.",
        "color": (80, 200, 255),
        "reward_credits": 5000,
        "reward_unlock": None,
        "missions": [
            {"name": "Escort Duty", "desc": "Defend a transport ship for 3 waves", "type": "defend", "target": 3, "diff": 0.5},
            {"name": "Uncharted Signal", "desc": "Discover 3 derelicts in deep space", "type": "discover", "target": 3, "diff": 0.5},
            {"name": "Refugee Rescue", "desc": "Protect civilian pods - keep 4+ alive", "type": "defend_count", "target": 4, "diff": 0.5},
            {"name": "Asteroid Survey", "desc": "Mine 20 asteroids for mineral data", "type": "asteroids", "target": 20, "diff": 1.0},
            {"name": "Sentinel Patrol", "desc": "Defeat the Sentinel guarding sector exit", "type": "boss", "target": "Sentinel", "diff": 1.0},
        ]
    },
    "Convoy Raiders": {
        "desc": "Enemy supply convoys fuel the war machine. Intercept and loot them.",
        "color": (255, 150, 50),
        "reward_credits": 8000,
        "reward_unlock": "Corsair",
        "missions": [
            {"name": "Blockade Run", "desc": "Break through 5 waves of convoy guards", "type": "survive", "target": 5, "diff": 1.0},
            {"name": "Cargo Heist", "desc": "Collect 30 salvage from destroyed escorts", "type": "salvage", "target": 30, "diff": 1.0},
            {"name": "Shield Disruptor", "desc": "Destroy 15 shielded escort ships", "type": "armor_kills", "target": 15, "armor": "SHIELDED", "diff": 1.0},
            {"name": "Ironclad Ambush", "desc": "Defeat the convoy flagship Ironclad", "type": "boss", "target": "Ironclad", "diff": 1.0},
            {"name": "Grand Theft Cargo", "desc": "Loot 10 celestial materials from wreckage", "type": "materials", "target": 10, "diff": 1.0},
        ]
    },
    "Shadow Recon": {
        "desc": "Infiltrate Wraith territory. Gather intel and sabotage their fleet.",
        "color": (160, 100, 255),
        "reward_credits": 12000,
        "reward_unlock": "Specter",
        "missions": [
            {"name": "Deep Scan", "desc": "Survive 8 waves in Wraith space undetected", "type": "survive", "target": 8, "diff": 1.0},
            {"name": "Data Extraction", "desc": "Discover and loot 5 enemy derelicts", "type": "discover", "target": 5, "diff": 1.0},
            {"name": "Sabotage Run", "desc": "Destroy 20 armored installations", "type": "armor_kills", "target": 20, "armor": "ARMORED", "diff": 1.0},
            {"name": "Wraith Queen Hunt", "desc": "Track and eliminate the Wraith Queen", "type": "boss", "target": "Wraith Queen", "diff": 1.0},
            {"name": "Ghost Protocol", "desc": "Reach wave 15 taking minimal damage", "type": "low_damage", "target": 15, "diff": 1.0},
        ]
    },
    "Last Stand": {
        "desc": "The Hive approaches. Rally defenders and hold the line at all costs.",
        "color": (255, 50, 100),
        "reward_credits": 20000,
        "reward_unlock": "Juggernaut",
        "missions": [
            {"name": "Rally Point", "desc": "Defend the station for 10 waves", "type": "defend", "target": 10, "diff": 1.0},
            {"name": "Swarm Exterminator", "desc": "Eliminate 50 swarm units", "type": "armor_kills", "target": 50, "armor": "SWARM", "diff": 1.5},
            {"name": "Supply Interdiction", "desc": "Collect 15 rare salvage under fire", "type": "salvage", "target": 15, "diff": 1.5},
            {"name": "Hive Mind Core", "desc": "Destroy the Hive Mind", "type": "boss", "target": "Hive Mind", "diff": 1.5},
            {"name": "Overlord Showdown", "desc": "Final battle against the Overlord", "type": "boss", "target": "Overlord", "diff": 1.5},
        ]
    },
}

# ===================================================================
# VISUAL OVERRIDES -- "Clean Command" theme
# Everything below replaces the original visual constants above.
# Game data (CHASSIS, WEAPONS, ENEMIES, etc.) is unchanged.
# ===================================================================

# --- NEW UI Theme ---
UI_BG = (12, 14, 22, 220)
UI_BORDER = (70, 140, 200)
UI_ACCENT = (100, 180, 255)
UI_ACCENT_2 = (255, 190, 70)
UI_ACCENT_3 = (120, 255, 160)
SCANLINE_COLOR = (0, 0, 0, 0)

# --- NEW Text Tiers (higher contrast) ---
TEXT_DISABLED  = (90, 95, 110)
TEXT_SECONDARY = (160, 165, 180)
TEXT_HINT      = (190, 195, 210)
TEXT_NORMAL    = (225, 228, 240)
TEXT_BRIGHT    = (255, 255, 255)
TAB_INACTIVE   = (120, 125, 140)

# --- NEW Semantic UI Colors ---
CLR_PANEL_BG    = (16, 18, 28)
CLR_PANEL_DARK  = (12, 14, 22)
CLR_ROW_BG      = (18, 22, 32)
CLR_ROW_HOVER   = (28, 38, 58)
CLR_ROW_ACTIVE  = (22, 32, 48)
CLR_DIVIDER     = (40, 45, 58)
CLR_BADGE_BG    = (32, 36, 48)
CLR_BAR_BG      = (10, 12, 20)
CLR_SUCCESS     = (60, 200, 120)
CLR_ERROR       = (220, 70, 70)
CLR_WARNING     = (255, 180, 60)
CLR_INFO        = (80, 170, 255)
CLR_GOLD        = (255, 210, 80)
CLR_TEAL        = (0, 220, 185)
CLR_ACCENT2     = (180, 50, 255)
CLR_ACCENT3     = (255, 100, 210)
CLR_DANGER2     = (140, 25, 32)

# --- NEW Font Size Tiers ---
FONT_TITLE  = 36
FONT_HEADER = 28
FONT_BODY   = 22
FONT_SMALL  = 18
FONT_TINY   = 15
FONT_MICRO  = 13

# --- Spacing Constants ---
SP_XS   = 4     # Tight gaps (between pips, inline elements)
SP_SM   = 8     # Small gaps (between related items, inner padding)
SP_MD   = 12    # Medium gaps (section spacing, row padding)
SP_LG   = 20    # Large gaps (between sections, panel padding)
SP_XL   = 32    # Extra-large gaps (major section breaks)

# --- Layout Constants (proportional defaults) ---
LIST_W = 720
LIST_X = 50
DP_GAP = 15
DP_MARGIN = 20
DP_CONTENT_W = 480
DP_BAR_W = 400
SHIP_PREVIEW_SZ = 128
