# -*- coding: utf-8 -*-
"""
Generic sprite sheet loader for Bit Blaster 2.0

Handles two grid detection modes:
  1. Divider-based: scan for colored grid lines (e.g. pink borders in blueprint sheets)
  2. Uniform grid: simple cols x rows split (e.g. asteroid sheets with no divider lines)

Background removal modes:
  - auto_detect_bg: scans the top 3 rows of each cell to find the 2 dominant
    colors, then removes them per-pixel with tolerance. No hardcoded BG needed.
  - sprite_bg: explicit chroma key color with per-pixel tolerance matching.
  - Fast colorkey: exact color match only (when green_heuristic=0 and no
    border_color).

Usage:
    from sprite_sheet import load_sprite_sheet

    # Auto-detect background (recommended for unknown sheets)
    cells = load_sprite_sheet("pirates.png", cols=2, rows=3,
                              auto_detect_bg=True)

    # Uniform grid, explicit green background
    cells = load_sprite_sheet("asteroids.png", cols=6, rows=7,
                              sprite_bg=(0, 255, 0))

    # Divider-detected grid, green BG + pink borders
    cells = load_sprite_sheet("blueprints.png",
                              border_color=(255, 206, 227),
                              sprite_bg=(0, 255, 0))
"""

import pygame
import os


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------

def _color_match(r, g, b, target, tolerance):
    """Check if (r, g, b) is within tolerance of target color."""
    return (abs(r - target[0]) <= tolerance and
            abs(g - target[1]) <= tolerance and
            abs(b - target[2]) <= tolerance)


def _is_bg_green(r, g, b, margin=80):
    """Heuristic green-screen check: green channel dominates by margin.

    With margin=80 (default), only catches obvious chroma-key greens
    like (0,255,0) or (0,200,0) — not subtle green tints in ship art.
    Set margin=0 to disable (function always returns False).
    """
    if margin <= 0:
        return False
    return g > 100 and (g - r) > margin and (g - b) > margin


# ---------------------------------------------------------------------------
# Divider scanning (replicates the blueprint sheet approach)
# ---------------------------------------------------------------------------

def scan_dividers(sheet, border_color, tolerance=30, min_samples=2):
    """Find grid divider positions by scanning for colored border lines.

    Scans 3 horizontal and 3 vertical sample lines through the sheet.
    Pixels matching border_color (within tolerance) are tallied; positions
    that appear in >= min_samples lines are treated as dividers.
    Consecutive divider pixels are collapsed into a single midpoint.

    Args:
        sheet: pygame.Surface of the loaded sprite sheet.
        border_color: (R, G, B) tuple for divider line color.
        tolerance: Max per-channel delta for color matching.
        min_samples: Minimum sample-line hits to accept a divider.

    Returns:
        (col_ranges, row_ranges) where each is a list of (start, end) pixel
        ranges representing the interior of each cell.
    """
    sw, sh = sheet.get_size()

    # --- Scan horizontal sample lines for vertical dividers (column edges) ---
    y_samples = [sh // 4, sh // 2, sh * 3 // 4]
    col_hits = {}
    for sy in y_samples:
        for x in range(sw):
            r, g, b = sheet.get_at((x, sy))[:3]
            if _color_match(r, g, b, border_color, tolerance):
                col_hits[x] = col_hits.get(x, 0) + 1
    pink_xs = sorted(x for x, c in col_hits.items() if c >= min_samples)

    # --- Scan vertical sample lines for horizontal dividers (row edges) ---
    x_samples = [sw // 4, sw // 2, sw * 3 // 4]
    row_hits = {}
    for sx in x_samples:
        for y in range(sh):
            r, g, b = sheet.get_at((sx, y))[:3]
            if _color_match(r, g, b, border_color, tolerance):
                row_hits[y] = row_hits.get(y, 0) + 1
    pink_ys = sorted(y for y, c in row_hits.items() if c >= min_samples)

    # --- Collapse consecutive pixels into single divider midpoints ---
    def _collapse(vals):
        if not vals:
            return []
        groups = []
        start = vals[0]
        for i in range(1, len(vals)):
            if vals[i] - vals[i - 1] > 1:
                groups.append((start + vals[i - 1]) // 2)
                start = vals[i]
        groups.append((start + vals[-1]) // 2)
        return groups

    col_divs = _collapse(pink_xs)
    row_divs = _collapse(pink_ys)

    # --- Build cell ranges between dividers ---
    col_edges = [0] + col_divs + [sw]
    row_edges = [0] + row_divs + [sh]

    def _build_ranges(edges):
        ranges = []
        for i in range(len(edges) - 1):
            a = edges[i] + (3 if i > 0 else 0)       # skip divider pixels
            b = edges[i + 1] - (3 if i + 1 < len(edges) else 0)
            if b - a > 10:
                ranges.append((a, b))
        return ranges

    return _build_ranges(col_edges), _build_ranges(row_edges)


# ---------------------------------------------------------------------------
# Auto-detect background colors from top edge
# ---------------------------------------------------------------------------

def _detect_bg_colors(cell, scan_rows=3, bucket_size=16, top_n=2):
    """Auto-detect background colors by sampling the top rows of a cell.

    The top few rows of a sprite cell are almost always pure background.
    Groups similar colors into buckets and returns the top_n most common
    as averaged (R, G, B) tuples.

    Args:
        cell: pygame.Surface to scan.
        scan_rows: Number of rows from the top to sample.
        bucket_size: Color bucketing granularity (16 = group colors within
            a 16-value band per channel). Lower = more precise buckets.
        top_n: Number of dominant colors to return.

    Returns:
        List of up to top_n (R, G, B) tuples, sorted by frequency.
        Empty list if no opaque pixels found in the scan region.
    """
    _w, _h = cell.get_size()
    _rows = min(scan_rows, _h)
    _buckets = {}

    for _py in range(_rows):
        for _px in range(_w):
            r, g, b, a = cell.get_at((_px, _py))
            if a < 10:
                continue
            _key = ((r // bucket_size) * bucket_size,
                    (g // bucket_size) * bucket_size,
                    (b // bucket_size) * bucket_size)
            if _key not in _buckets:
                _buckets[_key] = {"count": 0, "r": 0, "g": 0, "b": 0}
            _buckets[_key]["count"] += 1
            _buckets[_key]["r"] += r
            _buckets[_key]["g"] += g
            _buckets[_key]["b"] += b

    _sorted = sorted(_buckets.values(), key=lambda x: x["count"], reverse=True)
    _result = []
    for _data in _sorted[:top_n]:
        _n = _data["count"]
        _result.append((_data["r"] // _n, _data["g"] // _n, _data["b"] // _n))
    return _result


def _clean_cell_detected(cell, bg_colors, bg_tolerance=40):
    """Remove auto-detected background colors from a cell (per-pixel).

    Args:
        cell: pygame.Surface (SRCALPHA) to clean in-place.
        bg_colors: List of (R, G, B) background colors to remove.
        bg_tolerance: Per-channel tolerance for color matching.
    """
    _w, _h = cell.get_size()
    _transparent = (0, 0, 0, 0)
    for _py in range(_h):
        for _px in range(_w):
            r, g, b, a = cell.get_at((_px, _py))
            if a < 10:
                continue
            for _bg in bg_colors:
                if _color_match(r, g, b, _bg, bg_tolerance):
                    cell.set_at((_px, _py), _transparent)
                    break


# ---------------------------------------------------------------------------
# Per-pixel background + border removal
# ---------------------------------------------------------------------------

def _clean_cell(cell, sprite_bg=None, bg_tolerance=40,
                border_color=None, border_tolerance=30,
                green_heuristic=80):
    """Remove background and border colors from a cell surface (per-pixel).

    Makes matching pixels fully transparent. Works on SRCALPHA surfaces.

    Args:
        cell: pygame.Surface (SRCALPHA) to clean in-place.
        sprite_bg: (R, G, B) background color to remove, or None to skip.
        bg_tolerance: Tolerance for background color matching.
        border_color: (R, G, B) border/divider color to also remove, or None.
        border_tolerance: Tolerance for border color matching.
        green_heuristic: Green-dominance margin for heuristic removal.
            Higher = only catches obvious chroma greens. 0 = disabled.
    """
    _w, _h = cell.get_size()
    _transparent = (0, 0, 0, 0)
    for _py in range(_h):
        for _px in range(_w):
            r, g, b, a = cell.get_at((_px, _py))
            _remove = False
            if sprite_bg is not None:
                if _color_match(r, g, b, sprite_bg, bg_tolerance):
                    _remove = True
                elif _is_bg_green(r, g, b, green_heuristic):
                    _remove = True
            if not _remove and border_color is not None:
                if _color_match(r, g, b, border_color, border_tolerance):
                    _remove = True
            if _remove:
                cell.set_at((_px, _py), _transparent)


def _clean_cell_fast(cell, sprite_bg):
    """Fast background removal using colorkey + convert_alpha.

    Only works for a single solid background color with no tolerance needed
    (pixel-art with clean edges). Much faster than per-pixel scanning.

    Args:
        cell: pygame.Surface to clean.
        sprite_bg: (R, G, B) exact background color.

    Returns:
        New SRCALPHA surface with background made transparent.
    """
    _temp = cell.convert()
    _temp.set_colorkey(sprite_bg)
    return _temp.convert_alpha()


# ---------------------------------------------------------------------------
# Content-aware cropping
# ---------------------------------------------------------------------------

def _crop_to_content(surf, padding=1):
    """Crop a surface to its non-transparent content bounding box.

    Args:
        surf: SRCALPHA pygame.Surface.
        padding: Extra pixels around content (clamped to surface bounds).

    Returns:
        Cropped pygame.Surface copy, or original if fully empty/full.
    """
    _mask = pygame.mask.from_surface(surf, 10)
    _rects = _mask.get_bounding_rects()
    if not _rects:
        return surf
    _br = _rects[0]
    for _r in _rects[1:]:
        _br.union_ip(_r)
    if padding > 0:
        _br.inflate_ip(padding * 2, padding * 2)
    _br = _br.clip(surf.get_rect())
    if _br.w < 2 or _br.h < 2:
        return surf
    return surf.subsurface(_br).copy()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def load_sprite_sheet(path, cols=None, rows=None,
                      border_color=None, border_tolerance=30,
                      sprite_bg=None, bg_tolerance=40,
                      green_heuristic=80,
                      auto_detect_bg=False,
                      crop=True, padding=1):
    """Load a sprite sheet and extract individual cell surfaces.

    Supports two grid modes:
      - **Divider mode** (border_color set): auto-detect grid lines.
        cols/rows are ignored; grid shape comes from detected dividers.
      - **Uniform mode** (cols and rows set): simple equal-size grid.
        border_color can still be set for per-pixel cleanup only.

    Background removal modes (in priority order):
      1. auto_detect_bg=True: scan top 3 rows of each cell to find the
         2 dominant colors, then remove them per-pixel with bg_tolerance.
         Ignores sprite_bg and green_heuristic when active.
      2. sprite_bg + border_color both set: per-pixel scan with tolerance.
      3. sprite_bg + green_heuristic > 0: per-pixel scan with tolerance.
      4. sprite_bg only (green_heuristic=0): fast colorkey (exact match).

    Args:
        path: Absolute or relative file path to the sprite sheet PNG.
        cols: Number of columns (uniform grid mode).
        rows: Number of rows (uniform grid mode).
        border_color: (R, G, B) divider line color for auto-detection.
        border_tolerance: Color tolerance for divider detection.
        sprite_bg: (R, G, B) background chroma key color to remove.
        bg_tolerance: Tolerance for background removal.
        green_heuristic: Green-dominance margin for heuristic removal.
        auto_detect_bg: If True, auto-detect background colors from the
            top 3 rows of each cell (finds 2 dominant colors). Overrides
            sprite_bg when active.
        crop: If True, crop each cell to its content bounding box.
        padding: Pixels of padding around content when cropping.

    Returns:
        List of (row_index, col_index, Surface) tuples.
        Returns empty list if file not found or load fails.
    """
    if not os.path.exists(path):
        print(f"[sprite_sheet] File not found: {path}")
        return []

    try:
        _raw = pygame.image.load(path).convert_alpha()
    except Exception as e:
        print(f"[sprite_sheet] Failed to load {path}: {e}")
        return []

    _sw, _sh = _raw.get_size()
    _need_perpixel = (sprite_bg is not None and
                      (border_color is not None or green_heuristic > 0))

    # --- Determine cell ranges ---
    if border_color is not None and cols is None:
        # Divider mode: auto-detect grid from colored lines
        _col_ranges, _row_ranges = scan_dividers(
            _raw, border_color, border_tolerance
        )
        if not _col_ranges or not _row_ranges:
            print(f"[sprite_sheet] No dividers found in {path}, "
                  f"falling back to cols={cols}, rows={rows}")
            if cols is None or rows is None:
                return []
    else:
        _col_ranges = None
        _row_ranges = None

    # Build uniform grid if no divider ranges
    if _col_ranges is None or _row_ranges is None:
        if cols is None or rows is None:
            print("[sprite_sheet] Need cols and rows for uniform grid mode")
            return []
        _cw, _ch = _sw // cols, _sh // rows
        _col_ranges = [(_c * _cw, (_c + 1) * _cw) for _c in range(cols)]
        _row_ranges = [(_r * _ch, (_r + 1) * _ch) for _r in range(rows)]

    # --- Extract cells ---
    _cells = []
    for _ri, (_ry0, _ry1) in enumerate(_row_ranges):
        for _ci, (_cx0, _cx1) in enumerate(_col_ranges):
            _cw = _cx1 - _cx0
            _ch = _ry1 - _ry0
            if _cw < 4 or _ch < 4:
                continue
            _cell = pygame.Surface((_cw, _ch), pygame.SRCALPHA)
            _cell.blit(_raw, (0, 0), (_cx0, _ry0, _cw, _ch))

            # --- Background removal ---
            if auto_detect_bg:
                _det_colors = _detect_bg_colors(_cell, scan_rows=3,
                                                bucket_size=16, top_n=2)
                if _det_colors:
                    if _ri == 0 and _ci == 0:
                        print(f"[sprite_sheet] Auto-detected BG colors: "
                              f"{[f'({c[0]},{c[1]},{c[2]})' for c in _det_colors]}")
                    _clean_cell_detected(_cell, _det_colors, bg_tolerance)
                # Also clean border color if provided (pink dividers etc.)
                if border_color is not None:
                    _clean_cell(_cell, sprite_bg=None, bg_tolerance=0,
                                border_color=border_color,
                                border_tolerance=border_tolerance,
                                green_heuristic=0)
            elif _need_perpixel:
                _clean_cell(_cell, sprite_bg, bg_tolerance,
                            border_color, border_tolerance,
                            green_heuristic)
            elif sprite_bg is not None:
                _cell = _clean_cell_fast(_cell, sprite_bg)

            # --- Crop to content ---
            if crop:
                _cell = _crop_to_content(_cell, padding)

            # Skip empty cells
            _mask = pygame.mask.from_surface(_cell, 10)
            if _mask.count() < 4:
                continue

            _cells.append((_ri, _ci, _cell))

    print(f"[sprite_sheet] Loaded {len(_cells)} cells from {os.path.basename(path)} "
          f"({len(_row_ranges)}r x {len(_col_ranges)}c)")
    return _cells
