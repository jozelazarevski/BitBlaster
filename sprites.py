# -*- coding: utf-8 -*-
"""
Pixel art sprite generator for Bit Blaster 2.0
Generates all game sprites programmatically - larger, more detailed sprites.
"""

import pygame
import math
import os
import json
from settings import (ENEMY_TYPES, CELESTIAL_MATERIALS, PIRATE_VARIANTS,
                      SPRITE_BG_COLOR, SPRITE_BG_TOLERANCE, SPRITE_GREEN_HEURISTIC,
                      SPRITE_BORDER_COLOR, SPRITE_BORDER_TOLERANCE)
from sprite_sheet import load_sprite_sheet

SPRITE_CACHE = {}
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_ASSIGNMENTS_PATH = os.path.join(_BASE_DIR, "sprite_assignments.json")

# --- Sprite Assignment Config (v2) ---

def _load_config():
    """Load sprite_assignments.json. Returns full dict or empty default."""
    if not os.path.isfile(_ASSIGNMENTS_PATH):
        return {"version": 2, "master_sheet": {}, "assignments": {}, "boss_assignments": {}}
    try:
        with open(_ASSIGNMENTS_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        print(f"[sprites] Failed to load sprite config: {e}")
        return {"version": 2, "master_sheet": {}, "assignments": {}, "boss_assignments": {}}


def _save_config(_data):
    """Write sprite_assignments.json."""
    try:
        with open(_ASSIGNMENTS_PATH, "w") as f:
            json.dump(_data, f, indent=4)
    except Exception as e:
        print(f"[sprites] Failed to save sprite config: {e}")


def _sheet_file_hash(path):
    """Return a quick hash string for staleness detection (size + mtime)."""
    try:
        _st = os.stat(path)
        return f"{_st.st_size}_{int(_st.st_mtime)}"
    except OSError:
        return ""


def _fit_scale(surf, target_size):
    """Scale *surf* to fit within *target_size* while preserving aspect ratio."""
    _sw, _sh = surf.get_size()
    _tw, _th = target_size
    _sf = min(_tw / max(1, _sw), _th / max(1, _sh))
    _nw = max(4, int(_sw * _sf))
    _nh = max(4, int(_sh * _sf))
    return pygame.transform.smoothscale(surf, (_nw, _nh))

# --- Helpers ---

def _surf(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)

def _shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color[:3])

def _add(color, amount):
    return tuple(max(0, min(255, c + amount)) for c in color[:3])

def _px(surf, x, y, color):
    if 0 <= x < surf.get_width() and 0 <= y < surf.get_height():
        surf.set_at((int(x), int(y)), color)

def _body(surf, points, fill, outline):
    if len(points) >= 3:
        pygame.draw.polygon(surf, fill, points)
        pygame.draw.polygon(surf, outline, points, 1)

def _engine_glow(surf, cx, cy, color, r=3):
    """Engine nozzle with metallic housing ring and inner glow."""
    _ix, _iy = int(cx), int(cy)
    # Outer metallic housing ring
    pygame.draw.circle(surf, (50, 50, 60), (_ix, _iy), r + 2)
    pygame.draw.circle(surf, (70, 70, 80), (_ix, _iy), r + 2, 1)
    # Inner combustion chamber (dark)
    pygame.draw.circle(surf, (20, 15, 10), (_ix, _iy), r)
    # Hot glow core
    _glow = _shade(color, 0.6)
    pygame.draw.circle(surf, _glow, (_ix, _iy), max(1, r - 1))
    _bright = _add(color, 80)
    pygame.draw.circle(surf, _bright, (_ix, _iy), max(1, r - 2))

def _cockpit(surf, cx, cy, color, r=3):
    pygame.draw.circle(surf, color, (int(cx), int(cy)), r)
    bright = _add(color, 60)
    pygame.draw.circle(surf, bright, (int(cx), int(cy)), max(1, r - 1))

def _wing_stripe(surf, p1, p2, color, w=1):
    pygame.draw.line(surf, color, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), w)

def _big_engine(surf, cx, cy, color, r=4):
    """Large engine nozzle with layered metallic housing and hot core."""
    _ix, _iy = int(cx), int(cy)
    # Outer metallic housing (wide bell shape)
    pygame.draw.circle(surf, (40, 42, 50), (_ix, _iy), r + 4)
    pygame.draw.circle(surf, (65, 68, 78), (_ix, _iy), r + 4, 1)
    # Inner housing ring
    pygame.draw.circle(surf, (55, 55, 65), (_ix, _iy), r + 2)
    pygame.draw.circle(surf, (75, 75, 85), (_ix, _iy), r + 2, 1)
    # Combustion chamber
    pygame.draw.circle(surf, (25, 18, 10), (_ix, _iy), r)
    # Hot glow layers
    pygame.draw.circle(surf, _shade(color, 0.5), (_ix, _iy), max(1, r - 1))
    pygame.draw.circle(surf, color, (_ix, _iy), max(1, r - 2))
    _bright = _add(color, 100)
    pygame.draw.circle(surf, _bright, (_ix, _iy), max(1, r - 3))

def _weapon_port(surf, x, y, color, length=6, width=2):
    """Draw a weapon barrel pointing right."""
    pygame.draw.rect(surf, _shade(color, 0.6), (int(x), int(y) - width//2, length, width))
    pygame.draw.rect(surf, color, (int(x), int(y) - width//2, length, width), 1)
    _px(surf, int(x) + length, int(y), _add(color, 60))

def _hull_panel(surf, points, base, dark, light):
    """Draw a hull section with 3-tone shading: fill + outline + highlight edge."""
    if len(points) >= 3:
        pygame.draw.polygon(surf, base, points)
        pygame.draw.polygon(surf, dark, points, 1)
        if len(points) >= 2:
            pygame.draw.line(surf, light, (int(points[0][0]), int(points[0][1])),
                           (int(points[1][0]), int(points[1][1])), 1)

def _detail_pixels(surf, positions, color):
    """Place multiple detail pixels."""
    for x, y in positions:
        _px(surf, x, y, color)


# --- Vectorized ship drawing helpers ---

def _pts(cx, cy, r, coords):
    """Convert fractional coords [(x_frac, y_frac), ...] to pixel coords."""
    return [(int(cx + x * r), int(cy + y * r)) for x, y in coords]


def _hull_layer(surf, cx, cy, r, coords, color, outline_color):
    """Draw a hull polygon from fractional coords with fill + outline."""
    _p = _pts(cx, cy, r, coords)
    pygame.draw.polygon(surf, color, _p)
    pygame.draw.polygon(surf, outline_color, _p, 1)


def _engine_cluster(surf, cx, cy, r, positions, color=(255, 130, 20), radius_frac=0.08):
    """Draw multiple engine nozzles at given fractional positions.
    Renders metallic bell housings with hot inner core. The animated
    flame/exhaust is drawn per-frame in enemies.py, not here."""
    for _ex, _ey in positions:
        _x = int(cx + _ex * r)
        _y = int(cy + _ey * r)
        _er = max(2, int(r * radius_frac))
        # Nozzle bell housing (metallic, layered)
        pygame.draw.circle(surf, (35, 38, 48), (_x, _y), _er + 3)
        pygame.draw.circle(surf, (60, 62, 72), (_x, _y), _er + 3, 1)
        # Inner ring
        pygame.draw.circle(surf, (50, 50, 58), (_x, _y), _er + 1)
        # Glow from combustion core
        _engine_glow(surf, _x, _y, color, _er)


def _glass_cockpit(surf, cx, cy, r, pos_x, pos_y, color, radius_frac=0.1):
    """Draw a cockpit canopy with glass reflection."""
    _x = int(cx + pos_x * r)
    _y = int(cy + pos_y * r)
    _cr = max(2, int(r * radius_frac))
    pygame.draw.circle(surf, _shade(color, 0.3), (_x, _y), _cr + 1)
    pygame.draw.circle(surf, color, (_x, _y), _cr)
    pygame.draw.circle(surf, _add(color, 60), (_x, _y), max(1, _cr - 1))
    # Reflection highlight
    if _cr > 3:
        pygame.draw.circle(surf, _add(color, 100), (_x - 1, _y - 1), max(1, _cr // 3))


def _gun_barrels(surf, cx, cy, r, positions, color, length_frac=0.12):
    """Draw weapon barrels at fractional positions."""
    for _gx, _gy in positions:
        _x = int(cx + _gx * r)
        _y = int(cy + _gy * r)
        _l = max(3, int(r * length_frac))
        _weapon_port(surf, _x, _y, color, _l, 2)


def _panel_seams(surf, cx, cy, r, lines, color):
    """Draw panel seam lines. lines = [((x1,y1),(x2,y2)), ...]"""
    for (x1, y1), (x2, y2) in lines:
        pygame.draw.line(surf, color, (int(cx + x1 * r), int(cy + y1 * r)),
                        (int(cx + x2 * r), int(cy + y2 * r)), 1)


# --- New helpers for UP-facing detailed ships ---

def _weapon_port_v(surf, x, y, color, length=6, width=2):
    """Draw a weapon barrel pointing UP (negative y direction)."""
    _x = int(x) - width // 2
    _y = int(y) - length
    pygame.draw.rect(surf, _shade(color, 0.6), (_x, _y, width, length))
    pygame.draw.rect(surf, color, (_x, _y, width, length), 1)
    _px(surf, int(x), _y, _add(color, 60))


def _cockpit_canopy(surf, cx, cy, r, pos_x, pos_y, color, w_frac=0.08, h_frac=0.16):
    """Draw an elongated gem-like cockpit canopy with glass reflection."""
    _x = int(cx + pos_x * r)
    _y = int(cy + pos_y * r)
    _hw = max(2, int(r * w_frac))
    _hh = max(3, int(r * h_frac))
    # Dark border ring
    pygame.draw.ellipse(surf, _shade(color, 0.2),
                       (_x - _hw - 1, _y - _hh - 1, _hw * 2 + 2, _hh * 2 + 2))
    # Main glass body
    pygame.draw.ellipse(surf, color, (_x - _hw, _y - _hh, _hw * 2, _hh * 2))
    # Inner bright layer
    _iw = max(1, _hw - 1)
    _ih = max(2, _hh - 1)
    pygame.draw.ellipse(surf, _add(color, 45),
                       (_x - _iw, _y - _ih, _iw * 2, _ih * 2))
    # Reflection highlight at top of canopy
    if _hw > 2:
        _rw = max(1, _hw // 2)
        _rh = max(1, _hh // 3)
        pygame.draw.ellipse(surf, _add(color, 100),
                           (_x - _rw, _y - _hh + 1, _rw * 2, _rh * 2))


def _detail_rect(surf, cx, cy, r, pos_x, pos_y, w_frac, h_frac, fill, outline):
    """Draw a small rectangular detail element (vent, port, panel)."""
    _x = int(cx + pos_x * r - r * w_frac / 2)
    _y = int(cy + pos_y * r - r * h_frac / 2)
    _w = max(2, int(r * w_frac))
    _h = max(2, int(r * h_frac))
    pygame.draw.rect(surf, fill, (_x, _y, _w, _h))
    pygame.draw.rect(surf, outline, (_x, _y, _w, _h), 1)


def _spine_line(surf, cx, cy, r, y_start, y_end, color, width=1):
    """Draw a central spine/ridge line from y_start to y_end (fractional)."""
    pygame.draw.line(surf, color,
                    (cx, int(cy + y_start * r)),
                    (cx, int(cy + y_end * r)), width)


# --- Tier 4-5 capital ship helpers ---

def _reactor_core(surf, cx, cy, r, color, y_frac=0.04, radius_frac=0.18):
    """Draw a large glowing reactor/energy core — capital ship centerpiece."""
    _rr = max(5, int(r * radius_frac))
    _ry = int(cy + r * y_frac)
    _gs = _surf(surf.get_width(), surf.get_height())
    pygame.draw.circle(_gs, (*color[:3], 35), (cx, _ry), _rr + 6)
    surf.blit(_gs, (0, 0))
    pygame.draw.circle(surf, _shade(color, 0.3), (cx, _ry), _rr + 3)
    pygame.draw.circle(surf, _shade(color, 0.5), (cx, _ry), _rr + 3, 1)
    pygame.draw.circle(surf, color, (cx, _ry), _rr)
    pygame.draw.circle(surf, _add(color, 40), (cx, _ry), max(2, int(_rr * 0.7)))
    pygame.draw.circle(surf, (255, 255, 255), (cx, _ry), max(1, int(_rr * 0.3)))
    pygame.draw.circle(surf, _shade(color, 0.4), (cx, _ry), _rr, 1)
    pygame.draw.circle(surf, _shade(color, 0.6), (cx, _ry), max(2, int(_rr * 0.7)), 1)


def _weapon_pod(surf, cx, cy, r, pos_x, pos_y, color, barrel_frac=0.12):
    """Draw a weapon pod (housing + vertical barrel) at fractional position."""
    _px2 = int(cx + pos_x * r)
    _py2 = int(cy + pos_y * r)
    _pw = max(3, int(r * 0.05))
    _ph = max(6, int(r * 0.12))
    pygame.draw.rect(surf, _shade(color, 0.4),
                     (_px2 - _pw, _py2 - _ph // 2, _pw * 2, _ph))
    pygame.draw.rect(surf, _shade(color, 0.2),
                     (_px2 - _pw, _py2 - _ph // 2, _pw * 2, _ph), 1)
    _weapon_port_v(surf, _px2, _py2 - _ph // 2,
                   _add(color, 30), max(4, int(r * barrel_frac)), 2)


# --- Detailed ship drawing functions per behavior archetype ---
# ALL ships face UP (nose at negative y, tail at positive y).
# This matches Enemy.draw(): _rot_angle = -_ang_snap - 90

def _draw_rush_ship(s, sz, base, tier):
    """Delta-wing interceptor. Faces UP. Sharp nose, swept delta wings."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Twin engine nacelles at tail --
    for _ex in (-0.2, 0.2):
        _hull_layer(s, cx, cy, r,
                    [(_ex - 0.07, 0.38), (_ex + 0.07, 0.38),
                     (_ex + 0.08, 0.56), (_ex - 0.08, 0.56)],
                    _dk2, _dk)
    _engine_cluster(s, cx, cy, r, [(-0.2, 0.6), (0.2, 0.6)], radius_frac=0.07)

    # -- Swept delta wings --
    for _wx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.12, -0.02), (_wx * 0.75, 0.3),
                     (_wx * 0.68, 0.44), (_wx * 0.14, 0.22)],
                    _dk2, _dk)
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.16, 0.02), (_wx * 0.58, 0.26),
                     (_wx * 0.52, 0.38), (_wx * 0.18, 0.18)],
                    _md, _dk2)
        pygame.draw.line(s, _lt,
                        (int(cx + _wx * 0.14 * r), int(cy)),
                        (int(cx + _wx * 0.68 * r), int(cy + 0.32 * r)), 1)
        if tier >= 2:
            _detail_rect(s, cx, cy, r, _wx * 0.6, 0.34, 0.06, 0.08, _md2, _dk)

    # -- Main hull shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.92), (-0.28, -0.08), (-0.3, 0.2),
                 (-0.22, 0.48), (0.22, 0.48), (0.3, 0.2), (0.28, -0.08)],
                _dk, _dk)

    # -- Main hull body --
    _hull_layer(s, cx, cy, r,
                [(0, -0.88), (-0.24, -0.06), (-0.26, 0.18),
                 (-0.2, 0.44), (0.2, 0.44), (0.26, 0.18), (0.24, -0.06)],
                _md, _dk2)

    # -- Inner fuselage panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.62), (-0.14, 0.0), (-0.15, 0.22),
                 (-0.1, 0.38), (0.1, 0.38), (0.15, 0.22), (0.14, 0.0)],
                _md2, _dk2)

    # -- Nose cone accent --
    _hull_layer(s, cx, cy, r,
                [(0, -0.9), (-0.1, -0.5), (0.1, -0.5)],
                _lt, _dk2)

    # -- Central spine --
    _spine_line(s, cx, cy, r, -0.85, 0.42, _dk2)

    # -- Panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.2, 0.08), (0.2, 0.08)),
        ((-0.15, -0.25), (0.15, -0.25)),
        ((-0.18, 0.28), (0.18, 0.28)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.08, 0.16, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.08, 0.16, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.32, 0.06, 0.04, _dk2, _dk)

    # -- Cockpit canopy --
    _cockpit_canopy(s, cx, cy, r, 0, -0.42, _hi, 0.06, 0.12)

    # --- Tier 4+ Capital Interceptor ---
    if tier >= 4:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.62, 0.15), (_wx * 0.92, 0.24),
                         (_wx * 0.86, 0.38), (_wx * 0.58, 0.3)],
                        _shade(base, 0.35), _dk)
            _weapon_port_v(s, int(cx + _wx * 0.76 * r), int(cy + 0.16 * r),
                          _hi, max(4, int(r * 0.12)), 2)
        _engine_cluster(s, cx, cy, r, [(-0.38, 0.54), (0.38, 0.54)],
                        radius_frac=0.05)
    if tier >= 5:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.82, 0.08), (_wx * 1.08, 0.16),
                         (_wx * 1.04, 0.3), (_wx * 0.8, 0.24)],
                        _shade(base, 0.3), _dk)
            _weapon_port_v(s, int(cx + _wx * 0.95 * r), int(cy + 0.1 * r),
                          _lt, max(3, int(r * 0.1)), 1)
        for _bx in (-0.06, 0.06):
            _weapon_port_v(s, int(cx + _bx * r), int(cy - r * 0.62),
                          _hi, max(6, int(r * 0.18)), 2)
        _reactor_core(s, cx, cy, r, _hi, y_frac=0.08, radius_frac=0.1)


def _draw_strafe_ship(s, sz, base, tier):
    """Wide-wing fighter. Faces UP. Balanced wings with engine nacelles."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Wing engine nacelles --
    for _wx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.38, 0.18), (_wx * 0.48, 0.18),
                     (_wx * 0.49, 0.52), (_wx * 0.37, 0.52)],
                    _dk2, _dk)
    _engine_cluster(s, cx, cy, r, [(-0.43, 0.56), (0.43, 0.56)], radius_frac=0.06)

    # -- Wide wings --
    for _wx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.14, -0.12), (_wx * 0.88, 0.12),
                     (_wx * 0.84, 0.3), (_wx * 0.55, 0.44),
                     (_wx * 0.16, 0.28)],
                    _shade(base, 0.4), _dk)
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.2, -0.04), (_wx * 0.68, 0.14),
                     (_wx * 0.62, 0.28), (_wx * 0.22, 0.2)],
                    _md, _dk2)
        pygame.draw.line(s, _hi,
                        (int(cx + _wx * 0.16 * r), int(cy - 0.08 * r)),
                        (int(cx + _wx * 0.82 * r), int(cy + 0.14 * r)), 1)
        if tier >= 2:
            _weapon_port_v(s, int(cx + _wx * 0.55 * r), int(cy + 0.1 * r),
                          _lt, max(4, int(r * 0.1)), 2)

    # -- Fuselage shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.82), (-0.24, -0.18), (-0.28, 0.12),
                 (-0.2, 0.5), (0.2, 0.5), (0.28, 0.12), (0.24, -0.18)],
                _dk, _dk)

    # -- Fuselage main --
    _hull_layer(s, cx, cy, r,
                [(0, -0.78), (-0.2, -0.14), (-0.24, 0.1),
                 (-0.18, 0.46), (0.18, 0.46), (0.24, 0.1), (0.2, -0.14)],
                _md, _dk2)

    # -- Inner body panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.55), (-0.12, -0.06), (-0.14, 0.16),
                 (-0.1, 0.35), (0.1, 0.35), (0.14, 0.16), (0.12, -0.06)],
                _md2, _dk2)

    # -- Nose accent --
    _hull_layer(s, cx, cy, r,
                [(0, -0.8), (-0.08, -0.46), (0.08, -0.46)],
                _lt, _dk2)

    # -- Spine --
    _spine_line(s, cx, cy, r, -0.75, 0.44, _dk2)

    # -- Panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.18, 0.0), (0.18, 0.0)),
        ((-0.15, 0.24), (0.15, 0.24)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.06, 0.08, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.06, 0.08, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.3, 0.06, 0.04, _dk2, _dk)

    # -- Cockpit canopy --
    _cockpit_canopy(s, cx, cy, r, 0, -0.36, _hi, 0.07, 0.13)

    # --- Tier 4+ Heavy Fighter ---
    if tier >= 4:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.72, 0.06), (_wx * 1.0, 0.14),
                         (_wx * 0.96, 0.3), (_wx * 0.68, 0.24)],
                        _shade(base, 0.35), _dk)
            _weapon_pod(s, cx, cy, r, _wx * 0.86, 0.12, _lt)
        _engine_cluster(s, cx, cy, r,
                        [(-0.56, 0.52), (0.56, 0.52)], radius_frac=0.05)
        for _wx in (-1, 1):
            _detail_rect(s, cx, cy, r, _wx * 0.34, 0.08, 0.06, 0.06, _dk2, _dk)
    if tier >= 5:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.92, -0.02), (_wx * 1.14, 0.1),
                         (_wx * 1.1, 0.26), (_wx * 0.88, 0.18)],
                        _shade(base, 0.28), _dk)
            _weapon_port_v(s, int(cx + _wx * 1.04 * r), int(cy + 0.04 * r),
                          _lt, max(5, int(r * 0.14)), 2)
            _weapon_port_v(s, int(cx + _wx * 0.68 * r), int(cy - 0.04 * r),
                          _lt, max(4, int(r * 0.12)), 2)
        _engine_cluster(s, cx, cy, r,
                        [(-0.7, 0.48), (0.7, 0.48)], radius_frac=0.04)
        _reactor_core(s, cx, cy, r, _hi, y_frac=0.04, radius_frac=0.14)


def _draw_snipe_ship(s, sz, base, tier):
    """Long-range precision ship. Faces UP. Elongated body with barrel."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Long barrel extending from nose upward --
    _bw = max(3, int(r * 0.08))
    _blen = int(r * 0.55)
    _bx = cx - _bw // 2
    _by = int(cy - r * 0.88)
    pygame.draw.rect(s, _shade(base, 0.45), (_bx, _by, _bw, _blen))
    pygame.draw.rect(s, _dk, (_bx, _by, _bw, _blen), 1)
    pygame.draw.circle(s, _hi, (cx, _by), max(2, int(r * 0.06)))
    pygame.draw.circle(s, _add(_hi, 40), (cx, _by), max(1, int(r * 0.03)))

    # -- Stabilizer fins at tail --
    for _fx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_fx * 0.14, 0.26), (_fx * 0.56, 0.42),
                     (_fx * 0.52, 0.55), (_fx * 0.12, 0.4)],
                    _shade(base, 0.4), _dk)
        pygame.draw.line(s, _lt,
                        (int(cx + _fx * 0.16 * r), int(cy + 0.28 * r)),
                        (int(cx + _fx * 0.5 * r), int(cy + 0.44 * r)), 1)

    # -- Engine at tail --
    _engine_cluster(s, cx, cy, r, [(0, 0.6)], radius_frac=0.08)

    # -- Main body shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.48), (-0.26, -0.08), (-0.28, 0.2),
                 (-0.22, 0.48), (0.22, 0.48), (0.28, 0.2), (0.26, -0.08)],
                _dk, _dk)

    # -- Main body --
    _hull_layer(s, cx, cy, r,
                [(0, -0.44), (-0.22, -0.04), (-0.24, 0.18),
                 (-0.2, 0.44), (0.2, 0.44), (0.24, 0.18), (0.22, -0.04)],
                _md, _dk2)

    # -- Inner panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.3), (-0.12, 0.02), (-0.14, 0.2),
                 (-0.1, 0.35), (0.1, 0.35), (0.14, 0.2), (0.12, 0.02)],
                _md2, _dk2)

    # -- Barrel bracket --
    pygame.draw.line(s, _dk, (int(cx - r * 0.1), int(cy - r * 0.3)),
                    (int(cx + r * 0.1), int(cy - r * 0.3)), 2)

    # -- Targeting rails (tier 2+) --
    if tier >= 2:
        for _sx in (-0.06, 0.06):
            pygame.draw.line(s, _hi,
                            (int(cx + _sx * r), int(cy - r * 0.58)),
                            (int(cx + _sx * r), int(cy - r * 0.4)), 1)

    # -- Spine --
    _spine_line(s, cx, cy, r, -0.28, 0.42, _dk2)

    # -- Panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.18, 0.08), (0.18, 0.08)),
        ((-0.16, 0.26), (0.16, 0.26)),
        ((-0.12, -0.12), (0.12, -0.12)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.08, 0.02, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.08, 0.02, 0.05, 0.04, _dk2, _dk)

    # -- Cockpit (small, behind barrel) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.18, _hi, 0.06, 0.1)

    # --- Tier 4+ Heavy Sniper ---
    if tier >= 4:
        for _fx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_fx * 0.42, 0.3), (_fx * 0.68, 0.38),
                         (_fx * 0.64, 0.52), (_fx * 0.38, 0.46)],
                        _shade(base, 0.35), _dk)
            _weapon_port_v(s, int(cx + _fx * 0.55 * r), int(cy + 0.32 * r),
                          _lt, max(3, int(r * 0.1)), 1)
        for _ry2 in (-0.7, -0.55, -0.42):
            _rw2 = max(2, int(r * 0.06))
            pygame.draw.line(s, _dk,
                            (int(cx - _rw2), int(cy + _ry2 * r)),
                            (int(cx + _rw2), int(cy + _ry2 * r)), 1)
    if tier >= 5:
        for _bx2 in (-0.04, 0.04):
            _bw3 = max(2, int(r * 0.05))
            _blen3 = int(r * 0.35)
            _bx3 = int(cx + _bx2 * r) - _bw3 // 2
            _by3 = int(cy - r * 0.72)
            pygame.draw.rect(s, _shade(base, 0.42), (_bx3, _by3, _bw3, _blen3))
            pygame.draw.rect(s, _dk, (_bx3, _by3, _bw3, _blen3), 1)
            pygame.draw.circle(s, _hi, (int(cx + _bx2 * r), _by3),
                              max(1, int(r * 0.04)))
        for _fx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_fx * 0.52, 0.36), (_fx * 0.82, 0.44),
                         (_fx * 0.78, 0.56), (_fx * 0.48, 0.5)],
                        _shade(base, 0.3), _dk)
            _engine_glow(s, int(cx + _fx * 0.65 * r), int(cy + 0.5 * r),
                        (255, 140, 0), max(1, int(r * 0.04)))
        _reactor_core(s, cx, cy, r, _hi, y_frac=0.06, radius_frac=0.1)


def _draw_orbit_ship(s, sz, base, tier):
    """Heavy gunship. Faces UP. Wide hexagonal hull with turret."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Triple engines at tail --
    for _ex in (-0.3, 0, 0.3):
        _hull_layer(s, cx, cy, r,
                    [(_ex - 0.07, 0.38), (_ex + 0.07, 0.38),
                     (_ex + 0.08, 0.54), (_ex - 0.08, 0.54)],
                    _dk2, _dk)
    _engine_cluster(s, cx, cy, r,
                    [(-0.3, 0.58), (0, 0.62), (0.3, 0.58)], radius_frac=0.06)

    # -- Wide hexagonal outer hull --
    _hull_layer(s, cx, cy, r,
                [(0, -0.56), (-0.4, -0.42), (-0.62, -0.08), (-0.58, 0.28),
                 (-0.38, 0.52), (0.38, 0.52), (0.58, 0.28), (0.62, -0.08), (0.4, -0.42)],
                _dk, _dk)

    # -- Main hull --
    _hull_layer(s, cx, cy, r,
                [(0, -0.5), (-0.36, -0.36), (-0.56, -0.06), (-0.52, 0.25),
                 (-0.34, 0.48), (0.34, 0.48), (0.52, 0.25), (0.56, -0.06), (0.36, -0.36)],
                _md, _dk2)

    # -- Armor plate panels (left + right) --
    _hull_layer(s, cx, cy, r,
                [(-0.16, -0.34), (-0.44, -0.26), (-0.48, -0.04), (-0.3, -0.06)],
                _md2, _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.16, -0.34), (0.44, -0.26), (0.48, -0.04), (0.3, -0.06)],
                _md2, _dk2)

    # -- Lower armor plates --
    _hull_layer(s, cx, cy, r,
                [(-0.16, 0.12), (-0.46, 0.2), (-0.4, 0.42), (-0.16, 0.36)],
                _shade(base, 0.55), _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.16, 0.12), (0.46, 0.2), (0.4, 0.42), (0.16, 0.36)],
                _shade(base, 0.55), _dk2)

    # -- Center core --
    _hull_layer(s, cx, cy, r,
                [(0, -0.18), (-0.16, -0.06), (-0.18, 0.12),
                 (-0.1, 0.26), (0.1, 0.26), (0.18, 0.12), (0.16, -0.06)],
                base, _dk2)

    # -- Turret dome --
    _tr = max(4, int(r * 0.13))
    _ty = int(cy - r * 0.02)
    pygame.draw.circle(s, _shade(base, 0.7), (cx, _ty), _tr)
    pygame.draw.circle(s, _dk, (cx, _ty), _tr, 1)
    if tier >= 2:
        _weapon_port_v(s, cx, int(cy - r * 0.12), _hi, max(4, int(r * 0.14)), 2)

    # -- Side gun ports --
    for _gx in (-0.42, 0.42):
        _weapon_port_v(s, int(cx + _gx * r), int(cy + 0.02 * r), _lt, max(3, int(r * 0.1)), 2)

    # -- Spine --
    _spine_line(s, cx, cy, r, -0.48, 0.46, _dk2)

    # -- Panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.36, -0.06), (0.36, -0.06)),
        ((-0.36, 0.2), (0.36, 0.2)),
        ((-0.3, -0.34), (-0.3, 0.42)),
        ((0.3, -0.34), (0.3, 0.42)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.22, 0.04, 0.06, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.22, 0.04, 0.06, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.34, 0.08, 0.04, _dk2, _dk)

    # -- Cockpit canopy --
    _cockpit_canopy(s, cx, cy, r, 0, -0.3, _hi, 0.08, 0.12)

    # --- Tier 4+ Heavy Gunship ---
    if tier >= 4:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.56, -0.16), (_wx * 0.78, -0.06),
                         (_wx * 0.76, 0.18), (_wx * 0.54, 0.12)],
                        _shade(base, 0.38), _dk)
            _weapon_port_v(s, int(cx + _wx * 0.68 * r), int(cy - 0.1 * r),
                          _hi, max(5, int(r * 0.14)), 2)
            _weapon_port_v(s, int(cx + _wx * 0.56 * r), int(cy + 0.16 * r),
                          _lt, max(4, int(r * 0.1)), 2)
        _engine_cluster(s, cx, cy, r,
                        [(-0.44, 0.56), (0.44, 0.56)], radius_frac=0.05)
    if tier >= 5:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.7, -0.22), (_wx * 0.94, -0.1),
                         (_wx * 0.92, 0.14), (_wx * 0.68, 0.06)],
                        _shade(base, 0.32), _dk)
            _weapon_pod(s, cx, cy, r, _wx * 0.82, -0.04, _lt)
            _weapon_port_v(s, int(cx + _wx * 0.82 * r), int(cy + 0.1 * r),
                          _lt, max(4, int(r * 0.12)), 2)
        _engine_cluster(s, cx, cy, r,
                        [(-0.54, 0.54), (0.54, 0.54)], radius_frac=0.04)
        _reactor_core(s, cx, cy, r, _hi, y_frac=-0.02, radius_frac=0.2)


def _draw_teleport_ship(s, sz, base, tier):
    """Alien phase ship. Faces UP. Three-pronged claw with energy core."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Three prongs reaching upward --
    # Center prong (longest)
    _hull_layer(s, cx, cy, r,
                [(0, -0.9), (-0.1, -0.58), (-0.1, -0.22),
                 (0.1, -0.22), (0.1, -0.58)],
                _md, _dk)

    # Left prong
    _hull_layer(s, cx, cy, r,
                [(-0.36, -0.62), (-0.26, -0.4), (-0.18, -0.18),
                 (-0.3, -0.14), (-0.5, -0.34), (-0.46, -0.52)],
                _shade(base, 0.42), _dk)

    # Right prong
    _hull_layer(s, cx, cy, r,
                [(0.36, -0.62), (0.26, -0.4), (0.18, -0.18),
                 (0.3, -0.14), (0.5, -0.34), (0.46, -0.52)],
                _shade(base, 0.42), _dk)

    # -- Central body (bulbous rear) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.22), (-0.32, -0.12), (-0.44, 0.1), (-0.38, 0.36),
                 (-0.2, 0.5), (0.2, 0.5), (0.38, 0.36), (0.44, 0.1), (0.32, -0.12)],
                _md, _dk)

    # -- Inner body panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.12), (-0.2, -0.02), (-0.28, 0.14), (-0.22, 0.32),
                 (-0.1, 0.4), (0.1, 0.4), (0.22, 0.32), (0.28, 0.14), (0.2, -0.02)],
                base, _dk2)

    # -- Energy core (glowing orb at center) --
    _core_r = max(4, int(r * 0.14))
    _core_y = int(cy + r * 0.12)
    _gs = _surf(sz, sz)
    pygame.draw.circle(_gs, (*_hi[:3], 40), (cx, _core_y), _core_r + 4)
    s.blit(_gs, (0, 0))
    pygame.draw.circle(s, _hi, (cx, _core_y), _core_r)
    pygame.draw.circle(s, _add(_hi, 60), (cx, _core_y), max(1, _core_r - 2))
    pygame.draw.circle(s, (255, 255, 255), (cx, _core_y), max(1, _core_r - 3))

    # -- Energy veins from core to prongs --
    for _vx in (-0.22, 0, 0.22):
        pygame.draw.line(s, _hi,
                        (int(cx + _vx * r), _core_y),
                        (int(cx + _vx * r * 1.1), int(cy - r * 0.38)), 1)

    # -- Phase effect lines (tier 2+) --
    if tier >= 2:
        for _i in range(3):
            _ly = int(cy - r * 0.05 + _i * r * 0.12)
            pygame.draw.line(s, _lt,
                            (int(cx - r * 0.22), _ly),
                            (int(cx + r * 0.22), _ly), 1)

    # -- Engine glow at tail --
    _engine_cluster(s, cx, cy, r, [(0, 0.55)],
                    color=_hi, radius_frac=0.06)

    # --- Tier 4+ Phase Capital ---
    if tier >= 4:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.52, -0.48), (_wx * 0.42, -0.28),
                         (_wx * 0.34, -0.1), (_wx * 0.44, -0.08),
                         (_wx * 0.6, -0.24), (_wx * 0.62, -0.4)],
                        _shade(base, 0.38), _dk)
        _core_r4 = max(5, int(r * 0.18))
        _core_y4 = int(cy + r * 0.12)
        pygame.draw.circle(s, _hi, (cx, _core_y4), _core_r4)
        pygame.draw.circle(s, _add(_hi, 60), (cx, _core_y4), max(2, _core_r4 - 2))
        pygame.draw.circle(s, (255, 255, 255), (cx, _core_y4), max(1, _core_r4 - 3))
    if tier >= 5:
        for _wx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_wx * 0.64, -0.38), (_wx * 0.56, -0.18),
                         (_wx * 0.48, 0.0), (_wx * 0.58, 0.04),
                         (_wx * 0.72, -0.14), (_wx * 0.74, -0.3)],
                        _shade(base, 0.34), _dk)
            pygame.draw.circle(s, _hi,
                              (int(cx + _wx * 0.68 * r), int(cy - 0.36 * r)),
                              max(2, int(r * 0.05)))
        for _nx, _ny in [(-0.28, 0.22), (0.28, 0.22)]:
            _nr5 = max(3, int(r * 0.08))
            pygame.draw.circle(s, _hi,
                              (int(cx + _nx * r), int(cy + _ny * r)), _nr5)
            pygame.draw.circle(s, _add(_hi, 80),
                              (int(cx + _nx * r), int(cy + _ny * r)),
                              max(1, _nr5 - 2))
        _reactor_core(s, cx, cy, r, _hi, y_frac=0.12, radius_frac=0.16)


def _draw_swarm_ship(s, sz, base, tier):
    """Compact drone. Faces UP. Small clean triangular unit."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Outer body shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.88), (-0.54, 0.2), (-0.48, 0.46),
                 (-0.18, 0.52), (0.18, 0.52), (0.48, 0.46), (0.54, 0.2)],
                _dk, _dk)

    # -- Main body --
    _hull_layer(s, cx, cy, r,
                [(0, -0.82), (-0.48, 0.18), (-0.42, 0.42),
                 (-0.15, 0.48), (0.15, 0.48), (0.42, 0.42), (0.48, 0.18)],
                _md, _dk2)

    # -- Inner panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.48), (-0.2, 0.1), (-0.18, 0.3),
                 (0.18, 0.3), (0.2, 0.1)],
                _md2, _dk2)

    # -- Wing accents --
    for _wx in (-1, 1):
        pygame.draw.line(s, _lt,
                        (int(cx + _wx * 0.08 * r), int(cy - 0.22 * r)),
                        (int(cx + _wx * 0.44 * r), int(cy + 0.26 * r)), 1)

    # -- Spine --
    _spine_line(s, cx, cy, r, -0.78, 0.44, _dk2)

    # -- Sensor eye --
    _er = max(2, int(r * 0.1))
    _ey = int(cy - r * 0.18)
    pygame.draw.circle(s, _hi, (cx, _ey), _er)
    pygame.draw.circle(s, _add(_hi, 50), (cx, _ey), max(1, _er - 1))

    # -- Engine glow at tail --
    _engine_glow(s, cx, int(cy + r * 0.5), (255, 140, 0), max(1, int(r * 0.06)))

    # --- Tier 4+ Enhanced Swarm Unit ---
    if tier >= 4:
        for _wx in (-1, 1):
            pygame.draw.line(s, _lt,
                            (int(cx + _wx * 0.36 * r), int(cy + 0.12 * r)),
                            (int(cx + _wx * 0.56 * r), int(cy + 0.3 * r)), 1)
        _er4 = max(2, int(r * 0.12))
        _ey4 = int(cy - r * 0.18)
        pygame.draw.circle(s, _add(_hi, 30), (cx, _ey4), _er4)
        pygame.draw.circle(s, (255, 255, 255), (cx, _ey4), max(1, _er4 - 1))


def _draw_bomb_ship(s, sz, base, tier):
    """Bomber / explosive carrier. Faces UP. Round body with payload bays."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Bomb bay pods (on sides, behind body) --
    for _bx in (-0.36, 0.36):
        _hull_layer(s, cx, cy, r,
                    [(_bx - 0.12, -0.1), (_bx + 0.12, -0.1),
                     (_bx + 0.12, 0.24), (_bx - 0.12, 0.24)],
                    _shade(base, 0.38), _dk)
        pygame.draw.circle(s, (255, 80, 30),
                          (int(cx + _bx * r), int(cy + 0.06 * r)),
                          max(1, int(r * 0.04)))

    # -- Main round body --
    _br = int(r * 0.52)
    pygame.draw.circle(s, _dk, (cx, cy), _br + 2)
    pygame.draw.circle(s, _md, (cx, cy), _br)
    pygame.draw.circle(s, _dk, (cx, cy), _br, 1)

    # -- Inner ring --
    pygame.draw.circle(s, base, (cx, cy), int(_br * 0.65))
    pygame.draw.circle(s, _dk2, (cx, cy), int(_br * 0.65), 1)

    # -- Warning chevron stripes --
    _wc = _shade((255, 200, 0), 0.7)
    for _i in range(-1, 2):
        _cy2 = int(cy + _i * r * 0.18)
        _step = int(r * 0.1)
        pygame.draw.line(s, _wc, (int(cx - r * 0.14), _cy2), (cx, _cy2 - _step), 1)
        pygame.draw.line(s, _wc, (cx, _cy2 - _step), (int(cx + r * 0.14), _cy2), 1)

    # -- Detonator at nose (top) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.78), (-0.1, -0.52), (0.1, -0.52)],
                _hi, _dk)
    pygame.draw.circle(s, (255, 100, 30),
                      (cx, int(cy - r * 0.76)), max(2, int(r * 0.06)))
    pygame.draw.circle(s, (255, 200, 100),
                      (cx, int(cy - r * 0.76)), max(1, int(r * 0.03)))

    # -- Stabilizer fins at tail --
    for _fx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_fx * 0.2, 0.3), (_fx * 0.52, 0.44),
                     (_fx * 0.44, 0.56)],
                    _shade(base, 0.4), _dk)

    # -- Engine at tail --
    _engine_cluster(s, cx, cy, r, [(0, 0.58)], radius_frac=0.08)

    # -- Radiating spike details --
    for _i in range(6):
        _a = math.radians(60 * _i - 90)
        _x1 = cx + int(math.cos(_a) * r * 0.48)
        _y1 = cy + int(math.sin(_a) * r * 0.48)
        _x2 = cx + int(math.cos(_a) * r * 0.64)
        _y2 = cy + int(math.sin(_a) * r * 0.64)
        pygame.draw.line(s, _dk2, (_x1, _y1), (_x2, _y2), 1)

    # --- Tier 4+ Heavy Bomber ---
    if tier >= 4:
        for _bx4 in (-0.52, 0.52):
            _hull_layer(s, cx, cy, r,
                        [(_bx4 - 0.12, -0.14), (_bx4 + 0.12, -0.14),
                         (_bx4 + 0.12, 0.18), (_bx4 - 0.12, 0.18)],
                        _shade(base, 0.35), _dk)
            pygame.draw.circle(s, (255, 80, 30),
                              (int(cx + _bx4 * r), int(cy)),
                              max(2, int(r * 0.05)))
        pygame.draw.circle(s, _shade(base, 0.6), (cx, cy), int(r * 0.58), 2)
        for _i4 in range(6):
            _a4 = math.radians(60 * _i4 - 60)
            _x14 = cx + int(math.cos(_a4) * r * 0.54)
            _y14 = cy + int(math.sin(_a4) * r * 0.54)
            _x24 = cx + int(math.cos(_a4) * r * 0.72)
            _y24 = cy + int(math.sin(_a4) * r * 0.72)
            pygame.draw.line(s, _lt, (_x14, _y14), (_x24, _y24), 2)


def _draw_tank_ship(s, sz, base, tier):
    """Heavy assault ship. Faces UP. Massive blocky hull with layered armor."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.15)
    _dk2 = _shade(base, 0.3)
    _md = _shade(base, 0.5)
    _md2 = _shade(base, 0.65)
    _lt = _add(base, 15)
    _hi = _add(base, 45)

    # -- Triple engine cluster at tail --
    for _ex in (-0.3, 0, 0.3):
        _hull_layer(s, cx, cy, r,
                    [(_ex - 0.08, 0.4), (_ex + 0.08, 0.4),
                     (_ex + 0.09, 0.58), (_ex - 0.09, 0.58)],
                    _dk2, _dk)
    _engine_cluster(s, cx, cy, r,
                    [(-0.3, 0.62), (0, 0.66), (0.3, 0.62)], radius_frac=0.08)

    # -- Side armor blocks --
    for _sx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_sx * 0.32, -0.18), (_sx * 0.66, -0.1),
                     (_sx * 0.64, 0.34), (_sx * 0.3, 0.36)],
                    _shade(base, 0.38), _dk)
        pygame.draw.line(s, _dk2,
                        (int(cx + _sx * 0.46 * r), int(cy - 0.06 * r)),
                        (int(cx + _sx * 0.46 * r), int(cy + 0.22 * r)), 1)
        _weapon_port_v(s, int(cx + _sx * 0.5 * r), int(cy - 0.06 * r),
                      _lt, max(4, int(r * 0.14)), 2)

    # -- Main hull shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.66), (-0.36, -0.44), (-0.4, -0.08), (-0.38, 0.24),
                 (-0.26, 0.5), (0.26, 0.5), (0.38, 0.24), (0.4, -0.08), (0.36, -0.44)],
                _dk, _dk)

    # -- Main hull --
    _hull_layer(s, cx, cy, r,
                [(0, -0.6), (-0.32, -0.4), (-0.36, -0.06), (-0.34, 0.2),
                 (-0.22, 0.46), (0.22, 0.46), (0.34, 0.2), (0.36, -0.06), (0.32, -0.4)],
                _md, _dk2)

    # -- Upper armor plates (left + right) --
    _hull_layer(s, cx, cy, r,
                [(-0.08, -0.38), (-0.28, -0.28), (-0.3, -0.04), (-0.1, -0.08)],
                _md2, _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.08, -0.38), (0.28, -0.28), (0.3, -0.04), (0.1, -0.08)],
                _md2, _dk2)

    # -- Lower armor plates --
    _hull_layer(s, cx, cy, r,
                [(-0.08, 0.08), (-0.28, 0.14), (-0.26, 0.34), (-0.1, 0.36)],
                _shade(base, 0.58), _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.08, 0.08), (0.28, 0.14), (0.26, 0.34), (0.1, 0.36)],
                _shade(base, 0.58), _dk2)

    # -- Center core --
    _hull_layer(s, cx, cy, r,
                [(0, -0.2), (-0.12, -0.06), (-0.14, 0.14),
                 (-0.08, 0.28), (0.08, 0.28), (0.14, 0.14), (0.12, -0.06)],
                base, _dk2)

    # -- Ram plate at nose --
    _hull_layer(s, cx, cy, r,
                [(0, -0.62), (-0.2, -0.42), (0.2, -0.42)],
                _shade(base, 0.7), _dk)
    _weapon_port_v(s, cx, int(cy - r * 0.42), _hi, max(5, int(r * 0.18)), 2)

    # -- Spine --
    _spine_line(s, cx, cy, r, -0.55, 0.44, _dk2)

    # -- Cross panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.3, -0.02), (0.3, -0.02)),
        ((-0.25, -0.26), (0.25, -0.26)),
        ((-0.2, 0.22), (0.2, 0.22)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.1, 0.04, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.1, 0.04, 0.05, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.16, 0.06, 0.04, _dk2, _dk)

    # -- Cockpit (small, recessed behind ram plate) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.3, _hi, 0.06, 0.08)

    # --- Tier 4+ Capital Warship ---
    if tier >= 4:
        for _sx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_sx * 0.58, -0.14), (_sx * 0.82, -0.04),
                         (_sx * 0.8, 0.22), (_sx * 0.56, 0.16)],
                        _shade(base, 0.35), _dk)
            _weapon_port_v(s, int(cx + _sx * 0.7 * r), int(cy - 0.02 * r),
                          _hi, max(5, int(r * 0.14)), 2)
            _hull_layer(s, cx, cy, r,
                        [(_sx * 0.34, 0.3), (_sx * 0.58, 0.34),
                         (_sx * 0.54, 0.48), (_sx * 0.3, 0.44)],
                        _shade(base, 0.42), _dk)
        _engine_cluster(s, cx, cy, r,
                        [(-0.44, 0.58), (0.44, 0.58)], radius_frac=0.06)
    if tier >= 5:
        for _sx in (-1, 1):
            _hull_layer(s, cx, cy, r,
                        [(_sx * 0.74, -0.2), (_sx * 1.0, -0.08),
                         (_sx * 0.98, 0.16), (_sx * 0.72, 0.1)],
                        _shade(base, 0.3), _dk)
            for _gy5 in (-0.08, 0.0, 0.08):
                _weapon_port_v(s, int(cx + _sx * 0.88 * r), int(cy + _gy5 * r),
                              _lt, max(4, int(r * 0.1)), 1)
            _weapon_pod(s, cx, cy, r, _sx * 0.86, 0.06, _lt)
        _engine_cluster(s, cx, cy, r,
                        [(-0.56, 0.56), (0.56, 0.56)], radius_frac=0.05)
        _reactor_core(s, cx, cy, r, _hi, y_frac=-0.02, radius_frac=0.22)


# =======================================================================
#  PIRATE SHIP DESIGNS — Elite variants with crimson accents
#  Darker, grittier palette. More detailed than standard ships.
#  Shared crimson accent stripe/marking identifies them as pirates.
# =======================================================================

_PIRATE_ACCENT = (220, 50, 60)     # crimson red — shared pirate identity
_PIRATE_ACCENT_HI = (255, 100, 80) # bright accent for highlights


def _draw_pirate_cutlass(s, sz, base, tier):
    """Cutlass Jack — Aggressive ram ship with blade-like prow.
    Rush behavior. No guns, all speed. Reinforced ramming bow."""
    cx = cy = sz // 2
    r = sz * 0.44
    # Darker, grittier pirate palette
    _dk = _shade(base, 0.12)
    _dk2 = _shade(base, 0.25)
    _md = _shade(base, 0.42)
    _md2 = _shade(base, 0.58)
    _lt = _add(base, 10)
    _hi = _add(base, 35)

    # -- Twin afterburner nacelles (speed-focused) --
    for _ex in (-0.24, 0.24):
        _hull_layer(s, cx, cy, r,
                    [(_ex - 0.09, 0.32), (_ex + 0.09, 0.32),
                     (_ex + 0.1, 0.56), (_ex - 0.1, 0.56)],
                    _dk2, _dk)
        # Extra thruster ring detail
        pygame.draw.line(s, _md,
                        (int(cx + (_ex - 0.08) * r), int(cy + 0.48 * r)),
                        (int(cx + (_ex + 0.08) * r), int(cy + 0.48 * r)), 1)
    _engine_cluster(s, cx, cy, r, [(-0.24, 0.6), (0.24, 0.6)], radius_frac=0.08)

    # -- Blade-edge wings (cutlass-shaped) --
    for _wx in (-1, 1):
        # Outer blade sweep
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.14, -0.4), (_wx * 0.72, -0.06),
                     (_wx * 0.78, 0.18), (_wx * 0.6, 0.38),
                     (_wx * 0.16, 0.2)],
                    _dk2, _dk)
        # Inner wing plate
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.18, -0.28), (_wx * 0.54, -0.02),
                     (_wx * 0.52, 0.22), (_wx * 0.2, 0.12)],
                    _md, _dk2)
        # Crimson blade-edge accent stripe
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + _wx * 0.16 * r), int(cy - 0.36 * r)),
                        (int(cx + _wx * 0.74 * r), int(cy - 0.02 * r)), 2)
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + _wx * 0.74 * r), int(cy - 0.02 * r)),
                        (int(cx + _wx * 0.76 * r), int(cy + 0.18 * r)), 2)
        # Battle scar detail
        if tier >= 3:
            pygame.draw.line(s, _dk,
                            (int(cx + _wx * 0.35 * r), int(cy - 0.08 * r)),
                            (int(cx + _wx * 0.42 * r), int(cy + 0.14 * r)), 1)

    # -- Main hull shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.96), (-0.28, -0.3), (-0.3, 0.06),
                 (-0.24, 0.42), (0.24, 0.42), (0.3, 0.06), (0.28, -0.3)],
                _dk, _dk)

    # -- Main hull body --
    _hull_layer(s, cx, cy, r,
                [(0, -0.92), (-0.24, -0.26), (-0.26, 0.04),
                 (-0.2, 0.38), (0.2, 0.38), (0.26, 0.04), (0.24, -0.26)],
                _md, _dk2)

    # -- Reinforced ram plate at nose --
    _hull_layer(s, cx, cy, r,
                [(0, -0.94), (-0.18, -0.56), (-0.2, -0.32),
                 (0.2, -0.32), (0.18, -0.56)],
                _md2, _dk2)
    # Ram plate edge highlight
    pygame.draw.line(s, _PIRATE_ACCENT_HI,
                    (int(cx - 0.16 * r), int(cy - 0.54 * r)),
                    (int(cx), int(cy - 0.92 * r)), 1)
    pygame.draw.line(s, _PIRATE_ACCENT_HI,
                    (int(cx + 0.16 * r), int(cy - 0.54 * r)),
                    (int(cx), int(cy - 0.92 * r)), 1)

    # -- Inner fuselage panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.52), (-0.12, -0.12), (-0.13, 0.12),
                 (-0.08, 0.32), (0.08, 0.32), (0.13, 0.12), (0.12, -0.12)],
                _md2, _dk2)

    # -- Crimson pirate war stripe (center hull) --
    pygame.draw.line(s, _PIRATE_ACCENT,
                    (int(cx), int(cy - 0.5 * r)),
                    (int(cx), int(cy + 0.3 * r)), 2)

    # -- Spine seam --
    _spine_line(s, cx, cy, r, -0.88, 0.36, _dk2)

    # -- Panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.22, -0.14), (0.22, -0.14)),
        ((-0.18, 0.1), (0.18, 0.1)),
        ((-0.14, 0.28), (0.14, 0.28)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.08, -0.02, 0.04, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.08, -0.02, 0.04, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.2, 0.05, 0.04, _PIRATE_ACCENT, _dk)

    # -- Cockpit canopy (aggressive, narrow) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.38, _hi, 0.05, 0.1)


def _draw_pirate_gunner(s, sz, base, tier):
    """Iron Mags — Heavy gunship bristling with weapon mounts.
    Strafe behavior. Shielded. Burst-fire strafing attacks."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.12)
    _dk2 = _shade(base, 0.25)
    _md = _shade(base, 0.42)
    _md2 = _shade(base, 0.58)
    _lt = _add(base, 10)
    _hi = _add(base, 35)

    # -- Wing-mounted gun pod nacelles --
    for _wx in (-1, 1):
        # Gun pod housing
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.48, -0.08), (_wx * 0.6, -0.06),
                     (_wx * 0.62, 0.32), (_wx * 0.46, 0.34)],
                    _dk2, _dk)
        # Weapon barrel extending forward
        _weapon_port_v(s, int(cx + _wx * 0.54 * r), int(cy - 0.06 * r),
                      _PIRATE_ACCENT_HI, max(6, int(r * 0.16)), 2)
        # Pod engine
        _engine_cluster(s, cx, cy, r, [(_wx * 0.54, 0.38)], radius_frac=0.05)

    # -- Wing engine nacelles (inboard) --
    for _wx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.28, 0.26), (_wx * 0.38, 0.26),
                     (_wx * 0.39, 0.52), (_wx * 0.27, 0.52)],
                    _dk2, _dk)
    _engine_cluster(s, cx, cy, r, [(-0.33, 0.56), (0.33, 0.56)], radius_frac=0.06)

    # -- Wide attack wings --
    for _wx in (-1, 1):
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.16, -0.16), (_wx * 0.86, 0.04),
                     (_wx * 0.82, 0.24), (_wx * 0.5, 0.38),
                     (_wx * 0.18, 0.22)],
                    _shade(base, 0.35), _dk)
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.2, -0.08), (_wx * 0.66, 0.06),
                     (_wx * 0.62, 0.2), (_wx * 0.22, 0.14)],
                    _md, _dk2)
        # Crimson accent stripe along wing leading edge
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + _wx * 0.18 * r), int(cy - 0.14 * r)),
                        (int(cx + _wx * 0.84 * r), int(cy + 0.04 * r)), 2)
        # Wing armor plates
        _detail_rect(s, cx, cy, r, _wx * 0.4, 0.14, 0.08, 0.06, _md2, _dk)
        _detail_rect(s, cx, cy, r, _wx * 0.68, 0.16, 0.06, 0.05, _md2, _dk)

    # -- Fuselage shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.82), (-0.26, -0.22), (-0.28, 0.08),
                 (-0.22, 0.46), (0.22, 0.46), (0.28, 0.08), (0.26, -0.22)],
                _dk, _dk)

    # -- Fuselage main --
    _hull_layer(s, cx, cy, r,
                [(0, -0.78), (-0.22, -0.18), (-0.24, 0.06),
                 (-0.18, 0.42), (0.18, 0.42), (0.24, 0.06), (0.22, -0.18)],
                _md, _dk2)

    # -- Inner body panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.52), (-0.13, -0.08), (-0.14, 0.1),
                 (-0.1, 0.32), (0.1, 0.32), (0.14, 0.1), (0.13, -0.08)],
                _md2, _dk2)

    # -- Nose section --
    _hull_layer(s, cx, cy, r,
                [(0, -0.8), (-0.1, -0.5), (0.1, -0.5)],
                _lt, _dk2)
    # Forward weapon port
    _weapon_port_v(s, cx, int(cy - r * 0.5), _hi, max(4, int(r * 0.1)), 2)

    # -- Crimson command stripe --
    pygame.draw.line(s, _PIRATE_ACCENT,
                    (int(cx - 0.06 * r), int(cy - 0.72 * r)),
                    (int(cx - 0.06 * r), int(cy + 0.38 * r)), 1)
    pygame.draw.line(s, _PIRATE_ACCENT,
                    (int(cx + 0.06 * r), int(cy - 0.72 * r)),
                    (int(cx + 0.06 * r), int(cy + 0.38 * r)), 1)

    # -- Spine + seams --
    _spine_line(s, cx, cy, r, -0.76, 0.4, _dk2)
    _panel_seams(s, cx, cy, r, [
        ((-0.2, -0.04), (0.2, -0.04)),
        ((-0.16, 0.16), (0.16, 0.16)),
        ((-0.12, 0.3), (0.12, 0.3)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.08, 0.04, 0.04, 0.03, _PIRATE_ACCENT, _dk)
    _detail_rect(s, cx, cy, r, 0.08, 0.04, 0.04, 0.03, _PIRATE_ACCENT, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.24, 0.05, 0.04, _dk2, _dk)

    # -- Cockpit canopy --
    _cockpit_canopy(s, cx, cy, r, 0, -0.36, _hi, 0.07, 0.12)


def _draw_pirate_sniper(s, sz, base, tier):
    """Dead-Eye Voss — Long-range precision ship with extended barrel.
    Snipe behavior. Elegant, thin, professional killer."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.12)
    _dk2 = _shade(base, 0.25)
    _md = _shade(base, 0.42)
    _md2 = _shade(base, 0.58)
    _lt = _add(base, 10)
    _hi = _add(base, 35)

    # -- Single main engine (high power, focused thrust) --
    _hull_layer(s, cx, cy, r,
                [(-0.1, 0.4), (0.1, 0.4),
                 (0.12, 0.6), (-0.12, 0.6)],
                _dk2, _dk)
    _engine_cluster(s, cx, cy, r, [(0, 0.64)], radius_frac=0.09)

    # -- Stabilizer fins (asymmetric — scope side heavier) --
    for _wx in (-1, 1):
        _fin_w = 0.56 if _wx == -1 else 0.48  # asymmetric
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.12, 0.14), (_wx * _fin_w, 0.22),
                     (_wx * (_fin_w - 0.06), 0.44), (_wx * 0.14, 0.36)],
                    _dk2, _dk)
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.16, 0.18), (_wx * (_fin_w - 0.14), 0.24),
                     (_wx * (_fin_w - 0.18), 0.38), (_wx * 0.18, 0.3)],
                    _md, _dk2)
        # Crimson fin stripe
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + _wx * 0.14 * r), int(cy + 0.16 * r)),
                        (int(cx + _wx * (_fin_w - 0.04) * r), int(cy + 0.24 * r)), 1)

    # -- Scope housing (left side, asymmetric detail) --
    _hull_layer(s, cx, cy, r,
                [(-0.22, -0.58), (-0.32, -0.52),
                 (-0.34, -0.28), (-0.24, -0.24)],
                _md, _dk)
    # Scope lens
    _lens_x = int(cx - 0.28 * r)
    _lens_y = int(cy - 0.56 * r)
    pygame.draw.circle(s, _PIRATE_ACCENT, (_lens_x, _lens_y), max(2, int(r * 0.04)))
    pygame.draw.circle(s, _PIRATE_ACCENT_HI, (_lens_x, _lens_y), max(1, int(r * 0.02)))

    # -- Main hull shadow --
    _hull_layer(s, cx, cy, r,
                [(0, -0.94), (-0.18, -0.5), (-0.2, -0.12),
                 (-0.18, 0.22), (-0.14, 0.42), (0.14, 0.42),
                 (0.18, 0.22), (0.2, -0.12), (0.18, -0.5)],
                _dk, _dk)

    # -- Main hull body (elongated, sleek) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.9), (-0.14, -0.46), (-0.16, -0.1),
                 (-0.14, 0.2), (-0.1, 0.38), (0.1, 0.38),
                 (0.14, 0.2), (0.16, -0.1), (0.14, -0.46)],
                _md, _dk2)

    # -- Extended barrel (forward of hull) --
    _barrel_w = 0.04
    _barrel_top = -0.94
    _barrel_bot = -0.64
    pygame.draw.rect(s, _md2,
                    (int(cx - r * _barrel_w), int(cy + _barrel_top * r),
                     int(r * _barrel_w * 2), int(r * (_barrel_bot - _barrel_top))))
    pygame.draw.rect(s, _dk2,
                    (int(cx - r * _barrel_w), int(cy + _barrel_top * r),
                     int(r * _barrel_w * 2), int(r * (_barrel_bot - _barrel_top))), 1)
    # Barrel muzzle flash ring
    _mz_y = int(cy + _barrel_top * r)
    pygame.draw.line(s, _PIRATE_ACCENT_HI,
                    (int(cx - r * 0.05), _mz_y),
                    (int(cx + r * 0.05), _mz_y), 2)

    # -- Inner body panel --
    _hull_layer(s, cx, cy, r,
                [(0, -0.52), (-0.08, -0.18), (-0.09, 0.08),
                 (-0.06, 0.28), (0.06, 0.28), (0.09, 0.08), (0.08, -0.18)],
                _md2, _dk2)

    # -- Spine + seams --
    _spine_line(s, cx, cy, r, -0.86, 0.36, _dk2)
    _panel_seams(s, cx, cy, r, [
        ((-0.14, -0.3), (0.14, -0.3)),
        ((-0.12, 0.0), (0.12, 0.0)),
        ((-0.1, 0.2), (0.1, 0.2)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, 0.08, -0.36, 0.04, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, -0.06, 0.08, 0.04, 0.03, _PIRATE_ACCENT, _dk)
    _detail_rect(s, cx, cy, r, 0.06, 0.08, 0.04, 0.03, _dk2, _dk)

    # -- Cockpit (forward, narrow slit) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.44, _hi, 0.04, 0.1)


def _draw_pirate_bomber(s, sz, base, tier):
    """Boom Betty — Bulky demolition ship with bomb bays.
    Bomb behavior. Armored. Massive blast radius."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.12)
    _dk2 = _shade(base, 0.25)
    _md = _shade(base, 0.42)
    _md2 = _shade(base, 0.58)
    _lt = _add(base, 10)
    _hi = _add(base, 35)

    # -- Twin heavy engines --
    for _ex in (-0.28, 0.28):
        _hull_layer(s, cx, cy, r,
                    [(_ex - 0.1, 0.34), (_ex + 0.1, 0.34),
                     (_ex + 0.11, 0.58), (_ex - 0.11, 0.58)],
                    _dk2, _dk)
    _engine_cluster(s, cx, cy, r, [(-0.28, 0.62), (0.28, 0.62)], radius_frac=0.08)

    # -- Heavy bomb bay wings (wide, thick, payload visible) --
    for _wx in (-1, 1):
        # Outer armor shell
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.22, -0.18), (_wx * 0.72, -0.06),
                     (_wx * 0.74, 0.28), (_wx * 0.62, 0.42),
                     (_wx * 0.24, 0.32)],
                    _dk2, _dk)
        # Inner wing plate
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.26, -0.1), (_wx * 0.58, -0.02),
                     (_wx * 0.56, 0.2), (_wx * 0.28, 0.22)],
                    _md, _dk2)
        # Bomb bay doors (warning-marked)
        _bay_cx = _wx * 0.46
        _detail_rect(s, cx, cy, r, _bay_cx, 0.06, 0.14, 0.16, _dk, _dk2)
        # Warning stripe across bay door
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + (_bay_cx - 0.06) * r), int(cy)),
                        (int(cx + (_bay_cx + 0.06) * r), int(cy + 0.12 * r)), 2)
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + (_bay_cx + 0.06) * r), int(cy)),
                        (int(cx + (_bay_cx - 0.06) * r), int(cy + 0.12 * r)), 2)

    # -- Main hull shadow (bulky, round-ish) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.68), (-0.32, -0.36), (-0.34, 0.0),
                 (-0.3, 0.28), (-0.22, 0.44), (0.22, 0.44),
                 (0.3, 0.28), (0.34, 0.0), (0.32, -0.36)],
                _dk, _dk)

    # -- Main hull body --
    _hull_layer(s, cx, cy, r,
                [(0, -0.62), (-0.28, -0.32), (-0.3, -0.02),
                 (-0.26, 0.24), (-0.18, 0.4), (0.18, 0.4),
                 (0.26, 0.24), (0.3, -0.02), (0.28, -0.32)],
                _md, _dk2)

    # -- Central payload housing (glowing core) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.28), (-0.14, -0.12), (-0.16, 0.08),
                 (-0.12, 0.22), (0.12, 0.22), (0.16, 0.08), (0.14, -0.12)],
                _md2, _dk2)
    # Glowing payload core (pulsing explosive)
    _core_x, _core_y = cx, int(cy + 0.02 * r)
    _core_r = max(3, int(r * 0.08))
    pygame.draw.circle(s, _PIRATE_ACCENT, (_core_x, _core_y), _core_r)
    pygame.draw.circle(s, _PIRATE_ACCENT_HI, (_core_x, _core_y), max(1, _core_r - 2))

    # -- Nose (blunt, armored) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.64), (-0.16, -0.44), (0.16, -0.44)],
                _lt, _dk2)

    # -- Crimson warning stripes (hull sides) --
    for _wx in (-1, 1):
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + _wx * 0.24 * r), int(cy - 0.28 * r)),
                        (int(cx + _wx * 0.24 * r), int(cy + 0.36 * r)), 1)

    # -- Panel seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.26, -0.18), (0.26, -0.18)),
        ((-0.24, 0.06), (0.24, 0.06)),
        ((-0.16, 0.28), (0.16, 0.28)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.08, -0.2, 0.04, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.08, -0.2, 0.04, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.32, 0.06, 0.04, _PIRATE_ACCENT, _dk)

    # -- Cockpit canopy (small, armored) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.36, _hi, 0.06, 0.08)


def _draw_pirate_ghost(s, sz, base, tier):
    """Shade Wrynn — Sleek stealth corvette with phase generators.
    Teleport behavior. Shielded. Appears, fires, vanishes."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.12)
    _dk2 = _shade(base, 0.25)
    _md = _shade(base, 0.42)
    _md2 = _shade(base, 0.58)
    _lt = _add(base, 10)
    _hi = _add(base, 35)

    # -- Phase generator fins (extend from sides, angular) --
    for _wx in (-1, 1):
        # Outer phase fin
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.28, -0.42), (_wx * 0.74, -0.2),
                     (_wx * 0.78, 0.08), (_wx * 0.64, 0.36),
                     (_wx * 0.3, 0.16)],
                    _dk2, _dk)
        # Inner fin plate
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.32, -0.3), (_wx * 0.58, -0.14),
                     (_wx * 0.56, 0.1), (_wx * 0.34, 0.06)],
                    _shade(base, 0.35), _dk2)
        # Phase glow slit (vertical)
        _slit_x = int(cx + _wx * 0.52 * r)
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (_slit_x, int(cy - 0.18 * r)),
                        (_slit_x, int(cy + 0.2 * r)), 2)
        pygame.draw.line(s, _PIRATE_ACCENT_HI,
                        (_slit_x, int(cy - 0.1 * r)),
                        (_slit_x, int(cy + 0.08 * r)), 1)
        # Fin tip detail
        _detail_rect(s, cx, cy, r, _wx * 0.66, 0.22, 0.06, 0.04, _md, _dk)

    # -- Engine (compact, hidden thrust) --
    _hull_layer(s, cx, cy, r,
                [(-0.12, 0.36), (0.12, 0.36),
                 (0.14, 0.52), (-0.14, 0.52)],
                _dk2, _dk)
    _engine_cluster(s, cx, cy, r, [(0, 0.56)], radius_frac=0.07)

    # -- Main hull shadow (angular, stealthy profile) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.88), (-0.26, -0.46), (-0.3, -0.1),
                 (-0.28, 0.18), (-0.2, 0.44), (0.2, 0.44),
                 (0.28, 0.18), (0.3, -0.1), (0.26, -0.46)],
                _dk, _dk)

    # -- Main hull body (faceted, angular stealth shape) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.84), (-0.22, -0.42), (-0.26, -0.08),
                 (-0.24, 0.16), (-0.16, 0.4), (0.16, 0.4),
                 (0.24, 0.16), (0.26, -0.08), (0.22, -0.42)],
                _md, _dk2)

    # -- Faceted inner panels (stealth geometry) --
    _hull_layer(s, cx, cy, r,
                [(-0.06, -0.56), (-0.18, -0.28), (-0.2, 0.0),
                 (-0.06, -0.04)],
                _md2, _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.06, -0.56), (0.18, -0.28), (0.2, 0.0),
                 (0.06, -0.04)],
                _md2, _dk2)

    # -- Central phase core --
    _hull_layer(s, cx, cy, r,
                [(0, -0.32), (-0.1, -0.08), (-0.1, 0.14),
                 (-0.06, 0.3), (0.06, 0.3), (0.1, 0.14), (0.1, -0.08)],
                _shade(base, 0.5), _dk2)
    # Phase core glow
    _pc_y = int(cy + 0.04 * r)
    _pc_r = max(2, int(r * 0.05))
    pygame.draw.circle(s, _PIRATE_ACCENT, (cx, _pc_y), _pc_r)
    pygame.draw.circle(s, (255, 180, 220), (cx, _pc_y), max(1, _pc_r - 1))

    # -- Nose cone (sharp, stealthy) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.86), (-0.08, -0.54), (0.08, -0.54)],
                _lt, _dk2)

    # -- Crimson accent lines (stealth markings) --
    pygame.draw.line(s, _PIRATE_ACCENT,
                    (int(cx - 0.18 * r), int(cy - 0.4 * r)),
                    (int(cx - 0.2 * r), int(cy - 0.08 * r)), 1)
    pygame.draw.line(s, _PIRATE_ACCENT,
                    (int(cx + 0.18 * r), int(cy - 0.4 * r)),
                    (int(cx + 0.2 * r), int(cy - 0.08 * r)), 1)

    # -- Spine + seams --
    _spine_line(s, cx, cy, r, -0.82, 0.38, _dk2)
    _panel_seams(s, cx, cy, r, [
        ((-0.2, -0.24), (0.2, -0.24)),
        ((-0.18, 0.08), (0.18, 0.08)),
    ], _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.06, -0.14, 0.04, 0.03, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.06, -0.14, 0.04, 0.03, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.22, 0.04, 0.04, _PIRATE_ACCENT, _dk)

    # -- Cockpit canopy (narrow, tinted) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.4, _hi, 0.05, 0.1)


def _draw_pirate_tank(s, sz, base, tier):
    """Big Hank — Massive armored dreadnought. Slow heavy. Spread-fire.
    Tank behavior. Armored. The toughest pirate."""
    cx = cy = sz // 2
    r = sz * 0.44
    _dk = _shade(base, 0.12)
    _dk2 = _shade(base, 0.25)
    _md = _shade(base, 0.42)
    _md2 = _shade(base, 0.58)
    _lt = _add(base, 10)
    _hi = _add(base, 35)

    # -- Triple heavy engine cluster --
    for _ex in (-0.32, 0, 0.32):
        _hull_layer(s, cx, cy, r,
                    [(_ex - 0.09, 0.38), (_ex + 0.09, 0.38),
                     (_ex + 0.1, 0.58), (_ex - 0.1, 0.58)],
                    _dk2, _dk)
        # Engine ring detail
        pygame.draw.line(s, _md,
                        (int(cx + (_ex - 0.07) * r), int(cy + 0.5 * r)),
                        (int(cx + (_ex + 0.07) * r), int(cy + 0.5 * r)), 1)
    _engine_cluster(s, cx, cy, r,
                    [(-0.32, 0.62), (0, 0.66), (0.32, 0.62)], radius_frac=0.09)

    # -- Heavy side armor blocks with turret mounts --
    for _wx in (-1, 1):
        # Outer armor plate
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.34, -0.26), (_wx * 0.72, -0.16),
                     (_wx * 0.74, 0.2), (_wx * 0.68, 0.38),
                     (_wx * 0.32, 0.36)],
                    _shade(base, 0.32), _dk)
        # Inner armor layer
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.38, -0.18), (_wx * 0.62, -0.1),
                     (_wx * 0.6, 0.14), (_wx * 0.4, 0.18)],
                    _md, _dk2)
        # Turret weapon mount
        _weapon_port_v(s, int(cx + _wx * 0.54 * r), int(cy - 0.12 * r),
                      _PIRATE_ACCENT_HI, max(6, int(r * 0.16)), 3)
        # Side armor seam lines
        pygame.draw.line(s, _dk2,
                        (int(cx + _wx * 0.5 * r), int(cy - 0.12 * r)),
                        (int(cx + _wx * 0.5 * r), int(cy + 0.2 * r)), 1)
        # Crimson accent stripe on armor
        pygame.draw.line(s, _PIRATE_ACCENT,
                        (int(cx + _wx * 0.36 * r), int(cy - 0.22 * r)),
                        (int(cx + _wx * 0.36 * r), int(cy + 0.32 * r)), 2)
        # Side detail plates
        _detail_rect(s, cx, cy, r, _wx * 0.54, 0.04, 0.08, 0.06, _md2, _dk)
        _detail_rect(s, cx, cy, r, _wx * 0.64, 0.26, 0.06, 0.05, _dk2, _dk)

    # -- Main hull shadow (massive, blocky) --
    _hull_layer(s, cx, cy, r,
                [(0, -0.64), (-0.38, -0.44), (-0.42, -0.06),
                 (-0.4, 0.22), (-0.28, 0.5), (0.28, 0.5),
                 (0.4, 0.22), (0.42, -0.06), (0.38, -0.44)],
                _dk, _dk)

    # -- Main hull body --
    _hull_layer(s, cx, cy, r,
                [(0, -0.58), (-0.34, -0.4), (-0.38, -0.04),
                 (-0.36, 0.18), (-0.24, 0.46), (0.24, 0.46),
                 (0.36, 0.18), (0.38, -0.04), (0.34, -0.4)],
                _md, _dk2)

    # -- Upper armor plates (left + right, layered) --
    _hull_layer(s, cx, cy, r,
                [(-0.1, -0.38), (-0.3, -0.28), (-0.32, -0.04), (-0.12, -0.08)],
                _md2, _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.1, -0.38), (0.3, -0.28), (0.32, -0.04), (0.12, -0.08)],
                _md2, _dk2)

    # -- Lower armor plates --
    _hull_layer(s, cx, cy, r,
                [(-0.1, 0.06), (-0.3, 0.12), (-0.28, 0.34), (-0.12, 0.36)],
                _shade(base, 0.5), _dk2)
    _hull_layer(s, cx, cy, r,
                [(0.1, 0.06), (0.3, 0.12), (0.28, 0.34), (0.12, 0.36)],
                _shade(base, 0.5), _dk2)

    # -- Center command core --
    _hull_layer(s, cx, cy, r,
                [(0, -0.22), (-0.14, -0.06), (-0.16, 0.14),
                 (-0.1, 0.3), (0.1, 0.3), (0.16, 0.14), (0.14, -0.06)],
                base, _dk2)

    # -- Ram plate / command bridge at nose --
    _hull_layer(s, cx, cy, r,
                [(0, -0.6), (-0.22, -0.42), (0.22, -0.42)],
                _shade(base, 0.65), _dk)
    # Forward gun port
    _weapon_port_v(s, cx, int(cy - r * 0.42), _hi, max(6, int(r * 0.2)), 3)

    # -- Crimson command stripe (wide, prominent) --
    pygame.draw.line(s, _PIRATE_ACCENT,
                    (int(cx), int(cy - 0.54 * r)),
                    (int(cx), int(cy + 0.42 * r)), 2)

    # -- Cross armor seams --
    _panel_seams(s, cx, cy, r, [
        ((-0.32, -0.02), (0.32, -0.02)),
        ((-0.28, -0.26), (0.28, -0.26)),
        ((-0.22, 0.2), (0.22, 0.2)),
        ((-0.16, 0.36), (0.16, 0.36)),
    ], _dk2)

    # -- Spine --
    _spine_line(s, cx, cy, r, -0.56, 0.44, _dk2)

    # -- Detail ports --
    _detail_rect(s, cx, cy, r, -0.12, 0.04, 0.05, 0.04, _PIRATE_ACCENT, _dk)
    _detail_rect(s, cx, cy, r, 0.12, 0.04, 0.05, 0.04, _PIRATE_ACCENT, _dk)
    _detail_rect(s, cx, cy, r, 0, 0.16, 0.06, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, -0.08, -0.16, 0.04, 0.04, _dk2, _dk)
    _detail_rect(s, cx, cy, r, 0.08, -0.16, 0.04, 0.04, _dk2, _dk)

    # -- Cockpit (small, recessed behind command bridge) --
    _cockpit_canopy(s, cx, cy, r, 0, -0.3, _hi, 0.07, 0.08)


# Dispatch table for pirate-specific ship drawing
_PIRATE_DRAW = {
    "pirate_cutlass": _draw_pirate_cutlass,
    "pirate_gunner": _draw_pirate_gunner,
    "pirate_sniper": _draw_pirate_sniper,
    "pirate_bomber": _draw_pirate_bomber,
    "pirate_ghost": _draw_pirate_ghost,
    "pirate_tank": _draw_pirate_tank,
}

# Dispatch table for behavior-based ship drawing
_BEHAVIOR_DRAW = {
    "rush": _draw_rush_ship,
    "strafe": _draw_strafe_ship,
    "snipe": _draw_snipe_ship,
    "orbit": _draw_orbit_ship,
    "teleport": _draw_teleport_ship,
    "swarm": _draw_swarm_ship,
    "bomb": _draw_bomb_ship,
    "tank": _draw_tank_ship,
}


# --- Shared pink-border sprite sheet loader ---

def _load_border_sheet(path, crop=False, padding=1):
    """Load a sprite sheet using pink border detection + green BG removal.

    Shared by all game sprite sheets (chassis, asteroids, etc.).
    Color values are configurable in settings.py (SPRITE_* constants).
    Returns list of (row, col, Surface) tuples, or empty list on failure.
    """
    return load_sprite_sheet(
        path,
        border_color=SPRITE_BORDER_COLOR, border_tolerance=SPRITE_BORDER_TOLERANCE,
        sprite_bg=SPRITE_BG_COLOR, bg_tolerance=SPRITE_BG_TOLERANCE,
        green_heuristic=SPRITE_GREEN_HEURISTIC,
        crop=crop, padding=padding
    )


def _load_blueprint_sheet(sz=64):
    """Load chassis sprites from blueprint sprite sheet, overriding procedural ones."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    sheet_path = os.path.join(base_dir, "images", "blueprints", "blueprints.png")
    _cells = _load_border_sheet(sheet_path, crop=False)
    if not _cells:
        return
    # All 17 chassis mapped to columns 0-16 (left to right)
    chassis_names = ["Standard", "Tank", "Ninja", "Vampire",
                     "Berserker", "Sentinel", "Wraith",
                     "Drone Commander", "Titan",
                     "Phantom", "Harbinger", "Corsair", "Valkyrie",
                     "Scorpion", "Colossus", "Specter", "Juggernaut"]
    _loaded = 0
    _hd_sz = 320  # High-res preview size for garage display
    for _row, _col, _cell in _cells:
        if _col >= len(chassis_names) or _row >= 6:
            continue
        _name = chassis_names[_col]
        _scaled = pygame.transform.smoothscale(_cell, (sz, sz))
        _level = _row
        if _level == 0:
            SPRITE_CACHE[("chassis", _name)] = _scaled
        SPRITE_CACHE[("chassis", _name, _level)] = _scaled
        # Store HD version for garage preview
        _hd = pygame.transform.smoothscale(_cell, (_hd_sz, _hd_sz))
        if _level == 0:
            SPRITE_CACHE[("chassis_hd", _name)] = _hd
        SPRITE_CACHE[("chassis_hd", _name, _level)] = _hd
        _loaded += 1
    print(f"[sprites] Loaded {_loaded} chassis from blueprint sheet (+HD previews)")


# --- Init ---

def init_sprites():
    """Generate all sprites after pygame.init()."""
    try:
        _gen_chassis_sprites()
        _gen_enemy_sprites()
        _gen_boss_sprites()
        _gen_copilot_sprites()
        _gen_pickup_sprites()
        _gen_object_sprites()
        _gen_celestial_sprites()
        _gen_bullet_sprites()
    except Exception as e:
        print(f"[sprites] Warning: sprite generation error: {e}")

def get_sprite(category, name, level=None):
    if level is not None:
        key = (category, name, level)
        if key in SPRITE_CACHE:
            return SPRITE_CACHE[key]
    return SPRITE_CACHE.get((category, name))


# ===================================================================
#  CHASSIS SPRITES (64x64, facing RIGHT = 0 degrees) - LARGER
# ===================================================================

def _gen_chassis_sprites():
    sz = 64

    # ============================================================
    # STANDARD - Colonial Fleet Fighter (Blue/Cyan)
    # Sleek pointed nose, swept wings, twin engines, balanced look
    # ============================================================
    s = _surf(sz, sz)
    base = (50, 110, 200); dark = _shade(base, 0.3); mid = _shade(base, 0.7)
    light = _add(base, 50); accent = (0, 220, 255); white = (220, 240, 255)
    # Wing undersides (darker layer behind wings)
    _body(s, [(12, 4), (24, 16), (30, 22), (16, 20)], dark, _shade(dark, 0.5))
    _body(s, [(12, 60), (24, 48), (30, 42), (16, 44)], dark, _shade(dark, 0.5))
    # Upper wing - multi-section
    _hull_panel(s, [(14, 6), (26, 16), (34, 22), (28, 20), (18, 14)], base, dark, light)
    _body(s, [(10, 4), (14, 6), (18, 14), (12, 12)], mid, dark)  # wing tip
    pygame.draw.rect(s, accent, (10, 3, 4, 3))  # wing-tip pod
    pygame.draw.rect(s, dark, (10, 3, 4, 3), 1)
    _px(s, 11, 3, (255, 80, 80))  # red running light
    # Lower wing - mirror
    _hull_panel(s, [(14, 58), (26, 48), (34, 42), (28, 44), (18, 50)], base, dark, light)
    _body(s, [(10, 60), (14, 58), (18, 50), (12, 52)], mid, dark)
    pygame.draw.rect(s, accent, (10, 58, 4, 3))
    pygame.draw.rect(s, dark, (10, 58, 4, 3), 1)
    _px(s, 11, 60, (80, 255, 80))  # green running light
    # Wing accent stripes
    _wing_stripe(s, (16, 8), (30, 20), accent, 1)
    _wing_stripe(s, (16, 56), (30, 44), accent, 1)
    # Main fuselage - 3 sections
    _body(s, [(58, 32), (50, 24), (36, 20), (20, 22), (12, 26), (8, 32),
              (12, 38), (20, 42), (36, 44), (50, 40)], base, dark)  # main hull
    _body(s, [(56, 32), (48, 26), (36, 22), (22, 24), (14, 28), (10, 32),
              (14, 36), (22, 40), (36, 42), (48, 38)], mid, dark)  # mid layer
    # Hull panel lines
    _wing_stripe(s, (48, 26), (22, 24), _shade(light, 0.8), 1)  # top panel line
    _wing_stripe(s, (36, 22), (36, 42), dark, 1)  # vertical strut
    _wing_stripe(s, (24, 24), (24, 40), dark, 1)  # rear strut
    # Nose cone
    _body(s, [(60, 32), (56, 28), (50, 26), (50, 38), (56, 36)], light, base)
    _px(s, 61, 32, white); _px(s, 62, 32, (255, 255, 255))  # nose tip glow
    # Cockpit - layered glass dome
    pygame.draw.ellipse(s, (40, 100, 180), (40, 28, 10, 8))  # cockpit shadow
    pygame.draw.ellipse(s, accent, (41, 29, 8, 6))  # glass outer
    pygame.draw.ellipse(s, _add(accent, 40), (42, 30, 6, 4))  # glass mid
    pygame.draw.ellipse(s, white, (43, 31, 3, 2))  # glass highlight
    # Weapon ports
    _weapon_port(s, 52, 26, accent, 5, 2)
    _weapon_port(s, 52, 38, accent, 5, 2)
    # Engines - twin with layered glow
    _big_engine(s, 8, 24, accent, 4)
    _big_engine(s, 8, 40, accent, 4)
    # Engine housing
    pygame.draw.rect(s, mid, (10, 22, 4, 5)); pygame.draw.rect(s, dark, (10, 22, 4, 5), 1)
    pygame.draw.rect(s, mid, (10, 37, 4, 5)); pygame.draw.rect(s, dark, (10, 37, 4, 5), 1)
    # Detail pixels - hull rivets and lights
    _detail_pixels(s, [(30, 26), (30, 38), (42, 25), (42, 39)], dark)
    _detail_pixels(s, [(14, 32), (16, 30), (16, 34)], accent)  # side vents
    SPRITE_CACHE[("chassis", "Standard")] = s

    # ============================================================
    # TANK - Heavy Gunship (Orange/Gold)
    # Wide armored body, stubby wings, triple engines, gun turret
    # ============================================================
    s = _surf(sz, sz)
    base = (200, 160, 50); dark = _shade(base, 0.25); mid = _shade(base, 0.6)
    light = _add(base, 40); accent = (255, 120, 40); hot = (255, 80, 30)
    # Armor plates on wings
    _hull_panel(s, [(16, 6), (26, 14), (30, 22), (20, 20), (12, 12)], base, dark, light)
    _hull_panel(s, [(16, 58), (26, 50), (30, 42), (20, 44), (12, 52)], base, dark, light)
    # Turret mounts on wing tips
    pygame.draw.rect(s, hot, (12, 4, 8, 6)); pygame.draw.rect(s, dark, (12, 4, 8, 6), 1)
    pygame.draw.rect(s, (255, 200, 100), (14, 5, 4, 4))  # turret inner
    pygame.draw.rect(s, hot, (12, 54, 8, 6)); pygame.draw.rect(s, dark, (12, 54, 8, 6), 1)
    pygame.draw.rect(s, (255, 200, 100), (14, 55, 4, 4))
    # Warning stripes on wings
    for i in range(3):
        _px(s, 18 + i*3, 10, (40, 40, 40))
        _px(s, 18 + i*3, 54, (40, 40, 40))
    # Wing panel stripes
    _wing_stripe(s, (18, 8), (28, 18), accent, 2)
    _wing_stripe(s, (18, 56), (28, 46), accent, 2)
    # Main hull - very wide and thick
    _body(s, [(52, 32), (48, 20), (36, 16), (18, 18), (8, 24), (4, 32),
              (8, 40), (18, 46), (36, 48), (48, 44)], base, dark)
    # Hull inner layer
    _body(s, [(50, 32), (46, 22), (34, 18), (20, 20), (10, 26), (6, 32),
              (10, 38), (20, 44), (34, 46), (46, 42)], mid, dark)
    # Armor plate lines
    _wing_stripe(s, (36, 17), (36, 47), accent, 2)  # main armor seam
    _wing_stripe(s, (24, 19), (24, 45), dark, 1)  # secondary seam
    _wing_stripe(s, (12, 26), (12, 38), dark, 1)  # rear seam
    # Rivets along armor
    _detail_pixels(s, [(36, 20), (36, 44), (36, 28), (36, 36),
                       (24, 22), (24, 42), (12, 28), (12, 36)], accent)
    # Blunt reinforced nose
    _body(s, [(54, 32), (52, 24), (46, 20), (46, 44), (52, 40)], light, base)
    pygame.draw.rect(s, accent, (48, 28, 6, 8))  # nose armor plate
    pygame.draw.rect(s, dark, (48, 28, 6, 8), 1)
    # Forward gun barrels
    _weapon_port(s, 54, 28, hot, 7, 2)
    _weapon_port(s, 54, 36, hot, 7, 2)
    _px(s, 61, 28, (255, 255, 200)); _px(s, 61, 36, (255, 255, 200))  # muzzle flash points
    # Cockpit - armored canopy
    pygame.draw.rect(s, _shade(accent, 0.7), (40, 28, 6, 8))
    pygame.draw.rect(s, dark, (40, 28, 6, 8), 1)
    pygame.draw.rect(s, (255, 220, 120), (41, 29, 4, 6))
    pygame.draw.rect(s, (255, 250, 180), (42, 30, 2, 4))
    # Triple engines
    _big_engine(s, 4, 22, (255, 150, 30), 4)
    _big_engine(s, 4, 32, (255, 180, 50), 3)
    _big_engine(s, 4, 42, (255, 150, 30), 4)
    # Engine housings
    for ey in [20, 30, 40]:
        pygame.draw.rect(s, mid, (6, ey, 5, 4)); pygame.draw.rect(s, dark, (6, ey, 5, 4), 1)
    SPRITE_CACHE[("chassis", "Tank")] = s

    # ============================================================
    # NINJA - Stealth Interceptor (Green/Dark)
    # Sharp angular shape, blended wing-body, minimal profile
    # ============================================================
    s = _surf(sz, sz)
    base = (25, 90, 55); dark = _shade(base, 0.25); mid = _shade(base, 0.6)
    accent = (60, 255, 140); dim = _shade(accent, 0.4)
    # Delta wing upper - angular stealth facets
    _hull_panel(s, [(8, 2), (20, 10), (36, 22), (30, 24), (14, 16)], base, dark, mid)
    _body(s, [(4, 2), (8, 2), (14, 16), (8, 14)], dark, _shade(dark, 0.5))  # wing tip
    # Delta wing lower
    _hull_panel(s, [(8, 62), (20, 54), (36, 42), (30, 40), (14, 48)], base, dark, mid)
    _body(s, [(4, 62), (8, 62), (14, 48), (8, 50)], dark, _shade(dark, 0.5))
    # Edge lighting - green accent along leading edges
    _wing_stripe(s, (4, 2), (36, 22), accent, 1)
    _wing_stripe(s, (4, 62), (36, 42), accent, 1)
    # Stealth panel lines (angular facets)
    _wing_stripe(s, (12, 6), (28, 20), dim, 1)
    _wing_stripe(s, (12, 58), (28, 44), dim, 1)
    _wing_stripe(s, (20, 12), (34, 26), dim, 1)
    _wing_stripe(s, (20, 52), (34, 38), dim, 1)
    # Main fuselage - thin, angular
    _body(s, [(60, 32), (52, 24), (38, 20), (22, 22), (14, 26), (10, 32),
              (14, 38), (22, 42), (38, 44), (52, 40)], base, dark)
    _body(s, [(58, 32), (50, 26), (38, 22), (24, 24), (16, 28), (12, 32),
              (16, 36), (24, 40), (38, 42), (50, 38)], mid, dark)
    # Angular nose cone
    _body(s, [(62, 32), (58, 28), (52, 26), (52, 38), (58, 36)], mid, dark)
    _px(s, 62, 32, accent); _px(s, 63, 32, (255, 255, 255))
    # Stealth cockpit slit
    pygame.draw.line(s, accent, (46, 30), (46, 34), 2)
    pygame.draw.line(s, _add(accent, 60), (47, 31), (47, 33), 1)
    # Internal weapon bays (subtle lines)
    _wing_stripe(s, (40, 28), (32, 28), dim, 1)
    _wing_stripe(s, (40, 36), (32, 36), dim, 1)
    # Single recessed engine - dim
    _engine_glow(s, 10, 32, (40, 180, 100), 3)
    _px(s, 8, 32, accent)
    # Exhaust vanes
    _wing_stripe(s, (8, 28), (6, 26), dim, 1)
    _wing_stripe(s, (8, 36), (6, 38), dim, 1)
    # Detail pixels - minimal, clean stealth look
    _detail_pixels(s, [(36, 26), (36, 38)], accent)  # side sensors
    _px(s, 4, 2, (255, 80, 80))  # wing-tip light (dim red)
    _px(s, 4, 62, (80, 255, 80))  # wing-tip light (dim green)
    SPRITE_CACHE[("chassis", "Ninja")] = s

    # ============================================================
    # VAMPIRE - Predator (Crimson/Purple)
    # Bat-wing shape, forward prongs, organic feel
    # ============================================================
    s = _surf(sz, sz)
    base = (150, 25, 45); dark = _shade(base, 0.25); mid = _shade(base, 0.6)
    light = _add(base, 40); accent = (200, 60, 200); blood = (255, 30, 60)
    # Bat-wing upper - curved leading edge
    _hull_panel(s, [(10, 2), (18, 8), (28, 16), (36, 22), (30, 24), (20, 18), (12, 10)], base, dark, mid)
    _body(s, [(6, 4), (10, 2), (12, 10), (8, 12)], dark, _shade(dark, 0.5))  # hooked tip
    _px(s, 5, 4, accent)  # wing tip glow
    # Bat-wing lower
    _hull_panel(s, [(10, 62), (18, 56), (28, 48), (36, 42), (30, 40), (20, 46), (12, 54)], base, dark, mid)
    _body(s, [(6, 60), (10, 62), (12, 54), (8, 52)], dark, _shade(dark, 0.5))
    _px(s, 5, 60, accent)
    # Wing veins (organic look)
    _wing_stripe(s, (12, 6), (32, 20), accent, 1)
    _wing_stripe(s, (12, 58), (32, 44), accent, 1)
    _wing_stripe(s, (16, 10), (24, 18), _shade(accent, 0.5), 1)
    _wing_stripe(s, (16, 54), (24, 46), _shade(accent, 0.5), 1)
    # Main body - tapered with spine
    _body(s, [(52, 32), (46, 22), (34, 18), (20, 20), (12, 26), (8, 32),
              (12, 38), (20, 44), (34, 46), (46, 42)], base, dark)
    _body(s, [(50, 32), (44, 24), (34, 20), (22, 22), (14, 28), (10, 32),
              (14, 36), (22, 42), (34, 44), (44, 40)], mid, dark)
    # Central spine ridge
    _wing_stripe(s, (50, 32), (12, 32), light, 1)
    # Forward prongs / fangs
    _body(s, [(58, 28), (54, 26), (50, 28), (52, 30)], light, dark)
    _body(s, [(58, 36), (54, 38), (50, 36), (52, 34)], light, dark)
    _px(s, 59, 28, blood); _px(s, 60, 28, (255, 100, 100))  # fang tips
    _px(s, 59, 36, blood); _px(s, 60, 36, (255, 100, 100))
    # Cockpit - crimson glow
    pygame.draw.ellipse(s, _shade(blood, 0.5), (38, 28, 10, 8))
    pygame.draw.ellipse(s, blood, (39, 29, 8, 6))
    pygame.draw.ellipse(s, (255, 100, 120), (40, 30, 6, 4))
    pygame.draw.ellipse(s, (255, 180, 180), (42, 31, 2, 2))
    # Twin engines - purple exhaust
    _big_engine(s, 8, 26, (180, 40, 200), 3)
    _big_engine(s, 8, 38, (180, 40, 200), 3)
    # Dark energy vents
    _detail_pixels(s, [(14, 28), (14, 36), (18, 26), (18, 38)], accent)
    # Blood drops effect (scattered red pixels)
    _detail_pixels(s, [(28, 24), (32, 40), (24, 36)], blood)
    SPRITE_CACHE[("chassis", "Vampire")] = s

    # ============================================================
    # BERSERKER - Assault Brawler (Red/Orange)
    # Forward-swept wings, weapon barrels, aggressive stance
    # ============================================================
    s = _surf(sz, sz)
    base = (190, 55, 35); dark = _shade(base, 0.25); mid = _shade(base, 0.6)
    light = _add(base, 40); accent = (255, 160, 30); hot = (255, 220, 60)
    # Forward-swept wings (aggressive, pointing forward)
    _hull_panel(s, [(38, 4), (32, 8), (22, 16), (16, 22), (22, 22), (34, 14)], base, dark, light)
    _hull_panel(s, [(38, 60), (32, 56), (22, 48), (16, 42), (22, 42), (34, 50)], base, dark, light)
    # Wing-tip blades
    _body(s, [(40, 2), (38, 4), (34, 8), (38, 6)], accent, dark)
    _body(s, [(40, 62), (38, 60), (34, 56), (38, 58)], accent, dark)
    _px(s, 41, 2, hot); _px(s, 41, 62, hot)  # blade tips
    # Wing weapon hardpoints
    pygame.draw.rect(s, accent, (28, 6, 6, 4)); pygame.draw.rect(s, dark, (28, 6, 6, 4), 1)
    pygame.draw.rect(s, accent, (28, 54, 6, 4)); pygame.draw.rect(s, dark, (28, 54, 6, 4), 1)
    # Orange accent stripes
    _wing_stripe(s, (36, 6), (20, 18), accent, 2)
    _wing_stripe(s, (36, 58), (20, 46), accent, 2)
    # Main hull - angular, aggressive
    _body(s, [(56, 32), (50, 22), (38, 18), (20, 20), (10, 26), (6, 32),
              (10, 38), (20, 44), (38, 46), (50, 42)], base, dark)
    _body(s, [(54, 32), (48, 24), (36, 20), (22, 22), (12, 28), (8, 32),
              (12, 36), (22, 42), (36, 44), (48, 40)], mid, dark)
    # Ram-reinforced nose
    _body(s, [(58, 32), (56, 26), (50, 24), (50, 40), (56, 38)], light, base)
    _body(s, [(60, 32), (58, 28), (56, 26), (56, 38), (58, 36)], accent, dark)
    _px(s, 61, 32, hot); _px(s, 62, 32, (255, 255, 200))
    # Multiple weapon barrels
    _weapon_port(s, 54, 26, accent, 6, 2)
    _weapon_port(s, 54, 30, hot, 4, 1)
    _weapon_port(s, 54, 34, hot, 4, 1)
    _weapon_port(s, 54, 38, accent, 6, 2)
    # Cockpit - battle-worn
    pygame.draw.rect(s, _shade(accent, 0.7), (42, 28, 6, 8))
    pygame.draw.rect(s, dark, (42, 28, 6, 8), 1)
    pygame.draw.rect(s, hot, (43, 29, 4, 6))
    pygame.draw.rect(s, (255, 255, 180), (44, 30, 2, 4))
    # Hull panel lines
    _wing_stripe(s, (38, 20), (38, 44), dark, 1)
    _wing_stripe(s, (26, 22), (26, 42), dark, 1)
    # Large dual engines
    _big_engine(s, 6, 24, (255, 120, 20), 5)
    _big_engine(s, 6, 40, (255, 120, 20), 5)
    # Engine housing
    pygame.draw.rect(s, mid, (8, 22, 5, 5)); pygame.draw.rect(s, dark, (8, 22, 5, 5), 1)
    pygame.draw.rect(s, mid, (8, 37, 5, 5)); pygame.draw.rect(s, dark, (8, 37, 5, 5), 1)
    # Battle scars (dark scratch pixels)
    _detail_pixels(s, [(30, 28), (34, 36), (40, 24)], _shade(dark, 0.6))
    SPRITE_CACHE[("chassis", "Berserker")] = s

    # ============================================================
    # SENTINEL - Shield Platform (Silver/Blue)
    # Rounded bulky hull, shield emitters, quad engines
    # ============================================================
    s = _surf(sz, sz)
    base = (150, 165, 190); dark = _shade(base, 0.3); mid = _shade(base, 0.65)
    light = _add(base, 40); accent = (70, 150, 255); bright = (150, 210, 255)
    # Shield emitter rings (drawn first, behind hull)
    pygame.draw.circle(s, _shade(accent, 0.3), (32, 32), 30, 2)
    pygame.draw.circle(s, _shade(accent, 0.2), (32, 32), 28, 1)
    # Wing panels - bulky, armored
    _hull_panel(s, [(14, 6), (22, 12), (28, 20), (24, 22), (14, 16)], base, dark, light)
    _hull_panel(s, [(14, 58), (22, 52), (28, 44), (24, 42), (14, 48)], base, dark, light)
    # Shield generator pods at wing tips
    pygame.draw.circle(s, accent, (14, 6), 4)
    pygame.draw.circle(s, bright, (14, 6), 2)
    pygame.draw.circle(s, accent, (14, 58), 4)
    pygame.draw.circle(s, bright, (14, 58), 2)
    # Main hull - wide, rounded
    _body(s, [(50, 32), (48, 20), (38, 14), (22, 14), (12, 20), (6, 28), (4, 32),
              (6, 36), (12, 44), (22, 50), (38, 50), (48, 44)], base, dark)
    _body(s, [(48, 32), (46, 22), (36, 16), (24, 16), (14, 22), (8, 30), (6, 32),
              (8, 34), (14, 42), (24, 48), (36, 48), (46, 42)], mid, dark)
    # Armor plate lines
    _wing_stripe(s, (38, 15), (38, 49), accent, 1)
    _wing_stripe(s, (26, 15), (26, 49), dark, 1)
    _wing_stripe(s, (14, 22), (14, 42), dark, 1)
    # Cross reinforcement
    _wing_stripe(s, (8, 32), (48, 32), dark, 1)
    # Nose - blunt, sensor array
    _body(s, [(52, 32), (50, 24), (46, 20), (46, 44), (50, 40)], light, base)
    pygame.draw.circle(s, accent, (50, 32), 3)
    pygame.draw.circle(s, bright, (50, 32), 1)
    # Large sensor dome cockpit
    pygame.draw.circle(s, _shade(accent, 0.5), (40, 32), 7)
    pygame.draw.circle(s, accent, (40, 32), 5)
    pygame.draw.circle(s, bright, (40, 32), 3)
    pygame.draw.circle(s, (255, 255, 255), (40, 32), 1)
    # Shield generator accents on hull
    _detail_pixels(s, [(32, 18), (32, 46), (20, 24), (20, 40)], accent)
    # Quad engines
    _big_engine(s, 4, 22, accent, 3)
    _big_engine(s, 4, 28, accent, 2)
    _big_engine(s, 4, 36, accent, 2)
    _big_engine(s, 4, 42, accent, 3)
    SPRITE_CACHE[("chassis", "Sentinel")] = s

    # ============================================================
    # WRAITH - Phase-Shift Fighter (Purple/Ethereal)
    # Thin, elongated, wispy edges, ghostly
    # ============================================================
    s = _surf(sz, sz)
    base = (90, 40, 150); dark = _shade(base, 0.25); mid = _shade(base, 0.6)
    accent = (170, 120, 255); ghost = (200, 170, 255); phase = (*accent[:3], 120)
    # Ethereal wing wisps - upper
    _body(s, [(14, 6), (22, 16), (30, 24), (24, 24), (12, 14)], base, dark)
    _wing_stripe(s, (14, 6), (30, 24), accent, 1)
    # Wispy trailing edges (scattered semi-transparent pixels)
    for i in range(5):
        _px(s, 6 + i*2, 4 + i, _shade(accent, 0.3 + i*0.1))
        _px(s, 4 + i*2, 6 + i, _shade(accent, 0.2 + i*0.1))
    # Ethereal wing wisps - lower
    _body(s, [(14, 58), (22, 48), (30, 40), (24, 40), (12, 50)], base, dark)
    _wing_stripe(s, (14, 58), (30, 40), accent, 1)
    for i in range(5):
        _px(s, 6 + i*2, 60 - i, _shade(accent, 0.3 + i*0.1))
        _px(s, 4 + i*2, 58 - i, _shade(accent, 0.2 + i*0.1))
    # Trailing wisp particles (phase shift effect)
    for x, y in [(4, 10), (2, 18), (6, 46), (4, 54), (8, 8), (8, 56)]:
        _px(s, x, y, _shade(ghost, 0.4))
    # Main body - elongated, thin
    _body(s, [(56, 32), (48, 24), (36, 20), (22, 22), (12, 26), (6, 32),
              (12, 38), (22, 42), (36, 44), (48, 40)], base, dark)
    _body(s, [(54, 32), (46, 26), (34, 22), (24, 24), (14, 28), (8, 32),
              (14, 36), (24, 40), (34, 42), (46, 38)], mid, dark)
    # Phase lines along body (dimensional effect)
    _wing_stripe(s, (54, 32), (46, 26), accent, 1)
    _wing_stripe(s, (54, 32), (46, 38), accent, 1)
    for i in range(4):
        lx = 18 + i * 8
        _wing_stripe(s, (lx, 26 + i), (lx, 38 - i), _shade(accent, 0.4 + i*0.15), 1)
    # Needle nose
    _body(s, [(58, 32), (56, 28), (52, 26), (52, 38), (56, 36)], mid, dark)
    _px(s, 59, 32, ghost); _px(s, 60, 32, (255, 255, 255))
    # Ghostly cockpit
    pygame.draw.circle(s, _shade(accent, 0.5), (42, 32), 5)
    pygame.draw.circle(s, accent, (42, 32), 3)
    pygame.draw.circle(s, ghost, (42, 32), 2)
    _px(s, 42, 32, (255, 255, 255))
    # Single dim engine with phase trail
    _engine_glow(s, 6, 32, (140, 80, 220), 3)
    _px(s, 4, 32, ghost)
    _px(s, 2, 32, _shade(ghost, 0.4))
    # Dim exhaust wisps
    _wing_stripe(s, (4, 28), (2, 24), _shade(accent, 0.3), 1)
    _wing_stripe(s, (4, 36), (2, 40), _shade(accent, 0.3), 1)
    SPRITE_CACHE[("chassis", "Wraith")] = s

    # ============================================================
    # DRONE COMMANDER - Command Nexus (Gray/Green)
    # Central command pod, antenna arrays, drone bays
    # ============================================================
    s = _surf(sz, sz)
    base = (90, 100, 110); dark = _shade(base, 0.25); mid = _shade(base, 0.6)
    light = _add(base, 40); accent = (60, 220, 100); bright = (140, 255, 180)
    # Wing panels with drone bay doors
    _hull_panel(s, [(16, 6), (24, 14), (30, 22), (26, 22), (14, 12)], base, dark, light)
    _hull_panel(s, [(16, 58), (24, 50), (30, 42), (26, 42), (14, 52)], base, dark, light)
    # Drone bay hatches (rectangles on wings)
    pygame.draw.rect(s, _shade(accent, 0.5), (18, 8, 6, 4))
    pygame.draw.rect(s, accent, (18, 8, 6, 4), 1)
    pygame.draw.rect(s, _shade(accent, 0.5), (18, 52, 6, 4))
    pygame.draw.rect(s, accent, (18, 52, 6, 4), 1)
    # Antenna arrays extending from wing tips
    pygame.draw.line(s, accent, (14, 6), (10, 2), 1)
    pygame.draw.line(s, accent, (14, 6), (16, 2), 1)
    pygame.draw.line(s, accent, (14, 58), (10, 62), 1)
    pygame.draw.line(s, accent, (14, 58), (16, 62), 1)
    _px(s, 10, 2, bright); _px(s, 16, 2, bright)  # antenna tips
    _px(s, 10, 62, bright); _px(s, 16, 62, bright)
    # Main hull - wider command pod
    _body(s, [(50, 32), (46, 20), (36, 16), (20, 18), (10, 24), (6, 32),
              (10, 40), (20, 46), (36, 48), (46, 44)], base, dark)
    _body(s, [(48, 32), (44, 22), (34, 18), (22, 20), (12, 26), (8, 32),
              (12, 38), (22, 44), (34, 46), (44, 42)], mid, dark)
    # Tech panel lines
    _wing_stripe(s, (36, 17), (36, 47), dark, 1)
    _wing_stripe(s, (24, 19), (24, 45), dark, 1)
    _wing_stripe(s, (12, 26), (12, 38), dark, 1)
    # Communication dish on top
    pygame.draw.arc(s, accent, (42, 20, 12, 8), 0.3, 2.8, 2)
    _px(s, 48, 22, bright)
    # Nose with sensor array
    _body(s, [(52, 32), (50, 26), (46, 22), (46, 42), (50, 38)], light, base)
    # Forward antenna/sensor
    pygame.draw.line(s, accent, (52, 32), (58, 28), 1)
    pygame.draw.line(s, accent, (58, 28), (60, 26), 1)
    _px(s, 60, 26, bright)
    pygame.draw.line(s, accent, (52, 32), (58, 36), 1)
    _px(s, 58, 36, bright)
    # Cockpit - command center dome
    pygame.draw.circle(s, _shade(accent, 0.5), (38, 32), 6)
    pygame.draw.circle(s, accent, (38, 32), 4)
    pygame.draw.circle(s, bright, (38, 32), 2)
    _px(s, 38, 32, (255, 255, 255))
    # Tech detail pixels on hull
    _detail_pixels(s, [(30, 22), (30, 42), (18, 28), (18, 36)], accent)
    _detail_pixels(s, [(42, 28), (42, 36)], bright)  # status lights
    # Dual engines
    _big_engine(s, 6, 26, accent, 3)
    _big_engine(s, 6, 38, accent, 3)
    # Engine housings
    pygame.draw.rect(s, mid, (8, 24, 4, 4)); pygame.draw.rect(s, dark, (8, 24, 4, 4), 1)
    pygame.draw.rect(s, mid, (8, 36, 4, 4)); pygame.draw.rect(s, dark, (8, 36, 4, 4), 1)
    SPRITE_CACHE[("chassis", "Drone Commander")] = s

    # ============================================================
    # TITAN - Capital Warship (Navy/Gold)
    # Massive hull, multiple turrets, triple heavy engines
    # ============================================================
    s = _surf(sz, sz)
    base = (35, 50, 120); dark = _shade(base, 0.25); mid = _shade(base, 0.55)
    light = _add(base, 40); accent = (220, 185, 60); gold = (255, 220, 100)
    # Massive wings
    _hull_panel(s, [(12, 2), (22, 10), (32, 20), (28, 22), (16, 14), (8, 8)], base, dark, mid)
    _hull_panel(s, [(12, 62), (22, 54), (32, 44), (28, 42), (16, 50), (8, 56)], base, dark, mid)
    # Gold trim on wing edges
    _wing_stripe(s, (12, 2), (32, 20), accent, 2)
    _wing_stripe(s, (12, 62), (32, 44), accent, 2)
    # Wing turret mounts
    pygame.draw.rect(s, accent, (16, 4, 6, 6)); pygame.draw.rect(s, dark, (16, 4, 6, 6), 1)
    pygame.draw.rect(s, gold, (17, 5, 4, 4))
    _weapon_port(s, 22, 7, accent, 4, 1)  # turret barrel
    pygame.draw.rect(s, accent, (16, 54, 6, 6)); pygame.draw.rect(s, dark, (16, 54, 6, 6), 1)
    pygame.draw.rect(s, gold, (17, 55, 4, 4))
    _weapon_port(s, 22, 57, accent, 4, 1)
    # Wing panel stripes
    _wing_stripe(s, (14, 6), (28, 18), dark, 1)
    _wing_stripe(s, (14, 58), (28, 46), dark, 1)
    # Main hull - MASSIVE, fills canvas
    _body(s, [(52, 32), (50, 16), (40, 10), (22, 10), (10, 16), (4, 26), (2, 32),
              (4, 38), (10, 48), (22, 54), (40, 54), (50, 48)], base, dark)
    _body(s, [(50, 32), (48, 18), (38, 12), (24, 12), (12, 18), (6, 28), (4, 32),
              (6, 36), (12, 46), (24, 52), (38, 52), (48, 46)], mid, dark)
    # Multiple armor sections with gold seams
    _wing_stripe(s, (40, 11), (40, 53), accent, 2)  # main gold seam
    _wing_stripe(s, (28, 11), (28, 53), accent, 1)  # secondary seam
    _wing_stripe(s, (16, 18), (16, 46), accent, 1)  # rear seam
    _wing_stripe(s, (6, 32), (50, 32), dark, 1)  # horizontal centerline
    # Armor rivets
    _detail_pixels(s, [(40, 16), (40, 48), (40, 24), (40, 40),
                       (28, 16), (28, 48), (16, 24), (16, 40)], gold)
    # Reinforced nose with battle array
    _body(s, [(54, 32), (52, 22), (48, 18), (48, 46), (52, 42)], light, base)
    _body(s, [(56, 32), (54, 26), (50, 22), (50, 42), (54, 38)], accent, dark)
    # Forward weapon array
    _weapon_port(s, 54, 24, gold, 6, 2)
    _weapon_port(s, 54, 32, gold, 8, 2)
    _weapon_port(s, 54, 40, gold, 6, 2)
    _px(s, 62, 32, (255, 255, 200))  # main cannon tip
    # Bridge cockpit
    pygame.draw.rect(s, _shade(accent, 0.6), (42, 26, 6, 12))
    pygame.draw.rect(s, dark, (42, 26, 6, 12), 1)
    pygame.draw.rect(s, gold, (43, 27, 4, 10))
    pygame.draw.rect(s, (255, 255, 200), (44, 28, 2, 8))
    # Triple heavy engines with intense glow
    _big_engine(s, 2, 22, (100, 130, 255), 5)
    _big_engine(s, 2, 32, (120, 150, 255), 4)
    _big_engine(s, 2, 42, (100, 130, 255), 5)
    # Engine housings
    for ey in [20, 30, 40]:
        pygame.draw.rect(s, mid, (4, ey, 6, 4)); pygame.draw.rect(s, dark, (4, ey, 6, 4), 1)
    SPRITE_CACHE[("chassis", "Titan")] = s

    # Rotate all chassis sprites 90 degrees CCW so they face UP (game is top-down)
    for key in list(SPRITE_CACHE.keys()):
        if key[0] == "chassis":
            SPRITE_CACHE[key] = pygame.transform.rotate(SPRITE_CACHE[key], 90)

    # Load blueprint sprite sheet (overrides procedural sprites for mapped chassis)
    _load_blueprint_sheet(sz)

    # Load custom image sprites from images/chasis/ (overrides generated, supports levels)
    # File naming: {chassis_name}-l{level}.png/jpg  e.g. ninja-l1.jpg, tank-l2.png
    base_dir = os.path.dirname(os.path.abspath(__file__))
    img_dir = os.path.join(base_dir, "images", "chasis")
    img_exts = (".png", ".jpg", ".jpeg", ".bmp")
    if os.path.isdir(img_dir):
        try:
            files = os.listdir(img_dir)
        except OSError:
            files = []
        loaded = 0
        for key in list(SPRITE_CACHE.keys()):
            if key[0] == "chassis":
                name_clean = key[1].lower().replace(" ", "")
                for lvl in range(1, 6):
                    target = f"{name_clean}l{lvl}"
                    for fname in files:
                        fn_lower = fname.lower()
                        if not fn_lower.endswith(img_exts):
                            continue
                        fn_clean = fn_lower.replace(" ", "").replace("_", "").replace("-", "")
                        # Strip extension for matching
                        fn_base = fn_clean[:fn_clean.rfind(".")]
                        if fn_base == target or fn_clean.startswith(target):
                            path = os.path.join(img_dir, fname)
                            try:
                                img = pygame.image.load(path).convert_alpha()
                                # HD version for garage preview (320px)
                                hd_img = pygame.transform.smoothscale(img, (320, 320))
                                SPRITE_CACHE[("chassis_hd", key[1], lvl)] = hd_img
                                if lvl == 1:
                                    SPRITE_CACHE[("chassis_hd", key[1])] = hd_img
                                # Standard game sprite
                                img = pygame.transform.scale(img, (sz, sz))
                                SPRITE_CACHE[("chassis", key[1], lvl)] = img
                                loaded += 1
                            except Exception as e:
                                print(f"[sprites] Failed to load {fname}: {e}")
                            break
        if loaded > 0:
            print(f"[sprites] Loaded {loaded} custom chassis sprite(s) from {img_dir}")


# ===================================================================
#  ENEMY SPRITES - Config-driven from sprite_assignments.json
# ===================================================================

def _auto_load_enemy_sheet():
    """Load enemy sprites from master sheet defined in sprite_assignments.json.

    Reads grid config + per-enemy (row, col) mappings from the JSON config.
    Detects stale cached PNGs via sheet file hash — re-extracts when the
    sheet file changes. Saves individual PNGs for fast subsequent loads.

    Returns dict: {enemy_key: pygame.Surface} for all successfully loaded cells.
    """
    _cfg = _load_config()
    _ms = _cfg.get("master_sheet", {})
    _assignments = _cfg.get("assignments", {})
    if not _ms or not _assignments:
        return {}

    _sheet_rel = _ms.get("path", "")
    _sheet_path = os.path.join(_BASE_DIR, _sheet_rel)
    if not os.path.isfile(_sheet_path):
        return {}

    _out_dir = os.path.join(_BASE_DIR, "images", "sprites", "enemies")
    _current_hash = _sheet_file_hash(_sheet_path)
    _stored_hash = _ms.get("sheet_hash", "")
    _is_stale = (_current_hash != _stored_hash) or not _stored_hash

    # --- Fast path: load cached PNGs if hash matches ---
    if not _is_stale:
        _result = {}
        for _etype in _assignments:
            _png_path = os.path.join(_out_dir, f"{_etype}.png")
            if not os.path.isfile(_png_path):
                _is_stale = True
                break
            try:
                _surf = pygame.image.load(_png_path).convert_alpha()
                if _surf.get_width() >= 4 and _surf.get_height() >= 4:
                    _result[_etype] = _surf
            except Exception:
                _is_stale = True
                break
        if not _is_stale and _result:
            print(f"[sprites] Loaded {len(_result)} cached enemy sprites (hash OK)")
            return _result

    # --- Extract from sprite sheet (stale or missing PNGs) ---
    _cols = _ms.get("cols", 6)
    _rows = _ms.get("rows", 7)
    _bg = tuple(_ms.get("sprite_bg", [0, 255, 0]))
    _bg_tol = _ms.get("bg_tolerance", 45)
    _gh = _ms.get("green_heuristic", 80)
    _bc = tuple(_ms.get("border_color", [139, 60, 25]))
    _bt = _ms.get("border_tolerance", 45)

    print(f"[sprites] Extracting from {os.path.basename(_sheet_rel)} "
          f"({_cols}x{_rows}, bg={_bg}, border={_bc})...")

    # Try divider-detection mode first (border lines define the grid)
    _cells = load_sprite_sheet(
        _sheet_path,
        border_color=_bc, border_tolerance=_bt,
        sprite_bg=_bg, bg_tolerance=_bg_tol,
        green_heuristic=_gh,
        crop=True, padding=1,
    )
    if not _cells:
        # Fallback: explicit uniform grid
        _cells = load_sprite_sheet(
            _sheet_path,
            cols=_cols, rows=_rows,
            sprite_bg=_bg, bg_tolerance=_bg_tol + 10,
            green_heuristic=_gh,
            border_color=_bc, border_tolerance=_bt + 10,
            crop=True, padding=1,
        )
    if not _cells:
        return {}

    # Build (row, col) -> surface lookup
    _cell_map = {}
    for _ri, _ci, _surf in _cells:
        _cell_map[(_ri, _ci)] = _surf

    # Map assignments to surfaces, save PNGs
    _result = {}
    _saved = 0
    os.makedirs(_out_dir, exist_ok=True)

    for _etype, _asgn in _assignments.items():
        _key = (_asgn["row"], _asgn["col"])
        if _key not in _cell_map:
            print(f"  [SKIP] No cell at {_key} for {_etype}")
            continue
        _surf = _cell_map[_key]
        if _surf.get_width() < 4 or _surf.get_height() < 4:
            continue
        _result[_etype] = _surf
        # Save individual PNG
        try:
            pygame.image.save(_surf, os.path.join(_out_dir, f"{_etype}.png"))
            _saved += 1
        except Exception as _e:
            print(f"  [ERR] {_etype}.png: {_e}")

    # Update hash in config so next load is fast
    _ms["sheet_hash"] = _current_hash
    _save_config(_cfg)

    print(f"[sprites] Extracted {len(_result)} sprites, saved {_saved} PNGs")
    return _result


def _gen_enemy_sprites():
    """Generate a unique sprite for each enemy type in ENEMY_TYPES."""

    # Load all sprites from master sheet (config-driven, with staleness check)
    _sheet_sprites = _auto_load_enemy_sheet()
    _sheet_count = 0

    for etype, edata in ENEMY_TYPES.items():
        color = edata["color"]
        radius = edata["radius"]
        _hires_sz = max(64, int(radius * 9.8))

        # Priority 1: Master sheet sprite (from sprite_assignments.json)
        if etype in _sheet_sprites:
            _scaled = _fit_scale(_sheet_sprites[etype], (_hires_sz, _hires_sz))
            SPRITE_CACHE[("enemy", etype)] = _scaled
            _sheet_count += 1
            continue

        # Priority 2: Procedural fallback
        behavior = edata["behavior"]
        tier = edata["tier"]

        # Use hires size for detailed procedural sprites
        sz = _hires_sz
        s = _surf(sz, sz)

        # Pirate variants: use procedural pirate-specific drawing functions
        if etype in PIRATE_VARIANTS:
            _pirate_fn = _PIRATE_DRAW.get(etype)
            if _pirate_fn:
                _pirate_fn(s, sz, color, tier)
                # Tier badge (pirates are tier 5 = red)
                if tier >= 3:
                    _tier_cols = {3: (255, 200, 50), 4: (255, 100, 50), 5: (255, 50, 50)}
                    pygame.draw.circle(s, _tier_cols.get(tier, (200, 200, 200)), (sz - 4, 4), 3)
                SPRITE_CACHE[("enemy", etype)] = s
                # Also cache under indexed key for fallback lookup
                _pv_idx = PIRATE_VARIANTS.index(etype)
                SPRITE_CACHE[("enemy", f"pirate_marauder_{_pv_idx}")] = s
                print(f"[sprites] Pirate {etype} drawn procedurally ({sz}x{sz})")
                continue  # skip behavior-based drawing

        # Draw based on behavior archetype using detailed vectorized ships
        _draw_fn = _BEHAVIOR_DRAW.get(behavior)
        if _draw_fn:
            _draw_fn(s, sz, color, tier)

        # Tier badge on sprite
        if tier >= 3:
            tier_cols = {3: (255, 200, 50), 4: (255, 100, 50), 5: (255, 50, 50)}
            tc = tier_cols.get(tier, (200, 200, 200))
            pygame.draw.circle(s, tc, (sz - 4, 4), 3)

        SPRITE_CACHE[("enemy", etype)] = s

    if _sheet_count > 0:
        print(f"[sprites] {_sheet_count} enemies using sheet sprites, "
              f"{len(ENEMY_TYPES) - _sheet_count} using procedural")


# ===================================================================
#  BOSS SPRITES (96x96, facing DOWN)
# ===================================================================

def _gen_boss_sprites():
    _cfg = _load_config()
    _boss_asgn = _cfg.get("boss_assignments", {})
    _C = 48  # center of 96x96 sprite

    # ── Sentinel (wave 5, SHIELDED, cyan) ── "Ancient Shield Nexus"
    s = _surf(96, 96)
    base = (80, 160, 255); dark = _shade(base, 0.3); accent = (150, 220, 255)
    bright = (220, 240, 255)
    # Outer hexagonal frame
    _op = [(48 + math.cos(math.radians(60*i-90))*40, 48 + math.sin(math.radians(60*i-90))*40) for i in range(6)]
    _body(s, _op, _shade(base, 0.5), dark)
    # Inner hexagonal core
    _ip = [(48 + math.cos(math.radians(60*i-90))*24, 48 + math.sin(math.radians(60*i-90))*24) for i in range(6)]
    _body(s, _ip, base, dark)
    # Circuit lines from center to each vertex
    for i in range(6):
        _a = math.radians(60*i - 90)
        _x1, _y1 = 48 + math.cos(_a)*10, 48 + math.sin(_a)*10
        _x2, _y2 = 48 + math.cos(_a)*38, 48 + math.sin(_a)*38
        pygame.draw.line(s, accent, (int(_x1), int(_y1)), (int(_x2), int(_y2)), 1)
        # Shield nodes on outer ring
        _nx, _ny = 48 + math.cos(_a)*34, 48 + math.sin(_a)*34
        pygame.draw.circle(s, bright, (int(_nx), int(_ny)), 4)
        pygame.draw.circle(s, dark, (int(_nx), int(_ny)), 4, 1)
    # Midpoint rune marks between vertices
    for i in range(6):
        _a = math.radians(60*i - 60)
        _rx, _ry = 48 + math.cos(_a)*30, 48 + math.sin(_a)*30
        pygame.draw.line(s, accent, (int(_rx)-2, int(_ry)), (int(_rx)+2, int(_ry)), 1)
        pygame.draw.line(s, accent, (int(_rx), int(_ry)-2), (int(_rx), int(_ry)+2), 1)
    # Central eye
    pygame.draw.circle(s, accent, (48, 48), 12)
    pygame.draw.circle(s, bright, (48, 48), 8)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 4)
    pygame.draw.circle(s, dark, (48, 48), 12, 1)
    # Outer containment ring
    pygame.draw.circle(s, accent, (48, 48), 44, 2)
    pygame.draw.circle(s, _shade(accent, 0.5), (48, 48), 42, 1)
    SPRITE_CACHE[("boss", "Sentinel")] = s

    # ── Ironclad (wave 10, ARMORED, orange) ── "Indestructible War Engine"
    s = _surf(96, 96)
    base = (200, 140, 50); dark = _shade(base, 0.3); accent = (255, 180, 80)
    plate = _shade(base, 0.7); rivet = (255, 220, 150)
    # Heavy rectangular hull with beveled corners
    _body(s, [(22, 10), (74, 10), (84, 20), (84, 76), (74, 86), (22, 86), (12, 76), (12, 20)], base, dark)
    # Armor plate lines (horizontal bands)
    for _y in [22, 34, 46, 58, 70]:
        pygame.draw.line(s, dark, (14, _y), (82, _y), 1)
    # Vertical support struts
    for _x in [30, 48, 66]:
        pygame.draw.line(s, plate, (_x, 12), (_x, 84), 2 if _x == 48 else 1)
    # Cross-hatch armor texture (diagonal hatching)
    for _i in range(8):
        _y0 = 14 + _i * 10
        pygame.draw.line(s, _shade(dark, 0.6), (14, _y0), (min(82, 14 + _i*10 + 16), min(84, _y0 + 16)), 1)
    # 4 corner turret mounts
    for _tx, _ty in [(16, 14), (76, 14), (16, 78), (76, 78)]:
        pygame.draw.rect(s, accent, (_tx-4, _ty-4, 10, 10))
        pygame.draw.rect(s, dark, (_tx-4, _ty-4, 10, 10), 1)
        # Gun barrel
        pygame.draw.line(s, rivet, (_tx+1, _ty-4), (_tx+1, _ty-9), 2)
    # Rivet dots along seams
    for _rx in [20, 32, 44, 56, 68, 76]:
        for _ry in [12, 84]:
            pygame.draw.circle(s, rivet, (_rx, _ry), 1)
    # Central viewport
    pygame.draw.rect(s, (255, 200, 100), (38, 38, 20, 20))
    pygame.draw.rect(s, accent, (40, 40, 16, 16))
    pygame.draw.rect(s, dark, (38, 38, 20, 20), 1)
    pygame.draw.circle(s, (255, 240, 180), (48, 48), 5)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 2)
    # Exhaust ports at bottom
    _engine_glow(s, 34, 86, (255, 120, 40), 3)
    _engine_glow(s, 62, 86, (255, 120, 40), 3)
    SPRITE_CACHE[("boss", "Ironclad")] = s

    # ── Wraith Queen (wave 15, UNARMORED, purple) ── "Phantom Matriarch"
    s = _surf(96, 96)
    base = (140, 80, 220); dark = _shade(base, 0.3); accent = (200, 150, 255)
    ghost = (180, 130, 255, 160)
    # Flowing body with organic curves
    _body(s, [(48, 12), (68, 22), (76, 38), (74, 56), (66, 72), (56, 84),
              (40, 84), (30, 72), (22, 56), (20, 38), (28, 22)], base, dark)
    # Inner lighter layer (translucent)
    _body(s, [(48, 20), (62, 28), (68, 40), (66, 54), (58, 66),
              (38, 66), (30, 54), (28, 40), (34, 28)], _shade(base, 0.8), dark)
    # Crown spires (5 pointed crown)
    for _i in range(5):
        _cx = 30 + _i * 9
        _body(s, [(_cx, 20), (_cx + 4, 4), (_cx + 8, 20)], accent, dark)
        pygame.draw.circle(s, (255, 200, 255), (_cx + 4, 8), 2)
    # Ghost wisps trailing below
    for _i in range(5):
        _wx = 30 + _i * 9
        _wy = 80
        for _j in range(3):
            _al = max(60, 200 - _j * 60)
            pygame.draw.line(s, _shade(accent, 0.4 + _j * 0.1), (_wx, _wy + _j*4), (_wx + (_i%2)*2 - 1, _wy + _j*4 + 4), 1)
    # Glowing eyes with aura
    for _ex in [40, 56]:
        pygame.draw.circle(s, accent, (_ex, 40), 6)
        pygame.draw.circle(s, (255, 200, 255), (_ex, 40), 4)
        pygame.draw.circle(s, (255, 255, 255), (_ex, 40), 2)
        # Eye trail (upward glow line)
        pygame.draw.line(s, _shade(accent, 0.5), (_ex, 34), (_ex, 30), 1)
    # Small orbiting orbs around crown
    for _a_deg in [45, 135, 225, 315]:
        _a = math.radians(_a_deg)
        _ox = 48 + math.cos(_a) * 36
        _oy = 44 + math.sin(_a) * 28
        if 4 < _ox < 92 and 4 < _oy < 92:
            pygame.draw.circle(s, accent, (int(_ox), int(_oy)), 3)
            pygame.draw.circle(s, (255, 220, 255), (int(_ox), int(_oy)), 1)
    # Mouth/jaw detail
    pygame.draw.line(s, dark, (40, 54), (56, 54), 2)
    pygame.draw.line(s, _shade(accent, 0.4), (42, 56), (54, 56), 1)
    SPRITE_CACHE[("boss", "Wraith Queen")] = s

    # ── Hive Mind (wave 20, SWARM, green) ── "Living Superorganism"
    s = _surf(96, 96)
    base = (80, 180, 60); dark = _shade(base, 0.3); accent = (150, 255, 100)
    membrane = _shade(base, 0.55)
    # Outer organic membrane
    _body(s, [(48, 6), (72, 14), (84, 30), (88, 50), (80, 68), (64, 82),
              (48, 88), (32, 82), (16, 68), (8, 50), (12, 30), (24, 14)], membrane, dark)
    # Inner body mass
    _body(s, [(48, 12), (66, 20), (78, 34), (80, 52), (72, 66), (58, 78),
              (38, 78), (24, 66), (16, 52), (18, 34), (30, 20)], base, dark)
    # Cell nodes (7 with veins connecting them)
    _cells = [(36, 28), (60, 28), (28, 46), (48, 46), (68, 46), (36, 64), (60, 64)]
    # Pulsating veins connecting cells
    for _i in range(len(_cells)):
        for _j in range(_i+1, len(_cells)):
            _dx = abs(_cells[_i][0] - _cells[_j][0])
            _dy = abs(_cells[_i][1] - _cells[_j][1])
            if _dx < 24 and _dy < 24:
                pygame.draw.line(s, _shade(accent, 0.5), _cells[_i], _cells[_j], 2)
    # Draw cell bodies
    for _cx, _cy in _cells:
        _cr = 7 if (_cx, _cy) == (48, 46) else 6
        pygame.draw.circle(s, _shade(base, 0.8), (_cx, _cy), _cr)
        pygame.draw.circle(s, dark, (_cx, _cy), _cr, 1)
        pygame.draw.circle(s, accent, (_cx, _cy), _cr - 3)
    # Central nucleus (brighter)
    pygame.draw.circle(s, accent, (48, 46), 8)
    pygame.draw.circle(s, (255, 255, 200), (48, 46), 4)
    pygame.draw.circle(s, (255, 255, 255), (48, 46), 2)
    # Spore sacs budding off edges
    for _sx, _sy in [(10, 40), (86, 40), (20, 74), (76, 74), (48, 90)]:
        if 2 < _sx < 94 and 2 < _sy < 94:
            pygame.draw.circle(s, _shade(base, 0.6), (_sx, _sy), 4)
            pygame.draw.circle(s, dark, (_sx, _sy), 4, 1)
    # Tendril legs
    for _a_deg in [0, 60, 120, 180, 240, 300]:
        _a = math.radians(_a_deg)
        _x1 = 48 + math.cos(_a) * 36; _y1 = 46 + math.sin(_a) * 34
        _x2 = 48 + math.cos(_a) * 44; _y2 = 46 + math.sin(_a) * 42
        pygame.draw.line(s, accent, (int(_x1), int(_y1)), (int(_x2), int(_y2)), 2)
        pygame.draw.circle(s, accent, (int(_x2), int(_y2)), 2)
    SPRITE_CACHE[("boss", "Hive Mind")] = s

    # ── Overlord (wave 25, SHIELDED, magenta/gold) ── "Supreme Fleet Commander"
    s = _surf(96, 96)
    base = (200, 50, 200); dark = _shade(base, 0.3); accent = (255, 200, 80)
    bright = (255, 240, 180)
    # Command ship diamond body with wing extensions
    _body(s, [(48, 6), (78, 28), (86, 48), (78, 68), (48, 90),
              (18, 68), (10, 48), (18, 28)], base, dark)
    # Wing extensions
    _body(s, [(78, 34), (92, 28), (94, 48), (92, 68), (78, 62)], _shade(base, 0.7), dark)
    _body(s, [(18, 34), (4, 28), (2, 48), (4, 68), (18, 62)], _shade(base, 0.7), dark)
    # Golden crown ridge with 7 spires
    for _i in range(7):
        _x = 24 + _i * 8
        pygame.draw.polygon(s, accent, [(_x, 18), (_x + 4, 2), (_x + 8, 18)])
        pygame.draw.polygon(s, dark, [(_x, 18), (_x + 4, 2), (_x + 8, 18)], 1)
        pygame.draw.circle(s, bright, (_x + 4, 6), 1)
    # Triple concentric power rings
    for _r, _w in [(34, 2), (26, 1), (18, 1)]:
        pygame.draw.circle(s, accent, (48, 48), _r, _w)
    # 3 satellite weapon pods on ring
    for _a_deg in [90, 210, 330]:
        _a = math.radians(_a_deg)
        _wx = int(48 + math.cos(_a) * 28)
        _wy = int(48 + math.sin(_a) * 28)
        pygame.draw.rect(s, accent, (_wx-5, _wy-5, 10, 10))
        pygame.draw.rect(s, dark, (_wx-5, _wy-5, 10, 10), 1)
        pygame.draw.circle(s, bright, (_wx, _wy), 3)
    # Central multi-layered core
    pygame.draw.circle(s, accent, (48, 48), 14)
    pygame.draw.circle(s, bright, (48, 48), 10)
    pygame.draw.circle(s, (255, 255, 220), (48, 48), 6)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 3)
    # Command bridge viewport
    pygame.draw.rect(s, bright, (44, 30, 8, 4))
    pygame.draw.rect(s, dark, (44, 30, 8, 4), 1)
    SPRITE_CACHE[("boss", "Overlord")] = s

    # ── Void Reaver (wave 30, UNARMORED, deep purple 100,50,200) ──
    s = _surf(96, 96)
    base = (100, 50, 200); dark = _shade(base, 0.2); accent = (160, 100, 255)
    # Jagged angular predator - asymmetric star
    _body(s, [(48, 4), (62, 20), (90, 18), (72, 40), (82, 68),
              (56, 60), (48, 88), (40, 60), (14, 68), (24, 40),
              (6, 18), (34, 20)], base, dark)
    # Inner darker void core
    pygame.draw.circle(s, (15, 5, 30), (48, 42), 16)
    pygame.draw.circle(s, (30, 10, 60), (48, 42), 12)
    # Bright rim around void
    pygame.draw.circle(s, accent, (48, 42), 16, 2)
    # Distortion lines from void
    for _i in range(8):
        _a = math.radians(45 * _i)
        _x1 = 48 + math.cos(_a) * 14; _y1 = 42 + math.sin(_a) * 14
        _x2 = 48 + math.cos(_a) * 28; _y2 = 42 + math.sin(_a) * 28
        pygame.draw.line(s, _shade(accent, 0.5), (int(_x1), int(_y1)), (int(_x2), int(_y2)), 1)
    # Blade tips glow
    for _bx, _by in [(90, 18), (82, 68), (48, 88), (14, 68), (6, 18)]:
        pygame.draw.circle(s, accent, (_bx, _by), 3)
        pygame.draw.circle(s, (200, 150, 255), (_bx, _by), 1)
    SPRITE_CACHE[("boss", "Void Reaver")] = s

    # ── Storm Titan (wave 35, SHIELDED, electric blue 50,200,255) ──
    s = _surf(96, 96)
    base = (50, 200, 255); dark = _shade(base, 0.3); accent = (150, 230, 255)
    # Cloud-like body
    _body(s, [(48, 8), (70, 16), (82, 28), (86, 46), (80, 64),
              (68, 78), (48, 84), (28, 78), (16, 64), (10, 46),
              (14, 28), (26, 16)], base, dark)
    # Bumpy cloud texture (lighter circles)
    for _cx, _cy, _cr in [(34, 20, 10), (62, 20, 10), (76, 40, 8),
                           (20, 40, 8), (34, 70, 8), (62, 70, 8)]:
        pygame.draw.circle(s, _shade(base, 0.8), (_cx, _cy), _cr)
        pygame.draw.circle(s, dark, (_cx, _cy), _cr, 1)
    # Lightning bolt shapes (3 bolts)
    _bolt_col = (200, 240, 255)
    pygame.draw.lines(s, _bolt_col, False, [(30, 24), (36, 36), (28, 38), (38, 52)], 2)
    pygame.draw.lines(s, _bolt_col, False, [(66, 24), (60, 36), (68, 38), (58, 52)], 2)
    pygame.draw.lines(s, _bolt_col, False, [(48, 56), (52, 64), (46, 66), (50, 76)], 2)
    # Eye of storm (calm center)
    pygame.draw.circle(s, (20, 60, 100), (48, 44), 12)
    pygame.draw.circle(s, accent, (48, 44), 8)
    pygame.draw.circle(s, (255, 255, 255), (48, 44), 4)
    pygame.draw.circle(s, dark, (48, 44), 12, 1)
    # Jagged electric crown
    for _i in range(6):
        _cx = 26 + _i * 9
        pygame.draw.polygon(s, _bolt_col, [(_cx, 14), (_cx+3, 2), (_cx+4, 10), (_cx+7, 4), (_cx+9, 14)])
    SPRITE_CACHE[("boss", "Storm Titan")] = s

    # ── Plague Mother (wave 40, SWARM, toxic green 120,200,50) ──
    s = _surf(96, 96)
    base = (120, 200, 50); dark = _shade(base, 0.3); accent = (180, 255, 80)
    pus = (160, 220, 60)
    # Bulbous organic sac body
    _body(s, [(48, 10), (66, 16), (80, 28), (86, 46), (82, 64),
              (70, 78), (48, 86), (26, 78), (14, 64), (10, 46),
              (16, 28), (30, 16)], base, dark)
    # Pustule details (different shading)
    for _psx, _psy, _psr in [(34, 30, 6), (62, 30, 5), (72, 50, 7),
                              (24, 50, 6), (40, 68, 5), (56, 68, 6)]:
        pygame.draw.circle(s, pus, (_psx, _psy), _psr)
        pygame.draw.circle(s, _shade(pus, 0.6), (_psx, _psy), _psr, 1)
        pygame.draw.circle(s, accent, (_psx, _psy), max(1, _psr - 3))
    # Infection veins spreading outward
    for _a_deg in [30, 90, 150, 210, 270, 330]:
        _a = math.radians(_a_deg)
        _x0 = 48 + math.cos(_a) * 12; _y0 = 48 + math.sin(_a) * 12
        _x1 = 48 + math.cos(_a) * 32; _y1 = 48 + math.sin(_a) * 32
        pygame.draw.line(s, _shade(accent, 0.6), (int(_x0), int(_y0)), (int(_x1), int(_y1)), 2)
    # Spawning pods budding off
    for _bx, _by in [(88, 46), (8, 46), (48, 88), (78, 72), (18, 72)]:
        if 2 < _bx < 94 and 2 < _by < 94:
            pygame.draw.circle(s, _shade(base, 0.7), (_bx, _by), 5)
            pygame.draw.circle(s, dark, (_bx, _by), 5, 1)
            pygame.draw.circle(s, accent, (_bx, _by), 2)
    # Toxic drip tendrils
    for _dx in [36, 48, 60]:
        pygame.draw.line(s, _shade(accent, 0.4), (_dx, 84), (_dx, 94), 2)
        pygame.draw.circle(s, accent, (_dx, 94), 2)
    # Central maw
    pygame.draw.circle(s, dark, (48, 48), 10)
    pygame.draw.circle(s, accent, (48, 48), 6)
    pygame.draw.circle(s, (255, 255, 200), (48, 48), 3)
    SPRITE_CACHE[("boss", "Plague Mother")] = s

    # ── Siege Breaker (wave 45, ARMORED, military gold 200,180,100) ──
    s = _surf(96, 96)
    base = (200, 180, 100); dark = _shade(base, 0.3); accent = (240, 220, 140)
    steel = (160, 150, 100)
    # Heavy fortress body
    _body(s, [(20, 12), (76, 12), (86, 22), (86, 78), (76, 88), (20, 88), (10, 78), (10, 22)], base, dark)
    # Armor plate layers
    for _y in [24, 36, 60, 72]:
        pygame.draw.line(s, dark, (12, _y), (84, _y), 1)
    # Siege cannon barrel (top center)
    pygame.draw.rect(s, steel, (40, 2, 16, 20))
    pygame.draw.rect(s, dark, (40, 2, 16, 20), 1)
    pygame.draw.rect(s, accent, (42, 2, 12, 6))
    pygame.draw.rect(s, (255, 200, 100), (44, 0, 8, 4))
    # Reinforced bolt marks
    for _rx in [18, 30, 42, 54, 66, 78]:
        for _ry in [14, 86]:
            pygame.draw.circle(s, accent, (_rx, _ry), 2)
            pygame.draw.circle(s, dark, (_rx, _ry), 2, 1)
    # Side tracks (treads)
    for _y in range(16, 84, 6):
        pygame.draw.rect(s, steel, (10, _y, 8, 4))
        pygame.draw.rect(s, dark, (10, _y, 8, 4), 1)
        pygame.draw.rect(s, steel, (78, _y, 8, 4))
        pygame.draw.rect(s, dark, (78, _y, 8, 4), 1)
    # Smoke stacks
    for _sx in [26, 70]:
        pygame.draw.rect(s, steel, (_sx-2, 12, 6, 10))
        pygame.draw.rect(s, dark, (_sx-2, 12, 6, 10), 1)
        pygame.draw.circle(s, (180, 170, 140), (_sx+1, 10), 3)
    # Central viewport
    pygame.draw.rect(s, accent, (38, 42, 20, 16))
    pygame.draw.rect(s, dark, (38, 42, 20, 16), 1)
    pygame.draw.circle(s, (255, 240, 180), (48, 50), 5)
    pygame.draw.circle(s, (255, 255, 255), (48, 50), 2)
    SPRITE_CACHE[("boss", "Siege Breaker")] = s

    # ── Dark Archon (wave 50, SHIELDED, psionic purple 200,100,255) ──
    s = _surf(96, 96)
    base = (200, 100, 255); dark = _shade(base, 0.25); accent = (230, 170, 255)
    psi = (255, 200, 255)
    # Humanoid upper silhouette
    _body(s, [(48, 16), (58, 22), (66, 32), (70, 48), (64, 64),
              (56, 76), (40, 76), (32, 64), (26, 48), (30, 32), (38, 22)], base, dark)
    # Shoulders
    _body(s, [(66, 34), (82, 28), (86, 40), (78, 48), (66, 44)], _shade(base, 0.7), dark)
    _body(s, [(30, 34), (14, 28), (10, 40), (18, 48), (30, 44)], _shade(base, 0.7), dark)
    # Psionic crown halo
    pygame.draw.circle(s, accent, (48, 14), 14, 1)
    for _a_deg in range(0, 360, 45):
        _a = math.radians(_a_deg)
        _hx = int(48 + math.cos(_a) * 14)
        _hy = int(14 + math.sin(_a) * 10)
        if 2 < _hx < 94 and 2 < _hy < 94:
            pygame.draw.circle(s, psi, (_hx, _hy), 2)
    # Energy wings
    for _side in [-1, 1]:
        _wx = 48 + _side * 34
        for _i in range(4):
            _wy = 30 + _i * 8
            _len = 10 - _i * 2
            pygame.draw.line(s, _shade(accent, 0.4 + _i * 0.1),
                (int(_wx), _wy), (int(_wx + _side * _len), _wy - 4), 1)
    # Rune circle at body center
    pygame.draw.circle(s, accent, (48, 48), 16, 1)
    for _a_deg in range(0, 360, 30):
        _a = math.radians(_a_deg)
        _rx = int(48 + math.cos(_a) * 16)
        _ry = int(48 + math.sin(_a) * 16)
        _px(s, _rx, _ry, psi)
    # Central eye
    pygame.draw.circle(s, accent, (48, 42), 8)
    pygame.draw.circle(s, psi, (48, 42), 5)
    pygame.draw.circle(s, (255, 255, 255), (48, 42), 2)
    SPRITE_CACHE[("boss", "Dark Archon")] = s

    # ── Crimson Warden (wave 55, ARMORED, blood red 255,60,60) ──
    s = _surf(96, 96)
    base = (255, 60, 60); dark = _shade(base, 0.3); accent = (255, 140, 100)
    steel = (200, 80, 80)
    # Tower shield body
    _body(s, [(20, 8), (76, 8), (84, 18), (84, 74), (76, 86),
              (20, 86), (12, 74), (12, 18)], base, dark)
    # Shield face - inner plate
    _body(s, [(26, 14), (70, 14), (76, 22), (76, 72), (70, 80),
              (26, 80), (20, 72), (20, 22)], steel, dark)
    # Crossed blade emblem
    pygame.draw.line(s, accent, (32, 28), (64, 66), 3)
    pygame.draw.line(s, accent, (64, 28), (32, 66), 3)
    pygame.draw.circle(s, accent, (48, 47), 8, 2)
    # Spiked pauldrons on sides
    for _side, _sx in [(-1, 8), (1, 84)]:
        for _i in range(3):
            _sy = 24 + _i * 18
            pygame.draw.polygon(s, accent, [(_sx, _sy), (_sx + _side * 6, _sy + 6), (_sx, _sy + 12)])
    # Fortification battlements on top
    for _bx in range(22, 76, 10):
        pygame.draw.rect(s, accent, (_bx, 6, 6, 8))
        pygame.draw.rect(s, dark, (_bx, 6, 6, 8), 1)
    # Central core
    pygame.draw.circle(s, (255, 200, 150), (48, 47), 5)
    pygame.draw.circle(s, (255, 255, 200), (48, 47), 2)
    SPRITE_CACHE[("boss", "Crimson Warden")] = s

    # ── Null Wyrm (wave 60, UNARMORED, void dark 40,40,80) ──
    s = _surf(96, 96)
    base = (40, 40, 80); dark = _shade(base, 0.3); accent = (80, 80, 160)
    spine = (120, 120, 200)
    # Serpentine S-curve body (multiple segments)
    _segments = [(48, 10), (60, 20), (66, 34), (60, 48),
                 (48, 56), (36, 64), (30, 78), (36, 88)]
    for _i in range(len(_segments) - 1):
        _x0, _y0 = _segments[_i]; _x1, _y1 = _segments[_i + 1]
        _r = 12 - _i  # taper from head to tail
        pygame.draw.circle(s, base, (_x0, _y0), _r)
        pygame.draw.circle(s, dark, (_x0, _y0), _r, 1)
        pygame.draw.line(s, dark, (_x0, _y0), (_x1, _y1), max(2, _r))
    # Last segment (tail)
    pygame.draw.circle(s, _shade(base, 0.6), (36, 88), 5)
    # Spine glow dots
    for _sx, _sy in _segments:
        pygame.draw.circle(s, spine, (_sx, _sy), 2)
    # Head detail - open maw with teeth
    pygame.draw.circle(s, base, (48, 10), 14)
    pygame.draw.circle(s, dark, (48, 10), 14, 1)
    # Maw opening
    pygame.draw.circle(s, (20, 20, 40), (48, 12), 8)
    # Teeth
    for _tx in [42, 46, 50, 54]:
        pygame.draw.line(s, spine, (_tx, 6), (_tx, 10), 1)
        pygame.draw.line(s, spine, (_tx, 14), (_tx, 18), 1)
    # Eyes
    pygame.draw.circle(s, accent, (40, 8), 3)
    pygame.draw.circle(s, (180, 180, 255), (40, 8), 1)
    pygame.draw.circle(s, accent, (56, 8), 3)
    pygame.draw.circle(s, (180, 180, 255), (56, 8), 1)
    # Dim aura along body
    for _sx, _sy in _segments[1:-1]:
        pygame.draw.circle(s, _shade(accent, 0.3), (_sx, _sy), 6, 1)
    SPRITE_CACHE[("boss", "Null Wyrm")] = s

    # ── Omega Construct (wave 65, SHIELDED, white-pink 255,200,255) ──
    s = _surf(96, 96)
    base = (255, 200, 255); dark = _shade(base, 0.3); accent = (255, 230, 255)
    tech = (200, 160, 220)
    # Perfect dodecagon body
    _dp = [(48 + math.cos(math.radians(30*i-90))*38, 48 + math.sin(math.radians(30*i-90))*38) for i in range(12)]
    _body(s, _dp, _shade(base, 0.5), dark)
    # Inner star pattern
    for i in range(6):
        _a1 = math.radians(60*i - 90)
        _a2 = math.radians(60*(i+2) - 90)
        _x1, _y1 = 48 + math.cos(_a1)*30, 48 + math.sin(_a1)*30
        _x2, _y2 = 48 + math.cos(_a2)*30, 48 + math.sin(_a2)*30
        pygame.draw.line(s, tech, (int(_x1), int(_y1)), (int(_x2), int(_y2)), 1)
    # Circuit board lines
    for i in range(12):
        _a = math.radians(30*i - 90)
        _x1 = 48 + math.cos(_a)*14; _y1 = 48 + math.sin(_a)*14
        _x2 = 48 + math.cos(_a)*36; _y2 = 48 + math.sin(_a)*36
        pygame.draw.line(s, _shade(tech, 0.6), (int(_x1), int(_y1)), (int(_x2), int(_y2)), 1)
    # Weapon arrays at cardinal points
    for _a_deg in [0, 90, 180, 270]:
        _a = math.radians(_a_deg)
        _wx = int(48 + math.cos(_a) * 32)
        _wy = int(48 + math.sin(_a) * 32)
        pygame.draw.rect(s, accent, (_wx-4, _wy-4, 8, 8))
        pygame.draw.rect(s, dark, (_wx-4, _wy-4, 8, 8), 1)
        pygame.draw.circle(s, (255, 255, 255), (_wx, _wy), 2)
    # Central processor core
    pygame.draw.circle(s, base, (48, 48), 14)
    pygame.draw.circle(s, accent, (48, 48), 10)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 6)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 3)
    pygame.draw.circle(s, dark, (48, 48), 14, 1)
    SPRITE_CACHE[("boss", "Omega Construct")] = s

    # ── Entropy Lord (wave 70, SWARM, chaos teal 150,255,200) ──
    s = _surf(96, 96)
    base = (150, 255, 200); dark = _shade(base, 0.25); accent = (200, 255, 230)
    chaos = (100, 220, 180)
    # Fractal-inspired triangle shape
    _body(s, [(48, 6), (86, 78), (10, 78)], base, dark)
    # Inner inverted triangle
    _body(s, [(48, 52), (30, 22), (66, 22)], _shade(base, 0.6), dark)
    # Recursive sub-triangles
    _body(s, [(48, 12), (58, 30), (38, 30)], chaos, dark)
    _body(s, [(30, 56), (48, 56), (38, 72)], chaos, dark)
    _body(s, [(66, 56), (58, 72), (48, 56)], chaos, dark)
    # Chaotic swirl pattern lines
    for _i in range(5):
        _a = _i * 72
        _r = 18 + _i * 3
        _x0 = 48 + math.cos(math.radians(_a)) * _r
        _y0 = 48 + math.sin(math.radians(_a)) * _r
        _x1 = 48 + math.cos(math.radians(_a + 40)) * (_r + 4)
        _y1 = 48 + math.sin(math.radians(_a + 40)) * (_r + 4)
        pygame.draw.line(s, _shade(accent, 0.5), (int(_x0), int(_y0)), (int(_x1), int(_y1)), 1)
    # Multiple unstable cores
    for _cx, _cy in [(48, 24), (34, 60), (62, 60)]:
        pygame.draw.circle(s, accent, (_cx, _cy), 6)
        pygame.draw.circle(s, (255, 255, 255), (_cx, _cy), 3)
        pygame.draw.circle(s, dark, (_cx, _cy), 6, 1)
    # Central larger core
    pygame.draw.circle(s, accent, (48, 44), 8)
    pygame.draw.circle(s, (255, 255, 255), (48, 44), 4)
    # Cracking edges
    for _ex, _ey, _dx, _dy in [(86, 78, 4, -6), (10, 78, -4, -6), (48, 6, 3, 6), (48, 6, -3, 6)]:
        pygame.draw.line(s, dark, (_ex, _ey), (_ex + _dx, _ey + _dy), 1)
    SPRITE_CACHE[("boss", "Entropy Lord")] = s

    # ── Primordial (wave 75, SHIELDED, ancient gold 255,255,200) ──
    s = _surf(96, 96)
    base = (255, 255, 200); dark = _shade(base, 0.3); accent = (255, 240, 150)
    ancient = (200, 190, 140)
    # Large irregular concentric rings (stone-like)
    _body(s, [(48 + math.cos(math.radians(30*i-90 + (i%2)*8))*(40 - (i%3)*2),
               48 + math.sin(math.radians(30*i-90 + (i%2)*8))*(40 - (i%3)*2)) for i in range(12)], base, dark)
    _body(s, [(48 + math.cos(math.radians(30*i-90 - (i%2)*6))*(28 - (i%2)*2),
               48 + math.sin(math.radians(30*i-90 - (i%2)*6))*(28 - (i%2)*2)) for i in range(12)], _shade(base, 0.8), dark)
    # Weathered crack lines
    pygame.draw.line(s, dark, (20, 30), (36, 48), 1)
    pygame.draw.line(s, dark, (76, 30), (60, 48), 1)
    pygame.draw.line(s, dark, (48, 80), (48, 60), 1)
    pygame.draw.line(s, dark, (28, 68), (40, 56), 1)
    pygame.draw.line(s, dark, (68, 68), (56, 56), 1)
    # Rune carvings (angular marks on body)
    for _a_deg in range(0, 360, 60):
        _a = math.radians(_a_deg)
        _rx = int(48 + math.cos(_a) * 22)
        _ry = int(48 + math.sin(_a) * 22)
        pygame.draw.line(s, ancient, (_rx-3, _ry), (_rx+3, _ry), 1)
        pygame.draw.line(s, ancient, (_rx, _ry-3), (_rx, _ry+3), 1)
        pygame.draw.line(s, ancient, (_rx-2, _ry-2), (_rx+2, _ry+2), 1)
    # 4 elemental nodes at cardinal points (each a different color)
    _elem_colors = [(100, 200, 255), (255, 100, 0), (50, 255, 100), (255, 255, 100)]
    for _i, (_nc, _a_deg) in enumerate(zip(_elem_colors, [0, 90, 180, 270])):
        _a = math.radians(_a_deg)
        _nx = int(48 + math.cos(_a) * 34)
        _ny = int(48 + math.sin(_a) * 34)
        pygame.draw.circle(s, _nc, (_nx, _ny), 5)
        pygame.draw.circle(s, _add(_nc, 60), (_nx, _ny), 3)
        pygame.draw.circle(s, dark, (_nx, _ny), 5, 1)
    # Central ancient eye (layered glow)
    pygame.draw.circle(s, ancient, (48, 48), 14)
    pygame.draw.circle(s, accent, (48, 48), 10)
    pygame.draw.circle(s, base, (48, 48), 7)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 4)
    pygame.draw.circle(s, (255, 255, 255), (48, 48), 2)
    pygame.draw.circle(s, dark, (48, 48), 14, 1)
    # Outer containment ring
    pygame.draw.circle(s, ancient, (48, 48), 44, 2)
    SPRITE_CACHE[("boss", "Primordial")] = s


# ===================================================================
#  COPILOT SPRITES (24x24)
# ===================================================================

def _gen_copilot_sprites():
    s = _surf(24, 24); base = (60, 40, 50); dark = _shade(base, 0.4); accent = (255, 60, 60)
    _body(s, [(18, 12), (14, 6), (6, 6), (4, 12), (6, 18), (14, 18)], base, dark)
    pygame.draw.circle(s, accent, (14, 12), 3); pygame.draw.circle(s, (255, 150, 150), (14, 12), 1)
    pygame.draw.line(s, accent, (8, 6), (6, 2), 1)
    SPRITE_CACHE[("copilot", "Vex")] = s

    s = _surf(24, 24); base = (200, 150, 40); dark = _shade(base, 0.4); accent = (255, 200, 60)
    pygame.draw.circle(s, base, (12, 12), 8); pygame.draw.circle(s, dark, (12, 12), 8, 1)
    for p1, p2 in [((4,8),(1,5)),((4,16),(1,19)),((20,8),(23,5)),((20,16),(23,19))]:
        pygame.draw.line(s, accent, p1, p2, 2)
    pygame.draw.circle(s, (100, 200, 255), (12, 10), 3); pygame.draw.circle(s, (200, 240, 255), (12, 10), 1)
    SPRITE_CACHE[("copilot", "Mira")] = s

    s = _surf(24, 24); base = (180, 190, 210); dark = _shade(base, 0.4); accent = (80, 180, 255)
    pygame.draw.circle(s, base, (12, 12), 9); pygame.draw.circle(s, dark, (12, 12), 9, 1)
    pygame.draw.circle(s, _add(base, 40), (10, 9), 3)
    pygame.draw.circle(s, accent, (12, 12), 4); pygame.draw.circle(s, (180, 230, 255), (12, 12), 2)
    pygame.draw.circle(s, accent, (12, 12), 11, 1)
    SPRITE_CACHE[("copilot", "Jax")] = s

    s = _surf(24, 24); base = (50, 50, 60); dark = _shade(base, 0.4); accent = (255, 140, 40)
    _body(s, [(20, 12), (16, 4), (8, 4), (4, 8), (4, 16), (8, 20), (16, 20)], base, dark)
    pygame.draw.line(s, accent, (8, 4), (6, 1), 2); pygame.draw.line(s, accent, (16, 4), (18, 1), 2)
    pygame.draw.circle(s, accent, (14, 12), 3); pygame.draw.circle(s, (255, 200, 100), (14, 12), 1)
    pygame.draw.line(s, accent, (20, 12), (23, 12), 2)
    SPRITE_CACHE[("copilot", "Kael")] = s

    # Nova — Solar Flare: fiery orb with plasma tendrils
    s = _surf(24, 24); base = (255, 180, 50); dark = _shade(base, 0.5); core = (255, 255, 180)
    pygame.draw.circle(s, dark, (12, 12), 10)
    pygame.draw.circle(s, base, (12, 12), 7)
    pygame.draw.circle(s, core, (12, 12), 3)
    # Plasma tendrils radiating outward
    for angle_deg in range(0, 360, 60):
        _a = math.radians(angle_deg)
        _ex, _ey = 12 + math.cos(_a) * 11, 12 + math.sin(_a) * 11
        pygame.draw.line(s, (255, 120, 30), (12 + math.cos(_a) * 7, 12 + math.sin(_a) * 7), (int(_ex), int(_ey)), 1)
    SPRITE_CACHE[("copilot", "Nova")] = s

    # Zara — Time Fracture: hourglass shape with temporal shimmer
    s = _surf(24, 24); base = (160, 100, 255); dark = _shade(base, 0.4); accent = (200, 160, 255)
    # Hourglass body
    _body(s, [(6, 4), (18, 4), (14, 12), (18, 20), (6, 20), (10, 12)], base, dark)
    # Center glow
    pygame.draw.circle(s, accent, (12, 12), 3)
    pygame.draw.circle(s, (240, 220, 255), (12, 12), 1)
    # Temporal rings
    pygame.draw.ellipse(s, accent, (4, 2, 16, 6), 1)
    pygame.draw.ellipse(s, accent, (4, 16, 16, 6), 1)
    SPRITE_CACHE[("copilot", "Zara")] = s

    # Rex — Lucky Magnet: chunky magnet drone with horseshoe shape
    s = _surf(24, 24); base = (50, 220, 180); dark = _shade(base, 0.4); accent = (100, 255, 220)
    # Magnet horseshoe body
    pygame.draw.arc(s, base, pygame.Rect(4, 6, 16, 16), math.radians(0), math.radians(180), 3)
    # Left pole
    pygame.draw.rect(s, (255, 80, 80), (4, 12, 4, 8))
    # Right pole
    pygame.draw.rect(s, (80, 80, 255), (16, 12, 4, 8))
    # Center diamond (luck charm)
    pygame.draw.polygon(s, accent, [(12, 4), (15, 8), (12, 12), (9, 8)])
    pygame.draw.polygon(s, (200, 255, 240), [(12, 5), (14, 8), (12, 11), (10, 8)])
    SPRITE_CACHE[("copilot", "Rex")] = s


# ===================================================================
#  PICKUP SPRITES (24x24)
# ===================================================================

def _gen_pickup_sprites():
    # Health
    s = _surf(24, 24); base = (60, 220, 80)
    pygame.draw.circle(s, _shade(base, 0.5), (12, 12), 10)
    pygame.draw.circle(s, base, (12, 12), 8)
    pygame.draw.rect(s, (255, 255, 255), (10, 6, 4, 12))
    pygame.draw.rect(s, (255, 255, 255), (6, 10, 12, 4))
    SPRITE_CACHE[("pickup", "health")] = s

    # Shield
    s = _surf(24, 24); base = (80, 160, 255)
    pygame.draw.circle(s, _shade(base, 0.5), (12, 12), 10)
    pygame.draw.circle(s, base, (12, 12), 8)
    _body(s, [(12, 5), (18, 10), (18, 16), (12, 19), (6, 16), (6, 10)], (200, 230, 255), (120, 180, 255))
    SPRITE_CACHE[("pickup", "shield")] = s

    # Ammo
    s = _surf(24, 24); base = (220, 200, 60)
    pygame.draw.circle(s, _shade(base, 0.5), (12, 12), 10)
    pygame.draw.circle(s, base, (12, 12), 8)
    pygame.draw.rect(s, (255, 240, 150), (9, 8, 6, 10))
    pygame.draw.polygon(s, (255, 255, 200), [(9, 8), (12, 4), (15, 8)])
    SPRITE_CACHE[("pickup", "ammo")] = s

    # Power
    s = _surf(24, 24); base = (220, 60, 60)
    pygame.draw.circle(s, _shade(base, 0.5), (12, 12), 10)
    pygame.draw.circle(s, base, (12, 12), 8)
    pygame.draw.polygon(s, (255, 255, 100), [(14, 4), (8, 12), (12, 12), (10, 20), (16, 12), (12, 12)])
    SPRITE_CACHE[("pickup", "power")] = s

    # Weapon
    s = _surf(24, 24); base = (60, 200, 220)
    pygame.draw.circle(s, _shade(base, 0.5), (12, 12), 10)
    pygame.draw.circle(s, base, (12, 12), 8)
    pts = []
    for i in range(10):
        a = math.radians(36 * i - 90)
        r = 6 if i % 2 == 0 else 3
        pts.append((12 + math.cos(a) * r, 12 + math.sin(a) * r))
    pygame.draw.polygon(s, (200, 255, 255), pts)
    SPRITE_CACHE[("pickup", "weapon")] = s


# ===================================================================
#  OBJECT SPRITES
# ===================================================================

def _gen_object_sprites():
    for size_name, r in [("large", 36), ("medium", 20), ("small", 12)]:
        sz = r * 2 + 8; s = _surf(sz, sz); c = sz // 2
        base = (140, 130, 120); dark = (80, 75, 70)
        pts = []; n = 10
        for i in range(n):
            a = math.radians(360 / n * i)
            d = r * (0.75 + (((i * 7 + 3) % 5) / 10.0))
            pts.append((c + math.cos(a) * d, c + math.sin(a) * d))
        _body(s, pts, base, dark)
        for cx_off, cy_off, cr in [(0.3, -0.2, 0.2), (-0.2, 0.3, 0.15), (0.1, 0.1, 0.12)]:
            pygame.draw.circle(s, dark, (int(c + cx_off * r), int(c + cy_off * r)), max(2, int(cr * r)))
        _wing_stripe(s, (pts[0][0], pts[0][1]), (pts[1][0], pts[1][1]), _add(base, 30), 1)
        SPRITE_CACHE[("object", f"asteroid_{size_name}")] = s

    # Derelict
    s = _surf(68, 68); base = (100, 90, 80); dark = (60, 55, 50); accent = (140, 130, 110)
    _body(s, [(50, 34), (44, 20), (30, 14), (16, 18), (10, 28), (10, 40), (16, 50), (30, 54), (44, 48)], base, dark)
    pygame.draw.line(s, dark, (20, 22), (28, 30), 2)
    pygame.draw.line(s, dark, (34, 44), (40, 38), 2)
    _body(s, [(22, 10), (30, 16), (24, 18), (14, 14)], accent, dark)
    pygame.draw.circle(s, (200, 100, 50), (36, 34), 2)
    pygame.draw.circle(s, (50, 150, 50), (26, 30), 1)
    SPRITE_CACHE[("object", "derelict")] = s

    # Space mine
    s = _surf(30, 30); base = (80, 80, 80); dark = (40, 40, 40)
    pygame.draw.circle(s, base, (15, 15), 10); pygame.draw.circle(s, dark, (15, 15), 10, 1)
    for i in range(8):
        a = math.radians(45 * i)
        x1, y1 = 15 + math.cos(a) * 8, 15 + math.sin(a) * 8
        x2, y2 = 15 + math.cos(a) * 13, 15 + math.sin(a) * 13
        pygame.draw.line(s, (200, 60, 60), (int(x1), int(y1)), (int(x2), int(y2)), 2)
    pygame.draw.circle(s, (255, 80, 80), (15, 15), 4)
    pygame.draw.circle(s, (255, 200, 200), (15, 15), 2)
    SPRITE_CACHE[("object", "space_mine")] = s

    # Gravity well
    s = _surf(128, 128)
    for i in range(6):
        r = 60 - i * 8
        col = (80 + i * 15, 30 + i * 10, 140 + i * 15)
        pygame.draw.circle(s, col, (64, 64), r, 2)
    pygame.draw.circle(s, (120, 60, 200), (64, 64), 12)
    pygame.draw.circle(s, (180, 120, 255), (64, 64), 6)
    pygame.draw.circle(s, (255, 200, 255), (64, 64), 3)
    SPRITE_CACHE[("object", "gravity_well")] = s


# ===================================================================
#  CELESTIAL DROP SPRITES (20x20)
# ===================================================================

def _gen_celestial_sprites():
    for name, mat_data in CELESTIAL_MATERIALS.items():
        color = mat_data["color"]
        s = _surf(20, 20)
        dark = _shade(color, 0.4); light = _add(color, 60)
        _body(s, [(10, 2), (17, 10), (10, 18), (3, 10)], color, dark)
        _body(s, [(10, 5), (14, 10), (10, 15), (6, 10)], light, color)
        pygame.draw.circle(s, (255, 255, 255), (10, 10), 2)
        _px(s, 10, 1, (255, 255, 255)); _px(s, 18, 10, (255, 255, 255))
        SPRITE_CACHE[("celestial", name)] = s


# ===================================================================
#  BULLET SPRITES (12x12)
# ===================================================================

def _gen_bullet_sprites():
    for dtype, color in [("KINETIC", (180, 200, 255)), ("ENERGY", (80, 180, 255)),
                          ("EXPLOSIVE", (255, 160, 50)), ("ELEMENTAL", (80, 255, 120))]:
        s = _surf(12, 12)
        pygame.draw.circle(s, _shade(color, 0.3), (6, 6), 5)
        pygame.draw.circle(s, color, (6, 6), 3)
        pygame.draw.circle(s, (255, 255, 255), (6, 6), 1)
        SPRITE_CACHE[("bullet", dtype)] = s

    s = _surf(12, 12)
    pygame.draw.circle(s, (80, 20, 20), (6, 6), 5)
    pygame.draw.circle(s, (255, 60, 60), (6, 6), 3)
    pygame.draw.circle(s, (255, 180, 180), (6, 6), 1)
    SPRITE_CACHE[("bullet", "enemy")] = s


SPRITE_LOAD_STEPS = [
    ("Generating chassis sprites",   _gen_chassis_sprites),
    ("Generating enemy sprites",     _gen_enemy_sprites),
    ("Generating boss sprites",      _gen_boss_sprites),
    ("Generating copilot sprites",   _gen_copilot_sprites),
    ("Generating pickup sprites",    _gen_pickup_sprites),
    ("Generating object sprites",    _gen_object_sprites),
    ("Generating celestial sprites", _gen_celestial_sprites),
    ("Generating bullet sprites",    _gen_bullet_sprites),
]
