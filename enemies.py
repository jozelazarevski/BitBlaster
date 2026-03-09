import pygame
import math
import random
from settings import *
from sprites import get_sprite
from fonts import get_font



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
        wave_boost = 1 + min(wave * 0.08, 1.5)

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

    def update(self, player_pos, enemy_bullets, dynamic_tension=1.0, all_enemies=None, player_bullets=None, wave=1, fire_rate_mult=1.0):
        if self.hit_timer > 0: self.hit_timer -= 1
        if self.stun_timer > 0:
            self.stun_timer -= 1
            return  # stunned enemies don't act
        self.phase_timer += 1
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
                        _pb_dir = pb.get("dir", pygame.Vector2(0, 1))
                        _perp = pygame.Vector2(-_pb_dir.y, _pb_dir.x) * self._flank_side
                        self._dodge_dir = _perp.normalize() if _perp.length() > 0 else pygame.Vector2(1, 0)
                        self._dodge_timer = 20
                        self._dodge_cooldown = 60
                        break
        if self._dodge_timer > 0:
            self._dodge_timer -= 1
            self.pos += self._dodge_dir * self.max_speed * 1.5 * dynamic_tension
            self.pos.x = max(20, min(WIDTH - 20, self.pos.x))
            self.pos.y = max(20, min(HEIGHT - 20, self.pos.y))
        # Escalation: teleport affix
        if self.elite_affix == "teleport" and self._affix_teleport_cd <= 0:
            self._affix_teleport_cd = 240
            self.pos = pygame.Vector2(random.randint(100, WIDTH - 100), random.randint(50, HEIGHT // 2))

        dir_to_player = player_pos - self.pos
        dist = dir_to_player.length()
        target_dir = pygame.Vector2(dir_to_player) if dist > 0 else pygame.Vector2(0, 1)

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
                _strafe_period = max(10, int(40 / max(0.01, fire_rate_mult)))
                if self.can_shoot and self.phase_timer % _strafe_period == _strafe_period // 2 and dist < 400 and dist > 0:
                    shoot_dir = dir_to_player.normalize()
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
            self.shoot_timer += 1 * dynamic_tension * fire_rate_mult
            fire_rate = 70 if self.tier >= 3 else 90
            if self.can_shoot and self.shoot_timer > fire_rate:
                shoot_dir = dir_to_player.normalize() if dist > 0 else pygame.Vector2(0, 1)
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
            _orbit_fr = max(10, int((80 if self.tier >= 4 else (100 if self.tier >= 3 else 120)) / max(0.01, fire_rate_mult)))
            if self.can_shoot and self.phase_timer % _orbit_fr == _orbit_fr // 2 and dist < 400 and dist > 0:
                shoot_dir = dir_to_player.normalize()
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
                    shoot_dir = (player_pos - self.pos)
                    if shoot_dir.length() > 0:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.normalize(), "spd": 6 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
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
            _tank_fr = max(10, int((60 if self.tier >= 5 else (80 if self.tier >= 4 else 100)) / max(0.01, fire_rate_mult)))
            if self.can_shoot and self.phase_timer % _tank_fr == _tank_fr // 2 and dist < 400 and dist > 0:
                shoot_dir = dir_to_player.normalize()
                if self.radius >= 35:  # big tanks get spread
                    for spread in [-15, -5, 5, 15]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(spread), "spd": 4 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})
                else:
                    for spread in [-8, 0, 8]:
                        enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": shoot_dir.rotate(spread), "spd": 4 * dynamic_tension, "_owner": self, "color": self._bullet_color, "trail_len": self._bullet_trail, "bsize": self._bullet_size, "bwidth": self._bullet_width})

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
        if self.vel.length() > self.max_speed * dynamic_tension:
            self.vel.scale_to_length(self.max_speed * dynamic_tension)
        self.pos += self.vel

        if self.pos.y > 20:
            if self.pos.x < 15 or self.pos.x > WIDTH-15: self.vel.x *= -0.5
            if self.pos.y < 15 or self.pos.y > HEIGHT-15: self.vel.y *= -0.5
            self.pos.x = max(15, min(WIDTH-15, self.pos.x))
            self.pos.y = max(15, min(HEIGHT-15, self.pos.y))

    def draw(self, screen, sx=0, sy=0):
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
            if not hasattr(self, '_pm_font'):
                self._pm_font = get_font(13)
            _pm_name = ENEMY_TYPES.get(self.type, {}).get("name", "PIRATE")
            _pm_name_surf = self._pm_font.render(_pm_name.upper(), True, (255, 180, 120))
            screen.blit(_pm_name_surf, (_px - _pm_name_surf.get_width() // 2, _pm_by - 14))
            # Armor state indicator
            if self.armor == "SHIELDED":
                _sh_txt = self._pm_font.render("SHIELDED", True, (100, 180, 255))
                screen.blit(_sh_txt, (_px - _sh_txt.get_width() // 2, _pm_by + 8))
            elif self.armor == "ARMORED":
                _ar_txt = self._pm_font.render("ARMORED", True, (255, 150, 50))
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
            if not hasattr(self, '_sprite_cache_key') or self._sprite_cache_key != _cache_key:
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

        # Engine flame — realistic multi-layer exhaust plumes per nozzle
        _eng_cfg = BEHAVIOR_ENGINE_POS.get(self.behavior)
        if _eng_cfg:
            _ticks = pygame.time.get_ticks()
            # Thrust intensity: 0.2 idle … 1.0 full speed
            _thrust = max(0.2, min(1.0, self.vel.length() / max(self.max_speed, 0.1)))
            _flame_base = _eng_cfg["flame_len"] * self.radius * _thrust
            _eng_r = max(2, int(self.radius * _eng_cfg["size"]))
            # Ship's rear direction (opposite of facing direction)
            _ang_r = math.radians(self.angle)
            _rear_dx = -math.cos(_ang_r)
            _rear_dy = -math.sin(_ang_r)
            # Perpendicular for lateral flicker
            _perp_dx = -_rear_dy
            _perp_dy = _rear_dx
            for _ei, (_elat, _eaft) in enumerate(_eng_cfg["pos"]):
                # Engine nozzle position (world coords, rotated with ship)
                _noz = rp(-_eaft * self.radius, _elat * self.radius)
                _nx, _ny = _noz[0], _noz[1]
                # Per-engine flicker offset (each engine flickers independently)
                _flk = math.sin(_ticks * ENGINE_FLAME_FLICKER_SPEED + _ei * 2.1)
                _flk2 = math.sin(_ticks * ENGINE_FLAME_FLICKER_SPEED * 1.7 + _ei * 3.4)
                _flame_len = _flame_base * (1.0 + _flk * ENGINE_FLAME_FLICKER_AMP)
                _lat_wobble = _flk2 * _eng_r * 0.3 * _thrust
                # Draw flame layers from outermost (dim tip) to innermost (white core)
                # Layer 4: dim red tip (longest)
                _tip_len = _flame_len * 1.2
                _tip_w = max(1, int(_eng_r * 0.5))
                _tip_x = int(_nx + _rear_dx * _tip_len + _perp_dx * _lat_wobble)
                _tip_y = int(_ny + _rear_dy * _tip_len + _perp_dy * _lat_wobble)
                pygame.draw.line(screen, ENGINE_FLAME_TIP,
                                (int(_nx), int(_ny)), (_tip_x, _tip_y), _tip_w)
                # Layer 3: orange outer flame
                _out_len = _flame_len * 0.85
                _out_w = max(1, int(_eng_r * 0.8))
                _out_x = int(_nx + _rear_dx * _out_len + _perp_dx * _lat_wobble * 0.6)
                _out_y = int(_ny + _rear_dy * _out_len + _perp_dy * _lat_wobble * 0.6)
                pygame.draw.line(screen, ENGINE_FLAME_OUTER,
                                (int(_nx), int(_ny)), (_out_x, _out_y), _out_w)
                # Layer 2: yellow mid flame
                _mid_len = _flame_len * 0.55
                _mid_w = max(1, int(_eng_r * 1.0))
                _mid_x = int(_nx + _rear_dx * _mid_len)
                _mid_y = int(_ny + _rear_dy * _mid_len)
                pygame.draw.line(screen, ENGINE_FLAME_MID,
                                (int(_nx), int(_ny)), (_mid_x, _mid_y), _mid_w)
                # Layer 1: white-hot core (shortest, brightest)
                _core_len = _flame_len * 0.3
                _core_w = max(1, int(_eng_r * 0.7))
                _core_x = int(_nx + _rear_dx * _core_len)
                _core_y = int(_ny + _rear_dy * _core_len)
                pygame.draw.line(screen, ENGINE_FLAME_CORE,
                                (int(_nx), int(_ny)), (_core_x, _core_y), _core_w)
                # Nozzle glow dot at base
                _glow_r = max(1, int(_eng_r * 0.6 * _thrust))
                pygame.draw.circle(screen, ENGINE_FLAME_CORE,
                                  (int(_nx), int(_ny)), _glow_r)
        else:
            # Fallback for unknown behaviors: simple glow
            _eng_i = max(0.3, min(1.0, self.vel.length() / max(self.max_speed, 0.1)))
            _eng_col = (255, int(100 * _eng_i), 0)
            _eng_sz = int(2 + _eng_i * 3)
            _eng_pos = rp(-self.radius * 0.9, 0)
            pygame.draw.circle(screen, _eng_col, (int(_eng_pos[0]), int(_eng_pos[1])), _eng_sz)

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

    def update(self, player_pos, enemy_bullets, dynamic_tension=1.0):
        if self.stun_timer > 0:
            self.stun_timer -= 1
            if self.hit_timer > 0: self.hit_timer -= 1
            return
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
                self._phase_pause = 120  # 2s recovery window — boss stops firing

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
        if move_dir.length() > 5 and not hasattr(self, '_charge_timer'):
            move_spd = 1.5 if self.phase >= 3 else 1.0
            if self.enraged: move_spd *= self.boss_type.get("enrage_speed", 1.5)
            self.pos += move_dir.normalize() * move_spd * dynamic_tension

        # Overlord cycles armor each phase (phase 1 only; phase 2+ uses faster cycling in _boss_special)
        if self.boss_name == "Overlord" and self.phase == 1:
            armors = ["SHIELDED", "ARMORED", "UNARMORED"]
            self.armor = armors[(self.phase - 1) % 3]

        dist = (player_pos - self.pos).length()
        base_dir = (player_pos - self.pos).normalize() if dist > 0 else pygame.Vector2(0, 1)

        fire_mult = self.boss_type.get("enrage_fire", 2.0) if self.enraged else 1.0
        _dt_fm = max(0.01, dynamic_tension * fire_mult)

        # Phase pause: boss stops firing during phase transition recovery
        if getattr(self, '_phase_pause', 0) > 0:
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
            # Shield pulse: expanding ring of bullets every 180 frames
            if t % 180 == 0:
                for i in range(12):
                    a = i * (math.pi * 2 / 12)
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(a), math.sin(a)), "spd": 3.5 * dt})
            # Phase 3+: brief invulnerability window (all damage blocked for 60 out of every 300 frames)
            if self.phase >= 3 and t % 300 < 60:
                self._shield_invuln = True
            else:
                self._shield_invuln = False

        elif self.boss_name == "Ironclad" and self.phase >= 2:
            # Charge toward player: lunge every 240 frames
            if t % 240 == 0 and not hasattr(self, '_charge_target'):
                self._charge_target = pygame.Vector2(player_pos)
                self._charge_timer = 30
            if hasattr(self, '_charge_timer') and self._charge_timer > 0:
                self._charge_timer -= 1
                _cd = self._charge_target - self.pos
                if _cd.length() > 5:
                    self.pos += _cd.normalize() * 5 * dt
                # Leave damaging trail bullets
                if self._charge_timer % 5 == 0:
                    enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(0, 0), "spd": 0, "life": 90})
                if self._charge_timer <= 0:
                    del self._charge_target; del self._charge_timer
                    # Phase 3+: slam shockwave on arrival
                    if self.phase >= 3:
                        for i in range(16):
                            a = i * (math.pi * 2 / 16)
                            enemy_bullets.append({"pos": pygame.Vector2(self.pos), "dir": pygame.Vector2(math.cos(a), math.sin(a)), "spd": 5 * dt})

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

    _boss_font = None

    def draw(self, screen, sx=0, sy=0):
        if sx or sy:
            self.pos.x += sx; self.pos.y += sy
        sprite = get_sprite("boss", self.boss_name)
        if sprite:
            # Scale boss sprite 1/3 larger for visibility (cache scaled version)
            if not hasattr(self, '_scaled_boss_sprite'):
                _bsw, _bsh = sprite.get_width(), sprite.get_height()
                self._scaled_boss_sprite = pygame.transform.smoothscale(sprite, (int(_bsw * 1.33), int(_bsh * 1.33)))
            sprite = self._scaled_boss_sprite
            bx = int(self.pos.x) - sprite.get_width()//2
            by = int(self.pos.y) - sprite.get_height()//2
            if self.hit_timer > 0:
                screen.blit(sprite, (bx, by))
                # Additive white flash directly on screen (no copy + surfarray)
                white_s = sprite.copy()
                white_s.fill((200, 200, 200), special_flags=pygame.BLEND_RGB_ADD)
                screen.blit(white_s, (bx, by), special_flags=pygame.BLEND_RGB_ADD)
            else:
                screen.blit(sprite, (bx, by))
            core_color = (255, 50, 50) if self.phase >= 3 else ((255, 255, 50) if self.phase == 2 else None)
            if core_color:
                pygame.draw.circle(screen, core_color, (int(self.pos.x), int(self.pos.y)), 8)
                pygame.draw.circle(screen, (255,255,255), (int(self.pos.x), int(self.pos.y)), 4, 1)
        else:
            color = (255,255,255) if self.hit_timer > 0 else self.color
            pts = [(self.pos.x - 30, self.pos.y - 60), (self.pos.x + 30, self.pos.y - 60),
                   (self.pos.x + 60, self.pos.y), (self.pos.x + 30, self.pos.y + 60),
                   (self.pos.x - 30, self.pos.y + 60), (self.pos.x - 60, self.pos.y)]
            pygame.draw.polygon(screen, color, pts)
            core_color = (255, 50, 50) if self.phase >= 3 else ((255, 255, 50) if self.phase == 2 else self.color)
            pygame.draw.circle(screen, core_color, (int(self.pos.x), int(self.pos.y)), 15)

        # Phase pause visual — boss flashes white during recovery window
        if getattr(self, '_phase_pause', 0) > 0:
            _pp_pulse = abs(math.sin(pygame.time.get_ticks() * 0.02))
            pygame.draw.circle(screen, (int(255 * _pp_pulse), int(255 * _pp_pulse), int(255 * _pp_pulse)),
                (int(self.pos.x), int(self.pos.y)), self.radius + 10, 3)

        # Enrage visual
        if self.enraged:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.01))
            pygame.draw.circle(screen, (int(255*pulse), int(50*pulse), 0),
                (int(self.pos.x), int(self.pos.y)), self.radius + 15, 3)

        # Phase 4 visual - intense glow
        if self.phase >= 4:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.015))
            pygame.draw.circle(screen, (int(255*pulse), 0, int(100*pulse)),
                (int(self.pos.x), int(self.pos.y)), self.radius + 20, 2)

        armor_colors = {"SHIELDED": SHIELD_COLOR, "ARMORED": EXPLOSIVE_COLOR, "SWARM": ELEMENTAL_COLOR, "UNARMORED": (80,80,80)}
        ring_col = armor_colors.get(self.armor, (80,80,80))
        pygame.draw.circle(screen, ring_col, (int(self.pos.x), int(self.pos.y)), self.radius + 5, 2)

        # Boss HP bar at top - wider for bigger bosses
        bar_w = 500
        pygame.draw.rect(screen, (50, 0, 0), (WIDTH//2 - bar_w//2, 35, bar_w, 18))
        hp_pct = self.health / self.max_health
        bar_col = (255, 50, 50) if hp_pct < 0.2 else self.color
        pygame.draw.rect(screen, bar_col, (WIDTH//2 - bar_w//2, 35, int(bar_w * hp_pct), 18))
        pygame.draw.rect(screen, (200,200,200), (WIDTH//2 - bar_w//2, 35, bar_w, 18), 1)
        # Phase markers on HP bar
        for phase_pct in [0.6, 0.3, 0.15]:
            marker_x = WIDTH//2 - bar_w//2 + int(bar_w * phase_pct)
            pygame.draw.line(screen, (255, 255, 255), (marker_x, 35), (marker_x, 53), 1)

        if Boss._boss_font is None:
            Boss._boss_font = get_font(17)
        font = Boss._boss_font
        max_txt_w = bar_w - 20
        phase_txt = f"PHASE {self.phase}" + (" - ENRAGED!" if self.enraged else "")
        full_name = f"{self.boss_name} - {self.boss_type['desc']} [{phase_txt}]"
        name_s = font.render(full_name, True, (255,255,255))
        if name_s.get_width() > max_txt_w:
            full_name = f"{self.boss_name} [{phase_txt}]"
            name_s = font.render(full_name, True, (255,255,255))
        screen.blit(name_s, (WIDTH//2 - name_s.get_width()//2, 20))
        # Find weakness: highest multiplier damage type for this armor
        _armor_res = ENEMY_RESISTANCES.get(self.armor, {})
        _weak_type = max(_armor_res, key=_armor_res.get) if _armor_res else None
        _weak_colors = {"KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR, "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR}
        _weak_txt = f"  Weak to: {_weak_type}" if _weak_type and _armor_res.get(_weak_type, 1.0) > 1.0 else ""
        hp_txt = f"[{self.armor}]  HP: {int(self.health)}/{self.max_health}{_weak_txt}"
        armor_txt = font.render(hp_txt, True, ring_col)
        if armor_txt.get_width() > max_txt_w:
            hp_txt = f"[{self.armor}] {int(self.health)}/{self.max_health}"
            armor_txt = font.render(hp_txt, True, ring_col)
        screen.blit(armor_txt, (WIDTH//2 - armor_txt.get_width()//2, 56))
        # Weakness hint below HP bar in weakness color
        if _weak_type and _armor_res.get(_weak_type, 1.0) > 1.0:
            _wc = _weak_colors.get(_weak_type, (255, 255, 255))
            _wk_s = font.render(f"Weak to: {_weak_type} ({_armor_res[_weak_type]:.0f}x)", True, _wc)
            if _wk_s.get_width() <= max_txt_w:
                screen.blit(_wk_s, (WIDTH//2 - _wk_s.get_width()//2, 70))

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
    _draw_font = None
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
        if AllyShip._draw_font is None:
            AllyShip._draw_font = get_font(12)
        f = AllyShip._draw_font
        label = "TRANSPORT" if self.ally_type == "transport" else "ALLY"
        ls = f.render(label, True, self.color)
        screen.blit(ls, (x - ls.get_width() // 2, y - r - 22))


class CargoShip:
    """Large slow cargo ship crossing the screen. Protect it for loot."""
    _draw_font = None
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
        if CargoShip._draw_font is None:
            CargoShip._draw_font = get_font(13)
        f = CargoShip._draw_font
        ls = f.render("CARGO", True, col)
        screen.blit(ls, (x - ls.get_width() // 2, y - r // 2 - 32))


class CivilianPod:
    """Fragile escape pod crossing the screen. Protect as many as possible."""
    _draw_font = None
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
        if CivilianPod._draw_font is None:
            CivilianPod._draw_font = get_font(11)
        f = CivilianPod._draw_font
        ls = f.render("SOS", True, (255, 100, 100))
        screen.blit(ls, (x - ls.get_width() // 2, y - 16))


class ConvoyShip:
    """Enemy convoy target - destroy it to raid cargo."""
    _draw_font = None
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
        if ConvoyShip._draw_font is None:
            ConvoyShip._draw_font = get_font(12)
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
            if not hasattr(self, '_hit_flash_surf') or self._hit_flash_surf.get_size() != _hsz:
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
    _draw_font = None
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
            if Pickup._draw_font is None:
                Pickup._draw_font = get_font(15)
            font = Pickup._draw_font
            txt = font.render(info["symbol"], True, (0, 0, 0))
            screen.blit(txt, (x - txt.get_width()//2, y - txt.get_height()//2))


class Derelict:
    _draw_font = None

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
            if Derelict._draw_font is None:
                Derelict._draw_font = get_font(10, bold=False)
            font = Derelict._draw_font
            txt = font.render("SALVAGE", True, (255, 200, 50))
            screen.blit(txt, (x - txt.get_width()//2, y - self.radius - 15))


class SpaceMine:
    def __init__(self, pos=None):
        if pos:
            self.pos = pygame.Vector2(pos)
        else:
            self.pos = pygame.Vector2(random.randint(50, WIDTH-50), random.randint(-60, -20))
        self.vel = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(0.2, 0.6))
        self.radius = 12
        self.armed_timer = 0
        self.armed = False
        self.life = 900

    def update(self):
        self.pos += self.vel
        self.vel *= 0.995
        self.armed_timer += 1
        if self.armed_timer > 60: self.armed = True
        self.life -= 1

    def is_offscreen(self):
        return self.pos.x < -60 or self.pos.x > WIDTH+60 or self.pos.y > HEIGHT+60

    def draw(self, screen, sx=0, sy=0):
        x, y = int(self.pos.x + sx), int(self.pos.y + sy)
        pulse = abs(math.sin(pygame.time.get_ticks() * 0.008)) if self.armed else 0.3
        col = (int(255*pulse), int(50*pulse), int(50*pulse)) if self.armed else (80, 80, 80)
        pygame.draw.circle(screen, col, (x, y), self.radius)
        pygame.draw.circle(screen, (200, 60, 60), (x, y), self.radius, 2)
        for i in range(6):
            a = math.radians(60 * i + pygame.time.get_ticks() * 0.02)
            sx2 = x + int(math.cos(a) * (self.radius + 5))
            sy2 = y + int(math.sin(a) * (self.radius + 5))
            pygame.draw.circle(screen, (200, 60, 60), (sx2, sy2), 3)
        if self.armed:
            pygame.draw.circle(screen, (255, 100, 100), (x, y), self.radius + 8, 1)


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
        for i in range(4):
            a = math.radians(self.rotation + 90 * i)
            r = self.radius * (0.4 + abs(math.sin(pygame.time.get_ticks() * 0.003 + i)) * 0.3)
            ex = x + int(math.cos(a) * r)
            ey = y + int(math.sin(a) * r)
            alpha = abs(math.sin(pygame.time.get_ticks() * 0.004 + i * 0.5))
            col = (int(120*alpha), int(50*alpha), int(200*alpha))
            pygame.draw.line(screen, col, (x, y), (ex, ey), 2)
        pygame.draw.circle(screen, (80, 30, 140), (x, y), self.radius, 1)
        pygame.draw.circle(screen, (120, 60, 200), (x, y), self.radius // 2, 1)
        pulse = abs(math.sin(pygame.time.get_ticks() * 0.006))
        pygame.draw.circle(screen, (int(160*pulse), int(80*pulse), int(255*pulse)), (x, y), 8)
