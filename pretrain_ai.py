"""
pretrain_ai.py  —  Bit Blaster AI Pre-trainer
==============================================
Trains all AI layers offline before you launch the game.
Saves to ai_pretrain.json. Drop this file next to main.py and run:

    python pretrain_ai.py                        # EVOLVED, 50k iters (~1 min)
    python pretrain_ai.py --mode APEX            # all 3 layers
    python pretrain_ai.py --iters 200000         # longer run
    python pretrain_ai.py --quick                # 10k iters, just to test
    python pretrain_ai.py --no-resume            # start fresh, ignore checkpoint

Wire into your game (add to your main game init after creating EnemyAISystem):

    import json, os
    _p = "ai_pretrain.json"
    if os.path.exists(_p):
        with open(_p) as f:
            ai_system.import_learned_data(json.load(f))
        print("[AI] Loaded pre-trained weights.")
"""

import argparse
import json
import os
import sys
import time
import random

import pygame

# ── Path setup ───────────────────────────────────────────────────────────────
_DIR = os.path.dirname(os.path.abspath(__file__))
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)

from enemy_ai import EnemyAISystem, SimulatedPlayer

# ── Training schedule ────────────────────────────────────────────────────────
# (pattern, weight) — weights must sum to 1.0
# Evasive and Skilled weighted highest: hardest to predict, best training signal
SCHEDULE = [
    ("CIRCLE",  0.10),
    ("ZIGZAG",  0.15),
    ("EVASIVE", 0.35),
    ("SKILLED", 0.30),
    ("RANDOM",  0.10),
]

BATCH_SIZE      = 500     # iters per training call
REPORT_EVERY    = 5_000   # print a line every N iters
CHECKPOINT_EVERY= 10_000  # save to disk every N iters

# ── Terminal helpers ──────────────────────────────────────────────────────────
W = 62  # display width

def _bar(frac, width=30):
    filled = int(frac * width)
    return "█" * filled + "░" * (width - filled)

def _fmt_time(sec):
    if sec < 60:    return f"{sec:.0f}s"
    if sec < 3600:  return f"{sec/60:.1f}m"
    return f"{sec/3600:.1f}h"

def _fmt_num(n):
    if n >= 1_000_000: return f"{n/1_000_000:.1f}M"
    if n >= 1_000:     return f"{n/1_000:.1f}k"
    return str(n)

def _pick(schedule):
    r = random.random()
    acc = 0.0
    for pattern, w in schedule:
        acc += w
        if r < acc:
            return pattern
    return schedule[-1][0]

def _header(mode, total, out):
    print()
    print("╔" + "═" * W + "╗")
    print(f"║{'  BIT BLASTER  —  AI PRE-TRAINER':^{W}}║")
    print("╠" + "═" * W + "╣")
    print(f"║  Mode       : {mode:<{W-15}}║")
    print(f"║  Iterations : {_fmt_num(total):<{W-15}}║")
    print(f"║  Output     : {os.path.basename(out):<{W-15}}║")
    print("╚" + "═" * W + "╝")
    print()

def _progress(iters, total, acc, window, elapsed, neat_gen, neat_fit, pattern):
    frac  = iters / max(total, 1)
    eta   = (elapsed / max(iters, 1)) * (total - iters)

    shots_all = acc['hits'] + acc['near_misses'] + acc['misses']
    shots_win = window['hits'] + window['near_misses'] + window['misses']

    hr_all = 100 * acc['hits']        / max(shots_all, 1)
    nm_all = 100 * acc['near_misses'] / max(shots_all, 1)
    hr_win = 100 * window['hits']     / max(shots_win, 1)

    bar    = _bar(frac, 28)
    pct    = f"{frac*100:5.1f}%"

    print(f"  {bar} {pct}  {_fmt_num(iters)}/{_fmt_num(total)}  eta {_fmt_time(eta)}")
    print(f"  hit {hr_all:5.1f}% (recent {hr_win:5.1f}%)  near {nm_all:5.1f}%  "
          f"gen {neat_gen}  fit {neat_fit:.1f}  [{pattern}]")
    print()

def _footer(elapsed, acc, neat_gen, neat_fit, out):
    shots = acc['hits'] + acc['near_misses'] + acc['misses']
    hr    = 100 * acc['hits']        / max(shots, 1)
    nm    = 100 * acc['near_misses'] / max(shots, 1)
    print("╔" + "═" * W + "╗")
    print(f"║{'  TRAINING COMPLETE':^{W}}║")
    print("╠" + "═" * W + "╣")
    print(f"║  Time       : {_fmt_time(elapsed):<{W-15}}║")
    print(f"║  Hit rate   : {hr:.2f}%{'':<{W-22}}║")
    print(f"║  Near-miss  : {nm:.2f}%{'':<{W-22}}║")
    print(f"║  NEAT gen   : {neat_gen:<{W-15}}║")
    print(f"║  Best fit   : {neat_fit:.2f}{'':<{W-21}}║")
    print(f"║  Saved to   : {os.path.basename(out):<{W-15}}║")
    print("╚" + "═" * W + "╝")
    print()

# ── Main ─────────────────────────────────────────────────────────────────────

def pretrain(mode, total_iters, out_path, resume):
    pygame.init()

    _header(mode, total_iters, out_path)

    ai = EnemyAISystem(mode=mode)

    if resume and os.path.exists(out_path):
        try:
            with open(out_path) as f:
                ai.import_learned_data(json.load(f))
            print(f"  ▶  Resumed from {os.path.basename(out_path)}\n")
        except Exception as e:
            print(f"  ⚠  Could not load checkpoint ({e}), starting fresh.\n")
    else:
        print(f"  ▶  Starting fresh.\n")

    acc    = {'hits': 0, 'near_misses': 0, 'misses': 0}
    window = {'hits': 0, 'near_misses': 0, 'misses': 0}
    last_report     = 0
    last_checkpoint = 0
    start           = time.time()
    iters           = 0

    try:
        while iters < total_iters:
            pattern    = _pick(SCHEDULE)
            sim_player = SimulatedPlayer(pattern=pattern)
            batch      = min(BATCH_SIZE, total_iters - iters)

            results = ai.run_training_batch(pattern, batch, sim_player)

            for k in ('hits', 'near_misses', 'misses'):
                acc[k]    += results[k]
                window[k] += results[k]

            iters += batch

            neat_gen = ai.neat.generation      if ai.neat and not ai.neat._disabled else 0
            neat_fit = ai.neat._best_fitness   if ai.neat and not ai.neat._disabled else 0.0

            # Progress report
            if iters - last_report >= REPORT_EVERY or iters >= total_iters:
                _progress(iters, total_iters, acc, window,
                          time.time() - start, neat_gen, neat_fit, pattern)
                window      = {'hits': 0, 'near_misses': 0, 'misses': 0}
                last_report = iters

            # Checkpoint
            if iters - last_checkpoint >= CHECKPOINT_EVERY or iters >= total_iters:
                data = ai.export_learned_data()
                with open(out_path, "w") as f:
                    json.dump(data, f)
                last_checkpoint = iters

    except KeyboardInterrupt:
        print("\n\n  ⚠  Interrupted — saving checkpoint...\n")
        data = ai.export_learned_data()
        with open(out_path, "w") as f:
            json.dump(data, f)

    elapsed  = time.time() - start
    neat_gen = ai.neat.generation    if ai.neat and not ai.neat._disabled else 0
    neat_fit = ai.neat._best_fitness if ai.neat and not ai.neat._disabled else 0.0
    _footer(elapsed, acc, neat_gen, neat_fit, out_path)

    pygame.quit()

# ── CLI ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Pre-train Bit Blaster AI offline.")
    p.add_argument("--mode",      default="EVOLVED",
                   choices=["ADAPTIVE", "EVOLVED", "APEX"],
                   help="AI mode  (default: EVOLVED)")
    p.add_argument("--iters",     type=int, default=50_000,
                   help="Total iterations  (default: 50000)")
    p.add_argument("--out",       default="ai_pretrain.json",
                   help="Save file  (default: ai_pretrain.json)")
    p.add_argument("--no-resume", action="store_true",
                   help="Ignore existing checkpoint, start fresh")
    p.add_argument("--quick",     action="store_true",
                   help="Quick test run: 10k iters")
    args = p.parse_args()

    if args.quick:
        args.iters = 10_000

    pretrain(
        mode        = args.mode,
        total_iters = args.iters,
        out_path    = args.out,
        resume      = not args.no_resume,
    )
