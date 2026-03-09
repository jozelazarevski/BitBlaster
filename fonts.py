import pygame
import sys
import os

_font_cache = {}
_font_path = None
_font_multiplier = 1.0

def init_fonts():
    """Call after pygame.init(). Locates the bundled font file."""
    global _font_path
    base = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(base, "DejaVuSansMono-Bold.ttf")
    if os.path.exists(candidate):
        _font_path = candidate

def set_font_multiplier(mult):
    """Set a global font size multiplier to compensate for resolution downscaling.
    Clears the font cache so all fonts are recreated at the new scale."""
    global _font_multiplier, _font_cache
    _font_multiplier = max(1.0, min(mult, 1.8))
    _font_cache = {}

def get_font(size, bold=True):
    """Return a cached pygame font at the given size, scaled by the global multiplier."""
    scaled_size = max(14, int(size * _font_multiplier))
    key = (scaled_size, bold)
    if key not in _font_cache:
        if _font_path:
            _font_cache[key] = pygame.font.Font(_font_path, scaled_size)
        else:
            _font_cache[key] = pygame.font.SysFont("monospace", scaled_size, bold=bold)
    return _font_cache[key]
