"""
Test Arena - Debug sandbox for testing all gameplay elements.
Inherits from PlayingState to reuse full combat mechanics.
Access from main menu via [T] key or TEST ARENA button.
"""
import pygame
import random
import math
from settings import *
from enemies import Enemy, Boss, Asteroid, Pickup, CelestialDrop
from playing_state import PlayingState
from enemy_ai import EnemyAISystem, SimulatedPlayer
from ui_theme import CLR, FONT as TF, Layout as TL


# --- Test Arena Constants ---
_TA_PANEL_W_FRAC = 0.18          # debug panel width fraction
_TA_PANEL_ALPHA = 200            # panel background alpha
_TA_ITEM_H = 30                  # menu item height (compact to fit AI section)
_TA_SECTION_GAP = 8              # gap between sections
_TA_GOD_COLOR = (80, 255, 80)    # god mode indicator color
_TA_SPAWN_COLOR = (255, 200, 80) # spawn action color
_TA_INFO_COLOR = (120, 180, 255) # info text color
_TA_TRAIN_COLOR = (255, 120, 40) # AI training mode accent
_TA_AI_MODE_KEYS = ["OFF", "ADAPTIVE", "EVOLVED", "APEX"]


class TestArenaState(PlayingState):
    """Debug sandbox: full combat with a spawn menu panel."""

    def enter(self, diff=1.0, start_wave=1):
        super().enter(diff=diff, start_wave=start_wave)
        # --- Test Arena flags ---
        self._ta_god_mode = True
        self._ta_infinite_ammo = True
        self._ta_panel_open = True
        self._ta_freeze_ai = False
        self._ta_spawn_cursor = 0
        self._ta_boss_cursor = 0
        self._ta_enemy_cursor = 0
        # --- AI Training Mode ---
        self._ta_train_active = False
        self._ta_train_pattern_idx = 0     # index into AI_TRAIN_PATTERNS
        self._ta_train_speed_idx = 0       # index into AI_TRAIN_SPEEDS
        self._ta_train_ai_mode_idx = 1     # index into _TA_AI_MODE_KEYS (default ADAPTIVE)
        self._ta_sim_player = SimulatedPlayer("CIRCLE")
        self._ta_train_total_iters = 0
        self._ta_train_total_hits = 0
        self._ta_train_total_near = 0
        self._ta_train_total_miss = 0
        self._ta_train_hit_rate = 0.0      # rolling average
        self._ta_train_iters_per_sec = 0.0
        self._ta_train_last_tick = 0
        self._ta_train_last_count = 0
        self._ta_train_overlay_surf = None
        # Skip wave announcements
        self.wave_announce_timer = 0
        self.obj_splash_timer = 0
        # Build spawn lists (exclude pirate variants from normal enemy list)
        self._ta_enemy_keys = sorted(
            [k for k in ENEMY_TYPES.keys() if k not in PIRATE_VARIANTS],
            key=lambda k: (ENEMY_TYPES[k]["tier"], ENEMY_TYPES[k]["unlock_wave"])
        )
        self._ta_boss_keys = sorted(BOSS_TYPES.keys(), key=lambda k: BOSS_TYPES[k]["wave"])
        # Action menu items
        self._ta_actions = [
            {"label": "SPAWN ENEMY", "key": "spawn_enemy", "color": _TA_SPAWN_COLOR},
            {"label": "SPAWN TIER 1", "key": "spawn_tier_1", "color": (180, 255, 180)},
            {"label": "SPAWN TIER 2", "key": "spawn_tier_2", "color": (180, 220, 255)},
            {"label": "SPAWN TIER 3", "key": "spawn_tier_3", "color": (255, 220, 180)},
            {"label": "SPAWN TIER 4", "key": "spawn_tier_4", "color": (255, 180, 255)},
            {"label": "SPAWN TIER 5", "key": "spawn_tier_5", "color": (255, 255, 180)},
            {"label": "SPAWN PIRATE", "key": "spawn_pirate", "color": (255, 80, 80)},
            {"label": "SPAWN BOSS", "key": "spawn_boss", "color": (200, 80, 255)},
            {"label": "SPAWN ASTEROIDS", "key": "spawn_asteroids", "color": (180, 160, 120)},
            {"label": "SPAWN PICKUPS", "key": "spawn_pickups", "color": (80, 255, 150)},
            {"label": "CLEAR ENEMIES", "key": "clear_enemies", "color": (255, 120, 120)},
            {"label": "CLEAR ALL", "key": "clear_all", "color": (255, 80, 80)},
            {"label": "WAVE +5", "key": "wave_up", "color": _TA_INFO_COLOR},
            {"label": "GIVE RESOURCES", "key": "give_resources", "color": CLR.GOLD},
            {"label": "GOD MODE: ON", "key": "toggle_god", "color": _TA_GOD_COLOR},
            {"label": "INF AMMO: ON", "key": "toggle_ammo", "color": _TA_GOD_COLOR},
            {"label": "FREEZE AI: OFF", "key": "toggle_freeze", "color": (180, 180, 180)},
            {"label": "AI MODE: ADAPTIVE", "key": "cycle_ai_mode", "color": (80, 200, 255)},
            {"label": "AI TRAIN: OFF", "key": "toggle_train", "color": _TA_TRAIN_COLOR},
            {"label": "PATTERN: CIRCLE", "key": "cycle_pattern", "color": (100, 200, 255)},
            {"label": "SPEED: 1x", "key": "cycle_speed", "color": _TA_TRAIN_COLOR},
            {"label": "RESET AI", "key": "reset_ai", "color": (255, 80, 80)},
            {"label": "EXIT ARENA", "key": "exit", "color": CLR.RED},
        ]
        self._ta_action_rects = []  # populated in draw
        self._ta_log = []  # event log entries
        self._ta_log_max = 8
        # Cached surfaces
        self._ta_panel_surf = None
        self._ta_panel_w = 0
        # Ensure player doesn't die instantly
        self.current_health = self.max_health
        # Log entry
        self._ta_add_log("TEST ARENA ACTIVE", _TA_GOD_COLOR)
        self._ta_add_log("TAB to toggle panel", CLR.DIM)

    def _ta_add_log(self, text, color=CLR.TEXT):
        self._ta_log.append({"text": text, "color": color, "life": 300})
        if len(self._ta_log) > self._ta_log_max:
            self._ta_log.pop(0)

    # ------------------------------------------------------------------
    #  Spawn helpers
    # ------------------------------------------------------------------
    def _ta_spawn_enemy(self, enemy_type=None):
        """Spawn a single enemy of given type (or cycle through list)."""
        if enemy_type is None:
            enemy_type = self._ta_enemy_keys[self._ta_enemy_cursor % len(self._ta_enemy_keys)]
            self._ta_enemy_cursor = (self._ta_enemy_cursor + 1) % len(self._ta_enemy_keys)
        _sx = random.randint(200, WIDTH - 200)
        _sy = random.randint(50, 200)
        _e = Enemy((_sx, _sy), self.diff_mult, self.current_wave, enemy_type=enemy_type)
        self.enemies.append(_e)
        _name = ENEMY_TYPES.get(enemy_type, {}).get("name", enemy_type)
        self._ta_add_log(f"Spawned: {_name}", _TA_SPAWN_COLOR)

    def _ta_spawn_tier(self, tier):
        """Spawn one of every enemy in the given tier."""
        _tier_keys = [k for k in self._ta_enemy_keys if ENEMY_TYPES[k]["tier"] == tier]
        if not _tier_keys:
            self._ta_add_log(f"No enemies in tier {tier}", CLR.RED)
            return
        _spacing = max(60, (WIDTH - 200) // max(1, len(_tier_keys)))
        for _i, _ek in enumerate(_tier_keys):
            _sx = 100 + _i * _spacing
            _sy = random.randint(50, 180)
            _e = Enemy((_sx, _sy), self.diff_mult, self.current_wave, enemy_type=_ek)
            self.enemies.append(_e)
        self._ta_add_log(f"Spawned Tier {tier}: {len(_tier_keys)} enemies", (180, 255, 180))

    def _ta_spawn_pirate(self):
        """Spawn a random pirate variant (no negotiation, unlimited count)."""
        _pv_idx = random.randint(0, len(PIRATE_VARIANTS) - 1)
        _pv_key = PIRATE_VARIANTS[_pv_idx]
        _sx = random.randint(200, WIDTH - 200)
        _pm = Enemy((_sx, random.randint(50, 150)), self.diff_mult, self.current_wave, enemy_type=_pv_key)
        _pm.is_pirate_marauder = True
        _pm._pm_sprite_variant = _pv_idx
        _pm.health = int(_pm.health * PIRATE_MARAUDER["hp_mult"])
        _pm.max_health = _pm.health
        _pm.max_speed *= PIRATE_MARAUDER["speed_mult"]
        _pm._base_max_speed = _pm.max_speed
        self.enemies.append(_pm)
        _pm_name = ENEMY_TYPES[_pv_key]["name"]
        self.floating_texts.append({"pos": pygame.Vector2(_pm.pos.x, _pm.pos.y + 30),
                                     "vel": pygame.Vector2(0, -1.5),
                                     "text": _pm_name.upper(),
                                     "life": 60, "color": (255, 80, 80)})
        self._ta_add_log(f"Spawned: {_pm_name}", (255, 80, 80))

    def _ta_spawn_boss(self):
        """Spawn a boss (cycles through boss list)."""
        _bk = self._ta_boss_keys[self._ta_boss_cursor % len(self._ta_boss_keys)]
        self._ta_boss_cursor = (self._ta_boss_cursor + 1) % len(self._ta_boss_keys)
        # Boss constructor determines type from wave number:
        # boss_index = ((wave // 5) - 1) % len(BOSS_ORDER)
        # So to get boss at index i in BOSS_ORDER, use wave = (i + 1) * 5
        _boss_idx = BOSS_ORDER.index(_bk) if _bk in BOSS_ORDER else 0
        _target_wave = (_boss_idx + 1) * 5
        _boss = Boss(self.diff_mult, wave=_target_wave)
        self.bosses.append(_boss)
        self._ta_add_log(f"Spawned: {_bk}", (200, 80, 255))

    def _ta_spawn_asteroids(self, count=8):
        for _ in range(count):
            _x = random.randint(100, WIDTH - 100)
            _y = random.randint(-100, -20)
            _a = Asteroid((_x, _y), size=random.choice(["large", "medium", "small"]))
            self.asteroids.append(_a)
        self._ta_add_log(f"Spawned: {count} asteroids", (180, 160, 120))

    def _ta_spawn_pickups(self):
        _types = ["health", "ammo", "shield", "power", "weapon"]
        for _t in _types:
            _x = self.player_pos.x + random.randint(-150, 150)
            _y = self.player_pos.y + random.randint(-150, 150)
            _x = max(40, min(WIDTH - 40, _x))
            _y = max(40, min(HEIGHT - 40, _y))
            _p = Pickup((_x, _y), _t)
            self.pickups.append(_p)
        # Also spawn celestial materials
        for _ in range(3):
            _x = self.player_pos.x + random.randint(-200, 200)
            _y = self.player_pos.y + random.randint(-200, 200)
            _x = max(40, min(WIDTH - 40, _x))
            _y = max(40, min(HEIGHT - 40, _y))
            _mat_names = list(CELESTIAL_MATERIALS.keys())
            _mat = random.choice(_mat_names)
            _cd = CelestialDrop((_x, _y), _mat)
            self.celestial_drops.append(_cd)
        self._ta_add_log("Spawned: all pickup types", (80, 255, 150))

    def _ta_clear_enemies(self):
        _count = len(self.enemies) + len(self.bosses)
        self.enemies.clear()
        self.bosses.clear()
        self.enemy_bullets.clear()
        self._pirate_marauder_active = False
        self._pirate_marauder_ref = None
        self._ta_add_log(f"Cleared {_count} enemies", (255, 120, 120))

    def _ta_clear_all(self):
        self._ta_clear_enemies()
        self.asteroids.clear()
        self.pickups.clear()
        self.celestial_drops.clear()
        self.space_mines.clear()
        self.gravity_wells.clear()
        self.bullets.clear()
        self.particles.clear()
        self.floating_texts.clear()
        self._ta_add_log("Cleared everything", (255, 80, 80))

    def _ta_give_resources(self):
        self.app.save_data["credits"] += 5000
        # Give materials
        _inv = self.app.save_data.setdefault("celestial_inventory", {})
        for _mk in CELESTIAL_MATERIALS.keys():
            _inv[_mk] = _inv.get(_mk, 0) + 5
        self._ta_add_log("+5000cr, +5 each material", CLR.GOLD)

    def _ta_execute_action(self, key):
        """Execute a debug panel action by key."""
        if key == "spawn_enemy":
            self._ta_spawn_enemy()
        elif key.startswith("spawn_tier_"):
            self._ta_spawn_tier(int(key[-1]))
        elif key == "spawn_pirate":
            self._ta_spawn_pirate()
        elif key == "spawn_boss":
            self._ta_spawn_boss()
        elif key == "spawn_asteroids":
            self._ta_spawn_asteroids()
        elif key == "spawn_pickups":
            self._ta_spawn_pickups()
        elif key == "clear_enemies":
            self._ta_clear_enemies()
        elif key == "clear_all":
            self._ta_clear_all()
        elif key == "wave_up":
            self.current_wave += 5
            self.app.bg_wave = self.current_wave
            self._ta_add_log(f"Wave -> {self.current_wave}", _TA_INFO_COLOR)
        elif key == "give_resources":
            self._ta_give_resources()
        elif key == "toggle_god":
            self._ta_god_mode = not self._ta_god_mode
            self._ta_add_log(f"God mode: {'ON' if self._ta_god_mode else 'OFF'}",
                             _TA_GOD_COLOR if self._ta_god_mode else CLR.RED)
        elif key == "toggle_ammo":
            self._ta_infinite_ammo = not self._ta_infinite_ammo
            self._ta_add_log(f"Inf ammo: {'ON' if self._ta_infinite_ammo else 'OFF'}",
                             _TA_GOD_COLOR if self._ta_infinite_ammo else CLR.RED)
        elif key == "toggle_freeze":
            self._ta_freeze_ai = not self._ta_freeze_ai
            self._ta_add_log(f"Freeze AI: {'ON' if self._ta_freeze_ai else 'OFF'}",
                             (80, 200, 255) if self._ta_freeze_ai else CLR.DIM)
        elif key == "cycle_ai_mode":
            self._ta_train_ai_mode_idx = (self._ta_train_ai_mode_idx + 1) % len(_TA_AI_MODE_KEYS)
            _new_mode = _TA_AI_MODE_KEYS[self._ta_train_ai_mode_idx]
            # Rebuild the AI system with the new mode
            self.ai_system = EnemyAISystem(_new_mode)
            self._ta_train_total_iters = 0
            self._ta_train_total_hits = 0
            self._ta_train_total_near = 0
            self._ta_train_total_miss = 0
            self._ta_train_hit_rate = 0.0
            _ai_info = AI_MODES.get(_new_mode, {})
            self._ta_add_log(f"AI Mode: {_ai_info.get('label', _new_mode)}", _ai_info.get("color", CLR.DIM))
        elif key == "toggle_train":
            self._ta_train_active = not self._ta_train_active
            if self._ta_train_active:
                # Init training timer
                self._ta_train_last_tick = pygame.time.get_ticks()
                self._ta_train_last_count = self._ta_train_total_iters
                # Ensure AI mode is not OFF
                if self.ai_system.mode == "OFF":
                    self._ta_train_ai_mode_idx = 1  # ADAPTIVE
                    self.ai_system = EnemyAISystem("ADAPTIVE")
                    self._ta_add_log("AI switched to ADAPTIVE for training", (80, 200, 255))
                self._ta_add_log("AI TRAINING STARTED", _TA_TRAIN_COLOR)
            else:
                self._ta_add_log("AI TRAINING STOPPED", CLR.DIM)
        elif key == "cycle_pattern":
            self._ta_train_pattern_idx = (self._ta_train_pattern_idx + 1) % len(AI_TRAIN_PATTERNS)
            _pat = AI_TRAIN_PATTERNS[self._ta_train_pattern_idx]
            self._ta_sim_player.pattern = _pat
            _pc = AI_TRAIN_PATTERN_COLORS.get(_pat, CLR.TEXT)
            self._ta_add_log(f"Pattern: {_pat}", _pc)
        elif key == "cycle_speed":
            self._ta_train_speed_idx = (self._ta_train_speed_idx + 1) % len(AI_TRAIN_SPEEDS)
            _spd = AI_TRAIN_SPEEDS[self._ta_train_speed_idx]
            self._ta_add_log(f"Train speed: {_spd}x", _TA_TRAIN_COLOR)
        elif key == "reset_ai":
            _cur_mode = self.ai_system.mode
            self.ai_system = EnemyAISystem(_cur_mode)
            self._ta_train_total_iters = 0
            self._ta_train_total_hits = 0
            self._ta_train_total_near = 0
            self._ta_train_total_miss = 0
            self._ta_train_hit_rate = 0.0
            self._ta_sim_player = SimulatedPlayer(
                AI_TRAIN_PATTERNS[self._ta_train_pattern_idx])
            self._ta_add_log("AI reset to fresh state", (255, 80, 80))
        elif key == "exit":
            self.app.save_game()
            self.app.change_state("MENU")

    # ------------------------------------------------------------------
    #  Overrides
    # ------------------------------------------------------------------
    def handle_events(self, event):
        """Intercept debug keys, then pass to parent."""
        # Pirate negotiation takes priority
        if self._pirate_negotiate_active:
            self._handle_pirate_negotiate_event(event)
            return
        if event.type == pygame.KEYDOWN:
            # TAB toggles debug panel
            if event.key == pygame.K_TAB:
                self._ta_panel_open = not self._ta_panel_open
                return
            # ESC exits arena (skip pause)
            if event.key == pygame.K_ESCAPE:
                self.app.save_game()
                self.app.change_state("MENU")
                return
            # Number keys 1-5: spawn tier (work whether panel open or not)
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                _tier = event.key - pygame.K_0
                self._ta_spawn_tier(_tier); return
            # Function keys for quick spawn (work whether panel open or not)
            if event.key == pygame.K_F5:
                self._ta_spawn_enemy(); return
            if event.key == pygame.K_F6:
                self._ta_spawn_pirate(); return
            if event.key == pygame.K_F7:
                self._ta_spawn_boss(); return
            if event.key == pygame.K_F8:
                self._ta_clear_enemies(); return
            if event.key == pygame.K_F9:
                self._ta_execute_action("toggle_god"); return
            if event.key == pygame.K_F10:
                self._ta_execute_action("toggle_freeze"); return
            # AI Training hotkeys
            if event.key == pygame.K_F11:
                self._ta_execute_action("toggle_train"); return
            if event.key == pygame.K_F12:
                self._ta_execute_action("cycle_speed"); return
            if event.key == pygame.K_p and not self.paused:
                self._ta_execute_action("cycle_pattern"); return
            if event.key == pygame.K_m and not self.paused:
                self._ta_execute_action("cycle_ai_mode"); return
            # G key: quick toggle god mode
            if event.key == pygame.K_g and not self.paused:
                self._ta_execute_action("toggle_god"); return
        # Mouse clicks on debug panel
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self._ta_panel_open:
            mx, my = self.app.mouse_pos()
            for _idx, _rect in enumerate(self._ta_action_rects):
                if _rect and _rect.collidepoint(mx, my):
                    self._ta_execute_action(self._ta_actions[_idx]["key"])
                    return
        # Pass to parent (handles movement, firing, weapon switching, etc.)
        super().handle_events(event)

    def damage_player(self):
        """Override: skip damage in god mode."""
        if self._ta_god_mode:
            self.i_frames = max(self.i_frames, 20)
            self.floating_texts.append({
                "pos": pygame.Vector2(self.player_pos),
                "vel": pygame.Vector2(0, -2),
                "text": "GOD MODE",
                "life": 30,
                "color": _TA_GOD_COLOR
            })
            return
        super().damage_player()

    def update(self):
        """Override: apply infinite ammo, frozen AI, and skip wave advancement."""
        if self.paused:
            return
        self._frame_ticks = pygame.time.get_ticks()
        # --- Overlay freezes (must match playing_state.update guards) ---
        if self._rift_active:
            return
        # Pirate negotiation overlay
        if self._pirate_negotiate_active:
            return
        if self._pirate_loot_active:
            return
        if self._trader_shop_active:
            return
        if self.field_req_active:
            return
        if self.black_market_active:
            return
        if self.merc_encounter_active:
            return
        if self.gambit_selection_active:
            return
        if self.wager_selection_active:
            return
        # Safety: if curse/perk overlays are somehow active, handle them
        if self.curse_selection_active:
            self.curse_selection_active = False; self.active_curse = None
        if self.perk_selection_active:
            self.perk_selection_active = False
        # Infinite ammo: refill every frame
        if self._ta_infinite_ammo:
            for _si in self.ammo:
                self.ammo[_si] = max(self.ammo[_si], 999)
        # Freeze AI: set stun timers on all enemies
        if self._ta_freeze_ai:
            for _e in self.enemies:
                _e.stun_timer = max(_e.stun_timer, 10)
            for _b in self.bosses:
                _b.stun_timer = max(_b.stun_timer, 10)
        # Prevent wave transitions to explore phase (stay in combat)
        # Store old wave to detect unwanted transitions
        _old_wave = self.current_wave
        _old_phase = self.wave_phase
        # Keep spawning enemies via timer
        self.enemies_to_spawn = max(self.enemies_to_spawn, 0)
        self._frame_ticks = pygame.time.get_ticks()
        # Run core update
        self._update_impl()
        # Prevent phase transitions to explore - reset to combat
        if _old_phase == "combat" and self.wave_phase == "explore":
            self.wave_phase = "combat"
            self.wave_clear_timer = 0
            # Don't advance wave automatically
            self.current_wave = _old_wave
            self.app.bg_wave = self.current_wave
        # Skip wave announce
        self.wave_announce_timer = 0
        # --- AI Training: run headless training batch ---
        if self._ta_train_active and self.ai_system.mode != "OFF":
            _batch_size = AI_TRAIN_SPEEDS[self._ta_train_speed_idx]
            _result = self.ai_system.run_training_batch(
                AI_TRAIN_PATTERNS[self._ta_train_pattern_idx],
                _batch_size,
                self._ta_sim_player,
            )
            self._ta_train_total_iters += _result["iterations"]
            self._ta_train_total_hits += _result["hits"]
            self._ta_train_total_near += _result["near_misses"]
            self._ta_train_total_miss += _result["misses"]
            # Rolling hit rate
            _total_shots = self._ta_train_total_hits + self._ta_train_total_near + self._ta_train_total_miss
            if _total_shots > 0:
                self._ta_train_hit_rate = self._ta_train_total_hits / _total_shots
            # Iterations per second (update every 500ms)
            _now = pygame.time.get_ticks()
            _elapsed = _now - self._ta_train_last_tick
            if _elapsed >= 500:
                _delta_iters = self._ta_train_total_iters - self._ta_train_last_count
                self._ta_train_iters_per_sec = _delta_iters / (_elapsed / 1000.0)
                self._ta_train_last_tick = _now
                self._ta_train_last_count = self._ta_train_total_iters
            # Move the real player to follow sim player (visual feedback)
            _sim_pos = self._ta_sim_player.pos
            self.player_pos.x += (_sim_pos.x - self.player_pos.x) * 0.15
            self.player_pos.y += (_sim_pos.y - self.player_pos.y) * 0.15
        # Decay log entries
        for _entry in self._ta_log[:]:
            _entry["life"] -= 1
            if _entry["life"] <= 0:
                self._ta_log.remove(_entry)
        # Update action labels to reflect current state
        self._ta_update_labels()

    def _ta_update_labels(self):
        """Update toggle action labels based on current state."""
        _ai_mode = self.ai_system.mode
        _ai_info = AI_MODES.get(_ai_mode, {})
        _ai_label = _ai_info.get("label", _ai_mode)
        _ai_color = _ai_info.get("color", (100, 100, 100))
        _pat = AI_TRAIN_PATTERNS[self._ta_train_pattern_idx]
        _pat_col = AI_TRAIN_PATTERN_COLORS.get(_pat, CLR.TEXT)
        _spd = AI_TRAIN_SPEEDS[self._ta_train_speed_idx]
        for _a in self._ta_actions:
            if _a["key"] == "toggle_god":
                _a["label"] = f"GOD MODE: {'ON' if self._ta_god_mode else 'OFF'}"
                _a["color"] = _TA_GOD_COLOR if self._ta_god_mode else CLR.RED
            elif _a["key"] == "toggle_ammo":
                _a["label"] = f"INF AMMO: {'ON' if self._ta_infinite_ammo else 'OFF'}"
                _a["color"] = _TA_GOD_COLOR if self._ta_infinite_ammo else CLR.RED
            elif _a["key"] == "toggle_freeze":
                _a["label"] = f"FREEZE AI: {'ON' if self._ta_freeze_ai else 'OFF'}"
                _a["color"] = (80, 200, 255) if self._ta_freeze_ai else (180, 180, 180)
            elif _a["key"] == "cycle_ai_mode":
                _a["label"] = f"AI MODE: {_ai_label}"
                _a["color"] = _ai_color
            elif _a["key"] == "toggle_train":
                _a["label"] = f"AI TRAIN: {'ON' if self._ta_train_active else 'OFF'}"
                _a["color"] = _TA_TRAIN_COLOR if self._ta_train_active else (180, 180, 180)
            elif _a["key"] == "cycle_pattern":
                _a["label"] = f"PATTERN: {_pat}"
                _a["color"] = _pat_col
            elif _a["key"] == "cycle_speed":
                _a["label"] = f"SPEED: {_spd}x"
                _a["color"] = _TA_TRAIN_COLOR if self._ta_train_active else (180, 180, 180)

    def draw(self, screen):
        """Draw gameplay, then overlay debug panel and training overlay."""
        # Draw full gameplay
        super().draw(screen)
        # Draw debug panel overlay
        if self._ta_panel_open:
            self._ta_draw_panel(screen)
        # Draw arena indicator (always visible)
        self._ta_draw_hud(screen)
        # Draw AI training overlay when active
        if self._ta_train_active:
            self._ta_draw_train_overlay(screen)

    def _ta_draw_hud(self, screen):
        """Draw arena mode indicator at top-center."""
        _ticks = pygame.time.get_ticks()
        _pulse = 0.7 + 0.3 * abs(math.sin(_ticks * 0.003))
        _alpha = int(200 * _pulse)
        _label = TF.BODY_XS.render("TEST ARENA", True, (255, int(200 * _pulse), 80))
        _lx = WIDTH // 2 - _label.get_width() // 2
        _ly = 8
        screen.blit(_label, (_lx, _ly))
        # God mode indicator
        if self._ta_god_mode:
            _gs = TF.BODY_XS.render("GOD", True, _TA_GOD_COLOR)
            screen.blit(_gs, (_lx + _label.get_width() + 10, _ly))
        # AI Training indicator
        if self._ta_train_active:
            _train_pulse = 0.6 + 0.4 * abs(math.sin(_ticks * 0.005))
            _train_col = (int(255 * _train_pulse), int(120 * _train_pulse), int(40 * _train_pulse))
            _ts2 = TF.BODY_XS.render("AI TRAINING", True, _train_col)
            _tx = _lx + _label.get_width() + (_gs.get_width() + 20 if self._ta_god_mode else 10)
            screen.blit(_ts2, (_tx, _ly))
        # Wave info
        _ws = TF.BODY_XS.render(f"W{self.current_wave}", True, _TA_INFO_COLOR)
        screen.blit(_ws, (_lx - _ws.get_width() - 10, _ly))
        # Panel toggle hint
        if not self._ta_panel_open:
            _hs = TF.BODY_XS.render("[TAB] Panel", True, CLR.DIM)
            screen.blit(_hs, (WIDTH - _hs.get_width() - 10, 8))
        # Event log (bottom-left, shifts up when training overlay is active)
        _log_offset = 200 if self._ta_train_active else 0
        _log_y = HEIGHT - 40 - len(self._ta_log) * 22 - _log_offset
        for _entry in self._ta_log:
            _fade = min(1.0, _entry["life"] / 60.0)
            _c = _entry["color"]
            _fc = (int(_c[0] * _fade), int(_c[1] * _fade), int(_c[2] * _fade))
            _ls = TF.BODY_XS.render(_entry["text"], True, _fc)
            screen.blit(_ls, (10, _log_y))
            _log_y += 22

    def _ta_draw_panel(self, screen):
        """Draw the debug spawn panel on the right side."""
        _pw = int(TL.W * _TA_PANEL_W_FRAC)
        _ph = HEIGHT - 20
        _px = WIDTH - _pw - 10
        _py = 10

        # Panel background
        if self._ta_panel_surf is None or self._ta_panel_w != _pw:
            self._ta_panel_surf = pygame.Surface((_pw, _ph), pygame.SRCALPHA)
            self._ta_panel_w = _pw
        self._ta_panel_surf.fill((8, 12, 24, _TA_PANEL_ALPHA))
        # Border
        pygame.draw.rect(self._ta_panel_surf, CLR.BORDER, (0, 0, _pw, _ph), 1, border_radius=4)
        # Accent bar
        pygame.draw.rect(self._ta_panel_surf, (255, 180, 50), (0, 0, _pw, 3))

        _font_title = TF.BODY_SM
        _font_item = TF.BODY_XS
        _font_hint = TF.BODY_XS

        _y = 12
        # Title
        _ts = _font_title.render("DEBUG PANEL", True, (255, 200, 80))
        self._ta_panel_surf.blit(_ts, (_pw // 2 - _ts.get_width() // 2, _y))
        _y += _ts.get_height() + 6

        # Divider
        pygame.draw.line(self._ta_panel_surf, CLR.BORDER, (8, _y), (_pw - 8, _y), 1)
        _y += 8

        # Stats section
        _stats = [
            (f"Wave: {self.current_wave}", _TA_INFO_COLOR),
            (f"Enemies: {len(self.enemies)}", CLR.RED if self.enemies else CLR.DIM),
            (f"Bosses: {len(self.bosses)}", (200, 80, 255) if self.bosses else CLR.DIM),
            (f"HP: {self.current_health}/{self.max_health}", _TA_GOD_COLOR if self._ta_god_mode else CLR.TEXT),
            (f"Credits: {self.app.save_data['credits']}", CLR.GOLD),
        ]
        for _label, _color in _stats:
            _ss = _font_hint.render(_label, True, _color)
            self._ta_panel_surf.blit(_ss, (12, _y))
            _y += 20
        _y += _TA_SECTION_GAP

        # Divider
        pygame.draw.line(self._ta_panel_surf, CLR.BORDER, (8, _y), (_pw - 8, _y), 1)
        _y += 8

        # Section: next spawn preview
        _next_enemy = self._ta_enemy_keys[self._ta_enemy_cursor % len(self._ta_enemy_keys)]
        _next_name = ENEMY_TYPES[_next_enemy]["name"]
        _next_boss = self._ta_boss_keys[self._ta_boss_cursor % len(self._ta_boss_keys)]
        _ns = _font_hint.render(f"Next enemy: {_next_name}", True, _TA_SPAWN_COLOR)
        self._ta_panel_surf.blit(_ns, (12, _y))
        _y += 20
        _bs = _font_hint.render(f"Next boss: {_next_boss}", True, (200, 80, 255))
        self._ta_panel_surf.blit(_bs, (12, _y))
        _y += 20 + _TA_SECTION_GAP

        # Divider
        pygame.draw.line(self._ta_panel_surf, CLR.BORDER, (8, _y), (_pw - 8, _y), 1)
        _y += 8

        # Action buttons
        self._ta_action_rects = []
        for _idx, _action in enumerate(self._ta_actions):
            _item_rect = pygame.Rect(_px + 8, _py + _y, _pw - 16, _TA_ITEM_H - 2)
            self._ta_action_rects.append(_item_rect)

            # Check hover
            mx, my = self.app.mouse_pos()
            _hovered = _item_rect.collidepoint(mx, my)

            _bg_alpha = 0.15 if _hovered else 0.05
            _col = _action["color"]
            _bg_r = pygame.Rect(8, _y, _pw - 16, _TA_ITEM_H - 2)
            pygame.draw.rect(self._ta_panel_surf,
                             (int(_col[0] * _bg_alpha), int(_col[1] * _bg_alpha), int(_col[2] * _bg_alpha), 60),
                             _bg_r, border_radius=4)
            if _hovered:
                pygame.draw.rect(self._ta_panel_surf, _col, _bg_r, 1, border_radius=4)

            _text_color = _col if _hovered else (
                int(_col[0] * 0.8), int(_col[1] * 0.8), int(_col[2] * 0.8)
            )
            _ls = _font_item.render(_action["label"], True, _text_color)
            self._ta_panel_surf.blit(_ls, (16, _y + (_TA_ITEM_H - _ls.get_height()) // 2))

            _y += _TA_ITEM_H

        _y += _TA_SECTION_GAP

        # Hotkeys reference
        pygame.draw.line(self._ta_panel_surf, CLR.BORDER, (8, _y), (_pw - 8, _y), 1)
        _y += 8
        _hotkeys = [
            ("F5", "Enemy"),
            ("F6", "Pirate"),
            ("F7", "Boss"),
            ("F8", "Clear"),
            ("F9", "God"),
            ("F10", "Freeze"),
            ("F11", "Train"),
            ("F12", "Speed"),
            ("M", "AI Mode"),
            ("P", "Pattern"),
            ("G", "God"),
            ("TAB", "Panel"),
            ("ESC", "Exit"),
        ]
        for _k, _desc in _hotkeys:
            _ks = _font_hint.render(f"[{_k}] {_desc}", True, CLR.DIM)
            self._ta_panel_surf.blit(_ks, (12, _y))
            _y += 18

        # Blit panel
        screen.blit(self._ta_panel_surf, (_px, _py))

    # ------------------------------------------------------------------
    #  AI Training Overlay
    # ------------------------------------------------------------------
    def _ta_draw_train_overlay(self, screen):
        """Draw AI training status overlay at bottom-left, below HUD."""
        _ticks = pygame.time.get_ticks()
        _ow = 320
        _oh = 190
        _ox = 8
        _oy = HEIGHT - _oh - 10
        _font_title = TF.BODY_SM
        _font_body = TF.BODY_XS
        _font_small = TF.BODY_MICRO

        # Background surface (cached size)
        if self._ta_train_overlay_surf is None or self._ta_train_overlay_surf.get_size() != (_ow, _oh):
            self._ta_train_overlay_surf = pygame.Surface((_ow, _oh), pygame.SRCALPHA)
        _surf = self._ta_train_overlay_surf
        _surf.fill(AI_TRAIN_OVERLAY_BG)
        # Border
        pygame.draw.rect(_surf, (255, 120, 40, 160), (0, 0, _ow, _oh), 1, border_radius=4)
        # Left accent strip (matches left HUD style)
        _pulse = 0.5 + 0.5 * math.sin(_ticks * 0.004)
        _accent_col = (int(255 * _pulse), int(120 * _pulse), int(40 * _pulse))
        pygame.draw.line(_surf, _accent_col, (0, 2), (0, _oh - 2), 2)
        # Top accent bar
        pygame.draw.rect(_surf, _accent_col, (0, 0, _ow, 3))

        _y = 8
        # Header: "AI TRAINING"
        _ai_mode = self.ai_system.mode
        _ai_info = AI_MODES.get(_ai_mode, {})
        _ai_col = _ai_info.get("color", (200, 200, 200))
        _mode_label = _ai_info.get("label", _ai_mode)
        _hs = _font_title.render("AI TRAINING", True, _TA_TRAIN_COLOR)
        _surf.blit(_hs, (10, _y))
        # Mode badge next to header
        _ms = _font_small.render(_mode_label, True, _ai_col)
        _surf.blit(_ms, (_ow - _ms.get_width() - 10, _y + 4))
        _y += _hs.get_height() + 2

        # Divider
        pygame.draw.line(_surf, (60, 40, 20), (8, _y), (_ow - 8, _y), 1)
        _y += 5

        # Pattern and speed — stacked for narrow layout
        _pat = AI_TRAIN_PATTERNS[self._ta_train_pattern_idx]
        _pat_col = AI_TRAIN_PATTERN_COLORS.get(_pat, CLR.TEXT)
        _spd = AI_TRAIN_SPEEDS[self._ta_train_speed_idx]
        _ps = _font_small.render(f"Pattern: {_pat}", True, _pat_col)
        _ss = _font_small.render(f"Speed: {_spd}x", True, _TA_TRAIN_COLOR)
        _surf.blit(_ps, (10, _y))
        _surf.blit(_ss, (_ow - _ss.get_width() - 10, _y))
        _y += 18

        # Stats: iterations, hit rate, iters/sec — label:value rows
        _iters_str = f"{self._ta_train_total_iters:,}"
        _hit_pct = f"{self._ta_train_hit_rate * 100:.1f}%"
        _ips_str = f"{int(self._ta_train_iters_per_sec):,}/s"
        _stats = [
            ("Iterations", _iters_str, CLR.TEXT),
            ("Hit Rate", _hit_pct, (80, 255, 80) if self._ta_train_hit_rate > 0.15 else (255, 200, 80)),
            ("Speed", _ips_str, _TA_INFO_COLOR),
        ]
        for _label, _val, _col in _stats:
            _ls = _font_small.render(_label, True, (140, 150, 170))
            _vs = _font_small.render(_val, True, _col)
            _surf.blit(_ls, (10, _y))
            _surf.blit(_vs, (_ow - _vs.get_width() - 10, _y))
            _y += 16

        # AI algorithm-specific metrics — compact single column
        _y += 2
        _hud = self.ai_system.get_hud_info()
        if _hud.get("active"):
            _lines = _hud.get("lines", [])
            for _ml, _mv, _mc in _lines[:4]:
                _mls = _font_small.render(_ml, True, (120, 130, 150))
                _mvs = _font_small.render(_mv, True, _mc)
                _surf.blit(_mls, (10, _y))
                _surf.blit(_mvs, (_ow - _mvs.get_width() - 10, _y))
                _y += 15

        # Hit rate progress bar at bottom
        _bar_y = _oh - 18
        _bar_x = 10
        _bar_w = _ow - 20
        _bar_h = 6
        pygame.draw.rect(_surf, (20, 25, 40), (_bar_x, _bar_y, _bar_w, _bar_h), 0, border_radius=3)
        _fill_w = int(_bar_w * min(1.0, self._ta_train_hit_rate * 2.0))  # scale: 50% hit = full bar
        if _fill_w > 0:
            _bar_col = (80, 255, 80) if self._ta_train_hit_rate > 0.2 else _TA_TRAIN_COLOR
            pygame.draw.rect(_surf, _bar_col, (_bar_x, _bar_y, _fill_w, _bar_h), 0, border_radius=3)
        pygame.draw.rect(_surf, (60, 70, 90), (_bar_x, _bar_y, _bar_w, _bar_h), 1, border_radius=3)

        screen.blit(_surf, (_ox, _oy))

        # Draw simulated player ghost (translucent circle at sim position)
        _sim_pos = self._ta_sim_player.pos
        _ghost_alpha = int(80 + 40 * math.sin(_ticks * 0.008))
        if not hasattr(self, '_ta_ghost_surf'):
            self._ta_ghost_surf = pygame.Surface((24, 24), pygame.SRCALPHA)
        self._ta_ghost_surf.fill((0, 0, 0, 0))
        pygame.draw.circle(self._ta_ghost_surf, (_pat_col[0], _pat_col[1], _pat_col[2], _ghost_alpha),
                           (12, 12), 10)
        pygame.draw.circle(self._ta_ghost_surf, _pat_col, (12, 12), 10, 1)
        screen.blit(self._ta_ghost_surf, (int(_sim_pos.x) - 12, int(_sim_pos.y) - 12))
