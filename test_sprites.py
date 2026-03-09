"""Quick test: verify sprite loading and sizes after the rendering fix."""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import pygame
pygame.init()
screen = pygame.display.set_mode((200, 200))

from sprites import init_sprites, SPRITE_CACHE

init_sprites()

print("\n=== ASSIGNED ENEMY SPRITES ===")
assigned = sorted([k for k in SPRITE_CACHE if k[0] == "enemy"], key=str)
print(f"Total enemy sprites in cache: {len(assigned)}")
for k in assigned:
    surf = SPRITE_CACHE[k]
    print(f"  {k[1]:20s} -> {surf.get_width():4d}x{surf.get_height():<4d}")

# Check which were loaded from PNGs vs procedural
from settings import ENEMY_TYPES
import json
with open("sprite_assignments.json") as f:
    asgn = json.load(f)

print("\n=== ASSIGNMENT STATUS ===")
for etype in asgn.get("assignments", {}):
    a = asgn["assignments"][etype]
    png_path = a.get("sprite_file", "")
    png_exists = os.path.isfile(png_path) if png_path else False
    sheet_path = a.get("sheet", "")
    sheet_exists = os.path.isfile(sheet_path)
    in_cache = ("enemy", etype) in SPRITE_CACHE
    radius = ENEMY_TYPES.get(etype, {}).get("radius", "?")

    status = "OK (PNG)" if png_exists else ("OK (sheet)" if sheet_exists else "MISSING")
    cached = "CACHED" if in_cache else "NOT CACHED"
    print(f"  {etype:20s} | r={str(radius):4s} | png={str(png_exists):5s} | sheet={str(sheet_exists):5s} | {cached} | {status}")

print("\n=== TEST COMPLETE ===")
pygame.quit()
sys.exit(0)
