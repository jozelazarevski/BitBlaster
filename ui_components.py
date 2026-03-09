"""
ui_components.py
Bit Blaster 2.0 — Shared UI drawing components.
All functions are stateless and take (surface, position, data) args.

Usage:
    from ui_components import draw_resource_bar, draw_screen_header, draw_footer
"""

import pygame
from ui_theme import CLR, FONT, Layout, UI, draw_panel, draw_bar, draw_badge, draw_section_label, draw_pip_bar


# ─────────────────────────────────────────────
# RESOURCE BAR (top of every menu screen)
# ─────────────────────────────────────────────

def draw_resource_bar(surf, save_data):
    """Draw the 47px resource strip across the top of the screen."""
    bar_r = pygame.Rect(0, 0, Layout.W, Layout.RES_BAR_H)
    pygame.draw.rect(surf, CLR.mix(CLR.BG, 0.97), bar_r)
    pygame.draw.line(surf, CLR.BORDER, (0, Layout.RES_BAR_H - 1),
                     (Layout.W, Layout.RES_BAR_H - 1), 1)

    # Resource mapping from save_data keys to display
    _res_map = {
        'credits': save_data.get('credits', 0),
        'scraps': save_data.get('scraps', 0),
        'cores': save_data.get('data_cores', 0),
        'neutro': save_data.get('celestial_inventory', {}).get('Neutronium', 0),
        'plasma': save_data.get('celestial_inventory', {}).get('Plasma Shard', 0),
        'void': save_data.get('celestial_inventory', {}).get('Void Dust', 0),
        'cryo': save_data.get('celestial_inventory', {}).get('Cryo Core', 0),
        'solar': save_data.get('celestial_inventory', {}).get('Solar Ember', 0),
    }

    x = Layout.MARGIN
    for key, color, label in UI.RESOURCE_ORDER:
        val = _res_map.get(key, 0)
        if val == 0 and key not in ('credits', 'scraps', 'cores'):
            continue  # hide zero celestial materials

        # Colored dot
        dot_y = Layout.RES_BAR_H // 2
        pygame.draw.circle(surf, color, (x + 6, dot_y), 5)

        # Label
        lbl_s = FONT.BODY_MICRO.render(label, True, CLR.DIM)
        surf.blit(lbl_s, (x + 16, dot_y - lbl_s.get_height() // 2))

        # Value
        val_s = FONT.TITLE_XS.render(f'{val:,}', True, CLR.TEXT)
        surf.blit(val_s, (x + 16 + lbl_s.get_width() + 6, dot_y - val_s.get_height() // 2))

        x += 16 + lbl_s.get_width() + 6 + val_s.get_width() + Layout.PAD + 10


# ─────────────────────────────────────────────
# SCREEN HEADER (title + optional tabs)
# ─────────────────────────────────────────────

def draw_screen_header(surf, title, accent_color, tabs=None, active_tab=0):
    """Draw the header bar below the resource bar."""
    hdr_y = Layout.RES_BAR_H
    hdr_r = pygame.Rect(0, hdr_y, Layout.W, Layout.HDR_H)
    pygame.draw.rect(surf, CLR.mix(accent_color, 0.04), hdr_r)
    pygame.draw.line(surf, CLR.BORDER, (0, hdr_y + Layout.HDR_H - 1),
                     (Layout.W, hdr_y + Layout.HDR_H - 1), 1)

    # Title
    ts = FONT.TITLE_LG.render(title, True, accent_color)
    surf.blit(ts, (Layout.MARGIN, hdr_y + (Layout.HDR_H - ts.get_height()) // 2))

    # Tabs (if provided) — right-aligned for guaranteed visibility
    if tabs:
        # Pre-measure total tabs width to right-align
        _tab_widths = []
        for tab_name, _ in tabs:
            _tw = FONT.TITLE_XS.size(tab_name)[0]
            _tab_widths.append(_tw)
        _total_tabs_w = sum(_tab_widths) + Layout.PAD * 2 * (len(tabs) - 1) if len(tabs) > 1 else _tab_widths[0]
        tab_x = Layout.W - Layout.MARGIN - _total_tabs_w
        # Ensure tabs don't overlap title
        _min_tab_x = Layout.MARGIN + ts.get_width() + Layout.PAD * 2
        if tab_x < _min_tab_x:
            tab_x = _min_tab_x
        for i, (tab_name, tab_color) in enumerate(tabs):
            is_active = (i == active_tab)
            tc = tab_color if is_active else CLR.mix(tab_color, 0.55)
            tab_s = FONT.TITLE_XS.render(tab_name, True, tc)
            tx = tab_x
            ty = hdr_y + (Layout.HDR_H - tab_s.get_height()) // 2
            surf.blit(tab_s, (tx, ty))

            if is_active:
                # Underline
                ul_y = hdr_y + Layout.HDR_H - 3
                pygame.draw.rect(surf, tab_color,
                                 pygame.Rect(tx, ul_y, tab_s.get_width(), 3))
            tab_x += _tab_widths[i] + Layout.PAD * 2


def compute_header_tab_rects(title, tabs):
    """Compute click rects for header tabs, matching draw_screen_header positions.

    Returns dict of {tab_index: pygame.Rect}.
    """
    hdr_y = Layout.RES_BAR_H
    _title_w = FONT.TITLE_LG.size(title)[0]
    _tab_widths = []
    for tab_name, _ in tabs:
        _tw = FONT.TITLE_XS.size(tab_name)[0]
        _tab_widths.append(_tw)
    _total_tabs_w = sum(_tab_widths) + Layout.PAD * 2 * (len(tabs) - 1) if len(tabs) > 1 else _tab_widths[0]
    tab_x = Layout.W - Layout.MARGIN - _total_tabs_w
    _min_tab_x = Layout.MARGIN + _title_w + Layout.PAD * 2
    if tab_x < _min_tab_x:
        tab_x = _min_tab_x
    rects = {}
    for i in range(len(tabs)):
        rects[i] = pygame.Rect(tab_x, hdr_y, _tab_widths[i] + Layout.PAD, Layout.HDR_H)
        tab_x += _tab_widths[i] + Layout.PAD * 2
    return rects


# ─────────────────────────────────────────────
# FOOTER (keyboard hints)
# ─────────────────────────────────────────────

def draw_footer(surf, hints):
    """
    Draw bottom footer with key hints.
    hints: list of (key_text, action_text) tuples.
    Returns: list of (key_text, action_text, rect) for click detection.
    """
    foot_y = Layout.H - Layout.FOOTER_H
    foot_r = pygame.Rect(0, foot_y, Layout.W, Layout.FOOTER_H)
    pygame.draw.rect(surf, CLR.mix(CLR.BG, 0.97), foot_r)
    pygame.draw.line(surf, CLR.BORDER, (0, foot_y), (Layout.W, foot_y), 1)

    click_rects = []
    x = Layout.MARGIN
    cy = foot_y + Layout.FOOTER_H // 2
    for key_text, action_text in hints:
        _start_x = x
        # Key badge
        ks = FONT.BODY_MICRO.render(key_text, True, CLR.DIM)
        kw = ks.get_width() + 14
        kh = ks.get_height() + 6
        kr = pygame.Rect(x, cy - kh // 2, kw, kh)
        pygame.draw.rect(surf, CLR.mix(CLR.BG, 0.06), kr, border_radius=3)
        pygame.draw.rect(surf, CLR.BORDER, kr, 1, border_radius=3)
        surf.blit(ks, (x + 7, cy - ks.get_height() // 2))

        # Action label
        _as = FONT.BODY_MICRO.render(action_text, True, CLR.DIM)
        surf.blit(_as, (x + kw + 6, cy - _as.get_height() // 2))

        _total_w = kw + 6 + _as.get_width()
        click_rects.append((key_text, action_text, pygame.Rect(_start_x, foot_y, _total_w + Layout.PAD, Layout.FOOTER_H)))
        x += _total_w + Layout.PAD + 8
    return click_rects


# ─────────────────────────────────────────────
# LIST ITEM (left-accent row for scrollable lists)
# ─────────────────────────────────────────────

def draw_list_item(surf, rect, name, color, selected,
                   font=None, locked=False, badge_text=None, badge_color=None,
                   sub_text=None):
    """
    Draw a single list item row with left accent bar.
    Returns the rect for hit testing.
    """
    if font is None:
        font = FONT.BODY_MD

    is_sel = selected
    # Row background
    bg = CLR.mix(color, 0.06) if is_sel else CLR.PANEL2
    pygame.draw.rect(surf, bg, rect)
    pygame.draw.line(surf, CLR.BORDER2, rect.bottomleft, rect.bottomright, 1)

    # Left accent bar (3px wide at 800, 7px at 1920)
    bar_alpha = 1.0 if is_sel else 0.4
    bar_c = tuple(max(0, min(255, int(c * bar_alpha))) for c in color[:3])
    pygame.draw.rect(surf, bar_c,
                     pygame.Rect(rect.x, rect.y, 7, rect.h))

    # Name text
    nc = color if is_sel else CLR.TEXT
    if locked:
        nc = CLR.DIM
    ns = font.render(name, True, nc)
    surf.blit(ns, (rect.x + 22, rect.y + (rect.h - ns.get_height()) // 2))

    # Sub text (below name)
    if sub_text:
        ss = FONT.BODY_MICRO.render(sub_text, True, CLR.DIM)
        surf.blit(ss, (rect.x + 22, rect.y + rect.h - ss.get_height() - 6))

    # Badge (right side)
    if badge_text:
        bc = badge_color if badge_color else color
        draw_badge(surf, badge_text, FONT.BODY_MICRO, bc, bc,
                   rect.right - FONT.BODY_MICRO.size(badge_text)[0] - 36,
                   rect.y + (rect.h - FONT.BODY_MICRO.get_height() - 8) // 2)

    return rect


# ─────────────────────────────────────────────
# SCROLLABLE LIST (generic wrapper)
# ─────────────────────────────────────────────

def draw_scrollable_list(surf, panel_rect, item_count, selected_idx,
                          scroll_offset, item_h, draw_item_fn):
    """
    Generic scrollable list with clipping and scroll indicator.

    draw_item_fn(surf, item_rect, index, is_selected) is called for each visible item.
    Returns nothing.
    """
    old_clip = surf.get_clip()
    surf.set_clip(panel_rect)

    visible_count = panel_rect.h // item_h
    for i in range(item_count):
        iy = panel_rect.y + (i - scroll_offset) * item_h
        if iy + item_h < panel_rect.y:
            continue
        if iy > panel_rect.bottom:
            break
        item_rect = pygame.Rect(panel_rect.x, iy, panel_rect.w, item_h)
        draw_item_fn(surf, item_rect, i, i == selected_idx)

    surf.set_clip(old_clip)

    # Scroll indicator
    if item_count > visible_count and item_count > 0:
        track_h = panel_rect.h
        thumb_h = max(30, int(track_h * visible_count / item_count))
        thumb_y = panel_rect.y + int((track_h - thumb_h) * scroll_offset / max(1, item_count - visible_count))
        track_x = panel_rect.right - 5
        # Track
        pygame.draw.rect(surf, CLR.BORDER2,
                         pygame.Rect(track_x, panel_rect.y, 4, track_h), border_radius=2)
        # Thumb
        pygame.draw.rect(surf, CLR.DIM,
                         pygame.Rect(track_x, thumb_y, 4, thumb_h), border_radius=2)


# ─────────────────────────────────────────────
# MENU ITEM (for main menu styled buttons)
# ─────────────────────────────────────────────

def draw_menu_item(surf, rect, text, color, selected, font=None):
    """Draw a main menu button-style item."""
    if font is None:
        font = FONT.TITLE_SM

    if selected:
        # Selected glow background
        bg = CLR.mix(color, 0.08)
        pygame.draw.rect(surf, bg, rect, border_radius=4)
        pygame.draw.rect(surf, CLR.mix(color, 0.3), rect, 1, border_radius=4)
        # Left accent
        pygame.draw.rect(surf, color,
                         pygame.Rect(rect.x, rect.y + 4, 5, rect.h - 8),
                         border_radius=2)
        # Arrow indicator
        arrow_s = font.render('>', True, color)
        surf.blit(arrow_s, (rect.x + 16, rect.y + (rect.h - arrow_s.get_height()) // 2))
        # Text
        ts = font.render(text, True, color)
        surf.blit(ts, (rect.x + 40, rect.y + (rect.h - ts.get_height()) // 2))
    else:
        # Unselected
        ts = font.render(text, True, CLR.TEXT)
        surf.blit(ts, (rect.x + 40, rect.y + (rect.h - ts.get_height()) // 2))


# ─────────────────────────────────────────────
# STAT ROW (label + value on one line)
# ─────────────────────────────────────────────

def draw_stat_row(surf, x, y, w, label, value, label_color=None, value_color=None,
                  label_font=None, value_font=None):
    """Draw a label on left, value on right. Returns y of next line."""
    if label_color is None:
        label_color = CLR.DIM
    if value_color is None:
        value_color = CLR.TEXT
    if label_font is None:
        label_font = FONT.BODY_MICRO
    if value_font is None:
        value_font = FONT.TITLE_XS

    ls = label_font.render(label, True, label_color)
    surf.blit(ls, (x, y))
    vs = value_font.render(str(value), True, value_color)
    surf.blit(vs, (x + w - vs.get_width(), y))
    return y + max(ls.get_height(), vs.get_height()) + Layout.MICRO


# ─────────────────────────────────────────────
# BUTTON (for overlay action buttons)
# ─────────────────────────────────────────────

def draw_button(surf, rect, key_text, label, color):
    """Draw a button with key badge and label."""
    bg = CLR.mix(color, 0.08)
    pygame.draw.rect(surf, bg, rect)

    # Key badge
    ks = FONT.BODY_MICRO.render(key_text, True, CLR.DIM)
    kw = ks.get_width() + 14
    kh = ks.get_height() + 8
    kr = pygame.Rect(rect.x + 28, rect.centery - kh // 2, kw, kh)
    pygame.draw.rect(surf, CLR.mix(CLR.BG, 0.06), kr, border_radius=3)
    pygame.draw.rect(surf, CLR.BORDER, kr, 1, border_radius=3)
    surf.blit(ks, (kr.x + 7, kr.y + 4))

    # Label
    ls = FONT.TITLE_XS.render(label, True, color)
    surf.blit(ls, (kr.right + 16, rect.centery - ls.get_height() // 2))
