# -*- coding: utf-8 -*-
"""
Sprite extraction script: reads sprite_assignments.json config,
splits the master sheet into individual PNGs, and updates the sheet hash.

Usage:
    python import_enemy_sprites.py [--force]

The script reads all settings (grid size, colors, tolerances, enemy mappings)
from sprite_assignments.json. Edit that file to remap enemies to different cells.

Use --force to re-extract even if the hash hasn't changed.
"""

import os
import sys
import json

# Initialize pygame (headless)
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame
pygame.init()
pygame.display.set_mode((1, 1))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSIGNMENTS_PATH = os.path.join(BASE_DIR, "sprite_assignments.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "images", "sprites", "enemies")


def sheet_file_hash(path):
    try:
        st = os.stat(path)
        return f"{st.st_size}_{int(st.st_mtime)}"
    except OSError:
        return ""


def main():
    from sprite_sheet import load_sprite_sheet

    force = "--force" in sys.argv

    # Load config
    if not os.path.isfile(ASSIGNMENTS_PATH):
        print(f"[ERROR] Config not found: {ASSIGNMENTS_PATH}")
        sys.exit(1)

    with open(ASSIGNMENTS_PATH, "r") as f:
        cfg = json.load(f)

    ms = cfg.get("master_sheet", {})
    assignments = cfg.get("assignments", {})
    if not ms or not assignments:
        print("[ERROR] Config missing master_sheet or assignments")
        sys.exit(1)

    sheet_path = os.path.join(BASE_DIR, ms["path"])
    if not os.path.isfile(sheet_path):
        print(f"[ERROR] Sheet not found: {sheet_path}")
        sys.exit(1)

    # Staleness check
    current_hash = sheet_file_hash(sheet_path)
    stored_hash = ms.get("sheet_hash", "")
    if not force and current_hash == stored_hash and stored_hash:
        print(f"[import] Sheet unchanged (hash={current_hash}). Use --force to re-extract.")
        sys.exit(0)

    # Read extraction settings from config
    cols = ms.get("cols", 6)
    rows = ms.get("rows", 7)
    bg = tuple(ms.get("sprite_bg", [0, 255, 0]))
    bg_tol = ms.get("bg_tolerance", 45)
    gh = ms.get("green_heuristic", 80)
    bc = tuple(ms.get("border_color", [139, 60, 25]))
    bt = ms.get("border_tolerance", 45)

    print(f"[import] Sheet: {ms['path']} ({cols}x{rows})")
    print(f"[import] BG: {bg} tol={bg_tol}, Border: {bc} tol={bt}")
    print(f"[import] Assignments: {len(assignments)} enemies")

    # Try divider-detection mode first
    cells = load_sprite_sheet(
        sheet_path,
        border_color=bc, border_tolerance=bt,
        sprite_bg=bg, bg_tolerance=bg_tol,
        green_heuristic=gh,
        crop=True, padding=1,
    )
    if not cells:
        # Fallback: uniform grid
        cells = load_sprite_sheet(
            sheet_path,
            cols=cols, rows=rows,
            sprite_bg=bg, bg_tolerance=bg_tol + 10,
            green_heuristic=gh,
            border_color=bc, border_tolerance=bt + 10,
            crop=True, padding=1,
        )

    if not cells:
        print("[ERROR] No cells extracted!")
        sys.exit(1)

    print(f"[import] Extracted {len(cells)} cells from sheet")

    # Build (row, col) -> surface
    cell_map = {}
    for row, col, surf in cells:
        cell_map[(row, col)] = surf

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    saved = 0
    skipped = 0

    for etype, asgn in assignments.items():
        key = (asgn["row"], asgn["col"])
        if key not in cell_map:
            print(f"  [SKIP] No cell at {key} for {etype}")
            skipped += 1
            continue

        surf = cell_map[key]
        sw, sh = surf.get_size()
        if sw < 4 or sh < 4:
            print(f"  [SKIP] Cell too small ({sw}x{sh}) for {etype}")
            skipped += 1
            continue

        out_path = os.path.join(OUTPUT_DIR, f"{etype}.png")
        pygame.image.save(surf, out_path)
        saved += 1
        print(f"  [OK] {etype} -> ({asgn['row']},{asgn['col']}) {sw}x{sh}")

    # Update hash
    ms["sheet_hash"] = current_hash
    with open(ASSIGNMENTS_PATH, "w") as f:
        json.dump(cfg, f, indent=4)

    print(f"\n[import] Done! Saved {saved}, skipped {skipped}")
    print(f"[import] Hash updated: {current_hash}")


if __name__ == "__main__":
    main()
