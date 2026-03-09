"""
ui_theme.py
Bit Blaster 2.0 — Single source of truth for all visual constants.
Import this everywhere. Never hardcode colors, sizes or fonts elsewhere.

All values designed for 1920x1080 internal resolution.
Original mockups were 800x600 (Sx=2.4, Sy=1.8).

Usage:
    from ui_theme import CLR, FONT, Layout, UI
"""

import pygame
import os
import math

# ─────────────────────────────────────────────
# COLOUR PALETTE
# All hex values match the HTML mockups exactly.
# ─────────────────────────────────────────────

def _hex(h: str):
    """Convert '#rrggbb' or '#rrggbbaa' to (r, g, b[, a])."""
    h = h.lstrip('#')
    if len(h) == 6:
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4, 6))


class CLR:
    # ── Background layers ──────────────────────────────────
    BG          = _hex('#070a12')   # base screen fill
    PANEL       = _hex('#0d1220')   # raised panels
    PANEL2      = _hex('#0a0f1c')   # sunken inset areas
    OVERLAY_PAUSE  = (0, 10, 10, 224)
    OVERLAY_GAMEOVER = (20, 0, 0, 235)
    OVERLAY_LEVEL  = (0, 0, 0, 217)
    OVERLAY_WAVE   = (0, 10, 5, 224)

    # ── Border / divider ──────────────────────────────────
    BORDER      = _hex('#263a58')   # default panel edge
    BORDER2     = _hex('#304868')   # subtle internal divider

    # ── Text ──────────────────────────────────────────────
    TEXT        = _hex('#eef2ff')   # default readable text
    DIM         = _hex('#a8b8d0')   # labels, hints, disabled
    DIM2        = _hex('#607090')   # faint dividers

    # ── Semantic accent colours ────────────────────────────
    CYAN        = _hex('#00e5ff')   # UI accent, active, energy
    GREEN       = _hex('#00e676')   # success, health, done
    GOLD        = _hex('#ffd740')   # currency, equipped, mods
    RED         = _hex('#ff1744')   # danger, enemy, threat
    ORANGE      = _hex('#ff6d00')   # wave modifier, active weapon
    PURPLE      = _hex('#ce93d8')   # research, ultimate, copilot
    BLUE        = _hex('#448aff')   # speed, shield, defense
    TEAL        = _hex('#1de9b6')   # elemental, nanite
    PINK        = _hex('#f48fb1')   # plasma resource

    # ── Resource dot colours ──────────────────────────────
    RES_CREDITS = _hex('#ffd740')
    RES_SCRAPS  = _hex('#90a4ae')
    RES_CORES   = _hex('#ff1744')
    RES_NEUTRO  = _hex('#80deea')
    RES_PLASMA  = _hex('#f48fb1')
    RES_VOID    = _hex('#ce93d8')
    RES_CRYO    = _hex('#82b1ff')
    RES_SOLAR   = _hex('#ffcc02')

    # ── HUD bar colours ───────────────────────────────────
    BAR_HULL    = _hex('#00e676')
    BAR_SHIELD  = _hex('#448aff')
    BAR_ULTIMATE= _hex('#ce93d8')
    BAR_THREAT_LO = _hex('#ff6d00')
    BAR_THREAT_HI = _hex('#ff1744')

    # ── Chassis accent map (chassis_name -> colour) ────────
    CHASSIS_COLORS = {
        'Standard':   _hex('#00e5ff'),
        'Tank':       _hex('#ff6d00'),
        'Ninja':      _hex('#00e676'),
        'Vampire':    _hex('#ff1744'),
        'Berserker':  _hex('#ffd740'),
        'Sentinel':   _hex('#448aff'),
        'Wraith':     _hex('#ce93d8'),
        'Phantom':    _hex('#ce93d8'),
        'Harbinger':  _hex('#1de9b6'),
        'Juggernaut': _hex('#ffd740'),
        'Drone Commander': _hex('#00e5ff'),
        'Titan':      _hex('#ff6d00'),
    }

    # ── Co-pilot role colours ─────────────────────────────
    COPILOT_ROLE = {
        'DPS':     _hex('#ff1744'),
        'SUPPORT': _hex('#00e676'),
        'DEFENSE': _hex('#448aff'),
        'HUNTER':  _hex('#ffd740'),
        'SOLO':    _hex('#4a5a7a'),
    }

    # ── Research tier colours ─────────────────────────────
    TIER_COLORS = [
        _hex('#00e676'),   # Tier 1 — green (researched)
        _hex('#00e5ff'),   # Tier 2 — cyan
        _hex('#4a5a7a'),   # Tier 3 — dim (locked)
        _hex('#ff1744'),   # Tier 4 — red elite
    ]

    # ── Alpha helper ──────────────────────────────────────
    @staticmethod
    def alpha(rgb, a: int):
        """Return (r, g, b, a) from any rgb tuple."""
        return rgb[:3] + (a,)

    @staticmethod
    def mix(rgb, alpha_01: float):
        """Premultiply alpha against BG for solid surfaces."""
        bg = CLR.BG
        r = int(bg[0] + (rgb[0] - bg[0]) * alpha_01)
        g = int(bg[1] + (rgb[1] - bg[1]) * alpha_01)
        b = int(bg[2] + (rgb[2] - bg[2]) * alpha_01)
        return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


# ─────────────────────────────────────────────
# TYPOGRAPHY
# Fonts are loaded once at startup.
# All sizes scaled for 1920x1080 (~2x from 800x600 mockups).
# ─────────────────────────────────────────────

_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts')

_FONT_FILES = {
    'orbitron_bold':   'Orbitron-Bold.ttf',
    'orbitron_black':  'Orbitron-ExtraBold.ttf',
    'mono':            'ShareTechMono-Regular.ttf',
    'rajdhani':        'Rajdhani-SemiBold.ttf',
    'rajdhani_bold':   'Rajdhani-Bold.ttf',
}

def _load(name, size):
    path = os.path.join(_FONT_DIR, _FONT_FILES.get(name, ''))
    try:
        if os.path.exists(path) and os.path.isfile(path):
            return pygame.font.Font(path, size)
    except Exception:
        pass
    try:
        f = pygame.font.SysFont('consolas', size)
        if f is not None:
            return f
    except Exception:
        pass
    # Ultimate fallback — pygame built-in default font (always works)
    return pygame.font.Font(None, size)


class _FontMeta(type):
    """Auto-init fonts on first attribute access if still None."""
    def __getattribute__(cls, name):
        val = super().__getattribute__(name)
        if val is None and name.startswith(('TITLE_', 'BODY_', 'LABEL_')):
            cls.init()
            val = super().__getattribute__(name)
        return val


class FONT(metaclass=_FontMeta):
    """Call FONT.init() once after pygame.init(). Auto-inits on first access if needed."""
    _cache = {}
    _initialized = False
    _multiplier = 1.0

    # Base sizes at 1920x1080 reference (before multiplier)
    _BASE_SIZES = {
        'TITLE_XL': ('orbitron_black', 56),
        'TITLE_LG': ('orbitron_bold',  40),
        'TITLE_MD': ('orbitron_bold',  32),
        'TITLE_SM': ('orbitron_bold',  24),
        'TITLE_XS': ('orbitron_bold',  20),
        'BODY_LG':  ('mono', 26),
        'BODY_MD':  ('mono', 22),
        'BODY_SM':  ('mono', 20),
        'BODY_XS':  ('mono', 18),
        'BODY_MICRO': ('mono', 16),
        'LABEL_MD': ('rajdhani', 28),
        'LABEL_SM': ('rajdhani', 24),
        'LABEL_XS': ('rajdhani', 20),
    }

    # Public named sizes — auto-scaled from 1920x1080 reference
    TITLE_XL   = None   # Orbitron Black — wave number, game over
    TITLE_LG   = None   # Orbitron Bold  — screen titles
    TITLE_MD   = None   # Orbitron Bold  — panel headers
    TITLE_SM   = None   # Orbitron Bold  — sub-headers, item names
    TITLE_XS   = None   # Orbitron Bold  — badges, tab labels

    BODY_LG    = None   # ShareTechMono  — descriptions
    BODY_MD    = None   # ShareTechMono  — list items, values
    BODY_SM    = None   # ShareTechMono  — secondary text
    BODY_XS    = None   # ShareTechMono  — hints, tooltips
    BODY_MICRO = None   # ShareTechMono  — floor labels, pips

    LABEL_MD   = None   # Rajdhani SemiBold — category labels
    LABEL_SM   = None   # Rajdhani SemiBold — section dividers
    LABEL_XS   = None   # Rajdhani SemiBold — resource names

    @classmethod
    def init(cls):
        if cls._initialized:
            return
        cls._load_all()
        cls._initialized = True

    @classmethod
    def _load_all(cls):
        """Load all fonts with current multiplier applied."""
        m = cls._multiplier
        for attr, (face, base_size) in cls._BASE_SIZES.items():
            setattr(cls, attr, _load(face, max(10, int(base_size * m))))
        cls._cache.clear()

    @classmethod
    def set_multiplier(cls, mult):
        """Reload all fonts at scaled sizes to compensate for window downscaling."""
        mult = max(1.0, min(mult, 2.0))
        if abs(mult - cls._multiplier) < 0.01:
            return
        cls._multiplier = mult
        if cls._initialized:
            cls._load_all()

    @classmethod
    def get(cls, name: str, size: int) -> pygame.font.Font:
        """Ad-hoc font at any size (multiplier applied)."""
        scaled = max(10, int(size * cls._multiplier))
        key = (name, scaled)
        if key not in cls._cache:
            cls._cache[key] = _load(name, scaled)
        return cls._cache[key]


# ─────────────────────────────────────────────
# LAYOUT  (all sizes in pixels, 1920x1080)
# ─────────────────────────────────────────────

class Layout:
    # Screen
    W = 1920
    H = 1080

    # Spacing scale
    MICRO  =  7    # label <-> value gap
    GAP    = 14    # item <-> item gap
    PAD    = 22    # section internal padding
    MARGIN = 36    # panel outer margin

    # Touch / click targets
    MIN_TARGET = 58   # minimum interactive height

    # Resource bar (shared, top of every screen)
    RES_BAR_H  = 47

    # Screen header (title + tabs)
    HDR_H      = 61

    # Footer (keyboard hints)
    FOOTER_H   = 47

    # Content area (between header and footer)
    @classmethod
    def content_rect(cls) -> pygame.Rect:
        top = cls.RES_BAR_H + cls.HDR_H
        h   = cls.H - top - cls.FOOTER_H
        return pygame.Rect(0, top, cls.W, h)

    # Panel column widths
    LIST_W_NARROW  = 336   # category nav (research)
    LIST_W_MED     = 480   # chassis list
    LIST_W_WIDE    = 672   # mod / device list
    LIST_W_COPILOT = 1056  # copilot full-width list
    DETAIL_W_SM    = 528   # compact detail
    DETAIL_W_MD    = 624   # stats detail (garage right)
    PREVIEW_W      = 864   # ship preview center column

    # HUD
    HUD_STATUS_W   = 408   # left status panel width
    HUD_STATUS_X   = 29    # left status panel x
    HUD_STATUS_Y   = 65    # top of status panel (below strip)
    HUD_WEAPON_H   = 86    # weapon tray height
    HUD_OBJ_W      = 480   # objective mini panel width
    HUD_OBJ_X      = 1412  # objective mini panel x (1920-480-28)

    # Corner bracket size
    CORNER_SIZE    = 29

    # Bar heights
    BAR_H_THICK    = 11    # stat bars (garage, hud)
    BAR_H_THIN     =  5    # progress bars
    BAR_H_AMMO     =  5    # weapon tray ammo

    @staticmethod
    def row_height(font, padding: int = 14) -> int:
        """Dynamic row height from font metrics."""
        return font.get_linesize() + padding * 2


# ─────────────────────────────────────────────
# UI CONSTANTS  (non-colour, non-size)
# ─────────────────────────────────────────────

class UI:
    # Animation
    LERP_SPEED      = 0.12   # bar fill lerp per frame (60fps)
    STAGGER_MS      = 40     # ms between staggered items on screen enter
    SCREEN_ENTER_MS = 400    # total screen enter animation budget (ms)
    GLOW_PULSE_HZ   = 0.5    # glow pulse frequency (cycles/sec)
    SHIP_HOVER_HZ   = 0.3    # garage ship hover bob frequency
    SHIP_HOVER_PX   = 18     # garage ship hover amplitude (pixels, scaled)
    NODE_PULSE_HZ   = 0.5    # research/roadmap current-node pulse

    # Corner bracket line width
    CORNER_LW       = 2

    # Border/panel line width
    BORDER_LW       = 1

    # Scanline alpha (0-255)
    SCANLINE_ALPHA  = 26     # subtle ~10% darkening every 4px

    # Star layers for parallax  [speed, min_alpha, max_alpha, size]
    STAR_LAYERS = [
        (0.2, 15,  60, 1),
        (0.5, 30, 120, 1),
        (1.0, 60, 200, 1),
        (2.0, 90, 255, 2),
    ]

    # Resource bar order (matches mockup left-to-right)
    RESOURCE_ORDER = [
        ('credits',  CLR.RES_CREDITS, 'CR'),
        ('scraps',   CLR.RES_SCRAPS,  'SC'),
        ('cores',    CLR.RES_CORES,   'DC'),
        ('neutro',   CLR.RES_NEUTRO,  'NT'),
        ('plasma',   CLR.RES_PLASMA,  'PL'),
        ('void',     CLR.RES_VOID,    'VO'),
        ('cryo',     CLR.RES_CRYO,    'CY'),
        ('solar',    CLR.RES_SOLAR,   'SL'),
    ]

    # Weapon slot colours by index
    WEAPON_SLOT_COLORS = [
        CLR.ORANGE,   # slot 1 — active primary
        CLR.CYAN,     # slot 2
        CLR.TEAL,     # slot 3
        CLR.RED,      # slot 4
    ]

    # Difficulty tier accent colours
    DIFFICULTY_COLORS = {
        'ROOKIE':     CLR.GREEN,
        'VETERAN':    CLR.GOLD,
        'RECON':      CLR.CYAN,
        'EXTINCTION': CLR.RED,
    }

    # Research node status symbols
    NODE_DONE  = '+'
    NODE_AVAIL = 'o'
    NODE_LOCK  = '-'
    NODE_BLOCK = 'x'


# ─────────────────────────────────────────────
# DRAW HELPERS  (stateless, pure functions)
# ─────────────────────────────────────────────

def draw_panel(surf, rect,
               bg=None, border=None, radius=3,
               accent_color=None, accent_side='left', accent_w=5):
    if bg is None:
        bg = CLR.PANEL
    if border is None:
        border = CLR.BORDER
    pygame.draw.rect(surf, bg, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, UI.BORDER_LW, border_radius=radius)
    if accent_color:
        if accent_side == 'left':
            ar = pygame.Rect(rect.x, rect.y + radius, accent_w, rect.h - radius * 2)
        elif accent_side == 'top':
            ar = pygame.Rect(rect.x + radius, rect.y, rect.w - radius * 2, accent_w)
        elif accent_side == 'right':
            ar = pygame.Rect(rect.right - accent_w, rect.y + radius, accent_w, rect.h - radius * 2)
        else:
            ar = pygame.Rect(rect.x + radius, rect.bottom - accent_w, rect.w - radius * 2, accent_w)
        pygame.draw.rect(surf, accent_color, ar)


def draw_bar(surf, rect, value, max_value,
             fill_color=None, bg_color=None, radius=2):
    if fill_color is None:
        fill_color = CLR.CYAN
    if bg_color is None:
        bg_color = CLR.BORDER
    pygame.draw.rect(surf, bg_color, rect, border_radius=radius)
    if max_value > 0 and value > 0:
        ratio = min(value / max_value, 1.0)
        fill_w = max(1, int(rect.w * ratio))
        fill_r = pygame.Rect(rect.x, rect.y, fill_w, rect.h)
        pygame.draw.rect(surf, fill_color, fill_r, border_radius=radius)


def draw_text(surf, text, font, color, x, y,
              align='left', max_w=0):
    s = font.render(str(text), True, color)
    r = s.get_rect()
    if align == 'center':
        r.midtop = (x, y)
    elif align == 'right':
        r.topright = (x, y)
    else:
        r.topleft = (x, y)
    surf.blit(s, r)
    return r


def draw_badge(surf, text, font, text_color, border_color,
               x, y, pad_x=12, pad_y=4, radius=2):
    ts = font.render(text, True, text_color)
    tr = ts.get_rect()
    outer = pygame.Rect(x, y, tr.w + pad_x * 2, tr.h + pad_y * 2)
    bg = CLR.mix(border_color, 0.12)
    pygame.draw.rect(surf, bg, outer, border_radius=radius)
    pygame.draw.rect(surf, border_color, outer, 1, border_radius=radius)
    surf.blit(ts, (x + pad_x, y + pad_y))
    return outer


def draw_corner_brackets(surf, rect, color=None, size=None, lw=None):
    if color is None:
        color = CLR.CYAN
    if size is None:
        size = Layout.CORNER_SIZE
    if lw is None:
        lw = UI.CORNER_LW
    x, y, w, h = rect
    r, b = x + w, y + h
    pts = [
        [(x, y + size), (x, y), (x + size, y)],
        [(r - size, y), (r, y), (r, y + size)],
        [(x, b - size), (x, b), (x + size, b)],
        [(r - size, b), (r, b), (r, b - size)],
    ]
    for poly in pts:
        pygame.draw.lines(surf, color, False, poly, lw)


# Module-level scanline cache (avoids per-frame Surface creation)
_scanline_cache = {}

def draw_scanlines(surf, rect, alpha=None):
    if alpha is None:
        alpha = UI.SCANLINE_ALPHA
    key = (rect.w, rect.h, alpha)
    if key not in _scanline_cache:
        s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        for row in range(0, rect.h, 4):
            pygame.draw.line(s, (0, 0, 0, alpha), (0, row + 2), (rect.w, row + 2))
        _scanline_cache[key] = s
    surf.blit(_scanline_cache[key], rect.topleft)


def draw_pip_bar(surf, x, y, w, total, filled,
                 pip_color=None, empty_color=None, h=11, gap=3, radius=2):
    if pip_color is None:
        pip_color = CLR.CYAN
    if empty_color is None:
        empty_color = CLR.BORDER2
    if total == 0:
        return
    pip_w = (w - gap * (total - 1)) // total
    for i in range(total):
        px = x + i * (pip_w + gap)
        color = pip_color if i < filled else empty_color
        pygame.draw.rect(surf, color, (px, y, pip_w, h), border_radius=radius)


def draw_section_label(surf, text, font, x, y, w,
                        color=None, line_color=None):
    if color is None:
        color = CLR.DIM
    if line_color is None:
        line_color = CLR.BORDER
    ts = font.render(text.upper(), True, color)
    surf.blit(ts, (x, y))
    line_x = x + ts.get_width() + Layout.GAP
    line_y = y + ts.get_height() // 2
    if line_x < x + w:
        pygame.draw.line(surf, line_color, (line_x, line_y), (x + w, line_y), 1)
    return y + ts.get_height() + Layout.MICRO


def lerp(a, b, t):
    return a + (b - a) * t


# ─────────────────────────────────────────────
# KNOWN BUG-FIX CONSTANTS (scaled for 1920x1080)
# ─────────────────────────────────────────────

class Fixes:
    # GARAGE — CHASSIS TAB
    SHIP_PREVIEW_TEXT_PAD_ABOVE = 25
    SHIP_PREVIEW_LORE_LINE_H    = 32
    SHIP_PREVIEW_MAX_LORE_W     = 576

    # RESEARCH — tree view
    TREE_NODE_H          = 94
    TREE_NODE_GAP        = 9
    TREE_NODE_W          = 307
    TREE_TIER_GAP        = 101
    TREE_TIER_W          = 307
    TREE_ORIGIN_X        = 24
    TREE_ORIGIN_Y        = 65

    # HUD — wave banner
    WAVE_BANNER_X_MIN    = Layout.HUD_STATUS_X + Layout.HUD_STATUS_W + Layout.PAD
    WAVE_BANNER_MAX_W    = 960

    # PAUSE modal
    PAUSE_MODAL_MAX_H    = 864
    PAUSE_MODAL_W        = 1344
