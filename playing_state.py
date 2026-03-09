import pygame
import random
import math
from settings import *
from enemies import Enemy, Boss, Asteroid, Derelict, Pickup, SpaceMine, GravityWell, CelestialDrop, LostElement, AllyShip, CargoShip, CivilianPod, ConvoyShip
from copilots import CoPilot
from sprites import get_sprite
from fonts import get_font
from research_effects import get_research_bonuses, WEAPON_RESEARCH_GATES, WEAPON_PURCHASE_GATES, format_research_summary, format_research_badges
from perk_engine import PerkEngine
from ui_theme import CLR, FONT as TF, Layout as TL, UI as TUI, draw_panel as t_draw_panel, draw_bar as t_draw_bar, draw_badge as t_draw_badge, draw_corner_brackets as t_draw_brackets, draw_scanlines as t_draw_scanlines, draw_section_label as t_draw_section, draw_pip_bar as t_draw_pips, lerp as t_lerp
from ui_components import draw_resource_bar as t_res_bar, draw_screen_header as t_header, draw_footer as t_footer, draw_list_item as t_list_item, draw_scrollable_list as t_scroll_list, draw_menu_item as t_menu_item, draw_stat_row as t_stat_row, draw_button as t_button
from weapon_animations import ANIM_FNS as WEAPON_ANIM_FNS, radial_glow as wa_radial_glow
from menu_states import State

# --- GAMEPLAY STATE ---
class PlayingState(State):
    def enter(self, diff=1.0, start_wave=1):
        self.diff_mult = diff
        self.paused = False
        self.game_mode = self.app.save_data.get("game_mode", "campaign")
        self.boss_rush_index = 0; self.boss_rush_break_timer = 0
        self.hazard_timer = 0; self.drone_timer = 0; self.drone_positions = []
        pygame.time.set_timer(SPAWN_EVENT, 1200)
        self.score = 0; self.player_pos = pygame.Vector2(WIDTH//2, HEIGHT//2)
        self.player_vel = pygame.Vector2(0, 0); self.thrusting = False; self.bank_angle = 0.0
        self.enemies = []; self.bosses = []; self.bullets = []; self.enemy_bullets = []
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
        # Run stat trackers (accumulated per-run, flushed to save_data at _record_run_history)
        self._run_elite_kills = 0
        self._run_pickups = 0
        self._run_scraps = 0
        self._run_ammo_empty = False
        self._run_low_hp_waves = 0
        self.shoot_cooldown = 0; self.dash_cooldown = 0; self.i_frames = 0; self.screen_shake = 0; self.shake_dir = pygame.Vector2(0, 0)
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
        self.current_slot = 0
        chassis_wep = CHASSIS_WEAPONS.get(chassis_name, 1)
        player_loadout = list(self.app.save_data["loadout"][:self.weapon_slot_count])
        self.gameplay_loadout = [chassis_wep] + player_loadout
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
        self.asteroids = []; self.derelicts = []; self.pickups = []
        self.space_mines = []; self.gravity_wells = []
        self.laser_beam = None; self.asteroid_timer = 0; self.derelict_timer = 0
        self.drill_active = 0  # Asteroid Drill contact aura timer
        self.power_boost_timer = int(self._supply_dmg_boost * FPS) if self._supply_dmg_boost > 0 else 0
        self.wave_phase = "combat"; self.explore_timer = 0
        self.current_wave = max(1, start_wave)
        self.app.bg_wave = self.current_wave
        self.enemies_to_spawn = 4 + int(self.current_wave * 1.5)
        self.spawned_this_wave = 0; self.wave_timer = 0
        self.boss_spawned = False; self.dynamic_tension = 1.0
        self.wave_type = "standard"; self.wave_modifier = "none"; self.explore_event = None
        self.wave_env = "normal"; self._env_ast_density = 1.0; self._env_tint = None
        self.wave_announce_timer = 90; self.last_chance_shown = False; self.wave_clear_timer = 0
        self.combo_count = 0; self.combo_timer = 0; self.combo_mult = 1.0
        self.combo_tier_name = ""; self.combo_tier_color = (255,255,255); self.combo_display_timer = 0
        self.wave_objective = self.generate_objective()
        self.objective_failed = False; self.obj_hide_timer = 0
        self.obj_splash_timer = 120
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
            ally.update(self.player_pos, self.enemies + self.bosses, self.ally_bullets)
            # Enemy bullets hitting ally
            for eb in self.enemy_bullets[:]:
                if eb.get("_dead"): continue
                if ally.pos.distance_to(eb["pos"]) < ally.radius + 4:
                    ally.health -= eb.get("dmg", 1); ally.hit_timer = 5
                    eb["_dead"] = True
            # Enemies ramming ally
            for e in self.enemies:
                if e.pos.distance_to(ally.pos) < e.radius + ally.radius:
                    ally.health -= 0.5; ally.hit_timer = 3
        # --- Update ally bullets ---
        for ab in self.ally_bullets[:]:
            if ab.get("_dead"): continue
            ab["pos"] += ab["dir"] * ab["spd"]; ab["life"] -= 1
            if ab["life"] <= 0 or ab["pos"].x < -20 or ab["pos"].x > WIDTH+20 or ab["pos"].y < -20 or ab["pos"].y > HEIGHT+20:
                ab["_dead"] = True; continue
            for e in self.enemies[:]:
                if e.pos.distance_to(ab["pos"]) < e.radius:
                    e.health -= ab["dmg"]; e.hit_timer = 5
                    ab["_dead"] = True
                    break
        # --- Update cargo ships ---
        for cargo in self.cargo_ships[:]:
            cargo.update()
            if cargo.destroyed:
                self.cargo_ships.remove(cargo)
                self.floating_texts.append({"pos": pygame.Vector2(cargo.pos), "vel": pygame.Vector2(0, -2), "text": "CARGO LOST!", "life": 60, "color": (255, 80, 80)})
                continue
            if cargo.survived:
                self.cargo_ships.remove(cargo)
                self.app.save_data["credits"] += 500
                self.floating_texts.append({"pos": pygame.Vector2(cargo.pos.x, HEIGHT//2), "vel": pygame.Vector2(0, -2), "text": "+500 CR CARGO DELIVERED!", "life": 90, "color": (100, 255, 150)})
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
        self.obj_splash_timer = 180; self.obj_splash_text = f"MISSION COMPLETE: {md['name']}!"
        self.obj_splash_color = (100, 255, 100)
        self.mission_active = False

    def _fail_mission(self, reason="Mission Failed"):
        """Mission failed - return to campaign."""
        if self.mission_complete_timer > 0: return
        self.app.save_data.pop("active_campaign", None)
        self.app.save_data.pop("active_mission", None)
        self.app.save_game()
        self.mission_complete_timer = 180; self.mission_failed = True
        self.obj_splash_timer = 180; self.obj_splash_text = f"MISSION FAILED: {reason}"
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
        for _sk in list(SHOP_SUPPLIES.keys()) + list(SHOP_EQUIPMENT.keys()) + list(SHOP_ALIEN_TECH.keys()):
            if _sk in _disc:
                continue
            _item = SHOP_SUPPLIES.get(_sk) or SHOP_EQUIPMENT.get(_sk) or SHOP_ALIEN_TECH.get(_sk)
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

    def create_explosion(self, x, y, amount=15, color=PARTICLE_COLOR, radius=0):
        for _ in range(amount):
            self.particles.append([pygame.Vector2(x, y), pygame.Vector2(random.uniform(-5, 5), random.uniform(-5, 5)), random.randint(20, 40), color])
        if radius > 0:
            for e in self.enemies[:]:
                if e.pos.distance_to(pygame.Vector2(x,y)) < radius:
                    dmg_mult = ENEMY_RESISTANCES.get(e.armor, {}).get("EXPLOSIVE", 1.0)
                    if dmg_mult > 0:
                        e.health -= (3 * dmg_mult); e.hit_timer = 5
                        txt = f"RESIST {3*dmg_mult:.0f}" if dmg_mult < 0.5 else f"{3*dmg_mult:.0f} AoE"
                        tc = (180,120,80) if dmg_mult < 0.5 else EXPLOSIVE_COLOR
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": txt, "life": 45, "color": tc})
                    else:
                        self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": "IMMUNE", "life": 40, "color": (120,120,120)})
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

    def damage_player(self):
        if self.hardlight_active:
            self.hardlight_active = False; self.i_frames = 60
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "HARDLIGHT BLOCKED", "life": 45, "color": SHIELD_COLOR}); return
        if self.shield_timer > 0:
            self.shield_timer = max(0, self.shield_timer - 60); self.i_frames = max(self.i_frames, 20)
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "SHIELD ABSORBED", "life": 45, "color": SHIELD_COLOR}); return
        # Research: damage reduction chance to negate hit
        _dr = self.r_bonus.get("damage_reduction", 0) + self._equip_dmg_reduction
        if _dr > 0 and random.random() < _dr:
            _absorb_src = "PLATING ABSORBED" if self._equip_dmg_reduction > 0 else "RESEARCH ABSORBED"
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": _absorb_src, "life": 60, "color": (206, 147, 216)})
            self.i_frames = 20; return
        self.current_health -= 1; self.i_frames = 40; self.dynamic_tension = max(0.8, self.dynamic_tension - 0.1)
        # Berserker: reset kill stacks on taking damage
        if "berserker" in self._run_mods and self._run_mod_berserker_stacks > 0:
            self._run_mod_berserker_stacks = 0
            self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 30), "vel": pygame.Vector2(0, -2), "text": "BERSERKER RESET!", "life": 45, "color": (255, 100, 50)})
        self.screen_shake = 0 if self._equip_stun_immune else 15
        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "-1 HULL", "life": 45, "color": ENEMY_COLOR})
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
        if self.wave_objective and self.wave_objective["id"] == "no_damage" and not self.objective_failed:
            self.objective_failed = True; self.obj_hide_timer = 5 * FPS; self.obj_splash_timer = 90; self.obj_splash_text = "OBJECTIVE FAILED!"; self.obj_splash_color = (255,50,50)
            self.screen_flash = 6; self.flash_color = (255,50,50)
            if self.current_wave >= 3 and self.current_wave % 2 == 0:
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK LOST! Complete objectives to earn perks.", "life": 120, "color": (255, 80, 80), "_dmg": 15})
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
        base_dmg *= (1.0 + w_lvl * 0.15)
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
        def spawn_b(d_vec, dmg_m, spd_m, bnc=0, prc=0, aoe=0, hm=False, lf=999):
            _prc = prc + (1 if "Piercing Rounds" in self.active_synergies and wt == "KINETIC" else 0) + _pk_extra_prc
            _aoe = int(aoe * (1.0 + _r_aoe)) if aoe > 0 and wt == "EXPLOSIVE" else aoe
            _aoe += _pk_aoe_bonus if aoe > 0 else 0
            self.bullets.append({"pos": pygame.Vector2(self.player_pos), "dir": d_vec, "dmg": base_dmg*dmg_m, "spd": base_spd*spd_m, "dmg_type": wt, "color": wc, "bounces": bnc, "pierce": _prc, "aoe": _aoe, "homing": hm, "life": lf, "w_id": w_id})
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
            for target in self.enemies + self.bosses:
                to_t = target.pos - self.player_pos; proj = to_t.dot(d)
                if proj > 0:
                    closest_pt = self.player_pos + d * proj; perp_dist = (target.pos - closest_pt).length()
                    if perp_dist < target.radius and proj < closest_dist: closest_dist = proj; hit_target = target; beam_end = self.player_pos + d * proj
            if hit_target:
                dmg = base_dmg * (0.4 + _pk.guardian_ray_dmg); mult = ENEMY_RESISTANCES.get(hit_target.armor, {}).get(wt, 1.0)
                if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(hit_target, Boss): mult *= 1.5
                if mult > 0:
                    hit_target.health -= dmg * mult; hit_target.hit_timer = 3
                    if mult < 0.5: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": "RESIST", "life": 40, "color": (180,120,80)})
                else: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": "IMMUNE", "life": 40, "color": (120,120,120)})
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
            for target in self.enemies + self.bosses:
                to_t = target.pos - self.player_pos; proj = to_t.dot(d)
                if proj > 0:
                    closest_pt = self.player_pos + d * proj; perp_dist = (target.pos - closest_pt).length()
                    if perp_dist < target.radius * beam_width:
                        if is_evolved: hit_targets.append(target)
                        elif proj < closest_dist: closest_dist = proj; hit_target = target; beam_end = self.player_pos + d * proj
            if is_evolved:
                for ht in hit_targets:
                    dmg = base_dmg * 0.35; mult = ENEMY_RESISTANCES.get(ht.armor, {}).get(wt, 1.0)
                    if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(ht, Boss): mult *= 1.5
                    if mult > 0: ht.health -= dmg * mult; ht.hit_timer = 3
            elif hit_target:
                dmg = base_dmg * 0.4; mult = ENEMY_RESISTANCES.get(hit_target.armor, {}).get(wt, 1.0)
                if (self.app.save_data.get("current_copilot") == "Kael" or self.app.save_data.get("current_copilot_2") == "Kael") and isinstance(hit_target, Boss): mult *= 1.5
                if mult > 0:
                    hit_target.health -= dmg * mult; hit_target.hit_timer = 3
                    if mult < 0.5: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": "RESIST", "life": 40, "color": (180,120,80)})
                else: self.floating_texts.append({"pos": pygame.Vector2(hit_target.pos), "vel": pygame.Vector2(0, -2), "text": "IMMUNE", "life": 40, "color": (120,120,120)})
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
            _acid_lf = int((270 if is_evolved else 180) * (1.0 + _pk.acid_pool_linger_time))
            spawn_b(d, 0.1, 0.8, lf=_acid_lf)
            if _pk.acid_pool_tick_dmg: self.bullets[-1]["acid_tick_bonus"] = _pk.acid_pool_tick_dmg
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
        elif w_id == 32:  # Plasma Cutter
            _pc_prc = 1 + (1 if _pk.plasma_cutter_range else 0)
            spawn_b(d, 2.0, 1.3, prc=_pc_prc); self.shoot_cooldown = 18 * cd_mult
        elif w_id == 33:  # Ion Cannon
            spawn_b(d, 5, 0.8, aoe=60, prc=1 if _pk.ion_cannon_full_charge_pierce else 0); self.bullets[-1]["slow"] = True
            self.shoot_cooldown = int(50 * cd_mult * (1.0 / (1.0 + _pk.ion_cannon_charge_speed) if _pk.ion_cannon_charge_speed else 1.0))
        elif w_id == 34:  # Cluster Bomb
            _cb_count = 8 + _pk.cluster_bomb_extra_bomblets
            spawn_b(d, 1.0, 0.7, aoe=40, lf=60)
            self.bullets[-1]["cluster"] = True
            self.bullets[-1]["cluster_count"] = _cb_count
            if _pk.cluster_bomb_homing: self.bullets[-1]["cluster_homing"] = True
            self.shoot_cooldown = 35 * cd_mult
        elif w_id == 35:  # Napalm Launcher
            _nap_lf = int(300 * (1.0 + _pk.napalm_pool_duration_mult))
            spawn_b(d, 0.5, 0.6, aoe=80, lf=_nap_lf)
            if _pk.napalm_burn_bonus: self.bullets[-1]["burn_bonus"] = _pk.napalm_burn_bonus
            self.shoot_cooldown = 45 * cd_mult
        elif w_id == 36:  # Frost Ray - beam weapon
            beam_end = self.player_pos + d * 500; closest_dist = 500; hit_target = None
            for target in self.enemies + self.bosses:
                to_t = target.pos - self.player_pos; proj = to_t.dot(d)
                if proj > 0:
                    closest_pt = self.player_pos + d * proj; perp_dist = (target.pos - closest_pt).length()
                    if perp_dist < target.radius and proj < closest_dist: closest_dist = proj; hit_target = target; beam_end = self.player_pos + d * proj
            if hit_target:
                dmg = base_dmg * 0.3; mult = ENEMY_RESISTANCES.get(hit_target.armor, {}).get(wt, 1.0)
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
        elif w_id == 38:  # Gatling Turret
            spread = random.uniform(-5, 5) * _spread_mult
            spawn_b(d.rotate(spread), 0.7, 1.8); self.shoot_cooldown = 3 * cd_mult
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

    def apply_damage_logic(self, target, bullet):
        # Sentinel shield invulnerability window
        if getattr(target, '_shield_invuln', False):
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": "SHIELDED!", "life": 30, "color": (100, 200, 255)})
            return False
        _pk = self.perks
        _dt = bullet["dmg_type"]
        mult = ENEMY_RESISTANCES.get(target.armor, {}).get(_dt, 1.0)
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
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": "IMMUNE", "life": 40, "color": (120,120,120)}); return False
        if mult < 0.5:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2), "text": "RESIST", "life": 40, "color": (180,120,80)})
        final_dmg = bullet["dmg"] * mult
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
        is_crit = random.random() < _crit_chance
        _crit_mult = 3 + self.r_bonus.get("crit_dmg", 0)
        if is_crit: final_dmg *= _crit_mult; self.objective_stats["crits"] = self.objective_stats.get("crits", 0) + 1
        # Holy Lance execute: +100% to targets below threshold HP (checked BEFORE applying damage)
        _exec_threshold = bullet.get("execute_threshold", 0.5) if bullet.get("execute") else 0
        if bullet.get("execute") and hasattr(target, 'max_health') and target.health < target.max_health * _exec_threshold:
            final_dmg *= 2.0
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
                for _pe in self.enemies + self.bosses:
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
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x, target.pos.y - 10), "vel": pygame.Vector2(0, -2.5), "text": f"WEAK! {final_dmg:.0f}", "life": 50, "color": (255,255,100), "_dmg": final_dmg})
        else:
            self.floating_texts.append({"pos": pygame.Vector2(target.pos), "vel": pygame.Vector2(0, -2), "text": f"{final_dmg:.0f}", "life": 45, "color": bullet["color"], "_dmg": final_dmg})
        # Chain lightning (Tesla Coil)
        chain = bullet.get("chain", 0)
        if chain > 0:
            others = [e for e in self.enemies + self.bosses if e != target and e.pos.distance_to(target.pos) < 200]
            if others:
                arc_t = min(others, key=lambda e: e.pos.distance_to(target.pos))
                self.lightning_lines.append({"pts": [pygame.Vector2(target.pos), pygame.Vector2(arc_t.pos)], "life": 10, "color": bullet["color"]})
                arc_mult = ENEMY_RESISTANCES.get(arc_t.armor, {}).get(bullet["dmg_type"], 1.0)
                if arc_mult > 0: arc_t.health -= bullet["dmg"] * 0.7 * arc_mult; arc_t.hit_timer = 5
                # Continue chain
                if chain > 1:
                    next_others = [e for e in self.enemies + self.bosses if e != target and e != arc_t and e.pos.distance_to(arc_t.pos) < 200]
                    for nt in next_others[:min(chain-1, 3)]:
                        self.lightning_lines.append({"pts": [pygame.Vector2(arc_t.pos), pygame.Vector2(nt.pos)], "life": 8, "color": bullet["color"]})
                        nm = ENEMY_RESISTANCES.get(nt.armor, {}).get(bullet["dmg_type"], 1.0)
                        if nm > 0: nt.health -= bullet["dmg"] * 0.4 * nm; nt.hit_timer = 5
        # Run perk: Chain Lightning — ENERGY hits arc to 1 nearby enemy
        if "chain_lightning" in self.run_perks and bullet["dmg_type"] == "ENERGY" and not bullet.get("_chain_arc"):
            _cl_targets = [e for e in self.enemies + self.bosses if e != target and e.pos.distance_to(target.pos) < 80]
            if _cl_targets:
                _cl_t = min(_cl_targets, key=lambda e: e.pos.distance_to(target.pos))
                _cl_m = ENEMY_RESISTANCES.get(_cl_t.armor, {}).get("ENERGY", 1.0)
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
            others = [e for e in self.enemies + self.bosses if e != target]
            if others:
                arc_t = min(others, key=lambda e: e.pos.distance_to(target.pos))
                if arc_t.pos.distance_to(target.pos) < 200:
                    self.lightning_lines.append({"pts": [pygame.Vector2(target.pos), pygame.Vector2(arc_t.pos)], "life": 10, "color": ENERGY_COLOR})
                    am = ENEMY_RESISTANCES.get(arc_t.armor, {}).get("ENERGY", 1.0)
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
        # --- Pirate negotiation overlay ---
        if self._pirate_negotiate_active:
            self._handle_pirate_negotiate_event(event)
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
                    self.app.save_game(); self.app.change_state("MENU"); return
                if self._controls_btn_rect and self._controls_btn_rect.collidepoint(mx, my):
                    self._show_controls = True; return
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
                    _sdur = int(300 * getattr(self, '_shield_dur_mult', 1.0))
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
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE! 2x DMG", "life": 60, "color": (255,100,50)})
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
                    self.app.save_game(); self.app.change_state("MENU")
                elif event.key == pygame.K_RETURN:
                    self.paused = False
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
                _sdur = int(300 * getattr(self, '_shield_dur_mult', 1.0))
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
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE! 2x DMG", "life": 60, "color": (255,100,50)})
                self.screen_flash = 6; self.flash_color = (255,100,50)
            # [Q] Shield activation
            elif event.key == pygame.K_q and self.inventory.get("shield", 0) > 0 and self.shield_timer <= 0:
                self.inventory["shield"] -= 1
                _sdur = int(300 * getattr(self, '_shield_dur_mult', 1.0))
                self.shield_timer = max(self.shield_timer, _sdur)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "SHIELD CHARGE!", "life": 60, "color": SHIELD_COLOR})
                self.screen_flash = 4; self.flash_color = SHIELD_COLOR
            # [E] HP ration (duplicate of F1)
            elif event.key == pygame.K_e and self.inventory.get("health", 0) > 0:
                self.inventory["health"] -= 1
                self.current_health = min(self.max_health, self.current_health + 1)
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "RATION +1 HP", "life": 60, "color": (0,255,100)})
                self.screen_flash = 4; self.flash_color = (0,255,100)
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
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x, self.player_pos.y - 25), "vel": pygame.Vector2(0, -2), "text": "POWER SURGE! 2x DMG", "life": 60, "color": (255,100,50)})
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
            elif self.spawned_this_wave < self.enemies_to_spawn:
                wt_data = WAVE_TYPES.get(self.wave_type, WAVE_TYPES["standard"])
                weight_dict = wt_data["weights"]
                # Filter to types unlocked by current wave
                available_pairs = [(k, w) for k, w in weight_dict.items() if ENEMY_TYPES.get(k, {}).get("unlock_wave", 999) <= self.current_wave]
                if not available_pairs: available_pairs = [("scout", 1)]
                types_list, wts_list = zip(*available_pairs)
                squad_size = min(random.randint(1, 3), self.enemies_to_spawn - self.spawned_this_wave)
                base_x = random.randint(100, WIDTH - 100)
                # Formation spawning: V-formation (30%), line (20%), scattered (50%)
                _form_roll = random.random()
                _formation = "v" if _form_roll < 0.3 and squad_size >= 3 else ("line" if _form_roll < 0.5 and squad_size >= 2 else "scatter")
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
                    is_elite = self.current_wave >= 4 and random.random() < ELITE_CHANCE
                    e = Enemy((x, _spawn_y), self.diff_mult, self.current_wave, enemy_type=chosen_type, is_elite=is_elite)
                    if self.wave_modifier == "double_speed": e.max_speed *= 1.4
                    elif self.wave_modifier == "shield_all" and e.armor == "UNARMORED": e.armor = "SHIELDED"
                    elif self.wave_modifier == "dense": e.health = max(1, int(e.health * 0.7)); e.max_health = e.health
                    elif self.wave_modifier == "enraged": pass  # handled in collision
                    elif self.wave_modifier == "armored_up": e.health = int(e.health * 1.5); e.max_health = e.health
                    # Escalation: elite affixes at wave 20+
                    if is_elite and self.current_wave >= ESCALATION_AFFIX_WAVE:
                        e.elite_affix = random.choice(ELITE_AFFIXES)
                        if e.elite_affix == "shielded": e._affix_shield_timer = 180  # 3 seconds
                    # Escalation: enemy adaptation at wave 25+
                    if self.current_wave >= ESCALATION_ADAPT_WAVE and self._wave_adapted:
                        _top_type = max(self._wave_dmg_counts, key=self._wave_dmg_counts.get)
                        _cur_res = ENEMY_RESISTANCES.get(e.armor, {}).get(_top_type, 1.0)
                        e._adapted_resist = {_top_type: max(0.1, _cur_res * 0.5)}
                    self.enemies.append(e); self.spawned_this_wave += 1
                if random.random() < 0.08: self.pickups.append(Pickup((random.randint(50, WIDTH-50), -20)))
                if random.random() < 0.03 and len(self.space_mines) < 4: self.space_mines.append(SpaceMine())
                if random.random() < 0.02 and len(self.gravity_wells) < 2 and self.current_wave >= 3: self.gravity_wells.append(GravityWell())

    # PLACEHOLDER: update and draw methods follow
    def update(self):
        if self.paused: return
        self._frame_ticks = pygame.time.get_ticks()
        # --- Curse selection overlay ---
        if self.curse_selection_active:
            self._update_curse_selection()
            return
        # --- Perk selection overlay ---
        if self.perk_selection_active:
            self._update_perk_selection()
            return
        self._update_impl()

    def _update_impl(self):
        keys = pygame.key.get_pressed()
        _spd_bonus = self.app.save_data["perm_levels"]["speed"] * 0.4 + CHASSIS[self.app.save_data["current_chassis"]]["speed"] * 0.5
        if "Ember Drive" in self.equipped_devices: _spd_bonus += 1.0 * (1.5 if self.perk_reinforced else 1.0)
        _spd_bonus += self.r_bonus.get("speed", 0) * 5  # Research speed bonus
        _spd_bonus += self._equip_speed_bonus  # Equipment: Overclock Module
        _max_spd = 8.0 + _spd_bonus
        # Run perk: Overclock +15% speed
        if "overclock" in self.run_perks: _max_spd *= 1.15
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
        if self.recoil_offset.length() > 0.1: self.recoil_offset *= 0.6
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
        if self.i_frames > 0: self.i_frames -= 1
        if self.screen_shake > 0: self.screen_shake -= 1
        if self.ult_active_timer > 0: self.ult_active_timer -= 1
        if self.shield_timer > 0: self.shield_timer -= 1
        if self.screen_flash > 0: self.screen_flash -= 1
        if self.obj_splash_timer > 0: self.obj_splash_timer -= 1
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
                self.bastion_timer = 0; self.shield_timer = max(self.shield_timer, int(300 * getattr(self, '_shield_dur_mult', 1.0)))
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
                # Acid Pool: area damage at fixed position
                burn["timer"] -= 1; burn["tick"] = burn.get("tick", 0) + 1
                if burn["tick"] >= 30:
                    burn["tick"] = 0
                    pool_pos = burn["pos"]
                    for e in self.enemies + self.bosses:
                        if e.pos.distance_to(pool_pos) < 40:
                            e.health -= burn["dmg"]; e.hit_timer = 3
                            self.floating_texts.append({"pos": pygame.Vector2(e.pos), "vel": pygame.Vector2(0, -2), "text": "ACID", "life": 20, "color": ELEMENTAL_COLOR})
                if burn["timer"] <= 0: self.burn_effects.remove(burn)
                continue
            if burn["enemy"] not in self.enemies and burn["enemy"] not in self.bosses: self.burn_effects.remove(burn); continue
            burn["timer"] -= 1; burn["tick"] += 1
            if burn["tick"] >= 30:
                burn["enemy"].health -= 0.5; burn["enemy"].hit_timer = 3; burn["tick"] = 0
                self.floating_texts.append({"pos": pygame.Vector2(burn["enemy"].pos), "vel": pygame.Vector2(0, -2), "text": "BURN", "life": 20, "color": ELEMENTAL_COLOR})
            if burn["timer"] <= 0: self.burn_effects.remove(burn)
        # Scrap drops
        magnet_range = 80 + (self.app.save_data["perm_levels"].get("magnet", 0) * 40) + int(self.r_bonus.get("pickup_range", 0) * 40) + int(self._equip_pickup_range)
        if "Scrap Magnet" in self.equipped_devices: magnet_range = int(magnet_range * (3.0 if self.perk_reinforced else 2.0))
        # Run modifier: scavenger magnet boost
        for _rm_key in self._run_mods:
            _rm = RUN_MODIFIERS.get(_rm_key, {})
            if "magnet_mult" in _rm: magnet_range = int(magnet_range * _rm["magnet_mult"])
        # Run perk: Scavenger +50% magnet range
        if "scavenger" in self.run_perks: magnet_range = int(magnet_range * 1.5)
        for drop in self.scrap_drops[:]:
            drop["life"] -= 1; diff = self.player_pos - drop["pos"]; dist = diff.length()
            if dist < magnet_range and dist > 0: drop["vel"] = drop["vel"].lerp(diff.normalize() * 6, 0.15)
            drop["vel"] *= 0.98; drop["pos"] += drop["vel"]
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
                    self.floating_texts.append({"pos": pygame.Vector2(drop["pos"]), "vel": pygame.Vector2(0, -2), "text": f"+{drop['value']} {dn}", "life": 40, "color": dc})
                self.scrap_drops.remove(drop)
        # Celestial drops
        for cd in self.celestial_drops[:]:
            cd.update(); diff = self.player_pos - cd.pos; dist = diff.length()
            if dist < magnet_range and dist > 0: cd.vel = cd.vel.lerp(diff.normalize() * 5, 0.12)
            if dist < 18:
                inv = self.app.save_data["celestial_inventory"]; inv[cd.material] = inv.get(cd.material, 0) + 1
                self.objective_stats["mats_collected"] = self.objective_stats.get("mats_collected", 0) + 1
                if self.mission_active and self.mission_type == "materials":
                    self.mission_data["materials_collected"] += 1
                self.floating_texts.append({"pos": pygame.Vector2(cd.pos), "vel": pygame.Vector2(0, -2), "text": f"+1 {cd.material.upper()}", "life": 50, "color": cd.color})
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
        ast_max = 8 if self.wave_phase == "explore" else 5
        ast_interval = 60 if self.wave_phase == "explore" else 180
        ast_chance = 0.06 if self.wave_phase == "explore" else 0.02
        if self.mission_active and self.mission_type == "asteroids":
            ast_max = 12; ast_chance = 0.10; ast_interval = 40
        if self._env_ast_density != 1.0:
            ast_max = int(ast_max * self._env_ast_density)
            ast_chance *= self._env_ast_density
        if self.asteroid_timer > ast_interval and len(self.asteroids) < ast_max:
            if random.random() < ast_chance: self.asteroids.append(Asteroid()); self.asteroid_timer = 0
        self.derelict_timer += 1
        der_interval = 200 if self.wave_phase == "explore" else 600
        _der_max = 1
        if self.mission_active and self.mission_type == "discover":
            der_interval = 100 if self.wave_phase == "explore" else 300; _der_max = 3
        if self.derelict_timer > der_interval and len(self.derelicts) < _der_max:
            if random.random() < 0.01: self.derelicts.append(Derelict()); self.derelict_timer = 0
        if self.drill_active > 0: self.drill_active -= 1
        for ast in self.asteroids[:]:
            ast.update()
            if ast.is_offscreen(): self.asteroids.remove(ast); continue
            dist_to_player = ast.pos.distance_to(self.player_pos)
            # Asteroid Drill: contact mining within 50px radius
            if self.drill_active > 0 and dist_to_player < ast.radius + 50:
                is_evolved = 39 in self.app.save_data.get("evolved_weapons", [])
                drill_mult = 5.0 if is_evolved else 3.0
                w_lvl = self.app.save_data.get("weapon_levels", {}).get("39", 0)
                drill_dmg = (1.0 + w_lvl * 0.15) * drill_mult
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
                if pk.type == "health":
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "+1 HP", "life": 45, "color": (0,255,100)})
                elif pk.type == "shield":
                    self.inventory["shield"] = self.inventory.get("shield", 0) + 1
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "+1 SHIELD [Q]", "life": 45, "color": SHIELD_COLOR})
                elif pk.type == "ammo":
                    _ammo_gain = 30
                    if "ammo_hoarder" in self.run_perks: _ammo_gain = int(_ammo_gain * 1.25)
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(100+self.app.save_data["perm_levels"]["ammo"]*20, self.ammo.get(s,0)+_ammo_gain)
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": f"+{_ammo_gain} AMMO", "life": 45, "color": AMMO_COLOR})
                elif pk.type == "power":
                    self.inventory["power"] = self.inventory.get("power", 0) + 1
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "+1 POWER [T]", "life": 45, "color": (255,100,50)})
                elif pk.type == "credits":
                    _cr_val = 25 + self.current_wave * 5
                    self.app.save_data["credits"] += _cr_val
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": f"+{_cr_val} CR", "life": 45, "color": (255, 220, 80)})
                elif pk.type == "weapon":
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(100+self.app.save_data["perm_levels"]["ammo"]*20, self.ammo.get(s,0)+50)
                    self.app.save_data["credits"] += 100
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
                    self.obj_splash_timer = 75; self.obj_splash_text = "LAST CHANCE!"
                    self.obj_splash_color = (255, 80, 30); self.screen_flash = 5; self.flash_color = (255, 50, 0)
                if self.obj_timer <= 0:
                    self.objective_failed = True; self.obj_hide_timer = 5 * FPS; self.obj_splash_timer = 90; self.obj_splash_text = "TIME'S UP!"; self.obj_splash_color = (255,50,50)
                    self.screen_flash = 6; self.flash_color = (255,50,50)
                    if self.current_wave >= 3 and self.current_wave % 2 == 0:
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK LOST! Complete objectives to earn perks.", "life": 120, "color": (255, 80, 80), "_dmg": 15})
        if self.objective_failed and self.obj_hide_timer > 0: self.obj_hide_timer -= 1
        # Solar flare pulse: periodic damage to all entities every 300 frames
        if self.wave_env == "solar_flare" and self.wave_phase == "combat" and self.wave_timer % 300 == 150:
            for _sf_e in self.enemies + self.bosses:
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
        _all_targets = (self.enemies + self.bosses) if (self.enemies or self.bosses) else []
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
                    _nearest = None; _nearest_dist = drone_range
                    for _tgt in _all_targets:
                        _td = _de["pos"].distance_to(_tgt.pos)
                        if _td < _nearest_dist:
                            _nearest = _tgt; _nearest_dist = _td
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
                    pygame.time.set_timer(SPAWN_EVENT, 0)
                    self.wave_announce_timer = 90
                    bname = self.bosses[-1].boss_name if self.bosses else "BOSS"
                    self.obj_splash_timer = 120; self.obj_splash_text = f"BOSS: {bname.upper()}"; self.obj_splash_color = (255,100,50)
                if self.boss_spawned and len(self.bosses) == 0:
                    reward = 500 * (self.boss_rush_index + 1)
                    self.app.save_data["credits"] += reward; self.boss_rush_index += 1
                    self.current_wave = (self.boss_rush_index + 1) * 5
                    if self.boss_rush_index >= len(BOSS_ORDER):
                        self.app.save_data["game_completed"] = True
                        self._record_run_history()
                        self.app.save_game(); self.app.change_state("VICTORY"); return
                    self.wave_phase = "break"; self.boss_rush_break_timer = 180
                    self.current_health = min(self.max_health, self.current_health + 2)
                    for s in self.ammo: self.ammo[s] = min(100 + self.app.save_data["perm_levels"]["ammo"]*20, self.ammo[s] + 30)
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2), "vel": pygame.Vector2(0,-1), "text": f"+{reward} CREDITS  +2 HP  +AMMO", "life": 90, "color": (255,220,100)})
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
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2), "vel": pygame.Vector2(0,-1), "text": f"HAZARD SURVIVED! +{reward}CR", "life": 90, "color": (255,200,50)})
                    self.wave_type = "standard"; self.hazard_timer = 0
                    # Skip to explore phase directly
                    self.wave_phase = "explore"; self.explore_timer = 0; self.wave_timer = 0; self.wave_clear_timer = 120
                    self._perk_offered_this_wave = False
                    pygame.time.set_timer(SPAWN_EVENT, 0)
                    self.explore_event = random.choice(list(EXPLORE_EVENTS.keys()))
            else:
                if not self.boss_spawned and is_boss_wave and len(self.enemies) == 0 and self.spawned_this_wave >= self.enemies_to_spawn:
                    self.bosses.append(Boss(self.diff_mult, self.current_wave)); self.boss_spawned = True; pygame.time.set_timer(SPAWN_EVENT, 0)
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
                    if is_boss_wave: reward *= 5; self.app.save_data["data_cores"] += 1
                    elif self.current_wave % 3 == 0: self.app.save_data["data_cores"] += 1
                    self.app.save_data["credits"] += reward
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.dynamic_tension = max(0.8, self.dynamic_tension - 0.2); self.hardlight_active = self.has_hardlight
                    # Save progress every wave; checkpoint every CHECKPOINT_INTERVAL waves
                    self.app.save_game()
                    if self.current_wave % CHECKPOINT_INTERVAL == 0:
                        self.app.save_data["checkpoint_wave"] = self.current_wave + 1; self.app.save_game()
                        self.obj_splash_timer = 120; self.obj_splash_text = f"CHECKPOINT SAVED - WAVE {self.current_wave}"; self.obj_splash_color = (255,200,50)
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
                                self.obj_splash_text = f"PERFECT WAVE! +{total_cr}CR +{bonus_scrap}S"; self.obj_splash_color = (255,255,100)
                            else:
                                stxt = f" STREAK x{self.obj_streak}!" if self.obj_streak > 1 else ""
                                self.obj_splash_text = f"OBJECTIVE COMPLETE! +{total_cr}CR +{bonus_scrap}S{stxt}"; self.obj_splash_color = (50,255,100)
                            self.obj_splash_timer = 120; self.screen_flash = 8; self.flash_color = (50,255,100)
                            # FOMO: announce perk reward on perk-eligible waves
                            if _perk_wave:
                                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK REWARD INCOMING!", "life": 100, "color": (100, 255, 200), "_dmg": 15})
                        else:
                            self.objective_failed = True; self.obj_streak = 0; self.obj_hide_timer = 5 * FPS
                            self.obj_splash_timer = 90; self.obj_splash_text = "OBJECTIVE FAILED!"; self.obj_splash_color = (255,50,50)
                            # FOMO: warn player they lost a perk on perk-eligible waves
                            if _perk_wave:
                                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 40), "vel": pygame.Vector2(0, -1), "text": "PERK LOST! Complete objectives to earn perks.", "life": 120, "color": (255, 80, 80), "_dmg": 15})
                if self.wave_timer > 120:
                    self.wave_phase = "explore"; self.explore_timer = 0; self.wave_timer = 0; self.wave_clear_timer = 120; pygame.time.set_timer(SPAWN_EVENT, 0)
                    self._perk_offered_this_wave = False
                    self.explore_event = random.choice(list(EXPLORE_EVENTS.keys())); ev = self.explore_event
                    if ev == "asteroid_field":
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
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self.floating_texts.append({"pos": pygame.Vector2(WIDTH//2, HEIGHT//2), "vel": pygame.Vector2(0, -1), "text": "REST STOP: +1 HP", "life": 90, "color": HEALTH_COLOR})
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
                    if ev not in ["asteroid_field", "scrap_storm"]:
                        for _ in range(random.randint(2,4)): self.asteroids.append(Asteroid())
        elif self.wave_phase == "explore":
            # --- Run Perk selection during explore phase ---
            if self.perk_selection_active:
                return  # freeze explore timer while selecting perk
            if not self.perk_selection_active and not self._perk_offered_this_wave and self.explore_timer == 1 and self.current_wave >= 3 and self.current_wave % 2 == 0 and not self.objective_failed:
                _available = [k for k in RUN_PERKS if k not in self.run_perks]
                if len(_available) >= 3:
                    self.perk_options = random.sample(_available, 3)
                    self.perk_selection_active = True
                    self._perk_offered_this_wave = True
                    return
            self.explore_timer += 1
            if self.wave_clear_timer > 0: self.wave_clear_timer -= 1
            explore_duration = min(900, 480 + (self.current_wave // 3) * 120)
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
                    self._record_run_history()
                    self.app.save_game(); self.app.change_state("VICTORY"); return
                # --- Wave Curse selection: every 3 waves (non-boss) ---
                _cw = self.current_wave
                if _cw % 3 == 0 and _cw % 5 != 0 and _cw >= 6:
                    _curse_keys = list(WAVE_CURSES.keys())
                    self.curse_options = random.sample(_curse_keys, min(2, len(_curse_keys)))
                    self.curse_selection_active = True
                    # Don't transition to combat yet — will resume after selection
                    return
                # Reset damage type tracking for enemy adaptation
                self._wave_dmg_counts = {"KINETIC": 0, "ENERGY": 0, "EXPLOSIVE": 0, "ELEMENTAL": 0}
                self._wave_adapted = False
                self.wave_phase = "combat"
                self.wave_announce_timer = 90; self.last_chance_shown = False
                self._research_summary_triggered = False
                # Supply: Radar Sweep activates at each wave start
                if self._supply_radar_dur > 0:
                    self._supply_radar_timer = int(self._supply_radar_dur * FPS)
                self.enemies_to_spawn = min(80, 4 + int(self.current_wave * 1.8)); self.wave_timer = 0
                spawn_interval = max(400, 1500 - (self.current_wave * 80)); pygame.time.set_timer(SPAWN_EVENT, spawn_interval)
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
                    self.obj_splash_timer = 120; self.obj_splash_text = "HAZARD ZONE! DODGE DEBRIS!"; self.obj_splash_color = (255,100,50)
                    self.wave_objective = None; self.objective_failed = True; self.obj_hide_timer = 0
                else:
                    if self.current_wave >= 3 and random.random() < 0.4:
                        self.wave_modifier = random.choice([k for k in WAVE_MODIFIERS.keys() if k != "none"])
                    else: self.wave_modifier = "none"
                    if self.wave_modifier == "dense": self.enemies_to_spawn = int(self.enemies_to_spawn * 1.5)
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
                    # Wave environment selection
                    if new_is_boss:
                        self.wave_env = "normal"
                    else:
                        _env_keys = list(WAVE_ENV_WEIGHTS.keys()); _env_wts = [WAVE_ENV_WEIGHTS[k] for k in _env_keys]
                        self.wave_env = random.choices(_env_keys, weights=_env_wts, k=1)[0]
                    _env_data = WAVE_ENVIRONMENTS.get(self.wave_env, WAVE_ENVIRONMENTS["normal"])
                    self._env_ast_density = _env_data["ast_density"]
                    self._env_tint = _env_data["tint"]
                    self.wave_objective = self.generate_objective(); self.objective_failed = False; self.obj_hide_timer = 0
                    self.obj_bonus_mult = 2.0; self.obj_timer = self.wave_objective.get("time_limit", 0) * FPS
                    _perk_eligible = self.current_wave >= 3 and self.current_wave % 2 == 0
                    _obj_label = f"OBJECTIVE: {self.wave_objective['label'].upper()}"
                    if _perk_eligible:
                        _obj_label += "  [PERK REWARD]"
                    self.obj_splash_timer = 120; self.obj_splash_text = _obj_label; self.obj_splash_color = (100,255,150)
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
        if (keys[pygame.K_SPACE] or self._autofire_on or self._touch_firing) and self.shoot_cooldown <= 0:
            if self.current_slot < len(self.gameplay_loadout):
                self.fire_weapon(self.gameplay_loadout[self.current_slot], pygame.Vector2(0, -1))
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
                for be in self.enemies + self.bosses:
                    if be.pos.distance_to(self.player_pos) < _ba_range:
                        be.health -= _ba_dmg; be.hit_timer = 3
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
            e.update(_et, self.enemy_bullets, freeze_tension, self.enemies, player_bullets=self.bullets, wave=self.current_wave, fire_rate_mult=_jammer_mult)
            for b in self.bullets[:]:
                if b.get("_dead"): continue
                if e.pos.distance_to(b["pos"]) < e.radius + (b.get("aoe",0)/2):
                    did_dmg = self.apply_damage_logic(e, b)
                    # Mass-based bullet knockback on enemy
                    if did_dmg:
                        _e_mass = BOSS_MASS if isinstance(e, Boss) else ENEMY_MASS_BASE * (2.0 if e.is_elite else 1.0)
                        _b_momentum = BULLET_MASS * b.get("spd", 12) * (1.0 + b["dmg"] * 0.05)
                        e.vel += b["dir"] * (_b_momentum / _e_mass)
                    if did_dmg and b.get("drain"):
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "DRAIN +1 HP", "life": 45, "color": (200,50,255)})
                    if not did_dmg and b.get("bounces",0) > 0: b["dir"] *= -1; b["bounces"] -= 1
                    elif b.get("pierce",0) > 0: b["pierce"] -= 1
                    else:
                        if b.get("aoe",0) > 0: self.create_explosion(b["pos"].x, b["pos"].y, radius=b["aoe"])
                        b["_dead"] = True
            if e.pos.distance_to(self.player_pos) < e.radius + 10 and self.i_frames <= 0:
                contact_dmg = 2 if self.wave_modifier == "enraged" else 1
                for _ in range(contact_dmg): self.damage_player()
                _edir = (self.player_pos - e.pos)
                if _edir.length() > 0: self.shake_dir = _edir.normalize()
                self.objective_stats["melee_kills"] = self.objective_stats.get("melee_kills", 0) + 1
                if e.type not in ("goliath","colossus","dreadnought","harbinger") and e in self.enemies: self.enemies.remove(e)
            if e.health <= 0:
                _has_mira = self.app.save_data.get("current_copilot") == "Mira" or self.app.save_data.get("current_copilot_2") == "Mira"
                scraps_earned = 10 if _has_mira else 5
                credit_earned = 5; score_earned = 100
                self.objective_stats["kills"] = self.objective_stats.get("kills", 0) + 1
                # Berserker run modifier: +1% damage per kill
                if "berserker" in self._run_mods: self._run_mod_berserker_stacks += 1
                armor_key = f"killed_{e.armor}"; self.objective_stats[armor_key] = self.objective_stats.get(armor_key, 0) + 1
                if self.mission_active and self.mission_type == "armor_kills" and e.armor == self.mission_data.get("armor_filter"):
                    self.mission_data["armor_kills"] += 1
                if e.is_elite:
                    scraps_earned *= 4; credit_earned *= 5; score_earned *= 5
                    self.pickups.append(Pickup(e.pos)); self.objective_stats["elite_killed"] = True
                    self._run_elite_kills += 1
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos.x, e.pos.y-20), "vel": pygame.Vector2(0,-1.5), "text": "ELITE DESTROYED!", "life": 60, "color": (255,215,0)})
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
                    credit_earned += PIRATE_MARAUDER["reward_credits"]
                    for _pm_m in range(PIRATE_MARAUDER["reward_materials"]):
                        self.celestial_drops.append(CelestialDrop(e.pos + pygame.Vector2(random.uniform(-20, 20), random.uniform(-20, 20))))
                    self.pickups.append(Pickup(e.pos))
                    self.screen_shake = 15
                    self.screen_flash = 12; self.flash_color = (255, 80, 50)
                    self.create_explosion(e.pos.x, e.pos.y, 25, PIRATE_MARAUDER["color"])
                    _pm_defeat_name = ENEMY_TYPES.get(e.type, {}).get("name", "PIRATE")
                    self.floating_texts.append({"pos": pygame.Vector2(e.pos.x, e.pos.y - 30), "vel": pygame.Vector2(0, -2), "text": f"{_pm_defeat_name.upper()} DEFEATED +{PIRATE_MARAUDER['reward_credits']}cr", "life": 90, "color": (255, 200, 50)})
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
                if random.random() < 0.06: self.pickups.append(Pickup(e.pos))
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
                if e in self.enemies: self.enemies.remove(e)
        # Escalation: trigger adaptation at 50% enemies killed (wave 25+)
        if self.current_wave >= ESCALATION_ADAPT_WAVE and not self._wave_adapted:
            _kills = self.objective_stats.get("kills", 0)
            if _kills >= self.enemies_to_spawn // 2 and self.enemies_to_spawn > 0:
                self._wave_adapted = True
                _top_type = max(self._wave_dmg_counts, key=self._wave_dmg_counts.get) if any(self._wave_dmg_counts.values()) else None
                if _top_type:
                    self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2), "vel": pygame.Vector2(0, -1), "text": "ENEMIES ADAPTING", "life": 90, "color": (255, 150, 50)})
        # Boss collisions
        for b in self.bosses[:]:
            b.update(_enemy_target, self.enemy_bullets, freeze_tension)
            for summon in b.pending_summons:
                sx, sy = summon["pos"]; sx = max(30, min(WIDTH-30, sx)); sy = max(30, min(HEIGHT-30, sy))
                self.enemies.append(Enemy((sx, sy), self.diff_mult, self.current_wave, enemy_type=summon["type"]))
            b.pending_summons.clear()
            for bullet in self.bullets[:]:
                if bullet.get("_dead"): continue
                if b.pos.distance_to(bullet["pos"]) < b.radius:
                    hit = self.apply_damage_logic(b, bullet)
                    if hit and bullet.get("drain"):
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "DRAIN +1 HP", "life": 45, "color": (200,50,255)})
                    if not hit: continue
                    if bullet.get("pierce",0) <= 0:
                        if bullet.get("aoe",0) > 0: self.create_explosion(bullet["pos"].x, bullet["pos"].y, radius=bullet["aoe"])
                        bullet["_dead"] = True
            if b.pos.distance_to(self.player_pos) < b.radius + 15 and self.i_frames <= 0:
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
                        self.floating_texts.append({"pos": pygame.Vector2(b.pos.x, b.pos.y-30), "vel": pygame.Vector2(0,-1.5), "text": unlock_text, "life": 150, "color": (255,255,100)})
                        self.obj_splash_timer = 150; self.obj_splash_text = f"{boss_name} DEFEATED! {unlock_text}"; self.obj_splash_color = (255,255,100)
                    self.app.save_game()
                self.floating_texts.append({"pos": pygame.Vector2(b.pos), "vel": pygame.Vector2(0,-2), "text": f"{boss_name} DESTROYED!", "life": 90, "color": b.color})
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
                if b in self.bosses: self.bosses.remove(b); self.dynamic_tension = min(1.5, self.dynamic_tension + 0.1)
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
                b["_dead"] = True; continue
            if b.get("homing"):
                valid_targets = self.enemies + self.bosses
                if len(valid_targets) > 0:
                    target = min(valid_targets, key=lambda e: e.pos.distance_to(b["pos"]))
                    d_vec = target.pos - b["pos"]
                    if d_vec.length() > 0 and target.pos.distance_to(b["pos"]) < 400: b["dir"] = b["dir"].lerp(d_vec.normalize(), 0.1).normalize()
            # Proximity Fuse: explosive bullets auto-detonate near enemies
            if "Proximity Fuse" in self.active_synergies and b.get("dmg_type") == "EXPLOSIVE" and not b.get("shrapnel") and not b.get("fragment"):
                for e in self.enemies + self.bosses:
                    if e.pos.distance_to(b["pos"]) < 50:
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
            # Lifetime decay for timed bullets (e.g. Ironclad trail)
            if "life" in eb:
                eb["life"] -= 1
                if eb["life"] <= 0:
                    eb["_dead"] = True; continue
            # Offscreen removal
            if eb["pos"].x < -50 or eb["pos"].x > WIDTH + 50 or eb["pos"].y < -50 or eb["pos"].y > HEIGHT + 50:
                eb["_dead"] = True; continue
            if eb["pos"].distance_to(self.player_pos) < 15 and self.i_frames <= 0:
                # Evasion Matrix: passive dodge chance
                if self._at_passive_dodge > 0 and random.random() < self._at_passive_dodge:
                    self.floating_texts.append({"pos": pygame.Vector2(self.player_pos.x + random.randint(-10, 10), self.player_pos.y - 15), "vel": pygame.Vector2(0, -2), "text": "EVADE!", "life": 30, "color": (100, 220, 255)})
                    eb["_dead"] = True; continue
                self.damage_player()
                # Elite affix: vampiric — enemy heals 1 HP per hit on player
                _eb_owner = eb.get("_owner")
                if _eb_owner and getattr(_eb_owner, 'elite_affix', None) == "vampiric" and hasattr(_eb_owner, 'health') and hasattr(_eb_owner, 'max_health'):
                    _eb_owner.health = min(_eb_owner.max_health, _eb_owner.health + 1)
                eb["_dead"] = True
        # Sweep dead bullets (mark-and-sweep avoids O(n^2) list.remove)
        self.bullets = [b for b in self.bullets if not b.get("_dead")]
        self.enemy_bullets = [eb for eb in self.enemy_bullets if not eb.get("_dead")]
        self.ally_bullets = [ab for ab in self.ally_bullets if not ab.get("_dead")]
        # --- Mission updates ---
        self._update_mission()
        if self.mission_complete_timer > 0:
            self.mission_complete_timer -= 1
            if self.mission_complete_timer <= 0:
                self.app.change_state("CAMPAIGN"); return
        if self.current_health <= 0:
            if self.has_last_stand:
                self.has_last_stand = False; self.current_health = 1; self.i_frames = 180
                self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0,-2), "text": "LAST STAND!", "life": 45, "color": HEALTH_COLOR})
            else:
                if self.mission_active: self._fail_mission("Ship destroyed!")
                self.run_perks = []  # Reset rogue-lite perks on death
                self.active_curse = None  # Clear curse on death
                self._record_run_history()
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
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 50), "vel": pygame.Vector2(0, -1), "text": f"CURSE: {self.active_curse['name']}", "life": 120, "color": (255, 100, 100)})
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
        self.enemies_to_spawn = min(80, 4 + int(self.current_wave * 1.8)); self.wave_timer = 0
        spawn_interval = max(400, 1500 - (self.current_wave * 80)); pygame.time.set_timer(SPAWN_EVENT, spawn_interval)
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
            if self.active_curse and self.active_curse.get("enemy_count_mult"):
                self.enemies_to_spawn = int(self.enemies_to_spawn * self.active_curse["enemy_count_mult"])
            if new_is_boss: self.wave_env = "normal"
            else:
                _env_keys = list(WAVE_ENV_WEIGHTS.keys()); _env_wts = [WAVE_ENV_WEIGHTS[k] for k in _env_keys]
                self.wave_env = random.choices(_env_keys, weights=_env_wts, k=1)[0]
            _env_data = WAVE_ENVIRONMENTS.get(self.wave_env, WAVE_ENVIRONMENTS["normal"])
            self._env_ast_density = _env_data["ast_density"]; self._env_tint = _env_data["tint"]
            self.wave_objective = self.generate_objective(); self.objective_failed = False; self.obj_hide_timer = 0
            self.obj_bonus_mult = 2.0; self.obj_timer = self.wave_objective.get("time_limit", 0) * FPS
            self.obj_splash_timer = 120; self.obj_splash_text = f"OBJECTIVE: {self.wave_objective['label'].upper()}"; self.obj_splash_color = (100,255,150)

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
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 50), "vel": pygame.Vector2(0, -1), "text": f"PERK: {_p['name']}", "life": 120, "color": (100, 255, 200)})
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
            self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "ENGAGING PIRATE!", "life": 60, "color": (255, 80, 80)})
        elif choice == "pay":
            _cost = 0
            for opt in (self._pirate_negotiate_options or []):
                if opt["key"] == "pay": _cost = opt.get("cost", 300); break
            if self.app.save_data["credits"] >= _cost:
                self.app.save_data["credits"] -= _cost
                # Remove pirate peacefully
                if _pm and _pm in self.enemies: self.enemies.remove(_pm)
                self._pirate_marauder_active = False; self._pirate_marauder_ref = None
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": f"RANSOM PAID -{_cost}cr", "life": 80, "color": (255, 220, 80)})
            else:
                # Can't afford — forced to fight
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "NOT ENOUGH CREDITS - FIGHT!", "life": 60, "color": (255, 80, 80)})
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
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "TECH TRADED - +5% CRIT", "life": 80, "color": (100, 200, 255)})
            else:
                # No materials — forced to fight
                self.floating_texts.append({"pos": pygame.Vector2(WIDTH // 2, HEIGHT // 2 - 80), "vel": pygame.Vector2(0, -1.5), "text": "NO MATERIALS - FIGHT!", "life": 60, "color": (255, 80, 80)})
        self._pirate_negotiate_options = None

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
        # Acid pools (ground effect) - draw directly to screen
        for burn in self.burn_effects:
            if burn.get("pool"):
                pp = burn["pos"]; px_a, py_a = int(pp.x + sx), int(pp.y + sy)
                alpha_f = burn["timer"] / 240.0
                col_outer = (int(80*alpha_f), int(200*alpha_f), int(40*alpha_f))
                col_inner = (int(100*alpha_f), int(255*alpha_f), int(60*alpha_f))
                pygame.draw.circle(screen, col_outer, (px_a, py_a), 35)
                pygame.draw.circle(screen, col_inner, (px_a, py_a), 20)
                t = self._frame_ticks * 0.003
                col_bub = (int(130*alpha_f), int(255*alpha_f), int(80*alpha_f))
                for i in range(4):
                    bx_a = int(px_a + math.cos(t + i * 1.57) * 12)
                    by_a = int(py_a + math.sin(t + i * 1.57 + 0.5) * 12)
                    pygame.draw.circle(screen, col_bub, (bx_a, by_a), 3)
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
        # Equipment: Threat Detector - show enemy HP bars
        if self._equip_show_hp:
            _hp_bar_w = 24; _hp_bar_h = 3
            for e in self.enemies:
                _ex = int(e.pos.x + sx) - _hp_bar_w // 2
                _ey = int(e.pos.y + sy) - e.radius - 6
                _hp_pct = max(0.0, e.health / max(e.max_health, 1))
                pygame.draw.rect(screen, CLR_BAR_BG, (_ex, _ey, _hp_bar_w, _hp_bar_h))
                if _hp_pct > 0:
                    _hcol = (80, 255, 80) if _hp_pct > 0.5 else ((255, 200, 50) if _hp_pct > 0.25 else (255, 60, 60))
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
        for ab in self.ally_bullets:
            bx, by = int(ab["pos"].x+sx), int(ab["pos"].y+sy)
            _abs, _abc = self._get_enemy_bullet_sprite(ab["color"])
            screen.blit(_abs, (bx - _abc, by - _abc))
        # Player bullets — cached body sprite blit + trail line (1 blit + 0-1 draw.line per bullet)
        # Trail length lookup: weapon_id -> (trail_length, trail_thickness, trail_color_mode)
        # trail_color_mode: 0=dim, 1=custom color tuple
        if not hasattr(self, '_bullet_trail_info'):
            self._bullet_trail_info = {
                1: (20, 3, 0), 2: (16, 4, (160,100,40)), 3: (16, 2, 0), 4: (10, 2, (120,20,40)),
                5: (14, 3, 0), 7: (22, 2, 0), 8: (8, 2, 0), 9: (20, 5, (120,120,130)),
                10: (40, 3, 0), 11: (8, 2, 0), 14: (14, 2, (255,120,20)), 16: (10, 2, (60,120,140)),
                18: (10, 2, (40,100,20)), 19: (10, 3, (180,80,20)), 22: (10, 2, 0),
                24: (14, 3, 0), 25: (22, 4, (200,60,10)), 26: (8, 2, (120,80,20)),
                27: (28, 3, 0), 28: (12, 2, (60,100,15)), 29: (20, 5, (60,80,110)),
                32: (12, 3, 0), 35: (16, 3, (220,80,10)), 37: (15, 2, 0), 38: (10, 2, (140,120,70)),
            }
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
            # Player engine exhaust flames (drawn behind the ship sprite)
            _p_speed = self.player_vel.length()
            _p_thrust = max(0.15, min(1.0, _p_speed / 8.0))
            _p_ticks = pygame.time.get_ticks()
            # Twin engine positions (offsets from ship center, ship faces UP)
            for _pei, _pe_dx in enumerate((-6, 6)):
                _pe_x = px + _pe_dx
                _pe_y = py + 12  # engine nozzle ~12px below center
                _pe_flk = math.sin(_p_ticks * ENGINE_FLAME_FLICKER_SPEED + _pei * 2.5)
                _pe_flk2 = math.sin(_p_ticks * ENGINE_FLAME_FLICKER_SPEED * 1.6 + _pei * 3.7)
                _pe_flame = int(10 + 14 * _p_thrust * (1.0 + _pe_flk * ENGINE_FLAME_FLICKER_AMP))
                _pe_wobble = int(_pe_flk2 * 2 * _p_thrust)
                # Tip (dim red, longest)
                pygame.draw.line(screen, ENGINE_FLAME_TIP,
                                (_pe_x, _pe_y), (_pe_x + _pe_wobble, _pe_y + int(_pe_flame * 1.2)), 1)
                # Outer (orange)
                pygame.draw.line(screen, ENGINE_FLAME_OUTER,
                                (_pe_x, _pe_y), (_pe_x + int(_pe_wobble * 0.6), _pe_y + int(_pe_flame * 0.85)), max(1, int(2 * _p_thrust)))
                # Mid (yellow)
                pygame.draw.line(screen, ENGINE_FLAME_MID,
                                (_pe_x, _pe_y), (_pe_x, _pe_y + int(_pe_flame * 0.55)), max(1, int(2.5 * _p_thrust)))
                # Core (white-hot)
                pygame.draw.line(screen, ENGINE_FLAME_CORE,
                                (_pe_x, _pe_y), (_pe_x, _pe_y + int(_pe_flame * 0.3)), max(1, int(2 * _p_thrust)))
                # Nozzle glow dot
                pygame.draw.circle(screen, ENGINE_FLAME_CORE, (_pe_x, _pe_y), max(1, int(2 * _p_thrust)))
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
            # Adrenaline Rush active glow — pulsing bright ring (no filled circles)
            if getattr(self, "adrenaline_timer", 0) > 0:
                a_pulse = abs(math.sin(_ft * 0.008)) * 0.5 + 0.5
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
        # Floating texts - 3-tier font scaling by damage magnitude
        f_small = self._f_small
        _ft_f_md = self._f_float_big
        _ft_f_lg = self._f_big
        for ft in self.floating_texts:
            txt = ft["text"]
            _ft_dmg = ft.get("_dmg", 0)
            if _ft_dmg >= 15:
                fnt = _ft_f_lg
                ft["vel"].y = min(ft["vel"].y, -3.5)
            elif _ft_dmg >= 5 or any(kw in txt for kw in ("PERFECT", "WEAK!", "IMMUNE", "RESIST", "CRIT", "REVIVED", "DATA CORE", "BLOCKED", "DESTROYED")):
                fnt = _ft_f_md
            else:
                fnt = f_small
            # Scale pop for big hits: enlarge briefly at start of life
            _ft_scale = 1.0
            if _ft_dmg >= 15 and ft["life"] > 40:
                _ft_scale = 1.0 + (ft["life"] - 40) * 0.03
            txt_s = fnt.render(txt, True, ft["color"])
            if _ft_scale > 1.01:
                _sw = int(txt_s.get_width() * _ft_scale)
                _sh = int(txt_s.get_height() * _ft_scale)
                txt_s = pygame.transform.scale(txt_s, (_sw, _sh))
            tx = int(ft["pos"].x - txt_s.get_width() // 2)
            ty = int(ft["pos"].y)
            # Shadow + text (skip per-frame surface alloc for backdrop)
            sh_s = fnt.render(txt, True, (0, 0, 0))
            if _ft_scale > 1.01:
                sh_s = pygame.transform.scale(sh_s, (_sw, _sh))
            screen.blit(sh_s, (tx + 1, ty + 1))
            screen.blit(txt_s, (tx, ty))
        # --- HUD --- (use cached fonts and surfaces)
        f_hud = self._f_hud
        f_big = self._f_big
        # Top bar background strip (cached)
        screen.blit(self._hud_bar, (0, 0))
        t_now = self._frame_ticks
        # === SCORE — top-left with accent ===
        score_str = f"{self.score:,}"
        # Score label (cached — never changes)
        if not hasattr(self, '_hud_score_label'):
            self._hud_score_label = f_small.render("SCORE", True, (100, 120, 150))
        sl_s = self._hud_score_label
        screen.blit(sl_s, (12, 6))
        # Score value — cache until score changes
        if not hasattr(self, '_hud_score_val') or self._hud_score_key != self.score:
            self._hud_score_val = f_big.render(score_str, True, CLR.TEXT)
            self._hud_score_key = self.score
        sv_s = self._hud_score_val
        score_x = 12 + sl_s.get_width() + 10
        score_max_w = WIDTH // 2 - score_x - 80
        if sv_s.get_width() > score_max_w and score_max_w > 0:
            screen.blit(sv_s, (score_x, 2), pygame.Rect(0, 0, score_max_w, sv_s.get_height()))
        else:
            screen.blit(sv_s, (score_x, 2))
        # === WAVE — top center with bracket frame (cached until wave changes) ===
        if not hasattr(self, '_hud_wave_surf') or self._hud_wave_key != self.current_wave:
            self._hud_wave_surf = f_big.render(f"WAVE {self.current_wave}", True, CLR.TEXT)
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
            mod_names = {"double_speed": "BLITZ", "shield_all": "SHIELDS UP", "fog": "FOG OF WAR", "dense": "DENSE", "enraged": "ENRAGED", "armored_up": "ARMORED", "regen": "REGENERATING", "volatile": "VOLATILE", "bounty": "BOUNTY HUNT"}
            mod_colors = {"double_speed": (255,200,50), "shield_all": (100,180,255), "fog": (150,150,180), "dense": (255,150,50), "enraged": (255,60,60), "armored_up": (200,200,100), "regen": (100,255,100), "volatile": (255,100,0), "bounty": (255,220,50)}
            mod_txt = mod_names.get(self.wave_modifier, self.wave_modifier.upper())
            mod_col = mod_colors.get(self.wave_modifier, (200, 200, 200))
            # Cache modifier badge surface (modifier doesn't change mid-wave)
            if not hasattr(self, '_cached_mod_badge') or self._cached_mod_key != self.wave_modifier:
                mod_s = f_small.render(mod_txt, True, mod_col)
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
        pct_s = f_small.render(f"{int(progress * 100)}%", True, (160, 200, 240) if progress < 1.0 else CLR.GREEN)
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
            if not hasattr(self, '_cached_obj_panel_bg') or self._cached_obj_panel_bg.get_size() != (panel_w, panel_h):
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
            if not hasattr(self, '_f_obj_badge'):
                self._f_obj_badge = TF.BODY_MICRO
            pf_s = self._f_obj_badge.render(prefix, True, (0, 0, 0))
            bw = pf_s.get_width() + 10; bh = 15
            pygame.draw.rect(screen, badge_col, (panel_x + 8, panel_y + 7, bw, bh), 0, 3)
            screen.blit(pf_s, (panel_x + 13, panel_y + 8))
            # Objective label — font fallback, never clip
            label_x = panel_x + 8 + bw + 8
            max_lw = panel_x + panel_w - label_x - 10
            if not hasattr(self, '_f_obj_label'):
                self._f_obj_label = f_small
                self._f_obj_label_sm = TF.BODY_XS
                self._f_obj_label_xs = TF.BODY_MICRO
            obj_s = self._f_obj_label.render(obj_label, True, (240, 240, 250))
            if obj_s.get_width() > max_lw:
                obj_s = self._f_obj_label_sm.render(obj_label, True, (240, 240, 250))
            if obj_s.get_width() > max_lw:
                obj_s = self._f_obj_label_xs.render(obj_label, True, (240, 240, 250))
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
                _l1s = self._f_obj_label_xs.render(_line1, True, (240, 240, 250))
                screen.blit(_l1s, (label_x, panel_y + 4))
                if _line2:
                    _l2s = self._f_obj_label_xs.render(_line2, True, (240, 240, 250))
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
                timer_s = f_hud.render(f"{secs}s", True, t_color)
                screen.blit(timer_s, (panel_x + panel_w - timer_s.get_width() - 10, tb_y - 4))
                # Urgency pulse when low — just a bright border, no SRCALPHA overlay
                if pct < 0.25:
                    pygame.draw.rect(screen, (255, 60, 60),
                                     (panel_x, panel_y, panel_w, panel_h), 2, 2)
            # Row 3: Rewards
            rew_y = panel_y + 46
            if not hasattr(self, '_f_obj_rew'):
                self._f_obj_rew = TF.BODY_MICRO
            f_rew = self._f_obj_rew
            cr_s = f_rew.render(f"+{obj['bonus_cr']}cr", True, (255, 220, 80))
            sc_s = f_rew.render(f"+{obj['bonus_scrap']}sc", True, SCRAP_COLOR)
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
                bm_s = f_rew.render(f"BONUS x{self.obj_bonus_mult:.1f}", True, bm_col)
                screen.blit(bm_s, (info_x - bm_s.get_width(), rew_y))
            if self.obj_streak > 0:
                streak_pulse = 0.8 + 0.2 * abs(math.sin(t_now * 0.005))
                st_col = (255, int(150 * streak_pulse), int(30 * streak_pulse))
                st_s = f_rew.render(f"STREAK x{self.obj_streak}", True, st_col)
                screen.blit(st_s, (info_x - st_s.get_width(), rew_y + 16))
            # Perk reward badge on perk-eligible waves
            _is_perk_wave = self.current_wave >= 3 and self.current_wave % 2 == 0
            if _is_perk_wave and not failed:
                _pk_pulse = 0.6 + 0.4 * abs(math.sin(t_now * 0.005))
                _pk_col = (int(100 * _pk_pulse), int(255 * _pk_pulse), int(200 * _pk_pulse))
                _pk_s = f_rew.render("PERK REWARD", True, _pk_col)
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
            if not hasattr(self, '_f_sector'):
                self._f_sector = TF.BODY_XS
            _sec_s = self._f_sector.render(_sector_name, True, _sector_col)
            _sec_a = int(200 * wa_vis)
            _sec_s.set_alpha(_sec_a)
            screen.blit(_sec_s, (wa_cx - _sec_s.get_width() // 2, wa_cy - 36))
            # WAVE X text — large with glow
            if not hasattr(self, '_f_wave_ann'):
                self._f_wave_ann = TF.TITLE_XL
            f_wave_ann = self._f_wave_ann
            wa_txt = f_wave_ann.render(f"WAVE {self.current_wave}", True, CLR.TEXT)
            wa_glow = f_wave_ann.render(f"WAVE {self.current_wave}", True, accent)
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
                if not hasattr(self, '_f_prev'):
                    self._f_prev = TF.BODY_SM
                    self._f_prev_sm = TF.BODY_XS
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
                    boss_s = f_prev.render(f"BOSS: {boss_name.upper()}", True, boss_col)
                    screen.blit(boss_s, (wa_cx - boss_s.get_width() // 2, prev_y))
                    # Boss armor type
                    armor_label = boss_info["armor"]
                    armor_col = {
                        "SHIELDED": SHIELD_COLOR, "ARMORED": EXPLOSIVE_COLOR,
                        "UNARMORED": (200, 200, 200), "SWARM": ELEMENTAL_COLOR
                    }.get(armor_label, CLR.TEXT)
                    arm_txt = f"{armor_label}  -  {boss_info['desc']}"
                    arm_s = f_prev_sm.render(arm_txt, True, armor_col)
                    max_arm_w = WIDTH - 80
                    if arm_s.get_width() > max_arm_w:
                        arm_txt = armor_label
                        arm_s = f_prev_sm.render(arm_txt, True, armor_col)
                    screen.blit(arm_s, (wa_cx - arm_s.get_width() // 2, prev_y + 20))
                else:
                    # Wave type label
                    type_label = wt_info["label"]
                    type_s = f_prev.render(type_label, True, wt_color)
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
                    det_s = f_prev_sm.render(detail_text, True, mod_col)
                    max_det_w = WIDTH - 80
                    if det_s.get_width() > max_det_w:
                        detail_text = f"{self.enemies_to_spawn} hostiles"
                        if self.wave_modifier != "none":
                            mod_label = WAVE_MODIFIERS.get(self.wave_modifier, {}).get("label", "")
                            detail_text = f"{mod_label}  |  {detail_text}"
                        det_s = f_prev_sm.render(detail_text, True, mod_col)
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
                            _prefix_s = f_prev_sm.render("FLEET: ", True, CLR.DIM)
                            _total_w = _prefix_s.get_width()
                            _part_surfs = []
                            for _idx, (_lbl, _col) in enumerate(_fleet_parts):
                                _sep = "  " if _idx < len(_fleet_parts) - 1 else ""
                                _ps = f_prev_sm.render(_lbl + _sep, True, _col)
                                _part_surfs.append(_ps)
                                _total_w += _ps.get_width()
                            _draw_x = _fleet_x - _total_w // 2
                            screen.blit(_prefix_s, (_draw_x, _fleet_y))
                            _draw_x += _prefix_s.get_width()
                            for _ps in _part_surfs:
                                screen.blit(_ps, (_draw_x, _fleet_y))
                                _draw_x += _ps.get_width()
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
            # Core text with multi-layer glow (clamp to screen width)
            if not hasattr(self, '_f_splash'):
                self._f_splash = TF.TITLE_LG
                self._f_splash_sm = TF.TITLE_SM
            f_splash = self._f_splash
            splash_txt = self.obj_splash_text
            test_s = f_splash.render(splash_txt, True, CLR.TEXT)
            if test_s.get_width() > WIDTH - 60:
                f_splash = self._f_splash_sm
            txt_core = f_splash.render(splash_txt, True, CLR.TEXT)
            txt_glow = f_splash.render(splash_txt, True, c)
            if scale > 1.01:
                nw = max(1, int(txt_core.get_width() * scale))
                nh = max(1, int(txt_core.get_height() * scale))
                txt_core = pygame.transform.scale(txt_core, (nw, nh))
                txt_glow = pygame.transform.scale(txt_glow, (nw, nh))
            sp_tx = sp_cx - txt_core.get_width() // 2
            sp_ty = sp_cy - txt_core.get_height() // 2
            # Glow outline (4 directions)
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(txt_glow, (sp_tx + dx, sp_ty + dy))
            screen.blit(txt_core, (sp_tx, sp_ty))
            # Sub-text for reward info (on COMPLETE/PERFECT messages)
            if sp_t > 30 and ("COMPLETE" in self.obj_splash_text or "PERFECT" in self.obj_splash_text):
                sub_alpha = int(vis * 200)
                sub_s = f_small.render("BONUS AWARDED", True, (200, 200, 150))
                sub_x = sp_cx - sub_s.get_width() // 2
                screen.blit(sub_s, (sub_x, sp_cy + txt_core.get_height() // 2 + 8))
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
            if not hasattr(self, '_f_combo'):
                self._f_combo = TF.TITLE_MD
            f_combo = self._f_combo
            combo_str = f"x{self.combo_count}"
            combo_s = f_combo.render(combo_str, True, CLR.TEXT)
            combo_g = f_combo.render(combo_str, True, tc)
            ctx = cb_cx - combo_s.get_width() // 2
            cty = cb_cy - 10
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(combo_g, (ctx + dx, cty + dy))
            screen.blit(combo_s, (ctx, cty))
            # "COMBO" sub-label above
            if not hasattr(self, '_f_combo_lbl'):
                self._f_combo_lbl = TF.BODY_MICRO
            cl_s = self._f_combo_lbl.render("COMBO", True, tc)
            screen.blit(cl_s, (cb_cx - cl_s.get_width() // 2, cty - 16))
            # Tier name (no scale burst — just render directly)
            if self.combo_tier_name:
                if not hasattr(self, '_f_tier'):
                    self._f_tier = TF.BODY_LG
                f_tier = self._f_tier
                tier_s = f_tier.render(self.combo_tier_name, True, tc_bright)
                ttx = cb_cx - tier_s.get_width() // 2
                tty = cb_cy + 20
                screen.blit(tier_s, (ttx, tty))
                # Screen-edge flares for RAMPAGE+ — simple lines instead of SRCALPHA surface
                if self.combo_count >= 8:
                    for edge_x in [0, WIDTH - 1]:
                        pygame.draw.line(screen, tc_dim, (edge_x, HEIGHT // 2 - 40), (edge_x, HEIGHT // 2 + 40), 3)
        # === LEFT STATUS PANEL — Tactical systems readout ===
        lpx, lpy = 8, 48; lpw, lph = 260, 188
        # Panel background — cached once, never refilled
        if not hasattr(self, '_cached_left_panel_bg'):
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
        # === RESEARCH BUFF BADGES — vertical list below left status panel ===
        _rb = getattr(self, '_research_badges', [])
        if _rb:
            if not hasattr(self, '_f_rbadge'):
                self._f_rbadge = TF.BODY_MICRO
            _rb_font = self._f_rbadge
            _rb_y = lpy + lph + 6
            _rb_x = lpx + 4
            _rb_purple = (140, 80, 200)
            for _rb_label, _rb_col in _rb:
                _rb_ts = _rb_font.render(_rb_label, True, (min(255, _rb_col[0]+80), min(255, _rb_col[1]+80), min(255, _rb_col[2]+80)))
                _rb_pw = _rb_ts.get_width() + 12; _rb_ph = 15
                _rb_bg = (_rb_col[0]//8, _rb_col[1]//8, _rb_col[2]//8)
                pygame.draw.rect(screen, _rb_bg, (_rb_x, _rb_y, _rb_pw, _rb_ph), 0, 3)
                pygame.draw.rect(screen, _rb_purple, (_rb_x, _rb_y, 2, _rb_ph), 0)
                screen.blit(_rb_ts, (_rb_x + 6, _rb_y + 1))
                pygame.draw.rect(screen, (_rb_col[0]//3, _rb_col[1]//3, _rb_col[2]//3), (_rb_x, _rb_y, _rb_pw, _rb_ph), 1, 3)
                _rb_y += _rb_ph + 2
        # Run modifier badges
        if self._run_mods:
            if not hasattr(self, '_f_mod_badge'):
                self._f_mod_badge = TF.BODY_MICRO
            _mod_font = self._f_mod_badge
            _mod_y = _rb_y + 4 if _rb else lpy + lph + 6
            _mod_x = lpx + 4
            for _mk in self._run_mods:
                _md = RUN_MODIFIERS.get(_mk, {})
                _ml = _md.get("label", _mk.upper())
                if _mk == "berserker" and self._run_mod_berserker_stacks > 0:
                    _ml += f" x{self._run_mod_berserker_stacks}"
                _mt = _mod_font.render(_ml, True, CLR.ORANGE)
                _mpw = _mt.get_width() + 12; _mph = 15
                pygame.draw.rect(screen, (40, 20, 0), (_mod_x, _mod_y, _mpw, _mph), 0, 3)
                pygame.draw.rect(screen, (200, 120, 30), (_mod_x, _mod_y, 2, _mph), 0)
                screen.blit(_mt, (_mod_x + 6, _mod_y + 1))
                pygame.draw.rect(screen, (100, 60, 15), (_mod_x, _mod_y, _mpw, _mph), 1, 3)
                _mod_y += _mph + 2
        # AUTO-FIRE button is now drawn in bottom HUD next to weapon slots (see below)
        # === PAUSE BUTTON — top-right corner, touchable ===
        _pb_r = self._pause_btn_rect
        if not hasattr(self, '_pb_surf_normal'):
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
            if not hasattr(self, '_cached_mission_panel_bg'):
                self._cached_mission_panel_bg = pygame.Surface((mpw, mph), pygame.SRCALPHA)
            self._cached_mission_panel_bg.fill((6, 8, 16, 180))
            screen.blit(self._cached_mission_panel_bg, (mpx, mpy))
            # Accent bar (gold/orange)
            mission_col = (255, 200, 50)
            pygame.draw.rect(screen, mission_col, (mpx, mpy, mpw, 2))
            pygame.draw.rect(screen, mission_col, (mpx + mpw - 2, mpy, 2, mph))
            # Corner tick
            pygame.draw.line(screen, mission_col, (mpx, mpy), (mpx, mpy + 8), 2)
            # Mission name (truncated to fit)
            if not hasattr(self, '_f_mission'):
                self._f_mission = TF.BODY_XS
            f_ms = self._f_mission
            m_name = md.get("name", "MISSION")
            mn_s = f_ms.render(m_name, True, (255, 220, 100))
            max_name_w = mpw - 16
            if mn_s.get_width() > max_name_w:
                screen.blit(mn_s, (mpx + 8, mpy + 6), pygame.Rect(0, 0, max_name_w, mn_s.get_height()))
            else:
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
            ps = f_ms.render(prog_txt, True, (210, 215, 230))
            max_prog_w = mpw - 16
            if ps.get_width() > max_prog_w:
                screen.blit(ps, (mpx + 8, mpy + 24), pygame.Rect(0, 0, max_prog_w, ps.get_height()))
            else:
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
            # Description (truncated)
            desc = md.get("desc", "")
            if desc:
                ds = self._f_obj_rew.render(desc, True, CLR.DIM) if hasattr(self, '_f_obj_rew') else f_ms.render(desc, True, CLR.DIM)
                max_dw = mpw - 16
                if ds.get_width() > max_dw:
                    screen.blit(ds, (mpx + 8, mpy + 56), pygame.Rect(0, 0, max_dw, ds.get_height()))
                else:
                    screen.blit(ds, (mpx + 8, mpy + 56))
            # Panel border
            pygame.draw.rect(screen, (60, 50, 20), (mpx, mpy, mpw, mph), 1, 2)
        # (Research summary moved to bottom HUD bar)
        # Power boost indicator — pulsing, below left HUD panel
        if self.power_boost_timer > 0:
            pulse = abs(math.sin(_ft * 0.008))
            pb_col = (255, int(200+55*pulse), int(50+50*pulse))
            pb_txt = f"PWR x2 {self.power_boost_timer // FPS}s"
            pb_s = f_hud.render(pb_txt, True, pb_col)
            screen.blit(pb_s, (20, 244))
        # === BOTTOM HUD BAR — Full layout: synergy | items+shield+devices | weapons | research | resources ===
        bot_h = 80
        if not hasattr(self, '_bot_bar') or self._bot_bar.get_height() != bot_h:
            self._bot_bar = pygame.Surface((WIDTH, bot_h), pygame.SRCALPHA)
            self._bot_bar.fill((6, 8, 14, 170))
        screen.blit(self._bot_bar, (0, HEIGHT - bot_h))
        # Top accent line
        pygame.draw.line(screen, (50, 80, 120), (0, HEIGHT - bot_h), (WIDTH, HEIGHT - bot_h), 1)
        pygame.draw.line(screen, (30, 50, 75), (0, HEIGHT - bot_h + 1), (WIDTH, HEIGHT - bot_h + 1), 1)
        if not hasattr(self, '_f_wep_name'):
            self._f_wep_name = TF.BODY_XS
        f_wn = self._f_wep_name
        if not hasattr(self, '_f_mod'):
            self._f_mod = TF.BODY_MICRO
        f_mod = self._f_mod
        # === WEAPON SLOTS — center ===
        loadout = self.gameplay_loadout
        num_slots = len(loadout)
        w_id = loadout[min(self.current_slot, num_slots - 1)]
        w_data = WEAPONS.get(w_id, WEAPONS[1])
        slot_w = min(140, (WIDTH - 600) // max(num_slots, 1) - 8); slot_gap = 6
        slot_h = 36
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
            ns = f_small.render(str(si + 1), True, num_col)
            screen.blit(ns, (sx + 5, slot_y + 3))
            wname = s_wd.get("short", s_wd["name"])
            _name_area_w = slot_w - 22 - 36
            # Font fallback to fit weapon name without clipping
            ws = f_wn.render(wname, True, name_col)
            if ws.get_width() > _name_area_w and _name_area_w > 0:
                ws = f_mod.render(wname, True, name_col)
            screen.blit(ws, (sx + 22, slot_y + 4))
            if si == 0:
                ammo_txt = "INF"; ammo_col = (80, 90, 110) if not is_active else (wc[0]//2, wc[1]//2, wc[2]//2)
            else:
                ammo_val = self.ammo.get(si, 0); ammo_txt = str(ammo_val)
                ammo_col = (255, 70, 70) if ammo_val < 10 else (name_col if not is_active else wc_bright)
            as_ = f_wn.render(ammo_txt, True, ammo_col)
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
            _ab_ns = f_mod.render(_ab_name, True, _ab_txt_col)
            _ab_val_str = f"x{_ab_val}" if isinstance(_ab_val, int) else str(_ab_val)
            _ab_val_col = _ab_col if _ab_on else (CLR.GREEN if _ab_val == "RDY" else (180, 200, 230) if _ab_has else (70, 80, 95))
            _ab_vs = f_mod.render(_ab_val_str, True, _ab_val_col) if _ab_val else None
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
                _ab_pulse = abs(math.sin(_ft * 0.008))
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
                _tb_pct = min(1.0, self.shield_timer / max(1, int(300 * getattr(self, '_shield_dur_mult', 1.0))))
                _tb_w = _ab_w - 6
                pygame.draw.rect(screen, (15, 18, 26), (_abtn_bx + 3, _abtn_y + _abtn_h - 4, _tb_w, 3), 0, 1)
                pygame.draw.rect(screen, _ab_col, (_abtn_bx + 3, _abtn_y + _abtn_h - 4, int(_tb_w * _tb_pct), 3), 0, 1)
            elif _ab_on and "PWR" in _ab_name:
                _tb_pct = min(1.0, self.power_boost_timer / 600)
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
        _af_lbl_s = f_mod.render("AUTO", True, _af_col)
        _af_sts_s = f_mod.render(_af_status, True, CLR.GREEN if _af_on else (70, 80, 95))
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
        _dn_s = f_mod.render("DASH", True, _dash_txt)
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
        # === LEFT SECTION: SYNERGY + DEVICES ===
        _left_x = 10; _left_y = HEIGHT - bot_h + 4
        _left_max = _dash_x - 14
        # -- SYNERGY mods (top row, compact) --
        active_mods = self.active_synergies
        if active_mods:
            syn_colors = {"Overclock": (50,200,255), "Heavy Caliber": (255,140,50), "Vampirism": (180,0,60),
                           "Splitter": KINETIC_COLOR, "Chain Lightning": ENERGY_COLOR, "Shrapnel": EXPLOSIVE_COLOR,
                           "Thermite": ELEMENTAL_COLOR, "Nanobots": (100,255,100), "Engine Trail": (255,200,50),
                           "Last Stand": (255,255,100)}
            _syn_lbl = f_mod.render("SYNERGY", True, (140, 100, 180))
            screen.blit(_syn_lbl, (_left_x, _left_y))
            _sx = _left_x + _syn_lbl.get_width() + 6
            for mod_name in active_mods:
                mc = syn_colors.get(mod_name, (180,180,200))
                bright = (min(255, mc[0]+60), min(255, mc[1]+60), min(255, mc[2]+60))
                short_name = mod_name[:10].upper()
                ms = f_mod.render(short_name, True, bright)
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
                       "Neutron Hull": (80, 200, 80)}
        if _devices:
            _dev_lbl = f_mod.render("DEVICES", True, (120, 180, 140))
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
                _ds = f_mod.render(_dshort, True, _dc_br)
                screen.blit(_ds, (_act_x + 4, _act_y + 3))
                # Active indicator (always on for passive devices)
                pygame.draw.circle(screen, _dc, (_act_x + _dw - 8, _act_y + 8), 3)
                pygame.draw.rect(screen, (_dc[0]//3, _dc[1]//3, _dc[2]//3), (_act_x, _act_y, _dw, _act_h), 1, 3)
                _act_x += _dw + 3
        # Items now shown as action buttons right of weapon slots (no separate left-section rendering)
        # === RIGHT SECTION: RESOURCES ===
        # -- RESOURCES (far right, stacked) --
        res_x = WIDTH - 12; res_y = HEIGHT - bot_h + 8
        sd = self.app.save_data
        res_items = [
            (sd.get("credits", 0), "Credits", (255, 220, 80)),
            (sd.get("scraps", 0), "Scraps", SCRAP_COLOR),
            (sd.get("data_cores", 0), "Cores", DATA_CORE_COLOR),
        ]
        for val, name, col in res_items:
            txt = f"{name}: {val}"
            rs = f_wn.render(txt, True, col)
            screen.blit(rs, (res_x - rs.get_width(), res_y))
            res_y += 16
        # === WAVE CLEAR - Simplified sweep (2 seconds only) ===
        if self.wave_phase == "explore" and self.wave_clear_timer > 0:
            wc_cx, wc_cy = WIDTH // 2, HEIGHT // 2 - 50
            if not hasattr(self, '_wc_font'):
                self._wc_font = TF.TITLE_LG
                self._wc_text_white = self._wc_font.render("WAVE CLEAR!", True, CLR.TEXT)
            # Horizontal accent lines (direct draws, no SRCALPHA)
            _wc_half = int(WIDTH * 0.25)
            _wc_dim = (20, 80, 30)
            pygame.draw.line(screen, _wc_dim, (wc_cx - _wc_half, wc_cy - 22), (wc_cx + _wc_half, wc_cy - 22), 1)
            pygame.draw.line(screen, _wc_dim, (wc_cx - _wc_half, wc_cy + 22), (wc_cx + _wc_half, wc_cy + 22), 1)
            pygame.draw.line(screen, (40, 160, 60), (wc_cx - _wc_half, wc_cy), (wc_cx + _wc_half, wc_cy), 2)
            # Core text with glow
            wc_g = self._wc_font.render("WAVE CLEAR!", True, (100, 255, 100))
            wtx = wc_cx - self._wc_text_white.get_width() // 2
            wty = wc_cy - self._wc_text_white.get_height() // 2
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(wc_g, (wtx + dx, wty + dy))
            screen.blit(self._wc_text_white, (wtx, wty))
        # Pause overlay - enhanced with game context
        if self.paused:
            if not hasattr(self, '_cached_pause_overlay'):
                self._cached_pause_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            self._cached_pause_overlay.fill((0,0,0,0))
            overlay = self._cached_pause_overlay
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))
            if not hasattr(self, '_f_pause'):
                self._f_pause = TF.TITLE_XL
                self._f_h = TF.TITLE_SM
                self._f_b = TF.BODY_MD
                self._f_s = TF.BODY_SM
                self._f_xs = TF.BODY_XS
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
            p_s = f_pause.render("PAUSED", True, CLR.CYAN)
            screen.blit(p_s, (WIDTH // 2 - p_s.get_width() // 2, py + 14))
            pygame.draw.line(screen, CLR.CYAN, (px + 30, py + 62), (px + pw - 30, py + 62), 1)
            # --- Left column: Mission Status ---
            lx = px + 30; col_w = (pw - 80) // 2
            ry = py + 74
            screen.blit(f_b.render("MISSION STATUS", True, CLR.TEXT), (lx, ry)); ry += 28
            chassis_name = self.app.save_data["current_chassis"]
            chassis_col = CHASSIS[chassis_name]["color"]
            status_items = [
                ("Wave", str(self.current_wave), CLR.CYAN),
                ("Score", f"{self.score:,}", (50, 255, 255)),
                ("Hull", f"{self.current_health}/{self.max_health}", HEALTH_COLOR if self.current_health > 1 else (255, 60, 60)),
                ("Chassis", chassis_name, chassis_col),
                ("Difficulty", {0.5:"RECON",1.0:"STRIKE",1.5:"OVERKILL"}.get(self.diff_mult,"CUSTOM"), CLR.TEXT),
            ]
            if self.shield_timer > 0:
                status_items.append(("Shield", "ACTIVE", SHIELD_COLOR))
            if self.ult_active_timer > 0:
                status_items.append(("Ultimate", "ACTIVE", ULT_COLOR))
            elif self.ult_meter >= self.max_ult:
                status_items.append(("Ultimate", "READY", ULT_COLOR))
            for label, val, col in status_items:
                screen.blit(f_s.render(label, True, CLR.DIM), (lx, ry))
                lbl_w = f_s.size(label)[0] + 8
                val_max = col_w - lbl_w
                _vf = f_s
                if _vf.size(val)[0] > val_max:
                    _vf = f_xs  # Fallback to smaller font
                vs = _vf.render(val, True, col)
                screen.blit(vs, (lx + col_w - vs.get_width(), ry))
                ry += 22
            # --- Right column: Loadout ---
            rx_col = px + pw // 2 + 10
            ry2 = py + 74
            screen.blit(f_b.render("LOADOUT", True, CLR.TEXT), (rx_col, ry2)); ry2 += 28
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
                screen.blit(f_s.render(w_txt, True, wc), (rx_col, ry2))
                ry2 += 20
            ry2 += 6
            # Active synergies
            if self.active_synergies:
                screen.blit(f_xs.render("MODS:", True, CLR.DIM), (rx_col, ry2)); ry2 += 18
                max_syn_w = px + pw - rx_col - 30
                for sname in self.active_synergies[:4]:
                    s_txt = f"  {sname}"
                    _sf = f_xs
                    if _sf.size(s_txt)[0] > max_syn_w:
                        if not hasattr(self, '_f_pause_sm'):
                            self._f_pause_sm = TF.BODY_MICRO
                        _sf = self._f_pause_sm
                    screen.blit(_sf.render(s_txt, True, CLR.GREEN), (rx_col, ry2)); ry2 += 16
                ry2 += 4
            # Equipped devices
            if self.equipped_devices:
                screen.blit(f_xs.render("DEVICES:", True, CLR.DIM), (rx_col, ry2)); ry2 += 18
                for dname in self.equipped_devices[:3]:
                    d_txt = f"  {dname}"
                    _df = f_xs
                    if _df.size(d_txt)[0] > max_syn_w:
                        if not hasattr(self, '_f_pause_sm'):
                            self._f_pause_sm = TF.BODY_MICRO
                        _df = self._f_pause_sm
                    screen.blit(_df.render(d_txt, True, CLR.BLUE), (rx_col, ry2)); ry2 += 16
            # --- Combat stats this run ---
            stat_y = py + 370
            pygame.draw.line(screen, CLR.BORDER, (lx, stat_y), (px + pw - 30, stat_y), 1)
            screen.blit(f_b.render("RUN STATS", True, CLR.TEXT), (lx, stat_y + 6))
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
                screen.blit(f_xs.render(label, True, CLR.DIM), (sx, stat_y + 30))
                _stat_vf = f_b
                val_s = _stat_vf.render(val, True, col)
                if val_s.get_width() > stat_col_w - 8:
                    _stat_vf = f_s  # Fallback to smaller font
                    val_s = _stat_vf.render(val, True, col)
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
            rs = f_b.render("RESUME", True, CLR.GREEN)
            screen.blit(rs, (rbx + btn_w // 2 - rs.get_width() // 2, btn_y + 8))
            # Quit (clickable)
            qbx = WIDTH // 2 + 15
            self._quit_btn_rect = pygame.Rect(qbx, btn_y, btn_w, btn_h)
            pygame.draw.rect(screen, (70, 30, 30), (qbx, btn_y, btn_w, btn_h), 0, 5)
            pygame.draw.rect(screen, CLR.RED, (qbx, btn_y, btn_w, btn_h), 2, 5)
            qs = f_b.render("QUIT TO MENU", True, CLR.RED)
            screen.blit(qs, (qbx + btn_w // 2 - qs.get_width() // 2, btn_y + 8))
            # Controls button (centered below main buttons)
            _cb_w, _cb_h = 200, 32
            _cb_x = WIDTH // 2 - _cb_w // 2
            _cb_y = btn_y + btn_h + 14
            self._controls_btn_rect = pygame.Rect(_cb_x, _cb_y, _cb_w, _cb_h)
            pygame.draw.rect(screen, (20, 35, 50), (_cb_x, _cb_y, _cb_w, _cb_h), 0, 5)
            pygame.draw.rect(screen, CLR.CYAN, (_cb_x, _cb_y, _cb_w, _cb_h), 1, 5)
            _cb_s = f_s.render("CONTROLS", True, CLR.CYAN)
            screen.blit(_cb_s, (_cb_x + _cb_w // 2 - _cb_s.get_width() // 2, _cb_y + 6))
            # Footer (below controls button)
            _ftr_s = f_xs.render("[F11] Fullscreen   [ESC] Resume", True, CLR.DIM)
            screen.blit(_ftr_s, (WIDTH // 2 - _ftr_s.get_width() // 2, _cb_y + _cb_h + 8))
            # === CONTROLS OVERLAY ===
            if self._show_controls:
                # Full opaque overlay to completely cover pause screen
                if not hasattr(self, '_ctrl_overlay'):
                    self._ctrl_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                self._ctrl_overlay.fill((0, 0, 0, 230))
                screen.blit(self._ctrl_overlay, (0, 0))
                # Panel — large enough for all content
                _cp_w = int(WIDTH * 0.56)  # ~1075px at 1920
                _cp_h = int(HEIGHT * 0.65)  # ~700px at 1080
                _cp_x = WIDTH // 2 - _cp_w // 2
                _cp_y = HEIGHT // 2 - _cp_h // 2
                t_draw_panel(screen, pygame.Rect(_cp_x, _cp_y, _cp_w, _cp_h))
                # Title
                _ct_s = f_h.render("CONTROLS", True, CLR.CYAN)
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
                _sec_s = f_s.render("MOVEMENT & COMBAT", True, CLR.GOLD)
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
                    _cks = f_xs.render(_ck, True, CLR.CYAN)
                    _cas = f_xs.render(_ca, True, CLR.TEXT)
                    screen.blit(_cks, (_cl_x, _cy))
                    screen.blit(_cas, (_cl_x + _key_w, _cy))
                    _cy += _row_h
                # --- Right column: Items & Abilities ---
                _cy2 = _cp_y + 72
                _sec2_s = f_s.render("ITEMS & ABILITIES", True, CLR.GOLD)
                screen.blit(_sec2_s, (_cr_x, _cy2)); _cy2 += _row_h + 6
                _right_controls = [
                    ("Q", "Shield Charge"),
                    ("E", "HP Ration"),
                    ("R", "Ammo Refill"),
                    ("T", "Power Surge"),
                    ("Y", "Ultimate"),
                ]
                for _ck, _ca in _right_controls:
                    _cks = f_xs.render(_ck, True, CLR.CYAN)
                    _cas = f_xs.render(_ca, True, CLR.TEXT)
                    screen.blit(_cks, (_cr_x, _cy2))
                    screen.blit(_cas, (_cr_x + _key_w, _cy2))
                    _cy2 += _row_h
                # Legacy keys subsection
                _cy2 += 12
                _leg_s = f_xs.render("LEGACY KEYS", True, CLR.DIM)
                screen.blit(_leg_s, (_cr_x, _cy2)); _cy2 += _row_h
                _legacy_controls = [
                    ("F1", "HP Ration"),
                    ("F2", "Shield"),
                    ("F3", "Ammo Refill"),
                    ("F4", "Power Surge"),
                ]
                for _ck, _ca in _legacy_controls:
                    _cks = f_xs.render(_ck, True, (80, 100, 130))
                    _cas = f_xs.render(_ca, True, CLR.DIM)
                    screen.blit(_cks, (_cr_x, _cy2))
                    screen.blit(_cas, (_cr_x + _key_w, _cy2))
                    _cy2 += _row_h
                # Clickable buttons note
                _cy2 += 14
                _note_s = f_xs.render("All abilities also have clickable HUD buttons", True, CLR.DIM)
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
                _bk_s = f_b.render("BACK", True, CLR.CYAN)
                screen.blit(_bk_s, (_bk_x + _bk_w // 2 - _bk_s.get_width() // 2, _bk_y + 8))
                # Footer hint
                _fh_s = f_xs.render("Press ESC to go back", True, CLR.DIM)
                screen.blit(_fh_s, (WIDTH // 2 - _fh_s.get_width() // 2, _bk_y + _bk_h + 6))
        # === CURSE SELECTION OVERLAY ===
        if self.curse_selection_active and self.curse_options:
            if not hasattr(self, '_curse_overlay'):
                self._curse_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            self._curse_overlay.fill((0, 0, 0, 180))
            screen.blit(self._curse_overlay, (0, 0))
            _cf_title = TF.TITLE_MD
            _cf_body = TF.BODY_SM
            _cf_hint = TF.BODY_XS
            _t_s = _cf_title.render("CHOOSE A CURSE", True, (255, 100, 100))
            screen.blit(_t_s, (WIDTH // 2 - _t_s.get_width() // 2, HEIGHT // 2 - 160))
            _sub = _cf_hint.render("Risk vs Reward - or press [3] / ESC to skip", True, CLR.DIM)
            screen.blit(_sub, (WIDTH // 2 - _sub.get_width() // 2, HEIGHT // 2 - 130))
            _card_w, _card_h = 380, 200
            _total_w = len(self.curse_options) * _card_w + (len(self.curse_options) - 1) * 40
            _start_x = WIDTH // 2 - _total_w // 2
            _cy = HEIGHT // 2 - _card_h // 2
            for i, ck in enumerate(self.curse_options):
                _cd = WAVE_CURSES[ck]
                _cx = _start_x + i * (_card_w + 40)
                pygame.draw.rect(screen, (30, 10, 10), (_cx, _cy, _card_w, _card_h), 0, 8)
                pygame.draw.rect(screen, (255, 80, 80), (_cx, _cy, _card_w, 3), 0)
                pygame.draw.rect(screen, (180, 60, 60), (_cx, _cy, _card_w, _card_h), 2, 8)
                _nm = _cf_body.render(_cd["name"], True, (255, 150, 150))
                screen.blit(_nm, (_cx + _card_w // 2 - _nm.get_width() // 2, _cy + 20))
                _desc = _cf_hint.render(_cd["desc"], True, CLR.TEXT)
                screen.blit(_desc, (_cx + _card_w // 2 - _desc.get_width() // 2, _cy + 60))
                pygame.draw.line(screen, (100, 50, 50), (_cx + 30, _cy + 100), (_cx + _card_w - 30, _cy + 100), 1)
                _rw = _cf_hint.render(f"Reward: {_cd['reward']}", True, (100, 255, 150))
                screen.blit(_rw, (_cx + _card_w // 2 - _rw.get_width() // 2, _cy + 115))
                _key = _cf_hint.render(f"[{i + 1}]", True, (255, 200, 100))
                screen.blit(_key, (_cx + _card_w // 2 - _key.get_width() // 2, _cy + _card_h - 35))
            _skip_x, _skip_y = WIDTH // 2 - 60, HEIGHT // 2 + 140
            pygame.draw.rect(screen, (30, 30, 40), (_skip_x, _skip_y, 120, 40), 0, 6)
            pygame.draw.rect(screen, CLR.DIM, (_skip_x, _skip_y, 120, 40), 1, 6)
            _sk = _cf_hint.render("SKIP [3]", True, CLR.DIM)
            screen.blit(_sk, (_skip_x + 60 - _sk.get_width() // 2, _skip_y + 10))
        # === PIRATE NEGOTIATION OVERLAY ===
        if self._pirate_negotiate_active and self._pirate_negotiate_options:
            if not hasattr(self, '_pirate_overlay'):
                self._pirate_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            self._pirate_overlay.fill((0, 0, 0, 180))
            screen.blit(self._pirate_overlay, (0, 0))
            _pn_title = TF.TITLE_MD
            _pn_body = TF.BODY_SM
            _pn_hint = TF.BODY_XS
            _pn_t = _pn_title.render("PIRATE ENCOUNTER", True, (255, 120, 80))
            screen.blit(_pn_t, (WIDTH // 2 - _pn_t.get_width() // 2, HEIGHT // 2 - 160))
            _pn_sub = _pn_hint.render("A pirate marauder demands tribute - choose your response [1] [2] [3]", True, CLR.DIM)
            screen.blit(_pn_sub, (WIDTH // 2 - _pn_sub.get_width() // 2, HEIGHT // 2 - 130))
            _pn_card_w, _pn_card_h = 350, 140
            _pn_total = 3 * _pn_card_w + 2 * 20
            _pn_sx = WIDTH // 2 - _pn_total // 2
            _pn_cy = HEIGHT // 2 - _pn_card_h // 2 + 30
            for _pn_i, _pn_opt in enumerate(self._pirate_negotiate_options):
                _pn_cx = _pn_sx + _pn_i * (_pn_card_w + 20)
                _pn_col = _pn_opt["color"]
                pygame.draw.rect(screen, (15, 10, 20), (_pn_cx, _pn_cy, _pn_card_w, _pn_card_h), 0, 8)
                pygame.draw.rect(screen, _pn_col, (_pn_cx, _pn_cy, _pn_card_w, 3), 0)
                pygame.draw.rect(screen, _pn_col, (_pn_cx, _pn_cy, _pn_card_w, _pn_card_h), 2, 8)
                _pn_lbl = _pn_body.render(_pn_opt["label"], True, _pn_col)
                screen.blit(_pn_lbl, (_pn_cx + _pn_card_w // 2 - _pn_lbl.get_width() // 2, _pn_cy + 15))
                _pn_desc = _pn_hint.render(_pn_opt["desc"], True, CLR.TEXT)
                screen.blit(_pn_desc, (_pn_cx + _pn_card_w // 2 - _pn_desc.get_width() // 2, _pn_cy + 50))
                _pn_det = _pn_hint.render(_pn_opt["detail"], True, CLR.DIM)
                screen.blit(_pn_det, (_pn_cx + _pn_card_w // 2 - _pn_det.get_width() // 2, _pn_cy + 75))
                _pn_key = _pn_hint.render(f"[{_pn_i + 1}]", True, (255, 200, 100))
                screen.blit(_pn_key, (_pn_cx + _pn_card_w // 2 - _pn_key.get_width() // 2, _pn_cy + _pn_card_h - 30))
        # === PERK SELECTION OVERLAY ===
        if self.perk_selection_active and self.perk_options:
            if not hasattr(self, '_perk_overlay'):
                self._perk_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            self._perk_overlay.fill((0, 0, 0, 180))
            screen.blit(self._perk_overlay, (0, 0))
            _pf_title = TF.TITLE_MD
            _pf_body = TF.BODY_SM
            _pf_hint = TF.BODY_XS
            _pf_desc_font = TF.BODY_MICRO
            _wrap = self.app.ui.wrap_text
            _t_s = _pf_title.render("CHOOSE A PERK", True, (100, 255, 200))
            screen.blit(_t_s, (WIDTH // 2 - _t_s.get_width() // 2, HEIGHT // 2 - 160))
            _sub = _pf_hint.render("Select exactly ONE perk below. Press [1] [2] [3] or click a card. [ESC] to skip.", True, CLR.DIM)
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
                _icon = _pf_title.render(_pd["icon"], True, (100, 255, 200))
                screen.blit(_icon, (_cx + _card_w // 2 - _icon.get_width() // 2, _cy + 12))
                # Name — use smaller font if it doesn't fit
                _nm_font = _pf_body if _pf_body.size(_pd["name"])[0] <= _desc_max_w else _pf_hint
                _nm = _nm_font.render(_pd["name"], True, CLR.TEXT)
                screen.blit(_nm, (_cx + _card_w // 2 - _nm.get_width() // 2, _cy + 58))
                # Description — word-wrapped
                _desc_lines = _wrap(_pf_desc_font, _pd["desc"], _desc_max_w)
                _dy = _cy + 90
                for _dl in _desc_lines[:3]:
                    _ds = _pf_desc_font.render(_dl, True, CLR.DIM)
                    screen.blit(_ds, (_cx + _card_w // 2 - _ds.get_width() // 2, _dy))
                    _dy += _pf_desc_font.get_height() + 2
                # Key hint
                _key = _pf_hint.render(f"[{i + 1}]", True, (255, 200, 100))
                screen.blit(_key, (_cx + _card_w // 2 - _key.get_width() // 2, _cy + _card_h - 30))
                screen.set_clip(_prev_clip)
            # Skip button
            _skip_x, _skip_y = WIDTH // 2 - 60, _cy + _card_h + 16
            _skip_r = pygame.Rect(_skip_x, _skip_y, 120, 36)
            pygame.draw.rect(screen, (20, 20, 20), _skip_r, 0, 6)
            pygame.draw.rect(screen, CLR.DIM, _skip_r, 1, 6)
            _sk_t = _pf_hint.render("[ESC] Skip", True, CLR.DIM)
            screen.blit(_sk_t, (_skip_r.centerx - _sk_t.get_width() // 2, _skip_r.centery - _sk_t.get_height() // 2))
        # === ACTIVE CURSE BADGE (top-right HUD) ===
        if self.active_curse and self.wave_phase == "combat":
            _cb_f = TF.BODY_XS
            _cb_name = self.active_curse["name"]
            _cb_reward = self.active_curse["reward"]
            _cb_s = _cb_f.render(f"CURSE: {_cb_name}", True, (255, 120, 120))
            _cb_r = _cb_f.render(_cb_reward, True, (120, 255, 150))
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
                _rp_s = _pb_f.render(_rp_txt, True, (100, 255, 200))
                _rp_w = _rp_s.get_width() + 12
                pygame.draw.rect(screen, (10, 30, 20), (6, _pb_y, _rp_w, 18), 0, 3)
                pygame.draw.rect(screen, (60, 180, 120), (6, _pb_y, _rp_w, 18), 1, 3)
                screen.blit(_rp_s, (12, _pb_y + 1))
                _pb_y += 22
