import pygame
import random
import math
from settings import *
from enemies import Enemy, Boss, Asteroid, Derelict, Pickup, SpaceMine, GravityWell, CelestialDrop, LostElement, AllyShip, CargoShip, CivilianPod, ConvoyShip
from sprites import get_sprite
from fonts import get_font
from research_effects import WEAPON_RESEARCH_GATES, WEAPON_PURCHASE_GATES
from ui_theme import CLR, FONT as TF, Layout as TL, UI as TUI, draw_panel as t_draw_panel, draw_bar as t_draw_bar, draw_badge as t_draw_badge, draw_corner_brackets as t_draw_brackets, draw_scanlines as t_draw_scanlines, draw_section_label as t_draw_section, draw_pip_bar as t_draw_pips, lerp as t_lerp
from ui_components import draw_resource_bar as t_res_bar, draw_screen_header as t_header, draw_footer as t_footer, draw_list_item as t_list_item, draw_scrollable_list as t_scroll_list, draw_menu_item as t_menu_item, draw_stat_row as t_stat_row, draw_button as t_button, compute_header_tab_rects as t_tab_rects
from weapon_animations import ANIM_FNS as WEAPON_ANIM_FNS, radial_glow as wa_radial_glow


class State:
    def __init__(self, app):
        self.app = app
    def enter(self, **kwargs): pass
    def exit(self): pass
    def handle_events(self, event): pass
    def update(self): pass
    def draw(self, screen): pass

# =====================================================================
#  SIMPLE SCREENS
# =====================================================================

class QuitConfirmState(State):
    def enter(self, **kwargs):
        self.cursor = 1  # Default to NO
        self._yes_rect = pygame.Rect(0, 0, 0, 0)
        self._no_rect = pygame.Rect(0, 0, 0, 0)
        self._overlay_surf = None
    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            if self._yes_rect.collidepoint(mx, my): self.cursor = 0
            elif self._no_rect.collidepoint(mx, my): self.cursor = 1
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            if self._yes_rect.collidepoint(mx, my): self.app.quit_game(); return
            if self._no_rect.collidepoint(mx, my): self.app.change_state("MENU"); return
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.change_state("MENU")
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                self.cursor = 1 - self.cursor
            elif event.key == pygame.K_RETURN:
                if self.cursor == 0:
                    self.app.quit_game()
                else:
                    self.app.change_state("MENU")
    def draw(self, screen):
        # Overlay (cached alpha surface for modal dimming)
        if self._overlay_surf is None:
            self._overlay_surf = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
            self._overlay_surf.fill((0, 0, 0, 180))
        screen.blit(self._overlay_surf, (0, 0))
        # Centered panel
        _pw = int(TL.W * 0.32)
        _ph = int(TL.H * 0.32)
        _px = (TL.W - _pw) // 2
        _py = (TL.H - _ph) // 2
        _panel_r = pygame.Rect(_px, _py, _pw, _ph)
        t_draw_panel(screen, _panel_r, accent_color=CLR.RED)
        # Title
        _ts = TF.TITLE_SM.render("QUIT GAME", True, CLR.RED)
        screen.blit(_ts, (_px + _pw // 2 - _ts.get_width() // 2, _py + TL.PAD))
        pygame.draw.line(screen, CLR.RED, (_px + 30, _py + TL.PAD + 34), (_px + _pw - 30, _py + TL.PAD + 34), 1)
        # Message
        _msg = TF.BODY_MD.render("Are you sure you want to exit?", True, CLR.TEXT)
        screen.blit(_msg, (_px + _pw // 2 - _msg.get_width() // 2, _py + _ph // 3))
        _sub = TF.BODY_XS.render("Progress will be saved automatically.", True, CLR.DIM)
        screen.blit(_sub, (_px + _pw // 2 - _sub.get_width() // 2, _py + _ph // 3 + 30))
        # Buttons
        _btn_w = int(_pw * 0.38)
        _btn_h = 42
        _btn_gap = int(_pw * 0.06)
        _btn_y = _py + int(_ph * 0.58)
        _yes_x = _px + _pw // 2 - _btn_w - _btn_gap // 2
        _no_x = _px + _pw // 2 + _btn_gap // 2
        self._yes_rect = pygame.Rect(_yes_x, _btn_y, _btn_w, _btn_h)
        self._no_rect = pygame.Rect(_no_x, _btn_y, _btn_w, _btn_h)
        # YES button
        _yes_sel = self.cursor == 0
        _yes_col = CLR.RED if _yes_sel else CLR.mix(CLR.RED, 0.5)
        if _yes_sel:
            _yes_bg = CLR.mix(CLR.RED, 0.12)
            pygame.draw.rect(screen, _yes_bg, (_yes_x, _btn_y, _btn_w, _btn_h), 0, 6)
        pygame.draw.rect(screen, _yes_col, (_yes_x, _btn_y, _btn_w, _btn_h), 2, 6)
        _yt = TF.BODY_MD.render("YES, QUIT", True, CLR.RED if _yes_sel else CLR.mix(CLR.RED, 0.55))
        screen.blit(_yt, (_yes_x + _btn_w // 2 - _yt.get_width() // 2, _btn_y + _btn_h // 2 - _yt.get_height() // 2))
        # NO button
        _no_sel = self.cursor == 1
        _no_col = CLR.GREEN if _no_sel else CLR.mix(CLR.GREEN, 0.5)
        if _no_sel:
            _no_bg = CLR.mix(CLR.GREEN, 0.12)
            pygame.draw.rect(screen, _no_bg, (_no_x, _btn_y, _btn_w, _btn_h), 0, 6)
        pygame.draw.rect(screen, _no_col, (_no_x, _btn_y, _btn_w, _btn_h), 2, 6)
        _nt = TF.BODY_MD.render("NO, STAY", True, CLR.GREEN if _no_sel else CLR.mix(CLR.GREEN, 0.55))
        screen.blit(_nt, (_no_x + _btn_w // 2 - _nt.get_width() // 2, _btn_y + _btn_h // 2 - _nt.get_height() // 2))
        # Selection ring
        _sel_x = _yes_x if _yes_sel else _no_x
        pygame.draw.rect(screen, CLR.TEXT, (_sel_x - 2, _btn_y - 2, _btn_w + 4, _btn_h + 4), 1, 7)
        # Footer hint
        _ft = TF.BODY_XS.render("[LEFT/RIGHT] Select   [ENTER] Confirm   [ESC] Cancel", True, CLR.DIM)
        screen.blit(_ft, (_px + _pw // 2 - _ft.get_width() // 2, _btn_y + _btn_h + 20))


class RoadmapState(State):
    def enter(self, **kwargs):
        self._footer_rects = []
    def handle_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    if _fk == "ESC":
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
                    return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.change_state("MENU")
    def draw(self, screen):
        # Resource bar + header
        _sd = self.app.save_data
        t_res_bar(screen, _sd)
        t_header(screen, "PROGRESSION ROADMAP", CLR.CYAN)
        # Content area
        _cr = TL.content_rect()
        _defeated = _sd.get("bosses_defeated", [])
        _cp = _sd.get("checkpoint_wave", 1)
        _n = len(PROGRESSION_STAGES)
        _avail_h = _cr.h - 10
        _row_h = max(60, min(100, _avail_h // max(1, _n)))
        for _i, _stage in enumerate(PROGRESSION_STAGES):
            _y = _cr.y + _i * (_row_h + 4)
            _boss_done = _stage["boss"] in _defeated or _stage["boss"] == "Cycling"
            _is_current = _stage["wave_start"] <= _cp <= _stage["wave_end"]
            _col = _stage["color"] if (_boss_done or _is_current) else CLR.BORDER2
            # Row background
            _bg_col = CLR.mix(_col, 0.06) if _is_current else CLR.PANEL2
            pygame.draw.rect(screen, _bg_col, (_cr.x, _y, _cr.w, _row_h), 0, 4)
            pygame.draw.rect(screen, _col, (_cr.x, _y, _cr.w, _row_h), 2 if _is_current else 1, 4)
            if _is_current:
                pygame.draw.rect(screen, _col, (_cr.x, _y, 4, _row_h), 0, 2)
            # Status badge
            _status = "CLEARED" if _boss_done else ("CURRENT" if _is_current else "LOCKED")
            _s_col = CLR.GREEN if _boss_done else (CLR.CYAN if _is_current else CLR.BORDER2)
            t_draw_badge(screen, _status, TF.BODY_XS, _s_col, _s_col, _cr.x + _cr.w - 100, _y + 6)
            # Stage name + waves
            _name_txt = f"{_stage['name']}  (Waves {_stage['wave_start']}-{_stage['wave_end']})"
            _sn_font = TF.BODY_MD if TF.BODY_MD.size(_name_txt)[0] <= _cr.w - 130 else TF.BODY_SM
            if _sn_font.size(_name_txt)[0] > _cr.w - 130:
                _sn_font = TF.BODY_XS
            screen.blit(_sn_font.render(_name_txt, True, _col), (_cr.x + 16, _y + 6))
            # Boss info
            _boss_txt = f"BOSS: {_stage['boss']}" + ("  DEFEATED" if _boss_done else "")
            _boss_col = CLR.TEXT if _boss_done else CLR.DIM
            screen.blit(TF.BODY_SM.render(_boss_txt, True, _boss_col), (_cr.x + 16, _y + 30))
            # Description
            if _row_h > 60:
                _sd_txt = f"Tier {_stage['enemy_tier']} enemies  -  {_stage['desc']}"
                _sd_font = TF.BODY_XS if TF.BODY_XS.size(_sd_txt)[0] <= _cr.w - 40 else TF.BODY_MICRO
                _dc = CLR.TEXT if (_boss_done or _is_current) else CLR.DIM
                screen.blit(_sd_font.render(_sd_txt, True, _dc), (_cr.x + 16, _y + 50))
        # Footer
        self._footer_rects = t_footer(screen, [("ESC", "Back")])


class DifficultyState(State):
    _DIFF_VALS = [0.5, 1.0, 1.5, 2.0]
    _DIFF_COUNT = 4
    def enter(self, **kwargs):
        _cur_diff = self.app.save_data.get("difficulty", 1.0)
        self.cursor = self._DIFF_VALS.index(_cur_diff) if _cur_diff in self._DIFF_VALS else 1
        self._card_rects = {}; self._footer_rects = []
    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            for ci, r in self._card_rects.items():
                if r.collidepoint(mx, my): self.cursor = ci; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for ci, r in self._card_rects.items():
                if r.collidepoint(mx, my):
                    self.cursor = ci
                    self.app.save_data["difficulty"] = self._DIFF_VALS[ci]; self.app.save_game()
                    self.app.change_state("MENU"); return
            # Footer clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU")
            elif event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % self._DIFF_COUNT
            elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % self._DIFF_COUNT
            elif event.key == pygame.K_RETURN:
                self.app.save_data["difficulty"] = self._DIFF_VALS[self.cursor]; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_1: self.app.save_data["difficulty"] = 0.5; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_2: self.app.save_data["difficulty"] = 1.0; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_3: self.app.save_data["difficulty"] = 1.5; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_4: self.app.save_data["difficulty"] = 2.0; self.app.save_game(); self.app.change_state("MENU")
    def draw(self, screen):
        sd = self.app.save_data
        diff = sd.get("difficulty", 1.0)

        # ── Resource bar + header (no tabs) ──
        t_res_bar(screen, sd)
        t_header(screen, "DIFFICULTY", CLR.CYAN)

        _cr = TL.content_rect()

        # ── Difficulty cards — 4 levels with AI mode ──
        _card_h = 100
        _card_gap = TL.GAP
        _total_h = _card_h * self._DIFF_COUNT + _card_gap * (self._DIFF_COUNT - 1)
        _cards_top = _cr.y + (_cr.h - _total_h) // 2
        _card_w = min(_cr.w - TL.PAD * 2, 1400)
        _card_x = _cr.x + (_cr.w - _card_w) // 2

        _descs = {
            0.5: "Reduced enemy count and damage. Good for learning.",
            1.0: "Standard combat intensity. The intended experience.",
            1.5: "More enemies, more damage, less mercy.",
            2.0: "Maximum threat. Adaptive AI learns your every move.",
        }
        _cards = [
            (0.5, "RECON (EASY)", CLR.GREEN),
            (1.0, "STRIKE (NORMAL)", CLR.CYAN),
            (1.5, "OVERKILL (HARD)", CLR.RED),
            (2.0, "EXTINCTION (NIGHTMARE)", (255, 60, 255)),
        ]

        self._card_rects = {}
        for i, (d, _name, _col) in enumerate(_cards):
            _ry = _cards_top + i * (_card_h + _card_gap)
            _card_r = pygame.Rect(_card_x, _ry, _card_w, _card_h)
            self._card_rects[i] = _card_r
            _is_active = d == diff
            _is_sel = self.cursor == i

            # Card background
            if _is_sel:
                pygame.draw.rect(screen, CLR.mix(_col, 0.08), _card_r, border_radius=4)
                pygame.draw.rect(screen, CLR.mix(_col, 0.4), _card_r, 2, border_radius=4)
                # Left accent
                pygame.draw.rect(screen, _col,
                                 pygame.Rect(_card_r.x, _card_r.y + 4, 5, _card_r.h - 8),
                                 border_radius=2)
            else:
                pygame.draw.rect(screen, CLR.mix(_col, 0.02), _card_r, border_radius=4)
                pygame.draw.rect(screen, CLR.BORDER, _card_r, 1, border_radius=4)

            _draw_col = _col if _is_sel else CLR.mix(_col, 0.65)
            # Name — top section of card
            _ns = TF.TITLE_SM.render(_name, True, _draw_col)
            _name_y = _ry + 12
            screen.blit(_ns, (_card_r.x + 30, _name_y))

            # ACTIVE badge
            if _is_active:
                t_draw_badge(screen, "ACTIVE", TF.BODY_MICRO, _col, _col,
                             _card_r.right - 110, _name_y + 4)

            # AI mode badge — right side, below name
            _ai_mode_key = AI_DIFFICULTY_MAP.get(d, "OFF")
            _ai_mode_info = AI_MODES.get(_ai_mode_key, {})
            _ai_label = f"AI: {_ai_mode_info.get('label', 'OFF')}"
            _ai_color = _ai_mode_info.get("color", (100, 100, 100))
            _ai_desc_col = _ai_color if _is_sel else CLR.mix(tuple(_ai_color), 0.5)
            t_draw_badge(screen, _ai_label, TF.BODY_MICRO, _ai_desc_col, _ai_desc_col,
                         _card_r.right - 200, _name_y + 30)

            # Description — bottom section of card
            _desc_col = CLR.TEXT if _is_sel else CLR.DIM
            _desc_raw = _descs[d]
            _df = TF.BODY_SM if TF.BODY_SM.size(_desc_raw)[0] <= _card_w - 60 else TF.BODY_XS
            screen.blit(_df.render(_desc_raw, True, _desc_col), (_card_r.x + 30, _ry + _card_h - 30))

            # AI algorithm description (when selected)
            if _is_sel and _ai_mode_key != "OFF":
                _ai_algo_desc = _ai_mode_info.get("desc", "")
                _adf = TF.BODY_XS if TF.BODY_XS.size(_ai_algo_desc)[0] <= _card_w - 260 else TF.BODY_MICRO
                _ai_algo_s = _adf.render(_ai_algo_desc, True, _ai_desc_col)
                screen.blit(_ai_algo_s, (_card_r.x + 30, _ry + _card_h - 52))

        self._footer_rects = t_footer(screen, [("UP/DN", "Select"), ("ENTER", "Confirm"), ("1-4", "Quick Select"), ("ESC", "Back")])


class ControlsState(State):
    """Standalone controls/keybindings screen accessible from main menu."""
    def enter(self, **kwargs):
        self._back_rect = None
    def handle_events(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.change_state("MENU")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            if self._back_rect and self._back_rect.collidepoint(mx, my):
                self.app.change_state("MENU")
    def draw(self, screen):
        _cx = TL.W // 2
        t_draw_brackets(screen, pygame.Rect(TL.MARGIN, TL.MARGIN, TL.W - TL.MARGIN * 2, TL.H - TL.MARGIN * 2), CLR.CYAN)
        # Fonts (cached)
        if not hasattr(self, '_f_title'):
            self._f_title = TF.TITLE_LG; self._f_sec = TF.BODY_MD
            self._f_key = TF.BODY_SM; self._f_act = TF.BODY_SM; self._f_dim = TF.BODY_XS
        f_title = self._f_title; f_sec = self._f_sec; f_key = self._f_key; f_act = self._f_act; f_dim = self._f_dim
        # Title
        _ts = f_title.render("CONTROLS", True, CLR.CYAN)
        screen.blit(_ts, (_cx - _ts.get_width() // 2, 60))
        pygame.draw.line(screen, CLR.CYAN, (_cx - 350, 110), (_cx + 350, 110), 1)
        # Panel
        _pw, _ph = 900, 680
        _px = _cx - _pw // 2; _py = 130
        t_draw_panel(screen, pygame.Rect(_px, _py, _pw, _ph))
        # Two columns
        _cl_x = _px + 50; _cr_x = _px + _pw // 2 + 30
        _key_w = 170; _row_h = 34
        # --- Left column: Movement & Combat ---
        _cy = _py + 24
        _sec_s = f_sec.render("MOVEMENT & COMBAT", True, CLR.GOLD)
        screen.blit(_sec_s, (_cl_x, _cy)); _cy += _row_h + 6
        _left_controls = [
            ("W / UP", "Move Up"), ("S / DOWN", "Move Down"),
            ("A / LEFT", "Move Left"), ("D / RIGHT", "Move Right"),
            ("SPACE / CLICK", "Fire Weapon"), ("SHIFT", "Dash"),
            ("1 - 6", "Switch Weapon Slot"), ("Y", "Ultimate Ability"),
            ("ESC", "Pause Game"), ("F11", "Toggle Fullscreen"),
        ]
        for _ck, _ca in _left_controls:
            _cks = f_key.render(_ck, True, CLR.CYAN)
            _cas = f_act.render(_ca, True, CLR.TEXT)
            screen.blit(_cks, (_cl_x, _cy))
            screen.blit(_cas, (_cl_x + _key_w, _cy))
            # Subtle separator
            pygame.draw.line(screen, CLR.mix(CLR.BORDER, 0.3), (_cl_x, _cy + _row_h - 4), (_cl_x + _pw // 2 - 80, _cy + _row_h - 4), 1)
            _cy += _row_h
        # --- Right column: Items & Abilities ---
        _cy2 = _py + 24
        _sec2_s = f_sec.render("ITEMS & ABILITIES", True, CLR.GOLD)
        screen.blit(_sec2_s, (_cr_x, _cy2)); _cy2 += _row_h + 6
        _right_controls = [
            ("Q", "Shield Charge"), ("E", "HP Ration"),
            ("R", "Ammo Refill"), ("T", "Power Surge"),
            ("Y", "Ultimate"),
        ]
        for _ck, _ca in _right_controls:
            _cks = f_key.render(_ck, True, CLR.CYAN)
            _cas = f_act.render(_ca, True, CLR.TEXT)
            screen.blit(_cks, (_cr_x, _cy2))
            screen.blit(_cas, (_cr_x + _key_w, _cy2))
            pygame.draw.line(screen, CLR.mix(CLR.BORDER, 0.3), (_cr_x, _cy2 + _row_h - 4), (_cr_x + _pw // 2 - 80, _cy2 + _row_h - 4), 1)
            _cy2 += _row_h
        # Legacy keys
        _cy2 += 14
        _leg_s = f_sec.render("LEGACY KEYS", True, CLR.DIM)
        screen.blit(_leg_s, (_cr_x, _cy2)); _cy2 += _row_h + 2
        _legacy = [("F1", "HP Ration"), ("F2", "Shield"), ("F3", "Ammo Refill"), ("F4", "Power Surge")]
        for _ck, _ca in _legacy:
            _cks = f_key.render(_ck, True, (80, 100, 130))
            _cas = f_act.render(_ca, True, CLR.DIM)
            screen.blit(_cks, (_cr_x, _cy2))
            screen.blit(_cas, (_cr_x + _key_w, _cy2))
            _cy2 += _row_h - 4
        # HUD note
        _cy2 += 16
        _note = f_dim.render("All abilities also have clickable HUD buttons", True, CLR.DIM)
        screen.blit(_note, (_cr_x, _cy2))
        # Column divider
        pygame.draw.line(screen, CLR.BORDER2, (_px + _pw // 2, _py + 20), (_px + _pw // 2, _py + _ph - 20), 1)
        # Footer
        _bk_w, _bk_h = 200, 40
        _bk_x = _cx - _bk_w // 2; _bk_y = TL.H - 90
        self._back_rect = pygame.Rect(_bk_x, _bk_y, _bk_w, _bk_h)
        pygame.draw.rect(screen, (20, 35, 50), (_bk_x, _bk_y, _bk_w, _bk_h), 0, 5)
        pygame.draw.rect(screen, CLR.CYAN, (_bk_x, _bk_y, _bk_w, _bk_h), 1, 5)
        _bks = f_sec.render("BACK", True, CLR.CYAN)
        screen.blit(_bks, (_bk_x + _bk_w // 2 - _bks.get_width() // 2, _bk_y + 8))
        _esc_s = f_dim.render("[ESC] Return to Menu", True, CLR.DIM)
        screen.blit(_esc_s, (_cx - _esc_s.get_width() // 2, _bk_y + _bk_h + 8))


class GuideState(State):
    """Multi-page tutorial/guide explaining all game systems."""
    PAGES = [
        {
            "title": "GETTING STARTED",
            "sections": [
                ("YOUR MISSION", [
                    "Survive 200 waves of increasingly difficult enemies.",
                    "Defeat bosses every 5 waves to unlock new ships and weapons.",
                    "Spend credits at the Shop to upgrade your permanent stats.",
                    "Each run gets harder, but you get stronger between runs.",
                ]),
                ("WAVE FLOW", [
                    "COMBAT: Destroy all enemies to complete the wave.",
                    "EXPLORE: After combat, collect pickups and recover.",
                    "BOSS: Every 5th wave features a powerful boss fight.",
                    "Tip: Complete wave objectives for bonus credits!",
                ]),
                ("CONTROLS", [
                    "WASD / Arrows: Move your ship",
                    "SPACE / Left Click: Fire weapon",
                    "SHIFT: Dash (brief invincibility)",
                    "1-6: Switch weapon slot    Y: Ultimate ability",
                    "Q/E/R/T: Use supply items (Shield/HP/Ammo/Power)",
                ]),
            ]
        },
        {
            "title": "COMBAT & WEAPONS",
            "sections": [
                ("DAMAGE TYPES", [
                    "KINETIC: Standard rounds. Strong vs Swarm armor.",
                    "ENERGY: Plasma/laser. Strong vs Shielded enemies.",
                    "EXPLOSIVE: Rockets/bombs. Strong vs Armored foes.",
                    "ELEMENTAL: Poison/ice/fire. Versatile, no immunities.",
                ]),
                ("ARMOR SYSTEM", [
                    "Enemies have armor types that resist certain damage.",
                    "IMMUNE (gray text): 0% damage. Switch weapons!",
                    "RESIST (orange text): Reduced damage. Still works.",
                    "WEAK! (yellow text): Bonus damage. Exploit this!",
                    "Tip: Check boss weakness hints on the HP bar.",
                ]),
                ("WEAPON SLOTS", [
                    "Equip up to 6 weapons in the Armory before deploying.",
                    "Mix damage types to handle all armor types.",
                    "Upgrade weapons for more damage, fire rate, and perks.",
                    "Special ammo types: pierce, AoE, burn, poison, stun.",
                ]),
            ]
        },
        {
            "title": "PROGRESSION",
            "sections": [
                ("CURRENCIES", [
                    "Credits: Buy permanent upgrades at the Shop.",
                    "Scraps: Earn from kills. Used for weapon upgrades.",
                    "Data Cores: Rare drops. Unlock advanced research.",
                    "Celestial Materials: Craft powerful items at Workshop.",
                ]),
                ("MENUS OVERVIEW", [
                    "SHOP: Permanent stat upgrades (HP, speed, ammo, etc).",
                    "ARMORY: Equip & upgrade weapons, set loadouts.",
                    "GARAGE: Choose chassis (ship). Bosses unlock new ones.",
                    "RESEARCH: Unlock weapon perks and synergy bonuses.",
                    "WORKSHOP: Craft items from celestial materials.",
                    "LIBRARY: View discovered enemy types and stats.",
                ]),
                ("BOSS UNLOCKS", [
                    "Wave 5 Sentinel: Unlocks Berserker + Tesla Coil.",
                    "Wave 10 Ironclad: Unlocks Wraith + Missile Pod.",
                    "Wave 15 Wraith Queen: Unlocks Drone Commander.",
                    "Wave 20 Hive Mind: Unlocks Titan + Nuke Launcher.",
                    "Wave 25 Overlord: Final boss of first cycle.",
                ]),
            ]
        },
        {
            "title": "ADVANCED SYSTEMS",
            "sections": [
                ("WAVE CURSES", [
                    "Every 3 waves (non-boss), choose a risk-reward curse.",
                    "Curses make combat harder but give bonus rewards.",
                    "Bullet Hell: 2x enemy fire, +50% credits.",
                    "Glass Cannon: 2x damage but only 1 HP!",
                    "Famine: No ammo pickups, but kills refund ammo.",
                    "Press ESC or 3 to skip the curse selection.",
                ]),
                ("RUN PERKS", [
                    "During explore phases, choose 1 of 3 random perks.",
                    "Perks stack and persist until death.",
                    "Ricochet, Vampiric, Overclock, Armor Pierce, and more.",
                    "Perks reset on death. Each run is a fresh build!",
                ]),
                ("ENEMY ESCALATION", [
                    "Wave 10+: Enemies dodge your bullets.",
                    "Wave 20+: Elite enemies gain special affixes.",
                    "Wave 25+: Enemies adapt to your most-used damage type.",
                    "Tip: Vary your damage types to counter adaptation!",
                ]),
            ]
        },
        {
            "title": "TIPS & STRATEGIES",
            "sections": [
                ("SURVIVAL TIPS", [
                    "Dash gives brief invincibility. Use it to dodge!",
                    "Hardlight Plate absorbs one hit per wave. Upgrade it!",
                    "Keep multiple damage types equipped for bosses.",
                    "Ammo is scarce between waves. Manage it carefully.",
                    "Complete objectives for streak bonuses (+50 credits each).",
                ]),
                ("BOSS STRATEGIES", [
                    "Check the weakness hint below the boss HP bar.",
                    "Bosses pause briefly between phases. Use that window!",
                    "Phase 2 (60% HP) and 3 (30% HP) add new attacks.",
                    "Later bosses summon minions. Clear them for pickups.",
                    "After wave 25, bosses cycle with higher stats.",
                ]),
                ("ECONOMY", [
                    "Focus early credits on HP, Speed, and Ammo upgrades.",
                    "Unlock weapons before upgrading them heavily.",
                    "Celestial materials from asteroids (30%) and elites (50%).",
                    "Workshop recipes can give powerful one-time boosts.",
                    "Run modifiers (M key in menu) add challenge for rewards.",
                ]),
            ]
        },
    ]

    def enter(self, **kwargs):
        self._page = 0
        self._back_rect = None
        self._prev_rect = None
        self._next_rect = None

    def handle_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.change_state("MENU")
            elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                self._page = max(0, self._page - 1)
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                self._page = min(len(self.PAGES) - 1, self._page + 1)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            if self._back_rect and self._back_rect.collidepoint(mx, my):
                self.app.change_state("MENU")
            elif self._prev_rect and self._prev_rect.collidepoint(mx, my):
                self._page = max(0, self._page - 1)
            elif self._next_rect and self._next_rect.collidepoint(mx, my):
                self._page = min(len(self.PAGES) - 1, self._page + 1)

    def draw(self, screen):
        _cx = TL.W // 2
        t_draw_brackets(screen, pygame.Rect(TL.MARGIN, TL.MARGIN, TL.W - TL.MARGIN * 2, TL.H - TL.MARGIN * 2), CLR.GREEN)
        # Cache fonts
        if not hasattr(self, '_gf_title'):
            self._gf_title = TF.TITLE_LG; self._gf_sec = TF.BODY_MD
            self._gf_body = TF.BODY_SM; self._gf_hint = TF.BODY_XS
        _ft = self._gf_title; _fs = self._gf_sec; _fb = self._gf_body; _fh = self._gf_hint
        # Page data
        _pg = self.PAGES[self._page]
        # Title
        _ts = _ft.render(f"GUIDE: {_pg['title']}", True, CLR.GREEN)
        screen.blit(_ts, (_cx - _ts.get_width() // 2, 50))
        # Page indicator
        _pi_txt = f"PAGE {self._page + 1} / {len(self.PAGES)}"
        _pi = _fh.render(_pi_txt, True, CLR.DIM)
        screen.blit(_pi, (_cx - _pi.get_width() // 2, 50 + _ts.get_height() + 4))
        pygame.draw.line(screen, CLR.GREEN, (_cx - 400, 108), (_cx + 400, 108), 1)
        # Content panel
        _pw, _ph = 1100, 720
        _px = _cx - _pw // 2; _py = 120
        t_draw_panel(screen, pygame.Rect(_px, _py, _pw, _ph))
        # Render sections
        _sy = _py + 20
        _sections = _pg["sections"]
        _sec_h = max(180, (_ph - 40) // max(1, len(_sections)))
        for _sec_title, _sec_lines in _sections:
            # Section header
            _sh_s = _fs.render(_sec_title, True, CLR.GOLD)
            screen.blit(_sh_s, (_px + 40, _sy))
            _sy += 32
            pygame.draw.line(screen, CLR.mix(CLR.GOLD, 0.3), (_px + 40, _sy), (_px + _pw - 40, _sy), 1)
            _sy += 8
            # Section body lines (word-wrap if too wide)
            _text_max_w = _pw - 120
            _wrap = self.app.ui.wrap_text
            for _line in _sec_lines:
                if _fb.size(_line)[0] <= _text_max_w:
                    screen.blit(_fb.render(_line, True, CLR.TEXT), (_px + 60, _sy))
                    _sy += 26
                else:
                    _wlines = _wrap(_fb, _line, _text_max_w)
                    for _wl in _wlines:
                        screen.blit(_fb.render(_wl, True, CLR.TEXT), (_px + 60, _sy))
                        _sy += 24
            _sy += 16
        # Navigation buttons
        _nav_y = TL.H - 80
        # Prev
        if self._page > 0:
            _prev_w, _prev_h = 160, 40
            _prev_x = _cx - 300
            self._prev_rect = pygame.Rect(_prev_x, _nav_y, _prev_w, _prev_h)
            pygame.draw.rect(screen, (20, 35, 50), self._prev_rect, 0, 5)
            pygame.draw.rect(screen, CLR.CYAN, self._prev_rect, 1, 5)
            _ps = _fs.render("< PREV", True, CLR.CYAN)
            screen.blit(_ps, (_prev_x + _prev_w // 2 - _ps.get_width() // 2, _nav_y + 8))
        else:
            self._prev_rect = None
        # Next
        if self._page < len(self.PAGES) - 1:
            _next_w, _next_h = 160, 40
            _next_x = _cx + 140
            self._next_rect = pygame.Rect(_next_x, _nav_y, _next_w, _next_h)
            pygame.draw.rect(screen, (20, 35, 50), self._next_rect, 0, 5)
            pygame.draw.rect(screen, CLR.CYAN, self._next_rect, 1, 5)
            _ns = _fs.render("NEXT >", True, CLR.CYAN)
            screen.blit(_ns, (_next_x + _next_w // 2 - _ns.get_width() // 2, _nav_y + 8))
        else:
            self._next_rect = None
        # Back button
        _bk_w, _bk_h = 140, 40
        _bk_x = _cx - _bk_w // 2; _bk_y = _nav_y
        self._back_rect = pygame.Rect(_bk_x, _bk_y, _bk_w, _bk_h)
        pygame.draw.rect(screen, (20, 35, 50), self._back_rect, 0, 5)
        pygame.draw.rect(screen, CLR.GREEN, self._back_rect, 1, 5)
        _bks = _fs.render("BACK", True, CLR.GREEN)
        screen.blit(_bks, (_bk_x + _bk_w // 2 - _bks.get_width() // 2, _bk_y + 8))
        # Footer hints
        t_footer(screen, [("A/D", "Page"), ("ESC", "Back")])


class MainMenuState(State):
    def enter(self, **kwargs):
        self.cursor = 10
        self.save_flash = 0
        self.reset_confirm = 0
        self._click_rects = {}  # cursor_idx -> Rect
        self._footer_rects = []
    def _max_items(self):
        cp = self.app.save_data.get("checkpoint_wave", 1)
        return 14 if cp > 1 else 13
    def handle_events(self, event):
        if event.type == pygame.KEYDOWN:
            diff = self.app.save_data.get("difficulty", 1.0)
            cp = self.app.save_data.get("checkpoint_wave", 1)
            max_i = self._max_items()
            if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % max_i
            elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % max_i
            elif event.key == pygame.K_RETURN:
                actions = {0:"SHOP",1:"ARMORY",2:"GARAGE",3:"RESEARCH_TREE",4:"CAMPAIGN",5:"LIBRARY",6:"ROADMAP",7:"DIFFICULTY",9:"CODEX",10:"GUIDE"}
                if self.cursor in actions:
                    self.app.change_state(actions[self.cursor])
                elif self.cursor == 8:
                    # Boss Rush — set mode and start
                    self.app.save_data["game_mode"] = "boss_rush"; self.app.save_game()
                    self.app.change_state("PLAYING", diff=diff, start_wave=1)
                elif self.cursor == 11:
                    self.app.save_data["game_mode"] = "campaign"
                    self.app.save_data.pop("active_campaign", None)
                    self.app.save_data.pop("active_mission", None)
                    self.app.save_game()
                    self.app.change_state("PLAYING", diff=diff, start_wave=cp)
                elif self.cursor == 12 and cp > 1:
                    self.app.save_data["game_mode"] = "campaign"
                    self.app.save_data.pop("active_campaign", None)
                    self.app.save_data.pop("active_mission", None)
                    self.app.save_data["checkpoint_wave"] = 1
                    self.app.save_game()
                    self.app.change_state("PLAYING", diff=diff, start_wave=1)
                elif self.cursor == self._max_items() - 1:
                    self.app.change_state("QUIT_CONFIRM")
            elif event.key == pygame.K_s: self.app.change_state("SHOP")
            elif event.key == pygame.K_a: self.app.change_state("ARMORY")
            elif event.key == pygame.K_g: self.app.change_state("GARAGE")
            elif event.key == pygame.K_w: self.app.change_state("RESEARCH_TREE")
            elif event.key == pygame.K_c: self.app.change_state("CAMPAIGN")
            elif event.key == pygame.K_b: self.app.change_state("LIBRARY")
            elif event.key == pygame.K_x: self.app.change_state("CODEX")
            elif event.key == pygame.K_r: self.app.change_state("ROADMAP")
            elif event.key == pygame.K_d: self.app.change_state("DIFFICULTY")
            elif event.key == pygame.K_SPACE:
                self.app.save_data["game_mode"] = "campaign"
                self.app.save_data.pop("active_campaign", None)
                self.app.save_data.pop("active_mission", None)
                self.app.save_game()
                self.app.change_state("PLAYING", diff=diff, start_wave=cp)
            elif event.key == pygame.K_F5:
                self.app.save_game(); self.save_flash = 90
            elif event.key == pygame.K_F9:
                self.app.load_data(); self.save_flash = 90
            elif event.key == pygame.K_m:
                # Toggle run modifier selection
                _best = self.app.save_data.get("run_history", {}).get("best_wave", 0)
                _available = [k for k, v in RUN_MODIFIERS.items() if v["unlock_wave"] <= _best]
                if _available:
                    _active = self.app.save_data.get("active_run_modifiers", [])
                    # Cycle: add next available or clear if all active
                    _not_active = [k for k in _available if k not in _active]
                    if _not_active and len(_active) < 2:
                        _active.append(_not_active[0])
                    else:
                        _active = []
                    self.app.save_data["active_run_modifiers"] = _active
                    self.app.save_game()
            elif event.key == pygame.K_TAB:
                self.app.change_state("CONTROLS")
            elif event.key == pygame.K_h:
                self.app.change_state("GUIDE")
            elif event.key == pygame.K_t:
                diff = self.app.save_data.get("difficulty", 1.0)
                self.app.change_state("TEST_ARENA", diff=diff, start_wave=1)
            elif event.key == pygame.K_q:
                self.app.change_state("QUIT_CONFIRM")
            elif event.key == pygame.K_ESCAPE:
                self.app.change_state("QUIT_CONFIRM")
            elif event.key == pygame.K_DELETE:
                if self.reset_confirm > 0:
                    self.app.reset_all_progress()
                    self.reset_confirm = 0; self.save_flash = 90
                else:
                    self.reset_confirm = 120
        elif event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            for idx, rect in self._click_rects.items():
                if rect.collidepoint(mx, my):
                    self.cursor = idx; break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for idx, rect in self._click_rects.items():
                if rect.collidepoint(mx, my):
                    self.cursor = idx
                    # Simulate ENTER
                    fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                    self.handle_events(fake)
                    return
            # Footer clicks
            _footer_key_map = {"ENTER": pygame.K_RETURN, "F5": pygame.K_F5,
                               "F9": pygame.K_F9, "DEL": pygame.K_DELETE,
                               "TAB": pygame.K_TAB, "Q": pygame.K_q, "T": pygame.K_t, "F11": pygame.K_F11}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
    def draw(self, screen):
        sd = self.app.save_data
        cursor = self.cursor
        cp = sd.get("checkpoint_wave", 1)
        _cx = TL.W // 2

        # ── Corner brackets ──
        t_draw_brackets(screen, pygame.Rect(TL.MARGIN, TL.MARGIN,
                        TL.W - TL.MARGIN * 2, TL.H - TL.MARGIN * 2), CLR.CYAN)

        # ── Title ──
        _ts = TF.TITLE_XL.render("BIT BLASTER 2.0", True, CLR.CYAN)
        screen.blit(_ts, (_cx - _ts.get_width() // 2, 60))
        _sub = TF.BODY_XS.render("NEURAL LINK ONLINE", True, CLR.DIM)
        screen.blit(_sub, (_cx - _sub.get_width() // 2, 60 + _ts.get_height() + 6))

        # ── Divider below title ──
        _div_y = 60 + _ts.get_height() + 6 + _sub.get_height() + 14
        pygame.draw.line(screen, CLR.BORDER, (_cx - 300, _div_y), (_cx + 300, _div_y), 1)

        # ── Resource summary - 2 columns ──
        _ry = _div_y + 16
        _lx = _cx - 380
        _rx = _cx + 40
        _cw = 360
        t_stat_row(screen, _lx, _ry, _cw, "CREDITS", f'{sd["credits"]:,}', value_color=CLR.GOLD)
        t_stat_row(screen, _lx, _ry + 36, _cw, "SCRAPS", f'{sd["scraps"]:,}', value_color=CLR.RES_SCRAPS)
        t_stat_row(screen, _lx, _ry + 72, _cw, "CORES", str(sd["data_cores"]), value_color=CLR.RED)
        _inv = sd.get("celestial_inventory", {}); _total_mats = sum(_inv.values())
        t_stat_row(screen, _lx, _ry + 108, _cw, "MATERIALS", str(_total_mats), value_color=CLR.BLUE)

        diff = sd.get("difficulty", 1.0)
        _dn = {0.5: "RECON", 1.0: "STRIKE", 1.5: "OVERKILL", 2.0: "EXTINCTION"}.get(diff, "CUSTOM")
        _dc = {0.5: CLR.GREEN, 1.0: CLR.CYAN, 1.5: CLR.RED, 2.0: (255, 60, 255)}.get(diff, CLR.TEXT)
        t_stat_row(screen, _rx, _ry, _cw, "DIFFICULTY", _dn, value_color=_dc)
        t_stat_row(screen, _rx, _ry + 36, _cw, "CHASSIS", sd["current_chassis"], value_color=CLR.CYAN)
        t_stat_row(screen, _rx, _ry + 72, _cw, "COPILOT", sd["current_copilot"], value_color=CLR.PURPLE)
        if cp > 1:
            t_stat_row(screen, _rx, _ry + 108, _cw, "CHECKPOINT", f"WAVE {cp}", value_color=CLR.GOLD)

        # ── Ship preview ──
        _chassis_lvl = sd.get("chassis_levels", {}).get(sd["current_chassis"], 1)
        _sprite = get_sprite("chassis", sd["current_chassis"], level=_chassis_lvl)
        if _sprite:
            _preview = pygame.transform.scale(_sprite, (120, 120))
            screen.blit(_preview, (_cx - 60, _ry + 150))

        # ── Navigation divider ──
        _nav_div_y = _ry + 290
        pygame.draw.line(screen, CLR.BORDER, (_cx - 300, _nav_div_y), (_cx + 300, _nav_div_y), 1)

        # ── Navigation grid - two columns ──
        _nav_y = _nav_div_y + 18
        _item_h = 52
        _nav_items_l = [("SHOP", CLR.CYAN), ("ARMORY", CLR.ORANGE),
                        ("GARAGE", CLR.GREEN), ("RESEARCH", CLR.PURPLE),
                        ("CAMPAIGN", CLR.ORANGE)]
        _nav_items_r = [("LIBRARY", CLR.BLUE), ("ROADMAP", CLR.GOLD),
                        ("DIFFICULTY", _dc), ("BOSS RUSH", CLR.ORANGE),
                        ("CODEX", CLR.GOLD), ("GUIDE", CLR.GREEN)]

        self._click_rects = {}
        for i, (_label, _col) in enumerate(_nav_items_l):
            _iy = _nav_y + i * _item_h
            _ir = pygame.Rect(_lx, _iy, _cw, _item_h - 4)
            t_menu_item(screen, _ir, _label, _col, cursor == i)
            self._click_rects[i] = _ir

        for i, (_label, _col) in enumerate(_nav_items_r):
            _iy = _nav_y + i * _item_h
            _idx = i + len(_nav_items_l)
            _ir = pygame.Rect(_rx, _iy, _cw, _item_h - 4)
            t_menu_item(screen, _ir, _label, _col, cursor == _idx)
            self._click_rects[_idx] = _ir

        # ── Deploy button area ──
        _deploy_y = _nav_y + max(len(_nav_items_l), len(_nav_items_r)) * _item_h + 20
        pygame.draw.line(screen, CLR.BORDER, (_cx - 300, _deploy_y - 10), (_cx + 300, _deploy_y - 10), 1)
        _pulse = abs(math.sin(pygame.time.get_ticks() * 0.003))
        _is_deploy_sel = cursor == 11
        _btn_w = 500
        _btn_h = 56
        _btn_x = _cx - _btn_w // 2

        if cp > 1:
            _deploy_label = f"RESUME WAVE {cp}"
        else:
            _deploy_label = "DEPLOY"

        # Deploy button
        _deploy_r = pygame.Rect(_btn_x, _deploy_y, _btn_w, _btn_h)
        if _is_deploy_sel:
            _g_alpha = 0.15 + 0.08 * _pulse
            pygame.draw.rect(screen, CLR.mix(CLR.GREEN, _g_alpha), _deploy_r, border_radius=4)
            pygame.draw.rect(screen, CLR.GREEN, _deploy_r, 2, border_radius=4)
            pygame.draw.rect(screen, CLR.GREEN, pygame.Rect(_btn_x, _deploy_y + 4, 5, _btn_h - 8), border_radius=2)
        else:
            pygame.draw.rect(screen, CLR.mix(CLR.GREEN, 0.04), _deploy_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(CLR.GREEN, 0.2), _deploy_r, 1, border_radius=4)
        _dc2 = CLR.GREEN if _is_deploy_sel else CLR.mix(CLR.GREEN, 0.65)
        _ds = TF.TITLE_MD.render(_deploy_label, True, _dc2)
        screen.blit(_ds, (_cx - _ds.get_width() // 2, _deploy_y + (_btn_h - _ds.get_height()) // 2))
        self._click_rects[11] = _deploy_r

        # NEW GAME (only if checkpoint)
        if cp > 1:
            _new_y = _deploy_y + _btn_h + 10
            _is_new_sel = cursor == 12
            _new_r = pygame.Rect(_cx - 120, _new_y, 240, 36)
            if _is_new_sel:
                pygame.draw.rect(screen, CLR.mix(CLR.CYAN, 0.08), _new_r, border_radius=4)
                pygame.draw.rect(screen, CLR.CYAN, _new_r, 1, border_radius=4)
            _nc = CLR.CYAN if _is_new_sel else CLR.DIM
            _ns = TF.BODY_SM.render("NEW GAME", True, _nc)
            screen.blit(_ns, (_cx - _ns.get_width() // 2, _new_y + 8))
            self._click_rects[12] = _new_r
            _quit_y = _new_y + 46
            _quit_idx = 13
        else:
            _quit_y = _deploy_y + _btn_h + 18
            _quit_idx = 12

        # Quit option
        _is_quit_sel = cursor == _quit_idx
        _quit_r = pygame.Rect(_cx - 120, _quit_y, 240, 36)
        if _is_quit_sel:
            pygame.draw.rect(screen, CLR.mix(CLR.RED, 0.08), _quit_r, border_radius=4)
            pygame.draw.rect(screen, CLR.RED, _quit_r, 1, border_radius=4)
        _qc = CLR.RED if _is_quit_sel else CLR.mix(CLR.RED, 0.6)
        _qs = TF.BODY_SM.render("QUIT GAME", True, _qc)
        screen.blit(_qs, (_cx - _qs.get_width() // 2, _quit_y + 8))
        self._click_rects[_quit_idx] = _quit_r

        # Active run modifiers display
        _active_mods = sd.get("active_run_modifiers", [])
        _best_w = sd.get("run_history", {}).get("best_wave", 0)
        _avail_mods = [k for k, v in RUN_MODIFIERS.items() if v["unlock_wave"] <= _best_w]
        if _avail_mods:
            _mod_y = _quit_y + 50
            _mod_label = "MODIFIERS [M]:"
            if _active_mods:
                _mod_names = ", ".join(RUN_MODIFIERS[m]["label"] for m in _active_mods if m in RUN_MODIFIERS)
                _mod_label += f"  {_mod_names}"
            else:
                _mod_label += "  NONE"
            _ms = TF.BODY_XS.render(_mod_label, True, CLR.ORANGE if _active_mods else CLR.DIM)
            screen.blit(_ms, (_cx - _ms.get_width() // 2, _mod_y))

        # Save/Reset flash
        if self.save_flash > 0:
            self.save_flash -= 1
            _fs = TF.BODY_SM.render("PROGRESS SAVED", True, CLR.GREEN)
            screen.blit(_fs, (_cx - _fs.get_width() // 2, TL.H - 100))
        if self.reset_confirm > 0:
            self.reset_confirm -= 1
            _rs = TF.BODY_SM.render("PRESS DELETE AGAIN TO CONFIRM RESET", True, CLR.RED)
            screen.blit(_rs, (_cx - _rs.get_width() // 2, TL.H - 100))

        # Footer
        self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Select"), ("F5", "Save"),
                          ("F9", "Load"), ("TAB", "Controls"), ("H", "Guide"), ("T", "Test Arena"), ("Q", "Quit"), ("F11", "Fullscreen")])


# =====================================================================
#  LIST + DETAIL SCREENS
# =====================================================================

class ShopState(State):
    TAB_COUNT = 7
    SHIP_KEYS = ["health", "speed", "dash", "ammo", "magnet", "hardlight", "regen"]
    COMBAT_KEYS = ["scrapper", "thrift", "overcharge", "bargain", "credit_boost", "crit", "mat_find", "multi_drop"]
    GEAR_KEYS = list(SHOP_EQUIPMENT.keys())
    ALIEN_KEYS = list(SHOP_ALIEN_TECH.keys())
    SUPPLY_KEYS = list(SHOP_SUPPLIES.keys())
    MERC_KEYS = list(SHOP_MERCS.keys())
    def enter(self, **kwargs):
        self.cursor = 0; self.tab = 0; self.msg = ""; self.msg_timer = 0
        self._row_rects = {}; self._tab_rects = {}; self._footer_rects = []
    def _tab_keys(self):
        if self.tab == 0: return self.SHIP_KEYS
        elif self.tab == 1: return self.COMBAT_KEYS
        elif self.tab == 3: return self.GEAR_KEYS
        elif self.tab == 4: return self.ALIEN_KEYS
        elif self.tab == 5: return self.SUPPLY_KEYS
        elif self.tab == 6: return self.MERC_KEYS
        return []
    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            if self.tab in (0, 1, 3, 4, 5, 6):
                for ri, r in self._row_rects.items():
                    if r.collidepoint(mx, my): self.cursor = ri; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for ti, r in self._tab_rects.items():
                if r.collidepoint(mx, my):
                    self.tab = ti
                    _keys = self._tab_keys()
                    if _keys: self.cursor = min(self.cursor, len(_keys) - 1)
                    else: self.cursor = 0
                    return
            if self.tab in (0, 1, 3, 4, 5, 6):
                for ri, r in self._row_rects.items():
                    if r.collidepoint(mx, my):
                        self.cursor = ri
                        fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(fake); return
            elif self.tab == 2:
                fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                self.handle_events(fake); return
            # Footer clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN, "L/R": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            d = -1 if event.button == 4 else 1
            keys = self._tab_keys()
            if keys: self.cursor = max(0, min(len(keys) - 1, self.cursor + d))
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU"); self.app.save_game()
            elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
                self.tab = (self.tab + 1) % self.TAB_COUNT
                _keys = self._tab_keys()
                if _keys: self.cursor = min(self.cursor, len(_keys) - 1)
                else: self.cursor = 0
            elif event.key == pygame.K_LEFT:
                self.tab = (self.tab - 1) % self.TAB_COUNT
                _keys = self._tab_keys()
                if _keys: self.cursor = min(self.cursor, len(_keys) - 1)
                else: self.cursor = 0
            elif self.tab == 2:
                if event.key == pygame.K_RETURN:
                    cur_lvl = self.app.save_data.get("drone_level", 0)
                    if cur_lvl < DRONE_MAX_LEVEL:
                        next_lvl = cur_lvl + 1
                        cost = DRONE_LEVELS[next_lvl]["cost"]
                        if self.app.save_data["credits"] >= cost:
                            self.app.save_data["credits"] -= cost; self.app.save_data["drone_level"] = next_lvl
                            _msg = f"DRONE BAY INSTALLED! Lv.{next_lvl}" if cur_lvl == 0 else f"DRONES UPGRADED to Lv.{next_lvl}!"
                            self.msg = _msg; self.msg_timer = 90; self.app.save_game()
                        else:
                            deficit = cost - self.app.save_data["credits"]
                            self.msg = f"NEED {deficit} MORE CREDITS (have {self.app.save_data['credits']})"; self.msg_timer = 60
                    else:
                        self.msg = "DRONES MAXED OUT"; self.msg_timer = 60
            elif self.tab in (0, 1):
                keys_list = self._tab_keys()
                if not keys_list: return
                if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % len(keys_list)
                elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % len(keys_list)
                elif event.key == pygame.K_RETURN:
                    k = keys_list[self.cursor]; max_lvl = PERM_UPGRADES[k].get("max_level", 99)
                    if self.app.save_data["perm_levels"][k] >= max_lvl:
                        self.msg = "MAX LEVEL REACHED"; self.msg_timer = 60; return
                    # Research gate check
                    _gate = SHOP_RESEARCH_GATES.get(k)
                    if _gate and _gate not in self.app.save_data.get("researched_items", []):
                        self.msg = f"REQUIRES RESEARCH: {_gate}"; self.msg_timer = 90; return
                    cost = self.app.get_cost(k)
                    if self.app.save_data["credits"] >= cost:
                        self.app.save_data["credits"] -= cost; self.app.save_data["perm_levels"][k] += 1
                        lvl = self.app.save_data["perm_levels"][k]
                        self.msg = f"UPGRADED: {PERM_UPGRADES[k]['name']} to Lv.{lvl}!"; self.msg_timer = 90
                    else:
                        deficit = cost - self.app.save_data["credits"]
                        self.msg = f"NEED {deficit} MORE CREDITS"; self.msg_timer = 60
                elif event.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6,pygame.K_7,pygame.K_8]:
                    ki = event.key - pygame.K_1; keys = self._tab_keys()
                    if 0 <= ki < len(keys):
                        k = keys[ki]; max_lvl = PERM_UPGRADES[k].get("max_level", 99)
                        if self.app.save_data["perm_levels"][k] >= max_lvl:
                            self.msg = "MAX LEVEL REACHED"; self.msg_timer = 60; return
                        _gate = SHOP_RESEARCH_GATES.get(k)
                        if _gate and _gate not in self.app.save_data.get("researched_items", []):
                            self.msg = f"REQUIRES RESEARCH: {_gate}"; self.msg_timer = 90; return
                        cost = self.app.get_cost(k)
                        if self.app.save_data["credits"] >= cost:
                            self.app.save_data["credits"] -= cost; self.app.save_data["perm_levels"][k] += 1
                            lvl = self.app.save_data["perm_levels"][k]
                            self.msg = f"UPGRADED: {PERM_UPGRADES[k]['name']} to Lv.{lvl}!"; self.msg_timer = 90
            elif self.tab == 3:
                keys_list = self.GEAR_KEYS
                if not keys_list: return
                if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % len(keys_list)
                elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % len(keys_list)
                elif event.key == pygame.K_RETURN:
                    k = keys_list[self.cursor]; sd = self.app.save_data
                    _disc = sd.get("discovered_shop_items", [])
                    if k not in _disc:
                        self.msg = "NOT YET DISCOVERED"; self.msg_timer = 60; return
                    _item = SHOP_EQUIPMENT[k]
                    _equip_lvls = sd.get("equipment_levels", {})
                    _cur_lvl = _equip_lvls.get(k, 0)
                    if _cur_lvl >= _item["max_level"]:
                        self.msg = "MAX LEVEL"; self.msg_timer = 60; return
                    _cost = _item["cost"] * (_cur_lvl + 1)
                    if sd["credits"] < _cost:
                        self.msg = f"NEED {_cost - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                    sd["credits"] -= _cost
                    _equip_lvls[k] = _cur_lvl + 1; sd["equipment_levels"] = _equip_lvls
                    self.msg = f"PURCHASED: {_item['name']} Lv.{_cur_lvl+1}!"; self.msg_timer = 90
                    self.app.save_game()
            elif self.tab == 4:
                keys_list = self.ALIEN_KEYS
                if not keys_list: return
                if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % len(keys_list)
                elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % len(keys_list)
                elif event.key == pygame.K_RETURN:
                    k = keys_list[self.cursor]; sd = self.app.save_data
                    _disc = sd.get("discovered_shop_items", [])
                    if k not in _disc:
                        self.msg = "NOT YET DISCOVERED"; self.msg_timer = 60; return
                    _item = SHOP_ALIEN_TECH[k]
                    _alien_lvls = sd.get("alien_tech_levels", {})
                    _cur_lvl = _alien_lvls.get(k, 0)
                    if _cur_lvl >= _item["max_level"]:
                        self.msg = "MAX LEVEL"; self.msg_timer = 60; return
                    _cost = _item["cost"] * (_cur_lvl + 1)
                    if sd["credits"] < _cost:
                        self.msg = f"NEED {_cost - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                    sd["credits"] -= _cost
                    _alien_lvls[k] = _cur_lvl + 1; sd["alien_tech_levels"] = _alien_lvls
                    self.msg = f"ACQUIRED: {_item['name']} Lv.{_cur_lvl+1}!"; self.msg_timer = 90
                    self.app.save_game()
            elif self.tab == 5:
                keys_list = self.SUPPLY_KEYS
                if not keys_list: return
                if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % len(keys_list)
                elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % len(keys_list)
                elif event.key == pygame.K_RETURN:
                    k = keys_list[self.cursor]; sd = self.app.save_data
                    _disc = sd.get("discovered_shop_items", [])
                    if k not in _disc:
                        self.msg = "NOT YET DISCOVERED"; self.msg_timer = 60; return
                    _item = SHOP_SUPPLIES[k]
                    _purchased = sd.get("purchased_supplies", {})
                    _cur_qty = _purchased.get(k, 0)
                    if _cur_qty >= _item["max_qty"]:
                        self.msg = "MAX QUANTITY FOR THIS RUN"; self.msg_timer = 60; return
                    _cost = _item["cost"]
                    if sd["credits"] < _cost:
                        self.msg = f"NEED {_cost - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                    sd["credits"] -= _cost
                    _purchased[k] = _cur_qty + 1; sd["purchased_supplies"] = _purchased
                    self.msg = f"STOCKED: {_item['name']} ({_cur_qty+1}/{_item['max_qty']})"; self.msg_timer = 90
                    self.app.save_game()
            elif self.tab == 6:
                keys_list = self.MERC_KEYS
                if not keys_list: return
                if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % len(keys_list)
                elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % len(keys_list)
                elif event.key == pygame.K_RETURN:
                    k = keys_list[self.cursor]; sd = self.app.save_data
                    _disc = sd.get("discovered_shop_items", [])
                    if k not in _disc:
                        self.msg = "NOT YET DISCOVERED"; self.msg_timer = 60; return
                    _item = SHOP_MERCS[k]
                    _purchased = sd.get("purchased_supplies", {})
                    _cur_qty = _purchased.get(k, 0)
                    if _cur_qty >= _item["max_qty"]:
                        self.msg = "ALREADY HIRED FOR THIS RUN"; self.msg_timer = 60; return
                    _cost = _item["cost"]
                    if sd["credits"] < _cost:
                        self.msg = f"NEED {_cost - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                    sd["credits"] -= _cost
                    _purchased[k] = _cur_qty + 1; sd["purchased_supplies"] = _purchased
                    self.msg = f"HIRED: {_item['name']}!"; self.msg_timer = 90
                    self.app.save_game()
    def draw(self, screen):
        ui = self.app.ui; L = ui.layout
        sd = self.app.save_data
        _credits = sd["credits"]

        # ── Resource bar + header with tabs ──
        t_res_bar(screen, sd)
        _tab_data = [("SHIP", CLR.BLUE), ("COMBAT", CLR.ORANGE), ("DRONES", CLR.GOLD),
                     ("GEAR", CLR.GREEN), ("ALIEN TECH", CLR.PURPLE), ("SUPPLIES", CLR.CYAN),
                     ("MERCENARIES", CLR.RED)]
        t_header(screen, "SHOP", CLR.CYAN, _tab_data, self.tab)

        # Tab rects for mouse (matches right-aligned header rendering)
        self._tab_rects = t_tab_rects("SHOP", _tab_data)

        _cr = TL.content_rect()
        _tab_color = _tab_data[self.tab][1]

        # ── Two-column layout ──
        _lw = int(_cr.w * 0.55)
        _rw = _cr.w - _lw
        _lx = _cr.x
        _rx = _cr.x + _lw

        # Vertical divider
        pygame.draw.line(screen, CLR.BORDER, (_rx, _cr.y), (_rx, _cr.bottom), 1)

        if self.tab == 2:
            # === DRONE TAB ===
            _dl = sd.get("drone_level", 0)
            _is_dc = sd["current_chassis"] == "Drone Commander"
            _row_h = 110
            _list_y = _cr.y + TL.GAP

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))
            for _lp in range(DRONE_MAX_LEVEL):
                _cur_d = DRONE_LEVELS[_lp + 1]
                _is_cur = _dl == _lp + 1
                _is_locked = _dl < _lp + 1
                _y = _list_y + _lp * _row_h
                _bc = CLR.GOLD if _is_cur else (CLR.GREEN if not _is_locked else CLR.DIM)

                # Row
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 6)
                _bg = CLR.mix(_bc, 0.06) if _is_cur else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                pygame.draw.rect(screen, _bc, pygame.Rect(_lx, _y, 7, _row_h - 6))

                # Level badge
                t_draw_badge(screen, f"Lv.{_lp+1}", TF.BODY_MICRO, _bc, _bc, _lx + 14, _y + 8)

                # Stats text
                _nc = CLR.TEXT if not _is_locked else CLR.DIM
                _bonus_d = DRONE_COMMANDER_BONUS.get(_lp+1, {"extra_count": 0, "dmg_mult": 1.0}) if _is_dc else {"extra_count": 0, "dmg_mult": 1.0}
                _td = _cur_d["count"] + _bonus_d["extra_count"]
                _tdmg = _cur_d["damage"] * _bonus_d["dmg_mult"]
                _drone_raw = f"Drones: {_td}   DMG: {_tdmg:.1f}   Range: {_cur_d['range']}px"
                _df = TF.BODY_SM if TF.BODY_SM.size(_drone_raw)[0] <= _lw - 120 else TF.BODY_XS
                screen.blit(_df.render(_drone_raw, True, _nc), (_lx + 80, _y + 10))
                _fr_raw = f"Fire Rate: every {_cur_d['fire_rate']} frames"
                screen.blit(TF.BODY_MICRO.render(_fr_raw, True, CLR.DIM), (_lx + 80, _y + 34))

                # Status badge
                if _is_cur:
                    t_draw_badge(screen, "CURRENT", TF.BODY_MICRO, CLR.GOLD, CLR.GOLD, _ir.right - 110, _y + 10)
                elif not _is_locked:
                    screen.blit(TF.BODY_MICRO.render("UNLOCKED", True, CLR.GREEN), (_ir.right - 100, _y + 14))
                else:
                    _cost = _cur_d["cost"]
                    _cc = CLR.GOLD if _credits >= _cost else CLR.RED
                    screen.blit(TF.BODY_SM.render(f"{_cost}cr", True, _cc), (_ir.right - 100, _y + 12))

                # Progress bar
                if not _is_locked:
                    _bar_r = pygame.Rect(_lx + 80, _y + 56, _lw - 200, TL.BAR_H_THICK)
                    t_draw_bar(screen, _bar_r, _cur_d["count"], 3.0, CLR.GOLD)
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=CLR.GOLD, accent_side='top')

            _sy = _dp_r.y + 14
            _ns = TF.TITLE_SM.render("Drone Bay", True, CLR.GOLD)
            screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
            _sy += _ns.get_height() + 4
            if _dl == 0:
                screen.blit(TF.BODY_SM.render("NOT INSTALLED", True, CLR.RED), (_dp_r.x + TL.PAD, _sy))
                _sy += 24
                _desc_lines = ui.wrap_text(TF.BODY_XS, "Purchase a Drone Bay to deploy combat drones that orbit your ship and auto-fire at enemies.", _dp_r.w - TL.PAD * 2)
                for _dtxt in _desc_lines:
                    screen.blit(TF.BODY_XS.render(_dtxt, True, CLR.DIM), (_dp_r.x + TL.PAD, _sy))
                    _sy += TF.BODY_XS.get_height() + 2
            else:
                screen.blit(TF.BODY_MICRO.render(f"Level {_dl}/{DRONE_MAX_LEVEL}", True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                _sy += 24
            if _is_dc:
                screen.blit(TF.BODY_MICRO.render("Drone Commander BONUS", True, CLR.GOLD), (_dp_r.x + TL.PAD, _sy))
                _sy += 20

            if _dl > 0:
                _sy = t_draw_section(screen, "CURRENT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _cur = DRONE_LEVELS[_dl]
                _bonus = DRONE_COMMANDER_BONUS.get(_dl, {"extra_count": 0, "dmg_mult": 1.0}) if _is_dc else {"extra_count": 0, "dmg_mult": 1.0}
                for _sn, _sv in [("Drones", _cur["count"] + _bonus["extra_count"]),
                                  ("Damage", f"{_cur['damage'] * _bonus['dmg_mult']:.1f}"),
                                  ("Range", f"{_cur['range']}px"),
                                  ("Fire Rate", f"{_cur['fire_rate']}f")]:
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     _sn, str(_sv), value_color=CLR.GOLD)

            _sy += 14
            if _dl < DRONE_MAX_LEVEL:
                _nxt = DRONE_LEVELS[_dl + 1]
                _cost = _nxt["cost"]
                _can_buy = _credits >= _cost
                _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                _btn_col = CLR.GREEN if _can_buy else CLR.RED
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                _bt_label = f"INSTALL  {_cost}cr" if _dl == 0 else (f"UPGRADE  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE")
                _bs = TF.TITLE_XS.render(_bt_label, True, _btn_col)
                screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
            else:
                _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.1), _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.35), _btn_r, 1, border_radius=4)
                _bs = TF.TITLE_XS.render("FULLY UPGRADED", True, CLR.GOLD)
                screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
            screen.set_clip(_prev_clip)
        elif self.tab in (0, 1):
            # === SHIP / COMBAT tabs ===
            _keys = self._tab_keys()
            _cursor = self.cursor
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(70, min(100, _avail_h // max(len(_keys), 1)))
            self._row_rects = {}

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))
            _researched = sd.get("researched_items", [])
            for _idx, _k in enumerate(_keys):
                _data = PERM_UPGRADES[_k]
                _lvl = sd["perm_levels"][_k]
                _max_lvl = _data.get("max_level", 99)
                _is_maxed = _lvl >= _max_lvl
                _cost = self.app.get_cost(_k) if not _is_maxed else 0
                # Research gate check
                _gate = SHOP_RESEARCH_GATES.get(_k)
                _gate_met = _gate is None or _gate in _researched
                _can_buy = _credits >= _cost and not _is_maxed and _gate_met
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                # Row bg
                _rc = CLR.GOLD if _is_maxed else (CLR.RED if not _gate_met else _tab_color)
                _bg = CLR.mix(_rc, 0.06) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                # Left accent
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in (_rc if not _is_maxed else CLR.GOLD)[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))

                # Name
                _nc = _rc if _is_sel else (CLR.TEXT if (_gate_met and not _is_maxed) else (CLR.GOLD if _is_maxed else CLR.DIM))
                screen.blit(TF.BODY_MD.render(_data["name"], True, _nc), (_lx + 22, _y + 8))

                # Badge
                if not _gate_met:
                    _badge_txt = "LOCKED"
                    _badge_col = CLR.RED
                elif _is_maxed:
                    _badge_txt = "MAX"
                    _badge_col = CLR.GOLD
                else:
                    _badge_txt = f"{_cost}cr"
                    _badge_col = CLR.GOLD if _can_buy else CLR.RED
                t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col,
                             _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 8)

                # Description or research hint
                if not _gate_met and _gate:
                    _desc = f"Requires Research: {_gate}"
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _lw - 60 else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.RED), (_lx + 22, _y + 34))
                else:
                    _desc = _data.get("desc", "")
                    _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 34))

                # Level pips
                _pip_count = min(_max_lvl, 10)
                _pip_col = CLR.DIM if not _gate_met else (_tab_color if not _is_maxed else CLR.GOLD)
                t_draw_pips(screen, _lx + 22, _y + _row_h - 22, min(_lw - 60, _pip_count * 20),
                            _pip_count, _lvl, pip_color=_pip_col)
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            _k = _keys[_cursor]
            _data = PERM_UPGRADES[_k]
            _lvl = sd["perm_levels"][_k]
            _max_lvl = _data.get("max_level", 99)
            _is_maxed = _lvl >= _max_lvl
            _cost = self.app.get_cost(_k) if not _is_maxed else 0
            _can_buy = _credits >= _cost and not _is_maxed

            _sy = _dp_r.y + 14
            # Header
            _ns = TF.TITLE_SM.render(_data["name"], True, _tab_color)
            screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
            _status_txt = "MAXED OUT" if _is_maxed else f"Level {_lvl}/{_max_lvl}"
            _status_col = CLR.GOLD if _is_maxed else (CLR.GREEN if _lvl > 0 else CLR.DIM)
            _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
            screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(), _sy + 6))
            _sy += _ns.get_height() + 12

            # Research requirement section
            _gate = SHOP_RESEARCH_GATES.get(_k)
            if _gate:
                _gate_met = _gate in sd.get("researched_items", [])
                _gate_col = CLR.GREEN if _gate_met else CLR.RED
                _sy = t_draw_section(screen, "RESEARCH REQUIREMENT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _icon = "[+]" if _gate_met else "[X]"
                _gate_label = f"{_icon}  {_gate}"
                screen.blit(TF.BODY_SM.render(_gate_label, True, _gate_col), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_SM.get_height() + 4
                if _gate_met:
                    _hint = "Research completed"
                    _hint_col = CLR.DIM
                else:
                    # Show which research tab/category to find it in
                    from research_lab import RESEARCH_LAB
                    _gate_data = RESEARCH_LAB.get(_gate, {})
                    _gate_tag = _gate_data.get("tag", "")
                    _gate_tier = _gate_data.get("tier", 0)
                    # Determine which main tab (WEAPONS or CHASSIS)
                    _weapon_tags = {"KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL", "COMBAT"}
                    _gate_tab = "WEAPONS" if _gate_tag in _weapon_tags else "CHASSIS"
                    _hint = f"Find in Research: {_gate_tab} > {_gate_tag} (Tier {_gate_tier})"
                    _hint_col = CLR.ORANGE
                screen.blit(TF.BODY_MICRO.render(_hint, True, _hint_col), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_MICRO.get_height() + 12

            # Effect section
            _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
            _desc = _data["desc"]
            _lines = ui.wrap_text(TF.BODY_SM, _desc, _dp_r.w - TL.PAD * 3)
            for _ltxt in _lines:
                screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_SM.get_height() + 4
            _sy += 12

            # Current bonus
            _sy = t_draw_section(screen, "CURRENT BONUS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
            _bonus_map = {"health": f"+{_lvl} HP", "speed": f"+{_lvl*10}% Speed", "dash": f"-{_lvl*15}% CD",
                          "ammo": f"+{_lvl*20} Ammo", "magnet": f"+{_lvl*50}% Range", "hardlight": f"{_lvl} Block/wave",
                          "scrapper": f"+{_lvl*20}% Scrap", "thrift": f"{_lvl*10}% Ammo drop", "overcharge": f"+{_lvl*20}% Ult",
                          "bargain": f"-{_lvl*10}% Prices", "credit_boost": f"+{_lvl*15}% Credits", "crit": f"+{_lvl*3}% Crit",
                          "mat_find": f"+{_lvl*15}% Mats", "regen": f"{_lvl} HP/45s", "multi_drop": f"+{_lvl*10}% x2 Loot"}
            _bv = _bonus_map.get(_k, f"Lv.{_lvl}")
            _bc = _tab_color if _lvl > 0 else CLR.DIM
            screen.blit(TF.BODY_LG.render(_bv, True, _bc), (_dp_r.x + TL.PAD, _sy))
            _sy += TF.BODY_LG.get_height() + 16

            # Progress bar
            _sy = t_draw_section(screen, "PROGRESS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
            _bar_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 18)
            t_draw_bar(screen, _bar_r, _lvl, max(_max_lvl, 1), _tab_color)
            _pct_s = TF.BODY_MICRO.render(f"{int(_lvl/max(_max_lvl,1)*100)}%", True, CLR.TEXT)
            screen.blit(_pct_s, (_bar_r.right - _pct_s.get_width(), _sy + 22))
            _sy += 44

            # Action button
            _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
            _gate_btn = SHOP_RESEARCH_GATES.get(_k)
            _gate_btn_met = _gate_btn is None or _gate_btn in sd.get("researched_items", [])
            if not _gate_btn_met:
                _btn_col = CLR.RED
                _bt = "RESEARCH REQUIRED"
            elif not _is_maxed:
                _btn_col = CLR.GREEN if _can_buy else CLR.RED
                _bt = f"UPGRADE  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
            else:
                _btn_col = CLR.GOLD
                _bt = "FULLY UPGRADED"
            pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
            _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
            screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
            screen.set_clip(_prev_clip)
        elif self.tab in (3, 4):
            # === GEAR / ALIEN TECH tabs ===
            _is_alien = (self.tab == 4)
            _item_dict = SHOP_ALIEN_TECH if _is_alien else SHOP_EQUIPMENT
            _lvl_key = "alien_tech_levels" if _is_alien else "equipment_levels"
            _keys = self.ALIEN_KEYS if _is_alien else self.GEAR_KEYS
            _cursor = self.cursor
            _disc = sd.get("discovered_shop_items", [])
            _item_lvls = sd.get(_lvl_key, {})
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(60, min(90, _avail_h // max(len(_keys), 1)))
            self._row_rects = {}

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))
            for _idx, _k in enumerate(_keys):
                _item = _item_dict[_k]
                _is_disc = _k in _disc
                _cur_lvl = _item_lvls.get(_k, 0)
                _max_lvl = _item["max_level"]
                _is_maxed = _cur_lvl >= _max_lvl
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                # Row colors
                if not _is_disc:
                    _rc = CLR.DIM
                elif _is_maxed:
                    _rc = CLR.GOLD
                else:
                    _rc = _tab_color

                _bg = CLR.mix(_rc, 0.06) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                # Left accent
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _rc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))

                if _is_disc:
                    # Name
                    _nc = _rc if _is_sel else (CLR.TEXT if not _is_maxed else CLR.GOLD)
                    screen.blit(TF.BODY_MD.render(_item["name"], True, _nc), (_lx + 22, _y + 8))
                    # Badge
                    if _is_maxed:
                        _badge_txt = "MAX"; _badge_col = CLR.GOLD
                    elif _cur_lvl > 0:
                        _badge_txt = f"Lv.{_cur_lvl}"; _badge_col = _tab_color
                    else:
                        _cost = _item["cost"]
                        _badge_txt = f"{_cost}cr"; _badge_col = CLR.GOLD if _credits >= _cost else CLR.RED
                    t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col,
                                 _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 8)
                    # "NEW" pulse badge for alien tech
                    if _is_alien and _k not in sd.get("seen_alien_tech", []):
                        _pulse = 0.6 + 0.4 * math.sin(pygame.time.get_ticks() * 0.005)
                        _new_col = tuple(int(c * _pulse) for c in CLR.GOLD[:3])
                        t_draw_badge(screen, "NEW", TF.BODY_MICRO, _new_col, _new_col,
                                     _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 100, _y + 8)
                    # Description
                    _desc = _item["desc"]
                    _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 34))
                    # Level pips
                    if _max_lvl <= 5:
                        t_draw_pips(screen, _lx + 22, _y + _row_h - 22, min(_lw - 60, _max_lvl * 20),
                                    _max_lvl, _cur_lvl, pip_color=_rc)
                else:
                    # Undiscovered
                    screen.blit(TF.BODY_MD.render("???", True, CLR.DIM), (_lx + 22, _y + 8))
                    _cond = DISCOVERY_CONDITIONS.get(_item.get("discover", ""), {})
                    _hint = _cond.get("hint", "Unknown")
                    screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.DIM2), (_lx + 22, _y + 34))
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            _k = _keys[_cursor]
            _item = _item_dict[_k]
            _is_disc = _k in _disc
            _cur_lvl = _item_lvls.get(_k, 0)
            _max_lvl = _item["max_level"]
            _is_maxed = _cur_lvl >= _max_lvl

            _sy = _dp_r.y + 14
            if _is_disc:
                # Mark as seen (alien tech FOMO)
                if _is_alien:
                    _seen = sd.setdefault("seen_alien_tech", [])
                    if _k not in _seen:
                        _seen.append(_k)

                # Header
                _ns = TF.TITLE_SM.render(_item["name"], True, _tab_color)
                screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                # Rarity badge for alien tech
                if _is_alien:
                    _cost = _item["cost"]
                    if _cost > 15000:
                        _rar_txt, _rar_col = "LEGENDARY", CLR.GOLD
                    elif _cost > 8000:
                        _rar_txt, _rar_col = "EXOTIC", CLR.PURPLE
                    else:
                        _rar_txt, _rar_col = "RARE", CLR.BLUE
                    _rar_s = TF.BODY_MICRO.render(_rar_txt, True, _rar_col)
                    screen.blit(_rar_s, (_dp_r.right - TL.PAD - _rar_s.get_width(), _sy + 6))
                _sy += _ns.get_height() + 4

                _status_txt = "MAXED OUT" if _is_maxed else f"Level {_cur_lvl}/{_max_lvl}"
                _status_col = CLR.GOLD if _is_maxed else (CLR.GREEN if _cur_lvl > 0 else CLR.DIM)
                screen.blit(TF.BODY_MICRO.render(_status_txt, True, _status_col), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_MICRO.get_height() + 12

                # Effect section
                _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _lines = ui.wrap_text(TF.BODY_SM, _item["desc"], _dp_r.w - TL.PAD * 3)
                for _ltxt in _lines:
                    screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                    _sy += TF.BODY_SM.get_height() + 4
                _sy += 12

                # Current bonus
                _sy = t_draw_section(screen, "CURRENT BONUS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _total_val = _cur_lvl * _item["value"]
                _effect_name = _item["effect"]
                _fmt_map = {
                    "phase_dodge": f"{_total_val*100:.0f}% Phase Dodge",
                    "ammo_on_kill": f"+{_total_val:.0f} Ammo per Kill",
                    "boss_drain": f"{_total_val:.0f} HP/2s Boss Drain",
                    "drone_fire_rate": f"+{_total_val*100:.0f}% Drone Fire Rate",
                    "crit_dmg": f"+{_total_val*100:.0f}% Crit Damage",
                    "bullet_slow": f"{_total_val*100:.0f}% Bullet Slow",
                    "regen_hp": f"{_total_val:.0f} HP/30s Regen",
                    "armor_pierce": f"+{_total_val*100:.0f}% Armor Pierce",
                    "pickup_range": f"+{_total_val:.0f}px Pickup Range",
                    "free_shot_chance": f"{_total_val*100:.0f}% Free Shot",
                    "low_hp_dmg": f"+{_total_val*100:.0f}% Low HP Damage",
                    "scrap_mult": f"+{_total_val*100:.0f}% Scrap Yield",
                    "stun_immune": "Stun Immune" if _cur_lvl > 0 else "None",
                    "core_chance": f"+{_total_val*100:.0f}% Core Drop",
                    "dmg_reduction": f"-{_total_val*100:.0f}% Damage Taken",
                    "show_hp_bars": "HP Bars Visible" if _cur_lvl > 0 else "None",
                    "speed_bonus": f"+{_total_val*100:.0f}% Speed",
                    "mat_drop_rate": f"+{_total_val*100:.0f}% Material Drops",
                }
                _bv = _fmt_map.get(_effect_name, f"Lv.{_cur_lvl}")
                _bc = _tab_color if _cur_lvl > 0 else CLR.DIM
                screen.blit(TF.BODY_LG.render(_bv, True, _bc), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_LG.get_height() + 16

                # Progress bar
                if _max_lvl > 1:
                    _sy = t_draw_section(screen, "PROGRESS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _bar_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 18)
                    t_draw_bar(screen, _bar_r, _cur_lvl, max(_max_lvl, 1), _tab_color)
                    _sy += 30

                # Action button
                _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                if _is_maxed:
                    _btn_col = CLR.GOLD; _bt = "FULLY UPGRADED"
                else:
                    _cost = _item["cost"] * (_cur_lvl + 1)
                    _can_buy = _credits >= _cost
                    _btn_col = CLR.GREEN if _can_buy else CLR.RED
                    _bt = f"{'UPGRADE' if _cur_lvl > 0 else 'PURCHASE'}  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
                screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
            else:
                # Undiscovered detail
                _qs = TF.TITLE_LG.render("???", True, CLR.DIM)
                screen.blit(_qs, (_dp_r.x + TL.PAD, _sy))
                _sy += _qs.get_height() + 12
                _cond = DISCOVERY_CONDITIONS.get(_item.get("discover", ""), {})
                _hint = _cond.get("hint", "Unknown condition")
                _sy = t_draw_section(screen, "UNLOCK REQUIREMENT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                screen.blit(TF.BODY_SM.render(_hint, True, CLR.ORANGE), (_dp_r.x + TL.PAD, _sy))
            screen.set_clip(_prev_clip)
        elif self.tab == 5:
            # === SUPPLIES tab (per-run consumables) ===
            _keys = self.SUPPLY_KEYS
            _cursor = self.cursor
            _disc = sd.get("discovered_shop_items", [])
            _purchased = sd.get("purchased_supplies", {})
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(60, min(90, _avail_h // max(len(_keys), 1)))
            self._row_rects = {}

            # --- Supplies banner ---
            _ban_r = pygame.Rect(_lx, _cr.y, _lw - 8, 28)
            pygame.draw.rect(screen, CLR.mix(CLR.CYAN, 0.08), _ban_r)
            _ban_t = TF.BODY_MICRO.render("Per-run consumables  --  resets after each run", True, CLR.CYAN)
            screen.blit(_ban_t, (_ban_r.centerx - _ban_t.get_width() // 2, _ban_r.y + 6))
            _list_y += 32

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _list_y - 4, _lw, _cr.h - 32))
            for _idx, _k in enumerate(_keys):
                _item = SHOP_SUPPLIES[_k]
                _is_disc = _k in _disc
                _cur_qty = _purchased.get(_k, 0)
                _max_qty = _item["max_qty"]
                _is_full = _cur_qty >= _max_qty
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                # Row colors
                if not _is_disc:
                    _rc = CLR.DIM
                elif _is_full:
                    _rc = CLR.GOLD
                elif _cur_qty > 0:
                    _rc = CLR.GREEN
                else:
                    _rc = _tab_color

                _bg = CLR.mix(_rc, 0.06) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                # Left accent
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _rc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))

                if _is_disc:
                    # Name
                    _nc = _rc if _is_sel else (CLR.TEXT if not _is_full else CLR.GOLD)
                    screen.blit(TF.BODY_MD.render(_item["name"], True, _nc), (_lx + 22, _y + 8))
                    # Quantity badge
                    if _is_full:
                        _badge_txt = f"{_cur_qty}/{_max_qty} FULL"
                        _badge_col = CLR.GOLD
                    elif _cur_qty > 0:
                        _badge_txt = f"{_cur_qty}/{_max_qty}"
                        _badge_col = CLR.GREEN
                    else:
                        _badge_txt = f"{_item['cost']}cr"
                        _badge_col = CLR.GOLD if _credits >= _item["cost"] else CLR.RED
                    t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col,
                                 _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 8)
                    # Description
                    _desc = _item["desc"]
                    _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 34))
                else:
                    # Undiscovered
                    screen.blit(TF.BODY_MD.render("???", True, CLR.DIM), (_lx + 22, _y + 8))
                    _cond = DISCOVERY_CONDITIONS.get(_item.get("discover", ""), {})
                    _hint = _cond.get("hint", "Unknown")
                    screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.DIM2), (_lx + 22, _y + 34))
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            _k = _keys[_cursor]
            _item = SHOP_SUPPLIES[_k]
            _is_disc = _k in _disc
            _cur_qty = _purchased.get(_k, 0)
            _max_qty = _item["max_qty"]
            _is_full = _cur_qty >= _max_qty

            _sy = _dp_r.y + 14
            if _is_disc:
                # Header
                _ns = TF.TITLE_SM.render(_item["name"], True, _tab_color)
                screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                _sy += _ns.get_height() + 4
                _status_txt = "FULLY STOCKED" if _is_full else f"Stocked: {_cur_qty}/{_max_qty}"
                _status_col = CLR.GOLD if _is_full else (CLR.GREEN if _cur_qty > 0 else CLR.DIM)
                screen.blit(TF.BODY_MICRO.render(_status_txt, True, _status_col), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_MICRO.get_height() + 12

                # Effect section
                _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _lines = ui.wrap_text(TF.BODY_SM, _item["desc"], _dp_r.w - TL.PAD * 3)
                for _ltxt in _lines:
                    screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                    _sy += TF.BODY_SM.get_height() + 4
                _sy += 12

                # Per-run reminder
                _sy = t_draw_section(screen, "USAGE", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _usage_lines = [
                    "Consumed at the start of your next run.",
                    f"Max per run: {_max_qty}",
                    f"Cost: {_item['cost']}cr each",
                ]
                for _ul in _usage_lines:
                    screen.blit(TF.BODY_XS.render(_ul, True, CLR.DIM), (_dp_r.x + TL.PAD, _sy))
                    _sy += TF.BODY_XS.get_height() + 2
                _sy += 16

                # Quantity display
                if _max_qty <= 5:
                    _sy = t_draw_section(screen, "STOCKED", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    t_draw_pips(screen, _dp_r.x + TL.PAD, _sy, min(_dp_r.w - TL.PAD * 2, _max_qty * 40),
                                _max_qty, _cur_qty, pip_color=CLR.CYAN)
                    _sy += 30

                # Action button
                _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                if _is_full:
                    _btn_col = CLR.GOLD; _bt = "FULLY STOCKED"
                else:
                    _cost = _item["cost"]
                    _can_buy = _credits >= _cost
                    _btn_col = CLR.GREEN if _can_buy else CLR.RED
                    _bt = f"BUY  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
                screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
            else:
                # Undiscovered detail
                _qs = TF.TITLE_LG.render("???", True, CLR.DIM)
                screen.blit(_qs, (_dp_r.x + TL.PAD, _sy))
                _sy += _qs.get_height() + 12
                _cond = DISCOVERY_CONDITIONS.get(_item.get("discover", ""), {})
                _hint = _cond.get("hint", "Unknown condition")
                _sy = t_draw_section(screen, "UNLOCK REQUIREMENT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                screen.blit(TF.BODY_SM.render(_hint, True, CLR.ORANGE), (_dp_r.x + TL.PAD, _sy))
            screen.set_clip(_prev_clip)

        elif self.tab == 6:
            # === MERCENARIES tab (hireable combat squads) ===
            _keys = self.MERC_KEYS
            _cursor = self.cursor
            _disc = sd.get("discovered_shop_items", [])
            _purchased = sd.get("purchased_supplies", {})
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(70, min(100, _avail_h // max(len(_keys), 1)))
            self._row_rects = {}

            # --- Mercs banner ---
            _ban_r = pygame.Rect(_lx, _cr.y, _lw - 8, 28)
            pygame.draw.rect(screen, CLR.mix(CLR.RED, 0.08), _ban_r)
            _ban_t = TF.BODY_MICRO.render("Hire combat squads  --  deploy with F5-F9 during combat", True, CLR.RED)
            screen.blit(_ban_t, (_ban_r.centerx - _ban_t.get_width() // 2, _ban_r.y + 6))
            _list_y += 32

            _merc_type_colors = {"merc_strike": (255, 160, 40), "merc_heavy": (80, 140, 255),
                                 "merc_bomber": (255, 80, 60), "merc_sniper": (60, 255, 80),
                                 "merc_swarm": (255, 240, 80)}

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _list_y - 4, _lw, _cr.h - 32))
            for _idx, _k in enumerate(_keys):
                _item = SHOP_MERCS[_k]
                _is_disc = _k in _disc
                _cur_qty = _purchased.get(_k, 0)
                _max_qty = _item["max_qty"]
                _is_hired = _cur_qty >= _max_qty
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                _merc_col = _merc_type_colors.get(_k, CLR.RED)
                if not _is_disc:
                    _rc = CLR.DIM
                elif _is_hired:
                    _rc = CLR.GOLD
                else:
                    _rc = _merc_col

                _bg = CLR.mix(_rc, 0.08) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _rc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))

                if _is_disc:
                    _nc = _rc if _is_sel else (CLR.TEXT if not _is_hired else CLR.GOLD)
                    screen.blit(TF.BODY_MD.render(_item["name"], True, _nc), (_lx + 22, _y + 8))
                    # Deploy key badge
                    _deploy_key = MERC_KEY_LABELS.get(_item["value"], "")
                    if _deploy_key:
                        t_draw_badge(screen, f"[{_deploy_key}]", TF.BODY_MICRO, _merc_col, _merc_col,
                                     _lx + 22 + TF.BODY_MD.size(_item["name"])[0] + 12, _y + 10)
                    # Status badge
                    if _is_hired:
                        _badge_txt = "HIRED"
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, CLR.GOLD, CLR.GOLD,
                                     _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 8)
                    else:
                        _badge_txt = f"{_item['cost']}cr"
                        _badge_col = CLR.GOLD if _credits >= _item["cost"] else CLR.RED
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col,
                                     _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 8)
                    # Description
                    _desc = _item["desc"]
                    _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 34))
                else:
                    screen.blit(TF.BODY_MD.render("???", True, CLR.DIM), (_lx + 22, _y + 8))
                    _cond = DISCOVERY_CONDITIONS.get(_item.get("discover", ""), {})
                    _hint = _cond.get("hint", "Unknown")
                    screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.DIM2), (_lx + 22, _y + 34))
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            _k = _keys[_cursor]
            _item = SHOP_MERCS[_k]
            _is_disc = _k in _disc
            _cur_qty = _purchased.get(_k, 0)
            _is_hired = _cur_qty >= _item["max_qty"]
            _merc_col = _merc_type_colors.get(_k, CLR.RED)

            _sy = _dp_r.y + 14
            if _is_disc:
                # Header
                _ns = TF.TITLE_SM.render(_item["name"], True, _merc_col)
                screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                _sy += _ns.get_height() + 4
                _status_txt = "HIRED FOR THIS RUN" if _is_hired else "Available for hire"
                _status_col = CLR.GOLD if _is_hired else CLR.DIM
                screen.blit(TF.BODY_MICRO.render(_status_txt, True, _status_col), (_dp_r.x + TL.PAD, _sy))
                _sy += TF.BODY_MICRO.get_height() + 12

                # Squad info section
                _sy = t_draw_section(screen, "SQUAD INFO", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _merc_stats = MERC_STATS.get(_item["value"], {})
                _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                 "Ships", str(_merc_stats.get("count", "?")), value_color=CLR.TEXT)
                _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                 "HP Each", str(_merc_stats.get("hp", "?")), value_color=CLR.GREEN)
                _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                 "Damage", str(_merc_stats.get("dmg", "?")), value_color=CLR.RED)
                if _merc_stats.get("duration"):
                    _dur_s = f"{_merc_stats['duration'] / 60:.0f}s"
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Duration", _dur_s, value_color=CLR.CYAN)
                _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                 "Deploy Key", f"[{MERC_KEY_LABELS.get(_item['value'], '?')}]", value_color=_merc_col)
                _sy += 12

                # Effect section
                _sy = t_draw_section(screen, "DESCRIPTION", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                _lines = ui.wrap_text(TF.BODY_SM, _item["desc"], _dp_r.w - TL.PAD * 3)
                for _ltxt in _lines:
                    screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                    _sy += TF.BODY_SM.get_height() + 4
                _sy += 12

                # Action button
                _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                if _is_hired:
                    _btn_col = CLR.GOLD; _bt = "ALREADY HIRED"
                else:
                    _cost = _item["cost"]
                    _can_buy = _credits >= _cost
                    _btn_col = CLR.GREEN if _can_buy else CLR.RED
                    _bt = f"HIRE  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
                screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
            else:
                # Undiscovered detail
                _qs = TF.TITLE_LG.render("???", True, CLR.DIM)
                screen.blit(_qs, (_dp_r.x + TL.PAD, _sy))
                _sy += _qs.get_height() + 12
                _cond = DISCOVERY_CONDITIONS.get(_item.get("discover", ""), {})
                _hint = _cond.get("hint", "Unknown condition")
                _sy = t_draw_section(screen, "UNLOCK REQUIREMENT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                screen.blit(TF.BODY_SM.render(_hint, True, CLR.ORANGE), (_dp_r.x + TL.PAD, _sy))
            screen.set_clip(_prev_clip)

        # Message popup
        if self.msg_timer > 0:
            self.msg_timer -= 1
            _mc = CLR.GREEN if ("UPGRADED" in self.msg or "PURCHASED" in self.msg or "ACQUIRED" in self.msg or "STOCKED" in self.msg or "HIRED" in self.msg) else CLR.RED
            _ms = TF.BODY_SM.render(self.msg, True, _mc)
            screen.blit(_ms, (TL.W // 2 - _ms.get_width() // 2, TL.H - 100))

        self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Buy"),
                          ("L/R", "Category"), ("ESC", "Back")])


# =====================================================================
#  COPILOT STATE
# =====================================================================

class CopilotState(State):
    def _get_copilot_slots(self):
        chassis_name = self.app.save_data["current_chassis"]
        chassis_lvl = self.app.save_data.get("chassis_levels", {}).get(chassis_name, 1)
        return CHASSIS_SLOTS.get(chassis_name, CHASSIS_SLOTS["Standard"]).get(chassis_lvl, CHASSIS_SLOTS["Standard"][1])["copilots"]
    def enter(self, **kwargs):
        self.cursor = 0; self.active_seat = 0
        self._copilot_rects = {}; self._seat_rects = {}; self._footer_rects = []
    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            for ci, r in self._copilot_rects.items():
                if r.collidepoint(mx, my): self.cursor = ci; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for si, r in self._seat_rects.items():
                if r.collidepoint(mx, my): self.active_seat = si; return
            for ci, r in self._copilot_rects.items():
                if r.collidepoint(mx, my):
                    self.cursor = ci
                    fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                    self.handle_events(fake); return
            # Footer clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN, "L/R": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            d = -1 if event.button == 4 else 1
            self.cursor = max(0, min(4, self.cursor + d)); return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU"); self.app.save_game()
            elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
                max_seats = self._get_copilot_slots()
                if max_seats >= 2: self.active_seat = (self.active_seat + 1) % max_seats
            elif event.key == pygame.K_LEFT:
                max_seats = self._get_copilot_slots()
                if max_seats >= 2: self.active_seat = (self.active_seat - 1) % max_seats
            elif event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % 5
            elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % 5
            elif event.key == pygame.K_RETURN:
                c_list = ["None", "Vex", "Mira", "Jax", "Kael"]; sel = c_list[self.cursor]
                save_key = "current_copilot" if self.active_seat == 0 else "current_copilot_2"
                other_key = "current_copilot_2" if self.active_seat == 0 else "current_copilot"
                if sel != "None" and sel == self.app.save_data.get(other_key, "None"): return
                _cp_boss = COPILOTS[sel].get("unlock_boss")
                if _cp_boss and _cp_boss not in self.app.save_data.get("bosses_defeated", []):
                    self.msg = f"LOCKED: Defeat {_cp_boss} first"; self.msg_timer = 90; return
                if sel in self.app.save_data.get("unlocked_copilots", ["None"]): self.app.save_data[save_key] = sel
                elif self.app.save_data.get("credits", 0) >= COPILOTS[sel]["cost"]:
                    self.app.save_data["credits"] = self.app.save_data.get("credits", 0) - COPILOTS[sel]["cost"]
                    self.app.save_data.setdefault("unlocked_copilots", ["None"]).append(sel); self.app.save_data[save_key] = sel
            elif event.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5]:
                idx = event.key - pygame.K_1
                c_list = ["None", "Vex", "Mira", "Jax", "Kael"]; sel = c_list[idx]
                save_key = "current_copilot" if self.active_seat == 0 else "current_copilot_2"
                other_key = "current_copilot_2" if self.active_seat == 0 else "current_copilot"
                if sel != "None" and sel == self.app.save_data.get(other_key, "None"): return
                _cp_boss2 = COPILOTS[sel].get("unlock_boss")
                if _cp_boss2 and _cp_boss2 not in self.app.save_data.get("bosses_defeated", []):
                    self.msg = f"LOCKED: Defeat {_cp_boss2} first"; self.msg_timer = 90; return
                if sel in self.app.save_data.get("unlocked_copilots", ["None"]): self.app.save_data[save_key] = sel
                elif self.app.save_data.get("credits", 0) >= COPILOTS[sel]["cost"]:
                    self.app.save_data["credits"] = self.app.save_data.get("credits", 0) - COPILOTS[sel]["cost"]
                    self.app.save_data.setdefault("unlocked_copilots", ["None"]).append(sel); self.app.save_data[save_key] = sel
    def draw(self, screen):
        _wrap = self.app.ui.wrap_text  # only for word-wrap
        _max_seats = self._get_copilot_slots()
        _active_seat = self.active_seat
        _credits = self.app.save_data.get("credits", 0)
        _cp1 = self.app.save_data.get("current_copilot", "None")
        _cp2 = self.app.save_data.get("current_copilot_2", "None")
        _cursor = self.cursor
        _save_key = "current_copilot" if _active_seat == 0 else "current_copilot_2"
        _other_key = "current_copilot_2" if _active_seat == 0 else "current_copilot"
        sd = self.app.save_data
        # Copilot metadata
        _ability_details = {
            "None": {"ability": "No Ability", "detail": "You fly solo. No passive or active bonuses.", "role": "NONE"},
            "Vex": {"ability": "Lightning Strike", "detail": "Auto-targets the highest HP enemy with chain lightning. Great for focusing elite/boss targets.", "role": "DPS"},
            "Mira": {"ability": "Healing Aura", "detail": "+100% scrap drops from all kills. Passive healing over time. Best for long runs.", "role": "SUPPORT"},
            "Jax": {"ability": "Deflector Shield", "detail": "Periodically deploys a frontal shield that deletes incoming projectiles.", "role": "DEFENSE"},
            "Kael": {"ability": "Boss Hunter", "detail": "Marks bosses for +50% damage. Reveals boss HP phase thresholds. Essential for boss rush.", "role": "HUNTER"},
            "Nova": {"ability": "Solar Flare", "detail": "Every 5 seconds, erupts in a plasma nova dealing 3 damage to all enemies within 150px. Damages you for 1 HP if too close. High risk, high reward.", "role": "DPS"},
            "Zara": {"ability": "Time Fracture", "detail": "When you take damage, all enemies within 200px are slowed by 60% for 3 seconds. Also briefly reveals all enemy positions. A defensive panic button.", "role": "SUPPORT"},
            "Rex": {"ability": "Lucky Magnet", "detail": "Doubles your pickup collection radius. Every pickup has a 25% chance to give double value. Stacks with magnet research. The gambler's best friend.", "role": "UTILITY"},
        }
        _role_cols = {"DPS": CLR.RED, "SUPPORT": CLR.GREEN, "DEFENSE": CLR.CYAN, "HUNTER": CLR.ORANGE, "UTILITY": (50, 220, 180), "NONE": CLR.DIM}
        _c_list = ["None", "Vex", "Mira", "Jax", "Kael", "Nova", "Zara", "Rex"]

        # ── Resource bar + header ──
        t_res_bar(screen, sd)
        if _max_seats >= 2:
            _seat_tabs = [(f"SEAT {i+1}", CLR.CYAN) for i in range(_max_seats)]
            t_header(screen, "CO-PILOT RECRUITMENT", CLR.PURPLE, _seat_tabs, _active_seat)
        else:
            t_header(screen, "CO-PILOT RECRUITMENT", CLR.PURPLE)

        _cr = TL.content_rect()

        # Seat tab click rects
        self._seat_rects = {}
        if _max_seats >= 2:
            _stw = (_cr.w - TL.GAP * (_max_seats - 1)) // _max_seats
            for _si in range(_max_seats):
                self._seat_rects[_si] = pygame.Rect(_cr.x + _si * (_stw + TL.GAP), _cr.y - TL.HDR_H, _stw, TL.HDR_H)

        # ── Two-column layout (45% list / 55% detail) ──
        _lw = int(_cr.w * 0.45)
        _rw = _cr.w - _lw
        _lx = _cr.x
        _rx = _cr.x + _lw
        pygame.draw.line(screen, CLR.BORDER, (_rx, _cr.y), (_rx, _cr.bottom), 1)

        _list_y = _cr.y + TL.GAP

        # ── LEFT: Copilot list ──
        self._copilot_rects = {}

        # Solo mode row (cursor 0)
        _solo_active = sd.get(_save_key, "None") == "None"
        _solo_sel = _cursor == 0
        _solo_h = 48
        _solo_col = CLR.DIM
        _ir = pygame.Rect(_lx, _list_y, _lw - 8, _solo_h)
        _bg = CLR.mix(_solo_col, 0.06) if _solo_sel else CLR.PANEL2
        pygame.draw.rect(screen, _bg, _ir)
        pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
        pygame.draw.rect(screen, _solo_col, pygame.Rect(_lx, _list_y, 7, _solo_h))
        _nc = CLR.TEXT if _solo_sel else CLR.DIM
        screen.blit(TF.BODY_MD.render("SOLO MODE", True, _nc), (_lx + TL.PAD, _list_y + 6))
        screen.blit(TF.BODY_MICRO.render("No copilot. Fly alone.", True, CLR.DIM), (_lx + TL.PAD, _list_y + 28))
        if _solo_active:
            t_draw_badge(screen, "ACTIVE", TF.BODY_MICRO, CLR.GREEN, CLR.GREEN, _lx + _lw - 110, _list_y + 8)
        self._copilot_rects[0] = _ir

        # Copilot rows (cursor 1-4)
        _copilot_y = _list_y + _solo_h + TL.GAP
        _avail_h = _cr.bottom - _copilot_y - TL.GAP
        _num_copilots = max(1, len([n for n in _c_list if n != "None"]))
        _row_h = max(80, min(110, _avail_h // _num_copilots))

        for _idx, _name in enumerate(_c_list):
            if _name == "None":
                continue
            _data = COPILOTS[_name]
            _unlocked = _name in sd["unlocked_copilots"]
            _active = sd.get(_save_key, "None") == _name
            _in_other = sd.get(_other_key, "None") == _name and _name != "None"
            _is_sel = _cursor == _idx
            _y = _copilot_y + (_idx - 1) * _row_h
            _base_col = _data["color"]
            _role = _ability_details.get(_name, {}).get("role", "?")
            _rc = _role_cols.get(_role, CLR.DIM)

            # Boss gate check
            _cp_gate = _data.get("unlock_boss")
            _cp_locked = _cp_gate and _cp_gate not in sd.get("bosses_defeated", [])
            # Determine badge
            if _cp_locked:
                _badge_txt = "LOCKED"; _badge_col = CLR.RED
            elif _active:
                _badge_txt = "ACTIVE"; _badge_col = _data["color"]
            elif _in_other:
                _badge_txt = "SEAT " + ("2" if _active_seat == 0 else "1"); _badge_col = CLR.ORANGE
            elif _unlocked:
                _badge_txt = "OWNED"; _badge_col = CLR.GREEN
            else:
                _badge_txt = f"{_data['cost']}cr"
                _badge_col = CLR.GOLD if _credits >= _data["cost"] else CLR.RED

            _name_col = CLR.TEXT if _is_sel else (CLR.TEXT if (_unlocked and not _cp_locked) else CLR.DIM)

            # Row background + frame
            _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
            _bg = CLR.mix(_base_col, 0.06) if _is_sel else CLR.PANEL2
            pygame.draw.rect(screen, _bg, _ir)
            pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
            # Left accent bar
            _bar_alpha = 1.0 if (_is_sel or _active) else 0.4
            _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _base_col[:3])
            pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))
            if _active:
                pygame.draw.rect(screen, _data["color"], pygame.Rect(_lx + _lw - 11, _y, 4, _row_h - 4))

            # --- Compute row layout zones (top-down, no overlap) ---
            _content_x = _lx + 52       # left edge after number badge
            _right_reserved = 120       # space for badge + sprite on right
            _text_max_w = _lw - 52 - _right_reserved - TL.MICRO
            _rh = _row_h - 4           # usable row height (minus bottom gap)
            _name_h = TF.BODY_SM.get_height()
            _ab_h = TF.BODY_MICRO.get_height()
            _desc_line_h = TF.BODY_MICRO.get_height() + 1
            # Zones: [name_zone] [desc_zone] [ability_zone]
            _name_zone = _name_h + 4          # name + small gap
            _ab_zone = _ab_h + 6              # ability + bottom pad
            _desc_zone = _rh - _name_zone - _ab_zone - 4  # remaining for description
            _desc_max_lines = max(1, _desc_zone // _desc_line_h) if _desc_zone > 0 else 0
            _name_top = _y + 4
            _desc_top = _name_top + _name_zone
            _ab_top = _y + _rh - _ab_zone + 2

            # Number badge (vertically centered)
            _num_col = _data["color"] if _is_sel else CLR.BORDER2
            pygame.draw.rect(screen, _num_col, (_lx + 14, _y + 8, 32, _rh - 16), 0, 4)
            _ns = TF.TITLE_SM.render(str(_idx + 1), True, CLR.BG if _is_sel else CLR.DIM)
            screen.blit(_ns, (_lx + 22, _y + _rh // 2 - _ns.get_height() // 2))

            # Name + role badge on first line
            _name_font = TF.BODY_SM if TF.BODY_SM.size(_name)[0] <= _text_max_w - 80 else TF.BODY_XS
            screen.blit(_name_font.render(_name, True, _name_col), (_content_x, _name_top))
            _name_end_x = _content_x + _name_font.size(_name)[0] + TL.MICRO
            t_draw_badge(screen, _role, TF.BODY_MICRO, _rc, _rc, _name_end_x, _name_top + 1)

            # Description (dynamically computed line count)
            _dc = CLR.TEXT if _is_sel else CLR.DIM
            _desc_lines = _wrap(TF.BODY_MICRO, _data["desc"], max(100, _text_max_w))
            for _di, _dtxt in enumerate(_desc_lines[:_desc_max_lines]):
                screen.blit(TF.BODY_MICRO.render(_dtxt, True, _dc), (_content_x, _desc_top + _di * _desc_line_h))

            # Ability name / lock requirement (bottom-anchored, guaranteed no overlap)
            _ab_max_w = _text_max_w
            if _cp_locked:
                _lock_txt = f"Defeat {_cp_gate} to unlock"
                _lock_col = CLR.RED if _is_sel else CLR.mix(CLR.RED, 0.6)
                _lock_f = TF.BODY_XS if TF.BODY_XS.size(_lock_txt)[0] <= _ab_max_w else TF.BODY_MICRO
                screen.blit(_lock_f.render(_lock_txt, True, _lock_col), (_content_x, _ab_top))
            else:
                _ab_name = _ability_details.get(_name, {}).get("ability", "")
                _ab_col = _data["color"] if _is_sel else CLR.mix(_data["color"], 0.6)
                _ab_txt = f"Ability: {_ab_name}"
                _ab_font = TF.BODY_XS if TF.BODY_XS.size(_ab_txt)[0] <= _ab_max_w else TF.BODY_MICRO
                screen.blit(_ab_font.render(_ab_txt, True, _ab_col), (_content_x, _ab_top))

            # Status badge (top-right of row)
            t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col, _lx + _lw - _right_reserved, _name_top + 1)

            # Sprite preview (vertically centered, right side)
            _sprite = get_sprite("copilot", _name)
            if _sprite:
                _sz = min(_rh - 16, 48)
                _preview = pygame.transform.scale(_sprite, (_sz, _sz))
                screen.blit(_preview, (_lx + _lw - 56 - _sz // 2, _y + _rh // 2 - _sz // 2))

            self._copilot_rects[_idx] = _ir

        # ── RIGHT: Detail panel ──
        _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
        t_draw_panel(screen, _dp_r, accent_color=CLR.PURPLE, accent_side='top')

        _sel_name = _c_list[_cursor]
        _sel_data = COPILOTS[_sel_name]
        _sel_unlocked = _sel_name in sd["unlocked_copilots"]
        _sel_active = sd.get(_save_key, "None") == _sel_name
        _sel_detail = _ability_details.get(_sel_name, {})
        _sel_gate = _sel_data.get("unlock_boss")
        _sel_boss_locked = _sel_gate and _sel_gate not in sd.get("bosses_defeated", [])

        # Header with name + status
        _sy = _dp_r.y + TL.PAD
        if _sel_boss_locked:
            _status_txt = "LOCKED"; _status_col = CLR.RED
        elif _sel_active:
            _status_txt = "ASSIGNED"; _status_col = _sel_data["color"]
        elif _sel_unlocked:
            _status_txt = "AVAILABLE"; _status_col = CLR.GREEN
        else:
            _status_txt = "LOCKED"; _status_col = CLR.RED
        _hdr_font = TF.TITLE_SM if TF.TITLE_SM.size(_sel_name)[0] <= _dp_r.w - TL.PAD * 4 else TF.TITLE_XS
        screen.blit(_hdr_font.render(_sel_name, True, _sel_data["color"]), (_dp_r.x + TL.PAD, _sy))
        t_draw_badge(screen, _status_txt, TF.BODY_MICRO, _status_col, _status_col,
                     _dp_r.right - TF.BODY_MICRO.size(_status_txt)[0] - TL.PAD * 3, _sy + 4)
        _sy += _hdr_font.get_height() + TL.MICRO

        # Role badge
        _role = _sel_detail.get("role", "?")
        _rc = _role_cols.get(_role, CLR.DIM)
        t_draw_badge(screen, _role, TF.BODY_MICRO, _rc, _rc, _dp_r.x + TL.PAD, _sy)
        _sy += 30

        # Ability section
        _sy = t_draw_section(screen, "ABILITY", TF.BODY_SM, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
        _adp_txt = _sel_detail.get("ability", "")
        _adp_font = TF.BODY_MD if TF.BODY_MD.size(_adp_txt)[0] <= _dp_r.w - TL.PAD * 3 else TF.BODY_SM
        if _adp_font.size(_adp_txt)[0] > _dp_r.w - TL.PAD * 3: _adp_font = TF.BODY_XS
        screen.blit(_adp_font.render(_adp_txt, True, _sel_data["color"]), (_dp_r.x + TL.PAD, _sy))
        _sy += _adp_font.get_height() + TL.GAP

        # Word-wrap detail
        _detail_txt = _sel_detail.get("detail", "")
        _lines = _wrap(TF.BODY_XS, _detail_txt, _dp_r.w - TL.PAD * 3)
        for _ltxt in _lines:
            screen.blit(TF.BODY_XS.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
            _sy += TF.BODY_XS.get_height() + 2
        _sy += TL.PAD

        # Ability comparison vs current copilot
        _cur_cp = sd.get(_save_key, "None")
        if _sel_name != _cur_cp and _sel_name != "None" and _cur_cp != "None":
            _sy = t_draw_section(screen, "VS CURRENT", TF.BODY_SM, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
            _cur_detail = _ability_details.get(_cur_cp, {})
            _cur_data = COPILOTS.get(_cur_cp, COPILOTS["None"])
            _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                             f"CURRENT: {_cur_cp}", _cur_detail.get("ability", ""), value_color=_cur_data["color"])
            _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                             f"SELECTED: {_sel_name}", _sel_detail.get("ability", ""), value_color=_sel_data["color"])
            _sy += TL.GAP
        elif _sel_name != "None" and _cur_cp == "None":
            screen.blit(TF.BODY_XS.render("Currently flying solo", True, CLR.DIM), (_dp_r.x + TL.PAD, _sy))
            _sy += TF.BODY_XS.get_height() + TL.GAP

        # Action button
        _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
        if _sel_boss_locked:
            _btn_txt = f"Defeat {_sel_gate} to unlock"
            pygame.draw.rect(screen, CLR.mix(CLR.RED, 0.04), _btn_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(CLR.RED, 0.3), _btn_r, 1, border_radius=4)
            _bf = TF.TITLE_XS if TF.TITLE_XS.size(_btn_txt)[0] <= _btn_r.w - TL.PAD * 2 else TF.BODY_SM
            _bs = _bf.render(_btn_txt, True, CLR.DIM)
            screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
        elif _sel_name == "None":
            pygame.draw.rect(screen, CLR.mix(CLR.DIM, 0.1), _btn_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(CLR.DIM, 0.3), _btn_r, 1, border_radius=4)
            _bs = TF.TITLE_XS.render("SOLO MODE", True, CLR.DIM)
            screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
        elif not _sel_unlocked:
            _can_buy = _credits >= _sel_data["cost"]
            _btn_col = CLR.GREEN if _can_buy else CLR.RED
            _btn_text = f"RECRUIT  {_sel_data['cost']}cr" if _can_buy else f"NEED {_sel_data['cost'] - _credits} MORE CREDITS"
            pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
            _bf = TF.TITLE_XS if TF.TITLE_XS.size(_btn_text)[0] <= _btn_r.w - TL.PAD * 2 else TF.BODY_SM
            _bs = _bf.render(_btn_text, True, _btn_col)
            screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
        elif _sel_active:
            pygame.draw.rect(screen, CLR.mix(_sel_data["color"], 0.1), _btn_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(_sel_data["color"], 0.35), _btn_r, 1, border_radius=4)
            _bs = TF.TITLE_XS.render("CURRENTLY ASSIGNED", True, _sel_data["color"])
            screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
        else:
            pygame.draw.rect(screen, CLR.mix(CLR.GREEN, 0.1), _btn_r, border_radius=4)
            pygame.draw.rect(screen, CLR.mix(CLR.GREEN, 0.35), _btn_r, 1, border_radius=4)
            _bs = TF.TITLE_XS.render("ASSIGN", True, CLR.GREEN)
            screen.blit(_bs, _bs.get_rect(center=_btn_r.center))

        # Crew cards at bottom
        _ey = _dp_r.bottom - 90
        t_draw_section(screen, "CREW", TF.BODY_SM, _dp_r.x + TL.PAD, _ey, _dp_r.w - TL.PAD * 2)
        _card_w = (_dp_r.w - TL.PAD * 3) // _max_seats - 4
        for _si in range(_max_seats):
            _cp = _cp1 if _si == 0 else _cp2
            _cp_col = COPILOTS.get(_cp, COPILOTS["None"])["color"]
            _cp_det = _ability_details.get(_cp, {})
            _is_active_seat = _active_seat == _si
            _cx = _dp_r.x + TL.PAD + _si * (_card_w + TL.GAP)
            _cy = _ey + 26
            # Card background
            pygame.draw.rect(screen, CLR.PANEL, (_cx, _cy, _card_w, 56), 0, 4)
            _bc = _cp_col if _is_active_seat else CLR.BORDER2
            pygame.draw.rect(screen, _bc, (_cx, _cy, _card_w, 56), 2 if _is_active_seat else 1, 4)
            # Seat label + copilot name
            screen.blit(TF.BODY_XS.render(f"S{_si+1}: {_cp}", True, _cp_col), (_cx + 8, _cy + 6))
            # Role + ability
            if _cp != "None":
                _cw_txt = f"{_cp_det.get('role', '')} -- {_cp_det.get('ability', '')}"
                _cw_font = TF.BODY_XS if TF.BODY_XS.size(_cw_txt)[0] <= _card_w - 16 else TF.BODY_MICRO
                screen.blit(_cw_font.render(_cw_txt, True, CLR.DIM), (_cx + 8, _cy + 28))
            else:
                screen.blit(TF.BODY_XS.render("Solo", True, CLR.DIM), (_cx + 8, _cy + 28))
            # Active indicator
            if _is_active_seat:
                screen.blit(TF.BODY_MICRO.render("EDITING", True, _cp_col), (_cx + _card_w - 70, _cy + 38))

        screen.set_clip(_prev_clip)

        # ── Footer ──
        _hints = [("UP/DN", "Navigate"), ("ENTER", "Select")]
        if _max_seats >= 2:
            _hints.append(("L/R", "Switch Seat"))
        _hints.append(("ESC", "Back"))
        self._footer_rects = t_footer(screen, _hints)


# =====================================================================
#  LAB STATE
# =====================================================================

class LabState(State):
    TIER_COLORS = {1: (180,220,180), 2: (100,200,255), 3: (255,180,50), 4: (255,80,255)}
    TIER_NAMES = {1: "BASIC", 2: "ADVANCED", 3: "EXPERT", 4: "ELITE"}
    VIS = 10  # visible rows
    ROW_H = 52  # row height
    def enter(self, **kwargs):
        self.cursor = 0; self.scroll = 0; self.msg = ""; self.msg_timer = 0
        self.filter_tab = 0; self.tier_filter = 0  # 0=all, 1-4=specific tier
        self._row_rects = {}; self._tab_rects = {}; self._action_rect = None; self._footer_rects = []
    def _filtered_keys(self):
        all_keys = list(RESEARCH_LAB.keys())
        tab = LAB_FILTER_TABS[self.filter_tab]
        if tab != "ALL":
            all_keys = [k for k in all_keys if RESEARCH_LAB[k]["tag"] == tab]
        if self.tier_filter > 0:
            all_keys = [k for k in all_keys if RESEARCH_LAB[k]["tier"] == self.tier_filter]
        return all_keys
    def _can_research(self, name):
        item = RESEARCH_LAB[name]
        sd = self.app.save_data
        researched = sd.get("researched_items", [])
        if name in researched: return False, "DONE"
        if item["prereq"] and item["prereq"] not in researched: return False, "LOCKED"
        # Check chassis prerequisite (mastery / super hull protocol items)
        _req_ch = item.get("prereq_chassis")
        if _req_ch and _req_ch not in sd.get("unlocked_chassis", []): return False, "CHASSIS"
        # Check weapon prerequisite (weapon mastery items)
        _req_wp = item.get("prereq_weapon")
        if _req_wp and _req_wp not in sd.get("unlocked_weapons", []): return False, "WEAPON"
        if sd["scraps"] < item["scrap"] or sd["data_cores"] < item["cores"]: return False, "POOR"
        # Check celestial material costs
        _mats = item.get("mats", {})
        _inv = sd.get("celestial_inventory", {})
        for _mk, _mv in _mats.items():
            if _inv.get(_mk, 0) < _mv: return False, "MATS"
        return True, "OK"
    def handle_events(self, event):
        keys = self._filtered_keys(); n = len(keys)
        # --- Mouse / touch support ---
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            for _ri, _rr in self._row_rects.items():
                if _rr.collidepoint(mx, my) and _ri != self.cursor:
                    self.cursor = _ri
                    if _ri < self.scroll: self.scroll = _ri
                    elif _ri >= self.scroll + self.VIS: self.scroll = _ri - self.VIS + 1
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            # Tab clicks
            for _ti, _tr in self._tab_rects.items():
                if _tr.collidepoint(mx, my) and _ti != self.filter_tab:
                    self.filter_tab = _ti; self.cursor = 0; self.scroll = 0; return
            # Row clicks (select + research)
            for _ri, _rr in self._row_rects.items():
                if _rr.collidepoint(mx, my):
                    if self.cursor == _ri:
                        # Double-tap / click selected = research
                        event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(event2)
                    else:
                        self.cursor = _ri
                        if _ri < self.scroll: self.scroll = _ri
                        elif _ri >= self.scroll + self.VIS: self.scroll = _ri - self.VIS + 1
                    return
            # Action button click
            if self._action_rect and self._action_rect.collidepoint(mx, my):
                event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                self.handle_events(event2); return
            # Footer button clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
                               "L/R": pygame.K_RIGHT, "T": pygame.K_t,
                               "PGUP/DN": pygame.K_PAGEDOWN}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            if n > 0:
                if event.button == 4: self.scroll = max(0, self.scroll - 1); self.cursor = max(0, self.cursor - 1)
                else: self.scroll = min(max(0, n - self.VIS), self.scroll + 1); self.cursor = min(n - 1, self.cursor + 1)
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU"); self.app.save_game()
            elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
                self.filter_tab = (self.filter_tab + 1) % len(LAB_FILTER_TABS)
                self.cursor = 0; self.scroll = 0
            elif event.key == pygame.K_LEFT:
                self.filter_tab = (self.filter_tab - 1) % len(LAB_FILTER_TABS)
                self.cursor = 0; self.scroll = 0
            elif event.key == pygame.K_t:  # Cycle tier filter
                self.tier_filter = (self.tier_filter + 1) % 5
                self.cursor = 0; self.scroll = 0
            elif n > 0 and event.key == pygame.K_UP:
                self.cursor = (self.cursor - 1) % n
                if self.cursor < self.scroll: self.scroll = self.cursor
                elif self.cursor == n - 1: self.scroll = max(0, n - self.VIS)
            elif n > 0 and event.key == pygame.K_DOWN:
                self.cursor = (self.cursor + 1) % n
                if self.cursor >= self.scroll + self.VIS: self.scroll = self.cursor - self.VIS + 1
                elif self.cursor == 0: self.scroll = 0
            elif n > 0 and event.key == pygame.K_PAGEUP:
                self.cursor = max(0, self.cursor - self.VIS)
                self.scroll = max(0, self.scroll - self.VIS)
            elif n > 0 and event.key == pygame.K_PAGEDOWN:
                self.cursor = min(n - 1, self.cursor + self.VIS)
                self.scroll = min(max(0, n - self.VIS), self.scroll + self.VIS)
            elif n > 0 and event.key == pygame.K_RETURN:
                sel = keys[self.cursor]
                can, reason = self._can_research(sel)
                if can:
                    item = RESEARCH_LAB[sel]
                    self.app.save_data["scraps"] -= item["scrap"]
                    self.app.save_data["data_cores"] -= item["cores"]
                    # Deduct celestial material costs
                    _mats = item.get("mats", {})
                    _inv = self.app.save_data.get("celestial_inventory", {})
                    for _mk, _mv in _mats.items():
                        _inv[_mk] = _inv.get(_mk, 0) - _mv
                    self.app.save_data.setdefault("researched_items", []).append(sel)
                    self.msg = f"RESEARCHED: {sel}!"
                    self.msg_timer = 150; self.app.save_game()
                elif reason == "LOCKED":
                    prereq = RESEARCH_LAB[keys[self.cursor]]["prereq"]
                    self.msg = f"REQUIRES: {prereq}"
                    self.msg_timer = 90
                elif reason == "CHASSIS":
                    _rch = RESEARCH_LAB[keys[self.cursor]].get("prereq_chassis", "???")
                    self.msg = f"REQUIRES CHASSIS: {_rch}"
                    self.msg_timer = 90
                elif reason == "WEAPON":
                    from settings import WEAPONS
                    _rwp = RESEARCH_LAB[keys[self.cursor]].get("prereq_weapon")
                    _wname = WEAPONS.get(_rwp, {}).get("name", f"Weapon #{_rwp}") if _rwp else "???"
                    self.msg = f"REQUIRES WEAPON: {_wname}"
                    self.msg_timer = 90
                elif reason == "MATS":
                    item = RESEARCH_LAB[keys[self.cursor]]
                    _inv = self.app.save_data.get("celestial_inventory", {})
                    _mat_needs = []
                    for _mk, _mv in item.get("mats", {}).items():
                        _deficit = _mv - _inv.get(_mk, 0)
                        if _deficit > 0: _mat_needs.append(f"{_deficit} {_mk}")
                    self.msg = f"NEED: {', '.join(_mat_needs)}"
                    self.msg_timer = 90
                elif reason == "POOR":
                    item = RESEARCH_LAB[keys[self.cursor]]
                    needs = []
                    ds = item["scrap"] - self.app.save_data["scraps"]
                    if ds > 0: needs.append(f"{ds} Scraps")
                    dc = item["cores"] - self.app.save_data["data_cores"]
                    if dc > 0: needs.append(f"{dc} Data Cores")
                    self.msg = f"NEED: {', '.join(needs)}"
                    self.msg_timer = 60
    def draw(self, screen):
        ui = self.app.ui  # kept only for ui.wrap_text
        sd = self.app.save_data
        _researched = sd.get("researched_items", [])
        _scraps = sd["scraps"]; _cores = sd["data_cores"]
        _total_lab = len(RESEARCH_LAB)
        _res_count = len(_researched)

        # ── Resource bar + header ──
        t_res_bar(screen, sd)
        t_header(screen, "RESEARCH LAB", CLR.PURPLE)

        _cr = TL.content_rect()

        # ── Category filter tabs (sub-header row with wrapping) ──
        _tab_x = _cr.x + TL.MARGIN
        _tab_y = _cr.y + TL.MICRO
        _tab_h = 28
        for _fi, _ft_name in enumerate(LAB_FILTER_TABS):
            _tc = LAB_TAG_COLORS.get(_ft_name, CLR.DIM) if _ft_name != "ALL" else CLR.CYAN
            _tw = TF.BODY_MICRO.size(_ft_name)[0] + TL.PAD
            # Wrap to next row if needed
            if _tab_x + _tw > _cr.right - TL.MARGIN:
                _tab_x = _cr.x + TL.MARGIN
                _tab_y += _tab_h + 4
            _is_active = _fi == self.filter_tab
            if _is_active:
                _bg = _tc
                _fg = CLR.BG
            else:
                _bg = CLR.mix(_tc, 0.08)
                _fg = _tc
            _tab_r = pygame.Rect(_tab_x, _tab_y, _tw, _tab_h)
            self._tab_rects[_fi] = _tab_r
            pygame.draw.rect(screen, _bg, _tab_r, border_radius=4)
            if not _is_active:
                pygame.draw.rect(screen, CLR.mix(_tc, 0.3), _tab_r, 1, border_radius=4)
            _ts = TF.BODY_MICRO.render(_ft_name, True, _fg)
            screen.blit(_ts, (_tab_x + (_tw - _ts.get_width()) // 2,
                              _tab_y + (_tab_h - _ts.get_height()) // 2))
            _tab_x += _tw + TL.MICRO

        _tab_bot = _tab_y + _tab_h + TL.MICRO

        # ── Tier filter indicator ──
        _tier_y = _tab_bot
        _tier_txt = "ALL TIERS" if self.tier_filter == 0 else f"TIER {self.tier_filter} ONLY"
        _tier_col = CLR.DIM if self.tier_filter == 0 else self.TIER_COLORS[self.tier_filter]
        _tier_s = TF.BODY_XS.render(f"[T] {_tier_txt}", True, _tier_col)
        screen.blit(_tier_s, (_cr.x + TL.MARGIN, _tier_y))

        # ── Progress bar (researched count) ──
        _prog_w = int(_cr.w * 0.18)
        _prog_r = pygame.Rect(_cr.right - TL.MARGIN - _prog_w, _tier_y + 2,
                               _prog_w, TL.BAR_H_THICK)
        t_draw_bar(screen, _prog_r, _res_count, max(_total_lab, 1), CLR.PURPLE)
        _prog_lbl = TF.BODY_MICRO.render(f"{_res_count}/{_total_lab}", True, CLR.TEXT)
        screen.blit(_prog_lbl, (_prog_r.right - _prog_lbl.get_width(),
                                _tier_y - _prog_lbl.get_height() + 1))

        _list_top = _tier_y + _tier_s.get_height() + TL.MICRO

        # ── Two-column layout ──
        _lw = int(_cr.w * 0.50)
        _rw = _cr.w - _lw
        _lx = _cr.x
        _rx = _cr.x + _lw
        pygame.draw.line(screen, CLR.BORDER, (_rx, _list_top), (_rx, _cr.bottom), 1)

        _keys = self._filtered_keys(); _n = len(_keys)
        _vis = min(self.VIS, max(_n, 1))
        _scroll = min(self.scroll, max(0, _n - _vis))
        _show = _keys[_scroll:_scroll + _vis]

        # ── LEFT: Research item list ──
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(_lx, _list_top, _lw, _cr.bottom - _list_top))

        # Scroll count label + indicator
        if _n > _vis:
            _sc_lbl = TF.BODY_MICRO.render(
                f"{_scroll + 1}-{_scroll + _vis} of {_n}", True, CLR.DIM)
            screen.blit(_sc_lbl, (_lx + _lw - _sc_lbl.get_width() - TL.PAD,
                                  _list_top))
            _track_h = _vis * self.ROW_H
            _thumb_h = max(30, int(_track_h * _vis / _n))
            _thumb_y = _list_top + int(
                (_track_h - _thumb_h) * _scroll / max(1, _n - _vis))
            _track_x = _lx + _lw - 6
            pygame.draw.rect(screen, CLR.BORDER2,
                             pygame.Rect(_track_x, _list_top, 4, _track_h),
                             border_radius=2)
            pygame.draw.rect(screen, CLR.DIM,
                             pygame.Rect(_track_x, _thumb_y, 4, _thumb_h),
                             border_radius=2)

        self._row_rects.clear()
        for _vi, _name in enumerate(_show):
            _idx = _scroll + _vi
            _item = RESEARCH_LAB[_name]
            _done = _name in _researched
            _is_sel = self.cursor == _idx
            _y = _list_top + _vi * self.ROW_H
            _tag = _item["tag"]; _tier = _item["tier"]
            _tc = LAB_TAG_COLORS.get(_tag, CLR.DIM)
            _trc = self.TIER_COLORS.get(_tier, CLR.DIM)
            _can, _reason = self._can_research(_name)

            # Row background
            _ir = pygame.Rect(_lx, _y, _lw - 10, self.ROW_H - 2)
            self._row_rects[_idx] = _ir
            _bg_c = CLR.mix(_tc, 0.06) if _is_sel else CLR.PANEL2
            pygame.draw.rect(screen, _bg_c, _ir, border_radius=4)

            # Border
            if _is_sel:
                pygame.draw.rect(screen, _tc, _ir, 2, border_radius=4)
            elif _done:
                pygame.draw.rect(screen, CLR.mix(CLR.GREEN, 0.4), _ir, 1,
                                 border_radius=4)
            elif _reason in ("LOCKED", "CHASSIS", "WEAPON"):
                pygame.draw.rect(screen, CLR.mix(CLR.RED, 0.15), _ir, 1,
                                 border_radius=4)
            else:
                pygame.draw.rect(screen, CLR.BORDER2, _ir, 1, border_radius=4)

            # Left color accent bar
            pygame.draw.rect(screen, _tc,
                             pygame.Rect(_lx, _y + 2, 5, self.ROW_H - 6),
                             border_radius=2)

            # Tier badge
            t_draw_badge(screen, f"T{_tier}", TF.BODY_MICRO, _trc, _trc,
                         _lx + 12, _y + 5)

            # Name (font fallback)
            _name_max_w = _lw - 160
            if TF.BODY_SM.size(_name)[0] <= _name_max_w:
                _ln_font = TF.BODY_SM
            elif TF.BODY_XS.size(_name)[0] <= _name_max_w:
                _ln_font = TF.BODY_XS
            else:
                _ln_font = TF.BODY_MICRO
            _name_col = (_tc if _is_sel
                         else (CLR.GREEN if _done
                               else (CLR.TEXT if _reason not in ("LOCKED", "CHASSIS", "WEAPON")
                                     else CLR.DIM)))
            screen.blit(_ln_font.render(_name, True, _name_col),
                        (_lx + 50, _y + 4))

            # Description (single line, font fallback)
            _desc_max_w = _lw - 60
            if TF.BODY_XS.size(_item["desc"])[0] <= _desc_max_w:
                _ld_font = TF.BODY_XS
            else:
                _ld_font = TF.BODY_MICRO
            _desc_col = CLR.TEXT if _is_sel else CLR.DIM
            screen.blit(_ld_font.render(_item["desc"], True, _desc_col),
                        (_lx + 14, _y + 26))

            # Status / cost badge (right side)
            if _done:
                t_draw_badge(screen, "DONE", TF.BODY_MICRO, CLR.GREEN,
                             CLR.GREEN,
                             _ir.right - TF.BODY_MICRO.size("DONE")[0] - 36,
                             _y + 5)
            elif _reason in ("LOCKED", "CHASSIS", "WEAPON"):
                _lock_txt = "LOCKED" if _reason == "LOCKED" else ("CHASSIS" if _reason == "CHASSIS" else "WEAPON")
                t_draw_badge(screen, _lock_txt, TF.BODY_MICRO, CLR.RED,
                             CLR.RED,
                             _ir.right - TF.BODY_MICRO.size(_lock_txt)[0] - 36,
                             _y + 5)
            elif _reason == "MATS":
                t_draw_badge(screen, "MATS", TF.BODY_MICRO, CLR.ORANGE,
                             CLR.ORANGE,
                             _ir.right - TF.BODY_MICRO.size("MATS")[0] - 36,
                             _y + 5)
            else:
                _cost_txt = f"{_item['scrap']}S {_item['cores']}C"
                _cc = (CLR.GOLD if (_can and _is_sel)
                       else (CLR.ORANGE if _can else CLR.DIM))
                _cs = TF.BODY_MICRO.render(_cost_txt, True, _cc)
                screen.blit(_cs, (_ir.right - _cs.get_width() - TL.PAD,
                                  _y + 6))

            # Slot type indicator (bottom-right)
            if _item["slot"]:
                _slot_s = TF.BODY_MICRO.render("MOD", True, CLR.GOLD)
            else:
                _slot_s = TF.BODY_MICRO.render("PSV", True, CLR.GREEN)
            screen.blit(_slot_s, (_ir.right - _slot_s.get_width() - TL.PAD,
                                  _y + self.ROW_H - 20))

        if _n == 0:
            _empty_s = TF.BODY_MD.render("No items match filters.", True,
                                          CLR.DIM)
            screen.blit(_empty_s, (_lx + TL.PAD, _list_top + TL.PAD * 2))

        screen.set_clip(_prev_clip)

        # ── RIGHT: Detail panel ──
        _dp_h = _cr.bottom - _list_top - TL.MICRO
        _dp_r = pygame.Rect(_rx + TL.PAD, _list_top,
                             _rw - TL.PAD * 2, _dp_h)
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(_rx, _list_top, _rw, _dp_h))

        if _n == 0:
            t_draw_panel(screen, _dp_r, accent_color=CLR.PURPLE,
                         accent_side='top')
            _empty_d = TF.BODY_SM.render("No items to display.", True,
                                          CLR.DIM)
            screen.blit(_empty_d, (_dp_r.x + TL.PAD, _dp_r.y + TL.PAD))
            screen.set_clip(_prev_clip)
            self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Research"),
                              ("L/R", "Category"), ("T", "Tier"),
                              ("ESC", "Back")])
            return

        _sel_name = _keys[min(self.cursor, _n - 1)]
        _item = RESEARCH_LAB[_sel_name]
        _tag = _item["tag"]; _tier = _item["tier"]
        _tc = LAB_TAG_COLORS.get(_tag, CLR.DIM)
        _trc = self.TIER_COLORS.get(_tier, CLR.DIM)
        _done = _sel_name in _researched
        _can, _reason = self._can_research(_sel_name)

        t_draw_panel(screen, _dp_r, accent_color=_tc, accent_side='top')

        _sy = _dp_r.y + TL.PAD

        # Detail header: name + status
        _hdr_max_w = _dp_r.w - TL.PAD * 2
        if TF.TITLE_SM.size(_sel_name)[0] <= _hdr_max_w:
            _hdr_font = TF.TITLE_SM
        else:
            _hdr_font = TF.TITLE_XS
        _ns = _hdr_font.render(_sel_name, True, _tc)
        screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))

        _status_txt = ("RESEARCHED" if _done
                       else ("AVAILABLE" if _can
                             else ("LOCKED" if _reason == "LOCKED"
                                   else ("NEED CHASSIS" if _reason == "CHASSIS"
                                         else ("NEED WEAPON" if _reason == "WEAPON"
                                               else ("NEED MATERIALS" if _reason == "MATS"
                                                     else "NEED RESOURCES"))))))
        _status_col = (CLR.GREEN if _done
                       else (CLR.GOLD if _can else CLR.RED))
        _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
        screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(),
                           _sy + 6))
        _sy += _ns.get_height() + TL.MICRO

        # Tag + tier badges
        _tag_badge = t_draw_badge(screen, _tag, TF.BODY_MICRO, _tc, _tc,
                                  _dp_r.x + TL.PAD, _sy)
        _tbx = _tag_badge.right + TL.MICRO
        _tier_badge = t_draw_badge(
            screen, f"T{_tier} {self.TIER_NAMES[_tier]}", TF.BODY_MICRO,
            _trc, _trc, _tbx, _sy)

        # Slot type indicator (after tier badge)
        _slot_txt = ("Requires MOD Slot" if _item["slot"]
                     else "Permanent Passive")
        _slot_col = CLR.GOLD if _item["slot"] else CLR.GREEN
        _slot_x = _tier_badge.right + TL.GAP
        _slot_avail_w = _dp_r.right - TL.PAD - _slot_x
        if TF.BODY_XS.size(_slot_txt)[0] <= _slot_avail_w:
            _slot_font = TF.BODY_XS
        else:
            _slot_font = TF.BODY_MICRO
        screen.blit(_slot_font.render(_slot_txt, True, _slot_col),
                    (_slot_x, _sy + 4))
        _sy += _tag_badge.h + TL.PAD

        # ── Effect section ──
        _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO,
                             _dp_r.x + TL.PAD, _sy,
                             _dp_r.w - TL.PAD * 2)
        _desc_lines = ui.wrap_text(TF.BODY_SM, _item["desc"],
                                   _dp_r.w - TL.PAD * 3)
        for _ltxt in _desc_lines:
            screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT),
                        (_dp_r.x + TL.PAD, _sy))
            _sy += TF.BODY_SM.get_height() + 4
        _sy += TL.GAP

        # ── Prereq section ──
        if _item["prereq"]:
            _sy = t_draw_section(screen, "PREREQUISITE", TF.BODY_MICRO,
                                 _dp_r.x + TL.PAD, _sy,
                                 _dp_r.w - TL.PAD * 2)
            _prereq_done = _item["prereq"] in _researched
            _pc = CLR.GREEN if _prereq_done else CLR.RED
            _ps = "COMPLETED" if _prereq_done else "REQUIRED"
            _prereq_max_w = _dp_r.w - TL.PAD * 2 - 120
            if TF.BODY_SM.size(_item["prereq"])[0] <= _prereq_max_w:
                _prereq_font = TF.BODY_SM
            else:
                _prereq_font = TF.BODY_XS
            screen.blit(_prereq_font.render(_item["prereq"], True, _pc),
                        (_dp_r.x + TL.PAD, _sy))
            t_draw_badge(screen, _ps, TF.BODY_MICRO, _pc, _pc,
                         _dp_r.right - TL.PAD
                         - TF.BODY_MICRO.size(_ps)[0] - 30, _sy)
            _sy += _prereq_font.get_height() + TL.GAP

        # ── Tech tree: what this unlocks ──
        _unlocks = [k for k, v in RESEARCH_LAB.items()
                    if v["prereq"] == _sel_name]
        if _unlocks:
            _sy = t_draw_section(
                screen, f"UNLOCKS ({len(_unlocks)})", TF.BODY_MICRO,
                _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
            # Pick smallest font needed across all visible unlock items
            _uk_max_w = _dp_r.w - TL.PAD * 2 - 60
            _uk_font = TF.BODY_XS
            for _uk in _unlocks[:4]:
                if _uk_font.size(_uk)[0] > _uk_max_w:
                    _uk_font = TF.BODY_MICRO
                    break
            for _uk in _unlocks[:4]:
                _ud = _uk in _researched
                _uc = CLR.GREEN if _ud else CLR.DIM
                _u_tier = RESEARCH_LAB[_uk]["tier"]
                _utrc = self.TIER_COLORS.get(_u_tier, CLR.DIM)
                _ubr = t_draw_badge(screen, f"T{_u_tier}", TF.BODY_MICRO,
                                    _utrc, _utrc,
                                    _dp_r.x + TL.PAD, _sy)
                screen.blit(_uk_font.render(_uk, True, _uc),
                            (_ubr.right + TL.MICRO, _sy + 2))
                _sy += _uk_font.get_height() + 4
            if len(_unlocks) > 4:
                _more_s = TF.BODY_MICRO.render(
                    f"and {len(_unlocks) - 4} more", True, CLR.DIM)
                screen.blit(_more_s, (_dp_r.x + TL.PAD + 40, _sy))
                _sy += _more_s.get_height() + 4
            _sy += TL.MICRO

        # ── Category progress ──
        _cat_items = [k for k, v in RESEARCH_LAB.items()
                      if v["tag"] == _tag]
        _cat_done = len([k for k in _cat_items if k in _researched])
        _sy = t_draw_section(screen, f"{_tag} PROGRESS", TF.BODY_MICRO,
                             _dp_r.x + TL.PAD, _sy,
                             _dp_r.w - TL.PAD * 2)
        _cat_bar_r = pygame.Rect(_dp_r.x + TL.PAD, _sy,
                                  _dp_r.w - TL.PAD * 2, TL.BAR_H_THICK)
        t_draw_bar(screen, _cat_bar_r, _cat_done,
                   max(len(_cat_items), 1), _tc)
        _cat_lbl = TF.BODY_MICRO.render(
            f"{_cat_done}/{len(_cat_items)}", True, CLR.TEXT)
        screen.blit(_cat_lbl, (_cat_bar_r.right - _cat_lbl.get_width(),
                               _sy + TL.BAR_H_THICK + 2))
        _sy += TL.BAR_H_THICK + _cat_lbl.get_height() + TL.GAP

        # ── Cost section ──
        _sy = t_draw_section(screen, "RESEARCH COST", TF.BODY_MICRO,
                             _dp_r.x + TL.PAD, _sy,
                             _dp_r.w - TL.PAD * 2)
        _scrap_have = _scraps >= _item["scrap"]
        _scrap_col = CLR.GREEN if _scrap_have else CLR.RED
        _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy,
                         _dp_r.w - TL.PAD * 2,
                         "Scraps", f"{_item['scrap']} (have {_scraps})",
                         value_color=_scrap_col)
        _core_have = _cores >= _item["cores"]
        _core_col = CLR.GREEN if _core_have else CLR.RED
        _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy,
                         _dp_r.w - TL.PAD * 2,
                         "Data Cores", f"{_item['cores']} (have {_cores})",
                         value_color=_core_col)
        # Material costs (if any)
        _mats_cost = _item.get("mats", {})
        if _mats_cost:
            _inv = sd.get("celestial_inventory", {})
            for _mk, _mv in _mats_cost.items():
                _mhave = _inv.get(_mk, 0)
                _mc = CLR.GREEN if _mhave >= _mv else CLR.RED
                _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy,
                                 _dp_r.w - TL.PAD * 2,
                                 _mk, f"{_mv} (have {_mhave})",
                                 value_color=_mc)
        # Chassis prerequisite (super hull protocols / mastery items)
        _req_ch = _item.get("prereq_chassis")
        if _req_ch:
            _ch_owned = _req_ch in sd.get("unlocked_chassis", [])
            _ch_col = CLR.GREEN if _ch_owned else CLR.RED
            _ch_status = "OWNED" if _ch_owned else "NOT OWNED"
            _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy,
                             _dp_r.w - TL.PAD * 2,
                             f"Chassis: {_req_ch}", _ch_status,
                             value_color=_ch_col)
        # Weapon prerequisite (weapon mastery items)
        _req_wp = _item.get("prereq_weapon")
        if _req_wp:
            from settings import WEAPONS
            _wp_owned = _req_wp in sd.get("unlocked_weapons", [])
            _wp_col = CLR.GREEN if _wp_owned else CLR.RED
            _wp_name = WEAPONS.get(_req_wp, {}).get("name", f"Weapon #{_req_wp}")
            _wp_status = "OWNED" if _wp_owned else "NOT OWNED"
            _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy,
                             _dp_r.w - TL.PAD * 2,
                             f"Weapon: {_wp_name}", _wp_status,
                             value_color=_wp_col)
        _sy += TL.GAP

        # ── Action button ──
        _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy,
                              _dp_r.w - TL.PAD * 2, 48)
        self._action_rect = _btn_r if (_can and not _done) else None
        if not _done:
            if _reason == "LOCKED":
                _btn_txt = f"REQUIRES: {_item['prereq']}"
                _btn_col = CLR.RED
            elif _reason == "CHASSIS":
                _btn_txt = f"REQUIRES CHASSIS: {_item.get('prereq_chassis', '???')}"
                _btn_col = CLR.RED
            elif _reason == "WEAPON":
                from settings import WEAPONS
                _rwp = _item.get("prereq_weapon")
                _wn = WEAPONS.get(_rwp, {}).get("name", f"Weapon #{_rwp}") if _rwp else "???"
                _btn_txt = f"REQUIRES WEAPON: {_wn}"
                _btn_col = CLR.RED
            elif _reason == "MATS":
                _inv2 = sd.get("celestial_inventory", {})
                _mns = []
                for _mk2, _mv2 in _item.get("mats", {}).items():
                    _def2 = _mv2 - _inv2.get(_mk2, 0)
                    if _def2 > 0: _mns.append(f"{_def2} {_mk2}")
                _btn_txt = "NEED: " + ", ".join(_mns)
                _btn_col = CLR.RED
            elif _can:
                _btn_txt = "[ENTER] RESEARCH"
                _btn_col = CLR.GREEN
            else:
                _need = []
                if _scraps < _item["scrap"]:
                    _need.append(f"{_item['scrap'] - _scraps} Scraps")
                if _cores < _item["cores"]:
                    _need.append(
                        f"{_item['cores'] - _cores} Data Cores")
                _btn_txt = "NEED: " + ", ".join(_need)
                _btn_col = CLR.RED
        else:
            _btn_txt = "RESEARCHED"
            _btn_col = CLR.GREEN

        pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r,
                         border_radius=4)
        pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1,
                         border_radius=4)
        # Font fallback for long button text
        if TF.TITLE_XS.size(_btn_txt)[0] <= _btn_r.w - TL.PAD * 2:
            _btn_font = TF.TITLE_XS
        else:
            _btn_font = TF.BODY_SM
        _bs = _btn_font.render(_btn_txt, True, _btn_col)
        screen.blit(_bs, _bs.get_rect(center=_btn_r.center))

        screen.set_clip(_prev_clip)

        # ── Message popup ──
        if self.msg_timer > 0:
            self.msg_timer -= 1
            _mc = CLR.GREEN if "RESEARCHED" in self.msg else CLR.RED
            _ms = TF.BODY_SM.render(self.msg, True, _mc)
            screen.blit(_ms, (TL.W // 2 - _ms.get_width() // 2,
                              TL.H - 100))

        # ── Footer ──
        self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Research"),
                          ("L/R", "Category"), ("T", "Tier"),
                          ("PGUP/DN", "Page"), ("ESC", "Back")])


# =====================================================================
#  ARMORY STATE
# =====================================================================

class ArmoryState(State):
    TYPE_COLORS = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}
    TAB_NAMES = ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL", "EQUIPMENT", "SUPPLY", "MERCENARIES"]
    TAB_COLORS = [KINETIC_COLOR, ENERGY_COLOR, EXPLOSIVE_COLOR, ELEMENTAL_COLOR, CLR.BLUE, CLR.GREEN, CLR.RED]
    def enter(self, **kwargs):
        self.tab = 0; self.cursor = 0; self.scroll = 0; self.msg = ""; self.msg_timer = 0
        self._row_rects = {}; self._tab_rects = {}; self._action_rect = None; self._upg_rect = None; self._evo_rect = None; self._footer_rects = []
        self._anim_bg_cache = None; self._anim_bg_size = (0, 0)
        self._build_tabs()
    def _build_tabs(self):
        _all_shared = [w_id for w_id in WEAPONS if w_id >= 10 and WEAPONS[w_id].get("cost", 0) > 0]
        self.tab_items = []
        for _wtype in ("KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"):
            self.tab_items.append(sorted(
                [w for w in _all_shared if WEAPONS[w]["type"] == _wtype],
                key=lambda x: (WEAPONS[x]["tier"], WEAPONS[x]["cost"])))
        self.tab_items.append(list(SHOP_EQUIPMENT.keys()))
        self.tab_items.append(list(SHOP_SUPPLIES.keys()))
        self.tab_items.append(list(SHOP_MERCS.keys()))
    def _current_items(self):
        return self.tab_items[self.tab] if self.tab < len(self.tab_items) else []
    def handle_events(self, event):
        _items = self._current_items()
        _max_i = len(_items)
        # --- Mouse / touch support ---
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            for _ri, _rr in self._row_rects.items():
                if _rr.collidepoint(mx, my) and _ri != self.cursor:
                    self.cursor = _ri
                    if _ri < self.scroll: self.scroll = _ri
                    elif _ri >= self.scroll + 8: self.scroll = _ri - 7
                    break
            # Tab hover (no action, just for future use)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            # Tab clicks
            for _ti, _tr in self._tab_rects.items():
                if _tr.collidepoint(mx, my) and _ti != self.tab:
                    self.tab = _ti; self.cursor = 0; self.scroll = 0; return
            # Row clicks (select + action)
            for _ri, _rr in self._row_rects.items():
                if _rr.collidepoint(mx, my):
                    if self.cursor == _ri:
                        event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(event2)
                    else:
                        self.cursor = _ri
                        if _ri < self.scroll: self.scroll = _ri
                        elif _ri >= self.scroll + 8: self.scroll = _ri - 7
                    return
            # Action button
            if self._action_rect and self._action_rect.collidepoint(mx, my):
                event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                self.handle_events(event2); return
            # Upgrade button
            if self._upg_rect and self._upg_rect.collidepoint(mx, my):
                event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_u)
                self.handle_events(event2); return
            # Evolve button
            if self._evo_rect and self._evo_rect.collidepoint(mx, my):
                event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
                self.handle_events(event2); return
            # Footer button clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
                               "U": pygame.K_u, "E": pygame.K_e, "L/R": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            if _max_i > 0:
                if event.button == 4: self.scroll = max(0, self.scroll - 1); self.cursor = max(0, self.cursor - 1)
                else: self.scroll = min(max(0, _max_i - 8), self.scroll + 1); self.cursor = min(_max_i - 1, self.cursor + 1)
            return
        if event.type != pygame.KEYDOWN: return
        if event.key == pygame.K_ESCAPE: self.app.change_state("MENU"); self.app.save_game()
        elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
            self.tab = (self.tab + 1) % len(self.TAB_NAMES); self.cursor = 0; self.scroll = 0
        elif event.key == pygame.K_LEFT:
            self.tab = (self.tab - 1) % len(self.TAB_NAMES); self.cursor = 0; self.scroll = 0
        elif _max_i == 0: return
        elif event.key == pygame.K_UP:
            self.cursor = (self.cursor - 1) % _max_i
            if self.cursor < self.scroll: self.scroll = self.cursor
            elif self.cursor == _max_i - 1: self.scroll = max(0, _max_i - 8)
        elif event.key == pygame.K_DOWN:
            self.cursor = (self.cursor + 1) % _max_i
            if self.cursor >= self.scroll + 8: self.scroll = self.cursor - 7
            elif self.cursor == 0: self.scroll = 0
        elif event.key == pygame.K_RETURN:
            if self.tab <= 3:
                # === WEAPON PURCHASE ===
                w_id = _items[self.cursor]; unlocked = self.app.save_data.get("unlocked_weapons", [10])
                if w_id not in unlocked:
                    # Research gate check
                    _gate = WEAPON_PURCHASE_GATES.get(w_id)
                    if _gate and _gate not in self.app.save_data.get("researched_items", []):
                        self.msg = f"REQUIRES RESEARCH: {_gate}"; self.msg_timer = 120; return
                    cost = WEAPONS[w_id]["cost"]
                    if self.app.save_data.get("credits", 0) >= cost:
                        self.app.save_data["credits"] = self.app.save_data.get("credits", 0) - cost
                        self.app.save_data.setdefault("unlocked_weapons", []).append(w_id)
                        self.msg = f"PURCHASED: {WEAPONS[w_id]['name']}!"; self.msg_timer = 90
                        self.app.save_game()
                    else:
                        self.msg = f"NEED {cost} credits (have {self.app.save_data.get('credits', 0)})"; self.msg_timer = 90
            elif self.tab == 4:
                # === EQUIPMENT PURCHASE ===
                k = _items[self.cursor]; sd = self.app.save_data
                _disc = sd.get("discovered_shop_items", [])
                if k not in _disc: self.msg = "NOT DISCOVERED"; self.msg_timer = 60; return
                _item = SHOP_EQUIPMENT[k]
                _equip_lvls = sd.get("equipment_levels", {})
                _cur_lvl = _equip_lvls.get(k, 0)
                if _cur_lvl >= _item["max_level"]: self.msg = "MAX LEVEL"; self.msg_timer = 60; return
                _cost = _item["cost"] * (_cur_lvl + 1)
                if sd["credits"] < _cost: self.msg = f"NEED {_cost - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                sd["credits"] -= _cost
                _equip_lvls[k] = _cur_lvl + 1; sd["equipment_levels"] = _equip_lvls
                self.msg = f"UPGRADED: {_item['name']} Lv.{_cur_lvl+1}"; self.msg_timer = 90
                self.app.save_game()
            elif self.tab == 5:
                # === SUPPLY PURCHASE ===
                k = _items[self.cursor]; sd = self.app.save_data
                _disc = sd.get("discovered_shop_items", [])
                if k not in _disc: self.msg = "NOT DISCOVERED"; self.msg_timer = 60; return
                _item = SHOP_SUPPLIES[k]
                _purchased = sd.get("purchased_supplies", {})
                _cur_qty = _purchased.get(k, 0)
                if _cur_qty >= _item["max_qty"]: self.msg = "MAX QUANTITY"; self.msg_timer = 60; return
                if sd["credits"] < _item["cost"]: self.msg = f"NEED {_item['cost'] - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                sd["credits"] -= _item["cost"]
                _purchased[k] = _cur_qty + 1; sd["purchased_supplies"] = _purchased
                self.msg = f"PURCHASED: {_item['name']} ({_cur_qty+1}/{_item['max_qty']})"; self.msg_timer = 90
                self.app.save_game()
            elif self.tab == 6:
                # === MERC PURCHASE ===
                k = _items[self.cursor]; sd = self.app.save_data
                _disc = sd.get("discovered_shop_items", [])
                if k not in _disc: self.msg = "NOT DISCOVERED"; self.msg_timer = 60; return
                _item = SHOP_MERCS[k]
                _purchased = sd.get("purchased_supplies", {})
                _cur_qty = _purchased.get(k, 0)
                if _cur_qty >= _item["max_qty"]: self.msg = "ALREADY HIRED"; self.msg_timer = 60; return
                if sd["credits"] < _item["cost"]: self.msg = f"NEED {_item['cost'] - sd['credits']} MORE CREDITS"; self.msg_timer = 60; return
                sd["credits"] -= _item["cost"]
                _purchased[k] = _cur_qty + 1; sd["purchased_supplies"] = _purchased
                self.msg = f"HIRED: {_item['name']}!"; self.msg_timer = 90
                self.app.save_game()
        elif event.key == pygame.K_u and self.tab <= 3:
            # === WEAPON UPGRADE (weapon tabs only) ===
            w_id = _items[self.cursor]; unlocked = self.app.save_data.get("unlocked_weapons", [10])
            if w_id in unlocked:
                cur_lvl = self.app.save_data["weapon_levels"].get(str(w_id), 0)
                evolved = self.app.save_data.get("evolved_weapons", [])
                if w_id in evolved:
                    self.msg = "FULLY EVOLVED MK2"; self.msg_timer = 90
                elif cur_lvl < WEAPON_MAX_LEVEL:
                    gate = WEAPON_RESEARCH_GATES.get(w_id, {})
                    researched = self.app.save_data.get("researched_items", [])
                    next_lvl = cur_lvl + 1
                    _gate_key = f"lv{next_lvl}"
                    _gate_val = gate.get(_gate_key)
                    _blocked = False
                    if _gate_val:
                        if isinstance(_gate_val, dict):
                            _missing = []
                            if _gate_val.get("primary") and _gate_val["primary"] not in researched:
                                _missing.append(_gate_val["primary"])
                            if _gate_val.get("cross") and _gate_val["cross"] not in researched:
                                _missing.append(_gate_val["cross"])
                            if _missing:
                                self.msg = f'REQUIRES: {", ".join(_missing)}'; self.msg_timer = 120
                                _blocked = True
                        elif _gate_val not in researched:
                            self.msg = f"REQUIRES RESEARCH: {_gate_val}"; self.msg_timer = 120
                            _blocked = True
                    if not _blocked:
                        cost = WEAPON_EVOLVE_COST if next_lvl == WEAPON_MAX_LEVEL else WEAPON_UPGRADE_COST * next_lvl
                        if self.app.save_data["credits"] >= cost:
                            self.app.save_data["credits"] -= cost
                            self.app.save_data["weapon_levels"][str(w_id)] = next_lvl
                            if next_lvl == WEAPON_MAX_LEVEL and w_id in EVOLVED_WEAPONS:
                                self.app.save_data.setdefault("evolved_weapons", []).append(w_id)
                                evo_name = EVOLVED_WEAPONS[w_id]["name"]
                                self.msg = f"EVOLVED: {evo_name}! (+50% DMG + perk)"; self.msg_timer = 120
                            else:
                                self.msg = f"UPGRADED to Lv.{next_lvl}! (+{next_lvl*15}% DMG)"; self.msg_timer = 90
                            self.app.save_game()
                        else:
                            self.msg = f"NEED {cost} credits (have {self.app.save_data['credits']})"; self.msg_timer = 90
                else:
                    self.msg = "MAX LEVEL"; self.msg_timer = 90
        elif event.key == pygame.K_e and self.tab <= 3:
            # Legacy evolve key
            w_id = _items[self.cursor]; unlocked = self.app.save_data.get("unlocked_weapons", [10])
            evolved = self.app.save_data.get("evolved_weapons", [])
            if w_id in unlocked and w_id not in evolved:
                cur_lvl = self.app.save_data["weapon_levels"].get(str(w_id), 0)
                if cur_lvl < WEAPON_MAX_LEVEL:
                    self.msg = f"Reach Lv.{WEAPON_MAX_LEVEL} first (use [U] to upgrade)"; self.msg_timer = 90
                else:
                    self.msg = "Use [U] to evolve to MK2"; self.msg_timer = 90
            elif w_id in evolved:
                self.msg = "Already evolved to MK2!"; self.msg_timer = 60
    def update(self):
        if self.msg_timer > 0: self.msg_timer -= 1
    def draw(self, screen):
        _sd = self.app.save_data
        _credits = _sd["credits"]
        _items = self._current_items()
        _cursor = self.cursor; _scroll = self.scroll
        _n = len(_items); _vis = min(8, _n)
        _scroll = min(_scroll, max(0, _n - _vis))
        _tab_color = self.TAB_COLORS[self.tab]

        # ── Resource bar + header with tabs ──
        t_res_bar(screen, _sd)
        _tab_data = [(self.TAB_NAMES[i], self.TAB_COLORS[i]) for i in range(len(self.TAB_NAMES))]
        t_header(screen, "ARMORY", CLR.ORANGE, _tab_data, self.tab)

        # Tab rects for mouse (matches right-aligned header rendering)
        self._tab_rects = t_tab_rects("ARMORY", _tab_data)

        _cr = TL.content_rect()

        # ── Two-column layout ──
        _lw = int(_cr.w * 0.55)
        _rw = _cr.w - _lw
        _lx = _cr.x
        _rx = _cr.x + _lw

        # Vertical divider
        pygame.draw.line(screen, CLR.BORDER, (_rx, _cr.y), (_rx, _cr.bottom), 1)

        # ── Word-wrap helper ──
        _wrap = self.app.ui.wrap_text

        # ═══════════════════════════════════════════════
        # WEAPON TABS (0-3)
        # ═══════════════════════════════════════════════
        if self.tab <= 3:
            _unlocked = _sd.get("unlocked_weapons", [10])
            _evolved = _sd.get("evolved_weapons", [])
            _researched = _sd.get("researched_items", [])
            _show = _items[_scroll:_scroll + _vis]

            # ── LEFT: Weapon list ──
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(70, min(100, _avail_h // max(_vis, 1)))

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))

            if _n > _vis:
                _sc_txt = f"{_scroll + 1}-{_scroll + _vis} of {_n}"
                _sc_s = TF.BODY_MICRO.render(_sc_txt, True, CLR.DIM)
                screen.blit(_sc_s, (_lx + _lw - _sc_s.get_width() - TL.PAD, _list_y - TF.BODY_MICRO.get_height() - 2))

            self._row_rects.clear()
            for _vi, _w_id in enumerate(_show):
                _idx = _scroll + _vi
                _data = WEAPONS[_w_id]
                _is_sel = _cursor == _idx
                _is_owned = _w_id in _unlocked
                _is_evolved = _w_id in _evolved
                _cur_lvl = _sd["weapon_levels"].get(str(_w_id), 0)
                _y = _list_y + _vi * _row_h
                _wtype = _data["type"]
                _tc = self.TYPE_COLORS.get(_wtype, CLR.TEXT)
                _tier = _data["tier"]

                # Research gate check for purchase
                _pgate = WEAPON_PURCHASE_GATES.get(_w_id)
                _pgate_met = _pgate is None or _pgate in _researched

                # Row background
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir
                if not _pgate_met and not _is_owned:
                    _bg = CLR.mix(CLR.RED, 0.04) if _is_sel else CLR.PANEL2
                else:
                    _bg = CLR.mix(_tc, 0.06) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)

                # Left accent bar
                if not _pgate_met and not _is_owned:
                    _bar_c = tuple(max(0, min(255, int(c * (1.0 if _is_sel else 0.4)))) for c in CLR.RED[:3])
                else:
                    _bar_alpha = 1.0 if _is_sel else 0.4
                    _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _tc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))

                # Border highlight for selected
                if _is_sel:
                    _bord_c = CLR.RED if (not _pgate_met and not _is_owned) else _tc
                    pygame.draw.rect(screen, _bord_c, _ir, 2, border_radius=3)

                # Tier diamonds
                _star_x = _lx + 22
                for _si in range(3):
                    _sc = CLR.GOLD if _si < _tier else CLR.BORDER2
                    _sx = _star_x + _si * 14
                    _sy = _y + 12
                    pygame.draw.polygon(screen, _sc, [(_sx + 4, _sy), (_sx + 8, _sy + 4), (_sx + 4, _sy + 8), (_sx, _sy + 4)])

                # Name (with font fallback)
                _name_x = _star_x + 3 * 14 + TL.GAP
                if not _pgate_met and not _is_owned:
                    _name_col = CLR.RED if _is_sel else CLR.DIM
                else:
                    _name_col = _tc if _is_sel else (CLR.GOLD if _is_evolved else (CLR.TEXT if _is_owned else CLR.DIM))
                _disp_name = EVOLVED_WEAPONS[_w_id]["name"] if _is_evolved else _data["name"]
                _arm_max = _lw - (_name_x - _lx) - TL.PAD * 3
                _arm_font = TF.BODY_MD if TF.BODY_MD.size(_disp_name)[0] <= _arm_max else (TF.BODY_SM if TF.BODY_SM.size(_disp_name)[0] <= _arm_max else TF.BODY_XS)
                screen.blit(_arm_font.render(_disp_name, True, _name_col), (_name_x, _y + 8))

                # Description or research requirement (1 line under name)
                if not _pgate_met and not _is_owned:
                    _req_txt = f"Requires Research: {_pgate}"
                    _df = TF.BODY_XS if TF.BODY_XS.size(_req_txt)[0] <= _lw - 60 else TF.BODY_MICRO
                    screen.blit(_df.render(_req_txt, True, CLR.RED), (_lx + 22, _y + 34))
                else:
                    _desc_col = CLR.TEXT if _is_sel else CLR.DIM
                    _desc_lines = _wrap(TF.BODY_MICRO, _data["desc"], _lw - 60)
                    if _desc_lines:
                        screen.blit(TF.BODY_MICRO.render(_desc_lines[0], True, _desc_col), (_lx + 22, _y + 34))

                # Cost badge, LOCKED badge, or level pips (right-aligned)
                _badge_right = _ir.right - TL.PAD
                if _is_owned:
                    _pip_y = _y + _row_h - 22
                    _pip_w = min(_lw - 100, WEAPON_MAX_LEVEL * 20)
                    t_draw_pips(screen, _lx + 22, _pip_y, _pip_w, WEAPON_MAX_LEVEL, _cur_lvl, pip_color=CLR.GOLD)
                    if _is_evolved:
                        _mk2_x = _lx + 22 + _pip_w + TL.MICRO
                        t_draw_badge(screen, "MK2", TF.BODY_MICRO, CLR.GOLD, CLR.GOLD, _mk2_x, _pip_y - 2)
                    elif _cur_lvl >= WEAPON_MAX_LEVEL and _w_id in EVOLVED_WEAPONS:
                        _evo_x = _lx + 22 + _pip_w + TL.MICRO
                        t_draw_badge(screen, "EVO?", TF.BODY_MICRO, CLR.ORANGE, CLR.ORANGE, _evo_x, _pip_y - 2)
                elif not _pgate_met:
                    t_draw_badge(screen, "LOCKED", TF.BODY_MICRO, CLR.RED, CLR.RED,
                                 _badge_right - TF.BODY_MICRO.size("LOCKED")[0] - 14, _y + 8)
                else:
                    _cost = _data["cost"]
                    _can_buy = _credits >= _cost
                    _badge_txt = f"{_cost}cr"
                    _badge_col = CLR.GOLD if _can_buy else CLR.RED
                    t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col,
                                 _badge_right - TF.BODY_MICRO.size(_badge_txt)[0] - 14, _y + 8)

            screen.set_clip(_prev_clip)

            # Scroll indicator
            if _n > _vis and _n > 0:
                _track_h = _vis * _row_h
                _thumb_h = max(30, int(_track_h * _vis / _n))
                _thumb_y = _list_y + int((_track_h - _thumb_h) * _scroll / max(1, _n - _vis))
                _track_x = _lx + _lw - 12
                pygame.draw.rect(screen, CLR.BORDER2, pygame.Rect(_track_x, _list_y, 4, _track_h), border_radius=2)
                pygame.draw.rect(screen, CLR.DIM, pygame.Rect(_track_x, _thumb_y, 4, _thumb_h), border_radius=2)

            # ── RIGHT: Weapon detail panel ──
            if _n > 0:
                _w_id = _items[min(_cursor, _n - 1)]
                _data = WEAPONS[_w_id]
                _wtype = _data["type"]
                _tc = self.TYPE_COLORS.get(_wtype, CLR.TEXT)
                _tier = _data["tier"]
                _is_owned = _w_id in _unlocked
                _is_evolved = _w_id in _evolved
                _cur_lvl = _sd["weapon_levels"].get(str(_w_id), 0)
                _pgate = WEAPON_PURCHASE_GATES.get(_w_id)
                _pgate_met = _pgate is None or _pgate in _researched

                _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
                _prev_clip = screen.get_clip()
                screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
                t_draw_panel(screen, _dp_r, accent_color=_tc, accent_side='top')

                _ry = _dp_r.y + TL.PAD

                # Header: weapon name + status
                if _is_evolved:
                    _disp_name = EVOLVED_WEAPONS[_w_id]["name"]; _status_txt = "EVOLVED MK2"; _status_col = CLR.GOLD
                elif _is_owned:
                    _status_txt = f"OWNED  Lv.{_cur_lvl}/{WEAPON_MAX_LEVEL}"; _status_col = CLR.GREEN; _disp_name = _data["name"]
                elif not _pgate_met:
                    _status_txt = "RESEARCH REQUIRED"; _status_col = CLR.RED; _disp_name = _data["name"]
                else:
                    _status_txt = "AVAILABLE"; _status_col = CLR.DIM; _disp_name = _data["name"]

                _dp_cw = _dp_r.w - TL.PAD * 2
                _hdr_font = TF.TITLE_SM if TF.TITLE_SM.size(_disp_name)[0] <= _dp_cw else TF.TITLE_XS
                _ns = _hdr_font.render(_disp_name, True, _tc)
                screen.blit(_ns, (_dp_r.x + TL.PAD, _ry))
                _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
                screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(), _ry + 6))
                _ry += _ns.get_height() + TL.GAP

                # Type + tier info
                t_draw_badge(screen, _wtype, TF.BODY_MICRO, _tc, _tc, _dp_r.x + TL.PAD, _ry)
                _tier_x = _dp_r.x + TL.PAD + TF.BODY_MICRO.size(_wtype)[0] + 28 + TL.GAP
                for _si in range(3):
                    _sc = CLR.GOLD if _si < _tier else CLR.BORDER2
                    _sx = _tier_x + _si * 14
                    _sy = _ry + 6
                    pygame.draw.polygon(screen, _sc, [(_sx + 4, _sy), (_sx + 8, _sy + 4), (_sx + 4, _sy + 8), (_sx, _sy + 4)])
                _tier_label_x = _tier_x + 3 * 14 + TL.MICRO
                screen.blit(TF.BODY_MICRO.render(f"Tier {_tier}", True, CLR.DIM), (_tier_label_x, _ry + 4))
                _ry += 30

                # Weapon animation preview (minimized)
                _anim_fn = WEAPON_ANIM_FNS.get(_w_id)
                if _anim_fn:
                    _anim_w = int(_dp_cw * 0.3)
                    _anim_h = int(_anim_w * 0.4)
                    _anim_r = pygame.Rect(_dp_r.x + TL.PAD, _ry, _anim_w, _anim_h)
                    _ab_sz = (_anim_r.w, _anim_r.h)
                    if self._anim_bg_cache is None or self._anim_bg_size != _ab_sz:
                        self._anim_bg_cache = pygame.Surface(_ab_sz, pygame.SRCALPHA)
                        self._anim_bg_cache.fill((3, 5, 10, 220))
                        self._anim_bg_size = _ab_sz
                    screen.blit(self._anim_bg_cache, _anim_r.topleft)
                    pygame.draw.rect(screen, CLR.BORDER2, _anim_r, 1)
                    _anim_t = pygame.time.get_ticks() / 1000.0
                    _anim_fn(screen, _anim_r, _anim_t)
                    _ry = _anim_r.bottom + TL.MICRO

                # RESEARCH REQUIREMENT section (for unpurchased weapons with a gate)
                if not _is_owned and _pgate:
                    _ry = t_draw_section(screen, "RESEARCH REQUIREMENT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _ry, _dp_cw)
                    _gate_col = CLR.GREEN if _pgate_met else CLR.RED
                    _ic_x = _dp_r.x + TL.PAD; _ic_y = _ry + 4
                    if _pgate_met:
                        pygame.draw.polygon(screen, _gate_col,
                                            [(_ic_x, _ic_y + 5), (_ic_x + 4, _ic_y + 10), (_ic_x + 10, _ic_y)])
                    else:
                        pygame.draw.line(screen, _gate_col, (_ic_x, _ic_y), (_ic_x + 8, _ic_y + 8), 2)
                        pygame.draw.line(screen, _gate_col, (_ic_x + 8, _ic_y), (_ic_x, _ic_y + 8), 2)
                    screen.blit(TF.BODY_SM.render(_pgate, True, _gate_col), (_dp_r.x + TL.PAD + 16, _ry))
                    _ry += TF.BODY_SM.get_height() + 4
                    if not _pgate_met:
                        from research_lab import RESEARCH_LAB
                        _gd = RESEARCH_LAB.get(_pgate, {})
                        _gtag = _gd.get("tag", ""); _gtier = _gd.get("tier", 0)
                        _wtags = {"KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL", "COMBAT"}
                        _gtab = "WEAPONS" if _gtag in _wtags else "CHASSIS"
                        _hint = f"Find in Research: {_gtab} > {_gtag} (Tier {_gtier})"
                        screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.ORANGE), (_dp_r.x + TL.PAD, _ry))
                    else:
                        screen.blit(TF.BODY_MICRO.render("Research completed", True, CLR.DIM), (_dp_r.x + TL.PAD, _ry))
                    _ry += TF.BODY_MICRO.get_height() + TL.GAP

                # Best for section
                _ry = t_draw_section(screen, "BEST FOR", TF.BODY_MICRO, _dp_r.x + TL.PAD, _ry, _dp_cw)
                _when_lines = _wrap(TF.BODY_SM, _data.get("when", ""), _dp_cw - TL.PAD)
                for _ltxt in _when_lines:
                    screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _ry))
                    _ry += TF.BODY_SM.get_height() + 2
                _ry += TL.MICRO

                # Stats section
                _ry = t_draw_section(screen, "STATS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _ry, _dp_cw)
                if _is_owned:
                    _dmg_bonus = _cur_lvl * 15
                    _evo_bonus = 50 if _is_evolved else 0
                    _total_bonus = _dmg_bonus + _evo_bonus
                    _ry = t_stat_row(screen, _dp_r.x + TL.PAD, _ry, _dp_cw,
                                     "Level", f"{_cur_lvl}/{WEAPON_MAX_LEVEL}",
                                     value_color=CLR.GOLD if _cur_lvl >= WEAPON_MAX_LEVEL else _tc)
                    _ry = t_stat_row(screen, _dp_r.x + TL.PAD, _ry, _dp_cw,
                                     "DMG Bonus", f"+{_total_bonus}%",
                                     value_color=CLR.GOLD if _total_bonus > 0 else CLR.DIM)
                    if _is_evolved:
                        _perk_txt = EVOLVED_WEAPONS[_w_id]["perk"]
                        _ry += 4
                        _perk_lines = _wrap(TF.BODY_MICRO, _perk_txt, _dp_cw - TL.PAD)
                        for _ptxt in _perk_lines:
                            screen.blit(TF.BODY_MICRO.render(_ptxt, True, CLR.GOLD), (_dp_r.x + TL.PAD, _ry))
                            _ry += TF.BODY_MICRO.get_height() + 2
                else:
                    _ry = t_stat_row(screen, _dp_r.x + TL.PAD, _ry, _dp_cw,
                                     "Cost", f"{_data['cost']}cr",
                                     value_color=CLR.GOLD if _credits >= _data["cost"] else CLR.RED)
                _ry += TL.MICRO

                # Upgrade progress bar
                if _is_owned and not _is_evolved:
                    _ry = t_draw_section(screen, "UPGRADE PROGRESS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _ry, _dp_cw)
                    _bar_r = pygame.Rect(_dp_r.x + TL.PAD, _ry, _dp_cw - TL.PAD, TL.BAR_H_THICK)
                    t_draw_bar(screen, _bar_r, _cur_lvl, max(WEAPON_MAX_LEVEL, 1), _tc)
                    _pct_s = TF.BODY_MICRO.render(f"Lv.{_cur_lvl}/{WEAPON_MAX_LEVEL}", True, CLR.TEXT)
                    screen.blit(_pct_s, (_bar_r.right - _pct_s.get_width(), _ry + TL.BAR_H_THICK + 2))
                    _ry += TL.BAR_H_THICK + _pct_s.get_height() + TL.MICRO

                # Upgrade path (research requirements)
                _w_gates = WEAPON_RESEARCH_GATES.get(_w_id, {})
                if _w_gates and _is_owned and not _is_evolved:
                    _gate_labels = {"lv2": "Lv2", "lv3": "Lv3", "lv4": "Lv4", "lv5": "Lv5", "lv6": "MK2", "mastery": "Mastery"}
                    _gate_keys = ("lv2", "lv3", "lv4", "lv5", "lv6")
                    _has_any_gate = any(_w_gates.get(_gk) for _gk in _gate_keys)
                    if _has_any_gate:
                        _ry = t_draw_section(screen, "UPGRADE PATH", TF.BODY_MICRO, _dp_r.x + TL.PAD, _ry, _dp_cw)
                        _gate_font = TF.BODY_MICRO
                        for _gkey in _gate_keys:
                            _gate_val = _w_gates.get(_gkey)
                            if not _gate_val: continue
                            _glbl = _gate_labels.get(_gkey, _gkey)
                            if isinstance(_gate_val, dict):
                                for _rk, _rname in _gate_val.items():
                                    if not _rname: continue
                                    _done = _rname in _researched
                                    _ic_col = CLR.GREEN if _done else CLR.ORANGE
                                    _ic_x = _dp_r.x + TL.PAD; _ic_y = _ry + 4
                                    if _done:
                                        pygame.draw.polygon(screen, _ic_col, [(_ic_x, _ic_y + 5), (_ic_x + 4, _ic_y + 10), (_ic_x + 10, _ic_y)])
                                    else:
                                        pygame.draw.line(screen, _ic_col, (_ic_x, _ic_y), (_ic_x + 8, _ic_y + 8), 2)
                                        pygame.draw.line(screen, _ic_col, (_ic_x + 8, _ic_y), (_ic_x, _ic_y + 8), 2)
                                    _cross_tag = " [CROSS]" if _rk == "cross" else ""
                                    _gtxt = f"{_glbl}{_cross_tag}: {_rname}"
                                    screen.blit(_gate_font.render(_gtxt, True, CLR.GREEN if _done else CLR.ORANGE), (_dp_r.x + TL.PAD + 16, _ry))
                                    _ry += _gate_font.get_height() + 4
                            else:
                                _done = _gate_val in _researched
                                _ic_col = CLR.GREEN if _done else CLR.ORANGE
                                _ic_x = _dp_r.x + TL.PAD; _ic_y = _ry + 4
                                if _done:
                                    pygame.draw.polygon(screen, _ic_col, [(_ic_x, _ic_y + 5), (_ic_x + 4, _ic_y + 10), (_ic_x + 10, _ic_y)])
                                else:
                                    pygame.draw.line(screen, _ic_col, (_ic_x, _ic_y), (_ic_x + 8, _ic_y + 8), 2)
                                    pygame.draw.line(screen, _ic_col, (_ic_x + 8, _ic_y), (_ic_x, _ic_y + 8), 2)
                                _cross_tag = " [CROSS]" if _gkey == "lv4" else ""
                                _gtxt = f"{_glbl}{_cross_tag}: {_gate_val}"
                                screen.blit(_gate_font.render(_gtxt, True, CLR.GREEN if _done else CLR.ORANGE), (_dp_r.x + TL.PAD + 16, _ry))
                                _ry += _gate_font.get_height() + 4
                        _ry += TL.MICRO

                # Action button
                _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _ry, _dp_cw - TL.PAD, 48)
                self._action_rect = None; self._upg_rect = None; self._evo_rect = None
                if not _is_owned:
                    self._action_rect = _btn_r
                elif _cur_lvl < WEAPON_MAX_LEVEL:
                    self._upg_rect = _btn_r
                if not _is_owned:
                    if not _pgate_met:
                        _bt = "RESEARCH REQUIRED"; _btn_col = CLR.RED
                    elif _credits >= _data["cost"]:
                        _bt = f"BUY  {_data['cost']}cr"; _btn_col = CLR.GREEN
                    else:
                        _bt = f"NEED {_data['cost'] - _credits} MORE CREDITS"; _btn_col = CLR.RED
                    _btn_font = TF.TITLE_XS if TF.TITLE_XS.size(_bt)[0] <= _btn_r.w - TL.PAD * 2 else TF.BODY_SM
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                    _bs = _btn_font.render(_bt, True, _btn_col)
                    screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                elif _is_evolved:
                    pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.1), _btn_r, border_radius=4)
                    pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.35), _btn_r, 1, border_radius=4)
                    _bs = TF.TITLE_XS.render("FULLY EVOLVED MK2", True, CLR.GOLD)
                    screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                elif _cur_lvl < WEAPON_MAX_LEVEL:
                    _next_lvl = _cur_lvl + 1
                    _is_evo_level = (_next_lvl == WEAPON_MAX_LEVEL)
                    _up_cost = WEAPON_EVOLVE_COST if _is_evo_level else WEAPON_UPGRADE_COST * _next_lvl
                    _up_gate = None; _up_gate_list = []
                    if _w_gates:
                        _gate_key = f"lv{_next_lvl}"; _gate_val = _w_gates.get(_gate_key)
                        if _gate_val:
                            if isinstance(_gate_val, dict):
                                for _rk, _rn in _gate_val.items():
                                    if _rn and _rn not in _researched: _up_gate_list.append(_rn)
                                if _up_gate_list: _up_gate = ", ".join(_up_gate_list)
                            elif _gate_val not in _researched: _up_gate = _gate_val
                    if _up_gate:
                        _bt = f"RESEARCH: {_up_gate}"
                        _btn_font = TF.BODY_SM if TF.BODY_SM.size(_bt)[0] <= _btn_r.w - TL.PAD * 2 else TF.BODY_MICRO
                        pygame.draw.rect(screen, CLR.mix(CLR.ORANGE, 0.1), _btn_r, border_radius=4)
                        pygame.draw.rect(screen, CLR.mix(CLR.ORANGE, 0.35), _btn_r, 1, border_radius=4)
                        _bs = _btn_font.render(_bt, True, CLR.ORANGE)
                        screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                    else:
                        _can_up = _credits >= _up_cost
                        if _is_evo_level:
                            _bt = f"EVOLVE MK2  {_up_cost}cr" if _can_up else f"NEED {_up_cost - _credits} MORE CREDITS"
                            _btn_col = CLR.GOLD if _can_up else CLR.RED
                        else:
                            _bt = f"UPGRADE Lv{_next_lvl}  {_up_cost}cr" if _can_up else f"NEED {_up_cost - _credits} MORE CREDITS"
                            _btn_col = CLR.GREEN if _can_up else CLR.RED
                        _btn_font = TF.TITLE_XS if TF.TITLE_XS.size(_bt)[0] <= _btn_r.w - TL.PAD * 2 else TF.BODY_SM
                        pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                        pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                        _bs = _btn_font.render(_bt, True, _btn_col)
                        screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                else:
                    pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.1), _btn_r, border_radius=4)
                    pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.35), _btn_r, 1, border_radius=4)
                    _bs = TF.TITLE_XS.render("MAX LEVEL", True, CLR.GOLD)
                    screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                _ry = _btn_r.bottom + TL.GAP

                # Effectiveness table
                _ry = t_draw_section(screen, "EFFECTIVENESS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _ry, _dp_cw)
                _res_types = ["UNARMORED", "SHIELDED", "ARMORED", "SWARM"]
                for _rt in _res_types:
                    _mult = ENEMY_RESISTANCES.get(_rt, {}).get(_wtype, 1.0)
                    if _mult >= 2.0: _eff_label = "SUPER"; _mc = CLR.GOLD
                    elif _mult >= 1.5: _eff_label = "GOOD"; _mc = CLR.GREEN
                    elif _mult >= 1.0: _eff_label = "NORM"; _mc = CLR.TEXT
                    elif _mult > 0: _eff_label = "WEAK"; _mc = CLR.ORANGE
                    else: _eff_label = "NONE"; _mc = CLR.RED
                    _ry = t_stat_row(screen, _dp_r.x + TL.PAD, _ry, _dp_cw, _rt, _eff_label, value_color=_mc)

                screen.set_clip(_prev_clip)

        # ═══════════════════════════════════════════════
        # EQUIPMENT TAB (4)
        # ═══════════════════════════════════════════════
        elif self.tab == 4:
            _keys = _items
            _disc = _sd.get("discovered_shop_items", [])
            _equip_lvls = _sd.get("equipment_levels", {})
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(60, min(90, _avail_h // max(len(_keys), 1)))
            self._row_rects.clear()
            self._action_rect = None; self._upg_rect = None; self._evo_rect = None

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))
            for _idx, _k in enumerate(_keys):
                _item = SHOP_EQUIPMENT[_k]
                _is_disc = _k in _disc
                _cur_lvl = _equip_lvls.get(_k, 0)
                _is_maxed = _cur_lvl >= _item["max_level"]
                _cost = _item["cost"] * (_cur_lvl + 1) if not _is_maxed else 0
                _can_buy = _credits >= _cost and not _is_maxed and _is_disc
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                _rc = CLR.GOLD if _is_maxed else (_tab_color if _is_disc else CLR.DIM)
                _bg = CLR.mix(_rc, 0.06) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _rc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))
                if _is_sel:
                    pygame.draw.rect(screen, _rc, _ir, 2, border_radius=3)

                if _is_disc:
                    _nc = _rc if _is_sel else (CLR.TEXT if not _is_maxed else CLR.GOLD)
                    _name_raw = _item["name"]
                    _nf = TF.BODY_MD if TF.BODY_MD.size(_name_raw)[0] <= _lw - 160 else TF.BODY_SM
                    screen.blit(_nf.render(_name_raw, True, _nc), (_lx + 22, _y + 6))
                    if _is_maxed:
                        _badge_txt = f"Lv.{_cur_lvl} MAX"
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, CLR.GOLD, CLR.GOLD, _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 6)
                    else:
                        _badge_txt = f"{_cost}cr"
                        _badge_col = CLR.GOLD if _can_buy else CLR.RED
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col, _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 6)
                    _desc = _item.get("desc", ""); _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 30))
                    if _item["max_level"] > 0:
                        t_draw_pips(screen, _lx + 22, _y + _row_h - 22, min(_lw - 60, _item["max_level"] * 30),
                                    _item["max_level"], _cur_lvl, pip_color=_tab_color if not _is_maxed else CLR.GOLD)
                else:
                    screen.blit(TF.BODY_MD.render("???", True, CLR.DIM), (_lx + 22, _y + 6))
                    _cond_key = _item.get("discover", "")
                    _hint = DISCOVERY_CONDITIONS.get(_cond_key, {}).get("hint", "Unknown condition")
                    screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.DIM2), (_lx + 22, _y + 30))
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            if _keys:
                _k = _keys[min(_cursor, len(_keys) - 1)]
                _item = SHOP_EQUIPMENT[_k]
                _is_disc = _k in _disc
                _cur_lvl = _equip_lvls.get(_k, 0)
                _is_maxed = _cur_lvl >= _item["max_level"]
                _cost = _item["cost"] * (_cur_lvl + 1) if not _is_maxed else 0
                _can_buy = _credits >= _cost and not _is_maxed and _is_disc

                _sy = _dp_r.y + 14
                if _is_disc:
                    _name_raw = _item["name"]
                    _hf = TF.TITLE_SM if TF.TITLE_SM.size(_name_raw)[0] <= _dp_r.w - TL.PAD * 3 else TF.TITLE_XS
                    _ns = _hf.render(_name_raw, True, _tab_color)
                    screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                    _status_txt = "MAX LEVEL" if _is_maxed else f"Level {_cur_lvl}/{_item['max_level']}"
                    _status_col = CLR.GOLD if _is_maxed else (CLR.GREEN if _cur_lvl > 0 else CLR.DIM)
                    _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
                    screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(), _sy + 6))
                    _sy += _ns.get_height() + 12

                    _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _desc = _item["desc"]
                    _lines = _wrap(TF.BODY_SM, _desc, _dp_r.w - TL.PAD * 3)
                    for _ltxt in _lines:
                        screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                        _sy += TF.BODY_SM.get_height() + 4
                    _sy += 12

                    _sy = t_draw_section(screen, "DETAILS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Type", "Permanent equipment", value_color=_tab_color)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Max Level", str(_item["max_level"]), value_color=CLR.TEXT)
                    if not _is_maxed:
                        _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                         "Next Level Cost", f"{_cost}cr", value_color=CLR.GOLD)
                    _sy += 8

                    _sy = t_draw_section(screen, "CURRENT BONUS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _val = _item["value"]
                    if isinstance(_val, bool): _bv = "ACTIVE" if _cur_lvl > 0 else "INACTIVE"
                    elif isinstance(_val, float): _bv = f"+{_val * _cur_lvl * 100:.0f}%"
                    else: _bv = f"+{_val * _cur_lvl}"
                    _bc = _tab_color if _cur_lvl > 0 else CLR.DIM
                    screen.blit(TF.BODY_LG.render(_bv, True, _bc), (_dp_r.x + TL.PAD, _sy))
                    _sy += TF.BODY_LG.get_height() + 16

                    _sy = t_draw_section(screen, "PROGRESS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _bar_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 18)
                    t_draw_bar(screen, _bar_r, _cur_lvl, max(_item["max_level"], 1), _tab_color)
                    _pct_s = TF.BODY_MICRO.render(f"{int(_cur_lvl/max(_item['max_level'],1)*100)}%", True, CLR.TEXT)
                    screen.blit(_pct_s, (_bar_r.right - _pct_s.get_width(), _sy + 22))
                    _sy += 44

                    _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                    self._action_rect = _btn_r
                    if not _is_maxed:
                        _btn_col = CLR.GREEN if _can_buy else CLR.RED
                        _bt = f"UPGRADE  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                    else:
                        _btn_col = CLR.GOLD; _bt = "FULLY UPGRADED"
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                    _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
                    screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                else:
                    _ns = TF.TITLE_SM.render("???", True, CLR.DIM)
                    screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                    _sy += _ns.get_height() + 12
                    _sy = t_draw_section(screen, "LOCKED", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _cond_key = _item.get("discover", "")
                    _hint = DISCOVERY_CONDITIONS.get(_cond_key, {}).get("hint", "Unknown condition")
                    screen.blit(TF.BODY_SM.render(_hint, True, CLR.DIM), (_dp_r.x + TL.PAD, _sy))
            screen.set_clip(_prev_clip)

        # ═══════════════════════════════════════════════
        # SUPPLY TAB (5)
        # ═══════════════════════════════════════════════
        elif self.tab == 5:
            _keys = _items
            _disc = _sd.get("discovered_shop_items", [])
            _purchased = _sd.get("purchased_supplies", {})
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(60, min(90, _avail_h // max(len(_keys), 1)))
            self._row_rects.clear()
            self._action_rect = None; self._upg_rect = None; self._evo_rect = None

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))
            for _idx, _k in enumerate(_keys):
                _item = SHOP_SUPPLIES[_k]
                _is_disc = _k in _disc
                _cur_qty = _purchased.get(_k, 0)
                _is_maxed = _cur_qty >= _item["max_qty"]
                _cost = _item["cost"]
                _can_buy = _credits >= _cost and not _is_maxed and _is_disc
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                _rc = CLR.GOLD if _is_maxed else (_tab_color if _is_disc else CLR.DIM)
                _bg = CLR.mix(_rc, 0.06) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _rc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))
                if _is_sel:
                    pygame.draw.rect(screen, _rc, _ir, 2, border_radius=3)

                if _is_disc:
                    _nc = _rc if _is_sel else (CLR.TEXT if not _is_maxed else CLR.GOLD)
                    _name_raw = _item["name"]
                    _nf = TF.BODY_MD if TF.BODY_MD.size(_name_raw)[0] <= _lw - 160 else TF.BODY_SM
                    screen.blit(_nf.render(_name_raw, True, _nc), (_lx + 22, _y + 6))
                    if _is_maxed:
                        _badge_txt = f"{_cur_qty}/{_item['max_qty']}"
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, CLR.GOLD, CLR.GOLD, _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 6)
                    else:
                        _badge_txt = f"{_cost}cr"
                        _badge_col = CLR.GOLD if _can_buy else CLR.RED
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col, _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 6)
                    _desc = _item.get("desc", ""); _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 30))
                    if _item["max_qty"] > 0:
                        t_draw_pips(screen, _lx + 22, _y + _row_h - 22, min(_lw - 60, _item["max_qty"] * 30),
                                    _item["max_qty"], _cur_qty, pip_color=CLR.GREEN if not _is_maxed else CLR.GOLD)
                else:
                    screen.blit(TF.BODY_MD.render("???", True, CLR.DIM), (_lx + 22, _y + 6))
                    _cond_key = _item.get("discover", "")
                    _hint = DISCOVERY_CONDITIONS.get(_cond_key, {}).get("hint", "Unknown condition")
                    screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.DIM2), (_lx + 22, _y + 30))
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            if _keys:
                _k = _keys[min(_cursor, len(_keys) - 1)]
                _item = SHOP_SUPPLIES[_k]
                _is_disc = _k in _disc
                _cur_qty = _purchased.get(_k, 0)
                _is_maxed = _cur_qty >= _item["max_qty"]
                _cost = _item["cost"]
                _can_buy = _credits >= _cost and not _is_maxed and _is_disc

                _sy = _dp_r.y + 14
                if _is_disc:
                    _name_raw = _item["name"]
                    _hf = TF.TITLE_SM if TF.TITLE_SM.size(_name_raw)[0] <= _dp_r.w - TL.PAD * 3 else TF.TITLE_XS
                    _ns = _hf.render(_name_raw, True, _tab_color)
                    screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                    _status_txt = f"FULL ({_cur_qty}/{_item['max_qty']})" if _is_maxed else f"Owned: {_cur_qty}/{_item['max_qty']}"
                    _status_col = CLR.GOLD if _is_maxed else (CLR.GREEN if _cur_qty > 0 else CLR.DIM)
                    _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
                    screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(), _sy + 6))
                    _sy += _ns.get_height() + 12

                    _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _desc = _item["desc"]
                    _lines = _wrap(TF.BODY_SM, _desc, _dp_r.w - TL.PAD * 3)
                    for _ltxt in _lines:
                        screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                        _sy += TF.BODY_SM.get_height() + 4
                    _sy += 12

                    _sy = t_draw_section(screen, "DETAILS", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Type", "Per-run consumable", value_color=CLR.GREEN)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Max Quantity", str(_item["max_qty"]), value_color=CLR.TEXT)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Cost", f"{_cost}cr each", value_color=CLR.GOLD)
                    _sy += 14

                    _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                    self._action_rect = _btn_r
                    if not _is_maxed:
                        _btn_col = CLR.GREEN if _can_buy else CLR.RED
                        _bt = f"BUY  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                    else:
                        _btn_col = CLR.GOLD; _bt = "MAX QUANTITY"
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                    _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
                    screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                else:
                    _ns = TF.TITLE_SM.render("???", True, CLR.DIM)
                    screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                    _sy += _ns.get_height() + 12
                    _sy = t_draw_section(screen, "LOCKED", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _cond_key = _item.get("discover", "")
                    _hint = DISCOVERY_CONDITIONS.get(_cond_key, {}).get("hint", "Unknown condition")
                    screen.blit(TF.BODY_SM.render(_hint, True, CLR.DIM), (_dp_r.x + TL.PAD, _sy))
            screen.set_clip(_prev_clip)

        # ═══════════════════════════════════════════════
        # MERCENARIES TAB (6)
        # ═══════════════════════════════════════════════
        elif self.tab == 6:
            _keys = _items
            _disc = _sd.get("discovered_shop_items", [])
            _purchased = _sd.get("purchased_supplies", {})
            _list_y = _cr.y + TL.GAP
            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(70, min(100, _avail_h // max(len(_keys), 1)))
            self._row_rects.clear()
            self._action_rect = None; self._upg_rect = None; self._evo_rect = None

            _merc_type_colors = {"merc_strike": (255, 160, 40), "merc_heavy": (80, 140, 255),
                                 "merc_bomber": (255, 80, 60), "merc_sniper": (60, 255, 80),
                                 "merc_swarm": (255, 240, 80)}

            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))
            for _idx, _k in enumerate(_keys):
                _item = SHOP_MERCS[_k]
                _is_disc = _k in _disc
                _cur_qty = _purchased.get(_k, 0)
                _is_hired = _cur_qty >= _item["max_qty"]
                _cost = _item["cost"]
                _can_buy = _credits >= _cost and not _is_hired and _is_disc
                _is_sel = _cursor == _idx
                _y = _list_y + _idx * _row_h
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir

                _merc_col = _merc_type_colors.get(_k, CLR.RED)
                _rc = CLR.GOLD if _is_hired else (_merc_col if _is_disc else CLR.DIM)
                _bg = CLR.mix(_rc, 0.08) if _is_sel else CLR.PANEL2
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _rc[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))
                if _is_sel:
                    pygame.draw.rect(screen, _rc, _ir, 2, border_radius=3)

                if _is_disc:
                    _nc = _rc if _is_sel else (CLR.TEXT if not _is_hired else CLR.GOLD)
                    _name_raw = _item["name"]
                    _nf = TF.BODY_MD if TF.BODY_MD.size(_name_raw)[0] <= _lw - 160 else TF.BODY_SM
                    screen.blit(_nf.render(_name_raw, True, _nc), (_lx + 22, _y + 6))
                    # Deploy key badge
                    _deploy_key = MERC_KEY_LABELS.get(_item["value"], "")
                    if _deploy_key:
                        t_draw_badge(screen, f"[{_deploy_key}]", TF.BODY_MICRO, _merc_col, _merc_col,
                                     _lx + 22 + _nf.size(_name_raw)[0] + 12, _y + 8)
                    if _is_hired:
                        _badge_txt = "HIRED"
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, CLR.GOLD, CLR.GOLD,
                                     _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 6)
                    else:
                        _badge_txt = f"{_cost}cr"
                        _badge_col = CLR.GOLD if _can_buy else CLR.RED
                        t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col,
                                     _ir.right - TF.BODY_MICRO.size(_badge_txt)[0] - 36, _y + 6)
                    _desc = _item.get("desc", ""); _dw = _lw - 60
                    _df = TF.BODY_XS if TF.BODY_XS.size(_desc)[0] <= _dw else TF.BODY_MICRO
                    screen.blit(_df.render(_desc, True, CLR.DIM), (_lx + 22, _y + 30))
                else:
                    screen.blit(TF.BODY_MD.render("???", True, CLR.DIM), (_lx + 22, _y + 6))
                    _cond_key = _item.get("discover", "")
                    _hint = DISCOVERY_CONDITIONS.get(_cond_key, {}).get("hint", "Unknown condition")
                    screen.blit(TF.BODY_MICRO.render(_hint, True, CLR.DIM2), (_lx + 22, _y + 30))
            screen.set_clip(_prev_clip)

            # Right detail panel
            _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
            _prev_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
            t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

            if _keys:
                _k = _keys[min(_cursor, len(_keys) - 1)]
                _item = SHOP_MERCS[_k]
                _is_disc = _k in _disc
                _cur_qty = _purchased.get(_k, 0)
                _is_hired = _cur_qty >= _item["max_qty"]
                _cost = _item["cost"]
                _can_buy = _credits >= _cost and not _is_hired and _is_disc
                _merc_col = _merc_type_colors.get(_k, CLR.RED)

                _sy = _dp_r.y + 14
                if _is_disc:
                    _name_raw = _item["name"]
                    _hf = TF.TITLE_SM if TF.TITLE_SM.size(_name_raw)[0] <= _dp_r.w - TL.PAD * 3 else TF.TITLE_XS
                    _ns = _hf.render(_name_raw, True, _merc_col)
                    screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                    _status_txt = "HIRED FOR THIS RUN" if _is_hired else "Available for hire"
                    _status_col = CLR.GOLD if _is_hired else CLR.DIM
                    _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
                    screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(), _sy + 6))
                    _sy += _ns.get_height() + 12

                    _sy = t_draw_section(screen, "SQUAD INFO", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _merc_stats = MERC_STATS.get(_item["value"], {})
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Ships", str(_merc_stats.get("count", "?")), value_color=CLR.TEXT)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "HP Each", str(_merc_stats.get("hp", "?")), value_color=CLR.GREEN)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Damage", str(_merc_stats.get("dmg", "?")), value_color=CLR.RED)
                    if _merc_stats.get("duration"):
                        _dur_s = f"{_merc_stats['duration'] / 60:.0f}s"
                        _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                         "Duration", _dur_s, value_color=CLR.CYAN)
                    _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                                     "Deploy Key", f"[{MERC_KEY_LABELS.get(_item['value'], '?')}]", value_color=_merc_col)
                    _sy += 12

                    _sy = t_draw_section(screen, "DESCRIPTION", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _desc = _item["desc"]
                    _lines = _wrap(TF.BODY_SM, _desc, _dp_r.w - TL.PAD * 3)
                    for _ltxt in _lines:
                        screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
                        _sy += TF.BODY_SM.get_height() + 4
                    _sy += 14

                    _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
                    self._action_rect = _btn_r
                    if not _is_hired:
                        _btn_col = CLR.GREEN if _can_buy else CLR.RED
                        _bt = f"HIRE  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                    else:
                        _btn_col = CLR.GOLD; _bt = "ALREADY HIRED"
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
                    pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
                    _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
                    screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
                else:
                    _ns = TF.TITLE_SM.render("???", True, CLR.DIM)
                    screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))
                    _sy += _ns.get_height() + 12
                    _sy = t_draw_section(screen, "LOCKED", TF.BODY_MICRO, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
                    _cond_key = _item.get("discover", "")
                    _hint = DISCOVERY_CONDITIONS.get(_cond_key, {}).get("hint", "Unknown condition")
                    screen.blit(TF.BODY_SM.render(_hint, True, CLR.DIM), (_dp_r.x + TL.PAD, _sy))
            screen.set_clip(_prev_clip)

        # ── Message popup (centered on screen) ──
        if self.msg_timer > 0:
            self.msg_timer -= 1
            if "PURCHASED" in self.msg or "UPGRADED" in self.msg or "HIRED" in self.msg:
                _mc = CLR.GREEN
            elif "EVOLVED" in self.msg:
                _mc = CLR.GOLD
            else:
                _mc = CLR.RED
            _msg_font = TF.BODY_MD if TF.BODY_MD.size(self.msg)[0] <= TL.W - TL.MARGIN * 4 else TF.BODY_SM
            _msg_s = _msg_font.render(self.msg, True, _mc)
            _msg_w = _msg_s.get_width() + TL.PAD * 4
            _msg_h = _msg_s.get_height() + TL.PAD * 2
            _msg_r = pygame.Rect(TL.W // 2 - _msg_w // 2, TL.H - TL.FOOTER_H - _msg_h - TL.GAP,
                                 _msg_w, _msg_h)
            pygame.draw.rect(screen, CLR.PANEL, _msg_r, border_radius=4)
            pygame.draw.rect(screen, _mc, _msg_r, 2, border_radius=4)
            screen.blit(_msg_s, _msg_s.get_rect(center=_msg_r.center))

        # ── Footer ──
        if self.tab <= 3:
            self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Buy"),
                              ("U", "Upgrade / Evolve"), ("L/R", "Category"), ("ESC", "Back")])
        else:
            self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Buy"),
                              ("L/R", "Category"), ("ESC", "Back")])


# =====================================================================
#  WORKSHOP STATE
# =====================================================================

class WorkshopState(State):
    TAB_NAMES = ["DEVICES", "WEAPONS", "BLUEPRINTS"]
    TAB_COLORS = [(100, 220, 255), (255, 160, 80), (200, 180, 255)]
    def enter(self, **kwargs):
        self.tab = 0; self.cursor = 0; self.scroll = 0; self.msg = ""; self.msg_timer = 0
        self._row_rects = {}; self._tab_rects = {}; self._action_rect = None; self._footer_rects = []
        self._build_tabs()
    def _build_tabs(self):
        self.tab_recipes = [
            [n for n, r in WORKSHOP_RECIPES.items() if r["type"].startswith("device_")],
            [n for n, r in WORKSHOP_RECIPES.items() if r["type"] == "weapon"],
            [n for n, r in WORKSHOP_RECIPES.items() if r["type"] == "blueprint"],
        ]
    def _try_craft(self, name):
        recipe = WORKSHOP_RECIPES[name]
        sd = self.app.save_data
        if name in sd.get("crafted_items", []): return
        inv = sd.setdefault("celestial_inventory", {})
        if not all(inv.get(mat,0) >= qty for mat,qty in recipe["mats"].items()):
            needs = [f"{qty - inv.get(mat,0)} {mat}" for mat, qty in recipe["mats"].items() if inv.get(mat,0) < qty]
            self.msg = f"NEED: {', '.join(needs)}" if needs else "INSUFFICIENT MATERIALS"
            self.msg_timer = 60; return
        for mat,qty in recipe["mats"].items(): inv[mat] = inv.get(mat,0) - qty
        sd.setdefault("crafted_items", []).append(name)
        if recipe["type"] == "weapon" and "unlock_weapon" in recipe:
            w_id = recipe["unlock_weapon"]
            if w_id not in sd.get("unlocked_weapons", []): sd.setdefault("unlocked_weapons", []).append(w_id)
        elif recipe["type"] == "blueprint":
            if "Overclock" not in sd.get("unlocked_synergies", []): sd.setdefault("unlocked_synergies", []).append("Overclock")
        # Auto-equip devices if slots available
        _craft_msg = f"CRAFTED: {name}!"
        if recipe["type"].startswith("device_"):
            _chassis_name = sd.get("current_chassis", "Standard")
            _chassis_lvl = sd.get("chassis_levels", {}).get(_chassis_name, 1)
            _slot_cfg = CHASSIS_SLOTS.get(_chassis_name, CHASSIS_SLOTS["Standard"]).get(_chassis_lvl, CHASSIS_SLOTS["Standard"][1])
            _max_devices = _slot_cfg.get("devices", 0)
            _equipped = sd.setdefault("equipped_devices", [])
            if name not in _equipped and len(_equipped) < _max_devices:
                _equipped.append(name)
                _craft_msg = f"CRAFTED & EQUIPPED: {name}!"
            elif _max_devices == 0:
                _craft_msg = f"CRAFTED: {name}! (Upgrade chassis for device slots)"
        self.msg = _craft_msg; self.msg_timer = 90
        self.app.save_game()
    def handle_events(self, event):
        recipes = self.tab_recipes[self.tab]
        max_i = len(recipes)
        # --- Mouse / touch support ---
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            for _ri, _rr in self._row_rects.items():
                if _rr.collidepoint(mx, my) and _ri != self.cursor:
                    self.cursor = _ri
                    self.scroll = max(0, min(max(0, max_i - 4), _ri - 1))
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            # Tab clicks
            for _ti, _tr in self._tab_rects.items():
                if _tr.collidepoint(mx, my) and _ti != self.tab:
                    self.tab = _ti; self.cursor = 0; self.scroll = 0; return
            # Row clicks (select + craft)
            for _ri, _rr in self._row_rects.items():
                if _rr.collidepoint(mx, my):
                    if self.cursor == _ri:
                        event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(event2)
                    else:
                        self.cursor = _ri
                        self.scroll = max(0, min(max(0, max_i - 4), _ri - 1))
                    return
            # Action button click
            if self._action_rect and self._action_rect.collidepoint(mx, my):
                event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                self.handle_events(event2); return
            # Footer button clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
                               "L/R": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            if max_i > 0:
                if event.button == 4: self.scroll = max(0, self.scroll - 1); self.cursor = max(0, self.cursor - 1)
                else: self.scroll = min(max(0, max_i - 4), self.scroll + 1); self.cursor = min(max_i - 1, self.cursor + 1)
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU"); self.app.save_game()
            elif event.key == pygame.K_TAB or event.key == pygame.K_RIGHT:
                self.tab = (self.tab + 1) % 3; self.cursor = 0; self.scroll = 0
            elif event.key == pygame.K_LEFT:
                self.tab = (self.tab - 1) % 3; self.cursor = 0; self.scroll = 0
            else:
                if max_i == 0: return
                if event.key == pygame.K_UP:
                    self.cursor = (self.cursor - 1) % max_i
                    self.scroll = max(0, min(max(0, max_i-4), self.cursor-1))
                elif event.key == pygame.K_DOWN:
                    self.cursor = (self.cursor + 1) % max_i
                    self.scroll = max(0, min(max(0, max_i-4), self.cursor-1))
                elif event.key == pygame.K_RETURN:
                    if self.cursor < max_i: self._try_craft(recipes[self.cursor])
    def update(self):
        if self.msg_timer > 0: self.msg_timer -= 1
    def draw(self, screen):
        _ui = self.app.ui  # only for wrap_text
        sd = self.app.save_data
        _inv = sd.get("celestial_inventory", {})
        _crafted = sd.get("crafted_items", [])
        _recipes = self.tab_recipes[self.tab]
        _n = len(_recipes)
        _cursor = self.cursor
        _scroll = self.scroll
        _tab_color = self.TAB_COLORS[self.tab]

        # ── Resource bar + header with tabs ──
        t_res_bar(screen, sd)
        _tab_data = []
        for _ti, _tname in enumerate(self.TAB_NAMES):
            _cc = sum(1 for _rn in self.tab_recipes[_ti] if _rn in _crafted)
            _tt = len(self.tab_recipes[_ti])
            _tab_data.append((f"{_tname} ({_cc}/{_tt})", self.TAB_COLORS[_ti]))
        t_header(screen, "STELLAR WORKSHOP", CLR.PURPLE, _tab_data, self.tab)
        # Tab rects for mouse (matches right-aligned header rendering)
        self._tab_rects = t_tab_rects("STELLAR WORKSHOP", _tab_data)

        _cr = TL.content_rect()

        # ── Two-column layout: 55% left, 45% right ──
        _lw = int(_cr.w * 0.55)
        _rw = _cr.w - _lw
        _lx = _cr.x
        _rx = _cr.x + _lw
        pygame.draw.line(screen, CLR.BORDER, (_rx, _cr.y), (_rx, _cr.bottom), 1)

        _list_y = _cr.y + TL.GAP
        _vis = min(6, _n)
        _scroll = min(_scroll, max(0, _n - _vis))
        _show = _recipes[_scroll:_scroll + _vis] if _n > 0 else []

        # ─────────────────────────────────────
        # LEFT PANEL: Recipe list
        # ─────────────────────────────────────
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(_lx, _cr.y, _lw, _cr.h))

        if _n == 0:
            # Empty state
            _empty_s = TF.BODY_MD.render("No recipes in this category.", True, CLR.DIM)
            screen.blit(_empty_s, (_lx + TL.PAD, _list_y + TL.PAD))
        else:
            # Scroll indicator text
            if _n > _vis:
                _si_txt = f"{_scroll + 1}-{_scroll + _vis} of {_n}"
                _si_s = TF.BODY_MICRO.render(_si_txt, True, CLR.DIM)
                screen.blit(_si_s, (_lx + _lw - _si_s.get_width() - TL.PAD - 10, _list_y - 2))

            _avail_h = _cr.h - TL.GAP * 2
            _row_h = max(90, min(130, _avail_h // max(_vis, 1)))

            self._row_rects.clear()
            for _vi, _rname in enumerate(_show):
                _idx = _scroll + _vi
                _recipe = WORKSHOP_RECIPES[_rname]
                _is_sel = _cursor == _idx
                _is_crafted = _rname in _crafted
                _y = _list_y + _vi * _row_h
                _rtype = _recipe["type"]

                # Determine type label and color
                if _rtype.startswith("device_"):
                    _sub = _rtype.replace("device_", "")
                    _type_label = _sub.upper()
                    _type_col = self.TAB_COLORS[0]
                elif _rtype == "weapon":
                    _type_label = "WEAPON"
                    _type_col = self.TAB_COLORS[1]
                else:
                    _type_label = "BLUEPRINT"
                    _type_col = self.TAB_COLORS[2]

                # Row background
                _rc = _tab_color if _is_sel else (_type_col if _is_crafted else CLR.BORDER)
                _bg = CLR.mix(_rc, 0.06) if _is_sel else CLR.PANEL2
                _ir = pygame.Rect(_lx, _y, _lw - 8, _row_h - 4)
                self._row_rects[_idx] = _ir
                pygame.draw.rect(screen, _bg, _ir)
                pygame.draw.line(screen, CLR.BORDER2, _ir.bottomleft, _ir.bottomright, 1)

                # Left accent bar
                _bar_alpha = 1.0 if _is_sel else 0.4
                _bar_c = tuple(max(0, min(255, int(c * _bar_alpha))) for c in _type_col[:3])
                pygame.draw.rect(screen, _bar_c, pygame.Rect(_lx, _y, 7, _row_h - 4))

                # Type badge
                t_draw_badge(screen, _type_label, TF.BODY_MICRO, _type_col, _type_col,
                             _lx + TL.PAD, _y + 8)

                # Name (with font fallback)
                _tag_bw = TF.BODY_MICRO.size(_type_label)[0] + 36
                _name_col = _tab_color if _is_sel else (CLR.GOLD if _is_crafted else CLR.TEXT)
                _name_x = _lx + TL.PAD + _tag_bw + TL.MICRO
                _name_max_w = _lw - (_name_x - _lx) - 120
                _name_font = TF.BODY_MD if TF.BODY_MD.size(_rname)[0] <= _name_max_w else TF.BODY_SM
                if _name_font.size(_rname)[0] > _name_max_w:
                    _name_font = TF.BODY_XS
                screen.blit(_name_font.render(_rname, True, _name_col), (_name_x, _y + 6))

                # Description (single line)
                _desc_col = CLR.TEXT if _is_sel else CLR.DIM
                _desc_lines = _ui.wrap_text(TF.BODY_XS, _recipe["desc"], _lw - TL.PAD * 2 - 10)
                if _desc_lines:
                    screen.blit(TF.BODY_XS.render(_desc_lines[0], True, _desc_col),
                                (_lx + TL.PAD, _y + 30))

                # Material costs inline (bottom of row)
                _mat_x = _lx + TL.PAD
                _mat_y = _y + _row_h - 26
                # Check total width to pick font
                _mat_font = TF.BODY_MICRO
                _total_mat_w = sum(_mat_font.size(f"{_mn}:{_mq}")[0] + TL.GAP for _mn, _mq in _recipe["mats"].items())
                if _total_mat_w > _lw - TL.PAD * 2:
                    _mat_font = TF.BODY_MICRO  # already smallest reasonable
                for _mname, _mqty in _recipe["mats"].items():
                    _have = _inv.get(_mname, 0)
                    _mc = CLR.GREEN if _have >= _mqty else CLR.RED
                    _mtxt = f"{_mname}:{_mqty}"
                    screen.blit(_mat_font.render(_mtxt, True, _mc), (_mat_x, _mat_y))
                    _mat_x += _mat_font.size(_mtxt)[0] + TL.GAP

                # Status badge (right side)
                if _is_crafted:
                    _bx = _ir.right - TF.BODY_MICRO.size("CRAFTED")[0] - 36
                    t_draw_badge(screen, "CRAFTED", TF.BODY_MICRO, CLR.GOLD, CLR.GOLD,
                                 _bx, _y + 8)
                else:
                    _can = all(_inv.get(_m, 0) >= _q for _m, _q in _recipe["mats"].items())
                    if _can:
                        _bx = _ir.right - TF.BODY_MICRO.size("READY")[0] - 36
                        t_draw_badge(screen, "READY", TF.BODY_MICRO, CLR.GREEN, CLR.GREEN,
                                     _bx, _y + 8)

            # Scroll track
            if _n > _vis:
                _track_h = _vis * _row_h
                _thumb_h = max(30, int(_track_h * _vis / _n))
                _max_scroll = max(1, _n - _vis)
                _thumb_y = _list_y + int((_track_h - _thumb_h) * _scroll / _max_scroll)
                _track_x = _lx + _lw - 12
                pygame.draw.rect(screen, CLR.BORDER2,
                                 pygame.Rect(_track_x, _list_y, 4, _track_h), border_radius=2)
                pygame.draw.rect(screen, CLR.DIM,
                                 pygame.Rect(_track_x, _thumb_y, 4, _thumb_h), border_radius=2)

        screen.set_clip(_prev_clip)

        # ─────────────────────────────────────
        # RIGHT PANEL: Detail
        # ─────────────────────────────────────
        _dp_r = pygame.Rect(_rx + TL.PAD, _cr.y + TL.PAD, _rw - TL.PAD * 2, _cr.h - TL.PAD * 2)
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(_rx, _cr.y, _rw, _cr.h))
        t_draw_panel(screen, _dp_r, accent_color=_tab_color, accent_side='top')

        if _n == 0:
            # Empty detail
            _es = TF.BODY_MD.render("No recipes available.", True, CLR.DIM)
            screen.blit(_es, (_dp_r.x + TL.PAD, _dp_r.y + TL.PAD * 2))
            screen.set_clip(_prev_clip)
            self._footer_rects = t_footer(screen, [("L/R", "Category"), ("ESC", "Back")])
            return

        _sel_name = _recipes[_cursor] if _cursor < _n else _recipes[0]
        _recipe = WORKSHOP_RECIPES[_sel_name]
        _is_crafted = _sel_name in _crafted
        _rtype = _recipe["type"]

        if _rtype.startswith("device_"):
            _sub = _rtype.replace("device_", "")
            _type_label = _sub.upper()
            _type_col = self.TAB_COLORS[0]
        elif _rtype == "weapon":
            _type_label = "WEAPON"
            _type_col = self.TAB_COLORS[1]
        else:
            _type_label = "BLUEPRINT"
            _type_col = self.TAB_COLORS[2]

        _sy = _dp_r.y + TL.PAD

        # Header: name + status
        _name_font = TF.TITLE_SM
        if _name_font.size(_sel_name)[0] > _dp_r.w - TL.PAD * 2 - 120:
            _name_font = TF.TITLE_XS
        _ns = _name_font.render(_sel_name, True, _tab_color)
        screen.blit(_ns, (_dp_r.x + TL.PAD, _sy))

        _status_txt = "CRAFTED" if _is_crafted else "AVAILABLE"
        _status_col = CLR.GOLD if _is_crafted else CLR.GREEN
        _sts = TF.BODY_MICRO.render(_status_txt, True, _status_col)
        screen.blit(_sts, (_dp_r.right - TL.PAD - _sts.get_width(), _sy + 6))
        _sy += _ns.get_height() + TL.GAP

        # Type badge
        t_draw_badge(screen, _type_label, TF.BODY_MICRO, _type_col, _type_col,
                     _dp_r.x + TL.PAD, _sy)
        _sy += TF.BODY_MICRO.get_height() + TL.PAD

        # Effect section
        _sy = t_draw_section(screen, "EFFECT", TF.BODY_MICRO,
                             _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
        _desc_lines = _ui.wrap_text(TF.BODY_SM, _recipe["desc"], _dp_r.w - TL.PAD * 3)
        for _ltxt in _desc_lines:
            screen.blit(TF.BODY_SM.render(_ltxt, True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
            _sy += TF.BODY_SM.get_height() + 4
        _sy += TL.GAP

        # Materials section with progress bars
        _sy = t_draw_section(screen, "MATERIALS", TF.BODY_MICRO,
                             _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2)
        for _mname, _mqty in _recipe["mats"].items():
            _have = _inv.get(_mname, 0)
            _mcol = CELESTIAL_MATERIALS.get(_mname, {}).get("color", CLR.TEXT)
            _enough = _have >= _mqty
            # Stat row: material name + count
            _sy = t_stat_row(screen, _dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2,
                             _mname, f"{min(_have, _mqty)}/{_mqty}",
                             value_color=CLR.GREEN if _enough else CLR.RED)
            # Progress bar
            _bar_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 3, TL.BAR_H_THICK)
            _pct_val = min(_have, _mqty)
            t_draw_bar(screen, _bar_r, _pct_val, max(_mqty, 1), _mcol)
            _sy += TL.BAR_H_THICK + TL.GAP
        _sy += TL.GAP

        # Action button
        _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy, _dp_r.w - TL.PAD * 2, 48)
        _can_craft = False
        if _is_crafted:
            _btn_col = CLR.GOLD
            _btn_txt = "ALREADY CRAFTED"
        else:
            _prereq_res = _recipe.get("prereq_research")
            _prereq_met = _prereq_res is None or _prereq_res in self.app.save_data.get("researched_items", [])
            _has_mats = all(_inv.get(_m, 0) >= _q for _m, _q in _recipe["mats"].items())
            _can_craft = _has_mats and _prereq_met
            if _can_craft:
                _btn_col = CLR.GREEN
                _btn_txt = "ENTER  CRAFT"
            elif not _prereq_met:
                _btn_col = CLR.RED
                _btn_txt = "RESEARCH REQUIRED: " + str(_prereq_res)
            else:
                _btn_col = CLR.RED
                _needs = [f"{_q - _inv.get(_m, 0)} {_m}" for _m, _q in _recipe["mats"].items() if _inv.get(_m, 0) < _q]
                _btn_txt = "NEED: " + ", ".join(_needs) if _needs else "INSUFFICIENT MATERIALS"
        pygame.draw.rect(screen, CLR.mix(_btn_col, 0.1), _btn_r, border_radius=4)
        pygame.draw.rect(screen, CLR.mix(_btn_col, 0.35), _btn_r, 1, border_radius=4)
        # Font fallback for long button text
        _btn_font = TF.TITLE_XS
        if _btn_font.size(_btn_txt)[0] > _btn_r.w - TL.PAD * 2:
            _btn_font = TF.BODY_SM
        if _btn_font.size(_btn_txt)[0] > _btn_r.w - TL.PAD * 2:
            _btn_font = TF.BODY_XS
        _bs = _btn_font.render(_btn_txt, True, _btn_col)
        screen.blit(_bs, _bs.get_rect(center=_btn_r.center))
        self._action_rect = _btn_r if (_can_craft and not _is_crafted) else None

        screen.set_clip(_prev_clip)

        # ── Message popup ──
        if self.msg_timer > 0:
            _mc = CLR.GOLD if "CRAFTED" in self.msg else CLR.RED
            _ms = TF.BODY_SM.render(self.msg, True, _mc)
            _mw = _ms.get_width() + TL.PAD * 4
            _mh = _ms.get_height() + TL.PAD * 2
            _mx = TL.W // 2 - _mw // 2
            _my = TL.H - TL.FOOTER_H - _mh - TL.GAP
            _msg_r = pygame.Rect(_mx, _my, _mw, _mh)
            pygame.draw.rect(screen, CLR.PANEL, _msg_r, border_radius=4)
            pygame.draw.rect(screen, _mc, _msg_r, 2, border_radius=4)
            screen.blit(_ms, _ms.get_rect(center=_msg_r.center))

        # ── Footer ──
        self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Craft"),
                          ("L/R", "Category"), ("ESC", "Back")])


# =====================================================================
#  GARAGE STATE
# =====================================================================

class GarageState(State):
    TAB_DEFS = [("CHASSIS", CLR.CYAN), ("MODS", CLR.ORANGE), ("DEVICES", CLR.GREEN), ("CO-PILOT", (200, 180, 255))]
    STAT_COLORS = {
        "HP": HEALTH_COLOR, "SPEED": ENERGY_COLOR,
        "DASH": ELEMENTAL_COLOR, "ULT": (200, 120, 255),
    }

    def enter(self, **kwargs):
        self.cursor = 0; self.scroll = 0; self.tab = 0; self.mod_cursor = 0; self.dev_cursor = 0
        self.msg = ""; self.msg_timer = 0
        # Equipment dropdown system (CHASSIS tab)
        self.equip_focus = -1       # -1=chassis list, 0+=equipment slot index
        self.submenu_open = -1      # -1=closed, 0+=slot with open dropdown
        self.sub_cursor = 0         # cursor within open dropdown
        self.sub_scroll = 0         # scroll offset in dropdown
        # Animated stat bars
        self._stat_anim = {"HP": 0.0, "SPEED": 0.0, "DASH": 0.0, "DPS": 0.0}
        # Mouse rects
        self._chassis_rects = {}    # idx -> Rect
        self._equip_rects = {}      # slot_idx -> Rect
        self._dd_rects = {}         # dropdown item idx -> Rect
        self._tab_rects = {}        # tab idx -> Rect
        self._mod_rects = {}        # mod idx -> Rect
        self._dev_rects = {}        # dev idx -> Rect
        self._action_btn_rect = None  # bottom action button
        self._chassis_sb = None     # (x, y, h, max_scroll) for chassis scrollbar
        self._dd_sb = None          # (x, y, h, n_items, max_vis) for dropdown scrollbar
        # Copilot tab state
        self.copilot_cursor = 0
        self.copilot_seat = 0       # 0=primary, 1=secondary
        self._copilot_rects = {}
        self._copilot_seat_rects = {}
        self._footer_rects = []
        # Cached surfaces for stat bar segments + equipment panels (lazy-init in draw)
        self._seg_empty_s = None
        self._seg_fill_s = None
        self._seg_hl_s = None
        self._seg_clip_s = None
        self._glow_surf = None
        self._equip_panel_s = None
        self._dd_hl_s = None
        self._dd_eq_s = None
        self._validate_loadout()    # ensure mods/weapons/devices fit current chassis slots
    def _get_slot_config(self, chassis_name=None):
        if chassis_name is None: chassis_name = self.app.save_data["current_chassis"]
        lvl = self.app.save_data.get("chassis_levels", {}).get(chassis_name, 1)
        return CHASSIS_SLOTS.get(chassis_name, CHASSIS_SLOTS["Standard"]).get(lvl, CHASSIS_SLOTS["Standard"][1])

    def _validate_loadout(self, chassis_name=None):
        """Trim weapons, mods, devices to fit the chassis slot counts."""
        sd = self.app.save_data
        cfg = self._get_slot_config(chassis_name)
        # Weapons
        lo = sd.get("loadout", [10, 11, 16])
        if len(lo) > cfg["weapons"]:
            sd["loadout"] = lo[:cfg["weapons"]]
        # Mods
        active = sd.get("active_synergies", [])
        if len(active) > cfg["mods"]:
            sd["active_synergies"] = active[:cfg["mods"]]
        # Devices
        equipped = sd.get("equipped_devices", [])
        if len(equipped) > cfg["devices"]:
            sd["equipped_devices"] = equipped[:cfg["devices"]]

    def _build_equip_slots(self, chassis_name=None):
        """Build list of equipment slot defs for current chassis."""
        sd = self.app.save_data
        if chassis_name is None: chassis_name = sd["current_chassis"]
        cfg = self._get_slot_config(chassis_name)
        loadout = sd.get("loadout", [10, 11, 16])
        active_mods = sd.get("active_synergies", [])
        equipped_devs = sd.get("equipped_devices", [])
        copilot = sd.get("current_copilot", "None")
        slots = []
        # Weapon slots
        for i in range(cfg["weapons"]):
            wid = loadout[i] if i < len(loadout) else None
            wname = WEAPONS[wid]["name"] if wid and wid in WEAPONS else "Empty"
            wtype = WEAPONS[wid]["type"] if wid and wid in WEAPONS else ""
            tc = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}.get(wtype, CLR.DIM)
            slots.append({"type": "weapon", "idx": i, "label": f"WEAPON {i+1}", "value": wname, "color": tc, "wid": wid})
        return slots

    def _get_dropdown_items(self, slot):
        """Return list of dicts for a slot's dropdown."""
        sd = self.app.save_data
        if slot["type"] == "weapon":
            unlocked = sorted(sd.get("unlocked_weapons", [10]))
            loadout = sd.get("loadout", [10, 11, 16])
            cur = loadout[slot["idx"]] if slot["idx"] < len(loadout) else -1
            return [{"id": wid, "name": WEAPONS[wid]["name"], "equipped": wid == cur,
                     "desc": WEAPONS[wid].get("type", "")} for wid in unlocked if wid in WEAPONS]
        elif slot["type"] == "mods":
            unlocked = sd.get("unlocked_synergies", [])
            active = sd.get("active_synergies", [])
            return [{"id": s, "name": s, "equipped": s in active,
                     "desc": BLUEPRINTS.get(s, {}).get("desc", "")} for s in unlocked]
        elif slot["type"] == "devices":
            crafted = [d for d in sd.get("crafted_items", []) if d in DEVICE_ITEMS]
            equipped = sd.get("equipped_devices", [])
            return [{"id": d, "name": d, "equipped": d in equipped,
                     "desc": WORKSHOP_RECIPES.get(d, {}).get("desc", "")} for d in crafted]
        elif slot["type"] == "copilot":
            unlocked = sd.get("unlocked_copilots", ["None"])
            cur = sd.get("current_copilot", "None")
            return [{"id": c, "name": c, "equipped": c == cur,
                     "desc": COPILOTS.get(c, {}).get("desc", "")} for c in unlocked]
        return []

    def _equip_dropdown_item(self, slot, item):
        """Execute equip action for a dropdown selection."""
        sd = self.app.save_data
        if slot["type"] == "weapon":
            loadout = sd.get("loadout", [10, 11, 16])
            while len(loadout) <= slot["idx"]:
                loadout.append(10)
            loadout[slot["idx"]] = item["id"]
            sd["loadout"] = loadout
            self.msg = f'EQUIPPED: {item["name"]}'; self.msg_timer = 60
        elif slot["type"] == "mods":
            active = sd.get("active_synergies", [])
            cfg = self._get_slot_config()
            if item["id"] in active:
                active.remove(item["id"])
                self.msg = f'UNEQUIPPED: {item["name"]}'; self.msg_timer = 60
            elif len(active) < cfg["mods"]:
                active.append(item["id"])
                self.msg = f'EQUIPPED: {item["name"]}'; self.msg_timer = 60
            else:
                self.msg = f'MOD SLOTS FULL ({cfg["mods"]})'; self.msg_timer = 60
            sd["active_synergies"] = active
        elif slot["type"] == "devices":
            equipped = sd.get("equipped_devices", [])
            cfg = self._get_slot_config()
            if item["id"] in equipped:
                equipped.remove(item["id"])
                self.msg = f'UNEQUIPPED: {item["name"]}'; self.msg_timer = 60
            elif len(equipped) < cfg["devices"]:
                equipped.append(item["id"])
                self.msg = f'EQUIPPED: {item["name"]}'; self.msg_timer = 60
            else:
                self.msg = f'DEVICE SLOTS FULL ({cfg["devices"]})'; self.msg_timer = 60
            sd["equipped_devices"] = equipped
        elif slot["type"] == "copilot":
            sd["current_copilot"] = item["id"]
            self.msg = f'COPILOT: {item["name"]}'; self.msg_timer = 60

    # Weapon DPS data: (total_dmg_per_shot, cooldown_frames)
    # Extracted from fire_weapon() — base_dmg=1, 60fps
    WEAPON_DPS = {
        1: (1.0, 8), 2: (3.0, 35), 3: (1.2, 4), 4: (1.2, 12), 5: (1.5, 12),
        6: (0.4, 2), 7: (1.5, 10), 8: (1.5, 15), 9: (6.0, 55),
        10: (4.0, 60), 11: (5.6, 45), 12: (2.0, 35), 13: (0.4, 2),
        14: (4.5, 50), 15: (20.0, 120), 16: (0.5, 10), 17: (1.5, 40),
        18: (0.1, 20), 19: (3.6, 25), 20: (2.5, 40), 21: (1.8, 30),
        22: (0.8, 15), 23: (3.0, 70), 32: (2.0, 18), 33: (5.0, 50),
        34: (1.0, 35), 35: (0.5, 45), 36: (0.3, 2), 37: (2.5, 30),
        38: (0.7, 3), 39: (0.5, 3),
    }

    def _calc_ship_stats(self, chassis_name=None, loadout_override=None):
        """Compute effective ship stats for display using actual gameplay formulas.
        Returns dict of stat_name: (value, pct)."""
        sd = self.app.save_data
        if chassis_name is None: chassis_name = sd["current_chassis"]
        data = CHASSIS[chassis_name]
        perm = sd["perm_levels"]
        # HP: 3 + perm_health + chassis_hp + device_hp
        device_hp = 2 if "Neutron Hull" in sd.get("equipped_devices", []) else 0
        hp = 3 + perm["health"] + data["hp"] + device_hp
        # SPEED: 8.0 + (perm*0.4) + (chassis*0.5) + device
        spd = 8.0 + perm["speed"] * 0.4 + data["speed"] * 0.5
        if "Ember Drive" in sd.get("equipped_devices", []): spd += 1.0
        # DASH: cooldown frames = max(20, 120 - perm*15 - chassis_dash)
        dash_cd = max(20, 120 - perm["dash"] * 15 - data["dash"])
        # DPS: sum of weapon DPS with level/evolution multipliers
        loadout = loadout_override if loadout_override is not None else sd.get("loadout", [10, 11, 16])
        total_dps = 0
        for wid in loadout:
            if wid in self.WEAPON_DPS:
                dmg_per_shot, cd = self.WEAPON_DPS[wid]
                raw_dps = dmg_per_shot * 60 / max(1, cd)
                wlvl = sd.get("weapon_levels", {}).get(str(wid), 0)
                mult = 1 + wlvl * 0.15
                if wid in sd.get("evolved_weapons", []): mult *= 1.5
                total_dps += raw_dps * mult
        # Normalization: compute across all chassis for bar fill %
        all_hp = [3 + perm["health"] + c["hp"] + device_hp for c in CHASSIS.values()]
        all_spd = [8.0 + perm["speed"] * 0.4 + c["speed"] * 0.5 for c in CHASSIS.values()]
        all_dash = [max(20, 120 - perm["dash"] * 15 - c["dash"]) for c in CHASSIS.values()]
        def norm(val, vals):
            lo, hi = min(vals), max(vals)
            return max(0.05, min(1.0, (val - lo) / max(1, hi - lo)))
        def norm_inv(val, vals):
            lo, hi = min(vals), max(vals)
            return max(0.05, min(1.0, 1.0 - (val - lo) / max(1, hi - lo)))
        max_dps = 60
        return {
            "HP":    (hp, norm(hp, all_hp)),
            "SPEED": (round(spd, 1), norm(spd, all_spd)),
            "DASH":  (dash_cd, norm_inv(dash_cd, all_dash)),
            "DPS":   (round(total_dps, 1), min(1.0, total_dps / max(1, max_dps))),
        }
    def handle_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.tab == 0 and self.submenu_open >= 0:
                    self.submenu_open = -1; return
                if self.tab == 0 and self.equip_focus >= 0:
                    self.equip_focus = -1; return
                self.app.change_state("MENU"); self.app.save_game()
            elif event.key == pygame.K_LEFT:
                _nt = len(self.TAB_DEFS)
                if self.tab == 0 and self.submenu_open < 0 and self.equip_focus < 0:
                    self.tab = (self.tab - 1) % _nt; self.mod_cursor = 0; self.dev_cursor = 0; self.cursor = 0; self.equip_focus = -1; self.submenu_open = -1
                elif self.tab != 0:
                    self.tab = (self.tab - 1) % _nt; self.mod_cursor = 0; self.dev_cursor = 0; self.cursor = 0
            elif event.key == pygame.K_RIGHT:
                _nt = len(self.TAB_DEFS)
                if self.tab == 0 and self.submenu_open < 0 and self.equip_focus < 0:
                    self.tab = (self.tab + 1) % _nt; self.mod_cursor = 0; self.dev_cursor = 0; self.cursor = 0; self.equip_focus = -1; self.submenu_open = -1
                elif self.tab != 0:
                    self.tab = (self.tab + 1) % _nt; self.mod_cursor = 0; self.dev_cursor = 0; self.cursor = 0
            elif event.key == pygame.K_TAB and self.tab == 0:
                # Toggle between chassis list and equipment zone
                if self.submenu_open >= 0:
                    self.submenu_open = -1
                if self.equip_focus < 0:
                    self.equip_focus = 0
                else:
                    self.equip_focus = -1
            elif event.key == pygame.K_TAB and self.tab != 0:
                self.tab = (self.tab + 1) % len(self.TAB_DEFS); self.mod_cursor = 0; self.dev_cursor = 0; self.cursor = 0
            elif self.tab == 0:  # CHASSIS tab
                if self.submenu_open >= 0:
                    # --- Dropdown navigation ---
                    equip_slots = self._build_equip_slots()
                    if 0 <= self.submenu_open < len(equip_slots):
                        items = self._get_dropdown_items(equip_slots[self.submenu_open])
                        n_items = len(items)
                        if event.key == pygame.K_UP:
                            self.sub_cursor = (self.sub_cursor - 1) % max(1, n_items)
                        elif event.key == pygame.K_DOWN:
                            self.sub_cursor = (self.sub_cursor + 1) % max(1, n_items)
                        elif event.key == pygame.K_RETURN and n_items > 0:
                            self._equip_dropdown_item(equip_slots[self.submenu_open], items[self.sub_cursor])
                            self.submenu_open = -1
                elif self.equip_focus >= 0:
                    # --- Equipment slot navigation ---
                    equip_slots = self._build_equip_slots()
                    n_slots = len(equip_slots)
                    if event.key == pygame.K_UP:
                        self.equip_focus = (self.equip_focus - 1) % max(1, n_slots)
                    elif event.key == pygame.K_DOWN:
                        self.equip_focus = (self.equip_focus + 1) % max(1, n_slots)
                    elif event.key == pygame.K_RETURN:
                        if 0 <= self.equip_focus < n_slots:
                            items = self._get_dropdown_items(equip_slots[self.equip_focus])
                            if items:
                                self.submenu_open = self.equip_focus
                                self.sub_cursor = 0; self.sub_scroll = 0
                                # Jump to currently equipped item
                                for i, it in enumerate(items):
                                    if it["equipped"]: self.sub_cursor = i; break
                else:
                    # --- Chassis list navigation (original) ---
                    max_i = len(CHASSIS)
                    row_h = max(28, min(36, (HEIGHT - 84 - 60) // max(max_i, 1)))
                    max_vis = max(1, (HEIGHT - 84 - 60) // row_h)
                    if event.key == pygame.K_UP:
                        self.cursor = (self.cursor - 1) % max_i
                        if self.cursor < self.scroll: self.scroll = self.cursor
                        if self.cursor == max_i - 1: self.scroll = max(0, max_i - max_vis)
                    elif event.key == pygame.K_DOWN:
                        self.cursor = (self.cursor + 1) % max_i
                        if self.cursor >= self.scroll + max_vis: self.scroll = self.cursor - max_vis + 1
                        if self.cursor == 0: self.scroll = 0
                    elif event.key == pygame.K_RETURN:
                        sel = list(CHASSIS.keys())[self.cursor]
                        boss_req = BOSS_LOCKED_CHASSIS.get(sel)
                        if boss_req and boss_req not in self.app.save_data.get("bosses_defeated", []): return
                        if sel in self.app.save_data.get("unlocked_chassis", ["Standard"]):
                            self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
                        elif self.app.save_data.get("credits", 0) >= CHASSIS[sel]["cost"]:
                            self.app.save_data["credits"] = self.app.save_data.get("credits", 0) - CHASSIS[sel]["cost"]; self.app.save_data.setdefault("unlocked_chassis", ["Standard"]).append(sel)
                            self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
                    elif event.key == pygame.K_u:
                        sel = list(CHASSIS.keys())[self.cursor]
                        if sel not in self.app.save_data.get("unlocked_chassis", ["Standard"]):
                            self.msg = "NOT OWNED"; self.msg_timer = 60; return
                        sd = self.app.save_data
                        cur_lvl = sd.get("chassis_levels", {}).get(sel, 1)
                        if cur_lvl >= CHASSIS_MAX_LEVEL:
                            self.msg = "MAX LEVEL"; self.msg_timer = 60; return
                        cost = CHASSIS_UPGRADE_COSTS[cur_lvl + 1]
                        mat_name = CHASSIS_MATERIAL.get(sel, "Neutronium")
                        if (sd.get("scraps", 0) >= cost["scraps"] and sd.get("data_cores", 0) >= cost["data_cores"] and
                            sd.get("celestial_inventory", {}).get(mat_name, 0) >= cost["mats"] and
                            sd.get("lost_elements", 0) >= cost["lost_elements"]):
                            sd["scraps"] = sd.get("scraps", 0) - cost["scraps"]; sd["data_cores"] = sd.get("data_cores", 0) - cost["data_cores"]
                            sd.setdefault("celestial_inventory", {})[mat_name] = sd.get("celestial_inventory", {}).get(mat_name, 0) - cost["mats"]
                            sd["lost_elements"] = sd.get("lost_elements", 0) - cost["lost_elements"]
                            sd.setdefault("chassis_levels", {})[sel] = cur_lvl + 1
                            self.msg = f"UPGRADED TO Lv.{cur_lvl + 1}!"; self.msg_timer = 90
                        else:
                            needs = []
                            ds = cost["scraps"] - sd.get("scraps", 0)
                            if ds > 0: needs.append(f"{ds} Scraps")
                            dd = cost["data_cores"] - sd.get("data_cores", 0)
                            if dd > 0: needs.append(f"{dd} Data Cores")
                            mat_name = CHASSIS_MATERIAL.get(sel, "Neutronium")
                            dm = cost["mats"] - sd.get("celestial_inventory", {}).get(mat_name, 0)
                            if dm > 0: needs.append(f"{dm} {mat_name}")
                            dl = cost["lost_elements"] - sd.get("lost_elements", 0)
                            if dl > 0: needs.append(f"{dl} Lost Elements")
                            self.msg = f"NEED: {', '.join(needs)}" if needs else "INSUFFICIENT RESOURCES"; self.msg_timer = 90
                    elif event.key == pygame.K_f:
                        # Forge super hull
                        sel = list(CHASSIS.keys())[self.cursor]
                        sd = self.app.save_data
                        if sel not in SUPER_HULL_CHASSIS:
                            return
                        if sel in sd.get("super_hull_forged", []):
                            self.msg = "ALREADY FORGED"; self.msg_timer = 60; return
                        _sh_d = SUPER_HULLS.get(sel, {})
                        _sh_r = SUPER_HULL_RESEARCH.get(sel, {})
                        _chain = _sh_r.get("chain", [])
                        _researched = sd.get("researched_items", [])
                        _chain_ok = all(c in _researched for c in _chain)
                        _mast = _sh_r.get("mastery", "")
                        _mast_ok = _mast in _researched if _mast else True
                        _ach_key = _sh_d.get("achievement_key", "")
                        _ach_val = _sh_d.get("achievement_val", 0)
                        _ach_cur = sd.get(_ach_key, sd.get("run_history", {}).get(_ach_key, 0))
                        _ach_ok = _ach_cur >= _ach_val
                        _forge_cost = _sh_d.get("forge_cost", {})
                        _inv = sd.get("celestial_inventory", {})
                        _mats_ok = all(_inv.get(m, 0) >= a for m, a in _forge_cost.items())
                        if _chain_ok and _mast_ok and _ach_ok and _mats_ok:
                            # Consume materials
                            for m, a in _forge_cost.items():
                                sd.setdefault("celestial_inventory", {})[m] = _inv.get(m, 0) - a
                            sd.setdefault("super_hull_forged", []).append(sel)
                            self.msg = f"{_sh_d.get('title', 'SUPER HULL')} FORGED!"; self.msg_timer = 120
                        else:
                            self.msg = "REQUIREMENTS NOT MET"; self.msg_timer = 90
                    elif event.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6,pygame.K_7,pygame.K_8,pygame.K_9,pygame.K_0]:
                        key_offset = event.key - pygame.K_1 if event.key != pygame.K_0 else 9
                        chassis_list = list(CHASSIS.keys())
                        if 0 <= key_offset < len(chassis_list):
                            sel = chassis_list[key_offset]
                            boss_req = BOSS_LOCKED_CHASSIS.get(sel)
                            if boss_req and boss_req not in self.app.save_data.get("bosses_defeated", []): return
                            if sel in self.app.save_data.get("unlocked_chassis", ["Standard"]):
                                self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
                            elif self.app.save_data.get("credits", 0) >= CHASSIS[sel]["cost"]:
                                self.app.save_data["credits"] = self.app.save_data.get("credits", 0) - CHASSIS[sel]["cost"]; self.app.save_data.setdefault("unlocked_chassis", ["Standard"]).append(sel)
                                self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
            elif self.tab == 1:  # MODS tab
                unlocked = self.app.save_data.get("unlocked_synergies", [])
                if not unlocked: return
                max_m = len(unlocked)
                mod_slots = self._get_slot_config()["mods"]
                if event.key == pygame.K_UP: self.mod_cursor = (self.mod_cursor - 1) % max_m
                elif event.key == pygame.K_DOWN: self.mod_cursor = (self.mod_cursor + 1) % max_m
                elif event.key == pygame.K_RETURN:
                    sel = unlocked[self.mod_cursor]
                    active = self.app.save_data.get("active_synergies", [])
                    if sel in active:
                        active.remove(sel); self.app.save_data["active_synergies"] = active
                    elif len(active) < mod_slots:
                        active.append(sel); self.app.save_data["active_synergies"] = active
                    else:
                        self.msg = f"SLOTS FULL ({mod_slots})! Unequip one first."; self.msg_timer = 90
                elif event.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6,pygame.K_7,pygame.K_8,pygame.K_9,pygame.K_0]:
                    key_offset = event.key - pygame.K_1 if event.key != pygame.K_0 else 9
                    if 0 <= key_offset < len(unlocked):
                        sel = unlocked[key_offset]
                        active = self.app.save_data.get("active_synergies", [])
                        if sel in active:
                            active.remove(sel); self.app.save_data["active_synergies"] = active
                        elif len(active) < mod_slots:
                            active.append(sel); self.app.save_data["active_synergies"] = active
                        else:
                            self.msg = f"SLOTS FULL ({mod_slots})! Unequip one first."; self.msg_timer = 90
            elif self.tab == 2:  # DEVICES tab
                crafted_devices = [d for d in self.app.save_data.get("crafted_items", []) if d in DEVICE_ITEMS]
                if not crafted_devices: return
                dev_slots = self._get_slot_config()["devices"]
                if dev_slots <= 0:
                    self.msg = "NO DEVICE SLOTS! Upgrade chassis."; self.msg_timer = 90; return
                max_d = len(crafted_devices)
                if event.key == pygame.K_UP: self.dev_cursor = (self.dev_cursor - 1) % max_d
                elif event.key == pygame.K_DOWN: self.dev_cursor = (self.dev_cursor + 1) % max_d
                elif event.key == pygame.K_RETURN:
                    sel = crafted_devices[self.dev_cursor]
                    equipped = self.app.save_data.get("equipped_devices", [])
                    if sel in equipped:
                        equipped.remove(sel); self.app.save_data["equipped_devices"] = equipped
                    elif len(equipped) < dev_slots:
                        equipped.append(sel); self.app.save_data["equipped_devices"] = equipped
                    else:
                        self.msg = f"DEVICE SLOTS FULL ({dev_slots})! Unequip one first."; self.msg_timer = 90
            elif self.tab == 3:  # CO-PILOT tab
                all_copilots = ["None"] + [c for c in COPILOTS if c != "None"]
                max_cp = len(all_copilots)
                cfg = self._get_slot_config()
                max_seats = cfg.get("copilots", 1)
                sd = self.app.save_data
                save_key = "current_copilot" if self.copilot_seat == 0 else "current_copilot_2"
                other_key = "current_copilot_2" if self.copilot_seat == 0 else "current_copilot"
                if event.key == pygame.K_UP: self.copilot_cursor = (self.copilot_cursor - 1) % max_cp
                elif event.key == pygame.K_DOWN: self.copilot_cursor = (self.copilot_cursor + 1) % max_cp
                elif event.key == pygame.K_RETURN:
                    sel = all_copilots[self.copilot_cursor]
                    unlocked = sd.get("unlocked_copilots", ["None"])
                    # Check boss unlock gate
                    _cp_gate = COPILOTS.get(sel, {}).get("unlock_boss")
                    if _cp_gate and _cp_gate not in sd.get("bosses_defeated", []):
                        self.msg = f"LOCKED: Defeat {_cp_gate} first"; self.msg_timer = 90; return
                    if sel not in unlocked and sel != "None":
                        # Try to recruit
                        cost = COPILOTS.get(sel, {}).get("cost", 0)
                        if sd["credits"] >= cost:
                            sd["credits"] -= cost
                            unlocked.append(sel); sd["unlocked_copilots"] = unlocked
                            sd[save_key] = sel
                            self.msg = f"RECRUITED: {sel}"; self.msg_timer = 60
                        else:
                            self.msg = f"NEED {cost - sd['credits']} MORE CREDITS"; self.msg_timer = 60
                    else:
                        # Assign
                        other = sd.get(other_key, "None")
                        if sel != "None" and sel == other:
                            self.msg = f"ALREADY IN {'SEAT 2' if self.copilot_seat == 0 else 'SEAT 1'}"; self.msg_timer = 60
                        else:
                            sd[save_key] = sel
                            self.msg = f"COPILOT: {sel}" if self.copilot_seat == 0 else f"SEAT 2: {sel}"; self.msg_timer = 60
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and max_seats >= 2:
                    self.copilot_seat = 1 - self.copilot_seat
        elif event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            if self.tab == 0:
                if self.submenu_open >= 0:
                    for di, r in self._dd_rects.items():
                        if r.collidepoint(mx, my): self.sub_cursor = di; break
                elif self.equip_focus >= 0:
                    for si, r in self._equip_rects.items():
                        if r.collidepoint(mx, my): self.equip_focus = si; break
                else:
                    for ci, r in self._chassis_rects.items():
                        if r.collidepoint(mx, my): self.cursor = ci; break
            elif self.tab == 1:
                for mi, r in self._mod_rects.items():
                    if r.collidepoint(mx, my): self.mod_cursor = mi; break
            elif self.tab == 2:
                for di, r in self._dev_rects.items():
                    if r.collidepoint(mx, my): self.dev_cursor = di; break
            elif self.tab == 3:
                for ci, r in self._copilot_rects.items():
                    if r.collidepoint(mx, my): self.copilot_cursor = ci; break
            for ti, r in self._tab_rects.items():
                pass  # hover only on click for tabs
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            # Tab clicks
            for ti, r in self._tab_rects.items():
                if r.collidepoint(mx, my):
                    self.tab = ti; self.cursor = 0; self.mod_cursor = 0; self.dev_cursor = 0
                    self.equip_focus = -1; self.submenu_open = -1; return
            # Action button click (chassis tab: buy/equip/upgrade) — skip when dropdown is open
            if self.tab == 0 and self.submenu_open < 0 and self._action_btn_rect and self._action_btn_rect.collidepoint(mx, my):
                sel = list(CHASSIS.keys())[self.cursor]
                boss_req = BOSS_LOCKED_CHASSIS.get(sel)
                is_locked = boss_req and boss_req not in self.app.save_data.get("bosses_defeated", [])
                if not is_locked:
                    sel_owned = sel in self.app.save_data["unlocked_chassis"]
                    if not sel_owned:
                        fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(fake)
                    else:
                        sel_lvl = self.app.save_data.get("chassis_levels", {}).get(sel, 1)
                        if sel_lvl < CHASSIS_MAX_LEVEL:
                            fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_u)
                            self.handle_events(fake)
                        else:
                            fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                            self.handle_events(fake)
                return
            if self.tab == 0:
                # Dropdown items
                if self.submenu_open >= 0:
                    for di, r in self._dd_rects.items():
                        if r.collidepoint(mx, my):
                            self.sub_cursor = di
                            equip_slots = self._build_equip_slots()
                            if 0 <= self.submenu_open < len(equip_slots):
                                items = self._get_dropdown_items(equip_slots[self.submenu_open])
                                if di < len(items):
                                    self._equip_dropdown_item(equip_slots[self.submenu_open], items[di])
                            self.submenu_open = -1; return
                    # Dropdown scrollbar click
                    if self._dd_sb:
                        dsbx, dsby, dsbh, dsbn, dsbvis = self._dd_sb
                        if dsbx <= mx <= dsbx + 12 and dsby <= my <= dsby + dsbh and dsbn > dsbvis:
                            ratio = (my - dsby) / max(1, dsbh)
                            self.sub_cursor = max(0, min(dsbn - 1, int(ratio * dsbn)))
                            return
                    # Click outside dropdown closes it
                    self.submenu_open = -1; return
                # Equipment slot clicks (toggle dropdown)
                for si, r in self._equip_rects.items():
                    if r.collidepoint(mx, my):
                        if self.submenu_open == si:
                            # Click same slot again -> close
                            self.submenu_open = -1
                        else:
                            self.equip_focus = si
                            equip_slots = self._build_equip_slots()
                            items = self._get_dropdown_items(equip_slots[si]) if si < len(equip_slots) else []
                            if items:
                                self.submenu_open = si; self.sub_cursor = 0; self.sub_scroll = 0
                                for i, it in enumerate(items):
                                    if it["equipped"]: self.sub_cursor = i; break
                        return
                # Chassis list clicks - select only (use action button or ENTER)
                for ci, r in self._chassis_rects.items():
                    if r.collidepoint(mx, my):
                        self.cursor = ci; self.equip_focus = -1
                        return
                # Chassis scrollbar click: click position maps to scroll offset
                if self._chassis_sb:
                    sbx, sby, sbh, sbn, sbvis = self._chassis_sb
                    if sbx <= mx <= sbx + 12 and sby <= my <= sby + sbh and sbn > sbvis:
                        ratio = (my - sby) / max(1, sbh)
                        self.cursor = max(0, min(sbn - 1, int(ratio * sbn)))
                        self.scroll = max(0, min(sbn - sbvis, int(ratio * (sbn - sbvis))))
                        return
            elif self.tab == 1:
                for mi, r in self._mod_rects.items():
                    if r.collidepoint(mx, my):
                        self.mod_cursor = mi
                        fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(fake); return
            elif self.tab == 2:
                for di, r in self._dev_rects.items():
                    if r.collidepoint(mx, my):
                        self.dev_cursor = di
                        fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(fake); return
            elif self.tab == 3:
                # Seat tab clicks
                for si, r in self._copilot_seat_rects.items():
                    if r.collidepoint(mx, my):
                        self.copilot_seat = si; return
                # Copilot row clicks
                for ci, r in self._copilot_rects.items():
                    if r.collidepoint(mx, my):
                        self.copilot_cursor = ci
                        fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                        self.handle_events(fake); return
            # Footer clicks (all tabs)
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
                               "U": pygame.K_u, "TAB": pygame.K_TAB, "L/R": pygame.K_RIGHT,
                               "LEFT/RIGHT": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            # Scroll wheel
            d = -1 if event.button == 4 else 1
            if self.tab == 0:
                if self.submenu_open >= 0:
                    equip_slots = self._build_equip_slots()
                    items = self._get_dropdown_items(equip_slots[self.submenu_open]) if self.submenu_open < len(equip_slots) else []
                    self.sub_cursor = max(0, min(len(items) - 1, self.sub_cursor + d))
                elif self.equip_focus < 0:
                    max_i = len(CHASSIS)
                    self.cursor = max(0, min(max_i - 1, self.cursor + d))
            elif self.tab == 1:
                unlocked = self.app.save_data.get("unlocked_synergies", [])
                if unlocked: self.mod_cursor = max(0, min(len(unlocked) - 1, self.mod_cursor + d))
            elif self.tab == 2:
                crafted_devices = [dd2 for dd2 in self.app.save_data.get("crafted_items", []) if dd2 in DEVICE_ITEMS]
                if crafted_devices: self.dev_cursor = max(0, min(len(crafted_devices) - 1, self.dev_cursor + d))
            elif self.tab == 3:
                all_cp = ["None"] + [c for c in COPILOTS if c != "None"]
                self.copilot_cursor = max(0, min(len(all_cp) - 1, self.copilot_cursor + d))
    def update(self):
        if self.msg_timer > 0: self.msg_timer -= 1

    # ------------------------------------------------------------------
    #  DRAW dispatch
    # ------------------------------------------------------------------
    def draw(self, screen):
        ui = self.app.ui
        sd = self.app.save_data
        # ── Resource bar + header with tabs ──
        t_res_bar(screen, sd)
        _tab_data = [(n, c) for n, c in self.TAB_DEFS]
        t_header(screen, "SHIP GARAGE", CLR.CYAN, _tab_data, self.tab)
        _cr = TL.content_rect()
        # Tab rects for mouse (matches right-aligned header rendering)
        self._tab_rects = t_tab_rects("SHIP GARAGE", _tab_data)
        # Dispatch tab drawing
        _tab_y = _cr.y
        if self.tab == 0:
            self._draw_chassis(screen, ui, sd, _tab_y, _cr)
        elif self.tab == 1:
            self._draw_mods(screen, ui, sd, _tab_y, _cr)
        elif self.tab == 2:
            self._draw_devices(screen, ui, sd, _tab_y, _cr)
        elif self.tab == 3:
            self._draw_copilots(screen, ui, sd, _tab_y, _cr)
        # Message popup
        if self.msg_timer > 0:
            _mc = CLR.GOLD if "UPGRADED" in self.msg else (CLR.GREEN if "ACTIVE" in self.msg else CLR.RED)
            _ms = TF.BODY_SM.render(self.msg, True, _mc)
            _mw = _ms.get_width() + TL.PAD * 4
            _mh = _ms.get_height() + TL.PAD * 2
            _mx = TL.W // 2 - _mw // 2
            _my = TL.H - TL.FOOTER_H - _mh - TL.GAP
            _msg_r = pygame.Rect(_mx, _my, _mw, _mh)
            pygame.draw.rect(screen, CLR.PANEL, _msg_r, border_radius=4)
            pygame.draw.rect(screen, _mc, _msg_r, 2, border_radius=4)
            screen.blit(_ms, _ms.get_rect(center=_msg_r.center))

    # ------------------------------------------------------------------
    #  CHASSIS TAB  (3-column: list | preview | detail)
    # ------------------------------------------------------------------
    def _draw_chassis(self, screen, ui, sd, top_y, cr):
        # Compute 3-column split from cr rect: (0.24, 0.34, 0.42)
        _c1w = int(cr.w * 0.24); _c2w = int(cr.w * 0.34); _c3w = cr.w - _c1w - _c2w
        lx, lw = cr.x, _c1w
        cx, cw = cr.x + _c1w, _c2w
        rx, rw = cr.x + _c1w + _c2w, _c3w
        area_h = cr.bottom - top_y - 8

        chassis_list = list(CHASSIS.keys())
        n = len(chassis_list)
        current = sd["current_chassis"]
        unlocked = sd["unlocked_chassis"]
        bosses = sd.get("bosses_defeated", [])
        levels = sd.get("chassis_levels", {})

        # --- LEFT COLUMN: scrollable chassis list ---
        row_h = max(38, min(48, area_h // max(n, 1)))
        max_vis = area_h // row_h
        _scroll = max(0, min(self.scroll, n - max_vis))
        show = chassis_list[_scroll:_scroll + max_vis]

        t_draw_panel(screen, pygame.Rect(lx, top_y, lw, area_h), accent_color=CLR.CYAN, accent_side='top')
        if n > max_vis:
            # Draw scroll indicator manually (track + thumb)
            _track_x = lx + lw - 6
            _track_h = area_h - 8
            pygame.draw.rect(screen, CLR.BORDER2, (_track_x, top_y + 4, 4, _track_h), 0, 2)
            _thumb_h = max(12, _track_h * max_vis // n)
            _thumb_y = top_y + 4 + int((_track_h - _thumb_h) * _scroll / max(1, n - max_vis))
            pygame.draw.rect(screen, CLR.CYAN, (_track_x, _thumb_y, 4, _thumb_h), 0, 2)
            self._chassis_sb = (lx + lw - 10, top_y + 4, area_h - 8, n, max_vis)
        else:
            self._chassis_sb = None

        self._chassis_rects = {}
        for vi, name in enumerate(show):
            idx = _scroll + vi
            data = CHASSIS[name]
            is_sel = self.cursor == idx
            is_active = name == current
            is_owned = name in unlocked
            boss_req = BOSS_LOCKED_CHASSIS.get(name)
            is_locked = boss_req and boss_req not in bosses
            lvl = levels.get(name, 1)
            y = top_y + 4 + vi * row_h
            self._chassis_rects[idx] = pygame.Rect(lx + 2, y, lw - 4, row_h - 2)

            # Row background
            bg = CLR.mix(data["color"], 0.06) if is_sel else CLR.PANEL2
            pygame.draw.rect(screen, bg, (lx + 2, y, lw - 4, row_h - 2), 0, 3)
            if is_sel:
                pygame.draw.rect(screen, data["color"], (lx + 2, y, lw - 4, row_h - 2), 1, 3)
            # Left color bar
            pygame.draw.rect(screen, data["color"], (lx + 2, y, 3, row_h - 2), 0, 1)

            tx = lx + 8
            mid_y = y + row_h // 2  # vertical center
            # Number badge
            num_str = str((idx + 1) % 10) if idx < 10 else ""
            if num_str:
                ns = TF.BODY_MICRO.render(num_str, True, CLR.DIM)
                badge_h = 18
                pygame.draw.rect(screen, (30, 35, 50), (tx, mid_y - badge_h // 2, 16, badge_h), 0, 3)
                screen.blit(ns, (tx + (16 - ns.get_width()) // 2, mid_y - ns.get_height() // 2))
                tx += 20

            # Name
            if is_locked:
                name_col = CLR.DIM
            elif is_active:
                name_col = CLR.TEXT
            elif is_owned:
                name_col = CLR.TEXT
            else:
                name_col = CLR.DIM
            _dn_mw = lw - (tx - lx) - 60
            _dn_font = TF.BODY_SM if TF.BODY_SM.size(name)[0] <= _dn_mw else TF.BODY_XS
            if _dn_font.size(name)[0] > _dn_mw: _dn_font = TF.BODY_MICRO
            name_y_off = -2 if (is_owned and row_h >= 36) else 0
            screen.blit(_dn_font.render(name, True, name_col), (tx, mid_y - _dn_font.get_height() // 2 + name_y_off))

            # Level dots (below name when row is tall enough)
            if is_owned and row_h >= 36:
                dot_x = tx
                dot_y = mid_y + TF.BODY_SM.get_height() // 2 + 2
                for dl in range(CHASSIS_MAX_LEVEL):
                    dc = data["color"] if dl < lvl else (35, 38, 48)
                    pygame.draw.circle(screen, dc, (dot_x + dl * 9 + 3, dot_y), 3)

            # Super hull tier badge (left of status badge)
            _is_super = name in SUPER_HULL_CHASSIS
            _super_unlocked = name in sd.get("super_hull_unlocked", [])
            _super_forged = name in sd.get("super_hull_forged", [])

            # Status badge (right side, vertically centered)
            badge_by = mid_y - 8
            _badge_right = lx + lw - 6
            if is_locked:
                _bw = TF.BODY_MICRO.size("LOCKED")[0] + 16
                t_draw_badge(screen, "LOCKED", TF.BODY_MICRO, CLR.RED, CLR.RED, _badge_right - _bw, badge_by)
                _badge_right -= _bw + 4
            elif is_active:
                _bw = TF.BODY_MICRO.size("ACTIVE")[0] + 16
                t_draw_badge(screen, "ACTIVE", TF.BODY_MICRO, CLR.GREEN, CLR.GREEN, _badge_right - _bw, badge_by)
                _badge_right -= _bw + 4
            elif not is_owned:
                cost_txt = f"{data['cost']}cr"
                can_buy = sd["credits"] >= data["cost"]
                bc = CLR.GOLD if can_buy else CLR.RED
                _bw = TF.BODY_MICRO.size(cost_txt)[0] + 16
                t_draw_badge(screen, cost_txt, TF.BODY_MICRO, bc, bc, _badge_right - _bw, badge_by)
                _badge_right -= _bw + 4
            # Super hull badge (gold)
            if _is_super:
                if _super_forged:
                    _sh_txt = "SUPER HULL"
                    _sh_col = CLR_SUPER_HULL
                elif _super_unlocked:
                    _sh_txt = "FORGE READY"
                    _sh_col = CLR_WARNING
                else:
                    _sh_txt = "SUPER"
                    _sh_col = CLR_SUPER_LOCKED
                _sh_bw = TF.BODY_MICRO.size(_sh_txt)[0] + 16
                t_draw_badge(screen, _sh_txt, TF.BODY_MICRO, _sh_col, _sh_col, _badge_right - _sh_bw, badge_by)

        # --- CENTER COLUMN: preview ---
        t_draw_panel(screen, pygame.Rect(cx, top_y, cw, area_h), accent_color=CLR.BORDER2, accent_side='top')
        # Dark preview background
        pygame.draw.rect(screen, (8, 10, 16), (cx + 4, top_y + 4, cw - 8, area_h - 8), 0, 4)

        sel_name = chassis_list[self.cursor]
        sel_data = CHASSIS[sel_name]
        sel_color = sel_data["color"]
        sel_lvl = levels.get(sel_name, 1)

        preview_cx = cx + cw // 2
        preview_cy = top_y + area_h // 3
        t = pygame.time.get_ticks() / 1000.0

        # Animated engine glow (matching gameplay style)
        gc = sel_color
        glow_r = min(cw, area_h) // 6
        _glow_sz = glow_r * 2
        if self._glow_surf is None or self._glow_surf.get_width() != _glow_sz:
            self._glow_surf = pygame.Surface((_glow_sz, _glow_sz), pygame.SRCALPHA)
        self._glow_surf.fill((0, 0, 0, 0))
        pulse = 0.6 + 0.4 * abs(math.sin(t * 2.0))
        for r in range(glow_r, 2, -3):
            a = int(80 * pulse * ((1.0 - r / glow_r) ** 1.5))
            pygame.draw.circle(self._glow_surf, (gc[0], gc[1], gc[2], a), (glow_r, glow_r), r)
        screen.blit(self._glow_surf, (preview_cx - glow_r, preview_cy - glow_r + 20))

        # Ship sprite — HD level-aware, facing UP (compact)
        target_sz = min(cw - 40, area_h // 4)
        hd_sprite = get_sprite("chassis_hd", sel_name, level=sel_lvl)
        sprite = hd_sprite or get_sprite("chassis", sel_name, level=sel_lvl) or get_sprite("chassis", sel_name)
        if sprite:
            sw2 = sprite.get_width()
            sh2 = sprite.get_height()
            scale = target_sz / max(sw2, sh2, 1)
            big = pygame.transform.smoothscale(sprite, (int(sw2 * scale), int(sh2 * scale)))
            rect = big.get_rect(center=(preview_cx, preview_cy))
            screen.blit(big, rect)

        # Ship name below preview
        name_y = preview_cy + target_sz // 2 + 10
        ns = TF.TITLE_SM.render(sel_name, True, sel_color)
        screen.blit(ns, (preview_cx - ns.get_width() // 2, name_y))

        # Level indicator
        lvl_txt = f"Level {sel_lvl}/{CHASSIS_MAX_LEVEL}"
        ls = TF.BODY_XS.render(lvl_txt, True, CLR.GOLD if sel_lvl >= CHASSIS_MAX_LEVEL else CLR.DIM)
        screen.blit(ls, (preview_cx - ls.get_width() // 2, name_y + ns.get_height() + 2))

        # Description text
        desc_y = name_y + ns.get_height() + ls.get_height() + 8
        desc_lines = ui.wrap_text(TF.BODY_SM, sel_data["desc"], cw - 28)
        for dl_txt in desc_lines:
            if desc_y + TF.BODY_SM.get_height() > top_y + area_h - 8:
                break
            screen.blit(TF.BODY_SM.render(dl_txt, True, CLR.DIM), (cx + 14, desc_y))
            desc_y += TF.BODY_SM.get_height() + 3

        # "Why pick this ship" section
        _when_text = sel_data.get("when", "")
        if _when_text:
            desc_y += 6
            _wh_label = TF.BODY_XS.render("WHY PICK THIS:", True, CLR.GOLD)
            if desc_y + _wh_label.get_height() < top_y + area_h - 8:
                screen.blit(_wh_label, (cx + 14, desc_y))
                desc_y += _wh_label.get_height() + 2
            _when_lines = ui.wrap_text(TF.BODY_XS, _when_text, cw - 28)
            for _wl_txt in _when_lines:
                if desc_y + TF.BODY_XS.get_height() > top_y + area_h - 8:
                    break
                screen.blit(TF.BODY_XS.render(_wl_txt, True, (255, 220, 140)), (cx + 14, desc_y))
                desc_y += TF.BODY_XS.get_height() + 2

        # Stats summary below description
        desc_y += 6
        _stat_pairs = [
            ("HP", f"{sel_data['hp']:+d}", HEALTH_COLOR),
            ("Speed", f"{sel_data['speed']:+.1f}", ENERGY_COLOR),
            ("Dash", f"{sel_data['dash']:+d}", ELEMENTAL_COLOR),
        ]
        for _sn, _sv, _sc in _stat_pairs:
            if desc_y + TF.BODY_XS.get_height() > top_y + area_h - 8:
                break
            _sl = TF.BODY_XS.render(f"{_sn}: ", True, CLR.DIM)
            _svr = TF.BODY_XS.render(_sv, True, _sc)
            screen.blit(_sl, (cx + 14, desc_y))
            screen.blit(_svr, (cx + 14 + _sl.get_width(), desc_y))
            desc_y += TF.BODY_XS.get_height() + 2

        # --- RIGHT COLUMN: detail + stats + equipment ---
        t_draw_panel(screen, pygame.Rect(rx, top_y, rw, area_h), accent_color=sel_color, accent_side='top')
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(rx, top_y, rw, area_h))

        ry = top_y + 10
        sel_lvl = sd.get("chassis_levels", {}).get(sel_name, 1)
        # Name header (draw manually: name + status badge)
        _hdr_s = TF.TITLE_SM.render(sel_name, True, sel_color)
        screen.blit(_hdr_s, (rx + TL.PAD, ry))
        _status_txt = f"Lv.{sel_lvl}/{CHASSIS_MAX_LEVEL}"
        _status_col = CLR.GOLD if sel_lvl >= CHASSIS_MAX_LEVEL else CLR.CYAN
        t_draw_badge(screen, _status_txt, TF.BODY_MICRO, _status_col, _status_col, rx + TL.PAD + _hdr_s.get_width() + TL.GAP, ry + 4)
        ry += _hdr_s.get_height() + TL.MICRO

        # Ult line
        ult_name = sel_data.get("ult", "")
        if ult_name:
            ult_raw = f"Ultimate: {ult_name}"
            ult_font = TF.BODY_SM if TF.BODY_SM.size(ult_raw)[0] <= rw - 32 else TF.BODY_XS
            screen.blit(ult_font.render(ult_raw, True, (200, 120, 255)), (rx + 16, ry))
            ry += 26

        # --- ANIMATED STAT BARS ---
        ry = t_draw_section(screen, "SHIP STATS", TF.BODY_SM, rx + 16, ry + 2, rw - 32)
        t = pygame.time.get_ticks() / 1000.0

        # Build prospective loadout when browsing weapons in dropdown
        preview_loadout = None
        if self.submenu_open >= 0:
            equip_slots_pre = self._build_equip_slots(sel_name)
            if self.submenu_open < len(equip_slots_pre) and equip_slots_pre[self.submenu_open]["type"] == "weapon":
                items = self._get_dropdown_items(equip_slots_pre[self.submenu_open])
                if items and self.sub_cursor < len(items):
                    preview_loadout = list(sd.get("loadout", [10, 11, 16]))
                    slot_idx = equip_slots_pre[self.submenu_open]["idx"]
                    while len(preview_loadout) <= slot_idx:
                        preview_loadout.append(10)
                    preview_loadout[slot_idx] = items[self.sub_cursor]["id"]

        sel_stats = self._calc_ship_stats(sel_name, loadout_override=preview_loadout)
        cur_stats = self._calc_ship_stats()  # current chassis
        STAT_COLORS_MAP = {"HP": HEALTH_COLOR, "SPEED": ENERGY_COLOR, "DASH": ELEMENTAL_COLOR, "DPS": (255, 120, 60)}
        n_segments = 12
        seg_gap = 4
        bar_x = rx + 60
        seg_total_w = rw - 60 - 54
        seg_w = max(8, (seg_total_w - seg_gap * (n_segments - 1)) // n_segments)
        seg_h = 20
        seg_r = 2  # squared-off look
        # Cache segment surfaces (reused every frame — avoid per-frame allocation)
        if self._seg_empty_s is None or self._seg_empty_s.get_size() != (seg_w, seg_h):
            self._seg_empty_s = pygame.Surface((seg_w, seg_h), pygame.SRCALPHA)
            self._seg_fill_s = pygame.Surface((seg_w, seg_h), pygame.SRCALPHA)
            self._seg_clip_s = pygame.Surface((seg_w, seg_h), pygame.SRCALPHA)
            self._seg_hl_s = pygame.Surface((max(1, seg_w - 2), max(1, seg_h // 2 - 1)), pygame.SRCALPHA)
        for sname in ("HP", "SPEED", "DASH", "DPS"):
            sc = STAT_COLORS_MAP[sname]
            val, pct = sel_stats[sname]
            cur_val, cur_pct = cur_stats[sname]

            # Smooth animation: lerp toward target
            anim_pct = self._stat_anim.get(sname, 0.0)
            anim_pct += (pct - anim_pct) * 0.12
            self._stat_anim[sname] = anim_pct

            filled_segs = anim_pct * n_segments
            raw_delta = val - cur_val
            delta = raw_delta if abs(raw_delta) > 0.05 else 0
            is_comparing = delta != 0 and (sel_name != current or preview_loadout is not None)

            # Label
            screen.blit(TF.BODY_XS.render(sname, True, sc), (rx + 12, ry + (seg_h - TF.BODY_XS.get_height()) // 2))

            # Draw segments (teal rounded-box style)
            for si in range(n_segments):
                sx = bar_x + si * (seg_w + seg_gap)
                seg_fill = max(0.0, min(1.0, filled_segs - si))
                is_filled = seg_fill >= 0.95

                # Empty segment: dark rounded box
                empty_c = (22, 28, 40)
                border_c = (32, 40, 58)
                self._seg_empty_s.fill((0, 0, 0, 0))
                pygame.draw.rect(self._seg_empty_s, empty_c + (230,), (0, 0, seg_w, seg_h), 0, seg_r)
                screen.blit(self._seg_empty_s, (sx, ry))
                pygame.draw.rect(screen, border_c, (sx, ry, seg_w, seg_h), 1, seg_r)

                if is_filled:
                    # Full segment: brightness fades from left (bright) to right (dimmer)
                    grad = 1.0 - (si / n_segments) * 0.45
                    fill_c = (max(0, min(255, int(sc[0] * grad))),
                              max(0, min(255, int(sc[1] * grad))),
                              max(0, min(255, int(sc[2] * grad))))
                    self._seg_fill_s.fill((0, 0, 0, 0))
                    pygame.draw.rect(self._seg_fill_s, fill_c + (240,), (0, 0, seg_w, seg_h), 0, seg_r)
                    screen.blit(self._seg_fill_s, (sx, ry))
                    # Bright border on filled
                    pygame.draw.rect(screen, fill_c, (sx, ry, seg_w, seg_h), 1, seg_r)
                    # Subtle inner highlight (top half lighter)
                    self._seg_hl_s.fill((255, 255, 255, 18 + int(12 * math.sin(t * 2.5 + si * 0.4))))
                    screen.blit(self._seg_hl_s, (sx + 1, ry + 1))
                elif seg_fill > 0:
                    # Partial fill (edge segment)
                    fw = max(2, int(seg_w * seg_fill))
                    edge_c = (max(0, min(255, int(sc[0] * 0.7))),
                              max(0, min(255, int(sc[1] * 0.7))),
                              max(0, min(255, int(sc[2] * 0.7))))
                    self._seg_clip_s.fill((0, 0, 0, 0))
                    pygame.draw.rect(self._seg_clip_s, edge_c + (200,), (0, 0, seg_w, seg_h), 0, seg_r)
                    screen.blit(self._seg_clip_s, (sx, ry), area=pygame.Rect(0, 0, fw, seg_h))


            # Value / delta text (right side)
            val_x = bar_x + n_segments * (seg_w + seg_gap) + 4
            val_cy = ry + (seg_h - TF.BODY_XS.get_height()) // 2
            _vstr = f"{val:.1f}" if isinstance(val, float) else str(int(val))
            if delta != 0 and is_comparing:
                delta_col = (50, 255, 140) if delta > 0 else (255, 80, 70)
                sign = "+" if delta > 0 else ""
                _dstr = f"{sign}{delta:.1f}" if isinstance(delta, float) else f"{sign}{int(delta)}"
                dt = TF.BODY_XS.render(_dstr, True, delta_col)
                screen.blit(dt, (val_x, val_cy))
            else:
                screen.blit(TF.BODY_XS.render(_vstr, True, sc), (val_x, val_cy))
            ry += seg_h + 6

        # --- EQUIPMENT SLOTS (interactive dropdowns) ---
        ry += 2
        ry = t_draw_section(screen, "LOADOUT  [TAB to focus]", TF.BODY_SM, rx + 16, ry, rw - 32)
        equip_slots = self._build_equip_slots(sel_name)
        equip_rects = []
        self._equip_rects = {}
        slot_h_eq = 38
        for si, eslot in enumerate(equip_slots):
            ey = ry + si * (slot_h_eq + 2)
            is_foc = (self.equip_focus == si and self.submenu_open < 0)
            is_open = (self.submenu_open == si)
            has_items = bool(self._get_dropdown_items(eslot))
            is_disabled = not has_items
            ec = eslot["color"] if not is_disabled else (50, 55, 65)
            bg = (ec[0] // 6, ec[1] // 6, ec[2] // 6) if (is_foc or is_open) else CLR.PANEL2
            if is_disabled: bg = (14, 16, 22)
            bc = (0, 210, 255) if is_foc else (ec if is_open else CLR.BORDER2)
            if is_disabled: bc = (35, 40, 50)
            # Slot row (cached surface)
            _ep_size = (rw - 32, slot_h_eq)
            if self._equip_panel_s is None or self._equip_panel_s.get_size() != _ep_size:
                self._equip_panel_s = pygame.Surface(_ep_size, pygame.SRCALPHA)
            self._equip_panel_s.fill((0, 0, 0, 0))
            pygame.draw.rect(self._equip_panel_s, bg + (220 if not is_disabled else 140,), (0, 0, _ep_size[0], _ep_size[1]), 0, 2)
            screen.blit(self._equip_panel_s, (rx + 16, ey))
            bw_s = 2 if is_foc else 1
            pygame.draw.rect(screen, bc, (rx + 16, ey, rw - 32, slot_h_eq), bw_s, 2)
            # Left color bar
            pygame.draw.rect(screen, ec, (rx + 16, ey, 3, slot_h_eq), 0, 0)
            # Label (top left)
            screen.blit(TF.BODY_MICRO.render(eslot["label"], True, ec if not is_disabled else CLR.DIM), (rx + 24, ey + 4))
            # Value (bottom left)
            _eq_vfont = TF.BODY_XS if TF.BODY_XS.size(eslot["value"])[0] <= rw - 110 else TF.BODY_MICRO
            val_col = CLR.TEXT if is_foc else (CLR.DIM if is_disabled else CLR.TEXT)
            screen.blit(_eq_vfont.render(eslot["value"], True, val_col), (rx + 24, ey + 18))
            # Arrow indicator (right) — hide for disabled slots
            if not is_disabled:
                arrow = "v" if is_open else ">" if is_foc else " "
                arrow_col = (0, 210, 255) if (is_foc or is_open) else CLR.DIM
                screen.blit(TF.BODY_SM.render(arrow, True, arrow_col), (rx + rw - 28, ey + (slot_h_eq - TF.BODY_SM.get_height()) // 2))
            equip_rects.append((rx + 16, ey, rw - 32, slot_h_eq))
            if not is_disabled:
                self._equip_rects[si] = pygame.Rect(rx + 16, ey, rw - 32, slot_h_eq)

        ry += len(equip_slots) * (slot_h_eq + 2) + 4

        # --- Dropdown overlay (taller, with scroll bar + weapon props) ---
        if self.submenu_open >= 0 and self.submenu_open < len(equip_slots):
            eslot = equip_slots[self.submenu_open]
            items = self._get_dropdown_items(eslot)
            if items:
                # Use more vertical space for the dropdown
                _, dd_base_y, _, _ = equip_rects[self.submenu_open]
                dd_anchor_y = dd_base_y + slot_h_eq + 2
                avail_dd_h = top_y + area_h - 78 - dd_anchor_y  # reserve tooltip space
                dd_row_h = 28
                max_vis_dd = max(3, min(len(items), min(8, avail_dd_h // dd_row_h)))
                n_items = len(items)
                has_scroll = n_items > max_vis_dd
                # Scroll management
                if self.sub_cursor >= self.sub_scroll + max_vis_dd:
                    self.sub_scroll = self.sub_cursor - max_vis_dd + 1
                elif self.sub_cursor < self.sub_scroll:
                    self.sub_scroll = self.sub_cursor
                self.sub_scroll = max(0, min(self.sub_scroll, max(0, n_items - max_vis_dd)))
                vis_items = items[self.sub_scroll:self.sub_scroll + max_vis_dd]
                dd_h = len(vis_items) * dd_row_h + 8
                dd_y = dd_anchor_y
                if dd_y + dd_h > top_y + area_h - 74:
                    dd_y = top_y + area_h - 74 - dd_h
                dd_w = rw - 36
                # Panel background (fully opaque to cover elements behind)
                pygame.draw.rect(screen, (6, 8, 16), (rx + 16, dd_y - 2, dd_w + 4, dd_h + 4), 0, 6)
                pygame.draw.rect(screen, (10, 14, 28), (rx + 18, dd_y, dd_w, dd_h), 0, 5)
                pygame.draw.rect(screen, eslot["color"], (rx + 18, dd_y, dd_w, dd_h), 1, 5)
                # Items (single-line: [bar] name ... [TYPE] [tier dots] [Lv])
                self._dd_rects = {}
                for vi, item in enumerate(vis_items):
                    aidx = self.sub_scroll + vi
                    iy = dd_y + 4 + vi * dd_row_h
                    item_w = dd_w - 14 if has_scroll else dd_w - 6
                    rh = dd_row_h - 2
                    self._dd_rects[aidx] = pygame.Rect(rx + 21, iy, item_w, rh)
                    is_cur = (aidx == self.sub_cursor)
                    is_eq = item["equipped"]
                    # Row background
                    if is_cur:
                        _dd_sz = (item_w, rh)
                        if self._dd_hl_s is None or self._dd_hl_s.get_size() != _dd_sz:
                            self._dd_hl_s = pygame.Surface(_dd_sz, pygame.SRCALPHA)
                        self._dd_hl_s.fill((eslot["color"][0] // 4, eslot["color"][1] // 4, eslot["color"][2] // 4, 180))
                        screen.blit(self._dd_hl_s, (rx + 21, iy))
                        pygame.draw.rect(screen, (0, 210, 255), (rx + 21, iy, item_w, rh), 1, 3)
                    elif is_eq:
                        _dd_sz = (item_w, rh)
                        if self._dd_eq_s is None or self._dd_eq_s.get_size() != _dd_sz:
                            self._dd_eq_s = pygame.Surface(_dd_sz, pygame.SRCALPHA)
                        self._dd_eq_s.fill((40, 180, 100, 25))
                        screen.blit(self._dd_eq_s, (rx + 21, iy))
                    # Equipped left bar
                    if is_eq:
                        pygame.draw.rect(screen, CLR.GREEN, (rx + 21, iy, 3, rh), 0, 1)
                    # Name with type color dot (left, vertically centered)
                    nc = CLR.TEXT if is_cur else (CLR.GREEN if is_eq else CLR.DIM)
                    name_x = rx + 28
                    ny_txt = iy + (rh - TF.BODY_XS.get_height()) // 2
                    if eslot["type"] == "weapon" and item["id"] in WEAPONS:
                        w_data = WEAPONS[item["id"]]
                        type_col = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}.get(w_data["type"], CLR.DIM)
                        pygame.draw.circle(screen, type_col, (name_x + 3, iy + rh // 2), 3)
                        name_x += 12
                    name_max_w = item_w - 60
                    _eq_font = TF.BODY_XS if TF.BODY_XS.size(item["name"])[0] <= name_max_w else TF.BODY_MICRO
                    screen.blit(_eq_font.render(item["name"], True, nc), (name_x, ny_txt))
                    # Right-aligned: [tier dots] [Lv.X] or ACTIVE
                    right_x = rx + 21 + item_w - 4
                    vy = iy + (rh - TF.BODY_MICRO.get_height()) // 2
                    if eslot["type"] == "weapon" and item["id"] in WEAPONS:
                        tier = w_data.get("tier", 1)
                        if is_cur:
                            w_lvl = sd.get("weapon_levels", {}).get(str(item["id"]), 0)
                            lvl_s = TF.BODY_MICRO.render(f"Lv{w_lvl}", True, CLR.GOLD if w_lvl >= 5 else CLR.DIM)
                            right_x -= lvl_s.get_width()
                            screen.blit(lvl_s, (right_x, vy))
                            right_x -= 5
                        for _td in range(tier):
                            right_x -= 7
                            pygame.draw.circle(screen, CLR.GOLD, (right_x + 3, iy + rh // 2), 2)
                    elif is_eq:
                        eq_txt = TF.BODY_MICRO.render("ACTIVE", True, CLR.GREEN)
                        right_x -= eq_txt.get_width()
                        screen.blit(eq_txt, (right_x, vy))
                # Scroll bar
                if has_scroll:
                    sb_x = rx + 18 + dd_w - 8
                    sb_y = dd_y + 4
                    sb_h = dd_h - 8
                    pygame.draw.rect(screen, (25, 30, 45), (sb_x, sb_y, 4, sb_h), 0, 2)
                    thumb_h = max(10, int(sb_h * max_vis_dd / n_items))
                    thumb_y = sb_y + int((sb_h - thumb_h) * self.sub_scroll / max(1, n_items - max_vis_dd))
                    pygame.draw.rect(screen, eslot["color"], (sb_x, thumb_y, 4, thumb_h), 0, 2)
                    self._dd_sb = (sb_x - 4, sb_y, sb_h, n_items, max_vis_dd)
                else:
                    self._dd_sb = None

                # --- Item tooltip (dynamic height, full text) ---
                if self.sub_cursor < len(items):
                    hovered_item = items[self.sub_cursor]
                    tip_y = dd_y + dd_h + 4
                    accent = eslot["color"]
                    max_cw = dd_w - 20
                    line_h = TF.BODY_XS.get_height() + 2
                    # Pre-compute wrapped content lines to determine height
                    tip_lines = []  # list of (text, color, font)
                    if eslot["type"] == "weapon" and hovered_item["id"] in WEAPONS:
                        w_data = WEAPONS[hovered_item["id"]]
                        w_lvl = sd.get("weapon_levels", {}).get(str(hovered_item["id"]), 0)
                        type_col = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}.get(w_data["type"], CLR.DIM)
                        dps_data = self.WEAPON_DPS.get(hovered_item["id"])
                        if dps_data:
                            raw_dps = dps_data[0] * 60 / max(1, dps_data[1])
                            mult = (1 + w_lvl * 0.15) * (1.5 if hovered_item["id"] in sd.get("evolved_weapons", []) else 1)
                            stats_txt = f"Lv.{w_lvl}/5  |  DPS {raw_dps * mult:.1f}  |  Tier {'*' * w_data.get('tier', 1)}"
                        else:
                            stats_txt = f"Lv.{w_lvl}/5  |  Tier {'*' * w_data.get('tier', 1)}"
                        tip_lines.append(("stats", stats_txt, CLR.GOLD if w_lvl >= 5 else CLR.TEXT))
                        for dl in ui.wrap_text(TF.BODY_XS, w_data.get("desc", ""), max_cw):
                            tip_lines.append(("line", dl, CLR.DIM))
                        when = w_data.get("when", "")
                        if when:
                            for wl in ui.wrap_text(TF.BODY_XS, when, max_cw):
                                tip_lines.append(("line", wl, CLR.DIM))
                    else:
                        if eslot["type"] == "mods":
                            tag = SYNERGY_TAGS.get(hovered_item["id"], "")
                        else:
                            tag = ""
                        desc = hovered_item.get("desc", "")
                        if desc:
                            for dl in ui.wrap_text(TF.BODY_XS, desc, max_cw):
                                tip_lines.append(("line", dl, CLR.DIM))
                        elif hovered_item["equipped"]:
                            tip_lines.append(("line", "Currently equipped", CLR.GREEN))
                    # Dynamic height: header(24) + lines + padding (no animation)
                    tip_h = 28 + len(tip_lines) * line_h + 6
                    if tip_y + tip_h <= top_y + area_h - 4:
                        pygame.draw.rect(screen, (6, 8, 16), (rx + 16, tip_y - 2, dd_w + 4, tip_h + 4), 0, 5)
                        pygame.draw.rect(screen, (12, 16, 28), (rx + 18, tip_y, dd_w, tip_h), 0, 4)
                        pygame.draw.rect(screen, accent, (rx + 18, tip_y, dd_w, tip_h), 1, 4)
                        pygame.draw.rect(screen, accent, (rx + 18, tip_y, 3, tip_h), 0, 1)
                        # Header: name + badge
                        if eslot["type"] == "weapon" and hovered_item["id"] in WEAPONS:
                            screen.blit(TF.BODY_SM.render(w_data["name"], True, CLR.TEXT), (rx + 26, tip_y + 6))
                            _bw = TF.BODY_MICRO.size(w_data["type"])[0] + 16
                            badge_x = rx + 18 + dd_w - _bw - 6
                            t_draw_badge(screen, w_data["type"], TF.BODY_MICRO, type_col, type_col, badge_x, tip_y + 6)
                        else:
                            screen.blit(TF.BODY_SM.render(hovered_item["name"], True, CLR.TEXT), (rx + 26, tip_y + 6))
                            if tag:
                                tag_col = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR, "PASSIVE": (180, 180, 180), "ALL": CLR.GOLD}.get(tag, CLR.DIM)
                                t_draw_badge(screen, tag, TF.BODY_MICRO, tag_col, tag_col, rx + 26 + TF.BODY_SM.size(hovered_item["name"])[0] + 8, tip_y + 8)
                        # Content lines
                        cy = tip_y + 28
                        for _, ltxt, lcol in tip_lines:
                            screen.blit(TF.BODY_XS.render(ltxt, True, lcol), (rx + 26, cy))
                            cy += line_h

        # --- Super Hull research chain (above action button) ---
        _is_super_hull = sel_name in SUPER_HULL_CHASSIS
        _sh_forged = sel_name in sd.get("super_hull_forged", [])
        if _is_super_hull and sel_name in unlocked:
            _sh_data = SUPER_HULLS.get(sel_name, {})
            _sh_research = SUPER_HULL_RESEARCH.get(sel_name, {})
            _sh_chain = _sh_research.get("chain", [])
            _researched = sd.get("researched_items", [])
            _sh_y = ry + 8
            # Title
            _sh_title = _sh_data.get("title", "SUPER HULL")
            _sh_title_col = _sh_data.get("color", CLR_SUPER_HULL)
            _sh_ts = TF.BODY_SM.render(_sh_title, True, _sh_title_col)
            screen.blit(_sh_ts, (rx + 16, _sh_y))
            _sh_y += _sh_ts.get_height() + 4
            # Superpower name
            _sp_name = _sh_data.get("superpower", "")
            if _sp_name:
                _sp_s = TF.BODY_MICRO.render(f"[Q] {_sp_name}", True, CLR_SUPERPOWER_READY if _sh_forged else CLR.DIM)
                screen.blit(_sp_s, (rx + 16, _sh_y))
                _sh_y += _sp_s.get_height() + 2
            # Superpower description
            _sp_desc = _sh_data.get("sp_desc", "")
            if _sp_desc:
                _desc_lines = ui.wrap_text(TF.BODY_MICRO, _sp_desc, rw - 40)
                for _dl in _desc_lines[:3]:
                    screen.blit(TF.BODY_MICRO.render(_dl, True, CLR.DIM), (rx + 16, _sh_y))
                    _sh_y += TF.BODY_MICRO.get_height() + 1
            _sh_y += 6
            # Research chain progress
            t_draw_section(screen, "RESEARCH CHAIN", TF.BODY_MICRO, rx + 16, _sh_y, rw - 32)
            _sh_y += 18
            for _ci, _citem in enumerate(_sh_chain):
                _done = _citem in _researched
                _icon = "[X]" if _done else "[ ]"
                _c_col = CLR.GREEN if _done else CLR.DIM
                # Look up which Lab tab this item is in for guidance
                _c_data = RESEARCH_LAB.get(_citem, {})
                _c_tag = _c_data.get("tag", "")
                _c_tier = _c_data.get("tier", 0)
                _c_label = f"{_icon} {_ci + 1}. {_citem}"
                _c_s = TF.BODY_MICRO.render(_c_label, True, _c_col)
                screen.blit(_c_s, (rx + 20, _sh_y))
                # Show tab hint on same line (right-aligned) if not done
                if not _done and _c_tag:
                    _hint_txt = f"Lab: {_c_tag} T{_c_tier}"
                    _hint_s = TF.BODY_MICRO.render(_hint_txt, True, CLR.mix(CLR.CYAN, 0.6))
                    _hint_x = rx + rw - 16 - _hint_s.get_width()
                    # Only show if it fits without overlapping the item name
                    if _hint_x > rx + 24 + _c_s.get_width() + 6:
                        screen.blit(_hint_s, (_hint_x, _sh_y))
                _sh_y += _c_s.get_height() + 2
            # Mastery requirement
            _mastery = _sh_research.get("mastery", "")
            if _mastery:
                _m_done = _mastery in _researched
                _m_icon = "[X]" if _m_done else "[ ]"
                _m_col = CLR.GREEN if _m_done else CLR.DIM
                _m_s = TF.BODY_MICRO.render(f"{_m_icon} {_mastery}", True, _m_col)
                screen.blit(_m_s, (rx + 20, _sh_y))
                # Show mastery tab hint
                if not _m_done:
                    _m_data = RESEARCH_LAB.get(_mastery, {})
                    _m_tag = _m_data.get("tag", "")
                    if _m_tag:
                        _mh_txt = f"Lab: {_m_tag} T5"
                        _mh_s = TF.BODY_MICRO.render(_mh_txt, True, CLR.mix(CLR.CYAN, 0.6))
                        _mh_x = rx + rw - 16 - _mh_s.get_width()
                        if _mh_x > rx + 24 + _m_s.get_width() + 6:
                            screen.blit(_mh_s, (_mh_x, _sh_y))
                _sh_y += _m_s.get_height() + 2
            # Achievement requirement
            _ach = _sh_data.get("achievement", "")
            if _ach:
                _ach_key = _sh_data.get("achievement_key", "")
                _ach_val = _sh_data.get("achievement_val", 0)
                _ach_cur = sd.get(_ach_key, sd.get("run_history", {}).get(_ach_key, 0))
                _ach_done = _ach_cur >= _ach_val
                _ach_icon = "[X]" if _ach_done else "[ ]"
                _ach_col = CLR.GREEN if _ach_done else CLR.DIM
                _ach_s = TF.BODY_MICRO.render(f"{_ach_icon} {_ach} ({_ach_cur}/{_ach_val})", True, _ach_col)
                screen.blit(_ach_s, (rx + 20, _sh_y))
                _sh_y += _ach_s.get_height() + 2
            # Forge cost
            if not _sh_forged:
                _sh_y += 4
                t_draw_section(screen, "FORGE COST", TF.BODY_MICRO, rx + 16, _sh_y, rw - 32)
                _sh_y += 18
                _forge_cost = _sh_data.get("forge_cost", {})
                _inv = sd.get("celestial_inventory", {})
                for _mat, _amt in _forge_cost.items():
                    _have = _inv.get(_mat, 0)
                    _ok = _have >= _amt
                    _fc_col = CLR.GREEN if _ok else CLR.RED
                    _fc_s = TF.BODY_MICRO.render(f"{_mat}: {_have}/{_amt}", True, _fc_col)
                    screen.blit(_fc_s, (rx + 20, _sh_y))
                    _sh_y += _fc_s.get_height() + 2
            ry = _sh_y + 4

        # --- Upgrade / buy panel ---
        sel_owned = sel_name in unlocked
        boss_req = BOSS_LOCKED_CHASSIS.get(sel_name)
        is_locked = boss_req and boss_req not in bosses
        btn_y = top_y + area_h - 52
        self._action_btn_rect = pygame.Rect(rx + 16, btn_y, rw - 32, TF.BODY_MD.get_height() + 18)

        if is_locked:
            boss_label = boss_req if boss_req else "???"
            # Draw action button manually (rect + centered text)
            _ab_r = pygame.Rect(rx + 16, btn_y, rw - 32, TF.BODY_MD.get_height() + 18)
            pygame.draw.rect(screen, CLR.mix(CLR.RED, 0.08), _ab_r, border_radius=4)
            pygame.draw.rect(screen, CLR.RED, _ab_r, 1, border_radius=4)
            _ab_s = TF.BODY_MD.render(f"DEFEAT {boss_label} TO UNLOCK", True, CLR.DIM)
            screen.blit(_ab_s, _ab_s.get_rect(center=_ab_r.center))
        elif _is_super_hull and sel_owned and not _sh_forged:
            # Super hull forge button
            _sh_chain_done = all(c in sd.get("researched_items", []) for c in _sh_chain)
            _sh_mastery_done = _mastery in sd.get("researched_items", []) if _mastery else True
            _sh_ach_done = sd.get(_sh_data.get("achievement_key", ""), sd.get("run_history", {}).get(_sh_data.get("achievement_key", ""), 0)) >= _sh_data.get("achievement_val", 0)
            _sh_mats_ok = all(sd.get("celestial_inventory", {}).get(m, 0) >= a for m, a in _sh_data.get("forge_cost", {}).items())
            _can_forge = _sh_chain_done and _sh_mastery_done and _sh_ach_done and _sh_mats_ok
            _ab_r = pygame.Rect(rx + 16, btn_y, rw - 32, TF.BODY_MD.get_height() + 18)
            if _can_forge:
                _ab_col = CLR_SUPER_HULL
                btn_text = f"[F] FORGE {_sh_data.get('title', 'SUPER HULL')}"
            else:
                _ab_col = CLR_SUPER_LOCKED
                btn_text = "REQUIREMENTS NOT MET"
            pygame.draw.rect(screen, CLR.mix(_ab_col, 0.08), _ab_r, border_radius=4)
            pygame.draw.rect(screen, _ab_col, _ab_r, 1, border_radius=4)
            _ab_tc = CLR.TEXT if _can_forge else CLR.DIM
            _ab_s = TF.BODY_MD.render(btn_text, True, _ab_tc)
            screen.blit(_ab_s, _ab_s.get_rect(center=_ab_r.center))
        elif not sel_owned:
            cost = sel_data["cost"]
            can_buy = sd["credits"] >= cost
            btn_text = f"[ENTER] BUY  {cost} Credits" if can_buy else f"NEED {cost - sd['credits']} MORE Credits"
            _ab_col = CLR.GREEN if can_buy else CLR.RED
            _ab_r = pygame.Rect(rx + 16, btn_y, rw - 32, TF.BODY_MD.get_height() + 18)
            pygame.draw.rect(screen, CLR.mix(_ab_col, 0.08), _ab_r, border_radius=4)
            pygame.draw.rect(screen, _ab_col, _ab_r, 1, border_radius=4)
            _ab_tc = CLR.TEXT if can_buy else CLR.DIM
            _ab_s = TF.BODY_MD.render(btn_text, True, _ab_tc)
            screen.blit(_ab_s, _ab_s.get_rect(center=_ab_r.center))
        elif sel_lvl >= CHASSIS_MAX_LEVEL:
            _ab_r = pygame.Rect(rx + 16, btn_y, rw - 32, TF.BODY_MD.get_height() + 18)
            pygame.draw.rect(screen, CLR.mix(CLR.GOLD, 0.08), _ab_r, border_radius=4)
            pygame.draw.rect(screen, CLR.GOLD, _ab_r, 1, border_radius=4)
            _ab_s = TF.BODY_MD.render("MAX LEVEL", True, CLR.GOLD)
            screen.blit(_ab_s, _ab_s.get_rect(center=_ab_r.center))
        else:
            next_lvl = sel_lvl + 1
            cost = CHASSIS_UPGRADE_COSTS[next_lvl]
            mat_name = CHASSIS_MATERIAL.get(sel_name, "Neutronium")
            cost_items = [
                (cost["scraps"], "Scraps", sd["scraps"], SCRAP_COLOR),
                (cost["data_cores"], "Data Cores", sd["data_cores"], DATA_CORE_COLOR),
                (cost["mats"], mat_name, sd.get("celestial_inventory", {}).get(mat_name, 0), CELESTIAL_MATERIALS.get(mat_name, {}).get("color", (180, 180, 200))),
            ]
            if cost.get("lost_elements", 0) > 0:
                cost_items.append((cost["lost_elements"], "Lost Elements", sd.get("lost_elements", 0), (180, 255, 100)))
            can_up = all(c_have >= c_amt for c_amt, _, c_have, _ in cost_items if c_amt > 0)

            # --- Upgrade info panel (above button) ---
            info_y = btn_y - 10
            # Slot changes at next level
            cur_cfg = CHASSIS_SLOTS.get(sel_name, CHASSIS_SLOTS["Standard"]).get(sel_lvl, CHASSIS_SLOTS["Standard"][1])
            next_cfg = CHASSIS_SLOTS.get(sel_name, CHASSIS_SLOTS["Standard"]).get(next_lvl, cur_cfg)
            slot_changes = []
            slot_labels = {"weapons": "Weapons", "mods": "Mods", "devices": "Devices", "copilots": "Co-Pilots"}
            for skey in ("weapons", "mods", "devices", "copilots"):
                cur_v = cur_cfg.get(skey, 0); nxt_v = next_cfg.get(skey, 0)
                if nxt_v > cur_v:
                    slot_changes.append(f"+{nxt_v - cur_v} {slot_labels[skey]}")
            if slot_changes:
                change_txt = "  ".join(slot_changes)
                info_y -= 16
                unlocks_s = TF.BODY_XS.render("UNLOCKS:", True, CLR.GOLD)
                screen.blit(unlocks_s, (rx + 18, info_y))
                screen.blit(TF.BODY_XS.render(change_txt, True, (50, 255, 140)), (rx + 18 + unlocks_s.get_width() + 8, info_y))
                info_y -= 4

            # Cost breakdown (above button)
            cost_x = rx + 18
            info_y -= 16
            for c_amt, c_name, c_have, c_col in cost_items:
                if c_amt <= 0: continue
                ok = c_have >= c_amt
                col = CLR.GREEN if ok else CLR.RED
                txt = f"{c_name}: {c_have}/{c_amt}"
                ts = TF.BODY_MICRO.render(txt, True, col)
                screen.blit(ts, (cost_x, info_y))
                cost_x += ts.get_width() + 14
            info_y -= 4

            # Section label
            info_y -= 14
            t_draw_section(screen, f"UPGRADE TO Lv.{next_lvl}", TF.BODY_SM, rx + 16, info_y, rw - 32)

            # Action button
            if can_up:
                btn_text = f"[U] UPGRADE TO Lv.{next_lvl}"
            else:
                needs = [f"{c_amt - c_have} {c_name}" for c_amt, c_name, c_have, _ in cost_items if c_amt > 0 and c_have < c_amt]
                btn_text = "NEED: " + ", ".join(needs)
            _ab_col = CLR.GREEN if can_up else CLR.RED
            _ab_r = pygame.Rect(rx + 16, btn_y, rw - 32, TF.BODY_MD.get_height() + 18)
            pygame.draw.rect(screen, CLR.mix(_ab_col, 0.08), _ab_r, border_radius=4)
            pygame.draw.rect(screen, _ab_col, _ab_r, 1, border_radius=4)
            _ab_tc = CLR.TEXT if can_up else CLR.DIM
            _ab_s = TF.BODY_MD.render(btn_text, True, _ab_tc)
            screen.blit(_ab_s, _ab_s.get_rect(center=_ab_r.center))

        screen.set_clip(_prev_clip)
        # Footer
        if self.submenu_open >= 0:
            self._footer_rects = t_footer(screen, [("UP/DN", "Browse"), ("ENTER", "Equip"), ("ESC", "Close")])
        elif self.equip_focus >= 0:
            self._footer_rects = t_footer(screen, [("UP/DN", "Slot"), ("ENTER", "Open"), ("TAB", "Chassis list"), ("ESC", "Back")])
        else:
            self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Select"), ("U", "Upgrade"), ("TAB", "Equipment"), ("L/R", "Tab"), ("ESC", "Back")])

    # ------------------------------------------------------------------
    #  MODS TAB  (2-column: list | detail)
    # ------------------------------------------------------------------
    def _draw_mods(self, screen, ui, sd, top_y, cr):
        _lw = int(cr.w * 0.55); _rw = cr.w - _lw; _lx = cr.x; _rx = cr.x + _lw
        lx, lw, rx, rw = _lx, _lw, _rx, _rw
        area_h = cr.bottom - top_y - 8

        unlocked = sd.get("unlocked_synergies", [])
        active = sd.get("active_synergies", [])
        mod_slots = self._get_slot_config()["mods"]
        n = len(unlocked)

        # --- LEFT: synergy list ---
        t_draw_panel(screen, pygame.Rect(lx, top_y, lw, area_h), accent_color=CLR.ORANGE, accent_side='top')
        if n == 0:
            _es = TF.BODY_MD.render("No mods unlocked yet. Unlock mods in RESEARCH.", True, CLR.DIM)
            screen.blit(_es, (lx + lw // 2 - _es.get_width() // 2, top_y + area_h // 2 - _es.get_height() // 2))
        else:
            row_h = max(46, min(64, area_h // max(n, 1)))
            max_vis = area_h // row_h
            # Calculate scroll to keep mod_cursor visible
            scroll = 0
            if self.mod_cursor >= max_vis:
                scroll = self.mod_cursor - max_vis + 1
            scroll = max(0, min(scroll, n - max_vis))
            show = unlocked[scroll:scroll + max_vis]

            if n > max_vis:
                _track_x = lx + lw - 6
                _track_h = area_h - 8
                pygame.draw.rect(screen, CLR.BORDER2, (_track_x, top_y + 4, 4, _track_h), 0, 2)
                _thumb_h = max(12, _track_h * max_vis // n)
                _thumb_y = top_y + 4 + int((scroll / max(1, n - max_vis)) * (_track_h - _thumb_h))
                pygame.draw.rect(screen, CLR.DIM, (_track_x, _thumb_y, 4, _thumb_h), 0, 2)

            self._mod_rects = {}
            # Pick smallest font needed across all synergy names
            TAG_COLORS = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR,
                          "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR,
                          "ALL": CLR.CYAN, "PASSIVE": (180, 180, 200)}
            _syn_max = lw - (lx + 10 + 18 + row_h - 2 - lx) - 80
            _syn_list_font = TF.BODY_SM
            for _sn in show:
                if TF.BODY_SM.size(_sn)[0] > _syn_max:
                    _syn_list_font = TF.BODY_XS; break
            for vi, syn_name in enumerate(show):
                idx = scroll + vi
                is_sel = self.mod_cursor == idx
                is_equipped = syn_name in active
                y = top_y + 4 + vi * row_h
                tag = SYNERGY_TAGS.get(syn_name, "ALL")
                tc = TAG_COLORS.get(tag, CLR.TEXT)

                # Row
                row_rect = pygame.Rect(lx + 2, y, lw - 4, row_h - 2)
                self._mod_rects[idx] = row_rect
                bg = CLR.mix(tc, 0.06) if is_sel else CLR.PANEL2
                pygame.draw.rect(screen, bg, row_rect, 0, 4)
                bc = tc if is_sel else (CLR.GREEN if is_equipped else CLR.BORDER2)
                pygame.draw.rect(screen, bc, (lx + 2, y, lw - 4, row_h - 2), 1 if not is_sel else 2, 4)
                # Left type color bar
                pygame.draw.rect(screen, tc, (lx + 2, y, 4, row_h - 2), 0, 1)

                tx = lx + 10
                # Number badge
                if idx < 10:
                    num_str = str((idx + 1) % 10)
                    ns = TF.BODY_MICRO.render(num_str, True, CLR.DIM)
                    pygame.draw.rect(screen, (30, 35, 50), (tx, y + 4, 14, row_h - 10), 0, 2)
                    screen.blit(ns, (tx + (14 - ns.get_width()) // 2, y + (row_h - ns.get_height()) // 2))
                    tx += 18

                # Synergy icon
                ui.draw_synergy_icon(tx, y + 2, row_h - 6, tag, tc)
                tx += row_h - 2

                # Name
                name_col = CLR.TEXT if is_sel else (CLR.TEXT if is_equipped else CLR.DIM)
                screen.blit(_syn_list_font.render(syn_name, True, name_col), (tx, y + 4))

                # Tag badge
                t_draw_badge(screen, tag, TF.BODY_MICRO, tc, tc, tx, y + 4 + TF.BODY_SM.get_height() + 1)

                # Equipped badge (right)
                if is_equipped:
                    _eq_bw = TF.BODY_MICRO.size("EQUIPPED")[0] + 16
                    t_draw_badge(screen, "EQUIPPED", TF.BODY_MICRO, CLR.GREEN, CLR.GREEN, lx + lw - _eq_bw - 8, y + (row_h - 16) // 2)

        # --- RIGHT: detail panel ---
        t_draw_panel(screen, pygame.Rect(rx, top_y, rw, area_h), accent_color=CLR.ORANGE, accent_side='top')
        _prev_clip_mod = screen.get_clip()
        screen.set_clip(pygame.Rect(rx, top_y, rw, area_h))
        if n > 0:
            sel_name = unlocked[self.mod_cursor]
            tag = SYNERGY_TAGS.get(sel_name, "ALL")
            TAG_COLORS = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR,
                          "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR,
                          "ALL": CLR.CYAN, "PASSIVE": (180, 180, 200)}
            tc = TAG_COLORS.get(tag, CLR.TEXT)
            is_equipped = sel_name in active

            # Detail header: name + status badge
            _hdr_s = TF.TITLE_SM.render(sel_name, True, tc)
            screen.blit(_hdr_s, (rx + 16, top_y + 8))
            _st_txt = "EQUIPPED" if is_equipped else "AVAILABLE"
            _st_col = CLR.GREEN if is_equipped else CLR.DIM
            t_draw_badge(screen, _st_txt, TF.BODY_MICRO, _st_col, _st_col, rx + 16 + _hdr_s.get_width() + 10, top_y + 10)
            ry = top_y + 8 + _hdr_s.get_height() + 6

            # Type badge
            t_draw_badge(screen, f"TYPE: {tag}", TF.BODY_XS, tc, tc, rx + 16, ry)
            ry += 26

            # Description
            bp_desc = BLUEPRINTS.get(sel_name, {}).get("desc", "")
            if bp_desc:
                desc_lines = ui.wrap_text(TF.BODY_SM, bp_desc, rw - 40)
                for dtxt in desc_lines[:5]:
                    screen.blit(TF.BODY_SM.render(dtxt, True, CLR.TEXT), (rx + 16, ry))
                    ry += TF.BODY_SM.get_height() + 2
            ry += 8

            # Affects info
            if tag in ("KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"):
                ry = t_draw_section(screen, "AFFECTS", TF.BODY_SM, rx + 16, ry, rw - 32)
                screen.blit(TF.BODY_SM.render(f"Applies to all {tag} weapons", True, tc), (rx + 16, ry))
                ry += 22
            elif tag == "ALL":
                ry = t_draw_section(screen, "AFFECTS", TF.BODY_SM, rx + 16, ry, rw - 32)
                screen.blit(TF.BODY_SM.render("Applies to ALL weapon types", True, CLR.CYAN), (rx + 16, ry))
                ry += 22
            elif tag == "PASSIVE":
                ry = t_draw_section(screen, "TYPE", TF.BODY_SM, rx + 16, ry, rw - 32)
                screen.blit(TF.BODY_SM.render("Passive effect (always active)", True, CLR.DIM), (rx + 16, ry))
                ry += 22

            ry += 8

            # Action button
            _btn_r = pygame.Rect(rx + 16, ry, rw - 32, 36)
            if is_equipped:
                _btn_col = CLR.ORANGE
                _btn_label = "UNEQUIP"
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render(f"[ENTER] {_btn_label}", True, _btn_col)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            elif len(active) < mod_slots:
                _btn_col = CLR.GREEN
                _btn_label = "EQUIP"
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render(f"[ENTER] {_btn_label}", True, _btn_col)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            else:
                _btn_col = CLR.RED
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render(f"SLOTS FULL ({len(active)}/{mod_slots})", True, CLR.DIM)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            ry += 48

            # Active synergies display
            ry = t_draw_section(screen, f"ACTIVE MODS ({len(active)}/{mod_slots})", TF.BODY_SM, rx + 16, ry, rw - 32)
            if active:
                for ai, a_name in enumerate(active):
                    a_tag = SYNERGY_TAGS.get(a_name, "ALL")
                    a_tc = TAG_COLORS.get(a_tag, CLR.TEXT)
                    # Small slot row
                    pygame.draw.rect(screen, CLR.PANEL2, (rx + 16, ry, rw - 32, 22), 0, 3)
                    pygame.draw.rect(screen, a_tc, (rx + 16, ry, 3, 22), 0, 1)
                    screen.blit(TF.BODY_XS.render(a_name, True, CLR.TEXT), (rx + 24, ry + 3))
                    ry += 26
            else:
                screen.blit(TF.BODY_XS.render("No mods equipped", True, CLR.DIM), (rx + 16, ry))
                ry += 18
        else:
            # Empty state
            screen.blit(TF.BODY_MD.render("No mods available", True, CLR.DIM),
                        (rx + 16, top_y + area_h // 2 - 10))
        screen.set_clip(_prev_clip_mod)

        # Footer
        self._footer_rects = t_footer(screen, [("UP/DOWN", "Navigate"), ("ENTER", "Equip/Unequip"), ("1-0", "Quick Toggle"), ("LEFT/RIGHT", "Tab"), ("ESC", "Back")])

    # ------------------------------------------------------------------
    #  DEVICES TAB  (2-column: list | detail)
    # ------------------------------------------------------------------
    def _draw_devices(self, screen, ui, sd, top_y, cr):
        _lw = int(cr.w * 0.55); _rw = cr.w - _lw; _lx = cr.x; _rx = cr.x + _lw
        lx, lw, rx, rw = _lx, _lw, _rx, _rw
        area_h = cr.bottom - top_y - 8

        crafted_devices = [d for d in sd.get("crafted_items", []) if d in DEVICE_ITEMS]
        equipped = sd.get("equipped_devices", [])
        dev_slots = self._get_slot_config()["devices"]
        n = len(crafted_devices)

        # --- LEFT: device list ---
        t_draw_panel(screen, pygame.Rect(lx, top_y, lw, area_h), accent_color=CLR.GREEN, accent_side='top')
        if n == 0:
            _es = TF.BODY_MD.render("No devices crafted. Craft devices in RESEARCH.", True, CLR.DIM)
            screen.blit(_es, (lx + lw // 2 - _es.get_width() // 2, top_y + area_h // 2 - _es.get_height() // 2))
        else:
            row_h = max(46, min(64, area_h // max(n, 1)))
            max_vis = area_h // row_h
            scroll = 0
            if self.dev_cursor >= max_vis:
                scroll = self.dev_cursor - max_vis + 1
            scroll = max(0, min(scroll, n - max_vis))
            show = crafted_devices[scroll:scroll + max_vis]

            if n > max_vis:
                _track_x = lx + lw - 6
                _track_h = area_h - 8
                pygame.draw.rect(screen, CLR.BORDER2, (_track_x, top_y + 4, 4, _track_h), 0, 2)
                _thumb_h = max(12, _track_h * max_vis // n)
                _thumb_y = top_y + 4 + int((scroll / max(1, n - max_vis)) * (_track_h - _thumb_h))
                pygame.draw.rect(screen, CLR.DIM, (_track_x, _thumb_y, 4, _thumb_h), 0, 2)

            self._dev_rects = {}
            # Pick smallest font needed across all device names
            _dev_max = lw - (lx + 10 + row_h - 2 - lx) - 80
            _dev_list_font = TF.BODY_SM
            for _dn in show:
                if TF.BODY_SM.size(_dn)[0] > _dev_max:
                    _dev_list_font = TF.BODY_XS; break
            for vi, dev_name in enumerate(show):
                idx = scroll + vi
                is_sel = self.dev_cursor == idx
                is_equipped = dev_name in equipped
                y = top_y + 4 + vi * row_h

                # Row
                row_rect = pygame.Rect(lx + 2, y, lw - 4, row_h - 2)
                self._dev_rects[idx] = row_rect
                bg = CLR.mix(CLR.GREEN, 0.06) if is_sel else CLR.PANEL2
                pygame.draw.rect(screen, bg, row_rect, 0, 4)
                bc = CLR.GREEN if is_sel else (CLR.GREEN if is_equipped else CLR.BORDER2)
                pygame.draw.rect(screen, bc, (lx + 2, y, lw - 4, row_h - 2), 1 if not is_sel else 2, 4)
                pygame.draw.rect(screen, CLR.GREEN, (lx + 2, y, 4, row_h - 2), 0, 1)

                tx = lx + 10
                # Device icon placeholder
                ui.draw_synergy_icon(tx, y + 2, row_h - 6, "SHIELD", CLR.GREEN)
                tx += row_h - 2

                # Name
                name_col = CLR.TEXT if is_sel else (CLR.TEXT if is_equipped else CLR.DIM)
                screen.blit(_dev_list_font.render(dev_name, True, name_col), (tx, y + (row_h - _dev_list_font.get_height()) // 2))

                # Equipped badge
                if is_equipped:
                    _eq_bw = TF.BODY_MICRO.size("EQUIPPED")[0] + 16
                    t_draw_badge(screen, "EQUIPPED", TF.BODY_MICRO, CLR.GREEN, CLR.GREEN, lx + lw - _eq_bw - 8, y + (row_h - 16) // 2)

        # --- RIGHT: detail panel ---
        t_draw_panel(screen, pygame.Rect(rx, top_y, rw, area_h), accent_color=CLR.GREEN, accent_side='top')
        _prev_clip_dev = screen.get_clip()
        screen.set_clip(pygame.Rect(rx, top_y, rw, area_h))
        if n > 0 and self.dev_cursor < n:
            sel_name = crafted_devices[self.dev_cursor]
            is_equipped = sel_name in equipped
            recipe = WORKSHOP_RECIPES.get(sel_name, {})
            desc = recipe.get("desc", "")

            # Detail header: name + status badge
            _hdr_s = TF.TITLE_SM.render(sel_name, True, CLR.GREEN)
            screen.blit(_hdr_s, (rx + 16, top_y + 8))
            _st_txt = "EQUIPPED" if is_equipped else "AVAILABLE"
            _st_col = CLR.GREEN if is_equipped else CLR.DIM
            t_draw_badge(screen, _st_txt, TF.BODY_MICRO, _st_col, _st_col, rx + 16 + _hdr_s.get_width() + 10, top_y + 10)
            ry = top_y + 8 + _hdr_s.get_height() + 6

            # Description
            desc_lines = ui.wrap_text(TF.BODY_SM, desc, rw - 40)
            for dtxt in desc_lines[:5]:
                screen.blit(TF.BODY_SM.render(dtxt, True, CLR.TEXT), (rx + 16, ry))
                ry += TF.BODY_SM.get_height() + 2
            ry += 8

            # Action button
            _btn_r = pygame.Rect(rx + 16, ry, rw - 32, 36)
            if dev_slots <= 0:
                _btn_col = CLR.RED
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render("NO DEVICE SLOTS - UPGRADE CHASSIS", True, CLR.DIM)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            elif is_equipped:
                _btn_col = CLR.ORANGE
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render("[ENTER] UNEQUIP", True, _btn_col)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            elif len(equipped) < dev_slots:
                _btn_col = CLR.GREEN
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render("[ENTER] EQUIP", True, _btn_col)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            else:
                _btn_col = CLR.RED
                pygame.draw.rect(screen, CLR.mix(_btn_col, 0.08), _btn_r, 0, 4)
                pygame.draw.rect(screen, _btn_col, _btn_r, 1, 4)
                _bt = TF.BODY_MD.render(f"DEVICE SLOTS FULL ({len(equipped)}/{dev_slots})", True, CLR.DIM)
                screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
            ry += 48

            # Equipped devices display
            ry = t_draw_section(screen, f"EQUIPPED DEVICES ({len(equipped)}/{dev_slots})", TF.BODY_SM, rx + 16, ry, rw - 32)
            if equipped:
                for ei, e_name in enumerate(equipped):
                    pygame.draw.rect(screen, CLR.PANEL2, (rx + 16, ry, rw - 32, 22), 0, 3)
                    pygame.draw.rect(screen, CLR.GREEN, (rx + 16, ry, 3, 22), 0, 1)
                    screen.blit(TF.BODY_XS.render(e_name, True, CLR.TEXT), (rx + 24, ry + 3))
                    ry += 26
            else:
                screen.blit(TF.BODY_XS.render("No devices equipped", True, CLR.DIM), (rx + 16, ry))
                ry += 18
        else:
            screen.blit(TF.BODY_MD.render("No devices available", True, CLR.DIM),
                        (rx + 16, top_y + area_h // 2 - 10))
        screen.set_clip(_prev_clip_dev)

        # Footer
        self._footer_rects = t_footer(screen, [("UP/DOWN", "Navigate"), ("ENTER", "Equip/Unequip"), ("LEFT/RIGHT", "Tab"), ("ESC", "Back")])


    # ------------------------------------------------------------------
    #  CO-PILOT TAB
    # ------------------------------------------------------------------
    def _draw_copilots(self, screen, ui, sd, top_y, cr):
        cfg = self._get_slot_config()
        max_seats = cfg.get("copilots", 1)
        active_seat = self.copilot_seat
        credits = sd["credits"]
        cp1 = sd.get("current_copilot", "None")
        cp2 = sd.get("current_copilot_2", "None")
        cursor = self.copilot_cursor
        save_key = "current_copilot" if active_seat == 0 else "current_copilot_2"
        other_key = "current_copilot_2" if active_seat == 0 else "current_copilot"
        # Copilot metadata
        ability_details = {
            "None": {"ability": "No Ability", "detail": "You fly solo. No passive or active bonuses.", "role": "NONE"},
            "Vex": {"ability": "Lightning Strike", "detail": "Auto-targets the highest HP enemy with chain lightning. Great for focusing elite/boss targets.", "role": "DPS"},
            "Mira": {"ability": "Healing Aura", "detail": "+100% scrap drops from all kills. Passive healing over time. Best for long runs.", "role": "SUPPORT"},
            "Jax": {"ability": "Deflector Shield", "detail": "Periodically deploys a frontal shield that deletes incoming projectiles.", "role": "DEFENSE"},
            "Kael": {"ability": "Boss Hunter", "detail": "Marks bosses for +50% damage. Reveals boss HP phase thresholds. Essential for boss rush.", "role": "HUNTER"},
            "Nova": {"ability": "Solar Flare", "detail": "Every 5 seconds, erupts in a plasma nova dealing 3 damage to all enemies within 150px.", "role": "DPS"},
            "Zara": {"ability": "Time Fracture", "detail": "When you take damage, all enemies within 200px are slowed by 60% for 3 seconds.", "role": "SUPPORT"},
            "Rex": {"ability": "Lucky Magnet", "detail": "Doubles your pickup collection radius. Every pickup has a 25% chance to give double value.", "role": "UTILITY"},
        }
        role_cols = {"DPS": CLR.RED, "SUPPORT": CLR.GREEN, "DEFENSE": CLR.CYAN, "HUNTER": EXPLOSIVE_COLOR, "UTILITY": (50, 220, 180), "NONE": CLR.DIM}
        c_list = ["None"] + [c for c in COPILOTS if c != "None"]
        area_h = cr.bottom - top_y - 8
        # Seat selector tabs if multi-seat chassis
        self._copilot_seat_rects = {}
        list_start_y = top_y + 4
        if max_seats >= 2:
            seat_tabs = [(f"SEAT {i+1}", CLR.PURPLE if active_seat == i else CLR.DIM) for i in range(max_seats)]
            sn = len(seat_tabs); sgap = 4; stw = (cr.w - sgap * (sn - 1)) // sn
            for si in range(sn):
                sx = cr.x + si * (stw + sgap)
                is_active = active_seat == si
                sc = CLR.PURPLE if is_active else (50, 55, 70)
                bg_c = (sc[0]//8, sc[1]//8, sc[2]//8) if is_active else (14, 16, 22)
                tab_s = pygame.Surface((stw, 24), pygame.SRCALPHA)
                tab_s.fill(bg_c + (200,))
                screen.blit(tab_s, (sx, list_start_y))
                pygame.draw.rect(screen, sc, (sx, list_start_y, stw, 24), 1, 3)
                label = f"SEAT {si+1}"
                tc = CLR.TEXT if is_active else CLR.DIM
                ts = TF.BODY_SM.render(label, True, tc)
                screen.blit(ts, (sx + stw // 2 - ts.get_width() // 2, list_start_y + 3))
                self._copilot_seat_rects[si] = pygame.Rect(sx, list_start_y, stw, 24)
            list_start_y += 30
        # Split layout
        _lw = int(cr.w * 0.48); _rw = cr.w - _lw; _lx = cr.x; _rx = cr.x + _lw
        lx, lw, rx, rw = _lx, _lw, _rx, _rw
        list_y = list_start_y
        # --- LEFT: Copilot list ---
        self._copilot_rects = {}
        n = len(c_list)
        avail_h = cr.bottom - list_y - 10
        row_h = max(48, min(80, avail_h // max(n, 1)))
        # Right-reserved area: badge(90) + sprite(48) — keep text clear of these
        _right_reserved = 100
        _text_start = 42
        _text_max_w = lw - _text_start - _right_reserved
        # Pick smallest font for ability text across all copilots
        _ca_ab_font = TF.BODY_XS
        for _cn in c_list:
            if _cn == "None": continue
            _ab = ability_details.get(_cn, {}).get("ability", "")
            if TF.BODY_XS.size(f"Ability: {_ab}")[0] > _text_max_w:
                _ca_ab_font = TF.BODY_MICRO; break
        for idx, name in enumerate(c_list):
            data = COPILOTS.get(name, COPILOTS["None"])
            unlocked = name in sd.get("unlocked_copilots", [])
            active = sd.get(save_key, "None") == name
            in_other = sd.get(other_key, "None") == name and name != "None"
            is_sel = cursor == idx
            y = list_y + idx * row_h
            self._copilot_rects[idx] = pygame.Rect(lx, y, lw, row_h - 4)
            base_col = data["color"]
            role = ability_details.get(name, {}).get("role", "?")
            rc = role_cols.get(role, (150,150,150))
            # Boss gate check
            _cp_gate = data.get("unlock_boss")
            _cp_locked = _cp_gate and _cp_gate not in sd.get("bosses_defeated", [])
            # Determine badge
            if _cp_locked:
                badge_txt = "LOCKED"; badge_col = CLR.RED
            elif active:
                badge_txt = "ACTIVE"; badge_col = data["color"]
            elif in_other:
                badge_txt = "SEAT " + ("2" if active_seat == 0 else "1"); badge_col = CLR.ORANGE
            elif unlocked:
                badge_txt = "OWNED"; badge_col = CLR.GREEN
            else:
                badge_txt = f"{data.get('cost', 0)}cr"
                badge_col = CLR.GOLD if credits >= data.get("cost", 0) else CLR.RED
            name_col = CLR.TEXT if is_sel else (CLR.TEXT if (unlocked and not _cp_locked) else CLR.DIM)
            # Row background + frame
            bg_c = CLR.mix(base_col, 0.06) if is_sel else CLR.PANEL2
            pygame.draw.rect(screen, bg_c, (lx, y, lw, row_h - 4), 0, 4)
            bc = base_col if (is_sel or active) else (CLR.GREEN if unlocked else CLR.BORDER2)
            pygame.draw.rect(screen, bc, (lx, y, lw, row_h - 4), 2 if (is_sel or active) else 1, 4)
            pygame.draw.rect(screen, data["color"], (lx, y, 4, row_h - 4), 0, 2)
            if active:
                pygame.draw.rect(screen, data["color"], (lx + lw - 4, y, 4, row_h - 4), 0, 2)
            # Number badge
            num_col = data["color"] if is_sel else CLR.BORDER2
            num_str = str(idx + 1) if idx < 9 else "0"
            pygame.draw.rect(screen, num_col, (lx + 10, y + 4, 24, row_h - 12), 0, 3)
            ns = TF.BODY_MD.render(num_str, True, (0,0,0) if is_sel else CLR.DIM)
            screen.blit(ns, (lx + 16, y + (row_h - 4) // 2 - ns.get_height() // 2))
            # Name + role badge on first line
            _name_txt = name if name != "None" else "SOLO MODE"
            _name_font = TF.BODY_SM if TF.BODY_SM.size(_name_txt)[0] <= _text_max_w - 80 else TF.BODY_XS
            screen.blit(_name_font.render(_name_txt, True, name_col), (lx + _text_start, y + 3))
            # Role badge next to name
            if name != "None":
                _name_end_x = lx + _text_start + _name_font.size(_name_txt)[0] + 8
                t_draw_badge(screen, role, TF.BODY_MICRO, rc, rc, _name_end_x, y + 4)
            # Description (wrapped — use BODY_MICRO for compact rows)
            dc_col = CLR.TEXT if is_sel else CLR.DIM
            _desc_font = TF.BODY_MICRO if row_h < 70 else TF.BODY_XS
            _desc_lh = _desc_font.get_height() + 1
            desc_lines = ui.wrap_text(_desc_font, data["desc"], _text_max_w)
            _max_desc_lines = 2 if row_h >= 60 else 1
            for di, dtxt in enumerate(desc_lines[:_max_desc_lines]):
                screen.blit(_desc_font.render(dtxt, True, dc_col), (lx + _text_start, y + 20 + di * _desc_lh))
            # Ability name / lock requirement at bottom of row
            _bottom_y = y + row_h - 18
            if name != "None":
                if _cp_locked:
                    _lock_txt = f"Defeat {_cp_gate} to unlock"
                    _lock_col = CLR.RED if is_sel else CLR.mix(CLR.RED, 0.6)
                    screen.blit(TF.BODY_MICRO.render(_lock_txt, True, _lock_col), (lx + _text_start, _bottom_y))
                else:
                    ab_name = ability_details.get(name, {}).get("ability", "")
                    ab_col = data["color"] if is_sel else (int(data["color"][0]*0.5), int(data["color"][1]*0.5), int(data["color"][2]*0.5))
                    _ca_txt = f"Ability: {ab_name}"
                    _ca_s = _ca_ab_font.render(_ca_txt, True, ab_col)
                    if _ca_s.get_width() > _text_max_w:
                        _ca_s = TF.BODY_MICRO.render(_ca_txt, True, ab_col)
                    screen.blit(_ca_s, (lx + _text_start, _bottom_y))
            # Status badge (right side, above sprite)
            _badge_w = TF.BODY_MICRO.size(badge_txt)[0] + 24
            t_draw_badge(screen, badge_txt, TF.BODY_MICRO, badge_col, badge_col, lx + lw - _badge_w - 6, y + 3)
            # Sprite preview
            if name != "None":
                sprite = get_sprite("copilot", name)
                if sprite:
                    sz = min(row_h - 12, 36)
                    preview = pygame.transform.scale(sprite, (sz, sz))
                    screen.blit(preview, (lx + lw - 48, y + (row_h - 4) // 2 - sz // 2))
        # --- RIGHT: Detail panel ---
        dp_h = cr.bottom - list_y - 8
        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(rx, list_y, rw, dp_h))
        t_draw_panel(screen, pygame.Rect(rx, list_y, rw, dp_h), accent_color=CLR.PURPLE, accent_side='top')
        sel_name = c_list[cursor] if cursor < len(c_list) else "None"
        sel_data = COPILOTS.get(sel_name, COPILOTS["None"])
        sel_unlocked = sel_name in sd.get("unlocked_copilots", [])
        sel_active = sd.get(save_key, "None") == sel_name
        sel_detail = ability_details.get(sel_name, {})
        _sel_gate = sel_data.get("unlock_boss")
        _sel_locked = _sel_gate and _sel_gate not in sd.get("bosses_defeated", [])
        # Header with status
        if _sel_locked:
            status_txt = "LOCKED"; status_col = CLR.RED
        elif sel_active:
            status_txt = "ASSIGNED"; status_col = sel_data["color"]
        elif sel_unlocked:
            status_txt = "AVAILABLE"; status_col = CLR.GREEN
        else:
            status_txt = "LOCKED"; status_col = CLR.RED
        _hdr_s = TF.TITLE_SM.render(sel_name if sel_name != "None" else "SOLO MODE", True, sel_data["color"])
        screen.blit(_hdr_s, (rx + 16, list_y + 8))
        t_draw_badge(screen, status_txt, TF.BODY_MICRO, status_col, status_col, rx + 16 + _hdr_s.get_width() + 10, list_y + 10)
        ry = list_y + 8 + _hdr_s.get_height() + 6
        # Role tag badge
        role = sel_detail.get("role", "?")
        rc = role_cols.get(role, (150,150,150))
        if sel_name != "None":
            t_draw_badge(screen, role, TF.BODY_XS, rc, rc, rx + 16, ry)
        ry += 24
        # Ability section
        ry = t_draw_section(screen, "ABILITY", TF.BODY_SM, rx + 10, ry, rw - 20)
        ab_txt = sel_detail.get("ability", "No Ability")
        screen.blit(TF.BODY_MD.render(ab_txt, True, sel_data["color"]), (rx + 16, ry))
        ry += 26
        # Word-wrap detail
        detail_txt = sel_detail.get("detail", "")
        lines = ui.wrap_text(TF.BODY_XS, detail_txt, rw - 36)
        for ltxt in lines:
            screen.blit(TF.BODY_XS.render(ltxt, True, CLR.TEXT), (rx + 16, ry))
            ry += 16
        ry += 10
        # Comparison vs current
        cur_cp = sd.get(save_key, "None")
        if sel_name != cur_cp and sel_name != "None" and cur_cp != "None":
            ry = t_draw_section(screen, "VS CURRENT", TF.BODY_SM, rx + 16, ry, rw - 32)
            cur_detail = ability_details.get(cur_cp, {})
            cur_data = COPILOTS.get(cur_cp, COPILOTS["None"])
            t_stat_row(screen, rx + 16, ry, rw - 32, f"CURRENT: {cur_cp}", cur_detail.get("ability", ""), value_color=cur_data["color"])
            ry += 20
            t_stat_row(screen, rx + 16, ry, rw - 32, f"SELECTED: {sel_name}", sel_detail.get("ability", ""), value_color=sel_data["color"])
            ry += 24
        elif sel_name != "None" and cur_cp == "None":
            screen.blit(TF.BODY_XS.render("Currently flying solo", True, CLR.DIM), (rx + 16, ry))
            ry += 18
        ry += 6
        # Action button
        _btn_r = pygame.Rect(rx + 10, ry, rw - 20, 36)
        if _sel_locked:
            btn_txt = f"Defeat {_sel_gate} to unlock"
            btn_col = CLR.RED
            pygame.draw.rect(screen, CLR.mix(btn_col, 0.04), _btn_r, 0, 4)
            pygame.draw.rect(screen, btn_col, _btn_r, 1, 4)
            _bt = TF.BODY_SM.render(btn_txt, True, CLR.DIM)
            screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
        elif sel_name == "None":
            btn_txt = "SOLO MODE (ACTIVE)" if sel_active else "[ENTER] GO SOLO"
            btn_col = CLR.BORDER2 if sel_active else CLR.GREEN
            pygame.draw.rect(screen, CLR.mix(btn_col, 0.08), _btn_r, 0, 4)
            pygame.draw.rect(screen, btn_col, _btn_r, 1, 4)
            _bt = TF.BODY_SM.render(btn_txt, True, btn_col if not sel_active else CLR.DIM)
            screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
        elif not sel_unlocked:
            cost = sel_data.get("cost", 0)
            can_buy = credits >= cost
            btn_text = f"[ENTER] RECRUIT  {cost}cr" if can_buy else f"NEED {cost - credits} MORE CREDITS"
            btn_col = CLR.GREEN if can_buy else CLR.RED
            pygame.draw.rect(screen, CLR.mix(btn_col, 0.08), _btn_r, 0, 4)
            pygame.draw.rect(screen, btn_col, _btn_r, 1, 4)
            _bt = TF.BODY_SM.render(btn_text, True, btn_col if can_buy else CLR.DIM)
            screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
        elif sel_active:
            btn_col = sel_data["color"]
            pygame.draw.rect(screen, CLR.mix(btn_col, 0.08), _btn_r, 0, 4)
            pygame.draw.rect(screen, btn_col, _btn_r, 1, 4)
            _bt = TF.BODY_SM.render("CURRENTLY ASSIGNED", True, btn_col)
            screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
        else:
            btn_col = CLR.GREEN
            pygame.draw.rect(screen, CLR.mix(btn_col, 0.08), _btn_r, 0, 4)
            pygame.draw.rect(screen, btn_col, _btn_r, 1, 4)
            _bt = TF.BODY_SM.render("[ENTER] ASSIGN", True, btn_col)
            screen.blit(_bt, (_btn_r.centerx - _bt.get_width() // 2, _btn_r.centery - _bt.get_height() // 2))
        # Crew cards at bottom
        ey = list_y + dp_h - 80
        t_draw_section(screen, "CREW", TF.BODY_SM, rx + 10, ey, rw - 20)
        card_w = (rw - 30) // max_seats - 4
        # Pick smallest font for crew card detail text across all seats
        _crew_font = TF.BODY_XS
        for _si in range(max_seats):
            _cp = cp1 if _si == 0 else cp2
            if _cp != "None":
                _cd = ability_details.get(_cp, {})
                _ct = f"{_cd.get('role', '')} — {_cd.get('ability', '')}"
                if TF.BODY_XS.size(_ct)[0] > card_w - 12:
                    _crew_font = TF.BODY_MICRO; break
        for si in range(max_seats):
            cp = cp1 if si == 0 else cp2
            cp_col = COPILOTS.get(cp, COPILOTS["None"])["color"]
            cp_detail = ability_details.get(cp, {})
            is_active_seat = active_seat == si
            cx = rx + 10 + si * (card_w + 8)
            cy = ey + 22
            pygame.draw.rect(screen, (20, 25, 35), (cx, cy, card_w, 50), 0, 4)
            bc = cp_col if is_active_seat else CLR.BORDER2
            pygame.draw.rect(screen, bc, (cx, cy, card_w, 50), 2 if is_active_seat else 1, 4)
            screen.blit(TF.BODY_XS.render(f"S{si+1}: {cp}", True, cp_col), (cx + 6, cy + 4))
            if cp != "None":
                crew_role = cp_detail.get("role", "")
                _cr_txt = f"{crew_role} — {cp_detail.get('ability', '')}"
                screen.blit(_crew_font.render(_cr_txt, True, CLR.DIM), (cx + 6, cy + 20))
            else:
                screen.blit(TF.BODY_XS.render("Solo", True, CLR.DIM), (cx + 6, cy + 20))
        screen.set_clip(_prev_clip)
        # Footer
        _foot_hints = [("UP/DOWN", "Navigate"), ("ENTER", "Select")]
        if max_seats >= 2:
            _foot_hints.append(("LEFT/RIGHT", "Switch Seat"))
        _foot_hints.extend([("LEFT/RIGHT", "Tab"), ("ESC", "Back")])
        self._footer_rects = t_footer(screen, _foot_hints)

# LoadoutState removed — weapon equip consolidated into GarageState LOADOUT section


class LibraryState(State):
    TAB_DEFS = [
        ("WEAPONS", KINETIC_COLOR),
        ("ENEMIES", CLR.RED),
        ("CHASSIS", PLAYER_COLOR),
        ("COPILOTS", CLR.CYAN),
        ("COMBAT", CLR.GOLD),
    ]

    def enter(self, **kwargs):
        self.tab = 0
        self.scroll = 0
        self._lib_tab_rects = {}; self._footer_rects = []

    def handle_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for ti, r in self._lib_tab_rects.items():
                if r.collidepoint(mx, my): self.tab = ti; self.scroll = 0; return
            # Footer clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "LEFT/RIGHT": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            d = -1 if event.button == 4 else 1
            self.scroll = max(0, self.scroll + d); return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.change_state("MENU")
            elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
                self.tab = (self.tab + 1) % 5
                self.scroll = 0
            elif event.key == pygame.K_LEFT:
                self.tab = (self.tab - 1) % 5
                self.scroll = 0
            elif event.key in [pygame.K_UP, pygame.K_w]:
                self.scroll = max(0, self.scroll - 1)
            elif event.key in [pygame.K_DOWN, pygame.K_s]:
                self.scroll += 1

    def draw(self, screen):
        _sd = self.app.save_data
        t_res_bar(screen, _sd)
        _tab_data = [(n, c) for n, c in self.TAB_DEFS]
        t_header(screen, "CODEX LIBRARY", CLR.CYAN, _tab_data, self.tab)
        _cr = TL.content_rect()
        # Tab rects for mouse (matches right-aligned header rendering)
        self._lib_tab_rects = t_tab_rects("CODEX LIBRARY", _tab_data)
        _area_top = _cr.y
        _area_h = _cr.h
        if self.tab == 0:
            self._draw_weapons_tab(screen, _cr.x, _area_top, _cr.w, _area_h)
        elif self.tab == 1:
            self._draw_enemies_tab(screen, _cr.x, _area_top, _cr.w, _area_h)
        elif self.tab == 2:
            self._draw_chassis_tab(screen, _cr.x, _area_top, _cr.w, _area_h)
        elif self.tab == 3:
            self._draw_copilots_tab(screen, _cr.x, _area_top, _cr.w, _area_h)
        elif self.tab == 4:
            self._draw_combat_tab(screen, _cr.x, _area_top, _cr.w, _area_h)
        self._footer_rects = t_footer(screen, [("LEFT/RIGHT", "Tab"), ("UP/DOWN", "Scroll"), ("ESC", "Back")])

    # ---- Weapons Tab ----
    def _draw_weapons_tab(self, screen, cx, area_top, cw, area_h):
        _TYPE_COLORS = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR,
                        "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}
        _w_keys = sorted(WEAPONS.keys())
        _total = len(_w_keys)
        _row_h = 54
        _vis = max(1, area_h // _row_h)
        self.scroll = min(self.scroll, max(0, _total - _vis))
        _show = _w_keys[self.scroll:self.scroll + _vis]
        _unlocked = self.app.save_data.get("unlocked_weapons", [10])

        # Scroll count
        if _total > _vis:
            _count_txt = f"{self.scroll + 1}-{min(self.scroll + _vis, _total)} of {_total}"
            screen.blit(TF.BODY_XS.render(_count_txt, True, CLR.DIM),
                        (cx + cw - TF.BODY_XS.size(_count_txt)[0] - 14, area_top - 2))

        # Pick smallest fonts needed across all visible weapon items
        _wn_list_font = TF.BODY_MD
        _wd_list_font = TF.BODY_XS
        for _wid in _show:
            _w = WEAPONS[_wid]
            _wnt = f"{_w['name']} ({_w['type']}) T{_w['tier']}"
            if TF.BODY_MD.size(_wnt)[0] > cw - 110:
                if _wn_list_font == TF.BODY_MD: _wn_list_font = TF.BODY_SM
                if TF.BODY_SM.size(_wnt)[0] > cw - 110: _wn_list_font = TF.BODY_XS
            if TF.BODY_XS.size(_w["desc"])[0] > cw - 30:
                _wd_list_font = TF.BODY_MICRO
        for _vi, _w_id in enumerate(_show):
            _w = WEAPONS[_w_id]
            _owned = _w_id in _unlocked
            _lvl = self.app.save_data.get("weapon_levels", {}).get(str(_w_id), 0)
            _y = area_top + _vi * _row_h
            _tc = _TYPE_COLORS.get(_w["type"], CLR.TEXT)
            _col = _tc if _owned else CLR.BORDER2

            # Row background
            pygame.draw.rect(screen, CLR.PANEL2, (cx, _y, cw, _row_h - 4), 0, 4)
            # Left type color bar
            pygame.draw.rect(screen, _tc, (cx, _y, 3, _row_h - 4), 0, 2)
            # Border
            pygame.draw.rect(screen, CLR.BORDER2, (cx, _y, cw, _row_h - 4), 1, 4)

            # Status badge
            if _owned:
                _status = f"Lv.{_lvl}"
                t_draw_badge(screen, _status, TF.BODY_XS, CLR.GREEN, CLR.GREEN, cx + cw - 80, _y + 6)
            else:
                _status = f"{_w['cost']}cr"
                t_draw_badge(screen, _status, TF.BODY_XS, CLR.DIM, CLR.BORDER2, cx + cw - 80, _y + 6)

            # Name line: name (type) tier
            screen.blit(_wn_list_font.render(f"{_w['name']} ({_w['type']}) T{_w['tier']}", True, _col), (cx + 12, _y + 4))

            # Description
            screen.blit(_wd_list_font.render(_w["desc"], True, CLR.TEXT if _owned else CLR.DIM), (cx + 12, _y + 28))

    # ---- Enemies Tab ----
    def _draw_enemies_tab(self, screen, cx, area_top, cw, area_h):
        _ARMOR_COLORS = {"SHIELDED": SHIELD_COLOR, "ARMORED": EXPLOSIVE_COLOR,
                         "SWARM": ELEMENTAL_COLOR, "UNARMORED": (150, 150, 150)}
        _total = len(ENEMY_TYPE_LIST)
        _row_h = 54
        _vis = max(1, area_h // _row_h)
        self.scroll = min(self.scroll, max(0, _total - _vis))
        _show = ENEMY_TYPE_LIST[self.scroll:self.scroll + _vis]

        if _total > _vis:
            _count_txt = f"{self.scroll + 1}-{min(self.scroll + _vis, _total)} of {_total}"
            screen.blit(TF.BODY_XS.render(_count_txt, True, CLR.DIM),
                        (cx + cw - TF.BODY_XS.size(_count_txt)[0] - 14, area_top - 2))

        # Pick smallest fonts needed across all visible enemy items
        _el_list_font = TF.BODY_MD
        _ed_list_font = TF.BODY_XS
        for _ek in _show:
            _et = ENEMY_TYPES[_ek]
            _elt = f"T{_et['tier']} {_et['name']}  HP:{_et['hp']}  Wave {_et['unlock_wave']}+"
            if TF.BODY_MD.size(_elt)[0] > cw - 130:
                if _el_list_font == TF.BODY_MD: _el_list_font = TF.BODY_SM
                if TF.BODY_SM.size(_elt)[0] > cw - 130: _el_list_font = TF.BODY_XS
            _edt = f"{_et['behavior'].upper()} - {_et['desc']}"
            if TF.BODY_XS.size(_edt)[0] > cw - 30:
                _ed_list_font = TF.BODY_MICRO
        for _vi, _ek in enumerate(_show):
            _et = ENEMY_TYPES[_ek]
            _y = area_top + _vi * _row_h
            _col = _et["color"]
            _armor_col = _ARMOR_COLORS.get(_et["armor"], (150, 150, 150))

            # Row background
            pygame.draw.rect(screen, CLR.PANEL2, (cx, _y, cw, _row_h - 4), 0, 4)
            # Left color bar
            pygame.draw.rect(screen, _col, (cx, _y, 3, _row_h - 4), 0, 2)
            # Border
            pygame.draw.rect(screen, CLR.BORDER2, (cx, _y, cw, _row_h - 4), 1, 4)

            # Armor type badge (right side)
            t_draw_badge(screen, _et["armor"], TF.BODY_XS, _armor_col, _armor_col, cx + cw - 100, _y + 6)

            # Enemy info line
            screen.blit(_el_list_font.render(f"T{_et['tier']} {_et['name']}  HP:{_et['hp']}  Wave {_et['unlock_wave']}+", True, _col), (cx + 12, _y + 4))

            # Behavior + description
            screen.blit(_ed_list_font.render(f"{_et['behavior'].upper()} - {_et['desc']}", True, CLR.TEXT), (cx + 12, _y + 28))

    # ---- Chassis Tab ----
    def _draw_chassis_tab(self, screen, cx, area_top, cw, area_h):
        _chassis_list = list(CHASSIS.keys())
        _total = len(_chassis_list)
        _row_h = 96
        _vis = max(1, area_h // _row_h)
        self.scroll = min(self.scroll, max(0, _total - _vis))
        _show = _chassis_list[self.scroll:self.scroll + _vis]

        if _total > _vis:
            _count_txt = f"{self.scroll + 1}-{min(self.scroll + _vis, _total)} of {_total}"
            screen.blit(TF.BODY_XS.render(_count_txt, True, CLR.DIM),
                        (cx + cw - TF.BODY_XS.size(_count_txt)[0] - 14, area_top - 2))

        # Pick smallest fonts needed across all visible chassis items
        _cs_list_font = TF.BODY_SM
        _cd_list_font = TF.BODY_XS
        for _cn in _show:
            _cd = CHASSIS[_cn]
            _csl = f"HP:{'+' if _cd['hp'] >= 0 else ''}{_cd['hp']}  SPD:{'+' if _cd['speed'] >= 0 else ''}{_cd['speed']}  DASH:{'+' if _cd['dash'] >= 0 else ''}{_cd['dash']}  ULT: {_cd['ult']}"
            if TF.BODY_SM.size(_csl)[0] > cw - 380:
                if _cs_list_font == TF.BODY_SM: _cs_list_font = TF.BODY_XS
                if TF.BODY_XS.size(_csl)[0] > cw - 380: _cs_list_font = TF.BODY_MICRO
            _cdt = _cd.get("desc", "")
            if TF.BODY_XS.size(_cdt)[0] > cw - 380:
                _cd_list_font = TF.BODY_MICRO
        for _vi, _name in enumerate(_show):
            _data = CHASSIS[_name]
            _owned = _name in self.app.save_data["unlocked_chassis"]
            _y = area_top + _vi * _row_h
            _col = _data["color"] if _owned else CLR.BORDER2

            # Card background
            t_draw_panel(screen, pygame.Rect(cx, _y, cw, _row_h - 4), accent_color=_col)

            # Owned badge
            if _owned:
                t_draw_badge(screen, "OWNED", TF.BODY_XS, CLR.GREEN, CLR.GREEN, cx + cw - 90, _y + 6)
            else:
                t_draw_badge(screen, f"{_data['cost']}cr", TF.BODY_XS, CLR.DIM, CLR.BORDER2, cx + cw - 90, _y + 6)

            # Name
            screen.blit(TF.BODY_MD.render(_name, True, _col), (cx + 12, _y + 6))

            # Stats line
            _c_stat_line = f"HP:{'+' if _data['hp'] >= 0 else ''}{_data['hp']}  SPD:{'+' if _data['speed'] >= 0 else ''}{_data['speed']}  DASH:{'+' if _data['dash'] >= 0 else ''}{_data['dash']}  ULT: {_data['ult']}"
            screen.blit(_cs_list_font.render(_c_stat_line, True, CLR.TEXT), (cx + 12, _y + 32))

            # Description (word-wrapped to fit row)
            _cd_max_w = cw - 380
            _cd_lines = self.app.ui.wrap_text(_cd_list_font, _data.get("desc", ""), _cd_max_w)
            _cd_dy = _y + 54
            for _cdi, _cdl in enumerate(_cd_lines[:2]):
                screen.blit(_cd_list_font.render(_cdl, True, CLR.DIM), (cx + 12, _cd_dy))
                _cd_dy += _cd_list_font.get_height() + 1

            # Sprite previews (L0-L5)
            _sx = cx + cw - 360
            for _lvl in range(0, 6):
                _sprite = get_sprite("chassis", _name, level=_lvl)
                if _sprite:
                    screen.blit(pygame.transform.scale(_sprite, (48, 48)), (_sx, _y + 20))
                    screen.blit(TF.BODY_MICRO.render(f"L{_lvl}", True, CLR.DIM), (_sx + 16, _y + 70))
                _sx += 54

    # ---- Copilots Tab ----
    def _draw_copilots_tab(self, screen, cx, area_top, cw, area_h):
        _c_list = ["None", "Vex", "Mira", "Jax", "Kael", "Nova", "Zara", "Rex"]
        _y = area_top

        # Pick smallest font for descriptions across all copilots
        _cp_list_font = TF.BODY_SM
        for _cn in _c_list:
            _desc = COPILOTS[_cn]["desc"]
            if TF.BODY_SM.size(_desc)[0] > cw - 30:
                if _cp_list_font == TF.BODY_SM: _cp_list_font = TF.BODY_XS
                if TF.BODY_XS.size(_desc)[0] > cw - 30: _cp_list_font = TF.BODY_MICRO; break
        for _name in _c_list:
            _data = COPILOTS[_name]
            _owned = _name in self.app.save_data.get("unlocked_copilots", ["None"])
            _col = _data["color"] if _owned else CLR.BORDER2
            _row_h = 70

            # Row background
            pygame.draw.rect(screen, CLR.PANEL2, (cx, _y, cw, _row_h), 0, 4)
            pygame.draw.rect(screen, _col, (cx, _y, 3, _row_h), 0, 2)
            pygame.draw.rect(screen, CLR.BORDER2 if not _owned else _col, (cx, _y, cw, _row_h), 1, 4)

            # Owned/cost badge
            if _owned:
                t_draw_badge(screen, "OWNED", TF.BODY_XS, CLR.GREEN, CLR.GREEN, cx + cw - 90, _y + 8)
            else:
                t_draw_badge(screen, f"{_data['cost']}cr", TF.BODY_XS, CLR.DIM, CLR.BORDER2, cx + cw - 90, _y + 8)

            # Name
            screen.blit(TF.BODY_MD.render(_name, True, _col), (cx + 12, _y + 8))

            # Description (word-wrapped to avoid overflow)
            _desc_max_w = cw - 12 - 100  # account for right-side badge
            _desc_lines = self.app.ui.wrap_text(_cp_list_font, _data["desc"], _desc_max_w)
            _desc_y = _y + 36
            _desc_lh = _cp_list_font.get_height() + 1
            for _dl in _desc_lines:
                if _desc_y + _desc_lh > _y + _row_h - 2:
                    break
                screen.blit(_cp_list_font.render(_dl, True, CLR.TEXT if _owned else CLR.DIM), (cx + 12, _desc_y))
                _desc_y += _desc_lh

            _y += _row_h + 6

    # ---- Combat Tab (Damage Resistance Table) ----
    def _draw_combat_tab(self, screen, cx, area_top, cw, area_h):
        _y = area_top

        # Section title
        screen.blit(TF.TITLE_SM.render("DAMAGE RESISTANCE TABLE", True, CLR.GOLD), (cx, _y))
        _y += 30
        screen.blit(TF.BODY_XS.render("How weapon damage types interact with enemy armor types:", True, CLR.TEXT), (cx, _y))
        _y += 24

        # Column headers
        _col_count = 5
        _col_w = cw // _col_count
        _col_labels = ["ARMOR TYPE", "KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"]
        _col_colors = [CLR.TEXT, KINETIC_COLOR, ENERGY_COLOR, EXPLOSIVE_COLOR, ELEMENTAL_COLOR]
        for _ci in range(_col_count):
            _hx = cx + _ci * _col_w
            screen.blit(TF.BODY_MD.render(_col_labels[_ci], True, _col_colors[_ci]), (_hx, _y))
        _y += 6
        pygame.draw.line(screen, CLR.BORDER2, (cx, _y + 18), (cx + cw, _y + 18), 1)
        _y += 24

        # Table rows
        _rows = [
            ("UNARMORED", (180, 180, 180), ["1.0x", "1.0x", "1.0x", "1.0x"],
             "All damage types work. Standard grunts."),
            ("SHIELDED", SHIELD_COLOR, ["0.25x", "2.0x", "0.25x", "1.5x"],
             "Energy best. Kinetic/Explosive resist (chip damage)."),
            ("ARMORED", EXPLOSIVE_COLOR, ["0.25x", "0.25x", "2.0x", "1.5x"],
             "Explosives best. Kinetic/Energy resist (chip damage)."),
            ("SWARM", ELEMENTAL_COLOR, ["1.5x", "0.5x", "2.0x", "0.5x"],
             "Explosive AoE best. Rapid Kinetic also works."),
        ]

        for _armor_name, _armor_col, _mults, _hint in _rows:
            # Row background with tinted color
            _row_bg = pygame.Surface((cw, 52), pygame.SRCALPHA)
            _row_bg.fill((_armor_col[0] // 12, _armor_col[1] // 12, _armor_col[2] // 12, 60))
            screen.blit(_row_bg, (cx, _y))
            # Left accent bar
            pygame.draw.rect(screen, _armor_col, (cx, _y, 4, 52))

            # Armor name
            screen.blit(TF.BODY_MD.render(_armor_name, True, _armor_col), (cx + 10, _y + 4))

            # Multiplier values with color coding
            for _ci, _mult_str in enumerate(_mults):
                _val = float(_mult_str.replace("x", ""))
                if _val == 0.0:
                    _mc = (255, 60, 60); _tag = "IMMUNE"
                elif _val <= 0.25:
                    _mc = (255, 140, 80); _tag = _mult_str + " RESIST"
                elif _val >= 2.0:
                    _mc = (255, 255, 80); _tag = _mult_str + " WEAK!"
                elif _val >= 1.5:
                    _mc = (200, 255, 150); _tag = _mult_str
                elif _val < 1.0:
                    _mc = CLR.DIM; _tag = _mult_str
                else:
                    _mc = (180, 180, 180); _tag = _mult_str
                _hx = cx + (_ci + 1) * _col_w
                screen.blit(TF.BODY_MD.render(_tag, True, _mc), (_hx, _y + 4))

            # Hint text
            _ht_font = TF.BODY_XS if TF.BODY_XS.size(_hint)[0] <= cw - 30 else TF.BODY_MICRO
            screen.blit(_ht_font.render(_hint, True, (150, 160, 180)), (cx + 14, _y + 28))
            _y += 58

        # Legend
        _y += 10
        screen.blit(TF.BODY_XS.render(
            "0.25x = RESIST (chip dmg)    2.0x = DOUBLE DAMAGE    1.5x = BONUS DAMAGE",
            True, CLR.DIM), (cx, _y))
        _y += 20
        screen.blit(TF.BODY_XS.render(
            "TIP: Match your loadout to the wave's enemy types for maximum effectiveness!",
            True, CLR.GREEN), (cx, _y))


class CodexState(State):
    """Combat Codex: teaches weapon matchups, combos, boss strategies, chassis synergies."""
    TAB_DEFS = [
        ("MATCHUPS", CLR.GOLD),
        ("COMBOS", CLR.CYAN),
        ("BOSSES", CLR.RED),
    ]

    def enter(self, **kwargs):
        self.tab = 0
        self.scroll = 0
        self._codex_tab_rects = {}
        self._footer_rects = []
        self._f_title = get_font(FONT_SMALL)
        self._f_body = get_font(FONT_TINY)
        self._f_head = get_font(FONT_BODY)

    def handle_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for ti, r in self._codex_tab_rects.items():
                if r.collidepoint(mx, my): self.tab = ti; self.scroll = 0; return
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    if _fk == "ESC": self.app.change_state("MENU")
                    elif _fk == "LEFT/RIGHT":
                        self.tab = (self.tab + 1) % len(self.TAB_DEFS); self.scroll = 0
                    return
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            d = -1 if event.button == 4 else 1
            self.scroll = max(0, self.scroll + d); return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU")
            elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
                self.tab = (self.tab + 1) % len(self.TAB_DEFS); self.scroll = 0
            elif event.key == pygame.K_LEFT:
                self.tab = (self.tab - 1) % len(self.TAB_DEFS); self.scroll = 0
            elif event.key in [pygame.K_UP, pygame.K_w]: self.scroll = max(0, self.scroll - 1)
            elif event.key in [pygame.K_DOWN, pygame.K_s]: self.scroll += 1

    def draw(self, screen):
        _sd = self.app.save_data
        t_res_bar(screen, _sd)
        _tab_data = [(n, c) for n, c in self.TAB_DEFS]
        t_header(screen, "COMBAT CODEX", CLR.GOLD, _tab_data, self.tab)
        _cr = TL.content_rect()
        self._codex_tab_rects = t_tab_rects("COMBAT CODEX", _tab_data)
        if self.tab == 0: self._draw_matchups(screen, _cr.x, _cr.y, _cr.w, _cr.h)
        elif self.tab == 1: self._draw_combos(screen, _cr.x, _cr.y, _cr.w, _cr.h)
        elif self.tab == 2: self._draw_bosses(screen, _cr.x, _cr.y, _cr.w, _cr.h)
        self._footer_rects = t_footer(screen, [("LEFT/RIGHT", "Tab"), ("UP/DOWN", "Scroll"), ("ESC", "Back")])

    def _draw_matchups(self, screen, cx, cy, cw, ch):
        """Damage type vs armor type resistance matrix."""
        _types = ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"]
        _type_colors = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR,
                        "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}
        _armors = ["UNARMORED", "SHIELDED", "ARMORED", "SWARM"]
        _armor_colors = {"UNARMORED": (200, 200, 200), "SHIELDED": SHIELD_COLOR,
                         "ARMORED": EXPLOSIVE_COLOR, "SWARM": ELEMENTAL_COLOR}
        _col_w = int(cw / 5)
        _row_h = 48
        _x0 = cx + TL.PAD
        _y0 = cy + TL.PAD
        # Title
        _title_s = self._f_head.render("DAMAGE TYPE vs ARMOR TYPE", True, CLR.GOLD)
        screen.blit(_title_s, (_x0, _y0))
        _y0 += 32
        # Column headers
        for i, dt in enumerate(_types):
            _hx = _x0 + _col_w * (i + 1)
            _hs = self._f_title.render(dt, True, _type_colors[dt])
            screen.blit(_hs, (_hx + _col_w // 2 - _hs.get_width() // 2, _y0))
        _y0 += 28
        pygame.draw.line(screen, CLR.DIM2, (_x0, _y0), (_x0 + _col_w * 5 - TL.PAD, _y0), 1)
        _y0 += 4
        # Rows
        for armor in _armors:
            # Row label
            _al = self._f_title.render(armor, True, _armor_colors[armor])
            screen.blit(_al, (_x0 + 4, _y0 + _row_h // 2 - _al.get_height() // 2))
            # Cells
            for i, dt in enumerate(_types):
                mult = ENEMY_RESISTANCES.get(armor, {}).get(dt, 1.0)
                _hx = _x0 + _col_w * (i + 1)
                if mult <= 0.25:
                    _txt = "IMMUNE" if mult == 0 else f"{mult:.1f}x"
                    _col = (120, 120, 120)
                elif mult < 0.76:
                    _txt = f"{mult:.1f}x"
                    _col = (180, 120, 80)
                elif mult <= 1.25:
                    _txt = f"{mult:.1f}x"
                    _col = CLR.TEXT
                elif mult <= 1.75:
                    _txt = f"{mult:.1f}x"
                    _col = (200, 200, 100)
                else:
                    _txt = f"WEAK {mult:.0f}x"
                    _col = (255, 255, 100)
                _cs = self._f_body.render(_txt, True, _col)
                screen.blit(_cs, (_hx + _col_w // 2 - _cs.get_width() // 2, _y0 + _row_h // 2 - _cs.get_height() // 2))
            _y0 += _row_h
            pygame.draw.line(screen, CLR.DIM2, (_x0, _y0), (_x0 + _col_w * 5 - TL.PAD, _y0), 1)
        # Legend
        _y0 += 16
        _legend = [("IMMUNE = 0 damage", (120, 120, 120)), ("WEAK = 2x damage", (255, 255, 100)),
                   ("Values < 1.0 = Resistant", (180, 120, 80))]
        for _lt, _lc in _legend:
            _ls = self._f_body.render(_lt, True, _lc)
            screen.blit(_ls, (_x0 + 4, _y0))
            _y0 += 20
        # Tip
        _y0 += 12
        _tip = "TIP: Equip weapons that match the enemy weakness. Use the COMBOS tab for recommended loadouts."
        _ts = self._f_body.render(_tip, True, CLR.GREEN)
        screen.blit(_ts, (_x0 + 4, _y0))

    def _draw_combos(self, screen, cx, cy, cw, ch):
        """Recommended weapon combinations."""
        _combos = CODEX_COMBOS
        _row_h = 72
        _vis = max(1, ch // _row_h)
        self.scroll = min(self.scroll, max(0, len(_combos) - _vis))
        _show = _combos[self.scroll:self.scroll + _vis]
        _y = cy + TL.PAD
        for i, combo in enumerate(_show):
            _bg_col = CLR_ROW_BG if (i + self.scroll) % 2 == 0 else CLR_ROW_HOVER
            _r = pygame.Rect(cx + TL.PAD, _y, cw - TL.PAD * 2, _row_h - 4)
            t_draw_panel(screen, _r, bg=_bg_col, border=combo["color"], radius=3)
            # Combo name
            _ns = self._f_title.render(combo["name"], True, combo["color"])
            screen.blit(_ns, (_r.x + 8, _r.y + 4))
            # Weapons list
            _ws = self._f_body.render("  +  ".join(combo["weapons"]), True, CLR.TEXT)
            screen.blit(_ws, (_r.x + 8, _r.y + 24))
            # Description
            _ds = self._f_body.render(combo["desc"], True, CLR.DIM)
            _max_w = _r.w - 16
            if _ds.get_width() > _max_w:
                # Word-wrap: find fitting substring
                _words = combo["desc"].split()
                _line1 = ""
                for _w in _words:
                    _test = _line1 + " " + _w if _line1 else _w
                    _ts = self._f_body.render(_test, True, CLR.DIM)
                    if _ts.get_width() > _max_w: break
                    _line1 = _test
                _ds = self._f_body.render(_line1, True, CLR.DIM)
            screen.blit(_ds, (_r.x + 8, _r.y + 44))
            _y += _row_h
        # Scroll indicator
        if len(_combos) > _vis:
            _ind = self._f_body.render(f"Scroll: {self.scroll + 1}-{min(self.scroll + _vis, len(_combos))} / {len(_combos)}", True, CLR.DIM)
            screen.blit(_ind, (cx + cw - _ind.get_width() - TL.PAD, cy + ch - 20))

    def _draw_bosses(self, screen, cx, cy, cw, ch):
        """Boss strategies with armor, weakness, and recommended chassis."""
        _bosses = CODEX_BOSS_STRATEGIES
        _row_h = 68
        _vis = max(1, ch // _row_h)
        self.scroll = min(self.scroll, max(0, len(_bosses) - _vis))
        _show = _bosses[self.scroll:self.scroll + _vis]
        _armor_colors = {"SHIELDED": SHIELD_COLOR, "ARMORED": EXPLOSIVE_COLOR,
                         "UNARMORED": (200, 200, 200), "SWARM": ELEMENTAL_COLOR,
                         "CYCLING": (255, 50, 255)}
        _y = cy + TL.PAD
        for i, boss in enumerate(_show):
            _bg_col = CLR_ROW_BG if (i + self.scroll) % 2 == 0 else CLR_ROW_HOVER
            _acol = _armor_colors.get(boss["armor"], CLR.TEXT)
            _r = pygame.Rect(cx + TL.PAD, _y, cw - TL.PAD * 2, _row_h - 4)
            t_draw_panel(screen, _r, bg=_bg_col, border=_acol, radius=3)
            # Boss name + wave
            _ns = self._f_title.render(f"{boss['name']}  (Wave {boss['wave']})", True, CLR.TEXT)
            screen.blit(_ns, (_r.x + 8, _r.y + 4))
            # Armor badge + weakness badge
            _ab_x = _r.x + 8
            _ab_y = _r.y + 24
            _ab_s = self._f_body.render(f"ARMOR: {boss['armor']}", True, _acol)
            screen.blit(_ab_s, (_ab_x, _ab_y))
            _wb_s = self._f_body.render(f"  WEAKNESS: {boss['weakness']}", True, (255, 255, 100))
            screen.blit(_wb_s, (_ab_x + _ab_s.get_width(), _ab_y))
            # Tip + chassis
            _tip_text = boss["tip"]
            _ts = self._f_body.render(_tip_text, True, CLR.DIM)
            _max_w = _r.w - 16
            if _ts.get_width() > _max_w:
                _words = _tip_text.split()
                _line1 = ""
                for _w in _words:
                    _test = _line1 + " " + _w if _line1 else _w
                    if self._f_body.render(_test, True, CLR.DIM).get_width() > _max_w: break
                    _line1 = _test
                _ts = self._f_body.render(_line1, True, CLR.DIM)
            screen.blit(_ts, (_r.x + 8, _r.y + 44))
            _y += _row_h
        # Scroll indicator
        if len(_bosses) > _vis:
            _ind = self._f_body.render(f"Scroll: {self.scroll + 1}-{min(self.scroll + _vis, len(_bosses))} / {len(_bosses)}", True, CLR.DIM)
            screen.blit(_ind, (cx + cw - _ind.get_width() - TL.PAD, cy + ch - 20))


class CampaignState(State):
    def enter(self, **kwargs):
        self.campaign_cursor = 0
        self.mission_cursor = 0
        self.campaigns = list(CAMPAIGNS.keys())
        self.briefing_timer = 0
        self.briefing_mission = None
        self.briefing_camp = None
        self.briefing_idx = 0
        self._camp_tab_rects = {}; self._mission_rects = {}; self._footer_rects = []
        self._overlay_surf = None

    def update(self):
        if self.briefing_timer > 0:
            self.briefing_timer -= 1
            if self.briefing_timer <= 0:
                self.app.save_data["active_campaign"] = self.briefing_camp
                self.app.save_data["active_mission"] = self.briefing_idx
                self.app.change_state("PLAYING", diff=self.briefing_mission["diff"], start_wave=1)

    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION and self.briefing_timer <= 0:
            mx, my = self.app.mouse_pos()
            for mi, r in self._mission_rects.items():
                if r.collidepoint(mx, my): self.mission_cursor = mi; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.briefing_timer > 0:
                self.briefing_timer = 1; return
            mx, my = self.app.mouse_pos()
            for ci, r in self._camp_tab_rects.items():
                if r.collidepoint(mx, my):
                    self.campaign_cursor = ci; self.mission_cursor = 0; return
            for mi, r in self._mission_rects.items():
                if r.collidepoint(mx, my):
                    self.mission_cursor = mi
                    fake = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                    self.handle_events(fake); return
            # Footer clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
                               "LEFT/RIGHT": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
            d = -1 if event.button == 4 else 1
            camp = CAMPAIGNS[self.campaigns[self.campaign_cursor]]
            self.mission_cursor = max(0, min(len(camp["missions"]) - 1, self.mission_cursor + d))
            return
        if event.type != pygame.KEYDOWN:
            return
        if self.briefing_timer > 0:
            if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                self.briefing_timer = 1
            return
        if event.key == pygame.K_ESCAPE:
            self.app.change_state("MENU")
        elif event.key == pygame.K_LEFT:
            self.campaign_cursor = (self.campaign_cursor - 1) % len(self.campaigns)
            self.mission_cursor = 0
        elif event.key == pygame.K_RIGHT:
            self.campaign_cursor = (self.campaign_cursor + 1) % len(self.campaigns)
            self.mission_cursor = 0
        elif event.key == pygame.K_UP:
            camp = CAMPAIGNS[self.campaigns[self.campaign_cursor]]
            self.mission_cursor = (self.mission_cursor - 1) % len(camp["missions"])
        elif event.key == pygame.K_DOWN:
            camp = CAMPAIGNS[self.campaigns[self.campaign_cursor]]
            self.mission_cursor = (self.mission_cursor + 1) % len(camp["missions"])
        elif event.key == pygame.K_RETURN:
            camp_name = self.campaigns[self.campaign_cursor]
            camp = CAMPAIGNS[camp_name]
            mission = camp["missions"][self.mission_cursor]
            progress = self.app.save_data.get("campaign_progress", {}).get(camp_name, [])
            if self.mission_cursor > 0 and (self.mission_cursor - 1) not in progress:
                return
            self.briefing_timer = 180
            self.briefing_mission = mission
            self.briefing_camp = camp_name
            self.briefing_idx = self.mission_cursor

    def draw(self, screen):
        _sd = self.app.save_data
        _progress = _sd.get("campaign_progress", {})
        _cr = TL.content_rect()

        # Resource bar + header with campaign tabs
        _camp_tabs = []
        for _cn_name in self.campaigns:
            _cn_data = CAMPAIGNS[_cn_name]
            _cn_done = len(_progress.get(_cn_name, [])) >= len(_cn_data["missions"])
            _cn_col = CLR.GREEN if _cn_done else _cn_data["color"]
            _cn_label = _cn_name + (" [DONE]" if _cn_done else "")
            _camp_tabs.append((_cn_label, _cn_col))
        t_res_bar(screen, _sd)
        t_header(screen, "CAMPAIGNS", CLR.CYAN, tabs=_camp_tabs, active_tab=self.campaign_cursor)

        # Tab rects for mouse (matches right-aligned header rendering)
        self._camp_tab_rects = t_tab_rects("CAMPAIGNS", _camp_tabs)

        # Selected campaign info
        _camp_name = self.campaigns[self.campaign_cursor]
        _camp = CAMPAIGNS[_camp_name]
        _camp_progress = _progress.get(_camp_name, [])
        _camp_col = _camp["color"]

        _cy = _cr.y + TL.PAD
        # Campaign name
        screen.blit(TF.TITLE_SM.render(_camp_name, True, _camp_col), (_cr.x + TL.MARGIN, _cy))
        _cy += TF.TITLE_SM.get_height() + TL.MICRO

        # Description
        _cm_font = TF.BODY_SM if TF.BODY_SM.size(_camp["desc"])[0] <= _cr.w - TL.MARGIN * 2 else TF.BODY_XS
        if _cm_font.size(_camp["desc"])[0] > _cr.w - TL.MARGIN * 2:
            _cm_font = TF.BODY_MICRO
        screen.blit(_cm_font.render(_camp["desc"], True, CLR.TEXT), (_cr.x + TL.MARGIN, _cy))
        _cy += _cm_font.get_height() + TL.MICRO

        # Reward info
        _reward_txt = f"Reward: {_camp['reward_credits']} Credits"
        if _camp.get("reward_unlock"):
            _reward_txt += f" + {_camp['reward_unlock']} Chassis"
        screen.blit(TF.BODY_XS.render(_reward_txt, True, CLR.GOLD), (_cr.x + TL.MARGIN, _cy))
        _cy += TF.BODY_XS.get_height() + TL.MICRO

        # Divider
        pygame.draw.line(screen, _camp_col, (_cr.x + TL.MARGIN, _cy), (_cr.x + _cr.w - TL.MARGIN, _cy), 1)
        _cy += TL.GAP

        # Mission list
        _DIFF_NAMES = {0.5: "RECON", 1.0: "STRIKE", 1.5: "OVERKILL", 2.0: "EXTINCTION"}
        _DIFF_COLORS = {0.5: (50, 255, 50), 1.0: (50, 255, 255), 1.5: (255, 50, 50), 2.0: (255, 60, 255)}
        _missions = _camp["missions"]
        _n_missions = len(_missions)
        _avail_h = _cr.bottom - _cy - TL.PAD
        _row_h = max(52, min(68, _avail_h // max(1, _n_missions)))

        self._mission_rects = {}
        for i, _mission in enumerate(_missions):
            _is_sel = i == self.mission_cursor
            _completed = i in _camp_progress
            _locked = i > 0 and (i - 1) not in _camp_progress
            _row_y = _cy + i * (_row_h + 4)
            self._mission_rects[i] = pygame.Rect(_cr.x + TL.MARGIN, _row_y, _cr.w - TL.MARGIN * 2, _row_h)

            # Row background
            if _is_sel:
                _bg = pygame.Surface((_cr.w - TL.MARGIN * 2, _row_h), pygame.SRCALPHA)
                _bg.fill((_camp_col[0] // 8, _camp_col[1] // 8, _camp_col[2] // 8, 100))
                screen.blit(_bg, (_cr.x + TL.MARGIN, _row_y))
            else:
                pygame.draw.rect(screen, CLR.PANEL2, (_cr.x + TL.MARGIN, _row_y, _cr.w - TL.MARGIN * 2, _row_h), 0, 4)

            # Border
            _border_col = _camp_col if _is_sel else CLR.BORDER2
            pygame.draw.rect(screen, _border_col, (_cr.x + TL.MARGIN, _row_y, _cr.w - TL.MARGIN * 2, _row_h), 2 if _is_sel else 1, 4)

            # Left accent bar for selected
            if _is_sel:
                pygame.draw.rect(screen, _camp_col, (_cr.x + TL.MARGIN, _row_y, 4, _row_h), 0, 2)

            # Status indicator circle
            _ind_x = _cr.x + TL.MARGIN + 18
            _ind_y = _row_y + _row_h // 2
            if _completed:
                _dim_ok = (CLR.GREEN[0] // 5, CLR.GREEN[1] // 5, CLR.GREEN[2] // 5)
                pygame.draw.circle(screen, _dim_ok, (_ind_x, _ind_y), 8)
                pygame.draw.circle(screen, CLR.GREEN, (_ind_x, _ind_y), 8, 1)
                _ok_s = TF.BODY_MICRO.render("OK", True, CLR.GREEN)
                screen.blit(_ok_s, (_ind_x - _ok_s.get_width() // 2, _ind_y - _ok_s.get_height() // 2))
            else:
                _ind_col = CLR.ORANGE if (_is_sel and not _locked) else CLR.DIM
                pygame.draw.circle(screen, _ind_col, (_ind_x, _ind_y), 8, 2)

            # Mission name
            _name_col = CLR.TEXT if _is_sel else (CLR.GREEN if _completed else CLR.DIM)
            _rw = _cr.w - TL.MARGIN * 2 - 200
            _mn_font = TF.BODY_MD if TF.BODY_MD.size(_mission["name"])[0] <= _rw else TF.BODY_SM
            if _mn_font.size(_mission["name"])[0] > _rw:
                _mn_font = TF.BODY_XS
            screen.blit(_mn_font.render(_mission["name"], True, _name_col), (_cr.x + TL.MARGIN + 36, _row_y + 6))

            # Mission description
            _md_font = TF.BODY_XS if TF.BODY_XS.size(_mission["desc"])[0] <= _rw else TF.BODY_MICRO
            screen.blit(_md_font.render(_mission["desc"], True, CLR.DIM),
                        (_cr.x + TL.MARGIN + 36, _row_y + 30))

            # Difficulty badge (right side)
            _dn = _DIFF_NAMES.get(_mission["diff"], "CUSTOM")
            _dc = _DIFF_COLORS.get(_mission["diff"], CLR.TEXT)
            t_draw_badge(screen, _dn, TF.BODY_XS, _dc, _dc, _cr.x + _cr.w - TL.MARGIN - 90, _row_y + _row_h // 2 - 10)

        # Footer
        self._footer_rects = t_footer(screen, [("LEFT/RIGHT", "Campaign"), ("UP/DOWN", "Mission"), ("ENTER", "Start"), ("ESC", "Back")])

        # ---- Briefing Overlay ----
        if self.briefing_timer > 0 and self.briefing_mission:
            if self._overlay_surf is None:
                self._overlay_surf = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
                self._overlay_surf.fill((0, 0, 0, 180))
            screen.blit(self._overlay_surf, (0, 0))

            _m = self.briefing_mission
            _b_camp = CAMPAIGNS.get(self.briefing_camp, {})
            _b_col = _b_camp.get("color", (200, 200, 200))

            # Centered panel
            _pw = int(TL.W * 0.56); _ph = int(TL.H * 0.56)
            _px = (TL.W - _pw) // 2; _py = (TL.H - _ph) // 2
            t_draw_panel(screen, pygame.Rect(_px, _py, _pw, _ph), accent_color=_b_col, accent_side='top')

            # Header bar
            pygame.draw.rect(screen, (_b_col[0] // 3, _b_col[1] // 3, _b_col[2] // 3),
                             (_px + 1, _py + 1, _pw - 2, 44), 0, 8)
            screen.blit(TF.TITLE_SM.render("MISSION BRIEFING", True, _b_col), (_px + TL.PAD, _py + 8))

            # Mission name
            _iy = _py + 56
            screen.blit(TF.TITLE_SM.render(_m["name"], True, CLR.TEXT), (_px + TL.PAD, _iy))
            _iy += TF.TITLE_SM.get_height() + TL.MICRO

            # Type + difficulty
            _type_names = {"defend": "DEFEND", "discover": "DISCOVER", "defend_count": "RESCUE",
                          "boss": "BOSS FIGHT", "survive": "SURVIVE", "salvage": "SALVAGE",
                          "armor_kills": "ELIMINATION", "materials": "SCAVENGE",
                          "asteroids": "MINING", "low_damage": "STEALTH"}
            _type_str = _type_names.get(_m["type"], _m["type"].upper())
            _dn = _DIFF_NAMES.get(_m["diff"], "CUSTOM")
            _dc = _DIFF_COLORS.get(_m["diff"], CLR.TEXT)

            t_draw_badge(screen, f"TYPE: {_type_str}", TF.BODY_XS, _b_col, _b_col, _px + TL.PAD, _iy)
            t_draw_badge(screen, f"DIFF: {_dn}", TF.BODY_XS, _dc, _dc, _px + 200, _iy)
            _iy += 30

            # Description
            screen.blit(TF.BODY_MD.render(_m["desc"], True, CLR.TEXT), (_px + TL.PAD, _iy))
            _iy += TF.BODY_MD.get_height() + TL.MICRO

            # Objective
            _obj_text = ""
            if _m["type"] == "defend":
                _obj_text = f"Defend the transport ship for {_m['target']} waves"
            elif _m["type"] == "discover":
                _obj_text = f"Find and salvage {_m['target']} derelicts"
            elif _m["type"] == "defend_count":
                _obj_text = f"Keep at least {_m['target']} civilian pods alive"
            elif _m["type"] == "boss":
                _obj_text = f"Defeat {_m['target']}"
            elif _m["type"] == "survive":
                _obj_text = f"Survive {_m['target']} waves"
            elif _m["type"] == "salvage":
                _obj_text = f"Collect {_m['target']} salvage from convoy ships"
            elif _m["type"] == "armor_kills":
                _obj_text = f"Destroy {_m['target']} {_m.get('armor', '')} enemies"
            elif _m["type"] == "materials":
                _obj_text = f"Collect {_m['target']} celestial materials"
            elif _m["type"] == "asteroids":
                _obj_text = f"Destroy {_m['target']} asteroids"
            elif _m["type"] == "low_damage":
                _obj_text = f"Survive {_m['target']} waves with minimal damage"

            _ry = t_draw_section(screen, "OBJECTIVE", TF.BODY_XS, _px + TL.PAD, _iy, _pw - TL.PAD * 2, color=CLR.ORANGE)
            screen.blit(TF.BODY_MD.render(_obj_text, True, CLR.TEXT), (_px + TL.PAD, _ry))
            _ry += TF.BODY_MD.get_height() + TL.MICRO

            # Countdown bar
            _bar_w = _pw - TL.PAD * 2
            _pct = self.briefing_timer / 180.0
            t_draw_bar(screen, pygame.Rect(_px + TL.PAD, _ry, _bar_w, 14), _pct, 1.0, _b_col)
            _ry += 22

            # Launch text
            _secs = self.briefing_timer // 60 + 1
            screen.blit(TF.BODY_XS.render(f"Launching in {_secs}...", True, CLR.TEXT), (_px + TL.PAD, _ry))
            _skip_txt = "[SPACE/ENTER] Launch Now"
            _skip_s = TF.BODY_XS.render(_skip_txt, True, CLR.DIM)
            screen.blit(_skip_s, (_px + _pw - TL.PAD - _skip_s.get_width(), _ry))


# =====================================================================
#  GAME OVER SCREEN
# =====================================================================

class GameOverState(State):
    def enter(self, **kwargs):
        self._nav_rects = {}
        self._retry_rect = pygame.Rect(0, 0, 0, 0)
        self._ascension_rect = pygame.Rect(0, 0, 0, 0)
        self._hover = None
        # Ascension eligibility
        _play = self.app.states.get("PLAYING")
        self._asc_wave = getattr(_play, 'current_wave', 0) if _play else 0
        self._asc_level = self.app.save_data.get("ascension_level", 0)
        self._asc_eligible = (self._asc_wave >= ASCENSION_MIN_WAVE and self._asc_level < ASCENSION_MAX_LEVEL)
        # Apply gambit bonus once on enter, not per-frame in draw
        self._gambit_banked = self.app.save_data.pop("_gambit_banked_this_run", 1.0)
        self._gambit_bonus = 0
        if self._gambit_banked > 1.0:
            self._gambit_bonus = int(self.app.save_data["credits"] * (self._gambit_banked - 1.0))
            self.app.save_data["credits"] += self._gambit_bonus

    def _get_contextual_tip(self, play_state):
        sd = self.app.save_data
        cs = getattr(play_state, "cumulative_stats", {})
        ws = getattr(play_state, 'objective_stats', {})
        wave = getattr(play_state, 'current_wave', 0)
        dmg_taken = cs.get("damage_taken", 0) + ws.get("damage_taken", 0)
        kills = cs.get("kills", 0) + ws.get("kills", 0)
        hits = cs.get("shots_hit", 0) + ws.get("shots_hit", 0)
        fired = cs.get("shots_fired", 0) + ws.get("shots_fired", 0)
        accuracy = int(hits / max(fired, 1) * 100)
        loadout = sd.get("loadout", [])
        crafted = sd.get("crafted_items", [])
        devices = sd.get("equipped_devices", [])
        copilot = sd.get("current_copilot", "None")
        synergies = sd.get("active_synergies", [])
        perm = sd.get("perm_levels", {})
        inv = sd.get("celestial_inventory", {})
        hull_lvl = perm.get("health", 0)
        unlocked = sd.get("unlocked_weapons", [])
        researched = sd.get("researched_items", [])
        tips = []
        weapon_types = set()
        for wid in loadout:
            w = WEAPONS.get(wid)
            if w: weapon_types.add(w["type"])
        chassis_wid = CHASSIS_WEAPONS.get(sd.get("current_chassis", "Standard"), 1)
        cw = WEAPONS.get(chassis_wid)
        if cw: weapon_types.add(cw["type"])
        # Helper: find unlocked weapons of a given type (IDs >= 10 only)
        def _unlocked_of_type(dtype):
            return [wid for wid in unlocked if wid >= 10 and WEAPONS.get(wid, {}).get("type") == dtype]
        # Helper: find all purchasable weapons of a type (ID >= 10)
        def _all_of_type(dtype):
            return [wid for wid, wd in WEAPONS.items() if wid >= 10 and wd.get("type") == dtype]
        # --- ENERGY weapon tip (SHIELDED enemies) ---
        if wave >= 6 and "ENERGY" not in weapon_types:
            _avail = _unlocked_of_type("ENERGY")
            if _avail:
                _wn = WEAPONS[_avail[0]]["name"]
                tips.append(f"You had no ENERGY weapons vs SHIELDED enemies. You own {_wn} -- equip it at Menu > ARMORY for 2x damage.")
            else:
                _buyable = [wid for wid in _all_of_type("ENERGY") if wid not in unlocked]
                if _buyable:
                    _wn = WEAPONS[_buyable[0]]["name"]
                    _cost = WEAPONS[_buyable[0]].get("cost", 0)
                    tips.append(f"SHIELDED enemies resist non-ENERGY weapons. Buy {_wn} ({_cost}cr) at Menu > ARMORY to deal 2x damage.")
                else:
                    tips.append("SHIELDED enemies resist non-ENERGY weapons. Defeat the Sentinel boss to unlock ENERGY weapons at Menu > ARMORY.")
        # --- EXPLOSIVE weapon tip (ARMORED enemies) ---
        if wave >= 11 and "EXPLOSIVE" not in weapon_types:
            _avail = _unlocked_of_type("EXPLOSIVE")
            if _avail:
                _wn = WEAPONS[_avail[0]]["name"]
                tips.append(f"ARMORED enemies resist everything except EXPLOSIVE. You own {_wn} -- equip it at Menu > ARMORY for 2x damage.")
            else:
                _buyable = [wid for wid in _all_of_type("EXPLOSIVE") if wid not in unlocked]
                if _buyable:
                    _wn = WEAPONS[_buyable[0]]["name"]
                    _cost = WEAPONS[_buyable[0]].get("cost", 0)
                    tips.append(f"ARMORED enemies resist everything except EXPLOSIVE. Buy {_wn} ({_cost}cr) at Menu > ARMORY for 2x damage.")
                else:
                    tips.append("ARMORED enemies resist everything except EXPLOSIVE. Defeat the Ironclad boss to unlock EXPLOSIVE weapons at Menu > ARMORY.")
        if dmg_taken > 8 and hull_lvl < 5:
            tips.append(f"Your Titanium Hull is only Lv.{hull_lvl}. Go to Menu > SHOP > SHIP tab to level it up. Each level gives +1 max HP.")
        if dmg_taken > 5 and perm.get("hardlight", 0) < 1:
            tips.append("Hardlight Plate absorbs 1 free hit per wave. Go to Menu > SHOP > SHIP tab to unlock it.")
        if dmg_taken > 10 and "Reactive Armor" not in devices:
            nt = inv.get("Neutronium", 0); se = inv.get("Solar Ember", 0)
            if nt >= 4 and se >= 2 and "Reactive Armor" not in crafted:
                tips.append("You have enough materials to craft Reactive Armor (reflects 25% damage). Go to Menu > RESEARCH > CRAFTING tab to craft it.")
        if len(devices) == 0 and len(crafted) > 0:
            device_names = [n for n in crafted if n in DEVICE_ITEMS]
            if device_names:
                tips.append(f"You've crafted {device_names[0]} but it's not equipped. Go to Menu > GARAGE > DEVICES tab to equip it.")
        if len(devices) == 0 and len(crafted) == 0:
            for rname, rdata in WORKSHOP_RECIPES.items():
                if rdata["type"].startswith("device_"):
                    can_craft = all(inv.get(m, 0) >= amt for m, amt in rdata["mats"].items())
                    if can_craft:
                        tips.append(f"You can craft {rname} ({rdata['desc']}). Go to Menu > RESEARCH > CRAFTING tab.")
                        break
        if copilot == "None":
            _cop_unlocked = sd.get("unlocked_copilots", ["None"])
            _real_cops = [c for c in _cop_unlocked if c != "None"]
            if _real_cops:
                tips.append(f"You have {_real_cops[0]} unlocked but not assigned. Go to Menu > GARAGE > CO-PILOT tab to recruit them.")
            elif dmg_taken > 5:
                tips.append("You're flying solo. Go to Menu > GARAGE > CO-PILOT tab to recruit a copilot for combat support.")
            else:
                tips.append("Recruit a copilot at Menu > GARAGE > CO-PILOT tab for extra firepower and abilities.")
        # --- Accuracy tip: only suggest Missile Pod if unlocked ---
        if accuracy < 30 and fired > 20:
            if 14 in unlocked and 14 not in loadout:
                tips.append(f"Your accuracy was only {accuracy}%. You own Missile Pod -- equip it at Menu > ARMORY. Homing missiles never miss.")
            elif 14 not in unlocked:
                tips.append(f"Your accuracy was only {accuracy}%. Homing weapons help. Defeat bosses to unlock guided missiles at Menu > ARMORY.")
        if len(synergies) == 0 and len(sd.get("unlocked_synergies", [])) > 0:
            tips.append("You have unlocked synergies but none are active. Go to Menu > RESEARCH > WEAPONS tab to activate them.")
        elif len(synergies) == 0:
            tips.append("Unlock synergies at Menu > RESEARCH > WEAPONS tab > COMBAT for powerful combos like Overclock (+20% fire rate).")
        elif len(synergies) < 3 and "Overclock" not in synergies:
            if "Overclock" in sd.get("unlocked_synergies", []):
                tips.append("You have Overclock unlocked but not active. Go to Menu > RESEARCH > WEAPONS tab to activate it for +20% fire rate.")
            else:
                tips.append("Overclock boosts ALL weapon fire rates by 20%. Unlock it at Menu > RESEARCH > WEAPONS tab > COMBAT.")
        if perm.get("thrift", 0) < 1 and wave > 3:
            tips.append("Running low on ammo? Go to Menu > SHOP > COMBAT tab to unlock Thrift -- enemies drop ammo on death.")
        last_boss = getattr(play_state, "last_boss_name", None)
        if last_boss and last_boss in BOSS_TYPES:
            bd = BOSS_TYPES[last_boss]
            armor = bd["armor"]
            if armor == "SHIELDED" and "ENERGY" not in weapon_types:
                _avail = _unlocked_of_type("ENERGY")
                if _avail:
                    _wn = WEAPONS[_avail[0]]["name"]
                    tips.append(f"{last_boss} has SHIELDED armor. Equip your {_wn} at Menu > ARMORY for 2x damage.")
                else:
                    tips.append(f"{last_boss} has SHIELDED armor. You need ENERGY weapons -- buy one at Menu > ARMORY.")
            elif armor == "ARMORED" and "EXPLOSIVE" not in weapon_types:
                _avail = _unlocked_of_type("EXPLOSIVE")
                if _avail:
                    _wn = WEAPONS[_avail[0]]["name"]
                    tips.append(f"{last_boss} has ARMORED plating. Equip your {_wn} at Menu > ARMORY for 2x damage.")
                else:
                    tips.append(f"{last_boss} has ARMORED plating. You need EXPLOSIVE weapons -- buy one at Menu > ARMORY.")
            elif armor == "SWARM":
                _avail = _unlocked_of_type("EXPLOSIVE")
                if _avail:
                    _wn = WEAPONS[_avail[0]]["name"]
                    tips.append(f"{last_boss} is SWARM type. Equip your {_wn} at Menu > ARMORY for 2x damage.")
                else:
                    tips.append(f"{last_boss} is SWARM type. EXPLOSIVE weapons deal 2x -- buy one at Menu > ARMORY.")
        evolved = sd.get("evolved_weapons", [])
        wlevels = sd.get("weapon_levels", {})
        for wid in loadout:
            _wlvl = wlevels.get(str(wid), 0)
            if wid not in evolved and _wlvl >= 5 and _wlvl < WEAPON_MAX_LEVEL:
                wn = WEAPONS.get(wid, {}).get("name", "weapon")
                tips.append(f"Your {wn} is Lv.{_wlvl}. Go to Menu > ARMORY to upgrade it to Lv.{WEAPON_MAX_LEVEL} for MK2 evolution with bonus stats.")
                break
        if not tips:
            for rname, rdata in WORKSHOP_RECIPES.items():
                if rname not in crafted:
                    can = all(inv.get(m, 0) >= amt for m, amt in rdata["mats"].items())
                    if can:
                        tips.append(f"You can craft {rname} ({rdata['desc']}). Go to Menu > RESEARCH > CRAFTING tab.")
                        break
        if not tips:
            fallback = ["Match ENERGY weapons to SHIELDED enemies for 2x damage. Check enemy types at Menu > LIBRARY.",
                        "EXPLOSIVE weapons shred ARMORED targets. Check what you own at Menu > ARMORY.",
                        "Craft devices for permanent ship upgrades. Go to Menu > RESEARCH > CRAFTING tab.",
                        "Upgrade Precision Core for +3% crit chance per level. Go to Menu > SHOP > COMBAT tab."]
            tips.append(fallback[wave % len(fallback)])
        return tips[0]

    def _perform_ascension(self):
        """Prestige: increment ascension level, reset consumable progress, keep unlocks."""
        sd = self.app.save_data
        sd["ascension_level"] = sd.get("ascension_level", 0) + 1
        # Reset: credits, checkpoint, supplies, active run modifiers
        sd["credits"] = 0
        sd["checkpoint_wave"] = 1
        sd["purchased_supplies"] = []
        sd["active_run_modifiers"] = []
        # Keep: unlocked weapons, weapon levels, chassis, copilots, research,
        #       crafted items, celestial materials, equipment, bosses defeated,
        #       run history, perm upgrades, scraps, data_cores, reputation
        self.app.save()
        self.app.change_state("MENU")

    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            self._hover = None
            if self._retry_rect and self._retry_rect.collidepoint(mx, my):
                self._hover = "RETRY"
            elif self._asc_eligible and self._ascension_rect.collidepoint(mx, my):
                self._hover = "ASCEND"
            else:
                for key, r in self._nav_rects.items():
                    if r.collidepoint(mx, my): self._hover = key; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            if self._retry_rect.collidepoint(mx, my):
                diff = self.app.save_data.get("difficulty", 1.0)
                cp = self.app.save_data.get("checkpoint_wave", 1)
                self.app.change_state("PLAYING", diff=diff, start_wave=cp); return
            if self._asc_eligible and self._ascension_rect.collidepoint(mx, my):
                self._perform_ascension(); return
            for key, r in self._nav_rects.items():
                if r.collidepoint(mx, my):
                    self.app.change_state(key); return
            return
        if event.type == pygame.KEYDOWN:
            diff = self.app.save_data.get("difficulty", 1.0)
            cp = self.app.save_data.get("checkpoint_wave", 1)
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU")
            elif event.key == pygame.K_g: self.app.change_state("GARAGE")
            elif event.key == pygame.K_r: self.app.change_state("RESEARCH_TREE")
            elif event.key == pygame.K_a and self._asc_eligible:
                self._perform_ascension()
            elif event.key == pygame.K_SPACE:
                self.app.change_state("PLAYING", diff=diff, start_wave=cp)

    def draw(self, screen):
        # Dark overlay (cached to avoid per-frame Surface allocation)
        if not hasattr(self, '_overlay_surf'):
            self._overlay_surf = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
        self._overlay_surf.fill((0, 0, 0, 180))
        screen.blit(self._overlay_surf, (0, 0))
        # Centered panel
        _pw = int(TL.W * 0.48); _ph = int(TL.H * 0.70)
        _px = (TL.W - _pw) // 2; _py = (TL.H - _ph) // 2
        t_draw_panel(screen, pygame.Rect(_px, _py, _pw, _ph), accent_color=CLR.RED, accent_side='top')
        # Title: MISSION FAILED
        _title_s = TF.TITLE_LG.render("MISSION FAILED", True, CLR.RED)
        screen.blit(_title_s, (_px + _pw // 2 - _title_s.get_width() // 2, _py + TL.PAD))
        pygame.draw.line(screen, CLR.RED, (_px + 30, _py + TL.PAD + 38), (_px + _pw - 30, _py + TL.PAD + 38), 1)
        # Gather stats
        _play_state = self.app.states["PLAYING"]
        _cs = getattr(_play_state, "cumulative_stats", {})
        _ws = getattr(_play_state, 'objective_stats', {})
        def _total(key): return _cs.get(key, 0) + _ws.get(key, 0)
        # Two-column layout
        _col_w = (_pw - 60) // 2
        _lx = _px + TL.PAD
        _rx = _px + _pw // 2 + TL.MICRO
        # --- Left column: Mission Report ---
        _ry_l = _py + TL.PAD + 48
        _ry_l = t_draw_section(screen, "MISSION REPORT", TF.BODY_XS, _lx, _ry_l, _col_w)
        # Game Theory: Show gambit multiplier (bonus already applied in enter())
        _core_stats = [
            ("Waves Survived", str(getattr(_play_state, 'current_wave', 0)), CLR.TEXT),
            ("Final Score", str(getattr(_play_state, 'score', 0)), CLR.CYAN),
            ("Scrap Secured", str(self.app.save_data['scraps']), SCRAP_COLOR),
            ("Data Cores", str(self.app.save_data['data_cores']), DATA_CORE_COLOR),
            ("Credits", str(self.app.save_data['credits']), AMMO_COLOR),
        ]
        if self._gambit_banked > 1.0:
            _core_stats.append(("Gambit Bonus", f"{self._gambit_banked:.1f}x (+{self._gambit_bonus}CR)", CLR.GOLD))
        _cp = self.app.save_data.get("checkpoint_wave", 1)
        if _cp > 1:
            _core_stats.append(("Checkpoint", f"Wave {_cp}", CLR.GOLD))
        for _label, _val, _col in _core_stats:
            _ry_l = t_stat_row(screen, _lx, _ry_l, _col_w, _label, _val, value_color=_col)
        # --- Right column: Combat Stats ---
        _ry_r = _py + TL.PAD + 48
        _ry_r = t_draw_section(screen, "COMBAT STATS", TF.BODY_XS, _rx, _ry_r, _col_w)
        _kills = _total("kills")
        _hits = _total("shots_hit"); _fired = _total("shots_fired")
        _accuracy = int(_hits / max(_fired, 1) * 100)
        _rep = self.app.save_data.get("reputation", 0)
        _rep_label = "GUARDIAN" if _rep >= 10 else ("OUTLAW" if _rep <= -10 else ("Hero" if _rep > 0 else ("Pirate" if _rep < 0 else "Neutral")))
        _rep_col = CLR.GREEN if _rep > 0 else (CLR.RED if _rep < 0 else CLR.TEXT)
        _combat_stats = [
            ("Enemies Killed", str(_kills), (255, 100, 100)),
            ("Shots Fired", str(_fired), CLR.TEXT),
            ("Accuracy", f"{_accuracy}%", CLR.GREEN if _accuracy > 50 else CLR.ORANGE),
            ("Max Combo", f"x{max(_cs.get('max_combo', 0), _ws.get('max_combo', 0))}", CLR.GOLD),
            ("Crits Landed", str(_total("crits")), (255, 255, 100)),
            ("Damage Taken", str(_total("damage_taken")), CLR.RED),
            ("Reputation", f"{_rep_label} ({_rep:+d})", _rep_col),
        ]
        for _label, _val, _col in _combat_stats:
            _ry_r = t_stat_row(screen, _rx, _ry_r, _col_w, _label, _val, value_color=_col)
        # --- Performance Rating ---
        _rating_y = max(_ry_l, _ry_r) + 8
        pygame.draw.line(screen, CLR.BORDER2, (_lx, _rating_y), (_px + _pw - TL.PAD, _rating_y))
        _wave = getattr(_play_state, 'current_wave', 0); _score = getattr(_play_state, 'score', 0)
        if _wave >= 25: _rank = "S"; _rank_col = CLR.GOLD
        elif _wave >= 15: _rank = "A"; _rank_col = CLR.GREEN
        elif _wave >= 10: _rank = "B"; _rank_col = CLR.BLUE
        elif _wave >= 5: _rank = "C"; _rank_col = CLR.TEXT
        else: _rank = "D"; _rank_col = CLR.RED
        # Rank badge (right side)
        t_draw_badge(screen, _rank, TF.TITLE_SM, _rank_col, _rank_col, _px + _pw - 80, _rating_y + 4)
        screen.blit(TF.BODY_XS.render("RANK", True, CLR.DIM), (_px + _pw - 80 - 40, _rating_y + 8))
        # --- Personal Bests ---
        _pb_y = _rating_y + 32
        pygame.draw.line(screen, CLR.BORDER2, (_lx, _pb_y), (_px + _pw - TL.PAD, _pb_y), 1)
        _pb_y = t_draw_section(screen, "PERSONAL BESTS", TF.BODY_XS, _lx, _pb_y + 4, _pw - TL.PAD * 2)
        _rh = self.app.save_data.get("run_history", {})
        _best_wave = _rh.get("best_wave", 0)
        _best_score = _rh.get("best_score", 0)
        _total_runs = _rh.get("total_runs", 0)
        _is_new_best = _wave >= _best_wave and _wave > 0
        _pb_items = [
            ("Best Wave", str(_best_wave), CLR.CYAN),
            ("Best Score", f"{_best_score:,}", CLR.BLUE),
            ("Total Runs", str(_total_runs), CLR.TEXT),
        ]
        _pbx = _lx
        _pb_col_w = (_pw - TL.PAD * 2) // 3
        for _plabel, _pval, _pcol in _pb_items:
            screen.blit(TF.BODY_XS.render(_plabel, True, CLR.DIM), (_pbx, _pb_y))
            _pval_font = TF.BODY_SM if TF.BODY_SM.size(_pval)[0] <= _pb_col_w - 8 else TF.BODY_XS
            screen.blit(_pval_font.render(_pval, True, _pcol), (_pbx, _pb_y + 16))
            _pbx += _pb_col_w
        if _is_new_best and _wave > 1:
            t_draw_badge(screen, "NEW BEST!", TF.BODY_XS, CLR.GOLD, CLR.GOLD, _px + _pw - 110, _pb_y)
        # --- Ship info line ---
        _ship_y = _pb_y + 38
        _chassis = self.app.save_data.get("current_chassis", "Standard")
        _copilot = self.app.save_data.get("current_copilot", "None")
        _sh_txt = f"Ship: {_chassis}  |  Co-Pilot: {_copilot}"
        _sh_font = TF.BODY_XS if TF.BODY_XS.size(_sh_txt)[0] <= _pw - TL.PAD * 2 else TF.BODY_MICRO
        screen.blit(_sh_font.render(_sh_txt, True, CLR.DIM), (_lx, _ship_y))
        # --- New Discovery notifications ---
        _new_disc = getattr(_play_state, "_new_discoveries", [])
        _disc_y = _ship_y + 18
        _content_bottom = _py + _ph - 64  # leave room for nav buttons
        if _new_disc:
            _disc_pulse = abs(math.sin(pygame.time.get_ticks() * 0.004)) * 0.3 + 0.7
            _disc_label_col = (int(255 * _disc_pulse), int(200 * _disc_pulse), int(50 * _disc_pulse))
            screen.blit(TF.BODY_XS.render("NEW DISCOVERY!", True, _disc_label_col), (_lx, _disc_y))
            _disc_y += 16
            _disc_names = ", ".join(_new_disc[:3])
            if len(_new_disc) > 3:
                _disc_names += f" +{len(_new_disc) - 3} more"
            # Font fallback chain for discovery names
            _disc_max_w = _pw - TL.PAD * 2
            if TF.BODY_XS.size(_disc_names)[0] <= _disc_max_w:
                _disc_name_font = TF.BODY_XS
            elif TF.BODY_MICRO.size(_disc_names)[0] <= _disc_max_w:
                _disc_name_font = TF.BODY_MICRO
            else:
                # Word-wrap at smallest font if still too wide
                _disc_wrap = self.app.ui.wrap_text(TF.BODY_MICRO, _disc_names, _disc_max_w)
                for _dw_line in _disc_wrap:
                    if _disc_y + 16 > _content_bottom:
                        break
                    screen.blit(TF.BODY_MICRO.render(_dw_line, True, CLR.GOLD), (_lx, _disc_y))
                    _disc_y += 16
                _disc_name_font = None  # already rendered via wrap
            if _disc_name_font:
                screen.blit(_disc_name_font.render(_disc_names, True, CLR.GOLD), (_lx, _disc_y))
                _disc_y += 16
            screen.blit(TF.BODY_MICRO.render("Check the SHOP for new items!", True, CLR.DIM), (_lx, _disc_y))
            _disc_y += 14
        # --- Contextual tip ---
        _tip = self._get_contextual_tip(_play_state)
        _tip_y = _disc_y + 4 if _new_disc else _ship_y + 20
        _tip_max_w = _pw - TL.PAD * 2
        _tip_txt = f"TIP: {_tip}"
        _tip_font = TF.BODY_XS
        _tip_lines = self.app.ui.wrap_text(_tip_font, _tip_txt, _tip_max_w)
        # If too many lines, shrink font
        if _tip_y + len(_tip_lines) * 17 > _content_bottom:
            _tip_font = TF.BODY_MICRO
            _tip_lines = self.app.ui.wrap_text(_tip_font, _tip_txt, _tip_max_w)
        _tip_line_h = _tip_font.get_height() + 1
        for _tli, _tl_txt in enumerate(_tip_lines):
            if _tip_y + _tli * _tip_line_h > _content_bottom:
                break
            screen.blit(_tip_font.render(_tl_txt, True, CLR.ORANGE), (_lx, _tip_y + _tli * _tip_line_h))
        # --- Ascension button (above nav bar when eligible) ---
        _asc_btn_h = 0
        if self._asc_eligible:
            _asc_pulse = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 0.3 + 0.7
            _asc_col = (int(CLR_ASCENSION[0] * _asc_pulse), int(CLR_ASCENSION[1] * _asc_pulse), int(CLR_ASCENSION[2] * _asc_pulse))
            _asc_next = self._asc_level + 1
            _asc_bonus = int(min(_asc_next * ASCENSION_DMG_BONUS, ASCENSION_DMG_CAP) * 100)
            _asc_txt = f"[A] ASCEND  Lv.{self._asc_level} -> Lv.{_asc_next}  (+{_asc_bonus}% DMG)"
            _asc_font = TF.BODY_XS
            _asc_s = _asc_font.render(_asc_txt, True, _asc_col)
            _asc_sub = TF.BODY_MICRO.render("Resets credits and checkpoint. Keeps unlocks and upgrades.", True, CLR.DIM)
            _asc_bw = max(_asc_s.get_width(), _asc_sub.get_width()) + 20
            _asc_bh = _asc_s.get_height() + _asc_sub.get_height() + 10
            _asc_bx = _px + (_pw - _asc_bw) // 2
            _asc_by = _py + _ph - 56 - _asc_bh - 12
            # Background
            pygame.draw.rect(screen, (40, 35, 10), (_asc_bx, _asc_by, _asc_bw, _asc_bh), 0, 4)
            pygame.draw.rect(screen, _asc_col, (_asc_bx, _asc_by, _asc_bw, _asc_bh), 1, 4)
            # Hover glow
            _is_asc_hov = getattr(self, '_hover', None) == "ASCEND"
            if _is_asc_hov:
                pygame.draw.rect(screen, (60, 50, 15), (_asc_bx + 1, _asc_by + 1, _asc_bw - 2, _asc_bh - 2), 0, 4)
            screen.blit(_asc_s, (_asc_bx + (_asc_bw - _asc_s.get_width()) // 2, _asc_by + 4))
            screen.blit(_asc_sub, (_asc_bx + (_asc_bw - _asc_sub.get_width()) // 2, _asc_by + 4 + _asc_s.get_height() + 2))
            self._ascension_rect = pygame.Rect(_asc_bx, _asc_by, _asc_bw, _asc_bh)
            _asc_btn_h = _asc_bh + 12
        else:
            self._ascension_rect = pygame.Rect(0, 0, 0, 0)
        # --- Quick-nav buttons ---
        _nav_y = _py + _ph - 56
        pygame.draw.line(screen, CLR.BORDER2, (_lx, _nav_y - 8), (_px + _pw - TL.PAD, _nav_y - 8), 1)
        _nav_items = [("[ESC] HUB", CLR.CYAN, "MENU"), ("[G] GARAGE", PLAYER_COLOR, "GARAGE"), ("[R] RESEARCH", CLR.PURPLE, "RESEARCH_TREE")]
        _nx = _lx
        self._nav_rects = {}
        for _nlabel, _ncol, _nstate in _nav_items:
            _is_hov = getattr(self, '_hover', None) == _nstate
            _dcol = CLR.TEXT if _is_hov else _ncol
            _ns = TF.BODY_XS.render(_nlabel, True, _dcol)
            self._nav_rects[_nstate] = pygame.Rect(_nx, _nav_y - 2, _ns.get_width(), _ns.get_height() + 4)
            if _is_hov:
                pygame.draw.rect(screen, (_ncol[0] // 5, _ncol[1] // 5, _ncol[2] // 5), (_nx - 4, _nav_y - 4, _ns.get_width() + 8, _ns.get_height() + 8), 0, 4)
                pygame.draw.rect(screen, _ncol, (_nx - 4, _nav_y - 4, _ns.get_width() + 8, _ns.get_height() + 8), 1, 4)
            screen.blit(_ns, (_nx, _nav_y))
            _nx += _ns.get_width() + 16
        # Retry hint (pulsing)
        _pulse = abs(math.sin(pygame.time.get_ticks() * 0.003))
        _retry_col = (int(CLR.GREEN[0] * _pulse), int(CLR.GREEN[1] * _pulse), int(CLR.GREEN[2] * _pulse))
        _retry_s = TF.BODY_MD.render("[SPACE] RETRY", True, _retry_col)
        _rx_pos = _px + _pw - TL.PAD - _retry_s.get_width()
        self._retry_rect = pygame.Rect(_rx_pos, _nav_y - 4, _retry_s.get_width(), _retry_s.get_height() + 4)
        screen.blit(_retry_s, (_rx_pos, _nav_y - 4))


# =====================================================================
#  VICTORY SCREEN
# =====================================================================

class VictoryState(State):
    def enter(self, **kwargs):
        self._overlay_surf = None

    def handle_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.app.change_state("MENU"); return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU")

    def draw(self, screen):
        # Dark overlay (cached)
        if self._overlay_surf is None:
            self._overlay_surf = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
            self._overlay_surf.fill((0, 0, 0, 180))
        screen.blit(self._overlay_surf, (0, 0))
        # Centered panel
        _pw = int(TL.W * 0.50); _ph = int(TL.H * 0.74)
        _px = (TL.W - _pw) // 2; _py = (TL.H - _ph) // 2
        t_draw_panel(screen, pygame.Rect(_px, _py, _pw, _ph), accent_color=CLR.GOLD, accent_side='top')
        # Pulsing gold title
        _pulse = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 0.4 + 0.6
        _gold = (int(CLR.GOLD[0] * _pulse), int(CLR.GOLD[1] * _pulse), int(CLR.GOLD[2] * _pulse))
        _title_s = TF.TITLE_LG.render("MISSION COMPLETE", True, _gold)
        screen.blit(_title_s, (_px + _pw // 2 - _title_s.get_width() // 2, _py + TL.PAD))
        pygame.draw.line(screen, _gold, (_px + 30, _py + TL.PAD + 40), (_px + _pw - 30, _py + TL.PAD + 40), 1)
        # Mode label
        _play_state = self.app.states["PLAYING"]
        _mode = self.app.save_data.get("game_mode", "campaign")
        _mode_label = "BOSS RUSH COMPLETE" if _mode == "boss_rush" else "CAMPAIGN COMPLETE"
        _mode_s = TF.BODY_MD.render(_mode_label, True, CLR.BLUE)
        screen.blit(_mode_s, (_px + _pw // 2 - _mode_s.get_width() // 2, _py + TL.PAD + 48))
        # Gather stats
        _cs = getattr(_play_state, "cumulative_stats", {})
        _ws = getattr(_play_state, 'objective_stats', {})
        def _total(key): return _cs.get(key, 0) + _ws.get(key, 0)
        # Two-column layout
        _col_w = (_pw - 60) // 2
        _lx = _px + TL.PAD
        _rx = _px + _pw // 2 + TL.MICRO
        # --- Left column: Mission Stats ---
        _ry_l = _py + TL.PAD + 76
        _ry_l = t_draw_section(screen, "MISSION STATS", TF.BODY_XS, _lx, _ry_l, _col_w)
        _core_stats = [
            ("Waves Cleared", str(getattr(_play_state, 'current_wave', 0)), CLR.GREEN),
            ("Final Score", str(getattr(_play_state, 'score', 0)), CLR.BLUE),
            ("Credits Earned", str(self.app.save_data.get('credits', 0)), AMMO_COLOR),
            ("Bosses Beaten", str(len(self.app.save_data.get('bosses_defeated', []))), CLR.GOLD),
            ("Scrap Total", str(self.app.save_data.get('scraps', 0)), SCRAP_COLOR),
            ("Data Cores", str(self.app.save_data.get('data_cores', 0)), DATA_CORE_COLOR),
        ]
        for _label, _val, _col in _core_stats:
            _ry_l = t_stat_row(screen, _lx, _ry_l, _col_w, _label, _val, value_color=_col)
        # --- Right column: Combat Record ---
        _ry_r = _py + TL.PAD + 76
        _ry_r = t_draw_section(screen, "COMBAT RECORD", TF.BODY_XS, _rx, _ry_r, _col_w)
        _kills = _total("kills")
        _hits = _total("shots_hit"); _fired = _total("shots_fired")
        _accuracy = int(_hits / max(_fired, 1) * 100)
        _combat_stats = [
            ("Enemies Killed", str(_kills), (255, 100, 100)),
            ("Accuracy", f"{_accuracy}%", CLR.GREEN if _accuracy > 50 else CLR.ORANGE),
            ("Max Combo", f"x{max(_cs.get('max_combo', 0), _ws.get('max_combo', 0))}", CLR.GOLD),
            ("Crits Landed", str(_total("crits")), (255, 255, 100)),
            ("Dash Kills", str(_total("dash_kills")), CLR.BLUE),
            ("Damage Taken", str(_total("damage_taken")), CLR.RED),
        ]
        for _label, _val, _col in _combat_stats:
            _ry_r = t_stat_row(screen, _rx, _ry_r, _col_w, _label, _val, value_color=_col)
        # --- S-Rank badge ---
        _rank_y = max(_ry_l, _ry_r) + 8
        pygame.draw.line(screen, _gold, (_lx, _rank_y), (_px + _pw - TL.PAD, _rank_y), 1)
        t_draw_badge(screen, "S", TF.TITLE_SM, CLR.GOLD, CLR.GOLD, _px + _pw - 70, _rank_y + 6)
        screen.blit(TF.BODY_SM.render("RANK", True, CLR.TEXT), (_px + _pw - 70 - 48, _rank_y + 12))
        # --- Ship & loadout info ---
        _info_y = _rank_y + 10
        _chassis = self.app.save_data.get("current_chassis", "Standard")
        _copilot = self.app.save_data.get("current_copilot", "None")
        _vs_txt = f"Ship: {_chassis}  |  Co-Pilot: {_copilot}"
        _vs_font = TF.BODY_XS if TF.BODY_XS.size(_vs_txt)[0] <= _pw - TL.PAD * 2 else TF.BODY_MICRO
        screen.blit(_vs_font.render(_vs_txt, True, CLR.DIM), (_lx, _info_y))
        # Evolved weapons count
        _evolved = len(self.app.save_data.get("evolved_weapons", []))
        _crafted = len(self.app.save_data.get("crafted_items", []))
        screen.blit(TF.BODY_XS.render(f"MK2 Weapons: {_evolved}  |  Devices Crafted: {_crafted}", True, CLR.DIM), (_lx, _info_y + 18))
        # --- New Discovery notifications ---
        _new_disc = getattr(_play_state, "_new_discoveries", [])
        _cong_offset = 44
        if _new_disc:
            _vd_y = _info_y + 36
            _vd_pulse = abs(math.sin(pygame.time.get_ticks() * 0.004)) * 0.3 + 0.7
            _vd_col = (int(255 * _vd_pulse), int(200 * _vd_pulse), int(50 * _vd_pulse))
            screen.blit(TF.BODY_XS.render("NEW DISCOVERY!", True, _vd_col), (_lx, _vd_y))
            _vd_names = ", ".join(_new_disc[:3])
            if len(_new_disc) > 3:
                _vd_names += f" +{len(_new_disc) - 3} more"
            _vd_font = TF.BODY_XS if TF.BODY_XS.size(_vd_names)[0] <= _pw - TL.PAD * 2 else TF.BODY_MICRO
            screen.blit(_vd_font.render(_vd_names, True, CLR.GOLD), (_lx, _vd_y + 16))
            _cong_offset = 72
        # --- Congrats section ---
        _cong_y = _info_y + _cong_offset
        _cong_s = TF.BODY_MD.render("YOU CONQUERED THE GALAXY!", True, _gold)
        screen.blit(_cong_s, (_px + _pw // 2 - _cong_s.get_width() // 2, _cong_y))
        _save_s = TF.BODY_SM.render("Your progress has been saved.", True, CLR.TEXT)
        screen.blit(_save_s, (_px + _pw // 2 - _save_s.get_width() // 2, _cong_y + 28))
        # --- Pulsing ESC hint ---
        _hint_pulse = abs(math.sin(pygame.time.get_ticks() * 0.004))
        _hc = (int(100 * _hint_pulse), int(255 * _hint_pulse), int(100 * _hint_pulse))
        _hint = TF.BODY_MD.render("PRESS ESC TO RETURN TO HUB", True, _hc)
        screen.blit(_hint, (_px + _pw // 2 - _hint.get_width() // 2, _py + _ph - 44))


