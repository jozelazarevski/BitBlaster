"""
3-Layer Enemy AI System
========================
Three independent ML layers controlling different abstraction levels:

  Layer 1: Adaptive Learning  (macro)  — MLP trained online via numerical gradient
           Controls game difficulty: spawn rate, enemy HP, aim effectiveness, pickups
           Optimizes for player "flow state" (engaged but not frustrated)

  Layer 2: NEAT Neuro Evolution (meso) — neat-python library
           Evolves neural network topologies controlling enemy squad tactics
           Outputs: aggression, aim lead, coordination, retreat threshold, fire rate

  Layer 3: PPO Reinforcement Learning (micro) — Actor-Critic with clipped objective
           Individual enemy aim adjustment with 9 discrete angle offsets
           Proper advantage estimation (GAE) and stable policy updates

Mode mapping (tied to difficulty):
  OFF       — nothing active (RECON difficulty)
  ADAPTIVE  — Layer 1 only (STRIKE difficulty)
  EVOLVED   — Layers 1 + 2 (OVERKILL difficulty)
  APEX      — All 3 layers (EXTINCTION difficulty)

Dependencies: numpy, neat-python, pygame
"""

import math
import random
import os
import numpy as np
import pygame

try:
    import neat
    NEAT_AVAILABLE = True
except ImportError:
    NEAT_AVAILABLE = False

from settings import (
    AI_SAVE_KEY, AI_DIFFICULTY_MAP,
    AI_ADAPT_UPDATE_INTERVAL, AI_ADAPT_PERF_SAMPLE_RATE, AI_ADAPT_LR,
    AI_ADAPT_HIDDEN, AI_ADAPT_GRADIENT_SUBSET,
    AI_ADAPT_SPAWN_RANGE, AI_ADAPT_HP_RANGE, AI_ADAPT_AIM_RANGE, AI_ADAPT_PICKUP_RANGE,
    AI_ADAPT_FLOW_HP_TARGET, AI_ADAPT_FLOW_DODGE_TARGET,
    AI_PPO_FEATURES, AI_PPO_HIDDEN, AI_PPO_ACTIONS, AI_PPO_OFFSETS,
    AI_PPO_CLIP_EPSILON, AI_PPO_ACTOR_LR, AI_PPO_CRITIC_LR,
    AI_PPO_GAMMA, AI_PPO_GAE_LAMBDA, AI_PPO_ENTROPY_COEFF,
    AI_PPO_EPOCHS, AI_PPO_BATCH_SIZE, AI_PPO_BUFFER_SIZE,
    AI_PPO_HIT_REWARD, AI_PPO_NEAR_MISS_REWARD, AI_PPO_MISS_PENALTY, AI_PPO_DODGE_REWARD,
    AI_HUD_ADAPTIVE_COLOR, AI_HUD_NEAT_COLOR, AI_HUD_PPO_COLOR, AI_HUD_MOOD_COLORS,
    AI_TRAIN_SIM_HIT_RADIUS, AI_TRAIN_SIM_NEAR_RADIUS,
    AI_TRAIN_SIM_BULLET_SPEED, AI_TRAIN_SIM_BULLET_LIFE,
    WIDTH, HEIGHT,
)


# ════════════════════════════════════════════════════════════════
#  Math Utilities
# ════════════════════════════════════════════════════════════════

def _sigmoid(x):
    x = np.clip(x, -20, 20)
    return 1.0 / (1.0 + np.exp(-x))


def _softmax(x):
    x = np.asarray(x, dtype=np.float64)
    x = x - np.max(x)
    e = np.exp(x)
    return e / (np.sum(e) + 1e-10)


def _xavier_init(fan_in, fan_out):
    """Xavier/Glorot uniform initialization."""
    limit = math.sqrt(6.0 / (fan_in + fan_out))
    return np.random.uniform(-limit, limit, (fan_in, fan_out))


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


# ════════════════════════════════════════════════════════════════
#  Player Tracker — shared observation layer
# ════════════════════════════════════════════════════════════════

_DIR_NAMES = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
_DIR_ANGLES = [math.pi / 2, math.pi / 4, 0, -math.pi / 4,
               -math.pi / 2, -3 * math.pi / 4, math.pi, 3 * math.pi / 4]


class PlayerTracker:
    """Tracks player position, velocity, acceleration, dodge events.
    Produces 16-feature vectors for PPO, 8-feature for NEAT, 8 meta-features for Adaptive.
    """

    def __init__(self):
        self.player_pos = pygame.Vector2(640, 360)
        self.player_vel = pygame.Vector2(0, 0)
        self._prev_pos = pygame.Vector2(640, 360)
        self._prev_vel = pygame.Vector2(0, 0)
        self.player_speed = 0.0
        self._accel_mag = 0.0

        # 8-direction tracking
        self._dir_counts = np.zeros(8, dtype=np.float64)
        self._dir_decay_timer = 0

        # Dodge detection
        self._dodge_events = []
        self.dodge_bias = pygame.Vector2(0, 0)

        # Rolling performance stats (300-frame windows)
        self._hp_samples = []
        self._dodge_count = 0
        self._shot_count = 0
        self._hit_count = 0
        self._kill_times = []
        self._combo_samples = []

        # Externally set state
        self._hp_ratio = 1.0
        self._combo = 0.0
        self._wave_progress = 0.0
        self._threat_density = 0.0
        self._nearby_allies = 0

        self._frame = 0

    def update(self, player_pos, screen_w=1280, screen_h=720):
        self._prev_vel = pygame.Vector2(self.player_vel)
        self._prev_pos = pygame.Vector2(self.player_pos)
        self.player_pos = pygame.Vector2(player_pos)
        self.player_vel = self.player_pos - self._prev_pos
        self.player_speed = self.player_vel.length()

        # Acceleration
        _accel = self.player_vel - self._prev_vel
        self._accel_mag = _accel.length()

        # Direction counting
        if self.player_speed > 0.5:
            _angle = math.atan2(-self.player_vel.y, self.player_vel.x)
            _best_dir = 0
            _best_dot = -2
            for i, da in enumerate(_DIR_ANGLES):
                _d = math.cos(_angle - da)
                if _d > _best_dot:
                    _best_dot = _d
                    _best_dir = i
            self._dir_counts[_best_dir] += 1

        # Decay direction counts
        self._dir_decay_timer += 1
        if self._dir_decay_timer >= 60:
            self._dir_decay_timer = 0
            self._dir_counts *= 0.92

        # Dodge detection (sharp acceleration)
        if self._accel_mag > 3.0:
            self._dodge_events.append(pygame.Vector2(self.player_vel))
            if len(self._dodge_events) > 20:
                self._dodge_events = self._dodge_events[-20:]

        # Dodge bias (average of recent dodge directions)
        if self._dodge_events:
            _bx = sum(d.x for d in self._dodge_events[-5:])
            _by = sum(d.y for d in self._dodge_events[-5:])
            _blen = math.sqrt(_bx * _bx + _by * _by)
            if _blen > 0.01:
                self.dodge_bias = pygame.Vector2(_bx / _blen, _by / _blen)
            else:
                self.dodge_bias = pygame.Vector2(0, 0)

        self._frame += 1

    def get_features(self, enemy_pos, screen_w=1280, screen_h=720):
        """16 normalized features for PPO."""
        _dx = (self.player_pos.x - enemy_pos.x) / screen_w
        _dy = (self.player_pos.y - enemy_pos.y) / screen_h
        _speed = min(self.player_speed / 8.0, 1.0)
        _diff = self.player_pos - enemy_pos
        _dist = min(_diff.length() / 600.0, 1.0)
        _vx = _clamp(self.player_vel.x / 8.0, -1, 1)
        _vy = _clamp(self.player_vel.y / 8.0, -1, 1)
        _dbx = self.dodge_bias.x
        _dby = self.dodge_bias.y
        _accel = min(self._accel_mag / 5.0, 1.0)

        # Direction entropy (how predictable is movement)
        _total = np.sum(self._dir_counts) + 1e-10
        _probs = self._dir_counts / _total
        _entropy = -np.sum(_probs * np.log(_probs + 1e-10)) / math.log(8)

        # Avg dodge interval
        _dodge_int = 1.0
        if len(self._dodge_events) >= 2:
            _dodge_int = min(len(self._dodge_events) / 20.0, 1.0)

        # Movement consistency (how much player sticks to dominant direction)
        _consistency = 1.0 - _entropy if _entropy > 0 else 1.0

        return [_dx, _dy, _speed, _dist, _vx, _vy, _dbx, _dby,
                _accel, _entropy, _dodge_int, self._hp_ratio,
                min(self._combo / 5.0, 1.0), self._wave_progress,
                _consistency, min(self._threat_density / 10.0, 1.0)]

    def get_neat_features(self, enemy_pos, enemy_hp_ratio=1.0):
        """8 features for NEAT."""
        _dx = _clamp((self.player_pos.x - enemy_pos.x) / 600.0, -1, 1)
        _dy = _clamp((self.player_pos.y - enemy_pos.y) / 600.0, -1, 1)
        _speed = min(self.player_speed / 8.0, 1.0)
        _diff = self.player_pos - enemy_pos
        _dist = min(_diff.length() / 600.0, 1.0)
        _vx = _clamp(self.player_vel.x / 8.0, -1, 1)
        _vy = _clamp(self.player_vel.y / 8.0, -1, 1)
        return [_dx, _dy, _speed, _dist, _vx, _vy, enemy_hp_ratio,
                min(self._nearby_allies / 5.0, 1.0)]

    def get_meta_features(self):
        """8 aggregated features for AdaptiveLearner."""
        # HP trend (are they staying healthy?)
        _hp_trend = 0.0
        if len(self._hp_samples) >= 10:
            _mid = len(self._hp_samples) // 2
            _first = sum(self._hp_samples[:_mid]) / max(_mid, 1)
            _second = sum(self._hp_samples[_mid:]) / max(len(self._hp_samples) - _mid, 1)
            _hp_trend = _clamp(_second - _first, -1, 1)

        # Dodge rate
        _dodge_rate = self._dodge_count / max(self._shot_count, 1)

        # Kill efficiency (kills per second proxy)
        _kill_speed = 0.5
        if self._kill_times:
            _avg_lt = sum(self._kill_times) / len(self._kill_times)
            _kill_speed = _clamp(300.0 / max(_avg_lt, 1), 0, 1)

        # Accuracy proxy
        _acc = self._hit_count / max(self._shot_count, 1)

        # Combo average
        _combo_avg = 0.0
        if self._combo_samples:
            _combo_avg = sum(self._combo_samples) / len(self._combo_samples)

        # Direction entropy
        _total = np.sum(self._dir_counts) + 1e-10
        _probs = self._dir_counts / _total
        _entropy = -np.sum(_probs * np.log(_probs + 1e-10)) / math.log(8)

        # Movement predictability
        _predictability = 1.0 - _entropy

        # Engagement (combo * dodge avoidance * survival)
        _engagement = min(1.0, _combo_avg / 3.0 * (1.0 - _dodge_rate) * self._hp_ratio)

        return [_hp_trend, _dodge_rate, _kill_speed, _acc,
                min(_combo_avg / 5.0, 1.0), _entropy, _predictability, _engagement]

    # --- External setters ---
    def set_hp_ratio(self, ratio):
        self._hp_ratio = _clamp(ratio, 0, 1)
        self._hp_samples.append(self._hp_ratio)
        if len(self._hp_samples) > 60:
            self._hp_samples = self._hp_samples[-60:]

    def set_combo(self, combo):
        self._combo = combo
        self._combo_samples.append(combo)
        if len(self._combo_samples) > 30:
            self._combo_samples = self._combo_samples[-30:]

    def set_wave_progress(self, progress):
        self._wave_progress = _clamp(progress, 0, 1)

    def set_threat_density(self, count):
        self._threat_density = count

    def set_nearby_allies(self, count):
        self._nearby_allies = count

    def record_dodge(self):
        self._dodge_count += 1

    def record_kill(self, lifetime_frames):
        self._kill_times.append(lifetime_frames)
        if len(self._kill_times) > 20:
            self._kill_times = self._kill_times[-20:]

    def record_shot_at_player(self):
        self._shot_count += 1

    def record_player_hit(self):
        self._hit_count += 1

    def reset_window(self):
        """Soft reset: keep recent data so the next window isn't empty.
        Only halve counters and trim buffers instead of wiping everything.
        """
        # Halve counters so the ratio stays meaningful but biases toward recent
        self._dodge_count = max(0, self._dodge_count // 2)
        self._shot_count = max(1, self._shot_count // 2)  # avoid /0
        self._hit_count = max(0, self._hit_count // 2)
        # Keep last third of samples
        self._kill_times = self._kill_times[-(max(3, len(self._kill_times) // 3)):]
        self._combo_samples = self._combo_samples[-(max(3, len(self._combo_samples) // 3)):]
        self._hp_samples = self._hp_samples[-(max(5, len(self._hp_samples) // 3)):]


# ════════════════════════════════════════════════════════════════
#  MLP — Generic 2-layer neural network (numpy)
# ════════════════════════════════════════════════════════════════

class MLP:
    """2-layer multi-layer perceptron using numpy."""

    def __init__(self, n_in, n_hidden, n_out, output_act='softmax'):
        self.n_in = n_in
        self.n_hidden = n_hidden
        self.n_out = n_out
        self.output_act = output_act
        self.w1 = _xavier_init(n_in, n_hidden)
        self.b1 = np.zeros(n_hidden)
        self.w2 = _xavier_init(n_hidden, n_out)
        self.b2 = np.zeros(n_out)

    def forward(self, x):
        """Returns (output, hidden). x is list or ndarray."""
        x = np.asarray(x, dtype=np.float64)
        h = np.tanh(x @ self.w1 + self.b1)
        z = h @ self.w2 + self.b2
        if self.output_act == 'softmax':
            out = _softmax(z)
        elif self.output_act == 'sigmoid':
            out = _sigmoid(z)
        else:  # linear
            out = z
        return out, h

    def get_params(self):
        return {
            'w1': self.w1.tolist(), 'b1': self.b1.tolist(),
            'w2': self.w2.tolist(), 'b2': self.b2.tolist(),
        }

    def set_params(self, params):
        self.w1 = np.array(params['w1'], dtype=np.float64)
        self.b1 = np.array(params['b1'], dtype=np.float64)
        self.w2 = np.array(params['w2'], dtype=np.float64)
        self.b2 = np.array(params['b2'], dtype=np.float64)


# ════════════════════════════════════════════════════════════════
#  Layer 1: Adaptive Learner — flow-state difficulty optimizer
# ════════════════════════════════════════════════════════════════

class AdaptiveLearner:
    """Online gradient-descent meta-learner. Small MLP that learns what
    difficulty parameters keep the player in 'flow state.'

    Input (8 meta-features): hp_trend, dodge_rate, kill_efficiency,
        accuracy_proxy, combo_avg, direction_entropy, predictability, engagement
    Output (4 sigmoid, scaled): spawn_mult, hp_mult, aim_scale, pickup_mult
    """

    def __init__(self):
        self.net = MLP(8, AI_ADAPT_HIDDEN, 4, output_act='sigmoid')
        self._perf_buffer = []
        self._update_counter = 0
        self._last_meta = np.zeros(8)
        self._multipliers = {'spawn': 1.0, 'hp': 1.0, 'aim': 1.0, 'pickup': 1.0}
        self._mood = "BALANCED"
        self._flow_reward = 0.0
        self._total_updates = 0

    def record_performance(self, hp_ratio, dodge_rate, combo, kill_speed):
        """Buffer a performance observation."""
        self._perf_buffer.append((hp_ratio, dodge_rate, combo, kill_speed))
        if len(self._perf_buffer) > 30:
            self._perf_buffer = self._perf_buffer[-30:]

    def compute_flow_reward(self):
        """Compute flow-state reward from buffered performance data."""
        if not self._perf_buffer:
            return 0.0
        _n = len(self._perf_buffer)
        _hp = sum(p[0] for p in self._perf_buffer) / _n
        _dg = sum(p[1] for p in self._perf_buffer) / _n
        _co = sum(p[2] for p in self._perf_buffer) / _n
        _ks = sum(p[3] for p in self._perf_buffer) / _n

        # Flow = close to targets, combos up, moderate kill speed
        _r = (-2.0 * (_hp - AI_ADAPT_FLOW_HP_TARGET) ** 2
              - 1.5 * (_dg - AI_ADAPT_FLOW_DODGE_TARGET) ** 2
              + 0.5 * min(_co, 5.0) / 5.0
              - 1.0 * max(0, 0.15 - _ks)
              - 1.0 * max(0, _ks - 0.80))
        self._flow_reward = _r
        return _r

    def update(self, meta_features):
        """Numerical gradient update. Perturbs a random subset of weights."""
        self._last_meta = np.asarray(meta_features, dtype=np.float64)
        _reward = self.compute_flow_reward()

        # Perturb random subset of weights for finite-differences gradient
        _eps = 0.01
        _lr = AI_ADAPT_LR
        _n_perturb = AI_ADAPT_GRADIENT_SUBSET

        # Flatten all params
        _params = [self.net.w1, self.net.b1, self.net.w2, self.net.b2]
        _shapes = [p.shape for p in _params]
        _flat = np.concatenate([p.flatten() for p in _params])
        _total = len(_flat)

        # Pick random indices to perturb
        _indices = random.sample(range(_total), min(_n_perturb, _total))

        for _idx in _indices:
            _old = _flat[_idx]
            # Forward pass with +eps
            _flat[_idx] = _old + _eps
            self._set_flat_params(_flat, _shapes)
            _out_plus, _ = self.net.forward(self._last_meta)
            _r_plus = self._eval_output(_out_plus)

            # Forward pass with -eps
            _flat[_idx] = _old - _eps
            self._set_flat_params(_flat, _shapes)
            _out_minus, _ = self.net.forward(self._last_meta)
            _r_minus = self._eval_output(_out_minus)

            # Gradient estimate
            _grad = (_r_plus - _r_minus) / (2 * _eps)
            _flat[_idx] = _old + _lr * _grad

        self._set_flat_params(_flat, _shapes)
        self._update_multipliers()
        # Keep last 10 samples so flow_reward stays meaningful between updates
        self._perf_buffer = self._perf_buffer[-10:]
        self._total_updates += 1

    def _eval_output(self, outputs):
        """Evaluate how good a candidate set of outputs would be.

        Bug fix: the original returned self._flow_reward unconditionally,
        so _r_plus and _r_minus were always equal, gradient was always zero,
        and the network never updated. We now simulate what these outputs
        would do to multipliers and score them against flow targets.
        """
        if not self._perf_buffer:
            return self._flow_reward

        _n = len(self._perf_buffer)
        _hp = sum(p[0] for p in self._perf_buffer) / _n
        _dg = sum(p[1] for p in self._perf_buffer) / _n

        # Simulate what these outputs would set as multipliers
        _ranges = [AI_ADAPT_SPAWN_RANGE, AI_ADAPT_HP_RANGE,
                   AI_ADAPT_AIM_RANGE, AI_ADAPT_PICKUP_RANGE]
        _sim = {}
        _keys = ['spawn', 'hp', 'aim', 'pickup']
        for i, (k, (lo, hi)) in enumerate(zip(_keys, _ranges)):
            _sim[k] = lo + float(outputs[i]) * (hi - lo)

        # hp_gap > 0 means player is too healthy -> needs more pressure
        # dg_gap > 0 means player is dodging too much -> ease off
        _hp_gap = _hp - AI_ADAPT_FLOW_HP_TARGET
        _dg_gap = _dg - AI_ADAPT_FLOW_DODGE_TARGET

        _pressure = (_sim['spawn'] + _sim['hp'] + _sim['aim']) / 3.0
        _desired_pressure = 1.0 + _hp_gap * 0.5 - _dg_gap * 0.3
        _alignment = -(_pressure - _desired_pressure) ** 2

        # Pickups should be inversely proportional to pressure
        _desired_pickup = 1.0 - (_desired_pressure - 1.0) * 0.3
        _pickup_score = -(_sim['pickup'] - _desired_pickup) ** 2

        return _alignment + _pickup_score * 0.5

    def _set_flat_params(self, flat, shapes):
        _offset = 0
        _params = [self.net.w1, self.net.b1, self.net.w2, self.net.b2]
        for i, (p, s) in enumerate(zip(_params, shapes)):
            _size = int(np.prod(s))
            _new = flat[_offset:_offset + _size].reshape(s)
            if i == 0:
                self.net.w1 = _new
            elif i == 1:
                self.net.b1 = _new
            elif i == 2:
                self.net.w2 = _new
            elif i == 3:
                self.net.b2 = _new
            _offset += _size

    def _update_multipliers(self):
        """Forward pass → scale sigmoid outputs to multiplier ranges."""
        _out, _ = self.net.forward(self._last_meta)
        _ranges = [AI_ADAPT_SPAWN_RANGE, AI_ADAPT_HP_RANGE,
                   AI_ADAPT_AIM_RANGE, AI_ADAPT_PICKUP_RANGE]
        _keys = ['spawn', 'hp', 'aim', 'pickup']
        for i, (k, (lo, hi)) in enumerate(zip(_keys, _ranges)):
            self._multipliers[k] = lo + float(_out[i]) * (hi - lo)

        # Derive mood from overall pressure
        # Bug fix: (1.5 - spawn) was *reducing* pressure at high spawn values.
        # Spawn mult is now added directly so higher spawn = more pressure.
        _pressure = (self._multipliers['hp'] + self._multipliers['spawn']
                     + self._multipliers['aim']) / 3.0
        if _pressure < 0.6:
            self._mood = "MERCIFUL"
        elif _pressure < 0.85:
            self._mood = "LENIENT"
        elif _pressure < 1.15:
            self._mood = "BALANCED"
        elif _pressure < 1.5:
            self._mood = "AGGRESSIVE"
        else:
            self._mood = "RUTHLESS"

    def get_multipliers(self):
        return dict(self._multipliers)

    def export_data(self):
        return {
            'net': self.net.get_params(),
            'mood': self._mood,
            'multipliers': dict(self._multipliers),
            'total_updates': self._total_updates,
            'flow_reward': self._flow_reward,
        }

    def import_data(self, data):
        if not data:
            return
        if 'net' in data:
            self.net.set_params(data['net'])
        self._mood = data.get('mood', 'BALANCED')
        self._multipliers = data.get('multipliers', self._multipliers)
        self._total_updates = data.get('total_updates', 0)
        self._flow_reward = data.get('flow_reward', 0.0)
        self._update_multipliers()


# ════════════════════════════════════════════════════════════════
#  Layer 2: NEAT Tactical Evolution — neat-python wrapper
# ════════════════════════════════════════════════════════════════

class NEATTactical:
    """Wraps neat-python library. Population of genomes assigned to enemy
    squads per wave. Evolves topology after each wave.

    NEAT inputs (8): rel_dx, rel_dy, player_speed, distance,
        player_vx, player_vy, enemy_hp_ratio, nearby_ally_count
    NEAT outputs (5): aggression, aim_lead_factor, coordination_pull,
        retreat_threshold, fire_rate_mod
    """

    def __init__(self):
        if not NEAT_AVAILABLE:
            self._disabled = True
            return
        self._disabled = False
        _config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "neat_config.txt")
        try:
            self.config = neat.Config(
                neat.DefaultGenome, neat.DefaultReproduction,
                neat.DefaultSpeciesSet, neat.DefaultStagnation, _config_path)
            self.pop = neat.Population(self.config)
            self.generation = 0
            self._networks = {}
            self._fitness_data = {}
            self._active_assignments = {}
            self._assignment_idx = 0
            self._best_fitness = 0.0
            self._species_count = 0
            self._build_networks()
        except Exception:
            self._disabled = True

    def _build_networks(self):
        """Create FeedForwardNetwork for each genome in population."""
        if self._disabled:
            return
        self._networks = {}
        for gid, genome in self.pop.population.items():
            self._networks[gid] = neat.nn.FeedForwardNetwork.create(genome, self.config)
        self._genome_ids = list(self.pop.population.keys())
        self._assignment_idx = 0

    def assign_genome(self, enemy_id):
        """Round-robin assign a genome_id to a new enemy."""
        if self._disabled or not self._genome_ids:
            return None
        _gid = self._genome_ids[self._assignment_idx % len(self._genome_ids)]
        self._active_assignments[enemy_id] = _gid
        self._assignment_idx += 1
        # Initialize fitness tracking for this genome
        if _gid not in self._fitness_data:
            self._fitness_data[_gid] = {
                'damage_dealt': 0.0, 'shot_hit': 0, 'survival_tick': 0,
                'forced_dodge': 0, 'friendly_fire': 0
            }
        return _gid

    def get_tactical_params(self, enemy_id, features):
        """Run assigned genome's network on features → tactical dict."""
        if self._disabled:
            return None
        _gid = self._active_assignments.get(enemy_id)
        if _gid is None or _gid not in self._networks:
            return None
        try:
            _out = self._networks[_gid].activate(features)
        except Exception:
            return None

        # Scale outputs via sigmoid-like bounding
        return {
            'aggression': _sigmoid(np.float64(_out[0])),
            'aim_lead_factor': _sigmoid(np.float64(_out[1])),
            'coordination_pull': _sigmoid(np.float64(_out[2])),
            'retreat_threshold': 0.1 + 0.3 * _sigmoid(np.float64(_out[3])),
            'fire_rate_mod': 0.5 + 1.0 * _sigmoid(np.float64(_out[4])),
        }

    def record_fitness_event(self, enemy_id, event_type, value=1.0):
        """Record a fitness event for the genome assigned to this enemy."""
        if self._disabled:
            return
        _gid = self._active_assignments.get(enemy_id)
        if _gid is None or _gid not in self._fitness_data:
            return
        _fd = self._fitness_data[_gid]
        if event_type in _fd:
            _fd[event_type] += value

    def remove_enemy(self, enemy_id):
        """Clean up when enemy dies."""
        self._active_assignments.pop(enemy_id, None)

    def end_wave(self):
        """Evolve one generation at wave end."""
        if self._disabled:
            return

        # Compute fitness values from tracked data
        _computed_fitness = {}
        for gid in self.pop.population:
            _fd = self._fitness_data.get(gid, {})
            _fit = (
                _fd.get('shot_hit', 0) * 15.0
                + _fd.get('forced_dodge', 0) * 5.0
                + _fd.get('survival_tick', 0) * 0.5
                + _fd.get('damage_dealt', 0) * 10.0
                - _fd.get('friendly_fire', 0) * 5.0
            )
            _computed_fitness[gid] = max(0.001, _fit)  # neat-python needs >0

        # Track best before evolution
        if _computed_fitness:
            self._best_fitness = max(_computed_fitness.values())

        # Evolve: set fitness INSIDE the eval function so neat-python sees it
        try:
            def _set_fitness(genomes, config):
                for gid, genome in genomes:
                    genome.fitness = _computed_fitness.get(gid, 0.001)
            self.pop.run(_set_fitness, 1)
        except Exception:
            # Fallback: assign fitness directly if pop.run fails
            for gid, genome in self.pop.population.items():
                genome.fitness = _computed_fitness.get(gid, 0.001)

        self.generation += 1
        self._species_count = len(self.pop.species.species) if hasattr(self.pop, 'species') else 0
        self._fitness_data = {}
        self._active_assignments = {}
        self._build_networks()

    def export_data(self):
        """Serialize population for save file."""
        if self._disabled:
            return {'disabled': True}
        _genomes = {}
        for gid, genome in self.pop.population.items():
            _nodes = {}
            for nid, node in genome.nodes.items():
                _nodes[str(nid)] = {
                    'bias': node.bias,
                    'activation': node.activation,
                    'aggregation': node.aggregation,
                    'response': node.response,
                }
            _conns = {}
            for ckey, conn in genome.connections.items():
                _conns[str(ckey)] = {
                    'weight': conn.weight,
                    'enabled': conn.enabled,
                }
            _genomes[str(gid)] = {
                'nodes': _nodes,
                'connections': _conns,
                'fitness': genome.fitness,
            }
        return {
            'generation': self.generation,
            'best_fitness': self._best_fitness,
            'species_count': self._species_count,
            'genomes': _genomes,
        }

    def import_data(self, data):
        """Restore population from saved data."""
        if self._disabled or not data or data.get('disabled'):
            return
        self.generation = data.get('generation', 0)
        self._best_fitness = data.get('best_fitness', 0.0)
        self._species_count = data.get('species_count', 0)

        _saved_genomes = data.get('genomes', {})
        if not _saved_genomes:
            return

        # Recreate genomes with saved weights
        try:
            for gid, genome in self.pop.population.items():
                _sg = _saved_genomes.get(str(gid))
                if not _sg:
                    continue
                # Restore node genes
                for nid_str, ndata in _sg.get('nodes', {}).items():
                    _nid = int(nid_str) if nid_str.lstrip('-').isdigit() else nid_str
                    if _nid in genome.nodes:
                        genome.nodes[_nid].bias = ndata['bias']
                        genome.nodes[_nid].response = ndata.get('response', 1.0)
                # Restore connection genes
                for ckey_str, cdata in _sg.get('connections', {}).items():
                    # Connection keys are tuples like (in_node, out_node)
                    try:
                        _ck = eval(ckey_str)
                    except Exception:
                        continue
                    if _ck in genome.connections:
                        genome.connections[_ck].weight = cdata['weight']
                        genome.connections[_ck].enabled = cdata['enabled']
                genome.fitness = _sg.get('fitness', 0.0)
            self._build_networks()
        except Exception:
            pass


# ════════════════════════════════════════════════════════════════
#  Layer 3: PPO Agent — Actor-Critic with clipped objective
# ════════════════════════════════════════════════════════════════

class PPOAgent:
    """Proximal Policy Optimization for enemy aim adjustment.

    Actor: 16→24→9 softmax (9 discrete aim angle offsets)
    Critic: 16→24→1 linear (value estimate)
    """

    def __init__(self):
        self.actor = MLP(AI_PPO_FEATURES, AI_PPO_HIDDEN, AI_PPO_ACTIONS, output_act='softmax')
        self.critic = MLP(AI_PPO_FEATURES, AI_PPO_HIDDEN, 1, output_act='linear')
        self.clip_eps = AI_PPO_CLIP_EPSILON
        self.actor_lr = AI_PPO_ACTOR_LR
        self.critic_lr = AI_PPO_CRITIC_LR
        self.gamma = AI_PPO_GAMMA
        self.gae_lambda = AI_PPO_GAE_LAMBDA
        self.entropy_coeff = AI_PPO_ENTROPY_COEFF
        self.epochs = AI_PPO_EPOCHS
        self.batch_size = AI_PPO_BATCH_SIZE
        self.buffer_capacity = AI_PPO_BUFFER_SIZE

        # Experience buffer: list of [state, action, reward, value, log_prob]
        self.buffer = []
        # Per-shot pending actions: {shot_id: {state, action, log_prob, value, frame}}
        # shot_id is a unique counter so each bullet gets its own pending entry
        self._pending_actions = {}
        self._pending_action = None  # legacy fallback for training sim
        self._pending_max_age = 120  # discard pending actions older than 2 sec
        self._shot_counter = 0  # unique ID for each shot

        # Stats
        self._total_updates = 0
        self._avg_loss = 0.0
        self._avg_entropy = 0.0
        self._avg_value = 0.0
        self._frame_counter = 0

    def select_action(self, features):
        """Forward actor -> sample action -> return (action_idx, log_prob, value)."""
        _features = np.asarray(features, dtype=np.float64)
        _probs, _ = self.actor.forward(_features)
        _probs = np.asarray(_probs, dtype=np.float64)
        _probs = np.maximum(_probs, 1e-8)
        _probs /= np.sum(_probs)

        # Sample from categorical distribution
        _action = np.random.choice(len(_probs), p=_probs)
        _log_prob = math.log(_probs[_action] + 1e-10)

        # Critic value estimate
        _value, _ = self.critic.forward(_features)
        _value = float(_value[0]) if hasattr(_value, '__len__') else float(_value)

        return int(_action), _log_prob, _value

    def get_aim_offset(self, features, enemy_id=None):
        """Public method: features -> (aim angle offset degrees, shot_id).
        Maps action to offset from AI_PPO_OFFSETS.
        Each shot gets a unique shot_id so rewards are never overwritten.
        """
        _action, _log_prob, _value = self.select_action(features)
        _offset = AI_PPO_OFFSETS[_action]

        self._shot_counter += 1
        _shot_id = self._shot_counter

        _pending = {
            'state': list(features),
            'action': _action,
            'log_prob': _log_prob,
            'value': _value,
            'frame': self._frame_counter,
        }
        self._pending_actions[_shot_id] = _pending
        self._avg_value = _value
        return float(_offset), _shot_id

    def store_reward(self, reward, enemy_id=None, shot_id=None):
        """Attach reward to the correct pending transition and push to buffer.
        shot_id is the unique per-shot ID returned by get_aim_offset().
        enemy_id is kept for backward compatibility but shot_id is preferred.
        """
        _pending = None
        if shot_id is not None and shot_id in self._pending_actions:
            _pending = self._pending_actions.pop(shot_id)
        elif enemy_id is not None and enemy_id in self._pending_actions:
            _pending = self._pending_actions.pop(enemy_id)
        elif self._pending_action is not None:
            _pending = self._pending_action
            self._pending_action = None

        if _pending is None:
            return
        self.buffer.append([
            _pending['state'],
            _pending['action'],
            reward,
            _pending['value'],
            _pending['log_prob'],
        ])
        if len(self.buffer) >= self.buffer_capacity:
            self.update()

    def cleanup_pending(self):
        """Discard stale pending actions that never got a reward."""
        _cutoff = self._frame_counter - self._pending_max_age
        _stale = [k for k, v in self._pending_actions.items() if v['frame'] < _cutoff]
        for k in _stale:
            # Treat stale actions as misses (slight negative signal)
            _p = self._pending_actions.pop(k)
            self.buffer.append([_p['state'], _p['action'], AI_PPO_MISS_PENALTY * 0.5,
                                _p['value'], _p['log_prob']])
        if len(self.buffer) >= self.buffer_capacity:
            self.update()

    def compute_gae(self):
        """Generalized Advantage Estimation."""
        _n = len(self.buffer)
        if _n == 0:
            return [], []
        _advantages = np.zeros(_n, dtype=np.float64)
        _returns = np.zeros(_n, dtype=np.float64)
        _gae = 0.0

        for t in range(_n - 1, -1, -1):
            _reward = self.buffer[t][2]
            _value = self.buffer[t][3]
            _next_value = self.buffer[t + 1][3] if t + 1 < _n else 0.0
            _delta = _reward + self.gamma * _next_value - _value
            _gae = _delta + self.gamma * self.gae_lambda * _gae
            _advantages[t] = _gae
            _returns[t] = _gae + _value

        return _advantages, _returns

    def update(self):
        """PPO update with clipped surrogate objective."""
        if len(self.buffer) < self.batch_size:
            return

        _advantages, _returns = self.compute_gae()
        if len(_advantages) == 0:
            self.buffer = []
            return

        # Normalize advantages
        _adv_mean = np.mean(_advantages)
        _adv_std = np.std(_advantages) + 1e-8
        _advantages = (_advantages - _adv_mean) / _adv_std

        _states = np.array([b[0] for b in self.buffer], dtype=np.float64)
        _actions = np.array([b[1] for b in self.buffer], dtype=np.int32)
        _old_log_probs = np.array([b[4] for b in self.buffer], dtype=np.float64)

        _total_actor_loss = 0.0
        _total_entropy = 0.0
        _n_batches = 0

        for _epoch in range(self.epochs):
            # Shuffle
            _indices = np.arange(len(self.buffer))
            np.random.shuffle(_indices)

            for _start in range(0, len(self.buffer) - self.batch_size + 1, self.batch_size):
                _batch_idx = _indices[_start:_start + self.batch_size]
                _b_states = _states[_batch_idx]
                _b_actions = _actions[_batch_idx]
                _b_old_lp = _old_log_probs[_batch_idx]
                _b_advantages = _advantages[_batch_idx]
                _b_returns = _returns[_batch_idx]

                # --- Actor update (numerical gradient) ---
                # Compute current policy loss
                _actor_loss = self._compute_actor_loss(
                    _b_states, _b_actions, _b_old_lp, _b_advantages)
                _total_actor_loss += abs(_actor_loss)

                # Perturb actor weights with numerical gradient
                _eps = 0.005
                _flat_a = np.concatenate([
                    self.actor.w1.flatten(), self.actor.b1,
                    self.actor.w2.flatten(), self.actor.b2
                ])
                _n_perturb = min(30, len(_flat_a))
                _perturb_idx = np.random.choice(len(_flat_a), _n_perturb, replace=False)

                for _pi in _perturb_idx:
                    _old_val = _flat_a[_pi]
                    _flat_a[_pi] = _old_val + _eps
                    self._set_actor_flat(_flat_a)
                    _loss_plus = self._compute_actor_loss(
                        _b_states, _b_actions, _b_old_lp, _b_advantages)

                    _flat_a[_pi] = _old_val - _eps
                    self._set_actor_flat(_flat_a)
                    _loss_minus = self._compute_actor_loss(
                        _b_states, _b_actions, _b_old_lp, _b_advantages)

                    _grad = (_loss_plus - _loss_minus) / (2 * _eps)
                    # Minimize loss → subtract gradient
                    _flat_a[_pi] = _old_val - self.actor_lr * _grad

                self._set_actor_flat(_flat_a)

                # --- Critic update (analytical MSE gradient) ---
                for _si in range(len(_b_states)):
                    _pred, _h = self.critic.forward(_b_states[_si])
                    _pred_val = float(_pred[0])
                    _target = float(_b_returns[_si])
                    _err = _pred_val - _target

                    # Gradient of MSE through linear output + tanh hidden
                    # dL/dw2 = hidden * err, dL/db2 = err
                    _h = np.asarray(_h, dtype=np.float64)
                    self.critic.w2 -= self.critic_lr * np.outer(_h, [_err]) / self.batch_size
                    self.critic.b2 -= self.critic_lr * np.array([_err]) / self.batch_size

                    # dL/dw1: backprop through tanh
                    _dtanh = (1 - _h ** 2)
                    _dh = _err * self.critic.w2[:, 0] * _dtanh
                    _x = np.asarray(_b_states[_si], dtype=np.float64)
                    self.critic.w1 -= self.critic_lr * np.outer(_x, _dh) / self.batch_size
                    self.critic.b1 -= self.critic_lr * _dh / self.batch_size

                _n_batches += 1

        if _n_batches > 0:
            self._avg_loss = _total_actor_loss / _n_batches

        # Compute entropy of current policy (for HUD)
        if len(self.buffer) > 0:
            _sample_probs, _ = self.actor.forward(_states[0])
            _sample_probs = np.maximum(_sample_probs, 1e-10)
            self._avg_entropy = -float(np.sum(_sample_probs * np.log(_sample_probs)))

        self.buffer = []
        self._total_updates += 1

    def _compute_actor_loss(self, states, actions, old_log_probs, advantages):
        """Compute clipped surrogate loss for a batch."""
        _total = 0.0
        for i in range(len(states)):
            _probs, _ = self.actor.forward(states[i])
            _probs = np.maximum(_probs, 1e-10)
            _new_lp = math.log(_probs[actions[i]] + 1e-10)
            _ratio = math.exp(_new_lp - old_log_probs[i])
            _surr1 = _ratio * advantages[i]
            _surr2 = _clamp(_ratio, 1 - self.clip_eps, 1 + self.clip_eps) * advantages[i]
            _entropy = -float(np.sum(_probs * np.log(_probs + 1e-10)))
            _total += -min(_surr1, _surr2) - self.entropy_coeff * _entropy
        return _total / max(len(states), 1)

    def _set_actor_flat(self, flat):
        _s1 = self.actor.n_in * self.actor.n_hidden
        _s2 = _s1 + self.actor.n_hidden
        _s3 = _s2 + self.actor.n_hidden * self.actor.n_out
        self.actor.w1 = flat[:_s1].reshape(self.actor.n_in, self.actor.n_hidden).copy()
        self.actor.b1 = flat[_s1:_s2].copy()
        self.actor.w2 = flat[_s2:_s3].reshape(self.actor.n_hidden, self.actor.n_out).copy()
        self.actor.b2 = flat[_s3:].copy()

    def export_data(self):
        return {
            'actor': self.actor.get_params(),
            'critic': self.critic.get_params(),
            'total_updates': self._total_updates,
            'avg_loss': self._avg_loss,
            'avg_entropy': self._avg_entropy,
        }

    def import_data(self, data):
        if not data:
            return
        if 'actor' in data:
            self.actor.set_params(data['actor'])
        if 'critic' in data:
            self.critic.set_params(data['critic'])
        self._total_updates = data.get('total_updates', 0)
        self._avg_loss = data.get('avg_loss', 0.0)
        self._avg_entropy = data.get('avg_entropy', 0.0)


# ════════════════════════════════════════════════════════════════
#  EnemyAISystem — Facade coordinating all 3 layers
# ════════════════════════════════════════════════════════════════

class EnemyAISystem:
    """Main AI coordinator. Same external interface as before.
    Internally manages PlayerTracker + 3 learning layers.
    """

    def __init__(self, mode="OFF"):
        self.mode = mode
        self.tracker = PlayerTracker()
        self.director_aim_mult = 1.0

        # Layer 1: Adaptive (active for all non-OFF modes)
        self.adaptive = AdaptiveLearner() if mode != "OFF" else None
        # NEAT and PPO disabled — replaced by lead targeting + coordinated volleys
        self.neat = None
        self.ppo = None

        self._frame = 0
        self._hud_cache = {}
        self._hud_dirty = True
        self._last_enemy_id = None

    def update(self, player_pos, screen_w=1280, screen_h=720):
        """Per-frame update."""
        self.tracker.update(player_pos, screen_w, screen_h)
        self._frame += 1

        # PPO frame counter + stale cleanup
        if self.ppo:
            self.ppo._frame_counter = self._frame
            if self._frame % 60 == 0:
                self.ppo.cleanup_pending()

        # Periodic performance sampling for Adaptive
        if self.adaptive and self._frame % AI_ADAPT_PERF_SAMPLE_RATE == 0:
            _hp = self.tracker._hp_ratio
            _dodge = self.tracker._dodge_count / max(self.tracker._shot_count, 1)
            _combo = self.tracker._combo
            _ks = 0.5
            if self.tracker._kill_times:
                _ks = 300.0 / max(sum(self.tracker._kill_times) / len(self.tracker._kill_times), 1)
                _ks = _clamp(_ks, 0, 1)
            self.adaptive.record_performance(_hp, _dodge, _combo, _ks)

        # Periodic Adaptive weight update
        if self.adaptive and self._frame % AI_ADAPT_UPDATE_INTERVAL == 0:
            _meta = self.tracker.get_meta_features()
            self.adaptive.update(_meta)
            self.tracker.reset_window()

        # Mark HUD dirty
        if self._frame % 30 == 0:
            self._hud_dirty = True

    def adjust_aim(self, enemy_pos, player_pos, shoot_dir, dist, enemy_id=None):
        """Apply Adaptive director aim scaling to shoot direction.
        Lead targeting is handled in enemies.py lead_aim() function.
        Returns (adjusted_dir, None).
        """
        if self.mode == "OFF":
            return shoot_dir, None

        _result = pygame.Vector2(shoot_dir)

        # Director aim scaling (from Adaptive learner)
        if self.director_aim_mult != 1.0 and self.director_aim_mult > 0:
            _raw = pygame.Vector2(shoot_dir)
            _result = _raw + (_result - _raw) * self.director_aim_mult

        if _result.length() > 0:
            _result = _result.normalize()
        return _result, None

    def report_hit(self, enemy_id=None, shot_id=None):
        """Enemy shot hit the player."""
        self.tracker.record_player_hit()

    def report_near_miss(self, enemy_id=None, shot_id=None):
        """Shot passed within 40px of player."""
        self.tracker.record_dodge()

    def report_miss(self, enemy_id=None, shot_id=None):
        """Shot missed entirely."""
        pass

    def end_wave(self, wave_stats=None):
        """Called at wave transition. Triggers adaptive update."""
        if self.adaptive:
            _meta = self.tracker.get_meta_features()
            self.adaptive.update(_meta)
        self.tracker.reset_window()

    def get_hud_info(self):
        """Returns cached HUD display data."""
        if not self._hud_dirty and self._hud_cache:
            return self._hud_cache

        _lines = []
        _mode_label = {"OFF": "Off", "ADAPTIVE": "Adaptive",
                       "EVOLVED": "Adaptive", "APEX": "Adaptive"
                       }.get(self.mode, self.mode)

        _mode_color = {
            "OFF": (128, 128, 128), "ADAPTIVE": AI_HUD_ADAPTIVE_COLOR,
            "EVOLVED": AI_HUD_NEAT_COLOR, "APEX": AI_HUD_PPO_COLOR,
        }.get(self.mode, (180, 180, 180))

        if self.adaptive:
            _mood = self.adaptive._mood
            _mood_col = AI_HUD_MOOD_COLORS.get(_mood, (180, 180, 180))
            _lines.append(("Flow", _mood, _mood_col))
            _m = self.adaptive.get_multipliers()
            _lines.append(("Spawn", f"{_m['spawn']:.2f}x", AI_HUD_ADAPTIVE_COLOR))
            _lines.append(("HP Mod", f"{_m['hp']:.2f}x", AI_HUD_ADAPTIVE_COLOR))

        if self.neat and not self.neat._disabled:
            _lines.append(("Gen", f"{self.neat.generation}", AI_HUD_NEAT_COLOR))
            _lines.append(("Species", f"{self.neat._species_count}", AI_HUD_NEAT_COLOR))
            _lines.append(("Best Fit", f"{self.neat._best_fitness:.1f}", AI_HUD_NEAT_COLOR))

        if self.ppo:
            _lines.append(("PPO Upd", f"{self.ppo._total_updates}", AI_HUD_PPO_COLOR))
            _lines.append(("Entropy", f"{self.ppo._avg_entropy:.2f}", AI_HUD_PPO_COLOR))
            _lines.append(("Value", f"{self.ppo._avg_value:.2f}", AI_HUD_PPO_COLOR))

        self._hud_cache = {
            'mode': self.mode,
            'mode_label': _mode_label,
            'mode_color': _mode_color,
            'active': self.mode != "OFF",
            'lines': _lines,
        }
        self._hud_dirty = False
        return self._hud_cache

    def export_learned_data(self):
        """Export adaptive layer for save file."""
        _data = {'mode': self.mode}
        if self.adaptive:
            _data['adaptive'] = self.adaptive.export_data()
        return _data

    def import_learned_data(self, data):
        """Import adaptive layer from save file."""
        if not data or not isinstance(data, dict):
            return
        if self.adaptive and 'adaptive' in data:
            self.adaptive.import_data(data['adaptive'])

    def run_training_batch(self, pattern, batch_size, sim_player):
        """Headless training that properly exercises all 3 AI layers.

        Key requirements for learning to happen:
        1. tracker.update() must be called every iteration (position tracking)
        2. self.update() must be called periodically (triggers Adaptive sampling + updates)
        3. record_shot_at_player() must be called before each shot (dodge_rate denominator)
        4. Sim player HP/combo must be simulated (Adaptive meta-features)
        5. Sim player must actually MOVE during bullet flight (realistic dodge training)
        """
        _results = {'hits': 0, 'near_misses': 0, 'misses': 0, 'iterations': batch_size}

        _N_FAKE = 8
        _fake_ids = list(range(0xDEAD0000, 0xDEAD0000 + _N_FAKE))
        if self.neat and not self.neat._disabled:
            for _fid in _fake_ids:
                if _fid not in self.neat._active_assignments:
                    self.neat.assign_genome(_fid)

        # Simulated combat state for Adaptive layer
        _sim_hp = 1.0
        _sim_combo = 0
        _sim_kills = 0

        for _i in range(batch_size):
            sim_player.step()
            self.tracker.update(sim_player.pos)

            # === Feed the Adaptive learner by calling self.update() ===
            # This triggers record_performance + weight updates at the right intervals
            self._frame += 1

            # Simulate HP/combo for Adaptive meta-features
            self.tracker.set_hp_ratio(_sim_hp)
            self.tracker.set_combo(_sim_combo)
            self.tracker.set_wave_progress(min(1.0, _i / max(batch_size, 1)))

            # Periodic Adaptive performance sampling (every AI_ADAPT_PERF_SAMPLE_RATE frames)
            if self.adaptive and self._frame % AI_ADAPT_PERF_SAMPLE_RATE == 0:
                _dodge = self.tracker._dodge_count / max(self.tracker._shot_count, 1)
                _ks = 0.5
                if self.tracker._kill_times:
                    _ks = 300.0 / max(sum(self.tracker._kill_times) / len(self.tracker._kill_times), 1)
                    _ks = _clamp(_ks, 0, 1)
                self.adaptive.record_performance(_sim_hp, _dodge, _sim_combo, _ks)

            # Periodic Adaptive weight update (every AI_ADAPT_UPDATE_INTERVAL frames)
            if self.adaptive and self._frame % AI_ADAPT_UPDATE_INTERVAL == 0:
                _meta = self.tracker.get_meta_features()
                self.adaptive.update(_meta)
                self.tracker.reset_window()

            # PPO cleanup
            if self.ppo and self._frame % 60 == 0:
                self.ppo._frame_counter = self._frame
                self.ppo.cleanup_pending()

            # Pick a "firing enemy"
            _eid = _fake_ids[_i % _N_FAKE]
            _ex = random.randint(80, WIDTH - 80)
            _ey = random.randint(80, HEIGHT - 80)
            _enemy_pos = pygame.Vector2(_ex, _ey)
            _to_player = sim_player.pos - _enemy_pos
            if _to_player.length() < 20:
                continue
            _shoot_dir = _to_player.normalize()
            _dist = _to_player.length()

            # Record shot for dodge_rate calculation
            self.tracker.record_shot_at_player()

            # AI adjusts aim
            _adjusted, _shot_id = self.adjust_aim(_enemy_pos, sim_player.pos, _shoot_dir, _dist,
                                                enemy_id=_eid)

            if self.neat and not self.neat._disabled:
                _prox = max(0.0, 1.0 - _dist / 600.0)
                self.neat.record_fitness_event(_eid, 'survival_tick', _prox)

            # Notify sim player about incoming bullet for reactive dodge
            sim_player.notify_incoming(_enemy_pos, _adjusted)

            # Simulate bullet flight with sim player actually moving each step
            _bullet_pos = pygame.Vector2(_enemy_pos)
            _bullet_spd = AI_TRAIN_SIM_BULLET_SPEED
            _hit = False
            _near_counted = False
            for _f in range(AI_TRAIN_SIM_BULLET_LIFE):
                _bullet_pos += _adjusted * _bullet_spd
                # Sim player ACTUALLY moves during bullet flight
                sim_player.step()
                _d = (_bullet_pos - sim_player.pos).length()
                if _d < AI_TRAIN_SIM_HIT_RADIUS:
                    self.report_hit(enemy_id=_eid, shot_id=_shot_id)
                    _results['hits'] += 1
                    _hit = True
                    # Simulate damage: reduce HP, reset combo
                    _sim_hp = max(0.1, _sim_hp - 0.05)
                    _sim_combo = 0
                    break
                elif _d < AI_TRAIN_SIM_NEAR_RADIUS and not _near_counted:
                    _near_counted = True
                    self.report_near_miss(enemy_id=_eid, shot_id=_shot_id)
                    _results['near_misses'] += 1
                    _hit = True
                    # Near miss = player dodged, count it
                    _sim_combo = min(_sim_combo + 0.2, 8.0)
                    break
                # Off-screen check
                if (_bullet_pos.x < -50 or _bullet_pos.x > WIDTH + 50
                        or _bullet_pos.y < -50 or _bullet_pos.y > HEIGHT + 50):
                    break
            if not _hit:
                self.report_miss(enemy_id=_eid, shot_id=_shot_id)
                _results['misses'] += 1

            # Simulate kill events (enemy dies after being alive ~300 frames)
            if random.random() < 0.03:
                _kill_time = random.randint(60, 600)
                self.tracker.record_kill(_kill_time)
                _sim_kills += 1
                _sim_combo = min(_sim_combo + 1, 8.0)

            # Slowly regenerate HP (simulates health pickups)
            _sim_hp = min(1.0, _sim_hp + 0.002)

            # NEAT evolution every 500 iters
            if (self.neat and not self.neat._disabled
                    and _i > 0 and _i % 500 == 0):
                self.neat.end_wave()
                for _fid in _fake_ids:
                    self.neat.assign_genome(_fid)

            # PPO buffer update
            if self.ppo and len(self.ppo.buffer) >= self.ppo.buffer_capacity:
                self.ppo.update()

        return _results


# ════════════════════════════════════════════════════════════════
#  AIDirector — thin wrapper for backward compatibility
# ════════════════════════════════════════════════════════════════

class AIDirector:
    """Wraps AdaptiveLearner with the same interface as the old AIDirector.
    Reports get forwarded to the shared PlayerTracker.
    """

    def __init__(self):
        self._learner = None
        self._tracker = None
        self.spawn_mult = 1.0
        self.hp_mult = 1.0
        self.aim_mult = 1.0
        self.pickup_mult = 1.0
        self.boss_active = False
        self._mood = "BALANCED"

    def set_learner(self, learner, tracker=None):
        self._learner = learner
        self._tracker = tracker

    def update(self):
        """Read multipliers from learner."""
        if self._learner:
            _m = self._learner.get_multipliers()
            self.spawn_mult = _m['spawn']
            self.hp_mult = _m['hp']
            self.aim_mult = _m['aim']
            self.pickup_mult = _m['pickup']
            self._mood = self._learner._mood

            # Boss awareness: reduce pressure during boss fights
            if self.boss_active:
                self.spawn_mult = max(self.spawn_mult, 1.0)
                self.hp_mult = min(self.hp_mult, 1.0)
                self.pickup_mult = max(self.pickup_mult, 1.0)

    def report_player_hit(self, dmg=1):
        if self._tracker:
            self._tracker.record_player_hit()

    def report_near_miss(self):
        if self._tracker:
            self._tracker.record_dodge()

    def report_enemy_killed(self, lifetime):
        if self._tracker:
            self._tracker.record_kill(lifetime)

    def report_enemy_spawned(self):
        pass

    def report_shot_at_player(self):
        if self._tracker:
            self._tracker.record_shot_at_player()

    def sample_player_state(self, hp, max_hp, combo):
        if self._tracker:
            self._tracker.set_hp_ratio(hp / max(max_hp, 1))
            self._tracker.set_combo(combo)

    def get_hud_info(self):
        _mood_col = AI_HUD_MOOD_COLORS.get(self._mood, (180, 180, 180))
        return {
            'active': self._learner is not None,
            'mood': self._mood,
            'mood_color': _mood_col,
            'spawn_mult': self.spawn_mult,
            'hp_mult': self.hp_mult,
            'aim_mult': self.aim_mult,
            'pickup_mult': self.pickup_mult,
            'lines': [
                ("Mood", self._mood, _mood_col),
                ("Spawn", f"{self.spawn_mult:.2f}x", AI_HUD_ADAPTIVE_COLOR),
                ("HP", f"{self.hp_mult:.2f}x", AI_HUD_ADAPTIVE_COLOR),
                ("Aim", f"{self.aim_mult:.2f}x", AI_HUD_ADAPTIVE_COLOR),
                ("Pickup", f"{self.pickup_mult:.2f}x", AI_HUD_ADAPTIVE_COLOR),
            ],
        }

    def export_data(self):
        return {
            'mood': self._mood,
            'spawn': self.spawn_mult,
            'hp': self.hp_mult,
            'aim': self.aim_mult,
            'pickup': self.pickup_mult,
        }

    def import_data(self, data):
        if not data:
            return
        self._mood = data.get('mood', 'BALANCED')
        self.spawn_mult = data.get('spawn', 1.0)
        self.hp_mult = data.get('hp', 1.0)
        self.aim_mult = data.get('aim', 1.0)
        self.pickup_mult = data.get('pickup', 1.0)


# ════════════════════════════════════════════════════════════════
#  Simulated Player — for Test Arena headless training
# ════════════════════════════════════════════════════════════════

class SimulatedPlayer:
    """Synthetic movement patterns for headless AI training.
    Now with reactive dodge: given incoming bullet info, the sim player
    will try to dodge, giving the AI a more realistic training target.

    The movement area auto-adapts to wherever the player is clamped (game or trainer).
    """

    PATTERNS = ['CIRCLE', 'ZIGZAG', 'EVASIVE', 'RANDOM', 'SKILLED']

    def __init__(self, pattern='CIRCLE'):
        self.pattern = pattern
        self.pos = pygame.Vector2(WIDTH / 2, HEIGHT / 2)
        self.vel = pygame.Vector2(0, 0)
        self._timer = 0
        self._phase = 0.0
        self._target = pygame.Vector2(WIDTH / 2, HEIGHT / 2)
        # Reactive dodge state
        self._dodge_cooldown = 0
        self._dodge_vel = pygame.Vector2(0, 0)
        # Movement bounds (default = game screen, trainer overrides via pos clamping)
        self._center_x = WIDTH / 2
        self._center_y = HEIGHT / 2
        self._area_w = WIDTH
        self._area_h = HEIGHT

    def set_bounds(self, w, h):
        """Set movement area (used by trainer for smaller battlefield)."""
        self._area_w = w
        self._area_h = h
        self._center_x = w / 2
        self._center_y = h / 2

    def notify_incoming(self, bullet_pos, bullet_dir):
        """Called when a bullet is heading toward this player. Triggers dodge."""
        if self._dodge_cooldown > 0:
            return
        # Dodge perpendicular to bullet direction
        _perp = pygame.Vector2(-bullet_dir.y, bullet_dir.x)
        if random.random() < 0.5:
            _perp = -_perp
        # Dodge strength scales with pattern difficulty
        _dodge_str = 5.0
        if self.pattern == 'SKILLED':
            _dodge_str = 7.0
        elif self.pattern == 'EVASIVE':
            _dodge_str = 8.0
        elif self.pattern == 'CIRCLE':
            _dodge_str = 4.0
        self._dodge_vel = _perp * _dodge_str
        self._dodge_cooldown = 15

    def step(self):
        self._timer += 1
        self._dodge_cooldown = max(0, self._dodge_cooldown - 1)
        _speed = 4.0
        _cx = self._center_x
        _cy = self._center_y
        _hw = self._area_w * 0.35  # movement radius
        _hh = self._area_h * 0.35

        if self.pattern == 'CIRCLE':
            _angle = self._timer * 0.03
            self.vel = pygame.Vector2(math.cos(_angle), math.sin(_angle)) * _speed
        elif self.pattern == 'ZIGZAG':
            _period = 60
            _dir = 1 if (self._timer // _period) % 2 == 0 else -1
            self.vel = pygame.Vector2(_dir * _speed, -1.5)
        elif self.pattern == 'EVASIVE':
            if self._timer % 25 == 0:
                _angle = random.uniform(0, math.pi * 2)
                self.vel = pygame.Vector2(math.cos(_angle), math.sin(_angle)) * _speed * 1.5
            self.vel *= 0.93
        elif self.pattern == 'RANDOM':
            self.vel += pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)) * 0.5
            if self.vel.length() > _speed:
                self.vel = self.vel.normalize() * _speed
        elif self.pattern == 'SKILLED':
            self._phase += 0.02
            _tx = _cx + math.sin(self._phase * 1.3) * _hw
            _ty = _cy + math.cos(self._phase * 0.7) * _hh
            _to_target = pygame.Vector2(_tx, _ty) - self.pos
            if _to_target.length() > 1:
                self.vel += _to_target.normalize() * 0.8
            if self.vel.length() > _speed * 1.2:
                self.vel = self.vel.normalize() * _speed * 1.2

        # Apply dodge velocity (decays)
        if self._dodge_vel.length() > 0.1:
            self.vel += self._dodge_vel
            self._dodge_vel *= 0.7
        else:
            self._dodge_vel = pygame.Vector2(0, 0)

        self.pos += self.vel

        # Bounce off bounds instead of hard clamping (more natural movement)
        _margin = 30
        if self.pos.x < _margin:
            self.pos.x = _margin
            self.vel.x = abs(self.vel.x) * 0.8
        elif self.pos.x > self._area_w - _margin:
            self.pos.x = self._area_w - _margin
            self.vel.x = -abs(self.vel.x) * 0.8
        if self.pos.y < _margin:
            self.pos.y = _margin
            self.vel.y = abs(self.vel.y) * 0.8
        elif self.pos.y > self._area_h - _margin:
            self.pos.y = self._area_h - _margin
            self.vel.y = -abs(self.vel.y) * 0.8
