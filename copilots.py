import pygame
import math
from settings import *
from sprites import get_sprite

class CoPilot:
    def __init__(self, name, color, desc, wing_side="left"):
        self.name = name; self.color = color; self.desc = desc
        self.wing_side = wing_side  # "left" or "right" for dual copilot positioning
        self.pos = pygame.Vector2(0, 0)
        self.timer = 0
        self.target_ref = None
        self.float_offset = 0
        self.trail = [] # History for drawing exhaust

    def update(self, player_pos, enemies, bosses, enemy_bullets, lightning_lines):
        if self.name == "None": return

        wing_x = -40 if self.wing_side == "left" else 40
        target_wing = player_pos + pygame.Vector2(wing_x, 30)
        self.pos = self.pos.lerp(target_wing, 0.1)
        self.float_offset = math.sin(pygame.time.get_ticks() * 0.005) * 5
        self.timer += 1
        
        # Update Trail
        self.trail.append(pygame.Vector2(self.pos))
        if len(self.trail) > 10: self.trail.pop(0)
        
        if self.name == "Vex" and len(enemies) > 0:
            if self.timer >= 120:
                target = max(enemies, key=lambda e: e.health)
                lightning_lines.append({"pts": [pygame.Vector2(self.pos), pygame.Vector2(target.pos)], "life": 10, "color": self.color})
                target.health -= 4; target.hit_timer = 5; self.timer = 0

        elif self.name == "Jax":
            if self.timer >= 600:
                for eb in enemy_bullets[:]:
                    if eb["pos"].distance_to(player_pos) < 110: enemy_bullets.remove(eb)
                if self.timer >= 660: self.timer = 0

        elif self.name == "Kael":
            self.target_ref = bosses[0] if len(bosses) > 0 else None
            if self.target_ref and self.timer % 120 == 0:
                lightning_lines.append({"pts": [pygame.Vector2(self.pos), pygame.Vector2(self.target_ref.pos)], "life": 10, "color": self.color})
                self.target_ref.health -= 6; self.target_ref.hit_timer = 5

        elif self.name == "Nova":
            # Solar Flare: every 300 frames (5s), damage all enemies within 150px for 3 dmg
            if self.timer >= 300:
                self.timer = 0
                self._nova_flash = 15  # visual flash counter
                for e in enemies:
                    if e.pos.distance_to(self.pos) < 150:
                        e.health -= 3; e.hit_timer = 5
                for b in bosses:
                    if b.pos.distance_to(self.pos) < 150:
                        b.health -= 3; b.hit_timer = 5

        elif self.name == "Zara":
            # Time Fracture: slowing handled by PlayingState when player takes damage
            # Zara passively pulses a faint temporal field visual
            pass

        elif self.name == "Rex":
            # Lucky Magnet: pickup range and value doubling handled by PlayingState
            # Rex passively orbits slightly wider
            pass

    def draw(self, screen, player_pos):
        if self.name == "None": return
        
        draw_y = self.pos.y + self.float_offset
        
        # Draw Trail Exhaust
        for i, t_pos in enumerate(self.trail):
            size = i // 2
            alpha_color = (self.color[0], self.color[1], self.color[2]) # simplified trail
            pygame.draw.circle(screen, alpha_color, (int(t_pos.x), int(t_pos.y + self.float_offset)), size)

        # Main Ship Shape
        sprite = get_sprite("copilot", self.name)
        if sprite:
            rect = sprite.get_rect(center=(int(self.pos.x), int(draw_y)))
            screen.blit(sprite, rect)
        else:
            pygame.draw.polygon(screen, self.color, [(self.pos.x, draw_y - 12), (self.pos.x + 10, draw_y + 8), (self.pos.x - 10, draw_y + 8)])
        
        # Ability Visuals
        if self.name == "Jax" and self.timer >= 600: 
            pygame.draw.circle(screen, self.color, (int(player_pos.x), int(player_pos.y)), 110, max(1, 6 - (self.timer - 600)//10))
            
        if self.name == "Kael" and self.target_ref and self.target_ref.health > 0:
            # Rotating Boss Reticle
            angle = pygame.time.get_ticks() * 0.1
            size = 80
            pts = [
                (self.target_ref.pos.x + math.cos(math.radians(angle)) * size, self.target_ref.pos.y + math.sin(math.radians(angle)) * size),
                (self.target_ref.pos.x + math.cos(math.radians(angle+120)) * size, self.target_ref.pos.y + math.sin(math.radians(angle+120)) * size),
                (self.target_ref.pos.x + math.cos(math.radians(angle+240)) * size, self.target_ref.pos.y + math.sin(math.radians(angle+240)) * size)
            ]
            pygame.draw.polygon(screen, self.color, pts, 2)

        # Nova: solar flare expanding ring on eruption
        if self.name == "Nova":
            _nf = getattr(self, '_nova_flash', 0)
            if _nf > 0:
                self._nova_flash -= 1
                _r = int(150 * (1.0 - _nf / 15.0))
                _a = max(1, int(255 * (_nf / 15.0)))
                _col = (255, min(255, 180 + _nf * 5), max(0, 50 - _nf * 3))
                pygame.draw.circle(screen, _col, (int(self.pos.x), int(draw_y)), _r, max(1, _nf // 4))
            # Ambient glow
            _pulse = abs(math.sin(pygame.time.get_ticks() * 0.004)) * 0.5 + 0.5
            _gc = (int(255 * _pulse), int(140 * _pulse), int(30 * _pulse))
            pygame.draw.circle(screen, _gc, (int(self.pos.x), int(draw_y)), 18, 1)

        # Zara: temporal shimmer ring
        if self.name == "Zara":
            _pulse = abs(math.sin(pygame.time.get_ticks() * 0.003))
            _zr = int(20 + 8 * _pulse)
            _zc = (int(120 * _pulse), int(80 * _pulse), int(200 * _pulse))
            pygame.draw.circle(screen, _zc, (int(self.pos.x), int(draw_y)), _zr, 1)

        # Rex: magnet field indicator
        if self.name == "Rex":
            _pulse = abs(math.sin(pygame.time.get_ticks() * 0.005)) * 0.6 + 0.4
            _rc = (int(40 * _pulse), int(180 * _pulse), int(140 * _pulse))
            pygame.draw.circle(screen, _rc, (int(player_pos.x), int(player_pos.y)), int(80 + 10 * _pulse), 1)