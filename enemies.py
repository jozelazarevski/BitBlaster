import pygame
import math
import random
from settings import *
from sprites import get_sprite
from fonts import get_font


def lead_aim(enemy_pos, player_pos, player_vel, bullet_speed, lead_factor):
    """Predict where the player will be and aim ahead.
    lead_factor: 0.0 = aim directly, 1.0 = perfect lead."""
    _to_player = player_pos - enemy_pos
    _dist = _to_player.length()
    if _dist < 1 or bullet_speed < 0.1:
        return _to_player.normalize() if _dist > 0 else pygame.Vector2(0, 1)
    _time = _dist / bullet_speed
    _predicted = player_pos + player_vel * _time * lead_factor
    _lead_dir = _predicted - enemy_pos
    if _lead_dir.length() < 0.1:
        return _to_player.normalize()
    return _lead_dir.normalize()


class AttackCoordinator:
    """Synchronizes enemy shots into coordinated volleys."""
    def __init__(self):
        self._timer = 0
        self._volley_active = False
        self._volley_countdown = 0

    def update(self, shooting_enemy_count):
        """Call once per frame. Returns True during volley window."""
        self._timer += 1
        if self._volley_active:
            self._volley_countdown -= 1
            if self._volley_countdown <= 0:
                self._volley_active = False
            return True
        if self._timer >= VOLLEY_INTERVAL and shooting_enemy_count >= VOLLEY_MIN_ENEMIES:
            self._volley_active = True
            self._volley_countdown = VOLLEY_WINDOW
            self._timer = 0
            return True
        return False

    @property
    def is_volley(self):
        return self._volley_active


class Enemy:
    """Data-driven enemy using ENEMY_TYPES from settings."""
    def __init__(self, pos, diff_mult, wave=1, enemy_type=None, is_elite=False):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0)
        self.angle = 90.0
        self.hit_timer = 0
        self.flight_dir = random.choice([-1, 1])
        self.spawn_time = pygame.time.get_ticks()
        self.attack_phase = "approach"
        self.phase_timer = 0
        self.is_elite = is_elite
        self.stun_timer = 0
        self.slow_timer = 0  # Zara copilot: temporal slow effect
        self.revived = False  # for revenant type

        # Determine type from ENEMY_TYPES
        if enemy_type and enemy_type in ENEMY_TYPES:
            self.type = enemy_type
        else:
            # Pick from unlocked types based on wave
            available = [k for k, v in ENEMY_TYPES.items() if v["unlock_wave"] <= wave]
            if not available:
                available = ["scout"]
            self.type = random.choice(available)

        et = ENEMY_TYPES[self.type]
        wave_boost = 1 + min(wave * ENEMY_WAVE_HP_SCALE, ENEMY_WAVE_HP_CAP)

        self.behavior = et["behavior"]
        self.health = math.ceil(et["hp"] * diff_mult * wave_boost)
        self.max_speed = min(et["speed"] * wave_boost, et["speed"] * 1.5)
        self.accel = et["accel"]
        self.turn_speed = et["turn"]
        self.radius = int(et["radius"] * 1.33)  # 1/3 larger for visibility
        self.color = et["color"]
        self.armor = et["armor"]
        self.can_shoot = et.get("shoot", False)
        self.preferred_dist = et.get("preferred_dist", 200)
        self.tier = et.get("tier", 1)
        self.enemy_name = et.get("name", self.type)
        self.shoot_timer = 0
        self.teleport_timer = 0
        self.special_timer = 0

        # Elite boost
        if self.is_elite:
            self.health = int(self.health * ELITE_MULT["hp"])
            self.max_speed *= ELITE_MULT["speed"]
            self.radius = int(self.radius * ELITE_MULT["radius"])

        self.max_health = self.health
        self._flank_side = random.choice([-1, 1])
        self._retreat_timer = 0
        self._has_retreated = False
        self._base_max_speed = self.max_speed
        # Enemy escalation: dodge & affix state
        self._dodge_cooldown = 0
        self._dodge_timer = 0
        self._dodge_dir = pygame.Vector2(0, 0)
        self._dodge_trail = []  # [(pos, alpha)] for dash afterimage
        self.elite_affix = None
        self._affix_shield_timer = 0
        self._affix_teleport_cd = 0
        # Pirate state (shared across all 6 pirate variants)
        self.is_pirate_marauder = False
        self._pm_sprite_variant = 0
        # Behavior-specific bullet visuals
        _bst = BEHAVIOR_BULLET_STYLES.get(self.behavior, {})
        self._bullet_color = _bst.get("color", ENEMY_COLOR)
        self._bullet_trail = _bst.get("trail", 6)
        self._bullet_size = _bst.get("size", 3)
        self._bullet_width = _bst.get("width", 1)
        # Size budget: compute slot cost from base radius (pre-visibility-scale)
        _base_r = et["radius"]
        self.slot_cost = ENEMY_SIZE_DEFAULT_COST
        for _thresh, _cost in ENEMY_SIZE_THRESHOLDS:
            if _base_r <= _thresh:
                self.slot_cost = _cost; break
        # Seeking missile launcher state
        self._missile_timer = 0
        self._missile_cfg = ENEMY_MISSILE_TYPES.get(self.type)
        # Laser beam state
        self._laser_cfg = ENEMY_LASER_TYPES.get(self.type)
        self._laser_cooldown = 0
        self._laser_charge = 0
        self._laser_firing = 0
        self._laser_target = None
        self._laser_target_preview = None
        self._laser_active = False
        # Sprite draw cache
        self._sprite_cache_key = None
        self._cached_sprite = None

    def update(self, player_pos, enemy_bullets, dynamic_tension=1.0, all_enemies=None, player_bullets=None, wave=1, fire_rate_mult=1.0, ai_system=None, player_vel=None, coordinator=None):
        if self.hit_timer > 0: self.hit_timer -= 1
        if self.stun_timer > 0:
            self.stun_timer -= 1
            return  # stunned enemies don't act
        if self.slow_timer > 0:
            self.slow_timer -= 1
        self.phase_timer += 1
        # Lead targeting setup
        _pvel = player_vel if player_vel is not None else pygame.Vector2(0, 0)
        _lead_factor = LEAD_FACTOR_BY_TIER.get(self.tier, 0.0)
        _is_volley = coordinator.is_volley if coordinator else False
        # Escalation: dodge cooldown
        if self._dodge_cooldown > 0: self._dodge_cooldown -= 1
        # Escalation: affix timers
        if self._affix_shield_timer > 0: self._affix_shield_timer -= 1
        if self._affix_teleport_cd > 0: self._affix_teleport_cd -= 1
        # Escalation: dodge player bullets (wave 10+, strafe/snipe/orbit)
        _can_dodge = self.behavior in ("strafe", "snipe", "orbit")
        _dodge_wave_ok = wave >= ESCALATION_DODGE_WAVE
        if _dodge_wave_ok and self._dodge_cooldown <= 0 and self._dodge_timer <= 0 and _can_dodge:
            if player_bullets:
                for pb in player_bullets:
                    _pb_pos = pb.get("pos")
                    if _pb_pos and _pb_pos.distance_to(self.pos) < 80:
                        # Compute dodge direction relative to enemy's CURRENT heading
                        # Never dodge backwards — always slide sideways/forward
                        _heading = pygame.Vector2(math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle)))
                        _pb_dir = pb.get("dir", pygame.Vector2(0, 1))
                        _perp = pygame.Vector2(-_pb_dir.y, _pb_dir.x) * self._flank_side
                        if _perp.length() > 0:
                            _perp = _perp.normalize()
                        else:
                            _perp = pygame.Vector2(self._flank_side, 0)
                        # Blend perpendicular dodge with forward heading so the enemy
                        # never reverses — 60% sideways, 40% forward momentum
                        _dodge_blend = (_perp * 0.6 + _heading * 0.4)
                        if _dodge_blend.length() > 0:
                            _dodge_blend = _dodge_blend.normalize()
                        self._dodge_dir = _dodge_blend
                        self._dodge_timer = 14  # shorter burst, smoother
                        self._dodge_cooldown = 70
                        # Snapshot trail start position for dash visual
                        self._dodge_trail = []
                        break
        # Dodge trail decay (persists a few frames after dodge ends for visual)
        if self._dodge_trail:
            self._dodge_trail = [(p, a - 18) for p, a in self._dodge_trail if a > 18]
        if self._dodge_timer > 0:
            self._dodge_timer -= 1
            # Record trail position for dash afterimage
            self._dodge_trail.append((pygame.Vector2(self.pos), 180))
            if len(self._dodge_trail) > 6:
                self._dodge_trail.pop(0)
            # Apply dodge as velocity impulse (ease-out: stronger at start, fades)
            _dodge_strength = (self._dodge_timer / 14.0) * 2.2  # ease-out curve
            self.vel += self._dodge_dir * self.max_speed * _dodge_strength * dynamic_tension * 0.35
            # Cap velocity during dodge to prevent insane speeds
            _dodge_cap = self.max_speed * 2.5 * dynamic_tension
            if self.vel.length() > _dodge_cap:
                self.vel.scale_to_length(_dodge_cap)
        # Escalation: teleport affix
        if self.elite_affix == "teleport" and self._affix_teleport_cd <= 0:
            self._affix_teleport_cd = 240
            self.pos = pygame.Vector2(random.randint(100, WIDTH - 100), random.randint(50, HEIGHT // 2))

        dir_to_player = player_pos - self.pos
        dist = dir_to_player.length()
        target_dir = pygame.Vector2(dir_to_player) if dist > 0 else pygame.Vector2(0, 1)

        # NEAT tactical parameter application (Layer 2)
        _eff_fr_mult = fire_rate_mult
        if ai_system and hasattr(ai_system, 'neat') and ai_system.neat:
            _neat_p = ai_system.neat.get_tactical_params(
                id(self), ai_system.tracker.get_neat_features(self.pos, self.health / max(self.max_health, 1)))
            if _neat_p:
                # Aggression scales preferred_dist (lower aggression = farther engagement)
                self.preferred_dist = ENEMY_TYPES[self.type].get("preferred_dist", 200) * (1.5 - _neat_p['aggression'])
                # Fire rate modifier from evolved network
                _eff_fr_mult = fire_rate_mult * _neat_p['fire_rate_mod']
                # Record survival tick for NEAT fitness
                ai_system.neat.record_fitness_event(id(self), 'survival_tick')

        # Behavior-based AI
        if self.behavior == "rush":
            # Rush straight at the player
            if dist > 0:
                target_dir = dir_to_player.normalize()
                # Wobble slightly
                target_dir = target_dir.rotate(math.sin(self.phase_timer * 0.1) * 10)
            # Berserker enrage at low HP
            if self.type == "berserker_e" and self.health < self.max_health * 0.3:
                self.max_speed = ENEMY_TYPES[self.type]["speed"] * 2.0

        elif self.behavior == "strafe":
            if self.attack_phase == "approach":
                if dist > self.preferred_dist:
                    perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                    if dist > 0: perp = perp.normalize()
                    target_dir = dir_to_player.normalize() * 0.7 + perp * 0.5 * self._flank_side
                else:
                    self.attack_phase = "strafe"; self.phase_timer = 0
            elif self.attack_phase == "strafe":
                perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                if dist > 0: perp = perp.normalize()
                target_dir = perp * self.flight_dir
                if dist < 120 and dist > 0: target_dir = target_dir + (-dir_to_player.normalize() * 0.6)
                # Shoot during strafe
                _strafe_period = max(10, int(40 / max(0.01, _eff_fr_mult)))
                _strafe_ready = self.phase_timer % _strafe_period == _strafe_period // 2
                _volley_fire = _is_volley and self.phase_timer % _strafe_period >= int(_strafe_period * VOLLEY_READY_THRESHOLD)
                if self.can_shoot and (_strafe_ready or _volley_fire) and dist < 400 and dist > 0:
                    _bspd = 5 * dynamic_tension
                    shoot_dir = lead_aim(self.pos, player_pos, _pvel, _bspd, _lead_factor)
                    if ai_system: shoot_dir, _ = ai_system.adjust_aim(self.pos, player_pos, shoot_dir, dist, enemy_id=id(self))
                    # Tier 3+ shoot spread
                    if self.tier >= 3:
                        for ang in [-8, 0, 8]:
                            enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(ang), "spd": 5 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                    else:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir, "spd": 5 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                if self.phase_timer > 80:
                    self.attack_phase = "retreat"; self.phase_timer = 0
            elif self.attack_phase == "retreat":
                if dist > 0:
                    target_dir = -dir_to_player.normalize()
                    perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                    if perp.length() > 0: target_dir = target_dir + perp.normalize() * 0.3 * self.flight_dir
                if self.phase_timer > 50 or dist > self.preferred_dist * 1.5:
                    self.attack_phase = "approach"; self.phase_timer = 0
                    self.flight_dir *= -1

        elif self.behavior == "snipe":
            if dist < 200: target_dir = -dir_to_player
            elif dist > 500: target_dir = dir_to_player
            else: target_dir = pygame.Vector2(-dir_to_player.y, dir_to_player.x) * self.flight_dir
            self.shoot_timer += 1 * dynamic_tension * _eff_fr_mult
            fire_rate = 70 if self.tier >= 3 else 90
            _snipe_ready = self.shoot_timer > fire_rate
            _snipe_volley = _is_volley and self.shoot_timer > fire_rate * VOLLEY_READY_THRESHOLD
            if self.can_shoot and (_snipe_ready or _snipe_volley):
                # Determine bullet speed for lead calculation
                _snipe_bspd = 7 if self.type == "artillery" else (8 if self.type == "judicator" else 6)
                _snipe_bspd *= dynamic_tension
                shoot_dir = lead_aim(self.pos, player_pos, _pvel, _snipe_bspd, _lead_factor) if dist > 0 else pygame.Vector2(0, 1)
                if ai_system: shoot_dir, _ = ai_system.adjust_aim(self.pos, player_pos, shoot_dir, dist, enemy_id=id(self))
                # Artillery fires AoE
                if self.type == "artillery":
                    for ang in [-5, 0, 5]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(ang), "spd": 7 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                # Judicator fires explosive rounds
                elif self.type == "judicator":
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir, "spd": 8 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                else:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir, "spd": 6 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                self.shoot_timer = 0

        elif self.behavior == "orbit":
            if dist < self.preferred_dist * 0.6:
                if dist > 0: target_dir = -dir_to_player
            elif dist < self.preferred_dist * 1.3:
                perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                if dist > 0: perp = perp.normalize()
                target_dir = perp * self.flight_dir + dir_to_player.normalize() * 0.2
            _orbit_fr = max(10, int((80 if self.tier >= 4 else (100 if self.tier >= 3 else 120)) / max(0.01, _eff_fr_mult)))
            _orbit_ready = self.phase_timer % _orbit_fr == _orbit_fr // 2
            _orbit_volley = _is_volley and self.phase_timer % _orbit_fr >= int(_orbit_fr * VOLLEY_READY_THRESHOLD)
            if self.can_shoot and (_orbit_ready or _orbit_volley) and dist < 400 and dist > 0:
                _orbit_bspd = 4.5 * dynamic_tension
                shoot_dir = lead_aim(self.pos, player_pos, _pvel, _orbit_bspd, _lead_factor)
                if ai_system: shoot_dir, _ = ai_system.adjust_aim(self.pos, player_pos, shoot_dir, dist, enemy_id=id(self))
                if self.type in ("goliath", "colossus", "annihilator"):
                    for spread in [-12, -4, 4, 12]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(spread), "spd": 4.5 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                elif self.type in ("juggernaut", "brute", "dreadnought", "harbinger"):
                    for spread in [-10, 0, 10]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(spread), "spd": 4.5 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                else:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir, "spd": 4.5 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})

        elif self.behavior == "teleport":
            self.teleport_timer += 1 * dynamic_tension
            teleport_cd = 120 if self.tier >= 4 else 180
            if self.teleport_timer > teleport_cd:
                angle = random.uniform(0, math.pi * 2)
                t_pos = player_pos + pygame.Vector2(math.cos(angle) * self.preferred_dist, math.sin(angle) * self.preferred_dist)
                self.pos.x = max(30, min(WIDTH-30, t_pos.x))
                self.pos.y = max(30, min(HEIGHT-30, t_pos.y))
                self.vel = pygame.Vector2(0, 0)
                self.teleport_timer = 0
                if self.can_shoot and dist > 0:
                    _tp_bspd = 6 * dynamic_tension
                    _tp_dir = lead_aim(self.pos, player_pos, _pvel, _tp_bspd, _lead_factor)
                    if ai_system: _tp_dir, _ = ai_system.adjust_aim(self.pos, player_pos, _tp_dir, dist, enemy_id=id(self))
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _tp_dir, "spd": _tp_bspd, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
            if dist < 150: target_dir = -dir_to_player
            elif dist < 300:
                perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                if dist > 0: perp = perp.normalize()
                target_dir = perp * self.flight_dir

        elif self.behavior == "swarm":
            time_offset = (pygame.time.get_ticks() - self.spawn_time) * 0.004
            wobble = math.sin(time_offset) * 55
            if dist > self.preferred_dist:
                if dist > 0: target_dir = dir_to_player.rotate(wobble)
            else:
                perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                if dist > 0: perp = perp.normalize()
                escape = -dir_to_player.normalize() if dist > 0 else pygame.Vector2(0, -1)
                target_dir = perp * self.flight_dir + escape * 0.4

        elif self.behavior == "bomb":
            # Move toward player slowly, explode on proximity
            if dist > 0:
                target_dir = dir_to_player.normalize()

        elif self.behavior == "tank":
            # Like orbit but slower, more deliberate
            if dist < self.preferred_dist * 0.5:
                if dist > 0: target_dir = -dir_to_player
            elif dist < self.preferred_dist * 1.4:
                perp = pygame.Vector2(-dir_to_player.y, dir_to_player.x)
                if dist > 0: perp = perp.normalize()
                target_dir = perp * self.flight_dir + dir_to_player.normalize() * 0.15
            _tank_fr = max(10, int((60 if self.tier >= 5 else (80 if self.tier >= 4 else 100)) / max(0.01, _eff_fr_mult)))
            _tank_ready = self.phase_timer % _tank_fr == _tank_fr // 2
            _tank_volley = _is_volley and self.phase_timer % _tank_fr >= int(_tank_fr * VOLLEY_READY_THRESHOLD)
            if self.can_shoot and (_tank_ready or _tank_volley) and dist < 400 and dist > 0:
                _tank_bspd = 4 * dynamic_tension
                shoot_dir = lead_aim(self.pos, player_pos, _pvel, _tank_bspd, _lead_factor)
                if ai_system: shoot_dir, _ = ai_system.adjust_aim(self.pos, player_pos, shoot_dir, dist, enemy_id=id(self))
                if self.radius >= 35:  # big tanks get spread
                    for spread in [-15, -5, 5, 15]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(spread), "spd": 4 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                else:
                    for spread in [-8, 0, 8]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(spread), "spd": 4 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})

        # Seeking missile fire (independent of normal shots)
        if self._missile_cfg and dist > 0 and dist < 500:
            self._missile_timer += 1 * dynamic_tension * _eff_fr_mult
            if self._missile_timer >= self._missile_cfg["cooldown"]:
                self._missile_timer = 0
                _mspd_lead = self._missile_cfg.get("speed", MISSILE_SPEED) * dynamic_tension
                _mdir = lead_aim(self.pos, player_pos, _pvel, _mspd_lead, _lead_factor) if dist > 0 else pygame.Vector2(0, 1)
                if ai_system: _mdir, _ = ai_system.adjust_aim(self.pos, player_pos, _mdir, dist, enemy_id=id(self))
                _mcount = self._missile_cfg["count"]
                _mspd = self._missile_cfg.get("speed", MISSILE_SPEED) * dynamic_tension
                for _mi in range(_mcount):
                    _m_spread = (_mi - (_mcount - 1) / 2) * 15
                    enemy_bullets.append({
                        "pos": pygame.Vector2(self.pos), "dir": _mdir.rotate(_m_spread),
                        "spd": _mspd, "homing": MISSILE_HOMING_RATE, "life": MISSILE_LIFE,
                        "color": MISSILE_COLOR, "bsize": MISSILE_SIZE, "bwidth": 2,
                        "trail_len": 10, "_owner": self, "_missile": True,
                    })

        # Laser beam charge/fire state machine (sniper-type enemies)
        if self._laser_cfg and dist > 0:
            self._laser_cooldown += 1 * dynamic_tension * _eff_fr_mult
            if self._laser_cooldown >= self._laser_cfg["cooldown"] and not self._laser_active:
                self._laser_active = True
                self._laser_charge = 0
                self._laser_firing = 0
                self._laser_cooldown = 0
            if self._laser_active:
                if self._laser_firing > 0:
                    self._laser_firing -= 1
                    if self._laser_firing <= 0:
                        self._laser_active = False
                        self._laser_target = None
                else:
                    self._laser_charge += 1
                    self._laser_target_preview = pygame.Vector2(player_pos)
                    if self._laser_charge >= LASER_CHARGE_FRAMES:
                        _ldir = player_pos - self.pos
                        if _ldir.length() > 0:
                            self._laser_target = _ldir.normalize()
                            if ai_system: self._laser_target, _ = ai_system.adjust_aim(self.pos, player_pos, self._laser_target, _ldir.length(), enemy_id=id(self))
                            self._laser_firing = LASER_FIRE_FRAMES
                        else:
                            self._laser_active = False

        # Low-HP retreat: strafe/orbit/snipe enemies flee when below 25% HP (triggers once)
        if self._retreat_timer > 0:
            self._retreat_timer -= 1
            if dist > 0: target_dir = -dir_to_player.normalize() + pygame.Vector2(self._flank_side * 0.3, 0)
            self.max_speed = self._base_max_speed * 1.5
            if self._retreat_timer <= 0:
                self.max_speed = self._base_max_speed  # Restore speed when retreat ends
        elif not self._has_retreated and self.health < self.max_health * 0.25 and self.behavior in ("strafe", "orbit", "snipe"):
            self._retreat_timer = 120  # retreat for 2 seconds then re-engage
            self._has_retreated = True

        # Swarm pack coordination: +20% speed when near allies (check every 15 frames)
        if self.behavior == "swarm" and all_enemies and self.phase_timer % 15 == 0:
            _nearby = 0
            for o in all_enemies:
                if o is not self and o.behavior == "swarm":
                    _dx = o.pos.x - self.pos.x; _dy = o.pos.y - self.pos.y
                    if _dx * _dx + _dy * _dy < 10000:  # 100^2
                        _nearby += 1
                        if _nearby >= 2: break
            if _nearby >= 2:
                self.max_speed = self._base_max_speed * 1.2
            else:
                self.max_speed = self._base_max_speed

        # Separation force (every 3rd frame, squared distance)
        if all_enemies and self.phase_timer % 3 == 0:
            sep = pygame.Vector2(0, 0)
            for other in all_enemies:
                if other is self: continue
                _dx = self.pos.x - other.pos.x; _dy = self.pos.y - other.pos.y
                _dsq = _dx * _dx + _dy * _dy
                _min_sep = (self.radius + other.radius) * 2.5
                _min_sq = _min_sep * _min_sep
                if 0 < _dsq < _min_sq:
                    _d = math.sqrt(_dsq)
                    sep.x += (_dx / _d) * ((_min_sep - _d) / _min_sep)
                    sep.y += (_dy / _d) * ((_min_sep - _d) / _min_sep)
            if sep.x != 0 or sep.y != 0:
                if target_dir.length() > 0:
                    target_dir = target_dir.normalize() + sep * 0.6

        # Edge avoidance — radius-aware, two layers:
        # 1) Steer target_dir away from edges (gradual turn)
        # 2) Direct velocity push away from edges (immediate, strong)
        _em = self.radius + ENEMY_EDGE_MARGIN  # avoidance zone scales with enemy size
        _edge_steer = pygame.Vector2(0, 0)
        if self.pos.x < _em:
            _edge_steer.x = (_em - self.pos.x) / max(_em, 1)
        elif self.pos.x > WIDTH - _em:
            _edge_steer.x = -((self.pos.x - (WIDTH - _em)) / max(_em, 1))
        if self.pos.y < _em:
            _edge_steer.y = (_em - self.pos.y) / max(_em, 1)
        elif self.pos.y > HEIGHT - _em:
            _edge_steer.y = -((self.pos.y - (HEIGHT - _em)) / max(_em, 1))
        if _edge_steer.x != 0 or _edge_steer.y != 0:
            target_dir = target_dir + _edge_steer * ENEMY_EDGE_STRENGTH

        # Smooth rotation
        if target_dir.length() > 0:
            desired_angle = math.degrees(math.atan2(target_dir.y, target_dir.x))
            angle_diff = (desired_angle - self.angle + 180) % 360 - 180
            turn_amt = min(abs(angle_diff), self.turn_speed * dynamic_tension)
            self.angle += turn_amt if angle_diff > 0 else -turn_amt

        # Thrust & momentum
        thrust = pygame.Vector2(math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle)))
        self.vel += thrust * (self.accel * dynamic_tension)
        self.vel *= 0.95
        _eff_speed = self.max_speed * dynamic_tension
        if self.slow_timer > 0:
            _eff_speed *= 0.4  # Zara temporal slow: 60% speed reduction
        if self.vel.length() > _eff_speed:
            self.vel.scale_to_length(_eff_speed)

        # Direct velocity push from edges — strong spring force prevents wall-riding
        _push_zone = self.radius + 30  # push starts just outside clamp boundary
        if self.pos.y > 20:
            if self.pos.x < _push_zone:
                self.vel.x += (_push_zone - self.pos.x) * 0.15
            elif self.pos.x > WIDTH - _push_zone:
                self.vel.x -= (self.pos.x - (WIDTH - _push_zone)) * 0.15
            if self.pos.y < _push_zone:
                self.vel.y += (_push_zone - self.pos.y) * 0.15
            elif self.pos.y > HEIGHT - _push_zone:
                self.vel.y -= (self.pos.y - (HEIGHT - _push_zone)) * 0.15

        self.pos += self.vel

        # Hard clamp — uses enemy radius so sprite never goes off-screen
        _clamp_r = self.radius + 5
        if self.pos.y > 20:
            self.pos.x = max(_clamp_r, min(WIDTH - _clamp_r, self.pos.x))
            self.pos.y = max(_clamp_r, min(HEIGHT - _clamp_r, self.pos.y))

        # Cloaked decloak logic
        if getattr(self, '_cloaked', False):
            _dist_to_player = self.pos.distance_to(pygame.Vector2(player_pos))
            if _dist_to_player < 200:
                self._cloak_alpha = min(255, getattr(self, '_cloak_alpha', 0) + 12)
                if self._cloak_alpha >= 255:
                    self._cloaked = False
            elif getattr(self, '_cloak_alpha', 0) > 30:
                self._cloak_alpha = max(30, self._cloak_alpha - 3)

    def draw(self, screen, sx=0, sy=0):
        # Rift-phased enemies are invisible (Phantom Zone)
        if getattr(self, '_rift_phased', False):
            # Draw faint ghost outline only
            _gx, _gy = int(self.pos.x + sx), int(self.pos.y + sy)
            pygame.draw.circle(screen, (80, 80, 120), (_gx, _gy), int(self.radius), 1)
            return
        # Cloaked enemy rendering — skip draw if fully invisible
        if getattr(self, '_cloaked', False) and getattr(self, '_cloak_alpha', 0) < 10:
            return

        if sx or sy:
            self.pos.x += sx; self.pos.y += sy
        color = (255, 255, 255) if self.hit_timer > 0 else self.color
        dark = tuple(max(0, c // 3) for c in color)
        accent = tuple(min(255, c + 60) for c in color)

        # Stun visual
        if self.stun_timer > 0:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.01))
            pygame.draw.circle(screen, (int(100*pulse), int(200*pulse), int(255*pulse)),
                (int(self.pos.x), int(self.pos.y)), self.radius + 12, 2)

        # Slow visual (Zara temporal effect)
        if self.slow_timer > 0:
            _sl_pulse = abs(math.sin(pygame.time.get_ticks() * 0.008)) * 0.6 + 0.4
            _sl_col = (int(120 * _sl_pulse), int(80 * _sl_pulse), int(200 * _sl_pulse))
            pygame.draw.circle(screen, _sl_col, (int(self.pos.x), int(self.pos.y)), self.radius + 8, 1)

        # Dodge dash afterimage trail
        if self._dodge_trail:
            for _dt_pos, _dt_alpha in self._dodge_trail:
                _dt_a = max(0, min(255, _dt_alpha))
                _dt_x, _dt_y = int(_dt_pos.x), int(_dt_pos.y)
                _dt_r = max(2, int(self.radius * (_dt_a / 255.0) * 0.7))
                _dt_col = (min(255, color[0]), min(255, color[1]), min(255, color[2]))
                _dt_faded = (max(0, _dt_col[0] * _dt_a // 510),
                             max(0, _dt_col[1] * _dt_a // 510),
                             max(0, _dt_col[2] * _dt_a // 510))
                pygame.draw.circle(screen, _dt_faded, (_dt_x, _dt_y), _dt_r)
        # Dodge speed lines (during active dodge)
        if self._dodge_timer > 0:
            _dsh_x, _dsh_y = int(self.pos.x), int(self.pos.y)
            for _li in range(3):
                _line_offset = pygame.Vector2(-self._dodge_dir.y, self._dodge_dir.x) * ((_li - 1) * 8)
                _trail_start = self.pos - self._dodge_dir * (self.radius + 6 + _li * 4) + _line_offset
                _trail_end = self.pos - self._dodge_dir * (self.radius + 18 + _li * 6) + _line_offset
                _line_a = min(255, int(180 * (self._dodge_timer / 14.0)))
                _line_col = (min(255, accent[0] * _line_a // 255),
                             min(255, accent[1] * _line_a // 255),
                             min(255, accent[2] * _line_a // 255))
                pygame.draw.line(screen, _line_col, (int(_trail_start.x), int(_trail_start.y)),
                    (int(_trail_end.x), int(_trail_end.y)), 1)

        # Elite visuals
        if self.is_elite:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.005)) * 0.5 + 0.5
            gold = (int(255*pulse), int(215*pulse), 0)
            pygame.draw.circle(screen, gold, (int(self.pos.x), int(self.pos.y)), self.radius + 10, 2)
            for i in range(3):
                px = self.pos.x - 8 + i * 8
                py = self.pos.y - self.radius - 16
                pygame.draw.polygon(screen, (255, 215, 0), [(px, py), (px+3, py-6), (px+6, py)])
            bw = self.radius * 2.5
            pygame.draw.rect(screen, (80, 0, 0), (self.pos.x - bw/2, self.pos.y - self.radius - 8, bw, 4))
            pygame.draw.rect(screen, (255, 215, 0), (self.pos.x - bw/2, self.pos.y - self.radius - 8, bw * (self.health / self.max_health), 4))

        # Pirate visuals (all 6 variants share this overlay)
        if self.is_pirate_marauder:
            _px, _py = int(self.pos.x), int(self.pos.y)
            _ticks = pygame.time.get_ticks()
            # Crimson pulsing ring
            _pm_pulse = abs(math.sin(_ticks * 0.006)) * 0.5 + 0.5
            _pm_ring_r = self.radius + 14
            _pm_col = (int(220 * _pm_pulse), int(50 * _pm_pulse), int(60 * _pm_pulse))
            pygame.draw.circle(screen, _pm_col, (_px, _py), _pm_ring_r, 2)
            # Inner accent ring
            pygame.draw.circle(screen, (255, 120, 80), (_px, _py), _pm_ring_r - 3, 1)
            # Skull crossbones above head (X shape)
            _skull_y = _py - self.radius - 22
            _skull_col = (255, 200, 100) if _pm_pulse > 0.6 else (200, 150, 80)
            pygame.draw.line(screen, _skull_col, (_px - 5, _skull_y - 4), (_px + 5, _skull_y + 4), 2)
            pygame.draw.line(screen, _skull_col, (_px + 5, _skull_y - 4), (_px - 5, _skull_y + 4), 2)
            pygame.draw.circle(screen, _skull_col, (_px, _skull_y), 3, 1)
            # Health bar (wider, always visible)
            _pm_bw = self.radius * 3.0
            _pm_bx = _px - _pm_bw / 2
            _pm_by = _py - self.radius - 12
            pygame.draw.rect(screen, (80, 10, 10), (_pm_bx - 1, _pm_by - 1, _pm_bw + 2, 6))
            _hp_frac = max(0, self.health / max(1, self.max_health))
            _hp_col = (220, 50, 60) if _hp_frac > 0.3 else (255, 80, 30)
            pygame.draw.rect(screen, _hp_col, (_pm_bx, _pm_by, _pm_bw * _hp_frac, 4))
            # Name label (read from ENEMY_TYPES for variant-specific name)
            _pm_name = ENEMY_TYPES.get(self.type, {}).get("name", "PIRATE")
            _pm_name_surf = Enemy._pm_font.render(_pm_name.upper(), True, (255, 180, 120))
            screen.blit(_pm_name_surf, (_px - _pm_name_surf.get_width() // 2, _pm_by - 14))
            # Armor state indicator
            if self.armor == "SHIELDED":
                _sh_txt = Enemy._pm_font.render("SHIELDED", True, (100, 180, 255))
                screen.blit(_sh_txt, (_px - _sh_txt.get_width() // 2, _pm_by + 8))
            elif self.armor == "ARMORED":
                _ar_txt = Enemy._pm_font.render("ARMORED", True, (255, 150, 50))
                screen.blit(_ar_txt, (_px - _ar_txt.get_width() // 2, _pm_by + 8))

        # Armor indicator
        if self.armor == "SHIELDED":
            shield_r = self.radius + 8
            pts = []
            for i in range(6):
                a = math.radians(60 * i + 30)
                pts.append((int(self.pos.x + math.cos(a) * shield_r), int(self.pos.y + math.sin(a) * shield_r)))
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 0.5 + 0.5
            sc = (int(ENERGY_COLOR[0]*pulse), int(ENERGY_COLOR[1]*pulse), int(ENERGY_COLOR[2]*pulse))
            pygame.draw.polygon(screen, sc, pts, 2)
        elif self.armor == "ARMORED":
            r = self.radius + 6; x, y = int(self.pos.x), int(self.pos.y); bk = 8
            for cx, cy in [(x-r,y-r),(x+r,y-r),(x-r,y+r),(x+r,y+r)]:
                dx = bk if cx == x-r else -bk
                dy = bk if cy == y-r else -bk
                pygame.draw.line(screen, EXPLOSIVE_COLOR, (cx, cy), (cx+dx, cy), 2)
                pygame.draw.line(screen, EXPLOSIVE_COLOR, (cx, cy), (cx, cy+dy), 2)

        def rp(dx, dy):
            a = math.radians(self.angle); ca, sa = math.cos(a), math.sin(a)
            return (self.pos.x + dx*ca - dy*sa, self.pos.y + dx*sa + dy*ca)

        # Cloaker/Shadow visibility
        if self.type in ("cloaker", "shadow") and self.behavior == "teleport":
            if self.teleport_timer > 60 or self.hit_timer > 0:
                pass  # visible
            else:
                # Nearly invisible
                body = [rp(self.radius,0), rp(4,-8), rp(-6,-10), rp(-self.radius,-6),
                        rp(-self.radius-4,0), rp(-self.radius,6), rp(-6,10), rp(4,8)]
                if len(body) >= 3:
                    pygame.draw.polygon(screen, dark, body, 1)
                if sx or sy:
                    self.pos.x -= sx; self.pos.y -= sy
                return

        # Sprite-based rendering — cached rotate+scale (rotate hi-res first, then scale)
        if self.is_pirate_marauder:
            # Try variant-specific key first, then indexed fallback
            _pv = getattr(self, '_pm_sprite_variant', 0)
            sprite = get_sprite("enemy", self.type) or get_sprite("enemy", f"pirate_marauder_{_pv}")
        else:
            sprite = get_sprite("enemy", self.type)
        if sprite:
            # Target game size based on radius (matching procedural sprite sizing)
            _game_sz = max(20, int(self.radius * 4.9))
            _swarm_pulse = False
            if self.type == "tick" or self.behavior == "swarm":
                _game_sz = int(_game_sz * (1.0 + math.sin(pygame.time.get_ticks() * 0.02) * 0.15))
                _swarm_pulse = True
            # Snap angle to 10-degree increments for caching (fewer rotated surfaces)
            _ang_snap = round(self.angle / 10) * 10
            # Offset: sprite sheet art faces UP, game angle 0 = right.
            # Procedural sprites face right and use -angle for pygame.rotate (CCW).
            # For sheet sprites facing up, subtract 90 to convert to right-facing base.
            _rot_angle = -_ang_snap - 90
            _cache_key = (_game_sz, _ang_snap, _swarm_pulse)
            if self._sprite_cache_key != _cache_key:
                # Rotate the hi-res sprite FIRST (preserves detail), then scale down
                _rotated = pygame.transform.rotate(sprite, _rot_angle)
                # Scale the rotated result to game size (rotate expands bounding box,
                # so scale proportionally to keep the sprite fitting its radius)
                _rot_w, _rot_h = _rotated.get_size()
                _src_w, _src_h = sprite.get_size()
                # The rotation inflates the bounding box; scale so the content
                # portion matches the target game size
                _scale_f = _game_sz / max(1, min(_src_w, _src_h))
                _final_w = max(4, int(_rot_w * _scale_f))
                _final_h = max(4, int(_rot_h * _scale_f))
                self._sprite_rotated = pygame.transform.smoothscale(_rotated, (_final_w, _final_h))
                self._sprite_cache_key = _cache_key
            draw_surf = self._sprite_rotated
            if self.hit_timer > 0:
                draw_surf = draw_surf.copy()
                draw_surf.fill((200, 200, 200), special_flags=pygame.BLEND_RGB_ADD)
            rect = draw_surf.get_rect(center=(int(self.pos.x), int(self.pos.y)))
            screen.blit(draw_surf, rect)
        else:
            # Fallback: draw based on tier
            if self.tier >= 4:
                # Complex polygon for high-tier
                pts = []
                sides = 6 + self.tier
                for i in range(sides):
                    a = math.radians(360 / sides * i + self.angle)
                    r = self.radius * (0.85 + (i % 2) * 0.15)
                    pts.append((int(self.pos.x + math.cos(a) * r), int(self.pos.y + math.sin(a) * r)))
                pygame.draw.polygon(screen, color, pts)
                pygame.draw.polygon(screen, dark, pts, 2)
                # Inner detail
                pygame.draw.circle(screen, accent, (int(self.pos.x), int(self.pos.y)), max(3, self.radius // 3))
            elif self.tier >= 2:
                # Arrow shape for mid-tier
                body = [rp(self.radius, 0), rp(-self.radius*0.6, -self.radius*0.7),
                        rp(-self.radius*0.3, 0), rp(-self.radius*0.6, self.radius*0.7)]
                pygame.draw.polygon(screen, color, body)
                pygame.draw.polygon(screen, dark, body, 1)
                pygame.draw.circle(screen, accent, (int(rp(self.radius*0.3, 0)[0]), int(rp(self.radius*0.3, 0)[1])), max(2, self.radius // 4))
            else:
                # Basic triangle for tier 1
                body = [rp(self.radius, 0), rp(-self.radius*0.7, -self.radius*0.6),
                        rp(-self.radius*0.7, self.radius*0.6)]
                pygame.draw.polygon(screen, color, body)
                pygame.draw.polygon(screen, dark, body, 1)
                pygame.draw.circle(screen, accent, (int(rp(self.radius*0.2, 0)[0]), int(rp(self.radius*0.2, 0)[1])), max(2, self.radius // 5))

        # Health bars for tougher enemies
        if self.max_health > 3 and not self.is_elite:
            bw = self.radius * 2
            pygame.draw.rect(screen, (100,0,0), (self.pos.x-self.radius, self.pos.y-self.radius-10, bw, 4))
            pygame.draw.rect(screen, (0,255,0), (self.pos.x-self.radius, self.pos.y-self.radius-10, bw*(self.health/self.max_health), 4))

        # Tier badge
        if self.tier >= 3:
            tier_colors = {3: (255, 200, 50), 4: (255, 100, 50), 5: (255, 50, 50)}
            tc = tier_colors.get(self.tier, (200, 200, 200))
            pygame.draw.circle(screen, tc, (int(self.pos.x + self.radius), int(self.pos.y - self.radius)), 4)

        # Phase shift affix visual
        if getattr(self, '_affix_phase_active', False):
            import math as _m
            _flicker = abs(_m.sin(pygame.time.get_ticks() * 0.015)) * 0.6 + 0.2
            # Draw a shimmering outline
            pygame.draw.circle(screen, (160, 120, 255), (int(self.pos.x), int(self.pos.y)), int(self.radius + 4), 2)

        # Bounty target label + gold glow
        if getattr(self, 'is_bounty', False):
            _bn = getattr(self, '_bounty_name', '')
            if _bn:
                _bt_s = Enemy._bounty_font.render(_bn.upper(), True, (255, 215, 0))
                _bt_x = int(self.pos.x) - _bt_s.get_width() // 2
                _bt_y = int(self.pos.y) - self.radius - 18
                screen.blit(_bt_s, (_bt_x, _bt_y))
                # Gold glow ring
                pygame.draw.circle(screen, (255, 215, 0), (int(self.pos.x), int(self.pos.y)), int(self.radius + 6), 2)

        if sx or sy:
            self.pos.x -= sx; self.pos.y -= sy


class Boss:
    """Much harder bosses with enrage mechanics and multi-phase attacks."""
    def __init__(self, diff_mult, wave=5):
        self.pos = pygame.Vector2(WIDTH // 2, -100)
        self.target_y = 120
        self.wave = wave
        self.diff_mult = diff_mult
        # Boss rotation: 15 bosses cycle every 75 waves
        boss_index = ((wave // 5) - 1) % len(BOSS_ORDER)
        cycle = ((wave // 5) - 1) // len(BOSS_ORDER)
        cycle_mult = 1.0 + min(cycle, 2) * 0.25  # +25% per cycle, caps at 1.5x
        wave_scale = min(4.0, 1 + (wave // 5) * 0.25)  # caps at 4x
        self.boss_name = BOSS_ORDER[boss_index]
        self.boss_type = BOSS_TYPES[self.boss_name]

        hp_mult = self.boss_type["hp_mult"]
        self.health = math.ceil(300 * hp_mult * diff_mult * wave_scale * cycle_mult)
        self.max_health = self.health
        self.radius = 80  # 1/3 larger for visibility
        self.hit_timer = 0; self.timer = 0; self.phase = 1; self.angle = 0; self.phase_cooldown = 0
        self.armor = self.boss_type["armor"]
        self.base_armor = self.armor
        self.color = self.boss_type["color"]
        self.summon_timer = 0
        self.summon_interval = self.boss_type["summon_interval"]
        self.summon_type = self.boss_type["summon"]
        self.pending_summons = []
        self.enraged = False
        self.enrage_timer = 0
        self.move_pattern_timer = 0
        self.move_target = pygame.Vector2(WIDTH // 2, 120)
        self.stun_timer = 0
        self.slow_timer = 0  # Zara copilot: temporal slow effect
        # Boss special attack state (initialized here to avoid hasattr checks)
        self._charge_target = None
        self._charge_timer = 0
        self._siege_timer = 0
        self._gravity_timer = 0
        self._phase_changed = 0
        self._shield_invuln = False
        self._scaled_boss_sprite = None
        self._phase_pause = 0

    def update(self, player_pos, enemy_bullets, dynamic_tension=1.0, ai_system=None, player_vel=None):
        if self.stun_timer > 0:
            self.stun_timer -= 1
            if self.hit_timer > 0: self.hit_timer -= 1
            return
        if self.slow_timer > 0:
            self.slow_timer -= 1
        if self.hit_timer > 0: self.hit_timer -= 1
        if self.pos.y < self.target_y:
            self.pos.y += 2 * dynamic_tension; return

        self.timer += 1 * dynamic_tension
        self.summon_timer += 1
        self.move_pattern_timer += 1
        hp_pct = self.health / self.max_health

        # Phase transitions (with cooldown to prevent rapid cycling)
        if self.phase_cooldown > 0:
            self.phase_cooldown -= 1
        else:
            new_phase = self.phase
            if hp_pct < 0.15: new_phase = 4
            elif hp_pct < 0.3: new_phase = 3
            elif hp_pct < 0.6: new_phase = 2
            if new_phase != self.phase:
                self.phase = new_phase; self.phase_cooldown = 45  # 0.75s cooldown
                # Early bosses get longer recovery windows so players can breathe
                _early_boss = self.boss_name in ("Sentinel", "Ironclad")
                self._phase_pause = 180 if _early_boss else 120  # recovery window — boss stops firing
                # Telegraph: flag for playing_state to show warning text
                self._phase_changed = new_phase

        # Enrage check
        enrage_threshold = self.boss_type.get("enrage_hp", 0.2)
        if hp_pct < enrage_threshold and not self.enraged:
            self.enraged = True
            self.enrage_timer = 300  # 5 seconds of enrage burst

        if self.enrage_timer > 0:
            self.enrage_timer -= 1

        # Boss movement - bosses now move around
        if self.move_pattern_timer > 120:
            self.move_pattern_timer = 0
            pad = 150
            self.move_target = pygame.Vector2(
                random.randint(pad, WIDTH - pad),
                random.randint(80, 200)
            )
        move_dir = self.move_target - self.pos
        if move_dir.length() > 5 and self._charge_timer <= 0 and self._siege_timer <= 0:
            move_spd = 1.5 if self.phase >= 3 else 1.0
            if self.enraged: move_spd *= self.boss_type.get("enrage_speed", 1.5)
            if self.slow_timer > 0: move_spd *= 0.4  # Zara temporal slow
            self.pos += move_dir.normalize() * move_spd * dynamic_tension

        # Overlord cycles armor each phase (phase 1 only; phase 2+ uses faster cycling in _boss_special)
        if self.boss_name == "Overlord" and self.phase == 1:
            armors = ["SHIELDED", "ARMORED", "UNARMORED"]
            self.armor = armors[(int(self.timer) // 300) % 3]

        dist = (player_pos - self.pos).length()
        _boss_pvel = player_vel if player_vel is not None else pygame.Vector2(0, 0)
        # Lead targeting for boss aimed shots (BOSS_LEAD_FACTOR = 0.5 for moderate prediction)
        base_dir = lead_aim(self.pos, player_pos, _boss_pvel, 6 * dynamic_tension, BOSS_LEAD_FACTOR) if dist > 0 else pygame.Vector2(0, 1)
        # AI aim adjustment for boss aimed shots (rotational patterns remain unaffected)
        if ai_system and dist > 0:
            base_dir, _ = ai_system.adjust_aim(self.pos, player_pos, base_dir, dist, enemy_id=id(self))

        fire_mult = self.boss_type.get("enrage_fire", 2.0) if self.enraged else 1.0
        _dt_fm = max(0.01, dynamic_tension * fire_mult)

        # Phase pause: boss stops firing during phase transition recovery
        if self._phase_pause > 0:
            self._phase_pause -= 1
            return

        # Phase 1: Aimed shots
        if self.phase == 1:
            rate = max(10, int(35 / _dt_fm))
            if int(self.timer) % rate == 0:
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir, "spd": 6 * dynamic_tension})

        # Phase 2: Rotating spread + aimed + burst
        elif self.phase == 2:
            rate = max(4, int(10 / _dt_fm))
            if int(self.timer) % rate == 0:
                self.angle += 0.4
                enemy_bullets.append({"pos": pygame.Vector2(self.pos),
                    "dir": pygame.Vector2(math.cos(self.angle), math.sin(self.angle)), "spd": 5 * dynamic_tension})
            if int(self.timer) % max(15, int(45 / _dt_fm)) == 0:
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir, "spd": 7 * dynamic_tension})
                # Double shot
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(15), "spd": 6.5 * dynamic_tension})
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(-15), "spd": 6.5 * dynamic_tension})

        # Phase 3: Triple burst + spinning + walls
        elif self.phase == 3:
            rate = max(6, int(20 / _dt_fm))
            if int(self.timer) % rate == 0:
                for spread in [-30, -15, 0, 15, 30]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(spread), "spd": 7.5 * dynamic_tension})
            if int(self.timer) % 3 == 0:
                self.angle += 0.6
                enemy_bullets.append({"pos": pygame.Vector2(self.pos),
                    "dir": pygame.Vector2(math.cos(self.angle), math.sin(self.angle)), "spd": 4.5 * dynamic_tension})

        # Phase 4 (NEW): Desperate - bullet hell + rapid summon
        elif self.phase == 4:
            # Rapid rotating dual spiral
            if int(self.timer) % 2 == 0:
                self.angle += 0.5
                for offset in [0, math.pi]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos),
                        "dir": pygame.Vector2(math.cos(self.angle + offset), math.sin(self.angle + offset)),
                        "spd": 5 * dynamic_tension})
            # Aimed bursts
            rate = max(4, int(15 / _dt_fm))
            if int(self.timer) % rate == 0:
                for spread in [-40, -20, 0, 20, 40]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(spread), "spd": 8 * dynamic_tension})

        # Boss-specific special attacks (unique per boss type)
        self._boss_special(player_pos, enemy_bullets, dynamic_tension, base_dir)

        # Boss boundary clamp — prevent drifting/charging off screen
        _bp = BOSS_CLAMP_PAD
        self.pos.x = max(_bp, min(WIDTH - _bp, self.pos.x))
        self.pos.y = max(_bp, min(HEIGHT - _bp, self.pos.y))

        # Summoning minions
        summon_interval = self.summon_interval
        if self.phase >= 4: summon_interval = int(summon_interval * 0.4)
        elif self.phase >= 3: summon_interval = int(summon_interval * 0.6)
        if self.summon_timer >= summon_interval:
            self.summon_timer = 0
            count = 1
            if self.phase >= 2: count = 2
            if self.phase >= 3: count = 3
            if self.phase >= 4: count = 4
            for _ in range(count):
                sx = self.pos.x + random.uniform(-80, 80)
                sy = self.pos.y + random.uniform(40, 80)
                self.pending_summons.append({"type": self.summon_type, "pos": (sx, sy)})

    def _boss_special(self, player_pos, enemy_bullets, dt, base_dir):
        """Boss-specific unique attack patterns by name."""
        t = int(self.timer)

        if self.boss_name == "Sentinel" and self.phase >= 2:
            # Shield pulse: expanding ring of bullets every 240 frames
            if t % 240 == 0:
                for i in range(8):
                    a = i * (math.pi * 2 / 8)
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(a), math.sin(a)), "spd": 3.0 * dt})
            # Phase 3+: brief invulnerability window (all damage blocked for 40 out of every 300 frames)
            if self.phase >= 3 and t % 300 < 40:
                self._shield_invuln = True
            else:
                self._shield_invuln = False

        elif self.boss_name == "Ironclad" and self.phase >= 2:
            # Charge toward player: lunge every 300 frames (slower cadence)
            if t % 300 == 0 and self._charge_target is None:
                self._charge_target = pygame.Vector2(player_pos)
                self._charge_timer = 30
            if self._charge_timer > 0:
                self._charge_timer -= 1
                _cd = self._charge_target - self.pos
                if _cd.length() > 5:
                    self.pos += _cd.normalize() * 4 * dt
                # Leave damaging trail bullets
                if self._charge_timer % 6 == 0:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(0, 0), "spd": 0, "life": 75})
                if self._charge_timer <= 0:
                    self._charge_target = None; self._charge_timer = 0
                    # Phase 3+: slam shockwave on arrival
                    if self.phase >= 3:
                        for i in range(10):
                            a = i * (math.pi * 2 / 10)
                            enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(a), math.sin(a)), "spd": 4 * dt})

        elif self.boss_name == "Wraith Queen" and self.phase >= 2:
            # Teleport strike: relocate and burst every 200 frames
            if t % 200 == 0:
                pad = 150
                self.pos = pygame.Vector2(random.randint(pad, WIDTH - pad), random.randint(80, 250))
                self.move_target = pygame.Vector2(self.pos)
                # Burst from new position
                _td = (player_pos - self.pos)
                _tdir = _td.normalize() if _td.length() > 0 else pygame.Vector2(0, 1)
                for s in [-20, -10, 0, 10, 20]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _tdir.rotate(s), "spd": 7 * dt})
            # Phase 3+: summon mirror images (handled as extra summons)
            if self.phase >= 3 and t % 360 == 0:
                for _ in range(2):
                    sx = self.pos.x + random.uniform(-100, 100)
                    sy = self.pos.y + random.uniform(20, 60)
                    self.pending_summons.append({"type": self.summon_type, "pos": (sx, sy)})

        elif self.boss_name == "Hive Mind" and self.phase >= 2:
            # Focused fire: aimed rapid burst every 150 frames
            if t % 150 == 0:
                for i in range(5):
                    _delay_dir = base_dir.rotate(random.uniform(-5, 5))
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _delay_dir, "spd": (6 + i * 0.5) * dt})
            # Phase 3+: passive regen (1% max HP every 60 frames)
            if self.phase >= 3 and t % 60 == 0:
                self.health = min(self.max_health, self.health + self.max_health * 0.01)

        elif self.boss_name == "Overlord" and self.phase >= 2:
            # Faster armor cycling in phase 2+
            _cycle_rate = 180 if self.phase >= 2 else 300
            if t % _cycle_rate == 0:
                armors = ["SHIELDED", "ARMORED", "UNARMORED"]
                self.armor = armors[t // _cycle_rate % 3]
            # Phase 3+: damage-type-matching bullets based on current armor
            if self.phase >= 3 and t % 25 == 0:
                _type_colors = {"SHIELDED": (100, 200, 255), "ARMORED": (255, 150, 50), "UNARMORED": (200, 200, 200)}
                _bc = _type_colors.get(self.armor, (200, 200, 200))
                for s in [-10, 0, 10]:
                    b = {"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(s), "spd": 6 * dt}
                    b["color"] = _bc
                    enemy_bullets.append(b)

        # --- CYCLING BOSS SPECIALS (waves 30-75) ---

        elif self.boss_name == "Void Reaver" and self.phase >= 2:
            # Dimensional Rift: ring of slow bullets at random offset position
            if t % 200 == 0:
                _rx = self.pos.x + random.uniform(-150, 150)
                _ry = self.pos.y + random.uniform(-100, 100)
                _rp = pygame.Vector2(max(50, min(WIDTH - 50, _rx)), max(50, min(HEIGHT - 50, _ry)))
                for i in range(8):
                    _a = i * (math.pi * 2 / 8)
                    enemy_bullets.append({"pos": pygame.Vector2(_rp), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                          "spd": 2 * dt, "life": 180, "color": (100, 50, 200)})
            # Phase 3+: teleport + homing burst
            if self.phase >= 3 and t % 300 == 0:
                _pad = 150
                self.pos = pygame.Vector2(random.randint(_pad, WIDTH - _pad), random.randint(80, 250))
                self.move_target = pygame.Vector2(self.pos)
                for i in range(16):
                    _a = i * (math.pi * 2 / 16)
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                          "spd": 4 * dt, "homing": 0.02, "life": 240, "color": (120, 60, 220)})

        elif self.boss_name == "Storm Titan" and self.phase >= 2:
            # Lightning Chain: 3 fast tight-spread aimed bullets
            if t % 160 == 0:
                for _s in [-5, 0, 5]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_s),
                                          "spd": 8 * dt, "trail_len": 16, "bsize": 4, "color": (50, 200, 255)})
            # Phase 3+: Storm Surge — horizontal bullet wall
            if self.phase >= 3 and t % 300 == 0:
                for i in range(20):
                    _sx = 50 + i * ((WIDTH - 100) / 19)
                    enemy_bullets.append({"pos": pygame.Vector2(_sx, self.pos.y + 30),
                                          "dir": pygame.Vector2(0, 1), "spd": 3 * dt,
                                          "life": 180, "color": (80, 220, 255)})

        elif self.boss_name == "Plague Mother" and self.phase >= 2:
            # Toxic Cloud: slow lingering bullets at player position
            if t % 180 == 0:
                for i in range(6):
                    _a = random.uniform(0, math.pi * 2)
                    _offset = pygame.Vector2(math.cos(_a), math.sin(_a)) * random.uniform(10, 40)
                    enemy_bullets.append({"pos": pygame.Vector2(player_pos) + _offset,
                                          "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                          "spd": 1.5 * dt, "life": 300, "bsize": 5, "color": (120, 200, 50)})
            # Phase 3+: slow-tracking swarm ring
            if self.phase >= 3 and t % 240 == 0:
                for i in range(12):
                    _a = i * (math.pi * 2 / 12)
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                          "spd": 2.5 * dt, "homing": 0.01, "life": 300, "color": (80, 180, 40)})

        elif self.boss_name == "Siege Breaker" and self.phase >= 2:
            # Siege mode (phase 3+): lock position and rapid fire
            if self._siege_timer > 0:
                self._siege_timer -= 1
                if t % 8 == 0:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir,
                                          "spd": 6 * dt, "bsize": 5, "color": (255, 200, 50)})
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(random.uniform(-8, 8)),
                                          "spd": 5.5 * dt, "bsize": 5, "color": (255, 200, 50)})
                if self._siege_timer <= 0:
                    self._siege_timer = 0
            # Artillery Barrage: 3 large spread shots
            if t % 200 == 0 and self._siege_timer <= 0:
                for _s in [-30, 0, 30]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_s),
                                          "spd": 4 * dt, "bsize": 6, "trail_len": 12, "color": (200, 180, 100)})
            # Phase 3+: enter siege mode
            if self.phase >= 3 and t % 400 == 0 and self._siege_timer <= 0:
                self._siege_timer = 120

        elif self.boss_name == "Dark Archon" and self.phase >= 2:
            # Mind Spike: single fast homing bullet
            if t % 150 == 0:
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(base_dir),
                                      "spd": 5 * dt, "homing": 0.04, "life": 180, "trail_len": 14,
                                      "bsize": 4, "color": (200, 100, 255)})
            # Phase 3+: Psionic Storm — homing ring
            if self.phase >= 3 and t % 240 == 0:
                for i in range(8):
                    _a = i * (math.pi * 2 / 8)
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                          "spd": 3 * dt, "homing": 0.015, "life": 240, "color": (150, 80, 220)})

        elif self.boss_name == "Crimson Warden" and self.phase >= 2:
            # Blood Lance: tight fast burst
            if t % 180 == 0:
                for _s in [-4, -2, 0, 2, 4]:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_s),
                                          "spd": 7 * dt, "trail_len": 10, "color": (255, 60, 60)})
            # Phase 3+: Vampiric Drain — heal + rapid fire
            if self.phase >= 3:
                if t % 120 == 0 and self.health < self.max_health:
                    self.health = min(self.max_health, self.health + self.max_health * 0.005)
                if t % 90 == 0:
                    for _s in [-6, 0, 6]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_s),
                                              "spd": 6 * dt, "color": (200, 30, 30)})

        elif self.boss_name == "Null Wyrm" and self.phase >= 2:
            # Void Coils: weaving bullet pattern
            if t % 140 == 0:
                _weave = math.sin(t * 0.1) * 20
                for _g in range(2):
                    _base_rot = _weave if _g == 0 else -_weave
                    for _s in [-8, 0, 8]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_base_rot + _s),
                                              "spd": 4 * dt, "trail_len": 8, "color": (40, 40, 80)})
            # Phase 3+: Gravity Pull — dense bullet field for 60 frames
            if self.phase >= 3:
                if t % 300 == 0 and self._gravity_timer <= 0:
                    self._gravity_timer = 60
                if self._gravity_timer > 0:
                    self._gravity_timer -= 1
                    for _ in range(4):
                        _a = random.uniform(0, math.pi * 2)
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                              "spd": 1.5 * dt, "life": 60, "bsize": 2, "color": (60, 60, 120)})
                    if self._gravity_timer <= 0:
                        self._gravity_timer = 0

        elif self.boss_name == "Omega Construct" and self.phase >= 2:
            # Turret Deploy: stationary hazard bullets around boss
            if t % 200 == 0:
                for _ox, _oy in [(-100, -60), (100, -60), (-100, 60), (100, 60)]:
                    _tp = pygame.Vector2(max(30, min(WIDTH - 30, self.pos.x + _ox)),
                                         max(30, min(HEIGHT - 30, self.pos.y + _oy)))
                    enemy_bullets.append({"pos": _tp, "dir": pygame.Vector2(0, 0),
                                          "spd": 0, "life": 300, "bsize": 4, "color": (255, 200, 255)})
            # Phase 3+: fire seeking missile
            if self.phase >= 3 and t % 120 == 0:
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(base_dir),
                                      "spd": 4 * dt, "homing": 0.06, "life": 180,
                                      "_missile": True, "color": (255, 80, 40)})

        elif self.boss_name == "Entropy Lord" and self.phase >= 2:
            # Chaos Volley: randomized bullets
            if t % 120 == 0:
                _chaos_colors = [(150, 255, 200), (255, 150, 200), (200, 255, 150)]
                for _ in range(5):
                    _rd = base_dir.rotate(random.uniform(-40, 40))
                    _rs = random.uniform(3, 7)
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _rd,
                                          "spd": _rs * dt, "color": random.choice(_chaos_colors)})
            # Phase 3+: Entropy Ring — alternating speed ring
            if self.phase >= 3 and t % 240 == 0:
                for i in range(16):
                    _a = i * (math.pi * 2 / 16)
                    _spd = 3 if i % 2 == 0 else 5
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                          "spd": _spd * dt, "life": 200, "color": (100, 255, 180)})

        elif self.boss_name == "Primordial" and self.phase >= 2:
            # Primordial Echo: cycles through simplified original boss attacks
            if t % 180 == 0:
                _echo_idx = getattr(self, '_echo_index', 0)
                if _echo_idx % 5 == 0:
                    # Sentinel ring (8 bullets)
                    for i in range(8):
                        _a = i * (math.pi * 2 / 8)
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a), math.sin(_a)),
                                              "spd": 3.5 * dt, "color": (100, 200, 255)})
                elif _echo_idx % 5 == 1:
                    # Ironclad trail (3 stationary bullets)
                    for i in range(3):
                        _offset = pygame.Vector2(random.uniform(-30, 30), random.uniform(-30, 30))
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos) + _offset, "dir": pygame.Vector2(0, 0),
                                              "spd": 0, "life": 90, "color": (255, 150, 50)})
                elif _echo_idx % 5 == 2:
                    # Wraith teleport + burst
                    _pad = 150
                    self.pos = pygame.Vector2(random.randint(_pad, WIDTH - _pad), random.randint(80, 250))
                    self.move_target = pygame.Vector2(self.pos)
                    for _s in [-15, 0, 15]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_s),
                                              "spd": 7 * dt, "color": (160, 120, 255)})
                elif _echo_idx % 5 == 3:
                    # Hive Mind regen + burst
                    self.health = min(self.max_health, self.health + self.max_health * 0.005)
                    for i in range(5):
                        _dd = base_dir.rotate(random.uniform(-5, 5))
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _dd,
                                              "spd": (6 + i * 0.5) * dt, "color": (100, 255, 100)})
                elif _echo_idx % 5 == 4:
                    # Overlord armor swap + typed triple
                    _armors = ["SHIELDED", "ARMORED", "UNARMORED"]
                    self.armor = random.choice(_armors)
                    _tc = {"SHIELDED": (100, 200, 255), "ARMORED": (255, 150, 50), "UNARMORED": (200, 200, 200)}
                    _bc = _tc.get(self.armor, (200, 200, 200))
                    for _s in [-10, 0, 10]:
                        b = {"pos": pygame.Vector2(self.pos), "dir": base_dir.rotate(_s), "spd": 6 * dt, "color": _bc}
                        enemy_bullets.append(b)
                self._echo_index = _echo_idx + 1
            # Phase 3+: Genesis Spiral — dual counter-rotating spirals
            if self.phase >= 3 and t % 200 == 0:
                _base_angle = (t * 0.05) % (math.pi * 2)
                for i in range(10):
                    _a1 = _base_angle + i * (math.pi * 2 / 10)
                    _a2 = _base_angle + i * (math.pi * 2 / 10) + math.pi / 10
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a1), math.sin(_a1)),
                                          "spd": 4 * dt, "color": (255, 255, 200)})
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(_a2), math.sin(_a2)),
                                          "spd": 3.5 * dt, "color": (200, 200, 150)})

    def draw(self, screen, sx=0, sy=0):
        if sx or sy:
            self.pos.x += sx; self.pos.y += sy
        _bx = int(self.pos.x); _by = int(self.pos.y)
        _ticks = pygame.time.get_ticks()

        # ── Sprite rendering ──
        sprite = get_sprite("boss", self.boss_name)
        if sprite:
            if self._scaled_boss_sprite is None:
                _bsw, _bsh = sprite.get_width(), sprite.get_height()
                self._scaled_boss_sprite = pygame.transform.smoothscale(sprite, (int(_bsw * 1.33), int(_bsh * 1.33)))
            sprite = self._scaled_boss_sprite
            _sx = _bx - sprite.get_width() // 2
            _sy = _by - sprite.get_height() // 2
            if self.hit_timer > 0:
                screen.blit(sprite, (_sx, _sy))
                _ws = sprite.copy()
                _ws.fill((200, 200, 200), special_flags=pygame.BLEND_RGB_ADD)
                screen.blit(_ws, (_sx, _sy), special_flags=pygame.BLEND_RGB_ADD)
            else:
                screen.blit(sprite, (_sx, _sy))
            _core_col = (255, 50, 50) if self.phase >= 3 else ((255, 255, 50) if self.phase == 2 else None)
            if _core_col:
                pygame.draw.circle(screen, _core_col, (_bx, _by), 8)
                pygame.draw.circle(screen, (255, 255, 255), (_bx, _by), 4, 1)
        else:
            _col = (255, 255, 255) if self.hit_timer > 0 else self.color
            _pts = [(_bx - 30, _by - 60), (_bx + 30, _by - 60), (_bx + 60, _by),
                    (_bx + 30, _by + 60), (_bx - 30, _by + 60), (_bx - 60, _by)]
            pygame.draw.polygon(screen, _col, _pts)
            _core_col = (255, 50, 50) if self.phase >= 3 else ((255, 255, 50) if self.phase == 2 else self.color)
            pygame.draw.circle(screen, _core_col, (_bx, _by), 15)

        # ── Per-boss animated visual effects ──
        _r = self.radius
        _name = self.boss_name

        # Rotating elements unique to each boss
        if _name == "Sentinel":
            # 6 shield nodes orbiting slowly
            _rot = _ticks * BOSS_ROT_SLOW
            for _i in range(6):
                _a = _rot + math.radians(60 * _i)
                _nx = _bx + int(math.cos(_a) * (_r + BOSS_AURA_BASE_R + 8))
                _ny = _by + int(math.sin(_a) * (_r + BOSS_AURA_BASE_R + 8))
                pygame.draw.circle(screen, SHIELD_COLOR, (_nx, _ny), BOSS_ARMOR_NODE_R + 1)
                pygame.draw.circle(screen, (220, 240, 255), (_nx, _ny), 2)
        elif _name == "Overlord":
            # Triple counter-rotating power rings
            for _ri, _spd, _rad in [(0, BOSS_ROT_MED, _r + 8), (1, -BOSS_ROT_MED * 0.7, _r + 14), (2, BOSS_ROT_FAST, _r + 20)]:
                _rot = _ticks * _spd
                for _i in range(4):
                    _a = _rot + math.radians(90 * _i)
                    _px = _bx + int(math.cos(_a) * _rad)
                    _py = _by + int(math.sin(_a) * _rad)
                    pygame.draw.circle(screen, (255, 200, 80), (_px, _py), 2)
        elif _name == "Wraith Queen":
            # Ghostly wisps orbiting (4 orbs, varying radius)
            _rot = _ticks * BOSS_ROT_SLOW * 1.5
            for _i in range(4):
                _a = _rot + math.radians(90 * _i)
                _wr = _r + 10 + int(math.sin(_ticks * 0.003 + _i) * 6)
                _wx = _bx + int(math.cos(_a) * _wr)
                _wy = _by + int(math.sin(_a) * _wr)
                _wa = max(40, int(150 * abs(math.sin(_ticks * 0.004 + _i * 0.5))))
                pygame.draw.circle(screen, (200, 150, 255), (_wx, _wy), 3)
        elif _name == "Hive Mind":
            # Orbiting spore cells (organic dots)
            _rot = _ticks * BOSS_ROT_SLOW * 0.8
            for _i in range(5):
                _a = _rot + math.radians(72 * _i)
                _hr = _r + 6 + int(math.sin(_ticks * 0.002 + _i * 1.2) * 4)
                _hx = _bx + int(math.cos(_a) * _hr)
                _hy = _by + int(math.sin(_a) * _hr)
                pygame.draw.circle(screen, ELEMENTAL_COLOR, (_hx, _hy), 3)
                pygame.draw.circle(screen, (80, 180, 60), (_hx, _hy), 3, 1)
        elif _name == "Dark Archon":
            # Rune circle rotating around boss
            _rot = _ticks * BOSS_ROT_FAST
            _rr = _r + 12
            for _i in range(12):
                _a = _rot + math.radians(30 * _i)
                _dx = _bx + int(math.cos(_a) * _rr)
                _dy = _by + int(math.sin(_a) * _rr)
                pygame.draw.circle(screen, (230, 170, 255), (_dx, _dy), 1)
            # 4 rune nodes
            for _i in range(4):
                _a = _rot * 0.5 + math.radians(90 * _i)
                _nx = _bx + int(math.cos(_a) * _rr)
                _ny = _by + int(math.sin(_a) * _rr)
                pygame.draw.circle(screen, (255, 200, 255), (_nx, _ny), 3)
        elif _name == "Omega Construct":
            # Precise star pattern rotating
            _rot = _ticks * BOSS_ROT_MED * 0.5
            for _i in range(6):
                _a1 = _rot + math.radians(60 * _i)
                _a2 = _rot + math.radians(60 * (_i + 2))
                _x1 = _bx + int(math.cos(_a1) * (_r + 10))
                _y1 = _by + int(math.sin(_a1) * (_r + 10))
                _x2 = _bx + int(math.cos(_a2) * (_r + 10))
                _y2 = _by + int(math.sin(_a2) * (_r + 10))
                pygame.draw.line(screen, (255, 200, 255), (_x1, _y1), (_x2, _y2), 1)
        elif _name == "Primordial":
            # 4 elemental nodes orbiting slowly (each different color)
            _rot = _ticks * BOSS_ROT_SLOW * 0.6
            _elem_c = [(100, 200, 255), (255, 100, 0), (50, 255, 100), (255, 255, 100)]
            for _i in range(4):
                _a = _rot + math.radians(90 * _i)
                _er = _r + 16
                _ex = _bx + int(math.cos(_a) * _er)
                _ey = _by + int(math.sin(_a) * _er)
                pygame.draw.circle(screen, _elem_c[_i], (_ex, _ey), 5)
                pygame.draw.circle(screen, (255, 255, 255), (_ex, _ey), 2)
        elif _name == "Storm Titan":
            # Lightning arcs flickering between random points
            if _ticks % 6 < 3:  # flicker on/off
                for _i in range(3):
                    _a1 = math.radians(120 * _i + (_ticks * 0.1) % 360)
                    _a2 = _a1 + math.radians(60)
                    _x1 = _bx + int(math.cos(_a1) * (_r + 4))
                    _y1 = _by + int(math.sin(_a1) * (_r + 4))
                    _x2 = _bx + int(math.cos(_a2) * (_r + 4))
                    _y2 = _by + int(math.sin(_a2) * (_r + 4))
                    pygame.draw.line(screen, (200, 240, 255), (_x1, _y1), (_x2, _y2), 1)
        elif _name == "Void Reaver":
            # Distortion waves rippling outward
            _rip = (_ticks % 600) / 600.0
            _rip_r = int(_r * 0.5 + _rip * _r * 0.8)
            _rip_a = max(20, int(200 * (1.0 - _rip)))
            pygame.draw.circle(screen, (100, 50, 200), (_bx, _by), _rip_r, 1)
        elif _name == "Entropy Lord":
            # Chaotic orbiting fragments (3 unstable cores)
            _rot = _ticks * BOSS_ROT_FAST * 1.2
            for _i in range(3):
                _a = _rot + math.radians(120 * _i) + math.sin(_ticks * 0.005 + _i) * 0.5
                _er = _r + 6 + int(math.sin(_ticks * 0.007 + _i * 2) * 8)
                _ex = _bx + int(math.cos(_a) * _er)
                _ey = _by + int(math.sin(_a) * _er)
                pygame.draw.circle(screen, (200, 255, 230), (_ex, _ey), 4)
                pygame.draw.circle(screen, (255, 255, 255), (_ex, _ey), 2)
        elif _name == "Null Wyrm":
            # Dim spine glow trailing behind
            for _i in range(4):
                _trail_a = max(30, 120 - _i * 30)
                _ty = _by + 8 + _i * 12
                pygame.draw.circle(screen, (80, 80, 160), (_bx, _ty), 2)
        elif _name == "Crimson Warden":
            # Shield sparks at cardinal points
            _rot = _ticks * BOSS_ROT_SLOW * 2
            for _i in range(4):
                _a = _rot + math.radians(90 * _i)
                _sx2 = _bx + int(math.cos(_a) * (_r + 6))
                _sy2 = _by + int(math.sin(_a) * (_r + 6))
                pygame.draw.rect(screen, (255, 140, 100), (_sx2 - 3, _sy2 - 3, 6, 6))
        elif _name == "Plague Mother":
            # Toxic drip particles below
            for _i in range(3):
                _dx = _bx - 12 + _i * 12
                _dy = _by + _r + 4 + (_ticks // 4 + _i * 10) % 16
                pygame.draw.circle(screen, (180, 255, 80), (_dx, _dy), 2)
        elif _name == "Siege Breaker":
            # Smoke puffs rising
            for _i in range(2):
                _smx = _bx - 16 + _i * 32
                _smy = _by - _r - 4 - (_ticks // 6 + _i * 8) % 20
                _sma = max(30, 160 - ((_ticks // 6 + _i * 8) % 20) * 8)
                pygame.draw.circle(screen, (140, 130, 100), (_smx, _smy), 3)

        # ── Phase-specific aura effects ──
        if self.phase >= 2:
            _p2_pulse = 0.5 + 0.5 * math.sin(_ticks * 0.004)
            _p2_r = _r + BOSS_AURA_BASE_R
            _p2_c = tuple(max(0, min(255, int(c * _p2_pulse * 0.6))) for c in self.color)
            pygame.draw.circle(screen, _p2_c, (_bx, _by), _p2_r, 1)
        if self.phase >= 3:
            # Red warning shimmer
            _p3_pulse = abs(math.sin(_ticks * 0.008))
            _p3_r = _r + BOSS_AURA_BASE_R + 6
            pygame.draw.circle(screen, (int(200 * _p3_pulse), int(30 * _p3_pulse), int(30 * _p3_pulse)),
                (_bx, _by), _p3_r, 2)
        if self.phase >= 4:
            # Intense multi-layer crackling
            _p4a = abs(math.sin(_ticks * BOSS_PHASE4_PULSE))
            _p4b = abs(math.sin(_ticks * BOSS_PHASE4_PULSE * 1.7 + 1.0))
            pygame.draw.circle(screen, (int(255 * _p4a), 0, int(100 * _p4a)),
                (_bx, _by), _r + 18, 2)
            pygame.draw.circle(screen, (int(200 * _p4b), int(200 * _p4b), int(200 * _p4b)),
                (_bx, _by), _r + 24, 1)

        # ── Slow visual (Zara temporal effect) ──
        if self.slow_timer > 0:
            _sl_p = abs(math.sin(_ticks * 0.008)) * 0.6 + 0.4
            _sl_c = (int(120 * _sl_p), int(80 * _sl_p), int(200 * _sl_p))
            pygame.draw.circle(screen, _sl_c, (_bx, _by), _r + 16, 2)

        # ── Phase pause recovery flash ──
        if self._phase_pause > 0:
            _pp = abs(math.sin(_ticks * 0.02))
            _ppc = int(255 * _pp)
            pygame.draw.circle(screen, (_ppc, _ppc, _ppc), (_bx, _by), _r + 10, 3)

        # ── Enrage — multi-ring flicker with gradient ──
        if self.enraged:
            _ep1 = abs(math.sin(_ticks * BOSS_ENRAGE_FLICKER))
            _ep2 = abs(math.sin(_ticks * BOSS_ENRAGE_FLICKER * 1.4 + 0.5))
            _ep3 = abs(math.sin(_ticks * BOSS_ENRAGE_FLICKER * 0.7 + 1.0))
            # Inner red
            pygame.draw.circle(screen, (int(255 * _ep1), int(30 * _ep1), 0), (_bx, _by), _r + 10, 2)
            # Middle orange
            pygame.draw.circle(screen, (int(255 * _ep2), int(120 * _ep2), 0), (_bx, _by), _r + 16, 2)
            # Outer yellow
            pygame.draw.circle(screen, (int(255 * _ep3), int(200 * _ep3), int(30 * _ep3)), (_bx, _by), _r + 22, 1)
            # Flame wisps (4 rotating lines)
            _f_rot = _ticks * BOSS_ENRAGE_FLICKER * 0.3
            for _fi in range(4):
                _fa = _f_rot + math.radians(90 * _fi)
                _fx1 = _bx + int(math.cos(_fa) * (_r + 10))
                _fy1 = _by + int(math.sin(_fa) * (_r + 10))
                _fx2 = _bx + int(math.cos(_fa) * (_r + 18))
                _fy2 = _by + int(math.sin(_fa) * (_r + 18))
                pygame.draw.line(screen, (255, int(180 * _ep1), 0), (_fx1, _fy1), (_fx2, _fy2), 2)

        # ── Armor-typed ring (distinct per type) ──
        _armor_colors = {"SHIELDED": SHIELD_COLOR, "ARMORED": EXPLOSIVE_COLOR, "SWARM": ELEMENTAL_COLOR, "UNARMORED": (80, 80, 80)}
        _ring_col = _armor_colors.get(self.armor, (80, 80, 80))
        _ar = _r + 5

        if self.armor == "SHIELDED":
            # Hexagonal shield segments with nodes at vertices
            for _i in range(6):
                _a1 = math.radians(60 * _i - 90)
                _a2 = math.radians(60 * (_i + 1) - 90)
                _x1 = _bx + int(math.cos(_a1) * _ar)
                _y1 = _by + int(math.sin(_a1) * _ar)
                _x2 = _bx + int(math.cos(_a2) * _ar)
                _y2 = _by + int(math.sin(_a2) * _ar)
                # Gap between segments
                _mx1 = int(_x1 * 0.95 + _x2 * 0.05)
                _my1 = int(_y1 * 0.95 + _y2 * 0.05)
                _mx2 = int(_x1 * 0.05 + _x2 * 0.95)
                _my2 = int(_y1 * 0.05 + _y2 * 0.95)
                pygame.draw.line(screen, _ring_col, (_mx1, _my1), (_mx2, _my2), 2)
                # Bright node at vertex
                pygame.draw.circle(screen, (200, 240, 255), (_x1, _y1), BOSS_ARMOR_NODE_R)
        elif self.armor == "ARMORED":
            # Thick angular brackets at cardinal points
            for _a_deg in [0, 90, 180, 270]:
                _a = math.radians(_a_deg)
                _cx = _bx + int(math.cos(_a) * _ar)
                _cy = _by + int(math.sin(_a) * _ar)
                _perp = math.radians(_a_deg + 90)
                _p1 = (_cx + int(math.cos(_perp) * 8), _cy + int(math.sin(_perp) * 8))
                _p2 = (_cx - int(math.cos(_perp) * 8), _cy - int(math.sin(_perp) * 8))
                pygame.draw.line(screen, _ring_col, _p1, (_cx, _cy), 3)
                pygame.draw.line(screen, _ring_col, _p2, (_cx, _cy), 3)
        elif self.armor == "SWARM":
            # Organic dotted ring with small orbiting cells
            for _i in range(16):
                _a = math.radians(22.5 * _i + _ticks * 0.02)
                _dx = _bx + int(math.cos(_a) * _ar)
                _dy = _by + int(math.sin(_a) * _ar)
                pygame.draw.circle(screen, _ring_col, (_dx, _dy), 2)
        else:
            # UNARMORED: dim broken dashed ring
            for _i in range(12):
                if _i % 3 == 0:
                    continue  # gaps
                _a1 = math.radians(30 * _i)
                _a2 = math.radians(30 * (_i + 1))
                _x1 = _bx + int(math.cos(_a1) * _ar)
                _y1 = _by + int(math.sin(_a1) * _ar)
                _x2 = _bx + int(math.cos(_a2) * _ar)
                _y2 = _by + int(math.sin(_a2) * _ar)
                pygame.draw.line(screen, _ring_col, (_x1, _y1), (_x2, _y2), 1)

        # ── Boss HP bar at top ──
        _bar_w = 500
        pygame.draw.rect(screen, (50, 0, 0), (WIDTH // 2 - _bar_w // 2, 35, _bar_w, 18))
        _hp_pct = self.health / self.max_health
        _bar_col = (255, 50, 50) if _hp_pct < 0.2 else self.color
        pygame.draw.rect(screen, _bar_col, (WIDTH // 2 - _bar_w // 2, 35, int(_bar_w * _hp_pct), 18))
        pygame.draw.rect(screen, (200, 200, 200), (WIDTH // 2 - _bar_w // 2, 35, _bar_w, 18), 1)
        for _phase_pct in [0.6, 0.3, 0.15]:
            _mx = WIDTH // 2 - _bar_w // 2 + int(_bar_w * _phase_pct)
            pygame.draw.line(screen, (255, 255, 255), (_mx, 35), (_mx, 53), 1)

        _font = Boss._boss_font
        _max_tw = _bar_w - 20
        _ptxt = f"PHASE {self.phase}" + (" - ENRAGED!" if self.enraged else "")
        _full = f"{self.boss_name} - {self.boss_type['desc']} [{_ptxt}]"
        _ns = _font.render(_full, True, (255, 255, 255))
        if _ns.get_width() > _max_tw:
            _full = f"{self.boss_name} [{_ptxt}]"
            _ns = _font.render(_full, True, (255, 255, 255))
        screen.blit(_ns, (WIDTH // 2 - _ns.get_width() // 2, 20))
        _armor_res = ENEMY_RESISTANCES.get(self.armor, {})
        _wt = max(_armor_res, key=_armor_res.get) if _armor_res else None
        _wcolors = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}
        _wk_txt = f"  Weak to: {_wt}" if _wt and _armor_res.get(_wt, 1.0) > 1.0 else ""
        _hp_txt = f"[{self.armor}]  HP: {int(self.health)}/{self.max_health}{_wk_txt}"
        _at = _font.render(_hp_txt, True, _ring_col)
        if _at.get_width() > _max_tw:
            _hp_txt = f"[{self.armor}] {int(self.health)}/{self.max_health}"
            _at = _font.render(_hp_txt, True, _ring_col)
        screen.blit(_at, (WIDTH // 2 - _at.get_width() // 2, 56))
        if _wt and _armor_res.get(_wt, 1.0) > 1.0:
            _wc = _wcolors.get(_wt, (255, 255, 255))
            _wks = _font.render(f"Weak to: {_wt} ({_armor_res[_wt]:.0f}x)", True, _wc)
            if _wks.get_width() <= _max_tw:
                screen.blit(_wks, (WIDTH // 2 - _wks.get_width() // 2, 70))

        if sx or sy:
            self.pos.x -= sx; self.pos.y -= sy


class CelestialDrop:
    def __init__(self, pos, material_name=None):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(random.uniform(-0.4, 0.4), random.uniform(-0.2, 0.5))
        if material_name is None:
            names = list(CELESTIAL_MATERIALS.keys())
            weights = [CELESTIAL_MATERIALS[n]["rarity"] for n in names]
            material_name = random.choices(names, weights=weights)[0]
        self.material = material_name
        self.color = CELESTIAL_MATERIALS[material_name]["color"]
        self.radius = 10
        self.life = 600
        self.bob_timer = random.uniform(0, 6.28)

    def update(self):
        self.life -= 1
        self.bob_timer += 0.06
        self.pos += self.vel
        self.vel *= 0.995

    def is_expired(self):
        return self.life <= 0 or self.pos.x < -50 or self.pos.x > WIDTH+50 or self.pos.y > HEIGHT+50

    def draw(self, screen, sx=0, sy=0):
        bob = math.sin(self.bob_timer) * 3
        x, y = int(self.pos.x + sx), int(self.pos.y + bob + sy)
        pulse = abs(math.sin(self.bob_timer * 1.5)) * 0.5 + 0.5
        glow_r = int(14 * pulse)
        glow_col = tuple(max(0, min(255, int(c * 0.4 * pulse))) for c in self.color)
        pygame.draw.circle(screen, glow_col, (x, y), glow_r)
        sprite = get_sprite("celestial", self.material)
        if sprite:
            rect = sprite.get_rect(center=(x, y))
            screen.blit(sprite, rect)
        else:
            pts = [(x, y - 8), (x + 5, y), (x, y + 8), (x - 5, y)]
            pygame.draw.polygon(screen, self.color, pts)
            pygame.draw.polygon(screen, (255, 255, 255), pts, 1)
            pygame.draw.circle(screen, (255, 255, 255), (x, y - 2), 2)


class LostElement:
    """Rare collectible found in space. Needed for high-tier chassis upgrades."""
    def __init__(self, pos):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(-0.15, 0.4))
        self.radius = 14
        self.life = 900  # 15 seconds at 60 FPS
        self.bob_timer = random.uniform(0, 6.28)
        self.color = (255, 230, 150)

    def update(self):
        self.life -= 1
        self.bob_timer += 0.05
        self.pos += self.vel
        self.vel *= 0.996

    def is_expired(self):
        return self.life <= 0 or self.pos.x < -50 or self.pos.x > WIDTH+50 or self.pos.y > HEIGHT+50

    def draw(self, screen, sx=0, sy=0):
        bob = math.sin(self.bob_timer) * 4
        x, y = int(self.pos.x + sx), int(self.pos.y + bob + sy)
        pulse = abs(math.sin(self.bob_timer * 1.2)) * 0.5 + 0.5
        # Outer glow
        glow_r = int(20 * pulse)
        glow_col = (int(100 * pulse), int(90 * pulse), int(50 * pulse))
        pygame.draw.circle(screen, glow_col, (x, y), glow_r)
        # Hexagonal shape
        pts = []
        for i in range(6):
            a = math.radians(60 * i - 30 + self.bob_timer * 20)
            r = 9 + 2 * pulse
            pts.append((x + int(math.cos(a) * r), y + int(math.sin(a) * r)))
        pygame.draw.polygon(screen, self.color, pts)
        pygame.draw.polygon(screen, (255, 255, 220), pts, 1)
        # Inner bright core
        pygame.draw.circle(screen, (255, 255, 240), (x, y), 4)
        pygame.draw.circle(screen, (255, 255, 255), (x, y), 2)
        # Rotating ring
        ring_r = int(14 + 3 * pulse)
        pygame.draw.circle(screen, (255, 220, 120, 80) if len(self.color) == 4 else (255, 220, 120), (x, y), ring_r, 1)


class AllyShip:
    """Friendly ship - patrol follows player and shoots, transport is a defend target."""
    def __init__(self, pos=None, ally_type="patrol"):
        self.ally_type = ally_type
        if pos:
            self.pos = pygame.Vector2(pos)
        else:
            self.pos = pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 60)
        self.vel = pygame.Vector2(0, 0)
        if ally_type == "patrol":
            self.max_health = 15; self.health = 15; self.radius = 18
            self.color = (80, 200, 255); self.max_speed = 2.5
            self.shoot_timer = 0; self.shoot_interval = 30
        else:  # transport
            self.max_health = 40; self.health = 40; self.radius = 32
            self.color = (100, 255, 150); self.max_speed = 0.3
        self.destroyed = False; self.hit_timer = 0; self.angle = 0

    def update(self, player_pos, enemies, ally_bullets):
        if self.destroyed: return
        self.hit_timer = max(0, self.hit_timer - 1)
        if self.ally_type == "patrol":
            # Follow player at offset
            target = player_pos + pygame.Vector2(45, 55)
            diff = target - self.pos
            if diff.length() > 5:
                self.vel += diff.normalize() * 0.15
            self.vel *= 0.92
            if self.vel.length() > self.max_speed:
                self.vel = self.vel.normalize() * self.max_speed
            self.pos += self.vel
            # Shoot at nearest enemy
            self.shoot_timer -= 1
            if self.shoot_timer <= 0 and enemies:
                nearby = [e for e in enemies if e.pos.distance_to(self.pos) < 350]
                if nearby:
                    target_e = min(nearby, key=lambda e: e.pos.distance_to(self.pos))
                    d = (target_e.pos - self.pos)
                    if d.length() > 0:
                        d = d.normalize()
                        ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": d, "spd": 12, "dmg": 1.5, "color": self.color, "life": 60})
                        self.shoot_timer = self.shoot_interval
        else:  # transport - gentle drift toward center
            center = pygame.Vector2(WIDTH // 2, HEIGHT // 2 + 30)
            diff = center - self.pos
            if diff.length() > 20:
                self.vel = diff.normalize() * self.max_speed
            else:
                self.vel *= 0.9
            self.pos += self.vel
        # Facing direction
        if self.vel.length() > 0.1:
            self.angle = math.degrees(math.atan2(-self.vel.x, -self.vel.y))
        if self.health <= 0: self.destroyed = True

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed: return
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        r = self.radius
        col = self.color if self.hit_timer <= 0 else (255, 255, 255)
        if self.ally_type == "transport":
            # Large transport hull
            pts = [(x, y - r), (x + r, y - r // 2), (x + r, y + r // 2),
                   (x, y + r), (x - r, y + r // 2), (x - r, y - r // 2)]
            pygame.draw.polygon(screen, col, pts)
            dark = (col[0] // 2, col[1] // 2, col[2] // 2)
            pygame.draw.polygon(screen, dark, pts, 2)
            # Cargo bay detail
            pygame.draw.rect(screen, (60, 60, 80), (x - 12, y - 8, 24, 16))
            pygame.draw.rect(screen, col, (x - 12, y - 8, 24, 16), 1)
            # Engine glow at bottom
            pygame.draw.circle(screen, (100, 255, 200), (x - 10, y + r - 2), 4)
            pygame.draw.circle(screen, (100, 255, 200), (x + 10, y + r - 2), 4)
        else:
            # Small patrol ship - arrow shape
            a = math.radians(self.angle)
            ca, sa = math.cos(a), math.sin(a)
            def rp(fx, fy): return (x + int(ca * fx - sa * fy), y + int(sa * fx + ca * fy))
            body = [rp(0, -r), rp(-r * 0.6, r * 0.5), rp(0, r * 0.2), rp(r * 0.6, r * 0.5)]
            pygame.draw.polygon(screen, col, body)
            pygame.draw.polygon(screen, (col[0] // 2, col[1] // 2, col[2] // 2), body, 1)
            # Engine glow
            eng = rp(0, r * 0.7)
            pygame.draw.circle(screen, (80, 180, 255), eng, 3)
        # HP bar
        bw = r * 2
        hp_pct = max(0, self.health / self.max_health)
        pygame.draw.rect(screen, (60, 0, 0), (x - r, y - r - 12, bw, 5))
        pygame.draw.rect(screen, (80, 255, 120), (x - r, y - r - 12, int(bw * hp_pct), 5))
        # Label
        f = AllyShip._draw_font
        label = "TRANSPORT" if self.ally_type == "transport" else "ALLY"
        ls = f.render(label, True, self.color)
        screen.blit(ls, (x - ls.get_width() // 2, y - r - 22))


class MercSquadShip:
    """Hired mercenary reinforcement ship — time-limited ally with type-specific AI."""
    _draw_font = None

    def __init__(self, pos, squad_type, index=0):
        from settings import MERC_STATS
        _st = MERC_STATS[squad_type]
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0)
        self.squad_type = squad_type
        self.index = index  # ship index within squad (for formation offsets)
        self.health = _st["hp"]; self.max_health = _st["hp"]
        self.max_speed = _st["speed"]
        self.color = _st["color"]
        self.shoot_timer = 0
        self.shoot_interval = _st["fire_rate"]
        self.dmg = _st["dmg"]
        self.radius = _st["radius"]
        self.destroyed = False; self.hit_timer = 0; self.angle = random.uniform(0, 360)
        self._target = None  # tracked enemy target
        self._trail = []  # exhaust trail positions [(Vector2, alpha)]
        self._phase_timer = 0  # general-purpose phase counter
        # Movement model (matches tier 1 enemy AI): target_dir → angle rotation → thrust along heading
        self.accel = {"strike": 0.38, "heavy": 0.20, "bomber": 0.35, "sniper": 0.30, "swarm": 0.40}[squad_type]
        self.turn_speed = {"strike": 3.0, "heavy": 1.5, "bomber": 2.0, "sniper": 2.5, "swarm": 3.0}[squad_type]
        self.preferred_dist = {"strike": 120, "heavy": 180, "bomber": 250, "sniper": 80, "swarm": 60}[squad_type]
        self._flank_side = random.choice([-1, 1])
        self.flight_dir = random.choice([-1, 1])
        self.attack_phase = "approach"
        # Strike: strafe after shooting
        self._strafe_cd = 0
        # Bomber: timed sortie
        self.timer = _st.get("duration", 900)
        self.max_timer = self.timer
        # Sniper (laser escort): continuous beam state
        self._laser_target = None  # current beam target enemy ref
        self._laser_on = False  # whether beam is actively firing
        # Swarm: burst fire state, scatter state
        self._burst_count = 0
        self._scatter_timer = 0
        self._scatter_dir = pygame.Vector2(0, 0)

    def _pick_target(self, enemies, mode="lowest_hp", max_range=400):
        """Smart target selection. Only re-evaluates every 15 frames."""
        # Keep existing valid target (re-evaluate periodically)
        if self._target and not getattr(self._target, 'destroyed', True):
            if hasattr(self._target, 'health') and self._target.health > 0:
                if self._phase_timer % 15 != 0:
                    return self._target
                if self._target.pos.distance_to(self.pos) < max_range * 1.5:
                    return self._target
        # Build candidate list — single pass
        _in_range = []; _all_alive = []
        _mx2 = max_range * max_range
        for e in enemies:
            if getattr(e, 'destroyed', False) or getattr(e, 'health', 0) <= 0:
                continue
            _all_alive.append(e)
            _dx = e.pos.x - self.pos.x; _dy = e.pos.y - self.pos.y
            if _dx * _dx + _dy * _dy < _mx2:
                _in_range.append(e)
        if not _in_range:
            _in_range = _all_alive
        if not _in_range:
            self._target = None; return None
        if mode == "lowest_hp":
            self._target = min(_in_range, key=lambda e: e.health)
        elif mode == "highest_hp":
            self._target = max(_in_range, key=lambda e: e.health)
        elif mode == "nearest":
            _px, _py = self.pos.x, self.pos.y
            self._target = min(_in_range, key=lambda e: (e.pos.x - _px)**2 + (e.pos.y - _py)**2)
        elif mode == "cluster":
            # Fast cluster: pick enemy with most neighbors (squared distance, no sqrt)
            _best = _in_range[0]; _best_score = 0
            for e in _in_range:
                _sc = 0
                _ex, _ey = e.pos.x, e.pos.y
                for o in _in_range:
                    if o is not e:
                        _ddx = o.pos.x - _ex; _ddy = o.pos.y - _ey
                        if _ddx * _ddx + _ddy * _ddy < 10000:  # 100px squared
                            _sc += 1
                if _sc > _best_score:
                    _best_score = _sc; _best = e
            self._target = _best
        return self._target

    def _update_trail(self):
        """Record exhaust trail position."""
        self._trail.append((pygame.Vector2(self.pos), 180))
        # Decay in-place, remove dead entries
        _i = 0
        while _i < len(self._trail):
            p, a = self._trail[_i]
            a -= 40
            if a <= 0:
                self._trail.pop(_i)
            else:
                self._trail[_i] = (p, a)
                _i += 1
        if len(self._trail) > MERC_TRAIL_LENGTH:
            del self._trail[:len(self._trail) - MERC_TRAIL_LENGTH]

    def update(self, player_pos, enemies, ally_bullets, merc_allies=None):
        if self.destroyed:
            return
        self.hit_timer = max(0, self.hit_timer - 1)
        self._phase_timer += 1
        if self.health <= 0:
            self.destroyed = True; return
        self.shoot_timer -= 1
        self._update_trail()
        _allies = merc_allies or []

        # ── Compute target_dir (same pattern as Enemy.update) ──
        target_dir = pygame.Vector2(0, -1)  # default: drift upward

        if self.squad_type == "strike":
            # Strafe behavior: approach → strafe → retreat (mirrors enemy strafe AI)
            _tgt = self._pick_target(enemies, "lowest_hp", 400)
            if _tgt:
                _dir_to = _tgt.pos - self.pos
                _dist = _dir_to.length()
                if self.attack_phase == "approach":
                    if _dist > self.preferred_dist:
                        _perp = pygame.Vector2(-_dir_to.y, _dir_to.x)
                        if _dist > 0: _perp = _perp.normalize()
                        target_dir = _dir_to.normalize() * 0.7 + _perp * 0.5 * self._flank_side
                    else:
                        self.attack_phase = "strafe"; self._phase_timer = 0
                elif self.attack_phase == "strafe":
                    _perp = pygame.Vector2(-_dir_to.y, _dir_to.x)
                    if _dist > 0: _perp = _perp.normalize()
                    target_dir = _perp * self.flight_dir
                    if _dist < 80 and _dist > 0:
                        target_dir = target_dir + (-_dir_to.normalize() * 0.6)
                    if self._phase_timer > 60:
                        self.attack_phase = "retreat"; self._phase_timer = 0
                elif self.attack_phase == "retreat":
                    if _dist > 0:
                        target_dir = -_dir_to.normalize()
                        _perp = pygame.Vector2(-_dir_to.y, _dir_to.x)
                        if _perp.length() > 0: target_dir = target_dir + _perp.normalize() * 0.3 * self.flight_dir
                    if self._phase_timer > 40 or _dist > self.preferred_dist * 1.5:
                        self.attack_phase = "approach"; self._phase_timer = 0
                        self.flight_dir *= -1
                # Shoot with lead aim during strafe/approach
                if self.shoot_timer <= 0 and _dist < 300:
                    _aim_d = lead_aim(self.pos, _tgt.pos,
                                      getattr(_tgt, 'vel', pygame.Vector2(0, 0)), 14, 0.7)
                    ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _aim_d,
                        "spd": 14, "dmg": self.dmg, "color": self.color, "life": 50, "owner": "strike"})
                    self.shoot_timer = self.shoot_interval
            else:
                # No target: orbit near player
                _diff = player_pos - self.pos + pygame.Vector2(30 * (self.index - 1), 30)
                if _diff.length() > 15: target_dir = _diff.normalize()

        elif self.squad_type == "heavy":
            # Orbit behavior: guard near player, engage clusters (mirrors enemy orbit AI)
            _offsets = [pygame.Vector2(-50, -30), pygame.Vector2(50, -30), pygame.Vector2(0, -50)]
            _offset = _offsets[self.index % len(_offsets)]
            _form_target = player_pos + _offset
            _diff = _form_target - self.pos
            _dist = _diff.length()
            if _dist > self.preferred_dist:
                target_dir = _diff.normalize()
            elif _dist > 20:
                _perp = pygame.Vector2(-_diff.y, _diff.x)
                if _perp.length() > 0: _perp = _perp.normalize()
                target_dir = _perp * self.flight_dir + _diff.normalize() * 0.2
            # Target highest-threat cluster
            _tgt = self._pick_target(enemies, "cluster", 450)
            if self.shoot_timer <= 0 and _tgt:
                _aim_d = lead_aim(self.pos, _tgt.pos,
                                  getattr(_tgt, 'vel', pygame.Vector2(0, 0)), 10, 0.5)
                ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _aim_d,
                    "spd": 10, "dmg": self.dmg, "color": self.color, "life": 70, "owner": "heavy"})
                self.shoot_timer = self.shoot_interval

        elif self.squad_type == "bomber":
            # Timed sortie — bomber expires when timer runs out
            self.timer -= 1
            if self.timer <= 0:
                self.destroyed = True; return
            # Fly toward densest enemy cluster, orbit over them, drop nukes
            _tgt = self._pick_target(enemies, "cluster", 999)
            if _tgt:
                _dir_to = _tgt.pos - self.pos
                _dist = _dir_to.length()
                if _dist > 150:
                    # Approach: fly toward enemy cluster
                    target_dir = _dir_to.normalize()
                elif _dist > 40:
                    # Over cluster: orbit around it
                    _perp = pygame.Vector2(-_dir_to.y, _dir_to.x)
                    if _perp.length() > 0: _perp = _perp.normalize()
                    target_dir = _perp * self.flight_dir + _dir_to.normalize() * 0.15
                else:
                    # Very close: drift through
                    _perp = pygame.Vector2(-_dir_to.y, _dir_to.x)
                    if _perp.length() > 0: target_dir = _perp.normalize() * self.flight_dir
                # Drop heavy nuke bombs when near enemies
                if self.shoot_timer <= 0 and _dist < 200:
                    _bomb_dir = pygame.Vector2(0, 1)  # bombs drop down
                    _to_tgt = _tgt.pos - self.pos
                    if _to_tgt.length() > 0:
                        _bomb_dir = (_bomb_dir * 0.4 + _to_tgt.normalize() * 0.6).normalize()
                    ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _bomb_dir,
                        "spd": 4, "dmg": self.dmg, "color": (255, 80, 40), "life": 60,
                        "aoe": 90, "owner": "bomber"})
                    self.shoot_timer = self.shoot_interval
            else:
                # No enemies: orbit near player
                _diff = player_pos - self.pos
                if _diff.length() > 20: target_dir = _diff.normalize()

        elif self.squad_type == "sniper":
            # Laser escort: stay near player, orbit, fire continuous beam at nearest enemy
            # Movement: orbit near player (like heavy escort but tighter)
            _offsets = [pygame.Vector2(-40, 20), pygame.Vector2(40, 20)]
            _offset = _offsets[self.index % len(_offsets)]
            _form_target = player_pos + _offset
            _diff = _form_target - self.pos
            _dist_to_form = _diff.length()
            if _dist_to_form > 120:
                # Too far from player: rush back
                target_dir = _diff.normalize()
            elif _dist_to_form > 25:
                # Orbit near formation point
                _perp = pygame.Vector2(-_diff.y, _diff.x)
                if _perp.length() > 0: _perp = _perp.normalize()
                target_dir = _perp * self.flight_dir + _diff.normalize() * 0.3
            else:
                # Close enough: slow orbit
                _perp = pygame.Vector2(-_diff.y, _diff.x)
                if _perp.length() > 0: target_dir = _perp.normalize() * self.flight_dir
            # Pick laser target: nearest enemy within range
            _tgt = self._pick_target(enemies, "nearest", 350)
            self._laser_target = _tgt
            self._laser_on = _tgt is not None
            # Fire rapid low-damage laser bolts at target
            if self.shoot_timer <= 0 and _tgt:
                _to_tgt = _tgt.pos - self.pos
                if _to_tgt.length() > 0:
                    ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _to_tgt.normalize(),
                        "spd": 20, "dmg": self.dmg, "color": self.color,
                        "life": 30, "owner": "sniper"})
                    self.shoot_timer = self.shoot_interval

        elif self.squad_type == "swarm":
            # Scatter on hit (overrides steering briefly)
            if self._scatter_timer > 0:
                self._scatter_timer -= 1
                target_dir = self._scatter_dir
            else:
                # Orbit behavior: like enemy orbit, distributed targeting
                _avail = [e for e in enemies if not e.destroyed and e.health > 0] if self._phase_timer % 10 == 0 or not self._target else (
                    [self._target] if self._target and not self._target.destroyed and self._target.health > 0 else
                    [e for e in enemies if not e.destroyed and e.health > 0])
                if _avail:
                    _pick_idx = self.index % len(_avail)
                    _tgt = _avail[_pick_idx]
                    self._target = _tgt
                    _dir_to = _tgt.pos - self.pos
                    _dist = _dir_to.length()
                    if _dist < self.preferred_dist * 0.6 and _dist > 0:
                        target_dir = -_dir_to.normalize()
                    elif _dist < self.preferred_dist * 1.5 and _dist > 0:
                        _perp = pygame.Vector2(-_dir_to.y, _dir_to.x)
                        if _perp.length() > 0: _perp = _perp.normalize()
                        target_dir = _perp * self.flight_dir + _dir_to.normalize() * 0.3
                    elif _dist > 0:
                        _wobble = math.sin(self._phase_timer * 0.08 + self.index) * 20
                        target_dir = _dir_to.normalize().rotate(_wobble)
                else:
                    _diff = player_pos - self.pos
                    if _diff.length() > 10: target_dir = _diff.normalize()
            # Burst fire: 3 rapid shots then pause
            if self.shoot_timer <= 0 and self._target and not getattr(self._target, 'destroyed', False):
                if self._target.pos.distance_to(self.pos) < 180:
                    _d = (self._target.pos - self.pos)
                    if _d.length() > 0:
                        ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": _d.normalize(),
                            "spd": 12, "dmg": self.dmg, "color": self.color, "life": 40, "owner": "swarm"})
                        self._burst_count += 1
                        if self._burst_count >= 3:
                            self.shoot_timer = self.shoot_interval * 3
                            self._burst_count = 0
                        else:
                            self.shoot_timer = 5

        # ── Separation force (every 3 frames, like enemies) ──
        if _allies and self._phase_timer % 3 == 0:
            _sep = pygame.Vector2(0, 0)
            for _a in _allies:
                if _a is self or _a.destroyed: continue
                _dx = self.pos.x - _a.pos.x; _dy = self.pos.y - _a.pos.y
                _dsq = _dx * _dx + _dy * _dy
                _min_sep = (self.radius + _a.radius) * 2.5
                _min_sq = _min_sep * _min_sep
                if 0 < _dsq < _min_sq:
                    _d = math.sqrt(_dsq)
                    _sep.x += (_dx / _d) * ((_min_sep - _d) / _min_sep)
                    _sep.y += (_dy / _d) * ((_min_sep - _d) / _min_sep)
            if _sep.x != 0 or _sep.y != 0:
                if target_dir.length() > 0:
                    target_dir = target_dir.normalize() + _sep * 0.6

        # ── Edge avoidance (two-layer, identical to Enemy.update) ──
        _em = self.radius + ENEMY_EDGE_MARGIN
        _edge_steer = pygame.Vector2(0, 0)
        if self.pos.x < _em:
            _edge_steer.x = (_em - self.pos.x) / max(_em, 1)
        elif self.pos.x > WIDTH - _em:
            _edge_steer.x = -((self.pos.x - (WIDTH - _em)) / max(_em, 1))
        if self.pos.y < _em:
            _edge_steer.y = (_em - self.pos.y) / max(_em, 1)
        elif self.pos.y > HEIGHT - _em:
            _edge_steer.y = -((self.pos.y - (HEIGHT - _em)) / max(_em, 1))
        if _edge_steer.x != 0 or _edge_steer.y != 0:
            target_dir = target_dir + _edge_steer * ENEMY_EDGE_STRENGTH

        # ── Smooth rotation toward target_dir (like enemies) ──
        if target_dir.length() > 0:
            _desired_angle = math.degrees(math.atan2(target_dir.y, target_dir.x))
            _angle_diff = (_desired_angle - self.angle + 180) % 360 - 180
            _turn_amt = min(abs(_angle_diff), self.turn_speed)
            self.angle += _turn_amt if _angle_diff > 0 else -_turn_amt

        # ── Thrust along heading + friction (like enemies) ──
        _thrust = pygame.Vector2(math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle)))
        self.vel += _thrust * self.accel
        self.vel *= 0.95
        if self.vel.length() > self.max_speed:
            self.vel.scale_to_length(self.max_speed)

        # ── Direct velocity push from edges (identical to Enemy.update) ──
        _push_zone = self.radius + 30
        if self.pos.y > 20:
            if self.pos.x < _push_zone:
                self.vel.x += (_push_zone - self.pos.x) * 0.15
            elif self.pos.x > WIDTH - _push_zone:
                self.vel.x -= (self.pos.x - (WIDTH - _push_zone)) * 0.15
            if self.pos.y < _push_zone:
                self.vel.y += (_push_zone - self.pos.y) * 0.15
            elif self.pos.y > HEIGHT - _push_zone:
                self.vel.y -= (self.pos.y - (HEIGHT - _push_zone)) * 0.15

        # ── Apply velocity ──
        self.pos += self.vel

        # ── Hard clamp (identical to Enemy.update) ──
        _clamp_r = self.radius + 5
        if self.pos.y > 20:
            self.pos.x = max(_clamp_r, min(WIDTH - _clamp_r, self.pos.x))
            self.pos.y = max(_clamp_r, min(HEIGHT - _clamp_r, self.pos.y))

    def take_hit(self, dmg_from_pos=None):
        """Called externally when merc takes damage — triggers scatter for swarm."""
        if self.squad_type == "swarm" and dmg_from_pos is not None:
            _away = self.pos - dmg_from_pos
            if _away.length() > 0:
                self._scatter_dir = _away.normalize()
                self._scatter_timer = 15

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed:
            return
        _x, _y = int(self.pos.x + sx), int(self.pos.y + sy)
        _r = self.radius
        _t = pygame.time.get_ticks()
        _col = (255, 255, 255) if self.hit_timer > 0 else self.color
        _dark = (max(0, _col[0] // 3), max(0, _col[1] // 3), max(0, _col[2] // 3))
        _mid = (max(0, _col[0] * 2 // 3), max(0, _col[1] * 2 // 3), max(0, _col[2] * 2 // 3))
        _bright = (min(255, _col[0] + 80), min(255, _col[1] + 80), min(255, _col[2] + 80))
        _a = math.radians(self.angle)
        _ca, _sa = math.cos(_a), math.sin(_a)
        def _rp(fx, fy):
            return (_x + int(_ca * fx - _sa * fy), _y + int(_sa * fx + _ca * fy))

        # --- Exhaust trail ---
        for _tp, _ta in self._trail:
            _tx, _ty = int(_tp.x + sx), int(_tp.y + sy)
            _trail_a = max(0.1, _ta / 255)
            _tc = (int(_col[0] * _trail_a * 0.5), int(_col[1] * _trail_a * 0.5), int(_col[2] * _trail_a * 0.5))
            pygame.draw.circle(screen, _tc, (_tx, _ty), max(1, int(3 * _trail_a)))

        # --- Type-specific ship shape ---
        if self.squad_type == "strike":
            # ── Red swept-wing interceptor ──
            # Main fuselage (tapered body)
            _fuse = [_rp(0, -_r * 1.1), _rp(-_r * 0.25, -_r * 0.3),
                     _rp(-_r * 0.2, _r * 0.5), _rp(0, _r * 0.6),
                     _rp(_r * 0.2, _r * 0.5), _rp(_r * 0.25, -_r * 0.3)]
            pygame.draw.polygon(screen, _mid, _fuse)
            pygame.draw.polygon(screen, _dark, _fuse, 1)
            # Left wing (swept back)
            _lwing = [_rp(-_r * 0.25, -_r * 0.2), _rp(-_r, _r * 0.35),
                      _rp(-_r * 0.8, _r * 0.5), _rp(-_r * 0.2, _r * 0.3)]
            pygame.draw.polygon(screen, _col, _lwing)
            pygame.draw.polygon(screen, _dark, _lwing, 1)
            # Right wing
            _rwing = [_rp(_r * 0.25, -_r * 0.2), _rp(_r, _r * 0.35),
                      _rp(_r * 0.8, _r * 0.5), _rp(_r * 0.2, _r * 0.3)]
            pygame.draw.polygon(screen, _col, _rwing)
            pygame.draw.polygon(screen, _dark, _rwing, 1)
            # Cockpit canopy (brighter teardrop)
            _cpit = [_rp(0, -_r * 0.8), _rp(-_r * 0.12, -_r * 0.2), _rp(_r * 0.12, -_r * 0.2)]
            pygame.draw.polygon(screen, _bright, _cpit)
            # Wing weapon hardpoints
            pygame.draw.circle(screen, _bright, _rp(-_r * 0.65, _r * 0.3), 2)
            pygame.draw.circle(screen, _bright, _rp(_r * 0.65, _r * 0.3), 2)
            # Hull panel lines
            pygame.draw.line(screen, _dark, _rp(0, -_r * 0.3), _rp(0, _r * 0.4), 1)
            pygame.draw.line(screen, _dark, _rp(-_r * 0.5, _r * 0.1), _rp(-_r * 0.2, _r * 0.1), 1)
            pygame.draw.line(screen, _dark, _rp(_r * 0.5, _r * 0.1), _rp(_r * 0.2, _r * 0.1), 1)
            # Wing tip nav lights
            pygame.draw.circle(screen, (255, 60, 60), _rp(-_r * 0.95, _r * 0.38), 1)
            pygame.draw.circle(screen, (60, 255, 60), _rp(_r * 0.95, _r * 0.38), 1)

        elif self.squad_type == "heavy":
            # ── Blue armored gunship ──
            # Main hull (wide, angular)
            _hull = [_rp(-_r * 0.5, -_r * 0.9), _rp(_r * 0.5, -_r * 0.9),
                     _rp(_r * 0.85, -_r * 0.1), _rp(_r * 0.7, _r * 0.6),
                     _rp(_r * 0.3, _r * 0.8), _rp(-_r * 0.3, _r * 0.8),
                     _rp(-_r * 0.7, _r * 0.6), _rp(-_r * 0.85, -_r * 0.1)]
            pygame.draw.polygon(screen, _col, _hull)
            pygame.draw.polygon(screen, _dark, _hull, 1)
            # Armor plating (3 horizontal segments)
            pygame.draw.line(screen, _dark, _rp(-_r * 0.8, -_r * 0.3), _rp(_r * 0.8, -_r * 0.3), 1)
            pygame.draw.line(screen, _dark, _rp(-_r * 0.75, _r * 0.15), _rp(_r * 0.75, _r * 0.15), 1)
            pygame.draw.line(screen, _dark, _rp(-_r * 0.55, _r * 0.5), _rp(_r * 0.55, _r * 0.5), 1)
            # Cockpit (wide, angular)
            _cpit = [_rp(-_r * 0.2, -_r * 0.75), _rp(_r * 0.2, -_r * 0.75),
                     _rp(_r * 0.15, -_r * 0.35), _rp(-_r * 0.15, -_r * 0.35)]
            pygame.draw.polygon(screen, _bright, _cpit)
            pygame.draw.polygon(screen, (200, 230, 255), _cpit, 1)
            # Side weapon pods
            _lpod = [_rp(-_r * 0.95, -_r * 0.15), _rp(-_r * 0.75, -_r * 0.15),
                     _rp(-_r * 0.75, _r * 0.25), _rp(-_r * 0.95, _r * 0.25)]
            _rpod = [_rp(_r * 0.95, -_r * 0.15), _rp(_r * 0.75, -_r * 0.15),
                     _rp(_r * 0.75, _r * 0.25), _rp(_r * 0.95, _r * 0.25)]
            pygame.draw.polygon(screen, _mid, _lpod)
            pygame.draw.polygon(screen, _dark, _lpod, 1)
            pygame.draw.polygon(screen, _mid, _rpod)
            pygame.draw.polygon(screen, _dark, _rpod, 1)
            # Gun barrels on pods
            pygame.draw.line(screen, _bright, _rp(-_r * 0.85, -_r * 0.15), _rp(-_r * 0.85, -_r * 0.4), 2)
            pygame.draw.line(screen, _bright, _rp(_r * 0.85, -_r * 0.15), _rp(_r * 0.85, -_r * 0.4), 2)
            # Shield shimmer when HP > 75%
            if self.health > self.max_health * 0.75:
                _sh_a = abs(math.sin(_t * 0.004)) * 0.3 + 0.1
                _sh_col = (int(60 * _sh_a), int(140 * _sh_a), int(255 * _sh_a))
                pygame.draw.circle(screen, _sh_col, (_x, _y), _r + 5, 2)

        elif self.squad_type == "bomber":
            # ── Red-orange heavy bomber ──
            # Wide body hull
            _hull = [_rp(0, -_r * 0.7), _rp(_r * 0.4, -_r * 0.5),
                     _rp(_r * 0.9, -_r * 0.1), _rp(_r, _r * 0.15),
                     _rp(_r * 0.6, _r * 0.6), _rp(_r * 0.25, _r * 0.7),
                     _rp(-_r * 0.25, _r * 0.7), _rp(-_r * 0.6, _r * 0.6),
                     _rp(-_r, _r * 0.15), _rp(-_r * 0.9, -_r * 0.1),
                     _rp(-_r * 0.4, -_r * 0.5)]
            pygame.draw.polygon(screen, _col, _hull)
            pygame.draw.polygon(screen, _dark, _hull, 1)
            # Cockpit
            _cpit = [_rp(-_r * 0.15, -_r * 0.6), _rp(_r * 0.15, -_r * 0.6),
                     _rp(_r * 0.1, -_r * 0.25), _rp(-_r * 0.1, -_r * 0.25)]
            pygame.draw.polygon(screen, _bright, _cpit)
            # Bomb bay doors (center underside)
            _bay = [_rp(-_r * 0.3, _r * 0.1), _rp(_r * 0.3, _r * 0.1),
                    _rp(_r * 0.25, _r * 0.45), _rp(-_r * 0.25, _r * 0.45)]
            _bomb_ready = self.shoot_timer <= self.shoot_interval * 0.3
            _bay_col = _dark
            if _bomb_ready:
                _bp = abs(math.sin(_t * 0.012)) * 0.6 + 0.4
                _bay_col = (int(255 * _bp), int(80 * _bp), int(30 * _bp))
            pygame.draw.polygon(screen, _bay_col, _bay)
            pygame.draw.polygon(screen, _mid, _bay, 1)
            # Panel lines
            pygame.draw.line(screen, _dark, _rp(-_r * 0.8, _r * 0.05), _rp(-_r * 0.3, _r * 0.05), 1)
            pygame.draw.line(screen, _dark, _rp(_r * 0.8, _r * 0.05), _rp(_r * 0.3, _r * 0.05), 1)
            pygame.draw.line(screen, _dark, _rp(0, -_r * 0.25), _rp(0, _r * 0.6), 1)
            # Wing hardpoints
            pygame.draw.circle(screen, _bright, _rp(-_r * 0.75, _r * 0.1), 2)
            pygame.draw.circle(screen, _bright, _rp(_r * 0.75, _r * 0.1), 2)
            # Timer ring (bomber is time-based)
            _t_pct = max(0, self.timer / max(1, self.max_timer))
            _t_ring_r = int(_r + 5 + _t_pct * 3)
            _t_w = 2 if _t_pct < 0.25 else 1
            if _t_pct < 0.25:
                _pulse = abs(math.sin(_t * 0.01)) * 0.5 + 0.5
            else:
                _pulse = _t_pct
            _ring_col = (int(min(255, _col[0] * _pulse * 0.6)),
                         int(min(255, _col[1] * _pulse * 0.6)),
                         int(min(255, _col[2] * _pulse * 0.6)))
            pygame.draw.circle(screen, _ring_col, (_x, _y), _t_ring_r, _t_w)

        elif self.squad_type == "sniper":
            # ── Green laser escort ──
            # Compact hull with dual emitter pods
            _hull = [_rp(0, -_r * 0.9), _rp(-_r * 0.35, -_r * 0.3),
                     _rp(-_r * 0.4, _r * 0.3), _rp(-_r * 0.2, _r * 0.6),
                     _rp(_r * 0.2, _r * 0.6), _rp(_r * 0.4, _r * 0.3),
                     _rp(_r * 0.35, -_r * 0.3)]
            pygame.draw.polygon(screen, _col, _hull)
            pygame.draw.polygon(screen, _dark, _hull, 1)
            # Laser emitter pods on each side
            _lpod = [_rp(-_r * 0.55, -_r * 0.4), _rp(-_r * 0.35, -_r * 0.4),
                     _rp(-_r * 0.35, _r * 0.1), _rp(-_r * 0.55, _r * 0.1)]
            _rpod = [_rp(_r * 0.55, -_r * 0.4), _rp(_r * 0.35, -_r * 0.4),
                     _rp(_r * 0.35, _r * 0.1), _rp(_r * 0.55, _r * 0.1)]
            pygame.draw.polygon(screen, _mid, _lpod)
            pygame.draw.polygon(screen, _dark, _lpod, 1)
            pygame.draw.polygon(screen, _mid, _rpod)
            pygame.draw.polygon(screen, _dark, _rpod, 1)
            # Emitter tips glow when laser is on
            _glow_a = abs(math.sin(_t * 0.015)) * 0.5 + 0.5
            _glow_c = (int(80 * _glow_a), int(255 * _glow_a), int(100 * _glow_a))
            pygame.draw.circle(screen, _glow_c, _rp(-_r * 0.45, -_r * 0.4), 2)
            pygame.draw.circle(screen, _glow_c, _rp(_r * 0.45, -_r * 0.4), 2)
            # Cockpit
            _cpit = [_rp(-_r * 0.12, -_r * 0.5), _rp(_r * 0.12, -_r * 0.5),
                     _rp(_r * 0.08, -_r * 0.2), _rp(-_r * 0.08, -_r * 0.2)]
            pygame.draw.polygon(screen, _bright, _cpit)
            # Panel line
            pygame.draw.line(screen, _dark, _rp(0, -_r * 0.3), _rp(0, _r * 0.4), 1)
            # Continuous laser beam to target
            if self._laser_on and self._laser_target and not getattr(self._laser_target, 'destroyed', False):
                _tx2, _ty2 = int(self._laser_target.pos.x + sx), int(self._laser_target.pos.y + sy)
                # Outer glow beam
                _la = abs(math.sin(_t * 0.02)) * 0.4 + 0.6
                _beam_outer = (int(40 * _la), int(180 * _la), int(60 * _la))
                _beam_inner = (int(120 * _la), int(255 * _la), int(140 * _la))
                pygame.draw.line(screen, _beam_outer, (_x, _y), (_tx2, _ty2), 3)
                pygame.draw.line(screen, _beam_inner, (_x, _y), (_tx2, _ty2), 1)

        elif self.squad_type == "swarm":
            # ── Yellow agile interceptor dart ──
            # Angular body
            _body = [_rp(0, -_r * 1.05), _rp(_r * 0.45, -_r * 0.15),
                     _rp(_r * 0.55, _r * 0.2), _rp(_r * 0.25, _r * 0.55),
                     _rp(0, _r * 0.6), _rp(-_r * 0.25, _r * 0.55),
                     _rp(-_r * 0.55, _r * 0.2), _rp(-_r * 0.45, -_r * 0.15)]
            pygame.draw.polygon(screen, _col, _body)
            pygame.draw.polygon(screen, _dark, _body, 1)
            # Cockpit dot
            pygame.draw.circle(screen, _bright, _rp(0, -_r * 0.5), 2)
            # Panel line
            pygame.draw.line(screen, _dark, _rp(0, -_r * 0.3), _rp(0, _r * 0.3), 1)
            # Small wing stubs
            pygame.draw.line(screen, _mid, _rp(-_r * 0.55, _r * 0.2), _rp(-_r * 0.7, _r * 0.35), 2)
            pygame.draw.line(screen, _mid, _rp(_r * 0.55, _r * 0.2), _rp(_r * 0.7, _r * 0.35), 2)

        # --- HP bar (color-graded) ---
        _bw = _r * 2 + 4
        _hp_pct = max(0, self.health / self.max_health)
        _hp_col = (80, 255, 120) if _hp_pct > 0.5 else ((255, 200, 50) if _hp_pct > 0.25 else (255, 60, 60))
        pygame.draw.rect(screen, (30, 10, 10), (_x - _bw // 2, _y - _r - 10, _bw, 4))
        if _hp_pct > 0:
            pygame.draw.rect(screen, _hp_col, (_x - _bw // 2, _y - _r - 10, int(_bw * _hp_pct), 4))
        pygame.draw.rect(screen, (60, 60, 60), (_x - _bw // 2, _y - _r - 10, _bw, 4), 1)

        # --- Double chevron badge ---
        _chev_y = _y - _r - 17
        _chev_pts1 = [(_x - 5, _chev_y + 5), (_x, _chev_y), (_x + 5, _chev_y + 5)]
        _chev_pts2 = [(_x - 5, _chev_y + 8), (_x, _chev_y + 3), (_x + 5, _chev_y + 8)]
        pygame.draw.lines(screen, _col, False, _chev_pts1, 1)
        pygame.draw.lines(screen, _col, False, _chev_pts2, 1)


class CargoShip:
    """Large slow cargo ship crossing the screen. Protect it for loot."""
    def __init__(self, pos=None, direction="right"):
        self.direction = direction
        if direction == "right":
            self.pos = pygame.Vector2(-60, random.randint(150, HEIGHT - 150))
            self.vel = pygame.Vector2(0.4, 0)
        else:
            self.pos = pygame.Vector2(WIDTH + 60, random.randint(150, HEIGHT - 150))
            self.vel = pygame.Vector2(-0.4, 0)
        if pos: self.pos = pygame.Vector2(pos)
        self.max_health = 50; self.health = 50; self.radius = 45
        self.color = (100, 255, 150)
        self.destroyed = False; self.survived = False; self.hit_timer = 0
        self.cargo_pods = 3

    def update(self):
        if self.destroyed or self.survived: return
        self.hit_timer = max(0, self.hit_timer - 1)
        self.pos += self.vel
        # Check if crossed screen
        if self.direction == "right" and self.pos.x > WIDTH + 60: self.survived = True
        elif self.direction == "left" and self.pos.x < -60: self.survived = True
        if self.health <= 0: self.destroyed = True

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed or self.survived: return
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        r = self.radius
        col = self.color if self.hit_timer <= 0 else (255, 255, 255)
        # Large hull - rectangular with angled ends
        pts = [(x - r, y - r // 2), (x - r + 12, y - r // 2 - 8),
               (x + r - 12, y - r // 2 - 8), (x + r, y - r // 2),
               (x + r, y + r // 2), (x + r - 12, y + r // 2 + 8),
               (x - r + 12, y + r // 2 + 8), (x - r, y + r // 2)]
        pygame.draw.polygon(screen, (30, 50, 40), pts)
        pygame.draw.polygon(screen, col, pts, 2)
        # Cargo pods
        for i in range(self.cargo_pods):
            pod_x = x - 20 + i * 20
            pod_col = (80, 200, 120) if self.health > self.max_health * (0.33 * (3 - i)) else (100, 60, 60)
            pygame.draw.rect(screen, pod_col, (pod_x - 6, y - 6, 12, 12))
            pygame.draw.rect(screen, col, (pod_x - 6, y - 6, 12, 12), 1)
        # Engine glow
        eng_x = x - r - 4 if self.direction == "right" else x + r + 4
        for dy in [-8, 0, 8]:
            pygame.draw.circle(screen, (80, 255, 180), (eng_x, y + dy), 3)
        # HP bar
        bw = r * 2
        hp_pct = max(0, self.health / self.max_health)
        pygame.draw.rect(screen, (60, 0, 0), (x - r, y - r // 2 - 20, bw, 6))
        pygame.draw.rect(screen, (80, 255, 120), (x - r, y - r // 2 - 20, int(bw * hp_pct), 6))
        pygame.draw.rect(screen, (120, 255, 160), (x - r, y - r // 2 - 20, bw, 6), 1)
        # Label
        f = CargoShip._draw_font
        ls = f.render("CARGO", True, col)
        screen.blit(ls, (x - ls.get_width() // 2, y - r // 2 - 32))


class CivilianPod:
    """Fragile escape pod crossing the screen. Protect as many as possible."""
    def __init__(self, pos=None):
        edge = random.choice(["left", "right", "top"])
        spd = random.uniform(0.8, 1.5)
        if edge == "left":
            self.pos = pygame.Vector2(-15, random.randint(80, HEIGHT - 80))
            self.vel = pygame.Vector2(spd, random.uniform(-0.3, 0.3))
        elif edge == "right":
            self.pos = pygame.Vector2(WIDTH + 15, random.randint(80, HEIGHT - 80))
            self.vel = pygame.Vector2(-spd, random.uniform(-0.3, 0.3))
        else:
            self.pos = pygame.Vector2(random.randint(80, WIDTH - 80), -15)
            self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), spd)
        if pos: self.pos = pygame.Vector2(pos)
        self.max_health = 2; self.health = 2; self.radius = 10
        self.color = (255, 220, 100)
        self.destroyed = False; self.escaped = False; self.hit_timer = 0
        self.bob_timer = random.uniform(0, 6.28)

    def update(self):
        if self.destroyed or self.escaped: return
        self.hit_timer = max(0, self.hit_timer - 1)
        self.bob_timer += 0.08
        self.pos += self.vel
        # Escaped if offscreen on far side
        if self.pos.x < -30 or self.pos.x > WIDTH + 30 or self.pos.y < -30 or self.pos.y > HEIGHT + 30:
            self.escaped = True
        if self.health <= 0: self.destroyed = True

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed or self.escaped: return
        bob = math.sin(self.bob_timer) * 2
        x, y = int(self.pos.x + sx), int(self.pos.y + sy + bob)
        col = self.color if self.hit_timer <= 0 else (255, 255, 255)
        # Capsule shape
        pygame.draw.ellipse(screen, (40, 35, 20), (x - 8, y - 5, 16, 10))
        pygame.draw.ellipse(screen, col, (x - 8, y - 5, 16, 10), 1)
        # Cockpit
        pygame.draw.circle(screen, (200, 200, 220), (x, y), 3)
        # Flashing distress beacon
        beacon = abs(math.sin(self.bob_timer * 3))
        if beacon > 0.5:
            pygame.draw.circle(screen, (255, 50, 50), (x, y - 7), 2)
        # Label
        f = CivilianPod._draw_font
        ls = f.render("SOS", True, (255, 100, 100))
        screen.blit(ls, (x - ls.get_width() // 2, y - 16))


class ConvoyShip:
    """Enemy convoy target - destroy it to raid cargo."""
    def __init__(self, pos=None):
        if pos:
            self.pos = pygame.Vector2(pos)
        else:
            self.pos = pygame.Vector2(random.randint(100, WIDTH - 100), -50)
        self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(0.5, 0.8))
        self.max_health = 25; self.health = 25; self.radius = 35
        self.color = (255, 80, 50)
        self.destroyed = False; self.hit_timer = 0
        self.cargo_value = random.randint(200, 500)
        self.escort_spawned = False

    def update(self):
        if self.destroyed: return
        self.hit_timer = max(0, self.hit_timer - 1)
        self.pos += self.vel
        if self.health <= 0: self.destroyed = True

    def is_offscreen(self):
        return self.pos.y > HEIGHT + 80 or self.pos.x < -80 or self.pos.x > WIDTH + 80

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed: return
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        r = self.radius
        col = self.color if self.hit_timer <= 0 else (255, 255, 255)
        # Armored hull - angular
        pts = [(x, y - r), (x + r * 0.8, y - r * 0.3), (x + r * 0.7, y + r * 0.6),
               (x, y + r), (x - r * 0.7, y + r * 0.6), (x - r * 0.8, y - r * 0.3)]
        pygame.draw.polygon(screen, (50, 25, 20), pts)
        pygame.draw.polygon(screen, col, pts, 2)
        # Cargo hold detail
        pygame.draw.rect(screen, (80, 40, 30), (x - 10, y - 8, 20, 16))
        pygame.draw.rect(screen, col, (x - 10, y - 8, 20, 16), 1)
        # Red engine glow
        for dy in [-6, 6]:
            pygame.draw.circle(screen, (255, 100, 50), (x, y + r - 3 + dy // 2), 3)
        # HP bar
        bw = r * 2
        hp_pct = max(0, self.health / self.max_health)
        pygame.draw.rect(screen, (60, 0, 0), (x - r, y - r - 12, bw, 5))
        pygame.draw.rect(screen, (255, 80, 50), (x - r, y - r - 12, int(bw * hp_pct), 5))
        # Label
        f = ConvoyShip._draw_font
        ls = f.render("CONVOY", True, col)
        screen.blit(ls, (x - ls.get_width() // 2, y - r - 22))
        # Value indicator
        vs = f.render(f"{self.cargo_value}cr", True, (255, 220, 100))
        screen.blit(vs, (x - vs.get_width() // 2, y + r + 4))



class Asteroid:
    """Asteroid with type system — sprite sheet graphics with procedural fallback."""
    def __init__(self, pos=None, size="large", asteroid_type=None, parent_vel=None):
        self.size = size
        if size == "large":
            self.radius = random.randint(25, 40); self.health = 8; self.value = 15
            self.mass = ASTEROID_MASS_LARGE
        elif size == "medium":
            self.radius = random.randint(15, 22); self.health = 4; self.value = 8
            self.mass = ASTEROID_MASS_MEDIUM
        else:
            self.radius = random.randint(8, 12); self.health = 2; self.value = 4
            self.mass = ASTEROID_MASS_SMALL

        # Asteroid type determines color, toughness, and drops
        if asteroid_type is None:
            asteroid_type = random.choices(
                list(ASTEROID_TYPES.keys()),
                weights=[30, 25, 20, 15, 10]
            )[0]
        self.asteroid_type = asteroid_type
        at = ASTEROID_TYPES[asteroid_type]
        self.color = at["color"]
        self.health = int(self.health * at["hp_mult"])
        self.material_chance = at["material_chance"]
        self.material_pool = at["materials"]
        self.max_health = self.health
        self.hit_timer = 0
        self.anim_timer = random.uniform(0, 6.28)

        if pos:
            self.pos = pygame.Vector2(pos)
            # Fragments inherit parent momentum + random spread
            _spread = pygame.Vector2(random.uniform(-1.5, 1.5), random.uniform(-1.5, 1.5))
            if parent_vel is not None:
                self.vel = pygame.Vector2(parent_vel) * 0.7 + _spread
            else:
                self.vel = pygame.Vector2(random.uniform(-1.0, 1.0), random.uniform(0.5, 1.5))
        else:
            # Asteroids enter from edges with varied directions
            entry = random.choices(["top", "top_left", "top_right", "left", "right", "bottom"],
                                   weights=[35, 15, 15, 12, 12, 11], k=1)[0]
            spd = random.uniform(1.0, 2.2)
            if entry == "top":
                self.pos = pygame.Vector2(random.randint(20, WIDTH - 20), -self.radius * 2 - random.randint(0, 60))
                self.vel = pygame.Vector2(random.uniform(-0.6, 0.6), spd)
            elif entry == "top_left":
                self.pos = pygame.Vector2(random.randint(-40, WIDTH // 3), -self.radius * 2 - random.randint(0, 40))
                self.vel = pygame.Vector2(random.uniform(0.3, 1.0), spd * 0.9)
            elif entry == "top_right":
                self.pos = pygame.Vector2(random.randint(WIDTH * 2 // 3, WIDTH + 40), -self.radius * 2 - random.randint(0, 40))
                self.vel = pygame.Vector2(random.uniform(-1.0, -0.3), spd * 0.9)
            elif entry == "left":
                self.pos = pygame.Vector2(-self.radius * 2, random.randint(50, HEIGHT - 100))
                self.vel = pygame.Vector2(spd, random.uniform(-0.5, 0.5))
            elif entry == "right":
                self.pos = pygame.Vector2(WIDTH + self.radius * 2, random.randint(50, HEIGHT - 100))
                self.vel = pygame.Vector2(-spd, random.uniform(-0.5, 0.5))
            else:  # bottom
                self.pos = pygame.Vector2(random.randint(50, WIDTH - 50), HEIGHT + self.radius * 2 + random.randint(0, 40))
                self.vel = pygame.Vector2(random.uniform(-0.5, 0.5), -spd * 0.8)
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-1.5, 1.5)
        self.light_angle = random.uniform(0, 6.28)  # Per-asteroid light direction
        self.life = 1200  # 20 seconds max lifetime (safety net)

        # Procedural vector asteroids
        self._gen_shape()
        self._gen_details()
        self._render_surface()
        self._rot_snap = None
        self._rot_cache = None
        self._hit_flash_surf = None

    # ---- Shape generation (type-specific vertex patterns) ----
    def _gen_shape(self):
        t = self.asteroid_type
        r = self.radius
        if t == "rocky":
            n = random.randint(10, 14); lo, hi = 0.55, 1.0
        elif t == "iron":
            n = random.randint(7, 9); lo, hi = 0.75, 1.0
        elif t == "crystal":
            n = random.randint(5, 7); lo, hi = 0.85, 1.0
        elif t == "ember":
            n = random.randint(11, 15); lo, hi = 0.80, 1.0
        else:
            n = random.randint(9, 12); lo, hi = 0.70, 0.95
        self.verts = []
        for i in range(n):
            a = (360 / n) * i
            d = r * random.uniform(lo, hi)
            self.verts.append((a, d))

    # ---- Detail data generation (craters, facets, etc.) ----
    def _gen_details(self):
        t = self.asteroid_type
        r = self.radius
        if t == "rocky":
            n_big = random.randint(3, 6) if r > 20 else random.randint(2, 3)
            self.big_craters = [(random.uniform(0, 360), random.uniform(0.15, 0.55) * r,
                                 random.uniform(0.14, 0.28) * r) for _ in range(n_big)]
            n_sm = random.randint(6, 12) if r > 20 else random.randint(3, 6)
            self.small_craters = [(random.uniform(0, 360), random.uniform(0.1, 0.7) * r,
                                   random.uniform(0.04, 0.11) * r) for _ in range(n_sm)]
            self.bumps = [(random.uniform(0, 360), random.uniform(0.2, 0.7) * r,
                           random.uniform(2, max(3, r * 0.08))) for _ in range(random.randint(8, 16))]
            self.veins = [(random.uniform(0, 360), random.uniform(0.3, 0.8),
                           random.uniform(-45, 45)) for _ in range(random.randint(3, 5))]
        elif t == "iron":
            n_c = random.randint(2, 4) if r > 20 else random.randint(1, 2)
            self.iron_craters = [(random.uniform(0, 360), random.uniform(0.15, 0.5) * r,
                                  random.uniform(0.10, 0.20) * r) for _ in range(n_c)]
            self.rivets = [(random.uniform(0, 360), random.uniform(0.3, 0.75) * r) for _ in range(random.randint(6, 12))]
            self.facet_seeds = [(random.uniform(0, 360), random.uniform(0.3, 0.85)) for _ in range(len(self.verts) // 2 + 1)]
            self.plate_lines = [(random.uniform(0, 360), random.uniform(0.4, 0.9)) for _ in range(random.randint(2, 4))]
        elif t == "crystal":
            self.facet_colors = [(random.randint(140, 230), random.randint(100, 200), random.randint(200, 255))
                                 for _ in range(len(self.verts))]
            self.sparkle_pts = [(random.uniform(0, 360), random.uniform(0.3, 0.9) * r,
                                 random.uniform(0, 6.28)) for _ in range(random.randint(5, 10))]
            self.inner_glow_r = random.uniform(0.25, 0.40) * r
        elif t == "ember":
            self.magma_cracks = [(random.uniform(0, 360), random.uniform(0.3, 0.8) * r,
                                  random.uniform(-30, 30)) for _ in range(random.randint(4, 7))]
            self.hotspots = [(random.uniform(0, 360), random.uniform(0.1, 0.5) * r,
                              random.uniform(0.5, 1.0)) for _ in range(random.randint(3, 6))]
            self.flame_seeds = [(random.uniform(0, 360), random.uniform(0, 6.28)) for _ in range(random.randint(6, 10))]
            self.ember_bumps = [(random.uniform(0, 360), random.uniform(0.2, 0.65) * r,
                                 random.randint(1, 3)) for _ in range(random.randint(6, 12))]
        else:  # void
            self.void_veins = [(random.uniform(0, 360), random.uniform(0.3, 0.7) * r,
                                random.uniform(-40, 40)) for _ in range(random.randint(4, 6))]
            self.ring_segs = random.randint(14, 22)
            self.wisps = [(random.uniform(0, 360), random.uniform(0.5, 1.2),
                           random.uniform(0, 6.28)) for _ in range(random.randint(4, 7))]
            self.void_dots = [(random.uniform(0, 360), random.uniform(0.15, 0.6) * r,
                               random.randint(1, 2)) for _ in range(random.randint(4, 8))]

    # ---- Pre-render to cached surface ----
    def _render_surface(self):
        margin = 8
        sz = (self.radius + margin) * 2
        surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
        cx, cy = sz // 2, sz // 2
        r = self.radius
        la = self.light_angle
        # Polygon points at rotation=0 (centered on surface)
        pts = []
        for ba, d in self.verts:
            a = math.radians(ba)
            pts.append((int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)))
        if len(pts) < 3:
            self.base_surface = surf
            return
        t = self.asteroid_type
        if t == "rocky":
            self._render_rocky(surf, cx, cy, r, pts, la)
        elif t == "iron":
            self._render_iron(surf, cx, cy, r, pts, la)
        elif t == "crystal":
            self._render_crystal(surf, cx, cy, r, pts, la)
        elif t == "ember":
            self._render_ember(surf, cx, cy, r, pts, la)
        else:
            self._render_void(surf, cx, cy, r, pts, la)
        self.base_surface = surf

    # ======== ROCKY: deep craters, bumps, veins, directional shading ========
    def _render_rocky(self, surf, cx, cy, r, pts, la):
        col = self.color
        dk = (max(0, col[0] - 50), max(0, col[1] - 50), max(0, col[2] - 50))
        dk2 = (max(0, col[0] - 75), max(0, col[1] - 75), max(0, col[2] - 75))
        md = (max(0, col[0] - 20), max(0, col[1] - 20), max(0, col[2] - 20))
        lt = (min(255, col[0] + 35), min(255, col[1] + 35), min(255, col[2] + 30))
        br = (min(255, col[0] + 65), min(255, col[1] + 60), min(255, col[2] + 55))
        # 1. Base fill
        pygame.draw.polygon(surf, col, pts)
        # 2. Directional shading — dark side + light side
        sh = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
        ddx, ddy = int(-math.cos(la) * r * 0.3), int(-math.sin(la) * r * 0.3)
        pygame.draw.circle(sh, (0, 0, 0, 45), (r + 8 + ddx, r + 8 + ddy), r)
        ldx, ldy = int(math.cos(la) * r * 0.25), int(math.sin(la) * r * 0.25)
        pygame.draw.circle(sh, (255, 255, 255, 30), (r + 8 + ldx, r + 8 + ldy), int(r * 0.65))
        surf.blit(sh, (cx - r - 8, cy - r - 8))
        # 3. Surface bumps (small lighter circles for texture)
        for ba, bd, bs in self.bumps:
            a = math.radians(ba)
            bx = cx + math.cos(a) * bd
            by = cy + math.sin(a) * bd
            if math.hypot(bx - cx, by - cy) < r * 0.85:
                pygame.draw.circle(surf, lt, (int(bx), int(by)), max(1, int(bs)))
                pygame.draw.circle(surf, md, (int(bx), int(by)), max(1, int(bs)), 1)
        # 4. Surface veins / fracture lines
        for va, vl, vb in self.veins:
            a1 = math.radians(va)
            sx, sy = cx + math.cos(a1) * r * 0.08, cy + math.sin(a1) * r * 0.08
            ex, ey = cx + math.cos(a1) * r * vl, cy + math.sin(a1) * r * vl
            pygame.draw.line(surf, dk, (int(sx), int(sy)), (int(ex), int(ey)), 1)
            # Branch
            a2 = math.radians(va + vb)
            mx, my = (sx + ex) * 0.5, (sy + ey) * 0.5
            bex = mx + math.cos(a2) * r * vl * 0.35
            bey = my + math.sin(a2) * r * vl * 0.35
            pygame.draw.line(surf, dk, (int(mx), int(my)), (int(bex), int(bey)), 1)
        # 5. Large craters (dark interior, rim highlight, inner shadow)
        for ca, cd, cr_sz in self.big_craters:
            a = math.radians(ca)
            ccx = cx + math.cos(a) * cd
            ccy = cy + math.sin(a) * cd
            cri = max(3, int(cr_sz))
            # Crater floor
            pygame.draw.circle(surf, dk, (int(ccx), int(ccy)), cri)
            # Inner shadow offset toward dark side
            ix = ccx - math.cos(la) * cri * 0.25
            iy = ccy - math.sin(la) * cri * 0.25
            pygame.draw.circle(surf, dk2, (int(ix), int(iy)), max(2, int(cri * 0.65)))
            # Rim ring
            pygame.draw.circle(surf, md, (int(ccx), int(ccy)), cri, max(1, cri // 4))
            # Rim highlight on light-facing side
            hlx = ccx + math.cos(la) * cri * 0.35
            hly = ccy + math.sin(la) * cri * 0.35
            hl_r = max(1, cri // 3)
            pygame.draw.circle(surf, br, (int(hlx), int(hly)), hl_r)
        # 6. Small craters
        for ca, cd, cr_sz in self.small_craters:
            a = math.radians(ca)
            scx = cx + math.cos(a) * cd
            scy = cy + math.sin(a) * cd
            sri = max(2, int(cr_sz))
            if math.hypot(scx - cx, scy - cy) < r * 0.88:
                pygame.draw.circle(surf, dk, (int(scx), int(scy)), sri)
                pygame.draw.circle(surf, md, (int(scx), int(scy)), sri, 1)
                # Tiny highlight
                hlx = scx + math.cos(la) * sri * 0.3
                hly = scy + math.sin(la) * sri * 0.3
                pygame.draw.circle(surf, lt, (int(hlx), int(hly)), max(1, sri // 2))
        # 7. Outline
        pygame.draw.polygon(surf, dk, pts, 2)
        # 8. Light-facing edge highlight
        for i in range(len(pts)):
            p1, p2 = pts[i], pts[(i + 1) % len(pts)]
            emx, emy = (p1[0] + p2[0]) / 2 - cx, (p1[1] + p2[1]) / 2 - cy
            if emx * math.cos(la) + emy * math.sin(la) > 0:
                pygame.draw.line(surf, lt, p1, p2, 2)

    # ======== IRON: metallic facets, rivets, specular highlights ========
    def _render_iron(self, surf, cx, cy, r, pts, la):
        base = (180, 190, 210)
        dk = (90, 100, 120)
        dk2 = (65, 75, 95)
        md = (140, 150, 170)
        lt = (210, 218, 235)
        br = (240, 245, 255)
        # Base fill
        pygame.draw.polygon(surf, base, pts)
        # Metallic directional shading (stronger than rocky)
        sh = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
        ddx, ddy = int(-math.cos(la) * r * 0.35), int(-math.sin(la) * r * 0.35)
        pygame.draw.circle(sh, (0, 0, 30, 55), (r + 8 + ddx, r + 8 + ddy), r)
        ldx, ldy = int(math.cos(la) * r * 0.3), int(math.sin(la) * r * 0.3)
        pygame.draw.circle(sh, (255, 255, 255, 45), (r + 8 + ldx, r + 8 + ldy), int(r * 0.55))
        surf.blit(sh, (cx - r - 8, cy - r - 8))
        # Facet internal lines
        for fa, fl in self.facet_seeds:
            a = math.radians(fa)
            ex, ey = cx + math.cos(a) * r * fl, cy + math.sin(a) * r * fl
            pygame.draw.line(surf, md, (cx, cy), (int(ex), int(ey)), 1)
        # Panel/plate lines (long structural lines)
        for pa, pl in self.plate_lines:
            a1 = math.radians(pa)
            a2 = math.radians(pa + 180)
            sx, sy = cx + math.cos(a1) * r * pl, cy + math.sin(a1) * r * pl
            ex, ey = cx + math.cos(a2) * r * pl * 0.6, cy + math.sin(a2) * r * pl * 0.6
            pygame.draw.line(surf, dk, (int(sx), int(sy)), (int(ex), int(ey)), 1)
        # Cross-vertex panel lines
        for i in range(0, len(pts) - 2, 2):
            pygame.draw.line(surf, dk, pts[i], pts[i + 2], 1)
        # Iron craters (sharp dents)
        for ca, cd, cr in self.iron_craters:
            a = math.radians(ca)
            icx, icy = cx + math.cos(a) * cd, cy + math.sin(a) * cd
            iri = max(3, int(cr))
            pygame.draw.circle(surf, dk, (int(icx), int(icy)), iri)
            pygame.draw.circle(surf, dk2, (int(icx), int(icy)), max(2, int(iri * 0.6)))
            pygame.draw.circle(surf, md, (int(icx), int(icy)), iri, max(1, iri // 3))
            # Light-side rim
            hlx = icx + math.cos(la) * iri * 0.3
            hly = icy + math.sin(la) * iri * 0.3
            pygame.draw.circle(surf, br, (int(hlx), int(hly)), max(1, iri // 3))
        # Rivets / bolt marks
        for ra, rd in self.rivets:
            a = math.radians(ra)
            rx, ry = cx + math.cos(a) * rd, cy + math.sin(a) * rd
            if math.hypot(rx - cx, ry - cy) < r * 0.88:
                pygame.draw.circle(surf, lt, (int(rx), int(ry)), 2)
                pygame.draw.circle(surf, dk, (int(rx), int(ry)), 2, 1)
        # Heavy outline
        pygame.draw.polygon(surf, dk, pts, 2)
        # Specular edge highlights (light-facing)
        for i in range(len(pts)):
            p1, p2 = pts[i], pts[(i + 1) % len(pts)]
            emx, emy = (p1[0] + p2[0]) / 2 - cx, (p1[1] + p2[1]) / 2 - cy
            if emx * math.cos(la) + emy * math.sin(la) > 0:
                pygame.draw.line(surf, br, p1, p2, 2)
        # Bright specular dot
        spx = cx + math.cos(la) * r * 0.28
        spy = cy + math.sin(la) * r * 0.28
        pygame.draw.circle(surf, (255, 255, 255), (int(spx), int(spy)), max(2, r // 8))
        sp2x = cx + math.cos(la) * r * 0.15
        sp2y = cy + math.sin(la) * r * 0.15
        pygame.draw.circle(surf, br, (int(sp2x), int(sp2y)), max(3, r // 5))

    # ======== CRYSTAL: prismatic facets, inner glow, color variation ========
    def _render_crystal(self, surf, cx, cy, r, pts, la):
        base = (170, 120, 220)
        dk = (100, 60, 160)
        lt = (220, 190, 255)
        br = (245, 235, 255)
        # Outer ambient glow
        gr = int(r * 1.2)
        gs = pygame.Surface((gr * 2, gr * 2), pygame.SRCALPHA)
        pygame.draw.circle(gs, (180, 140, 255, 25), (gr, gr), gr)
        surf.blit(gs, (cx - gr, cy - gr))
        # Base fill
        pygame.draw.polygon(surf, base, pts)
        # Facet triangles with color variation
        for i in range(len(pts)):
            p1 = pts[i]
            p2 = pts[(i + 1) % len(pts)]
            tri = [(cx, cy), p1, p2]
            fc = self.facet_colors[i]
            a_val = 50 if i % 2 == 0 else 25
            ts = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
            offset = [(p[0] - cx + r + 8, p[1] - cy + r + 8) for p in tri]
            if len(offset) >= 3:
                pygame.draw.polygon(ts, (fc[0], fc[1], fc[2], a_val), offset)
            surf.blit(ts, (cx - r - 8, cy - r - 8))
        # Internal facet lines (center to each vertex + midpoints)
        for i, (ba, d) in enumerate(self.verts):
            a = math.radians(ba)
            vx, vy = cx + math.cos(a) * d, cy + math.sin(a) * d
            fc = self.facet_colors[i]
            pygame.draw.line(surf, fc, (cx, cy), (int(vx), int(vy)), 1)
            # Midpoint lines
            ba2, d2 = self.verts[(i + 1) % len(self.verts)]
            a2 = math.radians(ba2)
            mx = (cx + math.cos(a) * d + cx + math.cos(a2) * d2) / 2
            my = (cy + math.sin(a) * d + cy + math.sin(a2) * d2) / 2
            pygame.draw.line(surf, dk, (cx, cy), (int(mx), int(my)), 1)
        # Light-side shading
        lsh = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
        ldx, ldy = int(math.cos(la) * r * 0.2), int(math.sin(la) * r * 0.2)
        pygame.draw.circle(lsh, (255, 255, 255, 25), (r + 8 + ldx, r + 8 + ldy), int(r * 0.6))
        surf.blit(lsh, (cx - r - 8, cy - r - 8))
        # Inner core glow
        ig = max(4, int(self.inner_glow_r))
        cs = pygame.Surface((ig * 2, ig * 2), pygame.SRCALPHA)
        pygame.draw.circle(cs, (200, 180, 255, 80), (ig, ig), ig)
        pygame.draw.circle(cs, (235, 225, 255, 130), (ig, ig), max(2, ig // 2))
        surf.blit(cs, (cx - ig, cy - ig))
        # Edge
        pygame.draw.polygon(surf, lt, pts, 2)
        # Bright vertices (gemstone points)
        for ba, d in self.verts:
            a = math.radians(ba)
            vx, vy = cx + math.cos(a) * d, cy + math.sin(a) * d
            pygame.draw.circle(surf, br, (int(vx), int(vy)), 2)
            pygame.draw.circle(surf, (255, 255, 255), (int(vx), int(vy)), 1)

    # ======== EMBER: magma cracks, hot spots, glowing surface ========
    def _render_ember(self, surf, cx, cy, r, pts, la):
        base = (200, 100, 30)
        dk = (130, 50, 10)
        dk2 = (90, 30, 5)
        md = (170, 75, 20)
        hot = (255, 230, 120)
        white_hot = (255, 250, 200)
        # Base fill
        pygame.draw.polygon(surf, base, pts)
        # Directional shading (warm tones)
        sh = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
        ddx, ddy = int(-math.cos(la) * r * 0.3), int(-math.sin(la) * r * 0.3)
        pygame.draw.circle(sh, (80, 0, 0, 45), (r + 8 + ddx, r + 8 + ddy), r)
        ldx, ldy = int(math.cos(la) * r * 0.25), int(math.sin(la) * r * 0.25)
        pygame.draw.circle(sh, (255, 100, 0, 35), (r + 8 + ldx, r + 8 + ldy), int(r * 0.55))
        surf.blit(sh, (cx - r - 8, cy - r - 8))
        # Dark surface bumps
        for ba, bd, bs in self.ember_bumps:
            a = math.radians(ba)
            bx, by = cx + math.cos(a) * bd, cy + math.sin(a) * bd
            if math.hypot(bx - cx, by - cy) < r * 0.85:
                pygame.draw.circle(surf, dk, (int(bx), int(by)), bs)
        # Magma cracks (bright glowing fissures)
        for ma, md_len, mb in self.magma_cracks:
            a1 = math.radians(ma)
            s1x, s1y = cx + math.cos(a1) * r * 0.08, cy + math.sin(a1) * r * 0.08
            e1x, e1y = cx + math.cos(a1) * md_len, cy + math.sin(a1) * md_len
            # Glow (wide)
            pygame.draw.line(surf, (255, 150, 50), (int(s1x), int(s1y)), (int(e1x), int(e1y)), 3)
            # Bright center
            pygame.draw.line(surf, hot, (int(s1x), int(s1y)), (int(e1x), int(e1y)), 1)
            # Branch
            a2 = math.radians(ma + mb)
            bmx, bmy = (s1x + e1x) * 0.5, (s1y + e1y) * 0.5
            bbx = bmx + math.cos(a2) * md_len * 0.4
            bby = bmy + math.sin(a2) * md_len * 0.4
            pygame.draw.line(surf, (255, 140, 40), (int(bmx), int(bmy)), (int(bbx), int(bby)), 2)
            pygame.draw.line(surf, hot, (int(bmx), int(bmy)), (int(bbx), int(bby)), 1)
        # Hot spots (bright yellow-white areas)
        for ha, hd, hi in self.hotspots:
            a = math.radians(ha)
            hx, hy = cx + math.cos(a) * hd, cy + math.sin(a) * hd
            hr = max(3, int(r * 0.13 * hi))
            # Glow halo
            hs = pygame.Surface((hr * 4, hr * 4), pygame.SRCALPHA)
            pygame.draw.circle(hs, (255, 150, 50, 50), (hr * 2, hr * 2), hr * 2)
            surf.blit(hs, (int(hx - hr * 2), int(hy - hr * 2)))
            pygame.draw.circle(surf, hot, (int(hx), int(hy)), hr)
            pygame.draw.circle(surf, white_hot, (int(hx), int(hy)), max(1, hr // 2))
        # Outline
        pygame.draw.polygon(surf, dk, pts, 2)
        # Glowing edge on light side
        for i in range(len(pts)):
            p1, p2 = pts[i], pts[(i + 1) % len(pts)]
            emx, emy = (p1[0] + p2[0]) / 2 - cx, (p1[1] + p2[1]) / 2 - cy
            if emx * math.cos(la) + emy * math.sin(la) > 0:
                pygame.draw.line(surf, (255, 180, 80), p1, p2, 2)

    # ======== VOID: dark body, energy veins, ethereal core ========
    def _render_void(self, surf, cx, cy, r, pts, la):
        base = (40, 15, 70)
        dk = (20, 5, 40)
        edge = (120, 50, 200)
        br = (180, 100, 255)
        glow = (200, 140, 255)
        # Base fill (very dark)
        pygame.draw.polygon(surf, base, pts)
        # Subtle inner glow
        sh = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
        pygame.draw.circle(sh, (60, 20, 120, 30), (r + 8, r + 8), int(r * 0.6))
        surf.blit(sh, (cx - r - 8, cy - r - 8))
        # Energy veins (bright purple cracks)
        for va, vd, vb in self.void_veins:
            a1 = math.radians(va)
            s1x, s1y = cx + math.cos(a1) * r * 0.1, cy + math.sin(a1) * r * 0.1
            e1x, e1y = cx + math.cos(a1) * vd, cy + math.sin(a1) * vd
            # Glow
            pygame.draw.line(surf, br, (int(s1x), int(s1y)), (int(e1x), int(e1y)), 2)
            pygame.draw.line(surf, glow, (int(s1x), int(s1y)), (int(e1x), int(e1y)), 1)
            # Branch
            a2 = math.radians(va + vb)
            bmx, bmy = (s1x + e1x) * 0.5, (s1y + e1y) * 0.5
            bbx = bmx + math.cos(a2) * vd * 0.4
            bby = bmy + math.sin(a2) * vd * 0.4
            pygame.draw.line(surf, edge, (int(bmx), int(bmy)), (int(bbx), int(bby)), 1)
        # Internal glow dots
        for da, dd, ds in self.void_dots:
            a = math.radians(da)
            dx, dy = cx + math.cos(a) * dd, cy + math.sin(a) * dd
            pygame.draw.circle(surf, edge, (int(dx), int(dy)), ds)
        # Dark core
        core_r = max(3, int(r * 0.3))
        pygame.draw.circle(surf, dk, (cx, cy), core_r)
        pygame.draw.circle(surf, edge, (cx, cy), core_r, 1)
        # Inner core bright dot
        pygame.draw.circle(surf, br, (cx, cy), max(1, core_r // 3))
        # Outline
        pygame.draw.polygon(surf, edge, pts, 2)
        # Alternating bright edge segments
        for i in range(len(pts)):
            if i % 3 == 0:
                p1, p2 = pts[i], pts[(i + 1) % len(pts)]
                pygame.draw.line(surf, br, p1, p2, 1)

    def update(self):
        if self.hit_timer > 0: self.hit_timer -= 1
        self.life -= 1
        # Space has no air drag — asteroids maintain velocity (realistic)
        # Only cap max speed to prevent bullet-launched runaway
        _spd = self.vel.length()
        if _spd > ASTEROID_MAX_VEL:
            self.vel = self.vel.normalize() * ASTEROID_MAX_VEL
        self.pos += self.vel
        # Erratic tumbling — rotation speed varies slightly over time
        self.rotation += self.rot_speed
        self.anim_timer += 0.05

    def is_offscreen(self):
        m = self.radius * 2
        return self.life <= 0 or self.pos.x < -m or self.pos.x > WIDTH+m or self.pos.y < -m or self.pos.y > HEIGHT+m

    def get_material_drop(self):
        """Returns a material name or None."""
        if random.random() < self.material_chance and self.material_pool:
            return random.choice(self.material_pool)
        return None

    def draw(self, screen, sx=0, sy=0):
        x, y = self.pos.x + sx, self.pos.y + sy
        t = self.asteroid_type
        r = self.radius

        # Rotate cached surface (snap to 5-degree increments for perf)
        rot_snap = int(self.rotation / 5) * 5
        if rot_snap != self._rot_snap:
            self._rot_cache = pygame.transform.rotate(self.base_surface, -rot_snap)
            self._rot_snap = rot_snap
        rotated = self._rot_cache

        # Flash white on hit
        if self.hit_timer > 0:
            hit_s = rotated.copy()
            _hsz = hit_s.get_size()
            if self._hit_flash_surf is None or self._hit_flash_surf.get_size() != _hsz:
                self._hit_flash_surf = pygame.Surface(_hsz)
            self._hit_flash_surf.fill((100, 100, 100))
            hit_s.blit(self._hit_flash_surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            rect = hit_s.get_rect(center=(int(x), int(y)))
            screen.blit(hit_s, rect)
        else:
            rect = rotated.get_rect(center=(int(x), int(y)))
            screen.blit(rotated, rect)

        # ---- Lightweight animated accents (type-specific ring only) ----
        _ix, _iy = int(x), int(y)
        if t == "ember":
            pygame.draw.circle(screen, (255, 100, 20), (_ix, _iy), int(r * 1.2), 1)
        elif t == "crystal":
            pygame.draw.circle(screen, (180, 140, 255), (_ix, _iy), int(r * 1.1), 1)
        elif t == "void":
            pygame.draw.circle(screen, (120, 50, 200), (_ix, _iy), int(r * 1.2), 1)

        # ---- Damage crack (single line for feedback) ----
        if self.health < self.max_health:
            _cc = (255, 200, 150) if t == "ember" else (255, 220, 150) if t == "crystal" else (200, 180, 150)
            _ca = math.radians(self.rotation)
            pygame.draw.line(screen, _cc, (_ix, _iy),
                             (int(x + math.cos(_ca) * r * 0.8), int(y + math.sin(_ca) * r * 0.8)), 1)


class Pickup:
    TYPES = {
        "health": {"color": (0, 255, 100), "symbol": "+", "desc": "+1 HP"},
        "shield": {"color": (100, 200, 255), "symbol": "S", "desc": "Temp Shield"},
        "ammo": {"color": (255, 200, 0), "symbol": "A", "desc": "+30 Ammo"},
        "power": {"color": (200, 50, 255), "symbol": "P", "desc": "2x Dmg 10s"},
        "weapon": {"color": (255, 255, 255), "symbol": "W", "desc": "Random Wpn"},
        "credits": {"color": (255, 220, 80), "symbol": "C", "desc": "+Credits"},
    }
    def __init__(self, pos, pickup_type=None):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(0.2, 0.8))
        if pickup_type is None:
            pickup_type = random.choices(["health", "ammo", "power", "shield", "weapon"], weights=[30, 25, 20, 15, 10])[0]
        self.type = pickup_type
        self.life = 600
        self.bob_timer = random.uniform(0, 6.28)

    def update(self):
        self.life -= 1
        self.bob_timer += 0.08
        self.pos += self.vel
        self.vel *= 0.99

    def draw(self, screen, sx=0, sy=0):
        info = self.TYPES[self.type]
        bob = math.sin(self.bob_timer) * 3
        x, y = int(self.pos.x + sx), int(self.pos.y + bob + sy)
        sprite = get_sprite("pickup", self.type)
        if sprite:
            pulse = abs(math.sin(self.bob_timer * 0.5)) * 0.3 + 0.7
            sz = max(8, int(24 * pulse))
            scaled = pygame.transform.scale(sprite, (sz, sz))
            rect = scaled.get_rect(center=(x, y))
            screen.blit(scaled, rect)
        else:
            pulse = abs(math.sin(self.bob_timer * 0.5)) * 0.4 + 0.6
            r = int(12 * pulse)
            pygame.draw.circle(screen, info["color"], (x, y), r, 2)
            pygame.draw.circle(screen, info["color"], (x, y), 5)
            font = Pickup._draw_font
            txt = font.render(info["symbol"], True, (0, 0, 0))
            screen.blit(txt, (x - txt.get_width()//2, y - txt.get_height()//2))


class Derelict:

    def __init__(self):
        side = random.choice(["left", "right"])
        y = random.randint(100, HEIGHT - 100)
        if side == "left":
            self.pos = pygame.Vector2(-40, y)
            self.vel = pygame.Vector2(random.uniform(0.3, 0.6), random.uniform(-0.2, 0.2))
        else:
            self.pos = pygame.Vector2(WIDTH + 40, y)
            self.vel = pygame.Vector2(random.uniform(-0.6, -0.3), random.uniform(-0.2, 0.2))
        self.radius = 30
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-0.3, 0.3)
        self.salvaged = False
        self.glow_timer = 0
        self.loot_type = random.choices(["credits", "scraps", "ammo", "health"], weights=[30, 30, 25, 15])[0]
        self.loot_value = {"credits": random.randint(200, 500), "scraps": random.randint(30, 80),
                           "ammo": random.randint(20, 50), "health": 1}[self.loot_type]

    def update(self):
        self.pos += self.vel
        self.rotation += self.rot_speed
        self.glow_timer += 1

    def is_offscreen(self):
        return self.pos.x < -80 or self.pos.x > WIDTH+80 or self.pos.y < -80 or self.pos.y > HEIGHT+80

    def draw(self, screen, sx=0, sy=0):
        x, y = int(self.pos.x+sx), int(self.pos.y+sy)
        a = math.radians(self.rotation); ca, sa = math.cos(a), math.sin(a)
        def rp(dx, dy): return (x + int(dx*ca - dy*sa), y + int(dx*sa + dy*ca))
        hull = (80, 90, 100); dk = (40, 45, 50)
        body = [rp(25,-8), rp(25,8), rp(-10,15), rp(-25,10), rp(-25,-10), rp(-10,-15)]
        pygame.draw.polygon(screen, hull, body); pygame.draw.polygon(screen, dk, body, 1)
        pygame.draw.line(screen, (60,30,30), rp(10,-5), rp(-5,8), 1)
        pygame.draw.line(screen, (60,30,30), rp(-15,-3), rp(-8,5), 1)
        pulse = abs(math.sin(self.glow_timer * 0.05)) * 0.7 + 0.3
        bc = (int(255*pulse), int(200*pulse), int(50*pulse))
        pygame.draw.circle(screen, bc, (x, y), 5)
        pygame.draw.circle(screen, (255,255,100), (x, y), int(15 + pulse*5), 1)
        if not self.salvaged:
            font = Derelict._draw_font
            txt = font.render("SALVAGE", True, (255, 200, 50))
            screen.blit(txt, (x - txt.get_width()//2, y - self.radius - 15))


class SpaceMine:
    def __init__(self, pos=None):
        if pos:
            self.pos = pygame.Vector2(pos)
        else:
            self.pos = pygame.Vector2(random.randint(50, WIDTH-50), random.randint(-60, -20))
        self.vel = pygame.Vector2(random.uniform(-0.5, 0.5), random.uniform(0.6, 1.4))
        self.radius = 12
        self.armed_timer = 0
        self.armed = False
        self.life = 900

    def update(self):
        self.pos += self.vel
        # Gentle gravity pull keeps mines drifting downward
        self.vel.y = max(self.vel.y, 0.3)
        self.armed_timer += 1
        if self.armed_timer > 60: self.armed = True
        self.life -= 1

    def is_offscreen(self):
        return self.pos.x < -60 or self.pos.x > WIDTH+60 or self.pos.y > HEIGHT+60

    def draw(self, screen, sx=0, sy=0):
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        _t = pygame.time.get_ticks()
        _pulse = abs(math.sin(_t * 0.008)) if self.armed else 0.3
        _r = self.radius
        # Danger zone ring — expanding pulse when armed
        if self.armed:
            _dz_pulse = abs(math.sin(_t * 0.005))
            _dz_r = int(_r + 12 + _dz_pulse * 10)
            _dz_col = (int(80 + 40 * _dz_pulse), 15, 15)
            pygame.draw.circle(screen, _dz_col, (x, y), _dz_r, 1)
            _dz_r2 = int(_r + 6 + _dz_pulse * 5)
            pygame.draw.circle(screen, (60, 10, 10), (x, y), _dz_r2, 1)
        # Hexagonal outer shell
        _rot_spd = 0.06 if self.armed else 0.015
        _hex_pts = []
        for i in range(6):
            _ha = math.radians(60 * i + _t * _rot_spd)
            _hex_pts.append((x + int(math.cos(_ha) * _r), y + int(math.sin(_ha) * _r)))
        _shell_col = (100, 30, 30) if self.armed else (55, 55, 65)
        pygame.draw.polygon(screen, _shell_col, _hex_pts)
        # Shell border — brighter when armed
        _brd = (220, 70, 50) if self.armed else (100, 90, 90)
        pygame.draw.polygon(screen, _brd, _hex_pts, 2)
        # Inner structural cross — rotating crosshair
        _cx_a = _t * 0.03
        for i in range(4):
            _ca = math.radians(_cx_a + 90 * i)
            _cx1 = x + int(math.cos(_ca) * 3)
            _cy1 = y + int(math.sin(_ca) * 3)
            _cx2 = x + int(math.cos(_ca) * (_r - 3))
            _cy2 = y + int(math.sin(_ca) * (_r - 3))
            _line_col = (140, 50, 50) if self.armed else (70, 65, 70)
            pygame.draw.line(screen, _line_col, (_cx1, _cy1), (_cx2, _cy2), 1)
        # 6 spike prongs — triangular tips extending from hex vertices
        for i in range(6):
            _sa = math.radians(60 * i + _t * _rot_spd)
            _sp_base = _r + 2
            _sp_tip = _r + 8
            _sp_half = 3
            _sp_ca, _sp_sa2 = math.cos(_sa), math.sin(_sa)
            _sp_perp_a = _sa + math.pi * 0.5
            _sp_px, _sp_py = math.cos(_sp_perp_a) * _sp_half, math.sin(_sp_perp_a) * _sp_half
            _t1 = (x + int(_sp_ca * _sp_tip), y + int(_sp_sa2 * _sp_tip))
            _t2 = (x + int(_sp_ca * _sp_base + _sp_px), y + int(_sp_sa2 * _sp_base + _sp_py))
            _t3 = (x + int(_sp_ca * _sp_base - _sp_px), y + int(_sp_sa2 * _sp_base - _sp_py))
            _sp_col = (230, 80, 60) if self.armed else (120, 80, 80)
            pygame.draw.polygon(screen, _sp_col, [_t1, _t2, _t3])
        # Electric arcs between adjacent spike tips when armed
        if self.armed and _pulse > 0.5:
            for i in range(6):
                _a1 = math.radians(60 * i + _t * _rot_spd)
                _a2 = math.radians(60 * ((i + 1) % 6) + _t * _rot_spd)
                _arc_r = _r + 8
                _p1 = (x + int(math.cos(_a1) * _arc_r), y + int(math.sin(_a1) * _arc_r))
                _p2 = (x + int(math.cos(_a2) * _arc_r), y + int(math.sin(_a2) * _arc_r))
                _mid = ((_p1[0] + _p2[0]) // 2 + random.randint(-3, 3),
                        (_p1[1] + _p2[1]) // 2 + random.randint(-3, 3))
                _arc_col = (255, int(120 + 80 * _pulse), int(60 + 40 * _pulse))
                pygame.draw.line(screen, _arc_col, _p1, _mid, 1)
                pygame.draw.line(screen, _arc_col, _mid, _p2, 1)
        # Center eye — pulsing red core
        _core_r = int(3 + 2 * _pulse)
        _core_col = (int(200 * _pulse + 55), int(40 * _pulse), int(30 * _pulse)) if self.armed else (80, 70, 70)
        pygame.draw.circle(screen, _core_col, (x, y), _core_r)
        pygame.draw.circle(screen, (255, 120, 80) if self.armed else (110, 100, 100), (x, y), _core_r, 1)
        # Warning blink — small red dot flashing above when armed
        if self.armed and int(_t * 0.01) % 2 == 0:
            pygame.draw.circle(screen, (255, 50, 30), (x, y - _r - 4), 2)


class GravityWell:
    def __init__(self, pos=None):
        if pos:
            self.pos = pygame.Vector2(pos)
        else:
            side = random.choice(["top", "left", "right"])
            if side == "top": self.pos = pygame.Vector2(random.randint(80, WIDTH-80), -50)
            elif side == "left": self.pos = pygame.Vector2(-50, random.randint(80, HEIGHT-80))
            else: self.pos = pygame.Vector2(WIDTH+50, random.randint(80, HEIGHT-80))
        self.vel = pygame.Vector2(random.uniform(-0.4, 0.4), random.uniform(0.2, 0.8))
        self.radius = 60
        self.pull_strength = 3.5
        self.life = 720
        self.rotation = 0

    def update(self):
        self.pos += self.vel
        self.rotation += 1.5
        self.life -= 1

    def is_offscreen(self):
        return self.pos.x < -100 or self.pos.x > WIDTH+100 or self.pos.y > HEIGHT+100

    def draw(self, screen, sx=0, sy=0):
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        _t = pygame.time.get_ticks()
        _r = self.radius
        _rot = self.rotation
        # Outer gravitational distortion rings — concentric, rotating at different speeds
        for _ri in range(4):
            _ring_r = int(_r * (0.5 + _ri * 0.2))
            _ring_rot = _rot * (1.0 + _ri * 0.3) * (1 if _ri % 2 == 0 else -1)
            _ring_a = abs(math.sin(_t * 0.002 + _ri * 1.2)) * 0.6 + 0.2
            _ring_col = (int(60 * _ring_a), int(25 * _ring_a), int(130 * _ring_a))
            # Draw as dashed arc — segments of the ring
            _n_seg = 8
            for _si in range(_n_seg):
                if _si % 2 == 0:
                    _sa1 = math.radians(_ring_rot + _si * (360 / _n_seg))
                    _sa2 = math.radians(_ring_rot + (_si + 0.7) * (360 / _n_seg))
                    _p1 = (x + int(math.cos(_sa1) * _ring_r), y + int(math.sin(_sa1) * _ring_r))
                    _p2 = (x + int(math.cos(_sa2) * _ring_r), y + int(math.sin(_sa2) * _ring_r))
                    pygame.draw.line(screen, _ring_col, _p1, _p2, 1)
        # Spiral arms — 3 curved arms rotating slowly
        for _arm in range(3):
            _arm_base = math.radians(_rot * 0.7 + _arm * 120)
            _prev = None
            for _step in range(12):
                _frac = _step / 11.0
                _arm_a = _arm_base + _frac * math.pi * 1.2
                _arm_r = 8 + _frac * (_r - 10)
                _ax = x + int(math.cos(_arm_a) * _arm_r)
                _ay = y + int(math.sin(_arm_a) * _arm_r)
                _arm_bright = (1.0 - _frac) * 0.8 + 0.1
                _arm_col = (int(100 * _arm_bright), int(40 * _arm_bright), int(200 * _arm_bright))
                if _prev:
                    pygame.draw.line(screen, _arm_col, _prev, (_ax, _ay), 1)
                _prev = (_ax, _ay)
        # Orbiting matter dots — small particles caught in the pull
        for _di in range(8):
            _d_angle = math.radians(_rot * 1.5 + _di * 45 + math.sin(_t * 0.003 + _di) * 15)
            _d_r = int(15 + _di * 5 + math.sin(_t * 0.004 + _di * 0.8) * 4)
            _dx = x + int(math.cos(_d_angle) * _d_r)
            _dy = y + int(math.sin(_d_angle) * _d_r)
            _d_bright = abs(math.sin(_t * 0.005 + _di)) * 0.7 + 0.3
            _d_col = (int(160 * _d_bright), int(100 * _d_bright), int(255 * _d_bright))
            _d_sz = 2 if _di < 4 else 1
            pygame.draw.circle(screen, _d_col, (_dx, _dy), _d_sz)
        # Event horizon ring — bright inner boundary
        _eh_pulse = abs(math.sin(_t * 0.006)) * 0.4 + 0.6
        _eh_col = (int(140 * _eh_pulse), int(70 * _eh_pulse), int(220 * _eh_pulse))
        pygame.draw.circle(screen, _eh_col, (x, y), 14, 2)
        # Accretion glow — filled ring between event horizon and core
        _ag_col = (int(80 * _eh_pulse), int(35 * _eh_pulse), int(150 * _eh_pulse))
        pygame.draw.circle(screen, _ag_col, (x, y), 12)
        # Core — color-shifting bright center
        _core_shift = math.sin(_t * 0.004)
        _core_r = int(120 + 60 * _core_shift)
        _core_g = int(50 + 30 * abs(_core_shift))
        _core_b = int(220 + 35 * _core_shift)
        pygame.draw.circle(screen, (min(255, _core_r), _core_g, min(255, _core_b)), (x, y), 6)
        pygame.draw.circle(screen, (200, 160, 255), (x, y), 3)
        # Outer boundary — faint circle showing pull range
        pygame.draw.circle(screen, (40, 18, 70), (x, y), _r, 1)


class NemesisEnemy:
    """Adaptive enemy that resists the player's most-used damage type (Nash Equilibrium)."""
    _base_sprite = None  # cached capital warship hull (shared across all instances)

    @staticmethod
    def _generate_sprite():
        """Generate a detailed hexagonal weapons platform sprite for the Nemesis."""
        sz = 160
        s = pygame.Surface((sz, sz), pygame.SRCALPHA)
        cx = cy = sz // 2
        r = sz * 0.44
        base = (180, 40, 60)
        _sh = lambda c, f: tuple(max(0, min(255, int(v * f))) for v in c[:3])
        _ad = lambda c, a: tuple(max(0, min(255, v + a)) for v in c[:3])
        _dk = _sh(base, 0.15)
        _dk2 = _sh(base, 0.3)
        _md = _sh(base, 0.5)
        _md2 = _sh(base, 0.65)
        _lt = _ad(base, 15)
        _hi = _ad(base, 45)

        # -- 6 outer armor segments (alternating shade) --
        for _i in range(6):
            _a1 = math.radians(60 * _i - 90)
            _a2 = math.radians(60 * (_i + 1) - 90)
            _ox1 = cx + int(math.cos(_a1) * r * 0.88)
            _oy1 = cy + int(math.sin(_a1) * r * 0.88)
            _ox2 = cx + int(math.cos(_a2) * r * 0.88)
            _oy2 = cy + int(math.sin(_a2) * r * 0.88)
            _ix1 = cx + int(math.cos(_a1) * r * 0.48)
            _iy1 = cy + int(math.sin(_a1) * r * 0.48)
            _ix2 = cx + int(math.cos(_a2) * r * 0.48)
            _iy2 = cy + int(math.sin(_a2) * r * 0.48)
            _fill = _md if _i % 2 == 0 else _md2
            pygame.draw.polygon(s, _fill,
                                [(_ox1, _oy1), (_ox2, _oy2), (_ix2, _iy2), (_ix1, _iy1)])
            pygame.draw.polygon(s, _dk,
                                [(_ox1, _oy1), (_ox2, _oy2), (_ix2, _iy2), (_ix1, _iy1)], 1)

        # -- 6 weapon turrets at hex vertices --
        for _i in range(6):
            _a = math.radians(60 * _i - 90)
            _tx = cx + int(math.cos(_a) * r * 0.82)
            _ty = cy + int(math.sin(_a) * r * 0.82)
            _tr = max(3, int(r * 0.08))
            pygame.draw.circle(s, _dk2, (_tx, _ty), _tr)
            pygame.draw.circle(s, _dk, (_tx, _ty), _tr, 1)
            _bx = cx + int(math.cos(_a) * r * 1.05)
            _by = cy + int(math.sin(_a) * r * 1.05)
            _bw = max(2, int(r * 0.04))
            pygame.draw.line(s, _lt, (_tx, _ty), (_bx, _by), _bw)
            pygame.draw.circle(s, _hi, (_bx, _by), max(1, int(r * 0.025)))

        # -- Inner hull hexagon --
        _inner_pts = []
        for _i in range(6):
            _a = math.radians(60 * _i - 90)
            _inner_pts.append((cx + int(math.cos(_a) * r * 0.44),
                               cy + int(math.sin(_a) * r * 0.44)))
        pygame.draw.polygon(s, base, _inner_pts)
        pygame.draw.polygon(s, _dk2, _inner_pts, 1)

        # -- Reactor housing ring (core drawn per-frame with adaptive color) --
        _rr = int(r * 0.22)
        pygame.draw.circle(s, _sh(base, 0.7), (cx, cy), _rr + 3)
        pygame.draw.circle(s, _dk, (cx, cy), _rr + 3, 1)
        pygame.draw.circle(s, _sh(base, 0.5), (cx, cy), _rr)
        pygame.draw.circle(s, _dk, (cx, cy), _rr, 1)

        # -- Radial panel seam lines --
        for _i in range(6):
            _a = math.radians(60 * _i - 90)
            pygame.draw.line(s, _dk2,
                            (cx + int(math.cos(_a) * r * 0.2),
                             cy + int(math.sin(_a) * r * 0.2)),
                            (cx + int(math.cos(_a) * r * 0.85),
                             cy + int(math.sin(_a) * r * 0.85)), 1)

        # -- Detail vents between weapon points --
        for _i in range(6):
            _a = math.radians(60 * _i + 30 - 90)
            _vx = cx + int(math.cos(_a) * r * 0.68)
            _vy = cy + int(math.sin(_a) * r * 0.68)
            _vw = max(2, int(r * 0.06))
            _vh = max(2, int(r * 0.04))
            pygame.draw.rect(s, _dk, (_vx - _vw, _vy - _vh, _vw * 2, _vh * 2))
            pygame.draw.rect(s, _dk2, (_vx - _vw, _vy - _vh, _vw * 2, _vh * 2), 1)

        # -- Engine glow points at segment midpoints --
        for _i in range(6):
            _a = math.radians(60 * _i + 30 - 90)
            _ex = cx + int(math.cos(_a) * r * 0.92)
            _ey = cy + int(math.sin(_a) * r * 0.92)
            pygame.draw.circle(s, (255, 130, 20), (_ex, _ey), max(2, int(r * 0.04)))
            pygame.draw.circle(s, (255, 200, 80), (_ex, _ey), max(1, int(r * 0.02)))

        return s

    def __init__(self, pos, diff_mult, wave, dmg_tracker):
        from settings import NEMESIS_CONFIG, WIDTH, HEIGHT, ENEMY_TYPES
        cfg = NEMESIS_CONFIG
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(random.uniform(-0.5, 0.5), random.uniform(0.3, 0.8))
        self.radius = 28
        self.diff_mult = diff_mult
        self.wave = wave
        self.color = cfg["color"]
        self.glow_color = cfg["color_glow"]
        # Generate capital warship sprite (once, shared)
        if NemesisEnemy._base_sprite is None:
            NemesisEnemy._base_sprite = NemesisEnemy._generate_sprite()
        base_hp = 30 * diff_mult * cfg["hp_mult"]
        if wave >= cfg["adapt_tier_3_wave"]:
            base_hp *= 2.0
        self.max_health = int(base_hp)
        self.health = self.max_health
        self.hit_timer = 0
        self.bob_timer = random.uniform(0, 6.28)
        self.destroyed = False
        self.shoot_timer = 60
        self.shoot_interval = 45
        self.armor = "UNARMORED"  # uses custom resistances via get_resistance()
        self.is_elite = False
        # Cached draw state
        self._glow_surf = None
        self._rot_cache_angle = None
        self._rot_sprite = None
        # Build resistance from damage tracker
        self._build_resistances(dmg_tracker, wave, cfg)

    def _build_resistances(self, dmg_tracker, wave, cfg):
        """Compute per-type damage multipliers from player's damage distribution."""
        sorted_types = sorted(dmg_tracker.keys(), key=lambda t: dmg_tracker[t], reverse=True)
        self.resistances = {}
        for t in ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"]:
            self.resistances[t] = 1.0
        # Tier 1 (wave 12-20): immune to top 1
        if len(sorted_types) >= 1 and dmg_tracker[sorted_types[0]] > 0:
            self.resistances[sorted_types[0]] = cfg["immune_mult"]
        # Tier 2 (wave 21-30): also resist 2nd
        if wave >= cfg["adapt_tier_2_wave"] and len(sorted_types) >= 2 and dmg_tracker[sorted_types[1]] > 0:
            self.resistances[sorted_types[1]] = cfg["resist_mult"]
        # Weak to least used
        if len(sorted_types) >= 1 and dmg_tracker[sorted_types[-1]] >= 0:
            self.resistances[sorted_types[-1]] = cfg["weak_mult"]
        # Store dominant type for visual
        self.dominant_type = sorted_types[0] if sorted_types and dmg_tracker[sorted_types[0]] > 0 else "KINETIC"

    def get_resistance(self, dmg_type):
        return self.resistances.get(dmg_type, 1.0)

    def update(self, player_pos, enemy_bullets):
        if self.destroyed:
            return
        self.hit_timer = max(0, self.hit_timer - 1)
        self.bob_timer += 0.04
        # Move toward player with orbiting behavior
        diff = player_pos - self.pos
        dist = diff.length()
        if dist > 200:
            self.vel += diff.normalize() * 0.08
        elif dist < 120:
            self.vel -= diff.normalize() * 0.06
        else:
            # Orbit
            perp = pygame.Vector2(-diff.y, diff.x).normalize() if dist > 0 else pygame.Vector2(1, 0)
            self.vel += perp * 0.05
        self.vel *= 0.96
        if self.vel.length() > 2.5:
            self.vel = self.vel.normalize() * 2.5
        self.pos += self.vel
        # Clamp to screen
        from settings import WIDTH, HEIGHT
        self.pos.x = max(self.radius, min(WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius, min(HEIGHT - self.radius, self.pos.y))
        # Shoot at player
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and dist < 400:
            d = diff.normalize() if dist > 0 else pygame.Vector2(0, 1)
            enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": d, "spd": 6, "life": 90, "color": self.glow_color})
            self.shoot_timer = self.shoot_interval
        if self.health <= 0:
            self.destroyed = True

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed:
            return
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        pulse = abs(math.sin(self.bob_timer * 1.5)) * 0.4 + 0.6
        # Outer glow ring (cached surface, quantized to 4px steps)
        _gr = int(self.radius * 1.8 * pulse)
        _glow_a = int(50 * pulse)
        _gr_q = max(4, (_gr // 4) * 4)
        if self._glow_surf is None or self._glow_surf.get_width() != _gr_q * 2:
            self._glow_surf = pygame.Surface((_gr_q * 2, _gr_q * 2), pygame.SRCALPHA)
        self._glow_surf.fill((0, 0, 0, 0))
        pygame.draw.circle(self._glow_surf, (*self.glow_color, _glow_a),
                          (_gr_q, _gr_q), _gr_q)
        screen.blit(self._glow_surf, (x - _gr_q, y - _gr_q))
        # Rotate cached capital warship sprite (slow rotation)
        _rot_angle = self.bob_timer * 15
        _rot_snap = round(_rot_angle / 5) * 5  # quantize to 5-degree steps
        if self._rot_cache_angle is None or self._rot_cache_angle != _rot_snap:
            self._rot_sprite = pygame.transform.rotate(
                NemesisEnemy._base_sprite, _rot_snap)
            self._rot_cache_angle = _rot_snap
        _rw, _rh = self._rot_sprite.get_size()
        _draw_s = self._rot_sprite
        if self.hit_timer > 0:
            _draw_s = _draw_s.copy()
            _draw_s.fill((200, 200, 200), special_flags=pygame.BLEND_RGB_ADD)
        screen.blit(_draw_s, (x - _rw // 2, y - _rh // 2))
        # Adaptive core: dominant resistance type color (drawn per-frame)
        from settings import KINETIC_COLOR, ENERGY_COLOR, EXPLOSIVE_COLOR, ELEMENTAL_COLOR
        _type_colors = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR,
                        "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}
        _core_col = _type_colors.get(self.dominant_type, (255, 255, 255))
        _cr = max(5, int(self.radius * 0.38))
        pygame.draw.circle(screen, _core_col, (x, y), _cr)
        _cc_hi = tuple(min(255, c + 80) for c in _core_col)
        pygame.draw.circle(screen, _cc_hi, (x, y), max(2, _cr - 2))
        pygame.draw.circle(screen, (255, 255, 255), (x, y), max(1, _cr - 3))
        # "NEMESIS" label
        _nf = NemesisEnemy._draw_font
        _ns = _nf.render("NEMESIS", True, self.glow_color)
        screen.blit(_ns, (x - _ns.get_width() // 2, y - self.radius - 20))
        # HP bar
        _bar_w = 50
        _bar_h = 4
        _hp_pct = max(0, self.health / self.max_health)
        _bx = x - _bar_w // 2
        _by = y + self.radius + 6
        pygame.draw.rect(screen, (30, 10, 10), (_bx, _by, _bar_w, _bar_h))
        pygame.draw.rect(screen, self.glow_color,
                        (_bx, _by, int(_bar_w * _hp_pct), _bar_h))


class BountyHunter:
    """Strong enemy spawned at low reputation. Drops great loot if defeated."""
    def __init__(self, pos, diff_mult, wave):
        from settings import REPUTATION_CONFIG
        cfg = REPUTATION_CONFIG
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(0.3, 0.6))
        self.radius = 24
        self.color = cfg["bounty_hunter_color"]
        base_hp = 40 * diff_mult * cfg["bounty_hunter_hp_mult"]
        self.max_health = int(base_hp)
        self.health = self.max_health
        self.hit_timer = 0
        self.bob_timer = random.uniform(0, 6.28)
        self.destroyed = False
        self.shoot_timer = 40
        self.shoot_interval = 35
        self.reward = cfg["bounty_hunter_reward"]
        self.armor = "UNARMORED"
        self.is_elite = False

    def update(self, player_pos, enemy_bullets):
        if self.destroyed:
            return
        self.hit_timer = max(0, self.hit_timer - 1)
        self.bob_timer += 0.05
        # Aggressive pursuit
        diff = player_pos - self.pos
        dist = diff.length()
        if dist > 60:
            self.vel += diff.normalize() * 0.12
        self.vel *= 0.95
        if self.vel.length() > 3.5:
            self.vel = self.vel.normalize() * 3.5
        self.pos += self.vel
        from settings import WIDTH, HEIGHT
        self.pos.x = max(self.radius, min(WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius, min(HEIGHT - self.radius, self.pos.y))
        # Shoot
        self.shoot_timer -= 1
        if self.shoot_timer <= 0 and dist < 350:
            d = diff.normalize() if dist > 0 else pygame.Vector2(0, 1)
            enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": d, "spd": 8, "life": 70, "color": (255, 100, 80)})
            self.shoot_timer = self.shoot_interval
        if self.health <= 0:
            self.destroyed = True

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed:
            return
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        body_col = (255, 255, 255) if self.hit_timer > 0 else self.color
        # Diamond shape
        r = self.radius
        pts = [(x, y - r), (x + r, y), (x, y + r), (x - r, y)]
        pygame.draw.polygon(screen, body_col, pts)
        pygame.draw.polygon(screen, (255, 200, 100), pts, 2)
        # Skull-like inner design
        pygame.draw.circle(screen, (40, 10, 10), (x - 5, y - 3), 4)
        pygame.draw.circle(screen, (40, 10, 10), (x + 5, y - 3), 4)
        pygame.draw.rect(screen, (40, 10, 10), (x - 4, y + 2, 8, 3))
        # Label
        _bf = BountyHunter._draw_font
        _bs = _bf.render("BOUNTY HUNTER", True, CLR_KEY_HINT)
        screen.blit(_bs, (x - _bs.get_width() // 2, y - self.radius - 16))
        # HP bar
        bar_w = 40; bar_h = 4
        hp_pct = max(0, self.health / self.max_health)
        bx, by = x - bar_w // 2, y + self.radius + 4
        pygame.draw.rect(screen, (30, 10, 10), (bx, by, bar_w, bar_h))
        pygame.draw.rect(screen, (255, 200, 100), (bx, by, int(bar_w * hp_pct), bar_h))


class MercenaryShip:
    """Mercenary that can cooperate or betray based on Prisoner's Dilemma mechanics."""
    def __init__(self, pos, mode="neutral"):
        from settings import MERC_ENCOUNTER
        cfg = MERC_ENCOUNTER
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0)
        self.radius = 20
        self.mode = mode  # "neutral", "ally", "hostile", "stealing"
        self.color = cfg["color"] if mode != "hostile" else cfg["color_hostile"]
        self.max_health = 25
        self.health = self.max_health
        self.hit_timer = 0
        self.bob_timer = random.uniform(0, 6.28)
        self.destroyed = False
        self.shoot_timer = 30
        self.shoot_interval = 25
        self.max_speed = 3.0
        self.lifetime = 0  # frames alive

    def update(self, player_pos, enemies, ally_bullets, enemy_bullets):
        if self.destroyed:
            return
        self.hit_timer = max(0, self.hit_timer - 1)
        self.bob_timer += 0.04
        self.lifetime += 1
        if self.mode == "ally":
            # Follow player and shoot enemies
            target = player_pos + pygame.Vector2(60, -40)
            diff = target - self.pos
            if diff.length() > 5:
                self.vel += diff.normalize() * 0.15
            self.vel *= 0.92
            if self.vel.length() > self.max_speed:
                self.vel = self.vel.normalize() * self.max_speed
            self.pos += self.vel
            self.shoot_timer -= 1
            if self.shoot_timer <= 0 and enemies:
                nearby = [e for e in enemies if hasattr(e, 'pos') and e.pos.distance_to(self.pos) < 350]
                if nearby:
                    target_e = min(nearby, key=lambda e: e.pos.distance_to(self.pos))
                    d = (target_e.pos - self.pos)
                    if d.length() > 0:
                        d = d.normalize()
                        ally_bullets.append({"pos": pygame.Vector2(self.pos), "dir": d, "spd": 10, "dmg": 2.0, "color": self.color, "life": 60})
                        self.shoot_timer = self.shoot_interval
        elif self.mode == "hostile":
            # Chase and shoot player
            diff = player_pos - self.pos
            dist = diff.length()
            if dist > 80:
                self.vel += diff.normalize() * 0.1
            self.vel *= 0.94
            if self.vel.length() > self.max_speed:
                self.vel = self.vel.normalize() * self.max_speed
            self.pos += self.vel
            self.shoot_timer -= 1
            if self.shoot_timer <= 0 and dist < 400:
                d = diff.normalize() if dist > 0 else pygame.Vector2(0, 1)
                enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": d, "spd": 7, "life": 80, "color": (255, 80, 80)})
                self.shoot_timer = self.shoot_interval
        elif self.mode == "neutral":
            # Hover in place with gentle drift
            self.vel *= 0.95
            self.pos += self.vel
        from settings import WIDTH, HEIGHT
        self.pos.x = max(self.radius, min(WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius, min(HEIGHT - self.radius, self.pos.y))
        if self.health <= 0:
            self.destroyed = True

    def draw(self, screen, sx=0, sy=0):
        if self.destroyed:
            return
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        body_col = (255, 255, 255) if self.hit_timer > 0 else self.color
        # Triangular ship shape
        r = self.radius
        pts = [(x, y - r), (x + int(r * 0.7), y + int(r * 0.6)), (x - int(r * 0.7), y + int(r * 0.6))]
        pygame.draw.polygon(screen, body_col, pts)
        border_col = (255, 200, 100) if self.mode == "hostile" else (100, 255, 200)
        pygame.draw.polygon(screen, border_col, pts, 2)
        # Mode indicator
        _mf = MercenaryShip._draw_font
        if self.mode == "ally":
            _ms = _mf.render("MERC ALLY", True, CLR_MERC_ALLY)
        elif self.mode == "hostile":
            _ms = _mf.render("HOSTILE MERC", True, CLR_MERC_HOSTILE)
        else:
            _ms = _mf.render("MERCENARY", True, CLR_MERC_NEUTRAL)
        screen.blit(_ms, (x - _ms.get_width() // 2, y - self.radius - 16))
        # HP bar
        bar_w = 36; bar_h = 4
        hp_pct = max(0, self.health / self.max_health)
        bx, by = x - bar_w // 2, y + self.radius + 4
        pygame.draw.rect(screen, (20, 20, 30), (bx, by, bar_w, bar_h))
        fill_col = (100, 255, 200) if self.mode != "hostile" else (255, 100, 80)
        pygame.draw.rect(screen, fill_col, (bx, by, int(bar_w * hp_pct), bar_h))


class WanderingTrader:
    """Merchant ship that crosses screen during explore. Fly near to open shop."""

    def __init__(self):
        _cfg = WANDERING_TRADER
        side = random.choice(["left", "right"])
        y = random.randint(120, HEIGHT - 120)
        if side == "left":
            self.pos = pygame.Vector2(-50, y)
            self.vel = pygame.Vector2(_cfg["speed"], random.uniform(-0.1, 0.1))
        else:
            self.pos = pygame.Vector2(WIDTH + 50, y)
            self.vel = pygame.Vector2(-_cfg["speed"], random.uniform(-0.1, 0.1))
        self.radius = 35
        self.life = _cfg["life"]
        self.activated = False
        self.shopped = False
        self.glow_timer = 0
        self.color = _cfg["color"]
        self.accent = _cfg["color_accent"]
        self._rotation = random.uniform(0, 360)
        self._rot_speed = random.uniform(-0.2, 0.2)

    def update(self):
        self.pos += self.vel
        self.life -= 1
        self.glow_timer += 1
        self._rotation += self._rot_speed

    def is_expired(self):
        return self.life <= 0 or self.pos.x < -100 or self.pos.x > WIDTH + 100 or self.pos.y < -100 or self.pos.y > HEIGHT + 100

    def draw(self, screen, sx=0, sy=0):
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        _t = pygame.time.get_ticks()
        _col = self.color
        _dk = tuple(max(0, c // 3) for c in _col)
        _mid = tuple(max(0, c // 2) for c in _col)
        _acc = self.accent
        # Hull body — wide merchant freighter shape
        _a = math.radians(self._rotation)
        _ca, _sa = math.cos(_a), math.sin(_a)
        def _rp(dx, dy):
            return (x + int(dx * _ca - dy * _sa), y + int(dx * _sa + dy * _ca))
        _hull = [_rp(32, -14), _rp(32, 14), _rp(12, 22), _rp(-27, 20),
                 _rp(-32, 12), _rp(-32, -12), _rp(-27, -20), _rp(12, -22)]
        pygame.draw.polygon(screen, _dk, _hull)
        # Hull panel lines — structural detail
        pygame.draw.line(screen, _mid, _rp(-15, -20), _rp(-15, 20), 1)
        pygame.draw.line(screen, _mid, _rp(0, -21), _rp(0, 21), 1)
        pygame.draw.line(screen, _mid, _rp(15, -18), _rp(15, 18), 1)
        # Hull border
        pygame.draw.polygon(screen, _col, _hull, 2)
        # Cockpit windshield — bright forward section
        _wind = [_rp(28, -6), _rp(32, -3), _rp(32, 3), _rp(28, 6)]
        _wind_glow = abs(math.sin(_t * 0.003)) * 0.3 + 0.7
        _wind_col = (int(150 * _wind_glow), int(255 * _wind_glow), int(220 * _wind_glow))
        pygame.draw.polygon(screen, _wind_col, _wind)
        # Cargo pod blocks — with color-coded contents
        _cargo_colors = [(180, 220, 255), (255, 180, 100), (100, 255, 180), (220, 150, 255)]
        for _ci, (_cpx, _cpy) in enumerate([(-12, -10), (-12, 10), (4, -8), (4, 8)]):
            _p = _rp(_cpx, _cpy)
            _cc = _cargo_colors[_ci % len(_cargo_colors)]
            _cc_dk = tuple(max(0, c // 3) for c in _cc)
            pygame.draw.rect(screen, _cc_dk, (_p[0] - 5, _p[1] - 4, 10, 8), 0)
            pygame.draw.rect(screen, _cc, (_p[0] - 5, _p[1] - 4, 10, 8), 1)
            # Tiny cargo status light
            _cargo_blink = int(_t * 0.005 + _ci * 1.5) % 3 == 0
            if _cargo_blink:
                pygame.draw.circle(screen, _cc, (_p[0], _p[1]), 1)
        # Antenna / radar dish on top
        _ant_base = _rp(18, -16)
        _ant_tip = _rp(22, -22)
        pygame.draw.line(screen, _col, _ant_base, _ant_tip, 1)
        _ant_blink = int(_t * 0.004) % 4 == 0
        pygame.draw.circle(screen, (255, 255, 200) if _ant_blink else _mid, _ant_tip, 2)
        # Running lights — sequential blink along hull edges
        _light_phase = int(_t * 0.006) % 5
        _light_positions = [_rp(30, 0), _rp(20, -18), _rp(-5, -20), _rp(-28, -16), _rp(-32, 0)]
        for _li, _lp in enumerate(_light_positions):
            _active = _li == _light_phase
            _lc = (200, 255, 220) if _active else (30, 50, 40)
            pygame.draw.circle(screen, _lc, _lp, 2 if _active else 1)
        # Bottom running lights (mirror)
        _light_positions_b = [_rp(30, 0), _rp(20, 18), _rp(-5, 20), _rp(-28, 16), _rp(-32, 0)]
        for _li, _lp in enumerate(_light_positions_b):
            _active = _li == (4 - _light_phase)
            _lc = (200, 255, 220) if _active else (30, 50, 40)
            pygame.draw.circle(screen, _lc, _lp, 2 if _active else 1)
        # Engine glow — with exhaust flicker
        for _eyi, _ey in enumerate([-8, -3, 3, 8]):
            _ep = _rp(-34, _ey)
            _flicker = abs(math.sin(_t * 0.015 + _eyi * 2.0)) * 0.4 + 0.6
            _eg_col = (int(60 * _flicker), int(220 * _flicker), int(180 * _flicker))
            pygame.draw.circle(screen, _eg_col, _ep, 3)
            # Exhaust trail particle dot
            _trail_dist = 4 + int(abs(math.sin(_t * 0.01 + _eyi)) * 6)
            _tp = _rp(-34 - _trail_dist, _ey + random.randint(-1, 1))
            _tp_a = max(0.1, 1.0 - _trail_dist / 12.0)
            _tp_col = (int(40 * _tp_a), int(160 * _tp_a), int(120 * _tp_a))
            pygame.draw.circle(screen, _tp_col, _tp, 1)
        # Shield shimmer — faint arc when not activated
        if not self.activated and not self.shopped:
            _sh_a = math.sin(_t * 0.003) * math.pi * 0.3
            _sh_start = -math.pi * 0.5 + _sh_a
            _sh_pts = []
            for _si in range(8):
                _sh_ang = _sh_start + _si * (math.pi / 7)
                _sh_r = self.radius + 6
                _sh_pts.append((x + int(math.cos(_sh_ang) * _sh_r), y + int(math.sin(_sh_ang) * _sh_r)))
            if len(_sh_pts) >= 2:
                _sh_bright = abs(math.sin(_t * 0.004)) * 0.3 + 0.1
                _sh_col = (int(_col[0] * _sh_bright), int(_col[1] * _sh_bright), int(_col[2] * _sh_bright))
                pygame.draw.lines(screen, _sh_col, False, _sh_pts, 1)
        # Proximity ring (pulsing double-ring when not yet activated)
        if not self.activated and not self.shopped:
            _pulse = abs(math.sin(self.glow_timer * 0.04)) * 0.6 + 0.4
            _ring_col = (int(_col[0] * _pulse * 0.6), int(_col[1] * _pulse * 0.6), int(_col[2] * _pulse * 0.6))
            _prox = WANDERING_TRADER["proximity_range"]
            pygame.draw.circle(screen, _ring_col, (x, y), _prox, 1)
            _ring_col2 = (int(_col[0] * _pulse * 0.3), int(_col[1] * _pulse * 0.3), int(_col[2] * _pulse * 0.3))
            pygame.draw.circle(screen, _ring_col2, (x, y), _prox - 6, 1)
        # "TRADE" label with credit icon hint
        if not self.activated and not self.shopped:
            _pulse_a = abs(math.sin(self.glow_timer * 0.06)) * 0.5 + 0.5
            _lbl_col = (int(_acc[0] * _pulse_a), int(_acc[1] * _pulse_a), int(_acc[2] * _pulse_a))
            _ts = WanderingTrader._draw_font.render("TRADE", True, _lbl_col)
            screen.blit(_ts, (x - _ts.get_width() // 2, y - self.radius - 20))
            # Small dollar sign hint
            _hint_a = abs(math.sin(self.glow_timer * 0.03)) * 0.4 + 0.3
            _hint_col = (int(255 * _hint_a), int(220 * _hint_a), int(80 * _hint_a))
            _hs = WanderingTrader._label_font.render("FLY CLOSE TO SHOP", True, _hint_col)
            screen.blit(_hs, (x - _hs.get_width() // 2, y + self.radius + 8))
        elif self.shopped:
            _ts = WanderingTrader._label_font.render("FAIR WINDS", True, (80, 160, 120))
            screen.blit(_ts, (x - _ts.get_width() // 2, y - self.radius - 16))


class LoreBeacon:
    """Floating beacon with lore text. Collect for world-building + small credit bonus."""

    def __init__(self, pos):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(-0.15, 0.4))
        self.radius = 12
        self.life = 900
        self.bob_timer = random.uniform(0, 6.28)
        self.collected = False
        self.color = (100, 180, 255)

    def update(self):
        self.life -= 1
        self.bob_timer += 0.05
        self.pos += self.vel
        self.vel *= 0.996

    def is_expired(self):
        return self.life <= 0 or self.pos.x < -50 or self.pos.x > WIDTH + 50 or self.pos.y > HEIGHT + 50

    def draw(self, screen, sx=0, sy=0):
        _bob = math.sin(self.bob_timer) * 4
        x, y = int(self.pos.x + sx), int(self.pos.y + _bob + sy)
        _t = pygame.time.get_ticks()
        _pulse = abs(math.sin(self.bob_timer * 1.5)) * 0.5 + 0.5
        _col = self.color
        # Energy pillar — vertical beam above and below
        _pillar_h = int(18 + 6 * _pulse)
        _pillar_a = _pulse * 0.4 + 0.1
        _pillar_col = (int(_col[0] * _pillar_a), int(_col[1] * _pillar_a), int(_col[2] * _pillar_a))
        pygame.draw.line(screen, _pillar_col, (x, y - _pillar_h), (x, y + _pillar_h), 1)
        _pillar_col2 = (int(_col[0] * _pillar_a * 0.5), int(_col[1] * _pillar_a * 0.5), int(_col[2] * _pillar_a * 0.5))
        pygame.draw.line(screen, _pillar_col2, (x - 2, y - _pillar_h + 4), (x - 2, y + _pillar_h - 4), 1)
        pygame.draw.line(screen, _pillar_col2, (x + 2, y - _pillar_h + 4), (x + 2, y + _pillar_h - 4), 1)
        # Orbiting data fragments — 5 small dots circling at different speeds/radii
        for _di in range(5):
            _d_spd = 0.8 + _di * 0.3
            _d_r = 14 + _di * 4
            _d_ang = self.bob_timer * _d_spd + _di * (6.28 / 5)
            _dx = x + int(math.cos(_d_ang) * _d_r)
            _dy = y + int(math.sin(_d_ang) * (_d_r * 0.4))  # elliptical orbit
            _d_bright = abs(math.sin(_d_ang * 2)) * 0.6 + 0.4
            _d_col = (int(_col[0] * _d_bright), int(_col[1] * _d_bright), int(_col[2] * _d_bright))
            pygame.draw.circle(screen, _d_col, (_dx, _dy), 1)
            # Tiny trail behind each dot
            _dx2 = x + int(math.cos(_d_ang - 0.3) * _d_r)
            _dy2 = y + int(math.sin(_d_ang - 0.3) * (_d_r * 0.4))
            _trail_col = (int(_col[0] * _d_bright * 0.3), int(_col[1] * _d_bright * 0.3), int(_col[2] * _d_bright * 0.3))
            pygame.draw.line(screen, _trail_col, (_dx, _dy), (_dx2, _dy2), 1)
        # Concentric hexagonal rings — holographic effect
        for _hi in range(2):
            _hex_r = int(11 + _hi * 7 + _pulse * 3)
            _hex_rot = self.bob_timer * (15 + _hi * 10)
            _hex_a = (0.5 - _hi * 0.15) * _pulse
            _hex_col = (int(_col[0] * _hex_a), int(_col[1] * _hex_a), int(_col[2] * _hex_a))
            _hex_pts = []
            for _hv in range(6):
                _ha = math.radians(_hex_rot + _hv * 60)
                _hex_pts.append((x + int(math.cos(_ha) * _hex_r), y + int(math.sin(_ha) * _hex_r)))
            pygame.draw.polygon(screen, _hex_col, _hex_pts, 1)
        # Outer glow ring — soft pulsing circle
        _glow_r = int(18 * _pulse)
        _glow_col = (int(_col[0] * 0.2 * _pulse), int(_col[1] * 0.2 * _pulse), int(_col[2] * 0.2 * _pulse))
        pygame.draw.circle(screen, _glow_col, (x, y), _glow_r)
        # Crystal body — elongated diamond with facets
        _dr = int(9 + 3 * _pulse)
        _dw = int(_dr * 0.55)
        _pts = [(x, y - _dr), (x + _dw, y - 2), (x + _dw - 1, y + 2), (x, y + _dr),
                (x - _dw + 1, y + 2), (x - _dw, y - 2)]
        pygame.draw.polygon(screen, _col, _pts)
        # Crystal facet lines — inner structure
        _facet_a = _pulse * 0.5 + 0.3
        _facet_col = (min(255, int(_col[0] + 80 * _facet_a)), min(255, int(_col[1] + 60 * _facet_a)), 255)
        pygame.draw.line(screen, _facet_col, (x, y - _dr), (x + _dw - 1, y + 2), 1)
        pygame.draw.line(screen, _facet_col, (x, y - _dr), (x - _dw + 1, y + 2), 1)
        pygame.draw.line(screen, _facet_col, (x, y + _dr), (x + _dw, y - 2), 1)
        pygame.draw.line(screen, _facet_col, (x, y + _dr), (x - _dw, y - 2), 1)
        # Crystal border — bright edge
        pygame.draw.polygon(screen, (200, 230, 255), _pts, 1)
        # Inner bright core — white-hot center
        pygame.draw.circle(screen, (230, 245, 255), (x, y), 3)
        pygame.draw.circle(screen, (255, 255, 255), (x, y), 1)
        # Scan line — sweeping vertical line through the crystal
        _scan_y = y - _dr + int((self.bob_timer * 12) % (_dr * 2))
        if y - _dr <= _scan_y <= y + _dr:
            _scan_a = abs(math.sin(self.bob_timer * 3)) * 0.4 + 0.2
            _scan_col = (int(200 * _scan_a), int(240 * _scan_a), int(255 * _scan_a))
            _scan_hw = int(_dw * (1.0 - abs(_scan_y - y) / max(_dr, 1)) * 0.8)
            if _scan_hw > 0:
                pygame.draw.line(screen, _scan_col, (x - _scan_hw, _scan_y), (x + _scan_hw, _scan_y), 1)
        # "LORE" label — holographic style with bracket decoration
        _lbl_a = abs(math.sin(self.bob_timer * 0.8)) * 0.6 + 0.4
        _lbl_col = (int(_col[0] * _lbl_a), int(_col[1] * _lbl_a), int(_col[2] * _lbl_a))
        _ts = LoreBeacon._draw_font.render("LORE", True, _lbl_col)
        _lx = x - _ts.get_width() // 2
        _ly = y - self.radius - 18
        screen.blit(_ts, (_lx, _ly))
        # Small bracket decorations around label
        _bw = _ts.get_width() + 8
        _bh = _ts.get_height() + 4
        _bx, _by = _lx - 4, _ly - 2
        _brk_col = (int(_col[0] * _lbl_a * 0.5), int(_col[1] * _lbl_a * 0.5), int(_col[2] * _lbl_a * 0.5))
        pygame.draw.line(screen, _brk_col, (_bx, _by), (_bx + 4, _by), 1)
        pygame.draw.line(screen, _brk_col, (_bx, _by), (_bx, _by + 4), 1)
        pygame.draw.line(screen, _brk_col, (_bx + _bw, _by), (_bx + _bw - 4, _by), 1)
        pygame.draw.line(screen, _brk_col, (_bx + _bw, _by), (_bx + _bw, _by + 4), 1)
        pygame.draw.line(screen, _brk_col, (_bx, _by + _bh), (_bx + 4, _by + _bh), 1)
        pygame.draw.line(screen, _brk_col, (_bx, _by + _bh), (_bx, _by + _bh - 4), 1)
        pygame.draw.line(screen, _brk_col, (_bx + _bw, _by + _bh), (_bx + _bw - 4, _by + _bh), 1)
        pygame.draw.line(screen, _brk_col, (_bx + _bw, _by + _bh), (_bx + _bw, _by + _bh - 4), 1)


class WeaponModPickup:
    """Floating pickup that grants a temporary weapon modifier."""
    def __init__(self, pos, mod_key, mod_data):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0.3)
        self.mod_key = mod_key
        self.mod_data = mod_data
        self.color = mod_data["color"]
        self.radius = 18
        self.life = 600
        self.collected = False
        self.bob_timer = 0.0
    def update(self):
        self.life -= 1
        self.bob_timer += 0.08
        self.pos += self.vel
    def is_expired(self):
        return self.life <= 0 or self.collected or self.pos.y > 740
    def draw(self, screen, sx=0, sy=0):
        _x = int(self.pos.x + sx)
        _y = int(self.pos.y + sy + math.sin(self.bob_timer) * 4)
        _pulse = 0.7 + 0.3 * abs(math.sin(self.bob_timer * 1.5))
        _r = int(self.radius * _pulse)
        # Hexagon shape
        _pts = []
        for i in range(6):
            _a = math.radians(60 * i - 30)
            _pts.append((_x + int(_r * math.cos(_a)), _y + int(_r * math.sin(_a))))
        _fill = (self.color[0] // 4, self.color[1] // 4, self.color[2] // 4)
        pygame.draw.polygon(screen, _fill, _pts)
        pygame.draw.polygon(screen, self.color, _pts, 2)
        # Icon letter
        _icon_s = WeaponModPickup._draw_font.render(self.mod_data["icon"], True, self.color)
        screen.blit(_icon_s, (_x - _icon_s.get_width() // 2, _y - _icon_s.get_height() // 2))
        # Glow ring
        _glow_col = (self.color[0] // 2, self.color[1] // 2, self.color[2] // 2)
        pygame.draw.circle(screen, _glow_col, (_x, _y), _r + 4, 1)


def _init_entity_fonts():
    """Cache all entity fonts. Call after pygame.init(), not at import time."""
    Enemy._pm_font = get_font(13)
    Enemy._bounty_font = get_font(18)       # matches FONT.BODY_XS (mono 18)
    Boss._boss_font = get_font(17)
    AllyShip._draw_font = get_font(12)
    CargoShip._draw_font = get_font(13)
    CivilianPod._draw_font = get_font(11)
    ConvoyShip._draw_font = get_font(12)
    Pickup._draw_font = get_font(15)
    Derelict._draw_font = get_font(10, bold=False)
    NemesisEnemy._draw_font = get_font(15)
    BountyHunter._draw_font = get_font(15)
    MercenaryShip._draw_font = get_font(15)
    WanderingTrader._draw_font = get_font(13, bold=True)
    WanderingTrader._label_font = get_font(10, bold=False)
    LoreBeacon._draw_font = get_font(11, bold=True)
    WeaponModPickup._draw_font = get_font(20)  # matches FONT.BODY_SM (mono 20)
