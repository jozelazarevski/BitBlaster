"""
AI Training Camp — Full combat simulation with real-time visualization.
Run:  python ai_trainer.py

Shows live battlefield where AI enemies learn to aim at a simulated player.
Tracks hit rate, NEAT fitness, PPO entropy, and adaptive difficulty in real-time.
You can SEE the AI improving: bullets converge on player, hit rate climbs,
NEAT fitness increases, and adaptive pressure adjusts to player performance.

Controls:
  1-5    Switch movement pattern (Circle, Zigzag, Evasive, Random, Skilled)
  UP/DN  Change training speed (1x, 5x, 10x, 25x, 50x)
  M      Cycle AI mode (ADAPTIVE / EVOLVED / APEX)
  R      Reset AI to fresh state
  S      Save trained AI to game save file
  L      Load AI from game save file
  P      Pause / Resume training
  A      Toggle auto-pattern cycling
  ESC    Quit
"""

import pygame
import sys
import os
import math
import json
import random
import numpy as np

# Add parent dir to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from settings import (
    WIDTH, HEIGHT, AI_DIFFICULTY_MAP, AI_TRAIN_PATTERNS,
    AI_TRAIN_SIM_HIT_RADIUS, AI_TRAIN_SIM_NEAR_RADIUS,
    AI_TRAIN_SIM_BULLET_SPEED, AI_TRAIN_SIM_BULLET_LIFE,
    AI_ADAPT_PERF_SAMPLE_RATE, AI_ADAPT_UPDATE_INTERVAL,
    AI_HUD_MOOD_COLORS,
)
from enemy_ai import EnemyAISystem, SimulatedPlayer

# ─── Display Constants ───
_W = 1280
_H = 720
_BG = (8, 10, 18)
_PANEL_BG = (14, 18, 30)
_PANEL_BG2 = (10, 14, 24)
_BORDER = (40, 55, 80)
_BORDER2 = (30, 40, 60)
_TEXT = (220, 230, 245)
_DIM = (120, 135, 160)
_DIM2 = (80, 90, 110)
_ACCENT = (80, 180, 255)
_GREEN = (80, 255, 120)
_RED = (255, 80, 80)
_ORANGE = (255, 160, 50)
_GOLD = (255, 220, 80)
_PURPLE = (180, 120, 255)
_CYAN = (80, 220, 255)

_SPEEDS = [1, 5, 10, 25, 50]
_PATTERN_COLORS = {
    'CIRCLE': (100, 200, 255),
    'ZIGZAG': (255, 200, 100),
    'EVASIVE': (255, 100, 100),
    'RANDOM': (180, 180, 180),
    'SKILLED': (100, 255, 180),
}
_MODE_COLORS = {
    'ADAPTIVE': (100, 200, 255),
    'EVOLVED': (100, 255, 150),
    'APEX': (255, 180, 40),
}
_MODES = ['ADAPTIVE', 'EVOLVED', 'APEX']

# ─── Graph History ───
_MAX_HISTORY = 200  # data points to show

# ─── Battlefield sim ───
_BF_W = 640
_BF_H = 480
_N_ENEMIES = 6
_ENEMY_FIRE_INTERVAL = 30  # frames between shots per enemy
_GEN_SIZE = 300  # iters per generation (shorter = more graph data points)


class TrainingEnemy:
    """Visible training enemy that shoots at the sim player."""
    def __init__(self, eid, pos):
        self.eid = eid
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0)
        self.fire_cd = random.randint(0, _ENEMY_FIRE_INTERVAL)
        self.color = (200, 60, 60)
        self.radius = 10
        self.alive = True

    def update(self, player_pos):
        # Orbit around the center, slowly approach player
        _to_center = pygame.Vector2(_BF_W / 2, _BF_H / 2) - self.pos
        _to_player = player_pos - self.pos
        _orbit = pygame.Vector2(-_to_center.y, _to_center.x)
        if _orbit.length() > 0:
            _orbit = _orbit.normalize()
        _approach = pygame.Vector2(0, 0)
        if _to_player.length() > 150:
            _approach = _to_player.normalize() * 0.5
        self.vel = _orbit * 1.5 + _approach
        self.pos += self.vel
        # Keep in bounds
        self.pos.x = max(20, min(_BF_W - 20, self.pos.x))
        self.pos.y = max(20, min(_BF_H - 20, self.pos.y))
        self.fire_cd = max(0, self.fire_cd - 1)


class TrainingBullet:
    """Visible bullet in the training battlefield."""
    def __init__(self, pos, direction, eid):
        self.pos = pygame.Vector2(pos)
        self.dir = pygame.Vector2(direction)
        self.spd = AI_TRAIN_SIM_BULLET_SPEED
        self.life = AI_TRAIN_SIM_BULLET_LIFE
        self.eid = eid
        self.trail = [pygame.Vector2(pos)]
        self.hit = False
        self.near = False

    def update(self):
        self.pos += self.dir * self.spd
        self.life -= 1
        self.trail.append(pygame.Vector2(self.pos))
        if len(self.trail) > 8:
            self.trail.pop(0)
        return self.life > 0 and 0 < self.pos.x < _BF_W and 0 < self.pos.y < _BF_H


class TrainingVisualizer:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((_W, _H))
        pygame.display.set_caption("Bit Blaster AI Training Camp")
        self.clock = pygame.time.Clock()
        self.running = True
        self.paused = False
        self.auto_pattern = False
        self._auto_timer = 0

        # Fonts (cached)
        self.font_title = pygame.font.SysFont("Consolas", 26, bold=True)
        self.font_header = pygame.font.SysFont("Consolas", 18, bold=True)
        self.font_body = pygame.font.SysFont("Consolas", 14)
        self.font_small = pygame.font.SysFont("Consolas", 12)
        self.font_micro = pygame.font.SysFont("Consolas", 10)

        # State
        self.mode_idx = 0
        self.pattern_idx = 0
        self.speed_idx = 0  # start at 1x (real-time, visible)
        self.ai_system = EnemyAISystem(_MODES[self.mode_idx])
        self.sim_player = SimulatedPlayer(AI_TRAIN_PATTERNS[self.pattern_idx])
        self.sim_player.set_bounds(_BF_W, _BF_H)
        self.sim_player.pos = pygame.Vector2(_BF_W / 2, _BF_H / 2)

        # Visible entities
        self.enemies = []
        self.bullets = []
        self.hit_particles = []  # [(pos, vel, life, color)]
        self._spawn_enemies()

        # Counters
        self.total_iters = 0
        self.total_hits = 0
        self.total_near = 0
        self.total_miss = 0
        self.generation = 0

        # Rolling window stats (last N generations)
        self._rolling_hits = 0
        self._rolling_total = 0

        # History for graphs
        self.hit_rate_history = []
        self.near_rate_history = []
        self.neat_fitness_history = []
        self.ppo_entropy_history = []
        self.adaptive_pressure_history = []
        self.adaptive_mood_history = []
        self.hit_rate_moving_avg = []  # smoothed

        # Per-generation accumulators
        self._gen_hits = 0
        self._gen_near = 0
        self._gen_miss = 0
        self._gen_iters = 0

        # Sim combat state (for Adaptive learner)
        self._sim_hp = 1.0
        self._sim_combo = 0

        # FPS tracking
        self._fps = 60.0
        self._ips = 0
        self._last_ips_tick = pygame.time.get_ticks()
        self._last_ips_count = 0

        # Flash effects
        self._flash_alpha = 0
        self._flash_color = _GREEN

        # Status message
        self._status_msg = ""
        self._status_timer = 0
        self._status_color = _TEXT

        # Save file path
        self._save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "bit_blaster_save.json")

        # Battlefield surface (cached)
        self._bf_surf = pygame.Surface((_BF_W, _BF_H))
        # Flash overlay surface (cached, reused per frame)
        self._flash_surf = pygame.Surface((_BF_W, _BF_H), pygame.SRCALPHA)

        # NEAT genome assignments
        if self.ai_system.neat and not self.ai_system.neat._disabled:
            for e in self.enemies:
                self.ai_system.neat.assign_genome(e.eid)

    def _spawn_enemies(self):
        """Create N enemies in a ring around the battlefield center."""
        self.enemies = []
        for i in range(_N_ENEMIES):
            _angle = (i / _N_ENEMIES) * math.pi * 2
            _r = 180
            _x = _BF_W / 2 + math.cos(_angle) * _r
            _y = _BF_H / 2 + math.sin(_angle) * _r
            _eid = 0xBEEF0000 + i
            self.enemies.append(TrainingEnemy(_eid, (_x, _y)))

    def _set_status(self, msg, color=_TEXT, duration=120):
        self._status_msg = msg
        self._status_timer = duration
        self._status_color = color

    def run(self):
        while self.running:
            self._handle_events()
            if not self.paused:
                _speed = _SPEEDS[self.speed_idx]
                for _ in range(_speed):
                    self._sim_tick()
            self._draw()
            self.clock.tick(60)
        pygame.quit()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                    self.pattern_idx = min(event.key - pygame.K_1, len(AI_TRAIN_PATTERNS) - 1)
                    self.sim_player = SimulatedPlayer(AI_TRAIN_PATTERNS[self.pattern_idx])
                    self.sim_player.set_bounds(_BF_W, _BF_H)
                    self.sim_player.pos = pygame.Vector2(_BF_W / 2, _BF_H / 2)
                    self._set_status(f"Pattern: {AI_TRAIN_PATTERNS[self.pattern_idx]}", _GOLD)
                elif event.key == pygame.K_UP:
                    self.speed_idx = min(self.speed_idx + 1, len(_SPEEDS) - 1)
                    self._set_status(f"Speed: {_SPEEDS[self.speed_idx]}x", _ORANGE)
                elif event.key == pygame.K_DOWN:
                    self.speed_idx = max(self.speed_idx - 1, 0)
                    self._set_status(f"Speed: {_SPEEDS[self.speed_idx]}x", _ORANGE)
                elif event.key == pygame.K_m:
                    self.mode_idx = (self.mode_idx + 1) % len(_MODES)
                    self._rebuild_ai()
                    self._set_status(f"Mode: {_MODES[self.mode_idx]}", _MODE_COLORS.get(_MODES[self.mode_idx], _TEXT))
                elif event.key == pygame.K_r:
                    self._reset_ai()
                    self._set_status("AI RESET", _RED, 180)
                elif event.key == pygame.K_s:
                    self._save_ai()
                    self._set_status("AI SAVED", _GREEN, 180)
                elif event.key == pygame.K_l:
                    self._load_ai()
                    self._set_status("AI LOADED", _ACCENT, 180)
                elif event.key == pygame.K_p:
                    self.paused = not self.paused
                    self._set_status("PAUSED" if self.paused else "RUNNING", _GOLD)
                elif event.key == pygame.K_a:
                    self.auto_pattern = not self.auto_pattern
                    self._set_status("Auto-cycle ON" if self.auto_pattern else "Auto-cycle OFF", _CYAN)

    def _rebuild_ai(self):
        _old_data = self.ai_system.export_learned_data()
        self.ai_system = EnemyAISystem(_MODES[self.mode_idx])
        _old_data['mode'] = _MODES[self.mode_idx]
        self.ai_system.import_learned_data(_old_data)
        # Re-assign NEAT genomes
        if self.ai_system.neat and not self.ai_system.neat._disabled:
            for e in self.enemies:
                self.ai_system.neat.assign_genome(e.eid)

    def _reset_ai(self):
        self.ai_system = EnemyAISystem(_MODES[self.mode_idx])
        self.sim_player = SimulatedPlayer(AI_TRAIN_PATTERNS[self.pattern_idx])
        self.sim_player.set_bounds(_BF_W, _BF_H)
        self.sim_player.pos = pygame.Vector2(_BF_W / 2, _BF_H / 2)
        self._spawn_enemies()
        self.bullets.clear()
        self.hit_particles.clear()
        self.total_iters = 0
        self.total_hits = 0
        self.total_near = 0
        self.total_miss = 0
        self.generation = 0
        self._gen_hits = 0
        self._gen_near = 0
        self._gen_miss = 0
        self._gen_iters = 0
        self._sim_hp = 1.0
        self._sim_combo = 0
        self._rolling_hits = 0
        self._rolling_total = 0
        for h in [self.hit_rate_history, self.near_rate_history,
                   self.neat_fitness_history, self.ppo_entropy_history,
                   self.adaptive_pressure_history, self.adaptive_mood_history,
                   self.hit_rate_moving_avg]:
            h.clear()
        if self.ai_system.neat and not self.ai_system.neat._disabled:
            for e in self.enemies:
                self.ai_system.neat.assign_genome(e.eid)

    def _save_ai(self):
        try:
            _data = {}
            if os.path.exists(self._save_path):
                with open(self._save_path, 'r') as f:
                    _data = json.load(f)
            _data['ai_learned_data'] = {
                'ai_system': self.ai_system.export_learned_data(),
                'director': {
                    'mood': 'BALANCED', 'spawn': 1.0, 'hp': 1.0,
                    'aim': 1.0, 'pickup': 1.0,
                },
            }
            with open(self._save_path, 'w') as f:
                json.dump(_data, f)
        except Exception as e:
            self._set_status(f"Save failed: {e}", _RED)

    def _load_ai(self):
        try:
            if not os.path.exists(self._save_path):
                self._set_status("No save file found", _RED)
                return
            with open(self._save_path, 'r') as f:
                _data = json.load(f)
            _ai_data = _data.get('ai_learned_data', {}).get('ai_system', {})
            if _ai_data:
                _saved_mode = _ai_data.get('mode', 'ADAPTIVE')
                if _saved_mode in _MODES:
                    self.mode_idx = _MODES.index(_saved_mode)
                self.ai_system = EnemyAISystem(_MODES[self.mode_idx])
                self.ai_system.import_learned_data(_ai_data)
                if self.ai_system.neat and not self.ai_system.neat._disabled:
                    for e in self.enemies:
                        self.ai_system.neat.assign_genome(e.eid)
        except Exception as e:
            self._set_status(f"Load failed: {e}", _RED)

    def _sim_tick(self):
        """One frame of the training simulation."""
        self.total_iters += 1
        self._gen_iters += 1

        # Move sim player (scale to battlefield coords)
        self.sim_player.step()
        # Clamp to battlefield
        self.sim_player.pos.x = max(20, min(_BF_W - 20, self.sim_player.pos.x))
        self.sim_player.pos.y = max(20, min(_BF_H - 20, self.sim_player.pos.y))

        # Feed tracker
        self.ai_system.tracker.update(self.sim_player.pos)
        self.ai_system._frame += 1

        # Feed Adaptive learner with simulated combat data
        self.ai_system.tracker.set_hp_ratio(self._sim_hp)
        self.ai_system.tracker.set_combo(self._sim_combo)
        self.ai_system.tracker.set_wave_progress(
            min(1.0, self._gen_iters / max(_GEN_SIZE, 1)))

        # Periodic Adaptive sampling (every 60 frames)
        if self.ai_system.adaptive and self.ai_system._frame % AI_ADAPT_PERF_SAMPLE_RATE == 0:
            _dodge = self.ai_system.tracker._dodge_count / max(self.ai_system.tracker._shot_count, 1)
            _ks = 0.5
            if self.ai_system.tracker._kill_times:
                _ks = 300.0 / max(sum(self.ai_system.tracker._kill_times) / len(self.ai_system.tracker._kill_times), 1)
                _ks = max(0.0, min(1.0, _ks))
            self.ai_system.adaptive.record_performance(self._sim_hp, _dodge, self._sim_combo, _ks)

        # Periodic Adaptive weight update (every 300 frames)
        if self.ai_system.adaptive and self.ai_system._frame % AI_ADAPT_UPDATE_INTERVAL == 0:
            _meta = self.ai_system.tracker.get_meta_features()
            self.ai_system.adaptive.update(_meta)
            self.ai_system.tracker.reset_window()

        # PPO cleanup
        if self.ai_system.ppo and self.ai_system._frame % 60 == 0:
            self.ai_system.ppo._frame_counter = self.ai_system._frame
            self.ai_system.ppo.cleanup_pending()

        # Update enemies + fire
        for _e in self.enemies:
            _e.update(self.sim_player.pos)
            if _e.fire_cd <= 0:
                _e.fire_cd = _ENEMY_FIRE_INTERVAL
                _to_player = self.sim_player.pos - _e.pos
                if _to_player.length() < 10:
                    continue
                _shoot_dir = _to_player.normalize()
                _dist = _to_player.length()

                # Record shot for dodge rate
                self.ai_system.tracker.record_shot_at_player()

                # AI adjusts aim
                _adjusted, _shot_id = self.ai_system.adjust_aim(
                    _e.pos, self.sim_player.pos, _shoot_dir, _dist,
                    enemy_id=_e.eid)

                # NEAT fitness tick
                if self.ai_system.neat and not self.ai_system.neat._disabled:
                    _prox = max(0.0, 1.0 - _dist / 600.0)
                    self.ai_system.neat.record_fitness_event(_e.eid, 'survival_tick', _prox)

                # Notify sim player for reactive dodge
                self.sim_player.notify_incoming(_e.pos, _adjusted)

                # Spawn visible bullet with shot_id for PPO reward tracking
                _bullet = TrainingBullet(_e.pos, _adjusted, _e.eid)
                _bullet.shot_id = _shot_id
                self.bullets.append(_bullet)

        # Update bullets + collision detection
        _remaining = []
        for _b in self.bullets:
            _alive = _b.update()
            if not _alive:
                if not _b.hit and not _b.near:
                    self.ai_system.report_miss(enemy_id=_b.eid, shot_id=getattr(_b, 'shot_id', None))
                    self.total_miss += 1
                    self._gen_miss += 1
                continue
            _d = (_b.pos - self.sim_player.pos).length()
            if _d < AI_TRAIN_SIM_HIT_RADIUS and not _b.hit:
                _b.hit = True
                self.ai_system.report_hit(enemy_id=_b.eid, shot_id=getattr(_b, 'shot_id', None))
                self.total_hits += 1
                self._gen_hits += 1
                self._sim_hp = max(0.1, self._sim_hp - 0.05)
                self._sim_combo = 0
                # Hit particles
                for _ in range(8):
                    _pv = pygame.Vector2(random.uniform(-3, 3), random.uniform(-3, 3))
                    self.hit_particles.append((pygame.Vector2(_b.pos), _pv, 20, _RED))
                self._flash_alpha = 80
                self._flash_color = _RED
                continue  # bullet consumed
            elif _d < AI_TRAIN_SIM_NEAR_RADIUS and not _b.near and not _b.hit:
                _b.near = True
                self.ai_system.report_near_miss(enemy_id=_b.eid, shot_id=getattr(_b, 'shot_id', None))
                self.total_near += 1
                self._gen_near += 1
                self._sim_combo = min(self._sim_combo + 0.2, 8.0)
                # Near miss particles
                for _ in range(3):
                    _pv = pygame.Vector2(random.uniform(-2, 2), random.uniform(-2, 2))
                    self.hit_particles.append((pygame.Vector2(self.sim_player.pos), _pv, 12, _GOLD))
                # Don't consume - bullet continues
            _remaining.append(_b)
        self.bullets = _remaining

        # Update particles
        self.hit_particles = [(p + v, v * 0.9, l - 1, c)
                              for p, v, l, c in self.hit_particles if l > 0]

        # Simulate kills and HP regen
        if random.random() < 0.02:
            self.ai_system.tracker.record_kill(random.randint(60, 600))
            self._sim_combo = min(self._sim_combo + 1, 8.0)
        self._sim_hp = min(1.0, self._sim_hp + 0.001)

        # Flash decay
        self._flash_alpha = max(0, self._flash_alpha - 4)

        # Auto-pattern cycling
        if self.auto_pattern:
            self._auto_timer += 1
            if self._auto_timer > 3000:  # switch every ~50s at 1x
                self._auto_timer = 0
                self.pattern_idx = (self.pattern_idx + 1) % len(AI_TRAIN_PATTERNS)
                self.sim_player = SimulatedPlayer(AI_TRAIN_PATTERNS[self.pattern_idx])
                self.sim_player.set_bounds(_BF_W, _BF_H)
                self.sim_player.pos = pygame.Vector2(_BF_W / 2, _BF_H / 2)

        # Generation boundary
        if self._gen_iters >= _GEN_SIZE:
            self._end_generation()

    def _end_generation(self):
        """Record stats and evolve AI at generation boundary."""
        self.generation += 1
        _total = max(1, self._gen_hits + self._gen_near + self._gen_miss)
        _hr = self._gen_hits / _total
        _nr = self._gen_near / _total

        self.hit_rate_history.append(_hr)
        self.near_rate_history.append(_nr)

        # Rolling average (last 10 gens)
        _window = self.hit_rate_history[-10:]
        self.hit_rate_moving_avg.append(sum(_window) / len(_window))

        # NEAT fitness
        if self.ai_system.neat and not self.ai_system.neat._disabled:
            self.neat_fitness_history.append(self.ai_system.neat._best_fitness)
        else:
            self.neat_fitness_history.append(0)

        # PPO entropy
        if self.ai_system.ppo:
            self.ppo_entropy_history.append(self.ai_system.ppo._avg_entropy)
        else:
            self.ppo_entropy_history.append(0)

        # Adaptive pressure
        if self.ai_system.adaptive:
            _m = self.ai_system.adaptive.get_multipliers()
            _p = (_m['spawn'] + _m['hp'] + _m['aim']) / 3.0
            self.adaptive_pressure_history.append(_p)
            self.adaptive_mood_history.append(self.ai_system.adaptive._mood)
        else:
            self.adaptive_pressure_history.append(1.0)
            self.adaptive_mood_history.append('OFF')

        # Trim histories
        for h in [self.hit_rate_history, self.near_rate_history,
                   self.neat_fitness_history, self.ppo_entropy_history,
                   self.adaptive_pressure_history, self.adaptive_mood_history,
                   self.hit_rate_moving_avg]:
            while len(h) > _MAX_HISTORY:
                h.pop(0)

        # Trigger NEAT evolution
        if self.ai_system.neat and not self.ai_system.neat._disabled:
            self.ai_system.neat.end_wave()
            # Re-assign genomes to enemies
            for e in self.enemies:
                self.ai_system.neat.assign_genome(e.eid)

        # PPO update if buffer full
        if self.ai_system.ppo and len(self.ai_system.ppo.buffer) >= self.ai_system.ppo.batch_size:
            self.ai_system.ppo.update()

        self._gen_hits = 0
        self._gen_near = 0
        self._gen_miss = 0
        self._gen_iters = 0

    def _draw(self):
        self.screen.fill(_BG)

        # Layout: left = battlefield (640), right top = stats (640x280), right bottom = graphs (640x440)
        _bf_x = 0
        _bf_y = 0
        _right_x = _BF_W + 2
        _right_w = _W - _right_x
        _stats_h = 300
        _graph_h = _H - _stats_h

        # Battlefield
        self._draw_battlefield(_bf_x, _bf_y, _BF_W, _BF_H)

        # Bottom bar under battlefield
        self._draw_bottom_bar(_bf_x, _BF_H, _BF_W, _H - _BF_H)

        # Right: Stats
        self._draw_stats_panel(_right_x, 0, _right_w, _stats_h)

        # Right: Graphs
        self._draw_graphs(_right_x, _stats_h, _right_w, _graph_h)

        # Status message overlay
        if self._status_timer > 0:
            self._status_timer -= 1
            _alpha = min(255, self._status_timer * 4)
            _ss = self.font_title.render(self._status_msg, True, self._status_color)
            self.screen.blit(_ss, (_W // 2 - _ss.get_width() // 2, 10))

        # Paused overlay
        if self.paused:
            _ps = self.font_title.render("PAUSED", True, _GOLD)
            self.screen.blit(_ps, (_BF_W // 2 - _ps.get_width() // 2, _BF_H // 2 - 14))

        # IPS tracking
        _now = pygame.time.get_ticks()
        if _now - self._last_ips_tick >= 1000:
            self._ips = self.total_iters - self._last_ips_count
            self._last_ips_count = self.total_iters
            self._last_ips_tick = _now
            self._fps = self.clock.get_fps()

        pygame.display.flip()

    def _draw_battlefield(self, x, y, w, h):
        """Real-time battlefield showing enemies, bullets, and sim player."""
        self._bf_surf.fill((4, 6, 12))

        # Grid
        for gx in range(0, w, 80):
            pygame.draw.line(self._bf_surf, (12, 15, 22), (gx, 0), (gx, h), 1)
        for gy in range(0, h, 80):
            pygame.draw.line(self._bf_surf, (12, 15, 22), (0, gy), (w, gy), 1)

        # Hit zone indicators (faint circles around player)
        _pp = self.sim_player.pos
        pygame.draw.circle(self._bf_surf, (20, 8, 8), (int(_pp.x), int(_pp.y)),
                           int(AI_TRAIN_SIM_NEAR_RADIUS), 1)
        pygame.draw.circle(self._bf_surf, (30, 10, 10), (int(_pp.x), int(_pp.y)),
                           int(AI_TRAIN_SIM_HIT_RADIUS), 1)

        # Bullet trails and bullets
        for _b in self.bullets:
            # Trail
            if len(_b.trail) >= 2:
                for i in range(len(_b.trail) - 1):
                    _a = max(30, int(200 * (i / len(_b.trail))))
                    _tc = (min(255, _a + 20), _a // 3, _a // 4) if not _b.near else (_a, _a, _a // 2)
                    _p1 = (int(_b.trail[i].x), int(_b.trail[i].y))
                    _p2 = (int(_b.trail[i + 1].x), int(_b.trail[i + 1].y))
                    pygame.draw.line(self._bf_surf, _tc, _p1, _p2, 1)
            # Bullet head
            _bc = _GREEN if _b.hit else (_GOLD if _b.near else (255, 100, 80))
            pygame.draw.circle(self._bf_surf, _bc,
                               (int(_b.pos.x), int(_b.pos.y)), 3)

        # Enemies
        for _e in self.enemies:
            # Body
            pygame.draw.circle(self._bf_surf, _e.color,
                               (int(_e.pos.x), int(_e.pos.y)), _e.radius)
            pygame.draw.circle(self._bf_surf, (255, 120, 120),
                               (int(_e.pos.x), int(_e.pos.y)), _e.radius, 1)
            # Aim line (shows where AI is aiming)
            _to_player = self.sim_player.pos - _e.pos
            if _to_player.length() > 10:
                _aim_dir = _to_player.normalize()
                _aim_end = _e.pos + _aim_dir * 30
                pygame.draw.line(self._bf_surf, (200, 80, 80),
                                 (int(_e.pos.x), int(_e.pos.y)),
                                 (int(_aim_end.x), int(_aim_end.y)), 1)

        # Sim player
        _pat_col = _PATTERN_COLORS.get(AI_TRAIN_PATTERNS[self.pattern_idx], _TEXT)
        # Movement trail
        if self.sim_player.vel.length() > 0.3:
            _trail_end = _pp - self.sim_player.vel * 6
            pygame.draw.line(self._bf_surf,
                             (_pat_col[0] // 3, _pat_col[1] // 3, _pat_col[2] // 3),
                             (int(_pp.x), int(_pp.y)),
                             (int(_trail_end.x), int(_trail_end.y)), 2)
        # Player body
        pygame.draw.circle(self._bf_surf, _pat_col, (int(_pp.x), int(_pp.y)), 8)
        pygame.draw.circle(self._bf_surf, (255, 255, 255), (int(_pp.x), int(_pp.y)), 8, 1)
        # HP bar above player
        _hp_w = 30
        _hp_h = 3
        _hp_x = int(_pp.x) - _hp_w // 2
        _hp_y = int(_pp.y) - 16
        pygame.draw.rect(self._bf_surf, (40, 20, 20), (_hp_x, _hp_y, _hp_w, _hp_h))
        pygame.draw.rect(self._bf_surf, _GREEN if self._sim_hp > 0.5 else _RED,
                         (_hp_x, _hp_y, int(_hp_w * self._sim_hp), _hp_h))

        # Hit particles
        for _p, _v, _l, _c in self.hit_particles:
            _alpha = min(1.0, _l / 10.0)
            _pc = (int(_c[0] * _alpha), int(_c[1] * _alpha), int(_c[2] * _alpha))
            pygame.draw.circle(self._bf_surf, _pc, (int(_p.x), int(_p.y)), 2)

        # Flash overlay (reuse cached surface)
        if self._flash_alpha > 0:
            self._flash_surf.fill((*self._flash_color, self._flash_alpha))
            self._bf_surf.blit(self._flash_surf, (0, 0))

        # Border
        pygame.draw.rect(self._bf_surf, _BORDER, (0, 0, w, h), 1)

        self.screen.blit(self._bf_surf, (x, y))

    def _draw_bottom_bar(self, x, y, w, h):
        """Controls and quick stats below battlefield."""
        pygame.draw.rect(self.screen, _PANEL_BG, (x, y, w, h))
        pygame.draw.rect(self.screen, _BORDER, (x, y, w, h), 1)

        _lx = x + 10
        _ly = y + 6

        # Mode badge
        _mode = _MODES[self.mode_idx]
        _mc = _MODE_COLORS.get(_mode, _TEXT)
        _ms = self.font_header.render(f"MODE: {_mode}", True, _mc)
        self.screen.blit(_ms, (_lx, _ly))
        _lx += _ms.get_width() + 20

        # Pattern badge
        _pat = AI_TRAIN_PATTERNS[self.pattern_idx]
        _pc = _PATTERN_COLORS.get(_pat, _TEXT)
        _ps = self.font_header.render(f"PATTERN: {_pat}", True, _pc)
        self.screen.blit(_ps, (_lx, _ly))
        _lx += _ps.get_width() + 20

        # Speed badge
        _spd = _SPEEDS[self.speed_idx]
        _ss = self.font_header.render(f"{_spd}x", True, _ORANGE)
        self.screen.blit(_ss, (_lx, _ly))
        _lx += _ss.get_width() + 20

        # Gen counter
        _gs = self.font_header.render(f"GEN {self.generation}", True, _ACCENT)
        self.screen.blit(_gs, (_lx, _ly))
        _lx += _gs.get_width() + 20

        # IPS
        _is = self.font_body.render(f"{self._ips:,} iter/s", True, _DIM)
        self.screen.blit(_is, (_lx, _ly + 3))

        # Controls row 2
        _ly += 24
        _lx = x + 10
        _controls = [
            ("[1-5] Pattern", _DIM2), ("[UP/DN] Speed", _DIM2),
            ("[M] Mode", _DIM2), ("[R] Reset", _DIM2),
            ("[S] Save", _DIM2), ("[L] Load", _DIM2),
            ("[P] Pause", _DIM2), ("[A] Auto-cycle", _DIM2),
        ]
        for _ct, _cc in _controls:
            _cs = self.font_small.render(_ct, True, _cc)
            self.screen.blit(_cs, (_lx, _ly))
            _lx += _cs.get_width() + 12

        # Hit rate quick display
        _total_shots = max(1, self.total_hits + self.total_near + self.total_miss)
        _hr = self.total_hits / _total_shots
        _ly += 20
        _lx = x + 10
        _hrc = _GREEN if _hr > 0.15 else (_ORANGE if _hr > 0.05 else _RED)
        _hrs = self.font_header.render(f"Hit Rate: {_hr * 100:.1f}%", True, _hrc)
        self.screen.blit(_hrs, (_lx, _ly))
        _lx += _hrs.get_width() + 30
        _nr = self.total_near / _total_shots
        _nrs = self.font_body.render(f"Near: {_nr * 100:.1f}%", True, _GOLD)
        self.screen.blit(_nrs, (_lx, _ly + 3))
        _lx += _nrs.get_width() + 20
        _combo_s = self.font_body.render(f"Combo: {self._sim_combo:.1f}", True, _CYAN)
        self.screen.blit(_combo_s, (_lx, _ly + 3))

        # Auto-pattern indicator
        if self.auto_pattern:
            _as = self.font_small.render("AUTO", True, _CYAN)
            self.screen.blit(_as, (x + w - _as.get_width() - 10, y + 8))

        # Mood
        if self.adaptive_mood_history:
            _mood = self.adaptive_mood_history[-1]
            _mood_col = AI_HUD_MOOD_COLORS.get(_mood, (180, 180, 180))
            _mood_s = self.font_header.render(f"Mood: {_mood}", True, _mood_col)
            self.screen.blit(_mood_s, (x + w - _mood_s.get_width() - 10, _ly))

    def _draw_stats_panel(self, x, y, w, h):
        """AI layer details panel."""
        pygame.draw.rect(self.screen, _PANEL_BG, (x, y, w, h))
        pygame.draw.rect(self.screen, _BORDER, (x, y, w, h), 1)
        pygame.draw.rect(self.screen, _ACCENT, (x, y, w, 3))

        _y = y + 8
        _ts = self.font_title.render("AI TRAINING CAMP", True, _GOLD)
        self.screen.blit(_ts, (x + w // 2 - _ts.get_width() // 2, _y))
        _y += 32

        # Split into two columns
        _col_w = (w - 20) // 2
        _lx = x + 8
        _rx = x + _col_w + 12

        # Left column: Counters
        _stats_left = [
            ("Iterations", f"{self.total_iters:,}", _TEXT),
            ("Generations", f"{self.generation}", _ACCENT),
            ("Total Hits", f"{self.total_hits:,}", _GREEN),
            ("Total Near", f"{self.total_near:,}", _GOLD),
            ("Total Miss", f"{self.total_miss:,}", _RED),
            ("Sim HP", f"{self._sim_hp:.0%}", _GREEN if self._sim_hp > 0.5 else _RED),
            ("Combo", f"{self._sim_combo:.1f}x", _CYAN),
        ]
        _sy = _y
        for _label, _val, _col in _stats_left:
            _ls = self.font_body.render(_label, True, _DIM)
            _vs = self.font_body.render(_val, True, _col)
            self.screen.blit(_ls, (_lx, _sy))
            self.screen.blit(_vs, (_lx + _col_w - _vs.get_width() - 4, _sy))
            _sy += 17

        # Right column: AI layer stats
        _sy = _y
        _ai_hud = self.ai_system.get_hud_info()
        if _ai_hud.get('active'):
            _al = self.font_header.render("AI Layers", True, _ACCENT)
            self.screen.blit(_al, (_rx, _sy))
            _sy += 20
            for _ml, _mv, _mc in _ai_hud.get('lines', []):
                _mls = self.font_body.render(_ml, True, _DIM)
                _mvs = self.font_body.render(str(_mv), True, _mc)
                self.screen.blit(_mls, (_rx, _sy))
                self.screen.blit(_mvs, (_rx + _col_w - _mvs.get_width() - 4, _sy))
                _sy += 16

        # Adaptive multiplier bars (below both columns)
        _bar_y = _y + max(len(_stats_left), len(_ai_hud.get('lines', [])) + 1) * 17 + 8
        if self.ai_system.adaptive and _bar_y < y + h - 30:
            _m = self.ai_system.adaptive.get_multipliers()
            _bar_x = x + 8
            _bar_w = w - 16
            _bar_h = 10
            for _mk, _mv in _m.items():
                if _bar_y + _bar_h + 6 > y + h:
                    break
                pygame.draw.rect(self.screen, (20, 25, 40), (_bar_x, _bar_y, _bar_w, _bar_h), 0, 3)
                _center = _bar_w // 2
                if _mv >= 1.0:
                    _fw = int(min((_mv - 1.0) / 0.5 * _center, _center))
                    if _fw > 0:
                        pygame.draw.rect(self.screen, _ORANGE,
                                         (_bar_x + _center, _bar_y, _fw, _bar_h), 0, 3)
                else:
                    _fw = int(min((1.0 - _mv) / 0.5 * _center, _center))
                    if _fw > 0:
                        pygame.draw.rect(self.screen, _ACCENT,
                                         (_bar_x + _center - _fw, _bar_y, _fw, _bar_h), 0, 3)
                pygame.draw.line(self.screen, _TEXT, (_bar_x + _center, _bar_y),
                                 (_bar_x + _center, _bar_y + _bar_h), 1)
                pygame.draw.rect(self.screen, _BORDER, (_bar_x, _bar_y, _bar_w, _bar_h), 1, 3)
                _mks = self.font_small.render(f"{_mk}: {_mv:.2f}", True, _TEXT)
                self.screen.blit(_mks, (_bar_x + 3, _bar_y - 1))
                _bar_y += _bar_h + 6

    def _draw_graphs(self, x, y, w, h):
        """4 stacked graphs showing training progress."""
        pygame.draw.rect(self.screen, _PANEL_BG2, (x, y, w, h))
        pygame.draw.rect(self.screen, _BORDER, (x, y, w, h), 1)

        _pad = 8
        _graph_h = (h - 20) // 4
        _gw = w - _pad * 2
        _gy = y + 6

        # Graph 1: Hit Rate + Moving Average
        self._draw_graph(x + _pad, _gy, _gw, _graph_h,
                         "Hit Rate (green) + Moving Avg (cyan)",
                         [(self.hit_rate_history, _GREEN, "Hit"),
                          (self.hit_rate_moving_avg, _CYAN, "Avg"),
                          (self.near_rate_history, _GOLD, "Near")],
                         y_range=(0, 0.5), y_format=lambda v: f"{v*100:.0f}%")
        _gy += _graph_h + 4

        # Graph 2: NEAT Best Fitness
        self._draw_graph(x + _pad, _gy, _gw, _graph_h,
                         "NEAT Best Fitness",
                         [(self.neat_fitness_history, (100, 255, 150), "Fitness")],
                         y_range=None, y_format=lambda v: f"{v:.0f}")
        _gy += _graph_h + 4

        # Graph 3: PPO Entropy
        self._draw_graph(x + _pad, _gy, _gw, _graph_h,
                         "PPO Policy Entropy",
                         [(self.ppo_entropy_history, (255, 180, 40), "Entropy")],
                         y_range=None, y_format=lambda v: f"{v:.2f}")
        _gy += _graph_h + 4

        # Graph 4: Adaptive Pressure
        self._draw_graph(x + _pad, _gy, _gw, _graph_h,
                         "Adaptive Pressure",
                         [(self.adaptive_pressure_history, (100, 200, 255), "Pressure")],
                         y_range=(0.5, 1.5), y_format=lambda v: f"{v:.2f}")

    def _draw_graph(self, x, y, w, h, title, series, y_range=None, y_format=None):
        """Draw a line graph."""
        pygame.draw.rect(self.screen, (12, 16, 26), (x, y, w, h), 0, 3)
        pygame.draw.rect(self.screen, _BORDER2, (x, y, w, h), 1, 3)

        _ts = self.font_small.render(title, True, _DIM)
        self.screen.blit(_ts, (x + 4, y + 1))

        _gx = x + 36
        _gy = y + 14
        _gw = w - 42
        _gh = h - 20

        if _gh < 8 or _gw < 10:
            return

        # Y range
        _all_vals = []
        for data, _, _ in series:
            _all_vals.extend(data)
        if y_range:
            _ymin, _ymax = y_range
        elif _all_vals:
            _ymin = min(_all_vals) * 0.9
            _ymax = max(_all_vals) * 1.1
            if _ymax - _ymin < 0.01:
                _ymin -= 0.5
                _ymax += 0.5
        else:
            _ymin, _ymax = 0, 1

        # Grid
        for i in range(3):
            _frac = i / 2
            _ly = int(_gy + _gh * (1 - _frac))
            pygame.draw.line(self.screen, (20, 24, 36), (_gx, _ly), (_gx + _gw, _ly), 1)
            _val = _ymin + (_ymax - _ymin) * _frac
            _label = y_format(_val) if y_format else f"{_val:.1f}"
            _ls = self.font_micro.render(_label, True, _DIM2)
            self.screen.blit(_ls, (_gx - _ls.get_width() - 2, _ly - 5))

        # Series
        for data, color, label in series:
            if len(data) < 2:
                continue
            _n = len(data)
            _points = []
            for i, v in enumerate(data):
                _px = _gx + int(i / max(_n - 1, 1) * _gw)
                _py = _gy + int((1 - (v - _ymin) / max(_ymax - _ymin, 0.001)) * _gh)
                _py = max(_gy, min(_gy + _gh, _py))
                _points.append((_px, _py))
            if len(_points) >= 2:
                pygame.draw.lines(self.screen, color, False, _points, 2)
            if data:
                _cv = data[-1]
                _cvs = self.font_micro.render(
                    f"{label}: {y_format(_cv) if y_format else f'{_cv:.2f}'}", True, color)
                self.screen.blit(_cvs, (_gx + _gw - _cvs.get_width(), y + 1))


if __name__ == "__main__":
    try:
        TrainingVisualizer().run()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"\nERROR: {e}")
        print("Press Enter to exit...")
        input()
