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
        # Outer wing
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.12, -0.02), (_wx * 0.75, 0.3),
                     (_wx * 0.68, 0.44), (_wx * 0.14, 0.22)],
                    _dk2, _dk)
        # Inner wing panel
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.16, 0.02), (_wx * 0.58, 0.26),
                     (_wx * 0.52, 0.38), (_wx * 0.18, 0.18)],
                    _md, _dk2)
        # Wing highlight edge
        pygame.draw.line(s, _lt,
                        (int(cx + _wx * 0.14 * r), int(cy)),
                        (int(cx + _wx * 0.68 * r), int(cy + 0.32 * r)), 1)
        # Wing-tip weapon mount (tier 2+)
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
        # Main wing surface
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.14, -0.12), (_wx * 0.88, 0.12),
                     (_wx * 0.84, 0.3), (_wx * 0.55, 0.44),
                     (_wx * 0.16, 0.28)],
                    _shade(base, 0.4), _dk)
        # Wing inner panel
        _hull_layer(s, cx, cy, r,
                    [(_wx * 0.2, -0.04), (_wx * 0.68, 0.14),
                     (_wx * 0.62, 0.28), (_wx * 0.22, 0.2)],
                    _md, _dk2)
        # Wing highlight edge
        pygame.draw.line(s, _hi,
                        (int(cx + _wx * 0.16 * r), int(cy - 0.08 * r)),
                        (int(cx + _wx * 0.82 * r), int(cy + 0.14 * r)), 1)
        # Under-wing weapon pylon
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
    # Scope tip glow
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
    # Turret barrel (pointing up)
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
        # Bomb indicator light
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
    # Fuse glow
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
        # Armor plate detail line
        pygame.draw.line(s, _dk2,
                        (int(cx + _sx * 0.46 * r), int(cy - 0.06 * r)),
                        (int(cx + _sx * 0.46 * r), int(cy + 0.22 * r)), 1)
        # Side cannon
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
    # Nose cannon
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
