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