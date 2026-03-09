import pygame
import math
from settings import *
from fonts import get_font


class Layout:
    """Proportional layout calculator — all positions derived from WIDTH/HEIGHT."""

    def __init__(self, w, h):
        self.W, self.H = w, h

    @property
    def margin(self):
        return int(self.W * 0.026)

    @property
    def pad(self):
        return int(self.W * 0.012)

    @property
    def content_x(self):
        return self.margin

    @property
    def content_y(self):
        return int(self.H * 0.065)

    @property
    def content_w(self):
        return self.W - 2 * self.margin

    @property
    def content_h(self):
        return self.H - self.content_y - int(self.H * 0.055)

    @property
    def footer_y(self):
        return self.H - int(self.H * 0.045)

    def split_2col(self, left_ratio=0.38):
        """Split content area into two columns. Returns (lx, lw, rx, rw)."""
        gap = self.pad
        lx = self.content_x
        lw = int(self.content_w * left_ratio)
        rx = lx + lw + gap
        rw = self.content_w - lw - gap
        return lx, lw, rx, rw

    def split_3col(self, ratios=(0.22, 0.35, 0.43)):
        """Split content area into three columns. Returns [(x, w), ...]."""
        gap = self.pad
        total_gaps = gap * (len(ratios) - 1)
        usable = self.content_w - total_gaps
        cols = []
        cx = self.content_x
        for i, r in enumerate(ratios):
            cw = int(usable * r)
            cols.append((cx, cw))
            cx += cw + gap
        return cols

    def row_height(self, count, area_h, min_h=36, max_h=72):
        """Calculate adaptive row height for a given number of items."""
        if count <= 0:
            return max_h
        h = area_h // count
        return max(min_h, min(max_h, h))

    def visible_rows(self, row_h, area_h):
        """How many rows fit in the area."""
        return max(1, area_h // max(row_h, 1))

    def centered_panel(self, w_ratio, h_ratio):
        """Return (x, y, w, h) for a centered overlay panel."""
        w = int(self.W * w_ratio)
        h = int(self.H * h_ratio)
        x = (self.W - w) // 2
        y = (self.H - h) // 2
        return x, y, w, h


class UIRenderer:
    def __init__(self, screen):
        self.screen = screen
        self.layout = Layout(WIDTH, HEIGHT)
        # Cached fonts
        self.font_title = get_font(FONT_TITLE)
        self.font_header = get_font(FONT_HEADER)
        self.font_body = get_font(FONT_BODY)
        self.font_small = get_font(FONT_SMALL)
        self.font_tiny = get_font(FONT_TINY)
        self.font_micro = get_font(FONT_MICRO)
        # Legacy aliases for compatibility
        self.font_main = self.font_body
        self.font_hint = self.font_small
        self.font_10 = self.font_micro
        self.font_12 = self.font_tiny
        self.font_14 = self.font_small
        self.font_18 = self.font_body
        # Vignette overlay (replaces scanlines)
        self._vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._build_vignette()
        # Pre-cached footer divider gradient
        self._footer_divider = self._build_footer_divider()

    def _build_vignette(self):
        """Build edge vignette + subtle scanline overlay for CRT depth."""
        w, h = WIDTH, HEIGHT
        self._vignette.fill((0, 0, 0, 0))
        # Edge darkening — gradient from edges inward
        edge = 80
        for i in range(edge):
            a = int((1 - i / edge) ** 1.5 * 22)
            if a <= 0:
                continue
            # Top
            pygame.draw.line(self._vignette, (0, 0, 0, a), (0, i), (w, i))
            # Bottom
            pygame.draw.line(self._vignette, (0, 0, 0, a), (0, h - 1 - i), (w, h - 1 - i))
            # Left
            pygame.draw.line(self._vignette, (0, 0, 0, a), (i, 0), (i, h))
            # Right
            pygame.draw.line(self._vignette, (0, 0, 0, a), (w - 1 - i, 0), (w - 1 - i, h))
        # Subtle scanlines (every 3rd line, very faint)
        for sy in range(0, h, 3):
            pygame.draw.line(self._vignette, (0, 0, 0, 6), (0, sy), (w, sy))

    # =======================================================
    #  CORE DRAWING — Panels, Cards, Backgrounds
    # =======================================================

    def draw_panel(self, x, y, w, h, title="", accent=None, alpha=220, border_w=1, radius=8):
        """Rounded-rect panel with inner gradient and accent border."""
        if accent is None:
            accent = UI_BORDER
        # Background with subtle top-to-bottom gradient
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, CLR_PANEL_BG + (alpha,), (0, 0, w, h), 0, radius)
        # Inner top highlight — very faint lighter strip for depth
        hl = pygame.Surface((w - 4, min(40, h // 4)), pygame.SRCALPHA)
        hl.fill((255, 255, 255, 6))
        panel.blit(hl, (2, 2))
        # Inner bottom shadow
        sh = pygame.Surface((w - 4, min(20, h // 6)), pygame.SRCALPHA)
        sh.fill((0, 0, 0, 12))
        panel.blit(sh, (2, h - min(20, h // 6) - 2))
        self.screen.blit(panel, (x, y))
        # Border
        dim_border = (accent[0] // 2, accent[1] // 2, accent[2] // 2)
        pygame.draw.rect(self.screen, dim_border, (x, y, w, h), border_w, radius)
        # Top accent line (brighter)
        pygame.draw.rect(self.screen, accent, (x + 8, y, w - 16, 2), 0, 1)
        if title:
            tf = self.font_body
            if tf.size(title)[0] > w - 32:
                tf = self.font_small if self.font_small.size(title)[0] <= w - 32 else self.font_tiny
            ts = tf.render(title, True, accent)
            self.screen.blit(ts, (x + 16, y + 10))

    # Backward compatibility alias
    def draw_sci_fi_panel(self, x, y, w, h, title=""):
        self.draw_panel(x, y, w, h, title)

    def draw_card(self, x, y, w, h, accent=None):
        """Rounded card for detail panels with inner shadow."""
        if accent is None:
            accent = UI_BORDER
        # Background
        card = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(card, CLR_PANEL_BG + (240,), (0, 0, w, h), 0, 6)
        # Inner top highlight
        hl = pygame.Surface((w - 4, min(24, h // 5)), pygame.SRCALPHA)
        hl.fill((255, 255, 255, 5))
        card.blit(hl, (2, 2))
        self.screen.blit(card, (x, y))
        # Border (dim)
        dim = (accent[0] // 2, accent[1] // 2, accent[2] // 2)
        pygame.draw.rect(self.screen, dim, (x, y, w, h), 1, 6)
        # Top accent stripe
        pygame.draw.rect(self.screen, accent, (x + 4, y, w - 8, 2), 0, 1)

    # =======================================================
    #  TEXT HELPERS
    # =======================================================

    def draw_text_shadow(self, text, font, color, x, y):
        shadow = font.render(text, True, (0, 0, 0))
        self.screen.blit(shadow, (x + 1, y + 1))
        main_text = font.render(text, True, color)
        self.screen.blit(main_text, (x, y))

    def wrap_text(self, font, text, max_width_px):
        """Pixel-accurate word wrapping. Returns list of strings."""
        words = text.split()
        if not words:
            return [""]
        lines = []
        current = ""
        for word in words:
            test = current + " " + word if current else word
            if font.size(test)[0] > max_width_px:
                if current:
                    lines.append(current)
                current = word
            else:
                current = test
        if current:
            lines.append(current)
        return lines if lines else [""]

    def truncate_text(self, font, text, max_width_px, suffix="..."):
        """Truncate text with suffix if it exceeds max_width_px."""
        if font.size(text)[0] <= max_width_px:
            return text
        suffix_w = font.size(suffix)[0]
        for i in range(len(text), 0, -1):
            if font.size(text[:i])[0] + suffix_w <= max_width_px:
                return text[:i] + suffix
        return suffix

    # =======================================================
    #  ANIMATION UTILITIES
    # =======================================================

    @staticmethod
    def pulse(t, speed=2, lo=0.6, hi=1.0):
        """Smooth oscillating value between lo and hi. t = time, speed = cycles/sec."""
        return lo + (hi - lo) * (0.5 + 0.5 * math.sin(t * speed))

    # =======================================================
    #  STANDARDIZED SCREEN ELEMENTS
    # =======================================================

    def draw_title_bar(self, title, subtitle=None, accent=None, save_data=None):
        """Draw standardized screen title at top with resource bar. Returns y below title."""
        if accent is None:
            accent = UI_ACCENT
        L = self.layout
        screen = self.screen
        x, y = L.content_x, L.margin // 2
        # Title with subtle text shadow
        shadow = self.font_header.render(title, True, (0, 0, 0))
        screen.blit(shadow, (x + 1, y + 1))
        ts = self.font_header.render(title, True, accent)
        screen.blit(ts, (x, y))
        # Small accent dot before title
        pygame.draw.circle(screen, accent, (x - 10, y + ts.get_height() // 2), 3)
        # Resource bar (right-aligned on title line)
        if save_data is not None:
            self._draw_resource_bar(save_data, x + L.content_w, y, self.font_tiny)
        ny = y + ts.get_height() + 4
        # Subtitle
        if subtitle:
            ss = self.font_tiny.render(subtitle, True, TEXT_SECONDARY)
            screen.blit(ss, (x, ny))
            ny += ss.get_height() + 4
        # Gradient divider (re-use cached if matches width, else simple line)
        dim = (accent[0] // 3, accent[1] // 3, accent[2] // 3)
        pygame.draw.line(screen, dim, (x, ny), (x + L.content_w, ny), 1)
        # Bright accent segment on left
        pygame.draw.line(screen, accent, (x, ny), (x + 60, ny), 2)
        return ny + 6

    def _draw_resource_bar(self, sd, right_x, y, font):
        """Draw resource icons with labels, right-aligned at (right_x, y)."""
        screen = self.screen
        # Build resource list: (color, shape, value, label)
        resources = []
        # Core currencies — always shown
        resources.append(((255, 220, 80), "coin", sd.get("credits", 0), "Credits"))
        resources.append((SCRAP_COLOR, "hex", sd.get("scraps", 0), "Scraps"))
        resources.append((DATA_CORE_COLOR, "diamond", sd.get("data_cores", 0), "Cores"))
        # Lost elements (if any)
        le = sd.get("lost_elements", 0)
        if le > 0:
            resources.append(((180, 255, 100), "star", le, "Elements"))
        # Celestial materials (if any)
        inv = sd.get("celestial_inventory", {})
        for mname, mdata in CELESTIAL_MATERIALS.items():
            qty = inv.get(mname, 0)
            if qty > 0:
                # Use first word for 2-word names (Plasma Shard -> Plasma)
                short_name = mname.split()[0]
                resources.append((mdata["color"], "gem", qty, short_name))
        # Draw right-to-left (stop if we'd overlap with title area)
        rx = right_x
        ir = 5  # icon radius
        vy = y + 4  # vertical align
        lbl_font = self.font_micro  # smaller font for labels
        item_gap = 14
        min_x = self.layout.content_x + 200
        for color, shape, value, label in reversed(resources):
            if rx < min_x:
                break
            # Value number
            val_s = font.render(str(value), True, color)
            rx -= val_s.get_width()
            screen.blit(val_s, (rx, vy))
            rx -= 2
            # Label (dimmer, smaller font)
            dim = (max(0, color[0] - 60), max(0, color[1] - 60), max(0, color[2] - 60))
            lbl_s = lbl_font.render(label, True, dim)
            lbl_y = vy + (font.get_height() - lbl_font.get_height()) // 2
            rx -= lbl_s.get_width()
            screen.blit(lbl_s, (rx, lbl_y))
            rx -= ir * 2 + 2
            # Icon
            cx = rx + ir
            cy = vy + font.get_height() // 2
            bright = (min(255, color[0] + 60), min(255, color[1] + 60), min(255, color[2] + 60))
            self._draw_res_icon(screen, cx, cy, ir, shape, color, bright)
            rx -= item_gap

    @staticmethod
    def _draw_res_icon(screen, cx, cy, r, shape, color, bright):
        """Draw a small resource icon shape."""
        if shape == "coin":
            pygame.draw.circle(screen, color, (cx, cy), r)
            pygame.draw.circle(screen, bright, (cx, cy), r - 2)
            pygame.draw.circle(screen, color, (cx, cy), r, 1)
        elif shape == "hex":
            pts = [(cx + int(r * math.cos(math.radians(60 * i - 30))),
                    cy + int(r * math.sin(math.radians(60 * i - 30)))) for i in range(6)]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, bright, pts, 1)
        elif shape == "diamond":
            pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, bright, pts, 1)
        elif shape == "star":
            for a in range(5):
                ang = math.radians(a * 72 - 90)
                sx = cx + int(r * math.cos(ang))
                sy = cy + int(r * math.sin(ang))
                pygame.draw.line(screen, color, (cx, cy), (sx, sy), 2)
            pygame.draw.circle(screen, bright, (cx, cy), 2)
        elif shape == "gem":
            pts = [(cx, cy - r), (cx + r - 1, cy), (cx, cy + r), (cx - r + 1, cy)]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.circle(screen, bright, (cx, cy), 2)

    def draw_tab_bar(self, tabs, active_idx, x, y, w):
        """Draw a row of tabs with active indicator. Returns y below tabs."""
        n = len(tabs)
        gap = 4
        tab_w = (w - gap * (n - 1)) // n
        tab_h = 30
        # Background bar
        bar_s = pygame.Surface((w, tab_h), pygame.SRCALPHA)
        bar_s.fill((10, 12, 20, 160))
        self.screen.blit(bar_s, (x, y))
        for i, (label, color) in enumerate(tabs):
            tx = x + i * (tab_w + gap)
            is_active = i == active_idx
            tab_font = self.font_tiny if self.font_tiny.size(label)[0] <= tab_w - 12 else self.font_micro
            if is_active:
                # Active: filled with gradient
                act_s = pygame.Surface((tab_w, tab_h), pygame.SRCALPHA)
                pygame.draw.rect(act_s, color + (200,), (0, 0, tab_w, tab_h), 0, 4)
                # Lighter top half
                bright = (min(255, color[0] + 40), min(255, color[1] + 40), min(255, color[2] + 40))
                hl = pygame.Surface((tab_w - 2, tab_h // 2), pygame.SRCALPHA)
                hl.fill(bright + (30,))
                act_s.blit(hl, (1, 1))
                self.screen.blit(act_s, (tx, y))
                ts = tab_font.render(label, True, (0, 0, 0))
                # Bottom accent indicator
                pygame.draw.rect(self.screen, (255, 255, 255), (tx + 6, y + tab_h - 3, tab_w - 12, 2), 0, 1)
            else:
                # Inactive: outlined
                dim = (color[0] // 5, color[1] // 5, color[2] // 5)
                pygame.draw.rect(self.screen, dim, (tx, y, tab_w, tab_h), 0, 4)
                pygame.draw.rect(self.screen, (color[0] // 2, color[1] // 2, color[2] // 2),
                                 (tx, y, tab_w, tab_h), 1, 4)
                ts = tab_font.render(label, True, color)
            self.screen.blit(ts, (tx + (tab_w - ts.get_width()) // 2, y + (tab_h - ts.get_height()) // 2))
        return y + tab_h + 4

    def _build_footer_divider(self):
        """Pre-build footer gradient divider surface for performance."""
        L = self.layout
        surf = pygame.Surface((L.content_w, 2), pygame.SRCALPHA)
        mid = L.content_w // 2
        for i in range(L.content_w):
            dist = abs(i - mid)
            fade = max(0.0, 1.0 - (dist / (L.content_w * 0.55)))
            a = int(fade * 100)
            if a > 0:
                surf.set_at((i, 0), (UI_ACCENT[0], UI_ACCENT[1], UI_ACCENT[2], a))
                surf.set_at((i, 1), (UI_ACCENT[0], UI_ACCENT[1], UI_ACCENT[2], a // 3))
        return surf

    def draw_footer_bar(self, text, font=None):
        """Draw standardized footer with key hints."""
        if font is None:
            font = self.font_tiny
        L = self.layout
        fy = L.footer_y
        # Gradient divider (pre-cached)
        self.screen.blit(self._footer_divider, (L.content_x, fy))
        # Background
        bg = pygame.Surface((L.content_w, 30), pygame.SRCALPHA)
        bg.fill((8, 10, 18, 200))
        self.screen.blit(bg, (L.content_x, fy + 2))
        # Text
        if font.size(text)[0] > L.content_w - 24:
            font = self.font_tiny if self.font_tiny.size(text)[0] <= L.content_w - 24 else self.font_micro
        self.screen.blit(font.render(text, True, TEXT_HINT), (L.content_x + 12, fy + 8))

    def draw_resource_bar(self, x, y, resources, max_width=None):
        """Draw resource display. resources = [(label, value, color), ...]"""
        f = self.font_small
        if max_width is None:
            max_width = WIDTH - x - 10
        cx = x
        for label, value, color in resources:
            txt = f"{label}: {value}"
            remaining = max_width - (cx - x)
            if remaining < 40:
                break
            rf = f
            if rf.size(txt)[0] > remaining:
                rf = self.font_tiny if self.font_tiny.size(txt)[0] <= remaining else self.font_micro
            ts = rf.render(txt, True, color)
            self.screen.blit(ts, (cx, y))
            cx += ts.get_width() + 24

    # =======================================================
    #  LIST & DETAIL COMPONENTS
    # =======================================================

    def calc_split_layout(self, list_w, top_y, list_x=None):
        """Calculate standard left-list + right-detail panel dimensions."""
        L = self.layout
        if list_x is None:
            list_x = L.content_x
        dp_x = list_x + list_w + L.pad
        dp_w = L.content_x + L.content_w - dp_x
        return {
            "list_x": list_x, "list_y": top_y, "list_w": list_w,
            "dp_x": dp_x, "dp_y": top_y, "dp_w": dp_w,
            "dp_h": L.footer_y - top_y - 8
        }

    def draw_list_row(self, x, y, w, h, name, font, name_color,
                      selected=False, desc=None, desc_font=None,
                      badge_text=None, badge_color=None, badge_text_color=None,
                      left_bar_color=None, right_text=None, right_color=None):
        """Draw a standard list row with hover glow. Returns the row rect."""
        screen = self.screen
        # Row background with alpha
        row_s = pygame.Surface((w, h), pygame.SRCALPHA)
        if selected:
            # Selection: tinted glow
            glow_c = (name_color[0] // 6, name_color[1] // 6, name_color[2] // 6)
            pygame.draw.rect(row_s, glow_c + (200,), (0, 0, w, h), 0, 4)
        else:
            pygame.draw.rect(row_s, CLR_ROW_BG + (200,), (0, 0, w, h), 0, 4)
        screen.blit(row_s, (x, y))
        # Left accent bar
        text_x = x + 10
        bar_col = name_color if selected else left_bar_color
        if bar_col:
            pygame.draw.rect(screen, bar_col, (x, y + 2, 3, h - 4), 0, 1)
            text_x = x + 12
        # Badge (right side) — dark transparent fill, colored border, rounded square
        badge_w = 0
        if badge_text and badge_color:
            b_font = desc_font or get_font(FONT_TINY)
            btc = badge_text_color or badge_color
            bs = b_font.render(badge_text, True, btc)
            badge_w = bs.get_width() + 16
            badge_h = bs.get_height() + 8
            bx = x + w - badge_w - 8
            by = y + (h - badge_h) // 2
            badge_s = pygame.Surface((badge_w, badge_h), pygame.SRCALPHA)
            dim = (badge_color[0] // 5, badge_color[1] // 5, badge_color[2] // 5)
            pygame.draw.rect(badge_s, dim + (180,), (0, 0, badge_w, badge_h), 0, 5)
            border_col = (badge_color[0] // 2, badge_color[1] // 2, badge_color[2] // 2)
            pygame.draw.rect(badge_s, border_col + (200,), (0, 0, badge_w, badge_h), 1, 5)
            screen.blit(badge_s, (bx, by))
            screen.blit(bs, (bx + 8, by + 4))
        # Name — use smaller font if needed
        name_max_w = w - (text_x - x) - badge_w - 20
        nf = font
        if nf.size(name)[0] > name_max_w:
            for _fsz in (FONT_SMALL, FONT_TINY, FONT_MICRO):
                nf = get_font(_fsz)
                if nf.size(name)[0] <= name_max_w:
                    break
        screen.blit(nf.render(name, True, name_color), (text_x, y + 4))
        # Description — use smaller font if needed
        if desc and desc_font and h >= 38:
            desc_max_w = w - (text_x - x) - 16
            df = desc_font
            if df.size(desc)[0] > desc_max_w:
                for _fsz in (FONT_TINY, FONT_MICRO):
                    df = get_font(_fsz)
                    if df.size(desc)[0] <= desc_max_w:
                        break
            screen.blit(df.render(desc, True, TEXT_SECONDARY), (text_x, y + font.get_height() + 4))
        # Right text
        if right_text and right_color:
            rf = desc_font or get_font(FONT_TINY)
            if rf.size(right_text)[0] > w // 3:
                rf = get_font(FONT_MICRO)
            rs = rf.render(right_text, True, right_color)
            screen.blit(rs, (x + w - rs.get_width() - 10, y + 4))
        # Border
        if selected:
            pygame.draw.rect(screen, name_color, (x, y, w, h), 1, 4)
        else:
            pygame.draw.rect(screen, (CLR_DIVIDER[0] // 2, CLR_DIVIDER[1] // 2, CLR_DIVIDER[2] // 2),
                             (x, y, w, h), 1, 4)
        return (x, y, w, h)

    def draw_detail_header(self, x, y, w, name, color, font,
                           status_text=None, status_color=None):
        """Draw detail panel header with accent gradient. Returns ry (next Y)."""
        screen = self.screen
        # Accent strip: full-width bright + faded overlay
        pygame.draw.rect(screen, color, (x, y, w, 3), 0, 1)
        # Darken right 60% with overlay
        fade_w = int(w * 0.6)
        fade_s = pygame.Surface((fade_w, 3), pygame.SRCALPHA)
        fade_s.fill((0, 0, 0, 120))
        screen.blit(fade_s, (x + w - fade_w, y))
        # Name with shadow — use smaller font if needed instead of truncating
        max_name_w = w - 32
        if font.size(name)[0] > max_name_w:
            for fallback_sz in (FONT_SMALL, FONT_TINY, FONT_MICRO):
                font = get_font(fallback_sz)
                if font.size(name)[0] <= max_name_w:
                    break
        shadow = font.render(name, True, (0, 0, 0))
        screen.blit(shadow, (x + 17, y + 11))
        ns = font.render(name, True, color)
        screen.blit(ns, (x + 16, y + 10))
        ry = y + 10 + ns.get_height() + 6
        # Status badge
        if status_text and status_color:
            self.draw_badge(x + 16, ry, status_text, get_font(FONT_TINY), status_color)
            ry += 28
        return ry

    def draw_section(self, x, y, w, title, font, color=None):
        """Draw a section header with divider. Returns ry."""
        if color is None:
            color = CLR_DIVIDER
        screen = self.screen
        if font.size(title)[0] > w - 16:
            for _fsz in (FONT_TINY, FONT_MICRO):
                font = get_font(_fsz)
                if font.size(title)[0] <= w - 16:
                    break
        # Small accent dash before title
        line_y = y + font.get_height() // 2
        pygame.draw.line(screen, color, (x, line_y), (x + 6, line_y), 2)
        # Title text
        ts = font.render(title, True, TEXT_HINT)
        screen.blit(ts, (x + 10, y))
        # Extending line (fades)
        line_x = x + 10 + ts.get_width() + 6
        pygame.draw.line(screen, color, (line_x, line_y), (x + w, line_y), 1)
        return y + ts.get_height() + 6

    def draw_stat_row(self, x, y, w, label, value, color=None, font=None):
        """Draw a label:value pair. Returns row height used."""
        if font is None:
            font = self.font_small
        if color is None:
            color = TEXT_NORMAL
        val_str = str(value)
        # Try smaller fonts if either side overflows half width
        half_w = w // 2
        if font.size(label)[0] > half_w or font.size(val_str)[0] > half_w:
            for _fsz in (FONT_TINY, FONT_MICRO):
                font = get_font(_fsz)
                if font.size(label)[0] <= half_w and font.size(val_str)[0] <= half_w:
                    break
        ls = font.render(label, True, TEXT_HINT)
        vs = font.render(val_str, True, color)
        if ls.get_width() + vs.get_width() + 8 <= w:
            # Both fit on one line
            self.screen.blit(ls, (x, y))
            self.screen.blit(vs, (x + w - vs.get_width(), y))
            return font.get_height() + 4
        else:
            # Stack: label on top, value indented below
            self.screen.blit(ls, (x, y))
            self.screen.blit(vs, (x + 10, y + font.get_height() + 1))
            return (font.get_height() + 1) * 2 + 4

    # =======================================================
    #  BADGES & BUTTONS
    # =======================================================

    def draw_badge(self, x, y, text, font, bg_color, text_color=None):
        """Draw a rounded-square badge with transparent dark fill and colored border. Returns (width, height)."""
        if text_color is None:
            text_color = bg_color
        ts = font.render(text, True, text_color)
        bw = ts.get_width() + 16
        bh = ts.get_height() + 8
        rad = 5
        badge = pygame.Surface((bw, bh), pygame.SRCALPHA)
        # Dark transparent fill
        dim = (bg_color[0] // 5, bg_color[1] // 5, bg_color[2] // 5)
        pygame.draw.rect(badge, dim + (180,), (0, 0, bw, bh), 0, rad)
        # Colored border
        border_col = (bg_color[0] // 2, bg_color[1] // 2, bg_color[2] // 2)
        pygame.draw.rect(badge, border_col + (200,), (0, 0, bw, bh), 1, rad)
        self.screen.blit(badge, (x, y))
        self.screen.blit(ts, (x + 8, y + 4))
        return (bw, bh)

    def draw_action_button(self, x, y, w, text, color, font, enabled=True,
                           focused=False, hovered=False):
        """Draw action button with gradient fill and multiple states. Returns (x, y, w, h)."""
        if font.size(text)[0] > w - 24:
            for _fsz in (FONT_SMALL, FONT_TINY, FONT_MICRO):
                font = get_font(_fsz)
                if font.size(text)[0] <= w - 24:
                    break
        h = font.get_height() + 16
        r = 6
        btn = pygame.Surface((w, h), pygame.SRCALPHA)
        if not enabled:
            dim = (color[0] // 4, color[1] // 4, color[2] // 4)
            pygame.draw.rect(btn, dim + (200,), (0, 0, w, h), 0, r)
            pygame.draw.rect(self.screen, (50, 50, 60), (x, y, w, h), 1, r)
            self.screen.blit(btn, (x, y))
            ts = font.render(text, True, TEXT_DISABLED)
        elif hovered:
            tint = (min(255, color[0] // 3 + 15), min(255, color[1] // 3 + 20), min(255, color[2] // 3 + 30))
            pygame.draw.rect(btn, tint + (220,), (0, 0, w, h), 0, r)
            self.screen.blit(btn, (x, y))
            pygame.draw.rect(self.screen, color, (x, y, w, h), 2, r)
            ts = font.render(text, True, color)
        else:
            # Normal/focused: gradient fill
            pygame.draw.rect(btn, color + (230,), (0, 0, w, h), 0, r)
            # Top half lighter
            bright = (min(255, color[0] + 40), min(255, color[1] + 40), min(255, color[2] + 40))
            hl = pygame.Surface((w - 2, h // 2 - 1), pygame.SRCALPHA)
            hl.fill(bright + (40,))
            btn.blit(hl, (1, 1))
            # Bottom edge darker
            sh = pygame.Surface((w - 2, 4), pygame.SRCALPHA)
            sh.fill((0, 0, 0, 30))
            btn.blit(sh, (1, h - 5))
            self.screen.blit(btn, (x, y))
            if focused:
                pygame.draw.rect(self.screen, (255, 255, 255), (x - 1, y - 1, w + 2, h + 2), 2, r + 1)
            else:
                pygame.draw.rect(self.screen, color, (x, y, w, h), 1, r)
            ts = font.render(text, True, (0, 0, 0))
        self.screen.blit(ts, (x + (w - ts.get_width()) // 2, y + (h - ts.get_height()) // 2))
        return (x, y, w, h)

    def draw_key_hint(self, x, y, key, action, font=None):
        """Draw styled [KEY] Action hint. Returns width."""
        if font is None:
            font = self.font_tiny
        # Key badge
        ks = font.render(key, True, (0, 0, 0))
        kw = ks.get_width() + 10
        kh = font.get_height() + 4
        pygame.draw.rect(self.screen, UI_BORDER, (x, y, kw, kh), 0, 3)
        self.screen.blit(ks, (x + 5, y + 2))
        # Action text
        acts = font.render(f" {action}", True, TEXT_HINT)
        self.screen.blit(acts, (x + kw, y + 2))
        return kw + acts.get_width()

    # =======================================================
    #  BARS & PROGRESS
    # =======================================================

    def draw_progress_bar(self, x, y, w, h, pct, color, label=None, glow=False):
        """Progress bar with gradient fill. pct = 0.0 to 1.0."""
        pct = max(0, min(1, pct))
        r = min(4, h // 2)
        # Background
        pygame.draw.rect(self.screen, CLR_BAR_BG, (x, y, w, h), 0, r)
        # Fill
        fill_w = int(w * pct)
        if fill_w > 2:
            # Main fill
            pygame.draw.rect(self.screen, color, (x + 1, y + 1, fill_w - 2, h - 2), 0, r)
            # Bright top third (gradient effect)
            bright = (min(255, color[0] + 50), min(255, color[1] + 50), min(255, color[2] + 50))
            top_h = max(1, (h - 2) // 3)
            hl = pygame.Surface((fill_w - 2, top_h), pygame.SRCALPHA)
            hl.fill(bright + (60,))
            self.screen.blit(hl, (x + 1, y + 1))
            # Glow: subtle outer luminance
            if glow and fill_w > 4:
                glow_s = pygame.Surface((fill_w + 4, h + 4), pygame.SRCALPHA)
                pygame.draw.rect(glow_s, (*color[:3], 20), (0, 0, fill_w + 4, h + 4), 0, r + 2)
                self.screen.blit(glow_s, (x - 1, y - 1))
        # Border
        pygame.draw.rect(self.screen, CLR_DIVIDER, (x, y, w, h), 1, r)
        # Label
        if label:
            ls = self.font_micro.render(label, True, TEXT_BRIGHT if pct > 0.3 else TEXT_SECONDARY)
            self.screen.blit(ls, (x + (w - ls.get_width()) // 2, y + (h - ls.get_height()) // 2))

    def draw_hud_bar(self, x, y, w, h, percent, color, label, glow=False, t_now=0):
        """HUD bar with tactical sci-fi styling — icon indicator, gradient fill, tick marks."""
        pct = max(0.0, min(1.0, percent))
        screen = self.screen
        if label == "HULL INTEGRITY":
            if pct <= 0.33: color = ENEMY_COLOR
            elif pct <= 0.66: color = AMMO_COLOR
        dim = (max(0, color[0] // 3), max(0, color[1] // 3), max(0, color[2] // 3))
        bright = (min(255, color[0] + 80), min(255, color[1] + 80), min(255, color[2] + 80))
        # --- Label row (above bar) ---
        lbl_y = y - 16
        # Icon diamond before label
        ic = color if pct > 0.08 else (50, 55, 65)
        dx = x + 2; dy = lbl_y + 3
        pygame.draw.polygon(screen, ic, [(dx + 4, dy), (dx + 8, dy + 4), (dx + 4, dy + 8), (dx, dy + 4)])
        if pct > 0.08:
            pygame.draw.polygon(screen, bright, [(dx + 4, dy + 1), (dx + 6, dy + 4), (dx + 4, dy + 7), (dx + 2, dy + 4)])
        # Label text + percentage (ensure no overlap)
        lbl_col = (210, 215, 230) if pct > 0.08 else (80, 85, 100)
        pct_col = bright if pct > 0.5 else (color if pct > 0.08 else (60, 65, 75))
        pct_txt = f"{int(pct * 100)}%"
        ps = self.font_micro.render(pct_txt, True, pct_col)
        pct_w = ps.get_width()
        lbl_max_w = w - 14 - pct_w - 6
        ls = self.font_micro.render(label, True, lbl_col)
        screen.blit(ls, (x + 14, lbl_y))
        screen.blit(ps, (x + w - pct_w, lbl_y))
        # --- Bar track ---
        pygame.draw.rect(screen, (8, 10, 18), (x, y, w, h), 0, 2)
        # Tick marks at 25/50/75%
        for frac in (0.25, 0.5, 0.75):
            tx = x + int(w * frac)
            pygame.draw.line(screen, (22, 26, 38), (tx, y + 1), (tx, y + h - 2))
        # --- Fill ---
        fill_w = int(w * pct)
        if fill_w > 2:
            fw = fill_w - 2
            # Main color fill
            pygame.draw.rect(screen, color, (x + 1, y + 1, fw, h - 2), 0, 2)
            # Upper highlight gradient (top third)
            pygame.draw.rect(screen, bright, (x + 1, y + 1, fw, max(1, h // 3)), 0, 2)
            # Lower shadow (bottom quarter)
            dark = (max(0, color[0] - 50), max(0, color[1] - 50), max(0, color[2] - 50))
            pygame.draw.rect(screen, dark, (x + 1, y + 1 + h * 2 // 3, fw, max(1, h // 3 - 1)), 0, 2)
            # Right edge bright line (energy feel)
            if fw > 6:
                pygame.draw.line(screen, bright, (x + fw - 1, y + 2), (x + fw - 1, y + h - 3))
            # Glow overlay
            if glow:
                gs = pygame.Surface((fw + 4, h + 4), pygame.SRCALPHA)
                gs.fill((*color[:3], 30))
                screen.blit(gs, (x - 1, y - 1))
        # --- Low health warning pulse ---
        if label == "HULL INTEGRITY" and 0 < pct < 0.33:
            pulse_a = int(18 + 14 * abs(math.sin(t_now * 0.006))) if t_now else 20
            ws = pygame.Surface((w + 8, h + 8), pygame.SRCALPHA)
            ws.fill((*color[:3], pulse_a))
            screen.blit(ws, (x - 4, y - 4))
        # --- Border (subtle, colored when active) ---
        bc = (dim[0] + 25, dim[1] + 25, dim[2] + 25) if pct > 0.08 else (35, 40, 52)
        pygame.draw.rect(screen, bc, (x, y, w, h), 1, 2)

    def draw_segmented_bar(self, x, y, w, h, segments, border_col=(60, 65, 80)):
        """Draw bar with colored segments. segments = [(ratio, color, label), ...]"""
        pygame.draw.rect(self.screen, (15, 15, 25), (x, y, w, h), 0, 3)
        sx = x + 1
        total_ratio = sum(s[0] for s in segments)
        for ratio, color, label in segments:
            seg_w = int((w - 2) * ratio / max(total_ratio, 0.01))
            if seg_w > 1:
                pygame.draw.rect(self.screen, color, (sx, y + 1, seg_w, h - 2))
                bright = (min(255, color[0] + 60), min(255, color[1] + 60), min(255, color[2] + 60))
                pygame.draw.rect(self.screen, bright, (sx, y + 1, seg_w, max(1, h // 3)))
                if seg_w > 20:
                    _lbl_col = (min(255, color[0] + 100), min(255, color[1] + 100), min(255, color[2] + 100))
                    ls = self.font_micro.render(label, True, _lbl_col)
                    if ls.get_width() < seg_w - 4:
                        self.screen.blit(ls, (sx + seg_w // 2 - ls.get_width() // 2,
                                              y + h // 2 - ls.get_height() // 2))
            sx += seg_w
        pygame.draw.rect(self.screen, border_col, (x, y, w, h), 1, 3)

    def draw_pip_rating(self, x, y, label, rating, max_pips, color, font,
                        pip_w=16, pip_h=10, gap=3, max_width=None):
        """Draw labeled pip rating. Returns row height."""
        screen = self.screen
        pips_total_w = max_pips * (pip_w + gap)
        if max_width:
            lbl_max = max_width - pips_total_w - 14
            if font.size(label)[0] > lbl_max:
                for _fsz in (FONT_TINY, FONT_MICRO):
                    font = get_font(_fsz)
                    if font.size(label)[0] <= lbl_max:
                        break
        ls = font.render(label, True, TEXT_HINT)
        screen.blit(ls, (x, y))
        px = x + ls.get_width() + 10
        for i in range(max_pips):
            if i < rating:
                pygame.draw.rect(screen, color, (px, y + 1, pip_w, pip_h), 0, 2)
                bright = (min(255, color[0] + 60), min(255, color[1] + 60), min(255, color[2] + 60))
                pygame.draw.rect(screen, bright, (px, y + 1, pip_w, pip_h // 2), 0, 2)
            else:
                pygame.draw.rect(screen, CLR_BAR_BG, (px, y + 1, pip_w, pip_h), 0, 2)
                pygame.draw.rect(screen, CLR_DIVIDER, (px, y + 1, pip_w, pip_h), 1, 2)
            px += pip_w + gap
        return max(ls.get_height(), pip_h + 2)

    # =======================================================
    #  COST & CURRENCY
    # =======================================================

    def draw_cost_line(self, x, y, costs, current_amounts, font, max_width=None):
        """Draw cost items with green/red coloring. Returns ry."""
        if max_width is None:
            max_width = WIDTH - x - 10
        cx = x
        for i, (amount, label) in enumerate(costs):
            has = current_amounts[i] if i < len(current_amounts) else 0
            col = CLR_SUCCESS if has >= amount else CLR_ERROR
            txt = f"{amount} {label}"
            remaining = max_width - (cx - x)
            if remaining < 30:
                break
            cost_font = font
            if cost_font.size(txt)[0] > remaining:
                for _fsz in (FONT_SMALL, FONT_TINY, FONT_MICRO):
                    cost_font = get_font(_fsz)
                    if cost_font.size(txt)[0] <= remaining:
                        break
            ts = cost_font.render(txt, True, col)
            self.screen.blit(ts, (cx, y))
            cx += ts.get_width() + 20
        return y + font.get_height() + 4

    # =======================================================
    #  GARAGE / SHIP COMPONENTS
    # =======================================================

    def draw_gauge_arc(self, cx, cy, radius, pct, color, width=5):
        """Draw a semi-circular gauge arc (270 degree sweep)."""
        bg_col = (40, 45, 55)
        arc_start_deg = 225
        arc_sweep_deg = 270
        segs = 36
        for i in range(segs):
            a1 = math.radians(arc_start_deg - (i / segs) * arc_sweep_deg)
            a2 = math.radians(arc_start_deg - ((i + 1) / segs) * arc_sweep_deg)
            p1 = (int(cx + radius * math.cos(a1)), int(cy - radius * math.sin(a1)))
            p2 = (int(cx + radius * math.cos(a2)), int(cy - radius * math.sin(a2)))
            pygame.draw.line(self.screen, bg_col, p1, p2, width)
        fill_segs = max(0, int(segs * max(0, min(1, pct))))
        for i in range(fill_segs):
            a1 = math.radians(arc_start_deg - (i / segs) * arc_sweep_deg)
            a2 = math.radians(arc_start_deg - ((i + 1) / segs) * arc_sweep_deg)
            p1 = (int(cx + radius * math.cos(a1)), int(cy - radius * math.sin(a1)))
            p2 = (int(cx + radius * math.cos(a2)), int(cy - radius * math.sin(a2)))
            pygame.draw.line(self.screen, color, p1, p2, width + 1)
        if fill_segs > 0:
            end_a = math.radians(arc_start_deg - (fill_segs / segs) * arc_sweep_deg)
            ep = (int(cx + radius * math.cos(end_a)), int(cy - radius * math.sin(end_a)))
            bright = (min(255, color[0] + 60), min(255, color[1] + 60), min(255, color[2] + 60))
            pygame.draw.circle(self.screen, bright, ep, width // 2 + 1)

    def draw_targeting_ring(self, cx, cy, radius, color):
        """Simplified targeting ring for ship preview."""
        dim = (color[0] // 3, color[1] // 3, color[2] // 3)
        # Main ring
        pygame.draw.circle(self.screen, color, (cx, cy), radius, 2)
        # Inner ring
        pygame.draw.circle(self.screen, dim, (cx, cy), int(radius * 0.85), 1)
        # Cardinal ticks
        for angle_deg in [0, 90, 180, 270]:
            a = math.radians(angle_deg)
            ca, sa = math.cos(a), math.sin(a)
            x1 = int(cx + (radius - 8) * ca)
            y1 = int(cy - (radius - 8) * sa)
            x2 = int(cx + (radius + 8) * ca)
            y2 = int(cy - (radius + 8) * sa)
            pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 2)

    # =======================================================
    #  ICONS
    # =======================================================

    def draw_synergy_icon(self, x, y, size, tag, color):
        """Draw a procedural icon based on synergy/device type tag."""
        cx, cy = x + size // 2, y + size // 2
        r = size // 2 - 4
        dim = (color[0] // 2, color[1] // 2, color[2] // 2)
        # Background circle
        pygame.draw.circle(self.screen, (20, 25, 35), (cx, cy), r + 2)
        pygame.draw.circle(self.screen, dim, (cx, cy), r + 2, 1)
        tag_up = tag.upper() if tag else ""
        if tag_up in ("KINETIC", "COMBAT"):
            pygame.draw.circle(self.screen, color, (cx, cy), r // 2, 2)
            pygame.draw.line(self.screen, color, (cx - r, cy), (cx + r, cy), 1)
            pygame.draw.line(self.screen, color, (cx, cy - r), (cx, cy + r), 1)
        elif tag_up in ("ENERGY",):
            pts = [(cx - 3, cy - r + 2), (cx + 2, cy - 2), (cx - 1, cy - 2),
                   (cx + 4, cy + r - 2), (cx - 1, cy + 2), (cx + 1, cy + 2)]
            pygame.draw.polygon(self.screen, color, pts)
        elif tag_up in ("EXPLOSIVE",):
            for a_deg in range(0, 360, 45):
                a = math.radians(a_deg)
                er = r if a_deg % 90 == 0 else r * 0.6
                ex = int(cx + er * math.cos(a))
                ey = int(cy - er * math.sin(a))
                pygame.draw.line(self.screen, color, (cx, cy), (ex, ey), 2)
        elif tag_up in ("ELEMENTAL",):
            pts = [(cx, cy - r), (cx + r * 0.6, cy + r * 0.3),
                   (cx, cy + r), (cx - r * 0.6, cy + r * 0.3)]
            pygame.draw.polygon(self.screen, color, pts, 2)
        elif tag_up in ("SHIELD",):
            pts = [(cx, cy - r), (cx + r, cy - r * 0.3), (cx + r * 0.7, cy + r),
                   (cx, cy + r * 0.6), (cx - r * 0.7, cy + r), (cx - r, cy - r * 0.3)]
            pygame.draw.polygon(self.screen, color, pts, 2)
        elif tag_up in ("HULL",):
            pygame.draw.rect(self.screen, color, (cx - r + 2, cy - r * 0.6, r * 2 - 4, r * 1.2), 2, 3)
            pygame.draw.line(self.screen, dim, (cx, cy - r * 0.6), (cx, cy + r * 0.6), 1)
        elif tag_up in ("ENGINE",):
            pygame.draw.polygon(self.screen, color, [(cx - r * 0.5, cy - r * 0.6),
                                                      (cx + r * 0.5, cy - r * 0.6),
                                                      (cx + r * 0.3, cy + r),
                                                      (cx - r * 0.3, cy + r)], 2)
            pygame.draw.line(self.screen, color, (cx, cy), (cx, cy + r * 0.7), 2)
        elif tag_up in ("UTILITY",):
            pygame.draw.circle(self.screen, color, (cx, cy), r * 0.6, 2)
            pygame.draw.circle(self.screen, color, (cx, cy), r * 0.3, 1)
            for a_deg in range(0, 360, 60):
                a = math.radians(a_deg)
                gx = int(cx + r * 0.8 * math.cos(a))
                gy = int(cy - r * 0.8 * math.sin(a))
                pygame.draw.rect(self.screen, color, (gx - 3, gy - 3, 6, 6))
        else:
            pygame.draw.circle(self.screen, color, (cx, cy), r * 0.5, 2)
            for a_deg in range(0, 360, 72):
                a = math.radians(a_deg)
                sx = int(cx + r * math.cos(a))
                sy = int(cy - r * math.sin(a))
                pygame.draw.line(self.screen, color, (cx, cy), (sx, sy), 1)

    def draw_large_icon(self, x, y, size, tag, color):
        """Draw a larger detail panel icon."""
        pygame.draw.rect(self.screen, (15, 18, 28), (x, y, size, size), 0, 8)
        pygame.draw.rect(self.screen, (color[0] // 3, color[1] // 3, color[2] // 3),
                         (x, y, size, size), 1, 8)
        self.draw_synergy_icon(x + size // 2 - size // 3, y + size // 2 - size // 3,
                               size * 2 // 3, tag, color)

    # =======================================================
    #  HUD COMPONENTS (in-game)
    # =======================================================

    def draw_wave_badge(self, x, y, wave, phase="combat", color=None):
        """Draw a wave number badge with phase indicator."""
        f = self.font_small
        f_lg = self.font_body
        phase_cols = {"combat": (255, 80, 80), "explore": (80, 200, 255),
                      "hazard": (255, 180, 50), "boss": (255, 50, 50)}
        col = color or phase_cols.get(phase, (200, 200, 200))
        wave_s = f_lg.render(f"W{wave}", True, (0, 0, 0))
        bw = wave_s.get_width() + 12
        bh = 24
        pygame.draw.rect(self.screen, col, (x, y, bw, bh), 0, 4)
        self.screen.blit(wave_s, (x + 6, y + 3))
        phase_s = f.render(phase.upper(), True, col)
        pw = phase_s.get_width() + 8
        pygame.draw.rect(self.screen, (col[0] // 5, col[1] // 5, col[2] // 5),
                         (x + bw + 4, y + 2, pw, 20), 0, 3)
        pygame.draw.rect(self.screen, col, (x + bw + 4, y + 2, pw, 20), 1, 3)
        self.screen.blit(phase_s, (x + bw + 8, y + 4))
        return bw + pw + 8

    def draw_objective_timer(self, x, y, w, time_left, time_total, label="", bonus_mult=1.0):
        """Draw an objective countdown bar."""
        f = self.font_tiny
        pct = max(0, min(1, time_left / max(time_total, 1)))
        if pct > 0.5:
            col = (100, 255, 100)
        elif pct > 0.25:
            col = (255, 255, 100)
        else:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.008))
            col = (255, int(60 + 40 * pulse), int(60 + 40 * pulse))
        pygame.draw.rect(self.screen, (15, 15, 25), (x, y, w, 14), 0, 2)
        fill_w = int((w - 2) * pct)
        if fill_w > 0:
            pygame.draw.rect(self.screen, col, (x + 1, y + 1, fill_w, 12), 0, 2)
        pygame.draw.rect(self.screen, (60, 65, 80), (x, y, w, 14), 1, 2)
        if label:
            ls = f.render(label, True, (220, 220, 230))
            self.screen.blit(ls, (x, y - 14))
        if bonus_mult > 1.0:
            bs = f.render(f"x{bonus_mult:.1f}", True, (255, 220, 100))
            self.screen.blit(bs, (x + w + 4, y))
        ts = f.render(f"{int(time_left)}f", True, (0, 0, 0))
        if ts.get_width() < fill_w - 4:
            self.screen.blit(ts, (x + fill_w - ts.get_width() - 2, y + 1))

    def draw_combo_meter(self, x, y, combo, max_combo=10, color=(255, 180, 50)):
        """Draw a combo/streak meter with segmented fill."""
        f = self.font_tiny
        seg_w = 12
        seg_h = 14
        gap = 2
        total_w = max_combo * (seg_w + gap)
        for i in range(max_combo):
            sx = x + i * (seg_w + gap)
            if i < combo:
                pygame.draw.rect(self.screen, color, (sx, y, seg_w, seg_h), 0, 2)
            else:
                pygame.draw.rect(self.screen, (30, 30, 40), (sx, y, seg_w, seg_h), 0, 2)
                pygame.draw.rect(self.screen, (50, 50, 60), (sx, y, seg_w, seg_h), 1, 2)
        if combo > 0:
            cs = f.render(f"x{combo}", True, color)
            self.screen.blit(cs, (x + total_w + 4, y))

    def draw_stat_comparison(self, x, y, label, old_val, new_val, color=(200, 200, 200)):
        """Draw stat comparison: LABEL: old -> new."""
        f = self.font_small
        self.screen.blit(f.render(f"{label}: ", True, TEXT_HINT), (x, y))
        lw = f.render(f"{label}: ", True, (0, 0, 0)).get_width()
        self.screen.blit(f.render(str(old_val), True, color), (x + lw, y))
        ow = f.render(str(old_val), True, (0, 0, 0)).get_width()
        self.screen.blit(f.render(" -> ", True, TEXT_SECONDARY), (x + lw + ow, y))
        aw = f.render(" -> ", True, (0, 0, 0)).get_width()
        diff = new_val - old_val if isinstance(new_val, (int, float)) and isinstance(old_val, (int, float)) else 0
        nc = (100, 255, 180) if diff > 0 else ((255, 80, 80) if diff < 0 else color)
        self.screen.blit(f.render(str(new_val), True, nc), (x + lw + ow + aw, y))

    # =======================================================
    #  SLIDER, PAGINATION & SHORTCUT WIDGETS
    # =======================================================

    def draw_slider(self, x, y, w, value, label="", color=None, focused=False):
        """Draw a slider track + thumb + percentage. value = 0.0 to 1.0. Returns rect."""
        if color is None:
            color = UI_ACCENT
        value = max(0, min(1, value))
        h = 18
        # Track
        pygame.draw.rect(self.screen, CLR_BAR_BG, (x, y + 6, w, 6), 0, 3)
        fill_w = int(w * value)
        if fill_w > 0:
            pygame.draw.rect(self.screen, color, (x, y + 6, fill_w, 6), 0, 3)
        border_col = (0, 210, 255) if focused else CLR_DIVIDER
        pygame.draw.rect(self.screen, border_col, (x, y + 6, w, 6), 1, 3)
        # Thumb
        tx = x + fill_w
        tc = TEXT_BRIGHT if focused else color
        pygame.draw.circle(self.screen, tc, (tx, y + 9), 7)
        pygame.draw.circle(self.screen, CLR_PANEL_BG, (tx, y + 9), 5)
        pygame.draw.circle(self.screen, tc, (tx, y + 9), 3)
        # Label (left of track)
        if label:
            ls = self.font_small.render(label, True, TEXT_NORMAL)
            self.screen.blit(ls, (x - ls.get_width() - 8, y + 1))
        # Percentage (right of track)
        ps = self.font_small.render(f"{int(value * 100)}%", True, TEXT_BRIGHT)
        self.screen.blit(ps, (x + w + 8, y + 1))
        return (x - 4, y, w + 8, h)

    def draw_pagination(self, x, y, page, total_pages, color=None):
        """Draw page indicator with prev/next. Returns (prev_rect, next_rect)."""
        if color is None:
            color = UI_ACCENT
        f = self.font_small
        # Page text
        txt = f"Page {page + 1}/{total_pages}"
        ts = f.render(txt, True, TEXT_NORMAL)
        self.screen.blit(ts, (x + 100 - ts.get_width() // 2, y + 4))
        # Prev button
        prev_enabled = page > 0
        pc = color if prev_enabled else CLR_DIVIDER
        prev_rect = (x, y, 36, 28)
        pygame.draw.rect(self.screen, CLR_PANEL_BG, prev_rect, 0, 4)
        pygame.draw.rect(self.screen, pc, prev_rect, 1, 4)
        ps = f.render("<", True, pc)
        self.screen.blit(ps, (x + 18 - ps.get_width() // 2, y + 4))
        # Next button
        next_enabled = page < total_pages - 1
        nc = color if next_enabled else CLR_DIVIDER
        next_rect = (x + 164, y, 36, 28)
        pygame.draw.rect(self.screen, CLR_PANEL_BG, next_rect, 0, 4)
        pygame.draw.rect(self.screen, nc, next_rect, 1, 4)
        ns = f.render(">", True, nc)
        self.screen.blit(ns, (x + 182 - ns.get_width() // 2, y + 4))
        return prev_rect, next_rect

    def draw_shortcut_badge(self, x, y, key, label="", color=None):
        """Draw a styled keyboard shortcut badge [KEY] + optional label. Returns width."""
        if color is None:
            color = TEXT_HINT
        f = self.font_micro
        ks = f.render(key, True, (0, 0, 0))
        kw = max(18, ks.get_width() + 10)
        kh = 16
        # Key box
        pygame.draw.rect(self.screen, (30, 40, 70), (x, y, kw, kh), 0, 3)
        pygame.draw.rect(self.screen, UI_BORDER, (x, y, kw, kh), 1, 3)
        self.screen.blit(ks, (x + kw // 2 - ks.get_width() // 2, y + kh // 2 - ks.get_height() // 2))
        total_w = kw
        # Label
        if label:
            ls = self.font_tiny.render(label, True, color)
            self.screen.blit(ls, (x + kw + 5, y + 1))
            total_w += 5 + ls.get_width()
        return total_w

    def draw_diamond(self, cx, cy, size, color):
        """Draw a small diamond shape for decorative accents."""
        pygame.draw.polygon(self.screen, color,
                            [(cx, cy - size), (cx + size, cy),
                             (cx, cy + size), (cx - size, cy)])

    # =======================================================
    #  NAVIGATION & MISC
    # =======================================================

    def draw_nav_hint(self, text, y=None):
        if y is None:
            y = HEIGHT - 30
        hint_s = self.font_small.render(text, True, UI_BORDER)
        self.screen.blit(hint_s, (WIDTH // 2 - hint_s.get_width() // 2, y))

    def draw_scroll_indicator(self, x, y, h, scroll, visible, total, color=None):
        """Draw a scroll track on the right edge of a list."""
        if total <= visible:
            return
        if color is None:
            color = UI_ACCENT
        track_h = h
        thumb_h = max(16, int(track_h * visible / total))
        thumb_y = y + int((track_h - thumb_h) * scroll / max(1, total - visible))
        # Track (wider, more visible)
        pygame.draw.rect(self.screen, (20, 24, 35), (x, y, 6, track_h), 0, 3)
        pygame.draw.rect(self.screen, (30, 35, 48), (x, y, 6, track_h), 1, 3)
        # Thumb (with gradient)
        thumb_s = pygame.Surface((6, thumb_h), pygame.SRCALPHA)
        pygame.draw.rect(thumb_s, color + (180,), (0, 0, 6, thumb_h), 0, 3)
        # Brighter top half
        hl = pygame.Surface((4, thumb_h // 2), pygame.SRCALPHA)
        hl.fill((255, 255, 255, 20))
        thumb_s.blit(hl, (1, 1))
        self.screen.blit(thumb_s, (x, thumb_y))

    def draw_empty_state(self, x, y, w, h, message):
        """Draw an empty list placeholder with icon."""
        screen = self.screen
        cx = x + w // 2
        cy = y + h // 2 - 20
        # Empty state icon (dashed circle)
        r = 24
        for a in range(0, 360, 30):
            a1 = math.radians(a)
            a2 = math.radians(a + 15)
            p1 = (int(cx + r * math.cos(a1)), int(cy + r * math.sin(a1)))
            p2 = (int(cx + r * math.cos(a2)), int(cy + r * math.sin(a2)))
            pygame.draw.line(screen, CLR_DIVIDER, p1, p2, 2)
        # Text
        f = self.font_small
        lines = self.wrap_text(f, message, w - 40)
        sy = cy + r + 16
        for line in lines:
            ls = f.render(line, True, TEXT_DISABLED)
            screen.blit(ls, (x + (w - ls.get_width()) // 2, sy))
            sy += f.get_height() + 4

    def draw_message_popup(self, msg, color, font=None):
        """Draw a centered message popup with shadow near bottom of screen."""
        if font is None:
            font = self.font_body
        max_popup_w = WIDTH - 60
        if font.size(msg)[0] > max_popup_w - 40:
            for _fsz in (FONT_SMALL, FONT_TINY, FONT_MICRO):
                font = get_font(_fsz)
                if font.size(msg)[0] <= max_popup_w - 40:
                    break
        ms = font.render(msg, True, color)
        mw = min(ms.get_width() + 48, max_popup_w)
        mh = 38
        mx = (WIDTH - mw) // 2
        my = HEIGHT - 85
        # Drop shadow
        shadow = pygame.Surface((mw + 4, mh + 4), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 60))
        self.screen.blit(shadow, (mx - 2, my + 2))
        # Background
        bg = pygame.Surface((mw, mh), pygame.SRCALPHA)
        dark = (color[0] // 8, color[1] // 8, color[2] // 8)
        pygame.draw.rect(bg, dark + (220,), (0, 0, mw, mh), 0, 6)
        self.screen.blit(bg, (mx, my))
        # Left accent bar
        pygame.draw.rect(self.screen, color, (mx, my + 4, 3, mh - 8), 0, 1)
        # Border
        dim = (color[0] // 2, color[1] // 2, color[2] // 2)
        pygame.draw.rect(self.screen, dim, (mx, my, mw, mh), 1, 6)
        # Text
        self.screen.blit(ms, (mx + 24, my + (mh - ms.get_height()) // 2))

    # =======================================================
    #  SCANLINES REPLACEMENT (main.py compatibility)
    # =======================================================

    def apply_scanlines(self):
        """Apply subtle vignette overlay. Called by main.py every frame."""
        self.screen.blit(self._vignette, (0, 0))
