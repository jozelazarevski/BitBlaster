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
from ui_theme import CLR, FONT as TF, Layout as TL


# --- Test Arena Constants ---
_TA_PANEL_W_FRAC = 0.18          # debug panel width fraction
_TA_PANEL_ALPHA = 200            # panel background alpha
_TA_ITEM_H = 34                  # menu item height
_TA_SECTION_GAP = 10             # gap between sections
_TA_GOD_COLOR = (80, 255, 80)    # god mode indicator color
_TA_SPAWN_COLOR = (255, 200, 80) # spawn action color
_TA_INFO_COLOR = (120, 180, 255) # info text color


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
        # Pirate negotiation overlay
        if self._pirate_negotiate_active:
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
        # Decay log entries
        for _entry in self._ta_log[:]:
            _entry["life"] -= 1
            if _entry["life"] <= 0:
                self._ta_log.remove(_entry)
        # Update action labels to reflect current state
        self._ta_update_labels()

    def _ta_update_labels(self):
        """Update toggle action labels based on current state."""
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

    def draw(self, screen):
        """Draw gameplay, then overlay debug panel."""
        # Draw full gameplay
        super().draw(screen)
        # Draw debug panel overlay
        if self._ta_panel_open:
            self._ta_draw_panel(screen)
        # Draw arena indicator (always visible)
        self._ta_draw_hud(screen)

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
        # Wave info
        _ws = TF.BODY_XS.render(f"W{self.current_wave}", True, _TA_INFO_COLOR)
        screen.blit(_ws, (_lx - _ws.get_width() - 10, _ly))
        # Panel toggle hint
        if not self._ta_panel_open:
            _hs = TF.BODY_XS.render("[TAB] Panel", True, CLR.DIM)
            screen.blit(_hs, (WIDTH - _hs.get_width() - 10, 8))
        # Event log (bottom-left)
        _log_y = HEIGHT - 40 - len(self._ta_log) * 22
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
