# -*- coding: utf-8 -*-
"""
Sprite Assignment Editor - Advanced tool for assigning sprite sheets to enemy classes.

Run:  python sprite_tester.py [optional_sheet.png]

Features:
  - Load sprite sheets via file picker or drag path
  - Draw custom borders on the sheet to define cells
  - Auto-assign cells to enemies by tier
  - Click to reassign, confirm, save
  - Export assigned sprites as PNGs
  - Loading indicator during processing
  - Fully clickable UI with buttons
"""
import pygame
import sys
import os
import json
import math
import threading
import tkinter as tk
from tkinter import filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sprite_sheet import load_sprite_sheet, _detect_bg_colors, scan_dividers

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
WIN_W, WIN_H = 1400, 800
BG_COLOR = (30, 30, 40)
PANEL_COLOR = (20, 20, 30)
PANEL_HOVER = (28, 28, 42)
BORDER_COLOR = (60, 70, 90)
TEXT_COLOR = (220, 230, 245)
DIM_COLOR = (140, 150, 170)
ACCENT_COLOR = (80, 180, 255)
WARN_COLOR = (255, 180, 80)
SUCCESS_COLOR = (80, 220, 120)
ERROR_COLOR = (255, 90, 90)
GRID_COLOR = (255, 80, 80)
DIVIDER_COLOR = (255, 220, 60)
CHECK_LIGHT = (60, 60, 70)
CHECK_DARK = (40, 40, 50)
CHECK_SIZE = 8
BTN_COLOR = (40, 50, 70)
BTN_HOVER = (55, 70, 100)
BTN_ACTIVE = (70, 90, 130)
TIER_COLORS = {
    1: (180, 255, 180), 2: (180, 220, 255), 3: (255, 220, 130),
    4: (255, 160, 100), 5: (255, 100, 100),
}
HEADER_COLOR = (100, 130, 180)

# Layout
SHEET_AREA = pygame.Rect(20, 40, 680, 460)
PREVIEW_AREA = pygame.Rect(720, 40, 300, 220)
GAME_PREVIEW_AREA = pygame.Rect(720, 268, 300, 130)
ENEMY_LIST_AREA = pygame.Rect(1040, 40, 340, 700)
TOOLBAR_Y = 510
CELLS_Y = 600
BUTTONS_AREA = pygame.Rect(720, 406, 300, 100)
GAME_BG_COLOR = (10, 12, 18)  # dark space background for game preview

# Paths
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SHEET = os.path.join(_BASE_DIR, "images", "blueprints", "enemies", "pirates.png")
ASSIGNMENTS_FILE = os.path.join(_BASE_DIR, "sprite_assignments.json")
EXPORT_DIR_ENEMIES = os.path.join(_BASE_DIR, "images", "sprites", "enemies")
EXPORT_DIR_BOSSES = os.path.join(_BASE_DIR, "images", "sprites", "bosses")

# Default border colors (overridden by sprite_assignments.json master_sheet config)
DEFAULT_BORDER_COLOR = (139, 60, 25)
DEFAULT_BORDER_TOLERANCE = 45
DEFAULT_BG_COLOR = (0, 255, 0)
DEFAULT_BG_TOLERANCE = 45
DEFAULT_GREEN_HEURISTIC = 80


def _get_enemy_list():
    """Build sorted list of (key, name, behavior, category) from settings."""
    try:
        from settings import ENEMY_TYPES, BOSS_TYPES, PIRATE_VARIANTS
    except ImportError:
        return []
    _result = []
    for _tier in range(1, 6):
        _es = [(k, v) for k, v in ENEMY_TYPES.items()
               if v.get("tier") == _tier and k not in PIRATE_VARIANTS]
        _es.sort(key=lambda x: x[1].get("unlock_wave", 0))
        for _k, _v in _es:
            _result.append((_k, _v.get("name", _k), _v.get("behavior", "?"), f"TIER {_tier}"))
    for _k in PIRATE_VARIANTS:
        if _k in ENEMY_TYPES:
            _v = ENEMY_TYPES[_k]
            _result.append((_k, _v.get("name", _k), _v.get("behavior", "?"), "PIRATES"))
    for _k in sorted(BOSS_TYPES.keys(), key=lambda k: BOSS_TYPES[k].get("wave", 0)):
        _v = BOSS_TYPES[_k]
        _result.append((_k, _k, _v.get("armor", "?"), "BOSSES"))
    return _result


# ---------------------------------------------------------------------------
# Button helper
# ---------------------------------------------------------------------------
class Button:
    """Simple clickable button."""
    def __init__(self, x, y, w, h, label, color=None, font=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.color = color or BTN_COLOR
        self.font = font
        self.hovered = False
        self.active = False  # toggled/pressed state

    def draw(self, screen, font):
        _f = self.font or font
        _bg = BTN_ACTIVE if self.active else (BTN_HOVER if self.hovered else self.color)
        pygame.draw.rect(screen, _bg, self.rect, border_radius=4)
        _bc = ACCENT_COLOR if self.active else (TEXT_COLOR if self.hovered else BORDER_COLOR)
        pygame.draw.rect(screen, _bc, self.rect, 1, border_radius=4)
        _tc = TEXT_COLOR if self.hovered or self.active else DIM_COLOR
        _txt = _f.render(self.label, True, _tc)
        screen.blit(_txt, (self.rect.centerx - _txt.get_width() // 2,
                            self.rect.centery - _txt.get_height() // 2))

    def check_hover(self, mx, my):
        self.hovered = self.rect.collidepoint(mx, my)
        return self.hovered

    def clicked(self, mx, my):
        return self.rect.collidepoint(mx, my)


# ---------------------------------------------------------------------------
# Main editor class
# ---------------------------------------------------------------------------
class SpriteTester:
    """Advanced Sprite Assignment Editor."""

    def __init__(self, sheet_path=None):
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Sprite Assignment Editor")
        self.clock = pygame.time.Clock()
        self.running = True

        # Fonts
        self._font_lg = pygame.font.SysFont("consolas", 20)
        self._font_md = pygame.font.SysFont("consolas", 16)
        self._font_sm = pygame.font.SysFont("consolas", 13)
        self._font_xs = pygame.font.SysFont("consolas", 11)

        # Master sheet config (loaded from sprite_assignments.json v2)
        self._master_cfg = {}
        self._active_border_color = DEFAULT_BORDER_COLOR
        self._active_border_tolerance = DEFAULT_BORDER_TOLERANCE

        # Sheet state
        self.sheet_path = sheet_path or DEFAULT_SHEET
        self.sheet_surface = None
        self.cols = 6
        self.rows = 7
        self.bg_tolerance = DEFAULT_BG_TOLERANCE
        self.bg_mode = "auto"
        self.border_removal = True
        self.cells = []
        self.selected_cell = 0
        self.detected_colors = []

        # Manual dividers (pixel positions on the RAW sheet)
        self.h_dividers = []  # horizontal divider y-positions (sheet pixels)
        self.v_dividers = []  # vertical divider x-positions (sheet pixels)
        self.draw_mode = "grid"  # "grid" or "draw" (manual dividers)
        self._drag_divider = None  # ("h"|"v", idx) during drag

        # Loading state
        self._loading = False
        self._loading_msg = ""
        self._loading_frame = 0

        # Input state
        self.input_active = None
        self.input_text = ""
        self.status_msg = ""
        self.status_timer = 0

        # Focus
        self.focus = "sheet"

        # Enemy list
        self.enemy_list = _get_enemy_list()
        self.selected_enemy_idx = 0
        self.enemy_scroll = 0
        self._enemy_row_h = 24
        self._enemy_visible_rows = 0

        # Assignments
        self.assignments = {}
        self.boss_assignments = {}
        self.assignment_sprites = {}

        # Buttons
        self._init_buttons()

        # Load config first (sets sheet path, grid, colors from v2 JSON)
        self._load_config_from_file()
        self._load_sheet()
        self._load_assignments_from_file()

    # -----------------------------------------------------------------
    # Buttons setup
    # -----------------------------------------------------------------
    def _init_buttons(self):
        _bx = BUTTONS_AREA.x
        _by = BUTTONS_AREA.y
        _bw = 92
        _bh = 22
        _gap = 4
        _col2 = _bx + _bw + _gap
        _col3 = _col2 + _bw + _gap

        self.btn_open = Button(_bx, _by, _bw, _bh, "Open File")
        self.btn_reload = Button(_col2, _by, _bw, _bh, "Reload")
        self.btn_mode = Button(_col3, _by, _bw, _bh, "Mode: AUTO")

        _r2 = _by + _bh + _gap
        self.btn_border = Button(_bx, _r2, _bw, _bh, "Border: ON")
        self.btn_border.active = True
        self.btn_tol_down = Button(_col2, _r2, 40, _bh, "Tol-")
        self.btn_tol_up = Button(_col2 + 46, _r2, 40, _bh, "Tol+")
        self.btn_draw_mode = Button(_col3, _r2, _bw, _bh, "Mode: Grid")

        _r3 = _r2 + _bh + _gap
        self.btn_assign = Button(_bx, _r3, 58, _bh, "Assign")
        self.btn_unassign = Button(_bx + 62, _r3, 62, _bh, "Unassign")
        self.btn_auto_assign = Button(_bx + 128, _r3, 48, _bh, "Auto")
        self.btn_save = Button(_bx + 180, _r3, 48, _bh, "Save")
        self.btn_load = Button(_bx + 232, _r3, 48, _bh, "Load")

        _r4 = _r3 + _bh + _gap
        self.btn_clear_div = Button(_bx, _r4, 80, _bh, "Clear Lines")

        # Cols/Rows clickable
        self._cols_rect = pygame.Rect(0, 0, 0, 0)  # set during draw
        self._rows_rect = pygame.Rect(0, 0, 0, 0)

        self._all_buttons = [
            self.btn_open, self.btn_reload, self.btn_mode,
            self.btn_border, self.btn_tol_down, self.btn_tol_up, self.btn_draw_mode,
            self.btn_assign, self.btn_unassign, self.btn_auto_assign,
            self.btn_save, self.btn_load, self.btn_clear_div,
        ]

    def _update_button_labels(self):
        self.btn_mode.label = f"BG: {self.bg_mode.upper()}"
        self.btn_border.label = f"Border: {'ON' if self.border_removal else 'OFF'}"
        self.btn_border.active = self.border_removal
        self.btn_draw_mode.label = f"Mode: {'Draw' if self.draw_mode == 'draw' else 'Grid'}"
        self.btn_draw_mode.active = (self.draw_mode == "draw")

    # -----------------------------------------------------------------
    # Status / Loading
    # -----------------------------------------------------------------
    def _set_status(self, msg, duration=180):
        self.status_msg = msg
        self.status_timer = duration

    def _show_loading(self, msg="Loading..."):
        self._loading = True
        self._loading_msg = msg
        self._loading_frame = 0
        self._draw_loading()
        pygame.display.flip()

    def _hide_loading(self):
        self._loading = False

    def _draw_loading(self):
        """Draw loading overlay with spinner."""
        if not self._loading:
            return
        # Semi-transparent overlay
        _overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        _overlay.fill((0, 0, 0, 140))
        self.screen.blit(_overlay, (0, 0))

        # Spinner
        _cx, _cy = WIN_W // 2, WIN_H // 2 - 20
        _t = pygame.time.get_ticks() / 1000.0
        for _i in range(8):
            _angle = math.radians(_i * 45) + _t * 4
            _r = 20
            _x = _cx + math.cos(_angle) * _r
            _y = _cy + math.sin(_angle) * _r
            _alpha = int(255 * ((_i + int(_t * 8)) % 8) / 8)
            _col = (ACCENT_COLOR[0], ACCENT_COLOR[1], ACCENT_COLOR[2])
            _sz = 3 + (2 if (_i + int(_t * 8)) % 8 == 7 else 0)
            pygame.draw.circle(self.screen, _col, (int(_x), int(_y)), _sz)

        # Message
        _txt = self._font_md.render(self._loading_msg, True, TEXT_COLOR)
        self.screen.blit(_txt, (_cx - _txt.get_width() // 2, _cy + 40))

    # -----------------------------------------------------------------
    # File picker
    # -----------------------------------------------------------------
    def _open_file_dialog(self):
        _root = tk.Tk()
        _root.withdraw()
        _root.attributes("-topmost", True)
        _initial = os.path.dirname(self.sheet_path) if self.sheet_path else _BASE_DIR
        _path = filedialog.askopenfilename(
            title="Open Sprite Sheet", initialdir=_initial,
            filetypes=[("PNG files", "*.png"), ("All images", "*.png;*.jpg;*.bmp;*.gif"),
                       ("All files", "*.*")]
        )
        _root.destroy()
        if _path:
            self.sheet_path = _path
            self.h_dividers = []
            self.v_dividers = []
            self._load_sheet()

    # -----------------------------------------------------------------
    # Config loading (v2 format from sprite_assignments.json)
    # -----------------------------------------------------------------
    def _load_config_from_file(self):
        """Read master_sheet config to set sheet path, grid, and colors."""
        if not os.path.isfile(ASSIGNMENTS_FILE):
            return
        try:
            with open(ASSIGNMENTS_FILE, "r") as f:
                _data = json.load(f)
            self._master_cfg = _data
            _ms = _data.get("master_sheet", {})
            if not _ms:
                return
            _path = _ms.get("path", "")
            if _path:
                _full = os.path.join(_BASE_DIR, _path)
                if os.path.isfile(_full):
                    self.sheet_path = _full
            self.cols = _ms.get("cols", self.cols)
            self.rows = _ms.get("rows", self.rows)
            self.bg_tolerance = _ms.get("bg_tolerance", self.bg_tolerance)
            _bc = _ms.get("border_color")
            if _bc and isinstance(_bc, list) and len(_bc) == 3:
                self._active_border_color = tuple(_bc)
            _bt = _ms.get("border_tolerance")
            if _bt:
                self._active_border_tolerance = _bt
        except Exception as e:
            print(f"[sprite_tester] Config load error: {e}")

    # -----------------------------------------------------------------
    # Sheet loading
    # -----------------------------------------------------------------
    def _load_sheet(self):
        self._show_loading("Loading sprite sheet...")

        if not os.path.isfile(self.sheet_path):
            self._set_status(f"File not found: {self.sheet_path}")
            self.sheet_surface = None
            self.cells = []
            self._hide_loading()
            return

        try:
            self.sheet_surface = pygame.image.load(self.sheet_path).convert_alpha()
        except Exception as e:
            self._set_status(f"Load error: {e}")
            self.sheet_surface = None
            self.cells = []
            self._hide_loading()
            return

        self._extract_cells()
        self._hide_loading()

    def _extract_cells(self):
        """Extract cells from sheet using current grid/divider settings."""
        if not self.sheet_surface:
            return

        _border_kw = {}
        if self.border_removal:
            _border_kw["border_color"] = self._active_border_color
            _border_kw["border_tolerance"] = self._active_border_tolerance

        if self.draw_mode == "draw" and (self.h_dividers or self.v_dividers):
            # Manual dividers: extract cells from drawn borders
            self.cells = self._extract_from_dividers()
        elif self.bg_mode == "raw":
            _w, _h = self.sheet_surface.get_size()
            _cw = _w // max(1, self.cols)
            _ch = _h // max(1, self.rows)
            self.cells = []
            for _r in range(self.rows):
                for _c in range(self.cols):
                    _rect = pygame.Rect(_c * _cw, _r * _ch, _cw, _ch)
                    _cell = self.sheet_surface.subsurface(_rect).copy()
                    self.cells.append((_r, _c, _cell))
        elif self.bg_mode == "auto":
            result = load_sprite_sheet(self.sheet_path, cols=self.cols, rows=self.rows,
                                       auto_detect_bg=True, bg_tolerance=self.bg_tolerance,
                                       crop=False, padding=0, **_border_kw)
            self.cells = result if result else []
        elif self.bg_mode == "green":
            result = load_sprite_sheet(self.sheet_path, cols=self.cols, rows=self.rows,
                                       sprite_bg=(0, 255, 0), bg_tolerance=self.bg_tolerance,
                                       crop=False, padding=0, **_border_kw)
            self.cells = result if result else []

        # Detect BG colors
        self.detected_colors = []
        for _r, _c, _surf in self.cells:
            _colors = _detect_bg_colors(_surf, scan_rows=3, bucket_size=16, top_n=2)
            self.detected_colors.append(_colors)

        if self.cells:
            self.selected_cell = min(self.selected_cell, len(self.cells) - 1)
        else:
            self.selected_cell = 0

        self._set_status(f"Loaded: {os.path.basename(self.sheet_path)} ({len(self.cells)} cells)")

    def _extract_from_dividers(self):
        """Extract cells using manually drawn dividers."""
        if not self.sheet_surface:
            return []
        _sw, _sh = self.sheet_surface.get_size()

        # Build sorted boundary lists
        _xs = sorted(set([0] + self.v_dividers + [_sw]))
        _ys = sorted(set([0] + self.h_dividers + [_sh]))

        _cells = []
        for _ri in range(len(_ys) - 1):
            for _ci in range(len(_xs) - 1):
                _x0, _x1 = _xs[_ci], _xs[_ci + 1]
                _y0, _y1 = _ys[_ri], _ys[_ri + 1]
                _w = _x1 - _x0
                _h = _y1 - _y0
                if _w < 4 or _h < 4:
                    continue
                _rect = pygame.Rect(_x0, _y0, _w, _h)
                _cell = self.sheet_surface.subsurface(_rect).copy()

                # Apply BG removal to drawn-mode cells too
                if self.bg_mode != "raw":
                    _det = _detect_bg_colors(_cell, scan_rows=3, bucket_size=16, top_n=2)
                    if _det:
                        from sprite_sheet import _clean_cell_detected, _clean_cell
                        _clean_cell_detected(_cell, _det, self.bg_tolerance)
                    if self.border_removal:
                        from sprite_sheet import _clean_cell
                        _clean_cell(_cell, sprite_bg=None, bg_tolerance=0,
                                    border_color=self._active_border_color,
                                    border_tolerance=self._active_border_tolerance,
                                    green_heuristic=0)

                # Skip empty cells
                _mask = pygame.mask.from_surface(_cell, 10)
                if _mask.count() < 4:
                    continue

                _cells.append((_ri, _ci, _cell))

        return _cells

    # -----------------------------------------------------------------
    # Sheet coordinate helpers
    # -----------------------------------------------------------------
    def _get_sheet_transform(self):
        """Get (dx, dy, scale, dw, dh) for the sheet view."""
        if not self.sheet_surface:
            return 0, 0, 1.0, 0, 0
        _sw, _sh = self.sheet_surface.get_size()
        _scale = min((SHEET_AREA.w - 10) / _sw, (SHEET_AREA.h - 10) / _sh)
        _dw, _dh = int(_sw * _scale), int(_sh * _scale)
        _dx = SHEET_AREA.x + (SHEET_AREA.w - _dw) // 2
        _dy = SHEET_AREA.y + (SHEET_AREA.h - _dh) // 2
        return _dx, _dy, _scale, _dw, _dh

    def _screen_to_sheet(self, mx, my):
        """Convert screen coords to sheet pixel coords. Returns (sx, sy) or None."""
        _dx, _dy, _scale, _dw, _dh = self._get_sheet_transform()
        _sx = (mx - _dx) / _scale
        _sy = (my - _dy) / _scale
        _sw, _sh = self.sheet_surface.get_size()
        if 0 <= _sx < _sw and 0 <= _sy < _sh:
            return int(_sx), int(_sy)
        return None

    def _sheet_to_screen(self, sx, sy):
        """Convert sheet pixel coords to screen coords."""
        _dx, _dy, _scale, _, _ = self._get_sheet_transform()
        return int(_dx + sx * _scale), int(_dy + sy * _scale)

    # -----------------------------------------------------------------
    # Assignment logic
    # -----------------------------------------------------------------
    def _assign_current(self):
        if not self.cells or self.selected_cell >= len(self.cells):
            self._set_status("No cell selected")
            return
        if not self.enemy_list or self.selected_enemy_idx >= len(self.enemy_list):
            self._set_status("No enemy selected")
            return

        _key, _name, _beh, _cat = self.enemy_list[self.selected_enemy_idx]
        _row, _col, _surf = self.cells[self.selected_cell]

        _is_boss = (_cat == "BOSSES")
        # v2 format: simple {row, col} assignments
        _assignment = {"row": _row, "col": _col}

        if _is_boss:
            self.boss_assignments[_key] = _assignment
        else:
            self.assignments[_key] = _assignment

        self.assignment_sprites[_key] = pygame.transform.scale(_surf.copy(), (24, 24))
        self._set_status(f"Assigned cell ({_row},{_col}) -> {_name}")

    def _unassign_current(self):
        if not self.enemy_list or self.selected_enemy_idx >= len(self.enemy_list):
            return
        _key, _name, _, _cat = self.enemy_list[self.selected_enemy_idx]
        if _cat == "BOSSES":
            self.boss_assignments.pop(_key, None)
        else:
            self.assignments.pop(_key, None)
        self.assignment_sprites.pop(_key, None)
        self._set_status(f"Unassigned {_name}")

    def _auto_assign(self):
        """Auto-assign cells to enemies sequentially by tier order."""
        if not self.cells:
            self._set_status("No cells to assign")
            return

        _count = 0
        for _ci, (_row, _col, _surf) in enumerate(self.cells):
            if _ci >= len(self.enemy_list):
                break
            _key, _name, _beh, _cat = self.enemy_list[_ci]
            _is_boss = (_cat == "BOSSES")
            # v2 format: simple {row, col}
            _assignment = {"row": _row, "col": _col}

            if _is_boss:
                self.boss_assignments[_key] = _assignment
            else:
                self.assignments[_key] = _assignment
            self.assignment_sprites[_key] = pygame.transform.scale(_surf.copy(), (24, 24))
            _count += 1

        self._set_status(f"Auto-assigned {_count} cells to enemies")

    # -----------------------------------------------------------------
    # Save / Load / Export
    # -----------------------------------------------------------------
    def _save_assignments(self):
        self._show_loading("Saving and exporting...")
        _rel_path = os.path.relpath(self.sheet_path, _BASE_DIR).replace("\\", "/")
        _data = {
            "version": 2,
            "master_sheet": {
                "path": _rel_path,
                "cols": self.cols,
                "rows": self.rows,
                "sprite_bg": list(DEFAULT_BG_COLOR),
                "bg_tolerance": self.bg_tolerance,
                "green_heuristic": DEFAULT_GREEN_HEURISTIC,
                "border_color": list(self._active_border_color),
                "border_tolerance": self._active_border_tolerance,
                "sheet_hash": "",
            },
            "assignments": self.assignments,
            "boss_assignments": self.boss_assignments,
        }
        # Preserve existing master_sheet config values we didn't change
        if self._master_cfg:
            _ms = self._master_cfg.get("master_sheet", {})
            if _ms.get("sheet_hash"):
                _data["master_sheet"]["sheet_hash"] = _ms["sheet_hash"]
        with open(ASSIGNMENTS_FILE, "w") as f:
            json.dump(_data, f, indent=4)

        _exported = self._export_sprite_pngs()
        _total = len(self.assignments) + len(self.boss_assignments)
        self._hide_loading()
        self._set_status(f"Saved {_total} assignments, exported {_exported} PNGs")

    def _export_sprite_pngs(self):
        os.makedirs(EXPORT_DIR_ENEMIES, exist_ok=True)
        os.makedirs(EXPORT_DIR_BOSSES, exist_ok=True)

        # Load the master sheet cells using current config
        _kw = {
            "cols": self.cols, "rows": self.rows,
            "sprite_bg": DEFAULT_BG_COLOR,
            "bg_tolerance": self.bg_tolerance,
            "green_heuristic": DEFAULT_GREEN_HEURISTIC,
            "border_color": self._active_border_color,
            "border_tolerance": self._active_border_tolerance,
            "crop": True, "padding": 1,
        }
        _cells = load_sprite_sheet(self.sheet_path, **_kw)
        if not _cells:
            return 0

        # Build (row, col) -> surface map
        _cell_map = {}
        for _ri, _ci, _surf in _cells:
            _cell_map[(_ri, _ci)] = _surf

        _count = 0
        _all = {}
        for _k, _v in self.assignments.items():
            _all[_k] = (_v, EXPORT_DIR_ENEMIES)
        for _k, _v in self.boss_assignments.items():
            _all[_k] = (_v, EXPORT_DIR_BOSSES)

        for _key, (_asgn, _export_dir) in _all.items():
            _cell_key = (_asgn["row"], _asgn["col"])
            if _cell_key in _cell_map:
                _out = os.path.join(_export_dir, f"{_key}.png")
                pygame.image.save(_cell_map[_cell_key], _out)
                _count += 1
        return _count

    def _load_assignments_from_file(self):
        if not os.path.isfile(ASSIGNMENTS_FILE):
            return
        try:
            self._show_loading("Loading assignments...")
            with open(ASSIGNMENTS_FILE, "r") as f:
                _data = json.load(f)
            self._master_cfg = _data
            self.assignments = _data.get("assignments", {})
            self.boss_assignments = _data.get("boss_assignments", {})

            # v2 format: read master_sheet config for grid/color settings
            _ms = _data.get("master_sheet", {})
            if _ms:
                _path = _ms.get("path", "")
                if _path:
                    _full = os.path.join(_BASE_DIR, _path)
                    if os.path.isfile(_full):
                        self.sheet_path = _full
                self.cols = _ms.get("cols", self.cols)
                self.rows = _ms.get("rows", self.rows)
                self.bg_tolerance = _ms.get("bg_tolerance", self.bg_tolerance)
                _bc = _ms.get("border_color")
                if _bc and isinstance(_bc, list) and len(_bc) == 3:
                    self._active_border_color = tuple(_bc)
                _bt = _ms.get("border_tolerance")
                if _bt:
                    self._active_border_tolerance = _bt

            self._rebuild_assignment_sprites()
            _total = len(self.assignments) + len(self.boss_assignments)
            self._hide_loading()
            self._set_status(f"Loaded {_total} assignments (v{_data.get('version', '?')})")
        except Exception as e:
            self._hide_loading()
            self._set_status(f"Load error: {e}")

    def _rebuild_assignment_sprites(self):
        self.assignment_sprites = {}
        _all = {**self.assignments, **self.boss_assignments}
        if not _all:
            return

        # Try loading cached PNGs first (fast path)
        _missing = []
        for _key, _asgn in _all.items():
            _is_boss = _key in self.boss_assignments
            _dir = EXPORT_DIR_BOSSES if _is_boss else EXPORT_DIR_ENEMIES
            _png = os.path.join(_dir, f"{_key}.png")
            if os.path.isfile(_png):
                try:
                    _s = pygame.image.load(_png).convert_alpha()
                    self.assignment_sprites[_key] = pygame.transform.scale(_s, (24, 24))
                    continue
                except Exception:
                    pass
            _missing.append((_key, _asgn))

        # For missing PNGs, extract from current sheet
        if _missing and os.path.isfile(self.sheet_path):
            _kw = {
                "cols": self.cols, "rows": self.rows,
                "sprite_bg": DEFAULT_BG_COLOR,
                "bg_tolerance": self.bg_tolerance,
                "green_heuristic": DEFAULT_GREEN_HEURISTIC,
                "border_color": self._active_border_color,
                "border_tolerance": self._active_border_tolerance,
                "crop": True, "padding": 1,
            }
            _cells = load_sprite_sheet(self.sheet_path, **_kw)
            if _cells:
                _cell_map = {}
                for _r, _c, _s in _cells:
                    _cell_map[(_r, _c)] = _s
                for _key, _asgn in _missing:
                    _cell_key = (_asgn.get("row", -1), _asgn.get("col", -1))
                    if _cell_key in _cell_map:
                        self.assignment_sprites[_key] = pygame.transform.scale(
                            _cell_map[_cell_key], (24, 24))

    # -----------------------------------------------------------------
    # Drawing helpers
    # -----------------------------------------------------------------
    def _draw_checkerboard(self, rect):
        for _y in range(rect.y, rect.y + rect.h, CHECK_SIZE):
            for _x in range(rect.x, rect.x + rect.w, CHECK_SIZE):
                _even = ((_x - rect.x) // CHECK_SIZE + (_y - rect.y) // CHECK_SIZE) % 2 == 0
                _col = CHECK_LIGHT if _even else CHECK_DARK
                _r = pygame.Rect(_x, _y, min(CHECK_SIZE, rect.right - _x),
                                 min(CHECK_SIZE, rect.bottom - _y))
                pygame.draw.rect(self.screen, _col, _r)

    # -----------------------------------------------------------------
    # Drawing: Sheet view
    # -----------------------------------------------------------------
    def _draw_sheet_view(self):
        _area = SHEET_AREA
        pygame.draw.rect(self.screen, PANEL_COLOR, _area)
        _bord = ACCENT_COLOR if self.focus == "sheet" else BORDER_COLOR
        pygame.draw.rect(self.screen, _bord, _area, 1)

        if not self.sheet_surface:
            _t1 = self._font_md.render("No sheet loaded", True, DIM_COLOR)
            _t2 = self._font_sm.render("Click 'Open File' or press [O]", True, ACCENT_COLOR)
            self.screen.blit(_t1, (_area.centerx - _t1.get_width() // 2, _area.centery - 12))
            self.screen.blit(_t2, (_area.centerx - _t2.get_width() // 2, _area.centery + 10))
            return

        _dx, _dy, _scale, _dw, _dh = self._get_sheet_transform()
        _sheet_rect = pygame.Rect(_dx, _dy, _dw, _dh)
        self._draw_checkerboard(_sheet_rect)
        _scaled = pygame.transform.scale(self.sheet_surface, (_dw, _dh))
        self.screen.blit(_scaled, (_dx, _dy))

        # Draw mode indicator
        if self.draw_mode == "draw":
            _mode_lbl = self._font_xs.render("DRAW MODE: Click to add dividers, right-click to remove",
                                              True, DIVIDER_COLOR)
            self.screen.blit(_mode_lbl, (_area.x + 4, _area.y + 2))

        if self.draw_mode == "grid" and self.cols > 0 and self.rows > 0:
            # Standard grid overlay
            _cw = _dw / self.cols
            _ch = _dh / self.rows
            for _c in range(1, self.cols):
                _lx = int(_dx + _c * _cw)
                pygame.draw.line(self.screen, GRID_COLOR, (_lx, _dy), (_lx, _dy + _dh), 1)
            for _r in range(1, self.rows):
                _ly = int(_dy + _r * _ch)
                pygame.draw.line(self.screen, GRID_COLOR, (_dx, _ly), (_dx + _dw, _ly), 1)

            # Highlight selected cell
            if self.cells and 0 <= self.selected_cell < len(self.cells):
                _sr, _sc, _ = self.cells[self.selected_cell]
                _sel_r = pygame.Rect(int(_dx + _sc * _cw), int(_dy + _sr * _ch),
                                     int(_cw), int(_ch))
                pygame.draw.rect(self.screen, ACCENT_COLOR, _sel_r, 2)

            # Cell labels + assignment markers
            self._draw_cell_labels(_dx, _dy, _cw, _ch)

        elif self.draw_mode == "draw":
            # Draw manual dividers
            _sw, _sh = self.sheet_surface.get_size()
            for _hd in self.h_dividers:
                _sy = int(_dy + _hd * _scale)
                pygame.draw.line(self.screen, DIVIDER_COLOR, (_dx, _sy), (_dx + _dw, _sy), 2)
            for _vd in self.v_dividers:
                _sx = int(_dx + _vd * _scale)
                pygame.draw.line(self.screen, DIVIDER_COLOR, (_sx, _dy), (_sx, _dy + _dh), 2)

            # Highlight selected cell from drawn dividers
            if self.cells and 0 <= self.selected_cell < len(self.cells):
                _xs = sorted(set([0] + self.v_dividers + [_sw]))
                _ys = sorted(set([0] + self.h_dividers + [_sh]))
                _sr, _sc, _ = self.cells[self.selected_cell]
                if _sr < len(_ys) - 1 and _sc < len(_xs) - 1:
                    _rx = int(_dx + _xs[_sc] * _scale)
                    _ry = int(_dy + _ys[_sr] * _scale)
                    _rw = int((_xs[_sc + 1] - _xs[_sc]) * _scale)
                    _rrh = int((_ys[_sr + 1] - _ys[_sr]) * _scale)
                    pygame.draw.rect(self.screen, ACCENT_COLOR, (_rx, _ry, _rw, _rrh), 2)

    def _draw_cell_labels(self, dx, dy, cw, ch):
        """Draw cell numbers and assignment markers on grid mode."""
        _all_asgn = {**self.assignments, **self.boss_assignments}
        _cell_asgn = {}
        for _ak, _av in _all_asgn.items():
            if "row" in _av and "col" in _av:
                _cell_asgn[(_av["row"], _av["col"])] = _ak

        for _i, (_r, _c, _) in enumerate(self.cells):
            _cx = int(dx + _c * cw + 4)
            _cy = int(dy + _r * ch + 2)
            _lbl = self._font_sm.render(str(_i), True,
                ACCENT_COLOR if _i == self.selected_cell else DIM_COLOR)
            self.screen.blit(_lbl, (_cx, _cy))

            _ak = _cell_asgn.get((_r, _c))
            if _ak:
                _ax = int(dx + (_c + 1) * cw - 8)
                _ay = int(dy + (_r + 1) * ch - 8)
                pygame.draw.circle(self.screen, SUCCESS_COLOR, (_ax, _ay), 4)
                _al = self._font_xs.render(_ak[:6], True, SUCCESS_COLOR)
                self.screen.blit(_al, (_ax - _al.get_width(), _ay - 14))

    # -----------------------------------------------------------------
    # Drawing: Preview
    # -----------------------------------------------------------------
    def _draw_preview(self):
        pygame.draw.rect(self.screen, PANEL_COLOR, PREVIEW_AREA)
        pygame.draw.rect(self.screen, BORDER_COLOR, PREVIEW_AREA, 1)

        _title = self._font_md.render(f"Cell {self.selected_cell}", True, ACCENT_COLOR)
        self.screen.blit(_title, (PREVIEW_AREA.x + 8, PREVIEW_AREA.y + 4))

        if not self.cells or self.selected_cell >= len(self.cells):
            _txt = self._font_md.render("No cell selected", True, DIM_COLOR)
            self.screen.blit(_txt, (PREVIEW_AREA.centerx - _txt.get_width() // 2,
                                     PREVIEW_AREA.centery))
            return

        _, _, _cell = self.cells[self.selected_cell]
        _cw, _ch = _cell.get_size()

        _pad = 25
        _avw = PREVIEW_AREA.w - _pad * 2
        _avh = PREVIEW_AREA.h - _pad * 2 - 20
        _scale = min(_avw / max(1, _cw), _avh / max(1, _ch))
        _scale = max(1.0, _scale)
        _dw, _dh = int(_cw * _scale), int(_ch * _scale)
        _ddx = PREVIEW_AREA.x + (PREVIEW_AREA.w - _dw) // 2
        _ddy = PREVIEW_AREA.y + 24 + (PREVIEW_AREA.h - 24 - _dh) // 2

        _prev_rect = pygame.Rect(_ddx, _ddy, _dw, _dh)
        self._draw_checkerboard(_prev_rect)
        _sc = pygame.transform.scale(_cell, (_dw, _dh))
        self.screen.blit(_sc, (_ddx, _ddy))
        pygame.draw.rect(self.screen, BORDER_COLOR, _prev_rect, 1)

        _dim = self._font_sm.render(f"{_cw}x{_ch}px  {_scale:.1f}x", True, DIM_COLOR)
        self.screen.blit(_dim, (PREVIEW_AREA.x + 8, PREVIEW_AREA.bottom - 18))

    # -----------------------------------------------------------------
    # Drawing: Game Preview (how sprite looks in-game)
    # -----------------------------------------------------------------
    def _draw_game_preview(self):
        _area = GAME_PREVIEW_AREA
        pygame.draw.rect(self.screen, GAME_BG_COLOR, _area)
        pygame.draw.rect(self.screen, BORDER_COLOR, _area, 1)

        _title = self._font_sm.render("GAME PREVIEW", True, ACCENT_COLOR)
        self.screen.blit(_title, (_area.x + 8, _area.y + 4))

        if not self.enemy_list or self.selected_enemy_idx >= len(self.enemy_list):
            return

        _key, _name, _beh, _cat = self.enemy_list[self.selected_enemy_idx]
        _is_boss = (_cat == "BOSSES")

        # Get game size
        try:
            from settings import ENEMY_TYPES, BOSS_TYPES
        except ImportError:
            return

        if _is_boss:
            _game_sz = 96
            _radius = 48
            _info = f"Boss  96x96px"
        elif _key in ENEMY_TYPES:
            _radius = ENEMY_TYPES[_key]["radius"]
            _game_sz = max(20, int(_radius * 4.9))
            _info = f"r={_radius}  {_game_sz}x{_game_sz}px"
        else:
            return

        # Get the assigned sprite surface (or the currently selected cell as preview)
        _all_asgn = {**self.assignments, **self.boss_assignments}
        _preview_surf = None
        if _key in self.assignment_sprites:
            # Use the assigned sprite (24x24 thumbnail), scale to game size
            _preview_surf = self.assignment_sprites[_key]
        elif self.cells and 0 <= self.selected_cell < len(self.cells):
            # Show what the selected cell WOULD look like at game size
            _, _, _cell = self.cells[self.selected_cell]
            _preview_surf = _cell

        # Draw dark space background with some stars for atmosphere
        _content_y = _area.y + 20
        _content_h = _area.h - 24
        _content_rect = pygame.Rect(_area.x + 4, _content_y, _area.w - 8, _content_h)
        pygame.draw.rect(self.screen, GAME_BG_COLOR, _content_rect)

        # Scatter some dim stars (pre-computed positions)
        if not hasattr(self, "_game_preview_stars"):
            import random as _rng
            _rng_state = _rng.getstate()
            _rng.seed(42)
            self._game_preview_stars = []
            for _ in range(15):
                _ox = _rng.randint(0, _content_rect.w - 1)
                _oy = _rng.randint(0, _content_rect.h - 1)
                _sb = _rng.randint(40, 80)
                self._game_preview_stars.append((_ox, _oy, _sb))
            _rng.setstate(_rng_state)
        for _ox, _oy, _sb in self._game_preview_stars:
            self.screen.set_at((_content_rect.x + _ox, _content_rect.y + _oy),
                               (_sb, _sb, _sb + 20))

        if _preview_surf:
            _scaled = pygame.transform.scale(_preview_surf, (_game_sz, _game_sz))
            _sx = _content_rect.x + 8 + (_game_sz // 2) - (_game_sz // 2)
            _sy = _content_rect.centery - _game_sz // 2
            self.screen.blit(_scaled, (_sx, _sy))

            # Draw radius circle around sprite (shows hit area)
            _circle_cx = _sx + _game_sz // 2
            _circle_cy = _sy + _game_sz // 2
            pygame.draw.circle(self.screen, (80, 80, 120), (_circle_cx, _circle_cy),
                               _radius, 1)

            # Also draw at 2x scale for visibility
            _2x_sz = min(_game_sz * 2, _content_h - 8)
            _scaled_2x = pygame.transform.scale(_preview_surf, (_2x_sz, _2x_sz))
            _2x_x = _content_rect.x + _game_sz + 30
            _2x_y = _content_rect.centery - _2x_sz // 2
            if _2x_x + _2x_sz < _content_rect.right:
                self.screen.blit(_scaled_2x, (_2x_x, _2x_y))
                _lbl_2x = self._font_xs.render("2x", True, DIM_COLOR)
                self.screen.blit(_lbl_2x, (_2x_x + _2x_sz + 4, _2x_y))

        # Info text on right side
        _info_x = _content_rect.right - 8
        _assigned = _key in _all_asgn
        _name_lbl = self._font_sm.render(_name, True, TEXT_COLOR)
        self.screen.blit(_name_lbl, (_info_x - _name_lbl.get_width(), _content_y + 4))

        _info_lbl = self._font_xs.render(_info, True, DIM_COLOR)
        self.screen.blit(_info_lbl, (_info_x - _info_lbl.get_width(), _content_y + 22))

        _status = "ASSIGNED" if _assigned else "unassigned"
        _sc = SUCCESS_COLOR if _assigned else (120, 100, 80)
        _st_lbl = self._font_xs.render(_status, True, _sc)
        self.screen.blit(_st_lbl, (_info_x - _st_lbl.get_width(), _content_y + 38))

        # Armor type
        if _is_boss:
            _armor = BOSS_TYPES.get(_key, {}).get("armor", "?")
        else:
            _armor = ENEMY_TYPES.get(_key, {}).get("armor", "?")
        _armor_lbl = self._font_xs.render(f"[{_armor}]", True, (100, 130, 170))
        self.screen.blit(_armor_lbl, (_info_x - _armor_lbl.get_width(), _content_y + 54))

    # -----------------------------------------------------------------
    # Drawing: Button panel
    # -----------------------------------------------------------------
    def _draw_buttons(self):
        pygame.draw.rect(self.screen, PANEL_COLOR, BUTTONS_AREA)
        pygame.draw.rect(self.screen, BORDER_COLOR, BUTTONS_AREA, 1)

        self._update_button_labels()
        for _btn in self._all_buttons:
            _btn.draw(self.screen, self._font_sm)

        # Tolerance display
        _tol = self._font_xs.render(f"Tol:{self.bg_tolerance}", True, TEXT_COLOR)
        self.screen.blit(_tol, (self.btn_tol_up.rect.right + 6,
                                 self.btn_tol_up.rect.centery - _tol.get_height() // 2))

    # -----------------------------------------------------------------
    # Drawing: Toolbar (cols, rows, path)
    # -----------------------------------------------------------------
    def _draw_toolbar(self):
        _y = TOOLBAR_Y

        # Path display (clickable)
        _path_lbl = self._font_sm.render("Sheet:", True, DIM_COLOR)
        self.screen.blit(_path_lbl, (20, _y + 4))
        _pv = self.input_text if self.input_active == "path" else os.path.basename(self.sheet_path)
        _pc = ACCENT_COLOR if self.input_active == "path" else TEXT_COLOR
        _path_rect = pygame.Rect(70, _y, 350, 22)
        pygame.draw.rect(self.screen, (40, 40, 50), _path_rect, border_radius=3)
        pygame.draw.rect(self.screen, BORDER_COLOR, _path_rect, 1, border_radius=3)
        _pt = self._font_sm.render(_pv, True, _pc)
        self.screen.blit(_pt, (74, _y + 4))

        # Cols (clickable)
        _cols_lbl = self._font_sm.render("Cols:", True, DIM_COLOR)
        self.screen.blit(_cols_lbl, (440, _y + 4))
        _cv = self.input_text if self.input_active == "cols" else str(self.cols)
        _cc = ACCENT_COLOR if self.input_active == "cols" else TEXT_COLOR
        self._cols_rect = pygame.Rect(480, _y, 40, 22)
        pygame.draw.rect(self.screen, (40, 40, 50), self._cols_rect, border_radius=3)
        pygame.draw.rect(self.screen, BORDER_COLOR, self._cols_rect, 1, border_radius=3)
        _ct = self._font_sm.render(_cv, True, _cc)
        self.screen.blit(_ct, (484, _y + 4))

        # Rows (clickable)
        _rows_lbl = self._font_sm.render("Rows:", True, DIM_COLOR)
        self.screen.blit(_rows_lbl, (535, _y + 4))
        _rv = self.input_text if self.input_active == "rows" else str(self.rows)
        _rc = ACCENT_COLOR if self.input_active == "rows" else TEXT_COLOR
        self._rows_rect = pygame.Rect(578, _y, 40, 22)
        pygame.draw.rect(self.screen, (40, 40, 50), self._rows_rect, border_radius=3)
        pygame.draw.rect(self.screen, BORDER_COLOR, self._rows_rect, 1, border_radius=3)
        _rt = self._font_sm.render(_rv, True, _rc)
        self.screen.blit(_rt, (582, _y + 4))

        # Sheet dimensions
        if self.sheet_surface:
            _sw, _sh = self.sheet_surface.get_size()
            _sd = self._font_xs.render(f"Sheet: {_sw}x{_sh}px", True, DIM_COLOR)
            self.screen.blit(_sd, (635, _y + 6))

        # Key hints row
        _y2 = _y + 28
        _hints = [
            ("[O] Open", ACCENT_COLOR), ("[R] Reload", DIM_COLOR),
            ("[M] Mode", DIM_COLOR), ("[B] Border", DIM_COLOR),
            ("[A] Assign", SUCCESS_COLOR), ("[D] Unassign", WARN_COLOR),
            ("[S] Save", SUCCESS_COLOR), ("[Tab] Focus", DIM_COLOR),
            ("[Q] Quit", DIM_COLOR),
        ]
        _hx = 20
        for _ht, _hc in _hints:
            _hs = self._font_xs.render(_ht, True, _hc)
            self.screen.blit(_hs, (_hx, _y2))
            _hx += _hs.get_width() + 12

    # -----------------------------------------------------------------
    # Drawing: Cell strip
    # -----------------------------------------------------------------
    def _draw_cell_strip(self):
        _y = CELLS_Y
        _label = self._font_sm.render(f"All Cells ({len(self.cells)}):", True, DIM_COLOR)
        self.screen.blit(_label, (20, _y))
        _y += 18
        if not self.cells:
            return

        _strip_w = ENEMY_LIST_AREA.x - 40
        _max_sz = min(55, _strip_w // max(1, len(self.cells)) - 4)
        _x = 20
        for _i, (_r, _c, _surf) in enumerate(self.cells):
            _cw, _ch = _surf.get_size()
            _sc = min(_max_sz / max(1, _cw), _max_sz / max(1, _ch))
            _dw, _dh = max(4, int(_cw * _sc)), max(4, int(_ch * _sc))
            if _x + _dw > ENEMY_LIST_AREA.x - 10:
                break  # overflow
            _rect = pygame.Rect(_x, _y, _dw, _dh)
            self._draw_checkerboard(_rect)
            _scaled = pygame.transform.scale(_surf, (_dw, _dh))
            self.screen.blit(_scaled, (_x, _y))
            _bcol = ACCENT_COLOR if _i == self.selected_cell else BORDER_COLOR
            pygame.draw.rect(self.screen, _bcol, _rect, 2 if _i == self.selected_cell else 1)
            _x += _dw + 3

    # -----------------------------------------------------------------
    # Drawing: Enemy list
    # -----------------------------------------------------------------
    def _draw_enemy_list(self):
        _area = ENEMY_LIST_AREA
        pygame.draw.rect(self.screen, PANEL_COLOR, _area)
        _bord = ACCENT_COLOR if self.focus == "enemies" else BORDER_COLOR
        pygame.draw.rect(self.screen, _bord, _area, 1)

        _title = self._font_md.render("ENEMY CLASSES", True, ACCENT_COLOR)
        self.screen.blit(_title, (_area.x + 8, _area.y + 4))
        _cnt = self._font_xs.render(
            f"{len(self.assignments)}+{len(self.boss_assignments)} assigned", True, SUCCESS_COLOR)
        self.screen.blit(_cnt, (_area.right - _cnt.get_width() - 8, _area.y + 6))

        _ly = _area.y + 24
        _lh = _area.h - 28
        _clip = pygame.Rect(_area.x, _ly, _area.w, _lh)
        _prev_clip = self.screen.get_clip()
        self.screen.set_clip(_clip)

        _rh = self._enemy_row_h
        self._enemy_visible_rows = _lh // _rh
        _max_scroll = max(0, len(self.enemy_list) - self._enemy_visible_rows)
        self.enemy_scroll = max(0, min(self.enemy_scroll, _max_scroll))

        _y = _ly
        _prev_cat = None
        _all_asgn = {**self.assignments, **self.boss_assignments}

        for _i in range(len(self.enemy_list)):
            if _i < self.enemy_scroll:
                continue
            if _y >= _ly + _lh:
                break

            _key, _name, _beh, _cat = self.enemy_list[_i]

            if _cat != _prev_cat:
                _prev_cat = _cat
                if _y + _rh > _ly + _lh:
                    break
                pygame.draw.line(self.screen, BORDER_COLOR,
                                 (_area.x + 4, _y + 2), (_area.right - 4, _y + 2), 1)
                _hdr = self._font_xs.render(_cat, True, HEADER_COLOR)
                self.screen.blit(_hdr, (_area.x + 8, _y + 4))
                _y += _rh - 4

            if _y + _rh > _ly + _lh:
                break

            _is_sel = (_i == self.selected_enemy_idx)
            if _is_sel:
                _sr = pygame.Rect(_area.x + 2, _y, _area.w - 4, _rh)
                pygame.draw.rect(self.screen, (40, 55, 80), _sr)
                pygame.draw.rect(self.screen, ACCENT_COLOR, _sr, 1)

            _thumb = self.assignment_sprites.get(_key)
            if _thumb:
                self.screen.blit(_thumb, (_area.x + 8, _y + (_rh - 24) // 2))
            else:
                _ph = pygame.Rect(_area.x + 8, _y + (_rh - 20) // 2, 20, 20)
                pygame.draw.rect(self.screen, (50, 50, 60), _ph)
                pygame.draw.rect(self.screen, BORDER_COLOR, _ph, 1)

            _nc = TEXT_COLOR if _is_sel else DIM_COLOR
            if _key in _all_asgn:
                _nc = SUCCESS_COLOR if not _is_sel else (140, 255, 180)
            self.screen.blit(self._font_sm.render(_name, True, _nc), (_area.x + 36, _y + 2))
            self.screen.blit(self._font_xs.render(f"({_beh})", True, (100, 110, 130)),
                             (_area.x + 36, _y + 14))

            _tn = 0
            if _cat.startswith("TIER"):
                try:
                    _tn = int(_cat[-1])
                except ValueError:
                    pass
            if _tn in TIER_COLORS:
                pygame.draw.circle(self.screen, TIER_COLORS[_tn],
                                   (_area.right - 12, _y + _rh // 2), 4)
            _y += _rh

        self.screen.set_clip(_prev_clip)

        if len(self.enemy_list) > self._enemy_visible_rows:
            _bh = max(20, int(_lh * self._enemy_visible_rows / len(self.enemy_list)))
            _by = _ly + int((self.enemy_scroll / max(1, _max_scroll)) * (_lh - _bh))
            pygame.draw.rect(self.screen, (60, 70, 90),
                             (_area.right - 4, _by, 3, _bh), border_radius=1)

    # -----------------------------------------------------------------
    # Drawing: Status
    # -----------------------------------------------------------------
    def _draw_status(self):
        if self.status_timer > 0:
            self.status_timer -= 1
            _a = min(255, self.status_timer * 3)
            _c = (int(TEXT_COLOR[0] * _a / 255), int(TEXT_COLOR[1] * _a / 255),
                  int(TEXT_COLOR[2] * _a / 255))
            _t = self._font_md.render(self.status_msg, True, _c)
            self.screen.blit(_t, (20, WIN_H - 25))

        _fi = self._font_xs.render(f"Focus: {self.focus.upper()}", True,
                                    ACCENT_COLOR if self.focus == "enemies" else DIM_COLOR)
        self.screen.blit(_fi, (WIN_W - _fi.get_width() - 10, WIN_H - 18))

    # -----------------------------------------------------------------
    # Input handling
    # -----------------------------------------------------------------
    def _handle_input_confirm(self):
        if self.input_active == "path":
            _p = self.input_text.strip()
            if _p:
                if not os.path.isabs(_p):
                    _p = os.path.join(_BASE_DIR, _p)
                self.sheet_path = _p
        elif self.input_active == "cols":
            try:
                self.cols = max(1, int(self.input_text))
            except ValueError:
                pass
        elif self.input_active == "rows":
            try:
                self.rows = max(1, int(self.input_text))
            except ValueError:
                pass
        self.input_active = None
        self.input_text = ""
        self._extract_cells()

    def _scroll_enemy_to_selection(self):
        if self.selected_enemy_idx < self.enemy_scroll:
            self.enemy_scroll = self.selected_enemy_idx
        elif self.selected_enemy_idx >= self.enemy_scroll + self._enemy_visible_rows:
            self.enemy_scroll = self.selected_enemy_idx - self._enemy_visible_rows + 1

    def handle_events(self):
        _mx, _my = pygame.mouse.get_pos()

        # Update button hover states
        for _btn in self._all_buttons:
            _btn.check_hover(_mx, _my)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.KEYDOWN:
                if self.input_active:
                    if event.key == pygame.K_RETURN:
                        self._handle_input_confirm()
                    elif event.key == pygame.K_ESCAPE:
                        self.input_active = None
                        self.input_text = ""
                    elif event.key == pygame.K_BACKSPACE:
                        self.input_text = self.input_text[:-1]
                    else:
                        if event.unicode and event.unicode.isprintable():
                            self.input_text += event.unicode
                    continue

                if event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_TAB:
                    self.focus = "enemies" if self.focus == "sheet" else "sheet"
                elif event.key == pygame.K_o:
                    self._open_file_dialog()
                elif event.key == pygame.K_r:
                    self._load_sheet()
                elif event.key == pygame.K_m:
                    _modes = ["raw", "auto", "green"]
                    self.bg_mode = _modes[(_modes.index(self.bg_mode) + 1) % len(_modes)]
                    self._extract_cells()
                elif event.key == pygame.K_b:
                    self.border_removal = not self.border_removal
                    self._extract_cells()
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    self.bg_tolerance = min(100, self.bg_tolerance + 5)
                    self._extract_cells()
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    self.bg_tolerance = max(0, self.bg_tolerance - 5)
                    self._extract_cells()
                elif event.key == pygame.K_a:
                    self._assign_current()
                elif event.key == pygame.K_d:
                    self._unassign_current()
                elif event.key == pygame.K_s:
                    self._save_assignments()
                elif event.key == pygame.K_l:
                    self._load_assignments_from_file()
                elif event.key == pygame.K_LEFT:
                    if self.focus == "sheet" and self.cells:
                        self.selected_cell = (self.selected_cell - 1) % len(self.cells)
                elif event.key == pygame.K_RIGHT:
                    if self.focus == "sheet" and self.cells:
                        self.selected_cell = (self.selected_cell + 1) % len(self.cells)
                elif event.key == pygame.K_UP:
                    if self.focus == "sheet" and self.cells:
                        self.selected_cell = max(0, self.selected_cell - self.cols)
                    elif self.focus == "enemies":
                        self.selected_enemy_idx = max(0, self.selected_enemy_idx - 1)
                        self._scroll_enemy_to_selection()
                elif event.key == pygame.K_DOWN:
                    if self.focus == "sheet" and self.cells:
                        self.selected_cell = min(len(self.cells) - 1, self.selected_cell + self.cols)
                    elif self.focus == "enemies":
                        self.selected_enemy_idx = min(len(self.enemy_list) - 1,
                                                       self.selected_enemy_idx + 1)
                        self._scroll_enemy_to_selection()
                elif event.key == pygame.K_PAGEUP:
                    if self.focus == "enemies":
                        self.selected_enemy_idx = max(0,
                            self.selected_enemy_idx - self._enemy_visible_rows)
                        self._scroll_enemy_to_selection()
                elif event.key == pygame.K_PAGEDOWN:
                    if self.focus == "enemies":
                        self.selected_enemy_idx = min(len(self.enemy_list) - 1,
                            self.selected_enemy_idx + self._enemy_visible_rows)
                        self._scroll_enemy_to_selection()
                elif event.key == pygame.K_p:
                    self.input_active = "path"
                    self.input_text = self.sheet_path
                elif event.key == pygame.K_c:
                    self.input_active = "cols"
                    self.input_text = str(self.cols)
                elif event.key == pygame.K_v:
                    self.input_active = "rows"
                    self.input_text = str(self.rows)

            # Mouse button down
            if event.type == pygame.MOUSEBUTTONDOWN:
                _emx, _emy = event.pos

                if event.button == 1:  # Left click
                    # Button clicks
                    if self.btn_open.clicked(_emx, _emy):
                        self._open_file_dialog()
                    elif self.btn_reload.clicked(_emx, _emy):
                        self._load_sheet()
                    elif self.btn_mode.clicked(_emx, _emy):
                        _modes = ["raw", "auto", "green"]
                        self.bg_mode = _modes[(_modes.index(self.bg_mode) + 1) % len(_modes)]
                        self._extract_cells()
                    elif self.btn_border.clicked(_emx, _emy):
                        self.border_removal = not self.border_removal
                        self._extract_cells()
                    elif self.btn_tol_down.clicked(_emx, _emy):
                        self.bg_tolerance = max(0, self.bg_tolerance - 5)
                        self._extract_cells()
                    elif self.btn_tol_up.clicked(_emx, _emy):
                        self.bg_tolerance = min(100, self.bg_tolerance + 5)
                        self._extract_cells()
                    elif self.btn_draw_mode.clicked(_emx, _emy):
                        self.draw_mode = "draw" if self.draw_mode == "grid" else "grid"
                        self._extract_cells()
                    elif self.btn_assign.clicked(_emx, _emy):
                        self._assign_current()
                    elif self.btn_unassign.clicked(_emx, _emy):
                        self._unassign_current()
                    elif self.btn_auto_assign.clicked(_emx, _emy):
                        self._auto_assign()
                    elif self.btn_save.clicked(_emx, _emy):
                        self._save_assignments()
                    elif self.btn_load.clicked(_emx, _emy):
                        self._load_assignments_from_file()
                    elif self.btn_clear_div.clicked(_emx, _emy):
                        self.h_dividers = []
                        self.v_dividers = []
                        self._extract_cells()
                        self._set_status("Cleared all dividers")

                    # Click on cols/rows fields
                    elif self._cols_rect.collidepoint(_emx, _emy):
                        self.input_active = "cols"
                        self.input_text = str(self.cols)
                    elif self._rows_rect.collidepoint(_emx, _emy):
                        self.input_active = "rows"
                        self.input_text = str(self.rows)

                    # Click on sheet (draw mode: add divider, grid mode: select cell)
                    elif SHEET_AREA.collidepoint(_emx, _emy) and self.sheet_surface:
                        self.focus = "sheet"
                        _coords = self._screen_to_sheet(_emx, _emy)
                        if _coords:
                            if self.draw_mode == "draw":
                                _sx, _sy = _coords
                                _sw, _sh = self.sheet_surface.get_size()
                                # Determine if click is closer to a horizontal or vertical line
                                # Check edge proximity for snapping
                                _edge_h = min(_sy, _sh - _sy)
                                _edge_v = min(_sx, _sw - _sx)
                                if _edge_h < _edge_v:
                                    # Add horizontal divider
                                    self.h_dividers.append(_sy)
                                    self._set_status(f"Added H divider at y={_sy}")
                                else:
                                    # Add vertical divider
                                    self.v_dividers.append(_sx)
                                    self._set_status(f"Added V divider at x={_sx}")
                                self._extract_cells()
                            else:
                                # Grid mode: select cell
                                _sx, _sy = _coords
                                _sw, _sh = self.sheet_surface.get_size()
                                _cc = int(_sx / (_sw / max(1, self.cols)))
                                _cr = int(_sy / (_sh / max(1, self.rows)))
                                _ci = _cr * self.cols + _cc
                                if 0 <= _ci < len(self.cells):
                                    self.selected_cell = _ci

                    # Click on cell strip
                    elif _emy >= CELLS_Y + 18 and _emy < CELLS_Y + 80 and self.cells:
                        self.focus = "sheet"
                        _strip_w = ENEMY_LIST_AREA.x - 40
                        _max_sz = min(55, _strip_w // max(1, len(self.cells)) - 4)
                        _x = 20
                        for _i, (_r, _c, _surf) in enumerate(self.cells):
                            _cw, _ch = _surf.get_size()
                            _sc = min(_max_sz / max(1, _cw), _max_sz / max(1, _ch))
                            _dw = max(4, int(_cw * _sc))
                            if _x <= _emx < _x + _dw:
                                self.selected_cell = _i
                                break
                            _x += _dw + 3

                    # Click on enemy list
                    elif ENEMY_LIST_AREA.collidepoint(_emx, _emy):
                        self.focus = "enemies"
                        _ly = ENEMY_LIST_AREA.y + 24
                        if _emy >= _ly:
                            _cr = (_emy - _ly) // self._enemy_row_h
                            _t = self.enemy_scroll + _cr
                            if 0 <= _t < len(self.enemy_list):
                                self.selected_enemy_idx = _t

                elif event.button == 3:  # Right click
                    # In draw mode: remove nearest divider
                    if self.draw_mode == "draw" and SHEET_AREA.collidepoint(_emx, _emy) and self.sheet_surface:
                        _coords = self._screen_to_sheet(_emx, _emy)
                        if _coords:
                            _sx, _sy = _coords
                            _snap_dist = 15
                            # Find nearest horizontal divider
                            _best_h = None
                            _best_hd = _snap_dist + 1
                            for _hi, _hd in enumerate(self.h_dividers):
                                _d = abs(_hd - _sy)
                                if _d < _best_hd:
                                    _best_hd = _d
                                    _best_h = _hi
                            _best_v = None
                            _best_vd = _snap_dist + 1
                            for _vi, _vd in enumerate(self.v_dividers):
                                _d = abs(_vd - _sx)
                                if _d < _best_vd:
                                    _best_vd = _d
                                    _best_v = _vi
                            if _best_h is not None and (_best_v is None or _best_hd <= _best_vd):
                                self.h_dividers.pop(_best_h)
                                self._set_status(f"Removed H divider")
                                self._extract_cells()
                            elif _best_v is not None:
                                self.v_dividers.pop(_best_v)
                                self._set_status(f"Removed V divider")
                                self._extract_cells()

                # Mouse wheel
                if event.button == 4 and ENEMY_LIST_AREA.collidepoint(_emx, _emy):
                    self.enemy_scroll = max(0, self.enemy_scroll - 3)
                elif event.button == 5 and ENEMY_LIST_AREA.collidepoint(_emx, _emy):
                    self.enemy_scroll = min(
                        max(0, len(self.enemy_list) - self._enemy_visible_rows),
                        self.enemy_scroll + 3)

    # -----------------------------------------------------------------
    # Main draw + loop
    # -----------------------------------------------------------------
    def draw(self):
        self.screen.fill(BG_COLOR)

        _title = self._font_lg.render("SPRITE ASSIGNMENT EDITOR", True, ACCENT_COLOR)
        self.screen.blit(_title, (WIN_W // 2 - _title.get_width() // 2, 8))

        self._draw_sheet_view()
        self._draw_preview()
        self._draw_game_preview()
        self._draw_buttons()
        self._draw_toolbar()
        self._draw_cell_strip()
        self._draw_enemy_list()
        self._draw_status()

        if self._loading:
            self._draw_loading()

        pygame.display.flip()

    def run(self):
        while self.running:
            self.handle_events()
            self.draw()
            self.clock.tick(30)
        pygame.quit()


def main():
    _path = sys.argv[1] if len(sys.argv) > 1 else None
    app = SpriteTester(_path)
    app.run()


if __name__ == "__main__":
    main()
