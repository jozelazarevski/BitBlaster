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
        # Overlay (alpha surface needed for modal dimming)
        _overlay = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
        _overlay.fill((0, 0, 0, 180))
        screen.blit(_overlay, (0, 0))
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
    def enter(self, **kwargs):
        self.cursor = [0.5, 1.0, 1.5].index(self.app.save_data.get("difficulty", 1.0))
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
                    diff_vals = [0.5, 1.0, 1.5]
                    self.app.save_data["difficulty"] = diff_vals[ci]; self.app.save_game()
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
            elif event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % 3
            elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % 3
            elif event.key == pygame.K_RETURN:
                diff_vals = [0.5, 1.0, 1.5]
                self.app.save_data["difficulty"] = diff_vals[self.cursor]; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_1: self.app.save_data["difficulty"] = 0.5; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_2: self.app.save_data["difficulty"] = 1.0; self.app.save_game(); self.app.change_state("MENU")
            elif event.key == pygame.K_3: self.app.save_data["difficulty"] = 1.5; self.app.save_game(); self.app.change_state("MENU")
    def draw(self, screen):
        sd = self.app.save_data
        diff = sd.get("difficulty", 1.0)

        # ── Resource bar + header (no tabs) ──
        t_res_bar(screen, sd)
        t_header(screen, "DIFFICULTY", CLR.CYAN)

        _cr = TL.content_rect()

        # ── Difficulty cards — centered, compact ──
        _card_h = 120
        _card_gap = TL.GAP
        _total_h = _card_h * 3 + _card_gap * 2
        _cards_top = _cr.y + (_cr.h - _total_h) // 2
        _card_w = min(_cr.w - TL.PAD * 2, 1400)
        _card_x = _cr.x + (_cr.w - _card_w) // 2

        _descs = {0.5: "Reduced enemy count and damage. Good for learning.",
                  1.0: "Standard combat intensity. The intended experience.",
                  1.5: "More enemies, more damage, less mercy."}
        _cards = [(0.5, "RECON (EASY)", CLR.GREEN),
                  (1.0, "STRIKE (NORMAL)", CLR.CYAN),
                  (1.5, "OVERKILL (HARD)", CLR.RED)]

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
            # Name — vertically centered in top half of card
            _ns = TF.TITLE_SM.render(_name, True, _draw_col)
            _name_y = _ry + _card_h // 2 - _ns.get_height() - 4
            screen.blit(_ns, (_card_r.x + 30, _name_y))

            # ACTIVE badge
            if _is_active:
                t_draw_badge(screen, "ACTIVE", TF.BODY_MICRO, _col, _col,
                             _card_r.right - 110, _name_y + 4)

            # Description — bottom half of card
            _desc_col = CLR.TEXT if _is_sel else CLR.DIM
            _desc_raw = _descs[d]
            _df = TF.BODY_SM if TF.BODY_SM.size(_desc_raw)[0] <= _card_w - 60 else TF.BODY_XS
            screen.blit(_df.render(_desc_raw, True, _desc_col), (_card_r.x + 30, _ry + _card_h // 2 + 4))

        self._footer_rects = t_footer(screen, [("UP/DN", "Select"), ("ENTER", "Confirm"), ("ESC", "Back")])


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


class MainMenuState(State):
    def enter(self, **kwargs):
        self.cursor = 9
        self.save_flash = 0
        self.reset_confirm = 0
        self._click_rects = {}  # cursor_idx -> Rect
        self._footer_rects = []
    def _max_items(self):
        cp = self.app.save_data.get("checkpoint_wave", 1)
        return 12 if cp > 1 else 11
    def handle_events(self, event):
        if event.type == pygame.KEYDOWN:
            diff = self.app.save_data.get("difficulty", 1.0)
            cp = self.app.save_data.get("checkpoint_wave", 1)
            max_i = self._max_items()
            if event.key == pygame.K_UP: self.cursor = (self.cursor - 1) % max_i
            elif event.key == pygame.K_DOWN: self.cursor = (self.cursor + 1) % max_i
            elif event.key == pygame.K_RETURN:
                actions = {0:"SHOP",1:"ARMORY",2:"GARAGE",3:"RESEARCH_TREE",4:"CAMPAIGN",5:"LIBRARY",6:"ROADMAP",7:"DIFFICULTY"}
                if self.cursor in actions:
                    self.app.change_state(actions[self.cursor])
                elif self.cursor == 8:
                    # Boss Rush — set mode and start
                    self.app.save_data["game_mode"] = "boss_rush"; self.app.save_game()
                    self.app.change_state("PLAYING", diff=diff, start_wave=1)
                elif self.cursor == 9:
                    self.app.save_data["game_mode"] = "campaign"; self.app.save_game()
                    self.app.change_state("PLAYING", diff=diff, start_wave=cp)
                elif self.cursor == 10 and cp > 1:
                    self.app.save_data["checkpoint_wave"] = 1; self.app.save_game()
                    self.app.save_data["game_mode"] = "campaign"; self.app.save_game()
                    self.app.change_state("PLAYING", diff=diff, start_wave=1)
                elif self.cursor == self._max_items() - 1:
                    self.app.change_state("QUIT_CONFIRM")
            elif event.key == pygame.K_s: self.app.change_state("SHOP")
            elif event.key == pygame.K_a: self.app.change_state("ARMORY")
            elif event.key == pygame.K_g: self.app.change_state("GARAGE")
            elif event.key == pygame.K_w: self.app.change_state("RESEARCH_TREE")
            elif event.key == pygame.K_c: self.app.change_state("CAMPAIGN")
            elif event.key == pygame.K_b: self.app.change_state("LIBRARY")
            elif event.key == pygame.K_r: self.app.change_state("ROADMAP")
            elif event.key == pygame.K_d: self.app.change_state("DIFFICULTY")
            elif event.key == pygame.K_SPACE:
                self.app.save_data["game_mode"] = "campaign"; self.app.save_game()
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
                               "TAB": pygame.K_TAB, "Q": pygame.K_q, "F11": pygame.K_F11}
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
        _dn = {0.5: "RECON", 1.0: "STRIKE", 1.5: "OVERKILL"}.get(diff, "CUSTOM")
        _dc = {0.5: CLR.GREEN, 1.0: CLR.CYAN, 1.5: CLR.RED}.get(diff, CLR.TEXT)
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
                        ("DIFFICULTY", _dc), ("BOSS RUSH", CLR.ORANGE)]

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
        _is_deploy_sel = cursor == 9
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
        self._click_rects[9] = _deploy_r

        # NEW GAME (only if checkpoint)
        if cp > 1:
            _new_y = _deploy_y + _btn_h + 10
            _is_new_sel = cursor == 10
            _new_r = pygame.Rect(_cx - 120, _new_y, 240, 36)
            if _is_new_sel:
                pygame.draw.rect(screen, CLR.mix(CLR.CYAN, 0.08), _new_r, border_radius=4)
                pygame.draw.rect(screen, CLR.CYAN, _new_r, 1, border_radius=4)
            _nc = CLR.CYAN if _is_new_sel else CLR.DIM
            _ns = TF.BODY_SM.render("NEW GAME", True, _nc)
            screen.blit(_ns, (_cx - _ns.get_width() // 2, _new_y + 8))
            self._click_rects[10] = _new_r
            _quit_y = _new_y + 46
            _quit_idx = 11
        else:
            _quit_y = _deploy_y + _btn_h + 18
            _quit_idx = 10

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
                          ("F9", "Load"), ("TAB", "Controls"), ("Q", "Quit"), ("F11", "Fullscreen")])


# =====================================================================
#  LIST + DETAIL SCREENS
# =====================================================================

class ShopState(State):
    SHIP_KEYS = ["health", "speed", "dash", "ammo", "magnet", "hardlight", "regen"]
    COMBAT_KEYS = ["scrapper", "thrift", "overcharge", "bargain", "credit_boost", "crit", "mat_find", "multi_drop"]
    def enter(self, **kwargs):
        self.cursor = 0; self.tab = 0; self.msg = ""; self.msg_timer = 0
        self._row_rects = {}; self._tab_rects = {}; self._footer_rects = []
    def _tab_keys(self):
        if self.tab == 0: return self.SHIP_KEYS
        elif self.tab == 1: return self.COMBAT_KEYS
        return []
    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            if self.tab in (0, 1):
                for ri, r in self._row_rects.items():
                    if r.collidepoint(mx, my): self.cursor = ri; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for ti, r in self._tab_rects.items():
                if r.collidepoint(mx, my):
                    self.tab = ti
                    if ti in (0, 1): self.cursor = min(self.cursor, len(self._tab_keys()) - 1)
                    else: self.cursor = 0
                    return
            if self.tab in (0, 1):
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
                self.tab = (self.tab + 1) % 3
                if self.tab in (0, 1): self.cursor = min(self.cursor, len(self._tab_keys()) - 1)
                else: self.cursor = 0
            elif event.key == pygame.K_LEFT:
                self.tab = (self.tab - 1) % 3
                if self.tab in (0, 1): self.cursor = min(self.cursor, len(self._tab_keys()) - 1)
                else: self.cursor = 0
            elif self.tab == 2:
                if event.key == pygame.K_RETURN:
                    cur_lvl = self.app.save_data.get("drone_level", 1)
                    if cur_lvl < DRONE_MAX_LEVEL:
                        cost = DRONE_LEVELS[cur_lvl + 1]["cost"]
                        if self.app.save_data["credits"] >= cost:
                            self.app.save_data["credits"] -= cost; self.app.save_data["drone_level"] = cur_lvl + 1
                            self.msg = f"DRONES UPGRADED to Lv.{cur_lvl+1}!"; self.msg_timer = 90; self.app.save_game()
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
    def draw(self, screen):
        ui = self.app.ui; L = ui.layout
        sd = self.app.save_data
        _credits = sd["credits"]

        # ── Resource bar + header with tabs ──
        t_res_bar(screen, sd)
        _tab_data = [("SHIP", CLR.BLUE), ("COMBAT", CLR.ORANGE), ("DRONES", CLR.GOLD)]
        t_header(screen, "UPGRADES SHOP", CLR.CYAN, _tab_data, self.tab)

        # Tab rects for mouse
        _hdr_y = TL.RES_BAR_H
        self._tab_rects = {}
        _tab_x = TL.MARGIN + TF.TITLE_LG.size("UPGRADES SHOP")[0] + TL.PAD * 3
        for _ti in range(3):
            _tw = TF.TITLE_XS.size(_tab_data[_ti][0])[0] + TL.PAD * 2
            self._tab_rects[_ti] = pygame.Rect(_tab_x, _hdr_y, _tw, TL.HDR_H)
            _tab_x += _tw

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
            _dl = sd.get("drone_level", 1)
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
            screen.blit(TF.BODY_MICRO.render(f"Level {_dl}/{DRONE_MAX_LEVEL}", True, CLR.TEXT), (_dp_r.x + TL.PAD, _sy))
            _sy += 24
            if _is_dc:
                screen.blit(TF.BODY_MICRO.render("Drone Commander BONUS", True, CLR.GOLD), (_dp_r.x + TL.PAD, _sy))
                _sy += 20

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
                _bt = f"UPGRADE  {_cost}cr" if _can_buy else f"NEED {_cost - _credits} MORE"
                _bs = TF.TITLE_XS.render(_bt, True, _btn_col)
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

        # Message popup
        if self.msg_timer > 0:
            self.msg_timer -= 1
            _mc = CLR.GREEN if ("UPGRADED" in self.msg or "PURCHASED" in self.msg) else CLR.RED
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
                if sel in self.app.save_data["unlocked_copilots"]: self.app.save_data[save_key] = sel
                elif self.app.save_data["credits"] >= COPILOTS[sel]["cost"]:
                    self.app.save_data["credits"] -= COPILOTS[sel]["cost"]
                    self.app.save_data["unlocked_copilots"].append(sel); self.app.save_data[save_key] = sel
            elif event.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5]:
                idx = event.key - pygame.K_1
                c_list = ["None", "Vex", "Mira", "Jax", "Kael"]; sel = c_list[idx]
                save_key = "current_copilot" if self.active_seat == 0 else "current_copilot_2"
                other_key = "current_copilot_2" if self.active_seat == 0 else "current_copilot"
                if sel != "None" and sel == self.app.save_data.get(other_key, "None"): return
                if sel in self.app.save_data["unlocked_copilots"]: self.app.save_data[save_key] = sel
                elif self.app.save_data["credits"] >= COPILOTS[sel]["cost"]:
                    self.app.save_data["credits"] -= COPILOTS[sel]["cost"]
                    self.app.save_data["unlocked_copilots"].append(sel); self.app.save_data[save_key] = sel
    def draw(self, screen):
        _wrap = self.app.ui.wrap_text  # only for word-wrap
        _max_seats = self._get_copilot_slots()
        _active_seat = self.active_seat
        _credits = self.app.save_data["credits"]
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
            "Kael": {"ability": "Boss Hunter", "detail": "Marks bosses for +50% damage. Reveals boss HP phase thresholds. Essential for boss rush.", "role": "HUNTER"}
        }
        _role_cols = {"DPS": CLR.RED, "SUPPORT": CLR.GREEN, "DEFENSE": CLR.CYAN, "HUNTER": CLR.ORANGE, "NONE": CLR.DIM}
        _c_list = ["None", "Vex", "Mira", "Jax", "Kael"]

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

        # ── Two-column layout ──
        _lw = int(_cr.w * 0.55)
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
        _row_h = max(90, min(120, _avail_h // 4))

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

            # Determine badge
            if _active:
                _badge_txt = "ACTIVE"; _badge_col = _data["color"]
            elif _in_other:
                _badge_txt = "SEAT " + ("2" if _active_seat == 0 else "1"); _badge_col = CLR.ORANGE
            elif _unlocked:
                _badge_txt = "OWNED"; _badge_col = CLR.GREEN
            else:
                _badge_txt = f"{_data['cost']}cr"
                _badge_col = CLR.GOLD if _credits >= _data["cost"] else CLR.RED

            _name_col = CLR.TEXT if _is_sel else (CLR.TEXT if _unlocked else CLR.DIM)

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

            # Number badge
            _num_col = _data["color"] if _is_sel else CLR.BORDER2
            pygame.draw.rect(screen, _num_col, (_lx + 14, _y + 8, 32, _row_h - 20), 0, 4)
            _ns = TF.TITLE_SM.render(str(_idx + 1), True, CLR.BG if _is_sel else CLR.DIM)
            screen.blit(_ns, (_lx + 22, _y + (_row_h - 4) // 2 - _ns.get_height() // 2))

            # Role badge
            t_draw_badge(screen, _role, TF.BODY_MICRO, _rc, _rc, _lx + 52, _y + 8)

            # Name
            _role_bw = TF.BODY_MICRO.size(_role)[0] + TL.PAD * 2
            _name_x = _lx + 52 + _role_bw + 4
            _name_max = _lx + _lw - _name_x - 110
            _name_font = TF.BODY_MD if TF.BODY_MD.size(_name)[0] <= _name_max else TF.BODY_SM
            screen.blit(_name_font.render(_name, True, _name_col), (_name_x, _y + 6))

            # Description (wrapped, 2 lines)
            _dc = CLR.TEXT if _is_sel else CLR.DIM
            _desc_lines = _wrap(TF.BODY_XS, _data["desc"], _lw - 130)
            for _di, _dtxt in enumerate(_desc_lines[:2]):
                screen.blit(TF.BODY_XS.render(_dtxt, True, _dc), (_lx + 52, _y + 30 + _di * 20))

            # Ability name
            _ab_name = _ability_details.get(_name, {}).get("ability", "")
            _ab_col = _data["color"] if _is_sel else CLR.mix(_data["color"], 0.6)
            _ab_txt = f"Ability: {_ab_name}"
            _ab_font = TF.BODY_XS if TF.BODY_XS.size(_ab_txt)[0] <= _lw - 130 else TF.BODY_MICRO
            screen.blit(_ab_font.render(_ab_txt, True, _ab_col), (_lx + 52, _y + _row_h - 26))

            # Status badge (right side)
            t_draw_badge(screen, _badge_txt, TF.BODY_MICRO, _badge_col, _badge_col, _lx + _lw - 110, _y + 8)

            # Sprite preview
            _sprite = get_sprite("copilot", _name)
            if _sprite:
                _sz = min(_row_h - 20, 56)
                _preview = pygame.transform.scale(_sprite, (_sz, _sz))
                screen.blit(_preview, (_lx + _lw - 64, _y + _row_h // 2 - _sz // 2))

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

        # Header with name + status
        _sy = _dp_r.y + TL.PAD
        _status_txt = "ASSIGNED" if _sel_active else ("AVAILABLE" if _sel_unlocked else "LOCKED")
        _status_col = _sel_data["color"] if _sel_active else (CLR.GREEN if _sel_unlocked else CLR.RED)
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
        if _sel_name == "None":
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
        if sd["scraps"] < item["scrap"] or sd["data_cores"] < item["cores"]: return False, "POOR"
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
                    self.app.save_data.setdefault("researched_items", []).append(sel)
                    self.msg = f"RESEARCHED: {sel}!"
                    self.msg_timer = 150; self.app.save_game()
                elif reason == "LOCKED":
                    prereq = RESEARCH_LAB[keys[self.cursor]]["prereq"]
                    self.msg = f"REQUIRES: {prereq}"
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
            elif _reason == "LOCKED":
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
                               else (CLR.TEXT if _reason != "LOCKED"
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
            elif _reason == "LOCKED":
                t_draw_badge(screen, "LOCKED", TF.BODY_MICRO, CLR.RED,
                             CLR.RED,
                             _ir.right - TF.BODY_MICRO.size("LOCKED")[0] - 36,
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
                                   else "NEED RESOURCES")))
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
        _sy += TL.GAP

        # ── Action button ──
        _btn_r = pygame.Rect(_dp_r.x + TL.PAD, _sy,
                              _dp_r.w - TL.PAD * 2, 48)
        self._action_rect = _btn_r if (_can and not _done) else None
        if not _done:
            if _reason == "LOCKED":
                _btn_txt = f"REQUIRES: {_item['prereq']}"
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
    TAB_NAMES = ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL", "EQUIPMENT", "SUPPLY"]
    TAB_COLORS = [KINETIC_COLOR, ENERGY_COLOR, EXPLOSIVE_COLOR, ELEMENTAL_COLOR, CLR.BLUE, CLR.GREEN]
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
                    if self.app.save_data["credits"] >= cost:
                        self.app.save_data["credits"] -= cost
                        self.app.save_data["unlocked_weapons"].append(w_id)
                        self.msg = f"PURCHASED: {WEAPONS[w_id]['name']}!"; self.msg_timer = 90
                        self.app.save_game()
                    else:
                        self.msg = f"NEED {cost} credits (have {self.app.save_data['credits']})"; self.msg_timer = 90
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

        # Tab rects for mouse
        _hdr_y = TL.RES_BAR_H
        self._tab_rects.clear()
        _tab_x = TL.MARGIN + TF.TITLE_LG.size("ARMORY")[0] + TL.PAD * 3
        for _ti in range(len(self.TAB_NAMES)):
            _tw = TF.TITLE_XS.size(self.TAB_NAMES[_ti])[0] + TL.PAD * 2
            self._tab_rects[_ti] = pygame.Rect(_tab_x, _hdr_y, _tw, TL.HDR_H)
            _tab_x += _tw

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

                # Weapon animation preview (compact)
                _anim_fn = WEAPON_ANIM_FNS.get(_w_id)
                if _anim_fn:
                    _anim_w = int(_dp_cw * 0.45)
                    _anim_h = int(_anim_w * 0.48)
                    _anim_r = pygame.Rect(_dp_r.x + TL.PAD, _ry, _anim_w, _anim_h)
                    _ab_sz = (_anim_r.w, _anim_r.h)
                    if self._anim_bg_cache is None or self._anim_bg_size != _ab_sz:
                        self._anim_bg_cache = pygame.Surface(_ab_sz, pygame.SRCALPHA)
                        self._anim_bg_cache.fill((3, 5, 10, 220))
                        self._anim_bg_size = _ab_sz
                    screen.blit(self._anim_bg_cache, _anim_r.topleft)
                    pygame.draw.rect(screen, CLR.BORDER2, _anim_r, 1)
                    _bsz = 8
                    for _pts in [
                        [(_anim_r.x, _anim_r.y + _bsz), (_anim_r.x, _anim_r.y), (_anim_r.x + _bsz, _anim_r.y)],
                        [(_anim_r.right - _bsz, _anim_r.y), (_anim_r.right, _anim_r.y), (_anim_r.right, _anim_r.y + _bsz)],
                        [(_anim_r.x, _anim_r.bottom - _bsz), (_anim_r.x, _anim_r.bottom), (_anim_r.x + _bsz, _anim_r.bottom)],
                        [(_anim_r.right - _bsz, _anim_r.bottom), (_anim_r.right, _anim_r.bottom), (_anim_r.right, _anim_r.bottom - _bsz)],
                    ]:
                        pygame.draw.lines(screen, _tc, False, _pts, 1)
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

        # ── Message popup (centered on screen) ──
        if self.msg_timer > 0:
            self.msg_timer -= 1
            if "PURCHASED" in self.msg or "UPGRADED" in self.msg:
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
        if name in self.app.save_data["crafted_items"]: return
        inv = self.app.save_data["celestial_inventory"]
        if not all(inv.get(mat,0) >= qty for mat,qty in recipe["mats"].items()):
            needs = [f"{qty - inv.get(mat,0)} {mat}" for mat, qty in recipe["mats"].items() if inv.get(mat,0) < qty]
            self.msg = f"NEED: {', '.join(needs)}" if needs else "INSUFFICIENT MATERIALS"
            self.msg_timer = 60; return
        for mat,qty in recipe["mats"].items(): inv[mat] = inv.get(mat,0) - qty
        self.app.save_data["crafted_items"].append(name)
        if recipe["type"] == "weapon" and "unlock_weapon" in recipe:
            w_id = recipe["unlock_weapon"]
            if w_id not in self.app.save_data["unlocked_weapons"]: self.app.save_data["unlocked_weapons"].append(w_id)
        elif recipe["type"] == "blueprint":
            if "Overclock" not in self.app.save_data["unlocked_synergies"]: self.app.save_data["unlocked_synergies"].append("Overclock")
        self.msg = f"CRAFTED: {name}!"; self.msg_timer = 90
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
        # Compute tab click rects (matches t_header tab positions)
        _hdr_y = TL.RES_BAR_H
        _title_w = TF.TITLE_LG.size("STELLAR WORKSHOP")[0]
        _htab_x = TL.MARGIN + _title_w + TL.PAD * 3
        self._tab_rects.clear()
        for _ti, (_tn, _tc2) in enumerate(_tab_data):
            _tw = TF.TITLE_XS.size(_tn)[0]
            _th = TF.TITLE_XS.get_height()
            self._tab_rects[_ti] = pygame.Rect(_htab_x, _hdr_y, _tw + TL.PAD, TL.HDR_H)
            _htab_x += _tw + TL.PAD * 2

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
            _can_craft = all(_inv.get(_m, 0) >= _q for _m, _q in _recipe["mats"].items())
            if _can_craft:
                _btn_col = CLR.GREEN
                _btn_txt = "ENTER  CRAFT"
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
                        if sel in self.app.save_data["unlocked_chassis"]:
                            self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
                        elif self.app.save_data["credits"] >= CHASSIS[sel]["cost"]:
                            self.app.save_data["credits"] -= CHASSIS[sel]["cost"]; self.app.save_data["unlocked_chassis"].append(sel)
                            self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
                    elif event.key == pygame.K_u:
                        sel = list(CHASSIS.keys())[self.cursor]
                        if sel not in self.app.save_data["unlocked_chassis"]:
                            self.msg = "NOT OWNED"; self.msg_timer = 60; return
                        sd = self.app.save_data
                        cur_lvl = sd.get("chassis_levels", {}).get(sel, 1)
                        if cur_lvl >= CHASSIS_MAX_LEVEL:
                            self.msg = "MAX LEVEL"; self.msg_timer = 60; return
                        cost = CHASSIS_UPGRADE_COSTS[cur_lvl + 1]
                        mat_name = CHASSIS_MATERIAL.get(sel, "Neutronium")
                        if (sd["scraps"] >= cost["scraps"] and sd["data_cores"] >= cost["data_cores"] and
                            sd.get("celestial_inventory", {}).get(mat_name, 0) >= cost["mats"] and
                            sd.get("lost_elements", 0) >= cost["lost_elements"]):
                            sd["scraps"] -= cost["scraps"]; sd["data_cores"] -= cost["data_cores"]
                            sd["celestial_inventory"][mat_name] -= cost["mats"]
                            sd["lost_elements"] = sd.get("lost_elements", 0) - cost["lost_elements"]
                            sd.setdefault("chassis_levels", {})[sel] = cur_lvl + 1
                            self.msg = f"UPGRADED TO Lv.{cur_lvl + 1}!"; self.msg_timer = 90
                        else:
                            needs = []
                            ds = cost["scraps"] - sd["scraps"]
                            if ds > 0: needs.append(f"{ds} Scraps")
                            dd = cost["data_cores"] - sd["data_cores"]
                            if dd > 0: needs.append(f"{dd} Data Cores")
                            mat_name = CHASSIS_MATERIAL.get(sel, "Neutronium")
                            dm = cost["mats"] - sd.get("celestial_inventory", {}).get(mat_name, 0)
                            if dm > 0: needs.append(f"{dm} {mat_name}")
                            dl = cost["lost_elements"] - sd.get("lost_elements", 0)
                            if dl > 0: needs.append(f"{dl} Lost Elements")
                            self.msg = f"NEED: {', '.join(needs)}" if needs else "INSUFFICIENT RESOURCES"; self.msg_timer = 90
                    elif event.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6,pygame.K_7,pygame.K_8,pygame.K_9,pygame.K_0]:
                        key_offset = event.key - pygame.K_1 if event.key != pygame.K_0 else 9
                        chassis_list = list(CHASSIS.keys())
                        if 0 <= key_offset < len(chassis_list):
                            sel = chassis_list[key_offset]
                            boss_req = BOSS_LOCKED_CHASSIS.get(sel)
                            if boss_req and boss_req not in self.app.save_data.get("bosses_defeated", []): return
                            if sel in self.app.save_data["unlocked_chassis"]:
                                self.app.save_data["current_chassis"] = sel; self._validate_loadout(sel)
                            elif self.app.save_data["credits"] >= CHASSIS[sel]["cost"]:
                                self.app.save_data["credits"] -= CHASSIS[sel]["cost"]; self.app.save_data["unlocked_chassis"].append(sel)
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
        # Store tab rects for mouse
        _hdr_y = TL.RES_BAR_H
        _tab_x = TL.MARGIN + TF.TITLE_LG.size("SHIP GARAGE")[0] + TL.PAD * 3
        self._tab_rects = {}
        for _ti in range(len(self.TAB_DEFS)):
            _tw = TF.TITLE_XS.size(self.TAB_DEFS[_ti][0])[0] + TL.PAD * 2
            self._tab_rects[_ti] = pygame.Rect(_tab_x, _hdr_y, _tw, TL.HDR_H)
            _tab_x += _tw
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

            # Status badge (right side, vertically centered)
            badge_by = mid_y - 8
            if is_locked:
                _bw = TF.BODY_MICRO.size("LOCKED")[0] + 16
                t_draw_badge(screen, "LOCKED", TF.BODY_MICRO, CLR.RED, CLR.RED, lx + lw - 6 - _bw, badge_by)
            elif is_active:
                _bw = TF.BODY_MICRO.size("ACTIVE")[0] + 16
                t_draw_badge(screen, "ACTIVE", TF.BODY_MICRO, CLR.GREEN, CLR.GREEN, lx + lw - 6 - _bw, badge_by)
            elif not is_owned:
                cost_txt = f"{data['cost']}cr"
                can_buy = sd["credits"] >= data["cost"]
                bc = CLR.GOLD if can_buy else CLR.RED
                _bw = TF.BODY_MICRO.size(cost_txt)[0] + 16
                t_draw_badge(screen, cost_txt, TF.BODY_MICRO, bc, bc, lx + lw - 6 - _bw, badge_by)

        # --- CENTER COLUMN: preview ---
        t_draw_panel(screen, pygame.Rect(cx, top_y, cw, area_h), accent_color=CLR.BORDER2, accent_side='top')
        # Dark preview background
        pygame.draw.rect(screen, (8, 10, 16), (cx + 4, top_y + 4, cw - 8, area_h - 8), 0, 4)

        sel_name = chassis_list[self.cursor]
        sel_data = CHASSIS[sel_name]
        sel_color = sel_data["color"]
        sel_lvl = levels.get(sel_name, 1)

        preview_cx = cx + cw // 2
        preview_cy = top_y + area_h // 2
        t = pygame.time.get_ticks() / 1000.0

        # Animated engine glow (matching gameplay style)
        gc = sel_color
        glow_r = min(cw, area_h) // 4
        glow_surf = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        pulse = 0.6 + 0.4 * abs(math.sin(t * 2.0))
        for r in range(glow_r, 2, -3):
            a = int(80 * pulse * ((1.0 - r / glow_r) ** 1.5))
            pygame.draw.circle(glow_surf, (gc[0], gc[1], gc[2], a), (glow_r, glow_r), r)
        screen.blit(glow_surf, (preview_cx - glow_r, preview_cy - glow_r + 20))

        # Ship sprite — HD level-aware, facing UP
        target_sz = min(cw - 40, area_h // 2)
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
        for dl_txt in desc_lines[:5]:
            screen.blit(TF.BODY_SM.render(dl_txt, True, CLR.DIM), (cx + 14, desc_y))
            desc_y += TF.BODY_SM.get_height() + 3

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
                seg_s = pygame.Surface((seg_w, seg_h), pygame.SRCALPHA)
                pygame.draw.rect(seg_s, empty_c + (230,), (0, 0, seg_w, seg_h), 0, seg_r)
                screen.blit(seg_s, (sx, ry))
                pygame.draw.rect(screen, border_c, (sx, ry, seg_w, seg_h), 1, seg_r)

                if is_filled:
                    # Full segment: brightness fades from left (bright) to right (dimmer)
                    grad = 1.0 - (si / n_segments) * 0.45
                    fill_c = (max(0, min(255, int(sc[0] * grad))),
                              max(0, min(255, int(sc[1] * grad))),
                              max(0, min(255, int(sc[2] * grad))))
                    fill_s = pygame.Surface((seg_w, seg_h), pygame.SRCALPHA)
                    pygame.draw.rect(fill_s, fill_c + (240,), (0, 0, seg_w, seg_h), 0, seg_r)
                    screen.blit(fill_s, (sx, ry))
                    # Bright border on filled
                    pygame.draw.rect(screen, fill_c, (sx, ry, seg_w, seg_h), 1, seg_r)
                    # Subtle inner highlight (top half lighter)
                    hl_s = pygame.Surface((seg_w - 2, seg_h // 2 - 1), pygame.SRCALPHA)
                    hl_s.fill((255, 255, 255, 18 + int(12 * math.sin(t * 2.5 + si * 0.4))))
                    screen.blit(hl_s, (sx + 1, ry + 1))
                elif seg_fill > 0:
                    # Partial fill (edge segment)
                    fw = max(2, int(seg_w * seg_fill))
                    edge_c = (max(0, min(255, int(sc[0] * 0.7))),
                              max(0, min(255, int(sc[1] * 0.7))),
                              max(0, min(255, int(sc[2] * 0.7))))
                    clip_s = pygame.Surface((fw, seg_h), pygame.SRCALPHA)
                    pygame.draw.rect(clip_s, edge_c + (200,), (0, 0, seg_w, seg_h), 0, seg_r)
                    screen.blit(clip_s, (sx, ry))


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
            # Slot row
            panel_s = pygame.Surface((rw - 32, slot_h_eq), pygame.SRCALPHA)
            pygame.draw.rect(panel_s, bg + (220 if not is_disabled else 140,), (0, 0, rw - 32, slot_h_eq), 0, 2)
            screen.blit(panel_s, (rx + 16, ey))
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
                        hl = pygame.Surface((item_w, rh), pygame.SRCALPHA)
                        hl.fill((eslot["color"][0] // 4, eslot["color"][1] // 4, eslot["color"][2] // 4, 180))
                        screen.blit(hl, (rx + 21, iy))
                        pygame.draw.rect(screen, (0, 210, 255), (rx + 21, iy, item_w, rh), 1, 3)
                    elif is_eq:
                        eq_s = pygame.Surface((item_w, rh), pygame.SRCALPHA)
                        eq_s.fill((40, 180, 100, 25))
                        screen.blit(eq_s, (rx + 21, iy))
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
                    # Dynamic height: header(24) + anim preview + lines + padding
                    _tip_has_anim = (eslot["type"] == "weapon" and hovered_item["id"] in WEAPONS
                                     and WEAPON_ANIM_FNS.get(hovered_item["id"]))
                    _tip_anim_h = int((dd_w - 12) * 0.38) if _tip_has_anim else 0
                    tip_h = 28 + _tip_anim_h + len(tip_lines) * line_h + 6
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
                        # Weapon animation preview in tooltip
                        cy = tip_y + 28
                        if _tip_has_anim:
                            _tip_ar = pygame.Rect(rx + 24, cy, dd_w - 12, _tip_anim_h)
                            _tip_abg = pygame.Surface((_tip_ar.w, _tip_ar.h), pygame.SRCALPHA)
                            _tip_abg.fill((3, 5, 10, 200))
                            screen.blit(_tip_abg, _tip_ar.topleft)
                            pygame.draw.rect(screen, (22, 30, 44), _tip_ar, 1)
                            _tip_at = pygame.time.get_ticks() / 1000.0
                            WEAPON_ANIM_FNS[hovered_item["id"]](screen, _tip_ar, _tip_at)
                            cy = _tip_ar.bottom + 4
                        # Content lines
                        for _, ltxt, lcol in tip_lines:
                            screen.blit(TF.BODY_XS.render(ltxt, True, lcol), (rx + 26, cy))
                            cy += line_h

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
            "Kael": {"ability": "Boss Hunter", "detail": "Marks bosses for +50% damage. Reveals boss HP phase thresholds. Essential for boss rush.", "role": "HUNTER"}
        }
        role_cols = {"DPS": CLR.RED, "SUPPORT": CLR.GREEN, "DEFENSE": CLR.CYAN, "HUNTER": EXPLOSIVE_COLOR, "NONE": CLR.DIM}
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
        row_h = max(60, min(90, avail_h // max(n, 1)))
        # Right-reserved area: badge(90) + sprite(56) — keep text clear of these
        _right_reserved = 110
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
            # Determine badge
            if active:
                badge_txt = "ACTIVE"; badge_col = data["color"]
            elif in_other:
                badge_txt = "SEAT " + ("2" if active_seat == 0 else "1"); badge_col = CLR.ORANGE
            elif unlocked:
                badge_txt = "OWNED"; badge_col = CLR.GREEN
            else:
                badge_txt = f"{data.get('cost', 0)}cr"
                badge_col = CLR.GOLD if credits >= data.get("cost", 0) else CLR.RED
            name_col = CLR.TEXT if is_sel else (CLR.TEXT if unlocked else CLR.DIM)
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
            # Role badge
            if name != "None":
                t_draw_badge(screen, role, TF.BODY_XS, rc, rc, lx + 42, y + 4)
                name_x = lx + 42 + TF.BODY_XS.size(role)[0] + 22
            else:
                name_x = lx + 42
            # Name
            screen.blit(TF.BODY_MD.render(name if name != "None" else "SOLO MODE", True, name_col), (name_x, y + 2))
            # Description (wrapped — respect right-reserved area for badges/sprites)
            dc_col = CLR.TEXT if is_sel else CLR.DIM
            desc_lines = ui.wrap_text(TF.BODY_XS, data["desc"], _text_max_w)
            for di, dtxt in enumerate(desc_lines[:2]):
                screen.blit(TF.BODY_XS.render(dtxt, True, dc_col), (lx + _text_start, y + 24 + di * 16))
            # Ability name — use _text_max_w to avoid badge overlap
            if name != "None":
                ab_name = ability_details.get(name, {}).get("ability", "")
                ab_col = data["color"] if is_sel else (int(data["color"][0]*0.5), int(data["color"][1]*0.5), int(data["color"][2]*0.5))
                _ca_txt = f"Ability: {ab_name}"
                _ca_s = _ca_ab_font.render(_ca_txt, True, ab_col)
                if _ca_s.get_width() > _text_max_w:
                    _ca_s = TF.BODY_MICRO.render(_ca_txt, True, ab_col)
                screen.blit(_ca_s, (lx + _text_start, y + row_h - 22))
            # Status badge (right side)
            t_draw_badge(screen, badge_txt, TF.BODY_XS, badge_col, badge_col, lx + lw - 90, y + 4)
            # Sprite preview
            if name != "None":
                sprite = get_sprite("copilot", name)
                if sprite:
                    sz = min(row_h - 16, 48)
                    preview = pygame.transform.scale(sprite, (sz, sz))
                    screen.blit(preview, (lx + lw - 56, y + row_h // 2 - sz // 2))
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
        # Header with status
        status_txt = "ASSIGNED" if sel_active else ("AVAILABLE" if sel_unlocked else "LOCKED")
        status_col = sel_data["color"] if sel_active else (CLR.GREEN if sel_unlocked else CLR.RED)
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
        if sel_name == "None":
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
        # Tab rects for mouse hit testing
        _n = len(self.TAB_DEFS)
        _tab_gap = 4
        _tab_w = (_cr.w - _tab_gap * (_n - 1)) // _n
        _hdr_y = TL.RES_BAR_H
        self._lib_tab_rects = {i: pygame.Rect(_cr.x + i * (_tab_w + _tab_gap), _hdr_y, _tab_w, TL.HDR_H) for i in range(_n)}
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

            # Description
            screen.blit(_cd_list_font.render(_data.get("desc", ""), True, CLR.TEXT), (cx + 12, _y + 54))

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
        _c_list = ["None", "Vex", "Mira", "Jax", "Kael"]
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
            _owned = _name in self.app.save_data["unlocked_copilots"]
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

            # Description
            screen.blit(_cp_list_font.render(_data["desc"], True, CLR.TEXT if _owned else CLR.DIM), (cx + 12, _y + 36))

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

        # Tab hit rects (inside header bar)
        _hdr_y = TL.RES_BAR_H
        _cn = len(_camp_tabs); _cgap = 4; _ctw = (_cr.w - _cgap * (_cn - 1)) // _cn
        self._camp_tab_rects = {i: pygame.Rect(_cr.x + i * (_ctw + _cgap), _hdr_y + 2, _ctw, TL.HDR_H - 4) for i in range(_cn)}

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
        _DIFF_NAMES = {0.5: "RECON", 1.0: "STRIKE", 1.5: "OVERKILL"}
        _DIFF_COLORS = {0.5: (50, 255, 50), 1.0: (50, 255, 255), 1.5: (255, 50, 50)}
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
            _overlay = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
            _overlay.fill((0, 0, 0, 180))
            screen.blit(_overlay, (0, 0))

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
        self._hover = None

    def _get_contextual_tip(self, play_state):
        sd = self.app.save_data
        cs = getattr(play_state, "cumulative_stats", {})
        ws = play_state.objective_stats
        wave = play_state.current_wave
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
        tips = []
        weapon_types = set()
        for wid in loadout:
            w = WEAPONS.get(wid)
            if w: weapon_types.add(w["type"])
        chassis_wid = CHASSIS_WEAPONS.get(sd.get("current_chassis", "Standard"), 1)
        cw = WEAPONS.get(chassis_wid)
        if cw: weapon_types.add(cw["type"])
        if wave >= 6 and "ENERGY" not in weapon_types:
            tips.append("You had no ENERGY weapons vs SHIELDED enemies. Equip a Tesla Coil or Phase Laser to deal 2x damage.")
        if wave >= 11 and "EXPLOSIVE" not in weapon_types:
            tips.append("ARMORED enemies resist everything except EXPLOSIVE. Get a Missile Pod or Gravity Bomb.")
        if dmg_taken > 8 and hull_lvl < 5:
            tips.append(f"Your Titanium Hull is only Lv.{hull_lvl}. Upgrade it in the SHOP for +1 max HP per level.")
        if dmg_taken > 5 and perm.get("hardlight", 0) < 1:
            tips.append("Hardlight Plate blocks 1 hit per wave for free. Unlock it in the SHOP to survive longer.")
        if dmg_taken > 10 and "Reactive Armor" not in devices:
            nt = inv.get("Neutronium", 0); se = inv.get("Solar Ember", 0)
            if nt >= 4 and se >= 2 and "Reactive Armor" not in crafted:
                tips.append("You have enough Neutronium and Solar Ember to craft Reactive Armor. It reflects 25% damage back!")
        if len(devices) == 0 and len(crafted) > 0:
            device_names = [n for n in crafted if n in DEVICE_ITEMS]
            if device_names:
                tips.append(f"You've crafted {device_names[0]} but haven't equipped it! Equip devices in the GARAGE (DEVICES tab).")
        if len(devices) == 0 and len(crafted) == 0:
            for rname, rdata in WORKSHOP_RECIPES.items():
                if rdata["type"].startswith("device_"):
                    can_craft = all(inv.get(m, 0) >= amt for m, amt in rdata["mats"].items())
                    if can_craft:
                        tips.append(f"You can craft {rname} in RESEARCH -- {rdata['desc']}")
                        break
        if copilot == "None":
            if dmg_taken > 5:
                tips.append("You're flying solo. Recruit Jax -- his deflector shield blocks incoming bullets.")
            else:
                tips.append("Recruit a copilot! Vex auto-targets priority enemies, Mira doubles scrap drops.")
        if accuracy < 30 and fired > 20:
            if 14 not in loadout:
                tips.append(f"Your accuracy was only {accuracy}%. Try Missile Pod -- its homing missiles never miss.")
        if len(synergies) == 0:
            tips.append("You have no synergies active! Unlock Overclock (+20% fire rate) or Heavy Caliber (+50% dmg) in RESEARCH.")
        elif len(synergies) < 3 and "Overclock" not in synergies:
            tips.append("Overclock boosts ALL weapon fire rates by 20%. Unlock it in RESEARCH for 200 scraps.")
        if perm.get("thrift", 0) < 1 and wave > 3:
            tips.append("Running low on ammo? Upgrade Thrift in the SHOP so enemies drop ammo on death.")
        last_boss = getattr(play_state, "last_boss_name", None)
        if last_boss and last_boss in BOSS_TYPES:
            bd = BOSS_TYPES[last_boss]
            armor = bd["armor"]
            if armor == "SHIELDED" and "ENERGY" not in weapon_types:
                tips.append(f"{last_boss} has SHIELDED armor. Bring ENERGY weapons -- Tesla Coil or Phase Laser deal 2x damage.")
            elif armor == "ARMORED" and "EXPLOSIVE" not in weapon_types:
                tips.append(f"{last_boss} has ARMORED plating. Use EXPLOSIVE weapons like Missile Pod for 2x damage.")
            elif armor == "SWARM":
                tips.append(f"{last_boss} is SWARM type. EXPLOSIVE weapons deal 2x -- Nuke or Gravity Bomb will clear the adds.")
        evolved = sd.get("evolved_weapons", [])
        wlevels = sd.get("weapon_levels", {})
        for wid in loadout:
            _wlvl = wlevels.get(str(wid), 0)
            if wid not in evolved and _wlvl >= 5 and _wlvl < WEAPON_MAX_LEVEL:
                wn = WEAPONS.get(wid, {}).get("name", "weapon")
                tips.append(f"Your {wn} is Lv.{_wlvl} -- upgrade to Lv.{WEAPON_MAX_LEVEL} in the Armory for MK2 evolution!")
                break
        if not tips:
            for rname, rdata in WORKSHOP_RECIPES.items():
                if rname not in crafted:
                    can = all(inv.get(m, 0) >= amt for m, amt in rdata["mats"].items())
                    if can:
                        tips.append(f"You can craft {rname} in RESEARCH: {rdata['desc']}")
                        break
        if not tips:
            fallback = ["Match ENERGY weapons to SHIELDED enemies for 2x damage.",
                        "EXPLOSIVE weapons shred ARMORED targets. Equip at least one.",
                        "Craft devices in RESEARCH to permanently boost your ship.",
                        "Upgrade Precision Core in the SHOP for +3% crit chance per level."]
            tips.append(fallback[wave % len(fallback)])
        return tips[0]

    def enter(self, **kwargs):
        self._nav_rects = {}; self._retry_rect = pygame.Rect(0, 0, 0, 0)
    def handle_events(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            self._hover = None
            if self._retry_rect and self._retry_rect.collidepoint(mx, my):
                self._hover = "RETRY"
            for key, r in self._nav_rects.items():
                if r.collidepoint(mx, my): self._hover = key; break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            if self._retry_rect.collidepoint(mx, my):
                diff = self.app.save_data.get("difficulty", 1.0)
                cp = self.app.save_data.get("checkpoint_wave", 1)
                self.app.change_state("PLAYING", diff=diff, start_wave=cp); return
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
            elif event.key == pygame.K_SPACE:
                self.app.change_state("PLAYING", diff=diff, start_wave=cp)

    def draw(self, screen):
        # Dark overlay
        _overlay = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
        _overlay.fill((0, 0, 0, 180))
        screen.blit(_overlay, (0, 0))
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
        _ws = _play_state.objective_stats
        def _total(key): return _cs.get(key, 0) + _ws.get(key, 0)
        # Two-column layout
        _col_w = (_pw - 60) // 2
        _lx = _px + TL.PAD
        _rx = _px + _pw // 2 + TL.MICRO
        # --- Left column: Mission Report ---
        _ry_l = _py + TL.PAD + 48
        _ry_l = t_draw_section(screen, "MISSION REPORT", TF.BODY_XS, _lx, _ry_l, _col_w)
        _core_stats = [
            ("Waves Survived", str(_play_state.current_wave), CLR.TEXT),
            ("Final Score", str(_play_state.score), CLR.CYAN),
            ("Scrap Secured", str(self.app.save_data['scraps']), SCRAP_COLOR),
            ("Data Cores", str(self.app.save_data['data_cores']), DATA_CORE_COLOR),
            ("Credits", str(self.app.save_data['credits']), AMMO_COLOR),
        ]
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
        _combat_stats = [
            ("Enemies Killed", str(_kills), (255, 100, 100)),
            ("Shots Fired", str(_fired), CLR.TEXT),
            ("Accuracy", f"{_accuracy}%", CLR.GREEN if _accuracy > 50 else CLR.ORANGE),
            ("Max Combo", f"x{max(_cs.get('max_combo', 0), _ws.get('max_combo', 0))}", CLR.GOLD),
            ("Crits Landed", str(_total("crits")), (255, 255, 100)),
            ("Damage Taken", str(_total("damage_taken")), CLR.RED),
        ]
        for _label, _val, _col in _combat_stats:
            _ry_r = t_stat_row(screen, _rx, _ry_r, _col_w, _label, _val, value_color=_col)
        # --- Performance Rating ---
        _rating_y = max(_ry_l, _ry_r) + 8
        pygame.draw.line(screen, CLR.BORDER2, (_lx, _rating_y), (_px + _pw - TL.PAD, _rating_y))
        _wave = _play_state.current_wave; _score = _play_state.score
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
        if _new_disc:
            _disc_pulse = abs(math.sin(pygame.time.get_ticks() * 0.004)) * 0.3 + 0.7
            _disc_label_col = (int(255 * _disc_pulse), int(200 * _disc_pulse), int(50 * _disc_pulse))
            screen.blit(TF.BODY_XS.render("NEW DISCOVERY!", True, _disc_label_col), (_lx, _disc_y))
            _disc_y += 16
            _disc_names = ", ".join(_new_disc[:3])
            if len(_new_disc) > 3:
                _disc_names += f" +{len(_new_disc) - 3} more"
            _disc_name_font = TF.BODY_XS if TF.BODY_XS.size(_disc_names)[0] <= _pw - TL.PAD * 2 else TF.BODY_MICRO
            screen.blit(_disc_name_font.render(_disc_names, True, CLR.GOLD), (_lx, _disc_y))
            _disc_y += 16
            screen.blit(TF.BODY_MICRO.render("Check the SHOP for new items!", True, CLR.DIM), (_lx, _disc_y))
            _disc_y += 14
        # --- Contextual tip ---
        _tip = self._get_contextual_tip(_play_state)
        _tip_y = _disc_y + 4 if _new_disc else _ship_y + 20
        _tip_lines = self.app.ui.wrap_text(TF.BODY_XS, f"TIP: {_tip}", _pw - TL.PAD * 2)
        for _tli, _tl_txt in enumerate(_tip_lines[:2]):
            screen.blit(TF.BODY_XS.render(_tl_txt, True, CLR.ORANGE), (_lx, _tip_y + _tli * 17))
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
    def handle_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.app.change_state("MENU"); return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.app.change_state("MENU")

    def draw(self, screen):
        # Dark overlay
        _overlay = pygame.Surface((TL.W, TL.H), pygame.SRCALPHA)
        _overlay.fill((0, 0, 0, 180))
        screen.blit(_overlay, (0, 0))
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
        _ws = _play_state.objective_stats
        def _total(key): return _cs.get(key, 0) + _ws.get(key, 0)
        # Two-column layout
        _col_w = (_pw - 60) // 2
        _lx = _px + TL.PAD
        _rx = _px + _pw // 2 + TL.MICRO
        # --- Left column: Mission Stats ---
        _ry_l = _py + TL.PAD + 76
        _ry_l = t_draw_section(screen, "MISSION STATS", TF.BODY_XS, _lx, _ry_l, _col_w)
        _core_stats = [
            ("Waves Cleared", str(_play_state.current_wave), CLR.GREEN),
            ("Final Score", str(_play_state.score), CLR.BLUE),
            ("Credits Earned", str(self.app.save_data['credits']), AMMO_COLOR),
            ("Bosses Beaten", str(len(self.app.save_data.get('bosses_defeated', []))), CLR.GOLD),
            ("Scrap Total", str(self.app.save_data['scraps']), SCRAP_COLOR),
            ("Data Cores", str(self.app.save_data['data_cores']), DATA_CORE_COLOR),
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
        # Run stat trackers (accumulated per-run, flushed to save_data at _record_run_history)
        self._run_elite_kills = 0
        self._run_pickups = 0
        self._run_scraps = 0
        self._run_ammo_empty = False
        self._run_low_hp_waves = 0
        self.shoot_cooldown = 0; self.dash_cooldown = 0; self.i_frames = 0; self.screen_shake = 0; self.shake_dir = pygame.Vector2(0, 0)
        self.recoil_offset = pygame.Vector2(0, 0)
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
        self.max_ult = 100; self.ult_active_timer = 0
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
        self._glow_cache = {}  # keyed by (w, h, r, g, b, a) for reusable glow surfaces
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
                if ally.pos.distance_to(eb["pos"]) < ally.radius + 4:
                    ally.health -= eb.get("dmg", 1); ally.hit_timer = 5
                    if eb in self.enemy_bullets: self.enemy_bullets.remove(eb)
            # Enemies ramming ally
            for e in self.enemies:
                if e.pos.distance_to(ally.pos) < e.radius + ally.radius:
                    ally.health -= 0.5; ally.hit_timer = 3
        # --- Update ally bullets ---
        for ab in self.ally_bullets[:]:
            ab["pos"] += ab["dir"] * ab["spd"]; ab["life"] -= 1
            if ab["life"] <= 0 or ab["pos"].x < -20 or ab["pos"].x > WIDTH+20 or ab["pos"].y < -20 or ab["pos"].y > HEIGHT+20:
                self.ally_bullets.remove(ab); continue
            for e in self.enemies[:]:
                if e.pos.distance_to(ab["pos"]) < e.radius:
                    e.health -= ab["dmg"]; e.hit_timer = 5
                    if ab in self.ally_bullets: self.ally_bullets.remove(ab)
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
                if cargo.pos.distance_to(eb["pos"]) < cargo.radius:
                    cargo.health -= eb.get("dmg", 1) * 2; cargo.hit_timer = 5
                    if eb in self.enemy_bullets: self.enemy_bullets.remove(eb)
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
                if pod.pos.distance_to(eb["pos"]) < pod.radius + 6:
                    pod.health -= eb.get("dmg", 1); pod.hit_timer = 3
                    if eb in self.enemy_bullets: self.enemy_bullets.remove(eb)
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
                if conv.pos.distance_to(b["pos"]) < conv.radius:
                    conv.health -= b["dmg"]; conv.hit_timer = 5
                    if b.get("pierce", 0) > 0: b["pierce"] -= 1
                    else:
                        if b in self.bullets: self.bullets.remove(b)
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
        for _sk in list(SHOP_SUPPLIES.keys()) + list(SHOP_EQUIPMENT.keys()):
            if _sk in _disc:
                continue
            _item = SHOP_SUPPLIES.get(_sk) or SHOP_EQUIPMENT.get(_sk)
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
        if ult_name == "Death Blossom":
            for angle in range(0, 360, 10):
                dd = pygame.Vector2(math.cos(math.radians(angle)), math.sin(math.radians(angle)))
                self.bullets.append({"pos": pygame.Vector2(self.player_pos), "dir": dd, "dmg": 3, "spd": 10, "dmg_type": "KINETIC", "color": ELEMENTAL_COLOR, "pierce": 99})
        elif ult_name == "Aegis Core": self.i_frames = 600
        elif ult_name == "Blood Nova":
            for e in self.enemies[:]: e.health -= 5; e.hit_timer = 8; self.current_health = min(self.max_health, self.current_health + 1)
            for b in self.bosses[:]: b.health -= 10; b.hit_timer = 8
        elif ult_name == "Rage Mode": self.power_boost_timer = max(self.power_boost_timer, 480); self.i_frames = max(self.i_frames, 60)
        elif ult_name == "Fortress": self.shield_timer = max(self.shield_timer, 600); self.hardlight_active = True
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
        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": f"{ult_name.upper()}!", "life": 45, "color": ULT_COLOR})
        self.screen_shake = 20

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
        _pk = self.perks
        _dt = bullet["dmg_type"]
        mult = ENEMY_RESISTANCES.get(target.armor, {}).get(_dt, 1.0)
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
        _crit_chance = 0.10 + (0.15 if "Critical Lens" in self.equipped_devices else 0) + self.app.save_data["perm_levels"].get("crit", 0) * 0.03
        # Run modifier: lucky crit boost
        for _rm_key in self._run_mods:
            _rm_data = RUN_MODIFIERS.get(_rm_key, {})
            if "crit_mult" in _rm_data: _crit_chance *= _rm_data["crit_mult"]
        _crit_chance += self.r_bonus.get("crit_chance", 0) + self.r_bonus.get(_dt.lower() + "_crit_chance", 0)
        is_crit = random.random() < _crit_chance
        _crit_mult = 3 + self.r_bonus.get("crit_dmg", 0)
        if is_crit: final_dmg *= _crit_mult; self.objective_stats["crits"] = self.objective_stats.get("crits", 0) + 1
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
        # Holy Lance execute: +100% to targets below threshold HP
        _exec_threshold = bullet.get("execute_threshold", 0.5) if bullet.get("execute") else 0
        if bullet.get("execute") and hasattr(target, 'max_health') and target.health < target.max_health * _exec_threshold:
            final_dmg *= 2.0
            self.floating_texts.append({"pos": pygame.Vector2(target.pos.x + 15, target.pos.y - 20), "vel": pygame.Vector2(0, -2), "text": "EXECUTE!", "life": 40, "color": (220, 180, 255)})
        # Ram Driver: distance-based damage (closer = more damage, up to 3x)
        if bullet.get("ram"):
            _ram_dist = max(1, (target.pos - self.player_pos).length())
            _ram_mult = 1.0 + max(0, (1.0 - _ram_dist / 200)) * 2.0
            final_dmg *= _ram_mult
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
                    _dash_range = 150 * _vt_mult
                    _start_p = pygame.Vector2(self.player_pos)
                    self.player_pos += _dash_dir * _dash_range
                    self.player_pos.x = max(20, min(WIDTH - 20, self.player_pos.x))
                    self.player_pos.y = max(20, min(HEIGHT - 20, self.player_pos.y))
                    _base_dash_cd = max(20, 120 - self.app.save_data["perm_levels"]["dash"] * 15 - CHASSIS[self.app.save_data["current_chassis"]]["dash"])
                    _cd_mult = (0.7 if self.perk_reinforced else 0.8) if _vt else 1.0
                    _rdc = self.r_bonus.get("dash_cooldown", 0)
                    if _rdc != 0: _cd_mult *= (1.0 + _rdc)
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
                    self.enemies.append(e); self.spawned_this_wave += 1
                if random.random() < 0.08: self.pickups.append(Pickup((random.randint(50, WIDTH-50), -20)))
                if random.random() < 0.03 and len(self.space_mines) < 4: self.space_mines.append(SpaceMine())
                if random.random() < 0.02 and len(self.gravity_wells) < 2 and self.current_wave >= 3: self.gravity_wells.append(GravityWell())

    # PLACEHOLDER: update and draw methods follow
    def update(self):
        if self.paused: return
        self._frame_ticks = pygame.time.get_ticks()
        self._update_impl()

    def _update_impl(self):
        keys = pygame.key.get_pressed()
        _spd_bonus = self.app.save_data["perm_levels"]["speed"] * 0.4 + CHASSIS[self.app.save_data["current_chassis"]]["speed"] * 0.5
        if "Ember Drive" in self.equipped_devices: _spd_bonus += 1.0 * (1.5 if self.perk_reinforced else 1.0)
        _spd_bonus += self.r_bonus.get("speed", 0) * 5  # Research speed bonus
        _spd_bonus += self._equip_speed_bonus  # Equipment: Overclock Module
        _max_spd = 8.0 + _spd_bonus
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
            _dash_range = 150 * _vt_mult
            start_p = pygame.Vector2(self.player_pos); self.player_pos += _dash_dir * _dash_range; self.player_vel = _dash_dir * _max_spd
            _base_dash_cd = max(20, 120 - (self.app.save_data["perm_levels"]["dash"] * 15) - CHASSIS[self.app.save_data["current_chassis"]]["dash"])
            _cd_mult = (0.7 if self.perk_reinforced else 0.8) if _vt else 1.0
            _rdc = self.r_bonus.get("dash_cooldown", 0)  # negative value = faster
            if _rdc != 0: _cd_mult *= (1.0 + _rdc)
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
        for p in self.particles[:]:
            p[2] -= 1; p[0] += p[1]
            if p[2] <= 0: self.particles.remove(p)
        for l in self.lightning_lines[:]:
            l["life"] -= 1
            if l["life"] <= 0: self.lightning_lines.remove(l)
        for ft in self.floating_texts[:]:
            ft["life"] -= 1; ft["pos"] += ft["vel"]
            if ft["life"] <= 0: self.floating_texts.remove(ft)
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
                    _rel_vel = self.player_vel - ast.vel
                    _sep = _rel_vel.dot(_normal)
                    # Always apply minimum knockback on damage hit, even if separating
                    _j = -(1 + RESTITUTION_AST_PLAYER) * min(_sep, -2.0) / (1.0 / PLAYER_MASS + 1.0 / ast.mass)
                    self.player_vel += _normal * (_j / PLAYER_MASS)
                    ast.vel -= _normal * (_j / ast.mass)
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
                        if b in self.bullets: self.bullets.remove(b)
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
                self.objective_stats["pickups_collected"] = self.objective_stats.get("pickups_collected", 0) + 1
                self._run_pickups += 1
                if pk.type == "health":
                    self.current_health = min(self.max_health, self.current_health + 1)
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "+1 HP", "life": 45, "color": (0,255,100)})
                elif pk.type == "shield":
                    self.shield_timer = int(300 * getattr(self, '_shield_dur_mult', 1.0))
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "SHIELD UP!", "life": 45, "color": SHIELD_COLOR})
                elif pk.type == "ammo":
                    for s in range(1, self.weapon_slot_count + 1): self.ammo[s] = min(100+self.app.save_data["perm_levels"]["ammo"]*20, self.ammo.get(s,0)+30)
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "+30 AMMO", "life": 45, "color": AMMO_COLOR})
                elif pk.type == "power":
                    self.power_boost_timer = 600
                    self.floating_texts.append({"pos": pygame.Vector2(pk.pos), "vel": pygame.Vector2(0,-2), "text": "2x DMG!", "life": 45, "color": ULT_COLOR})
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
                if mine.pos.distance_to(b["pos"]) < mine.radius + 5:
                    self.create_explosion(mine.pos.x, mine.pos.y, 15, (255,100,50), radius=80)
                    if mine in self.space_mines: self.space_mines.remove(mine)
                    if b in self.bullets: self.bullets.remove(b)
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
        # --- Universal drones (all ships) ---
        drone_lvl = self.app.save_data.get("drone_level", 1)
        dl = DRONE_LEVELS.get(drone_lvl, DRONE_LEVELS[1])
        drone_count = dl["count"]; drone_dmg = dl["damage"]; drone_range = dl["range"]; drone_fr = dl["fire_rate"]
        is_drone_cmd = self.app.save_data["current_chassis"] == "Drone Commander"
        if is_drone_cmd:
            dcb = DRONE_COMMANDER_BONUS.get(drone_lvl, DRONE_COMMANDER_BONUS[1])
            drone_count += dcb["extra_count"]; drone_dmg *= dcb["dmg_mult"]
        if is_drone_cmd and self.ult_active_timer > 0: drone_count *= 2
        self.drone_timer = getattr(self, "drone_timer", 0) + 1
        if self.drone_timer % drone_fr == 0 and (self.enemies or self.bosses):
            targets = self.enemies + self.bosses
            for i in range(min(drone_count, len(targets))):
                t = targets[i % len(targets)]
                d_vec = t.pos - self.player_pos
                if d_vec.length() > 0 and d_vec.length() < drone_range:
                    _db = {"pos": pygame.Vector2(self.player_pos), "dir": d_vec.normalize(), "dmg": drone_dmg, "spd": 12, "dmg_type": "ENERGY", "color": (255, 220, 100), "bounces": 0, "pierce": 0, "aoe": 0, "homing": False, "life": 30, "w_id": -1}
                    if getattr(self, 'perk_hive_mind', False): _db["hive_mind"] = True
                    self.bullets.append(_db)
        # Visual drone positions
        self.drone_positions = []
        for i in range(drone_count):
            angle = pygame.time.get_ticks() * 0.003 + i * (6.28 / max(drone_count, 1))
            dx = self.player_pos.x + math.cos(angle) * 40; dy = self.player_pos.y + math.sin(angle) * 40
            self.drone_positions.append(pygame.Vector2(dx, dy))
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
                    # Checkpoint save
                    if self.current_wave % CHECKPOINT_INTERVAL == 0:
                        self.app.save_data["checkpoint_wave"] = self.current_wave + 1; self.app.save_game()
                        self.obj_splash_timer = 120; self.obj_splash_text = f"CHECKPOINT SAVED - WAVE {self.current_wave}"; self.obj_splash_color = (255,200,50)
                    # Check objective
                    if self.wave_objective and not self.objective_failed:
                        completed = self.check_objective()
                        if completed:
                            bonus_cr = int(self.wave_objective["bonus_cr"] * self.obj_bonus_mult); bonus_scrap = int(self.wave_objective["bonus_scrap"] * self.obj_bonus_mult)
                            self.obj_streak += 1; streak_bonus = self.obj_streak * 50; total_cr = bonus_cr + streak_bonus
                            self.app.save_data["credits"] += total_cr; self.app.save_data["scraps"] += bonus_scrap
                            perfect = self.objective_stats["damage_taken"] == 0
                            if perfect:
                                total_cr = int(total_cr * 3); self.app.save_data["credits"] += int(bonus_cr * 2)
                                self.obj_splash_text = f"PERFECT WAVE! +{total_cr}CR +{bonus_scrap}S"; self.obj_splash_color = (255,255,100)
                            else:
                                stxt = f" STREAK x{self.obj_streak}!" if self.obj_streak > 1 else ""
                                self.obj_splash_text = f"OBJECTIVE COMPLETE! +{total_cr}CR +{bonus_scrap}S{stxt}"; self.obj_splash_color = (50,255,100)
                            self.obj_splash_timer = 120; self.screen_flash = 8; self.flash_color = (50,255,100)
                        else:
                            self.objective_failed = True; self.obj_streak = 0; self.obj_hide_timer = 5 * FPS
                            self.obj_splash_timer = 90; self.obj_splash_text = "OBJECTIVE FAILED!"; self.obj_splash_color = (255,50,50)
                if self.wave_timer > 120:
                    self.wave_phase = "explore"; self.explore_timer = 0; self.wave_timer = 0; self.wave_clear_timer = 120; pygame.time.set_timer(SPAWN_EVENT, 0)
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
                    self.obj_splash_timer = 120; self.obj_splash_text = f"OBJECTIVE: {self.wave_objective['label'].upper()}"; self.obj_splash_color = (100,255,150)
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
            e.update(_et, self.enemy_bullets, freeze_tension, self.enemies)
            for b in self.bullets[:]:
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
                        if b in self.bullets: self.bullets.remove(b)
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
                credit_earned = 10; score_earned = 100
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
                if e in self.enemies: self.enemies.remove(e)
        # Boss collisions
        for b in self.bosses[:]:
            b.update(_enemy_target, self.enemy_bullets, freeze_tension)
            for summon in b.pending_summons:
                sx, sy = summon["pos"]; sx = max(30, min(WIDTH-30, sx)); sy = max(30, min(HEIGHT-30, sy))
                self.enemies.append(Enemy((sx, sy), self.diff_mult, self.current_wave, enemy_type=summon["type"]))
            b.pending_summons.clear()
            for bullet in self.bullets[:]:
                if b.pos.distance_to(bullet["pos"]) < b.radius:
                    hit = self.apply_damage_logic(b, bullet)
                    if hit and bullet.get("drain"):
                        self.current_health = min(self.max_health, self.current_health + 1)
                        self.floating_texts.append({"pos": pygame.Vector2(self.player_pos), "vel": pygame.Vector2(0, -2), "text": "DRAIN +1 HP", "life": 45, "color": (200,50,255)})
                    if not hit: continue
                    if bullet.get("pierce",0) <= 0:
                        if bullet.get("aoe",0) > 0: self.create_explosion(bullet["pos"].x, bullet["pos"].y, radius=bullet["aoe"])
                        if bullet in self.bullets: self.bullets.remove(bullet)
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
                    self.floating_texts.append({"pos": pygame.Vector2(b.pos.x, b.pos.y - 40), "vel": pygame.Vector2(0, -1), "text": "MINIONS CLEARED!", "life": 60, "color": (255, 200, 100)})
                # Guaranteed lost element from boss
                self.lost_elements.append(LostElement((b.pos.x + random.uniform(-20,20), b.pos.y + random.uniform(-20,20))))
                if b in self.bosses: self.bosses.remove(b); self.dynamic_tension = min(1.5, self.dynamic_tension + 0.1)
        # Bullet physics
        for b in self.bullets[:]:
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
                self.bullets.remove(b); continue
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
                        if b in self.bullets: self.bullets.remove(b)
                        break
                else:
                    b["pos"] += b["dir"] * b["spd"]
            else:
                b["pos"] += b["dir"] * b["spd"]
            if b not in self.bullets: continue
            if not self.app.screen.get_rect().collidepoint(b["pos"]):
                if b.get("bounces",0) > 0:
                    b["bounces"] -= 1
                    if b["pos"].x <= 0 or b["pos"].x >= WIDTH: b["dir"].x *= -1
                    if b["pos"].y <= 0 or b["pos"].y >= HEIGHT: b["dir"].y *= -1
                    b["pos"].x = max(1, min(WIDTH-1, b["pos"].x)); b["pos"].y = max(1, min(HEIGHT-1, b["pos"].y))
                else:
                    if b in self.bullets: self.bullets.remove(b)
            # Trail tracking for heavy weapons
            if b in self.bullets:
                _wid = b.get("w_id", 0)
                if _wid in (10, 14, 15, 33):
                    _tr = b.get("trail")
                    if _tr is None: b["trail"] = [pygame.Vector2(b["pos"])]
                    else: _tr.append(pygame.Vector2(b["pos"])); del _tr[:-5]
                # Nuke smoke trail particles
                if _wid == 15 and random.random() < 0.7:
                    self.particles.append([pygame.Vector2(b["pos"]), pygame.Vector2(random.uniform(-0.5,0.5), random.uniform(-0.5,0.5)), random.randint(8, 14), (80, 80, 80)])
                # Ion Cannon electric trail particles
                if _wid == 33 and random.random() < 0.4:
                    _perp = pygame.Vector2(-b["dir"].y, b["dir"].x) * random.uniform(-8, 8)
                    self.particles.append([pygame.Vector2(b["pos"]) + _perp, _perp.normalize() * random.uniform(0.5, 2) if _perp.length() > 0 else pygame.Vector2(0,0), random.randint(4, 8), (100, 200, 255)])
        for eb in self.enemy_bullets[:]:
            eb["pos"] += eb["dir"] * eb["spd"] * freeze_tension
            if eb["pos"].distance_to(self.player_pos) < 15 and self.i_frames <= 0:
                self.damage_player()
                if eb in self.enemy_bullets: self.enemy_bullets.remove(eb)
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
                self._record_run_history()
                self.app.save_game(); self.app.change_state("GAME_OVER")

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
        # Particles - simplified (no per-particle surface allocation)
        for p in self.particles:
            sz = max(1, p[2] // 5)
            px_p, py_p = int(p[0].x+sx), int(p[0].y+sy)
            if sz >= 2:
                dim = (p[3][0]//4, p[3][1]//4, p[3][2]//4)
                pygame.draw.circle(screen, dim, (px_p, py_p), sz*2)
            pygame.draw.circle(screen, p[3], (px_p, py_p), sz)
        # Scrap/Salvage drops - diamond shape with type color
        for sd in self.scrap_drops:
            dx, dy = int(sd["pos"].x+sx), int(sd["pos"].y+sy)
            sc = sd.get("color", SCRAP_COLOR)
            dim_sc = (sc[0]//4, sc[1]//4, sc[2]//4)
            pygame.draw.circle(screen, dim_sc, (dx, dy), 7)
            pygame.draw.polygon(screen, sc, [(dx, dy-4), (dx+3, dy), (dx, dy+4), (dx-3, dy)])
            bright_sc = (min(255,sc[0]+80), min(255,sc[1]+80), min(255,sc[2]+80))
            pygame.draw.polygon(screen, bright_sc, [(dx, dy-4), (dx+3, dy), (dx, dy+4), (dx-3, dy)], 1)
        # Celestial drops - pulsing with outer ring (no per-drop surface)
        for cd in self.celestial_drops:
            cx_d, cy_d = int(cd.pos.x+sx), int(cd.pos.y+sy)
            pulse = abs(math.sin(self._frame_ticks * 0.005)) * 0.4 + 0.6
            dim_c = (cd.color[0]//4, cd.color[1]//4, cd.color[2]//4)
            pygame.draw.circle(screen, dim_c, (cx_d, cy_d), 10)
            pygame.draw.circle(screen, cd.color, (cx_d, cy_d), 5)
            bright = (min(255, cd.color[0]+100), min(255, cd.color[1]+100), min(255, cd.color[2]+100))
            pygame.draw.circle(screen, bright, (cx_d, cy_d), 2)
            pygame.draw.circle(screen, cd.color, (cx_d, cy_d), int(7 + 3*pulse), 1)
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
            pygame.draw.circle(screen, ab["color"], (bx, by), 3)
            pygame.draw.circle(screen, (200,240,255), (bx, by), 1)
        # Player bullets - enhanced with radial glow + trails
        _ft = self._frame_ticks
        # Pre-cache glow surfaces per weapon color (only rebuild when loadout changes)
        if not hasattr(self, '_glow_cache'):
            self._glow_cache = {}
        for b in self.bullets:
            bx, by = int(b["pos"].x+sx), int(b["pos"].y+sy)
            _dl = b["dir"].length() > 0
            # Radial glow underlay for all standard bullets
            if not b.get("gravity") and not b.get("cluster") and not b.get("nanite"):
                _gc_key = b["color"]
                if _gc_key not in self._glow_cache:
                    _gr = 16
                    _gs = pygame.Surface((_gr * 2 + 2, _gr * 2 + 2), pygame.SRCALPHA)
                    for _gi in range(_gr, 0, -2):
                        _ga = int(90 * (_gi / _gr) ** 2.5)
                        pygame.draw.circle(_gs, (*_gc_key[:3], _ga), (_gr + 1, _gr + 1), _gi)
                    self._glow_cache[_gc_key] = _gs
                screen.blit(self._glow_cache[_gc_key], (bx - 17, by - 17))
            if b.get("gravity"):
                # Glow for gravity bullets
                _gc_grav = (160, 80, 255)
                if _gc_grav not in self._glow_cache:
                    _gs = pygame.Surface((42, 42), pygame.SRCALPHA)
                    for _gi in range(20, 0, -2):
                        _ga = int(80 * (_gi / 20) ** 2.5)
                        pygame.draw.circle(_gs, (*_gc_grav, _ga), (21, 21), _gi)
                    self._glow_cache[_gc_grav] = _gs
                screen.blit(self._glow_cache[_gc_grav], (bx - 21, by - 21))
                t = _ft * 0.01
                for i in range(3):
                    a = t + i * 2.09
                    ox = int(math.cos(a) * 8); oy = int(math.sin(a) * 8)
                    pygame.draw.circle(screen, (100,40,180), (bx+ox, by+oy), 3)
                pygame.draw.circle(screen, (60,20,100), (bx, by), 14)
                pygame.draw.circle(screen, (160,80,255), (bx, by), 7, 2)
                pygame.draw.circle(screen, (220,180,255), (bx, by), 4)
            elif b.get("cluster"):
                _t = _ft * 0.08
                _sp = int(abs(math.sin(_t)) * 2)
                pygame.draw.circle(screen, (64,40,12), (bx, by), 10)
                pygame.draw.circle(screen, EXPLOSIVE_COLOR, (bx, by), 6 + _sp)
                pygame.draw.circle(screen, (255,220,120), (bx, by), 4)
                pygame.draw.circle(screen, (255,255,200), (bx, by), 2)
            elif b.get("nanite"):
                t = _ft * 0.015
                for i in range(5):
                    a = t + i * 1.257
                    ox = int(math.cos(a) * 6); oy = int(math.sin(a) * 6)
                    pygame.draw.circle(screen, (60,200,60), (bx+ox, by+oy), 2)
                pygame.draw.circle(screen, (40,120,40), (bx, by), 8)
                pygame.draw.circle(screen, (120,255,120), (bx, by), 3)
                pygame.draw.circle(screen, (200,255,200), (bx, by), 1)
            else:
                _wid = b.get("w_id", 0); _bc = b["color"]; _dt = b["dmg_type"]
                _br = (min(255,_bc[0]+100), min(255,_bc[1]+100), min(255,_bc[2]+100))
                _dim = (_bc[0]//2, _bc[1]//2, _bc[2]//2)
                _vdim = (_bc[0]//4, _bc[1]//4, _bc[2]//4)
                # Trail afterimage for heavy weapons
                _trail = b.get("trail")
                if _trail and len(_trail) >= 2:
                    for _ti in range(len(_trail) - 1):
                        _alpha_f = (_ti + 1) / len(_trail)
                        _tc = (int(_bc[0] * _alpha_f * 0.5), int(_bc[1] * _alpha_f * 0.5), int(_bc[2] * _alpha_f * 0.5))
                        _p1 = _trail[_ti]; _p2 = _trail[_ti + 1]
                        pygame.draw.line(screen, _tc, (int(_p1.x+sx), int(_p1.y+sy)), (int(_p2.x+sx), int(_p2.y+sy)), max(1, int(_alpha_f * 3)))
                # ======== WEAPON-SPECIFIC RENDERS ========
                # --- CHASSIS INFINITY WEAPONS (1-9) ---
                if _wid == 1:  # Pulse Blaster — cyan energy bolt with elongated glow
                    if _dl:
                        te = b["pos"] - b["dir"] * 18; te2 = b["pos"] - b["dir"] * 30
                        pygame.draw.line(screen, _vdim, (bx, by), (int(te2.x+sx), int(te2.y+sy)), 4)
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 3)
                        tip = b["pos"] + b["dir"] * 4
                        pygame.draw.line(screen, _br, (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                    pygame.draw.circle(screen, _vdim, (bx, by), 10)
                    pygame.draw.circle(screen, _bc, (bx, by), 5)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 2:  # Heavy Cannon — orange shell with smoke ring
                    if _dl:
                        te = b["pos"] - b["dir"] * 14; te2 = b["pos"] - b["dir"] * 24
                        pygame.draw.line(screen, (80,50,20), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 5)
                        pygame.draw.line(screen, (160,100,40), (bx, by), (int(te.x+sx), int(te.y+sy)), 4)
                    pygame.draw.circle(screen, _vdim, (bx, by), 14)
                    pygame.draw.circle(screen, _bc, (bx, by), 7)
                    pygame.draw.circle(screen, _br, (bx, by), 4)
                    pygame.draw.circle(screen, (255,240,200), (bx, by), 2)
                elif _wid == 3:  # Twin Needles — thin green needle tracers
                    if _dl:
                        te = b["pos"] - b["dir"] * 20
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                        tip = b["pos"] + b["dir"] * 8
                        pygame.draw.line(screen, _br, (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                    pygame.draw.circle(screen, _br, (bx, by), 2)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 4:  # Soul Siphon — crimson wisp with orbiting souls
                    _t = _ft * 0.02
                    for _i in range(3):
                        _a = _t + _i * 2.09
                        _ox = int(math.cos(_a) * 7); _oy = int(math.sin(_a) * 7)
                        pygame.draw.circle(screen, (120,20,40), (bx+_ox, by+_oy), 2)
                    pygame.draw.circle(screen, (60,10,25), (bx, by), 10)
                    _pulse = abs(math.sin(_ft * 0.006))
                    _pr = 4 + int(_pulse * 2)
                    pygame.draw.circle(screen, _bc, (bx, by), _pr)
                    pygame.draw.circle(screen, _br, (bx, by), max(1, _pr - 2))
                elif _wid == 5:  # Fury Chain — orange-red tracer, longer trail at low HP
                    _hp_pct = self.current_health / max(1, self.max_health)
                    _trail = int(14 + (1.0 - _hp_pct) * 30)
                    if _dl:
                        te = b["pos"] - b["dir"] * _trail
                        pygame.draw.line(screen, (100,30,5), (bx, by), (int(te.x+sx), int(te.y+sy)), 4)
                        pygame.draw.line(screen, _bc, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    pygame.draw.circle(screen, _br, (bx, by), 4)
                    pygame.draw.circle(screen, (255,255,200), (bx, by), 2)
                elif _wid == 7:  # Phase Bolt — purple piercing with afterimage ghosts
                    if _dl:
                        te = b["pos"] - b["dir"] * 16; te2 = b["pos"] - b["dir"] * 28
                        pygame.draw.line(screen, _vdim, (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 3)
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                        # Ghost afterimages
                        g1 = b["pos"] - b["dir"] * 10; g2 = b["pos"] - b["dir"] * 20
                        pygame.draw.circle(screen, _vdim, (int(g1.x+sx), int(g1.y+sy)), 3)
                        pygame.draw.circle(screen, (_bc[0]//6, _bc[1]//6, _bc[2]//6), (int(g2.x+sx), int(g2.y+sy)), 2)
                    pygame.draw.circle(screen, _bc, (bx, by), 5)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 8:  # Command Pulse — gold homing orb with direction arrow
                    _t = _ft * 0.008
                    _pulse = abs(math.sin(_t))
                    _pr = 4 + int(_pulse * 3)
                    pygame.draw.circle(screen, _vdim, (bx, by), _pr + 6)
                    pygame.draw.circle(screen, _bc, (bx, by), _pr)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, _pr - 2))
                    if _dl:
                        tip = b["pos"] + b["dir"] * 10
                        pygame.draw.line(screen, _br, (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                elif _wid == 9:  # Siege Mortar — giant grey shell with heavy smoke
                    if _dl:
                        te = b["pos"] - b["dir"] * 16; te2 = b["pos"] - b["dir"] * 30
                        pygame.draw.line(screen, (60,60,60), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 6)
                        pygame.draw.line(screen, (120,120,130), (bx, by), (int(te.x+sx), int(te.y+sy)), 5)
                    pygame.draw.circle(screen, (50,50,55), (bx, by), 16)
                    pygame.draw.circle(screen, _bc, (bx, by), 10)
                    pygame.draw.circle(screen, _br, (bx, by), 6)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 3)
                # --- SHARED WEAPONS (10-23) ---
                elif _wid == 10:  # Railgun — long piercing tracer with bright core
                    if _dl:
                        te = b["pos"] - b["dir"] * 35; te2 = b["pos"] - b["dir"] * 50
                        pygame.draw.line(screen, _vdim, (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 4)
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 3)
                        pygame.draw.line(screen, _br, (bx, by), (int(te.x+sx), int(te.y+sy)), 1)
                    pygame.draw.circle(screen, _vdim, (bx, by), 12)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 4)
                    pygame.draw.circle(screen, _br, (bx, by), 2)
                elif _wid == 11:  # Shotgun — bright pellets with short tracers
                    if _dl:
                        te = b["pos"] - b["dir"] * 10
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    pygame.draw.circle(screen, _bc, (bx, by), 4)
                    pygame.draw.circle(screen, _br, (bx, by), 2)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 12:  # Tesla Coil — electric sparks with glow
                    for _i in range(4):
                        _ox = random.randint(-5, 5); _oy = random.randint(-5, 5)
                        pygame.draw.circle(screen, _br, (bx+_ox, by+_oy), 2)
                    pygame.draw.circle(screen, _vdim, (bx, by), 12)
                    pygame.draw.circle(screen, _bc, (bx, by), 5)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 14:  # Missile Pod — pointed with exhaust trail + engine glow
                    if _dl:
                        te = b["pos"] - b["dir"] * 12; te2 = b["pos"] - b["dir"] * 22
                        _eng = b["pos"] - b["dir"] * 8
                        pygame.draw.circle(screen, (255, 120, 20), (int(_eng.x+sx), int(_eng.y+sy)), 5)
                        pygame.draw.circle(screen, (255, 200, 80), (int(_eng.x+sx), int(_eng.y+sy)), 3)
                        pygame.draw.line(screen, (255,60,10), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 2)
                        pygame.draw.line(screen, (255,150,50), (bx, by), (int(te.x+sx), int(te.y+sy)), 3)
                        tip = b["pos"] + b["dir"] * 6
                        pygame.draw.line(screen, _br, (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                    pygame.draw.circle(screen, _bc, (bx, by), 5)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 15:  # Nuke — large pulsing sphere with radiation glow
                    _t = _ft * 0.005; _pulse = int(abs(math.sin(_t)) * 4)
                    _nr = 10 + _pulse
                    pygame.draw.circle(screen, (_bc[0]//6, _bc[1]//6, _bc[2]//6), (bx, by), _nr * 2 + 4)
                    pygame.draw.circle(screen, _vdim, (bx, by), _nr + 6)
                    pygame.draw.circle(screen, _bc, (bx, by), _nr)
                    pygame.draw.circle(screen, _br, (bx, by), _nr - 3)
                    pygame.draw.circle(screen, (255,255,200), (bx, by), max(2, _nr - 6))
                elif _wid == 16:  # Cryo-Caster — ice shard diamond with frost trail
                    _t = _ft * 0.015
                    if _dl:
                        te = b["pos"] - b["dir"] * 14
                        pygame.draw.line(screen, (60,120,140), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                        # Frost particles along trail
                        for _fi in range(2):
                            _fp = b["pos"] - b["dir"] * (5 + _fi * 7)
                            pygame.draw.circle(screen, (150,220,255), (int(_fp.x+sx) + random.randint(-2,2), int(_fp.y+sy) + random.randint(-2,2)), 1)
                    # Diamond shape
                    _ds = 5
                    pygame.draw.polygon(screen, _bc, [(bx, by-_ds), (bx+_ds, by), (bx, by+_ds), (bx-_ds, by)])
                    pygame.draw.polygon(screen, _br, [(bx, by-3), (bx+3, by), (bx, by+3), (bx-3, by)])
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 18:  # Acid Pool — green glob with dripping trail
                    _t = _ft * 0.02
                    _wobble = int(math.sin(_t) * 2)
                    if _dl:
                        for _ai in range(3):
                            _ap = b["pos"] - b["dir"] * (4 + _ai * 6)
                            pygame.draw.circle(screen, (40,100,20), (int(_ap.x+sx), int(_ap.y+sy) + _ai), 2 - min(1, _ai))
                    pygame.draw.circle(screen, (40,80,15), (bx, by), 8 + _wobble)
                    pygame.draw.circle(screen, _bc, (bx, by), 5 + _wobble)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                elif _wid == 19:  # Flak Cannon — orange fragments with explosion tails
                    if _dl:
                        te = b["pos"] - b["dir"] * 12
                        pygame.draw.line(screen, (180,80,20), (bx, by), (int(te.x+sx), int(te.y+sy)), 3)
                    pygame.draw.circle(screen, _vdim, (bx, by), 8)
                    pygame.draw.circle(screen, _bc, (bx, by), 4)
                    pygame.draw.circle(screen, _br, (bx, by), 2)
                elif _wid == 20:  # Plasma Caster — large bouncing orb with corona
                    _t = _ft * 0.008
                    _pulse = abs(math.sin(_t))
                    pygame.draw.circle(screen, _vdim, (bx, by), 16)
                    pygame.draw.circle(screen, _dim, (bx, by), 10)
                    pygame.draw.circle(screen, _bc, (bx, by), 7)
                    pygame.draw.circle(screen, _br, (bx, by), 4)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 2)
                elif _wid == 21:  # Ricochet Disc — spinning with cross pattern
                    _t = _ft * 0.025
                    for _ri in range(2):
                        _a = _t + _ri * 1.57
                        _dx1 = int(math.cos(_a) * 7); _dy1 = int(math.sin(_a) * 7)
                        pygame.draw.line(screen, _br, (bx-_dx1, by-_dy1), (bx+_dx1, by+_dy1), 2)
                    pygame.draw.circle(screen, _dim, (bx, by), 8)
                    pygame.draw.circle(screen, _bc, (bx, by), 4)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 2)
                elif _wid == 22:  # Ion Disruptor — wavy electric pulse
                    _t = _ft * 0.02
                    for _i in range(4):
                        _ox = int(math.sin(_t + _i * 1.57) * 4)
                        _oy = int(math.cos(_t + _i * 1.57) * 4)
                        pygame.draw.circle(screen, _bc, (bx+_ox, by+_oy), 3)
                    pygame.draw.circle(screen, _vdim, (bx, by), 10)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 23:  # Gravity Bomb handled above (gravity flag)
                    pass
                # --- NEW CHASSIS WEAPONS (24-31) ---
                elif _wid == 24:  # Void Fang — purple crescent slash with wisps
                    _t = _ft * 0.03
                    if _dl:
                        te = b["pos"] - b["dir"] * 16
                        # Trailing wisps
                        for _vi in range(2):
                            _vp = b["pos"] - b["dir"] * (8 + _vi * 8)
                            _vox = int(math.sin(_t + _vi * 2) * 4)
                            pygame.draw.circle(screen, (100,50,160), (int(_vp.x+sx)+_vox, int(_vp.y+sy)), 2)
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 3)
                        # Crescent arc at tip
                        tip = b["pos"] + b["dir"] * 6
                        _perp_x = int(-b["dir"].y * 6); _perp_y = int(b["dir"].x * 6)
                        pygame.draw.line(screen, _br, (bx+_perp_x, by+_perp_y), (bx-_perp_x, by-_perp_y), 2)
                    pygame.draw.circle(screen, _vdim, (bx, by), 10)
                    pygame.draw.circle(screen, _bc, (bx, by), 5)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,220,255), (bx, by), 1)
                elif _wid == 25:  # Hellfire Lance — fireball with flame trail
                    if _dl:
                        te = b["pos"] - b["dir"] * 18; te2 = b["pos"] - b["dir"] * 32
                        pygame.draw.line(screen, (100,20,0), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 5)
                        pygame.draw.line(screen, (200,60,10), (bx, by), (int(te.x+sx), int(te.y+sy)), 4)
                        pygame.draw.line(screen, (255,160,40), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                        # Flickering flame particles
                        for _fi in range(2):
                            _fp = b["pos"] - b["dir"] * (6 + _fi * 10)
                            _fox = random.randint(-3, 3); _foy = random.randint(-3, 3)
                            pygame.draw.circle(screen, (255,100+random.randint(0,80),10), (int(_fp.x+sx)+_fox, int(_fp.y+sy)+_foy), 2)
                    pygame.draw.circle(screen, (80,20,0), (bx, by), 12)
                    pygame.draw.circle(screen, _bc, (bx, by), 7)
                    pygame.draw.circle(screen, (255,180,60), (bx, by), 4)
                    pygame.draw.circle(screen, (255,255,200), (bx, by), 2)
                elif _wid == 26:  # Loot Blaster — gold pellets with sparkle
                    _t = _ft * 0.04
                    if _dl:
                        te = b["pos"] - b["dir"] * 8
                        pygame.draw.line(screen, (120,80,20), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    # Shimmer dots
                    _sox = int(math.sin(_t) * 3); _soy = int(math.cos(_t) * 3)
                    pygame.draw.circle(screen, (200,160,40), (bx+_sox, by+_soy), 1)
                    pygame.draw.circle(screen, _bc, (bx, by), 4)
                    pygame.draw.circle(screen, (255,220,100), (bx, by), 2)
                    pygame.draw.circle(screen, (255,255,200), (bx, by), 1)
                elif _wid == 27:  # Holy Lance — white-purple energy spear
                    if _dl:
                        te = b["pos"] - b["dir"] * 22; te2 = b["pos"] - b["dir"] * 36
                        pygame.draw.line(screen, (_bc[0]//6, _bc[1]//6, _bc[2]//6), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 4)
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 3)
                        tip = b["pos"] + b["dir"] * 10
                        pygame.draw.line(screen, (255,255,255), (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                    # Radiant glow
                    pygame.draw.circle(screen, _vdim, (bx, by), 14)
                    pygame.draw.circle(screen, _bc, (bx, by), 6)
                    pygame.draw.circle(screen, (240,220,255), (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 28:  # Venom Spike — green dart with dripping venom
                    if _dl:
                        te = b["pos"] - b["dir"] * 14
                        pygame.draw.line(screen, (60,100,15), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                        tip = b["pos"] + b["dir"] * 8
                        pygame.draw.line(screen, _br, (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                        # Dripping trail drops
                        for _di in range(2):
                            _dp = b["pos"] - b["dir"] * (5 + _di * 6)
                            pygame.draw.circle(screen, (100,180,30), (int(_dp.x+sx), int(_dp.y+sy) + _di * 2), 1)
                    pygame.draw.circle(screen, _bc, (bx, by), 3)
                    pygame.draw.circle(screen, _br, (bx, by), 2)
                elif _wid == 29:  # Siege Breaker — heavy blue shells with smoke
                    if _dl:
                        te = b["pos"] - b["dir"] * 18; te2 = b["pos"] - b["dir"] * 30
                        pygame.draw.line(screen, (30,40,50), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), 6)
                        pygame.draw.line(screen, (60,80,110), (bx, by), (int(te.x+sx), int(te.y+sy)), 5)
                    pygame.draw.circle(screen, _vdim, (bx, by), 14)
                    pygame.draw.circle(screen, _bc, (bx, by), 8)
                    pygame.draw.circle(screen, _br, (bx, by), 5)
                    pygame.draw.circle(screen, (220,240,255), (bx, by), 2)
                elif _wid == 30:  # Glitch Shot — flickering digital square
                    _t = _ft * 0.05
                    _gox = int(math.sin(_t * 3) * 2); _goy = int(math.cos(_t * 2) * 2)
                    # Scan lines / glitch rects
                    pygame.draw.rect(screen, _vdim, (bx-6+_gox, by-6+_goy, 12, 12))
                    pygame.draw.rect(screen, _bc, (bx-4, by-4, 8, 8))
                    pygame.draw.rect(screen, _br, (bx-2-_gox, by-2-_goy, 4, 4))
                    # Glitch artifact lines
                    pygame.draw.line(screen, _br, (bx-8, by+random.randint(-3,3)), (bx+8, by+random.randint(-3,3)), 1)
                elif _wid == 31:  # Ram Driver — forward cone blast with speed lines
                    if _dl:
                        tip = b["pos"] + b["dir"] * 12
                        _perp_x = -b["dir"].y * 8; _perp_y = b["dir"].x * 8
                        # Triangle cone
                        _p1 = (int(tip.x+sx), int(tip.y+sy))
                        _p2 = (int(b["pos"].x+sx - b["dir"].x*4 + _perp_x), int(b["pos"].y+sy - b["dir"].y*4 + _perp_y))
                        _p3 = (int(b["pos"].x+sx - b["dir"].x*4 - _perp_x), int(b["pos"].y+sy - b["dir"].y*4 - _perp_y))
                        pygame.draw.polygon(screen, _vdim, [_p1, _p2, _p3])
                        pygame.draw.polygon(screen, _bc, [_p1, _p2, _p3], 2)
                        # Speed lines behind
                        te = b["pos"] - b["dir"] * 18
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    pygame.draw.circle(screen, _br, (bx, by), 4)
                    pygame.draw.circle(screen, (255,255,200), (bx, by), 2)
                # --- SHARED WEAPONS (32-39) ---
                elif _wid == 32:  # Plasma Cutter — pink energy blade
                    if _dl:
                        te = b["pos"] - b["dir"] * 16
                        tip = b["pos"] + b["dir"] * 8
                        pygame.draw.line(screen, _dim, (int(te.x+sx), int(te.y+sy)), (int(tip.x+sx), int(tip.y+sy)), 4)
                        pygame.draw.line(screen, _bc, (int(te.x+sx), int(te.y+sy)), (int(tip.x+sx), int(tip.y+sy)), 2)
                        pygame.draw.line(screen, _br, (bx, by), (int(tip.x+sx), int(tip.y+sy)), 2)
                    pygame.draw.circle(screen, _vdim, (bx, by), 8)
                    pygame.draw.circle(screen, _br, (bx, by), 3)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _wid == 33:  # Ion Cannon — large blue energy ball with arcs
                    _t = _ft * 0.01
                    _pulse = abs(math.sin(_t))
                    _pr = 7 + int(_pulse * 3)
                    pygame.draw.circle(screen, _vdim, (bx, by), _pr + 8)
                    pygame.draw.circle(screen, _dim, (bx, by), _pr + 3)
                    pygame.draw.circle(screen, _bc, (bx, by), _pr)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, _pr - 3))
                    pygame.draw.circle(screen, (255,255,255), (bx, by), max(1, _pr - 5))
                    # Electric arcs
                    for _ei in range(2):
                        _ea = _t * 3 + _ei * 3.14
                        _eox = int(math.cos(_ea) * (_pr + 4)); _eoy = int(math.sin(_ea) * (_pr + 4))
                        pygame.draw.line(screen, _br, (bx, by), (bx+_eox, by+_eoy), 1)
                elif _wid == 35:  # Napalm Launcher — fire glob with flame trail
                    _t = _ft * 0.03
                    if _dl:
                        te = b["pos"] - b["dir"] * 20
                        pygame.draw.line(screen, (120,30,0), (bx, by), (int(te.x+sx), int(te.y+sy)), 4)
                        pygame.draw.line(screen, (220,80,10), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                        # Flame flickers
                        for _ni in range(2):
                            _np = b["pos"] - b["dir"] * (6 + _ni * 8)
                            _nox = random.randint(-3, 3)
                            pygame.draw.circle(screen, (255,80+random.randint(0,60),0), (int(_np.x+sx)+_nox, int(_np.y+sy)), 2)
                    pygame.draw.circle(screen, (80,20,0), (bx, by), 10)
                    pygame.draw.circle(screen, _bc, (bx, by), 6)
                    pygame.draw.circle(screen, (255,160,40), (bx, by), 3)
                elif _wid == 37:  # Lightning Chain — yellow zigzag bolt
                    if _dl:
                        # Zigzag pattern
                        _zp = b["pos"]
                        _perp = pygame.Vector2(-b["dir"].y, b["dir"].x) * 4
                        for _zi in range(3):
                            _zn = b["pos"] - b["dir"] * (8 + _zi * 6) + _perp * (1 if _zi % 2 == 0 else -1)
                            pygame.draw.line(screen, _bc, (int(_zp.x+sx), int(_zp.y+sy)), (int(_zn.x+sx), int(_zn.y+sy)), 2)
                            _zp = _zn
                    # Sparks
                    for _si in range(2):
                        _sox = random.randint(-4, 4); _soy = random.randint(-4, 4)
                        pygame.draw.circle(screen, _br, (bx+_sox, by+_soy), 1)
                    pygame.draw.circle(screen, _bc, (bx, by), 4)
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 2)
                elif _wid == 38:  # Gatling Turret — rapid brass tracers
                    if _dl:
                        te = b["pos"] - b["dir"] * 12
                        pygame.draw.line(screen, (140,120,70), (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    pygame.draw.circle(screen, _bc, (bx, by), 3)
                    pygame.draw.circle(screen, _br, (bx, by), 2)
                    pygame.draw.circle(screen, (255,255,220), (bx, by), 1)
                # === ENHANCED DEFAULT RENDERS BY DAMAGE TYPE ===
                elif _dt == "KINETIC":
                    r = max(4, int(b.get("aoe", 0) / 16)) if b.get("aoe", 0) > 20 else 5
                    if _dl:
                        te = b["pos"] - b["dir"] * 22; te2 = b["pos"] - b["dir"] * 32
                        pygame.draw.line(screen, _vdim, (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), max(2, r-1))
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), max(2, r-1))
                    pygame.draw.circle(screen, _vdim, (bx, by), r + 6)
                    pygame.draw.circle(screen, _bc, (bx, by), r)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, r-2))
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _dt == "ENERGY":
                    r = max(4, int(b.get("aoe", 0) / 16)) if b.get("aoe", 0) > 20 else 6
                    _t = _ft * 0.006
                    _pulse = abs(math.sin(_t))
                    _er = r + int(_pulse * 2)
                    pygame.draw.circle(screen, _vdim, (bx, by), _er + 8)
                    pygame.draw.circle(screen, _dim, (bx, by), _er + 3)
                    if _dl:
                        te = b["pos"] - b["dir"] * 16
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    pygame.draw.circle(screen, _bc, (bx, by), _er)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, _er-2))
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                elif _dt == "EXPLOSIVE":
                    r = max(5, int(b.get("aoe", 0) / 14)) if b.get("aoe", 0) > 20 else 6
                    if _dl:
                        te = b["pos"] - b["dir"] * 16; te2 = b["pos"] - b["dir"] * 26
                        pygame.draw.line(screen, (255,60,10), (int(te.x+sx), int(te.y+sy)), (int(te2.x+sx), int(te2.y+sy)), max(2, r-2))
                        pygame.draw.line(screen, (255,120,30), (bx, by), (int(te.x+sx), int(te.y+sy)), max(2, r-1))
                    pygame.draw.circle(screen, _vdim, (bx, by), r + 7)
                    pygame.draw.circle(screen, _bc, (bx, by), r)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, r-2))
                    pygame.draw.circle(screen, (255,255,200), (bx, by), max(1, r-4))
                elif _dt == "ELEMENTAL":
                    r = max(4, int(b.get("aoe", 0) / 16)) if b.get("aoe", 0) > 20 else 5
                    _t = _ft * 0.012
                    for _i in range(3):
                        _ox = int(math.cos(_t + _i * 2.09) * 5); _oy = int(math.sin(_t + _i * 2.09) * 5)
                        pygame.draw.circle(screen, _dim, (bx+_ox, by+_oy), 2)
                    if _dl:
                        te = b["pos"] - b["dir"] * 14
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), 2)
                    pygame.draw.circle(screen, _vdim, (bx, by), r + 6)
                    pygame.draw.circle(screen, _bc, (bx, by), r)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, r-2))
                    pygame.draw.circle(screen, (255,255,255), (bx, by), 1)
                else:  # Fallback — bright generic
                    r = 5
                    if _dl:
                        te = b["pos"] - b["dir"] * 16
                        pygame.draw.line(screen, _dim, (bx, by), (int(te.x+sx), int(te.y+sy)), max(2, r-1))
                    pygame.draw.circle(screen, _vdim, (bx, by), r + 5)
                    pygame.draw.circle(screen, _bc, (bx, by), r)
                    pygame.draw.circle(screen, _br, (bx, by), max(2, r-2))
        # Enemy bullets - red with radial glow
        _enemy_glow_key = "__enemy_glow"
        if _enemy_glow_key not in self._glow_cache:
            _gs = pygame.Surface((22, 22), pygame.SRCALPHA)
            for _gi in range(10, 0, -2):
                _ga = int(70 * (_gi / 10) ** 2.5)
                pygame.draw.circle(_gs, (255, 50, 30, _ga), (11, 11), _gi)
            self._glow_cache[_enemy_glow_key] = _gs
        _eb_glow = self._glow_cache[_enemy_glow_key]
        for eb in self.enemy_bullets:
            ex, ey = int(eb["pos"].x+sx), int(eb["pos"].y+sy)
            ec = eb.get("color", ENEMY_COLOR)
            screen.blit(_eb_glow, (ex - 11, ey - 11))
            # Trail
            if eb["dir"].length() > 0:
                te = eb["pos"] - eb["dir"] * 6
                pygame.draw.line(screen, (ec[0]//3, ec[1]//3, ec[2]//3), (ex, ey), (int(te.x+sx), int(te.y+sy)), 1)
            pygame.draw.circle(screen, ec, (ex, ey), 3)
            pygame.draw.circle(screen, (min(255,ec[0]+100), min(255,ec[1]+60), min(255,ec[2]+60)), (ex, ey), 1)
        # Laser beam - layered glow effect (no full-screen surface)
        if self.laser_beam and self.laser_beam["life"] > 0:
            lc = self.laser_beam["color"]
            lw = self.laser_beam.get("width", 3)
            ls = (int(self.laser_beam["start"].x+sx), int(self.laser_beam["start"].y+sy))
            le = (int(self.laser_beam["end"].x+sx), int(self.laser_beam["end"].y+sy))
            _lb_br = (min(255,lc[0]+120), min(255,lc[1]+120), min(255,lc[2]+120))
            dim1 = (lc[0]//8, lc[1]//8, lc[2]//8)
            dim2 = (lc[0]//4, lc[1]//4, lc[2]//4)
            dim3 = (lc[0]//2, lc[1]//2, lc[2]//2)
            # Outer glow layers (widest to narrowest)
            pygame.draw.line(screen, dim1, ls, le, lw + 14)
            pygame.draw.line(screen, dim1, ls, le, lw + 10)
            pygame.draw.line(screen, dim2, ls, le, lw + 6)
            pygame.draw.line(screen, dim3, ls, le, lw + 3)
            # Core beam
            pygame.draw.line(screen, lc, ls, le, lw)
            # Bright center line
            pygame.draw.line(screen, _lb_br, ls, le, max(1, lw - 1))
            # White hot center
            pygame.draw.line(screen, (255,255,255), ls, le, max(1, lw - 3))
            # Node dots along beam for energy feel
            _lb_dx = le[0] - ls[0]; _lb_dy = le[1] - ls[1]
            _lb_len = max(1, int(math.hypot(_lb_dx, _lb_dy)))
            _lb_nodes = max(2, _lb_len // 40)
            for _lni in range(1, _lb_nodes):
                _lnf = _lni / _lb_nodes
                _lnx = int(ls[0] + _lb_dx * _lnf); _lny = int(ls[1] + _lb_dy * _lnf)
                pygame.draw.circle(screen, _lb_br, (_lnx, _lny), lw + 1)
            # Impact flash at end (larger, more dramatic)
            pygame.draw.circle(screen, dim2, le, lw + 10)
            pygame.draw.circle(screen, lc, le, lw + 6, 2)
            pygame.draw.circle(screen, (255,255,255), le, lw + 3)
            pygame.draw.circle(screen, _lb_br, le, lw + 1)
            # Muzzle flash at start
            pygame.draw.circle(screen, dim2, ls, lw + 4)
            pygame.draw.circle(screen, (255,255,255), ls, max(1, lw))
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
                # Chassis glow for visibility
                if not _cloaked:
                    c_data = CHASSIS.get(chassis_name, CHASSIS["Standard"])
                    gc = c_data["color"]
                    glow_r = 56
                    if not hasattr(self, '_cached_chassis_glow'):
                        self._cached_chassis_glow = pygame.Surface((glow_r*2, glow_r*2), pygame.SRCALPHA)
                    self._cached_chassis_glow.fill((0,0,0,0))
                    glow_surf = self._cached_chassis_glow
                    pulse = 0.6 + 0.4 * abs(math.sin(_ft * 0.003))
                    for r in range(glow_r, 2, -3):
                        a = int(100 * pulse * ((1.0 - r / glow_r) ** 1.5))
                        pygame.draw.circle(glow_surf, (gc[0], gc[1], gc[2], a), (glow_r, glow_r), r)
                    screen.blit(glow_surf, (px - glow_r, py - glow_r + 20))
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
            # Asteroid Drill active aura
            if self.drill_active > 0:
                dr_pulse = 0.5 + 0.5 * abs(math.sin(_ft * 0.012))
                dr_r = 52
                if not hasattr(self, '_cached_drill_aura'):
                    self._cached_drill_aura = pygame.Surface((dr_r*2, dr_r*2), pygame.SRCALPHA)
                self._cached_drill_aura.fill((0,0,0,0))
                dr_surf = self._cached_drill_aura
                for r in range(dr_r, 8, -4):
                    a = int(50 * dr_pulse * (1.0 - r / dr_r))
                    pygame.draw.circle(dr_surf, (255, 180, 60, a), (dr_r, dr_r), r)
                screen.blit(dr_surf, (px - dr_r, py - dr_r))
                # Spinning drill lines
                for i in range(4):
                    angle = _ft * 0.02 + i * 1.57
                    ex = px + math.cos(angle) * 35; ey = py + math.sin(angle) * 35
                    pygame.draw.line(screen, (255, 200, 80), (px, py), (int(ex), int(ey)), 2)
            # Adrenaline Rush active glow (draw directly)
            if getattr(self, "adrenaline_timer", 0) > 0:
                a_pulse = abs(math.sin(_ft * 0.008)) * 0.5 + 0.5
                c1 = (int(64*a_pulse), int(45*a_pulse), int(12*a_pulse))
                c2 = (int(76*a_pulse), int(66*a_pulse), int(24*a_pulse))
                pygame.draw.circle(screen, c1, (px, py), 22)
                pygame.draw.circle(screen, c2, (px, py), 18)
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
            # Ult active visual - rotating double ring
            if self.ult_active_timer > 0:
                t = _ft * 0.003
                for i in range(8):
                    a = t + i * 0.785
                    ox = int(math.cos(a) * 26); oy = int(math.sin(a) * 26)
                    pygame.draw.circle(screen, ULT_COLOR, (px+ox, py+oy), 2)
                pygame.draw.circle(screen, ULT_COLOR, (px, py), 30, 1)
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
        # Score label (dimmer)
        sl_s = f_small.render("SCORE", True, (100, 120, 150))
        screen.blit(sl_s, (12, 6))
        # Score value (bright, larger, clipped to avoid wave overlap)
        sv_s = f_big.render(score_str, True, CLR.TEXT)
        score_x = 12 + sl_s.get_width() + 10
        score_max_w = WIDTH // 2 - score_x - 80
        if sv_s.get_width() > score_max_w and score_max_w > 0:
            screen.blit(sv_s, (score_x, 2), pygame.Rect(0, 0, score_max_w, sv_s.get_height()))
        else:
            screen.blit(sv_s, (score_x, 2))
        # === WAVE — top center with bracket frame ===
        wave_str = f"WAVE {self.current_wave}"
        wave_num_s = f_big.render(wave_str, True, CLR.TEXT)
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
            # Panel background
            if not hasattr(self, '_cached_obj_panel_bg') or self._cached_obj_panel_bg.get_size() != (panel_w, panel_h):
                self._cached_obj_panel_bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            self._cached_obj_panel_bg.fill((0,0,0,0))
            obj_bg = self._cached_obj_panel_bg
            obj_bg.fill((6, 8, 16, int(190 * obj_fade)))
            screen.blit(obj_bg, (panel_x, panel_y))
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
                # Urgency pulse when low
                if pct < 0.25:
                    pulse = abs(math.sin(t_now * 0.012))
                    if not hasattr(self, '_cached_urg_pulse') or self._cached_urg_pulse.get_size() != (panel_w, panel_h):
                        self._cached_urg_pulse = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
                    self._cached_urg_pulse.fill((0,0,0,0))
                    urg = self._cached_urg_pulse
                    urg.fill((255, 0, 0, int(25 * pulse)))
                    screen.blit(urg, (panel_x, panel_y))
                    pygame.draw.rect(screen, (255, int(50 + 60 * pulse), int(50 + 60 * pulse)),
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
            # Full-width cinematic band
            band_h = 60
            if not hasattr(self, '_cached_wave_announce_band'):
                self._cached_wave_announce_band = pygame.Surface((WIDTH, band_h), pygame.SRCALPHA)
            self._cached_wave_announce_band.fill((0,0,0,0))
            band = self._cached_wave_announce_band
            for i in range(band_h // 2):
                frac = (1.0 - i / (band_h / 2.0)) ** 2
                ba = int(wa_vis * 50 * frac)
                pygame.draw.line(band, (accent_dim[0], accent_dim[1], accent_dim[2], ba),
                                 (0, band_h // 2 - i), (WIDTH, band_h // 2 - i))
                pygame.draw.line(band, (accent_dim[0], accent_dim[1], accent_dim[2], ba),
                                 (0, band_h // 2 + i), (WIDTH, band_h // 2 + i))
            screen.blit(band, (0, wa_cy - band_h // 2))
            # Sweep lines (top + bottom)
            wa_sw = int(WIDTH * 0.7 * wa_vis)
            for off, thick, alpha in [(26, 3, 200), (28, 1, 100), (-20, 2, 160), (-22, 1, 80)]:
                line_s = pygame.Surface((max(1, wa_sw), thick), pygame.SRCALPHA)
                line_s.fill((accent[0], accent[1], accent[2], int(alpha * wa_vis)))
                screen.blit(line_s, (wa_cx - wa_sw // 2, wa_cy + off))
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
            # Multi-direction glow
            for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, -2), (-2, 2), (2, 2)]:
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
            # Full-width glow band (radial gradient from center)
            band_h = 80
            if not hasattr(self, '_cached_obj_splash_band'):
                self._cached_obj_splash_band = pygame.Surface((WIDTH, band_h), pygame.SRCALPHA)
            self._cached_obj_splash_band.fill((0,0,0,0))
            band = self._cached_obj_splash_band
            for i in range(band_h // 2):
                frac = (1.0 - i / (band_h / 2.0)) ** 2
                ba = int(vis * 90 * frac)
                pygame.draw.line(band, (c[0] // 3, c[1] // 3, c[2] // 3, ba), (0, band_h // 2 - i), (WIDTH, band_h // 2 - i))
                pygame.draw.line(band, (c[0] // 3, c[1] // 3, c[2] // 3, ba), (0, band_h // 2 + i), (WIDTH, band_h // 2 + i))
            screen.blit(band, (0, sp_cy - band_h // 2))
            # Bright center core line
            if not hasattr(self, '_cached_core_line'):
                self._cached_core_line = pygame.Surface((WIDTH, 2), pygame.SRCALPHA)
            self._cached_core_line.fill((0,0,0,0))
            core_line = self._cached_core_line
            core_line.fill((c[0], c[1], c[2], int(vis * 80)))
            screen.blit(core_line, (0, sp_cy))
            # Horizontal sweep lines extending outward
            sw = int(WIDTH * 0.75 * min(1.0, intro_p * 2.0))
            for off, thick in [(-24, 1), (-16, 2), (16, 2), (24, 1)]:
                ls = pygame.Surface((max(1, sw), thick), pygame.SRCALPHA)
                ls.fill((c[0], c[1], c[2], int(vis * 110)))
                screen.blit(ls, (sp_cx - sw // 2, sp_cy + off))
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
            # Glow outline (8 directions)
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)]:
                screen.blit(txt_glow, (sp_tx + dx, sp_ty + dy))
            screen.blit(txt_core, (sp_tx, sp_ty))
            # Sparkle particles during intro
            if sp_t > 75:
                for i in range(10):
                    ang = t_now * 0.004 + i * 0.628
                    spx = sp_cx + int(math.cos(ang) * (sw // 2 + 15))
                    spy = sp_cy + int(math.sin(ang) * 14)
                    pygame.draw.circle(screen, (255, 255, 255), (spx, spy), random.randint(1, 3))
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
            cb_pulse = abs(math.sin(t_now * 0.008))
            # Background glow disc
            ring_r = 55 + int(12 * cb_pulse)
            glow_r = ring_r + 15
            gs = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
            for r_off in range(0, glow_r, 3):
                frac = (1.0 - r_off / glow_r) ** 2
                ga = int(20 * frac * (0.6 + 0.4 * cb_pulse))
                pygame.draw.circle(gs, (*tc_dim, ga), (glow_r, glow_r), glow_r - r_off)
            screen.blit(gs, (cb_cx - glow_r, cb_cy + 6 - glow_r))
            # Rings
            pygame.draw.circle(screen, tc_dim, (cb_cx, cb_cy + 6), ring_r, 2)
            pygame.draw.circle(screen, (tc_dim[0] // 2, tc_dim[1] // 2, tc_dim[2] // 2), (cb_cx, cb_cy + 6), max(1, ring_r + 8), 1)
            # Combo count text
            if not hasattr(self, '_f_combo'):
                self._f_combo = TF.TITLE_MD
            f_combo = self._f_combo
            combo_str = f"x{self.combo_count}"
            combo_s = f_combo.render(combo_str, True, CLR.TEXT)
            combo_g = f_combo.render(combo_str, True, tc)
            ctx = cb_cx - combo_s.get_width() // 2
            cty = cb_cy - 10
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1)]:
                screen.blit(combo_g, (ctx + dx, cty + dy))
            screen.blit(combo_s, (ctx, cty))
            # "COMBO" sub-label above
            if not hasattr(self, '_f_combo_lbl'):
                self._f_combo_lbl = TF.BODY_MICRO
            cl_s = self._f_combo_lbl.render("COMBO", True, tc)
            screen.blit(cl_s, (cb_cx - cl_s.get_width() // 2, cty - 16))
            # Tier name with scale burst
            if self.combo_tier_name:
                if not hasattr(self, '_f_tier'):
                    self._f_tier = TF.BODY_LG
                f_tier = self._f_tier
                tier_scale = 1.0 + max(0.0, (self.combo_display_timer - 60) / 30.0) * 0.4 if self.combo_display_timer > 60 else 1.0
                tier_s = f_tier.render(self.combo_tier_name, True, tc_bright)
                tier_g = f_tier.render(self.combo_tier_name, True, tc)
                if tier_scale > 1.01:
                    tnw, tnh = max(1, int(tier_s.get_width() * tier_scale)), max(1, int(tier_s.get_height() * tier_scale))
                    tier_s = pygame.transform.scale(tier_s, (tnw, tnh))
                    tier_g = pygame.transform.scale(tier_g, (tnw, tnh))
                ttx = cb_cx - tier_s.get_width() // 2
                tty = cb_cy + 20
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    screen.blit(tier_g, (ttx + dx, tty + dy))
                screen.blit(tier_s, (ttx, tty))
                # Screen-edge flares for RAMPAGE+ (x8+)
                if self.combo_count >= 8:
                    flare_a = int(50 * cb_pulse)
                    flare_h = 80
                    for edge_x, ew in [(0, 4), (WIDTH - 4, 4)]:
                        ef = pygame.Surface((ew, flare_h), pygame.SRCALPHA)
                        ef.fill((tc[0], tc[1], tc[2], flare_a))
                        screen.blit(ef, (edge_x, HEIGHT // 2 - flare_h // 2))
        # === LEFT STATUS PANEL — Tactical systems readout ===
        lpx, lpy = 8, 48; lpw, lph = 260, 188
        # Panel background
        if not hasattr(self, '_cached_left_panel_bg'):
            self._cached_left_panel_bg = pygame.Surface((lpw, lph), pygame.SRCALPHA)
        self._cached_left_panel_bg.fill((0,0,0,0))
        lp_bg = self._cached_left_panel_bg
        lp_bg.fill((6, 8, 16, 160))
        screen.blit(lp_bg, (lpx, lpy))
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
        _pb_bg = (20, 25, 35, 160) if not self.paused else (40, 50, 70, 200)
        if not hasattr(self, '_pb_surf'):
            self._pb_surf = pygame.Surface((_pb_r.w, _pb_r.h), pygame.SRCALPHA)
        self._pb_surf.fill(_pb_bg)
        screen.blit(self._pb_surf, (_pb_r.x, _pb_r.y))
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
            # Panel background
            if not hasattr(self, '_cached_mission_panel_bg'):
                self._cached_mission_panel_bg = pygame.Surface((mpw, mph), pygame.SRCALPHA)
            self._cached_mission_panel_bg.fill((0,0,0,0))
            mp_bg = self._cached_mission_panel_bg
            mp_bg.fill((6, 8, 16, 180))
            screen.blit(mp_bg, (mpx, mpy))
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
                if not hasattr(self, '_cached_weapon_slot_glow'):
                    self._cached_weapon_slot_glow = pygame.Surface((slot_w + 6, slot_h + 6), pygame.SRCALPHA)
                self._cached_weapon_slot_glow.fill((0,0,0,0))
                glow_s = self._cached_weapon_slot_glow
                glow_s.fill((*wc[:3], 30))
                screen.blit(glow_s, (sx - 3, slot_y - 3))
                pygame.draw.rect(screen, wc_dim, (sx, slot_y, slot_w, slot_h), 0, 4)
                pygame.draw.rect(screen, wc, (sx, slot_y, slot_w, 3), 0)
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
            if _ab_on and _ab_name == "SHIELD":
                _tb_pct = min(1.0, self.shield_timer / max(1, int(300 * getattr(self, '_shield_dur_mult', 1.0))))
                _tb_w = _ab_w - 6
                pygame.draw.rect(screen, (15, 18, 26), (_abtn_bx + 3, _abtn_y + _abtn_h - 4, _tb_w, 3), 0, 1)
                pygame.draw.rect(screen, _ab_col, (_abtn_bx + 3, _abtn_y + _abtn_h - 4, int(_tb_w * _tb_pct), 3), 0, 1)
            elif _ab_on and _ab_name == "PWR":
                _tb_pct = min(1.0, self.power_boost_timer / 600)
                _tb_w = _ab_w - 6
                pygame.draw.rect(screen, (15, 18, 26), (_abtn_bx + 3, _abtn_y + _abtn_h - 4, _tb_w, 3), 0, 1)
                pygame.draw.rect(screen, _ab_col, (_abtn_bx + 3, _abtn_y + _abtn_h - 4, int(_tb_w * _tb_pct), 3), 0, 1)
            elif _ab_name == "ULT" and not _ab_on and self.ult_meter < self.max_ult:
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
        # === WAVE CLEAR - Dramatic Sweep Animation (2 seconds only) ===
        if self.wave_phase == "explore" and self.wave_clear_timer > 0:
            wc_cx, wc_cy = WIDTH // 2, HEIGHT // 2 - 50
            pulse = abs(math.sin(t_now * 0.005))
            # Cache surfaces to avoid per-frame allocation
            if not hasattr(self, '_wc_band'):
                self._wc_sweep = pygame.Surface((WIDTH, 3), pygame.SRCALPHA)
                acc_w_c = int(WIDTH * 0.5)
                self._wc_acc = pygame.Surface((acc_w_c, 1), pygame.SRCALPHA)
                self._wc_font = TF.TITLE_LG
                self._wc_text_white = self._wc_font.render("WAVE CLEAR!", True, CLR.TEXT)
                # Pre-render band gradient at max intensity (pulse=1)
                self._wc_band = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
                for i in range(30):
                    frac = (1.0 - i / 30.0) ** 2
                    ba = int(50 * frac)
                    pygame.draw.line(self._wc_band, (20, 80, 30, ba), (0, 30 - i), (WIDTH, 30 - i))
                    pygame.draw.line(self._wc_band, (20, 80, 30, ba), (0, 30 + i), (WIDTH, 30 + i))
            # Sweeping horizontal light bar (moves up and down)
            sweep_y_off = int(math.sin(t_now * 0.003) * 25)
            self._wc_sweep.fill((80, 255, 120, int(60 + 40 * pulse)))
            screen.blit(self._wc_sweep, (0, wc_cy + sweep_y_off))
            # Wide glow band behind text (modulate cached band with pulse)
            self._wc_band.set_alpha(int(255 * (0.7 + 0.3 * pulse)))
            screen.blit(self._wc_band, (0, wc_cy - 20))
            # Horizontal accent lines
            acc_w = int(WIDTH * 0.5)
            self._wc_acc.fill((80, 255, 120, int(100 * pulse)))
            for off in [-22, 22]:
                screen.blit(self._wc_acc, (wc_cx - acc_w // 2, wc_cy + off))
            # Core text with glow
            wc_col = (int(100 + 155 * pulse), 255, int(100 + 155 * pulse))
            wc_g = self._wc_font.render("WAVE CLEAR!", True, wc_col)
            wtx = wc_cx - self._wc_text_white.get_width() // 2
            wty = wc_cy - self._wc_text_white.get_height() // 2
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                screen.blit(wc_g, (wtx + dx, wty + dy))
            screen.blit(self._wc_text_white, (wtx, wty))
            # Sparkle dots
            for i in range(6):
                ang = t_now * 0.003 + i * 1.047
                sx = wc_cx + int(math.cos(ang) * (acc_w // 2 + 20))
                sy = wc_cy + int(math.sin(ang) * 18)
                pygame.draw.circle(screen, (200, 255, 200), (sx, sy), 1 + int(pulse * 2))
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
