# -*- coding: utf-8 -*-
"""
Created on Sat Feb 28 18:59:57 2026

@author: joze_
"""

import sys
import os
import shutil

# Clear stale bytecode cache on every startup to prevent outdated .pyc files
# from masking code changes (recurring issue on Windows/OneDrive)
_pycache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '__pycache__')
if os.path.isdir(_pycache_dir):
    shutil.rmtree(_pycache_dir, ignore_errors=True)
sys.dont_write_bytecode = True

import pygame
import json
import random
import asyncio

pygame.init()
pygame.font.init()

from settings import *
from fonts import init_fonts, set_font_multiplier
init_fonts()
from ui_theme import FONT as THEME_FONT, CLR, Layout, draw_corner_brackets, draw_scanlines, draw_bar
THEME_FONT.init()
from ui_renderer import UIRenderer
from sprites import init_sprites, SPRITE_LOAD_STEPS
from game_states import MainMenuState, DifficultyState, ShopState, GarageState, LabState, ArmoryState, WorkshopState, LibraryState, CodexState, CampaignState, RoadmapState, PlayingState, GameOverState, VictoryState, QuitConfirmState, ControlsState, GuideState
from research_tree_state import ResearchTreeState
from test_arena import TestArenaState
from enemies import _init_entity_fonts
_init_entity_fonts()

IS_WEB = sys.platform == "emscripten"

class GameApp:
    def __init__(self):
        self.fullscreen = False
        # Auto-detect screen resolution and scale window to fit
        disp_info = pygame.display.Info()
        self.display_w, self.display_h = disp_info.current_w, disp_info.current_h
        self._setup_window()
        pygame.display.set_caption("Bit Blaster 2.0")
        self.clock = pygame.time.Clock()
        self.ui = UIRenderer(self.screen)

        # Mouse coordinate scaling (window coords -> internal 1920x1080)
        self._update_mouse_scale()

        # Screen fade transition system
        self.fade_alpha = 0
        self.fade_direction = 0  # -1 = fading in, 1 = fading out
        self.fade_speed = 14
        self.fade_pending_state = None
        self.fade_pending_kwargs = {}
        self.fade_surface = pygame.Surface((WIDTH, HEIGHT))
        self.fade_surface.fill((0, 0, 0))

        # Parallax Stars are managed globally so they persist behind all menus smoothly
        self.stars = [{"pos": pygame.Vector2(random.randint(0, WIDTH), random.randint(0, HEIGHT)), "z": random.uniform(0.1, 1.0)} for _ in range(100)]
        self.move_dir = pygame.Vector2(0, 0)
        self.bg_wave = 1
        self._sector_prev = 0  # previous sector index for transitions
        self._sector_curr = 0  # current sector index
        self._sector_blend = 1.0  # 0.0 = prev, 1.0 = curr (fully transitioned)
        self._sector_last_wave = 0  # last wave that triggered a sector check

        # Generate pixel art sprites with loading screen
        _total = len(SPRITE_LOAD_STEPS)
        for _i, (_label, _fn) in enumerate(SPRITE_LOAD_STEPS):
            try:
                self._draw_loading_frame(_i, _total, _label)
            except Exception as e:
                print(f"[loading] Draw error: {e}")
            for _ev in pygame.event.get():
                if _ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
            try:
                _fn()
            except Exception as e:
                print(f"[sprites] Warning: {_label} error: {e}")
                import traceback; traceback.print_exc()
        try:
            self._draw_loading_frame(_total, _total, "Systems online")
        except Exception as e:
            print(f"[loading] Final draw error: {e}")

        self.load_data()

        # Initialize the State Machine
        self.states = {
            "MENU": MainMenuState(self),
            "DIFFICULTY": DifficultyState(self),
            "SHOP": ShopState(self),
            "GARAGE": GarageState(self),
            "LAB": LabState(self),
            "ARMORY": ArmoryState(self),
            "WORKSHOP": WorkshopState(self),
            "RESEARCH_TREE": ResearchTreeState(self),
            "LIBRARY": LibraryState(self),
            "CODEX": CodexState(self),
            "CAMPAIGN": CampaignState(self),
            "ROADMAP": RoadmapState(self),
            "PLAYING": PlayingState(self),
            "GAME_OVER": GameOverState(self),
            "VICTORY": VictoryState(self),
            "QUIT_CONFIRM": QuitConfirmState(self),
            "CONTROLS": ControlsState(self),
            "GUIDE": GuideState(self),
            "TEST_ARENA": TestArenaState(self),
        }

        self.current_state = self.states["MENU"]
        self.current_state.enter()

    def _merge_loaded(self, loaded):
        """Merge loaded save data into self.save_data with backward compat."""
        for k, v in loaded.items():
            if k == "perm_levels":
                for pk in self.save_data["perm_levels"].keys():
                    if pk in v: self.save_data["perm_levels"][pk] = v[pk]
            elif k == "weapon_levels":
                for wk, wv in v.items():
                    self.save_data["weapon_levels"][wk] = wv
            else: self.save_data[k] = v
        # Ensure new fields exist for old saves
        if "unlocked_weapons" not in self.save_data:
            self.save_data["unlocked_weapons"] = [10, 11, 16]
        if "weapon_levels" not in self.save_data:
            self.save_data["weapon_levels"] = {str(i): 0 for i in range(1, 19)}
        for wi in list(range(1, 24)) + list(range(24, 40)):
            self.save_data["weapon_levels"].setdefault(str(wi), 0)
        for _nw in [19, 21, 22]:
            if _nw not in self.save_data["unlocked_weapons"]:
                self.save_data["unlocked_weapons"].append(_nw)
        valid_picks = [w for w in self.save_data["loadout"] if w in WEAPONS and w >= 10]
        if len(valid_picks) < 3: self.save_data["loadout"] = [10, 11, 16]
        else: self.save_data["loadout"] = valid_picks[:3]
        self.save_data["unlocked_weapons"] = [w for w in self.save_data["unlocked_weapons"] if w in WEAPONS and w >= 10]
        if not self.save_data["unlocked_weapons"]: self.save_data["unlocked_weapons"] = [10, 11, 16]
        for w_id in self.save_data["loadout"]:
            if w_id not in self.save_data["unlocked_weapons"]:
                self.save_data["unlocked_weapons"].append(w_id)
        self.save_data.setdefault("bosses_defeated", [])
        self.save_data.setdefault("celestial_inventory", {})
        self.save_data.setdefault("crafted_items", [])
        self.save_data.setdefault("checkpoint_wave", 1)
        self.save_data.setdefault("difficulty", 1.0)
        self.save_data.setdefault("chassis_levels", {})
        self.save_data.setdefault("lost_elements", 0)
        self.save_data.setdefault("equipped_devices", [])
        self.save_data.setdefault("current_copilot_2", "None")
        self.save_data.setdefault("game_mode", "campaign")
        self.save_data.setdefault("evolved_weapons", [])
        self.save_data.setdefault("drone_level", 0)
        self.save_data.setdefault("game_completed", False)
        self.save_data.setdefault("campaign_progress", {})
        self.save_data.setdefault("active_campaign", None)
        self.save_data.setdefault("active_mission", None)
        self.save_data.setdefault("run_history", {"best_wave": 0, "best_score": 0, "best_combo": 0,
                                                   "total_runs": 0, "total_kills": 0, "total_deaths": 0})
        self.save_data.setdefault("researched_items", [])
        # Shop expansion: discovery system + supply/equipment
        self.save_data.setdefault("discovered_shop_items", [])
        self.save_data.setdefault("purchased_supplies", {})
        self.save_data.setdefault("equipment_levels", {})
        self.save_data.setdefault("alien_tech_levels", {})
        self.save_data.setdefault("seen_alien_tech", [])
        self.save_data.setdefault("run_stats", {
            "total_pickups": 0, "elite_kills": 0, "ammo_empty_count": 0,
            "total_scraps": 0, "survive_low_hp": 0, "pirate_kills": 0,
        })
        self.save_data["run_stats"].setdefault("pirate_kills", 0)
        # Game Theory systems
        self.save_data.setdefault("merc_reputation", 0)
        self.save_data.setdefault("reputation", 0)
        self.save_data.setdefault("black_market_purchases", 0)
        self.save_data.setdefault("wager_titles", [])
        self.save_data.setdefault("gambit_lifetime_banked", 0.0)
        self.save_data.setdefault("ascension_level", 0)
        self.save_data.setdefault("lore_seen", [])
        self.save_data.setdefault("unlocked_titles", [])
        self.save_data.setdefault("active_title", "")
        # Super Hull system
        self.save_data.setdefault("super_hull_unlocked", [])
        self.save_data.setdefault("super_hull_forged", [])
        self.save_data.setdefault("ram_kills", 0)
        self.save_data.setdefault("burn_kills", 0)
        # Per-chassis best wave tracking for super hull achievements
        for _sh_name in ["Titan", "Wraith", "Drone Commander", "Harbinger", "Juggernaut"]:
            self.save_data.setdefault(f"chassis_best_wave_{_sh_name}", 0)
        # Retroactive discovery check for existing saves
        _disc = self.save_data["discovered_shop_items"]
        _rstats = self.save_data["run_stats"]
        _bwave = self.save_data.get("run_history", {}).get("best_wave", 0)
        _bdef = self.save_data.get("bosses_defeated", [])
        from settings import SHOP_SUPPLIES, SHOP_EQUIPMENT, SHOP_ALIEN_TECH, DISCOVERY_CONDITIONS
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
        # Migration: evolved weapons at old max level 5 -> new level 6
        for _ew_id in self.save_data.get("evolved_weapons", []):
            _wk = str(_ew_id)
            if self.save_data["weapon_levels"].get(_wk, 0) < 6:
                self.save_data["weapon_levels"][_wk] = 6
        if "active_synergies" not in self.save_data:
            self.save_data["active_synergies"] = self.save_data.get("unlocked_synergies", [])[:3]
        self.save_data["active_synergies"] = [s for s in self.save_data["active_synergies"] if s in self.save_data.get("unlocked_synergies", [])]

    def load_data(self):
        self.save_data = {
            "credits": 0, "scraps": 0, "data_cores": 0,
            "perm_levels": {k: 0 for k in PERM_UPGRADES.keys()},
            "unlocked_chassis": ["Standard"], "current_chassis": "Standard",
            "loadout": [10, 11, 16],
            "unlocked_weapons": [10, 11, 16, 19, 21, 22],
            "weapon_levels": {str(i): 0 for i in list(range(1, 24)) + list(range(24, 40))},
            "unlocked_synergies": [], "active_synergies": [],
            "unlocked_copilots": ["None"], "current_copilot": "None",
            "bosses_defeated": [], "celestial_inventory": {}, "crafted_items": [],
            "chassis_levels": {}, "lost_elements": 0,
            "equipped_devices": [], "current_copilot_2": "None",
            "checkpoint_wave": 1, "difficulty": 1.0,
            "game_mode": "campaign", "evolved_weapons": [], "drone_level": 0,
            "game_completed": False, "campaign_progress": {},
            "active_campaign": None, "active_mission": None,
            "run_history": {"best_wave": 0, "best_score": 0, "best_combo": 0,
                            "total_runs": 0, "total_kills": 0, "total_deaths": 0},
            "researched_items": [],
            "discovered_shop_items": [], "purchased_supplies": {},
            "equipment_levels": {}, "alien_tech_levels": {}, "seen_alien_tech": [],
            "run_stats": {"total_pickups": 0, "elite_kills": 0, "ammo_empty_count": 0,
                          "total_scraps": 0, "survive_low_hp": 0, "pirate_kills": 0},
            "active_run_modifiers": [],
            "merc_reputation": 0,
            "reputation": 0,
            "black_market_purchases": 0,
            "wager_titles": [],
            "gambit_lifetime_banked": 0.0,
            "ascension_level": 0,
        }
        if IS_WEB:
            try:
                from platform import window
                stored = window.localStorage.getItem("bit_blaster_save")
                if stored:
                    loaded = json.loads(stored)
                    self._merge_loaded(loaded)
            except Exception: pass
        else:
            if os.path.exists(SAVE_FILE):
                try:
                    with open(SAVE_FILE, "r") as f:
                        loaded = json.load(f)
                        self._merge_loaded(loaded)
                    print(f"[SAVE] Loaded save from {SAVE_FILE}")
                except Exception as e:
                    print(f"[SAVE] WARNING: Failed to load save file: {e}")
                    print(f"[SAVE] Starting with fresh defaults.")
            else:
                print(f"[SAVE] No save file found at {SAVE_FILE}, starting fresh.")

    def save_game(self):
        if IS_WEB:
            try:
                from platform import window
                window.localStorage.setItem("bit_blaster_save", json.dumps(self.save_data))
            except Exception: pass
        else:
            _tmp = SAVE_FILE + ".tmp"
            try:
                with open(_tmp, "w") as f:
                    json.dump(self.save_data, f)
                # Atomic replace: write to tmp then rename
                if os.path.exists(SAVE_FILE):
                    os.replace(_tmp, SAVE_FILE)
                else:
                    os.rename(_tmp, SAVE_FILE)
            except Exception as e:
                print(f"[SAVE] ERROR: Failed to save game: {e}")
                # Try direct write as fallback
                try:
                    with open(SAVE_FILE, "w") as f:
                        json.dump(self.save_data, f)
                except Exception as e2:
                    print(f"[SAVE] CRITICAL: Fallback save also failed: {e2}")

    def get_cost(self, k):
        base = PERM_UPGRADES[k]["base_cost"] + (self.save_data["perm_levels"][k] * 750)
        return int(base * (0.9 if self.save_data["perm_levels"].get("bargain", 0) > 0 else 1.0))

    def change_state(self, state_name, **kwargs):
        # Skip fade for transitions that should be instant (overlays, game-end screens)
        instant = state_name in ("QUIT_CONFIRM", "GAME_OVER", "VICTORY") or isinstance(self.current_state, (type(self.states.get("QUIT_CONFIRM")),))
        if not instant and self.fade_direction == 0:
            # Start fade-out, then switch state at peak darkness
            self.fade_pending_state = state_name
            self.fade_pending_kwargs = kwargs
            self.fade_direction = 1  # fading out
            self.fade_alpha = 0
            return
        # Instant or mid-fade state switch
        self.current_state.exit()
        self.current_state = self.states[state_name]
        self.current_state.enter(**kwargs)

    def _change_state_immediate(self, state_name, **kwargs):
        """Switch state without fade (used internally by fade system)."""
        self.current_state.exit()
        self.current_state = self.states[state_name]
        self.current_state.enter(**kwargs)

    def reset_all_progress(self):
        """Delete save file and reset to fresh defaults."""
        if not IS_WEB:
            if os.path.exists(SAVE_FILE):
                os.remove(SAVE_FILE)
        else:
            try:
                from platform import window
                window.localStorage.removeItem("bit_blaster_save")
            except Exception: pass
        self.load_data()  # will get fresh defaults since file is gone
        self.save_game()

    def update_and_draw_stars(self):
        # Sector-based background — cycles through SECTOR_THEMES every SECTOR_WAVE_LENGTH waves
        _w = self.bg_wave
        _n_sectors = len(SECTOR_THEMES)
        _new_idx = ((_w - 1) // SECTOR_WAVE_LENGTH) % _n_sectors
        # Detect sector change
        if _w != self._sector_last_wave:
            self._sector_last_wave = _w
            if _new_idx != self._sector_curr:
                self._sector_prev = self._sector_curr
                self._sector_curr = _new_idx
                self._sector_blend = 0.0
        # Advance blend toward 1.0
        if self._sector_blend < 1.0:
            self._sector_blend = min(1.0, self._sector_blend + 1.0 / max(1, SECTOR_TRANSITION_FRAMES))
        # Lerp background color between previous and current sector
        _s_prev = SECTOR_THEMES[self._sector_prev]
        _s_curr = SECTOR_THEMES[self._sector_curr]
        _t = self._sector_blend
        _bg = (
            int(_s_prev["bg"][0] * (1.0 - _t) + _s_curr["bg"][0] * _t),
            int(_s_prev["bg"][1] * (1.0 - _t) + _s_curr["bg"][1] * _t),
            int(_s_prev["bg"][2] * (1.0 - _t) + _s_curr["bg"][2] * _t),
        )
        _star_r = _s_prev["star"][0] * (1.0 - _t) + _s_curr["star"][0] * _t
        _star_g = _s_prev["star"][1] * (1.0 - _t) + _s_curr["star"][1] * _t
        _star_b = _s_prev["star"][2] * (1.0 - _t) + _s_curr["star"][2] * _t
        self.screen.fill(_bg)
        for s in self.stars:
            s["pos"].y += s["z"] * 0.5
            if self.move_dir.length() > 0: s["pos"] -= self.move_dir * (0.8 * s["z"])
            s["pos"].x %= WIDTH; s["pos"].y %= HEIGHT
            _shade = int(255 * s["z"])
            _sc = (min(255, int(_shade * _star_r)), min(255, int(_shade * _star_g)), min(255, int(_shade * _star_b)))
            pygame.draw.circle(self.screen, _sc, (int(s["pos"].x), int(s["pos"].y)), max(1, int(s["z"] * 2)))

    def _setup_window(self):
        """Create window sized to fit the user's display, with internal 1920x1080 render surface."""
        if IS_WEB:
            self.window = pygame.display.set_mode((WIDTH, HEIGHT))
            self.screen = self.window
            self.win_w, self.win_h = WIDTH, HEIGHT
            return
        if self.fullscreen:
            self.window = pygame.display.set_mode((self.display_w, self.display_h), pygame.FULLSCREEN)
            self.win_w, self.win_h = self.display_w, self.display_h
        else:
            aspect = WIDTH / HEIGHT
            # Use up to 96% width, 92% height (room for taskbar/title bar)
            max_w = min(WIDTH, int(self.display_w * 0.96))
            max_h = min(HEIGHT, int(self.display_h * 0.92))
            if max_w / max_h > aspect:
                self.win_h = max_h
                self.win_w = int(max_h * aspect)
            else:
                self.win_w = max_w
                self.win_h = int(max_w / aspect)
            self.window = pygame.display.set_mode((self.win_w, self.win_h))
        # Internal render surface is always 1920x1080
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        # Scale fonts up to compensate for downscaling so text stays readable
        scale_ratio = self.win_h / HEIGHT
        if scale_ratio < 0.95:
            # Target: smallest font (15px) should appear as ~13px after scaling
            font_mult = 13.0 / (15.0 * max(scale_ratio, 0.4))
            set_font_multiplier(font_mult)
            # Also scale theme fonts (TF.*) by the same factor
            THEME_FONT.set_multiplier(font_mult)
        else:
            set_font_multiplier(1.0)
            THEME_FONT.set_multiplier(1.0)

    def _update_mouse_scale(self):
        """Precompute mouse-to-internal-coords scale factors."""
        self.mouse_scale_x = WIDTH / max(1, self.win_w)
        self.mouse_scale_y = HEIGHT / max(1, self.win_h)

    def _draw_loading_frame(self, step, total, label):
        """Render a single loading screen frame during init."""
        self.screen.fill(CLR.BG)
        # Static stars
        for s in self.stars:
            _shade = int(255 * s["z"])
            pygame.draw.circle(self.screen, (int(_shade * 0.7), int(_shade * 0.8), _shade),
                               (int(s["pos"].x), int(s["pos"].y)), max(1, int(s["z"] * 2)))
        _cx = Layout.W // 2
        # Title
        _ts = THEME_FONT.TITLE_XL.render("BIT BLASTER 2.0", True, CLR.CYAN)
        self.screen.blit(_ts, (_cx - _ts.get_width() // 2, int(Layout.H * 0.38) - _ts.get_height() // 2))
        # Subtitle
        _ss = THEME_FONT.TITLE_SM.render("INITIALIZING SYSTEMS", True, CLR.DIM)
        self.screen.blit(_ss, (_cx - _ss.get_width() // 2, int(Layout.H * 0.46) - _ss.get_height() // 2))
        # Progress bar
        _bar_w = int(Layout.W * 0.35)
        _bar_h = 10
        _bar_x = (_cx - _bar_w // 2)
        _bar_y = int(Layout.H * 0.55)
        draw_bar(self.screen, pygame.Rect(_bar_x, _bar_y, _bar_w, _bar_h),
                 step, total, fill_color=CLR.CYAN, bg_color=CLR.BORDER, radius=3)
        # Percentage above bar
        _pct = int((step / total) * 100) if total > 0 else 0
        _ps = THEME_FONT.BODY_SM.render(f"{_pct}%", True, CLR.TEXT)
        self.screen.blit(_ps, (_cx - _ps.get_width() // 2, _bar_y - _ps.get_height() - Layout.MICRO))
        # Corner brackets around bar area
        _bpad = Layout.PAD
        draw_corner_brackets(self.screen,
                             pygame.Rect(_bar_x - _bpad, _bar_y - _bpad * 3,
                                         _bar_w + _bpad * 2, _bpad * 7),
                             color=CLR.CYAN, size=Layout.CORNER_SIZE // 2)
        # Step label below bar
        _ls = THEME_FONT.BODY_SM.render(label, True, CLR.DIM)
        self.screen.blit(_ls, (_cx - _ls.get_width() // 2, int(Layout.H * 0.59)))
        # Scale to window and flip
        if self.screen is not self.window:
            pygame.transform.smoothscale(self.screen, (self.win_w, self.win_h), self.window)
        pygame.display.flip()

    def mouse_pos(self):
        """Return mouse position in internal (1920x1080) coords."""
        mx, my = pygame.mouse.get_pos()
        return int(mx * self.mouse_scale_x), int(my * self.mouse_scale_y)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._setup_window()
        self.ui = UIRenderer(self.screen)
        self._update_mouse_scale()

    def quit_game(self):
        """Save and exit cleanly."""
        self.save_game()
        pygame.quit()
        sys.exit()

    def _frame(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_game()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
            # Block input during fade transitions
            if self.fade_direction == 0:
                self.current_state.handle_events(event)
        self.current_state.update()
        self.update_and_draw_stars()
        self.current_state.draw(self.screen)
        # Fade transition overlay
        if self.fade_direction != 0:
            self.fade_alpha += self.fade_speed * self.fade_direction
            if self.fade_direction == 1 and self.fade_alpha >= 255:
                # Peak darkness reached - switch state and start fade-in
                self.fade_alpha = 255
                if self.fade_pending_state:
                    self._change_state_immediate(self.fade_pending_state, **self.fade_pending_kwargs)
                    self.fade_pending_state = None
                    self.fade_pending_kwargs = {}
                self.fade_direction = -1  # now fade back in
            elif self.fade_direction == -1 and self.fade_alpha <= 0:
                # Fade-in complete
                self.fade_alpha = 0
                self.fade_direction = 0
            self.fade_surface.set_alpha(max(0, min(255, int(self.fade_alpha))))
            self.screen.blit(self.fade_surface, (0, 0))
        self.ui.apply_scanlines()
        # Scale internal surface to window with smooth filtering for readable text
        if self.screen is not self.window:
            pygame.transform.smoothscale(self.screen, (self.win_w, self.win_h), self.window)
        pygame.display.flip()
        self.clock.tick(FPS)

    async def run_async(self):
        while True:
            self._frame()
            await asyncio.sleep(0)

    def run(self):
        while True:
            self._frame()

if __name__ == "__main__":
    app = GameApp()
    if IS_WEB:
        asyncio.run(app.run_async())
    else:
        app.run()
