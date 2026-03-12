import pygame
import random
import math
from settings import *
from enemies import Enemy, Boss, Asteroid, Derelict, Pickup, SpaceMine, GravityWell, CelestialDrop, LostElement, AllyShip, CargoShip, CivilianPod, ConvoyShip, NemesisEnemy, BountyHunter, MercenaryShip, MercSquadShip, WanderingTrader, LoreBeacon, WeaponModPickup, AttackCoordinator
from copilots import CoPilot
from sprites import get_sprite
from fonts import get_font
from research_effects import get_research_bonuses, WEAPON_RESEARCH_GATES, WEAPON_PURCHASE_GATES, format_research_summary, format_research_badges
from perk_engine import PerkEngine
from ui_theme import CLR, FONT as TF, Layout as TL, UI as TUI, draw_panel as t_draw_panel, draw_bar as t_draw_bar, draw_badge as t_draw_badge, draw_corner_brackets as t_draw_brackets, draw_scanlines as t_draw_scanlines, draw_section_label as t_draw_section, draw_pip_bar as t_draw_pips, lerp as t_lerp
from ui_components import draw_resource_bar as t_res_bar, draw_screen_header as t_header, draw_footer as t_footer, draw_list_item as t_list_item, draw_scrollable_list as t_scroll_list, draw_menu_item as t_menu_item, draw_stat_row as t_stat_row, draw_button as t_button
from weapon_animations import ANIM_FNS as WEAPON_ANIM_FNS, radial_glow as wa_radial_glow
from enemy_ai import EnemyAISystem, AIDirector
from menu_states import State

# --- GAMEPLAY STATE ---
class PlayingState(State):
    def enter(self, diff=1.0, start_wave=1):
        self.diff_mult = diff
        # 3-Layer AI system — mode tied to difficulty
        _ai_mode = AI_DIFFICULTY_MAP.get(diff, "OFF")
        self.ai_system = EnemyAISystem(_ai_mode)
        # Restore learned AI data from save file (persists across sessions)
        # Load if saved mode has at least the layers needed for current mode
        # APEX data works for EVOLVED/ADAPTIVE; EVOLVED works for ADAPTIVE
        _ai_mode_rank = {"OFF": 0, "ADAPTIVE": 1, "EVOLVED": 2, "APEX": 3}
        _saved_ai = self.app.save_data.get(AI_SAVE_KEY, None)
        if _saved_ai and isinstance(_saved_ai, dict):
            _ai_data = _saved_ai.get("ai_system", None)
            if _ai_data and _ai_mode_rank.get(_ai_data.get("mode"), 0) >= _ai_mode_rank.get(_ai_mode, 0):
                self.ai_system.import_learned_data(_ai_data)
        # AI Director — thin wrapper sharing AdaptiveLearner from ai_system
        self.ai_director = AIDirector()
        if self.ai_system.adaptive:
            self.ai_director.set_learner(self.ai_system.adaptive, self.ai_system.tracker)
        if _saved_ai and isinstance(_saved_ai, dict):
            self.ai_director.import_data(_saved_ai.get("director", None))
        # AI toggle — can be disabled mid-run from pause menu [A]
        self._ai_disabled = False
        self.paused = False
        self.game_mode = self.app.save_data.get("game_mode", "campaign")
        self.boss_rush_index = 0; self.boss_rush_break_timer = 0
        self.hazard_timer = 0; self.drone_timer = 0; self.drone_positions = []
        pygame.time.set_timer(SPAWN_EVENT, EARLY_SPAWN_MIN_INTERVAL)
        self.score = 0; self.player_pos = pygame.Vector2(WIDTH//2, HEIGHT//2)
        self.player_vel = pygame.Vector2(0, 0); self.thrusting = False; self.bank_angle = 0.0
        self.enemies = []; self.bosses = []; self.bullets = []; self.enemy_bullets = []
        self._all_targets = []  # cached enemies+bosses, rebuilt each frame in _update_impl
        self._txt_cache = {}  # font render cache: (text, font_id, color) -> Surface
        self._attack_coordinator = AttackCoordinator()
        self.lightning_lines = []; self.particles = []; self.floating_texts = []
        chassis = CHASSIS[self.app.save_data["current_chassis"]]
        device_hp = 2 if "Neutron Hull" in self.app.save_data.get("equipped_devices", []) else 0
        # Research bonuses
        self.r_bonus = get_research_bonuses(self.app.save_data.get("researched_items", []))
        rb = self.r_bonus
        # Perk engine: consumes weapon_perk dict for gameplay effects
        self.perks = PerkEngine(rb.get("weapon_perk", {}))
        # Research HUD data (cached once, not per-frame)
        self._research_lines = format_research_summary(rb)
        self._research_badges = format_research_badges(rb)
        # Touch / click support for HUD elements
        self._weapon_slot_rects = {}  # slot_index -> Rect
        self._shield_btn_rect = None  # [Q] Shield activation
        self._dash_btn_rect = None    # [SHIFT] Dash
        self._hp_btn_rect = None      # [E] HP ration
        self._ammo_btn_rect = None    # [R] Ammo refill
        self._pwr_btn_rect = None     # [T] Power surge
        self._ult_btn_rect = None     # [Y] Ultimate
        self._item_rects = {}  # legacy item_key -> Rect
        # Deploy device + merc touch buttons
        self._deploy_btn_missile = None
        self._deploy_btn_tesla = None
        self._deploy_btn_shield = None
        self._deploy_btn_flame = None
        self._merc_btn_strike = None; self._merc_btn_heavy = None
        self._merc_btn_bomber = None; self._merc_btn_sniper = None; self._merc_btn_swarm = None
        self._pause_btn_rect = pygame.Rect(WIDTH - 60, 6, 50, 36)
        self._resume_btn_rect = None; self._quit_btn_rect = None
        self._show_controls = False  # Controls overlay toggle
        self._controls_btn_rect = None  # CONTROLS button in pause screen
        self._controls_back_rect = None  # BACK button in controls overlay
        self._autofire_btn_rect = None  # computed in draw, next to weapon slots
        self._autofire_on = False  # Toggle: auto-fire enabled
        self._touch_move = False  # True when touch-moving
        self._touch_move_origin = None  # Where finger first touched (for virtual joystick)
        self._touch_firing = False  # Long-press fire
        self._touch_press_time = 0  # Frame when touch started (for long press detection)
        self._touch_long_press_threshold = 18  # Frames to wait before firing (~0.3s at 60fps)
        self._research_count = len(self.app.save_data.get("researched_items", []))
        self._research_summary_timer = 0  # countdown; set after wave announce
        self._research_summary_triggered = False
        self._research_proc_cd = 0  # cooldown for combat proc floating text
        self.max_health = 3 + self.app.save_data["perm_levels"]["health"] + chassis["hp"] + device_hp + rb.get("max_health", 0)
        if rb.get("max_health_mult", 1.0) > 1.0:
            self.max_health = int(self.max_health * rb["max_health_mult"])
        # Run modifiers: apply stat multipliers
        self._run_mods = self.app.save_data.get("active_run_modifiers", [])
        self._run_mod_dmg = 1.0
        self._run_mod_berserker_stacks = 0
        for _rm_key in self._run_mods:
            _rm = RUN_MODIFIERS.get(_rm_key, {})
            if "hp_mult" in _rm: self.max_health = max(1, int(self.max_health * _rm["hp_mult"]))
            if "dmg_mult" in _rm: self._run_mod_dmg *= _rm["dmg_mult"]
            if "crit_mult" in _rm: pass  # applied in apply_damage_logic
            if "magnet_mult" in _rm: pass  # applied in magnet_range calc
        # Ascension damage bonus
        self._ascension_level = self.app.save_data.get("ascension_level", 0)
        if self._ascension_level > 0:
            self._run_mod_dmg *= (1.0 + min(self._ascension_level * ASCENSION_DMG_BONUS, ASCENSION_DMG_CAP))
        self.current_health = self.max_health
        # Inventory from research (Phase 4)
        self.inventory = {"health": 0, "shield": 0, "ammo": 0, "power": 0}
        self._research_start_items = []
        for item in rb.get("start_items", []):
            if item in self.inventory:
                self.inventory[item] += 1
                self._research_start_items.append(item.upper())
        # Supply consumption (per-run consumables)
        _supplies = self.app.save_data.get("purchased_supplies", {})
        _equip_lvls = self.app.save_data.get("equipment_levels", {})
        for _sk, _sq in _supplies.items():
            if _sq <= 0:
                continue
            _si = SHOP_SUPPLIES.get(_sk)
            if not _si:
                continue
            _eff = _si["effect"]
            _val = _si["value"] * _sq
            if _eff == "start_health":
                self.inventory["health"] = self.inventory.get("health", 0) + int(_val)
            elif _eff == "start_ammo":
                pass  # applied later after ammo init
            elif _eff == "start_shield":
                self.inventory["shield"] = self.inventory.get("shield", 0) + int(_val)
            elif _eff == "start_dmg_boost":
                pass  # applied later to power_boost_timer
            elif _eff == "start_ult":
                pass  # applied later to ult_meter
        self._supply_start_ammo = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                       if SHOP_SUPPLIES.get(k, {}).get("effect") == "start_ammo" and v > 0)
        self._supply_dmg_boost = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                      if SHOP_SUPPLIES.get(k, {}).get("effect") == "start_dmg_boost" and v > 0)
        self._supply_ult = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                if SHOP_SUPPLIES.get(k, {}).get("effect") == "start_ult" and v > 0)
        self._supply_scrap_mult = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                       if SHOP_SUPPLIES.get(k, {}).get("effect") == "scrap_mult" and v > 0)
        # Supply active abilities (one-time or auto-triggering per run)
        self._supply_radar_dur = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                      if SHOP_SUPPLIES.get(k, {}).get("effect") == "start_radar" and v > 0)
        self._supply_radar_timer = 0  # countdown frames - enemies glow while > 0
        self._supply_flare_charges = sum(v for k, v in _supplies.items()
                                          if SHOP_SUPPLIES.get(k, {}).get("effect") == "pickup_magnet_once" and v > 0)
        self._supply_flare_used = False
        self._supply_cryo_charges = sum(v for k, v in _supplies.items()
                                         if SHOP_SUPPLIES.get(k, {}).get("effect") == "freeze_all_once" and v > 0)
        self._supply_cryo_dur = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                     if SHOP_SUPPLIES.get(k, {}).get("effect") == "freeze_all_once" and v > 0)
        self._supply_cryo_used = False
        self._supply_decoy_dur = sum(SHOP_SUPPLIES[k]["value"] * v for k, v in _supplies.items()
                                      if SHOP_SUPPLIES.get(k, {}).get("effect") == "start_decoy" and v > 0)
        self._supply_decoy_timer = int(self._supply_decoy_dur * FPS) if self._supply_decoy_dur > 0 else 0
        self._supply_decoy_pos = pygame.Vector2(WIDTH // 2, HEIGHT // 4) if self._supply_decoy_timer > 0 else None
        # Equipment effects (permanent passive)
        self._equip_pickup_range = _equip_lvls.get("auto_magnet", 0) * SHOP_EQUIPMENT.get("auto_magnet", {}).get("value", 0)
        self._equip_free_shot = _equip_lvls.get("ammo_recycler", 0) * SHOP_EQUIPMENT.get("ammo_recycler", {}).get("value", 0)
        self._equip_low_hp_dmg = _equip_lvls.get("combat_stim", 0) * SHOP_EQUIPMENT.get("combat_stim", {}).get("value", 0)
        self._equip_scrap_mult = _equip_lvls.get("scrap_compressor", 0) * SHOP_EQUIPMENT.get("scrap_compressor", {}).get("value", 0)
        self._equip_stun_immune = _equip_lvls.get("hardened_cockpit", 0) > 0
        self._equip_core_chance = _equip_lvls.get("core_extractor", 0) * SHOP_EQUIPMENT.get("core_extractor", {}).get("value", 0)
        self._equip_dmg_reduction = _equip_lvls.get("adaptive_plating", 0) * SHOP_EQUIPMENT.get("adaptive_plating", {}).get("value", 0)
        self._equip_show_hp = _equip_lvls.get("threat_detector", 0) > 0
        self._equip_speed_bonus = _equip_lvls.get("overclock_module", 0) * SHOP_EQUIPMENT.get("overclock_module", {}).get("value", 0)
        self._equip_mat_drop = _equip_lvls.get("material_scanner", 0) * SHOP_EQUIPMENT.get("material_scanner", {}).get("value", 0)
        # Alien tech effects (loaded from save)
        _at_lvls = self.app.save_data.get("alien_tech_levels", {})
        self._at_passive_dodge = _at_lvls.get("evasion_matrix", 0) * SHOP_ALIEN_TECH.get("evasion_matrix", {}).get("value", 0)
        self._at_plunder_bonus = _at_lvls.get("plunder_protocol", 0) * SHOP_ALIEN_TECH.get("plunder_protocol", {}).get("value", 0)
        self._at_dash_enhance = _at_lvls.get("marauder_engine", 0) * SHOP_ALIEN_TECH.get("marauder_engine", {}).get("value", 0)
        self._at_fire_slow = _at_lvls.get("pirate_jammer", 0) * SHOP_ALIEN_TECH.get("pirate_jammer", {}).get("value", 0)
        # Pirate Marauder tracking
        self._pirate_marauder_active = False
        self._pirate_marauder_ref = None
        self._last_pirate_wave = 0  # wave when last pirate spawned (0 = never)
        self._run_pirate_kills = 0
        self._pirate_negotiate_active = False
        self._pirate_negotiate_timer = 0
        self._pirate_negotiate_options = None
        self._pirate_loot_active = False
        self._pirate_loot_items = []
        # Run stat trackers (accumulated per-run, flushed to save_data at _record_run_history)
        self._run_elite_kills = 0
        self._run_pickups = 0
        self._run_scraps = 0
        self._run_ammo_empty = False
        self._run_low_hp_waves = 0
        self.shoot_cooldown = 0; self.dash_cooldown = 0; self.i_frames = 0; self.screen_shake = 0; self.shake_dir = pygame.Vector2(0, 0)
        self._drain_cd = 0  # Soul Siphon drain heal cooldown (frames)
        # Ion Cannon charge system
        self._ion_charging = False
        self._ion_charge = 0        # charge frames (0 = not charging)
        self._ion_charge_pct = 0    # charge level passed to fire_weapon
        self._ion_max_charge = 90   # 1.5s full charge at 60fps
        self._ion_min_charge = 15   # minimum frames before fire counts as charged
        self.recoil_offset = pygame.Vector2(0, 0)
        # --- Ship glow: cached radial gradient surface ---
        self._ship_glow_surf = self._build_ship_glow()
        self.shield_timer = 0; self.screen_flash = 0; self.flash_color = (255,255,255)
        self.has_hardlight = self.app.save_data["perm_levels"].get("hardlight", 0) > 0
        self.hardlight_active = self.has_hardlight
        # Slot system: get slot counts from chassis level
        chassis_name = self.app.save_data["current_chassis"]
        chassis_lvl = self.app.save_data.get("chassis_levels", {}).get(chassis_name, 1)
        self.slot_config = CHASSIS_SLOTS.get(chassis_name, CHASSIS_SLOTS["Standard"]).get(chassis_lvl, CHASSIS_SLOTS["Standard"][1])
        self.weapon_slot_count = self.slot_config["weapons"]
        self.mod_slot_count = self.slot_config["mods"]
        self.device_slot_count = self.slot_config["devices"]
        self.copilot_slot_count = self.slot_config["copilots"]
        # Enforce mod slot limit on active synergies
        active_syns = self.app.save_data.get("active_synergies", [])[:self.mod_slot_count]
        self.has_last_stand = "Last Stand" in active_syns
        self.active_synergies = active_syns
        self.ult_meter = int(self._supply_ult * 100) if self._supply_ult > 0 else 0
        self.max_ult = 100; self.ult_active_timer = 0; self._active_ult_name = ""
        # --- Super Hull superpower system ---
        self._is_super_hull = chassis_name in self.app.save_data.get("super_hull_forged", [])
        self._super_hull_data = SUPER_HULLS.get(chassis_name, {}) if self._is_super_hull else {}
        self._sp_cooldown = 0          # frames remaining on cooldown
        self._sp_active_timer = 0      # frames remaining on active duration
        self._sp_max_cooldown = self._super_hull_data.get("sp_cooldown", 0)
        self._sp_max_duration = self._super_hull_data.get("sp_duration", 0)
        # Titan: gravity well position
        self._sp_gravity_well_pos = None
        # Juggernaut: trail positions
        self._sp_trail_timer = 0
        self._sp_shockwave_particles = []
        # Swarm Admiral: drone regen phase
        self._sp_drone_regen = False
        # Harbinger: ignited enemies set
        self._sp_ignited_enemies = set()
        # Wraith: clone position
        self._sp_clone_pos = None
        self._sp_clone_weapon = 0
        self.current_slot = 0
        chassis_wep = CHASSIS_WEAPONS.get(chassis_name, 1)
        player_loadout = list(self.app.save_data["loadout"][:self.weapon_slot_count])
        self.gameplay_loadout = [chassis_wep] + player_loadout
        # Adaptive spawn: analyze player loadout to determine counter armor type
        _dmg_type_counts = {}
        for _wid in self.gameplay_loadout:
            _wdata = WEAPONS.get(_wid, {})
            _dtype = _wdata.get("type", "KINETIC")
            _dmg_type_counts[_dtype] = _dmg_type_counts.get(_dtype, 0) + 1
        self._player_dominant_dmg = max(_dmg_type_counts, key=_dmg_type_counts.get) if _dmg_type_counts else "KINETIC"
        self._counter_armor = COUNTER_ARMOR_MAP.get(self._player_dominant_dmg, "UNARMORED")
        bonus_ammo = self.app.save_data["perm_levels"]["ammo"] * 20
        base_ammo = 100 + bonus_ammo + int(rb.get("ammo_bonus", 0))
        self.ammo = {i: base_ammo for i in range(1, self.weapon_slot_count + 1)}
        # Perk engine: per-weapon bonus ammo
        for _si in range(1, self.weapon_slot_count + 1):
            _sw = self.gameplay_loadout[_si] if _si < len(self.gameplay_loadout) else 0
            _pba = self.perks.get_bonus_ammo(_sw)
            if _pba and _si in self.ammo: self.ammo[_si] += _pba
        # Supply: bonus starting ammo
        if self._supply_start_ammo > 0:
            for _si in self.ammo:
                self.ammo[_si] += int(self._supply_start_ammo)
        # Device effects
        self.equipped_devices = list(self.app.save_data.get("equipped_devices", [])[:self.device_slot_count])
        self.device_ammo_timer = 0  # for Ammo Fabricator
        self.scrap_drops = []; self.burn_effects = []; self.regen_timer = 0; self.nanobot_timer = 0; self.perm_regen_timer = 0; self.syn_text_cd = {}
        self._deployed_turrets = []  # Gatling Turret + device deployables
        self._deploy_charges = {}  # {device_name: 1/0} charge tracking for deployable devices
        _deployable_names = ["Missile Battery", "Tesla Pylon", "Shield Drone", "Flame Sentry"]
        for _dn in _deployable_names:
            if _dn in self.equipped_devices:
                self._deploy_charges[_dn] = 1
        # Mercenary squad state
        self.adrenaline_timer = 0; self.adrenaline_decay = 0; self.adrenaline_kills = 0
        # Mercenary squads: each purchased type gets its own key (F5-F9)
        self._merc_squads = {}  # type_key -> {"available": bool, "ships": [], "deployed": bool}
        self._merc_ships = []  # all merc ships (also in ally_ships)
        _supplies = self.app.save_data.get("purchased_supplies", {})
        for _sk, _sv in _supplies.items():
            _merc_item = SHOP_MERCS.get(_sk)
            if _sv > 0 and _merc_item and _merc_item.get("effect") == "merc_squad":
                _mtype = _merc_item["value"]
                self._merc_squads[_mtype] = {"available": True, "ships": [], "deployed": False}
        self.asteroids = []; self.derelicts = []; self.pickups = []
        self.space_mines = []; self.gravity_wells = []
        self.laser_beam = None; self.asteroid_timer = 0; self.derelict_timer = 0
        self.drill_active = 0  # Asteroid Drill contact aura timer
        self.power_boost_timer = int(self._supply_dmg_boost * FPS) if self._supply_dmg_boost > 0 else 0
        self.wave_phase = "combat"; self.explore_timer = 0
        self.current_wave = max(1, start_wave)
        self.app.bg_wave = self.current_wave
        self.enemies_to_spawn = min(40, 4 + int(self.current_wave * 1.2))
        self.spawned_this_wave = 0; self.wave_timer = 0
        self.boss_spawned = False; self.dynamic_tension = 1.0
        self.wave_type = "standard"; self.wave_modifier = "none"; self.explore_event = None
        self.wave_env = "normal"; self._env_ast_density = 1.0; self._env_tint = None
        self.env_splash_timer = 0; self.env_splash_text = ""; self.env_splash_color = (160, 160, 160)
        self.wave_tip_text = ""; self.wave_tip_color = (160, 160, 160)
        self.wave_announce_timer = 90; self.last_chance_shown = False; self.wave_clear_timer = 0
        self.combo_count = 0; self.combo_timer = 0; self.combo_mult = 1.0
        self.combo_tier_name = ""; self.combo_tier_color = (255,255,255); self.combo_display_timer = 0
        self.wave_objective = self.generate_objective()
        self.objective_failed = False; self.obj_hide_timer = 0
        self.obj_splash_timer = 120; self.obj_splash_sub = ""
        self.obj_splash_text = f"OBJECTIVE: {self.wave_objective['label'].upper()}"
        self.obj_splash_color = (100, 255, 150)
        self.objective_stats = {"damage_taken": 0, "wave_start_time": pygame.time.get_ticks(), "max_combo": 0,
            "elite_killed": False, "shots_fired": 0, "shots_hit": 0, "timed_kills": 0,
            "kills": 0, "ult_used": False, "melee_kills": 0, "scraps_collected": 0,
            "mats_collected": 0, "crits": 0, "pickups_collected": 0, "combo_broken": False,
            "dash_kills": 0, "slots_used": [0], "killed_SHIELDED": 0, "killed_ARMORED": 0, "killed_SWARM": 0}
        self.cumulative_stats = {"damage_taken": 0, "kills": 0, "shots_fired": 0, "shots_hit": 0,
            "crits": 0, "dash_kills": 0, "pickups_collected": 0, "mats_collected": 0,
            "scraps_collected": 0, "max_combo": 0, "melee_kills": 0}
        self.obj_bonus_mult = 2.0; self.obj_streak = 0; self.obj_timer = 0
        if self.wave_objective.get("time_limit", 0) > 0:
            self.obj_timer = self.wave_objective["time_limit"] * FPS
        self.celestial_drops = []; self.lost_elements = []
        # Explore phase enhancement entities
        self.wandering_traders = []; self.lore_beacons = []
        self._explore_objective = None; self._explore_obj_progress = 0; self._explore_obj_complete = False
        self._trader_shop_active = False; self._trader_shop_items = []; self._trader_shop_cursor = 0; self._trader_ref = None
        self._lore_seen = set(self.app.save_data.get("lore_seen", []))
        self._next_env = "normal"; self._next_env_tint = None; self._weather_transition_progress = 0.0
        self._solar_surge_active = False; self._solar_surge_timer = 0
        # Combat variety overhaul state
        self._bounty_target = None
        self._bounty_name = ""
        self._last_bounty_wave = 0
        # Dimensional Rift system (replaces skip explore + route choices)
        self._rift_active = False
        self._rift_options = []         # list of rift keys
        self._rift_cursor = 0
        self._rift_offered_this_wave = False
        self._rift_selection = None     # active rift key or None
        self._rift_effects = {}         # active rift effects dict
        self._rift_reward_mult = 1.0    # reward multiplier from chosen rift
        self._rift_chaos_timer = 0      # timer for chaos dimension modifier rotation
        self._rift_phase_timer = 0      # timer for phantom zone phasing
        self._rift_gravity_center = pygame.Vector2(WIDTH // 2, HEIGHT // 2)
        self._rift_visibility_surf = None  # cached for shadow realm
        self._rift_setup_explore = False  # flag to run explore setup after Stay
        # Random mid-wave events
        self._random_event_cooldown = 0
        self._random_event_active = None
        self._random_event_timer = 0
        self._power_surge_timer = 0     # temporary damage boost
        self._power_surge_mult = 1.0
        self._escort_active = False
        self._escort_ship = None
        self._active_weapon_mod = None
        self._weapon_mod_pickups = []
        self._forced_env = None
        self._forced_modifier = None
        # Copilot(s)
        cp = self.app.save_data.get("current_copilot", "None")
        cp_color = COPILOTS.get(cp, {"color": (200,200,200)})["color"]
        self.copilot = CoPilot(cp, cp_color, "")
        self.copilot2 = None
        if self.copilot_slot_count >= 2:
            cp2 = self.app.save_data.get("current_copilot_2", "None")
            if cp2 != "None" and cp2 != cp:
                cp2_color = COPILOTS.get(cp2, {"color": (200,200,200)})["color"]
                self.copilot2 = CoPilot(cp2, cp2_color, "", wing_side="right")
        self.drone_timer = 0
        self.chassis_lvl = chassis_lvl  # store for drone/perk use
        # --- L5 Perk Flags ---
        has_l5 = chassis_lvl >= 5
        chassis_name_cur = self.app.save_data["current_chassis"]
        self.perk_versatile = has_l5 and chassis_name_cur == "Standard"
        self.perk_reinforced = has_l5 and chassis_name_cur == "Tank"
        self.perk_shadow_strike = has_l5 and chassis_name_cur == "Ninja"
        self.shadow_strike_ready = False  # set True after dash
        self.perk_blood_pact = has_l5 and chassis_name_cur == "Vampire"
        self.blood_pact_kills = 0
        self.perk_fury_cascade = has_l5 and chassis_name_cur == "Berserker"
        self.perk_bastion = has_l5 and chassis_name_cur == "Sentinel"
        self.bastion_timer = 0
        self.perk_phase_walk = has_l5 and chassis_name_cur == "Wraith"
        self.cloak_timer = 0
        self.perk_hive_mind = has_l5 and chassis_name_cur == "Drone Commander"
        self.perk_siege_engine = has_l5 and chassis_name_cur == "Titan"
        # --- Reinforced perk: boost device HP ---
        if self.perk_reinforced and "Neutron Hull" in self.equipped_devices:
            self.max_health += 1  # extra +1 HP (total +3)
            self.current_health = self.max_health
        # Blade Array timer (deals damage to nearby enemies every 60 frames)
        self.blade_array_timer = 0
        # Guided Laser Array timer
        self._guided_laser_timer = 0
        self._guided_laser_target = None
        # Plasma Shield: gives shield charges but does NOT auto-activate — player must press [S] or click
        _shield_dur_mult = 1.0 + rb.get("shield_duration", 0)  # Research shield duration bonus
        self._shield_dur_mult = _shield_dur_mult  # Cache for runtime shield activations
        # --- Cached fonts & surfaces for performance ---
        self._f_small = TF.BODY_SM
        self._f_float_big = TF.BODY_MD
        self._f_hud = TF.BODY_XS
        self._f_big = TF.BODY_LG
        self._fog_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._flash_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._hud_bar = pygame.Surface((WIDTH, 48), pygame.SRCALPHA)
        self._hud_bar.fill((4, 6, 12, 160))
        # --- Pre-rendered sprite caches for per-frame blit optimization ---
        self._bullet_body_cache = {}  # keyed by w_id -> Surface (body only, no trail)
        self._particle_dot_cache = {}  # keyed by (r, g, b, sz) -> Surface
        self._enemy_bullet_cache = {}  # keyed by (r, g, b) -> Surface
        self._scrap_drop_cache = {}  # keyed by (r, g, b) -> Surface
        self._celestial_drop_cache = {}  # keyed by (r, g, b) -> Surface
        self._frame_ticks = pygame.time.get_ticks()
        # --- Campaign Mission State ---
        self.ally_ships = []; self.ally_bullets = []
        self.cargo_ships = []; self.civilian_pods = []; self.convoy_ships = []
        self.mission_active = False; self.mission_type = None
        self.mission_data = {}; self.mission_complete_timer = 0; self.mission_failed = False
        self.mission_waves_survived = 0
        camp_name = self.app.save_data.get("active_campaign")
        mission_idx = self.app.save_data.get("active_mission")
        if camp_name and camp_name in CAMPAIGNS and mission_idx is not None:
            camp = CAMPAIGNS[camp_name]
            if mission_idx < len(camp["missions"]):
                mission = camp["missions"][mission_idx]
                self.mission_active = True
                self.mission_type = mission["type"]
                self.mission_data = {"name": mission["name"], "desc": mission["desc"],
                    "target": mission["target"], "campaign": camp_name,
                    "mission_idx": mission_idx, "armor_filter": mission.get("armor"),
                    "progress": 0, "pods_saved": 0, "pods_lost": 0, "pods_total": 0,
                    "asteroids_mined": 0, "salvage_collected": 0, "materials_collected": 0,
                    "convoy_spawn_timer": 0, "pod_spawn_timer": 0, "armor_kills": 0,
                    "discovered": 0, "damage_taken": 0}
                self._init_mission()
                # Suppress random wave objectives during missions
                self.wave_objective = None; self.objective_failed = True; self.obj_hide_timer = 999
        # --- Wave Curse / Mutator System ---
        self.curse_selection_active = False
        self.curse_options = []
        self.active_curse = None
        # --- Rogue-lite Run Perks ---
        self.perk_selection_active = False
        self.perk_options = []
        self.run_perks = []  # list of perk keys, persists within run
        self._perk_offered_this_wave = False  # prevents re-offering perks after selection/skip
        # --- Enemy Escalation: damage type tracking for adaptation ---
        self._wave_dmg_counts = {"KINETIC": 0, "ENERGY": 0, "EXPLOSIVE": 0, "ELEMENTAL": 0}
        self._wave_adapted = False
        # --- Destructible Drones ---
        self.drone_entities = []  # list of dicts: {pos, hp, max_hp, respawn_cd, angle, alive}
        self._drone_entities_init = False  # lazy init on first combat frame
        # === GAME THEORY SYSTEMS ===
        # System 1: Gambit (risk escalation / loss aversion)
        self.gambit_mult = GAMBIT_START_MULT
        self.gambit_banked = GAMBIT_START_MULT
        self.gambit_all_in = False
        self.gambit_selection_active = False
        self.gambit_options = ["RAISE", "BANK", "ALL IN"]
        self._gambit_cursor = 0
        self._gambit_done_this_wave = False
        self._popups_this_wave = 0  # cap popups per wave transition
        # System 2: Mercenary encounters (Prisoner's Dilemma)
        self.merc_ships = []
        self.merc_encounter_active = False
        self.merc_encounter_options = []
        self._merc_cursor = 0
        self._merc_next_wave = self.current_wave + random.randint(MERC_ENCOUNTER["spawn_interval_min"], MERC_ENCOUNTER["spawn_interval_max"])
        self._merc_ally_active = False  # merc is currently fighting alongside
        self._merc_stealing = False     # merc is stealing pickups this wave
        # System 3: Nemesis (Nash Equilibrium / mixed strategy)
        self.nemesis_enemies = []
        self._run_dmg_tracker = {"KINETIC": 0, "ENERGY": 0, "EXPLOSIVE": 0, "ELEMENTAL": 0}
        self._nemesis_last_wave = 0
        # System 4: Black Market (information asymmetry)
        self.black_market_active = False
        self._bm_crates = []
        self._bm_cursor = 0
        # System 5: Reputation duality (Hero vs Pirate)
        self.reputation = self.app.save_data.get("reputation", 0)
        self._rep_npc_next_wave = self.current_wave + random.randint(REPUTATION_CONFIG["npc_interval_min"], REPUTATION_CONFIG["npc_interval_max"])
        self._rep_cargo_ships = []   # cargo ships spawned for rep events (not campaign)
        self._rep_civilian_pods = [] # civilian pods spawned for rep events
        self.bounty_hunters = []
        self._bounty_hunter_wave_cd = 0
        # System 6: Boss Wagers (commitment device)
        self.wager_active = False
        self.wager_selection_active = False
        self._wager_cursor = 0
        self._wager_choice = None  # key from BOSS_WAGERS
        self._wager_keys = list(BOSS_WAGERS.keys())
        # System 7: Field Requisition (explore phase credit sink)
        self.field_req_active = False
        self._field_req_cursor = 0
        self._field_req_items = list(FIELD_REQUISITION["items"].keys())
        self._field_req_purchased = []
        self._seen_field_req = False
        # Temporary buffs from field requisition (reset at wave start)
        self._field_dmg_boost = 1.0
        self._field_shield_charges = 0
        self._field_speed_boost = 1.0
        self._field_crit_surge = 0.0
        # --- Cached font references (avoid get_font() / hasattr checks per frame) ---
        self._ai_frame_counter = 0
        self._overlay_bg_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._bullet_trail_info = {
            1: (20, 3, 0), 2: (16, 4, (160,100,40)), 3: (16, 2, 0), 4: (10, 2, (120,20,40)),
            5: (14, 3, 0), 7: (22, 2, 0), 8: (8, 2, 0), 9: (20, 5, (120,120,130)),
            10: (40, 3, 0), 11: (8, 2, 0), 14: (14, 2, (255,120,20)), 16: (10, 2, (60,120,140)),
            18: (10, 2, (40,100,20)), 19: (10, 3, (180,80,20)), 22: (10, 2, 0),
            24: (14, 3, 0), 25: (22, 4, (200,60,10)), 26: (8, 2, (120,80,20)),
            27: (28, 3, 0), 28: (12, 2, (60,100,15)), 29: (20, 5, (60,80,110)),
            32: (12, 3, 0), 35: (16, 3, (220,80,10)), 37: (15, 2, 0), 38: (10, 2, (140,120,70)),
        }
        # HUD text surface caches (invalidated by key comparison)
        self._hud_score_label = None
        self._hud_score_val = None
        self._hud_score_key = None
        self._hud_wave_surf = None
        self._hud_wave_key = -1
        self._hud_cr_label = None
        self._hud_cr_val = None
        self._hud_cr_key = None
        self._hud_scrap_label = None
        self._hud_scrap_val = None
        self._hud_scrap_key = None
        self._cached_mod_badge = None
        self._cached_mod_key = None
        self._cached_rift_badge = None
        self._cached_rift_badge_key = None
        # Cached panel background surfaces
        self._cached_obj_panel_bg = None
        self._cached_left_panel_bg = None
        self._cached_mission_panel_bg = None
        self._pb_surf_normal = None
        self._pb_surf_paused = None
        self._bot_bar = None
        # Cached font references for HUD/draw sections
        self._f_obj_badge = TF.BODY_MICRO
        self._f_obj_label = get_font(FONT_SMALL)
        self._f_obj_label_sm = TF.BODY_XS
        self._f_obj_label_xs = TF.BODY_MICRO
        self._f_obj_rew = TF.BODY_MICRO
        self._f_sector = TF.BODY_XS
        self._f_wave_ann = TF.TITLE_XL
        self._f_prev = TF.BODY_SM
        self._f_prev_sm = TF.BODY_XS
        self._f_wave_tip = get_font(FONT_SMALL)
        self._f_splash_chain = [TF.TITLE_LG, TF.TITLE_MD, TF.TITLE_SM, TF.BODY_LG]
        self._f_env_splash = get_font(FONT_BODY)
        self._f_combo = TF.TITLE_MD
        self._f_combo_lbl = TF.BODY_MICRO
        self._f_tier = TF.BODY_LG
        self._f_rbadge = TF.BODY_MICRO
        self._f_mod_badge = TF.BODY_MICRO
        self._f_asc_badge = TF.BODY_MICRO
        self._f_wep_name = TF.BODY_XS
        self._f_mod = TF.BODY_MICRO
        self._obj_hud_font = TF.BODY_SM
        self._obj_hud_font_sm = TF.BODY_XS
        self._surge_hud_font = TF.BODY_LG
        self._surge_hud_font_lg = TF.TITLE_MD
        self._wc_font = TF.TITLE_LG
        self._wc_text_white = None  # built on first use (needs font)
        self._f_pause = TF.TITLE_XL
        self._f_h = TF.TITLE_SM
        self._f_b = TF.BODY_MD
        self._f_s = TF.BODY_SM
        self._f_xs = TF.BODY_XS
        self._f_pause_sm = TF.BODY_MICRO
        self._f_rift_title = TF.TITLE_MD
        self._f_rift_body = TF.BODY_SM
        self._f_rift_desc = TF.BODY_XS
        self._f_rift_hint = TF.BODY_MICRO
        self._f_wmod_badge = TF.BODY_MICRO
        self._f_escort = TF.BODY_SM
        self._f_mission = TF.BODY_XS
        self._f_mission_sm = TF.BODY_MICRO

    # =================================================================
    #  GAME THEORY — Gambit, Wager, Black Market, Nemesis, Rep, Merc
    # =================================================================
    def _start_gambit_selection(self):
        """Show gambit choice after wave clear."""
        if self.current_wave < GAMBIT_MIN_WAVE:
            return
        self.gambit_selection_active = True
        self._gambit_cursor = 0
        self._gambit_done_this_wave = True

    def _resolve_gambit(self, choice):
        """Apply gambit choice."""
        self.gambit_selection_active = False
        if choice == "RAISE":
            self.gambit_mult += GAMBIT_RAISE_AMOUNT
            self.gambit_all_in = False
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 40),
                "vel": pygame.Vector2(0, -1.5), "text": f"GAMBIT RAISED: {self.gambit_mult:.1f}x",
                "life": 80, "color": CLR_GAMBIT_GOLD, "_dmg": 12})
        elif choice == "BANK":
            self.gambit_banked = self.gambit_mult
            self.app.save_data["gambit_lifetime_banked"] = self.app.save_data.get("gambit_lifetime_banked", 0) + self.gambit_mult
            self.gambit_mult = GAMBIT_START_MULT
            self.gambit_all_in = False
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 40),
                "vel": pygame.Vector2(0, -1.5), "text": f"BANKED {self.gambit_banked:.1f}x!",
                "life": 100, "color": CLR_GAMBIT_BANK, "_dmg": 15})
            self.screen_flash = 6; self.flash_color = CLR_GAMBIT_BANK
        elif choice == "ALL IN":
            self.gambit_mult *= GAMBIT_ALL_IN_MULT
            self.gambit_all_in = True
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 40),
                "vel": pygame.Vector2(0, -1.5), "text": f"ALL IN! {self.gambit_mult:.1f}x",
                "life": 120, "color": CLR_GAMBIT_ALLIN, "_dmg": 18})
            self.screen_shake = 8; self.screen_flash = 8; self.flash_color = CLR_GAMBIT_ALLIN

    def _start_wager_selection(self):
        """Show wager choice before boss wave."""
        self.wager_selection_active = True
        self._wager_cursor = 0

    def _resolve_wager(self, key):
        """Apply wager choice, deduct credits, buff boss."""
        self.wager_selection_active = False
        wager = BOSS_WAGERS[key]
        if wager["cost"] > 0 and self.app.save_data["credits"] < wager["cost"]:
            # Can't afford — fall back to pass
            key = "pass"; wager = BOSS_WAGERS["pass"]
        if wager["cost"] > 0:
            self.app.save_data["credits"] -= wager["cost"]
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": f"WAGER: -{wager['cost']}CR — {wager['label']}!",
                "life": 100, "color": wager["color"], "_dmg": 15})
        self._wager_choice = key
        self.wager_active = key != "pass"

    def _apply_wager_to_boss(self, boss):
        """Buff boss based on active wager."""
        if not self._wager_choice or self._wager_choice == "pass":
            return
        wager = BOSS_WAGERS[self._wager_choice]
        boss.health = int(boss.health * wager["boss_hp_mult"])
        boss.max_health = boss.health
        if hasattr(boss, 'speed'):
            boss.speed *= wager["boss_speed_mult"]

    def _resolve_wager_win(self):
        """Player killed boss while wager active — pay out (scaled by wave)."""
        if not self._wager_choice or self._wager_choice == "pass":
            return
        wager = BOSS_WAGERS[self._wager_choice]
        # Wave-scaled rewards: higher waves pay more
        _wave_mult = max(1.0, min(1.0 + (self.current_wave - WAGER_WAVE_SCALE_BASE) * WAGER_WAVE_SCALE_RATE, WAGER_WAVE_SCALE_CAP))
        cr = int(wager["reward_credits"] * _wave_mult)
        if cr > 0:
            self.app.save_data["credits"] += cr
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 60),
                "vel": pygame.Vector2(0, -1.5), "text": f"WAGER WON! +{cr}CR",
                "life": 120, "color": (255, 220, 50), "_dmg": 20})
            self.screen_flash = 12; self.flash_color = wager["color"]
        if wager["reward_material"]:
            mat_name = random.choice(list(CELESTIAL_MATERIALS.keys()))
            self.app.save_data["celestial_inventory"][mat_name] = self.app.save_data["celestial_inventory"].get(mat_name, 0) + 1
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 30),
                "vel": pygame.Vector2(0, -1), "text": f"+1 {mat_name}!", "life": 90,
                "color": CELESTIAL_MATERIALS[mat_name]["color"], "_dmg": 10})
        # Legendary titles
        if self._wager_choice == "legendary":
            boss_name = ""
            if self.bosses:
                boss_name = getattr(self.bosses[0], 'boss_name', 'Boss') if hasattr(self.bosses[0], 'boss_name') else "Boss"
            elif hasattr(self, '_last_boss_name'):
                boss_name = self._last_boss_name
            title = f"{boss_name} Slayer"
            if title not in self.app.save_data.get("wager_titles", []):
                self.app.save_data.setdefault("wager_titles", []).append(title)
        self._wager_choice = None; self.wager_active = False

    def _resolve_wager_loss(self):
        """Player died with active wager — credits already lost."""
        self._wager_choice = None; self.wager_active = False

    def _start_black_market(self):
        """Open black market crate selection."""
        self.black_market_active = True
        self._bm_cursor = 0
        bm = BLACK_MARKET
        self._bm_crates = ["rusty", "sealed", "void"]
        if self.app.save_data.get("black_market_purchases", 0) >= bm["trust_threshold"]:
            self._bm_crates.append("insider")

    def _resolve_black_market(self, crate_key):
        """Buy a crate and resolve reward."""
        self.black_market_active = False
        bm = BLACK_MARKET
        crate = bm["crates"][crate_key]
        cost = crate["cost"]
        # Rep pirate discount
        if self.reputation <= -3:
            _disc = 0
            for _t, _b in REPUTATION_CONFIG["pirate_thresholds"].items():
                if self.reputation <= _t and "market_discount" in _b:
                    _disc = max(_disc, _b["market_discount"])
            cost = int(cost * (1.0 - _disc))
        if self.app.save_data["credits"] < cost:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": "NOT ENOUGH CREDITS", "life": 60, "color": (255, 80, 80)})
            return
        self.app.save_data["credits"] -= cost
        self.app.save_data["black_market_purchases"] = self.app.save_data.get("black_market_purchases", 0) + 1
        # Roll reward tier
        weights = crate["weights"]
        tiers = list(weights.keys()); probs = list(weights.values())
        tier = random.choices(tiers, weights=probs, k=1)[0]
        reward = bm["reward_tiers"][tier]
        if tier == "trap":
            # Spawn elite enemies
            for _ in range(reward.get("elite_count", 3)):
                _et = list(ENEMY_TYPES.keys())
                _en = Enemy((random.randint(100, WIDTH - 100), random.randint(-60, -20)), self.diff_mult, self.current_wave, enemy_type=random.choice(_et), is_elite=True)
                _en.health *= ELITE_MULT.get("hp", 2.0); _en.max_health = _en.health
                self.enemies.append(_en)
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -2), "text": "IT'S A TRAP!", "life": 100, "color": (255, 50, 50), "_dmg": 20})
            self.screen_shake = 15; self.screen_flash = 10; self.flash_color = (255, 50, 50)
        else:
            # Credits
            cr_min, cr_max = reward.get("credits", (0, 0))
            cr = random.randint(cr_min, cr_max)
            if cr > 0:
                self.app.save_data["credits"] += cr
            # Scraps
            sc_min, sc_max = reward.get("scraps", (0, 0))
            sc = random.randint(sc_min, sc_max)
            if sc > 0:
                self.app.save_data["scraps"] += sc
            # Materials
            if reward.get("material"):
                mat_count = reward.get("material_count", 1)
                for _ in range(mat_count):
                    mat_name = random.choice(list(CELESTIAL_MATERIALS.keys()))
                    self.app.save_data["celestial_inventory"][mat_name] = self.app.save_data["celestial_inventory"].get(mat_name, 0) + 1
            desc = reward.get("desc", "")
            txt = f"{desc}! +{cr}CR +{sc}S"
            col = (255, 220, 50) if tier == "jackpot" else (100, 255, 150)
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -0.4), "text": txt, "life": 210, "color": col, "_dmg": 15 if tier == "jackpot" else 10})
            if tier == "jackpot":
                self.screen_flash = 10; self.flash_color = (255, 220, 50)

    # =================================================================
    #  EXPLORE EVENT SETUP — called when entering explore phase
    # =================================================================
    def _setup_explore_events(self):
        """Set up AI learning, explore events, weather preview, etc. for the explore phase."""
        # AI: trigger end-of-wave learning (NEAT evolution, adaptive update, PPO flush)
        if not self._ai_disabled:
            _wave_stats = {
                "kills": self.objective_stats.get("kills", 0),
                "damage_taken": self.objective_stats.get("damage_taken", 0),
                "shots_hit": self.objective_stats.get("shots_hit", 0),
                "shots_fired": self.objective_stats.get("shots_fired", 0),
            }
            self.ai_system.end_wave(_wave_stats)
        # Reset field requisition buffs for the new wave
        self._field_dmg_boost = 1.0
        self._field_shield_charges = 0
        self._field_speed_boost = 1.0
        self._field_crit_surge = 0.0
        # --- Explore event pool with weighted selection ---
        _all_events = list(EXPLORE_EVENTS.keys()) + ["black_market", "field_requisition"]
        _ev_weights = [EXPLORE_EVENT_WEIGHTS.get(k, 15) for k in EXPLORE_EVENTS.keys()] + [BLACK_MARKET["event_weight"], FIELD_REQUISITION["event_weight"]]
        # Zero out ineligible events
        _nem_cfg = NEMESIS_CONFIG
        for _ei, _ek in enumerate(list(EXPLORE_EVENTS.keys())):
            if _ek == "pirate_ambush" and not (self.current_wave >= PIRATE_MARAUDER["spawn_wave"] and not self._pirate_marauder_active):
                _ev_weights[_ei] = 0
            elif _ek == "nemesis_ambush" and not (self.current_wave >= _nem_cfg["first_wave"] and (self.current_wave - self._nemesis_last_wave) >= _nem_cfg["spawn_interval"]):
                _ev_weights[_ei] = 0
            elif _ek == "lore_beacon" and len(self._lore_seen) >= len(LORE_ENTRIES):
                _ev_weights[_ei] = 0
        self.explore_event = random.choices(_all_events, weights=_ev_weights, k=1)[0]
        # Wave 1 explore: gentle introduction — supply drop
        if self.current_wave == 1:
            self.explore_event = "supply_drop"
        # Wave 2 explore: rest stop if hurt, otherwise supply/data cache
        elif self.current_wave == 2:
            if self.current_health < self.max_health:
                self.explore_event = "rest_stop"
            else:
                self.explore_event = random.choice(["data_cache", "supply_drop", "scrap_storm"])
        # Pre-boss prep: guarantee field requisition on wave 4 if player hasn't seen it yet
        elif self.current_wave == 4 and not getattr(self, '_seen_field_req', False):
            self.explore_event = "field_requisition"
        # Early waves: guarantee a new event so players see variety immediately
        elif self.current_wave == 3 and self.explore_event not in ("mine_drift", "gravity_riptide", "lore_beacon", "field_requisition"):
            self.explore_event = random.choice(["mine_drift", "gravity_riptide", "lore_beacon"])
        ev = self.explore_event
        # --- Explore mini-objective (30% chance) ---
        self._explore_objective = None; self._explore_obj_progress = 0; self._explore_obj_complete = False
        if random.random() < EXPLORE_OBJECTIVE_CHANCE:
            _obj_keys = list(EXPLORE_OBJECTIVES.keys())
            if ev not in ("pirate_ambush", "nemesis_ambush"):
                _obj_keys = [k for k in _obj_keys if k != "survive_ambush"]
            if _obj_keys:
                _obj_key = random.choice(_obj_keys)
                self._explore_objective = dict(EXPLORE_OBJECTIVES[_obj_key])
                self._explore_objective["key"] = _obj_key
        # --- Boss warning: alert player during explore before boss wave ---
        _next_wave = self.current_wave + 1
        if _next_wave % 5 == 0 and _next_wave >= 5:
            _boss_idx = ((_next_wave // 5) - 1) % len(BOSS_ORDER)
            _boss_name = BOSS_ORDER[_boss_idx]
            _boss_armor = BOSS_TYPES[_boss_name].get("armor", "UNARMORED")
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 50), "vel": pygame.Vector2(0, 0), "text": f"WARNING: {_boss_name.upper()} INCOMING!", "life": 180, "color": (255, 80, 80), "_dmg": 20})
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80), "vel": pygame.Vector2(0, 0), "text": f"Armor: {_boss_armor} - Equip accordingly!", "life": 150, "color": (255, 200, 100), "_dmg": 12})
        # --- Wandering Trader (independent of event, 12% chance wave 8+) ---
        self.wandering_traders.clear(); self.lore_beacons.clear()
        if self.current_wave >= WANDERING_TRADER["first_wave"] and random.random() < WANDERING_TRADER["spawn_chance"]:
            self.wandering_traders.append(WanderingTrader())
        # --- Space weather preview: pre-select next wave environment ---
        _next_wave = self.current_wave + 1
        _next_is_boss = _next_wave % 5 == 0
        if _next_is_boss:
            self._next_env = "normal"; self._next_env_tint = None
        else:
            _env_keys = list(WAVE_ENV_WEIGHTS.keys())
            _env_wts = [WAVE_ENV_WEIGHTS[k] for k in _env_keys]
            self._next_env = random.choices(_env_keys, weights=_env_wts, k=1)[0]
            self._next_env_tint = WAVE_ENVIRONMENTS.get(self._next_env, WAVE_ENVIRONMENTS["normal"]).get("tint")
        self._weather_transition_progress = 0.0
        self._solar_surge_active = False; self._solar_surge_timer = 0
        # --- Handle explore event ---
        if ev == "black_market":
            self._start_black_market()
        elif ev == "field_requisition" and self.current_wave >= FIELD_REQUISITION["first_wave"]:
            self._start_field_requisition()
        elif ev == "asteroid_field":
            for _ in range(random.randint(8,12)): self.asteroids.append(Asteroid())
        elif ev == "supply_drop":
            for _ in range(random.randint(3,5)): self.pickups.append(Pickup((random.randint(80,WIDTH-80), random.randint(-80,-20))))
        elif ev == "data_cache":
            self.derelicts.append(Derelict()); self.app.save_data["data_cores"] += 1
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, 80), "vel": pygame.Vector2(0, -0.5), "text": "+1 DATA CORE", "life": 90, "color": DATA_CORE_COLOR})
        elif ev == "scrap_storm":
            for _ in range(15):
                sal = self.pick_salvage_type()
                self.scrap_drops.append({"pos": pygame.Vector2(random.randint(50,WIDTH-50), random.randint(-100,-20)), "vel": pygame.Vector2(random.uniform(-0.5,0.5), random.uniform(0.5,1.5)), "value": sal["value"], "life": 600, "color": sal["color"], "name": sal["name"], "symbol": sal["symbol"]})
        elif ev == "derelict_fleet":
            for _ in range(random.randint(3,5)): self.derelicts.append(Derelict())
        elif ev == "rest_stop":
            _rest_heal = 2 if self.current_health < self.max_health * 0.5 else 1
            self.current_health = min(self.max_health, self.current_health + _rest_heal)
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2), "vel": pygame.Vector2(0, -1), "text": f"REST STOP: +{_rest_heal} HP", "life": 90, "color": HEALTH_COLOR, "_dmg": 15})
        elif ev == "shop_beacon":
            self.pickups.append(Pickup((WIDTH//2-60, -20), "health")); self.pickups.append(Pickup((WIDTH//2, -40), "ammo")); self.pickups.append(Pickup((WIDTH//2+60, -20), "power"))
        elif ev == "rare_asteroid":
            for _ in range(random.randint(6, 10)): self.asteroids.append(Asteroid())
            for _ in range(random.randint(1, 2)):
                self.lost_elements.append(LostElement((random.randint(100, WIDTH-100), random.randint(-100, -20))))
        elif ev == "nebula":
            for _ in range(random.randint(2, 3)):
                self.lost_elements.append(LostElement((random.randint(80, WIDTH-80), random.randint(-120, -20))))
            self.pickups.append(Pickup((random.randint(100, WIDTH-100), -40), "health"))
        elif ev == "mine_drift":
            for _ in range(random.randint(8, 12)): self.space_mines.append(SpaceMine())
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80), "vel": pygame.Vector2(0, -0.5), "text": "WARNING: MINES DETECTED", "life": 90, "color": (200, 60, 60), "_dmg": 18})
        elif ev == "gravity_riptide":
            _n_wells = random.randint(1, 2)
            for _ in range(_n_wells):
                _gw_pos = (random.randint(200, WIDTH - 200), random.randint(150, HEIGHT - 150))
                self.gravity_wells.append(GravityWell(_gw_pos))
                for _ in range(random.randint(2, 4)):
                    _pk_off = pygame.Vector2(random.uniform(-80, 80), random.uniform(-80, 80))
                    self.pickups.append(Pickup((int(_gw_pos[0] + _pk_off.x), int(_gw_pos[1] + _pk_off.y))))
        elif ev == "solar_surge":
            self._solar_surge_active = True; self._solar_surge_timer = 0
            for _ in range(random.randint(4, 6)): self.asteroids.append(Asteroid())
            for _ in range(random.randint(2, 3)): self.pickups.append(Pickup((random.randint(80, WIDTH - 80), random.randint(-80, -20))))
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80), "vel": pygame.Vector2(0, -0.5), "text": "SOLAR SURGE INCOMING!", "life": 90, "color": (255, 180, 50), "_dmg": 18})
        elif ev == "pirate_ambush":
            _pv_idx = random.randint(0, len(PIRATE_VARIANTS) - 1)
            _pv_key = PIRATE_VARIANTS[_pv_idx]
            _pm = Enemy((random.randint(100, WIDTH - 100), random.randint(-50, -20)), self.diff_mult, self.current_wave, enemy_type=_pv_key)
            _pm.is_pirate_marauder = True; _pm._pm_sprite_variant = _pv_idx
            _pm.health = int(_pm.health * PIRATE_MARAUDER["hp_mult"]); _pm.max_health = _pm.health
            self.enemies.append(_pm)
            self._pirate_marauder_active = True; self._pirate_marauder_ref = _pm; self._last_pirate_wave = self.current_wave
            self._pirate_negotiate_active = True; self._pirate_negotiate_timer = 0
            self._pirate_negotiate_options = self._generate_pirate_offer()
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80), "vel": pygame.Vector2(0, -1.5), "text": "PIRATE AMBUSH!", "life": 120, "color": (255, 80, 80), "_dmg": 15})
            self.screen_shake = 10
        elif ev == "nemesis_ambush":
            self._spawn_nemesis()
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 120), "vel": pygame.Vector2(0, -1), "text": "YOUR NEMESIS HUNTS YOU", "life": 100, "color": NEMESIS_CONFIG["color_glow"], "_dmg": 18})
        elif ev == "lore_beacon":
            _unseen = [i for i in range(len(LORE_ENTRIES)) if i not in self._lore_seen]
            if _unseen:
                self.lore_beacons.append(LoreBeacon((random.randint(100, WIDTH - 100), random.randint(-100, -20))))
        if ev not in ["asteroid_field", "scrap_storm", "mine_drift", "gravity_riptide", "solar_surge"]:
            for _ in range(random.randint(2,4)): self.asteroids.append(Asteroid())

    # =================================================================
    #  FIELD REQUISITION — explore phase credit sink
    # =================================================================
    def _start_field_requisition(self):
        """Open field requisition shop during explore phase."""
        self.field_req_active = True
        self._field_req_cursor = 0
        self._field_req_purchased = []
        self._seen_field_req = True

    def _buy_field_req(self, item_key):
        """Purchase a field requisition buff."""
        if item_key in self._field_req_purchased:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": "ALREADY PURCHASED", "life": 60, "color": (255, 150, 50)})
            return
        _item = FIELD_REQUISITION["items"][item_key]
        _cost = _item["base_cost"] + self.current_wave * _item["wave_cost_scale"]
        if self.app.save_data["credits"] < _cost:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": "NOT ENOUGH CREDITS", "life": 60, "color": (255, 80, 80)})
            return
        self.app.save_data["credits"] -= _cost
        self._field_req_purchased.append(item_key)
        _eff = _item["effect"]
        if _eff == "dmg_boost":
            self._field_dmg_boost = _item["value"]
        elif _eff == "shield_charge":
            self._field_shield_charges += int(_item["value"])
        elif _eff == "ammo_refill":
            for _si in self.ammo:
                self.ammo[_si] = min(self.ammo[_si] + 200, 200)
        elif _eff == "speed_boost":
            self._field_speed_boost = _item["value"]
        elif _eff == "crit_surge":
            self._field_crit_surge = _item["value"]
        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
            "vel": pygame.Vector2(0, -1), "text": f"ACQUIRED: {_item['label']}",
            "life": 90, "color": _item["color"], "_dmg": 12})

    def _spawn_nemesis(self):
        """Spawn a Nemesis enemy based on current damage type distribution."""
        nem = NemesisEnemy(
            (random.randint(100, WIDTH - 100), random.randint(-60, -20)),
            self.diff_mult, self.current_wave, self._run_dmg_tracker
        )
        self.nemesis_enemies.append(nem)
        self._nemesis_last_wave = self.current_wave
        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80),
            "vel": pygame.Vector2(0, -1), "text": "NEMESIS APPROACHES...",
            "life": 100, "color": NEMESIS_CONFIG["color_glow"], "_dmg": 15})
        self.screen_shake = 8

    def _change_reputation(self, delta, reason=""):
        """Adjust reputation and show feedback."""
        old = self.reputation
        self.reputation = max(REPUTATION_CONFIG["min"], min(REPUTATION_CONFIG["max"], self.reputation + delta))
        self.app.save_data["reputation"] = self.reputation
        if delta > 0:
            col = (100, 255, 200)
            txt = f"REPUTATION +{delta}" + (f" ({reason})" if reason else "")
        else:
            col = (255, 100, 80)
            txt = f"REPUTATION {delta}" + (f" ({reason})" if reason else "")
        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 120),
            "vel": pygame.Vector2(0, -1), "text": txt, "life": 80, "color": col, "_dmg": 8})
        # Check title transitions
        if self.reputation >= 10 and old < 10:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 160),
                "vel": pygame.Vector2(0, -1), "text": "TITLE: GUARDIAN", "life": 120, "color": CLR_HERO, "_dmg": 20})
        elif self.reputation <= -10 and old > -10:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 160),
                "vel": pygame.Vector2(0, -1), "text": "TITLE: OUTLAW", "life": 120, "color": CLR_MERC_HOSTILE, "_dmg": 20})

    def _get_rep_bonus(self, key):
        """Get a specific bonus value from reputation thresholds."""
        if self.reputation >= 0:
            for threshold in sorted(REPUTATION_CONFIG["hero_thresholds"].keys(), reverse=True):
                if self.reputation >= threshold:
                    bonus = REPUTATION_CONFIG["hero_thresholds"][threshold]
                    if key in bonus:
                        return bonus[key]
        else:
            for threshold in sorted(REPUTATION_CONFIG["pirate_thresholds"].keys()):
                if self.reputation <= threshold:
                    bonus = REPUTATION_CONFIG["pirate_thresholds"][threshold]
                    if key in bonus:
                        return bonus[key]
        return None

    def _spawn_bounty_hunter(self):
        """Spawn a bounty hunter for low-rep players."""
        bh = BountyHunter(
            (random.randint(100, WIDTH - 100), random.randint(-60, -20)),
            self.diff_mult, self.current_wave
        )
        self.bounty_hunters.append(bh)
        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80),
            "vel": pygame.Vector2(0, -1), "text": "BOUNTY HUNTER INCOMING!",
            "life": 100, "color": (255, 200, 100), "_dmg": 15})
        self.screen_shake = 6

    # =================================================================
    #  EXPLORE OBJECTIVE TRACKING
    # =================================================================
    def _advance_explore_objective(self, key):
        """Increment explore mini-objective progress and award rewards on completion."""
        if not self._explore_objective or self._explore_obj_complete:
            return
        if self._explore_objective.get("key") != key:
            return
        self._explore_obj_progress += 1
        if self._explore_obj_progress >= self._explore_objective["target"]:
            self._explore_obj_complete = True
            _obj = self._explore_objective
            self.app.save_data["credits"] += _obj["reward_credits"]
            _rw_mats = _obj.get("reward_materials", 0)
            for _ in range(_rw_mats):
                self.celestial_drops.append(CelestialDrop(
                    self.player_pos + pygame.Vector2(random.uniform(-30, 30), random.uniform(-30, 30))))
            _rw_label = f"OBJECTIVE COMPLETE! +{_obj['reward_credits']}CR"
            if _rw_mats > 0:
                _rw_label += f" +{_rw_mats} MAT"
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 40),
                "vel": pygame.Vector2(0, -1), "text": _rw_label, "life": 120,
                "color": (100, 255, 150), "_dmg": 18})
            self.screen_flash = 6; self.flash_color = (100, 255, 150)

    # =================================================================
    #  WANDERING TRADER SHOP
    # =================================================================
    _trader_font = None

    def _start_trader_shop(self):
        """Open wandering trader discount shop overlay."""
        self._trader_shop_active = True
        self._trader_shop_cursor = 0
        _n = WANDERING_TRADER["item_count"]
        _disc = WANDERING_TRADER["discount"]
        _items = []
        _mat_names = list(CELESTIAL_MATERIALS.keys())
        _pickup_types = ["health", "ammo", "power", "shield"]
        _pool = []
        for _mn in _mat_names:
            _pool.append({"type": "material", "name": _mn, "cost": int(150 * _disc),
                "color": CELESTIAL_MATERIALS[_mn]["color"], "purchased": False,
                "label": _mn.upper(), "desc": "Celestial material"})
        for _pt in _pickup_types:
            _pt_col = Pickup.TYPES.get(_pt, {}).get("color", (200, 200, 200))
            _pool.append({"type": "pickup", "name": _pt, "cost": int(100 * _disc),
                "color": _pt_col, "purchased": False,
                "label": _pt.upper(), "desc": f"Spawns {_pt} pickup"})
        random.shuffle(_pool)
        self._trader_shop_items = _pool[:_n]

    def _buy_trader_item(self, idx):
        """Purchase an item from the wandering trader shop."""
        if idx < 0 or idx >= len(self._trader_shop_items):
            return
        _item = self._trader_shop_items[idx]
        if _item["purchased"]:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": "ALREADY PURCHASED", "life": 60, "color": (255, 150, 50)})
            return
        if self.app.save_data["credits"] < _item["cost"]:
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": "NOT ENOUGH CREDITS", "life": 60, "color": (255, 80, 80)})
            return
        self.app.save_data["credits"] -= _item["cost"]
        _item["purchased"] = True
        if _item["type"] == "material":
            inv = self.app.save_data["celestial_inventory"]
            inv[_item["name"]] = inv.get(_item["name"], 0) + 1
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": f"ACQUIRED: {_item['label']}",
                "life": 90, "color": _item["color"], "_dmg": 12})
        elif _item["type"] == "pickup":
            self.pickups.append(Pickup((int(self.player_pos.x), int(self.player_pos.y) - 40), _item["name"]))
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                "vel": pygame.Vector2(0, -1), "text": f"SPAWNED: {_item['label']}",
                "life": 90, "color": _item["color"], "_dmg": 12})

    def _start_merc_encounter(self):
        """Spawn a mercenary and show choice overlay."""
        merc = MercenaryShip((random.randint(200, WIDTH - 200), random.randint(-60, -20)), mode="neutral")
        self.merc_ships.append(merc)
        self.merc_encounter_active = True
        self._merc_cursor = 0
        self.merc_encounter_options = ["ALLY", "AMBUSH", "IGNORE"]

    def _resolve_merc_encounter(self, choice):
        """Resolve mercenary Prisoner's Dilemma."""
        self.merc_encounter_active = False
        rep = self.app.save_data.get("merc_reputation", 0)
        cfg = MERC_ENCOUNTER
        # Determine merc's hidden decision
        thresholds = cfg["rep_thresholds"]
        if rep >= thresholds["always_coop"]:
            merc_cooperates = True
        elif rep >= thresholds["mostly_coop"]:
            merc_cooperates = random.random() < 0.7
        elif rep >= thresholds["coin_flip"]:
            merc_cooperates = random.random() < 0.5
        elif rep >= thresholds["always_defect"]:
            merc_cooperates = False
        else:
            merc_cooperates = False
        if choice == "ALLY":
            if merc_cooperates:
                # Both cooperate — merc becomes ally
                for m in self.merc_ships:
                    m.mode = "ally"
                self._merc_ally_active = True
                self.app.save_data["merc_reputation"] = rep + 1
                self._change_reputation(REPUTATION_CONFIG["merc_cooperate"], "merc cooperated")
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                    "vel": pygame.Vector2(0, -1.5), "text": "ALLIANCE FORMED!",
                    "life": 90, "color": (100, 255, 200), "_dmg": 12})
            else:
                # Merc defects — steals pickups
                self._merc_stealing = True
                for m in self.merc_ships:
                    m.mode = "stealing"
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                    "vel": pygame.Vector2(0, -1.5), "text": "MERC BETRAYED YOU!",
                    "life": 90, "color": (255, 180, 50), "_dmg": 12})
        elif choice == "AMBUSH":
            # Player defects
            if rep <= thresholds["always_defect"]:
                # Merc also fights back — hostile
                for m in self.merc_ships:
                    m.mode = "hostile"
                self.app.save_data["merc_reputation"] = rep - 3
                self._change_reputation(REPUTATION_CONFIG["merc_betray"], "ambushed merc")
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                    "vel": pygame.Vector2(0, -1.5), "text": "MERC FIGHTS BACK!",
                    "life": 90, "color": (255, 80, 80), "_dmg": 12})
                if rep <= thresholds["hostile"]:
                    # Bring backup
                    m2 = MercenaryShip((random.randint(100, WIDTH - 100), random.randint(-80, -30)), mode="hostile")
                    self.merc_ships.append(m2)
            else:
                # Merc doesn't fight — instant loot
                cr = random.randint(cfg["ambush_credits_min"], cfg["ambush_credits_max"])
                self.app.save_data["credits"] += cr
                self.app.save_data["merc_reputation"] = rep - 2
                self._change_reputation(REPUTATION_CONFIG["merc_betray"], "ambushed merc")
                # Drop materials
                for _ in range(cfg["ambush_materials"]):
                    mat = random.choice(list(CELESTIAL_MATERIALS.keys()))
                    self.app.save_data["celestial_inventory"][mat] = self.app.save_data["celestial_inventory"].get(mat, 0) + 1
                # Remove merc
                for m in self.merc_ships:
                    m.destroyed = True
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2),
                    "vel": pygame.Vector2(0, -1.5), "text": f"AMBUSH! +{cr}CR",
                    "life": 90, "color": (255, 180, 50), "_dmg": 15})
        elif choice == "IGNORE":
            for m in self.merc_ships:
                m.destroyed = True
            self.merc_ships.clear()
        self._merc_next_wave = self.current_wave + random.randint(cfg["spawn_interval_min"], cfg["spawn_interval_max"])

    def _init_mission(self):
        """Setup mission-specific entities and state."""
        mt = self.mission_type; md = self.mission_data
        boss_waves = {"Sentinel": 5, "Ironclad": 10, "Wraith Queen": 15, "Hive Mind": 20, "Overlord": 25}
        if mt == "defend":
            # Spawn transport ship to protect
            self.ally_ships.append(AllyShip(pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "transport"))
        elif mt == "defend_count":
            md["pod_spawn_timer"] = 120  # first pod soon
        elif mt == "boss":
            target_boss = md["target"]
            bw = boss_waves.get(target_boss, 5)
            self.current_wave = bw; self.enemies_to_spawn = 0; self.spawned_this_wave = 0
        elif mt == "discover":
            pass  # handled by spawn rate overrides
        elif mt == "salvage":
            md["convoy_spawn_timer"] = 300  # first convoy after 5 seconds
        elif mt == "asteroids":
            pass  # handled by spawn rate overrides

    def _update_mission(self):
        """Per-frame mission entity updates and progress tracking."""
        if not self.mission_active or self.mission_failed: return
        md = self.mission_data; mt = self.mission_type
        # --- Update ally ships ---
        for ally in self.ally_ships[:]:
            if ally.destroyed:
                self.ally_ships.remove(ally)
                if mt == "defend":
                    self._fail_mission("Transport ship destroyed!")
                    return
                continue
            ally.update(self.player_pos, self._all_targets, self.ally_bullets)
            # Enemy bullets hitting ally (squared distance)
            _ax, _ay, _ar = ally.pos.x, ally.pos.y, ally.radius
            for eb in self.enemy_bullets:
                if eb.get("_dead"): continue
                _ebp = eb["pos"]; _ddx = _ax - _ebp.x; _ddy = _ay - _ebp.y
                _cr = _ar + 4
                if _ddx * _ddx + _ddy * _ddy < _cr * _cr:
                    ally.health -= eb.get("dmg", 1); ally.hit_timer = 5
                    eb["_dead"] = True
            # Enemies ramming ally (squared distance)
            for e in self.enemies:
                _ddx = e.pos.x - _ax; _ddy = e.pos.y - _ay
                _cr = e.radius + _ar
                if _ddx * _ddx + _ddy * _ddy < _cr * _cr:
                    ally.health -= 0.5; ally.hit_timer = 3
        # --- Update ally bullets ---
        for ab in self.ally_bullets[:]:
            if ab.get("_dead"): continue
            ab["pos"] += ab["dir"] * ab["spd"]; ab["life"] -= 1
            if ab["life"] <= 0 or ab["pos"].x < -20 or ab["pos"].x > WIDTH+20 or ab["pos"].y < -20 or ab["pos"].y > HEIGHT+20:
                if ab.get("aoe", 0) > 0:
                    self._ally_nuke_explode(ab["pos"].x, ab["pos"].y, ab["aoe"], ab["dmg"])
                ab["_dead"] = True; continue
            _abx, _aby = ab["pos"].x, ab["pos"].y
            for e in self.enemies:
                _ddx = e.pos.x - _abx; _ddy = e.pos.y - _aby
                if _ddx * _ddx + _ddy * _ddy < e.radius * e.radius:
                    if ab.get("aoe", 0) > 0:
                        self._ally_nuke_explode(_abx, _aby, ab["aoe"], ab["dmg"])
                    else:
                        e.health -= ab["dmg"]; e.hit_timer = 5
                    ab["_dead"] = True
                    break
        # --- Update cargo ships ---
        for cargo in self.cargo_ships[:]:
            cargo.update()
            if cargo.destroyed:
                self.cargo_ships.remove(cargo)
                self.floating_texts.append({"pos": pygame.Vector2(cargo.pos), "vel": pygame.Vector2(0, -2), "text": "CARGO LOST!", "life": 60, "color": (255, 80, 80), "_dmg": 12})
                continue
            if cargo.survived:
                self.cargo_ships.remove(cargo)
                self.app.save_data["credits"] += 500
                self.floating_texts.append({"pos": pygame.Vector2(cargo.pos.x, HEIGHT//2), "vel": pygame.Vector2(0, -2), "text": "+500 CR CARGO DELIVERED!", "life": 90, "color": (100, 255, 150), "_dmg": 15})
                continue
            # Enemy bullets hitting cargo
            for eb in self.enemy_bullets[:]:
                if eb.get("_dead"): continue
                if cargo.pos.distance_to(eb["pos"]) < cargo.radius:
                    cargo.health -= eb.get("dmg", 1) * 2; cargo.hit_timer = 5
                    eb["_dead"] = True
        # --- Spawn + update civilian pods ---
        if mt == "defend_count":
            md["pod_spawn_timer"] -= 1
            if md["pod_spawn_timer"] <= 0 and len(self.civilian_pods) < 4:
                self.civilian_pods.append(CivilianPod())
                md["pods_total"] += 1
                md["pod_spawn_timer"] = random.randint(180, 360)
        for pod in self.civilian_pods[:]:
            pod.update()
            if pod.destroyed:
                self.civilian_pods.remove(pod)
                md["pods_lost"] += 1
                self.floating_texts.append({"pos": pygame.Vector2(pod.pos), "vel": pygame.Vector2(0, -2), "text": "POD LOST!", "life": 60, "color": (255, 80, 80)})
                continue
            if pod.escaped:
                self.civilian_pods.remove(pod)
                md["pods_saved"] += 1
                self.floating_texts.append({"pos": pygame.Vector2(pod.pos), "vel": pygame.Vector2(0, -2), "text": "POD SAFE!", "life": 45, "color": (100, 255, 100)})
                continue
            # Enemy bullets hitting pods
            for eb in self.enemy_bullets[:]:
                if eb.get("_dead"): continue
                if pod.pos.distance_to(eb["pos"]) < pod.radius + 6:
                    pod.health -= eb.get("dmg", 1); pod.hit_timer = 3
                    eb["_dead"] = True
        # --- Spawn + update convoy ships ---
        if mt == "salvage":
            md["convoy_spawn_timer"] -= 1
            if md["convoy_spawn_timer"] <= 0 and len(self.convoy_ships) < 2:
                c = ConvoyShip()
                self.convoy_ships.append(c)
                md["convoy_spawn_timer"] = random.randint(400, 700)
                # Spawn escort enemies
                for _ in range(random.randint(2, 4)):
                    ex = c.pos.x + random.uniform(-80, 80)
                    self.enemies.append(Enemy((ex, c.pos.y + random.uniform(-30, 30)), self.diff_mult, self.current_wave))
        for conv in self.convoy_ships[:]:
            conv.update()
            if conv.destroyed:
                self.convoy_ships.remove(conv)
                sal = self.pick_salvage_type(conv.cargo_value)
                for _ in range(3):
                    self.scrap_drops.append({"pos": pygame.Vector2(conv.pos) + pygame.Vector2(random.uniform(-20,20), random.uniform(-20,20)),
                        "vel": pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1)), "value": sal["value"],
                        "life": 600, "color": sal["color"], "name": sal["name"], "symbol": sal["symbol"]})
                md["salvage_collected"] += 3
                self.floating_texts.append({"pos": pygame.Vector2(conv.pos), "vel": pygame.Vector2(0, -2), "text": "CONVOY RAIDED!", "life": 60, "color": (255, 220, 100)})
                continue
            if conv.is_offscreen():
                self.convoy_ships.remove(conv); continue
            # Player bullets hitting convoy
            for b in self.bullets[:]:
                if b.get("_dead"): continue
                if conv.pos.distance_to(b["pos"]) < conv.radius:
                    conv.health -= b["dmg"]; conv.hit_timer = 5
                    if b.get("pierce", 0) > 0: b["pierce"] -= 1
                    else:
                        b["_dead"] = True
                    break
        # --- Mission completion checks ---
        target = md["target"]
        if mt == "defend":
            if self.mission_waves_survived >= target:
                self._complete_mission()
        elif mt == "defend_count":
            if md["pods_saved"] >= target:
                self._complete_mission()
        elif mt == "survive":
            if self.mission_waves_survived >= target:
                self._complete_mission()
        elif mt == "salvage":
            if md["salvage_collected"] >= target:
                self._complete_mission()
        elif mt == "armor_kills":
            if md["armor_kills"] >= target:
                self._complete_mission()
        elif mt == "materials":
            if md["materials_collected"] >= target:
                self._complete_mission()
        elif mt == "asteroids":
            if md["asteroids_mined"] >= target:
                self._complete_mission()
        elif mt == "discover":
            if md["discovered"] >= target:
                self._complete_mission()
        elif mt == "low_damage":
            if self.mission_waves_survived >= target:
                self._complete_mission()
        # low_damage fail check
        if mt == "low_damage" and md["damage_taken"] > 5:
            self._fail_mission("Took too much damage!")

    def _complete_mission(self):
        """Mark mission as completed, award rewards, return to campaign."""
        if self.mission_complete_timer > 0: return  # already completing
        md = self.mission_data
        camp_name = md["campaign"]; mission_idx = md["mission_idx"]
        progress = self.app.save_data.setdefault("campaign_progress", {})
        camp_progress = progress.setdefault(camp_name, [])
        if mission_idx not in camp_progress:
            camp_progress.append(mission_idx)
        # Check full campaign completion
        camp = CAMPAIGNS.get(camp_name, {})
        if len(camp_progress) >= len(camp.get("missions", [])):
            reward_cr = camp.get("reward_credits", 0)
            self.app.save_data["credits"] += reward_cr
            unlock = camp.get("reward_unlock")
            if unlock and unlock not in self.app.save_data["unlocked_chassis"]:
                self.app.save_data["unlocked_chassis"].append(unlock)
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2 - 40), "vel": pygame.Vector2(0, -1),
                "text": f"CAMPAIGN COMPLETE! +{reward_cr} CR", "life": 120, "color": (255, 220, 100)})
        self.app.save_data.pop("active_campaign", None)
        self.app.save_data.pop("active_mission", None)
        self.app.save_game()
        self.mission_complete_timer = 180
        self.obj_splash_timer = 180; self.obj_splash_text = "MISSION COMPLETE!"; self.obj_splash_sub = md['name']
        self.obj_splash_color = (100, 255, 100)
        self.mission_active = False

    def _fail_mission(self, reason="Mission Failed"):
        """Mission failed - return to campaign."""
        if self.mission_complete_timer > 0: return
        self.app.save_data.pop("active_campaign", None)
        self.app.save_data.pop("active_mission", None)
        self.app.save_game()
        self.mission_complete_timer = 180; self.mission_failed = True
        self.obj_splash_timer = 180; self.obj_splash_text = "MISSION FAILED!"; self.obj_splash_sub = reason
        self.obj_splash_color = (255, 80, 80)
        self.mission_active = False

    def syn_float(self, text, pos, color, cd_key, cooldown=45):
        """Show floating text for synergy proc with cooldown to prevent spam."""
        now = pygame.time.get_ticks()
        if now - self.syn_text_cd.get(cd_key, 0) < cooldown * 16:  # ~cooldown frames at 60fps
            return
        self.syn_text_cd[cd_key] = now
        self.floating_texts.append({"pos": pygame.Vector2(pos), "vel": pygame.Vector2(0, -1.5), "text": text, "life": 30, "color": color})

    def pick_salvage_type(self, base_value=5):
        """Pick a salvage type based on wave and rarity weights."""
        available = [(name, data) for name, data in SALVAGE_TYPES.items() if data["min_wave"] <= self.current_wave]
        if not available:
            return {"name": "Scrap Metal", "value": 5, "color": SCRAP_COLOR, "symbol": "S"}
        weights = [d["rarity"] for _, d in available]
        chosen_name, chosen_data = random.choices(available, weights=weights, k=1)[0]
        # Scale value by scrapper perk + research salvage_value perk
        val = chosen_data["value"]
        scrapper_lvl = self.app.save_data["perm_levels"].get("scrapper", 0)
        val = int(val * (1.0 + scrapper_lvl * 0.20 + self.perks.salvage_value + self.perks.all_resource_bonus))
        return {"name": chosen_name, "value": val, "color": chosen_data["color"], "symbol": chosen_data["symbol"]}

    def _record_run_history(self):
        """Record personal bests and cumulative stats at end of a run."""
        sd = self.app.save_data
        rh = sd.get("run_history", {})
        cs = self.cumulative_stats; ws = self.objective_stats
        total_kills = cs.get("kills", 0) + ws.get("kills", 0)
        max_combo = max(cs.get("max_combo", 0), ws.get("max_combo", 0))
        rh["best_wave"] = max(rh.get("best_wave", 0), self.current_wave)
        rh["best_score"] = max(rh.get("best_score", 0), self.score)
        # Track per-chassis best wave for super hull achievements
        _cn = sd.get("current_chassis", "Standard")
        _ck = f"chassis_best_wave_{_cn}"
        sd[_ck] = max(sd.get(_ck, 0), self.current_wave)
        rh["best_combo"] = max(rh.get("best_combo", 0), max_combo)
        rh["total_runs"] = rh.get("total_runs", 0) + 1
        rh["total_kills"] = rh.get("total_kills", 0) + total_kills
        rh["total_deaths"] = rh.get("total_deaths", 0) + (1 if self.current_health <= 0 else 0)
        sd["run_history"] = rh
        # Update run_stats for discovery system
        _rstats = sd.setdefault("run_stats", {})
        _rstats["elite_kills"] = _rstats.get("elite_kills", 0) + getattr(self, "_run_elite_kills", 0)
        _rstats["pirate_kills"] = _rstats.get("pirate_kills", 0) + getattr(self, "_run_pirate_kills", 0)
        _rstats["total_pickups"] = _rstats.get("total_pickups", 0) + getattr(self, "_run_pickups", 0)
        _rstats["total_scraps"] = _rstats.get("total_scraps", 0) + getattr(self, "_run_scraps", 0)
        if getattr(self, "_run_ammo_empty", False):
            _rstats["ammo_empty_count"] = _rstats.get("ammo_empty_count", 0) + 1
        if getattr(self, "_run_low_hp_waves", 0) > 0:
            _rstats["survive_low_hp"] = _rstats.get("survive_low_hp", 0) + self._run_low_hp_waves
        # Reset purchased supplies for next run
        sd["purchased_supplies"] = {}
        # Check discoveries
        _disc = sd.setdefault("discovered_shop_items", [])
        _bwave = rh.get("best_wave", 0)
        _bdef = sd.get("bosses_defeated", [])
        _new_disc = []
        for _sk in list(SHOP_SUPPLIES.keys()) + list(SHOP_EQUIPMENT.keys()) + list(SHOP_ALIEN_TECH.keys()) + list(SHOP_MERCS.keys()):
            if _sk in _disc:
                continue
            _item = SHOP_SUPPLIES.get(_sk) or SHOP_EQUIPMENT.get(_sk) or SHOP_ALIEN_TECH.get(_sk) or SHOP_MERCS.get(_sk)
            _cond_key = _item.get("discover")
            if not _cond_key:
                _disc.append(_sk); continue
            _cond = DISCOVERY_CONDITIONS.get(_cond_key)
            if not _cond:
                continue
            _met = False
            if _cond["type"] == "wave_reached":
                _met = _bwave >= _cond["value"]
            elif _cond["type"] == "boss_defeated":
                _met = _cond["value"] in _bdef
            elif _cond["type"] == "stat_reached":
                _met = _rstats.get(_cond["stat"], 0) >= _cond["value"]
            if _met:
                _disc.append(_sk)
                _new_disc.append(_item["name"])
        self._new_discoveries = _new_disc

    def _save_ai_data(self):
        """Persist AI learned data and director state to save file."""
        if self._ai_disabled:
            return  # Don't overwrite learned data when AI is toggled off
        _ai_export = {
            "ai_system": self.ai_system.export_learned_data(),
            "director": self.ai_director.export_data(),
        }
        self.app.save_data[AI_SAVE_KEY] = _ai_export

    def generate_objective(self):
        available = [c for c in OBJ_CONDITIONS if c.get("min_wave", 0) <= self.current_wave]
        if not available: available = OBJ_CONDITIONS[:5]
        cond = random.choice(available)
        label = cond["label"]; params = {}
        if "param" in cond and "values" in cond:
            val = random.choice(cond["values"]); label = label.replace(f"{{{cond['param']}}}", str(val)); params[cond["param"]] = val
        if "param2" in cond and "values2" in cond:
            val2 = random.choice(cond["values2"]); label = label.replace(f"{{{cond['param2']}}}", str(val2)); params[cond["param2"]] = val2
        mod = random.choice(OBJ_MODIFIERS); mod_label = mod["label"]
        if "param" in mod and "values" in mod:
            mval = random.choice(mod["values"]); mod_label = mod_label.replace(f"{{{mod['param']}}}", str(mval)); params[f"mod_{mod['param']}"] = mval
        wave_mult = 1 + self.current_wave * 0.1
        time_limit = params.get("time", params.get("mod_time", 0))
        if cond["type"] != "timed" and mod["id"] == "timed": time_limit = params.get("mod_time", 20)
        elif cond["type"] == "timed" and "time" in params: time_limit = params["time"]
        return {"id": cond["id"], "label": label + mod_label, "type": cond["type"], "params": params,
                "mod_id": mod["id"], "bonus_cr": int(OBJ_BASE_CR * wave_mult), "bonus_scrap": int(OBJ_BASE_SCRAP * wave_mult), "time_limit": time_limit}

    def check_objective(self):
        obj = self.wave_objective
        if not obj or self.objective_failed: return False
        oid = obj["id"]; p = obj.get("params", {}); s = self.objective_stats
        if obj["mod_id"] == "no_damage" and s["damage_taken"] > 0: return False
        if obj["mod_id"] == "timed":
            elapsed = (pygame.time.get_ticks() - s["wave_start_time"]) / 1000.0
            if elapsed > p.get("mod_time", 20): return False
        if oid == "no_damage": return s["damage_taken"] == 0
        elif oid == "speed_clear":
            return (pygame.time.get_ticks() - s["wave_start_time"]) / 1000.0 <= p.get("time", 25)
        elif oid == "combo": return s["max_combo"] >= p.get("count", 5)
        elif oid == "full_hp": return self.current_health >= self.max_health
        elif oid == "kill_elite": return s.get("elite_killed", False)
        elif oid == "timed_kills": return s.get("timed_kills", 0) >= p.get("count", 10)
        elif oid == "no_miss":
            fired = s.get("shots_fired", 0); hit = s.get("shots_hit", 0)
            return fired >= 5 and (hit / max(1, fired)) * 100 >= p.get("pct", 80)
        elif oid == "kill_count": return s.get("kills", 0) >= p.get("count", 15)
        elif oid == "no_ult": return not s.get("ult_used", False)
        elif oid == "melee_kills": return s.get("melee_kills", 0) >= p.get("count", 3)
        elif oid == "collect_scraps": return s.get("scraps_collected", 0) >= p.get("count", 100)
        elif oid == "collect_mats": return s.get("mats_collected", 0) >= p.get("count", 3)
        elif oid == "survive_time": return True
        elif oid == "headshot": return s.get("crits", 0) >= p.get("count", 5)
        elif oid == "no_pickup": return s.get("pickups_collected", 0) == 0
        elif oid == "kill_type": return s.get(f"killed_{p.get('armor','SHIELDED')}", 0) >= p.get("count", 3)
        elif oid == "perfect_combo": return not s.get("combo_broken", False) and s.get("kills", 0) >= 5
        elif oid == "low_ammo": return sum(self.ammo.values()) < p.get("count", 30)
        elif oid == "dash_kills": return s.get("dash_kills", 0) >= p.get("count", 3)
        elif oid == "multi_weapon": return len(set(s.get("slots_used", [0]))) >= 3
        return False

    def _activate_ultimate(self):
        """Fire the chassis ultimate ability."""
        _ult_dur = int(300 * (1.0 + self.r_bonus.get("ult_duration", 0)))
        self.ult_meter = 0; self.ult_active_timer = _ult_dur; self.objective_stats["ult_used"] = True
        ult_name = CHASSIS[self.app.save_data["current_chassis"]]["ult"]
        self._active_ult_name = ult_name
        _ult_col = ULT_COLORS.get(ult_name, ULT_COLOR)
        if ult_name == "Chronos Sphere":
            # Freeze all enemies and bosses for the duration
            for e in self.enemies[:]: e.stun_timer = max(getattr(e, 'stun_timer', 0), _ult_dur)
            for b in self.bosses[:]: b.stun_timer = max(getattr(b, 'stun_timer', 0), _ult_dur)
            self.screen_flash = 8; self.flash_color = _ult_col
        elif ult_name == "Death Blossom":
            for angle in range(0, 360, 10):
                dd = pygame.Vector2(math.cos(math.radians(angle)), math.sin(math.radians(angle)))
                self.bullets.append({"pos": pygame.Vector2(self.player_pos), "dir": dd, "dmg": 3, "spd": 10, "dmg_type": "KINETIC", "color": ELEMENTAL_COLOR, "pierce": 99})
        elif ult_name == "Aegis Core":
            self.i_frames = 600
            self.screen_flash = 6; self.flash_color = _ult_col
        elif ult_name == "Blood Nova":
            for e in self.enemies[:]: e.health -= 5; e.hit_timer = 8; self.current_health = min(self.max_health, self.current_health + 1)
            for b in self.bosses[:]: b.health -= 10; b.hit_timer = 8
            self.screen_flash = 8; self.flash_color = _ult_col
            self.create_explosion(self.player_pos.x, self.player_pos.y, 30, _ult_col)
        elif ult_name == "Rage Mode":
            self.power_boost_timer = max(self.power_boost_timer, 480); self.i_frames = max(self.i_frames, 60)
            self.screen_flash = 6; self.flash_color = _ult_col
        elif ult_name == "Fortress":
            self.shield_timer = max(self.shield_timer, 600); self.hardlight_active = True
            self.screen_flash = 6; self.flash_color = _ult_col
        elif ult_name == "Phase Shift":
            self.i_frames = 300
            if self.perk_phase_walk: self.cloak_timer = 180
        elif ult_name == "Swarm Strike":
            for angle in range(0, 360, 45):
                dd = pygame.Vector2(math.cos(math.radians(angle)), math.sin(math.radians(angle)))
                self.bullets.append({"pos": pygame.Vector2(self.player_pos), "dir": dd, "dmg": 2, "spd": 8, "dmg_type": "ENERGY", "color": (255,220,100), "bounces": 0, "pierce": 5, "aoe": 0, "homing": True, "life": 120})
        elif ult_name == "Orbital Cannon":
            _oc_e, _oc_b = (30, 60) if self.perk_siege_engine else (15, 30)
            for e in self.enemies[:]: e.health -= _oc_e; e.hit_timer = 10; self.create_explosion(e.pos.x, e.pos.y, 10, (200,200,220))
            for b in self.bosses[:]: b.health -= _oc_b; b.hit_timer = 10; self.create_explosion(b.pos.x, b.pos.y, 20, (200,200,220))
            self.screen_flash = 12; self.flash_color = (220, 220, 255)
        elif ult_name == "Void Rift":
            # Pull enemies toward player then damage
            for e in self.enemies[:]:
                _pull = self.player_pos - e.pos
                if _pull.length() > 0 and _pull.length() < 400:
                    e.pos += _pull.normalize() * min(40, _pull.length() * 0.3)
                    e.health -= 8; e.hit_timer = 8
            for b in self.bosses[:]:
                b.health -= 15; b.hit_timer = 8
            self.create_explosion(self.player_pos.x, self.player_pos.y, 40, _ult_col)
            self.screen_flash = 10; self.flash_color = _ult_col
        elif ult_name == "Doomsday Pulse":
            # Massive damage to all enemies + fire explosion at each
            for e in self.enemies[:]: e.health -= 12; e.hit_timer = 10; self.create_explosion(e.pos.x, e.pos.y, 8, _ult_col)
            for b in self.bosses[:]: b.health -= 25; b.hit_timer = 10; self.create_explosion(b.pos.x, b.pos.y, 15, _ult_col)
            self.create_explosion(self.player_pos.x, self.player_pos.y, 50, _ult_col)
            self.screen_flash = 15; self.flash_color = _ult_col
        elif ult_name == "Plunder Storm":
            # Rain bullets across screen + bonus credits
            for _ in range(24):
                _rx = random.uniform(40, WIDTH - 40); _ry = random.uniform(-20, 40)
                _rd = pygame.Vector2(random.uniform(-0.3, 0.3), 1).normalize()
                self.bullets.append({"pos": pygame.Vector2(_rx, _ry), "dir": _rd, "dmg": 4, "spd": 7, "dmg_type": "EXPLOSIVE", "color": _ult_col, "bounces": 0, "pierce": 2, "aoe": 30, "homing": False, "life": 90, "w_id": -1})
            _plunder_cr = 50 + self.current_wave * 10
            self.app.save_data["credits"] += _plunder_cr
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 40), "vel": pygame.Vector2(0, -1.5), "text": f"+{_plunder_cr} PLUNDER", "life": 60, "color": (255, 220, 80)})
            self.screen_flash = 8; self.flash_color = _ult_col
        elif ult_name == "Divine Shield":
            self.i_frames = 360; self.shield_timer = max(self.shield_timer, 360)
            self.screen_flash = 6; self.flash_color = _ult_col
        elif ult_name == "Venom Burst":
            # Poison explosion damages all enemies, applies poison
            for e in self.enemies[:]:
                e.health -= 6; e.hit_timer = 8
                e.poison_stacks = getattr(e, 'poison_stacks', 0) + 5
                self.create_explosion(e.pos.x, e.pos.y, 5, _ult_col)
            for b in self.bosses[:]:
                b.health -= 12; b.hit_timer = 8
                b.poison_stacks = getattr(b, 'poison_stacks', 0) + 5
            self.create_explosion(self.player_pos.x, self.player_pos.y, 25, _ult_col)
            self.screen_flash = 8; self.flash_color = _ult_col
        elif ult_name == "Meteor Strike":
            # Drop meteors at random positions across the screen
            for _ in range(12):
                _mx = random.uniform(60, WIDTH - 60); _my = random.uniform(60, HEIGHT - 60)
                self.create_explosion(_mx, _my, 15, _ult_col)
                for e in self.enemies[:]:
                    if e.pos.distance_to(pygame.Vector2(_mx, _my)) < 80:
                        e.health -= 10; e.hit_timer = 8
                for b in self.bosses[:]:
                    if b.pos.distance_to(pygame.Vector2(_mx, _my)) < 80:
                        b.health -= 20; b.hit_timer = 8
            self.screen_flash = 12; self.flash_color = _ult_col
            self.screen_shake = 30
        elif ult_name == "Mirror Image":
            # Spawn decoy bullets that orbit and explode
            for angle in range(0, 360, 120):
                dd = pygame.Vector2(math.cos(math.radians(angle)), math.sin(math.radians(angle)))
                self.bullets.append({"pos": pygame.Vector2(self.player_pos) + dd * 50, "dir": dd, "dmg": 5, "spd": 3, "dmg_type": "ENERGY", "color": _ult_col, "bounces": 0, "pierce": 10, "aoe": 40, "homing": True, "life": 180, "w_id": -1})
            self.screen_flash = 6; self.flash_color = _ult_col
        elif ult_name == "Unstoppable":
            self.i_frames = max(self.i_frames, _ult_dur)
            self.screen_flash = 8; self.flash_color = _ult_col
        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": f"{ult_name.upper()}!", "life": 60, "color": _ult_col, "_dmg": 20})
        self.screen_shake = max(self.screen_shake, 20)

    # ------------------------------------------------------------------
    #  SUPER HULL SUPERPOWER SYSTEM
    # ------------------------------------------------------------------
    def _activate_superpower(self):
        """Activate the chassis-specific superpower (Q key)."""
        if not self._is_super_hull or self._sp_cooldown > 0 or self._sp_active_timer > 0:
            return
        _sh = self._super_hull_data
        _chassis = self.app.save_data["current_chassis"]
        self._sp_active_timer = self._sp_max_duration
        self._sp_cooldown = self._sp_max_cooldown
        _sp_col = _sh.get("color", (255, 210, 80))
        self.screen_flash = 8; self.flash_color = _sp_col
        self.screen_shake = max(self.screen_shake, 15)

        if _chassis == "Titan":
            # Gravity Well Generator: deploy at player position
            self._sp_gravity_well_pos = pygame.Vector2(self.player_pos)
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2),
                "text": "GRAVITY WELL!", "life": 80, "color": _sp_col, "_dmg": 15})
        elif _chassis == "Juggernaut":
            # Kinetic Overdrive: speed doubles, leave shockwave trail
            self._sp_trail_timer = 0
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2),
                "text": "KINETIC OVERDRIVE!", "life": 80, "color": _sp_col, "_dmg": 15})
        elif _chassis == "Drone Commander":
            # Drone Singularity: explode all drones, enter regen phase
            _drone_count = len(getattr(self, 'drone_positions', []))
            for _dp in getattr(self, 'drone_positions', []):
                self.create_explosion(_dp[0], _dp[1], 12, _sp_col, _sh.get("sp_drone_radius", 80))
                # Direct damage to nearby enemies
                for e in self.enemies[:]:
                    if e.pos.distance_to(pygame.Vector2(_dp[0], _dp[1])) < _sh.get("sp_drone_radius", 80):
                        e.health -= _sh.get("sp_drone_dmg", 15); e.hit_timer = 8
                for b in self.bosses[:]:
                    if b.pos.distance_to(pygame.Vector2(_dp[0], _dp[1])) < _sh.get("sp_drone_radius", 80):
                        b.health -= _sh.get("sp_drone_dmg", 15); b.hit_timer = 8
            self.drone_positions = []
            self._sp_drone_regen = True
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2),
                "text": f"DRONE SINGULARITY! x{_drone_count}", "life": 80, "color": _sp_col, "_dmg": 15})
        elif _chassis == "Harbinger":
            # Solar Flare Nova: ignite all enemies on screen
            self._sp_ignited_enemies = set()
            for e in self.enemies[:]:
                e._sp_ignited = True; e._sp_ignite_timer = self._sp_max_duration
                _already_burning = getattr(e, '_burn_aura_active', False)
                if _already_burning:
                    e._sp_ignite_dps = _sh.get("sp_damage_double", 4)
                else:
                    e._sp_ignite_dps = _sh.get("sp_damage", 2)
                self._sp_ignited_enemies.add(id(e))
            for b in self.bosses[:]:
                b._sp_ignited = True; b._sp_ignite_timer = self._sp_max_duration
                b._sp_ignite_dps = _sh.get("sp_damage", 2)
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2),
                "text": "SOLAR FLARE NOVA!", "life": 80, "color": _sp_col, "_dmg": 15})
        elif _chassis == "Wraith":
            # Dimensional Rift: spawn shadow clone at mirrored position
            _mirror_x = WIDTH - self.player_pos.x
            _mirror_y = HEIGHT - self.player_pos.y
            self._sp_clone_pos = pygame.Vector2(_mirror_x, _mirror_y)
            # Get second weapon from loadout
            if len(self.gameplay_loadout) > 2:
                self._sp_clone_weapon = self.gameplay_loadout[2]
            elif len(self.gameplay_loadout) > 1:
                self._sp_clone_weapon = self.gameplay_loadout[1]
            else:
                self._sp_clone_weapon = self.gameplay_loadout[0]
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2),
                "text": "DIMENSIONAL RIFT!", "life": 80, "color": _sp_col, "_dmg": 15})

    def _update_superpower(self):
        """Per-frame superpower logic. Called from _update_impl."""
        if not self._is_super_hull:
            return
        # Decrement cooldown
        if self._sp_cooldown > 0:
            self._sp_cooldown -= 1
        # Active superpower logic
        if self._sp_active_timer <= 0:
            # Clean up when superpower ends
            if self._sp_gravity_well_pos is not None:
                self._sp_gravity_well_pos = None
            if self._sp_drone_regen:
                self._sp_drone_regen = False
            if self._sp_clone_pos is not None:
                self._sp_clone_pos = None
            return
        self._sp_active_timer -= 1
        _chassis = self.app.save_data["current_chassis"]
        _sh = self._super_hull_data

        if _chassis == "Titan" and self._sp_gravity_well_pos is not None:
            # Pull enemies and pickups toward the gravity well
            _well = self._sp_gravity_well_pos
            _pull_r = _sh.get("sp_radius", 120)
            _dmg = _sh.get("sp_damage", 1)
            for e in self.enemies[:]:
                _dist = e.pos.distance_to(_well)
                if _dist < _pull_r and _dist > 5:
                    _pull_dir = (_well - e.pos).normalize()
                    e.pos += _pull_dir * min(3.0, _pull_r / max(10, _dist))
                    # DPS: deal damage every 60 frames
                    if self._sp_active_timer % 60 == 0:
                        e.health -= _dmg; e.hit_timer = 4
            for b in self.bosses[:]:
                _dist = b.pos.distance_to(_well)
                if _dist < _pull_r * 1.5 and _dist > 10:
                    _pull_dir = (_well - b.pos).normalize()
                    b.pos += _pull_dir * min(1.0, _pull_r / max(20, _dist) * 0.3)
                    if self._sp_active_timer % 60 == 0:
                        b.health -= _dmg; b.hit_timer = 4
            # Visual: particles spiraling in
            if self._sp_active_timer % 4 == 0:
                _ang = random.uniform(0, 6.28)
                _pr = random.uniform(_pull_r * 0.5, _pull_r)
                _pp = _well + pygame.Vector2(math.cos(_ang) * _pr, math.sin(_ang) * _pr)
                self.particles.append([pygame.Vector2(_pp), (_well - _pp).normalize() * 2, 20, _sh.get("color", (180, 200, 255))])

        elif _chassis == "Juggernaut":
            # Speed boost + shockwave trail
            # Speed boost is handled via velocity multiplier check in movement
            _trail_int = _sh.get("sp_trail_interval", 6)
            self._sp_trail_timer += 1
            if self._sp_trail_timer >= _trail_int:
                self._sp_trail_timer = 0
                _sw_r = _sh.get("sp_radius", 60)
                _sw_dmg = _sh.get("sp_damage", 3)
                # Damage enemies in shockwave radius
                for e in self.enemies[:]:
                    if e.pos.distance_to(self.player_pos) < _sw_r:
                        e.health -= _sw_dmg; e.hit_timer = 4
                for b in self.bosses[:]:
                    if b.pos.distance_to(self.player_pos) < _sw_r:
                        b.health -= _sw_dmg; b.hit_timer = 4
                # Visual: expanding ring particles
                for _ in range(6):
                    _ang = random.uniform(0, 6.28)
                    _pv = pygame.Vector2(math.cos(_ang), math.sin(_ang)) * random.uniform(2, 4)
                    self.particles.append([pygame.Vector2(self.player_pos), _pv, 15, _sh.get("color", (255, 140, 60))])

        elif _chassis == "Drone Commander" and self._sp_drone_regen:
            # During regen phase: no drones but +50% fire rate (handled in fire_weapon via check)
            pass

        elif _chassis == "Harbinger":
            # Ignited enemies take DPS
            if self._sp_active_timer % 60 == 0:
                for e in self.enemies[:]:
                    if getattr(e, '_sp_ignited', False) and getattr(e, '_sp_ignite_timer', 0) > 0:
                        e.health -= getattr(e, '_sp_ignite_dps', 2); e.hit_timer = 4
                        # Fire spread to nearby enemies
                        for e2 in self.enemies[:]:
                            if e2 is not e and not getattr(e2, '_sp_ignited', False):
                                if e.pos.distance_to(e2.pos) < _sh.get("sp_spread_radius", 50):
                                    e2._sp_ignited = True; e2._sp_ignite_timer = self._sp_active_timer
                                    e2._sp_ignite_dps = _sh.get("sp_damage", 2)
                for b in self.bosses[:]:
                    if getattr(b, '_sp_ignited', False) and getattr(b, '_sp_ignite_timer', 0) > 0:
                        b.health -= getattr(b, '_sp_ignite_dps', 2); b.hit_timer = 4
            # Decrement ignite timers
            for e in self.enemies[:]:
                if getattr(e, '_sp_ignite_timer', 0) > 0:
                    e._sp_ignite_timer -= 1
            for b in self.bosses[:]:
                if getattr(b, '_sp_ignite_timer', 0) > 0:
                    b._sp_ignite_timer -= 1

        elif _chassis == "Wraith" and self._sp_clone_pos is not None:
            # Mirror clone movement (inverted from player)
            _center = pygame.Vector2(WIDTH / 2, HEIGHT / 2)
            self._sp_clone_pos = _center * 2 - self.player_pos
            self._sp_clone_pos.x = max(20, min(WIDTH - 20, self._sp_clone_pos.x))
            self._sp_clone_pos.y = max(20, min(HEIGHT - 20, self._sp_clone_pos.y))
            # Fire clone weapon every 10 frames
            if self._sp_active_timer % 10 == 0 and self._sp_clone_weapon in WEAPONS:
                _w = WEAPONS[self._sp_clone_weapon]
                # Find nearest enemy to clone
                _nearest = None; _ndist = 9999
                for e in self.enemies:
                    _d = e.pos.distance_to(self._sp_clone_pos)
                    if _d < _ndist: _ndist = _d; _nearest = e
                for b in self.bosses:
                    _d = b.pos.distance_to(self._sp_clone_pos)
                    if _d < _ndist: _ndist = _d; _nearest = b
                if _nearest and _ndist < 500:
                    _aim = (_nearest.pos - self._sp_clone_pos)
                    if _aim.length() > 0:
                        _aim = _aim.normalize()
                    else:
                        _aim = pygame.Vector2(0, -1)
                    _dmg = _w.get("damage", 1) * self.diff_mult
                    self.bullets.append({
                        "pos": pygame.Vector2(self._sp_clone_pos), "dir": _aim,
                        "dmg": _dmg, "spd": _w.get("speed", 8),
                        "dmg_type": _w.get("type", "KINETIC"),
                        "color": _sh.get("color", (160, 80, 255)),
                        "pierce": 0, "aoe": 0, "bounces": 0,
                        "homing": False, "life": 60, "w_id": self._sp_clone_weapon,
                    })

    def create_explosion(self, x, y, amount=15, color=PARTICLE_COLOR, radius=0):
        for _ in range(amount):
            self.particles.append([pygame.Vector2(x, y), pygame.Vector2(random.uniform(-5, 5), random.uniform(-5, 5)), random.randint(20, 40), color])
        if radius > 0:
            for e in self.enemies[:]:
                if e.pos.distance_to(pygame.Vector2(x,y)) < radius:
                    dmg_mult = self._get_resistance(e, "EXPLOSIVE")
                    if dmg_mult > 0:
                        e.health -= (3 * dmg_mult); e.hit_timer = 5
                        txt = f"{FLOAT_RESIST_TEXT} {3*dmg_mult:.0f}" if dmg_mult < 0.5 else f"{3*dmg_mult:.0f} AoE"
                        tc = FLOAT_RESIST_COLOR if dmg_mult < 0.5 else EXPLOSIVE_COLOR
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": txt, "life": 45, "color": tc})
                    else:
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": FLOAT_IMMUNE_TEXT, "life": 40, "color": FLOAT_IMMUNE_COLOR})
            # Explosion push: shove enemies and asteroids away from blast
            _center = pygame.Vector2(x, y)
            for e in self.enemies:
                _ed = e.pos.distance_to(_center)
                if 0 < _ed < radius:
                    _e_mass = BOSS_MASS if isinstance(e, Boss) else ENEMY_MASS_BASE * (2.0 if e.is_elite else 1.0)
                    _push = (e.pos - _center).normalize() * EXPLOSION_PUSH_FORCE * (1.0 - _ed / radius) / _e_mass
                    e.vel += _push
            for ast in self.asteroids:
                _ad = ast.pos.distance_to(_center)
                if 0 < _ad < radius * 1.5:
                    _push_mag = min(1.5, EXPLOSION_PUSH_FORCE * (1.0 - _ad / (radius * 1.5)) / ast.mass)
                    ast.vel += (ast.pos - _center).normalize() * _push_mag

    def _txt(self, font, text, color):
        """Cached font.render() — avoids creating new Surface when text+font+color unchanged."""
        _key = (id(font), text, color)
        _cached = self._txt_cache.get(_key)
        if _cached is not None:
            return _cached
        # Evict oldest entries if cache too large
        if len(self._txt_cache) > 512:
            _keys = list(self._txt_cache.keys())
            for _dk in _keys[:256]:
                del self._txt_cache[_dk]
        _surf = font.render(text, True, color)
        self._txt_cache[_key] = _surf
        return _surf

    def _ally_nuke_explode(self, x, y, radius, dmg):
        """Merc bomber nuke explosion — AoE damage, big visual, screen shake."""
        _center = pygame.Vector2(x, y)
        # AoE damage to all enemies + bosses in radius
        for _e in self.enemies:
            _ed = _e.pos.distance_to(_center)
            if _ed < radius:
                _falloff = 1.0 - (_ed / radius) * 0.5  # 100% at center, 50% at edge
                _final_dmg = dmg * _falloff
                _e.health -= _final_dmg; _e.hit_timer = 8
                self.floating_texts.append({"pos": pygame.Vector2(_e.pos),
                    "vel": pygame.Vector2(random.uniform(-1, 1), -2),
                    "text": f"{_final_dmg:.0f}", "life": 50, "color": (255, 140, 40), "_dmg": _final_dmg})
        for _b in self.bosses:
            _bd = _b.pos.distance_to(_center)
            if _bd < radius:
                _falloff = 1.0 - (_bd / radius) * 0.5
                _final_dmg = dmg * _falloff
                _b.health -= _final_dmg; _b.hit_timer = 8
                self.floating_texts.append({"pos": pygame.Vector2(_b.pos),
                    "vel": pygame.Vector2(random.uniform(-1, 1), -2),
                    "text": f"{_final_dmg:.0f}", "life": 50, "color": (255, 140, 40), "_dmg": _final_dmg})
        # Explosion push on enemies + asteroids
        for _e in self.enemies:
            _ed = _e.pos.distance_to(_center)
            if 0 < _ed < radius:
                _e_mass = BOSS_MASS if isinstance(_e, Boss) else ENEMY_MASS_BASE * (2.0 if _e.is_elite else 1.0)
                _push = (_e.pos - _center).normalize() * EXPLOSION_PUSH_FORCE * (1.0 - _ed / radius) / _e_mass
                _e.vel += _push
        for _ast in self.asteroids:
            _ad = _ast.pos.distance_to(_center)
            if 0 < _ad < radius * 1.5:
                _push_mag = min(1.5, EXPLOSION_PUSH_FORCE * (1.0 - _ad / (radius * 1.5)) / _ast.mass)
                _ast.vel += (_ast.pos - _center).normalize() * _push_mag
        # Nuclear explosion visuals — big particles, screen shake, flash
        _nuke_colors = [(255, 200, 60), (255, 140, 30), (255, 80, 20), (255, 255, 180)]
        for _ in range(30):
            _spd = random.uniform(2, 8)
            _ang = random.uniform(0, 360)
            _pv = pygame.Vector2(math.cos(math.radians(_ang)) * _spd, math.sin(math.radians(_ang)) * _spd)
            self.particles.append([pygame.Vector2(x, y), _pv, random.randint(25, 55), random.choice(_nuke_colors)])
        # Expanding shockwave ring (stored as particle with special handling)
        self.screen_shake = max(self.screen_shake, 12)
        self.screen_flash = 6
        self.flash_color = (255, 160, 50)
        # Add visual explosion ring effect to floating texts
        self.floating_texts.append({"pos": pygame.Vector2(x, y), "vel": pygame.Vector2(0, 0),
            "text": "", "life": 20, "color": (255, 180, 60), "_nuke_ring": radius, "_dmg": 0})

    def damage_player(self):
        if self.hardlight_active:
            self.hardlight_active = False; self.i_frames = 60
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "HARDLIGHT BLOCKED", "life": 45, "color": SHIELD_COLOR, "_dmg": 8}); return
        if self.shield_timer > 0:
            self.shield_timer = max(0, self.shield_timer - 60); self.i_frames = max(self.i_frames, 20)
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "SHIELD ABSORBED", "life": 45, "color": SHIELD_COLOR, "_dmg": 8}); return
        # Research: damage reduction chance to negate hit
        _dr = self.r_bonus.get("damage_reduction", 0) + self._equip_dmg_reduction
        if _dr > 0 and random.random() < _dr:
            _absorb_src = "PLATING ABSORBED" if self._equip_dmg_reduction > 0 else "RESEARCH ABSORBED"
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": _absorb_src, "life": 60, "color": (206, 147, 216), "_dmg": 8})
            self.i_frames = 20; return
        # Field Requisition: emergency shield charges
        if self._field_shield_charges > 0:
            self._field_shield_charges -= 1
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2),
                "text": f"FIELD SHIELD ({self._field_shield_charges} left)", "life": 45, "color": (100, 200, 255), "_dmg": 8})
            self.i_frames = 30; return
        self.current_health -= 1; self.i_frames = 50; self.dynamic_tension = max(0.8, self.dynamic_tension - 0.1)
        if not self._ai_disabled:
            self.ai_director.report_player_hit(1)
        # Berserker: reset kill stacks on taking damage
        if "berserker" in self._run_mods and self._run_mod_berserker_stacks > 0:
            self._run_mod_berserker_stacks = 0
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30), "vel": pygame.Vector2(0, -2), "text": "BERSERKER RESET!", "life": 45, "color": (255, 100, 50), "_dmg": 10})
        self.screen_shake = 0 if self._equip_stun_immune else 15
        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "-1 HULL", "life": 45, "color": ENEMY_COLOR, "_dmg": 10})
        self.objective_stats["damage_taken"] += 1
        if self.mission_active and self.mission_type == "low_damage":
            self.mission_data["damage_taken"] += 1
        # Reactive Armor: reflect 25% damage back to nearby attacker
        if "Reactive Armor" in self.equipped_devices:
            _reflect_dmg = 3 * (1.5 if self.perk_reinforced else 1.0)
            for re in self.enemies[:]:
                if re.pos.distance_to(self.player_pos) < 80: re.health -= _reflect_dmg; re.hit_timer = 5; break
            for rb in self.bosses[:]:
                if rb.pos.distance_to(self.player_pos) < 100: rb.health -= _reflect_dmg; rb.hit_timer = 5; break
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + 20, self.player_pos.y), "vel": pygame.Vector2(0, -2), "text": "REFLECT!", "life": 30, "color": (255,150,50)})
        # Cryo Barrier: freeze nearby enemies when hit
        if "Cryo Barrier" in self.equipped_devices:
            _freeze_r = 120 * (1.5 if self.perk_reinforced else 1.0)
            for ce in self.enemies:
                if ce.pos.distance_to(self.player_pos) < _freeze_r: ce.stun_timer = max(ce.stun_timer, 120)
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x - 20, self.player_pos.y), "vel": pygame.Vector2(0, -2), "text": "CRYO FREEZE!", "life": 30, "color": (100,220,255)})
        # Zara copilot: Time Fracture — slow all enemies within 200px for 3 seconds on damage
        _has_zara = self.copilot.name == "Zara" or (self.copilot2 and self.copilot2.name == "Zara")
        if _has_zara:
            _zara_r = 200
            _zara_dur = 180  # 3 seconds at 60 FPS
            _zara_hit = 0
            for _ze in self.enemies:
                if _ze.pos.distance_to(self.player_pos) < _zara_r:
                    _ze.slow_timer = max(_ze.slow_timer, _zara_dur); _zara_hit += 1
            for _zb in self.bosses:
                if _zb.pos.distance_to(self.player_pos) < _zara_r:
                    _zb.slow_timer = max(_zb.slow_timer, _zara_dur); _zara_hit += 1
            if _zara_hit > 0:
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + 20, self.player_pos.y - 20), "vel": pygame.Vector2(0, -2), "text": "TIME FRACTURE!", "life": 45, "color": (160, 100, 255)})
                self.screen_flash = 4; self.flash_color = (160, 100, 255)
        if self.wave_objective and self.wave_objective["id"] == "no_damage" and not self.objective_failed:
            self.objective_failed = True; self.obj_hide_timer = 5 * FPS; self.obj_splash_timer = 90; self.obj_splash_text = "OBJECTIVE FAILED!"; self.obj_splash_sub = ""; self.obj_splash_color = (255,50,50)
            self.screen_flash = 6; self.flash_color = (255,50,50)
            if self.current_wave >= 3 and self.current_wave % 2 == 0:
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK LOST!", "life": 120, "color": (255, 80, 80), "_dmg": 18})
        if self.combo_count > 0: self.objective_stats["combo_broken"] = True
        self.combo_count = 0; self.combo_timer = 0; self.combo_mult = 1.0
        # Supply: Emergency Flare - auto-trigger when HP drops to 2 or below
        if not self._supply_flare_used and self._supply_flare_charges > 0 and self.current_health <= 2:
            self._supply_flare_used = True
            for _sd in self.scrap_drops:
                _sd["vel"] = (_sd["vel"] + (self.player_pos - _sd["pos"]).normalize() * 12) if (self.player_pos - _sd["pos"]).length() > 0 else _sd["vel"]
            for _pk in self.pickups:
                if _pk.pos.distance_to(self.player_pos) > 0:
                    _pk.vel = (_pk.pos - self.player_pos).normalize() * -8
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30), "vel": pygame.Vector2(0, -2), "text": "EMERGENCY FLARE!", "life": 90, "color": (255, 200, 50)})
            self.screen_flash = 10; self.flash_color = (255, 200, 50)
        # Supply: Cryo Grenade - auto-trigger when HP drops to 1 (critical)
        if not self._supply_cryo_used and self._supply_cryo_charges > 0 and self.current_health <= 1:
            self._supply_cryo_used = True
            _freeze_frames = int(self._supply_cryo_dur * FPS)
            for _ce in self.enemies:
                _ce.stun_timer = max(getattr(_ce, 'stun_timer', 0), _freeze_frames)
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 20), "vel": pygame.Vector2(0, -2.5), "text": "CRYO GRENADE!", "life": 90, "color": (100, 220, 255)})
            self.screen_flash = 12; self.flash_color = (100, 220, 255)

    def fire_weapon(self, w_id, d):
        self.objective_stats["shots_fired"] = self.objective_stats.get("shots_fired", 0) + 1
        if self.current_slot not in self.objective_stats.get("slots_used", [0]):
            slots = self.objective_stats.get("slots_used", [0]); slots.append(self.current_slot); self.objective_stats["slots_used"] = slots
        base_spd = 15; base_dmg = 1
        w_lvl = self.app.save_data.get("weapon_levels", {}).get(str(w_id), 0)
        base_dmg *= (1.0 + w_lvl * WEAPON_LEVEL_DMG_BONUS)
        is_evolved = w_id in self.app.save_data.get("evolved_weapons", [])
        if is_evolved: base_dmg *= 1.5  # MK2: +50% damage
        if self.power_boost_timer > 0: base_dmg *= 2.0
        if self.shadow_strike_ready:
            base_dmg *= 3.0; self.shadow_strike_ready = False
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "SHADOW STRIKE!", "life": 45, "color": ELEMENTAL_COLOR})
        if self.app.save_data["current_chassis"] == "Berserker" and self.max_health > 0:
            hp_pct = self.current_health / self.max_health; base_dmg *= (1.0 + (1.0 - hp_pct) * 2.0)
        if self._run_mod_dmg != 1.0: base_dmg *= self._run_mod_dmg
        if self._run_mod_berserker_stacks > 0: base_dmg *= (1.0 + self._run_mod_berserker_stacks * 0.01)
        if self._field_dmg_boost != 1.0: base_dmg *= self._field_dmg_boost
        if "Heavy Caliber" in self.active_synergies: base_dmg *= 1.5; base_spd *= 0.7
        cd_mult = 0.8 if "Overclock" in self.active_synergies else 1.0
        cd_mult *= (1.0 - w_lvl * 0.05)
        if getattr(self, "adrenaline_timer", 0) > 0: cd_mult *= 0.7  # Adrenaline Rush: 30% fire rate boost
        _spread_mult = 0.8 if "Targeting Matrix" in self.equipped_devices else 1.0  # tighter spread
        if w_id not in WEAPONS: return  # Safety: skip invalid weapon IDs from old saves
        wt = WEAPONS[w_id]["type"]; wc = WEAPONS[w_id]["color"]
        # Research bonuses: type-specific + global damage, fire rate, bullet velocity
        _rb = self.r_bonus
        _type_dmg = _rb.get(wt.lower() + "_dmg", 0) + _rb.get("all_dmg", 0)
        if _type_dmg > 0: base_dmg *= (1.0 + _type_dmg)
        _rfr = _rb.get("fire_rate", 0) + _rb.get(wt.lower() + "_fire_rate", 0)
        if _rfr > 0: cd_mult *= 1.0 / (1.0 + _rfr)
        _bv = _rb.get("bullet_velocity", 0) + _rb.get(wt.lower() + "_velocity", 0)
        if _bv != 0: base_spd *= (1.0 + _bv)
        _r_aoe = _rb.get("explosive_blast_radius", 0)  # Research: AoE radius bonus
        # Perk engine: per-weapon modifiers
        _pk = self.perks
        _pk_dmg_m = _pk.get_weapon_dmg_mult(w_id)
        if _pk_dmg_m != 1.0: base_dmg *= _pk_dmg_m
        _pk_cd_m = _pk.get_cooldown_mult(w_id)
        if _pk_cd_m != 1.0: cd_mult *= _pk_cd_m
        _pk_extra_prc = _pk.get_extra_pierce(w_id, wt)
        _pk_aoe_bonus = _pk.get_aoe_bonus(w_id)
        # Dimensional Rift weapon effects
        _rift_bounce_bonus = self._rift_effects.get("bullet_bounce", 0)
        if self._rift_effects.get("fire_rate_mult"):
            cd_mult *= self._rift_effects["fire_rate_mult"]
        # Super Hull: Drone Commander regen phase fire rate boost
        if self._sp_drone_regen and self._sp_active_timer > 0:
            cd_mult *= (1.0 - self._super_hull_data.get("sp_fire_rate_bonus", 0.5))
        # Power surge random event boost
        if self._power_surge_mult != 1.0:
            base_dmg *= self._power_surge_mult
        def spawn_b(d_vec, dmg_m, spd_m, bnc=0, prc=0, aoe=0, hm=False, lf=999):
            _prc = prc + (1 if "Piercing Rounds" in self.active_synergies and wt == "KINETIC" else 0) + _pk_extra_prc
            _aoe = int(aoe * (1.0 + _r_aoe)) if aoe > 0 and wt == "EXPLOSIVE" else aoe
            _aoe += _pk_aoe_bonus if aoe > 0 else 0
            _bnc = bnc + _rift_bounce_bonus
            self.bullets.append({"pos": pygame.Vector2(self.player_pos), "dir": d_vec, "dmg": base_dmg*dmg_m, "spd": base_spd*spd_m, "dmg_type": wt, "color": wc, "bounces": _bnc, "pierce": _prc, "aoe": _aoe, "homing": hm, "life": lf, "w_id": w_id})
        # === CHASSIS-SPECIFIC INFINITY WEAPONS (IDs 1-9) ===
        if w_id == 1:  # Pulse Blaster (Standard)
            spawn_b(d, 1, 1.5); self.shoot_cooldown = 8 * cd_mult
        elif w_id == 2:  # Heavy Cannon (Tank)
            spawn_b(d, 3, 0.6, aoe=50); self.shoot_cooldown = 35 * cd_mult
        elif w_id == 3:  # Twin Needles (Ninja)
            for ang in [-4, 4]: spawn_b(d.rotate(ang * _spread_mult), 0.6, 1.3)
            self.shoot_cooldown = 4 * cd_mult
        elif w_id == 4:  # Soul Siphon (Vampire)
            spawn_b(d, 1.2, 0.8, lf=120); self.bullets[-1]["drain"] = True
            self.shoot_cooldown = 12 * cd_mult
        elif w_id == 5:  # Fury Chain (Berserker)
            hp_pct = self.current_health / max(1, self.max_health)
            spawn_b(d, 1.5, 1.0)
            _fury_cd = max(3, int(12 * hp_pct)) * cd_mult
            if hp_pct < 0.3 and _pk.fury_chain_below_30_fire_rate: _fury_cd *= 1.0 / (1.0 + _pk.fury_chain_below_30_fire_rate)
            self.shoot_cooldown = _fury_cd
        elif w_id == 6:  # Guardian Ray (Sentinel) - beam weapon
            beam_end = self.player_pos + d * 800; closest_dist = 800; hit_target = None
            for target in self._all_targets:
                to_t = target.pos - self.player_pos; proj = to_t.dot(d)
                if proj > 0:
                    closest_pt = self.player_pos + d * proj; perp_dist = (target.pos - closest_pt).length()
                    if perp_dist < target.radius and proj < closest_dist: closest_dist = proj; hit_target = target; beam_end = self.player_pos + d * proj
            if hit_target:
                dmg = base_dmg * (0.4 + _pk.guardian_ray_dmg); mult = self._get_resistance(hit_target, wt)
                if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(hit_target, Boss): mult *= 1.5
                if mult > 0:
                    hit_target.health -= dmg * mult; hit_target.hit_timer = 3
                    if mult < 0.5: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": FLOAT_RESIST_TEXT, "life": 40, "color": FLOAT_RESIST_COLOR})
                else: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": FLOAT_IMMUNE_TEXT, "life": 40, "color": FLOAT_IMMUNE_COLOR})
            self.laser_beam = {"start": pygame.Vector2(self.player_pos), "end": pygame.Vector2(beam_end), "life": 3, "color": wc, "width": random.randint(2, 4)}
            self.shoot_cooldown = 2 * cd_mult
        elif w_id == 7:  # Phase Bolt (Wraith)
            spawn_b(d, 1.5, 2.0, prc=2); self.shoot_cooldown = 10 * cd_mult
        elif w_id == 8:  # Command Pulse (Drone Commander) - auto-aim
            t = min(self.enemies, key=lambda e: e.pos.distance_to(self.player_pos)) if self.enemies else None
            d_arc = (t.pos - self.player_pos).normalize() if t and t.pos.distance_to(self.player_pos)<300 else d
            spawn_b(d_arc, 1.5, 1.5); self.shoot_cooldown = 15 * cd_mult
        elif w_id == 9:  # Siege Mortar (Titan)
            spawn_b(d, 6, 0.3, aoe=100); self.shoot_cooldown = 55 * cd_mult
        # === SHARED WEAPON POOL (IDs 10-18) ===
        elif w_id == 10:  # Railgun (MK2: ignores 50% resistance)
            spawn_b(d, 4, 1.5, prc=99)
            if is_evolved: self.bullets[-1]["ignore_resist"] = 0.5
            if _pk.railgun_penetrate_all: self.bullets[-1]["ignore_resist"] = max(self.bullets[-1].get("ignore_resist", 0), 0.3 + _pk.railgun_armor_ignore)
            if _pk.railgun_double_shot:  # Fire a second railgun bolt
                spawn_b(d.rotate(3), 4, 1.5, prc=99)
                if is_evolved: self.bullets[-1]["ignore_resist"] = 0.5
            self.shoot_cooldown = 60 * cd_mult
        elif w_id == 11:  # Shotgun (MK2: pellets stun 0.5s)
            _sg_angles = [-30,-20,-10,0,10,20,30]
            _sg_extra = _pk.get_extra_pellets(w_id)
            for _i in range(_sg_extra):
                _sg_angles.append(random.randint(-25, 25))
            for ang in _sg_angles:
                spawn_b(d.rotate(ang * _spread_mult), 0.8, 1)
                if is_evolved: self.bullets[-1]["slow"] = True
            self.shoot_cooldown = 45 * cd_mult
        elif w_id == 12:  # Tesla Coil (MK2: chain count +2)
            chain_count = (6 if is_evolved else 4) + _pk.get_extra_chains(w_id)
            spawn_b(d, 2, 1.2, lf=40); self.bullets[-1]["chain"] = chain_count
            if _pk.tesla_coil_no_chain_decay: self.bullets[-1]["no_chain_decay"] = True
            self.shoot_cooldown = 35 * cd_mult
        elif w_id == 13:  # Phase Laser (MK2: beam width doubled, hits multiple)
            beam_width = (2.0 if is_evolved else 1.0) + _pk.phase_laser_width
            beam_end = self.player_pos + d * 800; closest_dist = 800; hit_target = None
            hit_targets = []
            for target in self._all_targets:
                to_t = target.pos - self.player_pos; proj = to_t.dot(d)
                if proj > 0:
                    closest_pt = self.player_pos + d * proj; perp_dist = (target.pos - closest_pt).length()
                    if perp_dist < target.radius * beam_width:
                        if is_evolved: hit_targets.append(target)
                        elif proj < closest_dist: closest_dist = proj; hit_target = target; beam_end = self.player_pos + d * proj
            if is_evolved:
                for ht in hit_targets:
                    dmg = base_dmg * 0.35; mult = self._get_resistance(ht, wt)
                    if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(ht, Boss): mult *= 1.5
                    if mult > 0: ht.health -= dmg * mult; ht.hit_timer = 3
            elif hit_target:
                dmg = base_dmg * 0.4; mult = self._get_resistance(hit_target, wt)
                if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(hit_target, Boss): mult *= 1.5
                if mult > 0:
                    hit_target.health -= dmg * mult; hit_target.hit_timer = 3
                    if mult < 0.5: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": FLOAT_RESIST_TEXT, "life": 40, "color": FLOAT_RESIST_COLOR})
                else: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": FLOAT_IMMUNE_TEXT, "life": 40, "color": FLOAT_IMMUNE_COLOR})
            bw = random.randint(4, 8) if is_evolved else random.randint(2, 4)
            self.laser_beam = {"start": pygame.Vector2(self.player_pos), "end": pygame.Vector2(beam_end), "life": 3, "color": wc, "width": bw}
            self.shoot_cooldown = 2 * cd_mult
        elif w_id == 14:  # Missile Pod (MK2: 5 missiles)
            _mp_base = [-20,-10,0,10,20] if is_evolved else [-20,0,20]
            _mp_extra = _pk.get_extra_pellets(w_id)
            for _i in range(_mp_extra):
                _mp_base.append(random.randint(-25, 25))
            for ang in _mp_base: spawn_b(d.rotate(ang * _spread_mult), 1.5, 0.6, hm=True)
            self.shoot_cooldown = 50 * cd_mult
        elif w_id == 15:  # Nuke (MK2: 400px blast)
            aoe_r = (400 if is_evolved else 300) + _pk.nuke_blast_radius_bonus
            spawn_b(d, 20, 0.4, aoe=aoe_r, hm=True); self.shoot_cooldown = 120 * cd_mult
        elif w_id == 16:  # Cryo-Caster (MK2: freeze doubled)
            spawn_b(d, 0.5, 1, prc=1)
            if is_evolved: self.bullets[-1]["slow"] = True
            _cryo_dur = int(60 * (1.0 + _pk.cryo_caster_freeze_duration))
            self.bullets[-1]["freeze_dur"] = _cryo_dur
            if _pk.cryo_caster_instant_freeze: self.bullets[-1]["instant_freeze"] = True
            self.shoot_cooldown = 10 * cd_mult
        elif w_id == 17:  # Nanite Swarm (MK2: 2 clouds)
            _ns_clouds = 1 + (1 if is_evolved else 0) + _pk.nanite_swarm_start_clouds
            for _nc in range(_ns_clouds):
                _ns_ang = 15 * _nc if _nc > 0 else 0
                spawn_b(d.rotate(_ns_ang), 1.5, 0.8, lf=180); self.bullets[-1]["nanite"] = True
                if _pk.nanite_swarm_no_decay: self.bullets[-1]["nanite_no_decay"] = True
            self.shoot_cooldown = 40 * cd_mult
        elif w_id == 18:  # Acid Pool (MK2: pool size +50%)
            _acid_pool_dur = int((270 if is_evolved else 180) * (1.0 + _pk.acid_pool_linger_time))
            _acid_pool_rad = 55 if is_evolved else 40
            spawn_b(d, 0.5, 0.6, lf=60, aoe=0)  # short-lived projectile that creates pool on impact/expiry
            self.bullets[-1]["acid_pool"] = True
            self.bullets[-1]["acid_pool_dur"] = _acid_pool_dur
            self.bullets[-1]["acid_pool_dmg"] = 0.8 + _pk.acid_pool_tick_dmg
            self.bullets[-1]["acid_pool_rad"] = _acid_pool_rad
            if _pk.acid_pool_slow: self.bullets[-1]["acid_slow"] = _pk.acid_pool_slow
            self.shoot_cooldown = 20 * cd_mult
        # === NEW WEAPONS (IDs 19-23) ===
        elif w_id == 19:  # Flak Cannon (MK2: 5-round burst)
            angles = [-16,-8,0,8,16] if is_evolved else [-8,0,8]
            _fk_extra = _pk.get_extra_pellets(w_id)
            for _i in range(_fk_extra):
                angles.append(random.randint(-14, 14))
            for ang in angles: spawn_b(d.rotate(ang * _spread_mult), 1.2, 0.9, aoe=30)
            self.shoot_cooldown = 25 * cd_mult
        elif w_id == 20:  # Plasma Caster (MK2: 5 bounces)
            bnc_count = (5 if is_evolved else 3) + _pk.get_extra_bounces(w_id)
            spawn_b(d, 2.5, 1.0, bnc=bnc_count, lf=240)
            if _pk.plasma_caster_burn: self.bullets[-1]["burn"] = True
            if _pk.plasma_caster_bounce_dmg_bonus: self.bullets[-1]["bounce_dmg_bonus"] = _pk.plasma_caster_bounce_dmg_bonus
            self.shoot_cooldown = 40 * cd_mult
        elif w_id == 21:  # Ricochet Disc (MK2: 8 bounces)
            bnc_count = (8 if is_evolved else 5) + _pk.get_extra_bounces(w_id)
            spawn_b(d, 1.8, 1.2, bnc=bnc_count, prc=bnc_count, lf=180)
            if _pk.ricochet_disc_return: self.bullets[-1]["return_to_player"] = True
            self.shoot_cooldown = 30 * cd_mult
        elif w_id == 22:  # Ion Disruptor (MK2: 2s stun)
            spawn_b(d, 0.8, 1.0, lf=120); self.bullets[-1]["slow"] = True
            if is_evolved: self.bullets[-1]["heavy_slow"] = True
            _ion_dur = int(60 * (1.0 + _pk.ion_disruptor_stun_duration))
            self.bullets[-1]["stun_dur"] = _ion_dur
            if _pk.ion_disruptor_stun_spread: self.bullets[-1]["stun_spread"] = _pk.ion_disruptor_stun_spread
            self.shoot_cooldown = 15 * cd_mult
        elif w_id == 23:  # Gravity Bomb (MK2: pull radius +50%)
            aoe_r = (225 if is_evolved else 150) + int(_pk.gravity_bomb_pull_radius)
            _grav_lf = int(180 * (1.0 + _pk.gravity_bomb_hold_time))
            spawn_b(d, 3.0, 0.5, aoe=aoe_r, lf=_grav_lf); self.bullets[-1]["gravity"] = True
            self.shoot_cooldown = 70 * cd_mult
        # === NEW WEAPONS (IDs 32-39) ===
        elif w_id == 32:  # Plasma Cutter — short range, high damage
            _pc_prc = 1 + (1 if _pk.plasma_cutter_range else 0)
            _pc_range = 15 if _pk.plasma_cutter_range else 12  # ~234px or ~292px with range perk
            spawn_b(d, 2.0, 1.3, prc=_pc_prc, lf=_pc_range); self.shoot_cooldown = 18 * cd_mult
        elif w_id == 33:  # Ion Cannon — charge-and-release
            _ch = getattr(self, '_ion_charge_pct', 1.0)
            _ch_dmg = 2.0 + _ch * 8.0  # 2x at min charge -> 10x at full charge
            _ch_aoe = int(30 + _ch * 70)  # 30px at min -> 100px at full
            _ch_spd = 0.5 + _ch * 0.5    # slower at low charge, faster at full
            _ch_prc = 0
            if _ch >= 1.0 and _pk.ion_cannon_full_charge_pierce: _ch_prc = 3
            elif _ch >= 0.8: _ch_prc = 1
            spawn_b(d, _ch_dmg, _ch_spd, aoe=_ch_aoe, prc=_ch_prc)
            self.bullets[-1]["slow"] = _ch < 0.5  # only slow at low charge
            self.bullets[-1]["ion_charge"] = _ch   # store for visual scaling
            # Cooldown: shorter at low charge, full at max charge
            _base_cd = int((20 + _ch * 40) * cd_mult)
            if _pk.ion_cannon_charge_speed:
                _base_cd = int(_base_cd / (1.0 + _pk.ion_cannon_charge_speed))
            self.shoot_cooldown = _base_cd
            # Screen shake + flash scaled by charge
            if _ch >= 0.8:
                self.screen_shake = max(self.screen_shake, int(8 + _ch * 12))
                self.screen_flash = int(4 + _ch * 6); self.flash_color = (50, 200, 255)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30),
                    "vel": pygame.Vector2(0, -2), "text": "FULL CHARGE!" if _ch >= 1.0 else "CHARGED!",
                    "life": 40, "color": (50, 200, 255), "_dmg": _ch_dmg})
        elif w_id == 34:  # Cluster Bomb
            _cb_count = 8 + _pk.cluster_bomb_extra_bomblets
            spawn_b(d, 1.0, 0.7, aoe=40, lf=60)
            self.bullets[-1]["cluster"] = True
            self.bullets[-1]["cluster_count"] = _cb_count
            if _pk.cluster_bomb_homing: self.bullets[-1]["cluster_homing"] = True
            self.shoot_cooldown = 35 * cd_mult
        elif w_id == 35:  # Napalm Launcher — creates burning pool on impact
            _nap_pool_dur = int(300 * (1.0 + _pk.napalm_pool_duration_mult))
            spawn_b(d, 1.0, 0.6, aoe=50, lf=60)  # projectile that creates fire pool
            self.bullets[-1]["napalm_pool"] = True
            self.bullets[-1]["napalm_pool_dur"] = _nap_pool_dur
            self.bullets[-1]["napalm_pool_dmg"] = 0.8 + _pk.napalm_burn_bonus * 0.3
            self.shoot_cooldown = 45 * cd_mult
        elif w_id == 36:  # Frost Ray - beam weapon
            beam_end = self.player_pos + d * 500; closest_dist = 500; hit_target = None
            for target in self._all_targets:
                to_t = target.pos - self.player_pos; proj = to_t.dot(d)
                if proj > 0:
                    closest_pt = self.player_pos + d * proj; perp_dist = (target.pos - closest_pt).length()
                    if perp_dist < target.radius and proj < closest_dist: closest_dist = proj; hit_target = target; beam_end = self.player_pos + d * proj
            if hit_target:
                dmg = base_dmg * 0.3; mult = self._get_resistance(hit_target, wt)
                if mult > 0:
                    hit_target.health -= dmg * mult; hit_target.hit_timer = 3
                    _fr_stun = int(30 * (1.0 + _pk.cryo_caster_freeze_duration))
                    if hasattr(hit_target, 'stun_timer'): hit_target.stun_timer = max(getattr(hit_target, 'stun_timer', 0), _fr_stun)
                    if _pk.frost_ray_instant_freeze and hasattr(hit_target, 'stun_timer'): hit_target.stun_timer = max(hit_target.stun_timer, _fr_stun * 2)
                    # Frost Ray freeze spread: freeze nearby enemies
                    if _pk.frost_ray_freeze_spread:
                        for _fre in self.enemies:
                            if _fre is not hit_target and _fre.pos.distance_to(hit_target.pos) < 80:
                                _fre.stun_timer = max(getattr(_fre, 'stun_timer', 0), _fr_stun // 2)
            self.laser_beam = {"start": pygame.Vector2(self.player_pos), "end": pygame.Vector2(beam_end), "life": 3, "color": (100, 200, 255), "width": random.randint(2, 5)}
            self.shoot_cooldown = 2 * cd_mult
        elif w_id == 37:  # Lightning Chain
            _lc_chains = (8 if is_evolved else 5) + _pk.get_extra_chains(w_id)
            spawn_b(d, 2.5, 1.4, lf=50); self.bullets[-1]["chain"] = _lc_chains
            self.shoot_cooldown = 30 * cd_mult
        elif w_id == 38:  # Gatling Turret — deploy auto-turret at current position
            _turret_dur = 600 if is_evolved else 300  # 10s base, 20s evolved (MK2)
            _turret_dmg = base_dmg * (1.05 if is_evolved else 0.7)
            self._deployed_turrets.append({
                "pos": pygame.Vector2(self.player_pos),
                "timer": _turret_dur,
                "fire_cd": 0,
                "fire_rate": 3,  # frames between shots
                "dmg": _turret_dmg,
                "spd": base_spd * 1.8,
                "color": wc,
                "dmg_type": wt,
                "radius": 300,  # targeting range
            })
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 20),
                "vel": pygame.Vector2(0, -2), "text": "TURRET DEPLOYED!", "life": 45, "color": (220, 200, 150)})
            self.shoot_cooldown = 60 * cd_mult  # longer cooldown — you're deploying, not spraying
        elif w_id == 39:  # Asteroid Drill - contact-based mining weapon, infinite ammo
            self.drill_active = 8
            self.shoot_cooldown = 3 * cd_mult
        # === NEW CHASSIS WEAPONS (IDs 24-31) ===
        elif w_id == 24:  # Void Fang (Phantom) - fast piercing shadow bolts
            _vf_dmg = 1.8
            _vf_stealth_mult = 2.0 + _pk.void_fang_stealth_bonus
            if getattr(self, 'cloak_timer', 0) > 0: _vf_dmg *= _vf_stealth_mult
            spawn_b(d, _vf_dmg, 2.0, prc=2); self.shoot_cooldown = 8 * cd_mult
        elif w_id == 25:  # Hellfire Lance (Harbinger) - burning projectile
            _hf_lf = int(180 * (1.0 + _pk.hellfire_lance_burn_duration))
            spawn_b(d, 3.0, 0.7, aoe=40, lf=_hf_lf); self.bullets[-1]["burn"] = True
            self.shoot_cooldown = 30 * cd_mult
        elif w_id == 26:  # Loot Blaster (Corsair) - salvage spread
            _lb_loot_chance = 0.4 + _pk.loot_blaster_credit_drops
            for ang in [-15, -7, 0, 7, 15]:
                spawn_b(d.rotate(ang * _spread_mult), 0.6, 1.0); self.bullets[-1]["loot"] = True; self.bullets[-1]["loot_chance"] = _lb_loot_chance
            self.shoot_cooldown = 20 * cd_mult
        elif w_id == 27:  # Holy Lance (Valkyrie) - execute bolt
            spawn_b(d, 2.5, 1.8, prc=1); self.bullets[-1]["execute"] = True
            if _pk.holy_lance_execute_threshold: self.bullets[-1]["execute_threshold"] = 0.5 + _pk.holy_lance_execute_threshold
            self.shoot_cooldown = 18 * cd_mult
        elif w_id == 28:  # Venom Spike (Scorpion) - rapid poison darts
            spawn_b(d, 0.5, 1.6); self.bullets[-1]["poison"] = True
            if _pk.venom_spike_explode_stacks: self.bullets[-1]["venom_explode_stacks"] = _pk.venom_spike_explode_stacks
            if _pk.venom_spike_stack_dmg: self.bullets[-1]["venom_stack_dmg"] = _pk.venom_spike_stack_dmg
            self.shoot_cooldown = 6 * cd_mult
        elif w_id == 29:  # Siege Breaker (Colossus) - twin demolition shells
            for ang in [-3, 3]:
                spawn_b(d.rotate(ang), 5.0, 0.5, aoe=60)
            self.shoot_cooldown = 50 * cd_mult
        elif w_id == 30:  # Glitch Shot (Specter) - confusion bolt
            _gs_dur = int(180 * (1.0 + _pk.glitch_shot_confusion_duration))
            spawn_b(d, 0.8, 1.2, lf=120); self.bullets[-1]["confuse"] = True; self.bullets[-1]["confuse_dur"] = _gs_dur
            self.shoot_cooldown = 15 * cd_mult
        elif w_id == 31:  # Ram Driver (Juggernaut) - close-range pile driver
            _rd_mult = 2.0 + _pk.ram_driver_point_blank_mult
            spawn_b(d, _rd_mult, 1.0, lf=30); self.bullets[-1]["ram"] = True
            self.shoot_cooldown = 10 * cd_mult

        # Weapon recoil: nudge ship backward + visual offset
        _recoil = WEAPON_RECOIL.get(w_id, 0)
        if _recoil > 0:
            self.player_vel -= d * _recoil
            self.recoil_offset = -d * min(4, _recoil * 2)

    def _current_enemy_budget(self):
        """Sum of all active enemy slot costs for size budget system."""
        return sum(getattr(e, 'slot_cost', 1) for e in self.enemies)

    def _get_resistance(self, target, dmg_type):
        """Get resistance multiplier with boss-specific overrides."""
        if isinstance(target, NemesisEnemy):
            return target.get_resistance(dmg_type)
        mult = ENEMY_RESISTANCES.get(target.armor, {}).get(dmg_type, 1.0)
        if isinstance(target, Boss) and hasattr(target, 'boss_name'):
            _boss_res = BOSS_RESISTANCES.get(target.boss_name, {})
            if dmg_type in _boss_res:
                mult = min(mult, _boss_res[dmg_type])
        return mult

    def apply_damage_logic(self, target, bullet):
        # Sentinel shield invulnerability window
        if getattr(target, '_shield_invuln', False):
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": "SHIELDED!", "life": 30, "color": (100, 200, 255)})
            return False
        _pk = self.perks
        _dt = bullet["dmg_type"]
        # Game Theory: track damage type usage for Nemesis adaptation
        self._run_dmg_tracker[_dt] = self._run_dmg_tracker.get(_dt, 0) + 1
        # Nemesis: use custom resistances instead of armor-based
        if isinstance(target, NemesisEnemy):
            mult = target.get_resistance(_dt)
        else:
            mult = ENEMY_RESISTANCES.get(target.armor, {}).get(_dt, 1.0)
        # Boss-specific resistance overrides (soft ship gates)
        if isinstance(target, Boss) and hasattr(target, 'boss_name'):
            _boss_res = BOSS_RESISTANCES.get(target.boss_name, {})
            if _dt in _boss_res:
                mult = min(mult, _boss_res[_dt])
        # Escalation: adapted resistance override (wave 25+)
        _adapted = getattr(target, '_adapted_resist', None)
        if _adapted and _dt in _adapted:
            mult = min(mult, _adapted[_dt])
        # Elite affix: shielded — 50% damage reduction for first 3 seconds
        if getattr(target, 'elite_affix', None) == "shielded" and getattr(target, '_affix_shield_timer', 0) > 0:
            mult *= 0.5
        # Run perk: Armor Pierce — ignore 50% resistance
        if "armor_pierce" in self.run_perks and mult < 1.0:
            mult = mult + (1.0 - mult) * 0.5
        # Perk engine: resistance bypass (immune -> partial, resist -> reduced)
        mult = _pk.get_resistance_bypass(_dt, mult)
        # Railgun MK2: ignores 50% resistance
        if bullet.get("ignore_resist") and mult < 1.0:
            mult = mult + (1.0 - mult) * bullet["ignore_resist"]
        if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(target, Boss): mult *= 1.5
        if mult <= 0:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": FLOAT_IMMUNE_TEXT, "life": 40, "color": FLOAT_IMMUNE_COLOR}); return False
        if mult < 0.5:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": FLOAT_RESIST_TEXT, "life": 40, "color": FLOAT_RESIST_COLOR})
        final_dmg = bullet["dmg"] * mult
        # Hellfire Lance: burning targets take 30% more damage from all sources
        _target_is_burning = any(be for be in self.burn_effects if not be.get("pool") and be.get("enemy") is target)
        if _target_is_burning:
            final_dmg *= 1.3
        # Perk engine: armor-type damage bonus (e.g. kinetic_vs_armored)
        _pk_armor_bonus = _pk.get_armor_damage_mult(_dt, getattr(target, 'armor', 'UNARMORED'))
        if _pk_armor_bonus > 0:
            final_dmg *= (1.0 + _pk_armor_bonus)
            if _pk_armor_bonus >= 0.15 and self._research_proc_cd <= 0:
                self.floating_texts.append({"pos": pygame.Vector2(target.pos.x + 15, target.pos.y - 25), "vel": pygame.Vector2(0.3, -1.5), "text": "RESEARCH BONUS!", "life": 40, "color": (206, 147, 216)})
                self._research_proc_cd = 60
        # Perk engine: conditional damage (target HP, elite/boss, player HP, frozen)
        _t_hp_pct = target.health / max(1, getattr(target, 'max_health', target.health)) if hasattr(target, 'max_health') else 1.0
        _p_hp_pct = self.current_health / max(1, self.max_health) if self.max_health > 0 else 1.0
        _is_frozen = getattr(target, 'stun_timer', 0) > 30
        _pk_cond = _pk.get_conditional_dmg_mult(_t_hp_pct, getattr(target, 'is_elite', False), isinstance(target, Boss), _p_hp_pct, _is_frozen)
        if _pk_cond != 1.0: final_dmg *= _pk_cond
        # Perk engine: register hit for consecutive hit tracking
        _pk.register_hit(id(target))
        # Predator Scope: +50% to low-HP enemies
        if "Predator Scope" in self.equipped_devices and hasattr(target, 'max_health') and target.health < target.max_health * 0.5:
            final_dmg *= 1.5
        # Equipment: Combat Stimulant - bonus damage when below 50% HP
        if self._equip_low_hp_dmg > 0 and self.current_health <= self.max_health * 0.5:
            final_dmg *= (1.0 + self._equip_low_hp_dmg)
        # Overcharge Core: +25% weapon damage (+37.5% with Reinforced)
        if "Overcharge Core" in self.equipped_devices:
            _oc_bonus = 0.25 * (1.5 if self.perk_reinforced else 1.0)
            final_dmg *= (1.0 + _oc_bonus)
        # Run perk: Glass Cannon curse dmg_mult
        if self.active_curse and self.active_curse.get("dmg_mult"):
            final_dmg *= self.active_curse["dmg_mult"]
        # Run perk: Critical Eye +10% crit
        _rp_crit_bonus = 0.10 if "critical_eye" in self.run_perks else 0.0
        # Track damage type for enemy adaptation (D: Escalation)
        if _dt in self._wave_dmg_counts:
            self._wave_dmg_counts[_dt] += 1
        _crit_chance = 0.10 + _rp_crit_bonus + (0.15 if "Critical Lens" in self.equipped_devices else 0) + self.app.save_data["perm_levels"].get("crit", 0) * 0.03
        # Run modifier: lucky crit boost
        for _rm_key in self._run_mods:
            _rm_data = RUN_MODIFIERS.get(_rm_key, {})
            if "crit_mult" in _rm_data: _crit_chance *= _rm_data["crit_mult"]
        _crit_chance += self.r_bonus.get("crit_chance", 0) + self.r_bonus.get(_dt.lower() + "_crit_chance", 0)
        _crit_chance += self._field_crit_surge  # Field Requisition: Targeting Matrix
        is_crit = random.random() < _crit_chance
        _crit_mult = 3 + self.r_bonus.get("crit_dmg", 0)
        # Frost Ray built-in: frozen enemies take double crit damage
        if _is_frozen and is_crit:
            _crit_mult *= 2.0
        if is_crit: final_dmg *= _crit_mult; self.objective_stats["crits"] = self.objective_stats.get("crits", 0) + 1
        # Holy Lance execute: +100% to targets below threshold HP (checked BEFORE applying damage)
        _exec_threshold = bullet.get("execute_threshold", 0.5) if bullet.get("execute") else 0
        if bullet.get("execute") and hasattr(target, 'max_health') and target.health < target.max_health * _exec_threshold:
            final_dmg *= 2.0
            target._execute_heal = True  # Flag for healing on kill
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x + 15, target.pos.y - 20), "vel": pygame.Vector2(0, -2), "text": "EXECUTE!", "life": 40, "color": (220, 180, 255)})
        # Ram Driver: distance-based damage (closer = more damage, up to 3x)
        if bullet.get("ram"):
            _ram_dist = max(1, (target.pos - self.player_pos).length())
            _ram_mult = 1.0 + max(0, (1.0 - _ram_dist / 200)) * 2.0
            final_dmg *= _ram_mult
        # Apply damage AFTER all multipliers
        target.health -= final_dmg; target.hit_timer = 5
        target._last_dmg_type = _dt  # Track for EMP Surge / Acid Pools
        # Ion Disruptor slow effect (MK2: 2s stun) + perk stun duration
        if bullet.get("slow") and hasattr(target, 'stun_timer'):
            stun_dur = bullet.get("stun_dur", 120 if bullet.get("heavy_slow") else 60)
            target.stun_timer = max(target.stun_timer, stun_dur)
            # Perk: stun spreads to nearby enemies
            if bullet.get("stun_spread"):
                for _se in self.enemies:
                    if _se is not target and _se.pos.distance_to(target.pos) < 100:
                        _se.stun_timer = max(getattr(_se, 'stun_timer', 0), stun_dur // 2)
            # Perk: stunned targets take more damage
            if _pk.ion_disruptor_stun_vulnerability:
                target.health -= final_dmg * _pk.ion_disruptor_stun_vulnerability
        # Cryo-Caster: apply freeze duration from perks
        if bullet.get("freeze_dur") and hasattr(target, 'stun_timer'):
            target.stun_timer = max(target.stun_timer, bullet["freeze_dur"])
            if bullet.get("instant_freeze"): target.stun_timer = max(target.stun_timer, bullet["freeze_dur"] * 2)
        # Hellfire Lance burn DOT
        if bullet.get("burn"):
            existing_burn = next((be for be in self.burn_effects if be["enemy"] == target), None)
            _burn_dur = 180 + int(bullet.get("burn_bonus", 0) * 60)
            if existing_burn: existing_burn["timer"] = _burn_dur
            else: self.burn_effects.append({"enemy": target, "timer": _burn_dur, "tick": 0})
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 15), "vel": pygame.Vector2(0, -1.5), "text": "BURN!", "life": 35, "color": (255, 100, 30)})
        # Venom Spike poison stacks
        if bullet.get("poison"):
            if not hasattr(target, '_poison_stacks'): target._poison_stacks = 0
            _vs_stack_dmg = 1.0 + bullet.get("venom_stack_dmg", 0)
            target._poison_stacks += 1
            _explode_at = bullet.get("venom_explode_stacks", 5) if bullet.get("venom_explode_stacks") else 5
            if target._poison_stacks >= _explode_at:
                target._poison_stacks = 0
                # Toxic explosion: AoE damage to nearby enemies
                for _pe in self._all_targets:
                    if _pe != target and _pe.pos.distance_to(target.pos) < 120:
                        _pe.health -= final_dmg * 2 * _vs_stack_dmg; _pe.hit_timer = 5
                        self.floating_texts.append({"pos": pygame.Vector2(_pe.pos), "vel": pygame.Vector2(0, -2), "text": "TOXIC!", "life": 40, "color": (180, 255, 50)})
                target.health -= final_dmg * 3 * _vs_stack_dmg
                self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 20), "vel": pygame.Vector2(0, -3), "text": "VENOM BURST!", "life": 50, "color": (180, 255, 50)})
                self.screen_shake = max(self.screen_shake, 8)
            else:
                self.floating_texts.append({"pos": pygame.Vector2(target.pos.x + 10, target.pos.y - 10), "vel": pygame.Vector2(0.3, -1.5), "text": f"POISON x{target._poison_stacks}", "life": 30, "color": (140, 220, 50)})
        # Glitch Shot confuse: enemy briefly targets other enemies
        if bullet.get("confuse") and hasattr(target, 'stun_timer'):
            _confuse_dur = bullet.get("confuse_dur", 180)
            target.stun_timer = max(getattr(target, 'stun_timer', 0), _confuse_dur // 2)
            if not hasattr(target, '_confused'): target._confused = 0
            target._confused = _confuse_dur
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 15), "vel": pygame.Vector2(0, -2), "text": "CONFUSED!", "life": 40, "color": (150, 200, 255)})
        # Loot Blaster: chance to drop pickup on kill
        if bullet.get("loot") and target.health <= 0:
            _loot_ch = bullet.get("loot_chance", 0.4)
            if random.random() < _loot_ch:
                _loot_type = random.choice(["credits", "ammo", "credits"])
                self.pickups.append(Pickup(pygame.Vector2(target.pos), _loot_type))
        self.objective_stats["shots_hit"] = self.objective_stats.get("shots_hit", 0) + 1
        # Heavy impact micro-flash for big hits
        if final_dmg >= 8 and self.screen_flash <= 0:
            self.screen_flash = 2; self.flash_color = bullet["color"]
        if is_crit:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -3), "text": f"CRIT! {final_dmg:.0f}", "life": 60, "color": (255,255,50), "_dmg": final_dmg})
            self.screen_shake = max(self.screen_shake, 5)
            # Research crit proc indicator (with cooldown to avoid spam)
            _rcrit = self.r_bonus.get("crit_chance", 0) + self.r_bonus.get(bullet["dmg_type"].lower() + "_crit_chance", 0)
            if _rcrit > 0 and self._research_proc_cd <= 0:
                self.floating_texts.append({"pos": pygame.Vector2(target.pos.x + 20, target.pos.y - 30), "vel": pygame.Vector2(0.5, -1.5), "text": "RESEARCH CRIT!", "life": 50, "color": (206, 147, 216)})
                self._research_proc_cd = 90
        elif mult >= 2.0:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2.5), "text": f"{FLOAT_WEAK_TEXT} {final_dmg:.0f}", "life": 50, "color": FLOAT_WEAK_COLOR, "_dmg": final_dmg})
        else:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos), "vel": pygame.Vector2(0, -2), "text": f"{final_dmg:.0f}", "life": 45, "color": bullet["color"], "_dmg": final_dmg})
        # Chain lightning (Tesla Coil)
        chain = bullet.get("chain", 0)
        if chain > 0:
            others = [e for e in self._all_targets if e != target and e.pos.distance_to(target.pos) < 200]
            if others:
                arc_t = min(others, key=lambda e: e.pos.distance_to(target.pos))
                self.lightning_lines.append({"pts": [pygame.Vector2(target.pos), pygame.Vector2(arc_t.pos)], "life": 10, "color": bullet["color"]})
                arc_mult = self._get_resistance(arc_t, bullet["dmg_type"])
                if arc_mult > 0: arc_t.health -= bullet["dmg"] * 0.7 * arc_mult; arc_t.hit_timer = 5
                # Continue chain
                if chain > 1:
                    next_others = [e for e in self._all_targets if e != target and e != arc_t and e.pos.distance_to(arc_t.pos) < 200]
                    for nt in next_others[:min(chain-1, 3)]:
                        self.lightning_lines.append({"pts": [pygame.Vector2(arc_t.pos), pygame.Vector2(nt.pos)], "life": 8, "color": bullet["color"]})
                        nm = self._get_resistance(nt, bullet["dmg_type"])
                        if nm > 0: nt.health -= bullet["dmg"] * 0.4 * nm; nt.hit_timer = 5
        # Run perk: Chain Lightning — ENERGY hits arc to 1 nearby enemy
        if "chain_lightning" in self.run_perks and bullet["dmg_type"] == "ENERGY" and not bullet.get("_chain_arc"):
            _cl_targets = [e for e in self._all_targets if e != target and e.pos.distance_to(target.pos) < 80]
            if _cl_targets:
                _cl_t = min(_cl_targets, key=lambda e: e.pos.distance_to(target.pos))
                _cl_m = self._get_resistance(_cl_t, "ENERGY")
                if _cl_m > 0: _cl_t.health -= final_dmg * 0.5 * _cl_m; _cl_t.hit_timer = 5
                self.lightning_lines.append({"pts": [pygame.Vector2(target.pos), pygame.Vector2(_cl_t.pos)], "life": 8, "color": ENERGY_COLOR})
        # Run perk: Explosive Rounds — EXPLOSIVE hits have +20% AOE
        if "explosive_rounds" in self.run_perks and bullet["dmg_type"] == "EXPLOSIVE" and bullet.get("aoe", 0) > 0:
            bullet["aoe"] = int(bullet["aoe"] * 1.2)
        _hive = bullet.get("hive_mind", False)  # Hive Mind: drones proc all synergies
        # Synergy: Splitter
        if "Splitter" in self.active_synergies and (bullet["dmg_type"] == "KINETIC" or _hive) and not bullet.get("fragment") and bullet.get("pierce", 0) <= 0:
            frag_d = bullet["dir"] if bullet["dir"].length() > 0 else pygame.Vector2(0, -1)
            for ang in [-35, 35]:
                self.bullets.append({"pos": pygame.Vector2(target.pos), "dir": frag_d.rotate(ang), "dmg": bullet["dmg"]*0.5, "spd": bullet["spd"]*0.8, "dmg_type": "KINETIC", "color": KINETIC_COLOR, "bounces": 0, "pierce": 0, "aoe": 0, "homing": False, "life": 20, "fragment": True})
            self.syn_float("SPLIT!", target.pos + pygame.Vector2(20, -10), KINETIC_COLOR, "split", 30)
        # Synergy: Chain Lightning
        if "Chain Lightning" in self.active_synergies and (bullet["dmg_type"] == "ENERGY" or _hive) and not bullet.get("chained") and chain <= 0:
            others = [e for e in self._all_targets if e != target]
            if others:
                arc_t = min(others, key=lambda e: e.pos.distance_to(target.pos))
                if arc_t.pos.distance_to(target.pos) < 200:
                    self.lightning_lines.append({"pts": [pygame.Vector2(target.pos), pygame.Vector2(arc_t.pos)], "life": 10, "color": ENERGY_COLOR})
                    am = self._get_resistance(arc_t, "ENERGY")
                    if am > 0: arc_t.health -= bullet["dmg"] * 0.5 * am; arc_t.hit_timer = 5
                    self.syn_float("CHAIN!", arc_t.pos + pygame.Vector2(0, -15), ENERGY_COLOR, "chain", 30)
        # Synergy: Shrapnel
        if "Shrapnel" in self.active_synergies and (bullet["dmg_type"] == "EXPLOSIVE" or _hive) and not bullet.get("shrapnel"):
            for _ in range(4):
                sd = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
                self.bullets.append({"pos": pygame.Vector2(target.pos), "dir": sd, "dmg": 1, "spd": 7, "dmg_type": "EXPLOSIVE", "color": EXPLOSIVE_COLOR, "bounces": 0, "pierce": 0, "aoe": 0, "homing": False, "life": 25, "shrapnel": True})
            self.syn_float("SHRAPNEL!", target.pos + pygame.Vector2(-15, -10), EXPLOSIVE_COLOR, "shrapnel", 30)
        # Synergy: Thermite
        if "Thermite" in self.active_synergies and (bullet["dmg_type"] == "ELEMENTAL" or _hive):
            existing = next((burn for burn in self.burn_effects if burn["enemy"] == target), None)
            if existing: existing["timer"] = 180
            else:
                self.burn_effects.append({"enemy": target, "timer": 180, "tick": 0})
                self.syn_float("BURN!", target.pos + pygame.Vector2(15, -10), ELEMENTAL_COLOR, "burn", 45)
        return True

    def handle_events(self, event):
        # --- Game Theory overlay inputs ---
        if self.gambit_selection_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_gambit_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._resolve_gambit(self.gambit_options[_ci]); return
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_gambit_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._gambit_cursor = _ci; break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._gambit_cursor = (self._gambit_cursor - 1) % len(self.gambit_options)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._gambit_cursor = (self._gambit_cursor + 1) % len(self.gambit_options)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._resolve_gambit(self.gambit_options[self._gambit_cursor])
                elif event.key == pygame.K_1:
                    self._resolve_gambit("RAISE")
                elif event.key == pygame.K_2:
                    self._resolve_gambit("BANK")
                elif event.key == pygame.K_3:
                    self._resolve_gambit("ALL IN")
            return
        if self.wager_selection_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_wager_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._resolve_wager(self._wager_keys[_ci]); return
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_wager_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._wager_cursor = _ci; break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._wager_cursor = (self._wager_cursor - 1) % len(self._wager_keys)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._wager_cursor = (self._wager_cursor + 1) % len(self._wager_keys)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._resolve_wager(self._wager_keys[self._wager_cursor])
                elif event.key == pygame.K_1:
                    self._resolve_wager("pass")
                elif event.key == pygame.K_2:
                    self._resolve_wager("bold")
                elif event.key == pygame.K_3:
                    self._resolve_wager("reckless")
                elif event.key == pygame.K_4:
                    self._resolve_wager("legendary")
                elif event.key == pygame.K_ESCAPE:
                    self._resolve_wager("pass")
            return
        if self.field_req_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_fr_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._buy_field_req(self._field_req_items[_ci]); return
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_fr_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._field_req_cursor = _ci; break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._field_req_cursor = (self._field_req_cursor - 1) % len(self._field_req_items)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._field_req_cursor = (self._field_req_cursor + 1) % len(self._field_req_items)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._buy_field_req(self._field_req_items[self._field_req_cursor])
                elif event.key == pygame.K_ESCAPE:
                    self.field_req_active = False
                elif event.key == pygame.K_1 and len(self._field_req_items) >= 1:
                    self._buy_field_req(self._field_req_items[0])
                elif event.key == pygame.K_2 and len(self._field_req_items) >= 2:
                    self._buy_field_req(self._field_req_items[1])
                elif event.key == pygame.K_3 and len(self._field_req_items) >= 3:
                    self._buy_field_req(self._field_req_items[2])
                elif event.key == pygame.K_4 and len(self._field_req_items) >= 4:
                    self._buy_field_req(self._field_req_items[3])
                elif event.key == pygame.K_5 and len(self._field_req_items) >= 5:
                    self._buy_field_req(self._field_req_items[4])
            return
        if self.black_market_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_bm_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._resolve_black_market(self._bm_crates[_ci]); return
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_bm_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._bm_cursor = _ci; break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._bm_cursor = (self._bm_cursor - 1) % len(self._bm_crates)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._bm_cursor = (self._bm_cursor + 1) % len(self._bm_crates)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._resolve_black_market(self._bm_crates[self._bm_cursor])
                elif event.key == pygame.K_ESCAPE:
                    self.black_market_active = False
                elif event.key == pygame.K_1 and len(self._bm_crates) >= 1:
                    self._resolve_black_market(self._bm_crates[0])
                elif event.key == pygame.K_2 and len(self._bm_crates) >= 2:
                    self._resolve_black_market(self._bm_crates[1])
                elif event.key == pygame.K_3 and len(self._bm_crates) >= 3:
                    self._resolve_black_market(self._bm_crates[2])
                elif event.key == pygame.K_4 and len(self._bm_crates) >= 4:
                    self._resolve_black_market(self._bm_crates[3])
            return
        if self.merc_encounter_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_merc_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._resolve_merc_encounter(self.merc_encounter_options[_ci]); return
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_merc_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._merc_cursor = _ci; break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._merc_cursor = (self._merc_cursor - 1) % len(self.merc_encounter_options)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._merc_cursor = (self._merc_cursor + 1) % len(self.merc_encounter_options)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._resolve_merc_encounter(self.merc_encounter_options[self._merc_cursor])
                elif event.key == pygame.K_1:
                    self._resolve_merc_encounter("ALLY")
                elif event.key == pygame.K_2:
                    self._resolve_merc_encounter("AMBUSH")
                elif event.key == pygame.K_3:
                    self._resolve_merc_encounter("IGNORE")
                elif event.key == pygame.K_ESCAPE:
                    self._resolve_merc_encounter("IGNORE")
            return
        # --- Dimensional Rift overlay ---
        if self._rift_active:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    _idx = event.key - pygame.K_1
                    if _idx < len(self._rift_options):
                        _rk = self._rift_options[_idx]
                        _rift = DIMENSIONAL_RIFTS[_rk]
                        self._rift_active = False
                        self._rift_selection = _rk
                        self._rift_effects = dict(_rift.get("effects", {}))
                        self._rift_reward_mult = _rift.get("reward_mult", 1.0)
                        self._rift_chaos_timer = 0
                        self._rift_phase_timer = 0
                        # Apply rift env tint
                        _rift_tint = self._rift_effects.get("env_tint")
                        if _rift_tint:
                            self._forced_env = None  # rift overrides environment
                            self._env_tint = _rift_tint
                        # Skip explore — go straight to next wave
                        self.wave_phase = "combat"
                        self.current_wave += 1
                        self.explore_timer = 0
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 30), "vel": pygame.Vector2(0, -2), "text": f"ENTERING {_rift['name'].upper()}", "life": 120, "color": _rift["color"], "_dmg": 20})
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 10), "vel": pygame.Vector2(0, -1.5), "text": f"{_rift['reward_mult']}x REWARDS", "life": 90, "color": (255, 215, 0), "_dmg": 15})
                        self.screen_shake = 12
                elif event.key in (pygame.K_4, pygame.K_ESCAPE):  # Stay in normal space
                    self._rift_active = False
                    self._rift_selection = None
                    self._rift_effects = {}
                    self._rift_reward_mult = 1.0
                    self._rift_setup_explore = True  # trigger explore event setup
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    self._rift_cursor = (self._rift_cursor - 1) % len(self._rift_options)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._rift_cursor = (self._rift_cursor + 1) % len(self._rift_options)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_rift_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        if _ci < len(self._rift_options):
                            # Simulate pressing the corresponding key
                            _rk = self._rift_options[_ci]
                            _rift = DIMENSIONAL_RIFTS[_rk]
                            self._rift_active = False
                            self._rift_selection = _rk
                            self._rift_effects = dict(_rift.get("effects", {}))
                            self._rift_reward_mult = _rift.get("reward_mult", 1.0)
                            self._rift_chaos_timer = 0
                            self._rift_phase_timer = 0
                            _rift_tint = self._rift_effects.get("env_tint")
                            if _rift_tint:
                                self._forced_env = None
                                self._env_tint = _rift_tint
                            self.wave_phase = "combat"
                            self.current_wave += 1
                            self.explore_timer = 0
                            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 30), "vel": pygame.Vector2(0, -2), "text": f"ENTERING {_rift['name'].upper()}", "life": 120, "color": _rift["color"], "_dmg": 20})
                            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 10), "vel": pygame.Vector2(0, -1.5), "text": f"{_rift['reward_mult']}x REWARDS", "life": 90, "color": (255, 215, 0), "_dmg": 15})
                            self.screen_shake = 12
                        break
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_rift_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._rift_cursor = _ci; break
            return
        # --- Pirate loot popup ---
        if self._pirate_loot_active:
            if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
                self._pirate_loot_active = False
            return
        # --- Pirate negotiation overlay ---
        if self._pirate_negotiate_active:
            self._handle_pirate_negotiate_event(event)
            return
        # --- Wandering Trader shop overlay ---
        if self._trader_shop_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_trader_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._buy_trader_item(_ci); return
            if event.type == pygame.MOUSEMOTION:
                mx, my = self.app.mouse_pos()
                for _ci, _cr in enumerate(getattr(self, '_trader_card_rects', [])):
                    if _cr.collidepoint(mx, my):
                        self._trader_shop_cursor = _ci; break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._trader_shop_cursor = (self._trader_shop_cursor - 1) % len(self._trader_shop_items)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._trader_shop_cursor = (self._trader_shop_cursor + 1) % len(self._trader_shop_items)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._buy_trader_item(self._trader_shop_cursor)
                elif event.key == pygame.K_ESCAPE:
                    self._trader_shop_active = False
                    if self._trader_ref:
                        self._trader_ref.shopped = True
                elif event.key == pygame.K_1 and len(self._trader_shop_items) >= 1:
                    self._buy_trader_item(0)
                elif event.key == pygame.K_2 and len(self._trader_shop_items) >= 2:
                    self._buy_trader_item(1)
                elif event.key == pygame.K_3 and len(self._trader_shop_items) >= 3:
                    self._buy_trader_item(2)
            return
        # --- Curse selection overlay input ---
        if self.curse_selection_active:
            self._handle_curse_event(event)
            return
        # --- Perk selection overlay input ---
        if self.perk_selection_active:
            self._handle_perk_event(event)
            return
        # --- Mouse / Touch support ---
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            # Pause button (top-right corner)
            if self._pause_btn_rect and self._pause_btn_rect.collidepoint(mx, my):
                self.paused = not self.paused; return
            # Pause overlay buttons
            if self.paused:
                # Controls overlay takes priority when visible
                if self._show_controls:
                    if self._controls_back_rect and self._controls_back_rect.collidepoint(mx, my):
                        self._show_controls = False
                    return  # Block all clicks while controls shown
                if self._resume_btn_rect and self._resume_btn_rect.collidepoint(mx, my):
                    self.paused = False; return
                if self._quit_btn_rect and self._quit_btn_rect.collidepoint(mx, my):
                    self._save_ai_data(); self.app.save_game(); self.app.change_state("MENU"); return
                if self._controls_btn_rect and self._controls_btn_rect.collidepoint(mx, my):
                    self._show_controls = True; return
                if getattr(self, '_ai_toggle_btn_rect', None) and self._ai_toggle_btn_rect.collidepoint(mx, my):
                    self._ai_disabled = not self._ai_disabled; return
                return  # Block other clicks while paused
            # Bottom HUD: Weapon slot clicks
            for _si, _sr in self._weapon_slot_rects.items():
                if _sr.collidepoint(mx, my):
                    if _si == 0 or (_si <= self.weapon_slot_count and self.ammo.get(_si, 0) > 0):
                        self.current_slot = _si
                    return
            # --- Action button clicks (right of weapons) ---
            if self._shield_btn_rect and self._shield_btn_rect.collidepoint(mx, my):
                if self.inventory.get("shield", 0) > 0 and self.shield_timer <= 0:
                    self.inventory["shield"] -= 1
                    _sdur = int(SHIELD_DURATION_BASE * getattr(self, '_shield_dur_mult', 1.0))
                    self.shield_timer = max(self.shield_timer, _sdur)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "SHIELD CHARGE!", "life": 60, "color": SHIELD_COLOR})
                    self.screen_flash = 4; self.flash_color = SHIELD_COLOR
                return
            if self._hp_btn_rect and self._hp_btn_rect.collidepoint(mx, my):
                if self.inventory.get("health", 0) > 0:
                    self.inventory["health"] -= 1
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "RATION +1 HP", "life": 60, "color": (0,255,100)})
                    self.screen_flash = 4; self.flash_color = (0,255,100)
                return
            if self._ammo_btn_rect and self._ammo_btn_rect.collidepoint(mx, my):
                if self.inventory.get("ammo", 0) > 0:
                    self.inventory["ammo"] -= 1
                    _max_ammo = 100 + self.app.save_data["perm_levels"]["ammo"] * 20 + int(self.r_bonus.get("ammo_bonus", 0))
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(_max_ammo, self.ammo.get(s, 0) + 30)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "AMMO REFILL +30", "life": 60, "color": AMMO_COLOR})
                    self.screen_flash = 4; self.flash_color = AMMO_COLOR
                return
            if self._pwr_btn_rect and self._pwr_btn_rect.collidepoint(mx, my):
                if self.inventory.get("power", 0) > 0:
                    self.inventory["power"] -= 1
                    self.power_boost_timer = max(self.power_boost_timer, 600)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE! 2x DMG", "life": 60, "color": (255,100,50), "_dmg": 12})
                    self.screen_flash = 6; self.flash_color = (255,100,50)
                return
            if self._ult_btn_rect and self._ult_btn_rect.collidepoint(mx, my):
                if self.ult_meter >= self.max_ult:
                    self._activate_ultimate()
                return
            # --- Dash button click (left of weapons) ---
            if self._dash_btn_rect and self._dash_btn_rect.collidepoint(mx, my):
                if self.dash_cooldown <= 0:
                    # Match keyboard dash logic (K_LSHIFT) exactly
                    _dash_dir = self.player_vel.normalize() if self.player_vel.length() > 0.5 else pygame.Vector2(0, -1)
                    _vt = "Void Thrusters" in self.equipped_devices
                    _vt_mult = (1.75 if self.perk_reinforced else 1.5) if _vt else 1.0
                    _dash_range = 150 * _vt_mult * (1.0 + self._at_dash_enhance)
                    _start_p = pygame.Vector2(self.player_pos)
                    self.player_pos += _dash_dir * _dash_range
                    self.player_pos.x = max(20, min(WIDTH - 20, self.player_pos.x))
                    self.player_pos.y = max(20, min(HEIGHT - 20, self.player_pos.y))
                    _base_dash_cd = max(20, 120 - self.app.save_data["perm_levels"]["dash"] * 15 - CHASSIS[self.app.save_data["current_chassis"]]["dash"])
                    _cd_mult = (0.7 if self.perk_reinforced else 0.8) if _vt else 1.0
                    _rdc = self.r_bonus.get("dash_cooldown", 0)
                    if _rdc != 0: _cd_mult *= (1.0 + _rdc)
                    _cd_mult *= (1.0 - self._at_dash_enhance)
                    self.dash_cooldown = max(15, int(_base_dash_cd * _cd_mult))
                    self.i_frames = 20
                    if self.perk_shadow_strike: self.shadow_strike_ready = True
                    self.lightning_lines.append({"pts": [_start_p, pygame.Vector2(self.player_pos)], "life": 15, "color": OVERDRIVE_COLOR})
                    if "Engine Trail" in self.active_synergies:
                        self.bullets.append({"pos": _start_p, "dir": pygame.Vector2(0,0), "spd": 0, "dmg": 1, "dmg_type": "ELEMENTAL", "life": 120, "color": ELEMENTAL_COLOR})
                    self.objective_stats["dashes"] = self.objective_stats.get("dashes", 0) + 1
                return
            # Auto-fire toggle button
            if self._autofire_btn_rect and self._autofire_btn_rect.collidepoint(mx, my):
                self._autofire_on = not self._autofire_on; return
            # --- Deployable device button clicks ---
            _deploy_click_map = {
                "_deploy_btn_missile": "Missile Battery",
                "_deploy_btn_tesla": "Tesla Pylon",
                "_deploy_btn_shield": "Shield Drone",
                "_deploy_btn_flame": "Flame Sentry",
            }
            for _btn_attr, _dname in _deploy_click_map.items():
                _drect = getattr(self, _btn_attr, None)
                if _drect and _drect.collidepoint(mx, my):
                    if _dname in self.equipped_devices and self._deploy_charges.get(_dname, 0) > 0:
                        _already = any(t.get("type_name") == _dname for t in self._deployed_turrets)
                        if not _already:
                            _dconf_map = {
                                "Missile Battery": {"type": "missile_battery", "timer": 360, "fire_rate": 90,
                                    "dmg": 4.0, "aoe": 60, "radius": 350, "color": (255, 80, 40), "dmg_type": "EXPLOSIVE"},
                                "Tesla Pylon": {"type": "tesla_pylon", "timer": 300, "fire_rate": 45,
                                    "dmg": 2.0, "chain_count": 3, "radius": 250, "color": (100, 180, 255), "dmg_type": "ENERGY"},
                                "Shield Drone": {"type": "shield_drone", "timer": 480,
                                    "orbit_angle": 0.0, "shield_cd": 0, "shield_recharge": 180, "color": (80, 220, 255)},
                                "Flame Sentry": {"type": "flame_sentry", "timer": 300, "fire_rate": 60,
                                    "pool_dur": 150, "pool_rad": 35, "pool_dmg": 0.6, "radius": 200, "color": (255, 120, 30), "dmg_type": "ELEMENTAL"},
                            }
                            _dconf = _dconf_map[_dname]
                            _td = dict(_dconf)
                            _td["pos"] = pygame.Vector2(self.player_pos)
                            _td["fire_cd"] = 0
                            _td["type_name"] = _dname
                            _td["max_timer"] = _dconf["timer"]
                            self._deployed_turrets.append(_td)
                            self._deploy_charges[_dname] = 0
                            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30),
                                "vel": pygame.Vector2(0, -2), "text": f"{_dname.upper()} DEPLOYED!", "life": 60, "color": _dconf["color"]})
                            self.screen_flash = 3; self.flash_color = _dconf["color"]
                    return
            # --- Merc squad button clicks (individual per type) ---
            for _mt, _md in self._merc_squads.items():
                _merc_rect = getattr(self, f'_merc_btn_{_mt}', None)
                if _merc_rect and _merc_rect.collidepoint(mx, my):
                    if _md["available"] and not _md["deployed"] and self.wave_phase == "combat":
                        _sq_stats = MERC_STATS.get(_mt, {})
                        _sq_count = _sq_stats.get("count", 2)
                        _sq_color = _sq_stats.get("color", (255, 200, 100))
                        for _mi in range(_sq_count):
                            _mx2 = self.player_pos.x + random.uniform(-60, 60)
                            _my2 = self.player_pos.y + random.uniform(40, 80)
                            _ms2 = MercSquadShip((_mx2, _my2), _mt, index=_mi)
                            self.ally_ships.append(_ms2)
                            self._merc_ships.append(_ms2)
                            _md["ships"].append(_ms2)
                        _md["available"] = False
                        _md["deployed"] = True
                        _sq_name = MERC_DISPLAY_NAMES.get(_mt, "MERCS")
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 40),
                            "vel": pygame.Vector2(0, -2), "text": f"{_sq_name} DEPLOYED!", "life": 80, "color": _sq_color, "_dmg": 12})
                        self.screen_flash = 5; self.flash_color = _sq_color
                    return
            # Touch-to-move: tap on game area starts virtual joystick
            if my < HEIGHT - 80:  # Above bottom HUD bar
                self._touch_move = True
                self._touch_move_origin = pygame.Vector2(mx, my)
                self._touch_press_time = pygame.time.get_ticks()
                self._touch_firing = False  # Long press activates later
                return
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._touch_move = False; self._touch_move_origin = None; self._touch_firing = False
        elif event.type == pygame.MOUSEMOTION:
            if self._touch_move and self._touch_move_origin:
                mx, my = self.app.mouse_pos()
                self._touch_move_origin = pygame.Vector2(mx, my)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self._show_controls:
                    self._show_controls = False  # Close controls overlay first
                elif self.paused:
                    self.paused = False
                else:
                    self.paused = True
                return
            if self.paused:
                if event.key == pygame.K_q:
                    self._save_ai_data(); self.app.save_game(); self.app.change_state("MENU")
                elif event.key == pygame.K_RETURN:
                    self.paused = False
                elif event.key == pygame.K_a:
                    self._ai_disabled = not self._ai_disabled
                return
            if event.key == pygame.K_1: self.current_slot = 0
            elif event.key == pygame.K_2 and 1 <= self.weapon_slot_count and self.ammo.get(1, 0) > 0: self.current_slot = 1
            elif event.key == pygame.K_3 and 2 <= self.weapon_slot_count and self.ammo.get(2, 0) > 0: self.current_slot = 2
            elif event.key == pygame.K_4 and 3 <= self.weapon_slot_count and self.ammo.get(3, 0) > 0: self.current_slot = 3
            elif event.key == pygame.K_5 and 4 <= self.weapon_slot_count and self.ammo.get(4, 0) > 0: self.current_slot = 4
            elif event.key == pygame.K_6 and 5 <= self.weapon_slot_count and self.ammo.get(5, 0) > 0: self.current_slot = 5
            # Inventory consumables (F1-F4)
            elif event.key == pygame.K_F1 and self.inventory.get("health", 0) > 0:
                self.inventory["health"] -= 1
                self.current_health = min(self.max_health, self.current_health + 1)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "RATION +1 HP", "life": 60, "color": (0,255,100)})
                self.screen_flash = 4; self.flash_color = (0,255,100)
            elif event.key == pygame.K_F2 and self.inventory.get("shield", 0) > 0:
                self.inventory["shield"] -= 1
                _sdur = int(SHIELD_DURATION_BASE * getattr(self, '_shield_dur_mult', 1.0))
                self.shield_timer = max(self.shield_timer, _sdur)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "SHIELD CHARGE!", "life": 60, "color": SHIELD_COLOR})
                self.screen_flash = 4; self.flash_color = SHIELD_COLOR
            elif event.key == pygame.K_F3 and self.inventory.get("ammo", 0) > 0:
                self.inventory["ammo"] -= 1
                _max_ammo = 100 + self.app.save_data["perm_levels"]["ammo"] * 20 + int(self.r_bonus.get("ammo_bonus", 0))
                for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(_max_ammo, self.ammo.get(s, 0) + 30)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "AMMO REFILL +30", "life": 60, "color": AMMO_COLOR})
                self.screen_flash = 4; self.flash_color = AMMO_COLOR
            elif event.key == pygame.K_F4 and self.inventory.get("power", 0) > 0:
                self.inventory["power"] -= 1
                self.power_boost_timer = max(self.power_boost_timer, 600)  # 10s 2x damage
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE! 2x DMG", "life": 60, "color": (255,100,50), "_dmg": 12})
                self.screen_flash = 6; self.flash_color = (255,100,50)
            # [Q] Superpower activation (super hulls) OR Shield activation
            elif event.key == pygame.K_q:
                if self._is_super_hull and self._sp_cooldown <= 0 and self._sp_active_timer <= 0:
                    self._activate_superpower()
                elif self.inventory.get("shield", 0) > 0 and self.shield_timer <= 0:
                    self.inventory["shield"] -= 1
                    _sdur = int(SHIELD_DURATION_BASE * getattr(self, '_shield_dur_mult', 1.0))
                    self.shield_timer = max(self.shield_timer, _sdur)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "SHIELD CHARGE!", "life": 60, "color": SHIELD_COLOR})
                    self.screen_flash = 4; self.flash_color = SHIELD_COLOR
            # [E] HP Ration
            elif event.key == pygame.K_e and self.inventory.get("health", 0) > 0:
                self.inventory["health"] -= 1
                self.current_health = min(self.max_health, self.current_health + 1)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "RATION +1 HP", "life": 60, "color": (0,255,100)})
                self.screen_flash = 4; self.flash_color = (0,255,100)
            # [Z/X/C/V] Deploy individual devices — each on its own key
            elif event.key in (pygame.K_z, pygame.K_x, pygame.K_c, pygame.K_v):
                _deploy_key_map = {
                    pygame.K_z: ("Missile Battery", {"type": "missile_battery", "timer": 360, "fire_rate": 90,
                        "dmg": 4.0, "aoe": 60, "radius": 350, "color": (255, 80, 40), "dmg_type": "EXPLOSIVE"}),
                    pygame.K_x: ("Tesla Pylon", {"type": "tesla_pylon", "timer": 300, "fire_rate": 45,
                        "dmg": 2.0, "chain_count": 3, "radius": 250, "color": (100, 180, 255), "dmg_type": "ENERGY"}),
                    pygame.K_c: ("Shield Drone", {"type": "shield_drone", "timer": 480,
                        "orbit_angle": 0.0, "shield_cd": 0, "shield_recharge": 180, "color": (80, 220, 255)}),
                    pygame.K_v: ("Flame Sentry", {"type": "flame_sentry", "timer": 300, "fire_rate": 60,
                        "pool_dur": 150, "pool_rad": 35, "pool_dmg": 0.6, "radius": 200, "color": (255, 120, 30), "dmg_type": "ELEMENTAL"}),
                }
                _dname, _dconf = _deploy_key_map[event.key]
                if _dname in self.equipped_devices and self._deploy_charges.get(_dname, 0) > 0:
                    _already = any(t.get("type_name") == _dname for t in self._deployed_turrets)
                    if not _already:
                        _td = dict(_dconf)
                        _td["pos"] = pygame.Vector2(self.player_pos)
                        _td["fire_cd"] = 0
                        _td["type_name"] = _dname
                        _td["max_timer"] = _dconf["timer"]
                        self._deployed_turrets.append(_td)
                        self._deploy_charges[_dname] = 0
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30),
                            "vel": pygame.Vector2(0, -2), "text": f"{_dname.upper()} DEPLOYED!", "life": 60, "color": _dconf["color"]})
                        self.screen_flash = 3; self.flash_color = _dconf["color"]
            # [F5-F9] Call mercenary squads (each type has its own key)
            elif event.key in (pygame.K_F5, pygame.K_F6, pygame.K_F7, pygame.K_F8, pygame.K_F9) and self.wave_phase == "combat":
                _merc_key_map = {pygame.K_F5: "strike", pygame.K_F6: "heavy", pygame.K_F7: "bomber",
                                 pygame.K_F8: "sniper", pygame.K_F9: "swarm"}
                _sq_type = _merc_key_map.get(event.key)
                _sq_data = self._merc_squads.get(_sq_type)
                if _sq_data and _sq_data["available"] and not _sq_data["deployed"]:
                    _sq_stats = MERC_STATS.get(_sq_type, {})
                    _sq_count = _sq_stats.get("count", 2)
                    _sq_color = _sq_stats.get("color", (255, 200, 100))
                    for _mi in range(_sq_count):
                        _mx = self.player_pos.x + random.uniform(-60, 60)
                        _my = self.player_pos.y + random.uniform(40, 80)
                        _ms = MercSquadShip((_mx, _my), _sq_type, index=_mi)
                        self.ally_ships.append(_ms)
                        self._merc_ships.append(_ms)
                        _sq_data["ships"].append(_ms)
                    _sq_data["available"] = False
                    _sq_data["deployed"] = True
                    _sq_name = MERC_DISPLAY_NAMES.get(_sq_type, "MERCS")
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 40),
                        "vel": pygame.Vector2(0, -2), "text": f"{_sq_name} DEPLOYED!", "life": 80, "color": _sq_color, "_dmg": 12})
                    self.screen_flash = 5; self.flash_color = _sq_color
            # [R] Ammo refill (duplicate of F3)
            elif event.key == pygame.K_r and self.inventory.get("ammo", 0) > 0:
                self.inventory["ammo"] -= 1
                _max_ammo = 100 + self.app.save_data["perm_levels"]["ammo"] * 20 + int(self.r_bonus.get("ammo_bonus", 0))
                for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(_max_ammo, self.ammo.get(s, 0) + 30)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "AMMO REFILL +30", "life": 60, "color": AMMO_COLOR})
                self.screen_flash = 4; self.flash_color = AMMO_COLOR
            # [T] Power surge (duplicate of F4)
            elif event.key == pygame.K_t and self.inventory.get("power", 0) > 0:
                self.inventory["power"] -= 1
                self.power_boost_timer = max(self.power_boost_timer, 600)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE! 2x DMG", "life": 60, "color": (255,100,50), "_dmg": 12})
                self.screen_flash = 6; self.flash_color = (255,100,50)
            # [Y] Ultimate activation
            elif event.key == pygame.K_y and self.ult_meter >= self.max_ult:
                self._activate_ultimate()

        if event.type == SPAWN_EVENT and not self.boss_spawned and self.wave_phase == "combat" and not self.paused:
            # Hazard waves: spawn fast asteroids/debris instead of enemies
            if self.wave_type == "hazard":
                hcfg = HAZARD_WAVE_CONFIG
                if self.hazard_timer < hcfg["duration"]:
                    for _ in range(random.randint(1, 3)):
                        a = Asteroid()
                        a.vel *= hcfg["speed_mult"]; a.pos.x = random.randint(50, WIDTH - 50)
                        self.asteroids.append(a)
                    if random.random() < hcfg.get("debris_chance", 0.3):
                        for _ in range(random.randint(2, 4)):
                            a = Asteroid(); a.vel *= hcfg["speed_mult"] * 1.3; a.radius = random.randint(6, 12)
                            a.health = 1; a.max_health = 1; a.pos.x = random.randint(30, WIDTH - 30)
                            self.asteroids.append(a)
            elif self.spawned_this_wave < self.enemies_to_spawn and self._current_enemy_budget() < ENEMY_SIZE_BUDGET and len(self.enemies) < MAX_ACTIVE_ENEMIES:
                wt_data = WAVE_TYPES.get(self.wave_type, WAVE_TYPES["standard"])
                weight_dict = wt_data["weights"]
                # Filter to types unlocked by current wave
                available_pairs = [(k, w) for k, w in weight_dict.items() if ENEMY_TYPES.get(k, {}).get("unlock_wave", 999) <= self.current_wave]
                if not available_pairs: available_pairs = [("scout", 1)]
                # Adaptive spawn: boost enemies that counter player's dominant damage type
                _counter_mult = 1.0
                for _cw_thresh, _cw_mult in COUNTER_WEIGHT_SCALE:
                    if self.current_wave <= _cw_thresh:
                        _counter_mult = _cw_mult; break
                if _counter_mult > 1.0:
                    available_pairs = [(k, w * _counter_mult if ENEMY_TYPES.get(k, {}).get("armor") == self._counter_armor else w) for k, w in available_pairs]
                types_list, wts_list = zip(*available_pairs)
                squad_size = min(random.randint(1, 3), self.enemies_to_spawn - self.spawned_this_wave)
                base_x = random.randint(100, WIDTH - 100)
                # Formation spawning: V-formation (30%), line (20%), scattered (50%)
                _form_roll = random.random()
                _formation = "v" if _form_roll < 0.3 and squad_size >= 3 else ("line" if _form_roll < 0.5 and squad_size >= 2 else "scatter")
                _cur_budget = self._current_enemy_budget()
                for i in range(squad_size):
                    if _formation == "v":
                        x = base_x + (i - squad_size // 2) * 50
                        _spawn_y = -10 - abs(i - squad_size // 2) * 25
                    elif _formation == "line":
                        x = base_x + (i - squad_size // 2) * 60
                        _spawn_y = random.randint(-30, -10)
                    else:
                        x = base_x + random.randint(-80, 80)
                        _spawn_y = random.randint(-40, -10)
                    chosen_type = random.choices(types_list, weights=wts_list)[0]
                    # Budget gate: check if this enemy would exceed budget
                    _et_data = ENEMY_TYPES.get(chosen_type, {})
                    _test_r = _et_data.get("radius", 10)
                    _test_cost = ENEMY_SIZE_DEFAULT_COST
                    for _thresh, _cost in ENEMY_SIZE_THRESHOLDS:
                        if _test_r <= _thresh: _test_cost = _cost; break
                    if _cur_budget + _test_cost > ENEMY_SIZE_BUDGET: break
                    is_elite = self.current_wave >= 4 and random.random() < ELITE_CHANCE
                    if self._rift_effects.get("all_elite"): is_elite = True
                    e = Enemy((x, _spawn_y), self.diff_mult, self.current_wave, enemy_type=chosen_type, is_elite=is_elite)
                    if self.wave_modifier == "double_speed": e.max_speed *= 1.4
                    elif self.wave_modifier == "shield_all" and e.armor == "UNARMORED": e.armor = "SHIELDED"
                    elif self.wave_modifier == "dense": e.health = max(1, int(e.health * 0.7)); e.max_health = e.health
                    elif self.wave_modifier == "enraged": pass  # handled in collision
                    elif self.wave_modifier == "armored_up": e.health = int(e.health * 1.5); e.max_health = e.health
                    elif self.wave_modifier == "glass_enemies":
                        e.health = max(1, int(e.health * 0.5)); e.max_health = e.health; e.max_speed *= 1.6
                    elif self.wave_modifier == "cloaked_spawn":
                        e._cloaked = True; e._cloak_alpha = 0
                    # Dimensional Rift spawn effects
                    if self._rift_effects.get("enemy_hp_mult"):
                        e.health = max(1, int(e.health * self._rift_effects["enemy_hp_mult"])); e.max_health = e.health
                    if self._rift_effects.get("enemy_speed_mult"):
                        e.max_speed *= self._rift_effects["enemy_speed_mult"]
                    # Wave type HP/count multiplier (swarm_rush)
                    _wt_data = WAVE_TYPES.get(self.wave_type, {})
                    if _wt_data.get("hp_mult"):
                        e.health = max(1, int(e.health * _wt_data["hp_mult"])); e.max_health = e.health
                    # Escalation: elite affixes at wave 20+
                    if is_elite and self.current_wave >= ESCALATION_AFFIX_WAVE:
                        e.elite_affix = random.choice(ELITE_AFFIXES)
                        if e.elite_affix == "shielded": e._affix_shield_timer = 180  # 3 seconds
                    # Escalation: enemy adaptation at wave 25+
                    if self.current_wave >= ESCALATION_ADAPT_WAVE and self._wave_adapted:
                        _top_type = max(self._wave_dmg_counts, key=self._wave_dmg_counts.get)
                        _cur_res = ENEMY_RESISTANCES.get(e.armor, {}).get(_top_type, 1.0)
                        e._adapted_resist = {_top_type: max(0.1, _cur_res * 0.5)}
                    # AI Director: scale enemy HP and report spawn
                    _dir_hp = 1.0 if self._ai_disabled else self.ai_director.hp_mult
                    if _dir_hp != 1.0:
                        e.health = max(1, int(e.health * _dir_hp))
                        e.max_health = e.health
                    if not self._ai_disabled:
                        self.ai_director.report_enemy_spawned()
                    e._spawn_frame = self._frame_ticks
                    self.enemies.append(e); self.spawned_this_wave += 1; _cur_budget += e.slot_cost
                if random.random() < 0.08 * (1.0 if self._ai_disabled else self.ai_director.pickup_mult): self.pickups.append(Pickup((random.randint(50, WIDTH-50), -20)))
                if random.random() < 0.03 and len(self.space_mines) < 4: self.space_mines.append(SpaceMine())
                if random.random() < 0.02 and len(self.gravity_wells) < 2 and self.current_wave >= 3: self.gravity_wells.append(GravityWell())

    # PLACEHOLDER: update and draw methods follow
    def update(self):
        if self.paused: return
        self._frame_ticks = pygame.time.get_ticks()
        # --- Dialog overlays freeze all gameplay ---
        if self.curse_selection_active:
            self._update_curse_selection()
            return
        if self.perk_selection_active:
            self._update_perk_selection()
            return
        if self._pirate_negotiate_active: return
        if self._pirate_loot_active: return
        if self._trader_shop_active: return
        if self.field_req_active: return
        if self.black_market_active: return
        if self.merc_encounter_active: return
        if self.gambit_selection_active: return
        if self.wager_selection_active: return
        if self._rift_active: return
        self._update_impl()

    def _update_impl(self):
        # Safety net: if any overlay is active, do NOT run game logic
        # (primary guards are in update(), but subclasses may call _update_impl directly)
        if (self._rift_active or self._pirate_loot_active or self._pirate_negotiate_active
                or self._trader_shop_active or self.field_req_active or self.black_market_active
                or self.merc_encounter_active or self.gambit_selection_active
                or self.wager_selection_active):
            return
        # Cached target list — built once per frame, reused everywhere
        self._all_targets = self._all_targets
        # AI frame counter (increments once per update, not tied to ms clock)
        self._ai_frame_counter += 1
        # AI system updates — skipped when player disables AI
        if not self._ai_disabled:
            # Feed player position and context to AI tracker
            self.ai_system.update(self.player_pos, WIDTH, HEIGHT)
            self.ai_system.tracker.set_threat_density(len(self.enemies) + len(self.bosses))
            _wave_prog = min(self.spawned_this_wave / max(self.enemies_to_spawn, 1), 1.0)
            self.ai_system.tracker.set_wave_progress(_wave_prog)
            # AI Director: monitor performance and adjust difficulty
            self.ai_director.update()
            # Sync director aim multiplier to AI system
            self.ai_system.director_aim_mult = self.ai_director.aim_mult
            # Sample player state every 60 frames (~1 second) for director trend analysis
            if self._ai_frame_counter % 60 == 0:
                self.ai_director.sample_player_state(
                    self.current_health, self.max_health, self.combo_mult)
        keys = pygame.key.get_pressed()
        _spd_bonus = self.app.save_data["perm_levels"]["speed"] * 0.4 + CHASSIS[self.app.save_data["current_chassis"]]["speed"] * 0.5
        if "Ember Drive" in self.equipped_devices: _spd_bonus += 1.0 * (1.5 if self.perk_reinforced else 1.0)
        _spd_bonus += self.r_bonus.get("speed", 0) * 5  # Research speed bonus
        _spd_bonus += self._equip_speed_bonus  # Equipment: Overclock Module
        _max_spd = 8.0 + _spd_bonus
        # Run perk: Overclock +15% speed
        if "overclock" in self.run_perks: _max_spd *= 1.15
        # Field Requisition: Thruster Overclock
        if self._field_speed_boost != 1.0: _max_spd *= self._field_speed_boost
        # Super Hull: Juggernaut Kinetic Overdrive speed boost
        if self._sp_active_timer > 0 and self.app.save_data["current_chassis"] == "Juggernaut":
            _max_spd *= 2.0
        # Curse: Glass Cannon HP cap
        if self.active_curse and self.active_curse.get("hp_cap"):
            self.current_health = min(self.current_health, self.active_curse["hp_cap"])
        move = pygame.Vector2(0, 0); self.thrusting = False
        if keys[pygame.K_w] or keys[pygame.K_UP]: move.y -= 1; self.thrusting = True
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: move.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: move.x += 1
        # Touch-to-move: move toward finger position
        if self._touch_move and self._touch_move_origin and move.length() == 0:
            _touch_delta = self._touch_move_origin - self.player_pos
            if _touch_delta.length() > 30:  # Dead zone
                move = _touch_delta.normalize()
                self.thrusting = True
        if move.length() > 0: move = move.normalize()
        accel = 1.4 if self.thrusting else 1.1
        self.player_vel += move * accel; self.player_vel *= SHIP_DRAG
        if self.recoil_offset.length() > 0.1: self.recoil_offset *= RECOIL_DECAY_FACTOR
        else: self.recoil_offset.update(0, 0)
        if self.player_vel.length() > _max_spd: self.player_vel = self.player_vel.normalize() * _max_spd
        self.player_pos += self.player_vel
        self.app.move_dir = self.player_vel if self.player_vel.length() > 0.1 else pygame.Vector2(0, 0)
        _bank_target = -15.0 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else (15.0 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0.0)
        self.bank_angle += (_bank_target - self.bank_angle) * 0.12
        rear = self.player_pos + pygame.Vector2(0, 14)
        _count = 2 if self.thrusting else 1; _spd_range = (3, 6) if self.thrusting else (1, 2)
        _col_hi = random.randint(120, 200) if self.thrusting else random.randint(40, 80)
        for _ in range(_count):
            spread = pygame.Vector2(random.uniform(-1.5, 1.5), random.uniform(-0.5, 0.5))
            self.particles.append([pygame.Vector2(rear), pygame.Vector2(0, random.uniform(*_spd_range)) + spread, random.randint(5, 10), (255, _col_hi, 20)])
        if keys[pygame.K_LSHIFT] and self.dash_cooldown <= 0:
            _dash_dir = self.player_vel.normalize() if self.player_vel.length() > 0.5 else pygame.Vector2(0, -1)
            _vt = "Void Thrusters" in self.equipped_devices
            _vt_mult = (1.75 if self.perk_reinforced else 1.5) if _vt else 1.0
            _dash_range = 150 * _vt_mult * (1.0 + self._at_dash_enhance)
            start_p = pygame.Vector2(self.player_pos); self.player_pos += _dash_dir * _dash_range; self.player_vel = _dash_dir * _max_spd
            _base_dash_cd = max(20, 120 - (self.app.save_data["perm_levels"]["dash"] * 15) - CHASSIS[self.app.save_data["current_chassis"]]["dash"])
            _cd_mult = (0.7 if self.perk_reinforced else 0.8) if _vt else 1.0
            _rdc = self.r_bonus.get("dash_cooldown", 0)  # negative value = faster
            if _rdc != 0: _cd_mult *= (1.0 + _rdc)
            _cd_mult *= (1.0 - self._at_dash_enhance)  # Marauder Engine reduces cooldown
            self.dash_cooldown = max(15, int(_base_dash_cd * _cd_mult))
            self.i_frames = 20
            if self.perk_shadow_strike: self.shadow_strike_ready = True
            self.lightning_lines.append({"pts": [start_p, pygame.Vector2(self.player_pos)], "life": 15, "color": OVERDRIVE_COLOR})
            if "Engine Trail" in self.active_synergies:
                self.bullets.append({"pos": start_p, "dir": pygame.Vector2(0,0), "spd": 0, "dmg": 1, "dmg_type": "ELEMENTAL", "life": 120, "color": ELEMENTAL_COLOR})
                self.syn_float("TRAIL!", start_p + pygame.Vector2(0, 10), (255,200,50), "trail", 30)
            for e in self.enemies[:]:
                if e.pos.distance_to(self.player_pos) < 60:
                    e.health -= 5; e.hit_timer = 5; self.objective_stats["dash_kills"] = self.objective_stats.get("dash_kills", 0) + 1
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": "SLICE -5", "life": 45, "color": CLR.CYAN})
            for b in self.bosses[:]:
                if b.pos.distance_to(self.player_pos) < 80:
                    b.health -= 5; b.hit_timer = 5
                    self.floating_texts.append({"pos": pygame.Vector2(b.pos), "vel": pygame.Vector2(0, -2), "text": "SLICE -5", "life": 45, "color": CLR.CYAN})
        # Soft boundary: spring force push-back instead of hard clamp
        _margin = 15
        if self.player_pos.x < _margin:
            self.player_vel.x += (_margin - self.player_pos.x) * SHIP_BOUNDARY_SPRING
        elif self.player_pos.x > WIDTH - _margin:
            self.player_vel.x += (WIDTH - _margin - self.player_pos.x) * SHIP_BOUNDARY_SPRING
        if self.player_pos.y < _margin:
            self.player_vel.y += (_margin - self.player_pos.y) * SHIP_BOUNDARY_SPRING
        elif self.player_pos.y > HEIGHT - _margin:
            self.player_vel.y += (HEIGHT - _margin - self.player_pos.y) * SHIP_BOUNDARY_SPRING
        # Hard limit to prevent escaping entirely
        self.player_pos.x = max(-10, min(WIDTH + 10, self.player_pos.x))
        self.player_pos.y = max(-10, min(HEIGHT + 10, self.player_pos.y))
        # Timers
        if self.shoot_cooldown > 0: self.shoot_cooldown -= 1
        if self.dash_cooldown > 0: self.dash_cooldown -= 1
        if self._drain_cd > 0: self._drain_cd -= 1
        if self.i_frames > 0: self.i_frames -= 1
        if self.screen_shake > 0: self.screen_shake -= 1
        if self.ult_active_timer > 0: self.ult_active_timer -= 1
        self._update_superpower()
        if self.shield_timer > 0: self.shield_timer -= 1
        if self.screen_flash > 0: self.screen_flash -= 1
        if self.obj_splash_timer > 0: self.obj_splash_timer -= 1
        if self.env_splash_timer > 0: self.env_splash_timer -= 1
        # Supply: Radar Sweep timer
        if self._supply_radar_timer > 0: self._supply_radar_timer -= 1
        # Supply: Decoy Drone timer + movement
        if self._supply_decoy_timer > 0:
            self._supply_decoy_timer -= 1
            if self._supply_decoy_pos:
                _dt = pygame.time.get_ticks() * 0.001
                self._supply_decoy_pos.x = self.player_pos.x + math.sin(_dt * 2.0) * 120
                self._supply_decoy_pos.y = self.player_pos.y - 80 + math.cos(_dt * 1.5) * 40
            if self._supply_decoy_timer <= 0:
                self._supply_decoy_pos = None
        if self.wave_announce_timer > 0:
            self.wave_announce_timer -= 1
            if self.wave_announce_timer == 0 and not self._research_summary_triggered and self._research_count > 0:
                self._research_summary_timer = 180  # 3 seconds
                self._research_summary_triggered = True
                # Show start item grants as floating text
                for _si_name in getattr(self, '_research_start_items', []):
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + random.randint(-40, 40), self.player_pos.y - 40),
                        "vel": pygame.Vector2(0, -1.5), "text": f"RESEARCH: +1 {_si_name}", "life": 75, "color": (206, 147, 216)})
        if self._research_summary_timer > 0: self._research_summary_timer -= 1
        if self._research_proc_cd > 0: self._research_proc_cd -= 1
        if self.cloak_timer > 0: self.cloak_timer -= 1
        # Bastion perk: auto-regen shield charge every 20s
        if self.perk_bastion:
            self.bastion_timer += 1
            if self.bastion_timer >= 1200:
                self.bastion_timer = 0; self.shield_timer = max(self.shield_timer, int(SHIELD_DURATION_BASE * getattr(self, '_shield_dur_mult', 1.0)))
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30), "vel": pygame.Vector2(0, -2), "text": "BASTION SHIELD", "life": 45, "color": SHIELD_COLOR})
        _alive_p = []
        for p in self.particles:
            p[2] -= 1; p[0] += p[1]
            if p[2] > 0: _alive_p.append(p)
        self.particles = _alive_p
        _alive_l = []
        for l in self.lightning_lines:
            l["life"] -= 1
            if l["life"] > 0: _alive_l.append(l)
        self.lightning_lines = _alive_l
        _alive_ft = []
        for ft in self.floating_texts:
            ft["life"] -= 1; ft["pos"] += ft["vel"]
            if ft["life"] > 0: _alive_ft.append(ft)
        self.floating_texts = _alive_ft
        # Sentinel auto-regen
        if self.app.save_data["current_chassis"] == "Sentinel" and not self.hardlight_active:
            self.regen_timer += 1
            if self.regen_timer >= 600:
                self.hardlight_active = True; self.regen_timer = 0
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "SHIELD REGEN", "life": 45, "color": SHIELD_COLOR})
        if "Nanobots" in self.active_synergies:
            self.nanobot_timer = getattr(self, "nanobot_timer", 0) + 1
            if self.nanobot_timer >= 3600:
                self.current_health = min(self.max_health, self.current_health + 1); self.nanobot_timer = 0
                self.syn_float("NANOBOTS +1", self.player_pos + pygame.Vector2(0, -20), (100,255,100), "nano", 60)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "+1 REGEN", "life": 45, "color": HEALTH_COLOR})
        # Auto-Repair perk (permanent upgrade)
        _regen_lvl = self.app.save_data["perm_levels"].get("regen", 0)
        if _regen_lvl > 0:
            self.perm_regen_timer = getattr(self, "perm_regen_timer", 0) + 1
            if self.perm_regen_timer >= 2700:  # 45 seconds
                self.perm_regen_timer = 0
                if self.current_health < self.max_health:
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "AUTO-REPAIR +1", "life": 45, "color": (100,255,200)})
        # Adrenaline Rush decay
        if hasattr(self, "adrenaline_decay"):
            self.adrenaline_decay = max(0, self.adrenaline_decay - 1)
            if self.adrenaline_decay <= 0: self.adrenaline_kills = 0
        if hasattr(self, "adrenaline_timer"):
            self.adrenaline_timer = max(0, self.adrenaline_timer - 1)
        # Burn DoT + Acid Pools
        for burn in self.burn_effects[:]:
            if burn.get("pool"):
                # Ground pool: area damage at fixed position (acid, napalm, synergy)
                burn["timer"] -= 1; burn["tick"] = burn.get("tick", 0) + 1
                _pool_rad = burn.get("pool_rad", 40)
                _pool_type = burn.get("pool_color", "acid")
                if burn["tick"] >= 30:
                    burn["tick"] = 0
                    pool_pos = burn["pos"]; _pr2 = _pool_rad * _pool_rad
                    for e in self._all_targets:
                        _ddx = e.pos.x - pool_pos.x; _ddy = e.pos.y - pool_pos.y
                        if _ddx * _ddx + _ddy * _ddy < _pr2:
                            e.health -= burn["dmg"]; e.hit_timer = 3
                            _pool_label = "NAPALM" if _pool_type == "fire" else "ACID"
                            _pool_col = (255, 100, 30) if _pool_type == "fire" else ELEMENTAL_COLOR
                            self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": _pool_label, "life": 20, "color": _pool_col})
                            # Napalm pools also apply burn DOT
                            if _pool_type == "fire":
                                _existing_burn = next((be for be in self.burn_effects if not be.get("pool") and be.get("enemy") == e), None)
                                if not _existing_burn:
                                    self.burn_effects.append({"enemy": e, "timer": 90, "tick": 0})
                if burn["timer"] <= 0: self.burn_effects.remove(burn)
                continue
            if burn["enemy"] not in self.enemies and burn["enemy"] not in self.bosses: self.burn_effects.remove(burn); continue
            burn["timer"] -= 1; burn["tick"] += 1
            if burn["tick"] >= 30:
                burn["enemy"].health -= 0.5; burn["enemy"].hit_timer = 3; burn["tick"] = 0
                self.floating_texts.append({"pos": pygame.Vector2(burn["enemy"].pos), "vel": pygame.Vector2(0, -2), "text": "BURN", "life": 20, "color": ELEMENTAL_COLOR})
            if burn["timer"] <= 0: self.burn_effects.remove(burn)
        # --- Deployed Turrets (Gatling w38 + Missile Battery + Tesla Pylon + Shield Drone + Flame Sentry) ---
        for _turret in self._deployed_turrets[:]:
            _turret["timer"] -= 1
            if _turret["timer"] <= 0:
                self._deployed_turrets.remove(_turret)
                _tn = _turret.get("type_name", "TURRET")
                self.floating_texts.append({"pos": pygame.Vector2(_turret["pos"]), "vel": pygame.Vector2(0, -2),
                    "text": f"{_tn.upper()} EXPIRED" if _tn != "TURRET" else "TURRET EXPIRED", "life": 40, "color": _turret.get("color", (180, 160, 120))})
                # Restore deploy charge for device types
                if _tn in self._deploy_charges:
                    self._deploy_charges[_tn] = 1
                continue
            _t_type = _turret.get("type", "gatling")
            _turret["fire_cd"] = max(0, _turret.get("fire_cd", 0) - 1)
            _all_targets = self._all_targets

            if _t_type == "gatling":
                # Original Gatling Turret behavior
                if _turret["fire_cd"] <= 0:
                    _tp = _turret["pos"]; _tr2 = _turret["radius"] ** 2
                    _t_targ = None; _t_best_d2 = _tr2
                    for e in _all_targets:
                        _ddx = e.pos.x - _tp.x; _ddy = e.pos.y - _tp.y
                        _d2 = _ddx * _ddx + _ddy * _ddy
                        if _d2 < _t_best_d2:
                            _t_best_d2 = _d2; _t_targ = e
                    if _t_targ:
                        _t_dir = (_t_targ.pos - _turret["pos"])
                        if _t_dir.length() > 0:
                            _t_dir = _t_dir.normalize()
                            _t_d = _t_dir.rotate(random.uniform(-5, 5))
                            self.bullets.append({"pos": pygame.Vector2(_turret["pos"]), "dir": _t_d, "dmg": _turret["dmg"],
                                "spd": _turret["spd"], "dmg_type": _turret["dmg_type"], "color": _turret["color"],
                                "bounces": 0, "pierce": 0, "aoe": 0, "homing": False, "life": 40, "w_id": 38})
                            _turret["fire_cd"] = _turret["fire_rate"]

            elif _t_type == "missile_battery":
                # Fires slow homing missiles with AoE
                if _turret["fire_cd"] <= 0:
                    _tp = _turret["pos"]; _tr2 = _turret["radius"] ** 2
                    _t_targ = None; _t_best_d2 = _tr2
                    for e in _all_targets:
                        _ddx = e.pos.x - _tp.x; _ddy = e.pos.y - _tp.y
                        _d2 = _ddx * _ddx + _ddy * _ddy
                        if _d2 < _t_best_d2:
                            _t_best_d2 = _d2; _t_targ = e
                    if _t_targ:
                        _t_dir = (_t_targ.pos - _turret["pos"])
                        if _t_dir.length() > 0:
                            _t_dir = _t_dir.normalize()
                            self.bullets.append({"pos": pygame.Vector2(_turret["pos"]), "dir": _t_dir,
                                "dmg": _turret["dmg"], "spd": 4.0, "dmg_type": _turret["dmg_type"],
                                "color": _turret["color"], "bounces": 0, "pierce": 0,
                                "aoe": _turret.get("aoe", 60), "homing": True, "life": 90, "w_id": -10})
                            _turret["fire_cd"] = _turret["fire_rate"]

            elif _t_type == "tesla_pylon":
                # Chain lightning — direct damage to N enemies, no bullet
                if _turret["fire_cd"] <= 0:
                    _tp = _turret["pos"]; _tr2 = _turret["radius"] ** 2
                    _t_targets = []
                    for e in _all_targets:
                        _ddx = e.pos.x - _tp.x; _ddy = e.pos.y - _tp.y
                        _d2 = _ddx * _ddx + _ddy * _ddy
                        if _d2 < _tr2:
                            _t_targets.append((_d2, e))
                    if _t_targets:
                        _t_targets.sort(key=lambda x: x[0])
                        _t_targets = [e for _, e in _t_targets]
                        _chain_n = _turret.get("chain_count", 3)
                        _chain_hit = _t_targets[:_chain_n]
                        _turret["_chain_targets"] = [(pygame.Vector2(e.pos), e) for e in _chain_hit]
                        _turret["_chain_flash"] = 8  # visual flash frames
                        for _ce in _chain_hit:
                            _ce.health -= _turret["dmg"]; _ce.hit_timer = 5
                            self.floating_texts.append({"pos": pygame.Vector2(_ce.pos),
                                "vel": pygame.Vector2(random.uniform(-1, 1), -2),
                                "text": f"{_turret['dmg']:.1f}", "life": 25, "color": _turret["color"], "_dmg": _turret["dmg"]})
                        _turret["fire_cd"] = _turret["fire_rate"]
                # Decay chain flash
                if _turret.get("_chain_flash", 0) > 0:
                    _turret["_chain_flash"] -= 1

            elif _t_type == "shield_drone":
                # Orbit player and block enemy bullets
                _turret["orbit_angle"] = _turret.get("orbit_angle", 0.0) + 0.04
                _turret["pos"] = self.player_pos + pygame.Vector2(
                    math.cos(_turret["orbit_angle"]) * 50,
                    math.sin(_turret["orbit_angle"]) * 50)
                _turret["shield_cd"] = max(0, _turret.get("shield_cd", 0) - 1)
                if _turret["shield_cd"] <= 0:
                    # Check for enemy bullets near player
                    for _eb in self.enemy_bullets:
                        if _eb.get("_dead"):
                            continue
                        if _eb["pos"].distance_to(self.player_pos) < 35:
                            _eb["_dead"] = True
                            _turret["shield_cd"] = _turret.get("shield_recharge", 180)
                            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos),
                                "vel": pygame.Vector2(0, -2), "text": "BLOCKED!", "life": 30, "color": (80, 220, 255)})
                            self.screen_flash = 2; self.flash_color = (80, 220, 255)
                            # Spawn small particle burst
                            for _ in range(5):
                                self.particles.append([pygame.Vector2(_eb["pos"]),
                                    pygame.Vector2(random.uniform(-3, 3), random.uniform(-3, 3)),
                                    random.randint(10, 20), (80, 220, 255)])
                            break

            elif _t_type == "flame_sentry":
                # Create fire pools at enemy positions
                if _turret["fire_cd"] <= 0:
                    _tp = _turret["pos"]; _tr2 = _turret["radius"] ** 2
                    _t_targ = None; _t_best_d2 = _tr2
                    for e in _all_targets:
                        _ddx = e.pos.x - _tp.x; _ddy = e.pos.y - _tp.y
                        _d2 = _ddx * _ddx + _ddy * _ddy
                        if _d2 < _t_best_d2:
                            _t_best_d2 = _d2; _t_targ = e
                    if _t_targ:
                        self.burn_effects.append({
                            "pool": True, "pos": pygame.Vector2(_t_targ.pos),
                            "timer": _turret.get("pool_dur", 150), "tick": 0,
                            "pool_color": "fire", "pool_rad": _turret.get("pool_rad", 35),
                            "dmg": _turret.get("pool_dmg", 0.6)})
                        _turret["fire_cd"] = _turret["fire_rate"]
        # --- Confused Enemy Update (Glitch Shot w30) ---
        for _ce in self.enemies:
            if hasattr(_ce, '_confused') and _ce._confused > 0:
                _ce._confused -= 1
                # Confused enemies fire at nearby allies every 20 frames
                if _ce._confused % 20 == 0:
                    _cpx, _cpy = _ce.pos.x, _ce.pos.y
                    _conf_targ = None; _conf_best = 40000  # 200*200
                    for oe in self.enemies:
                        if oe is _ce or getattr(oe, '_confused', 0) > 0: continue
                        _ddx = oe.pos.x - _cpx; _ddy = oe.pos.y - _cpy
                        _d2 = _ddx * _ddx + _ddy * _ddy
                        if _d2 < _conf_best:
                            _conf_best = _d2; _conf_targ = oe
                    if _conf_targ:
                        _conf_dir = (_conf_targ.pos - _ce.pos)
                        if _conf_dir.length() > 0:
                            _conf_dir = _conf_dir.normalize()
                            _conf_dmg = max(1, getattr(_ce, 'contact_dmg', 1))
                            # Friendly-fire bullet — goes into player bullets so it hits enemies
                            self.bullets.append({"pos": pygame.Vector2(_ce.pos), "dir": _conf_dir, "dmg": _conf_dmg,
                                "spd": 10, "dmg_type": "ENERGY", "color": (150, 200, 255),
                                "bounces": 0, "pierce": 0, "aoe": 0, "homing": False, "life": 30, "w_id": 30})
        # --- Dimensional Rift combat effects ---
        if self._rift_selection and self.wave_phase == "combat":
            _reff = self._rift_effects
            # Inferno Core: burn all entities every 60 frames
            if _reff.get("burn_all"):
                if self._frame_ticks % 60 < 2:
                    for _be in self._all_targets:
                        _be.health -= 1; _be.hit_timer = 3
                    # Player also takes 0.5 burn per tick (respects i-frames)
                    if self.i_frames <= 0 and not self.hardlight_active:
                        pass  # environmental damage, not direct — skip player burn
            # Temporal Rift: halve enemy speed each frame (clamp)
            if _reff.get("enemy_speed_mult"):
                _spd_m = _reff["enemy_speed_mult"]
                for _te in self.enemies:
                    _base_spd = ENEMY_TYPES.get(_te.type, {}).get("speed", 2)
                    _te.max_speed = _base_spd * _spd_m * self.diff_mult
            # Phantom Zone: toggle enemy visibility every 90 frames
            if _reff.get("enemies_phase"):
                self._rift_phase_timer += 1
                _phase_cycle = self._rift_phase_timer % 180
                for _pe in self.enemies:
                    _pe._rift_phased = _phase_cycle > 90  # invisible half the time
            # Gravity Maelstrom: pull everything toward center
            if _reff.get("gravity_center"):
                _gc = self._rift_gravity_center
                for _ge in self._all_targets:
                    _gd = _gc - _ge.pos
                    if _gd.length() > 30:
                        _ge.pos += _gd.normalize() * 0.4
                # Also pull player gently
                _gpd = _gc - self.player_pos
                if _gpd.length() > 30:
                    self.player_vel += _gpd.normalize() * 0.15
                # Pull asteroids too
                for _ga in self.asteroids:
                    _gad = _gc - _ga.pos
                    if _gad.length() > 30:
                        _ga.vel += _gad.normalize() * 0.02
            # Void Pocket: erratic enemy movement
            if _reff.get("zero_gravity"):
                for _ve in self.enemies:
                    _ve.pos += pygame.Vector2(random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5))
                for _va in self.asteroids:
                    _va.vel += pygame.Vector2(random.uniform(-0.01, 0.01), random.uniform(-0.01, 0.01))
            # Chaos Dimension: rotate wave modifier every 480 frames (8 seconds)
            if _reff.get("chaos_modifiers"):
                self._rift_chaos_timer += 1
                if self._rift_chaos_timer % 480 == 0:
                    _prev_mod = self.wave_modifier
                    self.wave_modifier = random.choice([k for k in WAVE_MODIFIERS.keys() if k not in ("none", _prev_mod)])
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 80), "vel": pygame.Vector2(0, -1), "text": f"CHAOS: {WAVE_MODIFIERS[self.wave_modifier].get('label', self.wave_modifier).upper()}", "life": 90, "color": (255, 50, 255), "_dmg": 15})
                    self.screen_shake = 5
        # --- Random Mid-Wave Events ---
        if (self.wave_phase == "combat" and self.current_wave >= RANDOM_WAVE_EVENT_MIN_WAVE
            and not self.boss_spawned):
            self._random_event_cooldown = max(0, self._random_event_cooldown - 1)
            # Power surge countdown
            if self._power_surge_timer > 0:
                self._power_surge_timer -= 1
                if self._power_surge_timer <= 0:
                    self._power_surge_mult = 1.0
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE ENDED", "life": 60, "color": (150, 200, 255), "_dmg": 10})
            # Random event trigger
            if self._random_event_cooldown <= 0 and random.random() < RANDOM_WAVE_EVENT_CHANCE:
                _evt_key = random.choice(list(RANDOM_WAVE_EVENTS.keys()))
                _evt = RANDOM_WAVE_EVENTS[_evt_key]
                self._random_event_cooldown = RANDOM_WAVE_EVENT_COOLDOWN
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, 60), "vel": pygame.Vector2(0, -1.5), "text": _evt["name"], "life": 120, "color": _evt["color"], "_dmg": 16})
                self.screen_shake = 8
                if _evt_key == "asteroid_shower":
                    for _ in range(15):
                        self.asteroids.append(Asteroid())
                elif _evt_key == "supply_drop":
                    for _ in range(5):
                        self.pickups.append(Pickup((random.randint(80, WIDTH - 80), random.randint(-100, -20))))
                elif _evt_key == "reinforcements":
                    for _ in range(min(6, max(2, self.current_wave // 3))):
                        _re = Enemy((random.randint(50, WIDTH - 50), random.randint(-100, -20)), self.diff_mult, self.current_wave)
                        self.enemies.append(_re)
                        self.enemies_to_spawn += 1
                elif _evt_key == "solar_pulse":
                    for _se in self._all_targets:
                        _se.health -= 3; _se.hit_timer = 5
                    self.screen_flash = 8; self.flash_color = (255, 200, 50)
                elif _evt_key == "power_surge":
                    self._power_surge_timer = 300  # 5 seconds
                    self._power_surge_mult = 2.0
                elif _evt_key == "gravity_anomaly":
                    # Pull all enemies toward a random point
                    _gp = pygame.Vector2(random.randint(100, WIDTH - 100), random.randint(100, HEIGHT - 100))
                    for _ge in self.enemies:
                        _gvd = _gp - _ge.pos
                        if _gvd.length() > 20:
                            _ge.pos += _gvd.normalize() * min(50, _gvd.length() * 0.3)
                    for _ga in self.asteroids:
                        _gad = _gp - _ga.pos
                        if _gad.length() > 20:
                            _ga.vel += _gad.normalize() * 0.5
        # Scrap drops
        magnet_range = 100 + (self.app.save_data["perm_levels"].get("magnet", 0) * 40) + int(self.r_bonus.get("pickup_range", 0) * 40) + int(self._equip_pickup_range)
        if "Scrap Magnet" in self.equipped_devices: magnet_range = int(magnet_range * (3.0 if self.perk_reinforced else 2.0))
        # Run modifier: scavenger magnet boost
        for _rm_key in self._run_mods:
            _rm = RUN_MODIFIERS.get(_rm_key, {})
            if "magnet_mult" in _rm: magnet_range = int(magnet_range * _rm["magnet_mult"])
        # Run perk: Scavenger +50% magnet range
        if "scavenger" in self.run_perks: magnet_range = int(magnet_range * 1.5)
        # Rex copilot: Lucky Magnet — double pickup range
        _has_rex = self.copilot.name == "Rex" or (self.copilot2 and self.copilot2.name == "Rex")
        if _has_rex: magnet_range = int(magnet_range * 2.0)
        for drop in self.scrap_drops[:]:
            drop["life"] -= 1; diff = self.player_pos - drop["pos"]; dist = diff.length()
            if dist < magnet_range and dist > 0: drop["vel"] = drop["vel"].lerp(diff.normalize() * 6, 0.15)
            drop["vel"] *= SCRAP_DROP_DRAG; drop["pos"] += drop["vel"]
            if dist < 15 or drop["life"] <= 0:
                if dist < 15:
                    _scrap_val = drop["value"]
                    _scrap_mult = 1.0 + self._equip_scrap_mult + self._supply_scrap_mult
                    if _scrap_mult > 1.0:
                        _scrap_val = int(_scrap_val * _scrap_mult)
                    self.app.save_data["scraps"] += _scrap_val; self.objective_stats["scraps_collected"] = self.objective_stats.get("scraps_collected", 0) + _scrap_val
                    self._run_scraps += _scrap_val
                    dc = drop.get("color", SCRAP_COLOR)
                    dn = drop.get("name", "Scrap")
                    self.floating_texts.append({"pos": pygame.Vector2(drop["pos"]), "vel": pygame.Vector2(0, -2), "text": f"{dn.upper()} +{_scrap_val} SCRAPS", "life": 50, "color": dc, "_dmg": 5})
                self.scrap_drops.remove(drop)
        # Celestial drops
        for cd in self.celestial_drops[:]:
            cd.update(); diff = self.player_pos - cd.pos; dist = diff.length()
            if dist < magnet_range and dist > 0: cd.vel = cd.vel.lerp(diff.normalize() * 5, 0.12)
            if dist < 18:
                _mat_count = 1
                # Dimensional Rift material multiplier
                _rift_mat_m = self._rift_effects.get("mat_mult", 1.0)
                if _rift_mat_m > 1.0:
                    _mat_count = int(_rift_mat_m)
                inv = self.app.save_data["celestial_inventory"]; inv[cd.material] = inv.get(cd.material, 0) + _mat_count
                self.objective_stats["mats_collected"] = self.objective_stats.get("mats_collected", 0) + _mat_count
                if self.mission_active and self.mission_type == "materials":
                    self.mission_data["materials_collected"] += 1
                self.floating_texts.append({"pos": pygame.Vector2(cd.pos), "vel": pygame.Vector2(0, -2), "text": f"+1 {cd.material.upper()}", "life": 50, "color": cd.color, "_dmg": 6})
                self.celestial_drops.remove(cd)
            elif cd.is_expired(): self.celestial_drops.remove(cd)
        # Lost elements
        for le in self.lost_elements[:]:
            le.update(); diff = self.player_pos - le.pos; dist = diff.length()
            if dist < magnet_range and dist > 0: le.vel = le.vel.lerp(diff.normalize() * 5, 0.12)
            if dist < 20:
                self.app.save_data["lost_elements"] = self.app.save_data.get("lost_elements", 0) + 1
                self.floating_texts.append({"pos": pygame.Vector2(le.pos), "vel": pygame.Vector2(0, -2), "text": "+1 LOST ELEMENT", "life": 60, "color": (255, 230, 150)})
                self.lost_elements.remove(le)
            elif le.is_expired(): self.lost_elements.remove(le)
        if self.dynamic_tension < 1.0: self.dynamic_tension = min(1.0, self.dynamic_tension + 0.0002)
        # Asteroids (density affected by wave environment)
        self.asteroid_timer += 1
        ast_max = AST_EXPLORE_MAX if self.wave_phase == "explore" else AST_COMBAT_MAX
        ast_interval = AST_EXPLORE_INTERVAL if self.wave_phase == "explore" else AST_COMBAT_INTERVAL
        ast_chance = AST_EXPLORE_CHANCE if self.wave_phase == "explore" else AST_COMBAT_CHANCE
        if self.mission_active and self.mission_type == "asteroids":
            ast_max = 12; ast_chance = 0.10; ast_interval = 40
        if self._env_ast_density != 1.0:
            ast_max = int(ast_max * self._env_ast_density)
            ast_chance *= self._env_ast_density
        if self.asteroid_timer > ast_interval and len(self.asteroids) < ast_max:
            if random.random() < ast_chance: self.asteroids.append(Asteroid()); self.asteroid_timer = 0
        self.derelict_timer += 1
        der_interval = DERELICT_EXPLORE_INTERVAL if self.wave_phase == "explore" else DERELICT_COMBAT_INTERVAL
        _der_max = 1
        if self.mission_active and self.mission_type == "discover":
            der_interval = 100 if self.wave_phase == "explore" else 300; _der_max = 3
        if self.derelict_timer > der_interval and len(self.derelicts) < _der_max:
            if random.random() < 0.01: self.derelicts.append(Derelict()); self.derelict_timer = 0
        if self.drill_active > 0: self.drill_active -= 1
        # Magnet rocks modifier: asteroids home toward player
        if self.wave_modifier == "magnet_rocks":
            for _ast in self.asteroids:
                _ast_diff = self.player_pos - _ast.pos
                _ast_dist = _ast_diff.length()
                if _ast_dist > 20 and _ast_dist < 400:
                    _ast.vel += _ast_diff.normalize() * 0.03
        for ast in self.asteroids[:]:
            ast.update()
            if ast.is_offscreen(): self.asteroids.remove(ast); continue
            dist_to_player = ast.pos.distance_to(self.player_pos)
            # Asteroid Drill: contact mining within 50px radius
            if self.drill_active > 0 and dist_to_player < ast.radius + 50 and not getattr(ast, 'indestructible', False):
                is_evolved = 39 in self.app.save_data.get("evolved_weapons", [])
                drill_mult = 5.0 if is_evolved else 3.0
                w_lvl = self.app.save_data.get("weapon_levels", {}).get("39", 0)
                drill_dmg = (1.0 + w_lvl * WEAPON_LEVEL_DMG_BONUS) * drill_mult
                if self.power_boost_timer > 0: drill_dmg *= 2.0
                ast.health -= drill_dmg; ast.hit_timer = 3
                # Visual sparks
                for _ in range(2):
                    ang = random.uniform(0, 360)
                    self.particles.append([pygame.Vector2(ast.pos), pygame.Vector2(random.uniform(-2,2), random.uniform(-2,2)), 12, (255, 200, 80)])
                # Bonus material chance on each drill tick
                if is_evolved and random.random() < 0.005 and ast.material_pool:
                    mat = random.choice(ast.material_pool)
                    self.celestial_drops.append(CelestialDrop(ast.pos, mat))
            elif dist_to_player < ast.radius + 12 and self.i_frames <= 0:
                self.damage_player()
                # Elastic collision impulse between player and asteroid
                _normal = (self.player_pos - ast.pos)
                if _normal.length() > 0:
                    _normal = _normal.normalize()
                    # Separation: push apart regardless of velocity
                    _overlap = (ast.radius + 12) - dist_to_player
                    if _overlap > 0:
                        self.player_pos += _normal * (_overlap * 0.6)
                        ast.pos -= _normal * (_overlap * 0.4)
                    # Impulse: only if approaching, clamped so asteroids don't fly away
                    _rel_vel = self.player_vel - ast.vel
                    _sep = _rel_vel.dot(_normal)
                    if _sep < 0:
                        _j = -(1 + RESTITUTION_AST_PLAYER) * _sep / (1.0 / PLAYER_MASS + 1.0 / ast.mass)
                        self.player_vel += _normal * (_j / PLAYER_MASS)
                        _ast_kick = _normal * (_j / ast.mass)
                        if _ast_kick.length() > 0.5:
                            _ast_kick.scale_to_length(0.5)
                        ast.vel -= _ast_kick
                    self.player_vel *= SHIP_COLLISION_DRAG
                    # Collision sparks at contact point
                    _cp = (self.player_pos + ast.pos) * 0.5
                    _sc = (min(255,(PLAYER_COLOR[0]+ast.color[0])//2), min(255,(PLAYER_COLOR[1]+ast.color[1])//2), min(255,(PLAYER_COLOR[2]+ast.color[2])//2))
                    for _ in range(random.randint(4, 8)):
                        _sv = _normal.rotate(random.uniform(-90, 90)) * random.uniform(2, 5)
                        self.particles.append([pygame.Vector2(_cp), _sv, random.randint(8, 18), _sc])
                self.screen_shake = max(6, int(ast.mass * 0.8))
                self.shake_dir = (self.player_pos - ast.pos).normalize() if (self.player_pos - ast.pos).length() > 0 else pygame.Vector2(0, -1)
                self.screen_flash = 3; self.flash_color = ast.color
            for b in self.bullets[:]:
                if b.get("_dead"): continue
                if ast.pos.distance_to(b["pos"]) < ast.radius:
                    if getattr(ast, 'indestructible', False):
                        # Bounce bullet off crystal barrier
                        b["dir"] = -b["dir"]; ast.hit_timer = 3
                        self.particles.append([pygame.Vector2(b["pos"]), pygame.Vector2(random.uniform(-2,2), random.uniform(-2,2)), 15, (100, 220, 255)])
                        continue
                    ast.health -= b["dmg"]; ast.hit_timer = 5
                    # Mass-based bullet impact on asteroid (clamped to feel weighty)
                    _b_spd = b.get("spd", 12)
                    _momentum = BULLET_MASS * _b_spd * (1.0 + b["dmg"] * 0.05) / ast.mass
                    _momentum = min(_momentum, 0.4)
                    ast.vel += b["dir"] * _momentum
                    ast.rot_speed += random.uniform(-0.2, 0.2) * _momentum
                    # Impact sparks at bullet hit point
                    for _ in range(random.randint(2, 3)):
                        _sv = (-b["dir"]).rotate(random.uniform(-60, 60)) * random.uniform(1.5, 4)
                        self.particles.append([pygame.Vector2(b["pos"]), _sv, random.randint(5, 10), b["color"]])
                    if b.get("pierce", 0) > 0: b["pierce"] -= 1
                    else:
                        if b.get("aoe", 0) > 0: self.create_explosion(b["pos"].x, b["pos"].y, radius=b["aoe"])
                        b["_dead"] = True
                    if ast.health <= 0:
                        # Explore objective: clear_asteroids
                        self._advance_explore_objective("clear_asteroids")
                        if self.mission_active and self.mission_type == "asteroids":
                            self.mission_data["asteroids_mined"] += 1
                        self.create_explosion(ast.pos.x, ast.pos.y, 10, ast.color)
                        sal = self.pick_salvage_type(ast.value)
                        self.scrap_drops.append({"pos": pygame.Vector2(ast.pos), "vel": pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1)), "value": sal["value"], "life": 600, "color": sal["color"], "name": sal["name"], "symbol": sal["symbol"]})
                        mat = ast.get_material_drop()
                        _mf = self.app.save_data["perm_levels"].get("mat_find", 0) * 0.15 + self._equip_mat_drop
                        if not mat and _mf > 0 and random.random() < _mf and ast.material_pool:
                            mat = random.choice(ast.material_pool)
                        if mat:
                            self.celestial_drops.append(CelestialDrop(ast.pos, mat))
                            _md = self.app.save_data["perm_levels"].get("multi_drop", 0)
                            if _md > 0 and random.random() < _md * 0.10:
                                self.celestial_drops.append(CelestialDrop(ast.pos + pygame.Vector2(random.uniform(-10,10), random.uniform(-10,10)), mat))
                                self.floating_texts.append({"pos": pygame.Vector2(ast.pos), "vel": pygame.Vector2(0,-2), "text": "DOUBLE!", "life": 30, "color": (255,255,100)})
                        if ast.size == "large":
                            for _ in range(2): self.asteroids.append(Asteroid(ast.pos + pygame.Vector2(random.uniform(-20,20), random.uniform(-20,20)), "medium", ast.asteroid_type, parent_vel=ast.vel))
                        elif ast.size == "medium":
                            for _ in range(2): self.asteroids.append(Asteroid(ast.pos + pygame.Vector2(random.uniform(-10,10), random.uniform(-10,10)), "small", ast.asteroid_type, parent_vel=ast.vel))
                        if ast in self.asteroids: self.asteroids.remove(ast)
                    break
        # Asteroid-asteroid collisions (elastic, conserves momentum)
        for i in range(len(self.asteroids)):
            for j in range(i + 1, len(self.asteroids)):
                a1, a2 = self.asteroids[i], self.asteroids[j]
                _d = a1.pos.distance_to(a2.pos)
                _min_d = a1.radius + a2.radius
                if _d < _min_d and _d > 0:
                    _n = (a2.pos - a1.pos).normalize()
                    _rel = a1.vel - a2.vel
                    _sep = _rel.dot(_n)
                    # Separate overlapping bodies proportional to mass
                    _overlap = _min_d - _d
                    _total_m = a1.mass + a2.mass
                    a1.pos -= _n * (_overlap * a2.mass / _total_m)
                    a2.pos += _n * (_overlap * a1.mass / _total_m)
                    # Only apply impulse if approaching (not already separating)
                    if _sep > 0:
                        _j = -(1 + RESTITUTION_AST_AST) * _sep / (1.0 / a1.mass + 1.0 / a2.mass)
                        a1.vel += _n * (_j / a1.mass)
                        a2.vel -= _n * (_j / a2.mass)
                        _spin = _sep * 0.15
                        a1.rot_speed += _spin / a1.mass
                        a2.rot_speed -= _spin / a2.mass
                        # Collision sparks at contact midpoint
                        _mid = (a1.pos + a2.pos) * 0.5
                        _sc = (min(255,(a1.color[0]+a2.color[0])//2), min(255,(a1.color[1]+a2.color[1])//2), min(255,(a1.color[2]+a2.color[2])//2))
                        for _ in range(int(min(6, _sep * 2))):
                            _sv = pygame.Vector2(_n.y, -_n.x) * random.uniform(-3, 3) + pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1))
                            self.particles.append([pygame.Vector2(_mid), _sv, random.randint(6, 14), _sc])
        # Asteroid-enemy collisions (elastic bounce + damage)
        for ast in self.asteroids:
            for e in self.enemies:
                _d = ast.pos.distance_to(e.pos)
                _min_d = ast.radius + e.radius
                if _d < _min_d and _d > 0:
                    _n = (e.pos - ast.pos).normalize()
                    _rel = ast.vel - e.vel
                    _e_mass = ENEMY_MASS_BASE * (2.0 if e.is_elite else 1.0)
                    _sep = _rel.dot(_n)
                    # Separate overlapping bodies
                    _overlap = _min_d - _d
                    _total_m = ast.mass + _e_mass
                    ast.pos -= _n * (_overlap * _e_mass / _total_m)
                    e.pos += _n * (_overlap * ast.mass / _total_m)
                    # Only apply impulse if approaching
                    if _sep > 0:
                        _j = -(1 + RESTITUTION_AST_ENEMY) * _sep / (1.0 / ast.mass + 1.0 / _e_mass)
                        ast.vel += _n * (_j / ast.mass)
                        e.vel -= _n * (_j / _e_mass)
                    # Damage enemy based on impact speed + sparks
                    if abs(_sep) > 1.0:
                        _ast_dmg = abs(_sep) * ast.mass * 0.1
                        e.health -= _ast_dmg; e.hit_timer = 5
                        _cp = (ast.pos + e.pos) * 0.5
                        for _ in range(random.randint(2, 4)):
                            _sv = _n.rotate(random.uniform(-90, 90)) * random.uniform(1.5, 4)
                            self.particles.append([pygame.Vector2(_cp), _sv, random.randint(6, 12), e.color])
        for der in self.derelicts[:]:
            der.update()
            if der.is_offscreen() or der.salvaged: self.derelicts.remove(der); continue
            if der.pos.distance_to(self.player_pos) < der.radius + 20 and not der.salvaged:
                der.salvaged = True
                # Explore objective: salvage_derelicts
                self._advance_explore_objective("salvage_derelicts")
                if self.mission_active and self.mission_type == "discover":
                    self.mission_data["discovered"] += 1
                if der.loot_type == "credits": self.app.save_data["credits"] += der.loot_value
                elif der.loot_type == "scraps": self.app.save_data["scraps"] += der.loot_value
                elif der.loot_type == "ammo":
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(100 + self.app.save_data["perm_levels"]["ammo"]*20, self.ammo.get(s, 0) + der.loot_value)
                elif der.loot_type == "health": self.current_health = min(self.max_health, self.current_health + der.loot_value)
                label = {"credits": f"+{der.loot_value} CR", "scraps": f"+{der.loot_value} SCRAP", "ammo": f"+{der.loot_value} AMMO", "health": f"+{der.loot_value} HP"}[der.loot_type]
                self.floating_texts.append({"pos": pygame.Vector2(der.pos), "vel": pygame.Vector2(0, -2), "text": f"SALVAGED: {label}", "life": 60, "color": (255,200,50)})
        if self.laser_beam:
            self.laser_beam["life"] -= 1
            if self.laser_beam["life"] <= 0: self.laser_beam = None
        if self.power_boost_timer > 0: self.power_boost_timer -= 1
        # Pickups
        for pk in self.pickups[:]:
            pk.update()
            if pk.life <= 0: self.pickups.remove(pk); continue
            _pk_diff = self.player_pos - pk.pos; _pk_dist = _pk_diff.length()
            # Pickup magnetism: accelerating pull toward player
            if _pk_dist < magnet_range and _pk_dist > 0:
                _pull_spd = 3.0 + (1.0 - _pk_dist / magnet_range) * 5.0
                pk.vel = pk.vel.lerp(_pk_diff.normalize() * _pull_spd, 0.15)
                # Pull trail particles
                if random.random() < 0.25:
                    _pk_col = Pickup.TYPES.get(pk.type, {}).get("color", (200, 200, 200))
                    _pt_pos = pk.pos + _pk_diff * 0.2
                    self.particles.append([pygame.Vector2(_pt_pos), pygame.Vector2(random.uniform(-0.3,0.3), random.uniform(-0.3,0.3)), 6, _pk_col])
            if _pk_dist < 20:
                # Curse: filter pickups
                if self.active_curse:
                    if self.active_curse.get("no_ammo_pickups") and pk.type == "ammo":
                        self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0, -2), "text": "CURSED!", "life": 30, "color": (255, 80, 80)})
                        self.pickups.remove(pk); continue
                    if self.active_curse.get("no_health_pickups") and pk.type == "health":
                        self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0, -2), "text": "CURSED!", "life": 30, "color": (255, 80, 80)})
                        self.pickups.remove(pk); continue
                self.objective_stats["pickups_collected"] = self.objective_stats.get("pickups_collected", 0) + 1
                self._run_pickups += 1
                # Explore objective: collect_pickups
                self._advance_explore_objective("collect_pickups")
                # Rex copilot: Lucky Magnet — 25% chance to double pickup value
                _rex_double = _has_rex and random.random() < 0.25
                _rex_mult = 2 if _rex_double else 1
                if pk.type == "health":
                    _hp_gain = 1 * _rex_mult
                    self.current_health = min(self.max_health, self.current_health + _hp_gain)
                    _hp_txt = f"+{_hp_gain} HP" + (" LUCKY!" if _rex_double else "")
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": _hp_txt, "life": 45, "color": (50, 220, 180) if _rex_double else (0,255,100)})
                elif pk.type == "shield":
                    _sh_gain = 1 * _rex_mult
                    self.inventory["shield"] = self.inventory.get("shield", 0) + _sh_gain
                    _sh_txt = f"+{_sh_gain} SHIELD [Q]" + (" LUCKY!" if _rex_double else "")
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": _sh_txt, "life": 45, "color": (50, 220, 180) if _rex_double else SHIELD_COLOR})
                elif pk.type == "ammo":
                    _ammo_gain = 30 * _rex_mult
                    if "ammo_hoarder" in self.run_perks: _ammo_gain = int(_ammo_gain * 1.25)
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(100+self.app.save_data["perm_levels"]["ammo"]*20, self.ammo.get(s,0)+_ammo_gain)
                    _ammo_txt = f"+{_ammo_gain} AMMO" + (" LUCKY!" if _rex_double else "")
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": _ammo_txt, "life": 45, "color": (50, 220, 180) if _rex_double else AMMO_COLOR})
                elif pk.type == "power":
                    _pow_gain = 1 * _rex_mult
                    self.inventory["power"] = self.inventory.get("power", 0) + _pow_gain
                    _pow_txt = f"+{_pow_gain} POWER [T]" + (" LUCKY!" if _rex_double else "")
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": _pow_txt, "life": 45, "color": (50, 220, 180) if _rex_double else (255,100,50)})
                elif pk.type == "credits":
                    _cr_val = (25 + self.current_wave * 5) * _rex_mult
                    self.app.save_data["credits"] += _cr_val
                    _cr_txt = f"+{_cr_val} CR" + (" LUCKY!" if _rex_double else "")
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": _cr_txt, "life": 45, "color": (50, 220, 180) if _rex_double else (255, 220, 80)})
                elif pk.type == "weapon":
                    _wdrop_ammo = 50 * _rex_mult
                    _wdrop_cr = 100 * _rex_mult
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(100+self.app.save_data["perm_levels"]["ammo"]*20, self.ammo.get(s,0)+_wdrop_ammo)
                    self.app.save_data["credits"] += _wdrop_cr
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "+SUPPLY DROP", "life": 45, "color": (255,255,255)})
                self.pickups.remove(pk)
        # Space mines
        for mine in self.space_mines[:]:
            mine.update()
            if mine.is_offscreen() or mine.life <= 0: self.space_mines.remove(mine); continue
            if mine.armed and mine.pos.distance_to(self.player_pos) < mine.radius + 20 and self.i_frames <= 0:
                self.damage_player(); self.create_explosion(mine.pos.x, mine.pos.y, 20, (255,100,50)); self.screen_shake = 12
                _md = (self.player_pos - mine.pos); self.shake_dir = _md.normalize() if _md.length() > 0 else pygame.Vector2(0, -1)
                self.space_mines.remove(mine); continue
            for b in self.bullets[:]:
                if b.get("_dead"): continue
                if mine.pos.distance_to(b["pos"]) < mine.radius + 5:
                    self.create_explosion(mine.pos.x, mine.pos.y, 15, (255,100,50), radius=80)
                    if mine in self.space_mines: self.space_mines.remove(mine)
                    b["_dead"] = True
                    break
        # Gravity wells
        for gw in self.gravity_wells[:]:
            gw.update()
            if gw.is_offscreen() or gw.life <= 0: self.gravity_wells.remove(gw); continue
            dist = gw.pos.distance_to(self.player_pos)
            if not getattr(gw, 'is_friendly', False):
                if dist < gw.radius and dist > 0:
                    pull = (gw.pos - self.player_pos).normalize() * gw.pull_strength * (1.0 - dist/gw.radius)
                    self.player_vel += pull
            else:
                for e in self.enemies:
                    ed = gw.pos.distance_to(e.pos)
                    if ed < gw.radius and ed > 0: e.vel += (gw.pos - e.pos).normalize() * gw.pull_strength * 0.3 * (1.0 - ed/gw.radius)
            # Gravity well pulls asteroids
            if GWELL_AFFECT_ASTEROIDS:
                _gw_ast_r = gw.radius * 1.5
                for ast in self.asteroids:
                    _ad = gw.pos.distance_to(ast.pos)
                    if 0 < _ad < _gw_ast_r:
                        _pull = (gw.pos - ast.pos).normalize() * gw.pull_strength * GWELL_ASTEROID_PULL * (1.0 - _ad / _gw_ast_r)
                        ast.vel += _pull
            # Gravity well pulls scrap drops and celestial drops
            if GWELL_AFFECT_PICKUPS:
                _gw_pk_r = gw.radius * 1.5
                for sd in self.scrap_drops:
                    _sd = gw.pos.distance_to(sd["pos"])
                    if 0 < _sd < _gw_pk_r:
                        _pull = (gw.pos - sd["pos"]).normalize() * gw.pull_strength * GWELL_PICKUP_PULL * (1.0 - _sd / _gw_pk_r)
                        sd["vel"] += _pull
                for cd in self.celestial_drops:
                    _cd = gw.pos.distance_to(cd.pos)
                    if 0 < _cd < _gw_pk_r:
                        _pull = (gw.pos - cd.pos).normalize() * gw.pull_strength * GWELL_PICKUP_PULL * (1.0 - _cd / _gw_pk_r)
                        cd.vel += _pull
        # Wave modifier: regen
        if self.wave_modifier == "regen" and self.wave_phase == "combat":
            for e in self.enemies:
                if e.health < e.max_health: e.health = min(e.max_health, e.health + 0.005)
        # Combo decay
        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer <= 0:
                if self.combo_count > 0: self.objective_stats["combo_broken"] = True
                self.combo_count = 0; self.combo_mult = 1.0
        if self.combo_display_timer > 0: self.combo_display_timer -= 1
        # Objective FOMO timers
        if self.wave_phase == "combat" and self.wave_objective and not self.objective_failed:
            if self.obj_bonus_mult > 1.0: self.obj_bonus_mult = max(1.0, self.obj_bonus_mult - 0.0008)
            if self.obj_timer > 0:
                self.obj_timer -= 1
                time_total = max(1, self.wave_objective.get("time_limit", 1) * FPS)
                if not self.last_chance_shown and self.obj_timer < time_total * 0.25 and self.obj_timer > 0:
                    self.last_chance_shown = True
                    self.obj_splash_timer = 75; self.obj_splash_text = "LAST CHANCE!"; self.obj_splash_sub = ""
                    self.obj_splash_color = (255, 80, 30); self.screen_flash = 5; self.flash_color = (255, 50, 0)
                if self.obj_timer <= 0:
                    self.objective_failed = True; self.obj_hide_timer = 5 * FPS; self.obj_splash_timer = 90; self.obj_splash_text = "TIME'S UP!"; self.obj_splash_sub = ""; self.obj_splash_color = (255,50,50)
                    self.screen_flash = 6; self.flash_color = (255,50,50)
                    if self.current_wave >= 3 and self.current_wave % 2 == 0:
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK LOST!", "life": 120, "color": (255, 80, 80), "_dmg": 18})
        if self.objective_failed and self.obj_hide_timer > 0: self.obj_hide_timer -= 1
        # Solar flare pulse: periodic damage to all entities every 300 frames
        if self.wave_env == "solar_flare" and self.wave_phase == "combat" and self.wave_timer % 300 == 150:
            for _sf_e in self._all_targets:
                _sf_e.health -= 1; _sf_e.hit_timer = 5
            if self.i_frames <= 0 and self.shield_timer <= 0:
                self.damage_player()
            self.screen_flash = 4; self.flash_color = (255, 180, 50)
        # Hive spawners
        for e in self.enemies[:]:
            if e.type in ("hive_carrier", "hive_queen") and e.health > 0:
                e.special_timer += 1
                spawn_cd = 180 if e.type == "hive_carrier" else 120
                if e.special_timer >= spawn_cd:
                    e.special_timer = 0
                    for _ in range(2):
                        sp = e.pos + pygame.Vector2(random.uniform(-30,30), random.uniform(-30,30))
                        self.enemies.append(Enemy(sp, self.diff_mult, self.current_wave, enemy_type="swarmer"))
        # --- Universal drones (entity-based, destructible, must be purchased) ---
        drone_lvl = self.app.save_data.get("drone_level", 0)
        dl = DRONE_LEVELS.get(drone_lvl, DRONE_LEVELS[0])
        _base_count = dl["count"]; drone_dmg = dl["damage"]; drone_range = dl["range"]; drone_fr = dl["fire_rate"]
        drone_hp = dl.get("hp", 3)
        is_drone_cmd = self.app.save_data["current_chassis"] == "Drone Commander"
        _bonus_count = 0
        if drone_lvl >= 1:
            # Research: Drone Armor bonus HP (only if drones purchased)
            if "drone_armor" in self.app.save_data.get("researched_items", []): drone_hp += 2
            if is_drone_cmd:
                dcb = DRONE_COMMANDER_BONUS.get(drone_lvl, DRONE_COMMANDER_BONUS[1])
                _bonus_count = dcb["extra_count"]; drone_dmg *= dcb["dmg_mult"]
        _total_count = _base_count + _bonus_count
        if is_drone_cmd and self.ult_active_timer > 0 and _total_count > 0: _total_count *= 2; _base_count *= 2; _bonus_count *= 2
        # Lazy init drone entities
        if not self._drone_entities_init or len(self.drone_entities) != _total_count:
            self._drone_entities_init = True
            self.drone_entities = []
            for i in range(_total_count):
                _is_bonus = i >= _base_count
                _ring_count = _bonus_count if _is_bonus else _base_count
                _ring_idx = (i - _base_count) if _is_bonus else i
                _ang = _ring_idx * (6.28 / max(_ring_count, 1))
                self.drone_entities.append({"pos": pygame.Vector2(self.player_pos), "hp": drone_hp, "max_hp": drone_hp,
                    "respawn_cd": 0, "angle": _ang, "alive": True, "is_bonus": _is_bonus})
        # Update drone entities
        self.drone_timer = getattr(self, "drone_timer", 0) + 1
        self.drone_positions = []
        _all_targets = (self._all_targets) if (self.enemies or self.bosses) else []
        for _di, _de in enumerate(self.drone_entities):
            _is_bonus = _de.get("is_bonus", False)
            _ring_count = _bonus_count if _is_bonus else _base_count
            _ring_idx = (_di - _base_count) if _is_bonus else _di
            _orbit_r = DRONE_ORBIT_OUTER if _is_bonus else DRONE_ORBIT_INNER
            _orbit_spd = 0.0025 if _is_bonus else 0.003
            _de["angle"] = pygame.time.get_ticks() * _orbit_spd + _ring_idx * (6.28 / max(_ring_count, 1))
            if _de["alive"]:
                _de["pos"] = pygame.Vector2(self.player_pos.x + math.cos(_de["angle"]) * _orbit_r,
                                            self.player_pos.y + math.sin(_de["angle"]) * _orbit_r)
                self.drone_positions.append(pygame.Vector2(_de["pos"]))
                # Fire at nearest enemy in range
                if self.drone_timer % drone_fr == 0 and _all_targets:
                    _nearest = None; _nearest_d2 = drone_range * drone_range
                    _dpx, _dpy = _de["pos"].x, _de["pos"].y
                    for _tgt in _all_targets:
                        _ddx = _tgt.pos.x - _dpx; _ddy = _tgt.pos.y - _dpy
                        _td2 = _ddx * _ddx + _ddy * _ddy
                        if _td2 < _nearest_d2:
                            _nearest = _tgt; _nearest_d2 = _td2
                    if _nearest:
                        d_vec = _nearest.pos - _de["pos"]
                        if d_vec.length() > 0:
                            _bcolor = DRONE_BONUS_COLOR if _is_bonus else DRONE_BASE_COLOR
                            _db = {"pos": pygame.Vector2(_de["pos"]), "dir": d_vec.normalize(), "dmg": drone_dmg,
                                   "spd": 12, "dmg_type": "ENERGY", "color": _bcolor, "bounces": 0,
                                   "pierce": 0, "aoe": 0, "homing": False, "life": 30, "w_id": -1}
                            if getattr(self, 'perk_hive_mind', False): _db["hive_mind"] = True
                            self.bullets.append(_db)
                # Check enemy bullet collisions with alive drones
                for eb in self.enemy_bullets[:]:
                    if eb.get("pos") and _de["pos"].distance_to(eb["pos"]) < DRONE_HIT_RADIUS:
                        _de["hp"] -= 1
                        _de["_hit_flash"] = 8
                        self.enemy_bullets.remove(eb)
                        self.floating_texts.append({"pos": pygame.Vector2(_de["pos"].x, _de["pos"].y - 12), "vel": pygame.Vector2(0, -1.5), "text": "-1", "life": 30, "color": (255, 160, 80)})
                        if _de["hp"] <= 0:
                            _de["alive"] = False; _de["respawn_cd"] = DRONE_RESPAWN_TIME
                            _expl_color = DRONE_BONUS_COLOR if _is_bonus else DRONE_BASE_COLOR
                            self.floating_texts.append({"pos": pygame.Vector2(_de["pos"]), "vel": pygame.Vector2(0, -2), "text": "DRONE DESTROYED", "life": 60, "color": (255, 100, 100)})
                            self.create_explosion(_de["pos"].x, _de["pos"].y, 8, _expl_color)
                        break
            else:
                # Respawn countdown
                _de["respawn_cd"] -= 1
                if _de["respawn_cd"] <= 0:
                    _de["alive"] = True; _de["hp"] = drone_hp
                    _de["pos"] = pygame.Vector2(self.player_pos)
                    _online_color = DRONE_BONUS_GLOW if _is_bonus else (100, 255, 200)
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30), "vel": pygame.Vector2(0, -1.5), "text": "DRONE ONLINE", "life": 50, "color": _online_color})
        # Wave progression
        is_boss_wave = (self.current_wave % 5 == 0)
        # --- Boss Rush Mode ---
        if self.game_mode == "boss_rush":
            if self.wave_phase == "combat":
                if not self.boss_spawned and len(self.enemies) == 0:
                    boss_wave = (self.boss_rush_index + 1) * 5
                    self.bosses.append(Boss(self.diff_mult, boss_wave)); self.boss_spawned = True
                    self.ai_director.boss_active = True
                    pygame.time.set_timer(SPAWN_EVENT, 0)
                    self.wave_announce_timer = 90
                    bname = self.bosses[-1].boss_name if self.bosses else "BOSS"
                    self.obj_splash_timer = 120; self.obj_splash_text = f"BOSS: {bname.upper()}"; self.obj_splash_sub = ""; self.obj_splash_color = (255,100,50)
                if self.boss_spawned and len(self.bosses) == 0:
                    reward = 500 * (self.boss_rush_index + 1)
                    self.app.save_data["credits"] += reward; self.boss_rush_index += 1
                    self.current_wave = (self.boss_rush_index + 1) * 5
                    if self.boss_rush_index >= len(BOSS_ORDER):
                        self.app.save_data["game_completed"] = True
                        self._record_run_history()
                        self._save_ai_data()
                        self.app.save_game(); self.app.change_state("VICTORY"); return
                    self.wave_phase = "break"; self.boss_rush_break_timer = 180
                    self.current_health = min(self.max_health, self.current_health + 2)
                    for s in self.ammo: self.ammo[s] = min(100 + self.app.save_data["perm_levels"]["ammo"]*20, self.ammo[s] + 30)
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2), "vel": pygame.Vector2(0,-1), "text": f"+{reward} CREDITS +2 HP +AMMO", "life": 90, "color": (255,220,100), "_dmg": 15})
            elif self.wave_phase == "break":
                self.boss_rush_break_timer -= 1
                if self.boss_rush_break_timer <= 0:
                    self.wave_phase = "combat"; self.boss_spawned = False
        # --- Campaign Mode ---
        elif self.wave_phase == "combat":
            # Hazard wave: tick timer, auto-clear when duration expires
            if self.wave_type == "hazard":
                self.hazard_timer += 1
                hcfg = HAZARD_WAVE_CONFIG
                if self.hazard_timer >= hcfg["duration"]:
                    self.wave_timer = 1  # trigger wave clear
                    # Bonus for surviving hazard
                    reward = 150 * self.current_wave
                    self.app.save_data["credits"] += reward
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2), "vel": pygame.Vector2(0,-1), "text": f"HAZARD SURVIVED! +{reward}CR", "life": 90, "color": (255,200,50), "_dmg": 18})
                    self.wave_type = "standard"; self.hazard_timer = 0
                    # Skip to explore phase directly
                    self.wave_phase = "explore"; self.explore_timer = 0; self.wave_timer = 0; self.wave_clear_timer = 120
                    self._perk_offered_this_wave = False
                    pygame.time.set_timer(SPAWN_EVENT, 0)
                    # Use safe subset (no ambushes/hazards after hazard wave)
                    _hz_safe = ["asteroid_field", "supply_drop", "data_cache", "scrap_storm",
                                "derelict_fleet", "rest_stop", "shop_beacon", "rare_asteroid", "nebula"]
                    self.explore_event = random.choice(_hz_safe)
                    # Init explore phase state
                    self._explore_objective = None; self._explore_obj_progress = 0; self._explore_obj_complete = False
                    self.wandering_traders.clear(); self.lore_beacons.clear()
                    self._solar_surge_active = False; self._solar_surge_timer = 0
                    self._weather_transition_progress = 0.0
                    _next_wave = self.current_wave + 1
                    _next_is_boss = _next_wave % 5 == 0
                    if _next_is_boss:
                        self._next_env = "normal"; self._next_env_tint = None
                    else:
                        _env_keys = list(WAVE_ENV_WEIGHTS.keys())
                        _env_wts = [WAVE_ENV_WEIGHTS[k] for k in _env_keys]
                        self._next_env = random.choices(_env_keys, weights=_env_wts, k=1)[0]
                        self._next_env_tint = WAVE_ENVIRONMENTS.get(self._next_env, WAVE_ENVIRONMENTS["normal"]).get("tint")
            else:
                if not self.boss_spawned and is_boss_wave and len(self.enemies) == 0 and self.spawned_this_wave >= self.enemies_to_spawn:
                    # Game Theory: Boss Wager selection before boss spawns
                    if not self.wager_selection_active and self._wager_choice is None:
                        self._start_wager_selection()
                    if self.wager_selection_active:
                        return  # wait for player to choose wager
                    _is_dual = (self.current_wave >= DUAL_BOSS_START_WAVE and random.random() < DUAL_BOSS_CHANCE)
                    if _is_dual:
                        _b1 = Boss(self.diff_mult, self.current_wave)
                        _b2 = Boss(self.diff_mult, self.current_wave)
                        _b1.health = int(_b1.health * DUAL_BOSS_HP_MULT); _b1.max_health = _b1.health
                        _b2.health = int(_b2.health * DUAL_BOSS_HP_MULT); _b2.max_health = _b2.health
                        _b1.pos.x = WIDTH // 2 - DUAL_BOSS_SPACING // 2
                        _b2.pos.x = WIDTH // 2 + DUAL_BOSS_SPACING // 2
                        _b1.radius = int(_b1.radius * 0.8); _b2.radius = int(_b2.radius * 0.8)
                        self.bosses.extend([_b1, _b2])
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 60), "vel": pygame.Vector2(0, -1.5), "text": "DUAL BOSS ENCOUNTER!", "life": 120, "color": (255, 80, 80), "_dmg": 20})
                    else:
                        self.bosses.append(Boss(self.diff_mult, self.current_wave))
                    self.boss_spawned = True; pygame.time.set_timer(SPAWN_EVENT, 0)
                    self.ai_director.boss_active = True
                    # Apply wager buffs to boss(es)
                    if self._wager_choice and self._wager_choice != "pass":
                        for _wb in self.bosses:
                            self._apply_wager_to_boss(_wb)
            wave_cleared = False
            if self.wave_type != "hazard":
                if not is_boss_wave and len(self.enemies) == 0 and self.spawned_this_wave >= self.enemies_to_spawn: wave_cleared = True
                elif is_boss_wave and self.boss_spawned and len(self.bosses) == 0: wave_cleared = True
            if wave_cleared:
                self.wave_timer += 1
                if self.wave_timer == 1:
                    # Track low HP survival for discovery system
                    if self.current_health <= self.max_health * 0.5:
                        self._run_low_hp_waves += 1
                    reward = 100 * self.current_wave
                    # Early wave bonus: flat +150 credits for waves 1-8 to help with shop purchases
                    if self.current_wave <= EARLY_WAVE_THRESHOLD: reward += EARLY_WAVE_CREDIT_BONUS
                    if is_boss_wave: reward *= 5; self.app.save_data["data_cores"] += 1
                    elif self.current_wave % 3 == 0: self.app.save_data["data_cores"] += 1
                    # Dimensional Rift reward multiplier
                    reward = int(reward * self._rift_reward_mult)
                    # Heal on clear from rift effects (e.g. gravity_maelstrom)
                    _rift_heal = self._rift_effects.get("heal_on_clear", 0)
                    if _rift_heal > 0:
                        self.current_health = min(self.max_health, self.current_health + _rift_heal)
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": f"+{_rift_heal} HP", "life": 60, "color": (100, 255, 100), "_dmg": 12})
                    # Reset rift state after wave
                    self._rift_reward_mult = 1.0
                    self._rift_selection = None
                    self._rift_effects = {}
                    self._rift_chaos_timer = 0
                    self._rift_phase_timer = 0
                    self.app.save_data["credits"] += reward
                    # Wave clear healing: +2 HP for waves 1-10, +1 HP after
                    _clear_heal = EARLY_WAVE_HEAL if self.current_wave <= EARLY_WAVE_THRESHOLD else NORMAL_WAVE_HEAL
                    self.current_health = min(self.max_health, self.current_health + _clear_heal)
                    if _clear_heal >= 2:
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 20), "vel": pygame.Vector2(0, -1.5), "text": f"+{_clear_heal} HP", "life": 50, "color": (100, 255, 100), "_dmg": 10})
                    self.dynamic_tension = max(0.8, self.dynamic_tension - 0.2); self.hardlight_active = self.has_hardlight
                    # Persist AI learned data at wave boundaries
                    self._save_ai_data()
                    # Save progress every wave; checkpoint every CHECKPOINT_INTERVAL waves
                    self.app.save_game()
                    if self.current_wave % CHECKPOINT_INTERVAL == 0:
                        self.app.save_data["checkpoint_wave"] = self.current_wave + 1; self.app.save_game()
                        self.obj_splash_timer = 120; self.obj_splash_text = "CHECKPOINT SAVED"; self.obj_splash_sub = f"WAVE {self.current_wave}"; self.obj_splash_color = (255,200,50)
                    # Wave milestone check
                    if self.current_wave in WAVE_MILESTONES:
                        _ms = WAVE_MILESTONES[self.current_wave]
                        if _ms["title"] not in self.app.save_data.get("unlocked_titles", []):
                            self.app.save_data.setdefault("unlocked_titles", []).append(_ms["title"])
                            if not self.app.save_data.get("active_title"):
                                self.app.save_data["active_title"] = _ms["title"]
                            self.app.save_game()
                            self.obj_splash_timer = 180
                            self.obj_splash_text = f"MILESTONE: {_ms['title'].upper()}"
                            self.obj_splash_sub = _ms["desc"]
                            self.obj_splash_color = _ms["color"]
                            self.screen_flash = 12; self.flash_color = _ms["color"]
                            self.screen_shake = 15
                    # Weapon mod duration decrement
                    if self._active_weapon_mod:
                        self._active_weapon_mod["waves_left"] -= 1
                        if self._active_weapon_mod["waves_left"] <= 0:
                            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 30), "vel": pygame.Vector2(0, -1.5), "text": "WEAPON MOD EXPIRED", "life": 60, "color": (180, 180, 180), "_dmg": 12})
                            self._active_weapon_mod = None
                    # Check objective
                    if self.wave_objective and not self.objective_failed:
                        completed = self.check_objective()
                        _perk_wave = self.current_wave >= 3 and self.current_wave % 2 == 0
                        if completed:
                            bonus_cr = int(self.wave_objective["bonus_cr"] * self.obj_bonus_mult); bonus_scrap = int(self.wave_objective["bonus_scrap"] * self.obj_bonus_mult)
                            self.obj_streak += 1; streak_bonus = self.obj_streak * 25; total_cr = bonus_cr + streak_bonus
                            self.app.save_data["credits"] += total_cr; self.app.save_data["scraps"] += bonus_scrap
                            perfect = self.objective_stats["damage_taken"] == 0
                            if perfect:
                                total_cr = int(total_cr * 3); self.app.save_data["credits"] += int(bonus_cr * 2)
                                self.obj_splash_text = "PERFECT WAVE!"; self.obj_splash_color = (255,255,100)
                                self.obj_splash_sub = f"+{total_cr}CR +{bonus_scrap} SCRAPS"
                            else:
                                stxt = f" STREAK x{self.obj_streak}!" if self.obj_streak > 1 else ""
                                self.obj_splash_text = f"OBJECTIVE COMPLETE!{stxt}"; self.obj_splash_color = (50,255,100)
                                self.obj_splash_sub = f"+{total_cr}CR +{bonus_scrap} SCRAPS"
                            self.obj_splash_timer = 120; self.screen_flash = 8; self.flash_color = (50,255,100)
                            # FOMO: announce perk reward on perk-eligible waves
                            if _perk_wave:
                                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK REWARD INCOMING!", "life": 100, "color": (100, 255, 200), "_dmg": 15})
                        else:
                            self.objective_failed = True; self.obj_streak = 0; self.obj_hide_timer = 5 * FPS
                            self.obj_splash_timer = 90; self.obj_splash_text = "OBJECTIVE FAILED!"; self.obj_splash_sub = ""; self.obj_splash_color = (255,50,50)
                            # FOMO: warn player they lost a perk on perk-eligible waves
                            if _perk_wave:
                                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK LOST!", "life": 120, "color": (255, 80, 80), "_dmg": 18})
                if self.wave_timer > 120:
                    # Game Theory: Gambit selection before entering explore phase
                    if self.current_wave >= GAMBIT_MIN_WAVE and self.current_wave % GAMBIT_INTERVAL == 0 and not self.gambit_selection_active and not self._gambit_done_this_wave:
                        self._start_gambit_selection()
                        self._popups_this_wave += 1
                        return  # pause wave clear until gambit resolved
                    if self.gambit_selection_active:
                        return  # still choosing
                    self.wave_phase = "explore"; self.explore_timer = 0; self.wave_timer = 0; self.wave_clear_timer = 120; pygame.time.set_timer(SPAWN_EVENT, 0)
                    self._perk_offered_this_wave = False
                    # Dimensional Rift offer (replaces skip explore)
                    self._rift_offered_this_wave = False
                    if (self.current_wave >= RIFT_MIN_WAVE
                        and self.current_wave % 5 != 0
                        and self.current_wave % RIFT_INTERVAL == 0
                        and self._popups_this_wave < 2):
                        _rift_keys = list(DIMENSIONAL_RIFTS.keys())
                        self._rift_options = random.sample(_rift_keys, min(RIFT_OPTIONS_COUNT, len(_rift_keys)))
                        self._rift_active = True
                        self._rift_cursor = 0
                        self._rift_offered_this_wave = True
                        self._popups_this_wave += 1
                        # Clear any previous rift state
                        self._rift_selection = None
                        self._rift_effects = {}
                        self._rift_reward_mult = 1.0
                        return  # freeze until rift is resolved — don't set up explore events
                    self._setup_explore_events()
        elif self.wave_phase == "explore":
            # --- Deferred explore setup after rift Stay ---
            if self._rift_setup_explore:
                self._rift_setup_explore = False
                self._setup_explore_events()
            # --- Field Requisition (freeze explore while shopping) ---
            if self.field_req_active:
                return
            # --- Run Perk selection during explore phase ---
            if self.perk_selection_active:
                return  # freeze explore timer while selecting perk
            # --- Wandering Trader shop (freeze explore while shopping) ---
            if self._trader_shop_active:
                return
            # --- Pirate negotiation (freeze explore while negotiating, ambush case) ---
            if self._pirate_negotiate_active:
                return
            if not self.perk_selection_active and not self._perk_offered_this_wave and self.explore_timer == 1 and self.current_wave >= 3 and self.current_wave % 3 == 0 and not self.objective_failed and self._popups_this_wave < 2:
                _available = [k for k in RUN_PERKS if k not in self.run_perks]
                if len(_available) >= 3:
                    self.perk_options = random.sample(_available, 3)
                    self.perk_selection_active = True
                    self._perk_offered_this_wave = True
                    self._popups_this_wave += 1
                    return
            self.explore_timer += 1
            if self.wave_clear_timer > 0: self.wave_clear_timer -= 1
            # Early waves get more explore time for breathing room
            _explore_base = 600 if self.current_wave <= 5 else 480
            explore_duration = min(900, _explore_base + (self.current_wave // 3) * 120)
            # Game Theory: Merc encounter during explore
            if not self.merc_encounter_active and self.current_wave >= MERC_ENCOUNTER["first_wave"] and self.current_wave >= self._merc_next_wave and self.explore_timer == 30:
                self._start_merc_encounter()
            if self.merc_encounter_active:
                return  # freeze explore until merc resolved
            # --- Solar surge damage pulses during explore ---
            if self._solar_surge_active:
                self._solar_surge_timer += 1
                _surge_interval = SOLAR_SURGE_CONFIG["damage_interval"]
                _surge_warn = SOLAR_SURGE_CONFIG["warning_time"]
                _surge_remaining = _surge_interval - self._solar_surge_timer
                # Warning text at warning threshold
                if self._solar_surge_timer == _surge_interval - _surge_warn:
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 60),
                        "vel": pygame.Vector2(0, -0.3), "text": "RAISE SHIELDS!",
                        "life": _surge_warn, "color": (255, 180, 50), "_dmg": 20})
                # Escalating screen edge flash during warning phase
                if _surge_remaining <= _surge_warn and _surge_remaining > 0:
                    if self._solar_surge_timer % 20 == 0:
                        self.screen_flash = 1; self.flash_color = (255, 140, 30)
                # Damage pulse
                if self._solar_surge_timer >= _surge_interval:
                    self._solar_surge_timer = 0
                    if self.i_frames <= 0 and self.shield_timer <= 0:
                        self.damage_player()
                    self.screen_flash = 4; self.flash_color = (255, 180, 50)
            # --- Wandering Trader update + proximity detection ---
            for _wt in self.wandering_traders[:]:
                _wt.update()
                if _wt.is_expired():
                    self.wandering_traders.remove(_wt); continue
                if not _wt.activated and not _wt.shopped:
                    _wt_dist = _wt.pos.distance_to(self.player_pos)
                    if _wt_dist < WANDERING_TRADER["proximity_range"]:
                        _wt.activated = True
                        self._trader_ref = _wt
                        self._start_trader_shop()
            # --- Lore Beacon update + collection ---
            for _lb in self.lore_beacons[:]:
                _lb.update()
                if _lb.is_expired():
                    self.lore_beacons.remove(_lb); continue
                _lb_diff = self.player_pos - _lb.pos; _lb_dist = _lb_diff.length()
                if _lb_dist < magnet_range and _lb_dist > 0:
                    _lb.vel = _lb.vel.lerp(_lb_diff.normalize() * 4, 0.1)
                if _lb_dist < 20 and not _lb.collected:
                    _lb.collected = True
                    _unseen = [i for i in range(len(LORE_ENTRIES)) if i not in self._lore_seen]
                    if _unseen:
                        _lore_idx = random.choice(_unseen)
                        self._lore_seen.add(_lore_idx)
                        self.app.save_data["lore_seen"] = list(self._lore_seen)
                        self.app.save_game()
                        _lore_text = LORE_ENTRIES[_lore_idx]
                        self.floating_texts.append({"pos": pygame.Vector2(_lb.pos.x, _lb.pos.y - 20),
                            "vel": pygame.Vector2(0, -0.3), "text": _lore_text,
                            "life": 240, "color": (100, 180, 255), "_dmg": 8})
                    self.app.save_data["credits"] += LORE_BEACON_CREDIT_BONUS
                    self.floating_texts.append({"pos": pygame.Vector2(_lb.pos),
                        "vel": pygame.Vector2(0, -2), "text": f"+{LORE_BEACON_CREDIT_BONUS} CR",
                        "life": 60, "color": (255, 220, 80), "_dmg": 8})
                    self.lore_beacons.remove(_lb)
            # --- Weather transition ramp (gradually preview next wave environment) ---
            if self._next_env != "normal" and self._next_env_tint:
                self._weather_transition_progress = min(1.0, self._weather_transition_progress + 1.0 / max(explore_duration, 1))
                if self._next_env == "asteroid_belt":
                    _target_density = WAVE_ENVIRONMENTS.get("asteroid_belt", WAVE_ENVIRONMENTS["normal"])["ast_density"]
                    self._env_ast_density = 1.0 + (_target_density - 1.0) * self._weather_transition_progress
            if self.explore_timer > explore_duration:
                self.current_wave += 1; self.spawned_this_wave = 0; self.boss_spawned = False
                self.app.bg_wave = self.current_wave
                # Mission wave tracking
                if self.mission_active:
                    self.mission_waves_survived += 1
                    if self.mission_type in ("defend", "survive", "low_damage"):
                        pass  # completion checked in _update_mission
                    # Suppress objectives during missions
                    self.wave_objective = None; self.objective_failed = True; self.obj_hide_timer = 999
                # --- 200-wave victory check ---
                if self.current_wave > MAX_WAVE:
                    self.app.save_data["game_completed"] = True
                    self.app.save_data["_gambit_banked_this_run"] = self.gambit_banked
                    self.app.save_data["reputation"] = self.reputation
                    self._record_run_history()
                    self._save_ai_data()
                    self.app.save_game(); self.app.change_state("VICTORY"); return
                # --- Wave Curse selection: every 5 waves (non-boss, wave 8+) ---
                _cw = self.current_wave
                if _cw % 4 == 0 and _cw % 5 != 0 and _cw >= 8 and self._popups_this_wave < 2:
                    _curse_keys = list(WAVE_CURSES.keys())
                    self.curse_options = random.sample(_curse_keys, min(2, len(_curse_keys)))
                    self.curse_selection_active = True
                    self._popups_this_wave += 1
                    # Don't transition to combat yet — will resume after selection
                    return
                # (Route choice removed — replaced by Dimensional Rift at wave-clear)
                # Reset damage type tracking for enemy adaptation
                self._wave_dmg_counts = {"KINETIC": 0, "ENERGY": 0, "EXPLOSIVE": 0, "ELEMENTAL": 0}
                self._wave_adapted = False
                # Reset GT per-wave flags
                self._gambit_done_this_wave = False
                self._popups_this_wave = 0
                self._wager_choice = None; self.wager_active = False
                # Reset explore phase state
                self._solar_surge_active = False; self._solar_surge_timer = 0
                self.wandering_traders.clear(); self.lore_beacons.clear()
                self._explore_objective = None; self._explore_obj_progress = 0; self._explore_obj_complete = False
                self._trader_shop_active = False; self._trader_ref = None
                self._weather_transition_progress = 0.0
                self._env_ast_density = 1.0  # reset before combat applies its own
                self.wave_phase = "combat"
                self.wave_announce_timer = 90; self.last_chance_shown = False
                # Game Theory: Nemesis spawn check
                _nem_cfg = NEMESIS_CONFIG
                if self.current_wave >= _nem_cfg["first_wave"] and (self.current_wave - self._nemesis_last_wave) >= _nem_cfg["spawn_interval"]:
                    self._spawn_nemesis()
                # Game Theory: Reputation NPC spawns
                if self.current_wave >= REPUTATION_CONFIG["npc_first_wave"] and self.current_wave >= self._rep_npc_next_wave:
                    # Spawn cargo ship or civilian pod for reputation events
                    if random.random() < 0.5:
                        _cs = CargoShip()
                        self._rep_cargo_ships.append(_cs)
                    else:
                        _cp = CivilianPod()
                        self._rep_civilian_pods.append(_cp)
                    self._rep_npc_next_wave = self.current_wave + random.randint(REPUTATION_CONFIG["npc_interval_min"], REPUTATION_CONFIG["npc_interval_max"])
                # Game Theory: Bounty hunter for pirate-path players
                if self.reputation <= -5 and self._bounty_hunter_wave_cd <= 0:
                    _bh_interval = 3 if self.reputation <= -10 else 5
                    self._spawn_bounty_hunter()
                    self._bounty_hunter_wave_cd = _bh_interval
                if self._bounty_hunter_wave_cd > 0:
                    self._bounty_hunter_wave_cd -= 1
                self._research_summary_triggered = False
                # Supply: Radar Sweep activates at each wave start
                if self._supply_radar_dur > 0:
                    self._supply_radar_timer = int(self._supply_radar_dur * FPS)
                self.enemies_to_spawn = min(40, 3 + int(self.current_wave * 1.0)) if self.current_wave <= 5 else min(40, 4 + int(self.current_wave * 1.2)); self.wave_timer = 0
                spawn_interval = max(400, 1500 - (self.current_wave * 80))
                # Early waves: slower spawns so new players can breathe
                if self.current_wave <= 4: spawn_interval = max(spawn_interval, EARLY_SPAWN_MIN_INTERVAL)
                # AI Director: adjust spawn rate (lower mult = faster spawns)
                spawn_interval = int(spawn_interval * (1.0 if self._ai_disabled else self.ai_director.spawn_mult))
                spawn_interval = max(300, min(2000, spawn_interval))
                pygame.time.set_timer(SPAWN_EVENT, spawn_interval)
                new_is_boss = (self.current_wave % 5 == 0)
                # Hazard waves: every 8 waves after wave 5, non-boss
                is_hazard = not new_is_boss and self.current_wave > 5 and self.current_wave % 8 == 0
                if self.current_wave <= 2: self.wave_type = "standard"
                elif new_is_boss: self.wave_type = "standard"
                elif is_hazard: self.wave_type = "hazard"
                else: self.wave_type = random.choice([k for k in WAVE_TYPES.keys() if k != "hazard"])
                if is_hazard:
                    # Hazard wave setup
                    self.hazard_timer = 0; self.wave_modifier = "none"
                    self.wave_env = "normal"; self._env_ast_density = 1.0; self._env_tint = None
                    pygame.time.set_timer(SPAWN_EVENT, HAZARD_WAVE_CONFIG.get("asteroid_rate", 8) * 16)
                    self.obj_splash_timer = 120; self.obj_splash_text = "HAZARD ZONE!"; self.obj_splash_sub = "DODGE DEBRIS!"; self.obj_splash_color = (255,100,50)
                    self.wave_objective = None; self.objective_failed = True; self.obj_hide_timer = 0
                else:
                    if self.current_wave >= 3 and random.random() < 0.4:
                        self.wave_modifier = random.choice([k for k in WAVE_MODIFIERS.keys() if k != "none"])
                    else: self.wave_modifier = "none"
                    if self.wave_modifier == "dense": self.enemies_to_spawn = int(self.enemies_to_spawn * 1.5)
                    # Wave type enemy count multiplier (swarm_rush)
                    _wt = WAVE_TYPES.get(self.wave_type, {})
                    if _wt.get("enemy_count_mult"):
                        self.enemies_to_spawn = min(80, int(self.enemies_to_spawn * _wt["enemy_count_mult"]))
                    # Active curse: enemy count multiplier
                    if self.active_curse and self.active_curse.get("enemy_count_mult"):
                        self.enemies_to_spawn = int(self.enemies_to_spawn * self.active_curse["enemy_count_mult"])
                    # Active curse: spawn nemesis elite
                    if self.active_curse and self.active_curse.get("spawn_nemesis"):
                        _nem_types = list(ENEMY_TYPES.keys())
                        _nem_type = _nem_types[self.current_wave % len(_nem_types)]
                        _nem = Enemy((random.randint(100, WIDTH - 100), random.randint(-40, -10)), self.diff_mult, self.current_wave, enemy_type=_nem_type, is_elite=True)
                        _nem.health *= ELITE_MULT.get("hp", 2.0); _nem.max_health = _nem.health
                        self.enemies.append(_nem)
                    # A6: Mini-boss captain 2 waves before boss wave
                    if (self.current_wave + 2) % 5 == 0 and self.current_wave >= 3:
                        _next_boss_idx = ((self.current_wave + 2) // 5 - 1) % len(BOSS_ORDER)
                        _next_boss_name = BOSS_ORDER[_next_boss_idx]
                        _next_boss_armor = BOSS_TYPES[_next_boss_name]["armor"]
                        _cap_types = list(ENEMY_TYPES.keys())
                        _cap_type = _cap_types[self.current_wave % len(_cap_types)]
                        _cap = Enemy((random.randint(100, WIDTH - 100), random.randint(-40, -10)), self.diff_mult, self.current_wave, enemy_type=_cap_type, is_elite=True)
                        _cap.health *= ELITE_MULT.get("hp", 2.0) * 1.5; _cap.max_health = _cap.health
                        _cap.armor = _next_boss_armor
                        self.enemies.append(_cap)
                        self.floating_texts.append({"pos": pygame.Vector2(_cap.pos), "vel": pygame.Vector2(0, -1.5), "text": f"CAPTAIN - {_next_boss_armor}", "life": 90, "color": (255, 200, 50)})
                    # Pirate spawn check — appears after 1st boss (wave 6+), guaranteed at least once per 7 waves
                    _pirate_eligible = (self.current_wave >= PIRATE_MARAUDER["spawn_wave"]
                                        and not new_is_boss
                                        and not self._pirate_marauder_active)
                    if _pirate_eligible:
                        _waves_since_pirate = self.current_wave - self._last_pirate_wave
                        _guaranteed = _waves_since_pirate >= PIRATE_MARAUDER["guaranteed_interval"]
                        _pirate_spawn = _guaranteed or random.random() < PIRATE_MARAUDER["spawn_chance"]
                    else:
                        _pirate_spawn = False
                    if _pirate_spawn:
                        _pv_idx = random.randint(0, len(PIRATE_VARIANTS) - 1)
                        _pv_key = PIRATE_VARIANTS[_pv_idx]
                        _pm = Enemy((random.randint(100, WIDTH - 100), random.randint(-50, -20)), self.diff_mult, self.current_wave, enemy_type=_pv_key)
                        _pm.is_pirate_marauder = True
                        _pm._pm_sprite_variant = _pv_idx
                        _pm.health = int(_pm.health * PIRATE_MARAUDER["hp_mult"])
                        _pm.max_health = _pm.health
                        self.enemies.append(_pm)
                        self._pirate_marauder_active = True
                        self._pirate_marauder_ref = _pm
                        self._last_pirate_wave = self.current_wave
                        # Pirate encounter: offer negotiation choice
                        self._pirate_negotiate_active = True
                        self._pirate_negotiate_timer = 0
                        self._pirate_negotiate_options = self._generate_pirate_offer()
                        _pm_name = ENEMY_TYPES[_pv_key]["name"].upper()
                        self.floating_texts.append({"pos": pygame.Vector2(_pm.pos.x, _pm.pos.y + 30), "vel": pygame.Vector2(0, -1.5), "text": f"{_pm_name} INCOMING", "life": 120, "color": (255, 80, 80)})
                        self.screen_shake = 10
                    # Escort wave setup
                    _escort_eligible = (not new_is_boss and self.current_wave >= ESCORT_FIRST_WAVE
                                        and self.current_wave % ESCORT_WAVE_INTERVAL == 0)
                    if _escort_eligible:
                        self._escort_ship = CargoShip()
                        self._escort_ship.max_health = int(self._escort_ship.max_health * ESCORT_SHIP_HP_SCALE * self.diff_mult)
                        self._escort_ship.health = self._escort_ship.max_health
                        self._escort_active = True
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 40), "vel": pygame.Vector2(0, -1.5), "text": "PROTECT THE CARGO!", "life": 120, "color": (100, 255, 150), "_dmg": 18})
                    # Bounty target spawn
                    if (not new_is_boss and self.current_wave >= 8
                        and self.current_wave - self._last_bounty_wave >= BOUNTY_TARGET_MIN_INTERVAL
                        and random.random() < BOUNTY_TARGET_CHANCE):
                        _eligible_bt = [k for k, v in BOUNTY_TARGETS.items() if v["min_wave"] <= self.current_wave]
                        if _eligible_bt:
                            _bt_name = random.choice(_eligible_bt)
                            _bt = BOUNTY_TARGETS[_bt_name]
                            _bt_e = Enemy((random.randint(100, WIDTH - 100), -30), self.diff_mult, self.current_wave, enemy_type=_bt["base_type"])
                            _bt_e.health = int(_bt_e.health * _bt["hp_mult"]); _bt_e.max_health = _bt_e.health
                            _bt_e.max_speed *= _bt["speed_mult"]
                            _bt_e.color = _bt["color"]
                            _bt_e.is_bounty = True
                            _bt_e._bounty_name = _bt_name
                            _bt_e._bounty_twist = _bt.get("behavior_twist", "")
                            self.enemies.append(_bt_e)
                            self._bounty_target = _bt_e
                            self._bounty_name = _bt_name
                            self._last_bounty_wave = self.current_wave
                            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2), "vel": pygame.Vector2(0, -2), "text": f"BOUNTY: {_bt_name.upper()}", "life": 120, "color": (255, 215, 0), "_dmg": 18})
                    # Wave environment selection — use pre-selected from explore weather preview
                    if new_is_boss:
                        self.wave_env = "normal"
                    elif self._next_env and self._next_env != "normal":
                        self.wave_env = self._next_env
                    else:
                        _env_keys = list(WAVE_ENV_WEIGHTS.keys()); _env_wts = [WAVE_ENV_WEIGHTS[k] for k in _env_keys]
                        self.wave_env = random.choices(_env_keys, weights=_env_wts, k=1)[0]
                    # Route choice overrides
                    if self._forced_env:
                        self.wave_env = self._forced_env
                        self._forced_env = None
                    if self._forced_modifier:
                        self.wave_modifier = self._forced_modifier
                        self._forced_modifier = None
                    _env_data = WAVE_ENVIRONMENTS.get(self.wave_env, WAVE_ENVIRONMENTS["normal"])
                    self._env_ast_density = _env_data["ast_density"]
                    self._env_tint = _env_data["tint"]
                    # Dimensional Rift overrides
                    if self._rift_selection:
                        _rift_tint = self._rift_effects.get("env_tint")
                        if _rift_tint:
                            self._env_tint = _rift_tint
                        # Apply rift enemy count/HP multipliers
                        _rift_count_m = self._rift_effects.get("enemy_count_mult")
                        if _rift_count_m:
                            self.enemies_to_spawn = min(80, int(self.enemies_to_spawn * _rift_count_m))
                        # Chaos dimension: start with random modifier
                        if self._rift_effects.get("chaos_modifiers"):
                            self.wave_modifier = random.choice([k for k in WAVE_MODIFIERS.keys() if k != "none"])
                        # Crystal cavern: spawn indestructible asteroid barriers
                        if self._rift_effects.get("crystal_barriers"):
                            for _ci in range(8):
                                _ca = Asteroid()
                                _ca.indestructible = True
                                _ca.color = (100, 220, 255)
                                _ca.health = 9999
                                self.asteroids.append(_ca)
                    # Environment announcement
                    _env_ann = WAVE_ENV_ANNOUNCEMENTS.get(self.wave_env)
                    if _env_ann:
                        self.env_splash_timer = ENV_SPLASH_DURATION
                        self.env_splash_text = _env_ann["text"]
                        self.env_splash_color = _env_ann["color"]
                    else:
                        self.env_splash_timer = 0
                    self.wave_objective = self.generate_objective(); self.objective_failed = False; self.obj_hide_timer = 0
                    self.obj_bonus_mult = 2.0; self.obj_timer = self.wave_objective.get("time_limit", 0) * FPS
                    _perk_eligible = self.current_wave >= 3 and self.current_wave % 2 == 0
                    _obj_splash_main = f"OBJECTIVE: {self.wave_objective['label'].upper()}"
                    _obj_splash_hint = "PERK REWARD" if _perk_eligible else ""
                    self.obj_splash_timer = 120; self.obj_splash_text = _obj_splash_main; self.obj_splash_sub = _obj_splash_hint; self.obj_splash_color = (100,255,150)
                    # Contextual wave tip
                    _wt_tip = WAVE_ARMOR_TIPS.get(self.wave_type)
                    if _wt_tip:
                        self.wave_tip_text = _wt_tip["tip"]; self.wave_tip_color = _wt_tip["color"]
                    elif new_is_boss:
                        _boss_idx = ((self.current_wave // 5) - 1) % len(BOSS_ORDER)
                        _boss_armor = BOSS_TYPES[BOSS_ORDER[_boss_idx]]["armor"]
                        _aw_tip = ARMOR_WEAKNESS_TIPS.get(_boss_armor, {})
                        self.wave_tip_text = _aw_tip.get("tip", ""); self.wave_tip_color = _aw_tip.get("color", (160, 160, 160))
                    else:
                        self.wave_tip_text = ""
                # Accumulate wave stats into cumulative before resetting
                for sk in ["damage_taken", "kills", "shots_fired", "shots_hit", "crits", "dash_kills", "pickups_collected", "mats_collected", "scraps_collected", "melee_kills"]:
                    self.cumulative_stats[sk] = self.cumulative_stats.get(sk, 0) + self.objective_stats.get(sk, 0)
                self.cumulative_stats["max_combo"] = max(self.cumulative_stats.get("max_combo", 0), self.objective_stats.get("max_combo", 0))
                self.objective_stats = {"damage_taken": 0, "wave_start_time": pygame.time.get_ticks(), "max_combo": 0, "elite_killed": False, "shots_fired": 0, "shots_hit": 0, "timed_kills": 0, "kills": 0, "ult_used": False, "melee_kills": 0, "scraps_collected": 0, "mats_collected": 0, "crits": 0, "pickups_collected": 0, "combo_broken": False, "dash_kills": 0, "slots_used": [self.current_slot], "killed_SHIELDED": 0, "killed_ARMORED": 0, "killed_SWARM": 0}
                # Plasma Shield device: +1 shield charge per wave
                if "Plasma Shield" in self.equipped_devices:
                    _ps_dur = 300 * (1.5 if self.perk_reinforced else 1.0) * getattr(self, '_shield_dur_mult', 1.0)
                    self.shield_timer = max(self.shield_timer, int(_ps_dur))
            if self.explore_timer % 90 == 0 and len(self.asteroids) < 8: self.asteroids.append(Asteroid())
        # Shooting
        _cur_wid = self.gameplay_loadout[self.current_slot] if self.current_slot < len(self.gameplay_loadout) else 0
        if self.current_slot > 0 and _cur_wid != 39 and self.ammo.get(self.current_slot, 0) <= 0: self.current_slot = 0
        # Long-press detection for touch fire
        if self._touch_move and not self._touch_firing:
            _held_ms = pygame.time.get_ticks() - self._touch_press_time
            if _held_ms > 300:  # 300ms long press threshold
                self._touch_firing = True
        _firing = keys[pygame.K_SPACE] or self._autofire_on or self._touch_firing
        _is_ion_cannon = _cur_wid == 33
        # Ion Cannon charge-and-release mechanic
        if _is_ion_cannon and self.shoot_cooldown <= 0:
            if _firing:
                # Charging: accumulate charge while held
                if not self._ion_charging:
                    self._ion_charging = True; self._ion_charge = 0
                self._ion_charge = min(self._ion_charge + 1, self._ion_max_charge)
                # Charge visual: particles spiral inward as charge builds
                if self._ion_charge % 4 == 0:
                    _ch_pct = self._ion_charge / self._ion_max_charge
                    _ch_ang = random.uniform(0, 6.28)
                    _ch_r = 30 * (1.0 - _ch_pct * 0.5)
                    _ch_p = self.player_pos + pygame.Vector2(math.cos(_ch_ang) * _ch_r, math.sin(_ch_ang) * _ch_r - 15)
                    _ch_v = (self.player_pos + pygame.Vector2(0, -15) - _ch_p).normalize() * (1 + _ch_pct * 2)
                    self.particles.append([pygame.Vector2(_ch_p), _ch_v, int(10 + _ch_pct * 15), (50, int(150 + _ch_pct * 105), 255)])
            elif self._ion_charging:
                # Released: fire with charge-scaled damage
                self._ion_charging = False
                _ch_pct = min(1.0, self._ion_charge / self._ion_max_charge)
                self._ion_charge = 0
                if _ch_pct >= 0.1:  # minimum 10% charge to fire
                    # Store charge level for fire_weapon to use
                    self._ion_charge_pct = _ch_pct
                    self.fire_weapon(33, pygame.Vector2(0, -1).rotate(self.bank_angle))
                    self._ion_charge_pct = 0
                    if "overclock" in self.run_perks: self.shoot_cooldown = int(self.shoot_cooldown * 0.75)
                    if self.current_slot > 0:
                        _is_free = self.perks.has_free_shot()
                        if not _is_free and self._equip_free_shot > 0:
                            _is_free = random.random() < self._equip_free_shot
                        if not _is_free:
                            self.ammo[self.current_slot] -= 1
                            if self.ammo[self.current_slot] <= 0: self._run_ammo_empty = True
                        else:
                            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + 20, self.player_pos.y + 10), "vel": pygame.Vector2(0.5, -1), "text": "FREE SHOT!", "life": 25, "color": (180, 255, 180)})
        elif _firing and self.shoot_cooldown <= 0:
            if self.current_slot < len(self.gameplay_loadout):
                self.fire_weapon(self.gameplay_loadout[self.current_slot], pygame.Vector2(0, -1).rotate(self.bank_angle))
                # Run perk: Overclock -25% fire cooldown
                if "overclock" in self.run_perks: self.shoot_cooldown = int(self.shoot_cooldown * 0.75)
                w_fired = self.gameplay_loadout[self.current_slot] if self.current_slot < len(self.gameplay_loadout) else 0
                if self.current_slot > 0 and w_fired != 39:
                    _is_free = self.perks.has_free_shot()
                    if not _is_free and self._equip_free_shot > 0:
                        _is_free = random.random() < self._equip_free_shot
                    if not _is_free:
                        self.ammo[self.current_slot] -= 1
                        if self.ammo[self.current_slot] <= 0:
                            self._run_ammo_empty = True
                    else:
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + 20, self.player_pos.y + 10), "vel": pygame.Vector2(0.5, -1), "text": "FREE SHOT!", "life": 25, "color": (180, 255, 180)})
        # Reset charge if weapon switched away
        if not _is_ion_cannon and self._ion_charging:
            self._ion_charging = False; self._ion_charge = 0
        self.copilot.update(self.player_pos, self.enemies, self.bosses, self.enemy_bullets, self.lightning_lines)
        if self.copilot2:
            self.copilot2.update(self.player_pos, self.enemies, self.bosses, self.enemy_bullets, self.lightning_lines)
        # Device effects
        if "Ammo Fabricator" in self.equipped_devices:
            self.device_ammo_timer += 1
            _ammo_cd = 200 if self.perk_reinforced else 300  # faster with Reinforced
            if self.device_ammo_timer >= _ammo_cd:  # every 5 seconds (3.3s if reinforced)
                self.device_ammo_timer = 0
                for si in range(1, self.weapon_slot_count + 1):
                    if si in self.ammo:
                        self.ammo[si] = min(100 + self.app.save_data["perm_levels"]["ammo"] * 20, self.ammo[si] + 1)
        # Blade Array: deal damage to nearby enemies every 60 frames (~1s)
        if "Blade Array" in self.equipped_devices:
            self.blade_array_timer += 1
            if self.blade_array_timer >= 60:
                self.blade_array_timer = 0
                _ba_range = 80 * (1.5 if self.perk_reinforced else 1.0)
                _ba_dmg = 1.0 * (1.5 if self.perk_reinforced else 1.0)
                for be in self._all_targets:
                    if be.pos.distance_to(self.player_pos) < _ba_range:
                        be.health -= _ba_dmg; be.hit_timer = 3
        # Guided Laser Array: auto-target nearest enemy, deal 1.5 dps
        if "Guided Laser Array" in self.equipped_devices:
            self._guided_laser_timer += 1
            if self._guided_laser_timer >= 30:  # fires every 30 frames (0.5s)
                self._guided_laser_timer = 0
                _gl_range = 300
                _gl_nearest = None; _gl_ndist = _gl_range + 1
                for _gle in self._all_targets:
                    _gld = _gle.pos.distance_to(self.player_pos)
                    if _gld < _gl_ndist:
                        _gl_ndist = _gld; _gl_nearest = _gle
                if _gl_nearest is not None:
                    self._guided_laser_target = _gl_nearest
                    _gl_dmg = 1.5 * (1.5 if self.perk_reinforced else 1.0)
                    _gl_nearest.health -= _gl_dmg; _gl_nearest.hit_timer = 3
                    self.floating_texts.append({"pos": pygame.Vector2(_gl_nearest.pos), "vel": pygame.Vector2(0, -1.5),
                        "text": f"{_gl_dmg:.1f}", "life": 30, "color": (80, 200, 255), "_dmg": _gl_dmg})
                else:
                    self._guided_laser_target = None
        # (Old Drone Commander exclusive code removed - now using universal drone system above)
        freeze_tension = 0.0 if self.ult_active_timer > 0 and CHASSIS[self.app.save_data["current_chassis"]]["ult"] == "Chronos Sphere" else self.dynamic_tension
        # Entity updates & collisions
        # Enemy targeting priority: Cloak > Decoy Drone > Player
        if self.cloak_timer > 0:
            _enemy_target = pygame.Vector2(WIDTH // 2, -200)
        elif self._supply_decoy_timer > 0 and self._supply_decoy_pos:
            _enemy_target = pygame.Vector2(self._supply_decoy_pos)
        else:
            _enemy_target = self.player_pos
        # Tick coordinated volley system
        _shooting_count = sum(1 for e in self.enemies if e.can_shoot and e.behavior in ("strafe", "snipe", "orbit", "tank"))
        self._attack_coordinator.update(_shooting_count)
        for e in self.enemies[:]:
            # Mission: some enemies target ally ships during defend missions
            _et = _enemy_target
            if self.mission_active and self.mission_type in ("defend", "defend_count"):
                if not hasattr(e, '_target_ally'): e._target_ally = random.random() < 0.4
                if e._target_ally:
                    _protect = [a for a in self.ally_ships if not a.destroyed] + [c for c in self.cargo_ships if not c.destroyed]
                    if _protect: _et = min(_protect, key=lambda t: t.pos.distance_to(e.pos)).pos
            _curse_fire_mult = self.active_curse.get("enemy_fire_mult", 1.0) if self.active_curse else 1.0
            # Signal Jammer: enemies within 150px fire slower
            _jammer_mult = _curse_fire_mult
            if self._at_fire_slow > 0 and e.pos.distance_to(self.player_pos) < 150:
                _jammer_mult *= (1.0 - self._at_fire_slow)
            _ai_ref = None if self._ai_disabled else self.ai_system
            e.update(_et, self.enemy_bullets, freeze_tension, self.enemies, player_bullets=self.bullets, wave=self.current_wave, fire_rate_mult=_jammer_mult, ai_system=_ai_ref, player_vel=self.player_vel, coordinator=self._attack_coordinator)
            _epx, _epy = e.pos.x, e.pos.y
            for b in self.bullets:
                if b.get("_dead"): continue
                _ddx = _epx - b["pos"].x; _ddy = _epy - b["pos"].y
                _cr = e.radius + (b.get("aoe", 0) * 0.5)
                if _ddx * _ddx + _ddy * _ddy < _cr * _cr:
                    if getattr(e, '_affix_phase_active', False) or getattr(e, '_rift_phased', False):
                        continue  # phase shifted or rift phased, immune to bullets
                    did_dmg = self.apply_damage_logic(e, b)
                    # Mass-based bullet knockback on enemy
                    if did_dmg:
                        _e_mass = BOSS_MASS if isinstance(e, Boss) else ENEMY_MASS_BASE * (2.0 if e.is_elite else 1.0)
                        _b_momentum = BULLET_MASS * b.get("spd", 12) * (1.0 + b["dmg"] * 0.05)
                        e.vel += b["dir"] * (_b_momentum / _e_mass)
                    if did_dmg and b.get("drain") and self._drain_cd <= 0:
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self._drain_cd = DRAIN_COOLDOWN_FRAMES
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "DRAIN +1 HP", "life": 45, "color": (200,50,255)})
                    if not did_dmg and b.get("bounces",0) > 0: b["dir"] *= -1; b["bounces"] -= 1
                    elif b.get("pierce",0) > 0: b["pierce"] -= 1
                    else:
                        if b.get("aoe",0) > 0: self.create_explosion(b["pos"].x, b["pos"].y, radius=b["aoe"])
                        # Acid Pool: create dissolving zone on impact
                        if b.get("acid_pool"):
                            self.burn_effects.append({"enemy": None, "timer": b["acid_pool_dur"], "dmg": b["acid_pool_dmg"],
                                "pos": pygame.Vector2(b["pos"]), "pool": True, "pool_rad": b.get("acid_pool_rad", 40),
                                "pool_color": "acid", "tick": 0})
                            self.floating_texts.append({"pos": pygame.Vector2(b["pos"]), "vel": pygame.Vector2(0, -1.5), "text": "ACID POOL!", "life": 35, "color": (100, 255, 50)})
                        # Napalm: create burning pool on impact
                        if b.get("napalm_pool"):
                            self.burn_effects.append({"enemy": None, "timer": b["napalm_pool_dur"], "dmg": b["napalm_pool_dmg"],
                                "pos": pygame.Vector2(b["pos"]), "pool": True, "pool_rad": 50,
                                "pool_color": "fire", "tick": 0})
                            self.floating_texts.append({"pos": pygame.Vector2(b["pos"]), "vel": pygame.Vector2(0, -1.5), "text": "NAPALM!", "life": 35, "color": (255, 80, 20)})
                        b["_dead"] = True
            if e.pos.distance_to(self.player_pos) < e.radius + 10 and self.i_frames <= 0:
                contact_dmg = 2 if self.wave_modifier == "enraged" else 1
                for _ in range(contact_dmg): self.damage_player()
                _edir = (self.player_pos - e.pos)
                if _edir.length() > 0: self.shake_dir = _edir.normalize()
                self.objective_stats["melee_kills"] = self.objective_stats.get("melee_kills", 0) + 1
                if e.type not in ("goliath","colossus","dreadnought","harbinger") and e in self.enemies:
                    self.enemies.remove(e); continue
            if e.health <= 0:
                # Holy Lance: execute kills restore health
                if getattr(e, '_execute_heal', False):
                    _heal_amt = 1
                    self.current_health = min(self.max_health, self.current_health + _heal_amt)
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos.x + 15, e.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": f"EXECUTE HEAL +{_heal_amt}", "life": 45, "color": (220, 180, 255)})
                # AI Director: report kill with lifetime
                if not self._ai_disabled:
                    _e_lifetime_ms = self._frame_ticks - getattr(e, '_spawn_frame', self._frame_ticks)
                    self.ai_director.report_enemy_killed(max(1, int(_e_lifetime_ms * 60 / 1000)))  # ms to frames at 60fps
                _has_mira = self.app.save_data.get("current_copilot") == "Mira" or self.app.save_data.get("current_copilot_2") == "Mira"
                scraps_earned = 10 if _has_mira else 5
                credit_earned = 5; score_earned = 100
                self.objective_stats["kills"] = self.objective_stats.get("kills", 0) + 1
                # Explore objective: survive_ambush (kill pirate/nemesis during explore)
                self._advance_explore_objective("survive_ambush")
                # Berserker run modifier: +1% damage per kill
                if "berserker" in self._run_mods: self._run_mod_berserker_stacks += 1
                armor_key = f"killed_{e.armor}"; self.objective_stats[armor_key] = self.objective_stats.get(armor_key, 0) + 1
                if self.mission_active and self.mission_type == "armor_kills" and e.armor == self.mission_data.get("armor_filter"):
                    self.mission_data["armor_kills"] += 1
                if e.is_elite:
                    scraps_earned *= 4; credit_earned *= 5; score_earned *= 5
                    self.pickups.append(Pickup(e.pos)); self.objective_stats["elite_killed"] = True
                    self._run_elite_kills += 1
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos.x, e.pos.y-20), "vel": pygame.Vector2(0,-1.5), "text": "ELITE DESTROYED!", "life": 60, "color": (255,215,0), "_dmg": 15})
                    self.screen_flash = 8; self.flash_color = (255,215,0)
                    _cel_rate = 0.50 + self.perks.celestial_drop_rate + self.perks.all_drop_rates + self._equip_mat_drop
                    if random.random() < _cel_rate: self.celestial_drops.append(CelestialDrop(e.pos))
                    if self.perks.elite_guaranteed_material: self.celestial_drops.append(CelestialDrop(e.pos))
                    if random.random() < 0.05: self.lost_elements.append(LostElement(e.pos))
                # Pirate Marauder defeat rewards
                if getattr(e, 'is_pirate_marauder', False):
                    self._pirate_marauder_active = False
                    self._pirate_marauder_ref = None
                    self._run_pirate_kills += 1
                    _pm_credits = PIRATE_MARAUDER["reward_credits"]
                    _pm_mats = PIRATE_MARAUDER["reward_materials"]
                    credit_earned += _pm_credits
                    for _pm_m in range(_pm_mats):
                        self.celestial_drops.append(CelestialDrop(e.pos + pygame.Vector2(random.uniform(-20, 20), random.uniform(-20, 20))))
                    self.pickups.append(Pickup(e.pos))
                    # Enhanced defeat effects
                    self.screen_shake = 25
                    self.screen_flash = 16; self.flash_color = PIRATE_MARAUDER["color"]
                    self.create_explosion(e.pos.x, e.pos.y, 30, PIRATE_MARAUDER["color"])
                    self.create_explosion(e.pos.x + 15, e.pos.y - 10, 20, PIRATE_MARAUDER["color_accent"])
                    self.create_explosion(e.pos.x - 10, e.pos.y + 15, 20, (255, 200, 100))
                    # Pirate loot popup — pause and show rewards
                    _pm_defeat_name = ENEMY_TYPES.get(e.type, {}).get("name", "PIRATE")
                    self._pirate_loot_active = True
                    self._pirate_loot_items = [
                        {"label": f"+{_pm_credits} CREDITS", "color": (255, 220, 80), "icon": "C"},
                        {"label": f"+{_pm_mats} CELESTIAL MATERIALS", "color": (200, 150, 255), "icon": "M"},
                        {"label": "+1 RANDOM PICKUP", "color": (100, 255, 200), "icon": "P"},
                    ]
                    self._pirate_loot_name = _pm_defeat_name.upper()
                    # Milestone announcements
                    _pm_total = self.app.save_data.get("run_history", {}).get("pirate_kills", 0) + self._run_pirate_kills
                    if _pm_total in PIRATE_KILL_MILESTONES:
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos.x, e.pos.y + 10), "vel": pygame.Vector2(0, -1.5), "text": f"PIRATE HUNTER: {_pm_total} DEFEATED", "life": 120, "color": (100, 255, 200), "_dmg": 12})
                if self.app.save_data["current_chassis"] == "Vampire" and random.random() < 0.03:
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0,-2), "text": "LIFESTEAL +1", "life": 45, "color": (180,0,60)})
                if self.wave_modifier == "bounty": credit_earned *= 2
                # Fury Cascade: kills during Rage Mode extend it
                if self.perk_fury_cascade and self.power_boost_timer > 0:
                    self.power_boost_timer += 30  # +0.5 seconds
                    self.syn_float("FURY +0.5s", e.pos + pygame.Vector2(0, -20), (255, 80, 0), "fury", 20)
                # Blood Pact: copilots gain lifesteal (1 HP per 20 kills)
                if self.perk_blood_pact and (self.copilot.name != "None" or self.copilot2):
                    self.blood_pact_kills += 1
                    if self.blood_pact_kills >= 20:
                        self.blood_pact_kills = 0
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self.syn_float("BLOOD PACT +1", e.pos + pygame.Vector2(0, -15), (180, 0, 60), "bpact", 30)
                # Special death behaviors
                if e.type in ("bomber", "pulse_mine"):
                    self.create_explosion(e.pos.x, e.pos.y, 25, e.color, radius=80)
                elif e.type == "demolisher":
                    self.create_explosion(e.pos.x, e.pos.y, 30, e.color, radius=120)
                elif e.type == "splitter" and not getattr(e, '_is_split', False):
                    for _ in range(2):
                        sp = e.pos + pygame.Vector2(random.uniform(-15,15), random.uniform(-15,15))
                        child = Enemy(sp, self.diff_mult, self.current_wave, enemy_type="scout")
                        child.health = max(1, e.max_health // 3); child.max_health = child.health; child._is_split = True
                        self.enemies.append(child)
                elif e.type == "infestor":
                    for _ in range(3):
                        sp = e.pos + pygame.Vector2(random.uniform(-20,20), random.uniform(-20,20))
                        self.enemies.append(Enemy(sp, self.diff_mult, self.current_wave, enemy_type="tick"))
                elif e.type == "revenant" and not e.revived:
                    e.revived = True; e.health = e.max_health * 0.5; e.hit_timer = 10
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0,-2), "text": "REVIVED!", "life": 60, "color": (180,100,255)})
                    continue  # don't remove
                self.objective_stats["timed_kills"] = self.objective_stats.get("timed_kills", 0) + 1
                _combo_ext = 1.0 + self.r_bonus.get("combo_decay", 0)
                self.combo_count += 1; self.combo_timer = int(COMBO_WINDOW * _combo_ext)
                self.objective_stats["max_combo"] = max(self.objective_stats["max_combo"], self.combo_count)
                self.combo_mult = 1.0
                for tier in COMBO_TIERS:
                    if self.combo_count >= tier["count"]:
                        self.combo_mult = tier["mult"]; self.combo_tier_name = tier["name"]; self.combo_tier_color = tier["color"]; self.combo_display_timer = 90
                credit_earned = int(credit_earned * self.combo_mult); score_earned = int(score_earned * self.combo_mult)
                # Research economy bonuses
                _rscrap = self.r_bonus.get("scrap_mult", 0)
                if _rscrap > 0: scraps_earned = int(scraps_earned * (1.0 + _rscrap))
                sal = self.pick_salvage_type(scraps_earned)
                self.scrap_drops.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(random.uniform(-1,1), random.uniform(-0.5,0.5)), "value": sal["value"], "life": 600, "color": sal["color"], "name": sal["name"], "symbol": sal["symbol"]})
                if self.app.save_data["perm_levels"].get("thrift",0) > 0 and random.random() < 0.15:
                    slot = random.choice(list(range(1, self.weapon_slot_count + 1))) if self.weapon_slot_count > 0 else 1
                    if slot in self.ammo: self.ammo[slot] = min(100+self.app.save_data["perm_levels"]["ammo"]*20, self.ammo[slot]+10)
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0,-2), "text": "+10 AMMO", "life": 45, "color": AMMO_COLOR})
                _cb = self.app.save_data["perm_levels"].get("credit_boost", 0)
                if _cb > 0: credit_earned = int(credit_earned * (1.0 + 0.15 * _cb))
                _rcred = self.r_bonus.get("credit_mult", 0)
                if _rcred > 0: credit_earned = int(credit_earned * (1.0 + _rcred))
                # Plunder Protocol: bonus credits and material chance
                if self._at_plunder_bonus > 0:
                    credit_earned = int(credit_earned * (1.0 + self._at_plunder_bonus))
                # Curse credit/scrap multipliers
                if self.active_curse:
                    if self.active_curse.get("credit_mult"): credit_earned = int(credit_earned * self.active_curse["credit_mult"])
                    if self.active_curse.get("scrap_mult"): scraps_earned = int(scraps_earned * self.active_curse["scrap_mult"])
                    if self.active_curse.get("drop_mult"): scraps_earned = int(scraps_earned * self.active_curse["drop_mult"]); credit_earned = int(credit_earned * self.active_curse["drop_mult"])
                # Run perk: Vampiric — 10% chance to heal 1 HP on kill
                if "vampiric" in self.run_perks and random.random() < 0.10:
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": "VAMPIRIC +1", "life": 40, "color": (180, 0, 60)})
                # Curse: Famine — kills refund ammo
                if self.active_curse and self.active_curse.get("kill_ammo"):
                    _ka = self.active_curse["kill_ammo"]
                    for _si in self.ammo:
                        self.ammo[_si] = min(self.ammo[_si] + _ka, 200)
                self.app.save_data["credits"] += credit_earned; self.score += score_earned
                _pickup_base = EARLY_WAVE_PICKUP_RATE if self.current_wave <= EARLY_WAVE_THRESHOLD else NORMAL_PICKUP_RATE
                if random.random() < _pickup_base * (1.0 if self._ai_disabled else self.ai_director.pickup_mult):
                    # Mercy pickup: bias toward health when player is hurt
                    _mercy_type = None
                    if self.current_health <= self.max_health * MERCY_PICKUP_HP_PCT:
                        _mercy_type = random.choices(["health", "ammo", "power", "shield", "weapon"], weights=[55, 15, 10, 15, 5])[0]
                    self.pickups.append(Pickup(e.pos, pickup_type=_mercy_type))
                # Equipment: Core Extractor bonus data core chance
                if self._equip_core_chance > 0 and random.random() < self._equip_core_chance:
                    self.app.save_data["data_cores"] += 1
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos.x, e.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": "+1 DATA CORE", "life": 50, "color": DATA_CORE_COLOR})
                # Non-elite material drop from equipment (Material Scanner)
                if not e.is_elite and self._equip_mat_drop > 0 and random.random() < self._equip_mat_drop * 0.3:
                    self.celestial_drops.append(CelestialDrop(e.pos))
                # Adrenaline Rush: track rapid kills for fire rate boost
                if "Adrenaline Rush" in self.active_synergies:
                    self.adrenaline_kills = getattr(self, "adrenaline_kills", 0) + 1
                    self.adrenaline_decay = 90  # 1.5 seconds to chain kills
                    if self.adrenaline_kills >= 5 and getattr(self, "adrenaline_timer", 0) <= 0:
                        self.adrenaline_timer = 180  # 3 second boost
                        self.adrenaline_kills = 0
                        self.syn_float("ADRENALINE!", e.pos + pygame.Vector2(0, -15), (255,180,50), "adrenaline", 60)
                # EMP Surge: energy kills stun nearby enemies
                if "EMP Surge" in self.active_synergies and hasattr(e, '_last_dmg_type') and e._last_dmg_type == "ENERGY":
                    for ne in self.enemies:
                        if ne is not e and ne.pos.distance_to(e.pos) < 120:
                            ne.stun_timer = max(getattr(ne, 'stun_timer', 0), 60)
                    self.syn_float("EMP!", e.pos + pygame.Vector2(10, -10), ENERGY_COLOR, "emp", 30)
                # Acid Pools: elemental kills leave damage pools
                if "Acid Pools" in self.active_synergies and hasattr(e, '_last_dmg_type') and e._last_dmg_type == "ELEMENTAL":
                    self.burn_effects.append({"enemy": None, "timer": 240, "dmg": 0.5, "pos": pygame.Vector2(e.pos), "pool": True})
                    self.syn_float("ACID!", e.pos + pygame.Vector2(-10, -10), ELEMENTAL_COLOR, "acid", 30)
                if "Vampirism" in self.active_synergies and random.random() < 0.08:
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.syn_float("VAMPIRISM +1", e.pos + pygame.Vector2(0, -15), (180,0,60), "vamp", 45)
                # Perk engine: on-kill effects (heal, ammo, credits, stun shockwave, chain explosion)
                _kill_dt = getattr(e, '_last_dmg_type', 'KINETIC')
                _pk_fx = self.perks.on_kill(_kill_dt, getattr(e, 'is_elite', False), False)
                for _fx in _pk_fx:
                    if _fx["type"] == "heal":
                        self.current_health = min(self.max_health, self.current_health + _fx["amount"])
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos.x + 10, e.pos.y - 15), "vel": pygame.Vector2(0, -1.5), "text": f"PERK +{_fx['amount']} HP", "life": 40, "color": (100, 255, 100)})
                    elif _fx["type"] == "ammo":
                        _aslot = self.current_slot if self.current_slot in self.ammo else 1
                        if _aslot in self.ammo: self.ammo[_aslot] = min(self.ammo.get(_aslot, 0) + _fx["amount"], 100 + self.app.save_data["perm_levels"].get("ammo", 0) * 20)
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos.x - 10, e.pos.y - 10), "vel": pygame.Vector2(0, -1.5), "text": f"+{_fx['amount']} AMMO", "life": 35, "color": AMMO_COLOR})
                    elif _fx["type"] == "credits":
                        self.app.save_data["credits"] += _fx["amount"]
                    elif _fx["type"] == "ult_charge":
                        self.ult_meter = min(self.max_ult, self.ult_meter + _fx["amount"] * self.max_ult)
                    elif _fx["type"] == "stun_shockwave":
                        for _sw_e in self.enemies:
                            if _sw_e is not e and _sw_e.pos.distance_to(e.pos) < _fx["radius"]:
                                _sw_e.stun_timer = max(getattr(_sw_e, 'stun_timer', 0), 60)
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": "SHOCKWAVE!", "life": 40, "color": ENERGY_COLOR})
                    elif _fx["type"] == "chain_explosion":
                        self.create_explosion(e.pos.x, e.pos.y, 20, EXPLOSIVE_COLOR, radius=_fx["radius"])
                        for _ce in self.enemies[:]:
                            if _ce is not e and _ce.pos.distance_to(e.pos) < _fx["radius"]:
                                _ce.health -= 5; _ce.hit_timer = 5
                ult_boost = 5 * (1.2 if self.app.save_data["perm_levels"].get("overcharge",0) > 0 else 1.0)
                _ruc = self.r_bonus.get("ult_charge", 0)
                if _ruc > 0: ult_boost *= (1.0 + _ruc)
                self.ult_meter = min(self.max_ult, self.ult_meter + ult_boost)
                self.create_explosion(e.pos.x, e.pos.y, 15, e.color)
                if self.wave_modifier == "volatile":
                    for other in self.enemies[:]:
                        if other is not e and other.pos.distance_to(e.pos) < 80: other.health -= 3; other.hit_timer = 5
                    self.create_explosion(e.pos.x, e.pos.y, 25, EXPLOSIVE_COLOR, radius=80)
                # Explode death modifier: chain reaction
                if self.wave_modifier == "explode_death":
                    for _oe in self.enemies:
                        if _oe is not e and _oe.health > 0 and _oe.pos.distance_to(e.pos) < 100:
                            _oe.health -= 5; _oe.hit_timer = 5
                    for _ in range(8):
                        _ep = pygame.Vector2(e.pos) + pygame.Vector2(random.uniform(-30,30), random.uniform(-30,30))
                        self.particles.append([_ep, pygame.Vector2(random.uniform(-3,3), random.uniform(-3,3)), random.randint(15,30), (255, 150, 50)])
                # Splitting elite affix
                if getattr(e, 'elite_affix', None) == "splitting" and not getattr(e, '_affix_split_done', False):
                    for _ in range(2):
                        _sp = pygame.Vector2(e.pos) + pygame.Vector2(random.uniform(-20,20), random.uniform(-20,20))
                        _child = Enemy((_sp.x, _sp.y), self.diff_mult, self.current_wave, enemy_type=e.type)
                        _child.health = max(1, int(e.max_health * 0.4))
                        _child.max_health = _child.health
                        _child.radius = int(_child.radius * 0.8)
                        _child._affix_split_done = True
                        self.enemies.append(_child)
                # Bounty target rewards
                if getattr(e, 'is_bounty', False):
                    _bt_data = BOUNTY_TARGETS.get(getattr(e, '_bounty_name', ''), {})
                    _bt_cr = _bt_data.get("reward_credits", 500)
                    self.app.save_data["credits"] += _bt_cr
                    for _ in range(_bt_data.get("reward_materials", 1)):
                        self.celestial_drops.append(CelestialDrop(pygame.Vector2(e.pos) + pygame.Vector2(random.uniform(-20,20), random.uniform(-20,20))))
                    self._bounty_target = None
                    self.obj_splash_timer = 120
                    self.obj_splash_text = f"BOUNTY CLAIMED: {e._bounty_name}"
                    self.obj_splash_sub = f"+{_bt_cr}CR +{_bt_data.get('reward_materials',1)} MATERIALS"
                    self.obj_splash_color = (255, 215, 0)
                    self.screen_shake = 20; self.screen_flash = 12; self.flash_color = (255, 215, 0)
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2.5), "text": f"BOUNTY +{_bt_cr}CR", "life": 90, "color": (255, 215, 0), "_dmg": 18})
                # Weapon mod drops from elites
                if getattr(e, 'is_elite', False) and not self._active_weapon_mod and random.random() < WEAPON_MOD_DROP_CHANCE_ELITE:
                    _wm_key = random.choice(list(WEAPON_MODS.keys()))
                    self._weapon_mod_pickups.append(WeaponModPickup(e.pos, _wm_key, WEAPON_MODS[_wm_key]))
                # Nanite replication
                if any(b.get("nanite") for b in self.bullets):
                    for _ in range(2):
                        nd = pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1)).normalize()
                        self.bullets.append({"pos": pygame.Vector2(e.pos), "dir": nd, "dmg": 1, "spd": 6, "dmg_type": "ELEMENTAL", "color": (150,255,150), "bounces": 0, "pierce": 0, "aoe": 0, "homing": True, "life": 90, "nanite": True})
                # Escalation: explosive_death affix — bullet ring on death
                if e.elite_affix == "explosive_death":
                    for _i in range(8):
                        _a = _i * (math.pi * 2 / 8)
                        self.enemy_bullets.append({"pos": pygame.Vector2(e.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)), "spd": 4})
                if e in self.enemies:
                    self.enemies.remove(e)
        # Escalation: trigger adaptation at 50% enemies killed (wave 25+)
        if self.current_wave >= ESCALATION_ADAPT_WAVE and not self._wave_adapted:
            _kills = self.objective_stats.get("kills", 0)
            if _kills >= self.enemies_to_spawn // 2 and self.enemies_to_spawn > 0:
                self._wave_adapted = True
                _top_type = max(self._wave_dmg_counts, key=self._wave_dmg_counts.get) if any(self._wave_dmg_counts.values()) else None
                if _top_type:
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2), "vel": pygame.Vector2(0, -1), "text": "ENEMIES ADAPTING", "life": 90, "color": (255, 150, 50), "_dmg": 15})
        # Boss collisions
        for b in self.bosses[:]:
            b.update(_enemy_target, self.enemy_bullets, freeze_tension, ai_system=None if self._ai_disabled else self.ai_system, player_vel=self.player_vel)
            # Boss phase telegraph: warn player when boss enters a new phase
            _bpc = getattr(b, '_phase_changed', 0)
            if _bpc:
                _pl = BOSS_PHASE_LABELS.get(_bpc, "")
                if _pl:
                    self.floating_texts.append({"pos": pygame.Vector2(b.pos.x, b.pos.y - b.radius - 20), "vel": pygame.Vector2(0, -2), "text": _pl, "life": 90, "color": BOSS_PHASE_COLORS.get(_bpc, (255, 255, 100)), "_dmg": 20})
                    self.screen_flash = 4; self.flash_color = BOSS_PHASE_COLORS.get(_bpc, (255, 200, 100))
                b._phase_changed = 0
            for summon in b.pending_summons:
                sx, sy = summon["pos"]; sx = max(30, min(WIDTH-30, sx)); sy = max(30, min(HEIGHT-30, sy))
                self.enemies.append(Enemy((sx, sy), self.diff_mult, self.current_wave, enemy_type=summon["type"]))
            b.pending_summons.clear()
            _bpx, _bpy, _br2 = b.pos.x, b.pos.y, b.radius * b.radius
            for bullet in self.bullets:
                if bullet.get("_dead"): continue
                _ddx = _bpx - bullet["pos"].x; _ddy = _bpy - bullet["pos"].y
                if _ddx * _ddx + _ddy * _ddy < _br2:
                    hit = self.apply_damage_logic(b, bullet)
                    if hit and bullet.get("drain") and self._drain_cd <= 0:
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self._drain_cd = DRAIN_COOLDOWN_FRAMES
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "DRAIN +1 HP", "life": 45, "color": (200,50,255)})
                    if not hit: continue
                    if bullet.get("pierce",0) <= 0:
                        if bullet.get("aoe",0) > 0: self.create_explosion(bullet["pos"].x, bullet["pos"].y, radius=bullet["aoe"])
                        bullet["_dead"] = True
            _ddx = _bpx - self.player_pos.x; _ddy = _bpy - self.player_pos.y
            _cr = b.radius + 15
            if _ddx * _ddx + _ddy * _ddy < _cr * _cr and self.i_frames <= 0:
                self.damage_player()
                _bd = (self.player_pos - b.pos)
                if _bd.length() > 0: self.shake_dir = _bd.normalize()
            if b.health <= 0:
                self.create_explosion(b.pos.x, b.pos.y, 50, b.color); self.screen_flash = 15; self.flash_color = b.color
                boss_name = b.boss_name; self.last_boss_name = boss_name; defeated_list = self.app.save_data["bosses_defeated"]
                # Mission: boss kill tracking
                if self.mission_active and self.mission_type == "boss" and boss_name == self.mission_data.get("target"):
                    self._complete_mission()
                if boss_name not in defeated_list:
                    defeated_list.append(boss_name); bt = b.boss_type; unlock_msgs = []
                    if bt.get("unlock_chassis") and bt["unlock_chassis"] not in self.app.save_data["unlocked_chassis"]:
                        self.app.save_data["unlocked_chassis"].append(bt["unlock_chassis"]); unlock_msgs.append(f"{bt['unlock_chassis']} Chassis")
                    if bt.get("unlock_weapon") and bt["unlock_weapon"] not in self.app.save_data["unlocked_weapons"]:
                        self.app.save_data["unlocked_weapons"].append(bt["unlock_weapon"]); unlock_msgs.append(WEAPONS[bt["unlock_weapon"]]["name"])
                    if unlock_msgs:
                        unlock_text = f"UNLOCKED: {' + '.join(unlock_msgs)}"
                        self.floating_texts.append({"pos": pygame.Vector2(b.pos.x, b.pos.y-30), "vel": pygame.Vector2(0,-1.5), "text": unlock_text, "life": 150, "color": (255,255,100), "_dmg": 20})
                        self.obj_splash_timer = 150; self.obj_splash_text = f"{boss_name} DEFEATED!"; self.obj_splash_sub = unlock_text; self.obj_splash_color = (255,255,100)
                    self._save_ai_data(); self.app.save_game()
                self.floating_texts.append({"pos": pygame.Vector2(b.pos), "vel": pygame.Vector2(0,-2), "text": f"{boss_name} DESTROYED!", "life": 90, "color": b.color, "_dmg": 20})
                # Perk engine: on-kill effects for boss kills
                _bk_dt = getattr(b, '_last_dmg_type', 'KINETIC')
                _bk_fx = self.perks.on_kill(_bk_dt, False, True)
                for _fx in _bk_fx:
                    if _fx["type"] == "heal":
                        self.current_health = min(self.max_health, self.current_health + _fx["amount"])
                        self.floating_texts.append({"pos": pygame.Vector2(b.pos.x + 15, b.pos.y - 20), "vel": pygame.Vector2(0, -1.5), "text": f"PERK +{_fx['amount']} HP", "life": 50, "color": (100, 255, 100)})
                    elif _fx["type"] == "ammo":
                        _aslot = self.current_slot if self.current_slot in self.ammo else 1
                        if _aslot in self.ammo: self.ammo[_aslot] = min(self.ammo.get(_aslot, 0) + _fx["amount"], 100 + self.app.save_data["perm_levels"].get("ammo", 0) * 20)
                    elif _fx["type"] == "credits":
                        self.app.save_data["credits"] += _fx["amount"]
                    elif _fx["type"] == "ult_charge":
                        self.ult_meter = min(self.max_ult, self.ult_meter + _fx["amount"] * self.max_ult)
                # Perk: boss double materials
                _boss_mat_count = random.randint(2, 4)
                if self.perks.boss_double_materials: _boss_mat_count *= 2
                for _ in range(_boss_mat_count):
                    dp = pygame.Vector2(b.pos.x+random.uniform(-40,40), b.pos.y+random.uniform(-40,40))
                    self.celestial_drops.append(CelestialDrop(dp))
                # Perk: boss kill clears all minions
                if self.perks.boss_kill_clear_minions:
                    for _bm in self.enemies[:]:
                        self.create_explosion(_bm.pos.x, _bm.pos.y, 10, _bm.color)
                    self.enemies.clear()
                    self._pirate_marauder_active = False; self._pirate_marauder_ref = None
                    self.floating_texts.append({"pos": pygame.Vector2(b.pos.x, b.pos.y - 40), "vel": pygame.Vector2(0, -1), "text": "MINIONS CLEARED!", "life": 60, "color": (255, 200, 100)})
                # Guaranteed lost element from boss
                self.lost_elements.append(LostElement((b.pos.x + random.uniform(-20,20), b.pos.y + random.uniform(-20,20))))
                # Weapon mod drop from boss
                if not self._active_weapon_mod and random.random() < WEAPON_MOD_DROP_CHANCE_BOSS:
                    _wm_key = random.choice(list(WEAPON_MODS.keys()))
                    self._weapon_mod_pickups.append(WeaponModPickup(pygame.Vector2(b.pos), _wm_key, WEAPON_MODS[_wm_key]))
                # Game Theory: Resolve wager on boss death
                self._resolve_wager_win()
                if b in self.bosses:
                    self.bosses.remove(b); self.dynamic_tension = min(1.5, self.dynamic_tension + 0.1)
                    if len(self.bosses) == 0: self.ai_director.boss_active = False
        # --- Combat Variety: Escort ship update ---
        if self._escort_active and self._escort_ship:
            self._escort_ship.update()
            # Enemy bullets hitting escort
            for _eb in self.enemy_bullets[:]:
                if _eb.get("_dead"): continue
                if _eb["pos"].distance_to(self._escort_ship.pos) < self._escort_ship.radius:
                    self._escort_ship.health -= 3
                    self._escort_ship.hit_timer = 8
                    _eb["_dead"] = True
            # Check survive/destroy
            if self._escort_ship.pos.x > WIDTH + 50 or self._escort_ship.pos.x < -50:
                if self._escort_ship.health > 0:
                    self.app.save_data["credits"] += ESCORT_SURVIVE_CREDITS
                    for _ in range(ESCORT_SURVIVE_MATERIALS):
                        self.celestial_drops.append(CelestialDrop(pygame.Vector2(self._escort_ship.pos)))
                    self.obj_splash_timer = 120; self.obj_splash_text = "ESCORT SUCCESS!"
                    self.obj_splash_sub = f"+{ESCORT_SURVIVE_CREDITS}CR +{ESCORT_SURVIVE_MATERIALS} MATERIALS"
                    self.obj_splash_color = (100, 255, 150)
                    self.screen_flash = 8; self.flash_color = (100, 255, 150)
                self._escort_active = False; self._escort_ship = None
            elif self._escort_ship.health <= 0:
                self.floating_texts.append({"pos": pygame.Vector2(self._escort_ship.pos), "vel": pygame.Vector2(0, -2), "text": "CARGO DESTROYED!", "life": 90, "color": (255, 50, 50), "_dmg": 15})
                for _ in range(15):
                    _ep = pygame.Vector2(self._escort_ship.pos) + pygame.Vector2(random.uniform(-20,20), random.uniform(-20,20))
                    self.particles.append([_ep, pygame.Vector2(random.uniform(-3,3), random.uniform(-3,3)), random.randint(15,30), (255, 150, 50)])
                self._escort_active = False; self._escort_ship = None
        # --- Combat Variety: Weapon mod pickup update ---
        for _wmp in self._weapon_mod_pickups[:]:
            _wmp.update()
            if _wmp.is_expired():
                self._weapon_mod_pickups.remove(_wmp); continue
            if _wmp.pos.distance_to(self.player_pos) < _wmp.radius + 15:
                _wmp.collected = True
                _wm = WEAPON_MODS[_wmp.mod_key]
                self._active_weapon_mod = {"key": _wmp.mod_key, "waves_left": _wm["duration_waves"], "data": _wm}
                self.floating_texts.append({"pos": pygame.Vector2(_wmp.pos), "vel": pygame.Vector2(0, -2), "text": f"WEAPON MOD: {_wm['name']}", "life": 90, "color": _wm["color"], "_dmg": 15})
                self._weapon_mod_pickups.remove(_wmp); continue
        # --- Combat Variety: Bounty behavior twists ---
        for e in self.enemies:
            _twist = getattr(e, '_bounty_twist', '')
            if _twist == "spawn_minions":
                if not hasattr(e, '_minion_timer'): e._minion_timer = 0
                e._minion_timer += 1
                if e._minion_timer >= 120:
                    e._minion_timer = 0
                    for _ in range(2):
                        _mp = pygame.Vector2(e.pos) + pygame.Vector2(random.uniform(-30,30), random.uniform(-30,30))
                        _me = Enemy((_mp.x, _mp.y), self.diff_mult, self.current_wave, enemy_type="tick")
                        _me.health = max(1, int(_me.health * 0.5)); _me.max_health = _me.health
                        self.enemies.append(_me)
            elif _twist == "armor_cycle":
                if not hasattr(e, '_armor_timer'): e._armor_timer = 0
                e._armor_timer += 1
                if e._armor_timer >= 180:
                    e._armor_timer = 0
                    _armors = ["UNARMORED", "SHIELDED", "ARMORED", "SWARM"]
                    _idx = (_armors.index(e.armor) + 1) % len(_armors) if e.armor in _armors else 0
                    e.armor = _armors[_idx]
            elif _twist == "clone_self":
                if not hasattr(e, '_clone_timer'): e._clone_timer = 0
                e._clone_timer += 1
                if e._clone_timer >= 200:
                    e._clone_timer = 0
                    _cp = pygame.Vector2(e.pos) + pygame.Vector2(random.uniform(-40,40), random.uniform(-40,40))
                    _clone = Enemy((_cp.x, _cp.y), self.diff_mult, self.current_wave, enemy_type=e.type)
                    _clone.health = 1; _clone.max_health = 1
                    _clone.color = (e.color[0] // 2, e.color[1] // 2, e.color[2] // 2)
                    self.enemies.append(_clone)
            elif _twist == "teleport_spam":
                if not hasattr(e, '_tp_timer'): e._tp_timer = 0
                e._tp_timer += 1
                if e._tp_timer >= 60:
                    e._tp_timer = 0
                    e.pos = pygame.Vector2(self.player_pos) + pygame.Vector2(random.uniform(-150,150), random.uniform(-150,150))
                    e.pos.x = max(20, min(WIDTH - 20, e.pos.x))
                    e.pos.y = max(20, min(HEIGHT - 20, e.pos.y))
        # --- Combat Variety: Elite affix - phase_shift ---
        for e in self.enemies:
            if getattr(e, 'elite_affix', None) == "phase_shift":
                if not hasattr(e, '_phase_timer'): e._phase_timer = 0
                e._phase_timer += 1
                if e._phase_timer >= 150:
                    e._phase_timer = 0
                    e._affix_phase_active = True
                    e._phase_end = 30
                if getattr(e, '_affix_phase_active', False):
                    e._phase_end = getattr(e, '_phase_end', 0) - 1
                    if e._phase_end <= 0:
                        e._affix_phase_active = False
        # --- Combat Variety: Elite affix - haste_aura ---
        for e in self.enemies:
            if getattr(e, 'elite_affix', None) == "haste_aura":
                for _ally in self.enemies:
                    if _ally is not e and _ally.pos.distance_to(e.pos) < 100:
                        if not getattr(_ally, '_haste_boosted', False):
                            _ally._original_speed = _ally.max_speed
                            _ally.max_speed *= 1.3
                            _ally._haste_boosted = True
        # --- Game Theory: Update GT entities ---
        # Nemesis enemies
        for nem in self.nemesis_enemies[:]:
            nem.update(self.player_pos, self.enemy_bullets)
            # Player bullets hitting nemesis
            _npx, _npy = nem.pos.x, nem.pos.y
            for bul in self.bullets:
                if bul.get("_dead"): continue
                _ddx = _npx - bul["pos"].x; _ddy = _npy - bul["pos"].y
                _cr = nem.radius + (bul.get("aoe", 0) * 0.5)
                if _ddx * _ddx + _ddy * _ddy < _cr * _cr:
                    did_dmg = self.apply_damage_logic(nem, bul)
                    if did_dmg and bul.get("drain") and self._drain_cd <= 0:
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self._drain_cd = DRAIN_COOLDOWN_FRAMES
                    if bul.get("pierce", 0) > 0: bul["pierce"] -= 1
                    else:
                        if bul.get("aoe", 0) > 0: self.create_explosion(bul["pos"].x, bul["pos"].y, radius=bul["aoe"])
                        bul["_dead"] = True
            _ddx = _npx - self.player_pos.x; _ddy = _npy - self.player_pos.y
            _cr = nem.radius + 10
            if _ddx * _ddx + _ddy * _ddy < _cr * _cr and self.i_frames <= 0:
                self.damage_player()
            if nem.health <= 0:
                _nem_cr = int(10 * NEMESIS_CONFIG["reward_credits_mult"])
                self.app.save_data["credits"] += _nem_cr
                self.floating_texts.append({"pos": pygame.Vector2(nem.pos.x, nem.pos.y - 20), "vel": pygame.Vector2(0, -2), "text": f"NEMESIS DESTROYED +{_nem_cr}CR", "life": 90, "color": NEMESIS_CONFIG["color_glow"], "_dmg": 20})
                self.screen_flash = 12; self.flash_color = NEMESIS_CONFIG["color_glow"]
                self.create_explosion(nem.pos.x, nem.pos.y, 30, NEMESIS_CONFIG["color"])
                if NEMESIS_CONFIG["reward_material"]:
                    self.celestial_drops.append(CelestialDrop(nem.pos))
                self.nemesis_enemies.remove(nem)
            elif nem.pos.y > HEIGHT + 60 or nem.pos.x < -60 or nem.pos.x > WIDTH + 60:
                self.nemesis_enemies.remove(nem)
        # Bounty hunters (pirate-path enemies)
        for bh in self.bounty_hunters[:]:
            bh.update(self.player_pos, self.enemy_bullets)
            for bul in self.bullets[:]:
                if bul.get("_dead"): continue
                if bh.pos.distance_to(bul["pos"]) < bh.radius + (bul.get("aoe", 0) / 2):
                    did_dmg = self.apply_damage_logic(bh, bul)
                    if bul.get("pierce", 0) > 0: bul["pierce"] -= 1
                    else:
                        if bul.get("aoe", 0) > 0: self.create_explosion(bul["pos"].x, bul["pos"].y, radius=bul["aoe"])
                        bul["_dead"] = True
            if bh.pos.distance_to(self.player_pos) < bh.radius + 10 and self.i_frames <= 0:
                self.damage_player()
            if bh.health <= 0:
                self.app.save_data["credits"] += bh.reward
                self.floating_texts.append({"pos": pygame.Vector2(bh.pos.x, bh.pos.y - 20), "vel": pygame.Vector2(0, -2), "text": f"BOUNTY HUNTER DEFEATED +{bh.reward}CR", "life": 90, "color": (255, 200, 100), "_dmg": 18})
                self.create_explosion(bh.pos.x, bh.pos.y, 25, REPUTATION_CONFIG["bounty_hunter_color"])
                # Bounty hunters drop good loot
                self.pickups.append(Pickup(bh.pos))
                self.celestial_drops.append(CelestialDrop(bh.pos))
                self.bounty_hunters.remove(bh)
            elif bh.pos.y > HEIGHT + 60:
                self.bounty_hunters.remove(bh)
        # Merc ships (ally / hostile / stealing)
        for merc in self.merc_ships[:]:
            if merc.destroyed:
                self.merc_ships.remove(merc); continue
            merc.update(self.player_pos, self._all_targets, self.ally_bullets, self.enemy_bullets)
            if merc.mode == "hostile":
                # Hostile merc shoots at player — treat like enemy
                if merc.pos.distance_to(self.player_pos) < merc.radius + 10 and self.i_frames <= 0:
                    self.damage_player()
                # Player can shoot hostile mercs
                for bul in self.bullets[:]:
                    if bul.get("_dead"): continue
                    if merc.pos.distance_to(bul["pos"]) < merc.radius:
                        merc.health -= bul["dmg"]; merc.hit_timer = 5; bul["_dead"] = True
                        if merc.health <= 0:
                            merc.destroyed = True
                            _merc_loot = random.randint(200, 400)
                            self.app.save_data["credits"] += _merc_loot
                            self.floating_texts.append({"pos": pygame.Vector2(merc.pos), "vel": pygame.Vector2(0, -2), "text": f"MERC DEFEATED +{_merc_loot}CR", "life": 80, "color": (255, 180, 50), "_dmg": 12})
                            self.create_explosion(merc.pos.x, merc.pos.y, 20, MERC_ENCOUNTER["color_hostile"])
            elif merc.mode == "stealing":
                # Steal pickups near merc
                for pk in self.pickups[:]:
                    if merc.pos.distance_to(pk.pos) < 60:
                        if random.random() < MERC_ENCOUNTER["steal_fraction"]:
                            self.pickups.remove(pk)
                            self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0, -1), "text": "STOLEN!", "life": 40, "color": (255, 150, 50)})
            # Merc leaves after some time
            if merc.pos.y > HEIGHT + 80 or merc.pos.y < -100:
                if merc in self.merc_ships: self.merc_ships.remove(merc)
        # Cleanup merc ally status after wave changes
        if self._merc_ally_active and not self.merc_ships:
            self._merc_ally_active = False
        if self._merc_stealing and not self.merc_ships:
            self._merc_stealing = False
        # Rep cargo ships (reputation events, not mission)
        for cs in self._rep_cargo_ships[:]:
            cs.update()
            if cs.destroyed:
                self._rep_cargo_ships.remove(cs)
                self._change_reputation(REPUTATION_CONFIG["destroy_friendly"], "cargo destroyed")
                continue
            if cs.survived:
                self._rep_cargo_ships.remove(cs)
                self._change_reputation(REPUTATION_CONFIG["protect_cargo"], "cargo protected")
                _cs_cr = 300
                if self._get_rep_bonus("cargo_loot_mult"):
                    _cs_cr = int(_cs_cr * self._get_rep_bonus("cargo_loot_mult"))
                self.app.save_data["credits"] += _cs_cr
                self.floating_texts.append({"pos": pygame.Vector2(cs.pos.x, HEIGHT // 2), "vel": pygame.Vector2(0, -2), "text": f"CARGO SAFE +{_cs_cr}CR", "life": 90, "color": (100, 255, 150)})
                continue
            # Enemy bullets hitting rep cargo
            for eb in self.enemy_bullets[:]:
                if eb.get("_dead"): continue
                if cs.pos.distance_to(eb["pos"]) < cs.radius:
                    cs.health -= eb.get("dmg", 1) * 2; cs.hit_timer = 5; eb["_dead"] = True
            # Player can destroy cargo (pirate path)
            for bul in self.bullets[:]:
                if bul.get("_dead"): continue
                if cs.pos.distance_to(bul["pos"]) < cs.radius:
                    cs.health -= bul["dmg"]; cs.hit_timer = 5; bul["_dead"] = True
        # Rep civilian pods
        for cp in self._rep_civilian_pods[:]:
            cp.update()
            if cp.destroyed:
                self._rep_civilian_pods.remove(cp); continue
            if cp.escaped:
                self._rep_civilian_pods.remove(cp)
                self._change_reputation(REPUTATION_CONFIG["save_civilian"], "civilian saved")
                _cp_cr = 200
                self.app.save_data["credits"] += _cp_cr
                self.floating_texts.append({"pos": pygame.Vector2(cp.pos.x, HEIGHT // 2), "vel": pygame.Vector2(0, -2), "text": f"CIVILIAN SAVED +{_cp_cr}CR", "life": 90, "color": (100, 255, 200)})
                continue
            # Enemy bullets hitting civilian
            for eb in self.enemy_bullets[:]:
                if eb.get("_dead"): continue
                if cp.pos.distance_to(eb["pos"]) < cp.radius:
                    cp.health -= eb.get("dmg", 1); cp.hit_timer = 5; eb["_dead"] = True
        # Reputation: Hero bonuses — emergency ally at low HP
        if self.reputation >= 7 and self.current_health <= 2 and not getattr(self, '_rep_emergency_spawned', False):
            _ea = AllyShip((self.player_pos.x + random.randint(-40, 40), self.player_pos.y - 60))
            self.ally_ships.append(_ea)
            self._rep_emergency_spawned = True
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 50), "vel": pygame.Vector2(0, -1.5), "text": "EMERGENCY REINFORCEMENTS!", "life": 90, "color": (100, 255, 200), "_dmg": 15})
        if self.current_health > 2:
            self._rep_emergency_spawned = False
        # Reputation: Pirate hijack chance on enemy kill
        # (handled inside enemy death loop above — placeholder for future integration)
        # Bullet physics
        for b in self.bullets[:]:
            if b.get("_dead"): continue
            b["life"] = b.get("life", 999) - 1
            # Gravity bullet pulls enemies
            if b.get("gravity"):
                for e in self.enemies:
                    d_to = b["pos"] - e.pos
                    if d_to.length() < 150 and d_to.length() > 0: e.vel += d_to.normalize() * 0.5
            # Cluster bomb splits
            if b.get("cluster") and b["life"] <= 0:
                _cb_n = b.get("cluster_count", 8)
                _cb_homing = b.get("cluster_homing", False)
                for i in range(_cb_n):
                    ang = (360/_cb_n)*i + random.uniform(-10,10); cd = pygame.Vector2(math.cos(math.radians(ang)), math.sin(math.radians(ang)))
                    self.bullets.append({"pos": pygame.Vector2(b["pos"]), "dir": cd, "dmg": b.get("cluster_dmg", 1), "spd": 8, "dmg_type": "EXPLOSIVE", "color": EXPLOSIVE_COLOR, "bounces": 0, "pierce": 0, "aoe": 30, "homing": _cb_homing, "life": 20})
            if b["life"] <= 0:
                if b.get("aoe",0) > 0: self.create_explosion(b["pos"].x, b["pos"].y, radius=b["aoe"])
                # Acid Pool: create dissolving zone on expiry (if it didn't hit anything)
                if b.get("acid_pool"):
                    self.burn_effects.append({"enemy": None, "timer": b["acid_pool_dur"], "dmg": b["acid_pool_dmg"],
                        "pos": pygame.Vector2(b["pos"]), "pool": True, "pool_rad": b.get("acid_pool_rad", 40),
                        "pool_color": "acid", "tick": 0})
                # Napalm: create burning pool on expiry
                if b.get("napalm_pool"):
                    self.burn_effects.append({"enemy": None, "timer": b["napalm_pool_dur"], "dmg": b["napalm_pool_dmg"],
                        "pos": pygame.Vector2(b["pos"]), "pool": True, "pool_rad": 50,
                        "pool_color": "fire", "tick": 0})
                b["_dead"] = True; continue
            if b.get("homing"):
                valid_targets = self._all_targets
                if len(valid_targets) > 0:
                    _bpx, _bpy = b["pos"].x, b["pos"].y
                    _best_e = None; _best_d2 = 160000  # 400*400
                    for e in valid_targets:
                        _ddx = e.pos.x - _bpx; _ddy = e.pos.y - _bpy
                        _d2 = _ddx * _ddx + _ddy * _ddy
                        if _d2 < _best_d2:
                            _best_d2 = _d2; _best_e = e
                    if _best_e:
                        d_vec = _best_e.pos - b["pos"]
                        if d_vec.length() > 0: b["dir"] = b["dir"].lerp(d_vec.normalize(), 0.1).normalize()
            # Proximity Fuse: explosive bullets auto-detonate near enemies
            if "Proximity Fuse" in self.active_synergies and b.get("dmg_type") == "EXPLOSIVE" and not b.get("shrapnel") and not b.get("fragment"):
                _bpx, _bpy = b["pos"].x, b["pos"].y
                for e in self._all_targets:
                    _ddx = e.pos.x - _bpx; _ddy = e.pos.y - _bpy
                    if _ddx * _ddx + _ddy * _ddy < 2500:
                        self.create_explosion(b["pos"].x, b["pos"].y, radius=max(b.get("aoe", 0), 40))
                        self.apply_damage_logic(e, b)
                        self.syn_float("PROX!", b["pos"] + pygame.Vector2(0, -10), EXPLOSIVE_COLOR, "prox", 25)
                        b["_dead"] = True
                        break
                else:
                    b["pos"] += b["dir"] * b["spd"]
            else:
                b["pos"] += b["dir"] * b["spd"]
            if b.get("_dead"): continue
            if not self.app.screen.get_rect().collidepoint(b["pos"]):
                _has_bounce = b.get("bounces", 0) > 0
                # Run perk: Ricochet — give 1 free bounce if none
                if not _has_bounce and "ricochet" in self.run_perks and not b.get("_ricocheted"):
                    b["bounces"] = 1; _has_bounce = True; b["_ricocheted"] = True
                if _has_bounce:
                    b["bounces"] -= 1
                    if b["pos"].x <= 0 or b["pos"].x >= WIDTH: b["dir"].x *= -1
                    if b["pos"].y <= 0 or b["pos"].y >= HEIGHT: b["dir"].y *= -1
                    b["pos"].x = max(1, min(WIDTH-1, b["pos"].x)); b["pos"].y = max(1, min(HEIGHT-1, b["pos"].y))
                else:
                    b["_dead"] = True
            # Trail tracking for heavy weapons (stored positions for draw-time trails)
            if not b.get("_dead"):
                _wid = b.get("w_id", 0)
                if _wid in (10, 14, 15, 33):
                    _tr = b.get("trail")
                    if _tr is None: b["trail"] = [pygame.Vector2(b["pos"])]
                    else: _tr.append(pygame.Vector2(b["pos"])); del _tr[:-5]
        for eb in self.enemy_bullets[:]:
            if eb.get("_dead"): continue
            eb["pos"] += eb["dir"] * eb["spd"] * freeze_tension
            # Homing missile tracking
            if eb.get("homing") and eb["dir"].length() > 0:
                _to_player = self.player_pos - eb["pos"]
                if _to_player.length() > 0:
                    _target_dir = _to_player.normalize()
                    eb["dir"] = eb["dir"].lerp(_target_dir, min(1.0, eb["homing"])).normalize()
            # Lifetime decay for timed bullets (e.g. Ironclad trail)
            # Track owner id for AI reward attribution
            _eb_ai_id = id(eb.get("_owner")) if eb.get("_owner") else None
            if "life" in eb:
                eb["life"] -= 1
                if eb["life"] <= 0:
                    if not self._ai_disabled:
                        if not eb.get("_ai_near"): self.ai_system.report_miss(enemy_id=_eb_ai_id)
                        self.ai_director.report_shot_at_player()
                    eb["_dead"] = True; continue
            # Offscreen removal
            if eb["pos"].x < -50 or eb["pos"].x > WIDTH + 50 or eb["pos"].y < -50 or eb["pos"].y > HEIGHT + 50:
                if not self._ai_disabled:
                    if not eb.get("_ai_near"): self.ai_system.report_miss(enemy_id=_eb_ai_id)
                    self.ai_director.report_shot_at_player()
                eb["_dead"] = True; continue
            # AI near-miss detection (within 40px but not hitting) — squared distance
            _eb_dx = eb["pos"].x - self.player_pos.x; _eb_dy = eb["pos"].y - self.player_pos.y
            _eb_d2 = _eb_dx * _eb_dx + _eb_dy * _eb_dy
            if _eb_d2 < 1600 and _eb_d2 >= 225 and not eb.get("_ai_near"):
                eb["_ai_near"] = True
                if not self._ai_disabled:
                    self.ai_system.report_near_miss(enemy_id=_eb_ai_id)
                    self.ai_director.report_near_miss()
            if _eb_d2 < 225 and self.i_frames <= 0:
                # Evasion Matrix: passive dodge chance
                if self._at_passive_dodge > 0 and random.random() < self._at_passive_dodge:
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + random.randint(-10, 10), self.player_pos.y - 15), "vel": pygame.Vector2(0, -2), "text": "EVADE!", "life": 30, "color": (100, 220, 255)})
                    eb["_dead"] = True; continue
                self.damage_player()
                self.ai_system.report_hit(enemy_id=_eb_ai_id)
                # Elite affix: vampiric — enemy heals 1 HP per hit on player
                _eb_owner = eb.get("_owner")
                if _eb_owner and getattr(_eb_owner, 'elite_affix', None) == "vampiric" and hasattr(_eb_owner, 'health') and hasattr(_eb_owner, 'max_health'):
                    _eb_owner.health = min(_eb_owner.max_health, _eb_owner.health + 1)
                eb["_dead"] = True
        # Player bullets can destroy enemy missiles
        for b in self.bullets:
            if b.get("_dead"): continue
            for eb in self.enemy_bullets:
                if eb.get("_dead") or not eb.get("_missile"): continue
                if b["pos"].distance_to(eb["pos"]) < 12:
                    eb["_dead"] = True; b["_dead"] = True
                    self.floating_texts.append({"pos": pygame.Vector2(eb["pos"]), "vel": pygame.Vector2(0, -2), "text": "MISSILE DOWN!", "life": 30, "color": (255, 200, 100), "_dmg": 5})
                    self.create_explosion(eb["pos"].x, eb["pos"].y, 6, MISSILE_COLOR)
                    break
        # Enemy laser beam damage checks
        for e in self.enemies:
            if not getattr(e, '_laser_active', False) or e._laser_firing <= 0: continue
            if e._laser_target is None: continue
            _beam_range = e._laser_cfg.get("range", 500)
            _to_p = self.player_pos - e.pos
            _proj = _to_p.dot(e._laser_target)
            if 0 < _proj < _beam_range:
                _closest = e.pos + e._laser_target * _proj
                if _closest.distance_to(self.player_pos) < 18 and self.i_frames <= 0:
                    if self._at_passive_dodge > 0 and random.random() < self._at_passive_dodge:
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 15), "vel": pygame.Vector2(0, -2), "text": "EVADE!", "life": 30, "color": (100, 220, 255)})
                    else:
                        self.damage_player()
                        self.screen_shake = 10
                    e._laser_firing = 0; e._laser_active = False
        # Sweep dead bullets (mark-and-sweep avoids O(n^2) list.remove)
        self.bullets = [b for b in self.bullets if not b.get("_dead")]
        self.enemy_bullets = [eb for eb in self.enemy_bullets if not eb.get("_dead")]
        self.ally_bullets = [ab for ab in self.ally_bullets if not ab.get("_dead")]
        # --- Merc squad updates (runs always, not just during missions) ---
        if self._merc_ships:
            for _ms in self._merc_ships[:]:
                if _ms.destroyed:
                    self._merc_ships.remove(_ms)
                    if _ms in self.ally_ships:
                        self.ally_ships.remove(_ms)
                    continue
                _ms.update(self.player_pos, self._all_targets, self.ally_bullets, merc_allies=self._merc_ships)
                # Enemy bullets hitting merc (squared distance, no sqrt)
                _ms_x, _ms_y, _ms_r = _ms.pos.x, _ms.pos.y, _ms.radius
                for _eb in self.enemy_bullets:
                    if _eb.get("_dead"): continue
                    _ebp = _eb["pos"]
                    _ddx = _ms_x - _ebp.x; _ddy = _ms_y - _ebp.y
                    _cr = _ms_r + 4
                    if _ddx * _ddx + _ddy * _ddy < _cr * _cr:
                        _ms.health -= _eb.get("dmg", 1); _ms.hit_timer = 5
                        _ms.take_hit(_ebp)
                        _eb["_dead"] = True
                # Enemies ramming merc (squared distance)
                for _e in self.enemies:
                    _ddx = _e.pos.x - _ms_x; _ddy = _e.pos.y - _ms_y
                    _cr = _e.radius + _ms_r
                    if _ddx * _ddx + _ddy * _ddy < _cr * _cr:
                        _ms.health -= 0.5; _ms.hit_timer = 3
                        _ms.take_hit(_e.pos)
        # --- Ally bullet updates (movement + collision, skip if mission handles it) ---
        if self.ally_bullets and not (self.mission_active and not self.mission_failed):
            for _ab in self.ally_bullets[:]:
                if _ab.get("_dead"): continue
                _ab["pos"] += _ab["dir"] * _ab["spd"]; _ab["life"] -= 1
                if _ab["life"] <= 0 or _ab["pos"].x < -20 or _ab["pos"].x > WIDTH+20 or _ab["pos"].y < -20 or _ab["pos"].y > HEIGHT+20:
                    if _ab.get("aoe", 0) > 0:
                        self._ally_nuke_explode(_ab["pos"].x, _ab["pos"].y, _ab["aoe"], _ab["dmg"])
                    _ab["_dead"] = True; continue
                _ab_hit = False
                _abp = _ab["pos"]; _abx, _aby = _abp.x, _abp.y
                for _e in self.enemies:
                    _ddx = _e.pos.x - _abx; _ddy = _e.pos.y - _aby
                    if _ddx * _ddx + _ddy * _ddy < _e.radius * _e.radius:
                        if _ab.get("aoe", 0) > 0:
                            self._ally_nuke_explode(_abx, _aby, _ab["aoe"], _ab["dmg"])
                        else:
                            _e.health -= _ab["dmg"]; _e.hit_timer = 5
                        _ab["_dead"] = True; _ab_hit = True; break
                if not _ab_hit and not _ab.get("_dead"):
                    for _b in self.bosses:
                        _ddx = _b.pos.x - _abx; _ddy = _b.pos.y - _aby
                        if _ddx * _ddx + _ddy * _ddy < _b.radius * _b.radius:
                            if _ab.get("aoe", 0) > 0:
                                self._ally_nuke_explode(_abx, _aby, _ab["aoe"], _ab["dmg"])
                            else:
                                _b.health -= _ab["dmg"]; _b.hit_timer = 5
                            _ab["_dead"] = True; break
        # --- Mission updates ---
        self._update_mission()
        if self.mission_complete_timer > 0:
            self.mission_complete_timer -= 1
            if self.mission_complete_timer <= 0:
                self.app.change_state("CAMPAIGN"); return
        if self.current_health <= 0:
            if self.has_last_stand:
                self.has_last_stand = False; self.current_health = 1; self.i_frames = 180
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0,-2), "text": "LAST STAND!", "life": 45, "color": HEALTH_COLOR, "_dmg": 18})
            else:
                if self.mission_active: self._fail_mission("Ship destroyed!")
                self.run_perks = []  # Reset rogue-lite perks on death
                self.active_curse = None  # Clear curse on death
                # Game Theory: resolve losses on death
                if self.gambit_all_in:
                    self.gambit_banked = GAMBIT_START_MULT  # ALL IN failed — lose everything
                self._resolve_wager_loss()
                # Store gambit banked for GameOverState reward calculation
                self.app.save_data["_gambit_banked_this_run"] = self.gambit_banked
                self.app.save_data["reputation"] = self.reputation
                self._record_run_history()
                # Persist AI learned data for next session
                self._save_ai_data()
                self.app.save_game(); self.app.change_state("GAME_OVER")

    def _build_ship_glow(self):
        """Build a cached radial gradient glow using numpy surfarray (fast)."""
        import numpy as np
        _r = SHIP_GLOW_RADIUS
        _sz = _r * 2
        _surf = pygame.Surface((_sz, _sz), pygame.SRCALPHA)
        _cr, _cg, _cb = SHIP_GLOW_COLOR
        _peak_a = SHIP_GLOW_PEAK_ALPHA
        # Build distance grid with numpy — ~1ms vs ~200ms for Python loops
        _y, _x = np.ogrid[-_r:_r, -_r:_r]
        _dist = np.sqrt(_x * _x + _y * _y).astype(np.float32)
        _t = np.clip(1.0 - _dist / _r, 0.0, 1.0)  # 1.0 center, 0.0 edge
        _alpha = (_peak_a * (_t ** 1.6)).astype(np.uint8)
        _bright = 1.0 + _t * 0.8
        _arr = pygame.surfarray.pixels3d(_surf)
        _arr[:, :, 0] = np.clip(_cr * _bright, 0, 255).astype(np.uint8).T
        _arr[:, :, 1] = np.clip(_cg * _bright, 0, 255).astype(np.uint8).T
        _arr[:, :, 2] = np.clip(_cb * _bright, 0, 255).astype(np.uint8).T
        del _arr
        _aa = pygame.surfarray.pixels_alpha(_surf)
        _aa[:] = _alpha.T
        del _aa
        return _surf

    def _get_bullet_sprite(self, w_id, color, dmg_type):
        """Pre-render and cache a bullet body sprite for a weapon. Returns (Surface, cx, cy)."""
        _key = w_id
        if _key in self._bullet_body_cache:
            return self._bullet_body_cache[_key]
        bc = color
        br = (min(255, bc[0]+100), min(255, bc[1]+100), min(255, bc[2]+100))
        dm = (bc[0]//2, bc[1]//2, bc[2]//2)
        # Determine body shape and size based on weapon
        if w_id == -1:  # Gravity Bomb — 12px outer + 6px ring + 3px core
            sz = 26; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, (60,20,100), (c, c), 12)
            pygame.draw.circle(s, (160,80,255), (c, c), 6, 2)
            pygame.draw.circle(s, (220,180,255), (c, c), 3)
        elif w_id == -2:  # Cluster bomb — 8px + 5px + 2px
            sz = 18; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, (64,40,12), (c, c), 8)
            pygame.draw.circle(s, bc, (c, c), 5)
            pygame.draw.circle(s, (255,255,200), (c, c), 2)
        elif w_id == -3:  # Nanite — 6px + 3px + 1px
            sz = 14; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, (40,120,40), (c, c), 6)
            pygame.draw.circle(s, (120,255,120), (c, c), 3)
            pygame.draw.circle(s, (200,255,200), (c, c), 1)
        elif w_id in (1, 7):  # Pulse Blaster, Phase Bolt — 4px body + 1px core
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, (255,255,255), (c, c), 1)
        elif w_id == 2:  # Heavy Cannon — 6px body + 3px core
            sz = 14; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 6); pygame.draw.circle(s, br, (c, c), 3)
        elif w_id == 3:  # Twin Needles — 2px bright dot
            sz = 6; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 4:  # Soul Siphon — 5px body + 2px core
            sz = 12; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 5); pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 5:  # Fury Chain — 3px bright
            sz = 8; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, br, (c, c), 3)
        elif w_id == 8:  # Command Pulse — 5px body + 2px core
            sz = 12; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 5); pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 9:  # Siege Mortar — 8px body + 4px core
            sz = 18; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 8); pygame.draw.circle(s, br, (c, c), 4)
        elif w_id == 10:  # Railgun — 3px white
            sz = 8; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, (255,255,255), (c, c), 3)
        elif w_id == 11:  # Shotgun — 3px bright + 1px white
            sz = 8; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, br, (c, c), 3); pygame.draw.circle(s, (255,255,255), (c, c), 1)
        elif w_id == 12:  # Tesla — 4px body + 2px core
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 14:  # Missile Pod — 4px + 1px white
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, (255,255,255), (c, c), 1)
        elif w_id == 15:  # Nuke — 10px + 6px + 3px
            sz = 22; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 10); pygame.draw.circle(s, br, (c, c), 6)
            pygame.draw.circle(s, (255,255,200), (c, c), 3)
        elif w_id == 16:  # Cryo-Caster — diamond + 1px core
            sz = 12; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.polygon(s, bc, [(c, c-5), (c+5, c), (c, c+5), (c-5, c)])
            pygame.draw.circle(s, (255,255,255), (c, c), 1)
        elif w_id == 18:  # Acid Pool — 6px + 3px
            sz = 14; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 6); pygame.draw.circle(s, br, (c, c), 3)
        elif w_id == 19:  # Flak — 4px + 2px
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 20:  # Plasma Caster — 8px dim + 5px + 2px white
            sz = 18; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, dm, (c, c), 8); pygame.draw.circle(s, bc, (c, c), 5)
            pygame.draw.circle(s, (255,255,255), (c, c), 2)
        elif w_id == 21:  # Ricochet Disc — 6px ring + 4px + 1px
            sz = 14; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, dm, (c, c), 6, 2); pygame.draw.circle(s, bc, (c, c), 4)
            pygame.draw.circle(s, (255,255,255), (c, c), 1)
        elif w_id == 22:  # Ion Disruptor — 4px + 2px
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 24:  # Void Fang — 4px + 1px
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, (255,220,255), (c, c), 1)
        elif w_id == 25:  # Hellfire Lance — 6px + 2px
            sz = 14; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 6); pygame.draw.circle(s, (255,255,200), (c, c), 2)
        elif w_id == 26:  # Loot Blaster — 3px + 1px
            sz = 8; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 3); pygame.draw.circle(s, (255,255,200), (c, c), 1)
        elif w_id == 27:  # Holy Lance — 5px + 1px white
            sz = 12; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 5); pygame.draw.circle(s, (255,255,255), (c, c), 1)
        elif w_id == 28:  # Venom Spike — 3px
            sz = 8; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 3)
        elif w_id == 29:  # Siege Breaker — 7px + 3px
            sz = 16; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 7); pygame.draw.circle(s, br, (c, c), 3)
        elif w_id == 30:  # Glitch Shot — square
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.rect(s, bc, (c-4, c-4, 8, 8)); pygame.draw.rect(s, br, (c-2, c-2, 4, 4))
        elif w_id == 32:  # Plasma Cutter — 2px bright
            sz = 6; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, br, (c, c), 2)
        elif w_id == 33:  # Ion Cannon — 10px dim + 7px + 4px + 2px white
            sz = 22; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, dm, (c, c), 10); pygame.draw.circle(s, bc, (c, c), 7)
            pygame.draw.circle(s, br, (c, c), 4); pygame.draw.circle(s, (255,255,255), (c, c), 2)
        elif w_id == 35:  # Napalm — 6px + 3px
            sz = 14; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 6); pygame.draw.circle(s, (255,160,40), (c, c), 3)
        elif w_id == 38:  # Gatling — 2px bright
            sz = 6; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, br, (c, c), 2)
        else:  # Fallback — 4px + 2px
            sz = 10; s = pygame.Surface((sz, sz), pygame.SRCALPHA); c = sz // 2
            pygame.draw.circle(s, bc, (c, c), 4); pygame.draw.circle(s, br, (c, c), 2)
        self._bullet_body_cache[_key] = (s, sz // 2, sz // 2)
        return self._bullet_body_cache[_key]

    def _get_particle_sprite(self, color, sz):
        """Pre-render and cache a particle dot. Returns (Surface, half_size)."""
        _key = (color[0], color[1], color[2], sz)
        if _key in self._particle_dot_cache:
            return self._particle_dot_cache[_key]
        _d = sz * 2
        _full = max(4, _d + _d + 2)
        s = pygame.Surface((_full, _full), pygame.SRCALPHA)
        _c = _full // 2
        if sz >= 2:
            dim = (color[0]//4, color[1]//4, color[2]//4)
            pygame.draw.circle(s, dim, (_c, _c), sz*2)
        pygame.draw.circle(s, color, (_c, _c), sz)
        self._particle_dot_cache[_key] = (s, _c)
        return self._particle_dot_cache[_key]

    def _get_enemy_bullet_sprite(self, color, bsize=3):
        """Pre-render and cache an enemy bullet sprite. Returns (Surface, half_size)."""
        _key = (color[0], color[1], color[2], bsize)
        if _key in self._enemy_bullet_cache:
            return self._enemy_bullet_cache[_key]
        sz = max(8, bsize * 2 + 4)
        s = pygame.Surface((sz, sz), pygame.SRCALPHA)
        c = sz // 2
        # Outer glow for larger bullets
        if bsize >= 4:
            _glow = (color[0] // 4, color[1] // 4, color[2] // 4)
            pygame.draw.circle(s, _glow, (c, c), bsize + 2)
        pygame.draw.circle(s, color, (c, c), bsize)
        _core = (min(255, color[0] + 100), min(255, color[1] + 60), min(255, color[2] + 60))
        pygame.draw.circle(s, _core, (c, c), max(1, bsize - 2))
        self._enemy_bullet_cache[_key] = (s, c)
        return self._enemy_bullet_cache[_key]

    # --- Curse Selection ---
    def _handle_curse_event(self, event):
        """Handle a single event during curse selection overlay."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1 and len(self.curse_options) >= 1:
                self._apply_curse(self.curse_options[0]); return
            elif event.key == pygame.K_2 and len(self.curse_options) >= 2:
                self._apply_curse(self.curse_options[1]); return
            elif event.key == pygame.K_3 or event.key == pygame.K_ESCAPE:
                self._apply_curse(None); return  # skip
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            _card_w, _card_h = 380, 200
            _total_w = len(self.curse_options) * _card_w + (len(self.curse_options) - 1) * 40
            _start_x = WIDTH // 2 - _total_w // 2
            _cy = HEIGHT // 2 - _card_h // 2
            for i, ck in enumerate(self.curse_options):
                _cx = _start_x + i * (_card_w + 40)
                if _cx <= mx <= _cx + _card_w and _cy <= my <= _cy + _card_h:
                    self._apply_curse(ck); return
            # Skip button
            _skip_x, _skip_y = WIDTH // 2 - 60, HEIGHT // 2 + 140
            if _skip_x <= mx <= _skip_x + 120 and _skip_y <= my <= _skip_y + 40:
                self._apply_curse(None); return

    def _update_curse_selection(self):
        pass  # Input now handled in handle_events -> _handle_curse_event

    def _apply_curse(self, curse_key):
        self.curse_selection_active = False
        self.curse_options = []
        if curse_key:
            self.active_curse = dict(WAVE_CURSES[curse_key])
            self.active_curse["_key"] = curse_key
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 50), "vel": pygame.Vector2(0, -1), "text": f"CURSE: {self.active_curse['name']}", "life": 120, "color": (255, 100, 100), "_dmg": 18})
        else:
            self.active_curse = None
        # Resume wave transition (re-enter the explore->combat transition)
        self._resume_wave_transition()

    def _resume_wave_transition(self):
        """Continue the explore-to-combat transition after curse selection."""
        self._wave_dmg_counts = {"KINETIC": 0, "ENERGY": 0, "EXPLOSIVE": 0, "ELEMENTAL": 0}
        self._wave_adapted = False
        self.wave_phase = "combat"
        self.wave_announce_timer = 90; self.last_chance_shown = False
        self._research_summary_triggered = False
        if self._supply_radar_dur > 0:
            self._supply_radar_timer = int(self._supply_radar_dur * FPS)
        self.enemies_to_spawn = min(40, 3 + int(self.current_wave * 1.0)) if self.current_wave <= 5 else min(40, 4 + int(self.current_wave * 1.2)); self.wave_timer = 0
        spawn_interval = max(400, 1500 - (self.current_wave * 80))
        spawn_interval = int(spawn_interval * (1.0 if self._ai_disabled else self.ai_director.spawn_mult))
        spawn_interval = max(300, min(2000, spawn_interval))
        pygame.time.set_timer(SPAWN_EVENT, spawn_interval)
        new_is_boss = (self.current_wave % 5 == 0)
        is_hazard = not new_is_boss and self.current_wave > 5 and self.current_wave % 8 == 0
        if self.current_wave <= 2: self.wave_type = "standard"
        elif new_is_boss: self.wave_type = "standard"
        elif is_hazard: self.wave_type = "hazard"
        else: self.wave_type = random.choice([k for k in WAVE_TYPES.keys() if k != "hazard"])
        if not is_hazard:
            if self.current_wave >= 3 and random.random() < 0.4:
                self.wave_modifier = random.choice([k for k in WAVE_MODIFIERS.keys() if k != "none"])
            else: self.wave_modifier = "none"
            if self.wave_modifier == "dense": self.enemies_to_spawn = int(self.enemies_to_spawn * 1.5)
            # Wave type enemy count multiplier (swarm_rush)
            _wt = WAVE_TYPES.get(self.wave_type, {})
            if _wt.get("enemy_count_mult"):
                self.enemies_to_spawn = min(80, int(self.enemies_to_spawn * _wt["enemy_count_mult"]))
            if self.active_curse and self.active_curse.get("enemy_count_mult"):
                self.enemies_to_spawn = int(self.enemies_to_spawn * self.active_curse["enemy_count_mult"])
            if new_is_boss: self.wave_env = "normal"
            else:
                _env_keys = list(WAVE_ENV_WEIGHTS.keys()); _env_wts = [WAVE_ENV_WEIGHTS[k] for k in _env_keys]
                self.wave_env = random.choices(_env_keys, weights=_env_wts, k=1)[0]
            # Forced overrides
            if self._forced_env:
                self.wave_env = self._forced_env
                self._forced_env = None
            if self._forced_modifier:
                self.wave_modifier = self._forced_modifier
                self._forced_modifier = None
            _env_data = WAVE_ENVIRONMENTS.get(self.wave_env, WAVE_ENVIRONMENTS["normal"])
            self._env_ast_density = _env_data["ast_density"]; self._env_tint = _env_data["tint"]
            # Dimensional Rift overrides (also applies to rift-entry wave setup)
            if self._rift_selection:
                _rift_tint = self._rift_effects.get("env_tint")
                if _rift_tint:
                    self._env_tint = _rift_tint
                _rift_count_m = self._rift_effects.get("enemy_count_mult")
                if _rift_count_m:
                    self.enemies_to_spawn = min(80, int(self.enemies_to_spawn * _rift_count_m))
                if self._rift_effects.get("chaos_modifiers"):
                    self.wave_modifier = random.choice([k for k in WAVE_MODIFIERS.keys() if k != "none"])
                if self._rift_effects.get("crystal_barriers"):
                    for _ci in range(8):
                        _ca = Asteroid()
                        _ca.indestructible = True
                        _ca.color = (100, 220, 255)
                        _ca.health = 9999
                        self.asteroids.append(_ca)
            # Environment announcement
            _env_ann = WAVE_ENV_ANNOUNCEMENTS.get(self.wave_env)
            if _env_ann:
                self.env_splash_timer = ENV_SPLASH_DURATION
                self.env_splash_text = _env_ann["text"]
                self.env_splash_color = _env_ann["color"]
            else:
                self.env_splash_timer = 0
            self.wave_objective = self.generate_objective(); self.objective_failed = False; self.obj_hide_timer = 0
            self.obj_bonus_mult = 2.0; self.obj_timer = self.wave_objective.get("time_limit", 0) * FPS
            self.obj_splash_timer = 120; self.obj_splash_text = f"OBJECTIVE: {self.wave_objective['label'].upper()}"; self.obj_splash_sub = ""; self.obj_splash_color = (100,255,150)

    # --- Perk Selection ---
    def _handle_perk_event(self, event):
        """Handle a single event during perk selection overlay."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1 and len(self.perk_options) >= 1:
                self._apply_perk(self.perk_options[0]); return
            elif event.key == pygame.K_2 and len(self.perk_options) >= 2:
                self._apply_perk(self.perk_options[1]); return
            elif event.key == pygame.K_3 and len(self.perk_options) >= 3:
                self._apply_perk(self.perk_options[2]); return
            elif event.key == pygame.K_ESCAPE or event.key == pygame.K_4:
                self.perk_selection_active = False; self.perk_options = []; return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            _n_cards = len(self.perk_options)
            _card_gap = 20
            _card_w = min(280, (WIDTH - 80 - (_n_cards - 1) * _card_gap) // _n_cards)
            _card_h = 200
            _total_w = _n_cards * _card_w + (_n_cards - 1) * _card_gap
            _start_x = WIDTH // 2 - _total_w // 2
            _cy = HEIGHT // 2 - _card_h // 2
            for i, pk in enumerate(self.perk_options):
                _cx = _start_x + i * (_card_w + _card_gap)
                if _cx <= mx <= _cx + _card_w and _cy <= my <= _cy + _card_h:
                    self._apply_perk(pk); return
            # Skip button
            _skip_x, _skip_y = WIDTH // 2 - 60, _cy + _card_h + 16
            if _skip_x <= mx <= _skip_x + 120 and _skip_y <= my <= _skip_y + 36:
                self.perk_selection_active = False; self.perk_options = []; return

    def _update_perk_selection(self):
        pass  # Input now handled in handle_events -> _handle_perk_event

    def _apply_perk(self, perk_key):
        self.perk_selection_active = False; self.perk_options = []
        if perk_key and perk_key not in self.run_perks:
            self.run_perks.append(perk_key)
            _p = RUN_PERKS[perk_key]
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 50), "vel": pygame.Vector2(0, -1), "text": f"PERK: {_p['name']}", "life": 120, "color": (100, 255, 200), "_dmg": 18})
            # Immediate effects
            if perk_key == "thick_skin":
                self.max_health += 2; self.current_health = min(self.current_health + 2, self.max_health)
            if perk_key == "overclock":
                self._run_perk_fire_mult = getattr(self, '_run_perk_fire_mult', 1.0) * 0.75
                self._run_perk_speed_mult = getattr(self, '_run_perk_speed_mult', 1.0) * 1.15

    # --- Pirate Negotiation ---
    def _generate_pirate_offer(self):
        """Generate 3 options: FIGHT, PAY RANSOM, TRADE TECH."""
        _credits = self.app.save_data["credits"]
        _ransom_cost = min(max(200, int(_credits * 0.3)), 1000)
        return [
            {"key": "fight", "label": "FIGHT", "desc": "Engage the pirate in combat", "color": (255, 80, 80), "detail": "Defeat for 500cr + materials + alien tech discovery"},
            {"key": "pay", "label": f"PAY RANSOM ({_ransom_cost}cr)", "desc": "Pay credits to avoid combat", "color": (255, 220, 80), "detail": f"Lose {_ransom_cost} credits. Pirate leaves peacefully", "cost": _ransom_cost},
            {"key": "trade", "label": "TRADE TECH", "desc": "Exchange random materials for safe passage", "color": (100, 200, 255), "detail": "Lose 2 random materials. Pirate shares intel (+5% crit this run)"},
        ]

    def _handle_pirate_negotiate_event(self, event):
        """Handle input during pirate negotiation overlay."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                self._resolve_pirate_negotiate("fight"); return
            elif event.key == pygame.K_2:
                self._resolve_pirate_negotiate("pay"); return
            elif event.key == pygame.K_3:
                self._resolve_pirate_negotiate("trade"); return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            _card_w, _card_h = 350, 140
            _total_w = 3 * _card_w + 2 * 20
            _start_x = WIDTH // 2 - _total_w // 2
            _cy = HEIGHT // 2 - _card_h // 2 + 30
            for i, opt in enumerate(self._pirate_negotiate_options or []):
                _cx = _start_x + i * (_card_w + 20)
                if _cx <= mx <= _cx + _card_w and _cy <= my <= _cy + _card_h:
                    self._resolve_pirate_negotiate(opt["key"]); return

    def _resolve_pirate_negotiate(self, choice):
        """Apply the chosen pirate negotiation outcome."""
        self._pirate_negotiate_active = False
        _pm = self._pirate_marauder_ref
        if choice == "fight":
            # Just close overlay — pirate stays and fights
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "ENGAGING PIRATE!", "life": 60, "color": (255, 80, 80), "_dmg": 18})
        elif choice == "pay":
            _cost = 0
            for opt in (self._pirate_negotiate_options or []):
                if opt["key"] == "pay": _cost = opt.get("cost", 300); break
            if self.app.save_data["credits"] >= _cost:
                self.app.save_data["credits"] -= _cost
                # Remove pirate peacefully
                if _pm and _pm in self.enemies: self.enemies.remove(_pm)
                self._pirate_marauder_active = False; self._pirate_marauder_ref = None
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": f"RANSOM PAID -{_cost}CR", "life": 80, "color": (255, 220, 80), "_dmg": 15})
            else:
                # Can't afford — forced to fight
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "NOT ENOUGH CREDITS - FIGHT!", "life": 60, "color": (255, 80, 80), "_dmg": 15})
        elif choice == "trade":
            # Trade 2 random materials for safe passage + crit bonus
            _inv = self.app.save_data.get("celestial_inventory", {})
            _available = [k for k, v in _inv.items() if v > 0]
            _traded = 0
            for _ in range(2):
                if _available:
                    _mat = random.choice(_available)
                    _inv[_mat] = max(0, _inv[_mat] - 1)
                    if _inv[_mat] <= 0: _available.remove(_mat)
                    _traded += 1
            if _traded > 0:
                # Remove pirate, grant crit bonus
                if _pm and _pm in self.enemies: self.enemies.remove(_pm)
                self._pirate_marauder_active = False; self._pirate_marauder_ref = None
                self._pirate_crit_bonus = getattr(self, '_pirate_crit_bonus', 0) + 0.05
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "TECH TRADED +5% CRIT", "life": 80, "color": (100, 200, 255), "_dmg": 15})
            else:
                # No materials — forced to fight
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "NO MATERIALS - FIGHT!", "life": 60, "color": (255, 80, 80), "_dmg": 15})
        self._pirate_negotiate_options = None

    def _draw_floating_texts(self, screen):
        """Draw floating damage/status text with 3-tier font scaling."""
        _f_sm = self._f_small
        _f_md = self._f_float_big
        _f_lg = self._f_big
        for ft in self.floating_texts:
            # Nuke ring explosion effect
            if ft.get("_nuke_ring"):
                _nr = ft["_nuke_ring"]
                _nr_life = ft["life"]
                _nr_pct = 1.0 - (_nr_life / 20.0)  # 0→1 as it expands
                _nr_r = int(_nr * _nr_pct)
                _nr_alpha = max(0, int(255 * (_nr_life / 20.0)))
                _nr_col = (min(255, int(255 * (_nr_life / 20.0))),
                           min(255, int(160 * (_nr_life / 20.0))),
                           min(255, int(40 * (_nr_life / 20.0))))
                _nr_x, _nr_y = int(ft["pos"].x), int(ft["pos"].y)
                if _nr_r > 2:
                    pygame.draw.circle(screen, _nr_col, (_nr_x, _nr_y), _nr_r, 3)
                    if _nr_r > 8:
                        _nr_inner = (min(255, _nr_col[0] // 2), min(255, _nr_col[1] // 2), _nr_col[2] // 3)
                        pygame.draw.circle(screen, _nr_inner, (_nr_x, _nr_y), _nr_r - 4, 1)
                continue
            txt = ft["text"]
            _ft_dmg = ft.get("_dmg", 0)
            if _ft_dmg >= 15:
                fnt = _f_lg
                ft["vel"].y = min(ft["vel"].y, -3.5)
            elif _ft_dmg >= 5 or any(kw in txt for kw in ("PERFECT", FLOAT_WEAK_TEXT, FLOAT_IMMUNE_TEXT, FLOAT_RESIST_TEXT, "CRIT", "REVIVED", "DATA CORE", "BLOCKED", "DESTROYED")):
                fnt = _f_md
            else:
                fnt = _f_sm
            _ft_scale = 1.0
            if _ft_dmg >= 15 and ft["life"] > 40:
                _ft_scale = 1.0 + (ft["life"] - 40) * 0.03
            txt_s = self._txt(fnt, txt, ft["color"])
            if _ft_scale > 1.01:
                _sw = int(txt_s.get_width() * _ft_scale)
                _sh = int(txt_s.get_height() * _ft_scale)
                txt_s = pygame.transform.scale(txt_s, (_sw, _sh))
            tx = int(ft["pos"].x - txt_s.get_width() // 2)
            ty = int(ft["pos"].y)
            tx = max(4, min(tx, WIDTH - txt_s.get_width() - 4))
            ty = max(2, min(ty, HEIGHT - txt_s.get_height() - 2))
            sh_s = self._txt(fnt, txt, (0, 0, 0))
            if _ft_scale > 1.01:
                sh_s = pygame.transform.scale(sh_s, (_sw, _sh))
            screen.blit(sh_s, (tx + 1, ty + 1))
            screen.blit(txt_s, (tx, ty))

    def _draw_overlay_bg(self, screen, alpha=OVERLAY_ALPHA_DARK):
        """Draw dark semi-transparent overlay background. Caches the surface."""
        self._overlay_bg_surf.fill((0, 0, 0, alpha))
        screen.blit(self._overlay_bg_surf, (0, 0))

    def draw(self, screen):
        if self.screen_shake > 0:
            _rnd_x = random.randint(-self.screen_shake, self.screen_shake)
            _rnd_y = random.randint(-self.screen_shake, self.screen_shake)
            _dir_x = int(self.shake_dir.x * self.screen_shake * 0.5)
            _dir_y = int(self.shake_dir.y * self.screen_shake * 0.5)
            sx = _rnd_x + _dir_x; sy = _rnd_y + _dir_y
        else:
            sx = 0; sy = 0
        _ft = self._frame_ticks
        # Lightning lines
        for ll in self.lightning_lines[:]:
            if len(ll["pts"]) >= 2:
                pts = [(int(p.x+sx), int(p.y+sy)) for p in ll["pts"]]
                pygame.draw.lines(screen, ll["color"], False, pts, 2)
        # Ground pools (acid, napalm, synergy) - draw directly to screen
        for burn in self.burn_effects:
            if burn.get("pool"):
                pp = burn["pos"]; px_a, py_a = int(pp.x + sx), int(pp.y + sy)
                _max_t = max(1, burn.get("_max_timer", burn["timer"]))
                if "_max_timer" not in burn: burn["_max_timer"] = burn["timer"]
                alpha_f = min(1.0, burn["timer"] / _max_t)
                _pt = burn.get("pool_color", "acid")
                _pr = burn.get("pool_rad", 40)
                if _pt == "fire":
                    # Napalm pool — orange/red fire
                    col_outer = (int(180*alpha_f), int(60*alpha_f), int(10*alpha_f))
                    col_inner = (int(255*alpha_f), int(120*alpha_f), int(20*alpha_f))
                    col_bub = (int(255*alpha_f), int(180*alpha_f), int(40*alpha_f))
                else:
                    # Acid pool — green
                    col_outer = (int(80*alpha_f), int(200*alpha_f), int(40*alpha_f))
                    col_inner = (int(100*alpha_f), int(255*alpha_f), int(60*alpha_f))
                    col_bub = (int(130*alpha_f), int(255*alpha_f), int(80*alpha_f))
                pygame.draw.circle(screen, col_outer, (px_a, py_a), _pr)
                pygame.draw.circle(screen, col_inner, (px_a, py_a), max(5, _pr - 15))
                t = self._frame_ticks * 0.003
                for i in range(4):
                    bx_a = int(px_a + math.cos(t + i * 1.57) * (_pr * 0.35))
                    by_a = int(py_a + math.sin(t + i * 1.57 + 0.5) * (_pr * 0.35))
                    pygame.draw.circle(screen, col_bub, (bx_a, by_a), 3)
        # Deployed turrets (Gatling w38 + devices)
        for _turret in self._deployed_turrets:
            _tp = _turret["pos"]; _tx, _ty = int(_tp.x + sx), int(_tp.y + sy)
            _t_alpha = min(1.0, _turret["timer"] / 60.0)  # fade out in last second
            _t_type = _turret.get("type", "gatling")
            _t_base_col = _turret.get("color", (220, 200, 150))

            if _t_type == "gatling":
                _t_col = (int(220 * _t_alpha), int(200 * _t_alpha), int(150 * _t_alpha))
                _t_col_dark = (int(120 * _t_alpha), int(100 * _t_alpha), int(70 * _t_alpha))
                pygame.draw.circle(screen, _t_col_dark, (_tx, _ty), 10)
                pygame.draw.circle(screen, _t_col, (_tx, _ty), 7)
                pygame.draw.circle(screen, (int(50 * _t_alpha), int(45 * _t_alpha), int(30 * _t_alpha)), (_tx, _ty), _turret["radius"], 1)
                _tr2 = _turret["radius"] ** 2; _t_nearest = None; _t_bd2 = _tr2
                for e in self._all_targets:
                    _ddx = e.pos.x - _tp.x; _ddy = e.pos.y - _tp.y
                    _d2 = _ddx * _ddx + _ddy * _ddy
                    if _d2 < _t_bd2:
                        _t_bd2 = _d2; _t_nearest = e
                if _t_nearest:
                    _t_dir = (_t_nearest.pos - _tp)
                    if _t_dir.length() > 0:
                        _t_dir = _t_dir.normalize()
                        _bx, _by = int(_tx + _t_dir.x * 12), int(_ty + _t_dir.y * 12)
                        pygame.draw.line(screen, _t_col, (_tx, _ty), (_bx, _by), 3)

            elif _t_type == "missile_battery":
                # Triangle shape (missile launcher)
                _mc = (int(_t_base_col[0] * _t_alpha), int(_t_base_col[1] * _t_alpha), int(_t_base_col[2] * _t_alpha))
                _md = tuple(max(0, c // 2) for c in _mc)
                _pts = [(_tx, _ty - 10), (_tx - 8, _ty + 6), (_tx + 8, _ty + 6)]
                pygame.draw.polygon(screen, _md, _pts)
                pygame.draw.polygon(screen, _mc, _pts, 2)
                pygame.draw.circle(screen, _mc, (_tx, _ty), 4)
                # Range ring
                pygame.draw.circle(screen, (int(40 * _t_alpha), int(15 * _t_alpha), int(5 * _t_alpha)),
                    (_tx, _ty), _turret.get("radius", 350), 1)

            elif _t_type == "tesla_pylon":
                # Diamond shape + arc effect
                _ec = (int(_t_base_col[0] * _t_alpha), int(_t_base_col[1] * _t_alpha), int(_t_base_col[2] * _t_alpha))
                _ed = tuple(max(0, c // 2) for c in _ec)
                _pts = [(_tx, _ty - 12), (_tx + 8, _ty), (_tx, _ty + 12), (_tx - 8, _ty)]
                pygame.draw.polygon(screen, _ed, _pts)
                pygame.draw.polygon(screen, _ec, _pts, 2)
                # Electric arc visual
                _arc_t = self._frame_ticks * 0.05
                for _ai in range(3):
                    _ax = _tx + int(math.sin(_arc_t + _ai * 2.1) * 14)
                    _ay = _ty + int(math.cos(_arc_t + _ai * 2.1) * 14)
                    pygame.draw.line(screen, _ec, (_tx, _ty), (_ax, _ay), 1)
                # Chain lightning flash visual
                if _turret.get("_chain_flash", 0) > 0 and _turret.get("_chain_targets"):
                    _prev = pygame.Vector2(_tx, _ty)
                    for _ct_pos, _ct_e in _turret["_chain_targets"]:
                        _cx, _cy = int(_ct_pos.x + sx), int(_ct_pos.y + sy)
                        # Jagged line between targets
                        _mid_x = (_prev.x + _cx) // 2 + random.randint(-8, 8)
                        _mid_y = (_prev.y + _cy) // 2 + random.randint(-8, 8)
                        pygame.draw.line(screen, _ec, (int(_prev.x), int(_prev.y)), (int(_mid_x), int(_mid_y)), 2)
                        pygame.draw.line(screen, _ec, (int(_mid_x), int(_mid_y)), (_cx, _cy), 2)
                        _prev = pygame.Vector2(_cx, _cy)
                # Range ring
                pygame.draw.circle(screen, (int(20 * _t_alpha), int(35 * _t_alpha), int(50 * _t_alpha)),
                    (_tx, _ty), _turret.get("radius", 250), 1)

            elif _t_type == "shield_drone":
                # Orbiting circle with shield ring
                _sc = (int(_t_base_col[0] * _t_alpha), int(_t_base_col[1] * _t_alpha), int(_t_base_col[2] * _t_alpha))
                pygame.draw.circle(screen, _sc, (_tx, _ty), 6)
                pygame.draw.circle(screen, tuple(max(0, c // 2) for c in _sc), (_tx, _ty), 6, 1)
                # Shield ready indicator
                if _turret.get("shield_cd", 0) <= 0:
                    _pulse = abs(math.sin(self._frame_ticks * 0.06)) * 0.5 + 0.5
                    _pr = int(10 + _pulse * 4)
                    _pc = (int(80 * _pulse * _t_alpha), int(220 * _pulse * _t_alpha), int(255 * _pulse * _t_alpha))
                    pygame.draw.circle(screen, _pc, (_tx, _ty), _pr, 1)

            elif _t_type == "flame_sentry":
                # Square shape with flame particles
                _fc = (int(_t_base_col[0] * _t_alpha), int(_t_base_col[1] * _t_alpha), int(_t_base_col[2] * _t_alpha))
                _fd = tuple(max(0, c // 2) for c in _fc)
                pygame.draw.rect(screen, _fd, (_tx - 7, _ty - 7, 14, 14))
                pygame.draw.rect(screen, _fc, (_tx - 7, _ty - 7, 14, 14), 2)
                # Flame flicker particles
                for _fi in range(2):
                    _fx = _tx + random.randint(-4, 4)
                    _fy = _ty - 8 - random.randint(0, 6)
                    _f_col = (int(255 * _t_alpha), int((100 + random.randint(0, 80)) * _t_alpha), int(20 * _t_alpha))
                    pygame.draw.circle(screen, _f_col, (_fx, _fy), random.randint(1, 3))
                # Range ring
                pygame.draw.circle(screen, (int(40 * _t_alpha), int(20 * _t_alpha), int(5 * _t_alpha)),
                    (_tx, _ty), _turret.get("radius", 200), 1)
        # Particles — cached sprite blit (1 blit vs 1-2 draw.circle per particle)
        for p in self.particles:
            sz = max(1, p[2] // 5)
            px_p, py_p = int(p[0].x+sx), int(p[0].y+sy)
            _ps, _pc = self._get_particle_sprite(p[3], sz)
            screen.blit(_ps, (px_p - _pc, py_p - _pc))
        # Scrap/Salvage drops — cached sprite blit
        for sd in self.scrap_drops:
            dx, dy = int(sd["pos"].x+sx), int(sd["pos"].y+sy)
            sc = sd.get("color", SCRAP_COLOR)
            _sk = (sc[0], sc[1], sc[2])
            if _sk not in self._scrap_drop_cache:
                _ss = pygame.Surface((16, 16), pygame.SRCALPHA); _sc = 8
                dim_sc = (sc[0]//4, sc[1]//4, sc[2]//4)
                bright_sc = (min(255,sc[0]+80), min(255,sc[1]+80), min(255,sc[2]+80))
                pygame.draw.circle(_ss, dim_sc, (_sc, _sc), 7)
                pygame.draw.polygon(_ss, sc, [(_sc, _sc-4), (_sc+3, _sc), (_sc, _sc+4), (_sc-3, _sc)])
                pygame.draw.polygon(_ss, bright_sc, [(_sc, _sc-4), (_sc+3, _sc), (_sc, _sc+4), (_sc-3, _sc)], 1)
                self._scrap_drop_cache[_sk] = _ss
            screen.blit(self._scrap_drop_cache[_sk], (dx - 8, dy - 8))
        # Celestial drops — cached core sprite + outer ring
        for cd in self.celestial_drops:
            cx_d, cy_d = int(cd.pos.x+sx), int(cd.pos.y+sy)
            _ck = (cd.color[0], cd.color[1], cd.color[2])
            if _ck not in self._celestial_drop_cache:
                _cs = pygame.Surface((22, 22), pygame.SRCALPHA); _cc = 11
                dim_c = (cd.color[0]//4, cd.color[1]//4, cd.color[2]//4)
                bright = (min(255, cd.color[0]+100), min(255, cd.color[1]+100), min(255, cd.color[2]+100))
                pygame.draw.circle(_cs, dim_c, (_cc, _cc), 10)
                pygame.draw.circle(_cs, cd.color, (_cc, _cc), 5)
                pygame.draw.circle(_cs, bright, (_cc, _cc), 2)
                self._celestial_drop_cache[_ck] = _cs
            screen.blit(self._celestial_drop_cache[_ck], (cx_d - 11, cy_d - 11))
            # Outer pulse ring — single draw call (kept because it animates)
            pygame.draw.circle(screen, cd.color, (cx_d, cy_d), 9, 1)
        # Lost elements
        for le in self.lost_elements:
            le.draw(screen, sx, sy)
        # Wandering Traders
        for _wt in self.wandering_traders:
            _wt.draw(screen, sx, sy)
        # Lore Beacons
        for _lb in self.lore_beacons:
            _lb.draw(screen, sx, sy)
        # Asteroids
        for a in self.asteroids:
            a.draw(screen, sx, sy)
        # Derelicts
        for d in self.derelicts:
            d.draw(screen, sx, sy)
        # Enemies
        for e in self.enemies:
            e.draw(screen, sx, sy)
        # Bosses
        for b in self.bosses:
            b.draw(screen, sx, sy)
        # Escort ship
        if self._escort_active and self._escort_ship:
            self._escort_ship.draw(screen, sx, sy)
        # Weapon mod pickups
        for _wmp in self._weapon_mod_pickups:
            _wmp.draw(screen, sx, sy)
        # Equipment: Threat Detector - show enemy HP bars
        if self._equip_show_hp:
            _hp_bar_w = 24; _hp_bar_h = 3
            for e in self.enemies:
                _ex = int(e.pos.x + sx) - _hp_bar_w // 2
                _ey = int(e.pos.y + sy) - e.radius - 6
                _hp_pct = max(0.0, e.health / max(e.max_health, 1))
                pygame.draw.rect(screen, CLR_BAR_BG, (_ex, _ey, _hp_bar_w, _hp_bar_h))
                if _hp_pct > 0:
                    _hcol = get_hp_color(_hp_pct)
                    pygame.draw.rect(screen, _hcol, (_ex, _ey, int(_hp_bar_w * _hp_pct), _hp_bar_h))
            for b in self.bosses:
                _bx = int(b.pos.x + sx) - 30
                _by = int(b.pos.y + sy) - b.radius - 8
                _bp = max(0.0, b.health / max(b.max_health, 1))
                pygame.draw.rect(screen, CLR_BAR_BG, (_bx, _by, 60, 4))
                if _bp > 0:
                    _bcol = (80, 255, 80) if _bp > 0.5 else ((255, 200, 50) if _bp > 0.25 else (255, 60, 60))
                    pygame.draw.rect(screen, _bcol, (_bx, _by, int(60 * _bp), 4))
        # Supply: Radar Sweep - pulse ring around enemies while active
        if self._supply_radar_timer > 0:
            _radar_pulse = abs(math.sin(self._frame_ticks * 0.008)) * 0.6 + 0.4
            _radar_col = (int(50 * _radar_pulse), int(255 * _radar_pulse), int(100 * _radar_pulse))
            for e in self.enemies:
                _rx = int(e.pos.x + sx); _ry = int(e.pos.y + sy)
                pygame.draw.circle(screen, _radar_col, (_rx, _ry), e.radius + 8, 1)
        # Supply: Decoy Drone - holographic lure visual
        if self._supply_decoy_timer > 0 and self._supply_decoy_pos:
            _dx = int(self._supply_decoy_pos.x + sx); _dy = int(self._supply_decoy_pos.y + sy)
            _dp = abs(math.sin(self._frame_ticks * 0.006)) * 0.5 + 0.5
            _d_col = (int(100 * _dp), int(200 * _dp), int(255 * _dp))
            pygame.draw.circle(screen, (30, 60, 100), (_dx, _dy), 16)
            pygame.draw.circle(screen, _d_col, (_dx, _dy), 10, 2)
            pygame.draw.circle(screen, (180, 220, 255), (_dx, _dy), 4)
            pygame.draw.circle(screen, _d_col, (_dx, _dy), int(18 + 4 * _dp), 1)
        # Mission entities
        for ally in self.ally_ships: ally.draw(screen, sx, sy)
        for cargo in self.cargo_ships: cargo.draw(screen, sx, sy)
        for pod in self.civilian_pods: pod.draw(screen, sx, sy)
        for conv in self.convoy_ships: conv.draw(screen, sx, sy)
        # Game Theory entities
        for nem in self.nemesis_enemies: nem.draw(screen, sx, sy)
        for bh in self.bounty_hunters: bh.draw(screen, sx, sy)
        for merc in self.merc_ships:
            if not merc.destroyed: merc.draw(screen, sx, sy)
        for cs in self._rep_cargo_ships: cs.draw(screen, sx, sy)
        for cp in self._rep_civilian_pods: cp.draw(screen, sx, sy)
        for ab in self.ally_bullets:
            bx, by = int(ab["pos"].x+sx), int(ab["pos"].y+sy)
            _ab_owner = ab.get("owner")
            if _ab_owner == "strike":
                # Orange elongated streak
                _ab_dx, _ab_dy = ab["dir"].x * 6, ab["dir"].y * 6
                pygame.draw.line(screen, (255, 160, 40), (bx - int(_ab_dx), by - int(_ab_dy)), (bx, by), 3)
                pygame.draw.circle(screen, (255, 220, 120), (bx, by), 2)
            elif _ab_owner == "heavy":
                # Large blue-white round with glow
                pygame.draw.circle(screen, (60, 100, 180), (bx, by), 5)
                pygame.draw.circle(screen, (180, 210, 255), (bx, by), 3)
                pygame.draw.circle(screen, (230, 240, 255), (bx, by), 1)
            elif _ab_owner == "sniper":
                # Green laser bolt — short bright streak
                _ab_dx, _ab_dy = ab["dir"].x * 8, ab["dir"].y * 8
                pygame.draw.line(screen, (40, 180, 60), (bx - int(_ab_dx * 1.5), by - int(_ab_dy * 1.5)), (bx, by), 3)
                pygame.draw.line(screen, (120, 255, 140), (bx - int(_ab_dx), by - int(_ab_dy)), (bx, by), 1)
            elif _ab_owner == "swarm":
                # Small yellow dot (2px)
                pygame.draw.circle(screen, (255, 240, 80), (bx, by), 2)
            elif _ab_owner == "bomber":
                # Heavy nuke bomb — large glowing orb with pulsing ring
                _ft = pygame.time.get_ticks()
                _bp = abs(math.sin(_ft * 0.008)) * 0.3 + 0.7
                pygame.draw.circle(screen, (int(200 * _bp), int(60 * _bp), int(20 * _bp)), (bx, by), 7)
                pygame.draw.circle(screen, (255, 120, 40), (bx, by), 5)
                pygame.draw.circle(screen, (255, 200, 100), (bx, by), 2)
                pygame.draw.circle(screen, (255, 80, 30), (bx, by), 9, 1)
            else:
                # Default (mission allies)
                _abs, _abc = self._get_enemy_bullet_sprite(ab["color"])
                screen.blit(_abs, (bx - _abc, by - _abc))
        # --- Super Hull superpower visuals ---
        if self._is_super_hull and self._sp_active_timer > 0:
            _sp_col = self._super_hull_data.get("color", (255, 210, 80))
            _chassis = self.app.save_data["current_chassis"]
            _sp_ticks = pygame.time.get_ticks()
            if _chassis == "Titan" and self._sp_gravity_well_pos is not None:
                _gw = self._sp_gravity_well_pos
                _gwx, _gwy = int(_gw.x + sx), int(_gw.y + sy)
                _pulse = 0.5 + 0.5 * math.sin(_sp_ticks * ANIM_PULSE_FREQ * 3)
                _r = int(self._super_hull_data.get("sp_radius", 120) * (0.8 + 0.2 * _pulse))
                pygame.draw.circle(screen, _sp_col, (_gwx, _gwy), _r, 2)
                pygame.draw.circle(screen, _sp_col, (_gwx, _gwy), _r // 2, 1)
            elif _chassis == "Juggernaut":
                _sw_r = self._super_hull_data.get("sp_radius", 60)
                pygame.draw.circle(screen, _sp_col, (int(self.player_pos.x + sx), int(self.player_pos.y + sy)), _sw_r, 2)
            elif _chassis == "Wraith" and self._sp_clone_pos is not None:
                _cx, _cy = int(self._sp_clone_pos.x + sx), int(self._sp_clone_pos.y + sy)
                pygame.draw.circle(screen, _sp_col, (_cx, _cy), 12, 2)
                pygame.draw.circle(screen, _sp_col, (_cx, _cy), 6, 0)
                pygame.draw.line(screen, _sp_col, (int(self.player_pos.x + sx), int(self.player_pos.y + sy)), (_cx, _cy), 1)
            elif _chassis == "Harbinger":
                for e in self.enemies:
                    if getattr(e, '_sp_ignited', False) and getattr(e, '_sp_ignite_timer', 0) > 0:
                        _ex, _ey = int(e.pos.x + sx), int(e.pos.y + sy)
                        pygame.draw.circle(screen, (255, 80, 40), (_ex, _ey), e.radius + 4, 1)
        # Guided Laser Array beam visual
        if "Guided Laser Array" in self.equipped_devices and self._guided_laser_target is not None:
            _glt = self._guided_laser_target
            if not getattr(_glt, 'destroyed', True) and hasattr(_glt, 'pos'):
                _gl_sx, _gl_sy = int(self.player_pos.x + sx), int(self.player_pos.y + sy)
                _gl_ex, _gl_ey = int(_glt.pos.x + sx), int(_glt.pos.y + sy)
                # 3-point bezier curve for guided beam effect
                _gl_mx = (_gl_sx + _gl_ex) // 2 + int(math.sin(pygame.time.get_ticks() * 0.01) * 20)
                _gl_my = (_gl_sy + _gl_ey) // 2 + int(math.cos(pygame.time.get_ticks() * 0.013) * 15)
                # Draw as 2 line segments through control point
                pygame.draw.line(screen, (80, 200, 255), (_gl_sx, _gl_sy), (_gl_mx, _gl_my), 2)
                pygame.draw.line(screen, (120, 220, 255), (_gl_mx, _gl_my), (_gl_ex, _gl_ey), 2)
        # Player bullets — cached body sprite blit + trail line (1 blit + 0-1 draw.line per bullet)
        # Trail length lookup: weapon_id -> (trail_length, trail_thickness, trail_color_mode)
        # trail_color_mode: 0=dim, 1=custom color tuple
        _bti = self._bullet_trail_info
        for b in self.bullets:
            bx, by = int(b["pos"].x+sx), int(b["pos"].y+sy)
            _wid = b.get("w_id", 0)
            if b.get("gravity"):
                _bs, _cx, _cy = self._get_bullet_sprite(-1, (160,80,255), "ENERGY")
                screen.blit(_bs, (bx - _cx, by - _cy))
            elif b.get("cluster"):
                _bs, _cx, _cy = self._get_bullet_sprite(-2, EXPLOSIVE_COLOR, "EXPLOSIVE")
                screen.blit(_bs, (bx - _cx, by - _cy))
            elif b.get("nanite"):
                _bs, _cx, _cy = self._get_bullet_sprite(-3, (120,255,120), "ELEMENTAL")
                screen.blit(_bs, (bx - _cx, by - _cy))
            elif b.get("ion_charge", 0) > 0.5:
                # Ion Cannon charged shot: glowing energy orb scaled by charge
                _ic_ch = b["ion_charge"]
                _ic_r = int(4 + _ic_ch * 6)  # 4px at half charge, 10px at full
                pygame.draw.circle(screen, (200, 240, 255), (bx, by), _ic_r + 2, 0)
                pygame.draw.circle(screen, (50, 200, 255), (bx, by), _ic_r, 0)
                pygame.draw.circle(screen, (255, 255, 255), (bx, by), max(2, _ic_r // 2), 0)
            else:
                _bc = b["color"]; _dim = (_bc[0]//2, _bc[1]//2, _bc[2]//2)
                # Trail afterimage for heavy weapons
                _trail = b.get("trail")
                if _trail and len(_trail) >= 2:
                    _p1 = _trail[0]; _pL = _trail[-1]
                    pygame.draw.line(screen, _dim, (int(_p1.x+sx), int(_p1.y+sy)), (int(_pL.x+sx), int(_pL.y+sy)), 2)
                # Weapon trail line (direction-based)
                _dl = b["dir"].length() > 0
                if _dl and _wid in _bti:
                    _tl, _tw, _tcm = _bti[_wid]
                    if _wid == 5:  # Fury Chain dynamic trail
                        _hp_pct = self.current_health / max(1, self.max_health)
                        _tl = int(14 + (1.0 - _hp_pct) * 24)
                        _tcm = _bc
                    te = b["pos"] - b["dir"] * _tl
                    _tc = _dim if _tcm == 0 else _tcm
                    pygame.draw.line(screen, _tc, (bx, by), (int(te.x+sx), int(te.y+sy)), _tw)
                    # Railgun double-line (bright inner)
                    if _wid == 10:
                        _br = (min(255,_bc[0]+100), min(255,_bc[1]+100), min(255,_bc[2]+100))
                        pygame.draw.line(screen, _br, (bx, by), (int(te.x+sx), int(te.y+sy)), 1)
                    # Hellfire inner line
                    elif _wid == 25:
                        pygame.draw.line(screen, (255,160,40), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    # Holy Lance inner line
                    elif _wid == 27:
                        pygame.draw.line(screen, (255,255,255), (bx, by), (int(te.x+sx), int(te.y+sy)), 1)
                elif _dl and _wid == 31:  # Ram Driver cone — dynamic shape, can't cache
                    tip = b["pos"] + b["dir"] * 10
                    _px = -b["dir"].y * 6; _py = b["dir"].x * 6
                    pygame.draw.polygon(screen, _bc, [
                        (int(tip.x+sx), int(tip.y+sy)),
                        (int(bx - b["dir"].x*3 + _px), int(by - b["dir"].y*3 + _py)),
                        (int(bx - b["dir"].x*3 - _px), int(by - b["dir"].y*3 - _py))])
                elif _dl and _wid == 37:  # Lightning Chain zigzag — dynamic
                    _perp = pygame.Vector2(-b["dir"].y, b["dir"].x) * 3
                    _zp = (bx, by)
                    for _zi in range(3):
                        _zn = b["pos"] - b["dir"] * (7 + _zi * 5) + _perp * (1 if _zi % 2 == 0 else -1)
                        _ze = (int(_zn.x+sx), int(_zn.y+sy))
                        pygame.draw.line(screen, _bc, _zp, _ze, 2)
                        _zp = _ze
                # Body sprite blit (1 blit replaces 2-4 draw.circle calls)
                _bs, _cx, _cy = self._get_bullet_sprite(_wid, _bc, b["dmg_type"])
                screen.blit(_bs, (bx - _cx, by - _cy))
        # Enemy bullets — cached sprite blit + behavior-specific trail
        for eb in self.enemy_bullets:
            ex, ey = int(eb["pos"].x+sx), int(eb["pos"].y+sy)
            ec = eb.get("color", ENEMY_COLOR)
            if eb.get("_missile"):
                # Missile: triangle pointing in direction of travel + smoke trail
                _md = eb["dir"]
                if _md.length() > 0:
                    _md = _md.normalize()
                    _perp = pygame.Vector2(-_md.y, _md.x)
                    _tip = (ex + int(_md.x * 6), ey + int(_md.y * 6))
                    _l = (ex - int(_md.x * 3 + _perp.x * 3), ey - int(_md.y * 3 + _perp.y * 3))
                    _r = (ex - int(_md.x * 3 - _perp.x * 3), ey - int(_md.y * 3 - _perp.y * 3))
                    pygame.draw.polygon(screen, ec, [_tip, _l, _r])
                    _trail_end = (ex - int(_md.x * 10), ey - int(_md.y * 10))
                    pygame.draw.line(screen, MISSILE_TRAIL_COLOR, (ex, ey), _trail_end, 2)
                continue
            _trail = eb.get("trail_len", 6)
            _bsz = eb.get("bsize", 3)
            _bw = eb.get("bwidth", 1)
            if eb["dir"].length() > 0:
                te = eb["pos"] - eb["dir"] * _trail
                _trail_col = (ec[0] // 3, ec[1] // 3, ec[2] // 3)
                pygame.draw.line(screen, _trail_col, (ex, ey), (int(te.x + sx), int(te.y + sy)), _bw)
                # Sniper-style long trails get a brighter mid-section
                if _trail >= 12:
                    _mid = eb["pos"] - eb["dir"] * (_trail * 0.5)
                    _mid_col = (ec[0] // 2, ec[1] // 2, ec[2] // 2)
                    pygame.draw.line(screen, _mid_col, (ex, ey), (int(_mid.x + sx), int(_mid.y + sy)), _bw + 1)
            _ebs, _ebc = self._get_enemy_bullet_sprite(ec, _bsz)
            screen.blit(_ebs, (ex - _ebc, ey - _ebc))
        # Enemy laser beams (charge telegraph + active beam)
        for e in self.enemies:
            if not getattr(e, '_laser_active', False): continue
            _esx, _esy = int(e.pos.x + sx), int(e.pos.y + sy)
            _lcfg = e._laser_cfg
            _lcolor = _lcfg.get("color", LASER_TELEGRAPH_COLOR)
            if e._laser_firing > 0 and e._laser_target:
                _lrange = _lcfg.get("range", 500)
                _lend = (int(e.pos.x + e._laser_target.x * _lrange + sx),
                         int(e.pos.y + e._laser_target.y * _lrange + sy))
                _lw = LASER_BEAM_WIDTH
                _lb_dim = (_lcolor[0] // 3, _lcolor[1] // 3, _lcolor[2] // 3)
                _lb_br = (min(255, _lcolor[0] + 120), min(255, _lcolor[1] + 120), min(255, _lcolor[2] + 120))
                pygame.draw.line(screen, _lb_dim, (_esx, _esy), _lend, _lw + 6)
                pygame.draw.line(screen, _lcolor, (_esx, _esy), _lend, _lw)
                pygame.draw.line(screen, (255, 255, 255), (_esx, _esy), _lend, max(1, _lw - 2))
                pygame.draw.circle(screen, _lb_br, (_esx, _esy), max(1, _lw))
            elif e._laser_charge > 0 and e._laser_target_preview:
                _tp = e._laser_target_preview
                _tpx, _tpy = int(_tp.x + sx), int(_tp.y + sy)
                _pulse = abs(math.sin(e._laser_charge * 0.15))
                _tc = (int(LASER_TELEGRAPH_COLOR[0] * _pulse), int(LASER_TELEGRAPH_COLOR[1] * _pulse), int(LASER_TELEGRAPH_COLOR[2] * _pulse))
                pygame.draw.line(screen, _tc, (_esx, _esy), (_tpx, _tpy), 1)
                _progress = e._laser_charge / LASER_CHARGE_FRAMES
                _dots = int(_progress * 5)
                for _di in range(_dots):
                    _dp = 0.2 + _di * 0.15
                    _dx = int(_esx + (_tpx - _esx) * _dp)
                    _dy = int(_esy + (_tpy - _esy) * _dp)
                    pygame.draw.circle(screen, LASER_TELEGRAPH_COLOR, (_dx, _dy), 2)
        # Laser beam — 3 layers + impact dot
        if self.laser_beam and self.laser_beam["life"] > 0:
            lc = self.laser_beam["color"]
            lw = self.laser_beam.get("width", 3)
            ls = (int(self.laser_beam["start"].x+sx), int(self.laser_beam["start"].y+sy))
            le = (int(self.laser_beam["end"].x+sx), int(self.laser_beam["end"].y+sy))
            _lb_br = (min(255,lc[0]+120), min(255,lc[1]+120), min(255,lc[2]+120))
            _lb_dim = (lc[0]//3, lc[1]//3, lc[2]//3)
            # Outer glow + core + bright center
            pygame.draw.line(screen, _lb_dim, ls, le, lw + 6)
            pygame.draw.line(screen, lc, ls, le, lw)
            pygame.draw.line(screen, (255,255,255), ls, le, max(1, lw - 2))
            # Impact and muzzle dots
            pygame.draw.circle(screen, (255,255,255), le, lw + 2)
            pygame.draw.circle(screen, _lb_br, ls, max(1, lw))
        # Pickups
        for pk in self.pickups:
            pk.draw(screen, sx, sy)
        # Space mines
        for sm in self.space_mines:
            sm.draw(screen, sx, sy)
        # Gravity wells
        for gw in self.gravity_wells:
            gw.draw(screen, sx, sy)
        # Player ship
        if self.i_frames <= 0 or (self.i_frames // 4) % 2 == 0:
            px, py = int(self.player_pos.x+sx+self.recoil_offset.x), int(self.player_pos.y+sy+self.recoil_offset.y)
            # Ship glow — draw cached radial gradient behind ship (normal alpha blit)
            if self._ship_glow_surf:
                screen.blit(self._ship_glow_surf, self._ship_glow_surf.get_rect(center=(px, py)))
            chassis_name = self.app.save_data["current_chassis"]
            chassis_lvl = self.app.save_data.get("chassis_levels", {}).get(chassis_name, 1)
            sprite = get_sprite("chassis", chassis_name, level=chassis_lvl)
            # Scale player ship 1/3 larger for visibility
            if sprite and (not hasattr(self, '_scaled_ship_sprite') or getattr(self, '_scaled_ship_chassis', '') != f"{chassis_name}_{chassis_lvl}"):
                _sw, _sh = sprite.get_width(), sprite.get_height()
                self._scaled_ship_sprite = pygame.transform.smoothscale(sprite, (int(_sw * 1.33), int(_sh * 1.33)))
                self._scaled_ship_chassis = f"{chassis_name}_{chassis_lvl}"
            if hasattr(self, '_scaled_ship_sprite'):
                sprite = self._scaled_ship_sprite
            _cloaked = self.cloak_timer > 0
            if sprite:
                _draw_sprite = sprite
                if abs(self.bank_angle) > 2:
                    _draw_sprite = pygame.transform.rotate(sprite, -self.bank_angle)
                if _cloaked:
                    _draw_sprite = _draw_sprite.copy()
                    _draw_sprite.set_alpha(60)
                rect = _draw_sprite.get_rect(center=(px, py))
                screen.blit(_draw_sprite, rect)
            else:
                # Fallback triangle
                pygame.draw.polygon(screen, (50, 200, 255), [(px, py-14), (px+10, py+10), (px-10, py+10)])
                pygame.draw.polygon(screen, (100, 220, 255), [(px, py-14), (px+10, py+10), (px-10, py+10)], 1)
            # Asteroid Drill active aura — simple rings + spinning lines
            if self.drill_active > 0:
                pygame.draw.circle(screen, (80, 55, 15), (px, py), 48, 2)
                pygame.draw.circle(screen, (255, 180, 60), (px, py), 40, 1)
                for i in range(4):
                    angle = _ft * 0.02 + i * 1.57
                    ex = px + math.cos(angle) * 35; ey = py + math.sin(angle) * 35
                    pygame.draw.line(screen, (255, 200, 80), (px, py), (int(ex), int(ey)), 2)
            # Ion Cannon charge bar (below ship during charging)
            if self._ion_charging and self._ion_charge > 0:
                _ic_pct = self._ion_charge / self._ion_max_charge
                _ic_bw = 40; _ic_bh = 4
                _ic_bx = px - _ic_bw // 2; _ic_by = py + 22
                pygame.draw.rect(screen, (20, 30, 50), (_ic_bx - 1, _ic_by - 1, _ic_bw + 2, _ic_bh + 2), 0, 2)
                _ic_fill_w = int(_ic_bw * _ic_pct)
                _ic_col = (50, 200, 255) if _ic_pct < 0.8 else (200, 255, 255) if _ic_pct < 1.0 else (255, 255, 255)
                pygame.draw.rect(screen, _ic_col, (_ic_bx, _ic_by, _ic_fill_w, _ic_bh), 0, 2)
                # Pulsing glow at full charge
                if _ic_pct >= 1.0:
                    pygame.draw.circle(screen, (50, 200, 255), (px, py - 18), int(16 + 4 * abs(math.sin(_ft * 0.01))), 2)
            # Adrenaline Rush active glow — pulsing bright ring (no filled circles)
            if getattr(self, "adrenaline_timer", 0) > 0:
                a_pulse = abs(math.sin(_ft * PULSE_FREQ_HUD)) * 0.5 + 0.5
                _adr_col = (int(255 * a_pulse), int(140 * a_pulse), int(40 * a_pulse))
                pygame.draw.circle(screen, _adr_col, (px, py), 24, 2)
            # Shield visual - animated hexagonal shield (draw directly)
            if self.shield_timer > 0:
                t = _ft * 0.002
                sc = SHIELD_COLOR
                for i in range(6):
                    a1 = math.radians(60 * i + t * 30)
                    a2 = math.radians(60 * (i+1) + t * 30)
                    p1 = (px + int(math.cos(a1)*24), py + int(math.sin(a1)*24))
                    p2 = (px + int(math.cos(a2)*24), py + int(math.sin(a2)*24))
                    pygame.draw.line(screen, sc, p1, p2, 2)
            # Ult active visual - per-ultimate distinct effects
            if self.ult_active_timer > 0:
                _uname = getattr(self, '_active_ult_name', '')
                _ucol = ULT_COLORS.get(_uname, ULT_COLOR)
                _ut = _ft * 0.001
                _u_pulse = 0.5 + 0.5 * math.sin(_ut * 6.0)
                if _uname == "Chronos Sphere":
                    # Expanding/contracting time rings + snowflake particles
                    for _ri in range(3):
                        _rr = 20 + _ri * 16 + int(6 * math.sin(_ut * 4.0 + _ri * 2.0))
                        pygame.draw.circle(screen, _ucol, (px, py), _rr, 1)
                    for _ci in range(12):
                        _ca = _ut * 1.5 + _ci * 0.524
                        _cr = 35 + int(5 * math.sin(_ut * 3.0 + _ci))
                        _cx = px + int(math.cos(_ca) * _cr); _cy = py + int(math.sin(_ca) * _cr)
                        pygame.draw.circle(screen, (150, 220, 255), (_cx, _cy), 2)
                elif _uname == "Aegis Core":
                    # Golden pulsing hexagonal shield
                    _ar = 28 + int(4 * _u_pulse)
                    _a_pts = [(px + int(math.cos(_ut * 2.0 + i * 1.047) * _ar), py + int(math.sin(_ut * 2.0 + i * 1.047) * _ar)) for i in range(6)]
                    pygame.draw.polygon(screen, _ucol, _a_pts, 2)
                    pygame.draw.circle(screen, (255, 240, 150), (px, py), _ar + 6, 1)
                elif _uname == "Death Blossom":
                    # Green spinning blade arcs
                    for _bi in range(6):
                        _ba = _ut * 8.0 + _bi * 1.047
                        _br = 30
                        _bx1 = px + int(math.cos(_ba) * 10); _by1 = py + int(math.sin(_ba) * 10)
                        _bx2 = px + int(math.cos(_ba) * _br); _by2 = py + int(math.sin(_ba) * _br)
                        pygame.draw.line(screen, _ucol, (_bx1, _by1), (_bx2, _by2), 2)
                    pygame.draw.circle(screen, (100, 255, 150), (px, py), 32, 1)
                elif _uname == "Blood Nova":
                    # Crimson pulsing aura with tendrils reaching outward
                    _br = 24 + int(10 * _u_pulse)
                    pygame.draw.circle(screen, _ucol, (px, py), _br, 2)
                    for _ti in range(8):
                        _ta = _ut * 3.0 + _ti * 0.785
                        _tlen = 20 + int(15 * math.sin(_ut * 5.0 + _ti * 1.5))
                        _tx = px + int(math.cos(_ta) * (_br + _tlen)); _ty = py + int(math.sin(_ta) * (_br + _tlen))
                        pygame.draw.line(screen, (255, 80, 80), (px + int(math.cos(_ta) * _br), py + int(math.sin(_ta) * _br)), (_tx, _ty), 1)
                elif _uname == "Rage Mode":
                    # Fiery orange-red flame aura with sparks
                    for _fi in range(10):
                        _fa = _ut * 5.0 + _fi * 0.628
                        _fr = 22 + int(12 * math.sin(_ut * 7.0 + _fi * 2.0))
                        _fx = px + int(math.cos(_fa) * _fr); _fy = py + int(math.sin(_fa) * _fr)
                        pygame.draw.circle(screen, _ucol, (_fx, _fy), 3)
                    pygame.draw.circle(screen, (255, 120, 30), (px, py), 26 + int(6 * _u_pulse), 2)
                elif _uname == "Fortress":
                    # Cyan reflective octagonal barrier
                    _fr = 32 + int(3 * _u_pulse)
                    _f_pts = [(px + int(math.cos(_ut * 1.0 + i * 0.785) * _fr), py + int(math.sin(_ut * 1.0 + i * 0.785) * _fr)) for i in range(8)]
                    pygame.draw.polygon(screen, _ucol, _f_pts, 2)
                    pygame.draw.polygon(screen, (180, 230, 255), _f_pts, 1)
                elif _uname == "Phase Shift":
                    # Flickering dimensional tears
                    _pr = 24 + int(8 * math.sin(_ut * 10.0))
                    if int(_ut * 15) % 3 != 0:
                        pygame.draw.circle(screen, _ucol, (px, py), _pr, 1)
                    for _pi in range(4):
                        _pa = _ut * 4.0 + _pi * 1.571
                        _pd = 20 + int(10 * math.sin(_ut * 6.0 + _pi))
                        _px2 = px + int(math.cos(_pa) * _pd); _py2 = py + int(math.sin(_pa) * _pd)
                        pygame.draw.line(screen, (200, 160, 255), (px, py), (_px2, _py2), 1)
                elif _uname == "Swarm Strike":
                    # Golden swarming dots orbiting fast
                    for _si in range(12):
                        _sa = _ut * 6.0 + _si * 0.524
                        _sr = 28 + int(8 * math.sin(_ut * 4.0 + _si * 1.3))
                        _sx = px + int(math.cos(_sa) * _sr); _sy = py + int(math.sin(_sa) * _sr)
                        pygame.draw.circle(screen, _ucol, (_sx, _sy), 2)
                    pygame.draw.circle(screen, (255, 240, 150), (px, py), 20, 1)
                elif _uname == "Orbital Cannon":
                    # Vertical beam column effect
                    _bw = 6 + int(4 * _u_pulse)
                    pygame.draw.rect(screen, (220, 220, 255), (px - _bw // 2, 0, _bw, py - 10))
                    pygame.draw.circle(screen, _ucol, (px, py), 18 + int(4 * _u_pulse), 2)
                    for _oi in range(5):
                        _oy = int(py * _oi / 5.0)
                        _ow = _bw + int(4 * math.sin(_ut * 8.0 + _oi * 2.0))
                        pygame.draw.rect(screen, (240, 240, 255), (px - _ow // 2, _oy, _ow, 2))
                elif _uname == "Void Rift":
                    # Dark purple swirling vortex
                    for _vi in range(16):
                        _va = _ut * 5.0 + _vi * 0.393
                        _vr = 10 + _vi * 2 + int(4 * math.sin(_ut * 3.0 + _vi))
                        _vx = px + int(math.cos(_va) * _vr); _vy = py + int(math.sin(_va) * _vr)
                        pygame.draw.circle(screen, _ucol, (_vx, _vy), max(1, 3 - _vi // 6))
                    pygame.draw.circle(screen, (120, 30, 180), (px, py), 14, 2)
                elif _uname == "Doomsday Pulse":
                    # Expanding fire rings
                    for _di in range(3):
                        _dr = 15 + _di * 14 + int(8 * math.sin(_ut * 5.0 + _di * 2.0))
                        pygame.draw.circle(screen, _ucol, (px, py), _dr, 2)
                    for _dsi in range(8):
                        _dsa = _ut * 4.0 + _dsi * 0.785
                        _dsr = 40 + int(6 * _u_pulse)
                        _dsx = px + int(math.cos(_dsa) * _dsr); _dsy = py + int(math.sin(_dsa) * _dsr)
                        pygame.draw.circle(screen, (255, 140, 50), (_dsx, _dsy), 3)
                elif _uname == "Plunder Storm":
                    # Amber rain lines falling around player
                    for _pli in range(8):
                        _plx = px - 40 + int((_pli * 11 + int(_ut * 50)) % 80)
                        _ply = int((_ut * 200 + _pli * 37) % 80) - 40 + py
                        pygame.draw.line(screen, _ucol, (_plx, _ply), (_plx + 1, _ply + 8), 2)
                    pygame.draw.circle(screen, (255, 200, 80), (px, py), 24, 1)
                elif _uname == "Divine Shield":
                    # Holy white-purple radiant cross + circle
                    _dsr = 30 + int(4 * _u_pulse)
                    pygame.draw.circle(screen, _ucol, (px, py), _dsr, 2)
                    pygame.draw.line(screen, (240, 220, 255), (px, py - _dsr - 6), (px, py + _dsr + 6), 2)
                    pygame.draw.line(screen, (240, 220, 255), (px - _dsr - 6, py), (px + _dsr + 6, py), 2)
                elif _uname == "Venom Burst":
                    # Toxic green bubbles expanding outward
                    for _vbi in range(10):
                        _vba = _ut * 4.0 + _vbi * 0.628
                        _vbr = 18 + int(16 * math.sin(_ut * 3.0 + _vbi * 1.8))
                        _vbx = px + int(math.cos(_vba) * _vbr); _vby = py + int(math.sin(_vba) * _vbr)
                        _vbs = 2 + int(2 * math.sin(_ut * 6.0 + _vbi))
                        pygame.draw.circle(screen, _ucol, (_vbx, _vby), max(1, _vbs), 1)
                    pygame.draw.circle(screen, (80, 200, 30), (px, py), 20, 1)
                elif _uname == "Meteor Strike":
                    # Fiery rocks falling indicator
                    _msr = 28 + int(6 * _u_pulse)
                    pygame.draw.circle(screen, _ucol, (px, py), _msr, 2)
                    for _mi in range(6):
                        _ma = _ut * 3.0 + _mi * 1.047
                        _mr = _msr + 8 + int(4 * math.sin(_ut * 5.0 + _mi))
                        _mx = px + int(math.cos(_ma) * _mr); _my = py + int(math.sin(_ma) * _mr)
                        pygame.draw.polygon(screen, (255, 160, 40), [(_mx, _my - 4), (_mx + 3, _my + 3), (_mx - 3, _my + 3)])
                elif _uname == "Mirror Image":
                    # Holographic afterimage copies
                    for _mii in range(3):
                        _mia = _ut * 3.0 + _mii * 2.094
                        _mir = 35 + int(5 * math.sin(_ut * 4.0 + _mii))
                        _mix = px + int(math.cos(_mia) * _mir); _miy = py + int(math.sin(_mia) * _mir)
                        pygame.draw.circle(screen, _ucol, (_mix, _miy), 5, 1)
                        pygame.draw.line(screen, (180, 230, 255), (px, py), (_mix, _miy), 1)
                elif _uname == "Unstoppable":
                    # Golden battering ram aura - forward-facing wedge + sparks
                    _usr = 30 + int(6 * _u_pulse)
                    pygame.draw.circle(screen, _ucol, (px, py), _usr, 2)
                    pygame.draw.circle(screen, (255, 220, 100), (px, py), _usr - 4, 1)
                    for _ui in range(6):
                        _ua = _ut * 6.0 + _ui * 1.047
                        _ux = px + int(math.cos(_ua) * (_usr + 4)); _uy = py + int(math.sin(_ua) * (_usr + 4))
                        pygame.draw.circle(screen, (255, 255, 150), (_ux, _uy), 2)
                else:
                    # Fallback: generic purple ring
                    pygame.draw.circle(screen, ULT_COLOR, (px, py), 30, 1)
        # Drone entities
        _ft = pygame.time.get_ticks()
        for _de in self.drone_entities:
            _dx, _dy = int(_de["pos"].x + sx), int(_de["pos"].y + sy)
            _is_bonus = _de.get("is_bonus", False)
            if _de["alive"]:
                _dsz = 7 if _is_bonus else 6
                _d_pts = [(_dx, _dy - _dsz), (_dx + _dsz, _dy), (_dx, _dy + _dsz), (_dx - _dsz, _dy)]
                _d_flash = _de.get("_hit_flash", 0)
                if _d_flash > 0:
                    _de["_hit_flash"] = _d_flash - 1
                    pygame.draw.polygon(screen, (255, 255, 255), _d_pts)
                    pygame.draw.polygon(screen, (255, 100, 100), _d_pts, 1)
                else:
                    _fill = DRONE_BONUS_COLOR if _is_bonus else DRONE_BASE_COLOR
                    _outline = DRONE_BONUS_OUTLINE if _is_bonus else DRONE_BASE_OUTLINE
                    pygame.draw.polygon(screen, _fill, _d_pts)
                    pygame.draw.polygon(screen, _outline, _d_pts, 1)
                    # Bonus drones get a subtle pulsing glow ring
                    if _is_bonus:
                        _glow_a = int(40 + 25 * math.sin(_ft * 0.005))
                        pygame.draw.circle(screen, DRONE_BONUS_GLOW, (_dx, _dy), _dsz + 4, 1)
                # HP bar underneath
                _dhp_w = 22; _dhp_h = 4
                _dhp_x = _dx - _dhp_w // 2; _dhp_y = _dy + _dsz + 4
                pygame.draw.rect(screen, (30, 15, 15), (_dhp_x - 1, _dhp_y - 1, _dhp_w + 2, _dhp_h + 2))
                pygame.draw.rect(screen, (60, 30, 30), (_dhp_x, _dhp_y, _dhp_w, _dhp_h))
                _dhp_fill = _de["hp"] / max(1, _de["max_hp"])
                _dhp_col = (100, 255, 100) if _dhp_fill > 0.5 else ((255, 200, 50) if _dhp_fill > 0.25 else (255, 80, 80))
                pygame.draw.rect(screen, _dhp_col, (_dhp_x, _dhp_y, max(1, int(_dhp_w * _dhp_fill)), _dhp_h))
            else:
                # Ghost outline for destroyed drones
                _dsz = 7 if _is_bonus else 6
                _d_pts = [(_dx, _dy - _dsz), (_dx + _dsz, _dy), (_dx, _dy + _dsz), (_dx - _dsz, _dy)]
                _ghost_col = (30, 60, 80) if _is_bonus else (80, 60, 30)
                pygame.draw.polygon(screen, _ghost_col, _d_pts, 1)
        # Copilot(s)
        self.copilot.draw(screen, self.player_pos + pygame.Vector2(sx, sy))
        if self.copilot2:
            self.copilot2.draw(screen, self.player_pos + pygame.Vector2(sx, sy))
        # Fog overlay - radial visibility around player (reuse cached surface)
        if self.wave_modifier == "fog":
            self._fog_surf.fill((0, 0, 0, 160))
            px_f, py_f = int(self.player_pos.x), int(self.player_pos.y)
            for r in range(220, 0, -20):  # reduced from step=5 to step=20 (11 circles vs 44)
                alpha = max(0, int(160 * (1.0 - r / 220.0)))
                pygame.draw.circle(self._fog_surf, (0, 0, 0, alpha), (px_f, py_f), r)
            screen.blit(self._fog_surf, (0, 0))
        # Wave environment tint overlay (reuse _fog_surf)
        if self._env_tint is not None:
            _et = self._env_tint
            _ea = 40
            if self.wave_env == "solar_flare":
                _ea = int(30 + 15 * abs(math.sin(_ft * 0.002)))
            self._fog_surf.fill((_et[0], _et[1], _et[2], _ea))
            screen.blit(self._fog_surf, (0, 0))
        # Weather transition tint during explore (preview next wave environment)
        if self.wave_phase == "explore" and self._next_env_tint and self._weather_transition_progress > 0.01:
            _wt_tint = self._next_env_tint
            _wt_alpha = int(SOLAR_SURGE_CONFIG["tint_alpha"] * self._weather_transition_progress)
            _wt_alpha = max(0, min(255, _wt_alpha))
            self._fog_surf.fill((_wt_tint[0], _wt_tint[1], _wt_tint[2], _wt_alpha))
            screen.blit(self._fog_surf, (0, 0))
        # Solar surge pulsing orange tint during explore — intensifies during warning phase
        if self.wave_phase == "explore" and self._solar_surge_active:
            _ss_cfg = SOLAR_SURGE_CONFIG
            _ss_pulse = abs(math.sin(_ft * 0.003))
            _ss_time_left = _ss_cfg["damage_interval"] - self._solar_surge_timer
            _ss_in_warn = _ss_time_left <= _ss_cfg["warning_time"]
            # Base tint + intensify during warning (alpha ramps up, pulse quickens)
            if _ss_in_warn:
                _ss_warn_prog = 1.0 - (_ss_time_left / max(_ss_cfg["warning_time"], 1))
                _ss_fast_pulse = abs(math.sin(_ft * (0.006 + 0.010 * _ss_warn_prog)))
                _ss_a = int(_ss_cfg["tint_alpha"] * (0.8 + 0.8 * _ss_fast_pulse + _ss_warn_prog * 0.6))
            else:
                _ss_a = int(_ss_cfg["tint_alpha"] * (0.5 + 0.5 * _ss_pulse))
            _ss_a = max(0, min(120, _ss_a))
            _ss_t = _ss_cfg["tint"]
            self._fog_surf.fill((_ss_t[0], _ss_t[1], _ss_t[2], _ss_a))
            screen.blit(self._fog_surf, (0, 0))
        # Off-screen threat indicators — arrows at screen edges during combat
        if self.wave_phase == "combat":
            _ind_margin = 20
            _ind_entities = []
            for _ib in self.bosses:
                _ind_entities.append((_ib.pos, (200, 140, 255), 12, 2))  # purple, large, priority 2
            for _ie in self.enemies:
                _ie_col = (255, 200, 50) if getattr(_ie, 'is_elite', False) else (255, 80, 80)
                _ie_pri = 1 if getattr(_ie, 'is_elite', False) else 0
                _ind_entities.append((_ie.pos, _ie_col, 8, _ie_pri))
            _ind_entities.sort(key=lambda x: -x[3])
            _ind_count = 0
            for _ie_pos, _ie_col, _ie_sz, _ie_pri in _ind_entities:
                if _ind_count >= 8: break
                _ie_sx, _ie_sy = _ie_pos.x + sx, _ie_pos.y + sy
                if _ind_margin < _ie_sx < WIDTH - _ind_margin and _ind_margin < _ie_sy < HEIGHT - _ind_margin:
                    continue  # on-screen, skip
                _ind_count += 1
                _dx = _ie_sx - WIDTH * 0.5
                _dy = _ie_sy - HEIGHT * 0.5
                _dl = max(1, math.hypot(_dx, _dy))
                _dnx, _dny = _dx / _dl, _dy / _dl
                _ix = max(_ind_margin, min(WIDTH - _ind_margin, int(WIDTH * 0.5 + _dnx * (WIDTH * 0.48))))
                _iy = max(_ind_margin + 30, min(HEIGHT - _ind_margin, int(HEIGHT * 0.5 + _dny * (HEIGHT * 0.48))))
                # Draw triangle arrow pointing outward
                _ang = math.atan2(_dny, _dnx)
                _p1 = (int(_ix + math.cos(_ang) * _ie_sz), int(_iy + math.sin(_ang) * _ie_sz))
                _p2 = (int(_ix + math.cos(_ang + 2.5) * _ie_sz * 0.6), int(_iy + math.sin(_ang + 2.5) * _ie_sz * 0.6))
                _p3 = (int(_ix + math.cos(_ang - 2.5) * _ie_sz * 0.6), int(_iy + math.sin(_ang - 2.5) * _ie_sz * 0.6))
                pygame.draw.polygon(screen, _ie_col, [_p1, _p2, _p3])
        # Screen flash (reuse cached surface)
        if self.screen_flash > 0:
            self._flash_surf.fill((self.flash_color[0], self.flash_color[1], self.flash_color[2], min(120, self.screen_flash * 20)))
            screen.blit(self._flash_surf, (0, 0))
        # Floating texts
        self._draw_floating_texts(screen)
        # --- HUD --- (use cached fonts and surfaces)
        f_hud = self._f_hud
        f_big = self._f_big
        f_small = self._f_small
        # Top bar background strip (cached)
        screen.blit(self._hud_bar, (0, 0))
        t_now = self._frame_ticks
        # === SCORE — top-left with accent ===
        score_str = f"{self.score:,}"
        # Score label (cached — never changes)
        if self._hud_score_label is None:
            self._hud_score_label = self._txt(f_small,"SCORE",(100, 120, 150))
        sl_s = self._hud_score_label
        screen.blit(sl_s, (12, 6))
        # Score value — cache until score changes; use smaller font if too wide
        score_x = 12 + sl_s.get_width() + 10
        score_max_w = WIDTH // 2 - score_x - 80
        _score_font = f_big if f_big.size(score_str)[0] <= score_max_w else f_hud
        if self._hud_score_key != (self.score, _score_font):
            self._hud_score_val = _score_font.render(score_str, True,CLR.TEXT)
            self._hud_score_key = (self.score, _score_font)
        sv_s = self._hud_score_val
        screen.blit(sv_s, (score_x, 2))
        # === CREDITS + SCRAPS — top-right, matching menu style ===
        _cr_val = self.app.save_data.get("credits", 0)
        _sc_val = self.app.save_data.get("scraps", 0)
        # Credits label (cached)
        if self._hud_cr_label is None:
            self._hud_cr_label = self._txt(f_small,"CR",(180, 170, 80))
        # Credits value — cache until value changes
        if self._hud_cr_key != _cr_val:
            self._hud_cr_val = self._txt(f_hud,f"{_cr_val:,}",CLR_GOLD)
            self._hud_cr_key = _cr_val
        _cr_lbl_s = self._hud_cr_label
        _cr_val_s = self._hud_cr_val
        _cr_rx = WIDTH - 12
        _cr_y = 4
        screen.blit(_cr_val_s, (_cr_rx - _cr_val_s.get_width(), _cr_y))
        screen.blit(_cr_lbl_s, (_cr_rx - _cr_val_s.get_width() - _cr_lbl_s.get_width() - 6, _cr_y + 2))
        # Scraps (below credits)
        if self._hud_scrap_label is None:
            self._hud_scrap_label = self._txt(f_small,"SCRAP",(120, 140, 100))
        if self._hud_scrap_key != _sc_val:
            self._hud_scrap_val = self._txt(f_small,f"{_sc_val:,}",SCRAP_COLOR)
            self._hud_scrap_key = _sc_val
        _sc_lbl_s = self._hud_scrap_label
        _sc_val_s = self._hud_scrap_val
        _sc_y = _cr_y + _cr_val_s.get_height() + 2
        screen.blit(_sc_val_s, (_cr_rx - _sc_val_s.get_width(), _sc_y))
        screen.blit(_sc_lbl_s, (_cr_rx - _sc_val_s.get_width() - _sc_lbl_s.get_width() - 4, _sc_y))
        # === WAVE — top center with bracket frame (cached until wave changes) ===
        if self._hud_wave_key != self.current_wave:
            self._hud_wave_surf = f_big.render(f"WAVE {self.current_wave}", True,CLR.TEXT)
            self._hud_wave_key = self.current_wave
        wave_num_s = self._hud_wave_surf
        wnx = WIDTH // 2 - wave_num_s.get_width() // 2
        wny = 3
        # Bracket accents around wave text
        bw = wave_num_s.get_width() + 20; bh = wave_num_s.get_height() + 6
        bx = wnx - 10; by = wny - 3
        acc_col = (60, 130, 200)
        pygame.draw.line(screen, acc_col, (bx, by), (bx + 12, by), 2)
        pygame.draw.line(screen, acc_col, (bx, by), (bx, by + 8), 2)
        pygame.draw.line(screen, acc_col, (bx + bw, by), (bx + bw - 12, by), 2)
        pygame.draw.line(screen, acc_col, (bx + bw, by), (bx + bw, by + 8), 2)
        pygame.draw.line(screen, acc_col, (bx, by + bh), (bx + 12, by + bh), 2)
        pygame.draw.line(screen, acc_col, (bx, by + bh), (bx, by + bh - 8), 2)
        pygame.draw.line(screen, acc_col, (bx + bw, by + bh), (bx + bw - 12, by + bh), 2)
        pygame.draw.line(screen, acc_col, (bx + bw, by + bh), (bx + bw, by + bh - 8), 2)
        screen.blit(wave_num_s, (wnx, wny))
        # Wave modifier badge (dark transparent, colored border — right of wave)
        if self.wave_modifier != "none":
            mod_names = {"double_speed": "BLITZ", "shield_all": "SHIELDS UP", "fog": "FOG OF WAR", "dense": "DENSE", "enraged": "ENRAGED", "armored_up": "ARMORED", "regen": "REGENERATING", "volatile": "VOLATILE", "bounty": "BOUNTY HUNT", "glass_enemies": "FRAGILE", "explode_death": "CHAIN REACT", "magnet_rocks": "MAGNET", "cloaked_spawn": "CLOAKED"}
            mod_colors = {"double_speed": (255,200,50), "shield_all": (100,180,255), "fog": (150,150,180), "dense": (255,150,50), "enraged": (255,60,60), "armored_up": (200,200,100), "regen": (100,255,100), "volatile": (255,100,0), "bounty": (255,220,50), "glass_enemies": (200,255,200), "explode_death": (255,120,50), "magnet_rocks": (180,160,120), "cloaked_spawn": (120,100,160)}
            mod_txt = mod_names.get(self.wave_modifier, self.wave_modifier.upper())
            mod_col = mod_colors.get(self.wave_modifier, (200, 200, 200))
            # Cache modifier badge surface (modifier doesn't change mid-wave)
            if self._cached_mod_key != self.wave_modifier:
                mod_s = self._txt(f_small,mod_txt,mod_col)
                _pw = mod_s.get_width() + 16; _ph = mod_s.get_height() + 8
                self._cached_mod_badge = pygame.Surface((_pw, _ph), pygame.SRCALPHA)
                _dim = (mod_col[0] // 5, mod_col[1] // 5, mod_col[2] // 5)
                pygame.draw.rect(self._cached_mod_badge, _dim + (180,), (0, 0, _pw, _ph), 0, 5)
                _bdr = (mod_col[0] // 2, mod_col[1] // 2, mod_col[2] // 2)
                pygame.draw.rect(self._cached_mod_badge, _bdr + (200,), (0, 0, _pw, _ph), 1, 5)
                self._cached_mod_badge.blit(mod_s, (8, 4))
                self._cached_mod_key = self.wave_modifier
            pill_w = self._cached_mod_badge.get_width(); pill_h = self._cached_mod_badge.get_height()
            pill_x = bx + bw + 8; pill_y = wny + 2
            if pill_x + pill_w > WIDTH - 10:
                pill_x = WIDTH - pill_w - 10
            screen.blit(self._cached_mod_badge, (pill_x, pill_y))
        # Dimensional Rift badge (below modifier badge)
        if self._rift_selection:
            _rift_data = DIMENSIONAL_RIFTS.get(self._rift_selection, {})
            _rift_col = _rift_data.get("color", (200, 100, 255))
            _rift_name = _rift_data.get("name", "RIFT")
            _rift_badge_key = ("rift_badge", self._rift_selection)
            if self._cached_rift_badge_key != _rift_badge_key:
                _rbs = self._txt(f_small,_rift_name.upper(),_rift_col)
                _rbw = _rbs.get_width() + 16; _rbh = _rbs.get_height() + 8
                self._cached_rift_badge = pygame.Surface((_rbw, _rbh), pygame.SRCALPHA)
                _rbd = (_rift_col[0] // 5, _rift_col[1] // 5, _rift_col[2] // 5)
                pygame.draw.rect(self._cached_rift_badge, _rbd + (180,), (0, 0, _rbw, _rbh), 0, 5)
                pygame.draw.rect(self._cached_rift_badge, _rift_col + (200,), (0, 0, _rbw, _rbh), 1, 5)
                self._cached_rift_badge.blit(_rbs, (8, 4))
                self._cached_rift_badge_key = _rift_badge_key
            _rb_x = bx + bw + 8
            _rb_y = wny + 26 if self.wave_modifier != "none" else wny + 2
            if _rb_x + self._cached_rift_badge.get_width() > WIDTH - 10:
                _rb_x = WIDTH - self._cached_rift_badge.get_width() - 10
            screen.blit(self._cached_rift_badge, (_rb_x, _rb_y))
        # Power surge indicator
        if self._power_surge_timer > 0:
            _ps_pulse = 0.6 + 0.4 * math.sin(pygame.time.get_ticks() * PULSE_FREQ_HUD)
            _ps_col = (int(150 * _ps_pulse), int(200 * _ps_pulse), int(255 * _ps_pulse))
            _ps_t = self._txt(f_small,f"POWER SURGE {self._power_surge_timer // 60 + 1}s",_ps_col)
            screen.blit(_ps_t, (WIDTH // 2 - _ps_t.get_width() // 2, 56))
        # === WAVE PROGRESS BAR — below wave, wider, segmented look ===
        total_targets = self.enemies_to_spawn + (1 if self.boss_spawned else 0)
        alive = len(self.enemies) + len(self.bosses) + max(0, self.enemies_to_spawn - self.spawned_this_wave)
        progress = 1.0 - (alive / max(1, total_targets))
        bar_w = 300; bar_x = WIDTH // 2 - bar_w // 2; bar_y = 34
        # Bar track
        pygame.draw.rect(screen, (10, 12, 20), (bar_x, bar_y, bar_w, 8), 0, 3)
        # Tick marks
        for frac in (0.25, 0.5, 0.75):
            tx = bar_x + int(bar_w * frac)
            pygame.draw.line(screen, (25, 30, 42), (tx, bar_y + 1), (tx, bar_y + 6))
        fill_w = int(bar_w * progress)
        if fill_w > 0:
            bar_col = (40, int(180 + 75 * progress), 70)
            bright_col = (min(255, bar_col[0]+90), min(255, bar_col[1]+50), min(255, bar_col[2]+50))
            pygame.draw.rect(screen, bar_col, (bar_x, bar_y, fill_w, 8), 0, 3)
            pygame.draw.rect(screen, bright_col, (bar_x, bar_y, fill_w, 3), 0, 3)
            # Shimmer
            shim_x = bar_x + int((t_now * 0.08) % (fill_w + 20)) - 10
            if bar_x <= shim_x <= bar_x + fill_w - 12:
                pygame.draw.rect(screen, bright_col, (shim_x, bar_y, 14, 4), 0, 2)
        pygame.draw.rect(screen, (50, 60, 80), (bar_x, bar_y, bar_w, 8), 1, 3)
        # Percentage to right
        pct_s = self._txt(f_small,f"{int(progress * 100)}%",(160, 200, 240) if progress < 1.0 else CLR.GREEN)
        screen.blit(pct_s, (bar_x + bar_w + 8, bar_y - 3))
        # === OBJECTIVE PANEL — Top-right, sci-fi tactical readout ===
        obj_visible = self.wave_objective and not (self.objective_failed and self.obj_hide_timer <= 0)
        if obj_visible:
            obj = self.wave_objective
            obj_label = obj["label"]
            failed = self.objective_failed
            obj_fade = 1.0
            if failed and self.obj_hide_timer > 0 and self.obj_hide_timer < 90:
                obj_fade = self.obj_hide_timer / 90.0
            obj_color = (255, 70, 70) if failed else (70, 230, 160)
            oc_dim = (obj_color[0] // 4, obj_color[1] // 4, obj_color[2] // 4)
            panel_w = 380; panel_h = 95
            panel_x = WIDTH - panel_w - 12; panel_y = 50
            # Panel background — single fill (skip redundant clear)
            if self._cached_obj_panel_bg is None or self._cached_obj_panel_bg.get_size() != (panel_w, panel_h):
                self._cached_obj_panel_bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            self._cached_obj_panel_bg.fill((6, 8, 16, int(190 * obj_fade)))
            screen.blit(self._cached_obj_panel_bg, (panel_x, panel_y))
            # Top accent bar
            pygame.draw.rect(screen, obj_color, (panel_x, panel_y, panel_w, 2))
            # Right accent strip
            pygame.draw.rect(screen, obj_color, (panel_x + panel_w - 2, panel_y, 2, panel_h))
            # Corner ticks
            pygame.draw.line(screen, obj_color, (panel_x, panel_y), (panel_x, panel_y + 10), 2)
            pygame.draw.line(screen, obj_color, (panel_x, panel_y + panel_h), (panel_x + 10, panel_y + panel_h), 1)
            # Row 1: Status badge + objective label
            prefix = "FAILED" if failed else "OBJECTIVE"
            badge_col = (200, 40, 40) if failed else (40, 180, 110)
            pf_s = self._f_obj_badge.render(prefix, True,(0, 0, 0))
            bw = pf_s.get_width() + 10; bh = 15
            pygame.draw.rect(screen, badge_col, (panel_x + 8, panel_y + 7, bw, bh), 0, 3)
            screen.blit(pf_s, (panel_x + 13, panel_y + 8))
            # Objective label — font fallback, never clip
            label_x = panel_x + 8 + bw + 8
            max_lw = panel_x + panel_w - label_x - 10
            obj_s = self._f_obj_label.render(obj_label, True,(240, 240, 250))
            if obj_s.get_width() > max_lw:
                obj_s = self._f_obj_label_sm.render(obj_label, True,(240, 240, 250))
            if obj_s.get_width() > max_lw:
                obj_s = self._f_obj_label_xs.render(obj_label, True,(240, 240, 250))
            if obj_s.get_width() > max_lw and max_lw > 0:
                # Word-wrap: split to two lines
                _words = obj_label.split()
                _line1 = ""; _line2 = ""
                for _w in _words:
                    _test = _line1 + (" " if _line1 else "") + _w
                    if self._f_obj_label_xs.size(_test)[0] <= max_lw:
                        _line1 = _test
                    else:
                        _line2 += (" " if _line2 else "") + _w
                _l1s = self._f_obj_label_xs.render(_line1, True,(240, 240, 250))
                screen.blit(_l1s, (label_x, panel_y + 4))
                if _line2:
                    _l2s = self._f_obj_label_xs.render(_line2, True,(240, 240, 250))
                    screen.blit(_l2s, (label_x, panel_y + 4 + _l1s.get_height()))
            else:
                screen.blit(obj_s, (label_x, panel_y + 7))
            # Row 2: Timer bar
            if self.obj_timer > 0:
                secs = max(0, self.obj_timer // FPS)
                time_total = max(1, self.wave_objective.get("time_limit", 1) * FPS)
                pct = self.obj_timer / time_total
                t_color = (255, 40, 40) if pct < 0.25 else (255, 180, 60) if pct < 0.5 else (70, 200, 240)
                t_bright = (min(255, t_color[0]+80), min(255, t_color[1]+80), min(255, t_color[2]+80))
                tb_x = panel_x + 8; tb_y = panel_y + 30; tb_w = panel_w - 60
                pygame.draw.rect(screen, (10, 12, 20), (tb_x, tb_y, tb_w, 8), 0, 3)
                fill_w = int(tb_w * pct)
                if fill_w > 0:
                    pygame.draw.rect(screen, t_color, (tb_x, tb_y, fill_w, 8), 0, 3)
                    pygame.draw.rect(screen, t_bright, (tb_x, tb_y, fill_w, 3), 0, 3)
                pygame.draw.rect(screen, (40, 50, 65), (tb_x, tb_y, tb_w, 8), 1, 3)
                timer_s = self._txt(f_hud,f"{secs}s",t_color)
                screen.blit(timer_s, (panel_x + panel_w - timer_s.get_width() - 10, tb_y - 4))
                # Urgency pulse when low — just a bright border, no SRCALPHA overlay
                if pct < 0.25:
                    pygame.draw.rect(screen, (255, 60, 60),
                                     (panel_x, panel_y, panel_w, panel_h), 2, 2)
            # Row 3: Rewards
            rew_y = panel_y + 46
            f_rew = self._f_obj_rew
            cr_s = f_rew.render(f"+{obj['bonus_cr']}cr", True,(255, 220, 80))
            sc_s = f_rew.render(f"+{obj['bonus_scrap']}sc", True,SCRAP_COLOR)
            rew_left_w = cr_s.get_width() + sc_s.get_width() + 18
            rew_max = panel_w // 2 - 4
            screen.blit(cr_s, (panel_x + 8, rew_y))
            sc_x = panel_x + 8 + cr_s.get_width() + 8
            if sc_x + sc_s.get_width() < panel_x + rew_max:
                screen.blit(sc_s, (sc_x, rew_y))
            # Bonus multiplier + streak (right side)
            info_x = panel_x + panel_w - 10
            if self.obj_bonus_mult > 1.05:
                bm_pulse = 0.7 + 0.3 * abs(math.sin(t_now * 0.004))
                bm_col = (255, int(210 * bm_pulse), int(70 * bm_pulse))
                bm_s = f_rew.render(f"BONUS x{self.obj_bonus_mult:.1f}", True,bm_col)
                screen.blit(bm_s, (info_x - bm_s.get_width(), rew_y))
            if self.obj_streak > 0:
                streak_pulse = 0.8 + 0.2 * abs(math.sin(t_now * 0.005))
                st_col = (255, int(150 * streak_pulse), int(30 * streak_pulse))
                st_s = f_rew.render(f"STREAK x{self.obj_streak}", True,st_col)
                screen.blit(st_s, (info_x - st_s.get_width(), rew_y + 16))
            # Perk reward badge on perk-eligible waves
            _is_perk_wave = self.current_wave >= 3 and self.current_wave % 2 == 0
            if _is_perk_wave and not failed:
                _pk_pulse = 0.6 + 0.4 * abs(math.sin(t_now * 0.005))
                _pk_col = (int(100 * _pk_pulse), int(255 * _pk_pulse), int(200 * _pk_pulse))
                _pk_s = f_rew.render("PERK REWARD", True,_pk_col)
                _pk_x = panel_x + panel_w // 2 - _pk_s.get_width() // 2
                _pk_y = rew_y + 16
                screen.blit(_pk_s, (_pk_x, _pk_y))
            # Panel border
            bc = (oc_dim[0] + 20, oc_dim[1] + 20, oc_dim[2] + 20)
            pygame.draw.rect(screen, bc, (panel_x, panel_y, panel_w, panel_h), 1, 2)
        # === WAVE ANNOUNCE BANNER — Dramatic cinematic reveal ===
        if self.wave_announce_timer > 0:
            wa_t = self.wave_announce_timer
            wa_cx, wa_cy = WIDTH // 2, HEIGHT // 4
            if wa_t > 70: wa_vis = (90 - wa_t) / 20.0
            elif wa_t < 20: wa_vis = wa_t / 20.0
            else: wa_vis = 1.0
            wa_vis = max(0.0, min(1.0, wa_vis))
            wa_scale = 1.0 + max(0.0, 1.0 - min(1.0, (90 - wa_t) / 15.0)) * 0.4
            is_boss_wave = self.current_wave % 5 == 0
            wt_info = WAVE_TYPES.get(self.wave_type, WAVE_TYPES["standard"])
            wt_color = wt_info["color"] if not is_boss_wave else (255, 80, 80)
            accent = wt_color if wa_vis > 0.3 else (80, 200, 255)
            accent_dim = (accent[0] // 3, accent[1] // 3, accent[2] // 3)
            # Horizontal accent lines instead of gradient band
            wa_sw = int(WIDTH * 0.7 * wa_vis)
            _wa_half = wa_sw // 2
            pygame.draw.line(screen, accent_dim, (wa_cx - _wa_half, wa_cy), (wa_cx + _wa_half, wa_cy), 2)
            pygame.draw.line(screen, (accent_dim[0] // 2, accent_dim[1] // 2, accent_dim[2] // 2),
                             (wa_cx - _wa_half, wa_cy + 26), (wa_cx + _wa_half, wa_cy + 26), 1)
            pygame.draw.line(screen, (accent_dim[0] // 2, accent_dim[1] // 2, accent_dim[2] // 2),
                             (wa_cx - _wa_half, wa_cy - 20), (wa_cx + _wa_half, wa_cy - 20), 1)
            # Sector name above wave number
            _sector_idx = ((self.current_wave - 1) // SECTOR_WAVE_LENGTH) % len(SECTOR_THEMES)
            _sector_name = SECTOR_THEMES[_sector_idx]["name"].upper()
            _sector_bg = SECTOR_THEMES[_sector_idx]["bg"]
            _sector_col = (min(255, _sector_bg[0] * 8 + 60), min(255, _sector_bg[1] * 8 + 60), min(255, _sector_bg[2] * 8 + 60))
            _sec_s = self._f_sector.render(_sector_name, True,_sector_col)
            _sec_a = int(200 * wa_vis)
            _sec_s.set_alpha(_sec_a)
            screen.blit(_sec_s, (wa_cx - _sec_s.get_width() // 2, wa_cy - 36))
            # WAVE X text — large with glow
            f_wave_ann = self._f_wave_ann
            wa_txt = f_wave_ann.render(f"WAVE {self.current_wave}", True,CLR.TEXT)
            wa_glow = f_wave_ann.render(f"WAVE {self.current_wave}", True,accent)
            if wa_scale > 1.01:
                nw = max(1, int(wa_txt.get_width() * wa_scale))
                nh = max(1, int(wa_txt.get_height() * wa_scale))
                wa_txt = pygame.transform.scale(wa_txt, (nw, nh))
                wa_glow = pygame.transform.scale(wa_glow, (nw, nh))
            wa_tx = wa_cx - wa_txt.get_width() // 2
            wa_ty = wa_cy - wa_txt.get_height() // 2
            # Text glow outline (4 directions)
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(wa_glow, (wa_tx + dx, wa_ty + dy))
            screen.blit(wa_txt, (wa_tx, wa_ty))
            # Corner brackets (larger, more dramatic)
            blen = 16; bthick = 2
            for _bsx in [-1, 1]:
                bx = wa_cx + _bsx * (wa_sw // 2 + 4)
                for _bsy in [-1, 1]:
                    by = wa_cy + _bsy * 24
                    pygame.draw.line(screen, accent, (bx, by), (bx - _bsx * blen, by), bthick)
                    pygame.draw.line(screen, accent, (bx, by), (bx, by - _bsy * 10), bthick)
            # === Wave Preview Info (below the wave number) ===
            if wa_vis > 0.2:
                f_prev = self._f_prev
                f_prev_sm = self._f_prev_sm
                info_alpha = int(255 * min(1.0, (wa_vis - 0.2) / 0.3))
                prev_y = wa_cy + 32
                if is_boss_wave:
                    # Boss warning
                    boss_cycle = list(BOSS_TYPES.keys())
                    boss_idx = ((self.current_wave // 5) - 1) % len(boss_cycle)
                    boss_name = boss_cycle[boss_idx]
                    boss_info = BOSS_TYPES[boss_name]
                    # Pulsing boss warning
                    bp = abs(math.sin(pygame.time.get_ticks() * 0.006))
                    boss_col = (255, int(60 + 80 * bp), int(60 * bp))
                    boss_s = f_prev.render(f"BOSS: {boss_name.upper()}", True,boss_col)
                    screen.blit(boss_s, (wa_cx - boss_s.get_width() // 2, prev_y))
                    # Boss armor type
                    armor_label = boss_info["armor"]
                    armor_col = {
                        "SHIELDED": SHIELD_COLOR, "ARMORED": EXPLOSIVE_COLOR,
                        "UNARMORED": (200, 200, 200), "SWARM": ELEMENTAL_COLOR
                    }.get(armor_label, CLR.TEXT)
                    arm_txt = f"{armor_label}  -  {boss_info['desc']}"
                    arm_s = f_prev_sm.render(arm_txt, True,armor_col)
                    max_arm_w = WIDTH - 80
                    if arm_s.get_width() > max_arm_w:
                        arm_txt = armor_label
                        arm_s = f_prev_sm.render(arm_txt, True,armor_col)
                    screen.blit(arm_s, (wa_cx - arm_s.get_width() // 2, prev_y + 20))
                else:
                    # Wave type label
                    type_label = wt_info["label"]
                    type_s = f_prev.render(type_label, True,wt_color)
                    screen.blit(type_s, (wa_cx - type_s.get_width() // 2, prev_y))
                    # Modifier + enemy count on second line
                    detail_parts = []
                    if self.wave_modifier != "none":
                        mod_info = WAVE_MODIFIERS.get(self.wave_modifier, {})
                        mod_label = mod_info.get("label", self.wave_modifier.upper())
                        mod_desc = mod_info.get("desc", "")
                        detail_parts.append(f"{mod_label}: {mod_desc}")
                    if self.wave_env != "normal":
                        _env_label = self.wave_env.replace("_", " ").upper()
                        detail_parts.append(_env_label)
                    detail_parts.append(f"{self.enemies_to_spawn} hostiles incoming")
                    detail_text = "  |  ".join(detail_parts)
                    mod_col = WAVE_MODIFIERS.get(self.wave_modifier, {}).get("color", CLR.DIM) if self.wave_modifier != "none" else CLR.DIM
                    det_s = f_prev_sm.render(detail_text, True,mod_col)
                    max_det_w = WIDTH - 80
                    if det_s.get_width() > max_det_w:
                        detail_text = f"{self.enemies_to_spawn} hostiles"
                        if self.wave_modifier != "none":
                            mod_label = WAVE_MODIFIERS.get(self.wave_modifier, {}).get("label", "")
                            detail_text = f"{mod_label}  |  {detail_text}"
                        det_s = f_prev_sm.render(detail_text, True,mod_col)
                    screen.blit(det_s, (wa_cx - det_s.get_width() // 2, prev_y + 20))
                    # === Fleet composition line: show behavior types with color-coded bullets ===
                    if wa_vis > 0.4:
                        _fleet_behaviors = set()
                        for _ek in wt_info["weights"]:
                            _et = ENEMY_TYPES.get(_ek)
                            if _et and _et.get("unlock_wave", 999) <= self.current_wave:
                                _fleet_behaviors.add(_et["behavior"])
                        if _fleet_behaviors:
                            _fleet_x = wa_cx
                            _fleet_y = prev_y + 40
                            # Build fleet label segments with per-behavior colors
                            _fleet_parts = []
                            for _beh in ["rush", "strafe", "snipe", "orbit", "teleport", "swarm", "bomb", "tank"]:
                                if _beh in _fleet_behaviors:
                                    _label = BEHAVIOR_FLEET_LABELS.get(_beh, _beh.upper())
                                    _col = BEHAVIOR_FLEET_COLORS.get(_beh, CLR.DIM)
                                    _fleet_parts.append((_label, _col))
                            # Render "FLEET:" prefix then each behavior label in its color
                            _prefix_s = f_prev_sm.render("FLEET: ", True,CLR.DIM)
                            _total_w = _prefix_s.get_width()
                            _part_surfs = []
                            for _idx, (_lbl, _col) in enumerate(_fleet_parts):
                                _sep = "  " if _idx < len(_fleet_parts) - 1 else ""
                                _ps = f_prev_sm.render(_lbl + _sep, True,_col)
                                _part_surfs.append(_ps)
                                _total_w += _ps.get_width()
                            _draw_x = _fleet_x - _total_w // 2
                            screen.blit(_prefix_s, (_draw_x, _fleet_y))
                            _draw_x += _prefix_s.get_width()
                            for _ps in _part_surfs:
                                screen.blit(_ps, (_draw_x, _fleet_y))
                                _draw_x += _ps.get_width()
        # === CONTEXTUAL WAVE TIP ===
        if self.wave_announce_timer > 0 and self.wave_tip_text and wa_vis > 0.3:
            _tip_alpha = int(220 * min(1.0, (wa_vis - 0.2) / 0.3))
            _tip_s = self._f_wave_tip.render(self.wave_tip_text, True,self.wave_tip_color)
            _tip_s.set_alpha(_tip_alpha)
            _tip_y = wa_cy + 80 if not is_boss_wave else wa_cy + 60
            screen.blit(_tip_s, (wa_cx - _tip_s.get_width() // 2, _tip_y))
        # === OBJECTIVE SPLASH - Dramatic Center Announcement ===
        if self.obj_splash_timer > 0:
            sp_t = self.obj_splash_timer
            c = self.obj_splash_color
            sp_cx, sp_cy = WIDTH // 2, HEIGHT // 3
            # Animation phases: intro (>95), hold (25-95), fade (<25)
            if sp_t > 95: intro_p = min(1.0, (120 - sp_t) / 25.0)
            else: intro_p = 1.0
            if sp_t < 25: fade_p = sp_t / 25.0
            else: fade_p = 1.0
            vis = max(0.01, min(intro_p, fade_p))
            scale = 1.0 + max(0.0, 1.0 - intro_p) * 0.5
            # Horizontal accent lines instead of gradient band + sweep surfaces
            sw = int(WIDTH * 0.75 * min(1.0, intro_p * 2.0))
            _sp_half = sw // 2
            c_dim = (c[0] // 3, c[1] // 3, c[2] // 3)
            pygame.draw.line(screen, c_dim, (sp_cx - _sp_half, sp_cy), (sp_cx + _sp_half, sp_cy), 2)
            pygame.draw.line(screen, c_dim, (sp_cx - _sp_half, sp_cy - 16), (sp_cx + _sp_half, sp_cy - 16), 1)
            pygame.draw.line(screen, c_dim, (sp_cx - _sp_half, sp_cy + 16), (sp_cx + _sp_half, sp_cy + 16), 1)
            # Corner bracket accents
            blen = min(14, int(intro_p * 14))
            for _bsx in [-1, 1]:
                bx = sp_cx + _bsx * (sw // 2 + 2)
                for _bsy in [-1, 1]:
                    by = sp_cy + _bsy * 20
                    pygame.draw.line(screen, c, (bx, by), (bx - _bsx * blen, by), 2)
                    pygame.draw.line(screen, c, (bx, by), (bx, by - _bsy * 7), 2)
            # Core text with multi-layer glow — font chain to fit screen width
            _sp_max_w = WIDTH - 80
            splash_txt = self.obj_splash_text
            f_splash = self._f_splash_chain[0]
            for _sp_f in self._f_splash_chain:
                _sp_test = _sp_f.render(splash_txt, True,CLR.TEXT)
                if _sp_test.get_width() <= _sp_max_w:
                    f_splash = _sp_f
                    break
                f_splash = _sp_f  # use smallest if none fit
            txt_core = f_splash.render(splash_txt, True,CLR.TEXT)
            txt_glow = f_splash.render(splash_txt, True,c)
            if scale > 1.01:
                nw = max(1, int(txt_core.get_width() * scale))
                nh = max(1, int(txt_core.get_height() * scale))
                txt_core = pygame.transform.scale(txt_core, (nw, nh))
                txt_glow = pygame.transform.scale(txt_glow, (nw, nh))
            sp_tx = sp_cx - txt_core.get_width() // 2
            sp_ty = sp_cy - txt_core.get_height() // 2
            # Clamp to screen bounds
            sp_tx = max(8, min(sp_tx, WIDTH - txt_core.get_width() - 8))
            # Glow outline (4 directions)
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(txt_glow, (sp_tx + dx, sp_ty + dy))
            screen.blit(txt_core, (sp_tx, sp_ty))
            # Sub-text for reward details (on COMPLETE/PERFECT/DEFEATED messages)
            _sp_sub = getattr(self, 'obj_splash_sub', "")
            if sp_t > 30 and _sp_sub:
                sub_s = self._txt(f_small,_sp_sub,(200, 200, 150))
                sub_x = sp_cx - sub_s.get_width() // 2
                sub_x = max(8, min(sub_x, WIDTH - sub_s.get_width() - 8))
                screen.blit(sub_s, (sub_x, sp_cy + txt_core.get_height() // 2 + 8))
        # === ENVIRONMENT SPLASH ===
        if self.env_splash_timer > 0:
            _es_t = self.env_splash_timer
            _es_vis = min(1.0, _es_t / 20.0) if _es_t < 20 else min(1.0, (ENV_SPLASH_DURATION - _es_t) / 15.0)
            _es_vis = max(0.0, _es_vis)
            if _es_vis > 0:
                _es_s = self._f_env_splash.render(self.env_splash_text, True,self.env_splash_color)
                _es_s.set_alpha(int(200 * _es_vis))
                _es_x = WIDTH // 2 - _es_s.get_width() // 2
                _es_y = HEIGHT // 3 + 50
                screen.blit(_es_s, (_es_x, _es_y))
        # === COMBO DISPLAY — Explosive tier announcements with enhanced visuals ===
        if self.combo_count >= 2:
            cb_cx, cb_cy = WIDTH // 2, HEIGHT - 170
            tc = self.combo_tier_color
            tc_dim = (tc[0] // 5, tc[1] // 5, tc[2] // 5)
            tc_bright = (min(255, tc[0] + 80), min(255, tc[1] + 80), min(255, tc[2] + 80))
            # Simple rings instead of SRCALPHA glow disc
            pygame.draw.circle(screen, tc_dim, (cb_cx, cb_cy + 6), 55, 2)
            pygame.draw.circle(screen, (tc_dim[0] // 2, tc_dim[1] // 2, tc_dim[2] // 2), (cb_cx, cb_cy + 6), 63, 1)
            # Combo count text
            f_combo = self._f_combo
            combo_str = f"x{self.combo_count}"
            combo_s = f_combo.render(combo_str, True,CLR.TEXT)
            combo_g = f_combo.render(combo_str, True,tc)
            ctx = cb_cx - combo_s.get_width() // 2
            cty = cb_cy - 10
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(combo_g, (ctx + dx, cty + dy))
            screen.blit(combo_s, (ctx, cty))
            # "COMBO" sub-label above
            cl_s = self._f_combo_lbl.render("COMBO", True,tc)
            screen.blit(cl_s, (cb_cx - cl_s.get_width() // 2, cty - 16))
            # Tier name (no scale burst — just render directly)
            if self.combo_tier_name:
                f_tier = self._f_tier
                tier_s = f_tier.render(self.combo_tier_name, True,tc_bright)
                ttx = cb_cx - tier_s.get_width() // 2
                tty = cb_cy + 20
                screen.blit(tier_s, (ttx, tty))
                # Screen-edge flares for RAMPAGE+ — simple lines instead of SRCALPHA surface
                if self.combo_count >= 8:
                    for edge_x in [0, WIDTH - 1]:
                        pygame.draw.line(screen, tc_dim, (edge_x, HEIGHT // 2 - 40), (edge_x, HEIGHT // 2 + 40), 3)
        # === LEFT STATUS PANEL — Tactical systems readout ===
        lpx, lpy = 8, 48; lpw = 260
        # Dynamic panel height: 4 bars base, +1 if super hull active
        _n_bars = 5 if self._is_super_hull else 4
        lph = 10 + _n_bars * 44 + 8  # top_pad + bars + bottom_pad
        # Panel background — cached, re-created if size changes
        if self._cached_left_panel_bg is None or self._cached_left_panel_bg.get_size() != (lpw, lph):
            self._cached_left_panel_bg = pygame.Surface((lpw, lph), pygame.SRCALPHA)
            self._cached_left_panel_bg.fill((6, 8, 16, 160))
        screen.blit(self._cached_left_panel_bg, (lpx, lpy))
        # Left accent strip
        pygame.draw.line(screen, (50, 90, 140), (lpx, lpy + 2), (lpx, lpy + lph - 2), 2)
        # Top/bottom accent lines
        pygame.draw.line(screen, (35, 50, 70), (lpx + 3, lpy), (lpx + lpw, lpy), 1)
        pygame.draw.line(screen, (25, 35, 50), (lpx + 3, lpy + lph), (lpx + lpw, lpy + lph), 1)
        # Corner ticks (top-left, top-right)
        pygame.draw.line(screen, (60, 100, 160), (lpx, lpy), (lpx + 10, lpy), 2)
        pygame.draw.line(screen, (60, 100, 160), (lpx, lpy), (lpx, lpy + 8), 2)
        pygame.draw.line(screen, (40, 65, 100), (lpx + lpw, lpy), (lpx + lpw - 8, lpy), 1)
        # Bars — wider and better spaced
        bar_x, bar_w, bar_h = lpx + 12, lpw - 24, 14
        bar_y0 = lpy + 10
        bar_gap = 44
        self.app.ui.draw_hud_bar(bar_x, bar_y0, bar_w, bar_h,
            self.current_health / max(1, self.max_health), HEALTH_COLOR, "HULL INTEGRITY", t_now=t_now)
        shield_pct = min(1.0, self.shield_timer / 600) if self.shield_timer > 0 else 0
        self.app.ui.draw_hud_bar(bar_x, bar_y0 + bar_gap, bar_w, bar_h,
            shield_pct, SHIELD_COLOR, "SHIELDS", t_now=t_now)
        self.app.ui.draw_hud_bar(bar_x, bar_y0 + bar_gap * 2, bar_w, bar_h,
            self.ult_meter / self.max_ult, ULT_COLOR, "ULTIMATE [Y]", t_now=t_now)
        threat_pct = min(1.0, self.dynamic_tension / 2.0)
        self.app.ui.draw_hud_bar(bar_x, bar_y0 + bar_gap * 3, bar_w, bar_h,
            threat_pct, (255, int(100 * (1 - threat_pct)), 50), "THREAT", t_now=t_now)
        # Super Hull superpower bar
        if self._is_super_hull:
            _sp_bar_y = bar_y0 + bar_gap * 4
            if self._sp_active_timer > 0:
                _sp_pct = self._sp_active_timer / max(1, self._sp_max_duration)
                _sp_label = f"{self._super_hull_data.get('superpower', 'SUPERPOWER')} [Q] ACTIVE"
                _sp_col = self._super_hull_data.get("color", CLR_SUPERPOWER_READY)
            elif self._sp_cooldown > 0:
                _sp_pct = 1.0 - (self._sp_cooldown / max(1, self._sp_max_cooldown))
                _sp_label = f"[Q] {int(self._sp_cooldown / 60)}s"
                _sp_col = CLR_SUPERPOWER_CD
            else:
                _sp_pct = 1.0
                _sp_label = f"{self._super_hull_data.get('superpower', 'SUPERPOWER')} [Q] READY"
                _sp_col = CLR_SUPERPOWER_READY
            self.app.ui.draw_hud_bar(bar_x, _sp_bar_y, bar_w, bar_h,
                _sp_pct, _sp_col, _sp_label, t_now=t_now)
        # === RESEARCH BUFF BADGES — vertical list below left status panel ===
        _badge_h = 0  # total height of badges section
        _rb = getattr(self, '_research_badges', [])
        _rb_y = lpy + lph + 8  # 8px gap below panel
        _badge_item_h = 18  # height per badge (was 15 — too tight)
        _badge_gap = 3       # gap between badges (was 2)
        _max_badges = 8      # cap visible badges to prevent overflow
        if _rb:
            _rb_font = self._f_rbadge
            _rb_x = lpx + 4
            _rb_purple = (140, 80, 200)
            _rb_visible = _rb[:_max_badges]
            for _rb_label, _rb_col in _rb_visible:
                _rb_ts = _rb_font.render(_rb_label, True,(min(255, _rb_col[0]+80), min(255, _rb_col[1]+80), min(255, _rb_col[2]+80)))
                _rb_pw = _rb_ts.get_width() + 12
                _rb_bg = (_rb_col[0]//8, _rb_col[1]//8, _rb_col[2]//8)
                pygame.draw.rect(screen, _rb_bg, (_rb_x, _rb_y, _rb_pw, _badge_item_h), 0, 3)
                pygame.draw.rect(screen, _rb_purple, (_rb_x, _rb_y, 2, _badge_item_h), 0)
                screen.blit(_rb_ts, (_rb_x + 6, _rb_y + 2))
                pygame.draw.rect(screen, (_rb_col[0]//3, _rb_col[1]//3, _rb_col[2]//3), (_rb_x, _rb_y, _rb_pw, _badge_item_h), 1, 3)
                _rb_y += _badge_item_h + _badge_gap
            if len(_rb) > _max_badges:
                _rb_more = self._f_rbadge.render(f"+{len(_rb) - _max_badges} more", True,(100, 110, 130))
                screen.blit(_rb_more, (_rb_x + 6, _rb_y))
                _rb_y += 14
            _badge_h = _rb_y - (lpy + lph + 8)
        # Run modifier badges
        if self._run_mods:
            _mod_font = self._f_mod_badge
            _mod_y = _rb_y + 4 if _rb else lpy + lph + 8
            _mod_x = lpx + 4
            for _mk in self._run_mods:
                _md = RUN_MODIFIERS.get(_mk, {})
                _ml = _md.get("label", _mk.upper())
                if _mk == "berserker" and self._run_mod_berserker_stacks > 0:
                    _ml += f" x{self._run_mod_berserker_stacks}"
                _mt = _mod_font.render(_ml, True,CLR.ORANGE)
                _mpw = _mt.get_width() + 12
                pygame.draw.rect(screen, (40, 20, 0), (_mod_x, _mod_y, _mpw, _badge_item_h), 0, 3)
                pygame.draw.rect(screen, (200, 120, 30), (_mod_x, _mod_y, 2, _badge_item_h), 0)
                screen.blit(_mt, (_mod_x + 6, _mod_y + 2))
                pygame.draw.rect(screen, (100, 60, 15), (_mod_x, _mod_y, _mpw, _badge_item_h), 1, 3)
                _mod_y += _badge_item_h + _badge_gap
            _badge_h = _mod_y - (lpy + lph + 8)
        # Ascension badge
        if self._ascension_level > 0:
            _asc_font = self._f_asc_badge
            _asc_by = (lpy + lph + 8 + _badge_h + (_badge_gap if _badge_h > 0 else 0))
            _asc_bx = lpx + 4
            _asc_label = f"ASCENSION {self._ascension_level}"
            _asc_s = _asc_font.render(_asc_label, True,CLR_ASCENSION)
            _asc_bw = _asc_s.get_width() + 12
            pygame.draw.rect(screen, (45, 38, 12), (_asc_bx, _asc_by, _asc_bw, _badge_item_h), 0, 3)
            pygame.draw.rect(screen, CLR_ASCENSION, (_asc_bx, _asc_by, 2, _badge_item_h), 0)
            screen.blit(_asc_s, (_asc_bx + 6, _asc_by + 2))
            pygame.draw.rect(screen, (130, 110, 50), (_asc_bx, _asc_by, _asc_bw, _badge_item_h), 1, 3)
            _badge_h += _badge_item_h + _badge_gap
        # AUTO-FIRE button is now drawn in bottom HUD next to weapon slots (see below)
        # === PAUSE BUTTON — top-right corner, touchable ===
        _pb_r = self._pause_btn_rect
        if self._pb_surf_normal is None:
            self._pb_surf_normal = pygame.Surface((_pb_r.w, _pb_r.h), pygame.SRCALPHA)
            self._pb_surf_normal.fill((20, 25, 35, 160))
            self._pb_surf_paused = pygame.Surface((_pb_r.w, _pb_r.h), pygame.SRCALPHA)
            self._pb_surf_paused.fill((40, 50, 70, 200))
        screen.blit(self._pb_surf_paused if self.paused else self._pb_surf_normal, (_pb_r.x, _pb_r.y))
        pygame.draw.rect(screen, (80, 100, 140), _pb_r, 1, 4)
        # Draw pause icon (two vertical bars)
        _pb_cx = _pb_r.x + _pb_r.w // 2; _pb_cy = _pb_r.y + _pb_r.h // 2
        pygame.draw.rect(screen, CLR.DIM, (_pb_cx - 8, _pb_cy - 8, 5, 16))
        pygame.draw.rect(screen, CLR.DIM, (_pb_cx + 3, _pb_cy - 8, 5, 16))
        # Ultimate button moved to bottom HUD action buttons (ULT [B])
        # === MISSION HUD PANEL — positioned below objective panel or in its slot ===
        if self.mission_active or self.mission_complete_timer > 0:
            md = self.mission_data; mt = self.mission_type
            mpw = 320; mph = 76
            mpx = WIDTH - mpw - 12
            # Position below objective panel if both visible, else at y=50
            mpy = 152 if obj_visible else 50
            # Panel background — single fill
            if self._cached_mission_panel_bg is None:
                self._cached_mission_panel_bg = pygame.Surface((mpw, mph), pygame.SRCALPHA)
            self._cached_mission_panel_bg.fill((6, 8, 16, 180))
            screen.blit(self._cached_mission_panel_bg, (mpx, mpy))
            # Accent bar (gold/orange)
            mission_col = (255, 200, 50)
            pygame.draw.rect(screen, mission_col, (mpx, mpy, mpw, 2))
            pygame.draw.rect(screen, mission_col, (mpx + mpw - 2, mpy, 2, mph))
            # Corner tick
            pygame.draw.line(screen, mission_col, (mpx, mpy), (mpx, mpy + 8), 2)
            # Mission name (font fallback to fit)
            m_name = md.get("name", "MISSION")
            max_name_w = mpw - 16
            _mn_font = self._f_mission if self._f_mission.size(m_name)[0] <= max_name_w else self._f_mission_sm
            mn_s = _mn_font.render(m_name, True,(255, 220, 100))
            screen.blit(mn_s, (mpx + 8, mpy + 6))
            # Progress text
            if mt == "defend": prog_txt = f"WAVES: {self.mission_waves_survived}/{md['target']}"
            elif mt == "defend_count": prog_txt = f"PODS SAVED: {md['pods_saved']}/{md['target']}"
            elif mt == "survive": prog_txt = f"WAVES: {self.mission_waves_survived}/{md['target']}"
            elif mt == "salvage": prog_txt = f"SALVAGE: {md['salvage_collected']}/{md['target']}"
            elif mt == "armor_kills": prog_txt = f"KILLS: {md['armor_kills']}/{md['target']}"
            elif mt == "materials": prog_txt = f"MATERIALS: {md['materials_collected']}/{md['target']}"
            elif mt == "asteroids": prog_txt = f"ASTEROIDS: {md['asteroids_mined']}/{md['target']}"
            elif mt == "discover": prog_txt = f"DISCOVERED: {md['discovered']}/{md['target']}"
            elif mt == "boss": prog_txt = f"TARGET: {md['target']}"
            elif mt == "low_damage": prog_txt = f"WAVES: {self.mission_waves_survived}/{md['target']} (DMG: {md['damage_taken']}/5)"
            else: prog_txt = md.get("desc", "")
            max_prog_w = mpw - 16
            _prog_font = self._f_mission if self._f_mission.size(prog_txt)[0] <= max_prog_w else self._f_mission_sm
            ps = _prog_font.render(prog_txt, True,(210, 215, 230))
            screen.blit(ps, (mpx + 8, mpy + 24))
            # Progress bar
            if mt in ("defend", "survive", "low_damage"):
                pct = min(1.0, self.mission_waves_survived / max(1, md["target"]))
            elif mt == "defend_count": pct = min(1.0, md["pods_saved"] / max(1, md["target"]))
            elif mt == "salvage": pct = min(1.0, md["salvage_collected"] / max(1, md["target"]))
            elif mt == "armor_kills": pct = min(1.0, md["armor_kills"] / max(1, md["target"]))
            elif mt == "materials": pct = min(1.0, md["materials_collected"] / max(1, md["target"]))
            elif mt == "asteroids": pct = min(1.0, md["asteroids_mined"] / max(1, md["target"]))
            elif mt == "discover": pct = min(1.0, md["discovered"] / max(1, md["target"]))
            else: pct = 0
            pb_w = mpw - 16; pb_h = 8
            pygame.draw.rect(screen, (10, 12, 20), (mpx + 8, mpy + 42, pb_w, pb_h), 0, 3)
            fill_w = int(pb_w * pct)
            if fill_w > 0:
                pbar_col = CLR.GREEN if pct >= 1.0 else (255, 200, 50)
                pbar_bright = (min(255, pbar_col[0]+80), min(255, pbar_col[1]+80), min(255, pbar_col[2]+80))
                pygame.draw.rect(screen, pbar_col, (mpx + 8, mpy + 42, fill_w, pb_h), 0, 3)
                pygame.draw.rect(screen, pbar_bright, (mpx + 8, mpy + 42, fill_w, 3), 0, 3)
            pygame.draw.rect(screen, (40, 50, 65), (mpx + 8, mpy + 42, pb_w, pb_h), 1, 3)
            # Description (font fallback to fit)
            desc = md.get("desc", "")
            if desc:
                max_dw = mpw - 16
                _desc_f = self._f_mission_sm
                ds = _desc_f.render(desc, True,CLR.DIM)
                screen.blit(ds, (mpx + 8, mpy + 56))
            # Panel border
            pygame.draw.rect(screen, (60, 50, 20), (mpx, mpy, mpw, mph), 1, 2)
        # (Research summary moved to bottom HUD bar)
        # Power boost indicator — pulsing, below left HUD panel
        if self.power_boost_timer > 0:
            pulse = abs(math.sin(_ft * PULSE_FREQ_HUD))
            pb_col = (255, int(200+55*pulse), int(50+50*pulse))
            pb_txt = f"PWR x2 {self.power_boost_timer // FPS}s"
            pb_s = self._txt(f_hud,pb_txt,pb_col)
            screen.blit(pb_s, (20, 244))
        # === BOTTOM HUD BAR — Full layout: synergy | items+shield+devices | weapons | research | resources ===
        bot_h = HUD_BOTTOM_HEIGHT
        if self._bot_bar is None or self._bot_bar.get_height() != bot_h:
            self._bot_bar = pygame.Surface((WIDTH, bot_h), pygame.SRCALPHA)
            self._bot_bar.fill((6, 8, 14, 170))
        screen.blit(self._bot_bar, (0, HEIGHT - bot_h))
        # Top accent line
        pygame.draw.line(screen, (50, 80, 120), (0, HEIGHT - bot_h), (WIDTH, HEIGHT - bot_h), 1)
        pygame.draw.line(screen, (30, 50, 75), (0, HEIGHT - bot_h + 1), (WIDTH, HEIGHT - bot_h + 1), 1)
        f_wn = self._f_wep_name
        f_mod = self._f_mod
        # === WEAPON SLOTS — center ===
        loadout = self.gameplay_loadout
        num_slots = len(loadout)
        w_id = loadout[min(self.current_slot, num_slots - 1)]
        w_data = WEAPONS.get(w_id, WEAPONS[1])
        slot_w = min(WEAPON_SLOT_MAX_WIDTH, (WIDTH - 600) // max(num_slots, 1) - 8); slot_gap = WEAPON_SLOT_GAP
        slot_h = WEAPON_SLOT_HEIGHT
        total_w = num_slots * slot_w + (num_slots - 1) * slot_gap
        slot_x_start = WIDTH // 2 - total_w // 2
        slot_y = HEIGHT - bot_h + 6
        self._weapon_slot_rects.clear()
        for si in range(num_slots):
            sx = slot_x_start + si * (slot_w + slot_gap)
            self._weapon_slot_rects[si] = pygame.Rect(sx, slot_y, slot_w, slot_h)
            s_wid = loadout[si]; s_wd = WEAPONS.get(s_wid, WEAPONS[1])
            is_active = si == self.current_slot
            wc = s_wd["color"]
            wc_dim = (wc[0] // 4, wc[1] // 4, wc[2] // 4)
            wc_bright = (min(255, wc[0] + 80), min(255, wc[1] + 80), min(255, wc[2] + 80))
            if is_active:
                # Active slot: colored fill + accent bar (no SRCALPHA glow)
                pygame.draw.rect(screen, wc_dim, (sx, slot_y, slot_w, slot_h), 0, 4)
                pygame.draw.rect(screen, wc, (sx, slot_y, slot_w, 3), 0)
                pygame.draw.rect(screen, wc, (sx, slot_y, slot_w, slot_h), 1, 4)
                name_col = wc_bright; num_col = wc; border_col = wc
            else:
                pygame.draw.rect(screen, (14, 16, 24), (sx, slot_y, slot_w, slot_h), 0, 4)
                name_col = (120, 125, 140); num_col = (70, 75, 90); border_col = (35, 40, 55)
            ns = self._txt(f_small,str(si + 1),num_col)
            screen.blit(ns, (sx + 5, slot_y + 3))
            wname = s_wd.get("short", s_wd["name"])
            _name_area_w = slot_w - 22 - 36
            # Font fallback to fit weapon name without clipping
            ws = self._txt(f_wn,wname,name_col)
            if ws.get_width() > _name_area_w and _name_area_w > 0:
                ws = self._txt(f_mod,wname,name_col)
            screen.blit(ws, (sx + 22, slot_y + 4))
            if si == 0:
                ammo_txt = "INF"; ammo_col = (80, 90, 110) if not is_active else (wc[0]//2, wc[1]//2, wc[2]//2)
            else:
                ammo_val = self.ammo.get(si, 0); ammo_txt = str(ammo_val)
                ammo_col = (255, 70, 70) if ammo_val < 10 else (name_col if not is_active else wc_bright)
            as_ = self._txt(f_wn,ammo_txt,ammo_col)
            screen.blit(as_, (sx + slot_w - as_.get_width() - 6, slot_y + 4))
            if si > 0 and si in self.ammo:
                ammo_val = self.ammo[si]
                ab_y = slot_y + slot_h - 7; ab_w = slot_w - 8; ab_h = 3
                pygame.draw.rect(screen, (15, 18, 26), (sx + 4, ab_y, ab_w, ab_h), 0, 2)
                if ammo_val > 0:
                    fill = min(1.0, ammo_val / 50)
                    ab_col = wc if ammo_val > 10 else (255, 60, 60)
                    pygame.draw.rect(screen, ab_col, (sx + 4, ab_y, int(ab_w * fill), ab_h), 0, 2)
            pygame.draw.rect(screen, border_col, (sx, slot_y, slot_w, slot_h), 1, 4)
        # === ACTION BUTTONS — right of weapon slots (single-line: NAME val) ===
        _abtn_gap = 4; _abtn_h = slot_h; _abtn_bx = slot_x_start + total_w + 8
        _abtn_y = slot_y; _abtn_pad = 8; _abtn_inner_gap = 5
        inv = self.inventory
        # Button definitions: (name, color, is_active, count_or_status, rect_attr)
        _action_btns = [
            ("[Q] SHIELD", SHIELD_COLOR, self.shield_timer > 0, inv.get("shield", 0), "_shield_btn_rect"),
            ("[E] HP", (0, 255, 100), False, inv.get("health", 0), "_hp_btn_rect"),
            ("[R] AMMO", AMMO_COLOR, False, inv.get("ammo", 0), "_ammo_btn_rect"),
            ("[T] PWR", (255, 100, 50), self.power_boost_timer > 0, inv.get("power", 0), "_pwr_btn_rect"),
            ("[Y] ULT", ULT_COLOR, self.ult_active_timer > 0,
             "RDY" if self.ult_meter >= self.max_ult else f"{int(self.ult_meter / max(1, self.max_ult) * 100)}%",
             "_ult_btn_rect"),
        ]
        for _ab_name, _ab_col, _ab_active, _ab_val, _ab_attr in _action_btns:
            # State flags
            _ab_has = (isinstance(_ab_val, int) and _ab_val > 0) or (isinstance(_ab_val, str) and _ab_val == "RDY")
            _ab_on = _ab_active
            # Colors
            _ab_base = _ab_col if _ab_on else (
                (_ab_col[0]//2, _ab_col[1]//2, _ab_col[2]//2) if _ab_has else (45, 55, 70))
            _ab_txt_col = (min(255, _ab_col[0]+80), min(255, _ab_col[1]+80), min(255, _ab_col[2]+80)) if (_ab_on or _ab_has) else (85, 95, 110)
            # Pre-render text: NAME val
            _ab_ns = self._txt(f_mod,_ab_name,_ab_txt_col)
            _ab_val_str = f"x{_ab_val}" if isinstance(_ab_val, int) else str(_ab_val)
            _ab_val_col = _ab_col if _ab_on else (CLR.GREEN if _ab_val == "RDY" else (180, 200, 230) if _ab_has else (70, 80, 95))
            _ab_vs = self._txt(f_mod,_ab_val_str,_ab_val_col) if _ab_val else None
            # Compute width: pad + NAME + gap + val + pad
            _ab_content_w = _ab_ns.get_width()
            if _ab_vs: _ab_content_w += _abtn_inner_gap + _ab_vs.get_width()
            _ab_w = _ab_content_w + _abtn_pad * 2
            # Background
            _ab_bg = (_ab_base[0]//5, _ab_base[1]//5, _ab_base[2]//5)
            pygame.draw.rect(screen, _ab_bg, (_abtn_bx, _abtn_y, _ab_w, _abtn_h), 0, 4)
            # Top accent bar
            pygame.draw.rect(screen, _ab_base, (_abtn_bx, _abtn_y, _ab_w, 2), 0)
            # Border
            if _ab_on:
                _ab_pulse = abs(math.sin(_ft * PULSE_FREQ_HUD))
                _ab_glow = (int(_ab_col[0] * _ab_pulse), int(_ab_col[1] * _ab_pulse), int(_ab_col[2] * _ab_pulse))
                pygame.draw.rect(screen, _ab_glow, (_abtn_bx, _abtn_y, _ab_w, _abtn_h), 2, 4)
            else:
                _ab_bdr = (_ab_base[0]//2 + 20, _ab_base[1]//2 + 20, _ab_base[2]//2 + 20) if _ab_has else (55, 65, 80)
                pygame.draw.rect(screen, _ab_bdr, (_abtn_bx, _abtn_y, _ab_w, _abtn_h), 1, 4)
            # Single-line text: NAME val — vertically centered
            _ab_text_y = _abtn_y + (_abtn_h - _ab_ns.get_height()) // 2
            _ab_tx = _abtn_bx + _abtn_pad
            screen.blit(_ab_ns, (_ab_tx, _ab_text_y))
            if _ab_vs:
                _ab_tx += _ab_ns.get_width() + _abtn_inner_gap
                screen.blit(_ab_vs, (_ab_tx, _ab_text_y))
            # Timer bar at bottom edge for active abilities
            if _ab_on and "SHIELD" in _ab_name:
                _tb_pct = min(1.0, self.shield_timer / max(1, int(SHIELD_DURATION_BASE * getattr(self, '_shield_dur_mult', 1.0))))
                _tb_w = _ab_w - 6
                pygame.draw.rect(screen, (15, 18, 26), (_abtn_bx + 3, _abtn_y + _abtn_h - 4, _tb_w, 3), 0, 1)
                pygame.draw.rect(screen, _ab_col, (_abtn_bx + 3, _abtn_y + _abtn_h - 4, int(_tb_w * _tb_pct), 3), 0, 1)
            elif _ab_on and "PWR" in _ab_name:
                _tb_pct = min(1.0, self.power_boost_timer / POWER_BOOST_DURATION)
                _tb_w = _ab_w - 6
                pygame.draw.rect(screen, (15, 18, 26), (_abtn_bx + 3, _abtn_y + _abtn_h - 4, _tb_w, 3), 0, 1)
                pygame.draw.rect(screen, _ab_col, (_abtn_bx + 3, _abtn_y + _abtn_h - 4, int(_tb_w * _tb_pct), 3), 0, 1)
            elif "ULT" in _ab_name and not _ab_on and self.ult_meter < self.max_ult:
                _tb_pct = min(1.0, self.ult_meter / max(1, self.max_ult))
                _tb_w = _ab_w - 6
                pygame.draw.rect(screen, (15, 18, 26), (_abtn_bx + 3, _abtn_y + _abtn_h - 4, _tb_w, 3), 0, 1)
                pygame.draw.rect(screen, ULT_COLOR, (_abtn_bx + 3, _abtn_y + _abtn_h - 4, int(_tb_w * _tb_pct), 3), 0, 1)
            # Store rect for click handling
            setattr(self, _ab_attr, pygame.Rect(_abtn_bx, _abtn_y, _ab_w, _abtn_h))
            _abtn_bx += _ab_w + _abtn_gap
        # === AUTO-FIRE TOGGLE — immediately left of weapon slots (single-line) ===
        _af_on = self._autofire_on
        _af_col = CLR.GREEN if _af_on else CLR.DIM
        _af_status = "ON" if _af_on else "OFF"
        _af_lbl_s = self._txt(f_mod,"AUTO",_af_col)
        _af_sts_s = self._txt(f_mod,_af_status,CLR.GREEN if _af_on else (70, 80, 95))
        _af_w = _abtn_pad * 2 + _af_lbl_s.get_width() + _abtn_inner_gap + _af_sts_s.get_width()
        _af_h = slot_h; _af_gap = 8
        _af_x = slot_x_start - _af_w - _af_gap
        _af_y = slot_y
        _af_r = pygame.Rect(_af_x, _af_y, _af_w, _af_h)
        self._autofire_btn_rect = _af_r
        _af_bg_col = (30, 60, 20) if _af_on else (20, 25, 35)
        pygame.draw.rect(screen, (_af_bg_col[0]//2, _af_bg_col[1]//2, _af_bg_col[2]//2), (_af_x, _af_y, _af_w, _af_h), 0, 4)
        _af_accent = CLR.GREEN if _af_on else (45, 55, 70)
        pygame.draw.rect(screen, _af_accent, (_af_x, _af_y, _af_w, 2), 0)
        _af_border = CLR.GREEN if _af_on else (80, 100, 140)
        pygame.draw.rect(screen, _af_border, _af_r, 1, 4)
        _af_text_y = _af_y + (_af_h - _af_lbl_s.get_height()) // 2
        _af_tx = _af_x + _abtn_pad
        screen.blit(_af_lbl_s, (_af_tx, _af_text_y))
        screen.blit(_af_sts_s, (_af_tx + _af_lbl_s.get_width() + _abtn_inner_gap, _af_text_y))
        _af_dot_col = CLR.GREEN if _af_on else (60, 60, 60)
        pygame.draw.circle(screen, _af_dot_col, (_af_r.right - 6, _af_r.y + 6), 3)
        # === DASH BUTTON — left of auto-fire (single-line) ===
        _dash_cd = self.dash_cooldown
        _dash_ready = _dash_cd <= 0
        _dash_col = ELEMENTAL_COLOR if _dash_ready else (45, 55, 70)
        _dash_txt = (min(255, ELEMENTAL_COLOR[0]+60), min(255, ELEMENTAL_COLOR[1]+60), min(255, ELEMENTAL_COLOR[2]+60)) if _dash_ready else (85, 95, 110)
        _dn_s = self._txt(f_mod,"DASH",_dash_txt)
        _dash_w = _abtn_pad * 2 + _dn_s.get_width()
        _dash_gap = 4
        _dash_x = _af_x - _dash_w - _dash_gap  # left of auto-fire
        _dash_y = slot_y; _dash_h = slot_h
        _dash_bg = (_dash_col[0]//5, _dash_col[1]//5, _dash_col[2]//5)
        pygame.draw.rect(screen, _dash_bg, (_dash_x, _dash_y, _dash_w, _dash_h), 0, 4)
        pygame.draw.rect(screen, _dash_col, (_dash_x, _dash_y, _dash_w, 2), 0)
        if _dash_ready:
            pygame.draw.rect(screen, ELEMENTAL_COLOR, (_dash_x, _dash_y, _dash_w, _dash_h), 1, 4)
        else:
            pygame.draw.rect(screen, (55, 65, 80), (_dash_x, _dash_y, _dash_w, _dash_h), 1, 4)
            # Cooldown bar at bottom edge
            _dcd_max = max(20, 120 - self.app.save_data["perm_levels"]["dash"] * 15 - CHASSIS[self.app.save_data["current_chassis"]]["dash"])
            _dcd_pct = 1.0 - min(1.0, _dash_cd / max(1, _dcd_max))
            _dcd_bw = _dash_w - 6
            pygame.draw.rect(screen, (15, 18, 26), (_dash_x + 3, _dash_y + _dash_h - 4, _dcd_bw, 3), 0, 1)
            pygame.draw.rect(screen, ELEMENTAL_COLOR, (_dash_x + 3, _dash_y + _dash_h - 4, int(_dcd_bw * _dcd_pct), 3), 0, 1)
        _dash_text_y = _dash_y + (_dash_h - _dn_s.get_height()) // 2
        screen.blit(_dn_s, (_dash_x + _abtn_pad, _dash_text_y))
        self._dash_btn_rect = pygame.Rect(_dash_x, _dash_y, _dash_w, _dash_h)
        # === MERC SQUAD ICONS — left of DASH, same height as weapon slots ===
        _merc_icon_x = _dash_x  # will grow leftward
        if self._merc_squads:
            _mi_gap = 4; _mi_pad = 6; _mi_h = slot_h; _mi_y = slot_y
            # Build list of purchased mercs in key order (right to left, closest to DASH first)
            _purchased_mercs = [_mt for _mt in reversed(MERC_KEY_ORDER) if _mt in self._merc_squads]
            for _mt in _purchased_mercs:
                _md = self._merc_squads[_mt]
                _mstats = MERC_STATS.get(_mt, MERC_STATS["strike"])
                _mcol = _mstats["color"]
                _mkey = MERC_KEY_LABELS.get(_mt, "F?")
                _mname = MERC_DISPLAY_NAMES.get(_mt, _mt.upper())
                _m_alive = [ms for ms in _md["ships"] if not ms.destroyed]
                # Compute content
                if _md["deployed"] and _m_alive:
                    _m_count = len(_m_alive)
                    # Bomber is time-based, others are HP-based
                    if _mt == "bomber":
                        _m_t = max((ms.timer for ms in _m_alive), default=0)
                        _m_secs = max(0, _m_t / 60.0)
                        _m_hp_max = max((ms.max_timer for ms in _m_alive), default=1)
                        _m_hp_sum = _m_t  # reuse for bar fill
                        _mi_vs_text = f"{_m_secs:.0f}s"
                    else:
                        _m_hp_sum = sum(ms.health for ms in _m_alive)
                        _m_hp_max = sum(ms.max_health for ms in _m_alive)
                        _mi_vs_text = f"{int(_m_hp_sum)}HP"
                    _mi_ns = self._txt(f_mod,f"{_mname} x{_m_count}",_mcol)
                    _mi_vs = self._txt(f_mod,_mi_vs_text,_mcol)
                    _mi_w = _mi_pad * 2 + _mi_ns.get_width() + 5 + _mi_vs.get_width()
                    _mi_x = _merc_icon_x - _mi_w - _mi_gap
                    # Active: pulsing background
                    _mi_bg = (_mcol[0]//6, _mcol[1]//6, _mcol[2]//6)
                    pygame.draw.rect(screen, _mi_bg, (_mi_x, _mi_y, _mi_w, _mi_h), 0, 4)
                    _m_pulse = abs(math.sin(_ft * PULSE_FREQ_HUD))
                    _ab_glow_c = (int(_mcol[0] * 0.5 + _mcol[0] * 0.5 * _m_pulse),
                                  int(_mcol[1] * 0.5 + _mcol[1] * 0.5 * _m_pulse),
                                  int(_mcol[2] * 0.5 + _mcol[2] * 0.5 * _m_pulse))
                    pygame.draw.rect(screen, _ab_glow_c, (_mi_x, _mi_y, _mi_w, 2), 0)
                    pygame.draw.rect(screen, _ab_glow_c, (_mi_x, _mi_y, _mi_w, _mi_h), 1, 4)
                    _mi_ty = _mi_y + (_mi_h - _mi_ns.get_height()) // 2
                    screen.blit(_mi_ns, (_mi_x + _mi_pad, _mi_ty))
                    screen.blit(_mi_vs, (_mi_x + _mi_pad + _mi_ns.get_width() + 5, _mi_ty))
                    # HP bar at bottom
                    _m_fill = _m_hp_sum / max(1, _m_hp_max)
                    _m_bw = _mi_w - 6
                    pygame.draw.rect(screen, (15, 18, 26), (_mi_x + 3, _mi_y + _mi_h - 4, _m_bw, 3), 0, 1)
                    pygame.draw.rect(screen, _mcol, (_mi_x + 3, _mi_y + _mi_h - 4, int(_m_bw * _m_fill), 3), 0, 1)
                    setattr(self, f'_merc_btn_{_mt}', pygame.Rect(_mi_x, _mi_y, _mi_w, _mi_h))
                elif _md["deployed"] and not _m_alive:
                    # All ships destroyed
                    _mi_ns = self._txt(f_mod,f"{_mname}",(60, 65, 75))
                    _mi_vs = self._txt(f_mod,"FALLEN",(50, 55, 65))
                    _mi_w = _mi_pad * 2 + _mi_ns.get_width() + 5 + _mi_vs.get_width()
                    _mi_x = _merc_icon_x - _mi_w - _mi_gap
                    pygame.draw.rect(screen, (18, 20, 28), (_mi_x, _mi_y, _mi_w, _mi_h), 0, 4)
                    pygame.draw.rect(screen, (40, 45, 55), (_mi_x, _mi_y, _mi_w, _mi_h), 1, 4)
                    _mi_ty = _mi_y + (_mi_h - _mi_ns.get_height()) // 2
                    screen.blit(_mi_ns, (_mi_x + _mi_pad, _mi_ty))
                    screen.blit(_mi_vs, (_mi_x + _mi_pad + _mi_ns.get_width() + 5, _mi_ty))
                elif _md["available"]:
                    # Ready — bright, touchable
                    _mi_kl = self._txt(f_mod,f"[{_mkey}]",(200, 200, 140))
                    _mi_ns = self._txt(f_mod,_mname,(min(255, _mcol[0]+60), min(255, _mcol[1]+60), min(255, _mcol[2]+60)))
                    _mi_w = _mi_pad * 2 + _mi_kl.get_width() + 4 + _mi_ns.get_width()
                    _mi_x = _merc_icon_x - _mi_w - _mi_gap
                    _mi_bg = (_mcol[0]//8, _mcol[1]//8, _mcol[2]//8)
                    pygame.draw.rect(screen, _mi_bg, (_mi_x, _mi_y, _mi_w, _mi_h), 0, 4)
                    pygame.draw.rect(screen, _mcol, (_mi_x, _mi_y, _mi_w, 2), 0)
                    pygame.draw.rect(screen, (_mcol[0]//3, _mcol[1]//3, _mcol[2]//3), (_mi_x, _mi_y, _mi_w, _mi_h), 1, 4)
                    _mi_ty = _mi_y + (_mi_h - _mi_kl.get_height()) // 2
                    screen.blit(_mi_kl, (_mi_x + _mi_pad, _mi_ty))
                    screen.blit(_mi_ns, (_mi_x + _mi_pad + _mi_kl.get_width() + 4, _mi_ty))
                    setattr(self, f'_merc_btn_{_mt}', pygame.Rect(_mi_x, _mi_y, _mi_w, _mi_h))
                else:
                    continue
                _merc_icon_x = _mi_x
        # === LEFT SECTION: SYNERGY + DEVICES ===
        _left_x = 10; _left_y = HEIGHT - bot_h + 4
        _left_max = min(_dash_x, _merc_icon_x) - 14
        # -- SYNERGY mods (top row, compact) --
        active_mods = self.active_synergies
        if active_mods:
            syn_colors = {"Overclock": (50,200,255), "Heavy Caliber": (255,140,50), "Vampirism": (180,0,60),
                           "Splitter": KINETIC_COLOR, "Chain Lightning": ENERGY_COLOR, "Shrapnel": EXPLOSIVE_COLOR,
                           "Thermite": ELEMENTAL_COLOR, "Nanobots": (100,255,100), "Engine Trail": (255,200,50),
                           "Last Stand": (255,255,100)}
            _syn_lbl = self._txt(f_mod,"SYNERGY",(140, 100, 180))
            screen.blit(_syn_lbl, (_left_x, _left_y))
            _sx = _left_x + _syn_lbl.get_width() + 6
            for mod_name in active_mods:
                mc = syn_colors.get(mod_name, (180,180,200))
                bright = (min(255, mc[0]+60), min(255, mc[1]+60), min(255, mc[2]+60))
                short_name = mod_name[:10].upper()
                ms = self._txt(f_mod,short_name,bright)
                pw = ms.get_width() + 10; ph = 14
                if _sx + pw > _left_max: break
                pygame.draw.rect(screen, (mc[0]//8, mc[1]//8, mc[2]//8), (_sx, _left_y, pw, ph), 0, 2)
                pygame.draw.rect(screen, mc, (_sx, _left_y, 2, ph), 0)
                screen.blit(ms, (_sx + 6, _left_y + 1))
                pygame.draw.rect(screen, (mc[0]//3, mc[1]//3, mc[2]//3), (_sx, _left_y, pw, ph), 1, 2)
                _sx += pw + 3
        # -- DEVICES (middle row) — items now shown as action buttons right of weapon slots --
        _act_y = HEIGHT - bot_h + 22
        _act_x = _left_x
        _act_h = 28; _act_gap = 4
        # -- DEVICE ABILITY SLOTS (equipped active devices shown as buttons) --
        _devices = getattr(self, 'equipped_devices', [])
        _dev_colors = {"Plasma Shield": SHIELD_COLOR, "Cryo Barrier": (100, 220, 255), "Reactive Armor": (255, 140, 50),
                       "Overcharge Core": (255, 100, 30), "Critical Lens": (255, 255, 100), "Blade Array": (200, 50, 50),
                       "Ammo Fabricator": AMMO_COLOR, "Scrap Magnet": (200, 180, 100), "Targeting Matrix": (100, 200, 150),
                       "Predator Scope": (255, 80, 80), "Ember Drive": (255, 140, 40), "Void Thrusters": (160, 100, 255),
                       "Neutron Hull": (80, 200, 80), "Guided Laser Array": (80, 200, 255)}
        if _devices:
            _dev_lbl = self._txt(f_mod,"DEVICES",(120, 180, 140))
            screen.blit(_dev_lbl, (_act_x, _act_y))
            _act_x += _dev_lbl.get_width() + 4
            for _di, _dname in enumerate(_devices):
                if _act_x + 50 > _left_max: break
                _dc = _dev_colors.get(_dname, (120, 140, 160))
                _dc_br = (min(255, _dc[0]+60), min(255, _dc[1]+60), min(255, _dc[2]+60))
                _dw = 58
                # Device slot background
                pygame.draw.rect(screen, (_dc[0]//8, _dc[1]//8, _dc[2]//8), (_act_x, _act_y, _dw, _act_h), 0, 3)
                pygame.draw.rect(screen, _dc, (_act_x, _act_y, _dw, 2), 0)
                # Device short name
                _dshort = _dname.split()[0][:7].upper()
                _ds = self._txt(f_mod,_dshort,_dc_br)
                screen.blit(_ds, (_act_x + 4, _act_y + 3))
                # Active indicator (always on for passive devices)
                pygame.draw.circle(screen, _dc, (_act_x + _dw - 8, _act_y + 8), 3)
                pygame.draw.rect(screen, (_dc[0]//3, _dc[1]//3, _dc[2]//3), (_act_x, _act_y, _dw, _act_h), 1, 3)
                _act_x += _dw + 3
        # Items now shown as action buttons right of weapon slots (no separate left-section rendering)
        # -- DEPLOYABLE DEVICES + MERC SQUAD STATUS (third row) --
        _dep_y = HEIGHT - bot_h + 46
        _dep_x = _left_x
        _deployable_slots = [
            ("Missile Battery", "Z", (255, 80, 40)),
            ("Tesla Pylon", "X", (100, 180, 255)),
            ("Shield Drone", "C", (80, 220, 255)),
            ("Flame Sentry", "V", (255, 120, 30)),
        ]
        _has_deployables = any(dn in self.equipped_devices for dn, _, _ in _deployable_slots)
        if _has_deployables:
            for _dn, _dk, _dpc in _deployable_slots:
                if _dn not in self.equipped_devices:
                    continue
                if _dep_x + 80 > _left_max:
                    break
                _dp_charge = self._deploy_charges.get(_dn, 0)
                _dp_active = any(t.get("type_name") == _dn for t in self._deployed_turrets)
                _dpw = 82
                if _dp_active:
                    # Find the deployed turret to show remaining timer
                    _dp_timer = 0
                    _dp_max_timer = 1
                    for _dt in self._deployed_turrets:
                        if _dt.get("type_name") == _dn:
                            _dp_timer = _dt.get("timer", 0)
                            _dp_max_timer = max(1, _dt.get("max_timer", _dp_timer))
                            break
                    _dp_secs = max(0, _dp_timer / 60.0)
                    _dp_bg = (_dpc[0]//6, _dpc[1]//6, _dpc[2]//6)
                    pygame.draw.rect(screen, _dp_bg, (_dep_x, _dep_y, _dpw, 16), 0, 3)
                    _dp_pulse = abs(math.sin(pygame.time.get_ticks() * PULSE_FREQ_HUD))
                    _dp_glow = (int(_dpc[0] * 0.4 + _dpc[0] * 0.6 * _dp_pulse),
                                int(_dpc[1] * 0.4 + _dpc[1] * 0.6 * _dp_pulse),
                                int(_dpc[2] * 0.4 + _dpc[2] * 0.6 * _dp_pulse))
                    _dp_short = _dn.split()[0][:5].upper()
                    _dp_txt = self._txt(f_mod,f"[{_dk}]{_dp_short} {_dp_secs:.0f}s",_dp_glow)
                    screen.blit(_dp_txt, (_dep_x + 3, _dep_y + 1))
                    # Timer bar
                    _dp_fill = _dp_timer / _dp_max_timer
                    _dp_bw = _dpw - 6
                    pygame.draw.rect(screen, (15, 18, 26), (_dep_x + 3, _dep_y + 13, _dp_bw, 2), 0, 1)
                    pygame.draw.rect(screen, _dpc, (_dep_x + 3, _dep_y + 13, int(_dp_bw * _dp_fill), 2), 0, 1)
                    pygame.draw.rect(screen, (_dpc[0]//3, _dpc[1]//3, _dpc[2]//3), (_dep_x, _dep_y, _dpw, 16), 1, 3)
                elif _dp_charge > 0:
                    # Ready to deploy
                    _dp_bg = (_dpc[0]//8, _dpc[1]//8, _dpc[2]//8)
                    pygame.draw.rect(screen, _dp_bg, (_dep_x, _dep_y, _dpw, 16), 0, 3)
                    _dp_short = _dn.split()[0][:5].upper()
                    _dp_key_s = self._txt(f_mod,f"[{_dk}]",(200, 200, 140))
                    screen.blit(_dp_key_s, (_dep_x + 3, _dep_y + 1))
                    _dp_txt = self._txt(f_mod,_dp_short,(min(255, _dpc[0]+60), min(255, _dpc[1]+60), min(255, _dpc[2]+60)))
                    screen.blit(_dp_txt, (_dep_x + 3 + _dp_key_s.get_width() + 2, _dep_y + 1))
                    _rdy_s = self._txt(f_mod,"RDY",CLR.GREEN)
                    screen.blit(_rdy_s, (_dep_x + _dpw - _rdy_s.get_width() - 4, _dep_y + 1))
                    pygame.draw.rect(screen, (_dpc[0]//3, _dpc[1]//3, _dpc[2]//3), (_dep_x, _dep_y, _dpw, 16), 1, 3)
                else:
                    # Charge depleted, waiting for expiry
                    pygame.draw.rect(screen, (18, 20, 28), (_dep_x, _dep_y, _dpw, 16), 0, 3)
                    _dp_short = _dn.split()[0][:5].upper()
                    _dp_txt = self._txt(f_mod,f"[{_dk}]{_dp_short}",(70, 80, 95))
                    screen.blit(_dp_txt, (_dep_x + 3, _dep_y + 1))
                    pygame.draw.rect(screen, (40, 45, 55), (_dep_x, _dep_y, _dpw, 16), 1, 3)
                # Store rect for touch button click detection
                _dep_btn_attr = {"Missile Battery": "_deploy_btn_missile", "Tesla Pylon": "_deploy_btn_tesla",
                                 "Shield Drone": "_deploy_btn_shield", "Flame Sentry": "_deploy_btn_flame"}.get(_dn)
                if _dep_btn_attr:
                    setattr(self, _dep_btn_attr, pygame.Rect(_dep_x, _dep_y, _dpw, 16))
                _dep_x += _dpw + 3
        # (Merc squad icons are rendered left of weapon slots — see merc icon section below)
        # (Resources moved to top-right HUD bar)
        # === EXPLORE MINI-OBJECTIVE HUD ===
        if self.wave_phase == "explore" and self._explore_objective and not self._explore_obj_complete:
            _obj = self._explore_objective
            _obj_label = _obj.get("label", _obj.get("key", "OBJECTIVE"))
            _obj_target = _obj["target"]
            _obj_prog = min(self._explore_obj_progress, _obj_target)
            _obj_x = WIDTH - int(WIDTH * 0.22)
            _obj_y = int(HEIGHT * 0.06)
            _obj_w = int(WIDTH * 0.19)
            _obj_col = (100, 220, 255)
            _obj_lbl_s = self._obj_hud_font.render(_obj_label, True,_obj_col)
            screen.blit(_obj_lbl_s, (_obj_x, _obj_y))
            _obj_prog_s = self._obj_hud_font.render(f"{_obj_prog}/{_obj_target}", True,CLR.TEXT)
            screen.blit(_obj_prog_s, (_obj_x + _obj_w - _obj_prog_s.get_width(), _obj_y))
            _obj_bar_y = _obj_y + self._obj_hud_font.get_height() + 3
            _obj_bar_h = 4
            pygame.draw.rect(screen, CLR_BAR_BG, (_obj_x, _obj_bar_y, _obj_w, _obj_bar_h))
            _obj_fill = _obj_prog / max(_obj_target, 1)
            if _obj_fill > 0:
                pygame.draw.rect(screen, _obj_col, (_obj_x, _obj_bar_y, int(_obj_w * _obj_fill), _obj_bar_h))
            _obj_reward = self._obj_hud_font_sm.render(f"+{_obj['reward_credits']} CR", True,CLR.DIM)
            screen.blit(_obj_reward, (_obj_x, _obj_bar_y + _obj_bar_h + 2))
        elif self.wave_phase == "explore" and self._explore_obj_complete:
            _obj_done_s = self._obj_hud_font.render("OBJECTIVE COMPLETE!", True,(100, 255, 150))
            screen.blit(_obj_done_s, (WIDTH - int(WIDTH * 0.22), int(HEIGHT * 0.06)))
        # === SOLAR SURGE COUNTDOWN HUD ===
        if self.wave_phase == "explore" and self._solar_surge_active:
            _ss_interval = SOLAR_SURGE_CONFIG["damage_interval"]
            _ss_warn_t = SOLAR_SURGE_CONFIG["warning_time"]
            _ss_remaining = _ss_interval - self._solar_surge_timer
            _ss_secs = max(0, _ss_remaining / 60.0)
            _ss_fill = self._solar_surge_timer / max(_ss_interval, 1)
            _ss_in_warning = _ss_remaining <= _ss_warn_t
            # Position: top-center, wider panel
            _ss_hud_w = int(WIDTH * 0.28)
            _ss_hud_x = WIDTH // 2 - _ss_hud_w // 2
            _ss_hud_y = int(HEIGHT * 0.025)
            # Background panel — taller for bigger fonts
            _ss_panel_h = 52
            _ss_panel_r = pygame.Rect(_ss_hud_x - 10, _ss_hud_y - 6, _ss_hud_w + 20, _ss_panel_h)
            pygame.draw.rect(screen, (30, 15, 0), _ss_panel_r, 0, 8)
            # Pulsing border during warning phase
            if _ss_in_warning:
                _ss_pulse = abs(math.sin(pygame.time.get_ticks() * PULSE_FREQ_HUD))
                _ss_border_col = (
                    int(255 * (0.5 + 0.5 * _ss_pulse)),
                    int(100 * (0.3 + 0.3 * _ss_pulse)),
                    0)
                pygame.draw.rect(screen, _ss_border_col, _ss_panel_r, 2, 8)
            else:
                pygame.draw.rect(screen, (120, 60, 0), _ss_panel_r, 1, 8)
            # Label + countdown seconds — big readable fonts
            _ss_label_col = (255, 80, 50) if _ss_in_warning else (255, 180, 50)
            _ss_label_txt = "SURGE PULSE" if not _ss_in_warning else "RAISE SHIELDS!"
            _ss_lbl_s = self._surge_hud_font.render(_ss_label_txt, True,_ss_label_col)
            screen.blit(_ss_lbl_s, (_ss_hud_x, _ss_hud_y))
            # Big countdown number
            _ss_sec_txt = f"{_ss_secs:.1f}s"
            _ss_sec_font = self._surge_hud_font_lg if _ss_in_warning else self._surge_hud_font
            _ss_sec_col = (255, 80, 50) if _ss_in_warning else CLR.TEXT
            _ss_sec_s = _ss_sec_font.render(_ss_sec_txt, True,_ss_sec_col)
            screen.blit(_ss_sec_s, (_ss_hud_x + _ss_hud_w - _ss_sec_s.get_width(), _ss_hud_y))
            # Countdown bar — thicker
            _ss_bar_y = _ss_hud_y + self._surge_hud_font.get_height() + 4
            _ss_bar_h = 7
            pygame.draw.rect(screen, CLR_BAR_BG, (_ss_hud_x, _ss_bar_y, _ss_hud_w, _ss_bar_h))
            _ss_bar_col = (255, 80, 50) if _ss_in_warning else (255, 160, 40)
            if _ss_fill > 0:
                pygame.draw.rect(screen, _ss_bar_col, (_ss_hud_x, _ss_bar_y, int(_ss_hud_w * _ss_fill), _ss_bar_h))
        # === WAVE CLEAR - Simplified sweep (2 seconds only) ===
        if self.wave_phase == "explore" and self.wave_clear_timer > 0:
            wc_cx, wc_cy = WIDTH // 2, HEIGHT // 2 - 50
            if self._wc_text_white is None:
                self._wc_text_white = self._wc_font.render("WAVE CLEAR!", True,CLR.TEXT)
            # Horizontal accent lines (direct draws, no SRCALPHA)
            _wc_half = int(WIDTH * 0.25)
            _wc_dim = (20, 80, 30)
            pygame.draw.line(screen, _wc_dim, (wc_cx - _wc_half, wc_cy - 22), (wc_cx + _wc_half, wc_cy - 22), 1)
            pygame.draw.line(screen, _wc_dim, (wc_cx - _wc_half, wc_cy + 22), (wc_cx + _wc_half, wc_cy + 22), 1)
            pygame.draw.line(screen, (40, 160, 60), (wc_cx - _wc_half, wc_cy), (wc_cx + _wc_half, wc_cy), 2)
            # Core text with glow
            wc_g = self._wc_font.render("WAVE CLEAR!", True,(100, 255, 100))
            wtx = wc_cx - self._wc_text_white.get_width() // 2
            wty = wc_cy - self._wc_text_white.get_height() // 2
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(wc_g, (wtx + dx, wty + dy))
            screen.blit(self._wc_text_white, (wtx, wty))
        # Pause overlay - enhanced with game context
        if self.paused:
            self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARK)
            f_pause = self._f_pause
            f_h = self._f_h
            f_b = self._f_b
            f_s = self._f_s
            f_xs = self._f_xs
            # Main panel
            pw, ph = 700, 700
            px, py = WIDTH // 2 - pw // 2, HEIGHT // 2 - ph // 2
            t_draw_panel(screen, pygame.Rect(px, py, pw, ph))
            # Title
            p_s = f_pause.render("PAUSED", True,CLR.CYAN)
            screen.blit(p_s, (WIDTH // 2 - p_s.get_width() // 2, py + 14))
            pygame.draw.line(screen, CLR.CYAN, (px + 30, py + 62), (px + pw - 30, py + 62), 1)
            # --- Left column: Mission Status ---
            lx = px + 30; col_w = (pw - 80) // 2
            ry = py + 74
            screen.blit(f_b.render("MISSION STATUS", True,CLR.TEXT), (lx, ry)); ry += 28
            chassis_name = self.app.save_data["current_chassis"]
            chassis_col = CHASSIS[chassis_name]["color"]
            status_items = [
                ("Wave", str(self.current_wave), CLR.CYAN),
                ("Score", f"{self.score:,}", (50, 255, 255)),
                ("Hull", f"{self.current_health}/{self.max_health}", HEALTH_COLOR if self.current_health > 1 else (255, 60, 60)),
                ("Chassis", chassis_name, chassis_col),
                ("Difficulty", {0.5:"RECON",1.0:"STRIKE",1.5:"OVERKILL",2.0:"EXTINCTION"}.get(self.diff_mult,"CUSTOM"), CLR.TEXT),
            ]
            if self.shield_timer > 0:
                status_items.append(("Shield", "ACTIVE", SHIELD_COLOR))
            if self.ult_active_timer > 0:
                status_items.append(("Ultimate", "ACTIVE", ULT_COLOR))
            elif self.ult_meter >= self.max_ult:
                status_items.append(("Ultimate", "READY", ULT_COLOR))
            for label, val, col in status_items:
                screen.blit(f_s.render(label, True,CLR.DIM), (lx, ry))
                lbl_w = f_s.size(label)[0] + 8
                val_max = col_w - lbl_w
                _vf = f_s
                if _vf.size(val)[0] > val_max:
                    _vf = f_xs  # Fallback to smaller font
                vs = _vf.render(val, True,col)
                screen.blit(vs, (lx + col_w - vs.get_width(), ry))
                ry += 22
            # --- Right column: Loadout ---
            rx_col = px + pw // 2 + 10
            ry2 = py + 74
            screen.blit(f_b.render("LOADOUT", True,CLR.TEXT), (rx_col, ry2)); ry2 += 28
            # Weapons
            for si, wid in enumerate(self.gameplay_loadout):
                wdata = WEAPONS.get(wid, {})
                wname = wdata.get("name", "???")
                is_cur = si == self.current_slot
                wc = (255, 255, 100) if is_cur else CLR.DIM
                prefix = ">" if is_cur else " "
                ammo_str = ""
                if si > 0 and si in self.ammo:
                    ammo_str = f" [{self.ammo[si]}]"
                w_txt = f"{prefix} {wname}{ammo_str}"
                max_w_txt = px + pw - rx_col - 30
                if f_s.size(w_txt)[0] > max_w_txt:
                    w_txt = f"{prefix} {wname[:10]}{ammo_str}"
                screen.blit(f_s.render(w_txt, True,wc), (rx_col, ry2))
                ry2 += 20
            ry2 += 6
            # Active synergies
            max_syn_w = px + pw - rx_col - 30
            if self.active_synergies:
                screen.blit(f_xs.render("MODS:", True,CLR.DIM), (rx_col, ry2)); ry2 += 18
                for sname in self.active_synergies[:4]:
                    s_txt = f"  {sname}"
                    _sf = f_xs
                    if _sf.size(s_txt)[0] > max_syn_w:
                        _sf = self._f_pause_sm
                    screen.blit(_sf.render(s_txt, True,CLR.GREEN), (rx_col, ry2)); ry2 += 16
                ry2 += 4
            # Equipped devices
            if self.equipped_devices:
                screen.blit(f_xs.render("DEVICES:", True,CLR.DIM), (rx_col, ry2)); ry2 += 18
                for dname in self.equipped_devices[:3]:
                    d_txt = f"  {dname}"
                    _df = f_xs
                    if _df.size(d_txt)[0] > max_syn_w:
                        _df = self._f_pause_sm
                    screen.blit(_df.render(d_txt, True,CLR.BLUE), (rx_col, ry2)); ry2 += 16
            # --- Combat stats this run ---
            stat_y = py + 370
            pygame.draw.line(screen, CLR.BORDER, (lx, stat_y), (px + pw - 30, stat_y), 1)
            screen.blit(f_b.render("RUN STATS", True,CLR.TEXT), (lx, stat_y + 6))
            cs = self.cumulative_stats; ws = self.objective_stats
            total_kills = cs.get("kills", 0) + ws.get("kills", 0)
            total_fired = cs.get("shots_fired", 0) + ws.get("shots_fired", 0)
            total_hit = cs.get("shots_hit", 0) + ws.get("shots_hit", 0)
            acc = int(total_hit / max(total_fired, 1) * 100)
            max_combo = max(cs.get("max_combo", 0), ws.get("max_combo", 0))
            run_stats = [
                ("Kills", str(total_kills), (255,100,100)),
                ("Accuracy", f"{acc}%", CLR.GREEN if acc > 50 else CLR.ORANGE),
                ("Best Combo", f"x{max_combo}", CLR.GOLD),
                ("Obj Streak", str(self.obj_streak), CLR.GREEN),
            ]
            sx = lx
            stat_col_w = (pw - 60) // 4
            for label, val, col in run_stats:
                screen.blit(f_xs.render(label, True,CLR.DIM), (sx, stat_y + 30))
                _stat_vf = f_b
                val_s = _stat_vf.render(val, True,col)
                if val_s.get_width() > stat_col_w - 8:
                    _stat_vf = f_s  # Fallback to smaller font
                    val_s = _stat_vf.render(val, True,col)
                screen.blit(val_s, (sx, stat_y + 46))
                sx += stat_col_w
            # --- Buttons ---
            btn_y = py + ph - 110
            pygame.draw.line(screen, CLR.BORDER, (lx, btn_y - 10), (px + pw - 30, btn_y - 10), 1)
            btn_w, btn_h = 280, 38
            # Resume (clickable)
            rbx = WIDTH // 2 - btn_w - 15
            self._resume_btn_rect = pygame.Rect(rbx, btn_y, btn_w, btn_h)
            pygame.draw.rect(screen, (30, 70, 40), (rbx, btn_y, btn_w, btn_h), 0, 5)
            pygame.draw.rect(screen, CLR.GREEN, (rbx, btn_y, btn_w, btn_h), 2, 5)
            rs = f_b.render("RESUME", True,CLR.GREEN)
            screen.blit(rs, (rbx + btn_w // 2 - rs.get_width() // 2, btn_y + 8))
            # Quit (clickable)
            qbx = WIDTH // 2 + 15
            self._quit_btn_rect = pygame.Rect(qbx, btn_y, btn_w, btn_h)
            pygame.draw.rect(screen, (70, 30, 30), (qbx, btn_y, btn_w, btn_h), 0, 5)
            pygame.draw.rect(screen, CLR.RED, (qbx, btn_y, btn_w, btn_h), 2, 5)
            qs = f_b.render("QUIT TO MENU", True,CLR.RED)
            screen.blit(qs, (qbx + btn_w // 2 - qs.get_width() // 2, btn_y + 8))
            # Controls button (centered below main buttons)
            _cb_w, _cb_h = 200, 32
            _cb_x = WIDTH // 2 - _cb_w // 2
            _cb_y = btn_y + btn_h + 14
            self._controls_btn_rect = pygame.Rect(_cb_x, _cb_y, _cb_w, _cb_h)
            pygame.draw.rect(screen, (20, 35, 50), (_cb_x, _cb_y, _cb_w, _cb_h), 0, 5)
            pygame.draw.rect(screen, CLR.CYAN, (_cb_x, _cb_y, _cb_w, _cb_h), 1, 5)
            _cb_s = f_s.render("CONTROLS", True,CLR.CYAN)
            screen.blit(_cb_s, (_cb_x + _cb_w // 2 - _cb_s.get_width() // 2, _cb_y + 6))
            # AI toggle button (below controls)
            _ai_btn_w, _ai_btn_h = 200, 32
            _ai_btn_x = WIDTH // 2 - _ai_btn_w // 2
            _ai_btn_y = _cb_y + _cb_h + 8
            self._ai_toggle_btn_rect = pygame.Rect(_ai_btn_x, _ai_btn_y, _ai_btn_w, _ai_btn_h)
            _ai_on = not self._ai_disabled
            _ai_btn_col = CLR.GREEN if _ai_on else CLR.RED
            _ai_btn_bg = (20, 45, 30) if _ai_on else (50, 20, 20)
            pygame.draw.rect(screen, _ai_btn_bg, (_ai_btn_x, _ai_btn_y, _ai_btn_w, _ai_btn_h), 0, 5)
            pygame.draw.rect(screen, _ai_btn_col, (_ai_btn_x, _ai_btn_y, _ai_btn_w, _ai_btn_h), 1, 5)
            _ai_btn_label = "AI: ON" if _ai_on else "AI: OFF"
            _ai_btn_s = f_s.render(_ai_btn_label, True,_ai_btn_col)
            screen.blit(_ai_btn_s, (_ai_btn_x + _ai_btn_w // 2 - _ai_btn_s.get_width() // 2, _ai_btn_y + 6))
            # Footer (below AI toggle)
            _ftr_s = f_xs.render("[A] Toggle AI   [F11] Fullscreen   [ESC] Resume", True,CLR.DIM)
            screen.blit(_ftr_s, (WIDTH // 2 - _ftr_s.get_width() // 2, _ai_btn_y + _ai_btn_h + 8))
            # === CONTROLS OVERLAY ===
            if self._show_controls:
                # Full opaque overlay to completely cover pause screen
                self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARKEST)
                # Panel — large enough for all content
                _cp_w = int(WIDTH * 0.56)  # ~1075px at 1920
                _cp_h = int(HEIGHT * 0.65)  # ~700px at 1080
                _cp_x = WIDTH // 2 - _cp_w // 2
                _cp_y = HEIGHT // 2 - _cp_h // 2
                t_draw_panel(screen, pygame.Rect(_cp_x, _cp_y, _cp_w, _cp_h))
                # Title
                _ct_s = f_h.render("CONTROLS", True,CLR.CYAN)
                screen.blit(_ct_s, (WIDTH // 2 - _ct_s.get_width() // 2, _cp_y + 16))
                pygame.draw.line(screen, CLR.CYAN, (_cp_x + 30, _cp_y + 54), (_cp_x + _cp_w - 30, _cp_y + 54), 1)
                # Two columns
                _col_half = _cp_w // 2
                _cl_x = _cp_x + 50  # left column start
                _cr_x = _cp_x + _col_half + 30  # right column start
                _key_w = 160  # width reserved for key label
                _row_h = 30  # row height
                # --- Left column: Movement & Combat ---
                _cy = _cp_y + 72
                _sec_s = f_s.render("MOVEMENT & COMBAT", True,CLR.GOLD)
                screen.blit(_sec_s, (_cl_x, _cy)); _cy += _row_h + 6
                _left_controls = [
                    ("W / UP", "Move Up"),
                    ("S / DOWN", "Move Down"),
                    ("A / LEFT", "Move Left"),
                    ("D / RIGHT", "Move Right"),
                    ("SPACE / CLICK", "Fire Weapon"),
                    ("SHIFT", "Dash"),
                    ("1 - 6", "Switch Weapon"),
                    ("Y", "Ultimate"),
                    ("ESC", "Pause"),
                    ("F11", "Fullscreen"),
                ]
                for _ck, _ca in _left_controls:
                    _cks = f_xs.render(_ck, True,CLR.CYAN)
                    _cas = f_xs.render(_ca, True,CLR.TEXT)
                    screen.blit(_cks, (_cl_x, _cy))
                    screen.blit(_cas, (_cl_x + _key_w, _cy))
                    _cy += _row_h
                # --- Right column: Items & Abilities ---
                _cy2 = _cp_y + 72
                _sec2_s = f_s.render("ITEMS & ABILITIES", True,CLR.GOLD)
                screen.blit(_sec2_s, (_cr_x, _cy2)); _cy2 += _row_h + 6
                _right_controls = [
                    ("Q", "Shield Charge"),
                    ("E", "HP Ration"),
                    ("R", "Ammo Refill"),
                    ("T", "Power Surge"),
                    ("Y", "Ultimate"),
                ]
                for _ck, _ca in _right_controls:
                    _cks = f_xs.render(_ck, True,CLR.CYAN)
                    _cas = f_xs.render(_ca, True,CLR.TEXT)
                    screen.blit(_cks, (_cr_x, _cy2))
                    screen.blit(_cas, (_cr_x + _key_w, _cy2))
                    _cy2 += _row_h
                # Legacy keys subsection
                _cy2 += 12
                _leg_s = f_xs.render("LEGACY KEYS", True,CLR.DIM)
                screen.blit(_leg_s, (_cr_x, _cy2)); _cy2 += _row_h
                _legacy_controls = [
                    ("F1", "HP Ration"),
                    ("F2", "Shield"),
                    ("F3", "Ammo Refill"),
                    ("F4", "Power Surge"),
                ]
                for _ck, _ca in _legacy_controls:
                    _cks = f_xs.render(_ck, True,(80, 100, 130))
                    _cas = f_xs.render(_ca, True,CLR.DIM)
                    screen.blit(_cks, (_cr_x, _cy2))
                    screen.blit(_cas, (_cr_x + _key_w, _cy2))
                    _cy2 += _row_h
                # Clickable buttons note
                _cy2 += 14
                _note_s = f_xs.render("All abilities also have clickable HUD buttons", True,CLR.DIM)
                screen.blit(_note_s, (_cr_x, _cy2))
                # Divider between columns
                pygame.draw.line(screen, CLR.BORDER2, (_cp_x + _col_half, _cp_y + 66), (_cp_x + _col_half, _cp_y + _cp_h - 70), 1)
                # BACK button
                _bk_w, _bk_h = 200, 38
                _bk_x = WIDTH // 2 - _bk_w // 2
                _bk_y = _cp_y + _cp_h - 60
                self._controls_back_rect = pygame.Rect(_bk_x, _bk_y, _bk_w, _bk_h)
                pygame.draw.rect(screen, (20, 35, 50), (_bk_x, _bk_y, _bk_w, _bk_h), 0, 5)
                pygame.draw.rect(screen, CLR.CYAN, (_bk_x, _bk_y, _bk_w, _bk_h), 1, 5)
                _bk_s = f_b.render("BACK", True,CLR.CYAN)
                screen.blit(_bk_s, (_bk_x + _bk_w // 2 - _bk_s.get_width() // 2, _bk_y + 8))
                # Footer hint
                _fh_s = f_xs.render("Press ESC to go back", True,CLR.DIM)
                screen.blit(_fh_s, (WIDTH // 2 - _fh_s.get_width() // 2, _bk_y + _bk_h + 6))
        # === CURSE SELECTION OVERLAY ===
        if self.curse_selection_active and self.curse_options:
            self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARK)
            _cf_title = TF.TITLE_MD
            _cf_body = TF.BODY_SM
            _cf_hint = TF.BODY_XS
            _cf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _t_s = _cf_title.render("CHOOSE A CURSE", True,(255, 100, 100))
            screen.blit(_t_s, (WIDTH // 2 - _t_s.get_width() // 2, HEIGHT // 2 - 160))
            _sub = _cf_hint.render("Risk vs Reward - or press [3] / ESC to skip", True,CLR.DIM)
            screen.blit(_sub, (WIDTH // 2 - _sub.get_width() // 2, HEIGHT // 2 - 130))
            _card_w, _card_h = 380, 220
            _total_w = len(self.curse_options) * _card_w + (len(self.curse_options) - 1) * 40
            _start_x = WIDTH // 2 - _total_w // 2
            _cy = HEIGHT // 2 - _card_h // 2
            _c_desc_pad = 14
            _c_desc_max_w = _card_w - _c_desc_pad * 2
            for i, ck in enumerate(self.curse_options):
                _cd = WAVE_CURSES[ck]
                _cx = _start_x + i * (_card_w + 40)
                pygame.draw.rect(screen, (30, 10, 10), (_cx, _cy, _card_w, _card_h), 0, 8)
                pygame.draw.rect(screen, (255, 80, 80), (_cx, _cy, _card_w, 3), 0)
                pygame.draw.rect(screen, (180, 60, 60), (_cx, _cy, _card_w, _card_h), 2, 8)
                # Clip to card bounds
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_cx + 2, _cy + 2, _card_w - 4, _card_h - 4))
                _nm = _cf_body.render(_cd["name"], True,(255, 150, 150))
                screen.blit(_nm, (_cx + _card_w // 2 - _nm.get_width() // 2, _cy + 16))
                # Description — word-wrapped
                _c_desc_lines = _wrap(_cf_desc_font, _cd["desc"], _c_desc_max_w)
                _c_dy = _cy + 52
                for _cdl in _c_desc_lines:
                    _cds = _cf_desc_font.render(_cdl, True,CLR.TEXT)
                    screen.blit(_cds, (_cx + _card_w // 2 - _cds.get_width() // 2, _c_dy))
                    _c_dy += _cf_desc_font.get_height() + 2
                # Divider
                _c_dy += 4
                pygame.draw.line(screen, (100, 50, 50), (_cx + _c_desc_pad, _c_dy), (_cx + _card_w - _c_desc_pad, _c_dy), 1)
                _c_dy += 8
                # Reward
                _rw = _cf_hint.render(f"Reward: {_cd['reward']}", True,(100, 255, 150))
                screen.blit(_rw, (_cx + _card_w // 2 - _rw.get_width() // 2, _c_dy))
                # Key hint
                _key = _cf_hint.render(f"[{i + 1}]", True,(255, 200, 100))
                screen.blit(_key, (_cx + _card_w // 2 - _key.get_width() // 2, _cy + _card_h - 30))
                screen.set_clip(_prev_clip)
            _skip_x, _skip_y = WIDTH // 2 - 60, _cy + _card_h + 16
            pygame.draw.rect(screen, (30, 30, 40), (_skip_x, _skip_y, 120, 40), 0, 6)
            pygame.draw.rect(screen, CLR.DIM, (_skip_x, _skip_y, 120, 40), 1, 6)
            _sk = _cf_hint.render("SKIP [3]", True,CLR.DIM)
            screen.blit(_sk, (_skip_x + 60 - _sk.get_width() // 2, _skip_y + 10))
        # === PIRATE LOOT POPUP ===
        if self._pirate_loot_active and self._pirate_loot_items:
            self._draw_overlay_bg(screen, 190)
            _pl_title = TF.TITLE_MD
            _pl_body = TF.BODY_SM
            _pl_hint = TF.BODY_XS
            _pl_icon_font = TF.TITLE_SM
            # Title
            _plt = _pl_title.render("PIRATE DEFEATED!", True,PIRATE_MARAUDER["color"])
            screen.blit(_plt, (WIDTH // 2 - _plt.get_width() // 2, HEIGHT // 3 - 70))
            # Pirate name
            _pln = _pl_body.render(getattr(self, '_pirate_loot_name', ''), True,PIRATE_MARAUDER.get("color_accent", (255, 120, 80)))
            screen.blit(_pln, (WIDTH // 2 - _pln.get_width() // 2, HEIGHT // 3 - 35))
            # Divider
            pygame.draw.line(screen, CLR.DIM2, (WIDTH // 2 - 150, HEIGHT // 3 - 8), (WIDTH // 2 + 150, HEIGHT // 3 - 8), 1)
            # Loot label
            _pll = _pl_body.render("LOOT ACQUIRED", True,(255, 215, 0))
            screen.blit(_pll, (WIDTH // 2 - _pll.get_width() // 2, HEIGHT // 3 + 5))
            # Loot items — centered vertical list
            _pl_item_h = 44
            _pl_items_y = HEIGHT // 3 + 40
            for _pli, _plitem in enumerate(self._pirate_loot_items):
                _pl_iy = _pl_items_y + _pli * _pl_item_h
                _pl_col = _plitem["color"]
                # Item row background
                _pl_rw = 340
                _pl_rx = WIDTH // 2 - _pl_rw // 2
                pygame.draw.rect(screen, (_pl_col[0] // 8, _pl_col[1] // 8, _pl_col[2] // 8, 160), (_pl_rx, _pl_iy, _pl_rw, _pl_item_h - 4), 0, 6)
                pygame.draw.rect(screen, (_pl_col[0] // 2, _pl_col[1] // 2, _pl_col[2] // 2), (_pl_rx, _pl_iy, _pl_rw, _pl_item_h - 4), 1, 6)
                # Icon circle
                _pl_icx = _pl_rx + 24
                _pl_icy = _pl_iy + (_pl_item_h - 4) // 2
                pygame.draw.circle(screen, _pl_col, (_pl_icx, _pl_icy), 14, 2)
                _pl_is = _pl_icon_font.render(_plitem["icon"], True,_pl_col)
                screen.blit(_pl_is, (_pl_icx - _pl_is.get_width() // 2, _pl_icy - _pl_is.get_height() // 2))
                # Label text
                _pl_ls = _pl_body.render(_plitem["label"], True,_pl_col)
                screen.blit(_pl_ls, (_pl_icx + 24, _pl_iy + (_pl_item_h - 4) // 2 - _pl_ls.get_height() // 2))
            # Milestone check
            _pl_total = self.app.save_data.get("run_history", {}).get("pirate_kills", 0) + self._run_pirate_kills
            if _pl_total in PIRATE_KILL_MILESTONES:
                _pl_ms = _pl_body.render(f"PIRATE HUNTER: {_pl_total} DEFEATED", True,(100, 255, 200))
                screen.blit(_pl_ms, (WIDTH // 2 - _pl_ms.get_width() // 2, _pl_items_y + len(self._pirate_loot_items) * _pl_item_h + 10))
            # Dismiss hint
            _pl_dismiss = _pl_hint.render("Press any key to continue", True,CLR.DIM)
            screen.blit(_pl_dismiss, (WIDTH // 2 - _pl_dismiss.get_width() // 2, _pl_items_y + len(self._pirate_loot_items) * _pl_item_h + 40))
        # === PIRATE NEGOTIATION OVERLAY ===
        if self._pirate_negotiate_active and self._pirate_negotiate_options:
            self._draw_overlay_bg(screen, 190)
            _pn_title = TF.TITLE_MD
            _pn_body = TF.BODY_SM
            _pn_hint = TF.BODY_XS
            _pn_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _pn_t = _pn_title.render("PIRATE ENCOUNTER", True,(255, 120, 80))
            screen.blit(_pn_t, (WIDTH // 2 - _pn_t.get_width() // 2, HEIGHT // 2 - 190))
            _pn_sub = _pn_hint.render("A pirate marauder demands tribute. Choose your response.", True,CLR.DIM)
            screen.blit(_pn_sub, (WIDTH // 2 - _pn_sub.get_width() // 2, HEIGHT // 2 - 158))
            _pn_card_w, _pn_card_h = 350, 200
            _pn_gap = 16
            _pn_total = 3 * _pn_card_w + 2 * _pn_gap
            _pn_sx = WIDTH // 2 - _pn_total // 2
            _pn_cy = HEIGHT // 2 - _pn_card_h // 2 + 20
            _pn_desc_pad = 14
            _pn_desc_max_w = _pn_card_w - _pn_desc_pad * 2
            for _pn_i, _pn_opt in enumerate(self._pirate_negotiate_options):
                _pn_cx = _pn_sx + _pn_i * (_pn_card_w + _pn_gap)
                _pn_col = _pn_opt["color"]
                _pn_rect = pygame.Rect(_pn_cx, _pn_cy, _pn_card_w, _pn_card_h)
                pygame.draw.rect(screen, (15, 10, 20), _pn_rect, 0, 8)
                pygame.draw.rect(screen, _pn_col, (_pn_cx, _pn_cy, _pn_card_w, 3), 0)
                pygame.draw.rect(screen, _pn_col, _pn_rect, 2, 8)
                # Clip to card bounds
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_pn_cx + 2, _pn_cy + 2, _pn_card_w - 4, _pn_card_h - 4))
                # Label
                _pn_lbl = _pn_body.render(_pn_opt["label"], True,_pn_col)
                screen.blit(_pn_lbl, (_pn_cx + _pn_card_w // 2 - _pn_lbl.get_width() // 2, _pn_cy + 12))
                # Divider
                pygame.draw.line(screen, CLR.mix(_pn_col, 0.3), (_pn_cx + _pn_desc_pad, _pn_cy + 40), (_pn_cx + _pn_card_w - _pn_desc_pad, _pn_cy + 40), 1)
                # Description — word-wrapped
                _pn_desc_lines = _wrap(_pn_desc_font, _pn_opt["desc"], _pn_desc_max_w)
                _pn_dy = _pn_cy + 48
                for _pndl in _pn_desc_lines:
                    _pnds = _pn_desc_font.render(_pndl, True,CLR.TEXT)
                    screen.blit(_pnds, (_pn_cx + _pn_card_w // 2 - _pnds.get_width() // 2, _pn_dy))
                    _pn_dy += _pn_desc_font.get_height() + 2
                # Detail — word-wrapped
                _pn_dy += 4
                _pn_det_lines = _wrap(_pn_desc_font, _pn_opt["detail"], _pn_desc_max_w)
                for _pndtl in _pn_det_lines:
                    _pndts = _pn_desc_font.render(_pndtl, True,CLR.DIM)
                    screen.blit(_pndts, (_pn_cx + _pn_card_w // 2 - _pndts.get_width() // 2, _pn_dy))
                    _pn_dy += _pn_desc_font.get_height() + 2
                # Key hint
                _pn_key = _pn_hint.render(f"[{_pn_i + 1}]", True,(255, 200, 100))
                screen.blit(_pn_key, (_pn_cx + _pn_card_w // 2 - _pn_key.get_width() // 2, _pn_cy + _pn_card_h - 28))
                screen.set_clip(_prev_clip)
        # === PERK SELECTION OVERLAY ===
        if self.perk_selection_active and self.perk_options:
            self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARK)
            _pf_title = TF.TITLE_MD
            _pf_body = TF.BODY_SM
            _pf_hint = TF.BODY_XS
            _pf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _t_s = _pf_title.render("CHOOSE A PERK", True,(100, 255, 200))
            screen.blit(_t_s, (WIDTH // 2 - _t_s.get_width() // 2, HEIGHT // 2 - 160))
            _sub = _pf_hint.render("Select exactly ONE perk below. Press [1] [2] [3] or click a card. [ESC] to skip.", True,CLR.DIM)
            screen.blit(_sub, (WIDTH // 2 - _sub.get_width() // 2, HEIGHT // 2 - 125))
            _n_cards = len(self.perk_options)
            _card_gap = 20
            _card_w = min(280, (WIDTH - 80 - (_n_cards - 1) * _card_gap) // _n_cards)
            _card_h = 200
            _total_w = _n_cards * _card_w + (_n_cards - 1) * _card_gap
            _start_x = WIDTH // 2 - _total_w // 2
            _cy = HEIGHT // 2 - _card_h // 2
            _desc_pad = 12
            _desc_max_w = _card_w - _desc_pad * 2
            for i, pk in enumerate(self.perk_options):
                _pd = RUN_PERKS[pk]
                _cx = _start_x + i * (_card_w + _card_gap)
                # Card background
                pygame.draw.rect(screen, (10, 25, 20), (_cx, _cy, _card_w, _card_h), 0, 8)
                pygame.draw.rect(screen, (80, 255, 180), (_cx, _cy, _card_w, 3), 0)
                pygame.draw.rect(screen, (60, 180, 120), (_cx, _cy, _card_w, _card_h), 2, 8)
                # Clip to card bounds to prevent overflow
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_cx + 2, _cy + 2, _card_w - 4, _card_h - 4))
                # Icon letter
                _icon = _pf_title.render(_pd["icon"], True,(100, 255, 200))
                screen.blit(_icon, (_cx + _card_w // 2 - _icon.get_width() // 2, _cy + 12))
                # Name — use smaller font if it doesn't fit
                _nm_font = _pf_body if _pf_body.size(_pd["name"])[0] <= _desc_max_w else _pf_hint
                _nm = _nm_font.render(_pd["name"], True,CLR.TEXT)
                screen.blit(_nm, (_cx + _card_w // 2 - _nm.get_width() // 2, _cy + 58))
                # Description — word-wrapped
                _desc_lines = _wrap(_pf_desc_font, _pd["desc"], _desc_max_w)
                _dy = _cy + 90
                for _dl in _desc_lines[:3]:
                    _ds = _pf_desc_font.render(_dl, True,CLR.DIM)
                    screen.blit(_ds, (_cx + _card_w // 2 - _ds.get_width() // 2, _dy))
                    _dy += _pf_desc_font.get_height() + 2
                # Key hint
                _key = _pf_hint.render(f"[{i + 1}]", True,(255, 200, 100))
                screen.blit(_key, (_cx + _card_w // 2 - _key.get_width() // 2, _cy + _card_h - 30))
                screen.set_clip(_prev_clip)
            # Skip button
            _skip_x, _skip_y = WIDTH // 2 - 60, _cy + _card_h + 16
            _skip_r = pygame.Rect(_skip_x, _skip_y, 120, 36)
            pygame.draw.rect(screen, (20, 20, 20), _skip_r, 0, 6)
            pygame.draw.rect(screen, CLR.DIM, _skip_r, 1, 6)
            _sk_t = _pf_hint.render("[ESC] Skip", True,CLR.DIM)
            screen.blit(_sk_t, (_skip_r.centerx - _sk_t.get_width() // 2, _skip_r.centery - _sk_t.get_height() // 2))
        # === DIMENSIONAL RIFT OVERLAY ===
        if self._rift_active:
            self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARKER)
            # Pulsing title
            _rift_pulse = 0.7 + 0.3 * math.sin(pygame.time.get_ticks() * 0.004)
            _rift_title_col = (int(150 * _rift_pulse), int(100 * _rift_pulse), int(255 * _rift_pulse))
            _drt = self._f_rift_title.render("DIMENSIONAL RIFT DETECTED", True,_rift_title_col)
            screen.blit(_drt, (WIDTH // 2 - _drt.get_width() // 2, int(HEIGHT * 0.12)))
            _drt_sub = self._f_rift_desc.render("Choose a dimension to enter, or stay in normal space", True,CLR.DIM)
            screen.blit(_drt_sub, (WIDTH // 2 - _drt_sub.get_width() // 2, int(HEIGHT * 0.12) + 38))
            # Rift cards
            _n_rifts = len(self._rift_options)
            _dr_cw = int(WIDTH * 0.22)
            _dr_ch = int(HEIGHT * 0.42)
            _dr_gap = int(WIDTH * 0.02)
            _dr_total = _n_rifts * _dr_cw + (_n_rifts - 1) * _dr_gap
            _dr_sx = WIDTH // 2 - _dr_total // 2
            _dr_cy = int(HEIGHT * 0.24)
            self._rift_card_rects = []
            for _dri, _drk in enumerate(self._rift_options):
                _drd = DIMENSIONAL_RIFTS[_drk]
                _drx = _dr_sx + _dri * (_dr_cw + _dr_gap)
                _drc = _drd["color"]
                _dr_sel = _dri == self._rift_cursor
                _dr_rect = pygame.Rect(_drx, _dr_cy, _dr_cw, _dr_ch)
                self._rift_card_rects.append(_dr_rect)
                # Background with glow if selected
                _dr_bg = (_drc[0] // 5, _drc[1] // 5, _drc[2] // 5) if _dr_sel else (_drc[0] // 10, _drc[1] // 10, _drc[2] // 10)
                pygame.draw.rect(screen, _dr_bg, _dr_rect, 0, 8)
                # Top accent bar
                pygame.draw.rect(screen, _drc, (_drx, _dr_cy, _dr_cw, 3), 0)
                # Border
                _dr_bw = 2 if _dr_sel else 1
                pygame.draw.rect(screen, _drc, _dr_rect, _dr_bw, 8)
                # Clip content
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_drx + 3, _dr_cy + 3, _dr_cw - 6, _dr_ch - 6))
                # Icon
                _dr_icon = self._f_rift_title.render(_drd.get("icon", "?"), True,_drc)
                screen.blit(_dr_icon, (_drx + _dr_cw // 2 - _dr_icon.get_width() // 2, _dr_cy + 10))
                # Name
                _dr_name = self._f_rift_body.render(_drd["name"], True,_drc)
                screen.blit(_dr_name, (_drx + _dr_cw // 2 - _dr_name.get_width() // 2, _dr_cy + 48))
                # Risk badge
                _risk_col = RIFT_RISK_COLORS.get(_drd["risk"], (200, 200, 200))
                _dr_risk = self._f_rift_hint.render(f"RISK: {_drd['risk']}", True,_risk_col)
                screen.blit(_dr_risk, (_drx + _dr_cw // 2 - _dr_risk.get_width() // 2, _dr_cy + 72))
                # Reward multiplier
                _dr_reward = self._f_rift_desc.render(f"{_drd['reward_mult']}x REWARDS", True,(255, 215, 0))
                screen.blit(_dr_reward, (_drx + _dr_cw // 2 - _dr_reward.get_width() // 2, _dr_cy + 90))
                # Description word-wrap
                _dr_desc_words = _drd["desc"].split()
                _dr_lines = []
                _dr_cl = ""
                for _drw in _dr_desc_words:
                    _dr_test = _dr_cl + " " + _drw if _dr_cl else _drw
                    if self._f_rift_hint.size(_dr_test)[0] <= _dr_cw - 20:
                        _dr_cl = _dr_test
                    else:
                        if _dr_cl: _dr_lines.append(_dr_cl)
                        _dr_cl = _drw
                if _dr_cl: _dr_lines.append(_dr_cl)
                _dr_dy = _dr_cy + 115
                for _drl_i, _drl in enumerate(_dr_lines[:4]):
                    _drls = self._f_rift_hint.render(_drl, True,CLR.DIM)
                    screen.blit(_drls, (_drx + _dr_cw // 2 - _drls.get_width() // 2, _dr_dy))
                    _dr_dy += self._f_rift_hint.get_height() + 2
                # Key hint at bottom
                _dr_key = self._f_rift_body.render(f"[{_dri + 1}]", True,_drc if _dr_sel else CLR.DIM)
                screen.blit(_dr_key, (_drx + _dr_cw // 2 - _dr_key.get_width() // 2, _dr_cy + _dr_ch - 30))
                screen.set_clip(_prev_clip)
            # Stay option
            _stay_y = _dr_cy + _dr_ch + 16
            _stay_r = pygame.Rect(WIDTH // 2 - 100, _stay_y, 200, 36)
            pygame.draw.rect(screen, (20, 30, 20), _stay_r, 0, 6)
            pygame.draw.rect(screen, (100, 255, 150), _stay_r, 1, 6)
            _stay_t = self._f_rift_body.render("[4] STAY - Normal Explore", True,(100, 255, 150))
            screen.blit(_stay_t, (_stay_r.centerx - _stay_t.get_width() // 2, _stay_r.centery - _stay_t.get_height() // 2))
        # === SHADOW REALM VISIBILITY EFFECT ===
        if self._rift_selection == "shadow_realm" and self.wave_phase == "combat":
            _vis_r = self._rift_effects.get("visibility_radius", 300)
            if self._rift_visibility_surf is None:
                self._rift_visibility_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            self._rift_visibility_surf.fill((0, 0, 0, 220))
            # Clear a circle around the player
            pygame.draw.circle(self._rift_visibility_surf, (0, 0, 0, 0), (int(self.player_pos.x), int(self.player_pos.y)), _vis_r)
            # Soft edge gradient (3 rings)
            for _sr_i in range(3):
                _sr_a = 60 + _sr_i * 50
                _sr_rad = _vis_r + 20 + _sr_i * 30
                pygame.draw.circle(self._rift_visibility_surf, (0, 0, 0, _sr_a), (int(self.player_pos.x), int(self.player_pos.y)), _sr_rad, 30)
            screen.blit(self._rift_visibility_surf, (0, 0))
        # === GAMBIT SELECTION OVERLAY ===
        if self.gambit_selection_active:
            self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARK)
            _gf_title = TF.TITLE_MD
            _gf_body = TF.BODY_SM
            _gf_hint = TF.BODY_XS
            _gf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _gf_t = _gf_title.render("THE GAMBIT", True,CLR_GAMBIT_GOLD)
            screen.blit(_gf_t, (WIDTH // 2 - _gf_t.get_width() // 2, HEIGHT // 2 - 160))
            _gf_sub_txt = f"Current multiplier: {self.gambit_mult:.1f}x"
            _gf_sub = _gf_hint.render(_gf_sub_txt, True,CLR.DIM)
            screen.blit(_gf_sub, (WIDTH // 2 - _gf_sub.get_width() // 2, HEIGHT // 2 - 128))
            _g_descs = {
                "RAISE": f"+{GAMBIT_RAISE_AMOUNT}x multiplier",
                "BANK": f"Lock {self.gambit_mult:.1f}x end-of-run bonus",
                "ALL IN": f"Double to {self.gambit_mult * GAMBIT_ALL_IN_MULT:.1f}x, die = lose ALL",
            }
            _g_cols = {"RAISE": CLR_GAMBIT_GOLD, "BANK": CLR_GAMBIT_BANK, "ALL IN": CLR_GAMBIT_ALLIN}
            _g_card_w, _g_card_h = int(WIDTH * 0.156), int(HEIGHT * 0.130)
            _g_gap = TL.GAP
            _g_total = 3 * _g_card_w + 2 * _g_gap
            _g_sx = WIDTH // 2 - _g_total // 2
            _g_cy = HEIGHT // 2 - _g_card_h // 2 + TL.GAP
            _g_desc_pad = TL.MICRO * 2
            _g_desc_max_w = _g_card_w - _g_desc_pad * 2
            _g_key_zone = 30  # reserved height at bottom for key hint
            _g_desc_avail = _g_card_h - 52 - _g_key_zone  # vertical space for description
            self._gambit_card_rects = []
            for _gi, _gopt in enumerate(self.gambit_options):
                _g_cx = _g_sx + _gi * (_g_card_w + _g_gap)
                _g_sel = _gi == self._gambit_cursor
                _g_col = _g_cols[_gopt]
                _g_bg = CLR_GT_CARD_BG if _g_sel else CLR_GT_CARD_DIM
                _g_rect = pygame.Rect(_g_cx, _g_cy, _g_card_w, _g_card_h)
                self._gambit_card_rects.append(_g_rect)
                pygame.draw.rect(screen, _g_bg, _g_rect, 0, 8)
                pygame.draw.rect(screen, _g_col, (_g_cx, _g_cy, _g_card_w, 3), 0)
                _g_bw = 2 if _g_sel else 1
                pygame.draw.rect(screen, _g_col, _g_rect, _g_bw, 8)
                # Clip to card bounds (safety guard)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_g_cx + 2, _g_cy + 2, _g_card_w - 4, _g_card_h - 4))
                _g_lbl = _gf_body.render(_gopt, True,_g_col)
                screen.blit(_g_lbl, (_g_cx + _g_card_w // 2 - _g_lbl.get_width() // 2, _g_cy + 16))
                # Word-wrap description within card — fit all lines
                _g_desc_txt = _g_descs[_gopt]
                _g_desc_lines = _wrap(_gf_desc_font, _g_desc_txt, _g_desc_max_w)
                _g_line_h = _gf_desc_font.get_height() + 2
                if len(_g_desc_lines) * _g_line_h > _g_desc_avail:
                    _g_desc_lines = _wrap(TF.BODY_MICRO, _g_desc_txt, _g_desc_max_w)
                    _g_use_font = TF.BODY_MICRO
                    _g_line_h = TF.BODY_MICRO.get_height() + 2
                else:
                    _g_use_font = _gf_desc_font
                _g_dy = _g_cy + 52
                for _gdl in _g_desc_lines:
                    _gds = _g_use_font.render(_gdl, True,CLR.TEXT)
                    screen.blit(_gds, (_g_cx + _g_card_w // 2 - _gds.get_width() // 2, _g_dy))
                    _g_dy += _g_line_h
                _g_key = _gf_hint.render(f"[{_gi + 1}]", True,CLR_KEY_HINT)
                screen.blit(_g_key, (_g_cx + _g_card_w // 2 - _g_key.get_width() // 2, _g_cy + _g_card_h - 30))
                screen.set_clip(_prev_clip)
        # === WAGER SELECTION OVERLAY ===
        if self.wager_selection_active:
            self._draw_overlay_bg(screen, 190)
            _wf_title = TF.TITLE_MD
            _wf_body = TF.BODY_SM
            _wf_hint = TF.BODY_XS
            _wf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _wf_t = _wf_title.render("BOSS WAGER", True,CLR_WAGER_TITLE)
            screen.blit(_wf_t, (WIDTH // 2 - _wf_t.get_width() // 2, HEIGHT // 2 - 220))
            _wf_flavor = _wf_hint.render("The arena rumbles. Place your bet before the boss arrives...", True,CLR.mix(CLR_WAGER_TITLE, 0.5))
            screen.blit(_wf_flavor, (WIDTH // 2 - _wf_flavor.get_width() // 2, HEIGHT // 2 - 188))
            _wf_cred = _wf_hint.render(f"Your credits: {self.app.save_data.get('credits', 0)}  |  [ESC] skip wager", True,CLR.DIM)
            screen.blit(_wf_cred, (WIDTH // 2 - _wf_cred.get_width() // 2, HEIGHT // 2 - 165))
            _w_card_w, _w_card_h = int(WIDTH * 0.146), int(HEIGHT * 0.241)
            _w_n = len(self._wager_keys)
            _w_gap = TL.GAP
            _w_total = _w_n * _w_card_w + (_w_n - 1) * _w_gap
            _w_sx = WIDTH // 2 - _w_total // 2
            _w_cy = HEIGHT // 2 - _w_card_h // 2 + TL.MICRO
            _w_desc_pad = TL.GAP
            _w_desc_max_w = _w_card_w - _w_desc_pad * 2
            _w_key_zone = 30   # reserved at bottom for key hint
            _w_rew_zone = 24   # reserved for reward line
            self._wager_card_rects = []
            for _wi, _wk in enumerate(self._wager_keys):
                _wd = BOSS_WAGERS[_wk]
                _w_cx = _w_sx + _wi * (_w_card_w + _w_gap)
                _w_sel = _wi == self._wager_cursor
                _w_col = _wd["color"]
                _w_bg = CLR_GT_CARD_BG if _w_sel else CLR_GT_CARD_DIM
                _w_rect = pygame.Rect(_w_cx, _w_cy, _w_card_w, _w_card_h)
                self._wager_card_rects.append(_w_rect)
                pygame.draw.rect(screen, _w_bg, _w_rect, 0, 8)
                pygame.draw.rect(screen, _w_col, (_w_cx, _w_cy, _w_card_w, 3), 0)
                _w_bw = 2 if _w_sel else 1
                pygame.draw.rect(screen, _w_col, _w_rect, _w_bw, 8)
                # Clip to card bounds (safety guard)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_w_cx + 2, _w_cy + 2, _w_card_w - 4, _w_card_h - 4))
                # Label
                _w_lbl = _wf_body.render(_wd["label"], True,_w_col)
                screen.blit(_w_lbl, (_w_cx + _w_card_w // 2 - _w_lbl.get_width() // 2, _w_cy + 12))
                # Cost badge
                _w_cost_txt = f"{_wd['cost']} CR" if _wd["cost"] > 0 else "FREE"
                _w_can_afford = _wd["cost"] == 0 or self.app.save_data.get("credits", 0) >= _wd["cost"]
                _w_cost_col = CLR_SUCCESS if _w_can_afford else CLR_ERROR
                _w_cost = _wf_hint.render(_w_cost_txt, True,_w_cost_col)
                screen.blit(_w_cost, (_w_cx + _w_card_w // 2 - _w_cost.get_width() // 2, _w_cy + 40))
                # Divider
                pygame.draw.line(screen, CLR.mix(_w_col, 0.3), (_w_cx + _w_desc_pad, _w_cy + 62), (_w_cx + _w_card_w - _w_desc_pad, _w_cy + 62), 1)
                # Description — word-wrapped, fit all lines
                _w_bottom_zone = _w_key_zone + _w_rew_zone  # reserved at bottom
                _w_desc_avail = _w_card_h - 70 - _w_bottom_zone
                _w_desc_lines = _wrap(_wf_desc_font, _wd.get("desc", ""), _w_desc_max_w)
                _w_line_h = _wf_desc_font.get_height() + 2
                _w_use_desc_font = _wf_desc_font
                if len(_w_desc_lines) * _w_line_h > _w_desc_avail:
                    _w_desc_lines = _wrap(TF.BODY_MICRO, _wd.get("desc", ""), _w_desc_max_w)
                    _w_use_desc_font = TF.BODY_MICRO
                    _w_line_h = TF.BODY_MICRO.get_height() + 2
                _w_dy = _w_cy + 70
                for _wdl in _w_desc_lines:
                    if _w_dy + _w_line_h > _w_cy + _w_card_h - _w_bottom_zone:
                        break  # safety: don't overflow into reward/key zone
                    _wds = _w_use_desc_font.render(_wdl, True,CLR.mix(CLR.TEXT, 0.7))
                    screen.blit(_wds, (_w_cx + _w_card_w // 2 - _wds.get_width() // 2, _w_dy))
                    _w_dy += _w_line_h
                # Divider 2
                _w_dy += 4
                pygame.draw.line(screen, CLR.mix(_w_col, 0.2), (_w_cx + _w_desc_pad, _w_dy), (_w_cx + _w_card_w - _w_desc_pad, _w_dy), 1)
                _w_dy += 6
                # Hint line — render all lines that fit before reward zone
                _w_hint_lines = _wrap(_wf_desc_font, _wd.get("hint", ""), _w_desc_max_w)
                for _whl in _w_hint_lines:
                    if _w_dy + _wf_desc_font.get_height() > _w_cy + _w_card_h - _w_bottom_zone:
                        break
                    _whs = _wf_desc_font.render(_whl, True,_w_col)
                    screen.blit(_whs, (_w_cx + _w_card_w // 2 - _whs.get_width() // 2, _w_dy))
                    _w_dy += _wf_desc_font.get_height() + 1
                # Reward line
                _w_scale = max(1.0, min(1.0 + (self.current_wave - WAGER_WAVE_SCALE_BASE) * WAGER_WAVE_SCALE_RATE, WAGER_WAVE_SCALE_CAP))
                _w_scaled_cr = int(_wd["reward_credits"] * _w_scale)
                _w_rew_txt = f"Win: +{_w_scaled_cr}CR" if _wd["reward_credits"] > 0 else "Standard rewards"
                _w_rew = _wf_hint.render(_w_rew_txt, True,CLR.DIM)
                screen.blit(_w_rew, (_w_cx + _w_card_w // 2 - _w_rew.get_width() // 2, _w_cy + _w_card_h - 52))
                # Key hint at bottom
                _w_key = _wf_hint.render(f"[{_wi + 1}]", True,CLR_KEY_HINT)
                screen.blit(_w_key, (_w_cx + _w_card_w // 2 - _w_key.get_width() // 2, _w_cy + _w_card_h - 28))
                screen.set_clip(_prev_clip)
        # === BLACK MARKET OVERLAY ===
        if self.black_market_active:
            self._draw_overlay_bg(screen, 190)
            _bf_title = TF.TITLE_MD
            _bf_body = TF.BODY_SM
            _bf_hint = TF.BODY_XS
            _bf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _bf_t = _bf_title.render("BLACK MARKET", True,CLR_BM_PURPLE)
            screen.blit(_bf_t, (WIDTH // 2 - _bf_t.get_width() // 2, HEIGHT // 2 - 220))
            _bf_flavor = _bf_hint.render("A hooded figure beckons from the shadows...", True,CLR.mix(CLR_BM_PURPLE, 0.5))
            screen.blit(_bf_flavor, (WIDTH // 2 - _bf_flavor.get_width() // 2, HEIGHT // 2 - 188))
            _bf_cred = _bf_hint.render(f"Your credits: {self.app.save_data.get('credits', 0)}  |  [ESC] walk away", True,CLR.DIM)
            screen.blit(_bf_cred, (WIDTH // 2 - _bf_cred.get_width() // 2, HEIGHT // 2 - 165))
            _bm_card_w, _bm_card_h = int(WIDTH * 0.151), int(HEIGHT * 0.241)
            _bm_n = len(self._bm_crates)
            _bm_gap = TL.GAP
            _bm_total = _bm_n * _bm_card_w + (_bm_n - 1) * _bm_gap
            _bm_sx = WIDTH // 2 - _bm_total // 2
            _bm_cy = HEIGHT // 2 - _bm_card_h // 2 + TL.MICRO
            _bm_desc_pad = TL.GAP
            _bm_desc_max_w = _bm_card_w - _bm_desc_pad * 2
            _bm_key_zone = 30  # reserved at bottom for key hint
            self._bm_card_rects = []
            for _bi, _bk in enumerate(self._bm_crates):
                _bd = BLACK_MARKET["crates"][_bk]
                _bm_cx = _bm_sx + _bi * (_bm_card_w + _bm_gap)
                _bm_sel = _bi == self._bm_cursor
                _bm_col = _bd["color"]
                _bm_bg = (25, 18, 30) if _bm_sel else (12, 10, 18)
                _bm_rect = pygame.Rect(_bm_cx, _bm_cy, _bm_card_w, _bm_card_h)
                self._bm_card_rects.append(_bm_rect)
                pygame.draw.rect(screen, _bm_bg, _bm_rect, 0, 8)
                pygame.draw.rect(screen, _bm_col, (_bm_cx, _bm_cy, _bm_card_w, 3), 0)
                _bm_bw = 2 if _bm_sel else 1
                pygame.draw.rect(screen, _bm_col, _bm_rect, _bm_bw, 8)
                # Clip to card (safety guard)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_bm_cx + 2, _bm_cy + 2, _bm_card_w - 4, _bm_card_h - 4))
                # Name
                _bm_lbl = _bf_body.render(_bd["name"], True,_bm_col)
                screen.blit(_bm_lbl, (_bm_cx + _bm_card_w // 2 - _bm_lbl.get_width() // 2, _bm_cy + 12))
                # Cost badge
                _bm_cost_txt = f"{_bd['cost']} CR"
                _bm_afford = self.app.save_data.get("credits", 0) >= _bd["cost"]
                _bm_cost_col = CLR_SUCCESS if _bm_afford else CLR_ERROR
                _bm_cost = _bf_hint.render(_bm_cost_txt, True,_bm_cost_col)
                screen.blit(_bm_cost, (_bm_cx + _bm_card_w // 2 - _bm_cost.get_width() // 2, _bm_cy + 40))
                # Divider
                pygame.draw.line(screen, CLR.mix(_bm_col, 0.3), (_bm_cx + _bm_desc_pad, _bm_cy + 62), (_bm_cx + _bm_card_w - _bm_desc_pad, _bm_cy + 62), 1)
                # Story description — word-wrapped, fit all lines
                _bm_desc_avail = _bm_card_h - 70 - _bm_key_zone
                _bm_desc_lines = _wrap(_bf_desc_font, _bd.get("desc", ""), _bm_desc_max_w)
                _bm_line_h = _bf_desc_font.get_height() + 2
                _bm_use_font = _bf_desc_font
                if len(_bm_desc_lines) * _bm_line_h > _bm_desc_avail:
                    _bm_desc_lines = _wrap(TF.BODY_MICRO, _bd.get("desc", ""), _bm_desc_max_w)
                    _bm_use_font = TF.BODY_MICRO
                    _bm_line_h = TF.BODY_MICRO.get_height() + 2
                _bm_dy = _bm_cy + 70
                for _bdl in _bm_desc_lines:
                    if _bm_dy + _bm_line_h > _bm_cy + _bm_card_h - _bm_key_zone:
                        break
                    _bds = _bm_use_font.render(_bdl, True,CLR.mix(CLR.TEXT, 0.7))
                    screen.blit(_bds, (_bm_cx + _bm_card_w // 2 - _bds.get_width() // 2, _bm_dy))
                    _bm_dy += _bm_line_h
                # Divider 2
                _bm_dy += 4
                pygame.draw.line(screen, CLR.mix(_bm_col, 0.2), (_bm_cx + _bm_desc_pad, _bm_dy), (_bm_cx + _bm_card_w - _bm_desc_pad, _bm_dy), 1)
                _bm_dy += 6
                # Hint line — render all that fit
                _bm_hint_lines = _wrap(_bf_desc_font, _bd.get("hint", ""), _bm_desc_max_w)
                for _bhl in _bm_hint_lines:
                    if _bm_dy + _bf_desc_font.get_height() > _bm_cy + _bm_card_h - _bm_key_zone:
                        break
                    _bhs = _bf_desc_font.render(_bhl, True,_bm_col)
                    screen.blit(_bhs, (_bm_cx + _bm_card_w // 2 - _bhs.get_width() // 2, _bm_dy))
                    _bm_dy += _bf_desc_font.get_height() + 1
                # Key hint at bottom
                _bm_key = _bf_hint.render(f"[{_bi + 1}]", True,CLR_KEY_HINT)
                screen.blit(_bm_key, (_bm_cx + _bm_card_w // 2 - _bm_key.get_width() // 2, _bm_cy + _bm_card_h - 28))
                screen.set_clip(_prev_clip)
        # === WANDERING TRADER SHOP OVERLAY ===
        if self._trader_shop_active:
            self._draw_overlay_bg(screen, OVERLAY_ALPHA_DARK)
            _wt_tf = TF.TITLE_MD; _wt_bf = TF.BODY_SM; _wt_hf = TF.BODY_XS; _wt_df = TF.BODY_MICRO
            _wt_title_col = WANDERING_TRADER["color"]
            _wt_ts = _wt_tf.render("WANDERING TRADER", True,_wt_title_col)
            screen.blit(_wt_ts, (WIDTH // 2 - _wt_ts.get_width() // 2, HEIGHT // 2 - 220))
            _wt_flavor = _wt_hf.render("A merchant ship offers discounted goods. Choose wisely!", True,CLR.mix(_wt_title_col, 0.5))
            screen.blit(_wt_flavor, (WIDTH // 2 - _wt_flavor.get_width() // 2, HEIGHT // 2 - 188))
            _wt_cred = _wt_hf.render(f"Your credits: {self.app.save_data.get('credits', 0)}  |  [ESC] leave", True,CLR.DIM)
            screen.blit(_wt_cred, (WIDTH // 2 - _wt_cred.get_width() // 2, HEIGHT // 2 - 165))
            _wt_card_w, _wt_card_h = int(WIDTH * 0.16), int(HEIGHT * 0.26)
            _wt_n = len(self._trader_shop_items)
            _wt_gap = TL.GAP
            _wt_total = _wt_n * _wt_card_w + (_wt_n - 1) * _wt_gap
            _wt_sx = WIDTH // 2 - _wt_total // 2
            _wt_cy = HEIGHT // 2 - _wt_card_h // 2 + TL.MICRO
            self._trader_card_rects = []
            for _wi, _witem in enumerate(self._trader_shop_items):
                _wt_cx = _wt_sx + _wi * (_wt_card_w + _wt_gap)
                _wt_sel = _wi == self._trader_shop_cursor
                _wt_col = _witem["color"]
                _wt_bought = _witem["purchased"]
                _wt_afford = self.app.save_data.get("credits", 0) >= _witem["cost"] and not _wt_bought
                _wt_bg = (25, 35, 30) if _wt_sel else (12, 18, 14)
                if _wt_bought: _wt_bg = (15, 25, 15)
                _wt_rect = pygame.Rect(_wt_cx, _wt_cy, _wt_card_w, _wt_card_h)
                self._trader_card_rects.append(_wt_rect)
                pygame.draw.rect(screen, _wt_bg, _wt_rect, 0, 8)
                pygame.draw.rect(screen, _wt_col, (_wt_cx, _wt_cy, _wt_card_w, 3), 0)
                _wt_bw = 2 if _wt_sel else 1
                pygame.draw.rect(screen, _wt_col if not _wt_bought else (60, 120, 60), _wt_rect, _wt_bw, 8)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_wt_cx + 2, _wt_cy + 2, _wt_card_w - 4, _wt_card_h - 4))
                _wt_lbl = _wt_bf.render(_witem["label"], True,_wt_col if not _wt_bought else (60, 180, 60))
                screen.blit(_wt_lbl, (_wt_cx + _wt_card_w // 2 - _wt_lbl.get_width() // 2, _wt_cy + 12))
                _wt_type_lbl = _wt_df.render(_witem["type"].upper(), True,CLR.DIM)
                screen.blit(_wt_type_lbl, (_wt_cx + _wt_card_w // 2 - _wt_type_lbl.get_width() // 2, _wt_cy + 36))
                if _wt_bought:
                    _wt_ct = _wt_hf.render("PURCHASED", True,(60, 180, 60))
                else:
                    _wt_cost_col = CLR.GREEN if _wt_afford else CLR.RED
                    _wt_ct = _wt_hf.render(f"{_witem['cost']} CR", True,_wt_cost_col)
                screen.blit(_wt_ct, (_wt_cx + _wt_card_w // 2 - _wt_ct.get_width() // 2, _wt_cy + 54))
                _wt_desc_text = _witem.get("desc", "")
                _wt_ds = _wt_df.render(_wt_desc_text, True,CLR.DIM)
                screen.blit(_wt_ds, (_wt_cx + _wt_card_w // 2 - _wt_ds.get_width() // 2, _wt_cy + 78))
                _wt_key = _wt_hf.render(f"[{_wi + 1}]", True,CLR_KEY_HINT)
                screen.blit(_wt_key, (_wt_cx + _wt_card_w // 2 - _wt_key.get_width() // 2, _wt_cy + _wt_card_h - 28))
                screen.set_clip(_prev_clip)
        # === FIELD REQUISITION OVERLAY ===
        if self.field_req_active:
            self._draw_overlay_bg(screen, 190)
            _fr_tf = TF.TITLE_MD; _fr_bf = TF.BODY_SM; _fr_hf = TF.BODY_XS; _fr_df = TF.BODY_MICRO
            _fr_title_col = (100, 220, 255)
            _fr_ts = _fr_tf.render("FIELD REQUISITION", True,_fr_title_col)
            screen.blit(_fr_ts, (WIDTH // 2 - _fr_ts.get_width() // 2, HEIGHT // 2 - 220))
            _fr_flavor = _fr_hf.render("A supply drone approaches with temporary combat buffs.", True,CLR.mix(_fr_title_col, 0.5))
            screen.blit(_fr_flavor, (WIDTH // 2 - _fr_flavor.get_width() // 2, HEIGHT // 2 - 188))
            _fr_cred = _fr_hf.render(f"Your credits: {self.app.save_data.get('credits', 0)}  |  [ESC] decline", True,CLR.DIM)
            screen.blit(_fr_cred, (WIDTH // 2 - _fr_cred.get_width() // 2, HEIGHT // 2 - 165))
            _fr_card_w, _fr_card_h = int(WIDTH * 0.135), int(HEIGHT * 0.241)
            _fr_n = len(self._field_req_items)
            _fr_gap = TL.GAP
            _fr_total = _fr_n * _fr_card_w + (_fr_n - 1) * _fr_gap
            _fr_sx = WIDTH // 2 - _fr_total // 2
            _fr_cy = HEIGHT // 2 - _fr_card_h // 2 + TL.MICRO
            self._fr_card_rects = []
            for _fi, _fk in enumerate(self._field_req_items):
                _fd = FIELD_REQUISITION["items"][_fk]
                _fr_cx = _fr_sx + _fi * (_fr_card_w + _fr_gap)
                _fr_sel = _fi == self._field_req_cursor
                _fr_col = _fd["color"]
                _fr_bought = _fk in self._field_req_purchased
                _fr_cost = _fd["base_cost"] + self.current_wave * _fd["wave_cost_scale"]
                _fr_afford = self.app.save_data.get("credits", 0) >= _fr_cost and not _fr_bought
                _fr_bg = (25, 30, 35) if _fr_sel else (12, 14, 18)
                if _fr_bought: _fr_bg = (15, 25, 15)
                _fr_rect = pygame.Rect(_fr_cx, _fr_cy, _fr_card_w, _fr_card_h)
                self._fr_card_rects.append(_fr_rect)
                pygame.draw.rect(screen, _fr_bg, _fr_rect, 0, 8)
                pygame.draw.rect(screen, _fr_col, (_fr_cx, _fr_cy, _fr_card_w, 3), 0)
                _fr_bw = 2 if _fr_sel else 1
                pygame.draw.rect(screen, _fr_col if not _fr_bought else (60, 120, 60), _fr_rect, _fr_bw, 8)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_fr_cx + 2, _fr_cy + 2, _fr_card_w - 4, _fr_card_h - 4))
                # Label
                _fr_lbl = _fr_bf.render(_fd["label"], True,_fr_col if not _fr_bought else (60, 180, 60))
                screen.blit(_fr_lbl, (_fr_cx + _fr_card_w // 2 - _fr_lbl.get_width() // 2, _fr_cy + 12))
                # Cost badge
                if _fr_bought:
                    _fr_ct = _fr_hf.render("PURCHASED", True,(60, 180, 60))
                else:
                    _fr_cost_col = CLR.GREEN if _fr_afford else CLR.RED
                    _fr_ct = _fr_hf.render(f"{_fr_cost} CR", True,_fr_cost_col)
                screen.blit(_fr_ct, (_fr_cx + _fr_card_w // 2 - _fr_ct.get_width() // 2, _fr_cy + 36))
                # Description
                _fr_desc_lines = self.app.ui.wrap_text(_fr_df, _fd["desc"], _fr_card_w - 16)
                _fr_dy = _fr_cy + 58
                for _fhl in _fr_desc_lines:
                    if _fr_dy + _fr_df.get_height() > _fr_cy + _fr_card_h - 30:
                        break
                    _fhs = _fr_df.render(_fhl, True,CLR.DIM)
                    screen.blit(_fhs, (_fr_cx + _fr_card_w // 2 - _fhs.get_width() // 2, _fr_dy))
                    _fr_dy += _fr_df.get_height() + 1
                # Key hint
                _fr_key = _fr_hf.render(f"[{_fi + 1}]", True,CLR_KEY_HINT)
                screen.blit(_fr_key, (_fr_cx + _fr_card_w // 2 - _fr_key.get_width() // 2, _fr_cy + _fr_card_h - 28))
                screen.set_clip(_prev_clip)
        # === MERCENARY ENCOUNTER OVERLAY ===
        if self.merc_encounter_active:
            self._draw_overlay_bg(screen, 190)
            _mf_title = TF.TITLE_MD
            _mf_body = TF.BODY_SM
            _mf_hint = TF.BODY_XS
            _mf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _mf_t = _mf_title.render("MERCENARY ENCOUNTER", True,MERC_ENCOUNTER["color"])
            screen.blit(_mf_t, (WIDTH // 2 - _mf_t.get_width() // 2, HEIGHT // 2 - 220))
            _merc_rep = self.app.save_data.get("merc_reputation", 0)
            if _merc_rep >= 5:
                _trust_lbl = "Trusted Ally"
                _trust_col = CLR_MERC_ALLY
            elif _merc_rep >= 1:
                _trust_lbl = "Cautious"
                _trust_col = (200, 200, 100)
            elif _merc_rep == 0:
                _trust_lbl = "Unknown"
                _trust_col = CLR.DIM
            elif _merc_rep >= -3:
                _trust_lbl = "Suspicious"
                _trust_col = CLR_WARNING
            else:
                _trust_lbl = "Hostile"
                _trust_col = CLR_MERC_HOSTILE
            _mf_flavor = _mf_hint.render(f"A scarred mercenary ship drops out of warp nearby...", True,CLR.mix(MERC_ENCOUNTER["color"], 0.5))
            screen.blit(_mf_flavor, (WIDTH // 2 - _mf_flavor.get_width() // 2, HEIGHT // 2 - 188))
            _mf_sub = _mf_hint.render(f"Merc trust: {_merc_rep} ({_trust_lbl})", True,_trust_col)
            screen.blit(_mf_sub, (WIDTH // 2 - _mf_sub.get_width() // 2, HEIGHT // 2 - 165))
            _m_descs = {
                "ALLY": "Extend a ceasefire signal. If the merc cooperates, they fight beside you next wave and you both earn bonus loot. But if they betray you, they steal 20% of your pickups.",
                "AMBUSH": "Power weapons and open fire. Seize their cargo for instant credits and materials. Your merc reputation takes a heavy hit, and future encounters may turn violent.",
                "IGNORE": "Cut engines and drift past. No risk, no reward. The merc vanishes into the void. Sometimes discretion is the better part of valor.",
            }
            _m_hints = {
                "ALLY": "Trust builds slowly. High reputation means reliable allies.",
                "AMBUSH": "Quick profit, lasting consequences.",
                "IGNORE": "Safe. Nothing gained, nothing lost.",
            }
            _m_cols = {"ALLY": CLR_MERC_ALLY, "AMBUSH": CLR_PIRATE, "IGNORE": CLR_MERC_NEUTRAL}
            _m_card_w, _m_card_h = int(WIDTH * 0.177), int(HEIGHT * 0.222)
            _m_gap = TL.GAP
            _m_total = 3 * _m_card_w + 2 * _m_gap
            _m_sx = WIDTH // 2 - _m_total // 2
            _m_cy = HEIGHT // 2 - _m_card_h // 2 + TL.MICRO
            _m_desc_pad = TL.GAP
            _m_desc_max_w = _m_card_w - _m_desc_pad * 2
            _m_key_zone = 30  # reserved at bottom for key hint
            self._merc_card_rects = []
            for _mi, _mopt in enumerate(self.merc_encounter_options):
                _m_cx = _m_sx + _mi * (_m_card_w + _m_gap)
                _m_sel = _mi == self._merc_cursor
                _m_col = _m_cols[_mopt]
                _m_bg = (20, 25, 20) if _m_sel else (10, 12, 10)
                _m_rect = pygame.Rect(_m_cx, _m_cy, _m_card_w, _m_card_h)
                self._merc_card_rects.append(_m_rect)
                pygame.draw.rect(screen, _m_bg, _m_rect, 0, 8)
                pygame.draw.rect(screen, _m_col, (_m_cx, _m_cy, _m_card_w, 3), 0)
                _m_bw = 2 if _m_sel else 1
                pygame.draw.rect(screen, _m_col, _m_rect, _m_bw, 8)
                # Clip to card bounds (safety guard)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_m_cx + 2, _m_cy + 2, _m_card_w - 4, _m_card_h - 4))
                # Label
                _m_lbl = _mf_body.render(_mopt, True,_m_col)
                screen.blit(_m_lbl, (_m_cx + _m_card_w // 2 - _m_lbl.get_width() // 2, _m_cy + 12))
                # Divider
                pygame.draw.line(screen, CLR.mix(_m_col, 0.3), (_m_cx + _m_desc_pad, _m_cy + 40), (_m_cx + _m_card_w - _m_desc_pad, _m_cy + 40), 1)
                # Description — word-wrapped, fit all lines
                _m_desc_avail = _m_card_h - 48 - _m_key_zone
                _m_desc_lines = _wrap(_mf_desc_font, _m_descs[_mopt], _m_desc_max_w)
                _m_line_h = _mf_desc_font.get_height() + 2
                _m_use_font = _mf_desc_font
                if len(_m_desc_lines) * _m_line_h > _m_desc_avail:
                    _m_desc_lines = _wrap(TF.BODY_MICRO, _m_descs[_mopt], _m_desc_max_w)
                    _m_use_font = TF.BODY_MICRO
                    _m_line_h = TF.BODY_MICRO.get_height() + 2
                _m_dy = _m_cy + 48
                for _mdl in _m_desc_lines:
                    if _m_dy + _m_line_h > _m_cy + _m_card_h - _m_key_zone:
                        break
                    _mds = _m_use_font.render(_mdl, True,CLR.mix(CLR.TEXT, 0.7))
                    screen.blit(_mds, (_m_cx + _m_card_w // 2 - _mds.get_width() // 2, _m_dy))
                    _m_dy += _m_line_h
                # Divider 2
                _m_dy += 4
                pygame.draw.line(screen, CLR.mix(_m_col, 0.2), (_m_cx + _m_desc_pad, _m_dy), (_m_cx + _m_card_w - _m_desc_pad, _m_dy), 1)
                _m_dy += 6
                # Hint line — render all that fit
                _m_hint_lines = _wrap(_mf_desc_font, _m_hints[_mopt], _m_desc_max_w)
                for _mhl in _m_hint_lines:
                    if _m_dy + _mf_desc_font.get_height() > _m_cy + _m_card_h - _m_key_zone:
                        break
                    _mhs = _mf_desc_font.render(_mhl, True,_m_col)
                    screen.blit(_mhs, (_m_cx + _m_card_w // 2 - _mhs.get_width() // 2, _m_dy))
                    _m_dy += _mf_desc_font.get_height() + 1
                # Key hint at bottom
                _m_key = _mf_hint.render(f"[{_mi + 1}]", True,CLR_KEY_HINT)
                screen.blit(_m_key, (_m_cx + _m_card_w // 2 - _m_key.get_width() // 2, _m_cy + _m_card_h - 28))
                screen.set_clip(_prev_clip)
        # === ACTIVE CURSE BADGE (top-right HUD) ===
        if self.active_curse and self.wave_phase == "combat":
            _cb_f = TF.BODY_XS
            _cb_name = self.active_curse["name"]
            _cb_reward = self.active_curse["reward"]
            _cb_s = _cb_f.render(f"CURSE: {_cb_name}", True,(255, 120, 120))
            _cb_r = _cb_f.render(_cb_reward, True,(120, 255, 150))
            _cb_x = WIDTH - max(_cb_s.get_width(), _cb_r.get_width()) - 20
            _cb_y = 60
            pygame.draw.rect(screen, (40, 10, 10), (_cb_x - 8, _cb_y - 4, max(_cb_s.get_width(), _cb_r.get_width()) + 16, 36), 0, 4)
            pygame.draw.rect(screen, (180, 60, 60), (_cb_x - 8, _cb_y - 4, max(_cb_s.get_width(), _cb_r.get_width()) + 16, 36), 1, 4)
            screen.blit(_cb_s, (_cb_x, _cb_y))
            screen.blit(_cb_r, (_cb_x, _cb_y + 16))
        # === RUN PERK BADGES (left side, below research badges) ===
        if self.run_perks:
            _pb_f = TF.BODY_MICRO
            _pb_y = 250  # below left status panel + research badges
            for _rp_key in self.run_perks:
                _rp = RUN_PERKS.get(_rp_key, {})
                _rp_txt = f"[{_rp.get('icon', '?')}] {_rp.get('name', _rp_key)}"
                _rp_s = _pb_f.render(_rp_txt, True,(100, 255, 200))
                _rp_w = _rp_s.get_width() + 12
                pygame.draw.rect(screen, (10, 30, 20), (6, _pb_y, _rp_w, 18), 0, 3)
                pygame.draw.rect(screen, (60, 180, 120), (6, _pb_y, _rp_w, 18), 1, 3)
                screen.blit(_rp_s, (12, _pb_y + 1))
                _pb_y += 22
        # === GAME THEORY HUD ===
        _gt_f = TF.BODY_XS
        _gt_f_sm = TF.BODY_MICRO
        _gt_hud_y = 54  # below wave counter bracket (ends ~42px)
        # Gambit multiplier (top center, below wave counter)
        if self.current_wave >= GAMBIT_MIN_WAVE:
            _gm_txt = f"GAMBIT: {self.gambit_mult:.1f}x"
            if self.gambit_all_in:
                _gm_col = CLR_GAMBIT_ALLIN
                _gm_txt += " [ALL IN]"
            elif self.gambit_mult > GAMBIT_START_MULT:
                _gm_col = CLR_GAMBIT_GOLD
            else:
                _gm_col = CLR.DIM
            _gm_s = _gt_f.render(_gm_txt, True,_gm_col)
            _gm_x = WIDTH // 2 - _gm_s.get_width() // 2
            _gm_y = _gt_hud_y
            _gm_bg_w = _gm_s.get_width() + 16
            _gm_bg_h = 22
            # Clamp to screen bounds
            _gm_x = max(8, min(_gm_x, WIDTH - _gm_bg_w - 8))
            pygame.draw.rect(screen, CLR_GT_BADGE_BG, (_gm_x - 8, _gm_y - 2, _gm_bg_w, _gm_bg_h), 0, 4)
            pygame.draw.rect(screen, _gm_col, (_gm_x - 8, _gm_y - 2, _gm_bg_w, _gm_bg_h), 1, 4)
            screen.blit(_gm_s, (_gm_x, _gm_y))
            _gt_hud_y += _gm_bg_h + 6  # advance for next badge
            if self.gambit_banked > GAMBIT_START_MULT:
                _gb_s = _gt_f_sm.render(f"Banked: {self.gambit_banked:.1f}x", True,CLR_GAMBIT_BANK)
                _gb_x = _gm_x + _gm_bg_w + 8
                if _gb_x + _gb_s.get_width() > WIDTH - 8:
                    _gb_x = WIDTH - 8 - _gb_s.get_width()  # clamp to screen
                screen.blit(_gb_s, (_gb_x, _gm_y + 2))
        # Reputation badge (left side, below perk badges)
        _rep_y = 250 + len(getattr(self, 'run_perks', [])) * 22 + 8
        if self.reputation != 0:
            if self.reputation > 0:
                _rep_txt = f"HERO: +{self.reputation}"
                _rep_col = CLR_HERO
                _rep_bg = (10, 30, 25)
                if self.reputation >= 10:
                    _rep_txt = "GUARDIAN"
                    _rep_col = CLR_HERO
            else:
                _rep_txt = f"PIRATE: {self.reputation}"
                _rep_col = CLR_PIRATE
                _rep_bg = (30, 10, 10)
                if self.reputation <= -10:
                    _rep_txt = "OUTLAW"
                    _rep_col = CLR_MERC_HOSTILE
            _rep_s = _gt_f_sm.render(_rep_txt, True,_rep_col)
            _rep_w = _rep_s.get_width() + 12
            pygame.draw.rect(screen, _rep_bg, (6, _rep_y, _rep_w, 18), 0, 3)
            pygame.draw.rect(screen, _rep_col, (6, _rep_y, _rep_w, 18), 1, 3)
            screen.blit(_rep_s, (12, _rep_y + 1))
            _rep_y += 22
        # Merc status badge (left side, below reputation)
        if self._merc_ally_active:
            _ms_txt = "MERC ALLIED"
            _ms_col = CLR_MERC_ALLY
            _ms_bg = (10, 30, 25)
            _ms_s = _gt_f_sm.render(_ms_txt, True,_ms_col)
            _ms_w = _ms_s.get_width() + 12
            pygame.draw.rect(screen, _ms_bg, (6, _rep_y, _ms_w, 18), 0, 3)
            pygame.draw.rect(screen, _ms_col, (6, _rep_y, _ms_w, 18), 1, 3)
            screen.blit(_ms_s, (12, _rep_y + 1))
            _rep_y += 22
        elif self._merc_stealing:
            _ms_txt = "MERC STEALING"
            _ms_col = CLR_MERC_HOSTILE
            _ms_bg = (30, 10, 10)
            _ms_s = _gt_f_sm.render(_ms_txt, True,_ms_col)
            _ms_w = _ms_s.get_width() + 12
            pygame.draw.rect(screen, _ms_bg, (6, _rep_y, _ms_w, 18), 0, 3)
            pygame.draw.rect(screen, _ms_col, (6, _rep_y, _ms_w, 18), 1, 3)
            screen.blit(_ms_s, (12, _rep_y + 1))
            _rep_y += 22
        # Active weapon mod badge (left side, below merc)
        if self._active_weapon_mod:
            _wm = self._active_weapon_mod["data"]
            _wml = f"{_wm['name']} ({self._active_weapon_mod['waves_left']}w)"
            _wms = self._f_wmod_badge.render(_wml, True,_wm["color"])
            _wmw = _wms.get_width() + 12
            _wmh = _wms.get_height() + 6
            _dim = (_wm["color"][0] // 5, _wm["color"][1] // 5, _wm["color"][2] // 5)
            pygame.draw.rect(screen, _dim, (6, _rep_y, _wmw, _wmh), 0, 4)
            pygame.draw.rect(screen, _wm["color"], (6, _rep_y, _wmw, _wmh), 1, 4)
            screen.blit(_wms, (12, _rep_y + 3))
            _rep_y += _wmh + 4
        # Escort HP indicator (top center during combat)
        if self._escort_active and self._escort_ship:
            _eh_pct = max(0, self._escort_ship.health / max(1, self._escort_ship.max_health))
            _eh_col = (100, 255, 150) if _eh_pct > 0.5 else ((255, 200, 50) if _eh_pct > 0.25 else (255, 50, 50))
            _eht = self._f_escort.render(f"ESCORT: {int(_eh_pct * 100)}%", True,_eh_col)
            screen.blit(_eht, (WIDTH // 2 - _eht.get_width() // 2, 50))
        # Boss wager badge (during boss fight, stacked below gambit)
        if self.wager_active and self._wager_choice and self._wager_choice != "pass":
            _wg = BOSS_WAGERS[self._wager_choice]
            _wg_txt = f"WAGER: {_wg['label']}"
            _wg_s = _gt_f.render(_wg_txt, True,_wg["color"])
            _wg_x = WIDTH // 2 - _wg_s.get_width() // 2
            _wg_y = _gt_hud_y
            _wg_bg_w = _wg_s.get_width() + 16
            _wg_bg_h = 22
            pygame.draw.rect(screen, CLR_GT_BADGE_BG, (_wg_x - 8, _wg_y - 2, _wg_bg_w, _wg_bg_h), 0, 4)
            pygame.draw.rect(screen, _wg["color"], (_wg_x - 8, _wg_y - 2, _wg_bg_w, _wg_bg_h), 1, 4)
            screen.blit(_wg_s, (_wg_x, _wg_y))
            _gt_hud_y += _wg_bg_h + 6  # advance for future badges
        # Nemesis damage type pie chart (right side HUD, below curse badge area)
        if self.nemesis_enemies and any(self._run_dmg_tracker.values()):
            _pie_cx = WIDTH - int(WIDTH * 0.034)
            _pie_cy = int(HEIGHT * 0.12)
            _pie_r = int(min(WIDTH, HEIGHT) * 0.023)
            _total = sum(self._run_dmg_tracker.values())
            if _total > 0:
                _start_a = -math.pi / 2
                _type_cols = {"KINETIC": CLR_DMG_KINETIC, "ENERGY": CLR_DMG_ENERGY, "EXPLOSIVE": CLR_DMG_EXPLOSIVE, "ELEMENTAL": CLR_DMG_ELEMENTAL}
                for _dt_key in ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"]:
                    _frac = self._run_dmg_tracker[_dt_key] / _total
                    if _frac <= 0: continue
                    _end_a = _start_a + _frac * math.pi * 2
                    _pts = [(_pie_cx, _pie_cy)]
                    _steps = max(3, int(_frac * 20))
                    for _s in range(_steps + 1):
                        _a = _start_a + (_end_a - _start_a) * _s / _steps
                        _pts.append((int(_pie_cx + math.cos(_a) * _pie_r), int(_pie_cy + math.sin(_a) * _pie_r)))
                    if len(_pts) >= 3:
                        pygame.draw.polygon(screen, _type_cols[_dt_key], _pts)
                    _start_a = _end_a
                pygame.draw.circle(screen, CLR.BORDER, (_pie_cx, _pie_cy), _pie_r, 1)
                _pie_lbl = _gt_f_sm.render("DMG MIX", True,CLR.DIM)
                screen.blit(_pie_lbl, (_pie_cx - _pie_lbl.get_width() // 2, _pie_cy + _pie_r + 4))
